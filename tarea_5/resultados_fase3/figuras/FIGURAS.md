# Figuras de resumen para la tesis (`tarea_5/resultados_fase3/figuras/`)

Figuras para los resultados que `INDICE_TESIS.md` §5.3 marcaba «sin figura». Cada una sale **solo de CSV/JSON versionados**
(ninguna corre el FEM ni cambia una cifra) y su script **comprueba los máximos contra la cifra del índice** (id de la fila)
antes de dibujar: si no coinciden al redondeo escrito, el script falla.

**Regenerar** (con el Python del entorno de las referencias, ver `regresion/verificar_entorno.py`):

```bash
cd tarea_5/resultados_fase3/figuras && for s in fig_*.py; do /tmp/claude-0/mm/envs/fx_desde_yml/bin/python "$s"; done
```

**Estilo** (plantilla FSCA 180): `estilo_tesis.mplstyle` + `comun.py`. 16.5 cm de ancho (texto útil 165.9 mm; insertar con
`width=\textwidth` sin reescalar), 6 a 7.5 cm de alto; serif tipo Times, 10 pt en ejes y 9 pt en leyendas, mathtext `stix`;
punto decimal; series distinguibles en blanco y negro (color de luminancia distinta + estilo de línea + marcador); PNG a 300 dpi
y PDF vectorial con las fuentes TrueType incrustadas (`pdf.fonttype 42`). Sin `usetex` ni `pgf`.
Fuente: aquí se generaron con **Liberation Serif** (métricas iguales a Times New Roman). Para Times New Roman exacta, en un
equipo que la tenga: `FIGURAS_FUENTE="Times New Roman" python fig_xxx.py` (si no está instalada, avisa y usa la siguiente).

**Convención de símbolos**: lleno = pico **resuelto** (dos pasos sucesivos difieren < 1.5 %); hueco = **cota** inferior del
pico del modelo (eta_p = 0 con paso mayor que el ancho del pico).

## Resumen

| # | Archivo (`.png` y `.pdf`) | Resultado (INDICE_TESIS.md §5.3) | Tamaño | Etiqueta | Cotas | Cifras comprobadas |
|---|---|---|---|---|---|---|
| 1 | `fig_p2c_paso` | Picos resueltos a 0.01 y 0.002 Hz (P2c) | 16.5 × 7.0 cm | VERIFICADO | sí (huecos) | T5-R51-* (18) |
| 2 | `fig_eta_p` | Sensibilidad a eta_p (tabla E y WM §7.3) | 16.5 × 7.0 cm | **SUPUESTO** | sí, eta_p = 0 en 713 Hz | T5-E-*, T5-R51-E1/E2, WM-4, WM-6, WM-E1…E5 (24) |
| 3 | `fig_wm_cerrada` | Cerrada WM, dos bandas | 16.5 × 7.0 cm | VERIFICADO | no | WM-1, WM-2, WM-3, WM-3f |
| 4 | `fig_p4_peliculas` | Ampliación P4 (P5 no: obsoleto por D2) | 16.5 × 7.5 cm | VERIFICADO; SUPUESTO pet_6um y elastomero_10um | sí, pet_6um | AMP-1…AMP-9 |
| 5 | `fig_p7_canal_tmm` | P7: canal resuelto frente a la TMM | 16.5 × 7.5 cm | VERIFICADO | no aplica | P7-A4…A7 |
| 6 | `fig_p14a` | P14: isótropa frente a anisótropa (5 picos) | 16.5 × 7.5 cm | iso VERIFICADO; x **SUPUESTO** | sí, iso 197 Hz | tabla_picos (10), ANI-18 |
| 7 | `fig_p14b` | P14: isótropa frente a anisótropa (otros 5); panel (a) desde P15 | 16.5 × 7.5 cm | iso VERIFICADO; x **SUPUESTO** | sí, 713 Hz | tabla_picos (8) y tabla_picos2 (3), ANI2-9…11, ANI-5, ANI-6, WM-4, WM-6, WM-8, WM-9 |
| 8 | `fig_validacion_elastica` | Validación elástica de tarea_3 (A y B2) | 16.5 × 7.5 cm | VERIFICADO | no aplica | INFORME §3.1 (14), VEL-B-* (12) |
| 9 | `fig_t3_bandas` | Sensibilidades de tarea_3 con el código corregido | 16.5 × 7.5 cm | VERIFICADO | no aplica | T3-*-A, T3-*-f (12) |
| 10 | `fig_p15` | P15: isótropa frente a anisótropa en la celda JFM (262 Hz, grupo 245–281 Hz, 890 Hz) | 16.5 × 7.5 cm | iso VERIFICADO; x **SUPUESTO** | no | tabla_picos2 (17), ANI2-1, 2, 4, 5, 6, 13 |

Reproducibilidad (2026-11-17): los 9 scripts corridos de nuevo con el comando de arriba tardan 14 s y dejan los 18 archivos
idénticos byte a byte. Ningún script escribe fuera de `figuras/`. Actualización 2026-11-23 (empaquetado): con `fig_p15` son 10
scripts; tardan 15 s y dejan los 20 archivos idénticos byte a byte a los del commit.

## Lista

### 1. `fig_p2c_paso.png` / `.pdf` (script `fig_p2c_paso.py`) — P2c, resolución de los picos

- **Qué muestra**: el máximo de A de cada pico con eta_p = 0 frente al paso de frecuencia de la rejilla (eje log, de 9.09 Hz a
  0.002 Hz). Cuatro picos: cerrada JFM ≈ 261 Hz, dead_end y mixta JFM ≈ 890 Hz, conectada WM ≈ 830 Hz. Se ve que con el paso
  de la campaña (9.09 Hz) el máximo es de muestreo y que solo converge con pasos de 0.05 a 0.002 Hz.
- **CSV de origen** (columna `A [-]`, máximo en la ventana del índice cuando la cita): `campana/{M1,Z1,ZF1,ZG1}/corrida/resultados_tarea5_permeo_jfm_cerrada.csv`;
  `campana/{M2,ZM2,ZF2,ZG2}` y `cierre/campana/{DE01,DE002}` (`..._jfm_dead_end.csv`); `campana/{M3,ZF3,ZG3}` y
  `cierre/campana/{MX01,MX002}` (`..._jfm_mixta.csv`); `campana/{M4,ZM4,ZF4}` (`..._wm_conectada.csv`). Paso = mediana de las
  diferencias de `f [Hz]` del propio CSV.
- **Cifras del índice comprobadas**: T5-R51-1 a -4 (0.270, 0.214, 0.943, **0.953** a 260.95 Hz), T5-R51-DE91 … DE0002
  (… **0.9543** a 890.558 Hz), T5-R51-MX91 … MX0002 (… **0.8821** a 890.718 Hz), T5-R51-WM1 a WM3 (0.770, 0.868, **0.881** a 830.25 Hz).
  T5-R51-MX91: el índice escribe 0.083 y la marca DISCREPA por doble redondeo; el CSV da 0.0825 y se compara con 0.082
  (decisión previa del usuario). La figura dibuja el valor del CSV.
- **Etiqueta**: [VERIFICADO] (salida del modelo; eta_p = 0).
- **¿Cota?**: sí, todos los puntos huecos son cotas; resueltos solo ZG1 (cerrada), DE002 (dead_end), MX002 (mixta), ZM4 y ZF4 (WM).

### 2. `fig_eta_p.png` / `.pdf` (script `fig_eta_p.py`) — sensibilidad del pico a eta_p

- **Qué muestra**: el máximo de A frente al factor de pérdida de la película eta_p (0; 0.001; 0.003; 0.01; 0.03; 0.1; eje log
  con eta_p = 0 a la izquierda de la línea discontinua), para dead_end y mixta. (a) Pico de ≈ 890 Hz, JFM con jfm_pei, con la
  banda gris del **rango citable 0.60–0.98** (solo eta_p > 0). (b) Pico de ≈ 713 Hz, celda WM con wm_polimida (con D2). Cada
  punto es el máximo de la corrida con el paso más fino de ese eta_p.
- **CSV de origen**: (a) `cierre/campana/{DE002,EFDE001,EFDE003,E01DE05,EFDE03,EFDE1}/corrida/resultados_tarea5_permeo_jfm_dead_end.csv`
  y los equivalentes `{MX002,EFMX001,EFMX003,E01MX05,EFMX03,EFMX1}` de mixta (tabla E de `cierre/RESULTADOS_CIERRE2.md`).
  (b) `wm_cerrada/corridas/Z_W_{dead_end,mixta}_e1_*` (eta_p = 0) y `wm_cerrada/corridas/E_W_{dead_end,mixta}_e1_<eta_p>_<ventana fina>/corrida/resultados_tarea5_permeo_wm_*.csv`
  (§7.3 de `wm_cerrada/RESULTADOS_WM.md`); comprobados además contra la columna `A_fino` de `wm_cerrada/eta_p_resumen.csv`.
- **Cifras del índice comprobadas**: T5-R51-DE0002, T5-R51-MX0002, T5-E-DE001/MX001/DE003/MX003/DE03/MX03/DE1/MX1, T5-R51-E1/E2
  (0.9543 … 0.5981; frecuencias 888.05 a 892.4 Hz como en la tabla E); T5-E-rango1/2 (0.60, 0.98); WM-4 y WM-6 (cotas 0.9242 y
  0.9776), WM-E1 a E5 (0.987, 0.989, 0.60, 0.11, 0.14). Los 5 puntos de (b) sin fila propia en el índice (dead_end 0.003 y 0.03;
  mixta 0.003, 0.01 y 0.03) se comprobaron contra `eta_p_resumen.csv` y la tabla de §7.3 de RESULTADOS_WM.md.
- **Etiqueta**: **[SUPUESTO]** (eta_p no tiene valor medido ni citable; con eta_p = 0, [VERIFICADO]).
- **¿Cota?**: en (b), los dos puntos de eta_p = 0 son cotas (huecos). Todos los demás, resueltos con el criterio de dos pasos.

### 3. `fig_wm_cerrada.png` / `.pdf` (script `fig_wm_cerrada.py`) — cerrada con celda WM, dos bandas

- **Qué muestra**: A frente a f de la cerrada con celda WM (wm_polimida, escala 1, eta_p = 0, con D2). (a) Barrido de 100 a
  1000 Hz con paso 9.09 Hz y, encima, los zooms de 0.25 Hz; (b) y (c) las dos bandas con los zooms de 0.25 y 0.05 Hz y el
  máximo resuelto anotado.
- **CSV de origen**: `wm_cerrada/corridas/{W_cerrada_e1, Z_W_cerrada_e1_400-418-73, Z_W_cerrada_e1_406.25-407.75-31,
  Z_W_cerrada_e1_945.5-963.5-73, Z_W_cerrada_e1_954.5-956-31}/corrida/resultados_tarea5_permeo_wm_cerrada.csv`.
- **Cifras del índice comprobadas**: WM-1 (**0.7163**), WM-2 (**407.00 Hz**), WM-3 (**0.9665**), WM-3f (**955.25 Hz**).
- **Etiqueta**: [VERIFICADO] (salida del modelo; sin comparación publicada).
- **¿Cota?**: no; las dos bandas están resueltas con paso 0.05 Hz (el máximo es el mismo con 0.25 y 0.05 Hz).

### 4. `fig_p4_peliculas.png` / `.pdf` (script `fig_p4_peliculas.py`) — ampliación P4, películas en la celda JFM

- **Qué muestra**: A frente a f de la conectada con celda JFM y distintas películas. (a) Escala 0.05 (control negativo, eje
  log): mm_pe, wm_polimida y pet_6um se superponen (la película es una pared rígida en la banda). (b) Escala 1 (F5 en AVISO:
  comparación con papers, no resultado para la columna de 15 mm): las 4 películas con paso 9.09 Hz y los zooms de los picos;
  lleno = máximo resuelto, hueco = cota. El mismo estilo de línea identifica la misma película en los dos paneles.
- **Qué no muestra (decisión del usuario, 2026-11-17)**: P5 (celda WM, l_DE = 20 mm) quedó obsoleto por D2 (AMP-12 a AMP-17
  son históricas); su versión vigente con D2 está en `fig_wm_cerrada` (cerrada) y en las curvas isótropas de `fig_p14b`
  (dead_end y mixta).
- **CSV de origen**: `ampliacion/corridas/P4_{mm_pe,wm_polimida,pet_6um}_e005`, `P4_{mm_pe,wm_polimida,pet_6um,elastomero_10um}_e1`,
  `Z_P4_mm_pe_e1_518.5-536.5-73`, `Z_P4_wm_polimida_e1_627.5-645.5-73`, `Z_P4_wm_polimida_e1_641.5-643.5-41`,
  `Z_P4_pet_6um_e1_736.5-754.5-73` (todas `/corrida/resultados_tarea5_permeo_jfm_conectada.csv`).
- **Cifras del índice comprobadas**: AMP-1 (0.3275), AMP-2 (0.3279), AMP-3 (700 Hz), AMP-4 (**0.7900**), AMP-5 (**522.50 Hz**),
  AMP-6 (**0.7279**), AMP-7 (**642.65 Hz**), AMP-8 (≥ 0.2828), AMP-9 (0.0101).
- **Etiqueta**: [VERIFICADO]; pet_6um y elastomero_10um, [SUPUESTO] (propiedades de la película).
- **¿Cota?**: pet_6um a escala 1 (0.2828 a 748.5 Hz) es cota; mm_pe y wm_polimida, resueltos; elastomero_10um es el máximo
  del barrido de 9.09 Hz (sin zoom).

### 5. `fig_p7_canal_tmm.png` / `.pdf` (script `fig_p7_canal_tmm.py`) — P7 Diseño A, canal resuelto frente a la TMM

- **Qué muestra**: A frente a f (eje log, porque A ≤ 0.06) del canal 2D axisimétrico con N celdas JFM y las películas
  resueltas, frente a la TMM homogeneizada del mismo espesor (15 mm). (a) A1: escala 0.05, elastomero_10um, T = 0, N = 10.
  (b) A2: escala 0.1, elastomero_20um, T = 0.01 N/m, N = 5. Banda gris = banda del pico (± 35 Hz, zoom de 0.5 Hz). Cada panel
  anota max|ΔA| fuera de la banda y el máximo del error relativo |ΔA|/A_TMM (informativo, no decide: decisión del usuario).
- **CSV/JSON de origen**: `p7/corridas/A1/comparacion_A1.csv`, `p7/corridas/A2/comparacion_A2.csv` (columnas `A_res [-]`,
  `A_hom [-]`) y `p7/corridas/A{1,2}/resumen_A{1,2}.json`.
- **Cifras del índice comprobadas**: P7-A4 (28 %), P7-A5 (31 %), P7-A6 (13 %), P7-A7 (A ≤ 0.06); el máximo de `A_res` del CSV
  es igual al `A_res_max` del JSON. Los valores anotados (5.94e-3 y 5.52e-3) son los `max_abs_fuera` que citan P7-A1 y
  RESULTADOS_P7.md §3 (PASA, umbral 0.01).
- **Etiqueta**: [VERIFICADO] (criterio 2 de P7: PASA en A1 y A2).
- **¿Cota?**: no aplica (picos anchos, banda con zoom de 0.5 Hz).

### 6. `fig_p14a.png` / `.pdf` (script `fig_p14a.py`, lógica común en `p14.py`) — P14, isótropa frente a canales en x (1 de 2)

- **Qué muestra**: A frente a f alrededor de cinco picos, con la celda isótropa (línea continua) y con canales orientados en x
  (raya-punto; orientación D3 [SUPUESTO]), escala 1, eta_p = 0: (a) mm_pe 522 Hz y (b) wm_polimida 640 Hz (celda JFM,
  conectada); (c) y (d) celda WM conectada, 197 y 830 Hz; (e) celda WM cerrada, 407 Hz. La 2.ª banda de la cerrada (955 Hz)
  está en `fig_p14b` (reparto 5 + 5, decisión del usuario). Cada panel anota A_iso y A_x del pico.
- **Cómo se arma cada curva**: todos los zooms de un mismo lado se unen en una sola curva ordenada por f (el mismo modelo,
  rejillas de 2 a 0.01 Hz). El emparejamiento iso ↔ x es el que registra cada `corrida.log` del lado x («caché copiada de»), como
  en `anisotropo/analizar_aniso.py`. El marcador es el máximo de la ventana más fina de cada lado.
- **CSV de origen** (25, todos versionados; lista exacta en `fig_p14a.py`): lado iso en `ampliacion/corridas/Z_P4_*`,
  `ampliacion/corridas/Z_P5_conectada_e1_195-199-17`, `campana/{ZW1,ZM4,ZF4}` y `wm_cerrada/corridas/Z_W_cerrada_e1_*`; lado x en
  `anisotropo/corridas/<caso>_x_<ventana>/resultados_tarea5_*.csv`. Marcadores comprobados contra `anisotropo/tabla_picos.csv`
  (A y f a 5e-6).
- **Cifras del índice comprobadas**: ANI-18 (iso conectada 197 Hz, ≥ 0.6872 a 196.75 Hz). ANI-9 (−1.05 %) y ANI-10 (−1.00 %) son
  los desplazamientos (f_x − f_iso)/f_iso de (b) y (e): 635.9 frente a 642.65 Hz y 402.92 frente a 407 Hz, como en la tabla.
- **Etiqueta**: lado iso [VERIFICADO]; lado x **[SUPUESTO]** (orientación de los canales). A escala 1, F5 en AVISO.
- **¿Cota?**: el máximo iso de (c), 0.6872 con paso 0.25 Hz, es cota (hueco); los demás, resueltos.

### 7. `fig_p14b.png` / `.pdf` (script `fig_p14b.py`, lógica común en `p14.py`) — P14, isótropa frente a canales en x (2 de 2)

- **Qué muestra**: lo mismo que `fig_p14a` para los otros cinco picos de la celda WM (wm_polimida, escala 1, eta_p = 0, con D2):
  (a) cerrada, 2.ª banda; (b) dead_end, 713 Hz; (c), (d) y (e) mixta, 197, 713 y 830 Hz.
- **Panel (a), cambiado el 2026-11-23 (empaquetado, paso 2.1)**: ahora va de 938 a 960 Hz y sale de P15
  (`anisotropo2/tabla_picos2.csv`, fila «2.ª banda: máximo de la banda»). Marca el máximo de banda x en **942.3 Hz (0.8879, ANI2-9)**
  frente al iso en **955.25 Hz (0.9665)**, y el otro máximo iso en **941.3 Hz (0.9197, ANI2-11)**. La diferencia entre los máximos de
  banda es **−0.079 (ANI2-10)**. **Por qué cambió**: P15 encontró que la 2.ª banda tiene un máximo bajo 945.5 Hz que P14 y WM no
  exploraron (sus ventanas empezaban en 943–945.5 Hz). En x ese es el máximo de la banda, así que comparar solo los máximos cerca de
  955 Hz (ANI-3, 0.967, y ANI-4, 0.753) exageraba el efecto de la orientación: ANI-4 es histórica en el índice (superada por ANI2-9)
  y ANI-2 (0.21) lo es por ANI2-14 (0.17). La versión anterior del panel (ventana 945.5–963.5 Hz) está en git, en el commit `d53f98f`.
- **Paneles (b) y (d), pico agudo de 713 Hz**: el pico es más angosto que el paso más fino (0.002 Hz) en los dos lados, así que
  se dibujan **solo las muestras** (puntos sin unir) de todos los zooms: unirlas inventaría una forma de curva que no se conoce.
  Los dos máximos son cotas (huecos).
- **CSV de origen** (35, todos versionados; lista exacta en `fig_p14b.py`): lado iso en `wm_cerrada/corridas/Z_W_{cerrada,dead_end,mixta}_e1_*`
  y, en (a), `anisotropo2/corridas/cerrada_wm_e1_iso_{925-945-41,940-943-31}`; lado x en `anisotropo/corridas/<caso>_x_<ventana>/` y,
  en (a), `anisotropo2/corridas/cerrada_wm_e1_x_{925-945-41,941-944-31}`. Marcadores comprobados contra `anisotropo/tabla_picos.csv`
  y, en (a), contra `anisotropo2/tabla_picos2.csv` (A y f a 5e-6).
- **Cifras del índice comprobadas**: ANI2-9 (0.8879), ANI2-10 (−0.079) y ANI2-11 (0.9197), cerrada 2.ª banda; ANI-5 (0.724) y
  ANI-6 (0.821), mixta 197 Hz (ANI-7, ΔA = 0.10, es su diferencia); WM-4 (≥ 0.9242) y WM-6 (≥ 0.9776), lado iso de 713 Hz; WM-8
  (0.7238) y WM-9 (0.8806). El rótulo de (a) da los máximos de banda (iso 0.967, x 0.888).
- **Etiqueta**: lado iso [VERIFICADO]; lado x **[SUPUESTO]** (orientación de los canales). A escala 1, F5 en AVISO.
- **¿Cota?**: sí en (b) y (d), los dos lados; resueltos en (a), (c) y (e).

### 8. `fig_validacion_elastica.png` / `.pdf` (script `fig_validacion_elastica.py`) — validación elástica de tarea_3

- **Qué muestra**: barras en eje log. (a) Prueba A: losa elástica de 0.05 m frente a la solución analítica, max |ΔR| (blanco) y
  max |ΔA| (gris) sobre 100 frecuencias de 100 a 1000 Hz, para EPDM, silicona, corcho y el control rígido, con λ, μ correctos
  (liso) y con λ↔μ intercambiados (rayado, control negativo); líneas: tolerancias |ΔR| ≤ 1.22e-3 y |ΔA| ≤ 1.16e-4 (error de la
  malla 1.5, INFORME.md §2). (b) Prueba B2: residuo relativo del balance de potencia con la ley constitutiva escrita aparte, en
  la losa 1D y en las tres columnas 3D de producción; línea: tolerancia 1e-9.
- **Por qué barras y no curvas**: no hay ningún CSV con R(f) y A(f) de la losa; dibujarlas exigiría correr el FEM (excluido).
- **CSV de origen**: `regresion/validacion_elastica/etapa3_resumen.csv` (columnas `max_dR`, `max_dA`, `B2`; casos `losa_*`,
  `losa_*_inter`, `col_*`, `col_*_inter`, `conv_*_m1.5`).
- **Cifras comprobadas**: las 14 de la tabla §3.1 de `regresion/validacion_elastica/INFORME.md` (1.16e-3, 6.8e-5, 6.48e-2,
  1.21e-1, …, 9.0e-12), que son las filas VEL-A-* del índice; las dos tolerancias (1.22e-3 y 1.16e-4, recalculadas del CSV); y las
  12 filas VEL-B-losa-* y VEL-B-col-* del índice (3.1e-11 … 2.71), a las cifras significativas escritas.
- **Etiqueta**: [VERIFICADO] (las barras con λ↔μ son el control negativo: deben fallar, y fallan).
- **¿Cota?**: no aplica.

### 9. `fig_t3_bandas.png` / `.pdf` (script `fig_t3_bandas.py`) — bandas de sensibilidad de tarea_3 con el código corregido

- **Qué muestra**: A frente a f (eje log, porque A < 0.1 en los seis casos) con la banda ±1σ de sensibilidad de primer orden,
  en seis paneles: (a) `tarea3_rapido` (columnas de EPDM de referencia) y (b)–(f) `tarea3_materiales_{EPDM, silicona,
  poliuretano_elastomero, corcho, resina_epoxi}`. Cada panel tiene su propio eje y (la resina epoxi absorbe del orden de 1e-5).
  Rehace al estilo de tesis la figura automática `tarea3_absorcion_columnas*.png`, que INFORME_IMPACTO.md pedía rehacer en los
  6 casos (la figura automática ya existía con el código corregido; esta es la versión para la tesis).
- **Detalle de lectura**: `A_inf` y `A_sup` vienen recortadas a [0, 1] por `tarea3_rapido.py`; donde `A_inf` = 0 (2 de 100
  frecuencias en silicona) la banda baja hasta el borde inferior del panel.
- **Qué no muestra**: la banda de |R| (figura automática `tarea3_reflexion_columnas*.png`); no se pidió para la tesis.
- **CSV de origen** (versionados): `resultados_regenerados/2026-11-12/<caso>/resultados_tarea3*.csv`, columnas `A [-]`,
  `A_inf [-]`, `A_sup [-]`.
- **Cifras del índice comprobadas**: T3-rapido-A/f (4.3181e-03 a 754.5 Hz), T3-EPDM-A/f (5.4765e-03 a 345.5 Hz), T3-silicona-A/f
  (2.9487e-03 a 409.1 Hz), T3-poliuretano_elastomero-A/f (4.6048e-03 a 445.5 Hz), T3-corcho-A/f (3.0709e-02 a 290.9 Hz),
  T3-resina_epoxi-A/f (5.5655e-05 a 1000.0 Hz).
- **Etiqueta**: [VERIFICADO] (salida del modelo con el código corregido; la banda depende de las σ supuestas de cada parámetro,
  como en tarea_3).
- **¿Cota?**: no aplica (barrido de 100 frecuencias, picos anchos).

### 10. `fig_p15.png` / `.pdf` (script `fig_p15.py`, lógica común en `p14.py`) — P15, isótropa frente a canales en x en la celda JFM

- **Qué muestra**: celda JFM, jfm_pei, escala 1, eta_p = 0. En estos casos la orientación cambia **la forma** de los picos, no solo
  su altura (`anisotropo2/RESULTADOS_ANISO2.md` §4.1):
  (a) conectada, 262 Hz: el pico baja y se corre, de 0.9805 (262.40 Hz, ANI2-2) a 0.9439 (263.45 Hz, ANI2-1);
  (b) cerrada, grupo 245–281 Hz: el pico iso de 261 Hz (0.9596, ANI2-13) **desaparece** en x y **aparece** uno en 255.34 Hz (0.8215);
  el máximo del grupo pasa a 249.33 Hz (0.9992, ANI2-4). También se marcan los picos de 245, 251 y 281 Hz de cada forma;
  (c) dead_end y (d) mixta, 890 Hz: en x la banda **se parte en dos máximos**: 0.9945 a 891.710 Hz (ANI2-5) y 0.9490 a 890.174 Hz;
  0.9884 a 890.384 Hz (ANI2-6) y 0.8716 a 891.548 Hz. La iso tiene uno: 0.9543 (890.558 Hz) y 0.8821 (890.718 Hz).
  El prompt pedía dead_end y mixta en un mismo panel (c); se dividieron en (c) y (d) porque cuatro curvas en ~4 cm no se leen.
- **Cómo se arma**: igual que `fig_p14a` y `fig_p14b` (`p14.py`): todos los zooms de un lado se unen en una curva ordenada por f.
  En (c) y (d) se dibujan **solo las muestras** (sin unir): con eta_p = 0 los picos son más angostos que el paso de los zooms
  gruesos (0.25 Hz), y unir muestras de rejillas distintas dibujaría oscilaciones que no se conocen. Los picos marcados sí están
  resueltos (vecinos < 1.5 %, paso 0.01 o 0.002 Hz).
- **CSV de origen** (todos versionados; lista exacta en `fig_p15.py`): lado iso en `anisotropo2/corridas/<caso>_iso_<ventana>/`,
  `campana/{ZF1,ZG1,ZF2,ZG2,ZF3,ZG3}` y `cierre/campana/{DE01,DE002,MX01,MX002}`, todos con escala 1, eta_p = 0 y la película por
  defecto según su `corrida.log` (son los mismos zooms de `fig_p2c_paso`). Lado x en `anisotropo2/corridas/<caso>_x_<ventana>/`.
  Los 17 marcadores se comprueban contra `anisotropo2/tabla_picos2.csv` (A y f a 5e-6).
- **Cifras del índice comprobadas**: ANI2-1, ANI2-2, ANI2-4, ANI2-5, ANI2-6 y ANI2-13.
- **Etiqueta**: lado iso [VERIFICADO]; lado x **[SUPUESTO]** (orientación D3). A escala 1, F5 en AVISO: las diferencias son del
  modelo homogeneizado fuera de su rango de validez.
- **¿Cota?**: no; todos los máximos marcados están resueltos.

## Lo que no se hizo y por qué

- **P5 de la ampliación** (celda WM con l_DE = 20 mm): obsoleto por D2 (AMP-12 a AMP-17 son históricas). Decisión del usuario
  (2026-11-17): no se dibuja; su versión vigente con D2 está en `fig_wm_cerrada` (cerrada) y en las curvas isótropas de
  `fig_p14b` (dead_end y mixta).
- **F2 por morfología, malla y pérdida (P6, B, C)**: §5.3 del índice dice que son cifras de control y que «una tabla basta»; no
  se pidió figura.
- **Curvas R(f) y A(f) de la losa en la validación elástica**: no hay ningún CSV con ellas y dibujarlas exigiría correr el FEM
  (excluido en este trabajo). Se dibujaron los errores máximos en barras (`fig_validacion_elastica`).
- **Banda de |R| de tarea_3**: no se pidió para la tesis; sigue en las figuras automáticas
  `resultados_regenerados/2026-11-12/*/tarea3_reflexion_columnas*.png`.
- **Columna «figura» de la tabla de `INDICE_TESIS.md` §3**: no se tocó. Esa tabla la genera `indice_verificar.py --tabla` con
  los valores de figura escritos dentro del script; cambiarla exige editar ese script (fuera de la lista aprobada). Decisión del
  usuario (2026-11-17): solo se actualizó la §5.3, escrita a mano, con el texto de `PROPUESTA_INDICE.md`; `indice_verificar.py`
  da la misma salida antes y después (259 filas: COINCIDE 256, COINCIDE_COTA_SUP 1, DISCREPA 1, SIN_ORIGEN 1).
- **Times New Roman**: no está instalada en el contenedor; las figuras salieron con Liberation Serif (mismas métricas). Para la
  versión final con Times New Roman: `FIGURAS_FUENTE="Times New Roman"` al regenerar en un equipo que la tenga.
