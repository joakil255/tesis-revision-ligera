# Coeficientes de la teoría de Biot para material poroelástico (convención e^{+j w t}).
# Referencia ÚNICA de las fórmulas: Allard & Atalla, "Propagation of Sound in Porous Media", 2a ed. (2009)
# (PDF del repo: sound-propagation-in-porous-media_atala.pdf). Entre paréntesis va el número de ecuación del libro.
#
#   JCAL (cap. 5):  alpha(w)  (5.36) Johnson-Koplik-Dashen,   K(w) (5.34)-(5.35) Lafarge  (magnitudes POR POROS)
#   Biot (cap. 6):  rho11,rho12,rho22 (6.56 generalizada con alpha(w)),  P,Q,R (6.18)-(6.20) y (6.26)-(6.28)
#   (u,p)  (6.A):   rho_t (6.A.16),  gamma_t (6.A.19),  sigma_hat con Lame del marco en vacío (6.A.2)/(6.29)
#   TMM 1D (6.6):   impedancia de superficie de una capa sobre pared rígida (6.106)-(6.108)
#
# Convención de phi (Allard): rho_eq = alpha*rho0 y K_f son del aire EN LOS POROS; rho22 = phi*rho0*alpha, R = phi*K_f.
# Los modelos 'fluido equivalente' de tarea3_materiales.py usan magnitudes por volumen total: rho_g = rho_poro/phi y K_g = K_poro/phi.
import numpy as np

AIRE = dict(rho0=1.204, eta_aire=1.84e-5, kappa=0.02567, c_p=1006.0, gamma=1.4, P_0=101325.0)


def c0_aire(par):
    return np.sqrt(par['gamma'] * par['P_0'] / par['rho0'])


# ---------------------------------------------------------------- fluido en los poros (JCAL)
def alpha_JKD(w, phi, sigma, alpha_inf, Lam, rho0, eta):
    """Tortuosidad dinámica (5.36): alpha = (nu phi / (j w q0)) sqrt(1 + (2 alpha_inf q0/(Lam phi))^2 j w/nu) + alpha_inf,
    con q0 = eta/sigma (permeabilidad viscosa estática) y nu = eta/rho0."""
    nu = eta / rho0
    q0 = eta / sigma
    return nu * phi / (1j * w * q0) * np.sqrt(1 + (2 * alpha_inf * q0 / (Lam * phi))**2 * 1j * w / nu) + alpha_inf


def alphap_Lafarge(w, phi, Lam_p, k0_p, rho0, kappa, c_p):
    """alpha'(w) (5.35) con p'=1: (nu' phi/(j w q0')) sqrt(1 + (2 q0'/(phi Lam'))^2 j w/nu') + 1, nu' = kappa/(rho0 c_p), q0' = k0'."""
    nup = kappa / (rho0 * c_p)
    return nup * phi / (1j * w * k0_p) * np.sqrt(1 + (2 * k0_p / (phi * Lam_p))**2 * 1j * w / nup) + 1


def K_Lafarge(w, phi, Lam_p, k0_p, rho0, kappa, c_p, gamma, P_0):
    """Módulo de compresibilidad del aire en los poros (5.34): K = P0 / (1 - (gamma-1)/(gamma alpha'))."""
    ap = alphap_Lafarge(w, phi, Lam_p, k0_p, rho0, kappa, c_p)
    return P_0 / (1 - (gamma - 1) / (gamma * ap))


def fluido_poros(w, par, sin_perdidas=False):
    """(rho_eq, K_eq) del aire EN LOS POROS. Si par trae 'fluido_poros' (callable w -> (rho_eq, K_eq)) se usa tal cual (sirve para
    reproducir otro modelo, p. ej. el 'granular' de tarea3_materiales.py). sin_perdidas: alpha = alpha_inf, K = gamma P0 (reales)."""
    if sin_perdidas:
        return par['rho0'] * par['alpha_inf'] + 0j, par['gamma'] * par['P_0'] + 0j
    if par.get('fluido_poros') is not None:
        return par['fluido_poros'](w)
    al = alpha_JKD(w, par['phi'], par['sigma'], par['alpha_inf'], par['Lambda'], par['rho0'], par['eta_aire'])
    K = K_Lafarge(w, par['phi'], par['Lambda_p'], par['k0_p'], par['rho0'], par['kappa'], par['c_p'], par['gamma'], par['P_0'])
    return par['rho0'] * al, K


# ---------------------------------------------------------------- marco elástico
def marco(par, sin_perdidas=False):
    """(N, Kb, lam_hat): módulo de corte, módulo volumétrico en vacío (6.29) y Lame lambda_hat = Kb - 2N/3 del marco (complejos)."""
    E = par['E_s'] * (1 + 1j * (0.0 if sin_perdidas else par['eta_s']))
    nu = par['nu_s']
    N = E / (2 * (1 + nu))
    Kb = 2 * N * (nu + 1) / (3 * (1 - 2 * nu))
    return N, Kb, Kb - 2 * N / 3


# ---------------------------------------------------------------- coeficientes de Biot y de la formulación (u,p)
def coef_biot(w, par, sin_perdidas=False):
    """Todos los coeficientes de Biot y de la formulación mixta (u,p) a la frecuencia angular w.
    par: phi, sigma, alpha_inf, Lambda, Lambda_p, k0_p, rho1 (densidad del marco por volumen total), E_s, nu_s, eta_s,
         Ks (None = granos incompresibles), y las constantes del aire (rho0, eta_aire, kappa, c_p, gamma, P_0)."""
    phi, rho0, rho1 = par['phi'], par['rho0'], par['rho1']
    rho_eq, Kf = fluido_poros(w, par, sin_perdidas)
    al = rho_eq / rho0
    r22 = phi * rho0 * al                    # = phi rho0 + rho_a - j sigma phi^2 G/w   (6.56)
    r12 = phi * rho0 - r22                   # r12 + r22 = phi rho0   (6.39)
    r11 = rho1 - r12                         # r11 + r12 = rho1       (6.40)
    N, Kb, lam_hat = marco(par, sin_perdidas)
    Ks = par.get('Ks')
    if Ks is None:                           # granos incompresibles (6.26)-(6.28)
        R = phi * Kf
        Q = (1 - phi) * Kf
        P = 4 * N / 3 + Kb + (1 - phi)**2 / phi * Kf
    else:                                    # caso general (6.18)-(6.20)
        den = 1 - phi - Kb / Ks + phi * Ks / Kf
        P = (1 - phi) * (1 - phi - Kb / Ks) * Ks + phi * Ks / Kf * Kb
        P = P / den + 4 * N / 3
        Q = (1 - phi - Kb / Ks) * phi * Ks / den
        R = phi**2 * Ks / den
    rho_t = r11 - r12**2 / r22               # (6.A.16)
    gam = phi * (r12 / r22 - Q / R)          # (6.A.19)
    cK = 1 - phi * (1 + Q / R)               # = Kb/Ks (0 si Ks -> inf): acople superficial con el aire (ver tarea3_biot.py)
    return dict(rho_eq=rho_eq, K_f=Kf, alpha=al, rho11=r11, rho12=r12, rho22=r22, P=P, Q=Q, R=R, N=N, Kb=Kb, lam_hat=lam_hat,
                rho_t=rho_t, gam=gam, cK=cK)


# ---------------------------------------------------------------- ondas de Biot (6.67)-(6.72)
def ondas_biot(w, cf):
    """Números de onda delta_{1,2} (compresionales, Im<0 para e^{+jwt}), razones mu_{1,2} (6.71) y delta_3 (corte, 6.83)."""
    P, Q, R, r11, r12, r22, N = (cf[k] for k in ('P', 'Q', 'R', 'rho11', 'rho12', 'rho22', 'N'))
    B = P * r22 + R * r11 - 2 * Q * r12
    Dl = B**2 - 4 * (P * R - Q**2) * (r11 * r22 - r12**2)
    d2 = [w**2 / (2 * (P * R - Q**2)) * (B - np.sqrt(Dl)), w**2 / (2 * (P * R - Q**2)) * (B + np.sqrt(Dl))]
    d = []
    for x in d2:
        s = np.sqrt(x)
        d.append(s if s.imag <= 0 else -s)
    mu = [(P * di**2 - w**2 * r11) / (w**2 * r12 - Q * di**2) for di in d]
    d3 = np.sqrt(w**2 / N * (r11 * r22 - r12**2) / r22)
    d3 = d3 if d3.imag <= 0 else -d3
    return d, mu, d3


# ---------------------------------------------------------------- TMM 1D: capa poroelástica sobre pared rígida (cap. 6.6)
def impedancia_capa_biot(w, par, l, sin_perdidas=False, metodo='det'):
    """Z = p(-l)/u_aire(-l) en x=-l (incidencia normal, pared rígida en x=0). 'det': det(6.106)=0 (lineal en Z);
    'cerrada': (6.107)-(6.108). Los dos deben coincidir (chequeo de transcripción)."""
    cf = coef_biot(w, par, sin_perdidas)
    phi = par['phi']
    d, mu, _ = ondas_biot(w, cf)
    P, Q, R = cf['P'], cf['Q'], cf['R']
    Zs = [(P + Q * mu[i]) * d[i] / w for i in range(2)]               # (6.77)
    Zf = [(R + Q / mu[i]) * d[i] / (phi * w) for i in range(2)]       # (6.75)
    if metodo == 'cerrada':
        t = [np.tan(d[i] * l) for i in range(2)]
        D = ((1 - phi + phi * mu[1]) * (Zs[0] - (1 - phi) * Zf[0] * mu[0]) * t[1]
             + (1 - phi + phi * mu[0]) * (Zf[1] * mu[1] * (1 - phi) - Zs[1]) * t[0])
        return -1j * (Zs[0] * Zf[1] * mu[1] - Zs[1] * Zf[0] * mu[0]) / D

    def det(Z):
        M = np.array([[-(1 - phi) * Z, -2 * Zs[0] * np.cos(d[0] * l), -2 * Zs[1] * np.cos(d[1] * l)],
                      [-Z, -2 * Zf[0] * mu[0] * np.cos(d[0] * l), -2 * Zf[1] * mu[1] * np.cos(d[1] * l)],
                      [1, 2j * np.sin(d[0] * l) * (phi * mu[0] + 1 - phi), 2j * np.sin(d[1] * l) * (phi * mu[1] + 1 - phi)]],
                     dtype=complex)
        return np.linalg.det(M)
    d0, d1 = det(0.0), det(1.0)
    return -d0 / (d1 - d0)


def impedancia_capa_rigida(w, par, l, sin_perdidas=False):
    """Capa de fluido equivalente (marco inmóvil) sobre pared rígida: Z = -j (Zc/phi) cot(k l), Zc = sqrt(rho_eq K_eq) POR POROS.
    Zc se toma como rho_eq w / k (igual a sqrt(rho_eq K_eq) cuando las dos raíces principales son consistentes): así Z es par en k y no depende
    de la rama de la raíz. Con Re(K_eq) < 0 (p. ej. dead_end y mixta cerca de 900 Hz) el producto de dos raíces principales por separado puede dar -rho_eq."""
    rho_eq, Kf = fluido_poros(w, par, sin_perdidas)
    k = w * np.sqrt(rho_eq / Kf)
    Zc = rho_eq * w / k
    return -1j * Zc / par['phi'] / np.tan(k * l)


def R_de_Z(Z, rho0, c0):
    """Coeficiente de reflexión de una impedancia de superficie p/v (velocidad hacia el material), e^{+jwt}."""
    Z0 = rho0 * c0
    return (Z - Z0) / (Z + Z0)


# ---------------------------------------------------------------- criterios de validez de modelo (Allard & Atalla, 6.5.3, 11.3.4)
def f_desacople(par):
    """Frecuencia de desacople de Zwikker-Kosten (6.90): f_d = sigma phi^2 / (2 pi rho1). Sobre f_d el marco rígido es lícito;
    bajo f_d marco y aire están fuertemente acoplados."""
    return par['sigma'] * par['phi']**2 / (2 * np.pi * par['rho1'])


def f_resonancia_marco(par, l):
    """Resonancia lambda/4 de la onda del marco (6.110): f_r = (1/4l) sqrt(Re(Kc)/rho1), Kc = Kb + 4N/3 (módulo de onda P del marco en vacío)."""
    N, Kb, _ = marco(par)
    return np.sqrt(np.real(Kb + 4 * N / 3) / par['rho1']) / (4 * l)


def criterio_FSI(w, par):
    """(|Kc/Kf|, FSI): Beranek |Kc/Kf|, con Kc = Kb módulo volumétrico del marco en vacío y Kf = K_f del aire en poros (11.3.4);
    FSI = |(rho_limp/rho_c) (Kc/Kf)| con rho_c = rho1 - rho12/phi (11.54) [definición del libro].
    El UMBRAL del criterio de Doutres et al. NO está verificado (arXiv 0810.3126 no accesible): el libro solo cita que
    relaja |Kc/Kf| < 0.05 (Beranek) a < 0.2."""
    cf = coef_biot(w, par)
    phi = par['phi']
    rho_eq_t = cf['rho22'] / phi**2
    rho_limp = cf['rho_t'] * rho_eq_t / (cf['rho_t'] + rho_eq_t * cf['gam']**2)
    rho_c = par['rho1'] - cf['rho12'] / phi
    Kc = cf['Kb']
    return abs(Kc / cf['K_f']), abs(rho_limp / rho_c * Kc / cf['K_f'])
