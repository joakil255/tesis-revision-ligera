#!/bin/bash
# Etapa 2: dos corridas nuevas (A, B) de los scripts cubiertos que ya escriben CSV, en serie, sin cambios.
# Reanudable: si una corrida ya terminó con código 0 se salta; si quedó a medias (reinicio del contenedor),
# se borra SOLO su carpeta de trabajo (regresion/trabajo/..., ignorada por git) y se repite.
cd "$(dirname "$0")/.." || exit 1
correr() {  # $1 = script, $2 = etiqueta, resto = variables
  local s=$1 et=$2; shift 2
  local t=$(dirname $s) n=$(basename $s .py)
  local log=regresion/logs/$et/${t}__${n}.log
  if [ -f "$log" ] && grep -q "^# codigo_salida: 0" "$log"; then echo "$s $et: ya completa, se salta"; return; fi
  if [ -f "$log" ]; then mv "$log" "$log.incompleto"; fi
  rm -rf "regresion/trabajo/$t/$n/$et"
  python3 regresion/correr.py $s $et "$@"
}
for ET in etapa2_A etapa2_B; do
  correr tarea_3/tarea3_rapido.py $ET
  correr tarea_3/tarea3_materiales.py $ET
  correr tarea_3/tarea3_vidrio.py $ET
  correr tarea_4/Tarea_4.py $ET
  correr tarea_4/tarea3_biot.py $ET
  correr tarea_5/Tarea_5.py $ET NOVAL=1 FREQ_RANGO=200,320,13 PERMEO_CACHE=NUEVO
  correr tarea_3/tarea3_err.py $ET
  correr tarea_3/tarea3_diagnostico.py $ET
done
echo FIN_ETAPA
