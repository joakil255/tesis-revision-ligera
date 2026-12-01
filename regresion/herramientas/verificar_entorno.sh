#!/bin/bash
# Comprueba que el entorno es el de las referencias: versiones, PETSc complejo y hash de la lista explícita de paquetes.
# Uso: bash regresion/herramientas/verificar_entorno.sh [ruta_al_entorno]   (por defecto /tmp/claude-0/mm/envs/fx_desde_yml)
# Necesita micromamba en MM (por defecto /tmp/claude-0/mm/bin/micromamba).
cd "$(dirname "$0")/../.." || exit 1
E=${1:-/tmp/claude-0/mm/envs/fx_desde_yml}; MM=${MM:-/tmp/claude-0/mm/bin/micromamba}
$E/bin/python - <<'PY'
import sys, numpy, scipy, pandas, matplotlib, mpi4py, dolfinx, gmsh, petsc4py
from petsc4py import PETSc
import numpy as np
print("python", sys.version.split()[0]); print("dolfinx", dolfinx.__version__)
print("petsc", ".".join(map(str, PETSc.Sys.getVersion()))); print("petsc4py", petsc4py.__version__)
print("gmsh", gmsh.__version__); print("numpy", numpy.__version__); print("scipy", scipy.__version__)
print("pandas", pandas.__version__); print("matplotlib", matplotlib.__version__); print("mpi4py", mpi4py.__version__)
print("PETSc.ScalarType", np.dtype(PETSc.ScalarType))
PY
H_ACT=$(MAMBA_ROOT_PREFIX=${MAMBA_ROOT_PREFIX:-$(dirname $(dirname $E))/root} $MM env export -p $E --explicit --md5 | grep ^https | sort | sha256sum | cut -d' ' -f1)
H_REF=$(grep -o '[0-9a-f]\{64\}' regresion/entorno.txt)
echo "hash_entorno actual:      $H_ACT"; echo "hash_entorno referencias: $H_REF"
[ "$H_ACT" = "$H_REF" ] && echo "ENTORNO OK (igual al de las referencias)" || { echo "ENTORNO DISTINTO: las tolerancias de 1e-10 pueden no valer"; exit 1; }
