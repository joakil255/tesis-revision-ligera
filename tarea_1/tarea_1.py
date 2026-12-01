
# Tarea 1: Tubo de impedancia vacío (FEniCSx)
#
# Configuración por variables de entorno (opcional; con todas sin definir el script hace exactamente lo de siempre):
#   FREQ_RANGO=fmin,fmax,n  reemplaza el barrido de frecuencias (por defecto 100,2500,121)
#   NFREQ=k                 se queda con las primeras k frecuencias (se aplica después de FREQ_RANGO)
#   MALLA_FACTOR=x          multiplica el tamaño de malla del aire (por defecto 1.0)
#   NO_SHOW=1               no llama plt.show() (la figura se guarda igual)
#   NOSUF=1                 no agrega sufijo a los archivos de salida
# Si se define FREQ_RANGO, NFREQ o MALLA_FACTOR distinto de 1, los archivos de salida (.msh, .png, .csv) llevan un sufijo
# (_f<fmin>-<fmax>-<n>, _nf<k>, _malla<x>) para no pisar la corrida completa. Sin variables los nombres no cambian.


import os
import sys
import subprocess
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import dolfinx
import gmsh
from dataclasses import dataclass


@dataclass
class Config:
    freq: np.ndarray       # barrido de frecuencias [Hz]
    malla_factor: float    # factor sobre el tamaño de malla del aire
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
# ===================== GEOMETRÍA (\Omega_f) =====================
h_tube  = 6.7e-2     # Lado de la sección transversal del tubo [m]
L_total = 0.64       # Largo total del dominio fluido [m]

# ===================== AIRE (Fluido sin pérdidas) =====================
rho0 = 1.204        # Densidad del aire [kg/m^3]
c0   = 340.0        # Velocidad del sonido [m/s]
freq = cfg.freq # Barrido de frecuencia [Hz]
v_n  = 1e-5         # Velocidad normal impuesta en \Gamma_i [m/s]

# ===================== MALLA GMSH =====================
meshsize_air = 0.015 * cfg.malla_factor
msh_filename = f"Tubo_Vacio_Tarea1{cfg.suf}.msh"

AIR = 1
INLET = 2

gmsh.initialize()
gmsh.model.add("Tubo_Vacio_Tarea1")
occ = gmsh.model.occ

# Creación del dominio único \Omega_f
box_air = occ.addBox(0, 0, 0, L_total, h_tube, h_tube)
occ.synchronize()

# Asignar grupo físico al volumen \Omega_f
gmsh.model.addPhysicalGroup(3, [box_air], AIR, "Omega_f")

# Asignar grupo físico a la frontera de entrada \Gamma_i (x = 0)
inlet_s = []
for dim, tag in gmsh.model.getEntities(2):
    x0, _, _, x1, _, _ = gmsh.model.getBoundingBox(dim, tag)
    if abs(x0) < 1e-6 and abs(x1) < 1e-6:
        inlet_s.append(tag)

gmsh.model.addPhysicalGroup(2, inlet_s, INLET, "Gamma_i")

# Generar malla 3D
gmsh.option.setNumber("Mesh.MeshSizeMax", meshsize_air)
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

assert np.dtype(PETSc.ScalarType).kind == "c", "PETSc debe estar compilado en modo complejo."

mesh_data = gmshio.read_from_msh(msh_filename, MPI.COMM_WORLD, 0, gdim=3)
domain = mesh_data.mesh
cell_tags = mesh_data.cell_tags
facet_tags = mesh_data.facet_tags
domain.topology.create_connectivity(domain.topology.dim - 1, domain.topology.dim)

# Espacio escalar Lagrange P2 para la presión acústica p (H^1)
V = fem.functionspace(domain, ("Lagrange", 2))
print(f"DOFs totales en el espacio H^1 (Presión): {V.dofmap.index_map.size_global}")

# ===================== FORMULACIÓN VARIACIONAL =====================
dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)

p = ufl.TrialFunction(V)
q = ufl.TestFunction(V)

omega_c = fem.Constant(domain, PETSc.ScalarType(0j))
vn_c = fem.Constant(domain, PETSc.ScalarType(v_n))

# Lado izquierdo (Forma bilinear a(p, q))
# Las paredes rígidas (\Gamma) tienen \nabla p \cdot n = 0 (Condición de Neumann natural),
# por lo que su término de frontera se anula en la formulación débil.
a_form = fem.form((ufl.inner(ufl.grad(p), ufl.grad(q)) - (omega_c / c0)**2 * ufl.inner(p, q)) * dx(AIR))

# Lado derecho (Forma lineal L(q)): Fuente en \Gamma_i
# \nabla p \cdot n = i \omega \rho_0 v_n
L_form = fem.form(1j * omega_c * rho0 * ufl.inner(vn_c, q) * ds(INLET))

# ===================== SOLVER =====================
from dolfinx.fem.petsc import assemble_matrix, assemble_vector

# Punto de medición en el fondo del tubo (x = L_total, y = h/2, z = h/2)
bb = geometry.bb_tree(domain, domain.topology.dim)
pt_back = np.array([[L_total, h_tube / 2, h_tube / 2]])

def probe(fun, point):
    cands = geometry.compute_collisions_points(bb, point)
    cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
    return np.asarray(fun.eval(point, cells[:1])).reshape(-1)

p_back = []
ph = fem.Function(V)

print(r"Iniciando resolución del problema acústico en \Omega_f...")
for i, f in enumerate(freq):
    w_val = 2 * np.pi * f
    omega_c.value = w_val
    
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
    
    p_back.append(probe(ph, pt_back)[0])
    
    solver.destroy(); A.destroy(); b.destroy()
    
    if (i + 1) % 20 == 0 or i == 0:
        print(f"[{i+1}/{len(freq)}] f = {f:7.1f} Hz | |p_fondo| = {abs(p_back[-1]):.3e} Pa")

# ===================== GRÁFICO =====================
plt.figure(figsize=(10, 5))
plt.plot(freq, 20 * np.log10(np.abs(p_back) / 2e-5), "b-", lw=2, label="Presión en la pared de fondo ($x = L$)")
plt.grid(True, alpha=0.3, which="both")
plt.xlabel("Frecuencia [Hz]", fontsize=12)
plt.ylabel("Nivel de Presión Sonora [dB]", fontsize=12)
plt.title(r"Respuesta en frecuencia para el tubo vacío ($\Omega_f$)", fontsize=14)
plt.xlim(freq[0], freq[-1])
plt.legend()
plt.savefig(f"tarea1_tubo_vacio_respuesta{cfg.suf}.png", dpi=150, bbox_inches="tight")
if cfg.mostrar: plt.show()

# ===================== [regresión] SALIDA CSV (agregado al final; no cambia nada de lo anterior) =====================
# En el tubo vacío no hay muestra ni micrófonos: R, A y Z no aplican. Se guarda la presión en la pared de fondo.
_p_back = np.asarray(p_back)
pd.DataFrame({'f [Hz]': freq, 'p_fondo_Re [Pa]': _p_back.real, 'p_fondo_Im [Pa]': _p_back.imag, 'p_fondo_abs [Pa]': np.abs(_p_back)}).to_csv(
    f'resultados_tarea1{cfg.suf}.csv', index=False, float_format='%.10e', encoding='utf-8')
print(f'CSV guardado: resultados_tarea1{cfg.suf}.csv ({len(freq)} filas)')
