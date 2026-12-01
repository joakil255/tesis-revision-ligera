"""(0) ¿La diferencia de P9 depende del estado previo del programa o de los valores que barrido_sens fija? (bisección)

Cada variante corre en un proceso nuevo, después de cargar el modelo (sin el barrido principal de 100 frecuencias):
  fresco     forma con fem.Constant en sus valores INICIALES (fem.Constant(mu_s), fem.Constant(lmbda_s): orden correcto),
             ensamblada y resuelta a 100 Hz, sin llamar a barrido_sens
  destroy    A.destroy() (como al final del barrido principal) y luego barrido_sens(nominal) a 100 Hz
  solo1000   una resolución de la forma principal a 1000 Hz (la última del barrido) y luego barrido_sens a 100 Hz
  sens1000   una llamada previa a barrido_sens a 1000 Hz y luego barrido_sens a 100 Hz
  barrido10  10 resoluciones de la forma principal (100–181.8 Hz) y luego barrido_sens a 100 Hz
En todas se compara p_mic1 a 100 Hz contra la forma principal resuelta al principio (lo mismo que la "verificación" del script).
Con el barrido principal completo antes (el orden del script) el valor es el del log de referencia:
regresion/referencias/tarea_3/tarea3_diagnostico/corrida.log, "diferencia relativa = 6.62e-05".
Uso: python e0_estado.py <variante>   (variantes: fresco destroy solo1000 sens1000 barrido10; variante 'todas' las corre en serie)
"""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo as M  # noqa: E402

VARIANTES = ('fresco', 'destroy', 'solo1000', 'sens1000', 'barrido10')

var = sys.argv[1]
if var == 'todas':
    M.log_cabecera('e0_estado.py todas')
    for v in VARIANTES:
        r = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), v], capture_output=True, text=True)
        print('\n'.join(x for x in r.stdout.splitlines() if x.startswith(v)))
        if r.returncode:
            print(f'{v}: código {r.returncode}\n{r.stderr[-2000:]}')
    sys.exit(0)

ns = M.cargar('diagnostico', os.path.join(M.RAIZ, 'regresion', 'trabajo', 'diagnostico_p9', f'e0_{var}'))
freq = ns['freq']


def principal(f):
    o = M.resolver_en(ns, 'principal', f)
    return o['p1']


def sens(f):
    p1, _ = ns['barrido_sens'](ns['nominal'], np.array([int(np.argmin(np.abs(freq - f)))]))
    return p1[0]


ref = principal(freq[0])
if var == 'fresco':
    s = M.resolver_en(ns, 'sens', freq[0])['p1']        # constantes con sus valores iniciales, sin barrido_sens
else:
    if var == 'destroy':
        ns['A'].destroy()
    elif var == 'solo1000':
        principal(freq[-1])
    elif var == 'sens1000':
        sens(freq[-1])
    elif var == 'barrido10':
        for f in freq[:10]:
            principal(f)
    s = sens(freq[0])
print(f'{var:10s} p_mic1(100 Hz): |forma fem.Constant - forma principal| / |principal| = {abs(s - ref) / abs(ref):.2e}')
if var not in ('destroy',):
    print(f'{var:10s} forma principal a 100 Hz otra vez vs la primera: {abs(principal(freq[0]) - ref) / abs(ref):.2e}')
