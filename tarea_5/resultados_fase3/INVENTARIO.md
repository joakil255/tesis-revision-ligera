# Inventario: qué combinaciones de `Tarea_5.py` ya tienen resultados (2026-11-13, `main` = `acdb00e`)

Fuentes revisadas: `tarea_5/resultados_fase2/` (archivos rastreados), `regresion/referencias_tarea5/C*/meta.json`,
`regresion/logs/factor_perdida/`, `tarea_5/permeo_perdida.py` (cabecera), `tarea_5/permeo_diseno.py` (cabecera) y
`tarea_5/permeo_validar.py` (la puerta F corre `Tarea_5.py` en capa1d con jfm/jfm_pei/conectada).

Leyenda de la columna "Estado":
- **TESIS**: hay un resultado de tubo con la rejilla por defecto (100 frecuencias, 100–1000 Hz) o más fina, con tabla/figura en `resultados_fase2/`.
- **REGRESIÓN**: solo una corrida de regresión corta (19 frecuencias, o menos), pensada para verificar código, no para la tesis.
- **CELDA**: solo hay cálculo de la celda (f_a, f_g), sin corrida del tubo.
- **NADA**: no hay corrida.

## Películas (`tarea_5/permeo_efectivo.py`, `PELICULAS`, l. 30–37)
| Película | E [Pa] | ν | ρ_p [kg/m³] | t [µm] | T [N/m] | Origen |
|---|---|---|---|---|---|---|
| `jfm_pei` | 6.9e9 | 0.36 | 1200 | 75 | 0 | **[PAPER]** JFM2017 §4.1 |
| `wm_polimida` | 2.5e9 | 0.34 | 1420 | 76 | 0 | **[PAPER]** WM2022 §8.1 |
| `mm_pe` | 2.0e9 | 0.36 | 800 | 50 | 1.0 | **[PAPER]** MM2020 §6 |
| `elastomero_20um` | 1e7 | 0.49 | 1100 | 20 | 0 | **[SUPUESTO]**, no medido |
| `elastomero_10um` | 1e7 | 0.49 | 1100 | 10 | 0 | **[SUPUESTO]**, no medido |
| `pet_6um` | 4e9 | 0.38 | 1390 | 6 | 0 | **[SUPUESTO]**, no medido |

## Combinaciones (motor `celda`, térmico adiabático, NMODOS = 8, geometría `columnas` salvo que se diga)
| Morfología | Celda | Película | Escala | eta_p | Estado | Dónde |
|---|---|---|---|---|---|---|
| conectada | jfm | jfm_pei | 1 | 0 | **TESIS** (100 f, F1, F3 con 3 cierres, F4, F5, sensibilidad) | `resultados_fase2/resultados_tarea5_permeo_jfm_conectada.csv`, figuras, tablas de celda; zoom 200–320 Hz en `resultados_fase2/zoom_200-320Hz/` |
| conectada | jfm | jfm_pei | 1 | 0.01, 0.05, 0.1, 0.3 | **TESIS** (100 f; zoom 200–320 Hz/61 f; zoom fino 258–266 Hz/33 f) | `permeo_perdida_barrido.*`, `permeo_perdida_zoom.*`, `permeo_perdida_zoom_fino.*` |
| conectada | jfm | elastomero_20um | 1 | 0, 0.01, 0.05, 0.1, 0.3 | **TESIS** (100 f, solo resumen: A_max, f(A_max), A medio, F4) | `permeo_perdida_barrido.*` |
| conectada | jfm | elastomero_20um / _10um | 0.1 y 0.05 | 0 | **CELDA** (5 candidatos verificados con la celda; f_a, f_g, ancho de banda; sin tubo) | `permeo_diseno_barrido.csv`, `permeo_diseno_verificado.csv` |
| conectada | jfm | jfm_pei | 1 | 0 | REGRESIÓN capa1d (19 f, F2) | C2 / C2v; puerta F (C11) |
| cerrada | jfm | jfm_pei | 1 | 0 | REGRESIÓN (19 f, con F1 y F5; F3 se omite en cerrada) | `regresion/referencias_tarea5/C3` |
| dead_end | jfm | jfm_pei | 1 | 0 | REGRESIÓN (19 f, con F1, F3, F5) | C4 |
| mixta | jfm | jfm_pei | 1 | 0 | REGRESIÓN (19 f, con F1, F3, F5) | C5 |
| conectada | wm | jfm_pei | 1 | 0 | REGRESIÓN (19 f, NOVAL). **Ojo: con la película JFM, no la del paper WM** | C7 |
| conectada | jfm | jfm_pei (T = 1 N/m) | 0.5 | 0 | REGRESIÓN (7 f en 200–320 Hz, Lafarge, NMODOS = 6, NOVAL) | C8 |
| conectada | asintótico (espuma_blanda) | jfm_pei | 1 | 0 | REGRESIÓN (19 f) | C6 |
| conectada | jfm | jfm_pei | 1 | 0 | REGRESIÓN MPI (7 f) y NOSUF/malla 1.5/3 f | C10, C9 |
| cerrada, dead_end, mixta | jfm | cualquier otra película | cualquiera | cualquiera | **NADA** | — |
| cualquiera | wm | wm_polimida (su película de paper) | cualquiera | cualquiera | **NADA** de tubo (la suite C11 valida la celda WM contra el paper) | — |
| conectada | jfm | wm_polimida, mm_pe, elastomero_10um, pet_6um | 1 | cualquiera | **NADA** | — |
| conectada | jfm | jfm_pei | 0.1 | 0 | **NADA** | — |
| conectada | jfm | elastomero_20um / _10um | 0.1 o 0.05 | 0 | **NADA** de tubo (solo CELDA, arriba) | — |

## Lectura del inventario
1. Solo la morfología **conectada con la celda JFM** a escala 1 tiene resultados de tesis, con `jfm_pei` y `elastomero_20um`.
2. Las morfologías cerrada, dead_end y mixta y la celda WM existen solo como regresión de 19 frecuencias con `jfm_pei`
   (rejilla de 50 Hz: no resuelve un pico de pocos Hz). La celda WM nunca se corrió en el tubo con su propia película.
3. La escala 0.1, que es la que cabe en la columna (≈ 3.3 celdas en 15 mm), solo tiene cálculo de celda.
4. Las películas `mm_pe`, `wm_polimida` (en el tubo), `elastomero_10um` y `pet_6um` no tienen ninguna corrida del tubo.
