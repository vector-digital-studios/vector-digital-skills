"""galeria_gifs.py · genera los GIF de documentación: una tira por estación con sus 5 estados animados.

uso: python scripts/galeria_gifs.py [--demo demo] [--out docs/anim] [--fuente ruta.ttf]
Requiere Pillow y ffmpeg en el PATH.
"""
import argparse, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

EST = [('en_proceso', 'En proceso', (255, 106, 0)), ('pendiente', 'Pendiente', (255, 176, 32)),
       ('realizado', 'Realizado', (61, 220, 132)), ('error', 'Error', (255, 77, 79)), ('dormido', 'Dormido', (110, 150, 230))]
OFI = [('herreria', 'Herrería · código'), ('telar', 'Telar · video'), ('atalaya', 'Atalaya · investigación'),
       ('pintor', 'Pintor · diseño'), ('escaldo', 'Escaldo · textos'), ('hnefatafl', 'Hnefatafl · juegos'),
       ('tesoro', 'Tesoro · finanzas'), ('consejo', 'Consejo · estrategia'), ('cuerno', 'Cuerno · voz y música'),
       ('astillero', 'Astillero · sistema')]
FPS, SEG, P = 10, 2.4, 200          # 10 fps, 2,4 s de bucle, panel de 200 px
BG = (20, 18, 18)


def cuadros_webp(p):
    im = Image.open(p); out = []
    for i in range(getattr(im, 'n_frames', 1)):
        im.seek(i); out.append(im.convert('RGBA').resize((P, P), Image.NEAREST))
    return out


def cuadros_mp4(p, tmp):
    d = os.path.join(tmp, os.path.basename(p)); os.makedirs(d, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-t', str(SEG), '-vf', f'fps={FPS},scale={P}:{P}:flags=neighbor',
                    os.path.join(d, 'f%03d.png')], check=True)
    return [Image.open(os.path.join(d, f)).convert('RGBA') for f in sorted(os.listdir(d))]


def a_gif(cuadros, destino, tmp):
    d = tempfile.mkdtemp(dir=tmp)
    for i, c in enumerate(cuadros): c.save(os.path.join(d, f'f{i:03d}.png'))
    pal = os.path.join(d, 'pal.png'); src = os.path.join(d, 'f%03d.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', src, '-vf', 'palettegen=max_colors=128:stats_mode=full', pal], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', src, '-i', pal, '-lavfi',
                    'paletteuse=dither=none', '-loop', '0', destino], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--demo', default='demo'); ap.add_argument('--out', default='docs/anim'); ap.add_argument('--fuente', default=None)
    a = ap.parse_args()
    w = os.path.join(a.demo, 'assets', 'workshop'); os.makedirs(a.out, exist_ok=True)
    fuente = a.fuente or os.path.join(w, 'salon2', 'Jersey15-Regular.ttf')
    fT, fE = ImageFont.truetype(fuente, 30), ImageFont.truetype(fuente, 24)
    n = int(FPS * SEG); tmp = tempfile.mkdtemp()
    for slug, titulo in OFI:
        pistas = []
        for est, _, _ in EST:
            mp4 = os.path.join(w, f'{slug}_{est}.mp4')
            if est == 'en_proceso' or (not os.path.exists(os.path.join(w, 'aldea', f'{slug}_{est}_anim.webp')) and os.path.exists(mp4)):
                pistas.append(cuadros_mp4(mp4, tmp))
            else:
                pistas.append(cuadros_webp(os.path.join(w, 'aldea', f'{slug}_{est}_anim.webp')))
        W, H = 5 * P + 6 * 8, P + 80
        cuadros = []
        for k in range(n):
            c = Image.new('RGBA', (W, H), BG + (255,)); d = ImageDraw.Draw(c)
            d.text((10, 6), titulo, font=fT, fill=(240, 228, 210))
            for j, (est, nom, col) in enumerate(EST):
                x = 8 + j * (P + 8); y = 40
                d.rectangle((x - 2, y - 2, x + P + 1, y + P + 1), outline=col, width=2)
                fr = pistas[j][k % len(pistas[j])]; c.paste(fr, (x, y), fr)
                d.text((x + P // 2, y + P + 20), nom, font=fE, fill=col, anchor='mm')
            cuadros.append(c.convert('RGB'))
        destino = os.path.join(a.out, f'{slug}.gif'); a_gif(cuadros, destino, tmp)
        print(destino, os.path.getsize(destino) // 1024, 'KB')


if __name__ == '__main__':
    main()
