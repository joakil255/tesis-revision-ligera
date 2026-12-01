# Etapa 2: diseños de validación para P7 (2026-11-14)

Base de todas las estimaciones (inventario, `p7/INVENTARIO_P7.md`):
- **[M]** Celda 2D de M9 (escala 0.05): 5 235 grados de libertad (gdl) reducidos y 0.069 s por frecuencia con 8 modos. Toda la corrida M9
  ocupó 448 MB y duró 44.7 s (`campana/M9/corrida.log` l. 11–17 y cola).
- **[T]** Tubo 3D de `Tarea_5.py`: 11 063 gdl de presión (log de M9).
- **[3D]** Cuarto de celda 3D gruesa (MM2020, h_pared 0.25 mm): 181 318 gdl, 3.7 GB de pico y 28.8 s por frecuencia (`p7/medir_celda3d.log`, medido aquí).
- Escalado supuesto para el solver directo (MUMPS) [SUPUESTO, regla general de la disección anidada]. En 2D, el tiempo de
  factorización crece como n^1.5 y la memoria como n log n. En 3D, el tiempo crece como n^2 y la memoria como n^(4/3).
- Máquina: 4 CPU y 15 GB, la misma que las referencias.

Geometría de la celda JFM (`permeo_geometria.py` l. 170–173), todo × escala: r0 = 23, rc = 17, tc = 20, w = 3, t0 = 30 mm.
- Escala 0.05: diámetro 2.3 mm, largo t0 = 1.5 mm, película de radio 0.85 mm, anillo de 0.15 mm.
- Escala 0.1: diámetro 4.6 mm, largo 3 mm.

La columna mide 15 mm en x (la dirección de la onda), 30 mm en y y 50 mm en z. Si el eje de los canales apunta en x, caben **15/t0 = 10 celdas
en serie a escala 0.05 y 5 a escala 0.1**. En lo lateral caben 30/2.3 = 13 y 50/2.3 = 21.7 celdas a escala 0.05. Ojo: F5 2/3 compara el
**diámetro** (46 mm × escala) con los 15 mm, así que mezcla una medida lateral con una longitudinal. A lo largo del eje, el cociente
equivalente es t0/15 mm = 0.2 a escala 0.1 y 0.1 a escala 0.05.

---

## Diseño A (recomendado): canal axisimétrico de N celdas resueltas frente a la capa homogeneizada (TMM)

**Idea.** Con incidencia normal sobre un arreglo de canales idénticos de pared rígida, cada canal responde igual que los demás. El problema
se reduce **exactamente** a un solo canal de radio r0, dentro de la misma aproximación de celda cilíndrica que ya usa la homogeneización.
Entonces se resuelve en 2D axisimétrico (r, z):
- un tramo de aire de radio r0 y unos 5 mm de largo. Los modos superiores del canal están en corte por debajo de unos 87 kHz, así que
  decaen en menos de 1 mm;
- **N celdas JFM en serie con sus N películas**, con fondo rígido;
- una onda plana impuesta en la entrada.

R y A salen de la impedancia de superficie Zs = ⟨p⟩/⟨v_z⟩, promediada en un plano del aire. Se compara con la **TMM de la capa
homogeneizada** del mismo espesor L = N·t0: `bc.impedancia_capa_rigida` con `pe.crear_fluido(...)`, que es la mitad de F2 ya validada.

**Física del modelo resuelto.** Es la del problema de celda (`permeo_celda.py`) con dos agregados:
1. **Compresibilidad** en la continuidad: div v = −jω p/(γP0). Es adiabática, igual que `TERMICO=adiabatico` y la C = β de la morfología
   conectada, para que ambos lados tengan la misma física térmica.
2. **N películas** en planos interiores, cada una con su superposición modal (Z_mn, Π_m y η_p, como en `permeo_celda.py` l. 4–19).
   Son 1 + N·N_modos lados derechos por frecuencia con una sola factorización, igual que hoy con 1 + N_modos.

No hay periodicidad.

**Casos.**

| Caso | Escala, película | N (celdas en serie) | Variables equivalentes en `Tarea_5.py` |
|---|---|---|---|
| A1 | 0.05, `elastomero_10um`, T = 0 | 10 (los 15 mm reales) | M9 |
| A2 | 0.1, `elastomero_20um`, T = 0.01 N/m | 5 (los 15 mm reales) | M6 |
| A3 | 0.05, como A1 | 2, 5, 20 (tendencia con N) | — |
| A4 | A2 con malla 0.5 (2.6 veces los gdl, como M8 frente a M6), 50 f | 5 | ruido numérico |
| A5 | A1 con la película en mitad de celda (corte desplazado t0/2) | 10 | sensibilidad a dónde se corta la celda en la cara |
| V0 | A1 con películas rígidas (`rigido`, N = 10 y 20) y con `abierto` (N = 10) | 10, 20 | control del código: sin película, con 1 solo lado derecho |

**Se compara**, en 100–1000 Hz con 100 frecuencias, más un zoom de 0.5 Hz en la banda del pico (560–700 Hz para A1 y 330–400 Hz para A2):
R (módulo y fase), A, A medio, el valor del pico de A y su frecuencia.

**Malla y memoria.** Unos 5 235 gdl por celda [M]. Con N = 10, son unos 52 000 gdl más unos 3 000 del tramo de aire: 55 000 en total.
Con N = 20, unos 108 000. Memoria estimada **< 1 GB** en todos los casos. La factorización 2D de 55 000 gdl (unas 10 veces la celda) pesa
del orden de 100–200 MB, y los 81 campos guardados ocupan 81 × 55 000 × 16 B = 71 MB. La base es [M] con el escalado n log n.

**Tiempo estimado de cálculo**, base [M] con el escalado 2D:

| Caso | gdl | por frecuencia | 100 f + zoom (140 f) |
|---|---|---|---|
| N = 2 | 13 000 | ≈ 0.3 s | ≈ 1 min |
| N = 5 (A2, A3) | 29 000 | ≈ 1.5 s | ≈ 3.5 min |
| N = 10 (A1, A5) | 55 000 | ≈ 5 s (2.5 s de factorización + 81 solves de unos 0.03 s) | ≈ 12 min |
| A4 (N = 5, malla 0.5) | 75 000 | ≈ 8 s | ≈ 7 min (50 f) |
| V0, N = 10 (sin películas) | 55 000 | ≈ 2.5 s | ≈ 4 min (100 f) |
| V0-rígido, N = 20 | 108 000 | ≈ 8 s | ≈ 13 min (100 f) |
| N = 20 | 108 000 | ≈ 15 s | ≈ 35 min |

Matriz completa (A1 a A5 y V0): 12 (A1) + 3.5 (A2) + 1 + 3.5 + 35 (A3) + 7 (A4) + 12 (A5) + 4 + 13 + 4 (V0) ≈ **95 min**. Es más de
30 min, así que requiere aprobación. Versión reducida (A2, A1, A4, y V0-rígido con N = 10 y 20): 3.5 + 12 + 7 + 4 + 13 ≈ 40 min. Versión mínima (A2 y A1): ≈ 16 min. El error esperable de estas estimaciones es de un factor
2, porque el escalado es supuesto. La primera corrida (A2) servirá para recalibrarlas.

**Desarrollo (lo más caro).** Hace falta un script nuevo, por ejemplo `p7/canal_resuelto.py`, de unas 300–450 líneas. Reutiliza
`permeo_geometria.tubo_coaxial` (los vértices, para apilarlos), la forma débil y el álgebra modal de `CeldaPermeo`, `permeo_modos_pelicula`
y `bc.impedancia_capa_rigida`. No edita `tarea_5/*.py`: el script importa lo que necesita. Estimación: **2 a 4 h de sesión**, más 1 sesión
nueva por contexto. No hay una medición previa de algo comparable; la base es el tamaño de `permeo_celda.py` (565 líneas). Las
comprobaciones del código propio van antes de comparar (ver el criterio).

**Criterio de aceptación** (se fija antes de ver resultados; los umbrales son [SUPUESTO] y los decides tú):
1. *Validez del código resuelto* (si falla, no se compara nada):
   - (i) Malla: A4 frente a A2, max|ΔA| ≤ 1e-3. Es 8 veces el 1.2e-4 de la celda a escala 0.05.
   - (ii) Control sin pérdidas: η → 1e-3 η y sin película, A < 1e-3 (análogo a F1).
   - (iii) V0-rígido: la diferencia con la TMM de la celda rígida debe **bajar** al pasar de N = 10 a N = 20. Si no baja, es un error del código, no de la homogeneización.
2. *Homogeneización aceptable con N celdas*:
   - **max|A_res − A_hom| ≤ 0.01** fuera de la banda del pico. Justificación: es la menor diferencia entre casos que citan
     `ESCALA.md` y `RESULTADOS.md` §5.4 (M5 frente a M6: 0.009 a 1000 Hz y 0.036 a 500 Hz). Con un error menor, el signo de esas comparaciones no cambia.
   - **|Δf_pico| ≤ 1 %** (6.5 Hz a 645 Hz). Justificación: es 3 veces más estricto que el ±3 % aceptado frente al paper en D7 y G, y medible con el zoom de 0.5 Hz.
   - **|ΔA_pico| ≤ 0.03**. Justificación: es del orden de la sensibilidad del pico a la resolución en frecuencia vista en §5.1 (0.943 → 0.953).
3. *Lectura de F5 2/3:*
   - si A2 (5 celdas, F5 2/3 = 0.307 → AVISO) cumple el punto 2, el umbral de 0.2 es conservador para la dirección axial;
   - si A1 (10 celdas, 0.153 → OK) no lo cumple, el umbral es demasiado permisivo;
   - la tendencia de A3 da el orden del error en función de 1/N.

**Qué detecta:** el efecto de tener pocas celdas **en la dirección de propagación**; la capa límite de la homogeneización en la cara de
entrada, incluida la sensibilidad a dónde se corta la celda (A5); la interacción de películas sucesivas a través del fluido; y el efecto de
la compresibilidad dentro de la celda (ell/λ).

**Qué no detecta:**
- el tamaño lateral finito de la columna (30 × 50 mm) y la entrada del sonido por los costados y las rendijas entre columnas;
- la orientación o anisotropía (Diseño B);
- los efectos térmicos (ambos lados son adiabáticos);
- el error de la propia aproximación de celda cilíndrica, porque es común a los dos lados;
- los modos de la película que no son axisimétricos.

---

## Diseño B (complemento barato): tubo 3D homogeneizado anisótropo frente a isótropo

**Idea.** Validar el otro supuesto del inventario: en `Tarea_5.py` l. 332 la columna es isótropa, pero la celda es un haz de canales.
Un script nuevo (por ejemplo `p7/tubo_anisotropo.py`) importa `Tarea_5` (el `main` está protegido en l. 648) y cambia solo la forma de la
columna: (ρ0/ρ_g) ∂_e p ∂_e q en la dirección e del eje, con ρ → ∞ en las otras dos. Se compara A con la corrida isótropa de `Tarea_5.py`
en la geometría de 4 columnas, con el eje en e = x, y o z.

**Se compara:** R y A en 100–1000 Hz (100 f), el pico y su frecuencia, para M9 y M6 en las tres orientaciones.

**Malla y memoria:** la del tubo, 11 063 gdl [T], unos 450 MB [M9 entero]. **Tiempo:** unos 45 s por caso (M9 entero, 44.7 s). Con la
caché de celda ya llena (las de `campana/M6` y `M9`), menos. Seis casos: **≈ 5 min**. **Desarrollo:** unas 100–150 líneas, ≈ 1 h.

**Criterio:** el mismo umbral, max|ΔA| ≤ 0.01, pico ±1 %. Si la diferencia anisótropo−isótropo lo supera, los resultados de las 4
columnas dependen de la orientación, y la tesis debe fijarla (o declararla) antes de leer cualquier validación de "pocas celdas" en esa geometría.

**Qué detecta:** el efecto de la entrada lateral y de la orientación en la geometría real del tubo. **Qué no detecta:** nada de "pocas
celdas" (los dos lados están homogeneizados).

---

## Diseño C (descartado por memoria): columna o grupo de celdas resueltas en 3D

**Medido:** un **cuarto** de celda 3D gruesa tiene 181 318 gdl y ocupa 3.7 GB [3D].

Estimaciones, que son una extrapolación:
- La celda JFM a escala 0.05 tiene un anillo de 0.15 mm y una capa viscosa de 70 µm a 1 kHz. Para resolverlas hace falta
  h_pared ≤ 0.07 mm, más fino que el valor por defecto de 0.12 mm, que ya da 4.3 veces los tetraedros de la malla medida.
- Una celda completa tendría entonces del orden de 0.7–1 millón de gdl. Con memoria proporcional a n^(4/3) desde [3D], eso da
  **unos 20–30 GB para una sola celda**.
- Una columna a escala 0.05 tiene 10 × 13 × 22 ≈ 2 860 celdas. Ni con un factor de simetría 4 se acerca: está muchos órdenes de magnitud fuera.

**Conclusión: ningún caso 3D resuelto con más de una celda cabe en 15 GB.** El único que cabe (un cuarto de celda gruesa) no es
informativo para P7: es una celda aislada, que ya cubre la celda 2D, y además es otra geometría. Para estudiar el tamaño lateral finito
haría falta otra máquina, con decenas o cientos de GB, o un método distinto, como la descomposición en dominios o una matriz de
transferencia de celda. Eso queda fuera de este plan.

---

## Recomendación

**Diseño A, en su versión reducida (A2 → A1 → A4 → V0-rígido; ≈ 40 min de cálculo y 2–4 h de desarrollo), seguido del Diseño B
(≈ 5 min y ≈ 1 h).** A es el único que responde P7 tal como está formulado: si el fluido equivalente vale con 5 o 10 celdas en el espesor.
B es barato y separa el supuesto de la orientación, que de otro modo contaminaría cualquier lectura en la geometría de 4 columnas.

**El caso más barato que ya sería informativo es A2:** escala 0.1, 5 celdas, la película de M6, ≈ 3.5 min de cálculo y < 1 GB. Es justo
donde F5 2/3 da AVISO (0.307). Si cumple el criterio, el aviso es conservador en la dirección axial. Requiere el script del Diseño A completo:
no hay atajo, porque el costo está en el desarrollo y no en la corrida. Si se quisiera algo todavía más barato sin código de películas, sería
V0-rígido con N = 5: valida la homogeneización de la celda rígida, pero no dice nada de las películas, que son el objeto de la tesis.
