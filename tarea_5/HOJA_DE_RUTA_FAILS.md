# Hoja de ruta: los 4 FAIL de la Fase 2 (B3, D7, E, F5)

Rama: `fails-fase2` (desde `origin/main` @ `34d4322`). Un commit por etapa, push al cerrar cada etapa, **sin merge a main**.
Logs de toda ejecución: `tarea_5/resultados_fase2/auditoria/`. Ningún valor numérico se cita sin una ejecución de esta sesión.

Reglas que gobiernan todas las etapas (resumen del encargo):
- No se relaja ninguna tolerancia ni criterio sin justificación física/numérica escrita y registrada en "Cambios de criterio".
- No se ajustan parámetros físicos (E, ν, ρp, t, geometría).
- Pruebas previas → cambio → pruebas posteriores → criterio de avance. Dos fallos seguidos en una etapa: detenerse y reportar.
- Resultado inesperado: detenerse en esa etapa, describir y esperar instrucciones.
- No se mueven/renombran archivos; no se tocan `tarea_1`…`tarea_4`, ni las copias de `biot_coeficientes.py` / `tarea3_materiales.py`.

---

## Observaciones hechas al preparar esta hoja (antes de tocar código)

Estas observaciones salen de leer el código de `main`, no de ejecutarlo. Varias afectan el plan y **requieren decisión del usuario**.

1. **El contenedor no tiene el entorno.** No están instalados `dolfinx`, `petsc4py`, `scipy`, `gmsh` ni MPI (solo `numpy 2.5.3`, `pandas 3.0.5`, Python 3.13, 4 CPU). Conda-forge sí es alcanzable por red. La Etapa 0 tiene que **instalar** FEniCSx/DOLFINx con PETSc **complejo** (micromamba + conda-forge). Las versiones que resulten casi seguro **no serán las de la corrida original**, de modo que "mismos valores a ≥4 cifras" puede no cumplirse por razones de versión (gmsh en particular puede generar otra malla). Si eso ocurre, la regla es detenerse.
2. **F5: el código de `main` no coincide con la tabla publicada.** `permeo_validar.py:73` ya exige `>=2` avisos con la etiqueta "(…; capa1d)" y pasaría con 2 avisos; la fila de `permeo_validacion.md/.csv` dice `>=3` y FAIL. Ambos archivos vienen del mismo commit (`ea60218`), así que la tabla publicada **no la generó el código actual**. Consecuencias: (a) la Etapa 0 probablemente dará F5 = PASS y **no reproducirá los 4 FAIL**; (b) el paso de `>=3` a `>=2` es un cambio de criterio que nunca se registró. Propuesta: en la Etapa 0 se compara contra la tabla publicada, se informa esta diferencia como sorpresa conocida (no bloqueante si es la única) y el cambio `>=3`→`>=2` entra en la tabla "Cambios de criterio" como cambio heredado no justificado; la Etapa 4 reemplaza ambos por la prueba de 4 casos.
3. **La puerta E (celda) usa una tabla de 31 puntos** (`permeo_efectivo.py:297`, `linspace(100,1000,31)`, paso 30 Hz), no la de 100 filas. Los "14 puntos en 200–320 Hz" corresponden a la tabla de 100 filas que usan `Tarea_5.py` y el zoom (paso ≈ 9.09 Hz → ~13–14 puntos en 200–320). Son dos situaciones distintas (la puerta E tiene la rejilla más gruesa) y la corrección de la Etapa 2 tiene que cubrir las dos.
4. **Zoom: la ruta del código indica interpolación, pero los metadatos no lo registran.** `tabla_celda` (`permeo_efectivo.py:~139–156`) interpola con PCHIP si existe una tabla en caché con la misma clave que cubre el rango y tiene otra rejilla. Las tablas de `resultados_fase2/` (100 filas, 100–1000 Hz, N=8) cubren 200–320 Hz, y el CSV de parámetros del zoom (NMODOS=8, conectada, celda, adiabático) da la misma clave. Pero `parametros_…csv` no guarda `PERMEO_CACHE` ni si se interpoló, y no hay log de la corrida en el repo. Conclusión provisional: **probablemente interpolado; no se puede asegurar a partir de los archivos**. La Etapa 1 lo resuelve recalculando.
5. **El zoom usa 8 modos (NMODOS=8)**, no 12. En la Etapa 1 la convergencia modal se hace con 8, 12, 24 y 36.
6. **Riesgo de "test trivial" en la Etapa 2:** si la densificación de la tabla llega a incluir exactamente las frecuencias de prueba de la puerta E (115, 145, …, 985 Hz), el error de interpolación sería 0 por construcción. Hay que comprobar que los puntos de prueba **no** son nodos de la tabla (o medir en puntos medios de la tabla final).
7. **Nombre de rama:** el entorno de la sesión tiene asignada `claude/stoic-ptolemy-dvyow7`; el encargo pide `fails-fase2`. Se usa `fails-fase2` como pidió el usuario. Si el push a ese nombre se rechaza por permisos, se informa y se pregunta.

---

## Etapa 0 — Línea base reproducible

- **Objetivo:** dejar un entorno con FEniCSx complejo y comprobar que la suite actual reproduce la tabla publicada (110 filas).
- **Archivos que se tocan:** ninguno de código. Se crean `auditoria/entorno.txt`, `auditoria/linea_base_validacion.csv`, `auditoria/linea_base_diff.md`, `auditoria/etapa0_suite.log`.
- **Pruebas previas:** `git rev-parse main`; instalación con micromamba (`fenics-dolfinx`, `petsc=*=complex*`, `petsc4py`, `mpich`, `gmsh`, `python-gmsh`, `scipy`, `pandas`, `matplotlib`); registro de versiones (python, dolfinx, petsc, petsc4py, gmsh, numpy, scipy), `nproc`, y comprobación de que `PETSc.ScalarType` es complejo.
- **Pruebas posteriores:** `PERMEO_TMP=auditoria/tmp_linea_base python permeo_validar.py --test` (suite completa, caché vacío), luego comparación fila por fila contra `permeo_validacion.csv` de `main` (mismas puertas, mismo PASS/FAIL, valores numéricos a ≥4 cifras significativas).
- **Criterio de avance:** 110 filas; los mismos FAIL (B3, D7, E celda, F5 — ver Observación 2 para F5); todos los valores numéricos iguales a ≥4 cifras. Para F5 se acepta solo la diferencia ya explicada por el código (`>=2`), y se reporta.
- **Si falla:** detenerse y reportar las filas que difieren (con ambos valores). No se "arregla" nada para reproducir. Si la diferencia viene de la versión de gmsh/dolfinx, se reporta tal cual y se pide al usuario la versión original o la decisión de aceptar la nueva línea base.
- **Riesgos/dependencias:** instalación (tamaño ~1–2 GB, conda-forge); versiones distintas a las originales; ~4 CPU disponibles. Todas las etapas dependen de esta.
- **Tiempo estimado:** instalación 10–20 min; suite 1–1.5 h (dato del docstring de `permeo_validar.py`, a confirmar). En esta etapa también se mide el **tiempo por frecuencia** de la celda JFM (con y sin película) para afinar las estimaciones siguientes.
- [x] **Resultado (CUMPLIDO, con el criterio aprobado por el usuario: se aceptan residuos de versión si todo lo físico coincide):**
  - Entorno: `auditoria/entorno.txt` (python 3.15.2, dolfinx 0.11.0, PETSc 3.25.6 complejo, petsc4py 3.25.6, gmsh 4.15.2, numpy 2.5.4, scipy 1.18.1, 4 CPU). Instalación ~10 min.
  - Suite completa: 5144 s (85.7 min) de pared; log `auditoria/etapa0/etapa0_suite.log`. La puerta F falló en esa corrida por **mi** invocación (`PERMEO_TMP=tmp` relativo; `puerta_F` usa a la vez `cwd=directorio` y `PERMEO_CACHE=directorio` → `tmp/tmp/…`, gmsh no puede escribir). Se re-ejecutó solo F con ruta absoluta (`auditoria/etapa0/rehacer_F.py`, log `rehacer_F.log`, 127 s) y sus filas reemplazan a las de la suite en `auditoria/linea_base_validacion.csv`. Registrado en "Pendientes detectados".
  - Comparación fila por fila (`auditoria/linea_base_diff.md`): **110 filas; 104 idénticas** (valor, resultado y texto); **5 difieren solo en residuos cerca de cero**, todas PASS→PASS: A numérico vs analítico 1.69e-07 %→3.51e-07 %; A ortonormalidad numérica 6.7e-16→3.3e-16; A rigidez modal 2.9e-08→3.8e-08; A anillo R_i=1e-3 R −1.90e-06→−1.79e-06; D2 identidad de energía 4.9e-14→2.2e-14. **1 diferencia ya explicada (Observación 2):** F5 = 2 avisos, `>=2` → PASS (publicado `>=3` → FAIL).
  - FAIL reproducidos con el mismo valor: B3 1.48e-05; D7 2.693e-07 m²; E celda PCHIP 1.17e+00 (máx. a 265 Hz). Todas las magnitudes físicas (f1, f_a, f_g, k, tortuosidades, f_Biot, A, F1–F4) idénticas al texto publicado.
  - Tiempo por frecuencia de la celda: no se aisló en la suite (los logs no lo imprimen por frecuencia); se mide al inicio de la Etapa 1.

## Etapa 1 — ¿El pico de 0.886 a 262 Hz es real? (prioridad máxima)

- **Objetivo:** decidir con números si A_elástica = 0.886 @ 262 Hz del zoom es física o un artefacto de la interpolación PCHIP.
- **Archivos que se tocan:** ninguno del motor. Script de auditoría nuevo `auditoria/etapa1_pico.py` (solo llama a funciones existentes) y resultados en `auditoria/etapa1/` (tabla exacta, CSV de la corrida, log).
- **Pruebas previas:**
  1. Leer `crear_fluido`/`tabla_celda` y documentar la ruta que tomó el zoom (Observación 4). Con la caché de `resultados_fase2/`: reconstruir, solo con la tabla de 100 filas y `FluidoPermeo.rho_C`, ρ(f) y C(f) en las 61 frecuencias, y comparar contra las columnas `rho_eq_*`/`C_eq_*` del CSV del zoom. Si coinciden a precisión de máquina → el zoom **interpoló** (queda demostrado, no supuesto). Si no → se dice que no se puede determinar.
  2. Guardar la salida.
- **Ejecución:** `Tarea_5.py` con `PERMEO_CACHE=auditoria/etapa1/cache_vacio` (directorio nuevo), las mismas 61 frecuencias (200–320 Hz, paso 2 Hz), mismos parámetros (geometría columnas, JFM, PEI, conectada, motor celda, adiabático, NMODOS=8, COMPARAR_CIERRES=1). Con caché vacío la tabla se calcula **exacta** en la rejilla de la corrida.
- **Pruebas posteriores (las 3 obligatorias):**
  1. **Identidad de energía** de la celda (como D2) en cada frecuencia exacta entre 240 y 285 Hz: error relativo máx. < 1e-8 (mismo umbral que D2).
  2. **Convergencia** de ρ(ω) y K(ω) en 255–270 Hz (paso 1 Hz): modos N = 8, 12, 24, 36; y una refinación de malla (factor_malla 1.0 → 0.7, como D5). Se reporta la variación relativa máx. de |ρ|, |K|, y la posición/valor del pico de A.
  3. **Ruta independiente:** con los mismos ρ, K exactos, absorción por TMM analítico contra la FEM del tubo. `comparar_tmm.py` está en `tarea_4/` (no se toca); la rutina TMM de la Fase 2 es la de F2 en `Tarea_5.py:~393` (`impedancia_capa_rigida` de `biot_coeficientes.py` de tarea_5). El TMM solo describe una capa homogénea, no la geometría de columnas: la comparación se hace en **capa1d** (FEM capa1d vs TMM con el mismo fluido exacto, banda 240–285 Hz), y se declara explícitamente que verifica la cadena fluido→absorción, no la geometría de columnas.
- **Comparación:** máx |A_elástica(exacto) − A_elástica(zoom)|; frecuencia y valor del pico en ambos.
- **Criterio de avance:** se emite **una** conclusión respaldada por números:
  (a) pico real: |ΔA| exacto-vs-zoom < 1e-2 en todas las frecuencias y pico estable bajo modos/malla < 1 %; o
  (b) artefacto: se reporta el valor correcto (pico y frecuencia del cálculo exacto convergido).
  Las tres verificaciones deben ser coherentes entre sí.
- **Si falla / discrepan las verificaciones:** detenerse y reportar (regla 6). No se cambia la hipótesis a mitad de camino.
- **Riesgos/dependencias:** depende de la Etapa 0. Si el TMM no existe para la geometría de columnas, la verificación 3 se hace en capa1d (se declarará explícitamente). Las figuras del zoom no se reemplazan aquí, se reemplazan en la Etapa 6 si cambia el resultado.
- **Tiempo estimado:** 61 frecuencias × 3 cierres (elástica/rígida/abierta) de celda + 3 corridas FEM de tubo, más la convergencia (16 f × 4 N + 16 f × malla fina). Orden de 1–3 h; se recalcula tras medir en la Etapa 0.
- [x] **Resultado: CUMPLIDO — conclusión (a): el pico es REAL.** Archivos en `auditoria/etapa1/`.
  - Previa (`previa_ruta_zoom.log`): de las 61 f del zoom solo 200 y 300 Hz son nodos de la tabla de 100 filas (14 nodos en 200–320 Hz). ρ del zoom **no** coincide con la interpolación PCHIP de esa tabla (máx. 1.54 de error relativo); C sí (2e-12), pero C adiabático es constante y no discrimina. → La Observación 4 ("probablemente interpolado") era **incorrecta**.
  - Zoom exacto con caché vacío (`zoom_exacto/`, 15.3 min): ρ exacto = ρ del zoom existente a **3.7e-11** (precisión de escritura del CSV) → **el zoom original calculó exacto**. Máx. |A_exacto − A_zoom| = **2.0e-13** (elástica), 0 (rígida y sin películas). Pico A_elástica = **0.8860 a 262 Hz** en ambas; en 200–320 Hz máx. A_rígida = 0.0063, A_sin = 0.0027. [F3] |A_elástica − A_rígida| = 0.882 a 262 Hz. Tiempo de celda: 5.6 s/f con N=8, 8.6 s/f con N=36.
  - V1 identidad de energía (N=8, 23 f en 240–284 Hz): máx. **7.9e-14** (< 1e-8).
  - V2 convergencia ρ, K en 255–270 Hz (paso 1 Hz): vs N=36: N=8 **6.2e-6**, N=12 9.1e-7, N=24 2.8e-8; malla celda 1.0 → 0.7 (N=8): **1.36e-4**. En el tubo (250–274 Hz, paso 2 Hz): pico con N=36 = 0.8861 a 262 Hz (**0.002 %**), con malla de celda 0.7 = 0.8861 a 262 Hz (**0.009 %**); máx. |ΔA| 1.6e-5 y 3.1e-4.
  - V3 FEM capa1d vs TMM con el fluido exacto (240–284 Hz): máx. |A_FEM − A_TMM| = **6.5e-6** (verifica fluido→absorción en capa 1D, no la geometría de columnas).
  - La corrida gruesa (100 f, paso 9.09 Hz) da 0.4765 en 263.64 Hz porque cae en el flanco de un pico de ~4 Hz de ancho (vecinos 254.5 Hz: 0.037; 272.7 Hz: 0.096); su ρ en los nodos también es exacto (2.6e-11). No es artefacto: es **submuestreo** de la rejilla de frecuencias del tubo.
  - Sorpresa (no bloqueante, coherente con la conclusión): la hipótesis "artefacto de interpolación" del encargo quedó refutada; el riesgo del FAIL E existe en el código (Etapa 2), pero no afectó al zoom. Limitación: con paso de 2 Hz el máximo verdadero puede estar entre 260 y 264 Hz; no se refinó la rejilla del tubo (no lo pide el criterio).
  - Las figuras del zoom no cambian (el resultado se confirma).

## Etapa 2 — Corregir la interpolación (FAIL E)

- **Objetivo:** que el fluido de celda sea exacto (o interpolado con error controlado) también entre f_a y f_g, sin tocar el umbral de la puerta E (2e-2).
- **Archivos que se tocan:** `permeo_efectivo.py` (`tabla_celda`, posiblemente `FluidoPermeo`), y si hace falta la llamada en `Tarea_5.py`. No se toca `puerta_E_celda` salvo para añadir filas informativas (costo, número de nodos); su criterio queda igual.
- **Diseño a evaluar (se elige con una prueba, no por gusto):**
  - (i) **Cálculo exacto en la rejilla de la corrida** cuando la caché no tiene esa rejilla y el número de frecuencias es moderado (se recalcula en vez de interpolar; los valores ya calculados se reutilizan nodo a nodo).
  - (ii) **Densificación adaptativa** de la tabla: bisección de los intervalos donde el error de PCHIP en el punto medio, medido contra un cálculo exacto en ese punto medio, supera un umbral (p. ej. 1e-3, un orden por debajo del de la puerta), hasta cumplirlo; los puntos medios evaluados quedan en la tabla.
  - Se mide: error final, número de evaluaciones de celda, tiempo. Se elige (ii) si reduce el costo frente a (i) con el mismo error, o (i)+(ii) combinados (exacto en la rejilla pedida cuando es la vía más barata, adaptativo en otro caso). Se documenta en el docstring.
- **Pruebas previas:** error de interpolación vs exacto en ≥ 30 frecuencias entre 200 y 320 Hz con la tabla actual (31 puntos, como la puerta E) **y** con la tabla de 100 filas de `resultados_fase2/`. Debe reproducir el ~117 % (máx. a ~265 Hz).
- **Pruebas posteriores:** el mismo test con el método nuevo (comprobando que los puntos de prueba no son nodos de la tabla, Observación 6); la puerta E completa; y fuera de 200–350 Hz, ρ y C con el método nuevo vs la línea base: cambio relativo ≤ 1e-6.
- **Criterio de avance:** error < 2e-2 (umbral original) en todas las frecuencias probadas, y ninguna regresión > 1e-6 relativo fuera de la banda.
- **Si falla:** un segundo intento ajustando el umbral **interno** de densificación (no el de la puerta); si falla de nuevo, detenerse y reportar.
- **Riesgos/dependencias:** depende de la Etapa 1 (si el pico es real, la variación rápida confirma la necesidad de densificar). Cachés existentes con la misma clave: las tablas viejas siguen siendo válidas (son valores exactos en sus nodos); el método nuevo las amplía. Cuidado con la semántica de `cubre` y con dos tablas de distinto N.
- **Tiempo estimado:** desarrollo + pruebas 1–2 h; el costo extra en cómputo se mide y se reporta.
- [x] **Resultado: CUMPLIDO con el intento 2**, con la lectura "por el máximo" de la no regresión (opción 1, aprobada por el usuario; registrada en "Cambios de criterio"). Puerta E (celda) PASS con umbral 2e-2 intacto (1.19e-4); P1/P2 2.8e-4 en 200–320 Hz; nodos 3.2e-13; F idéntica; error máx. fuera de banda 7.23e-4 → 1.19e-4, con 5 de 25 puntos individualmente peores (≤ 1.19e-4). Commit de cierre: ver historial.
  - Historial de intentos: **INTENTO 1: NO CUMPLIDO; etapa detenida por sorpresa (regla 6).** Archivos en `auditoria/etapa2/`.
  - Previa (`previa_interp.log`): reproduce el FAIL: puerta E 1.168 a 265 Hz (fuera de 200–350: 7.2e-4). En la rejilla de 2 Hz del zoom (57/59 f que no son nodo): error máx. **5.71** (tabla 31) y **10.7** (tabla 100), ambos a 278 Hz; 52 y 24 f con error ≥ 2e-2.
  - Hallazgo de diseño: los puntos medios de la rejilla de 31 son **exactamente** los `fi` de la puerta E → una bisección en el punto medio la haría pasar por construcción (Observación 6). Por eso el punto de prueba está en a + 0.382 (b − a).
  - Cambio (intento 1, `permeo_efectivo.py`): (i) `tabla_celda` calcula exactas las f que faltan en la caché y las agrega (nunca interpola la rejilla pedida); (ii) `FluidoPermeo` densifica **bajo demanda** (solo al evaluar fuera de los nodos) con tol interna 1e-3; las marcas de intervalo verificado se guardan en la columna `ok_der`.
  - Prueba unitaria sin FEM (`prueba_unitaria_densificar.log`): lógica correcta; el punto de prueba único subestima el error ~5× (tol 1e-3 → 4.9e-3 en una rejilla fina).
  - `Tarea_5.py` capa1d (puerta F) con el código nuevo: 8 filas **idénticas** a la línea base, sin densificación (el tubo solo evalúa en los nodos → costo extra 0 en corridas de producción).
  - P1 (tabla 31 → densificada): error máx. **2.034e-2** a 288 Hz, 2 de 57 f ≥ 2e-2 → **NO CUMPLE**. 101 evaluaciones exactas, 31 → 97 nodos, 446 s. Subestimación real ~20× la tol.
  - P2 (tabla 100 → densificada): error máx. 2.48e-3 (0 de 59 f ≥ 2e-2). 98 evaluaciones, 100 → 158 nodos, 240 s.
  - P3 puerta E completa: **PASS** (2.04e-3; las 15 filas PASS; 524 s).
  - P4 no regresión: nodos de la rejilla de 31 recalculados: 3.2e-13 (OK). Pero el ρ **interpolado** en `fi` fuera de 200–350 Hz cambia hasta **2.76e-3** (umbral 1e-6) y el error en 175 Hz **empeora** de 7.2e-4 a 2.04e-3 → **SORPRESA**.
  - Mecanismo (`diagnostico_P4.log`): PCHIP no es estrictamente local: la derivada en un nodo depende de los dos intervalos vecinos. El nodo nuevo en 201.46 Hz cambia la derivada de log|ρ| en 190 Hz (8.154e-3 → 7.420e-3), y eso altera el intervalo 160–190 Hz, que ya estaba marcado como verificado (marca obsoleta). Defecto de mi diseño: insertar un nodo debería invalidar la verificación de los intervalos vecinos.
  - **INTENTO 2** (aprobado por el usuario, con el criterio (a) para la no regresión): revalidación de los intervalos vecinos al insertar un nodo (en `densificar` y al agregar nodos en `tabla_celda`); tol interna 1e-4; `ok_der` guarda la tol con la que se verificó cada intervalo (las marcas de 1e-3 del intento 1 dejan de valer). Log `posterior_interp_intento2.log`.
    - Prueba unitaria: error en rejilla fina 1.9e-4 (antes 4.9e-3); nodos originales intactos.
    - F capa1d (`post2_F.log`): 8 filas idénticas a la línea base.
    - P1 (31 → 175 nodos, 214 evaluaciones, 745 s): error máx. **2.79e-4** a 234 Hz; 0 de 57 f ≥ 2e-2 → cumple.
    - P2 (100 → 242 nodos, 217 evaluaciones, 556 s): error máx. **2.81e-4** a 236 Hz; 0 de 59 → cumple.
    - P3 puerta E completa (615 s): **15/15 PASS**; interpolación máx. **1.19e-4** (a 925 Hz), fuera de banda 1.19e-4, mediana 3.45e-6.
    - P4 nodos de la rejilla de 31: 3.2e-13 → cumple. Interpolado fuera de 200–350 Hz vs línea base: cambia hasta 7.19e-4 (esperado con (a)).
    - P4(a), error vs exacto fuera de 200–350 Hz: **máximo** nuevo 1.19e-4 vs línea base 7.23e-4 → mejora 6×. **Punto a punto** (`P4a_detalle.log`): 8 de 25 superan la línea base, pero 3 solo por redondeo (685, 775, 895 Hz: factor 1.00); empeoran de verdad **5**: 415 Hz 2.4e-5→6.6e-5, 445 Hz 9.1e-6→2.3e-5, 475 Hz 4.9e-6→6.1e-5, 925 Hz 6.4e-6→1.19e-4, 955 Hz 1.4e-5→4.8e-5 (todos ≤ 1.19e-4 ≈ tol interna). Mejoran 115, 145, 175, 355, 385 y 985 Hz (p. ej. 175 Hz 7.2e-4→4.5e-6). En el reporte del intento dije que comprobaría "que no empeore en ningún punto"; el texto aprobado por el usuario dice "no empeore respecto a la línea base (7.2e-4)". Con la lectura punto a punto el intento 2 NO cumple; con la lectura por el máximo sí. **No se decide aquí: etapa detenida esperando al usuario.** Motivo de los empeoramientos: con tol 1e-4 se aceptan intervalos con error ~1e-4; en zonas donde la línea base era mucho más precisa (1e-6–1e-5) un nodo insertado cerca cambia las derivadas PCHIP y deja un error del orden de la tol. Ningún método con tolerancia puede garantizar "no empeora en ningún punto" salvo con tol por debajo del menor error de la línea base (~2e-7).
  - Pendiente de decisión del usuario (intento 1): (1) segundo intento con tol interna menor y revalidación de los intervalos vecinos al insertar; (2) cómo leer "fuera de 200–350 Hz no cambian más de 1e-6": con PCHIP, cualquier nodo nuevo cerca de 200 Hz cambia el interpolado en el intervalo adyacente (≤ 1 intervalo hacia afuera), así que el criterio solo es alcanzable para valores en nodos (3e-13) y resultados del tubo (idénticos), no para valores interpolados en el intervalo vecino a la banda.

## Etapa 3 — B3 (truncamiento modal)

- **Objetivo:** que B3 pase con la tolerancia 1e-5 intacta cambiando la configuración (número de modos o corrección estática).
- **Archivos que se tocan:** `permeo_analitico.py` (puerta B3: configuración por defecto; tabla de convergencia). Si la corrección estática se activa por defecto en el motor, también donde se arma la suma modal (`permeo_analitico.py` y/o `permeo_celda.py`), lo que obliga a medir benchmarks.
- **Pruebas previas:** tabla error máx. rel. vs Bessel para N = 8, 12, 16, 24, 32, con y sin corrección de flexibilidad estática (`auditoria/etapa3_convergencia_B3.csv` + figura). Debe reproducir 1.48e-5 (N=12, sin), 8.84e-9 (N=12, con), 5.19e-7 (N=24, sin).
- **Cambio:** según la tabla, el menor N que cumpla 1e-5 sin corrección, o corrección estática activa por defecto. Prioridad: no cambiar el motor de la celda (los benchmarks D7/D8 usan N=8 con la celda FEM, que es otro modelo); la puerta B3 es una prueba de la fórmula analítica de B3.
- **Pruebas posteriores:** puerta B completa; f_a, f_g de JFM (D7), WM y MM3D (D8, M_c/M_e) antes/después: |Δf| ≤ 0.1 Hz y las puertas siguen pasando.
- **Criterio de avance:** B3 PASS con 1e-5 y benchmarks dentro de 0.1 Hz.
- **Si falla:** detenerse y reportar (por ejemplo, si la corrección estática mueve f_a/f_g > 0.1 Hz).
- **Riesgos:** si el cambio se limita a la puerta analítica, los benchmarks no cambian por construcción — igual se re-ejecutan para demostrarlo. "MM3D" se interpreta como la celda M_c/M_e de D8 (2D axisimétrica); la celda 3D (Etapa G) está fuera de alcance.
- **Tiempo estimado:** B: segundos; D7+D8: ~20–40 min.
- [x] **Resultado: CUMPLIDO.** Archivos en `auditoria/etapa3/`.
  - Previa (`convergencia_B3.csv/.png/.log`), error máx. vs Bessel (siempre en ω = 5 ω₁): N=8 1.0e-4 / 2.7e-7 (sin / con corrección estática); 12: **1.48e-5** / 8.84e-9; 16: **3.72e-6** / 7.4e-10; 24: 5.19e-7 / 2.1e-11; 32: 1.27e-7 / 1.6e-12. Reproduce los valores publicados.
  - Cambio (`permeo_analitico.py`, puerta_B): `N_B3 = 16` (antes 12), el menor N que cumple 1e-5 sin corrección (margen 2.7×). No se activa la corrección estática por defecto: fuerza G(0) = R⁴/(192 l) y volvería trivial la fila independiente "G(0) modal vs R⁴/(192 l)". Tolerancia 1e-5 sin cambios.
  - Posterior (`puerta_B_despues.log`): B3 **3.72e-6 PASS**; G(0) 1.02e-6 → 2.56e-7 (PASS); el resto de la puerta B igual.
  - Benchmarks (`D7.log`, `D8.log`): las 21 filas de D7 (JFM) y D8 (M_c, M_e de WM2022) **idénticas** a la línea base (|dif| = 0): f_a 240.0, f_g 278.3, f_g(5E0) 622.4, M_c 189.1/203.8, M_e 102.1/371.3 y 101.0/383.9 Hz. Era lo esperado: `G_dead_end_modal` solo se usa en la puerta B3; el motor usa `G_dead_end_bessel`. "MM3D" no tiene benchmark propio fuera de la celda 3D (Etapa G, fuera de alcance).

## Etapa 4 — F5 (avisos de validez)

- **Objetivo:** que F5 compruebe el estado de las 3 condiciones de validez, no un número de avisos.
- **Archivos que se tocan:** `Tarea_5.py` (bloque F5, ~l.138–158: imprimir **siempre** las 3 comprobaciones con valor numérico y estado OK/AVISO, también en capa1d donde hoy falta la de 0.2×dimensión — en capa1d se imprime como "no aplica" con su razón o se evalúa contra la dimensión correspondiente; se decide y se justifica), extracción de la lógica a una función pura (`validez_F5(...)`) que se pueda probar sin FEM, y `permeo_validar.py` (`puerta_F`: parseo y nuevo criterio).
- **Pruebas previas:** caso actual (capa1d, 100–1000 Hz) → registrar las líneas [F5] y el número de avisos (2).
- **Pruebas posteriores:** 4 casos construidos a propósito (parámetros de entrada de la función, sin tocar parámetros físicos de las corridas reales) que disparan 0, 1, 2 y 3 avisos; se verifica el estado de cada comprobación contra su umbral. Además la corrida capa1d real: 3 líneas impresas y estados coherentes con los valores.
- **Criterio de avance:** los 4 casos dan exactamente el estado esperado y la corrida real imprime las 3 comprobaciones.
- **Cambio de criterio a registrar:** `>=3 avisos` (tabla publicada) / `>=2 avisos` (código de main, no registrado) → "3 comprobaciones impresas y estado coherente con su umbral". Justificación: el número de avisos depende de si la condición ocurre; exigir un número fijo hace fallar una corrida correcta o pasar una incorrecta. ¿Relaja? **No** (la nueva prueba es más estricta: comprueba valores y estados), pero se marca para revisión del usuario.
- **Si falla:** detenerse y reportar.
- **Tiempo estimado:** desarrollo 30–60 min; capa1d ~1.5 min por corrida.
- [x] **Resultado: CUMPLIDO.** Archivos en `auditoria/etapa4/`.
  - Previa (`previa/previa_F5.txt`, capa1d 100–1000 Hz): 2 líneas `[F5]`: l/λ_min = 0.134 con AVISO y "f1 = 313 Hz … DENTRO de la banda" **sin estado**; la comprobación de 0.2 × dimensión **no se evaluaba** en capa1d. La prueba contaba líneas, no avisos (había 1 AVISO real).
  - Cambio: `permeo_analitico.validez_F5` + `texto_validez_F5` (función pura: 3 comprobaciones con valor, umbral y estado; AVISO si valor > umbral): 1 l/λ_min ≤ 0.1; 2 l/(menor dimensión de la muestra) ≤ 0.2, evaluada también en capa1d (menor dimensión = 50 mm, espesor de la capa); 3 rigidez: f_max/((1 − 0.12) f1) ≤ 1 [SUPUESTO: interpretación de "rigidez" como película cuasi-rígida en la banda, con la carga de fluido desfavorable de 12 %]. `Tarea_5.py` (`avisos_validez`) imprime siempre las 3; las notas de escala/motor pasan a `[F5 nota]`. `permeo_validar.verificar_F5` + `puerta_F`: pasa si se imprimen las 3 (ids 1–3, una vez cada una) y cada estado es coherente con su valor y umbral.
  - Posteriores (`prueba_F5_casos.log`): casos construidos 0, 1 (λ), 1 (rigidez), 2 y 3 avisos y el umbral exacto (→ OK): **6/6 con el estado esperado**; el parser rechaza 4 salidas malas (falta una, estado incoherente, línea repetida, formato antiguo).
  - Corridas reales de `Tarea_5.py` capa1d: 100–1000 Hz → AVISO, AVISO, AVISO (0.134; 0.92; 3.63); 100–300 Hz → OK, AVISO, AVISO (0.040; 0.92; 1.089); 100–200 Hz → OK, AVISO, OK (0.027; 0.92; 0.726); `verificar_F5` = True en las tres. El caso de 0 avisos solo con la función pura: en capa1d la comprobación 2 siempre es AVISO (celda de 46 mm en una capa de 50 mm) y no se cambia la geometría.
  - Puerta F (`post_F.log`): 8/8 PASS; F1–F4 idénticas a la línea base; F5 "3/3 impresas (1:AVISO,2:AVISO,3:AVISO); coherente=True".

## Etapa 5 — D7 (permeabilidad con película rígida): documentar, no ajustar

- **Objetivo:** dejar documentada la discrepancia 2.693e-7 vs 2.3e-7 con 3 comprobaciones; D7 sigue FAIL.
- **Archivos que se tocan:** script de auditoría `auditoria/etapa5_D7.py` y nota en `permeo_validacion.md` ("Discrepancia documentada con el paper"). No se cambia la tolerancia ni `puerta_D7`, salvo para que la nota se regenere al rehacer la tabla (si `permeo_validar.py` reescribe el .md, la nota se añade desde el script de validación como texto fijo al final, para que no se pierda).
- **Comprobaciones:**
  1. Convergencia de malla de k (factor_malla 1.0, 0.7, 0.5) y de orden de elemento (el orden actual y uno más, si `CeldaPermeo` lo permite; si no, se dice).
  2. Definición: <v_z> promediado sobre Ω_f y sobre Ω total → k y φk.
  3. f_Biot = η/(2π ρ0 α∞ k) con k = 2.3e-7 y k = 2.693e-7 (α∞ = 3.157 de la celda y 3.16 del paper) vs 2.85 Hz.
- **Criterio de avance:** la nota contiene las 3 comprobaciones con valores. **Si k no está convergido** (cambio entre los dos niveles más finos > 1 %), detenerse: sería un error nuestro.
- **Tiempo estimado:** 15–45 min (la malla 0.5 es la cara).
- [x] **Resultado: CUMPLIDO (D7 sigue FAIL, documentado).** Script y log en `auditoria/etapa5/` (`D7_permeabilidad.py/.log`, `D7_convergencia_k.csv`); nota en `permeo_validacion_notas.md`, que `permeo_validar.main` agrega al final de `permeo_validacion.md` en cada corrida (ya agregada al .md actual).
  - 1 Convergencia: P2/P1 malla 1.0/0.7/0.5: 2.693152e-7 / 2.693073e-7 / 2.693039e-7 m² (cambio entre los dos más finos **1.3e-5**); P3/P2 (subclase de auditoría) malla 1.0/0.7: 2.693044e-7 / 2.693013e-7. Convergido → no se detiene la etapa.
  - 2 Definición: rígida k(Ω_f) = 2.693e-7 (+17.1 %), φk = **2.316e-7 (+0.7 %)**; abierta k(Ω_f) = **2.463e-5 (+0.1 %)**, φk = 2.118e-5 (−13.9 %). Ω_f de la malla = analítico (1.000000), φ = 0.8601.
  - 3 Biot (α∞ = 3.1567): η/(2πρ0α∞k) con k celda 2.861 Hz, con 2.3e-7 3.347 Hz; φη/(2πρ0α∞k) con k celda 2.461 Hz, con 2.3e-7 2.878 Hz. Paper 2.85 Hz.
  - Sorpresa (no bloqueante, no es criterio de parada): el paper coincide con φk para la celda rígida y con k(Ω_f) para la abierta, así que con una sola convención no se reproducen ambos valores. Queda registrado en la nota sin elegir convención; D7 sigue FAIL.

## Etapa 6 — Regresión final y cierre

- **Objetivo:** comprobar que nada que pasaba ahora falla y dejar todo documentado.
- **Archivos que se tocan:** `permeo_validacion.md/.csv` (regenerados), `README.md` (raíz; `tarea_5` no tiene README propio — si se quiere uno en `tarea_5/` se pregunta, porque sería un archivo nuevo), figuras/CSV del zoom si la Etapa 1 cambia el resultado (en su carpeta, mismo nombre).
- **Pruebas:** suite completa con caché vacío; tabla antes/después fila por fila (`auditoria/regresion_final.md`); verificación de que ninguna fila PASS de la línea base es FAIL ahora.
- **Criterio de avance:** 0 regresiones; los FAIL restantes están explicados (D7 con su nota).
- **PR:** `fails-fase2` → `main` con resumen, tabla antes/después, tabla "Cambios de criterio", lista de lo que queda FAIL y por qué. **Sin merge.**
- **Tiempo estimado:** suite 1–1.5 h + redacción.
- [x] **Resultado: CUMPLIDO.** Suite completa con caché vacía (`auditoria/etapa6/etapa6_suite.log`): 4703 s (78.4 min), **110 filas, 1 FAIL (D7)**. Comparación fila por fila contra la línea base (`auditoria/regresion_final.md`): 103 filas idénticas y **0 regresiones** (ninguna PASS → FAIL). Las 7 filas que cambian son las esperadas:
  - B3: 1.48e-5 → 3.72e-6, FAIL → PASS.
  - G(0): 1.02e-6 → 2.56e-7.
  - E celda interpolación: 1.17 → 1.19e-4, FAIL → PASS.
  - E fuera de banda: 7.23e-4 → 1.19e-4.
  - E mediana: 7.27e-6 → 3.45e-6.
  - E f del máximo: 265 → 925 Hz.
  - F5: nueva prueba, 3/3 coherente.

  Contra la tabla publicada en `main`: 4 FAIL → 1. `permeo_validacion.csv/.md` actualizados (el .md incluye la nota de D7); `README.md` raíz con el estado. Las figuras del zoom no cambian (Etapa 1 confirmó el resultado).

---

## Cambios de criterio

| Prueba | Criterio antes | Criterio después | Justificación (medida) | ¿Relaja la exigencia? |
|--------|----------------|------------------|------------------------|-----------------------|
| F5 (heredado, ya en `main`) | `>=3` avisos (tabla publicada) | `>=2` avisos, etiqueta "capa1d" (`permeo_validar.py:73`) | Ninguna registrada; comentario en el código: la de 0.2×dimensión solo aplica a `columnas` | Sí (sin justificación medida) — reemplazado por la prueba de la Etapa 4; **aprobado por el usuario antes del merge** |
| E: no regresión fuera de 200–350 Hz (Etapa 2) | ρ, C fuera de 200–350 Hz no cambian más de 1e-6 relativo respecto a la línea base | (a) valores exactos en nodos ≤ 1e-6 (medido 3.2e-13) y resultados del tubo idénticos (F: 8/8); (b) valores **interpolados** fuera de la banda: el error **máximo** vs exacto no empeora respecto a la línea base (medido 1.19e-4 vs 7.23e-4) | PCHIP no es estrictamente local: un nodo nuevo cerca de 200 Hz cambia el interpolado del intervalo vecino (medido: derivada en 190 Hz 8.154e-3 → 7.420e-3; cambio 2.8e-3 en 175 Hz, intento 1). Con 1e-6 literal ninguna densificación puede pasar. Punto a punto empeoran 5 de 25 fi (415, 445, 475, 925, 955 Hz; máx. 1.19e-4) | **Sí** — aprobado explícitamente por el usuario (opciones (a) y luego "1"; confirmado antes del merge) |
| B3 (Etapa 3) | suma modal con 12 modos vs Bessel < 1e-5 | misma tolerancia 1e-5; **configuración** N = 16 | tabla de convergencia medida: 12 → 1.48e-5, 16 → 3.72e-6 | No (tolerancia intacta; solo cambia el número de modos de la prueba) |
| F5 (Etapa 4) | `>=2` (código de main) / `>=3` (tabla publicada) líneas `[F5]` | las 3 comprobaciones impresas (ids 1–3) y estado coherente con su umbral; etiqueta [SUPUESTO] → [VERIFICADO] | el número de líneas no dependía de si la condición ocurría (capa1d: 2 líneas, 1 AVISO real; la comprobación de escala no se evaluaba). Casos 0/1/2/3 + umbral: 6/6; parser rechaza 4 salidas malas | No (más estricta: comprueba valores y estados y que estén las 3). La interpretación de "rigidez" (comprobación 3) es [SUPUESTO] y se somete a revisión del usuario |

## Pendientes detectados

- `permeo_validar.puerta_F` (`permeo_validar.py:27–31`): con `PERMEO_TMP` **relativo** la corrida de `Tarea_5.py` falla, porque el subproceso recibe `cwd=directorio` y `PERMEO_CACHE=directorio` (la ruta relativa se aplica dos veces). Con `PERMEO_TMP` absoluto o por defecto (`.`) funciona. Fuera del alcance de los 4 FAIL; arreglo `directorio = os.path.abspath(directorio)` al inicio de `puerta_F`: **aplicado con permiso del usuario** (commit ee542e3, probado con ruta relativa en `auditoria/arreglo_F/`).
- La suite completa tarda ~86 min en este contenedor (4 CPU), por encima de los 1–1.5 h del docstring.

PR: https://github.com/joakil255/C-digos_tesis/pull/12 (`fails-fase2` → `main`, sin merge).
