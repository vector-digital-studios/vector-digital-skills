#!/usr/bin/env python
"""rewind_stats.py — cifras de un «Wrapped» anual a partir del registro de conversaciones de Hermes Agent.

Solo lectura (abre cada base con mode=ro). Solo biblioteca estándar.

Uso:
  python rewind_stats.py --db <state.db> [--db <copia_archivada.db> ...] --out stats.json
         [--desde 2026-01-01] [--hasta 2026-12-31] [--proyectos proyectos.json] [--pausa 20]

- Varias --db: se unen y se deduplican por id de sesión y de mensaje (sirve si el registro vivo se podó
  y lo viejo quedó en una copia).
- --proyectos: JSON {"Nombre del proyecto": "regex sobre el título de la conversación", ...}.
  Los mensajes por proyecto son una inferencia por título: rotúlalos como «Inferido».
- --pausa: minutos máximos entre dos mensajes del usuario para contarlos como trabajo continuo
  (las horas efectivas son una estimación; el JSON trae también el rango con 15 y 30 min).
"""
import argparse, collections, datetime as dt, json, re, sqlite3, sys

HUMANAS = ("telegram", "cli", "desktop", "discord", "slack", "whatsapp", "signal", "web", "api_server")


def abrir(path):
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def columnas(c, tabla):
    return {r[1] for r in c.execute(f"pragma table_info({tabla})")}


def cargar(dbs, desde, hasta):
    ses, msgs, uso = {}, {}, {}
    for path in dbs:
        c = abrir(path)
        cs = columnas(c, "sessions")
        campos = [x for x in ("id", "source", "started_at", "title", "message_count", "input_tokens", "output_tokens",
                              "cache_read_tokens", "cache_write_tokens", "reasoning_tokens", "estimated_cost_usd")
                  if x in cs]
        for r in c.execute(f"select {','.join(campos)} from sessions where started_at between ? and ?", (desde, hasta)):
            ses[r[0]] = dict(zip(campos, r))
        for mid, sid, role, ts, tn, tc in c.execute(
                "select id, session_id, role, timestamp, tool_name, "
                "case when tool_calls like '%skill_view%' then tool_calls end from messages "
                "where timestamp between ? and ?", (desde, hasta)):
            msgs[(sid, mid, ts)] = (sid, role, ts, tn, tc)
        if "session_model_usage" in {r[0] for r in c.execute("select name from sqlite_master")}:
            cu = columnas(c, "session_model_usage")
            extra = [x for x in ("task", "billing_provider", "first_seen") if x in cu]
            for r in c.execute(f"select session_id, model, api_call_count{''.join(', ' + x for x in extra)} "
                               "from session_model_usage"):
                if r[0] in ses:  # una fila por sesión + modelo + tarea + proveedor
                    uso[(r[0], r[1]) + tuple(r[3:])] = r[2] or 0
        c.close()
    return ses, list(msgs.values()), uso


def horas_efectivas(ts, pausa_min, extra_s=300):
    if not ts:
        return 0.0, 0
    tot, bloques, ini, prev = 0.0, 0, ts[0], ts[0]
    for t in ts[1:]:
        if t - prev > pausa_min * 60:
            tot += prev - ini + extra_s; bloques += 1; ini = t
        prev = t
    tot += prev - ini + extra_s
    return round(tot / 3600, 1), bloques + 1


def skills_abiertas(tool_calls_json):
    out = []
    try:
        for x in json.loads(tool_calls_json):
            f = x.get("function", x)
            if f.get("name") == "skill_view":
                a = f.get("arguments")
                a = json.loads(a) if isinstance(a, str) else (a or {})
                if a.get("name") and not a.get("file_path"):
                    out.append(a["name"])
    except Exception:
        pass
    return out


def calcular(ses, msgs, uso, desde, hasta, proyectos, pausa):
    f = dt.datetime.fromtimestamp
    humanas = {k for k, v in ses.items() if v.get("source") in HUMANAS}
    user_ts = sorted(m[2] for m in msgs if m[1] == "user" and m[0] in humanas)
    st = {"rango": {"desde": f(desde).date().isoformat(), "hasta": f(hasta).date().isoformat()}}
    if not user_ts:
        st["vacio"] = True
        return st
    primero, ultimo = f(user_ts[0]).date(), f(user_ts[-1]).date()
    total_dias = (ultimo - primero).days + 1
    dias = {f(t).date() for t in user_ts}
    st["primer_dia"], st["ultimo_dia"] = primero.isoformat(), ultimo.isoformat()
    st["dias_total"], st["dias_activos"] = total_dias, len(dias)
    st["dias_sin_conversacion"] = [i for i in range(total_dias) if primero + dt.timedelta(i) not in dias]
    st["mensajes_usuario"], st["conversaciones"] = len(user_ts), len(humanas)
    mes, hora, sem, dia = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for t in user_ts:
        x = f(t); mes[x.strftime("%Y-%m")] += 1; hora[x.hour] += 1; sem[x.isoweekday()] += 1; dia[x.date().isoformat()] += 1
    st["por_mes"] = sorted(mes.items())
    st["por_hora"] = [hora.get(h, 0) for h in range(24)]
    st["por_dia_semana"] = {str(k): v for k, v in sorted(sem.items())}
    st["dias_top"] = dia.most_common(5)
    st["madrugada_0_5"] = sum(hora.get(h, 0) for h in range(5))
    fuentes = collections.Counter(v.get("source") for v in ses.values())
    st["sesiones_total"], st["por_fuente"] = len(ses), dict(fuentes.most_common())
    st["tareas_programadas"], st["subagentes"] = fuentes.get("cron", 0), fuentes.get("subagent", 0)
    tools = collections.Counter(m[3] for m in msgs if m[3])
    st["acciones_herramientas"], st["herramientas_top"] = sum(tools.values()), tools.most_common(10)
    sk = collections.Counter()
    for m in msgs:
        if m[1] == "assistant" and m[4] and "skill_view" in m[4]:
            sk.update(skills_abiertas(m[4]))
    st["skills_abiertas"], st["skills_top"] = sum(sk.values()), sk.most_common(10)
    tok = {k: sum((v.get(k) or 0) for v in ses.values()) for k in
           ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "reasoning_tokens")}
    tok["total"] = tok["input_tokens"] + tok["output_tokens"] + tok["cache_read_tokens"] + tok["cache_write_tokens"]
    tok["pct_cache"] = round(100 * tok["cache_read_tokens"] / tok["total"], 1) if tok["total"] else 0
    st["tokens"] = tok
    st["costo_estimado_usd"] = round(sum((v.get("estimated_cost_usd") or 0) for v in ses.values()), 2)
    mod = collections.Counter()
    for clave, n in uso.items():
        mod[clave[1]] += n
    llamadas = sum(mod.values())
    st["modelos_distintos"], st["llamadas_modelo"] = len(mod), llamadas
    st["modelos_top"] = [(m, n, round(100 * n / llamadas, 1) if llamadas else 0) for m, n in mod.most_common(6)]
    h, b = horas_efectivas(user_ts, pausa)
    st["horas_efectivas"] = {"estimado": h, "bloques": b, "pausa_min": pausa,
                             "rango": [horas_efectivas(user_ts, 15)[0], horas_efectivas(user_ts, 30)[0]],
                             "por_dia_activo": round(h / len(dias), 1)}
    largas = sorted((v for v in ses.values() if v.get("title")), key=lambda v: -(v.get("message_count") or 0))[:5]
    st["conversaciones_largas"] = [(v["title"], v.get("message_count")) for v in largas]
    if proyectos:
        filas = []
        for nombre, rx in proyectos.items():
            sel = [v for k, v in ses.items() if k in humanas and v.get("title") and re.search(rx, v["title"], re.I)]
            filas.append((nombre, sum((v.get("message_count") or 0) for v in sel), len(sel)))
        st["proyectos"] = sorted(filas, key=lambda x: -x[1])
    return st


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--desde"); ap.add_argument("--hasta")
    ap.add_argument("--proyectos"); ap.add_argument("--pausa", type=int, default=20)
    a = ap.parse_args(argv)
    hoy = dt.date.today()
    desde = dt.datetime.fromisoformat(a.desde or f"{hoy.year}-01-01").timestamp()
    hasta = dt.datetime.fromisoformat(a.hasta or f"{hoy.year}-12-31").replace(hour=23, minute=59, second=59).timestamp()
    proyectos = json.load(open(a.proyectos, encoding="utf-8")) if a.proyectos else None
    ses, msgs, uso = cargar(a.db, desde, hasta)
    st = calcular(ses, msgs, uso, desde, hasta, proyectos, a.pausa)
    json.dump(st, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: st.get(k) for k in ("dias_activos", "dias_total", "mensajes_usuario", "conversaciones",
                                             "tareas_programadas", "subagentes")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
