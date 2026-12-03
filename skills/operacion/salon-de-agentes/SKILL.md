---
name: salon-de-agentes
description: "Usar para ver el estado de los chats de un agente como salón pixel-art"
version: 1.3.0
author: Vector Digital
license: MIT
metadata:
  tags: [dashboard, pixel-art, agents, chat-status, monitoring, mobile-first, vanilla-js, spanish]
  idioma: es
  plataforma: navegador
---

# salon-de-agentes

Panel web (HTML + CSS + JS sin dependencias) que pinta **cada chat o sesión de tu agente de IA como un
puesto de trabajo pixel-art** dentro de un gran salón vikingo vertical que crece con el número de chats.
Se lee de un vistazo en el celular: qué está trabajando, qué espera tu respuesta, qué terminó, qué falló y
qué duerme. Incluye una vista **Lista** con tarjetas animadas por oficio. Demo lista para abrir en `demo/`.

## Cuándo usarla

- Tienes varios chats/sesiones de un agente (Telegram, Discord, CLI, un orquestador…) y quieres saber
  en 2 segundos cuáles **te esperan** sin abrirlos uno a uno.
- Quieres un panel personal vistoso pero honesto: cada elemento del dibujo es un dato.
- No la uses como monitor de infraestructura crítica: es un tablero de estado, no un sistema de alertas.

## Qué muestra (cada cosa = un dato)

| Elemento | Dato |
|---|---|
| Puesto (10 oficios: herrería, telar, atalaya, pintor, escaldo, hnefatafl, tesoro, consejo, cuerno, astillero) | un chat vivo, en el oficio de su tema |
| Color del puesto | estado: **en proceso `#FF6A00`**, **pendiente `#FFB020`**, **realizado `#3DDC84`**, **error `#FF4D4F`**, **dormido `#466EC8`** |
| Aprendices junto al puesto | subagentes **reales** trabajando para ese chat (no procesos de fondo) |
| Puesto trabajando sin aprendices | el agente ya respondió pero dejó un proceso en segundo plano vivo (render, voz, descarga) |
| Placa de madera | nombre del chat (Jersey 15, OFL) y oficio |
| Bancos de dormir | chats sin actividad > `umbrales.dormido_horas` (72 h por defecto) |
| Muro de trofeos | chats archivados (y durmientes de más de 7 días) en el periodo elegido |
| Yggdrasil detrás de los dos tronos | **gateway** del agente: lava viva si funciona, helado si cae (`gateway.vivo`) |
| Reloj de arena rúnico | **cuota** de uso de la ventana de 5 h (`cuota.pct`) |

Todos los estados están animados (chispas ámbar, ✓ que late, brasas rojas, Z que suben).
Con `prefers-reduced-motion` se muestran los fotogramas fijos.

## Probar la demo

```bash
cd demo && python -m http.server 8765
# abre http://127.0.0.1:8765/?vista=taller   (·  &caido=1 para el gateway helado  ·  ?vista=lista)
```

Sin login ni API. Los datos son inventados (`demo/data/workshop.json`) y la demo desplaza sus fechas a
«ahora» (`window.WS_REBASE = true`) para que siempre parezcan frescos.

## Conectar tu propio agente

El panel solo lee **un JSON**. Un *adaptador* es cualquier script que lo escriba (cron, hook al terminar
cada respuesta, lo que tengas). La vía rápida es `scripts/generar_datos.py`:

```bash
python scripts/generar_datos.py mis_sesiones.json -o demo/data/workshop.json [--gateway-caido]
```

Entrada mínima (lista, o `{"sesiones": [...], "cuota": {...}, "gateway": {"vivo": true}}`):

```json
[{"id": "s1", "nombre": "Forja de la API", "ultima_actividad": "-3m",
  "estado": "en_proceso", "archivado": false, "subagentes": 2}]
```

- `estado`: `en_proceso | pendiente | realizado | error | dormido` (o la etiqueta completa).
- `ultima_actividad`: ISO 8601 o relativo (`-35m`, `-4h`, `-3d`).
- Opcionales: `titulo`, `oficio` (fuerza la estación), `mensajes`, `tokens_contexto`, `ultimo_mensaje`.
- Sin `oficio`, se **clasifica por palabras clave** de nombre + título (`ESTACIONES` en el script: edítalas).
- Inactivo más de 72 h y no en proceso → `Dormido` automáticamente.

Para servirlo en tu web: copia `demo/js`, `demo/css`, `demo/assets` y el bloque `#pillar-workshop` de
`demo/index.html`; define `window.WS_DATA_URL` (ruta del JSON) y, si tienes backend, `window.WS_API_URL`
(GET devuelve el mismo JSON; POST `?accion=pedir` pide datos frescos y el botón *Actualizar* espera
hasta 2 min). Llama `window.initWorkshop()`.

### Esquema de `workshop.json`

Raíz: `version`, `generado` (ISO), `zona`, `fuente`, `umbrales {ambar, roja, larga, dormido_horas}`,
`haiku`, `gateway {vivo}`, `resumen {vivos, archivados, por_estado, por_estacion, por_estado_total,
por_estacion_total, alertas}`, `cuota {pct, minutos_restantes, inicio, reinicia, costo_usd, reparto[]}`,
`chats[]`, `segundos`.

Cada chat: `id`, `nombre`, `titulo`, `estado` (`En proceso | Pendiente decisión | Realizado | Error |
Dormido`), `estacion_clave` (`codigo | video | investig | diseno | textos | juegos | finanzas |
estrategia | voz | sistema`), `estacion`, `tipo`, `archivado`, `cierre`, `inicio`, `ultima_actividad`,
`mensajes`, `tokens_contexto`, `alerta` (`ok | ambar | roja`), `subagentes`, `procesos_fondo`, `ultimo_mensaje`,
`prompt_traspaso`. `generar_datos.validar()` comprueba lo imprescindible.

### Trabajo en segundo plano (regla obligatoria del adaptador)
Un chat cuyo agente ya respondió **no está terminado** si dejó trabajo corriendo. El adaptador debe contar:
- `procesos_fondo`: procesos lanzados en segundo plano que siguen vivos (comprueba el PID **y** su hora de
  inicio, para no confundirlo con otro proceso que reutilizó el número).
- `subagentes`: subagentes/delegaciones en marcha cuyo proceso dueño sigue vivo (si murió, la delegación quedó
  huérfana y no cuenta).

Si cualquiera es > 0 y el estado sería Realizado o Dormido, pasa a **En proceso** con motivo «Trabajando en
segundo plano: …». Los **aprendices se dibujan solo con `subagentes`**: un proceso de fondo hace trabajar al
puesto, pero no es un ayudante. Cuando todo termina, el chat vuelve solo a su estado normal.

**El trabajo despegado también cuenta (1.3.0).** Un render lanzado con wscript/nohup, un cron sin agente o un
Claude Code/Codex headless no aparecen en el registro de procesos del agente: el chat salía «Realizado» con el
render a medias. Todo hijo hereda el entorno de quien lo lanzó, así que `scripts/trabajo_fondo.py` escanea los
procesos vivos y agrupa por la variable del chat (Hermes: `HERMES_SESSION_CHAT_ID`). Ignora servidores de larga
vida, cuenta tareas por mensaje de origen (no procesos sueltos) y cuenta cada agente headless como subagente.
Suma su resultado a `procesos_fondo`/`subagentes` antes de llamar a `generar_datos.py`.

## Reglas de diseño (aprendidas a golpes)

1. **Un color fijo por estado, igual en las 10 estaciones.** Nunca un tono distinto por oficio: el ojo
   aprende 5 colores, no 50.
2. **Exagera los estados** para que se lean a 300 px de ancho: ✓ grande en disco verde para realizado,
   Z grandes con contorno para dormido, chispas/brasas que se mueven. Si hay que hacer zoom, falló.
3. **Salón de UNA imagen** (una sola generación, una sola cámara, en tramos apilables `a / t / b / bt / c`),
   no un collage de piezas sueltas: las piezas con perspectivas distintas nunca encajan.
4. **Placas en HTML**, no pintadas en la imagen: texto nítido, accesible y cambiable. Fuente pixel a su
   tamaño de diseño (Jersey 15: nombre 15 px, oficio 12 px); escalarla a otros tamaños la emborrona.
5. **Mide 0 choques** entre placas y carteles, y ninguno fuera del salón, a **360, 390 y 1080 px**
   (`scripts/medir_salon.mjs`). Mobile-first: se diseña a 390 px y luego se agranda.
6. **Los durmientes tienen su propio sprite de dormir** (no el de trabajo oscurecido) y van a los bancos.
7. **Metáforas con dato**: árbol = gateway, reloj = cuota, muro = archivo. Lo decorativo no miente.
8. Los efectos de animación **se suman al arte aprobado, nunca lo redibujan** (máscara por tono).

## Regenerar animaciones

```bash
pip install pillow numpy
python scripts/anim_estados.py --entrada demo/assets/workshop/aldea --salida demo/assets/workshop/aldea [oficio ...]
python scripts/arbol_anim.py demo/assets/workshop/salon2
python scripts/manifiesto.py          # tras añadir o quitar medios
```

`anim_estados.py` toma `<oficio>_<estado>.webp` (256×256 RGBA, fondo transparente) y escribe
`<oficio>_<estado>_anim.webp` (24 f, 10 fps, bucle). `arbol_anim.py` escribe `arbol_vivo.webp` y
`arbol_helado.webp` a partir de `a.webp` / `a_frio.webp` (ajusta la caja `X0..Y1` si cambias el arte).
Si generas arte nuevo con un modelo de imagen, pide estaciones en vista cenital 3/4 sobre fondo plano
para recortarlas, y el salón entero en una sola imagen vertical.

## Verificar

```bash
python scripts/autoprueba.py                                   # sin red: esquema, generador, assets
cd demo && python -m http.server 8765 &                         # y en otra terminal:
node scripts/medir_salon.mjs http://127.0.0.1:8765/ 360,390,1080 [--capturas docs]
```

`medir_salon.mjs` necesita `puppeteer-core` (o `PUPPETEER_CORE_DIR`) y Chrome (`CHROME_PATH`).
Exige `.ws-s2` pintado, `img[data-anim]` presentes, 0 errores de consola y 0 choques.

## Créditos

Fuentes **Jersey 10 / Jersey 15** © The Soft Type Project Authors, SIL Open Font License 1.1
(`demo/assets/workshop/salon2/OFL.txt`). Arte pixel generado para este proyecto. Código MIT.
