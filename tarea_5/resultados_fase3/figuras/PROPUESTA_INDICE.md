# Propuesta de cambio en `INDICE_TESIS.md` §5.3 (aprobada y aplicada el 2026-11-17, solo la §5.3; opción B no aplicada)

Solo se cambiaría la §5.3 (l. 426–443), que está escrita a mano. La tabla de la §3 (l. 57–321) la genera
`indice_verificar.py --tabla` y no se toca en esta propuesta (ver opción B al final).

## Texto propuesto (reemplaza el título, el párrafo y la tabla de la §5.3)

### 5.3 (iii) Resultados sin figura

Figuras de resumen rastreadas en git, además de las que cada corrida genera sola (`tarea5_absorcion_*.png`, etc.):
`comparacion_morfologias.png`, `comparacion_morfologias_log.png`, `comparacion_zoom.png`, `comparacion_zoom_fino.png`,
`comparacion_escala.png`, `campana/<caso>/figura_R_A_<caso>.png` (campaña), `diseno_p8/p8_barrido.png` y
`resultados_regenerados/2026-11-12/*/tarea3_reflexion_columnas*.png` (tarea_3 con el código corregido).
Desde el 2026-11-17, las figuras de resumen para la tesis de los resultados de esta sección están en `figuras/` (estilo de la
plantilla FSCA 180, PNG y PDF; detalle, origen y cifras comprobadas en `figuras/FIGURAS.md`).

| Resultado | Documento | Figura de resumen |
|---|---|---|
| Picos resueltos a 0.01 y 0.002 Hz (P2c) | `cierre/RESULTADOS_CIERRE.md` §3 | `figuras/fig_p2c_paso` |
| Sensibilidad del pico de 890 Hz a eta_p (tabla E) | `cierre/RESULTADOS_CIERRE2.md` §E | `figuras/fig_eta_p` (a) |
| F2 por morfología, malla y pérdida (P6, B, C) | `cierre/RESULTADOS_CIERRE.md` §4, `RESULTADOS_CIERRE2.md` §B y §C | **no** (son cifras de control; una tabla basta) |
| Ampliación P4 y P5 | `ampliacion/RESULTADOS_AMPLIACION.md` | P4: `figuras/fig_p4_peliculas`; P5: **no** (obsoleto por D2; su versión vigente está en `fig_wm_cerrada` y `fig_p14b`) |
| Cerrada WM, D1/D2 y sensibilidad a eta_p | `wm_cerrada/RESULTADOS_WM.md` | `figuras/fig_wm_cerrada`; eta_p del pico de 713 Hz: `figuras/fig_eta_p` (b) |
| P7: canal resuelto frente a la TMM y columna x frente a isótropa | `p7/RESULTADOS_P7.md` | Diseño A: `figuras/fig_p7_canal_tmm`; Diseño B: **no** como comparación (solo las automáticas de cada corrida) |
| P14: isótropa frente a anisótropa | `anisotropo/RESULTADOS_ANISO.md` | `figuras/fig_p14a` y `figuras/fig_p14b` |
| Validación elástica de tarea_3 (A, B, C) | `regresion/validacion_elastica/INFORME.md` | A y B2: `figuras/fig_validacion_elastica` (barras; no hay CSV con las curvas); C: **no** |
| Sensibilidades de tarea_3 con el código corregido | `resultados_regenerados/INFORME_IMPACTO.md` | la figura automática ya existía (`tarea3_absorcion_columnas*.png`); versión para la tesis: `figuras/fig_t3_bandas` |

## Opción B (no recomendada ahora): marcar la columna «figura» fila por fila en la tabla de la §3

Exige editar `indice_verificar.py` (los valores `figura=` están escritos en el script, p. ej. l. 431 y 457) y regenerar la tabla
con `indice_verificar.py --tabla`. Afecta a unas 120 filas (T5-R51, T5-E, WM, AMP, P7, ANI, VEL, T3) y el script no está en la
lista aprobada. Tiempo ≈ 20 min más la verificación (la regeneración debe dar los mismos 259 resultados de verificación).
