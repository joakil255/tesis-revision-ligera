# Propuesta de columnas nuevas y unidades (Etapa 3) — APROBADA Y APLICADA (ver HOJA_DE_RUTA_REFERENCIAS.md, Etapa 3)

Base: decisiones del usuario del 2026-11-09 (sección 3.1 de `HOJA_DE_RUTA_REFERENCIAS.md`). Nada de esto está aplicado todavía.
Convención de unidades: entre corchetes al final del nombre, ASCII, igual que las columnas que ya las tienen (`A [-]`, `rho_eq_Re [kg/m^3]`, `C_eq_Re [1/Pa]`).

## A. Renombres de columnas en `resultados_*.csv` (solo cambia el nombre, no el valor)

| Nombre actual | Nombre nuevo |
| --- | --- |
| `f_Hz` | `f [Hz]` |
| `p_mic1_Re`, `p_mic1_Im`, `p_mic1_abs` (ídem `p_mic2_*`) | `p_mic1_Re [Pa]`, `p_mic1_Im [Pa]`, `p_mic1_abs [Pa]` |
| `H12_Re`, `H12_Im`, `H12_abs` | `H12_Re [-]`, `H12_Im [-]`, `H12_abs [-]` |
| `R_Re`, `R_Im`, `R_abs` | `R_Re [-]`, `R_Im [-]`, `R_abs [-]` |
| Columnas que ya tienen unidad (`A [-]`, `rho_eq_* [kg/m^3]`, `K_eq_* [Pa]`, `FSI [-]`, `*_err_std [-]`, `dA_por_*`, …) | sin cambio |

Afecta a: `tarea3_err.py`, `tarea3_diagnostico.py`, `tarea3_vidrio.py`, `tarea3_rapido.py`, `tarea3_materiales.py` (las 2 copias, idénticas), `Tarea_4.py`, `tarea3_biot.py`. Los CSV nuevos de `tarea_1/2/Tarea_3` nacen con estos nombres. `Tarea_5.py` no se toca.

## B. Renombres de parámetros en `parametros_*.csv`

`<k> (nominal)` → `<k> (nominal) [unidad]`, con:

| k | unidad | k | unidad |
| --- | --- | --- | --- |
| `rho0` | kg/m^3 | `sigma` | N.s/m^4 |
| `c0` | m/s | `alpha_inf` | - |
| `E_s` | Pa | `Lambda`, `Lambda_p` | m |
| `nu_s` | - | `k0_p` | m^2 |
| `rho_s`, `rho1` | kg/m^3 | `Ks` | Pa (`inf` si granos incompresibles) |
| `eta_s` | - | `a` | m |
| `phi` | - | `eta`, `eta_aire` | Pa.s |
| `gamma` | - | `kappa` | W/(m.K) |
| `P_0` | Pa | `c_p` | J/(kg.K) |

Los parámetros de texto (`material`, `modelo`, `geometria`) quedan sin unidad (no la tienen).

## C. Columnas nuevas

| Columna | Definición | Dónde |
| --- | --- | --- |
| `Zs_Re [Pa.s/m]`, `Zs_Im [Pa.s/m]` | Z_s = ρ0 c0 (1+R)/(1−R), con la R que ya calcula el script (referida al plano `x_front`, cara de la muestra) | todos los que tienen R: `tarea_2`, `Tarea_3`, 5 variantes de tarea_3, `Tarea_4`, `tarea3_biot` |
| `zs_Re [-]`, `zs_Im [-]` | z_s = Z_s/(ρ0 c0) | ídem |
| `Zc_Re [Pa.s/m]`, `Zc_Im [Pa.s/m]` | Z_c = sqrt(ρ_eq K_eq), con los ρ_eq, K_eq **que usa la forma débil del script** (por volumen total, lo que "ve" el tubo) | `tarea_2` (JCAL), `tarea3_vidrio`, `tarea3_materiales` (granular, Delany-Bazley) |
| `kc_Re [1/m]`, `kc_Im [1/m]` | k_c = ω sqrt(ρ_eq/K_eq) (e^{+jωt}: rama con Im k_c ≤ 0) | ídem |
| `Zc_marco_rigido_Re/Im [Pa.s/m]`, `kc_marco_rigido_Re/Im [1/m]` | ídem con `bc.fluido_poros` (JCAL, marco rígido) dividido por φ | `Tarea_4`, `tarea3_biot` |
| `rho_eq_Re/Im [kg/m^3]`, `K_eq_Re/Im [Pa]` | los ρ_eq, K_eq JCAL por frecuencia (hoy se calculan pero solo queda el último) | `tarea_2` |
| `p_fondo_Re/Im/abs [Pa]` | presión en la pared de fondo, la que ya calcula | `tarea_1` (sin R, A ni Z: no hay muestra ni micrófonos) |

Para ρ0 y c0 se usan los valores **nominales** del script (los mismos con los que se calcula R).

## D. Sensibilidad nueva (±1σ de primer orden, mismo método y nombres de columna que las variantes)

| Script | Parámetros y σ relativa (propuesta) | Frecuencias | Costo estimado |
| --- | --- | --- | --- |
| `tarea_2.py` | φ 3 %, σ 10 %, α∞ 5 %, Λ 10 %, Λ' 10 % (los de `Tarea_4.py`), ρ0 0.5 %, c0 0.3 % | **todas** (121) | +7 barridos ≈ +10 min (barrido base 87 s) |
| `Tarea_3.py` | E_s 10 %, ν_s 2 %, ρ_s 3 %, η_s 10 %, ρ0 0.5 %, c0 0.3 % (los de `tarea3_rapido.py`) | 1 de cada 4 (`PASO_FREQ_SENS = 4`, interpolado, como `tarea3_err.py`) | +6 × 16 resoluciones ≈ +8 min (barrido base 316 s) |
| `tarea3_err.py` | descomentar el bloque existente (sin cambiar sus valores) | las del bloque (`PASO_FREQ_SENS = 4`) | a medir |

Implementación en `tarea_2`/`Tarea_3`: al final del script, formas nuevas con `fem.Constant` para cada parámetro y la **verificación** que ya usa `tarea3_diagnostico.py`: el barrido con constantes en valores nominales debe reproducir el barrido principal (diferencia relativa < 1e-10; si no, se detiene). En el post-proceso de R se usa c0 nominal (igual que `tarea3_err.py`).

## E. Lectores que se adaptan (por los renombres)

- `tarea_4/validacion_biot.py`: `f_Hz`, `R_Re`, `R_Im`, `A [-]`, `<k> (nominal)`, `Ks (nominal)`, `c0 [m/s]`.
- `tarea_4/comparar_tmm.py`: `f_Hz`, `R_Re`, `R_Im`, `A [-]`.

## F. Lo que NO se toca

- `tarea3_err_prueba.py` (duplicado no cubierto): queda con los nombres antiguos y deja de ser idéntico a `tarea3_err.py`. Se anota en Pendientes. (Después fue eliminado en la limpieza de variantes (rama `claude/limpieza-variantes-dptt15`, `regresion/logs/limpieza_variantes/`).)
- `Tarea_5.py` y todo `tarea_5/`.
- `codigo_1.py`.

## Verificación de la Etapa 3

1. Las columnas renombradas, contra la salida del código original de las Etapas 1 y 2 (mapeo nombre viejo → nuevo): diferencia ≤ el piso de ruido medido en la Etapa 2.
2. Las columnas nuevas, comparadas contra un cálculo independiente desde el CSV: Z_s desde R_Re y R_Im; Zc y kc desde ρ_eq y K_eq, con diferencia < 1e-12 relativa.
3. El barrido de sensibilidad con todos los parámetros en su valor nominal reproduce el barrido principal (< 1e-10 relativo).
4. `validacion_biot.py` y `comparar_tmm.py` corren con los CSV nuevos.
