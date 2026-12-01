# Fase 2, Etapa D: solver FEniCSx de la celda permeo-elástica axisimétrica (Stokes oscilatorio P2-P1 + película por superposición modal).
# Convención e^{+j w t}. Forzante unitario G = -grad P = 1 [Pa/m] en z. Todas las integrales con 2 pi r dr dz (también la película).
#
# Forma débil [JFM2017 Ecs. 2.33-2.36] para toda w (test conjugado):
#   a(v,w) = eta int 2D(v):D(conj w) + j w rho0 int v.conj(w) + j w rho_p t int_Gp v_N conj(w_N) + (D/(j w)) int_Gp N(v_N, conj w_N) = G int conj(w_z)
# Superposición modal (evita elementos C1): v_N = sum_n s_n phi_n,  v = v_r + sum_n s_n v_n
#   v_r : Stokes con forzante G, v = 0 en pared y película (película quieta)
#   v_n : Stokes sin forzante, v = phi_n N en la película, v = 0 en la pared
#   sum_n [ Z_mn + delta_mn Pi_m ] s_n = G int conj(v_m,z) - a_f(v_r, v_m),   Z_mn = a_f(v_n, v_m),   Pi_m = j w m_s Gamma_p (1 - omega_m^2/w^2)
# (Pi_m sale de int N(phi_n,phi_m) = (m_s omega_n^2/D) Gamma_p delta_nm, Etapa A). Una factorización por frecuencia resuelve v_r y todos los v_n.
# Pérdida de la película (Pelicula.eta_p, por defecto 0): D = D0 (1 + j eta_p) en el término D/(j w) int N(v_N, conj w_N). Con e^{+j w t}:
#   D/(j w) = D0/(j w) + D0 eta_p / w  -> parte real positiva = disipación. Los modos en vacío (phi_n, omega_n) son los de D0 (reales);
#   la pérdida entra SOLO por D: en la base modal suma (eta_p/w) S_mn a la ecuación m, con S_mn = int D0 N(phi_m, phi_n) dGamma.
#   T = 0 (disco analítico): S = diag(m_s omega_n^2 Gamma_p) -> Pi_m = j w m_s Gamma_p (1 - omega_n^2 (1 + j eta_p)/w^2), es decir omega_n^2
#   complejo, EXACTO (D se factoriza en D lap^2 phi = m_s omega^2 phi: las formas no cambian). No es un amortiguamiento modal viscoso
#   (que sería 2 zeta_n w omega_n, proporcional a w): es histerético, independiente de w, como el eta_s de tarea_3.
#   T > 0 (modos numéricos): la tensión no tiene pérdida y S no es diagonal; se usa la matriz completa (exacta en la base de N modos).
#   Con eta_p = 0 no se agrega nada (mismas operaciones que antes). Potencia disipada en la película: Dp = s^H (eta_p/w) S s >= 0.
# Resultado: K(w) = <v_z>/G [m^2/(Pa.s)], rho(w) = 1/(j w K), permeabilidad intrínseca = eta K [m^2]; <.> = promedio sobre el fluido [JFM2017 Ecs. 2.44-2.49].
#
# Periodicidad: dolfinx_mpc NO está instalado -> RESPALDO documentado: eliminación de grados de libertad por coordenadas con una matriz de
# restricción T (A_red = T^T A T; T real, solo 0/1). Presión fijada en un nodo interior.
#
# Uso:  python permeo_celda.py --test      (necesita el entorno con dolfinx complejo)
import os
import sys
import time
import math
from dataclasses import replace
import numpy as np
import scipy.sparse as sp
from mpi4py import MPI
from petsc4py import PETSc
PETSc.Options()["mat_mumps_icntl_14"] = 100
from dolfinx import fem
from dolfinx.fem import petsc as fem_petsc
from dolfinx.io import gmsh as gmshio
import ufl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import permeo_modos_pelicula as pm
import permeo_geometria as pg
import permeo_analitico as pa
import biot_coeficientes as bc

ETA, RHO0 = bc.AIRE['eta_aire'], bc.AIRE['rho0']
TAG = pg.GRUPOS


def _a_scipy(Apet):
    ia, ja, va = Apet.getValuesCSR()
    return sp.csr_matrix((va, ja, ia), shape=Apet.getSize())


class CeldaPermeo:
    """Celda (r,z) mallada: ensambla UNA vez las matrices base y resuelve por frecuencia. Ver cabecera del archivo."""

    def __init__(self, info, pel: pm.Pelicula = None, eta=ETA, rho0=RHO0, verbose=True):
        self.info, self.eta, self.rho0 = info, eta, rho0
        self.verbose = verbose
        md = gmshio.read_from_msh(info['archivo'], MPI.COMM_SELF, 0, gdim=2)
        self.mesh, self.ft = md.mesh, md.facet_tags
        self.mesh.topology.create_connectivity(1, 2)
        V = fem.functionspace(self.mesh, ("Lagrange", 2, (2,)))
        Q = fem.functionspace(self.mesh, ("Lagrange", 1))
        self.V, self.Q = V, Q
        self.nV = V.dofmap.index_map.size_local * V.dofmap.index_map_bs
        self.nQ = Q.dofmap.index_map.size_local
        self.n = self.nV + self.nQ
        self.xV = V.tabulate_dof_coordinates()      # (nodos V, 3)
        self.xQ = Q.tabulate_dof_coordinates()
        self._ensamblar()
        self._restricciones()
        self.pel = None
        if pel is not None:
            self.pel = replace(pel, t=pel.t * info.get('factor_t', 1.0))   # ESCALA_T: el espesor solo se escala si ESCALA_T = 1
        if verbose:
            print(f"[celda] {info['tipo']} cierre={info['cierre']}  DOF: v {self.nV}, p {self.nQ}; reducidos {self.T.shape[1]}  phi={info['phi']:.4f}", flush=True)

    # --------------------------------------------------------------- ensamblaje base (independiente de w)
    def _ensamblar(self):
        V, Q = self.V, self.Q
        x = ufl.SpatialCoordinate(self.mesh)
        r = x[0]
        wgt = 2 * math.pi * r          # peso axisimétrico 2 pi r (dx es dr dz)
        v, w = ufl.TrialFunction(V), ufl.TestFunction(V)
        p, q = ufl.TrialFunction(Q), ufl.TestFunction(Q)

        def visc(a, b):     # 2 D(a):D(conj b): D_rr, D_zz, D_tt = v_r/r, D_rz  (el tensor es diagonal en theta)
            return 2 * (ufl.inner(a[0].dx(0), b[0].dx(0)) + ufl.inner(a[1].dx(1), b[1].dx(1)) + ufl.inner(a[0] / r, b[0] / r)
                        + 2 * ufl.inner(0.5 * (a[0].dx(1) + a[1].dx(0)), 0.5 * (b[0].dx(1) + b[1].dx(0))))

        def div(a):
            return a[0].dx(0) + a[0] / r + a[1].dx(1)
        forms = {'K': visc(v, w) * wgt * ufl.dx, 'M': ufl.inner(v, w) * wgt * ufl.dx,
                 'Bvp': -ufl.inner(p, div(w)) * wgt * ufl.dx, 'Bqv': -ufl.inner(div(v), q) * wgt * ufl.dx}
        mats = {}
        for k, f in forms.items():
            A = fem_petsc.assemble_matrix(fem.form(f))
            A.assemble()
            mats[k] = _a_scipy(A)
            A.destroy()
        zV, zQ = sp.csr_matrix((self.nV, self.nV)), sp.csr_matrix((self.nQ, self.nQ))
        self.K = sp.bmat([[mats['K'], None], [None, sp.csr_matrix((self.nQ, self.nQ))]], format='csr')
        self.M = sp.bmat([[mats['M'], None], [None, sp.csr_matrix((self.nQ, self.nQ))]], format='csr')
        self.B = sp.bmat([[None, mats['Bvp']], [mats['Bqv'], None]], format='csr')
        bz = fem_petsc.assemble_vector(fem.form(ufl.inner(1.0, w[1]) * wgt * ufl.dx))
        self.mz = np.concatenate([np.asarray(bz.array).real, np.zeros(self.nQ)])
        self.Omega_f = float(fem.assemble_scalar(fem.form(1.0 * wgt * ufl.dx)).real)
        self.mesh_vol_check = self.Omega_f

    # --------------------------------------------------------------- Dirichlet, periodicidad (matriz T) y presión fija
    def _nodos_tag(self, space, tag):
        f = self.ft.find(tag)
        return np.asarray(fem.locate_dofs_topological(space, 1, f), dtype=np.int64) if len(f) else np.array([], dtype=np.int64)

    def _restricciones(self):
        info = self.info
        self.dir_vals_idx = {}            # índice global -> 0
        wall = self._nodos_tag(self.V, TAG['pared'])
        axis = self._nodos_tag(self.V, TAG['eje'])
        film = np.union1d(self._nodos_tag(self.V, TAG['pelicula_inf']), self._nodos_tag(self.V, TAG['pelicula_sup']))
        self.film_nodes = film
        dir_idx = set()
        for nd in wall:
            dir_idx.update((2 * nd, 2 * nd + 1))
        for nd in film:
            dir_idx.update((2 * nd, 2 * nd + 1))
        for nd in axis:
            dir_idx.add(2 * nd)           # v_r = 0 en el eje (solo la componente radial)
        # periodicidad
        slaves, masters = [], []
        for space, off, bs in ((self.V, 0, 2), (self.Q, self.nV, 1)):
            nm, ns = self._nodos_tag(space, TAG['periodica_inf']), self._nodos_tag(space, TAG['periodica_sup'])
            if len(nm) == 0:
                continue
            X = space.tabulate_dof_coordinates()
            om, os_ = nm[np.argsort(X[nm, 0], kind='stable')], ns[np.argsort(X[ns, 0], kind='stable')]
            assert len(om) == len(os_), "periodicidad: distinto número de nodos maestro/esclavo"
            assert np.max(np.abs(X[om, 0] - X[os_, 0])) < 1e-9 * max(1.0, info['l_celda']), "periodicidad: coordenadas r no emparejadas"
            for c in range(bs):
                for a, b in zip(os_, om):
                    slaves.append(off + bs * a + c)
                    masters.append(off + bs * b + c)
        slaves, masters = np.array(slaves, dtype=np.int64), np.array(masters, dtype=np.int64)
        isD = np.zeros(self.n, dtype=bool)
        isD[list(dir_idx)] = True
        if len(slaves):
            assert np.all(isD[slaves] == isD[masters]), "periodicidad: condición de Dirichlet inconsistente entre nodos pareados"
            keep = ~isD[slaves]
            slaves, masters = slaves[keep], masters[keep]
        # presión fijada en un nodo interior (que no sea frontera ni esclavo/maestro)
        frontera = set()
        for t in TAG.values():
            if t != TAG['fluido']:
                frontera.update(self._nodos_tag(self.Q, t).tolist())
        cand = [i for i in range(self.nQ) if i not in frontera]
        cen = np.array([self.info.get('R_pelicula', 1e-3) / 2, self.info['l_celda'] / 2])
        i_pin = min(cand, key=lambda i: np.linalg.norm(self.xQ[i, :2] - cen))
        isD[self.nV + i_pin] = True
        self.isD = isD
        is_slave = np.zeros(self.n, dtype=bool)
        is_slave[slaves] = True
        libres = np.where(~isD & ~is_slave)[0]
        red = -np.ones(self.n, dtype=np.int64)
        red[libres] = np.arange(len(libres))
        rows = np.concatenate([libres, slaves])
        cols = np.concatenate([red[libres], red[masters]])
        self.T = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(self.n, len(libres)))
        self.TT = self.T.T.tocsr()
        self.n_periodicos = len(slaves)

    # --------------------------------------------------------------- campos de Dirichlet de los modos
    def _g_modo(self, phi_n):
        """Vector de relleno (levantamiento) con v = (0, phi_n(r)) en los nodos de película."""
        g = np.zeros(self.n, dtype=complex)
        nd = self.film_nodes
        g[2 * nd + 1] = phi_n(self.xV[nd, 0])
        return g


    # --------------------------------------------------------------- térmico: k0' y Lambda' (para Lafarge)
    def termico(self):
        """Problema térmico estático -lap(tau) = 1 en el fluido, tau = 0 en TODAS las paredes y películas (y periódico en z). Axisimétrico, P2, con el mismo
        emparejamiento periódico (matriz T). Devuelve k0p = <tau> [m^2] (promedio sobre el fluido, convención de poro: R^2/8 en un cilindro),
        Lambda_p = 2 Omega_f/(Gamma_s + Gamma_p) [m] (Gamma_p = las DOS caras de la película, ambas mojadas [SUPUESTO]), Gamma_s, Gamma_p [m^2]."""
        S = fem.functionspace(self.mesh, ("Lagrange", 2))
        x = ufl.SpatialCoordinate(self.mesh)
        wgt = 2 * math.pi * x[0]
        t, v = ufl.TrialFunction(S), ufl.TestFunction(S)
        A = fem_petsc.assemble_matrix(fem.form(ufl.inner(ufl.grad(t), ufl.grad(v)) * wgt * ufl.dx)); A.assemble()
        As = _a_scipy(A); A.destroy()
        bvec = fem_petsc.assemble_vector(fem.form(ufl.inner(1.0, v) * wgt * ufl.dx)); b = np.asarray(bvec.array).real.copy()
        nS = S.dofmap.index_map.size_local
        Xs = S.tabulate_dof_coordinates()
        dir_ = set()
        for tg in (TAG['pared'], TAG['pelicula_inf'], TAG['pelicula_sup']):
            f = self.ft.find(tg)
            if len(f):
                dir_.update(np.asarray(fem.locate_dofs_topological(S, 1, f)).tolist())
        nm = np.asarray(fem.locate_dofs_topological(S, 1, self.ft.find(TAG['periodica_inf']))) if len(self.ft.find(TAG['periodica_inf'])) else np.array([], int)
        ns = np.asarray(fem.locate_dofs_topological(S, 1, self.ft.find(TAG['periodica_sup']))) if len(self.ft.find(TAG['periodica_sup'])) else np.array([], int)
        isD = np.zeros(nS, bool); isD[list(dir_)] = True
        sl, ms = np.array([], int), np.array([], int)
        if len(nm):
            om, os_ = nm[np.argsort(Xs[nm, 0], kind='stable')], ns[np.argsort(Xs[ns, 0], kind='stable')]
            assert len(om) == len(os_) and np.max(np.abs(Xs[om, 0] - Xs[os_, 0])) < 1e-9 * max(1.0, self.info['l_celda'])
            keep = ~isD[os_]
            sl, ms = os_[keep], om[keep]
            assert not np.any(isD[ms] & ~isD[os_][keep]), "periodicidad térmica inconsistente"
        is_s = np.zeros(nS, bool); is_s[sl] = True
        libres = np.where(~isD & ~is_s)[0]
        red = -np.ones(nS, int); red[libres] = np.arange(len(libres))
        rows = np.concatenate([libres, sl]); cols = np.concatenate([red[libres], red[ms]])
        Tt = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(nS, len(libres)))
        from scipy.sparse.linalg import spsolve
        tau_red = spsolve((Tt.T @ As @ Tt).tocsc(), Tt.T @ b)
        tau = Tt @ tau_red
        k0p = float(np.real(b @ tau)) / self.Omega_f                       # int tau 2 pi r = b . tau  (b = int v 2 pi r)
        dsr = ufl.Measure("ds", domain=self.mesh, subdomain_data=self.ft)
        area = lambda tg: float(fem.assemble_scalar(fem.form(wgt * dsr(tg))).real)
        Gs = area(TAG['pared'])
        Gp = area(TAG['pelicula_inf']) + area(TAG['pelicula_sup'])
        return dict(k0p=k0p, Lambda_p=2 * self.Omega_f / (Gs + Gp), Gamma_s=Gs, Gamma_p=Gp)

    # --------------------------------------------------------------- resolución
    def resolver(self, freqs, N=0, G=1.0, factor_omega_modos=1.0, R_pelicula=None, devolver_campos=False, N_lista=None):
        """K(w), rho(w), potencias y modos para cada f [Hz]. N = nº de modos de la película (0 = película quieta, solo v_r).
        factor_omega_modos: multiplica omega_n (D3: x1e6 -> película rígida). R_pelicula [m]: radio del disco (por defecto el de la celda)."""
        info = self.info
        freqs = np.atleast_1d(np.asarray(freqs, dtype=float))
        Rp = R_pelicula or info['R_pelicula']
        if N > 0 and info['cierre'] in ('pelicula', 'poro_cerrado'):
            assert self.pel is not None, "se necesita una película (Pelicula) para N > 0"
            if self.pel.T != 0.0:     # flexión + tensión: modos numéricos (Hermite); Pi_m = j w m_s Gamma (1 - omega_m^2/w^2) sigue valiendo (rigidez modal = m_s omega_m^2 Gamma)
                modn = pm.modos_numericos(self.pel, Rp, N, nel=300)
                om_n, phi = modn.omega[:N], (lambda n, r: modn.phi(n, r))
            else:
                om_n, phi, lam = pm.modos_disco_analitico(self.pel, Rp, N)
            om_n = om_n * factor_omega_modos
            Gn = [self._g_modo(lambda r, n=n: phi(n, r)) for n in range(N)]
            ms, Gam = self.pel.m_s, info['Gamma_p']
            eta_p = self.pel.eta_p
            if eta_p:
                # S_mn = int D0 N(phi_m, phi_n) dGamma con la misma normalización que Pi_m (int phi^2 = Gamma_p de la celda) [N/m]
                if self.pel.T != 0.0:
                    Sb = modn.rigidez_flexion[:N, :N] * (Gam / modn.Gamma_p) * factor_omega_modos**2
                else:
                    Sb = np.diag(ms * Gam * om_n**2)
        else:
            N, om_n, Gn, ms, Gam = 0, np.array([]), [], 0.0, info['Gamma_p']
            eta_p = 0.0
        out = dict(f=freqs, K=np.zeros(len(freqs), complex), rho=np.zeros(len(freqs), complex), s=np.zeros((len(freqs), N), complex),
                   V=np.zeros(len(freqs), complex), If=np.zeros(len(freqs), complex), Ip=np.zeros(len(freqs), complex), E=np.zeros(len(freqs), complex),
                   err_energia=np.zeros(len(freqs)), vr_max=np.zeros(len(freqs)), omega_n=om_n)
        if eta_p:
            out['Dp'] = np.zeros(len(freqs), complex)          # potencia disipada en la película (solo con eta_p != 0)
        out['K_N'] = {n: np.zeros(len(freqs), complex) for n in (N_lista or [])}   # K con los primeros n modos (misma factorización)
        campos = []
        eta, rho0 = self.eta, self.rho0
        for i, f in enumerate(freqs):
            w = 2 * np.pi * f
            Af = eta * self.K + 1j * w * rho0 * self.M
            Afull = (Af + self.B).tocsr()
            Ared = (self.TT @ Afull @ self.T).tocsr()
            Mat = PETSc.Mat().createAIJ(size=Ared.shape, csr=(Ared.indptr.astype(PETSc.IntType), Ared.indices.astype(PETSc.IntType), Ared.data.astype(PETSc.ScalarType)))
            ksp = PETSc.KSP().create(MPI.COMM_SELF)
            ksp.setOperators(Mat); ksp.setType('preonly'); ksp.getPC().setType('lu'); ksp.getPC().setFactorSolverType('mumps')
            ksp.setUp()
            cols = [G * self.mz.astype(complex)] + [-(Afull @ g) for g in Gn]
            X = np.zeros((self.n, 1 + N), dtype=complex)
            for k, rhs in enumerate(cols):
                b = Mat.createVecRight(); xr = Mat.createVecLeft()
                b.setArray(self.TT @ rhs)
                ksp.solve(b, xr)
                X[:, k] = self.T @ xr.getArray() + (Gn[k - 1] if k > 0 else 0.0)
                b.destroy(); xr.destroy()
            ksp.destroy(); Mat.destroy()
            AfX = Af @ X
            Zf = X.conj().T @ AfX                              # Zf[m,n] = a_f(x_n, x_m) = x_m^H Af x_n ; columna 0 = v_r
            Pi = 1j * w * ms * Gam * (1 - (om_n / w)**2) if N else np.array([])
            Zp = np.diag(Pi) + (eta_p / w) * Sb if eta_p else None   # película con pérdida: + (eta_p/w) S (real, simétrica >= 0)
            if N:
                rhs_m = G * np.conj(self.mz @ X[:, 1:]) - Zf[1:, 0]
                s = np.linalg.solve(Zf[1:, 1:] + (np.diag(Pi) if Zp is None else Zp), rhs_m)
            else:
                s = np.array([], dtype=complex)
            if N and N_lista:
                for n_ in N_lista:
                    nn = min(n_, N)
                    s_n = np.linalg.solve(Zf[1:1 + nn, 1:1 + nn] + (np.diag(Pi[:nn]) if Zp is None else Zp[:nn, :nn]), rhs_m[:nn])
                    out['K_N'][n_][i] = (self.mz @ (X[:, 0] + X[:, 1:1 + nn] @ s_n)) / self.Omega_f / G
            x = X[:, 0] + X[:, 1:] @ s
            vz_mean = (self.mz @ x) / self.Omega_f
            K = vz_mean / G
            out['K'][i] = K
            out['rho'][i] = 1.0 / (1j * w * K)
            out['s'][i] = s
            out['V'][i] = eta * (x.conj() @ (self.K @ x))
            out['If'][i] = 1j * w * rho0 * (x.conj() @ (self.M @ x))
            out['Ip'][i] = 1j * w * ms * Gam * np.sum(np.abs(s)**2) if N else 0.0
            out['E'][i] = (-1j * ms * Gam / w) * np.sum(om_n**2 * np.abs(s)**2) if N else 0.0
            lhs = out['V'][i] + out['If'][i] + out['Ip'][i] + out['E'][i]
            if eta_p:
                out['Dp'][i] = (eta_p / w) * (s.conj() @ (Sb @ s))
                lhs = lhs + out['Dp'][i]
            rhs_en = G * np.conj(self.mz @ x)                  # a(v,v) = G int conj(v_z)  (= G^2 Omega_f conj(K))
            out['err_energia'][i] = abs(lhs - rhs_en) / abs(rhs_en)
            out['vr_max'][i] = np.max(np.abs(X[0::1, 0][:self.nV][0::2])) if False else 0.0
            if devolver_campos:
                campos.append(x.copy())
            if self.verbose and (i == 0 or (i + 1) % 20 == 0):
                print(f"   [{i+1}/{len(freqs)}] f = {f:8.2f} Hz", flush=True)
        for k in ('V', 'If', 'Ip', 'E') + (('Dp',) if eta_p else ()):
            out[k] = out[k] / (G**2 * self.Omega_f)             # potencias normalizadas por G^2 Omega_f: suman conj(K)
        out['permeabilidad'] = self.eta * out['K']
        out['Omega_f'] = self.Omega_f
        if devolver_campos:
            out['campos'] = np.array(campos)
        return out


# ------------------------------------------------------------------ detección de f_a y f_g
def detectar_fa_fg(f, K, rho):
    """f_a: mínimo local de |K| (anti-resonancia, Re rho muy grande); f_g: primer cruce por cero ascendente de Re rho tras f_a (resonancia).
    f [Hz] creciente, K [m^2/(Pa.s)], rho [kg/m^3]. Devuelve (f_a, f_g) con interpolación; None si no se detectan."""
    f, K, rho = np.asarray(f), np.asarray(K), np.asarray(rho)
    aK = np.abs(K)
    loc = [i for i in range(1, len(f) - 1) if aK[i] < aK[i - 1] and aK[i] < aK[i + 1]]
    if not loc:
        return None, None
    i = loc[int(np.argmin(aK[loc]))]
    # refinamiento parabólico en log|K|
    y = np.log(aK[i - 1:i + 2]); x = np.log(f[i - 1:i + 2])
    d = (y[0] - 2 * y[1] + y[2])
    fa = float(np.exp(x[1] - 0.5 * (y[2] - y[0]) / (2 * d) * (x[2] - x[0]) / 2)) if d > 0 else float(f[i])
    fa = float(f[i]) if not (f[i - 1] <= fa <= f[i + 1]) else fa
    re = rho.real
    fg = None
    for j in range(i, len(f) - 1):
        if re[j] < 0 <= re[j + 1]:
            fg = float(f[j] - re[j] * (f[j + 1] - f[j]) / (re[j + 1] - re[j]))
            break
    return fa, fg


def detectar_cerrado(f, K):
    """Poro cerrado: |K'| crece con w (elástico). f_g = primer máximo local de |K'| (resonancia); f_a = siguiente mínimo local (anti-resonancia).
    Interpolación parabólica en log|K|. Devuelve (f_a, f_g)."""
    f, aK = np.asarray(f), np.abs(np.asarray(K))
    def parab(i):
        y = np.log(aK[i - 1:i + 2]); x = f[i - 1:i + 2]
        d = y[0] - 2 * y[1] + y[2]
        if d == 0:
            return float(f[i])
        xm = x[1] - 0.5 * (y[2] - y[0]) / d * (x[2] - x[0]) / 2
        return float(xm) if x[0] <= xm <= x[2] else float(f[i])
    mx = [i for i in range(1, len(f) - 1) if aK[i] > aK[i - 1] and aK[i] > aK[i + 1]]
    if not mx:
        return None, None
    ig = mx[0]
    mn = [i for i in range(ig + 1, len(f) - 1) if aK[i] < aK[i - 1] and aK[i] < aK[i + 1]]
    return (parab(mn[0]) if mn else None), parab(ig)


def barrido_resonancias(celda, N, f_lo, f_hi, paso, tipo='abierta', paso_fino=1.0, **kw):
    """Barrido grueso + refinamiento (paso_fino [Hz]) alrededor de las resonancias. tipo: 'abierta' (celda con poro conectado: f_a < f_g) o 'cerrada'.
    Devuelve (f_a, f_g, f, sol) con el barrido combinado ordenado."""
    f1 = np.arange(f_lo, f_hi + 1e-9, paso)
    s1 = celda.resolver(f1, N=N, **kw)
    det = detectar_fa_fg if tipo == 'abierta' else detectar_cerrado
    fa, fg = det(f1, s1['K'], s1['rho']) if tipo == 'abierta' else det(f1, s1['K'])
    if fa is None or fg is None:
        return fa, fg, f1, s1
    lo, hi = min(fa, fg) - 2 * paso, max(fa, fg) + 2 * paso
    f2 = np.arange(lo, hi + 1e-9, paso_fino)
    f2 = f2[~np.isin(np.round(f2, 6), np.round(f1, 6))]
    s2 = celda.resolver(f2, N=N, **kw)
    f = np.concatenate([f1, f2]); o = np.argsort(f)
    sol = {k: np.concatenate([s1[k], s2[k]])[o] for k in ('K', 'rho')}
    sol['f'] = f[o]
    fa, fg = det(sol['f'], sol['K'], sol['rho']) if tipo == 'abierta' else det(sol['f'], sol['K'])
    return fa, fg, sol['f'], sol


# ------------------------------------------------------------------ puertas D
def _info_fila(nombre, valor, ref, tol, ok, et):
    return (nombre, valor, ref, tol, bool(ok), et)


def puerta_D1_D2_D3(dirv='.'):
    filas = []
    # D1: cilindro recto, modos apagados, vs Zwikker-Kosten
    R, l = 0.5e-3, 3e-3
    inf = pg.cilindro_recto(R, l, cierre='abierto', ruta_msh=f'{dirv}/d1.msh')
    c = CeldaPermeo(inf, verbose=False)
    f = np.geomspace(1.0, 1000.0, 20)
    sol = c.resolver(f, N=0)
    rho_zk = pa.rho_zwikker_kosten(2 * np.pi * f, R)
    err = np.max(np.abs(sol['rho'] / rho_zk - 1))
    filas.append(_info_fila('D1 rho vs Zwikker-Kosten (1 Hz-1 kHz) max rel', f"{err:.2e}", '0', '1e-3', err < 1e-3, '[VERIFICADO]'))
    K0 = c.resolver([1e-3], N=0)['K'][0]
    e0 = abs(K0.real / (R**2 / (8 * ETA)) - 1)
    filas.append(_info_fila('D1 K(0) = R^2/(8 eta)', f"{e0:.2e}", '0', '1e-3', e0 < 1e-3, '[VERIFICADO]'))
    # D2 / D3 sobre la celda JFM
    inf2 = pg.jfm_tubos_coaxiales(ruta_msh=f'{dirv}/d2.msh')
    pei = pm.Pelicula(E=6.9e9, nu=0.36, rho_p=1200.0, t=75e-6)
    c2 = CeldaPermeo(inf2, pei, verbose=False)
    fs = np.array([50.0, 200.0, 250.0, 300.0, 600.0])
    s = c2.resolver(fs, N=5)
    e2 = s['err_energia'].max()
    filas.append(_info_fila('D2 identidad de energía (JFM, N=5) max', f"{e2:.1e}", '0', '1e-8', e2 < 1e-8, '[VERIFICADO]'))
    # Re H > 0 con H = 1/K (Re de la resistividad)
    H = 1.0 / s['K']
    filas.append(_info_fila('D2 Re H > 0', f"{H.real.min():.2e}", '>0', '', H.real.min() > 0, '[VERIFICADO]'))
    # D3: rígido
    s_dur = c2.resolver(fs, N=5, factor_omega_modos=1e6)
    inf2r = pg.jfm_tubos_coaxiales(cierre='rigido', ruta_msh=f'{dirv}/d2r.msh')
    c2r = CeldaPermeo(inf2r, pei, verbose=False)
    s_rig = c2r.resolver(fs, N=0)
    e3 = np.max(np.abs(s_dur['K'] / s_rig['K'] - 1))
    filas.append(_info_fila('D3 omega_n x1e6 vs película rígida (cierre rigido)', f"{e3:.2e}", '0', '1e-3', e3 < 1e-3, '[VERIFICADO]'))
    return filas


PEI = pm.Pelicula(E=6.9e9, nu=0.36, rho_p=1200.0, t=75e-6)                    # [PAPER JFM2017 sec. 4.1]
POLIIMIDA = pm.Pelicula(E=2.5e9, nu=0.34, rho_p=1420.0, t=76e-6)             # [PAPER WM2022 sec. 8.1]


def _malla_f(f_lo=100.0, f_hi=1000.0):
    return np.unique(np.concatenate([np.arange(f_lo, f_hi + 1e-9, 10.0), np.arange(230.0, 300.0, 4.0)]))


def _fuera_res(f, fg, frac=0.05):
    return np.abs(f - fg) / fg > frac


def puerta_D4_D5(dirv='.'):
    """D4: convergencia en modos (N = 1,2,3,5,8). D5: convergencia de malla (factor 1.0 vs 0.7)."""
    filas = []
    inf = pg.jfm_tubos_coaxiales(ruta_msh=f'{dirv}/d4.msh')
    c = CeldaPermeo(inf, PEI, verbose=False)
    f = _malla_f()
    sol = c.resolver(f, N=8, N_lista=[1, 2, 3, 5, 8])
    fa, fg = detectar_fa_fg(f, sol['K'], sol['rho'])
    m = _fuera_res(f, fg)
    K8 = np.abs(sol['K_N'][8])
    d = {n: np.abs(np.abs(sol['K_N'][n]) - K8) / K8 for n in (1, 2, 3, 5)}
    filas.append(_info_fila('D4 |K|(N=5) vs |K|(N=8), fuera de +-5% de f_g, max', f"{d[5][m].max():.2e}", '0', '1e-2', d[5][m].max() < 1e-2, '[VERIFICADO]'))
    filas.append(_info_fila('D4 [info] igual, incluyendo la resonancia', f"{d[5].max():.2e}", '', '', True, '[VERIFICADO]'))
    for n in (1, 2, 3):
        filas.append(_info_fila(f'D4 [info] N={n} vs N=8 fuera de resonancia', f"{d[n][m].max():.2e}", '', '', True, '[VERIFICADO]'))
    # D5
    inf2 = pg.jfm_tubos_coaxiales(factor_malla=0.7, ruta_msh=f'{dirv}/d5.msh')
    c2 = CeldaPermeo(inf2, PEI, verbose=False)
    s1 = c.resolver(f, N=5)
    s2 = c2.resolver(f, N=5)
    fa1, fg1 = detectar_fa_fg(f, s1['K'], s1['rho']); fa2, fg2 = detectar_fa_fg(f, s2['K'], s2['rho'])
    dm = np.abs(np.abs(s1['K']) - np.abs(s2['K'])) / np.abs(s2['K'])
    filas.append(_info_fila('D5 |K| malla 1.0 vs 0.7 (N=5), fuera de +-5% de f_g, max', f"{dm[m].max():.2e}", '0', '1e-2', dm[m].max() < 1e-2, '[VERIFICADO]'))
    filas.append(_info_fila('D5 desplazamiento de f_a (1.0 -> 0.7) [%]', f"{100*(fa2/fa1-1):.3f}", f"{fa1:.1f} Hz", '', True, '[VERIFICADO]'))
    filas.append(_info_fila('D5 desplazamiento de f_g (1.0 -> 0.7) [%]', f"{100*(fg2/fg1-1):.3f}", f"{fg1:.1f} Hz", '', True, '[VERIFICADO]'))
    return filas


def puerta_D6(dirv='.'):
    """D6: poro cerrado con disco a 1-10 Hz: |K'| contra B2 [WM2022 sec. 5.1.1]."""
    R, l = 17e-3, 20e-3
    inf = pg.cerrada_disco(R, l, ruta_msh=f'{dirv}/d6.msh')
    c = CeldaPermeo(inf, PEI, verbose=False)
    f = np.array([1.0, 2.0, 5.0, 10.0])
    s = c.resolver(f, N=8)
    ref = np.abs(pa.K_poro_cerrado_disco(2 * np.pi * f, R, l, PEI))
    err = np.abs(np.abs(s['K']) / ref - 1)
    return [_info_fila("D6 |K'| celda vs B2 (1-10 Hz, max rel)", f"{err.max():.2e}", '0', '2e-2', err.max() < 2e-2, '[PAPER]'),
            _info_fila("D6 fase de K' (esperada +pi/2)", f"{np.angle(s['K']).mean():.3f}", f"{np.pi/2:.3f}", '', abs(np.angle(s['K']).mean() - np.pi / 2) < 0.02, '[VERIFICADO]')]


def puerta_D7(dirv='.'):
    """D7: celda C2 de [JFM2017] con PEI. Informa valores obtenidos; no se ajusta nada si falla."""
    filas = []
    inf = pg.jfm_tubos_coaxiales(ruta_msh=f'{dirv}/d7.msh')
    c = CeldaPermeo(inf, PEI, verbose=False)
    infr = pg.jfm_tubos_coaxiales(cierre='rigido', ruta_msh=f'{dirv}/d7r.msh'); cr = CeldaPermeo(infr, PEI, verbose=False)
    infa = pg.jfm_tubos_coaxiales(cierre='abierto', ruta_msh=f'{dirv}/d7a.msh'); ca = CeldaPermeo(infa, PEI, verbose=False)
    k_rig = (ETA * cr.resolver([1e-4], N=0)['K'][0]).real
    filas.append(_info_fila('D7 permeabilidad película rígida [m^2]', f"{k_rig:.3e}", '2.3e-7 +-10%', '10 %', abs(k_rig / 2.3e-7 - 1) < 0.10, '[PAPER]'))
    k_ab = (ETA * ca.resolver([1e-5], N=0)['K'][0]).real
    filas.append(_info_fila('D7 [info] permeabilidad sin película (abierta) [m^2]', f"{k_ab:.3e}", '2.46e-5', '10 %', abs(k_ab / 2.46e-5 - 1) < 0.10, '[PAPER]'))
    # película muy blanda: E -> 0 SIN término elástico (omega_n = 0), N grande. Con E = 1e-6 E0 literal y f -> 0 la película queda cuasi-rígida (w < w_er ~ 0.2 rad/s).
    ks = (ETA * c.resolver([1e-5], N=30, factor_omega_modos=0.0)['K'][0]).real
    filas.append(_info_fila('D7 película muy blanda, E->0 (omega_n=0, N=30) [m^2]', f"{ks:.3e}", '2.46e-5 +-10%', '10 %', abs(ks / 2.46e-5 - 1) < 0.10, '[PAPER]'))
    soft = pm.Pelicula(E=6.9e9 * 1e-6, nu=0.36, rho_p=1200.0, t=75e-6)
    cs = CeldaPermeo(inf, soft, verbose=False)
    kl = (ETA * cs.resolver([1e-5], N=30)['K'][0]).real
    filas.append(_info_fila('D7 [info] E=1e-6 E0 literal a 1e-5 Hz (cuasi-rígida) [m^2]', f"{kl:.3e}", '(=k rígida)', '', True, '[VERIFICADO]'))
    # tortuosidades [PAPER]: (1.03; 3.16)
    sr = cr.resolver([1000.0], N=0); sa = ca.resolver([1000.0], N=0)
    filas.append(_info_fila('D7 [info] tortuosidad rígida (Re rho/rho0 a 1 kHz)', f"{(sr['rho'][0]/RHO0).real:.3f}", '3.16', '', True, '[PAPER]'))
    filas.append(_info_fila('D7 [info] tortuosidad abierta (Re rho/rho0 a 1 kHz)', f"{(sa['rho'][0]/RHO0).real:.3f}", '1.03', '', True, '[PAPER]'))
    alf = (sr['rho'][0] / RHO0).real
    f_biot = ETA / (2 * np.pi * RHO0 * alf * k_rig)
    f_biot_paper = ETA / (2 * np.pi * RHO0 * 3.16 * 2.3e-7)
    filas.append(_info_fila('D7 [info] frecuencia de Biot con k y alpha de ESTA celda [Hz]', f"{f_biot:.2f}", '2.85 +-25%', '25 %', abs(f_biot / 2.85 - 1) < 0.25, '[PAPER]'))
    filas.append(_info_fila('D7 [info] frecuencia de Biot con los valores redondeados del paper [Hz]', f"{f_biot_paper:.2f}", '3.3', '', True, '[VERIFICADO]'))
    # resonancias
    fa, fg, f, sol = barrido_resonancias(c, 8, 150.0, 420.0, 5.0, 'abierta')
    filas.append(_info_fila('D7 f_a [Hz] (E=E0)', f"{fa:.1f}", '241 +-3%', '3 %', abs(fa / 241 - 1) < 0.03, '[PAPER]'))
    filas.append(_info_fila('D7 f_g [Hz] (E=E0)', f"{fg:.1f}", '277 +-3%', '3 %', abs(fg / 277 - 1) < 0.03, '[PAPER]'))
    band = (f > fa) & (f < fg)
    re_neg = np.mean(sol['rho'].real[band] < 0) if band.any() else 0.0
    ph = np.unwrap(np.angle(sol['rho']))
    # fase: se mide sobre la rama que parte de -pi/2..0 a baja frecuencia; en la banda debe aproximarse a -pi
    fase_min = np.angle(sol['rho'][band]).min() if band.any() else 0.0
    filas.append(_info_fila('D7 Re rho < 0 en (f_a, f_g): fracción de puntos', f"{re_neg:.2f}", '1', '>=0.8', re_neg >= 0.8, '[PAPER]'))
    filas.append(_info_fila('D7 fase de rho en la banda: mínimo [rad]', f"{fase_min:.2f}", f"{-np.pi:.2f}", '<-0.8 pi', fase_min < -0.8 * np.pi, '[PAPER]'))
    # E = 5 E0
    p5 = pm.Pelicula(E=5 * 6.9e9, nu=0.36, rho_p=1200.0, t=75e-6)
    c5 = CeldaPermeo(inf, p5, verbose=False)
    fa5, fg5, f5, s5 = barrido_resonancias(c5, 8, 450.0, 800.0, 8.0, 'abierta')
    filas.append(_info_fila('D7 f_g con E = 5 E0 [Hz]', f"{fg5:.1f}", '621 +-3%', '3 %', abs(fg5 / 621 - 1) < 0.03, '[PAPER]'))
    filas.append(_info_fila('D7 [info] f_a con E = 5 E0 [Hz]', f"{fa5:.1f}", '~sqrt5*241', '', True, '[PAPER]'))
    return filas


def puerta_D8(dirv='.'):
    """D8: [WM2022] M_c y M_e con poliimida."""
    filas = []
    inf = pg.wm_tubo_interno(cierre='pelicula', ruta_msh=f'{dirv}/d8c.msh')
    c = CeldaPermeo(inf, POLIIMIDA, verbose=False)
    fa, fg, f, sol = barrido_resonancias(c, 8, 120.0, 320.0, 4.0, 'abierta')
    filas.append(_info_fila('D8 M_c f_a [Hz]', f"{fa:.1f}", '190 +-5%', '5 %', abs(fa / 190 - 1) < 0.05, '[PAPER]'))
    filas.append(_info_fila('D8 M_c f_g [Hz]', f"{fg:.1f}", '205 +-5%', '5 %', abs(fg / 205 - 1) < 0.05, '[PAPER]'))
    om = pm.modos_disco_analitico(POLIIMIDA, 1.5e-2, 1)[0][0] / (2 * np.pi)
    filas.append(_info_fila('D8 [info] f1 en vacío de la película r_d [Hz]', f"{om:.1f}", '224', '', abs(om / 224 - 1) < 0.02, '[PAPER]'))
    for pos in ('centrado', 'base'):
        infe = pg.wm_tubo_interno(cierre='poro_cerrado', posicion_tubo=pos, ruta_msh=f'{dirv}/d8e_{pos}.msh')
        ce = CeldaPermeo(infe, POLIIMIDA, verbose=False)
        fae, fge, fe, se = barrido_resonancias(ce, 8, 50.0, 450.0, 5.0, 'cerrada')
        et = '[SUPUESTO]' if pos == 'centrado' else '[PAPER?]'
        filas.append(_info_fila(f'D8 M_e ({pos}) f_g [Hz]', f"{fge:.1f}" if fge else 'n/d', '102 +-10%', '10 %', bool(fge) and abs(fge / 102 - 1) < 0.10, et))
        filas.append(_info_fila(f'D8 M_e ({pos}) f_a [Hz]', f"{fae:.1f}" if fae else 'n/d', '372 +-10%', '10 %', bool(fae) and abs(fae / 372 - 1) < 0.10, et))
    return filas


def imprimir(filas, titulo):
    print(f"| {titulo:<62} | {'valor':>11} | {'ref':>6} | {'tol':>8} | res  | etiqueta     |")
    for f in filas:
        print(f"| {f[0]:<62} | {f[1]:>11} | {f[2]:>6} | {f[3]:>8} | {'PASS' if f[4] else 'FAIL':<4} | {f[5]:<12} |")


if __name__ == '__main__':
    if '--test' in sys.argv:
        d = os.environ.get('PERMEO_TMP', '.')
        sel = [a for a in sys.argv[1:] if a.startswith('D')] or ['D1', 'D4', 'D6', 'D7', 'D8']
        todos = []
        for nombre, fn in (('D1', puerta_D1_D2_D3), ('D4', puerta_D4_D5), ('D6', puerta_D6), ('D7', puerta_D7), ('D8', puerta_D8)):
            if nombre in sel:
                t0 = time.time()
                fl = fn(d)
                imprimir(fl, f'Puerta {nombre}'); print(f"   ({time.time()-t0:.0f} s)", flush=True)
                todos += fl
        print("PUERTAS CON FAIL:", [x[0] for x in todos if not x[4]])
        sys.exit(0 if all(x[4] for x in todos) else 1)
    print("python permeo_celda.py --test [D1 D4 D6 D7 D8]")
