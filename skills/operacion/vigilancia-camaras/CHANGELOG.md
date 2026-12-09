# Changelog

## 1.2.0 · 2026-12-08
Nació de una falsa alarma real al atardecer: toda la escena se oscureció a la mitad y la alerta salió con
30.455 píxeles «movidos» que **solo habían bajado de brillo**; compensando la exposición quedaron en cero.

- **Compensación de exposición** (`luz.py`): antes de comparar se estima cuánto cambió la exposición
  (ganancia por bloques, suavizada, con los bloques «objeto» sustituidos por los de su entorno) y se divide
  el cuadro. La luz multiplica el cuadro con un factor suave; una persona no sigue ese degradado.
  Configurable: `compensar_exposicion`, `piso_compensado`.
- **Confirmación en dos cuadros** (`decision.py`, lógica pura sin OpenCV): el primer cambio es solo un
  *candidato*; se alerta si el cuadro siguiente lo confirma en la misma zona (solape ≥ 0,30). Un cambio
  **grande** (≥ 55.000 px) que desaparece en un cuadro se alerta igual: no es un rayo de sol, es alguien que
  cruzó rápido. Coste: hasta un intervalo más de latencia (10 s por defecto).
- **Arreglo de una ceguera:** con la guarda anterior (≥ 45 % del cuadro = luz) una persona **dentro** de un
  atardecer superaba el 45 % y se suprimía como luz. Tras compensar, la guarda sube a 0,70 y esa persona se ve.
- **Las pruebas modelaban mal la luz.** La prueba «luz» sumaba +90 (aditiva); la luz real es multiplicativa,
  y por eso el repo pasaba su prueba mientras la falsa alarma real se colaba. Ahora hay casos multiplicativos
  (×0,5, ×1,8, degradados) y «persona + atardecer». `autoprueba`: **30/30** sin OpenCV, **32/32** con él.
- `demo_video.py` añade un tramo de atardecer y una persona dentro de él.
- **Límites medidos, sin maquillar** (ver `references/lecciones.md`): el rayo de sol **local** con bordes
  duros no se resuelve con píxeles (por eso la confirmación); una persona de ropa oscura sobre un cuarto
  ya oscuro tiene ~8 niveles de contraste sobre 255 y ningún umbral razonable la ve.

## 1.1.0 · 2026-11-24
- **Mapa de píxeles cambiados** (`mapa_<sello>.jpg`): en cada detección se guarda la foto nueva con los píxeles
  que cambiaron en rojo. No se envía automáticamente; se entrega solo a petición expresa del dueño.
- Regla explícita: toda alerta lleva el *antes* (referencia a color y resolución completa) y el *ahora*.
  Nació de un caso real donde la alerta salió con una sola foto porque la referencia no se guardaba en disco.

## 1.0.0 · 2026-11-24
Primera versión pública. Port a Python de los scripts de vigilancia en uso desde julio de 2026.

- **Todo en Python** (antes: scripts de Git Bash). Desaparecen los fallos de conversión de rutas MSYS
  que rompían `taskkill /PID` y `tasklist /FI`; ya no hace falta Git Bash.
- **Cámara por resolución nativa** (`camara.py`), que unifica tres scripts de diagnóstico anteriores
  (enumerar índices, identificar cámaras con foto, verificar captura).
- **Presencia sin administrador**: estado NUD de `Get-NetNeighbor` en lugar de depender de `arp -d`,
  que en Windows requiere elevación y fallaba en silencio en la versión anterior.
- **Barrera anti falsa ausencia**, histéresis y enfriamiento de rearmado configurables en `config.toml`.
- **Alertas con foto "antes y ahora"** (la referencia y el cuadro actual) en vez de las dos últimas
  detecciones; envío con `urllib` (sin la dependencia `requests`).
- **Vigilante independiente de Hermes**: revisa la tarea del Programador de tareas (`schtasks /XML`) y el
  latido del guardián.
- **Retención por antigüedad** (15 días por defecto): el desarme ya no borra las capturas.
- `armar.py`, `estado.py --json`, modo `--video` + `--simular-envio` para probar sin cámara ni red,
  `demo_video.py` (escena sintética) y `autoprueba.py` (25 pruebas sin dependencias, +1 con OpenCV).
- Retirado: recordatorio diario por mensaje (se reemplazó en producción por la presencia automática)
  y la variante de monitor de 24 h con filtro por cuadrícula (superada por el filtro de fracción global).
