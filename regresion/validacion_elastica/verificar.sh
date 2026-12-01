#!/usr/bin/env bash
# Validación elástica permanente (regresion/validacion_elastica/INFORME.md). ~45 s con 4 núcleos.
#   1. prueba_referencia_losa.py   la referencia analítica cumple sus límites (sin FEM)
#   2. prueba_ley_constitutiva.py  candidata C: lame(), su conexión con la forma y sigma en 5 scripts, con control negativo (sin FEM)
#   3. verificar_fem_corto.py      A y B con 10 frecuencias (losa EPDM, losa con lambda<->mu, 3 columnas EPDM)
# Uso:  bash regresion/validacion_elastica/verificar.sh [carpeta nueva para las corridas FEM]
# Intérprete: $PYTHON_FX (por defecto el entorno de las referencias). Código de salida 0 solo si las tres pasan.
PYTHON_FX="${PYTHON_FX:-/tmp/claude-0/mm/envs/fx_desde_yml/bin/python}"
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fallos=0
for prueba in prueba_referencia_losa.py prueba_ley_constitutiva.py verificar_fem_corto.py; do
    echo "=== $prueba"
    if [ "$prueba" = verificar_fem_corto.py ] && [ -n "$1" ]; then
        "$PYTHON_FX" "$AQUI/$prueba" "$1" || fallos=$((fallos + 1))
    else
        "$PYTHON_FX" "$AQUI/$prueba" || fallos=$((fallos + 1))
    fi
done
if [ "$fallos" -eq 0 ]; then echo "VALIDACIÓN ELÁSTICA: PASA (3/3)"; else echo "VALIDACIÓN ELÁSTICA: FALLA ($fallos de 3)"; fi
exit "$fallos"
