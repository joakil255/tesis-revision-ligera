# Tabla 3.4 de DERIVACION.md: cuánto cambia la R analítica de la losa (d = 0.05 m) si se intercambian lambda y mu.
# Solo numpy, sin FEM. Uso: $PYTHON_FX regresion/validacion_elastica/discriminacion_analitica.py
import numpy as np
rho0, c0, d, L2 = 1.204, 340.0, 0.05, 0.05
f = np.linspace(100, 1000, 100); w = 2*np.pi*f; k0 = w/c0; Z0 = rho0*c0
mats = {'EPDM': (5e6, .45, 860, .12), 'silicona': (2e6, .48, 1150, .08), 'corcho': (2e7, .10, 200, .10)}
def Zlosa(M, rs, Zb):
    ks = w*np.sqrt(rs/M); Zs = np.sqrt(rs*M); c, s = np.cos(ks*d), np.sin(ks*d)
    if Zb is None: return -1j*Zs*c/s
    return (Zb*c + 1j*Zs*s)/(c + 1j*Zb*s/Zs)
for cav in (None, 'cav'):
    Zb = None if cav is None else -1j*Z0/np.tan(k0*L2)
    for n, (E, nu, rs, eta) in mats.items():
        Ec = E*(1+1j*eta); lam = Ec*nu/((1+nu)*(1-2*nu)); mu = Ec/(2*(1+nu))
        R = [(Z-Z0)/(Z+Z0) for Z in (Zlosa(lam+2*mu, rs, Zb), Zlosa(mu+2*lam, rs, Zb))]
        A = [1-abs(r)**2 for r in R]
        fr = np.sqrt(((lam+2*mu)/rs).real)/(4*d)
        print(f"{'cavidad' if cav else 'pared  '} {n:9s} f_lambda/4={fr:6.0f} Hz  A_max={A[0].max():.3f}  max|dR|swap={abs(R[0]-R[1]).max():.3f}  max|dA|swap={abs(A[0]-A[1]).max():.3f}")
