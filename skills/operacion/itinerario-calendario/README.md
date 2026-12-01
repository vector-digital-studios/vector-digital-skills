# itinerario-calendario

**Describe tu semana una vez en un JSON; la skill la convierte en eventos de Google Calendar, detecta los cruces antes de escribir y lee el calendario de vuelta para demostrar que quedó bien.**

![Licencia MIT](https://img.shields.io/badge/licencia-MIT-FF6A00) ![Versión 1.0.0](https://img.shields.io/badge/versión-1.0.0-111214) ![Multiplataforma](https://img.shields.io/badge/plataforma-Windows%20%7C%20macOS%20%7C%20Linux-555) ![Sin red para probar](https://img.shields.io/badge/autoprueba-sin%20red%20ni%20llaves-5FD38D)

## El problema

Pedirle a un agente «arma mi semana» suele terminar igual: eventos que se pisan, días sin descripción, el lunes
duplicado porque se corrió dos veces, o todo agendado en el día equivocado porque el agente dedujo «hoy» de la
conversación. Y nadie lo comprueba: se mira el calendario «a ojo» y se da por bueno.

## Qué hace

- **Planifica sin red**: lee una rutina semanal (`bloques`), la expande a una ventana de fechas y te enseña el
  calendario día por día antes de tocar nada.
- **Detecta antes de escribir**: solapes (el contacto exacto no cuenta), eventos sin descripción y tus propias
  reglas (`requiere`, `prohibe`, `termina_antes`). Con avisos pendientes, `aplicar` se niega a escribir.
- **No duplica**: cada evento tiene un id estable; repetir el comando actualiza.
- **Verifica leyendo de vuelta**: `verificar_ventana.py` pagina el calendario real y compara la cobertura
  esperada con la obtenida («pedí 6 sesiones de gimnasio, hay 6»).
- **Excepciones por fecha**: un día libre, un bloque extra, un bloque omitido, sin reescribir la rutina.
- **Descripciones rotativas** por semana para que los días no sean idénticos.

## Ejemplo

```text
$ python scripts/itinerario.py plan templates/rutina-ejemplo.json --desde 2026-03-09 --hasta 2026-03-15

MAR 2026-03-10
  00:00-06:30  😴 Sueño
  07:00-07:45  🍳 Desayuno
  08:30-12:45  💼 Trabajo (mañana)
  13:00-14:00  🥗 Almuerzo
  14:15-18:30  💼 Trabajo (tarde)
  19:00-19:50  🏊 Piscina
  20:00-20:45  🍲 Cena

38 eventos entre 2026-03-09 y 2026-03-15
AVISOS: 0
  Todo en orden.
```

Si la piscina empezara a las 20:00 el mismo día que la cena, el plan avisaría
`SOLAPE 20:00-20:45 🍲 Cena vs 20:00-20:50 🏊 Piscina` y `aplicar` no escribiría nada.

## Instalación

Requisitos: **Python 3.9+**. Planificar y verificar con `--archivo` solo usa la biblioteca estándar. Para escribir en
Google: `pip install google-api-python-client google-auth` y un token (ver `references/autorizacion.md`).

**Claude Code (marketplace):**
```text
/plugin marketplace add vector-digital-studios/vector-digital-skills
/plugin install operacion@vector-digital-skills
```

**Copia manual** (Claude Code, Codex, Hermes u otro agente que lea `SKILL.md`):
```text
cp -r itinerario-calendario ~/.claude/skills/            # Claude Code
cp -r itinerario-calendario ~/.codex/skills/             # Codex
cp -r itinerario-calendario ~/.hermes/skills/operacion/  # Hermes Agent
```

## Uso

```text
python scripts/itinerario.py plan    mi-rutina.json --desde 2026-03-02 --hasta 2026-03-15
python scripts/itinerario.py aplicar mi-rutina.json --desde 2026-03-02 --hasta 2026-03-15 --token token.json
python scripts/verificar_ventana.py --token token.json 2026-03-02T00:00:00-06:00 2026-03-16T00:00:00-06:00 --expect gimnasio=6
```

Empieza copiando `templates/rutina-ejemplo.json` (una semana inventada) y cambia los bloques por los tuyos.

## Seguridad

Tu `token.json` da acceso de lectura y escritura a tu calendario: **no lo subas a ningún repositorio**. Esta skill
nunca lo imprime ni lo guarda fuera de la ruta que le indiques. No borra eventos por su cuenta.

## Créditos

Método y reglas nacidos de planificar semanas y un mes completo en Google Calendar con un agente, y de los
incidentes reales de esa práctica (agendar en el día equivocado, duplicados al repetir un lote, tablas de horarios
desactualizadas).

---

## English

**Describe your week once as JSON. This skill turns it into Google Calendar events, catches overlaps and empty
descriptions *before* writing, and reads the calendar back to prove it came out right.**

- `itinerario.py plan` expands a weekly routine to a date window with no network and shows the calendar day by day.
- `aplicar` refuses to write while warnings remain (overlaps, missing descriptions, your own `requires` /
  `forbids` / `ends_before` rules) and asks for a typed `SI`. Events carry stable ids, so re-running updates
  instead of duplicating.
- `verificar_ventana.py` pages the real calendar and compares expected vs actual coverage per activity.
- Pure planning and verification use only the Python standard library; writing needs
  `google-api-python-client` and `google-auth`. Self-test: `python scripts/autoprueba.py` (no network, no keys).
- Never commit `token.json` or `client_secret.json`: they grant read/write access to your calendar.
