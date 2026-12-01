# Variantes de `tarea_3`

Qué hace cada script de esta carpeta y con qué referencia de regresión se compara. La columna **Oficial** la decidió el autor (2026-11-11): `tarea3_rapido.py` es la variante de producción y `tarea3_diagnostico.py`, la verificación lenta; las demás quedan sin rol oficial (en blanco). `eta_s` oficial del EPDM: 0.12. Datos tomados del código y de `regresion/referencias/tarea_3/*/meta.json`. Diferencias medidas en `regresion/logs/limpieza_variantes/`.

## Variantes

Grupos de columnas (nombres exactos y unidades en [`regresion/COLUMNAS.md`](../regresion/COLUMNAS.md)):

- **B** (14): `f [Hz]`, `p_mic1_*`, `p_mic2_*`, `H12_*` (Re, Im, abs), `R_Re`, `R_Im`, `R_abs`, `A`.
- **Z** (4): `Zs_Re`, `Zs_Im`, `zs_Re`, `zs_Im`.
- **S-el** (21): `dR_abs_por_<k>(+1sigma)` y `dA_por_<k>(+1sigma)` para k = `E_s`, `nu_s`, `rho_s`, `eta_s`, `rho0`, `c0`, más los 5 `*_err_std` y las 4 bandas `R_abs_inf/sup` y `A_inf/sup`.
- **S-gr** (25): lo mismo para k = `a`, `phi`, `rho0`, `eta`, `kappa`, `c_p`, `gamma`, `P_0`.
- **FE** (8): `rho_eq_*`, `K_eq_*`, `Zc_*`, `kc_*`.
- **D** (1): `dif_linea_base_sens_vs_principal_R`.

| Script | Propósito | Material (por defecto) | `eta_s` | Columnas que escribe | Referencia de regresión | Oficial |
| --- | --- | --- | --- | --- | --- | --- |
| `Tarea_3.py` | FSI u–p con 3 columnas elásticas, 100–2500 Hz. La sensibilidad se obtiene volviendo a resolver | EPDM (E_s = 5 MPa, ν = 0.45, ρ_s = 860) | 0.12 | `resultados_tarea3_columnas_FSI.csv`: B + Z + S-el = 39 | `regresion/referencias/tarea_3/Tarea_3/` | |
| `tarea3_diagnostico.py` | FSI u–p con formas monolíticas; la sensibilidad se obtiene volviendo a resolver con `fem.Constant` (100–1000 Hz). Agrega un diagnóstico impreso (piso numérico y barrido de η_s) y la figura `tarea3_absorcion_log.png` | EPDM | 0.12 | `resultados_tarea3.csv`: B + S-el + D + Z = 40 | `regresion/referencias/tarea_3/tarea3_diagnostico/` || **Verificación lenta** (≈ 71 min; re-resuelve la sensibilidad en lugar de linealizarla) |
| `tarea3_rapido.py` | La misma física que `tarea3_diagnostico.py`, acelerada: K/M separadas, DOF libres, un solo MUMPS y sensibilidad linealizada (~1 min frente a ~70 min) | EPDM | 0.12 | `resultados_tarea3.csv`: B + S-el + Z = 39 | `regresion/referencias/tarea_3/tarea3_rapido/` || **Producción** (≈ 1 min) |
| `tarea3_materiales.py` | Las optimizaciones de `tarea3_rapido.py` con el material elegible en `MATERIAL`: elástico, granular, Delany-Bazley o aire. **Otra geometría:** 4 columnas, `gap_x` = 0.015 | `esferas_vidrio_0.5mm` (granular, a = 0.5 mm, φ = 0.40) | no aplica por defecto; 0.02–0.20 en los elásticos (EPDM: 0.12) | `resultados_tarea3_<MATERIAL>.csv`: con el defecto, B + FE + S-gr + Z = 51 | `regresion/referencias/tarea_3/tarea3_materiales/` (material por defecto) y `regresion/referencias/tarea_3/tarea3_materiales_EPDM/` (caso derivado con `MATERIAL = 'EPDM'`, `regresion/casos_derivados.py`) | |
| `tarea3_vidrio.py` | Fluido equivalente de esqueleto rígido (solo p, sin FSI), 3 columnas, 100–2500 Hz | esferas de vidrio (a = 0.5 mm, φ = 0.4) | no aplica | `resultados_tarea3_vidrio.csv`: B + FE + S-gr + Z = 51 | `regresion/referencias/tarea_3/tarea3_vidrio/` | |
| `codigo_1.py` | Modelo analítico de esferas de vidrio (ρ_eq, K_eq), sin FEM | esferas de vidrio | no aplica | ninguna (solo `plt.show()`, P4) | ninguna | |

`tarea3_err_prueba.py` se eliminó: era una copia antigua de `tarea3_err.py` que ningún script usaba (P1/P10).

`tarea3_err.py` se retiró, junto con su referencia de regresión: usaba `eta_s = 2000`, un valor de prueba. El valor oficial es `eta_s = 0.12` (rango típico del EPDM: 0.1 a 0.5), y con él `tarea3_err.py` era `tarea3_diagnostico.py` sin el bloque de diagnóstico (mismos CSV). De 2000 a 0.12: máx \|ΔR\| = 3.0e-3, máx Δ\|R\| = 2.1e-3, máx ΔA = 4.2e-3 (A máx 2.4e-4 → 4.3e-3). Ver [`regresion/diagnostico_eta_s/INFORME.md`](../regresion/diagnostico_eta_s/INFORME.md).

## Detalles que distinguen las variantes

| Script | Geometría | Frecuencias | Otros archivos que escribe | Tiempo de la referencia |
| --- | --- | --- | --- | --- |
| `Tarea_3.py` | 3 columnas, `gap_x` = 0.02 | `linspace(100, 2500, 61)` | `parametros_tarea3_columnas_FSI.csv`, 2 PNG, `Tubo_Columnas_Tarea3_Final.msh` | 20 min |
| `tarea3_diagnostico.py` | 3 columnas, `gap_x` = 0.02 | `linspace(100, 1000, 100)` | `parametros_tarea3.csv`, `tarea3_reflexion_columnas.png`, `tarea3_absorcion_columnas.png`, `tarea3_absorcion_log.png`, `Tubo_Columnas_Tarea3_Final.msh` | 71 min |
| `tarea3_rapido.py` | ídem | ídem | lo mismo que `diagnostico` | 1.1 min |
| `tarea3_materiales.py` | 4 columnas, `gap_x` = 0.015 | `linspace(100, 1000, 100)` | `parametros_tarea3_<MATERIAL>.csv`, 3 PNG con sufijo `_<MATERIAL>`, `Tubo_Columnas_Tarea3_Final.msh` | 0.6 min |
| `tarea3_vidrio.py` | 3 columnas, `gap_x` = 0.02 | `linspace(100, 2500, 61)` | `parametros_tarea3_vidrio.csv`, 2 PNG, `Tubo_Columnas_Granular_Tarea3.msh` | 0.4 min |

**Colisión de salidas (P7).** `tarea3_diagnostico.py` y `tarea3_rapido.py` escriben los mismos nombres de archivo (CSV, PNG y `.msh`). `Tarea_3.py` y `tarea3_materiales.py` también escriben `Tubo_Columnas_Tarea3_Final.msh`. Si se corren en esta carpeta, se pisan. La regresión los corre cada uno en una carpeta aislada (`regresion/correr.py`).

## Diferencias medidas entre las variantes elásticas (referencias actuales)

Misma malla: 100 frecuencias de 100 a 1000 Hz.

| Par | máx \|ΔR\| (complejo) | máx ΔA | Causa |
| --- | --- | --- | --- |
| `tarea3_rapido` vs `tarea3_diagnostico` | 1.0e-11 | 1.5e-13 | ninguna (misma física; otra implementación) |
| (retirado) `tarea3_err` vs `tarea3_diagnostico` | 3.0e-3 | 4.2e-3 | `eta_s` = 2000 frente a 0.12 (único parámetro distinto); confirmado con `tarea3_rapido` en `regresion/diagnostico_eta_s/` |

`Tarea_3.py` (otra malla de frecuencias) no se comparó con estas. `tarea3_materiales.py` con `MATERIAL = 'EPDM'` tiene otra geometría; con la de 3 columnas (`gap_x` = 0.02, caso derivado `tarea3_materiales_EPDM_3col`) da R y A idénticos bit a bit a `tarea3_rapido` (`regresion/cruzada_rapido_diagnostico.py --materiales`, `regresion/README.md` sección 4.1).

`tarea_4/tarea3_materiales.py` es una copia idéntica de `tarea3_materiales.py` (mismo md5). La usa `tarea_4/validacion_biot.py` (validación 6c, modo granular).

**Validación independiente del camino elástico (2026-11-13).** Losa 1D contra solución analítica, balance de potencia en la losa y en las 3 columnas, y prueba de la ley constitutiva (`lame()`, su conexión con la forma y `sigma`) en `tarea3_rapido.py`, `tarea3_diagnostico.py`, las dos copias de `tarea3_materiales.py` y `Tarea_3.py`: pasan con λ y μ correctos y fallan con ellos intercambiados. Alcance y límites (no compara los números de las 3 columnas contra ninguna solución externa) en [`regresion/validacion_elastica/INFORME.md`](../regresion/validacion_elastica/INFORME.md); prueba permanente: `bash regresion/validacion_elastica/verificar.sh` (~45 s).
