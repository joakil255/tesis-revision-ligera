"""Carga el modelo FSI de tarea_3/tarea3_diagnostico.py o tarea_3/tarea3_err.py SIN modificar ni copiar su código (P9/P11).

Lee el archivo de producción y ejecuta, tal cual, dos segmentos de su texto en un espacio de nombres propio:
  1. desde el principio hasta  print("Iniciando barrido ...")  (geometría, malla gmsh, espacios, condiciones de Dirichlet,
     formas a_form / L_form con constantes compiladas, matriz A, sondas de micrófono);
  2. la sección "CÁLCULO DE ERRORES" hasta  "# --- (B)"  (incertidumbres, lame, calc_R, idx y, con CALCULAR_ERRORES = True,
     las formas con fem.Constant a_sens / L_sens, la matriz A_sens y barrido_sens).
No se ejecuta el barrido principal de 100 frecuencias ni el post-proceso, ni se escribe nada en tarea_3/: la malla .msh se escribe
en la carpeta de trabajo (cwd), que fija `cargar`.

Además define `resolver`, una copia del cuerpo del bucle principal (ensamblado + KSP preonly/LU/MUMPS + sondas) que acepta otras
formas, otra matriz y opciones de MUMPS. Con las opciones por defecto reproduce el CSV de referencia: la base que imprime e2
(p_mic1 a 100 Hz = 8.1713649925e-08-3.6762141153e-03j) es la fila 0 de resultados_tarea3.csv, y e4 lo compara a 100 Hz.
"""
import hashlib
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = {'diagnostico': os.path.join(RAIZ, 'tarea_3', 'tarea3_diagnostico.py'),
           'err': os.path.join(RAIZ, 'tarea_3', 'tarea3_err.py')}
REFS = {'diagnostico': os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3', 'tarea3_diagnostico'),
        'err': os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3', 'tarea3_err')}
MARCA_FIN_1 = 'print("Iniciando barrido'
MARCA_INI_2 = '# ===================== CÁLCULO DE ERRORES'
MARCA_FIN_2 = '# --- (B)'


def segmentos(fuente, barrido_principal=False):
    i1 = fuente.index(MARCA_FIN_1)
    i2, i3 = fuente.index(MARCA_INI_2), fuente.index(MARCA_FIN_2)
    assert i1 < i2 < i3
    return (fuente[:i2] if barrido_principal else fuente[:i1]), fuente[i2:i3]


def cargar(variante, trabajo, barrido_principal=False):
    """Ejecuta los segmentos del script `variante` ('diagnostico' o 'err') con cwd = `trabajo`. Devuelve el espacio de nombres.

    Con barrido_principal=True el segmento 1 llega hasta "CÁLCULO DE ERRORES": incluye el barrido principal de 100 frecuencias
    (y su A.destroy()), es decir, el mismo estado con que el script de producción entra a la sección de sensibilidad.
    """
    ruta = SCRIPTS[variante]
    with open(ruta, encoding='utf-8') as fh:
        fuente = fh.read()
    s1, s2 = segmentos(fuente, barrido_principal)
    os.makedirs(trabajo, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(trabajo)
    try:
        ns = {'__name__': f'p9_{variante}', '__file__': ruta}
        exec(compile(s1, ruta, 'exec'), ns)
        if not barrido_principal:
            ns['p_mic1'], ns['p_mic2'] = [], []  # el segmento 2 hace np.asarray(p_mic1); el barrido principal no se corrió
        exec(compile(s2, ruta, 'exec'), ns)
    finally:
        os.chdir(cwd)
    ns['_md5_script'] = hashlib.md5(fuente.encode('utf-8')).hexdigest()
    return ns


def opciones_mumps(opts):
    """Fija opciones globales de PETSc (p. ej. {'mat_mumps_icntl_7': 5}); devuelve las anteriores para restaurarlas."""
    from petsc4py import PETSc
    o = PETSc.Options()
    previas = {k: (o.getString(k) if o.hasName(k) else None) for k in opts}
    for k, v in opts.items():
        o[k] = v
    return previas


def restaurar(previas):
    from petsc4py import PETSc
    o = PETSc.Options()
    for k, v in previas.items():
        if v is None:
            o.delValue(k)
        else:
            o[k] = v


def ensamblar(ns, a, L, A, f):
    """Ensambla A y b exactamente como el bucle principal del script (omega_c compartida)."""
    from petsc4py import PETSc
    import numpy as np
    fem_petsc, bcs = ns['fem_petsc'], ns['bcs']
    ns['omega_c'].value = PETSc.ScalarType(2 * np.pi * f)
    A.zeroEntries()
    fem_petsc.assemble_matrix(A, a, bcs=bcs)
    A.assemble()
    b = fem_petsc.assemble_vector(L)
    fem_petsc.apply_lifting(b, [a], bcs=[bcs])
    b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
    fem_petsc.set_bc(b, bcs)
    return b


def resolver_sistema(ns, A, b, opts=None, rinfog=False):
    """KSP preonly + LU + MUMPS como en el script, con opciones extra. Devuelve (x, info) con x un Vec nuevo."""
    from petsc4py import PETSc
    previas = opciones_mumps(opts or {})
    try:
        ksp = PETSc.KSP().create(ns['domain'].comm)
        ksp.setOperators(A)
        ksp.setType(PETSc.KSP.Type.PREONLY)
        ksp.getPC().setType(PETSc.PC.Type.LU)
        ksp.getPC().setFactorSolverType("mumps")
        x = b.duplicate()
        ksp.solve(b, x)
        info = {}
        F = ksp.getPC().getFactorMatrix()
        info['infog7'] = F.getMumpsInfog(7)            # ordenamiento usado de verdad
        info['icntl14'] = F.getMumpsIcntl(14)
        for k in (opts or {}):                         # valor efectivo de cada opción pedida (comprueba que MUMPS la leyó)
            n = int(k.rsplit('_', 1)[1])
            info[k] = F.getMumpsCntl(n) if '_cntl_' in k else F.getMumpsIcntl(n)
        if rinfog:
            # RINFOG(4..11): ||A||_inf, ||x||_inf, residuo escalado, omega1, omega2, cota del error hacia adelante, cond1, cond2
            for k, n in ((4, 'normA_inf'), (5, 'normx_inf'), (6, 'res_escalado'), (7, 'omega1'), (8, 'omega2'),
                         (9, 'cota_error_adelante'), (10, 'cond1'), (11, 'cond2')):
                info[n] = F.getMumpsRinfog(k)
            info['infog1'] = F.getMumpsInfog(1)
        ksp.destroy()
    finally:
        restaurar(previas)
    return x, info


def sondas(ns, x):
    """p en los dos micrófonos a partir de un vector solución (igual que el script: wh.sub(1).collapse() + probe)."""
    from dolfinx import fem
    wh = fem.Function(ns['W'])
    x.copy(wh.x.petsc_vec)
    wh.x.scatter_forward()
    ph = wh.sub(1).collapse()
    return ns['probe'](ph, ns['pt_mic1'])[0], ns['probe'](ph, ns['pt_mic2'])[0]


def residuo(A, x, b):
    r = b.duplicate()
    A.mult(x, r)
    r.axpy(-1.0, b)
    v = r.norm() / b.norm()
    r.destroy()
    return v


def leer_referencia(variante):
    import pandas as pd
    return pd.read_csv(os.path.join(REFS[variante], 'resultados_tarea3.csv'))


def log_cabecera(titulo):
    import dolfinx
    import numpy as np
    from petsc4py import PETSc
    print(f'# {titulo}')
    print(f'# python {sys.version.split()[0]}, dolfinx {dolfinx.__version__}, petsc {".".join(map(str, PETSc.Sys.getVersion()))}, '
          f'ScalarType {np.dtype(PETSc.ScalarType)}, prefijo {sys.prefix}')
    print(f'# OMP_NUM_THREADS={os.environ.get("OMP_NUM_THREADS", "<sin definir>")}')


# ---------------------------------------------------------------- utilidades de los experimentos e1–e4
def fijar_constantes(ns, val, como_el_script=True):
    """Fija las fem.Constant de a_sens / L_sens con los parámetros `val`.

    como_el_script=True  : igual que barrido_sens del script:  mu_, lm_ = lame(...)  (lame devuelve (lambda, mu): quedan intercambiados)
    como_el_script=False : mu_c = mu, lm_c = lambda (el orden que usa el barrido principal con constantes compiladas)
    """
    lam, mu = ns['lame'](val['E_s'], val['nu_s'], val['eta_s'])
    if como_el_script:
        ns['mu_c'].value, ns['lm_c'].value = lam, mu
    else:
        ns['mu_c'].value, ns['lm_c'].value = mu, lam
    ns['rs_c'].value = val['rho_s']; ns['r0_c'].value = val['rho0']; ns['c0_c'].value = val['c0']


def forma_principal_intercambiada(ns):
    """a_form del script con las constantes compiladas de Lamé intercambiadas (mu_s <-> lmbda_s); resto idéntico."""
    import ufl
    from dolfinx import fem
    eps, u, w, dx = ns['epsilon'], ns['u'], ns['w'], ns['dx']
    sig = 2.0 * ns['lmbda_s'] * eps(u) + ns['mu_s'] * ufl.tr(eps(u)) * ufl.Identity(3)
    F_s = (ufl.inner(sig, eps(w)) - ns['omega_c']**2 * ns['rho_s'] * ufl.inner(u, w)) * dx(ns['SOLID'])
    return fem.form(F_s + ns['F_air'] + ns['F_cpl'])


def resolver_en(ns, forma, f, opts=None, rinfog=False, A=None):
    """Ensambla `forma` ('principal', 'sens' o (a, L, A)) a la frecuencia f y resuelve. Devuelve dict con p1, p2, R, A, residuo."""
    import numpy as np
    if forma == 'principal':
        a, L, A_ = ns['a_form'], ns['L_form'], ns['A']
    elif forma == 'sens':
        a, L, A_ = ns['a_sens'], ns['L_sens'], ns['A_sens']
    else:
        a, L, A_ = forma
    A_ = A or A_
    b = ensamblar(ns, a, L, A_, f)
    x, info = resolver_sistema(ns, A_, b, opts, rinfog)
    out = dict(info)
    out['residuo'] = residuo(A_, x, b)
    out['p1'], out['p2'] = sondas(ns, x)
    out.update(R_A(ns, out['p1'], out['p2'], f))
    out['_x'], out['_b'], out['_A'] = x, b, A_
    return out


def R_A(ns, p1, p2, f):
    import numpy as np
    R = ns['calc_R'](np.array([p1]), np.array([p2]), np.array([f]))[0]
    return {'R': R, 'A_abs': 1 - abs(R)**2}


def dif(o, ref):
    """Diferencias de una solución `o` respecto de `ref`: p_mic1 relativa, |dR| y |dA|."""
    return (abs(o['p1'] - ref['p1']) / abs(ref['p1']), abs(o['R'] - ref['R']), abs(o['A_abs'] - ref['A_abs']))


FRECUENCIAS = {   # 100 Hz (la verificación del script) y las 3 de mayor |dR| en la referencia (columna dif_linea_base_sens_vs_principal_R)
    'diagnostico': [0, 88, 84, 99],   # 100, 900, 863.6, 1000 Hz
    'err': [0, 99, 96, 88],           # 100, 1000, 972.7, 900 Hz
}
