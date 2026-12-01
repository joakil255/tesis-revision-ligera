# Configuración por variables de entorno: inventario (Etapa 0.2)

Estado: **implementado** (rama `config-entorno`). Las tablas por script de más abajo son el inventario de la Etapa 0 (líneas medidas sobre `main` 6edd173, antes de editar); cada valor por defecto sigue siendo el que el script produce con las variables sin definir (comprobado con la regresión, diferencia 0).

## Variables expuestas

Cada script lee su configuración con `leer_config(env=os.environ)`, una función propia que devuelve un dataclass `Config` (mismo patrón que `tarea_5/Tarea_5.py`; `comun/` no se toca).

| Variable | Efecto | tarea_1 | tarea_2 | Tarea_3 | tarea3_rapido |
| --- | --- | --- | --- | --- | --- |
| `FREQ_RANGO=fmin,fmax,n` | reemplaza el barrido (`np.linspace`) | 100,2500,121 | 100,2500,121 | 100,2500,61 | 100,1000,100 |
| `NFREQ=k` | se queda con las primeras k frecuencias, después de `FREQ_RANGO` | sí | sí | sí | sí (ya existía; ahora vía `leer_config`) |
| `MALLA_FACTOR=x` | multiplica los tamaños de malla (por defecto 1.0) | aire 0.015 | aire 0.015, poroso 0.005 | aire 0.020, sólido 0.010 | aire 0.020, sólido 0.010 |
| `NO_SHOW=1` | no llama `plt.show()`; las figuras se guardan igual (P6) | sí | sí | sí | sí |
| `NOSUF=1` | sin sufijo en las salidas | sí | sí | sí | sí |
| `NOVAL=1` | omite `VALIDAR` y `CONTROL_ENERGIA` (R, A y sensibilidades no cambian) | no aplica | no aplica | no aplica | sí |

No se expone `MATERIAL`: estos scripts son de un material fijo (tarea_1 aire, tarea_2 poroso JCAL, Tarea_3 y tarea3_rapido EPDM) y no tienen selector. Tampoco se expone `eta_s` ni ningún valor físico.

**Sufijos de salida (P7).** Con las variables sin definir, los nombres de archivo son los de siempre. Si se define `FREQ_RANGO` se agrega `_f<fmin>-<fmax>-<n>` (con `%g`); `NFREQ`, `_nf<k>`; `MALLA_FACTOR` distinto de 1, `_malla<x>`; en ese orden. El sufijo se aplica al `.msh`, a los `.png` y a los `.csv`. `NOSUF=1` lo anula (así, una corrida con variables escribe con los nombres de siempre). Ejemplo: `NFREQ=3 MALLA_FACTOR=2` en `tarea_1.py` escribe `resultados_tarea1_nf3_malla2.csv`.

**Qué no resuelve P7:** `tarea3_diagnostico.py` y `tarea3_rapido.py` siguen escribiendo los mismos nombres por defecto en la misma carpeta (decisión del usuario: solo documentarlo, `tarea_3/VARIANTES.md`).

**Casos de regresión con variables** (`regresion/PROPUESTA_CASOS_CONFIG.md`, README sección 9): `tarea_1_config`, `tarea_2_config`, `Tarea_3_config`, `tarea3_rapido_config`.

Variables que ya usa `tarea_5/Tarea_5.py` (`leer_config`, l. 88–124) y que se reutilizan con el mismo nombre y significado: `FREQ_RANGO=fmin,fmax,n` (reemplaza el barrido), `NFREQ=k` (se queda con las primeras k frecuencias, se aplica después de `FREQ_RANGO`), `MATERIAL`, `MALLA_FACTOR` (por defecto 1.0; si ≠ 1 agrega `_malla<g>` al sufijo), `NOVAL` (apaga controles de energía/validación), `NO_SHOW` (no llama `plt.show()`), `NOSUF` (sin sufijo en los nombres de salida).

## tarea_1/tarea_1.py (153 líneas)

| Parámetro fijo | Línea | Valor actual |
| --- | --- | --- |
| Barrido de frecuencias | 20 | `np.linspace(100, 2500, 121)` |
| Tamaño de malla del aire | 24 | `meshsize_air = 0.015` |
| Archivo de malla | 25 | `Tubo_Vacio_Tarea1.msh` |
| Figura | 145 | `tarea1_tubo_vacio_respuesta.png` |
| `plt.show()` sin guarda | 146 | (P6) |
| CSV | 151–153 | `resultados_tarea1.csv` |
| Escape inválido (P8) | 110 | `print("... en \Omega_f...")` (cadena normal; `python -W error` da `SyntaxError: invalid escape sequence`) |

Nota P8: confirmado, la línea 110 es un `print` con `"\Omega_f"` en cadena normal. Se corrige con cadena cruda (`r"..."`); el texto impreso no cambia.

## tarea_2/tarea_2.py (357 líneas)

| Parámetro fijo | Línea | Valor actual |
| --- | --- | --- |
| Barrido | 36 | `np.linspace(100, 2500, 121)` |
| Malla aire / poroso | 51–52 | `0.015` / `0.005` |
| Archivo de malla | 53 | `Tubo_Poroso_Tarea2.msh` |
| Material poroso JCAL | 44–48 | φ 0.95, σ 15000, α∞ 1.1, Λv 50e-6, Λt 150e-6 (un solo material, sin selector) |
| Figuras | 215, 227 | `tarea2_reflexion.png`, `tarea2_absorcion.png` |
| `plt.show()` sin guarda | 216, 228 | (P6) |
| CSV | 345, 356 | `resultados_tarea2.csv`, `parametros_tarea2.csv` |

## tarea_3/Tarea_3.py (415 líneas)

| Parámetro fijo | Línea | Valor actual |
| --- | --- | --- |
| Barrido | 49 | `np.linspace(100, 2500, 61)` |
| Sólido (EPDM) | 52–55 | E_s 5e6, ν 0.45, ρ_s 860, **eta_s 0.12** (no se toca) |
| Malla aire / sólido | 61–62 | `0.020` / `0.010` |
| Archivo de malla | 63 | `Tubo_Columnas_Tarea3_Final.msh` (la misma que escribe `tarea3_rapido`) |
| Figuras | 281, 293 | `tarea3_reflexion_columnas.png`, `tarea3_absorcion_columnas.png` |
| `plt.show()` sin guarda | 282, 294 | (P6) |
| CSV | 402, 414 | `resultados_tarea3_columnas_FSI.csv`, `parametros_tarea3_columnas_FSI.csv` |

## tarea_3/tarea3_rapido.py (590 líneas)

| Parámetro fijo | Línea | Valor actual |
| --- | --- | --- |
| Barrido | 76 | `np.linspace(100, 1000, 100)` |
| `NFREQ` | 77 | **ya existe** (`freq[:NFREQ]`), con `os.environ` directo |
| Sólido (EPDM) | 80–83 | E_s 5e6, ν 0.45, ρ_s 860, eta_s 0.12 (no se toca) |
| Opciones | 92–95 | `CALCULAR_ERRORES`, `VALIDAR`, `CONTROL_ENERGIA`, `INFORME_TIEMPOS` = True |
| Malla aire / sólido | 98–99 | `0.020` / `0.010` |
| Archivo de malla | 100 | `Tubo_Columnas_Tarea3_Final.msh` |
| CSV | 538, 550 | `resultados_tarea3.csv`, `parametros_tarea3.csv` (los mismos que `tarea3_diagnostico`) |
| Figuras | 564, 577, 588 | `tarea3_reflexion_columnas.png`, `tarea3_absorcion_columnas.png`, `tarea3_absorcion_log.png` |
| `plt.show()` sin guarda | 590 | (P6), dentro del bloque de rank 0 |

Observación: **ninguno de los cuatro tiene un selector de material** (`MATERIAL` solo existe en `tarea3_materiales.py` y `Tarea_5.py`). `Tarea_3.py` y `tarea3_rapido.py` son EPDM fijo. Exponer `MATERIAL` en ellos sería inventar una función nueva; está en la consulta 0.4b.

## Cómo corre la regresión hoy
`regresion/correr.py` fija `MPLBACKEND=Agg` y `NO_SHOW=1` (l. 61–62) y corre cada script en una carpeta aislada (por eso P7 no afecta a la regresión). El intérprete se toma de `PYTHON_FX` (por defecto `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`).
