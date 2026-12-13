# rewind-anual

**Tu año con tu agente de IA, en un Wrapped: cifras medidas del registro de conversaciones, tu nivel frente a
referencias públicas, lo que rindió ese uso y 14 tarjetas verticales listas para historias.**

![Licencia MIT](https://img.shields.io/badge/licencia-MIT-FF6A00) ![Versión 1.1.0](https://img.shields.io/badge/versión-1.1.0-111214) ![Sin dependencias](https://img.shields.io/badge/dependencias-solo%20Python%20estándar-555) ![Probado en producción](https://img.shields.io/badge/probado-en%20producción-5FD38D)

<p align="center"><img src="docs/rewind.gif" width="360" alt="Las 14 tarjetas del Rewind 2026 de Vector Digital pasando una tras otra"></p>

## El problema

Después de meses trabajando con un agente no sabes cuánto hiciste: cuántos días, cuántas horas, qué proyecto
se llevó tu energía, qué corrió solo de madrugada. El registro lo tiene todo (Hermes Agent guarda cada sesión,
mensaje, herramienta y modelo en `state.db`), pero nadie lo lee.

## Qué hace

- **Mide** en solo lectura: días con conversación, mensajes por mes y por hora, madrugadas, proyectos (por
  título), tareas programadas, subagentes, acciones con herramientas, skills abiertas, reparto de modelos,
  tokens (con lo releído de caché aparte), costo estimado y **horas efectivas** del usuario.
- **Te ubica** frente a referencias públicas con fecha y fuente (Epoch AI, Jellyfish, Viberank): días al mes,
  mensajes por día, tokens al mes y gasto por día, en «veces» por encima o por debajo.
- **Mide lo que rindió**, no solo cuánto usaste: costo por entrega, entregas a la primera, mensajes de
  corrección, horas que el sistema trabajó solo por cada hora tuya, minutos del pedido a la entrega y días de
  la idea al primer resultado publicado.
- **Une** el registro vivo con copias archivadas sin contar dos veces.
- **Dibuja** 14 tarjetas de 390×720 (PNG a escala 2) con tu color, tu logo y notas manuscritas.
- **No inventa**: si una cifra no está en el registro, la tarjeta no la muestra.

## Uso rápido

```bash
python scripts/rewind_stats.py --db ~/.hermes/state.db --out stats.json --proyectos templates/proyectos_ejemplo.json
cp templates/textos_ejemplo.json textos.json   # edita nombres, color, notas y reglas
python scripts/tarjetas.py --stats stats.json --textos textos.json --out salida/ --png
python scripts/autoprueba.py                   # prueba sin red ni llaves
```

## Ejemplo real: el Rewind 2026 de Vector Digital

Del 17 de julio al 13 de diciembre de 2026: 142 de 150 días con conversación, 6.177 mensajes, unas 440 horas
efectivas (estimado), más de 1.000 tareas que corrieron solas y unos 15.000 millones de tokens procesados.
Frente a las referencias: unas 10 veces los mensajes diarios de un usuario promedio de ChatGPT y al nivel del
2 % de programadores que más tokens usa; US$ 8,44 por entrega y 67 % de entregas sin corrección.

<p align="center"><img src="docs/ejemplo/t01.jpg" width="390" alt="Portada"></p>
<p align="center"><img src="docs/ejemplo/t02.jpg" width="390" alt="Presencia: 142 días de 150"></p>
<p align="center"><img src="docs/ejemplo/t03.jpg" width="390" alt="Mensajes por mes"></p>
<p align="center"><img src="docs/ejemplo/t04.jpg" width="390" alt="Hora pico y madrugadas"></p>
<p align="center"><img src="docs/ejemplo/t05.jpg" width="390" alt="Proyecto del año"></p>
<p align="center"><img src="docs/ejemplo/t06.jpg" width="390" alt="Top 5 de proyectos"></p>
<p align="center"><img src="docs/ejemplo/t07.jpg" width="390" alt="Tareas programadas y subagentes"></p>
<p align="center"><img src="docs/ejemplo/t08.jpg" width="390" alt="Sala de máquinas"></p>
<p align="center"><img src="docs/ejemplo/t09.jpg" width="390" alt="Reparto de modelos"></p>
<p align="center"><img src="docs/ejemplo/t10.jpg" width="390" alt="Horas efectivas y tokens"></p>
<p align="center"><img src="docs/ejemplo/t11.jpg" width="390" alt="Tu nivel: veces por encima de referencias públicas de uso de IA"></p>
<p align="center"><img src="docs/ejemplo/t12.jpg" width="390" alt="Lo que rindió: costo por entrega, retrabajo y autonomía"></p>
<p align="center"><img src="docs/ejemplo/t13.jpg" width="390" alt="Perfil y reglas"></p>
<p align="center"><img src="docs/ejemplo/t14.jpg" width="390" alt="Cierre"></p>

## Cómo se estiman las horas

Se ordenan los mensajes del usuario y se agrupan en ráfagas: si entre dos mensajes pasan 20 minutos o menos,
ese tramo cuenta como trabajo continuo, y cada ráfaga suma 5 minutos para leer y escribir. El JSON trae también
el resultado con pausas de 15 y 30 minutos como rango. Es una estimación y la tarjeta lo dice.

## Cómo se mide el rendimiento

- **Entrega**: una conversación en la que el agente ejecutó una acción que publica algo (regex de
  `entregas_ejemplo.json`). Costo por entrega = costo estimado total ÷ conversaciones con entrega.
- **A la primera**: conversaciones con entrega sin ningún mensaje de corrección del usuario.
- **Retrabajo**: mensajes del usuario con frases como «corrige», «está mal», «no funciona», «sigue igual».
- **Autonomía**: horas de tareas programadas y subagentes ÷ horas efectivas del usuario.
- **Pedido → entrega**: mediana de minutos entre el primer mensaje de una conversación y su primera entrega.
- **Idea → publicado**: por proyecto, días entre su primera conversación y su primera entrega.

Todo es estimado por palabras clave y la tarjeta lo dice. Ajusta los patrones a tu flujo.

## Requisitos

Python 3.9+ sin dependencias. Chrome, Chromium o Edge para los PNG (`--chrome RUTA` o variable `CHROME`).
Las fuentes (Sora y Caveat) se cargan de Google Fonts al capturar.

---

## English

**Your year with your AI agent as a Wrapped: measured stats from the conversation log and 12 story-ready
vertical cards.** Reads Hermes Agent's `state.db` read-only (several databases can be merged, deduplicated by
id), computes active days, messages by month and hour, projects (inferred from conversation titles), cron jobs,
subagents, tool actions, skills opened, model share, tokens (cache reads split out), estimated cost and the
user's **effective hours** (messages grouped into bursts with ≤20 min gaps, +5 min per burst; 15/30 min range
included). `tarjetas.py` renders 14 cards (390×720, PNG at 2×) with your color, logo and handwritten notes via
headless Chrome. v1.1 adds a «your level» card (ratios against dated public benchmarks: Epoch AI, Jellyfish,
Viberank) and an «output» card (cost per delivery, first-try rate, rework, autonomy hours per user hour,
request-to-delivery and idea-to-published time). No numbers are invented: missing figures are omitted.
Run `python scripts/autoprueba.py` for an offline self-test. Spanish UI; MIT license.
