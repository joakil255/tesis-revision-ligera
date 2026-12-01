# El pico de `dA_por_c0` en `tarea3_rapido.py` (881.8 Hz)

Fecha: 2026-11-11. Rama `verificacion-entorno-p9`, reiniciada desde `main` @ `fdad58a`, con la corrección de `lame` y las referencias regeneradas. Entorno: el de las referencias (hash `9e7c0b9d…4cd0`). Solo lectura sobre `tarea_3/`: los scripts ejecutan, sin modificarlo, el texto de `tarea3_rapido.py` hasta justo antes del barrido (`nF = len(freq)`) y usan sus propias funciones (`ensamblar_sistema`, `resolver`, `sens_rhs`, `calc_R_1`). Escriben solo en `regresion/trabajo/`. Logs en `regresion/logs/diagnostico_c0/`.

## 1. Conclusión

**La derivada está bien. El pico se debe a cómo el script usa la sensibilidad linealizada: extrapola p a +1σ y después evalúa R y A de forma no lineal sobre `p + dp`.** A 2.7 Hz de 881.8 Hz hay una resonancia acústica muy angosta (884.5 Hz). Ahí la extrapolación lineal de p a +0.3 % en c0 casi anula la presión en los micrófonos, y R deja de tener sentido.

El script hace, por parámetro (`tarea3_rapido.py` l. 449–452, y l. 516–518 para A; resumido):

```python
r_ = sens_rhs(key, rel, w_, b, y)               # rhs = -(dA/dθ) x · (rel θ)   ← correcto
resolver(ksp, r_, dwh.x.petsc_vec)              # dp = A⁻¹ rhs: cambio LINEAL de p a +1σ
dRc[key][i] = calc_R_1(p1 + d1, p2 + d2, f) - R0   # R evaluado de forma NO lineal en p + dp
...
Rk = R_m + dR; dA = (1 - np.abs(Rk)**2) - A_m   # A evaluado de forma NO lineal: incluye |dR|²
```

Hay dos defectos, y los dos afectan sobre todo a c0:

1. **R no lineal sobre p linealizado.** R depende solo de H = p2/p1, que no depende de la amplitud del campo. Cerca de una resonancia, c0 cambia mucho la amplitud de p y poco la forma del campo, así que dp ≈ α p. A 881.8 Hz, la extrapolación lineal da α = d1/p1 = −1.023 y d2/p2 = −0.965: `p + dp` queda en el 2.4 % y el 3.6 % de p, y H(p + dp) es ruido. El script obtiene R = −1.17 + 0.97j (|R| = 1.52); resolviendo de nuevo con c0 (1 + σ) sale R = 0.43 + 0.90j (|R| = 0.9995). Linealizando también R, con dR = (∂R/∂H) dH y dH = (d2 p1 − p2 d1)/p1², se obtiene |dR| = 2.496e-2, frente a 2.499e-2 resolviendo de nuevo.
2. **A con el término de segundo orden.** El dR de c0 es casi todo un giro de fase de R (|R| ≈ 1): |dR| ≈ 2.5e-2 en 860–900 Hz, pero A cambia apenas ≈ 4e-6. `1 − |R0 + dR|²` incluye |dR|² ≈ 6e-4, unas 160 veces el cambio real. La forma de primer orden, dA = −2 Re(R0* dR), da +3.902e-6 a 881.8 Hz, frente a +3.897e-6 resolviendo de nuevo.

A 881.8 Hz se combinan los dos: dA_por_c0 = −1.31 (antes de la corrección de `lame`, 0.51, porque la resonancia caía a otra distancia de esa frecuencia). De ahí salen `A_err_std` = 1.31, `R_abs_err_std` = 0.52 y la banda de A en [0, 1] en esa fila. En el resto de las frecuencias, el máximo de `A_err_std` es 2.3e-3.

## 2. Evidencia

### 2.1 Alrededor del pico (`e1_pico_c0.py`, `e1_pico_c0.log`)

σ(c0) = 0.003. "script" = lo que calcula `tarea3_rapido.py`; "lineal" = dR = (∂R/∂H) dH; "completo" = resolver de nuevo con c0 (1 + σ), la definición de `tarea3_diagnostico` (Y(θ + σ) − Y(θ)).

| f [Hz] | \|d1\|/\|p1\| | \|dR\| script | \|dR\| lineal | \|dR\| completo | dA script | dA con \|dR_lin\|² | dA 1er orden | dA completo |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 863.6 | 0.175 | 2.875e-2 | 2.528e-2 | 2.530e-2 | −2.39e-6 | −6.35e-4 | +4.365e-6 | +4.343e-6 |
| 872.7 | 0.265 | 3.222e-2 | 2.512e-2 | 2.515e-2 | −2.23e-5 | −6.27e-4 | +4.115e-6 | +4.101e-6 |
| **881.8** | **1.023** | **1.620** | 2.496e-2 | 2.499e-2 | **−1.307** | −6.19e-4 | +3.902e-6 | +3.897e-6 |
| 890.9 | 0.384 | 1.752e-2 | 2.480e-2 | 2.483e-2 | −2.40e-5 | −6.12e-4 | +3.723e-6 | +3.724e-6 |
| 900.0 | 0.143 | 2.104e-2 | 2.465e-2 | 2.467e-2 | −3.61e-6 | −6.04e-4 | +3.567e-6 | +3.575e-6 |

- **La derivada es correcta.** Con un paso de 1e-6, la sensibilidad del script coincide con la resolución completa con ≤ 3.3e-4 relativo en las cinco frecuencias, y con 1.0e-4 en la validación del propio script a 555 Hz (`Validación sensibilidad [c0]` en `corrida.log`).
- **Resonancia.** Barriendo |p_mic1| en 870–895 Hz cada 0.25 Hz, el máximo está en 884.50 Hz con c0 nominal (5.9 Pa, frente a 0.036 Pa a 881.8 Hz) y en 887.25 Hz con c0 (1 + σ). El corrimiento es de 2.75 Hz (si f_res ∝ c0 se esperaban 2.65 Hz), y el ancho a −3 dB es menor que el paso de 0.25 Hz. El +1σ de c0 corre la resonancia más de diez anchos.
- En la rejilla del CSV (cada 9.09 Hz), R y A varían de forma suave alrededor de la resonancia (\|R\| = 0.99952, 0.99954 y 0.99955 a 872.7, 881.8 y 890.9 Hz), mientras \|p_mic1\| se multiplica por 5. No se midió R en la rejilla fina de 0.25 Hz.

### 2.2 Las seis ramas en 26 frecuencias (`e2_todas_las_ramas.py`, `e2_todas_las_ramas.log`)

En las 26 frecuencias `idx` en que `tarea3_diagnostico` calcula diferencias finitas, cada 4. Esa grilla no incluye 881.8 Hz (índice 86), y por eso la comparación con `diagnostico` de la sección 8 de `regresion/diagnostico_p9/INFORME.md` no podía ver el pico. Error máximo relativo al máximo de la columna "completo":

| Parámetro (σ) | máx \|dp\|/\|p\| | dR script | dR lineal | dA script | dA 1er orden | completo vs `tarea3_diagnostico` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E_s (0.10) | 0.030 | 89 % | 89 % | 115 % | 115 % | 3.7e-9 |
| ν_s (0.02) | 0.006 | 4.7 % | 4.7 % | 10 % | 10 % | 3.3e-8 |
| ρ_s (0.03) | 0.010 | 29 % | 29 % | 31 % | 31 % | 6.8e-11 |
| η_s (0.10) | 0.004 | 11 % | 11 % | 10 % | 10 % | 4.4e-10 |
| ρ0 (0.005) | 0.005 | 0.50 % | 0.004 % | 0.50 % | 0.005 % | 4.7e-9 |
| **c0 (0.003)** | **0.355** | **14 %** | **1.3 %** | **55 %** | **2.6 %** | 1.2e-7 |

- **La resolución completa de `tarea3_rapido` reproduce las columnas de diferencias finitas de `tarea3_diagnostico`** con ≤ 1.2e-7 relativo (las dos referencias son posteriores a la corrección de `lame`). Son dos códigos con el mismo modelo.
- **c0** es la única rama en que la evaluación no lineal empeora mucho el resultado: sube el error de dR de 1.3 % a 14 % y el de dA de 2.6 % a 55 %, aun sin incluir 881.8 Hz. Con `p + dp`, la presión llega a cambiar un 36 % en esta grilla.
- **E_s, ρ_s, η_s y ν_s**: la versión del script y la lineal coinciden entre sí, así que la evaluación no lineal no influye (|dp|/|p| ≤ 3 %). La diferencia con la resolución completa es la no linealidad de R(θ) en un salto de +1σ (+10 % en E corre las resonancias del sólido): derivada × σ frente a salto finito. Es una diferencia de método, no un error; la validación del script a 555 Hz da 8.3e-5 para E_s.

## 3. Alcance

- **`tarea3_rapido.py`:** columnas `dR_abs_por_c0`, `dA_por_c0` y, por la suma en cuadratura, `R_*_err_std`, `A_err_std`, `R_abs_inf/sup` y `A_inf/sup`. En la referencia actual solo 881.8 Hz pasa de 1e-3 (`dA_por_c0`), pero en 860–900 Hz el `dA_por_c0` tiene signo y tamaño equivocados (p. ej. −2.39e-6 frente a +4.34e-6 a 863.6 Hz): son valores chicos frente a las otras contribuciones, pero no son confiables.
- **El mismo patrón** `calc_R_1(p1 + d1, p2 + d2, f) − R0` está en `tarea3_materiales.py` (las dos copias, l. 559 y 751), `tarea_4/Tarea_4.py` y `tarea3_biot.py` (l. 502) y `tarea_5/Tarea_5.py` (l. 431, `reflexion(p1 + d1, p2 + d2, …)`). En sus referencias no hay un pico parecido (máximo de \|dA_por_*\| entre 7e-3 y 5.5e-2, con A de hasta 0.56), pero no se verificó cada rama: el riesgo existe donde un parámetro corra una resonancia angosta del aire (c0 y, en los fluidos equivalentes, los parámetros que fijan el número de onda).
- **`tarea3_diagnostico.py`, `tarea3_err.py` y `Tarea_3.py`** no tienen este defecto: resuelven de nuevo (diferencias finitas).
- **Observación aparte, sin investigar:** en `Tarea_3.py`, `dA_por_c0` crece de forma monótona hasta 7.4e-2 a 2500 Hz (con A = 6.5e-3; \|R\| baja 0.038), en las últimas muestras de su grilla de sensibilidad (las intermedias se interpolan). Es una resolución completa, no una linealización. Probablemente se debe a que la simulación usa c0 (1 + σ) mientras el procesamiento de dos micrófonos usa el c0 nominal, cerca del límite superior del método, pero no se comprobó.

## 4. Recomendación (no aplicada)

1. En `tarea3_rapido.py` (y en `tarea3_materiales.py`, que tiene el mismo bloque), **linealizar también R y A**:

   ```python
   H = p2 / p1
   dH = (d2 * p1 - p2 * d1) / p1**2
   k_ = 2 * np.pi * f / c0
   dRc[key][i] = (np.exp(1j*k_*sep_mic) - np.exp(-1j*k_*sep_mic)) / (np.exp(1j*k_*sep_mic) - H)**2 * np.exp(2j*k_*x_1) * dH
   ...
   dA = -2 * (np.conj(R_m) * dR).real          # en lugar de (1 - |R_m + dR|^2) - A_m
   dRabs = (np.conj(R_m) * dR).real / np.abs(R_m)
   ```

   Es la definición coherente de "sensibilidad de primer orden", que es lo que el comentario del script dice calcular. Con eso, c0 queda a 1.3 % (dR) y 2.6 % (dA) de la resolución completa en las 26 frecuencias, y a 0.1 % en dA en el pico. Cambia las columnas de sensibilidad de `tarea3_rapido` (R y A no se mueven): hay que regenerar su referencia en un commit aparte.
2. **O bien**, si se quiere la misma definición que `tarea3_diagnostico` (salto finito +1σ, que en E_s y ρ_s difiere 30–115 % de la derivada), resolver de nuevo con el parámetro desplazado, al menos para c0. Cuesta una factorización por parámetro y por frecuencia.
3. Antes de tocar `tarea3_materiales.py`, `Tarea_4.py`, `tarea3_biot.py` y `Tarea_5.py`, medir con un script como `e2_todas_las_ramas.py` si alguna de sus ramas está afectada, porque cada cambio regenera sus referencias.
4. En cualquier caso, decidir cuál es la definición de "+1σ" que se quiere informar (derivada × σ o salto finito), porque hoy los scripts del repo usan las dos.

## 5. Reproducir

```bash
$PYTHON_FX regresion/diagnostico_c0/e1_pico_c0.py
```

```bash
$PYTHON_FX regresion/diagnostico_c0/e2_todas_las_ramas.py
```

e1 tarda ≈ 2 min y e2 ≈ 11 min (4 CPU, sin otras corridas).

## 6. Linealización aplicada (2026-11-11)

A pedido del usuario se aplicó la recomendación 1 en `tarea3_rapido.py` y en `tarea3_materiales.py` (las dos copias, que siguen idénticas), en todos los caminos: el elástico y el de fluido equivalente, que usa el material por defecto. Se agrega `dR_lineal(p1, p2, d1, d2, f)` junto a `calc_R_1` (dR = (∂R/∂H) dH, con el mismo regularizador 1e-15), que reemplaza a `calc_R_1(p1 + d1, p2 + d2, f) − R0` en el barrido y en la validación. En el posprocesamiento, `d|R| = Re(R* dR)/|R|` y `dA = −2 Re(R* dR)`. Se comprobó `dR_lineal` contra una diferencia centrada de `calc_R_1` en 200 casos al azar: máximo error relativo 3.2e-8. **Las referencias no se regeneraron.** Logs en `regresion/logs/linealizacion_RA/`; resumen en `verificar_linealizacion.log`.

| Corrida | R y A | Columnas de sensibilidad |
| --- | --- | --- |
| `tarea3_rapido` (`comparar.py --correr`) | **PASA**: \|R\|, fase y A = 0 | `dA_por_c0`: máximo 1.307 → 1.73e-5; a 881.8 Hz, −1.307 → **+3.902e-6** (resolución completa: +3.897e-6), `A_err_std` 1.31 → 1.7e-4, banda de A [0, 1] → [7.5e-4, 1.1e-3]. Frente a las diferencias finitas de `tarea3_diagnostico` en 26 frecuencias: c0 de 55 % a 2.6 %, ρ0 de 0.50 % a 0.005 %; el resto, sin cambio (sigue la diferencia de método de la sección 2.2). Las demás columnas cambian ≤ 0.5 %. |
| `tarea3_materiales`, granular por defecto (`comparar.py --correr`) | **PASA**: 0 | Cambios grandes: `dA_por_rho0`, máximo 1.07e-2 → 1.45e-3; `gamma` 2.23e-3 → 7.35e-4; `P_0` 2.38e-3 → 8.52e-4; `phi` 1.74e-2 → 1.19e-2; `A_err_std`, máximo 2.31e-2 → 1.77e-2. |
| `tarea3_materiales`, EPDM (copias en `regresion/trabajo/`, `correr_materiales_epdm.sh ee79411`) | iguales | `dA_por_c0`, máximo 2.89e-3 → 2.46e-5; el resto ≤ 0.4 %. |

**Comprobación independiente del camino granular** (`e3_materiales_granular.py`, `e3_materiales_granular.log`). En una copia de `tarea3_materiales.py` que, en las 100 frecuencias y para los 8 parámetros, calcula la sensibilidad lineal y además vuelve a resolver con el parámetro a +1σ. Error máximo relativo al máximo de la resolución completa:

| Parámetro (σ) | máx \|dp\|/\|p\| | dA anterior | dA actual | d\|R\| anterior | d\|R\| actual |
| --- | ---: | ---: | ---: | ---: | ---: |
| a (0.05) | 0.096 | 15 % | 1.3 % | 15 % | 1.6 % |
| φ (0.05) | 0.197 | 69 % | 5.6 % | 71 % | 5.1 % |
| ρ0 (0.005) | 0.298 | **642 %** | 1.4 % | 637 % | 1.4 % |
| η (0.01) | 0.009 | 1.5 % | 0.12 % | 1.5 % | 0.16 % |
| κ (0.01) | 0.001 | 0.10 % | 0.004 % | 0.11 % | 0.006 % |
| c_p (0.005) | 0.0006 | 0.05 % | 0.002 % | 0.06 % | 0.003 % |
| γ (0.003) | 0.181 | **352 %** | 0.9 % | 352 % | 0.9 % |
| P0 (0.003) | 0.182 | **314 %** | 0.8 % | 312 % | 0.8 % |

En el modelo granular, ρ0, γ y P0 fijan la velocidad del sonido en el aire y en el poro, así que corren resonancias del tubo, igual que c0 en el modelo elástico. Con la versión anterior, sus columnas estaban dominadas por el mismo defecto. El `dA_por_*` que escribe el script modificado coincide con la versión "actual" de la comprobación con ≤ 5e-13.

**Referencias regeneradas (commit aparte):** `crear_referencias.py tarea_3/tarea3_rapido.py tarea_3/tarea3_materiales.py`, con las corridas `comparar_20261111T175658Z` y `…T175803Z` (código `385bbbc`). Cambian solo las columnas de sensibilidad e incertidumbre (21 en `tarea3_rapido` y 25 en `tarea3_materiales`); las demás, incluidas R, A, p_mic, H12, Zs y las propiedades del material, quedan idénticas bit a bit, y los CSV de parámetros no cambian (`regresion/logs/linealizacion_RA/columnas_cambiadas.log`). Corridas nuevas de los dos scripts contra sus referencias nuevas dan \|R\|, fase y A = 0, y ≤ 1.3e-10 en las demás columnas (último dígito impreso). `Tarea_4.py`, `tarea3_biot.py` y `Tarea_5.py` tienen el mismo patrón y no se tocaron; viendo lo que pasó en el camino granular, conviene medirlos con una comprobación como `e3_materiales_granular.py`.
