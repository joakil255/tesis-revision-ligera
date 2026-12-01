#!/bin/bash
# Etapa 2 (refactorización de Tarea_5.py): verifica un paso. Uso: bash regresion/verificar_paso_t5.sh <paso> [completo]
#   siempre: py_compile + C1-C10, C12, C13 y C14 con caché fija (~7 min) contra regresion/referencias_tarea5/ (C12-C14: PERMEO_ANISO=x)
#   'completo': además C1v, C2v (caché vacía) y C11 (suite, ~70 min)
cd "$(dirname "$0")/.." || exit 1
P=${PYTHON_FX:-/tmp/claude-0/mm/envs/fx_desde_yml/bin/python}
PASO=$1
L=regresion/logs/refactor_t5/$PASO; mkdir -p $L
$P -m py_compile tarea_5/Tarea_5.py || { echo "py_compile FALLA"; exit 1; }
python3 regresion/casos_tarea5.py $PASO --cache-fija > $L/corridas_fija.log 2>&1
$P regresion/comparar_tarea5.py ref $PASO C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 C12 C13 C14 > $L/comparacion_fija.log 2>&1; rc=$?
if [ "$2" = "completo" ]; then
  python3 regresion/casos_tarea5.py $PASO C1v C2v C11 > $L/corridas_completo.log 2>&1
  $P regresion/comparar_tarea5.py ref $PASO C1v C2v C11 > $L/comparacion_completo.log 2>&1; rc2=$?
  [ $rc2 -ne 0 ] && rc=$rc2
  tail -5 $L/comparacion_completo.log
fi
tail -12 $L/comparacion_fija.log
echo "VERIFICACION_PASO $PASO rc=$rc"
exit $rc
