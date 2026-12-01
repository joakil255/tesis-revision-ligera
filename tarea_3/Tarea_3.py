
#Tarea 3: Múltiples columnas elásticas encastradas.
#Interacción Acústico-Elástica (FSI)
#
# Configuración por variables de entorno (opcional; con todas sin definir el script hace exactamente lo de siempre):
#   FREQ_RANGO=fmin,fmax,n  reemplaza el barrido de frecuencias (por defecto 100,2500,61)
#   NFREQ=k                 se queda con las primeras k frecuencias (se aplica después de FREQ_RANGO)
#   MALLA_FACTOR=x          multiplica los tamaños de malla del aire y del sólido (por defecto 1.0)
#   NO_SHOW=1               no llama plt.show() (las figuras se guardan igual)
#   NOSUF=1                 no agrega sufijo a los archivos de salida
# Si se define FREQ_RANGO, NFREQ o MALLA_FACTOR distinto de 1, los archivos de salida (.msh, .png, .csv) llevan un sufijo
# (_f<fmin>-<fmax>-<n>, _nf<k>, _malla<x>) para no pisar la corrida completa. Sin variables los nombres no cambian.
import os
import sys
import subprocess
import numpy as np
import matplotlib.pyplot as plt

import dolfinx
import gmsh

# Configuración de memoria de PETSc para estabilizar solver directo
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


def leer_config(env=os.environ):
    """Lee la configuración de las variables de entorno. Sin variables: los valores de siempre y sin sufijo."""
    freq = np.linspace(100, 2500, 61)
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
    return Config(freq=freq, malla_factor=malla_factor, suf=suf, mostrar=not env.get('NO_SHOW'))


cfg = leer_config()
tubo.configurar_mumps()   # mat_mumps_icntl_14 = 100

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
freq = cfg.freq

# Sólido (EPDM / Goma) - Material Elástico Puro
E_s   = 5.0e6     
nu_s  = 0.45      # Ajustado levemente (de 0.48) para prevenir bloqueo volumétrico (matriz mal condicionada)
rho_s = 860.0     
eta_s = 0.12       
E_c = E_s * (1 + 1j * eta_s)
lmbda_s = E_c * nu_s / ((1 + nu_s) * (1 - 2 * nu_s))
mu_s = E_c / (2 * (1 + nu_s))

# ===================== MALLA GMSH =====================
meshsize_air = 0.020 * cfg.malla_factor
meshsize_solid = 0.010 * cfg.malla_factor
msh_filename = f"Tubo_Columnas_Tarea3_Final{cfg.suf}.msh"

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
H12, R_m = tubo.reflexion(p_mic1_arr, p_mic2_arr, freq, c0, sep_mic, x_1)
A_m = tubo.absorcion(R_m)

# ===================== GRÁFICOS =====================
plt.figure(figsize=(10, 5))
plt.plot(freq, np.abs(R_m), "r-", lw=2, label="Reflexión simulada ($|R|$)")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel(r"Coeficiente de Reflexión ($|R|$)", fontsize=12)
plt.title("Módulo de Reflexión - Múltiples Columnas Encastradas (Tarea 3)", fontsize=14)
plt.grid(True, alpha=0.3)
plt.xlim(freq[0], freq[-1])
plt.ylim(0, 1.05)
plt.legend()
plt.savefig(f"tarea3_reflexion_columnas{cfg.suf}.png", dpi=150, bbox_inches="tight")
if cfg.mostrar: plt.show()

plt.figure(figsize=(10, 5))
plt.plot(freq, A_m, "b-", lw=2, label=r"Absorción simulada ($alpha$)")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel(r"Coeficiente de absorción ($alpha$)", fontsize=12)
plt.title("Coeficiente de Absorción - Múltiples Columnas Encastradas (Tarea 3)", fontsize=14)
plt.grid(True, alpha=0.3)
plt.xlim(freq[0], freq[-1])
plt.ylim(-0.05, 1.05)
plt.legend()
plt.savefig(f"tarea3_absorcion_columnas{cfg.suf}.png", dpi=150, bbox_inches="tight")
if cfg.mostrar: plt.show()

# ===================== [regresión] CSV, IMPEDANCIA Y SENSIBILIDAD (agregado al final; no cambia nada de lo anterior) =====================
import pandas as pd

def _post_sens(R_nom, R_pert, idx, freq_full):
    """Misma combinación que las variantes: perturbación +1 sigma de cada parámetro, suma cuadrática, interpolada a todo el barrido."""
    A_nom = 1 - np.abs(R_nom)**2
    var = {k: 0.0 for k in ('R_Re', 'R_Im', 'R_abs', 'R_cplx', 'A')}
    col = {}
    for key, Ri in R_pert.items():
        dR = Ri - R_nom
        dRabs = np.abs(Ri) - np.abs(R_nom)
        dA = (1 - np.abs(Ri)**2) - A_nom
        var['R_Re'] = var['R_Re'] + dR.real**2
        var['R_Im'] = var['R_Im'] + dR.imag**2
        var['R_abs'] = var['R_abs'] + dRabs**2
        var['R_cplx'] = var['R_cplx'] + np.abs(dR)**2
        var['A'] = var['A'] + dA**2
        col[f'dR_abs_por_{key}(+1sigma) [-]'] = np.interp(freq_full, freq_full[idx], dRabs)
        col[f'dA_por_{key}(+1sigma) [-]'] = np.interp(freq_full, freq_full[idx], dA)
    sd = {k: np.interp(freq_full, freq_full[idx], np.sqrt(v)) for k, v in var.items()}
    col['R_Re_err_std [-]'] = sd['R_Re']; col['R_Im_err_std [-]'] = sd['R_Im']
    col['R_abs_err_std [-]'] = sd['R_abs']; col['R_complejo_err_std [-]'] = sd['R_cplx']
    col['A_err_std [-]'] = sd['A']
    return col, sd

def _barrido(par, idx):
    """Mismas formas, ensamblado, condiciones de borde, solver y sondas que el barrido principal, con los parámetros de 'par'."""
    E_c = par['E_s'] * (1 + 1j * par['eta_s'])
    lmbda_s = E_c * par['nu_s'] / ((1 + par['nu_s']) * (1 - 2 * par['nu_s']))
    mu_s = E_c / (2 * (1 + par['nu_s']))
    rho_s, rho0, c0 = par['rho_s'], par['rho0'], par['c0']
    def sigma_(u_): return 2.0 * mu_s * epsilon(u_) + lmbda_s * ufl.tr(epsilon(u_)) * ufl.Identity(3)
    F_solid_ = (ufl.inner(sigma_(u), epsilon(w)) - omega_c**2 * rho_s * ufl.inner(u, w)) * dx(SOLID)
    F_air_ = (ufl.inner(ufl.grad(p), ufl.grad(q)) - (omega_c / c0)**2 * ufl.inner(p, q)) * dx(AIR)
    F_cpl_ = (
        ufl.inner(p('+') * n_s, w('+')) * dS
        - rho0 * omega_c**2 * ufl.inner(ufl.dot(u('+'), n_a), q('+')) * dS
    )
    a_form_ = fem.form(F_solid_ + F_air_ + F_cpl_)
    L_form_ = fem.form(1j * omega_c * rho0 * ufl.inner(vn_c, q) * ds(INLET))
    A_ = fem_petsc.create_matrix(a_form_)
    o1, o2 = [], []
    for f in freq[idx]:
        omega_c.value = PETSc.ScalarType(2 * np.pi * f)
        A_.zeroEntries()
        fem_petsc.assemble_matrix(A_, a_form_, bcs=bcs)
        A_.assemble()
        b = fem_petsc.assemble_vector(L_form_)
        fem_petsc.apply_lifting(b, [a_form_], bcs=[bcs])
        b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        fem_petsc.set_bc(b, bcs)
        solver = PETSc.KSP().create(domain.comm)
        solver.setOperators(A_)
        solver.setType(PETSc.KSP.Type.PREONLY)
        solver.getPC().setType(PETSc.PC.Type.LU)
        solver.getPC().setFactorSolverType("mumps")
        solver.solve(b, wh.x.petsc_vec)
        wh.x.scatter_forward()
        ph = wh.sub(1).collapse()
        o1.append(probe(ph, pt_mic1)[0]); o2.append(probe(ph, pt_mic2)[0])
        solver.destroy()
        b.destroy()
    A_.destroy()
    return np.asarray(o1), np.asarray(o2)

def _calc_R(p1, p2, freqs):
    """Mismo procesamiento de dos micrófonos de arriba (c0 nominal)."""
    return tubo.reflexion(p1, p2, freqs, c0, sep_mic, x_1)[1]

nominal = {'E_s': E_s, 'nu_s': nu_s, 'rho_s': rho_s, 'eta_s': eta_s, 'rho0': rho0, 'c0': c0}
incert = {'E_s': 0.10, 'nu_s': 0.02, 'rho_s': 0.03, 'eta_s': 0.10, 'rho0': 0.005, 'c0': 0.003}   # 1 sigma relativa (aprobado)
PASO_FREQ_SENS = 4
idx_s = np.unique(np.r_[np.arange(0, len(freq), PASO_FREQ_SENS), len(freq) - 1])

_UNID = {'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}
datos = {'f [Hz]': freq}
for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr), ('H12', H12), ('R', R_m)):
    datos[f'{nombre}_Re [{_UNID[nombre]}]'] = arr.real
    datos[f'{nombre}_Im [{_UNID[nombre]}]'] = arr.imag
    datos[f'{nombre}_abs [{_UNID[nombre]}]'] = np.abs(arr)
datos['A [-]'] = A_m
_Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)        # impedancia de superficie en x_front (cara de las columnas)
datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag

print(f"Sensibilidades: línea base con el mismo código + {len(incert)} parámetros x {len(idx_s)} frecuencias...")
_q1, _q2 = _barrido(nominal, idx_s)
_dif = max(np.max(np.abs(_q1 - p_mic1_arr[idx_s]) / np.abs(p_mic1_arr[idx_s])), np.max(np.abs(_q2 - p_mic2_arr[idx_s]) / np.abs(p_mic2_arr[idx_s])))
print(f"Verificación: la línea base de sensibilidad reproduce el barrido principal con diferencia relativa máx = {_dif:.2e}")
verif_ok = _dif < 1e-10
if not verif_ok:
    print("ADVERTENCIA: la línea base de sensibilidad NO reproduce el barrido principal (> 1e-10); no se escriben las sensibilidades.")
else:
    R_nom_s = _calc_R(_q1, _q2, freq[idx_s])
    R_pert = {}
    for key in incert:
        val = dict(nominal); val[key] = nominal[key] * (1 + incert[key])
        R_pert[key] = _calc_R(*_barrido(val, idx_s), freq[idx_s])
        print(f"  [{key}] listo")
    _col, _sd = _post_sens(R_nom_s, R_pert, idx_s, freq)
    datos.update(_col)
    datos['R_abs_inf [-]'] = np.clip(np.abs(R_m) - _sd['R_abs'], 0, 1)
    datos['R_abs_sup [-]'] = np.clip(np.abs(R_m) + _sd['R_abs'], 0, 1)
    datos['A_inf [-]'] = np.clip(A_m - _sd['A'], 0, 1)
    datos['A_sup [-]'] = np.clip(A_m + _sd['A'], 0, 1)

pd.DataFrame(datos).to_csv(f'resultados_tarea3_columnas_FSI{cfg.suf}.csv', index=False, float_format='%.10e', encoding='utf-8')
UNIDADES_NOMINAL = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}
parametros = {'h_tube [m]': h_tube, 'L_air1 [m]': L_air1, 'L_air2 [m]': L_air2, 'N_cols [-]': N_cols,
              'w_col [m]': w_col, 'd_col [m]': d_col, 'h_col [m]': h_col, 'gap_x [m]': gap_x,
              'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1, 'v_n [m/s]': v_n,
              'meshsize_air [m]': meshsize_air, 'meshsize_solid [m]': meshsize_solid,
              'PASO_FREQ_SENS [-]': PASO_FREQ_SENS, 'verificacion_linea_base_sensibilidad [-]': _dif}
for k_, v_ in nominal.items():
    parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = v_
for k_inc, v_inc in incert.items():
    parametros[f'incert_rel_{k_inc} [-]'] = v_inc
pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
    f'parametros_tarea3_columnas_FSI{cfg.suf}.csv', index=False, float_format='%.10e', encoding='utf-8')
print(f'CSV guardados: resultados_tarea3_columnas_FSI{cfg.suf}.csv ({len(freq)} filas, {len(datos)} columnas) y parametros_tarea3_columnas_FSI{cfg.suf}.csv')
