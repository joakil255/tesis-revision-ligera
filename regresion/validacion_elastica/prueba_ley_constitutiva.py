"""Candidata C (DERIVACION.md, sec. 5): ley constitutiva elástica y su conexión con la forma variacional, sin FEM.

Lee el código fuente de los scripts (no los ejecuta: importarlos correría el barrido), localiza con `ast` cada sitio donde
se arman lambda y mu y cada definición de sigma, ejecuta SOLO esos fragmentos con objetos de reemplazo y compara con las
fórmulas de referencia_lame (referencia_losa.lame_ref, escrita aparte). Tipos de sitio:
  lame      Lame = namedtuple(...) + def lame(...): recupera E(1 + j eta) y nu; Im lambda > 0 e Im mu > 0 con eta > 0.
  conexion  X = lame(...) seguido de 'a, b = X.lmbda, X.mu' y de 'mu_c.value = ...; lm_c.value = ...' (o 'a, b = lame(...)'):
            cada nombre que empieza por 'mu' debe valer mu y cada uno que empieza por 'lm' debe valer lambda; mu_c.value = mu,
            lm_c.value = lambda. AQUÍ estuvo el error de 2026-11 (mu_, lm_ = lame(...)).
  explicita E_c = ... seguido de lmbda_s = ..., mu_s = ... (fórmula escrita en línea, sin lame()).
  sigma     def sigma*(u_): con un corte puro debe dar 2 mu eps; con una dilatación pura, (2 mu + 3 lambda) eps.
El número de sitios por script está fijado en ESPERADOS: si un cambio en un script hace que la prueba deje de ver un sitio,
falla en lugar de pasar sin probarlo.
Control negativo: la misma prueba sobre el fuente de tarea3_rapido.py con (a) la línea del error histórico y (b) sigma
con mu y lambda intercambiados; las dos DEBEN fallar.

Uso: $PYTHON_FX regresion/validacion_elastica/prueba_ley_constitutiva.py     (código de salida 0 = pasa y el control falla)
Tolerancia: 1e-14 relativo (las mismas fórmulas en doble precisión difieren en unos pocos ulp; 1e-14 ≈ 45 ulp).
"""
import ast
import os
import sys
from collections import namedtuple
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from referencia_losa import lame_ref, E_nu_desde_lame

TOL = 1e-14
ESPERADOS = {   # (lame, conexion, explicita, sigma) por script
    'tarea_3/tarea3_rapido.py':      (1, 3, 0, 1),
    'tarea_3/tarea3_diagnostico.py': (1, 2, 1, 2),
    'tarea_3/tarea3_materiales.py':  (1, 3, 0, 1),
    'tarea_4/tarea3_materiales.py':  (1, 3, 0, 1),
    'tarea_3/Tarea_3.py':            (0, 0, 2, 2),
}
REJILLA = [(E, nu, eta) for E in (2e6, 5e6, 3e9) for nu in (0.10, 0.25, 0.45, 0.48) for eta in (0.0, 0.12)]


class Const:   # reemplazo de fem.Constant: solo guarda .value
    value = None


class UflFalso:   # reemplazo de ufl para evaluar sigma con matrices numpy
    tr = staticmethod(np.trace)
    Identity = staticmethod(np.eye)


def listas_de_sentencias(arbol):
    for nodo in ast.walk(arbol):
        for campo in ('body', 'orelse', 'finalbody'):
            v = getattr(nodo, campo, None)
            if isinstance(v, list) and v and isinstance(v[0], ast.stmt):
                yield v


def es_llamada_lame(expr):
    return isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id == 'lame'


def es_asig_value(s):   # mu_c.value = ... / lm_c.value = ...
    return (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Attribute)
            and s.targets[0].attr == 'value' and isinstance(s.targets[0].value, ast.Name) and s.targets[0].value.id in ('mu_c', 'lm_c'))


def localizar(fuente):
    arbol = ast.parse(fuente)
    sitios = {'lame': [], 'conexion': [], 'explicita': [], 'sigma': []}
    for lista in listas_de_sentencias(arbol):
        for i, s in enumerate(lista):
            if isinstance(s, ast.FunctionDef) and s.name == 'lame':
                nt = [x for x in lista[:i] if isinstance(x, ast.Assign) and isinstance(x.targets[0], ast.Name) and x.targets[0].id == 'Lame']
                sitios['lame'].append(nt + [s])
            elif isinstance(s, ast.FunctionDef) and s.name.startswith('sigma'):
                sitios['sigma'].append([s])
            elif isinstance(s, ast.Assign) and es_llamada_lame(s.value):
                bloque = [s]; j = i + 1
                if isinstance(s.targets[0], ast.Name):   # X = lame(...) ; a, b = X.lmbda, X.mu
                    if j < len(lista) and isinstance(lista[j], ast.Assign) and isinstance(lista[j].targets[0], ast.Tuple):
                        bloque.append(lista[j]); j += 1
                while j < len(lista) and es_asig_value(lista[j]):
                    bloque.append(lista[j]); j += 1
                sitios['conexion'].append(bloque)
            elif isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name) and s.targets[0].id == 'E_c':
                bloque = [s]; j = i + 1
                while j < len(lista) and isinstance(lista[j], ast.Assign) and isinstance(lista[j].targets[0], ast.Name) \
                        and lista[j].targets[0].id in ('lmbda_s', 'mu_s'):
                    bloque.append(lista[j]); j += 1
                sitios['explicita'].append(bloque)
    return sitios


def ejecutar(bloque, ns):
    exec(compile(ast.Module(body=bloque, type_ignores=[]), '<fragmento>', 'exec'), ns)
    return ns


def rel(a, b):
    return abs(a - b) / abs(b)


def revisar(fuente, nombre, esperados=None):
    """Devuelve (lista de fallos, conteos). Imprime una línea por sitio."""
    fallos = []
    sitios = localizar(fuente)
    conteo = tuple(len(sitios[k]) for k in ('lame', 'conexion', 'explicita', 'sigma'))
    if esperados is not None and conteo != esperados:
        fallos.append(f'{nombre}: sitios encontrados {conteo} != esperados {esperados}')
    base = {'namedtuple': namedtuple, 'np': np}
    for bloque in sitios['lame']:
        ns = ejecutar(bloque, dict(base)); peor = 0.0; signo_ok = True
        for E, nu, eta in REJILLA:
            L = ns['lame'](E, nu, eta)
            E2, nu2 = E_nu_desde_lame(L.lmbda, L.mu)
            peor = max(peor, rel(E2, E * (1 + 1j * eta)), rel(nu2, nu))
            if eta > 0: signo_ok &= (L.lmbda.imag > 0 and L.mu.imag > 0)
        ok = peor < TOL and signo_ok
        print(f"  {'PASA ' if ok else 'FALLA'} lame (l. {bloque[-1].lineno}): recupera E y nu con {peor:.1e}; Im>0: {signo_ok}")
        if not ok: fallos.append(f'{nombre}: lame l. {bloque[-1].lineno}')
    lame_defs = sitios['lame'][0] if sitios['lame'] else None
    for bloque in sitios['conexion'] + sitios['explicita']:
        peor = 0.0; vistos = set()
        for E, nu, eta in REJILLA:
            par = {'E_s': E, 'nu_s': nu, 'eta_s': eta, 'rho_s': 1.0, 'rho0': 1.2, 'c0': 340.0}
            ns = dict(base, par=par, val=par, E_s=E, nu_s=nu, eta_s=eta, mu_c=Const(), lm_c=Const())
            if lame_defs: ejecutar(lame_defs, ns)
            ejecutar(bloque, ns)
            lam, mu = lame_ref(E, nu, eta)
            for k in ('lm_', 'mu_', 'lmbda_s', 'mu_s'):
                if k in ns and not callable(ns[k]):
                    vistos.add(k); peor = max(peor, rel(ns[k], mu if k.startswith('mu') else lam))
            for c, v in (('mu_c', mu), ('lm_c', lam)):
                if ns[c].value is not None:
                    vistos.add(c + '.value'); peor = max(peor, rel(ns[c].value, v))
        ok = peor < TOL and len(vistos) >= 2
        print(f"  {'PASA ' if ok else 'FALLA'} {'conexión' if es_llamada_lame(bloque[0].value) else 'explícita'} "
              f"(l. {bloque[0].lineno}): {sorted(vistos)} con error relativo {peor:.1e}")
        if not ok: fallos.append(f'{nombre}: conexión/explícita l. {bloque[0].lineno}')
    for bloque in sitios['sigma']:
        mu, lam = 3.0 + 0.4j, 7.0 + 0.9j    # valores distintos y complejos: un intercambio no puede pasar
        ns = ejecutar(bloque, dict(base, ufl=UflFalso, epsilon=lambda e: e, mu_c=mu, lm_c=lam, mu_s=mu, lmbda_s=lam))
        fn = ns[bloque[0].name]
        corte = np.array([[0, 1, 0], [1, 0, 0], [0, 0, 0]], dtype=complex)
        dil = np.eye(3, dtype=complex)
        e1 = np.max(np.abs(fn(corte) - 2 * mu * corte)) / abs(2 * mu)
        e2 = np.max(np.abs(fn(dil) - (2 * mu + 3 * lam) * dil)) / abs(2 * mu + 3 * lam)
        ok = max(e1, e2) < TOL
        print(f"  {'PASA ' if ok else 'FALLA'} {bloque[0].name} (l. {bloque[0].lineno}): corte {e1:.1e}, dilatación {e2:.1e}")
        if not ok: fallos.append(f'{nombre}: {bloque[0].name} l. {bloque[0].lineno}')
    return fallos, conteo


def main():
    fallos = []
    for rel_path, esp in ESPERADOS.items():
        print(f'== {rel_path} (sitios lame, conexión, explícita, sigma esperados: {esp})')
        fuente = open(os.path.join(RAIZ, rel_path), encoding='utf-8').read()
        f_, _ = revisar(fuente, rel_path, esp); fallos += f_
    print('== CONTROL NEGATIVO (fuente de tarea3_rapido.py modificado en memoria; el archivo no se toca)')
    fuente = open(os.path.join(RAIZ, 'tarea_3/tarea3_rapido.py'), encoding='utf-8').read()
    correcto = "    L_ = lame(par['E_s'], par['nu_s'], par['eta_s']); lm_, mu_ = L_.lmbda, L_.mu\n"
    historico = "    mu_, lm_ = lame(par['E_s'], par['nu_s'], par['eta_s'])\n"   # la línea del error (antes de 2026-11-11)
    sig_ok = "2.0 * mu_c * epsilon(u_) + lm_c * ufl.tr(epsilon(u_))"
    sig_mal = "2.0 * lm_c * epsilon(u_) + mu_c * ufl.tr(epsilon(u_))"
    negativos_ok = True
    for etiqueta, a, b in (('(a) error histórico mu_, lm_ = lame(...)', correcto, historico), ('(b) sigma intercambiada', sig_ok, sig_mal)):
        assert fuente.count(a) == 1, f'control negativo {etiqueta}: la línea a sustituir no aparece exactamente una vez'
        print(f'-- {etiqueta}')
        f_, _ = revisar(fuente.replace(a, b), 'control')
        detectado = len(f_) > 0
        print(f"  {'OK: la prueba FALLA, como debe' if detectado else 'PROBLEMA: la prueba NO detecta el error'}")
        negativos_ok &= detectado
    print('RESULTADO:', 'PASA (y los dos controles negativos fallan)' if not fallos and negativos_ok
          else f'FALLA: {fallos}' + ('' if negativos_ok else ' | un control negativo no falló'))
    return 0 if (not fallos and negativos_ok) else 1


if __name__ == '__main__':
    sys.exit(main())
