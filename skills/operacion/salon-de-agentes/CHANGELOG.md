# Changelog

## 1.0.0 — 2026-12-02
Primera versión pública.
- Panel «Gran Salón»: un puesto pixel-art por chat vivo en 10 oficios, 5 estados con color fijo y
  animación propia, aprendices = subagentes, bancos de dormir, muro de trofeos, Yggdrasil = gateway
  (vivo / helado) y reloj de arena = cuota de 5 h. Vista Lista con tarjetas animadas.
- Demo standalone (`demo/`) sin login ni API, con datos inventados y fechas desplazadas a «ahora».
- `generar_datos.py`: adaptador genérico de una lista simple de sesiones a `workshop.json`, con
  clasificación de oficio por palabras clave y validador de esquema.
- `anim_estados.py`, `arbol_anim.py` y `manifiesto.py` con rutas por argumento.
- `medir_salon.mjs`: prueba real en Chrome headless (0 choques a 360/390/1080 px, 0 errores) y capturas.
- `autoprueba.py` sin red ni llaves.
