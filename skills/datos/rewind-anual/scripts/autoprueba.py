#!/usr/bin/env python
"""autoprueba.py — prueba sin red ni llaves: crea un registro sintético de Hermes, calcula las cifras y arma
las 12 tarjetas (sin capturar PNG). Sale con 0 si todo cuadra."""
import datetime as dt, json, os, sqlite3, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import rewind_stats, tarjetas  # noqa: E402

ok = True


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FALLA ") + msg)
    ok = ok and cond


with tempfile.TemporaryDirectory() as d:
    db = os.path.join(d, "state.db")
    c = sqlite3.connect(db)
    c.executescript("""
    create table sessions(id text primary key, source text, started_at real, title text, message_count int,
      input_tokens int, output_tokens int, cache_read_tokens int, cache_write_tokens int, reasoning_tokens int,
      estimated_cost_usd real);
    create table messages(id integer primary key, session_id text, role text, timestamp real, tool_name text,
      tool_calls text, content text);
    create table session_model_usage(session_id text, model text, task text, billing_provider text,
      first_seen real, api_call_count int);""")
    base = dt.datetime(2026, 3, 2, 9, 0).timestamp()  # lunes
    # 10 días; el día 4 sin conversación. Cada día: 2 ráfagas de 3 mensajes (cada 5 min), a las 2 a. m. y a las 9.
    mid = 0
    for dia in range(10):
        if dia == 4:
            continue
        sid = f"s{dia}"
        c.execute("insert into sessions values(?,?,?,?,?,?,?,?,?,?,?)",
                  (sid, "telegram", base + dia * 86400, "Guion del canal" if dia % 2 else "Web de reservas", 20,
                   1000, 500, 8000, 500, 0, 0.5))
        for rafaga in (-7 * 3600, 0):  # 2:00 y 9:00 del mismo día
            for k in range(3):
                mid += 1
                txt = "corrige el título, está mal" if (dia == 3 and rafaga == 0 and k == 0) else "sigamos"
                c.execute("insert into messages values(?,?,?,?,?,?,?)",
                          (mid, sid, "user", base + dia * 86400 + rafaga + k * 300, None, None, txt))
        mid += 1
        c.execute("insert into messages values(?,?,?,?,?,?,?)", (mid, sid, "tool", base + dia * 86400 + 60, "terminal", None, None))
        if dia % 2 == 0:  # entrega 10 min después del primer mensaje de las 9:00
            mid += 1
            c.execute("insert into messages values(?,?,?,?,?,?,?)",
                      (mid, sid, "assistant", base + dia * 86400 + 600, None,
                       json.dumps([{"function": {"name": "terminal", "arguments": json.dumps({"command": "git push origin main"})}}]), None))
        mid += 1
        c.execute("insert into messages values(?,?,?,?,?,?,?)",
                  (mid, sid, "assistant", base + dia * 86400 + 30, None,
                   json.dumps([{"function": {"name": "skill_view", "arguments": json.dumps({"name": "mi-skill"})}}]), None))
        c.execute("insert into session_model_usage values(?,?,?,?,?,?)", (sid, "modelo-a", "", "p", 0, 3))
        c.execute("insert into session_model_usage values(?,?,?,?,?,?)", (sid, "modelo-a", "vision", "p", 0, 1))
        c.execute("insert into session_model_usage values(?,?,?,?,?,?)", (sid, "modelo-b", "", "p", 0, 1))
    c.execute("insert into sessions values('cron1','cron',?,null,1,0,0,0,0,0,0)", (base,))
    c.commit(); c.close()
    # copia «archivada» con los mismos datos: la unión no debe duplicar
    import shutil
    db2 = os.path.join(d, "copia.db"); shutil.copy(db, db2)
    proy = os.path.join(d, "p.json"); json.dump({"Canal": "guion|canal", "Web": "web"}, open(proy, "w"))
    out = os.path.join(d, "stats.json")
    rewind_stats.main(["--db", db, "--db", db2, "--out", out, "--desde", "2026-01-01", "--hasta", "2026-12-31",
                       "--proyectos", proy])
    st = json.load(open(out, encoding="utf-8"))
    check(st["dias_activos"] == 9 and st["dias_total"] == 10, f"días activos 9 de 10: {st['dias_activos']}/{st['dias_total']}")
    check(st["mensajes_usuario"] == 54, f"54 mensajes sin duplicar entre dos bases: {st['mensajes_usuario']}")
    check(st["madrugada_0_5"] == 27, f"27 mensajes de madrugada: {st['madrugada_0_5']}")
    check(st["tareas_programadas"] == 1 and st["conversaciones"] == 9, "1 tarea programada y 9 conversaciones humanas")
    check(st["skills_top"][0] == ["mi-skill", 9], f"skill abierta 9 veces: {st['skills_top'][:1]}")
    check(st["llamadas_modelo"] == 45 and st["modelos_top"][0][:2] == ["modelo-a", 36],
          f"llamadas por modelo suman filas por tarea (45, modelo-a 36): {st['llamadas_modelo']} {st['modelos_top'][:1]}")
    he = st["horas_efectivas"]
    # 18 ráfagas de 10 min de mensajes + 5 min cada una = 18 × 15 min = 4,5 h
    check(he["estimado"] == 4.5 and he["bloques"] == 18, f"horas efectivas 4,5 en 18 ráfagas: {he}")
    check(st["tokens"]["total"] == 9 * 10000 and st["tokens"]["pct_cache"] == 80.0, f"tokens 90.000, 80 % caché: {st['tokens']}")
    check([p[0] for p in st["proyectos"]] == ["Canal", "Web"], f"proyectos por título: {st['proyectos']}")
    rd = st["rendimiento"]
    check(rd["retrabajo"]["mensajes"] == 1 and rd["retrabajo"]["conversaciones"] == 1,
          f"1 mensaje de corrección en 1 conversación: {rd['retrabajo']}")
    check(rd["entregas"]["conversaciones_con_entrega"] == 4 and rd["entregas"]["pct_a_la_primera"] == 100.0,
          f"4 conversaciones con entrega (git push), todas sin corrección: {rd['entregas']}")
    check(rd["entregas"]["costo_por_entrega_usd"] == round(4.5 / 4, 2), f"costo por entrega 1,12: {rd['entregas'].get('costo_por_entrega_usd')}")
    check(rd["pedido_a_entrega_min"]["mediana"] == 430, f"pedido→entrega 430 min (2:00→9:10): {rd['pedido_a_entrega_min']}")
    check(rd["autonomia"]["pct_tokens_autonomos"] == 0 and rd["autonomia"]["horas_sistema_solo"] == 0,
          f"sin tokens ni horas autónomas en la tarea vacía: {rd['autonomia']}")
    check(st["ritmo"]["mensajes_dia_activo"] == 6.0, f"6 mensajes por día activo: {st['ritmo']}")
    check(st["dias_sin_conversacion"] == [4], f"el día sin conversación queda marcado: {st['dias_sin_conversacion']}")
    tx = json.load(open(os.path.join(AQUI, "..", "templates", "textos_ejemplo.json"), encoding="utf-8"))
    rc = tarjetas.main(["--stats", out, "--textos", os.path.join(AQUI, "..", "templates", "textos_ejemplo.json"), "--out", d])
    h = open(os.path.join(d, "tarjetas.html"), encoding="utf-8").read()
    check(rc == 0 and h.count("<section") == 14, f"14 tarjetas: {h.count('<section')}")
    check('id="t11" class="nivel"' in h and 'id="t12" class="rend"' in h and 'id="t13" class="perfil"' in h,
          "nivel, rendimiento y perfil numerados en orden")
    check("tú: 6<" in h and "US$ 1,12" in h, "las cifras de nivel y rendimiento aparecen en sus tarjetas")
    check("None" not in h and "{" not in h.split("<body>")[1].split("<script>")[0], "sin huecos ni marcadores sin rellenar")
    check("54" in h and "≈4<span" in h, "las cifras del registro aparecen en las tarjetas")
    check(tarjetas.n(15206.4) == "15.206" and tarjetas.n(3.14, 1) == "3,1", "formato numérico en español")

print("OK" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
