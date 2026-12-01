# Tabla única de la forma x frente a la isótropa (TABLA_FORMA_X)

Generada por `tabla_forma_x.py` (no editar a mano; se regenera con el comando del final de esta cabecera). Reúne en una sola
tabla los picos de P14 (`anisotropo/tabla_picos.csv`), P15 (`anisotropo2/tabla_picos2.csv`) y P7 Diseño B
(`p7/corridas/B_M6_x_zoom` y `B_M9_x_zoom`). Ninguna cifra se copió a mano y no se calculó nada con FEM.

## Qué es la forma x

- **Forma isótropa** (la de `tarea_5/Tarea_5.py`, que sigue siendo isótropa por defecto): la columna permeo-elástica usa la
  densidad equivalente de la celda en las tres direcciones (`KpP = ∫ grad p · grad q`).
- **Forma x** (canales en x): la matriz de la columna se reemplaza por (ρ0/ρ_g) ∂x p ∂x q, es decir, densidad diag(ρ_g, ∞, ∞):
  el fluido solo se mueve a lo largo de x. La celda se calcula como un poro axisimétrico de pared rígida, que da la densidad solo
  para el flujo a lo largo de su eje; por eso la forma que la representa es la x (`anisotropo/RESULTADOS_ANISO.md` §5).
  Herramienta: `p7/tubo_anisotropo.py` (sin editar), lanzada por `anisotropo/aniso.py` (P14) y `anisotropo2/aniso2.py` (P15).
  Desde el PROMPT Z la misma forma está disponible dentro de `tarea_5/Tarea_5.py` con `PERMEO_ANISO=x` (equivalente a `tubo_anisotropo.py --forma x`
  con max|Δ| ≤ 1e-10; regresión C12 a C14).
- **Decisión del usuario (2026-11-22):** la forma x es la **base** de la tesis y la isótropa es la **comparación**.

## Supuestos y alcance

- **Orientación D3 [SUPUESTO].** Que los canales estén alineados con x (el eje del tubo) es una decisión del usuario, no una
  medición. Por eso todo el lado x lleva la etiqueta «SUPUESTO D3».
- **eta_p [SUPUESTO]** donde no es 0: no hay un eta_p medido ni citable para PEI ni para wm_polimida (`INDICE_TESIS.md` §5.4
  ítem 2). Esas filas llevan «SUPUESTO eta_p» también en el lado iso.
- **F5 en AVISO a escala 1 y 0.1.** A escala 1, F5 1/3 y 2/3 dan AVISO; a escala 0.1, F5 2/3 (`INDICE_TESIS.md` §5.4 ítem 3, filas
  T5-F5-3 y T5-F5-6). Solo la escala 0.05 cumple los dos. Las diferencias iso frente a x a escala 1 y 0.1 dicen cuánto pesa la
  orientación **dentro del modelo homogeneizado**, fuera de su rango de validez; no son una predicción del material real.

## Criterio de «resuelto» y «cota»

- P14 y P15 (`anisotropo/tabla_aniso.py`, `anisotropo2/tabla_aniso2.py`): máximo de A en la rejilla de la ventana más fina del
  pico; **resuelto** si los dos puntos vecinos difieren de él menos de **1.5 %**; si no, **cota** (inferior, ≥). Los zooms llegan
  hasta un paso de **0.002 Hz**. Los picos agudos de 713 Hz de la celda WM siguen siendo cota a ese paso.
- P7: el máximo lo da `p7/comparar_p7.py` (`pico()`, refinado entre muestras; por eso su frecuencia no cae en la rejilla) sobre la
  unión de la rejilla de 100 f y el zoom de 0.5 Hz. El estado del lado iso es el que da el índice (P7-B5); P7 no aplicó el criterio
  de los vecinos al lado x, así que ese estado queda en «—».

## Cómo leer las columnas

- **celda**: convención de nombres de P14 y P15 (`_wm_` en el caso = celda WM, con D2; si no, celda JFM). **escala** y **eta_p**:
  de la línea de variables del `corrida.log` del origen (`PERMEO_ESCALA`, `PERMEO_ETA_P`; sin la variable, 1 y 0).
- **ΔA = A_x − A_iso** y **Δf/f = (f_x − f_iso)/f_iso**: de las columnas `dA_pico` y `df_rel` de las tablas de origen; en P7, con
  signo, calculados de `A_pico` y `f_pico` del json (el json guarda los valores absolutos).
- **id(s) del índice**: filas de `INDICE_TESIS.md` que leen esta celda directamente; «agregadas» son filas que la usan dentro de un
  mínimo o máximo de varios picos.
- **estado**: «vigente», o el texto «histórica (superada por …)» del índice cuando el lado x de la fila fue reemplazado. La fila
  vigente que la reemplaza dice a cuál sustituye.
- **CSV de origen** (sección final y `TABLA_FORMA_X.csv`): el CSV de resultados (fuera de `cache/`) que contiene la muestra (f, A)
  del pico, con |Δf| ≤ 1e-6·f y |ΔA| ≤ 5e-6; si hay varios, el de paso más fino (columnas `n_cand_*`: cuántos había).
- **No incluido:** las filas que no están en las tablas de origen, como el pico de 713 Hz con eta_p = 0.001 de P14 §4.3 (ANI-16 y
  ANI-17, de `wm_cerrada/corridas`) y los barridos de 100 f (`tabla_100f.csv`, `tabla_100f2.csv`; ANI-11 a ANI-15).

## Cómo se reproduce cada tabla de origen

Con el Python del entorno de regresión (`P=/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`):

```bash
cd tarea_5/resultados_fase3/anisotropo && $P tabla_aniso.py      # P14: tabla_picos.csv y tabla_100f.csv
cd tarea_5/resultados_fase3/anisotropo2 && $P tabla_aniso2.py    # P15: tabla_picos2.csv y tabla_100f2.csv
cd tarea_5/resultados_fase3/p7/corridas && $P ../comparar_p7.py --tubo <a> <b> B_M6_x_zoom/comparacion_x_vs_iso_con_zoom.json
                                                                  # P7: <a> y <b> = claves «a» y «b» del json (igual para M9)
$P tarea_5/resultados_fase3/tabla_forma_x.py                    # esta tabla (desde la raíz del repo)
cd tarea_5 && PERMEO_ANISO=x PELICULA=mm_pe PERMEO_ESCALA=0.05 python Tarea_5.py   # fila de P15 mm_pe e005 sin tubo_anisotropo.py (max|Δ| = 0 frente a anisotropo2/corridas/mm_pe_jfm_e005_x)
```

Los dos primeros comandos son los de la cabecera de cada script y reescriben sus tablas en su carpeta (no se volvieron a correr
en el empaquetado). El de P7 se probó el 2026-11-22 escribiendo en otra carpeta: los dos json salen idénticos (diferencia 0.0).

56 filas (55 vigentes, 1 históricas). Columnas completas y archivos de origen: `TABLA_FORMA_X.csv`.

| id | caso | celda | escala | eta_p | pico | iso: A (f), estado | x: A (f), estado | ΔA = A_x − A_iso | Δf/f | etiqueta iso / x | id(s) del índice | estado | observación |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FX-1 | cerrada_jfm_e1 | JFM | 1 | 0 | 245 Hz | 0.9264 (245.21 Hz), resuelto | 0.3726 (244.72 Hz), resuelto | -0.554 | -0.20 % | VERIFICADO / SUPUESTO D3 | — | vigente | — |
| FX-2 | cerrada_jfm_e1 | JFM | 1 | 0 | grupo 245–281 Hz: máximo del grupo | 0.9596 (260.97 Hz), resuelto | 0.9992 (249.33 Hz), resuelto | 0.040 | -4.46 % | VERIFICADO / SUPUESTO D3 | ANI2-4 | vigente | compara el máximo de banda de cada forma (pueden ser picos distintos) |
| FX-3 | cerrada_jfm_e1 | JFM | 1 | 0 | 251 Hz (x: 249 Hz) | 0.8868 (251.06 Hz), resuelto | 0.9992 (249.33 Hz), resuelto | 0.112 | -0.69 % | VERIFICADO / SUPUESTO D3 | — | vigente | pareja iso ↔ x elegida por cercanía en frecuencia |
| FX-4 | cerrada_jfm_e1 | JFM | 1 | 0 | 255 Hz (solo x: aparece) | — | 0.8215 (255.34 Hz), resuelto | — | — | — / SUPUESTO D3 | — | vigente | aparece en x (sin pico iso) |
| FX-5 | cerrada_jfm_e1 | JFM | 1 | 0 | 261 Hz (solo iso: desaparece en x) | 0.9596 (260.97 Hz), resuelto | — | — | — | VERIFICADO / — | ANI2-13 | vigente | desaparece en x |
| FX-6 | cerrada_jfm_e1 | JFM | 1 | 0 | 281 Hz (x: 279 Hz) | 0.4022 (280.72 Hz), resuelto | 0.2144 (279.18 Hz), resuelto | -0.188 | -0.55 % | VERIFICADO / SUPUESTO D3 | — | vigente | pareja iso ↔ x elegida por cercanía en frecuencia |
| FX-7 | conectada_jfm_e1 | JFM | 1 | 0 | 262 Hz | 0.9805 (262.4 Hz), resuelto | 0.9439 (263.45 Hz), resuelto | -0.037 | +0.40 % | VERIFICADO / SUPUESTO D3 | ANI2-1, ANI2-2 | vigente | lado iso: sustituye a T5-R51-C1 (0.972, `tarea_5/resultados_fase3/RESULTADOS.md`) |
| FX-8 | dead_end_jfm_e1 | JFM | 1 | 0 | 890.2 Hz (solo x: 2.º máximo) | — | 0.9490 (890.174 Hz), resuelto | — | — | — / SUPUESTO D3 | — | vigente | aparece en x (sin pico iso); en x la banda se parte en dos máximos: este es el 2.º |
| FX-9 | dead_end_jfm_e1 | JFM | 1 | 0 | 890 Hz: máximo de la banda | 0.9543 (890.558 Hz), resuelto | 0.9945 (891.71 Hz), resuelto | 0.040 | +0.13 % | VERIFICADO / SUPUESTO D3 | ANI2-5 | vigente | compara el máximo de banda de cada forma (pueden ser picos distintos) |
| FX-10 | dead_end_jfm_e1 | JFM | 1 | 0.001 | 890 Hz, eta_p = 0.001 [SUPUESTO] | 0.9840 (889.75 Hz), resuelto | 0.9858 (889.19 Hz), resuelto | 0.002 | -0.06 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-11 | dead_end_jfm_e1 | JFM | 1 | 0.003 | 890 Hz, eta_p = 0.003 [SUPUESTO] | 0.8317 (889.8 Hz), resuelto | 0.8464 (889.25 Hz), resuelto | 0.015 | -0.06 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-12 | dead_end_jfm_e1 | JFM | 1 | 0.01 | 890 Hz, eta_p = 0.01 [SUPUESTO] | 0.9224 (888.05 Hz), resuelto | 0.9246 (887.55 Hz), resuelto | 0.002 | -0.06 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-13 | dead_end_jfm_e1 | JFM | 1 | 0.03 | 890 Hz, eta_p = 0.03 [SUPUESTO] | 0.9656 (888.1 Hz), resuelto | 0.9669 (887.6 Hz), resuelto | 0.001 | -0.06 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-14 | dead_end_jfm_e1 | JFM | 1 | 0.1 | 890 Hz, eta_p = 0.1 [SUPUESTO] | 0.6032 (892.2 Hz), resuelto | 0.6089 (891.8 Hz), resuelto | 0.006 | -0.04 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-15 | mixta_jfm_e1 | JFM | 1 | 0 | 262 Hz | 0.9806 (262.4 Hz), resuelto | 0.9441 (263.45 Hz), resuelto | -0.037 | +0.40 % | VERIFICADO / SUPUESTO D3 | ANI2-3 | vigente | — |
| FX-16 | mixta_jfm_e1 | JFM | 1 | 0 | 890 Hz: máximo de la banda | 0.8821 (890.718 Hz), resuelto | 0.9884 (890.384 Hz), resuelto | 0.106 | -0.04 % | VERIFICADO / SUPUESTO D3 | ANI2-6 | vigente | compara el máximo de banda de cada forma (pueden ser picos distintos) |
| FX-17 | mixta_jfm_e1 | JFM | 1 | 0 | 891.5 Hz (solo x: 2.º máximo) | — | 0.8716 (891.548 Hz), resuelto | — | — | — / SUPUESTO D3 | — | vigente | aparece en x (sin pico iso); en x la banda se parte en dos máximos: este es el 2.º |
| FX-18 | mixta_jfm_e1 | JFM | 1 | 0.001 | 890 Hz, eta_p = 0.001 [SUPUESTO] | 0.9764 (889.95 Hz), resuelto | 0.9776 (889.44 Hz), resuelto | 0.001 | -0.06 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-19 | mixta_jfm_e1 | JFM | 1 | 0.003 | 890 Hz, eta_p = 0.003 [SUPUESTO] | 0.8149 (889.95 Hz), resuelto | 0.8307 (889.5 Hz), resuelto | 0.016 | -0.05 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-20 | mixta_jfm_e1 | JFM | 1 | 0.01 | 890 Hz, eta_p = 0.01 [SUPUESTO] | 0.9268 (888.1 Hz), resuelto | 0.9291 (887.65 Hz), resuelto | 0.002 | -0.05 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-21 | mixta_jfm_e1 | JFM | 1 | 0.03 | 890 Hz, eta_p = 0.03 [SUPUESTO] | 0.9596 (888.2 Hz), resuelto | 0.9606 (887.7 Hz), resuelto | 0.001 | -0.06 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-22 | mixta_jfm_e1 | JFM | 1 | 0.1 | 890 Hz, eta_p = 0.1 [SUPUESTO] | 0.5981 (892.4 Hz), resuelto | 0.6025 (892 Hz), resuelto | 0.004 | -0.04 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-7, ANI2-7b, ANI2-8) | vigente | — |
| FX-23 | mm_pe_jfm_e1 | JFM | 1 | 0 | 522 Hz | 0.7900 (522.5 Hz), resuelto | 0.7069 (522.15 Hz), resuelto | -0.083 | -0.07 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI-1, ANI-2, ANI-8, ANI2-14) | vigente | — |
| FX-24 | pet_6um_jfm_e1 | JFM | 1 | 0 | 538 Hz | 0.2432 (538.5 Hz), resuelto | 0.2455 (538.5 Hz), resuelto | 0.002 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI2-12) | vigente | — |
| FX-25 | pet_6um_jfm_e1 | JFM | 1 | 0 | 748 Hz | 0.2828 (748.5 Hz), resuelto | 0.2851 (748.5 Hz), resuelto | 0.002 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI2-12) | vigente | — |
| FX-26 | pet_6um_jfm_e1 | JFM | 1 | 0 | 993 Hz | 0.2324 (993.5 Hz), resuelto | 0.2342 (993.5 Hz), resuelto | 0.002 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI2-12) | vigente | — |
| FX-27 | wm_polimida_jfm_e1 | JFM | 1 | 0 | 640 Hz | 0.7279 (642.65 Hz), resuelto | 0.5574 (635.9 Hz), resuelto | -0.170 | -1.05 % | VERIFICADO / SUPUESTO D3 | ANI-9 (agregadas: ANI-1, ANI-2, ANI2-14) | vigente | — |
| FX-28 | cerrada_wm_e1 | WM | 1 | 0 | 407 Hz (1.ª banda) | 0.7163 (407 Hz), resuelto | 0.6097 (402.92 Hz), resuelto | -0.107 | -1.00 % | VERIFICADO / SUPUESTO D3 | ANI-10 (agregadas: ANI-1, ANI-2, ANI2-14) | vigente | — |
| FX-29 | cerrada_wm_e1 | WM | 1 | 0 | 942 Hz (2.ª banda, máximo nuevo bajo 945.5 Hz) | 0.9197 (941.3 Hz), resuelto | 0.8879 (942.3 Hz), resuelto | -0.032 | +0.11 % | VERIFICADO / SUPUESTO D3 | ANI2-11 | vigente | máximo bajo las ventanas de P14 (hallazgo de P15) |
| FX-30 | cerrada_wm_e1 | WM | 1 | 0 | 2.ª banda: máximo de la banda (iso 955 Hz de P14, x 942 Hz) | 0.9665 (955.25 Hz), resuelto | 0.8879 (942.3 Hz), resuelto | -0.079 | -1.36 % | VERIFICADO / SUPUESTO D3 | ANI2-10, ANI2-9 (agregadas: ANI2-14) | vigente | compara el máximo de banda de cada forma (pueden ser picos distintos); lado x: sustituye a ANI-4 (0.753, `tarea_5/resultados_fase3/anisotropo/RESULTADOS_ANISO.md`) |
| FX-31 | cerrada_wm_e1 | WM | 1 | 0 | 955 Hz (2.ª banda) | 0.9665 (955.25 Hz), resuelto | 0.7529 (954.65 Hz), resuelto | -0.214 | -0.06 % | VERIFICADO / SUPUESTO D3 | ANI-3, ANI-4 (agregadas: ANI-1, ANI-2, ANI-8) | histórica (superada por ANI2-9: el máximo x de la 2.ª banda WM está en 942.3 Hz, bajo las ventanas de P14) | el lado iso sigue vigente (ANI-3); fila vigente: FX-30 |
| FX-32 | cerrada_wm_e1 | WM | 1 | 0.001 | 407 Hz (1.ª banda), eta_p = 0.001 [SUPUESTO] | 0.6656 (407 Hz), resuelto | 0.5564 (402.96 Hz), resuelto | -0.109 | -0.99 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-33 | cerrada_wm_e1 | WM | 1 | 0.001 | 942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.001 [SUPUESTO] | 0.9994 (941.3 Hz), resuelto | 0.9987 (942.3 Hz), resuelto | -0.001 | +0.11 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | máximo bajo las ventanas de P14 (hallazgo de P15) |
| FX-34 | cerrada_wm_e1 | WM | 1 | 0.001 | 955 Hz (2.ª banda, máximo original), eta_p = 0.001 [SUPUESTO] | 0.9329 (954.8 Hz), resuelto | 0.7495 (954.5 Hz), resuelto | -0.183 | -0.03 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-35 | cerrada_wm_e1 | WM | 1 | 0.003 | 407 Hz (1.ª banda), eta_p = 0.003 [SUPUESTO] | 0.8012 (404.6 Hz), resuelto | 0.7552 (405.4 Hz), resuelto | -0.046 | +0.20 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-36 | cerrada_wm_e1 | WM | 1 | 0.003 | 942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.003 [SUPUESTO] | 0.9100 (941.3 Hz), resuelto | 0.9339 (942.4 Hz), resuelto | 0.024 | +0.12 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | máximo bajo las ventanas de P14 (hallazgo de P15) |
| FX-37 | cerrada_wm_e1 | WM | 1 | 0.003 | 955 Hz (2.ª banda, máximo original), eta_p = 0.003 [SUPUESTO] | 0.9752 (951.9 Hz), resuelto | 0.8989 (952.4 Hz), resuelto | -0.076 | +0.05 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-38 | cerrada_wm_e1 | WM | 1 | 0.01 | 407 Hz (1.ª banda), eta_p = 0.01 [SUPUESTO] | 0.9985 (404.6 Hz), resuelto | 0.9925 (405.5 Hz), resuelto | -0.006 | +0.22 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-39 | cerrada_wm_e1 | WM | 1 | 0.01 | 955 Hz (2.ª banda), eta_p = 0.01 [SUPUESTO] | 0.9826 (951.7 Hz), resuelto | 0.9922 (952.2 Hz), resuelto | 0.010 | +0.05 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-40 | cerrada_wm_e1 | WM | 1 | 0.03 | 407 Hz (1.ª banda), eta_p = 0.03 [SUPUESTO] | 0.8376 (405 Hz), resuelto | 0.8538 (405.8 Hz), resuelto | 0.016 | +0.20 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-41 | cerrada_wm_e1 | WM | 1 | 0.03 | 955 Hz (2.ª banda), eta_p = 0.03 [SUPUESTO] | 0.7654 (951 Hz), resuelto | 0.7717 (951.4 Hz), resuelto | 0.006 | +0.04 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-42 | cerrada_wm_e1 | WM | 1 | 0.1 | 407 Hz (1.ª banda), eta_p = 0.1 [SUPUESTO] | 0.4345 (407.4 Hz), resuelto | 0.4388 (407.8 Hz), resuelto | 0.004 | +0.10 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-43 | cerrada_wm_e1 | WM | 1 | 0.1 | 955 Hz (2.ª banda), eta_p = 0.1 [SUPUESTO] | 0.3797 (952.2 Hz), resuelto | 0.3827 (952.4 Hz), resuelto | 0.003 | +0.02 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — | vigente | — |
| FX-44 | conectada_wm_e1 | WM | 1 | 0 | 197 Hz (1.ª banda) | 0.6872 (196.75 Hz), cota | 0.8214 (197.13 Hz), resuelto | 0.134 | +0.19 % | VERIFICADO / SUPUESTO D3 | ANI-18 (agregadas: ANI-1, ANI-2, ANI-8, ANI2-14) | vigente | lado iso: sustituye a T5-WM-1 (0.470, `tarea_5/resultados_fase3/RESULTADOS.md`) |
| FX-45 | conectada_wm_e1 | WM | 1 | 0 | 830 Hz (2.ª banda) | 0.8807 (830.25 Hz), resuelto | 0.8214 (824.2 Hz), resuelto | -0.059 | -0.73 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI-1, ANI-2, ANI-8, ANI2-14) | vigente | — |
| FX-46 | dead_end_wm_e1 | WM | 1 | 0 | 713 Hz (agudo) | 0.9242 (713.032 Hz), cota | 0.9876 (712.94 Hz), cota | 0.063 | -0.01 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI-8) | vigente | — |
| FX-47 | mixta_wm_e1 | WM | 1 | 0 | 197 Hz (1.ª banda) | 0.7238 (196.65 Hz), resuelto | 0.8213 (197.13 Hz), resuelto | 0.098 | +0.24 % | VERIFICADO / SUPUESTO D3 | ANI-5, ANI-6, ANI-7 (agregadas: ANI-1, ANI-2, ANI-8, ANI2-14) | vigente | — |
| FX-48 | mixta_wm_e1 | WM | 1 | 0 | 713 Hz (agudo) | 0.9776 (713.166 Hz), cota | 0.9469 (713.18 Hz), cota | -0.031 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI-8) | vigente | — |
| FX-49 | mixta_wm_e1 | WM | 1 | 0 | 830 Hz (2.ª banda) | 0.8806 (830.25 Hz), resuelto | 0.8162 (824.2 Hz), resuelto | -0.064 | -0.73 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI-1, ANI-2, ANI-8, ANI2-14) | vigente | — |
| FX-50 | M5_e01 | JFM | 0.1 | 0 | 636 Hz (pico ancho; rejilla de 100 f) | 0.2000 (636.364 Hz), resuelto | 0.2009 (636.364 Hz), resuelto | 0.001 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI2-12) | vigente | — |
| FX-51 | M6 (P7, Diseño B) | JFM | 0.1 | 0 | pico de M6 (banda 319.5–390 Hz) | 0.8928 (358.29 Hz), resuelto | 0.9350 (359.094 Hz) | 0.042 | +0.22 % | VERIFICADO / SUPUESTO D3 | P7-B1, P7-B5 (agregadas: P7-B4) | vigente | el json de P7 guarda \|ΔA\| y \|Δf\|/f; aquí con signo, calculados de A_pico y f_pico; f del pico fuera de la rejilla de 0.5 Hz: es el máximo refinado por `p7/comparar_p7.py` (pico()); P7 no aplicó el criterio de los vecinos al lado x; lado iso: sustituye a P7-B6 (0.687, `tarea_5/resultados_fase3/p7/RESULTADOS_P7.md`) |
| FX-52 | M7_e01 | JFM | 0.1 | 0.1 | 358 Hz, eta_p = 0.1 [SUPUESTO] | 0.3982 (358 Hz), resuelto | 0.4067 (358 Hz), resuelto | 0.008 | +0.00 % | SUPUESTO eta_p / SUPUESTO D3 y eta_p | — (agregadas: ANI2-12) | vigente | — |
| FX-53 | M9 (P7, Diseño B) | JFM | 0.05 | 0 | pico de M9 (banda 610–680.5 Hz) | 0.9469 (650.182 Hz) | 0.9000 (650.8 Hz) | -0.047 | +0.10 % | VERIFICADO / SUPUESTO D3 | P7-B2, P7-B3 (agregadas: P7-B4) | vigente | el json de P7 guarda \|ΔA\| y \|Δf\|/f; aquí con signo, calculados de A_pico y f_pico; f del pico fuera de la rejilla de 0.5 Hz: es el máximo refinado por `p7/comparar_p7.py` (pico()); P7 no aplicó el criterio de los vecinos al lado x |
| FX-54 | mm_pe_jfm_e005 | JFM | 0.05 | 0 | 700 Hz (pico ancho; rejilla de 100 f) | 0.3275 (700 Hz), resuelto | 0.3259 (700 Hz), resuelto | -0.002 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI2-12) | vigente | — |
| FX-55 | pet_6um_jfm_e005 | JFM | 0.05 | 0 | 700 Hz (pico ancho; rejilla de 100 f) | 0.3279 (700 Hz), resuelto | 0.3262 (700 Hz), resuelto | -0.002 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI2-12) | vigente | — |
| FX-56 | wm_polimida_jfm_e005 | JFM | 0.05 | 0 | 700 Hz (pico ancho; rejilla de 100 f) | 0.3275 (700 Hz), resuelto | 0.3259 (700 Hz), resuelto | -0.002 | +0.00 % | VERIFICADO / SUPUESTO D3 | — (agregadas: ANI2-12) | vigente | — |

## Origen de cada fila

| id | tabla o json | CSV iso | CSV x | corrida.log de las variables |
|---|---|---|---|---|
| FX-1 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_iso_245.05-245.35-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_244.55-244.85-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_244.55-244.85-31/corrida.log` |
| FX-2 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_iso_260.8-261.1-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_249.2-249.5-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_249.2-249.5-31/corrida.log` |
| FX-3 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_iso_250.9-251.2-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_249.2-249.5-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_249.2-249.5-31/corrida.log` |
| FX-4 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | — | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_255.2-255.5-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_255.2-255.5-31/corrida.log` |
| FX-5 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_iso_260.8-261.1-31/resultados_tarea5_permeo_jfm_cerrada.csv` | — | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_iso_260.8-261.1-31/corrida.log` |
| FX-6 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_iso_280.55-280.85-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_279.05-279.35-31/resultados_tarea5_permeo_jfm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_jfm_e1_x_279.05-279.35-31/corrida.log` |
| FX-7 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/conectada_jfm_e1_iso_261.75-263.25-31/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/conectada_jfm_e1_x_262.75-264.25-31/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/conectada_jfm_e1_x_262.75-264.25-31/corrida.log` |
| FX-8 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | — | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_x_890.14-890.2-31/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_x_890.14-890.2-31/corrida.log` |
| FX-9 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/DE002/corrida/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_x_891.68-891.74-31/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_x_891.68-891.74-31/corrida.log` |
| FX-10 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFDE001/corrida/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.001_x_889.05-889.35-31/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.001_x_889.05-889.35-31/corrida.log` |
| FX-11 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFDE003/corrida/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.003_x_888.45-889.95-31/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.003_x_888.45-889.95-31/corrida.log` |
| FX-12 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/E01DE05/corrida/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.01_x_887.5-889-31/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.01_x_887.5-889-31/corrida.log` |
| FX-13 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFDE03/corrida/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.03_x_887-889-21/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.03_x_887-889-21/corrida.log` |
| FX-14 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFDE1/corrida/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.1_x_889-895-31/resultados_tarea5_permeo_jfm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/dead_end_jfm_e1_etap0.1_x_889-895-31/corrida.log` |
| FX-15 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_iso_261.75-263.25-31/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_x_262.75-264.25-31/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_x_262.75-264.25-31/corrida.log` |
| FX-16 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/MX002/corrida/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_x_890.35-890.41-31/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_x_890.35-890.41-31/corrida.log` |
| FX-17 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | — | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_x_891.52-891.58-31/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_x_891.52-891.58-31/corrida.log` |
| FX-18 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFMX001/corrida/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.001_x_889.25-889.55-31/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.001_x_889.25-889.55-31/corrida.log` |
| FX-19 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFMX003/corrida/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.003_x_889.4-890.4-21/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.003_x_889.4-890.4-21/corrida.log` |
| FX-20 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/E01MX05/corrida/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.01_x_887.5-889-31/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.01_x_887.5-889-31/corrida.log` |
| FX-21 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFMX03/corrida/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.03_x_887-889-21/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.03_x_887-889-21/corrida.log` |
| FX-22 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/cierre/campana/EFMX1/corrida/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.1_x_889-895-31/resultados_tarea5_permeo_jfm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mixta_jfm_e1_etap0.1_x_889-895-31/corrida.log` |
| FX-23 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/ampliacion/corridas/Z_P4_mm_pe_e1_518.5-536.5-73/corrida/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mm_pe_jfm_e1_x_521.4-522.9-31/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mm_pe_jfm_e1_x_521.4-522.9-31/corrida.log` |
| FX-24 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/ampliacion/corridas/Z_P4_pet_6um_e1_527.5-545.5-73/corrida/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e1_x_527.5-545.5-73/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e1_x_527.5-545.5-73/corrida.log` |
| FX-25 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/ampliacion/corridas/Z_P4_pet_6um_e1_736.5-754.5-73/corrida/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e1_x_736.5-754.5-73/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e1_x_736.5-754.5-73/corrida.log` |
| FX-26 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/ampliacion/corridas/Z_P4_pet_6um_e1_982-1000-73/corrida/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e1_x_982-1000-73/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e1_x_982-1000-73/corrida.log` |
| FX-27 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/ampliacion/corridas/Z_P4_wm_polimida_e1_641.5-643.5-41/corrida/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/wm_polimida_jfm_e1_x_635.15-636.65-31/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/wm_polimida_jfm_e1_x_635.15-636.65-31/corrida.log` |
| FX-28 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/Z_W_cerrada_e1_406.25-407.75-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/cerrada_wm_e1_x_402.77-403.07-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/cerrada_wm_e1_x_402.77-403.07-31/corrida.log` |
| FX-29 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_iso_940-943-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_x_941-944-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_x_941-944-31/corrida.log` |
| FX-30 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/Z_W_cerrada_e1_954.5-956-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_x_941-944-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_x_941-944-31/corrida.log` |
| FX-31 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/Z_W_cerrada_e1_954.5-956-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/cerrada_wm_e1_x_954.5-956-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/cerrada_wm_e1_x_954.5-956-31/corrida.log` |
| FX-32 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.001_405.5-408.5-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.001_x_402.7-403.3-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.001_x_402.7-403.3-31/corrida.log` |
| FX-33 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.001_iso_940-943-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.001_x_941-944-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.001_x_941-944-31/corrida.log` |
| FX-34 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.001_953.5-956.5-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.001_x_953.5-956.5-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.001_x_953.5-956.5-31/corrida.log` |
| FX-35 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.003_403-406-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.003_x_403-406-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.003_x_403-406-31/corrida.log` |
| FX-36 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.003_iso_940-943-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.003_x_941-944-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.003_x_941-944-31/corrida.log` |
| FX-37 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.003_950.5-953.5-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.003_x_950.5-953.5-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.003_x_950.5-953.5-31/corrida.log` |
| FX-38 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.01_403-406-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.01_x_403-406-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.01_x_403-406-31/corrida.log` |
| FX-39 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.01_950-953-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.01_x_950-953-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.01_x_950-953-31/corrida.log` |
| FX-40 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.03_402-408-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.03_x_402-408-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.03_x_402-408-31/corrida.log` |
| FX-41 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.03_948-954-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.03_x_948-954-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.03_x_948-954-31/corrida.log` |
| FX-42 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.1_404-410-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.1_x_404-410-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.1_x_404-410-31/corrida.log` |
| FX-43 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/E_W_cerrada_e1_0.1_949-955-31/corrida/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.1_x_949-955-31/resultados_tarea5_permeo_wm_cerrada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/cerrada_wm_e1_etap0.1_x_949-955-31/corrida.log` |
| FX-44 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/ampliacion/corridas/Z_P5_conectada_e1_195-199-17/corrida/resultados_tarea5_permeo_wm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/conectada_wm_e1_x_196.98-197.28-31/resultados_tarea5_permeo_wm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/conectada_wm_e1_x_196.98-197.28-31/corrida.log` |
| FX-45 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/campana/ZF4/corrida/resultados_tarea5_permeo_wm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/conectada_wm_e1_x_823.45-824.95-31/resultados_tarea5_permeo_wm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/conectada_wm_e1_x_823.45-824.95-31/corrida.log` |
| FX-46 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/Z_W_dead_end_e1_712.98-713.08-51/corrida/resultados_tarea5_permeo_wm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/dead_end_wm_e1_x_712.91-712.97-31/resultados_tarea5_permeo_wm_dead_end.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/dead_end_wm_e1_x_712.91-712.97-31/corrida.log` |
| FX-47 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/Z_W_mixta_e1_196-197.5-31/corrida/resultados_tarea5_permeo_wm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mixta_wm_e1_x_196.98-197.28-31/resultados_tarea5_permeo_wm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mixta_wm_e1_x_196.98-197.28-31/corrida.log` |
| FX-48 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/Z_W_mixta_e1_713.11-713.21-51/corrida/resultados_tarea5_permeo_wm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mixta_wm_e1_x_713.11-713.21-51/resultados_tarea5_permeo_wm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mixta_wm_e1_x_713.11-713.21-51/corrida.log` |
| FX-49 | `tarea_5/resultados_fase3/anisotropo/tabla_picos.csv` | `tarea_5/resultados_fase3/wm_cerrada/corridas/Z_W_mixta_e1_818.5-836.5-73/corrida/resultados_tarea5_permeo_wm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mixta_wm_e1_x_823.45-824.95-31/resultados_tarea5_permeo_wm_mixta.csv` | `tarea_5/resultados_fase3/anisotropo/corridas/mixta_wm_e1_x_823.45-824.95-31/corrida.log` |
| FX-50 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/M5_e01_iso/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/M5_e01_x/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/M5_e01_x/corrida.log` |
| FX-51 | `tarea_5/resultados_fase3/p7/corridas/B_M6_x_zoom/comparacion_x_vs_iso_con_zoom.json` | `tarea_5/resultados_fase3/p7/corridas/B_M6_iso/resultados_tarea5_permeo_jfm_conectada.csv + tarea_5/resultados_fase3/p7/corridas/B_M6_iso_zoom/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/p7/corridas/B_M6_x/resultados_tarea5_permeo_jfm_conectada.csv + tarea_5/resultados_fase3/p7/corridas/B_M6_x_zoom/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/p7/corridas/B_M6_x_zoom/corrida.log` |
| FX-52 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/campana/Z7/corrida/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/M7_e01_x_300-420-61/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/M7_e01_x_300-420-61/corrida.log` |
| FX-53 | `tarea_5/resultados_fase3/p7/corridas/B_M9_x_zoom/comparacion_x_vs_iso_con_zoom.json` | `tarea_5/resultados_fase3/p7/corridas/B_M9_iso/resultados_tarea5_permeo_jfm_conectada.csv + tarea_5/resultados_fase3/p7/corridas/B_M9_iso_zoom/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/p7/corridas/B_M9_x/resultados_tarea5_permeo_jfm_conectada.csv + tarea_5/resultados_fase3/p7/corridas/B_M9_x_zoom/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/p7/corridas/B_M9_x_zoom/corrida.log` |
| FX-54 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mm_pe_jfm_e005_iso/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mm_pe_jfm_e005_x/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mm_pe_jfm_e005_x/corrida.log` |
| FX-55 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e005_iso/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e005_x/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/pet_6um_jfm_e005_x/corrida.log` |
| FX-56 | `tarea_5/resultados_fase3/anisotropo2/tabla_picos2.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mm_pe_jfm_e005_iso/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mm_pe_jfm_e005_x/resultados_tarea5_permeo_jfm_conectada.csv` | `tarea_5/resultados_fase3/anisotropo2/corridas/mm_pe_jfm_e005_x/corrida.log` |

## Comprobación contra el índice

Cada fila ANI-*, ANI2-* y P7-B* de `indice_verificar.py` recalculada con los valores de esta tabla (misma función `comparar`). NO_APLICA = la fila lee datos que no están en esta tabla (barridos de 100 f, otras corridas).

| id del índice | cifra escrita | valor desde la tabla | resultado |
|---|---|---|---|
| P7-B1 | 0.042 | 0.0421849 | COINCIDE |
| P7-B2 | 0.047 | -0.0469576 | COINCIDE |
| P7-B3 | 0.022 | — | NO_APLICA |
| P7-B4 | 0.22 % | 0.224375 | COINCIDE |
| P7-B5 | 0.893 | 0.89279 | COINCIDE |
| P7-B6 | 0.687 | — | NO_APLICA |
| ANI-1 | 0.06 | 0.0593001 | COINCIDE |
| ANI-2 | 0.21 | 0.21358 | COINCIDE |
| ANI-3 | 0.967 | 0.966501 | COINCIDE |
| ANI-4 | 0.753 | 0.752922 | COINCIDE |
| ANI-5 | 0.724 | 0.723776 | COINCIDE |
| ANI-6 | 0.821 | 0.821324 | COINCIDE |
| ANI-7 | 0.10 | 0.0975472 | COINCIDE |
| ANI-8 | 0.73 % | 0.728696 | COINCIDE |
| ANI-9 | −1.05 % | -1.05034 | COINCIDE |
| ANI-10 | −1.00 % | -1.00246 | COINCIDE |
| ANI-11 | 0.007 | — | NO_APLICA |
| ANI-12 | 0.011 | — | NO_APLICA |
| ANI-13 | 0.023 | — | NO_APLICA |
| ANI-14 | 3 % | — | NO_APLICA |
| ANI-15 | 23 % | — | NO_APLICA |
| ANI-16 | +0.0006 | — | NO_APLICA |
| ANI-17 | −0.008 % | — | NO_APLICA |
| ANI-18 | 0.6872 | 0.687225 | COINCIDE |
| ANI2-1 | 0.9439 | 0.943922 | COINCIDE |
| ANI2-2 | 0.9805 | 0.980489 | COINCIDE |
| ANI2-3 | 0.9441 | 0.944065 | COINCIDE |
| ANI2-4 | 0.9992 | 0.999214 | COINCIDE |
| ANI2-5 | 0.9945 | 0.994528 | COINCIDE |
| ANI2-6 | 0.9884 | 0.988446 | COINCIDE |
| ANI2-7 | 0.603 | 0.602533 | COINCIDE |
| ANI2-7b | 0.986 | 0.985796 | COINCIDE |
| ANI2-8 | 0.016 | 0.0158691 | COINCIDE |
| ANI2-9 | 0.8879 | 0.887881 | COINCIDE |
| ANI2-10 | −0.079 | -0.0786204 | COINCIDE |
| ANI2-11 | 0.9197 | 0.919694 | COINCIDE |
| ANI2-12 | 0.008 | 0.00846682 | COINCIDE |
| ANI2-13 | 0.9596 | 0.959561 | COINCIDE |
| ANI2-14 | 0.17 | 0.170465 | COINCIDE |
