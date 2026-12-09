"""decision.py — decide si un cuadro con cambio se convierte en ALERTA. Lógica pura (sin OpenCV).

La luz que se va (nube, atardecer, un rayo de sol por la puerta) se estabiliza o desaparece en el
cuadro siguiente; una persona sigue ahí. Por eso el primer cuadro con cambio es solo un CANDIDATO y la
alerta se emite si el siguiente lo CONFIRMA (el cambio sigue en la misma zona) — o si el candidato era
GRANDE y desapareció: un cambio así no es un rayo de sol (rondan 30.000 px, apenas sobre el umbral)
sino alguien que cruzó rápido. Sin esa regla la confirmación dejaría pasar a un intruso veloz.

`decidir()` recibe la máscara como objeto con `.copy()` y delega el solape (IoU) en la función
`solape` que se le pase, de modo que la prueba no necesita OpenCV.
Devuelve (acción, pendiente_nuevo, detalle). Acciones: NADA | CANDIDATO | ALERTA | DESCARTAR.
"""

NADA, CANDIDATO, ALERTA, DESCARTAR = "NADA", "CANDIDATO", "ALERTA", "DESCARTAR"


def solape_cv(a, b):
    """IoU entre dos máscaras binarias (OpenCV): ¿el cambio sigue en la MISMA zona?"""
    import cv2
    inter = cv2.countNonZero(cv2.bitwise_and(a, b))
    union = cv2.countNonZero(cv2.bitwise_or(a, b))
    return inter / float(union) if union else 0.0


def decidir(cambiados, mascara, pendiente, det, solape=solape_cv):
    """`det` es la sección [deteccion]: area_minima_px, candidato_grande_px, confirmacion_iou_min,
    confirmar_dos_cuadros. `pendiente` es None o el dict devuelto antes como pendiente_nuevo."""
    hay = cambiados > det["area_minima_px"]
    if not det.get("confirmar_dos_cuadros", True):
        return (ALERTA, None, f"{cambiados}px (sin confirmación)") if hay else (NADA, None, "")
    if pendiente is None:
        if hay:
            return CANDIDATO, {"px": cambiados, "mascara": mascara.copy()}, f"{cambiados}px"
        return NADA, None, ""
    if hay:
        iou = solape(pendiente["mascara"], mascara)
        if iou >= det["confirmacion_iou_min"]:
            return ALERTA, None, f"confirmado, solape {iou:.2f}, {pendiente['px']}px → {cambiados}px"
        return DESCARTAR, None, f"no confirma, solape {iou:.2f} < {det['confirmacion_iou_min']}"
    if pendiente["px"] >= det["candidato_grande_px"]:
        return ALERTA, None, (f"candidato grande {pendiente['px']}px ≥ {det['candidato_grande_px']}px "
                              "desapareció: se alerta igual")
    return DESCARTAR, None, f"desapareció solo ({pendiente['px']}px → {cambiados}px)"
