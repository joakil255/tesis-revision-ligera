# PROPUESTA de documentación: opción `PERMEO_ANISO=x` en `Tarea_5.py` (PROMPT Z, Etapa 4)

**Estado: solo propuestas, sin aplicar.** Este archivo es lo único que se agregó en la Etapa 4. Ninguno de los documentos de abajo se editó; el usuario decide en la CONSULTA 4 qué se aplica (todo, algunos o nada). Evidencia de cada cifra: `tarea_5/HOJA_DE_RUTA_ANISO_NATIVA.md` (Etapas 1 a 3) y `regresion/logs/refactor_t5/anisonativa_e2/comparaciones.txt`.

## 1. Texto nuevo (4.1)

### 1.1 Cómo correr la forma x desde `Tarea_5.py`

`Tarea_5.py` sigue siendo isótropo por defecto. La forma x (flujo solo en x en la columna, densidad diag(ρ_g, ∞, ∞); orientación D3 **[SUPUESTO]**) se pide con una variable de entorno, en la misma corrida y con las mismas variables de siempre:

```bash
cd tarea_5 && PERMEO_ANISO=x python Tarea_5.py
```

Por ejemplo, la corrida de P15 con la película `mm_pe` a escala 0.05 (100 frecuencias, con F1, F3 y F4):

```bash
cd tarea_5 && PERMEO_ANISO=x PELICULA=mm_pe PERMEO_ESCALA=0.05 python Tarea_5.py
```

- **Valores:** `iso` (por defecto; vacío o ausente equivale a `iso`) y `x`. Cualquier otro valor da `ValueError: PERMEO_ANISO = '…' no es válido: use 'iso' … o 'x' …` antes de crear la malla.
- **Qué cambia con `x`:** solo la matriz de la columna, `KpP = ∫ dp/dx dq/dx` en lugar de `∫ grad p · grad q`. El fluido equivalente, la malla, los micrófonos y el barrido son los mismos.
- **Qué aparece solo con `x`:** una línea `[ANISO] … FLUJO SOLO EN x … [SUPUESTO]` en el log; el sufijo `_anisox` en los nombres de archivo (por ejemplo `resultados_tarea5_permeo_jfm_conectada_anisox.csv`; `NOSUF` lo quita, como a los demás); la fila `PERMEO_ANISO = x` en `parametros_tarea5*.csv`.
- **Con `iso` o sin la variable:** salida idéntica a la de antes (líneas impresas, nombres de archivo, filas de parámetros y cifras principales). Comprobado por la regresión C1 a C11, C1v y C2v: 16 de 16 casos PASAN con tolerancia 1e-10 (96.2 min).
- **Controles bajo x:** F1 ≤ 9.1e-12 y F4 PASS (como en P15). F3 se calcula con la matriz x en los tres casos. **F2** (FEM de la capa 1D contra la TMM) cambia poco: `max|A_FEM − A_TMM|` pasa de 6.950e-05 (iso) a 7.122e-05 (x) y sigue por debajo del umbral 1e-3 de la suite; F2 compara el ensamblaje, no la física.
- **Regresión de la forma x:** C12 (`mm_pe`, escala 0.05), C13 (conectada JFM a escala 1, 262.75–264.25 Hz, 31 f) y C14 (capa1d en x, F2).

### 1.2 `tubo_anisotropo.py` como mecanismo histórico

`tarea_5/resultados_fase3/p7/tubo_anisotropo.py` (sin editar) sigue siendo el mecanismo con que se hicieron P7, P14 y P15: importa `Tarea_5`, y tras `SistemaTubo.__init__` reemplaza la matriz de la columna por `∫ dp/dx dq/dx`. Es **equivalente** a `PERMEO_ANISO=x`:

- Sobre el `Tarea_5.py` nuevo, con `PERMEO_ANISO` sin definir, reproduce los CSV de P15: max|Δ| de R_Re, R_Im y A = 0 (corrida `mm_pe` escala 0.05).
- `PERMEO_ANISO=x` frente a los CSV de P15: max|Δ| = 0 (`mm_pe`, 100 f) y 1.0e-11 (conectada JFM, 31 f); en ambos, ≤ 1e-10.
- **Sin doble aplicación:** la subclase *reemplaza* la matriz, no la compone. Con `PERMEO_ANISO=x` y `--forma x` el resultado es idéntico al nativo (max|Δ| = 0), y su propia línea lo muestra: la norma de la matriz "vieja" (`||Kp_iso||_F = 2.731722e-01`) ya es la de la x.
- **Combinación a evitar:** `PERMEO_ANISO=x` con `tubo_anisotropo.py --forma iso`. El resultado es de forma x (idéntico al nativo), pero la subclase imprime `forma de la columna: ISÓTROPA`. Manda la línea `[ANISO]`.
- Las corridas de P14 y P15 llevan nombres de archivo **sin** sufijo (las hizo la subclase con `PERMEO_ANISO` sin definir); las nativas llevan `_anisox`.

### 1.3 Lo que NO se verifica

1. La orientación de los canales a lo largo de la onda (decisión D3) sigue siendo **[SUPUESTO]**; la equivalencia con P7 prueba la implementación, no la física.
2. Se rehicieron nativamente 2 de las 11 corridas x de P15 (más C14, nueva). No se corrió la forma x con otras morfologías (cerrada, dead_end, mixta), la celda WM, el motor asintótico, MPI ni `NOSUF` de punta a punta.
3. Un valor vacío de `PERMEO_ANISO` en una corrida completa (solo se probó `leer_config`).

## 2. Propuestas por documento (4.2)

### 2.1 `README.md` (3 pasajes)

**(a) l. 41, regresión de `tarea_5/Tarea_5.py`.** Cambiar «de 13 casos» por «de 16 casos» y «(≈ 5 min C1–C10; ≈ 90 min con `completo`)» por «(≈ 7 min C1–C10 y C12–C14; ≈ 96 min con `completo`)». Agregar tras «las líneas impresas y los nombres de archivo»: «C12 a C14 cubren la forma x (`PERMEO_ANISO=x`)».

**(b) l. 68–73, forma de referencia.** Reemplazar el segundo viñeta (desde «**`tarea_5/Tarea_5.py` sigue siendo isótropo por defecto**» hasta «… por el redondeo de la tabla de celda).») por:

> - **`tarea_5/Tarea_5.py` sigue siendo isótropo por defecto** (`KpP = ∫ grad p · grad q`) y ahora la forma x se pide con una variable de entorno: `cd tarea_5 && PERMEO_ANISO=x python Tarea_5.py` (valores `iso` y `x`). Con `x`, la matriz de la columna pasa a `∫ ∂x p ∂x q`; el log lleva una línea `[ANISO]`, los archivos el sufijo `_anisox` y `parametros_*.csv` la fila `PERMEO_ANISO`. Sin la variable o con `iso`, la salida es la de siempre (regresión C1–C11, C1v y C2v). Regresión de la forma x: C12 a C14.
> - **Mecanismo histórico:** `tarea_5/resultados_fase3/p7/tubo_anisotropo.py` reemplaza solo la matriz de la columna por (ρ0/ρ_g) ∂x p ∂x q; lo lanzan `anisotropo/aniso.py` (P14) y `anisotropo2/aniso2.py` (P15) y con él se hicieron P7, P14 y P15. Equivale a `PERMEO_ANISO=x` con max|Δ| ≤ 1e-10 (0 en `mm_pe` escala 0.05 y 1.0e-11 en la conectada JFM de 31 f); no hay doble aplicación. Evitar `--forma iso` con `PERMEO_ANISO=x` (el log de P7 dice «ISÓTROPA»). Con la forma isótropa, ese camino reproduce las corridas originales con max|Δ| ≤ 1e-10 (P14: ≤ 1e-11 en 6 de 6 casos; P15: 11 de 11, aunque la cerrada y la mixta JFM solo sin caché; con caché dan 6.8e-10 y 1.6e-10 por el redondeo de la tabla de celda).

(La parte final entre paréntesis es el texto actual, que se conserva.)

**(c) l. 95, reproducción.** «(Tarea_5.py, C1–C10, ≈ 5 min; con `completo`, ≈ 90 min)» → «(Tarea_5.py, C1–C10 y C12–C14, ≈ 7 min; con `completo`, ≈ 96 min)».

### 2.2 `tarea_5/resultados_fase3/TABLA_FORMA_X.md`

El archivo está **generado** por `tabla_forma_x.py` y su cabecera dice «no editar a mano»: la propuesta es editar el generador (script no incluido en la lista aprobada de este prompt) y regenerar (≈ 5 s). Dos cambios de texto:

- l. 350 del generador, «Herramienta: …»: agregar «Desde el PROMPT Z la misma forma está disponible dentro de `tarea_5/Tarea_5.py` con `PERMEO_ANISO=x` (equivalente a `tubo_anisotropo.py --forma x` con max|Δ| ≤ 1e-10; regresión C12 a C14)».
- Sección «Cómo se reproduce cada tabla de origen», un comando más:

```bash
cd tarea_5 && PERMEO_ANISO=x PELICULA=mm_pe PERMEO_ESCALA=0.05 python Tarea_5.py   # fila de P15 mm_pe e005, sin tubo_anisotropo.py (max|Δ| = 0 frente a anisotropo2/corridas/mm_pe_jfm_e005_x)
```

Ninguna cifra de la tabla cambia (`TABLA_FORMA_X.csv` no se toca).

### 2.3 `tarea_5/resultados_fase3/INDICE_TESIS.md`

**Propuesta por defecto: no agregar filas.** El índice verifica cifras escritas en los documentos de resultados (`RESULTADOS*.md`) contra su CSV o log de origen. Las cifras de la equivalencia (0, 1e-11, 8.92e-12) están hoy solo en la hoja de ruta de este prompt y en el README si se aplica 2.1, y el README no es un documento que el índice recorra. **Procede agregar filas solo si el texto de 1.2 se inserta en `RESULTADOS_ANISO2.md`.** En ese caso, tres filas (formato de la tabla actual; origen: `regresion/logs/refactor_t5/anisonativa_e2/comparaciones.txt`, que está en git):

| id | afirmación | cifra | origen | estado propuesto |
| --- | --- | --- | --- | --- |
| ANI3-1 | PERMEO_ANISO=x frente a P15, `mm_pe` escala 0.05 (100 f): max\|Δ\| de R_Re, R_Im y A | 0 | `RESULTADOS_ANISO2.md` (sección nueva) | SUPUESTO (orientación D3) |
| ANI3-2 | PERMEO_ANISO=x frente a P15, conectada JFM 262.75–264.25 Hz (31 f): max\|Δ\| | 1.0e-11 | ídem | SUPUESTO (orientación D3) |
| ANI3-3 | F2 bajo x, capa1d: max\|A_FEM − A_TMM\| (iso 6.950e-05) | 7.122e-05 | ídem (log de C14) | SUPUESTO (orientación D3) |

Las filas se agregan en `indice_verificar.py` (lista `FILAS`, script fuera de la lista aprobada) y la tabla se regenera con `--tabla`. Hay que correr el verificador (unos segundos) y registrar el resultado; no se corrió.

### 2.4 `tarea_5/HOJA_DE_RUTA_REFACTOR.md`

Tres adiciones breves, sin cambiar nada existente:

- **(a) Etapas cerradas:** una línea «Posterior (PROMPT Z): opción `PERMEO_ANISO=iso|x` en `Tarea_5.py`; `HOJA_DE_RUTA_ANISO_NATIVA.md`. La regresión pasa de 13 a 16 casos (C12 a C14, forma x)».
- **(c) Comandos:** `bash regresion/verificar_paso_t5.sh <etiqueta>` corre ahora C1–C10 y C12–C14 (≈ 7 min); con `completo`, ≈ 96 min.
- **(d) Trampas conocidas, ítem 6:** «`regresion/congelar_cache_tarea5.py` recorre `CON_CACHE_FIJA` y, para cada caso, borra y recrea `cache_tablas/` desde una pasada de origen. Con C12 a C14 en la lista, ejecutarlo sin la pasada de origen de cada caso destruiría las cachés. Las de C12 a C14 se copiaron a mano (ver sus `LEEME.txt`).»

## 3. Pendiente del lado del usuario

- Decidir en la CONSULTA 4 qué propuestas de la sección 2 se aplican.
- Si se aplica 2.2 o 2.3: autorizar editar `tabla_forma_x.py` o `indice_verificar.py` (no están en la lista aprobada).
- Revisar la PR; no se mergea desde esta sesión.
