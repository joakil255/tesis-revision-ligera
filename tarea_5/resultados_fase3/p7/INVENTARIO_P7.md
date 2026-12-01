# Etapa 1: inventario para P7 (2026-11-14)

Pregunta P7 (`RESULTADOS.md` §7): ¿vale el fluido equivalente homogeneizado cuando la muestra tiene pocas celdas? F5 2/3
(ell/dim_min ≤ 0.2, [SUPUESTO]) da 3.07 a escala 1, 0.307 a 0.1 y 0.153 a 0.05. Todo lo de abajo cita archivo y línea; lo medido en esta
etapa dice el comando.

## (a) ¿Existe hoy una simulación del tubo con las columnas y las películas resueltas una a una, sin homogeneizar?

**No.** Ningún camino del repo resuelve las celdas dentro del tubo.

| Evidencia | Qué muestra |
|---|---|
| `tarea_5/Tarea_5.py` l. 5–8 | "A gran escala es un FLUIDO EQUIVALENTE … Por eso NO hay desplazamiento del sólido: solo la presión p". |
| `Tarea_5.py` l. 322 | El único espacio de funciones del tubo es `("Lagrange", 2)` para la presión. |
| `Tarea_5.py` l. 332 | Formas del tubo: `KpP = gg(p_t, q_t) * dx(SOLID)` y `MpP`. La columna es un fluido **isótropo** con ρ_g y K_g escalares (l. 358). |
| `Tarea_5.py` l. 19 y 91 | `GEOMETRIA = columnas | capa1d`. Ninguna de las dos resuelve celdas; `capa1d` es la misma forma con una capa de 50 mm que llena la sección (l. 172–173). |
| `Tarea_5.py` l. 20 y 99; `permeo_efectivo.py` l. 341–357 | `PERMEO_MOTOR = celda | asintotico`. Cualquier otro valor da `ValueError` (l. 357). Los dos motores devuelven un fluido equivalente, ρ(ω) y C(ω), no una geometría resuelta. |
| `Tarea_5.py` l. 160–199 | Geometría del tubo: 4 columnas de 15 × 30 × 50 mm (x × y × z), con separación de 15 mm, en un tubo de 67 mm de lado. La malla es de 10 mm en las columnas y de 20 mm en el aire (l. 189–190). Con esa malla, una celda de 2.3 mm (escala 0.05) no se puede representar. |
| M9, `resultados_fase3/campana/M9/corrida.log` l. 11 y la línea "DOFs totales" | El tubo tiene 11 063 grados de libertad de presión; la celda (2D axisimétrica, aparte) tiene 5 235. Son dos problemas separados. |

**No hay ninguna variable que lo active.** Lo más cercano son dos problemas de celda aislada, ambos **sin tubo**:

- `permeo_celda.py` (Etapa D; l. 1–22). Es la celda **axisimétrica 2D (r, z)** con Stokes oscilatorio P2-P1 y la película por
  superposición modal. Es **periódica en z** (l. 20–21: periodicidad por eliminación de grados de libertad) y tiene **pared rígida en
  r = r0** (`permeo_geometria.py` l. 136–137 y 149: arista 5, `'pared'`). Resuelve el **problema de celda** de la homogeneización: un
  forzante unitario da K(ω) y ρ = 1/(jωK). Es decir, produce el fluido equivalente; no lo valida.
- `permeo_celda3d.py` (Etapa G; l. 1–14). Es una celda 3D **cuadrada** de [MM2020] (20 × 20 × 6 mm): un cuarto con simetría D4,
  periódica en z. Es otra celda (película cuadrada), no la JFM que usa `Tarea_5.py`, y tampoco tiene tubo. No hay ninguna corrida
  registrada en el repo (`grep -r celda3d` en `.md`, `.txt` y `.log` no encuentra resultados).

**Medición propia del costo 3D** (para la Etapa 2; entorno verificado, `ENTORNO OK`, hash 9e7c0b9d…). Script en el scratchpad
(`p7/medir3d_sol.py`): `malla_cuarto(h_pared=0.25 mm)` + `Celda3D(N=6)` + `resolver([500 Hz])`. Resultado:
**181 318 grados de libertad (v 172 302 + p 9 016; 104 170 reducidos), pico de memoria 3.7 GB, ensamblaje 11.7 s y 28.8 s por frecuencia**.
Con `h_pared = 0.12 mm` (el valor por defecto del archivo), la malla tiene 35 991 nodos y 141 291 tetraedros, unas 4.3 veces más.
Esa no se resolvió.

**Hallazgo [VERIFICADO en el código, no en resultados].** La celda JFM tiene pared rígida en r = r0. Por eso el material que representa es
un haz de canales paralelos: el aire solo puede fluir a lo largo del eje de la celda. `Tarea_5.py`, en cambio, usa en la columna una
densidad escalar (isótropa, l. 332), así que el sonido entra igual por el frente que por los costados y la cara superior. El código no
dice en qué dirección apuntan los canales. Es un supuesto distinto del de "pocas celdas", pero cualquier comparación entre el modelo
resuelto y el homogeneizado en la geometría de 4 columnas lo mezclaría con P7. Pasa a la Etapa 2 como decisión.

## (b) ¿Qué es el motor distinto de "celda"?

`PERMEO_MOTOR=asintotico` (Etapa B4). Toma ρ(ω) de una fórmula asintótica sobre una **base porosa JCAL** (`BASE_POROSA = espuma_blanda | esferas`),
no de la celda:

- `permeo_efectivo.py` l. 6: "'asintotico' (Etapa B4 sobre una base JCAL de MATERIALES; [SUPUESTO]: sin películas reales)".
- `permeo_efectivo.py` l. 197–217 (`rho_asintotico`): parte de α_JKD de la base, calcula H_base y R_el = (EI/Γ + T)/Ω_f de la película.
  Según la validez, elige el régimen cuasi-rígido [MM2020 Ec. 43] o el muy flexible [MM2020 Ec. 57]. Si ninguna condición se cumple en
  toda la banda, usa cuasi-rígido "FUERA de validez". χ = 1 es [SUPUESTO].
- `permeo_efectivo.py` l. 358–359: no admite `cerrada`. `Tarea_5.py` l. 227–228: imprime la nota [SUPUESTO]. l. 461 y 473: F3 se omite con ese motor.

Conclusión: es **otra homogeneización** (más gruesa), no un modelo resuelto. No sirve como referencia para validar la del motor celda.
A lo sumo sirve como una segunda estimación homogeneizada.

## (c) ¿Qué se puede reutilizar?

### De `tarea_3` (columnas 3D)
`tarea_3/VARIANTES.md`: `Tarea_3.py`, `tarea3_diagnostico.py` y `tarea3_rapido.py` resuelven **3 columnas elásticas continuas**
(FSI u–p, EPDM). `tarea3_vidrio.py` resuelve un fluido equivalente de esqueleto rígido. Ninguno resuelve microestructura: la columna es un
medio continuo. Lo reutilizable es:

| Pieza | Dónde | Para qué |
|---|---|---|
| Tubo, columnas, micrófonos e ISO 10534-2 | `comun/tubo.py` (`reflexion`, `absorcion`, `crear_ksp_mumps`, `configurar_mumps`); `regresion/README.md` l. 173 | la extracción de R y A en un tubo resuelto |
| Acoplamiento de un sólido con el aire por la interfaz (u–p) | `tarea3_rapido.py` (K/M separadas, un solo MUMPS) | patrón de ensamblaje; no aplica a una película con modos |
| Costo de una malla 3D del tubo con columnas | `regresion/referencias/tarea_3/tarea3_rapido/meta.json` y `corrida.log`: **40 144 grados de libertad FSI, 64 s y 1.05 GB** | base para escalar memoria y tiempo |

### De la validación F2 (capa 1D)
- `Tarea_5.py` l. 448–454 (`validacion_capa1d`) compara A_FEM con A_TMM, donde A_TMM sale de `bc.impedancia_capa_rigida(ω, par_t, h)`
  con el **mismo** fluido equivalente. El propio código lo advierte: "verifica el ensamblaje, no la física" (l. 453–454).
- Lo reutilizable es la **mitad homogeneizada** de una validación: la TMM de una capa de espesor L con el fluido de `pe.crear_fluido`
  (corregida en P12, `Zc = ρω/k`). F2 la validó contra el FEM 3D del tubo con un error ≤ 2.05e-4 en las 4 morfologías (`RESULTADOS.md` §4).
  Así, la referencia homogeneizada **no exige correr el tubo 3D**: basta la TMM, que tarda menos de 1 s por caso.
- `permeo_efectivo.absorcion_capa` (l. 158) hace lo mismo desde el fluido, y se unificó con Zc = ρω/k en P13.

### Del código de celda (lo más reutilizable para un modelo resuelto)
| Pieza | Dónde | Reutilización |
|---|---|---|
| Geometría paramétrica de la celda JFM escalada (vértices, grupos físicos y tamaño de malla) | `permeo_geometria.py` l. 133–165 (`tubo_coaxial`), l. 170–173 (`jfm_tubos_coaxiales`) | apilar N celdas en z, sin periodicidad |
| Stokes P2-P1 axisimétrico y película por superposición modal (Z_mn, Π_m, pérdida η_p) | `permeo_celda.py` l. 4–22 y la clase `CeldaPermeo` (l. 55) | la misma forma débil, con un término de compresibilidad y N películas |
| Modos de la película (con T) | `permeo_modos_pelicula.py` (`Pelicula`); `permeo_diseno.f1_vacio` | sin cambios |
| Costo medido de la celda 2D | `campana/M9/corrida.log` l. 11–17: **5 235 grados de libertad, 100 frecuencias en 6.9 s (0.069 s por frecuencia, 8 modos)**, 448 MB de pico para toda la corrida | base para escalar el diseño axisimétrico |

## Resumen para la Etapa 2
1. No existe ningún modelo resuelto. Validar P7 exige **código nuevo, fuera de `Tarea_5.py`**: un script aparte en `p7/`, o un módulo
   nuevo, que es una decisión del usuario. `RESULTADOS.md` §7 ya lo anticipaba: "fuera de `Tarea_5.py`".
2. La celda es axisimétrica, con pared rígida. Con incidencia normal a lo largo del eje, un arreglo lateral de canales idénticos se
   reduce **exactamente** a un solo canal de radio r0 (la pared rígida coincide con el plano de simetría). Eso vale dentro de la misma
   aproximación de "celda cilíndrica" que ya hace la homogeneización. Por eso un modelo resuelto **2D axisimétrico** de N celdas en serie
   es viable y barato.
3. Un modelo 3D resuelto es caro. Un **cuarto de una sola** celda gruesa ya pide 3.7 GB y 29 s por frecuencia (medido).
4. Hay que resolver el supuesto de la orientación (densidad isótropa frente a un haz de canales) antes de comparar algo en la geometría
   de 4 columnas.
