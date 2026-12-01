# Derivación de las soluciones de referencia (Etapa 1)

Este documento fija, **antes de programar nada**, contra qué se va a comparar el camino elástico de `tarea_3/tarea3_rapido.py` y por qué esa referencia no sale del propio código. Candidatas elegidas por el usuario (consulta 0.3): **A** (losa 1D contra solución analítica), **B** (balance de potencia) y **C** (prueba unitaria de la ley constitutiva y de su conexión con la forma variacional).

## 1. Convención, coordenadas y constantes

- Régimen armónico con **e^{+jωt}**: ∂/∂t → jω. Es la convención del script: el término de fuente es `L_form = jω ρ0 v_n q ds(INLET)` (l. 297) y `tubo.reflexion` usa la fórmula ISO 10534-2 escrita para e^{+jωt}.
- Eje x a lo largo del tubo. El pistón (entrada, `INLET`) está en x = 0 y empuja hacia +x con velocidad v_n. La cara frontal del material está en x_f = `x_front` = 0.61 m.
- Constantes de `tarea3_rapido.py` que usa la referencia: ρ0 = 1.204 kg/m³, c0 = 340 m/s (aire sin pérdidas), v_n = 1e-5 m/s, sección cuadrada h = `h_tube` = 0.067 m. Micrófonos: x_1 = 0.15 m y s = `sep_mic` = 0.0524 m.
- Producto interno de UFL en modo complejo: `inner(a, b)` = a·conj(b). Las formas son sesquilineales: la función de prueba va conjugada.
- Notación: Z0 = ρ0 c0 y k0 = ω/c0.

### 1.1 Qué es R en el código (comprobado)

`tubo.reflexion` calcula R = (H12 − e^{−jk0 s}) / (e^{jk0 s} − H12) · e^{2jk0 x_1}, con H12 = p2/p1. Si en el aire

  p(x) = P · [ e^{−jk0 (x − x_f)} + R · e^{+jk0 (x − x_f)} ]   (incidente hacia +x, reflejada hacia −x)

y se sustituye en esa fórmula con los micrófonos en x_f − x_1 y x_f − x_1 + s, sale exactamente R. Lo hice a mano: los dos factores (e^{jk0 s} − e^{−jk0 s}) se cancelan. Así, **R es el coeficiente de reflexión en el plano x_f**. Con la ecuación de Euler, ∇p = −jωρ0 v, la velocidad es v(x_f) = (P/Z0)(1 − R). Definiendo la impedancia de superficie Z = p(x_f)/v(x_f), donde v apunta hacia el material:

  **R = (Z − Z0) / (Z + Z0)**,  A = 1 − |R|².  (1)

## 2. Qué ecuaciones resuelve el FEM (leído de `sigma`, `F_K`, `F_M` y `L_form`; l. 272–297)

Esta sección traduce la forma débil del script a ecuaciones fuertes. Así se puede ver que la referencia analítica resuelve **el mismo problema físico**, sin usar el código.

`F_K + ω² F_M = L` con

- Sólido Ω_e (prueba w): ∫ σ(u):ε(w̄) − ω²ρ_s u·w̄ dx + ∫_Γ p (n_s·w̄) dS = 0.
- Aire Ω_f (prueba q): ∫ ∇p·∇q̄ − (ω/c0)² p q̄ dx − ρ0 ω² ∫_Γ (u·n_a) q̄ dS = jωρ0 v_n ∫_entrada q̄ ds.
- σ(u) = 2μ ε(u) + λ tr(ε(u)) I, con ε = sym(∇u). Γ es la interfaz aire–sólido; n_s es la normal exterior del sólido y n_a = −n_s.

Si se integra por partes, la forma débil equivale a estas ecuaciones y condiciones:

| Forma débil | Ecuación o condición fuerte | Física |
| --- | --- | --- |
| volumen del sólido | ∇·σ + ω²ρ_s u = 0 | 2.ª ley de Newton con −ω² u = aceleración |
| término p (n_s·w̄) en Γ | σ n_s = −p n_s | la tracción del sólido en la interfaz es la presión del aire, con signo de compresión |
| volumen del aire | ∇²p + k0² p = 0 | Helmholtz |
| término −ρ0ω²(u·n_a) q̄ en Γ | ∂p/∂n_a = ρ0 ω² (u·n_a) | Euler, ∂p/∂n = −jωρ0 v·n, con v = jω u: **continuidad de la velocidad normal** |
| fuente en la entrada | ∂p/∂n = jωρ0 v_n (n = −x) | pistón con velocidad v_n hacia +x |
| caras sin término (resto del tubo) | ∂p/∂n = 0 | paredes rígidas del aire |
| DOF fijados (`pin_u`, `pin_p`) | u = 0 fuera del sólido y en el piso z = 0; p = 0 dentro del sólido | u y p viven en el sólido y en el aire, respectivamente |

Las dos condiciones de interfaz que pide el prompt (continuidad del desplazamiento normal y tensión normal = −p) son exactamente las dos filas centrales.

## 3. Candidata A: losa elástica de ancho completo, deslizamiento lateral y pared rígida

### 3.1 Problema

El sólido ocupa toda la sección del tubo entre x_f y x_b = x_f + d, con **d = 0.05 m** (decisión 0.3). La pared rígida está pegada a su cara trasera, sin aire detrás.

Condiciones de contorno del sólido:

- Cara frontal x = x_f: interfaz con el aire (sección 2).
- Cara trasera x = x_b: **pared rígida**, u = 0.
- Caras laterales y = 0, h y z = 0, h: **deslizamiento**. El desplazamiento normal es nulo (u_y = 0 en y = 0, h; u_z = 0 en z = 0, h) y la tracción tangencial es nula; esta última es la condición natural, no se impone nada.

Con estas condiciones, el campo u = (u_x(x), 0, 0) y p = p(x) satisface **todas** las ecuaciones de la sección 2: ε tiene solo la componente ε_xx; la tracción tangencial en las caras laterales es σ_xy = σ_xz = 0; y la tracción normal lateral σ_yy = λ u_x′ la absorbe la reacción de la condición u·n = 0, que no hace trabajo porque u·n = 0. El problema es **exactamente 1D**: no hay modos transversales, ni en el aire ni en el sólido.

### 3.2 Solución

En 1D, σ_xx = (λ + 2μ) u_x′ = M u_x′, donde **M = λ + 2μ** es el módulo de onda longitudinal (complejo: M = M0(1 + jη), porque λ y μ llevan el mismo factor 1 + jη). La ecuación del sólido queda

  M u″ + ω²ρ_s u = 0  →  k_s = ω √(ρ_s/M),  Z_s = √(ρ_s M) = ρ_s ω / k_s.

La solución que cumple u(x_b) = 0 es u(x) = B sin(k_s (x_b − x)). En x = x_f:

- σ_xx = M u′ = −M k_s B cos(k_s d). La condición σ_xx = −p da p(x_f) = M k_s B cos(k_s d).
- Velocidad: v = jω u = jω B sin(k_s d). Por continuidad de la velocidad normal, es también la velocidad del aire.

Entonces

  **Z = p/v = −j Z_s cot(k_s d)**  (2)

y R sale de (1). La rama de la raíz cuadrada no importa: (2) es par en k_s, porque Z_s ∝ 1/k_s y cot es impar. Es la misma fórmula que la de una capa de fluido sobre pared rígida: en 1D, el sólido con p′ = −σ_xx se comporta como un fluido con módulo M y densidad ρ_s. Son las mismas ecuaciones que `biot_coeficientes.impedancia_capa_rigida` (tarea_4), pero se escribirá aparte; no se importa de tarea_4.

### 3.3 Límites con los que se probará el módulo de referencia (Etapa 2.1)

1. **Sin pérdidas** (η = 0): M es real, Z es imaginario puro y |R| = 1 exactamente (A = 0).
2. **Cuarto de onda sin pérdidas**: con k_s d = π/2, cot = 0, Z = 0 y R = −1.
3. **Capa delgada** (k_s d ≪ 1): cot x ≈ 1/x − x/3, así que Z ≈ −j M/(ω d) + jω ρ_s d/3. Es un resorte de rigidez M/d más un tercio de la masa de la capa. El error relativo de esta aproximación es ≈ (k_s d)⁴/45 (primer término despreciado de cot x: x³/45 frente a 1/x); la prueba comprueba ese orden 4. (Corregido en la Etapa 2.1: la primera versión decía (k_s d)², que es el orden del término de masa, no del error.)
4. **Signo de la disipación**: con η > 0, A > 0 en toda la banda.
5. **Fórmula de R contra `tubo.reflexion`**: se generan p1 y p2 analíticos con la onda de 1.1 y se comprueba que `tubo.reflexion` devuelve el R de (2). Esto prueba el paso de micrófonos sin FEM.

### 3.4 Cuánto discrimina (calculado con (1)–(2), sin FEM; 100–1000 Hz, 100 frecuencias; `discriminacion_analitica.py`)

| Material (`tarea3_materiales.py`) | E [Pa], ν, ρ_s, η | f(λ/4) | A máx | máx \|R − R_{λ↔μ}\| | máx \|A − A_{λ↔μ}\| |
| --- | --- | --- | --- | --- | --- |
| EPDM | 5e6, 0.45, 860, 0.12 | 743 Hz | 0.128 | 0.065 | 0.121 |
| silicona | 2e6, 0.48, 1150, 0.08 | 618 Hz | 0.168 | 0.087 | 0.165 |
| corcho | 2e7, 0.10, 200, 0.10 | 1599 Hz | 0.006 | 0.021 | 0.012 |

R_{λ↔μ} usa M′ = μ + 2λ en lugar de M (es lo que produciría el error de `lame()`). La prueba sirve si la tolerancia que justifique la convergencia queda **muy por debajo de 0.021** (el caso más débil, el corcho). Como criterio propongo al menos 10 veces por debajo.

Variante descartada con evidencia: si se deja la cavidad de aire de 0.05 m que tiene el script detrás de las columnas (`L_air2`), el efecto del intercambio baja a máx |dR| = 0.002–0.007. La losa queda montada sobre un resorte de aire, casi no absorbe y la prueba discrimina diez veces menos. Por eso uso pared rígida, como pedía el prompt.

### 3.5 Fuentes de error del FEM y cómo se fijará la tolerancia

- **Discretización P2 en el aire** (0.61 m de tubo, malla de 0.020 m; a 1000 Hz son unos 17 elementos por longitud de onda) y **en el sólido** (malla de 0.010 m; a 1000 Hz la onda del EPDM mide 0.15 m, unos 15 elementos). La malla es de tetraedros no estructurados: la solución discreta no es exactamente 1D, y ese ruido transversal también es error de discretización.
- **Control de pared rígida** (sin material: u = 0 en todo el sólido, así que la interfaz es una pared dura y R = 1 exacto). Mide por separado el error del camino aire + micrófonos.
- **Tolerancia**: corridas con factores de malla 1.5, 1.0 y 0.7 (en 20 frecuencias). Se mide el orden observado de convergencia de máx |R_FEM − R_ref|. La tolerancia de la malla de producción (factor 1.0) será un múltiplo pequeño, justificado en el informe, del error medido, **solo si** el error baja con h a un ritmo coherente con P2. Si no converge, no hay tolerancia justificable: paro y reporto.
- **Control negativo**: la misma comparación con λ y μ intercambiados en la copia. Debe fallar por un margen claro, del orden de la tabla 3.4.

## 4. Candidata B: balance de potencia

### 4.1 Identidad (se cumple **exactamente** en el sistema discreto)

Sea (u_h, p_h) la solución FEM. En la ecuación del aire se toma como función de prueba q = p_h y se toma la parte imaginaria. Los volúmenes ∫|∇p|² y k0²∫|p|² son reales, porque el aire no tiene pérdidas:

  −ρ0ω² Im ∫_Γ (u·n_a) p̄ dS = Im(jωρ0 v_n ∫_entrada p̄ ds) = ωρ0 v_n Re ∫_entrada p ds.

En la ecuación del sólido se toma w = u_h, que es admisible porque u_h vale 0 en todos los DOF fijados. ρ_s es real, así que:

  Im ∫ σ(u):ε(ū) dx = −Im ∫_Γ p (n_s·ū) dS = Im ∫_Γ p̄ (u·n_s) dS.

Con n_a = −n_s, las dos igualdades dan

  **P_entrada ≡ ½ v_n Re ∫_entrada p ds = (ω/2) Im ∫_Ω_e σ(u):ε(ū) dx ≡ P_disipada.**  (3)

El lado izquierdo es la potencia media que entrega el pistón. El derecho es la potencia que disipa el sólido: con e^{+jωt}, la potencia media de las tensiones es ½ Re(σ : conj(jω ε)) = (ω/2) Im(σ:ε̄). Como las funciones de prueba son las mismas funciones de base, (3) vale **en el sistema discreto, para cualquier malla**: no tiene error de discretización, solo el del solver (residuo de MUMPS) y el redondeo. Las paredes rígidas, el piso empotrado y el deslizamiento no hacen trabajo, porque en ellos u = 0 o u·n = 0.

De aquí sale también el signo de la ley constitutiva: con σ:ε̄ = 2μ ε:ε̄ + λ |tr ε|² (ε:ε̄ = Σ|ε_ij|² ≥ 0), P_disipada > 0 exige **Im μ > 0 e Im λ > 0** con e^{+jωt}, es decir, E(1 + jη) con η > 0. Es la comprobación de signo que pide la candidata C.

### 4.2 Tres comprobaciones

| | Qué se compara | Qué detecta | Tolerancia esperada |
| --- | --- | --- | --- |
| **B1** | P_entrada contra P_disipada calculada con la `sigma` **del código** (`mu_c`, `lm_c`) | errores del **acople**: signo o factor ρ0ω² de un término de interfaz, orientación de n_s, factor de la fuente. **No** detecta λ↔μ (se cancela, porque es autoconsistente) | residuo del solver: se medirá, se espera ≲ 1e-8 relativo |
| **B2** | P_entrada contra P_disipada,ref = (ω/2) η ∫ (2μ0 ε:ε̄ + λ0 \|tr ε\|²) dx, con λ0 y μ0 calculados **aparte**, en el módulo nuevo, desde E y ν | errores de la **ley constitutiva tal como se ensambló** (λ↔μ incluido) | igual que B1, porque es la misma identidad si la ley es correcta |
| **B3** | A de los micrófonos contra P_entrada / P_incidente, con P_incidente = h² \|P\|²/(2Z0) y P de la descomposición de 1.1 | coherencia entre la R de los micrófonos y la energía | es de discretización (la identidad no es exacta para la onda plana): **informativa**, sin criterio de aprobación |

Con λ↔μ, B2 falla por un factor que depende del reparto entre deformación volumétrica y desviadora. En la losa 1D (ε solo con ε_xx) el factor es exactamente M′/M = 1.73 (EPDM), 1.89 (silicona) y 0.67 (corcho). En las **3 columnas de producción**, el reparto es el del campo 3D real: se medirá y se reportará como resultado del control negativo. B es la única de las tres candidatas que mira la geometría de producción.

B se corre en dos geometrías: la losa (junto con A, sin corridas extra) y las 3 columnas de producción (copia generada de `tarea3_rapido.py` sin cambiar la geometría; solo se agrega el cálculo de las integrales al final).

## 5. Candidata C: ley constitutiva y su conexión con la forma (sin FEM)

Fórmulas de elasticidad isótropa (independientes del código):

  λ = Eν / ((1 + ν)(1 − 2ν)),  μ = E / (2(1 + ν)),  E = μ(3λ + 2μ)/(λ + μ),  ν = λ / (2(λ + μ)).

Con E complejo = E0(1 + jη), λ y μ quedan multiplicados por (1 + jη). Las fórmulas inversas son homogéneas de grado 1 (E) y 0 (ν), así que devuelven E0(1 + jη) y el ν real.

Comprobaciones (en `tarea3_rapido.py`, `tarea3_diagnostico.py` y las dos copias de `tarea3_materiales.py`; las funciones se extraen del código fuente con `ast` y se ejecutan solas, sin correr el script):

1. `lame(E, ν, η)` → recuperar E(1 + jη) y ν (error relativo ≤ 1e-14), Im λ > 0 e Im μ > 0 para η > 0. Se prueba en una rejilla de E, ν ∈ {0.10, 0.25, 0.45, 0.48}, η ∈ {0, 0.12}.
2. **Conexión** (`fijar_parametros`, donde estuvo el error): se ejecuta con `mu_c`, `lm_c`, … reemplazados por objetos con atributo `.value`, y se comprueba `mu_c.value == μ(E, ν, η)` y `lm_c.value == λ(E, ν, η)`. En ν = 0.25 la prueba es ciega (λ = μ), por eso la rejilla incluye otros valores.
3. **`sigma`**: se evalúa con ε numérico (numpy), con `ufl.tr` → traza e `ufl.Identity` → identidad. Para un corte puro, σ = 2μ ε; para una dilatación pura, tr σ = (3λ + 2μ) tr ε.
4. En `tarea3_diagnostico.py` las asignaciones `lm_, mu_ = L_.lmbda, L_.mu` están dentro de funciones largas que no se pueden ejecutar solas: se comprueba con `ast` que se lee por nombre (`.lmbda` → variable que va a `lm`, `.mu` → `mu`).
5. **Control negativo**: se aplica la misma prueba a una versión del código fuente con la conexión intercambiada a propósito (`lm_, mu_ = L_.mu, L_.lmbda`). La prueba debe fallar.

## 6. Supuestos que cambian el resultado (explícitos)

1. **Losa de ancho completo en lugar de columnas (A).** La comparación A valida la **formulación** (ley, ensamblado, acople, micrófonos) en una geometría donde existe solución exacta. **No** valida los números de la tesis con 3 columnas: con columnas, el campo es 3D, aparecen corte y efectos de Poisson, y no hay solución cerrada. Esa parte la cubre B2, sin solución externa: solo con conservación de energía.
2. **Deslizamiento lateral (A).** Un sólido pegado a las paredes del tubo (empotrado) daría otro R. El deslizamiento es una idealización elegida para que el problema sea 1D. Además, el script de producción empotra el piso de las columnas (u = 0 en z = 0); la copia cambia eso solo en la losa.
3. **Pared rígida pegada a la losa (A).** Se elimina la cavidad de aire de 0.05 m (`L_air2`) que hay detrás de las columnas en producción (sección 3.4).
4. **En 1D solo se ve M = λ + 2μ (A).** Un error que conserve M (por ejemplo λ = M, μ = 0) pasaría A. Lo cubren C (directamente) y B2 en 3D.
5. **Aire sin pérdidas y paredes rígidas** en el modelo y en la referencia. Es lo que modela el script. Es lo que hace exacta la identidad (3).
6. **η igual para λ y μ** (un solo factor de pérdidas, como en `lame()`). Con factores distintos, (2) seguiría valiendo con M = λ + 2μ complejo, pero B2 tendría que separar los dos.

## 7. Qué no cubre esta validación

- Los materiales granulares, Delany-Bazley y aire de `tarea3_materiales.py`, y el modelo de Biot de `tarea_4`.
- La sensibilidad linealizada (`sens_rhs`) ni el pendiente P13 (pico de `dA_por_c0` a 881.8 Hz).
- Frecuencias por encima de 1000 Hz, ni `Tarea_3.py` hasta 2500 Hz.
- El valor físico de los parámetros (E, ν, η del EPDM): solo se valida que el código resuelva bien el modelo que se le da.
