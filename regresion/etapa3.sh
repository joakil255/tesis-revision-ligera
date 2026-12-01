#!/bin/bash
# Etapa 3: corre los scripts modificados (etiqueta etapa3) y una segunda vez tarea_1/2/Tarea_3 (etapa3_B, piso de ruido, D2).
# Reanudable igual que etapa2.sh.
cd "$(dirname "$0")/.." || exit 1
correr() {
  local s=$1 et=$2; shift 2
  local t=$(dirname $s) n=$(basename $s .py)
  local log=regresion/logs/$et/${t}__${n}.log
  if [ -f "$log" ] && grep -q "^# codigo_salida: 0" "$log"; then echo "$s $et: ya completa, se salta"; return; fi
  if [ -f "$log" ]; then mv "$log" "$log.incompleto"; fi
  rm -rf "regresion/trabajo/$t/$n/$et"
  python3 regresion/correr.py $s $et "$@"
}
correr tarea_1/tarea_1.py etapa3
correr tarea_3/tarea3_rapido.py etapa3
correr tarea_3/tarea3_materiales.py etapa3
correr tarea_3/tarea3_vidrio.py etapa3
correr tarea_4/Tarea_4.py etapa3
correr tarea_4/tarea3_biot.py etapa3
correr tarea_2/tarea_2.py etapa3
correr tarea_3/Tarea_3.py etapa3
correr tarea_3/tarea3_err.py etapa3
correr tarea_3/tarea3_diagnostico.py etapa3
correr tarea_1/tarea_1.py etapa3_B
correr tarea_2/tarea_2.py etapa3_B
correr tarea_3/Tarea_3.py etapa3_B
echo FIN_ETAPA
