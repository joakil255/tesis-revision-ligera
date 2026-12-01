"""Barrido del factor de pérdidas eta_s de las columnas de EPDM con tarea_3/tarea3_rapido.py.

Para cada eta_s de ETAS se copia tarea3_rapido.py a regresion/trabajo/diagnostico_eta_s/eta_<v>/ cambiando SOLO la línea
`eta_s = 0.12 ...` (se comprueba que el reemplazo ocurre exactamente una vez y que el resto del texto es idéntico) y se corre ahí,
con la misma malla de 100 frecuencias (100-1000 Hz). No modifica nada en tarea_3/.
Después junta |R| y A de cada corrida en regresion/diagnostico_eta_s/barrido_eta_s.csv y calcula, por eta_s:
  max |R(eta) - R(0.12)| (complejo), max ||R|(eta) - |R|(0.12)|, max |A(eta) - A(0.12)|  -> resumen_eta_s.csv
Controles:
  - eta_s = 0: A ~ 0 en las 100 frecuencias (sistema sin pérdidas; el propio script imprime además su control de 3 frecuencias).
  - eta_s = 0.12 contra la referencia de tarea3_rapido y eta_s = 2000 contra la de tarea3_err (regresion/referencias/tarea_3/).
Uso:  <python del entorno> regresion/diagnostico_eta_s/barrido_eta_s.py [--solo-analisis]
"""
import hashlib
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(RAIZ, 'tarea_3', 'tarea3_rapido.py')
SALIDA = os.path.dirname(os.path.abspath(__file__))
TRABAJO = os.path.join(RAIZ, 'regresion', 'trabajo', 'diagnostico_eta_s')
LOGS = os.path.join(RAIZ, 'regresion', 'logs', 'diagnostico_eta_s')
ETAS = [0.0, 0.05, 0.12, 0.3, 0.5, 2000.0]
LINEA = 'eta_s = 0.12          # factor de pérdidas (tan delta). Rango físico típico del EPDM: 0.1 - 0.5\n'
REFS = {0.12: 'tarea3_rapido', 2000.0: 'tarea3_err'}
PY = sys.executable


def etiqueta(eta):
    return f"eta_{eta:g}"


def correr(eta):
    with open(SCRIPT, encoding='utf-8') as fh:
        fuente = fh.read()
    assert fuente.count(LINEA) == 1, "la línea de eta_s no aparece exactamente una vez en tarea3_rapido.py"
    nuevo = fuente.replace(LINEA, f"eta_s = {eta!r}          # [diagnostico_eta_s] valor del barrido\n")
    d = os.path.join(TRABAJO, etiqueta(eta))
    os.makedirs(d, exist_ok=True)
    ruta = os.path.join(d, 'tarea3_rapido_eta.py')
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write(nuevo)
    dif = [i for i, (a, b) in enumerate(zip(fuente.splitlines(), nuevo.splitlines())) if a != b]
    assert len(dif) == 1 and len(fuente.splitlines()) == len(nuevo.splitlines()), dif
    env = dict(os.environ, MPLBACKEND='Agg', NO_SHOW='1', PYTHONDONTWRITEBYTECODE='1')
    os.makedirs(LOGS, exist_ok=True)
    t0 = time.time()
    with open(os.path.join(LOGS, f'{etiqueta(eta)}.log'), 'w', encoding='utf-8') as lg:
        lg.write(f"# tarea3_rapido.py md5 {hashlib.md5(fuente.encode()).hexdigest()}; línea {dif[0] + 1} -> eta_s = {eta!r}\n")
        lg.flush()
        rc = subprocess.call([PY, ruta], cwd=d, env=env, stdout=lg, stderr=subprocess.STDOUT)
        lg.write(f"# código de salida {rc}; {time.time() - t0:.0f} s\n")
    print(f"eta_s = {eta:g}: código {rc}, {time.time() - t0:.0f} s", flush=True)
    assert rc == 0


def leer(eta):
    df = pd.read_csv(os.path.join(TRABAJO, etiqueta(eta), 'resultados_tarea3.csv'))
    return df['f [Hz]'].to_numpy(), df['R_Re [-]'].to_numpy() + 1j * df['R_Im [-]'].to_numpy(), df['A [-]'].to_numpy()


def analizar():
    f0, R0, A0 = leer(0.12)
    tabla = {'f [Hz]': f0}
    filas = []
    for eta in ETAS:
        f, R, A = leer(eta)
        assert np.array_equal(f, f0), "las frecuencias no coinciden"
        tabla[f'R_abs(eta_s={eta:g}) [-]'] = np.abs(R)
        tabla[f'A(eta_s={eta:g}) [-]'] = A
        i = int(np.argmax(np.abs(R - R0)))
        j = int(np.argmax(np.abs(A - A0)))
        filas.append({'eta_s [-]': eta, 'max |R - R(0.12)| [-]': np.abs(R - R0).max(), 'f del max R [Hz]': f[i],
                      'max ||R| - |R|(0.12)| [-]': np.abs(np.abs(R) - np.abs(R0)).max(),
                      'max |A - A(0.12)| [-]': np.abs(A - A0).max(), 'f del max A [Hz]': f[j],
                      'A min [-]': A.min(), 'A max [-]': A.max(), 'A medio [-]': A.mean(), 'f de A max [Hz]': f[int(np.argmax(A))]})
    pd.DataFrame(tabla).to_csv(os.path.join(SALIDA, 'barrido_eta_s.csv'), index=False, float_format='%.10e')
    res = pd.DataFrame(filas)
    res.to_csv(os.path.join(SALIDA, 'resumen_eta_s.csv'), index=False, float_format='%.6e')
    pd.set_option('display.width', 250)
    print(res.to_string(index=False))
    # control eta_s = 0
    _, _, Ac = leer(0.0)
    print(f"\n[control eta_s = 0] max |A| en las 100 frecuencias = {np.abs(Ac).max():.3e} -> {'PASA' if np.abs(Ac).max() < 1e-8 else 'FALLA'} (umbral 1e-8)")
    with open(os.path.join(LOGS, 'eta_0.log'), encoding='utf-8') as fh:
        print('[control del script]', [l.strip() for l in fh if l.startswith('Control eta_s = 0')])
    # contra las referencias
    for eta, nombre in REFS.items():
        ref = pd.read_csv(os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3', nombre, 'resultados_tarea3.csv'))
        Rr = ref['R_Re [-]'].to_numpy() + 1j * ref['R_Im [-]'].to_numpy()
        _, R, A = leer(eta)
        print(f"[referencia] eta_s = {eta:g} vs {nombre}: max |dR| = {np.abs(R - Rr).max():.2e}, max |dA| = {np.abs(A - ref['A [-]'].to_numpy()).max():.2e}")
    figura(tabla)


def figura(tabla):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    f = tabla['f [Hz]']
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for eta in ETAS:
        ax[0].plot(f, tabla[f'R_abs(eta_s={eta:g}) [-]'], label=f'eta_s = {eta:g}')
        ax[1].plot(f, tabla[f'A(eta_s={eta:g}) [-]'], label=f'eta_s = {eta:g}')
    ax[0].set_ylabel('|R| [-]'); ax[1].set_ylabel('A [-]')
    for a in ax:
        a.set_xlabel('f [Hz]'); a.grid(alpha=0.3); a.legend(fontsize=8)
    fig.suptitle('tarea3_rapido.py: barrido de eta_s (EPDM, 3 columnas)')
    fig.tight_layout()
    fig.savefig(os.path.join(SALIDA, 'barrido_eta_s.png'), dpi=120)


if __name__ == '__main__':
    if '--solo-analisis' not in sys.argv:
        for eta in ETAS:
            correr(eta)
    analizar()
