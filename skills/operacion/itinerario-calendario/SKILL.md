---
name: itinerario-calendario
description: "Usar para planificar semanas o meses en Google Calendar sin solapes ni huecos"
version: 1.0.0
author: Vector Digital
license: MIT
platforms: [windows, macos, linux]
metadata:
  tags: [google-calendar, calendario, itinerario, rutina, planificacion, productividad, verificacion, spanish]
  idioma: es
  requisitos: "Python 3.9+. Planificar y verificar sin red usa solo la biblioteca estándar; escribir en Google necesita google-api-python-client y google-auth."
---

# itinerario-calendario · tu semana en Google Calendar, verificada

Convierte una **rutina semanal** (un JSON que describes una vez) en eventos reales de Google Calendar para una
ventana de fechas, **detecta solapes y descripciones vacías antes de escribir** y **lee el calendario de vuelta**
para demostrar que quedó como se planeó. Es idempotente: correrlo dos veces actualiza, no duplica.

## Cuándo usarla

- «Arma mi semana / mi mes en el calendario», «pon mi rutina de ejercicio, comidas y trabajo».
- «Revisa que mi calendario no tenga cruces» o «¿qué tengo sin descripción?».
- Cambiar la rutina de una ventana (viaje, feriado, semana distinta) sin tocar el resto.

## Reglas que el agente DEBE cumplir

1. **Primero preguntar, después escribir.** Antes de tocar el calendario cierra las dudas en UN solo formulario
   (ver `references/formulario-de-dudas.md`). Si una pregunta queda sin responder, repite solo esa.
2. **Verifica la fecha real antes de agendar «hoy».** No la deduzcas de la conversación: ejecuta `date` y lista el
   día candidato. Si hay ambigüedad, confirma con el usuario («¿hoy es martes 11?»). Agendar en el día equivocado
   pisa una rutina que sí existía.
3. **Simulación primero, siempre.** `plan` imprime el calendario día por día y los avisos; `aplicar` se niega a
   escribir si hay avisos y pide escribir `SI` (o `--si` en terminales no interactivas).
4. **Lee la ventana ANTES de diseñar.** Si está vacía, el lote es solo aditivo; si tiene contenido, protege los
   eventos que no son rutina (cumpleaños, citas) y no los dupliques.
5. **Nunca confíes en la tabla de horarios de un documento**: manda el histórico real del calendario (las últimas
   2–3 semanas con eventos). Las rutinas evolucionan y una tabla vieja miente.
6. **Verifica leyendo de vuelta** con `verificar_ventana.py` y compara la **cobertura** contra lo pedido
   (cuántos bloques de cada actividad), no solo que «existan eventos».
7. **Zona horaria explícita** en cada evento (`America/...` + desfase). Un evento sin zona cae en el día equivocado.
8. **Si te equivocaste de día, restaura** los eventos originales antes de reagendar y verifica ambos días.

## Flujo

```text
python scripts/itinerario.py plan    mi-rutina.json --desde 2026-03-02 --hasta 2026-03-15   # 1. simular (sin red)
python scripts/itinerario.py aplicar mi-rutina.json --desde 2026-03-02 --hasta 2026-03-15 --token token.json   # 2. escribir
python scripts/verificar_ventana.py --token token.json 2026-03-02T00:00:00-06:00 2026-03-16T00:00:00-06:00 \
       --expect gimnasio=6,piscina=4                                                      # 3. leer de vuelta y auditar
```

- `mi-rutina.json` parte de `templates/rutina-ejemplo.json`: `bloques` (la semana tipo), `excepciones` (días libres,
  bloques agregados u omitidos en una fecha) y `reglas` (`requiere`, `prohibe`, `termina_antes`).
- `plan` sale con código 1 si hay avisos: úsalo como puerta antes de escribir.
- Cada evento lleva un id estable (`itin…`): repetir `aplicar` actualiza en lugar de duplicar.
- Un bloque puede traer varias `descripciones`: rotan por semana para que los días no sean idénticos.

## Autorizar Google

Una vez: `references/autorizacion.md` (cliente OAuth de escritorio, ámbito `calendar`, pegar la URL de vuelta). El
token se refresca solo; si Google responde `invalid_grant`, hay que autorizar de nuevo.

## Límites

- Eventos de horario (no de todo el día) y un solo calendario (`primary`). El color usa los ids de Google (1–11).
- No borra nada por su cuenta: para limpiar una ventana, lista, muestra y borra con confirmación.

## Prueba

`python scripts/autoprueba.py` (sin red ni credenciales): expansión, cada tipo de aviso con un fallo inyectado,
rotación, ids, escritura contra un calendario simulado (crear, repetir sin duplicar) y el verificador.
