#!/usr/bin/env python
"""manifiesto.py — regenera assets/workshop/manifest.json (lista de medios existentes que la web puede pedir).

Uso: python manifiesto.py [carpeta_assets_workshop]   (por defecto: ../demo/assets/workshop)
Licencia MIT.
"""
import datetime, json, os, sys

A = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo", "assets", "workshop")
arch = sorted(f for f in os.listdir(A) if f.endswith((".mp4", ".jpg")))
for sub in ("aldea", "salon", "salon2"):
    if os.path.isdir(os.path.join(A, sub)):
        arch += sorted(f"{sub}/{f}" for f in os.listdir(os.path.join(A, sub)) if f.endswith((".webp", ".png", ".json")))
json.dump({"generado": datetime.datetime.now().isoformat(timespec="seconds"), "archivos": arch},
          open(os.path.join(A, "manifest.json"), "w", encoding="utf-8"), indent=1)
print(len(arch), "archivos en el manifiesto")
