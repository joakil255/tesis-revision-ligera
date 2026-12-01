"""Pruebas propias del módulo de referencia (DERIVACION.md, sec. 3.3). Sin FEM; solo numpy (y comun/tubo.py para la 5).

Uso: $PYTHON_FX regresion/validacion_elastica/prueba_referencia_losa.py     (código de salida 0 = todas pasan)
Cada prueba imprime su número, el valor medido y la tolerancia. Las tolerancias son de redondeo en doble precisión
(operaciones de orden 1 con ~10-100 operaciones: 1e-12) salvo en la 3, que mide un ORDEN de convergencia.
"""
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.dirname(os.path.dirname(AQUI)))   # raíz del repo: comun/
import referencia_losa as ref
from comun import tubo

f = np.linspace(100, 1000, 100)
fallos = []

def informar(nombre, valor, tol, ok):
    print(f"{'PASA ' if ok else 'FALLA'} {nombre}: {valor:.3e} (tolerancia {tol:.0e})")
    if not ok: fallos.append(nombre)

# 1. Sin pérdidas (eta = 0): |R| = 1 en toda la banda, para los tres materiales
for n, m in ref.MATERIALES.items():
    R = ref.R_losa(f, m['E_s'], m['nu_s'], m['rho_s'], 0.0)
    e = np.max(np.abs(np.abs(R) - 1)); informar(f"1 sin pérdidas |R|=1 ({n})", e, 1e-12, e < 1e-12)

# 2. Cuarto de onda sin pérdidas: k_s d = pi/2 -> Z = 0 -> R = -1
m = ref.MATERIALES['EPDM']; lam, mu = ref.lame_ref(m['E_s'], m['nu_s'], 0.0); M = (lam + 2 * mu).real
f_q = np.sqrt(M / m['rho_s']) / (4 * ref.D_LOSA)
R = ref.reflexion_desde_Z(ref.impedancia_losa(f_q, M, m['rho_s'], ref.D_LOSA))
e = abs(R + 1); informar(f"2 cuarto de onda R=-1 (f={f_q:.1f} Hz)", e, 1e-12, e < 1e-12)

# 3. Capa delgada: Z ≈ -j M/(w d) + j w rho_s d/3; el error relativo debe bajar como (k_s d)^2 (cot x = 1/x - x/3 - x^3/45 ...)
lam, mu = ref.lame_ref(m['E_s'], m['nu_s'], m['eta_s']); M = lam + 2 * mu
w = 2 * np.pi * 300.0; ks = w * np.sqrt(m['rho_s'] / M)
ds = np.array([1e-2, 5e-3, 2.5e-3]) / abs(ks)     # k_s d = 0.01, 0.005, 0.0025
err = []
for d in ds:
    Z = ref.impedancia_losa(300.0, M, m['rho_s'], d)
    Zap = -1j * M / (w * d) + 1j * w * m['rho_s'] * d / 3
    err.append(abs(Z - Zap) / abs(Z))
orden = np.log(err[0] / err[1]) / np.log(2), np.log(err[1] / err[2]) / np.log(2)
# el primer término despreciado es x^3/45 frente a 1/x: error relativo ~ x^4/45 -> orden 4 (más de lo pedido, (k_s d)^2)
ok = all(abs(o - 4) < 0.1 for o in orden)
informar(f"3 capa delgada: orden observado {orden[0]:.2f}, {orden[1]:.2f} (esperado 4: error ~ (k_s d)^4/45)", max(abs(o - 4) for o in orden), 0.1, ok)

# 4. Signo de la disipación: con eta > 0, A > 0 en toda la banda (e^{+jwt})
for n, m in ref.MATERIALES.items():
    A = 1 - np.abs(ref.R_losa(f, m['E_s'], m['nu_s'], m['rho_s'], m['eta_s']))**2
    informar(f"4 A>0 con eta>0 ({n}): A mínimo", A.min(), 0, A.min() > 0)

# 5. La R analítica pasa intacta por el procesamiento de micrófonos del código (tubo.reflexion, ISO 10534-2)
for n, m in ref.MATERIALES.items():
    R = ref.R_losa(f, m['E_s'], m['nu_s'], m['rho_s'], m['eta_s'])
    p1, p2 = ref.presiones_microfonos(f, R)
    _, R_mic = tubo.reflexion(p1, p2, f, ref.C0, ref.SEP, ref.X1)
    e = np.max(np.abs(R_mic - R)); informar(f"5 tubo.reflexion devuelve R ({n})", e, 1e-12, e < 1e-12)

# 6. Las fórmulas inversas recuperan E(1 + j eta) y nu desde lame_ref (y Im lambda, Im mu > 0 con eta > 0)
peor = 0.0
for E in (2e6, 5e6, 3e9):
    for nu in (0.10, 0.25, 0.45, 0.48):
        for eta in (0.0, 0.12):
            lam, mu = ref.lame_ref(E, nu, eta); E2, nu2 = ref.E_nu_desde_lame(lam, mu)
            peor = max(peor, abs(E2 / (E * (1 + 1j * eta)) - 1), abs(nu2 - nu) / nu)
            if eta > 0 and not (lam.imag > 0 and mu.imag > 0): fallos.append(f"6 signo Im (E={E}, nu={nu})")
informar("6 recuperar E y nu (error relativo máximo)", peor, 1e-14, peor < 1e-14)

print('RESULTADO:', 'TODAS PASAN' if not fallos else f'{len(fallos)} FALLAN: {fallos}')
sys.exit(1 if fallos else 0)
