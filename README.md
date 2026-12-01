# Códigos de tesis: tubo de impedancia virtual (FEniCSx)

Cada carpeta se ejecuta desde dentro de ella (`cd tarea_5 && python Tarea_5.py`), porque los scripts importan a sus vecinos por carpeta. Excepción: `tarea_3/Tarea_3.py`, `tarea_3/tarea3_rapido.py`, `tarea_4/Tarea_4.py` y `tarea_5/Tarea_5.py` también importan `comun/tubo.py` (código común del tubo, abajo); para eso agregan la raíz del repo a `sys.path` al empezar, así que la carpeta `comun/` tiene que estar en el repo (no se instala nada).

| Carpeta | Contenido |
| --- | --- |
| `tarea_1/` | Tubo de impedancia vacío |
| `tarea_2/` | Tubo con material poroso (fluido equivalente JCAL) |
| `tarea_3/` | Columnas encastradas: elásticas (FSI), esferas de vidrio y otros materiales (`tarea3_materiales.py`), variantes y diagnósticos, `codigo_1.py` |
| `tarea_4/` | Poroelasticidad de Biot (`Tarea_4.py`, `tarea3_biot.py`), `biot_coeficientes.py`, validaciones y comparación con TMM |
| `tarea_5/` | Medios permeo-elásticos: `Tarea_5.py`, módulos `permeo_*`, validación y resultados de la Fase 2 (`resultados_fase2/`) y de la fase 3, la que cita la tesis (`resultados_fase3/`; ver «Mapa para la tesis») |
| `comun/` | `tubo.py`: código común del tubo de impedancia que antes estaba repetido en `tarea_3`, `tarea_4` y `tarea_5` (log, reflexión R y absorción A desde dos micrófonos, bandas, localización y lectura de micrófonos, KSP/MUMPS). Inventario y criterio: `regresion/INVENTARIO_TUBO.md` |
| `papers/` | Bibliografía compartida (repositorio privado; ver `papers/README.md`) |
| `CITATION.cff`, `PUBLICAR_TESIS.md` | Datos de cita y guía para crear los tags y el archivo sin `papers/` para el comité (ver «Cómo citar») |

Copias deliberadas, para que cada carpeta funcione sin cambiar imports:
- `biot_coeficientes.py` está en `tarea_4/` y `tarea_5/`.
- `tarea3_materiales.py` está en `tarea_3/` y `tarea_4/` (lo usa `validacion_biot.py` en la prueba granular).

Si se edita una de estas copias, hay que editar la otra.

`tarea_4/tarea3_biot.py` es otra copia deliberada: es el mismo script que `Tarea_4.py` con otro material por defecto, y conserva en línea las funciones que `Tarea_4.py` ya toma de `comun/tubo.py` (no se tocó: lo lanza `validacion_biot.py`). Lo mismo `tarea3_diagnostico.py`, `tarea3_vidrio.py` y `tarea3_materiales.py`.

## Estado de la validación de `tarea_5` (Fase 2)

`cd tarea_5 && python permeo_validar.py --test` corre todas las puertas (A–F, unos 80 min con 4 CPU) y escribe `permeo_validacion.csv` y `permeo_validacion.md`. Estado actual: 110 filas, **1 FAIL**, que es D7: la permeabilidad con película rígida da 2.693e-7 m² frente a 2.3e-7 m² del paper. El valor está convergido y la discrepancia se documenta al final de `permeo_validacion.md` (texto fijo en `permeo_validacion_notas.md`).

La corrección de los FAIL B3, E y F5, con el diagnóstico de D7 y la auditoría completa (línea base, pruebas, cambios de criterio), está en `tarea_5/HOJA_DE_RUTA_FAILS.md` y `tarea_5/resultados_fase2/auditoria/`.
- **Absorción del zoom 200–320 Hz:** el pico de 0.886 a 262 Hz con película elástica se verificó como real, no como artefacto de interpolación.
- **Motor de celda:** los valores en la rejilla pedida son siempre exactos, y entre nodos se interpola con PCHIP densificado y verificado.


## Regresión

`regresion/` tiene 15 referencias congeladas (tarea_1 a tarea_5) y una prueba que compara fila por fila contra ellas |R|, fase de R y A (|p| en tarea_1). Sirve para comprobar que una refactorización no cambia resultados. Detalle en `regresion/README.md`; plan y resultados en `regresion/HOJA_DE_RUTA_REFERENCIAS.md`.

- **Entorno: dos archivos, dos usos.** `environment.yml` es para **trabajar** (fija solo las dependencias directas; las indirectas cambian con el tiempo: el 2026-11-11 resolvía 8 paquetes distintos de los de las referencias, todos de imagen, fuentes o libclang). `regresion/entorno_explicito.txt` es para la **regresión** (los 244 paquetes con URL y md5, el entorno exacto de las referencias): `micromamba create -y -p <ruta> -f regresion/entorno_explicito.txt`. Comprobación: `<ruta>/bin/python regresion/verificar_entorno.py` (código 0 = idéntico; 1 = distinto, con la lista de diferencias). `comparar.py` y `comparar_tarea5.py` avisan, sin fallar, si el entorno no coincide. Detalle en la sección 1 de `regresion/README.md`.
- Un script: `python3 regresion/comparar.py tarea_3/tarea3_vidrio.py --correr`. Todos: `python3 regresion/comparar.py --todos --correr` (≈ 2 h con 4 CPU).
- Tolerancia por script = max(1e-10, 10 × piso de ruido). El piso medido es 0 en los 11: tres corridas idénticas dan las mismas 11 cifras del CSV.
- Las columnas de los CSV llevan la unidad en el nombre (`f [Hz]`, `R_Re [-]`, `p_mic1_Re [Pa]`, …), y se agregaron impedancia de superficie, impedancia característica y sensibilidad donde faltaban (`regresion/COLUMNAS.md`). `Tarea_5.py` también, desde su refactorización (abajo).
- **`tarea_5/Tarea_5.py`** tiene además una regresión más estricta, de 16 casos (todas las ramas: morfologías, motores, opciones, MPI y la suite `permeo_validar.py --test`), que compara **todas** las columnas, los parámetros, las líneas impresas y los nombres de archivo (C12 a C14 cubren la forma x, `PERMEO_ANISO=x`): `regresion/comparar_tarea5.py`, `regresion/casos_tarea5.py` y `bash regresion/verificar_paso_t5.sh <etiqueta> [completo]` (≈ 7 min C1–C10 y C12–C14; ≈ 96 min con `completo`). Plan, decisiones y resultados de la refactorización: `tarea_5/HOJA_DE_RUTA_REFACTOR.md`.

## Mapa para la tesis

Los resultados que cita la tesis están en `tarea_5/resultados_fase3/`. Por dónde empezar:

| Qué | Dónde | Documento principal |
| --- | --- | --- |
| **Índice de cifras citables**, cada una verificada por script contra su CSV, JSON o log | `INDICE_TESIS.md` (y `indice_verificar.py`) | §3 tabla; §5 contradicciones, cifras superadas y lo que la tesis no puede afirmar |
| **Tabla única de la forma x** frente a la isótropa (P14, P15 y P7, 56 filas) | `TABLA_FORMA_X.md` / `.csv` (y `tabla_forma_x.py`) | cabecera: supuestos, criterio de resuelto y comandos |
| Campaña de `Tarea_5.py` (casos M1–M10 y zooms Z*) | `campana/`, `campana.py`, `ESCALA.md`, `MATRIZ.md` | `RESULTADOS.md` |
| Cierre de la campaña: picos resueltos (P2c), F2 por morfología (P6), acciones A–E | `cierre/` | `RESULTADOS_CIERRE.md`, `RESULTADOS_CIERRE2.md` |
| Ampliación P4 (películas) y P5 (P5 obsoleto por D2) | `ampliacion/` | `RESULTADOS_AMPLIACION.md` |
| Cerrada con celda WM y sensibilidad a eta_p | `wm_cerrada/` | `RESULTADOS_WM.md` |
| P7: validez del fluido equivalente con pocas celdas (Diseño A: canal frente a TMM; Diseño B: columna x frente a isótropa) | `p7/` | `RESULTADOS_P7.md` |
| P8 y P9 | `diseno_p8/` | `INFORME_P8_P9.md` |
| P14: isótropa frente a anisótropa (canales en x) en los casos clave | `anisotropo/` | `RESULTADOS_ANISO.md` |
| P15: forma x en los casos que faltaban | `anisotropo2/` | `RESULTADOS_ANISO2.md` |
| Figuras de resumen para la tesis (10; PNG y PDF de 16.5 cm) | `figuras/` | `FIGURAS.md` |
| Tiempos de cálculo medidos | `calibracion/` | `TIEMPOS.md` |

## Forma de referencia

- **La forma de referencia de la tesis es la anisótropa, con canales en x** (decisión del autor, 2026-11-22). La isótropa es la
  comparación. La celda se calcula como un poro axisimétrico de pared rígida, que da la densidad solo para el flujo a lo largo de
  su eje; la forma x usa densidad diag(ρ_g, ∞, ∞) en la columna (`anisotropo/RESULTADOS_ANISO.md` §5). La orientación x (D3) es un
  **[SUPUESTO]**, no una medición.
- **`tarea_5/Tarea_5.py` sigue siendo isótropo por defecto** (`KpP = ∫ grad p · grad q`) y la forma x se pide con una variable de
  entorno: `cd tarea_5 && PERMEO_ANISO=x python Tarea_5.py` (valores `iso`, por defecto, y `x`; otro valor da un error claro). Con `x`
  la matriz de la columna pasa a `∫ ∂x p ∂x q`; el log lleva una línea `[ANISO]`, los archivos el sufijo `_anisox` y
  `parametros_*.csv` la fila `PERMEO_ANISO`. Sin la variable o con `iso`, la salida es la de siempre (regresión C1–C11, C1v y C2v).
  La forma x tiene su propia regresión: C12 a C14.
- **Mecanismo histórico (P7, P14 y P15)**, con el que se hicieron las corridas anteriores y que sigue funcionando sin editar `Tarea_5.py`:
  - `tarea_5/resultados_fase3/p7/tubo_anisotropo.py` reemplaza solo la matriz de la columna por (ρ0/ρ_g) ∂x p ∂x q;
  - `tarea_5/resultados_fase3/anisotropo/aniso.py` (P14) lo lanza caso por caso (`correr`, `comprobar`, `comparar`);
  - `tarea_5/resultados_fase3/anisotropo2/aniso2.py` (P15) importa `aniso.py` sin editarlo para los casos restantes.
  Equivale a `PERMEO_ANISO=x` con max|Δ| ≤ 1e-10 (0 en `mm_pe` a escala 0.05 y 1.0e-11 en la conectada JFM de 31 f); con ambos a la
  vez no hay doble aplicación. Evitar `--forma iso` junto con `PERMEO_ANISO=x`: la matriz es la x, pero el log de P7 dice «ISÓTROPA».
  Con la forma isótropa, ese camino reproduce las corridas originales de `Tarea_5.py` con max|Δ| ≤ 1e-10 (P14: ≤ 1e-11 en 6 de 6
  casos; P15: 11 de 11, aunque la cerrada y la mixta JFM solo sin caché; con caché dan 6.8e-10 y 1.6e-10 por el redondeo de la tabla
  de celda).
- Las cifras de la forma x, con su par isótropo, su estado (resuelto o cota) y sus supuestos, están en
  `tarea_5/resultados_fase3/TABLA_FORMA_X.md`. Figuras: `fig_p14a`, `fig_p14b` y `fig_p15`. A escala 1 y 0.1, F5 da AVISO: las
  diferencias iso frente a x son del modelo homogeneizado fuera de su rango de validez.

## Reproducir

1. **Entorno.** `environment.yml` es para trabajar. Para reproducir y para la regresión, el entorno exacto de las referencias
   (244 paquetes con URL y md5):

   ```bash
   micromamba create -y -p ~/envs/fenicsx-complejo -f regresion/entorno_explicito.txt
   ```

   ```bash
   ~/envs/fenicsx-complejo/bin/python regresion/verificar_entorno.py
   ```

   (Código 0 = idéntico. `regresion/correr.py` usa por defecto `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`; para otra ruta,
   definir `PYTHON_FX`.)
2. **Regresión.** `python3 regresion/comparar.py --todos --correr` (15 referencias, ≈ 2 h con 4 CPU) y
   `bash regresion/verificar_paso_t5.sh <etiqueta>` (Tarea_5.py, C1–C10 y C12–C14, ≈ 7 min; con `completo`, ≈ 96 min). Detalle en
   `regresion/README.md`.
3. **Índice de cifras.** Desde la raíz, unos segundos; escribe `indice_verificar_salida.txt`, y con `--tabla` también reescribe la
   §3 de `INDICE_TESIS.md`:

   ```bash
   ~/envs/fenicsx-complejo/bin/python tarea_5/resultados_fase3/indice_verificar.py --tabla
   ```

4. **Tabla de la forma x** (unos 5 s; falla si contradice al índice):

   ```bash
   ~/envs/fenicsx-complejo/bin/python tarea_5/resultados_fase3/tabla_forma_x.py
   ```

5. **Figuras** (10 scripts, unos 15 s; solo leen CSV versionados; para Times New Roman, `FIGURAS_FUENTE="Times New Roman"`):

   ```bash
   cd tarea_5/resultados_fase3/figuras && for s in fig_*.py; do ~/envs/fenicsx-complejo/bin/python "$s"; done
   ```

## Cómo citar

Los datos de cita están en `CITATION.cff` (autores, versión 1.0, fecha). La versión citada en la tesis es la del tag
**`tesis-v1.0`**: código de cálculo sin cambios desde `75d4a49`, cuya regresión completa dio 33/33 PASA (tag `validado-2026-11-16`).
Los dos tags los crea el autor desde su clon (`PUBLICAR_TESIS.md` §1 y §2). El repositorio es privado y no tiene licencia, porque
`papers/` tiene PDF con derechos de autor. El comité accede por invitación como colaborador o con el archivo del tag sin `papers/`
(`PUBLICAR_TESIS.md` §3). El DOI queda pendiente.
