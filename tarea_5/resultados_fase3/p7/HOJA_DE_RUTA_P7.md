# Hoja de ruta P7: plan para validar el fluido equivalente con pocas celdas (2026-11-14)

Rama: `plan-p7` (desde `origin/main` = 913b368). Solo se agregan archivos en `tarea_5/resultados_fase3/p7/`.
Objetivo: producir un **plan** (no resultados) en `p7/PLAN_P7.md`. No se corre nada de más de 2 min ni se edita `tarea_5/*.py`,
`resultados_fase2/` ni referencias.

## Máquina y entorno (medido al empezar)
- `nproc` = 4; `free -g`: 15 GB totales, 15 GB libres, sin swap. Igual que la máquina de las referencias (4 CPU; los tiempos de
  `regresion/README.md` y de los `meta.json` se midieron en 4 CPU). No hace falta ajustar los tiempos de referencia.
- **Entorno conda (al empezar): NO instalado en este contenedor.** `python3 regresion/verificar_entorno.py` → `ERROR: no es un entorno conda (no hay conda-meta/): /usr/local`;
  `/tmp/claude-0/mm/envs/` no existe y no hay `micromamba` en el PATH. Para este prompt (solo lectura y estimaciones) no es necesario.
  Si hiciera falta contar grados de libertad de una malla (< 2 min), habría que crearlo antes con
  `micromamba create -y -p /tmp/claude-0/mm/envs/fx_desde_yml -f regresion/entorno_explicito.txt` (tiempo no documentado en el repo; decisión pendiente D0).

- **D0 resuelta (usuario: instalar).** `micromamba create … -f regresion/entorno_explicito.txt` en segundo plano (`/tmp/claude-0/mm/instalar.sh`):
  **22 s** frente a ~5–15 min estimados (error > 50 %; `regresion/README.md` l. 214 ya decía 15 s). `verificar_entorno.py` → `ENTORNO OK`
  (hash 9e7c0b9d…). Python del entorno: `/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`.

## Lo leído en la Etapa 0 (para no releer)
- `RESULTADOS.md` §4: F5 2/3 (ell/15 mm ≤ 0.2, [SUPUESTO]) da 3.07 (escala 1), 0.307 (0.1), 0.153 (0.05). F2 (capa 1D frente a TMM) pasa 1e-3
  en las 4 morfologías. Malla de celda convergida a 0.1 (M6–M8: 7.0e-5) y 0.05 (M9–M10: 1.2e-4).
- `RESULTADOS.md` §5.4: `PERMEO_ESCALA` escala diámetro (46 mm × e) y radio de película (17 mm × e), **no** el espesor t. M9 (escala 0.05,
  elastómero 10 µm, [SUPUESTO]) es el único que cumple F5 1/3 y 2/3: pico 0.918 a 645.5 Hz, A ≥ 0.46 de 591 a 664 Hz, A medio 0.236.
  M10: 5 235 DOF de celda; M9: 16 636. Hipótesis abierta: la absorción ancha a escala pequeña viene de la viscosidad en poros chicos.
- `RESULTADOS.md` §7: P7 "fuera de `Tarea_5.py`"; motivo: solo M9 cumple F5 2/3 y con margen chico.
- `ESCALA.md` §3.1: ell = 46 mm × escala; menor dimensión de la muestra = min(15, 30, 50) mm = 15 mm (columnas); 2/3 pide escala ≤ 0.065;
  a 0.1 caben 3.26 celdas en el ancho (a 0.05: 6.5). Malla de celda a 0.1: 11 201 DOF (malla 1) y 29 514 (malla 0.5).
- `Tarea_5.py` l. 1–24 (cabecera): el medio se trata siempre como **fluido equivalente** (solo presión p); `PERMEO_MOTOR = celda | asintotico`
  (l. 9, 20, 99); `GEOMETRIA = columnas | capa1d` (l. 19, 91). `pe.crear_fluido(...)` en l. 612. F3 solo con motor celda (l. 461).
  `asintotico` = Etapa B4, "[SUPUESTO] aproximación de ingeniería sobre una base sin películas reales" (l. 228).
- `permeo_diseno.py` l. 1–10: celda C2 de JFM escalada; objetivo ≥ 3 celdas en los 15 mm; la verificación usa la celda de la Etapa D (FEniCSx).
- `HOJA_DE_RUTA_REFACTOR.md` (d) y (e): trampas (caché de celda no bit a bit, C10 MPI necesita caché, no editar `tarea_5/*.py` con C11
  corriendo, reinicios matan procesos, el entorno sale de `entorno_explicito.txt`); C1 con caché fija ≈ 250 s (214–285 s).
- Existe `tarea_5/permeo_celda3d.py` (por revisar en la Etapa 1: candidato a celda 3D resuelta).

## Etapas

| Etapa | Objetivo | Pasos (un commit cada uno) | Estimación | Base de la estimación |
|---|---|---|---|---|
| 0 | Lectura y hoja de ruta | 0.1 Esta hoja de ruta | ~25 min | prompt |
| 1 | Inventario con evidencia (archivo:línea) | 1.1 `p7/INVENTARIO_P7.md`: (a) ¿simulación del tubo sin homogeneizar? ¿variable?; (b) qué es el motor `asintotico`; (c) qué se reutiliza de tarea_3 (3 columnas 3D) y de F2 (capa 1D) | ~20 min | prompt |
| 2 | Diseños de validación y consulta | 2.1 `p7/DISENOS_P7.md` con 2–3 diseños (geometría, comparación, malla/memoria, tiempo, criterio previo); consulta con opciones | ~30 min | prompt |
| 3 | Documento final | 3.1 `p7/PLAN_P7.md` (inventario, diseños, recomendación, costo, riesgos, prompt de ejecución) | ~20 min | prompt |

Total estimado del prompt: ~95 min (≈ 25 + 20 + 30 + 20). Sin corridas.

## Riesgos
1. **No existe un camino "celdas resueltas" en el tubo.** Entonces la validación requiere código nuevo (fuera de la lista aprobada) y el plan
   debe decirlo y costarlo. Se verifica en la Etapa 1.
2. **Memoria.** Resolver películas de 10 µm dentro de columnas de 15 mm con malla 3D puede no caber en 15 GB. Se estima a partir de los DOF
   medidos (celda: 5 235–29 514 DOF; tubo de tarea_3/tarea_5) y se dice claramente si nada cabe.
3. **Sin entorno instalado** no se pueden contar DOF reales; las memorias serán estimaciones por escalado (se dirá de dónde salen).
4. **Contexto.** `Tarea_5.py` (649 líneas), `permeo_celda*.py` y tarea_3 son largos: solo grep y rangos.

## Decisiones pendientes para el usuario
- ~~D0~~ resuelta: instalar (hecho, 22 s).
- ~~D1~~ resuelta: Diseño A reducido + Diseño B.
- ~~D3~~ resuelta (2026-11-14): los canales apuntan en x, a lo largo de la onda. El Diseño B queda en 2 casos (M6 y M9, solo en x).
- ~~D2~~ resuelta: umbrales aprobados (max|ΔA| ≤ 0.01 fuera del pico, f_pico ±1 %, |ΔA_pico| ≤ 0.03).
- Nota: el bloque de reglas copiado en el prompt de ejecución dice que `Tarea_5.py` tiene 657 líneas; hoy tiene 649 (`wc -l`). Se dejó literal.

## Registro de pasos
| Paso | Estado | Tiempo real | Estimado | Nota |
|---|---|---|---|---|
| 0.1 | hecho | ~20 min | ~25 min | lectura de los 6 archivos por rangos + esta hoja |
| 1.1 | hecho | ~15 min | ~20 min | `p7/INVENTARIO_P7.md`; medición 3D en `p7/medir_celda3d.py` / `.log` (181 318 DOF, 3.7 GB, 28.8 s/frecuencia) |
| 2.1 | hecho | ~15 min | ~30 min | `p7/DISENOS_P7.md`: A (recomendado), B, C (descartado: no cabe en 15 GB); D1 y D2 respondidas |
| 3.1 | hecho | ~10 min | ~20 min | `p7/PLAN_P7.md` con el inventario, los diseños, el criterio, el costo, los riesgos y el prompt de ejecución |

| 3.2 | hecho | ~5 min | ~5 min | D3 anotada en `PLAN_P7.md` (sección 2, Diseño B, criterio 4, costo y prompt de ejecución) |

Prompt cerrado. Total real ≈ 60 min frente a ≈ 95 min estimados.

## Datos clave para la Etapa 2 (no releer)
- Celda 2D (M9, escala 0.05): 5 235 DOF reducidos, 0.069 s por frecuencia con 8 modos (`campana/M9/corrida.log` l. 11–17); 448 MB toda la corrida.
- Tubo 3D de `Tarea_5.py`: 11 063 DOF de presión; M9 entero 44.7 s. `tarea3_rapido`: 40 144 DOF FSI, 64 s, 1.05 GB.
- Cuarto de celda 3D MM2020 gruesa (h_pared 0.25 mm): 181 318 DOF, 3.7 GB pico, 28.8 s por frecuencia (medido aquí).
- Celda JFM: r0 = 23, rc = 17, tc = 20, w = 3, t0 = 30 mm, todo × escala (`permeo_geometria.py` l. 170–173). Escala 0.05: diámetro 2.3 mm, largo 1.5 mm
  → 10 celdas en 15 mm a lo largo del eje; escala 0.1: 4.6 y 3 mm → 5 celdas. F5 2/3 usa el diámetro (46 mm × escala), no el largo.
- La pared r = r0 de la celda es rígida: medio = haz de canales (anisótropo); `Tarea_5.py` l. 332 usa densidad isótropa.
