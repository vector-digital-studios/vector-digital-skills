#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""autoprueba.py · prueba real de itinerario-calendario. Sin red, sin credenciales. Sale con 0 si todo cumple.

1. La rutina de ejemplo se expande, no tiene avisos y trae lo esperado (conteos por dia).
2. Cada tipo de aviso se detecta con un fallo inyectado: solape, sin descripcion, regla requiere/prohibe/termina_antes.
3. Contacto exacto (fin == inicio) NO cuenta como solape; el cruce real SI.
4. Excepciones: dia libre, bloque agregado, bloque omitido. Rotacion de descripciones por semana.
5. Ids estables (mismo evento -> mismo id; evento distinto -> id distinto) y validos para Google (a-v, 0-9).
6. Escritura contra un calendario SIMULADO: crea, y al repetir actualiza sin duplicar (409).
7. El verificador audita eventos descargados: detecta solape y falta de descripcion; cobertura con --expect.
8. Errores esperados: dia desconocido, bloque que termina antes de empezar, rutina sin campos.
"""
import copy
import io
import json
import pathlib
import re
import sys
import contextlib
from datetime import date

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import itinerario as it  # noqa: E402
import verificar_ventana as vv  # noqa: E402

fallos, ok = [], 0


def check(cond, que):
    global ok
    if cond:
        ok += 1
    else:
        fallos.append(que)
        print("FALLA", que)


def levanta(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError):
        return True
    return False


BASE = it.cargar_rutina(RAIZ / "templates" / "rutina-ejemplo.json")
LUN, DOM = date(2026, 3, 9), date(2026, 3, 15)

# 1. ejemplo limpio
ev = it.expandir(BASE, LUN, DOM)
check(len(ev) == 38, "la semana de ejemplo trae 38 eventos (trae %d)" % len(ev))
check(it.revisar(BASE, ev) == [], "la rutina de ejemplo no debe tener avisos: %s" % it.revisar(BASE, ev))
por_dia = {}
for e in ev:
    por_dia.setdefault(e["fecha"], []).append(e)
check("2026-03-09" not in por_dia, "el dia marcado libre no genera eventos")
check(len(por_dia["2026-03-14"]) == 5, "el sabado trae 5 eventos (sueno, desayuno, proyecto, almuerzo, cena)")
check(not any("Trabajo" in e["titulo"] for e in por_dia["2026-03-14"] + por_dia["2026-03-15"]), "sin trabajo en el fin de semana")
check(any("Dentista" in e["titulo"] for e in por_dia["2026-03-12"]), "la excepcion agrega el bloque del dentista")
check(all(e["descripcion"].strip() for e in ev), "todos los eventos del ejemplo traen descripcion")

# 2. cada aviso con su fallo inyectado
r = copy.deepcopy(BASE)
r["bloques"].append({"titulo": "X cruza cena", "dias": ["mar"], "inicio": "20:15", "fin": "21:00", "descripcion": "x", "etiqueta": "otro"})
a = it.revisar(r, it.expandir(r, LUN, DOM))
check(any("SOLAPE" in x and "X cruza cena" in x for x in a), "detecta solape inyectado")

r = copy.deepcopy(BASE)
r["bloques"][1].pop("descripcion")
a = it.revisar(r, it.expandir(r, LUN, DOM))
check(any("SIN DESCRIPCION" in x for x in a), "detecta evento sin descripcion")

r = copy.deepcopy(BASE)
r["excepciones"] = [{"fecha": "2026-03-11", "omitir": ["trabajo"]}]
a = it.revisar(r, it.expandir(r, LUN, DOM))
check(any("REGLA trabajo en dias laborables" in x and "2026-03-11" in x for x in a), "regla 'requiere' se dispara")

r = copy.deepcopy(BASE)
r["bloques"].append({"titulo": "Trabajo extra", "dias": ["sab"], "inicio": "09:00", "fin": "10:00", "descripcion": "x", "etiqueta": "trabajo"})
a = it.revisar(r, it.expandir(r, LUN, DOM))
check(any("REGLA sin trabajo el fin de semana" in x for x in a), "regla 'prohibe' se dispara")

r = copy.deepcopy(BASE)
for b in r["bloques"]:
    if b["titulo"] == "🏊 Piscina":
        b["inicio"], b["fin"] = "21:00", "22:00"
a = it.revisar(r, it.expandir(r, LUN, DOM))
check(any("termina" in x and "limite 21:00" in x for x in a), "regla 'termina_antes' se dispara")

# 3. contacto exacto vs cruce real
a1 = {"fecha": "2026-03-10", "inicio": 600, "fin": 660, "titulo": "A", "descripcion": "x", "color": "", "etiqueta": ""}
b1 = {"fecha": "2026-03-10", "inicio": 660, "fin": 720, "titulo": "B", "descripcion": "x", "color": "", "etiqueta": ""}
c1 = {"fecha": "2026-03-10", "inicio": 659, "fin": 700, "titulo": "C", "descripcion": "x", "color": "", "etiqueta": ""}
check(it.solapes([a1, b1]) == [], "fin == inicio no es solape")
check(len(it.solapes([a1, c1])) == 1, "un minuto de cruce si es solape")

# 4. rotacion semanal de descripciones
sem1 = it.expandir(BASE, date(2026, 3, 2), date(2026, 3, 2))
sem2 = it.expandir(BASE, date(2026, 3, 9), date(2026, 3, 9))
s1 = [e["descripcion"] for e in sem1 if e["titulo"].endswith("Sueño")]
s2 = [e["descripcion"] for e in ev if e["titulo"].endswith("Sueño")]
check(s1 and s2 and s1[0] != s2[0], "la descripcion rota entre semanas consecutivas")

# 5. ids estables y validos
e0 = ev[0]
check(it.id_evento(e0) == it.id_evento(dict(e0)), "mismo evento -> mismo id")
check(it.id_evento(e0) != it.id_evento(ev[1]), "evento distinto -> id distinto")
check(all(re.fullmatch(r"[a-v0-9]{5,1024}", it.id_evento(e)) for e in ev), "ids validos para Google (a-v, 0-9)")
check(len({it.id_evento(e) for e in ev}) == len(ev), "los 38 ids son unicos")

# cuerpo del evento
c = it.a_cuerpo(ev[1], BASE)
check(c["start"]["dateTime"].endswith("-06:00") and c["start"]["timeZone"] == "America/Mexico_City", "cuerpo con zona y desfase")
check(c.get("colorId") and c.get("description"), "cuerpo con color y descripcion")


# 6. escritura contra calendario simulado
class Resp:
    def __init__(self, s):
        self.status = s


class FakeHttpError(Exception):
    def __init__(self, status):
        self.resp = Resp(status)


class Ejec:
    def __init__(self, fn):
        self.fn = fn

    def execute(self):
        return self.fn()


class FakeEvents:
    def __init__(self):
        self.db = {}
        self.inserts = self.updates = 0

    def insert(self, calendarId, body):
        def go():
            if body["id"] in self.db:
                raise FakeHttpError(409)
            self.db[body["id"]] = body
            self.inserts += 1
        return Ejec(go)

    def update(self, calendarId, eventId, body):
        def go():
            self.db[eventId] = body
            self.updates += 1
        return Ejec(go)


class FakeService:
    def __init__(self):
        self.ev = FakeEvents()

    def events(self):
        return self.ev


# el modulo importa HttpError dentro de escribir(); lo sustituimos por el falso
import types  # noqa: E402
mod_errors = types.ModuleType("googleapiclient.errors")
mod_errors.HttpError = FakeHttpError
pkg = types.ModuleType("googleapiclient")
sys.modules.setdefault("googleapiclient", pkg)
sys.modules["googleapiclient.errors"] = mod_errors

srv = FakeService()
cuerpos = [it.a_cuerpo(e, BASE) for e in ev]
creados, actualizados, f = it.escribir(srv, cuerpos)
check((creados, actualizados, f) == (38, 0, 0), "primera escritura crea 38 (%s)" % ((creados, actualizados, f),))
creados, actualizados, f = it.escribir(srv, cuerpos)
check((creados, actualizados, f) == (0, 38, 0), "segunda escritura actualiza 38 sin duplicar (%s)" % ((creados, actualizados, f),))
check(len(srv.ev.db) == 38, "el calendario simulado sigue con 38 eventos")

# 7. verificador
items = [
    {"start": {"dateTime": "2026-03-10T09:00:00-06:00"}, "end": {"dateTime": "2026-03-10T10:00:00-06:00"}, "summary": "Gimnasio A", "description": "ok"},
    {"start": {"dateTime": "2026-03-10T09:30:00-06:00"}, "end": {"dateTime": "2026-03-10T10:30:00-06:00"}, "summary": "Gimnasio B", "description": ""},
    {"start": {"dateTime": "2026-03-11T09:00:00-06:00"}, "end": {"dateTime": "2026-03-11T10:00:00-06:00"}, "summary": "Gimnasio C", "description": "ok"},
    {"start": {"date": "2026-03-12"}, "end": {"date": "2026-03-13"}, "summary": "Viaje todo el dia"},
]
inf = vv.auditar(items, {"gimnasio": 3, "piscina": 1})
check(inf["total"] == 4, "verificador cuenta 4 eventos")
check(any("SOLAPE" in x for x in inf["avisos"]), "verificador detecta solape")
check(any("SIN DESCRIPCION" in x and "Gimnasio B" in x for x in inf["avisos"]), "verificador detecta falta de descripcion")
check(not any("Viaje" in x for x in inf["avisos"]), "un evento de todo el dia no se audita como horario")
check(inf["cobertura"]["gimnasio"] == (3, 3) and inf["cobertura"]["piscina"] == (1, 0), "cobertura esperada vs obtenida")
limpio = vv.auditar(items[2:], None)
check(limpio["avisos"] == [], "ventana limpia sin avisos")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    vv.imprimir(inf)
check("<- REVISAR" in buf.getvalue() and "TOTAL EN LA VENTANA: 4" in buf.getvalue(), "el informe impreso marca lo que hay que revisar")

# 8. errores esperados
check(levanta(it.norm_dia, "xyz"), "dia desconocido da error")
check(it.norm_dia("Miércoles") == "mie" and it.norm_dia("SAB") == "sab", "alias de dias en espanol")
malo = copy.deepcopy(BASE)
malo["bloques"][0]["inicio"], malo["bloques"][0]["fin"] = "10:00", "09:00"
check(levanta(it.expandir, malo, LUN, DOM), "bloque que termina antes de empezar da error")
sin = {"zona_horaria": "x"}
tmp = pathlib.Path(__file__).with_name("_tmp_rutina.json")
tmp.write_text(json.dumps(sin), encoding="utf-8")
try:
    check(levanta(it.cargar_rutina, str(tmp)), "rutina sin campos obligatorios da error")
finally:
    tmp.unlink()

# 9. el CLI: plan limpio sale 0; plan con aviso sale 1; aplicar sin token se niega
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = it.main(["plan", str(RAIZ / "templates" / "rutina-ejemplo.json"), "--desde", "2026-03-09", "--hasta", "2026-03-15"])
check(rc == 0 and "Todo en orden." in buf.getvalue(), "plan limpio sale con 0")
try:
    with contextlib.redirect_stdout(io.StringIO()):
        it.main(["aplicar", str(RAIZ / "templates" / "rutina-ejemplo.json"), "--desde", "2026-03-09", "--hasta", "2026-03-15", "--si"])
    check(False, "aplicar sin --token debe negarse")
except SystemExit as s:
    check("token" in str(s).lower(), "aplicar sin --token se niega con mensaje claro")

print("autoprueba itinerario-calendario: %s · %d comprobaciones" % ("OK" if not fallos else "FALLÓ", ok))
sys.exit(1 if fallos else 0)
