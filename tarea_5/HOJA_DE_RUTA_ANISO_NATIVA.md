# PROMPT Z: opción `PERMEO_ANISO=x` dentro de `Tarea_5.py` — hoja de ruta

Rama de la sesión: `claude/elegant-mendel-4x2s1n`, sobre `main` en `e6bea62` (incluye el PROMPT U y es descendiente de `bc2beb2`). Un paso = un commit; una etapa termina con push, informe y confirmación. Sin merge, sin force push.
Este archivo es lo que permite retomar si la sesión se reinicia: la casilla de cada paso se marca en el mismo commit que lo cierra.

**Objetivo.** Que `Tarea_5.py` reproduzca la forma de referencia de la tesis (columna con flujo solo en x, orientación D3 **[SUPUESTO]**) con un solo comando: `PERMEO_ANISO=x python Tarea_5.py`. Hoy eso exige `tarea_5/resultados_fase3/p7/tubo_anisotropo.py`, que importa `Tarea_5` y sustituye una matriz después de construir `SistemaTubo`.

**Regla central.** Con `PERMEO_ANISO` ausente o en `iso`, `Tarea_5.py` se comporta bit a bit como hoy: mismas cifras, mismas líneas impresas, mismos nombres de archivo, mismas filas de parámetros. La opción solo agrega líneas de log, filas de parámetros y sufijo de archivo cuando vale `x`.

## Estado

- [x] Etapa 0 — inventario (esta hoja es su producto). CONSULTA 0 respondida el 2026-11-23: (a) diseño aprobado tal cual (sufijo `_anisox`); (b) crear C12 y C13 como en 0.5; (c) regresión completa ≈ 92 min aceptada (se vuelve a pedir al abrir la Etapa 3); (d) editar mínimamente `verificar_paso_t5.sh` y `CON_CACHE_FIJA`.
- [x] Etapa 1 — implementación (informe abajo; falta la confirmación para abrir la Etapa 2)
  - [x] 1.1 editar solo `tarea_5/Tarea_5.py` (1 commit; +16 −1 líneas: cabecera, campo `Config.aniso`, validación y sufijo en `leer_config`, `formas['KpP']` y línea `[ANISO]` en `SistemaTubo.__init__`, fila de parámetros)
  - [x] 1.2 comprobación inmediata (ausente / `iso` idénticos a `main`; valor inválido da error claro)
  - [x] 1.3 `bash regresion/verificar_paso_t5.sh anisonativa_e1` (C1–C10, 10 de 10 PASAN)
- [x] Etapa 2 — comprobar la forma x nativa (informe abajo; falta la confirmación para abrir la Etapa 3)
  - [x] 2.1 comparación con los CSV de P14 y P15 (≤ 1e-10)
  - [x] 2.2 equivalencia con `tubo_anisotropo.py` y ausencia de doble aplicación
  - [x] 2.3 controles F1, F2, F4 bajo x
  - [x] 2.4 lo que NO se verifica
- [x] Etapa 3 — regresión (informe abajo; falta la confirmación para abrir la Etapa 4)
  - [x] 3.1 casos C12, C13 y C14 y sus referencias (ver informe de 3.1)
  - [x] 3.2 `verificar_paso_t5.sh anisonativa_completo completo` (96 min, segundo plano): 16 de 16 PASAN
  - [x] 3.3 hash del entorno (9e7c0b9d…4cd0, igual al de las referencias)
- [x] Etapa 4 — documentación, CONSULTA 4, informe final, PR sin merge
  - [x] 4.1 texto nuevo y 4.2 propuestas: `tarea_5/PROPUESTA_ANISO_NATIVA.md` (sin aplicar)
  - [x] CONSULTA 4: se aplican README, `HOJA_DE_RUTA_REFACTOR.md` y `TABLA_FORMA_X.md` (vía `tabla_forma_x.py`); `INDICE_TESIS.md` sin filas nuevas (el verificador exige la cifra escrita en un documento que recorra; ningún documento de resultados la contiene)
  - [x] 4.3 informe final (abajo) y PR sin merge

## Etapa 0 — inventario (hecho, sin editar nada)

### 0.1 Base y entorno

- Base: `HEAD = origin/main = e6bea62` (PR #44 del PROMPT U); `bc2beb2` es ancestro. Árbol limpio.
- Máquina: `nproc` = 4, `free -g` = 15 GB (misma clase que las referencias; los tiempos de abajo se usan sin ajuste).
- Entorno: el contenedor era nuevo y `/tmp/claude-0/mm/envs/fx_desde_yml` no existía. Se recreó con micromamba 2.4.0 y `regresion/entorno_explicito.txt` en **17 s** (estimado de la hoja de ruta del refactor: ≈ 1 min). `regresion/verificar_entorno.py`: 244 paquetes idénticos, hash `9e7c0b9d…4cd0` = hash de las referencias. Python a usar: `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`.
- Tiempos de referencia (de `regresion/referencias_tarea5/*/meta.json`, caché fija): C1 285 s, C2 8.6, C3 5.4, C4 11.3, C5 11.1, C6 5.3, C7 5.6, C8 4.1, C9 8.8, C10 7.1 → **C1–C10 = 352 s ≈ 6 min** (la consigna decía ≈ 5 min). Caché vacía: C1v 1161 s, C2v 121 s; C11 4208 s.

### 0.2 Lectura

Leídos completos: `Tarea_5.py` (649 l.), `casos_tarea5.py`, `p7/tubo_anisotropo.py`, y de `comparar_tarea5.py` las funciones `modo_piso`, `modo_congelar`, `modo_ref`. De `aniso.py` y `aniso2.py` solo cabecera y tabla de casos. De `HOJA_DE_RUTA_REFACTOR.md` solo las líneas del entorno.

### 0.3 Mapa de usos de la matriz de la columna y del gradiente

La forma x cambia **una sola matriz**: `KpP` (`Tarea_5.py` l. 332), la integral de `grad p · grad q` sobre la columna (`dx(SOLID)`). Pasa a ser `∫ dp/dx dq/dx`. Todo lo demás recorre `self.mats` sin nombrar la forma, así que hereda el cambio solo.

| Parte (línea) | ¿Usa la matriz de la columna? | ¿Cambia bajo x? | ¿Hay que adaptarla? |
| --- | --- | --- | --- |
| `SistemaTubo.__init__` (l. 332–347) | Construye `KpP` y `A = Σ mats` | Sí: ahí se cambia la forma | **Sí**, único punto de edición de la física |
| `coefs` (l. 357) | No (solo 4 coeficientes) | No | No |
| `ensamblar` (l. 364) | Recorre `self.mats` (`axpy` sobre patrón SUBSET) | Usa la `KpP` nueva | No. El patrón de `KpP_x` es el mismo (lo fija el `dofmap`, no el integrando) |
| `rhs_sens` y `barrido` con `sens=True` (l. 386–422) | `y[k] = mats[k]·x` para todas las matrices | Usa la `KpP` nueva | No: la sensibilidad es de `rho0, P_0, gamma`, coherente con la misma forma |
| `control_energia` F1 (l. 431) | `ensamblar` con fluido sin pérdidas y con `aire=True` | Sí, la matriz es la x | No. Con la subclase de P7, F1 ≤ 8.93e-12 y F4 PASS en las 11 corridas x de P15 (`anisotropo2/validaciones_x.csv`). Confirmado leyendo el código: F1 comprueba que *sin pérdidas A ≈ 0* (conservación de energía); una onda plana en x cumple también la ecuación anisótropa, así que sigue siendo un control válido. **Matiz:** en "columnas de AIRE" la matriz no es el laplaciano completo del aire (solo `d²/dx²` en la columna); el control no prueba que la columna x se comporte como aire, prueba que el sistema no crea ni destruye energía |
| `validacion_capa1d` F2 (l. 448) | No usa matrices: compara `R_FEM` con la TMM 1D | El `R_FEM` sí cambia por la matriz; la TMM no | Pregunta abierta de P14: **no verificada**. Argumento: en `capa1d` la columna ocupa toda la sección con paredes rígidas, así que la solución exacta es 1D y `dp/dy = dp/dz = 0`; entonces `Kp_x` y `Kp` dan la misma solución continua, y F2 no debería cambiar salvo el error de discretización. **Se mide en 2.3** (capa1d iso frente a x con caché fija de C2) |
| `comparar_cierres` F3 (l. 458) | Reutiliza el mismo `sis` en `barrido` con fluidos rígido y abierto | Sí: los tres casos usan la matriz x | No: la comparación elástica/rígida/sin películas queda coherente dentro de la forma x. Con la subclase de P7 ya se imprimía (`[F3]` en `mm_pe_jfm_e005_x/corrida.log`) |
| `pasividad` F4 y E (l. 478) | No (solo `A` y `rho_poro`) | No | No |
| `avisos_validez` F5 (l. 211) | No (geometría y película) | No | No |
| `escribir_resultados` (l. 488) | No usa la matriz | Hay que escribir la fila del parámetro y el sufijo | **Sí**: fila `PERMEO_ANISO` solo si es x (patrón de `eta_p`, l. 550) y sufijo en nombres |
| `figuras` (l. 562) | No | No (los nombres llevan `cfg.suf`) | No |
| `leer_config` y `Config` (l. 61–125) | — | — | **Sí**: campo `aniso` (con valor por defecto `'iso'`, al final del dataclass), lectura y validación |
| Otros scripts que importan `Tarea_5` | `p7/tubo_anisotropo.py` | Ver 2.2 | No se edita. `Config` solo se construye dentro de `Tarea_5.py` (verificado con `grep`) |

### 0.4 Diseño propuesto (a confirmar en la CONSULTA 0)

1. `Config.aniso: str = 'iso'` (último campo, con valor por defecto, para no alterar ninguna construcción posicional).
2. `leer_config`: `aniso = env.get('PERMEO_ANISO') or 'iso'` (vacío equivale a ausente, como `PERMEO_E`); si no está en `('iso', 'x')`, `ValueError` con el valor recibido y los valores válidos, **antes** de calcular nada.
3. `SistemaTubo.__init__`: el diccionario `formas` queda tal cual; solo si `cfg.aniso == 'x'`, `formas['KpP'] = ufl.inner(p_t.dx(0), q_t.dx(0)) * dx(SOLID)`. Mismo orden de claves, mismas matrices, mismo patrón. Con `iso` el código que se ejecuta es el de hoy.
4. Solo con x: una línea de log `[ANISO] FLUJO SOLO EN x: Kp_columna = ∫ dp/dx dq/dx (densidad diag(rho_g, inf, inf)); orientación D3 [SUPUESTO]`, impresa por el rango 0 con el mismo `log` que usa el archivo. Ningún texto `[F1]…[F5]` cambia (los lee `permeo_validar.py`).
5. Solo con x: sufijo `_anisox` en `suf` y `suf_csv` (salvo `NOSUF`) y fila `PERMEO_ANISO` = `x` en `parametros_tarea5*.csv`.
6. Comentario de cabecera: se agrega `PERMEO_ANISO=iso|x` a la lista de variables.
7. **Alternativa descartada: dejar solo la subclase.** Razones: (a) reproducir la forma de la tesis exige conocer un segundo script y su mecanismo de captura de etiquetas (`monkeypatch` de `read_from_msh`); (b) la subclase deja `self.A` con la forma isótropa hasta el primer `ensamblar` y, con `--forma iso`, imprime "ISÓTROPA" aunque `PERMEO_ANISO=x` valga x (ver 2.2); (c) la opción nativa son ~10 líneas con una prueba de regresión. La subclase **se conserva intacta** como mecanismo histórico de P7, P14 y P15.

### 0.5 Corridas x existentes para los casos nuevos

Ambas se hicieron con `tubo_anisotropo.py --forma x` y tienen `codigo_salida: 0`; tienen su caché de celda en la carpeta (`cache/`). Variables comunes: `NO_SHOW=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1`; `PERMEO_CACHE` va a una carpeta de caché aparte.

| | (a) barata → **C12** | (b) escala 1, ventana corta → **C13** |
| --- | --- | --- |
| Corrida P15 | `anisotropo2/corridas/mm_pe_jfm_e005_x` | `anisotropo2/corridas/conectada_jfm_e1_x_262.75-264.25-31` |
| Variables propias | `PELICULA=mm_pe PERMEO_ESCALA=0.05` | `FREQ_RANGO=262.75,264.25,31 NOVAL=1` |
| Frecuencias | 100 (por defecto) | 31, 262.75–264.25 Hz |
| Validaciones | Completas (F1, F3 con 3 cierres, F4, F5, sensibilidades) | `NOVAL=1`: sin F1 ni F3 (F4 y F5 sí); mismas variables que la corrida de P15 |
| Tiempo medido | 31.9 s (con caché copiada) | 87.1 s (ventana nueva, celda calculada en la corrida) |
| Cobertura que aporta | Forma x con F1, F3 y F4; película `mm_pe` y escala 0.05 | Forma x a escala 1 de la celda JFM; contrasta con la isótropa de C1 |
| Referencia isótropa para comparar | `mm_pe_jfm_e005_iso` y `ampliacion/corridas/P4_mm_pe_e005` | C1 (misma morfología) |

La mixta (`mixta_jfm_e1_x_262.75-264.25-31`, 88.2 s) es la alternativa a (b); se recomienda la conectada por ser la morfología de C1 y la más sencilla.

## Riesgos

1. **Cambio involuntario en `iso`.** Mitigación: el diccionario `formas` no se toca para `iso`; solo se reasigna una clave dentro de `if cfg.aniso == 'x'`; comprobación 1.2 contra la salida previa a la edición y 1.3 contra las referencias (tolerancia 1e-10, piso de ruido 0).
2. **`congelar_cache_tarea5.py` recorre `ct.CON_CACHE_FIJA` y borra y recrea `cache_tablas/` de cada caso de la lista.** Si C12 y C13 se agregan a esa lista, ejecutarlo **reescribiría las cachés de C1–C10**. Mitigación: no se ejecuta ese script; las tablas de C12 y C13 se copian a mano (un `cp` por caso) y se registra en `LEEME.txt`.
3. **`verificar_paso_t5.sh` tiene los casos escritos a mano** (C1–C10 en el comparador y `C1v C2v C11` en el modo completo): no corre C12 y C13 por sí solo. Necesita una edición pequeña o un comando aparte (consulta d).
4. **`piso_ruido.csv` es la fuente de las tolerancias** que `congelar` lee: crear referencias nuevas exige medir su piso (dos pasadas) y agrega dos filas al archivo; las filas existentes no cambian (`modo_piso` reemplaza solo los casos que recibe).
5. **Doble aplicación** con `PERMEO_ANISO=x` + `tubo_anisotropo.py --forma x`: la subclase *reemplaza* `mats[2]`, no multiplica; se espera resultado idéntico. Se comprueba en 2.2. Aviso a documentar: con `PERMEO_ANISO=x` y `--forma iso`, la matriz es x pero el log de P7 dice "ISÓTROPA".
6. **Duración de 3.2 (~92 min)**: los reinicios del contenedor matan procesos. Mitigación: `nohup setsid`, registro en archivo, `.listo`, casos reanudables (`casos_tarea5.py` salta los que terminaron con código 0).
7. **Orientación D3 sigue siendo [SUPUESTO]**: nada de este trabajo la valida; solo reproduce la forma que ya se usaba.

## Etapas, pasos y tiempos estimados

Se estima tiempo de máquina (la parte de redacción y lectura se suma aparte). Total del prompt: ≈ 2.1 h de máquina, de los cuales 1.5 h son una sola corrida en segundo plano (3.2).

| Etapa | Pasos | Máquina (est.) | De dónde sale | Acumulado |
| --- | --- | --- | --- | --- |
| 0 | inventario, entorno, hoja de ruta | 0.3 min (entorno 17 s) | medido | 0.3 min |
| 1 | 1.0 corrida base previa a la edición (C2 y C8 con caché fija: 8.6 + 4.1 s, ×2 pasadas con las mismas variables tras la edición) ≈ 1 min; 1.1 edición (sin máquina); 1.2 corridas iso y ausente de C2 y C8 ≈ 1 min + error de valor inválido ≈ 10 s; 1.3 C1–C10 ≈ 6 min | ≈ 9 min | `meta.json` (352 s) | ≈ 9 min |
| 2 | 2.1 C12-like 32–47 s + C13 con caché ≈ 40–90 s; 2.2 dos corridas de `tubo_anisotropo.py` sobre mm_pe e005 ≈ 70 s; 2.3 capa1d iso y x (C2 con caché fija, ≈ 9 s cada una) + F1/F4 de las corridas anteriores | ≈ 6 min | `corrida.log` de P15 | ≈ 15 min |
| 3 | 3.1 dos pasadas de C12 y C13 (vacía y fija) ≈ 5 min, congelado ≈ 1 min; 3.2 C1–C13 ≈ 8 min + C1v 1161 s + C2v 121 s + C11 4208 s ≈ 91 min; 3.3 segundos | ≈ 105 min | `meta.json` | ≈ 2 h |
| 4 | propuestas de texto, informe, PR | ≈ 0 min de máquina | — | ≈ 2 h |

Avisos por regla 4b: la actividad de 3.2 (> 30 min) se pide con aprobación explícita y alternativas antes de lanzarla (CONSULTA 0, pregunta c, y confirmación al abrir la Etapa 3). Ninguna otra actividad pasa de 10 min.

## Pasos por commit

1. Etapa 0: este archivo (hoja de ruta + inventario).
2. Etapa 1: (a) `Tarea_5.py: opción PERMEO_ANISO=iso|x` (único commit de código de la etapa); (b) informe de 1.2 y 1.3 en esta hoja.
3. Etapa 2: informe de 2.1–2.4 (con los archivos de comparación que se guarden en `regresion/logs/aniso_nativa/`).
4. Etapa 3: (a) `casos_tarea5.py` + referencias C12 y C13 (+ `piso_ruido.csv`, +`verificar_paso_t5.sh` si se aprueba); (b) informe de la regresión completa.
5. Etapa 4: propuestas en `tarea_5/PROPUESTA_ANISO_NATIVA.md` (sin tocar README, TABLA_FORMA_X, INDICE_TESIS ni `HOJA_DE_RUTA_REFACTOR.md`); informe final aquí; PR sin merge.

## Decisiones pendientes (CONSULTA 0)

(a) diseño de 0.4 (nombre, valores, sufijo `_anisox`, fila de parámetros, línea `[ANISO]`); (b) crear C12 y C13 con las corridas de 0.5 (y, opcional, un C14 capa1d en x); (c) regresión completa final ≈ 92 min; (d) edición mínima de `verificar_paso_t5.sh` para que incluya C12 y C13 (no está en la lista aprobada).

## Informes por paso


### Etapa 1 (2026-11-23)

**1.1 Edición.** Commit `ad18e95`, solo `tarea_5/Tarea_5.py` (+16 −1). Cambios: línea de cabecera de `PERMEO_ANISO`; `Config.aniso: str = 'iso'` (último campo, con valor por defecto); en `leer_config`, lectura (`vacío = ausente = iso`), validación, sufijo `_anisox` en `suf` y `suf_csv` antes de `NOSUF`; en `SistemaTubo.__init__`, `formas['KpP'] = inner(p.dx(0), q.dx(0)) * dx(SOLID)` y la línea `[ANISO]` solo si vale x; en `escribir_resultados`, fila `PERMEO_ANISO` solo si no es iso. El diccionario `formas`, su orden y todo el camino `iso` quedan como estaban.

**1.2 Comprobación inmediata.** Evidencia: se corrieron C2 (capa1d), C8 (sufijos, Lafarge, escala) y C9 (NOSUF) con caché fija, antes de editar (pasada `anisonativa_base`, código de `main`), con la variable ausente (`anisonativa_ausente`) y con `PERMEO_ANISO=iso` (`anisonativa_iso`).
- Lista de archivos idéntica en las tres pasadas; PNG idénticos byte a byte (4/4, 3/3, 3/3).
- `comparar_tarea5.py ref-dir` entre base y cada pasada nueva: **PASA en las 6 comparaciones** (líneas impresas y números del log idénticos, máx. rel. 0).
- CSV: C9 idéntico byte a byte. En C2 y C8 difieren solo columnas de **sensibilidad** (`dR_abs_por_*`, `dA_por_*`, `*_err_std`): hasta 2.5e-10 relativo en C2 y 2.7e-11 en C8. Las columnas principales (R, A, presiones, impedancias, rho, C) son idénticas bit a bit. Es ruido de corrida a corrida ya documentado (README de regresión: columnas informativas, tolerancia de columnas 1e-9): repitiendo el *mismo* código nuevo, C2 vuelve a diferir en `R_abs_err_std` en 1.3e-11 (C8, 0).
- Valor inválido (`y`, `X`, `iso1`, `x ` con espacio): `ValueError: PERMEO_ANISO = 'y' no es válido: use 'iso' (columna isótropa, por defecto) o 'x' (flujo solo en x).` en 1.6 s, antes de crear malla o archivos (0 archivos creados). Es un `ValueError` con traza corta, no un `SystemExit`: se eligió para no cambiar la manejo de errores de `main`; el mensaje es lo único que hay que leer.
- `leer_config` directa: ausente = vacío = `iso` (mismo `suf`, `suf_csv`, `aniso`); `x` → `..._anisox`; `x`+`NOSUF` → sin sufijo; `x`+`capa1d`+`PERMEO_E` → `..._E1e+09_jfm_pei_celda_capa1d_anisox`.
- No verificado: un valor vacío en una corrida completa (la prueba que intenté falló por una carpeta de caché inexistente, error mío del ensayo); se cubre con la prueba directa de `leer_config` y con que el código es `env.get(...) or 'iso'`.

**1.3 Regresión.** `bash regresion/verificar_paso_t5.sh anisonativa_e1` → **C1 a C10: PASAN las 10** (`VERIFICACION_PASO anisonativa_e1 rc=0`). No se tocó ninguna referencia (`git diff origin/main` sobre `regresion/referencias_tarea5`, `comun` y `tarea_1`–`tarea_4`: vacío). Logs en `regresion/logs/refactor_t5/anisonativa_e1/`.

**Tiempos.** 1.0 base: 24 s (estimado 60 s). 1.2: ≈ 24 s por pasada de 3 casos, 3 pasadas + 1 repetición (estimado ≈ 2 min). 1.3: suma de tiempos de los casos 349.8 s (estimado 352 s; error < 1 %). Total máquina de la etapa ≈ 8 min (estimado 9). Sin ajustes a las estimaciones que quedan.

### Etapa 2 (2026-11-23)

Archivos: `regresion/logs/refactor_t5/anisonativa_e2/` (`comandos.sh`, `comandos_tubo.sh`, `comparar_x.py`, `comparaciones.txt` y los logs de cada corrida). Todas las corridas usan una copia de la caché de celda de la corrida de P15 que se compara, así que la tabla de celda es la misma. Corridas en serie; todas con código 0.

**2.1 Forma x nativa frente a los CSV de P15 (hechos con `tubo_anisotropo.py`).** Criterio: max|Δ| de R_Re, R_Im y A ≤ 1e-10.
- **N12** (`PERMEO_ANISO=x PELICULA=mm_pe PERMEO_ESCALA=0.05`, 100 f, con F1, F3, F4): max|Δ| = **0** en R_Re, R_Im y A.
- **N13** (`PERMEO_ANISO=x FREQ_RANGO=262.75,264.25,31 NOVAL=1`, escala 1): max|Δ| = **1.0e-11** en los tres (≤ 1e-10; es un paso del último dígito del CSV, que se escribe con 10 decimales).
- Columnas informativas (sensibilidades, impedancias): hasta 8.8e-11 relativo en N12 y 3.2e-10 en N13, del orden del ruido ya medido en 1.2.
- Los dos CSV de parámetros tienen exactamente una fila nueva respecto de P15, `PERMEO_ANISO = x`, y ningún valor distinto. Los nombres llevan `_anisox`; los de P15 no (los hizo la subclase con `PERMEO_ANISO` sin definir).
- El log de cada corrida lleva la línea `[ANISO] … FLUJO SOLO EN x … [SUPUESTO]` una vez.

**2.2 Equivalencia de mecanismos (mm_pe e005).** `tubo_anisotropo.py` se corrió sin editarlo, directamente (no con `correr.py`, que no sabe abrir el log de un script en una carpeta anidada como `p7/`; no se editó `correr.py`).
- **T1** (`PERMEO_ANISO` sin definir, `--forma x`): frente a P15 max|Δ| = 0; frente a N12 (nativo) max|Δ| = 0. Es decir, la subclase sobre el `Tarea_5.py` nuevo sigue reproduciendo lo de siempre.
- **T2** (`PERMEO_ANISO=x` más `--forma x`): frente a N12, max|Δ| = 0. **Sin doble aplicación:** la subclase *reemplaza* `mats[2]`, no la compone, y su propia línea lo demuestra: con la variable sin definir imprime `||Kp_iso||_F = 9.831366e-01, ||Kp_x||_F = 2.731722e-01`; con `PERMEO_ANISO=x` imprime `||Kp_iso||_F = 2.731722e-01` (la matriz "vieja" ya era la x). Quedan 1 línea `[ANISO]` y 1 línea `[P7 B]`.
- **T3** (`PERMEO_ANISO=x` más `--forma iso`): frente a N12, max|Δ| = 0, o sea el resultado es de forma x. **Aviso para el texto:** la subclase imprime `[P7 B] forma de la columna: ISÓTROPA (Tarea_5.py sin cambios)` aunque la matriz sea la x. Esa línea es engañosa en esa combinación; la que manda es `[ANISO]`. No se editó el script. Combinación a evitar: `--forma iso` con `PERMEO_ANISO=x`.

**2.3 Controles bajo x.**
- **F1** (conservación de energía, sin pérdidas y columnas de aire): N12 ≤ 8.92e-12; capa1d x ≤ 9.11e-12 (los de iso en capa1d: 9.11e-12). Igual que los 8.93e-12 de P15. Sigue siendo un control válido de conservación de energía, **no** de que la columna x se comporte como aire (con aire solo hay `d²/dx²` en la columna).
- **F3** (elástica, rígida, sin películas, con la matriz x en los tres): `[F3] max |A_elástica − A_rígida| = 0.000; max |A_elástica − A_sin| = 0.141` en N12; capa1d x idéntico al de iso (0.053 y 0.125).
- **F4 y E:** PASS en N12 (A de 1.206e-03 a 0.325852; Re H mín. 2.731e+04) y en capa1d x (A máx. 0.133397 frente a 0.133394 en iso).
- **F2 (la pregunta abierta de P14): NO es estrictamente igual bajo x, cambia poco.** capa1d, 19 f, caché fija de C2: `max|A_FEM − A_TMM|` = 6.950e-05 (iso; igual al de la referencia C2) → **7.122e-05** (x); `max|R_FEM − R_TMM|` 8.998e-04 → 9.198e-04. Los CSV difieren en R_Re 4.3e-06, R_Im 2.0e-05 y A 3.1e-06 (Zs_Im hasta 1.1e-03 relativo en columnas informativas). Interpretación: en `capa1d` la solución exacta es 1D, pero el FEM discreto con P2 en tetraedros tiene componentes transversales del orden del error de discretización, y la forma x las elimina de la columna; la diferencia (≈ 2.5 % del propio desajuste FEM–TMM) es de ese orden. F2 sigue pasando su umbral de la suite (`permeo_validar.py` l. 61: A < 1e-3) con holgura de 14 veces. Se mide, no se deduce: el argumento "no cambia" de 0.3 era incorrecto por esa diferencia pequeña.

**2.4 Lo que NO se verifica.**
1. La orientación de los canales a lo largo de la onda (decisión D3) sigue siendo **[SUPUESTO]**. Esta etapa solo comprueba que la implementación nativa equivale a la de P7: no valida la física de la forma x ni la compara con una microestructura resuelta.
2. De las 11 corridas x de P15 se rehicieron nativamente solo 2 (mm_pe e005 y la ventana conectada). Las otras 9 usan el mismo camino de código; su F1 y F4 (≤ 8.93e-12, PASS) vienen de P15 con la subclase, no de esta etapa.
3. No se corrió `PERMEO_ANISO=x` con otras morfologías (cerrada, dead_end, mixta), con la celda WM, con el motor asintótico, con `mpirun -n 2` ni con `NOSUF` de punta a punta (`NOSUF` solo en `leer_config`). Quedan cubiertas en la regresión solo las dos corridas de C12 y C13.
4. Un valor vacío de `PERMEO_ANISO` en una corrida completa (solo se probó `leer_config`).

**Tiempos.** `comandos.sh` (N12, N13, F2 iso y F2 x, con T1–T3 fallidos por la ruta del log de `correr.py`) 64 s; `comandos_tubo.sh` (T1–T3) 104 s; comparaciones 2 s. Total de máquina ≈ 3 min (estimado 6 min; el error supera el 50 % a la baja, por las cachés copiadas; no cambia las estimaciones de la Etapa 3, que vienen de `meta.json`).

### Etapa 3 (2026-11-23)

Aprobaciones del usuario al abrir la etapa: C12, C13 **y C14** (capa1d en x, F2 bajo x) y la regresión completa de ≈ 92 min.

**3.1 Referencias nuevas.** Commits `94485c9` (casos), el de las referencias y el de `verificar_paso_t5.sh`.
- `regresion/casos_tarea5.py`: C12 (`PERMEO_ANISO=x PELICULA=mm_pe PERMEO_ESCALA=0.05`, 100 f, F1, F3, F4), C13 (`PERMEO_ANISO=x FREQ_RANGO=262.75,264.25,31 NOVAL=1`, conectada JFM a escala 1) y C14 (`PERMEO_ANISO=x GEOMETRIA=capa1d FREQ_RANGO=100,1000,19 COMPARAR_CIERRES=1`); se agregan a `CON_CACHE_FIJA`. Los casos existentes no cambian.
- Método (igual que C1–C10): pasada `anisonativa_refA` con caché vacía (92.8 + 90.3 + 130.0 s = 313 s; estimado 255 s, +23 %) → las tablas de celda se copiaron **a mano** a `referencias_tarea5/C12|C13|C14/cache_tablas/` (con su `LEEME.txt`) → pasadas `refB` y `refC` con caché fija (≈ 58 s cada una; 116 s las dos, estimado 3 min) → `comparar_tarea5.py piso refB refC` → `congelar refB`.
- Por qué a mano: `congelar_cache_tarea5.py` recorre `CON_CACHE_FIJA` y hace `rmtree` + copia de cada caso de la lista; con la lista ampliada habría reescrito (o borrado, sin pasada A) las cachés de C1–C10. No se ejecutó.
- Piso de ruido de las columnas principales: **0** en C12, C13 y C14; de columnas informativas 1.46e-10, 0 y 4.97e-11. Tolerancias en las referencias: 1e-10 / 1.46e-9, 1e-10 / 1e-9 y 1e-10 / 1e-9. `piso_ruido.csv` solo agrega 3 filas (`git diff`: +3 −0).
- `comparar_tarea5.py ref refC C12 C13 C14`: **las tres PASAN** frente a lo recién congelado. Y lo congelado coincide con lo medido antes: C12 frente a P15, max|Δ| de R_Re, R_Im y A = 0; C13 frente a P15, 1.0e-11; C14 frente a la corrida F2 de la Etapa 2, 0 (con `[F2]` = 7.122e-05 y 9.198e-04). Cada `corrida.log` lleva una sola línea `[ANISO]`.
- Las referencias C1–C11, C1v y C2v no se tocaron (`git status`: solo `C12/`, `C13/`, `C14/` nuevas y `piso_ruido.csv` modificado).
- `regresion/verificar_paso_t5.sh`: edición mínima aprobada (CONSULTA 0, d): el comparador de la parte fija recibe `C12 C13 C14` y se actualiza el comentario (2 líneas). `casos_tarea5.py --cache-fija` ya corre `CON_CACHE_FIJA` completo.

**3.2 Regresión completa.** `bash regresion/verificar_paso_t5.sh anisonativa_completo completo`, lanzado con `nohup setsid` a las 01:51 UTC y terminado con `rc=0` a las 03:27 (5770 s = 96.2 min). Logs en `regresion/logs/refactor_t5/anisonativa_completo/`.

| Caso | Resultado | Tiempo real (s) | Tiempo de referencia (s) |
| --- | --- | --- | --- |
| C1 a C10 (caché fija) | **PASAN los 10** | 350.3 en total (C1 276.4) | 352.5 en total (C1 285.2) |
| C12, C13, C14 (forma x, caché fija) | **PASAN los 3** | 37.4, 7.6, 9.3 | 40.2, 8.0, 10.4 (de las pasadas de 3.1) |
| C1v (caché vacía) | **PASA** | 651.6 | 1161.2 |
| C2v (caché vacía) | **PASA** | 127.8 | 121.0 |
| C11 (suite A–F, 110 filas) | **PASA** (sale con código 1, igual que su referencia: D7 documentado) | 4584.0 | 4207.6 |

- Los 16 casos terminaron en `PASA` con tolerancia 1e-10 en las columnas principales. Archivos y PNG: iguales a la referencia en todos (los PNG idénticos por md5 son informativos). Tablas de celda recalculadas en C1v, C2v y C11: diferencias de ≤ 1e-11 relativo.
- C12, C13 y C14 siguen pasando con la corrida desde cero, con la tabla de celda congelada.
- **Tiempos.** Total 96.2 min frente a 94 estimados (+2 %). Diferencias por caso: C1v 44 % más rápido que su referencia (651.6 s frente a 1161.2 s; la referencia se midió con otra carga) y C11 9 % más lento. Ninguna supera el 50 %: no se corrigen las estimaciones restantes.

**3.3 Entorno y archivos no tocados.**
- `regresion/verificar_entorno.py`: 244 paquetes idénticos; hash `9e7c0b9d730068c5575f68d69079a5a9a2d3ace6763132b4b1f208af042a4cd0` = hash de las referencias. Los dos comparadores (`comparacion_fija.log` y `comparacion_completo.log`) imprimen la misma línea de entorno, sin AVISO.
- **No se tocó `comun/` ni `tarea_1` a `tarea_4`.** `git diff --stat origin/main` sobre esas carpetas, las referencias C1–C11, C1v, C2v y `tarea_5/resultados_fase2/`: vacío.
- Archivos *modificados* (no nuevos) respecto de `main`: `tarea_5/Tarea_5.py`, `regresion/casos_tarea5.py`, `regresion/verificar_paso_t5.sh` y `regresion/referencias_tarea5/piso_ruido.csv` (+3 filas). Nada más.

### Etapa 4 (2026-11-23)

**4.1 y 4.2.** Se escribió `tarea_5/PROPUESTA_ANISO_NATIVA.md` (único archivo nuevo de la etapa; 0 min de máquina): texto de cómo correr la forma x desde `Tarea_5.py`, de `tubo_anisotropo.py` como mecanismo histórico (equivalencia 0 y 1e-11, sin doble aplicación, combinación a evitar) y de lo no verificado; y propuestas con texto antes/después para `README.md` (3 pasajes), `TABLA_FORMA_X.md` (vía su generador), `INDICE_TESIS.md` (por defecto sin filas nuevas; 3 filas opcionales) y `HOJA_DE_RUTA_REFACTOR.md` (3 adiciones, entre ellas la trampa de `congelar_cache_tarea5.py`). No se editó ninguno de esos cuatro documentos.

**CONSULTA 4 y aplicación.** El usuario eligió aplicar README, `HOJA_DE_RUTA_REFACTOR.md`, `TABLA_FORMA_X.md` e `INDICE_TESIS.md`. Los tres primeros se aplicaron en un commit cada uno (`99b7648`, `3478454`, `2dbd6df`): README (16 casos, tiempos, cómo correr la forma x, mecanismo histórico), la hoja de refactor (nota posterior, comandos y la trampa de `congelar_cache_tarea5.py`) y el generador de la tabla, que se regeneró en 7 s (estimado 5 s): `TABLA_FORMA_X.csv` sin cambios, `.md` con +3 líneas de texto, comprobación contra el índice con `DISCREPA 0`. Para el índice, al ver que sus filas necesitan la cifra escrita junto a un ancla en un documento que el verificador recorra y ninguno la tiene, se preguntó de nuevo: **no agregar filas** (opción recomendada, confirmada). No se editaron `indice_verificar.py` ni `INDICE_TESIS.md`.

## 4.3 Informe final

**Qué se hizo.** `Tarea_5.py` tiene la opción `PERMEO_ANISO=iso|x` (por defecto `iso`). Con `x`, la matriz `KpP` de la columna es `∫ dp/dx dq/dx` en lugar de `∫ grad p · grad q`; es lo mismo que hacía la subclase de `p7/tubo_anisotropo.py`, ahora con un solo comando. La orientación D3 sigue siendo **[SUPUESTO]**.

**Diff de `tarea_5/Tarea_5.py`** (commit `ad18e95`, +16 −1; `git diff e6bea62 -- tarea_5/Tarea_5.py`):
- cabecera: 4 líneas de comentario de la variable;
- `Config.aniso: str = 'iso'` (último campo, con valor por defecto);
- `leer_config`: `aniso = env.get('PERMEO_ANISO') or 'iso'`, `ValueError` claro si no es `iso` o `x`, sufijo `_anisox` en `suf` y `suf_csv` antes de `NOSUF`, y `aniso=aniso` en la construcción;
- `SistemaTubo.__init__`: si `cfg.aniso == 'x'`, `formas['KpP'] = ufl.inner(p_t.dx(0), q_t.dx(0)) * dx(SOLID)` y la línea `[ANISO]` en el log; con `iso` esa rama no se ejecuta;
- `escribir_resultados`: fila `PERMEO_ANISO` solo si no es `iso`.

**Resultados de regresión.** `verificar_paso_t5.sh anisonativa_e1` (C1 a C10): 10 de 10 PASAN. `verificar_paso_t5.sh anisonativa_completo completo`: **16 de 16 PASAN** (C1–C10, C12–C14, C1v, C2v y C11; C11 sale con código 1 igual que su referencia, D7). Entorno con hash `9e7c0b9d…4cd0`, igual al de las referencias. No se tocó `comun/`, `tarea_1` a `tarea_4` ni las referencias existentes. Archivos *modificados* respecto de `main`: `Tarea_5.py`, `casos_tarea5.py`, `verificar_paso_t5.sh`, `piso_ruido.csv` (+3 filas), README, `HOJA_DE_RUTA_REFACTOR.md`, `TABLA_FORMA_X.md` y su generador `tabla_forma_x.py`; el resto son archivos nuevos (hoja de ruta, propuesta, referencias C12–C14 y logs).

**Equivalencia con P7, P14 y P15.** Forma x nativa frente a los CSV de P15: `mm_pe` a escala 0.05, max|Δ| = 0; conectada JFM de 31 f a escala 1, 1.0e-11 (≤ 1e-10). `tubo_anisotropo.py` sobre el `Tarea_5.py` nuevo: 0. Con `PERMEO_ANISO=x` más `--forma x`: 0 y sin doble aplicación. F1 ≤ 9.1e-12, F4 PASS.

**Tiempos reales frente a estimados.**

| Actividad | Real | Estimado | Diferencia |
| --- | --- | --- | --- |
| Entorno (recreación) | 17 s | ≈ 60 s | −72 % |
| Etapa 1 (base, 1.2 y C1–C10) | ≈ 8 min | 9 min | −11 % |
| Etapa 2 | ≈ 3 min | 6 min | −50 % |
| 3.1 (pasada con caché vacía; pasadas B y C) | 5.2 min; 1.9 min | 4.3 min; 3 min | +21 %; −37 % |
| 3.2 regresión completa | 96.2 min | 94 min | +2 % |
| Regeneración de la tabla | 7 s | 5 s | +40 % |

Todas las diferencias grandes son de actividades de segundos o minutos; ninguna cambia el plan.

**Hallazgos.**
1. **F2 sí cambia bajo x**, aunque poco: `max|A_FEM − A_TMM|` pasa de 6.950e-05 a 7.122e-05 y sigue pasando el umbral de la suite (1e-3). La suposición de 0.3 ("no cambia") era incorrecta; C14 lo congela.
2. **Combinación a evitar:** `PERMEO_ANISO=x` con `tubo_anisotropo.py --forma iso` da resultado x pero el log de P7 dice «ISÓTROPA». Documentado en el README y la propuesta.
3. **`congelar_cache_tarea5.py` es peligroso con `CON_CACHE_FIJA` ampliada** (reescribiría las cachés de C1 a C10). No se ejecutó; las tablas de C12 a C14 se copiaron a mano. Registrado en `HOJA_DE_RUTA_REFACTOR.md` (trampa 6).
4. **`correr.py` no admite un script en una carpeta anidada** (`p7/`): `tubo_anisotropo.py` se lanzó directamente. No se editó.
5. **Ruido de corrida a corrida** de ≤ 2.5e-10 relativo en columnas de sensibilidad (informativas), ya conocido: no afecta a R, A ni a las tolerancias.
6. El error de valor inválido es un `ValueError` con traza corta (no `SystemExit`), elegido para no cambiar el manejo de errores de `main`.

**No verificado.** Orientación D3 (**[SUPUESTO]**); 9 de las 11 corridas x de P15 no se rehicieron nativamente; la forma x con otras morfologías, la celda WM, el motor asintótico, MPI y `NOSUF` de punta a punta; un valor vacío de `PERMEO_ANISO` en una corrida completa.

**Queda del lado del usuario.** Revisar y mergear la PR (no se mergea desde esta sesión); decidir si alguna vez se quiere que el índice tenga filas de la equivalencia (necesitaría un párrafo en un documento de resultados); la trampa 6 de la hoja de refactor sugiere, si se quiere, proteger `congelar_cache_tarea5.py` (no se editó).
