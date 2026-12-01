# Tarea 5 (Fase 2, medios PERMEO-ELÁSTICOS, Venegas & Boutin): columnas de material permeo-elástico en el tubo de impedancia virtual.
# Copia de Tarea_4.py (mismo experimento: geometría, malla, micrófonos, frecuencias, c0, entrada de velocidad, dos micrófonos ISO 10534-2,
# convención e^{+j w t}, PETSc complejo, MUMPS). Cambios marcados  # [FASE2].
#
#   Medio permeo-elástico = esqueleto rígido + películas delgadas empotradas. A gran escala es un FLUIDO EQUIVALENTE:
#       div<v> = -j w C P ;  <v> = -K(w) grad P ;  rho(w) = eta/(j w K)           [JFM2017 Ecs. 2.43-2.49; WM2022 Ec. 57]
#   Por eso NO hay desplazamiento del sólido: solo la presión p, con la forma débil de tarea3_materiales.py (rama 'fluido equivalente'):
#       A = Ka - (w/c0)^2 Ma + (rho0/rho_g) Kp - w^2 (rho0/K_g) Mp,   rho_g = rho_poro/phi,  K_g = K_poro/phi   (magnitudes por volumen total)
#   Lo nuevo es cómo se obtienen rho(w) y C(w): ver permeo_efectivo.py (motor 'celda' = Etapa D, 'asintotico' = Etapa B4).
#
#   Estructura: leer_config() -> Config (todas las variables de entorno) | geometria() -> Geometria y construir_malla() (gmsh) |
#   SistemaTubo (matrices base, A(w), KSP/MUMPS único, sondas, barrido con sensibilidades) | reflexion()/absorcion() (ISO 10534-2) |
#   validaciones F1 control_energia, F2 validacion_capa1d, F3 comparar_cierres, F4/E pasividad, F5 avisos_validez |
#   escribir_resultados() (CSV) y figuras() | main(). Las líneas [F1]..[F5] que imprime las lee permeo_validar.py (puerta F): no cambiar su texto.
#
#   Uso (serie):   python Tarea_5.py
#   MPI (mpirun -n N): solo si las tablas de celda ya están en PERMEO_CACHE (permeo_celda.py no corre en paralelo).
#   Variables de entorno (las de Tarea_4 se mantienen):
#     MATERIAL=<clave de MATERIALES>  NFREQ=<n>  FREQ_RANGO=fmin,fmax,n  MALLA_FACTOR=<f>  GEOMETRIA=columnas|capa1d  NOVAL=1  NO_SHOW=1  NOSUF=1
#     [FASE2] PERMEO_MORF=conectada|cerrada|dead_end|mixta   PERMEO_MOTOR=celda|asintotico   BASE_POROSA=celda|espuma_blanda|esferas
#             PELICULA=jfm_pei|wm_polimida|mm_pe|propio|elastomero_20um|elastomero_10um|pet_6um   PERMEO_E=<Pa>  PERMEO_T=<N/m>
#             PERMEO_ESCALA=<f>  TERMICO=adiabatico|lafarge  NMODOS=<n>  PERMEO_PHI=<phi del material>  PERMEO_MALLA_CELDA=<f>  COMPARAR_CIERRES=0|1
#             PERMEO_CACHE=<carpeta de las tablas de celda> (por defecto, la carpeta de este script)
#             PERMEO_ETA_P=<factor de pérdida de la película, E -> E (1 + j eta_p)> (por defecto 0: sin pérdida; con 0 todo queda como antes)
#             PERMEO_ANISO=iso|x  forma de la matriz de la columna (por defecto iso: la de siempre, sin ningún cambio). Con x el flujo en la
#                   columna es solo en x (densidad diag(rho_g, inf, inf): Kp = int dp/dx dq/dx); la orientación (decisión D3) es [SUPUESTO].
#                   Solo con x: línea [ANISO] en el log, sufijo _anisox en los nombres de archivo y fila PERMEO_ANISO en parametros_*.csv.
#                   Equivale a tarea_5/resultados_fase3/p7/tubo_anisotropo.py --forma x (mecanismo histórico de P7, P14 y P15).
import os
import sys
import time
from dataclasses import dataclass
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import faulthandler
faulthandler.enable()
import gmsh
from mpi4py import MPI
from petsc4py import PETSc

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # raíz del repo: comun/
from comun import tubo
tubo.configurar_mumps()   # mat_mumps_icntl_14 = 100
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import biot_coeficientes as bc
import permeo_efectivo as pe            # [FASE2]
import permeo_modos_pelicula as pmod    # [FASE2]
import permeo_analitico as pa_         # [FASE2] F5: validez_F5
import permeo_diseno as pdis           # [P9] F5 3/3: f1 en vacío con la misma función del diseño (incluye la tensión T)

comm = MPI.COMM_WORLD
rank = comm.rank
log = tubo.log

# ===================== CONFIGURACIÓN (todas las variables de entorno se leen en leer_config) =====================
# MATERIAL elige la celda de los papers que da rho(w) y C(w) (motor 'celda'): 'permeo_jfm' = [JFM2017 Fig. 4b], 'permeo_wm' = [WM2022 Fig. 9].
MATERIALES = {                                                     # [FASE2]
    'permeo_jfm': dict(modelo='permeo', celda='jfm'),
    'permeo_wm':  dict(modelo='permeo', celda='wm'),
}


@dataclass
class Config:
    """Configuración de una corrida. Los nombres de las variables de entorno están en la cabecera del archivo."""
    geometria: str            # GEOMETRIA = columnas | capa1d
    freq: np.ndarray          # FREQ_RANGO = fmin,fmax,n ; NFREQ = n (primeras n)
    material: str             # MATERIAL (clave de MATERIALES)
    mat: dict
    morf: str                 # PERMEO_MORF = conectada | cerrada | dead_end | mixta
    motor: str                # PERMEO_MOTOR = celda | asintotico
    base_porosa: str          # BASE_POROSA
    pelicula: str             # PELICULA (clave de permeo_efectivo.PELICULAS)
    pel: object               # pmod.Pelicula con PERMEO_E, PERMEO_T y PERMEO_ETA_P aplicados
    escala: float             # PERMEO_ESCALA
    termico: str              # TERMICO = adiabatico | lafarge
    nmodos: int               # NMODOS
    malla_celda: float        # PERMEO_MALLA_CELDA
    malla_factor: float       # MALLA_FACTOR
    suf: str                  # sufijo de las figuras (NOSUF = sin sufijo)
    suf_csv: str              # sufijo de los CSV
    calcular_errores: bool
    control_energia: bool     # F1 (se apaga con NOVAL)
    informe_tiempos: bool
    comparar_cierres: bool    # F3: COMPARAR_CIERRES = 0 | 1 (por defecto 1, o 0 con NOVAL)
    dir_cache: str            # PERMEO_CACHE (por defecto, la carpeta de este script)
    phi: object               # PERMEO_PHI (None = la de la celda)
    mostrar: bool             # plt.show() salvo NO_SHOW
    aniso: str = 'iso'        # PERMEO_ANISO = iso | x (forma de la matriz de la columna; con 'iso' todo queda como antes)


def leer_config(env=os.environ):
    """Lee la configuración de las variables de entorno (mismos valores por defecto y mismo sufijo que antes)."""
    aniso = env.get('PERMEO_ANISO') or 'iso'                                         # vacío = ausente = iso
    if aniso not in ('iso', 'x'):
        raise ValueError(f"PERMEO_ANISO = {aniso!r} no es válido: use 'iso' (columna isótropa, por defecto) o 'x' (flujo solo en x).")
    geometria = env.get('GEOMETRIA', 'columnas')
    freq = np.linspace(100, 1000, 100)
    if env.get('FREQ_RANGO'):
        _f0, _f1, _n = env['FREQ_RANGO'].split(',')
        freq = np.linspace(float(_f0), float(_f1), int(_n))
    if env.get('NFREQ'): freq = freq[:int(env['NFREQ'])]
    material = env.get('MATERIAL', 'permeo_jfm')
    morf = env.get('PERMEO_MORF', 'conectada')                                       # [FASE2]
    motor = env.get('PERMEO_MOTOR', 'celda')                                         # [FASE2]
    pelicula = env.get('PELICULA', 'jfm_pei')                                        # [FASE2]
    pel = pmod.Pelicula(**{k: getattr(pe.PELICULAS[pelicula], k) for k in ('E', 'nu', 'rho_p', 't', 'T')})   # [FASE2]
    suf = '_' + material + '_' + morf                                                # [FASE2] sufijo: material y morfología
    if env.get('PERMEO_E'):                                                          # [FASE2] como BIOT_E_S
        pel.E = float(env['PERMEO_E']); suf += f"_E{pel.E:.0e}"
    if env.get('PERMEO_T'):                                                          # [FASE2]
        pel.T = float(env['PERMEO_T']); suf += f"_T{pel.T:g}"
    if float(env.get('PERMEO_ETA_P') or 0.0) != 0.0:                                 # factor de pérdida de la película (por defecto 0)
        pel.eta_p = float(env['PERMEO_ETA_P']); suf += f"_etap{pel.eta_p:g}"
    suf += f"_{pelicula}_{motor}"
    malla_factor = float(env.get('MALLA_FACTOR', '1.0'))
    if malla_factor != 1.0: suf += f'_malla{malla_factor:g}'
    if geometria != 'columnas': suf += '_' + geometria
    suf_csv = f'_{material}_{morf}'                                                  # [FASE2] nombre pedido: ..._<material>_<morf>.csv
    if aniso == 'x': suf += '_anisox'; suf_csv += '_anisox'                          # solo con x: con iso los nombres no cambian
    if env.get('NOSUF'): suf = suf_csv = ''
    noval = env.get('NOVAL') is not None
    return Config(geometria=geometria, freq=freq, material=material, mat=dict(MATERIALES[material]), morf=morf, motor=motor,
                  base_porosa=env.get('BASE_POROSA', 'celda'), pelicula=pelicula, pel=pel,
                  escala=float(env.get('PERMEO_ESCALA', '1.0')), termico=env.get('TERMICO', 'adiabatico'),
                  nmodos=int(env.get('NMODOS', '8')), malla_celda=float(env.get('PERMEO_MALLA_CELDA', '1.0')),
                  malla_factor=malla_factor, suf=suf, suf_csv=suf_csv,
                  calcular_errores=True, control_energia=not noval, informe_tiempos=True,
                  comparar_cierres=env.get('COMPARAR_CIERRES', '1' if not noval else '0') == '1',   # [FASE2] F3
                  dir_cache=env.get('PERMEO_CACHE', os.path.dirname(os.path.abspath(__file__))),
                  phi=(float(env['PERMEO_PHI']) if env.get('PERMEO_PHI') else None),
                  mostrar=not env.get('NO_SHOW'), aniso=aniso)


# ===================== GEOMETRÍA, COLUMNAS Y MICRÓFONOS (idéntico a Tarea_4.py) =====================
AIR, SOLID, INLET = 1, 2, 3          # grupos físicos de la malla del tubo


@dataclass
class Geometria:
    """Tubo, columnas, micrófonos (ISO 10534-2) y parámetros de la malla del tubo. Longitudes en [m]."""
    h_tube: float
    L_air1: float
    L_air2: float
    N_cols: int
    w_col: float
    d_col: float
    h_col: float
    gap_x: float
    x_front: float
    x_back: float
    L_total: float
    sep_mic: float
    dist_mic1: float
    mic1_posx: float
    mic2_posx: float
    x_1: float
    x_2: float
    mic_y: float
    mic_z: float
    meshsize_air: float
    meshsize_solid: float
    msh_filename: str
    pillar_bounds: list   # (x0, x1, y0, y1, z0, z1) de cada columna


def geometria(cfg):
    """Mismos valores y mismas operaciones que el bloque original (Tarea_4.py)."""
    h_tube  = 6.7e-2
    L_air1  = 0.61
    L_air2  = 0.05

    N_cols = 4
    w_col = 0.015 # en [m]
    d_col = 0.03
    h_col = 0.05
    gap_x = 0.015

    if cfg.geometria == 'capa1d':      # validación 1D: una capa de espesor h_col (todo el ancho y alto del tubo), pared rígida al fondo
        N_cols, w_col, d_col, gap_x, L_air2 = 1, h_col, h_tube, 0.0, 0.0

    x_front = L_air1
    x_back = L_air1 + N_cols * w_col + (N_cols - 1) * gap_x
    L_total = x_back + L_air2

    # micrófonos
    sep_mic   = 5.24e-2
    dist_mic1 = 0.15
    mic1_posx = x_front - dist_mic1
    mic2_posx = mic1_posx + sep_mic
    x_1 = x_front - mic1_posx
    x_2 = x_front - mic2_posx
    mic_y = h_tube * 0.998
    mic_z = h_tube / 2

    # malla del tubo (idéntica a Tarea_4.py; solo cambia el nombre)
    meshsize_air = 0.020 * cfg.malla_factor
    meshsize_solid = 0.010 * cfg.malla_factor
    msh_filename = f"Tubo_Permeo_{cfg.geometria}_{cfg.malla_factor:g}.msh"      # [FASE2]

    pillar_bounds = []
    x_curr = x_front
    y_start = (h_tube - d_col) / 2
    for i in range(N_cols):
        pillar_bounds.append((x_curr, x_curr + w_col, y_start, y_start + d_col, 0.0, h_col if cfg.geometria == 'columnas' else h_tube))
        x_curr += w_col + gap_x
    return Geometria(h_tube, L_air1, L_air2, N_cols, w_col, d_col, h_col, gap_x, x_front, x_back, L_total, sep_mic, dist_mic1,
                     mic1_posx, mic2_posx, x_1, x_2, mic_y, mic_z, meshsize_air, meshsize_solid, msh_filename, pillar_bounds)


# ===================== FÍSICA =====================
rho0 = bc.AIRE['rho0']
c0 = np.sqrt(bc.AIRE['gamma'] * bc.AIRE['P_0'] / rho0)
v_n  = 1e-5


# ---- F5: avisos de validez [FASE2]
def avisos_validez(cfg, geo):
    """F5 [Etapa 4 de HOJA_DE_RUTA_FAILS.md]: las 3 comprobaciones de validez se imprimen SIEMPRE con valor, umbral y estado OK/AVISO
    (lógica en permeo_analitico.validez_F5). En capa1d la 'menor dimensión de la muestra' es min(espesor de la capa, sección del tubo)."""
    mm = 1e-3
    ell = max(2 * 23 * mm, 30 * mm) * cfg.escala            # tamaño de celda: mayor dimensión de la celda de [JFM2017]
    lam_min = c0 / cfg.freq[-1]
    dim_min = min(geo.w_col, geo.d_col, geo.h_col)
    R_p = {'jfm': 17 * mm, 'wm': (15 * mm if cfg.morf != 'cerrada' else 21 * mm)}.get(cfg.mat['celda'], 17 * mm) * cfg.escala
    # [P9] f1 en vacío con permeo_diseno.f1_vacio: T = 0 -> flexión analítica (igual que antes); T > 0 -> modos numéricos flexión + tensión
    f1 = pdis.f1_vacio(pmod.Pelicula(cfg.pel.E, cfg.pel.nu, cfg.pel.rho_p, cfg.pel.t, cfg.pel.T), R_p)
    log(f"[F5 datos] l = {ell*1e3:.1f} mm, lambda_min = {lam_min*1e3:.0f} mm, menor dimensión de la muestra = {dim_min*1e3:.1f} mm ({cfg.geometria}), "
        f"f1 en vacío = {f1:.1f} Hz, banda {cfg.freq[0]:.0f}-{cfg.freq[-1]:.0f} Hz")
    for c in pa_.validez_F5(ell, lam_min, dim_min, f1, cfg.freq[-1]):
        log(pa_.texto_validez_F5(c))
    if cfg.escala != 1.0:
        log(f"[F5 nota] PERMEO_ESCALA = {cfg.escala:g}: el espesor t NO se escala (ESCALA_T=0): la resonancia cambia respecto a la celda del paper.")
    if cfg.motor == 'asintotico':
        log("[F5 nota] motor asintótico: [SUPUESTO] aproximación de ingeniería sobre una base sin películas reales (ver permeo_analitico B4).")

# ===================== MALLA GMSH DEL TUBO (idéntica a Tarea_4.py; solo cambia el nombre) =====================
def construir_malla(geo, comm):
    """Escribe geo.msh_filename (solo el rango 0) con la misma secuencia de llamadas a gmsh que el script original."""
    if comm.rank == 0:
        gmsh.initialize()
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("Tubo_Columnas_Permeo")
        occ = gmsh.model.occ

        box_air = occ.addBox(0, 0, 0, geo.L_total, geo.h_tube, geo.h_tube)
        solid_tags = []
        for (bx0, bx1, by0, by1, bz0, bz1) in geo.pillar_bounds:
            solid_tags.append((3, occ.addBox(bx0, by0, bz0, bx1 - bx0, by1 - by0, bz1 - bz0)))

        occ.fragment([(3, box_air)], solid_tags)
        occ.synchronize()

        air_vols, solid_vols = [], []
        for dim, tag in gmsh.model.getEntities(3):
            xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.getBoundingBox(dim, tag)
            cx, cy, cz = (xmin + xmax) / 2, (ymin + ymax) / 2, (zmin + zmax) / 2
            dentro = any(b[0] - 1e-6 < cx < b[1] + 1e-6 and b[2] - 1e-6 < cy < b[3] + 1e-6 and b[4] - 1e-6 < cz < b[5] + 1e-6
                         and (xmax - xmin) < (b[1] - b[0]) + 1e-6 for b in geo.pillar_bounds)
            (solid_vols if dentro else air_vols).append(tag)

        inlet_s = []
        for dim, tag in gmsh.model.getEntities(2):
            x0, _, _, x1, _, _ = gmsh.model.getBoundingBox(dim, tag)
            if abs(x0) < 1e-6 and abs(x1) < 1e-6:
                inlet_s.append(tag)

        gmsh.model.addPhysicalGroup(3, air_vols, AIR, "Omega_f")
        gmsh.model.addPhysicalGroup(3, solid_vols, SOLID, "Omega_poro")
        gmsh.model.addPhysicalGroup(2, inlet_s, INLET, "Gamma_i")

        gmsh.option.setNumber("Mesh.MeshSizeMax", geo.meshsize_air)
        fld = gmsh.model.mesh.field
        f_box = fld.add("Box")
        fld.setNumber(f_box, "VIn", geo.meshsize_solid)
        fld.setNumber(f_box, "VOut", geo.meshsize_air)
        fld.setNumber(f_box, "XMin", geo.x_front - 0.02)
        fld.setNumber(f_box, "XMax", geo.x_back + 0.02)
        fld.setNumber(f_box, "YMin", -1.0); fld.setNumber(f_box, "YMax", 1.0)
        fld.setNumber(f_box, "ZMin", -1.0); fld.setNumber(f_box, "ZMax", 1.0)
        fld.setAsBackgroundMesh(f_box)

        gmsh.model.mesh.generate(3)
        gmsh.write(geo.msh_filename)
        gmsh.finalize()
    comm.Barrier()


# ===================== FENICSX SETUP =====================
from dolfinx.io import gmsh as gmshio
from dolfinx import fem, geometry
from dolfinx.fem import petsc as fem_petsc
import ufl

assert np.dtype(PETSc.ScalarType).kind == "c", "PETSc debe estar compilado en modo complejo."

def reflexion(p1, p2, f, geo):
    """Procesamiento ISO 10534-2 de dos micrófonos (idéntico a Tarea_4.py): devuelve (H12, R), con R referida al plano x_front.
    Acepta escalares (sensibilidades, controles F1) o arreglos (barridos): mismas operaciones en los dos casos."""
    return tubo.reflexion(p1, p2, f, c0, geo.sep_mic, geo.x_1)


def absorcion(R):
    """A = 1 - |R|^2."""
    return tubo.absorcion(R)

# Constantes nominales y sus incertidumbres relativas 1-sigma (SUPUESTOS EDITABLES). [FASE2] Solo constantes del aire: la sensibilidad a los
# parámetros de la película (E, t, rho_p, T) exigiría recalcular la celda en cada frecuencia y NO se incluye (columnas ausentes, no NaN).
nominal = dict(bc.AIRE)
incert = {'rho0': 0.005, 'P_0': 0.003, 'gamma': 0.003}
UNIDAD_NOMINAL = {'rho0': 'kg/m^3', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)', 'gamma': '-', 'P_0': 'Pa'}   # parametros_*.csv


# ===================== SISTEMA FEM DEL TUBO [FASE2: solo presión, sin u ni espacio mixto] =====================
class SistemaTubo:
    """Problema de presión en el tubo: matrices base independientes de w, matriz A(w), un único KSP/MUMPS (análisis simbólico una vez),
    sondas de los micrófonos y barrido en frecuencia con sensibilidades por reutilización de la factorización.
    Misma forma débil que la rama 'fluido equivalente' de tarea3_materiales.py:  A(w) = Ka - (w/c0)^2 Ma + (rho0/rho_g) Kp - w^2 (rho0/K_g) Mp."""

    def __init__(self, cfg, geo, comm):
        self.comm, self.geo = comm, geo
        mesh_data = gmshio.read_from_msh(geo.msh_filename, comm, 0, gdim=3)
        domain = mesh_data.mesh
        cell_tags = mesh_data.cell_tags
        facet_tags = mesh_data.facet_tags
        domain.topology.create_connectivity(domain.topology.dim - 1, domain.topology.dim)
        self.domain = domain

        V = fem.functionspace(domain, ("Lagrange", 2))
        log(f"DOFs totales (presión): {V.dofmap.index_map.size_global}  |  procesos MPI: {comm.size}  |  material: {cfg.material} (permeo, {cfg.morf})  |  geometría: {cfg.geometria}")

        dx = ufl.Measure("dx", domain=domain, subdomain_data=cell_tags)
        ds = ufl.Measure("ds", domain=domain, subdomain_data=facet_tags)
        p_t, q_t = ufl.TrialFunction(V), ufl.TestFunction(V)
        def gg(f1, f2): return ufl.inner(ufl.grad(f1), ufl.grad(f2))
        def mm(f1, f2): return ufl.inner(f1, f2)

        # Matrices base independientes de w y de los parámetros (orden de 'nombres' = orden de coefs)
        formas = {'KpA': gg(p_t, q_t) * dx(AIR), 'MpA': mm(p_t, q_t) * dx(AIR), 'KpP': gg(p_t, q_t) * dx(SOLID), 'MpP': mm(p_t, q_t) * dx(SOLID)}
        if cfg.aniso == 'x':       # [ANISO] solo la matriz de la columna: la misma clave y el mismo orden, con dp/dx dq/dx en lugar de grad p . grad q
            formas['KpP'] = ufl.inner(p_t.dx(0), q_t.dx(0)) * dx(SOLID)
            log("[ANISO] PERMEO_ANISO = x: FLUJO SOLO EN x en la columna (Kp = int dp/dx dq/dx; densidad diag(rho_g, inf, inf)). "
                "La orientación de los canales a lo largo de la onda (decisión D3) es [SUPUESTO].")
        nombres = list(formas)
        L_form = fem.form(ufl.inner(1.0, q_t) * ds(INLET))
        t0 = time.time()
        mats = []
        for nm in nombres:
            A_ = fem_petsc.create_matrix(fem.form(formas[nm]))
            A_.zeroEntries(); fem_petsc.assemble_matrix(A_, fem.form(formas[nm])); A_.assemble()
            mats.append(A_)
        log(f"Matrices base ({len(mats)}) ensambladas en {time.time() - t0:.1f} s")
        A = mats[0].duplicate(copy=True)
        for m_ in mats[1:]:
            A.axpy(1.0, m_, structure=PETSc.Mat.Structure.DIFFERENT_NONZERO_PATTERN)
        b_base = fem_petsc.assemble_vector(L_form)
        b_base.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        self.mats, self.A, self.b_base = mats, A, b_base
        self.wh = fem.Function(V); self.dwh = fem.Function(V)
        self._ksp = None

        self.bb = geometry.bb_tree(domain, domain.topology.dim)
        self.n_owned = domain.topology.index_map(domain.topology.dim).size_local
        self.pt_mic1 = np.array([[geo.mic1_posx, geo.mic_y, geo.mic_z]]); self.pt_mic2 = np.array([[geo.mic2_posx, geo.mic_y, geo.mic_z]])
        self.cell_mic1, self.cell_mic2 = self.localizar(self.pt_mic1), self.localizar(self.pt_mic2)

    @staticmethod
    def coefs(par, w_, rho_e, K_e, aire=False):
        """Coeficientes c_k(w) (orden de 'nombres'): [1, -(w/c0)^2, rho0/rho_g, -w^2 rho0/K_g]; rho_e, K_e por volumen total. aire: columnas de aire (control)."""
        r0 = par['rho0']; c0_ = np.sqrt(par['gamma'] * par['P_0'] / r0)
        if aire:
            rho_e, K_e = r0 + 0j, r0 * c0_**2 + 0j
        return np.array([1.0, -w_**2 / c0_**2, r0 / rho_e, -w_**2 * r0 / K_e], dtype=complex)

    def ensamblar(self, par, w_, rho_e, K_e, aire=False):
        """A(w) en self.A y devuelve el lado derecho b(w) (nuevo vector: destruirlo después)."""
        self.A.zeroEntries()
        for c_, m_ in zip(self.coefs(par, w_, rho_e, K_e, aire), self.mats):
            self.A.axpy(complex(c_), m_, structure=PETSc.Mat.Structure.SUBSET_NONZERO_PATTERN)
        b_ = self.b_base.copy(); b_.scale(1j * w_ * par['rho0'] * v_n)
        return b_

    def ksp(self):
        """KSP/MUMPS único (se crea la primera vez; luego solo se refactoriza)."""
        if self._ksp is not None: return self._ksp
        self._ksp = tubo.crear_ksp_mumps(self.comm, self.A)
        return self._ksp

    def localizar(self, point):
        return tubo.localizar(point, self.bb, self.domain, self.n_owned)

    def leer_mics(self, fun):
        """Presión compleja en los dos micrófonos (suma MPI: solo el proceso dueño de la celda aporta)."""
        fun.x.scatter_forward()
        return tubo.evaluar_mics(fun, ((self.pt_mic1, self.cell_mic1), (self.pt_mic2, self.cell_mic2)), self.comm)

    def rhs_sens(self, key, rel, w_, b_, y, c_nom, rho_e, K_e, nominal):
        """rhs = db - dA x (linealizado, cambio exacto de coeficientes). y[k] = A_k x."""
        par2 = dict(nominal); par2[key] = nominal[key] * (1 + rel)
        dc = self.coefs(par2, w_, rho_e, K_e) - c_nom
        r_ = b_.duplicate(); r_.set(0.0)
        for dc_k, y_k in zip(dc, y):
            if dc_k != 0: r_.axpy(-complex(dc_k), y_k)
        if key == 'rho0': r_.axpy(rel, b_)
        return r_

    def barrido(self, freq, rho_e_arr, K_e_arr, etiqueta, nominal, incert, sens=False):
        """Barrido de frecuencias con un fluido dado (por volumen total). Devuelve (p1, p2, dRc)."""
        wh, dwh = self.wh, self.dwh
        nF = len(freq)
        p1a = np.zeros(nF, complex); p2a = np.zeros(nF, complex)
        dRc = {k: np.zeros(nF, complex) for k in incert}
        t_ini = time.time()
        for i, f in enumerate(freq):
            w_ = 2 * np.pi * f
            b = self.ensamblar(nominal, w_, rho_e_arr[i], K_e_arr[i])
            ksp = self.ksp()
            ksp.solve(b, wh.x.petsc_vec); wh.x.scatter_forward()
            if ksp.getConvergedReason() < 0:
                log(f"ADVERTENCIA: KSP no convergió en f = {f:.1f} Hz (razón {ksp.getConvergedReason()})")
            p1, p2 = self.leer_mics(wh); p1a[i], p2a[i] = p1, p2
            if sens:
                c_nom = self.coefs(nominal, w_, rho_e_arr[i], K_e_arr[i])
                y = []
                for m_ in self.mats:
                    y_k = wh.x.petsc_vec.duplicate(); m_.mult(wh.x.petsc_vec, y_k); y.append(y_k)
                R0 = reflexion(p1, p2, f, self.geo)[1]
                for key, rel in incert.items():
                    r_ = self.rhs_sens(key, rel, w_, b, y, c_nom, rho_e_arr[i], K_e_arr[i], nominal)
                    ksp.solve(r_, dwh.x.petsc_vec); d1, d2 = self.leer_mics(dwh)
                    dRc[key][i] = reflexion(p1 + d1, p2 + d2, f, self.geo)[1] - R0
                    r_.destroy()
                for y_k in y: y_k.destroy()
            b.destroy()
            if self.comm.rank == 0 and (i == 0 or (i + 1) % 20 == 0):
                el = time.time() - t_ini
                print(f"[{etiqueta}] [{i+1}/{nF}] f = {f:7.1f} Hz | {el/60:5.1f} min", flush=True)
        return p1a, p2a, dRc


# ===================== F1: CONTROLES DE ENERGÍA =====================
def control_energia(cfg, geo, sis, rho_poro, phi_mat):
    """F1: el mismo sistema con un fluido sin pérdidas y con columnas de aire, en 3 frecuencias: A debe ser ~0."""
    nF = len(cfg.freq)
    alpha_inf_ctrl = max(1.0, float(np.real(rho_poro[-1]) / rho0))
    for texto, rho_c, K_c, aire in (('Control SIN PÉRDIDAS (fluido real: rho = alpha_inf rho0, K = gamma P0)', alpha_inf_ctrl * rho0 / phi_mat * np.ones(nF), bc.AIRE['gamma'] * bc.AIRE['P_0'] / phi_mat * np.ones(nF), False),
                                    ('Control columnas de AIRE', None, None, True)):
        Ac = []
        for i_ in sorted(set([0, nF // 2, nF - 1])):
            w_ = 2 * np.pi * cfg.freq[i_]
            b_c = sis.ensamblar(nominal, w_, (rho_c[i_] if rho_c is not None else rho0 + 0j), (K_c[i_] if K_c is not None else 1.0 + 0j), aire)
            sis.ksp().solve(b_c, sis.wh.x.petsc_vec); sis.wh.x.scatter_forward(); b_c.destroy()
            q1, q2 = sis.leer_mics(sis.wh)
            Ac.append(1 - abs(reflexion(q1, q2, cfg.freq[i_], geo)[1])**2)
        log("[F1] " + texto + " (A debe ser ~0, ~1e-10 o menos):", np.array2string(np.asarray(Ac), precision=2))


# ===================== F2: FEM capa1d vs TMM (impedancia_capa_rigida de biot_coeficientes) [FASE2] =====================
def validacion_capa1d(cfg, geo, fluido, phi_mat, R_m, A_m):
    """F2: en capa1d, FEM contra la matriz de transferencia 1D con el mismo fluido equivalente (verifica el ensamblaje)."""
    par_t = dict(**bc.AIRE, phi=phi_mat, fluido_poros=fluido)
    R_t = np.array([bc.R_de_Z(bc.impedancia_capa_rigida(2 * np.pi * f_, par_t, geo.h_col), rho0, c0) for f_ in cfg.freq])
    A_t = 1 - np.abs(R_t)**2
    log(f"[F2] max |A_FEM - A_TMM| = {np.max(np.abs(A_m - A_t)):.3e}   max |R_FEM - R_TMM| = {np.max(np.abs(R_m - R_t)):.3e}   "
        "(OJO: verifica el ensamblaje, no la física: FEM y TMM comparten el mismo fluido equivalente)")


# ===================== F3: elástica vs rígida vs sin películas (resultado científico principal) [FASE2] =====================
def comparar_cierres(cfg, geo, sis, phi_mat, A_m):
    """F3: absorción con película elástica, rígida y sin películas (misma figura). Devuelve {caso: A(f)} o {} si no aplica."""
    casos_F3 = {}
    if cfg.comparar_cierres and cfg.motor == 'celda' and cfg.morf != 'cerrada':
        for nombre, cie in (('película rígida', 'rigido'), ('sin películas', 'abierto')):
            fl_c = pe.crear_fluido(cfg.morf, 'celda', cfg.pelicula, pel=cfg.pel, f=cfg.freq, N=cfg.nmodos, termico=cfg.termico, escala=cfg.escala, factor_malla=cfg.malla_celda,
                                   celda=cfg.mat['celda'], phi=phi_mat, directorio=cfg.dir_cache, verbose=(sis.comm.rank == 0), cierre=cie)
            rp, Kp_ = fl_c(2 * np.pi * cfg.freq)
            a1, a2, _ = sis.barrido(cfg.freq, rp / phi_mat, Kp_ / phi_mat, nombre, nominal, incert)
            casos_F3[nombre] = absorcion(reflexion(a1, a2, cfg.freq, geo)[1])
        casos_F3['película elástica'] = A_m
        dif = casos_F3['película elástica'] - casos_F3['película rígida']
        dif2 = casos_F3['película elástica'] - casos_F3['sin películas']
        log(f"[F3] max |A_elástica - A_rígida| = {np.max(np.abs(dif)):.3f} (a {cfg.freq[np.argmax(np.abs(dif))]:.0f} Hz); max |A_elástica - A_sin| = {np.max(np.abs(dif2)):.3f}")
    elif cfg.comparar_cierres:
        log("[F3] omitida: requiere PERMEO_MOTOR=celda y morfología distinta de 'cerrada'.")
    return casos_F3


# ===================== F4: PASIVIDAD y E: Re H > 0 =====================
def pasividad(cfg, A_m, rho_poro):
    """F4: 0 <= A <= 1; E: Re(j w rho) > 0. Imprime las dos líneas y devuelve el estado de F4."""
    pas_ok = bool(np.nanmin(A_m) >= -1e-9 and np.nanmax(A_m) <= 1 + 1e-9)
    log(f"[F4] pasividad 0 <= alpha <= 1: {'PASS' if pas_ok else 'FAIL'} (A min = {np.nanmin(A_m):.3e}, A max = {np.nanmax(A_m):.6f})")
    ReH = (1j * 2 * np.pi * cfg.freq * rho_poro).real
    log(f"[E] Re H = Re(j w rho) > 0 en toda la banda: {'PASS' if ReH.min() > 0 else 'FAIL'} (min = {ReH.min():.3e} Pa.s/m^2)")
    return pas_ok


# ===================== CSV Y GRÁFICOS (solo rango 0) =====================
def escribir_resultados(cfg, geo, comm, phi_mat, p_mic1_arr, p_mic2_arr, H12, R_m, A_m, rho_poro, C_eq, rho_g, K_g, dRc, casos_F3, pas_ok):
    """CSV de resultados (con sensibilidades, casos F3 e impedancias Z_s, Z_c, k_c) y de parámetros. Devuelve las bandas ±1σ de |R| y A (o None)."""
    datos = {'f [Hz]': cfg.freq}                    # nombres con unidad (regresion/COLUMNAS.md), como en tarea_1 a tarea_4
    for nombre, arr, u in (('p_mic1', p_mic1_arr, 'Pa'), ('p_mic2', p_mic2_arr, 'Pa'), ('H12', H12, '-'), ('R', R_m, '-')):
        datos[f'{nombre}_Re [{u}]'] = arr.real
        datos[f'{nombre}_Im [{u}]'] = arr.imag
        datos[f'{nombre}_abs [{u}]'] = np.abs(arr)
    datos['A [-]'] = A_m
    # [FASE2] columnas del fluido equivalente (por poro)
    datos['rho_eq_Re [kg/m^3]'] = rho_poro.real; datos['rho_eq_Im [kg/m^3]'] = rho_poro.imag
    datos['C_eq_Re [1/Pa]'] = C_eq.real; datos['C_eq_Im [1/Pa]'] = C_eq.imag
    banda_R = banda_A = None
    if cfg.calcular_errores:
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
        log("ADVERTENCIA: la banda ±1σ es de PRIMER ORDEN y solo recoge constantes del aire (rho0, P0, gamma); no recoge la incertidumbre de la película ni de la celda.")
    for nombre, arr in casos_F3.items():
        datos[f'A_{nombre.replace(" ", "_")} [-]'] = arr
    # Impedancias (regresion/COLUMNAS.md, como en tarea_1 a tarea_4). Z_s en el plano x_front con los rho0, c0 nominales con que se calcula R.
    # Z_c y k_c del fluido equivalente POR VOLUMEN TOTAL (rho_g = rho_poro/phi, K_g = K_poro/phi: lo que usa la forma débil; las columnas
    # rho_eq_*, C_eq_* son por poro): Z_c = sqrt(rho_g K_g) = sqrt(rho_poro K_poro)/phi (rama principal, Re Z_c > 0) y k_c = w rho_g / Z_c
    # (= w sqrt(rho_g/K_g) = w sqrt(rho_poro C_eq) con la rama consistente con Z_c; no depende de phi). Decisión del usuario (opción b):
    # con C_eq < 0 (dead_end y mixta cerca de 900 Hz, pendiente T5) las dos raíces principales quedan en ramas opuestas; así el par
    # cumple Z_c k_c = w rho_g y, en las corridas de regresión, Re Z_c > 0 e Im k_c <= 0 en todas las filas.
    Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)
    datos['Zs_Re [Pa.s/m]'] = Zs.real; datos['Zs_Im [Pa.s/m]'] = Zs.imag
    datos['zs_Re [-]'] = (Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (Zs / (rho0 * c0)).imag
    Zc = np.sqrt(rho_g * K_g); kc = 2 * np.pi * cfg.freq * rho_g / Zc
    datos['Zc_Re [Pa.s/m]'] = Zc.real; datos['Zc_Im [Pa.s/m]'] = Zc.imag
    datos['kc_Re [1/m]'] = kc.real; datos['kc_Im [1/m]'] = kc.imag

    pd.DataFrame(datos).to_csv(f'resultados_tarea5{cfg.suf_csv}.csv', index=False, float_format='%.10e', encoding='utf-8')
    parametros = {'h_tube [m]': geo.h_tube, 'L_air1 [m]': geo.L_air1, 'L_air2 [m]': geo.L_air2, 'N_cols [-]': geo.N_cols,
                  'w_col [m]': geo.w_col, 'd_col [m]': geo.d_col, 'h_col [m]': geo.h_col, 'gap_x [m]': geo.gap_x,
                  'sep_mic [m]': geo.sep_mic, 'dist_mic1 [m]': geo.dist_mic1, 'v_n [m/s]': v_n,
                  'meshsize_air [m]': geo.meshsize_air, 'meshsize_solid [m]': geo.meshsize_solid, 'procesos_MPI [-]': comm.size,
                  'material': cfg.material, 'modelo': f'permeo-elastico ({cfg.morf}, {cfg.motor})', 'geometria': cfg.geometria, 'c0 [m/s]': c0,
                  'PERMEO_MORF': cfg.morf, 'PERMEO_MOTOR': cfg.motor, 'BASE_POROSA': cfg.base_porosa, 'PELICULA': cfg.pelicula,
                  'E_pelicula [Pa]': cfg.pel.E, 'nu_pelicula [-]': cfg.pel.nu, 'rho_p [kg/m^3]': cfg.pel.rho_p, 't_pelicula [m]': cfg.pel.t, 'T_pelicula [N/m]': cfg.pel.T,
                  'PERMEO_ESCALA [-]': cfg.escala, 'TERMICO': cfg.termico, 'NMODOS [-]': cfg.nmodos, 'phi_material [-] (SUPUESTO si no es de la celda)': phi_mat,
                  'F4_pasividad': 'PASS' if pas_ok else 'FAIL'}
    if cfg.pel.eta_p:                                                   # solo con pérdida: con eta_p = 0 el CSV de parámetros es el de siempre
        parametros['eta_p_pelicula [-]'] = cfg.pel.eta_p
    if cfg.aniso != 'iso':                                              # solo con x: con iso el CSV de parámetros es el de siempre
        parametros['PERMEO_ANISO'] = cfg.aniso
    for k_, v_ in nominal.items():
        parametros[f'{k_} (nominal) [{UNIDAD_NOMINAL[k_]}]'] = v_
    for k_inc, v_inc in incert.items():
        parametros[f'incert_rel_{k_inc} [-]'] = v_inc
    pd.DataFrame({'parametro': list(parametros.keys()), 'valor': list(parametros.values())}).to_csv(
        f'parametros_tarea5{cfg.suf_csv}.csv', index=False, encoding='utf-8')
    print(f'CSV guardados: resultados_tarea5{cfg.suf_csv}.csv ({len(cfg.freq)} filas, {len(datos)} columnas) y parametros_tarea5{cfg.suf_csv}.csv')
    return banda_R, banda_A


def figuras(cfg, R_m, A_m, banda_R, banda_A, casos_F3):
    """Figuras de |R|, A, A en escala log y comparación de cierres (F3); resumen final; plt.show() salvo NO_SHOW."""
    plt.figure(figsize=(10, 5))
    plt.plot(cfg.freq, np.abs(R_m), "r-", lw=2, label="Reflexión simulada ($|R|$)")
    if banda_R is not None:
        plt.fill_between(cfg.freq, banda_R[0], banda_R[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (primer orden, solo aire)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12); plt.ylabel(r"Coeficiente de Reflexión ($|R|$)", fontsize=12)
    plt.title(f"Módulo de Reflexión - Columnas ({cfg.material}, {cfg.morf})", fontsize=14)
    plt.grid(True, alpha=0.3); plt.xlim(cfg.freq[0], cfg.freq[-1]); plt.ylim(0, 1.05); plt.legend()
    plt.savefig(f"tarea5_reflexion_columnas{cfg.suf}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.plot(cfg.freq, A_m, "b-", lw=2, label=r"Absorción simulada ($\alpha$)")
    if banda_A is not None:
        plt.fill_between(cfg.freq, banda_A[0], banda_A[1], color="gray", alpha=0.3, linewidth=0, label="Banda ±1σ (primer orden, solo aire)")
    plt.xlabel("Frecuencia [Hz]", fontsize=12); plt.ylabel(r"Coeficiente de absorción ($\alpha$)", fontsize=12)
    plt.title(f"Coeficiente de Absorción - Columnas ({cfg.material}, {cfg.morf})", fontsize=14)
    plt.grid(True, alpha=0.3); plt.xlim(cfg.freq[0], cfg.freq[-1]); plt.ylim(0, max(1.3 * np.nanmax(A_m), 1e-9)); plt.legend()
    plt.savefig(f"tarea5_absorcion_columnas{cfg.suf}.png", dpi=150, bbox_inches="tight")

    plt.figure(figsize=(10, 5))
    plt.semilogy(cfg.freq, np.maximum(A_m, 1e-16), "b-", lw=2, label=r"$A = 1-|R|^2$")
    plt.semilogy(cfg.freq, np.maximum(1 - np.abs(R_m), 1e-16), "r--", lw=1.5, label=r"$1-|R|$")
    plt.xlabel("Frecuencia [Hz]", fontsize=12); plt.ylabel("Magnitud (escala log)", fontsize=12)
    plt.title(f"Absorción y 1-|R| en escala logarítmica ({cfg.material}, {cfg.morf})", fontsize=14)
    plt.grid(True, alpha=0.3, which="both"); plt.xlim(cfg.freq[0], cfg.freq[-1]); plt.legend()
    plt.savefig(f"tarea5_absorcion_log{cfg.suf}.png", dpi=150, bbox_inches="tight")

    if casos_F3:                                         # [FASE2] F3: tres casos en la misma figura
        fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True, gridspec_kw={'height_ratios': [3, 1.3]})
        for nombre, st in (('película elástica', 'b-'), ('película rígida', 'g--'), ('sin películas', 'r:')):
            ax[0].plot(cfg.freq, casos_F3[nombre], st, lw=2, label=nombre)
        ax[0].set_ylabel(r"Absorción $\alpha$"); ax[0].set_ylim(0, 1.05); ax[0].grid(True, alpha=0.3); ax[0].legend()
        ax[0].set_title(f"F3: efecto de la película ({cfg.material}, {cfg.morf}, {cfg.pelicula}, E={cfg.pel.E:.2g} Pa)")
        ax[1].plot(cfg.freq, casos_F3['película elástica'] - casos_F3['película rígida'], 'b-', label='elástica - rígida')
        ax[1].plot(cfg.freq, casos_F3['película elástica'] - casos_F3['sin películas'], 'r--', label='elástica - sin películas')
        ax[1].axhline(0, color='k', lw=0.5); ax[1].set_xlabel("Frecuencia [Hz]"); ax[1].set_ylabel(r"$\Delta\alpha$"); ax[1].grid(True, alpha=0.3); ax[1].legend()
        fig.savefig(f"tarea5_comparacion_cierres{cfg.suf}.png", dpi=150, bbox_inches="tight")
    print(f"Resumen: A min = {np.nanmin(A_m):.3e}, A max = {np.nanmax(A_m):.3e}, |R| medio = {np.nanmean(np.abs(R_m)):.6f}")
    if cfg.mostrar:
        plt.show()


# ===================== CORRIDA =====================
def main():
    """Una corrida completa: configuración, fluido equivalente, malla, barrido, validaciones F1-F5 y salidas (mismo orden que antes)."""
    cfg = leer_config()
    geo = geometria(cfg)

    # ===================== FLUIDO EQUIVALENTE [FASE2] =====================
    fluido = pe.crear_fluido(cfg.morf, cfg.motor, cfg.pelicula, pel=cfg.pel, f=cfg.freq, N=cfg.nmodos, base=cfg.base_porosa, termico=cfg.termico, escala=cfg.escala,
                             factor_malla=cfg.malla_celda, celda=cfg.mat['celda'], phi=cfg.phi,
                             directorio=cfg.dir_cache, verbose=(rank == 0))
    phi_mat = fluido.phi
    rho_poro, K_poro = fluido(2 * np.pi * cfg.freq)                 # por poro (convención de Allard)
    rho_g, K_g = rho_poro / phi_mat, K_poro / phi_mat           # por volumen total (lo que usa la forma débil de tarea3_materiales.py)
    C_eq = 1.0 / K_poro                                         # compresibilidad por poro [1/Pa]
    log(f"[FASE2] fluido equivalente: morfología={cfg.morf}, motor={cfg.motor}, película={cfg.pelicula} (E={cfg.pel.E:.3g} Pa, t={cfg.pel.t*1e6:.0f} um, T={cfg.pel.T:g} N/m"
        + (f", eta_p={cfg.pel.eta_p:g}" if cfg.pel.eta_p else '') + "), "
        f"térmico={cfg.termico}, phi_material={phi_mat:.3f} [SUPUESTO si no es la de la celda]")
    avisos_validez(cfg, geo)
    construir_malla(geo, comm)
    sis = SistemaTubo(cfg, geo, comm)
    log("Iniciando barrido permeo-elástico (fluido equivalente, una factorización por frecuencia, sensibilidades por reutilización)...")
    t_inicio = time.time()
    p_mic1_arr, p_mic2_arr, dRc = sis.barrido(cfg.freq, rho_g, K_g, 'principal', nominal, incert, sens=cfg.calcular_errores)

    if cfg.informe_tiempos:
        log(f"Tiempo del barrido: {(time.time()-t_inicio)/60:.1f} min")
    H12, R_m = reflexion(p_mic1_arr, p_mic2_arr, cfg.freq, geo)
    A_m = absorcion(R_m)

    if cfg.control_energia:
        control_energia(cfg, geo, sis, rho_poro, phi_mat)

    if cfg.geometria == 'capa1d':
        validacion_capa1d(cfg, geo, fluido, phi_mat, R_m, A_m)
    casos_F3 = comparar_cierres(cfg, geo, sis, phi_mat, A_m)
    pas_ok = pasividad(cfg, A_m, rho_poro)

    # CSV y gráficos (solo rango 0)
    if comm.rank == 0:
        banda_R, banda_A = escribir_resultados(cfg, geo, comm, phi_mat, p_mic1_arr, p_mic2_arr, H12, R_m, A_m, rho_poro, C_eq, rho_g, K_g, dRc, casos_F3, pas_ok)
        figuras(cfg, R_m, A_m, banda_R, banda_A, casos_F3)


if __name__ == '__main__':
    main()
