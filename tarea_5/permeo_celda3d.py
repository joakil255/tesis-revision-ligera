# Fase 2, Etapa G: celda 3D de película cuadrada [MM2020 Fig. 3] (Stokes oscilatorio P2-P1 + película por superposición modal, e^{+j w t}).
# Geometría [MM2020 Fig. 3 y sec. 6], mm: w = 20, wc = 15, ws = wr = 2, g = 0.5, h = 6, hs = 2; w = wc + 2 ws + 2 g.
#   Estructura rígida (rojo) = marco cuadrado de ancho ws y altura hs alrededor de la película (lado wc) + 4 puentes de ancho wr que cruzan la brecha g hasta la
#   pared del canal. Las 4 brechas conectan el frente y el fondo de la celda. Propagación en z; celda periódica en z (altura h).
#   Verificación de la interpretación con números del propio paper: Omega_f = 20^2*6 - 2*(19^2-15^2) - 4*(0.5*2*2) = 2120 mm^3 -> R_el = (EI/Gamma + T)/Omega_f
#   = 0.5218e6 N/m^4 con T = 1 N/m ([MM2020 sec. 6]); masa de gas 2.55e-3 g; masa de película 9e-3 g.
# Simetría D4 (cuadrada, puentes en los puntos medios, flujo y modo fundamental simétricos): se resuelve UN CUARTO [0,w/2]^2 con v_x = 0 en x = 0 y v_y = 0 en
#   y = 0 (planos de simetría). Solo modos pares-pares de la película entran (el cuarto no soporta otros). [SUPUESTO]: se asume que el flujo y la película
#   son D4-simétricos (el forzante en z y la geometría lo son; los modos antisimétricos no se excitan).
# Modos de la placa cuadrada empotrada con tensión: Ritz con productos de funciones de viga empotrada-empotrada (pares) [pedido].
#
# Mallado: [SUPUESTO] la regla de >= 2 elementos P2 en delta_v (70 um a 1 kHz) de la Etapa C no es viable en 3D (millones de DOF); se usa un tamaño de pared
# h_pared configurable (por defecto 0.12 mm, >= 4 elementos en la brecha de 0.5 mm) y crecimiento gradual; se reporta la sensibilidad a la malla.
#
# Uso:  python permeo_celda3d.py --test
import os
import sys
import math
import time
import numpy as np
import scipy.sparse as sp
import gmsh

MM = 1e-3
W, WC, WS, WR, G_, H, HS = 20 * MM, 15 * MM, 2 * MM, 2 * MM, 0.5 * MM, 6 * MM, 2 * MM
TAGS = {'fluido': 1, 'pared': 2, 'film_inf': 3, 'film_sup': 4, 'per_inf': 5, 'per_sup': 6, 'sim_x': 7, 'sim_y': 8}


def puentes_variante(nombre='medio', ancho=None):
    """Cajas (x0, y0, x1, y1) [m] de los puentes en el CUARTO [0,w/2]^2 (todos de altura hs desde el plano de la película).
      'medio'      : 4 puentes de ancho wr en los puntos medios de los lados, cruzando la brecha g  (interpretación base)
      'esquina_L'  : puentes en las 4 esquinas, en L: dos tramos de longitud wr a lo largo de cada lado de la brecha
      'esquina_g'  : bloque g x g que cierra la brecha en cada esquina
      'sin'        : sin puentes (marco sin unión: solo prueba de sensibilidad)
      'medio_x2'   : como 'medio' con el doble de ancho (2 wr)
      'medio_x4'   : como 'medio' con el cuádruple de ancho (4 wr)"""
    a, c, e = W / 2, WC / 2 + WS, WR / 2
    if nombre in ('medio', 'medio_x2', 'medio_x4'):
        k = {'medio': 1, 'medio_x2': 2, 'medio_x4': 4}[nombre]
        return [(c, 0.0, a, k * e), (0.0, c, k * e, a)]
    if nombre == 'esquina_L':
        return [(a - WR, c, a, a), (c, a - WR, a, a)]
    if nombre == 'esquina_g':
        return [(c, c, a, a)]
    if nombre == 'sin':
        return []
    raise ValueError(nombre)


def volumen_fluido_analitico(puentes='medio'):
    """Omega_f de la celda completa [m^3]: w^2 h - marco ((wc+2ws)^2 - wc^2) hs - puentes (unión de cajas en el cuarto, x4)."""
    a, b, c = W / 2, WC / 2, WC / 2 + WS
    vol_p = 0.0
    for (x0, y0, x1, y1) in puentes_variante(puentes):
        # parte del puente fuera del marco (el marco ocupa max(x,y) <= c): caja recortada a x>c o y>c
        vol_p += (x1 - x0) * (y1 - y0) * HS - max(0.0, min(x1, c) - x0) * max(0.0, min(y1, c) - y0) * HS
    # los puentes de 'esquina_L' se solapan en el bloque g x g de la esquina: se descuenta una vez
    if puentes == 'esquina_L':
        vol_p -= (a - c) * (a - c) * HS
    return W**2 * H - 4 * (((c)**2 - (b)**2) * HS + vol_p)


def malla_cuarto(ruta_msh, h_pared=0.12 * MM, h_lejos=1.2 * MM, pendiente=0.3, puentes='medio'):
    """Malla tetraédrica del CUARTO de celda [0,w/2]^2 x [0,h] (película en z = 0 y z = h, marco en z in [0,hs]).
    Grupos: fluido | pared | film_inf (z=0) | film_sup (z=h) | per_inf/per_sup (brecha, emparejadas) | sim_x (x=0) | sim_y (y=0).
    Las huellas de marco/puentes en z = h se obtienen por fragmentación de la cara superior; las caras periódicas se emparejan por caja envolvente."""
    a, b, c, hh, hs = W / 2, WC / 2, WC / 2 + WS, H, HS
    tabs = puentes_variante(puentes)
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("celda3d")
    occ = gmsh.model.occ
    caja = occ.addBox(0, 0, 0, a, a, hh)
    anillo_ext = occ.addBox(0, 0, 0, c, c, hs)
    hueco = occ.addBox(0, 0, 0, b, b, hs)
    anillo = occ.cut([(3, anillo_ext)], [(3, hueco)])[0]
    herr = list(anillo)
    for (x0, y0, x1, y1) in tabs:
        herr.append((3, occ.addBox(x0, y0, 0, x1 - x0, y1 - y0, hs)))
    fluido = occ.cut([(3, caja)], herr)[0]
    rects = [occ.addRectangle(0, 0, hh, b, b), occ.addRectangle(0, 0, hh, c, c)] + [occ.addRectangle(x0, y0, hh, x1 - x0, y1 - y0) for (x0, y0, x1, y1) in tabs]
    occ.fragment(fluido, [(2, r) for r in rects])
    occ.synchronize()
    vols = [t for d, t in gmsh.model.getEntities(3)]
    assert len(vols) == 1, f"se esperaba 1 volumen, hay {len(vols)}"
    grupos = {k: [] for k in TAGS if k != 'fluido'}
    tol = 1e-6
    def en_huella(x, y):
        if max(x, y) <= c + tol:
            return True
        return any(x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol for (x0, y0, x1, y1) in tabs)
    def punto_interior(t, z):
        """Punto (x,y) dentro de la cara plana t (el centro de masa de una L cae fuera de la cara): rejilla fina sobre su caja envolvente + isInside."""
        x0, y0, _, x1, y1, _ = gmsh.model.getBoundingBox(2, t)
        for n in (12, 40, 120):
            for xx in np.linspace(x0, x1, n + 2)[1:-1]:
                for yy in np.linspace(y0, y1, n + 2)[1:-1]:
                    if gmsh.model.isInside(2, t, [xx, yy, z]):
                        return xx, yy
        raise RuntimeError("no se halló un punto interior de la cara")
    for d, t in gmsh.model.getEntities(2):
        x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(d, t)
        cx, cy = punto_interior(t, 0.5 * (z0 + z1)) if (abs(z1 - z0) < tol and abs(x1) > tol and abs(y1) > tol) else (0.0, 0.0)
        if abs(x1) < tol:
            grupos['sim_x'].append(t)
        elif abs(y1) < tol:
            grupos['sim_y'].append(t)
        elif abs(z1) < tol:                                           # plano z = 0
            (grupos['film_inf'] if (cx < b and cy < b) else grupos['per_inf']).append(t)
        elif abs(z0 - hh) < tol and abs(z1 - hh) < tol:               # plano z = h
            if cx < b and cy < b:
                grupos['film_sup'].append(t)
            elif en_huella(cx, cy):
                grupos['pared'].append(t)                             # huella del marco/puentes del periodo siguiente
            else:
                grupos['per_sup'].append(t)
        else:
            grupos['pared'].append(t)
    assert len(grupos['film_inf']) == 1 and len(grupos['film_sup']) == 1, {k: len(v) for k, v in grupos.items()}
    # periodicidad: cada cara per_sup = una cara per_inf + (0,0,h) (emparejadas por caja envolvente)
    T = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, hh, 0, 0, 0, 1]
    bb = lambda t: np.array(gmsh.model.getBoundingBox(2, t))[[0, 1, 3, 4]]
    usados = set()
    for ts in grupos['per_sup']:
        m = [ti for ti in grupos['per_inf'] if ti not in usados and np.max(np.abs(bb(ti) - bb(ts))) < tol]
        assert len(m) == 1, "no se pudo emparejar una cara periódica"
        usados.add(m[0])
        gmsh.model.mesh.setPeriodic(2, [ts], [m[0]], T)
    assert len(usados) == len(grupos['per_inf']), "caras periódicas inferiores sin pareja"
    gmsh.model.addPhysicalGroup(3, vols, TAGS['fluido'], 'fluido')
    for k, ts in grupos.items():
        gmsh.model.addPhysicalGroup(2, ts, TAGS[k], k)
    cerca = grupos['pared'] + grupos['film_inf'] + grupos['film_sup']
    fld = gmsh.model.mesh.field
    fd = fld.add("Distance"); fld.setNumbers(fd, "SurfacesList", cerca); fld.setNumber(fd, "Sampling", 40)
    ft = fld.add("Threshold"); fld.setNumber(ft, "InField", fd)
    fld.setNumber(ft, "SizeMin", h_pared); fld.setNumber(ft, "SizeMax", h_lejos)
    fld.setNumber(ft, "DistMin", 0.0); fld.setNumber(ft, "DistMax", (h_lejos - h_pared) / pendiente)
    fld.setAsBackgroundMesh(ft)
    for o, v in (("Mesh.MeshSizeFromPoints", 0), ("Mesh.MeshSizeFromCurvature", 0), ("Mesh.MeshSizeExtendFromBoundary", 0), ("Mesh.Algorithm3D", 10), ("Mesh.Optimize", 1)):
        gmsh.option.setNumber(o, v)
    gmsh.model.mesh.generate(3)
    gmsh.write(ruta_msh)
    tags_n, _, _ = gmsh.model.mesh.getNodes()
    tipos, _, nel = gmsh.model.mesh.getElements(3)
    info = dict(n_nodos=len(tags_n), n_tets=sum(len(x) for x in nel) // 4, h_pared=h_pared, h_lejos=h_lejos, puentes=puentes,
                Omega_f_cuarto=volumen_fluido_analitico(puentes) / 4, archivo=ruta_msh)
    gmsh.finalize()
    return info


# ------------------------------------------------------------------ modos de la placa cuadrada empotrada (Ritz, funciones de viga pares)
def _raices_viga_par(n):
    """Raíces de tan(l) + tanh(l) = 0 (viga empotrada-empotrada, modos pares en [-1,1]): 2.365, 5.498, 8.639, ..."""
    from scipy.optimize import brentq
    f = lambda l: np.sin(l) / np.cos(l) + np.tanh(l)
    r, k = [], 1
    while len(r) < n:
        a, b = (k - 0.5) * np.pi + 1e-9, k * np.pi - 1e-9      # tan va de -inf a 0 en ((k-1/2)pi, k pi)
        if f(a) * f(b) < 0:
            r.append(brentq(f, a, b, xtol=1e-14))
        k += 1
    return np.array(r)


def _viga(l, xi):
    """phi(xi) = cosh(l xi)/cosh(l) - cos(l xi)/cos(l) y derivadas 1 y 2 (xi en [-1,1]); phi(+-1) = phi'(+-1) = 0."""
    ch, cl = np.cosh(l), np.cos(l)
    p = np.cosh(l * xi) / ch - np.cos(l * xi) / cl
    d1 = l * (np.sinh(l * xi) / ch + np.sin(l * xi) / cl)
    d2 = l**2 * (np.cosh(l * xi) / ch + np.cos(l * xi) / cl)
    return p, d1, d2


class ModosCuadrada:
    """Modos pares-pares de D lap2 u - T lap u = m_s w^2 u en el cuadrado [-a,a]^2 (a = wc/2), empotrado, por Rayleigh-Ritz con psi_ij = phi_i(x/a) phi_j(y/a).
    Rigidez: D int (lap u)^2 + T int |grad u|^2 (el término (1-nu) se anula por u = du/dn = 0 en el borde). Normalización: <phi^2> = 1 sobre la película
    (int phi^2 dGamma = Gamma_p). omega [rad/s]; phi(n, x, y) evaluable en cualquier punto del cuadrado."""

    def __init__(self, D, T, ms, a, nb=7, nq=60):
        self.a, self.lam = a, _raices_viga_par(nb)
        xg, wg = np.polynomial.legendre.leggauss(nq)
        P = [_viga(l, xg) for l in self.lam]
        p0 = np.array([q[0] for q in P]); p1 = np.array([q[1] for q in P]) / a; p2 = np.array([q[2] for q in P]) / a**2   # derivadas físicas
        idx = [(i, j) for i in range(nb) for j in range(nb)]
        n = len(idx)
        w2 = np.outer(wg, wg) * a**2                                          # peso 2D en [-a,a]^2
        def cuerpo(fx, fy):
            return np.array([np.outer(fx[i], fy[j]) for i, j in idx])
        u = cuerpo(p0, p0)
        lap = cuerpo(p2, p0) + cuerpo(p0, p2)
        ux, uy = cuerpo(p1, p0), cuerpo(p0, p1)
        K = D * np.einsum('aij,bij,ij->ab', lap, lap, w2) + T * (np.einsum('aij,bij,ij->ab', ux, ux, w2) + np.einsum('aij,bij,ij->ab', uy, uy, w2))
        M = np.einsum('aij,bij,ij->ab', u, u, w2)
        from scipy.linalg import eigh
        lamb, V = eigh(K, M)
        self.omega = np.sqrt(np.maximum(lamb, 0) / ms)
        Gam = (2 * a)**2
        V = V / np.sqrt(np.einsum('an,ab,bn->n', V, M, V) / Gam)             # <phi^2> = 1
        self.V, self.idx = V, idx

    def phi(self, n, x, y):
        a = self.a
        fx = [_viga(l, np.asarray(x) / a)[0] for l in self.lam]
        fy = [_viga(l, np.asarray(y) / a)[0] for l in self.lam]
        return sum(self.V[k, n] * fx[i] * fy[j] for k, (i, j) in enumerate(self.idx))


# ------------------------------------------------------------------ solver FEniCSx (se importa solo si hay dolfinx)
def _importar_fenics():
    global MPI, PETSc, fem, fem_petsc, gmshio, ufl
    from mpi4py import MPI
    from petsc4py import PETSc
    PETSc.Options()["mat_mumps_icntl_14"] = 150
    from dolfinx import fem
    from dolfinx.fem import petsc as fem_petsc
    from dolfinx.io import gmsh as gmshio
    import ufl


class Celda3D:
    """Cuarto de celda 3D: ensamblaje base y resolución por frecuencia (una factorización MUMPS para v_r y todos los v_n). Misma teoría que CeldaPermeo."""

    def __init__(self, info, pel, N=6, eta=1.84e-5, rho0=1.204, nb=7, verbose=True):
        _importar_fenics()
        self.info, self.pel, self.N, self.eta, self.rho0, self.verbose = info, pel, N, eta, rho0, verbose
        md = gmshio.read_from_msh(info['archivo'], MPI.COMM_SELF, 0, gdim=3)
        self.mesh, self.ft = md.mesh, md.facet_tags
        self.mesh.topology.create_connectivity(2, 3)
        self.V = fem.functionspace(self.mesh, ("Lagrange", 2, (3,)))
        self.Q = fem.functionspace(self.mesh, ("Lagrange", 1))
        self.nV = self.V.dofmap.index_map.size_local * 3
        self.nQ = self.Q.dofmap.index_map.size_local
        self.n = self.nV + self.nQ
        self.xV = self.V.tabulate_dof_coordinates()
        self.xQ = self.Q.tabulate_dof_coordinates()
        if getattr(pel, 'eta_p', 0.0):
            raise NotImplementedError("permeo_celda3d: eta_p != 0 no implementado (solo la celda axisimétrica permeo_celda.py)")
        self.modos = ModosCuadrada(pel.D, pel.T, pel.m_s, WC / 2, nb=nb)
        self._ensamblar()
        self._restricciones()
        if verbose:
            print(f"[celda3d] DOF v {self.nV}, p {self.nQ}; reducidos {self.T.shape[1]}; Omega_f(cuarto) = {self.Omega_f*1e9:.1f} mm^3 (analítico {info['Omega_f_cuarto']*1e9:.1f})", flush=True)

    @staticmethod
    def _a_scipy(A):
        ia, ja, va = A.getValuesCSR()
        return sp.csr_matrix((va, ja, ia), shape=A.getSize())

    def _ensamblar(self):
        V, Q = self.V, self.Q
        v, w = ufl.TrialFunction(V), ufl.TestFunction(V)
        p, q = ufl.TrialFunction(Q), ufl.TestFunction(Q)
        forms = {'K': 2 * ufl.inner(ufl.sym(ufl.grad(v)), ufl.sym(ufl.grad(w))) * ufl.dx, 'M': ufl.inner(v, w) * ufl.dx,
                 'Bvp': -ufl.inner(p, ufl.div(w)) * ufl.dx, 'Bqv': -ufl.inner(ufl.div(v), q) * ufl.dx}
        m = {}
        for k, f in forms.items():
            A = fem_petsc.assemble_matrix(fem.form(f)); A.assemble(); m[k] = self._a_scipy(A); A.destroy()
        zq = sp.csr_matrix((self.nQ, self.nQ))
        self.K = sp.bmat([[m['K'], None], [None, zq]], format='csr')
        self.M = sp.bmat([[m['M'], None], [None, zq]], format='csr')
        self.B = sp.bmat([[None, m['Bvp']], [m['Bqv'], None]], format='csr')
        bz = fem_petsc.assemble_vector(fem.form(ufl.inner(1.0, w[2]) * ufl.dx))
        self.mz = np.concatenate([np.asarray(bz.array).real, np.zeros(self.nQ)])
        self.Omega_f = float(fem.assemble_scalar(fem.form(1.0 * ufl.dx(domain=self.mesh))).real)

    def _nodos(self, space, tag):
        f = self.ft.find(tag)
        return np.asarray(fem.locate_dofs_topological(space, 2, f), dtype=np.int64) if len(f) else np.array([], dtype=np.int64)

    def _pares_periodicos(self, space, X, tol):
        nm, ns = self._nodos(space, TAGS['per_inf']), self._nodos(space, TAGS['per_sup'])
        k = lambda ii: np.lexsort((np.round(X[ii, 1] / 1e-9), np.round(X[ii, 0] / 1e-9)))     # coordenadas redondeadas a 1 nm (evita ruido de redondeo)
        om, os_ = nm[k(nm)], ns[k(ns)]
        assert len(om) == len(os_), "periodicidad: distinto número de nodos"
        assert np.max(np.abs(X[om, :2] - X[os_, :2])) < tol, "periodicidad: coordenadas (x,y) no emparejadas"
        return os_, om

    def _restricciones(self):
        tol = 1e-9
        dirs = set()
        for nd in self._nodos(self.V, TAGS['pared']):
            dirs.update((3 * nd, 3 * nd + 1, 3 * nd + 2))
        film = np.union1d(self._nodos(self.V, TAGS['film_inf']), self._nodos(self.V, TAGS['film_sup']))
        self.film_nodes = film
        for nd in film:
            dirs.update((3 * nd, 3 * nd + 1, 3 * nd + 2))
        for nd in self._nodos(self.V, TAGS['sim_x']):
            dirs.add(3 * nd)              # v_x = 0 en x = 0
        for nd in self._nodos(self.V, TAGS['sim_y']):
            dirs.add(3 * nd + 1)          # v_y = 0 en y = 0
        isD = np.zeros(self.n, bool); isD[list(dirs)] = True
        sl, ms_ = [], []
        os_, om = self._pares_periodicos(self.V, self.xV, tol)
        for c in range(3):
            sl += list(3 * os_ + c); ms_ += list(3 * om + c)
        os_q, om_q = self._pares_periodicos(self.Q, self.xQ, tol)
        sl += list(self.nV + os_q); ms_ += list(self.nV + om_q)
        sl, ms_ = np.array(sl, dtype=np.int64), np.array(ms_, dtype=np.int64)
        assert np.all(isD[sl] == isD[ms_]), "periodicidad: Dirichlet inconsistente entre nodos pareados"
        keep = ~isD[sl]; sl, ms_ = sl[keep], ms_[keep]
        frontera = set()
        for t in TAGS.values():
            if t != TAGS['fluido']:
                frontera.update(self._nodos(self.Q, t).tolist())
        cand = [i for i in range(self.nQ) if i not in frontera]
        cen = np.array([WC / 4, WC / 4, H / 2])
        i_pin = min(cand, key=lambda i: np.linalg.norm(self.xQ[i] - cen))
        isD[self.nV + i_pin] = True
        self.isD = isD
        is_s = np.zeros(self.n, bool); is_s[sl] = True
        libres = np.where(~isD & ~is_s)[0]
        red = -np.ones(self.n, dtype=np.int64); red[libres] = np.arange(len(libres))
        rows = np.concatenate([libres, sl]); cols = np.concatenate([red[libres], red[ms_]])
        self.T = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(self.n, len(libres)))
        self.TT = self.T.T.tocsr()

    def _g_modo(self, n):
        g = np.zeros(self.n, dtype=complex)
        nd = self.film_nodes
        g[3 * nd + 2] = self.modos.phi(n, self.xV[nd, 0], self.xV[nd, 1])
        return g

    def resolver(self, freqs, N=None, factor_omega_modos=1.0, G=1.0, rigida=False, N_lista=None):
        """K(w) [m^2/(Pa.s)], rho(w) [kg/m^3] y comprobaciones. rigida=True: película quieta (solo v_r). N modos pares-pares."""
        N = self.N if N is None else N
        freqs = np.atleast_1d(np.asarray(freqs, float))
        Gam = (WC / 2)**2                                  # área de película del CUARTO [m^2]
        ms = self.pel.m_s
        om_n = self.modos.omega[:N] * factor_omega_modos
        Gn = [] if rigida else [self._g_modo(n) for n in range(N)]
        Nn = len(Gn)
        out = dict(f=freqs, K=np.zeros(len(freqs), complex), rho=np.zeros(len(freqs), complex), err_energia=np.zeros(len(freqs)), omega_n=om_n)
        out['K_N'] = {n: np.zeros(len(freqs), complex) for n in (N_lista or [])}
        for i, f in enumerate(freqs):
            w = 2 * np.pi * f
            Af = self.eta * self.K + 1j * w * self.rho0 * self.M
            Afull = (Af + self.B).tocsr()
            Ared = (self.TT @ Afull @ self.T).tocsr()
            Mat = PETSc.Mat().createAIJ(size=Ared.shape, csr=(Ared.indptr.astype(PETSc.IntType), Ared.indices.astype(PETSc.IntType), Ared.data.astype(PETSc.ScalarType)))
            ksp = PETSc.KSP().create(MPI.COMM_SELF)
            ksp.setOperators(Mat); ksp.setType('preonly'); ksp.getPC().setType('lu'); ksp.getPC().setFactorSolverType('mumps'); ksp.setUp()
            cols = [G * self.mz.astype(complex)] + [-(Afull @ g) for g in Gn]
            X = np.zeros((self.n, 1 + Nn), complex)
            for k, rhs in enumerate(cols):
                b = Mat.createVecRight(); xr = Mat.createVecLeft(); b.setArray(self.TT @ rhs)
                ksp.solve(b, xr)
                X[:, k] = self.T @ xr.getArray() + (Gn[k - 1] if k > 0 else 0.0)
                b.destroy(); xr.destroy()
            ksp.destroy(); Mat.destroy()
            Zf = X.conj().T @ (Af @ X)
            if Nn:
                Pi = 1j * w * ms * Gam * (1 - (om_n / w)**2)
                rhs_m = G * np.conj(self.mz @ X[:, 1:]) - Zf[1:, 0]
                s = np.linalg.solve(Zf[1:, 1:] + np.diag(Pi), rhs_m)
                for n_ in (N_lista or []):
                    nn = min(n_, Nn)
                    s_n = np.linalg.solve(Zf[1:1 + nn, 1:1 + nn] + np.diag(Pi[:nn]), rhs_m[:nn])
                    out['K_N'][n_][i] = (self.mz @ (X[:, 0] + X[:, 1:1 + nn] @ s_n)) / self.Omega_f / G
            else:
                s = np.array([], complex)
            x = X[:, 0] + (X[:, 1:] @ s if Nn else 0)
            K = (self.mz @ x) / self.Omega_f / G
            out['K'][i], out['rho'][i] = K, 1.0 / (1j * w * K)
            lhs = self.eta * (x.conj() @ (self.K @ x)) + 1j * w * self.rho0 * (x.conj() @ (self.M @ x))
            if Nn:
                lhs += 1j * w * ms * Gam * np.sum(np.abs(s)**2) - 1j * ms * Gam / w * np.sum(om_n**2 * np.abs(s)**2)
            rhs_en = G * np.conj(self.mz @ x)
            out['err_energia'][i] = abs(lhs - rhs_en) / abs(rhs_en)
            if self.verbose:
                print(f"   f = {f:8.2f} Hz  |K| = {abs(K):.4e}  err_energia = {out['err_energia'][i]:.1e}", flush=True)
        return out

    def rho_inf(self):
        """rho_r^inf [kg/m^3] de la película RÍGIDA por flujo potencial: v = (G e_z - grad p~)/(j w rho0), div v = 0, v.n = 0 -> int grad p~.grad q = G int dq/dz,
        p~ periódica. rho_inf = rho0/(1 - <dp~/dz>/G) (G = 1). Devuelve (rho_inf, alpha_inf)."""
        S = fem.functionspace(self.mesh, ("Lagrange", 2))
        t, q = ufl.TrialFunction(S), ufl.TestFunction(S)
        A = fem_petsc.assemble_matrix(fem.form(ufl.inner(ufl.grad(t), ufl.grad(q)) * ufl.dx)); A.assemble(); As = self._a_scipy(A)
        bv = fem_petsc.assemble_vector(fem.form(ufl.inner(1.0, q.dx(2)) * ufl.dx)); b = np.asarray(bv.array).real.copy()
        X = S.tabulate_dof_coordinates(); nS = X.shape[0]
        nm, ns = self._nodos(S, TAGS['per_inf']), self._nodos(S, TAGS['per_sup'])
        kk = lambda ii: np.lexsort((np.round(X[ii, 1] / 1e-9), np.round(X[ii, 0] / 1e-9)))
        om, os_ = nm[kk(nm)], ns[kk(ns)]
        assert np.max(np.abs(X[om, :2] - X[os_, :2])) < 1e-9
        isD = np.zeros(nS, bool); isD[int(np.argmin(np.linalg.norm(X - np.array([WC / 4, WC / 4, H / 2]), axis=1)))] = True
        is_s = np.zeros(nS, bool); is_s[os_] = True
        lib = np.where(~isD & ~is_s)[0]; red = -np.ones(nS, int); red[lib] = np.arange(len(lib))
        rows = np.concatenate([lib, os_]); cols = np.concatenate([red[lib], red[om]])
        Tt = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(nS, len(lib)))
        from scipy.sparse.linalg import spsolve
        p = Tt @ spsolve((Tt.T @ As @ Tt).tocsc(), Tt.T @ b)
        dz = fem.Function(S); dz.x.array[:] = p
        dzp = float(np.real(fem.assemble_scalar(fem.form(ufl.inner(ufl.Dx(dz, 2), 1.0) * ufl.dx)))) / self.Omega_f
        rho_inf = self.rho0 / (1 - dzp)
        return rho_inf, rho_inf / self.rho0


def puerta_G(directorio='.', h_pared=0.25 * MM):
    """Puerta G: comprobaciones de geometría/modos (VERIFICADO) y objetivos [PAPER] f_v = 76, f_a = 317.5, f_g = 385.5 Hz (+-3 %, [SUPUESTO] como en D7).
    Se reportan tal cual: si fallan no se ajusta nada."""
    import permeo_modos_pelicula as pm
    pel = pm.Pelicula(E=2e9, nu=0.36, rho_p=800.0, t=50e-6, T=1.0)           # [PAPER MM2020 sec. 6]
    filas = []
    def fila(n, v, r, t, ok, e): filas.append((n, v, r, t, bool(ok), e))
    fila('G EI = E_p I [N.m]', f"{pel.D:.4e}", '23.93e-6', '0.1 %', abs(pel.D / 23.93e-6 - 1) < 1e-3, '[PAPER]')
    Rel = (pel.D / WC**2 + pel.T) / volumen_fluido_analitico()
    fila('G R_el = (EI/Gamma + T)/Omega_f [N/m^4]', f"{Rel:.4e}", '0.5218e6', '0.1 %', abs(Rel / 0.5218e6 - 1) < 1e-3, '[PAPER]')
    fila('G Omega_f [mm^3]', f"{volumen_fluido_analitico()*1e9:.1f}", '2120 (de R_el del paper)', '', abs(volumen_fluido_analitico() * 1e9 - 2120) < 1, '[PAPER]')
    m0 = ModosCuadrada(pel.D, 0.0, pel.m_s, WC / 2)
    ref = 35.992 * np.sqrt(pel.D / pel.m_s) / WC**2
    fila('G Ritz: omega1 placa cuadrada empotrada T=0 vs 35.99 sqrt(D/m_s)/L^2', f"{abs(m0.omega[0]/ref-1):.1e}", '0', '1e-3', abs(m0.omega[0] / ref - 1) < 1e-3, '[VERIFICADO]')
    mt = ModosCuadrada(pel.D, pel.T, pel.m_s, WC / 2)
    fila('G f1 en vacío con T = 1 N/m [Hz]', f"{mt.omega[0]/2/np.pi:.1f}", '(info)', '', True, '[VERIFICADO]')
    info = malla_cuarto(f'{directorio}/g_test.msh', h_pared=h_pared)
    cel = Celda3D(info, pel, N=6, verbose=False)
    err = abs(cel.Omega_f / info['Omega_f_cuarto'] - 1)
    fila('G volumen de malla vs analítico (cuarto)', f"{err:.1e}", '0', '1e-3', err < 1e-3, '[VERIFICADO]')
    rho_inf, al = cel.rho_inf()
    K0 = cel.resolver([0.05], rigida=True)['K'][0].real
    fv = 1 / (2 * np.pi * rho_inf * K0)
    fila('G [info] alpha_inf (rígida, flujo potencial)', f"{al:.3f}", '(info)', '', True, '[VERIFICADO]')
    fila('G f_v = 1/(2 pi rho_inf K_r0) [Hz]', f"{fv:.1f}", '76 +-3%', '3 %', abs(fv / 76 - 1) < 0.03, '[PAPER]')
    f = np.arange(480.0, 681.0, 20.0)
    s = cel.resolver(f, N=6)
    aK = np.abs(s['K']); i = int(np.argmin(aK))
    fa = f[i]
    re = s['rho'].real
    fg = next((f[j] - re[j] * (f[j + 1] - f[j]) / (re[j + 1] - re[j]) for j in range(i, len(f) - 1) if re[j] < 0 <= re[j + 1]), None)
    fila('G f_a [Hz] (mínimo de |K|, paso 20 Hz)', f"{fa:.0f}", '317.5 +-3%', '3 %', abs(fa / 317.5 - 1) < 0.03, '[PAPER]')
    fila('G f_g [Hz] (Re rho cruza 0)', f"{fg:.0f}" if fg else 'n/d', '385.5 +-3%', '3 %', bool(fg) and abs(fg / 385.5 - 1) < 0.03, '[PAPER]')
    fila('G identidad de energía (max)', f"{s['err_energia'].max():.1e}", '0', '1e-8', s['err_energia'].max() < 1e-8, '[VERIFICADO]')
    return filas


if __name__ == '__main__':
    if '--malla' in sys.argv:
        t0 = time.time()
        hp = float(os.environ.get('H_PARED_MM', '0.12')) * MM
        i = malla_cuarto(os.environ.get('MSH', 'celda3d.msh'), h_pared=hp)
        print(i, f"{time.time()-t0:.1f} s")
    if '--test' in sys.argv:
        fl = puerta_G(os.environ.get('PERMEO_TMP', '.'))
        print("| Puerta G | valor | referencia | tol | res | etiqueta |")
        for x in fl:
            print(f"| {x[0]:<70} | {x[1]:>12} | {x[2]:>26} | {x[3]:>6} | {'PASS' if x[4] else 'FAIL'} | {x[5]} |")
        sys.exit(0 if all(x[4] for x in fl) else 1)
