# Plan P7: validar el fluido equivalente homogeneizado con pocas celdas (2026-11-14)

**Estado:** plan aprobado en cuanto al diseño (D1: Diseño A reducido + Diseño B) y a los umbrales del criterio (D2), con la orientación de los canales en x (D3). **No se ejecutó nada del plan.**
Detalle de respaldo:
- `p7/INVENTARIO_P7.md`: inventario con archivo y línea;
- `p7/DISENOS_P7.md`: los tres diseños, con todas las cuentas;
- `p7/medir_celda3d.py` y su `.log`: la única medición hecha.

## 1. Qué es P7 y qué significaría validarlo aquí

`RESULTADOS.md` §7 deja P7 pendiente: el fluido equivalente (ρ(ω) y C(ω) del problema de celda) se usa en columnas de 15 mm. F5 2/3
compara el tamaño de celda con esa dimensión (ell/dim_min ≤ 0.2, umbral [SUPUESTO]) y da:

| Escala | F5 2/3 | Resultado |
|---|---|---|
| 1 | 3.07 | AVISO |
| 0.1 | 0.307 | AVISO |
| 0.05 | 0.153 | OK, con poco margen |

Validar la homogeneización significa comparar el resultado homogeneizado con un modelo en el que **las celdas y las películas están
resueltas una a una**, en la misma situación acústica, y medir la diferencia en R y A frente a un criterio fijado de antemano.

## 2. Inventario (respuestas con evidencia; detalle en `INVENTARIO_P7.md`)

**(a) ¿Existe una simulación del tubo con celdas resueltas? No, y ninguna variable la activa.**
- `Tarea_5.py` resuelve solo la presión (l. 5–8 y 322), con una densidad escalar en las columnas (l. 332: `KpP = gg(p_t, q_t) * dx(SOLID)`).
- `GEOMETRIA` solo admite `columnas` o `capa1d` (l. 19 y 91), y `PERMEO_MOTOR` solo `celda` o `asintotico` (l. 20 y 99; con otro valor,
  `permeo_efectivo.py` l. 357 da `ValueError`).
- Las únicas geometrías resueltas son problemas de celda aislada, sin tubo:
  - `permeo_celda.py`: celda 2D axisimétrica y periódica en z (l. 1–22);
  - `permeo_celda3d.py`: celda cuadrada de MM2020, sin corridas en el repo.

**(b) ¿Qué es el motor distinto de "celda"?** `asintotico` (Etapa B4): ρ(ω) asintótica, en régimen cuasi-rígido o muy flexible, sobre una
base JCAL (`espuma_blanda` o `esferas`), "[SUPUESTO]: sin películas reales" (`permeo_efectivo.py` l. 6 y 197–217). No admite `cerrada`
(l. 358–359) y sin él F3 se omite (`Tarea_5.py` l. 461). Es otra homogeneización, más gruesa, así que no sirve como referencia.

**(c) ¿Qué se reutiliza?**
- **De tarea_3:** `comun/tubo.py` (R, A y MUMPS) y los costos medidos (`tarea3_rapido`: 40 144 gdl, 64 s y 1.05 GB). Tarea_3 trata la
  columna como un medio continuo, así que no aporta microestructura.
- **De F2:** la TMM `bc.impedancia_capa_rigida` con `pe.crear_fluido` (`Tarea_5.py` l. 448–454) es la **mitad homogeneizada** de la
  validación. Ya se contrastó con el FEM 3D con un error ≤ 2.05e-4 (`RESULTADOS.md` §4) y tarda menos de 1 s. El propio F2 advierte que
  "verifica el ensamblaje, no la física".
- **Del código de celda:** `permeo_geometria.tubo_coaxial` (l. 133–165), la forma débil de Stokes y la superposición modal de
  `CeldaPermeo` (`permeo_celda.py` l. 4–19 y 55), y `permeo_modos_pelicula`.

**Hallazgo [VERIFICADO en el código].** La celda JFM tiene pared rígida en r = r0 (`permeo_geometria.py` l. 136–137 y 149), así que
representa un **haz de canales**. `Tarea_5.py`, en cambio, la trata como un medio isótropo (l. 332). Lo cubre el Diseño B.

**Orientación fijada por el usuario (D3, 2026-11-14): los canales apuntan en x, a lo largo de la onda.** Consecuencias:
- En una columna, el aire solo fluye en x. Por los costados (y, z) y la cara superior no entra flujo, aunque `Tarea_5.py` (isótropo) lo permite.
- El Diseño A prueba exactamente esa dirección. En los 15 mm de x caben 15/t0 = **5 celdas a escala 0.1 y 10 a escala 0.05**, y el
  cociente axial t0/15 mm es 0.2 y 0.1. En lo lateral (30 y 50 mm) caben 30/(46 mm × escala) y 50/(46 mm × escala) celdas: 6.5 y 10.9 a
  escala 0.1, y 13 y 21.7 a escala 0.05.
- F5 2/3 compara el **diámetro** (46 mm × escala) con los 15 mm de x, así que mezcla una medida lateral con la dirección axial. Con esta
  orientación, la comparación coherente sería t0 frente a 15 mm (axial) y el diámetro frente a 30 mm (lateral). Es una observación: no se cambia F5.

## 3. Diseños considerados

| Diseño | Qué compara | Malla y memoria | Cálculo | Desarrollo | Veredicto |
|---|---|---|---|---|---|
| **A** canal 2D axisimétrico de N celdas resueltas | R y A del canal resuelto frente a la TMM de una capa homogeneizada de espesor N·t0, 100–1000 Hz + zoom del pico | 5 235 gdl por celda [M9]; N = 10 → ≈ 55 000 gdl; **< 1 GB** | reducido ≈ 40 min; completo ≈ 95 min | 2–4 h (script nuevo, 300–450 líneas) | **elegido (versión reducida)** |
| **B** tubo 3D anisótropo frente a isótropo | R y A de `Tarea_5.py` (isótropo) frente a la misma columna con flujo solo en x (D3), en M6 y M9 | 11 063 gdl [tubo]; ≈ 450 MB | ≈ 2 min (2 casos de ≈ 45 s) | ≈ 1 h (100–150 líneas) | **elegido** |
| **C** columna o grupo de celdas en 3D | ídem, con todo resuelto | un **cuarto** de celda gruesa = 181 318 gdl y **3.7 GB** (medido); una celda JFM bien resuelta ≈ 20–30 GB (extrapolado) | — | — | **descartado: ningún caso con más de una celda cabe en 15 GB** |

Bases:
- **[M9]** `campana/M9/corrida.log`: 5 235 gdl, 0.069 s por frecuencia y 448 MB.
- **[tubo]** log de M9: 11 063 gdl y 44.7 s.
- **[medido]** `p7/medir_celda3d.log`.
- Escalado del solver directo [SUPUESTO]: en 2D, el tiempo crece como n^1.5 y la memoria como n log n; en 3D, la memoria crece como
  n^(4/3). El error esperable de las estimaciones es de un factor 2; se recalibran con la primera corrida.

### 3.1 Diseño A, versión reducida (elegida)
- **Física.** Es la de la celda (Stokes oscilatorio P2-P1 axisimétrico, con las películas por superposición modal) con dos agregados:
  - la compresibilidad adiabática, div v = −jω p/(γP0), coherente con `TERMICO=adiabatico` y la C = β de la morfología conectada;
  - N películas en planos interiores, con 1 + N·N_modos lados derechos por frecuencia y una sola factorización.
- **Geometría del modelo.** Tramo de aire de radio r0 y unos 5 mm, luego N celdas y fondo rígido, con una onda plana en la entrada.
  Zs = ⟨p⟩/⟨v_z⟩ en un plano del aire.
- **Casos, en este orden:**

| Caso | Qué es | N | Cálculo estimado |
|---|---|---|---|
| A2 | escala 0.1, `elastomero_20um`, T = 0.01 N/m (como M6) | 5 | ≈ 3.5 min |
| A1 | escala 0.05, `elastomero_10um`, T = 0 (como M9) | 10 | ≈ 12 min |
| A4 | A2 con malla de celda 0.5, 50 f (ruido numérico) | 5 | ≈ 7 min |
| V0-rígido | A1 con las películas rígidas (control del código) | 10 y 20 | ≈ 4 + 13 min |

- **Frecuencias.** 100 entre 100 y 1000 Hz, más un zoom de 0.5 Hz en la banda del pico (330–400 Hz para A2 y 560–700 Hz para A1).
  A4 usa 50 f.
- **Lado homogeneizado.** La TMM con `pe.crear_fluido('conectada', 'celda', …)`, con las tablas de celda copiadas de `campana/M6/cache`
  y `campana/M9/cache` a la carpeta nueva. Las tablas no se reproducen bit a bit (`HOJA_DE_RUTA_REFACTOR.md` (d) 2), así que se usa una
  copia fija.

### 3.2 Diseño B
Un script nuevo importa `Tarea_5` (el `main` está protegido, l. 648) y reemplaza la forma de la columna por (ρ0/ρ_g) ∂_e p ∂_e q, solo en
la dirección e del eje (con ρ → ∞ en las otras dos). Por D3, e = x. Se corren M6 y M9 (2 casos) y se comparan con la corrida isótropa,
que es la que usa hoy `Tarea_5.py`. Las orientaciones y y z ya no hacen falta.

## 4. Criterio de aceptación (fijado antes de ver resultados; umbrales [SUPUESTO] aprobados por el usuario, D2)

1. **Validez del código resuelto** (si alguno falla, no se compara nada y se informa):
   - (i) A4 frente a A2: max|ΔA| ≤ 1e-3. Es 8 veces el 1.2e-4 de la convergencia de la celda a escala 0.05.
   - (ii) Control sin pérdidas (η × 1e-3 y sin película): A < 1e-3, análogo a F1.
   - (iii) V0-rígido frente a la TMM con la celda rígida: el error **baja** de N = 10 a N = 20.
2. **Homogeneización aceptable con N celdas:**
   - **max|A_res − A_hom| ≤ 0.01** fuera de la banda del pico. Es la menor diferencia entre casos que citan `ESCALA.md` y `RESULTADOS.md`
     §5.4 (M5 frente a M6: 0.009 a 1000 Hz y 0.036 a 500 Hz).
   - **|Δf_pico| ≤ 1 %**, que es 3 veces más estricto que el ±3 % de D7 y G, y medible con el zoom.
   - **|ΔA_pico| ≤ 0.03**, del orden de la sensibilidad del pico a la resolución en frecuencia (§5.1).
3. **Lectura de F5 2/3:**
   - si A2 (5 celdas, AVISO) cumple el punto 2, el umbral 0.2 es conservador en la dirección axial;
   - si A1 (10 celdas, OK) no lo cumple, el umbral es demasiado permisivo.
4. **Diseño B:** si |A_aniso,x − A_iso| supera los mismos umbrales, los resultados de 4 columnas de `Tarea_5.py` (isótropos) no
   representan el material con canales en x. Habría que rehacerlos con la forma anisótropa, lo que exige editar `Tarea_5.py` o usar el
   script de B, y eso es una decisión aparte. Si no los supera, el supuesto isótropo es inocuo en esta geometría.

**Qué detecta A:** el efecto de tener pocas celdas en la dirección de propagación; la capa límite en la cara de entrada; la interacción de
películas sucesivas a través del fluido; y la compresibilidad dentro de la celda.
**Qué no detecta:** el tamaño lateral finito de la columna y la entrada del sonido por los costados (B lo cubre solo en parte, con
homogeneización), los efectos térmicos, la aproximación de celda cilíndrica (común a ambos lados), los modos no axisimétricos de la
película y las morfologías dead_end, mixta y cerrada (A solo cubre la conectada).

## 5. Costo total

| Parte | Cálculo | Desarrollo y verificación | Base |
|---|---|---|---|
| A reducido | ≈ 40 min (memoria < 1 GB) | 2–4 h | §3; el desarrollo, por el tamaño de `permeo_celda.py` (565 líneas); no hay medición previa |
| B | ≈ 2 min (≈ 450 MB) | ≈ 1 h | M9 entero, 44.7 s; 2 casos (D3) |
| Informe | — | ≈ 30 min | Etapas de documento de este prompt (≈ 15–20 min cada una) |
| **Total** | **≈ 42 min** | **≈ 3.5–5.5 h** | contexto: 2 sesiones (desarrollo de A; luego corridas de A + B + informe) |

## 6. Riesgos

1. **Errores de código confundidos con errores de homogeneización.** Por eso los controles (i) a (iii) van antes de cualquier comparación.
2. **Álgebra con N películas.** Son 1 + N·N_modos (81 con N = 10) lados derechos y un sistema modal denso de 80 × 80. Con T > 0, la
   matriz de pérdidas S no es diagonal (`permeo_celda.py` l. 17–18) y debe armarse por bloques.
3. **Compresibilidad.** La celda actual es incompresible y fija la presión en un nodo (l. 20–21). En el canal compresible no se fija, y
   hay que revisar que el sistema no quede singular a baja frecuencia.
4. **Corte de la celda en la cara de entrada.** La TMM supone una capa homogénea de espesor N·t0. El canal empieza con la película en la
   cara (A5, que está en la versión completa, mide esta sensibilidad). Hay que documentar cuál se eligió.
5. **Estimaciones de tiempo con un factor 2 de incertidumbre.** Se recalibran con A2 antes de lanzar A1 y V0 con N = 20 (13 min,
   el caso más largo).
6. **Tablas de celda.** No son bit a bit. Se copian una vez y se usa la copia en los dos lados de la comparación.
7. **Contexto.** El desarrollo de A es largo: hay que leer `permeo_celda.py` (565 líneas) por rangos, y conviene una sesión propia.
8. **Fuera de la lista aprobada.** Los scripts nuevos viven en `p7/`. No se edita `tarea_5/*.py` ni las referencias. Si hiciera falta
   cambiar algo de `permeo_*`, se consulta.

## 7. Prompt de ejecución (para pegar en una sesión nueva si decides seguir)

```text
REGLAS DE TRABAJO (aplican a todo lo que sigue)

1. Idioma y estilo. Todo en español. Descriptivo: cada mensaje, commit y documento dice qué se hizo, por qué y con qué evidencia. Sin jerga sin explicar.

2. Método, siempre en este orden.
   a) Antes de editar nada: escribe la hoja de ruta del prompt en un archivo (etapas, pasos, riesgos, tiempos estimados) y espera mi confirmación.
   b) Una etapa = un grupo de pasos con un objetivo. Un paso = un commit con mensaje descriptivo. Al cerrar cada etapa: push, informe y espera de mi confirmación antes de la siguiente.
   c) Rama nueva por prompt, desde main actualizado. Sin merge y sin force push.
   d) Mantén una lista de tareas visible y actualizada, y la hoja de ruta al día después de cada paso: es lo que permite retomar si la sesión se reinicia.
   e) Al empezar, comprueba el entorno con regresion/verificar_entorno.py y usa el Python de ese entorno.

3. Informe de cada paso (formato fijo): qué hice; evidencia (comando y resultado resumido); tiempo real frente al estimado; qué sigue; decisiones pendientes para mí.

4. Manejo de tiempo.
   a) Antes de cada actividad, escribe "Estimación: ~X min" y de dónde sale (tabla de abajo, meta.json de la referencia o una medición previa). Mide primero nproc y free -g; si la máquina es distinta de la de las referencias, ajusta y dilo.
   b) Actividad de más de 10 min: avísame antes de lanzarla. Más de 30 min: pide mi aprobación explícita con alternativas (menos frecuencias, menos casos, malla más gruesa) y su tiempo.
   c) Las corridas largas van en segundo plano (nohup setsid), con registro en archivo y de forma reanudable; los reinicios del contenedor matan los procesos. No lances dos cadenas pesadas a la vez sin avisar: duplican los tiempos.
   d) Al terminar, compara tiempo real y estimado. Si el error supera el 50 %, corrige las estimaciones que quedan y avísame.
   e) Al abrir cada etapa, da el total aproximado de la etapa y el acumulado del prompt.
   Tiempos de referencia (de los meta.json; máquina sin otra carga): tarea_1 27 s; tarea_2 983 s; Tarea_3.py 1227 s; tarea3_rapido 64 s; tarea3_materiales 33 s; tarea3_materiales_EPDM 447 s; tarea3_vidrio 26 s; Tarea_4 57 s; tarea3_diagnostico 2290 s en solitario y 4237 s con carga; Tarea_5 C1 con caché fija 285 s; C1 a C10 con caché fija ≈ 5 min en total; C1v 1161 s; C2v 121 s; C11 4208 s (C1v + C2v + C11 ≈ 85 a 90 min).

5. Manejo de tokens y contexto.
   a) No leas archivos enteros grandes: busca con grep y lee por rangos de líneas. Tarea_5.py tiene 657 líneas y tarea3_rapido.py 590.
   b) Nunca imprimas CSV o logs largos: redirige a archivo y muestra solo cabecera, cola, conteos o la línea que resuelve la duda.
   c) No vuelvas a leer lo que ya leíste; anota lo importante en la hoja de ruta.
   d) No sondees una corrida larga más de una vez cada 5 minutos; entre revisiones no hagas nada que gaste contexto.
   e) Si estimas que el contexto supera el 60 a 70 %, termina el paso en curso, deja la hoja de ruta al día, haz push y avísame para abrir una sesión nueva con un prompt de traspaso. No sigas hasta el límite.
   f) Las respuestas al chat son cortas; el detalle va a archivos del repo.

6. Cuándo consultarme (decisión mayor). Para y pregunta antes de: cambiar cualquier resultado numérico; editar un script que no esté en la lista aprobada; regenerar o congelar una referencia; borrar o mover archivos; agregar columnas, unidades, dependencias o carpetas; elegir entre dos enfoques razonables; lanzar una actividad de más de 30 min; cualquier fallo de regresión (dos fallos seguidos en un paso: para y reporta). Formato de la consulta: contexto en dos líneas, 2 a 4 opciones, tu recomendación primero, y para cada opción consecuencia, tiempo aproximado y costo en contexto. Usa la herramienta de preguntas de opción múltiple cuando esté disponible. Si dudas de si algo es una decisión mayor, lo es.

7. Seguridad de datos. Las referencias existentes no se tocan sin aprobación. Los archivos rastreados de tarea_5/resultados_fase2/ no se sobrescriben: corre siempre desde una carpeta nueva.

8. Verificación. Nada se da por terminado sin evidencia: tras cada paso corre la regresión que corresponda (tarea_1 a tarea_4 con regresion/comparar.py; tarea_5 con bash regresion/verificar_paso_t5.sh <etiqueta>) y cita su resultado. Si no pudiste verificar algo, dilo.


CONTEXTO
Repo joakil255/C-digos_tesis, rama main actualizada (con la rama plan-p7 fusionada, o bien leída desde origin/plan-p7). El plan aprobado está en
tarea_5/resultados_fase3/p7/PLAN_P7.md: Diseño A reducido (canal 2D axisimétrico de N celdas JFM con películas resueltas frente a la TMM de la
capa homogeneizada) + Diseño B (tubo 3D con la columna homogeneizada anisótropa frente a isótropa). Los umbrales del criterio (sección 4 del
plan) están aprobados y NO se cambian después de ver resultados. Lee por rangos: PLAN_P7.md (secciones 3, 4 y 6), INVENTARIO_P7.md (c),
permeo_celda.py (l. 1–22 y la clase CeldaPermeo, por rangos), permeo_geometria.py l. 133–173.

OBJETIVO
Ejecutar el plan P7 y producir tarea_5/resultados_fase3/p7/RESULTADOS_P7.md con la evaluación frente al criterio.

LISTA APROBADA DE ARCHIVOS NUEVOS (no se edita ningún tarea_5/*.py, ni resultados_fase2, ni referencias):
tarea_5/resultados_fase3/p7/canal_resuelto.py, p7/tubo_anisotropo.py, p7/comparar_p7.py, la carpeta p7/corridas/ (una subcarpeta por caso,
con caché de celda propia copiada de campana/M6/cache y campana/M9/cache) y los .md de p7/.

ETAPA 0. Hoja de ruta (p7/HOJA_DE_RUTA_EJECUCION_P7.md), rama ejecutar-p7, entorno, nproc y free -g. Estimación: ~15 min.

ETAPA 1. Código del Diseño A y controles. Estimación: 2–4 h de desarrollo (sin medición previa; base: permeo_celda.py, 565 líneas).
 1.1 canal_resuelto.py: malla de N celdas (vértices de tubo_coaxial apilados, sin periodicidad) + tramo de aire; prueba de mallado < 2 min.
 1.2 Stokes compresible adiabático + N películas por superposición modal; prueba con N = 1 y 5 frecuencias (< 2 min).
 1.3 Control (ii) sin pérdidas: A < 1e-3.
 1.4 Control (iii) V0-rígido con N = 10 y 20 frente a la TMM de la celda rígida (≈ 4 + 13 min; avisar antes de lanzar).
 Si (ii) o (iii) fallan: parar y reportar (no se pasa a la Etapa 2).

ETAPA 2. Corridas del Diseño A. Estimación: ≈ 23 min de cálculo (A2 3.5, A4 7, A1 12); recalibrar con A2 antes de seguir.
 2.1 A2 (escala 0.1, elastomero_20um, T = 0.01, N = 5) y comparación con la TMM (comparar_p7.py).
 2.2 A4 (A2 con malla 0.5, 50 f): control (i), max|ΔA| ≤ 1e-3.
 2.3 A1 (escala 0.05, elastomero_10um, T = 0, N = 10) y comparación.

ETAPA 3. Diseño B. Estimación: ≈ 1 h de desarrollo + ≈ 2 min de cálculo (2 casos de ≈ 45 s, base: M9 44.7 s).
 Orientación fijada por el usuario (D3): los canales apuntan en x, a lo largo de la onda.
 3.1 tubo_anisotropo.py (importa Tarea_5; cambia solo la forma de la columna a flujo solo en x); comprobación: con la forma isótropa reproduce Tarea_5 (diferencia < 1e-10).
 3.2 M6 y M9 con flujo solo en x, frente a la corrida isótropa.

ETAPA 4. RESULTADOS_P7.md: tabla de cada criterio (valor, umbral, PASA/NO PASA), qué detecta y qué no, y la propuesta de texto para
RESULTADOS.md §7 (editar RESULTADOS.md es una decisión mayor: preguntar). Estimación: ~30 min.

CRITERIOS DE ACEPTACION
- Los controles (i), (ii) y (iii) se informan con su valor antes de cualquier comparación de homogeneización.
- Cada número de RESULTADOS_P7.md sale de un log de p7/corridas/.
- git diff solo agrega archivos de la lista aprobada.
- Los umbrales no se cambian después de ver resultados; si parecen mal puestos, se consulta.

Si algo no cuadra con lo anterior, para y pregunta antes de seguir.
```
