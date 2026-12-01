# P7, Diseño A: canal 2D axisimétrico de N celdas JFM con las películas RESUELTAS (sin homogeneizar), con un tramo de aire delante.
# Convención e^{+j w t}. Integrales con 2 pi r dr dz, como en permeo_celda.py.
#
# Geometría (z hacia el material; la onda viaja en +z):
#   aire   {0 <= r <= r0, -L <= z <= 0}: entrada (pistón, v = (0, 1) [m/s]) en z = -L; r = r0 deslizante (v_r = 0; plano de simetría del
#          arreglo de canales); eje v_r = 0. Cara z = 0: película 0 en r <= rc, cara del anillo (pared) en rc <= r <= rc+w, interfaz abierta
#          con la celda 1 en rc+w <= r <= r0.
#   celdas j = 1..N: la celda de permeo_geometria.tubo_coaxial trasladada a z in [(j-1) t0, j t0]. Película k en z = k t0 (k = 0..N-1):
#          es la pelicula_inf de la celda k+1 y la pelicula_sup de la celda k. Fondo rígido en z = N t0 (decisión E2 del usuario).
#   Cada cuerpo (aire y celdas) es una malla aparte; las celdas son copias de UNA malla (la periodicidad z de gmsh garantiza nodos iguales
#   arriba y abajo) y el aire se mallea con los nodos de la cara z = 0 de la celda impuestos. Las interfaces se unen con una matriz de
#   restricción T (mismo respaldo que permeo_celda._restricciones): v y p continuos en las zonas abiertas; en las películas v = phi_n N en
#   los dos lados y p independiente a cada lado (el salto de presión es lo que mueve la película).
#
# Ecuaciones (fluido en todo el dominio, Stokes oscilatorio compresible adiabático; test conjugado):
#   eta int 2D(v):D(conj w) + j w rho0 int v.conj(w) - int p div(conj w) - int conj(q) div v - j w beta int p conj(q) = 0,  beta = 1/(gamma P0)
#   (σ = -p I + 2 eta D(v), sin el término -(2/3) eta div v I: es O(eta w/(rho0 c^2)) ~ 1e-6 en la banda; se documenta.)
#   Superposición modal como en la celda, con N películas: x = x_0 + sum_{k,n} s_{kn} x_{kn}, x_0 = pistón con todas las películas quietas,
#   x_{kn} = sin pistón, v = phi_n N en la película k. Con Z = X^H A X (A completa, X con el levantamiento):
#   sum_{k'n'} [ Z_{kn,k'n'} + delta Pi_n ] s_{k'n'} = -Z_{kn,0},  Pi_n = j w m_s Gamma_p (1 - omega_n^2/w^2) (+ (eta_p/w) S si eta_p != 0).
#   (Z = X^H A X es exacto: el residuo A x_m es nulo en todos los gdl libres y ligados; solo queda la fuerza sobre la película.)
# Salida: Z_in = <p>/<v_z> en z = -L (los modos de orden superior del tubo deslizante tienen <p> = 0), R_in = (Z_in - rho0 c)/(Z_in + rho0 c),
#   A = 1 - |R_in|^2 (invariante en el aire sin pérdidas), R en la cara z = 0: R = R_in e^{2 j k L}, Zs = rho0 c (1 + R)/(1 - R).
#
# Uso (Python del entorno de regresión):
#   python canal_resuelto.py --caso A2 --salida corridas/A2                 (casos de PLAN_P7.md §3.1; ver CASOS)
#   python canal_resuelto.py --caso A2 --salida corridas/prueba --N 1 --freqs 100:1000:5 --prueba_malla
# Reanudable: el CSV se escribe fila a fila; al relanzar se saltan las frecuencias ya hechas.
import os
import sys
import csv
import json
import math
import time
import argparse
from dataclasses import replace
import numpy as np
import scipy.sparse as sp

AQUI = os.path.dirname(os.path.abspath(__file__))
T5 = os.path.abspath(os.path.join(AQUI, '..', '..'))
sys.path.insert(0, T5)

from mpi4py import MPI
from petsc4py import PETSc
PETSc.Options()["mat_mumps_icntl_14"] = 100
import gmsh
from dolfinx import fem
from dolfinx.fem import petsc as fem_petsc
from dolfinx.io import gmsh as gmshio
import ufl

import permeo_geometria as pg
import permeo_modos_pelicula as pm
import permeo_efectivo as pe
import biot_coeficientes as bc

AIRE = bc.AIRE
TAG = pg.GRUPOS                                   # celda: fluido 1, pared 2, pelicula_inf 3, pelicula_sup 4, periodica_inf 5, periodica_sup 6, eje 7
TAG_AIRE = dict(fluido=1, pared=2, pelicula=3, interfaz=5, eje=7, lateral=8, entrada=9)

# Casos de PLAN_P7.md §3.1 (frecuencias: 100 entre 100 y 1000 Hz + zoom de 0.5 Hz; A4 50 f). 'cache' = carpeta de campana a copiar.
CASOS = {
    # A2: zoom del plan (330–400) + 292–329.5 Hz por la regla de la banda del pico (comparar_p7.banda_pico; f_g = 327.27 Hz)
    'A2': dict(escala=0.1, pelicula='elastomero_20um', T=0.01, N=5, malla=1.0, cierre='pelicula', freqs='100:1000:100,330:400:0.5,292:329.5:0.5', cache='M6'),
    'A4': dict(escala=0.1, pelicula='elastomero_20um', T=0.01, N=5, malla=0.5, cierre='pelicula', freqs='100:1000:50', cache='M6'),
    # A1: zoom por la regla de la banda del pico (f_g = 545.45 Hz en la rejilla gruesa -> 510–580.5 Hz), en lugar de 560–700 Hz del plan
    'A1': dict(escala=0.05, pelicula='elastomero_10um', T=0.0, N=10, malla=1.0, cierre='pelicula', freqs='100:1000:100,510:580.5:0.5', cache='M9'),
    'V0_N10': dict(escala=0.05, pelicula='elastomero_10um', T=0.0, N=10, malla=1.0, cierre='rigido', freqs='100:1000:100', cache='M9'),
    'V0_N20': dict(escala=0.05, pelicula='elastomero_10um', T=0.0, N=20, malla=1.0, cierre='rigido', freqs='100:1000:100', cache='M9'),
    # control (ii) (decisión E3): celda abierta (sin película) y viscosidad x 1e-3 -> A ~ 0
    'C2_sinperdidas': dict(escala=0.05, pelicula='elastomero_10um', T=0.0, N=10, malla=1.0, cierre='abierto', freqs='100:1000:10', cache='M9', eta_factor=1e-3),
}
L_AIRE = 5e-3          # [m] tramo de aire delante de la cara (PLAN_P7.md §3.1)
N_MODOS = 8            # modos por película (los de las tablas de celda: N8 en las claves de campana/M6 y M9)


def leer_freqs(spec):
    """'a:b:n' = np.linspace(a, b, n) si n es entero; 'a:b:d' con d no entero = paso d (incluye b). Varias partes separadas por coma; se
    unen, se ordenan y se quitan las repetidas."""
    fs = []
    for parte in spec.split(','):
        a, b, c = parte.split(':')
        a, b = float(a), float(b)
        if float(c).is_integer() and '.' not in c:
            fs.append(np.linspace(a, b, int(c)))
        else:
            d = float(c)
            fs.append(a + d * np.arange(int(round((b - a) / d)) + 1))
    f = np.concatenate(fs)
    f = np.unique(np.round(f, 9))
    return f


# ------------------------------------------------------------------ mallas
def malla_celda(escala, cierre, factor_malla, ruta):
    """Celda JFM (permeo_geometria.jfm_tubos_coaxiales) en ruta; devuelve el dict info."""
    return pg.jfm_tubos_coaxiales(escala=escala, cierre=cierre, factor_malla=factor_malla, ruta_msh=ruta)


def _nodos_cara_inferior(ruta_celda, rc, rw, tol):
    """r de los nodos de la celda en z = 0 fuera del anillo (r <= rc o r >= rc+w), ordenados."""
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.open(ruta_celda)
    _, xyz, _ = gmsh.model.mesh.getNodes()
    gmsh.finalize()
    xyz = xyz.reshape(-1, 3)
    sel = (np.abs(xyz[:, 1]) < tol) & ((xyz[:, 0] <= rc + tol) | (xyz[:, 0] >= rw - tol))
    return np.unique(np.round(xyz[sel, 0], 14))


def malla_aire(info, L, factor_malla, ruta):
    """Tramo de aire {0<=r<=r0, -L<=z<=0} con los nodos de la cara z = 0 iguales a los de la cara inferior de la celda (segmentos de un
    elemento), para unir las mallas nodo a nodo. Tamaño: delta_v(1000 Hz)/2 x factor junto a la cara, creciendo hasta r0/4."""
    s = info['escala']
    r0, rc, w = 23e-3 * s, info['R_pelicula'], 3e-3 * s
    rw = rc + w
    tol = 1e-9 * r0
    rn = _nodos_cara_inferior(info['archivo'], rc, rw, tol)
    assert abs(rn[0]) < tol and abs(rn[-1] - r0) < tol and np.any(np.abs(rn - rc) < tol) and np.any(np.abs(rn - rw) < tol), "cara z = 0 incompleta"
    h_w = pg.espesor_viscoso(1000.0) / 2 * factor_malla
    h_far = max(r0 / 4, h_w)
    cierre = info['cierre']
    g_pel = {'pelicula': 'pelicula', 'rigido': 'pared', 'abierto': 'interfaz'}[cierre]
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add('aire')
    geo = gmsh.model.geo
    # contorno antihorario: (0,-L) -> (r0,-L) -> (r0,0) -> nodos de la cara de r0 a 0 -> (0,0) -> (0,-L)
    P = [geo.addPoint(0, -L, 0, h_far), geo.addPoint(r0, -L, 0, h_far)]
    cara = rn[::-1]                                      # de r0 a 0
    P += [geo.addPoint(r, 0, 0, h_w) for r in cara]
    lin, grp, transf = [], [], []
    lin.append(geo.addLine(P[0], P[1])); grp.append('entrada'); transf.append(False)
    lin.append(geo.addLine(P[1], P[2])); grp.append('lateral'); transf.append(False)
    for i in range(len(cara) - 1):
        ra, rb = cara[i], cara[i + 1]
        rm = 0.5 * (ra + rb)
        if rm > rw:
            g, t = 'interfaz', True
        elif rm > rc:
            g, t = 'pared', False                         # cara del anillo: un solo tramo (rc+w -> rc), lo mallea el campo de tamaño
        else:
            g, t = g_pel, True
        lin.append(geo.addLine(P[2 + i], P[3 + i])); grp.append(g); transf.append(t)
    lin.append(geo.addLine(P[-1], P[0])); grp.append('eje'); transf.append(False)
    lazo = geo.addCurveLoop(lin)
    sup = geo.addPlaneSurface([lazo])
    geo.synchronize()
    for l_, t in zip(lin, transf):
        if t:
            gmsh.model.mesh.setTransfiniteCurve(l_, 2)
    gmsh.model.addPhysicalGroup(2, [sup], TAG_AIRE['fluido'], 'fluido')
    por = {}
    for l_, g in zip(lin, grp):
        por.setdefault(g, []).append(l_)
    for g, ls in por.items():
        gmsh.model.addPhysicalGroup(1, ls, TAG_AIRE[g], g)
    fld = gmsh.model.mesh.field
    cerca = [l_ for l_, g in zip(lin, grp) if g in ('pared', 'pelicula', 'interfaz')]
    fd = fld.add("Distance"); fld.setNumbers(fd, "CurvesList", cerca); fld.setNumber(fd, "Sampling", 400)
    ft = fld.add("Threshold"); fld.setNumber(ft, "InField", fd)
    fld.setNumber(ft, "SizeMin", h_w); fld.setNumber(ft, "SizeMax", h_far)
    fld.setNumber(ft, "DistMin", 0.0); fld.setNumber(ft, "DistMax", (h_far - h_w) / 0.25)
    fld.setAsBackgroundMesh(ft)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.model.mesh.generate(2)
    gmsh.write(ruta)
    n_nodos = len(gmsh.model.mesh.getNodes()[0])
    gmsh.finalize()
    return dict(archivo=ruta, L=L, r0=r0, rc=rc, rw=rw, h_w=h_w, h_far=h_far, n_nodos=n_nodos, n_cara=len(rn))


# ------------------------------------------------------------------ ensamblaje de un cuerpo (mismas formas que permeo_celda._ensamblar)
def _a_scipy(Apet):
    ia, ja, va = Apet.getValuesCSR()
    return sp.csr_matrix((va, ja, ia), shape=Apet.getSize())


class Cuerpo:
    """Malla (r, z) leída con dolfinx; matrices independientes de w: K (viscosa), M (masa), B (presión-divergencia), Mp (masa de presión)."""

    def __init__(self, ruta):
        md = gmshio.read_from_msh(ruta, MPI.COMM_SELF, 0, gdim=2)
        self.mesh, self.ft = md.mesh, md.facet_tags
        self.mesh.topology.create_connectivity(1, 2)
        V = fem.functionspace(self.mesh, ("Lagrange", 2, (2,)))
        Q = fem.functionspace(self.mesh, ("Lagrange", 1))
        self.V, self.Q = V, Q
        self.nV = V.dofmap.index_map.size_local * V.dofmap.index_map_bs
        self.nQ = Q.dofmap.index_map.size_local
        self.n = self.nV + self.nQ
        self.xV = V.tabulate_dof_coordinates()
        self.xQ = Q.tabulate_dof_coordinates()
        x = ufl.SpatialCoordinate(self.mesh)
        r = x[0]
        wgt = 2 * math.pi * r
        v, w = ufl.TrialFunction(V), ufl.TestFunction(V)
        p, q = ufl.TrialFunction(Q), ufl.TestFunction(Q)

        def visc(a, b):
            return 2 * (ufl.inner(a[0].dx(0), b[0].dx(0)) + ufl.inner(a[1].dx(1), b[1].dx(1)) + ufl.inner(a[0] / r, b[0] / r)
                        + 2 * ufl.inner(0.5 * (a[0].dx(1) + a[1].dx(0)), 0.5 * (b[0].dx(1) + b[1].dx(0))))

        def div(a):
            return a[0].dx(0) + a[0] / r + a[1].dx(1)
        forms = {'K': visc(v, w) * wgt * ufl.dx, 'M': ufl.inner(v, w) * wgt * ufl.dx,
                 'Bvp': -ufl.inner(p, div(w)) * wgt * ufl.dx, 'Bqv': -ufl.inner(div(v), q) * wgt * ufl.dx,
                 'Mp': ufl.inner(p, q) * wgt * ufl.dx}
        m = {}
        for k, f in forms.items():
            A = fem_petsc.assemble_matrix(fem.form(f)); A.assemble()
            m[k] = _a_scipy(A); A.destroy()
        zQ = sp.csr_matrix((self.nQ, self.nQ))
        self.K = sp.bmat([[m['K'], None], [None, zQ]], format='csr')
        self.M = sp.bmat([[m['M'], None], [None, zQ]], format='csr')
        self.B = sp.bmat([[None, m['Bvp']], [m['Bqv'], None]], format='csr')
        self.Mp = sp.bmat([[sp.csr_matrix((self.nV, self.nV)), None], [None, m['Mp']]], format='csr')
        self.Omega = float(fem.assemble_scalar(fem.form(1.0 * wgt * ufl.dx)).real)
        self._wgt, self._q = wgt, q

    def nodos(self, space, tag):
        f = self.ft.find(tag)
        return np.asarray(fem.locate_dofs_topological(space, 1, f), dtype=np.int64) if len(f) else np.array([], dtype=np.int64)

    def vector_borde_q(self, tag):
        """int_borde q 2 pi r ds (vector sobre los gdl de presión, en la numeración del cuerpo)."""
        ds = ufl.Measure("ds", domain=self.mesh, subdomain_data=self.ft)
        b = fem_petsc.assemble_vector(fem.form(ufl.inner(1.0, self._q) * self._wgt * ds(tag)))
        out = np.zeros(self.n)
        out[self.nV:] = np.asarray(b.array).real
        return out

    def area_borde(self, tag):
        ds = ufl.Measure("ds", domain=self.mesh, subdomain_data=self.ft)
        return float(fem.assemble_scalar(fem.form(self._wgt * ds(tag))).real)


# ------------------------------------------------------------------ canal: cuerpos, uniones y restricciones
class Canal:
    def __init__(self, escala, pel, N, cierre='pelicula', factor_malla=1.0, L=L_AIRE, eta_factor=1.0, carpeta='.', n_modos=N_MODOS,
                 ruta_celda=None, verbose=True):
        t0 = time.time()
        self.N, self.cierre, self.L = N, cierre, L
        self.eta = AIRE['eta_aire'] * eta_factor
        self.rho0 = AIRE['rho0']
        self.beta = pe.beta_adiabatica()
        self.c0 = bc.c0_aire(AIRE)
        os.makedirs(carpeta, exist_ok=True)
        ruta_celda = ruta_celda or os.path.join(carpeta, f"malla_celda_{cierre}_e{escala:g}_m{factor_malla:g}.msh")
        self.info = malla_celda(escala, cierre, factor_malla, ruta_celda)
        self.info_aire = malla_aire(self.info, L, factor_malla, os.path.join(carpeta, f"malla_aire_{cierre}_e{escala:g}_m{factor_malla:g}.msh"))
        self.t0 = self.info['l_celda']
        self.aire = Cuerpo(self.info_aire['archivo'])
        self.celda = Cuerpo(self.info['archivo'])
        # numeración global: [aire | celda 1 | ... | celda N], cada cuerpo [v (2 por nodo) | p]
        self.off = [0] + [self.aire.n + j * self.celda.n for j in range(N)]
        self.n = self.aire.n + N * self.celda.n
        self.K = sp.block_diag([self.aire.K] + [self.celda.K] * N, format='csr')
        self.M = sp.block_diag([self.aire.M] + [self.celda.M] * N, format='csr')
        self.B = sp.block_diag([self.aire.B] + [self.celda.B] * N, format='csr')
        self.Mp = sp.block_diag([self.aire.Mp] + [self.celda.Mp] * N, format='csr')
        self.pel = None
        self.n_modos = 0
        if cierre == 'pelicula':
            self.pel = replace(pel, t=pel.t * self.info.get('factor_t', 1.0))
            self.n_modos = n_modos
        self._restricciones()
        self.bp_in = np.zeros(self.n)
        self.bp_in[:self.aire.n] = self.aire.vector_borde_q(TAG_AIRE['entrada'])
        self.area_in = self.aire.area_borde(TAG_AIRE['entrada'])
        self.Kr = (self.TT @ self.K @ self.T).tocsr()
        self.Mr = (self.TT @ self.M @ self.T).tocsr()
        self.Br = (self.TT @ self.B @ self.T).tocsr()
        self.Mpr = (self.TT @ self.Mp @ self.T).tocsr()
        self.t_preparar = time.time() - t0
        if verbose:
            print(f"[canal] N = {N}, cierre = {cierre}, escala = {escala:g}, malla = {factor_malla:g}, t0 = {self.t0*1e3:.4g} mm, L = {L*1e3:g} mm, "
                  f"r0 = {self.info_aire['r0']*1e3:.4g} mm, phi = {self.info['phi']:.4f}", flush=True)
            print(f"[canal] gdl: aire {self.aire.n} (v {self.aire.nV}, p {self.aire.nQ}), celda {self.celda.n} (v {self.celda.nV}, p {self.celda.nQ}); "
                  f"total {self.n}, reducidos {self.T.shape[1]}; uniones {self.n_uniones}; Dirichlet {int(self.isD.sum())}; "
                  f"películas {self.n_pel} x {self.n_modos} modos; preparación {self.t_preparar:.1f} s", flush=True)

    def _restricciones(self):
        a, c, N = self.aire, self.celda, self.N
        isD = np.zeros(self.n, dtype=bool)
        self.g_in = np.zeros(self.n, dtype=complex)                 # levantamiento del pistón
        # nodos de película: lista por película k (índices globales de nodos V con su r); k = 0..N-1
        self.pel_nodos = [[] for _ in range(N)]

        def dir_v(off, nodos, comps=(0, 1)):
            for comp in comps:
                isD[off + 2 * nodos + comp] = True
        # aire
        ent = a.nodos(a.V, TAG_AIRE['entrada'])
        dir_v(0, ent)
        self.g_in[2 * ent + 1] = 1.0
        dir_v(0, a.nodos(a.V, TAG_AIRE['lateral']), (0,))
        dir_v(0, a.nodos(a.V, TAG_AIRE['eje']), (0,))
        dir_v(0, a.nodos(a.V, TAG_AIRE['pared']))
        pa_ = a.nodos(a.V, TAG_AIRE['pelicula'])
        dir_v(0, pa_)
        if len(pa_):
            self.pel_nodos[0].append((0 + 2 * pa_ + 1, a.xV[pa_, 0]))
        # celdas
        for j in range(N):
            o = self.off[1 + j]
            dir_v(o, c.nodos(c.V, TAG['pared']))
            dir_v(o, c.nodos(c.V, TAG['eje']), (0,))
            pinf, psup = c.nodos(c.V, TAG['pelicula_inf']), c.nodos(c.V, TAG['pelicula_sup'])
            dir_v(o, pinf); dir_v(o, psup)
            if len(pinf):
                self.pel_nodos[j].append((o + 2 * pinf + 1, c.xV[pinf, 0]))
            if len(psup) and j + 1 < N:
                self.pel_nodos[j + 1].append((o + 2 * psup + 1, c.xV[psup, 0]))
            if j == N - 1:                                           # fondo rígido: la cara abierta superior de la última celda es pared
                dir_v(o, c.nodos(c.V, TAG['periodica_sup']))
        # uniones (esclavo = cuerpo de arriba, maestro = cuerpo de abajo), emparejadas por r
        pares = []

        def emparejar(cab, tag_ab, off_ab, carr, tag_arr, off_arr):
            for space_ab, space_arr, bs, sh_ab, sh_arr in ((cab.V, carr.V, 2, 0, 0), (cab.Q, carr.Q, 1, cab.nV, carr.nV)):
                nm, ns = cab.nodos(space_ab, tag_ab), carr.nodos(space_arr, tag_arr)
                Xm, Xs = space_ab.tabulate_dof_coordinates(), space_arr.tabulate_dof_coordinates()
                om, os_ = nm[np.argsort(Xm[nm, 0], kind='stable')], ns[np.argsort(Xs[ns, 0], kind='stable')]
                assert len(om) == len(os_), f"unión: {len(om)} nodos abajo y {len(os_)} arriba"
                assert np.max(np.abs(Xm[om, 0] - Xs[os_, 0])) < 1e-9 * self.t0, "unión: r no emparejadas"
                for comp in range(bs):
                    for m_, s_ in zip(om, os_):
                        pares.append((off_arr + sh_arr + bs * s_ + comp, off_ab + sh_ab + bs * m_ + comp))
        emparejar(a, TAG_AIRE['interfaz'], 0, c, TAG['periodica_inf'], self.off[1])
        for j in range(N - 1):
            emparejar(c, TAG['periodica_sup'], self.off[1 + j], c, TAG['periodica_inf'], self.off[2 + j])
        # en la unión, Dirichlet si lo es en cualquiera de los dos lados (valor 0: los extremos son pared, eje o borde de película)
        if pares:
            P = np.array(pares, dtype=np.int64)
            dd = isD[P[:, 0]] | isD[P[:, 1]]
            assert not np.any(self.g_in[P[dd, 0]] != 0) and not np.any(self.g_in[P[dd, 1]] != 0)
            isD[P[dd, 0]] = True; isD[P[dd, 1]] = True
            P = P[~dd]
            slaves, masters = P[:, 0], P[:, 1]
        else:
            slaves = masters = np.array([], dtype=np.int64)
        # cadenas de maestros (no debería haber: cada cuerpo es esclavo solo de su vecino de abajo)
        es_esclavo = np.zeros(self.n, dtype=bool); es_esclavo[slaves] = True
        assert not np.any(es_esclavo[masters]), "unión: maestro que también es esclavo"
        self.isD = isD
        libres = np.where(~isD & ~es_esclavo)[0]
        red = -np.ones(self.n, dtype=np.int64); red[libres] = np.arange(len(libres))
        rows = np.concatenate([libres, slaves]); cols = np.concatenate([red[libres], red[masters]])
        self.T = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(self.n, len(libres)))
        self.TT = self.T.T.tocsr()
        self.n_uniones = len(slaves)
        self.n_pel = sum(1 for k in range(N) if self.pel_nodos[k]) if self.cierre == 'pelicula' else 0

    # --------------------------------------------------------------- modos de película
    def _modos(self):
        pel, Rp, Nm = self.pel, self.info['R_pelicula'], self.n_modos
        if pel.T != 0.0:
            modn = pm.modos_numericos(pel, Rp, Nm, nel=300)
            om_n, phi = modn.omega[:Nm], (lambda n, r: modn.phi(n, r))
        else:
            modn = None
            om_n, phi, _ = pm.modos_disco_analitico(pel, Rp, Nm)
        ms, Gam = pel.m_s, self.info['Gamma_p']
        Sb = None
        if pel.eta_p:
            Sb = (modn.rigidez_flexion[:Nm, :Nm] * (Gam / modn.Gamma_p)) if modn is not None else np.diag(ms * Gam * om_n**2)
        G = []                                                      # levantamientos, orden (película k, modo n)
        for k in range(self.N):
            for n in range(Nm):
                g = np.zeros(self.n, dtype=complex)
                for idx, rr in self.pel_nodos[k]:
                    g[idx] = phi(n, rr)
                G.append(g)
        return om_n, G, ms, Gam, Sb

    # --------------------------------------------------------------- resolución
    def resolver(self, freqs, al_terminar=None, verbose=True):
        """Para cada f: Z_in, R_in, A, R y Zs en la cara. al_terminar(fila) se llama tras cada frecuencia (para escribir el CSV)."""
        modal = self.cierre == 'pelicula' and self.n_modos > 0
        if modal:
            om_n, Gn, ms, Gam, Sb = self._modos()
        else:
            om_n, Gn, ms, Gam, Sb = np.array([]), [], 0.0, 0.0, None
        nm = len(Gn)
        Gmat = np.column_stack([self.g_in] + Gn)                    # (n, 1 + nm)
        filas = []
        for i, f in enumerate(np.atleast_1d(freqs)):
            t_f = time.time()
            w = 2 * np.pi * f
            Ared = (self.eta * self.Kr + 1j * w * self.rho0 * self.Mr + self.Br - 1j * w * self.beta * self.Mpr).tocsr()
            A = (self.eta * self.K + 1j * w * self.rho0 * self.M + self.B - 1j * w * self.beta * self.Mp).tocsr()
            Mat = PETSc.Mat().createAIJ(size=Ared.shape, csr=(Ared.indptr.astype(PETSc.IntType), Ared.indices.astype(PETSc.IntType),
                                                               Ared.data.astype(PETSc.ScalarType)))
            ksp = PETSc.KSP().create(MPI.COMM_SELF)
            ksp.setOperators(Mat); ksp.setType('preonly'); ksp.getPC().setType('lu'); ksp.getPC().setFactorSolverType('mumps')
            ksp.setUp()
            AG = A @ Gmat
            RHS = -(self.TT @ AG)
            Y = np.zeros(RHS.shape, dtype=complex)
            b = Mat.createVecRight(); xr = Mat.createVecLeft()
            for kcol in range(RHS.shape[1]):                        # una factorización, 1 + N·N_modos sustituciones
                b.setArray(RHS[:, kcol])
                ksp.solve(b, xr)
                Y[:, kcol] = xr.getArray()
            b.destroy(); xr.destroy(); ksp.destroy(); Mat.destroy()
            X = self.T @ Y + Gmat
            # residuo relativo del sistema reducido (control del solver)
            res = np.linalg.norm(self.TT @ (A @ X[:, 0])) / max(np.linalg.norm(RHS[:, 0]), 1e-300)
            if modal:
                Z = X.conj().T @ (A @ X)
                Pi = 1j * w * ms * Gam * (1 - (om_n / w)**2)
                bloque = np.diag(Pi) if Sb is None else (np.diag(Pi) + (self.pel.eta_p / w) * Sb)
                Zp = np.kron(np.eye(self.N), bloque)
                s = np.linalg.solve(Z[1:, 1:] + Zp, -Z[1:, 0])
                x = X[:, 0] + X[:, 1:] @ s
                smax = float(np.max(np.abs(s)))
                Dp = float(np.real((self.pel.eta_p / w) * sum(s[k*len(om_n):(k+1)*len(om_n)].conj() @ (Sb @ s[k*len(om_n):(k+1)*len(om_n)])
                                                           for k in range(self.N)))) if Sb is not None else 0.0
            else:
                x = X[:, 0]
                smax, Dp = 0.0, 0.0
            p_in = (self.bp_in @ x) / self.area_in                  # <p> en la entrada; <v_z> = 1
            Zc = self.rho0 * self.c0
            Z_in = p_in
            R_in = (Z_in - Zc) / (Z_in + Zc)
            k = w / self.c0
            R = R_in * np.exp(2j * k * self.L)
            Zs = Zc * (1 + R) / (1 - R)
            # balance de energía: Re(<p> area) (potencia del pistón x 2) = eta x^H K x (disipación viscosa x 2) + pérdida de película
            # con la reacción consistente del pistón F = g_in^H A x (= int (p - 2 eta dv_z/dz) dA en el límite): Re(F) = eta x^H K x + Dp es una
            # identidad exacta del sistema discreto (el resto de x^H A x es imaginario); A_reaccion es A con Z_in = F/area.
            F = complex(self.g_in.conj() @ (A @ x))
            E_v = float(np.real(self.eta * (x.conj() @ (self.K @ x))))
            err_en = abs(F.real - E_v - Dp) / max(abs(F), 1e-300)
            Zr = F / self.area_in
            A_reac = 1 - abs((Zr - self.rho0 * self.c0) / (Zr + self.rho0 * self.c0))**2
            fila = {'f [Hz]': f, 'A_res [-]': 1 - abs(R_in)**2, 'R_Re [-]': R.real, 'R_Im [-]': R.imag, 'Zs_Re [Pa.s/m]': Zs.real,
                    'Zs_Im [Pa.s/m]': Zs.imag, 's_max [-]': smax, 'residuo [-]': res, 'err_energia [-]': err_en, 'A_reaccion [-]': A_reac, 't [s]': time.time() - t_f}
            filas.append(fila)
            if al_terminar:
                al_terminar(fila)
            if verbose and (i == 0 or (i + 1) % 10 == 0):
                print(f"   [{i+1}/{len(freqs)}] f = {f:8.2f} Hz  A = {fila['A_res [-]']:.6f}  residuo = {res:.1e}  err_energia = {err_en:.1e}  ({fila['t [s]']:.2f} s)", flush=True)
        return filas


# ------------------------------------------------------------------ programa
COLS = ['f [Hz]', 'A_res [-]', 'R_Re [-]', 'R_Im [-]', 'Zs_Re [Pa.s/m]', 'Zs_Im [Pa.s/m]', 's_max [-]', 'residuo [-]', 'err_energia [-]', 'A_reaccion [-]', 't [s]']


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--caso', required=True, choices=sorted(CASOS))
    ap.add_argument('--salida', required=True, help='carpeta de la corrida (p7/corridas/<caso>)')
    ap.add_argument('--N', type=int, help='número de celdas (sobrescribe el del caso)')
    ap.add_argument('--freqs', help="frecuencias 'a:b:n' o 'a:b:paso', separadas por coma (sobrescribe las del caso)")
    ap.add_argument('--prueba_malla', action='store_true', help='solo mallas y gdl, sin resolver')
    args = ap.parse_args()
    cfg = dict(CASOS[args.caso])
    if args.N:
        cfg['N'] = args.N
    if args.freqs:
        cfg['freqs'] = args.freqs
    cfg['L_aire'] = L_AIRE
    cfg['n_modos'] = N_MODOS
    os.makedirs(args.salida, exist_ok=True)
    pel = replace(pe.PELICULAS[cfg['pelicula']], T=cfg['T'])
    t_ini = time.time()
    print(f"# canal_resuelto.py caso {args.caso}: {json.dumps(cfg)}", flush=True)
    can = Canal(cfg['escala'], pel, cfg['N'], cfg['cierre'], cfg['malla'], L_AIRE, cfg.get('eta_factor', 1.0), args.salida)
    meta = dict(caso=args.caso, cfg=cfg, gdl_total=can.n, gdl_reducidos=int(can.T.shape[1]), gdl_aire=can.aire.n, gdl_celda=can.celda.n,
                uniones=can.n_uniones, peliculas=can.n_pel, phi=can.info['phi'], t0=can.t0, r0=can.info_aire['r0'],
                Omega_celda_malla=can.celda.Omega, Omega_f_geometria=can.info['Omega_f'], t_preparar_s=can.t_preparar)
    if args.prueba_malla:
        meta['t_total_s'] = time.time() - t_ini
        with open(os.path.join(args.salida, 'meta_malla.json'), 'w') as fh:
            json.dump(meta, fh, indent=1)
        print(f"[prueba_malla] Omega celda (malla) = {can.celda.Omega:.6e} m^3, geometría = {can.info['Omega_f']:.6e} m^3; "
              f"total {meta['t_total_s']:.1f} s", flush=True)
        return
    freqs = leer_freqs(cfg['freqs'])
    ruta_csv = os.path.join(args.salida, f"canal_{args.caso}_N{cfg['N']}.csv")
    hechas = set()
    if os.path.exists(ruta_csv):
        with open(ruta_csv) as fh:
            for r_ in csv.DictReader(fh):
                hechas.add(float(r_['f [Hz]']))
    hechas_a = np.array(sorted(hechas))
    # el CSV guarda f con 9 cifras significativas: se compara con tolerancia (antes se comparaba round(f, 9) y se repetían f no enteras)
    faltan = np.array([f for f in freqs if not (len(hechas_a) and np.isclose(hechas_a, f, rtol=0, atol=1e-6).any())])
    print(f"[canal] {len(freqs)} frecuencias, {len(hechas)} ya hechas, {len(faltan)} por calcular -> {ruta_csv}", flush=True)
    nuevo = not os.path.exists(ruta_csv)
    fh = open(ruta_csv, 'a', newline='')
    wr = csv.DictWriter(fh, fieldnames=COLS)
    if nuevo:
        wr.writeheader()

    def escribir(fila):
        wr.writerow({k: (f"{v:.12e}" if k != 'f [Hz]' else f"{v:.9g}") for k, v in fila.items()})
        fh.flush()
    t_res = time.time()
    if len(faltan):
        can.resolver(faltan, escribir)
    fh.close()
    meta['t_resolver_s'] = time.time() - t_res
    meta['t_total_s'] = time.time() - t_ini
    meta['n_freqs_calculadas'] = int(len(faltan))
    with open(os.path.join(args.salida, f"meta_{args.caso}_N{cfg['N']}.json"), 'w') as fh:
        json.dump(meta, fh, indent=1)
    print(f"[canal] fin: resolver {meta['t_resolver_s']:.1f} s, total {meta['t_total_s']:.1f} s", flush=True)


if __name__ == '__main__':
    main()
