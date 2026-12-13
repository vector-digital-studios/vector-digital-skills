# Changelog — rewind-anual

## 1.1.0 — 2026-12-13

- Tarjeta «Tu nivel»: compara días al mes, mensajes por día, tokens al mes y gasto por día con referencias
  públicas fechadas (`templates/referencias.json`: Epoch AI, Jellyfish, Viberank), en «veces».
- Tarjeta «Lo que rindió»: costo por entrega, entregas a la primera, retrabajo, autonomía (horas del sistema
  solo por hora del usuario), pedido→entrega e idea→publicado.
- `rewind_stats.py`: bloques `rendimiento` y `ritmo`; opciones `--entregas` y `--correcciones`.
- `tarjetas.py`: 14 tarjetas numeradas por posición; `--referencias` y `--sin-referencias`.
- Estilos de perfil y cierre por clase (ya no dependen del número de tarjeta).
- Autoprueba: 22 comprobaciones.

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
