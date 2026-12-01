# Hoja de ruta: figuras de resumen de los resultados sin figura (rama `figuras-resumen`)

Objetivo: dibujar, **solo leyendo CSV/JSON versionados** (sin FEM y sin cambiar ninguna cifra), las figuras de resumen que
`INDICE_TESIS.md` §5.3 marca como «no». Todo lo nuevo va en `tarea_5/resultados_fase3/figuras/`: un script por figura,
un estilo común (`estilo_tesis.mplstyle` + `comun.py`), PNG a 300 dpi, PDF vectorial y `FIGURAS.md`.

## Estado (se actualiza tras cada paso)

| Etapa / paso | Estado | Estimado | Real |
|---|---|---|---|
| 0.0 Entorno: micromamba + `verificar_entorno.py` | hecho: ENTORNO OK (244 paquetes, hash 9e7c0b9d…) | ~1 min | 17 s |
| 0.1 Rama `figuras-resumen` (desde `origin/main` = fd3f73f) y esta hoja | hecho | ~5 min | ~3 min |
| 0.2 Lectura del índice y de los orígenes; consulta de figuras y estilo | hecho (respuestas abajo); **esperando confirmación para abrir la etapa 1** | ~20 min | ~22 min |
| 1.0 Estilo común: `estilo_tesis.mplstyle` + `comun.py` (lectura de CSV, guardado PNG+PDF, fuente) | hecho (ad03e27): pdffonts = fuentes TrueType incrustadas | ~10 min | ~6 min |
| 1.1 F-P2c máximo frente al paso | hecho: 18 máximos = índice (MX91: DISCREPA conocida, 0.082) | ~10 min | ~8 min |
| 1.2 F-etap máximo frente a eta_p (890 y 713 Hz) | hecho: 24 máximos = índice y eta_p_resumen.csv | ~10 min | ~10 min |
| 1.3 F-WMc cerrada WM, dos bandas | hecho: WM-1, WM-2, WM-3, WM-3f = índice | ~10 min | ~9 min |
| 1.4 F-P45 ampliación: solo P4 (decisión del usuario: P5 obsoleto por D2) | hecho: AMP-1 a AMP-9 = índice | ~10 min | ~14 min (incluye consulta) |
| 1.5 F-P7 canal resuelto frente a la TMM | hecho: P7-A4 a A7 = índice | ~10 min | ~9 min |
| 1.6 F-P14a isótropa frente a anisótropa, 5 picos (JFM 522 y 640, WM conectada 197 y 830, WM cerrada 407) | hecho: 10 marcas = tabla_picos; ANI-18 = índice | ~10 min | ~12 min |
| 1.7 F-P14b isótropa frente a anisótropa, 5 picos (WM cerrada 955, dead_end 713, mixta 197, 713 y 830) | hecho: 10 marcas = tabla_picos; ANI-3..6, WM-4, WM-6, WM-8, WM-9 = índice | ~8 min | ~10 min |
| 1.8 F-VEL validación elástica, barras log | hecho: 14 cifras A (INFORME §3.1), 2 tolerancias y 12 VEL-B = índice | ~10 min | ~13 min |
| 1.9 F-T3b bandas ±1σ de tarea_3 al estilo de tesis (6 casos) | hecho: 12 cifras T3-*-A/f = índice | ~15 min | ~10 min |
| 2.1 FIGURAS.md completo (resumen y lo que no se hizo) | hecho | ~8 min | ~6 min |
| 2.2 Consulta antes de tocar INDICE_TESIS.md; aplicada solo la §5.3 (decisión del usuario) | hecho: indice_verificar.py, misma salida antes y después | ~7 min | ~9 min |

## Máquina

`nproc` = 4, `free -g` = 15 GB. No hay cálculo pesado en este prompt (solo lectura de CSV y matplotlib, segundos por figura),
así que las referencias de tiempo de FEM no aplican. Los ~10 min por figura son de trabajo (escribir, mirar el PNG, comprobar contra el CSV).

## Lo que encontré en la lectura (para no volver a leer)

- **Todos los orígenes están versionados**: las 75 rutas de CSV/JSON que citan las filas T5-R51, T5-E, WM, AMP, P7, ANI y VEL del índice están en git (`git ls-files`).
- Formato de los CSV de corrida: columnas `f [Hz]`, `R_abs [-]`, `A [-]` (como leen `resumen_casos.py` l. 53 y `anisotropo/analizar_aniso.py` l. 27).
- Estilo de las figuras existentes (`comparacion_*.png`): sans-serif, paleta categórica azul/naranja/aqua/amarillo con estilo de línea propio por serie, títulos de panel, leyenda debajo. El estilo nuevo (serif, B/N) lo reemplaza solo en `figuras/`.
- Fuentes en este contenedor: **no** hay Times New Roman ni Tinos; **sí** Liberation Serif (sistema) y STIX (matplotlib). Por defecto: Liberation Serif; `FIGURAS_FUENTE` permite usar Times New Roman en el computador del usuario.

### Origen de cada figura candidata

| Id | Figura | Datos (todo en `tarea_5/resultados_fase3/` salvo VEL) | Cifras del índice que debe reproducir |
|---|---|---|---|
| F-P2c | máximo de A frente al paso de frecuencia, 4 picos (eje x log) | 261 Hz cerrada: `campana/{M1,Z1,ZF1,ZG1}`; 890 Hz dead_end: `campana/{M2,ZM2,ZF2,ZG2}`, `cierre/campana/{DE01,DE002}`; 890 Hz mixta: `campana/{M3,ZF3,ZG3}`, `cierre/campana/{MX01,MX002}`; 830 Hz WM conectada: `campana/{M4,ZM4,ZF4}`. Paso = diferencia de frecuencias del propio CSV | T5-R51-1…6, -DE*, -MX*, -WM* (0.953, 0.9543, 0.8821, 0.881…); marca cota/resuelto |
| F-etap | máximo frente a eta_p, picos de 890 Hz (dead_end, mixta) y 713 Hz WM (dead_end, mixta); banda 0.60–0.98 [SUPUESTO] | 890: `cierre/campana/{DE002,MX002,EFDE001,EFMX001,EFDE003,EFMX003,E01DE05,E01MX05,EFDE03,EFMX03,EFDE1,EFMX1}`; 713: `wm_cerrada/eta_p_resumen.csv` (+ cota eta_p = 0: WM-4, WM-6) | T5-E-* (0.9840 … 0.5981), T5-R51-E1/E2, WM-E1…E5, T5-E-rango1/2 |
| F-WMc | cerrada WM, A frente a f con las dos bandas resueltas | `wm_cerrada/corridas/W_cerrada_e1` (barrido) + zooms `Z_W_cerrada_e1_*` | WM-1/2 (0.7163 a 407.00), WM-3/3f (0.9665 a 955.25) |
| F-P45 | ampliación P4 y P5, películas a escala 0.05 y 1 (y log donde A es pequeña) | `ampliacion/corridas/P4_*`, `P5_*` y zooms `Z_P4_*`, `Z_P5_*` | AMP-1…11, AMP-18 |
| F-P7 | A del canal resuelto frente a la TMM homogeneizada (A1, A2) | `p7/corridas/A1/comparacion_A1.csv`, `A2/comparacion_A2.csv` (`A_res`, `A_hom`), `resumen_A*.json` | P7-A1…A7 (A ≤ 0.06, 13 % y 31 %) |
| F-P14 | isótropa frente a anisótropa (canales en x), un panel por pico | `anisotropo/corridas/<caso>_iso`, `<caso>_x` y zooms; `anisotropo/tabla_picos.csv` (10 picos) | ANI-3…10, ANI-18 |
| F-VEL | validación elástica: error de la losa frente a la solución analítica, λ, μ correctos frente a λ↔μ | `regresion/validacion_elastica/etapa3_resumen.csv` (`max_dR`, `max_dA`, `B2`). **No hay CSV con las curvas R(f), A(f)**: la figura de curvas exigiría correr el FEM (prohibido); se propone barras en escala log | VEL-A-*, VEL-B-* |
| F-T3b | bandas de sensibilidad de tarea_3 | **Ya existe**: `resultados_regenerados/2026-11-12/*/tarea3_absorcion_columnas.png` y `tarea3_reflexion_columnas.png` (rastreadas, código corregido) dibujan la banda ±1σ (`tarea3_rapido.py` l. 596 y 610). Lo comprobé abriendo la de `tarea3_rapido` | — |

## Riesgos

1. Cotas (eta_p = 0): un pico cota no puede dibujarse como valor; se marca con símbolo hueco y la leyenda lo dice.
2. P14 tiene 10 picos: un panel por pico no cabe en 16.5 × 7.5 cm con lectura cómoda (ver consulta).
3. VEL: sin curvas guardadas; solo la figura de barras es posible sin FEM.
4. Fuente: la figura generada aquí lleva Liberation Serif (mismas métricas que Times New Roman); para Times exacta, regenerar con `FIGURAS_FUENTE="Times New Roman"`.
5. El push a una rama que no empieza por `claude/` podría ser rechazado; el PR #40 salió de `verificacion-final`, así que se espera que funcione. Si falla, aviso.

## Tiempo total estimado

Etapa 0 ≈ 25 min (real ≈ 28) · Etapa 1 ≈ 10 min de estilo común + 9 figuras ≈ 93 min → **≈ 1 h 45 min** · Etapa 2 ≈ 15 min.
**Total del prompt ≈ 2 h 30 min** (acumulado al cerrar la etapa 0: ≈ 28 min).

## Decisiones (se llenan con la respuesta del usuario)

Respuestas del usuario a la consulta 0.2 (2026-11-17):
- **Figuras**: todas: P2c, eta_p, cerrada WM, P4/P5, P7, P14, validación elástica en barras y **también** rehacer las bandas de tarea_3 al estilo de tesis.
- **P14**: dos figuras de 5 paneles (16.5 × 7.5 cm cada una).
- **Estilo**: confirmado tal cual (16.5 cm × 6–7.5 cm; serif tipo Times, Liberation Serif aquí, `FIGURAS_FUENTE`; 10/9 pt; mathtext stix; punto decimal; español; B/N; PDF fonttype 42 + PNG 300 dpi; sin usetex/pgf).
- **Escala log**: solo donde A < 0.1 (P7, control a escala 0.05 de P4/P5, barras de validación).

## Traspaso (2026-11-17, al cerrar el paso 1.5 por contexto, regla 5e)

**Estado**: rama `figuras-resumen`, último commit del paso 1.5 (20d5e6a), push hecho. Hechos 1.0 a 1.5 (5 figuras: P2c, eta_p,
cerrada WM, P4, P7), cada una con su ficha en `FIGURAS.md`. Tiempo real acumulado de la etapa 1 ≈ 56 min frente a ≈ 60 estimados.
Falta: 1.6 y 1.7 (P14), 1.8 (VEL), 1.9 (bandas de tarea_3) y la etapa 2.

**Cómo retomar**: el entorno vive en `/tmp` y se pierde con el contenedor. Recrearlo: ver la receta en
`tarea_5/HOJA_DE_RUTA_REFACTOR.md` l. 214–217 (micromamba 2.4.0 + `micromamba create -y -p /tmp/claude-0/mm/envs/fx_desde_yml -f
regresion/entorno_explicito.txt`, ~20 s), y luego `regresion/verificar_entorno.py` → ENTORNO OK. Cada script nuevo copia el
patrón de los existentes: `import comun`; `comun.leer(rel)` → f, A, |R|; `comun.maximo(f, A, fmin, fmax)`; aserción de la cifra
del índice al redondeo escrito (`coincide`); `comun.guardar(fig, nombre)`. Leyenda en 9 pt; si tapa curvas, `fig.legend(...,
loc='outside lower center')` con alto 7.5 cm. Lleno = resuelto, hueco = cota. Mirar cada PNG antes del commit.

**Datos para lo que falta (ya leídos; no hace falta volver a buscarlos)**:
- **P14** (`anisotropo/tabla_picos.csv`: columnas `caso, pico, f_iso, A_iso, paso_iso, …, estado_iso, …, f_x, A_x, paso_x, …,
  estado_x, …, dA_pico, df_rel`; 10 filas). Curvas isótropas: el origen de cada caso está en `anisotropo/aniso.py` `CASOS`
  (l. 29): mm_pe → `ampliacion/corridas/P4_mm_pe_e1`; wm_polimida → `P4_wm_polimida_e1`; conectada WM → `campana/M4`; cerrada,
  dead_end y mixta WM → `wm_cerrada/corridas/W_<morf>_e1`; sus zooms isótropos están en las carpetas `Z_*` de esos lugares.
  Curvas anisótropas: `anisotropo/corridas/<caso>_x` (barrido) y `<caso>_x_<ventana>` (zooms). Ojo: en anisotropo/corridas el
  CSV puede estar directamente en la carpeta (sin `corrida/`; ver ANI-16). Cifras: ANI-3 a ANI-10 y ANI-18.
  **Decidido por el usuario (2026-11-17): 5 + 5.** `fig_p14a` = mm_pe 522, wm_polimida 640, conectada WM 197 y 830, cerrada WM 407;
  `fig_p14b` = cerrada WM 955, dead_end WM 713, mixta WM 197, 713 y 830. Cada una 16.5 × 7.5 cm, 5 paneles de curvas iso y x.
- **VEL** (1.8): `regresion/validacion_elastica/etapa3_resumen.csv` (34 filas; columnas `caso, geometria, material,
  intercambiar, rigido, …, B2, B2_cociente_min, …, max_dR, max_dA, …`). Barras en eje log de `max_dR` y `max_dA` por material
  (EPDM, silicona, corcho), λ, μ correctos frente a λ↔μ (`caso` con sufijo `_inter`); quizá un segundo panel con `B2` (losa y
  columnas). Cifras: VEL-A-*, VEL-B-* (B2 3.1e-11 … 2.71).
- **T3b** (1.9): `resultados_regenerados/2026-11-12/<caso>/resultados_tarea3*.csv` (columnas `A [-]`, `A_inf [-]`, `A_sup [-]`,
  `R_abs [-]`, `R_abs_inf [-]`, `R_abs_sup [-]`); 6 casos: tarea3_rapido y tarea3_materiales_{EPDM, silicona,
  poliuretano_elastomero, corcho, resina_epoxi}. Las figuras automáticas que ya existen son `tarea3_absorcion_columnas*.png`.
  Cifras: filas T3-* del índice (T3-<caso>-A, -Aa, -cS).
- **Etapa 2**: completar `FIGURAS.md` (qué no se hizo: P5; F2 de §5.3 no se pidió porque «una tabla basta»), comprobar que
  `git diff --name-status origin/main` solo agrega archivos en `figuras/`, y consultar antes de tocar `INDICE_TESIS.md`.

## Cierre de la etapa 1 (2026-11-17)

- 9 figuras hechas (pasos 1.1 a 1.9), cada una con script, PNG 300 dpi, PDF y ficha en `FIGURAS.md`; cada script comprueba sus
  cifras contra el índice (o, donde el índice no tiene fila, contra `tabla_picos.csv`, `eta_p_resumen.csv` o `INFORME.md`).
- Reproducibilidad: los 9 scripts corridos de nuevo en bucle (comando de `FIGURAS.md`): 14 s, sin fallos, y los 18 archivos de
  salida idénticos byte a byte (`git status` limpio).
- `git diff --name-status origin/main`: solo archivos agregados en `figuras/`.
- Tiempo real de la etapa 1 ≈ 101 min frente a ≈ 103 estimados (dentro del 50 %). Acumulado del prompt ≈ 129 min.
- Decisiones del usuario durante la etapa: P5 no se dibuja (obsoleto por D2); P14 en 5 + 5 con la cerrada 955 Hz en P14b.
  Decisión de presentación mía, informada: en los picos de 713 Hz de P14b se dibujan solo las muestras (pico más angosto que
  el paso más fino).
- Siguiente: etapa 2 (~15 min): completar `FIGURAS.md` (lo que no se hizo y por qué; tabla de resumen) y CONSULTA antes de
  tocar `INDICE_TESIS.md`.

## Cierre de la etapa 2 (2026-11-17)

- `FIGURAS.md` completo (resumen, 9 fichas, lo que no se hizo y por qué). `PROPUESTA_INDICE.md` aplicada solo en la §5.3 de
  `INDICE_TESIS.md` (l. 426–445), con permiso explícito del usuario; la tabla generada de la §3 no se tocó.
- Verificación: `indice_verificar.py` antes y después da la misma salida (259 filas; COINCIDE 256, COINCIDE_COTA_SUP 1,
  DISCREPA 1, SIN_ORIGEN 1) y `indice_verificar_salida.txt` no cambia.
- `git diff --name-status origin/main`: archivos agregados en `figuras/` y una sola modificación, `INDICE_TESIS.md` §5.3.
- Tiempo real de la etapa 2 ≈ 15 min frente a ≈ 15 estimados. Total del prompt ≈ 2 h 24 min frente a ≈ 2 h 30 min estimadas.
