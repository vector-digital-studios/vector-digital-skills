#!/usr/bin/env python
"""generar_datos.py — adaptador genérico: lista simple de sesiones → workshop.json del Salón de agentes.

Entrada (JSON): lista de sesiones, o {"sesiones": [...], "cuota": {...}, "gateway": {"vivo": true}}.
Cada sesión necesita como mínimo:
  id                 texto único
  nombre             nombre visible del chat
  ultima_actividad   ISO 8601 ("2026-12-02T10:15:00-05:00") o relativo ("-35m", "-4h", "-3d")
  estado             en_proceso | pendiente | realizado | error | dormido  (o la etiqueta completa)
  archivado          true/false
  subagentes         entero: subagentes REALES trabajando para ese chat (= aprendices junto al puesto)
Opcionales: procesos_fondo (entero: procesos lanzados en segundo plano que siguen vivos — el
  puesto se ve trabajando pero NO dibuja aprendices), titulo, oficio (clave de estación), mensajes, tokens_contexto, ultimo_mensaje, inicio.

Si no das 'oficio', se clasifica por palabras clave del nombre + título.
Uso:
  python generar_datos.py sesiones.json -o demo/data/workshop.json [--gateway-caido] [--zona America/Lima]
Solo Python estándar. Licencia MIT.
"""
import argparse, json, re, sys
from datetime import datetime, timedelta, timezone

ESTACIONES = {  # clave → (nombre de estación, tipo, palabras clave)
    "codigo": ("Herrería", "Código", ["api", "código", "codigo", "bug", "backend", "script", "deploy", "forja", "repo", "python"]),
    "video": ("Telar de sagas", "Video", ["video", "vídeo", "saga", "clip", "edición", "montaje", "reel", "youtube"]),
    "investig": ("Atalaya", "Investigación", ["investig", "datos", "atlas", "análisis", "analisis", "research", "mercado", "radar"]),
    "diseno": ("Pintor de escudos", "Diseño", ["diseño", "diseno", "logo", "ui", "marca", "ilustr", "pintura"]),
    "textos": ("Mesa del escaldo", "Textos", ["blog", "texto", "newsletter", "runas", "post", "guion", "artículo", "canto"]),
    "juegos": ("Hnefatafl", "Juegos", ["juego", "game", "tablero", "partida", "nivel"]),
    "finanzas": ("Cámara del tesoro", "Finanzas", ["finanza", "gasto", "presupuesto", "factura", "tesoro", "precio"]),
    "estrategia": ("Mesa del consejo", "Estrategia", ["estrategia", "plan", "decisión", "decision", "mapa", "ruta", "consejo", "bitácora", "viaje"]),
    "voz": ("Cuerno y tambor", "Voz y música", ["voz", "audio", "música", "musica", "podcast", "canción", "tambor"]),
    "sistema": ("Astillero del drakkar", "Sistema", ["sistema", "servidor", "seguridad", "escudo", "backup", "tarea", "cron", "lanzamiento"]),
}
ESTADOS = {"en_proceso": "En proceso", "pendiente": "Pendiente decisión", "realizado": "Realizado",
           "error": "Error", "dormido": "Dormido"}
MOTIVO = {"En proceso": "El agente está trabajando ahora", "Pendiente decisión": "Espera tu respuesta",
          "Realizado": "Entregó y no queda nada pendiente", "Error": "La última tarea falló",
          "Dormido": "Sin actividad reciente"}
UMBRALES = {"ambar": 120000, "roja": 150000, "larga": 120000, "dormido_horas": 72}


def clasificar(texto):
    t = texto.lower()
    mejor, pts = "sistema", 0
    for clave, (_, _, palabras) in ESTACIONES.items():
        n = sum(1 for p in palabras if p in t)
        if n > pts:
            mejor, pts = clave, n
    return mejor, round(min(1.0, 0.3 + 0.25 * pts), 2) if pts else 0.2


def fecha(v, ahora):
    if not v:
        return ahora
    m = re.fullmatch(r"-(\d+(?:\.\d+)?)([mhd])", str(v).strip())
    if m:
        n, u = float(m.group(1)), m.group(2)
        return ahora - timedelta(**{{"m": "minutes", "h": "hours", "d": "days"}[u]: n})
    d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=ahora.tzinfo)


def estado_de(v):
    v = str(v or "").strip()
    if v in ESTADOS.values():
        return v
    k = v.lower().replace(" ", "_")
    if k not in ESTADOS:
        raise ValueError(f"estado desconocido: {v!r} (usa {', '.join(ESTADOS)})")
    return ESTADOS[k]


def construir(entrada, gateway_vivo=True, zona="UTC", ahora=None):
    if isinstance(entrada, list):
        entrada = {"sesiones": entrada}
    ahora = ahora or datetime.now(timezone.utc).astimezone()
    chats = []
    for s in entrada["sesiones"]:
        for req in ("id", "nombre", "estado"):
            if req not in s:
                raise ValueError(f"sesión sin '{req}': {s}")
        titulo = s.get("titulo") or s["nombre"]
        if s.get("oficio") in ESTACIONES:
            clave, conf, origen = s["oficio"], 1.0, "manual"
        else:
            (clave, conf), origen = clasificar(s["nombre"] + " " + titulo), "automatica"
        est, tipo, _ = ESTACIONES[clave]
        ult = fecha(s.get("ultima_actividad"), ahora)
        estado = estado_de(s["estado"])
        archivado = bool(s.get("archivado", False))
        n_sub = int(s.get("subagentes", 0)) if not archivado else 0
        n_proc = int(s.get("procesos_fondo", 0)) if not archivado else 0
        motivo = s.get("motivo_estado")
        if (n_sub or n_proc) and estado in ("Realizado", "Dormido"):
            # El agente ya respondió pero dejó trabajo corriendo: el puesto sigue trabajando.
            # Aprendices solo si hay subagentes reales; un proceso de fondo no es un aprendiz.
            estado = "En proceso"
            partes = ([f"{n_proc} proceso" + ("s" if n_proc > 1 else "")] if n_proc else []) + \
                     ([f"{n_sub} subagente" + ("s" if n_sub > 1 else "")] if n_sub else [])
            motivo = "Trabajando en segundo plano: " + " y ".join(partes)
        elif not archivado and estado != "En proceso" and ahora - ult > timedelta(hours=UMBRALES["dormido_horas"]):
            estado = "Dormido"
        tok = int(s.get("tokens_contexto", 0))
        alerta = "roja" if tok >= UMBRALES["roja"] else "ambar" if tok >= UMBRALES["ambar"] else "ok"
        chats.append({
            "id": str(s["id"]), "chat_id": str(s.get("chat_id", s["id"])), "nombre": s["nombre"],
            "nombre_fuente": "plataforma", "nombre_guardado": s["nombre"], "titulo": titulo,
            "plataforma": s.get("plataforma", "Agente"), "estacion": est, "tipo": tipo,
            "estacion_clave": clave, "estacion_origen": origen, "estacion_confianza": conf,
            "estacion_dudosa": conf < 0.3, "estacion_alternativa": None,
            "estado": estado, "motivo_estado": motivo or MOTIVO[estado],
            "archivado": archivado, "cierre": ult.isoformat(timespec="seconds") if archivado else None,
            "inicio": fecha(s.get("inicio"), ult - timedelta(hours=6)).isoformat(timespec="seconds"),
            "ultima_actividad": ult.isoformat(timespec="seconds"),
            "mensajes": int(s.get("mensajes", 0)), "tokens_contexto": tok, "tokens_caracteres": tok // 2,
            "tokens_gateway": tok, "alerta": alerta,
            "prompt_traspaso": f"Prepárame un traspaso de «{titulo}» en un solo mensaje: objetivo, decisiones, "
                               "archivos clave, en qué punto quedó y el primer paso.",
            "ultimo_mensaje": s.get("ultimo_mensaje", ""), "ultimo_de": s.get("ultimo_de", "Agente"),
            "subagentes": n_sub, "procesos_fondo": n_proc,
        })
    vivos = [c for c in chats if not c["archivado"]]

    def cuenta(lst, k):
        out = {}
        for c in lst:
            out[c[k]] = out.get(c[k], 0) + 1
        return dict(sorted(out.items()))
    cuota = entrada.get("cuota") or {"estimado": True, "activa": True, "pct": 42.0, "minutos_restantes": 170}
    cuota.setdefault("reinicia", (ahora + timedelta(minutes=cuota.get("minutos_restantes", 170))).isoformat(timespec="seconds"))
    cuota.setdefault("inicio", (ahora - timedelta(minutes=300 - cuota.get("minutos_restantes", 170))).isoformat(timespec="seconds"))
    return {
        "version": 1, "generado": ahora.isoformat(timespec="seconds"), "zona": zona,
        "fuente": "generar_datos.py", "umbrales": UMBRALES,
        "haiku": {"activo": False, "dudosos": 0, "max_por_clic": 5},
        "gateway": entrada.get("gateway") or {"vivo": gateway_vivo},
        "resumen": {"vivos": len(vivos), "archivados": len(chats) - len(vivos),
                    "por_estado": cuenta(vivos, "estado"), "por_estacion": cuenta(vivos, "estacion"),
                    "por_estado_total": cuenta(chats, "estado"), "por_estacion_total": cuenta(chats, "estacion"),
                    "alertas": cuenta(vivos, "alerta")},
        "cuota": cuota, "chats": chats, "segundos": 0.0,
    }


ESQUEMA_CHAT = {"id": str, "nombre": str, "estado": str, "estacion_clave": str, "archivado": bool,
                "ultima_actividad": str, "tokens_contexto": int}


def validar(d):
    """Devuelve lista de errores (vacía = válido)."""
    err = []
    for k in ("version", "generado", "umbrales", "resumen", "chats"):
        if k not in d:
            err.append(f"falta clave raíz '{k}'")
    for i, c in enumerate(d.get("chats", [])):
        for k, t in ESQUEMA_CHAT.items():
            if not isinstance(c.get(k), t):
                err.append(f"chat {i}: '{k}' falta o no es {t.__name__}")
        if c.get("estado") not in ESTADOS.values():
            err.append(f"chat {i}: estado inválido {c.get('estado')!r}")
        if c.get("estacion_clave") not in ESTACIONES:
            err.append(f"chat {i}: estacion_clave inválida {c.get('estacion_clave')!r}")
    return err


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("entrada")
    ap.add_argument("-o", "--salida", default="-")
    ap.add_argument("--gateway-caido", action="store_true")
    ap.add_argument("--zona", default="UTC")
    a = ap.parse_args()
    d = construir(json.load(open(a.entrada, encoding="utf-8")), not a.gateway_caido, a.zona)
    e = validar(d)
    if e:
        sys.exit("JSON inválido:\n" + "\n".join(e))
    txt = json.dumps(d, ensure_ascii=False, indent=1)
    if a.salida == "-":
        print(txt)
    else:
        open(a.salida, "w", encoding="utf-8").write(txt + "\n")
        print(f"ok: {len(d['chats'])} chats ({d['resumen']['vivos']} vivos) → {a.salida}")


if __name__ == "__main__":
    main()
