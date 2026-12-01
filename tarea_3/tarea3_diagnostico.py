
#Tarea 3: Múltiples columnas elásticas encastradas.
#Interacción Acústico-Elástica (FSI)
import os
import sys
import subprocess
from collections import namedtuple
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import dolfinx
import gmsh

# Configuración de memoria de PETSc para estabilizar solver directo
from petsc4py import PETSc
PETSc.Options()["mat_mumps_icntl_14"] = 100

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
# Fluido
rho0 = 1.204
c0   = 340.0
v_n  = 1e-5
freq = np.linspace(100, 1000, 100)

# Sólido (EPDM / Goma) - Material Elástico Puro
E_s   = 5.0e6     
nu_s  = 0.45      # Ajustado levemente (de 0.48) para prevenir bloqueo volumétrico (matriz mal condicionada)
rho_s = 860.0     
eta_s = 0.12     
E_c = E_s * (1 + 1j * eta_s)
lmbda_s = E_c * nu_s / ((1 + nu_s) * (1 - 2 * nu_s))
mu_s = E_c / (2 * (1 + nu_s))

# ===================== MALLA GMSH =====================
meshsize_air = 0.020
meshsize_solid = 0.010
msh_filename = "Tubo_Columnas_Tarea3_Final.msh"

AIR, SOLID, INLET = 1, 2, 3

gmsh.initialize()
gmsh.model.add("Tubo_Columnas_FSI_Final")
occ = gmsh.model.occ

box_air = occ.addBox(0, 0, 0, L_total, h_tube, h_tube)

solid_tags = []
pillar_bounds = []
x_curr = x_front
y_start = (h_tube - d_col) / 2

for i in range(N_cols):
    tag = occ.addBox(x_curr, y_start, 0.0, w_col, d_col, h_col)
    solid_tags.append((3, tag))
    pillar_bounds.append((x_curr, x_curr + w_col, y_start, y_start + d_col, 0.0, h_col))
    x_curr += w_col + gap_x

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

# ===================== FENICSX SETUP =====================
from dolfinx.io import gmsh as gmshio
from mpi4py import MPI
from dolfinx import fem, geometry
from dolfinx.fem import petsc as fem_petsc
import ufl
import basix.ufl

assert np.dtype(PETSc.ScalarType).kind == "c", "PETSc debe estar compilado en modo complejo."

mesh_data = gmshio.read_from_msh(msh_filename, MPI.COMM_WORLD, 0, gdim=3)
domain = mesh_data.mesh
cell_tags = mesh_data.cell_tags
facet_tags = mesh_data.facet_tags
domain.topology.create_connectivity(domain.topology.dim - 1, domain.topology.dim)

u_elem = basix.ufl.element("Lagrange", domain.basix_cell().name, 2, shape=(domain.geometry.dim,))
p_elem = basix.ufl.element("Lagrange", domain.basix_cell().name, 2)
W = fem.functionspace(domain, basix.ufl.mixed_element([u_elem, p_elem]))
V_u, _ = W.sub(0).collapse()
V_p, _ = W.sub(1).collapse()

# ====== RESTRICCIONES GEOMÉTRICAS (DOF PINNING) ======
tol = 1e-5

def pin_u(x):
    # Encastre al piso (z=0) y libre únicamente en la interfaz y dentro de la columna
    on_floor = x[2] < tol
    in_air = np.ones_like(x[0], dtype=bool)
    for (xmin, xmax, ymin, ymax, zmin, zmax) in pillar_bounds:
        in_p = (x[0] > xmin - tol) & (x[0] < xmax + tol) & \
               (x[1] > ymin - tol) & (x[1] < ymax + tol) & \
               (x[2] > zmin - tol) & (x[2] < zmax + tol)
        in_air = in_air & (~in_p)
    return on_floor | in_air

def pin_p(x):
    # Presión nula estrictamente al interior de las columnas
    inside = np.zeros_like(x[0], dtype=bool)
    for (xmin, xmax, ymin, ymax, zmin, zmax) in pillar_bounds:
        # CORRECCIÓN CLAVE: 'zmin - tol' asegura que el piso debajo de la columna SÍ quede
        # fijado, eliminando la singularidad matricial (infinito) que ocurría antes.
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

print(f"DOFs totales FSI: {W.dofmap.index_map.size_global * W.dofmap.index_map_bs}")

# ===================== FORMULACIÓN VARIACIONAL =====================
dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)
dS = ufl.Measure("dS", domain=domain)

(u, p) = ufl.TrialFunctions(W)
(w, q) = ufl.TestFunctions(W)
omega_c = fem.Constant(domain, PETSc.ScalarType(0j))
vn_c = fem.Constant(domain, PETSc.ScalarType(v_n))

def epsilon(u_): return ufl.sym(ufl.grad(u_))
def sigma(u_): return 2.0 * mu_s * epsilon(u_) + lmbda_s * ufl.tr(epsilon(u_)) * ufl.Identity(3)

F_solid = (ufl.inner(sigma(u), epsilon(w)) - omega_c**2 * rho_s * ufl.inner(u, w)) * dx(SOLID)
F_air = (ufl.inner(ufl.grad(p), ufl.grad(q)) - (omega_c / c0)**2 * ufl.inner(p, q)) * dx(AIR)

V_DG0 = fem.functionspace(domain, ("DG", 0))
marker_s = fem.Function(V_DG0)
solid_cells = cell_tags.find(SOLID)
dofmap_dg0 = V_DG0.dofmap
for cell in solid_cells:
    marker_s.x.array[dofmap_dg0.cell_dofs(cell)] = 1.0

n_facet = ufl.FacetNormal(domain)
n_s = n_facet('+') * (marker_s('+') - marker_s('-')) # Vector normal apuntando hacia afuera del sólido
n_a = -n_s

# Acoplamiento FSI mediante evaluación continua (+)
F_cpl = (
    ufl.inner(p('+') * n_s, w('+')) * dS
    - rho0 * omega_c**2 * ufl.inner(ufl.dot(u('+'), n_a), q('+')) * dS
)

a_form = fem.form(F_solid + F_air + F_cpl)
L_form = fem.form(1j * omega_c * rho0 * ufl.inner(vn_c, q) * ds(INLET))

# ===================== SOLVER =====================
A = fem_petsc.create_matrix(a_form)

bb = geometry.bb_tree(domain, domain.topology.dim)
pt_mic1 = np.array([[mic1_posx, mic_y, mic_z]])
pt_mic2 = np.array([[mic2_posx, mic_y, mic_z]])

def probe(fun, point):
    cands = geometry.compute_collisions_points(bb, point)
    cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
    return np.asarray(fun.eval(point, cells[:1])).reshape(-1)

p_mic1, p_mic2 = [], []
wh = fem.Function(W)

print("Iniciando barrido FSI rápido y estable...")
for i, f in enumerate(freq):
    omega_c.value = PETSc.ScalarType(2 * np.pi * f)
    
    A.zeroEntries()
    fem_petsc.assemble_matrix(A, a_form, bcs=bcs)
    A.assemble()
    
    b = fem_petsc.assemble_vector(L_form)
    fem_petsc.apply_lifting(b, [a_form], bcs=[bcs])
    b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
    fem_petsc.set_bc(b, bcs)
    
    solver = PETSc.KSP().create(domain.comm)
    solver.setOperators(A)
    solver.setType(PETSc.KSP.Type.PREONLY)
    solver.getPC().setType(PETSc.PC.Type.LU)
    solver.getPC().setFactorSolverType("mumps")
    
    solver.solve(b, wh.x.petsc_vec)
    wh.x.scatter_forward()
    
    ph = wh.sub(1).collapse()
    p_mic1.append(probe(ph, pt_mic1)[0])
    p_mic2.append(probe(ph, pt_mic2)[0])
    
    solver.destroy()
    b.destroy()
    
    p_max = np.max(np.abs(ph.x.array))
    if (i+1) % 10 == 0 or i == 0:
        print(f"[{i+1}/{len(freq)}] f = {f:7.1f} Hz | Presión máx = {p_max:.2e} Pa")

A.destroy()

p_mic1_arr = np.asarray(p_mic1)
p_mic2_arr = np.asarray(p_mic2)

# ===================== CÁLCULO DE ABSORCIÓN Y REFLEXIÓN =====================
with np.errstate(divide='ignore', invalid='ignore'):
    k_air = 2 * np.pi * freq / c0
    H12   = p_mic2_arr / (p_mic1_arr + 1e-15)

    R_m   = (H12 - np.exp(-1j * k_air * sep_mic)) / (np.exp(1j * k_air * sep_mic) - H12) * np.exp(2j * k_air * x_1)
    A_m   = 1 - np.abs(R_m)**2


# ===================== CÁLCULO DE ERRORES Y EXPORTACIÓN A CSV =====================
# Propagación de incertidumbres de los parámetros de entrada por SENSIBILIDAD DE PRIMER ORDEN:
# por cada parámetro incierto se repite el barrido FSI con el parámetro desplazado en +1 sigma y se combinan
# los cambios en cuadratura (parámetros independientes):  sigma_Y^2 = sum_i (Y(theta_i + sigma_i) - Y(theta_i))^2.
# Para no multiplicar el costo, las sensibilidades se calculan cada PASO_FREQ_SENS frecuencias (y la última) y
# se interpolan al barrido completo (costo extra ~ N_params * N_freq / PASO_FREQ_SENS soluciones).
# Una Monte Carlo completa no es viable (cada solución FSI 3D es costosa).
# El procesamiento de dos micrófonos usa SIEMPRE los valores nominales (c0, sep_mic, x_1), como en el cálculo
# de arriba: se propaga el efecto físico del parámetro sobre la simulación, no sobre la fórmula.
CALCULAR_ERRORES = True     # False -> solo exporta el CSV nominal, sin barridos extra
PASO_FREQ_SENS = 4

# Incertidumbres relativas (1 sigma) asignadas a los parámetros de entrada (SUPUESTOS EDITABLES):
incert = {
    'E_s':   0.10,    # módulo de Young del EPDM                      10 %
    'nu_s':  0.02,    # razón de Poisson                              2 %
    'rho_s': 0.03,    # densidad del sólido                           3 %
    'eta_s': 0.10,    # factor de pérdidas                            10 %
    'rho0':  0.005,   # densidad del aire                             0.5 %
    'c0':    0.003,   # velocidad del sonido                          0.3 %
}
nominal = {'E_s': E_s, 'nu_s': nu_s, 'rho_s': rho_s, 'eta_s': eta_s, 'rho0': rho0, 'c0': c0}

Lame = namedtuple('Lame', ['lmbda', 'mu'])   # lame() devuelve (lmbda, mu) con nombre: leer por nombre, no por posición (P9/P11, regresion/diagnostico_p9/INFORME.md)
def lame(E_s_, nu_s_, eta_s_):
    E_ = E_s_ * (1 + 1j * eta_s_)
    return Lame(lmbda=E_ * nu_s_ / ((1 + nu_s_) * (1 - 2 * nu_s_)), mu=E_ / (2 * (1 + nu_s_)))

def calc_R(p1, p2, freqs):
    """Mismo procesamiento de dos micrófonos de arriba (parámetros nominales)."""
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * freqs / c0
        H_ = p2 / (p1 + 1e-15)
        return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)

p_mic1_arr = np.asarray(p_mic1)
p_mic2_arr = np.asarray(p_mic2)
idx = np.unique(np.r_[np.arange(0, len(freq), PASO_FREQ_SENS), len(freq) - 1])

# --- (A) barrido de sensibilidad (usa FEniCSx) ---
if CALCULAR_ERRORES:
    mu_c = fem.Constant(domain, PETSc.ScalarType(mu_s))
    lm_c = fem.Constant(domain, PETSc.ScalarType(lmbda_s))
    rs_c = fem.Constant(domain, PETSc.ScalarType(rho_s))
    r0_c = fem.Constant(domain, PETSc.ScalarType(rho0))
    c0_c = fem.Constant(domain, PETSc.ScalarType(c0))

    def sigma_s(u_): return 2.0 * mu_c * epsilon(u_) + lm_c * ufl.tr(epsilon(u_)) * ufl.Identity(3)
    # Misma formulación que a_form / L_form, pero con propiedades como fem.Constant (se compila una sola vez)
    F_s = (ufl.inner(sigma_s(u), epsilon(w)) - omega_c**2 * rs_c * ufl.inner(u, w)) * dx(SOLID)
    F_a = (ufl.inner(ufl.grad(p), ufl.grad(q)) - (omega_c / c0_c)**2 * ufl.inner(p, q)) * dx(AIR)
    F_c = (ufl.inner(p('+') * n_s, w('+')) * dS
           - r0_c * omega_c**2 * ufl.inner(ufl.dot(u('+'), n_a), q('+')) * dS)
    a_sens = fem.form(F_s + F_a + F_c)
    L_sens = fem.form(1j * omega_c * r0_c * ufl.inner(vn_c, q) * ds(INLET))
    A_sens = fem_petsc.create_matrix(a_sens)
    wh_s = fem.Function(W)

    def barrido_sens(val, indices):
        """Repite el barrido FSI en las frecuencias freq[indices] con los parámetros de 'val'."""
        L_ = lame(val['E_s'], val['nu_s'], val['eta_s']); lm_, mu_ = L_.lmbda, L_.mu
        mu_c.value = mu_; lm_c.value = lm_
        rs_c.value = val['rho_s']; r0_c.value = val['rho0']; c0_c.value = val['c0']
        o1, o2 = [], []
        for f_ in freq[indices]:
            omega_c.value = PETSc.ScalarType(2 * np.pi * f_)
            A_sens.zeroEntries()
            fem_petsc.assemble_matrix(A_sens, a_sens, bcs=bcs)
            A_sens.assemble()
            b_ = fem_petsc.assemble_vector(L_sens)
            fem_petsc.apply_lifting(b_, [a_sens], bcs=[bcs])
            b_.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
            fem_petsc.set_bc(b_, bcs)
            ksp_ = PETSc.KSP().create(domain.comm)
            ksp_.setOperators(A_sens)
            ksp_.setType(PETSc.KSP.Type.PREONLY)
            ksp_.getPC().setType(PETSc.PC.Type.LU)
            ksp_.getPC().setFactorSolverType("mumps")
            ksp_.solve(b_, wh_s.x.petsc_vec)
            wh_s.x.scatter_forward()
            ph_ = wh_s.sub(1).collapse()
            o1.append(probe(ph_, pt_mic1)[0]); o2.append(probe(ph_, pt_mic2)[0])
            ksp_.destroy(); b_.destroy()
        return np.asarray(o1), np.asarray(o2)

# --- (B) post-proceso de las sensibilidades ---
R_m_nom = calc_R(p_mic1_arr, p_mic2_arr, freq)
_UNID = {'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}   # [regresión] unidades de las series
datos = {'f [Hz]': freq}
for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr), ('H12', p_mic2_arr / (p_mic1_arr + 1e-15)), ('R', R_m_nom)):
    datos[f'{nombre}_Re [{_UNID[nombre]}]'] = arr.real
    datos[f'{nombre}_Im [{_UNID[nombre]}]'] = arr.imag
    datos[f'{nombre}_abs [{_UNID[nombre]}]'] = np.abs(arr)
datos['A [-]'] = 1 - np.abs(R_m_nom)**2

banda_R = banda_A = None
if CALCULAR_ERRORES:
    # Verificación: el barrido con Constantes reproduce el nominal (si no, hay un error de implementación)
    _p1, _p2 = barrido_sens(nominal, idx[:1])
    _dif = abs(_p1[0] - p_mic1_arr[idx[0]]) / (abs(p_mic1_arr[idx[0]]) + 1e-30)
    print(f"Verificación del barrido de sensibilidad (nominal): diferencia relativa = {_dif:.2e}")
    if _dif > 1e-10:
        print("ADVERTENCIA: el barrido de sensibilidad no reproduce el nominal; revisar antes de usar los errores.")
    # Línea base calculada con el MISMO código que las perturbaciones (así los cambios dR, dA son diferencias
    # coherentes). Se informa cuánto difiere de tu barrido principal: debería ser ~0 (<1e-10).
    _q1n, _q2n = barrido_sens(nominal, idx)
    R_nom_i = calc_R(_q1n, _q2n, freq[idx])
    _disc = np.abs(R_nom_i - R_m_nom[idx])
    print(f"Diferencia línea base (sensibilidad) vs barrido principal: máx |dR| = {_disc.max():.2e}")
    if _disc.max() > 1e-10:
        print("ADVERTENCIA: las dos líneas base difieren; el sistema es sensible al ensamblado/solver -> revisar condicionamiento.")
    A_nom_i = 1 - np.abs(R_nom_i)**2
    var = {'R_Re': 0.0, 'R_Im': 0.0, 'R_abs': 0.0, 'R_cplx': 0.0, 'A': 0.0}
    contrib = {}
    print(f"Sensibilidades: {len(incert)} parámetros x {len(idx)} frecuencias...")
    for key in incert:
        val = dict(nominal); val[key] = nominal[key] * (1 + incert[key])
        q1, q2 = barrido_sens(val, idx)
        Ri = calc_R(q1, q2, freq[idx])
        dR = Ri - R_nom_i
        dRabs = np.abs(Ri) - np.abs(R_nom_i)
        dA = (1 - np.abs(Ri)**2) - A_nom_i
        var['R_Re'] = var['R_Re'] + dR.real**2
        var['R_Im'] = var['R_Im'] + dR.imag**2
        var['R_abs'] = var['R_abs'] + dRabs**2
        var['R_cplx'] = var['R_cplx'] + np.abs(dR)**2
        var['A'] = var['A'] + dA**2
        contrib[key] = (np.interp(freq, freq[idx], dRabs), np.interp(freq, freq[idx], dA))
        print(f"  [{key}] listo")
    sd = {k: np.interp(freq, freq[idx], np.sqrt(v)) for k, v in var.items()}   # interpolación a todo el barrido
    datos['R_Re_err_std [-]'] = sd['R_Re']
    datos['R_Im_err_std [-]'] = sd['R_Im']
    datos['R_abs_err_std [-]'] = sd['R_abs']
    datos['R_complejo_err_std [-]'] = sd['R_cplx']
    datos['A_err_std [-]'] = sd['A']
    A_nom_full = 1 - np.abs(R_m_nom)**2
    datos['dif_linea_base_sens_vs_principal_R [-]'] = np.interp(freq, freq[idx], _disc)
    datos['R_abs_inf [-]'] = np.clip(np.abs(R_m_nom) - sd['R_abs'], 0, 1)
    datos['R_abs_sup [-]'] = np.clip(np.abs(R_m_nom) + sd['R_abs'], 0, 1)
    datos['A_inf [-]'] = np.clip(A_nom_full - sd['A'], 0, 1)
    datos['A_sup [-]'] = np.clip(A_nom_full + sd['A'], 0, 1)
    for key, (dRa, dAa) in contrib.items():
        datos[f'dR_abs_por_{key}(+1sigma) [-]'] = dRa     # contribución con signo de cada parámetro a |R|
        datos[f'dA_por_{key}(+1sigma) [-]'] = dAa         # idem a la absorción
    banda_R = (datos['R_abs_inf [-]'], datos['R_abs_sup [-]'])
    banda_A = (datos['A_inf [-]'], datos['A_sup [-]'])


# ===================== DIAGNÓSTICO: ¿LA ABSORCIÓN DEPENDE REALMENTE DEL SÓLIDO? =====================
# Reutiliza las formas con Constantes (a_sens, L_sens, A_sens) definidas arriba en la sección (A).
DIAGNOSTICO = True
if DIAGNOSTICO and CALCULAR_ERRORES:
    def resolver_diag(val, indices):
        """Como barrido_sens, pero devuelve también el residuo relativo ||A x - b|| / ||b|| de cada solución."""
        L_ = lame(val['E_s'], val['nu_s'], val['eta_s']); lm_, mu_ = L_.lmbda, L_.mu
        mu_c.value = mu_; lm_c.value = lm_
        rs_c.value = val['rho_s']; r0_c.value = val['rho0']; c0_c.value = val['c0']
        o1, o2, res = [], [], []
        for f_ in freq[indices]:
            omega_c.value = PETSc.ScalarType(2 * np.pi * f_)
            A_sens.zeroEntries()
            fem_petsc.assemble_matrix(A_sens, a_sens, bcs=bcs)
            A_sens.assemble()
            b_ = fem_petsc.assemble_vector(L_sens)
            fem_petsc.apply_lifting(b_, [a_sens], bcs=[bcs])
            b_.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
            fem_petsc.set_bc(b_, bcs)
            ksp_ = PETSc.KSP().create(domain.comm)
            ksp_.setOperators(A_sens)
            ksp_.setType(PETSc.KSP.Type.PREONLY)
            ksp_.getPC().setType(PETSc.PC.Type.LU)
            ksp_.getPC().setFactorSolverType("mumps")
            ksp_.solve(b_, wh_s.x.petsc_vec)
            wh_s.x.scatter_forward()
            r_ = b_.duplicate()
            A_sens.mult(wh_s.x.petsc_vec, r_)
            r_.axpy(-1.0, b_)
            res.append(r_.norm() / (b_.norm() + 1e-300))
            ph_ = wh_s.sub(1).collapse()
            o1.append(probe(ph_, pt_mic1)[0]); o2.append(probe(ph_, pt_mic2)[0])
            ksp_.destroy(); b_.destroy(); r_.destroy()
        return np.asarray(o1), np.asarray(o2), np.asarray(res)

    idx_d = np.unique(np.linspace(0, len(freq) - 1, 5).astype(int))
    print("\n=== DIAGNÓSTICO (frecuencias: " + ", ".join(f"{freq[i]:.0f}" for i in idx_d) + " Hz) ===")

    # (1) Piso numérico: dos corridas casi idénticas (rho0 y c0 cambiados en 1e-10, relativo). Si A difiere
    #     más que ~1e-8, el solver/condicionamiento está metiendo ruido en A.
    v0 = dict(nominal)
    v1 = dict(nominal); v1['rho0'] = nominal['rho0'] * (1 + 1e-10); v1['c0'] = nominal['c0'] * (1 + 1e-10)
    a1, a2, r_a = resolver_diag(v0, idx_d)
    b1, b2, r_b = resolver_diag(v1, idx_d)
    A_a = 1 - np.abs(calc_R(a1, a2, freq[idx_d]))**2
    A_b = 1 - np.abs(calc_R(b1, b2, freq[idx_d]))**2
    print("(1) Piso numérico |A(theta) - A(theta+1e-10)|:", np.array2string(np.abs(A_a - A_b), precision=2))
    print("    Residuo relativo del solver:", np.array2string(r_a, precision=2))

    # (2) Barrido del factor de pérdidas eta_s. Si A casi no cambia con eta_s, el valor de A no viene del sólido.
    print("(2) A(f) para distintos eta_s  (columnas = frecuencias del diagnóstico):")
    for eta_try in [0.0, 0.01, 0.1, 1.0, 10.0, 100.0, 2000.0]:
        v = dict(nominal); v['eta_s'] = eta_try
        q1_, q2_, _r = resolver_diag(v, idx_d)
        A_try = 1 - np.abs(calc_R(q1_, q2_, freq[idx_d]))**2
        print(f"    eta_s = {eta_try:8.2f} ->", np.array2string(A_try, precision=3, floatmode='maxprec_equal'))
    print("    Interpretación: A debe ser ~0 para eta_s = 0 (sistema sin pérdidas) y crecer con eta_s hasta eta_s ~ 1,")
    print("    para luego CAER (el módulo |E_s(1+j eta_s)| crece y la columna se vuelve rígida).")
    print("=== FIN DIAGNÓSTICO ===\n")

# [regresión] impedancia de superficie en el plano x_front (cara de la muestra), con la R ya calculada
_Zs = rho0 * c0 * (1 + R_m_nom) / (1 - R_m_nom)
datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag
pd.DataFrame(datos).to_csv('resultados_tarea3.csv', index=False, float_format='%.10e', encoding='utf-8')
parametros = {'h_tube [m]': h_tube, 'L_air1 [m]': L_air1, 'L_air2 [m]': L_air2, 'N_cols [-]': N_cols,
              'w_col [m]': w_col, 'd_col [m]': d_col, 'h_col [m]': h_col, 'gap_x [m]': gap_x,
              'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1, 'v_n [m/s]': v_n,
              'meshsize_air [m]': meshsize_air, 'meshsize_solid [m]': meshsize_solid,
              'PASO_FREQ_SENS [-]': PASO_FREQ_SENS}
UNIDADES_NOMINAL = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}   # [regresión]
for k_, v_ in nominal.items():
    parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = v_
for k_inc, v_inc in incert.items():
    parametros[f'incert_rel_{k_inc} [-]'] = v_inc
pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
    'parametros_tarea3.csv', index=False, float_format='%.10e', encoding='utf-8')
print('CSV guardados: resultados_tarea3.csv (%d filas, %d columnas) y parametros_tarea3.csv' % (len(freq), len(datos)))

# ===================== GRÁFICOS =====================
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
plt.savefig("tarea3_reflexion_columnas.png", dpi=150, bbox_inches="tight")
plt.show()

plt.figure(figsize=(10, 5))
plt.plot(freq, A_m, "b-", lw=2, label=r"Absorción simulada ($alpha$)")
if banda_A is not None:
    plt.fill_between(freq, banda_A[0], banda_A[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (sensibilidad de primer orden)")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel(r"Coeficiente de absorción ($alpha$)", fontsize=12)
plt.title("Coeficiente de Absorción - Múltiples Columnas Encastradas (Tarea 3)", fontsize=14)
plt.grid(True, alpha=0.3)
plt.xlim(freq[0], freq[-1])
plt.ylim(0, max(1.3 * np.nanmax(A_m), 1e-9))   # escala ajustada: A es del orden de 1e-3, invisible con ylim=1
plt.legend()
plt.savefig("tarea3_absorcion_columnas.png", dpi=150, bbox_inches="tight")
plt.show()

# Figura adicional: A y 1-|R| en escala logarítmica (para ver magnitudes pequeñas)
plt.figure(figsize=(10, 5))
plt.semilogy(freq, np.maximum(A_m, 1e-16), "b-", lw=2, label=r"$A = 1-|R|^2$")
plt.semilogy(freq, np.maximum(1 - np.abs(R_m), 1e-16), "r--", lw=1.5, label=r"$1-|R|$")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel("Magnitud (escala log)", fontsize=12)
plt.title("Absorción y 1-|R| en escala logarítmica", fontsize=14)
plt.grid(True, alpha=0.3, which="both")
plt.xlim(freq[0], freq[-1])
plt.legend()
plt.savefig("tarea3_absorcion_log.png", dpi=150, bbox_inches="tight")
plt.show()
print(f"Resumen: A min = {np.nanmin(A_m):.3e}, A max = {np.nanmax(A_m):.3e}, |R| medio = {np.nanmean(np.abs(R_m)):.6f}")
