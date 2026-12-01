#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verificar_ventana.py · lee una ventana del calendario DE VUELTA desde la API y la audita.

Uso:
    python verificar_ventana.py --token token.json 2026-03-02T00:00:00-05:00 2026-03-16T00:00:00-05:00
    python verificar_ventana.py --token token.json <min> <max> --expect gimnasio=6,piscina=4
    python verificar_ventana.py --archivo eventos.json <min> <max>      # sin red: eventos ya descargados

Reporta: total, eventos por dia, solapamientos, eventos sin descripcion y la cobertura por palabra
clave (--expect). Por que existe: crear 240 eventos y revisarlos "a ojo" es no verificar. Este script
se corre SIEMPRE despues de escribir, y su salida va en el reporte al usuario.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import date


def listar_ventana(srv, lo, hi):
    """Pagina hasta agotar: la API corta en 2500 por pagina y algunos CLI en 25."""
    items, token = [], None
    while True:
        r = srv.events().list(calendarId="primary", timeMin=lo, timeMax=hi, singleEvents=True,
                              orderBy="startTime", maxResults=2500, pageToken=token).execute()
        items.extend(r.get("items", []))
        token = r.get("nextPageToken")
        if not token:
            return items


def auditar(items, expect=None):
    """Nucleo puro: recibe eventos con la forma de la API y devuelve un informe (dict)."""
    por_dia = defaultdict(list)
    for ev in items:
        s = ev["start"].get("dateTime", ev["start"].get("date"))
        e = ev["end"].get("dateTime", ev["end"].get("date"))
        por_dia[s[:10]].append({
            "ini": s[11:16] if "T" in s else None, "fin": e[11:16] if "T" in e else None,
            "titulo": ev.get("summary", ""), "desc": (ev.get("description") or "").strip(),
            "todo_el_dia": "T" not in s,
        })
    avisos = []
    for dia in sorted(por_dia):
        evs = sorted([x for x in por_dia[dia] if not x["todo_el_dia"]], key=lambda x: x["ini"])
        previo = None
        for x in evs:
            if previo and x["ini"] < previo["fin"]:
                avisos.append("%s: SOLAPE %s-%s %s  vs  %s-%s %s" % (
                    dia, previo["ini"], previo["fin"], previo["titulo"], x["ini"], x["fin"], x["titulo"]))
            if previo is None or x["fin"] > previo["fin"]:
                previo = x
        for x in evs:
            if not x["desc"]:
                avisos.append("%s: SIN DESCRIPCION -> %s" % (dia, x["titulo"]))
    cobertura = {}
    planos = [x for dia in por_dia for x in por_dia[dia]]
    for clave, quiero in (expect or {}).items():
        tengo = sum(1 for x in planos if clave in x["titulo"].lower())
        cobertura[clave] = (quiero, tengo)
    return {
        "total": len(items),
        "por_dia": {d: len(v) for d, v in sorted(por_dia.items())},
        "avisos": avisos,
        "cobertura": cobertura,
        "repetidos": Counter(x["titulo"] for x in planos).most_common(15),
    }


def imprimir(inf):
    print("TOTAL EN LA VENTANA: %d" % inf["total"])
    if inf["cobertura"]:
        print("\n=== COBERTURA ESPERADA ===")
        for k, (quiero, tengo) in inf["cobertura"].items():
            print("  %-22s esperado=%3d obtenido=%3d  %s" % (k, quiero, tengo, "OK" if quiero == tengo else "<- REVISAR"))
    print("\n=== AVISOS: %d ===" % len(inf["avisos"]))
    for a in inf["avisos"]:
        print("  AVISO " + a)
    if not inf["avisos"]:
        print("  Todo en orden.")
    print("\n=== EVENTOS POR DIA ===")
    for d, n in inf["por_dia"].items():
        print("  %s (%s): %d eventos" % (d, date.fromisoformat(d).strftime("%a"), n))
    print("\n=== TITULOS MAS REPETIDOS ===")
    for t, n in inf["repetidos"]:
        print("  %4d  %s" % (n, t))


def main(argv=None):
    p = argparse.ArgumentParser(description="Audita una ventana del calendario leyendola de vuelta")
    p.add_argument("minimo", help="ISO 8601 con zona, p. ej. 2026-03-02T00:00:00-05:00")
    p.add_argument("maximo")
    p.add_argument("--token", help="google_token.json")
    p.add_argument("--archivo", help="JSON con eventos ya descargados (sin red)")
    p.add_argument("--expect", help="clave=cantidad,clave=cantidad (cobertura por palabra del titulo)")
    a = p.parse_args(argv)
    expect = {}
    if a.expect:
        for par in a.expect.split(","):
            k, v = par.split("=")
            expect[k.strip().lower()] = int(v)
    if a.archivo:
        with open(a.archivo, encoding="utf-8") as f:
            items = json.load(f)
    elif a.token:
        sys.path.insert(0, __file__.rsplit("verificar_ventana.py", 1)[0])
        from itinerario import servicio
        items = listar_ventana(servicio(a.token), a.minimo, a.maximo)
    else:
        sys.exit("Indica --token (API) o --archivo (sin red).")
    inf = auditar(items, expect)
    imprimir(inf)
    return 1 if inf["avisos"] or any(q != t for q, t in inf["cobertura"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
