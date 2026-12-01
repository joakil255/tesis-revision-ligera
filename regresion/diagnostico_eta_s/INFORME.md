# `eta_s` en `tarea_3`: valor oficial y variante `tarea3_err.py`

Fecha: 2026-11-11. Rama `factor-perdida`, desde `main` @ `330fc6b`. Entorno: el de las referencias (`regresion/verificar_entorno.py`: ENTORNO OK, hash `9e7c0b9d…4cd0`). Solo lectura sobre `tarea_3/`: `barrido_eta_s.py` copia `tarea3_rapido.py` a `regresion/trabajo/diagnostico_eta_s/` y cambia solo la línea de `eta_s` (el script comprueba que la única línea distinta es esa). Logs en `regresion/logs/diagnostico_eta_s/`.

## 1. Decisión del usuario

**`eta_s = 2000` en `tarea3_err.py` era un valor de prueba. El valor oficial del factor de pérdidas del EPDM es `eta_s = 0.12`, dentro del rango típico del EPDM (0.1 a 0.5).** Es el valor que ya usan `Tarea_3.py`, `tarea3_diagnostico.py`, `tarea3_rapido.py` y el EPDM de `tarea3_materiales.py`.

## 2. Punto de partida (`tarea_3/VARIANTES.md`, no se repitió)

La tabla "Diferencias medidas entre las variantes elásticas" de `tarea_3/VARIANTES.md` dice:

- `tarea3_err` frente a `tarea3_diagnostico`: máx |ΔR| = 3.0e-3 y máx ΔA = 4.2e-3. La causa es `eta_s` = 2000 frente a 0.12, que es el único parámetro distinto.
- `tarea3_rapido` frente a `tarea3_diagnostico`: máx |ΔR| = 1.0e-11 y máx ΔA = 1.5e-13 desde la corrección de `lame()`.

El barrido de abajo lo confirma: con `eta_s = 2000`, `tarea3_rapido` reproduce la referencia de `tarea3_err` (máx |ΔR| = 1.0e-11, máx |ΔA| = 1.7e-12), y con `eta_s = 0.12` reproduce exactamente la suya (0).

## 3. Barrido de `eta_s` (`barrido_eta_s.py`)

Corre `tarea3_rapido.py` (EPDM, 3 columnas, `linspace(100, 1000, 100)`, la misma malla de frecuencias de las referencias) con `eta_s` ∈ {0, 0.05, 0.12, 0.3, 0.5, 2000}. Tarda de 1 a 4.5 min por corrida. Archivos:

- `barrido_eta_s.csv`: |R| y A para cada `eta_s` en las 100 frecuencias.
- `resumen_eta_s.csv`: las diferencias respecto de `eta_s = 0.12`.
- `barrido_eta_s.png`: la figura.

| `eta_s` | máx \|R − R(0.12)\| (complejo) | máx \|\|R\| − \|R\|(0.12)\| | máx \|A − A(0.12)\| (f) | A mín | A máx (f) | A medio |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 7.3e-2 (345 Hz) | 2.2e-3 | 4.3e-3 (755 Hz) | −1.7e-12 | 9.1e-12 | 5.0e-13 |
| 0.05 | 2.7e-3 | 2.6e-3 | 5.2e-3 (745 Hz) | 4.9e-5 | 9.5e-3 (745 Hz) | 1.07e-3 |
| **0.12** | 0 | 0 | 0 | 1.2e-4 | 4.3e-3 (755 Hz) | 1.21e-3 |
| 0.3 | 1.0e-3 | 9.8e-4 | 2.0e-3 (745 Hz) | 2.7e-4 | 2.6e-3 (373 Hz) | 1.53e-3 |
| 0.5 | 1.2e-3 | 1.1e-3 | 2.3e-3 (745 Hz) | 3.9e-4 | 2.5e-3 (400 Hz) | 1.76e-3 |
| 2000 | 3.0e-3 (773 Hz) | 2.1e-3 | 4.2e-3 (755 Hz) | 4.7e-7 | 2.4e-4 (1000 Hz) | 9.4e-5 |

**Controles:**

- **`eta_s = 0`:** máx |A| = 9.1e-12 en las 100 frecuencias, así que el sistema sin pérdidas no absorbe (umbral 1e-8: PASA). El control del propio script, en 3 frecuencias, da `[9.07e-12 -1.66e-12 -7.46e-14]` (`eta_0.log`).
- **Contra las referencias:** `eta_s = 0.12` frente a `regresion/referencias/tarea_3/tarea3_rapido`: |ΔR| = |ΔA| = 0. `eta_s = 2000` frente a `regresion/referencias/tarea_3/tarea3_err`: |ΔR| = 1.0e-11 y |ΔA| = 1.7e-12. Es el mismo 1e-11 que hay entre `tarea3_rapido` y `tarea3_diagnostico`, porque son dos implementaciones distintas.

### Cuánto cambian |R| y A al pasar de 2000 a 0.12

- **R complejo:** máx |ΔR| = 3.0e-3, a 773 Hz.
- **|R|:** máx Δ|R| = 2.1e-3.
- **A:** máx ΔA = 4.2e-3, a 755 Hz. Ahí está la resonancia de las columnas, que con `eta_s = 2000` desaparece.
- **Magnitud de la absorción:** A máx pasa de 2.4e-4 a 4.3e-3 (unas 18 veces más) y A medio de 9.4e-5 a 1.2e-3 (unas 13 veces más).

Con `eta_s = 2000` la columna es casi rígida: |E_s (1 + j·2000)| ≈ 1e10 Pa. Casi no se deforma y casi no disipa. Por eso ese valor no representa al EPDM.

La absorción del EPDM en este montaje es de orden 1e-3 con cualquier `eta_s` del rango físico. Entre 0.05 y 0.5, el pico de 745–755 Hz baja al aumentar `eta_s` (la resonancia se amortigua), mientras que A medio sube (de 1.07e-3 a 1.76e-3).

## 4. `tarea3_err.py` con `eta_s = 0.12` es `tarea3_diagnostico.py` sin el diagnóstico

`diff tarea_3/tarea3_err.py tarea_3/tarea3_diagnostico.py` (texto actual, completo) da solo estas diferencias:

| Líneas (err → diagnostico) | Diferencia | ¿Cambia los CSV? |
| --- | --- | --- |
| 54 | `eta_s = 2000` → `eta_s = 0.12` | sí (es la causa de §3) |
| 377 | una línea en blanco | no |
| 421 → 422–481 | bloque `DIAGNÓSTICO` (piso numérico y barrido de η_s en 5 frecuencias). Solo imprime: usa sus propias formas con `fem.Constant` (`a_sens`, `A_sens`, `wh_s`) después de llenar `datos`, y no escribe en `datos` ni en los arreglos del barrido principal | no |
| 465 → 525 | `plt.ylim` de la figura de absorción: `(-0.05, 1.05)` → escala ajustada a A | no (solo el PNG) |
| 468 → 528–542 | figura extra `tarea3_absorcion_log.png` y línea `Resumen: A min…`; salto de línea final | no |

Con `eta_s = 0.12`, `tarea3_err.py` escribiría los mismos `resultados_tarea3.csv` y `parametros_tarea3.csv` que `tarea3_diagnostico.py`. Las diferencias serían una figura menos, otra escala en `tarea3_absorcion_columnas.png` y no imprimir el diagnóstico. Tiempos de las referencias: `tarea3_err` 3932 s (66 min) y `tarea3_diagnostico` 4237 s (71 min). `tarea3_rapido` reproduce los dos CSV a 1e-11 en 64 s.

Por eso no conviene regenerar la referencia de `tarea3_err` con `eta_s = 0.12`: sería una segunda copia de la de `tarea3_diagnostico`, y costaría 66 min en cada `comparar.py --todos`.

## 5. Propuesta (APROBADA por el usuario el 2026-11-11 y ejecutada en la rama `factor-perdida`)

**Retirar `tarea3_err.py`** en un commit aparte:

1. `git rm tarea_3/tarea3_err.py`.
2. `git rm -r regresion/referencias/tarea_3/tarea3_err/`. `comparar.py --todos` descubre los casos por los `meta.json` de `regresion/referencias/*/*/`, así que con esto el caso deja de correrse; `comparar.py` no tiene una lista propia que editar.
3. `regresion/crear_referencias.py`: quitar la entrada `'tarea_3/tarea3_err.py'` de `CUBIERTOS` y ajustar el comentario de la l. 29.
4. Documentación:
   - `tarea_3/VARIANTES.md`: fila de `tarea3_err`, tabla de detalles, nota de colisión de salidas y las dos filas de la tabla de diferencias. Se reemplazan por una nota de retiro con un enlace a este informe.
   - `regresion/README.md` §2 y §4: lista de scripts cubiertos y tiempo de `--todos`.
   - Encabezados de `tarea3_rapido.py` y `tarea3_materiales.py` (las dos copias, idénticas): decían "NO da los mismos resultados que `tarea3_err.py`". Ahora nombran el script como retirado y `eta_s = 2000` como valor de prueba. Es solo un comentario: `comparar.py` no verifica el md5 del script, que en `meta.json` es informativo, así que las referencias siguen valiendo.
5. **Registros históricos, no se tocan:**
   - `etapa1.sh`, `etapa2.sh`, `etapa3.sh`, `etapa3_parches.py`, `verificar_etapa3.py` y `piso_ruido*.csv`;
   - `HOJA_DE_RUTA_REFERENCIAS.md`, `diagnostico_p9/` y `logs/`.

   Sí se agrega a `HOJA_DE_RUTA_REFERENCIAS.md` un renglón con el retiro, como se hizo con `tarea3_err_prueba.py`.

**Después, la columna Oficial de `tarea_3/VARIANTES.md`** (propuesta del usuario, salvo indicación en contrario):

- `tarea3_rapido.py`: variante de **producción** (1 min).
- `tarea3_diagnostico.py`: **verificación lenta** (71 min; re-resuelve la sensibilidad, en lugar de linealizarla, e imprime el diagnóstico).

Las demás variantes quedan como están.

**Estado:** puntos 1–4 hechos (commit «Retira tarea3_err.py…»). La columna Oficial de `tarea_3/VARIANTES.md` se completó con la propuesta (`tarea3_rapido` producción, `tarea3_diagnostico` verificación lenta) en el commit siguiente.
