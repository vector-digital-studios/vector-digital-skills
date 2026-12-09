"""luz.py — compensación de EXPOSICIÓN antes de comparar cuadros (necesita OpenCV y numpy).

Por qué existe: al atardecer (o cuando la auto-exposición reajusta) toda la escena cambia de brillo
por un FACTOR (p. ej. ×0,5). Restar el cuadro crudo deja píxeles «movidos» que solo cambiaron de
brillo; si la parte clara cruza el umbral y el cambio no llega a la fracción global, se manda como
movimiento. Caso real: 30.455 px «cambiados» que SOLO BAJARON de brillo; compensando la ganancia
quedaron en 0. Y el defecto opuesto: «persona + atardecer» superaba el 45 % y se suprimía como luz
(el sistema quedaba ciego ante la persona).

Idea: la luz multiplica el cuadro por un factor que varía SUAVEMENTE de un punto a otro (degradado);
una persona es un objeto compacto cuyo cociente no sigue ese degradado. Se estima la ganancia por
BLOQUES, se sustituye la de los bloques anómalos (los que ocupa un objeto) por la de su entorno, se
interpola a todo el cuadro, se divide y se compara.

Límites medidos (no se ocultan): un rayo de sol LOCAL con bordes duros no queda del todo absorbido
(por eso `decision.py` pide confirmación en un 2.º cuadro); una persona pequeña/lejana (<~13 % del
cuadro) no supera el área mínima, igual que sin compensar.
"""
import cv2
import numpy as np

MIN_REF, MAX_REF = 12, 240       # píxeles usables para estimar: ni negros (ruido)
MIN_CUR, MAX_CUR = 5, 250        # ni quemados (un píxel saturado no registra cambio)
MIN_MUESTRAS = 2000
LIMITES_GANANCIA = (0.2, 5.0)    # factores absurdos = cámara tapada: se ignoran
PISO_DIFERENCIA = 20.0           # niveles de gris (de 255) que debe cambiar un píxel TRAS compensar. Medido en un
                                 # banco de 12 contrastes de persona y 48 casos de luz: piso 27 → 6/12 personas;
                                 # 20 → 7/12; 10 → 10/12 PERO el rayo de sol local pasa de 2/18 a 8/18 falsos.
                                 # Sensibilidad y falsas alarmas son la MISMA perilla: se eligió el lado conservador.
TOL_RELATIVA = 0.0               # tolerancia ∝ brillo: no aportó nada medido (todas las filas idénticas)
BLOQUES_X, BLOQUES_Y = 8, 6
BLOQUE_MIN_MUESTRAS = 200
ANOMALIA = 0.25                  # bloque que se aparta >25 % de sus vecinos = objeto, no luz


def _utiles(ref, cur):
    return (ref > MIN_REF) & (ref < MAX_REF) & (cur > MIN_CUR) & (cur < MAX_CUR)


def ganancia_global(ref, cur):
    """Factor g tal que cur ≈ ref·g. Devuelve (g, muestras); g=1.0 si no hay base suficiente."""
    ref, cur = ref.astype(np.float32), cur.astype(np.float32)
    ok = _utiles(ref, cur)
    n = int(ok.sum())
    if n < MIN_MUESTRAS:
        return 1.0, n
    g = float(np.median(cur[ok] / ref[ok]))
    return (g, n) if LIMITES_GANANCIA[0] <= g <= LIMITES_GANANCIA[1] else (1.0, n)


def mapa_ganancia(ref, cur):
    """Mapa de ganancia por bloques, suavizado e interpolado al tamaño del cuadro."""
    h, w = ref.shape
    reff, curf = ref.astype(np.float32), cur.astype(np.float32)
    q = np.where(_utiles(reff, curf), curf / np.maximum(reff, 1.0), np.nan)
    g_glob, _ = ganancia_global(ref, cur)
    gains = np.full((BLOQUES_Y, BLOQUES_X), np.nan, np.float32)
    ys = np.linspace(0, h, BLOQUES_Y + 1, dtype=int)
    xs = np.linspace(0, w, BLOQUES_X + 1, dtype=int)
    for i in range(BLOQUES_Y):
        for j in range(BLOQUES_X):
            v = q[ys[i]:ys[i + 1], xs[j]:xs[j + 1]]
            v = v[~np.isnan(v)]
            if v.size > BLOQUE_MIN_MUESTRAS:
                gains[i, j] = np.median(v)
    gains = np.where(np.isnan(gains), g_glob, gains).astype(np.float32)
    vecinos = cv2.medianBlur(gains, 3)
    gains = np.where(np.abs(gains / np.maximum(vecinos, 1e-3) - 1) > ANOMALIA, vecinos, gains).astype(np.float32)
    gains = np.clip(gains, *LIMITES_GANANCIA)
    return cv2.resize(gains, (w, h), interpolation=cv2.INTER_LINEAR), g_glob


def comparar_compensado(ref, cur, umbral_pixel=None, piso=None):
    """Como `detector.comparar`, pero compensando la exposición.
    `piso`: niveles de gris mínimos de cambio (por defecto PISO_DIFERENCIA); `umbral_pixel` se acepta por
    compatibilidad pero ya no manda: tras compensar, el ruido a vigilar es mucho menor que el umbral fijo.
    Devuelve (píxeles cambiados, máscara uint8, ganancia global estimada)."""
    gmap, g_glob = mapa_ganancia(ref, cur)
    reff = ref.astype(np.float32)
    cur_n = np.clip(cur.astype(np.float32) / np.maximum(gmap, 1e-3), 0, 255)
    base = PISO_DIFERENCIA if piso is None else float(piso)
    umbral = np.maximum(base, TOL_RELATIVA * reff)
    mascara = ((np.abs(cur_n - reff) > umbral).astype(np.uint8)) * 255
    mascara = cv2.dilate(mascara, None, iterations=2)
    return int(cv2.countNonZero(mascara)), mascara, g_glob
