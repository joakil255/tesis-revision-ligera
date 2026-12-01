"""Código común del tubo de impedancia (ISO 10534-2) para tarea_3, tarea_4 y tarea_5.

Cada script lo importa añadiendo la raíz del repo a sys.path (no se instala nada):

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from comun import tubo

Solo contiene código que antes estaba repetido y que se comprobó idéntico o equivalente (ver regresion/INVENTARIO_TUBO.md).
Las funciones puras (log, reflexion, absorcion, bandas) necesitan solo numpy; las que tocan dolfinx o PETSc los importan
dentro de la función, para que este módulo se pueda importar sin ellos. No cambia ningún resultado numérico ni ningún nombre
de columna de los CSV.
"""
import numpy as np


# ===================== Funciones puras (sin dolfinx) =====================
def log(*a):
    """Imprime solo en el rango 0 de MPI.COMM_WORLD (con flush)."""
    from mpi4py import MPI
    if MPI.COMM_WORLD.rank == 0:
        print(*a, flush=True)


def reflexion(p1, p2, f, c0, sep_mic, x_1):
    """Procesamiento ISO 10534-2 de dos micrófonos: devuelve (H12, R), con R referida al plano x_front.
    f puede ser escalar o arreglo (mismas operaciones, en el mismo orden); c0, sep_mic y x_1 los pone cada script."""
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * f / c0
        H12 = p2 / (p1 + 1e-15)
        R = (H12 - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H12) * np.exp(2j * k_ * x_1)
        return H12, R


def absorcion(R):
    """A = 1 - |R|^2."""
    return 1 - np.abs(R)**2


def bandas(mask, freq):
    """Texto con las bandas de frecuencia (tramos consecutivos de freq) donde mask es verdadera, o 'ninguna'."""
    if not mask.any(): return 'ninguna'
    idx = np.where(mask)[0]; cortes = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    return '; '.join(f'{freq[c[0]]:.0f}-{freq[c[-1]]:.0f} Hz' for c in cortes)


# ===================== Funciones con dolfinx (se importa dentro de la función) =====================
def localizar(point, bb, domain, n_owned):
    """Celda propia (índice local < n_owned, para no contar dos veces con MPI) que contiene a `point`: arreglo de 0 o 1 elemento."""
    from dolfinx import geometry
    cands = geometry.compute_collisions_points(bb, point)
    cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
    cells = np.asarray([c for c in cells if c < n_owned], dtype=np.int32)
    return cells[:1]


def evaluar_mics(fun, pts_celdas, comm):
    """Valor complejo de `fun` en cada (punto, celda) de pts_celdas (dos micrófonos). Suma MPI: solo el proceso dueño de la celda
    aporta. No hace scatter_forward: cada script lo hace antes, sobre su propio vector."""
    from mpi4py import MPI
    out = []
    for pt, cell in pts_celdas:
        val = 0j
        if len(cell) > 0:
            val = complex(np.asarray(fun.eval(pt, cell)).reshape(-1)[0])
        out.append(comm.allreduce(val, op=MPI.SUM))
    return out[0], out[1]


def crear_ksp_mumps(comm, A):
    """KSP de solo factorización (PREONLY + LU con MUMPS) sobre la matriz A; las opciones de PETSc se leen con setFromOptions.
    Cada script guarda el KSP que devuelve (uno solo para todo el barrido: el análisis simbólico se hace una vez)."""
    from petsc4py import PETSc
    k_ = PETSc.KSP().create(comm)
    k_.setOperators(A)
    k_.setType(PETSc.KSP.Type.PREONLY)
    k_.getPC().setType(PETSc.PC.Type.LU)
    k_.getPC().setFactorSolverType("mumps")
    k_.setFromOptions()
    return k_


def configurar_mumps():
    """Memoria extra de trabajo para MUMPS (mat_mumps_icntl_14 = 100). Llamarla antes de la primera factorización."""
    from petsc4py import PETSc
    PETSc.Options()["mat_mumps_icntl_14"] = 100
