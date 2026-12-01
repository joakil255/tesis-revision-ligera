# Fase 2, Etapa B: fórmulas cerradas (sin FEM) de medios permeo-elásticos. Convención e^{+j w t}.
# Referencias: [JFM2017] Venegas & Boutin, J. Fluid Mech. 828:135; [MM2020] Boutin & Venegas, Mech. Mater. 145:103362;
#              [WM2022] Boutin & Venegas, Wave Motion 115:103080.
# Las ecuaciones se leyeron en los PDF (el texto extraído pierde símbolos: se leyeron como imagen). Numeración de los PAPERS.
# Pérdida de la película (Pelicula.eta_p, por defecto 0): las fórmulas que usan la rigidez (K', G, C, R_el) toman D = D0 (1 + j eta_p)
# complejo (principio de correspondencia, e^{+j w t}); las frecuencias características (w'_er, w'_rr, omega_n) usan D0 y E_p0 (reales).
# Con eta_p = 0 todo es real y exactamente igual que antes.
#
# Uso:  python permeo_analitico.py --test
import sys
import numpy as np
from scipy.special import jve, ive, j0, j1, i0, i1, jv

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import permeo_modos_pelicula as pm
import biot_coeficientes as bc


# ------------------------------------------------------------------ B1: Zwikker-Kosten (cilindro)
def rho_zwikker_kosten(w, R, rho0=bc.AIRE['rho0'], eta=bc.AIRE['eta_aire']):
    """Densidad dinámica de un fluido en un cilindro de radio R [m] (Zwikker-Kosten; Allard & Atalla Cap. 5), e^{+jwt}:
    rho(w) = rho0 / (1 - 2 J1(x)/(x J0(x))),  x = R sqrt(-j w rho0/eta).
    Entradas: w [rad/s] (array), R [m], rho0 [kg/m^3], eta [Pa.s]. Salida: rho [kg/m^3] (promedio sobre la sección = por poro).
    Se usa jve (J escalada por exp(|Im z|)) para evitar desbordes: el cociente J1/J0 no cambia."""
    w = np.asarray(w, dtype=float)
    x = R * np.sqrt(-1j * w * rho0 / eta)
    x = np.where(x.imag > 0, -x, x)               # rama con Im(x) <= 0 (sqrt principal ya la da; seguro)
    return rho0 / (1 - 2 * jve(1, x) / (x * jve(0, x)))


# ------------------------------------------------------------------ B2: poro cerrado por películas ([WM2022] sec. 5.1.1)
def varrho_efectiva(rho0, pel: pm.Pelicula, Gamma_p, Omega_f):
    """Masa efectiva fluido+película: varrho = rho0 + rho_p t Gamma_p/Omega_f [kg/m^3] ([MM2020 Ec. 2]: I = (rho0/varrho) I_f + (rho_p t/varrho) I_Gamma)."""
    return rho0 + pel.rho_p * pel.t * Gamma_p / Omega_f


def K_poro_cerrado_disco(w, R, l, pel: pm.Pelicula):
    """Conductividad K'(w) [m^2/(Pa.s)] de un conducto circular de radio R [m] cerrado por películas circulares empotradas separadas l [m],
    régimen cuasi-rígido w << w'_er:  K' = j w R^4 l/(192 E_p I)   [WM2022 sec. 5.1.1, antes de Ec. 42]. Se verifica con la flecha media
    de la placa empotrada bajo carga uniforme (ū = p R^4/(192 D)), ver puerta B."""
    return 1j * np.asarray(w) * R**4 * l / (192 * pel.D)          # con eta_p: D complejo -> fase de K' = pi/2 - atan(eta_p)


def w_er_cerrado(R, l, eta, pel: pm.Pelicula):
    """w'_er = 16 E_p I/(eta R^2 l) [rad/s]: frecuencia visco-elástica bajo la cual domina la elasticidad ([WM2022 sec. 5.1.1])."""
    return 16 * pel.D0 / (eta * R**2 * l)


def w_rr_cerrado(R, l, varrho, pel: pm.Pelicula):
    """w'_rr = 8 sqrt(E_p/varrho) sqrt(5 I/(3 R^4 l)) [rad/s]: resonancia local del poro cerrado ([WM2022 sec. 5.1.1])."""
    return 8 * np.sqrt(pel.E_p0 / varrho) * np.sqrt(5 * pel.I / (3 * R**4 * l))


# ------------------------------------------------------------------ B3: poro ciego cerrado por disco ([WM2022 Ecs. 55-58])
def G_dead_end_bessel(w, pel: pm.Pelicula, R, l_DE):
    """G(w) [m^3] = (Gamma_p/Omega_DE)(1/d^4)[(4/(dR)) (J0(dR)/J1(dR) + I0(dR)/I1(dR))^-1 - 1], d = (m_s w^2/D)^(1/4)  [WM2022 Ec. 58].
    Gamma_p = pi R^2, Omega_DE = pi R^2 l_DE. En w -> 0:  G(0) = R^4/(192 l_DE)  ([WM2022] tras Ec. 58). Entradas: w [rad/s], R, l_DE [m]."""
    w = np.asarray(w, dtype=float)
    d = (pel.m_s * w**2 / pel.D)**0.25                       # con eta_p: D complejo -> d complejo (raíz principal)
    x = d * R
    J0, J1 = (j0, j1) if np.isrealobj(x) else ((lambda z: jv(0, z)), (lambda z: jv(1, z)))   # j0/j1 de scipy solo aceptan reales
    ratio = J0(x) / J1(x) + ive(0, x) / ive(1, x)            # I0/I1 con escalado exp(-|Re x|) en numerador y denominador: cociente igual
    pref = (np.pi * R**2) / (np.pi * R**2 * l_DE)
    return pref / d**4 * ((4 / x) / ratio - 1)


def media_modo_disco(phi_lam, lam):
    """<phi_n> = (1/Gamma_p) int phi_n dGamma para phi_crudo = J0(lam s) - (J0(lam)/I0(lam)) I0(lam s), s = r/R:
    2 int_0^1 phi s ds = 2 [J1(lam) - (J0(lam)/I0(lam)) I1(lam)]/lam   (sin normalizar)."""
    return 2 * (j1(lam) - (j0(lam) / i0(lam)) * i1(lam)) / lam


def G_dead_end_modal(w, pel: pm.Pelicula, R, l_DE, N=12, residual_estatico=False):
    """Suma modal equivalente a la Ec. 58 [WM2022]: G(w) = (Gamma_p/Omega_DE)(D/m_s) sum_n <phi_n>^2/<phi_n^2> /(omega_n^2 - w^2),
    <.> = promedio sobre la película. Deducción: placa D lap2 u - m_s w^2 u = -(P-P_DE) -> u = -(P-P_DE) sum <phi_n> phi_n/(m_s(omega_n^2-w^2)) y
    int u dGamma = Gamma_p <u>; se compara con int u = -G Omega_DE (P-P_DE)/D (Ec. 54). Entradas: w [rad/s]; N modos. Salida: G [m^3]."""
    om, phi, lam = pm.modos_disco_analitico(pel, R, N)
    if pel.eta_p:
        om = om * np.sqrt(1 + 1j * pel.eta_p)            # omega_n^2 -> omega_n^2 (1 + j eta_p): D = D0 (1 + j eta_p), formas iguales
    w = np.asarray(w, dtype=float)
    xg, wg = np.polynomial.legendre.leggauss(200)
    s = 0.5 * (xg + 1); ws = 0.5 * wg
    suma = 0.0
    for n in range(N):
        crudo = j0(lam[n] * s) - (j0(lam[n]) / i0(lam[n])) * i0(lam[n] * s)
        m2 = 2 * np.sum(ws * s * crudo**2)               # <phi_crudo^2>
        m1 = media_modo_disco(None, lam[n])              # <phi_crudo>
        suma = suma + (m1**2 / m2) / (om[n]**2 - w**2)
    G = (pel.D / pel.m_s) * suma * (np.pi * R**2) / (np.pi * R**2 * l_DE)
    if residual_estatico:
        # flexibilidad estática residual: aporta lo que los modos truncados (n > N) suman en w -> 0, con G(0) exacto R^4/(192 l_DE) [WM2022 tras Ec. 58].
        # Es la corrección estándar "mode acceleration"; en w >> omega_N sigue siendo una aproximación de orden w^2/omega_{N+1}^2.
        G0_modal = (pel.D / pel.m_s) * sum((media_modo_disco(None, lam[n])**2 / (2 * np.sum(ws * s * (j0(lam[n] * s) - (j0(lam[n]) / i0(lam[n])) * i0(lam[n] * s))**2))) / om[n]**2
                                           for n in range(N)) / l_DE
        G = G + (R**4 / (192 * l_DE) - G0_modal)
    return G


def compresibilidad_dead_end(w, phi, G, D, P0=bc.AIRE['P_0'], gamma=bc.AIRE['gamma']):
    """C(w) [1/Pa] = phi beta + (1-phi)/(1/beta_DE + D/G(w)),  beta = beta_DE = 1/(gamma P0)  [WM2022 Ecs. 55-56] (adiabático sin conducción térmica).
    phi = fracción de volumen de poros conectados [-]; G [m^3] (Ec. 54/58); D = E_p I [N.m]. Convención: el paper define C por el volumen del
    FLUIDO (misma convención de poro que Allard)."""
    beta = 1.0 / (gamma * P0)
    return phi * beta + (1 - phi) / (1.0 / beta + D / G)


def C_limite_bajo(phi, G0, D, P0=bc.AIRE['P_0'], gamma=bc.AIRE['gamma']):
    """Límite w << omega_1: C -> Phi/P0, Phi = phi/gamma + (1-phi)/(gamma (1 + D/(G0 gamma P0)))  [1/Pa]."""
    Phi = phi / gamma + (1 - phi) / (gamma * (1 + D / (G0 * gamma * P0)))
    return Phi / P0


# ------------------------------------------------------------------ B4: asintóticos sobre una base con resistividad H_base(w)
def R_el(pel: pm.Pelicula, Gamma_p, Omega_f):
    """R_el = (D/Gamma_p + T)/Omega_f [N/m^4]: rigidez elástica de flexión + tensión por unidad de volumen de fluido [MM2020 Ec. 27].
    Gamma_p [m^2] área de película en la celda; Omega_f [m^3] volumen de fluido de la celda (mismas unidades de celda)."""
    return (pel.D / Gamma_p + pel.T) / Omega_f


def H_base_desde_rho(w, rho_eq):
    """H_base(w) = j w rho_eq(w) [Pa.s/m^2] (resistividad dinámica por poro); rho_eq [kg/m^3] (p. ej. rho0*alpha_JKD de biot_coeficientes)."""
    return 1j * np.asarray(w) * rho_eq


def H_cuasirigido(w, H_base, chi, Rel):
    """Película cuasi-rígida [MM2020 Ec. 43]:  H*(w) = [1/H_base + j w chi/R_el]^-1.  chi: adimensional O(1) [SUPUESTO por defecto 1.0].
    Validez (Ec. 44): w << R_el K_base/|chi|, K_base = 1/H_base. Devuelve (H*, razon) con razon = w |chi| |H_base|/R_el^... ver validez_cuasirigido."""
    return 1.0 / (1.0 / H_base + 1j * np.asarray(w) * chi / Rel)


def H_muy_flexible(w, H_base, chi, Rel):
    """Película muy flexible [MM2020 Ec. 57]:  H*(w) = H_base + R_el chi/(j w). Validez (Ec. 58): w >> R_el |chi| K_base [SUPUESTO chi = 1.0]."""
    return H_base + Rel * chi / (1j * np.asarray(w))


def validez_cuasirigido(w, H_base, chi, Rel, umbral=0.1):
    """Condición [MM2020 Ec. 44] w << R_el K_base/|chi|. Devuelve (razon, ok): razon = w|chi|/(R_el |K_base|), ok = razon < umbral
    ([SUPUESTO]: '<<' se toma como razón < 0.1)."""
    K = 1.0 / H_base
    razon = np.asarray(w) * abs(chi) / (np.abs(Rel) * np.abs(K))      # |R_el|: con eta_p R_el es complejo
    return razon, razon < umbral


def validez_muy_flexible(w, H_base, chi, Rel, umbral=10.0):
    """Condición [MM2020 Ec. 58] w >> R_el |chi| K_base. Devuelve (razon, ok): razon = w/(R_el |chi| |K_base|), ok = razon > umbral ([SUPUESTO] 10)."""
    K = 1.0 / H_base
    razon = np.asarray(w) / (np.abs(Rel) * abs(chi) * np.abs(K))
    return razon, razon > umbral


def imprimir_validez(f, razon, ok, nombre):
    """Imprime la condición evaluada y si se cumple en la banda (pedido: siempre)."""
    print(f"  [{nombre}] razón (máx en banda) = {np.max(razon):.3g}, (mín) = {np.min(razon):.3g}; se cumple en toda la banda: {bool(np.all(ok))}; "
          f"fracción de banda: {np.mean(ok):.0%}  [SUPUESTO: chi=1, umbral 10x]")


# ------------------------------------------------------------------ F5: comprobaciones de validez del fluido equivalente (Etapa 4 de HOJA_DE_RUTA_FAILS.md)
def validez_F5(ell, lam_min, dim_min, f1, f_max, umbral_lambda=0.1, umbral_escala=0.2, carga_fluido=0.12):
    """Las 3 comprobaciones de las hipótesis del modelo, SIEMPRE evaluadas (función pura, sin FEM). Devuelve lista de dicts
    (id, nombre, valor, umbral, estado 'OK'|'AVISO', motivo). Estado AVISO si valor > umbral (en el umbral: OK).
      1 longitud de onda vs celda: l / lambda_min <= 0.1                         [SUPUESTO: criterio del usuario]
      2 razón de escalas: l / (menor dimensión de la muestra) <= 0.2             [SUPUESTO: heurístico del usuario]
      3 rigidez (película cuasi-rígida en la banda): f_max / ((1 - carga) f1) <= 1, con f1 en vacío y la carga de fluido que baja la
        resonancia ~8-12 % (se toma 12 %, el caso desfavorable)                  [SUPUESTO: interpretación de 'rigidez' en el encargo]
    ell: tamaño de celda [m]; lam_min [m]; dim_min [m]; f1 [Hz]; f_max [Hz]."""
    pruebas = [(1, 'l/lambda_min (longitud de onda vs celda)', ell / lam_min, umbral_lambda,
                'la separación de escalas con la onda se debilita'),
               (2, 'l/(menor dimensión de la muestra) (razón de escalas)', ell / dim_min, umbral_escala,
                'la muestra contiene pocas celdas: fluido equivalente fuera de su rango de validez homogeneizado (solo cualitativo)'),
               (3, 'f_max/((1-carga) f1) (rigidez de la película)', f_max / ((1 - carga_fluido) * f1), 1.0,
                'la banda alcanza la resonancia de la película (con carga de fluido): la película NO es cuasi-rígida')]
    return [dict(id=i, nombre=n, valor=float(v), umbral=float(u), estado=('AVISO' if v > u else 'OK'), motivo=m) for i, n, v, u, m in pruebas]


def texto_validez_F5(c):
    """Línea impresa de una comprobación (formato que parsea permeo_validar.puerta_F)."""
    return (f"[F5] {c['id']}/3 {c['nombre']}: valor = {c['valor']:.6g} (umbral <= {c['umbral']:g}) -> {c['estado']}"
            + (f"  ({c['motivo']})" if c['estado'] == 'AVISO' else ''))


# ------------------------------------------------------------------ B5: orden de magnitud (informativo)
def omega_g_orden(Rel, varrho, alpha_inf):
    """w_g [rad/s] con w_g^2 = R_el/(varrho alpha_inf). INFORMATIVO. OJO: no aparece literal en los papers: [JFM2017 Ec. 3.10] es
    w_g^2 = E_p I theta_g/(varrho alpha_inf) con theta_g = O(Gamma_p/(h^4 Omega_f)) (factor geométrico del modo) y [MM2020 Ec. 63] es
    w_g^2 = R_el E(v,v)/(varrho I(v,v)) = O(R_el/varrho) (sin alpha_inf). Aquí se usa la forma pedida como estimación de orden de magnitud."""
    return np.sqrt(Rel / (varrho * alpha_inf))


# ------------------------------------------------------------------ puerta B
def _fila(nombre, valor, ref, tol, ok, etiqueta):
    return (nombre, valor, ref, tol, bool(ok), etiqueta)


def puerta_B(verbose=True):
    filas = []
    pei = pm.Pelicula(E=6.9e9, nu=0.36, rho_p=1200.0, t=75e-6)
    R, lDE = 17e-3, 20e-3
    om1 = pm.modos_disco_analitico(pei, R, 1)[0][0]
    # --- B3: suma modal vs Bessel. N_B3 = 16: el menor N que cumple 1e-5 sin corrección (medido, Etapa 3 de HOJA_DE_RUTA_FAILS.md:
    # N=8 1.0e-4, 12 1.48e-5, 16 3.7e-6, 24 5.2e-7, 32 1.3e-7; máx. siempre en w = 5 w1). Antes 12 (no cumplía). No se usa la corrección
    # estática por defecto porque fuerza G(0) = R^4/(192 l) y volvería trivial la fila 'G(0) modal vs R^4/(192 l)'.
    N_B3 = 16
    ws = om1 * np.array([0.0, 0.1, 0.3, 0.6, 0.9, 1.3, 2.0, 5.0])
    Gm = G_dead_end_modal(ws, pei, R, lDE, N_B3)
    Gb = np.empty_like(Gm)
    Gb[1:] = G_dead_end_bessel(ws[1:], pei, R, lDE)
    Gb[0] = np.nan
    rel = np.abs(Gm[1:] / Gb[1:] - 1)
    filas.append(_fila(f'B3 suma modal ({N_B3}) vs Bessel, max rel', f"{rel.max():.2e}", '0', '1e-5', rel.max() < 1e-5, '[VERIFICADO]'))
    G0 = R**4 / (192 * lDE)
    Gm_r = G_dead_end_modal(ws[1:], pei, R, lDE, 12, residual_estatico=True)
    rel_r = np.abs(Gm_r / Gb[1:] - 1)
    filas.append(_fila('B3 [extra] 12 modos + flexib. estática residual', f"{rel_r.max():.2e}", '0', '1e-5', rel_r.max() < 1e-5, '[VERIFICADO]'))
    Gm24 = G_dead_end_modal(ws[1:], pei, R, lDE, 24)
    filas.append(_fila('B3 [info] 24 modos sin corrección', f"{np.max(np.abs(Gm24 / Gb[1:] - 1)):.2e}", '0', '1e-5', np.max(np.abs(Gm24 / Gb[1:] - 1)) < 1e-5, '[VERIFICADO]'))
    filas.append(_fila('B3 G(0) modal vs R^4/(192 l)', f"{abs(Gm[0] / G0 - 1):.2e}", '0', '1e-5', abs(Gm[0] / G0 - 1) < 1e-5, '[PAPER]'))
    wsm = 1e-3 * om1
    Gsm = G_dead_end_bessel(wsm, pei, R, lDE)
    filas.append(_fila('B3 G(1e-3 w1) Bessel vs R^4/(192 l)', f"{abs(Gsm / G0 - 1):.2e}", '~(w/w1)^2', '1e-5', abs(Gsm / G0 - 1) < 1e-5, '[PAPER]'))
    # límite de C a baja frecuencia
    phi = 0.5
    C_lo = compresibilidad_dead_end(wsm, phi, Gsm, pei.D)
    C_ref = C_limite_bajo(phi, G0, pei.D)
    filas.append(_fila('B3 C(w<<w1) vs Phi/P0', f"{abs(C_lo / C_ref - 1):.2e}", '0', '1e-5', abs(C_lo / C_ref - 1) < 1e-5, '[PAPER]'))
    # polo/antirresonancia: G -> infinito en w1 -> C -> phi beta + 0 ... en resonancia D/G -> 0, C = beta
    Cres = compresibilidad_dead_end(om1 * (1 - 1e-6), phi, G_dead_end_bessel(om1 * (1 - 1e-6), pei, R, lDE), pei.D)
    beta = 1 / (bc.AIRE['gamma'] * bc.AIRE['P_0'])
    filas.append(_fila('B3 C(w1) -> beta (drum rígido pierde rigidez)', f"{abs(Cres / beta - 1):.2e}", '0', '1e-3', abs(Cres / beta - 1) < 1e-3, '[VERIFICADO]'))
    # --- B2: constante 192 por teoría clásica de placas (flecha media), independiente de las fórmulas del paper
    xg, wg = np.polynomial.legendre.leggauss(200)
    s = 0.5 * (xg + 1); ws_ = 0.5 * wg
    u_media = 2 * np.sum(ws_ * s * (1 - s**2)**2 / 64) * R**4          # p=1: u = (R^2-r^2)^2/(64 D) (D omitido), promedio sobre el disco
    filas.append(_fila('B2 flecha media = R^4/(192 D) (clásico)', f"{abs(u_media * 192 / R**4 - 1):.2e}", '0', '1e-12', abs(u_media * 192 / R**4 - 1) < 1e-12, '[VERIFICADO]'))
    l = 30e-3
    Kp = K_poro_cerrado_disco(2 * np.pi * 5.0, R, l, pei)
    filas.append(_fila("B2 K'(w) = j w l u_media/G (K' por flecha media)", f"{abs(Kp / (1j * 2 * np.pi * 5.0 * l * u_media / pei.D) - 1):.2e}", '0', '1e-12',
                       abs(Kp / (1j * 2 * np.pi * 5.0 * l * u_media / pei.D) - 1) < 1e-12, '[VERIFICADO]'))
    eta = bc.AIRE['eta_aire']
    wer = w_er_cerrado(R, l, eta, pei)
    varr = varrho_efectiva(bc.AIRE['rho0'], pei, np.pi * R**2, np.pi * R**2 * l)
    wrr = w_rr_cerrado(R, l, varr, pei)
    filas.append(_fila("B2 w'_er [rad/s] (informativo, PEI R=17 l=30 mm)", f"{wer:.3g}", '16 Ep I/(eta R^2 l)', '', True, '[PAPER]'))
    filas.append(_fila("B2 w'_rr [rad/s] (informativo)", f"{wrr:.3g}", '8 sqrt(Ep/varrho) sqrt(5I/(3R^4 l))', '', True, '[PAPER]'))
    # --- B1: Zwikker-Kosten y límites
    Rz = 0.5e-3
    rho0 = bc.AIRE['rho0']
    rho_lo = rho_zwikker_kosten(2 * np.pi * 1e-6, Rz)           # x^2 ~ 1e-7: serie O(x^2) ~ 1e-8, redondeo 1e-16/x^2 ~ 1e-9
    ref_lo = 8 * eta / (1j * 2 * np.pi * 1e-6 * Rz**2)
    filas.append(_fila('B1 w->0: rho vs 8 eta/(j w R^2)', f"{abs(rho_lo / ref_lo - 1):.2e}", '0', '1e-6', abs(rho_lo / ref_lo - 1) < 1e-6, '[VERIFICADO]'))
    wh = (3e3)**2 * eta / (rho0 * Rz**2)                    # |x| = 3e3: capa viscosa << R
    rho_hi = rho_zwikker_kosten(wh, Rz)
    dev = abs(rho_hi / rho0 - 1)
    filas.append(_fila('B1 w->inf: |rho/rho0 - 1| (<~ 2/|x|, |x|=3e3)', f"{dev:.2e}", '->0 como 1/|x|', '2/|x|', dev < 2 / 3e3 * 1.5, '[VERIFICADO]'))
    filas.append(_fila('B1 signo: Re rho>0 e Im rho<0 (e^{+jwt})', f"{rho_lo.real:.1e},{rho_lo.imag:.1e}", 'Re>0, Im<0', '', rho_hi.real > 0 and rho_lo.imag < 0, '[VERIFICADO]'))
    # --- B4: límites y pasividad
    par = dict(**bc.AIRE, phi=0.97, sigma=25e3, alpha_inf=1.02, Lambda=90e-6, Lambda_p=180e-6)
    f = np.linspace(100, 1000, 91); w = 2 * np.pi * f
    al = bc.alpha_JKD(w, par['phi'], par['sigma'], par['alpha_inf'], par['Lambda'], par['rho0'], par['eta_aire'])
    Hb = H_base_desde_rho(w, par['rho0'] * al)
    Hq = H_cuasirigido(w, Hb, 1.0, 1e18); Hf = H_muy_flexible(w, Hb, 1.0, 1e-3)
    filas.append(_fila('B4 cuasi-rígida: R_el->inf => H*->H_base', f"{np.max(np.abs(Hq / Hb - 1)):.1e}", '0', '1e-6', np.max(np.abs(Hq / Hb - 1)) < 1e-6, '[VERIFICADO]'))
    filas.append(_fila('B4 muy flexible: R_el->0 => H*->H_base', f"{np.max(np.abs(Hf / Hb - 1)):.1e}", '0', '1e-6', np.max(np.abs(Hf / Hb - 1)) < 1e-6, '[VERIFICADO]'))
    Hq2 = H_cuasirigido(w, Hb, 1.0, 5e5); Hf2 = H_muy_flexible(w, Hb, 1.0, 5e5)
    filas.append(_fila('B4 pasividad: Re H*>0 (ambos)', f"{min(Hq2.real.min(), Hf2.real.min()):.2e}", '>0', '', Hq2.real.min() > 0 and Hf2.real.min() > 0, '[VERIFICADO]'))
    if verbose:
        print("| Puerta B (nombre)                                    | valor        | referencia                   | tolerancia | res  | etiqueta     |")
        for fl in filas:
            print(f"| {fl[0]:<52} | {fl[1]:>12} | {fl[2]:>28} | {fl[3]:>10} | {'PASS' if fl[4] else 'FAIL':<4} | {fl[5]:<12} |")
        print("\nAvisos:\n - B4 es una aproximación de ingeniería sobre una base sin películas reales: [SUPUESTO] (chi = 1.0 por defecto).")
        print(" - B5 omega_g^2 = R_el/(varrho alpha_inf): orden de magnitud pedido; no figura literal en JFM Ec. 3.10 ni MM Ec. 63 (ver docstring).")
    return filas


if __name__ == '__main__':
    if '--test' in sys.argv:
        fl = puerta_B()
        sys.exit(0 if all(x[4] for x in fl) else 1)
    print("python permeo_analitico.py --test")
