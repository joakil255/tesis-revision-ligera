# Etapa 3: escala de la celda (`PERMEO_ESCALA`) frente a la columna de 15 mm (2026-11-13)

Alcance: los números y las validaciones que imprime `Tarea_5.py`, sin interpretación física más allá de ellos. La interpretación es de la Etapa 5.
Corridas: `campana/M5`, `M6`, `M8` y `M7` (lanzador `campana.py`; 100 f de 100 a 1000 Hz, con validaciones F1, F3, F4 y F5; caché de celda vacía
y propia de cada caso). Referencia a escala 1: la corrida por defecto de `resultados_fase2/` (no se repitió). Resumen numérico en
`campana/resumen_etapa3.txt`.

## 3.1 Qué implica `PERMEO_ESCALA` (fórmulas de `avisos_validez`, `Tarea_5.py` l. 210–226, y umbrales de `permeo_analitico.validez_F5`, l. 158–172)
- Tamaño de celda: ell = max(2 × 23, 30) mm × escala = **46 mm × escala** (escala 1: 46 mm; escala 0.1: 4.6 mm).
- lambda_min = c0 / f_max = **343 mm** con f_max = 1000 Hz (no depende de la escala).
- Menor dimensión de la muestra: min(w_col, d_col, h_col) = min(15, 30, 50) mm = **15 mm** (columnas).
- f1 en vacío: disco empotrado de radio R = 17 mm × escala (celda jfm), **flexión con T = 0** (F5 no usa T). Para flexión pura,
  f1 ∝ t / R² · sqrt(E / ρ_p). Como `PERMEO_ESCALA` reduce R y **no t** (nota F5: "el espesor t NO se escala"), f1 se multiplica por
  1/escala²: con jfm_pei pasa de 313.1 Hz a escala 1 a 31 307.0 Hz a escala 0.1 (cociente 99.99, impreso por F5).
- Umbrales (los marca el código como **[SUPUESTO]: criterio del usuario**): ell/lambda_min ≤ 0.1; ell/15 mm ≤ 0.2;
  f_max/((1 − 0.12) f1) ≤ 1, con una carga de fluido del 12 %.
- Consecuencia numérica: la condición 2/3 pide ell ≤ 3 mm, es decir **escala ≤ 0.065**. Ni 1 ni 0.1 la cumplen; la escala 0.05 del diseño
  (`permeo_diseno_verificado.csv`, fila 5) sí (2.3 mm / 15 mm = 0.153). A escala 0.1 caben 15 / 4.6 = 3.26 celdas en el ancho.

## 3.2 Avisos F5 y validaciones por caso
| Caso | Variables propias | ell [mm] | F5 1/3 ell/λ_min | F5 2/3 ell/15 mm | f1 en vacío [Hz] | F5 3/3 rigidez | F1 (sin pérdidas / aire) | F3 max\|A_el − A_ríg\| | F4 |
|---|---|---|---|---|---|---|---|---|---|
| E1 escala 1 (fase 2) | ninguna (jfm_pei) | 46.0 | 0.134 AVISO | 3.07 AVISO | 313.1 | 3.63 AVISO | (en fase 2) | (en fase 2) | PASS |
| M5 | `PERMEO_ESCALA=0.1` | 4.6 | 0.0134 OK | 0.307 AVISO | 31 307.0 | 0.0363 OK | 8.9e-12 / 8.9e-12 | **0.000** (a 1000 Hz); con la celda sin película: 0.105 | PASS |
| M6 | `PERMEO_ESCALA=0.1 PELICULA=elastomero_20um PERMEO_T=0.01` | 4.6 | 0.0134 OK | 0.307 AVISO | 355.3 (sin T) | 3.20 AVISO | 8.9e-12 / 8.9e-12 | **0.577** (a 355 Hz); sin película: 0.640 | PASS |
| M8 | M6 + `PERMEO_MALLA_CELDA=0.5` | 4.6 | 0.0134 OK | 0.307 AVISO | 355.3 (sin T) | 3.20 AVISO | 8.9e-12 / 8.9e-12 | 0.577 (a 355 Hz); sin película: 0.640 | PASS |
| M7 | M6 + `PERMEO_ETA_P=0.1` | 4.6 | 0.0134 OK | 0.307 AVISO | 355.3 (sin T) | 3.20 AVISO | 8.9e-12 / 8.9e-12 | 0.282 (a 355 Hz); sin película: 0.345 | PASS |

Notas de la tabla:
- Los F5 de E1 no están guardados en `resultados_fase2/`, porque el CSV de parámetros no los incluye. Son deterministas (dependen de la escala, la película, R y f_max)
  y se leen idénticos en `calibracion/K2_dead_end/corrida.log` y `K3_mixta/corrida.log` (jfm, jfm_pei, escala 1, f_max = 1000 Hz).
- F1: los dos controles deben dar A ≈ 0 (≲ 1e-10) y dan ≤ 8.9e-12 en los 4 casos → **PASS** de hecho (el código no imprime PASS/FAIL para F1).
- F5 3/3 usa f1 sin T. Para M6–M8 el diseño da f1 = 392.0 Hz con T = 0.01 N/m (`permeo_diseno_verificado.csv`, fila 1); con ese f1, el
  valor sería 1000/(0.88 × 392.0) = 2.90: sigue en AVISO.
- **Nota (P9, 2026-11-13).** Desde el commit 7f78b8a, F5 3/3 calcula f1 con `permeo_diseno.f1_vacio`, que incluye T. Las cifras de esta tabla
  son las de las corridas originales, hechas con el código anterior. Con el código actual, M6, M7 y M8 darían f1 = 392.0 Hz y F5 3/3 = 2.90 (AVISO);
  Z6 y Z7 (banda hasta 420 Hz) pasarían de 1.34 a 1.22 (AVISO). Ninguna conclusión cambia. Las demás filas tienen T = 0 y no cambian.
  Detalle: `diseno_p8/INFORME_P8_P9.md`.

## Pico de absorción (100 f, paso 9.09 Hz; `campana/resumen_etapa3.txt`)
| Caso | A_max | f(A_max) [Hz] | A medio 100–1000 Hz | \|R\| mín | Frecuencias con A ≥ A_max/2 |
|---|---|---|---|---|---|
| E1 escala 1, jfm_pei | 0.4765 | 263.6 | 0.0160 | 0.7235 | 1 (263.6 Hz) |
| M5 escala 0.1, jfm_pei | 0.2000 | 636.4 | 0.1357 | 0.8944 | 73 (345.5–1000 Hz) |
| M6 escala 0.1, elastómero | 0.6832 | 354.5 | 0.1331 | 0.5628 | 2 (354.5–363.6 Hz) |
| M8 = M6 con malla fina | 0.6833 | 354.5 | 0.1331 | 0.5627 | 2 |
| M7 = M6 con eta_p = 0.1 | 0.3885 | 354.5 | 0.1430 | 0.7820 | 6 (336.4–381.8 Hz) |

## Convergencia de la celda a escala 0.1 (M6 frente a M8) [VERIFICADO]
Malla de celda 1 (11 201 DOF reducidos) frente a 0.5 (29 514): max|A6 − A8| = **7.0e-5** (en 354.5 Hz), |ΔA_max|/A_max = **1.0e-4**,
max||R6| − |R8|| = 6.2e-5, la misma f(A_max). Pasa el criterio fijado en `MATRIZ.md` (< 1 % en A_max y la misma f(A_max) dentro de un paso).
La malla por defecto basta a escala 0.1 para este caso, que es el único verificado; M5 y M7 usan la misma malla y la misma geometría.

## Lo que queda abierto (para la Etapa 5 o para consultar)
1. **El pico de M6 y M7 está submuestreado** como el de E1: A ≥ A_max/2 en solo 2 frecuencias de M6. El A_max de 0.683 es una cota inferior
   del pico real. Un zoom de 300–420 Hz con 61 f, sin validaciones, cuesta ≈ 30 s por caso con esta celda. **No está en la matriz aprobada:
   requiere tu aprobación.**
2. La condición 2/3 de F5 da AVISO a escala 0.1: el fluido equivalente con 3.3 celdas en el ancho está fuera del rango que el propio código
   considera homogeneizable (umbral [SUPUESTO]). Todo resultado a escala 0.1 hereda ese aviso.
3. En M5, F3 = 0.000: con jfm_pei a escala 0.1, la película y la celda rígida dan la misma A (f1 = 31 kHz). La diferencia con la celda
   sin película es de 0.105.
