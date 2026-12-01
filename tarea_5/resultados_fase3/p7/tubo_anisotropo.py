# P7, Diseño B: el tubo 3D de Tarea_5.py con la columna homogeneizada ANISÓTROPA (flujo solo en x, decisión D3: los canales apuntan en x,
# a lo largo de la onda) frente a la isótropa que usa hoy Tarea_5.py.
#
# Forma débil de Tarea_5.SistemaTubo: A(w) = Ka - (w/c0)^2 Ma + (rho0/rho_g) Kp - w^2 (rho0/K_g) Mp, con Kp = int_columna grad p . grad q.
# Anisótropa: densidad diag(rho_g, inf, inf) -> inversa diag(1/rho_g, 0, 0) -> Kp_x = int_columna dp/dx dq/dx. Solo cambia esa matriz
# (mats[2], 'KpP'); el resto de Tarea_5.py (fluido, malla, barrido, micrófonos, controles y salidas) se usa tal cual, sin editarlo.
#
# Implementación: se importa Tarea_5 (main protegido) y se instala una subclase de SistemaTubo que, después del __init__ original, reemplaza
# mats[2] por Kp_x. Las etiquetas de celda (no se guardan en SistemaTubo) se capturan envolviendo dolfinx.io.gmsh.read_from_msh.
# Con --forma iso no se reemplaza nada (comprobación: debe reproducir Tarea_5.py).
#
# Uso (desde la carpeta de la corrida, con las mismas variables de entorno que Tarea_5.py, p. ej. las de campana/M6/corrida.log l. 2):
#   cd p7/corridas/B_M6_x && PERMEO_ESCALA=0.1 PELICULA=elastomero_20um PERMEO_T=0.01 PERMEO_CACHE=$PWD/cache NO_SHOW=1 MPLBACKEND=Agg \
#       python ../../tubo_anisotropo.py --forma x
import os
import sys
import argparse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(AQUI, '..', '..')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--forma', choices=('iso', 'x'), required=True, help="iso: Tarea_5.py sin cambios; x: columna con flujo solo en x")
    args = ap.parse_args()
    sys.argv = sys.argv[:1]                     # Tarea_5 lee su configuración del entorno, no de argv
    import ufl
    from petsc4py import PETSc
    from dolfinx import fem
    from dolfinx.fem import petsc as fem_petsc
    import Tarea_5 as T5

    capturado = {}
    leer_orig = T5.gmshio.read_from_msh

    def leer_y_capturar(*a, **k):
        md = leer_orig(*a, **k)
        capturado['md'] = md
        return md
    T5.gmshio.read_from_msh = leer_y_capturar

    class SistemaTuboAniso(T5.SistemaTubo):
        def __init__(self, cfg, geo, comm):
            super().__init__(cfg, geo, comm)
            T5.gmshio.read_from_msh = leer_orig
            if args.forma == 'iso':
                T5.log("[P7 B] forma de la columna: ISÓTROPA (Tarea_5.py sin cambios)")
                return
            md = capturado['md']
            assert md.mesh is self.domain, "la malla capturada no es la del sistema"
            V = self.wh.function_space
            dx = ufl.Measure("dx", domain=self.domain, subdomain_data=md.cell_tags)
            p_t, q_t = ufl.TrialFunction(V), ufl.TestFunction(V)
            forma = ufl.inner(p_t.dx(0), q_t.dx(0)) * dx(T5.SOLID)
            K = fem_petsc.create_matrix(fem.form(forma))
            K.zeroEntries(); fem_petsc.assemble_matrix(K, fem.form(forma)); K.assemble()
            # el patrón de K está contenido en el de A (mismos pares de gdl de la columna), así que A no cambia de patrón
            viejo = self.mats[2]
            self.mats[2] = K
            n_iso, n_x = viejo.norm(PETSc.NormType.FROBENIUS), K.norm(PETSc.NormType.FROBENIUS)
            viejo.destroy()
            T5.log(f"[P7 B] forma de la columna: FLUJO SOLO EN x (rho0/rho_g) dp/dx dq/dx; ||Kp_iso||_F = {n_iso:.6e}, ||Kp_x||_F = {n_x:.6e}")

    T5.SistemaTubo = SistemaTuboAniso
    T5.main()


if __name__ == '__main__':
    main()
