# Traspaso: regenerar datos de tarea_3 (2026-11-12)

Rama `regenerar-tarea3` (sin merge, sin PR). Hecho: lanzador, 6 casos nuevos, 5 casos antiguos con `ed51c02^`, informe de impacto, README sección 10. Detalle y tiempos: `HOJA_DE_RUTA_REGENERAR.md`.

Pendiente / no hecho (todo por decisión del usuario o fuera de alcance):
- Figuras a rehacer: según `resultados_regenerados/INFORME_IMPACTO.md`, las de los 6 casos (rapido, EPDM, silicona, poliuretano, corcho, resina). Los PNG nuevos están en cada carpeta de caso (no versionados).
- Sin versión intermedia (lame() corregido, sin P13): en sensibilidades no se puede separar el efecto de cada cambio.
- `tarea3_diagnostico.py` (columnas de sensibilidad) y `Tarea_3.py` no se regeneraron.
- Entorno y código antiguo extraído viven en `/tmp/claude-0/` (se pierden si el contenedor se reinicia); recrear según README sección 10.
- Las estimaciones de cómputo de `tarea3_materiales` elástico (~7 min) eran erróneas: real ~90 s.
