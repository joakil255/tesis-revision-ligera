# Hoja de ruta: ejecución del plan P7 (2026-11-14)

Objetivo: ejecutar `PLAN_P7.md` (Diseño A reducido + Diseño B) y escribir `p7/RESULTADOS_P7.md` con la evaluación frente al criterio de la
sección 4 del plan. Los umbrales de esa sección están aprobados (D2) y **no se cambian** después de ver resultados.

Rama: `ejecutar-p7`, creada desde `origin/main` en `1fa6b9d` (merge de plan-p7). Sin merge ni force push.

## Estado del entorno (Etapa 0, medido)
- `nproc` = 4, `free -g` = 15 GB total, 15 GB libres. Es la misma clase de máquina que la de las referencias: los tiempos de referencia se
  usan sin ajuste.
- El entorno de regresión no existía (vive en `/tmp`). Se recreó con el procedimiento de `regresion/README.md` §10: micromamba 2.3.0 de
  `conda.anaconda.org/conda-forge` en `/tmp/claude-0/mm/bin` y `micromamba create -y -p /tmp/claude-0/mm/envs/fx_desde_yml -f
  regresion/entorno_explicito.txt` (15.7 s). `regresion/verificar_entorno.py`: **ENTORNO OK**, 244 paquetes, hash `9e7c0b9d…2a4cd0`.
- Python de trabajo: `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python` (si el contenedor se reinicia, repetir los dos comandos de arriba).

## Lista aprobada de archivos (solo se agregan estos)
`p7/canal_resuelto.py`, `p7/tubo_anisotropo.py`, `p7/comparar_p7.py`, `p7/corridas/<caso>/` (cada una con su copia de
`campana/M6/cache` o `campana/M9/cache`) y los `.md` de `p7/`. No se edita ningún `tarea_5/*.py`, ni `resultados_fase2`, ni referencias.

## Lo leído (para no releer)
- `PLAN_P7.md` §3–6 (l. 57–146). Casos A: A2 (escala 0.1, `elastomero_20um`, T = 0.01 N/m, N = 5, ≈ 3.5 min), A1 (escala 0.05,
  `elastomero_10um`, T = 0, N = 10, ≈ 12 min), A4 (A2 con malla 0.5, 50 f, ≈ 7 min), V0-rígido (A1 con películas rígidas, N = 10 y 20,
  ≈ 4 + 13 min). Frecuencias: 100 entre 100 y 1000 Hz + zoom de 0.5 Hz (330–400 Hz en A2; 560–700 Hz en A1). Modelo: tramo de aire de
  radio r0 y ≈ 5 mm, N celdas, fondo rígido, onda plana; Zs = ⟨p⟩/⟨v_z⟩ en un plano del aire. Lado homogeneizado: TMM con
  `pe.crear_fluido('conectada', 'celda', …)` y la caché copiada.
- Criterio (§4): (i) max|A_A4 − A_A2| ≤ 1e-3; (ii) sin pérdidas (η × 1e-3, sin película): A < 1e-3; (iii) V0-rígido: el error frente a la
  TMM baja de N = 10 a N = 20. Homogeneización: max|A_res − A_hom| ≤ 0.01 fuera del pico; |Δf_pico| ≤ 1 %; |ΔA_pico| ≤ 0.03.
  Lectura de F5 2/3 con A2 y A1. Diseño B: mismos umbrales para |A_aniso,x − A_iso|.
- Riesgos (§6): errores de código confundidos con homogeneización; N películas → 1 + N·N_modos lados derechos y sistema modal denso
  (con T > 0, S no diagonal, por bloques); compresibilidad (sin presión fijada: vigilar singularidad a baja frecuencia); corte de la celda
  en la cara de entrada (documentar); tiempos con factor 2; tablas de celda no bit a bit (copia fija); contexto.
- `INVENTARIO_P7.md` (c): reutilizar `permeo_geometria.tubo_coaxial` (l. 133–165) y `jfm_tubos_coaxiales` (l. 170–173), la forma débil
  de `permeo_celda.py` (l. 4–22, clase `CeldaPermeo` l. 55), `permeo_modos_pelicula.Pelicula`; costo de celda M9: 5 235 gdl, 0.069 s por
  frecuencia (8 modos), 448 MB.
- `permeo_geometria.tubo_coaxial`: vértices V0–V9 de la celda {0 ≤ r ≤ r0, 0 ≤ z ≤ t0} menos el anillo {rc ≤ r ≤ rc+w, 0 ≤ z ≤ tc};
  película en z = 0 y z = t0 para r ≤ rc (es la misma película, por periodicidad: Γp = π rc² es el área de **una**); el anillo apoya en
  z = 0; JFM en mm: r0 = 23, rc = 17, tc = 20, w = 3, t0 = 30 (× escala; el espesor de película no escala).
- `permeo_celda.py`: métodos `_ensamblar` (l. 81), `_restricciones` (l. 117, periodicidad por matriz T), `_g_modo` (l. 174),
  `termico` (l. 183), `resolver` (l. 227). Se leerán por rangos en la Etapa 1.

## Etapas, pasos y tiempos
Estimaciones: Etapa 0 y 4 del prompt; desarrollo de la Etapa 1 sin medición previa (base: tamaño de `permeo_celda.py`); cálculo, de
`PLAN_P7.md` §3 (escalado de M9, factor 2 de incertidumbre).

| Etapa | Paso | Qué | Estimación | Real | Estado |
|---|---|---|---|---|---|
| 0 | 0.1 | Rama, entorno, nproc/free, lectura por rangos, esta hoja de ruta | ~15 min | ~12 min | hecho |
| 1 | 1.1 | `canal_resuelto.py`: malla de N celdas apiladas (vértices de `tubo_coaxial`, sin periodicidad) + tramo de aire; prueba de mallado | ~40 min dev + < 2 min | ~30 min + 1.6 s | hecho |
| 1 | 1.2 | Stokes compresible adiabático + N películas por superposición modal; prueba N = 1, 5 frecuencias | ~1–2 h dev + < 2 min | ~30 min + 15 s | hecho |
| 1 | 1.3 | Control (ii) sin pérdidas: A < 1e-3 | ~15 min | ~5 min + 6 s | hecho: PASA |
| 1 | 1.4 | Control (iii) V0-rígido N = 10 y 20 frente a la TMM de la celda rígida (**aviso antes: ≈ 17 min**) | ~20 min dev + ≈ 17 min (recalibrado: ≈ 3 min) | ~25 min + 2 min 58 s | hecho: PASA |
| 2 | 2.1 | A2 + `comparar_p7.py` (TMM) | ~30 min dev + ≈ 3.5 min | ~20 min + 10.7 min (2.3 min perdidos por duplicados) | hecho: criterio 2 PASA |
| 2 | 2.2 | A4: control (i) | ≈ 7 min (recalibrado ≈ 10) | 4.2 min + 1.3 min (A2 en 50 f) | hecho: PASA |
| 2 | 2.3 | A1 y comparación (recalibrado con A2) | ≈ 12 min (recalibrado ≈ 8.5) | 3.7 + 5.6 min | hecho: criterio 2 PASA |
| 3 | 3.1 | `tubo_anisotropo.py`; con la forma isótropa reproduce `Tarea_5` (< 1e-10) | ~1 h dev + ≈ 1 min | ~20 min + 1.4 min | hecho: PASA (≤ 3e-11) |
| 3 | 3.2 | M6 y M9 con flujo solo en x frente a la isótropa | ≈ 2 min (+ zoom ≈ 5 min) | 1.3 min + 5.4 min (zoom) | hecho: criterio 4 NO PASA |
| 4 | 4.1 | `RESULTADOS_P7.md` y propuesta de texto para `RESULTADOS.md` §7 (editarlo se consulta) | ~30 min | ~20 min | hecho |

Totales aproximados: Etapa 0 ≈ 15 min; Etapa 1 ≈ 2.5–4.5 h; Etapa 2 ≈ 1 h; Etapa 3 ≈ 1 h; Etapa 4 ≈ 30 min. **Prompt ≈ 5–7 h**, de las
cuales ≈ 42 min son cálculo. Contexto: como dice el plan, probablemente 2 sesiones (traspaso al cerrar la Etapa 1).

Cada paso = un commit. Al cerrar cada etapa: push, informe y espera de confirmación. Corridas de más de 1 min: en segundo plano
(`nohup setsid`), con log en `p7/corridas/<caso>/` y reanudables (una frecuencia por fila en el CSV; al relanzar se saltan las hechas).

## Decisiones (antes de la Etapa 1; todas resueltas el 2026-11-14)
- ~~E1~~ resuelta: el push a `ejecutar-p7` fue aceptado. (El prompt pide `ejecutar-p7`; el entorno de la sesión tiene asignada `claude/peaceful-davinci-aupx12`. Uso
  `ejecutar-p7` (lo pediste explícitamente). Queda en `ejecutar-p7`.)
- ~~E2~~ resuelta (usuario: película en la cara). Dónde van las películas del canal (riesgo 4).** Recomiendo: N películas en z = k·t0 (k = 0…N−1), la primera en la cara de entrada,
  y el fondo rígido en z = N·t0 (donde apoyaría el anillo de la celda N+1). Así el canal es exactamente N celdas periódicas cortadas en la
  película, y la capa TMM tiene espesor N·t0 desde la cara. Alternativa: cortar en el plano medio de la celda (película en el interior);
  la sensibilidad a esta elección es el caso A5 de la versión completa, fuera del alcance reducido.
- ~~E3~~ resuelta (usuario: celda abierta). Control (ii) "sin película".** Lo interpreto como la geometría con `cierre='abierto'` (el fluido pasa por r ≤ rc, sin película)
  y η × 1e-3; con fondo rígido y sin pérdidas, A debe ser ≈ 0.
- ~~E4~~ resuelta (usuario: fluido rígido en p7 si hace falta). Control (iii) "celda rígida".** Películas rígidas = `cierre='rigido'` en el canal; el lado TMM usa la celda con el mismo cierre.
  Si `pe.crear_fluido` no admite ese cierre sin editar `permeo_*.py`, armo el fluido rígido en `comparar_p7.py` con `CeldaPermeo` (sin
  película) y lo informo antes de seguir.

## Registro
- 2026-11-14, Etapa 0: main actualizado (`1fa6b9d`), rama `ejecutar-p7`, entorno recreado y verificado (OK), máquina 4 CPU / 15 GB.
- 2026-11-14: E2, E3 y E4 resueltas por el usuario con la opción recomendada. Falta su confirmación para abrir la Etapa 1.
- Paso 1.1 (hecho): `canal_resuelto.py` (mallas, uniones y restricciones; la resolución ya está escrita y se prueba en 1.2). Diseño: el aire
  y las N celdas son mallas aparte; las celdas son copias de UNA malla de `pg.jfm_tubos_coaxiales` (la periodicidad z de gmsh da nodos
  iguales arriba y abajo) y el aire se mallea con los nodos de la cara z = 0 de la celda impuestos (segmentos de un elemento). Se unen con
  una matriz T: v y p continuos en la zona abierta; en las películas v = phi_n N a los dos lados y p independiente (salto de presión).
  Aire: pistón v = (0, 1) en z = -L (L = 5 mm), r = r0 deslizante, eje v_r = 0. Prueba (`corridas/prueba_malla/*.log`): escala 0.05,
  N = 1 → 7 264 gdl reducidos, 1.6 s; N = 10 → 54 388 gdl reducidos (plan: ≈ 55 000), 1.3 s; volumen de la celda en la malla = geometría
  (5.360342e-09 m^3); la malla de celda generada es idéntica byte a byte (`cmp`) a `campana/M9/cache/mal_conectada__jfm_e0.05_m1.msh`.
- Paso 1.2 (hecho): resolución con superposición modal de N películas (Z = X^H A X con la matriz completa, incluida la compresibilidad
  -j w beta Mp). Control interno nuevo: balance de energía con la reacción consistente del pistón, Re(g_in^H A x) = eta x^H K x + D_p
  (identidad exacta del sistema discreto) -> `err_energia` <= 1.9e-11 (N = 1), 6.2e-12 (N = 5), 1.1e-12 (N = 10); residuo <= 1.1e-10.
  `A_res` (con <p>, como dice el plan) y `A_reaccion` (con la reacción) difieren < 8e-7 en N = 1. Tiempo: 0.07–0.1 s/f (N = 1),
  0.64 s/f (N = 5), 2.1 s/f (N = 10, 81 lados derechos) -> A1 (381 f) ≈ 13 min (plan: 12). Diagnóstico, NO es un criterio
  (`corridas/prueba_N1/diagnostico_tmm.log`, escala 0.05, elastomero_10um, 5 f): |A_res − A_TMM|/A_TMM ≈ 140 % (N = 1), 23 % (N = 5),
  11 % (N = 10): baja como 1/N, coherente con un efecto de cara de entrada de tamaño fijo; la forma en f coincide.
- Paso 1.3 (hecho), **control (ii) PASA**: caso `C2_sinperdidas` (escala 0.05, N = 10, `cierre='abierto'`, eta x 1e-3, 10 f entre 100
  y 1000 Hz; `corridas/C2_sinperdidas/`): **max A = 4.44e-5** (a 1000 Hz; umbral < 1e-3); A > 0 en todas las f (no se crea energía);
  err_energia <= 1.5e-10; 48 583 gdl reducidos; 0.47 s/f (1 lado derecho); 5.9 s en total.
- Decisión del usuario (2026-11-14, antes de correr): en el control (iii) decide el error **relativo** max_f |A_res − A_TMM|/A_TMM sobre las
  100 f; el absoluto se informa y no decide.
- Paso 1.4 (hecho), **control (iii) PASA** (`corridas/V0_N10/`, `corridas/V0_N20/`, `comparacion.log` y `resumen_*.json`; películas
  rígidas, escala 0.05, TMM con `crear_fluido(..., cierre='rigido')` y la caché copiada de `campana/M9/cache`):
  | N | max\|ΔA\|/A_TMM | max\|ΔA\| (informativo) | err_energia máx | gdl reducidos | tiempo | memoria pico |
  |---|---|---|---|---|---|---|
  | 10 | **0.1257** (1000 Hz) | 0.0122 (1000 Hz) | 1.2e-11 | 54 388 | 55.9 s | 645 MB |
  | 20 | **0.0562** (290.9 Hz) | 0.0259 (990.9 Hz) | 9.2e-12 | ≈ 109 000 | 122 s | 1 039 MB |
  El error relativo baja un factor 2.24 al duplicar N (≈ 1/N, como el diagnóstico de 1.2). El absoluto **sube** (A crece con el espesor
  y el efecto de cara tiene tamaño fijo): ya con N = 10 rígido vale 0.0122, por encima del 0.01 del criterio 2. Es una señal de que el
  criterio 2 puede no cumplirse en A1/A2 por el efecto de la cara de entrada; los umbrales no se cambian (se consultará si hace falta).
  Tiempos: 2 min 58 s frente a ≈ 3 min recalibrados (plan: 17 min, error > 50 %: el plan suponía 81 lados derechos también en V0).
  Primer intento fallido sin cálculo: el lanzador usaba `/usr/bin/time`, que no existe en el contenedor; se cambió por `time` de bash.
- **Etapa 1 cerrada**: controles (ii) y (iii) PASAN. El control (i) es A4 frente a A2 (Etapa 2).
- **Etapa 2** abierta (2026-11-14). Decisiones del usuario tras ver A2 (antes de evaluar el pico): (a) banda del pico por regla fija,
  [f_g − 35, f_g + 35] Hz redondeada a 0.5 Hz, f_g = máximo local de A_res en la rejilla gruesa (`comparar_p7.banda_pico`): el zoom del
  plan (330–400 Hz, del tubo M6) dejaba el máximo del canal en el borde; (b) los umbrales aprobados (absolutos) se evalúan tal cual y el
  error relativo se informa como dato, con la advertencia de que con A ≤ 0.03 el criterio absoluto es poco exigente.
- Paso 2.1 (hecho), **A2** (`corridas/A2/`; escala 0.1, elastomero_20um, T = 0.01, N = 5, 315 f: 100 gruesas + 292–400 Hz cada 0.5 Hz):
  59 253 gdl reducidos, 1.55 s/f, 959 MB, err_energia <= 9.4e-12. f_g = 327.27 Hz -> banda 292–362.5 Hz (rejilla completa).
  | Criterio 2 | Valor | Umbral | Veredicto |
  |---|---|---|---|
  | max\|A_res − A_hom\| fuera de la banda | 5.52e-3 (1000 Hz) | ≤ 0.01 | PASA |
  | \|Δf_pico\|/f_pico | 1.28e-3 (res 328.28 Hz, hom 328.70 Hz) | ≤ 0.01 | PASA |
  | \|ΔA_pico\| | 1.87e-3 (res 0.0079, hom 0.0061) | ≤ 0.03 | PASA |
  Informativo: max\|ΔA\|/A_hom = 0.282 fuera de la banda y 0.313 dentro; A_res > A_hom en toda la banda (A_res máx 0.027 a 1000 Hz).
  Tiempo: 6.2 min (240 f) + 4.5 min (complemento), frente a ≈ 3.5 min del plan (> 50 %: a escala 0.1 la celda tiene 12 540 gdl, el doble
  que a 0.05). Fallo corregido: la reanudación comparaba round(f, 9) con el CSV de 9 cifras significativas y repitió 90 f gruesas; las
  repetidas coincidían a 1e-11 (cálculo determinista) y se quitaron del CSV; ahora se compara con tolerancia 1e-6 Hz.
  Estimaciones recalibradas: A4 ≈ 10 min (malla 0.5 ≈ 4 veces los gdl, 50 f); A1 ≈ 3.5 min (100 gruesas) + ≈ 5 min (141 f de zoom).
- Paso 2.2 (hecho), **control (i) PASA**: A4 (A2 con malla de celda 0.5; 153 697 gdl reducidos, 50 f, 4 min 10 s, 1.93 GB) frente a A2.
  A4 y A2 solo compartían 100 y 1000 Hz (linspace de 50 y de 100 puntos); por decisión del usuario se calculó A2 también en las 50 f de
  A4 en una carpeta aparte (`corridas/A2_rejillaA4/`, 1 min 20 s), para no alterar el CSV de A2. Resultado
  (`corridas/A4/control_i.log`, `control_i_A4.json`): **max|ΔA| = 5.49e-6** a 1000 Hz en 50 f comunes (umbral ≤ 1e-3). A2 recalculado
  en 100 y 1000 Hz coincide exactamente (0.0) con la corrida original. Nota de orden: el control (i) terminó después de las
  comparaciones A2 y A1; en `RESULTADOS_P7.md` los tres controles se informan antes que cualquier comparación.
- Paso 2.3 (hecho), **A1** (`corridas/A1/`; escala 0.05, elastomero_10um, T = 0, N = 10, 242 f): f_g = 545.45 Hz -> banda 510–580.5 Hz
  (rejilla completa; el plan decía 560–700 Hz). err_energia <= 1.2e-11.
  | Criterio 2 | Valor | Umbral | Veredicto |
  |---|---|---|---|
  | max\|A_res − A_hom\| fuera de la banda | 5.94e-3 (1000 Hz) | ≤ 0.01 | PASA |
  | \|Δf_pico\|/f_pico | 3.66e-4 (res 543.00 Hz, hom 542.80 Hz) | ≤ 0.01 | PASA |
  | \|ΔA_pico\| | 3.66e-3 (res 0.0320, hom 0.0284) | ≤ 0.03 | PASA |
  Informativo: max\|ΔA\|/A_hom = 0.128 fuera y 0.129 dentro (A2: 0.28 y 0.31): baja al pasar de 5 a 10 celdas; A_res > A_hom siempre.
- **Etapa 2 cerrada** (2026-11-14). Tiempo real ≈ 45 min (cálculo ≈ 26 min) frente a ≈ 30 min estimados (≈ 18 min de cálculo).
- **Etapa 3** (2026-11-14). Paso 3.1 (hecho): `tubo_anisotropo.py` importa `Tarea_5` y reemplaza solo `mats[2]` ('KpP') por
  (rho0/rho_g) dp/dx dq/dx en la columna (D3: x, a lo largo de la onda); ||Kp_iso||_F = 0.9831, ||Kp_x||_F = 0.2732. Comprobación
  (`corridas/comparacion_B.log`): `--forma iso` frente a `campana/M6/corrida` y `campana/M9/corrida`: max|Δ| en R_Re, R_Im y A
  **≤ 3e-11** (< 1e-10): **PASA**. (No es 0 porque la caché se relee del CSV con 13 cifras; campana usó los valores en memoria.)
  11 063 gdl de presión; 32–52 s por corrida.
- Decisión del usuario: zoom de 0.5 Hz en la banda del pico de la regla (M6 319.5–390 Hz, M9 610–680.5 Hz, 142 f, `FREQ_RANGO`), en
  carpetas nuevas `corridas/B_*_zoom/` (las de 100 f no se tocan), porque con 100 f el pico se medía con paso de 9.1 Hz.
- Paso 3.2 (hecho), **criterio 4** (x frente a isótropa, 100 f + zoom = 242 f; `corridas/comparacion_B_zoom.log`,
  `B_*_x_zoom/comparacion_x_vs_iso_con_zoom.json`):
  | Caso | max\|ΔA\| fuera (≤ 0.01) | \|Δf_pico\|/f (≤ 0.01) | \|ΔA_pico\| (≤ 0.03) | max\|ΔA\| en la banda (informativo) |
  |---|---|---|---|---|
  | M6 | 1.70e-3 PASA | 2.24e-3 PASA (358.3 → 359.1 Hz) | **0.042 NO PASA** (0.893 → 0.935) | 0.098 (360.5 Hz) |
  | M9 | **0.0216 NO PASA** (609.1 Hz, junto al borde de la banda) | 9.50e-4 PASA (650.2 → 650.8 Hz) | **0.047 NO PASA** (0.947 → 0.900) | 0.128 (667 Hz) |
  Con solo 100 f (sin zoom) el pico isótropo de M6 parecía 0.687; el zoom muestra que es 0.893: el pico es más agudo que la rejilla.
  Lectura (PLAN_P7.md §4.4): el supuesto isótropo NO es inocuo en esta geometría cerca del pico; rehacer las corridas de 4 columnas con
  la forma anisótropa es una decisión aparte (no se toma aquí).
- **Etapa 3 cerrada**. Tiempo real ≈ 40 min (cálculo 6.7 min) frente a ≈ 1 h estimada.
- **Etapa 4** (2026-11-14), paso 4.1 (hecho): `p7/RESULTADOS_P7.md` con los controles primero, los criterios 2–4, qué detecta y qué no,
  las decisiones, la propuesta de texto para `RESULTADOS.md` §7 (no aplicada; pendiente de decisión del usuario) y los archivos. Cada
  número se comprobó contra los JSON y CSV de `corridas/`. Tiempo total del prompt ≈ 4 h 10 min (≈ 37 min de cálculo) frente a ≈ 5–7 h
  estimadas.
