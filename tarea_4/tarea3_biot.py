# Tarea 3 (poroelástico, Biot): columnas de material poroelástico encastradas en el tubo de impedancia virtual.
# MISMO experimento que tarea3_materiales.py (geometría, malla, micrófonos, frecuencias, c0 = sqrt(gamma P0/rho0) como en el modo
# 'granular', entrada de velocidad, dos micrófonos ISO 10534-2, convención e^{+j w t}, PETSc complejo, MUMPS).
# Cambia SOLO el material: formulación mixta (u, p) de Atalla, Panneton & Debergue (1998) (Allard & Atalla 2009, Ap. 6.A y cap. 13).
#
#   Incógnitas por nodo: u (3 componentes del marco) + p (presión del fluido intersticial) = 4 DOF/nodo en el material.
#   En el aire solo p; u se fija a 0 fuera de las columnas y en el piso (encastre), igual que el bloque 'elastico' del repo.
#
#   Ecuaciones (Allard & Atalla, 13.3 / 13.4), e^{+j w t}:
#      div sigma_hat(u) + w^2 rho_t u + gam grad p = 0
#      Lap p + w^2 (rho22/R) p - w^2 (rho22/phi^2) gam div u = 0         [signo "-" confirmado con (11.52); el (6.A.21) impreso lo trae con "+"]
#   Forma débil (13.4) con la ecuación de p multiplicada por rho0 w^2 (misma normalización que los demás scripts del repo):
#      u :  int sigma_hat(u):e(w) - w^2 rho_t u.w - gam grad p.w                                   (en el material)
#      p :  int [rho0 phi^2/rho22 grad p.grad q - rho0 w^2 phi^2/R p q] - rho0 w^2 gam u.grad q    (en el material)
#           int grad p.grad q - (w/c0)^2 p q                                                          (en el aire)
#   Interfaz material-aire (continuidad de tensión total, de p y del flujo, 13.16): se deduce que el único acople superficial es
#      cK = 1 - phi (1 + Q/R) = Kb/Ks   ( = 0 con granos incompresibles, Ks -> inf):  +cK int p n.w dS  y  +rho0 w^2 cK int u.n q dS.
#
#   Todas las matrices son independientes de w y de los parámetros: A(w) = sum_k c_k(w, par) A_k. Se ensamblan UNA vez (solo sobre
#   los DOF libres) y por frecuencia hay UNA matriz, UN KSP/MUMPS (análisis simbólico una vez) y las sensibilidades de primer orden
#   reutilizan la factorización: dx = -A^{-1}(dA x - db), con dA x = sum_k dc_k (A_k x)  (cambio exacto de los coeficientes).
#
#   Uso (serie):   python tarea3_biot.py
#   Variables de entorno opcionales (pruebas/validaciones; ninguna cambia el experimento por defecto):
#     MATERIAL=<clave de MATERIALES>   BIOT_E_S=<Pa> (barrido de E)   NFREQ=<n>   FREQ_RANGO=fmin,fmax,n   MALLA_FACTOR=<f>
#     GEOMETRIA=columnas|capa1d (capa1d: capa de espesor h_col a todo el ancho, contra pared rígida, con deslizamiento lateral: es la
#     geometría de la validación contra la matriz de transferencia 1D)   NOVAL=1 (sin validaciones internas)   NO_SHOW=1
import os
import sys
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import faulthandler
faulthandler.enable()
import resource
import dolfinx
import gmsh
from mpi4py import MPI
from petsc4py import PETSc
PETSc.Options()["mat_mumps_icntl_14"] = 100

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import biot_coeficientes as bc

comm = MPI.COMM_WORLD
rank = comm.rank
def log(*a):
    if rank == 0:
        print(*a, flush=True)

def log_mem(etiqueta):
    log(f"[memoria] {etiqueta}: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB (máx. por proceso)")

GEOMETRIA = os.environ.get('GEOMETRIA', 'columnas')

# ===================== GEOMETRÍA Y COLUMNAS (idéntico a tarea3_materiales.py) =====================
h_tube  = 6.7e-2
L_air1  = 0.61
L_air2  = 0.05

N_cols = 4
w_col = 0.015
d_col = 0.03
h_col = 0.05
gap_x = 0.015

if GEOMETRIA == 'capa1d':      # validación 1D: una capa de espesor h_col (todo el ancho y alto del tubo), pared rígida al fondo
    N_cols, w_col, d_col, gap_x, L_air2 = 1, h_col, h_tube, 0.0, 0.0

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
rho0 = bc.AIRE['rho0']
c0 = np.sqrt(bc.AIRE['gamma'] * bc.AIRE['P_0'] / rho0)   # igual que el modo 'granular' (mismo c0 en aire y poros; K_f -> gamma P0 en alta frecuencia)
v_n  = 1e-5
freq = np.linspace(100, 1000, 100)
if os.environ.get('FREQ_RANGO'):
    _f0, _f1, _n = os.environ['FREQ_RANGO'].split(',')
    freq = np.linspace(float(_f0), float(_f1), int(_n))
if os.environ.get('NFREQ'): freq = freq[:int(os.environ['NFREQ'])]

# ===================== MATERIAL DE LAS COLUMNAS =====================
# TODOS los valores son SUPUESTOS (no datos medidos). Para las esferas, E_s, nu_s y eta_s del esqueleto son INCERTIDUMBRES: se barre
# E_s en {1e7, 1e8, 1e9} Pa (variable BIOT_E_S); 1e8 es solo el valor central del barrido, no una medida. Las esferas toman los
# parámetros JCAL de las mismas relaciones de empaquetado que el modo 'granular' (a, phi) -> JCAL/phi == granular (test unitario).
def jcal_esferas(a, phi):
    beta = (1 - phi)**(1/3)
    K0 = (a**2 / (3 * beta**2)) * ((2 + 3 * beta**5) / (beta * (3 + 2 * beta**5)) - 1)
    th0 = (a**2 / 15) * ((5 - 9 * beta + 5 * beta**3 - beta**6) / beta**3)
    return dict(phi=phi, sigma=bc.AIRE['eta_aire'] / K0, alpha_inf=(3 - phi) / 2, Lambda=a * (2/9) * phi * (3 - phi) / (1 - phi),
                Lambda_p=a * (2/3) * phi / (1 - phi), k0_p=th0)

rho_vidrio = 2500.0     # SUPUESTO: densidad del vidrio (rho1 = (1-phi) rho_vidrio, la resina se desprecia)
MATERIALES = {
    'esferas_vidrio_resina_biot': dict(modelo='biot', **jcal_esferas(0.5e-3, 0.40), rho1=(1 - 0.40) * rho_vidrio,
                                       E_s=1.0e8, nu_s=0.30, eta_s=0.05, Ks=None),
    'esferas_vidrio_0.25mm_biot': dict(modelo='biot', **jcal_esferas(0.25e-3, 0.40), rho1=(1 - 0.40) * rho_vidrio,
                                       E_s=1.0e8, nu_s=0.30, eta_s=0.05, Ks=None),
    # espuma blanda: parámetros típicos de espuma de poliuretano/fibra liviana (SUPUESTOS; k0' ~ q0 es solo una estimación)
    'espuma_blanda_biot': dict(modelo='biot', phi=0.97, sigma=25e3, alpha_inf=1.02, Lambda=90e-6, Lambda_p=180e-6,
                               k0_p=bc.AIRE['eta_aire'] / 25e3, rho1=30.0, E_s=1.5e5, nu_s=0.30, eta_s=0.10, Ks=None),
}
MATERIAL = os.environ.get('MATERIAL', 'esferas_vidrio_resina_biot')
MAT = dict(MATERIALES[MATERIAL])
SUF = '_' + MATERIAL
if os.environ.get('BIOT_E_S'):
    MAT['E_s'] = float(os.environ['BIOT_E_S'])
    SUF += f"_E{MAT['E_s']:.0e}"
MALLA_FACTOR = float(os.environ.get('MALLA_FACTOR', '1.0'))
if MALLA_FACTOR != 1.0: SUF += f'_malla{MALLA_FACTOR:g}'
if GEOMETRIA != 'columnas': SUF += '_' + GEOMETRIA
if os.environ.get('NOSUF'): SUF = ''

nominal = {k: MAT[k] for k in ('phi', 'sigma', 'alpha_inf', 'Lambda', 'Lambda_p', 'k0_p', 'rho1', 'E_s', 'nu_s', 'eta_s', 'Ks')}
nominal.update(bc.AIRE)
# incertidumbres relativas 1-sigma (SUPUESTOS EDITABLES). Las dos primeras claves (E_s, nu_s) se validan contra diferencias finitas.
incert = {'E_s': 0.10, 'nu_s': 0.02, 'eta_s': 0.10, 'rho1': 0.03, 'phi': 0.03, 'sigma': 0.10, 'alpha_inf': 0.05,
          'Lambda': 0.10, 'Lambda_p': 0.10, 'k0_p': 0.10, 'rho0': 0.005, 'P_0': 0.003}

# Opciones
CALCULAR_ERRORES = True
VALIDAR = os.environ.get('NOVAL') is None
CONTROL_ENERGIA = os.environ.get('NOVAL') is None
INFORME_TIEMPOS = True

# ===================== MALLA GMSH (solo rango 0; idéntica a tarea3_materiales.py) =====================
meshsize_air = 0.020 * MALLA_FACTOR
meshsize_solid = 0.010 * MALLA_FACTOR
msh_filename = f"Tubo_Biot_{GEOMETRIA}_{MALLA_FACTOR:g}.msh"

AIR, SOLID, INLET = 1, 2, 3

pillar_bounds = []
x_curr = x_front
y_start = (h_tube - d_col) / 2
for i in range(N_cols):
    pillar_bounds.append((x_curr, x_curr + w_col, y_start, y_start + d_col, 0.0, h_col if GEOMETRIA == 'columnas' else h_tube))
    x_curr += w_col + gap_x

if rank == 0:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("Tubo_Columnas_Biot")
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
        cx, cy, cz = (xmin + xmax) / 2, (ymin + ymax) / 2, (zmin + zmax) / 2
        dentro = any(b[0] - 1e-6 < cx < b[1] + 1e-6 and b[2] - 1e-6 < cy < b[3] + 1e-6 and b[4] - 1e-6 < cz < b[5] + 1e-6
                     and (xmax - xmin) < (b[1] - b[0]) + 1e-6 for b in pillar_bounds)
        (solid_vols if dentro else air_vols).append(tag)

    inlet_s = []
    for dim, tag in gmsh.model.getEntities(2):
        x0, _, _, x1, _, _ = gmsh.model.getBoundingBox(dim, tag)
        if abs(x0) < 1e-6 and abs(x1) < 1e-6:
            inlet_s.append(tag)

    gmsh.model.addPhysicalGroup(3, air_vols, AIR, "Omega_f")
    gmsh.model.addPhysicalGroup(3, solid_vols, SOLID, "Omega_poro")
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
from dolfinx import fem, geometry, io
from dolfinx.fem import petsc as fem_petsc
import ufl
import basix.ufl

assert np.dtype(PETSc.ScalarType).kind == "c", "PETSc debe estar compilado en modo complejo."

mesh_data = gmshio.read_from_msh(msh_filename, comm, 0, gdim=3)
domain = mesh_data.mesh
cell_tags = mesh_data.cell_tags
facet_tags = mesh_data.facet_tags
domain.topology.create_connectivity(domain.topology.dim - 1, domain.topology.dim)

with io.XDMFFile(comm, f"geometria_tarea3{SUF}.xdmf", "w") as xdmf:
    xdmf.write_mesh(domain)
    xdmf.write_meshtags(cell_tags, domain.geometry)
    xdmf.write_meshtags(facet_tags, domain.geometry)

def calc_R_1(p1, p2, f_):
    """Procesamiento de dos micrófonos (idéntico a tarea3_materiales.py)."""
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * f_ / c0
        H_ = p2 / (p1 + 1e-15)
        return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)

# ===================== ESPACIO MIXTO (u, p) =====================
u_elem = basix.ufl.element("Lagrange", domain.basix_cell().name, 2, shape=(domain.geometry.dim,))
p_elem = basix.ufl.element("Lagrange", domain.basix_cell().name, 2)
W = fem.functionspace(domain, basix.ufl.mixed_element([u_elem, p_elem]))
V_u, _ = W.sub(0).collapse()
V_p, map_p = W.sub(1).collapse()

# ====== RESTRICCIONES GEOMÉTRICAS (DOF PINNING) ======
tol = 1e-5
en_columna = lambda x, pb, t: ((x[0] > pb[0] - t) & (x[0] < pb[1] + t) & (x[1] > pb[2] - t) & (x[1] < pb[3] + t) &
                               (x[2] > pb[4] - t) & (x[2] < pb[5] + t))

def pin_u(x):
    """u = 0 fuera de las columnas (aire) y en el piso z=0 (encastre). En 'capa1d': fuera de la capa y en la pared rígida del fondo."""
    in_air = np.ones_like(x[0], dtype=bool)
    for pb in pillar_bounds:
        in_air = in_air & (~en_columna(x, pb, tol))
    if GEOMETRIA == 'capa1d':
        return in_air | (x[0] > x_back - tol)
    return (x[2] < tol) | in_air

dofs_u = fem.locate_dofs_geometrical((W.sub(0), V_u), pin_u)
u_zero = fem.Function(V_u); u_zero.x.array[:] = 0.0
bcs = [fem.dirichletbc(u_zero, dofs_u, W.sub(0))]
# NOTA: a diferencia del bloque 'elastico', p NO se fija dentro de la columna: p es incógnita del material poroso.
if GEOMETRIA == 'capa1d':      # deslizamiento lateral: u_y = 0 en las caras y=0,h ; u_z = 0 en z=0,h  (problema exactamente 1D)
    for comp, eje in ((1, 1), (2, 2)):
        Wc = W.sub(0).sub(comp)
        Vc, _ = Wc.collapse()
        d_ = fem.locate_dofs_geometrical((Wc, Vc), lambda x, e=eje: np.isclose(x[e], 0.0, atol=tol) | np.isclose(x[e], h_tube, atol=tol))
        z_ = fem.Function(Vc); z_.x.array[:] = 0.0
        bcs.append(fem.dirichletbc(z_, d_, Wc))

log(f"DOFs totales (u:3 + p:1 por nodo P2): {W.dofmap.index_map.size_global * W.dofmap.index_map_bs}  |  procesos MPI: {comm.size}  |  material: {MATERIAL} (biot)  |  geometría: {GEOMETRIA}")

# ===================== FORMULACIÓN VARIACIONAL (matrices base independientes de w y de los parámetros) =====================
dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)
dS = ufl.Measure("dS", domain=domain)
(u, p) = ufl.TrialFunctions(W)
(w, q) = ufl.TestFunctions(W)

def eps_(u_): return ufl.sym(ufl.grad(u_))

V_DG0 = fem.functionspace(domain, ("DG", 0))
marker_s = fem.Function(V_DG0)
dofmap_dg0 = V_DG0.dofmap
for cell in cell_tags.find(SOLID):
    marker_s.x.array[dofmap_dg0.cell_dofs(cell)] = 1.0
marker_s.x.scatter_forward()
with io.VTXWriter(comm, f"marcador_solido{SUF}.bp", [marker_s]) as vtx:
    vtx.write(0.0)
n_facet = ufl.FacetNormal(domain)
n_s = n_facet('+') * (marker_s('+') - marker_s('-'))        # normal exterior del material poroso

USA_CK = nominal['Ks'] is not None                          # con granos incompresibles cK = 0: no hay acople superficial
formas = {
    'Kmu':  ufl.inner(2.0 * eps_(u), eps_(w)) * dx(SOLID),                              # N
    'Klam': ufl.inner(ufl.tr(eps_(u)) * ufl.Identity(3), eps_(w)) * dx(SOLID),          # lambda_hat
    'Mu':   ufl.inner(u, w) * dx(SOLID),                                                # -w^2 rho_t
    'Cup':  ufl.inner(ufl.grad(p), w) * dx(SOLID),                                      # -gam
    'KpP':  ufl.inner(ufl.grad(p), ufl.grad(q)) * dx(SOLID),                            # rho0 phi^2 / rho22
    'MpP':  ufl.inner(p, q) * dx(SOLID),                                                # -rho0 w^2 phi^2 / R
    'Cpu':  ufl.inner(u, ufl.grad(q)) * dx(SOLID),                                      # -rho0 w^2 gam
    'KpA':  ufl.inner(ufl.grad(p), ufl.grad(q)) * dx(AIR),                              # 1
    'MpA':  ufl.inner(p, q) * dx(AIR),                                                  # -(w/c0)^2
}
if USA_CK:
    formas['Gup'] = ufl.inner(p('+') * n_s, w('+')) * dS                                # +cK
    formas['Gpu'] = ufl.inner(ufl.dot(u('+'), n_s), q('+')) * dS                        # +rho0 w^2 cK
nombres = list(formas)
L_form = fem.form(ufl.inner(1.0, q) * ds(INLET))             # b = j w rho0 v_n * b_base

wh = fem.Function(W)
dwh = fem.Function(W)

def _indices_libres(A_full):
    r0, r1 = A_full.getOwnershipRange()
    fijos = np.zeros(r1 - r0, dtype=bool)
    for bc_ in bcs:
        idx, n_own = bc_.dof_indices()
        idx = idx[:n_own]
        fijos[idx[(idx >= 0) & (idx < r1 - r0)]] = True
    return PETSc.IS().createGeneral(np.arange(r0, r1, dtype=PETSc.IntType)[~fijos], comm=comm)

# Los DOF fijados valen 0: se resuelve solo sobre los libres (misma solución; ver tarea3_rapido.py).
t0 = time.time()
mats = []
is_libre = None
for nm in nombres:
    fm = fem.form(formas[nm])
    A_full = fem_petsc.create_matrix(fm)
    A_full.zeroEntries()
    fem_petsc.assemble_matrix(A_full, fm, bcs=bcs, diag=0.0)
    A_full.assemble()
    if is_libre is None:
        is_libre = _indices_libres(A_full)
    mats.append(A_full.createSubMatrix(is_libre, is_libre))
    A_full.destroy()
log(f"Matrices base ({len(mats)}) ensambladas y reducidas en {time.time() - t0:.1f} s  |  DOF libres: {is_libre.getSize()}")
log_mem("matrices base")

A = mats[0].duplicate(copy=True)                              # patrón = unión de todos
for m_ in mats[1:]:
    A.axpy(1.0, m_, structure=PETSc.Mat.Structure.DIFFERENT_NONZERO_PATTERN)
x_red = A.createVecRight()
scat = PETSc.Scatter().create(x_red, None, wh.x.petsc_vec, is_libre)
b_base_full = fem_petsc.assemble_vector(L_form)
b_base_full.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
fem_petsc.set_bc(b_base_full, bcs)
b_base = b_base_full.getSubVector(is_libre)

def coefs(par, w_, modo='normal'):
    """Vector de coeficientes c_k(w, par) (mismo orden que 'nombres'). modo: 'normal' | 'sin_perdidas' | 'aire' (control: A debe ser ~0)."""
    r0 = par['rho0']
    c0_ = np.sqrt(par['gamma'] * par['P_0'] / r0)
    air = np.array([1.0, -w_**2 / c0_**2], dtype=complex)          # KpA, MpA
    if modo == 'aire':     # columnas llenas de aire: p igual que en el aire, u desacoplado (rigidez/masa cualesquiera no singulares)
        N_, _, lam_ = bc.marco(par)
        c = [N_, lam_, -w_**2 * par['rho1'], 0.0, 1.0, -w_**2 / c0_**2, 0.0, air[0], air[1]]
        return np.array(c + ([0.0, 0.0] if USA_CK else []), dtype=complex)
    cf = bc.coef_biot(w_, par, sin_perdidas=(modo == 'sin_perdidas'))
    phi = par['phi']
    c = [cf['N'], cf['lam_hat'], -w_**2 * cf['rho_t'], -cf['gam'],
         r0 * phi**2 / cf['rho22'], -r0 * w_**2 * phi**2 / cf['R'], -r0 * w_**2 * cf['gam'], air[0], air[1]]
    if USA_CK:
        c += [cf['cK'], r0 * w_**2 * cf['cK']]
    return np.array(c, dtype=complex)

def ensamblar_sistema(par, w_, modo='normal'):
    """A(w) = sum_k c_k A_k (un axpy por matriz base) y b(w) = j w rho0 v_n b_base."""
    A.zeroEntries()
    for c_, m_ in zip(coefs(par, w_, modo), mats):
        if c_ != 0:
            A.axpy(complex(c_), m_, structure=PETSc.Mat.Structure.SUBSET_NONZERO_PATTERN)
    b_ = b_base.copy()
    b_.scale(1j * w_ * par['rho0'] * v_n)
    return b_

_ksp_unico = None
def nuevo_ksp():
    global _ksp_unico
    if _ksp_unico is not None: return _ksp_unico
    k_ = PETSc.KSP().create(comm)
    k_.setOperators(A)
    k_.setType(PETSc.KSP.Type.PREONLY)
    k_.getPC().setType(PETSc.PC.Type.LU)
    k_.getPC().setFactorSolverType("mumps")
    k_.setFromOptions()
    _ksp_unico = k_
    return k_

def resolver(ksp_, b_red, x_full):
    """Resuelve sobre los DOF libres y deja la solución completa en x_full (DOF fijados = 0)."""
    ksp_.solve(b_red, x_red)
    x_full.set(0.0)
    scat.scatter(x_red, x_full, addv=PETSc.InsertMode.INSERT, mode=PETSc.ScatterMode.FORWARD)

# Micrófonos
bb = geometry.bb_tree(domain, domain.topology.dim)
n_owned = domain.topology.index_map(domain.topology.dim).size_local
def localizar(point):
    cands = geometry.compute_collisions_points(bb, point)
    cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
    cells = np.asarray([c for c in cells if c < n_owned], dtype=np.int32)
    return cells[:1]
pt_mic1 = np.array([[mic1_posx, mic_y, mic_z]])
pt_mic2 = np.array([[mic2_posx, mic_y, mic_z]])
cell_mic1, cell_mic2 = localizar(pt_mic1), localizar(pt_mic2)
ph = fem.Function(V_p)

def leer_mics(wh_):
    wh_.x.scatter_forward()
    ph.x.array[:] = wh_.x.array[map_p]
    out = []
    for pt, cell in ((pt_mic1, cell_mic1), (pt_mic2, cell_mic2)):
        val = 0j
        if len(cell) > 0:
            val = complex(np.asarray(ph.eval(pt, cell)).reshape(-1)[0])
        out.append(comm.allreduce(val, op=MPI.SUM))
    return out[0], out[1]

def rhs_sens(par_nom, key, rel, w_, b_, y, c_nom):
    """rhs = db - dA x (linealizado en x, cambio EXACTO de los coeficientes) para un cambio relativo 'rel' de 'key'.
    y[k] = A_k x (en DOF libres)."""
    par2 = dict(par_nom); par2[key] = par_nom[key] * (1 + rel)
    dc = coefs(par2, w_) - c_nom
    r_ = b_.duplicate(); r_.set(0.0)
    for dc_k, y_k in zip(dc, y):
        if dc_k != 0:
            r_.axpy(-complex(dc_k), y_k)
    if key == 'rho0':
        r_.axpy(rel, b_)               # db = (drho0/rho0) b
    return r_

# ===================== PROPIEDADES POR FRECUENCIA (para el CSV) y CRITERIOS DE VALIDEZ =====================
w_arr = 2 * np.pi * freq
cfs = [bc.coef_biot(w_, nominal) for w_ in w_arr]
extra_cols = {}
_UB = {'rho11': 'kg/m^3', 'rho12': 'kg/m^3', 'rho22': 'kg/m^3', 'P': 'Pa', 'Q': 'Pa', 'R': 'Pa', 'gam': '-', 'rho_t': 'kg/m^3', 'K_f': 'Pa', 'rho_eq': 'kg/m^3'}   # [regresión] unidades
for k_ in ('rho11', 'rho12', 'rho22', 'P', 'Q', 'R', 'gam', 'rho_t', 'K_f', 'rho_eq'):
    extra_cols[f'Biot_{k_}_Re [{_UB[k_]}]'] = np.array([np.real(c[k_]) for c in cfs])     # prefijo Biot_: 'R' chocaría con la reflexión R_Re/R_Im
    extra_cols[f'Biot_{k_}_Im [{_UB[k_]}]'] = np.array([np.imag(c[k_]) for c in cfs])
f_d = bc.f_desacople(nominal)
f_r = bc.f_resonancia_marco(nominal, h_col)
KcKf = np.array([bc.criterio_FSI(w_, nominal)[0] for w_ in w_arr])
FSI = np.array([bc.criterio_FSI(w_, nominal)[1] for w_ in w_arr])
extra_cols['|Kc/Kf| [-]'] = KcKf
extra_cols['FSI [-]'] = FSI
# [regresión] Zc y kc del fluido de los poros con MARCO RÍGIDO (JCAL, bc.fluido_poros), por volumen total: rho_g = rho_eq/phi, K_g = K_f/phi
_rho_p = np.array([c['rho_eq'] for c in cfs]); _K_p = np.array([c['K_f'] for c in cfs])
_Zc = np.sqrt(_rho_p * _K_p) / nominal['phi']; _kc = w_arr * np.sqrt(_rho_p / _K_p)
extra_cols.update({'Zc_marco_rigido_Re [Pa.s/m]': _Zc.real, 'Zc_marco_rigido_Im [Pa.s/m]': _Zc.imag,
                   'kc_marco_rigido_Re [1/m]': _kc.real, 'kc_marco_rigido_Im [1/m]': _kc.imag})

def bandas(mask):
    if not mask.any(): return 'ninguna'
    idx = np.where(mask)[0]; cortes = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    return '; '.join(f'{freq[c[0]]:.0f}-{freq[c[-1]]:.0f} Hz' for c in cortes)
log(f"Criterios ({MATERIAL}, E_s={nominal['E_s']:.2e} Pa): f_desacople (Zwikker-Kosten) = {f_d:.1f} Hz | resonancia lambda/4 del marco (h={h_col*1e3:.0f} mm) = {f_r:.0f} Hz")
log(f"  marco rígido lícito (f > f_d):                 {bandas(freq > f_d)}")
log(f"  limp con Beranek |Kc/Kf| < 0.05:               {bandas(KcKf < 0.05)}")
log(f"  limp con |Kc/Kf| < 0.2 (cita de Doutres, umbral NO verificado): {bandas(KcKf < 0.2)}")
log(f"  Biot completo: siempre aplicable (único modelo sin restricción de banda).")

# ===================== BARRIDO PRINCIPAL + SENSIBILIDADES =====================
nF = len(freq)
i_val = nF // 2
p_mic1_arr = np.zeros(nF, dtype=complex)
p_mic2_arr = np.zeros(nF, dtype=complex)
dRc = {k: np.zeros(nF, dtype=complex) for k in incert}
t_comp = t_solve = t_sens = t_probe = 0.0
log("Iniciando barrido Biot (una matriz por frecuencia, un KSP, sensibilidades por reutilización de la factorización)...")
t_inicio = time.time()
val_log = []
for i, f in enumerate(freq):
    w_ = 2 * np.pi * f
    t0 = time.time()
    b = ensamblar_sistema(nominal, w_)
    t_comp += time.time() - t0

    t0 = time.time()
    ksp = nuevo_ksp()
    resolver(ksp, b, wh.x.petsc_vec)
    if ksp.getConvergedReason() < 0:
        log(f"ADVERTENCIA: KSP no convergió en f = {f:.1f} Hz (razón {ksp.getConvergedReason()})")
    t_solve += time.time() - t0

    t0 = time.time()
    p1, p2 = leer_mics(wh)
    p_mic1_arr[i], p_mic2_arr[i] = p1, p2
    t_probe += time.time() - t0

    if i == i_val:
        V1 = fem.functionspace(domain, ("Lagrange", 1))
        V1v = fem.functionspace(domain, ("Lagrange", 1, (3,)))
        p_out = fem.Function(V1);  p_out.name = "p"
        u_out = fem.Function(V1v); u_out.name = "u"
        p_out.interpolate(wh.sub(1).collapse()); u_out.interpolate(wh.sub(0).collapse())
        with io.VTXWriter(comm, f"campo{SUF}_{f:.0f}Hz.bp", [p_out, u_out]) as vtx:
            vtx.write(0.0)

    if CALCULAR_ERRORES:
        t0 = time.time()
        c_nom = coefs(nominal, w_)
        y = []
        for m_ in mats:
            y_k = x_red.duplicate(); m_.mult(x_red, y_k); y.append(y_k)      # A_k x
        R0 = calc_R_1(p1, p2, f)
        for key, rel in incert.items():
            r_ = rhs_sens(nominal, key, rel, w_, b, y, c_nom)
            resolver(ksp, r_, dwh.x.petsc_vec)
            d1, d2 = leer_mics(dwh)
            dRc[key][i] = calc_R_1(p1 + d1, p2 + d2, f) - R0
            r_.destroy()
        t_sens += time.time() - t0

        if VALIDAR and i == i_val:
            # Sensibilidad linealizada vs. re-resolución completa (nueva factorización) en las dos primeras claves de incertidumbre
            # (con tres pasos eps la diferencia relativa debe bajar ~linealmente con eps: error O(eps) de la linealización)
            casos = [(key, eps) for key in list(incert)[:2] for eps in (1e-3, 1e-4, 1e-5)]
            dR_lin_d = {}
            for key, eps in casos:                  # 1) todas las linealizadas CON LA A NOMINAL (la re-resolución sobrescribe A)
                r_ = rhs_sens(nominal, key, eps, w_, b, y, c_nom)
                resolver(ksp, r_, dwh.x.petsc_vec); d1, d2 = leer_mics(dwh); r_.destroy()
                dR_lin_d[(key, eps)] = calc_R_1(p1 + d1, p2 + d2, f) - R0
            for key, eps in casos:                  # 2) re-resoluciones completas con el parámetro desplazado (nueva factorización)
                par2 = dict(nominal); par2[key] = nominal[key] * (1 + eps)
                b2 = ensamblar_sistema(par2, w_)
                resolver(nuevo_ksp(), b2, dwh.x.petsc_vec)
                q1, q2 = leer_mics(dwh); b2.destroy()
                dR_full = calc_R_1(q1, q2, f) - R0
                dR_lin = dR_lin_d[(key, eps)]
                msg = (f"Validación sensibilidad [{key}] eps={eps:.0e} a {f:.0f} Hz: |dR_lineal| = {abs(dR_lin):.3e}, |dR_completo| = {abs(dR_full):.3e}, "
                       f"diferencia relativa = {abs(dR_lin - dR_full) / (abs(dR_full) + 1e-300):.2e}")
                log(msg); val_log.append(msg)
            b.destroy(); b = ensamblar_sistema(nominal, w_)            # restaura A nominal
    b.destroy()

    if rank == 0 and (i == 2 or (i + 1) % 10 == 0 or i == 0):
        el = time.time() - t_inicio
        print(f"[{i+1}/{nF}] f = {f:7.1f} Hz | transcurrido {el/60:5.1f} min | restante estimado {el/(i+1)*(nF-i-1)/60:5.1f} min", flush=True)
    if i == 0: log_mem("primera factorización")

if INFORME_TIEMPOS:
    log(f"Tiempos: ensamblar A+b {t_comp:.1f} s | factorizar+resolver {t_solve:.1f} s | leer micrófonos {t_probe:.1f} s | "
        f"sensibilidades {t_sens:.1f} s | total barrido {(time.time()-t_inicio)/60:.1f} min")

# ===================== CONTROLES DE ENERGÍA =====================
if CONTROL_ENERGIA:
    for modo, texto in (('sin_perdidas', 'Control SIN PÉRDIDAS (eta_s = 0 y fluido sin viscosidad ni conducción térmica)'),
                        ('aire', 'Control columnas de AIRE')):
        A_ctrl = []
        for i_ in sorted(set([0, nF // 2, nF - 1])):
            w_ = 2 * np.pi * freq[i_]
            b_c = ensamblar_sistema(nominal, w_, modo)
            resolver(nuevo_ksp(), b_c, wh.x.petsc_vec); b_c.destroy()
            q1, q2 = leer_mics(wh)
            A_ctrl.append(1 - abs(calc_R_1(q1, q2, freq[i_]))**2)
        log(texto + " (A debe ser ~0, ~1e-10 o menos):", np.array2string(np.asarray(A_ctrl), precision=2))
    # solo eta_s = 0 (el fluido sigue disipando por viscosidad y calor): A > 0 es lo ESPERADO en Biot
    par_e0 = dict(nominal); par_e0['eta_s'] = 0.0
    A_ctrl = []
    for i_ in sorted(set([0, nF // 2, nF - 1])):
        w_ = 2 * np.pi * freq[i_]
        b_c = ensamblar_sistema(par_e0, w_)
        resolver(nuevo_ksp(), b_c, wh.x.petsc_vec); b_c.destroy()
        q1, q2 = leer_mics(wh)
        A_ctrl.append(1 - abs(calc_R_1(q1, q2, freq[i_]))**2)
    log("Informativo: solo eta_s = 0 (disipación fluida activa, A>0 esperado):", np.array2string(np.asarray(A_ctrl), precision=3))

# ===================== ABSORCIÓN Y REFLEXIÓN =====================
with np.errstate(divide='ignore', invalid='ignore'):
    k_air = 2 * np.pi * freq / c0
    H12   = p_mic2_arr / (p_mic1_arr + 1e-15)
    R_m   = (H12 - np.exp(-1j * k_air * sep_mic)) / (np.exp(1j * k_air * sep_mic) - H12) * np.exp(2j * k_air * x_1)
    A_m   = 1 - np.abs(R_m)**2

# ===================== ERRORES, CSV Y GRÁFICOS (solo rango 0) =====================
if rank == 0:
    _UNID = {'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}   # [regresión] unidades de las series
    datos = {'f [Hz]': freq}
    for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr), ('H12', H12), ('R', R_m)):
        datos[f'{nombre}_Re [{_UNID[nombre]}]'] = arr.real
        datos[f'{nombre}_Im [{_UNID[nombre]}]'] = arr.imag
        datos[f'{nombre}_abs [{_UNID[nombre]}]'] = np.abs(arr)
    datos['A [-]'] = A_m
    datos.update(extra_cols)
    banda_R = banda_A = None
    if CALCULAR_ERRORES:
        var = {k: 0.0 for k in ('R_Re', 'R_Im', 'R_abs', 'R_cplx', 'A')}
        for key in incert:
            dR = dRc[key]
            Rk = R_m + dR
            dRabs = np.abs(Rk) - np.abs(R_m)
            dA = (1 - np.abs(Rk)**2) - A_m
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
        log("ADVERTENCIA: la banda ±1σ es de PRIMER ORDEN: cerca de resonancias agudas (p. ej. ~635 Hz) no es confiable; "
            "revisar con una malla de frecuencia más fina (FREQ_RANGO=600,670,36).")

    # [regresión] impedancia de superficie en el plano x_front (cara de la muestra), con la R ya calculada
    _Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)
    datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
    datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag
    pd.DataFrame(datos).to_csv(f'resultados_tarea3{SUF}.csv', index=False, float_format='%.10e', encoding='utf-8')
    parametros = {'h_tube [m]': h_tube, 'L_air1 [m]': L_air1, 'L_air2 [m]': L_air2, 'N_cols [-]': N_cols,
                  'w_col [m]': w_col, 'd_col [m]': d_col, 'h_col [m]': h_col, 'gap_x [m]': gap_x,
                  'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1, 'v_n [m/s]': v_n,
                  'meshsize_air [m]': meshsize_air, 'meshsize_solid [m]': meshsize_solid, 'procesos_MPI [-]': comm.size,
                  'material': MATERIAL, 'modelo': 'biot (u,p)', 'geometria': GEOMETRIA, 'c0 [m/s]': c0,
                  'f_desacople_ZwikkerKosten [Hz]': f_d, 'f_resonancia_marco_lambda/4 [Hz]': f_r,
                  'bandas_marco_rigido_licito [Hz]': bandas(freq > f_d), 'bandas_limp_Kc/Kf<0.05 [Hz]': bandas(KcKf < 0.05),
                  'bandas_limp_Kc/Kf<0.2_umbral_no_verificado [Hz]': bandas(KcKf < 0.2)}
    UNIDADES_NOMINAL = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}   # [regresión]
    for k_, v_ in nominal.items():
        parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = 'inf' if v_ is None else v_
    for k_inc, v_inc in incert.items():
        parametros[f'incert_rel_{k_inc} [-]'] = v_inc
    pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
        f'parametros_tarea3{SUF}.csv', index=False, encoding='utf-8')
    print(f'CSV guardados: resultados_tarea3{SUF}.csv ({len(freq)} filas, {len(datos)} columnas) y parametros_tarea3{SUF}.csv')

    plt.figure(figsize=(10, 5))
    plt.plot(freq, np.abs(R_m), "r-", lw=2, label="Reflexión simulada ($|R|$)")
    if banda_R is not None:
        plt.fill_between(freq, banda_R[0], banda_R[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (primer orden)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel(r"Coeficiente de Reflexión ($|R|$)", fontsize=12)
    plt.title(f"Módulo de Reflexión - Columnas ({MATERIAL})", fontsize=14)
    plt.grid(True, alpha=0.3); plt.xlim(freq[0], freq[-1]); plt.ylim(0, 1.05); plt.legend()
    plt.savefig(f"tarea3_reflexion_columnas{SUF}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.plot(freq, A_m, "b-", lw=2, label=r"Absorción simulada ($\alpha$)")
    if banda_A is not None:
        plt.fill_between(freq, banda_A[0], banda_A[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (primer orden)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel(r"Coeficiente de absorción ($\alpha$)", fontsize=12)
    plt.title(f"Coeficiente de Absorción - Columnas ({MATERIAL})", fontsize=14)
    plt.grid(True, alpha=0.3); plt.xlim(freq[0], freq[-1]); plt.ylim(0, max(1.3 * np.nanmax(A_m), 1e-9)); plt.legend()
    plt.savefig(f"tarea3_absorcion_columnas{SUF}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.semilogy(freq, np.maximum(A_m, 1e-16), "b-", lw=2, label=r"$A = 1-|R|^2$")
    plt.semilogy(freq, np.maximum(1 - np.abs(R_m), 1e-16), "r--", lw=1.5, label=r"$1-|R|$")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel("Magnitud (escala log)", fontsize=12)
    plt.title(f"Absorción y 1-|R| en escala logarítmica ({MATERIAL})", fontsize=14)
    plt.grid(True, alpha=0.3, which="both"); plt.xlim(freq[0], freq[-1]); plt.legend()
    plt.savefig(f"tarea3_absorcion_log{SUF}.png", dpi=150, bbox_inches="tight")
    print(f"Resumen: A min = {np.nanmin(A_m):.3e}, A max = {np.nanmax(A_m):.3e}, |R| medio = {np.nanmean(np.abs(R_m)):.6f}")
    if not os.environ.get('NO_SHOW'):
        plt.show()
