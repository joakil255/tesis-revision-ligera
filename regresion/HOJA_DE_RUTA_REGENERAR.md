# Hoja de ruta: regenerar los datos de tarea_3 tras la corrección de `lame()`

Rama: `regenerar-tarea3` (desde `origin/main` e823bbe). Estado: **Etapa 3 cerrada con las decisiones del usuario; Etapa 4 cerrada: TODO COMPLETO**. Última actualización: 2026-11-12.

## Objetivo
1. `regresion/regenerar_tarea3.py` (nombre por confirmar): lanzador reanudable que regenera los datos de tarea_3 aprobados, cada script en carpeta aislada bajo una carpeta de resultados nueva, con manifiesto JSON por corrida.
2. `INFORME_IMPACTO.md`: cuánto difiere cada dato nuevo del antiguo que entregue el usuario.

No se hace: editar scripts de tarea_3, regenerar referencias de regresión, sobrescribir archivos antiguos.

## Hallazgos de la lectura (sin calcular)
- Máquina actual: 4 núcleos, 15 GB de RAM. Las referencias no registran la máquina en `meta.json` (solo `tiempo_s`); los tiempos de abajo son los de las referencias y pueden variar.
- **El entorno de cálculo NO existe en este contenedor**: no hay `/tmp/claude-0/mm/envs/fx_desde_yml`, ni micromamba/conda, ni dolfinx en el Python del sistema. `verificar_entorno.py` falla ("no es un entorno conda"). `conda.anaconda.org` responde (HTTP 200), así que se puede recrear con `regresion/entorno_explicito.txt` (248 líneas; instalación estimada 5 a 15 min, sin medir). **Hay que hacerlo antes de cualquier corrida** y requiere tu aprobación (dependencia/descarga nueva).
- Variables que ya leen los scripts: `FREQ_RANGO`, `NFREQ`, `MALLA_FACTOR`, `NO_SHOW`, `NOSUF`, `NOVAL` (Tarea_3 y tarea3_rapido); `tarea3_materiales.py` elige el material con la constante `MATERIAL` (no por variable) y los casos derivados de `regresion/casos_derivados.py` la sustituyen en una copia.
- Materiales elásticos de `tarea3_materiales.py`: EPDM, silicona, poliuretano_elastomero, corcho, resina_epoxi. Solo EPDM tiene caso derivado y referencia (`tarea3_materiales_EPDM`). Los otros cuatro necesitarían casos derivados nuevos (editar `casos_derivados.py` = decisión mayor, se consultará) o una copia en la carpeta de resultados generada por el lanzador.
- Referencias previas a la corrección (en git, antes de 7108232 del 2026-11-11): solo `tarea3_rapido`, `tarea3_diagnostico` y `tarea3_materiales` (vidrio) existían. La referencia `tarea3_materiales_EPDM` se congeló **después** de la corrección (17d0457), así que para EPDM no hay dato antiguo en git.
- Tamaño de los CSV de referencia por script: 60 a 100 KB (pequeños).

## Consultas de la Etapa 0 (0.2)
a) Qué datos regenerar. b) Dónde están los CSV/figuras antiguos y si se adjuntan. c) Versionar resultados nuevos o dejarlos fuera de git. d) Incluir o no `tarea3_diagnostico.py`. Más una nueva: e) aprobar la recreación del entorno.

## Etapas, pasos y tiempos (provisionales; se ajustan con las respuestas)
| Etapa | Pasos | Estimación | Riesgos |
| --- | --- | --- | --- |
| 0 | 0.1 rama + hoja de ruta; 0.2 consulta; confirmación | ~20 min (hecho: lectura) | — |
| 1 | 1.0 recrear entorno (si se aprueba) ~5-15 min; 1.1 lanzador; 1.2 manifiesto; 1.3 prueba con tarea3_rapido (~1 min, diferencia 0) | ~40 min trabajo + ~10 min entorno | Otro entorno/CPU => diferencia ≠ 0 en el piso de ruido; si no es 0 se para y se reporta |
| 2 | Corridas en segundo plano, una cadena a la vez. rapido ~1 min; EPDM ~7.5 min; otro elástico ~7 min c/u; Tarea_3.py ~20 min; diagnóstico 38-70 min solo si se aprueba | según lo aprobado | Reinicio del contenedor mata procesos: el lanzador salta lo terminado y repite lo interrumpido |
| 3 | Informe de impacto (máx \|dR\|, máx dA, frecuencia, pico de A, bandas) | ~25 min | Sin CSV antiguos solo se compara con git |
| 4 | README + traspaso | ~10 min | — |

Total provisional (rapido + 5 elásticos + Tarea_3.py, sin diagnóstico): trabajo ~75 min + cómputo ~1 + 7.5 + 4×7 + 20 ≈ 57 min + entorno ~10 min ≈ **2.5 h**. Con diagnóstico: +38 a 70 min.

## Lista de tareas
- [x] 0.1 rama `regenerar-tarea3`
- [x] 0.1 hoja de ruta (este archivo)
- [x] 0.2 consultas respondidas (ver Decisiones)
- [x] Confirmación de la hoja de ruta y del .gitignore
- [x] 1.0 entorno recreado (micromamba, 15 s, hash idéntico)
- [x] 1.1 `regresion/regenerar_tarea3.py` + `resultados_regenerados/.gitignore`
- [x] 1.2 manifiesto JSON por caso (dentro del lanzador)
- [x] 1.3 prueba con tarea3_rapido: PASA, diferencia 0
- [x] Etapa 2: 6 casos, código 0, en `resultados_regenerados/2026-11-12/`
- [x] Recálculo de 5 casos de materiales con el código previo (ed51c02^), aprobado por el usuario
- [x] Etapa 3: `regresion/informe_impacto.py` → `resultados_regenerados/INFORME_IMPACTO.md`
- [x] Criterio "rehacer la figura" aprobado; resina_epoxi = sí; sensibilidades: se avisa que mezclan lame() y P13 (sin versión intermedia); sección "No afectados por la corrección" añadida
- [x] Etapa 4: README sección 10 + `TRASPASO_REGENERAR.md`

## Decisiones del usuario (2026-11-12)
- a) Regenerar: `tarea3_rapido`, `tarea3_materiales` EPDM y los otros 4 elásticos (silicona, poliuretano_elastomero, corcho, resina_epoxi). Sin `Tarea_3.py`.
- b) Sin CSV antiguos: el informe compara solo con el historial de git (rapido y diagnóstico antes de 7108232). EPDM de materiales y los otros 4 elásticos quedan **sin contraparte antigua**; en el informe constarán como "sin dato antiguo" salvo que se recomputen con el código previo (no se hará sin nueva aprobación).
- c) Versionar solo CSV, parámetros y manifiestos en `resultados_regenerados/<fecha>/`; PNG y `.msh` ignorados por git (añadir `.gitignore` = cambio menor a confirmar al crearlo).
- d) Sin `tarea3_diagnostico.py`.
- e) Recrear el entorno con micromamba a partir de `regresion/entorno_explicito.txt`.
- Nombre del lanzador: `regresion/regenerar_tarea3.py`.

## Tiempos revisados (aprobado el alcance)
Cómputo: rapido ~1 min + EPDM ~7.5 min + 4 elásticos ~28 min ≈ **37 min** (> 30 min: se pedirá visto bueno explícito antes de la Etapa 2). Entorno ~10 min. Trabajo de scripts/informe ~75 min. Total ≈ 2 h.
Etapa 1: ~40 min trabajo + ~10 min entorno. Acumulado tras Etapa 1: ~50 min.

## Puntos a confirmar al construir el lanzador
- Los 4 elásticos necesitan `MATERIAL = '<clave>'` sustituido: se hará con copia del script escrita **en la carpeta de resultados** (como hace `casos_derivados.py`), sin editar `casos_derivados.py` ni el original. El lanzador usa `casos_derivados.py` solo para EPDM.
- Aviso: la geometría de `tarea3_materiales.py` (4 columnas, `gap_x` = 0.015) difiere de rapido (3 columnas).

## Registro de la Etapa 1 (2026-11-12)
- Entorno: micromamba 2.3.0 en `/tmp/claude-0/mm/bin`, entorno en `/tmp/claude-0/mm/envs/fx_desde_yml` (ruta por defecto de `correr.py`). Creación 15 s (estimado 5-15 min). `verificar_entorno.py`: ENTORNO OK, hash 9e7c0b9d… (244 paquetes), dolfinx 0.11.0, PETSc complejo. Está en /tmp: si el contenedor se reinicia hay que repetir `micromamba create -y -p … -f regresion/entorno_explicito.txt` (micromamba se baja de conda.anaconda.org/conda-forge/linux-64/micromamba-2.3.0-0.tar.bz2; micro.mamba.pm está bloqueado).
- Prueba 1.3: `regenerar_tarea3.py --salida /tmp/claude-0/prueba_t3 --solo tarea3_rapido` → 60.7 s (estimado 64 s de la referencia); `comparar.py tarea_3/tarea3_rapido.py --nueva …` → |R|, fase R y A: 0.000e+00; PASA. Columnas informativas: máx rel 1.3e-10 (bandas de sensibilidad, por debajo de la tolerancia 1e-10 de las columnas que deciden... solo informativo). Reanudación comprobada: segunda llamada salta el caso terminado.
- La copia de EPDM generada por el lanzador se comprobó con md5 contra `casos_derivados.py` (ver informe del paso).

## Registro de la Etapa 2 (2026-11-12, aprobada por el usuario con los 6 casos)
- Lanzado 22:10:31 UTC, terminado ~22:19; una cadena a la vez; commit de código de-4134247 (+ hoja de ruta). Los 6 casos: código 0, sin NaN, 100 filas x 39 columnas, memoria 1.1-1.4 GB, árbol de tarea_3 y comun/ sin cambios.
- Tiempos reales (s): rapido 92.2; EPDM 92.3; silicona 93.0; poliuretano 90.9; corcho 89.1; resina 92.0. Total ~9.2 min frente a ~37 min estimados.
- **Error de estimación > 50 %**: los elásticos de materiales tardan ~92 s, no 447 s (EPDM, referencia) ni ~7 min. Causa probable: la referencia de EPDM es de antes de la linealización de la sensibilidad (P13) o de otra máquina; no se investigó. Corrección: no quedan corridas pendientes; Etapa 3 y 4 mantienen sus estimaciones (son de trabajo, no de cómputo). `rapido` tardó 92 s frente a 60.7 s en la prueba sola: variación de la máquina, no investigada.
- Regresión: `comparar.py tarea_3/tarea3_rapido.py --nueva …` PASA (|R|, fase R y A: 0.000e+00; informativo máx 3.9e-10). `comparar.py tarea_3/tarea3_materiales_EPDM.py --nueva …` PASA (0.000e+00; informativo máx 5.8e-10).
- A máximo por caso (valor, frecuencia): rapido 0.0043 a 755 Hz; EPDM 0.0055 a 345 Hz; silicona 0.0029 a 409 Hz; poliuretano 0.0046 a 445 Hz; corcho 0.0307 a 291 Hz; resina_epoxi 0.0001 a 1000 Hz (borde del barrido).

## Registro de la Etapa 3 (2026-11-12)
- Código antiguo: commit 0bb95288 (= ed51c02^), extraído con `git archive tarea_3` a /tmp/claude-0/codigo_pre_lame y corrido con `regenerar_tarea3.py --codigo … --commit-codigo …` en `resultados_regenerados/2026-11-12_codigo_previo_lame/`. 5 casos, código 0, 89 a 95 s cada uno (estimado ~8 min en total: real ~7.5 min; sin desviación mayor al 50 %).
- Dato antiguo de rapido: `git show 7108232^:regresion/referencias/tarea_3/tarea3_rapido/…` (commit 7a832f7).
- Resultado: los 6 casos salen "sí" con el criterio propuesto; resina_epoxi es el dudoso a decidir (A ~1e-5). Detalle en `resultados_regenerados/INFORME_IMPACTO.md`.
- Las notas del informe aclaran que, en sensibilidades, el código antiguo también carece de la linealización P13.

- Decisiones del usuario tras la Etapa 3: criterio aprobado; resina_epoxi se rehace (los PNG nuevos ya salieron de la corrida de 2026-11-12, no se versionan); no correr la versión intermedia (P13); sección corta "No afectados" (vidrio, Tarea_3.py, R y A de tarea3_diagnostico) sin correr nada.
