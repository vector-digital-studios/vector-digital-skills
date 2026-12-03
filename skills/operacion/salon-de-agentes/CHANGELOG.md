# Changelog

## 1.3.0 — 2026-12-03
- Trabajo DESPEGADO: `scripts/trabajo_fondo.py` cuenta los procesos vivos por la variable de entorno del chat
  (renders con wscript/nohup, crons sin agente, Claude Code/Codex headless). Antes esos chats salían «Realizado».
- Agrupa por tarea (mensaje de origen) y cuenta los agentes headless como subagentes (aprendices).
- Prueba nueva en `autoprueba.py`: trabajo despegado vivo cuenta, servidor no, terminado no.

## 1.2.0 — 2026-12-02
- Trabajo en segundo plano: si el agente ya respondió pero dejó procesos de fondo vivos o subagentes en
  marcha, el chat sale «En proceso» con el motivo «Trabajando en segundo plano: …» (antes salía Realizado).
- Campo nuevo `procesos_fondo`. Los aprendices se dibujan **solo** con `subagentes` reales; un proceso de
  fondo hace trabajar al puesto sin aprendices.
- Regla documentada en SKILL.md y 4 pruebas nuevas en `autoprueba.py`.

## 1.1.0 — 2026-12-02
- README rehecho para celular: una imagen por fila en vez de una tabla de tres columnas ilegible.
- GIF animados en `docs/`: el salón vivo y caído, y una tira por cada una de las 10 estaciones con sus
  5 estados (en proceso, pendiente, realizado, error, dormido).
- `scripts/galeria_gifs.py` para regenerar esas tiras desde los assets de la demo.
- La zona horaria es la del navegador.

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
