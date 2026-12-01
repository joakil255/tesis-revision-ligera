# Hoja de ruta: PROMPT U, aplicar al README.md y a RESULTADOS.md lo que quedó como propuesta

Estado: **APROBADA por el usuario el 2026-11-23** (rama `claude/optimistic-newton-8uhz5i`). TERMINADA (2026-11-23); PR abierta sin mergear.

## Arranque (solo lectura, ya hecho)

- Máquina: `nproc` = 4, `free -g` = 15 GB (misma clase que las referencias; no hay ajuste de tiempos). Este prompt no calcula nada: todo es edición de texto y comprobaciones de segundos.
- Repo: rama de la sesión `claude/optimistic-newton-8uhz5i`, `HEAD` = `origin/main` = `bc2beb2` (PR #43), sin cambios locales antes de crear este archivo.
- Entorno: el contenedor **no trae** micromamba ni el entorno `fx_desde_yml` (`verificar_entorno.py` con el Python del sistema responde "no es un entorno conda"). `indice_verificar.py` pide el Python de ese entorno. Hay que recrearlo desde `regresion/entorno_explicito.txt` (la vez anterior tardó 22 s). Si la red no permite descargar micromamba, lo consultaré antes de seguir.
- Nota: `README_PROPUESTA.md` está en la raíz del repo; `PROPUESTA_TEXTO_EMPAQUETADO.md`, `RESULTADOS.md` e `INDICE_TESIS.md` están en `tarea_5/resultados_fase3/`.

## Decisión previa

- **D-rama.** El entorno autoriza empujar solo a `claude/optimistic-newton-8uhz5i`, que nace de `main` actualizado (`bc2beb2`). Trabajo ahí y titulo la PR "aplicar propuestas README y RESULTADOS". Es la misma situación del prompt Y; si prefieres otra rama, dímelo.

## Etapas y pasos (un paso = un commit; al cerrar cada etapa: push, informe y espera)

Total aproximado del prompt: ~1 h 10 min de trabajo, ~45 min si no hay sorpresas (todo es texto; la comprobación del script dura segundos).

| Etapa | Paso | Qué | Estimado | Commit |
|---|---|---|---|---|
| 0 (~25 min) | 0.0 | Recrear el entorno y correr `verificar_entorno.py` | ~3 min | no |
| 0 | 0.1 | Confirmar main = `bc2beb2`, árbol limpio y que `git diff b509de5..HEAD` no toca tarea_1 a tarea_4, comun/, regresion/ ni tarea_5/*.py | ~2 min | no |
| 0 | 0.2 | Leer README.md, README_PROPUESTA.md (con diff), PROPUESTA_TEXTO_EMPAQUETADO.md, primeras 20 líneas de RESULTADOS.md, PUBLICAR_TESIS.md y CITATION.cff | ~8 min | no |
| 0 | 0.3 | Comprobar cada afirmación fáctica de la propuesta de README (rutas, scripts, comandos, conteos como las 275 filas del índice frente a las 316 actuales) y listar las que ya no valen | ~8 min | no |
| 0 | 0.4 | Buscar referencias con línea a RESULTADOS.md (`RESULTADOS.md` + `l.` o `línea`) en INDICE_TESIS.md, hojas de ruta e `indice_verificar.py`; separar las escritas a mano de las que genera el script | ~5 min | no |
| 0 | **Consulta 1** | AskUserQuestion: diff exacto de README.md (con correcciones 0.3) y de RESULTADOS.md, más lista de referencias con línea; elegir aplicar todo / solo README / solo RESULTADOS / nada, y qué hacer con los dos archivos de propuesta | espera | no |
| 1 (~25 min) | 1.1 | Aplicar README.md con las correcciones de 0.3 | ~7 min | sí |
| 1 | 1.2 | Insertar solo el párrafo propuesto en RESULTADOS.md entre la línea 5 y `## 1. Resumen` | ~3 min | sí |
| 1 | 1.3 | Actualizar a mano las referencias con línea que el script no genera; `indice_verificar.py --tabla`; esperado 316 filas, 0 DISCREPA nueva, solo cambian números de línea de filas que citan RESULTADOS.md | ~12 min | sí |
| 1 | 1.4 | Si se decidió, `git rm` de los dos archivos de propuesta | ~2 min | sí |
| 2 (~15 min) | 2.1 | Comprobaciones: `indice_verificar.py`, `git diff origin/main --stat` sin código ni papers, comandos baratos del README probados de verdad (los caros solo por existencia de archivos) | ~10 min | no |
| 2 | 2.2 | Informe final en esta hoja de ruta; push; abrir la PR (sin mergear) | ~5 min | sí |

Si en la consulta 1 se elige "nada" o "solo uno", los pasos no aplicables se saltan y se anota.

## Verificación (regla 8)

No se cambia código ni cifras, así que no corresponde la regresión de tarea_1 a tarea_5. La evidencia de cada paso es: `indice_verificar.py` (316 filas, texto 316 de 316, 0 DISCREPA), `git diff --stat` sin archivos de código, y el diff del archivo editado.

## Riesgos

1. Cifras del README de propuesta desactualizadas (p. ej. 275 filas frente a 316): se listan en el diff de la consulta 1, no se corrigen en silencio.
2. Insertar el párrafo en RESULTADOS.md desplaza los números de línea: las referencias a mano de INDICE_TESIS.md (p. ej. §5.4 ítem 9, "RESULTADOS.md §7, l. 265") quedarían apuntando mal. Se actualizan en el paso 1.3 y se verifican con el script.
3. Anclas de `indice_verificar.py` que dependan de la línea: si alguna cambia, el script marcaría DISCREPA; ahí paro y consulto (editar el script no está en la lista aprobada).
4. Entorno ausente en el contenedor y red limitada: ver Arranque.
5. Contexto: el trabajo es de lectura de textos largos; leeré por rangos y mandaré diffs a archivos.

## Estado de los pasos (se actualiza después de cada paso)

- [x] 0.0 entorno  - [x] 0.1  - [x] 0.2  - [x] 0.3  - [x] 0.4  - [x] Consulta 1
- [x] 1.1  - [x] 1.2  - [x] 1.3  - [x] 1.4
- [x] 2.1  - [x] 2.2

## Notas para retomar

### Etapa 0 (inventario, 2026-11-23; sin tocar nada del repo)

- **0.0 Entorno.** micromamba 2.3.0 bajado de conda-forge a `/tmp/claude-0/mm/bin`; entorno en `/tmp/claude-0/mm/envs/fx_desde_yml` creado en **19 s** (estimado ~3 min). `verificar_entorno.py`: ENTORNO OK, hash 9e7c0b9d…, 244 paquetes. Python de trabajo `$P` = `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`.
- **0.1.** `HEAD` = `origin/main` = `bc2beb2`; árbol limpio; `git diff b509de5..HEAD` no toca tarea_1 a tarea_4, comun/, regresion/ ni tarea_5/*.py (0 archivos). Además `git diff 75d4a49 HEAD` sobre esas rutas (sin regresion/logs): vacío, o sea que lo que dice la propuesta («código sin cambios desde 75d4a49») es cierto.
- **0.2.** Leídos. `README_PROPUESTA.md` difiere de `README.md` en: 1 fila de tabla corregida (`tarea_5/`), 1 fila nueva (`CITATION.cff`, `PUBLICAR_TESIS.md`) y 4 secciones nuevas al final (Mapa para la tesis, Forma de referencia, Reproducir, Cómo citar); más una línea de comentario HTML al inicio. El párrafo de `PROPUESTA_TEXTO_EMPAQUETADO.md` tiene 7 líneas y va tras la línea 5 de `RESULTADOS.md` (la que termina en «…solo como cotas inferiores.»), antes de `## 1. Resumen`. Hay que insertar 7 líneas + 1 en blanco = +8 líneas.
- **0.3. Afirmaciones de la propuesta de README.**
  - Verificadas: existen las 38 rutas citadas (carpetas, scripts y documentos de `resultados_fase3/`, `regresion/`, `environment.yml`, `papers/README.md`, `CITATION.cff`, `PUBLICAR_TESIS.md`); 10 `fig_*.py`, con `fig_p14a`, `fig_p14b`, `fig_p15`; `TABLA_FORMA_X.csv` = 56 filas (+ cabecera); `aniso.py` tiene `correr`, `comprobar`, `comparar`; `aniso2.py` importa `aniso`; `correr.py` usa `PYTHON_FX` y por defecto `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`; `FIGURAS_FUENTE` existe en `figuras/comun.py`; `tabla_forma_x.py` falla si contradice al índice; `INDICE_TESIS.md` §3 = tabla, §5.4 ítem 4 = «entre 0.04 y 0.17»; 33/33 PASA, `75d4a49` y `validado-2026-11-16` coinciden con `PUBLICAR_TESIS.md`; `CITATION.cff` versión 1.0; 6.8e-10 y 1.6e-10 de P15 están en `HOJA_DE_RUTA_ANISO2.md` l. 115.
  - **Ya no valen / a corregir:** (a) línea 1, comentario HTML «PROPUESTA… NO aplicada»: se quita. (b) nota editorial «*[corregido en el empaquetado, 2026-11-23…]*» dentro de la fila `tarea_5/`: se quita (es una nota de proceso, no contenido del README). (c) «referencias congeladas de **11 scripts**» (texto ya existente en `README.md`, la propuesta lo repite): hoy `regresion/referencias/` tiene **15** carpetas (tarea_1: 2, tarea_2: 2, tarea_3: 8, tarea_4: 2, tarea_5: 1); lo de «los 11» del piso de ruido es del estado original y no se toca. (d) el «275 filas» no aparece en la propuesta de README, solo en la tabla-resumen de `PROPUESTA_TEXTO_EMPAQUETADO.md`; hoy el índice tiene **316 filas** (42 históricas).
  - **Se probarán en 2.1:** tiempos «unos segundos» (índice), «unos 5 s» (tabla FX), «unos 15 s» (figuras) y los comandos.
- **0.4. Referencias con línea a `RESULTADOS.md`** (233 coincidencias del patrón en el repo; ninguna en `.py` salvo texto): 
  - *Generadas por el script* (se regeneran con `--tabla`): la tabla §3 de `INDICE_TESIS.md` (l. 57–378), la tabla de históricas (l. 432–477) y `indice_verificar_salida.txt`. `indice_verificar.py` busca por ancla de texto y no tiene números de línea de `RESULTADOS.md` escritos (el único «l. 61» de la l. 604 es de `RESULTADOS_AMPLIACION.md`, no cambia).
  - *Escritas a mano en `INDICE_TESIS.md`* (5 lugares, 6 números): l. 386 (§4, fila T5-R51-MX91: «l. 129»); l. 420 (§5.1 C1: «l. 148» y «l. 152»); l. 421 (C2: «l. 178»); l. 422 (C3: «l. 255»); l. 540 (§5.4 ítem 9: «§7, l. 265»). Con el desplazamiento de +8 pasarían a 137, 156, 160, 186, 263 y 273 (se confirma con el script en 1.3).
  - *Históricas, a mano* (registro de lo que pasó en su momento, citan el estado anterior de `RESULTADOS.md`): `HOJA_DE_RUTA_INDICE.md` (8), `anisotropo/HOJA_DE_RUTA_ANISO.md` (1), `anisotropo2/HOJA_DE_RUTA_ANISO2.md` (2), `cierre/TEXTO_PROPUESTO_RESULTADOS.md` (9, son «Antes» de textos ya aplicados), `diseno_p8/INFORME_P8_P9.md` (1), `wm_cerrada/PROPUESTA_TEXTO.md` (1). Recomendación: no tocarlas.
- Diffs completos de la consulta en el scratchpad: `README.diff` (83 líneas añadidas, 1 cambiada), `parrafo.md`.


### Consulta 1 (respuestas del usuario, 2026-11-23)

Aplicar todo (README y RESULTADOS). Correcciones del README: quitar la nota «[corregido en el empaquetado…]» y cambiar «11 scripts» por «15 referencias». Referencias con línea: solo las 5 de `INDICE_TESIS.md`. Archivos de propuesta: `git rm` de ambos.

## Informe final (2026-11-23)

**Qué se aplicó (5 commits tras la hoja de ruta y el inventario).**
1. `README.md` = `README_PROPUESTA.md` sin su comentario HTML de cabecera y sin la nota editorial de la fila `tarea_5/`; «11 scripts» → «15 referencias» en la frase existente de «Regresión» y en el paso 2 de «Reproducir» (la propuesta traía el mismo «11 scripts»; hay 15 `meta.json` en `regresion/referencias/` y `comparar.py --todos` los recorre todos). Diff contra `main`: +84 −2.
2. `RESULTADOS.md`: solo el párrafo de 7 líneas + 1 en blanco entre la línea 5 y `## 1. Resumen` (+8, 0 líneas borradas).
3. Referencias con línea: a mano en `INDICE_TESIS.md`, l. 129→137 (§4), 148→156, 152→160, 178→186, 255→263 (§5.1) y 265→273 (§5.4 ítem 9); cada una comprobada con `cmp` contra la línea desplazada de la versión anterior. Con `indice_verificar.py --tabla`: 111 filas (tabla §3, históricas y `indice_verificar_salida.txt`) cambian solo el número de línea (comprobado con un normalizador: 0 filas con otro cambio). Quedan 316 filas, texto 316 de 316, origen COINCIDE 313, COINCIDE_COTA_SUP 1, DISCREPA 1 y SIN_ORIGEN 1: los mismos que antes (ninguna DISCREPA nueva).
4. `git rm` de `README_PROPUESTA.md` y `PROPUESTA_TEXTO_EMPAQUETADO.md` (siguen en el historial).
5. No se tocó `CITATION.cff`, `PUBLICAR_TESIS.md`, ningún código, cifra ni otra parte de `RESULTADOS.md`. No se editaron las 22 citas históricas de hojas de ruta y propuestas antiguas (a propósito: registran el estado de su momento). Las menciones de los dos archivos borrados en `HOJA_DE_RUTA_EMPAQUETADO.md` quedan como registro.

**Comprobaciones (2.1).**
- `verificar_entorno.py`: ENTORNO OK. `indice_verificar.py --tabla`: 316 filas, texto 316/316, 0.7 s; dos corridas dejan el árbol sin cambios.
- `git diff origin/main --stat -- tarea_1 … tarea_4 comun regresion 'tarea_5/*.py' papers`: vacío. Total contra `main`: 7 archivos, solo README, RESULTADOS, INDICE, su salida, los 2 borrados y esta hoja de ruta.
- Comandos baratos del README, probados de verdad: `tabla_forma_x.py` 2.8 s (dice «unos 5 s»; OK), 56 filas, comprobación contra el índice sin contradicciones; los 10 scripts de figuras 16 s (dice «unos 15 s»; OK), 0 fallos y 0 archivos modificados; `python3 regresion/comparar.py tarea_3/tarea3_vidrio.py --correr` 27.8 s, PASA con diferencia 0.000e+00. Esa corrida deja un log en `regresion/logs/` que se borró (es salida mía, no rastreada).
- Solo por existencia de archivos (caros): `comparar.py --todos --correr` (~2 h), `verificar_paso_t5.sh` (~5 min) y `permeo_validar.py --test` (~80 min).
- No se corrió la regresión de tarea_1 a tarea_5 completa porque no cambió código ni cifras (ver «Verificación»).

**Tiempos reales frente a estimados.** Etapa 0 ~20 min (est. ~25); Etapa 1 ~10 min (est. ~25); Etapa 2 ~8 min (est. ~15); entorno 19 s (est. ~3 min). Total ~40 min frente a ~70 min; el error supera el 50 % solo en la Etapa 1 y por exceso, sin consecuencias.
