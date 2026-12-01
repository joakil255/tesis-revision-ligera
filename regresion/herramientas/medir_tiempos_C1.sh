#!/bin/bash
# Mide el tiempo de C1 (caché fija) alternando dos versiones de tarea_5 tomadas de git. Uso:
#   bash regresion/herramientas/medir_tiempos_C1.sh <dir_salida> [ref_antes=origin/main] [ref_despues=HEAD] [repeticiones=2]
# Cada versión se extrae completa (tarea_5/*.py) a <dir_salida>/<antes|despues>/ y corre con una copia de las tablas congeladas de C1.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=$1; A=${2:-origin/main}; B=${3:-HEAD}; N=${4:-2}
E=${PYTHON_FX:-/tmp/claude-0/mm/envs/fx_desde_yml/bin/python}; R=$PWD/regresion/referencias_tarea5/C1/cache_tablas
mkdir -p "$D/antes" "$D/despues"
for f in $(git ls-tree --name-only "$B" tarea_5/ | grep '\.py$'); do git show "$A:$f" > "$D/antes/$(basename $f)" 2>/dev/null; git show "$B:$f" > "$D/despues/$(basename $f)"; done
for rep in $(seq 1 $N); do for ver in antes despues; do
  d="$D/corrida_${ver}_$rep"; rm -rf "${d:?}"; mkdir -p "$d/trabajo"; cp -r "$R" "$d/cache"
  t0=$(date +%s.%N); (cd "$d/trabajo" && PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg NO_SHOW=1 PERMEO_CACHE="$d/cache" $E "$D/$ver/Tarea_5.py" > ../log.txt 2>&1); rc=$?
  t1=$(date +%s.%N); echo "$ver rep$rep rc=$rc tiempo_s=$(echo "$t1 - $t0" | bc)"
done; done
