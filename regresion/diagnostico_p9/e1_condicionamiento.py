"""(a) Condicionamiento y residuo del sistema FSI en las frecuencias de mayor |dR| (P9/P11).

Para la forma principal (constantes compiladas) y la forma con fem.Constant fijada como lo hace barrido_sens del script, en
100 Hz y las 3 frecuencias de mayor |dR| de la referencia (modelo.FRECUENCIAS):
  - residuo relativo ||A x - b|| / ||b||;
  - análisis de error de MUMPS (ICNTL(11) = 1): ||A||_inf, ||x||_inf, residuo escalado, errores hacia atrás omega1 y omega2,
    número de condición cond1, cond2 y cota del error hacia adelante  (omega1 cond1 + omega2 cond2);
  - perturbación empírica: cada entrada de A multiplicada por (1 + eps r), r complejo aleatorio con |Re|, |Im| <= 1 (semilla
    fija), eps = 1e-14 y 1e-10; se mide cuánto cambian p_mic1, R y A. Si el sistema amplificara el redondeo hasta producir
    |dR| ~ 1e-2, eps = 1e-14 ya daría cambios grandes.
Uso: python e1_condicionamiento.py <diagnostico|err>
"""
import os
import sys
import time

import numpy as np
from petsc4py import PETSc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo as M  # noqa: E402

var = sys.argv[1]
M.log_cabecera(f'e1_condicionamiento.py {var}')
t0 = time.time()
ns = M.cargar(var, os.path.join(M.RAIZ, 'regresion', 'trabajo', 'diagnostico_p9', f'e1_{var}'))
print(f'# md5 del script de producción: {ns["_md5_script"]}')
freq = ns['freq']
M.fijar_constantes(ns, ns['nominal'], como_el_script=True)   # la forma con fem.Constant tal como la ensambla barrido_sens
rng = np.random.default_rng(20261111)


def perturbada(A, eps):
    ai, aj, av = A.getValuesCSR()
    r = rng.uniform(-1, 1, av.size) + 1j * rng.uniform(-1, 1, av.size)
    B = PETSc.Mat().createAIJ(size=A.getSize(), csr=(ai, aj, av * (1 + eps * r)), comm=A.comm)
    B.assemble()
    return B


def mostrar(nombre, o):
    print(f'  {nombre:10s} residuo = {o["residuo"]:.2e} | MUMPS: omega1 = {o["omega1"]:.2e}, omega2 = {o["omega2"]:.2e}, '
          f'cond1 = {o["cond1"]:.2e}, cond2 = {o["cond2"]:.2e}, cota error adelante = {o["cota_error_adelante"]:.2e}, '
          f'||A||inf = {o["normA_inf"]:.2e}, ||x||inf = {o["normx_inf"]:.2e} (INFOG(1) = {o["infog1"]})')


for i in M.FRECUENCIAS[var]:
    f = freq[i]
    print(f'\nf = {f:.2f} Hz')
    for forma in ('principal', 'sens'):
        o = M.resolver_en(ns, forma, f, opts={'mat_mumps_icntl_11': 1}, rinfog=True)
        mostrar(forma, o)
        base = M.resolver_en(ns, forma, f)          # sin ICNTL(11): la solución del script
        d_icntl11 = M.dif(o, base)
        for eps in (1e-14, 1e-10):
            B = perturbada(base['_A'], eps)
            x, _ = M.resolver_sistema(ns, B, base['_b'])
            p1, p2 = M.sondas(ns, x)
            op = {'p1': p1, **M.R_A(ns, p1, p2, f)}
            dp, dR, dA = M.dif(op, base)
            print(f'  {forma:10s} A(1 + {eps:.0e} r): p_mic1 rel = {dp:.2e}, |dR| = {dR:.2e}, |dA| = {dA:.2e}  '
                  f'(amplificación |dp|/eps = {dp / eps:.1e})')
            B.destroy(); x.destroy()
        print(f'  {forma:10s} (con ICNTL(11)=1 vs sin: p_mic1 rel = {d_icntl11[0]:.2e})')
        for oo in (o, base):
            oo['_x'].destroy(); oo['_b'].destroy()
print(f'\n# tiempo total {time.time() - t0:.0f} s')
