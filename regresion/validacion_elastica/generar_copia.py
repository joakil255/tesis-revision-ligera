#!/usr/bin/env python3
"""Genera una COPIA de tarea_3/tarea3_rapido.py con sustituciones de líneas completas (el script del repo no se toca).

Mismo mecanismo que regresion/casos_derivados.py: cada línea a sustituir tiene que aparecer EXACTAMENTE una vez en el
script base; si no, la generación falla (así un cambio en tarea3_rapido.py que deje una sustitución sin efecto no pasa
desapercibido). Todo lo que no se sustituye es el código de producción tal cual: ley constitutiva, sigma, formas F_K y F_M,
acople de interfaz, solver y micrófonos.

Opciones (DERIVACION.md):
  --geometria losa|columnas  losa: sólido de 0.05 m a todo el ancho, pared rígida detrás, deslizamiento lateral (sec. 3);
                             columnas: la geometría de producción sin cambios (para el balance B en 3D, sec. 4)
  --material EPDM|silicona|corcho   (referencia_losa.MATERIALES)
  --intercambiar             CONTROL NEGATIVO: lambda y mu intercambiados en fijar_parametros
  --rigido                   CONTROL: u = 0 en todo el sólido (interfaz = pared dura; en la losa, R = 1 exacto)
Siempre: CALCULAR_ERRORES = False (las sensibilidades no se validan aquí) y se agrega el cálculo, en cada frecuencia, de
∫p ds(entrada), ∫sigma(u):conj(eps(u)) dx_S, ∫eps:conj(eps) dx_S e ∫|tr eps|^2 dx_S -> balance<suf>.csv (candidata B).

Uso:  python3 regresion/validacion_elastica/generar_copia.py <carpeta> [opciones]     (escribe <carpeta>/copia.py y meta.json)
"""
import argparse
import hashlib
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
BASE = os.path.join(RAIZ, 'tarea_3', 'tarea3_rapido.py')
sys.path.insert(0, AQUI)
from referencia_losa import MATERIALES

# ---------------------------------------------------------------- sustituciones (línea completa original -> texto nuevo)
COMUNES = [
    ("sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # raíz del repo: comun/",
     f"sys.path.insert(0, {RAIZ!r})   # [copia] raíz del repo: comun/ (la copia vive en otra carpeta)",
     'la copia corre fuera de tarea_3/: comun/ se busca en la raíz del repo'),
    ("CALCULAR_ERRORES = True     # sensibilidades por reutilización de la factorización (costo extra pequeño)",
     "CALCULAR_ERRORES = False    # [copia] sin sensibilidades: no se validan aquí",
     'ahorra tiempo; la sensibilidad linealizada no es objeto de esta validación'),
    # balance de potencia (B): formas compiladas una vez, antes del bucle
    ("nF = len(freq)",
     "nF = len(freq)\n"
     "# [copia] balance de potencia (regresion/validacion_elastica/DERIVACION.md, sec. 4)\n"
     "_f_bal = {'int_p_entrada': fem.form(ph_s * ds(INLET)),\n"
     "          'int_sigma_eps': fem.form(ufl.inner(sigma(uh), epsilon(uh)) * dx(SOLID)),\n"
     "          'I_dev': fem.form(ufl.inner(epsilon(uh), epsilon(uh)) * dx(SOLID)),\n"
     "          'I_vol': fem.form(ufl.inner(ufl.tr(epsilon(uh)), ufl.tr(epsilon(uh))) * dx(SOLID))}\n"
     "_bal = {k: np.zeros(nF, dtype=complex) for k in _f_bal}",
     'B: integrales para P_entrada y P_disipada'),
    ("    p_mic1_arr[i], p_mic2_arr[i] = p1, p2",
     "    p_mic1_arr[i], p_mic2_arr[i] = p1, p2\n"
     "    wh.x.scatter_forward()\n"
     "    for _k, _fm in _f_bal.items(): _bal[_k][i] = comm.allreduce(fem.assemble_scalar(_fm), op=MPI.SUM)",
     'B: evalúa las integrales con la solución de cada frecuencia'),
    ("A_m = tubo.absorcion(R_m)",
     "A_m = tubo.absorcion(R_m)\n"
     "if rank == 0:   # [copia] B\n"
     "    _d = {'f [Hz]': freq}\n"
     "    for _k, _v in _bal.items(): _d[_k + '_Re'] = _v.real; _d[_k + '_Im'] = _v.imag\n"
     "    _d['v_n [m/s]'] = np.full(nF, v_n); _d['eta_s [-]'] = np.full(nF, eta_s)\n"
     "    pd.DataFrame(_d).to_csv(f'balance{cfg.suf}.csv', index=False, float_format='%.16e')",
     'B: escribe balance<suf>.csv'),
]

LOSA = [
    ("L_air2  = 0.05", "L_air2  = 0.0      # [losa] pared rígida pegada a la cara trasera", 'sin cavidad detrás (DERIVACION.md 3.4)'),
    ("N_cols = 3", "N_cols = 1         # [losa]", 'una sola pieza'),
    ("w_col = 0.015", "w_col = 0.05       # [losa] espesor d de la losa (decisión 0.3)", 'd = 0.05 m'),
    ("d_col = 0.03", "d_col = h_tube     # [losa] todo el ancho (y)", 'ancho completo'),
    ("h_col = 0.05", "h_col = h_tube     # [losa] todo el alto (z)", 'alto completo'),
    ("gap_x = 0.02", "gap_x = 0.0        # [losa]", 'sin separación'),
    ("    on_floor = x[2] < tol",
     "    on_floor = x[0] > x_back - tol   # [losa] pared rígida trasera (en lugar del piso empotrado z = 0)",
     'u = 0 en x = x_b; el piso deja de estar empotrado'),
    # pin_p: con la losa tocando las paredes, los DOF de p en las caras laterales y trasera del sólido no tienen ecuación
    ("        in_p = (x[0] > xmin + tol) & (x[0] < xmax - tol) & \\",
     "        in_p = (x[0] > xmin + tol) & (x[0] < xmax + tol) & \\",
     'p = 0 también en la cara trasera (sin aire detrás)'),
    ("               (x[1] > ymin + tol) & (x[1] < ymax - tol) & \\",
     "               (x[1] > ymin - tol) & (x[1] < ymax + tol) & \\",
     'p = 0 en las caras laterales del sólido'),
    ("               (x[2] > zmin - tol) & (x[2] < zmax - tol)",
     "               (x[2] > zmin - tol) & (x[2] < zmax + tol)   # [losa] incluye la pared z = h",
     'p = 0 en la cara superior del sólido'),
    # deslizamiento lateral: u_y = 0 en y = 0, h y u_z = 0 en z = 0, h (como tarea_4/tarea3_biot.py, l. 254-260)
    ("p_zero = fem.Function(V_p); p_zero.x.array[:] = 0.0",
     "p_zero = fem.Function(V_p); p_zero.x.array[:] = 0.0\n"
     "def bcs_deslizamiento():   # [losa] u.n = 0 en las paredes del tubo dentro del sólido\n"
     "    lista = []\n"
     "    for comp in (1, 2):\n"
     "        Wc = W.sub(0).sub(comp); Vc, _ = Wc.collapse()\n"
     "        d_ = fem.locate_dofs_geometrical((Wc, Vc), lambda x, e=comp: np.isclose(x[e], 0.0, atol=tol) | np.isclose(x[e], h_tube, atol=tol))\n"
     "        z_ = fem.Function(Vc); z_.x.array[:] = 0.0\n"
     "        lista.append(fem.dirichletbc(z_, d_, Wc))\n"
     "    return lista",
     'define las condiciones de deslizamiento'),
    ("       fem.dirichletbc(p_zero, dofs_p, W.sub(1))]",
     "       fem.dirichletbc(p_zero, dofs_p, W.sub(1))] + bcs_deslizamiento()   # [losa]",
     'agrega el deslizamiento a las condiciones de contorno'),
]

INTERCAMBIAR = [
    ("    L_ = lame(par['E_s'], par['nu_s'], par['eta_s']); lm_, mu_ = L_.lmbda, L_.mu",
     "    L_ = lame(par['E_s'], par['nu_s'], par['eta_s']); lm_, mu_ = L_.mu, L_.lmbda   # [CONTROL NEGATIVO] lambda y mu intercambiados",
     'control negativo: el efecto del error de lame()'),
]

RIGIDO = [
    ("    return on_floor | in_air",
     "    return np.ones_like(x[0], dtype=bool)   # [control rígido] u = 0 en todo el dominio",
     'control: interfaz = pared dura'),
]


def material(nombre):
    m = MATERIALES[nombre]
    return [
        ("E_s   = 5.0e6", f"E_s   = {m['E_s']!r}   # [copia] material {nombre}", f'E_s de {nombre}'),
        ("nu_s  = 0.45", f"nu_s  = {m['nu_s']!r}", f'nu_s de {nombre}'),
        ("rho_s = 860.0", f"rho_s = {m['rho_s']!r}", f'rho_s de {nombre}'),
        ("eta_s = 0.12          # factor de pérdidas (tan delta). Rango físico típico del EPDM: 0.1 - 0.5",
         f"eta_s = {m['eta_s']!r}", f'eta_s de {nombre}'),
    ]


def generar(carpeta, geometria='losa', nombre_material='EPDM', intercambiar=False, rigido=False):
    texto = open(BASE, encoding='utf-8').read()
    lineas = texto.split('\n')
    subs = COMUNES + material(nombre_material) + (LOSA if geometria == 'losa' else []) \
        + (INTERCAMBIAR if intercambiar else []) + (RIGIDO if rigido else [])
    for viejo, nuevo, _ in subs:
        idx = [i for i, l in enumerate(lineas) if l == viejo]
        if len(idx) != 1:
            raise SystemExit(f'ERROR: la línea {viejo!r} aparece {len(idx)} veces en {BASE} (debe aparecer 1)')
        lineas[idx[0]] = nuevo
    cabecera = (f"# COPIA GENERADA por regresion/validacion_elastica/generar_copia.py desde tarea_3/tarea3_rapido.py "
                f"(geometria={geometria}, material={nombre_material}, intercambiar={intercambiar}, rigido={rigido}). No editar.")
    os.makedirs(carpeta, exist_ok=True)
    destino = os.path.join(carpeta, 'copia.py')
    with open(destino, 'w', encoding='utf-8') as fh:
        fh.write(cabecera + '\n' + '\n'.join(lineas))
    meta = dict(base='tarea_3/tarea3_rapido.py', md5_base=hashlib.md5(texto.encode()).hexdigest(), geometria=geometria,
                material=nombre_material, parametros=MATERIALES[nombre_material], intercambiar=intercambiar, rigido=rigido,
                sustituciones=[dict(original=v, nueva=n, motivo=m) for v, n, m in subs])
    with open(os.path.join(carpeta, 'meta.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    return destino


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('carpeta')
    ap.add_argument('--geometria', choices=('losa', 'columnas'), default='losa')
    ap.add_argument('--material', choices=sorted(MATERIALES), default='EPDM')
    ap.add_argument('--intercambiar', action='store_true')
    ap.add_argument('--rigido', action='store_true')
    a = ap.parse_args()
    print(generar(a.carpeta, a.geometria, a.material, a.intercambiar, a.rigido))
