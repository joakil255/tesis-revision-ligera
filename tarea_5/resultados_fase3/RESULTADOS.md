# Resultados de la campaña de `Tarea_5.py` (fase 3, 2026-11-13)

Rama `campana-resultados`. Máquina: 4 CPU, 15 GB. Entorno de las referencias (hash `9e7c0b9d…`, `verificar_entorno.py`: ENTORNO OK).
La campaña no modificó `tarea_5/*.py` ni `tarea_5/resultados_fase2/`; el cierre (PR #30) corrigió después solo `biot_coeficientes.impedancia_capa_rigida` (P12, §7) y no tocó `resultados_fase2/`. Estado: **revisado en la consulta 5.3**. Ya incluye los pendientes que
pediste correr (P1, P2 y P3; después P2b, P10 y P11) y tu criterio de citar los máximos sin pérdida en la película solo como cotas inferiores.

> **Forma de referencia (nota del empaquetado, 2026-11-23).** Por decisión del usuario (2026-11-22), la forma de referencia de la
> tesis es la **anisótropa con canales en x** (densidad diag(ρ_g, ∞, ∞) en la columna; orientación D3 **[SUPUESTO]**), y la isótropa
> es la comparación. Las alturas de pico de §5 de este documento salen de la campaña, que es **isótropa** (`Tarea_5.py` por
> defecto): en la tesis son la **comparación**, no la cifra de referencia. Las cifras de la forma x, cada una con su par isótropo,
> su estado (resuelto o cota) y sus supuestos, están en `TABLA_FORMA_X.md` (generada por `tabla_forma_x.py` desde P14, P15 y P7).
> Lo que la elección de forma cambia y lo que no está en `INDICE_TESIS.md` §5.4 ítem 4: las alturas de los máximos de banda a
> escala 1 cambian entre 0.04 y 0.17 con la orientación, y las frecuencias son robustas salvo las excepciones que ahí se listan.

## 1. Resumen

La campaña corrió 25 casos nuevos del tubo con columnas permeo-elásticas: las morfologías cerrada, dead_end y mixta, la celda WM con
su película de paper, y la celda JFM reducida a escala 0.1 y 0.05. Todos terminaron con código 0 y pasaron los controles numéricos
(F1, F4 y E). Lo que se encontró:

1. **A escala 1 ninguna morfología absorbe en promedio**: la absorción media de 100 a 1000 Hz queda entre 0.009 y 0.019 en los cinco
   casos (conectada, cerrada, dead_end, mixta y WM). La absorción se concentra en picos angostos: de 0.5 Hz o menos de ancho a media altura, salvo la segunda banda de WM (≈ 8 Hz).
2. **Cada morfología pone su pico en otro lugar**: conectada y mixta cerca de 262 Hz; la cerrada, en un grupo de picos angostos entre
   245 y 281 Hz; dead_end y el poro ciego de la mixta en 889–896 Hz; la celda WM en 823–831 Hz.
3. **Sin pérdida en la película (eta_p = 0), los máximos solo son cotas inferiores.** Al afinar el paso de 9.09 Hz a 0.05 Hz, el
   máximo cambia mucho: en la cerrada pasa por 0.27, 0.21, 0.94 y 0.953; en el dead_end, por 0.35, 0.28, 0.48 y ≥ 0.93. Las
   frecuencias de los picos sí son estables. Con la campaña original solo dos picos quedaron resueltos (dos pasos sucesivos a menos de 1.5 %): WM (≥ 0.88 a
   830 Hz) y el mayor de la cerrada (≥ 0.95 a 261 Hz). Los del dead_end y la mixta en 890 Hz no se resolvían con 0.05 Hz; el cierre (P2c) los resolvió con paso de 0.002 Hz: 0.9543 y 0.8821 (§4, §5.1).
4. **Al reducir la escala de la celda, la absorción media sube**: 0.016 a escala 1, 0.13–0.14 a escala 0.1 y 0.24 a escala 0.05.
   Esto pasa con o sin resonancia de la película. Con las películas de elastómero supuestas aparece además un pico ancho y bien
   resuelto: ≥ 0.89 a 358 Hz (escala 0.1) y 0.92 a 645 Hz (escala 0.05, 73 Hz de ancho a media altura). **[SUPUESTO]**
5. **Solo la escala 0.05 cumple los dos criterios de separación de escalas del propio código** (avisos F5 1/3 y 2/3); escala 1 y 0.1
   no cumplen el 2/3. Todos los resultados son salidas del modelo de fluido equivalente, no predicciones validadas de una muestra
   construible.

## 2. Cómo leer este documento

**Etiquetas de cada dato**
- **[VERIFICADO]**: número leído de una corrida con código 0 que pasa las validaciones numéricas citadas. Significa "esto es lo que da
  el modelo, sin error numérico detectable"; no significa "validado contra un experimento".
- **[PAPER]**: además coincide con un valor publicado, comprobado por la suite de validación (`permeo_validar.py`, caso C11 de la
  regresión, `regresion/referencias_tarea5/C11/salida/permeo_validacion.csv`).
- **[SUPUESTO]**: depende de un dato no medido (películas `elastomero_*`, eta_p) o de una hipótesis del modelo sin validar.
- **Cota inferior**: máximo de A con eta_p = 0. El pico real del modelo es igual o mayor, porque es más angosto que el paso usado o
  porque no se comprobó que el paso lo resuelva.

**Qué prueba cada validación de `Tarea_5.py`**
| Validación | Qué comprueba | Qué no comprueba |
|---|---|---|
| F1 | con un fluido sin pérdidas y con columnas de aire, el tubo da A ≈ 0 (≲ 1e-10): el resolvedor no inventa absorción | la física de la celda |
| F3 | informa cuánto cambia A entre la película elástica, la película rígida y la celda sin película (no es pasa/falla) | que ese cambio sea correcto |
| F4 y E | pasividad: 0 ≤ A ≤ 1 y Re(jωρ) > 0 en toda la banda | exactitud |
| F5 | tres avisos de validez del fluido equivalente (umbrales marcados [SUPUESTO] en el código) | — |
| F2 | FEM frente a matriz de transferencia en capa 1D. No se corrió en la campaña original. El cierre (P6) la corrió por morfología con la TMM corregida (P12): conectada 6.95e-5, cerrada 2.047e-4, dead_end 5.887e-5, mixta 4.315e-5; todas < 1e-3 (§4) | — |

## 3. Qué se corrió

Lanzador: `campana.py` (reanudable). Cada caso: `campana/<caso>/corrida/` (CSV, parámetros y figuras de `Tarea_5.py`),
`campana/<caso>/cache/` (tabla de celda calculada desde cero), `campana/<caso>/corrida.log` (con las variables exactas en la cabecera) y
`campana/<caso>/figura_R_A_<caso>.png` (|R| y A). Variables comunes: `NO_SHOW=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1` y
`PERMEO_CACHE` propio y vacío. Lo no indicado queda por defecto: celda JFM, `jfm_pei`, conectada, escala 1, eta_p = 0, motor `celda`,
térmico adiabático, 8 modos. Tabla completa en `resumen_casos.csv`.

**Casos con la rejilla por defecto (100 f, 100–1000 Hz, paso 9.09 Hz) y con validaciones** — salidas [VERIFICADO] del modelo
| Caso | Variables propias | Máximo de A (f) | f con A ≥ A_max/2 | A medio | \|R\| mín | F3: elástica−rígida (f) / elástica−sin película | Tiempo [s] | Memoria [MB] |
|---|---|---|---|---|---|---|---|---|
| E1 (fase 2, referencia) | ninguna | ≥ 0.477 (263.6 Hz), cota | 1 | 0.0160 | 0.724 | 0.472 (264 Hz) / 0.475 | — | — |
| M1 cerrada | `PERMEO_MORF=cerrada` | ≥ 0.270 (245.5 Hz), cota | 3 | 0.0093 | 0.855 | omitida por el código en cerrada | 132 | 859 |
| M2 dead_end | `PERMEO_MORF=dead_end` | ≥ 0.355 (890.9 Hz), cota | 1 | 0.0154 | 0.803 | 0.340 (891 Hz) / 0.345 | 632 | 1485 |
| M3 mixta | `PERMEO_MORF=mixta` | ≥ 0.476 (263.6 Hz), cota | 1 | 0.0168 | 0.724 | 0.472 (264 Hz) / 0.475 | 675 | 1533 |
| M4 WM | `MATERIAL=permeo_wm PELICULA=wm_polimida` | ≥ 0.770 (827.3 Hz), cota | 1 | 0.0190 | 0.479 | 0.756 (827 Hz) / 0.762 | 600 | 1403 |
| M5 escala 0.1 | `PERMEO_ESCALA=0.1` | 0.200 (636.4 Hz), ancho | 73 (345.5–1000) | 0.1357 | 0.894 | 0.000 (1000 Hz) / 0.105 | 74 | 495 |
| M6 escala 0.1, elastómero [SUPUESTO] | `PERMEO_ESCALA=0.1 PELICULA=elastomero_20um PERMEO_T=0.01` | ≥ 0.683 (354.5 Hz), cota | 2 | 0.1331 | 0.563 | 0.577 (355 Hz) / 0.640 | 70 | 500 |
| M8 = M6, malla de celda fina [SUPUESTO] | M6 + `PERMEO_MALLA_CELDA=0.5` | ≥ 0.683 (354.5 Hz), cota | 2 | 0.1331 | 0.563 | 0.577 (355 Hz) / 0.640 | 150 | 692 |
| M7 = M6 con pérdida [SUPUESTO] | M6 + `PERMEO_ETA_P=0.1` | 0.388 (354.5 Hz) | 6 (336.4–381.8) | 0.1430 | 0.782 | 0.282 (355 Hz) / 0.345 | 67 | 501 |
| M9 escala 0.05, elastómero [SUPUESTO] (P3) | `PERMEO_ESCALA=0.05 PELICULA=elastomero_10um` | 0.918 (645.5 Hz), ancho | 9 (590.9–663.6) | 0.2360 | 0.286 | 0.595 (645 Hz) / 0.737 | 45 | 448 |
| M10 = M9, malla de celda fina [SUPUESTO] (P11) | M9 + `PERMEO_MALLA_CELDA=0.5` | 0.918 (645.5 Hz), ancho | 9 | 0.2360 | 0.286 | 0.595 (645 Hz) / 0.737 | 96 | 569 |

M5 y M9 tienen un pico ancho, con 73 y 9 frecuencias por encima de la mitad del máximo: la rejilla lo resuelve y no se cita como cota.
E1 es la corrida por defecto de `resultados_fase2/`; su F3 se lee en `regresion/referencias_tarea5/C1/corrida.log`.

**Zooms (`NOVAL=1`: sin F1 ni F3; con F4, E y F5)**
| Caso | Variables propias | Banda / paso | Máximo de A (f) | f con A ≥ A_max/2 | Tiempo [s] |
|---|---|---|---|---|---|
| E1z (fase 2) | `FREQ_RANGO=200,320,61` | 200–320 Hz / 2 Hz | ≥ 0.886 (262.0 Hz), cota | — | — |
| Z1 cerrada | `PERMEO_MORF=cerrada FREQ_RANGO=200,320,61 NOVAL=1` | 200–320 / 2 | ≥ 0.214 (262.0 Hz), cota | 8 | 88 |
| Z2 dead_end | `PERMEO_MORF=dead_end FREQ_RANGO=200,320,61 NOVAL=1` | 200–320 / 2 | 0.006 (máximo en el borde): sin pico | — | 147 |
| Z3 mixta | `PERMEO_MORF=mixta FREQ_RANGO=200,320,61 NOVAL=1` | 200–320 / 2 | ≥ 0.886 (262.0 Hz), cota | 1 | 181 |
| ZM2 dead_end | `PERMEO_MORF=dead_end FREQ_RANGO=860,920,31 NOVAL=1` | 860–920 / 2 | ≥ 0.278 (892.0 Hz), cota | 2 | 82 |
| ZM4 WM | `MATERIAL=permeo_wm PELICULA=wm_polimida FREQ_RANGO=800,860,31 NOVAL=1` | 800–860 / 2 | ≥ 0.868 (830.0 Hz), cota | 4 | 89 |
| ZW1 WM, primera banda (P1) | `MATERIAL=permeo_wm PELICULA=wm_polimida FREQ_RANGO=180,215,36 NOVAL=1` | 180–215 / 1 | ≥ 0.470 (197.0 Hz), cota | 2 | 95 |
| Z6 elastómero [SUPUESTO] | M6 + `FREQ_RANGO=300,420,61 NOVAL=1` | 300–420 / 2 | ≥ 0.891 (358.0 Hz), cota | 6 | 20 |
| Z7 elastómero, eta_p = 0.1 [SUPUESTO] | M7 + `FREQ_RANGO=300,420,61 NOVAL=1` | 300–420 / 2 | 0.398 (358.0 Hz) | 28 (330–384) | 22 |
| ZF1 cerrada (P2) | `PERMEO_MORF=cerrada FREQ_RANGO=244,284,161 NOVAL=1` | 244–284 / 0.25 | ≥ 0.943 (261.0 Hz), cota | 7 en varios picos | 203 |
| ZF2 dead_end (P2) | `PERMEO_MORF=dead_end FREQ_RANGO=888,896,33 NOVAL=1` | 888–896 / 0.25 | ≥ 0.476 (890.5 Hz), cota | 7 en varios picos | 83 |
| ZF3 mixta (P2) | `PERMEO_MORF=mixta FREQ_RANGO=888,896,33 NOVAL=1` | 888–896 / 0.25 | ≥ 0.583 (890.75 Hz), cota | 4 en varios picos | 99 |
| ZF4 WM (P2) | `MATERIAL=permeo_wm PELICULA=wm_polimida FREQ_RANGO=822,834,49 NOVAL=1` | 822–834 / 0.25 | ≥ 0.881 (830.25 Hz), cota; resuelto | 34 (823.0–831.25) | 123 |
| ZG1 cerrada (P2b) | `PERMEO_MORF=cerrada FREQ_RANGO=260.5,261.5,21 NOVAL=1` | 260.5–261.5 / 0.05 | ≥ 0.953 (260.95 Hz), cota; resuelto | 14 (260.50–261.15) | 31 |
| ZG2 dead_end (P2b) | `PERMEO_MORF=dead_end FREQ_RANGO=890,891,21 NOVAL=1` | 890–891 / 0.05 | ≥ 0.933 (890.55 Hz), cota | 4 en varios picos | 52 |
| ZG3 mixta (P2b) | `PERMEO_MORF=mixta FREQ_RANGO=890.25,891.25,21 NOVAL=1` | 890.25–891.25 / 0.05 | ≥ 0.769 (890.70 Hz), cota | 2 | 64 |

Además, la Etapa 1 dejó 6 corridas de calibración de 19 frecuencias (`calibracion/`, solo para medir tiempos; no son resultados).

## 4. Validaciones: qué pasó y qué no

| Validación | Resultado | Evidencia |
|---|---|---|
| Código de salida | 0 en los 25 casos | `corrida.log` de cada caso; `campana/lanzador_*.log` |
| F1 | **pasa** en M1–M10: máx \|A\| de los controles = 8.9e-12 | columna `F1 max\|A\| controles` de `resumen_casos.csv` |
| F4 y E | **PASS** en los 25 casos | columnas `F4 pasividad` y `E Re(j w rho)>0` |
| F3 | calculada en M2–M10; omitida por el código en M1 (cerrada); no corrida en los zooms | tabla de la sección 3 |
| Malla de la celda a escala 0.1 y 0.05 | **convergida**: M6 frente a M8, máx \|ΔA\| = 7.0e-5; M9 frente a M10, 1.2e-4 | `analisis_etapa5.txt`, `ESCALA.md` |
| Resolución en frecuencia, eta_p = 0 | **resueltos**: WM (0.868 y 0.881 con 2 y 0.25 Hz), el pico mayor de la cerrada (0.943 y 0.953 con 0.25 y 0.05 Hz), y los picos de dead_end y mixta en 890 Hz, que **solo quedan resueltos a 0.002 Hz** (0.9543 y 0.8821; dif. 0.07 % y 0.29 % frente a 0.01 Hz; con 0.05 y 0.25 Hz no lo estaban) | sección 5.1; `cierre/RESULTADOS_CIERRE.md` §3 |
| F5 1/3, celda frente a longitud de onda (≤ 0.1) | **AVISO** a escala 1 (0.134); OK a 0.1 (0.0134) y a 0.05 (0.0067) | `resumen_casos.csv` |
| F5 2/3, celda frente a columna (≤ 0.2) | **AVISO** a escala 1 (3.07) y a 0.1 (0.307); **OK solo a 0.05 (0.153)** | ídem |
| F5 3/3, película cuasi-rígida (≤ 1) | AVISO en todos menos M5 (0.036) | ídem |
| F2 | **pasa 1e-3 en las cuatro morfologías con la TMM corregida**: conectada 6.95e-5, cerrada 2.047e-4, dead_end 5.887e-5, mixta 4.315e-5. Con la TMM original, dead_end (4.683e-2) y mixta (3.800e-2) la superaban: la causa estaba en la TMM de validación, no en el FEM (con Re(K_eq) < 0, a 900 y 950 Hz, `impedancia_capa_rigida` tomaba k y Zc con raíces principales por separado, el producto Zc·k/w salía −ρ y A_TMM < 0). Corregida con Zc := ρ w/k (commit a9bbb73, en `tarea_5/` y su copia en `tarea_4/`); C1–C10 de la regresión pasan y el F2 de C2 no cambia | `cierre/RESULTADOS_CIERRE.md` §4, `cierre/VERIFICACION_PARCHE_TMM.md` |

Notas:
- El aviso F5 3/3 es esperable y no es un defecto: indica que la resonancia de la película cae dentro de la banda, que es lo que se busca.
- F5 depende de la frecuencia máxima de cada corrida. Por eso los zooms de 200–320 Hz muestran "1/3 OK": es efecto de su banda.
  Los avisos que valen son los de los casos de 100–1000 Hz.
- Los umbrales de F5 1/3 y 2/3 están marcados en el código como criterio del usuario **[SUPUESTO]** (`permeo_analitico.validez_F5`).

## 5. Resultados

### 5.1 Resolución de los picos sin pérdida en la película (afecta a todo lo que sigue)

Figuras: `comparacion_zoom.png` y `comparacion_zoom_fino.png`. Datos: `analisis_etapa5.txt`, al final.

**Hechos** [VERIFICADO como salida]
| Pico (eta_p = 0) | paso 9.09 Hz | paso 2 Hz | paso 0.25 Hz | paso 0.05 Hz | ¿Resuelto? |
|---|---|---|---|---|---|
| conectada JFM, 262 Hz (fase 2) | 0.477 | 0.886 | 0.972 (`permeo_perdida_zoom_fino.csv`) | — | no comprobado (no hay paso más fino) |
| cerrada, pico mayor (244–284 Hz) | 0.270 (245.5 Hz) | 0.214 (262.0) | 0.943 (261.0) | 0.953 (260.95) | **sí**: 14 de 21 puntos sobre A_max/2 a 0.05 Hz; 0.25 y 0.05 Hz difieren un 1.1 %. Hay al menos otros 2 picos ≥ 0.86 (245.25 y 251.0 Hz) sin resolver |
| dead_end, 888–896 Hz | 0.355 (890.9) | 0.278 (892.0) | 0.476 (890.5) | 0.933 (890.55); 0.9537 (890.56) a 0.01 Hz; **0.9543 (890.558) a 0.002 Hz** | **sí, a 0.002 Hz**: dif. 0.07 % frente a 0.01 Hz; con 0.05 Hz la dif. era 2.23 %. Pico de ≈ 0.1 Hz de ancho, máximo único |
| mixta, 888–896 Hz | 0.083 (890.9) | — | 0.583 (890.75) | 0.769 (890.70); 0.8796 (890.72) a 0.01 Hz; **0.8821 (890.718) a 0.002 Hz** | **sí, a 0.002 Hz**: dif. 0.29 % frente a 0.01 Hz; con 0.05 Hz la dif. era 14.32 %. Pico de ≈ 0.1 Hz de ancho, máximo único |
| WM, 822–834 Hz | 0.770 (827.3) | 0.868 (830.0) | 0.881 (830.25) | — | **sí**: 34 de 49 puntos sobre A_max/2; 2 Hz y 0.25 Hz difieren un 1.5 % |

- Con eta_p = 0.1 el pico del elastómero sí queda resuelto: con 9.09 Hz y con 2 Hz da 0.388 y 0.398, con 28 frecuencias sobre
  A_max/2. [SUPUESTO: película y eta_p]
- Con eta_p = 0.01 [SUPUESTO: película y eta_p] el pico de dead_end y mixta se ensancha de ≈ 0.1 Hz a ≈ 16–17 Hz y se desplaza a ≈ 888 Hz; queda resuelto con 1 y 0.05 Hz (0.9224 y 0.9268; dif. 0.01 %). Con esa pérdida las dos morfologías casi coinciden (diferencia ≤ 0.005 en 870–900 Hz).

**Consecuencia para la lectura.** Con eta_p = 0, un máximo medido con un paso mayor que el ancho del pico es una **cota inferior** del pico del modelo. Quedan resueltos (dos pasos sucesivos con diferencia < 1.5 %) el pico de WM, el pico mayor de la cerrada y, a 0.002 Hz, los de dead_end y mixta; **no** lo están el pico de la conectada JFM (sin paso más fino que 0.25 Hz) ni los otros picos de la cerrada. No se comparan valores de máximo entre morfologías si alguno no está resuelto: en la cerrada el orden incluso se invierte según el paso (0.27, 0.21, 0.94, 0.953), y los máximos de dead_end y mixta cambiaron 0.355 → 0.9543 y 0.083 → 0.8821 al afinar de 9.09 a 0.002 Hz. Lo que sí es estable entre pasos es la **frecuencia** de los picos y la absorción lejos de ellos. Los promedios de banda (A medio) dependen de dónde cayó la rejilla; por eso se da también la media sin los puntos a menos de 15 Hz del máximo.

### 5.2 Pregunta (a): morfologías con `jfm_pei`, celda JFM, escala 1

Figuras: `comparacion_morfologias.png` (lineal), `comparacion_morfologias_log.png` (logarítmica), paneles de `comparacion_zoom.png` y
`comparacion_zoom_fino.png`.

**Hechos**
1. **Conectada (referencia).** La parte real de la densidad equivalente es negativa entre 240–242 Hz y 278–280 Hz, y el pico de
   absorción (≥ 0.97 a 262.5 Hz) cae dentro de esa banda. [VERIFICADO; E1z y fase 2] La suite da f_a = 240.0 Hz y f_g = 278.3 Hz para
   la celda, frente a 241 y 277 Hz del paper (±3 %, puerta D7). **[PAPER]**
2. **Mixta.** Coincide con la conectada en 200–320 Hz: máx |ΔA| = 2.5e-4 (Z3 frente a E1z). Además tiene un grupo de picos angostos
   en 890–896 Hz, con máximo ≥ 0.77 con paso de 0.05 Hz (cota); resuelto a 0.002 Hz: 0.8821 a 890.718 Hz (§5.1); la conectada no lo tiene (0.014 a 890.9 Hz). La parte real de la compresibilidad equivalente
   cambia de signo entre 892.0 y 892.25 Hz. [VERIFICADO; ZF3] Es lo que impone el modelo: la mixta usa la densidad de la conectada y
   la compresibilidad del poro ciego.
3. **Dead_end.** No hay pico en 200–320 Hz: A ≤ 0.006 en todo Z2. La densidad equivalente no cambia de signo en la banda. El pico está
   en 889–896 Hz: un grupo de picos de 0.5 Hz o menos, con máximo ≥ 0.93 con paso de 0.05 Hz (cota); resuelto a 0.002 Hz: 0.9543 a 890.558 Hz (§5.1). Ahí la parte real de la compresibilidad cambia de signo
   (892.0–892.25 Hz) y vuelve a ser positiva entre 945 y 955 Hz (M2). F3: la película elástica cambia A en 0.340 respecto de la
   rígida, a 891 Hz. [VERIFICADO]
4. **Cerrada.** La densidad equivalente tiene parte real negativa desde 100 Hz hasta 286–288 Hz. La absorción es casi nula fuera de
   245–282 Hz (mediana de A = 0.0005; A = 2.6e-7 a 100 Hz). Dentro de ese intervalo hay muchos picos de 0.5 Hz o menos: tres de ellos
   ≥ 0.86 (245.25, 251.0 y 261.0 Hz) y otros entre 0.1 y 0.4. El mayor queda resuelto con 0.05 Hz: 0.953 a 260.95 Hz.
   [VERIFICADO; M1, Z1, ZF1, ZG1] F3 no existe para esta morfología: no hay
   comparación con la película rígida.
5. **Promedio de banda.** A medio de 100 a 1000 Hz: cerrada 0.0093, dead_end 0.0154, conectada 0.0160, mixta 0.0168. Sin los puntos a
   menos de 15 Hz del máximo: 0.0044, 0.0118, 0.0102 y 0.0110. [VERIFICADO; dependen de la rejilla, ver 5.1]
6. La suite comprueba la pasividad de las tablas de celda cerrada, dead_end y mixta (puerta E) y los límites analíticos de la fórmula
   del poro ciego (puerta B3). **No hay** comparación de estas tres morfologías con un valor publicado de absorción ni de frecuencia.

**Hipótesis (no verificadas en esta campaña)**
- El pico del dead_end está a 890 Hz y no cerca de 262 Hz porque el aire encerrado en el poro ciego añade rigidez a la película.
  Depende de la profundidad del poro ciego (20 mm), que el código marca como **[SUPUESTO]** ("poro ciego adicional de igual radio").
- En la cerrada, la densidad negativa a baja frecuencia refleja que la película cierra el paso y el aire solo puede moverse deformándola.
- Los grupos de picos de 0.5 Hz o menos (cerrada, dead_end, mixta) serían resonancias de la columna con un medio casi sin pérdidas en
  esa banda. No se verificó (por ejemplo, con un eta_p pequeño o un paso más fino).

### 5.3 Celda WM con `wm_polimida` (película de paper), escala 1

**Hechos**
1. La densidad equivalente tiene **dos** bandas de parte real negativa: 189.5–203.5 Hz (ZW1, paso 1 Hz) y 816–833 Hz (ZM4 y ZF4).
   [VERIFICADO]
2. La primera banda coincide con la validación de la celda: f_a = 189.1 Hz y f_g = 203.8 Hz, frente a 190 y 205 Hz del paper (±5 %,
   puerta D8). **[PAPER]** Su pico de absorción es ≥ 0.470 a 197 Hz (cota: 2 frecuencias sobre la mitad del máximo con paso de 1 Hz). Con paso de 0.25 Hz la cota sube a ≥ 0.6872 a 196.75 Hz y sigue sin resolver (`ampliacion/RESULTADOS_AMPLIACION.md` l. 89, `anisotropo/RESULTADOS_ANISO.md` §4.1).
3. El pico dominante está en la **segunda** banda y es el único con eta_p = 0 que quedó resuelto: 0.881 a 830.25 Hz, de 823.0 a
   831.25 Hz sobre la mitad del máximo, con 2 Hz y 0.25 Hz a 1.5 % entre sí. F3: 0.756 a 827 Hz. [VERIFICADO como salida; se cita como
   cota según el criterio adoptado] La suite no compara esta segunda banda con ningún valor publicado.

**Hipótesis**
- La segunda banda corresponde al segundo modo axisimétrico de la película. Para un disco empotrado, f2/f1 = 3.89; con f1 = 223.7 Hz
  en vacío da 871 Hz, y la carga del fluido lo bajaría hacia 830 Hz. No se verificó.
- La segunda banda sería mucho más ancha que la primera (≈ 8 Hz frente a ≈ 1 Hz a media altura) porque ese modo arrastra más fluido
  por la celda y disipa más. No se verificó.

### 5.4 Pregunta (b): escala de la celda (detalle de escala 0.1 en `ESCALA.md`)

Figura: `comparacion_escala.png`; panel central de `comparacion_zoom.png`.

**Hechos**
1. **Geometría.** `PERMEO_ESCALA` reduce la celda (46 mm × escala) y el radio de la película, pero no su espesor. Por eso la primera
   resonancia en vacío de `jfm_pei` pasa de 313.1 Hz a 31 307 Hz a escala 0.1. [VERIFICADO; líneas F5 de M5]
2. **`jfm_pei` a escala 0.1 (M5).** La película se comporta como rígida: F3 elástica−rígida = 0.000. No hay resonancia ni cambio de
   signo de la densidad. La absorción es ancha: máximo 0.200 a 636 Hz, A ≥ 0.1 de 345 a 1000 Hz, media 0.136 (8.5 veces la de escala 1,
   0.016). Sin película daría hasta 0.105 de diferencia (F3 elástica−sin película). [VERIFICADO]
3. **Elastómero de 20 µm a escala 0.1 (M6, Z6). [SUPUESTO]** Densidad con parte real negativa entre 326–328 Hz y 370–372 Hz. Coincide
   con el diseño de fase 2 (f_a = 327.9 Hz, f_g = 371.3 Hz, `permeo_diseno_verificado.csv`); es el mismo código de celda, así que es una
   comprobación de coherencia, no una validación independiente. Pico ≥ 0.891 a 358 Hz (cota). Fuera de la resonancia, M6 se parece a
   M5: A = 0.142 frente a 0.178 a 500 Hz, y 0.141 frente a 0.150 a 1000 Hz.
4. **Malla.** La malla por defecto de la celda basta a escala 0.1: M6 frente a M8 (2.6 veces más grados de libertad) cambia A en
   7.0e-5 como máximo. A escala 0.05, M9 frente a M10 (16 636 frente a 5 235 grados de libertad) cambia A en 1.2e-4 como máximo y
   da el mismo pico (0.918 a 645.5 Hz). [VERIFICADO]
5. **Elastómero de 10 µm a escala 0.05 (M9, P3). [SUPUESTO]** Es el único caso que cumple F5 1/3 y 2/3 (ell = 2.3 mm: 0.0067 y
   0.153). Densidad con parte real negativa de 473–482 Hz a 664–673 Hz. Pico ancho y resuelto: **0.918 a 645.5 Hz**, A ≥ 0.46 de 591
   a 664 Hz. A medio de 100 a 1000 Hz = 0.236; A = 0.30 a 500 Hz y 0.26 a 1000 Hz. F3: elástica−rígida 0.595 (645 Hz), elástica−sin
   película 0.737. F1 = 8.9e-12, F4 y E PASS.
6. **Diferencia con el diseño en M9 (P10, resuelta): no hay error de cálculo; son dos definiciones distintas.** El diseño de fase 2 da
   f_a = 520.0 Hz y f_g = 672.1 Hz (fila 5 de `permeo_diseno_verificado.csv`). El f_a del diseño es el **mínimo local de |K|**
   (`permeo_celda.detectar_fa_fg`, l. 324–337); en este documento se usó el **cambio de signo de Re(ρ)**. En la propia tabla de celda
   de M9, el mínimo de |K| cae en 518.2 Hz, igual que el diseño, y Re(ρ) cambia de signo en 473–482 Hz. A escala 0.1 las dos
   definiciones coinciden: mínimo de |K| en 327.3–328.0 Hz, cambio de signo en 326–328 Hz. f_g coincide en los dos casos.
   [VERIFICADO; `campana/P10_definicion_fa.txt`]

**Hipótesis**
- La absorción ancha a escala 0.1 y 0.05 viene de las pérdidas viscosas en poros 10 y 20 veces más chicos (la permeabilidad baja con el
  cuadrado de la escala), no de la película. La apoya F3 = 0.000 en M5, pero no se midió la permeabilidad a esas escalas.

### 5.5 Pérdida en la película (eta_p = 0.1 en el elastómero, escala 0.1) **[SUPUESTO]**

**Hechos** (salida del modelo con una película y un eta_p no medidos)
- El pico baja y se ensancha: de ≥ 0.891 (cota, 10 Hz de ancho a media altura; Z6) a 0.398 (54 Hz; Z7), ambos a 358 Hz.
- La media de 100 a 1000 Hz sube de 0.133 (M6) a 0.143 (M7), un 7 %.
- La banda de densidad negativa se angosta: de 326–372 Hz a 332–366 Hz.
- Es la misma tendencia que el barrido de fase 2 con `jfm_pei` a escala 1 (`permeo_perdida_zoom_fino.csv`: 0.972 con eta_p = 0,
  0.226 con eta_p = 0.1).

## 6. Tiempos reales frente a los estimados

| Bloque | Estimado | Real | Error | Comentario |
|---|---|---|---|---|
| Etapa 1: 6 corridas de 19 f | 4–6 min | 3.6 min (215 s) | −28 % del punto medio | a escala 0.1 la celda tiene 12 veces menos grados de libertad |
| Etapa 3: M5, M6, M8, M7 | 8.5–15 min | 6.0 min (361 s) | −50 % | con validaciones, el tubo cuesta ≈ 65 s, no ≈ 4.5 min; se corrigió la Etapa 4 |
| Etapa 4: M1, M2, M3, M4 | 3 + 11 + 12 + 10.5 = 36.5 min | 132 + 632 + 675 + 600 s = 34.0 min | −7 % | estimación ya corregida |
| Etapa 4: Z1, Z2, Z3 | 7 min | 88 + 147 + 181 s = 6.9 min | −1 % | |
| Etapa 4: Z6, Z7 | 1 min | 20 + 22 s = 0.7 min | −30 % | |
| Etapa 4: ZM2, ZM4 | 2.5 min | 82 + 89 s = 2.9 min | +14 % | |
| Paso 5.3: ZW1 (P1) | 1.6 min | 95 s = 1.6 min | −1 % | |
| Paso 5.3: M9 (P3) | 1–1.5 min | 45 s = 0.7 min | −40 % | a escala 0.05 la celda es todavía menor |
| Paso 5.3: ZF1–ZF4 (P2) | 8.6 min | 203 + 83 + 99 + 123 s = 8.5 min | −1 % | |
| Después de 5.3: ZG1–ZG3 (P2b) y M10 (P11) | 33 + 54 + 67 s + 1.5–2 min ≈ 4.5 min | 31 + 52 + 64 + 96 s = 4.1 min | −10 % | |
| **Cálculo total de la campaña** | ≈ 57–82 min (matriz V1 + zoom) + ≈ 11 min (P1–P3) + ≈ 4.5 min (P2b, P11) | **69.0 min** | dentro o por debajo | |

Memoria máxima: 1.53 GB (M3). Detalle por caso en `resumen_casos.csv` y `calibracion/TIEMPOS.md`.

## 7. Pendiente

Hechos: P1 (zoom de la primera banda WM), P2 (zooms finos de 0.25 Hz), P3 (escala 0.05), P2b (0.05 Hz: resuelve la cerrada, no el dead_end ni la mixta), P2c (0.01 y 0.002 Hz: resuelve dead_end y mixta a 0.002 Hz; con eta_p = 0.01 [SUPUESTO] también), P6 (F2 por morfología; el hallazgo en dead_end y mixta se corrigió en la TMM: P12), P10 (diferencia de definición de f_a), P11 (malla convergida a escala 0.05), P12 (rama de la raíz en la TMM de validación), P8 (fila anómala del diseño: artefacto, rama del 2.º modo) y P9 (F5 3/3 con la tensión T).

| # | Qué falta | Por qué importa | Costo aproximado |
|---|---|---|---|
| ~~P2c~~ **hecho** | Resolver los picos del dead_end y la mixta en 890 Hz | resueltos a 0.002 Hz (0.9543 y 0.8821); con eta_p = 0.01 [SUPUESTO] el pico es ancho (≈ 16–17 Hz) y está en 888 Hz | 13.8 min de cálculo |
| ~~P4~~ **hecho** | Películas `mm_pe`, `pet_6um`, `elastomero_10um` y `wm_polimida` en la celda JFM a escala 1 | hecho en la ampliación (`ampliacion/RESULTADOS_AMPLIACION.md` §5.1 y §5.3): a escala 0.05 las películas no importan (A = 0.3275–0.3279 a 700 Hz, como con película rígida); a escala 1 (F5 en AVISO) mm_pe 0.7900 (522.50 Hz) y wm_polimida 0.7279 (642.65 Hz), resueltos; pet_6um ≥ 0.2828 (cota) y elastomero_10um 0.0101 [SUPUESTO: sin paper] | ≈ 5–15 min cada una |
| ~~P5~~ **hecho** | Celda WM en morfologías cerrada, dead_end y mixta | dead_end y mixta en la ampliación (`ampliacion/RESULTADOS_AMPLIACION.md`), con un l_DE equivocado (D2); corregido y rehecho, junto con la cerrada (D1), en `wm_cerrada/RESULTADOS_WM.md`: cerrada 0.7163 (407.00 Hz) y 0.9665 (955.25 Hz); pico de dead_end y mixta ≈ 713 Hz, cotas ≥ 0.9242 y ≥ 0.9776; sensibilidad a eta_p [SUPUESTO] | ≈ 55 min (eta_p = 0) + 63 min (eta_p) de cálculo |
| ~~P6~~ **hecho** | F2 (capa 1D frente a matriz de transferencia) para las morfologías nuevas | cerrada 2.047e-4; dead_end 4.683e-2 y mixta 3.800e-2 (> 1e-3, por la TMM; ver P12) | 5.4 min de cálculo |
| ~~P7~~ **hecho** | Validación de la homogeneización con pocas celdas | Canal 2D resuelto de N celdas (`p7/canal_resuelto.py`) frente a la TMM: con 5 y 10 celdas, \|ΔA\| ≤ 0.006 fuera del pico, \|Δf_pico\| ≤ 0.13 % y \|ΔA_pico\| ≤ 0.004 (PASA; el canal absorbe ≤ 0.06 y el error relativo es de 13–31 %); F5 2/3 = 0.2 resulta conservador en la dirección axial. La columna con canales en x frente a la isótropa (`p7/tubo_anisotropo.py`): \|ΔA_pico\| = 0.042 (M6) y 0.047 (M9), NO PASA el 0.03: el supuesto isótropo no es inocuo cerca del pico | ≈ 37 min de cálculo; detalle en `p7/RESULTADOS_P7.md` |
| ~~P8~~ **hecho** | Fila anómala de `permeo_diseno_verificado.csv` (t = 10 µm, T = 0.01 N/m: f1 = 292 Hz, f_g = 818 Hz) | artefacto del método: `detectar_fa_fg` toma el mínimo global de \|K\|, que aquí es el del 2.º modo de la película (791 Hz); la primera banda está en f_a ≈ 198.8 Hz y f_g ≈ 262.4 Hz; ninguna cifra citada cambia | ≈ 5 min de cálculo; detalle en `diseno_p8/INFORME_P8_P9.md` |
| ~~P9~~ **hecho** | F5 3/3 calcula f1 sin la tensión T | `Tarea_5.py` usa ahora `permeo_diseno.f1_vacio`: con T = 0 no cambia; con T = 0.01 N/m y t = 20 µm, f1 pasa de 355.3 a 392.0 Hz (F5 3/3 de 3.20 a 2.90, sigue en AVISO); referencia de C8 regenerada y C1–C10 PASA | ≈ 13 min de regresión; detalle en `diseno_p8/INFORME_P8_P9.md` |
| ~~P12~~ **hecho** | Corregir la rama de la raíz en `biot_coeficientes.impedancia_capa_rigida` (`Zc = rho w / k`), en `tarea_5/` y en su copia de `tarea_4/` | con Re(K_eq) < 0 la TMM daba A < 0 (900 Hz): F2 de dead_end 4.683e-2 y mixta 3.800e-2; ahora 5.887e-5 y 4.315e-5 | 6 + 5.5 min de verificación rápida y ≈ 102 min de la completa (C1v, C2v, C11: PASA); detalle en `cierre/VERIFICACION_PARCHE_TMM.md` |
| ~~P13~~ **hecho** | Acciones de seguimiento del cierre: F2 con eta_p = 0.01, F2 de la cerrada frente a la malla, auditoría de `absorcion_capa`, sensibilidad del pico de 890 Hz a eta_p | F2 con eta_p = 0.01 < 1e-3 en las tres; el 2.047e-4 de la cerrada es error de malla (1.1e-6 con malla 0.25); `absorcion_capa` coincidía en fluidos reales y se unificó con Zc = ρw/k (C1–C10 y C11 PASA); pico entre 0.60 y 0.98 según eta_p [SUPUESTO] | ≈ 32 min de cálculo; detalle en `cierre/RESULTADOS_CIERRE2.md` |
| ~~P14~~ **hecho** | Columna anisótropa (canales en x) frente a la isótropa en los casos clave | Con `p7/tubo_anisotropo.py` (sin editar), que reproduce los 6 originales a ≤ 1e-11: a escala 1 la altura del pico cambia entre 0.06 y 0.21 en 8 de 10 picos (NO PASA el 0.03 de P7; el mayor, cerrada WM a 955 Hz: 0.967 → 0.753; P15: en x el máximo de esa banda está en 942.3 Hz, 0.888, y comparando máximos de banda ΔA = −0.079), la frecuencia ≤ 0.73 % salvo wm_polimida JFM (−1.05 %) y la cerrada WM a 407 Hz (−1.00 %), y fuera de los picos \|ΔA\| ≤ 0.007 en WM (0.011–0.023 con celda JFM); los picos de 713 Hz quedan como cota en las dos formas; con eta_p = 0.001 [SUPUESTO] quedan resueltos y la orientación casi no los cambia (\|ΔA_pico\| = 0.0006, \|Δf\| = 0.008 %: PASA). La forma anisótropa es la que corresponde a la celda axisimétrica de pared rígida con la orientación D3 [SUPUESTO]; a escala 1 F5 está en AVISO | ≈ 53 min de cálculo; detalle en `anisotropo/RESULTADOS_ANISO.md` |
| ~~P15~~ **hecho** | Forma anisótropa (canales en x) en los casos que P14 no cubrió | Con `anisotropo2/aniso2.py` (importa `aniso.py` sin editarlo), los 11 casos iso reproducen el original a ≤ 1e-10 (cerrada y mixta JFM solo sin caché, por el redondeo de la tabla de celda). Celda JFM a escala 1: 262 Hz de conectada y mixta 0.981 → 0.944 (Δf +0.40 %); en la cerrada el grupo 245–281 Hz cambia de forma (el pico de 261 Hz desaparece, aparece uno en 255 Hz; máximo del grupo 0.960 → 0.999 a 249.3 Hz); 890 Hz con eta_p = 0: dead_end 0.954 → 0.995 y mixta 0.882 → 0.988, con dos máximos en x. Con eta_p 0.001–0.1 [SUPUESTO] la orientación cambia el pico de 890 Hz ≤ 0.016. Escalas 0.1 y 0.05 y pet_6um e1: ≤ 0.008. **Hallazgo:** la 2.ª banda de la cerrada WM tiene un máximo bajo 945.5 Hz (≈ 942 Hz) que P14 y WM no exploraron; con eta_p = 0 vale 0.920 (iso) y 0.888 (x), y en x es el máximo de la banda (ΔA de la banda −0.079, no −0.214). Orientación x [SUPUESTO, D3]; escala 1 con F5 en AVISO | ≈ 140 min de cálculo; detalle en `anisotropo2/RESULTADOS_ANISO2.md` |

D7 (permeabilidad con película rígida, 2.693e-7 frente a 2.3e-7 m²) sigue como en `tarea_5/permeo_validacion_notas.md`: inconsistencia
de definición en los valores publicados. No se reabrió.

## 8. Archivos

| Archivo | Contenido |
|---|---|
| `HOJA_DE_RUTA_CAMPANA.md` | etapas, decisiones y tiempos |
| `INVENTARIO.md` | qué combinaciones tenían resultados antes de la campaña |
| `calibracion/TIEMPOS.md` | calibración de tiempos (Etapa 1) |
| `MATRIZ.md` | matriz aprobada y agregados |
| `ESCALA.md` | separación de escalas, avisos F5 y convergencia a escala 0.1 (Etapa 3) |
| `campana.py` | lanzador reanudable (25 casos) |
| `campana/<caso>/` | corrida, caché de celda, log y figura de cada caso |
| `campana/P10_definicion_fa.txt`, `campana/resumen_pendientes.txt` | análisis de P10 y resumen de P2b y P11 |
| `resumen_casos.py` → `resumen_casos.csv`, `analisis_etapa5.txt`, figuras | resumen y comparaciones (solo lectura de los CSV) |
| `comparacion_morfologias.png`, `comparacion_morfologias_log.png`, `comparacion_escala.png`, `comparacion_zoom.png`, `comparacion_zoom_fino.png` | figuras comparativas |
| `wm_cerrada/RESULTADOS_WM.md` | cerrada con celda WM, correcciones D1 y D2 de `permeo_efectivo.py`, y sensibilidad a eta_p de los picos de la celda WM |
