# Hoja de ruta: PROMPT Y, dejar el repo citable desde la tesis (empaquetado)

Estado: **APROBADA por el usuario el 2026-11-22**, con regresión `verificar_paso_t5.sh` (~5 min) también al cerrar las etapas 1, 2 y 3 (+~15 min; acumulado ~3 h 25 min).

## Arranque (ya hecho, sin editar el repo)

- Máquina: `nproc` = 4, `free -g` = 15 GB. Es la misma clase de máquina en que se midieron las referencias (4 CPU), así que la tabla de tiempos de referencia se usa sin ajuste.
- Repo: rama de la sesión `claude/modest-rubin-2u4rvk` en `d53f98f` (= `origin/main`, merge de la PR #42), `git status` limpio.
- Entorno: el contenedor venía sin él. Se recreó con micromamba 2.3.0 (`/tmp/claude-0/mm/bin`) en `/tmp/claude-0/mm/envs/fx_desde_yml` a partir de `regresion/entorno_explicito.txt`, en **22 s** (estimado 1 a 2 min, según la medición de 15 s de `regresion/HOJA_DE_RUTA_REGENERAR.md`). `verificar_entorno.py` dio `ENTORNO OK`, con hash 9e7c0b9d… y 244 paquetes. Python de trabajo: `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python` (lo llamo `$P` en adelante). Si el contenedor se reinicia, se repite el mismo `micromamba create`.

## Decisión previa (antes del paso 0.1)

- **D-rama.** El prompt pide la rama `empaquetado-tesis`, pero este entorno solo autoriza empujar a `claude/modest-rubin-2u4rvk`, y empujar a otra rama podría ser rechazado. Opciones:
  - (1, recomendada) trabajar y empujar en `claude/modest-rubin-2u4rvk`, que nace de `main` actualizado (`d53f98f`), y titular la PR "empaquetado-tesis";
  - (2) crear `empaquetado-tesis` e intentar empujarla; si el empuje falla, se vuelve a la opción 1.

## Etapas y pasos (un paso = un commit; al cerrar cada etapa: push, informe y espera)

Las estimaciones de esta tabla son del trabajo del agente (leer, escribir y revisar). No existe una referencia en `meta.json` para trabajo de documentación; las que salen de mediciones se indican aparte.

| Etapa | Paso | Qué | Estimación | Commit |
|---|---|---|---|---|
| 0 | 0.1 | main = d53f98f, status limpio, `git diff b509de5..HEAD` sin cambios en tarea_1–4, comun/, regresion/ ni tarea_5/*.py | ~3 min | no (solo informe) |
| 0 | 0.2 | Ramas remotas con commits fuera de main; `git log` de `origin/serene` y `origin/claude/serene-faraday-xe25yo` | ~3 min | no |
| 0 | 0.3 | Tamaño de `anisotropo2/corridas` y n.º de archivos `/cache/` versionados | ~1 min | no |
| 0 | 0.4 | Lectura por rangos: INDICE §§1, 2 y 5; RESULTADOS_ANISO(2); tabla_picos(2).csv; FIGURAS.md; README; papers/README | ~10 min | no |
| 0 | C0 | CONSULTA 0: licencia, autor y ORCID, nombre del tag, profesor guía | (espera) | 1 commit: hoja de ruta con las respuestas |
| 1 | 1.1 | `tabla_forma_x.py`, que lee P14, P15 y los json de P7 (B_M6_x_zoom, B_M9_x_zoom) y escribe `TABLA_FORMA_X.csv` y `.md` con las columnas de 1.2 y la regla de 1.3; falla si contradice ANI2-1 a ANI2-14 | ~25 min | sí |
| 1 | 1.4 | Cabecera de `TABLA_FORMA_X.md` (forma x, D3 [SUPUESTO], F5 en AVISO, criterio de "resuelto", comandos de origen) | ~10 min | sí |
| 2 | 2.1 | Regenerar `fig_p14b`: panel (a) entre 941 y 956 Hz con datos de anisotropo2/corridas, marcadores contra tabla_picos2.csv (5e-6) y citas ANI2-9 a ANI2-11 | ~20 min (+ ~1 min de render) | sí |
| 2 | 2.2 | `fig_p15` nueva, 16.5 cm, paneles (a), (b) y (c); citas ANI2-1 a ANI2-6 y ANI2-13 | ~30 min (+ ~1 min de render) | sí |
| 2 | 2.3 | `FIGURAS.md`: tabla, procedencia, cifras, nota del cambio de fig_p14b(a) y nota de la fuente | ~10 min | sí |
| 3 | 3.1 | `PUBLICAR_TESIS.md`: tags y `git archive` sin papers/, probado en local con su tamaño real | ~15 min | sí |
| 3 | 3.2 | `CITATION.cff` (cff-version 1.2.0) solo con los datos de C0 | ~5 min | sí |
| 3 | 3.3 | `README_PROPUESTA.md` (cuatro secciones nuevas sobre el README actual; se corrige y se anota lo desactualizado) | ~15 min | sí |
| 4 | 4.1 | Propuesta de filas FX-n para INDICE_TESIS.md (archivo de propuesta) y `indice_verificar.py --tabla` | ~15 min | sí |
| 4 | 4.2 | `PROPUESTA_TEXTO_EMPAQUETADO.md` (párrafo de cabecera de RESULTADOS.md) | ~10 min | sí |
| 4 | C3 | CONSULTA 3: diff de README, INDICE y RESULTADOS; ¿aplicar todo, solo algunos o nada? | (espera) | sí, si se aplica algo |
| 4 | 4.3 | Comprobaciones finales (salida pegada) | ~10 min | no |
| 4 | 4.4 | Informe final en esta hoja de ruta y apertura de la PR (sin mergear) | ~10 min | sí |

**Totales aproximados.** Etapa 0: ~17 min; etapa 1: ~35 min; etapa 2: ~60 min; etapa 3: ~35 min; etapa 4: ~45 min (más las comprobaciones). **Acumulado del prompt: ~3 h 10 min** de trabajo, sin contar las esperas. Ninguna actividad aislada supera 10 min de cómputo. No hay FEM.

## Verificación (regla 8) y propuesta para el usuario

Este prompt no cambia código de cálculo, así que la regresión numérica no puede cambiar. Propuesta:
- **En cada paso:** `git diff --stat origin/main -- tarea_1 tarea_2 tarea_3 tarea_4 comun regresion 'tarea_5/*.py' tarea_5/resultados_fase3/p7/tubo_anisotropo.py tarea_5/resultados_fase3/anisotropo/aniso.py tarea_5/resultados_fase3/anisotropo2/aniso2.py` vacío, más las comprobaciones propias del paso (las afirmaciones del script de la tabla, los marcadores de las figuras y `indice_verificar.py`).
- **Una sola vez, en 4.3:** `bash regresion/verificar_paso_t5.sh empaquetado` (C1–C10 con caché fija, **~5 min** según la tabla de referencia) y `regresion/comparar.py` de tarea_1 (**~27 s**), como evidencia de que el código sigue reproduciendo las referencias. Se corre en segundo plano y no al mismo tiempo que otra cadena pesada.

## Riesgos

1. **Rama** (D-rama, arriba).
2. **Contexto.** El prompt es largo: ocho documentos de lectura, dos figuras y cuatro documentos nuevos. Si el contexto llega al 60–70 %, probablemente hacia el final de la etapa 2 o en la etapa 3, cierro el paso en curso, dejo esta hoja al día, empujo y aviso para abrir una sesión nueva con un prompt de traspaso.
3. **Datos de fig_p14b(a).** Si `anisotropo2/corridas` no tiene la banda entre 941 y 956 Hz para ambas formas, no se puede hacer sin FEM: paro y consulto.
4. **Inconsistencias.** Si `tabla_forma_x.py` encuentra un valor de P14 o P7 que contradice ANI2-1 a ANI2-14 y no está marcado como histórico, falla a propósito: paro y consulto, sin tocar cifras.
5. **CITATION.cff.** No hay validador instalado (`cffconvert` sería una dependencia nueva). Propongo validar el YAML con el Python del entorno (que se pueda leer, que tenga los campos obligatorios y que `cff-version` sea 1.2.0) y dejar escrito que no se usó `cffconvert`.
6. **`git archive` con exclusión de papers/.** Lo pruebo en local con un tag temporal **solo local** que borro al terminar, o directamente con el commit sin tag (preferible, para no crear tags). Doy el tamaño real.
7. **Documentos aprobados** (README.md, INDICE_TESIS.md, RESULTADOS.md): solo se proponen, y se aplica lo que se decida en C3.
8. **Fuente.** Aquí se renderiza con Liberation Serif; Times New Roman queda del lado del usuario (`FIGURAS_FUENTE="Times New Roman"`).

## Estado de los pasos (se actualiza después de cada paso)

- [x] D-rama: opción 1, se trabaja en `claude/modest-rubin-2u4rvk` (decisión del usuario)
- [x] 0.1 · [x] 0.2 · [x] 0.3 · [x] 0.4 · [x] C0
- [x] 1.1 (`4c565f0`) · [x] 1.4 (`9bf987b`) · [x] regresión de la etapa 1 (C1–C10 PASA, 316 s)
- [x] 2.1 (`9f702f7`) · [x] 2.2 (`f6ec6a0`) · [x] 2.3 (`5bb7e23`) · [x] regresión de la etapa 2 (C1–C10 PASA, 328 s)
- [x] 3.1 (`26580e7`) · [x] 3.2 (`b001111`) · [x] 3.3 (`df3f890`) · [x] regresión de la etapa 3 (C1–C10 PASA, 326 s)
- [x] 4.1 (`fda5236`) · [x] 4.2 (`08c5c5f`) · [x] C3 · [x] 4.3 · [x] 4.4

## Notas para retomar

### CONSULTA 0 (respuestas del usuario, 2026-11-22)
- (a) Licencia: **sin licencia** (todos los derechos reservados): no se crea LICENSE y CITATION.cff no lleva `license`.
- (b) Autor: **Joaquín Ignacio Tapia Maldonado** (given-names "Joaquín Ignacio", family-names "Tapia Maldonado"). No dio ORCID, así que no lleva campo `orcid`.
- (c) Tag final: **tesis-v1.0** (`version: "1.0"`). `date-released` se pone en 2026-11-22 y el usuario la ajusta al crear el tag (se dice en PUBLICAR_TESIS.md).
- (d) Rodolfo Venegas **figura como coautor** en `authors`, después del autor, solo con nombre y apellido (sin afiliación ni ORCID, que no se dieron).
- Pendiente para la etapa 4: agregar filas FX-n exige editar `indice_verificar.py` (ver 0.4).

### Etapa 0 (inventario, 2026-11-22; sin tocar nada)
- **0.1** HEAD = origin/main = `d53f98f`; `git status` limpio (solo esta hoja, sin rastrear). `git diff --name-only b509de5..HEAD` en tarea_1–4, comun/, regresion/ y `tarea_5/*.py`: **0 archivos**. El diff total b509de5..HEAD toca 1543 archivos, todos de resultados P15 (`anisotropo2/`, el índice y `indice_verificar.py`).
- **0.2** 33 ramas remotas. Con commits fuera de main: `origin/ejecutar-p14` (9 sin parche equivalente en main), `origin/ejecutar-p7` (9 + 1 merge; comparte los commits de P14), `origin/claude/serene-faraday-xe25yo` (2). **`origin/serene` no existe** (solo existe `origin/claude/serene-faraday-xe25yo`). Esta última tiene 2 commits del 2026-11-07 que tocan un solo archivo, `permeo_celda3d.py` (+77 −32): `bd5f654` "Fase 2 Etapa G: mallador 3D con variantes de puentes (en prueba)" y `00d3cec` "clasificación de caras por punto interior (isInside), variantes de puentes". Su base está en main. Las de P14/P7 tienen sus últimos commits ("P14: corrige en RESULTADOS.md…", `38dd0c8`) sin equivalente de parche en main (main los integró por otra vía, PR #37); no verifiqué el contenido archivo por archivo. No se borró ni se mergeó nada.
- **0.3** `anisotropo2/corridas`: 260 MB en 1479 archivos. Archivos versionados bajo `/cache/`: **887** (503 .csv, 383 .msh, 1 "copiada"), 400 MB en total.
- **0.4** Leídos por rangos. Lo esencial para las etapas siguientes:
  - `anisotropo/tabla_picos.csv` (P14, 10 picos WM y JFM) y `anisotropo2/tabla_picos2.csv` (P15, 44 filas) tienen las **mismas 18 columnas**: caso, pico, f_iso, A_iso, paso_iso, vecino_iso, estado_iso, d_anterior_iso, cadena_iso, f_x, A_x, paso_x, vecino_x, estado_x, d_anterior_x, cadena_x, dA_pico, df_rel.
  - Fila de P14 superada por P15: cerrada_wm_e1 "955 Hz (2.ª banda)" (ANI-4, histórica, superada por ANI2-9; e indirectamente ANI-2 por ANI2-14). La conectada JFM 262 Hz no está en tabla_picos.csv: lo superado allí es T5-R51-C1 (RESULTADOS.md) por ANI2-2.
  - P7: `p7/corridas/B_M6_x_zoom` y `B_M9_x_zoom/comparacion_x_vs_iso_con_zoom.json` (claves f_pico_a/A_pico_a = iso, f_pico_b/A_pico_b = x, dA_pico, df_pico_rel, max_abs_fuera). M6 es escala 0.1 y M9 escala 0.05 (P7-B1 a P7-B5; P7-B6 es histórica).
  - **Hallazgo para 4.1:** las filas del índice se definen en `indice_verificar.py` (lista `FILAS`, l. 345 y siguientes; ANI2 en l. 775–800). `--tabla` regenera la §3 desde el script, así que agregar filas FX-n exige editar `indice_verificar.py`. Es una decisión mayor y se consulta al abrir la etapa 4.
  - FIGURAS.md: 9 figuras; fig_p14b(a) hoy usa P14 (ANI-3 y ANI-4) con datos de `wm_cerrada/corridas/Z_W_cerrada_e1_*` y `anisotropo/corridas/cerrada_wm_e1_x_*`. Las ventanas de P15 entre 925 y 945 Hz están en `anisotropo2/corridas/cerrada_wm_e1_{iso,x}_{925-945-41,940-943-31,941-944-31}`.
  - README.md (40 l.) describe tarea_5 como "Fase 2 … resultados_fase2/" y no menciona resultados_fase3 ni la forma x: está desactualizado para la tesis.

### Etapa 1 (tabla única de la forma x)
- `tabla_forma_x.py` → `TABLA_FORMA_X.csv` y `.md`: 56 filas (P14: 10, P15: 44, P7: 2), 55 vigentes y 1 histórica (FX-31, la 2.ª banda de la cerrada WM de P14, superada por ANI2-9; su fila vigente es FX-30). Se corre en unos 5 s.
- Ids, estados y cifras escritas se toman de `indice_verificar.py` (importado; su `main` está protegido). Para comprobar, se sustituyen sus lectores por lecturas de la tabla nueva: 30 COINCIDE, 0 DISCREPA, 9 NO_APLICA (ANI-11 a ANI-17, P7-B3 y P7-B6, que leen otros archivos). La prueba negativa (cifra alterada) falla como debe.
- **Hallazgo:** el json de P7 guarda |ΔA| y |Δf|/f (`comparar_p7.py`, `abs(pb − pa_)`). En la tabla van con signo: M9 da ΔA = −0.047. Las cifras del índice no cambian (P7-B1 y P7-B2 son valores absolutos).
- El comando de P7 (`comparar_p7.py --tubo a b salida`) se reprodujo en el scratchpad con diferencia 0.0. `tabla_aniso.py` y `tabla_aniso2.py` no se volvieron a correr, porque reescriben archivos rastreados.
- Tiempo real de la etapa 1, sin la regresión: unos 40 min frente a ~35 estimados.
- Regresión de cierre: `bash regresion/verificar_paso_t5.sh empaquetado_e1` → C1 a C10 **PASA** (10/10), rc = 0, **316 s** frente a ~5 min estimados (+5 %). Logs en `regresion/logs/refactor_t5/empaquetado_e1/` (sin rastrear; no se hace commit de ellos).

### Etapa 2 (figuras)
- **2.1** `fig_p14b` panel (a): ventana de 938 a 960 Hz con los zooms de P15; marcadores x 942.3 Hz (0.8879, ANI2-9), iso 955.25 Hz (0.9665) e iso 941.3 Hz (0.9197, ANI2-11); ANI2-10 = −0.079. `p14.py` gana tres opciones (`tabla`, `extra`, `nota`) y por defecto sigue igual: `fig_p14a` queda idéntica byte a byte.
- **2.2** `fig_p15` nueva con 4 paneles, no 3: el (c) del prompt se dividió en (c) dead_end y (d) mixta para que se lea. En 890 Hz se dibujan solo las muestras. 17 marcadores comprobados contra tabla_picos2.csv; ANI2-1, 2, 4, 5, 6 y 13 coinciden. PDF de 16.50 × 7.50 cm.
- **2.3** FIGURAS.md al día (fila 7 corregida, fila y sección 10 nuevas, nota de por qué cambió el panel (a), nota de la fuente intacta). Los 10 scripts tardan 15 s y dejan los 20 archivos idénticos byte a byte.
- Tiempo real de la etapa 2, sin la regresión: unos 45 min frente a ~60 estimados.
- Regresión de cierre: `bash regresion/verificar_paso_t5.sh empaquetado_e2` → C1 a C10 **PASA** (10/10), rc = 0, **328 s** (~5 min estimados). Logs sin rastrear, excluidos solo en el clon local (`.git/info/exclude`).

### Etapa 3 (README, CITATION.cff y guía de publicación)
- **3.1** `PUBLICAR_TESIS.md` (raíz). **Hallazgo:** el tag `validado-2026-11-16` no existe en este contenedor ni en GitHub (`git ls-remote --tags origin` vacío); la guía da el comando con el mensaje aprobado (INFORME_VERIFICACION.md l. 103). `git archive` sin papers/ probado con git 2.43.0: completo 256 MB tar.gz / 259 MB zip, 5665 archivos, 0 de papers/; liviano, sin cachés, 100 MB y 4778 archivos; alternativa export-ignore local probada y retirada. El comando de comprobación del §2 (código sin cambios desde 75d4a49) no lista nada.
- **3.2** `CITATION.cff`: cff 1.2.0; autores Joaquín Ignacio Tapia Maldonado y Rodolfo Venegas; versión 1.0; fecha 2026-11-22; sin license, doi ni url (pendientes en comentarios). YAML validado con PyYAML 6.0.3 del sistema; el entorno de regresión no tiene pyyaml y no se instaló nada; no se usó cffconvert.
- **3.3** `README_PROPUESTA.md`: README actual con 1 fila corregida y anotada, 1 fila nueva y 4 secciones nuevas (84 líneas agregadas). README.md queda sin tocar hasta la CONSULTA 3.
- Tiempo real de la etapa 3, sin la regresión: unos 35 min frente a ~35 estimados.
- Regresión de cierre: `bash regresion/verificar_paso_t5.sh empaquetado_e3` → C1 a C10 **PASA** (10/10), rc = 0, **326 s**.

### Etapa 4 (cierre)
- **Decisión de 4.1 (usuario, 2026-11-23):** proponer y probar en una copia, no editar `indice_verificar.py` antes de la CONSULTA 3; «cubierta» = fila propia, así que son 41 filas FX. `proponer_filas_fx.py` → `PROPUESTA_INDICE_FX.md`: la prueba en la copia dio 275 → 316 filas, 0 existentes cambiadas y DISCREPA 1 → 1.
- **4.2** `PROPUESTA_TEXTO_EMPAQUETADO.md`: párrafo de cabecera para RESULTADOS.md (sin aplicar).
- **CONSULTA 3 (usuario, 2026-11-23): se aplica solo el índice.** README.md y RESULTADOS.md **no** se tocan; sus propuestas quedan como archivos (`README_PROPUESTA.md`, `PROPUESTA_TEXTO_EMPAQUETADO.md`).
  - Aplicación: el bloque de la propuesta se pegó tal cual en `indice_verificar.py` (después del bloque P15) y se corrió `--tabla`. Resultado: **316 filas**, COINCIDE 313, COINCIDE_COTA_SUP 1, DISCREPA 1 (la de siempre, T5-R51-MX91), SIN_ORIGEN 1, texto 316/316. En INDICE_TESIS.md solo cambia la línea de cabecera de la tabla y se agregan 41 filas FX; ninguna fila existente cambia.
  - Ajustes para que el repo siga siendo coherente: `tabla_forma_x.py` ignora las filas FX del índice al buscar los ids de origen (si no, cada FX se citaría a sí misma), y la tabla sale idéntica. `proponer_filas_fx.py` no reescribe la propuesta si ya está aplicada.

### 4.3 Comprobaciones finales (2026-11-23)
- `indice_verificar.py`: 316 filas; COINCIDE 313, COINCIDE_COTA_SUP 1, DISCREPA 1 (T5-R51-MX91, la de siempre: 0 nuevas), SIN_ORIGEN 1.
- `git diff --stat origin/main -- tarea_1 tarea_2 tarea_3 tarea_4 comun regresion 'tarea_5/*.py' p7/tubo_anisotropo.py anisotropo/aniso.py anisotropo2/aniso2.py papers`: **vacío**. El diff completo contra main: 21 archivos (CITATION.cff, PUBLICAR_TESIS.md, README_PROPUESTA.md, 10 en `resultados_fase3/` y 8 en `resultados_fase3/figuras/`).
- Scripts de figura nuevos o cambiados: `fig_p14b` (11 marcadores, 9 cifras del índice), `fig_p15` (17 y 6) y `fig_p14a` (10 y 1), todos con rc = 0, sin avisos y salidas idénticas a las del commit. Las dos figuras nuevas miden 16.50 × 7.50 cm en el PDF (PNG de 1948 × 885 px a 300 dpi).
- Regresión final: `verificar_paso_t5.sh empaquetado_final` C1–C10 PASA en 355 s; `comparar.py tarea_1/tarea_1.py --correr` PASA (máx 0.000e+00) en 27 s.

## Informe final

**Qué se hizo (aplicado en la rama):**
- `TABLA_FORMA_X.md` / `.csv` y `tabla_forma_x.py`: 56 filas de la forma x frente a la iso, comprobadas contra el índice.
- `fig_p14b` con el panel (a) nuevo (2.ª banda WM desde P15) y `fig_p15` nueva; `FIGURAS.md` al día; `p14.py` con opciones nuevas que no cambian `fig_p14a`.
- `PUBLICAR_TESIS.md` (tags y archivo sin papers/, probado), `CITATION.cff`.
- Índice: 41 filas FX nuevas (aprobado en la CONSULTA 3), 275 → 316 filas, 0 DISCREPA nuevas.

**Qué se propuso y no se aplicó (CONSULTA 3):** `README_PROPUESTA.md` (README.md sin tocar) y `PROPUESTA_TEXTO_EMPAQUETADO.md` (RESULTADOS.md sin tocar).

**Hallazgos:**
1. El json de P7 guarda |ΔA| y |Δf|/f; en la forma x, M9 baja el pico (ΔA = −0.047).
2. El tag `validado-2026-11-16` no existe en GitHub ni en este contenedor.
3. El índice no tenía fila propia para 41 de las 56 cifras de la forma x (ahora sí).

**Tiempos (reales frente a estimados):** etapa 0 ~20 frente a ~17 min; etapa 1 ~40 frente a ~35; etapa 2 ~45 frente a ~60; etapa 3 ~35 frente a ~35; etapa 4 ~45 frente a ~45 min. Regresiones: 316, 328, 326 y 355 s (frente a ~5 min cada una) más 27 s de tarea_1. Total ≈ 3 h 30 min frente a ~3 h 25 min (+3 %). Ninguna estimación se desvió más de un 50 %.

**Lo que queda del lado del usuario:**
1. Crear y empujar los tags `validado-2026-11-16` y `tesis-v1.0` desde tu clon (`PUBLICAR_TESIS.md` §1 y §2); el proxy de la sesión no deja empujar tags. Ajustar `date-released` de CITATION.cff si el tag no es del 2026-11-22.
2. Regenerar las figuras con Times New Roman: `FIGURAS_FUENTE="Times New Roman"` en un equipo que la tenga.
3. Las 6 figuras de tarea_3 que quedaron pendientes (fuera de este prompt).
4. eta_p citable: no hay un valor medido para PEI ni para wm_polimida (`INDICE_TESIS.md` §5.4 ítem 2).
5. Validar con el profesor guía la orientación x de los canales (D3 [SUPUESTO]).
6. Licencia: hoy no hay (todos los derechos reservados); decidir una antes de Zenodo o de cualquier publicación.
7. Ramas viejas sin mergear: `origin/claude/serene-faraday-xe25yo` (2 commits del mallador 3D, `permeo_celda3d.py`), `origin/ejecutar-p14` y `origin/ejecutar-p7`. No se borraron.
8. Decidir si se aplican `README_PROPUESTA.md` y `PROPUESTA_TEXTO_EMPAQUETADO.md` (rechazadas en esta CONSULTA 3; quedan como archivos).
9. Los registros de las regresiones (`regresion/logs/refactor_t5/empaquetado_*`, `regresion/logs/comparar_20261123T003907Z`) no se subieron, para no tocar `regresion/`; su resultado está en esta hoja.
