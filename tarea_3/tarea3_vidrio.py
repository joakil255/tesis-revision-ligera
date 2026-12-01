# Tarea 3 (versión granular): múltiples columnas de esferas de vidrio sinterizadas en resina,
# encastradas en un tubo de impedancia virtual.
# Modelo de fluido equivalente de ESQUELETO RÍGIDO (esqueleto de vidrio sinterizado inmóvil): la columna se
# trata como un fluido con densidad rho_eq(w) y módulo K_eq(w) complejos (mismas expresiones de codigo_1.py).
# Una sola incógnita: la presión p (sin desplazamientos, sin acoplamiento FSI).
import os
import sys
import subprocess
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
# Fluido (aire a 20 °C)
rho0  = 1.204         # Densidad [kg/m^3]
eta   = 1.84e-5       # Viscosidad dinámica [Pa.s]
kappa = 0.02567       # Conductividad térmica [W/mK]
c_p   = 1006.0        # Calor específico [J/kgK]
gamma = 1.4           # Razón de calores específicos
P_0   = 101325.0      # Presión de equilibrio [Pa]
# CAMBIO: c0 deja de ser 340 y se calcula con el mismo modelo del material (codigo_1: c_0 = sqrt(gamma*P_0/rho_0)).
# Si el aire usara 340 m/s y la columna 343 m/s, habría un escalón de impedancia artificial (~1 %) que
# reflejaría ~0.5 % de la energía, del mismo orden que la absorción esperada.
c0    = np.sqrt(gamma * P_0 / rho0)
v_n   = 1e-5
freq  = np.linspace(100, 2500, 61)

# Material granular: esferas de vidrio sinterizadas en resina (esqueleto rígido)
a   = 0.5e-3          # Radio de las esferas [m]
phi = 0.4             # Porosidad (SUPUESTO: la misma de codigo_1.py; la resina/sinterizado puede reducirla)

CONTROL_AIRE = False  # True: las columnas se llenan con aire (rho0, rho0*c0^2) -> la absorción debe ser ~0;
                      # lo que salga distinto de 0 es el piso de error del método (dos micrófonos / malla).

def propiedades_granular(omega, a, phi, rho0, eta, kappa, c_p, gamma, P_0):
    """Fluido equivalente del arreglo de esferas (modelo de codigo_1.py).
    Devuelve (rho_eq, K_eq): densidad dinámica rho(w)=eta/(j w K(w)) y módulo de compresibilidad dinámico 1/C(w),
    ambos ya incluyen la porosidad (misma convención que rho_eff/phi y K_eff/phi de la Tarea 2)."""
    j = 1j
    beta = (1 - phi)**(1/3)
    K_0 = (a**2 / (3 * beta**2)) * ((2 + 3 * beta**5) / (beta * (3 + 2 * beta**5)) - 1)
    theta_0 = (a**2 / 15) * ((5 - 9 * beta + 5 * beta**3 - beta**6) / beta**3)
    alpha_inf = (3 - phi) / 2
    Lambda_v = a * (2/9) * phi * (3 - phi) / (1 - phi)
    Lambda_t = a * (2/3) * (phi / (1 - phi))
    omega_v = (phi * eta) / (rho0 * K_0 * alpha_inf)
    omega_t = (phi * kappa) / (rho0 * c_p * theta_0)
    M_v = (8 * K_0 * alpha_inf) / (phi * Lambda_v**2)
    M_t = (8 * theta_0) / (phi * Lambda_t**2)
    K_w = K_0 / ((j * omega / omega_v) + np.sqrt(1 + (j * omega / omega_v) * (M_v / 2)))
    th_w = theta_0 / ((j * omega / omega_t) + np.sqrt(1 + (j * omega / omega_t) * (M_t / 2)))
    rho_eq = eta / (j * omega * K_w)
    C_w = (phi / P_0) * (1 - ((gamma - 1) / gamma) * j * omega * rho0 * c_p * (th_w / (phi * kappa)))
    return rho_eq, 1 / C_w

nominal = {'a': a, 'phi': phi, 'rho0': rho0, 'eta': eta, 'kappa': kappa, 'c_p': c_p, 'gamma': gamma, 'P_0': P_0}

# ===================== MALLA GMSH =====================
meshsize_air = 0.020
meshsize_porous = 0.010
msh_filename = "Tubo_Columnas_Granular_Tarea3.msh"

AIR, POROUS, INLET = 1, 2, 3

gmsh.initialize()
gmsh.model.add("Tubo_Columnas_Granular")
occ = gmsh.model.occ

box_air = occ.addBox(0, 0, 0, L_total, h_tube, h_tube)

col_tags = []
pillar_bounds = []
x_curr = x_front
y_start = (h_tube - d_col) / 2

for i in range(N_cols):
    tag = occ.addBox(x_curr, y_start, 0.0, w_col, d_col, h_col)
    col_tags.append((3, tag))
    pillar_bounds.append((x_curr, x_curr + w_col, y_start, y_start + d_col, 0.0, h_col))
    x_curr += w_col + gap_x

occ.fragment([(3, box_air)], col_tags)
occ.synchronize()

# Un volumen es columna si su caja envolvente cae dentro de la de alguna columna (más robusto que usar x, z globales)
air_vols, porous_vols = [], []
tol_b = 1e-4
for dim, tag in gmsh.model.getEntities(3):
    xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.getBoundingBox(dim, tag)
    es_col = any(xmin >= bx0 - tol_b and xmax <= bx1 + tol_b and ymin >= by0 - tol_b and ymax <= by1 + tol_b
                 and zmin >= bz0 - tol_b and zmax <= bz1 + tol_b
                 for (bx0, bx1, by0, by1, bz0, bz1) in pillar_bounds)
    (porous_vols if es_col else air_vols).append(tag)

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

assert np.dtype(PETSc.ScalarType).kind == "c", "PETSc debe estar compilado en modo complejo."

mesh_data = gmshio.read_from_msh(msh_filename, MPI.COMM_WORLD, 0, gdim=3)
domain = mesh_data.mesh
cell_tags = mesh_data.cell_tags
facet_tags = mesh_data.facet_tags
domain.topology.create_connectivity(domain.topology.dim - 1, domain.topology.dim)

# Una sola incógnita: presión acústica p (Lagrange P2). Ya no hay desplazamientos, ni DOF pinning, ni FSI.
V = fem.functionspace(domain, ("Lagrange", 2))
print(f"DOFs totales (presión): {V.dofmap.index_map.size_global}")

# ===================== FORMULACIÓN VARIACIONAL =====================
dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)

p = ufl.TrialFunction(V)
q = ufl.TestFunction(V)

omega_c = fem.Constant(domain, PETSc.ScalarType(0j))
vn_c = fem.Constant(domain, PETSc.ScalarType(v_n))
# Propiedades como Constantes (se actualizan por frecuencia / por perturbación sin recompilar las formas)
rho0_c = fem.Constant(domain, PETSc.ScalarType(rho0))
K0_c = fem.Constant(domain, PETSc.ScalarType(rho0 * c0**2))
rho_c = fem.Constant(domain, PETSc.ScalarType(rho0))
K_c = fem.Constant(domain, PETSc.ScalarType(rho0 * c0**2))

# Aire (Omega_f) y columnas (Omega_p): ecuación de Helmholtz con densidad y módulo propios de cada medio.
# La continuidad de p y del flujo (1/rho) dp/dn en la interfaz columna-aire (poros abiertos) es natural en esta forma.
F_air = ((1.0 / rho0_c) * ufl.inner(ufl.grad(p), ufl.grad(q)) - (omega_c**2 / K0_c) * ufl.inner(p, q)) * dx(AIR)
F_por = ((1.0 / rho_c) * ufl.inner(ufl.grad(p), ufl.grad(q)) - (omega_c**2 / K_c) * ufl.inner(p, q)) * dx(POROUS)

a_form = fem.form(F_air + F_por)
L_form = fem.form(1j * omega_c * rho0_c * ufl.inner(vn_c, q) * ds(INLET))

# ===================== SOLVER =====================
A = fem_petsc.create_matrix(a_form)
ksp = PETSc.KSP().create(domain.comm)
ksp.setType(PETSc.KSP.Type.PREONLY)
ksp.getPC().setType(PETSc.PC.Type.LU)
ksp.getPC().setFactorSolverType("mumps")

bb = geometry.bb_tree(domain, domain.topology.dim)
pt_mic1 = np.array([[mic1_posx, mic_y, mic_z]])
pt_mic2 = np.array([[mic2_posx, mic_y, mic_z]])

def probe(fun, point):
    cands = geometry.compute_collisions_points(bb, point)
    cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
    return np.asarray(fun.eval(point, cells[:1])).reshape(-1)

ph = fem.Function(V)

def barrido(par, indices, verbose=False):
    """Resuelve el problema en las frecuencias freq[indices] con los parámetros 'par' y devuelve p en ambos micrófonos."""
    c0_ = np.sqrt(par['gamma'] * par['P_0'] / par['rho0'])
    rho0_c.value = par['rho0']
    K0_c.value = par['rho0'] * c0_**2
    o1, o2 = [], []
    for n, f_ in enumerate(freq[indices]):
        w_ = 2 * np.pi * f_
        omega_c.value = PETSc.ScalarType(w_)
        if CONTROL_AIRE:
            rho_c.value, K_c.value = par['rho0'], par['rho0'] * c0_**2
        else:
            r_, k_ = propiedades_granular(w_, par['a'], par['phi'], par['rho0'], par['eta'],
                                          par['kappa'], par['c_p'], par['gamma'], par['P_0'])
            rho_c.value, K_c.value = r_, k_
        A.zeroEntries()
        fem_petsc.assemble_matrix(A, a_form)
        A.assemble()
        b = fem_petsc.assemble_vector(L_form)
        b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        ksp.setOperators(A)
        ksp.solve(b, ph.x.petsc_vec)
        ph.x.scatter_forward()
        o1.append(probe(ph, pt_mic1)[0]); o2.append(probe(ph, pt_mic2)[0])
        b.destroy()
        if verbose and ((n + 1) % 10 == 0 or n == 0):
            print(f"[{n+1}/{len(indices)}] f = {f_:7.1f} Hz | Presión máx = {np.max(np.abs(ph.x.array)):.2e} Pa")
    return np.asarray(o1), np.asarray(o2)

print("Iniciando barrido (columnas granulares, fluido equivalente)...")
todas = np.arange(len(freq))
p_mic1_arr, p_mic2_arr = barrido(nominal, todas, verbose=True)

# ===================== CÁLCULO DE ABSORCIÓN Y REFLEXIÓN =====================
def calc_R(p1, p2, freqs):
    with np.errstate(divide='ignore', invalid='ignore'):
        k_air = 2 * np.pi * freqs / c0
        H12 = p2 / (p1 + 1e-15)
        return (H12 - np.exp(-1j * k_air * sep_mic)) / (np.exp(1j * k_air * sep_mic) - H12) * np.exp(2j * k_air * x_1)

R_m = calc_R(p_mic1_arr, p_mic2_arr, freq)
A_m = 1 - np.abs(R_m)**2

# ===================== CÁLCULO DE ERRORES Y EXPORTACIÓN A CSV =====================
# Propagación de incertidumbres por SENSIBILIDAD DE PRIMER ORDEN: por cada parámetro incierto se repite el
# barrido con el parámetro desplazado +1 sigma y se combinan los cambios en cuadratura (independientes):
#   sigma_Y^2 = sum_i (Y(theta_i + sigma_i) - Y(theta_i))^2.
# Se calcula cada PASO_FREQ_SENS frecuencias (y la última) y se interpola al barrido completo.
# La línea base sale de la MISMA función 'barrido' que las perturbaciones (diferencias coherentes).
# El procesamiento de dos micrófonos usa SIEMPRE los valores nominales (c0, sep_mic, x_1).
CALCULAR_ERRORES = True
PASO_FREQ_SENS = 4

# Incertidumbres relativas (1 sigma) asignadas a los parámetros de entrada (SUPUESTOS EDITABLES):
incert = {
    'a':     0.05,     # radio de las esferas (dispersión granulométrica)     5 %
    'phi':   0.05,     # porosidad (empaquetamiento real / sinterizado)       5 %
    'rho0':  0.005,    # densidad del aire                                    0.5 %
    'eta':   0.01,     # viscosidad                                           1 %
    'kappa': 0.01,     # conductividad térmica                                1 %
    'c_p':   0.005,    # calor específico                                     0.5 %
    'gamma': 0.003,    # razón de calores específicos                         0.3 %
    'P_0':   0.003,    # presión atmosférica                                  0.3 %
}
# (No incluye tolerancias geométricas de las columnas: requerirían remallar.)

idx = np.unique(np.r_[np.arange(0, len(freq), PASO_FREQ_SENS), len(freq) - 1])

_UNID = {'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}   # [regresión] unidades de las series
datos = {'f [Hz]': freq}
for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr),
                    ('H12', p_mic2_arr / (p_mic1_arr + 1e-15)), ('R', R_m)):
    datos[f'{nombre}_Re [{_UNID[nombre]}]'] = arr.real
    datos[f'{nombre}_Im [{_UNID[nombre]}]'] = arr.imag
    datos[f'{nombre}_abs [{_UNID[nombre]}]'] = np.abs(arr)
datos['A [-]'] = A_m
# Propiedades del fluido equivalente de las columnas (nominales)
rho_eq_n, K_eq_n = propiedades_granular(2 * np.pi * freq, **nominal)
datos['rho_eq_Re [kg/m^3]'] = rho_eq_n.real; datos['rho_eq_Im [kg/m^3]'] = rho_eq_n.imag
datos['K_eq_Re [Pa]'] = K_eq_n.real;         datos['K_eq_Im [Pa]'] = K_eq_n.imag

banda_R = banda_A = None
if CALCULAR_ERRORES:
    R_nom_i = R_m[idx]
    A_nom_i = 1 - np.abs(R_nom_i)**2
    var = {'R_Re': 0.0, 'R_Im': 0.0, 'R_abs': 0.0, 'R_cplx': 0.0, 'A': 0.0}
    contrib = {}
    print(f"Sensibilidades: {len(incert)} parámetros x {len(idx)} frecuencias...")
    for key in incert:
        val = dict(nominal); val[key] = nominal[key] * (1 + incert[key])
        q1, q2 = barrido(val, idx)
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
    sd = {k: np.interp(freq, freq[idx], np.sqrt(v)) for k, v in var.items()}
    datos['R_Re_err_std [-]'] = sd['R_Re']
    datos['R_Im_err_std [-]'] = sd['R_Im']
    datos['R_abs_err_std [-]'] = sd['R_abs']
    datos['R_complejo_err_std [-]'] = sd['R_cplx']
    datos['A_err_std [-]'] = sd['A']
    datos['R_abs_inf [-]'] = np.clip(np.abs(R_m) - sd['R_abs'], 0, 1)
    datos['R_abs_sup [-]'] = np.clip(np.abs(R_m) + sd['R_abs'], 0, 1)
    datos['A_inf [-]'] = np.clip(A_m - sd['A'], 0, 1)
    datos['A_sup [-]'] = np.clip(A_m + sd['A'], 0, 1)
    for key, (dRa, dAa) in contrib.items():
        datos[f'dR_abs_por_{key}(+1sigma) [-]'] = dRa     # contribución con signo de cada parámetro a |R|
        datos[f'dA_por_{key}(+1sigma) [-]'] = dAa         # idem a la absorción
    banda_R = (datos['R_abs_inf [-]'], datos['R_abs_sup [-]'])
    banda_A = (datos['A_inf [-]'], datos['A_sup [-]'])

# [regresión] impedancia de superficie en el plano x_front (cara de la muestra), con la R ya calculada
_Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)
datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag
# [regresión] impedancia característica y número de onda del fluido equivalente (los rho_eq, K_eq de la forma débil)
_Zc = np.sqrt(rho_eq_n * K_eq_n); _kc = 2 * np.pi * freq * np.sqrt(rho_eq_n / K_eq_n)
datos['Zc_Re [Pa.s/m]'] = _Zc.real; datos['Zc_Im [Pa.s/m]'] = _Zc.imag
datos['kc_Re [1/m]'] = _kc.real; datos['kc_Im [1/m]'] = _kc.imag
pd.DataFrame(datos).to_csv('resultados_tarea3_vidrio.csv', index=False, float_format='%.10e', encoding='utf-8')
parametros = {'h_tube [m]': h_tube, 'L_air1 [m]': L_air1, 'L_air2 [m]': L_air2, 'N_cols [-]': N_cols,
              'w_col [m]': w_col, 'd_col [m]': d_col, 'h_col [m]': h_col, 'gap_x [m]': gap_x,
              'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1, 'v_n [m/s]': v_n, 'c0 [m/s]': c0,
              'meshsize_air [m]': meshsize_air, 'meshsize_porous [m]': meshsize_porous,
              'PASO_FREQ_SENS [-]': PASO_FREQ_SENS, 'CONTROL_AIRE [-]': float(CONTROL_AIRE)}
UNIDADES_NOMINAL = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}   # [regresión]
for k_, v_ in nominal.items():
    parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = v_
for k_inc, v_inc in incert.items():
    parametros[f'incert_rel_{k_inc} [-]'] = v_inc
pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
    'parametros_tarea3_vidrio.csv', index=False, float_format='%.10e', encoding='utf-8')
print('CSV guardados: resultados_tarea3_vidrio.csv (%d filas, %d columnas) y parametros_tarea3_vidrio.csv' % (len(freq), len(datos)))

ksp.destroy(); A.destroy()

# ===================== GRÁFICOS =====================
plt.figure(figsize=(10, 5))
plt.plot(freq, np.abs(R_m), "r-", lw=2, label="Reflexión simulada ($|R|$)")
if banda_R is not None:
    plt.fill_between(freq, banda_R[0], banda_R[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (sensibilidad de primer orden)")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel(r"Coeficiente de Reflexión ($|R|$)", fontsize=12)
plt.title("Módulo de Reflexión - Columnas de esferas de vidrio sinterizadas (Tarea 3)", fontsize=14)
plt.grid(True, alpha=0.3)
plt.xlim(freq[0], freq[-1])
plt.ylim(0, 1.05)
plt.legend()
plt.savefig("tarea3_vidrio_reflexion.png", dpi=150, bbox_inches="tight")
plt.show()

plt.figure(figsize=(10, 5))
plt.plot(freq, A_m, "b-", lw=2, label=r"Absorción simulada ($alpha$)")
if banda_A is not None:
    plt.fill_between(freq, banda_A[0], banda_A[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (sensibilidad de primer orden)")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel(r"Coeficiente de absorción ($alpha$)", fontsize=12)
plt.title("Coeficiente de Absorción - Columnas de esferas de vidrio sinterizadas (Tarea 3)", fontsize=14)
plt.grid(True, alpha=0.3)
plt.xlim(freq[0], freq[-1])
plt.ylim(-0.05, 1.05)
plt.legend()
plt.savefig("tarea3_vidrio_absorcion.png", dpi=150, bbox_inches="tight")
plt.show()