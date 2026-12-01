# Hoja de ruta: referencias, prueba de regresión y entorno

Rama: `referencias-regresion`, creada desde `main` @ `458fa8969f963619f87e1ab7b97ca7f0533d9c80` (sin merge a `main`).
Objetivo: congelar lo que cada script produce hoy, sin cambiar ningún cálculo, para comparar contra eso las refactorizaciones futuras.

Reglas que gobiernan todas las etapas (resumen del encargo):
- No se cambia física, parámetros, mallas, frecuencias, solvers ni tolerancias.
- El único cambio permitido en un script de cálculo es **agregar al final** una escritura CSV de arrays que ya existen (solo `tarea_1.py`, `tarea_2.py`, `Tarea_3.py`, Etapa 3).
- No se mueve, renombra ni borra ningún archivo existente. `tarea_5/` solo se lee y se ejecuta.
- Un commit por etapa, push al cerrar cada etapa. Dos fallos seguidos o algo inesperado → me detengo y reporto.
- Todo número citado sale de una ejecución de esta sesión, con su log en `regresion/logs/`.

---

## 1. Hechos verificados (antes de editar nada)

| Supuesto del encargo | Verificación | Resultado |
| --- | --- | --- |
| `tarea_1.py`, `tarea_2.py`, `Tarea_3.py` solo guardan PNG | `grep savefig/to_csv/savetxt` | **Cierto.** Escriben además el `.msh` de la malla (ignorado por `.gitignore`). |
| `tarea3_err.py` y `tarea3_err_prueba.py` idénticos | `diff` y `md5sum` | **Cierto: idénticos byte a byte** (md5 `e392caf7…`). Se cubre solo `tarea3_err.py`. (Después dejaron de serlo, P10; `tarea3_err_prueba.py` fue eliminado en la limpieza de variantes (rama `claude/limpieza-variantes-dptt15`, `regresion/logs/limpieza_variantes/`).) |
| `Tarea_4.py` y `tarea3_biot.py` difieren solo en `MATERIAL` | `diff` | **Casi.** Difieren en `MATERIAL` por defecto (`espuma_blanda_biot` vs `esferas_vidrio_resina_biot`) **y** en dos líneas sin efecto numérico: comentario/espacios en `w_col`/`d_col` (l. 64–65) y salto de línea final. |
| `tarea3_materiales.py` copiado en `tarea_3` y `tarea_4` | `diff` | **Cierto: idénticos** (md5 `eaaa0b58…`). Se cubre solo la copia de `tarea_3`. |
| `biot_coeficientes.py` copiado en `tarea_4` y `tarea_5` | `diff` | **Cierto: idénticos** (md5 `5b01187f…`). Es un módulo: se cubre indirectamente por `Tarea_4.py`, `tarea3_biot.py` y `Tarea_5.py`. |

Hechos adicionales encontrados al leer el código (afectan al plan):
1. **`tarea_1.py` no calcula R ni A.** Solo calcula la presión compleja en la pared de fondo, `p_back(f)`. Su CSV (Etapa 3) tendrá `f_Hz, p_fondo_Re, p_fondo_Im` y su referencia se compara en |p| y fase de p (no hay R/A que comparar).
2. **Colisión de salidas.** `tarea3_err.py`, `tarea3_diagnostico.py` y `tarea3_rapido.py` escriben los mismos nombres (`resultados_tarea3.csv`, `parametros_tarea3.csv`, `tarea3_*_columnas.png`, `Tubo_Columnas_Tarea3_Final.msh`); `Tarea_3.py` y `tarea3_materiales.py` comparten el `.msh`. Si se corren todos dentro de `tarea_3/` se pisan entre sí.
3. Ningún script lee archivos relativos al directorio de trabajo (solo `comparar_tmm.py` y `validacion_biot.py`, que reciben rutas por argumento), y Python pone la carpeta del script en `sys.path` al lanzarlo como `python <ruta>/script.py`. Por eso correr con `cwd` = carpeta de trabajo aislada es equivalente a correr "desde su carpeta" para los imports, y evita pisar archivos (ver decisión D1).
4. `Tarea_5.py` guarda la caché de tablas de celda en `PERMEO_CACHE` (por defecto la carpeta `tarea_5/`). Se usará siempre un `PERMEO_CACHE` vacío y nuevo dentro de la carpeta de trabajo.
5. `tarea_1.py`, `tarea_2.py`, `Tarea_3.py`, `tarea3_err.py`, `tarea3_diagnostico.py`, `tarea3_vidrio.py` llaman `plt.show()` sin condición. Se corren con `MPLBACKEND=Agg` (variable de entorno, no cambio de código): `plt.show()` no bloquea y las figuras se guardan igual.
6. `tarea3_err.py` usa `eta_s = 2000` y tiene el bloque de sensibilidades comentado; `tarea3_diagnostico.py` es el mismo script con `eta_s = 0.12` y el bloque activo (más un diagnóstico extra). No son duplicados: se cubren ambos.

---

## 2. Inventario de scripts `.py` (tarea_1 a tarea_5)

Frecuencias = valor por defecto en el código. "Escribe hoy" = archivos que genera sin cambios (además del `.msh`).
Tiempos: **estimados**, se miden en la Etapa 1 (4 CPU).

| Script | Qué calcula | Escribe hoy | Frecuencias | Tipo | ¿Referencia? | Tiempo est. |
| --- | --- | --- | --- | --- | --- | --- |
| `tarea_1/tarea_1.py` | Tubo vacío, Helmholtz P2, presión en el fondo | PNG | `linspace(100,2500,121)` | Principal | **Sí** (CSV agregado en Etapa 3: f, p_fondo) | 3–10 min |
| `tarea_2/tarea_2.py` | Tubo + capa porosa JCAL (fluido equivalente), R y A por 2 micrófonos | PNG | `linspace(100,2500,121)` | Principal | **Sí** (CSV agregado en Etapa 3: f, R, A) | 5–15 min |
| `tarea_3/Tarea_3.py` | 3 columnas elásticas EPDM (η=0.12), FSI u–p, R y A | PNG | `linspace(100,2500,61)` | Principal | **Sí** (CSV agregado en Etapa 3: f, R, A) | 10–20 min |
| `tarea_3/codigo_1.py` | Modelo analítico de esferas de vidrio (sin FEM) | nada (solo `plt.show`) | propio | Auxiliar analítico | **No**: no escribe archivos y el encargo no autoriza agregarle CSV (ver P4) | <1 min |
| `tarea_3/tarea3_err.py` | Columnas elásticas, η=2000, FSI | `resultados_tarea3.csv`, `parametros_tarea3.csv`, PNG | `linspace(100,1000,100)` | Variante | **Sí** | ~15 min |
| ~~`tarea_3/tarea3_err_prueba.py`~~ | Copia antigua de `tarea3_err.py` (nombres sin unidad, sensibilidades comentadas) | ídem | ídem | Duplicado | **No**. **Eliminado** (P1/P10) | — |
| `tarea_3/tarea3_diagnostico.py` | Columnas elásticas, η=0.12, + sensibilidades y diagnóstico | `resultados_tarea3.csv`, `parametros_tarea3.csv`, 3 PNG | `linspace(100,1000,100)` | Variante | **Sí** | 20–45 min |
| `tarea_3/tarea3_vidrio.py` | Columnas granulares (esqueleto rígido), solo p | `resultados_tarea3_vidrio.csv`, `parametros_…`, PNG | `linspace(100,2500,61)` | Variante | **Sí** | 5–15 min |
| `tarea_3/tarea3_rapido.py` | Columnas EPDM (η=0.12), FSI acelerada | `resultados_tarea3.csv`, `parametros_tarea3.csv`, 3 PNG | `linspace(100,1000,100)` | Variante (rápida) | **Sí** | 1–5 min |
| `tarea_3/tarea3_materiales.py` | Columnas, material elegible (defecto `esferas_vidrio_0.5mm`, granular) | `resultados_tarea3_esferas_vidrio_0.5mm.csv`, `parametros_…`, 3 PNG | `linspace(100,1000,100)` | Principal de tarea_3 | **Sí** (material por defecto) | 1–5 min |
| `tarea_4/tarea3_materiales.py` | Copia idéntica del anterior | ídem | ídem | Copia | **No** (cubierto por la copia de tarea_3) | — |
| `tarea_4/Tarea_4.py` | Columnas poroelásticas Biot u–p (defecto `espuma_blanda_biot`) | `resultados_tarea3_espuma_blanda_biot.csv`, `parametros_…`, 3 PNG | `linspace(100,1000,100)` | Principal | **Sí** | 5–20 min |
| `tarea_4/tarea3_biot.py` | Igual que `Tarea_4.py`, defecto `esferas_vidrio_resina_biot` | `resultados_tarea3_esferas_vidrio_resina_biot.csv`, … | `linspace(100,1000,100)` | Variante (otro material) | **Sí** (otro resultado numérico; lo usa `validacion_biot.py`) | 5–20 min |
| `tarea_4/biot_coeficientes.py` | Módulo: coeficientes de Biot, JCAL, TMM | nada | — | Módulo | Indirecta (vía Tarea_4/tarea3_biot/Tarea_5) | — |
| `tarea_4/test_biot_coeficientes.py` | Tests unitarios PASA/FALLA de `biot_coeficientes` | stdout | — | Test | **No** como referencia numérica; se ejecuta en Etapa 1 como humo y se guarda su log | <1 min |
| `tarea_4/comparar_tmm.py` | Post-proceso: CSV de FEM vs TMM 1D | stdout | las del CSV | Post-proceso | **No** (no calcula FEM; necesita un CSV de entrada) | — |
| `tarea_4/validacion_biot.py` | Orquesta corridas de `tarea3_biot.py`/`tarea3_materiales.py` (validaciones 6b, 6c, 6f) | stdout + CSV de subcorridas | varias | Driver de validación | **No** (largo, solo imprime métricas; sus piezas ya están cubiertas) | 30–90 min |
| `tarea_5/Tarea_5.py` | Columnas permeo-elásticas (fluido equivalente con celda FEM) | `resultados_tarea5_permeo_jfm_conectada.csv`, `parametros_…`, tablas de celda en `PERMEO_CACHE`, PNG | defecto `linspace(100,1000,100)`; **referencia con `FREQ_RANGO=200,320,13`** | Principal | **Sí** (corrida corta: `NOVAL=1 NO_SHOW=1 FREQ_RANGO=200,320,13`, caché vacío) | 10–30 min |
| `tarea_5/biot_coeficientes.py` | Copia idéntica del de tarea_4 | — | — | Copia/módulo | Indirecta | — |
| `tarea_5/permeo_analitico.py` | Fórmulas cerradas (`--test`) | stdout | — | Módulo + puerta B | **No** (cubierto por `permeo_validar.py` y su línea base en `auditoria/`) | — |
| `tarea_5/permeo_celda.py` | Celda axisimétrica FEM (`--test` D1–D8) | stdout | — | Módulo + puertas D | **No** (ídem; indirecta vía `Tarea_5.py`) | — |
| `tarea_5/permeo_celda3d.py` | Celda 3D (`--test`, `--malla`) | stdout/msh | — | Módulo + puerta G | **No** (ídem) | — |
| `tarea_5/permeo_diseno.py` | Barrido de diseño de celda | `permeo_diseno_barrido.csv`, `permeo_diseno_verificado.csv` (en cwd) | — | Script auxiliar | **No** en esta sesión (ver P5) | ? |
| `tarea_5/permeo_efectivo.py` | Fluido equivalente (`--test` puerta E) | stdout | — | Módulo + puerta E | **No** (ídem; indirecta vía `Tarea_5.py`) | — |
| `tarea_5/permeo_geometria.py` | Mallas gmsh de la celda (`--test`) | `.msh`, PNG de malla | — | Módulo + puerta C | **No** (ídem) | — |
| `tarea_5/permeo_modos_pelicula.py` | Modos de la película (`--test`) | stdout | — | Módulo + puerta A | **No** (ídem) | — |
| `tarea_5/permeo_validar.py` | Suite de puertas A–F (110 filas) | `permeo_validacion.csv/.md` | — | Suite de validación | **No**: ya tiene línea base y regresión propias en `tarea_5/resultados_fase2/auditoria/` (≈80 min) | ~80 min |

**Cubiertos con referencia (12):** `tarea_1.py`, `tarea_2.py`, `Tarea_3.py`, `tarea3_err.py`, `tarea3_diagnostico.py`, `tarea3_vidrio.py`, `tarea3_rapido.py`, `tarea3_materiales.py` (tarea_3), `Tarea_4.py`, `tarea3_biot.py`, `Tarea_5.py` (corrida corta). Más `test_biot_coeficientes.py` como prueba de humo sin referencia numérica (11 referencias + 1 humo).

Tiempo total estimado de una pasada de los 11 cubiertos: **1.5–3 h** (se mide en la Etapa 1).

---

## 3. Decisiones que necesito confirmar antes de la Etapa 0

- **D1 — Dónde se ejecuta.** Propongo correr cada script con `cwd` = `regresion/trabajo/<tarea>/<script>/<corrida>/` (ignorado por git), lanzándolo como `python <repo>/tarea_N/<script>.py`. Es equivalente a correrlo desde su carpeta para imports y física (hecho 3) y evita que variantes de `tarea_3` se pisen y que se toque cualquier archivo existente. Alternativa estricta: correr dentro de la carpeta de la tarea y copiar las salidas después, una variante a la vez.
- **D2 — Piso de ruido de `tarea_1/2/Tarea_3`.** Hoy no escriben CSV, así que en la Etapa 2 no hay salida numérica que comparar. Propongo medir su piso de ruido en la Etapa 3 (dos corridas con el CSV ya agregado) y registrar eso en la tabla de la Etapa 2.
- **D3 — Definición de "diferencia relativa".** Propongo `rel = |x_nueva − x_ref| / max(|x_ref|, 1e-12)` por fila, para |R|, A (y |p| en tarea_1); para la fase, la diferencia absoluta en radianes envuelta a (−π, π]. Se reportan también las diferencias absolutas. Donde A ≈ 0 (p. ej. controles sin pérdidas), la relativa se infla; si eso pasa lo reporto y no lo uso como motivo de detención sin consultar.
- **D4 — Hilos.** Las corridas se hacen en serie (un script a la vez, sin `mpirun`) con los hilos BLAS por defecto del entorno, como se usan hoy. Registro `OMP_NUM_THREADS`/`OPENBLAS_NUM_THREADS` (sin fijarlos) para que el piso de ruido refleje el uso real.

**Respuesta del usuario (2026-11-09):** D1–D4 confirmadas.

### 3.1 Ampliación pedida por el usuario (decisiones del 2026-11-09)
El usuario pidió agregar error/sensibilidad, reflexión, absorción e impedancias (de superficie y característica) donde corresponda, y unidades donde falten, consultando antes. Respuestas:
- **Orden:** se hace **en la Etapa 3**, antes de congelar las referencias, así que las referencias de la Etapa 4 ya incluyen las columnas nuevas. Para no perder la trazabilidad, las salidas del código **original** de las Etapas 1–2 se guardan como `regresion/referencias_original/` y la Etapa 3 verifica contra ellas que los valores existentes no cambian (solo cambia el nombre de la columna).
- **Unidades:** **renombrar** columnas y parámetros con su unidad entre corchetes y **adaptar los lectores** (`tarea_4/validacion_biot.py`, `tarea_4/comparar_tmm.py`). Esto **modifica líneas existentes** (excepción a la regla 2 aprobada por el usuario) y queda en "Cambios al código".
- **Impedancias:** `Z_s = ρ0 c0 (1+R)/(1−R)` [Pa·s/m] en la cara de la muestra (plano al que ya está referida R) y `z_s = Z_s/(ρ0 c0)` [-] en **todos los scripts que tienen R**; `Zc = sqrt(ρ_g K_g)` [Pa·s/m] y `k_c = ω sqrt(ρ_g/K_g)` [1/m] (por volumen total) en los **fluidos equivalentes** (`tarea_2`, `tarea3_vidrio`, `tarea3_materiales` granular/Delany-Bazley); en **Biot** (`Tarea_4`, `tarea3_biot`), Zc del fluido de los poros con **marco rígido** (JCAL).
- **Sensibilidad nueva:** `tarea_2` (JCAL), `Tarea_3` (EPDM) y **descomentar** el bloque existente de `tarea3_err.py`.
- **`Tarea_5.py` no se toca** (no se aprobó la excepción a la regla 6): mantiene sus nombres de columnas actuales.
- **Segunda ronda (2026-11-10), sobre `regresion/PROPUESTA_COLUMNAS_UNIDADES.md`:** secciones A–C y E **aprobadas tal cual**. Sensibilidad de `tarea_2`: los 7 parámetros propuestos, en las 121 frecuencias. Sensibilidad de `Tarea_3`: **se vuelve a resolver con el mismo código del barrido principal** (diferencias finitas, un parámetro perturbado a la vez, 1 de cada 4 frecuencias), no con el patrón de P9. `tarea3_err.py`: **descomentar igual**, registrando lo que imprima su verificación.

---

## 4. Etapas

### Etapa 0 — Entorno
- **Objetivo:** entorno FEniCSx con PETSc complejo reproducible desde un archivo.
- **Archivos:** `environment.yml` (raíz, versiones exactas), `regresion/entorno.txt`, `regresion/logs/etapa0_*.log`.
- **Pruebas previas:** `git rev-parse HEAD`; `nproc`; disponibilidad de micromamba/conda-forge; leer objetivo en `tarea_5/resultados_fase2/auditoria/entorno.txt` (dolfinx 0.11.0, PETSc 3.25.6 complejo, gmsh 4.15.2, Python 3.15.2, numpy 2.5.4, scipy 1.18.1).
- **Cambio:** instalar con micromamba desde conda-forge; escribir `environment.yml` con versiones exactas (y build de PETSc complejo); escribir `regresion/entorno.txt` con lo instalado (`micromamba list`, `nproc`, `PETSc.ScalarType`).
- **Pruebas posteriores:** crear un **segundo** entorno nuevo desde `environment.yml`; en él, `PETSc.ScalarType == complex128` y versiones de dolfinx/petsc/petsc4py/gmsh/python/numpy/scipy idénticas a las escritas.
- **Criterio de avance:** el entorno se crea desde el archivo y las 7 versiones coinciden (0 discrepancias); ScalarType complejo.
- **Si falla:** si alguna versión objetivo no está en conda-forge, me detengo y reporto la versión disponible más cercana (no elijo otra por mi cuenta). Segundo fallo de instalación → detención y reporte.
- **Tiempo estimado:** 20–40 min.
- **Resultado (2026-11-09): CUMPLIDO.** micromamba 2.4.0 se descargó de conda-forge (`micro.mamba.pm` está bloqueado por el proxy). Instalación: 38 s, 244 paquetes. Entorno nuevo desde `environment.yml`: 14 s, versiones idénticas (0 diferencias en 10 paquetes + ScalarType `complex128`), y las 244 URL+md5 coinciden con `regresion/entorno_explicito.txt`. Los builds son los mismos de la auditoría de tarea_5. `hash_entorno = 9e7c0b9d…4cd0` (en `regresion/entorno.txt`). Logs: `regresion/logs/etapa0_*.log`.

### Etapa 1 — ¿Corren los scripts tal como están?
- **Objetivo:** saber qué scripts cubiertos terminan sin error en el entorno de la Etapa 0, con tiempo y memoria.
- **Archivos:** `regresion/correr.sh` (o `.py`) que lanza un script en su carpeta de trabajo y mide con `/usr/bin/time -v`; `regresion/.gitignore` (`trabajo/`); `regresion/logs/etapa1/<script>.log`; tabla de tiempos en esta hoja de ruta.
- **Pruebas previas:** `git status` limpio; `md5sum` de todos los `.py` (deben coincidir con los de la sección 1); entorno activo con ScalarType complejo.
- **Cambio:** ninguno en los scripts. Se ejecutan en serie los 11 cubiertos + `test_biot_coeficientes.py`, con `MPLBACKEND=Agg` (y `NO_SHOW=1` donde existe), `Tarea_5.py` con `NOVAL=1 NO_SHOW=1 FREQ_RANGO=200,320,13 PERMEO_CACHE=<vacío>`.
- **Pruebas posteriores:** código de salida 0; los archivos que el script escribe hoy existen; `git status` sigue sin cambios en archivos rastreados; md5 de los `.py` sin cambios.
- **Criterio de avance:** 11/11 terminan sin error (o el usuario decidió qué hacer con los que fallan).
- **Si falla:** si un script falla por cambio de API de DOLFINx (tarea_1 a 3 se escribieron con versiones anteriores), **me detengo y reporto el error exacto**. No porto nada sin aprobación; si se aprueba, el port va en un commit aparte, mínimo, y se anota en "Cambios al código".
- **Tiempo estimado:** 1.5–3 h de cómputo.
- **Resultado (2026-11-10): CUMPLIDO — 12/12 terminan con código 0 sin ningún port.** md5 de los `.py` sin cambios (`regresion/logs/md5_scripts_inicial.txt`), ningún archivo rastreado modificado. Runner: `regresion/correr.py` (tiempo de pared; memoria = ru_maxrss del proceso hijo). Total ≈ 47 min. Logs: `regresion/logs/etapa1/`.

| Script | Tiempo [s] | Memoria máx [GB] | Notas del log |
| --- | ---: | ---: | --- |
| `tarea_4/test_biot_coeficientes.py` | 0.2 | 0.03 | 16 PASA, 0 FALLA |
| `tarea_1/tarea_1.py` | 21.9 | 0.31 | `SyntaxWarning` por `"\O"` en un `print` (l. 110), sin efecto |
| `tarea_3/tarea3_rapido.py` | 60.0 | 1.05 | control η_s=0: A ≈ 9e-12 |
| `tarea_3/tarea3_materiales.py` | 28.2 | 0.45 | control aire: A ≈ 9e-12 |
| `tarea_2/tarea_2.py` | 86.8 | 0.53 | — |
| `tarea_3/Tarea_3.py` | 315.5 | 2.63 | — |
| `tarea_3/tarea3_vidrio.py` | 21.9 | 0.35 | — |
| `tarea_4/Tarea_4.py` | 47.4 | 0.62 | advertencia propia: banda ±1σ poco confiable cerca de ~635 Hz |
| `tarea_4/tarea3_biot.py` | 43.8 | 0.62 | ídem |
| `tarea_5/Tarea_5.py` (13 frec., caché vacío) | 34.3 | 1.36 | F5: 2 AVISO (ya conocidos); F4 PASS |
| `tarea_3/tarea3_err.py` | 517.6 | 2.70 | — |
| `tarea_3/tarea3_diagnostico.py` | 1656.3 | 2.70 | **advertencias propias**: barrido de sensibilidad vs nominal 6.6e-5 rel; líneas base difieren máx \|dR\| = 7.75e-3 (ver P9) |

### Etapa 2 — Piso de ruido
- **Objetivo:** medir cuánto varía la salida de un script entre dos corridas idénticas (MUMPS con hilos puede no ser determinista).
- **Archivos:** `regresion/piso_ruido.py`; `regresion/logs/etapa2/*.log`; `regresion/piso_ruido.csv` (por script: máx. dif. rel. en |R|, fase R, A, frecuencia donde ocurre).
- **Pruebas previas:** las corridas de la Etapa 1 existen y terminaron con código 0.
- **Cambio:** ninguno en los scripts. Dos corridas nuevas (A y B) por script cubierto que ya escribe CSV (8 de 11); se comparan A vs B fila por fila.
- **Pruebas posteriores:** `piso_ruido.py` comparando una salida contra sí misma da exactamente 0.
- **Criterio de avance:** piso medido para cada script con CSV; **si en algún script supera 1e-8 relativo en A, me detengo y reporto.** (Los 3 sin CSV: ver D2.)
- **Si falla:** si falta una columna esperada o difieren las frecuencias, me detengo y lo describo.
- **Tiempo estimado:** 3–6 h de cómputo (2 pasadas).
- **Resultado (2026-11-10): CUMPLIDO.** 8 scripts × 3 corridas idénticas (Etapa 1, `etapa2_A`, `etapa2_B`), comparadas por pares (24 comparaciones, `regresion/logs/etapa2/piso_ruido.log`, `regresion/piso_ruido_pares.csv`). Resumen por script en `regresion/piso_ruido.csv`:

| Script | piso \|R\| (rel) | piso fase R [rad] | piso A (rel) | máx. en cualquier columna (rel) | tolerancia = max(1e-10, 10×piso) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `tarea3_err.py` | 0 | 0 | 0 | 0 | 1e-10 |
| `tarea3_diagnostico.py` | 0 | 0 | 0 | 0 | 1e-10 |
| `tarea3_vidrio.py` | 0 | 0 | 0 | 0 | 1e-10 |
| `tarea3_rapido.py` | 0 | 0 | 0 | 1.3e-9 (`dA_por_c0`, abs 6.6e-16) | 1e-10 |
| `tarea3_materiales.py` | 0 | 0 | 0 | 3.0e-11 (`dA_por_P_0`, abs 1e-14) | 1e-10 |
| `Tarea_4.py` | 0 | 0 | 0 | 6.9e-11 (abs 1e-15) | 1e-10 |
| `tarea3_biot.py` | 0 | 0 | 0 | 7.2e-11 (abs 1e-14) | 1e-10 |
| `Tarea_5.py` (13 frec.) | 0 | 0 | 0 | 1.1e-10 (abs ≤ 5e-16) | 1e-10 |

  Lectura: |R|, fase de R y A son **idénticos en las 11 cifras significativas del CSV** (`%.10e`) en las 3 corridas, es decir, el piso real está por debajo de 5e-11 relativo (la resolución del archivo). Las únicas diferencias están en el último dígito impreso de algunas columnas de sensibilidad (valores muy pequeños, \|Δ\| ≤ 1e-14 absoluto). Criterio de detención (> 1e-8 relativo en A): no se alcanza.
- **Sorpresas:** (1) el contenedor se reinició dos veces durante la etapa; `regresion/etapa2.sh` se hizo reanudable (salta corridas completas y repite solo la interrumpida, borrando su carpeta de trabajo; los logs incompletos quedan como `*.log.incompleto`). (2) `tarea3_diagnostico.py` en `etapa2_B` tardó 2601 s frente a 1656 s en la Etapa 1, con los mismos resultados; probablemente es la máquina después del reinicio. (3) La advertencia de P9 se repite **idéntica** en las 3 corridas: no es ruido, es una diferencia sistemática del método con `fem.Constant`.
- **Líneas base de los lectores con el código original** (para comprobar después de los renombres): `regresion/logs/etapa2/comparar_tmm_original.log` y `regresion/logs/etapa2/validacion_biot_granular_original.log`.

### Etapa 3 — Salida CSV donde falta
- **Objetivo:** que `tarea_1.py`, `tarea_2.py` y `Tarea_3.py` dejen sus arrays ya calculados en CSV.
- **Archivos que se tocan:** solo `tarea_1/tarea_1.py`, `tarea_2/tarea_2.py`, `tarea_3/Tarea_3.py` (líneas agregadas al final).
- **Pruebas previas:** `md5sum` de los tres; corrida de la Etapa 1 disponible (figuras y log).
- **Cambio (solo aditivo, al final del archivo):**
  - `tarea_1.py` → `resultados_tarea1.csv`: `f_Hz`, `p_fondo_Re`, `p_fondo_Im`, `p_fondo_abs` (de `freq`, `p_back`).
  - `tarea_2.py` → `resultados_tarea2.csv`: `f_Hz`, `R_Re`, `R_Im`, `R_abs`, `A [-]` (de `freq`, `R_m`, `A_m`), mismo formato `%.10e` que los CSV existentes.
  - `Tarea_3.py` → `resultados_tarea3_columnas_FSI.csv`: mismas columnas (de `freq`, `R_m`, `A_m`). Nombre distinto de `resultados_tarea3.csv` para no chocar con las variantes.
- **Pruebas posteriores:** `git diff` muestra **solo líneas `+` al final** de cada archivo (verificado con un chequeo automático: ninguna línea `-`, todas las `+` después de la última línea original); las figuras se generan con el mismo nombre; el CSV tiene la misma rejilla `freq` que el código (121, 121 y 61 filas; primer y último valor); dos corridas para medir el piso de ruido de estos tres (D2).
- **Criterio de avance:** diff 100 % aditivo, 3 CSV existen con columnas documentadas en `regresion/README.md`.
- **Si falla:** revierto mi cambio en ese archivo (`git checkout -- <archivo>`) y reporto.
- **Tiempo estimado:** 1 h (edición + 2–3 corridas de los tres).
- **Alcance real (ampliado por el usuario, sección 3.1):** además del CSV de tarea_1/2/Tarea_3, renombres con unidades, Z_s/z_s, Z_c/k_c, Z_c de marco rígido, unidades de los coeficientes de Biot y de las `bandas_*`, sensibilidad nueva en tarea_2 y Tarea_3, bloque de `tarea3_err` descomentado y lectores adaptados. Todo se aplica con `regresion/etapa3_parches.py` (cada reemplazo exige que el texto original aparezca una sola vez); columnas documentadas en `regresion/COLUMNAS.md`. Salidas del código original guardadas en `regresion/referencias_original/` (CSV, parámetros y log de la Etapa 1).
- **Resultado (2026-11-10): CUMPLIDO.** Corridas `etapa3` (10 scripts modificados) y `etapa3_B` (tarea_1/2/Tarea_3), todas con código 0. Verificación `regresion/verificar_etapa3.py` → **sin fallas** (`regresion/logs/etapa3/verificacion.log`):
  - **Valores existentes sin cambio:** en las 7 variantes, todas las columnas antiguas (con su nombre nuevo) contra el código original: \|R\|, fase y A **idénticos**; máximo en cualquier columna = 7.2e-11 relativo (último dígito de una sensibilidad, igual al piso de la Etapa 2). Ninguna columna ni parámetro perdido; los valores de los parámetros son iguales con el nombre nuevo.
  - **Columnas nuevas** recalculadas desde el propio CSV: Z_s desde R ≤ 6.2e-10 relativo; Z_c, k_c desde ρ_eq, K_eq (o Biot_ρ_eq, Biot_K_f) ≤ 6.9e-11. Signos: Re z_s ≥ 1.7e-6 > 0 (pasividad), Re Z_c > 0 e Im k_c < 0 en todos. *Desviación de la propuesta:* allí se puso "< 1e-12", lo que no se puede verificar desde un CSV de 11 cifras; se usó 1e-8 como umbral.
  - **tarea_1/2/Tarea_3:** el archivo original es **prefijo exacto** del nuevo (cambio solo aditivo; `git diff` marca la última línea porque el original no terminaba en salto de línea). La rejilla es `np.linspace(100, 2500, 121/121/61)` y los PNG son **idénticos byte a byte** a los de la Etapa 1.
  - **Sensibilidad nueva:** la línea base de tarea_2 y Tarea_3 (volviendo a resolver con el mismo código) reproduce el barrido principal con diferencia **0.00e+00**. `tarea3_err` descomentado: su propia verificación da 2.6e-8 y máx \|dR\| = 1.0e-4 entre líneas base, e imprime la advertencia de P9 (registrado, como se aprobó).
  - **Lectores:** `comparar_tmm.py` da una salida idéntica a la del código original; `validacion_biot.py granular` (que corre la copia de `tarea_4/tarea3_materiales.py` y `tarea3_biot.py`) da métricas idénticas.
  - **Piso de ruido de tarea_1/2/Tarea_3** (2 corridas, D2): 0 en \|p\|, fase de p, \|R\|, fase de R y A, y en todas las columnas. `regresion/piso_ruido.csv` ya tiene los 11 scripts.
  - **Tiempos con los agregados:** tarea_2 87 → 983 s; Tarea_3 316 → 1227 s; `tarea3_err` 518 → 2010 s (bloque de sensibilidad activo); el resto sin cambio apreciable.

### Etapa 4 — Referencias
- **Objetivo:** una referencia congelada por script cubierto.
- **Archivos:** `regresion/referencias/<tarea>/<script>/` con: CSV de resultados, CSV de parámetros (si el script lo escribe), log de la corrida, `meta.json` (commit, hash del entorno = sha256 de `micromamba list --explicit`, variables de entorno usadas, comando, tiempo, memoria, frecuencias, tolerancia).
- **Pruebas previas:** Etapas 2 y 3 cumplidas; `git status` limpio salvo lo nuevo de `regresion/`.
- **Cambio:** ninguno en los scripts. Corrida de referencia de cada uno (la corrida A de la Etapa 2 puede usarse si el commit no cambió; para tarea_1/2/Tarea_3, la de la Etapa 3). `Tarea_5.py` con `NOVAL=1 NO_SHOW=1 FREQ_RANGO=200,320,13` y `PERMEO_CACHE` vacío.
- **Pruebas posteriores:** 11 carpetas de referencia; cada `meta.json` tiene commit y hash de entorno; número de filas = número de frecuencias.
- **Criterio de avance:** 11/11 referencias con hash de commit y de entorno.
- **Si falla:** me detengo y reporto qué falta.
- **Tiempo estimado:** 30 min (si se reutilizan corridas) a 3 h (si hay que repetirlas).
- **Resultado (2026-11-10): CUMPLIDO — 11/11 referencias** en `regresion/referencias/<tarea>/<script>/`, creadas con `regresion/crear_referencias.py` (`regresion/logs/etapa4.log`). Cada una tiene el CSV de resultados, el de parámetros (excepto tarea_1, que no lo escribe), `corrida.log` y `meta.json`. El `meta.json` registra: commit `7a832f7` y último commit que tocó el script, md5 del script, `hash_entorno = 9e7c0b9d…4cd0`, variables de entorno, comando, tiempo, memoria, rejilla de frecuencias, piso de ruido y tolerancia (1e-10 en las 11). Se reutilizaron las corridas `etapa3` (10 scripts modificados, código idéntico al del commit) y `etapa2_A` para `Tarea_5.py` (13 frecuencias 200–320 Hz, `NOVAL=1`, caché vacío; md5 igual al de `main`). Tamaño total: 1.1 MB.

### Etapa 5 — Prueba de regresión
- **Objetivo:** `regresion/comparar.py` que corre un script (o lee una salida nueva) y la compara fila por fila con su referencia.
- **Archivos:** `regresion/comparar.py`, `regresion/README.md`, `regresion/logs/etapa5/*.log`.
- **Pruebas previas:** referencias de la Etapa 4 presentes.
- **Cambio:** script nuevo. Reporta máx. diferencia relativa en |R|, fase de R y A (|p| y fase de p en tarea_1) y la frecuencia/fila donde ocurre. Tolerancia por script = `max(1e-10, 10 × piso de ruido medido)`, escrita en `meta.json` de la referencia. Código de salida ≠ 0 si falla.
- **Pruebas posteriores:** (a) referencia contra sí misma → diferencias 0, pasa; (b) copia con `A × (1 + 1e-6)` en una fila → falla y señala esa fila; (c) volver a correr un script real (el más rápido de los cubiertos, más uno FSI) → pasa.
- **Criterio de avance:** (a), (b) y (c) dan lo esperado.
- **Si falla:** corrijo `comparar.py` (no los scripts) y repito; segundo fallo → detención y reporte.
- **Tiempo estimado:** 1–1.5 h.
- **Resultado (2026-11-10): CUMPLIDO.** `regresion/comparar.py` + `regresion/README.md`. Logs en `regresion/logs/etapa5/`.
  - **(a)** las 11 referencias contra sí mismas: **11/11 PASA**, las 32 métricas exactamente 0 y ninguna columna informativa distinta de 0. *Corrección durante la prueba:* la primera versión medía la fase como angle(R_nueva/R_ref), que da ~5e-17 en vez de 0 por redondeo. Se cambió a la diferencia de ángulos envuelta (0 exacto) y se repitieron (a), (b) y (c).
  - **(b)** salida modificada a propósito: A × (1 + 1e-6) en la fila 37 de `tarea3_materiales` → **FALLA**, "A (rel) = 1.000e-06 > 1e-10 en la fila 37 (f = 436.364 Hz)", código 1. Prueba extra: \|p_fondo\| × (1 + 1e-6) en la fila 50 de `tarea_1` → FALLA en la fila 50 (1100 Hz).
  - **(c)** se volvieron a correr 5 scripts reales con `--correr` (`tarea3_vidrio`, `tarea_1`, `Tarea_5` con caché vacío, `tarea3_rapido` FSI y `Tarea_4` Biot): **5/5 PASA**, \|R\|, fase y A = 0. En columnas informativas, el máximo es 1.3e-10 relativo (último dígito de una sensibilidad).

### Etapa 6 — Cierre
- **Objetivo:** documentar y abrir PR `referencias-regresion` → `main` (sin merge).
- **Archivos:** `README.md` raíz (sección "Regresión" agregada), esta hoja de ruta (tablas finales).
- **Pruebas previas:** Etapas 0–5 cumplidas; `git diff main --stat` revisado: solo `regresion/`, `environment.yml`, `README.md` y las líneas agregadas al final de los 3 scripts.
- **Cambio:** sección README; PR con tabla de cubiertos/no cubiertos (y por qué), tiempos, piso de ruido y tabla "Cambios al código".
- **Pruebas posteriores:** el PR existe, apunta a `main`, no está mergeado.
- **Criterio de avance:** PR abierto con las 4 tablas.
- **Tiempo estimado:** 30 min.

---

### Anexo a la Etapa 3 — Inventario de magnitudes y unidades (base de la sección 3.1)
- Por decisión del usuario se ejecuta **dentro de la Etapa 3** (ver 3.1). El detalle de columnas nuevas y nombres con unidades se presenta antes de editar.
- **Inventario (verificado leyendo el código):**

| Script | R | A | Error / sensibilidad | Z de superficie | Z característica |
| --- | --- | --- | --- | --- | --- |
| `tarea_1.py` | no aplica (no hay muestra ni micrófonos; pared rígida) | no aplica | no hay | no aplica en la pared rígida | no aplica (aire: ρ0c0, constante) |
| `tarea_2.py` | calculada, no guardada (Etapa 3) | ídem | **no hay** | **falta** | **falta** (ρ_eq, K_eq JCAL se calculan por frecuencia pero solo queda el último valor) |
| `Tarea_3.py` | calculada, no guardada (Etapa 3) | ídem | **no hay** | **falta** | no aplica (sólido elástico, sin fluido equivalente) |
| `tarea3_err.py` | sí | sí | **bloque comentado** | **falta** | no aplica |
| `tarea3_diagnostico.py` | sí | sí | sí | **falta** | no aplica |
| `tarea3_vidrio.py` | sí | sí | sí | **falta** | **falta** (ρ_eq, K_eq ya están en el CSV) |
| `tarea3_rapido.py` | sí | sí | sí | **falta** | no aplica |
| `tarea3_materiales.py` (×2 copias) | sí | sí | sí | **falta** | **falta** en modos `granular`/`delany_bazley` (ρ_eq, K_eq ya están) |
| `Tarea_4.py` / `tarea3_biot.py` | sí | sí | sí | **falta** | a decidir (Biot no tiene una única Zc) |
| `Tarea_5.py` | sí | sí | sí (solo constantes del aire) | **falta** | **falta** (ρ_eq, C_eq ya están). **Regla 6: tarea_5 no se toca** |

- **Unidades faltantes (sin corchetes):** columnas `f_Hz`, `p_mic*_Re/Im/abs` [Pa], `H12_*` [-], `R_*` [-]; parámetros `<k> (nominal)` (ρ0 [kg/m³], c0 [m/s], E_s [Pa], ν_s [-], ρ_s [kg/m³], η_s [-], a [m], φ [-], η [Pa·s], κ [W/(m·K)], c_p [J/(kg·K)], γ [-], P_0 [Pa], σ [N·s/m⁴], α∞ [-], Λ, Λ' [m], k0' [m²], ρ1 [kg/m³], Ks [Pa]); `FSI [-]` ya la tiene. **Atención:** `validacion_biot.py` y `comparar_tmm.py` leen por nombre `f_Hz`, `R_Re`, `R_Im`, `A [-]`, `<k> (nominal)` y `c0 [m/s]`: renombrar columnas los rompe.
- Pruebas, criterio y tiempo: se definen al aprobar los ítems (cada adición: diff solo aditivo + `comparar.py` sobre las columnas existentes pasa).

---

## 5. Cambios al código (se llena durante la sesión)

| Archivo | Cambio | Etapa | Commit |
| --- | --- | --- | --- |
| `tarea_1/tarea_1.py` | agregado al final: `resultados_tarea1.csv` (f, p_fondo) | 3 | ver commit de la Etapa 3 |
| `tarea_2/tarea_2.py` | agregado al final: CSV de resultados y parámetros, Z_s, z_s, ρ_eq, K_eq, Z_c, k_c, sensibilidad JCAL (7 parámetros) | 3 | ídem |
| `tarea_3/Tarea_3.py` | agregado al final: CSV de resultados y parámetros, Z_s, z_s, sensibilidad (6 parámetros, volviendo a resolver) | 3 | ídem |
| `tarea_3/tarea3_err.py` | **modifica líneas** (aprobado): bloque de sensibilidad descomentado; renombres con unidad; Z_s, z_s | 3 | ídem |
| `tarea_3/tarea3_diagnostico.py`, `tarea3_rapido.py` | **modifica líneas** (aprobado): renombres con unidad; Z_s, z_s | 3 | ídem |
| `tarea_3/tarea3_vidrio.py`, `tarea_3/tarea3_materiales.py` = `tarea_4/tarea3_materiales.py` | **modifica líneas** (aprobado): renombres; Z_s, z_s, Z_c, k_c | 3 | ídem |
| `tarea_4/Tarea_4.py`, `tarea_4/tarea3_biot.py` | **modifica líneas** (aprobado): renombres (incluye `Biot_*` y `bandas_*`); Z_s, z_s; Z_c y k_c de marco rígido | 3 | ídem |
| `tarea_4/validacion_biot.py`, `tarea_4/comparar_tmm.py` | **modifica líneas** (aprobado): leen los nombres nuevos (y los antiguos) | 3 | ídem |
| (ninguno) | `tarea_5/` sin cambios; `tarea3_err_prueba.py`, `codigo_1.py` sin cambios | — | — |
| `tarea_3/tarea3_err_prueba.py` | eliminado con `git rm`: ningún script lo usaba (P1/P10) | limpieza de variantes | ver commit del Paso 2 |
| `tarea_3/tarea3_err.py` y `regresion/referencias/tarea_3/tarea3_err/` | eliminados con `git rm` (aprobado por el usuario): `eta_s = 2000` era un valor de prueba; con el oficial 0.12 el script es `tarea3_diagnostico.py` sin el diagnóstico (mismos CSV). Entrada quitada de `crear_referencias.py` | rama `factor-perdida` | `regresion/diagnostico_eta_s/INFORME.md` |

## 6. Pendientes detectados (fuera de alcance, no se tocan)

- **P1.** `tarea3_err_prueba.py` es copia exacta de `tarea3_err.py`. **Resuelto:** archivo eliminado en la limpieza de variantes (rama `claude/limpieza-variantes-dptt15`, `regresion/logs/limpieza_variantes/`); ningún `.py` ni `.sh` lo usaba.
- **P2.** `Tarea_4.py` y `tarea3_biot.py` son el mismo script salvo el material por defecto (y dos líneas cosméticas); el comentario de uso de `Tarea_4.py` todavía dice `python tarea3_biot.py`. **Comentario corregido** (limpieza de variantes): ahora dice `python Tarea_4.py` y explica la equivalencia con `tarea3_biot.py`. Las dos variantes están documentadas en `tarea_4/VARIANTES.md`. Las dos copias siguen en el repo: elegir la oficial queda para el autor; `validacion_biot.py` llama a `tarea3_biot.py` por su nombre.
- **P3.** Los encabezados de `tarea3_rapido.py` y `tarea3_materiales.py` dicen "mismos resultados que `tarea3_err.py`", pero `tarea3_err.py` usa `eta_s = 2000` y `tarea3_rapido.py` usa `eta_s = 0.12` (igual que `tarea3_diagnostico.py`). La afirmación correspondería a `tarea3_diagnostico.py`. A verificar con las referencias, no se corrige. (2026-11-11: `tarea3_rapido.py` usa λ y μ intercambiados en su barrido principal; ver P11 y `regresion/diagnostico_p9/INFORME.md`.) **Resuelto (limpieza de variantes, `regresion/logs/limpieza_variantes/`):** con las referencias actuales, `tarea3_rapido` coincide con `tarea3_diagnostico` (máx \|dR\| = 1.0e-11). Difiere de `tarea3_err` en máx \|dR\| = 3.0e-3 y máx \|dA\| = 4.2e-3, solo por `eta_s`. Las cifras 7.9e-3 y 1.6e-2 eran las de antes de la corrección de `lame()`. Los encabezados de `tarea3_rapido.py` y de las dos copias de `tarea3_materiales.py` se corrigieron solo en comentarios (AST idéntico, `verificar_ast.py`).
- **P4.** `codigo_1.py` no escribe ningún archivo; si se quiere cubrir, haría falta autorizar un CSV al final.
- **P5.** `permeo_diseno.py` escribe en el `cwd` con los mismos nombres que archivos rastreados en `tarea_5/resultados_fase2/`; correrlo desde esa carpeta los sobrescribiría.
- **P6.** `tarea_1.py`, `tarea_2.py`, `Tarea_3.py` y varias variantes de `tarea_3` llaman `plt.show()` sin la guarda `NO_SHOW` que sí tienen `Tarea_4/5`. **Resuelto para `tarea_1.py`, `tarea_2.py`, `Tarea_3.py` y `tarea3_rapido.py`** (rama `config-entorno`: `089148a`, `9dea7e6`, `e77da93`, `acda164`): `plt.show()` bajo `NO_SHOW`. **Pendiente** (fuera de alcance por decisión del usuario): `tarea3_diagnostico.py`, `tarea3_materiales.py` (y su copia en `tarea_4`) y `tarea3_vidrio.py` siguen sin la guarda.
- **P7.** Las variantes de `tarea_3` escriben archivos con el mismo nombre en la misma carpeta (hecho 2). Documentado en `tarea_3/VARIANTES.md` junto con el propósito, el material, `eta_s`, las columnas y la referencia de cada variante; la columna "Oficial" queda para el autor. El código no cambia. **Resuelto en parte** (`089148a`, `9dea7e6`, `e77da93`, `acda164`): los cuatro scripts agregan sufijo a `.msh`, `.png` y `.csv` solo cuando se define `FREQ_RANGO`, `NFREQ` o `MALLA_FACTOR`≠1 (`NOSUF=1` lo anula); los nombres por defecto no cambian. **Sigue pendiente** que `tarea3_diagnostico.py` y `tarea3_rapido.py` compartan nombres por defecto (decisión del usuario: solo documentarlo).
- **P8.** `tarea_1.py` l. 110: `"\Omega_f"` en un string normal da `SyntaxWarning` (invalid escape) con Python 3.15; solo afecta a un mensaje impreso. **Resuelto** en `089148a`: cadena cruda `r"..."` en la línea 110; el texto impreso no cambia y `python -W error` ya no da `SyntaxError`.
- **P9.** `tarea3_diagnostico.py` (y por construcción el bloque comentado de `tarea3_err.py`): su propia verificación avisa que el barrido de sensibilidad con `fem.Constant` no reproduce el barrido principal (6.6e-5 relativo en p_mic1; máx \|dR\| = 7.75e-3). Relevante para la sensibilidad nueva de `Tarea_3.py` (sección 3.1): **no se copiará ese patrón sin resolver por qué difiere**.
- **P10.** Desde la Etapa 3, `tarea3_err_prueba.py` ya **no** es copia idéntica de `tarea3_err.py` (conserva los nombres antiguos y el bloque comentado). Además de los nombres de columna y de parámetro sin unidad, tenía comentado todo el bloque de sensibilidades (no solo la verificación) y no escribía `Zs`/`zs`. **Resuelto:** archivo eliminado (ver P1).
- **P11.** La advertencia de P9 aparece **idéntica** en las 3 corridas de `tarea3_diagnostico.py` y también en `tarea3_err.py` descomentado (máx \|dR\| = 1.0e-4): es sistemática (formas con `fem.Constant` frente a constantes compiladas en un sistema FSI mal condicionado), no es ruido. El método de "volver a resolver" usado en `Tarea_3.py` no la tiene (0.00e+00).
  - **Diagnóstico (2026-11-11, `regresion/diagnostico_p9/INFORME.md`):** la hipótesis de condicionamiento no se sostiene. La causa es que `barrido_sens` lee `lame()`, que devuelve (λ, μ), como (μ, λ): la forma con `fem.Constant` se ensambla con los parámetros de Lamé intercambiados. Con el orden correcto reproduce el barrido principal con \|dR\| ≤ 2.2e-12. El mismo patrón está en `tarea3_rapido.py` y `tarea3_materiales.py`, donde afecta al barrido principal (materiales elásticos), y explica P3. **Corregido el 2026-11-11** (sección 8 del informe): `tarea3_rapido` ahora coincide con `tarea3_diagnostico` (\|dR\| ≤ 1.0e-11); referencias de `tarea3_diagnostico`, `tarea3_err` y `tarea3_rapido` regeneradas en un commit aparte.
- **P12.** `Tarea_5.py` conserva los nombres de columna sin unidad: hay dos convenciones en el repo hasta que se apruebe tocar tarea_5.
- **P13.** (2026-11-11, `regresion/diagnostico_c0/INFORME.md`) El pico de `dA_por_c0(+1sigma)` de `tarea3_rapido.py` a 881.8 Hz (−1.31, y `A_err_std` = 1.31) no es un error de la derivada: el script extrapola p linealmente a +1σ y evalúa R y A de forma no lineal sobre `p + dp`. Cerca de la resonancia acústica angosta de 884.5 Hz, `p + dp` casi se anula. Además, `1 − \|R + dR\|²` incluye el término \|dR\|², que domina cuando dR es casi un giro de fase. Linealizando R y A coincide con la resolución completa (0.1 % en dA en el pico). El mismo patrón está en `tarea3_materiales`, `Tarea_4`, `tarea3_biot` y `Tarea_5` (no verificados). **Linealización aplicada el 2026-11-11 en `tarea3_rapido` y `tarea3_materiales`** (sección 6 del informe; el camino granular de `materiales` también estaba afectado: ρ0, γ y P0 con errores de 300 a 640 %, ahora ≤ 1.4 %). Referencias de `tarea3_rapido` y `tarea3_materiales` regeneradas en un commit aparte; `Tarea_4`, `tarea3_biot` y `Tarea_5` sin tocar.
