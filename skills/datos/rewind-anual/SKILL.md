---
name: rewind-anual
description: "Usar para armar un Wrapped anual del trabajo con tu agente: cifras y 14 tarjetas"
version: 1.1.0
author: Vector Digital
license: MIT
metadata:
  tags: [wrapped, rewind, resumen-anual, hermes-agent, estadisticas, tarjetas, instagram-stories, spanish]
  idioma: es
  requisitos: "Python 3.9+ (solo biblioteca estándar). Para los PNG: Chrome, Chromium o Edge."
---

# Rewind anual

Convierte el registro de conversaciones de tu agente (el `state.db` de Hermes Agent) en un **Wrapped** del año:
cifras medidas (días, mensajes, horas efectivas, tokens, modelos, skills, tareas que corrieron solas), tu
**nivel frente a referencias públicas**, **lo que rindió** ese uso (costo por entrega, retrabajo, autonomía,
tiempo hasta entregar) y **14 tarjetas verticales** de 390×720 listas para historias, con la marca y la voz que elijas.

Úsala cuando el usuario pida un «Wrapped», «Rewind», «resumen del año» o «todo lo que hicimos juntos».

## Flujo

1. **Medir** (solo lectura):
   ```bash
   python scripts/rewind_stats.py --db ~/.hermes/state.db --out stats.json \
          --desde 2026-01-01 --hasta 2026-12-31 --proyectos proyectos.json
   ```
   - Si el registro se podó y lo viejo quedó en una copia, pasa las dos bases: `--db vivo.db --db copia.db`
     (se deduplican por id).
   - `--entregas entregas.json` define qué cuenta como entrega: regex sobre las llamadas a herramientas
     (`templates/entregas_ejemplo.json`: push, despliegues, publicaciones). Añade lo propio de tu flujo
     (informes sellados, videos subidos) y deja fuera los borradores.
   - `--correcciones REGEX` reemplaza el patrón en español que detecta mensajes de «corrige», «está mal»…
   - `proyectos.json` asigna conversaciones a proyectos con una regex sobre el título
     (`templates/proyectos_ejemplo.json`). Revisa los títulos antes de escribir las regex: un patrón corto
     como `hub` atrapa conversaciones ajenas.
2. **Escribir lo que no se mide** en `textos.json` (`templates/textos_ejemplo.json`): nombres, marca, color,
   logo (`logo_symbol` = un `<symbol id="v">` SVG), notas manuscritas por tarjeta (`t01`…`t10`), subtítulos de
   proyectos, tareas destacadas, reglas del perfil y cierre. Cada nota debe apoyarse en una cifra de
   `stats.json`: nunca inventes un dato para que la frase quede bonita. Las notas de las tarjetas nuevas
   van en `t_nivel` y `t_rend`.
3. **Generar las tarjetas**:
   ```bash
   python scripts/tarjetas.py --stats stats.json --textos textos.json --out salida/ --png
   ```
   Escribe `salida/tarjetas.html` y `t01.png`…`t14.png` (escala 2). La tarjeta «Tu nivel» usa
   `templates/referencias.json` (`--referencias` para otro, `--sin-referencias` para omitirla). Sin Chrome sale solo el HTML (código 3).
4. **Revisar con visión** una hoja de contacto (`ffmpeg -i salida/t%02d.png -vf tile=6x2 hoja.jpg`): texto
   cortado, cifras partidas, notas manuscritas solas en una línea. Corrige el texto o el tamaño, no las cifras.
5. Opcional: GIF de presentación con
   `ffmpeg -framerate 1/1.6 -i t%02d.png -vf "scale=360:-1,fps=5,split[a][b];[a]palettegen[p];[b][p]paletteuse" rewind.gif`.

## Las 14 tarjetas

| # | Tarjeta | Fuente |
|---|---|---|
| 1 | Portada (año, usuario × agente, rango de fechas) | stats + textos |
| 2 | Presencia: días con conversación, un cuadro por día | stats |
| 3 | Mensajes por mes | stats |
| 4 | Reloj: hora pico, madrugada, día de la semana más intenso | stats |
| 5 | Proyecto del año | stats (inferido por título) |
| 6 | Top 5 de proyectos | stats (inferido por título) |
| 7 | Mientras dormías: tareas programadas y subagentes | stats + textos |
| 8 | Sala de máquinas: acciones, comandos, imágenes vistas, skills abiertas | stats |
| 9 | Modelo de cabecera (reparto de llamadas) | stats |
| 10 | Lo que invertimos: horas efectivas y tokens | stats (horas = estimado) |
| 11 | Tu nivel: veces por encima o por debajo de referencias públicas | stats + referencias.json |
| 12 | Lo que rindió: costo por entrega, a la primera, retrabajo, autonomía, pedido→entrega, idea→publicado | stats (estimado) |
| 13 | Perfil del usuario y sus reglas | textos |
| 14 | Cierre | textos |

## Reglas para el agente

- **Las cifras salen del registro, no de la memoria.** Si un dato no está en `stats.json`, la tarjeta lo omite.
- **Horas efectivas = estimación.** Se agrupan los mensajes del usuario en ráfagas (pausa ≤ 20 min, +5 min por
  ráfaga). Rotúlalas «≈» y da el rango que trae el JSON (15 y 30 min).
- **Los proyectos son inferidos** por título de conversación: dilo en la tarjeta (el pie ya lo trae).
- **Tokens**: el total incluye lo releído de caché (suele ser más del 90 %). Muestra también lo que escribió
  el agente, que es la cifra que la gente entiende. El costo de Hermes es estimado a precio de lista.
- **Nivel ≠ ranking.** Las referencias vienen de grupos distintos (usuarios de ChatGPT, programadores en
  empresas, un ranking voluntario de usuarios intensos). Compara con «veces», nunca digas «percentil X».
  Revisa la fecha de cada referencia y actualízala cada año.
- **Rendimiento antes que volumen.** Más tokens no es mejor: muestra el costo por entrega y el retrabajo junto
  al volumen. Las seis cifras son estimadas por palabras clave; el pie lo dice.
- **Autonomía** = horas de sesiones de tareas programadas y subagentes (tope 6 h por sesión) ÷ horas efectivas
  del usuario. Por debajo de 1, el usuario sigue siendo el motor.
- **Llamadas por modelo**: `session_model_usage` tiene una fila por sesión, modelo, tarea y proveedor; se suman
  todas (quedarse con una por modelo subestima a la mitad).
- **Privacidad**: antes de publicar las tarjetas, revisa que no salgan llaves, correos, chats de terceros ni
  datos del empleo del usuario. Los nombres de proyectos los decide el usuario.
- Solo lectura: no escribas en `state.db`. Si pesa mucho, ofrece archivarlo (copia con la API de respaldo de
  SQLite + `hermes sessions export` + `hermes sessions prune --before …`) solo con OK del usuario.

## Archivos

- `scripts/rewind_stats.py`: medición (varias bases, rango, proyectos, horas, tokens, modelos, skills).
- `scripts/tarjetas.py`: HTML de 14 tarjetas + PNG con Chrome sin pantalla.
- `scripts/autoprueba.py`: registro sintético; 22 comprobaciones, incluidas las de rendimiento y las 14 tarjetas.
- `templates/estilo.css`, `templates/textos_ejemplo.json`, `templates/proyectos_ejemplo.json`,
  `templates/entregas_ejemplo.json`, `templates/referencias.json` (fuentes con fecha y enlace).
- `docs/ejemplo/`: el Rewind real con el que nació la skill; `docs/rewind.gif`: presentación animada.
