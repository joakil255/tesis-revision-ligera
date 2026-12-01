# Prueba de regresión

Referencias congeladas de lo que producen hoy los scripts de `tarea_1` a `tarea_5`, para comparar contra ellas cualquier refactorización.
Plan, decisiones y resultados de cada etapa: [`HOJA_DE_RUTA_REFERENCIAS.md`](HOJA_DE_RUTA_REFERENCIAS.md). Columnas de los CSV: [`COLUMNAS.md`](COLUMNAS.md).

## 1. Entorno

Hay dos archivos de entorno y sirven para cosas distintas:

| Archivo | Para qué | Qué fija |
| --- | --- | --- |
| `environment.yml` (raíz) | **trabajar**: desarrollar, correr los scripts, entorno nuevo en otra máquina | solo las dependencias directas (versión y build). Las indirectas las resuelve conda-forge el día que se crea: el 2026-11-10 ya daban 6 paquetes más nuevos y el 2026-11-11, 8 (sección 1.1). |
| `regresion/entorno_explicito.txt` | **regresión**: correr `comparar.py`, `comparar_tarea5.py`, medir el piso de ruido o regenerar referencias | los 244 paquetes con URL y md5: reproduce exactamente el entorno con que se hicieron las referencias (hash `9e7c0b9d…4cd0`, `regresion/entorno.txt`). |

```bash
micromamba create -y -p ~/envs/fenicsx-complejo -f regresion/entorno_explicito.txt
```

Comprobar que un entorno es el de las referencias (código 0 = idéntico; 1 = distinto, con la lista de cada paquete que difiere en versión, build o md5, o que falta o sobra; 2 = no es un entorno conda):

```bash
~/envs/fenicsx-complejo/bin/python regresion/verificar_entorno.py
```

```bash
python3 regresion/verificar_entorno.py ~/envs/fenicsx-complejo
```

Sin argumento verifica el entorno del intérprete que lo ejecuta (o `CONDA_PREFIX`); solo usa la biblioteca estándar y lee `<entorno>/conda-meta/`, así que no necesita micromamba. `comparar.py` y `comparar_tarea5.py` hacen la misma verificación al empezar, sobre el entorno de `PYTHON_FX` (el que corre los scripts), e imprimen una línea `entorno (PYTHON_FX): … = regresion/entorno_explicito.txt` o un **AVISO** con las diferencias. El aviso no cambia el resultado ni el código de salida: la comparación sigue, pero con otro entorno la diferencia esperada ya no es necesariamente 0 y, si algo falla, hay que volver a medir el piso de ruido antes de culpar al código. `bash regresion/herramientas/verificar_entorno.sh <ruta>` hace la comprobación anterior (versiones, `PETSc.ScalarType` y hash, con micromamba).

### 1.1 Qué cambia con `environment.yml`

Entorno creado desde `environment.yml` el 2026-11-11 (`regresion/logs/verificacion_entorno/verificar_fx_yml_hoy.log`): 245 paquetes, hash `778a8e36…`, 8 diferencias con la lista explícita: `font-ttf-ubuntu`, `freeimage`, `imath`, `libclang-cpp23.1`, `libclang13`, `libraw`, `openexr` (otra versión o build) y `openjph` (sobra). Son bibliotecas de imagen, fuentes y libclang; PETSc, MUMPS, OpenBLAS, MPICH, dolfinx, numpy y scipy quedan iguales. El 2026-11-10 eran 6 (sin `libclang`): la lista crece con el tiempo, por eso la regresión usa la lista explícita.

`regresion/correr.py` usa por defecto `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`. Para usar otro intérprete:

```bash
export PYTHON_FX=~/envs/fenicsx-complejo/bin/python
```

## 2. Uso

Volver a correr un script y compararlo con su referencia (código de salida 0 = pasa, 1 = falla):

```bash
python3 regresion/comparar.py tarea_3/tarea3_vidrio.py --correr
```

Comparar una salida que ya existe (carpeta con los `resultados*.csv`):

```bash
python3 regresion/comparar.py tarea_4/Tarea_4.py --nueva <carpeta>
```

Todos los scripts cubiertos (≈ 1.9 h en 4 CPU según los tiempos de las referencias, sobre todo `tarea3_diagnostico`, `Tarea_3` y `tarea_2`; antes del retiro de `tarea3_err`, ≈ 3.0 h):

```bash
python3 regresion/comparar.py --todos --correr
```

`--correr` lanza el script con `regresion/correr.py` en `regresion/trabajo/<tarea>/<script>/comparar_<fecha>/` (ignorado por git). Usa `MPLBACKEND=Agg`, `NO_SHOW=1` y las variables guardadas en `meta.json`; para `Tarea_5.py` son `NOVAL=1 FREQ_RANGO=200,320,13` con caché vacío. No escribe nada dentro de las carpetas `tarea_*`.

## 3. Qué compara

Fila por fila, para cada `resultados*.csv` de la referencia:

| Métrica | Definición |
| --- | --- |
| \|R\| | \|\|R\|_nueva − \|R\|_ref\| / max(\|R\|_ref, 1e-12) |
| fase de R | \|angle(R_nueva) − angle(R_ref)\| envuelta a [0, π] [rad] |
| A | \|A_nueva − A_ref\| / max(\|A_ref\|, 1e-12) |
| (tarea_1) | \|p_fondo\| y fase de p_fondo, en lugar de R y A |

Pasa si las tres métricas son ≤ la **tolerancia del script** (`meta.json`), la rejilla de frecuencias es idéntica y no falta ninguna columna de la referencia. Informa la fila y la frecuencia del máximo. Las demás columnas (sensibilidades, impedancias, coeficientes) se informan como "[informativo]" pero no deciden: su último dígito impreso puede variar entre corridas idénticas (hasta 1.3e-9 relativo en valores de ~1e-7).

**Tolerancia** = max(1e-10, 10 × piso de ruido). El piso de ruido medido es 0 en los 11 scripts: tres corridas idénticas dan las mismas 11 cifras del CSV (`piso_ruido.csv`). Por eso la tolerancia es 1e-10 en todos.

## 4. Scripts cubiertos

`tarea_1/tarea_1.py`, `tarea_2/tarea_2.py`, `tarea_3/Tarea_3.py`, `tarea3_diagnostico.py`, `tarea3_vidrio.py`, `tarea3_rapido.py`, `tarea3_materiales.py` (copia de `tarea_3`), `tarea_4/Tarea_4.py`, `tarea_4/tarea3_biot.py` y `tarea_5/Tarea_5.py` (corrida corta). Los que no se cubren, y por qué, están en la sección 2 de la hoja de ruta. `tarea3_err.py` se retiró con su referencia: usaba `eta_s = 2000`, un valor de prueba, y con el valor oficial 0.12 es `tarea3_diagnostico.py` sin el diagnóstico ([`diagnostico_eta_s/INFORME.md`](diagnostico_eta_s/INFORME.md)).

**Casos derivados** ([`casos_derivados.py`](casos_derivados.py)): copias de un script con líneas sustituidas, para cubrir un camino que el valor por defecto no recorre. El script del repo no se toca: `correr.py` escribe la copia en la carpeta de trabajo y la corre; cada sustitución tiene que encontrar su línea exactamente una vez. Se nombran como un script que no existe y se usan igual (`comparar.py tarea_3/tarea3_materiales_EPDM.py --correr`; `--todos` los incluye cuando tienen referencia).

| Caso | Script base | Sustitución | Para qué | Referencia |
| --- | --- | --- | --- | --- |
| `tarea_3/tarea3_materiales_EPDM.py` | `tarea_3/tarea3_materiales.py` | `MATERIAL = 'EPDM'` | camino elástico (`lame`, `fijar_parametros`, `sens_rhs`), donde estuvo el error de λ y μ intercambiados ([`diagnostico_p9/INFORME.md`](diagnostico_p9/INFORME.md)); el material por defecto es granular y no pasa por ahí. `tarea_4/tarea3_materiales.py` es una copia idéntica (mismo md5) y queda cubierta solo mientras siga siéndolo | `referencias/tarea_3/tarea3_materiales_EPDM/` (aprobada por el usuario el 2026-11-11); piso de ruido 0 en \|R\|, fase y A (3 corridas, ≈ 2 min cada una), tolerancia 1e-10. Con λ y μ intercambiados en la copia falla con \|R\| rel. 8.7e-3 |
| `tarea_3/tarea3_materiales_EPDM_3col.py` | `tarea_3/tarea3_materiales.py` | `MATERIAL = 'EPDM'`, `N_cols = 3`, `gap_x = 0.02` | el mismo camino elástico con la geometría de `tarea3_rapido.py`, para la prueba cruzada (sección 4.1) | ninguna: se compara con la referencia de `tarea3_rapido` |

### 4.1 Prueba cruzada entre implementaciones

Una referencia solo dice que un script no cambió: el error de `lame()` (λ y μ intercambiados en `tarea3_rapido.py`) quedó congelado en su referencia y la regresión lo dio por bueno. `tarea3_rapido.py` y `tarea3_diagnostico.py` modelan lo mismo con códigos distintos, así que se comparan entre sí (solo lee CSV, sin correr nada):

```bash
python3 regresion/cruzada_rapido_diagnostico.py
```

Pasa si los parámetros físicos coinciden, la rejilla es la misma y, con tolerancia absoluta 1e-10, máx \|R_rapido − R_diagnostico\| (complejo) y máx \|A_rapido − A_diagnostico\| (hoy 1.0e-11 y 1.5e-13) y la columna `dif_linea_base_sens_vs_principal_R` de `tarea3_diagnostico` (hoy 2.4e-13: su forma de sensibilidad con `fem.Constant` reproduce su barrido principal). Con `--rapido <dir>` / `--diagnostico <dir>` compara corridas en lugar de referencias. `comparar.py --todos` la agrega al final y la cuenta en el resultado. Con λ y μ intercambiados a propósito en una copia de `tarea3_rapido.py`, falla con \|ΔR\| = 7.96e-3 y \|ΔA\| = 1.50e-2; con las referencias anteriores a la corrección, falla además la línea base (7.75e-3) (`logs/cobertura_camino_elastico/paso2_cruzada.log`). Después de regenerar la referencia de cualquiera de las dos, correrla antes del commit.

**Camino elástico de `tarea3_materiales.py`.** Con su geometría propia (4 columnas, `gap_x` = 0.015) no tiene con qué compararse, pero el caso derivado `tarea_3/tarea3_materiales_EPDM_3col.py` (EPDM, `N_cols = 3`, `gap_x = 0.02`, sin tocar el script) da R y A **idénticos bit a bit** a la referencia de `tarea3_rapido` en las 100 frecuencias (≈ 70 s); con λ y μ intercambiados en la copia, \|ΔR\| = 7.96e-3 (`logs/cobertura_camino_elastico/paso3_materiales_3col.log`). No tiene referencia propia: se corre y se pasa con `--materiales`:

```bash
python3 regresion/correr.py tarea_3/tarea3_materiales_EPDM_3col.py <etiqueta>
```

```bash
python3 regresion/cruzada_rapido_diagnostico.py --materiales regresion/trabajo/tarea_3/tarea3_materiales_EPDM_3col/<etiqueta>
```

## 5. Contenido de esta carpeta

| Archivo | Para qué |
| --- | --- |
| `comparar.py` | prueba de regresión |
| `correr.py` | lanza un script en una carpeta aislada; mide tiempo y memoria |
| `referencias/<tarea>/<script>/` | CSV, parámetros, `corrida.log`, `meta.json` (commit, md5, hash del entorno, tolerancia) |
| `referencias_original/` | salidas del código **anterior** a la Etapa 3 (nombres sin unidad, sin Z_s ni sensibilidad nueva) |
| `piso_ruido.py`, `piso_ruido.csv`, `piso_ruido_pares.csv` | medición del piso de ruido |
| `crear_referencias.py` | regenera `referencias/` desde una corrida |
| `casos_derivados.py` | casos que corren una copia de un script con líneas sustituidas, o el script original con variables de entorno (secciones 4 y 9) |
| `CONFIG_ENTORNO.md`, `HOJA_DE_RUTA_CONFIG.md`, `PROPUESTA_CASOS_CONFIG.md` | configuración por variables de entorno de `tarea_1`, `tarea_2`, `Tarea_3` y `tarea3_rapido`: variables, hoja de ruta de la rama `config-entorno` y casos de regresión (sección 9) |
| `cruzada_rapido_diagnostico.py` | prueba cruzada `tarea3_rapido` ↔ `tarea3_diagnostico` sobre las referencias (sección 4.1); versión permanente de `diagnostico_p9/comparar_rapido_diagnostico.py`, que queda como reproducción del INFORME |
| `etapa1.sh`, `etapa2.sh`, `etapa3.sh` | corridas de cada etapa (reanudables) |
| `etapa3_parches.py`, `verificar_etapa3.py` | cambios aprobados de la Etapa 3 y su verificación |
| `comparar_tarea5.py`, `casos_tarea5.py`, `verificar_paso_t5.sh`, `verificar_columnas_t5.py`, `congelar_cache_tarea5.py`, `referencias_tarea5/` | regresión estricta de `Tarea_5.py` (sección 6) |
| `verificar_entorno.py` | compara el entorno con `entorno_explicito.txt` paquete por paquete (sección 1) |
| `diagnostico_p9/` | diagnóstico de P9/P11 (la sensibilidad con `fem.Constant` de `tarea3_diagnostico`/`tarea3_err` no reproduce el barrido principal): scripts `e0`–`e4` e `INFORME.md` |
| `diagnostico_eta_s/` | barrido de `eta_s` con `tarea3_rapido` (0 a 2000), valor oficial 0.12 y retiro de `tarea3_err.py`: `barrido_eta_s.py` e `INFORME.md` |
| `diagnostico_c0/` | pico de `dA_por_c0` de `tarea3_rapido.py` (P13): sensibilidad linealizada evaluada de forma no lineal; scripts `e1`, `e2` e `INFORME.md` |
| `INVENTARIO_TUBO.md` | inventario función por función del código repetido del tubo (diff literal) que dio origen a `comun/tubo.py` (sección 8) |
| `herramientas/` | verificación del entorno con micromamba (hash), renombres con `tokenize`, diff por tokens, medición de tiempos |
| `logs/` | logs de todas las corridas citadas |

## 6. Regresión estricta de `tarea_5/Tarea_5.py`

Además de la referencia corta de la sección 4, `Tarea_5.py` tiene 13 casos con un comparador más estricto (refactorización de `Tarea_5.py`, `tarea_5/HOJA_DE_RUTA_REFACTOR.md`):

| Caso | Qué ejercita | Caché de celda |
| --- | --- | --- |
| C1–C10 | defecto completo (F1, F3, F4, F5, sensibilidad), capa1d (F2), morfologías cerrada/dead_end/mixta, motor asintótico, celda WM, opciones (`PERMEO_T`, Lafarge, `NMODOS`, `PERMEO_ESCALA`), `NOSUF`/`MALLA_FACTOR`/`NFREQ`, MPI con 2 procesos | **fija**: tablas CSV congeladas en `referencias_tarea5/<caso>/cache_tablas/` |
| C1v, C2v | C1 y C2 recalculando la celda | vacía |
| C11 | `permeo_validar.py --test` (puertas A–F, 110 filas; termina con código 1 por D7, documentado) | — |

Lista completa: `python3 regresion/casos_tarea5.py --listar`. El comparador revisa **todas** las columnas de todos los CSV (con el mapeo de nombres viejos a nuevos), los parámetros, las líneas de resultado impresas (`[F1]`…`[F5]`, `[E]`, `ADVERTENCIA`, `CSV guardados`, …) y la lista de archivos. Tolerancias por caso en `referencias_tarea5/piso_ruido.csv`: |R|, fase y A, max(1e-10, 10 × piso); demás columnas, max(1e-9, 10 × piso).

Verificar el estado actual (C1–C10 con caché fija, ≈ 5 min; con `completo`, además C1v, C2v y C11, ≈ 90 min):

```bash
bash regresion/verificar_paso_t5.sh <etiqueta>
```

```bash
bash regresion/verificar_paso_t5.sh <etiqueta> completo
```

Por partes (`casos_tarea5.py` corre con el `python3` del sistema; `comparar_tarea5.py` necesita el Python del entorno):

```bash
python3 regresion/casos_tarea5.py <pasada> --cache-fija C1 C2
```

```bash
$PYTHON_FX regresion/comparar_tarea5.py ref <pasada> C1 C2
```

Las corridas quedan en `regresion/trabajo/tarea_5/Tarea_5/refactor_t5/<pasada>/<caso>/` y los logs en `regresion/logs/refactor_t5/<pasada>/`. `regresion/verificar_columnas_t5.py` comprueba aparte que los nombres de columna sean exactamente los nuevos (`nombres`) y recalcula Z_s, z_s, Z_c y k_c desde el propio CSV (`impedancias`). Regenerar estas referencias después de un cambio intencional: `comparar_tarea5.py congelar <pasada> <casos>` (conserva `cache_tablas/`), en un commit aparte.

## 7. Cuando un cambio es intencional

Si una refactorización cambia resultados **a propósito** (por ejemplo, otra malla), la prueba debe fallar. Después de revisar la diferencia, se regenera la referencia: correr el script, ajustar `CUBIERTOS` en `crear_referencias.py` a esa corrida y ejecutar `crear_referencias.py <script>` (solo ese script: sin argumentos regenera todos, y cada referencia se borra antes de copiar, así que las corridas de origen tienen que existir en `regresion/trabajo/`). El cambio va en un commit aparte que explique por qué cambió el resultado.

## 8. Módulo común `comun/tubo.py`

`Tarea_3.py`, `tarea3_rapido.py`, `Tarea_4.py` y `Tarea_5.py` importan `comun/tubo.py` (raíz del repo; cada script agrega la raíz a `sys.path` en la cabecera, sin instalar nada). Contiene lo que estaba repetido: `log`, `reflexion` (R y H12 desde dos micrófonos), `absorcion`, `bandas`, `localizar`, `evaluar_mics`, `crear_ksp_mumps` y `configurar_mumps`. Criterio, diff literal y lo que **no** se movió (y por qué): [`INVENTARIO_TUBO.md`](INVENTARIO_TUBO.md). Cada función se movió en un commit propio, sin cambiar ningún resultado, ninguna referencia ni ningún nombre de columna.

Lo que la regresión cubre del módulo: `comparar.py` de `Tarea_3.py`, `tarea3_rapido.py` y `Tarea_4.py`, y C1–C10 de `Tarea_5.py` (C10 con `mpirun -n 2`, solo con la tabla de celda en caché, T1). Las variantes que no importan `comun/` (`tarea3_diagnostico.py`, `tarea3_vidrio.py`, `tarea3_materiales.py` y su copia de `tarea_4`, `tarea3_biot.py`) conservan las funciones en línea y siguen cubiertas por sus referencias.

**Para cambiar `comun/tubo.py`:** después del cambio, correr `comparar.py` de los cuatro scripts de arriba y C1–C10 (`bash regresion/verificar_paso_t5.sh <etiqueta>`, ≈ 5 min); con cambios en `reflexion`, `absorcion` u otra función que use `Tarea_3.py`, la regresión de ese script tarda ≈ 16 min en solitario (≈ 38 min si corre a la vez que otra).

### 8.1 Verificación del refactor

Logs en `logs/modulo_comun/<paso>/` (por función movida: `paso2`, `log`, `reflexion`, `absorcion`, `bandas`, `localizar`, `leer_mics`, `ksp`, `mumps`) y `logs/modulo_comun/final/` (pasada completa). Entorno: hash `9e7c0b9d…4cd0`.

- **Por función:** `comparar.py --correr` de los scripts editados y C1–C10 con caché fija: PASAN todas las verificaciones (`Tarea_3.py` en `paso2`, `reflexion`, `absorcion` y `mumps`). El texto de las bandas del CSV de parámetros de `Tarea_4.py` es idéntico al de la referencia (`comparar.py` no lo revisa; se comparó con `diff`).
- **Pasada completa, `tarea_3` y `tarea_4`:** los 8 scripts con referencia PASAN (|R|, fase de R y A con diferencia máxima 0.0 exacta en los 8; tolerancia 1e-10): `tarea3_vidrio`, `tarea3_materiales`, `tarea3_materiales_EPDM`, `tarea3_rapido`, `Tarea_4`, `tarea3_biot`, `Tarea_3` y `tarea3_diagnostico`. Los últimos tiempos medidos con dos cadenas a la vez en 4 CPU: `Tarea_3` 38 min, `tarea3_diagnostico` 76 min, `tarea3_rapido` 3.7 min (en solitario ≈ 16, ≈ 71 y ≈ 1 min).
- **Pasada completa, `tarea_5`** (`logs/refactor_t5/mc_final/`, `logs/modulo_comun/final/tarea5_completo.log`): C1–C10 con caché fija, 10/10 PASAN. Con caché vacía y la suite, contra las referencias de `referencias_tarea5/`: C1v PASA (|R| 1.0e-11, fase 1.2e-12 rad, A 0; tolerancia 6.8e-10), C2v PASA (|R| y fase 0, A 2.5e-11; tolerancia 1e-10) y C11 PASA (|R| y fase 0, A 2.5e-11; tolerancia 1.5e-10; `permeo_validacion.csv` de 110 filas idéntico, con el mismo único FAIL, D7). Las diferencias de C1v, C2v y C11 vienen de recalcular la tabla de celda con caché vacía (T2 de `tarea_5/HOJA_DE_RUTA_REFACTOR.md`), no del módulo: con la caché fija todo da 0.
- **Cómo corrió:** la pasada completa se lanzó en dos cadenas a la vez (una de `tarea_5`, otra de `tarea_3`/`tarea_4`) y el contenedor se reinició dos veces durante el Paso 5 y una durante el Paso 4; ambas cadenas son reanudables y se relanzaron, y los casos que ya habían terminado no se repiten. Se repitió desde cero solo lo que estaba a medias (C11 y `tarea3_diagnostico`).

## 9. Configuración por variables de entorno

`tarea_1.py`, `tarea_2.py`, `Tarea_3.py` y `tarea3_rapido.py` se configuran sin editar el código, con los mismos nombres que usa `Tarea_5.py`: `FREQ_RANGO=fmin,fmax,n`, `NFREQ=k`, `MALLA_FACTOR=x`, `NO_SHOW=1`, `NOSUF=1` y, solo en `tarea3_rapido.py`, `NOVAL=1`. Con las variables sin definir cada script produce exactamente lo de siempre (nombres de archivo incluidos). Tabla de variables, valores por defecto y política de sufijos: [`CONFIG_ENTORNO.md`](CONFIG_ENTORNO.md); plan y decisiones: [`HOJA_DE_RUTA_CONFIG.md`](HOJA_DE_RUTA_CONFIG.md).

**Ejemplo.** Una corrida corta de `tarea3_rapido.py` sin pisar la completa:

```bash
NFREQ=10 NOVAL=1 NO_SHOW=1 python tarea_3/tarea3_rapido.py
```

**Regresión.** `correr.py` ya fija `NO_SHOW=1`, así que la guarda no cambia nada en las comparaciones habituales. Casos con variables (corren el script original, sin copia; en `casos_derivados.py` con `'variables'` y sin `'sustituciones'`):

| Caso | Variables | Tiempo | Referencia |
| --- | --- | --- | --- |
| `tarea_1/tarea_1_config.py` | `FREQ_RANGO=200,800,7 MALLA_FACTOR=2` | 2 s | `referencias/tarea_1/tarea_1_config/` |
| `tarea_2/tarea_2_config.py` | `FREQ_RANGO=200,800,7` | 63 s | `referencias/tarea_2/tarea_2_config/` |
| `tarea_3/Tarea_3_config.py` | `FREQ_RANGO=500,1500,5` | 154 s | `referencias/tarea_3/Tarea_3_config/` |
| `tarea_3/tarea3_rapido_config.py` | `NFREQ=10 NOVAL=1 NOSUF=1` | 17 s | `referencias/tarea_3/tarea3_rapido_config/` |

Se comparan como cualquier script: `python3 regresion/comparar.py tarea_3/tarea3_rapido_config.py --correr`. Piso de ruido 0 (dos corridas idénticas), tolerancia 1e-10. Congeladas con la aprobación del usuario; las referencias existentes no se tocaron.

**Alcance.** Quedan sin esta configuración (y sin la guarda `NO_SHOW`) `tarea3_diagnostico.py`, `tarea3_materiales.py` (y su copia en `tarea_4`) y `tarea3_vidrio.py`: se dejaron fuera por decisión del usuario (P6).

## 10. Regenerar los datos de tarea_3 tras la corrección de `lame()`

Contexto: el 2026-11-11 se corrigió `lame()` (`regresion/diagnostico_p9/INFORME.md`, secciones 5 y 8). Este apartado regenera, con el código y el entorno actuales, los datos de `tarea_3` que usa la tesis, y compara con los antiguos. No edita scripts ni referencias, y no sobrescribe resultados antiguos.

**Entorno.** Si no existe (el contenedor se reinició), recrearlo y verificarlo (en la sesión de 2026-11-12 tardó 15 s):

```bash
micromamba create -y -p /tmp/claude-0/mm/envs/fx_desde_yml -f regresion/entorno_explicito.txt
```

```bash
/tmp/claude-0/mm/envs/fx_desde_yml/bin/python regresion/verificar_entorno.py
```

(micromamba: `https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.3.0-0.tar.bz2`; `micro.mamba.pm` puede estar bloqueado.)

**Regenerar** (un comando, reanudable; ~9 min con 4 núcleos). Casos: `tarea3_rapido` y `tarea3_materiales` con EPDM, silicona, poliuretano_elastomero, corcho y resina_epoxi:

```bash
nohup setsid python3 regresion/regenerar_tarea3.py --salida resultados_regenerados/<fecha> > resultados_regenerados/<fecha>/lanzador.log 2>&1 &
```

Se crea `<salida>/<caso>/` con los archivos del script, `corrida.log` y `manifiesto.json` (commit, hash del entorno, variables, comando, tiempo, memoria, md5 de cada archivo). Un caso con manifiesto de código 0 y md5 correctos se salta; uno interrumpido se repite (se vacía solo su carpeta). Opciones: `--solo <caso> …`, `--listar`, y `--codigo <carpeta> --commit-codigo <hash>` para correr el código de otro commit (extraído con `git archive <commit> tarea_3 | tar -x -C <carpeta>`). `resultados_regenerados/.gitignore` versiona CSV, manifiestos, registros y los PNG de los datos nuevos (no los del código antiguo); mallas y campos quedan fuera.

**Prueba de que el lanzador reproduce las referencias:** `python3 regresion/comparar.py tarea_3/tarea3_rapido.py --nueva <salida>/tarea3_rapido` y lo mismo con `tarea_3/tarea3_materiales_EPDM.py` (2026-11-12: ambas PASAN con diferencia 0).

**Informe de impacto:** `python3 regresion/informe_impacto.py [carpeta_nueva] [carpeta_antigua]` escribe `resultados_regenerados/INFORME_IMPACTO.md` (máx |dR|, máx dA, pico de A, bandas de sensibilidad, "rehacer la figura" con criterio aprobado, y los casos no afectados). Dato antiguo de `tarea3_rapido`: referencia previa en git (`7108232^`); de `tarea3_materiales_*`: recalculado con el commit `ed51c02^` (`<fecha>_codigo_previo_lame/`). En las sensibilidades el cambio mezcla `lame()` y P13.

Resultados de la sesión de 2026-11-12: `resultados_regenerados/2026-11-12/` (nuevos) y `…_codigo_previo_lame/` (antiguos). Hoja de ruta y registro: `regresion/HOJA_DE_RUTA_REGENERAR.md`.

## 11. Validación independiente del camino elástico de tarea_3

Contexto: el error de `lame()` (λ y μ intercambiados, sección 10) pasó inadvertido porque todas las pruebas del camino elástico comparaban el código consigo mismo. `regresion/validacion_elastica/` lo valida contra referencias que no salen del código: una losa 1D contra su solución analítica (A), el balance de potencia del sistema discreto en la losa y en las 3 columnas (B) y una prueba de la ley constitutiva y de su conexión con la forma variacional en 5 scripts (C). Las tres pasan con λ y μ correctos y fallan con ellos intercambiados. Qué se validó, con qué tolerancia y qué **no** cubre: [`validacion_elastica/INFORME.md`](validacion_elastica/INFORME.md).

Prueba permanente (no edita ningún script; las corridas FEM van a una carpeta temporal nueva; ~45 s con 4 núcleos, ~70 s en un contenedor recién creado porque FEniCSx vuelve a compilar las formas):

```bash
bash regresion/validacion_elastica/verificar.sh
```

Código de salida 0 solo si pasan las tres partes, incluido que el control negativo (λ↔μ) **falle**. La validación completa (33 corridas, ~33 min) se reproduce con `correr_etapa3.py` y `analizar_etapa3.py` (INFORME.md, sección 6).
