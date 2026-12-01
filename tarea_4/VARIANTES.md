# Variantes de `tarea_4`

Qué hace cada script de esta carpeta y con qué referencia de regresión se compara. La columna **Oficial** queda en blanco a propósito: la decide el autor (depende del Prompt E). Datos tomados del código y de `regresion/referencias/tarea_4/*/meta.json`.

## Variantes

Grupos de columnas (nombres exactos y unidades en [`regresion/COLUMNAS.md`](../regresion/COLUMNAS.md)):

- **B** (14): `f [Hz]`, `p_mic1_*`, `p_mic2_*`, `H12_*` (Re, Im, abs), `R_Re`, `R_Im`, `R_abs`, `A`.
- **Biot** (26): `Biot_<c>_Re/Im` para c = `rho11`, `rho12`, `rho22`, `P`, `Q`, `R`, `gam`, `rho_t`, `K_f`, `rho_eq`, más `|Kc/Kf|`, `FSI` y `Zc_marco_rigido_*` y `kc_marco_rigido_*`.
- **S-biot** (33): `dR_abs_por_<k>(+1sigma)` y `dA_por_<k>(+1sigma)` para k = `E_s`, `nu_s`, `eta_s`, `rho1`, `phi`, `sigma`, `alpha_inf`, `Lambda`, `Lambda_p`, `k0_p`, `rho0`, `P_0`, más los 5 `*_err_std` y las 4 bandas.
- **Z** (4): `Zs_Re`, `Zs_Im`, `zs_Re`, `zs_Im`.

| Script | Propósito | Material (por defecto) | `eta_s` | Columnas que escribe | Referencia de regresión | Oficial |
| --- | --- | --- | --- | --- | --- | --- |
| `Tarea_4.py` | Columnas poroelásticas, Biot u–p (Atalla, Panneton y Debergue 1998). Mismo experimento que `tarea3_materiales.py`: 4 columnas, `gap_x` = 0.015, 100–1000 Hz | `espuma_blanda_biot` (φ = 0.97, σ = 25 kN·s/m⁴, E_s = 150 kPa) | 0.10 | `resultados_tarea3_espuma_blanda_biot.csv`: B + Biot + S-biot + Z = 77 | `regresion/referencias/tarea_4/Tarea_4/` | |
| `tarea3_biot.py` | **El mismo script que `Tarea_4.py`** (P2). Solo cambia el material por defecto, más dos líneas cosméticas: un comentario y espacios en `w_col`/`d_col`, y el salto de línea final. Equivale a `MATERIAL=esferas_vidrio_resina_biot python Tarea_4.py` (AST idéntico al cambiar el defecto, `regresion/logs/limpieza_variantes/paso5_tarea4_vs_biot_ast.log`) | `esferas_vidrio_resina_biot` (JCAL de esferas a = 0.5 mm, φ = 0.40, E_s = 100 MPa) | 0.05 | `resultados_tarea3_esferas_vidrio_resina_biot.csv`: B + Biot + S-biot + Z = 77 | `regresion/referencias/tarea_4/tarea3_biot/` | |
| `tarea3_materiales.py` | Copia idéntica (mismo md5) de `tarea_3/tarea3_materiales.py` (ver `tarea_3/VARIANTES.md`). La lanza `validacion_biot.py` (6c) | `esferas_vidrio_0.5mm` (granular) | no aplica por defecto | `resultados_tarea3_esferas_vidrio_0.5mm.csv` (51) | cubierta por `regresion/referencias/tarea_3/tarea3_materiales/` | |
| `biot_coeficientes.py` | Módulo: coeficientes de Biot, JCAL y TMM 1D. Copia idéntica en `tarea_5/` | — | — | ninguna | indirecta (vía `Tarea_4.py`, `tarea3_biot.py` y `Tarea_5.py`) | |
| `test_biot_coeficientes.py` | Tests unitarios PASA/FALLA de `biot_coeficientes.py` (validación 6a y parte de 6b/6d) | — | — | ninguna (stdout) | ninguna; prueba de humo de la Etapa 1 | |
| `comparar_tmm.py` | Post-proceso: CSV de FEM frente a TMM 1D (`python comparar_tmm.py <csv> espuma\|esferas`) | — | — | ninguna (stdout) | ninguna | |
| `validacion_biot.py` | Driver de las validaciones 6b (capa 1D frente a TMM), 6c (E → ∞ frente al modo granular de `tarea3_materiales.py`) y 6f (convergencia de malla). Lanza `tarea3_biot.py` y `tarea3_materiales.py` como subprocesos | el de cada subcorrida | — | CSV de las subcorridas en `<dir>` | ninguna (30–90 min, solo imprime métricas) | |

## Notas

- `Tarea_4.py` y `tarea3_biot.py` escriben con el sufijo `_<MATERIAL>`, así que con su material por defecto no se pisan. Con el mismo `MATERIAL`, escriben los mismos archivos.
- `validacion_biot.py` llama a `tarea3_biot.py` por su nombre (l. 47, 70 y 80). Si se elimina una de las dos copias (P2), hay que cambiar ese llamado o pasar `MATERIAL` explícitamente.
- La geometría y las frecuencias de las dos variantes Biot son las mismas que en `tarea3_materiales.py` (4 columnas, `gap_x` = 0.015, `linspace(100, 1000, 100)`); en ambas referencias la corrida tarda menos de 1 min.
- `Tarea_4.py` decía `python tarea3_biot.py` en su comentario de uso. Se corrigió a `python Tarea_4.py` (solo el comentario).
