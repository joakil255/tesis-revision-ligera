| puerta | valor | referencia | tolerancia | resultado | etiqueta |
|---|---|---|---|---|---|
| A: lam_1..4 contra tabla | 3.7e-05 | <5e-4 | 5e-4 | PASS | [VERIFICADO] |
| A: f1 PEI R=17 mm [Hz] | 313.070 | 313 (+-0.5) | 0.5 Hz | PASS | [PAPER] |
| A: f1 contra 313.07 [Hz] | 313.070 | 313.07 | 0.1 Hz | PASS | [VERIFICADO] |
| A: ortonormalidad analítica (12 modos) | 2.1e-14 | 0 | 1e-10 | PASS | [VERIFICADO] |
| A: numérico vs analítico, 5 primeras f (max) | 3.51e-07 % | 0 | 0.1 % | PASS | [VERIFICADO] |
| A: ortonormalidad numérica (8 modos) | 3.3e-16 | 0 | 1e-10 | PASS | [VERIFICADO] |
| A: rigidez modal = m_s w_n^2 Gamma_p (numérico) | 3.8e-08 | 0 | 1e-6 (propia) | PASS | [VERIFICADO] |
| A: membrana tensada: numérico vs J0 (5 modos) | 2.95e-04 | 0 | 0.1 % | PASS | [VERIFICADO] |
| A: flexión+tensión: omega(T=1) > omega(T=0) | 1.445 | >1 |  | PASS | [SUPUESTO] |
| A: anillo R_i=0.1R: f1(libre) < f1(empotrado) | 309.9<836.0 | libre<emp |  | PASS | [SUPUESTO] |
| A: anillo R_i=1e-3 R libre -> disco | -1.79e-06 | 0 | 2 % | PASS | [VERIFICADO] |
| B: B3 suma modal (16) vs Bessel, max rel | 3.72e-06 | 0 | 1e-5 | PASS | [VERIFICADO] |
| B: B3 [extra] 12 modos + flexib. estática residual | 8.84e-09 | 0 | 1e-5 | PASS | [VERIFICADO] |
| B: B3 [info] 24 modos sin corrección | 5.19e-07 | 0 | 1e-5 | PASS | [VERIFICADO] |
| B: B3 G(0) modal vs R^4/(192 l) | 2.56e-07 | 0 | 1e-5 | PASS | [PAPER] |
| B: B3 G(1e-3 w1) Bessel vs R^4/(192 l) | 9.78e-07 | ~(w/w1)^2 | 1e-5 | PASS | [PAPER] |
| B: B3 C(w<<w1) vs Phi/P0 | 3.88e-08 | 0 | 1e-5 | PASS | [PAPER] |
| B: B3 C(w1) -> beta (drum rígido pierde rigidez) | 9.25e-08 | 0 | 1e-3 | PASS | [VERIFICADO] |
| B: B2 flecha media = R^4/(192 D) (clásico) | 5.77e-15 | 0 | 1e-12 | PASS | [VERIFICADO] |
| B: B2 K'(w) = j w l u_media/G (K' por flecha media) | 5.44e-15 | 0 | 1e-12 | PASS | [VERIFICADO] |
| B: B2 w'_er [rad/s] (informativo, PEI R=17 l=30 mm) | 2.8e+07 | 16 Ep I/(eta R^2 l) |  | PASS | [PAPER] |
| B: B2 w'_rr [rad/s] (informativo) | 1.68e+03 | 8 sqrt(Ep/varrho) sqrt(5I/(3R^4 l)) |  | PASS | [PAPER] |
| B: B1 w->0: rho vs 8 eta/(j w R^2) | 9.58e-09 | 0 | 1e-6 | PASS | [VERIFICADO] |
| B: B1 w->inf: |rho/rho0 - 1| (<~ 2/|x|, |x|=3e3) | 6.67e-04 | ->0 como 1/|x| | 2/|x| | PASS | [VERIFICADO] |
| B: B1 signo: Re rho>0 e Im rho<0 (e^{+jwt}) | 8.1e-01,-9.4e+07 | Re>0, Im<0 |  | PASS | [VERIFICADO] |
| B: B4 cuasi-rígida: R_el->inf => H*->H_base | 1.6e-10 | 0 | 1e-6 | PASS | [VERIFICADO] |
| B: B4 muy flexible: R_el->0 => H*->H_base | 6.6e-11 | 0 | 1e-6 | PASS | [VERIFICADO] |
| B: B4 pasividad: Re H*>0 (ambos) | 2.29e-01 | >0 |  | PASS | [VERIFICADO] |
| C: C1 cilindro_recto (abierto): volumen malla vs analítico [759 tri] | 1.4e-15 | 0 | 1e-3 | PASS | [VERIFICADO] |
| C: C1 cilindro_recto (abierto): periódica 0: vértices 8=8, err coord | 1.4e-16 | pares | 1e-12 | PASS | [VERIFICADO] |
| C: C2 jfm (pelicula): volumen malla vs analítico [30186 tri] | 1.0e-15 | 0 | 1e-3 | PASS | [VERIFICADO] |
| C: C2 jfm (pelicula): periódica 0: vértices 19=19, err coord | 6.6e-15 | pares | 1e-12 | PASS | [VERIFICADO] |
| C: C2 jfm (abierto): volumen malla vs analítico [21073 tri] | 1.1e-14 | 0 | 1e-3 | PASS | [VERIFICADO] |
| C: C2 jfm (abierto): periódica 0: vértices 19=19, err coord | 6.6e-15 | pares | 1e-12 | PASS | [VERIFICADO] |
| C: C2 jfm (abierto): periódica 1: vértices 23=23, err coord | 4.7e-15 | pares | 1e-12 | PASS | [VERIFICADO] |
| C: C3 cerrada_disco: volumen malla vs analítico [14822 tri] | 1.7e-15 | 0 | 1e-3 | PASS | [VERIFICADO] |
| C: C4 M_c (pelicula rd): volumen malla vs analítico [26723 tri] | 2.7e-15 | 0 | 1e-3 | PASS | [VERIFICADO] |
| C: C4 M_c (pelicula rd): periódica 0: vértices 21=21, err coord | 4.4e-15 | pares | 1e-12 | PASS | [VERIFICADO] |
| C: C4 M_e centrado: volumen malla vs analítico [29685 tri] | 6.7e-16 | 0 | 1e-3 | PASS | [VERIFICADO] |
| C: C4 M_e base: volumen malla vs analítico [28116 tri] | 4.7e-15 | 0 | 1e-3 | PASS | [VERIFICADO] |
| C: C2 porosidad phi | 0.8601 | 0.860 | 5e-4 | PASS | [PAPER] |
| C: figuras de la malla guardadas | permeo_malla_jfm.png | archivo |  | PASS | [VERIFICADO] |
| D1-D3: D1 rho vs Zwikker-Kosten (1 Hz-1 kHz) max rel | 2.12e-05 | 0 | 1e-3 | PASS | [VERIFICADO] |
| D1-D3: D1 K(0) = R^2/(8 eta) | 3.03e-10 | 0 | 1e-3 | PASS | [VERIFICADO] |
| D1-D3: D2 identidad de energía (JFM, N=5) max | 2.2e-14 | 0 | 1e-8 | PASS | [VERIFICADO] |
| D1-D3: D2 Re H > 0 | 3.89e+01 | >0 |  | PASS | [VERIFICADO] |
| D1-D3: D3 omega_n x1e6 vs película rígida (cierre rigido) | 1.57e-12 | 0 | 1e-3 | PASS | [VERIFICADO] |
| D4-D5: D4 |K|(N=5) vs |K|(N=8), fuera de +-5% de f_g, max | 2.15e-04 | 0 | 1e-2 | PASS | [VERIFICADO] |
| D4-D5: D4 [info] igual, incluyendo la resonancia | 2.21e-04 |  |  | PASS | [VERIFICADO] |
| D4-D5: D4 [info] N=1 vs N=8 fuera de resonancia | 2.73e-01 |  |  | PASS | [VERIFICADO] |
| D4-D5: D4 [info] N=2 vs N=8 fuera de resonancia | 1.14e-02 |  |  | PASS | [VERIFICADO] |
| D4-D5: D4 [info] N=3 vs N=8 fuera de resonancia | 2.14e-03 |  |  | PASS | [VERIFICADO] |
| D4-D5: D5 |K| malla 1.0 vs 0.7 (N=5), fuera de +-5% de f_g, max | 4.98e-04 | 0 | 1e-2 | PASS | [VERIFICADO] |
| D4-D5: D5 desplazamiento de f_a (1.0 -> 0.7) [%] | -0.000 | 240.1 Hz |  | PASS | [VERIFICADO] |
| D4-D5: D5 desplazamiento de f_g (1.0 -> 0.7) [%] | -0.000 | 278.3 Hz |  | PASS | [VERIFICADO] |
| D6: D6 |K'| celda vs B2 (1-10 Hz, max rel) | 1.20e-03 | 0 | 2e-2 | PASS | [PAPER] |
| D6: D6 fase de K' (esperada +pi/2) | 1.571 | 1.571 |  | PASS | [VERIFICADO] |
| D7: D7 permeabilidad película rígida [m^2] | 2.693e-07 | 2.3e-7 +-10% | 10 % | FAIL | [PAPER] |
| D7: D7 [info] permeabilidad sin película (abierta) [m^2] | 2.463e-05 | 2.46e-5 | 10 % | PASS | [PAPER] |
| D7: D7 película muy blanda, E->0 (omega_n=0, N=30) [m^2] | 2.442e-05 | 2.46e-5 +-10% | 10 % | PASS | [PAPER] |
| D7: D7 [info] E=1e-6 E0 literal a 1e-5 Hz (cuasi-rígida) [m^2] | 2.693e-07 | (=k rígida) |  | PASS | [VERIFICADO] |
| D7: D7 [info] tortuosidad rígida (Re rho/rho0 a 1 kHz) | 3.157 | 3.16 |  | PASS | [PAPER] |
| D7: D7 [info] tortuosidad abierta (Re rho/rho0 a 1 kHz) | 1.043 | 1.03 |  | PASS | [PAPER] |
| D7: D7 [info] frecuencia de Biot con k y alpha de ESTA celda [Hz] | 2.86 | 2.85 +-25% | 25 % | PASS | [PAPER] |
| D7: D7 [info] frecuencia de Biot con los valores redondeados del paper [Hz] | 3.35 | 3.3 |  | PASS | [VERIFICADO] |
| D7: D7 f_a [Hz] (E=E0) | 240.0 | 241 +-3% | 3 % | PASS | [PAPER] |
| D7: D7 f_g [Hz] (E=E0) | 278.3 | 277 +-3% | 3 % | PASS | [PAPER] |
| D7: D7 Re rho < 0 en (f_a, f_g): fracción de puntos | 1.00 | 1 | >=0.8 | PASS | [PAPER] |
| D7: D7 fase de rho en la banda: mínimo [rad] | -3.10 | -3.14 | <-0.8 pi | PASS | [PAPER] |
| D7: D7 f_g con E = 5 E0 [Hz] | 622.4 | 621 +-3% | 3 % | PASS | [PAPER] |
| D7: D7 [info] f_a con E = 5 E0 [Hz] | 538.9 | ~sqrt5*241 |  | PASS | [PAPER] |
| D8: D8 M_c f_a [Hz] | 189.1 | 190 +-5% | 5 % | PASS | [PAPER] |
| D8: D8 M_c f_g [Hz] | 203.8 | 205 +-5% | 5 % | PASS | [PAPER] |
| D8: D8 [info] f1 en vacío de la película r_d [Hz] | 223.7 | 224 |  | PASS | [PAPER] |
| D8: D8 M_e (centrado) f_g [Hz] | 102.1 | 102 +-10% | 10 % | PASS | [SUPUESTO] |
| D8: D8 M_e (centrado) f_a [Hz] | 371.3 | 372 +-10% | 10 % | PASS | [SUPUESTO] |
| D8: D8 M_e (base) f_g [Hz] | 101.0 | 102 +-10% | 10 % | PASS | [PAPER?] |
| D8: D8 M_e (base) f_a [Hz] | 383.9 | 372 +-10% | 10 % | PASS | [PAPER?] |
| E (asintótico, térmico, interp.): E asintotico/conectada: Re H > 0 (min) | 2.43e+04 | >0 |  | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E asintotico/conectada: 0 <= alpha <= 1 | [0.062,0.895] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E asintotico/dead_end: Re H > 0 (min) | 2.43e+04 | >0 |  | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E asintotico/dead_end: 0 <= alpha <= 1 | [0.050,0.915] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E asintotico/mixta: Re H > 0 (min) | 2.43e+04 | >0 |  | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E asintotico/mixta: 0 <= alpha <= 1 | [0.050,0.915] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E interpolación PCHIP (log|rho|, fase) en puntos intermedios | 8.30e-04 | 0 | 2e-2 | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E k0' = R^2/8 (cilindro) | 4.44e-16 | 0 | 1e-3 | PASS | [VERIFICADO] |
| E (asintótico, térmico, interp.): E Lambda' = R (cilindro: 2 Omega/(2 pi R l) = R) | -2.2e-16 | 0 | 1e-6 | PASS | [VERIFICADO] |
| E (celda): E celda conectada/adiabatico: Re H > 0 (min) | 2.78e+01 | >0 |  | PASS | [VERIFICADO] |
| E (celda): E celda conectada/adiabatico: 0 <= alpha <= 1 | [0.000,0.133] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (celda): E celda cerrada/adiabatico: Re H > 0 (min) | 1.07e+01 | >0 |  | PASS | [VERIFICADO] |
| E (celda): E celda cerrada/adiabatico: 0 <= alpha <= 1 | [0.000,0.052] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (celda): E celda dead_end/adiabatico: Re H > 0 (min) | 1.89e+02 | >0 |  | PASS | [VERIFICADO] |
| E (celda): E celda dead_end/adiabatico: 0 <= alpha <= 1 | [0.000,0.159] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (celda): E celda mixta/adiabatico: Re H > 0 (min) | 2.78e+01 | >0 |  | PASS | [VERIFICADO] |
| E (celda): E celda mixta/adiabatico: 0 <= alpha <= 1 | [0.000,0.149] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (celda): E celda conectada/lafarge: Re H > 0 (min) | 2.78e+01 | >0 |  | PASS | [VERIFICADO] |
| E (celda): E celda conectada/lafarge: 0 <= alpha <= 1 | [0.004,0.157] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| E (celda): E lafarge: k0' [m^2] y Lambda' [m] de la celda JFM | 1.521e-05 | L'=7.5 mm |  | PASS | [VERIFICADO] |
| E (celda): E celda interpolación PCHIP vs exacto (puntos intermedios, max) | 1.19e-04 | 0 | 2e-2 | PASS | [VERIFICADO] |
| E (celda): E celda interpolación: max FUERA de 200-350 Hz (banda f_a-f_g) | 1.19e-04 | 0 | 2e-2 | PASS | [VERIFICADO] |
| E (celda): E celda interpolación: mediana | 3.45e-06 |  |  | PASS | [VERIFICADO] |
| E (celda): E celda interpolación: f del máximo error [Hz] | 925 |  |  | PASS | [VERIFICADO] |
| F: F1 control sin pérdidas: max |A| | 9.1e-12 | ~0 | 1e-8 | PASS | [VERIFICADO] |
| F: F1 control columnas de aire: max |A| | 9.1e-12 | ~0 | 1e-8 | PASS | [VERIFICADO] |
| F: F2 FEM capa1d vs TMM: max |A_FEM-A_TMM| (verifica ensamblaje, no física) | 6.95e-05 | 0 | 1e-3 | PASS | [VERIFICADO] |
| F: F3 [info] max |A_elástica - A_rígida| [Hz] | 0.053 (900 Hz) |  |  | PASS | [SUPUESTO] |
| F: F3 [info] max |A_elástica - A_sin películas| | 0.125 |  |  | PASS | [SUPUESTO] |
| F: F4 pasividad 0<=alpha<=1 | [2.494e-04,0.133394] | [0,1] | 1e-9 | PASS | [VERIFICADO] |
| F: F5 comprobaciones de validez (1 l/lambda_min, 2 l/dim. muestra, 3 rigidez f_max/f1 cargada): 3 impresas y estado coherente con el umbral | 3/3 impresas (1:AVISO,2:AVISO,3:AVISO); coherente=True | 3/3, coherente |  | PASS | [VERIFICADO] |
| F: F Tarea_5.py capa1d terminó sin error (117 s) | rc=0 | 0 |  | PASS | [VERIFICADO] |

## Discrepancia documentada con el paper: D7, permeabilidad con película rígida

D7 sigue en **FAIL**: k = 2.693e-7 m² frente a 2.3e-7 m² ±10 % de [JFM2017]. No se cambió la tolerancia ni ningún parámetro. Comprobaciones (Etapa 5 de `HOJA_DE_RUTA_FAILS.md`; log `resultados_fase2/auditoria/etapa5/D7_permeabilidad.log`):

1. **Convergencia** (película rígida, f = 1e-4 Hz). Con Taylor–Hood P2/P1, malla 1.0 / 0.7 / 0.5 (142 745 / 200 655 / 271 510 DOF): k = 2.693152e-7 / 2.693073e-7 / 2.693039e-7 m². Entre los dos niveles más finos cambia **1.3e-5**. Con P3/P2, malla 1.0 / 0.7: 2.693044e-7 / 2.693013e-7 m², que difiere ≤ 5.2e-5 de todos los anteriores. El valor 2.693e-7 **está convergido**: la discrepancia del 17 % no viene de la discretización.
2. **Definición de k.** El código promedia v_z sobre el fluido Ω_f ("por poro", la convención de Allard). Si se promedia sobre el volumen total (k Darcy = φ k, con φ = 0.8601):

   | celda | k sobre Ω_f | φ k (Ω total) | paper |
   |---|---|---|---|
   | película rígida | 2.693e-7 (+17.1 %) | **2.316e-7 (+0.7 %)** | 2.3e-7 |
   | abierta (sin película) | **2.463e-5 (+0.1 %)** | 2.118e-5 (−13.9 %) | 2.46e-5 |

   Cada valor del paper coincide con una definición **distinta** según la celda: la rígida con φ k y la abierta con k sobre Ω_f. Con una sola convención no se pueden reproducir los dos valores. No hay forma de decidir desde aquí si el paper mezcla definiciones o si es un error de transcripción.
3. **Frecuencia de Biot** (α∞ = 3.1567 de la celda; paper 3.16; paper f_B = 2.85 Hz):

   | k [m²] | α∞ | η/(2π ρ0 α∞ k) | φ η/(2π ρ0 α∞ k) |
   |---|---|---|---|
   | 2.693e-7 (celda) | 3.157 | **2.861 Hz** | 2.461 Hz |
   | 2.3e-7 (paper) | 3.16 | 3.347 Hz | **2.878 Hz** |

   El 2.85 Hz del paper se reproduce de dos maneras: con k sobre Ω_f en la fórmula sin φ, o con k = 2.3e-7 en la fórmula con φ. Las dos son equivalentes, porque φ · 2.693e-7 = 2.316e-7 ≈ 2.3e-7. Es decir, la k rígida del paper es coherente con su propia f_B si su k es la de volumen total. Esto apoya una diferencia de definición (k vs φ k) para la celda rígida, pero no explica por qué la celda abierta coincide con la otra convención.

Conclusión: no es un error de cálculo nuestro (convergido en malla y orden; tortuosidad 3.157 vs 3.16, f_a y f_g dentro de 3 %). Es una inconsistencia de definición en los valores publicados que no se puede resolver con los datos disponibles. D7 queda FAIL con esta nota.
