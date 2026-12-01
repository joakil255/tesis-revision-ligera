#!/bin/bash
# Etapa 1: corre en serie, sin cambios, los scripts cubiertos. Uso: bash regresion/etapa1.sh <etiqueta>
cd "$(dirname "$0")/.." || exit 1
ET=${1:-etapa1}
C="python3 regresion/correr.py"
$C tarea_4/test_biot_coeficientes.py $ET
$C tarea_1/tarea_1.py $ET
$C tarea_3/tarea3_rapido.py $ET
$C tarea_3/tarea3_materiales.py $ET
$C tarea_2/tarea_2.py $ET
$C tarea_3/Tarea_3.py $ET
$C tarea_3/tarea3_vidrio.py $ET
$C tarea_4/Tarea_4.py $ET
$C tarea_4/tarea3_biot.py $ET
$C tarea_5/Tarea_5.py $ET NOVAL=1 FREQ_RANGO=200,320,13 PERMEO_CACHE=NUEVO
$C tarea_3/tarea3_err.py $ET
$C tarea_3/tarea3_diagnostico.py $ET
echo FIN_ETAPA
