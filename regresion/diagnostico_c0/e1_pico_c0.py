"""Pico de dA_por_c0(+1sigma) a 881.8 Hz en tarea_3/tarea3_rapido.py: ¿derivada mal calculada o linealización fuera de validez?

Ejecuta, sin modificarlo, el texto de tarea3_rapido.py hasta justo antes del barrido (línea "nF = len(freq)"): malla, formas,
ensamblar_sistema, resolver, leer_mics, sens_rhs, calc_R_1, incert. No corre el barrido ni escribe nada en tarea_3/ (la malla
.msh se escribe en regresion/trabajo/diagnostico_c0/). Para cada frecuencia compara, para c0:
  script     dR = calc_R_1(p1 + d1, p2 + d2) - R0, con (d1, d2) = sensibilidad linealizada de p a +1 sigma (lo que hace el script)
  lineal     dR = (dR/dH) dH, con dH = (d2 p1 - p2 d1) / p1^2: la misma sensibilidad de p, pero R también linealizado
  completo   dR = R(c0 (1 + sigma)) - R0, volviendo a resolver (lo que hace tarea3_diagnostico con diferencias finitas)
y para A:  dA script = (1 - |R0 + dR_script|^2) - A0 (lo que hace el script);  dA(R0+dR_lin) = (1 - |R0 + dR_lineal|^2) - A0
(R lineal pero A evaluado con el término |dR|^2);  dA 1er orden = -2 Re(conj(R0) dR_lineal);  dA completo = A(c0 (1 + sigma)) - A0;
y lo mismo con un paso de 1e-6 (dividido por el paso: comprueba que la derivada dp/dc0 del script es correcta).
Además barre |p_mic1| en 870–895 Hz con c0 nominal y c0 (1 + sigma) para ubicar la resonancia y su corrimiento.
Uso: python e1_pico_c0.py        (con el Python del entorno de las referencias, desde cualquier carpeta)
"""
import os
import sys
import time

import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(RAIZ, 'tarea_3', 'tarea3_rapido.py')
MARCA = '\nnF = len(freq)\n'
TRABAJO = os.path.join(RAIZ, 'regresion', 'trabajo', 'diagnostico_c0', 'e1')

t0 = time.time()
with open(SCRIPT, encoding='utf-8') as fh:
    fuente = fh.read()
prefijo = fuente[:fuente.index(MARCA)]
os.makedirs(TRABAJO, exist_ok=True)
os.chdir(TRABAJO)
ns = {'__name__': 'rapido_prefijo', '__file__': SCRIPT}
exec(compile(prefijo, SCRIPT, 'exec'), ns)
import hashlib  # noqa: E402
print(f'# tarea3_rapido.py md5 {hashlib.md5(fuente.encode()).hexdigest()}; carga {time.time() - t0:.0f} s')

nominal, incert, freq = ns['nominal'], ns['incert'], ns['freq']
wh, dwh = ns['wh'], ns['dwh']
sep, x1, c0 = ns['sep_mic'], ns['x_1'], ns['c0']
sig = incert['c0']


def resolver(par, f):
    w = 2 * np.pi * f
    b = ns['ensamblar_sistema'](par, w)
    ksp = ns['nuevo_ksp']()
    ns['resolver'](ksp, b, wh.x.petsc_vec)
    p1, p2 = ns['leer_mics'](wh)
    return w, b, ksp, p1, p2


def dR_dH(H, f):
    k = 2 * np.pi * f / c0                       # procesamiento con c0 nominal, como el script
    e, ei = np.exp(1j * k * sep), np.exp(-1j * k * sep)
    return (e - ei) / (e - H) ** 2 * np.exp(2j * k * x1)


def dA(R0, dR):
    return (1 - abs(R0 + dR) ** 2) - (1 - abs(R0) ** 2)


def analizar(f):
    w, b, ksp, p1, p2 = resolver(nominal, f)
    R0 = ns['calc_R_1'](p1, p2, f)
    wh.x.scatter_forward()
    y = tuple(ns['vec_forma'](fm) for fm in (ns['f_ymu'], ns['f_ylam'], ns['f_yMs'], ns['f_yMf'], ns['f_yC2']))
    out = {'f': f, 'p1': p1, 'p2': p2, 'R0': R0}
    for paso in (sig, 1e-6):
        r = ns['sens_rhs']('c0', paso, w, b, y)
        ns['resolver'](ksp, r, dwh.x.petsc_vec)
        d1, d2 = ns['leer_mics'](dwh)
        r.destroy()
        dH = (d2 * p1 - p2 * d1) / p1 ** 2
        out[paso] = {'d1': d1, 'd2': d2, 'script': ns['calc_R_1'](p1 + d1, p2 + d2, f) - R0,
                     'lineal': dR_dH(p2 / p1, f) * dH}
    for v in y:
        v.destroy()
    b.destroy()
    for paso in (sig, 1e-6):
        par = dict(nominal); par['c0'] = c0 * (1 + paso)
        _, b2, _, q1, q2 = resolver(par, f)
        out[paso]['completo'] = ns['calc_R_1'](q1, q2, f) - R0
        out[paso]['q1'] = q1
        b2.destroy()
    return out


print(f'\nsigma(c0) = {sig} (relativo).  |d1|/|p1| = cambio relativo linealizado de p_mic1 a +1 sigma.')
print('  f [Hz]    |p1| [Pa]   |d1|/|p1|  |q1|/|p1| | |dR| script  |dR| lineal  |dR| completo | dA script   dA(R0+dR_lin)  dA 1er orden  dA completo '
      '| paso 1e-6: |dR_script - dR_completo|/|dR_completo|')
filas = []
for i in (84, 85, 86, 87, 88):
    o = analizar(freq[i])
    s, e = o[sig], o[1e-6]
    filas.append(o)
    print(f'{o["f"]:8.3f}   {abs(o["p1"]):.3e}   {abs(s["d1"]) / abs(o["p1"]):9.3e}  {abs(s["q1"]) / abs(o["p1"]):9.3e} | '
          f'{abs(s["script"]):10.3e}  {abs(s["lineal"]):10.3e}  {abs(s["completo"]):12.3e} | '
          f'{dA(o["R0"], s["script"]):+11.3e}  {dA(o["R0"], s["lineal"]):+12.3e}  {-2 * (np.conj(o["R0"]) * s["lineal"]).real:+12.3e}  '
          f'{dA(o["R0"], s["completo"]):+11.3e} | '
          f'{abs(e["script"] - e["completo"]) / abs(e["completo"]):.2e}')

o = filas[2]
s = o[sig]
print(f'\nA 881.8 Hz: d1/p1 = {s["d1"] / o["p1"]:.4f}, d2/p2 = {s["d2"] / o["p2"]:.4f}  '
      f'(si dp = alfa p, H = p2/p1 no cambia; con alfa cerca de -1, p + dp casi se anula y H(p + dp) es ruido)')
print(f'   |p1 + d1| / |p1| = {abs(o["p1"] + s["d1"]) / abs(o["p1"]):.3e},  |p2 + d2| / |p2| = {abs(o["p2"] + s["d2"]) / abs(o["p2"]):.3e}')
print(f'   R0 = {o["R0"]:.6f};  R script = {o["R0"] + s["script"]:.6f} (|R| = {abs(o["R0"] + s["script"]):.4f});  '
      f'R completo = {o["R0"] + s["completo"]:.6f} (|R| = {abs(o["R0"] + s["completo"]):.6f})')

print('\nResonancia: |p_mic1| en 870–895 Hz (paso 0.25 Hz), c0 nominal y c0 (1 + sigma)')
fs = np.arange(870.0, 895.001, 0.25)
for nombre, c in (('nominal', c0), ('+1 sigma', c0 * (1 + sig))):
    par = dict(nominal); par['c0'] = c
    a = np.array([abs(resolver(par, f)[3]) for f in fs])
    j = int(a.argmax())
    media = fs[a >= a.max() / np.sqrt(2)]
    print(f'  c0 {nombre:8s} = {c:.4f} m/s: máx |p1| = {a.max():.3e} Pa a {fs[j]:.2f} Hz; '
          f'ancho a -3 dB ≈ {media.max() - media.min() + 0.25:.2f} Hz ({media.min():.2f}–{media.max():.2f} Hz)')
print(f'  corrimiento esperado si f_res ∝ c0: {sig * 881.8:.2f} Hz')
print(f'# tiempo total {time.time() - t0:.0f} s')
