# Changelog — itinerario-calendario

## 1.0.0 — 2026-12-01

Primera versión pública. Reescritura genérica de la skill con la que se planificó en Google Calendar el itinerario
real de varias semanas y un mes completo (verificado contra ventanas de más de 240 eventos).

- `itinerario.py plan | aplicar`: rutina semanal JSON → eventos concretos para una ventana de fechas; simulación
  por defecto; `aplicar` se niega a escribir con avisos pendientes y pide confirmación escrita.
- Detección de solapes (el contacto exacto fin = inicio **no** cuenta), eventos sin descripción y reglas propias
  (`requiere`, `prohibe`, `termina_antes`).
- Excepciones por fecha (día libre, bloques agregados u omitidos) y descripciones rotativas por semana.
- Ids de evento estables: repetir `aplicar` actualiza en lugar de duplicar.
- `verificar_ventana.py`: lee el calendario de vuelta con paginación (la API corta en 2500 por página; algunos CLI
  en 25), audita solapes y descripciones y compara la cobertura esperada con la obtenida.
- Referencias: formulario de dudas previo, capacidad real de la semana, reglas de conflicto y autorización de Google.
- Autoprueba de 37 comprobaciones sin red ni credenciales, con fallos inyectados y calendario simulado.
- Lo que cambió frente a la versión de uso interno: sin rutina personal ni rutas fijas (todo es parámetro); el
  lote de eventos ya no está escrito dentro del script, vive en un JSON; los eventos tienen id propio (antes un
  segundo lote duplicaba); el verificador se separó en un núcleo puro que se puede probar sin red.
