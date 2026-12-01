"""Soluciones de referencia de la validación elástica (DERIVACION.md). Solo numpy; no importa nada de tarea_3 ni de tarea_4.

Convención e^{+jwt}. Todas las fórmulas están escritas aquí, a mano, a partir de la elasticidad isótropa y de la
derivación; NO se reutiliza lame() ni ninguna otra función de los scripts que se validan.

- lame_ref(E, nu, eta)                     -> (lambda, mu) complejos, E(1 + j eta)            (DERIVACION.md, sec. 5)
- E_nu_desde_lame(lam, mu)                 -> (E, nu) desde lambda y mu (fórmulas inversas)    (sec. 5)
- impedancia_losa(f, M, rho_s, d)          -> Z = -j sqrt(rho_s M) cot(k_s d)                   (sec. 3.2, ec. 2)
- reflexion_desde_Z(Z, rho0, c0)           -> R = (Z - Z0)/(Z + Z0)                              (sec. 1.1, ec. 1)
- R_losa(f, E, nu, rho_s, eta, d, ...)     -> R de la losa; intercambiar=True usa M' = mu + 2 lambda (control negativo)
- presiones_microfonos(f, R, ...)          -> (p1, p2) de la onda plana p = P [e^{-jk(x-xf)} + R e^{+jk(x-xf)}]  (sec. 1.1)
- potencia_disipada_ref(w, E, nu, eta, I_dev, I_vol) -> (w/2)[2 Im(mu) I_dev + Im(lambda) I_vol]  (sec. 4.2, B2)
"""
import numpy as np

# Constantes de tarea_3/tarea3_rapido.py (copiadas a mano; DERIVACION.md sec. 1)
RHO0 = 1.204        # kg/m^3
C0 = 340.0          # m/s
X1 = 0.15           # m, distancia del micrófono 1 a la cara frontal (dist_mic1)
SEP = 5.24e-2       # m, separación entre micrófonos (sep_mic)
D_LOSA = 0.05       # m, espesor de la losa (decisión 0.3)

# Materiales elásticos de tarea_3/tarea3_materiales.py (l. 95-98), copiados a mano
MATERIALES = {
    'EPDM':     dict(E_s=5.0e6, nu_s=0.45, rho_s=860.0,  eta_s=0.12),
    'silicona': dict(E_s=2.0e6, nu_s=0.48, rho_s=1150.0, eta_s=0.08),
    'corcho':   dict(E_s=2.0e7, nu_s=0.10, rho_s=200.0,  eta_s=0.10),
}


def lame_ref(E, nu, eta):
    """Constantes de Lamé complejas (lambda, mu) de un sólido isótropo con módulo complejo E(1 + j eta)."""
    Ec = E * (1 + 1j * eta)
    lam = Ec * nu / ((1 + nu) * (1 - 2 * nu))
    mu = Ec / (2 * (1 + nu))
    return lam, mu


def E_nu_desde_lame(lam, mu):
    """Fórmulas inversas: E = mu (3 lambda + 2 mu)/(lambda + mu), nu = lambda / (2 (lambda + mu))."""
    return mu * (3 * lam + 2 * mu) / (lam + mu), lam / (2 * (lam + mu))


def impedancia_losa(f, M, rho_s, d):
    """Impedancia de superficie p/v (v hacia el material) de una capa elástica 1D de módulo de onda longitudinal M
    (complejo), densidad rho_s y espesor d, sobre pared rígida: Z = -j sqrt(rho_s M) cot(k_s d)."""
    w = 2 * np.pi * np.asarray(f, dtype=float)
    ks = w * np.sqrt(rho_s / M)
    Zs = np.sqrt(rho_s * M)
    return -1j * Zs * np.cos(ks * d) / np.sin(ks * d)


def reflexion_desde_Z(Z, rho0=RHO0, c0=C0):
    """Coeficiente de reflexión en el plano de la cara frontal: R = (Z - rho0 c0)/(Z + rho0 c0)."""
    Z0 = rho0 * c0
    return (Z - Z0) / (Z + Z0)


def R_losa(f, E_s, nu_s, rho_s, eta_s, d=D_LOSA, rho0=RHO0, c0=C0, intercambiar=False):
    """R de la losa con deslizamiento lateral y pared rígida. intercambiar=True: lambda y mu intercambiados
    (M' = mu + 2 lambda), el efecto del error de lame() (control negativo)."""
    lam, mu = lame_ref(E_s, nu_s, eta_s)
    M = (mu + 2 * lam) if intercambiar else (lam + 2 * mu)
    return reflexion_desde_Z(impedancia_losa(f, M, rho_s, d), rho0, c0)


def presiones_microfonos(f, R, c0=C0, x1=X1, sep=SEP, P=1.0):
    """Presiones en los dos micrófonos (x_f - x1 y x_f - x1 + sep) de la onda plana P [e^{-jk(x-xf)} + R e^{+jk(x-xf)}]."""
    k = 2 * np.pi * np.asarray(f, dtype=float) / c0
    def p(xi):   # xi = x - x_f (negativo en el aire)
        return P * (np.exp(-1j * k * xi) + R * np.exp(1j * k * xi))
    return p(-x1), p(-x1 + sep)


def potencia_disipada_ref(w, E, nu, eta, I_dev, I_vol):
    """Potencia media disipada (w/2) Im ∫ sigma:conj(eps) con lambda y mu de lame_ref (B2):
    I_dev = ∫ eps:conj(eps) dx, I_vol = ∫ |tr eps|^2 dx (reales, de los campos FEM)."""
    lam, mu = lame_ref(E, nu, eta)
    return 0.5 * w * (2 * mu.imag * I_dev + lam.imag * I_vol)
