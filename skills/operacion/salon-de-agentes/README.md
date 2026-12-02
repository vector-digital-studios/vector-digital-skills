# Salón de agentes

**Cada chat de tu agente de IA es un puesto de trabajo en un gran salón vikingo pixel-art. Ves en dos
segundos, desde el celular, qué está trabajando, qué te espera, qué terminó, qué falló y qué duerme.**

![Licencia MIT](https://img.shields.io/badge/licencia-MIT-FF6A00) ![Versión 1.1.0](https://img.shields.io/badge/versi%C3%B3n-1.1.0-111214) ![Probado en producción](https://img.shields.io/badge/probado-en%20producci%C3%B3n-3ecf8e) ![Sin dependencias](https://img.shields.io/badge/JS-sin%20dependencias-111214)

<p align="center"><img src="docs/salon-vivo.gif" width="400" alt="El salón animado: Yggdrasil de lava detrás de los dos tronos, reloj de arena con la cuota y los primeros puestos con su estado"></p>

## Videos

**Recorrido por el salón animado**

<video src="https://raw.githubusercontent.com/vector-digital-studios/vector-digital-skills/main/skills/operacion/salon-de-agentes/docs/videos/salon-recorrido.mp4" width="360" autoplay loop muted playsinline controls></video>

▶️ [Ver video: Recorrido por el salón animado](docs/videos/salon-recorrido.mp4)

**Los 10 oficios trabajando a la vez**

<video src="https://raw.githubusercontent.com/vector-digital-studios/vector-digital-skills/main/skills/operacion/salon-de-agentes/docs/videos/oficios-trabajando.mp4" width="100%" autoplay loop muted playsinline controls></video>

▶️ [Ver video: Los 10 oficios trabajando a la vez](docs/videos/oficios-trabajando.mp4)

**Los 10 oficios cambiando de estado: pendiente, realizado, error, dormido**

<video src="https://raw.githubusercontent.com/vector-digital-studios/vector-digital-skills/main/skills/operacion/salon-de-agentes/docs/videos/estados.mp4" width="100%" autoplay loop muted playsinline controls></video>

▶️ [Ver video: Los 10 oficios cambiando de estado: pendiente, realizado, error, dormido](docs/videos/estados.mp4)

**Yggdrasil: sistema encendido y sistema caído**

<video src="https://raw.githubusercontent.com/vector-digital-studios/vector-digital-skills/main/skills/operacion/salon-de-agentes/docs/videos/arbol-vivo-y-caido.mp4" width="360" autoplay loop muted playsinline controls></video>

▶️ [Ver video: Yggdrasil: sistema encendido y sistema caído](docs/videos/arbol-vivo-y-caido.mp4)

## El problema
Con varios chats abiertos con un agente (uno por proyecto, más los que lanzan subagentes) pierdes la
cuenta de cuál terminó, cuál se quedó esperando una decisión tuya y cuál falló hace una hora. Abrirlos
uno por uno no escala, y una tabla de texto no se mira.

## Qué hace
- Un **puesto por chat vivo**, en uno de **10 oficios** según su tema (código = herrería, video = telar,
  investigación = atalaya, finanzas = tesoro…).
- **5 estados con color fijo** y animación propia: en proceso, pendiente de tu decisión, realizado (✓
  grande), error (brasas) y dormido (Z que suben).
- **Aprendices** junto al puesto = subagentes trabajando. **Bancos de dormir** para chats inactivos y
  **muro de trofeos** para los archivados.
- **Yggdrasil** detrás de los dos tronos = gateway del agente (lava viva / helado si cae) y **reloj de
  arena** = cuota de uso de 5 h.
- Vista **Lista** con tarjetas animadas, filtros por periodo y estado, y prompt de traspaso copiable
  cuando un chat ya arrastra demasiado contexto.
- HTML + CSS + JS sin dependencias. Lee un único `workshop.json` que puede escribir **cualquier** agente.

## Demo
Grabaciones y capturas reales de `demo/` con datos inventados.

### El sistema vivo y caído
El Yggdrasil indica si el gateway del agente responde: lava que respira cuando está vivo, hielo que destella cuando cae.

<p align="center"><img src="docs/salon-vivo.gif" width="320" alt="Gateway vivo: árbol de lava"> <img src="docs/salon-caido.gif" width="320" alt="Gateway caído: árbol helado"></p>

### Las 10 estaciones en sus 5 estados
Cada tira muestra la estación trabajando (**en proceso**, su animación base) y después **pendiente**, **realizado**, **error** y **dormido**. El color de cada estado es el mismo en todas las estaciones.

**Herrería · código**

<img src="docs/anim/herreria.gif" width="100%" alt="Herrería · código: animaciones de en proceso, pendiente, realizado, error y dormido">

**Telar · video**

<img src="docs/anim/telar.gif" width="100%" alt="Telar · video: animaciones de en proceso, pendiente, realizado, error y dormido">

**Atalaya · investigación**

<img src="docs/anim/atalaya.gif" width="100%" alt="Atalaya · investigación: animaciones de en proceso, pendiente, realizado, error y dormido">

**Pintor de escudos · diseño**

<img src="docs/anim/pintor.gif" width="100%" alt="Pintor de escudos · diseño: animaciones de en proceso, pendiente, realizado, error y dormido">

**Mesa del escaldo · textos**

<img src="docs/anim/escaldo.gif" width="100%" alt="Mesa del escaldo · textos: animaciones de en proceso, pendiente, realizado, error y dormido">

**Hnefatafl · juegos**

<img src="docs/anim/hnefatafl.gif" width="100%" alt="Hnefatafl · juegos: animaciones de en proceso, pendiente, realizado, error y dormido">

**Cámara del tesoro · finanzas**

<img src="docs/anim/tesoro.gif" width="100%" alt="Cámara del tesoro · finanzas: animaciones de en proceso, pendiente, realizado, error y dormido">

**Mesa del consejo · estrategia**

<img src="docs/anim/consejo.gif" width="100%" alt="Mesa del consejo · estrategia: animaciones de en proceso, pendiente, realizado, error y dormido">

**Cuerno y tambor · voz y música**

<img src="docs/anim/cuerno.gif" width="100%" alt="Cuerno y tambor · voz y música: animaciones de en proceso, pendiente, realizado, error y dormido">

**Astillero del drakkar · sistema**

<img src="docs/anim/astillero.gif" width="100%" alt="Astillero del drakkar · sistema: animaciones de en proceso, pendiente, realizado, error y dormido">

### Salón completo
De arriba abajo: estrado, puestos, mesas, bancos de dormir y muro de trofeos (390 px).

<p align="center"><img src="docs/salon-completo.png" width="390" alt="Salón completo con 11 puestos, bancos de dormir y muro de trofeos"></p>

### Vista lista
<p align="center"><img src="docs/vista-lista.png" width="390" alt="Vista lista con tarjetas animadas por oficio"></p>

Pruébala tú:
```bash
cd demo && python -m http.server 8765
# http://127.0.0.1:8765/?vista=taller   ·   ?vista=taller&caido=1   ·   ?vista=lista
```

## Por qué es distinto
| | Esta skill | Tabla/lista de chats | Grafana / panel de métricas |
|---|---|---|---|
| Se entiende sin leer | Sí (color + animación + lugar) | No | A medias |
| Pensado para el celular | Sí, mobile-first, 0 choques a 360/390/1080 px | Depende | Rara vez |
| Dependencias | Ninguna (vanilla JS) | — | Servidor y base de datos |
| Conectar tu agente | Un JSON | — | Exportadores y consultas |

Honestamente: no sustituye a un sistema de alertas ni a métricas de infraestructura. Es el tablero
personal que miras diez veces al día.

## Instalación
**Claude Code (marketplace):**
```
/plugin marketplace add vector-digital-studios/vector-digital-skills
/plugin install operacion@vector-digital-skills
```
**Copia manual** de la carpeta `salon-de-agentes/` a `~/.claude/skills/`, `~/.codex/skills/` o
`~/.hermes/skills/operacion/`.

## Uso
1. Escribe tus sesiones en un JSON simple (id, nombre, ultima_actividad, estado, archivado, subagentes)
   y genera el archivo del panel:
   ```bash
   python scripts/generar_datos.py demo/data/sesiones_ejemplo.json -o demo/data/workshop.json
   ```
2. Sirve `demo/` (o copia `js/`, `css/`, `assets/` y la sección `#pillar-workshop` a tu web) y define
   `window.WS_DATA_URL`. Si tienes backend, `window.WS_API_URL` activa el botón *Actualizar*.
3. Programa el adaptador (cron, hook del agente) para regenerar el JSON cada pocos minutos.

El esquema completo, las reglas de diseño y cómo regenerar las animaciones están en [`SKILL.md`](SKILL.md).

## Archivos
```
SKILL.md                 instrucciones para el agente (esquema, reglas de diseño, adaptador)
demo/                    index.html standalone + js/ css/ data/ assets/ (sprites, salón, fuentes OFL)
scripts/generar_datos.py adaptador genérico sesiones → workshop.json (+ validador)
scripts/anim_estados.py  anima los estados fijos de cada puesto
scripts/arbol_anim.py    anima el Yggdrasil vivo / helado
scripts/manifiesto.py    regenera assets/workshop/manifest.json
scripts/medir_salon.mjs  prueba en Chrome headless + capturas
scripts/galeria_gifs.py  genera docs/anim/*.gif (las 10 tiras de estados)
scripts/autoprueba.py    pruebas sin red
docs/                    capturas, GIF animados y videos (docs/videos/)
```

## Pruebas
```bash
python scripts/autoprueba.py
node scripts/medir_salon.mjs http://127.0.0.1:8765/ 360,390,1080
```
Resultado en la versión publicada: `OK` a 360, 390 y 1080 px, 21 placas, 16 animaciones, 0 choques,
0 errores de consola.

## Créditos y licencia
Código MIT © Vector Digital. Fuentes Jersey 10 / Jersey 15 © The Soft Type Project Authors, SIL Open
Font License 1.1 (`demo/assets/workshop/salon2/OFL.txt`). Arte pixel generado para este proyecto.

---

## English

**Agents' Hall** — every chat/session of your AI agent becomes a pixel-art workstation inside a vertical
Viking great hall that grows with the number of chats. At a glance, on your phone, you see what is
working, what is waiting for you, what is done, what failed and what is asleep.

- 10 trades (forge, loom, watchtower, shield painter, skald, hnefatafl, treasury, council, horn, shipyard)
  chosen by the chat's topic; 5 states with fixed colors (in progress `#FF6A00`, pending `#FFB020`,
  done `#3DDC84`, error `#FF4D4F`, asleep `#466EC8`), all animated.
- Apprentices = subagents; sleeping benches = idle chats; trophy wall = archived chats; Yggdrasil behind
  the two thrones = agent gateway (living lava / frozen when down); runic hourglass = 5-hour usage quota.
- Zero-dependency HTML/CSS/JS reading a single `workshop.json`. `scripts/generar_datos.py` turns a
  simple session list into that JSON (keyword-based trade classifier + schema validator), so any agent
  can feed it.
- Standalone demo in `demo/` with made-up data: `cd demo && python -m http.server 8765`.
- Design rules learned the hard way: one fixed color per state across all stations; exaggerate states so
  they read at 300 px; the hall is ONE generated image with one camera, not a collage; name plates are
  crisp HTML text in a pixel font at its design size; measure 0 collisions at 360/390/1080 px; sleepers get
  their own sleeping sprite; mobile-first.
- Videos in `docs/videos/`: hall walkthrough, all 10 trades working, state changes, and the gateway tree alive/frozen.
- Animated previews of all 10 stations in their 5 states: `docs/anim/*.gif` (regenerate with `scripts/galeria_gifs.py`).
- `scripts/medir_salon.mjs` verifies the real render in headless Chrome and takes the screenshots above;
  `scripts/autoprueba.py` runs offline.

Code MIT. Jersey fonts under the SIL Open Font License 1.1.
