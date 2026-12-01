# Hoja de ruta: campaña de resultados de `tarea_5/Tarea_5.py` (fase 3)

Rama: `campana-resultados` (creada desde `origin/main` = `acdb00e`, 2026-11-13). Sin merge y sin force push.
Todo lo nuevo va en `tarea_5/resultados_fase3/`. No se modifican `tarea_5/*.py` ni `tarea_5/resultados_fase2/` ni las referencias de regresión.

## Objetivo
Obtener e interpretar resultados de tesis para lo que aún no los tiene: morfologías `cerrada`, `dead_end` y `mixta`; celda WM; `PERMEO_ESCALA`
(desajuste entre la celda JFM de 46 mm y la columna de 15 mm); y películas supuestas. D7 ya está investigado (ver más abajo): se cita, no se reabre.

## Estado (se actualiza después de cada paso)
| Etapa | Estado | Estimado | Real |
|---|---|---|---|
| 0. Lectura, inventario, hoja de ruta, consulta | **cerrada**, espera confirmación para la Etapa 1 | ~30 min | ~35 min (incluye recrear el entorno: 18 s) |
| 1. Calibración de tiempos | **cerrada**, espera confirmación | ~20 min (cálculo 4–6 min) | ~20 min (cálculo 3.7 min); ver `calibracion/TIEMPOS.md` |
| 2. Matriz y presupuesto (consulta) | **cerrada**: V1 + zoom aprobados | ~15 min | ~15 min |
| 3. Escala de la celda | **cerrada**, espera confirmación; ver `ESCALA.md` | ≈ 8.5–15 min de cálculo + ≈ 15 min de documentación | 6.0 min de cálculo (−50 % frente al punto medio) + ≈ 15 min |
| 4. Corridas de la campaña | **cerrada** (M1–M4, Z1–Z3, Z6, Z7, ZM2, ZM4: código 0) | **corregido: ≈ 43 min de cálculo (35–55)** + 3.5 min de zooms agregados | **44.5 min** (−4 %) |
| 5. Resultados e interpretación | **cerrada** tras la consulta 5.3 (P1, P2 y P3 corridos e incorporados) | ~45 min + ≈ 11 min de cálculo de P1–P3 | ~40 min + 11 min de cálculo + ≈ 25 min de redacción |

Total aproximado del prompt con la opción elegida (d reducida + eta_p = 0.1 en un caso): **≈ 3.5 h** (Etapa 0 35 min + 1 20 min + 2 15 min
+ 3 ≈ 30 min + 4 ≈ 60–80 min + 5 ≈ 45 min), de las cuales ≈ 1.2–1.5 h son cálculo. La cifra fina sale de la Etapa 1.

## Entorno y máquina (paso 0.3)
- `nproc` = 4, `free -g` = 15 GB total, 15 GB libres, sin swap. Es la misma clase de máquina que la de las referencias
  (`regresion/HOJA_DE_RUTA_CONFIG.md` l. 6: 4 CPU, 15 GB): los tiempos de referencia se usan **sin ajuste**.
- El entorno no existía (contenedor nuevo). Se recreó con la receta de `tarea_5/HOJA_DE_RUTA_REFACTOR.md` §(c):
  micromamba 2.4.0 de conda-forge + `regresion/entorno_explicito.txt` → `/tmp/claude-0/mm/envs/fx_desde_yml` en **18 s**.
  `regresion/verificar_entorno.py`: **ENTORNO OK**, 244 paquetes, hash `9e7c0b9d…4cd0` (idéntico al de las referencias).
- Python de todas las corridas: `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`. Si el contenedor se reinicia, repetir la receta (≈ 20 s).

## Lo que ya se sabe (leído en el paso 0; no se vuelve a leer)
- **Variables de `Tarea_5.py`** (cabecera, l. 17–24; `leer_config` l. 88–124): `PERMEO_MORF`, `MATERIAL` (`permeo_jfm` → celda jfm,
  `permeo_wm` → celda wm; l. 54–57), `PELICULA`, `PERMEO_ESCALA`, `PERMEO_ETA_P`, `PERMEO_CACHE`, `FREQ_RANGO`, `NOVAL`, `NO_SHOW`,
  `COMPARAR_CIERRES` (por defecto 1 si no hay `NOVAL`). Barrido por defecto: `np.linspace(100, 1000, 100)` (paso 9.09 Hz).
  Las salidas se escriben en el **cwd** con sufijo `_<material>_<morf>` en los CSV: correr cada caso en su propia carpeta.
- **F5 (`avisos_validez`, l. 210–226):** ell = max(46, 30) mm × escala; lambda_min = c0/f_max; menor dimensión de la muestra =
  min(15, 30, 50) mm = 15 mm; R de la película = 17 mm (jfm) o 15 mm (wm; 21 mm si `cerrada`), × escala; f1 en vacío = flexión
  analítica con T = 0 (ignora T aunque la película la tenga). Con escala ≠ 1 imprime la nota "el espesor t NO se escala".
- **Morfologías (`permeo_efectivo.py` l. 8–13 y 300–330):** conectada = rho de la celda con películas, C adiabática; cerrada = rho' de la celda
  cerrada; dead_end = rho de la celda con película rígida (modos apagados, N = 0) y C(w) de B3; mixta = rho conectada y C(w) de B3.
  Poro ciego adiabático y "poro ciego ADICIONAL de igual radio" son **[SUPUESTO]** del código.
- **Películas (`permeo_efectivo.PELICULAS`, l. 30–37):** `jfm_pei`, `wm_polimida`, `mm_pe` [PAPER]; `elastomero_20um`,
  `elastomero_10um`, `pet_6um` [SUPUESTO] no medidos; `propio` es plantilla.
- **Caché de celda (`tabla_celda`, l. 222–262):** archivo `permeo_tabla_<clave>.csv` en `PERMEO_CACHE`; la clave incluye morfología,
  cierre, celda, película, E, T, eta_p (solo si ≠ 0), N, malla, escala y térmico, **no** las frecuencias: las f que faltan se calculan
  y se agregan. Por eso una corrida de 19 frecuencias (100, 150, …, 1000) reaprovecha solo las que coinciden con otra rejilla.
- **Trampas (`HOJA_DE_RUTA_REFACTOR.md` §(d)):** la celda no corre en MPI; las tablas no son bit a bit reproducibles con caché vacía
  (1e-13–5e-12); no cambiar textos `[F1]`…`[F5]`; no editar `tarea_5/*.py` mientras corre la puerta F; los reinicios matan procesos
  (usar `nohup setsid` y lanzadores reanudables); C11 termina con código 1 por D7.
- **P5:** `permeo_diseno.py` escribe en el cwd con los nombres de `resultados_fase2/`: si hiciera falta, correrlo desde carpeta nueva.
- **D7 (no se reabre):** k = 2.693e-7 m² (convergido en malla y orden) frente a 2.3e-7 m² ±10 % de [JFM2017]; φk = 2.316e-7 coincide;
  la celda abierta coincide con la otra convención. Inconsistencia de definición en los valores publicados (`tarea_5/permeo_validacion_notas.md`).
- **Tiempos de referencia (meta.json de `regresion/referencias_tarea5/`):** C1 (100 f, F1+F3+sensibilidad, caché fija) 285 s; C1v (ídem,
  caché vacía) 1161 s → la celda con 3 cierres y 100 f cuesta ≈ 876 s; C2v−C2 = 112 s (capa1d, 19 f, 3 cierres); casos cortos con
  caché fija: C3 cerrada 5.4 s, C4 dead_end 11.3 s, C5 mixta 11.1 s, C7 WM 5.6 s, C8 escala 0.5 4.0 s.

## Etapas y pasos
### Etapa 0 (sin calcular)
- [x] 0.1 Rama `campana-resultados` y esta hoja (commit).
- [x] 0.2 `INVENTARIO.md` (commit).
- [x] 0.3 `nproc` = 4, `free -g` = 15 GB (arriba).
- [x] 0.4 Consulta respondida (2026-11-13):
  - **Pregunta de la campaña: (d) reducida** = (a) morfologías + (b) escala + WM. Casos nuevos previstos (a confirmar en la Etapa 2):
    1. cerrada, jfm, jfm_pei, escala 1; 2. dead_end, ídem; 3. mixta, ídem (se comparan con la conectada de `resultados_fase2/`);
    4. conectada, celda WM (`MATERIAL=permeo_wm`), `PELICULA=wm_polimida`, escala 1;
    5. conectada, jfm, jfm_pei, `PERMEO_ESCALA=0.1`;
    6. conectada, jfm, mejor candidato de `permeo_diseno_verificado.csv` (fila 1: `elastomero_20um`, escala 0.1, `PERMEO_T=0.01`,
       f_a = 327.9 Hz y f_g = 371.3 Hz según la celda, dist = 0.125, la menor).
  - **eta_p:** 0 en todos, más **un caso con `PERMEO_ETA_P=0.1`** en el caso 6 (valor [SUPUESTO]; un elastómero real tiene pérdida apreciable).

### Etapa 1 (calibración, ~20 min, de ellos ≈ 5–8 min de cálculo)
- 1.1 Una corrida corta por caso nuevo (`FREQ_RANGO=100,1000,19 NOVAL=1 NO_SHOW=1 MPLBACKEND=Agg`, `PERMEO_CACHE` nuevo y vacío en
  `resultados_fase3/calibracion/<caso>/cache`), cwd en `resultados_fase3/calibracion/<caso>/corrida`. Casos: los 6 de 0.4 (el caso 6 con
  eta_p = 0; el de eta_p = 0.1 usa la misma celda, así que su tiempo es el del caso 6). Se mide tiempo total, tiempo de celda (de las líneas impresas) y memoria
  máxima (`resource.getrusage(RUSAGE_CHILDREN).ru_maxrss` desde un envoltorio en Python de la biblioteca estándar).
  Estimación previa: celda ≈ 30–60 s por caso con 19 f (base: (C2v−C2)/3 cierres ≈ 37 s para 19 f; dead_end más barato porque N = 0)
  + tubo ≈ 5–11 s (C3–C5 con caché fija) → ≈ 1 min por caso, ≈ 6–8 min en total (6 casos; WM y escala 0.1 sin medir: pueden diferir).
- 1.2 Tabla morfología / tiempo de celda / tiempo de tubo / memoria y extrapolación a la matriz.
- [x] 1.1–1.2 hechos: `calibracion/TIEMPOS.md`. 6 corridas con código 0, 215 s en total; memoria máxima 1.36 GB. Escala 1: celda 23–54 s
  (1.2–2.8 s/f); escala 0.1: 3–4 s (la malla escala con la geometría: 11 k DOF frente a 132 k). Matriz de 7 casos con 100 f:
  ≈ 18 min sin validaciones, ≈ 55–75 min con validaciones (±30 %).
  Decisión del usuario: **se versiona todo** (mallas `.msh` y el envoltorio `calibracion/calib.py` + `lanzar.sh`); vale también para la campaña.

### Etapa 2 (matriz, ~15 min, consulta)
- [x] 2.1 `MATRIZ.md`: 8 casos M1–M8 (M8 = convergencia de malla de celda a escala 0.1, agregado), variantes V1 ≈ 50–75 min (recomendada), V2 ≈ 20 min, V3 ≈ 30–40 min; zoom opcional +7 min.
- [x] 2.2 Aprobado: V1 completa + zoom Z1–Z3 (≈ 57–82 min de cálculo). Etapa 3 = M5, M6, M8, M7 (≈ 15 min); Etapa 4 = M1–M4 y Z1–Z3 (≈ 62 min).
### Etapa 3 (escala; aprobada con (d))
- [x] 3.1–3.2 `ESCALA.md`: M5 74 s, M6 70 s, M8 150 s, M7 67 s (código 0, F1 ≤ 8.9e-12, F4 PASS en todos). Convergencia M6/M8:
  max|ΔA| = 7.0e-5. A escala 0.1, F5 2/3 da AVISO (0.307 > 0.2; hace falta escala ≤ 0.065). Pico de M6 = 0.683 a 354.5 Hz, submuestreado.
- **Corrección de tiempos (error ≈ −50 %):** con validaciones, la parte de tubo mide ≈ 65 s (no los ≈ 4.5 min de C1). Nueva estimación de
  la Etapa 4: M1 ≈ 3 min, M2 ≈ 11, M3 ≈ 12, M4 ≈ 10.5, Z1–Z3 ≈ 7 → **≈ 43 min (35–55)**. Base: celda de 3 cierres = costo medido por
  frecuencia de la calibración × 100 f + 65 s de tubo.
- Aprobado: zoom de M6/M7 como Z6 y Z7 (300–420 Hz, 61 f, sin validaciones), al final de la Etapa 4.

### Etapa 4 (en curso; lanzada 01:35:21 con `campana.py M1 M2 M3 M4 Z1 Z2 Z3 Z6 Z7`, registro `campana/lanzador_etapa4.log`)
- [x] Bloque M1–M4 (informe 4.2): código 0 en los 4; tiempo real 132 / 632 / 675 / 600 s = **34.0 min** frente a 3 / 11 / 12 / 10.5 min
  = 36.5 min estimados (**−7 %**). Memoria máxima 0.86–1.53 GB. F1 ≤ 8.9e-12 en todos; F4 PASS en todos; F3 (máx |A_el − A_ríg|):
  M2 0.340 (891 Hz), M3 0.472 (264 Hz), M4 0.756 (827 Hz); M1 sin F3 (cerrada). F5: 3 AVISO en los 4 (escala 1).
  Picos con 100 f en `campana/resumen_bloque_M1-M4.txt`: M2 (891 Hz) y M4 (827 Hz) tienen A ≥ A_max/2 en **1 sola frecuencia**, y sus picos
  caen **fuera** de los zooms aprobados (Z2 es 200–320 Hz; M4 no tiene zoom). **Aprobado:** ZM2 (860–920 Hz, 31 f) y ZM4 (800–860 Hz, 31 f),
  sin validaciones, ≈ 2.5 min; se agregan a `campana.py` cuando termine la tanda Z (el lanzador relee el archivo en cada caso).
- [x] Bloque Z1–Z3, Z6, Z7 (código 0): 88 / 147 / 181 / 20 / 22 s = 7.6 min (estimado ≈ 7 + 1 min).
- [x] ZM2 y ZM4 (código 0): 82 / 89 s = 2.9 min (estimado ≈ 2.5 min). F4 PASS en los 9 zooms. Resumen: `campana/resumen_bloque_zoom.txt`.
- **Total de la Etapa 4: 44.5 min de cálculo frente a 46.5 estimados (−4 %).** Etapa 4 cerrada.
- **Hallazgo para la Etapa 5 (sin interpretar):** con eta_p = 0, A(f) tiene rasgos más angostos que 2 Hz. Z1 da 0.046 a 246 Hz, 0.027 a 248 y 0.097 a 250,
  mientras M1 da 0.270 a 245.45 Hz; ZM2 da 0.278 a 892 Hz y 0.009 a 894, mientras M2 da 0.355 a 890.91 Hz. Por eso los A_max de M1/Z1, M2/ZM2 y
  probablemente Z3/ZM4 son **valores de muestreo, no picos resueltos**, igual que con la conectada (fase 2: 0.48 con 100 f, 0.89 con
  2 Hz y 0.97 con 0.25 Hz). Z2 (dead_end, 200–320 Hz) tiene el máximo en el borde (320 Hz) con A = 0.006. Con eta_p = 0.1 (Z7) el pico
  sí está resuelto: 28 f sobre A_max/2.
### Etapa 4 (campaña; lanzador nuevo en `resultados_fase3/`, nombre a confirmar; `nohup setsid`, registro en archivo, sondeo ≥ 5 min)
### Etapa 5 (resultados)
- [x] 5.1 `resumen_casos.py` → `resumen_casos.csv`, `analisis_etapa5.txt`, figura |R| y A por caso en `campana/<caso>/` y 4 figuras
  comparativas (opción aprobada por el usuario: combinadas + comparativas).
- [x] 5.2 `RESULTADOS.md` (borrador): qué se corrió, validaciones, hechos frente a hipótesis por pregunta, tiempos y pendientes P1–P9.
  Datos clave nuevos: bandas de Re(rho_eq) < 0 (conectada 240–280 Hz, WM 182–209 y 816–834 Hz, elastómero a 0.1 326–372 Hz), mixta =
  conectada salvo 891 Hz, dead_end con Re(C_eq) < 0 en 893–950 Hz, cerrada con Re(rho_eq) < 0 hasta 287 Hz. La suite valida contra
  el paper solo la primera banda de WM (D8) y la de JFM (D7).
- [x] 5.3 Consulta respondida: correr P1, P2 (zooms finos de 0.25 Hz, opción elegida) y P3; citar los máximos con eta_p = 0 solo
  como cotas inferiores y marcar [SUPUESTO] lo que depende de películas supuestas; seguir en esta sesión (contexto del usuario al 30 %).
  Casos nuevos en `campana.py`: ZW1, M9 y ZF1–ZF4, todos con código 0 (ZW1 95 s, M9 45 s, ZF 8.5 min; error ≤ 40 %).
  Resultado clave: a 0.25 Hz solo el pico de WM queda resuelto (0.881); cerrada (≥ 0.943), dead_end (≥ 0.476) y mixta (≥ 0.583)
  siguen sin resolver. M9 (escala 0.05) es el único caso con F5 1/3 y 2/3 en OK; da un pico ancho de 0.918 a 645.5 Hz [SUPUESTO].
  Nuevos pendientes en RESULTADOS.md: P2b, P10 (f_a de M9 frente al diseño) y P11 (malla a escala 0.05). Cálculo total: 64.9 min.
- [x] Pendientes nuevos, pedidos por el usuario: P2b (ZG1–ZG3, paso 0.05 Hz, mismo enfoque que P2): la cerrada queda resuelta (0.953 a
  260.95 Hz); dead_end (≥ 0.933) y mixta (≥ 0.769) no. P10: el f_a del diseño es el mínimo de |K| (518–520 Hz en M9), no el cambio de
  signo de Re(ρ) (473–482 Hz); sin error. P11 (M10): malla convergida a escala 0.05 (máx |ΔA| = 1.2e-4). 4.1 min de cálculo frente a
  ≈ 4.5 estimados. Queda P2c. Total de cálculo: 69.0 min.
- [x] PR abierto: https://github.com/joakil255/C-digos_tesis/pull/29 (`campana-resultados` → `main`; sin merge).

## Riesgos
1. **La rejilla por defecto (9.09 Hz) no resuelve el pico de jfm_pei:** con 100 f, A_max = 0.477 a 263.6 Hz; con el zoom fino
   (0.25 Hz) A_max = 0.972 a 262.5 Hz (`resultados_fase2/permeo_perdida_*.csv`). Toda comparación de picos debe usar la misma rejilla
   o un zoom; si no, la diferencia es de muestreo, no de física.
2. Tiempos de celda para morfologías/celdas sin medir con caché vacía (la Etapa 1 lo resuelve). WM y `mm_pe` (T = 1 N/m, modos numéricos)
   pueden costar más.
3. Reinicio del contenedor: borra `/tmp` (entorno) y mata procesos. Mitigación: lanzador reanudable y receta del entorno de 20 s.
4. Diseño a escala 0.1: la fila con t = 10 µm, T = 0.01 N/m tiene f1 en vacío = 292 Hz pero f_a = 791 Hz y f_g = 818 Hz en
   `permeo_diseno_verificado.csv`. Es raro (las demás filas dan f_g por debajo de f1). Se anota, no se investiga sin aprobación.
5. Contexto: si supera ~60 %, se cierra el paso, se actualiza esta hoja, push y aviso para traspaso.
