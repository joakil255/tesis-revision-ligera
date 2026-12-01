# Hoja de ruta: índice de afirmaciones citables de la tesis (`INDICE_TESIS.md`)

Rama `indice-tesis`, creada desde `origin/main` 2773825 (merge de la PR 38, P14) el 2026-11-16.
Este archivo es el punto de retorno si la sesión se reinicia: estado de cada paso, decisiones y notas.

## 0. Entorno y máquina (medido al empezar)

- Máquina: 4 núcleos (`nproc`), 15 GB de memoria (`free -g`), sin otra carga. Es la misma clase de máquina que P7, WM y P14
  (4 núcleos, 15 GB); los tiempos de referencia del prompt valen sin ajuste. De todos modos, este prompt no corre FEM.
- Entorno: el contenedor era nuevo y no tenía el entorno. Se creó con micromamba desde `regresion/entorno_explicito.txt`
  en `/tmp/claude-0/mm/envs/fx_desde_yml` (16 s, igual que lo medido en `tarea_5/HOJA_DE_RUTA_REFACTOR.md` l. 212).
  `regresion/verificar_entorno.py` → **ENTORNO OK** (244 paquetes, hash 9e7c0b9d…4cd0, código 0).
- Python a usar: `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`.

## 1. Qué no cuadra con el prompt (para confirmar)

1. `INFORME_IMPACTO.md` no está en `tarea_3/resultados_regenerados/` sino en `resultados_regenerados/INFORME_IMPACTO.md`
   (raíz del repo). Se usa esa ruta.
2. `RESULTADOS.md` §7 (l. 248–263) ya marca P5, P7 (y P14) como **hecho**; la única fila sin tachar es **P4**, que dice "fuera
   del alcance elegido", aunque `ampliacion/RESULTADOS_AMPLIACION.md` §5.1 y §5.3 hicieron P4 a escala 0.05 y 1. Es decir, la
   fila desactualizada es P4, no P5 ni P7.
3. Existe `anisotropo/RESULTADOS_ANISO.md` (P14, 170 líneas), que el CONTEXTO no menciona. Propongo incluirlo: cambia la lectura
   de las alturas de pico a escala 1 (8 de 10 picos NO PASA el 0.03).
4. La sesión trae asignada la rama `claude/dreamy-dirac-bl11ex`; el prompt pide `indice-tesis`. Uso `indice-tesis` (pedido
   explícito del prompt) y hago push solo ahí.

## 2. Tamaño del material (medido con grep, sin leer enteros)

| Documento | Líneas | Filas de tabla | Cifras con decimales |
|---|---|---|---|
| `RESULTADOS.md` | 282 | 87 | 515 |
| `cierre/RESULTADOS_CIERRE.md` | 103 | 36 | 210 |
| `cierre/RESULTADOS_CIERRE2.md` | 45 | 14 | 86 |
| `diseno_p8/INFORME_P8_P9.md` | 86 | 15 | 62 |
| `ampliacion/RESULTADOS_AMPLIACION.md` | 117 | 36 | 285 |
| `p7/RESULTADOS_P7.md` | 106 | 10 | 98 |
| `wm_cerrada/RESULTADOS_WM.md` | 169 | 53 | 306 |
| `anisotropo/RESULTADOS_ANISO.md` (no pedido) | 170 | 42 | 249 |
| `resultados_regenerados/INFORME_IMPACTO.md` (tarea_3) | 66 | 40 | 123 |
| `regresion/validacion_elastica/INFORME.md` (tarea_3) | 153 | 50 | 179 |

Son ≈ 2100 cifras. Un índice de todas no sería un índice. Propuesta: solo las **afirmaciones citables** (las que la tesis
escribiría como resultado): el resumen (§1) de cada documento y las cifras de sus tablas principales que lo respaldan.
Estimación: **≈ 80–110 filas** (≈ 55–70 de tarea_5, ≈ 25–40 de tarea_3 y validación elástica).

Los CSV y logs de origen están rastreados en git (`resumen_casos.csv`, `ampliacion/resumen_ampliacion.csv`,
`anisotropo/resumen_aniso.csv`, `wm_cerrada/eta_p_resumen.csv`, `diseno_p8/*.csv`, `cierre/*.txt`, `p7/corridas/*`, etc.).

## 3. Cómo verifica `indice_verificar.py` (propuesta)

- Las filas del índice viven en una tabla de datos dentro del propio script (o un CSV junto a él; ver consulta (d)) con: id,
  cifra escrita, documento y ancla (texto corto que la ubica), archivo de origen y cómo leer la cifra (columna + filtro, o
  expresión regular sobre el log), y número de decimales escritos.
- Dos comprobaciones por fila:
  1. **Texto**: la cifra, tal como está escrita, aparece en el documento cerca del ancla (detecta que el índice copió mal).
  2. **Origen**: la cifra leída del CSV o log, redondeada a los decimales escritos, es igual a la escrita (detecta que el
     documento no coincide con los datos). Las operaciones permitidas son de posproceso (máximo, media, ancho a media altura
     sobre un CSV ya guardado), nunca FEM.
- Salida: `indice_verificar_salida.txt` (resumen: n coinciden, n discrepan, n sin origen verificable) y la lista de
  discrepancias. No corrige nada.
- Uso de `regresion/comparar.py` y `verificar_paso_t5.sh`: este prompt no toca scripts del modelo ni referencias, así que la
  regresión no aplica en sentido estricto. Propongo como evidencia de "no cambió nada": `git diff --stat origin/main` con solo
  archivos nuevos (criterio de aceptación) y correr `indice_verificar.py` dos veces con salida idéntica.

## 4. Etapas, pasos, tiempos y riesgos

Etapa 0 (lectura y consulta): estimación de partida ~25 min; real hasta aquí ≈ 15 min.

| Paso | Qué | Estimación | Fuente de la estimación |
|---|---|---|---|
| 0.1 | Rama `indice-tesis`, entorno y esta hoja de ruta | ~10 min | prompt; entorno medido en 16 s |
| 0.2 | Consulta de alcance, columnas, históricos, formato y granularidad | ~5 min + tu respuesta | — |

Etapa 1 (extracción y verificación): partida ~50 min; **ajustada a ~75–90 min** porque son ≈ 100 filas en 10 documentos y
cada una exige ubicar su CSV o log de origen (no es un cálculo largo; es lectura dirigida).

| Paso | Qué | Estimación |
|---|---|---|
| 1.1 | Esqueleto de `indice_verificar.py` (lectura de CSV/log, redondeo, comprobación de texto) + filas de `RESULTADOS.md` §1, §4, §5 | ~25 min |
| 1.2 | Filas de cierre, cierre 2, P8/P9 | ~15 min |
| 1.3 | Filas de ampliación, WM, P7 (y P14 si se incluye) | ~20 min |
| 1.4 | Filas de tarea_3 (`INFORME_IMPACTO.md`) y validación elástica | ~15 min |
| 1.5 | Corrida del script, `INDICE_TESIS.md` (tabla) y lista de discrepancias → consulta | ~10 min |

Etapa 2 (contradicciones y huecos): ~25 min (sección con (i) a (iv); los históricos de la consulta (c) entran en (ii)).

Etapa 3 (cierre): ~20 min (texto propuesto para `RESULTADOS.md` §7 u otros, solo mostrado; nada se edita sin aprobación).

**Total del prompt: ≈ 2 h 15 min a 2 h 30 min de trabajo** (sin FEM; ninguna actividad individual pasa de 10 min de
cómputo: el script tarda segundos).

Riesgos:
- **Contexto** (el principal). 10 documentos y ≈ 100 orígenes. Mitigación: leer por rangos, anotar aquí el origen de cada
  fila al encontrarlo, y cortar sesión al final de la Etapa 1 si el contexto pasa del 60 %. Es probable que haga falta un
  traspaso entre la Etapa 1 y la 2.
- Cifras sin origen tabular (p. ej. anchos a media altura o "≥" calculados en un script de análisis cuyo resultado solo está
  en el `.md`): se marcan "sin origen verificable" en lugar de inventar un origen; si son muchas, consulto.
- Redondeos: el documento puede redondear distinto (0.9543 frente a 0.95427): la comparación es al número de decimales
  escrito; los casos dudosos (cota "≥") se comparan contra el valor del CSV sin redondear hacia arriba.

## 5. Lista de tareas (estado)

- [x] 0.1 Rama, entorno, hoja de ruta
- [x] 0.2 Consulta respondida (2026-11-16)
- [ ] Confirmación para abrir la Etapa 1
- [x] 1.1 Script y filas de RESULTADOS.md §1, §4, §5.1, §5.2 + cierre (P2c, P6, C, B, E): 93 filas, 92 COINCIDE, 1 DISCREPA
- [x] 1.2 P8/P9 (F5 3/3 histórico verificado en sus dos versiones) y RESULTADOS.md §5.3–§5.5: 120 filas, 119 COINCIDE, 1 DISCREPA
- [x] 1.3 Ampliación, WM, P7, P14: 189 filas, 187 COINCIDE + 1 COINCIDE_COTA_SUP, 1 DISCREPA (la de 1.1)
- [x] 1.4 tarea_3 (INFORME_IMPACTO) y validación elástica: 259 filas; 256 COINCIDE + 1 COTA_SUP, 1 DISCREPA, 1 SIN_ORIGEN
- [x] 1.5 INDICE_TESIS.md (§1–§4) con la tabla generada (259 filas, 38 históricas) y la lista de discrepancias
- [x] Consulta de cierre de la Etapa 1 (2026-11-16): MX91 → el valor correcto es 0.082, solo en el índice; VEL-C-1 queda SIN_ORIGEN; abrir la Etapa 2
- [x] 2.1 INDICE_TESIS.md §5: (i) 7 contradicciones de texto (C1–C7), (ii) tabla generada de 38 superadas, (iii) 9 resultados sin figura de resumen, (iv) 12 límites
- [x] 3.1 Propuestas E3-1 a E3-4 (§9) aprobadas y aplicadas (2026-11-16): RESULTADOS.md l. 148, 152, 178, 255; RESULTADOS_AMPLIACION.md l. 81–83

## 6. Decisiones del usuario (consulta 0.2, 2026-11-16)

- (a) Alcance: tarea_5 (fase 3 completa) + P14 (`anisotropo/`) + tarea_3 (`resultados_regenerados/INFORME_IMPACTO.md` y
  `regresion/validacion_elastica/INFORME.md`). ≈ 100 filas.
- (b) Las 12 columnas propuestas; filas = solo afirmaciones citables (§1 de cada documento + cifras de tabla que lo respaldan).
- (c) Cifras históricas superadas: se marcan con estado "superada por X" y el script verifica la vieja y la nueva contra su
  origen cuando la vieja tiene archivo.
- (d) Datos de cada fila: lista dentro de `indice_verificar.py` (archivos nuevos: `INDICE_TESIS.md`, `indice_verificar.py`,
  `indice_verificar_salida.txt`).

## 7. Notas para retomar

- Cifras históricas localizadas: F5 3/3 3.20→2.90 y 1.343→1.22 en `diseno_p8/INFORME_P8_P9.md` l. 63–68; M6 0.687 frente a
  0.893 en `p7/RESULTADOS_P7.md` l. 73; 692 Hz obsoletos en `wm_cerrada/RESULTADOS_WM.md` l. 10 y `wm_cerrada/PROPUESTA_TEXTO.md`.
- `RESULTADOS.md`: §1 l. 7–27, §4 l. 96–116, §5 l. 117–229, §7 l. 248–267.

- Orígenes (paso 1.1): CSV por caso en `campana/<caso>/corrida/resultados_*.csv` y `cierre/campana/<caso>/corrida/`; F2 en
  la línea `[F2]` de cada `corrida.log`; F1/F3/F5 en `resumen_casos.csv` (F5 es texto "0.134 AVISO"); E1 y E1z en
  `tarea_5/resultados_fase2/` (columna `f_Hz`). Media sin pico: |f − f_max| > 15 Hz (`resumen_casos.py` l. 176).
- Hallazgos 1.1: (1) T5-R51-MX91, doble redondeo 0.08247 → 0.0825 → "0.083" (directo: 0.082). (2) `resumen_casos.csv`
  conserva F5 3/3 = 3.2 en M6, M7, M8 (valor anterior a P9).
- Paso 1.2: 1.22 (Z6/Z7 con código actual) no está impreso en ningún registro: se deriva 1.3434 × 2.89856/3.19858 = 1.217
  (op `escala`). `ESCALA.md` l. 37 escribe 1.34 (redondeo de 1.3434), `INFORME_P8_P9.md` 1.343: no es contradicción.

## 8. Traspaso a una sesión nueva (escrito al cerrar el paso 1.2, contexto ≈ 60 %)

(Superado: el usuario pidió seguir en la misma sesión.) Estado: Etapa 1 en curso; hechos 1.1 y 1.2 (commits en `indice-tesis`). Falta 1.3, 1.4 y 1.5; luego las Etapas 2 y 3.

Cómo seguir (sin releer lo hecho):
1. Entorno: si `/tmp/claude-0/mm/envs/fx_desde_yml` no existe, recrearlo con los comandos de
   `tarea_5/HOJA_DE_RUTA_REFACTOR.md` l. 212–217 (≈ 16 s) y correr `regresion/verificar_entorno.py` (debe dar ENTORNO OK).
2. Corrida: `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/indice_verificar.py` (segundos);
   escribe `indice_verificar_salida.txt`. Con `--tabla` reescribe la tabla entre los marcadores
   `<!-- TABLA GENERADA: INICIO -->` y `<!-- TABLA GENERADA: FIN -->` de `INDICE_TESIS.md` (crear antes el archivo con
   esos marcadores en el paso 1.5).
3. Agregar filas: con `fila(id, afirmacion, cifra, unidad, doc, seccion, ancla, origen, etiqueta=, resuelto=, validacion=,
   limite=, figura=, estado=, sin_origen=, tambien=[(doc, ancla), ...])`, insertadas antes del separador que precede a
   `def verificar():` (se hizo con un bloque en el scratchpad y un `python3` que inserta en `s.rindex('\n# ----', 0, i)`).
   La cifra va tal como está escrita (`'≥'` no, solo el número; `'1.5 %'`, `'2.047e-4'` sí). El ancla es un trozo de texto
   de la **misma línea** que la cifra.
4. Operaciones de origen disponibles: `('max'|'fmax'|'media', csv, {'fmin','fmax'})`, `('media_sin_pico', csv)`,
   `('celda', csv, col_fila, valor, col)` (toma el primer número si la celda es texto), `('max_filas', csv, col, [valores], col)`,
   `('maxabs_dif', csv_a, csv_b)`, `('regex', archivo, patron)` (último match), `('pct', a, b)` = 100(b − a)/a,
   `('factor', a, b)` = b/a, `('escala', a, num, den)` = a·num/den. Helpers: `caso(nombre, carpeta)` da el CSV
   `resultados_*.csv` de `<carpeta>/<nombre>/corrida/`; `log_caso(nombre, carpeta)`. Carpeta por defecto `campana/`;
   cierre: `C2 = f'{F3}/cierre/campana'`.
5. Pasos que faltan, con lo que se sabe:
   - 1.3 (~20 min): `ampliacion/RESULTADOS_AMPLIACION.md` (§1 l. 8–17, §5 l. 43–90; resumen en `resumen_ampliacion.csv`,
     corridas en `ampliacion/corridas/`); `wm_cerrada/RESULTADOS_WM.md` (§1 l. 5–13, §7 l. 74–135; `eta_p_resumen.csv`);
     cerrada WM 0.7163 (407.00 Hz) y 0.9665 (955.25 Hz), dead_end/mixta 713 Hz cotas ≥ 0.9242 y ≥ 0.9776; los 692 Hz de la
     ampliación son **históricos** (superados por D2, ver `wm_cerrada/PROPUESTA_TEXTO.md`); `p7/RESULTADOS_P7.md` (§1 l. 9–19,
     §3 l. 36–57, §4 l. 58–75; corridas en `p7/corridas/`): |ΔA| ≤ 0.006, |Δf_pico| ≤ 0.13 %, |ΔA_pico| ≤ 0.004 (PASA);
     |ΔA_pico| 0.042 (M6) y 0.047 (M9) NO PASA; M6 0.687 con 100 f frente a 0.893 con zoom (l. 73) es **histórica**;
     `anisotropo/RESULTADOS_ANISO.md` (§1 l. 7–24, §4 l. 62–118; `resumen_aniso.csv`, `tabla_picos.csv`, `tabla_100f.csv`):
     cerrada WM 955 Hz 0.967 → 0.753; eta_p = 0.001: |ΔA_pico| = 0.0006, |Δf| = 0.008 %.
   - 1.4 (~15 min): `resultados_regenerados/INFORME_IMPACTO.md` (66 l.; R y A l. 5–15, sensibilidad l. 16–49: las cifras
     "antes" son **históricas**); `regresion/validacion_elastica/INFORME.md` (§1 l. 5–16, §3 l. 30–86). Buscar con grep sus
     CSV/logs de origen (no leer enteros).
   - 1.5 (~10 min): crear `INDICE_TESIS.md` (introducción, cómo leer, columnas, marcadores de la tabla), correr con
     `--tabla`, listar discrepancias y **consultar** al usuario cada una antes de decidir cuál es la correcta.
6. Reglas que siguen vigentes: solo archivos nuevos (INDICE_TESIS.md, indice_verificar.py, su salida y esta hoja de ruta);
   no editar documentos existentes sin aprobación; cerrar la Etapa 1 con push, informe y espera de confirmación.

Hallazgos hasta aquí (para la consulta de 1.5): (1) T5-R51-MX91, `RESULTADOS.md` l. 129 escribe 0.083 y el CSV de M3 da
0.08247 (doble redondeo vía 0.0825 de `analisis_etapa5.txt`). (2) `resumen_casos.csv` conserva F5 3/3 = 3.2 (M6, M7, M8) y
1.34 (Z6, Z7), anteriores a P9; ya marcados como históricos. (3) `RESULTADOS.md` §7 l. 255: P4 sigue como "fuera del
alcance" aunque la ampliación lo hizo (para la Etapa 3).

Prompt de traspaso sugerido para la sesión nueva:
> Retoma el prompt del índice de la tesis en la rama `indice-tesis` (repo joakil255/C-digos_tesis). Lee solo
> `tarea_5/resultados_fase3/HOJA_DE_RUTA_INDICE.md` §5, §6 y §8 y sigue desde el paso 1.3 con las mismas REGLAS DE TRABAJO
> del prompt original (las pego abajo). No releas lo ya verificado.
- Paso 1.3: el 0.687 de P7 (l. 73) es el pico **interpolado** de la rejilla de 100 f (`B_M6_x/comparacion_x_vs_iso.json`,
  `A_pico_a` = 0.6874 a 355.6 Hz); el máximo de la rejilla es 0.6832. No es discrepancia, pero conviene decirlo en el índice.
  Las corridas de `p7/` y `anisotropo/` guardan el CSV en la carpeta del caso (sin `corrida/`). Nuevas operaciones: `json`,
  `celda2`, `max_col`, `max_filas_json`, `max_de`, `min_de`, `abs`, `por`, `dif`; cota superior con `sup=True`.
- Paso 1.4: el "antiguo" de `tarea3_rapido` se lee con `git show 7108232^:regresion/referencias/tarea_3/tarea3_rapido/resultados_tarea3.csv`
  (ruta `git:<commit>:<ruta>` en el script), como hace `regresion/informe_impacto.py`. Las columnas de sensibilidad llevan
  " [-]" en el nombre. VEL-C-1 (error relativo 23 del control de C) no tiene log rastreado: SIN_ORIGEN.
- Paso 1.5: dos corridas seguidas dan `indice_verificar_salida.txt` e `INDICE_TESIS.md` idénticos (cmp); el script tarda 0.5 s.
  `git diff --name-only --diff-filter=MDR origin/main` = 0 archivos: solo hay archivos nuevos.
- Tiempos de la Etapa 1: 1.1 ~30 (est. 25), 1.2 ~15 (15), 1.3 ~30 (20), 1.4 ~20 (20, ajustada), 1.5 ~10 (10): ≈ 105 min frente
  a 75–90 estimados (+17 a +40 %, por debajo del 50 %). Sin cambio en las estimaciones de las Etapas 2 (~25) y 3 (~20).
- Etapa 2: la columna «figura» se rellena sola con `campana/<caso>/figura_R_A_<caso>.png` cuando el origen es un caso de la
  campaña (22 filas). Las cifras escritas a mano en la §5 remiten a ids; 3 sin fila, marcadas «(sin fila)». Tiempo ≈ 25 min
  (est. 25).

## 9. Etapa 3: texto propuesto (APLICADO con aprobación del usuario, 2026-11-16: «Aplicar las 4»)

Cada propuesta cambia solo la línea citada y conserva la cifra anterior; agrega la vigente y de dónde sale. Ninguna cambia un
resultado numérico: todas las cifras nuevas ya están en otro documento y verificadas en el índice (id entre corchetes).
Aplicar cualquiera rompe el criterio de aceptación «git diff solo agrega archivos nuevos».

**E3-1 (C3) `RESULTADOS.md` l. 255, fila P4 de §7.** Hoy:
> | P4 | Películas `mm_pe`, `pet_6um`, `elastomero_10um` y `wm_polimida` en la celda JFM a escala 1 | fuera del alcance elegido (opción d reducida) | ≈ 5–15 min cada una |

Propuesta:
> | ~~P4~~ **hecho** | Películas `mm_pe`, `pet_6um`, `elastomero_10um` y `wm_polimida` en la celda JFM a escala 1 | hecho en la ampliación (`ampliacion/RESULTADOS_AMPLIACION.md` §5.1 y §5.3): a escala 0.05 las películas no importan (A = 0.3275–0.3279 a 700 Hz, como con película rígida); a escala 1 (F5 en AVISO) mm_pe 0.7900 (522.50 Hz) y wm_polimida 0.7279 (642.65 Hz), resueltos; pet_6um ≥ 0.2828 (cota) y elastomero_10um 0.0101 [SUPUESTO: sin paper] | ≈ 5–15 min cada una |

[AMP-1, AMP-2, AMP-4 a AMP-9]

**E3-2 (C1) `RESULTADOS.md` §5.2, l. 148 y l. 152.** Hoy: «con máximo ≥ 0.77 (cota, paso 0.05 Hz)» y «con máximo ≥ 0.93 (cota,
paso 0.05 Hz)». Propuesta:
> l. 148: «con máximo ≥ 0.77 con paso de 0.05 Hz (cota); resuelto a 0.002 Hz: 0.8821 a 890.718 Hz (§5.1)»
> l. 152: «con máximo ≥ 0.93 con paso de 0.05 Hz (cota); resuelto a 0.002 Hz: 0.9543 a 890.558 Hz (§5.1)»

[T5-R51-MX0002, T5-R51-MXf, T5-R51-DE0002, T5-R51-DEf]

**E3-3 (C2) `RESULTADOS.md` §5.3, l. 178.** Hoy: «Su pico de absorción es ≥ 0.470 a 197 Hz (cota: 2 frecuencias sobre la mitad
del máximo con paso de 1 Hz).» Propuesta: agregar al final de la frase
> «Con paso de 0.25 Hz la cota sube a ≥ 0.6872 a 196.75 Hz y sigue sin resolver (`ampliacion/RESULTADOS_AMPLIACION.md` l. 89, `anisotropo/RESULTADOS_ANISO.md` §4.1).»

[ANI-18]

**E3-4 (C6) `ampliacion/RESULTADOS_AMPLIACION.md` l. 81–83.** Hoy las filas del pico de 692 Hz no llevan marca en la línea
(solo el aviso de l. 6). Propuesta: añadir al final de la última celda de l. 81 y l. 82 « **[OBSOLETO por D2]**», y al final
de l. 83:
> « **[OBSOLETO por D2: con l_DE = 15 mm el pico pasa a 713 Hz, ≥ 0.9242 (dead_end) y ≥ 0.9776 (mixta); ver `../wm_cerrada/RESULTADOS_WM.md` §7.1]**»

[WM-4, WM-6]

Si se aplican: después se regenera `INDICE_TESIS.md` (`--tabla`: cambian números de línea), se actualizan C1, C2, C3 y C6 de
§5.1 a «corregido (Etapa 3)» y se confirma que el verificador sigue sin discrepancias nuevas.
- Etapa 3: ediciones aplicadas tal cual §9 (`git diff --stat` frente a main: RESULTADOS.md 4 líneas, RESULTADOS_AMPLIACION.md 3
  líneas). El criterio «git diff solo agrega archivos nuevos» queda roto **con aprobación explícita del usuario**; el resto del
  diff son archivos nuevos. Las cifras agregadas se verifican por script (16 comprobaciones `tambien`, todas TEXTO_OK).
  Regresión de tarea_1–5: no aplica (no cambió ningún script del modelo ni referencia). Tiempo ≈ 20 min (est. 20).
- Total del prompt ≈ 2 h 50 frente a 2 h 15–2 h 30 estimadas (+13 a +26 %).
