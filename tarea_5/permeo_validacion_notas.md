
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
