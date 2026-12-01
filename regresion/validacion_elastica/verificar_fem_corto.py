#!/usr/bin/env python3
"""Versión corta y permanente de las validaciones A y B (INFORME.md): 3 corridas de 10 frecuencias con la malla 1.0, ~35 s.

Casos (copias generadas de tarea3_rapido.py con generar_copia.py; el script del repo no se toca):
  losa_EPDM        A: |dR| <= TOL_DR y |dA| <= TOL_DA contra la solución analítica; B1, B2 <= TOL_B
  losa_EPDM_inter  CONTROL NEGATIVO (lambda<->mu): A y B2 DEBEN fallar (si no fallan, la prueba no sirve)
  col_EPDM         3 columnas de producción: B1, B2 <= TOL_B
Tolerancias (justificadas en INFORME.md, sec. 2; Etapa 3): TOL_DR = 1.22e-3 y TOL_DA = 1.16e-4 son el error medido con la
malla un nivel más gruesa (1.5); TOL_B = 1e-9 (identidad exacta en el sistema discreto). Con estas 10 frecuencias el valor
medido de |dR| es 1.158e-3 (5 % bajo la tolerancia; el cálculo es determinista) y el de |dA|, 3.9e-5.
Uso: $PYTHON_FX regresion/validacion_elastica/verificar_fem_corto.py [carpeta nueva]   (por defecto, una carpeta temporal)
Código de salida: 0 = todo como se espera; 1 = algo no.
"""
import os
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from generar_copia import generar
from comparar import metricas

TOL_DR, TOL_DA, TOL_B = 1.22e-3, 1.16e-4, 1e-9
CASOS = [('losa_EPDM', dict(geometria='losa', nombre_material='EPDM')),
         ('losa_EPDM_inter', dict(geometria='losa', nombre_material='EPDM', intercambiar=True)),
         ('col_EPDM', dict(geometria='columnas', nombre_material='EPDM'))]


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix='verif_elastica_')
    if os.path.exists(base) and os.listdir(base):
        raise SystemExit(f'ERROR: {base} no está vacía (se usa siempre una carpeta nueva)')
    print(f'carpeta de corridas: {base}')
    env = dict(os.environ, NOVAL='1', NO_SHOW='1', MPLBACKEND='Agg', FREQ_RANGO='100,1000,10')
    env.pop('MALLA_FACTOR', None); env.pop('NFREQ', None); env.pop('NOSUF', None)
    ok = True
    for nombre, opc in CASOS:
        d = os.path.join(base, nombre); generar(d, **opc)
        t0 = time.time()
        with open(os.path.join(d, 'corrida.log'), 'w') as fh:
            r = subprocess.run([sys.executable, 'copia.py'], cwd=d, env=env, stdout=fh, stderr=subprocess.STDOUT)
        if r.returncode != 0:
            print(f'FALLA {nombre}: la corrida terminó con código {r.returncode} (ver {d}/corrida.log)'); ok = False; continue
        m = metricas(d); t = time.time() - t0
        if nombre == 'losa_EPDM':
            pasa = m['max_dR'] <= TOL_DR and m['max_dA'] <= TOL_DA and m['B1'] <= TOL_B and m['B2'] <= TOL_B
            txt = f"|dR|={m['max_dR']:.3e} (<= {TOL_DR:.2e}) |dA|={m['max_dA']:.2e} (<= {TOL_DA:.2e}) B1={m['B1']:.1e} B2={m['B2']:.1e}"
        elif nombre == 'losa_EPDM_inter':
            pasa = m['max_dR'] > TOL_DR and m['max_dA'] > TOL_DA and m['B2'] > TOL_B   # el control debe FALLAR
            txt = f"control negativo: |dR|={m['max_dR']:.2e} |dA|={m['max_dA']:.2e} B2={m['B2']:.2e} (deben superar las tolerancias)"
        else:
            pasa = m['B1'] <= TOL_B and m['B2'] <= TOL_B
            txt = f"B1={m['B1']:.1e} B2={m['B2']:.1e} (<= {TOL_B:.0e})"
        print(f"{'OK   ' if pasa else 'FALLA'} {nombre:16s} {txt}  ({t:.0f} s)")
        ok &= pasa
    print('RESULTADO:', 'TODO COMO SE ESPERA' if ok else 'ALGO NO SALE COMO SE ESPERA')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
