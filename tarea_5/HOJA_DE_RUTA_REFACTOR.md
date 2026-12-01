# Hoja de ruta: refactorización de `tarea_5/Tarea_5.py`

Rama: `refactor-tarea5`, creada desde `main` @ `1527149` (merge de `referencias-regresion`). Sin merge a `main`.

## Decisiones del usuario (2026-11-10)
| Tema | Decisión |
| --- | --- |
| Alcance | **Solo `Tarea_5.py`**. Los módulos `permeo_*`, `biot_coeficientes.py`, `tarea_4` y el resto no se tocan. |
| Equivalencia | **Idéntico**: \|R\|, fase de R y A dentro de 1e-10 (piso medido 0). Si un cambio mueve los números, se reporta y se revierte. |
| Columnas | **Pasar a nombres con unidad** (P12), como en tarea_1 a tarea_4. |
| Cobertura | **Ampliar antes de refactorizar**: referencias de más configuraciones de `Tarea_5.py` y de `permeo_validar.py --test`. |

## Reglas
1. No cambia física, parámetros, mallas, frecuencias, solvers, tolerancias ni la interfaz (variables de entorno, nombres de archivos, líneas impresas que lee `permeo_validar.py`).
2. Un paso de refactorización = un commit. Después de cada paso se corre la regresión de tarea_5 completa. Dos fallos seguidos en un paso → me detengo y reporto.
3. El renombre de columnas va **al final y en un commit aparte**, después de demostrar que la refactorización da salidas idénticas con los nombres viejos.
4. No se tocan los CSV y PNG ya guardados en `tarea_5/resultados_fase2/` ni los scripts de `auditoria/`: son registros históricos.
5. Todo número citado sale de una corrida de esta sesión, con su log en `regresion/logs/refactor_t5/`.

## Diagnóstico de `Tarea_5.py` (517 líneas)
- Es un script plano: todo el estado es global y la configuración se lee de **~20 variables de entorno** en distintos puntos del archivo (`GEOMETRIA`, `FREQ_RANGO`, `NFREQ`, `MATERIAL`, `PERMEO_MORF`, `PERMEO_MOTOR`, `BASE_POROSA`, `PELICULA`, `PERMEO_ESCALA`, `TERMICO`, `NMODOS`, `PERMEO_MALLA_CELDA`, `PERMEO_E`, `PERMEO_T`, `MALLA_FACTOR`, `NOSUF`, `NOVAL`, `COMPARAR_CIERRES`, `PERMEO_CACHE`, `PERMEO_PHI`, `NO_SHOW`).
- Geometría, malla, micrófonos y procesamiento ISO 10534-2 copiados de `Tarea_4.py`.
- R se calcula con **dos funciones casi iguales**: `calc_R_1` (escalar, para sensibilidad y controles) y `R_A` (arreglo).
- Funciones que dependen de globales: `coefs`, `ensamblar_sistema`, `nuevo_ksp` (con `global _ksp`), `leer_mics`, `rhs_sens`, `barrido`.
- Restos sin efecto: `import tempfile` sin uso, `if rank == 0 or True:`, `fluido = None` antes de asignarlo.
- No hay `main()` ni `if __name__ == '__main__'`; las validaciones F1–F5, el CSV y las figuras están mezclados con el cálculo.
- **Contratos externos que hay que conservar:** (a) `permeo_validar.py` (puerta F) lanza `Tarea_5.py` como subproceso y busca con regex las líneas `[F1] Control SIN PÉRDIDAS … [..]`, `[F1] Control columnas de AIRE … [..]`, `[F2] max |A_FEM - A_TMM| = …`, `[F3] max |A_elástica - A_rígida| = … (a … Hz); max |A_elástica - A_sin| = …`, `[F4] pasividad 0 <= alpha <= 1: …` y las tres de F5. (b) Nombres de archivo de salida con `SUF`/`SUF_CSV`. (c) `PERMEO_CACHE` y la caché de tablas de celda.

---

## Etapa 0 — Entorno
- **Objetivo:** el mismo entorno de las referencias (hash `9e7c0b9d…4cd0`).
- **Pruebas previas:** existe `/tmp/claude-0/mm/envs/fx_desde_yml`; si no, crearlo desde `environment.yml`.
- **Pruebas posteriores:** versiones y `PETSc.ScalarType = complex128`; hash de la lista explícita igual al de `regresion/entorno.txt`.
- **Avance si:** el hash coincide. **Tiempo:** 5 min (40 min si hay que reinstalar).
- **Resultado (2026-11-10): CUMPLIDO.** El entorno `/tmp/claude-0/mm/envs/fx_desde_yml` seguía disponible. Las 10 versiones coinciden, `PETSc.ScalarType = complex128`, `hash_entorno = 9e7c0b9d…4cd0` (igual al de las referencias) y los 244 paquetes son idénticos a `regresion/entorno_explicito.txt`. El md5 de `tarea_5/*.py` es igual al de `main`. `mpirun -n 2` (MPICH 5.0.1) funciona: 2 procesos, complex128 (necesario para C10). Log: `regresion/logs/refactor_t5/etapa0.log`.

## Etapa 1 — Ampliar la cobertura de regresión de tarea_5
- **Objetivo:** referencias que ejerciten todas las ramas de `Tarea_5.py`, comparadas con un criterio más estricto que el de `regresion/comparar.py`.
- **Archivos nuevos:** `regresion/comparar_tarea5.py`, `regresion/referencias_tarea5/<caso>/`, `regresion/logs/refactor_t5/`.
- **Comparador `comparar_tarea5.py`** (para cada caso):
  1. **Todas** las columnas de todos los CSV (no solo \|R\|, fase y A), con mapeo nombre viejo → nombre nuevo para la Etapa 3.
  2. `parametros_*.csv`: mismos parámetros y valores.
  3. **Salida impresa**: las líneas `[F1]…[F5]`, `[E]`, `[F2]`, `[F3]`, `ADVERTENCIA`, `CSV guardados`, `Resumen` deben ser idénticas (se ignoran tiempos, memoria y mensajes de gmsh/progreso).
  4. Lista de archivos escritos (nombres) idéntica; md5 de los PNG informativo.
  - Tolerancia por columna = max(1e-10, 10 × piso medido para ese caso).
- **Casos (propuesta)** — tiempos a medir:

| Caso | Variables de entorno | Ramas que ejercita |
| --- | --- | --- |
| C1 defecto completo | (ninguna) — 100 frec. 100–1000 Hz | validaciones F1, F3 (3 cierres), F4, F5, sensibilidad, figura de comparación de cierres |
| C2 capa1d | `GEOMETRIA=capa1d FREQ_RANGO=100,1000,19 COMPARAR_CIERRES=1` | F2 (FEM vs TMM), geometría 1D; es la configuración de la puerta F |
| C3 cerrada | `PERMEO_MORF=cerrada FREQ_RANGO=100,1000,19` | morfología cerrada (F3 omitida) |
| C4 dead_end | `PERMEO_MORF=dead_end FREQ_RANGO=100,1000,19` | morfología dead_end |
| C5 mixta | `PERMEO_MORF=mixta FREQ_RANGO=100,1000,19` | morfología mixta |
| C6 asintótico | `PERMEO_MOTOR=asintotico BASE_POROSA=espuma_blanda FREQ_RANGO=100,1000,19` | motor asintótico, nota F5 |
| C7 celda WM | `MATERIAL=permeo_wm FREQ_RANGO=100,1000,19 NOVAL=1` | otra celda de los papers |
| C8 opciones | `PERMEO_T=1 TERMICO=lafarge NMODOS=6 PERMEO_ESCALA=0.5 FREQ_RANGO=200,320,7 NOVAL=1` | sufijos de archivo, modelo térmico, escala (nota F5) |
| C9 nombres | `NOSUF=1 MALLA_FACTOR=1.5 NFREQ=3 NOVAL=1` | `NOSUF`, `MALLA_FACTOR`, `NFREQ` |
| C10 MPI | `mpirun -n 2`, `FREQ_RANGO=200,320,7 NOVAL=1` | ramas `rank`/`comm` (solo si la corrida en serie y la de 2 procesos dan lo mismo hoy; si no, se documenta y se compara MPI contra MPI) |
| C11 suite | `permeo_validar.py --test` (110 filas) | puertas A–F; se compara la tabla `permeo_validacion.csv` (valor y PASS/FAIL por fila) con una corrida de esta sesión |

- **Pruebas previas:** md5 de `tarea_5/*.py` igual al de `main`; `git status` limpio.
- **Cambio:** ninguno en `tarea_5/`. Cada caso se corre **dos veces** (piso de ruido) con caché vacío (`PERMEO_CACHE` nuevo por corrida).
- **Pruebas posteriores:** (a) cada referencia contra sí misma → 0; (b) una salida alterada (A × (1+1e-6) en una fila, y una línea `[F4]` cambiada) → falla y lo señala; (c) la corrida B pasa contra la A.
- **Avance si:** 11 casos con referencia, piso medido y (a)(b)(c) correctos. Si algún piso supera 1e-8 en A, me detengo.
- **Si falla:** si un caso no corre hoy (por ejemplo C10 por MPI), lo reporto y espero instrucciones; no se corrige `Tarea_5.py` en esta etapa.
- **Tiempo:** 3–4 h de cómputo (dos pasadas + suite de 80 min).
- **Resultado (2026-11-10): CUMPLIDO**, con dos decisiones del usuario tomadas durante la etapa (ver abajo). 13 referencias en `regresion/referencias_tarea5/` (904 KB), comparador `regresion/comparar_tarea5.py`, driver `regresion/casos_tarea5.py`, logs en `regresion/logs/refactor_t5/`.

  **Sorpresa 1 — C10 (MPI) no corre hoy.** Con `mpirun -n 2` falla `permeo_celda.py` (fuera del alcance): arma una matriz PETSc serial desde CSR de scipy con `COMM_WORLD` → `ValueError: size(I) is 131829, expected 65915` (`C10_mpi_hoy_falla.log`). Si la tabla de celda se calcula antes en serie, la corrida MPI lee la caché y da el **mismo** \|R\| y A que en serie (0.0; `C10_mpi_con_cache_serie.log`). **Decisión del usuario:** C10 con la tabla de celda precalculada en serie.

  **Sorpresa 2 — con caché vacía el piso no es 0.** Cada corrida recalcula la tabla de celda (`permeo_celda.py`), que varía entre 1e-13 y 5e-12 de una corrida a otra; eso llega a A (A vs B: C3 = 1.7e-9 a 100 Hz, donde A = 6e-4; C8 = 9.2e-10; C1 = 6.8e-11; \|R\| ≤ 1.8e-15; `piso_C1-C9.log`). `Tarea_5.py` por sí mismo es reproducible si lee una tabla fija. **Decisión del usuario:** verificación principal con **caché fija** (tablas CSV congeladas de la pasada A en `referencias_tarea5/<caso>/cache_tablas/`; las mallas `.msh` de la celda se regeneran en cada corrida) y tolerancia 1e-10; además C1v y C2v (C1 y C2 con caché vacía) para cubrir el cálculo de la tabla.

  **Piso de ruido** (`regresion/referencias_tarea5/piso_ruido.csv`; dos corridas independientes por caso):

| Caso | Caché | Tiempo [s] | Piso \|R\|/fase/A | Piso demás columnas | Piso líneas impresas | Tolerancia principal / columnas |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| C1 defecto completo | fija | 220 | 0 | 4.5e-10 | 0 | 1e-10 / 4.5e-9 |
| C2 capa1d | fija | 8 | 0 | 2.5e-10 | 0 | 1e-10 / 2.5e-9 |
| C3 cerrada | fija | 5 | 0 | 1.9e-9 (`dR_abs_por_rho0`) | 0 | 1e-10 / 1.9e-8 |
| C4 dead_end | fija | 10 | 0 | 3.1e-10 | 0 | 1e-10 / 3.1e-9 |
| C5 mixta | fija | 10 | 0 | 2.5e-10 | 0 | 1e-10 / 2.5e-9 |
| C6 asintótico | fija (sin tablas) | 5 | 0 | 0 | 0 | 1e-10 / 1e-9 |
| C7 celda WM | fija | 5 | 0 | 7.9e-11 | 0 | 1e-10 / 1e-9 |
| C8 opciones | fija | 4 | 0 | 2.7e-11 | 0 | 1e-10 / 1e-9 |
| C9 nombres | fija | 7 | 0 | 0 | 0 | 1e-10 / 1e-9 |
| C10 MPI (2 proc.) | fija | 8 | 0 | 1.4e-11 | 0 | 1e-10 / 1e-9 |
| C1v defecto completo | vacía | 591 | 6.8e-11 | 4.1e-9 | 0 | 6.8e-10 / 4.1e-8 |
| C2v capa1d | vacía | 115 | 0 | 1.8e-8 | 0 | 1e-10 / 1.8e-7 |
| C11 suite (110 filas, 1 FAIL = D7) | — | 4190 | 1.5e-11 | 1.3e-9 | 0 | 1.5e-10 / 1.3e-8 |

  - **C11:** A y B dan el mismo PASS/FAIL en las 110 filas (único FAIL: D7, el documentado); solo cambia un valor, D2 "identidad de energía", 2.2e-14 vs 2.5e-14 (redondeo de máquina). El comparador trata como iguales los números **dentro de texto** con \|x\| < 1e-10 en ambos lados (el PASS/FAIL se compara exacto); las columnas numéricas de los CSV no tienen esa excepción. El código de salida esperado de C11 es 1 (por D7).
  - **Pruebas del comparador:** (a) cada referencia contra su pasada de origen: 13/13 PASA, todas las métricas exactamente 0. (b) salidas alteradas a propósito: A × (1+1e-6) en la fila 5 de C3 → FALLA en esa fila (350 Hz); línea `[F4]` cambiada de PASS a FAIL en C4 → FALLA mostrando las dos líneas; un PNG borrado en C5 → FALLA "faltan [...]". (c) corridas independientes (FB para C1–C10; B para C1v, C2v, C11) contra las referencias: 13/13 PASA.
  - **Herramientas agregadas:** `correr.py` acepta argumentos del script (`-- --test`) y `MPI_N=<n>`; `casos_tarea5.py` (casos, driver reanudable, `--cache-fija`); `congelar_cache_tarea5.py`; `comparar_tarea5.py` (`piso`, `congelar`, `ref`, `ref-dir`).
  - **Consecuencia para la Etapa 2:** C1–C10 con caché fija tardan **4.7 min** en total, así que se corren después de **cada** paso; C1v, C2v y C11 (≈ 85 min) después de R4 y al final.
  - **Reinicio del proceso durante la etapa:** C11 B y la cola de C10 se interrumpieron; se relanzaron con el driver reanudable.

## Etapa 2 — Refactorización (sin cambiar ninguna salida)
Cada paso: cambio → `python -m py_compile` → los 11 casos con `comparar_tarea5.py` → commit. Orden pensado para que cada paso sea pequeño y reversible:

| Paso | Cambio | Riesgo numérico |
| --- | --- | --- |
| R1 | Quitar código muerto (`import tempfile`, `or True`, `fluido = None`) | ninguno |
| R2 | Configuración: leer **todas** las variables de entorno en una función `leer_config()` → objeto `Config` (dataclass) con los mismos valores por defecto, `SUF` y `SUF_CSV` | ninguno (mismos valores) |
| R3 | Geometría, micrófonos y malla gmsh en funciones (`geometria(cfg)`, `construir_malla(cfg, ...)`) | ninguno si el orden de llamadas a gmsh es el mismo |
| R4 | Sistema FEM sin globales: clase `SistemaTubo` (matrices base, `A`, KSP único, sondas de micrófonos, `ensamblar`, `resolver`, `barrido`) | bajo: mismo orden de `axpy` y del solver; se verifica |
| R5 | Un solo procesamiento ISO 10534-2 (`reflexion(p1, p2, f)`) en lugar de `calc_R_1` + `R_A` | **a verificar**: las expresiones son iguales, pero si cambia el orden de operaciones puede moverse el último bit; si pasa, se deja como estaba |
| R6 | Validaciones F1–F5 y E en funciones que imprimen **exactamente** las mismas líneas | ninguno |
| R7 | Salidas (CSV, parámetros, figuras) en funciones; `main()` y `if __name__ == '__main__':` | ninguno |
| R8 | Docstrings y comentarios actualizados (sin cambiar código) | ninguno |

- **Avance de cada paso si:** los 11 casos pasan con el comparador estricto (todas las columnas, parámetros, líneas impresas, nombres de archivo).
- **Tiempo:** 1–2 h de edición + ~1.5 h de cómputo por pasada completa. Para acortar, entre pasos intermedios corro los casos rápidos (C2, C8, C9 y C1 con 13 frecuencias) y los 11 completos después de R4 y al final.
- **Resultado (2026-11-10):** ver "Resultado de la Etapa 2" abajo.

### Resultado de la Etapa 2
Cada paso: cambio → `py_compile` → `regresion/verificar_paso_t5.sh <paso>` (C1–C10 con caché fija contra `regresion/referencias_tarea5/`) → commit. Logs en `regresion/logs/refactor_t5/<paso>/`. Los reemplazos de nombres de R2–R4 se hicieron con un script; desde R3, con `tokenize`, para no tocar textos ni comentarios.

| Paso | Commit | Cambio | C1–C10 (caché fija) | \|R\|, fase, A | Completo (C1v, C2v, C11) |
| --- | --- | --- | --- | --- | --- |
| R1 | `1d8aaf1` | código muerto fuera (`import tempfile`, `or True`, `fluido = None`) | 10/10 PASA | dentro de 1e-10 | — |
| R2 | `6cdb6ef` | `Config` + `leer_config()`: todas las variables de entorno en un lugar; `VALIDAR` (sin uso) fuera | 10/10 PASA | dentro de 1e-10 | — |
| R3 | `cc8cdf8` | `Geometria` + `geometria(cfg)`; `construir_malla(geo, comm)` | 10/10 PASA | dentro de 1e-10 | — |
| R4 | `e1109f6` | clase `SistemaTubo` (matrices, A(w), KSP único, sondas, `barrido`) sin globales | 10/10 PASA (incluido C10 MPI) | dentro de 1e-10 | **3/3 PASA** (`c2c02ef`) |
| R5 | `4c17c1d` | `reflexion()` + `absorcion()` en lugar de `calc_R_1` y `R_A` | 10/10 PASA | **0 exacto** | — |
| R6 | `f7da21a` | F1 `control_energia`, F2 `validacion_capa1d`, F3 `comparar_cierres`, F4/E `pasividad`, F5 `avisos_validez(cfg, geo)` | 10/10 PASA | 0 exacto | — |
| R7 | `b9ab676` | `escribir_resultados()`, `figuras()`, `main()` y `if __name__ == '__main__'` | 10/10 PASA | 0 exacto | — |
| R8 | `3ad548c` | cabecera (estructura, `PERMEO_CACHE`, nota MPI); imports sin uso (`math`, `dolfinx`, `io`, `resource`) y `log_mem` (sin uso) fuera; `main()` ordenado | 10/10 PASA | 0 exacto | (ver abajo) |

- **Errores atrapados en la revisión (antes de verificar):** en R2 el reemplazo por regex había cambiado textos dentro de strings (la nota `[F5 nota] PERMEO_ESCALA = …`, el mensaje `[F3] omitida: requiere PERMEO_MOTOR=celda …` y 7 claves del CSV de parámetros). Se corrigió antes de correr y, desde R3, los reemplazos se hacen con `tokenize`.
- **Error del comparador corregido en R4:** la tabla impresa por la suite cambia el relleno de espacios con el ancho del tiempo (`(96 s)` vs `(112 s)`); el comparador ahora normaliza los espacios. Las pruebas (a), (b) y (c) se repitieron después del cambio: correctas.
- **`Tarea_5.py`:** 517 → 644 líneas (más docstrings y definiciones explícitas); sin estado global salvo constantes (`comm`, `rank`, `MATERIALES`, `AIR/SOLID/INLET`, `rho0`, `c0`, `v_n`, `nominal`, `incert`); flake8 (`F`): 0 avisos.
- **Verificación completa final (R8, `3ad548c`): 13/13 PASA.** C1–C10 con caché fija: \|R\|, fase y A **exactamente 0** (desde R5 en adelante). C1v (caché vacía): \|R\| 4.6e-14, fase 1.0e-12 rad, A 6.8e-11 (tolerancia 6.8e-10); C2v: 0; C11: A 1.2e-11 (tolerancia 1.5e-10), tabla `permeo_validacion.csv` idéntica (110 filas, 1 FAIL = D7), salida impresa igual. Logs: `regresion/logs/refactor_t5/R8/`.
- **Tiempo (C1 con caché fija, máquina sin otra carga, alternando versiones; `regresion/logs/refactor_t5/tiempos_C1_antes_despues.log`):** original 252.1 y 249.1 s (media 250.6 s); refactorizado 257.2 y 262.7 s (media 260.0 s, +3.7 %). La variación entre corridas del mismo código en la sesión fue de 214 a 285 s, así que con 2 repeticiones la diferencia no es concluyente. El barrido en sí tarda 0.1–0.2 min en las dos versiones; la mayor parte del tiempo de C1 está fuera de `Tarea_5.py` (lectura de tablas, mallas de celda). Memoria máxima sin cambio (1.53 GB).
- **Criterio de avance de la Etapa 2: CUMPLIDO** (los 8 pasos pasan; ningún paso necesitó revertirse).

## Etapa 3 — Columnas con unidad (cambio de salida intencional, commit aparte)
- **Cambio:** los mismos renombres que en tarea_1 a tarea_4 (`f_Hz` → `f [Hz]`, `p_mic*_Re` → `[Pa]`, `H12_*`/`R_*` → `[-]`, `<p> (nominal)` → `<p> (nominal) [unidad]`; las columnas que ya tienen unidad no cambian). Diccionario en `regresion/COLUMNAS.md`.
- **Lectores:** `regresion/comparar.py` ya acepta ambos nombres. Los scripts de `auditoria/` leen CSV históricos con nombres viejos y no se tocan (regla 4).
- **Pruebas posteriores:** con el mapeo viejo → nuevo, todos los valores idénticos a la referencia de la Etapa 1; se regeneran la referencia de `regresion/referencias/tarea_5/Tarea_5/` y las de `referencias_tarea5/` (commit aparte, explicando el motivo).
- **Pregunta abierta:** ¿agregar también Z_s, z_s (impedancia de superficie) y Z_c, k_c (con ρ_eq, C_eq de la celda), como en tarea_1 a tarea_4? Se consulta antes de la Etapa 3.
- **Decisiones del usuario (2026-11-10):** sí a Z_s, z_s, Z_c, k_c, con Z_c **por volumen total**; con C_eq < 0, **opción b**: k_c = ω ρ_g / Z_c (ver T5).

### Resultado de la Etapa 3 (2026-11-10/11)
Logs en `regresion/logs/refactor_t5/etapa3/`. Entorno recreado en la sesión desde `regresion/entorno_explicito.txt` (hash `9e7c0b9d…4cd0`, 244 paquetes iguales, `mpirun -n 2` funciona); línea base C1–C10 (caché fija) antes de tocar nada: 10/10 PASA, \|R\|, fase y A = 0 (`24ba672`).

| Paso | Commit | Cambio | Verificación |
| --- | --- | --- | --- |
| 3a | `6650661` | 13 columnas con unidad (`f [Hz]`, `p_mic*_… [Pa]`, `H12_*`/`R_* [-]`) y `<p> (nominal) [unidad]` (constante `UNIDAD_NOMINAL`) | C1–C10 con el mapeo viejo → nuevo: 10/10 PASA, \|R\|, fase, A = 0; demás columnas máx 8.6e-10 (C1, tol 4.5e-9); líneas impresas, archivos y PNG iguales. `verificar_columnas_t5.py nombres`: cabeceras exactamente las nuevas, en orden (prueba negativa con la línea base: falla) |
| 3b | `efc7b64` (registro previo detenido: `f7b26b6`) | `Zs_Re/Im [Pa.s/m]`, `zs_Re/Im [-]`, `Zc_Re/Im [Pa.s/m]`, `kc_Re/Im [1/m]` al final del CSV | C1–C10: \|R\|, fase, A = 0; únicas FALLA (10) = línea `CSV guardados` (+8 columnas, mismas filas); columnas existentes dentro de la tolerancia. Recálculo independiente desde el CSV: máx 4.5e-10 (tol 1e-9), \|Z_c k_c/(ω ρ_g) − 1\| ≤ 6.6e-11, Re Z_c > 0 e Im k_c ≤ 0 en todas las filas. Opción b vs raíces independientes: k_c cambia de signo solo en C4/C5 a 900 y 950 Hz |
| 3c | parte 1 `6bd364d` (C1–C10, PR #14, `COLUMNAS.md`); parte 2 (C1v, C2v, C11, commit siguiente) | referencias regeneradas: `referencias_tarea5/C1–C10` (desde `etapa3/3b_opcion_b`; `cache_tablas/` y tolerancias sin cambio), `referencias/tarea_5/Tarea_5/` (PR #14; `crear_referencias.py` acepta ahora una lista de scripts), `COLUMNAS.md` | C1v y C2v (código final, caché vacía) contra las referencias viejas: únicas FALLA = línea `CSV guardados` (36 → 44 columnas); C1v \|R\| 4.6e-14, fase 1.0e-12 rad, A 1.4e-10 (tol 6.8e-10), demás columnas 2.6e-9 (tol 4.1e-8); C2v \|R\|, fase, A = 0, columnas 3.6e-9 (tol 1.8e-7). Corrida PR #14 contra la referencia vieja, \|R\|, fase, A = 0 y única FALLA = 13 columnas con nombre viejo. Después, corridas **independientes**: C1–C10 (`etapa3/3c`) 10/10 PASA con 0 FALLA; PR #14 (`pr14_b`) PASA, 0 |

- **Sorpresa de 3b:** con C_eq real y negativo (C4, C5 a 900–950 Hz) las raíces principales de Z_c y k_c quedaban en ramas opuestas (Im k_c > 0). Se detuvo el paso, se consultó y el usuario eligió la opción b. Pendiente T5.
- **Herramientas nuevas:** `regresion/verificar_columnas_t5.py` (nombres exactos; recálculo de impedancias) y `regresion/herramientas/diff_tokens.py` (diff por tokens: los nombres de columna son textos dentro de f-strings, así que el cambio se hizo a mano y se auditó por tokens: solo cambian los textos previstos).
- **3c, parte 2 (C1v, C2v, C11):** congeladas desde la pasada `etapa3/3c` (código final), después de compararlas con las referencias viejas: C1v y C2v, únicas FALLA = línea `CSV guardados` (arriba); C11 **PASA** (tabla `permeo_validacion.csv` de 110 filas con el mismo PASS/FAIL, 1 FAIL = D7; \|R\|, fase y A de la puerta F = 0; salida impresa igual; las 8 columnas nuevas, informadas). Cambios en la tabla de C11 respecto de la referencia vieja: D2 "identidad de energía" 2.2e-14 → 2.4e-14 (T4) y el tiempo de la fila F (96 → 103 s). Las tablas de celda de estas tres referencias son las recalculadas hoy (difieren ≤ 2.7e-12 de las anteriores, T2).
- **Criterio de avance de la Etapa 3: CUMPLIDO.** C1–C10 (caché fija) 10/10 PASA con el mapeo en cada paso; verificación completa con el código final (C1v, C2v, C11) sin diferencias fuera de las previstas; el único FAIL de C11 es D7.
- **Tiempo de la referencia del PR #14:** el `tiempo_s` = 114 s de su `meta.json` se midió con C1v corriendo a la vez (antes 34 s); no indica un cambio de rendimiento.

## Etapa 4 — Cierre
- `regresion/README.md` (cómo correr `comparar_tarea5.py`), `tarea_5` en el README raíz, esta hoja de ruta con resultados. PR `refactor-tarea5` → `main` con: tabla de pasos y verificación, casos cubiertos, tiempos antes/después, tabla "Cambios al código". Sin merge.
- **Resultado (2026-11-11):** documentación en `8cb0c5a` (`regresion/README.md` sección 6, README raíz) y esta hoja. Los PR #15 (hasta `047696d`, Etapa 2) y #16 (hasta `efc7b64`, 3b) ya los abrió y mergeó el usuario; el PR de cierre lleva 3c y la Etapa 4. Tiempos: ver "Tiempos antes/después (Etapa 4)" abajo.

### Tiempos antes/después (Etapa 4)
C1 con caché fija, máquina sin otra carga, alternando versiones (`regresion/herramientas/medir_tiempos_C1.sh <dir> 1527149 HEAD 2`; log `regresion/logs/refactor_t5/etapa3/tiempos_C1_antes_despues.log`; "después" incluye las 8 columnas de 3b):

| Versión | Rep. 1 [s] | Rep. 2 [s] | Media [s] |
| --- | ---: | ---: | ---: |
| antes (`main` @ `1527149`) | 250.4 | 243.6 | 247.0 |
| después (refactorizado, Etapa 3) | 254.1 | 242.0 | 248.1 (+0.4 %) |

En la sesión anterior (Etapa 2, R8) la misma medición dio +3.7 % (250.6 vs 260.0 s). Con 2 repeticiones y una variación entre corridas del mismo código de hasta 6.8 s aquí (y de 214 a 285 s en la sesión anterior), **ninguna de las dos diferencias es concluyente**: no se detecta un cambio de rendimiento. El barrido de `Tarea_5.py` es una fracción pequeña del tiempo de C1; la mayor parte está en la lectura de tablas y las mallas de celda.

## Pendientes detectados (fuera del alcance; no se tocan)
- **T1.** `permeo_celda.py` no funciona con MPI (`CeldaPermeo.resolver` crea una matriz PETSc serial con `COMM_WORLD`). `Tarea_5.py` con `mpirun` solo funciona si la tabla de celda ya está en la caché.
- **T2.** La tabla de celda no es bit a bit reproducible (1e-13–5e-12 relativo entre corridas idénticas) y el resultado depende de si la tabla viene de la caché (redondeada a las cifras del CSV) o se acaba de calcular: en C3, A difiere 1.7e-9 relativo y una columna de sensibilidad 7.6e-8 (\|R\| 6.7e-16).
- **T3.** `tarea_5/permeo_validacion.csv` (registrado en el repo) difiere de las corridas de hoy en 4 valores de la puerta A (métricas de error al nivel del redondeo, p. ej. "numérico vs analítico" 3.51e-07 % registrado vs 2.43e-06 % hoy); el PASS/FAIL coincide en las 110 filas y hoy A y B coinciden entre sí.
- **T4.** La "identidad de energía" D2 de la suite varía entre corridas idénticas (2.2e-14 vs 2.5e-14).
- **T5.** (detectado en la Etapa 3b, 2026-11-10) En las morfologías `dead_end` (C4) y `mixta` (C5), a 900 y 950 Hz, la compresibilidad por poro C_eq que entrega la celda (`permeo_efectivo.py` / `permeo_celda.py`) es **real y negativa** (−4.45e-5 1/Pa a 900 Hz, −1.44e-7 1/Pa a 950 Hz) En las corridas con motor `celda` y térmico adiabático (C1–C5, C7, C9, C10), Im C_eq es exactamente 0 en todas las filas; solo C6 (asintótico, máx \|Im C\|/\|C\| = 6.2e-2) y C8 (Lafarge, 1.8e-2) tienen C complejo. Re C_eq < 0 aparece solo en C4 y C5, a esas dos frecuencias (`regresion/logs/refactor_t5/etapa3/3b_opcion_b/signos_C_eq.log`). Con C_eq < 0, las raíces principales de Z_c = sqrt(ρ_g K_g) y k_c = ω sqrt(ρ_g/K_g) quedan en ramas opuestas (Z_c k_c = −ω ρ_g, Im k_c > 0). En `Tarea_5.py` se resolvió por decisión del usuario (opción b): k_c = ω ρ_g / Z_c. No se investigó si C_eq < 0 es físico (resonancia de la cavidad dead-end/película) o un artefacto de la celda; F4 (pasividad) pasa en esas filas (A = 0.012–0.013). Diagnóstico: `regresion/logs/refactor_t5/etapa3/3b/diagnostico_ramas_C4_C5.log`.

---

## Estado de traspaso (2026-11-10)

Para continuar en una sesión nueva que solo ve GitHub (rama `refactor-tarea5`). Todo lo necesario está en el repo, salvo el entorno (se recrea, ver c) y las carpetas de trabajo `regresion/trabajo/` (salidas de corridas, se regeneran).

### (a) Etapas cerradas
| Etapa | Estado | Commit |
| --- | --- | --- |
| Hoja de ruta | aprobada por el usuario | `b4c3e37` |
| 0 — Entorno | CUMPLIDA (hash `9e7c0b9d…4cd0`) | `e6da64d` |
| 1 — Cobertura de regresión (13 casos, referencias, comparador estricto) | CUMPLIDA | `7e82ebc` |
| 2 — Refactorización R1–R8 | CUMPLIDA (C1–C10: \|R\|, fase, A = 0 exacto desde R5; C1v, C2v, C11 PASA) | R1 `1d8aaf1` … R8 `3ad548c`; verificación completa de R4 `c2c02ef`; cierre `047696d` |
| Traspaso | herramientas al repo; `Tarea_5.py` refactorizado también pasa la referencia del PR #14 (`regresion/referencias/tarea_5/Tarea_5`, \|R\|, fase, A = 0) | `4137474` y el commit de esta sección |
| 3 — Columnas con unidad | CUMPLIDA (3a renombre, 3b Zs/zs/Zc/kc con la opción b, 3c referencias) | `24ba672`, `6650661`, `f7b26b6`, `efc7b64`, `6bd364d` y la parte 2 de 3c |
| 4 — Cierre y PR | CUMPLIDA: documentación y PR de cierre (sin merge); PR #15 y #16 ya mergeados por el usuario | `8cb0c5a` y siguientes |

`main` tiene mergeado el PR #14 (`referencias-regresion`); `refactor-tarea5` sale de `main` @ `1527149`.

**Posterior (PROMPT Z, 2026-11-23):** opción `PERMEO_ANISO=iso|x` en `Tarea_5.py` (forma x nativa; `tarea_5/HOJA_DE_RUTA_ANISO_NATIVA.md`). La regresión pasa de 13 a 16 casos (C12 a C14, forma x); C1–C11, C1v y C2v no cambiaron.

### (b) Decisión que estaba pendiente antes de la Etapa 3 (RESUELTA el 2026-11-10: sí, Z_c por volumen total; opción b para k_c)
**¿Agregar a `Tarea_5.py` Z_s, z_s, Z_c y k_c, como en tarea_1 a tarea_4?**
- **Recomendación: sí, en un commit propio después del renombre de columnas** (Etapa 3a: renombres; 3b: impedancias), con los mismos nombres y definiciones de `regresion/COLUMNAS.md`:
  - `Zs_Re/Im [Pa.s/m]` = ρ0 c0 (1+R)/(1−R) con la R de la corrida (plano `x_front`), y `zs_Re/Im [-]` = Z_s/(ρ0 c0); ρ0 = `bc.AIRE['rho0']`, c0 = sqrt(γ P0/ρ0) (≈ 413.27 m/s), los mismos con que se calcula R.
  - `Zc_Re/Im [Pa.s/m]` y `kc_Re/Im [1/m]` **por volumen total** (lo que usa la forma débil): Z_c = sqrt(ρ_poro K_poro)/φ, k_c = ω sqrt(ρ_poro/K_poro), con K_poro = 1/C_eq. Ojo: las columnas actuales `rho_eq_*` y `C_eq_*` de `Tarea_5.py` son **por poro**; documentarlo en `COLUMNAS.md`, igual que `Zc_marco_rigido` de Tarea_4.
  - Son columnas agregadas al final (antes del `to_csv`): `comparar_tarea5.py` las informa como "columnas nuevas" y sigue comparando todas las existentes contra las referencias, así que la verificación de "no cambió nada más" queda intacta. Después se regeneran las referencias (commit aparte).
- Razón: deja tarea_5 coherente con tarea_1–4 y es aditivo (no toca ningún cálculo existente). Es una decisión del usuario: **preguntar antes de hacerlo**.

### (c) Comandos para reproducir el estado
```bash
git clone https://github.com/joakil255/C-digos_tesis && cd C-digos_tesis && git switch refactor-tarea5
```
Entorno (≈ 1 min; probado el 2026-11-10 con caché de paquetes vacía: descarga de micromamba + creación desde la lista explícita en 16 s; descarga ≈ 670 MB). En este entorno de nube `micro.mamba.pm` está bloqueado por el proxy, pero conda-forge sí funciona. Las rutas de abajo son las que usan por defecto los scripts:
```bash
mkdir -p /tmp/claude-0/mm/bin && curl -sSL --fail -o /tmp/claude-0/mm/mm.tar.bz2 https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.4.0-1.tar.bz2 && tar -xjf /tmp/claude-0/mm/mm.tar.bz2 -C /tmp/claude-0/mm bin/micromamba
```
```bash
MAMBA_ROOT_PREFIX=/tmp/claude-0/mm/root /tmp/claude-0/mm/bin/micromamba create -y -p /tmp/claude-0/mm/envs/fx_desde_yml -f regresion/entorno_explicito.txt
```
```bash
bash regresion/herramientas/verificar_entorno.sh
```
(Si se usa otra ruta: `export PYTHON_FX=<entorno>/bin/python`, que leen `correr.py`, `casos_tarea5.py` y `verificar_paso_t5.sh`, y `MM=<micromamba>` para `verificar_entorno.sh`. Si el hash no coincide, las tolerancias de 1e-10 no valen y hay que volver a medir el piso de ruido.)

Verificación de un paso de refactorización (C1–C10 con caché fija, ≈ 5 min; agrega `completo` para C1v, C2v y C11, ≈ 90 min):
```bash
bash regresion/verificar_paso_t5.sh <etiqueta>
```
```bash
bash regresion/verificar_paso_t5.sh <etiqueta> completo
```
Piezas sueltas:
```bash
python3 regresion/casos_tarea5.py --listar
```
```bash
python3 regresion/casos_tarea5.py <pasada> --cache-fija C1 C2
```
```bash
/tmp/claude-0/mm/envs/fx_desde_yml/bin/python regresion/comparar_tarea5.py ref <pasada> C1 C2
```
Regenerar referencias después de un cambio **intencional** de salida (Etapa 3), en commit aparte:
- C1–C10: `casos_tarea5.py <pasada> --cache-fija`, revisar la comparación y luego `comparar_tarea5.py congelar <pasada> C1 … C10`. `congelar` conserva `cache_tablas/` y toma las tolerancias de `regresion/referencias_tarea5/piso_ruido.csv`.
- C1v, C2v, C11: `casos_tarea5.py <pasada> C1v C2v C11` (caché vacía, ≈ 90 min) y después `congelar <pasada> C1v C2v C11`.
- `piso <A> <B>` requiere dos pasadas de esta sesión: `regresion/trabajo/` no está en el repo.
- Referencia del PR #14 (`regresion/referencias/tarea_5/Tarea_5/`): `regresion/crear_referencias.py` toma la corrida `etapa2_A` de `regresion/trabajo/`, que no existe en una sesión nueva. Hay que correr `python3 regresion/correr.py tarea_5/Tarea_5.py <etiqueta> NOVAL=1 FREQ_RANGO=200,320,13 PERMEO_CACHE=NUEVO`, cambiar la entrada de Tarea_5 en `CUBIERTOS` a `<etiqueta>` y ejecutar `crear_referencias.py`. `regresion/comparar.py` ya acepta los nombres de columna con y sin unidad.

Tras el PROMPT Z, `bash regresion/verificar_paso_t5.sh <etiqueta>` corre C1–C10 y C12–C14 con caché fija (≈ 7 min); con `completo`, además C1v, C2v y C11 (≈ 96 min en total, medido el 2026-11-23).

### (d) Trampas conocidas
1. **C10 (MPI) solo funciona con la tabla de celda ya en la caché.** `permeo_celda.py` no corre en paralelo (T1). `casos_tarea5.py` hace C10 en dos pasos con caché vacía (primero llena la caché en serie, después corre `mpirun -n 2`) o lee la caché fija.
2. **Las tablas de celda no se reproducen bit a bit con caché vacía** (1e-13–5e-12 relativo entre corridas), y además leer la tabla de la caché (redondeada a `%.10e`) no da lo mismo que calcularla (T2). Por eso la verificación estricta (1e-10) usa **caché fija**: `--cache-fija` copia `regresion/referencias_tarea5/<caso>/cache_tablas/`, solo CSV, y las mallas `.msh` de la celda se regeneran en cada corrida. C1v y C2v (caché vacía) tienen tolerancias más anchas, medidas a partir del piso.
3. **Comparador (`comparar_tarea5.py`):** en los textos (líneas impresas, parámetros, tabla de la suite) normaliza los espacios, quita los tiempos (`(123 s)`, `x min`), reemplaza la ruta de la carpeta de trabajo por `<CWD>` y considera iguales los números con \|x\| < 1e-10 en ambos lados. El PASS/FAIL se compara exacto. Las columnas numéricas de los CSV se comparan sin esas excepciones.
4. **Renombrar identificadores solo con `regresion/herramientas/renombrar_tokenize.py`.** En R2, un regex cambió textos dentro de strings (una línea `[F5 nota]`, una línea `[F3]` y 7 claves del CSV de parámetros); se detectó en la revisión. Después de cualquier reemplazo, revisar el diff completo.
5. **No cambiar el texto de las líneas `[F1]`…`[F5]`**: `permeo_validar.py` (puerta F) las lee con regex.
6. **No editar `tarea_5/*.py` mientras corre C11**: la puerta F ejecuta `Tarea_5.py` desde el repo.
7. **C11 termina con código 1** (1 FAIL esperado: D7, documentado). Las referencias guardan el código de salida y se compara contra él.
8. **Los reinicios del contenedor matan los procesos en segundo plano.** `casos_tarea5.py` es reanudable (salta los casos terminados, repite el interrumpido y deja `*.log.incompleto`). Lanzar las corridas largas con `nohup setsid … &` y relanzarlas igual después de un reinicio.
9. **`comparar_tarea5.py` y `comparar.py` necesitan el Python del entorno** (numpy/pandas). `correr.py` y `casos_tarea5.py` corren con el `python3` del sistema (solo biblioteca estándar) y lanzan el del entorno.
10. **El entorno se crea desde `regresion/entorno_explicito.txt`, no desde `environment.yml`.** Probado el 2026-11-10 con caché vacía: `environment.yml` resolvió 245 paquetes, 6 con builds más nuevos que los de las referencias (`freeimage`, `openexr`, `libraw`, `imath`, `openjph` nuevo, `font-ttf-ubuntu`), y dio hash `aaea5e92…` en vez de `9e7c0b9d…`. Son bibliotecas de imagen y fuentes, no numéricas: PETSc, MUMPS, OpenBLAS y MPICH quedan iguales. Aun así, la lista explícita reproduce exactamente el hash de las referencias, y `verificar_entorno.sh` lo comprueba.
11. **Tiempos de referencia:** C1 con caché fija tarda ≈ 250 s, y entre corridas del mismo código la sesión vio de 214 a 285 s. Con 2 repeticiones, refactorizado vs original dio +3.7 %, no concluyente.
6. **`regresion/congelar_cache_tarea5.py` recorre `CON_CACHE_FIJA`** y, para cada caso, borra y recrea `cache_tablas/` desde una pasada de origen. Con C12 a C14 en la lista (PROMPT Z), ejecutarlo sin la pasada de origen de cada caso destruiría las cachés. Las de C12 a C14 se copiaron a mano (ver sus `LEEME.txt`).

### (e) Para alguien nuevo en el proyecto
- **Convención y física:** e^{+jωt}, PETSc complejo, dos micrófonos ISO 10534-2, R referida al plano `x_front`. `Tarea_5.py` es el tubo con un fluido equivalente permeo-elástico; ρ(ω) y C(ω) salen de la celda (`permeo_efectivo.py` / `permeo_celda.py`) o del motor asintótico.
- **Estructura actual de `Tarea_5.py`:** está en su cabecera. Es `Config`/`leer_config` → `geometria` + `construir_malla` → `SistemaTubo` → `reflexion`/`absorcion` → validaciones F1–F5 → `escribir_resultados`/`figuras` → `main()`. La interfaz por variables de entorno, los nombres de archivo y el texto impreso son los mismos de antes.
- **Infraestructura de regresión:** está descrita en `regresion/README.md` (tarea_1–5, PR #14) y en la Etapa 1 de esta hoja. Los 13 casos están en `regresion/casos_tarea5.py`; las referencias, en `regresion/referencias_tarea5/`, con piso y tolerancias en `piso_ruido.csv`; los logs de cada paso, en `regresion/logs/refactor_t5/`.
- **Forma de trabajo pedida por el usuario:** español; hoja de ruta primero y esperar confirmación entre etapas; un commit por paso; push al cerrar cada etapa; sin merge ni force push; preguntar antes de agregar columnas o unidades y antes de tocar algo fuera del alcance (los `permeo_*`, `tarea_4`, los registros históricos de `resultados_fase2/` y `auditoria/`); todo número citado sale de una corrida con su log.
- **Fuera del alcance, documentado:** T1–T4 (arriba) y los pendientes P1–P12 de `regresion/HOJA_DE_RUTA_REFERENCIAS.md` (por ejemplo P9/P11: la sensibilidad de `tarea3_diagnostico`/`tarea3_err` no reproduce su propio nominal).
