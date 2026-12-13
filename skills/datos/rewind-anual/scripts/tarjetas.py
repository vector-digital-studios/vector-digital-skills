#!/usr/bin/env python
"""tarjetas.py — 12 tarjetas verticales tipo «Wrapped» (390×720) a partir de stats.json + textos.json.

Uso:
  python tarjetas.py --stats stats.json --textos textos.json --out carpeta/ [--png] [--chrome RUTA]

Escribe carpeta/tarjetas.html (todas, una debajo de otra). Con --png, además abre cada tarjeta en Chrome sin
pantalla y guarda carpeta/t01.png … t12.png (780×1440, escala 2). Las cifras salen de stats.json; textos.json
pone lo que no se puede medir (nombres, notas manuscritas, reglas, cierre). Ejemplo: templates/textos_ejemplo.json.
Solo biblioteca estándar. Si una cifra no existe en stats.json, la tarjeta la omite en vez de inventarla.
"""
import argparse, html, json, os, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS = {"1": "lunes", "2": "martes", "3": "miércoles", "4": "jueves", "5": "viernes", "6": "sábado", "7": "domingo"}
LOGO_GENERICO = '<symbol id="v" viewBox="0 0 100 100"><circle cx="50" cy="50" r="42"/></symbol>'


def n(x, dec=0):
    """Número con punto de miles y coma decimal (es)."""
    s = f"{x:,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def e(s):
    return html.escape(str(s), quote=False)


def mano(t, extra=""):
    return f'<div class="hand" style="margin-top:22px;{extra}">{t}</div>' if t else ""


def top(num, titulo, oscuro=False):
    col = "#17181B" if oscuro else "var(--o)"
    return (f'<div class="top"><span>{e(num)} · {e(titulo)}</span>'
            f'<svg fill="{col}"><use href="#v"/></svg></div>')


def fecha_larga(iso):
    a, m, d = iso.split("-")
    return f"{int(d)} de {['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'][int(m)-1]}"


def construir(st, tx):
    notas = tx.get("notas", {})
    usuario, agente = tx.get("usuario", "Tú"), tx.get("agente", "tu agente")
    anio = tx.get("anio", st["rango"]["desde"][:4])
    S = []
    # 01 portada
    S.append(f'''<section id="t01">{top(tx.get("marca","Rewind"), "Rewind", True)}
 <div class="yr">{e(anio)}</div><div class="rw">Rewind.</div>
 <div class="sub">{e(usuario)} × {e(agente)}. Del {fecha_larga(st["primer_dia"])} al {fecha_larga(st["ultimo_dia"])}: {e(tx.get("portada_sub","todo lo que construimos juntos."))}</div>
 <div class="hand">{notas.get("t01","")}</div>
 <svg class="vv" fill="#17181B"><use href="#v"/></svg></section>''')
    # 02 presencia
    off = set(st["dias_sin_conversacion"])
    cuadros = "".join(f'<i class="{"off" if i in off else ""}"></i>' for i in range(st["dias_total"]))
    S.append(f'''<section id="t02">{top("01", "Presencia")}
 <div class="big n o">{n(st["dias_activos"])}</div>
 <div style="font-size:24px;font-weight:600;margin-top:10px;line-height:1.2">días conversando,<br>de {n(st["dias_total"])} posibles.</div>
 <div class="grid">{cuadros}</div>{mano(notas.get("t02",""))}
 <div class="foot">Cada cuadro es un día desde el {fecha_larga(st["primer_dia"])}. Naranja = hubo conversación.</div></section>''')
    # 03 conversación
    meses = st["por_mes"][-8:]
    mx = max(v for _, v in meses) or 1
    barras = "".join(f'<div class="{"hi" if v == mx else ""}" style="height:{max(4, round(100*v/mx))}%"><b>{n(v)}</b>'
                     f'<span>{MESES[int(k[5:])-1]}</span></div>' for k, v in meses)
    S.append(f'''<section id="t03">{top("02", "Conversación")}
 <div class="big n">{n(st["mensajes_usuario"])}</div>
 <div style="font-size:20px;font-weight:600;margin-top:10px">mensajes, en {n(st["conversaciones"])} conversaciones.</div>
 <div class="bars">{barras}</div>{mano(notas.get("t03",""), "margin-top:44px")}</section>''')
    # 04 reloj
    ph = st["por_hora"]; pico = max(range(24), key=lambda h: ph[h]); mph = max(ph) or 1
    reloj = "".join(f'<div class="{"p" if h == pico else ("n" if h < 5 else "")}" style="height:{max(2, round(100*v/mph))}%"></div>'
                    for h, v in enumerate(ph))
    dia_top = max(st["por_dia_semana"].items(), key=lambda kv: kv[1])
    frac = st["madrugada_0_5"] / st["mensajes_usuario"] if st["mensajes_usuario"] else 0
    S.append(f'''<section id="t04">{top("03", "Tu reloj")}
 <div style="font-size:15px;margin-top:30px" class="mu">Hora pico</div>
 <div class="big o" style="font-size:96px">{pico:02d}:00</div>
 <div class="clock">{reloj}</div>
 <div class="ax"><span>0 h</span><span>6 h</span><span>12 h</span><span>18 h</span><span>23 h</span></div>
 <div style="font-size:17px;margin-top:22px;line-height:1.4"><b style="color:#9d8cf0">{n(st["madrugada_0_5"])} mensajes</b> entre medianoche y las 5 a. m. ({n(100*frac,0)} %).</div>
 {mano(notas.get("t04", f"El {DIAS[dia_top[0]]} es el día más intenso ({n(dia_top[1])})."), "margin-top:14px")}</section>''')
    # 05 proyecto 1
    pr = st.get("proyectos") or []
    if pr:
        p1 = pr[0]; extra = tx.get("proyecto1_extra", [])
        celdas = [(n(p1[1]), "mensajes en sus conversaciones"), (n(p1[2]), "conversaciones")] + [tuple(x) for x in extra]
        celdas = celdas[:3]
        S.append(f'''<section id="t05">{top("04", "Proyecto del año")}
 <div class="rank">#1</div><h2>{e(p1[0])}</h2>
 <div class="row">{"".join(f"<div><b>{e(v)}</b>{e(l)}</div>" for v, l in celdas)}</div>
 {mano(notas.get("t05",""), "font-size:26px;margin-top:24px")}</section>''')
        subs = tx.get("subtitulos_proyectos", {})
        filas = "".join(f'<div><span class="k">{i+1}</span><span class="t">{e(p[0])}<small>{e(subs.get(p[0], str(p[2]) + " conversaciones"))}</small></span>'
                        f'<span class="v">{n(p[1])}</span></div>' for i, p in enumerate(pr[:5]))
        S.append(f'''<section id="t06">{top("05", "Top 5 del año")}
 <div style="font-size:30px;font-weight:800;letter-spacing:-.02em;margin-top:24px;line-height:1.05">Adónde se fue<br>tu energía</div>
 <div class="lst">{filas}</div>{mano(notas.get("t06",""))}
 <div class="foot">Inferido: mensajes de las conversaciones de cada tema, clasificadas por su título.</div></section>''')
    # 07 noche
    chips = "".join(f"<span>{e(c)}</span>" for c in tx.get("tareas_destacadas", []))
    vig = tx.get("vigias_activos")
    S.append(f'''<section id="t07">{top("06", "Mientras dormías")}
 <div class="moon"></div><div class="big n o">{n(st["tareas_programadas"])}</div>
 <div style="font-size:21px;font-weight:600;margin-top:8px;line-height:1.25">tareas programadas que corrieron solas.</div>
 <div style="font-size:15px;margin-top:16px;line-height:1.5" class="mu">Y además, {n(st["subagentes"])} subagentes trabajando en paralelo.{f" Hoy quedan {vig} tareas activas." if vig else ""}</div>
 <div class="chips">{chips}</div>{mano(notas.get("t07",""), "max-width:250px")}</section>''')
    # 08 máquina
    ht = dict(st["herramientas_top"])
    cel = [(n(st["acciones_herramientas"]), "acciones con herramientas"),
           (n(ht.get("terminal", 0)), "comandos en la terminal"),
           (n(ht.get("vision_analyze", 0)), "veces que miró una imagen"),
           (n(st["skills_abiertas"]), "veces que abrió una skill antes de actuar")] + [tuple(x) for x in tx.get("celdas_extra", [])]
    S.append(f'''<section id="t08">{top("07", "La sala de máquinas")}
 <div style="font-size:30px;font-weight:800;letter-spacing:-.02em;margin-top:24px;line-height:1.05">Lo que hizo<br>{e(agente)}</div>
 <div class="cells">{"".join(f"<div><b>{e(v)}</b><span>{e(l)}</span></div>" for v, l in cel[:6])}</div>
 {mano(notas.get("t08",""))}</section>''')
    # 09 modelo
    mt = st.get("modelos_top") or []
    if mt:
        a = mt[0][2]; b = mt[1][2] if len(mt) > 1 else 0
        nombres = tx.get("nombres_modelos", {})
        S.append(f'''<section id="t09">{top("08", "Cerebro de cabecera")}
 <div class="donut" style="background:conic-gradient(var(--o) 0 {a}%, #8a8b94 {a}% {a+b}%, #4a4b53 {a+b}% 100%)"><b>{n(a)}%</b></div>
 <div style="text-align:center;font-size:22px;font-weight:800;margin-top:20px">{e(nombres.get(mt[0][0], mt[0][0]))}</div>
 <div style="text-align:center;font-size:13px;margin-top:4px" class="mu">{n(mt[0][1])} de {n(st["llamadas_modelo"])} llamadas a modelos</div>
 <div class="leg"><div><i style="background:var(--o)"></i>{e(nombres.get(mt[0][0], mt[0][0]))} ({n(a)} %)</div>
 {f'<div><i style="background:#8a8b94"></i>{e(nombres.get(mt[1][0], mt[1][0]))} ({n(b)} %)</div>' if len(mt) > 1 else ""}
 <div><i style="background:#4a4b53"></i>Otros {n(st["modelos_distintos"]-2)} modelos ({n(100-a-b)} %)</div></div>
 {mano(notas.get("t09", f"Por aquí pasaron {n(st['modelos_distintos'])} modelos."), "margin-top:16px")}</section>''')
    # 10 inversión
    he, tk = st["horas_efectivas"], st["tokens"]
    S.append(f'''<section id="t10">{top("09", "Lo que invertimos")}
 <div style="font-size:15px;margin-top:28px" class="mu">Tiempo efectivo</div>
 <div class="big o" style="font-size:92px;margin-top:10px;white-space:nowrap">≈{n(he["estimado"])}<span style="font-size:28px;letter-spacing:0"> horas</span></div>
 <div style="font-size:15px;margin-top:10px;line-height:1.45">Unas {n(he["por_dia_activo"],1)} horas por día activo. Estimado con ráfagas de mensajes: rango de {n(he["rango"][0])} a {n(he["rango"][1])} h.</div>
 <div style="height:2px;background:#2e2f35;margin:26px 0"></div>
 <div style="font-size:15px" class="mu">Tokens procesados</div>
 <div class="big" style="font-size:62px;margin-top:6px">{n(tk["total"]/1e6)}<span style="font-size:22px;letter-spacing:0;font-weight:600"> millones</span></div>
 <div style="font-size:15px;margin-top:10px;line-height:1.45">El {n(tk["pct_cache"])} % releído de caché; {n(tk["output_tokens"]/1e6)} millones escritos por el agente.</div>
 {mano(notas.get("t10", f"A precio de lista, por uso: unos US$ {n(st['costo_estimado_usd'], 0)}." if st.get("costo_estimado_usd") else ""))}</section>''')
    # nivel: comparación con referencias públicas
    ref = tx.get("_referencias") or []
    ri = st.get("ritmo") or {}
    filas = []
    for r in ref:
        v = ri.get(r["metrica"])
        if v is None or not r.get("umbral"):
            continue
        x = v / r["umbral"]
        fmt = (lambda y: f"{n(y/1e6)} M") if "tokens" in r["metrica"] else (
              (lambda y: f"US$ {n(y)}") if "usd" in r["metrica"] else (lambda y: n(y, 1 if y < 100 and y % 1 else 0)))
        filas.append(f'<div><span class="t">{e(r["texto"])}<small>{e(r["grupo"])}: {fmt(r["umbral"])} · tú: {fmt(v)}'
                     f'</small></span><span class="v{" o" if x >= 1 else ""}">{n(x, 1)}×</span></div>')
    if filas:
        fuentes = sorted({r["fuente"].split(",")[0].split(" vía")[0].split(" (")[0] for r in ref})
        S.append(f'''<section id="tNIVEL" class="nivel">{top(f"{len(S):02d}", "Tu nivel")}
 <div style="font-size:30px;font-weight:800;letter-spacing:-.02em;margin-top:24px;line-height:1.05">Contra el resto<br>del mundo</div>
 <div class="cmp">{"".join(filas)}</div>{mano(notas.get("t_nivel", ""), "margin-top:12px;font-size:25px")}
 <div class="foot">Fuentes públicas: {e(", ".join(fuentes))}. Grupos distintos: referencia, no ranking.</div></section>''')
    # rendimiento: lo que produjo el uso
    rd = st.get("rendimiento") or {}
    ce = rd.get("entregas", {}); rt = rd.get("retrabajo", {}); au = rd.get("autonomia", {})
    cel = []
    if ce.get("costo_por_entrega_usd") is not None:
        cel.append((f"US$ {n(ce['costo_por_entrega_usd'], 2)}", f"por entrega ({n(ce['conversaciones_con_entrega'])} conversaciones que publicaron algo)"))
    if ce.get("pct_a_la_primera") is not None:
        cel.append((f"{n(ce['pct_a_la_primera'])} %", "de las entregas salieron sin que tuvieras que corregir"))
    if rt.get("de"):
        cel.append((f"{n(rt['pct_mensajes'], 1)} %", "de tus mensajes fueron para corregir o pedir rehacer"))
    if au.get("por_hora_usuario") is not None:
        cel.append((f"{n(au['por_hora_usuario'], 2)} h", "trabajó el sistema solo por cada hora tuya"))
    pe = (rd.get("pedido_a_entrega_min") or {}).get("mediana")
    if pe is not None:
        cel.append((f"{n(pe)} min", "del pedido a la entrega, en la mitad de los casos"))
    ip = (rd.get("idea_a_publicado_dias") or {}).get("mediana")
    if ip is not None:
        cel.append((f"{n(ip, 1)} días", "de la primera idea al primer resultado publicado, por proyecto"))
    if cel:
        S.append(f'''<section id="tREND" class="rend">{top(f"{len(S):02d}", "Lo que rindió")}
 <div style="font-size:30px;font-weight:800;letter-spacing:-.02em;margin-top:24px;line-height:1.05">No cuánto usaste,<br>sino cuánto salió</div>
 <div class="cells">{"".join(f"<div><b>{e(v)}</b><span>{e(l)}</span></div>" for v, l in cel[:6])}</div>
 {mano(notas.get("t_rend", ""), "margin-top:12px;font-size:25px")}
 <div class="foot">Estimado. Entrega = acción que publica algo; corrección = mensaje tipo «corrige», «está mal».</div></section>''')
    # perfil
    reglas = "".join(f"<p>{e(r)}</p>" for r in tx.get("reglas", []))
    S.append(f'''<section id="tPERFIL" class="perfil">{top(f"{len(S):02d}", "Tu perfil " + str(anio), True)}
 <h2>{tx.get("perfil_titulo", "El que construye<br>de madrugada.")}</h2>
 <div class="rules">{reglas}</div>
 <div class="foot" style="color:#17181B;font-size:12px;line-height:1.5">{e(tx.get("perfil_pie", ""))}</div></section>''')
    # 12 cierre
    S.append(f'''<section id="tCIERRE" class="cierre"><svg fill="var(--o)"><use href="#v"/></svg>
 <h2>{tx.get("cierre_titulo", str(int(anio)+1) + " empieza<br>con ventaja.")}</h2>
 <p>{e(tx.get("cierre_texto", ""))}</p>{mano(tx.get("firma", ""), "font-size:30px;margin-top:28px")}</section>''')
    k = iter(range(1, 100))
    S = [re.sub(r'<section id="t[A-Z0-9]+"', lambda m: f'<section id="t{next(k):02d}"', x, count=1) for x in S]
    css = open(os.path.join(AQUI, "..", "templates", "estilo.css"), encoding="utf-8").read()
    if tx.get("color"):
        css = css.replace("--o:#FF6A00", "--o:" + tx["color"])
    logo = tx.get("logo_symbol") or LOGO_GENERICO
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=390">'
            '<link href="https://fonts.googleapis.com/css2?family=Sora:wght@300;400;600;800&family=Caveat:wght@600;700&display=swap" rel="stylesheet">'
            f'<style>{css}\nsection.solo{{display:none}}</style></head><body>'
            f'<svg width="0" height="0" style="position:absolute"><defs>{logo}</defs></svg>\n'
            + "\n".join(S) +
            '\n<script>const q=new URLSearchParams(location.search).get("c");'
            'if(q)document.querySelectorAll("section").forEach(s=>{if(s.id!==q)s.style.display="none"});</script>'
            '</body></html>')


def buscar_chrome(dada):
    cands = [dada, os.environ.get("CHROME"), shutil.which("chrome"), shutil.which("google-chrome"),
             shutil.which("chromium"), shutil.which("msedge"),
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    return next((c for c in cands if c and os.path.exists(c)), None)


def png(html_path, out, chrome, ids):
    url = "file:///" + os.path.abspath(html_path).replace("\\", "/")
    perfil = os.path.join(out, ".perfil_chrome")
    for i in ids:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={perfil}",
                        "--force-device-scale-factor=2", "--window-size=390,720", "--virtual-time-budget=6000",
                        f"--screenshot={os.path.join(out, i + '.png')}", f"{url}?c={i}"],
                       check=True, capture_output=True, timeout=90)
    shutil.rmtree(perfil, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", required=True); ap.add_argument("--textos", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--png", action="store_true"); ap.add_argument("--chrome")
    ap.add_argument("--referencias", help="JSON de comparación pública (por defecto templates/referencias.json)")
    ap.add_argument("--sin-referencias", action="store_true", help="omite la tarjeta «Tu nivel»")
    a = ap.parse_args(argv)
    st = json.load(open(a.stats, encoding="utf-8")); tx = json.load(open(a.textos, encoding="utf-8"))
    ruta_ref = a.referencias or os.path.join(AQUI, "..", "templates", "referencias.json")
    if "_referencias" not in tx and os.path.exists(ruta_ref) and not a.sin_referencias:
        tx["_referencias"] = json.load(open(ruta_ref, encoding="utf-8")).get("comparaciones", [])
    if st.get("vacio"):
        print("sin mensajes en el rango: no hay Rewind que contar"); return 2
    os.makedirs(a.out, exist_ok=True)
    doc = construir(st, tx)
    hp = os.path.join(a.out, "tarjetas.html")
    open(hp, "w", encoding="utf-8").write(doc)
    ids = [x.split('"')[0] for x in doc.split('<section id="')[1:]]
    print(json.dumps({"html": hp, "tarjetas": len(ids)}))
    if a.png:
        ch = buscar_chrome(a.chrome)
        if not ch:
            print("no encontré Chrome/Edge: abre tarjetas.html y captura a mano"); return 3
        png(hp, a.out, ch, ids)
        print(json.dumps({"png": [i + ".png" for i in ids]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
