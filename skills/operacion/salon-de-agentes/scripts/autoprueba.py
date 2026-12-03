#!/usr/bin/env python
"""autoprueba.py — pruebas sin red ni llaves del Salón de agentes. Sale 0 si todo va bien.

1. El JSON de la demo (demo/data/workshop.json y workshop_caido.json) cumple el esquema.
2. generar_datos.py construye un JSON válido desde el ejemplo y clasifica oficios por palabras clave.
3. Existen los assets clave (JS, CSS, fuentes con licencia, tramos del salón, sprites y animaciones).
"""
import json, os, sys
from datetime import datetime, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DEMO = os.path.join(RAIZ, "demo")
sys.path.insert(0, AQUI)
import generar_datos as g  # noqa: E402

fallos = []


def check(cond, msg):
    print(("ok   " if cond else "FALLA ") + msg)
    if not cond:
        fallos.append(msg)


# 1. datos de la demo
for nombre, vivo in (("workshop.json", True), ("workshop_caido.json", False)):
    d = json.load(open(os.path.join(DEMO, "data", nombre), encoding="utf-8"))
    check(not g.validar(d), f"{nombre} cumple el esquema")
    check(d.get("gateway", {}).get("vivo") is vivo, f"{nombre}: gateway.vivo = {vivo}")
    estados = {c["estado"] for c in d["chats"]}
    check(set(g.ESTADOS.values()) <= estados, f"{nombre}: aparecen los 5 estados")

# 2. generador
ej = json.load(open(os.path.join(DEMO, "data", "sesiones_ejemplo.json"), encoding="utf-8"))
ahora = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
d = g.construir(ej, ahora=ahora)
check(not g.validar(d), "generar_datos produce JSON válido")

# trabajo en segundo plano: proceso de fondo = trabajando SIN aprendices; subagente real = aprendiz
_fb = g.construir([{"id": "p", "nombre": "Proceso", "estado": "realizado", "procesos_fondo": 1, "ultima_actividad": "-5m"},
                   {"id": "s", "nombre": "Sub", "estado": "realizado", "subagentes": 2, "ultima_actividad": "-5m"},
                   {"id": "z", "nombre": "Viejo", "estado": "realizado", "procesos_fondo": 1, "ultima_actividad": "-5d"},
                   {"id": "a", "nombre": "Cerrado", "estado": "realizado", "procesos_fondo": 1, "archivado": True}])
_c = {c["id"]: c for c in _fb["chats"]}
check(_c["p"]["estado"] == "En proceso" and _c["p"]["subagentes"] == 0, "proceso de fondo: trabajando sin aprendices")
check(_c["s"]["estado"] == "En proceso" and _c["s"]["subagentes"] == 2, "subagentes reales: trabajando con aprendices")
check(_c["z"]["estado"] == "En proceso", "trabajo de fondo vence a Dormido")
check(_c["a"]["estado"] == "Realizado" and _c["a"]["procesos_fondo"] == 0, "archivado ignora trabajo de fondo")
# trabajo despegado por entorno (necesita psutil; si no está, se omite y se dice)
try:
    import psutil, subprocess as _sp, time as _t
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import trabajo_fondo as _tf
    _e = dict(os.environ, SALON_PRUEBA_CHAT="chat-prueba")
    _vivo = _sp.Popen([sys.executable, "-c", "import time; time.sleep(30)"], env=_e)
    _srv = _sp.Popen([sys.executable, "-m", "http.server", "8798", "--bind", "127.0.0.1"], env=dict(_e, SALON_PRUEBA_CHAT="chat-servidor"),
                     stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    _t.sleep(1.5)
    _r = _tf.contar_por_entorno("SALON_PRUEBA_CHAT", "NO_EXISTE")
    check(_r.get("chat-prueba", {}).get("procesos_fondo") == 1, "trabajo despegado vivo cuenta")
    check("chat-servidor" not in _r, "un servidor de larga vida no cuenta")
    _vivo.kill(); _srv.kill(); _vivo.wait(); _srv.wait(); _t.sleep(0.5)
    check("chat-prueba" not in _tf.contar_por_entorno("SALON_PRUEBA_CHAT", "NO_EXISTE"), "trabajo terminado no cuenta")
except ImportError:
    print("  (omitida: prueba de trabajo despegado, falta psutil)")
check(d["resumen"]["vivos"] + d["resumen"]["archivados"] == len(ej["sesiones"]), "resumen cuadra con las sesiones")
claves = {c["estacion_clave"] for c in d["chats"]}
check(len(claves) == 10, f"el ejemplo cubre los 10 oficios ({len(claves)})")
check(g.clasificar("Forja de la API")[0] == "codigo", "clasifica 'Forja de la API' → codigo")
check(g.clasificar("Canto del Newsletter")[0] == "textos", "clasifica 'Canto del Newsletter' → textos")
mini = g.construir([{"id": "x", "nombre": "Prueba", "estado": "en_proceso", "ultima_actividad": "-5d"},
                    {"id": "y", "nombre": "Vieja", "estado": "realizado", "ultima_actividad": "-5d"}], ahora=ahora)
check(mini["chats"][0]["estado"] == "En proceso", "en proceso nunca se duerme")
check(mini["chats"][1]["estado"] == "Dormido", "inactivo > 72 h → Dormido")
try:
    g.construir([{"id": "z", "nombre": "Mal", "estado": "inventado"}], ahora=ahora)
    check(False, "rechaza estados desconocidos")
except ValueError:
    check(True, "rechaza estados desconocidos")

# 3. assets
A = os.path.join(DEMO, "assets", "workshop")
claves_assets = ["../../index.html", "../../js/workshop.js", "../../css/workshop.css", "manifest.json",
                 "salon2/Jersey15-Regular.ttf", "salon2/Jersey10-Regular.ttf", "salon2/OFL.txt",
                 "salon2/a.webp", "salon2/a_frio.webp", "salon2/arbol_vivo.webp", "salon2/arbol_helado.webp",
                 "salon2/t.webp", "salon2/b.webp", "salon2/bt.webp", "salon2/c.webp", "salon2/cama.webp", "salon2/salon2.json"]
for slug in ["herreria", "telar", "atalaya", "pintor", "escaldo", "hnefatafl", "tesoro", "consejo", "cuerno", "astillero"]:
    claves_assets += [f"aldea/{slug}_en_proceso.webp", f"aldea/{slug}_realizado_anim.webp", f"aldea/{slug}_dormido_anim.webp",
                      f"aldea/{slug}_pendiente_anim.webp", f"aldea/{slug}_error_anim.webp"]
falta = [f for f in claves_assets if not os.path.exists(os.path.join(A, f))]
check(not falta, f"existen los {len(claves_assets)} assets clave" + (f" (faltan: {falta})" if falta else ""))
m = json.load(open(os.path.join(A, "manifest.json"), encoding="utf-8"))
falta_m = [f for f in m["archivos"] if not os.path.exists(os.path.join(A, f))]
check(not falta_m, "todo lo del manifiesto existe")

print("\n" + ("TODO OK" if not fallos else f"{len(fallos)} FALLOS"))
sys.exit(1 if fallos else 0)
