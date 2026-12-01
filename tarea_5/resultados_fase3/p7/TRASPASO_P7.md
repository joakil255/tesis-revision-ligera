# Traspaso de la ejecución de P7 (2026-11-14, al cerrar la Etapa 2)

Estado: Etapas 0, 1 y 2 cerradas en la rama `ejecutar-p7`. Faltan la Etapa 3 (Diseño B) y la Etapa 4 (`RESULTADOS_P7.md`).
Todo lo hecho, con valores, tiempos y decisiones, está en `p7/HOJA_DE_RUTA_EJECUCION_P7.md` (leerla entera: es corta y es la fuente).

## Prompt para pegar en la sesión nueva

> Mismas REGLAS DE TRABAJO del prompt anterior (idioma, método por etapas, informe por paso, manejo de tiempo y de contexto, cuándo
> consultarme, seguridad de datos y verificación). Sigue la ejecución de P7 en la rama `ejecutar-p7` (no crees otra; sin merge ni force push).
> Lee primero `tarea_5/resultados_fase3/p7/HOJA_DE_RUTA_EJECUCION_P7.md` y `p7/TRASPASO_P7.md`; luego `PLAN_P7.md` §3.2 y §4 (criterio 4).
> Recrea el entorno si `/tmp/claude-0/mm/envs/fx_desde_yml` no existe (comandos en la hoja de ruta, ≈ 20 s) y comprueba con
> `regresion/verificar_entorno.py`.
>
> ETAPA 3. Diseño B (≈ 1 h de desarrollo + ≈ 2 min de cálculo). Orientación D3: canales en x, a lo largo de la onda.
>  3.1 `p7/tubo_anisotropo.py`: importa `Tarea_5` (main protegido, l. 648) y cambia SOLO la forma de la columna homogeneizada a
>      (ρ0/ρ_g) ∂x p ∂x q (flujo solo en x; ρ → ∞ en y, z). Comprobación obligatoria: con la forma isótropa reproduce `Tarea_5.py`
>      (diferencia < 1e-10 en R y A) en M6 y M9. Lee `Tarea_5.py` por rangos (grep primero: 649 líneas).
>  3.2 M6 y M9 (variables de entorno en `campana/M6/corrida.log` y `campana/M9/corrida.log`, l. 1–2; caché copiada de
>      `campana/M6/cache` y `campana/M9/cache` a `p7/corridas/B_M6/cache` y `p7/corridas/B_M9/cache`) con flujo solo en x frente a la
>      corrida isótropa; mismos umbrales del criterio 2 (|ΔA| ≤ 0.01 fuera del pico, |Δf_pico| ≤ 1 %, |ΔA_pico| ≤ 0.03).
> ETAPA 4. `p7/RESULTADOS_P7.md`: primero los controles (i), (ii) y (iii) con su valor; después las tablas del criterio 2 (A2, A1) y del 4
>  (B), con PASA/NO PASA; la lectura de F5 2/3 (criterio 3); qué detecta y qué no; las decisiones tomadas; y una propuesta de texto para
>  `RESULTADOS.md` §7 (editar `RESULTADOS.md` es una decisión mayor: preguntar). Cada número tiene que salir de un archivo de `p7/corridas/`.
> Lista aprobada: solo se agregan `p7/tubo_anisotropo.py`, `p7/corridas/<caso>/` y `.md` de `p7/` (además de lo ya hecho). No se edita
> ningún `tarea_5/*.py`, ni `resultados_fase2`, ni referencias.

## Resumen de resultados hasta ahora (valores en la hoja de ruta y en `p7/corridas/`)
| Qué | Valor | Umbral | Veredicto | Archivo |
|---|---|---|---|---|
| Control (i): A4 (malla 0.5) frente a A2, 50 f | max\|ΔA\| = 5.49e-6 | ≤ 1e-3 | PASA | `corridas/A4/control_i_A4.json` |
| Control (ii): sin pérdidas, celda abierta, N = 10 | max A = 4.44e-5 | < 1e-3 | PASA | `corridas/C2_sinperdidas/` |
| Control (iii): rígido, error relativo N = 10 → 20 | 0.1257 → 0.0562 | baja | PASA | `corridas/V0_N10/`, `V0_N20/resumen_*.json` |
| A2 (5 celdas, escala 0.1): max\|ΔA\| fuera / \|Δf\|/f / \|ΔA_pico\| | 5.52e-3 / 1.28e-3 / 1.87e-3 | 0.01 / 0.01 / 0.03 | PASA | `corridas/A2/resumen_A2.json` |
| A1 (10 celdas, escala 0.05): ídem | 5.94e-3 / 3.66e-4 / 3.66e-3 | 0.01 / 0.01 / 0.03 | PASA | `corridas/A1/resumen_A1.json` |
| Informativo: error relativo max\|ΔA\|/A_hom | A2 0.28–0.31; A1 0.13 | — | (advertencia: A ≤ 0.06, umbral absoluto poco exigente) | ídem |

Decisiones del usuario en esta ejecución: E1 rama `ejecutar-p7`; E2 película en la cara de entrada; E3 control (ii) con celda abierta;
E4 rígido con `crear_fluido(cierre='rigido')`; métrica relativa en (iii); banda del pico por regla [f_g ± 35 Hz]; umbrales absolutos +
relativo informativo con advertencia; control (i) con A2 calculado en las 50 f de A4.

Para el criterio 3 (lectura de F5 2/3): A2 tiene 5 celdas (F5 2/3 en AVISO en el tubo, 0.307) y cumple el criterio 2; A1 (10 celdas,
0.153, OK) también. Según `PLAN_P7.md` §4.3, eso apunta a que el umbral 0.2 es conservador en la dirección axial, con la advertencia sobre la
baja absorción del canal (A ≤ 0.06) y el error relativo de 13–31 %.
