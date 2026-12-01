# Diagnóstico de P9/P11: la sensibilidad con `fem.Constant` no reproduce el barrido principal

Fecha: 2026-11-11. Rama `verificacion-entorno-p9`, desde `main` @ `444b457`. Entorno: el de las referencias (`regresion/verificar_entorno.py` → ENTORNO OK, hash `9e7c0b9d…4cd0`). Solo lectura sobre `tarea_3/`: los scripts de diagnóstico ejecutan el texto de `tarea3_diagnostico.py` / `tarea3_err.py` sin modificarlo (ver `modelo.py`) y escriben solo en `regresion/trabajo/` (ignorado por git). Logs en `regresion/logs/diagnostico_p9/`.

## 1. Conclusión

**La causa no es el condicionamiento ni la diferencia entre `fem.Constant` y constantes compiladas. Es un error de programación: en `barrido_sens` los parámetros de Lamé quedan intercambiados.**

```python
def lame(E_s_, nu_s_, eta_s_):
    E_ = E_s_ * (1 + 1j * eta_s_)
    return E_ * nu_s_ / ((1 + nu_s_) * (1 - 2 * nu_s_)), E_ / (2 * (1 + nu_s_))   # devuelve (lambda, mu)
...
        mu_, lm_ = lame(val['E_s'], val['nu_s'], val['eta_s'])                       # lo lee como (mu, lambda)
        mu_c.value = mu_; lm_c.value = lm_
```

(`tarea3_diagnostico.py` l. 298–300 y 334; `tarea3_err.py` l. 298–300 y 334; también l. 428 de `tarea3_diagnostico.py`, en `resolver_diag`.) El barrido principal usa `mu_s` y `lmbda_s` compilados en el orden correcto. Con ν = 0.45, λ = 9.0 μ, así que la forma de sensibilidad describe otro sólido (un sólido isótropo con E' = 3.26e7 Pa = 6.5 E y ν' = 0.05, en vez de E = 5.0e6 Pa y ν = 0.45; sección 4). Por eso:

- la "verificación" del propio script (p_mic1 a 100 Hz) da 6.62e-5 en `tarea3_diagnostico` y 2.59e-8 en `tarea3_err`;
- la diferencia de línea base varía de forma suave y estructurada con la frecuencia, no como ruido: en `diagnostico`, entre 6.1e-5 (282 Hz) y 7.75e-3 (900 Hz), con una meseta de 1.7e-3 a 1.9e-3 entre 350 y 680 Hz y un máximo cerca de 900 Hz; en `err`, entre 1.7e-8 (173 Hz) y 1.01e-4 (1000 Hz). Es lo que corresponde a un sólido distinto;
- en `tarea3_err` (η = 2000, columna casi rígida: |E(1 + jη)| ≈ 1e10 Pa) el sólido pesa poco en R y la diferencia es 77 veces menor;
- es idéntica en todas las corridas (P11): es determinista. Las corridas de esta sesión (`regresion/logs/comparar_20261111T035644Z/tarea_3__tarea3_diagnostico.log` y `…T044943Z/tarea_3__tarea3_err.log`) vuelven a imprimir 6.62e-05 / 7.75e-03 y 2.59e-08 / 1.01e-04.

Con las constantes fijadas en el orden correcto, la forma con `fem.Constant` reproduce el barrido principal a nivel de redondeo (|dR| ≤ 2.4e-13 en `diagnostico` y ≤ 2.2e-12 en `err`, en las 26 frecuencias de la sensibilidad), y la forma principal con λ y μ compilados intercambiados reproduce la línea base del script (|dR| ≤ 7.1e-13 y ≤ 1.0e-11).

El patrón `mu_, lm_ = lame(...)` está también en `tarea3_rapido.py` (l. 276 y 390) y en `tarea3_materiales.py` (l. 383 y 490, las dos copias), **donde alimenta el barrido principal**: ver sección 5.

## 2. Hipótesis de partida y cómo se puso a prueba

Hipótesis (P11): "formas con `fem.Constant` frente a constantes compiladas en un sistema FSI mal condicionado". Si fuera cierta, (i) las matrices de las dos formas diferirían en el redondeo (‖ΔA‖/‖A‖ ~ 1e-16) y (ii) el sistema amplificaría ese redondeo hasta |dR| ~ 1e-2, de modo que cualquier otra perturbación del mismo tamaño (otro orden de operaciones, otro pivoteo de MUMPS, ruido de 1e-14 en las entradas) también movería R en ~1e-2. Ninguna de las dos cosas pasa.

La pista salió de una bisección del estado (`e0_estado.py`, `regresion/logs/diagnostico_p9/e0_estado.log`). Con las `fem.Constant` en sus valores iniciales (`fem.Constant(mu_s)`, `fem.Constant(lmbda_s)`), sin llamar a `barrido_sens`, la forma de sensibilidad reproduce p_mic1 a 100 Hz con 3.78e-15. En cambio, `barrido_sens(nominal, …)` da 6.62e-05 con cualquier estado previo: sin barrido principal y con solo `A.destroy()`; después de una resolución a 1000 Hz; después de otra llamada a `barrido_sens`, y después de 10 resoluciones. Con el barrido completo de 100 frecuencias, que es el orden del script, da el mismo valor del log de referencia. La forma principal resuelta otra vez da 0 en todos los casos. La diferencia está, entonces, en los valores que `barrido_sens` asigna a las constantes, no en el estado del programa ni en el solver.

## 3. Evidencia

Frecuencias: 100 Hz (la de la verificación del script) y las tres de mayor |dR| en la referencia: 900, 863.6 y 1000 Hz (`diagnostico`) y 1000, 972.7 y 900 Hz (`err`). "Forma del script" = `a_sens` con las constantes como las deja `barrido_sens`.

### (a) Condicionamiento y residuo (`e1_condicionamiento.py`)

Análisis de error de MUMPS (ICNTL(11) = 1) y residuo en las 4 frecuencias de cada variante, para la forma principal y la del script (rangos sobre las frecuencias y las dos formas):

| Magnitud | `diagnostico` (η = 0.12) | `err` (η = 2000) |
| --- | --- | --- |
| residuo relativo ‖Ax − b‖/‖b‖ | 1.1e-13 – 4.3e-12 | 4.4e-13 – 4.8e-12 |
| error hacia atrás omega1 / omega2 | 4.8e-16 – 1.9e-14 / ≤ 1.2e-21 | 3.9e-16 – 1.3e-13 / ≤ 5.5e-24 |
| cond1 / cond2 (estimaciones de MUMPS) | 3.3e3 – 8.1e4 / 7.4e8 – 3.3e10 | 3.3e3 – 8.1e4 / 5.2e8 – 3.1e11 |
| cota del error hacia adelante (omega1·cond1 + omega2·cond2) | 8.0e-12 – 2.9e-10 | 3.2e-11 – 5.2e-10 |
| entradas de A × (1 + 1e-14 r): \|dR\| | ≤ 5.9e-12 | ≤ 5.8e-12 |
| entradas de A × (1 + 1e-10 r): \|dR\| | ≤ 5.8e-8 | ≤ 5.8e-8 |
| amplificación empírica \|Δp_mic1\|/ε | 7 – 360 | 5 – 370 |
| \|dR\| que hay que explicar | 7.75e-3 | 1.01e-4 |

cond2 (en norma, sin escalar) es grande, de 5e8 a 3e11 (‖A‖∞ = 2.9e6 en `diagnostico` y 5.8e9 en `err`, por el bloque elástico), pero cond1 (la estimación por componentes, que junto con omega1 acota el error de la solución de MUMPS) es de solo 3e3 a 8e4. MUMPS resuelve con error hacia atrás por componentes de ≤ 1.3e-13, y la cota del error hacia adelante es ≤ 5.2e-10: siete órdenes por debajo de |dR| = 7.75e-3. El experimento directo concuerda: ruido relativo de 1e-14 en cada entrada de A mueve R en ≤ 5.9e-12. El sistema no amplifica el redondeo hasta 1e-2. Además, activar el análisis de error no cambia la solución (p_mic1 bit a bit igual). Logs: `e1_condicionamiento_{diagnostico,err}.log`.

### (b) Misma ensambladura, otro orden de operaciones (`e2_orden_operaciones.py`)

Base: forma principal del script. Máximo en las 4 frecuencias de cada variante:

| Prueba | `diagnostico`: p_mic1 rel / \|dR\| | `err`: p_mic1 rel / \|dR\| | ‖A − A_base‖_F / ‖A_base‖_F |
| --- | --- | --- | --- |
| B1 misma A y b, otro KSP | 0 / 0 (bit a bit) | 0 / 0 (bit a bit) | 0 |
| B2 incógnitas permutadas al azar (P A Pᵀ) | 6.0e-14 / 5.9e-14 | 1.9e-13 / 1.3e-12 | — (misma A) |
| B3 misma forma con otro orden de operaciones (compilada) | 7.0e-14 / 3.5e-14 | 4.6e-13 / 3.3e-12 | 1.5e-17 / 1.2e-16 |
| B4 `fem.Constant` en el orden correcto (la hipótesis de P11) | 3.6e-14 / 1.3e-13 | 3.1e-13 / 2.2e-12 | 2.3e-16 / 2.0e-16 |
| **B5 `fem.Constant` como las fija `barrido_sens`** | **2.9e-2 / 7.75e-3** | **1.05e-4 / 1.01e-4** | **1.4–1.5** |

B5 reproduce exactamente los números del script: p_mic1 rel = 6.62e-05 a 100 Hz y |dR| = 7.75e-03 a 900 Hz (`diagnostico`); 2.59e-08 a 100 Hz y 1.01e-04 a 1000 Hz (`err`). La matriz de B5 no difiere de la principal en el redondeo sino en O(1). Reordenar las operaciones o tratar las constantes como `fem.Constant` (B2–B4) cambia R en ≤ 3.3e-12: de ocho a diez órdenes de magnitud por debajo de B5 en `diagnostico` y de siete a ocho en `err`.

### (c) Opciones de MUMPS (`e3_opciones_mumps.py`)

Misma A y mismo b, resueltos con 14 configuraciones de MUMPS distintas de la del script (ICNTL(14) = 100, ordenamiento METIS, INFOG(7) = 5). Se verificó en cada caso que MUMPS aplicó la opción (valor leído de la matriz factorizada, y el ordenamiento realmente usado en INFOG(7)). Máximo en las 4 frecuencias:

| Opciones | `diagnostico`: \|dR\| principal / sens | `err`: \|dR\| principal / sens |
| --- | --- | --- |
| ordenamiento ICNTL(7) = 0, 2, 3, 4, 5, 6 (AMD, AMF, SCOTCH, PORD, METIS, QAMD); escalado ICNTL(8) = 7, 77; ICNTL(6) = 0, 7; refinamiento ICNTL(10) = 3; umbral de pivoteo CNTL(1) = 0.1, 0.5 | ≤ 3.4e-12 (ambas) | ≤ 4.5e-12 (ambas) |
| sin escalado, ICNTL(8) = 0 | 1.3e-9 / 3.1e-8 (residuo 4e-7 a 1e-5) | 3.8e-7 / 3.3e-6 (residuo 1.4e-3 a 4.4e-2) |
| **diferencia entre las dos formas del script** | **7.75e-3** | **1.01e-4** |

Con el escalado activo (el valor por defecto, que usa el script), ninguna opción mueve R más de 4.5e-12: la diferencia entre las dos formas es 7 a 9 órdenes de magnitud mayor que cualquier efecto del ordenamiento, el pivoteo o el refinamiento. El único caso sensible es quitar el escalado: en `err` (η = 2000, ‖A‖∞ = 5.8e9 en el bloque elástico) el residuo sube a 4.4e-2 y R se mueve 3.3e-6. Eso confirma que el escalado de MUMPS es necesario, pero aun así queda 30 veces por debajo de la diferencia entre las formas, y en `diagnostico`, 2.5e5 veces. Ninguna opción acerca la forma del script a la principal. Logs: `e3_opciones_mumps_{diagnostico,err}.log`.

### (d) Confirmación directa (`e4_confirmar_lame.py`)

En las 26 frecuencias `idx` de la sensibilidad, con L0 = `barrido_sens(nominal)` del script tal cual, P = forma principal, Px = forma principal con `mu_s` ↔ `lmbda_s` compiladas, Sc = forma con `fem.Constant` en el orden correcto (máximos sobre las 26 frecuencias; tabla completa en los logs):

| Magnitud | `diagnostico` | `err` |
| --- | --- | --- |
| \|R(L0) − R(P)\| (lo que el script llama "diferencia de línea base") | 7.752268e-3 | 1.008877e-4 |
| diferencia relativa con la columna `dif_linea_base_sens_vs_principal_R` de la referencia | ≤ 2.7e-11 | ≤ 4.3e-11 |
| **\|R(L0) − R(Px)\|**: la línea base del script es la forma principal con λ y μ intercambiados | **≤ 7.1e-13** | **≤ 1.0e-11** |
| **\|R(Sc) − R(P)\|**: con el orden correcto, `fem.Constant` reproduce el barrido principal | **≤ 2.4e-13** | **≤ 2.2e-12** |
| "verificación" del script (p_mic1 a 100 Hz) con el orden correcto, contra el CSV de referencia | 6.2e-12 (el script imprime 6.62e-05) | 4.3e-12 (el script imprime 2.59e-08) |

El log muestra los valores: `lame(nominal)` = (1.551724e7 + 1.862069e6 j, 1.724138e6 + 2.068966e5 j) = (λ, μ), idénticos a `lmbda_s` y `mu_s` compilados, y después de `barrido_sens` queda `mu_c` = 1.551724e7 + 1.862069e6 j (= λ) y `lm_c` = 1.724138e6 + 2.068966e5 j (= μ). Los residuos de P y Px son 1e-13 a 5e-11 en todas las frecuencias. Logs: `e4_confirmar_lame_{diagnostico,err}.log`.

## 4. Qué sólido describe la forma intercambiada

Con λ' = μ y μ' = λ (el factor complejo 1 + jη es común a los dos): para E = 5.0e6 Pa y ν = 0.45, λ = 1.552e7 Pa y μ = 1.724e6 Pa (λ/μ = 9.0). El sólido isótropo con (λ', μ') = (1.724e6, 1.552e7) Pa tiene E' = μ'(3λ' + 2μ')/(λ' + μ') = 3.26e7 Pa = 6.5 E y ν' = λ'/(2(λ' + μ')) = 0.050 (`regresion/logs/diagnostico_p9/comparar_rapido_diagnostico.log`). Es un sólido 6.5 veces más rígido y casi sin efecto de Poisson: no es una perturbación pequeña del nominal, y cada "+1σ" de la sensibilidad se aplicó sobre él.

## 5. Alcance: qué resultados de producción afecta

| Script | Dónde | Efecto |
| --- | --- | --- |
| `tarea3_diagnostico.py` | `barrido_sens` (l. 334) y `resolver_diag` (l. 428) | R, A y p_mic del barrido principal **correctos**. Las columnas de incertidumbre (`*_err_std`, bandas, `dR_abs_por_*`, `dA_por_*`) y `dif_linea_base_sens_vs_principal_R` se calcularon con el sólido intercambiado; el bloque DIAGNÓSTICO (piso numérico y barrido de η_s) también. |
| `tarea3_err.py` | `barrido_sens` (l. 334) | Igual: barrido principal correcto; sensibilidades del sólido intercambiado. |
| `tarea3_err_prueba.py` | `barrido_sens` (l. 334) | Definida pero sin uso: sus llamadas (l. 371–391) están comentadas. Sin efecto mientras sigan así. (Archivo eliminado en la limpieza de variantes (rama `claude/limpieza-variantes-dptt15`, `regresion/logs/limpieza_variantes/`).) |
| `tarea3_rapido.py` | `fijar_parametros` (l. 276), usada en el barrido principal; `sens_rhs` (l. 390) | **El barrido principal usa λ y μ intercambiados.** Su R de referencia coincide con la línea base de sensibilidad de `tarea3_diagnostico` (mismo η_s = 0.12): \|R_rápido − R_diag\| en las 26 frecuencias de `idx` es igual a la columna `dif_linea_base_sens_vs_principal_R` de `tarea3_diagnostico` con diferencia máxima 1.0e-11 (las 11 cifras del CSV), y A difiere hasta 1.5e-2 en valor absoluto (A de `tarea3_diagnostico` ≤ 4.3e-3). Esto explica también P3: `tarea3_rapido.py` no da los mismos resultados que `tarea3_diagnostico.py`. `sens_rhs` usa el mismo desempaquetado, pero **no** era coherente con el modelo intercambiado: la rama `E_s` sí (escala `mu_` y `lm_` tal como se ensamblaron), pero las ramas `nu_s` y `eta_s` aplican fórmulas explícitas de ∂μ y ∂λ (p. ej. ∂μ/∂η = jE/(2(1+ν))) al bloque que llevaba el otro parámetro. (Corregido el 2026-11-11: en la primera versión de este informe se afirmaba, por una lectura incompleta del código, que era coherente.) |
| `tarea3_materiales.py` (`tarea_3/` y `tarea_4/`) | `fijar_parametros` (l. 383), barrido principal; `sens_rhs` (l. 490) | Igual que `tarea3_rapido.py`, **solo con materiales `modelo='elastico'`** (EPDM, silicona, poliuretano, corcho, resina). El material por defecto (`esferas_vidrio_0.5mm`, granular) y la referencia de regresión no pasan por ahí. |
| `Tarea_3.py` | l. 326–329 | Correcto: arma `lmbda_s` y `mu_s` con nombres explícitos y vuelve a resolver; por eso su verificación da 0. |

La comparación `tarea3_rapido` ↔ `tarea3_diagnostico` sale solo de los CSV de referencia (comando en la sección 7).

## 6. Recomendación

**Estado (2026-11-11):** el punto 1 se aplicó a pedido del usuario, en el commit siguiente al de este informe (sección 8); las referencias **no** se regeneraron. Los puntos 2 a 4 siguen sin aplicar.

1. **Corregir el desempaquetado** en todos los lugares de la sección 5 (`tarea3_diagnostico.py` l. 334 y 428; `tarea3_err.py` y `tarea3_err_prueba.py` l. 334; `tarea3_rapido.py` l. 276 y 390; `tarea3_materiales.py` l. 383 y 490 en las dos copias): `lm_, mu_ = lame(...)` (o devolver un `dict`/`namedtuple` con nombres). Es un cambio de resultado intencional: según `regresion/README.md` sección 7, hay que volver a correr y regenerar, en un commit aparte que lo explique, las referencias de `tarea3_diagnostico` y `tarea3_err` (cambian solo las columnas de sensibilidad y `dif_linea_base…`; R y A no deberían moverse: la prueba de regresión debe seguir pasando en |R|, fase y A) y de `tarea3_rapido` (cambian R y A: la prueba debe fallar, y después de revisar se regenera). `tarea3_materiales` no cambia con el material por defecto, pero conviene agregar a la regresión un caso elástico (p. ej. `MATERIAL=EPDM`) antes de corregirlo.
2. **Después de corregir**, la verificación del script debería dar ≤ 1e-12 (B4 da 3.8e-15 a 100 Hz); se puede bajar el umbral de las ADVERTENCIAS de 1e-6 a ~1e-10, como en `Tarea_3.py`, para que un error así no vuelva a pasar como "condicionamiento".
3. **No hace falta cambiar el solver**: el sistema no está mal condicionado para estas magnitudes (secciones 3a y 3c), y no se justifican refinamiento iterativo ni otro ordenamiento. Conviene **no desactivar el escalado de MUMPS** (ICNTL(8), activo por defecto): sin él, con η_s grande el residuo sube a ~1e-2 (sección 3c).
4. Actualizar P3, P9 y P11 de `regresion/HOJA_DE_RUTA_REFERENCIAS.md` con esta causa (aquí solo se agregó la referencia a este informe).

## 7. Reproducir

Con el Python del entorno de las referencias, desde la raíz del repo. Tiempos medidos con la máquina cargada por otras corridas, por variante: e1 ≈ 14 min; e2 ≈ 9 min; e3 ≈ 36 min; e4 ≈ 37 min.

```bash
$PYTHON_FX regresion/diagnostico_p9/e4_confirmar_lame.py diagnostico
```

Lo mismo con `err`, y con `e1_condicionamiento.py`, `e2_orden_operaciones.py` y `e3_opciones_mumps.py`; `e0_estado.py todas` (solo `diagnostico`). La comparación de la sección 5 entre `tarea3_rapido` y `tarea3_diagnostico` no necesita correr nada:

```bash
$PYTHON_FX regresion/diagnostico_p9/comparar_rapido_diagnostico.py
```

## 8. Corrección aplicada (2026-11-11)

A pedido del usuario se aplicó la recomendación 1: `mu_, lm_ = lame(...)` → `lm_, mu_ = lame(...)` en las 10 líneas afectadas: `tarea3_diagnostico.py` l. 334 y 428; `tarea3_err.py` y `tarea3_err_prueba.py` l. 334; `tarea3_rapido.py` l. 276 y 390; `tarea3_materiales.py` l. 383 y 490, en `tarea_3/` y en `tarea_4/` (las copias siguen idénticas). No cambia nada más. **Las referencias no se regeneraron.** Logs en `regresion/logs/correccion_lame/`; resumen en `verificar_correccion.log`, que produce `verificar_correccion.py`.

| Script | `comparar.py --correr` contra la referencia anterior | Qué cambió |
| --- | --- | --- |
| `tarea3_diagnostico.py` | **PASA** (\|R\|, fase y A: 0) | Verificación impresa 6.62e-05 → **3.78e-15**; diferencia de línea base 7.75e-03 → **2.39e-13**; sin ADVERTENCIA. Cambian las columnas de sensibilidad (p. ej. máx `A_err_std` 1.27e-2 → 1.74e-3). |
| `tarea3_err.py` | **PASA** (\|R\|, fase y A: 0) | Verificación 2.59e-08 → **7.87e-22**; línea base 1.01e-04 → **2.24e-12**; máx `A_err_std` 9.9e-6 → 3.1e-5. |
| `tarea3_rapido.py` | **FALLA (esperado)**: \|R\| 7.6e-3 rel., A hasta 6.7 rel. | R y A cambian (máx \|dR\| = 7.96e-3, \|dA\| = 1.50e-2). Ahora **coincide con `tarea3_diagnostico`** en las 100 frecuencias: \|dR\| ≤ 1.0e-11 y \|dA\| ≤ 1.5e-13 (las 11 cifras del CSV). Son dos códigos distintos (sistema reducido y formas K/M separadas frente a formas monolíticas), con la misma física. Antes diferían en 7.96e-3. |
| `tarea3_materiales.py` (material por defecto, granular) | **PASA** (0) | Nada, como se esperaba. |
| `tarea3_materiales.py` con `MATERIAL = 'EPDM'` (copia en `regresion/trabajo/`, `correr_materiales_epdm.sh`) | — (sin referencia) | máx \|dR\| = 9.0e-3; A máx 1.84e-2 → 5.48e-3. Su maquinaria elástica es la misma que la de `tarea3_rapido.py`, validada arriba. El control η = 0 (A ≈ 0) pasa antes y después: no distingue el error. |
| `tarea3_err_prueba.py` | sin referencia | La función corregida no se llama (líneas comentadas). (Archivo eliminado en la limpieza de variantes (rama `claude/limpieza-variantes-dptt15`, `regresion/logs/limpieza_variantes/`).) |

Con la corrección, la sensibilidad linealizada de `tarea3_rapido.py` (`sens_rhs`) queda coherente con el modelo en las seis ramas.

**Pendiente nuevo, previo a la corrección (no se tocó; investigado en `regresion/diagnostico_c0/INFORME.md`, P13):** en `tarea3_rapido.py`, la columna `dA_por_c0(+1sigma)` tiene un pico aislado a 881.8 Hz: −1.31 después de la corrección y 0.51 en la referencia anterior. La mediana en las 100 frecuencias es 1.4e-6, y `tarea3_diagnostico`, con diferencias finitas, da como máximo 1.6e-5. Un cambio de A de orden 1 por un +0.3 % en c0 no es físico: hay que revisar la rama `c0` de `sens_rhs` (l. 409–410) o la linealización en esa frecuencia. Las otras ramas difieren de las diferencias finitas de `tarea3_diagnostico` entre 16 % y 133 % del máximo (sección 3 de `verificar_correccion.log`): son métodos distintos (derivada frente a salto de +1σ), y no se investigó más.

**Referencias regeneradas (2026-11-11, commit aparte):** `crear_referencias.py tarea_3/tarea3_err.py tarea_3/tarea3_diagnostico.py tarea_3/tarea3_rapido.py`, con las corridas de esta sección como origen (`CUBIERTOS`: `comparar_20261111T152424Z`, `…T152419Z`, `…T151825Z`; commit del script `ed51c02`). En `tarea3_diagnostico` y `tarea3_err` cambian solo las 22 columnas de sensibilidad e incertidumbre; las otras 18 (f, p_mic, H12, R, A) quedan idénticas bit a bit. En `tarea3_rapido` cambian las 38 columnas salvo f (`regresion/logs/correccion_lame/columnas_cambiadas.log`). Los CSV de parámetros no cambian. Una corrida nueva de `tarea3_rapido` contra su referencia nueva da \|R\|, fase y A = 0: el piso de ruido sigue en 0 y la tolerancia de 1e-10 vale (`comparar_nueva_ref_tarea3_rapido_correr.log`). El `tiempo_s` de las tres referencias se midió con la máquina cargada: `diagnostico` y `err` corrieron en paralelo (4237 s y 3932 s, frente a 2290 s y 2010 s antes), y `rapido` junto con ellas (247 s; solo tarda 68 s).
