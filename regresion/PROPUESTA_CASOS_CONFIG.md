# Propuesta de casos de regresión con variables (Etapa 3)

Estado: **propuesta, nada congelado.** Tiempos medidos el 2026-11-12 ejecutando el script original en una carpeta aparte (4 CPU, sin otra carga).

| Caso propuesto | Script | Variables | Qué ejercita | Tiempo medido | Archivos de salida |
| --- | --- | --- | --- | --- | --- |
| `tarea_1/tarea_1_config.py` | `tarea_1.py` | `FREQ_RANGO=200,800,7 MALLA_FACTOR=2` | barrido propio, factor de malla, sufijo | 3 s | `..._f200-800-7_malla2.*` |
| `tarea_2/tarea_2_config.py` | `tarea_2.py` | `FREQ_RANGO=200,800,7` | barrido propio, sufijo | 63 s | `..._f200-800-7.*` |
| `tarea_3/Tarea_3_config.py` | `Tarea_3.py` | `FREQ_RANGO=500,1500,5` | barrido propio, sufijo | 152 s | `..._f500-1500-5.*` |
| `tarea_3/tarea3_rapido_config.py` | `tarea3_rapido.py` | `NFREQ=10 NOVAL=1 NOSUF=1` | NFREQ, NOVAL (sin validación ni control), NOSUF (nombres sin sufijo) | 16 s | nombres de siempre |

Total de los cuatro: ~4 min. Las corridas de medición dieron código 0 y el número de archivos esperado; no son todavía referencias.

## Problema de infraestructura
`regresion/casos_derivados.py` solo sabe sustituir líneas de una **copia** del script que se ejecuta en `regresion/trabajo/...`. `Tarea_3.py` y `tarea3_rapido.py` hacen `sys.path.insert(0, dirname(dirname(abspath(__file__))))` para encontrar `comun/`: desde la copia no la encuentran y fallarían. Además `meta.json` y `crear_referencias.py` ya soportan `variables`, pero la clave de la referencia es la ruta del script, así que una segunda referencia del mismo script necesita un nombre propio.

Cambio mínimo (en `casos_derivados.py`, `correr.py`, `crear_referencias.py`, `comparar.py`, todos fuera de la lista de scripts aprobados): un caso con campo `'variables'` y sin sustituciones se ejecuta el **script original** (no una copia) con esas variables, y su referencia vive en `regresion/referencias/<tarea>/<nombre_del_caso>/`.

Alternativa sin tocar infraestructura: no congelar casos y dejar los cuatro comandos de arriba como prueba manual documentada en `CONFIG_ENTORNO.md`.
