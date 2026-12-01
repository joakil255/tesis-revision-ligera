# Fase 2, Etapa A: modos propios de la película (placa de Kirchhoff axisimétrica) EN VACÍO.
# Se usan en la Etapa D (superposición modal: la velocidad normal de la película v_N = sum_n s_n phi_n) y en la Etapa B.
#
# Formulación [JFM2017 sec. 2.1, Ec. 2.30, 2.34-2.35]: placa delgada de rigidez D = E_p I, E_p = E/(1-nu^2), I = t^3/12,
# masa superficial m_s = rho_p t. Forma de flexión N(v,w) = (1-nu) e:e' + nu lap(v) lap(w) [JFM2017 Ec. 2.35]; en axisimetría
# (v = v(r)): e_rr = v'', e_tt = v'/r, e:e' = v'' w'' + v' w'/r^2, lap v = v'' + v'/r.
# Membrana tensada sin flexión: [MM2020 Ec. 20a].
#
# Convención de normalización (pedida): integral_{Gamma_p} phi_n phi_m dGamma = Gamma_p delta_nm, dGamma = 2 pi r dr.
# Entonces (T = 0)  integral N(phi_n, phi_m) dGamma = (m_s omega_n^2 / D) Gamma_p delta_nm.
# Con tensión T: D int N + T int grad(phi_n).grad(phi_m) = m_s omega_n^2 Gamma_p delta_nm (la rigidez total modal).
#
# Uso:  python permeo_modos_pelicula.py --test
import sys
import warnings
from dataclasses import dataclass
import numpy as np
from scipy.special import j0, j1, i0, i1, jn_zeros
from scipy.optimize import brentq
from scipy.linalg import eigh, solve


@dataclass
class Pelicula:
    """Propiedades de la película. E [Pa], nu [-], rho_p [kg/m^3], t [m], T tensión por unidad de ancho [N/m],
    eta_p [-] factor de pérdida (histerético) de la película: E -> E (1 + j eta_p), con e^{+j w t} (eta_p >= 0 disipa).
    Con eta_p = 0 (por defecto) E_p y D son reales y exactamente los de antes. Con eta_p > 0 son complejos:
    D = D0 (1 + j eta_p), y el término elástico de la forma débil, D/(j w) int N(v_N, w_N), gana la parte real positiva D0 eta_p / w
    (disipación). E_p0 y D0 son siempre las partes de almacenamiento (reales): con ellas se calculan los modos en vacío (omega_n reales)."""
    E: float
    nu: float
    rho_p: float
    t: float
    T: float = 0.0
    eta_p: float = 0.0

    @property
    def E_p0(self):     # [Pa] módulo aparente de almacenamiento (real) [JFM2017 sec. 2.1]
        return self.E / (1 - self.nu**2)

    @property
    def E_p(self):      # [Pa] módulo aparente; complejo E_p0 (1 + j eta_p) si eta_p != 0
        return self.E_p0 if self.eta_p == 0 else self.E_p0 * (1 + 1j * self.eta_p)

    @property
    def I(self):        # [m^3] momento de inercia por unidad de ancho
        return self.t**3 / 12

    @property
    def D0(self):       # [N.m] rigidez de flexión de almacenamiento (real)
        return self.E_p0 * self.I

    @property
    def D(self):        # [N.m] rigidez de flexión; D0 (1 + j eta_p) si eta_p != 0
        return self.E_p * self.I

    @property
    def m_s(self):      # [kg/m^2] masa superficial
        return self.rho_p * self.t


def lambdas_disco(n):
    """Raíces lam_n de J0(l) I1(l) + I0(l) J1(l) = 0 (disco empotrado, modos axisimétricos). Entrada: n [-]. Salida: array [-].
    Se buscan por bisección entre ceros consecutivos del producto (cambio de signo); valores esperados 3.1962, 6.3064, 9.4395, 12.5771."""
    f = lambda l: j0(l) * i1(l) + i0(l) * j1(l)
    # para l grande I0~I1 -> f ~ I (J0+J1) : las raíces están cerca de los ceros de J0+J1; se rastrean con pasos finos
    xs = np.linspace(0.5, 3.2 * n + 3, 4000 * max(1, n // 4 + 1))
    # f crece como e^l: se normaliza por I1 para evitar desbordes
    g = lambda l: j0(l) * (i1(l) / i1(l)) + (i0(l) / i1(l)) * j1(l)
    fx = g(xs)
    raices = []
    for a, b, fa, fb in zip(xs[:-1], xs[1:], fx[:-1], fx[1:]):
        if fa * fb < 0:
            raices.append(brentq(g, a, b, xtol=1e-14))
            if len(raices) == n:
                break
    return np.array(raices)


def modos_disco_analitico(pel: Pelicula, R, N):
    """Modos axisimétricos del disco empotrado de radio R [m] (placa de Kirchhoff) [Leissa; JFM2017 sec. 2.1 con borde Ec. 2.31].
    phi_n(r) = J0(lam_n r/R) - (J0(lam_n)/I0(lam_n)) I0(lam_n r/R);  omega_n = (lam_n/R)^2 sqrt(D/m_s) [rad/s].
    Devuelve (omega [rad/s] (N,), phi: callable (n, r[m]) -> valores normalizados con <phi^2> = 1, lam [-])."""
    lam = lambdas_disco(N)
    omega = (lam / R)**2 * np.sqrt(pel.D0 / pel.m_s)      # D0: modos en vacío con la rigidez de almacenamiento (real); eta_p entra en Pi_m (permeo_celda.py)

    def _crudo(n, r):
        l = lam[n]
        return j0(l * r / R) - (j0(l) / i0(l)) * i0(l * r / R)
    # normalización: (1/Gamma_p) int phi^2 2 pi r dr = 1  ->  2 int_0^1 phi^2 s ds = 1   (cuadratura Gauss-Legendre, exacta a ~1e-15)
    xg, wg = np.polynomial.legendre.leggauss(200)
    s = 0.5 * (xg + 1); ws = 0.5 * wg
    norma = np.array([np.sqrt(2 * np.sum(ws * s * _crudo(n, s * R)**2)) for n in range(N)])

    def phi(n, r):
        return _crudo(n, np.asarray(r, dtype=float)) / norma[n]
    return omega, phi, lam


def modos_membrana_analitico(pel: Pelicula, R, N):
    """Membrana tensada sin flexión [MM2020 Ec. 20a]: phi_n = J0(mu_n r/R), mu_n ceros de J0; omega_n = (mu_n/R) sqrt(T/m_s) [rad/s].
    Devuelve (omega, phi(n, r) normalizada con <phi^2> = 1, mu)."""
    mu = jn_zeros(0, N)
    omega = (mu / R) * np.sqrt(pel.T / pel.m_s)
    xg, wg = np.polynomial.legendre.leggauss(200)
    s = 0.5 * (xg + 1); ws = 0.5 * wg
    norma = np.array([np.sqrt(2 * np.sum(ws * s * j0(mu[n] * s)**2)) for n in range(N)])

    def phi(n, r):
        return j0(mu[n] * np.asarray(r, dtype=float) / R) / norma[n]
    return omega, phi, mu


# ------------------------------------------------------------------ modos numéricos: placa axisimétrica 1D, Hermite cúbicos
def _hermite(xi, h):
    """Base de Hermite cúbica en [0,1] escalada por h: devuelve (H, dH/dr, d2H/dr2), cada una (4, nq). Grados: (w_a, w'_a, w_b, w'_b)."""
    H = np.array([1 - 3 * xi**2 + 2 * xi**3, h * (xi - 2 * xi**2 + xi**3), 3 * xi**2 - 2 * xi**3, h * (-xi**2 + xi**3)])
    d1 = np.array([(-6 * xi + 6 * xi**2) / h, 1 - 4 * xi + 3 * xi**2, (6 * xi - 6 * xi**2) / h, -2 * xi + 3 * xi**2])
    d2 = np.array([(-6 + 12 * xi) / h**2, (-4 + 6 * xi) / h, (6 - 12 * xi) / h**2, (-2 + 6 * xi) / h])
    return H, d1, d2


@dataclass
class ModosNumericos:
    omega: np.ndarray          # [rad/s]
    r_nodos: np.ndarray        # [m]
    coef: np.ndarray           # (ndof, N) coeficientes Hermite normalizados (<phi^2> = 1)
    Gamma_p: float             # [m^2]
    rigidez_modal: np.ndarray
    residuo: float = 0.0       # max ||K x - lam M x|| / ||lam M x|| (adimensional)
      # int (D N(phi,phi) + T |grad phi|^2) dGamma [N.m... = m_s omega^2 Gamma_p], informativo
    rigidez_flexion: np.ndarray = None   # (N, N) S_mn = int D0 N(phi_m, phi_n) dGamma [N/m] (solo la flexión; no es diagonal si T > 0).
                                         # Con eta_p: la rigidez modal compleja es diag(m_s omega_n^2 Gamma_p) + j eta_p S (permeo_celda.py)

    def phi(self, n, r):
        """Evalúa el modo n en r [m] (array). Interpolación Hermite exacta."""
        r = np.asarray(r, dtype=float)
        idx = np.clip(np.searchsorted(self.r_nodos, r, side='right') - 1, 0, len(self.r_nodos) - 2)
        out = np.zeros_like(r)
        for e in np.unique(idx):
            m = idx == e
            ra, rb = self.r_nodos[e], self.r_nodos[e + 1]
            h = rb - ra
            H, _, _ = _hermite((r[m] - ra) / h, h)
            dofs = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
            out[m] = self.coef[dofs, n] @ H
        return out


def modos_numericos(pel: Pelicula, R, N, R_i=0.0, borde_interior='libre', nel=400, usar_flexion=True, nq=6):
    """Modos axisimétricos de D lap(lap u) - T lap u = m_s omega^2 u por Rayleigh-Ritz con Hermite cúbicos (C1).
    Disco (R_i = 0): regularidad en r = 0 (w'(0) = 0). Anillo (R_i > 0): borde interior 'libre' | 'empotrado' | 'apoyado' [SUPUESTO: libre].
    Empotrado en r = R. Energía (por 2 pi): U = 1/2 int [D((1-nu)(w''^2 + w'^2/r^2) + nu (w''+w'/r)^2) + T w'^2] r dr  [JFM2017 Ec. 2.35].
    usar_flexion=False -> membrana pura (solo T), con w' libre y solo w continuo exigido (se usa la misma base; D = 0).
    Entradas: R, R_i [m]; N modos; nel elementos. Salida: ModosNumericos (omega [rad/s], phi normalizada con <phi^2> = 1)."""
    nu, T, ms = pel.nu, pel.T, pel.m_s     # con eta_p != 0 se usa D0 (real): los modos son los de almacenamiento; ver rigidez_flexion
    # Adimensionalización (r^ = r/R) para condicionar bien K y M (pendientes y desplazamientos tienen escalas muy distintas):
    #   flexión+tensión:  omega^2 = D/(m_s R^4) lam^,  K^ = bending + tau |w'|^2,  tau = T R^2/D
    #   membrana (D = 0): omega^2 = T/(m_s R^2) lam^,  K^ = |w'|^2
    if usar_flexion:
        cb, ct, esc = 1.0, T * R**2 / pel.D0, pel.D0 / (ms * R**4)
    else:
        cb, ct, esc = 0.0, 1.0, T / (ms * R**2)
    r_nodos = np.linspace(R_i, R, nel + 1)
    rh = r_nodos / R
    ndof = 2 * (nel + 1)
    xg, wg = np.polynomial.legendre.leggauss(nq)
    xi = 0.5 * (xg + 1); wq = 0.5 * wg
    K = np.zeros((ndof, ndof)); M = np.zeros((ndof, ndof))
    Kb = np.zeros((ndof, ndof))                       # solo la flexión (adimensional, coeficiente 1): para rigidez_flexion
    for e in range(nel):
        ra, rb = rh[e], rh[e + 1]
        h = rb - ra
        r = ra + h * xi
        H, d1, d2 = _hermite(xi, h)
        w = wq * h * r                               # peso con el jacobiano r dr (se omite el factor común 2 pi)
        kinetic = (H * w) @ H.T
        lap = d2 + d1 / r
        Ke = cb * ((1 - nu) * ((d2 * w) @ d2.T + (d1 / r * w) @ (d1 / r).T) + nu * (lap * w) @ lap.T) + ct * (d1 * w) @ d1.T
        dofs = np.arange(2 * e, 2 * e + 4)
        K[np.ix_(dofs, dofs)] += Ke
        if usar_flexion:
            Kb[np.ix_(dofs, dofs)] += (1 - nu) * ((d2 * w) @ d2.T + (d1 / r * w) @ (d1 / r).T) + nu * (lap * w) @ lap.T
        M[np.ix_(dofs, dofs)] += kinetic
    # condiciones esenciales
    fijos = [ndof - 2, ndof - 1]                      # empotrado en r = R: w = 0, w' = 0
    if R_i == 0.0:
        fijos.append(1)                               # regularidad: w'(0) = 0
    elif borde_interior == 'empotrado':
        fijos += [0, 1]
    elif borde_interior == 'apoyado':
        fijos += [0]
    elif borde_interior != 'libre':
        raise ValueError("borde_interior: libre | empotrado | apoyado")
    libres = np.setdiff1d(np.arange(ndof), fijos)
    lam, V = eigh(K[np.ix_(libres, libres)], M[np.ix_(libres, libres)])
    lam = np.maximum(lam, 0)
    omega = np.sqrt(esc * lam[:N])
    coef = np.zeros((ndof, N))
    Gamma = np.pi * (R**2 - R_i**2)
    Kl, Ml = K[np.ix_(libres, libres)], M[np.ix_(libres, libres)]
    vs = []
    for n in range(N):
        # refinamiento por iteración inversa con desplazamiento: el eigh denso pierde ~cond(K) digitos en el vector (error 1e-5 con 400 elementos)
        v = V[:, n]
        sig = lam[n] * (1 + 1e-10) + 1e-14
        for _ in range(3):
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')          # matriz casi singular a propósito (desplazamiento ~ autovalor)
                v = solve(Kl - sig * Ml, Ml @ v, assume_a='sym')
            v = v / np.sqrt(v @ Ml @ v)
        for _ in range(2):                              # M-ortogonalización contra los modos previos (distintos: lícito) por Gram-Schmidt doble
            for m in range(n):
                v = v - (vs[m] @ Ml @ v) * vs[m]
        v = v / np.sqrt(v @ Ml @ v)
        vs.append(v)
        lam[n] = (v @ Kl @ v) / (v @ Ml @ v)           # cociente de Rayleigh del vector refinado
        omega[n] = np.sqrt(esc * lam[n])
        x = np.zeros(ndof); x[libres] = v
        x = x * np.sqrt(Gamma / (2 * np.pi * R**2 * (x @ M @ x)))   # int phi^2 2 pi r dr = Gamma  (M^ está en r^ -> factor R^2)
        # los grados de pendiente están en unidades de w por r^: se pasan a [1] por m dividiendo por R
        x[1::2] = x[1::2] / R
        coef[:, n] = x
    # rigidez modal física: 2 pi [D N + T |grad|^2] integrado = m_s omega^2 Gamma (se recalcula con K^ y la escala)
    resid = max(np.linalg.norm(Kl @ vs[n] - lam[n] * (Ml @ vs[n])) / np.linalg.norm(lam[n] * (Ml @ vs[n])) for n in range(N))
    rig = np.array([2 * np.pi * R**2 * (esc * ms) * ((coef[:, n] * np.where(np.arange(ndof) % 2 == 1, R, 1.0)) @ K @ (coef[:, n] * np.where(np.arange(ndof) % 2 == 1, R, 1.0))) for n in range(N)])
    # rigidez de flexión modal S_mn = 2 pi R^2 (D0/R^4) x~_m Kb^ x~_n (misma escala que rig; x~ con las pendientes de nuevo en r^)
    Xt = coef * np.where(np.arange(ndof) % 2 == 1, R, 1.0)[:, None]
    Sb = (2 * np.pi * R**2 * pel.D0 / R**4) * (Xt.T @ Kb @ Xt) if usar_flexion else np.zeros((N, N))
    return ModosNumericos(omega=omega, r_nodos=r_nodos, coef=coef, Gamma_p=Gamma, rigidez_modal=rig, residuo=resid, rigidez_flexion=Sb)


# ------------------------------------------------------------------ utilidades de ortonormalidad
def matriz_ortonormalidad(phi, N, R, R_i=0.0, nquad=400):
    """G_nm = (1/Gamma_p) int phi_n phi_m 2 pi r dr con Gauss-Legendre. Debe ser la identidad. phi(n, r)."""
    xg, wg = np.polynomial.legendre.leggauss(nquad)
    r = R_i + 0.5 * (R - R_i) * (xg + 1); w = 0.5 * (R - R_i) * wg
    Gam = np.pi * (R**2 - R_i**2)
    P = np.array([phi(n, r) for n in range(N)])
    return (P * (2 * np.pi * r * w)) @ P.T / Gam


def matriz_ortonormalidad_num(modos: 'ModosNumericos', N, nq=8):
    """Igual que matriz_ortonormalidad pero con Gauss-Legendre POR ELEMENTO (las funciones son cúbicas a trozos: una cuadratura global no es exacta)."""
    xg, wg = np.polynomial.legendre.leggauss(nq)
    rn = modos.r_nodos
    r = np.concatenate([rn[e] + (rn[e + 1] - rn[e]) * 0.5 * (xg + 1) for e in range(len(rn) - 1)])
    w = np.concatenate([(rn[e + 1] - rn[e]) * 0.5 * wg for e in range(len(rn) - 1)])
    P = np.array([modos.phi(n, r) for n in range(N)])
    return (P * (2 * np.pi * r * w)) @ P.T / modos.Gamma_p


# ------------------------------------------------------------------ prueba / puerta A
def _fila(nombre, valor, ref, tol, ok, etiqueta):
    print(f"| {nombre:<46} | {valor:>14} | {ref:>14} | {tol:>10} | {'PASS' if ok else 'FAIL':<4} | {etiqueta:<11} |")


def puerta_A(verbose=True):
    """Puerta A. Devuelve lista de (nombre, valor, referencia, tolerancia, ok, etiqueta)."""
    filas = []
    pei = Pelicula(E=6.9e9, nu=0.36, rho_p=1200.0, t=75e-6)
    R = 17e-3
    om, phi, lam = modos_disco_analitico(pei, R, 12)
    f = om / (2 * np.pi)
    ref_lam = np.array([3.1962, 6.3064, 9.4395, 12.5771])
    filas.append(('lam_1..4 contra tabla', f"{np.max(np.abs(lam[:4] - ref_lam)):.1e}", '<5e-4', '5e-4', np.max(np.abs(lam[:4] - ref_lam)) < 5e-4, '[VERIFICADO]'))
    filas.append(('f1 PEI R=17 mm [Hz]', f"{f[0]:.3f}", '313 (+-0.5)', '0.5 Hz', abs(f[0] - 313.0) < 0.5, '[PAPER]'))
    filas.append(('f1 contra 313.07 [Hz]', f"{f[0]:.3f}", '313.07', '0.1 Hz', abs(f[0] - 313.07) < 0.1, '[VERIFICADO]'))
    G = matriz_ortonormalidad(phi, 12, R)
    e = np.max(np.abs(G - np.eye(12)))
    filas.append(('ortonormalidad analítica (12 modos)', f"{e:.1e}", '0', '1e-10', e < 1e-10, '[VERIFICADO]'))
    # identidad de rigidez: int N(phi,phi) = m_s w^2/D Gamma (T = 0) usando derivadas por diferencias centrales finas -> aquí con el numérico
    num = modos_numericos(pei, R, 8, nel=400)
    fn = num.omega / (2 * np.pi)
    err = np.abs(fn[:5] / f[:5] - 1)
    filas.append(('numérico vs analítico, 5 primeras f (max)', f"{100*err.max():.2e} %", '0', '0.1 %', err.max() < 1e-3, '[VERIFICADO]'))
    Gn = matriz_ortonormalidad_num(num, 8)
    en = np.max(np.abs(Gn - np.eye(8)))
    filas.append(('ortonormalidad numérica (8 modos)', f"{en:.1e}", '0', '1e-10', en < 1e-10, '[VERIFICADO]'))
    # identidad de rigidez modal: rigidez_modal = m_s w^2 Gamma
    rel = np.max(np.abs(num.rigidez_modal[:5] / (pei.m_s * num.omega[:5]**2 * num.Gamma_p) - 1))
    filas.append(('rigidez modal = m_s w_n^2 Gamma_p (numérico)', f"{rel:.1e}", '0', '1e-6 (propia)', rel < 1e-6, '[VERIFICADO]'))
    # membrana: analítico vs numérico (D=0, T>0), modos de J0
    mem = Pelicula(E=2e9, nu=0.36, rho_p=800, t=50e-6, T=1.0)
    om_m, phi_m, mu = modos_membrana_analitico(mem, 20e-3, 5)
    nm = modos_numericos(mem, 20e-3, 5, nel=400, usar_flexion=False)
    em = np.max(np.abs(nm.omega[:5] / om_m - 1)) if np.all(nm.omega[:5] > 0) else np.inf
    filas.append(('membrana tensada: numérico vs J0 (5 modos)', f"{em:.2e}", '0', '0.1 %', em < 1e-3, '[VERIFICADO]'))
    # flexión + tensión: monotonía y límite membrana para T grande
    pelT = Pelicula(E=2e9, nu=0.36, rho_p=800, t=50e-6, T=1.0)
    omT = modos_numericos(pelT, 20e-3, 3, nel=400).omega
    pel0 = Pelicula(E=2e9, nu=0.36, rho_p=800, t=50e-6, T=0.0)
    om0 = modos_numericos(pel0, 20e-3, 3, nel=400).omega
    filas.append(('flexión+tensión: omega(T=1) > omega(T=0)', f"{omT[0]/om0[0]:.3f}", '>1', '', omT[0] > om0[0], '[SUPUESTO]'))
    # anillo: se verifica el límite R_i -> 0 y que 'libre' < 'empotrado'
    an_l = modos_numericos(pei, R, 3, R_i=0.1 * R, borde_interior='libre', nel=400).omega
    an_e = modos_numericos(pei, R, 3, R_i=0.1 * R, borde_interior='empotrado', nel=400).omega
    filas.append(('anillo R_i=0.1R: f1(libre) < f1(empotrado)', f"{an_l[0]/2/np.pi:.1f}<{an_e[0]/2/np.pi:.1f}", 'libre<emp', '', an_l[0] < an_e[0], '[SUPUESTO]'))
    # límite correcto: agujero LIBRE que se cierra -> disco (un empotramiento diminuto fija w=0 casi en el centro y NO converge al disco)
    anillo_lim = modos_numericos(pei, R, 3, R_i=1e-3 * R, borde_interior='libre', nel=800).omega[0] / om[0] - 1
    filas.append(('anillo R_i=1e-3 R libre -> disco', f"{anillo_lim:.2e}", '0', '2 %', abs(anillo_lim) < 0.02, '[VERIFICADO]'))
    if verbose:
        print("| Puerta A (nombre)                               | valor          | referencia     | tolerancia | res  | etiqueta    |")
        for fl in filas:
            _fila(*fl)
    return filas


if __name__ == '__main__':
    if '--test' in sys.argv:
        fl = puerta_A()
        sys.exit(0 if all(x[4] for x in fl) else 1)
    print(__doc__ if __doc__ else "python permeo_modos_pelicula.py --test")
