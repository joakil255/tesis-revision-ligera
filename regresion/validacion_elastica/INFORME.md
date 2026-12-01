# Validación independiente del camino elástico de `tarea_3`: informe

Rama `validacion-elastica` (2026-11-12/13). Plan, decisiones y tiempos: [`HOJA_DE_RUTA.md`](HOJA_DE_RUTA.md). Derivaciones: [`DERIVACION.md`](DERIVACION.md). No se editó ningún script de producción (`tarea_3/`, `tarea_4/`, `tarea_5/`) ni ninguna referencia: `git diff origin/main -- tarea_3 tarea_4 tarea_5 regresion/referencias regresion/referencias_tarea5` está vacío.

## 1. Conclusión

El camino elástico de `tarea3_rapido.py` está **validado contra referencias que no salen de su propio código**. La validación cubre la ley constitutiva λ, μ con pérdidas, su conexión con la forma variacional, el sistema u–p acoplado (incluido el acople de interfaz) y la extracción de R con dos micrófonos. Las pruebas son tres:

- **A**: el FEM completo, en una losa 1D, contra la solución analítica.
- **B**: la conservación de la energía en el sistema discreto, en la losa y en las 3 columnas de producción.
- **C**: la ley constitutiva y su conexión, sin FEM.

Las tres **pasan** con λ y μ correctos y **fallan** con λ y μ intercambiados. Ese es el error que ocurrió en 2026-11 y que ninguna prueba anterior detectó.

Antes, todas las pruebas del camino elástico comparaban el código consigo mismo o con otra variante de la misma formulación. Lo mismo vale para el control con η_s = 0, que da A ≈ 0 sea cual sea el par (λ, μ) (inventario en `HOJA_DE_RUTA.md`, 0.2). La validación 6b de `tarea_4` no pasa por el código de `tarea_3`: usa `tarea3_biot.py` y `biot_coeficientes.marco()`.

## 2. Qué se validó, contra qué y con qué tolerancia

| | Qué prueba | Referencia independiente | Tolerancia y justificación |
| --- | --- | --- | --- |
| **A** | Ley + ensamblado u–p + acople + micrófonos, en una losa elástica de 0.05 m a todo el ancho del tubo, con deslizamiento lateral y pared rígida detrás | Z = −j √(ρ_s M) cot(k_s d), M = λ + 2μ, R = (Z − ρ0c0)/(Z + ρ0c0) (`DERIVACION.md` 3; `referencia_losa.py`, solo numpy) | Regla fijada antes de mirar el veredicto y ajustada con el usuario (sec. 4): (i) el error baja con la malla, con orden ≥ 2 entre las mallas extremas 1.5 y 0.7 y en los pares 1.0–0.7 y 0.7–0.5; (ii) tolerancia en la malla de producción (1.0) = error medido con la malla un nivel más gruesa (1.5): **\|dR\| ≤ 1.22e-3, \|dA\| ≤ 1.16e-4**; (iii) la tolerancia queda al menos 10 veces bajo el efecto de λ↔μ (margen medido: 17 en dR, 100 en dA) |
| **B1** | Acople de interfaz: potencia del pistón = potencia disipada, esta última calculada con la `sigma` del código | Identidad que el sistema discreto cumple **exactamente** con cualquier malla (`DERIVACION.md` 4.1) | **1e-9 relativa**: el residuo medido es de 1.9e-13 a 3.7e-10 (solver y redondeo); un error de acople sería de orden 1 |
| **B2** | Ley constitutiva tal como se ensambló, en 1D y en las 3 columnas 3D | La misma identidad, con la potencia disipada calculada con λ y μ escritos aparte (`referencia_losa.potencia_disipada_ref`) | **1e-9 relativa** (misma justificación); λ↔μ produce de 0.42 a 2.71 |
| **C** | `lame()`, su llamada (`fijar_parametros`, donde estuvo el error), las fórmulas explícitas y `sigma`, en 25 sitios de 5 scripts | Fórmulas de elasticidad isótropa (`referencia_losa.lame_ref`) | **1e-14 relativa** (~45 ulp; mismas fórmulas en doble precisión) |

**Cómo se probó el código de producción sin tocarlo.** `generar_copia.py` arma una copia de `tarea3_rapido.py` sustituyendo líneas completas, cada una de las cuales debe aparecer exactamente una vez; es el mecanismo de `regresion/casos_derivados.py`. Todo lo demás es el código de producción tal cual: `lame()`, `fijar_parametros`, `sigma`, `F_K`, `F_M`, el acople, el solver y los micrófonos.

Prueba de que es el mismo código: con la geometría de columnas y EPDM, la copia reproduce la referencia de regresión de `tarea3_rapido` **bit a bit** (máx |dR| = 0.0 en las 100 frecuencias). La prueba C se aplica directamente al código fuente: extrae los fragmentos con `ast`, sin ejecutar los scripts.

## 3. Resultados

### 3.1 A: losa contra la solución analítica (100 frecuencias, 100–1000 Hz, malla de producción)

| Material (E, ν, ρ_s, η) | \|dR\| correcto | \|dA\| correcto | \|dR\| con λ↔μ | \|dA\| con λ↔μ | Efecto analítico de λ↔μ (\|dR\|, \|dA\|) |
| --- | --- | --- | --- | --- | --- |
| EPDM (5e6, 0.45, 860, 0.12) | 1.16e-3 ✓ | 6.8e-5 ✓ | 6.48e-2 ✗ | 1.21e-1 ✗ | 6.49e-2, 1.21e-1 |
| silicona (2e6, 0.48, 1150, 0.08) | 1.16e-3 ✓ | 6.0e-5 ✓ | 8.67e-2 ✗ | 1.65e-1 ✗ | 8.67e-2, 1.65e-1 |
| corcho (2e7, 0.10, 200, 0.10) | 1.16e-3 ✓ | 2.3e-6 ✓ | 1.95e-2 ✗ | 1.17e-2 ✗ | 2.06e-2, 1.17e-2 |
| control rígido (R = 1 exacto) | 1.16e-3 | 9.0e-12 | — | — | — |

✓ = dentro de la tolerancia; ✗ = fuera, como debe ocurrir en el control negativo.

El error de R es **el mismo en los tres materiales y en el control rígido**, hasta la tercera cifra, y en el control rígido |R| se mantiene en 1. Es un error de fase del camino aire + micrófonos, por la dispersión numérica en 0.61 m de aire; el sólido no aporta error visible. Por eso dA, que no depende de la fase, discrimina unas 2000 veces y dR unas 17–75 veces.

### 3.2 Convergencia de A (losa, 20 frecuencias)

| | malla ×1.5 | ×1.0 | ×0.7 | ×0.5 | orden 1.5–0.7 | orden 1.0–0.7 | orden 0.7–0.5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DOF | 12 588 | 28 880 | 71 124 | 167 412 | | | |
| \|dR\| EPDM / silicona / corcho | 1.21e-3 | 1.16e-3 | 1.44e-4 | 1.5e-5 | 2.79–2.80 | 5.84–5.86 | 6.74–6.75 |
| \|dA\| EPDM | 1.16e-4 | 5.44e-5 | 5.45e-6 | 5.9e-7 | 4.02 | 6.45 | 6.61 |
| \|dA\| silicona | 1.03e-4 | 4.99e-5 | 3.44e-6 | 2.9e-7 | 4.46 | 7.50 | 7.36 |
| \|dA\| corcho | 3.09e-6 | 2.33e-6 | 1.84e-7 | 8.8e-9 | 3.70 | 7.12 | 9.04 |
| \|dR\| EPDM con λ↔μ | 6.37e-2 | 6.35e-2 | 6.36e-2 | 6.36e-2 | 0.00 | 0.00 | 0.00 |
| \|dA\| EPDM con λ↔μ | 1.01e-1 | 1.01e-1 | 1.01e-1 | 1.01e-1 | 0.00 | 0.00 | 0.00 |

Con λ y μ correctos, el FEM **converge hacia la solución analítica**: con la malla 0.5 coinciden hasta |dR| = 1.5e-5. Con λ↔μ el error **se estanca** en el efecto analítico del intercambio. Esa es la diferencia entre un error de discretización y uno de física.

### 3.3 B: balance de potencia (100 frecuencias, malla de producción)

| Geometría | Material | B1 | B2 correcto | B2 con λ↔μ | P_ref/P_entrada con λ↔μ | ∫\|tr ε\|²/∫ε:ε̄ |
| --- | --- | --- | --- | --- | --- | --- |
| losa | EPDM | 3.1e-11 | 3.1e-11 ✓ | 0.42 ✗ | 0.5789 (= M/M′) | 1.000 |
| losa | silicona | 3.1e-11 | 3.1e-11 ✓ | 0.47 ✗ | 0.5306 (= M/M′) | 1.000 |
| losa | corcho | 8.8e-11 | 8.8e-11 ✓ | 0.50 ✗ | 1.5000 (= M/M′) | 1.000 |
| 3 columnas | EPDM | 1.7e-10 | 1.7e-10 ✓ | 0.56 ✗ | 0.44–1.33 | 0.111 |
| 3 columnas | silicona | 1.5e-10 | 1.5e-10 ✓ | 0.75 ✗ | 0.25–1.39 | 0.038 |
| 3 columnas | corcho | 9.1e-11 | 9.1e-11 ✓ | 2.71 ✗ | 0.93–3.71 | 1.422 |

B1 pasa también con λ↔μ, en los 6 casos (≤ 3.7e-10), como se previó: es autoconsistente y no mide la ley. En la losa, el cociente de B2 es exactamente M/M′, el valor previsto en `DERIVACION.md` 4.2.

B3 es informativa: la diferencia entre la A de los micrófonos y P_entrada/P_incidente es ≤ 6.4e-5 en la losa y ≤ 3.2e-5 en las columnas.

### 3.4 C: ley constitutiva y conexión (sin FEM, ~10 s)

| Script | Sitios: lame / conexión / explícita / sigma | Resultado |
| --- | --- | --- |
| `tarea_3/tarea3_rapido.py` | 1 / 3 / 0 / 1 | PASA (error ≤ 3.2e-16) |
| `tarea_3/tarea3_diagnostico.py` | 1 / 2 / 1 / 2 | PASA |
| `tarea_3/tarea3_materiales.py` y `tarea_4/tarea3_materiales.py` | 1 / 3 / 0 / 1 | PASA |
| `tarea_3/Tarea_3.py` | 0 / 0 / 2 / 2 | PASA |
| Control: línea del error histórico `mu_, lm_ = lame(...)` | — | **FALLA** (error relativo 23) |
| Control: `sigma` con μ y λ intercambiados | — | **FALLA** (error relativo 1.3) |

Además, `prueba_referencia_losa.py` comprueba la propia referencia: 12 de 12 pruebas pasan (sin pérdidas, |R| = 1; cuarto de onda, R = −1; capa delgada con orden 4.00; A > 0; `tubo.reflexion` devuelve la R analítica con error ≤ 1.4e-14).

## 4. Cambios de criterio durante el trabajo (con el usuario)

- **Convergencia (Etapa 3).** La regla escrita al principio exigía orden ≥ 2 en cada par de mallas consecutivas, y entre 1.5 y 1.0 dio 0.11. El motivo es que el error de fase del aire **cambia de signo** entre esas dos mallas, con magnitud casi igual: en el control rígido, a 1000 Hz, pasa de −1.22e-3 a +1.16e-3 rad, un comportamiento preasintótico de la malla de tetraedros no estructurada. El usuario eligió hacer las dos pruebas propuestas: (i-a) orden entre las mallas extremas 1.5 y 0.7, y (i-b) una malla 0.5 adicional con orden en 1.0–0.7 y 0.7–0.5. Las dos pasan. Las tolerancias no cambiaron.
- **Casos agregados** en la Etapa 3, dentro del control negativo aprobado: la convergencia del caso intercambiado, para mostrar que su error se estanca.

## 5. Qué NO cubre

1. **Los números de la tesis con 3 columnas** no se comparan contra ninguna solución externa: no existe solución cerrada. En esa geometría solo se valida la conservación de la energía (B1, B2). B2 detecta λ↔μ allí, pero un error que conserve la energía (por ejemplo, una condición de contorno mal ubicada que no haga trabajo) no lo detectaría ninguna de las tres pruebas.
2. **En la losa solo interviene M = λ + 2μ.** Un error que conserve M (por ejemplo λ = M, μ = 0) pasaría A. Lo cubren C directamente y B2 en 3D.
3. **El empotramiento del piso de las columnas** (u = 0 en z = 0), que la losa reemplaza por deslizamiento, no se valida contra nada externo.
4. **Otros materiales y modelos**: granular, Delany-Bazley y aire de `tarea3_materiales.py`, y el modelo de Biot de `tarea_4`. Solo se probaron EPDM, silicona y corcho, con ν = 0.45, 0.48 y 0.10. En ν = 0.25 (λ = μ) cualquier prueba es ciega al intercambio.
5. **La sensibilidad linealizada** (`sens_rhs`) y el pendiente P13 (pico de `dA_por_c0` a 881.8 Hz).
6. **Frecuencias por encima de 1000 Hz**, y `Tarea_3.py` (hasta 2500 Hz) en su barrido FEM. La prueba C sí revisa sus fórmulas y su `sigma`.
7. **El valor físico de E, ν y η**: solo se valida que el código resuelva bien el modelo que se le da.
8. **Sin explicar (no cambia el veredicto):** el orden observado de convergencia, de 6 a 7 entre las mallas finas, es mayor que el ~4 que espero para P2 en la fase. No se investigó. El criterio solo exige que el error baje, y la tolerancia es el error de la malla más gruesa, así que la conclusión no depende de ese valor.

## 6. Reproducir

Con `$PYTHON_FX = /tmp/claude-0/mm/envs/fx_desde_yml/bin/python` (entorno verificado con `regresion/verificar_entorno.py`), desde la raíz del repo:

```bash
$PYTHON_FX regresion/validacion_elastica/prueba_referencia_losa.py
```

```bash
$PYTHON_FX regresion/validacion_elastica/prueba_ley_constitutiva.py
```

```bash
nohup setsid $PYTHON_FX regresion/validacion_elastica/correr_etapa3.py <salida> > <salida>/lanzador.log 2>&1 &
```

```bash
$PYTHON_FX regresion/validacion_elastica/analizar_etapa3.py <salida>
```

Tiempos medidos (4 núcleos, sin otra carga):

- Las dos pruebas sin FEM: segundos.
- `correr_etapa3.py`: 33 casos en 32.5 min. La losa o las columnas con 100 frecuencias y la malla 1.0, ~40–50 s cada caso; la malla 0.5 con 20 frecuencias, ~4 min y 6 GB.
- `analizar_etapa3.py`: segundos. Escribe `etapa3_resumen.csv` (el registro de esta sesión está en `etapa3_analisis.log`).

Las corridas se escriben fuera del repo, en `<salida>`; para cada caso conservan `copia.py`, `meta.json` (con el md5 del script base y cada sustitución con su motivo), los CSV y `corrida.log`.

**Prueba permanente** (aprobada en la consulta 4.2; ~45 s, ~70 s en un contenedor nuevo):

```bash
bash regresion/validacion_elastica/verificar.sh
```

Corre `prueba_referencia_losa.py`, `prueba_ley_constitutiva.py` y `verificar_fem_corto.py`. Esta última corre la losa EPDM, la losa con λ↔μ y las columnas EPDM, con 10 frecuencias y la malla 1.0, y aplica las tolerancias de la sección 2. Medido el 2026-11-13: |dR| = 1.158e-3 (tolerancia 1.22e-3: un margen del 5 %, pero el cálculo es determinista; dio el mismo valor en las Etapas 2 y 4), |dA| = 3.9e-5 (tolerancia 1.16e-4), B1 = B2 = 1.9e-13 y 5.6e-13; el control negativo falla con |dR| = 5.1e-2, |dA| = 8.2e-2 y B2 = 0.42. Si cambia el entorno (otra versión de FEniCSx, PETSc o MUMPS), |dR| puede moverse en el orden del error de discretización: si falla solo por ese margen, hay que volver a correr la convergencia (`correr_etapa3.py`) antes de culpar al código.

## 7. Archivos

| Archivo | Qué es |
| --- | --- |
| `HOJA_DE_RUTA.md` | plan, decisiones del usuario, tiempos estimados y reales, estado |
| `DERIVACION.md` | convención, ecuaciones, soluciones de A, B y C, supuestos |
| `referencia_losa.py` | referencias (solo numpy) |
| `prueba_referencia_losa.py` | pruebas de las referencias (12) |
| `prueba_ley_constitutiva.py` | candidata C con su control negativo |
| `discriminacion_analitica.py` | tabla 3.4 de `DERIVACION.md` (efecto analítico de λ↔μ) |
| `generar_copia.py` | copia de `tarea3_rapido.py` por sustituciones |
| `comparar.py` | métricas A, B1, B2 y B3 de una corrida |
| `correr_etapa3.py`, `analizar_etapa3.py` | orquestador reanudable y veredicto |
| `verificar.sh`, `verificar_fem_corto.py` | prueba permanente (~45 s) |
| `etapa2_corrida_corta.log`, `etapa3_analisis.log`, `etapa3_resumen.csv` | evidencia |
