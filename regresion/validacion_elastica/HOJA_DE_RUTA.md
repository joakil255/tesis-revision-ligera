# Hoja de ruta: validación independiente del camino elástico de `tarea_3`

Rama `validacion-elastica`, creada desde `origin/main` (dd7057a, merge de la PR 27). Todo lo nuevo va en `regresion/validacion_elastica/`. **No se editan** `tarea_3/*.py`, `tarea_4/*.py` ni las referencias.

## Estado (se actualiza tras cada paso)

- [x] 0.1 Rama y este archivo.
- [x] 0.2 Inventario (abajo).
- [x] 0.3 Consulta respondida (2026-11-12). **Decisiones del usuario:** (1) candidatas **A + C ampliada + B**; (2) losa de espesor **d = 0.05 m**; (3) versión de losa como **copia generada por sustituciones de líneas completas** de `tarea3_rapido.py` (mecanismo de `casos_derivados.py`).
- [x] Etapa 1 abierta por el usuario (2026-11-12).
- [x] 1.1 `DERIVACION.md`: convención, ecuaciones fuertes leídas de la forma débil, solución de A (Z = −j √(ρ_s M) cot(k_s d)), identidad discreta exacta de B (P_entrada = P_disipada), comprobaciones de C, supuestos y lo que no cubre. `discriminacion_analitica.py` da la tabla 3.4 (efecto de λ↔μ: máx |dR| 0.021–0.087 con pared rígida; 0.002–0.007 con cavidad, que se descarta).
- [x] 1.2 Derivación y supuestos aprobados por el usuario; Etapa 2 abierta (2026-11-12). Tiempo real Etapa 1: ~30 min (estimado 40).
- [ ] Etapa 2 (estimada ~70 min):
  - [x] 2.1a `referencia_losa.py` (solo numpy) + `prueba_referencia_losa.py`: 12/12 PASAN (sin pérdidas |R|−1 ≤ 3.3e-16; cuarto de onda |R+1| = 3.2e-13; capa delgada orden 4.00; A > 0; `tubo.reflexion` devuelve la R analítica con error ≤ 1.4e-14; E y ν recuperados con 3.3e-16). Sin pytest en el entorno: pruebas como scripts con código de salida.
  - [x] 2.1b `prueba_ley_constitutiva.py` (candidata C): 25 sitios en 5 scripts (lame, conexiones, fórmulas explícitas, sigma), todos PASAN (error ≤ 3.2e-16, tolerancia 1e-14). Control negativo: (a) la línea del error histórico `mu_, lm_ = lame(...)` → FALLA con error relativo 23; (b) sigma intercambiada → FALLA con 1.3. ~10 s, sin FEM.
  - [x] 2.2 `generar_copia.py`: copia de `tarea3_rapido.py` por sustituciones de líneas completas (cada una debe aparecer 1 vez), variantes losa / columnas, `--intercambiar`, `--rigido`; agrega las integrales de B → `balance*.csv`. La variante columnas difiere del script base solo en las 21 líneas sustituidas. `comparar.py`: métricas A, B1, B2, B3.
  - [x] 2.3 Corridas cortas (10 frec., malla 1.0; `etapa2_corrida_corta.log`): losa EPDM 14 s (estimado ~60 s: −77 %), 28 880 DOF, 0.81 GB. Resultados: A máx |dR| = 1.16e-3, máx |dA| = 3.9e-5; B1 = B2 = 1.9e-13; ∫|tr ε|²/∫ε:ε̄ = 1.000 (campo 1D). Control λ↔μ: |dR| = 5.1e-2, |dA| = 8.2e-2, B2 = 0.42 con P_ref/P_ent = 0.5789 = M/M′ (previsto), B1 pasa (5.7e-12, previsto). Control rígido: |dR| = 1.16e-3, |dA| = 9e-12 → **el error de R en la malla 1.0 es de fase del camino aire + micrófonos, no del sólido**. Columnas EPDM (40 144 DOF, 12 s): B1 = B2 = 5.6e-13, ∫|tr ε|²/∫ε:ε̄ = 0.13.
- [x] Etapa 2 cerrada: ~50 min reales frente a ~70 estimados. **Tiempos corregidos** (error > 50 % en la corrida): ~0.6 s por frecuencia + ~8 s de malla y armado → ~70 s por corrida de 100 frecuencias en losa o columnas (no los 2–3 min estimados por volumen).
- [x] Etapa 3 abierta (2026-11-12) con: plan completo (incluye convergencia 1.5/1.0/0.7) y criterio de A sobre dR y dA sin corregir.
- [ ] Etapa 3 (estimada ~60 min; cómputo ~22 min + ~2 min del caso agregado):
  - [x] 3.1 `correr_etapa3.py` (25 casos + 3 de convergencia con λ↔μ agregados para mostrar que el error se estanca; reanudable con HECHO) y `analizar_etapa3.py` (regla de tolerancia (i)–(iii), B con 1e-9, copia de columnas contra la referencia de `tarea3_rapido`). Corridas en `<scratchpad>/etapa3/` (fuera del repo: mallas y PNG pesan); al repo va solo `etapa3_resumen.csv`.
  - [x] 3.2 corridas: 28/28 OK, 15.5 min de cómputo (estimado ~24: −35 %). Losa 100 frec. ~40 s; columnas ~48 s; convergencia 20 frec.: 6 s (×1.5), 15 s (×1.0), 59 s (×0.7). (Para retomar: volver a lanzar el mismo comando; los casos con HECHO se saltan.)
  - [x] 3.3 análisis (`etapa3_analisis.log`, `etapa3_resumen.csv`): salida 1 por la condición (i).
    - A: losa correcta |dR| = 1.16e-3 (los 3 materiales y el control rígido, igual hasta la 3.ª cifra: es error del aire), |dA| ≤ 6.8e-5; con λ↔μ |dR| = 1.95e-2–8.67e-2 y |dA| = 1.17e-2–1.65e-1 (= efecto analítico). Tolerancias (malla 1.5): dR 1.22e-3 (margen 17), dA 1.16e-4 (margen 100). Correctos PASAN, intercambiados FALLAN.
    - Convergencia: con λ↔μ el error se estanca (6.4e-2, 0.101 en las 3 mallas). Correctos: entre ×1.5 y ×1.0 el orden de dR sale 0.11 porque **el error de fase cambia de signo** (control rígido a 1000 Hz: −1.22e-3 → +1.16e-3 rad; malla no estructurada, preasintótica); entre ×1.0 y ×0.7, orden 5.8; entre los extremos ×1.5 → ×0.7, orden 2.8 (dR) y 3.7–4.5 (dA). **La regla (i) tal como se escribió (orden ≥ 2 en cada par consecutivo) FALLA.** → consulta.
    - **Decisión del usuario (2026-11-13): hacer las dos pruebas.** (1) criterio (i-a): orden ≥ 2 entre las mallas extremas 1.5 y 0.7 → PASA (dR 2.79–2.80; dA 3.70–4.46), análisis con salida 0 (commit 531f21d). (2) criterio (i-b): malla 0.5 y orden ≥ 2 en 1.0–0.7 y 0.7–0.5.
  - [x] 3.5 malla 0.5: 5/5 OK en 17 min (estimado ~20: −15 %), 167 412 DOF (estimado 195 000), 5.95 GB (estimado 4–5: +20 %). Criterio (i-b) PASA: orden de |dR| 5.85 (1.0–0.7) y 6.75 (0.7–0.5); de |dA| 6.45–7.50 y 6.61–9.04; error con la malla 0.5: |dR| = 1.5e-5, |dA| ≤ 5.9e-7. Con λ↔μ el error sigue en 6.4e-2 (|dR|) y 0.101 (|dA|). Análisis completo: salida 0, "TODO COMO SE ESPERABA". **Pendiente de explicar (no cambia el veredicto):** el orden observado (~6–7) supera el que espero para P2 (~4 en la fase); no lo investigué.
- [x] Etapa 3 cerrada: ~60 min reales de trabajo (estimado ~60) y 32.5 min de cómputo en total (15.5 + 17).
- [x] Etapa 4 abierta por el usuario (2026-11-13).
  - [x] 4.1 `INFORME.md`: qué se validó, contra qué, tolerancias justificadas, resultados de A, B y C con sus controles negativos, cambios de criterio y qué NO cubre. Pruebas sin FEM repetidas al escribirlo: 12/12 y 25/25 PASAN, los dos controles negativos FALLAN.
  - [x] 4.2 Usuario: script aparte con C + FEM corto. `verificar.sh` + `verificar_fem_corto.py`; sección 11 de `regresion/README.md` (solo agregada, nada existente cambia). Corrida: PASA 3/3 en 69 s (estimado ~45: +53 %, por recompilar las formas en un contenedor nuevo; las corridas siguientes, 12–15 s). Mismos números que la Etapa 2 (determinista).
  - [x] 4.3 Usuario: sí. Párrafo agregado al final de `tarea_3/VARIANTES.md` (sin tocar la tabla ni ningún número).
- [x] **Prompt terminado.** Criterios de aceptación: validación independiente que pasa con tolerancia justificada (A, B, C); el control negativo falla; `git diff` no toca `tarea_3/*.py`, `tarea_4/`, `tarea_5/` ni referencias; `INFORME.md` dice qué no cubre (sec. 5).
    - B: 6/6 correctos PASAN (B1 = B2 ≤ 1.7e-10); 6/6 intercambiados FALLAN B2 (0.42–2.71), también en las 3 columnas 3D; B1 pasa siempre (previsto).
    - La copia de columnas EPDM reproduce la referencia de `tarea3_rapido` con máx |dR| = 0.0 (bit a bit).
- [ ] Etapa 3: corridas, comparación, convergencia, control negativo.

## Entorno y máquina

- Entorno `/tmp/claude-0/mm/envs/fx_desde_yml` recreado con micromamba 2.3.0 (14 s; el contenedor se había reiniciado). `regresion/verificar_entorno.py`: **ENTORNO OK**, hash `9e7c0b9d…4cd0` = lista explícita.
- `nproc` = 4, `free -g` = 15 GB, sin otra carga. Es la misma clase de máquina que la de las referencias (`regresion/README.md` §10 da "~9 min con 4 núcleos"): no ajusto los tiempos de referencia.
- Nota: `tarea_3/tarea3_rapido.py` tiene hoy **631 líneas** (el prompt decía 590). No cambia el plan.

## 0.2 Inventario: qué valida hoy el camino elástico y contra qué

"Camino elástico" = ley constitutiva (`lame()` → λ, μ complejos con `E(1 + jη)`), su conexión con la forma (`fijar_parametros` → `mu_c`, `lm_c` → `sigma(u) = 2 μ ε + λ tr(ε) I`), el ensamblado u–p acoplado (`F_K`, `F_M`, términos de interfaz `p n_s·w` y `−ρ0 ω² (u·n_a) q`) y la extracción de R con dos micrófonos (`comun/tubo.py`).

| Prueba existente | Qué compara | ¿Independiente del código de tarea_3? | ¿Habría detectado λ↔μ? |
| --- | --- | --- | --- |
| `regresion/comparar.py` (referencias de `tarea3_rapido`, `tarea3_diagnostico`, `Tarea_3`, `tarea3_materiales_EPDM`) | el script contra una corrida anterior de sí mismo | No (congela lo que haya) | No: congeló el error |
| `cruzada_rapido_diagnostico.py` | `rapido` contra `diagnostico` (y `materiales_EPDM_3col` contra `rapido`) | Parcial: otra implementación, **misma formulación y mismas fórmulas de λ, μ** transcritas a mano | Sí, solo porque el barrido principal de `diagnostico` tenía λ, μ con nombre explícito; un error común a las dos transcripciones no se ve |
| Verificación impresa de `Tarea_3.py` (l. 422) y `tarea3_diagnostico.py` (l. 376) | línea base de sensibilidad contra barrido principal del mismo script | No (autoconsistencia) | Solo en `diagnostico` (daba 6.6e-5 y se tomó por "condicionamiento") |
| Control de energía η_s = 0 (`tarea3_rapido.py` l. 523–535, también en `materiales`) | A ≈ 0 sin pérdidas | Sí es una ley física, pero | **No**: con η = 0 cualquier par (λ, μ) real da A ≈ 0 |
| Sensibilidad linealizada vs. diferencias finitas (`VALIDAR`) | derivada contra salto | No | No |

**Validación 6b de `tarea_4` (`validacion_biot.py 1d`).** Confirmo la sospecha: **no pasa por ninguna parte del código elástico de `tarea_3`.** Corre `tarea_4/tarea3_biot.py` (script propio, 657 líneas, formulación de Biot u–p poroelástica con sus propias formas `Kmu`, `Klam`, …), con su propia ley constitutiva `biot_coeficientes.marco()` (N = E/(2(1+ν)), λ̂ = K_b − 2N/3) y su propia geometría `GEOMETRIA=capa1d`. Lo único compartido es la idea. Sirve de **plantilla** para la candidata A: ya muestra cómo imponer deslizamiento lateral (u_y = 0 en y = 0, h; u_z = 0 en z = 0, h) y pared rígida (u = 0 en x = x_back) en FEniCSx.

**Hallazgos que condicionan el diseño:**

1. `tarea3_rapido.py` es código a nivel de módulo, sin `if __name__ == '__main__'`: **importarlo ejecuta el barrido entero**. No se puede "importar lo que se pueda" de forma útil. La salida que ya usa el repo es la de `regresion/casos_derivados.py`: una **copia generada** con sustituciones de líneas completas, cada una debe aparecer exactamente una vez (si el script base cambia, la prueba falla en vez de quedar sin efecto). Propongo el mismo mecanismo (no una copia a mano que se desactualice). Requiere sustituir también la línea 46 (`sys.path` hacia `comun/`), como ya advierte `casos_derivados.py`.
2. **El error real no estuvo en `lame()`, sino en quien la llamaba** (`mu_, lm_ = lame(...)`): `lame()` siempre devolvió (λ, μ) correctos. La candidata C tal como está escrita (recuperar E y ν desde la salida de `lame()`) **no lo habría detectado**. Para que sirva, C tiene que probar también la conexión `lame()` → `fijar_parametros` → `mu_c`, `lm_c` → `sigma`.
3. En 1D (candidata A) solo interviene M = λ + 2μ. A detecta el intercambio porque M' = μ + 2λ ≠ M salvo en ν = 0.25 (λ = μ), pero **no** detecta un error que conserve M (p. ej. λ = M, μ = 0) ni nada del corte en 3D. Con los tres materiales: M'/M = 1.73 (EPDM), 1.89 (silicona), 0.67 (corcho).

## 0.3 Candidatas (consulta)

Tiempos de corrida estimados desde `tarea3_rapido` = 64 s / 100 frecuencias / 3 columnas (meta.json). Espesor de losa propuesto d = 0.05 m (= `h_col`): pone la resonancia λ/4 del sólido dentro de 100–1000 Hz (EPDM ≈ 740 Hz, silicona ≈ 620 Hz; con λ↔μ se corre a ≈ 975 y ≈ 850 Hz), lo que hace la prueba más exigente. Su volumen (0.05 × 0.067² = 2.24e-4 m³) es 3.3 veces el de las 3 columnas (6.75e-5 m³), con la misma malla (0.010 m): **~2–3 min por corrida de 100 frecuencias** (estimación por volumen; a medir en 2.3). Con d = 0.015 m (= `w_col`) costaría ~1 min, pero la resonancia queda fuera de banda (≈ 2.5 kHz).

| | Qué prueba | Contra qué | Detecta λ↔μ | Esfuerzo | Corridas |
| --- | --- | --- | --- | --- | --- |
| **A** Losa 1D | ley + ensamblado u–p + acople de interfaz + extracción de R con micrófonos | solución analítica Z = −j √(ρ_s M) cot(k_s d), k_s = ω √(ρ_s/M), R = (Z − ρ0c0)/(Z + ρ0c0) | Sí (vía M) | ~1.5 h (derivación, módulo, copia por sustituciones) | 3 materiales + 3 de control negativo + 1 control de pared rígida (R = 1) ≈ 15–20 min; convergencia (factores 1.5, 1.0, 0.7; 20 frec.) ≈ 15–20 min |
| **B** Balance de potencia | conservación de energía del sistema discreto acoplado: potencia que entrega el pistón ½ Re∫ p v_n* dS = potencia disipada (ω/2) η ∫ (λ\|tr ε\|² + 2μ ε:ε*) dV | ley física, con λ, μ calculados **aparte** desde E y ν (si se usara la `sigma` del código, el intercambio se cancelaría) | Sí, si el reparto volumétrico/desviador de la deformación no coincide; en 1D siempre | ~45 min extra sobre A (mismo armado) | Sin corridas nuevas en la losa; en la geometría de producción (3 columnas) ~1–2 min |
| **C** Unitaria (ampliada) | `lame()` de los 4 scripts (extraída por AST, sin ejecutar el script): recupera E y ν, Im μ > 0 e Im λ > 0 con e^{+jωt}; y la conexión `fijar_parametros` → `mu_c`/`lm_c` (ejecutada con objetos ficticios) → `sigma` (2 μ ε + λ tr ε I) | fórmulas de elasticidad isótropa | **Sí, el error real** (con la ampliación) | ~30 min | segundos, sin FEM |
| **D** E grande | columna casi rígida contra columnas rígidas | no hay modelo de columnas rígidas en el repo (habría que armarlo) | **No**: con E → ∞, λ y μ dejan de importar | ~1 h | ~2 min |

**Recomendación: A + C (ampliada), y B como complemento barato en la geometría de producción.** Razones: A es la única que compara el FEM completo contra una solución que no sale del código; C cubre exactamente el error que pasó y cuesta segundos; B es la única que mira las 3 columnas en 3D, donde actúan λ y μ por separado (A solo ve M). D no prueba lo que se busca.

**Tolerancia de A (cómo se justificará, no se fija ahora):** el error FEM de discretización (P2) se mide con la convergencia (factores de malla 1.5, 1.0, 0.7): la tolerancia será un múltiplo del error observado en la malla de producción, con el orden de convergencia comprobado, y debe quedar al menos 10 veces por debajo de la diferencia que produce el intercambio λ↔μ. El control de pared rígida (u = 0 en todo el sólido → R = 1 exacto) mide aparte el error del camino aire + micrófonos.

## Plan y tiempos (si se eligen A + C + B)

| Etapa | Contenido | Estimación | Acumulado |
| --- | --- | --- | --- |
| 0 | inventario y consulta | ~25 min (real ~35) | 0.5 h |
| 1 | `DERIVACION.md` (A y B), consulta | ~40 min | 1.2 h |
| 2 | `referencia_losa.py` + pruebas (sin pérdidas: \|R\| = 1; capa delgada: Z → impedancia de masa/rigidez); `generar_copia.py` (sustituciones); prueba C; medición de 10 frecuencias | ~70 min | 2.4 h |
| 3 | corridas (~30–40 min de cómputo, en segundo plano; si pasa de 30 min pido aprobación con alternativas), comparación, convergencia, control negativo | ~60 min | 3.4 h |
| 4 | `INFORME.md`, consultas finales | ~30 min | 3.9 h |

Riesgos: (1) la copia por sustituciones puede necesitar tocar más líneas de las previstas (`pin_u` fija el piso z = 0 completo: hay que cambiarlo a deslizamiento); si alguna no se puede sustituir limpiamente, paro y consulto. (2) Si la convergencia no muestra el orden esperado, la tolerancia no se puede justificar: paro y reporto. (3) La rama pedida (`validacion-elastica`) no es la que asigna la sesión (`claude/lucid-knuth-ejcqgo`); si el push a `validacion-elastica` es rechazado, lo informo.

## Notas para la Etapa 2 (copia de losa por sustituciones), detectadas al leer el script

- Geometría: `N_cols = 1`, `w_col = 0.05`, `d_col = h_tube`, `h_col = h_tube`, `gap_x = 0`, `L_air2 = 0`, `y_start = 0` (l. 91–98 y 147).
- `pin_u` (l. 224): quitar el empotramiento del piso (`on_floor`) y fijar u en la pared trasera x ≥ x_b; agregar las condiciones de deslizamiento por componente (como `tarea_4/tarea3_biot.py` l. 254–260).
- `pin_p` (l. 234) usa desigualdades estrictas en y, z: con la losa tocando las paredes, los DOF de p en las caras laterales del sólido quedarían libres y sin ecuación (matriz singular). Hay que sustituirlo por "x > x_f + tol".
- La detección de volúmenes sólidos (`zmax <= h_col + 1e-4`) funciona con `h_col = h_tube`.
- l. 46 (`sys.path` → `comun/`): apuntar a la raíz del repo desde la carpeta de la copia.
- Cada sustitución debe aparecer exactamente una vez en el script base; si no, la generación falla.
