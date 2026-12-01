#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""itinerario.py · rutina semanal (JSON) -> eventos de Google Calendar, con simulacion por defecto.

Uso:
    python itinerario.py plan   rutina.json --desde 2026-03-02 --hasta 2026-03-15
    python itinerario.py aplicar rutina.json --desde 2026-03-02 --hasta 2026-03-15 --token ruta/token.json
    python itinerario.py aplicar ...   (sin --si: muestra el plan y pide escribir SI)

`plan` no toca la red: expande la rutina a eventos concretos, detecta solapamientos, eventos sin
descripcion y violaciones de las reglas del archivo, e imprime el calendario dia por dia.
`aplicar` hace lo mismo y, solo tras confirmacion, crea los eventos con un identificador propio
(`itin-<hash>`): volver a correrlo NO duplica, actualiza.

Solo biblioteca estandar para planificar. Para aplicar hacen falta google-api-python-client y
google-auth (pip install google-api-python-client google-auth).
"""
import argparse
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone

DIAS = ["lun", "mar", "mie", "jue", "vie", "sab", "dom"]
ALIAS_DIAS = {"mié": "mie", "miércoles": "mie", "miercoles": "mie", "sáb": "sab", "sábado": "sab", "sabado": "sab",
              "lunes": "lun", "martes": "mar", "jueves": "jue", "viernes": "vie", "domingo": "dom"}
SCOPES = ["https://www.googleapis.com/auth/calendar"]
PREFIJO_ID = "itin"


# ----------------------------------------------------------------------------- utilidades puras
def hm(texto):
    """'07:30' -> minutos desde medianoche. '24:00' vale 1440."""
    h, m = texto.split(":")
    return int(h) * 60 + int(m)


def hhmm(minutos):
    return "%02d:%02d" % (minutos // 60, minutos % 60)


def norm_dia(d):
    d = str(d).strip().lower()
    d = ALIAS_DIAS.get(d, d)
    if d not in DIAS:
        raise ValueError("dia desconocido: %r (usa %s)" % (d, ", ".join(DIAS)))
    return d


def desplazamiento(tz_offset):
    """'-05:00' -> timedelta."""
    signo = -1 if tz_offset.startswith("-") else 1
    h, m = tz_offset.lstrip("+-").split(":")
    return signo * timedelta(hours=int(h), minutes=int(m))


def cargar_rutina(ruta):
    with open(ruta, encoding="utf-8") as f:
        r = json.load(f)
    for campo in ("zona_horaria", "desfase", "bloques"):
        if campo not in r:
            raise ValueError("la rutina no trae el campo obligatorio %r" % campo)
    return r


def dias_de(bloque):
    d = bloque.get("dias", "todos")
    if d == "todos":
        return list(DIAS)
    if d == "laborables":
        return DIAS[:5]
    if d == "finde":
        return DIAS[5:]
    return [norm_dia(x) for x in d]


def expandir(rutina, desde, hasta):
    """Convierte la plantilla semanal en eventos concretos entre dos fechas (ambas incluidas)."""
    excepciones = {e["fecha"]: e for e in rutina.get("excepciones", [])}
    eventos = []
    dia = desde
    while dia <= hasta:
        clave = DIAS[dia.weekday()]
        exc = excepciones.get(dia.isoformat())
        if exc and exc.get("tipo") == "libre":
            dia += timedelta(days=1)
            continue
        for b in rutina["bloques"]:
            if clave not in dias_de(b):
                continue
            if exc and b.get("etiqueta") in exc.get("omitir", []):
                continue
            ini, fin = hm(b["inicio"]), hm(b["fin"])
            if fin <= ini:
                raise ValueError("el bloque %r termina antes de empezar" % b.get("titulo"))
            eventos.append({
                "fecha": dia.isoformat(),
                "inicio": ini,
                "fin": fin,
                "titulo": b["titulo"],
                "descripcion": rotar(b, dia),
                "color": str(b.get("color", "")),
                "etiqueta": b.get("etiqueta", ""),
            })
        for extra in (exc or {}).get("agregar", []):
            eventos.append({
                "fecha": dia.isoformat(), "inicio": hm(extra["inicio"]), "fin": hm(extra["fin"]),
                "titulo": extra["titulo"], "descripcion": extra.get("descripcion", ""),
                "color": str(extra.get("color", "")), "etiqueta": extra.get("etiqueta", ""),
            })
        dia += timedelta(days=1)
    eventos.sort(key=lambda e: (e["fecha"], e["inicio"], e["fin"]))
    return eventos


def rotar(bloque, dia):
    """Si el bloque trae varias descripciones, rota por semana ISO para que los dias no sean identicos."""
    d = bloque.get("descripciones")
    if d:
        return d[dia.isocalendar()[1] % len(d)]
    return bloque.get("descripcion", "")


def solapes(eventos):
    """Pares que se cruzan el mismo dia. Contacto exacto (fin == inicio) NO es solape."""
    out = []
    por_dia = {}
    for e in eventos:
        por_dia.setdefault(e["fecha"], []).append(e)
    for dia, evs in por_dia.items():
        evs = sorted(evs, key=lambda e: (e["inicio"], e["fin"]))
        for i, a in enumerate(evs):
            for b in evs[i + 1:]:
                if b["inicio"] >= a["fin"]:
                    break
                out.append((dia, a, b))
    return out


def revisar(rutina, eventos):
    """Devuelve la lista de avisos legibles: solapes, sin descripcion y reglas del archivo."""
    avisos = []
    for dia, a, b in solapes(eventos):
        avisos.append("%s SOLAPE %s-%s %s  vs  %s-%s %s" % (
            dia, hhmm(a["inicio"]), hhmm(a["fin"]), a["titulo"], hhmm(b["inicio"]), hhmm(b["fin"]), b["titulo"]))
    for e in eventos:
        if not e["descripcion"].strip():
            avisos.append("%s SIN DESCRIPCION -> %s" % (e["fecha"], e["titulo"]))
    por_dia = {}
    for e in eventos:
        por_dia.setdefault(e["fecha"], []).append(e)
    for regla in rutina.get("reglas", []):
        tipo = regla.get("tipo")
        for dia, evs in sorted(por_dia.items()):
            clave = DIAS[date.fromisoformat(dia).weekday()]
            if regla.get("dias") and clave not in dias_de({"dias": regla["dias"]}):
                continue
            etiquetas = {e["etiqueta"] for e in evs}
            if tipo == "requiere" and regla["etiqueta"] not in etiquetas:
                avisos.append("%s REGLA %s: falta el bloque '%s'" % (dia, regla["nombre"], regla["etiqueta"]))
            if tipo == "prohibe" and regla["etiqueta"] in etiquetas:
                avisos.append("%s REGLA %s: sobra el bloque '%s'" % (dia, regla["nombre"], regla["etiqueta"]))
            if tipo == "termina_antes":
                limite = hm(regla["hora"])
                for e in evs:
                    if e["etiqueta"] in regla.get("etiquetas", []) and e["fin"] > limite:
                        avisos.append("%s REGLA %s: '%s' termina %s, pasa del limite %s" % (
                            dia, regla["nombre"], e["titulo"], hhmm(e["fin"]), regla["hora"]))
    return avisos


def id_evento(e):
    """Identificador estable (a-v0-9, 5-1024 car., requisito de Google): mismo evento -> mismo id."""
    base = "%s|%s|%s|%s" % (e["fecha"], e["inicio"], e["fin"], e["titulo"])
    return PREFIJO_ID + hashlib.sha1(base.encode("utf-8")).hexdigest()[:24]


def a_cuerpo(e, rutina):
    off = rutina["desfase"]
    ini = datetime.fromisoformat(e["fecha"]) + timedelta(minutes=e["inicio"])
    fin = datetime.fromisoformat(e["fecha"]) + timedelta(minutes=e["fin"])
    cuerpo = {
        "id": id_evento(e),
        "summary": e["titulo"],
        "start": {"dateTime": ini.isoformat() + off, "timeZone": rutina["zona_horaria"]},
        "end": {"dateTime": fin.isoformat() + off, "timeZone": rutina["zona_horaria"]},
    }
    if e["descripcion"]:
        cuerpo["description"] = e["descripcion"]
    if e["color"]:
        cuerpo["colorId"] = e["color"]
    return cuerpo


def imprimir_plan(eventos):
    dia_ant = None
    for e in eventos:
        if e["fecha"] != dia_ant:
            d = date.fromisoformat(e["fecha"])
            print("\n%s %s" % (DIAS[d.weekday()].upper(), e["fecha"]))
            dia_ant = e["fecha"]
        print("  %s-%s  %s" % (hhmm(e["inicio"]), hhmm(e["fin"]), e["titulo"]))


# ----------------------------------------------------------------------------- Google (solo en aplicar)
def servicio(token_path):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
    except ImportError:
        sys.exit("Faltan dependencias: pip install google-api-python-client google-auth")
    creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    if not creds.valid:
        sys.exit("El token no es valido. Vuelve a autorizar (ver references/autorizacion.md).")
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


def escribir(srv, cuerpos):
    from googleapiclient.errors import HttpError
    creados = actualizados = fallos = 0
    for c in cuerpos:
        try:
            srv.events().insert(calendarId="primary", body=c).execute()
            creados += 1
        except HttpError as err:
            if err.resp.status == 409:  # ya existe con ese id -> actualizar, no duplicar
                try:
                    srv.events().update(calendarId="primary", eventId=c["id"], body=c).execute()
                    actualizados += 1
                except HttpError as err2:
                    fallos += 1
                    print("FALLO %s: %s" % (c["summary"], err2))
            else:
                fallos += 1
                print("FALLO %s: %s" % (c["summary"], err))
    return creados, actualizados, fallos


# ----------------------------------------------------------------------------- CLI
def main(argv=None):
    p = argparse.ArgumentParser(description="Rutina semanal JSON -> Google Calendar (simulacion por defecto)")
    p.add_argument("orden", choices=["plan", "aplicar"])
    p.add_argument("rutina")
    p.add_argument("--desde", required=True, help="AAAA-MM-DD (incluida)")
    p.add_argument("--hasta", required=True, help="AAAA-MM-DD (incluida)")
    p.add_argument("--token", help="google_token.json (solo para aplicar)")
    p.add_argument("--si", action="store_true", help="no pedir confirmacion escrita (terminal no interactiva)")
    a = p.parse_args(argv)

    rutina = cargar_rutina(a.rutina)
    desde, hasta = date.fromisoformat(a.desde), date.fromisoformat(a.hasta)
    if hasta < desde:
        sys.exit("--hasta es anterior a --desde")
    eventos = expandir(rutina, desde, hasta)
    imprimir_plan(eventos)
    avisos = revisar(rutina, eventos)
    print("\n%d eventos entre %s y %s" % (len(eventos), desde, hasta))
    print("AVISOS: %d" % len(avisos))
    for v in avisos:
        print("  AVISO " + v)
    if not avisos:
        print("  Todo en orden.")
    if a.orden == "plan":
        return 1 if avisos else 0

    if avisos:
        sys.exit("Hay avisos sin resolver: corrige la rutina antes de escribir en el calendario.")
    if not a.token:
        sys.exit("Falta --token para aplicar.")
    if not a.si:
        if input("\nEscribe SI para crear %d eventos en tu calendario: " % len(eventos)).strip() != "SI":
            sys.exit("Cancelado: no se escribio nada.")
    srv = servicio(a.token)
    creados, actualizados, fallos = escribir(srv, [a_cuerpo(e, rutina) for e in eventos])
    print("\nResultado: %d creados, %d actualizados, %d fallos" % (creados, actualizados, fallos))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
