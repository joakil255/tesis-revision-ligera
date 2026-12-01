# Tarea 2: Tubo de impedancia con material poroso (Omega_p) encastrado.
# Modelo fluido equivalente usando JCAL.
# Cálculo de Reflexión (R) y Absorción (alpha).
#
# Configuración por variables de entorno (opcional; con todas sin definir el script hace exactamente lo de siempre):
#   FREQ_RANGO=fmin,fmax,n  reemplaza el barrido de frecuencias (por defecto 100,2500,121)
#   NFREQ=k                 se queda con las primeras k frecuencias (se aplica después de FREQ_RANGO)
#   MALLA_FACTOR=x          multiplica los tamaños de malla del aire y del poroso (por defecto 1.0)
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
from dataclasses import dataclass


@dataclass
class Config:
    freq: np.ndarray       # barrido de frecuencias [Hz]
    malla_factor: float    # factor sobre los tamaños de malla
    suf: str               # sufijo de los archivos de salida ('' por defecto)
    mostrar: bool          # plt.show() salvo NO_SHOW


def leer_config(env=os.environ):
    """Lee la configuración de las variables de entorno. Sin variables: los valores de siempre y sin sufijo."""
    freq = np.linspace(100, 2500, 121)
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

# ===================== GEOMETRÍA =====================
h_tube  = 6.7e-2     # Lado del tubo [m]
L_air   = 0.61       # Aire (Omega_f) [m]
d_porous = 0.05      # Espesor material poroso (Omega_p) [m]
L_total = L_air + d_porous

x_front = L_air      # Interfaz
x_back  = L_total    # Pared de fondo rígida

# ===================== MICRÓFONOS =====================
sep_mic   = 5.24e-2
dist_mic1 = 0.15
mic1_posx = x_front - dist_mic1
mic2_posx = mic1_posx + sep_mic
x_1 = x_front - mic1_posx
x_2 = x_front - mic2_posx
mic_y = h_tube * 0.998
mic_z = h_tube / 2

# ===================== AIRE (Omega_f) =====================
rho0 = 1.204
c0   = 340.0
v_n  = 1e-5
freq = cfg.freq

eta_air = 1.84e-5   
gamma_air = 1.4     
P0 = 101325.0       
Pr = 0.71           

# ===================== MATERIAL POROSO JCAL (Omega_p) =====================
phi = 0.95              # Porosidad
sigma_flow = 15000.0    # Resistividad al flujo
alpha_inf = 1.1         # Tortuosidad geométrica
Lambda_v = 50e-6        # Longitud característica viscosa
Lambda_t = 150e-6       # Longitud característica térmica

# ===================== MALLA GMSH =====================
meshsize_air = 0.015 * cfg.malla_factor
meshsize_porous = 0.005 * cfg.malla_factor
msh_filename = f"Tubo_Poroso_Tarea2{cfg.suf}.msh"

AIR, POROUS, INLET = 1, 2, 3

gmsh.initialize()
gmsh.model.add("Tubo_Poroso_Tarea2")
occ = gmsh.model.occ

box_air = occ.addBox(0, 0, 0, L_air, h_tube, h_tube)
box_porous = occ.addBox(x_front, 0, 0, d_porous, h_tube, h_tube)
occ.fragment([(3, box_air)], [(3, box_porous)])
occ.synchronize()

air_vols, porous_vols = [], []
for dim, tag in gmsh.model.getEntities(3):
    xmin, _, _, xmax, _, _ = gmsh.model.getBoundingBox(dim, tag)
    xc = 0.5 * (xmin + xmax)
    (porous_vols if xc > x_front else air_vols).append(tag)

inlet_s = []
for dim, tag in gmsh.model.getEntities(2):
    x0, _, _, x1, _, _ = gmsh.model.getBoundingBox(dim, tag)
    if abs(x0) < 1e-6 and abs(x1) < 1e-6:
        inlet_s.append(tag)

gmsh.model.addPhysicalGroup(3, air_vols, AIR, "Omega_f")
gmsh.model.addPhysicalGroup(3, porous_vols, POROUS, "Omega_p")
gmsh.model.addPhysicalGroup(2, inlet_s, INLET, "Gamma_i")

gmsh.option.setNumber("Mesh.MeshSizeMax", meshsize_air)
fld = gmsh.model.mesh.field
f_box = fld.add("Box")
fld.setNumber(f_box, "VIn", meshsize_porous)
fld.setNumber(f_box, "VOut", meshsize_air)
fld.setNumber(f_box, "XMin", x_front - 0.01)
fld.setNumber(f_box, "XMax", x_back + 0.01)
fld.setNumber(f_box, "YMin", -1.0); fld.setNumber(f_box, "YMax", 1.0)
fld.setNumber(f_box, "ZMin", -1.0); fld.setNumber(f_box, "ZMax", 1.0)
fld.setAsBackgroundMesh(f_box)

gmsh.model.mesh.generate(3)
gmsh.write(msh_filename)
gmsh.finalize()

# ===================== FENICSX SETUP =====================
from dolfinx.io import gmsh as gmshio
from mpi4py import MPI
from petsc4py import PETSc
from dolfinx import fem, geometry
import ufl
import basix.ufl

assert np.dtype(PETSc.ScalarType).kind == "c"

mesh_data = gmshio.read_from_msh(msh_filename, MPI.COMM_WORLD, 0, gdim=3)
domain = mesh_data.mesh
cell_tags = mesh_data.cell_tags
facet_tags = mesh_data.facet_tags
domain.topology.create_connectivity(domain.topology.dim - 1, domain.topology.dim)

V = fem.functionspace(domain, ("Lagrange", 2))
print(f"DOFs totales en H^1 (Presión): {V.dofmap.index_map.size_global}")

# ===================== FORMULACIÓN VARIACIONAL =====================
dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)

p = ufl.TrialFunction(V)
q = ufl.TestFunction(V)

omega_c = fem.Constant(domain, PETSc.ScalarType(0j))
vn_c = fem.Constant(domain, PETSc.ScalarType(v_n))

# Propiedades dinámicas JCAL a inyectar por frecuencia
rho_c_ufl = fem.Constant(domain, PETSc.ScalarType(rho0))
K_c_ufl = fem.Constant(domain, PETSc.ScalarType(rho0 * c0**2))

# 1. Aire (Omega_f)
F_air = ((1.0 / rho0) * ufl.inner(ufl.grad(p), ufl.grad(q)) - 
         (omega_c**2 / (rho0 * c0**2)) * ufl.inner(p, q)) * dx(AIR)

# 2. Material Poroso (Omega_p) - Ecuación de Helmholtz Equivalente
F_porous = ((1.0 / rho_c_ufl) * ufl.inner(ufl.grad(p), ufl.grad(q)) - 
            (omega_c**2 / K_c_ufl) * ufl.inner(p, q)) * dx(POROUS)

a_form = fem.form(F_air + F_porous)
# Fuente de excitación en el aire (x=0) multiplicada por rho0
L_form = fem.form(1j * omega_c * rho0 * ufl.inner(vn_c, q) * ds(INLET))

# ===================== SOLVER =====================
from dolfinx.fem.petsc import assemble_matrix, assemble_vector

bb = geometry.bb_tree(domain, domain.topology.dim)
pt_mic1 = np.array([[mic1_posx, mic_y, mic_z]])
pt_mic2 = np.array([[mic2_posx, mic_y, mic_z]])

def probe(fun, point):
    cands = geometry.compute_collisions_points(bb, point)
    cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
    return np.asarray(fun.eval(point, cells[:1])).reshape(-1)

p_mic1, p_mic2 = [], []
ph = fem.Function(V)

print("Resolviendo acoplamiento Aire + JCAL...")
for i, f in enumerate(freq):
    w_val = 2 * np.pi * f
    omega_c.value = w_val
    
    # Modelo JCAL fluido equivalente
    G_v = np.sqrt(1 + 1j * w_val * (2 * rho0 * alpha_inf * eta_air) / (sigma_flow**2 * phi**2 * Lambda_v**2))
    rho_eff = rho0 * alpha_inf * (1 + (sigma_flow * phi) / (1j * w_val * rho0 * alpha_inf) * G_v)
    
    G_t = np.sqrt(1 + 1j * w_val * (rho0 * Pr * Lambda_t**2) / (16 * eta_air))
    K_eff = (gamma_air * P0) / (gamma_air - (gamma_air - 1) / (1 + (8 * eta_air) / (1j * w_val * rho0 * Pr * Lambda_t**2) * G_t))
    
    rho_eq = rho_eff / phi
    K_eq = K_eff / phi
    
    rho_c_ufl.value = rho_eq
    K_c_ufl.value = K_eq
    
    A = assemble_matrix(a_form)
    A.assemble()
    b = assemble_vector(L_form)
    b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)

    solver = PETSc.KSP().create(domain.comm)
    solver.setOperators(A)
    solver.setType(PETSc.KSP.Type.PREONLY)
    solver.getPC().setType(PETSc.PC.Type.LU)
    solver.getPC().setFactorSolverType("mumps")
    
    solver.solve(b, ph.x.petsc_vec)
    ph.x.scatter_forward()
    
    p_mic1.append(probe(ph, pt_mic1)[0])
    p_mic2.append(probe(ph, pt_mic2)[0])
    
    solver.destroy(); A.destroy(); b.destroy()
    if (i+1) % 10 == 0 or i == 0:
        print(f"[{i+1}/{len(freq)}] f = {f:7.1f} Hz")

p_mic1_arr = np.asarray(p_mic1)
p_mic2_arr = np.asarray(p_mic2)

# ===================== CÁLCULO DE ABSORCIÓN Y REFLEXIÓN =====================
k_air = 2 * np.pi * freq / c0
H12   = p_mic2_arr / p_mic1_arr
R_m   = (H12 - np.exp(-1j * k_air * sep_mic)) / (np.exp(1j * k_air * sep_mic) - H12) * np.exp(2j * k_air * x_1)
A_m   = 1 - np.abs(R_m)**2

# ===================== GRÁFICOS =====================
plt.figure(figsize=(10, 5))
plt.plot(freq, np.abs(R_m), "r-", lw=2, label="Reflexión simulada ($|R|$)")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel(r"Coeficiente de Reflexión ($|R|$)", fontsize=12)
plt.title("Módulo del Coeficiente de Reflexión - Tarea 2", fontsize=14)
plt.grid(True, alpha=0.3)
plt.xlim(freq[0], freq[-1])
plt.ylim(0, 1.05)
plt.legend()
plt.savefig(f"tarea2_reflexion{cfg.suf}.png", dpi=150, bbox_inches="tight")
if cfg.mostrar: plt.show()

plt.figure(figsize=(10, 5))
plt.plot(freq, A_m, "b-", lw=2, label="Absorción simulada ($alpha$)")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel(r"Coeficiente de absorción ($alpha$)", fontsize=12)
plt.title("Coeficiente de Absorción - Tarea 2", fontsize=14)
plt.grid(True, alpha=0.3)
plt.xlim(freq[0], freq[-1])
plt.ylim(0, 1.05)
plt.legend()
plt.savefig(f"tarea2_absorcion{cfg.suf}.png", dpi=150, bbox_inches="tight")
if cfg.mostrar: plt.show()

# ===================== [regresión] CSV, IMPEDANCIAS Y SENSIBILIDAD (agregado al final; no cambia nada de lo anterior) =====================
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

def _jcal(w_val, par):
    """Mismas expresiones JCAL del bucle principal (copia literal), con los parámetros de 'par'."""
    rho0, phi, sigma_flow, alpha_inf = par['rho0'], par['phi'], par['sigma'], par['alpha_inf']
    Lambda_v, Lambda_t = par['Lambda'], par['Lambda_p']
    G_v = np.sqrt(1 + 1j * w_val * (2 * rho0 * alpha_inf * eta_air) / (sigma_flow**2 * phi**2 * Lambda_v**2))
    rho_eff = rho0 * alpha_inf * (1 + (sigma_flow * phi) / (1j * w_val * rho0 * alpha_inf) * G_v)
    G_t = np.sqrt(1 + 1j * w_val * (rho0 * Pr * Lambda_t**2) / (16 * eta_air))
    K_eff = (gamma_air * P0) / (gamma_air - (gamma_air - 1) / (1 + (8 * eta_air) / (1j * w_val * rho0 * Pr * Lambda_t**2) * G_t))
    return rho_eff / phi, K_eff / phi

def _barrido(par, idx):
    """Mismas formas, ensamblado, solver y sondas que el barrido principal, con los parámetros de 'par' (frecuencias freq[idx])."""
    rho0, c0 = par['rho0'], par['c0']
    F_air_ = ((1.0 / rho0) * ufl.inner(ufl.grad(p), ufl.grad(q)) -
              (omega_c**2 / (rho0 * c0**2)) * ufl.inner(p, q)) * dx(AIR)
    F_porous_ = ((1.0 / rho_c_ufl) * ufl.inner(ufl.grad(p), ufl.grad(q)) -
                 (omega_c**2 / K_c_ufl) * ufl.inner(p, q)) * dx(POROUS)
    a_form_ = fem.form(F_air_ + F_porous_)
    L_form_ = fem.form(1j * omega_c * rho0 * ufl.inner(vn_c, q) * ds(INLET))
    o1, o2 = [], []
    for f in freq[idx]:
        w_val = 2 * np.pi * f
        omega_c.value = w_val
        rho_eq, K_eq = _jcal(w_val, par)
        rho_c_ufl.value = rho_eq
        K_c_ufl.value = K_eq
        A = assemble_matrix(a_form_)
        A.assemble()
        b = assemble_vector(L_form_)
        b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        solver = PETSc.KSP().create(domain.comm)
        solver.setOperators(A)
        solver.setType(PETSc.KSP.Type.PREONLY)
        solver.getPC().setType(PETSc.PC.Type.LU)
        solver.getPC().setFactorSolverType("mumps")
        solver.solve(b, ph.x.petsc_vec)
        ph.x.scatter_forward()
        o1.append(probe(ph, pt_mic1)[0]); o2.append(probe(ph, pt_mic2)[0])
        solver.destroy(); A.destroy(); b.destroy()
    return np.asarray(o1), np.asarray(o2)

def _calc_R(p1, p2, freqs):
    """Mismo procesamiento de dos micrófonos de arriba (c0 nominal)."""
    k_ = 2 * np.pi * freqs / c0
    H_ = p2 / p1
    return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)

nominal = {'phi': phi, 'sigma': sigma_flow, 'alpha_inf': alpha_inf, 'Lambda': Lambda_v, 'Lambda_p': Lambda_t, 'rho0': rho0, 'c0': c0}
incert = {'phi': 0.03, 'sigma': 0.10, 'alpha_inf': 0.05, 'Lambda': 0.10, 'Lambda_p': 0.10, 'rho0': 0.005, 'c0': 0.003}   # 1 sigma relativa (aprobado)
idx_s = np.arange(len(freq))      # sensibilidad en todas las frecuencias

_UNID = {'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}
datos = {'f [Hz]': freq}
for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr), ('H12', H12), ('R', R_m)):
    datos[f'{nombre}_Re [{_UNID[nombre]}]'] = arr.real
    datos[f'{nombre}_Im [{_UNID[nombre]}]'] = arr.imag
    datos[f'{nombre}_abs [{_UNID[nombre]}]'] = np.abs(arr)
datos['A [-]'] = A_m
_Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)        # impedancia de superficie en x_front (cara del poroso)
datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag
_eq = [_jcal(2 * np.pi * f, nominal) for f in freq]          # rho_eq, K_eq por volumen total (los de la forma débil)
_rho = np.array([e[0] for e in _eq]); _K = np.array([e[1] for e in _eq])
datos['rho_eq_Re [kg/m^3]'] = _rho.real; datos['rho_eq_Im [kg/m^3]'] = _rho.imag
datos['K_eq_Re [Pa]'] = _K.real; datos['K_eq_Im [Pa]'] = _K.imag
_Zc = np.sqrt(_rho * _K); _kc = 2 * np.pi * freq * np.sqrt(_rho / _K)
datos['Zc_Re [Pa.s/m]'] = _Zc.real; datos['Zc_Im [Pa.s/m]'] = _Zc.imag
datos['kc_Re [1/m]'] = _kc.real; datos['kc_Im [1/m]'] = _kc.imag

print("Sensibilidades: línea base con el mismo código de las perturbaciones...")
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

pd.DataFrame(datos).to_csv(f'resultados_tarea2{cfg.suf}.csv', index=False, float_format='%.10e', encoding='utf-8')
UNIDADES_NOMINAL = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}
parametros = {'h_tube [m]': h_tube, 'L_air [m]': L_air, 'd_porous [m]': d_porous, 'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1,
              'v_n [m/s]': v_n, 'meshsize_air [m]': meshsize_air, 'meshsize_porous [m]': meshsize_porous,
              'eta_air [Pa.s]': eta_air, 'gamma_air [-]': gamma_air, 'P0 [Pa]': P0, 'Pr [-]': Pr,
              'verificacion_linea_base_sensibilidad [-]': _dif}
for k_, v_ in nominal.items():
    parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = v_
for k_inc, v_inc in incert.items():
    parametros[f'incert_rel_{k_inc} [-]'] = v_inc
pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
    f'parametros_tarea2{cfg.suf}.csv', index=False, float_format='%.10e', encoding='utf-8')
print(f'CSV guardados: resultados_tarea2{cfg.suf}.csv ({len(freq)} filas, {len(datos)} columnas) y parametros_tarea2{cfg.suf}.csv')
