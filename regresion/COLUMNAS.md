# Diccionario de columnas de los CSV de resultados

Convención: la unidad va entre corchetes al final del nombre (`[-]` = adimensional). Convención temporal e^{+jωt}. Formato numérico `%.10e` (11 cifras significativas).
`Tarea_5.py` usa los mismos nombres desde la Etapa 3 de su refactorización (`tarea_5/HOJA_DE_RUTA_REFACTOR.md`; antes `f_Hz`, `p_mic1_Re`, `R_Re`, `<p> (nominal)`, …, con las mismas definiciones). Los CSV históricos de `tarea_5/resultados_fase2/` conservan los nombres antiguos.

## Columnas comunes (todos los scripts con dos micrófonos)

| Columna | Definición |
| --- | --- |
| `f [Hz]` | frecuencia (antes `f_Hz`) |
| `p_mic1_Re/Im/abs [Pa]`, `p_mic2_Re/Im/abs [Pa]` | presión compleja en los micrófonos 1 y 2 (ISO 10534-2) |
| `H12_Re/Im/abs [-]` | función de transferencia H12 = p_mic2/p_mic1 |
| `R_Re/Im/abs [-]` | coeficiente de reflexión referido al plano `x_front` (cara de la muestra) |
| `A [-]` | absorción, 1 − \|R\|² |
| `Zs_Re/Im [Pa.s/m]` | **nuevo**: impedancia de superficie Z_s = ρ0 c0 (1+R)/(1−R) en `x_front` (ρ0, c0 nominales del script; también en `Tarea_5`) |
| `zs_Re/Im [-]` | **nuevo**: impedancia de superficie normalizada z_s = Z_s/(ρ0 c0) |

## Sensibilidad (±1σ de primer orden; scripts con error)

| Columna | Definición |
| --- | --- |
| `dR_abs_por_<p>(+1sigma) [-]`, `dA_por_<p>(+1sigma) [-]` | cambio de \|R\| y de A al subir el parámetro `<p>` en 1σ relativa |
| `R_Re_err_std [-]`, `R_Im_err_std [-]`, `R_abs_err_std [-]`, `R_complejo_err_std [-]`, `A_err_std [-]` | suma cuadrática de las contribuciones |
| `R_abs_inf/sup [-]`, `A_inf/sup [-]` | banda ±1σ, recortada a [0, 1] |
| `dif_linea_base_sens_vs_principal_R [-]` | (`tarea3_err`, `tarea3_diagnostico`) \|R_línea base de sensibilidad − R_principal\| (ver P9) |
| `A_<caso> [-]` | (`Tarea_5`) absorción con otro cierre de la celda |

## Fluidos equivalentes y Biot

| Columna | Scripts | Definición |
| --- | --- | --- |
| `rho_eq_Re/Im [kg/m^3]`, `K_eq_Re/Im [Pa]` | `tarea_2` (nuevo), `tarea3_vidrio`, `tarea3_materiales` (granular, Delany-Bazley, aire) | densidad y módulo efectivos usados en la forma débil (por volumen total) |
| `Zc_Re/Im [Pa.s/m]`, `kc_Re/Im [1/m]` | ídem (**nuevo**) | Z_c = sqrt(ρ_eq K_eq), k_c = ω sqrt(ρ_eq/K_eq) (Re Z_c > 0, Im k_c ≤ 0) |
| `Biot_<k>_Re/Im [unidad]` | `Tarea_4`, `tarea3_biot` | coeficientes de Biot por frecuencia: ρ11, ρ12, ρ22, ρ_t, ρ_eq [kg/m^3]; P, Q, R, K_f [Pa]; γ̃ (`gam`) [-] |
| `|Kc/Kf| [-]`, `FSI [-]` | ídem | criterios de desacople marco–fluido |
| `Zc_marco_rigido_Re/Im [Pa.s/m]`, `kc_marco_rigido_Re/Im [1/m]` | ídem (**nuevo**) | fluido de los poros con marco rígido (JCAL): Z_c = sqrt(ρ_eq K_f)/φ, k_c = ω sqrt(ρ_eq/K_f) |
| `rho_eq_Re/Im [kg/m^3]`, `C_eq_Re/Im [1/Pa]` | `Tarea_5` | densidad y compresibilidad **por poro** de la celda permeo-elástica (ρ_poro, C_eq = 1/K_poro); la forma débil usa ρ_g = ρ_poro/φ, K_g = K_poro/φ, con φ = `phi_material [-]` de `parametros_tarea5*.csv` |
| `Zc_Re/Im [Pa.s/m]`, `kc_Re/Im [1/m]` | `Tarea_5` (**nuevo**) | **por volumen total**: Z_c = sqrt(ρ_g K_g) = sqrt(ρ_poro/C_eq)/φ (rama principal, Re Z_c > 0) y k_c = ω ρ_g / Z_c (= ω sqrt(ρ_poro C_eq) en la rama consistente con Z_c; no depende de φ). Con C_eq < 0 (dead_end y mixta cerca de 900 Hz, pendiente T5) las dos raíces principales quedarían en ramas opuestas; así el par cumple Z_c k_c = ω ρ_g |

## Scripts que antes no escribían CSV (Etapa 3)

| Script | Archivo | Columnas |
| --- | --- | --- |
| `tarea_1.py` | `resultados_tarea1.csv` | `f [Hz]`, `p_fondo_Re/Im/abs [Pa]` (presión en la pared de fondo; R, A, Z no aplican: no hay muestra ni micrófonos) |
| `tarea_2.py` | `resultados_tarea2.csv`, `parametros_tarea2.csv` | comunes + ρ_eq, K_eq, Z_c, k_c JCAL + sensibilidad (φ, σ, α∞, Λ, Λ', ρ0, c0; las 121 frecuencias) |
| `Tarea_3.py` | `resultados_tarea3_columnas_FSI.csv`, `parametros_tarea3_columnas_FSI.csv` | comunes + sensibilidad (E_s, ν_s, ρ_s, η_s, ρ0, c0; 1 de cada 4 frecuencias, interpolada) |

## Parámetros (`parametros_*.csv`)

`<p> (nominal) [unidad]` (antes `<p> (nominal)`), `incert_rel_<p> [-]`; en `Tarea_4`/`tarea3_biot`, `bandas_* [Hz]` (rangos de frecuencia en texto). `verificacion_linea_base_sensibilidad [-]` (tarea_2, Tarea_3): diferencia relativa máxima entre la línea base de sensibilidad y el barrido principal (debe ser < 1e-10; medido 0).
