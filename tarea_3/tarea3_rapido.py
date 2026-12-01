# Tarea 3 (versión rápida): múltiples columnas elásticas encastradas. Interacción acústico-elástica (FSI).
# Misma física y mismos resultados que tarea3_diagnostico.py (eta_s = 0.12): entre sus referencias de regresión, máx |dR| = 1.0e-11
# y máx |dA| = 1.5e-13. eta_s = 0.12 es el valor oficial (EPDM: 0.1-0.5); el antiguo tarea3_err.py (retirado) usaba eta_s = 2000,
# un valor de prueba: máx |dR| = 3.0e-3 (complejo; 2.1e-3 en |R|) y máx |dA| = 4.2e-3 frente a 0.12
# (regresion/diagnostico_eta_s/INFORME.md). Cambia la implementación respecto de tarea3_diagnostico.py:
#   1) Formas con fem.Constant: se compilan una sola vez; los parámetros se cambian sin recompilar.
#   2) A(w) = A_K + w^2 A_M (todos los términos dependen solo de w^2): se ensamblan A_K y A_M UNA vez y A(w) se arma con
#      un axpy en cada frecuencia (antes se re-ensamblaba la forma completa: ~2 s por frecuencia).
#   3) Se resuelve solo sobre los DOF libres: los DOF fijados (u en el aire, p en el sólido, ~3/4 del sistema) valen 0 y
#      MUMPS los factorizaba con fill innecesario. Misma solución exacta; factorización ~25 veces más rápida.
#   4) Un único KSP/MUMPS para todo el barrido: el análisis simbólico se hace una sola vez y solo se refactoriza.
#      Dentro de cada frecuencia se reutiliza la factorización para las sensibilidades.
#   5) Los errores (sensibilidades de primer orden) se calculan reutilizando la factorización de cada frecuencia:
#      dx = -A^{-1} (dA x - db) cuesta una sustitución triangular por parámetro, no una factorización completa.
#      dR y dA también son de primer orden: dR = (dR/dH) dH y dA = -2 Re(conj(R) dR) (ver dR_lineal).
#   6) Se evita fem.Function.collapse() por frecuencia.
# Resultado: ~15 min -> ~1 min (4 hilos BLAS) con resultados idénticos (dif. ~1e-11) a la versión anterior.
# Ejecución en serie (recomendado; usa los hilos BLAS de MUMPS):   python tarea3_rapido.py
#
# Configuración por variables de entorno (opcional; con todas sin definir el script hace exactamente lo de siempre):
#   FREQ_RANGO=fmin,fmax,n  reemplaza el barrido de frecuencias (por defecto 100,1000,100)
#   NFREQ=k                 se queda con las primeras k frecuencias (se aplica después de FREQ_RANGO)
#   MALLA_FACTOR=x          multiplica los tamaños de malla del aire y del sólido (por defecto 1.0)
#   NOVAL=1                 omite la validación de la sensibilidad (VALIDAR) y el control de energía (CONTROL_ENERGIA);
#                           no cambia R, A ni las sensibilidades del CSV
#   NO_SHOW=1               no llama plt.show() (las figuras se guardan igual)
#   NOSUF=1                 no agrega sufijo a los archivos de salida
# Si se define FREQ_RANGO, NFREQ o MALLA_FACTOR distinto de 1, los archivos de salida (.msh, .png, .csv) llevan un sufijo
# (_f<fmin>-<fmax>-<n>, _nf<k>, _malla<x>) para no pisar la corrida completa. Sin variables los nombres no cambian.
# Nota: con mpirun -n >1 la malla necesita ghost_mode shared_facet por las integrales dS (no se usa aquí).
import os
import sys
import time
from collections import namedtuple
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import faulthandler
faulthandler.enable()          # si el proceso muere por un fallo nativo, imprime dónde
import resource
import dolfinx
import gmsh
from mpi4py import MPI
from petsc4py import PETSc
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # raíz del repo: comun/
from comun import tubo
from dataclasses import dataclass


@dataclass
class Config:
    freq: np.ndarray       # barrido de frecuencias [Hz]
    malla_factor: float    # factor sobre los tamaños de malla
    suf: str               # sufijo de los archivos de salida ('' por defecto)
    mostrar: bool          # plt.show() salvo NO_SHOW
    noval: bool            # NOVAL: omite VALIDAR y CONTROL_ENERGIA


def leer_config(env=os.environ):
    """Lee la configuración de las variables de entorno. Sin variables: los valores de siempre y sin sufijo."""
    freq = np.linspace(100, 1000, 100)
    suf = ''
    if env.get('FREQ_RANGO'):
        _f0, _f1, _n = env['FREQ_RANGO'].split(',')
        freq = np.linspace(float(_f0), float(_f1), int(_n))
        suf += f'_f{float(_f0):g}-{float(_f1):g}-{int(_n)}'
    if env.get('NFREQ'):
        freq = freq[:int(env['NFREQ'])]
        suf += f"_nf{int(env['NFREQ'])}"
    malla_factor = float(env.get('MALLA_FACTOR', '1.0'))
    if malla_factor != 1.0: suf += f'_malla{malla_factor:g}'
    if env.get('NOSUF'): suf = ''
    return Config(freq=freq, malla_factor=malla_factor, suf=suf, mostrar=not env.get('NO_SHOW'),
                  noval=env.get('NOVAL') is not None)


cfg = leer_config()
tubo.configurar_mumps()   # memoria extra de trabajo para MUMPS (mat_mumps_icntl_14 = 100)

comm = MPI.COMM_WORLD
rank = comm.rank
log = tubo.log

def log_mem(etiqueta):
    """Memoria máxima usada por este proceso (GB)."""
    log(f"[memoria] {etiqueta}: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB (máx. por proceso)")

# ===================== GEOMETRÍA Y COLUMNAS =====================
h_tube  = 6.7e-2
L_air1  = 0.61
L_air2  = 0.05

N_cols = 3
w_col = 0.015
d_col = 0.03
h_col = 0.05
gap_x = 0.02

x_front = L_air1
x_back = L_air1 + N_cols * w_col + (N_cols - 1) * gap_x
L_total = x_back + L_air2

# ===================== MICRÓFONOS =====================
sep_mic   = 5.24e-2
dist_mic1 = 0.15
mic1_posx = x_front - dist_mic1
mic2_posx = mic1_posx + sep_mic
x_1 = x_front - mic1_posx
x_2 = x_front - mic2_posx
mic_y = h_tube * 0.998
mic_z = h_tube / 2

# ===================== FÍSICA =====================
rho0 = 1.204
c0   = 340.0
v_n  = 1e-5
freq = cfg.freq   # NFREQ=5 python tarea3_rapido.py (prueba rápida); ver la cabecera para FREQ_RANGO y demás variables

# Sólido (EPDM / Goma) - Material Elástico Puro
E_s   = 5.0e6
nu_s  = 0.45
rho_s = 860.0
eta_s = 0.12          # factor de pérdidas (tan delta). Rango físico típico del EPDM: 0.1 - 0.5

Lame = namedtuple('Lame', ['lmbda', 'mu'])   # lame() devuelve (lmbda, mu) con nombre: leer por nombre, no por posición (P9/P11, regresion/diagnostico_p9/INFORME.md)
def lame(E_s_, nu_s_, eta_s_):
    E_ = E_s_ * (1 + 1j * eta_s_)
    return Lame(lmbda=E_ * nu_s_ / ((1 + nu_s_) * (1 - 2 * nu_s_)), mu=E_ / (2 * (1 + nu_s_)))
lame_s = lame(E_s, nu_s, eta_s); lmbda_s, mu_s = lame_s.lmbda, lame_s.mu

# Opciones
CALCULAR_ERRORES = True     # sensibilidades por reutilización de la factorización (costo extra pequeño)
VALIDAR = not cfg.noval              # compara sensibilidad linealizada vs re-resolución completa en la frecuencia central
CONTROL_ENERGIA = not cfg.noval      # eta_s = 0 en 3 frecuencias: A debe ser ~0 (sistema sin pérdidas)
INFORME_TIEMPOS = True

# ===================== MALLA GMSH (solo rango 0) =====================
meshsize_air = 0.020 * cfg.malla_factor
meshsize_solid = 0.010 * cfg.malla_factor
msh_filename = f"Tubo_Columnas_Tarea3_Final{cfg.suf}.msh"

AIR, SOLID, INLET = 1, 2, 3

pillar_bounds = []
x_curr = x_front
y_start = (h_tube - d_col) / 2
for i in range(N_cols):
    pillar_bounds.append((x_curr, x_curr + w_col, y_start, y_start + d_col, 0.0, h_col))
    x_curr += w_col + gap_x

if rank == 0:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("Tubo_Columnas_FSI_Final")
    occ = gmsh.model.occ

    box_air = occ.addBox(0, 0, 0, L_total, h_tube, h_tube)
    solid_tags = []
    for (bx0, bx1, by0, by1, bz0, bz1) in pillar_bounds:
        solid_tags.append((3, occ.addBox(bx0, by0, bz0, bx1 - bx0, by1 - by0, bz1 - bz0)))

    occ.fragment([(3, box_air)], solid_tags)
    occ.synchronize()

    air_vols, solid_vols = [], []
    for dim, tag in gmsh.model.getEntities(3):
        xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.getBoundingBox(dim, tag)
        if zmax <= h_col + 1e-4 and xmin >= x_front - 1e-4 and xmax <= x_back + 1e-4:
            solid_vols.append(tag)
        else:
            air_vols.append(tag)

    inlet_s = []
    for dim, tag in gmsh.model.getEntities(2):
        x0, _, _, x1, _, _ = gmsh.model.getBoundingBox(dim, tag)
        if abs(x0) < 1e-6 and abs(x1) < 1e-6:
            inlet_s.append(tag)

    gmsh.model.addPhysicalGroup(3, air_vols, AIR, "Omega_f")
    gmsh.model.addPhysicalGroup(3, solid_vols, SOLID, "Omega_e")
    gmsh.model.addPhysicalGroup(2, inlet_s, INLET, "Gamma_i")

    gmsh.option.setNumber("Mesh.MeshSizeMax", meshsize_air)
    fld = gmsh.model.mesh.field
    f_box = fld.add("Box")
    fld.setNumber(f_box, "VIn", meshsize_solid)
    fld.setNumber(f_box, "VOut", meshsize_air)
    fld.setNumber(f_box, "XMin", x_front - 0.02)
    fld.setNumber(f_box, "XMax", x_back + 0.02)
    fld.setNumber(f_box, "YMin", -1.0); fld.setNumber(f_box, "YMax", 1.0)
    fld.setNumber(f_box, "ZMin", -1.0); fld.setNumber(f_box, "ZMax", 1.0)
    fld.setAsBackgroundMesh(f_box)

    gmsh.model.mesh.generate(3)
    gmsh.write(msh_filename)
    gmsh.finalize()
comm.Barrier()

# ===================== FENICSX SETUP =====================
from dolfinx.io import gmsh as gmshio
from dolfinx import fem, geometry
from dolfinx.fem import petsc as fem_petsc
import ufl
import basix.ufl

assert np.dtype(PETSc.ScalarType).kind == "c", "PETSc debe estar compilado en modo complejo."

mesh_data = gmshio.read_from_msh(msh_filename, comm, 0, gdim=3)
domain = mesh_data.mesh
cell_tags = mesh_data.cell_tags
facet_tags = mesh_data.facet_tags
domain.topology.create_connectivity(domain.topology.dim - 1, domain.topology.dim)

u_elem = basix.ufl.element("Lagrange", domain.basix_cell().name, 2, shape=(domain.geometry.dim,))
p_elem = basix.ufl.element("Lagrange", domain.basix_cell().name, 2)
W = fem.functionspace(domain, basix.ufl.mixed_element([u_elem, p_elem]))
V_u, _ = W.sub(0).collapse()
V_p, map_p = W.sub(1).collapse()          # map_p: índices de los DOF de p dentro de W (se usa 1 vez, no por frecuencia)

# ====== RESTRICCIONES GEOMÉTRICAS (DOF PINNING) ======
tol = 1e-5

def pin_u(x):
    on_floor = x[2] < tol
    in_air = np.ones_like(x[0], dtype=bool)
    for (xmin, xmax, ymin, ymax, zmin, zmax) in pillar_bounds:
        in_p = (x[0] > xmin - tol) & (x[0] < xmax + tol) & \
               (x[1] > ymin - tol) & (x[1] < ymax + tol) & \
               (x[2] > zmin - tol) & (x[2] < zmax + tol)
        in_air = in_air & (~in_p)
    return on_floor | in_air

def pin_p(x):
    inside = np.zeros_like(x[0], dtype=bool)
    for (xmin, xmax, ymin, ymax, zmin, zmax) in pillar_bounds:
        in_p = (x[0] > xmin + tol) & (x[0] < xmax - tol) & \
               (x[1] > ymin + tol) & (x[1] < ymax - tol) & \
               (x[2] > zmin - tol) & (x[2] < zmax - tol)
        inside = inside | in_p
    return inside

dofs_u = fem.locate_dofs_geometrical((W.sub(0), V_u), pin_u)
dofs_p = fem.locate_dofs_geometrical((W.sub(1), V_p), pin_p)

u_zero = fem.Function(V_u); u_zero.x.array[:] = 0.0
p_zero = fem.Function(V_p); p_zero.x.array[:] = 0.0
bcs = [fem.dirichletbc(u_zero, dofs_u, W.sub(0)),
       fem.dirichletbc(p_zero, dofs_p, W.sub(1))]

log(f"DOFs totales FSI: {W.dofmap.index_map.size_global * W.dofmap.index_map_bs}  |  procesos MPI: {comm.size}")

# ===================== FORMULACIÓN VARIACIONAL =====================
# Misma formulación que el código original, con las propiedades como fem.Constant (se compila una sola vez y los
# parámetros se cambian sin recompilar). Se mantiene UNA sola matriz en memoria (como el original): el intento anterior
# de guardar 7 matrices por piezas podía agotar la RAM con esta cantidad de DOF y el proceso moría sin mensaje.
dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)
dS = ufl.Measure("dS", domain=domain)

(u, p) = ufl.TrialFunctions(W)
(w, q) = ufl.TestFunctions(W)
omega_c = fem.Constant(domain, PETSc.ScalarType(0j))
vn_c = fem.Constant(domain, PETSc.ScalarType(v_n))
mu_c = fem.Constant(domain, PETSc.ScalarType(mu_s))
lm_c = fem.Constant(domain, PETSc.ScalarType(lmbda_s))
rs_c = fem.Constant(domain, PETSc.ScalarType(rho_s))
r0_c = fem.Constant(domain, PETSc.ScalarType(rho0))
c0_c = fem.Constant(domain, PETSc.ScalarType(c0))

def epsilon(u_): return ufl.sym(ufl.grad(u_))
def sigma(u_): return 2.0 * mu_c * epsilon(u_) + lm_c * ufl.tr(epsilon(u_)) * ufl.Identity(3)

V_DG0 = fem.functionspace(domain, ("DG", 0))
marker_s = fem.Function(V_DG0)
solid_cells = cell_tags.find(SOLID)
dofmap_dg0 = V_DG0.dofmap
for cell in solid_cells:
    marker_s.x.array[dofmap_dg0.cell_dofs(cell)] = 1.0
marker_s.x.scatter_forward()

n_facet = ufl.FacetNormal(domain)
n_s = n_facet('+') * (marker_s('+') - marker_s('-'))   # normal exterior del sólido
n_a = -n_s

# A(w) = A_K + w^2 * A_M  (todos los términos dependen solo de w^2): se ensamblan DOS matrices una vez y A(w) se arma
# con un axpy (milisegundos) en lugar de re-ensamblar la forma completa en cada frecuencia. Es el mismo operador que
#   F = (sigma:eps - w^2 rho_s u.w) dx_S + (grad p.grad q - (w/c0)^2 p q) dx_A + p n_s.w dS - rho0 w^2 (u.n_a) q dS
F_K = (ufl.inner(sigma(u), epsilon(w)) * dx(SOLID)
       + ufl.inner(ufl.grad(p), ufl.grad(q)) * dx(AIR)
       + ufl.inner(p('+') * n_s, w('+')) * dS)
F_M = (-rs_c * ufl.inner(u, w) * dx(SOLID)
       - (1.0 / c0_c**2) * ufl.inner(p, q) * dx(AIR)
       - r0_c * ufl.inner(ufl.dot(u('+'), n_a), q('+')) * dS)
aK_form = fem.form(F_K)
aM_form = fem.form(F_M)
L_form = fem.form(1j * omega_c * r0_c * ufl.inner(vn_c, q) * ds(INLET))

# Formas LINEALES (solo vectores, memoria despreciable) que dan  dA/dtheta · x  a partir de la solución wh:
wh = fem.Function(W)
dwh = fem.Function(W)
uh, ph_s = ufl.split(wh)
f_ymu  = fem.form(ufl.inner(2.0 * epsilon(uh), epsilon(w)) * dx(SOLID))                       # Kmu  x
f_ylam = fem.form(ufl.inner(ufl.tr(epsilon(uh)) * ufl.Identity(3), epsilon(w)) * dx(SOLID))   # Klam x
f_yMs  = fem.form(ufl.inner(uh, w) * dx(SOLID))                                               # Ms   x
f_yMf  = fem.form(ufl.inner(ph_s, q) * dx(AIR))                                               # Mf   x
f_yC2  = fem.form(ufl.inner(ufl.dot(uh('+'), n_a), q('+')) * dS)                              # C2   x

def vec_forma(forma):
    v_ = fem_petsc.assemble_vector(forma)
    v_.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
    fem_petsc.set_bc(v_, bcs)          # filas con BC -> 0 (igual que las filas con BC de la matriz)
    return v_

# ===================== SOLVER =====================
A_M = fem_petsc.create_matrix(aM_form)
A_K = fem_petsc.create_matrix(aK_form)
log_mem("matriz creada")

nominal = {'E_s': E_s, 'nu_s': nu_s, 'rho_s': rho_s, 'eta_s': eta_s, 'rho0': rho0, 'c0': c0}

def fijar_parametros(par):
    L_ = lame(par['E_s'], par['nu_s'], par['eta_s']); lm_, mu_ = L_.lmbda, L_.mu
    mu_c.value = mu_; lm_c.value = lm_
    rs_c.value = par['rho_s']; r0_c.value = par['rho0']; c0_c.value = par['c0']

# Los DOF fijados (u en el aire, p en el sólido, ~3/4 del sistema) valen 0 y sus filas/columnas son identidad: no aportan
# nada a la solución pero MUMPS los factorizaría con todo el patrón estructural (fill enorme). Se resuelve solo el
# sistema sobre los DOF libres (misma solución; los DOF fijados quedan en 0).
_par_cache = [None]
A = A_Kr = A_Mr = None
is_libre = scat = None
x_red = None
def _indices_libres():
    r0, r1 = A_K.getOwnershipRange()
    fijos = np.zeros(r1 - r0, dtype=bool)
    for bc in bcs:
        idx, n_own = bc.dof_indices()
        idx = idx[:n_own]
        fijos[idx[(idx >= 0) & (idx < r1 - r0)]] = True
    return PETSc.IS().createGeneral(np.arange(r0, r1, dtype=PETSc.IntType)[~fijos], comm=comm)

def ensamblar_sistema(par, w_):
    """Arma A(w) (reducida a DOF libres) y b(w) (completo) con los parámetros 'par'. A_K y A_M se re-ensamblan solo
    si cambian los parámetros."""
    global A, A_Kr, A_Mr, is_libre, scat, x_red
    clave = tuple(par[k] for k in sorted(par))
    if _par_cache[0] != clave:
        fijar_parametros(par)
        A_K.zeroEntries(); fem_petsc.assemble_matrix(A_K, aK_form, bcs=bcs); A_K.assemble()
        A_M.zeroEntries(); fem_petsc.assemble_matrix(A_M, aM_form, bcs=bcs, diag=0.0); A_M.assemble()
        if A is None:
            is_libre = _indices_libres()
            A_Kr = A_K.createSubMatrix(is_libre, is_libre)
            A_Mr = A_M.createSubMatrix(is_libre, is_libre)
            A = A_Kr.duplicate(copy=True)
            x_red = A.createVecRight()
            scat = PETSc.Scatter().create(x_red, None, wh.x.petsc_vec, is_libre)
        else:
            A_K.createSubMatrix(is_libre, is_libre, submat=A_Kr)
            A_M.createSubMatrix(is_libre, is_libre, submat=A_Mr)
        _par_cache[0] = clave
    omega_c.value = PETSc.ScalarType(w_)
    A_Kr.copy(A, structure=PETSc.Mat.Structure.SAME_NONZERO_PATTERN)
    A.axpy(w_**2, A_Mr, structure=PETSc.Mat.Structure.SAME_NONZERO_PATTERN)
    b_ = fem_petsc.assemble_vector(L_form)
    b_.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
    fem_petsc.set_bc(b_, bcs)          # bcs homogéneas: no hace falta apply_lifting
    return b_

def resolver(ksp_, b_, x_):
    """Resuelve A x = b sobre los DOF libres y deja x completo (DOF fijados = 0)."""
    br = b_.getSubVector(is_libre)
    ksp_.solve(br, x_red)
    b_.restoreSubVector(is_libre, br)
    x_.set(0.0)
    scat.scatter(x_red, x_, addv=PETSc.InsertMode.INSERT, mode=PETSc.ScatterMode.FORWARD)

_ksp_unico = None
def nuevo_ksp():
    global _ksp_unico
    if _ksp_unico is not None: return _ksp_unico
    _ksp_unico = tubo.crear_ksp_mumps(comm, A)
    return _ksp_unico

# Micrófonos: se localiza la celda una sola vez (solo celdas propias, para no contar dos veces con MPI)
bb = geometry.bb_tree(domain, domain.topology.dim)
n_owned = domain.topology.index_map(domain.topology.dim).size_local
def localizar(point):
    return tubo.localizar(point, bb, domain, n_owned)
pt_mic1 = np.array([[mic1_posx, mic_y, mic_z]])
pt_mic2 = np.array([[mic2_posx, mic_y, mic_z]])
cell_mic1, cell_mic2 = localizar(pt_mic1), localizar(pt_mic2)
ph = fem.Function(V_p)

def leer_mics(wh_):
    """p en ambos micrófonos a partir de un vector solución en W (sin collapse por frecuencia)."""
    wh_.x.scatter_forward()
    ph.x.array[:] = wh_.x.array[map_p]
    return tubo.evaluar_mics(ph, ((pt_mic1, cell_mic1), (pt_mic2, cell_mic2)), comm)

def calc_R_1(p1, p2, f_):
    """Procesamiento de dos micrófonos (mismos valores nominales que el código original)."""
    return tubo.reflexion(p1, p2, f_, c0, sep_mic, x_1)[1]

def dR_lineal(p1, p2, d1, d2, f_):
    """Cambio de R a PRIMER ORDEN por un cambio linealizado (d1, d2) de las presiones: dR = (dR/dH) dH,
    dH = (d2 p1 - p2 d1) / p1^2. No se usa calc_R_1(p1 + d1, p2 + d2) - R: cerca de una resonancia angosta, la
    extrapolación lineal de p a +1 sigma puede casi anular p + dp y R(p + dp) deja de tener sentido
    (regresion/diagnostico_c0/INFORME.md)."""
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * f_ / c0
        p1_ = p1 + 1e-15                     # mismo regularizador que calc_R_1
        H_ = p2 / p1_
        dH = (d2 * p1_ - p2 * d1) / p1_**2
        e_, ei_ = np.exp(1j * k_ * sep_mic), np.exp(-1j * k_ * sep_mic)
        return (e_ - ei_) / (e_ - H_)**2 * np.exp(2j * k_ * x_1) * dH

# ===================== BARRIDO PRINCIPAL + SENSIBILIDADES =====================
incert = {
    'E_s':   0.10,    # módulo de Young del EPDM                      10 %
    'nu_s':  0.02,    # razón de Poisson                              2 %
    'rho_s': 0.03,    # densidad del sólido                           3 %
    'eta_s': 0.10,    # factor de pérdidas                            10 %
    'rho0':  0.005,   # densidad del aire                             0.5 %
    'c0':    0.003,   # velocidad del sonido                          0.3 %
}   # (SUPUESTOS EDITABLES)

def sens_rhs(key, rel, w_, b_, y):
    """rhs = db - dA x para un cambio relativo 'rel' del parámetro (linealizado). y = (Kmu x, Klam x, Ms x, Mf x, C2 x)."""
    y_mu, y_lam, y_Ms, y_Mf, y_C2 = y
    L_ = lame(E_s, nu_s, eta_s); lm_, mu_ = L_.lmbda, L_.mu
    r_ = b_.duplicate(); r_.set(0.0)
    if key == 'E_s':
        r_.axpy(-rel * mu_, y_mu); r_.axpy(-rel * lm_, y_lam)
    elif key == 'nu_s':
        dn = rel * nu_s
        dmu = -mu_ / (1 + nu_s) * dn
        dlm = lm_ * (1 / nu_s - 1 / (1 + nu_s) + 2 / (1 - 2 * nu_s)) * dn
        r_.axpy(-dmu, y_mu); r_.axpy(-dlm, y_lam)
    elif key == 'eta_s':
        de = rel * eta_s if eta_s > 0 else rel
        dmu = 1j * E_s * de / (2 * (1 + nu_s))
        dlm = 1j * E_s * de * nu_s / ((1 + nu_s) * (1 - 2 * nu_s))
        r_.axpy(-dmu, y_mu); r_.axpy(-dlm, y_lam)
    elif key == 'rho_s':
        r_.axpy(w_**2 * rel * rho_s, y_Ms)
    elif key == 'rho0':
        r_.axpy(w_**2 * rel * rho0, y_C2)
        r_.axpy(rel, b_)                         # db = rel * b (b es proporcional a rho0)
    elif key == 'c0':
        r_.axpy(-2 * w_**2 / c0**3 * rel * c0, y_Mf)
    return r_

nF = len(freq)
i_val = nF // 2
p_mic1_arr = np.zeros(nF, dtype=complex)
p_mic2_arr = np.zeros(nF, dtype=complex)
dRc = {k: np.zeros(nF, dtype=complex) for k in incert}   # cambio de R por +1 sigma de cada parámetro
t_comp = t_solve = t_sens = t_probe = 0.0
log("Iniciando barrido FSI (una matriz, un KSP por frecuencia, sensibilidades por reutilización de la factorización)...")
t_inicio = time.time()
for i, f in enumerate(freq):
    w_ = 2 * np.pi * f
    t0 = time.time()
    b = ensamblar_sistema(nominal, w_)
    t_comp += time.time() - t0
    if i == 0:
        log_mem("primer ensamblado")

    t0 = time.time()
    ksp = nuevo_ksp()
    resolver(ksp, b, wh.x.petsc_vec)          # factorización + resolución
    if ksp.getConvergedReason() < 0:
        log(f"ADVERTENCIA: KSP no convergió en f = {f:.1f} Hz (razón {ksp.getConvergedReason()})")
    t_solve += time.time() - t0
    if i == 0:
        log_mem("primera factorización")

    t0 = time.time()
    p1, p2 = leer_mics(wh)
    p_mic1_arr[i], p_mic2_arr[i] = p1, p2
    t_probe += time.time() - t0

    if CALCULAR_ERRORES:
        t0 = time.time()
        wh.x.scatter_forward()
        y = tuple(vec_forma(fm) for fm in (f_ymu, f_ylam, f_yMs, f_yMf, f_yC2))
        R0 = calc_R_1(p1, p2, f)
        for key, rel in incert.items():
            r_ = sens_rhs(key, rel, w_, b, y)
            resolver(ksp, r_, dwh.x.petsc_vec)               # reutiliza la factorización de esta frecuencia
            d1, d2 = leer_mics(dwh)
            dRc[key][i] = dR_lineal(p1, p2, d1, d2, f)
            r_.destroy()
        t_sens += time.time() - t0

        if VALIDAR and i == i_val:
            # Validación: sensibilidad linealizada vs. re-resolución completa con el parámetro desplazado en eps
            eps = 1e-4
            for key in ('E_s', 'rho0', 'c0'):
                r_ = sens_rhs(key, eps, w_, b, y)
                resolver(ksp, r_, dwh.x.petsc_vec); d1, d2 = leer_mics(dwh); r_.destroy()
                dR_lin = dR_lineal(p1, p2, d1, d2, f)
                par2 = dict(nominal); par2[key] = nominal[key] * (1 + eps)
                b2 = ensamblar_sistema(par2, w_)         # sobrescribe A: el ksp anterior ya no se usa después
                ksp2 = nuevo_ksp(); resolver(ksp2, b2, dwh.x.petsc_vec)
                q1, q2 = leer_mics(dwh); b2.destroy()
                dR_full = calc_R_1(q1, q2, f) - R0
                log(f"Validación sensibilidad [{key}] a {f:.0f} Hz: |dR_lineal| = {abs(dR_lin):.3e}, |dR_completo| = {abs(dR_full):.3e}, "
                    f"diferencia relativa = {abs(dR_lin - dR_full) / (abs(dR_full) + 1e-300):.2e}")
            b = ensamblar_sistema(nominal, w_)           # restaura A nominal
    b.destroy()

    if rank == 0 and (i == 2 or (i + 1) % 10 == 0 or i == 0):
        el = time.time() - t_inicio
        print(f"[{i+1}/{nF}] f = {f:7.1f} Hz | transcurrido {el/60:5.1f} min | restante estimado {el/(i+1)*(nF-i-1)/60:5.1f} min", flush=True)

if INFORME_TIEMPOS:
    log(f"Tiempos: ensamblar A+b {t_comp:.1f} s | factorizar+resolver {t_solve:.1f} s | "
        f"leer micrófonos {t_probe:.1f} s | sensibilidades {t_sens:.1f} s | total barrido {(time.time()-t_inicio)/60:.1f} min")

# ===================== CONTROL DE ENERGÍA (eta_s = 0) =====================
if CONTROL_ENERGIA:
    v0 = dict(nominal); v0['eta_s'] = 0.0
    A_ctrl = []
    for i_ in sorted(set([0, nF // 2, nF - 1])):
        w_ = 2 * np.pi * freq[i_]
        b_c = ensamblar_sistema(v0, w_)
        ksp_c = nuevo_ksp()
        resolver(ksp_c, b_c, wh.x.petsc_vec)
        b_c.destroy()
        q1, q2 = leer_mics(wh)
        A_ctrl.append(1 - abs(calc_R_1(q1, q2, freq[i_]))**2)
    log("Control eta_s = 0 (A debe ser ~0, ~1e-10 o menos):", np.array2string(np.asarray(A_ctrl), precision=2))

# ===================== ABSORCIÓN Y REFLEXIÓN =====================
H12, R_m = tubo.reflexion(p_mic1_arr, p_mic2_arr, freq, c0, sep_mic, x_1)
A_m = tubo.absorcion(R_m)

# ===================== ERRORES, CSV Y GRÁFICOS (solo rango 0) =====================
if rank == 0:
    _UNID = {'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}   # [regresión] unidades de las series
    datos = {'f [Hz]': freq}
    for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr), ('H12', H12), ('R', R_m)):
        datos[f'{nombre}_Re [{_UNID[nombre]}]'] = arr.real
        datos[f'{nombre}_Im [{_UNID[nombre]}]'] = arr.imag
        datos[f'{nombre}_abs [{_UNID[nombre]}]'] = np.abs(arr)
    datos['A [-]'] = A_m
    banda_R = banda_A = None
    if CALCULAR_ERRORES:
        var = {k: 0.0 for k in ('R_Re', 'R_Im', 'R_abs', 'R_cplx', 'A')}
        for key in incert:
            dR = dRc[key]
            dRabs = (np.conj(R_m) * dR).real / np.abs(R_m)    # d|R| a primer orden
            dA = -2 * (np.conj(R_m) * dR).real                 # dA a primer orden (A = 1 - |R|^2)
            var['R_Re'] = var['R_Re'] + dR.real**2
            var['R_Im'] = var['R_Im'] + dR.imag**2
            var['R_abs'] = var['R_abs'] + dRabs**2
            var['R_cplx'] = var['R_cplx'] + np.abs(dR)**2
            var['A'] = var['A'] + dA**2
            datos[f'dR_abs_por_{key}(+1sigma) [-]'] = dRabs
            datos[f'dA_por_{key}(+1sigma) [-]'] = dA
        sd = {k: np.sqrt(v) for k, v in var.items()}
        datos['R_Re_err_std [-]'] = sd['R_Re']; datos['R_Im_err_std [-]'] = sd['R_Im']
        datos['R_abs_err_std [-]'] = sd['R_abs']; datos['R_complejo_err_std [-]'] = sd['R_cplx']
        datos['A_err_std [-]'] = sd['A']
        datos['R_abs_inf [-]'] = np.clip(np.abs(R_m) - sd['R_abs'], 0, 1)
        datos['R_abs_sup [-]'] = np.clip(np.abs(R_m) + sd['R_abs'], 0, 1)
        datos['A_inf [-]'] = np.clip(A_m - sd['A'], 0, 1)
        datos['A_sup [-]'] = np.clip(A_m + sd['A'], 0, 1)
        banda_R = (datos['R_abs_inf [-]'], datos['R_abs_sup [-]'])
        banda_A = (datos['A_inf [-]'], datos['A_sup [-]'])

    # [regresión] impedancia de superficie en el plano x_front (cara de la muestra), con la R ya calculada
    _Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)
    datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
    datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag
    pd.DataFrame(datos).to_csv(f'resultados_tarea3{cfg.suf}.csv', index=False, float_format='%.10e', encoding='utf-8')
    parametros = {'h_tube [m]': h_tube, 'L_air1 [m]': L_air1, 'L_air2 [m]': L_air2, 'N_cols [-]': N_cols,
                  'w_col [m]': w_col, 'd_col [m]': d_col, 'h_col [m]': h_col, 'gap_x [m]': gap_x,
                  'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1, 'v_n [m/s]': v_n,
                  'meshsize_air [m]': meshsize_air, 'meshsize_solid [m]': meshsize_solid,
                  'procesos_MPI [-]': comm.size}
    UNIDADES_NOMINAL = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}   # [regresión]
    for k_, v_ in nominal.items():
        parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = v_
    for k_inc, v_inc in incert.items():
        parametros[f'incert_rel_{k_inc} [-]'] = v_inc
    pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
        f'parametros_tarea3{cfg.suf}.csv', index=False, float_format='%.10e', encoding='utf-8')
    print('CSV guardados: resultados_tarea3%s.csv (%d filas, %d columnas) y parametros_tarea3%s.csv' % (cfg.suf, len(freq), len(datos), cfg.suf))

    plt.figure(figsize=(10, 5))
    plt.plot(freq, np.abs(R_m), "r-", lw=2, label="Reflexión simulada ($|R|$)")
    if banda_R is not None:
        plt.fill_between(freq, banda_R[0], banda_R[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (sensibilidad de primer orden)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel(r"Coeficiente de Reflexión ($|R|$)", fontsize=12)
    plt.title("Módulo de Reflexión - Múltiples Columnas Encastradas (Tarea 3)", fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.xlim(freq[0], freq[-1])
    plt.ylim(0, 1.05)
    plt.legend()
    plt.savefig(f"tarea3_reflexion_columnas{cfg.suf}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.plot(freq, A_m, "b-", lw=2, label=r"Absorción simulada ($alpha$)")
    if banda_A is not None:
        plt.fill_between(freq, banda_A[0], banda_A[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (sensibilidad de primer orden)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel(r"Coeficiente de absorción ($alpha$)", fontsize=12)
    plt.title("Coeficiente de Absorción - Múltiples Columnas Encastradas (Tarea 3)", fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.xlim(freq[0], freq[-1])
    plt.ylim(0, max(1.3 * np.nanmax(A_m), 1e-9))   # escala ajustada: A es ~1e-3
    plt.legend()
    plt.savefig(f"tarea3_absorcion_columnas{cfg.suf}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.semilogy(freq, np.maximum(A_m, 1e-16), "b-", lw=2, label=r"$A = 1-|R|^2$")
    plt.semilogy(freq, np.maximum(1 - np.abs(R_m), 1e-16), "r--", lw=1.5, label=r"$1-|R|$")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel("Magnitud (escala log)", fontsize=12)
    plt.title("Absorción y 1-|R| en escala logarítmica", fontsize=14)
    plt.grid(True, alpha=0.3, which="both")
    plt.xlim(freq[0], freq[-1])
    plt.legend()
    plt.savefig(f"tarea3_absorcion_log{cfg.suf}.png", dpi=150, bbox_inches="tight")
    print(f"Resumen: A min = {np.nanmin(A_m):.3e}, A max = {np.nanmax(A_m):.3e}, |R| medio = {np.nanmean(np.abs(R_m)):.6f}")
    if cfg.mostrar: plt.show()
