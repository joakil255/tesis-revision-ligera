# Resultados de P7: validación del fluido equivalente homogeneizado con pocas celdas (2026-11-14)

Ejecución del plan `PLAN_P7.md`: el Diseño A reducido (canal 2D axisimétrico de N celdas JFM con las películas resueltas, frente a la TMM
de la capa homogeneizada) y el Diseño B (tubo 3D de `Tarea_5.py` con la columna homogeneizada anisótropa, frente a la isótropa). Los
umbrales son los de `PLAN_P7.md` §4, aprobados antes de ver resultados (D2), y **no se cambiaron**. Rama `ejecutar-p7`. Detalle paso a
paso, tiempos y decisiones: `HOJA_DE_RUTA_EJECUCION_P7.md`. Cada número de este documento sale de un archivo de `p7/corridas/` (columna
"Archivo").

## 1. Resumen
- **Código resuelto válido:** los tres controles (i), (ii) y (iii) pasan (§2). Además, el balance de energía del sistema discreto cierra a
  ≤ 1.5e-10 en todas las corridas del canal.
- **Homogeneización en la dirección de la onda (Diseño A): PASA** con los umbrales aprobados, con 5 celdas (A2) y con 10 (A1): el pico
  sale en la misma frecuencia (≤ 0.13 %) y la absorción difiere ≤ 0.006 fuera del pico y ≤ 0.004 en el pico (§3).
  **Advertencia:** el canal absorbe poco (A ≤ 0.06), así que los umbrales absolutos exigen poco; el error **relativo** es de 28–31 %
  (5 celdas) y 13 % (10 celdas), y el resuelto absorbe siempre más que el homogeneizado (efecto de la cara de entrada).
- **Orientación de la columna (Diseño B): NO PASA.** Con los canales en x (D3), la altura del pico cambia 0.042 (M6) y 0.047 (M9), por
  encima de 0.03, y en M9 la diferencia fuera de la banda del pico (0.022) supera 0.01. La frecuencia del pico casi no cambia (≤ 0.22 %).
  El supuesto isótropo de `Tarea_5.py` **no es inocuo** cerca del pico (§4).

## 2. Validez del código resuelto (se informa antes que cualquier comparación de homogeneización)

| Control | Qué es | Valor | Umbral | Veredicto | Archivo |
|---|---|---|---|---|---|
| (i) | A4 (A2 con malla de celda 0.5, 153 697 gdl) frente a A2 (59 253 gdl), en 50 f comunes | max\|ΔA\| = **5.49e-6** (1000 Hz) | ≤ 1e-3 | **PASA** | `corridas/A4/control_i_A4.json` |
| (ii) | Sin pérdidas: celda abierta (sin película, E3), viscosidad × 1e-3, N = 10, 10 f | max A = **4.44e-5** (1000 Hz); A > 0 en todas las f | < 1e-3 | **PASA** | `corridas/C2_sinperdidas/canal_C2_sinperdidas_N10.csv` |
| (iii) | Películas rígidas frente a la TMM de la celda rígida; error relativo max_f \|ΔA\|/A_TMM (decisión del usuario) | N = 10: **0.1257**; N = 20: **0.0562** | baja de N = 10 a 20 | **PASA** | `corridas/V0_N10/resumen_V0_N10.json`, `corridas/V0_N20/resumen_V0_N20.json` |

- En (iii) el error relativo baja un factor 2.24 al duplicar N (≈ 1/N). El error absoluto, que solo se informa, **sube**: 0.0122 (N = 10)
  y 0.0259 (N = 20), porque A crece con el espesor y el efecto de la cara de entrada tiene un tamaño fijo.
- Control interno adicional: potencia del pistón = disipación viscosa + pérdida de película (identidad exacta del sistema discreto,
  columna `err_energia [-]` de cada `canal_*.csv`): ≤ 1.5e-10 en todos los casos (≤ 1.2e-11 en todos menos el control (ii) a 100 Hz);
  residuo del sistema ≤ 1.4e-9 (el mayor, también en el control (ii) a 100 Hz).
- La malla de celda que usa el canal es idéntica byte a byte a la de la caché de `campana/M9` (`corridas/prueba_malla/`), y la TMM usa
  la misma tabla de celda copiada (riesgo 6 del plan).

## 3. Diseño A: canal resuelto frente a la TMM homogeneizada (criterio 2)

Modelo (`canal_resuelto.py`): 5 mm de aire con un pistón (v_z = 1) y pared lateral deslizante, N celdas JFM apiladas con Stokes oscilatorio
compresible adiabático y las N películas resueltas por superposición modal (8 modos por película), con la primera película en la cara de
entrada y el fondo rígido (E2). A = 1 − |R|² con Z = ⟨p⟩/⟨v_z⟩ en la entrada. Lado homogeneizado (`comparar_p7.py`):
`pe.crear_fluido('conectada', 'celda', …)` con la caché copiada y `pe.absorcion_capa` con espesor N·t0 (15 mm en los dos casos).
Banda del pico (decisión del usuario, porque el zoom del plan dejaba el máximo en el borde): [f_g − 35, f_g + 35] Hz, con f_g el máximo
local de A_res en la rejilla de 100 f, con zoom de 0.5 Hz en toda la banda.

| Caso | max\|ΔA\| fuera de la banda (≤ 0.01) | \|Δf_pico\|/f_pico (≤ 0.01) | \|ΔA_pico\| (≤ 0.03) | Archivo |
|---|---|---|---|---|
| A2: escala 0.1, elastomero_20um, T = 0.01 N/m, N = 5; banda 292–362.5 Hz | **5.52e-3** (1000 Hz) PASA | **1.28e-3** (328.28 / 328.70 Hz) PASA | **1.87e-3** (0.0079 / 0.0061) PASA | `corridas/A2/resumen_A2.json` |
| A1: escala 0.05, elastomero_10um, T = 0, N = 10; banda 510–580.5 Hz | **5.94e-3** (1000 Hz) PASA | **3.66e-4** (543.00 / 542.80 Hz) PASA | **3.66e-3** (0.0320 / 0.0284) PASA | `corridas/A1/resumen_A1.json` |

(Pico: resuelto / homogeneizado.) Informativo, no decide (decisión del usuario): max\|ΔA\|/A_hom = 0.282 fuera y 0.313 dentro de la banda
en A2, y 0.128 y 0.129 en A1; A_res > A_hom en todas las frecuencias; A máximo en la banda de 100–1000 Hz: 0.027 (A2) y 0.058 (A1).

**Criterio 3 (lectura de F5 2/3).** A2 (5 celdas; F5 2/3 = 0.307 en el tubo, AVISO) cumple el criterio 2, así que, según el plan, el
umbral 0.2 es **conservador en la dirección axial**. A1 (10 celdas; 0.153, OK) también lo cumple: no hay indicio de que el umbral sea
demasiado permisivo. Esta lectura vale con la advertencia del §1: con A ≤ 0.06, el criterio absoluto es poco exigente. En términos
relativos, la homogeneización mejora de 5 a 10 celdas (de 31 % a 13 %), como 1/N en el control (iii).

## 4. Diseño B: columna anisótropa (flujo solo en x) frente a la isótropa, en el tubo 3D (criterio 4)

`tubo_anisotropo.py` importa `Tarea_5` sin editarlo y reemplaza solo la matriz de la columna por (ρ0/ρ_g) ∂x p ∂x q (densidad infinita en
y y z). **Comprobación:** con la forma isótropa reproduce `campana/M6` y `campana/M9`, con max|Δ| en R_Re, R_Im y A **≤ 3e-11**
(< 1e-10, PASA; `corridas/B_M6_iso/comprobacion_iso_vs_campana.json` y `B_M9_iso/…`). Rejilla: 100 f + zoom de 0.5 Hz en la banda de la
regla (decisión del usuario).

| Caso | max\|ΔA\| fuera de la banda (≤ 0.01) | \|Δf_pico\|/f_pico (≤ 0.01) | \|ΔA_pico\| (≤ 0.03) | max\|ΔA\| en la banda (informativo) | Archivo |
|---|---|---|---|---|---|
| M6 (escala 0.1, elastomero_20um, T = 0.01); banda 319.5–390 Hz | 1.70e-3 PASA | 2.24e-3 PASA (358.29 → 359.09 Hz) | **0.0422 NO PASA** (0.893 → 0.935) | 0.098 (360.5 Hz) | `corridas/B_M6_x_zoom/comparacion_x_vs_iso_con_zoom.json` |
| M9 (escala 0.05, elastomero_10um, T = 0); banda 610–680.5 Hz | **0.0216 NO PASA** (609.1 Hz, junto al borde) | 9.50e-4 PASA (650.18 → 650.80 Hz) | **0.0470 NO PASA** (0.947 → 0.900) | 0.129 (667 Hz) | `corridas/B_M9_x_zoom/comparacion_x_vs_iso_con_zoom.json` |

(Pico: isótropa → flujo en x.) **Lectura (plan §4.4):** los resultados de 4 columnas de `Tarea_5.py`, que son isótropos, no representan
bien el material con los canales en x cerca del pico. La frecuencia del pico se conserva y lo que cambia es su altura y la forma de la
banda (en M6 sube y en M9 baja). Rehacerlos con la forma anisótropa exige editar `Tarea_5.py` o usar `tubo_anisotropo.py`: es una
decisión aparte y aquí no se tomó. Con solo 100 f el pico isótropo de M6 parecía 0.687; el zoom muestra que vale 0.893 (es más agudo que
la rejilla). Esa es otra advertencia para los picos citados en `RESULTADOS.md` §5 con 100 f.

## 5. Qué detecta y qué no
**Detecta (Diseño A):** el efecto de tener pocas celdas en la dirección de propagación, la capa límite y la contracción en la cara de
entrada (es la causa probable de que A_res > A_hom), la interacción de películas sucesivas a través del fluido y la compresibilidad dentro
de la celda. **Detecta (Diseño B):** cuánto pesa el supuesto de densidad isótropa en la geometría de 4 columnas, dentro de la
homogeneización.

**No detecta:** el tamaño lateral finito de la columna ni la entrada del sonido por los costados resueltos (B lo cubre solo con
homogeneización); los efectos térmicos (adiabático en los dos lados); la aproximación de celda cilíndrica (común a los dos lados); los
modos no axisimétricos de la película; las morfologías dead_end, mixta y cerrada (A solo cubre la conectada); la sensibilidad al corte
de la celda en la cara (caso A5 de la versión completa, no corrido); y un régimen de absorción alta en el Diseño A: el canal de 15 mm
absorbe ≤ 0.06, mientras que las columnas del tubo llegan a ≈ 0.9 en el pico.

## 6. Decisiones tomadas durante la ejecución (todas del usuario, antes de ver los resultados que afectan)
E1 rama `ejecutar-p7`; E2 primera película en la cara de entrada; E3 control (ii) con la celda abierta; E4 celda rígida con
`crear_fluido(cierre='rigido')`; error relativo en el control (iii); banda del pico por la regla [f_g ± 35 Hz] (el zoom del plan,
330–400 Hz y 560–700 Hz, venía del tubo y no del canal); umbrales absolutos evaluados tal cual, más el relativo como dato con advertencia;
control (i) con A2 recalculado en las 50 f de A4 (carpeta aparte); zoom de 0.5 Hz en el Diseño B.

## 7. Propuesta de texto para `RESULTADOS.md` §7 (no aplicada: editar `RESULTADOS.md` es una decisión del usuario)
Reemplazar la fila P7 de la tabla por:

> | ~~P7~~ **hecho** | Validación de la homogeneización con pocas celdas | Canal 2D resuelto de N celdas (`p7/canal_resuelto.py`) frente a la TMM: con 5 y 10 celdas, \|ΔA\| ≤ 0.006 fuera del pico, \|Δf_pico\| ≤ 0.13 % y \|ΔA_pico\| ≤ 0.004 (PASA; el canal absorbe ≤ 0.06 y el error relativo es de 13–31 %); F5 2/3 = 0.2 resulta conservador en la dirección axial. La columna con canales en x frente a la isótropa (`p7/tubo_anisotropo.py`): \|ΔA_pico\| = 0.042 (M6) y 0.047 (M9), NO PASA el 0.03: el supuesto isótropo no es inocuo cerca del pico | ≈ 37 min de cálculo; detalle en `p7/RESULTADOS_P7.md` |

y agregar una fila nueva:

> | P14 | Decidir si las corridas de 4 columnas se rehacen con la columna anisótropa (canales en x) | el supuesto isótropo cambia la altura del pico en ≈ 0.04–0.05 (P7, Diseño B) | ≈ 1 min por caso con `p7/tubo_anisotropo.py` (o editar `Tarea_5.py`) |

## 8. Archivos
`canal_resuelto.py` (canal resuelto), `comparar_p7.py` (TMM, controles y comparación de tubos), `tubo_anisotropo.py` (Diseño B),
`corridas/` (una carpeta por caso con su log, su CSV, su JSON y su caché copiada; lanzadores `lanzar*.sh`), `HOJA_DE_RUTA_EJECUCION_P7.md`
(registro paso a paso) y `TRASPASO_P7.md` (respaldo para retomar).
