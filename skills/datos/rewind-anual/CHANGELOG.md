# Changelog — rewind-anual

## 1.0.0 — 2026-12-13

Primera versión pública. Nace del Rewind 2026 de Vector Digital (17-jul a 13-dic-2026: 2.263 sesiones y
211.369 mensajes leídos en solo lectura).

- `rewind_stats.py`: une varias bases `state.db` sin duplicar; días, mensajes por mes/hora/día, madrugadas,
  proyectos por regex de título, tareas programadas, subagentes, herramientas, skills abiertas, modelos (suma
  todas las filas de `session_model_usage` por tarea y proveedor), tokens con caché aparte, costo estimado y
  horas efectivas con rango.
- `tarjetas.py`: 12 tarjetas de 390×720 con color, logo y notas configurables; PNG con Chrome sin pantalla.
- `autoprueba.py`: registro sintético con dos bases idénticas; 14 comprobaciones.
- Ejemplo real en `docs/ejemplo/` y GIF de presentación.
