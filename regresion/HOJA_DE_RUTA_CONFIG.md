# Hoja de ruta: configuración por variables de entorno

Rama: `config-entorno` (desde `main` 6edd173, sin merge ni force push). Alcance base: `tarea_1.py`, `tarea_2.py`, `Tarea_3.py`, `tarea3_rapido.py`. Cierra P6 (guarda `NO_SHOW`), P7 (salidas que se pisan) y P8 (escape inválido, `tarea_1.py` l. 110). Inventario de parámetros: [`CONFIG_ENTORNO.md`](CONFIG_ENTORNO.md).

## Estado de la máquina (medido, 0.3)
`nproc` = 4, `free -g` = 15 GB total. Las referencias se midieron en la misma clase de máquina (4 CPU): los tiempos de la tabla se usan sin ajuste. **Pero** en esta sesión **no existe el entorno de regresión**: `regresion/verificar_entorno.py` responde "no es un entorno conda", no hay `dolfinx`, `scipy` ni `gmsh`, y `PYTHON_FX` apunta a `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`, que no existe. Sin él no se puede correr ninguna regresión (bloqueo, decisión D0).

## Etapas

| Etapa | Contenido | Estimación | Acumulado |
| --- | --- | --- | --- |
| 0 | Lectura, hoja de ruta, inventario, consultas | ~25 min | 25 |
| 0b (si se aprueba D0) | Crear el entorno `fenicsx-complejo` con `entorno_explicito.txt` (244 paquetes) y verificar hash | ~10–20 min (descarga; sin medición previa) | 45 |
| 1 | `tarea_1.py` (código ~10 min, regresión 0.5 min) y `tarea_2.py` (código ~5 min, regresión ~16 min) | ~35 min | 80 |
| 2 | `Tarea_3.py` (regresión ~21 min) y `tarea3_rapido.py` (~1 min) | ~50 min | 130 |
| 3 | Casos nuevos con variables (propuesta + congelar tras aprobación) | ~20 min | 150 |
| 4 | Documentación + pasada final de regresión (~40 min en segundo plano) | ~55 min | 205 |

Total ≈ 3 h 25 min con 0b, de las cuales ≈ 1 h 20 min son corridas en segundo plano.

## Pasos y commits
1. `leer_config(env=os.environ)` por script, dataclass con los valores actuales; un commit por script.
2. En cada script: `plt.show()` bajo `NO_SHOW`; cabecera con la lista de variables.
3. `tarea_1.py`: `r"..."` en la línea 110.
4. Regresión tras cada script; dos fallos seguidos = parar y reportar.

## Riesgos
- **R1 Entorno ausente** (arriba): sin él, la verificación es solo sintáctica.
- **R2 Resultado distinto con variables sin definir**: mitigación, el dataclass se llena con los literales actuales y se compara `git diff` línea a línea; regresión con tolerancia 1e-10.
- **R3 Orden de evaluación**: `NFREQ` debe aplicarse después de `FREQ_RANGO` (como en `Tarea_5.py`).
- **R4 Orden de las llamadas de gmsh/MPI**: `leer_config` solo lee `os.environ` y no toca MPI ni gmsh.
- **R5 `NOVAL` en `tarea3_rapido`**: hoy hay tres banderas (`VALIDAR`, `CONTROL_ENERGIA`, `INFORME_TIEMPOS`); hay que decidir cuáles apaga (consulta 0.4b).
- **R6 Rama**: el entorno de la sesión indica desarrollar en `claude/bold-goodall-a5tz6i`; el prompt pide `config-entorno` (consulta D5).

## Lista de tareas
- [x] 0.1 Rama y hoja de ruta
- [x] 0.2 Inventario
- [x] 0.3 nproc / memoria
- [x] 0.4 Consultas respondidas (ver Decisiones)
- [x] 0b Entorno creado y verificado
- [x] Etapa 1: tarea_1 (089148a, PASA, 30.5 s) y tarea_2 (PASA, 1023 s)
- [x] Etapa 2: Tarea_3 (PASA, 1233 s) y tarea3_rapido (PASA, 75 s)
- [x] Etapa 3: 4 casos con variables medidos, infraestructura ampliada (commit aparte) y referencias congeladas (commit aparte)
- [x] 4.1 Documentación (CONFIG_ENTORNO.md, README sección 9, P6/P7/P8 marcados)
- [x] 4.2 Pasada final: 11/11 PASAN (≈ 50 min, aprobada por el usuario)
- [x] 4.3 Informe final: regresion/INFORME_CONFIG_ENTORNO.md

## Notas para retomar
- `Tarea_5.py` `leer_config` (l. 88–124) es el patrón: `Config` dataclass; `NFREQ` y `FREQ_RANGO` sobre `np.linspace`; `NO_SHOW` → `mostrar=not env.get('NO_SHOW')`; `NOSUF` borra sufijos.
- `correr.py` ya exporta `NO_SHOW=1`, `MPLBACKEND=Agg`.
- `tarea3_rapido.py` ya lee `NFREQ` (l. 77) con `os.environ` directo.

## Decisiones del usuario (Etapa 0.4)
- **D0 Entorno:** crear `fenicsx-complejo` con `regresion/entorno_explicito.txt` y verificar el hash (etapa 0b).
- **a) Alcance:** solo `tarea_1.py`, `tarea_2.py`, `Tarea_3.py`, `tarea3_rapido.py`. Las demás variantes de `tarea_3` quedan como pendiente de P6.
- **b) Variables:** `FREQ_RANGO`, `NFREQ`, `MALLA_FACTOR` (multiplica `meshsize_*`, defecto 1.0), `NO_SHOW`, `NOSUF` en los cuatro; en `tarea3_rapido`, `NOVAL` apaga `CONTROL_ENERGIA` y `VALIDAR`. Sin `MATERIAL` (scripts de EPDM fijo).
- **c) `leer_config`:** una función en cada script (como `Tarea_5.py`); `comun/` no se toca.
- **d) Sufijos (P7):** sin variables, nombres idénticos a hoy; con `MALLA_FACTOR`≠1, `NFREQ` o `FREQ_RANGO` se agrega sufijo; `NOSUF` lo anula. Los nombres por defecto compartidos entre `tarea3_diagnostico` y `tarea3_rapido` quedan solo documentados.
- **D5 Rama:** push a `config-entorno`.

## Etapa 0b: entorno creado
`micromamba 1.5.8` (conda-forge) en `/tmp/claude-0/mm_bin`; entorno en `~/envs/fenicsx-complejo`. `verificar_entorno.py`: ENTORNO OK, hash `9e7c0b9d…2a4cd0`... (idéntico a `entorno_explicito.txt`, 244 paquetes). dolfinx 0.11.0. Tiempo real 20 s frente a ~10–20 min estimados (error >50 %: las descargas fueron mucho más rápidas de lo supuesto; las demás estimaciones no dependen de esto). Para las regresiones: `export PYTHON_FX=$HOME/envs/fenicsx-complejo/bin/python`.
