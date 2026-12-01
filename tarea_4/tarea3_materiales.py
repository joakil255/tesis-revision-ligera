# Tarea 3: múltiples columnas encastradas en un tubo de impedancia virtual.
# Elegir el material en la variable MATERIAL (ver MATERIALES): sólidos elásticos (FSI), esferas de vidrio sinterizadas
# (fluido equivalente de esqueleto rígido), fibras (Delany-Bazley) o aire (control).
# Con un material elástico (p. ej. 'EPDM': mismos E_s, nu_s, rho_s y eta_s = 0.12 que tarea3_rapido.py y tarea3_diagnostico.py)
# usa la misma formulación y las mismas optimizaciones que tarea3_rapido.py, pero OTRA geometría: N_cols = 4 y gap_x = 0.015 m
# (3 columnas y 0.02 m en tarea3_diagnostico y tarea3_rapido). El antiguo tarea3_err.py (retirado) usaba además eta_s = 2000, un valor
# de prueba: solo por eta_s, máx |dR| = 3.0e-3 y máx |dA| = 4.2e-3 frente a eta_s = 0.12 (regresion/diagnostico_eta_s/INFORME.md).
# Con 'EPDM' tiene referencia de regresión (caso derivado tarea_3/tarea3_materiales_EPDM.py, regresion/casos_derivados.py) y,
# con la geometría de tarea3_rapido.py (3 columnas, gap_x = 0.02), da R y A idénticos bit a bit a tarea3_rapido.py
# (prueba cruzada: regresion/cruzada_rapido_diagnostico.py --materiales, regresion/README.md sección 4.1).
# Cambia la implementación respecto de tarea3_diagnostico.py:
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
# Ejecución en serie (recomendado; usa los hilos BLAS de MUMPS):   python tarea3_materiales.py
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
PETSc.Options()["mat_mumps_icntl_14"] = 100   # memoria extra de trabajo para MUMPS

comm = MPI.COMM_WORLD
rank = comm.rank
def log(*a):
    if rank == 0:
        print(*a, flush=True)

def log_mem(etiqueta):
    """Memoria máxima usada por este proceso (GB)."""
    log(f"[memoria] {etiqueta}: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB (máx. por proceso)")

# ===================== GEOMETRÍA Y COLUMNAS =====================
h_tube  = 6.7e-2
L_air1  = 0.61
L_air2  = 0.05

N_cols = 4
w_col = 0.015
d_col = 0.03
h_col = 0.05
gap_x = 0.015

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
freq = np.linspace(100, 1000, 100)
if os.environ.get('NFREQ'): freq = freq[:int(os.environ['NFREQ'])]   # opcional: NFREQ=5 python tarea3_materiales.py (prueba rápida)

# ===================== MATERIAL DE LAS COLUMNAS =====================
# Elegir UNA clave de MATERIALES. Familias de modelo:
#   'elastico'      sólido elástico con pérdidas (E, nu, rho, eta). Acoplamiento acústico-elástico (FSI): incógnitas u y p.
#   'granular'      fluido equivalente de ESQUELETO RÍGIDO para esferas de vidrio sinterizadas (modelo de codigo_1.py): incógnita p.
#   'delany_bazley' fluido equivalente empírico para fibras (lana mineral, poliéster): depende de la resistividad al flujo.
#   'aire'          columnas llenas de aire: CONTROL, la absorción debe salir ~0.
# Los valores son típicos de la literatura.
MATERIAL = 'esferas_vidrio_0.5mm'
MATERIALES = {
    # --- sólidos elásticos (FSI) ---
    'EPDM':                  dict(modelo='elastico', E_s=5.0e6,  nu_s=0.45, rho_s=860.0,  eta_s=0.12),
    'silicona':              dict(modelo='elastico', E_s=2.0e6,  nu_s=0.48, rho_s=1150.0, eta_s=0.08),
    'poliuretano_elastomero': dict(modelo='elastico', E_s=1.0e7,  nu_s=0.48, rho_s=1100.0, eta_s=0.20),
    'corcho':                dict(modelo='elastico', E_s=2.0e7,  nu_s=0.10, rho_s=200.0,  eta_s=0.10),
    'resina_epoxi':          dict(modelo='elastico', E_s=3.0e9,  nu_s=0.35, rho_s=1200.0, eta_s=0.02),
    # --- esferas de vidrio sinterizadas en resina (esqueleto rígido): radio a [m], porosidad phi [-] ---
    'esferas_vidrio_0.5mm':  dict(modelo='granular', a=0.5e-3,  phi=0.40),
    'esferas_vidrio_0.25mm': dict(modelo='granular', a=0.25e-3, phi=0.40),
    'esferas_vidrio_resina': dict(modelo='granular', a=0.5e-3,  phi=0.30),   # más resina -> menos porosidad
    # --- fibras (Delany-Bazley): sigma = resistividad al flujo [N s/m^4] ---
    'lana_mineral':          dict(modelo='delany_bazley', sigma=1.0e4),
    'fibra_densa':           dict(modelo='delany_bazley', sigma=3.0e4),
    # --- control ---
    'aire':                  dict(modelo='aire'),
}
MAT = MATERIALES[MATERIAL]
MODELO = MAT['modelo']
SUF = '_' + MATERIAL                 # sufijo de los archivos de salida (no se pisan resultados de materiales distintos)

# Constantes del aire (modelos de fluido equivalente)
eta_aire, kappa_aire, c_p_aire, gamma_aire, P_0_aire = 1.84e-5, 0.02567, 1006.0, 1.4, 101325.0

def propiedades_granular(omega, a, phi, rho0, eta, kappa, c_p, gamma, P_0):
    """Fluido equivalente del arreglo de esferas (modelo de codigo_1.py): (rho_eq, K_eq) complejos y dependientes de w."""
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

def propiedades_delany_bazley(omega, sigma, rho0, c0):
    """Delany-Bazley (e^{+jwt}): Z_c y k_c empíricos -> rho_eq = Z_c k_c / w,  K_eq = Z_c w / k_c.
    Válido aprox. para 0.01 < rho0*f/sigma < 1."""
    X = rho0 * (omega / (2 * np.pi)) / sigma
    Zc = rho0 * c0 * (1 + 0.0571 * X**-0.754 - 1j * 0.087 * X**-0.732)
    kc = (omega / c0) * (1 + 0.0978 * X**-0.700 - 1j * 0.189 * X**-0.595)
    return Zc * kc / omega, Zc * omega / kc

if MODELO == 'elastico':
    # Sólido (EPDM / Goma / ...) - Material elástico con pérdidas
    E_s, nu_s, rho_s, eta_s = MAT['E_s'], MAT['nu_s'], MAT['rho_s'], MAT['eta_s']
    # eta_s: factor de pérdidas (tan delta). Rango físico típico del EPDM: 0.1 - 0.5

    Lame = namedtuple('Lame', ['lmbda', 'mu'])   # lame() devuelve (lmbda, mu) con nombre: leer por nombre, no por posición (P9/P11, regresion/diagnostico_p9/INFORME.md)
    def lame(E_s_, nu_s_, eta_s_):
        E_ = E_s_ * (1 + 1j * eta_s_)
        return Lame(lmbda=E_ * nu_s_ / ((1 + nu_s_) * (1 - 2 * nu_s_)), mu=E_ / (2 * (1 + nu_s_)))
    lame_s = lame(E_s, nu_s, eta_s); lmbda_s, mu_s = lame_s.lmbda, lame_s.mu
elif MODELO == 'granular':
    c0 = np.sqrt(gamma_aire * P_0_aire / rho0)   # mismo c0 en el aire y en la columna: evita un escalón de impedancia artificial
    nominal = {'a': MAT['a'], 'phi': MAT['phi'], 'rho0': rho0, 'eta': eta_aire, 'kappa': kappa_aire,
               'c_p': c_p_aire, 'gamma': gamma_aire, 'P_0': P_0_aire}
    incert = {'a': 0.05, 'phi': 0.05, 'rho0': 0.005, 'eta': 0.01, 'kappa': 0.01, 'c_p': 0.005, 'gamma': 0.003, 'P_0': 0.003}
elif MODELO == 'delany_bazley':
    nominal = {'sigma': MAT['sigma'], 'rho0': rho0, 'c0': c0}
    incert = {'sigma': 0.15, 'rho0': 0.005, 'c0': 0.003}
elif MODELO == 'aire':
    nominal = {'rho0': rho0, 'c0': c0}
    incert = {'rho0': 0.005, 'c0': 0.003}
else:
    raise SystemExit(f"Modelo desconocido: {MODELO}")

def c0_de(par):
    """Velocidad del sonido del aire para un juego de parámetros (granular: sqrt(gamma P0 / rho0))."""
    return np.sqrt(par['gamma'] * par['P_0'] / par['rho0']) if MODELO == 'granular' else par['c0']

def props_fluido(par, w_):
    """(rho_eq, K_eq) de la columna para los parámetros 'par' (modelos de fluido equivalente)."""
    if MODELO == 'granular':
        return propiedades_granular(w_, par['a'], par['phi'], par['rho0'], par['eta'], par['kappa'], par['c_p'], par['gamma'], par['P_0'])
    if MODELO == 'delany_bazley':
        return propiedades_delany_bazley(w_, par['sigma'], par['rho0'], par['c0'])
    return par['rho0'] + 0j, par['rho0'] * par['c0']**2 + 0j      # 'aire'


# Opciones
CALCULAR_ERRORES = True     # sensibilidades por reutilización de la factorización (costo extra pequeño)
VALIDAR = True              # compara sensibilidad linealizada vs re-resolución completa en la frecuencia central
CONTROL_ENERGIA = True      # sin pérdidas (elástico: eta_s = 0; fluido equivalente: columnas de aire) en 3 frecuencias: A debe ser ~0
INFORME_TIEMPOS = True

# ===================== MALLA GMSH (solo rango 0) =====================
meshsize_air = 0.020
meshsize_solid = 0.010
msh_filename = "Tubo_Columnas_Tarea3_Final.msh"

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

from dolfinx import io
with io.XDMFFile(comm, "geometria_tarea3.xdmf", "w") as xdmf:
    xdmf.write_mesh(domain)
    xdmf.write_meshtags(cell_tags, domain.geometry)
    xdmf.write_meshtags(facet_tags, domain.geometry)

def calc_R_1(p1, p2, f_):
    """Procesamiento de dos micrófonos (mismos valores nominales que el código original)."""
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * f_ / c0
        H_ = p2 / (p1 + 1e-15)
        return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)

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

extra_cols = {}      # columnas adicionales para el CSV (propiedades del material, según el modelo)


# ===================== MODELO ELÁSTICO (FSI: u y p) =====================
if MODELO == 'elastico':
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

    with io.VTXWriter(comm, "marcador_solido.bp", [marker_s]) as vtx:
        vtx.write(0.0)
    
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
        k_ = PETSc.KSP().create(comm)
        k_.setOperators(A)
        k_.setType(PETSc.KSP.Type.PREONLY)
        k_.getPC().setType(PETSc.PC.Type.LU)
        k_.getPC().setFactorSolverType("mumps")
        k_.setFromOptions()
        _ksp_unico = k_
        return k_

    # Micrófonos: se localiza la celda una sola vez (solo celdas propias, para no contar dos veces con MPI)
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
        """p en ambos micrófonos a partir de un vector solución en W (sin collapse por frecuencia)."""
        wh_.x.scatter_forward()
        ph.x.array[:] = wh_.x.array[map_p]
        out = []
        for pt, cell in ((pt_mic1, cell_mic1), (pt_mic2, cell_mic2)):
            val = 0j
            if len(cell) > 0:
                val = complex(np.asarray(ph.eval(pt, cell)).reshape(-1)[0])
            out.append(comm.allreduce(val, op=MPI.SUM))
        return out[0], out[1]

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
        if i == i_val:
            V1  = fem.functionspace(domain, ("Lagrange", 1))
            V1v = fem.functionspace(domain, ("Lagrange", 1, (3,)))
            p_out = fem.Function(V1);  p_out.name = "p"
            u_out = fem.Function(V1v); u_out.name = "u"
            p_out.interpolate(wh.sub(1).collapse()); u_out.interpolate(wh.sub(0).collapse())
            with io.VTXWriter(comm, f"campo{SUF}_{f:.0f}Hz.bp", [p_out, u_out]) as vtx:
                vtx.write(0.0)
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

# ===================== MODELO DE FLUIDO EQUIVALENTE (una sola incógnita: p) =====================
else:
    # Columnas = fluido con rho_eq(w) y K_eq(w) complejos (esqueleto rígido, sin desplazamientos ni FSI). La continuidad de p y
    # del flujo normal en la interfaz columna-aire (poros abiertos) es natural en la forma débil. Se usa la misma normalización
    # que el modelo elástico (ecuación del aire multiplicada por rho0):  A = Ka - (w/c0)^2 Ma + (rho0/rho_eq) Kp - w^2 (rho0/K_eq) Mp
    V = fem.functionspace(domain, ("Lagrange", 2))
    log(f"DOFs totales (presión): {V.dofmap.index_map.size_global}  |  procesos MPI: {comm.size}  |  material: {MATERIAL} ({MODELO})")
    dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
    ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)
    p_t = ufl.TrialFunction(V)
    q_t = ufl.TestFunction(V)

    omega_c = fem.Constant(domain, PETSc.ScalarType(0j))
    vn_c = fem.Constant(domain, PETSc.ScalarType(v_n))
    r0_c = fem.Constant(domain, PETSc.ScalarType(rho0))
    aa_c = fem.Constant(domain, PETSc.ScalarType(1.0))     # coeficiente de grad-grad en el aire
    ma_c = fem.Constant(domain, PETSc.ScalarType(0j))      # coeficiente de masa en el aire
    ap_c = fem.Constant(domain, PETSc.ScalarType(1.0))     # idem en la columna
    mp_c = fem.Constant(domain, PETSc.ScalarType(0j))

    def gg(f1, f2): return ufl.inner(ufl.grad(f1), ufl.grad(f2))
    def mm(f1, f2): return ufl.inner(f1, f2)

    a_form = fem.form((aa_c * gg(p_t, q_t) - ma_c * mm(p_t, q_t)) * dx(AIR)
                      + (ap_c * gg(p_t, q_t) - mp_c * mm(p_t, q_t)) * dx(SOLID))
    L_form = fem.form(1j * omega_c * r0_c * mm(vn_c, q_t) * ds(INLET))

    # Formas lineales (vectores) para las sensibilidades:  Ka x, Ma x, Kp x, Mp x  a partir de la solución wh_f
    wh_f = fem.Function(V)
    dwh_f = fem.Function(V)
    f_Ka = fem.form(gg(wh_f, q_t) * dx(AIR))
    f_Ma = fem.form(mm(wh_f, q_t) * dx(AIR))
    f_Kp = fem.form(gg(wh_f, q_t) * dx(SOLID))
    f_Mp = fem.form(mm(wh_f, q_t) * dx(SOLID))

    def vec_forma(forma):
        v_ = fem_petsc.assemble_vector(forma)
        v_.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        return v_

    A = fem_petsc.create_matrix(a_form)

    def coef(par, w_, aire=False):
        """Coeficientes (a_aire, m_aire, a_col, m_col, rho0) del sistema para los parámetros 'par'."""
        c0_ = c0_de(par)
        r0 = par['rho0']
        rho_e, K_e = (r0 + 0j, r0 * c0_**2 + 0j) if aire else props_fluido(par, w_)
        return np.array([1.0, w_**2 / c0_**2, r0 / rho_e, w_**2 * r0 / K_e, r0], dtype=complex)

    def ensamblar_f(par, w_, aire=False):
        cf = coef(par, w_, aire)
        omega_c.value = PETSc.ScalarType(w_)
        ma_c.value = complex(cf[1]); ap_c.value = complex(cf[2]); mp_c.value = complex(cf[3])
        r0_c.value = complex(cf[4])
        A.zeroEntries()
        fem_petsc.assemble_matrix(A, a_form)
        A.assemble()
        b_ = fem_petsc.assemble_vector(L_form)
        b_.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        return b_

    def nuevo_ksp():
        k_ = PETSc.KSP().create(comm)
        k_.setOperators(A)
        k_.setType(PETSc.KSP.Type.PREONLY)
        k_.getPC().setType(PETSc.PC.Type.LU)
        k_.getPC().setFactorSolverType("mumps")
        return k_

    # Micrófonos: celda localizada una sola vez (solo celdas propias, para no contar dos veces con MPI)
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

    def leer_mics_f(fun):
        fun.x.scatter_forward()
        out = []
        for pt, cell in ((pt_mic1, cell_mic1), (pt_mic2, cell_mic2)):
            val = 0j
            if len(cell) > 0:
                val = complex(np.asarray(fun.eval(pt, cell)).reshape(-1)[0])
            out.append(comm.allreduce(val, op=MPI.SUM))
        return out[0], out[1]

    def rhs_sens(par_nom, key, rel, w_, b_, y, cf0):
        """rhs = db - dA x  (linealizado en x, cambio exacto de coeficientes) para un cambio relativo 'rel' de 'key'."""
        par2 = dict(par_nom); par2[key] = par_nom[key] * (1 + rel)
        d = coef(par2, w_) - cf0
        r_ = b_.duplicate(); r_.set(0.0)
        r_.axpy(complex(-d[0]), y[0]); r_.axpy(complex(d[1]), y[1])
        r_.axpy(complex(-d[2]), y[2]); r_.axpy(complex(d[3]), y[3])
        r_.axpy(complex(d[4] / cf0[4]), b_)                 # db = (drho0/rho0) b
        return r_

    # Propiedades del fluido equivalente (nominales) para el CSV
    rho_eq_n, K_eq_n = props_fluido(nominal, 2 * np.pi * freq)
    extra_cols = {'rho_eq_Re [kg/m^3]': np.real(rho_eq_n) * np.ones(len(freq)), 'rho_eq_Im [kg/m^3]': np.imag(rho_eq_n) * np.ones(len(freq)),
                  'K_eq_Re [Pa]': np.real(K_eq_n) * np.ones(len(freq)), 'K_eq_Im [Pa]': np.imag(K_eq_n) * np.ones(len(freq))}
    # [regresión] impedancia característica y número de onda del fluido equivalente (los rho_eq, K_eq de la forma débil)
    _Zc = np.sqrt(rho_eq_n * K_eq_n) * np.ones(len(freq)); _kc = 2 * np.pi * freq * np.sqrt(rho_eq_n / K_eq_n)
    extra_cols.update({'Zc_Re [Pa.s/m]': _Zc.real, 'Zc_Im [Pa.s/m]': _Zc.imag, 'kc_Re [1/m]': _kc.real, 'kc_Im [1/m]': _kc.imag})

    nF = len(freq)
    i_val = nF // 2
    p_mic1_arr = np.zeros(nF, dtype=complex)
    p_mic2_arr = np.zeros(nF, dtype=complex)
    dRc = {k: np.zeros(nF, dtype=complex) for k in incert}
    t_comp = t_solve = t_sens = 0.0
    log("Iniciando barrido (fluido equivalente, una factorización por frecuencia + sensibilidades por reutilización)...")
    t_inicio = time.time()
    for i, f in enumerate(freq):
        w_ = 2 * np.pi * f
        t0 = time.time()
        b = ensamblar_f(nominal, w_)
        t_comp += time.time() - t0

        t0 = time.time()
        ksp = nuevo_ksp()
        ksp.solve(b, wh_f.x.petsc_vec)
        wh_f.x.scatter_forward()
        if ksp.getConvergedReason() < 0:
            log(f"ADVERTENCIA: KSP no convergió en f = {f:.1f} Hz (razón {ksp.getConvergedReason()})")
        t_solve += time.time() - t0
        p1, p2 = leer_mics_f(wh_f)
        p_mic1_arr[i], p_mic2_arr[i] = p1, p2

        if i == i_val:   # campo de presión para ParaView (P1)
            V1 = fem.functionspace(domain, ("Lagrange", 1))
            p_out = fem.Function(V1); p_out.name = "p"
            p_out.interpolate(wh_f)
            with io.VTXWriter(comm, f"campo{SUF}_{f:.0f}Hz.bp", [p_out]) as vtx:
                vtx.write(0.0)

        if CALCULAR_ERRORES:
            t0 = time.time()
            y = tuple(vec_forma(fm) for fm in (f_Ka, f_Ma, f_Kp, f_Mp))
            cf0 = coef(nominal, w_)
            R0 = calc_R_1(p1, p2, f)
            for key, rel in incert.items():
                r_ = rhs_sens(nominal, key, rel, w_, b, y, cf0)
                ksp.solve(r_, dwh_f.x.petsc_vec)
                d1, d2 = leer_mics_f(dwh_f)
                dRc[key][i] = dR_lineal(p1, p2, d1, d2, f)
                r_.destroy()
            t_sens += time.time() - t0

            if VALIDAR and i == i_val:
                # Validación: sensibilidad linealizada vs. re-resolución completa con el parámetro desplazado en eps
                eps = 1e-4
                for key in list(incert)[:2]:
                    r_ = rhs_sens(nominal, key, eps, w_, b, y, cf0)
                    ksp.solve(r_, dwh_f.x.petsc_vec); d1, d2 = leer_mics_f(dwh_f); r_.destroy()
                    dR_lin = dR_lineal(p1, p2, d1, d2, f)
                    par2 = dict(nominal); par2[key] = nominal[key] * (1 + eps)
                    b2 = ensamblar_f(par2, w_)
                    ksp2 = nuevo_ksp(); ksp2.solve(b2, dwh_f.x.petsc_vec)
                    q1, q2 = leer_mics_f(dwh_f); ksp2.destroy(); b2.destroy()
                    dR_full = calc_R_1(q1, q2, f) - R0
                    log(f"Validación sensibilidad [{key}] a {f:.0f} Hz: |dR_lineal| = {abs(dR_lin):.3e}, |dR_completo| = {abs(dR_full):.3e}, "
                        f"diferencia relativa = {abs(dR_lin - dR_full) / (abs(dR_full) + 1e-300):.2e}")
        ksp.destroy(); b.destroy()

        if rank == 0 and (i == 2 or (i + 1) % 10 == 0 or i == 0):
            el = time.time() - t_inicio
            print(f"[{i+1}/{nF}] f = {f:7.1f} Hz | transcurrido {el/60:5.1f} min | restante estimado {el/(i+1)*(nF-i-1)/60:5.1f} min", flush=True)

    if INFORME_TIEMPOS:
        log(f"Tiempos: ensamblar A+b {t_comp:.1f} s | factorizar+resolver {t_solve:.1f} s | sensibilidades {t_sens:.1f} s | "
            f"total barrido {(time.time()-t_inicio)/60:.1f} min")

    if CONTROL_ENERGIA:
        A_ctrl = []
        for i_ in sorted(set([0, nF // 2, nF - 1])):
            w_ = 2 * np.pi * freq[i_]
            b_c = ensamblar_f(nominal, w_, aire=True)       # columnas llenas de aire
            ksp_c = nuevo_ksp(); ksp_c.solve(b_c, wh_f.x.petsc_vec)
            q1, q2 = leer_mics_f(wh_f); ksp_c.destroy(); b_c.destroy()
            A_ctrl.append(1 - abs(calc_R_1(q1, q2, freq[i_]))**2)
        log("Control columnas de aire (A debe ser ~0, ~1e-10 o menos):", np.array2string(np.asarray(A_ctrl), precision=2))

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
    pd.DataFrame(datos).to_csv(f'resultados_tarea3{SUF}.csv', index=False, float_format='%.10e', encoding='utf-8')
    parametros = {'h_tube [m]': h_tube, 'L_air1 [m]': L_air1, 'L_air2 [m]': L_air2, 'N_cols [-]': N_cols,
                  'w_col [m]': w_col, 'd_col [m]': d_col, 'h_col [m]': h_col, 'gap_x [m]': gap_x,
                  'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1, 'v_n [m/s]': v_n,
                  'meshsize_air [m]': meshsize_air, 'meshsize_solid [m]': meshsize_solid,
                  'procesos_MPI [-]': comm.size}
    parametros['material'] = MATERIAL
    parametros['modelo'] = MODELO
    UNIDADES_NOMINAL = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}   # [regresión]
    for k_, v_ in nominal.items():
        parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = v_
    for k_inc, v_inc in incert.items():
        parametros[f'incert_rel_{k_inc} [-]'] = v_inc
    pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
        f'parametros_tarea3{SUF}.csv', index=False, float_format='%.10e', encoding='utf-8')
    print(f'CSV guardados: resultados_tarea3{SUF}.csv ({len(freq)} filas, {len(datos)} columnas) y parametros_tarea3{SUF}.csv')

    plt.figure(figsize=(10, 5))
    plt.plot(freq, np.abs(R_m), "r-", lw=2, label="Reflexión simulada ($|R|$)")
    if banda_R is not None:
        plt.fill_between(freq, banda_R[0], banda_R[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (sensibilidad de primer orden)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel(r"Coeficiente de Reflexión ($|R|$)", fontsize=12)
    plt.title(f"Módulo de Reflexión - Columnas ({MATERIAL})", fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.xlim(freq[0], freq[-1])
    plt.ylim(0, 1.05)
    plt.legend()
    plt.savefig(f"tarea3_reflexion_columnas{SUF}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.plot(freq, A_m, "b-", lw=2, label=r"Absorción simulada ($alpha$)")
    if banda_A is not None:
        plt.fill_between(freq, banda_A[0], banda_A[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (sensibilidad de primer orden)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel(r"Coeficiente de absorción ($alpha$)", fontsize=12)
    plt.title(f"Coeficiente de Absorción - Columnas ({MATERIAL})", fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.xlim(freq[0], freq[-1])
    plt.ylim(0, max(1.3 * np.nanmax(A_m), 1e-9))   # escala ajustada al máximo de A
    plt.legend()
    plt.savefig(f"tarea3_absorcion_columnas{SUF}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.semilogy(freq, np.maximum(A_m, 1e-16), "b-", lw=2, label=r"$A = 1-|R|^2$")
    plt.semilogy(freq, np.maximum(1 - np.abs(R_m), 1e-16), "r--", lw=1.5, label=r"$1-|R|$")
    plt.xlabel("Frecuencia [Hz]", fontsize=12)
    plt.ylabel("Magnitud (escala log)", fontsize=12)
    plt.title(f"Absorción y 1-|R| en escala logarítmica ({MATERIAL})", fontsize=14)
    plt.grid(True, alpha=0.3, which="both")
    plt.xlim(freq[0], freq[-1])
    plt.legend()
    plt.savefig(f"tarea3_absorcion_log{SUF}.png", dpi=150, bbox_inches="tight")
    print(f"Resumen: A min = {np.nanmin(A_m):.3e}, A max = {np.nanmax(A_m):.3e}, |R| medio = {np.nanmean(np.abs(R_m)):.6f}")
    plt.show()