#!/usr/bin/env python
"""anim_estados.py — da vida a los estados fijos de cada puesto (pendiente / realizado / error / dormido).

Entrada: sprites estáticos RGBA de 256x256 «al aire» (fondo transparente) llamados <oficio>_<estado>.webp.
Salida : <oficio>_<estado>_anim.webp (24 fotogramas, 10 fps, bucle limpio, sin pérdida).
Efectos (solo se SUMAN al arte, nunca lo redibujan; exagerados para leerse a 300 px):
  pendiente: el ámbar late + chispas ámbar que suben
  realizado: verde/oro late + destellos + ✓ GRANDE en disco verde que late (esquina superior derecha)
  error    : el rojo parpadea + brasas que suben
  dormido  : se re-ilumina el arte nocturno + Z grandes con contorno que suben y crecen
Uso:
  python anim_estados.py --entrada demo/assets/workshop/aldea --salida /tmp/anim [oficio ...]
  (sin oficios = los 10; --muestras carpeta guarda un PNG del fotograma central para revisar)
Requisitos: pillow, numpy. Licencia MIT.
"""
import argparse, math, os, random
from PIL import Image
import numpy as np

SLUGS = ['herreria', 'telar', 'atalaya', 'pintor', 'escaldo', 'hnefatafl', 'tesoro', 'consejo', 'cuerno', 'astillero']
ESTADOS = ['pendiente', 'realizado', 'error', 'dormido']
N, MS = 24, 100
ENT = '.'


def hsv_arr(a):
    r, g, b = [a[..., i] / 255.0 for i in range(3)]
    mx, mn = np.max(a[..., :3], -1) / 255.0, np.min(a[..., :3], -1) / 255.0
    d = mx - mn + 1e-9
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0)
    return h, s, mx

def pulso(f):  # 0..1..0 en el bucle
    return 0.5 - 0.5 * math.cos(2 * math.pi * f / N)

def put(a, x, y, c):
    if 0 <= x < 256 and 0 <= y < 256: a[y, x, :3] = c

def z_glyph(a, x, y, s, c, g=5):  # Z de trazo g px
    for i in range(s):
        for t in range(g):
            put(a, x + i, y + t, c); put(a, x + i, y + s - 2 + t, c)
            put(a, x + s - 1 - i, y + i + t if i + t < s else y + s - 1, c)

def check(a, cx, cy, r, f):  # disco verde con ✓ blanco grueso, latiendo
    rr = r + (1 if pulso(f) > 0.5 else 0)
    for y in range(cy - rr - 2, cy + rr + 3):
        for x in range(cx - rr - 2, cx + rr + 3):
            d = math.hypot(x - cx, y - cy)
            if d <= rr + 2 and d > rr: put(a, x, y, (20, 60, 34))
            elif d <= rr: put(a, x, y, (61, 220, 132) if d < rr - 2 else (40, 170, 96))
    pts = [(-0.55, 0.0), (-0.15, 0.42), (0.6, -0.45)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for k in range(40):
            t = k / 39; x = cx + (x0 + (x1 - x0) * t) * rr; y = cy + (y0 + (y1 - y0) * t) * rr
            for dx in range(-2, 2):
                for dy in range(-2, 2): put(a, int(x) + dx, int(y) + dy, (255, 255, 255))

def chispa(a, x, y, c, big=False):
    put(a, x, y, c)
    if big:
        for d in (1, 2): put(a, x + d, y, c); put(a, x - d, y, c); put(a, x, y + d, c); put(a, x, y - d, c)

def animar(slug, est, base_rgba=None):
    # base = sprite «al aire» del salón (RGBA, ya recortado por build_assets) → los efectos se suman encima
    im = base_rgba if base_rgba is not None else Image.open(os.path.join(ENT, f'{slug}_{est}.webp')).convert('RGBA')
    full = np.array(im).astype(np.float32)
    base = full[..., :3]; alfa = full[..., 3]
    if est == 'dormido':   # el arte de noche es muy oscuro: se re-ilumina (gamma) y se templa el azul, conservando la paleta nocturna
        base = 255.0 * (base / 255.0) ** 0.55
        base[..., 0] *= 1.08; base[..., 2] *= 0.94; base = np.clip(base, 0, 255)
    h, s, v = hsv_arr(base)
    rnd = random.Random(sum(map(ord, slug + est)))
    vis = alfa > 0
    if est == 'pendiente': m = (h > 0.06) & (h < 0.15) & (s > 0.45) & (v > 0.55) & vis
    elif est == 'realizado': m = (((h > 0.22) & (h < 0.45)) | ((h > 0.10) & (h < 0.17))) & (s > 0.4) & (v > 0.5) & vis
    elif est == 'error': m = ((h < 0.04) | (h > 0.95)) & (s > 0.5) & (v > 0.45) & vis
    else: m = np.zeros_like(vis)
    ys, xs = np.nonzero(vis)
    top = int(ys.min()) if len(ys) else 40
    x0, x1 = (int(xs.min()), int(xs.max())) if len(xs) else (40, 216)
    parts = [(rnd.randint(x0 + 6, x1 - 6), rnd.randint(0, N - 1), rnd.randint(2, 4)) for _ in range(9)]
    frames = []
    for f in range(N):
        p = pulso(f)
        a = base.copy()
        k = 0.78 + 0.4 * p if est != 'error' else (0.7 + 0.5 * p) * (0.85 if f % 6 == 3 else 1.0)
        a[m] = np.clip(a[m] * k, 0, 255)
        rgba_ = np.dstack([a, alfa]).astype(np.uint8)
        al = rgba_  # put() escribe RGB; marcamos alfa a mano
        def P(x, y, c, big=False):
            for dx, dy in ([(0, 0)] + ([(1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)] if big else [])):
                X, Y = x + dx, y + dy
                if 0 <= X < 256 and 0 <= Y < 256: al[Y, X] = (*c, 255)
        if est == 'pendiente':
            for x, ph, sp in parts:
                t = (f + ph) % N; y = 236 - t * 8
                if y > 4: P(x, y, (255, 176, 32), t % 8 == 0)
        elif est == 'realizado':
            for i, (x, ph, sp) in enumerate(parts):
                if (f + ph) % 12 < 4: P(x, max(4, top - 8) + (ph * 37) % 150, (255, 230, 120) if i % 2 else (210, 255, 220), True)
            # ✓ grande en disco verde (esquina superior derecha del sprite), late
            cx, cy = min(232, x1 + 4), max(26, top + 6)
            tmp = al[..., :3].copy(); before = tmp.copy()
            check(tmp, cx, cy, 20, f)
            ch = np.any(tmp != before, -1)
            al[..., :3][ch] = tmp[ch]; al[..., 3][ch] = 255
        elif est == 'error':
            for x, ph, sp in parts:
                t = (f + ph) % N; y = 240 - t * 8 - sp
                if y > 4: P(x + (t // 3) % 3 - 1, y, (255, 120, 40) if t % 3 else (255, 77, 79), t % 9 == 0)
        else:  # dormido: Z que suben y crecen (con contorno oscuro) + respiración 1 px
            for j in range(2):
                t = (f + j * 12) % N
                if t >= N - 3: continue
                sz = 26 + t; zx = min(256 - sz - 4, x1 - 70 + t * 2); zy = max(2, top + 30 - t * 5)
                tmp = al[..., :3].copy(); before = tmp.copy()
                for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)): z_glyph(tmp, zx + ox, zy + oy, sz, (24, 30, 60))
                z_glyph(tmp, zx, zy, sz, (235, 242, 255) if t < N - 7 else (150, 170, 220))
                ch = np.any(tmp != before, -1)
                al[..., :3][ch] = tmp[ch]; al[..., 3][ch] = 255
        frames.append(Image.fromarray(al, 'RGBA'))
    return frames

def guardar(frames, ruta):
    frames[0].save(ruta, save_all=True, append_images=frames[1:], duration=MS, loop=0, lossless=True, method=4)
    return os.path.getsize(ruta) // 1024


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Anima los estados fijos de los puestos del salón')
    ap.add_argument('oficios', nargs='*', default=SLUGS)
    ap.add_argument('--entrada', required=True, help='carpeta con <oficio>_<estado>.webp')
    ap.add_argument('--salida', required=True)
    ap.add_argument('--estados', default=','.join(ESTADOS))
    ap.add_argument('--muestras', help='carpeta para PNG de revisión (opcional)')
    a = ap.parse_args()
    ENT = a.entrada
    os.makedirs(a.salida, exist_ok=True)
    tot = 0
    for slug in a.oficios:
        for est in a.estados.split(','):
            fr = animar(slug, est)
            tot += guardar(fr, os.path.join(a.salida, f'{slug}_{est}_anim.webp'))
            if a.muestras:
                os.makedirs(a.muestras, exist_ok=True)
                fr[N // 2].save(os.path.join(a.muestras, f'{slug}_{est}.png'))
    print('total KB', tot)
