#!/usr/bin/env python
"""arbol_anim.py — Yggdrasil animado = estado del gateway (capa sobre el estrado del salón).

  arbol_vivo.webp  : la brasa del árbol respira como lava (ola de luz que sube por raíces y tronco)
  arbol_helado.webp: el hielo destella; cada tanto una ráfaga de escarcha recorre el árbol
Solo contiene los píxeles del árbol (resto transparente): se coloca encima de a.webp / a_frio.webp.
Las coordenadas (caja del árbol, huecos de los tronos) son las del arte de 384x350 de la demo: ajústalas
si cambias el arte.
Uso: python arbol_anim.py demo/assets/workshop/salon2 [--salida carpeta]
Requisitos: pillow, numpy. Licencia MIT.
"""
import argparse, colorsys, math, os, random
from PIL import Image
import numpy as np

X0, Y0, X1, Y1 = 70, 0, 320, 200            # caja (px de arte 384x350)
N, MS = 32, 90


def mask_vivo(a):
    m = np.zeros(a.shape[:2], bool)
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            if any(abs(x - tx) <= 8 and abs(y - ty) <= 14 for tx, ty in [(131, 132), (255, 134)]): continue
            if ((x - 195) / 118) ** 2 + ((y - 95) / 108) ** 2 > 1: continue
            r, g, b = a[y, x] / 255.0
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            per = 150 <= x <= 250 and 118 <= y <= 198
            if (h < 0.16 or h > 0.97) and s > 0.35 and (v > 0.86 if per else v > 0.45): m[y, x] = True
    return m

def guardar(frames, ruta):
    frames[0].save(ruta, save_all=True, append_images=frames[1:], duration=MS, loop=0, lossless=True, method=4)


ap = argparse.ArgumentParser(description='Anima el Yggdrasil (gateway vivo / helado)')
ap.add_argument('carpeta', help='carpeta salon2 con a.webp y a_frio.webp')
ap.add_argument('--salida', help='carpeta de salida (por defecto, la misma)')
args = ap.parse_args()
D = args.carpeta
OUT = args.salida or D
a = np.array(Image.open(os.path.join(D, 'a.webp')).convert('RGB')).astype(np.float32)
fz = np.array(Image.open(os.path.join(D, 'a_frio.webp')).convert('RGB')).astype(np.float32)
m = mask_vivo(a)
ys, xs = np.nonzero(m)
mh = np.zeros_like(m); mh[Y0:Y1, X0:X1] = (np.abs(fz - a).sum(-1) > 30)[Y0:Y1, X0:X1] & (fz[..., 2] > fz[..., 0] + 20)[Y0:Y1, X0:X1]
hy, hx = np.nonzero(mh)
rnd = np.random.RandomState(3); fase = rnd.rand(*m.shape) * 0.6
LAVA = np.array([(120, 24, 8), (190, 52, 10), (240, 100, 20), (255, 160, 40), (255, 214, 90), (255, 246, 190)], np.float32)

viv, hel = [], []
for f in range(N):
    t = f / N
    # ola: sube desde las raíces (y alto) hacia la copa; + titileo propio por píxel
    ola = 0.5 + 0.5 * np.sin(2 * math.pi * (t * 2) + ys * 0.09 + fase[ys, xs] * 2 * math.pi * 0.3)
    lum = a[ys, xs].mean(-1) / 255.0
    nivel = np.clip(lum * 0.55 + ola * 0.65 - 0.1, 0, 0.999) * (len(LAVA) - 1)
    i0 = nivel.astype(int); fr_ = nivel - i0
    col = LAVA[i0] * (1 - fr_[:, None]) + LAVA[np.minimum(i0 + 1, len(LAVA) - 1)] * fr_[:, None]
    capa = np.zeros((350, 384, 4), np.uint8)
    capa[ys, xs, :3] = col.astype(np.uint8); capa[ys, xs, 3] = 255
    viv.append(Image.fromarray(capa[Y0:Y1, X0:X1], 'RGBA'))
    # helado: brillo frío que recorre + ráfaga de escarcha (f 20-27) + destellos
    capa = np.zeros((350, 384, 4), np.uint8)
    base = fz[hy, hx]
    barrido = np.exp(-((hy - (Y1 - (t * 1.3 % 1.3) * (Y1 + 40))) / 14.0) ** 2)
    rafaga = max(0.0, 1 - abs(f - 23) / 4.0)
    k = 0.85 + 0.5 * barrido + 0.6 * rafaga
    c = np.clip(base * k[:, None] + np.array([30, 50, 70]) * (barrido + rafaga)[:, None], 0, 255)
    capa[hy, hx, :3] = c.astype(np.uint8); capa[hy, hx, 3] = 255
    r2 = random.Random(f)
    for _ in range(10 + int(30 * rafaga)):   # destellos de escarcha (cruz de 1 px)
        j = r2.randrange(len(hy)); y, x = hy[j], hx[j]
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= y + dy < 350 and 0 <= x + dx < 384: capa[y + dy, x + dx] = (240, 250, 255, 255)
    hel.append(Image.fromarray(capa[Y0:Y1, X0:X1], 'RGBA'))

guardar(viv, os.path.join(OUT, 'arbol_vivo.webp')); guardar(hel, os.path.join(OUT, 'arbol_helado.webp'))
print(len(ys), 'píxeles de árbol')
