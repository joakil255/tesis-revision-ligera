"""(b) ¿Cambia el resultado con la misma ensambladura y otro orden de operaciones? (P9/P11)

A 100 Hz y en las frecuencias de mayor |dR| (modelo.FRECUENCIAS), con la forma principal del script como base:
  B1  misma A y b, resolver otra vez (KSP nuevo)                                     -> ¿bit a bit?
  B2  misma A y b, incógnitas reordenadas: P A P^T (P x) = P b, P permutación aleatoria (semilla fija); MUMPS pivota y
      acumula en otro orden. Se deshace la permutación y se mide.
  B3  la misma forma escrita con otro orden de operaciones, constantes compiladas: omega^2/c0^2 en vez de (omega/c0)^2,
      mu*(grad u + grad u^T) en vez de 2 mu sym(grad u), y la masa del sólido como (omega^2 rho_s) u.w
  B4  la forma del script con fem.Constant, fijadas en el orden correcto (mu_c = mu, lm_c = lambda): solo cambia cómo
      FFCx trata las constantes (en tiempo de ejecución en vez de compiladas). ESTA es la hipótesis de P11.
  B5  la forma con fem.Constant tal como la fija barrido_sens (mu_c = lambda, lm_c = mu): el valor que da el script.
Para cada una: p_mic1 relativa, |dR| y |dA| contra la base. Además ||A_B4 - A_ppal||_F / ||A_ppal||_F y lo mismo para B5.
Uso: python e2_orden_operaciones.py <diagnostico|err>
"""
import os
import sys
import time

import numpy as np
import ufl
from dolfinx import fem
from dolfinx.fem import petsc as fem_petsc
from petsc4py import PETSc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo as M  # noqa: E402

var = sys.argv[1]
M.log_cabecera(f'e2_orden_operaciones.py {var}')
t0 = time.time()
ns = M.cargar(var, os.path.join(M.RAIZ, 'regresion', 'trabajo', 'diagnostico_p9', f'e2_{var}'))
print(f'# md5 del script de producción: {ns["_md5_script"]}')
freq, nominal = ns['freq'], ns['nominal']
rng = np.random.default_rng(20261111)

# B3: misma física, otro orden de operaciones (constantes compiladas)
u, p, w, q, dx, dS = ns['u'], ns['p'], ns['w'], ns['q'], ns['dx'], ns['dS']
om, mu_s, lm_s, rho_s, rho0, c0 = ns['omega_c'], ns['mu_s'], ns['lmbda_s'], ns['rho_s'], ns['rho0'], ns['c0']
gu, gw = ufl.grad(u), ufl.grad(w)
sig3 = mu_s * (gu + gu.T) + lm_s * ufl.div(u) * ufl.Identity(3)
F3 = ((ufl.inner(sig3, ufl.sym(gw)) - (om**2 * rho_s) * ufl.inner(u, w)) * dx(ns['SOLID'])
      + (ufl.inner(ufl.grad(p), ufl.grad(q)) - om**2 / c0**2 * ufl.inner(p, q)) * dx(ns['AIR'])
      + ufl.inner(p('+') * ns['n_s'], w('+')) * dS
      - om**2 * rho0 * ufl.inner(ufl.dot(u('+'), ns['n_a']), q('+')) * dS)
a3 = fem.form(F3)
A3 = fem_petsc.create_matrix(a3)


def norma_dif(A, B):
    D = A.copy()
    D.axpy(-1.0, B, structure=PETSc.Mat.Structure.DIFFERENT_NONZERO_PATTERN)
    v = D.norm(PETSc.NormType.FROBENIUS) / A.norm(PETSc.NormType.FROBENIUS)
    D.destroy()
    return v


def linea(nombre, o, base, extra=''):
    dp, dR, dA = M.dif(o, base)
    print(f'  {nombre:4s} p_mic1 rel = {dp:.2e} | |dR| = {dR:.2e} | |dA| = {dA:.2e} | residuo = {o.get("residuo", float("nan")):.1e}{extra}')


for i in M.FRECUENCIAS[var]:
    f = freq[i]
    print(f'\nf = {f:.2f} Hz')
    base = M.resolver_en(ns, 'principal', f)
    print(f'  base p_mic1 = {base["p1"]:.10e}, |R| = {abs(base["R"]):.10f}, A = {base["A_abs"]:.6e}, residuo = {base["residuo"]:.1e}')
    # B1
    x, _ = M.resolver_sistema(ns, base['_A'], base['_b'])
    p1, p2 = M.sondas(ns, x)
    o = {'p1': p1, **M.R_A(ns, p1, p2, f), 'residuo': M.residuo(base['_A'], x, base['_b'])}
    linea('B1', o, base, '  (bit a bit: %s)' % (p1 == base['p1']))
    x.destroy()
    # B2
    n = base['_A'].getSize()[0]
    perm = rng.permutation(n).astype(PETSc.IntType)
    isp = PETSc.IS().createGeneral(perm)
    Ap = base['_A'].permute(isp, isp)            # Ap[i, j] = A[perm[i], perm[j]]
    bp = base['_b'].duplicate(); bp.setArray(base['_b'].getArray()[perm])
    xp, _ = M.resolver_sistema(ns, Ap, bp)
    x = base['_b'].duplicate(); xa = np.empty(n, dtype=complex); xa[perm] = xp.getArray(); x.setArray(xa)
    p1, p2 = M.sondas(ns, x)
    o = {'p1': p1, **M.R_A(ns, p1, p2, f), 'residuo': M.residuo(base['_A'], x, base['_b'])}
    linea('B2', o, base)
    for v in (x, xp, bp, Ap):
        v.destroy()
    # B3
    o = M.resolver_en(ns, (a3, ns['L_form'], A3), f)
    linea('B3', o, base, f'  ||A3 - A||/||A|| = {norma_dif(base["_A"], A3):.1e}')
    # B4 y B5
    for nombre, orden in (('B4', False), ('B5', True)):
        M.fijar_constantes(ns, nominal, como_el_script=orden)
        o = M.resolver_en(ns, 'sens', f)
        linea(nombre, o, base, f'  ||A_sens - A||/||A|| = {norma_dif(base["_A"], ns["A_sens"]):.1e}')
print(f'\n# tiempo total {time.time() - t0:.0f} s')
