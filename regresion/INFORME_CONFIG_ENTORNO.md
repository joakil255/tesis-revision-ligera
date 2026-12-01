# Informe final: configuración por variables de entorno

Rama `config-entorno` (desde `main` 6edd173, sin merge ni force push). Entorno de regresión: hash `9e7c0b9d…4cd0` (idéntico a `entorno_explicito.txt`). Detalle de variables: [`CONFIG_ENTORNO.md`](CONFIG_ENTORNO.md); README sección 9.

## Tabla por script

| Script | Variables expuestas | Commit | Regresión (pasada final) | Tiempo real / estimado |
| --- | --- | --- | --- | --- |
| `tarea_1/tarea_1.py` | `FREQ_RANGO`, `NFREQ`, `MALLA_FACTOR`, `NO_SHOW`, `NOSUF` | `089148a` | PASA, diferencia 0 | 68 s / 31 s (referencia) |
| `tarea_2/tarea_2.py` | ídem | `9dea7e6` | PASA, diferencia 0 | 1139 s / 983 s |
| `tarea_3/Tarea_3.py` | ídem | `e77da93` | PASA, diferencia 0 | 1289 s / 1227 s |
| `tarea_3/tarea3_rapido.py` | ídem + `NOVAL` | `acda164` | PASA, diferencia 0 | 83 s / 64 s |
| 4 casos nuevos `*_config` | ver README sección 9 | `4c246a7` (infraestructura), `b1f8777` (referencias) | PASAN, diferencia 0 | 3, 71, 180 y 19 s |
| `tarea3_vidrio`, `tarea3_materiales`, `Tarea_4` (no tocados) | no aplica | — | PASAN, diferencia 0 | 31, 43 y 63 s |

Pasada final completa: 11 comparaciones, 11 PASA, ninguna diferencia máxima distinta de 0 en |R|, fase de R, A ni |p_fondo|. Tiempo total ≈ 50 min frente a ~45 min estimados (+11 %). Los tiempos de `tarea_1` y `tarea3_rapido` son mayores que la referencia por la carga de la cadena (la estimación de 31 s y 64 s era en solitario); el resultado numérico no depende del tiempo. Logs: `regresion/logs/config_final/`.

No se corrió `tarea3_diagnostico` (no se editó) ni `tarea3_materiales_EPDM` ni `tarea3_biot` (no se tocaron).

## Criterios de aceptación
- Sin variables, la regresión de los scripts tocados pasa con las tolerancias previas: **cumplido** (diferencia 0).
- `git diff` no cambia valores físicos por defecto ni nombres de columna: **cumplido** (solo se reemplazan por la configuración los literales de frecuencia, malla y nombres de salida, y se protege `plt.show()`; `eta_s` y `comun/` no se tocaron).
- Cada script documenta sus variables en la cabecera: **cumplido**.
- P6, P7 y P8: P8 **resuelto** (`089148a`); P6 y P7 **resueltos para los cuatro scripts** (con lo pendiente abajo).

## Estimaciones: errores mayores del 50 %
- Creación del entorno: 20 s frente a 10–20 min (descargas rápidas).
- Etapa 3: más larga que la estimación de partida (~20 min) por la ampliación de infraestructura que se aprobó (~30 min más).

## Pendientes
1. P6: `tarea3_diagnostico.py`, `tarea3_materiales.py` (y su copia en `tarea_4`) y `tarea3_vidrio.py` siguen sin `leer_config` ni guarda `NO_SHOW` (fuera de alcance por decisión).
2. P7: `tarea3_diagnostico.py` y `tarea3_rapido.py` comparten nombres de salida por defecto (solo documentado).
3. Los casos `*_config` no cubren `MALLA_FACTOR` en `tarea_2`, `Tarea_3` ni `tarea3_rapido`; solo `tarea_1_config` lo ejerce. Las variables de esos tres se probaron a mano en el caso de `tarea3_rapido` (`NFREQ`, `NOVAL`, `MALLA_FACTOR=2`) y no en `tarea_2` ni `Tarea_3` (`MALLA_FACTOR`).
4. El entorno de regresión vive en `~/envs/fenicsx-complejo` (se recrea en ~20 s con `micromamba create -p ~/envs/fenicsx-complejo -f regresion/entorno_explicito.txt`).
