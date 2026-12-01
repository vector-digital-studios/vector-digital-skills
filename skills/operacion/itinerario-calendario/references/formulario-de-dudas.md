# Formulario de dudas (antes de escribir en el calendario)

Cuando el usuario pide planificar una semana o un mes, **no escribas nada hasta cerrar estas dudas**. Hazlas en
UN solo mensaje, con opciones cerradas y la recomendada primero. Cada pregunta decide algo distinto:

| # | Eje | Qué decide |
|---|-----|-----------|
| 1 | Ventana exacta | Fechas de inicio y fin; qué base se conserva (comidas, sueño, citas existentes) |
| 2 | Trabajo | Horario fijo o variable; días presenciales y si hay traslado (por trayecto o total) |
| 3 | Ejercicio | Reparto por días y hora; qué actividades compiten por el mismo hueco |
| 4 | Proyectos propios | ¿Se registran o no? Un proyecto «ambiental» no necesita siete bloques por semana |
| 5 | Puntuales | ¿Da las fechas o las reparto yo? |

Reglas aprendidas:

- Si una pregunta vuelve **sin responder**, repite solo esa; no reenvíes el formulario ni asumas la respuesta.
- Acompaña el formulario con los **apuntes que cambian el diseño**: feriados del mes, choques entre su propia
  rutina (por ejemplo, un ejercicio de mañana y un horario de sueño incompatibles) y un token de Google caído
  (manda la URL de autorización en el mismo mensaje: su ida y vuelta se solapa con las respuestas).
- El usuario suele decir «vamos ajustando». El contrato es **entregar un plan discutible, no un hecho consumado**.

## Capacidad real de la semana

Antes de aceptar «ponlo en huecos de semana», suma lo que ya ocupa cada noche. Casi siempre las noches de
semana no tienen hueco para tareas de 2–3 horas: van a feriados y a fines de semana. Dilo como decisión con su
costo («si lo quieres entre semana, sacrificamos una noche de X»), no lo fuerces.

## Reglas de conflicto típicas (verificables con `reglas` del JSON)

- Una instalación con turno fijo (piscina, gimnasio con reserva) es **tope duro**: todo lo demás se acomoda a ella,
  nunca al revés. Se expresa con `termina_antes`.
- Un día presencial suele **quitar** bloques (almuerzo preparado en casa) y **agregar** otros (traslados).
- Un feriado no trae oficina ni traslados; decláralo como supuesto y ofrece rehacerlo si la empresa lo hace trabajar.
- Una salida larga cubre la comida de ese día: no crees el bloque de comida.
- Deja el último sábado del mes libre como colchón.

## Entrega

Reporta la **plantilla semanal** (no los 31 días), las fechas concretas de cada puntual y una lista corta de
«detalles antes de que lo des por bueno» con cada supuesto corregible (duración asumida, feriado, sesión extra).
