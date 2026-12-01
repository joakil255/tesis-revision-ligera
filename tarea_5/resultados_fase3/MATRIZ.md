# Etapa 2: matriz de corridas y presupuesto (2026-11-13)

**APROBADA por el usuario: V1 completa (8 casos, 100 f, con validaciones) + zoom de 200–320 Hz/61 f para M1–M3.** Total ≈ 57–82 min de cálculo.
Casos de zoom: Z1, Z2 y Z3 = M1, M2 y M3 con `FREQ_RANGO=200,320,61 NOVAL=1`, cada uno con su propia caché vacía. Van en la Etapa 4,
después de M1–M4.
**Agregado aprobado tras la Etapa 3:** Z6 y Z7 = M6 y M7 con `FREQ_RANGO=300,420,61 NOVAL=1` (pico del elastómero submuestreado), ≈ 30 s cada uno, al final.
**Agregado aprobado tras el bloque M1–M4:** ZM2 = M2 con `FREQ_RANGO=860,920,31 NOVAL=1` y ZM4 = M4 con `FREQ_RANGO=800,860,31 NOVAL=1` (picos de M2 y M4 en una sola frecuencia de la rejilla de 100 f y fuera de los zooms), ≈ 2.5 min, después de Z7.

Pregunta de la campaña (consulta 0.4): **(d) reducida** = morfologías + escala + celda WM, con eta_p = 0 y un caso con eta_p = 0.1.
Base de los tiempos: `calibracion/TIEMPOS.md`, medido en esta máquina (4 CPU, 15 GB, sin otra carga). El error esperado es de ±30 %.

## Variables comunes
`NO_SHOW=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1`. Rejilla por defecto, sin `FREQ_RANGO`: `linspace(100, 1000, 100)`, la misma que la conectada
de `resultados_fase2/`, para comparar sin diferencias de muestreo. Con validaciones, es decir sin `NOVAL`: F1 (control de energía), F3
(3 cierres; se omite en cerrada), F4 (pasividad), F5 (avisos) y la banda de sensibilidad. Cada caso corre en su propia carpeta nueva,
`resultados_fase3/campana/<caso>/corrida`, con `PERMEO_CACHE` nuevo y vacío en `resultados_fase3/campana/<caso>/cache`.

**Uso de caché:** ningún caso puede reutilizar una tabla existente. La clave de la caché incluye morfología, cierre, celda, película, T, eta_p,
malla y escala, y todas son distintas de las tablas de `resultados_fase2/` y de las de la calibración, que tienen 19 f: solo coincidirían
las frecuencias 100 y 1000 Hz, ahorro despreciable. Por eso cada caso empieza con caché vacía y la deja escrita, con la tabla que usó, para
la Etapa 5.

## Matriz (variante V1, recomendada)
| # | Caso | Variables propias | Bloque | Pregunta | Tiempo estimado | Acumulado |
|---|---|---|---|---|---|---|
| M5 | escala 0.1, jfm_pei | `PERMEO_ESCALA=0.1` | Etapa 3 | (b) | 1.5–3 min | 3 min |
| M6 | escala 0.1, mejor candidato del diseño | `PERMEO_ESCALA=0.1 PELICULA=elastomero_20um PERMEO_T=0.01` | Etapa 3 | (b) | 2–3 min | 6 min |
| M8 | M6 con malla de celda fina (convergencia) | M6 + `PERMEO_MALLA_CELDA=0.5` | Etapa 3 | (b), validez | 3–6 min | 12 min |
| M7 | M6 con pérdida en la película | M6 + `PERMEO_ETA_P=0.1` ([SUPUESTO]) | Etapa 3 | (b) + eta_p | 2–3 min | 15 min |
| M1 | cerrada, jfm, jfm_pei, escala 1 | `PERMEO_MORF=cerrada` | Etapa 4 | (a) | 3–5 min | 20 min |
| M2 | dead_end, ídem | `PERMEO_MORF=dead_end` | Etapa 4 | (a) | 12–17 min | 37 min |
| M3 | mixta, ídem | `PERMEO_MORF=mixta` | Etapa 4 | (a) | 13–18 min | 55 min |
| M4 | conectada, celda WM, su película de paper | `MATERIAL=permeo_wm PELICULA=wm_polimida` | Etapa 4 | WM | 12–17 min | **≈ 72 min** |

Referencia sin correr: la escala 1 con jfm_pei, que es la conectada de `resultados_fase2/` (100 f, con validaciones), y el barrido de eta_p
(`permeo_perdida_barrido.*`). Se citan; no se repiten.

M8 se agrega a la elección de 0.4 porque a escala 0.1 la celda tiene 11 201 grados de libertad y no hay ninguna prueba de convergencia
de malla a esa escala (la de D7 es a escala 1). Sin M8, los resultados a escala 0.1 quedarían [SUPUESTO] en cuanto a malla.

Orden: el bloque de la Etapa 3 primero (≈ 15 min, barato, y responde (b)), después la Etapa 4 (≈ 55 min). Las corridas van en serie, nunca
dos a la vez, y con un lanzador reanudable. Su nombre, por ejemplo `resultados_fase3/campana.py`, se confirma en la Etapa 4. El bloque
de la Etapa 3 también lo corre ese lanzador; si se prefiere no tenerlo antes de la Etapa 4, se usa `calibracion/calib.py` con otra carpeta
base, y eso necesita tu visto bueno.

## Variantes de presupuesto
| Variante | Qué cambia | Cálculo | Validaciones disponibles | Consecuencia |
|---|---|---|---|---|
| **V1 completa (recomendada)** | la tabla de arriba, 8 casos, 100 f, con validaciones | **≈ 50–75 min** (> 30 min: pide aprobación explícita) | F1, F3, F4, F5 y sensibilidad en todos | cada conclusión puede citar F1/F3; comparable 1 a 1 con la conectada de fase 2 |
| V2 sin F1/F3 | los mismos 8 casos con `NOVAL=1` | ≈ 20 min | solo F4 y F5 | no se puede afirmar que el efecto de la película sea significativo frente a la celda rígida (eso lo dice F3) ni que la energía cierre (F1); conclusiones de morfología limitadas a "qué da el modelo" |
| V3 un caso por pregunta | M3 mixta (a), M4 WM, M6 y M8 (b), con validaciones | ≈ 30–40 min (en el límite: pide aprobación) | F1, F3, F4, F5 en esos 4 | quedan sin resultado cerrada, dead_end, M5 (jfm_pei a 0.1) y eta_p |

Agregado opcional, en cualquier variante: zoom de 200–320 Hz con 61 f (`FREQ_RANGO=200,320,61 NOVAL=1`) para M1–M3, igual que el zoom de fase 2
de la conectada. Costo ≈ +7 min. Con la rejilla de 9.09 Hz, el pico de jfm_pei a escala 1 queda submuestreado: 0.48 con 100 f frente a 0.97
con 0.25 Hz en fase 2. Sin el zoom, los picos de M1–M3 no se pueden comparar en valor, solo en forma general y en el promedio de banda.

## Riesgos de la matriz
1. Densificación de la celda cerca de una resonancia aguda: puede alargar M2–M4 más allá del +30 %. Si un caso supera el doble de su
   estimación, se avisa y se espera.
2. M4 (WM) con validaciones no está medido como tal: C7, la regresión de WM, es con NOVAL y jfm_pei.
3. M8: si M6 y M8 difieren de forma apreciable en A(f) (criterio a definir con los números en la Etapa 3, por ejemplo > 1 % en A_max o
   > 1 paso de rejilla en f(A_max)), los resultados a escala 0.1 quedan como no convergidos y se consulta antes de seguir.
