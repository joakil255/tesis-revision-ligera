#!/bin/bash
# Corrección de lame (P9/P11): efecto en tarea3_materiales.py con un material elástico (EPDM), que la referencia de regresión no cubre
# (su material por defecto es granular). Corre dos copias con MATERIAL = 'EPDM': la del commit indicado (antes de la corrección) y la
# del árbol de trabajo (corregida). Las copias van a regresion/trabajo/ (ignorado por git); tarea_3/ no se modifica.
# Uso: [LOGS=<carpeta>] bash regresion/diagnostico_p9/correr_materiales_epdm.sh [commit_antes]   (por defecto 0bb9528)
cd "$(dirname "$0")/../.." || exit 1
P=${PYTHON_FX:-/tmp/claude-0/mm/envs/fx_desde_yml/bin/python}
ANTES=${1:-0bb9528}
T=regresion/trabajo/diagnostico_p9/materiales_epdm
L=${LOGS:-regresion/logs/correccion_lame}      # carpeta de logs (LOGS=... para no pisar los de la corrección de lame)
mkdir -p $L
for v in antes despues; do
  rm -rf $T/$v; mkdir -p $T/$v
  if [ $v = antes ]; then git show $ANTES:tarea_3/tarea3_materiales.py > $T/$v/tarea3_materiales_epdm.py
  else cp tarea_3/tarea3_materiales.py $T/$v/tarea3_materiales_epdm.py; fi
  grep -q "^MATERIAL = 'esferas_vidrio_0.5mm'$" $T/$v/tarea3_materiales_epdm.py || { echo "no encuentro la línea MATERIAL"; exit 1; }
  sed -i "s/^MATERIAL = 'esferas_vidrio_0.5mm'$/MATERIAL = 'EPDM'/" $T/$v/tarea3_materiales_epdm.py
  echo "# $v: $(grep -c 'lm_, mu_ = lame(' $T/$v/tarea3_materiales_epdm.py) líneas 'lm_, mu_ = lame(' / $(grep -c 'mu_, lm_ = lame(' $T/$v/tarea3_materiales_epdm.py) 'mu_, lm_ = lame('" > $L/materiales_epdm_$v.log
  (cd $T/$v && MPLBACKEND=Agg NO_SHOW=1 PYTHONDONTWRITEBYTECODE=1 $P tarea3_materiales_epdm.py >> ../../../../../$L/materiales_epdm_$v.log 2>&1)
  echo "# codigo_salida: $?" >> $L/materiales_epdm_$v.log
done
$P -B - "$T" <<'PY' | tee $L/materiales_epdm_comparacion.log
import sys, glob, numpy as np, pandas as pd
T = sys.argv[1]
a, d = (pd.read_csv(glob.glob(f'{T}/{v}/resultados_tarea3_EPDM*.csv')[0]) for v in ('antes', 'despues'))
assert np.array_equal(a['f [Hz]'], d['f [Hz]'])
R = lambda x: x['R_Re [-]'].to_numpy() + 1j * x['R_Im [-]'].to_numpy()
i = int(np.argmax(np.abs(R(d) - R(a))))
print(f'tarea3_materiales.py, MATERIAL = EPDM, {len(a)} frecuencias: antes (lambda y mu intercambiados) vs después (corregido)')
print(f'  máx |R_despues - R_antes| = {np.abs(R(d) - R(a)).max():.3e} (f = {a["f [Hz]"][i]:g} Hz)')
print(f'  máx |A_despues - A_antes| = {np.abs(d["A [-]"] - a["A [-]"]).max():.3e}')
print(f'  A antes:   mín {a["A [-]"].min():.3e}, máx {a["A [-]"].max():.3e}')
print(f'  A después: mín {d["A [-]"].min():.3e}, máx {d["A [-]"].max():.3e}')
PY
