# Factor de pérdida de la película (Pelicula.eta_p): verificación (puerta P) y barrido de Tarea_5.py.
# Convención e^{+j w t}: E -> E (1 + j eta_p), D = D0 (1 + j eta_p). La pérdida entra solo por D (ver la cabecera de permeo_celda.py):
#   con T = 0 equivale exactamente a omega_n^2 -> omega_n^2 (1 + j eta_p) en Pi_m (modos en vacío reales, formas sin cambio);
#   con T > 0 se usa la matriz modal de flexión completa S_mn = int D0 N(phi_m, phi_n) (ModosNumericos.rigidez_flexion).
#
# Uso:  python permeo_perdida.py --test        puerta P (necesita dolfinx complejo; ~2 min)
#       python permeo_perdida.py --barrido     Tarea_5.py con PELICULA = jfm_pei, elastomero_20um y PERMEO_ETA_P = 0, 0.01, 0.05, 0.1, 0.3
#                                              (corridas en regresion/trabajo/factor_perdida/, tabla y figura en resultados_fase2/)
#       python permeo_perdida.py --resumen     solo la tabla y la figura, desde las corridas ya hechas
#       python permeo_perdida.py --zoom        lo mismo para jfm_pei en 200-320 Hz cada 2 Hz (FREQ_RANGO=200,320,61): resuelve el pico
#                                              (permeo_perdida_zoom.{csv,png}); --zoom --resumen solo rehace la tabla y la figura
#       python permeo_perdida.py --zoom-fino   jfm_pei en 258-266 Hz cada 0.25 Hz (FREQ_RANGO=258,266,33): el pico de eta_p = 0
#                                              (permeo_perdida_zoom_fino.{csv,png}); --zoom-fino --resumen ídem
import os
import sys
import time
import subprocess
from dataclasses import replace
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import permeo_modos_pelicula as pm
import permeo_analitico as pa

ETAS = [0.0, 0.01, 0.05, 0.1, 0.3]
PELICULAS_BARRIDO = ['jfm_pei', 'elastomero_20um']
ZOOM = dict(peliculas=['jfm_pei'], freq_rango='200,320,61', sufijo='_zoom', nombre='permeo_perdida_zoom')
ZOOM_FINO = dict(peliculas=['jfm_pei'], freq_rango='258,266,33', sufijo='_zoomfino', nombre='permeo_perdida_zoom_fino')
BASE = dict(peliculas=PELICULAS_BARRIDO, freq_rango=None, sufijo='', nombre='permeo_perdida_barrido')
RAIZ = os.path.dirname(AQUI)
TRABAJO = os.path.join(RAIZ, 'regresion', 'trabajo', 'factor_perdida')
LOGS = os.path.join(RAIZ, 'regresion', 'logs', 'factor_perdida')
SALIDA = os.path.join(AQUI, 'resultados_fase2')


def _fila(nombre, valor, ref, tol, ok, et):
    return (nombre, valor, ref, tol, bool(ok), et)


# ------------------------------------------------------------------ puerta P
def puerta_P(dirv='.'):
    import permeo_celda as pc
    import permeo_geometria as pg
    filas = []
    pei = pc.PEI
    # P1: Pelicula. eta_p = 0 -> exactamente lo de antes (real); signo de la parte disipativa de D/(j w)
    p0 = replace(pei)
    filas.append(_fila('P1 eta_p=0: D real e igual a E/(1-nu^2) t^3/12', f"{type(p0.D).__name__}", 'float', '', isinstance(p0.D, float) and p0.D == pei.E / (1 - pei.nu**2) * pei.t**3 / 12, '[VERIFICADO]'))
    p1 = replace(pei, eta_p=0.1)
    w = 2 * np.pi * 250.0
    term = p1.D / (1j * w)
    filas.append(_fila('P1 Re[D/(j w)] = D0 eta_p/w > 0 (e^{+jwt})', f"{term.real:.3e}", f"{p1.D0 * 0.1 / w:.3e}", '1e-14', term.real > 0 and abs(term.real / (p1.D0 * 0.1 / w) - 1) < 1e-14, '[VERIFICADO]'))
    # P2: celda JFM conectada: identidad de energía con la disipación de la película, Dp >= 0, Re H > 0
    inf = pg.jfm_tubos_coaxiales(ruta_msh=f'{dirv}/p2.msh')
    fs = np.array([50.0, 200.0, 241.0, 260.0, 277.0, 300.0, 600.0])
    c0 = pc.CeldaPermeo(inf, pei, verbose=False)
    s0 = c0.resolver(fs, N=5)
    for eta in (0.01, 0.1, 0.3):
        c = pc.CeldaPermeo(inf, replace(pei, eta_p=eta), verbose=False)
        s = c.resolver(fs, N=5)
        filas.append(_fila(f'P2 identidad de energía (JFM, N=5, eta_p={eta:g}) max', f"{s['err_energia'].max():.1e}", '0', '1e-8', s['err_energia'].max() < 1e-8, '[VERIFICADO]'))
        filas.append(_fila(f'P2 Dp >= 0 e Im Dp = 0 (eta_p={eta:g})', f"{s['Dp'].real.min():.2e}", '>=0', '1e-12 rel', s['Dp'].real.min() >= 0 and np.abs(s['Dp'].imag).max() <= 1e-12 * np.abs(s['Dp']).max(), '[VERIFICADO]'))
        # Re conj(K) = V + Dp: la potencia disipada es la viscosa más la de la película (If, Ip y E son imaginarias)
        bal = np.abs(s['K'].real - (s['V'].real + s['Dp'].real)) / np.abs(s['K'])
        filas.append(_fila(f'P2 Re K = Re V + Dp (eta_p={eta:g}) max rel', f"{bal.max():.1e}", '0', '1e-8', bal.max() < 1e-8, '[VERIFICADO]'))
        H = 1.0 / s['K']
        filas.append(_fila(f'P2 Re H > 0 (eta_p={eta:g})', f"{H.real.min():.2e}", '>0', '', H.real.min() > 0, '[VERIFICADO]'))
        filas.append(_fila(f'P2 [info] Re H(eta)/Re H(0) en f_g=277 Hz (eta_p={eta:g})', f"{(H.real / (1 / s0['K']).real)[4]:.3f}", '', '', True, '[VERIFICADO]'))
    # P3: modos numéricos (T=0) frente al disco: rigidez de flexión modal = diag(m_s omega_n^2 Gamma); con T>0 la celda conserva la energía
    num = pm.modos_numericos(pei, 17e-3, 5, nel=300)
    Sb = num.rigidez_flexion
    ref = pei.m_s * num.omega**2 * num.Gamma_p
    e_d = np.max(np.abs(np.diag(Sb) / ref - 1)); e_o = np.max(np.abs(Sb - np.diag(np.diag(Sb)))) / ref.max()
    filas.append(_fila('P3 S (flexión) T=0 = diag(m_s w_n^2 Gamma_p): diagonal / fuera', f"{e_d:.1e}/{e_o:.1e}", '0', '1e-6', e_d < 1e-6 and e_o < 1e-6, '[VERIFICADO]'))
    mm = pm.Pelicula(E=2.0e9, nu=0.36, rho_p=800.0, t=50e-6, T=1.0)            # mm_pe [MM2020]
    nT = pm.modos_numericos(mm, 17e-3, 5, nel=300)
    ev = np.linalg.eigvalsh(nT.rigidez_flexion)
    filas.append(_fila('P3 T=1 N/m: S simétrica y >= 0 (mín autovalor/máx)', f"{ev.min() / ev.max():.1e}", '>=0', '-1e-12', ev.min() >= -1e-12 * ev.max(), '[VERIFICADO]'))
    cT = pc.CeldaPermeo(inf, replace(mm, eta_p=0.1), verbose=False)
    sT = cT.resolver(fs, N=5)
    filas.append(_fila('P3 identidad de energía con T=1 N/m (eta_p=0.1) max', f"{sT['err_energia'].max():.1e}", '0', '1e-8', sT['err_energia'].max() < 1e-8 and sT['Dp'].real.min() >= 0, '[VERIFICADO]'))
    # P4: celda contra analítico a eta_p pequeño: poro cerrado con disco, 1-10 Hz, contra B2 (K' = j w R^4 l/(192 D), D complejo)
    R, l = 17e-3, 20e-3
    infc = pg.cerrada_disco(R, l, ruta_msh=f'{dirv}/p4.msh')
    f = np.array([1.0, 2.0, 5.0, 10.0])
    Kc0 = pc.CeldaPermeo(infc, pei, verbose=False).resolver(f, N=8)['K']
    for eta in (0.01, 0.05):
        pe_ = replace(pei, eta_p=eta)
        Kc = pc.CeldaPermeo(infc, pe_, verbose=False).resolver(f, N=8)['K']
        Ka = pa.K_poro_cerrado_disco(2 * np.pi * f, R, l, pe_)
        err = np.abs(np.abs(Kc) / np.abs(Ka) - 1)
        filas.append(_fila(f"P4 |K'| celda vs B2 (eta_p={eta:g}, 1-10 Hz) max rel", f"{err.max():.2e}", '0', '2e-2', err.max() < 2e-2, '[PAPER]'))
        dfase = np.angle(Kc / Kc0)
        e_f = np.max(np.abs(dfase + np.arctan(eta)))
        filas.append(_fila(f"P4 cambio de fase de K' celda vs -atan(eta_p) (eta_p={eta:g}) [rad]", f"{e_f:.1e}", f"{-np.arctan(eta):.4f}", '1e-3 rad', e_f < 1e-3, '[VERIFICADO]'))
        rat = np.max(np.abs((Kc / Kc0) * (1 + 1j * eta) - 1))
        filas.append(_fila(f"P4 K'(eta)/K'(0) celda vs 1/(1+j eta_p) (eta_p={eta:g}) max", f"{rat:.1e}", '0', '1e-3', rat < 1e-3, '[VERIFICADO]'))
    # P5: analítico con D complejo: suma modal (16 modos) vs Bessel complejo [WM2022 Ec. 58]
    pe5 = replace(pei, eta_p=0.05)
    om1 = pm.modos_disco_analitico(pei, R, 1)[0][0]
    ws = om1 * np.array([0.1, 0.3, 0.6, 0.9, 1.0, 1.3, 2.0, 5.0])
    Gm = pa.G_dead_end_modal(ws, pe5, R, l, 16)
    Gb = pa.G_dead_end_bessel(ws, pe5, R, l)
    e5 = np.max(np.abs(Gm / Gb - 1))
    filas.append(_fila('P5 G suma modal (16) vs Bessel con D complejo (eta_p=0.05)', f"{e5:.2e}", '0', '1e-5', e5 < 1e-5, '[VERIFICADO]'))
    C = pa.compresibilidad_dead_end(ws, 0.5, Gb, pe5.D)
    filas.append(_fila('P5 Im C <= 0 (dead-end con pérdida, e^{+jwt}: compresibilidad disipativa)', f"{C.imag.max():.2e}", '<=0', '', C.imag.max() <= 0, '[VERIFICADO]'))
    # P6: capa de 5 cm con fluido de la celda (motor celda, conectada): 0 <= alpha <= 1 y el pico de absorción crece con eta_p
    import permeo_efectivo as pe
    fq = np.linspace(150.0, 450.0, 31)
    pico = []
    for eta in (0.0, 0.05, 0.3):
        fl = pe.crear_fluido('conectada', 'celda', 'jfm_pei', pel=replace(pei, eta_p=eta), f=fq, N=8, directorio=dirv, verbose=False)
        a = pe.absorcion_capa(fl, fq, 0.05, fl.phi)
        filas.append(_fila(f'P6 capa 5 cm: 0 <= alpha <= 1 (eta_p={eta:g})', f"[{a.min():.3f},{a.max():.3f}]", '[0,1]', '1e-9', a.min() > -1e-9 and a.max() < 1 + 1e-9, '[VERIFICADO]'))
        pico.append(a.max())
    # INFORMATIVO (decisión del usuario, 2026-11-11): el pico de la resonancia de la película BAJA con eta_p (se amortigua y se
    # ensancha; con 31 frecuencias aquí está submuestreado). En Tarea_5 (--zoom, 2 Hz): 0.886, 0.792, 0.368, 0.226, 0.098 para
    # eta_p = 0, 0.01, 0.05, 0.1, 0.3; resuelto con --zoom-fino (0.25 Hz): 0.972 (eta_p = 0) y 0.806 (0.01).
    # Lo que se exige es 0 <= alpha <= 1 (arriba) y Dp >= 0 (P2).
    filas.append(_fila('P6 [info] pico de alpha para eta_p = 0, 0.05, 0.3', ', '.join(f"{x:.3f}" for x in pico), '', '', True, '[VERIFICADO]'))
    return filas


def imprimir(filas, titulo):
    print(f"| {titulo:<70} | {'valor':>17} | {'ref':>10} | {'tol':>9} | res  | etiqueta     |")
    for f in filas:
        print(f"| {f[0]:<70} | {f[1]:>17} | {f[2]:>10} | {f[3]:>9} | {'PASS' if f[4] else 'FAIL':<4} | {f[5]:<12} |")


# ------------------------------------------------------------------ barrido de Tarea_5.py
def _carpeta(pel, eta, sufijo=''):
    return os.path.join(TRABAJO, f"{pel}_eta{eta:g}{sufijo}")


def correr_barrido(paralelo=2, py=sys.executable, cfg=BASE):
    """Corre Tarea_5.py (configuración por defecto: columnas, 100 frecuencias 100-1000 Hz, conectada, celda; NOVAL=1) para cada película y eta_p.
    cfg['freq_rango'] (FREQ_RANGO) cambia solo las frecuencias. Cada película tiene su caché de tablas de celda (compartida entre sus eta_p:
    la clave incluye eta_p si es != 0)."""
    os.makedirs(LOGS, exist_ok=True)
    suf = cfg['sufijo']
    pendientes = [(p, e) for p in cfg['peliculas'] for e in ETAS if not os.path.exists(os.path.join(_carpeta(p, e, suf), 'FIN'))]
    activos = []
    while pendientes or activos:
        while pendientes and len(activos) < paralelo:
            p, e = pendientes.pop(0)
            d = _carpeta(p, e, suf)
            os.makedirs(d, exist_ok=True)
            cache = os.path.join(TRABAJO, f'cache_{p}{suf}')
            os.makedirs(cache, exist_ok=True)
            env = dict(os.environ, PELICULA=p, PERMEO_ETA_P=f"{e:g}", NOVAL='1', NO_SHOW='1', MPLBACKEND='Agg', PERMEO_CACHE=cache,
                       PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS=str(max(1, (os.cpu_count() or 2) // paralelo)))
            if cfg['freq_rango']:
                env['FREQ_RANGO'] = cfg['freq_rango']
            lg = open(os.path.join(LOGS, f"{p}_eta{e:g}{suf}.log"), 'w', encoding='utf-8')
            t0 = time.time()
            pr = subprocess.Popen([py, os.path.join(AQUI, 'Tarea_5.py')], cwd=d, env=env, stdout=lg, stderr=subprocess.STDOUT)
            activos.append((pr, lg, p, e, d, t0))
            print(f"[barrido] inicia {p} eta_p={e:g}", flush=True)
        time.sleep(5)
        for x in list(activos):
            pr, lg, p, e, d, t0 = x
            if pr.poll() is not None:
                lg.write(f"\n# código de salida {pr.returncode}; {time.time() - t0:.0f} s\n"); lg.close()
                if pr.returncode == 0:
                    open(os.path.join(d, 'FIN'), 'w').close()
                print(f"[barrido] {p} eta_p={e:g}: código {pr.returncode}, {time.time() - t0:.0f} s", flush=True)
                activos.remove(x)


def resumen(cfg=BASE):
    import pandas as pd
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    filas, curvas = [], {}
    suf, pels = cfg['sufijo'], cfg['peliculas']
    for p in pels:
        for e in ETAS:
            d = _carpeta(p, e, suf)
            df = pd.read_csv(os.path.join(d, 'resultados_tarea5_permeo_jfm_conectada.csv'))
            f, A = df['f [Hz]'].to_numpy(), df['A [-]'].to_numpy()
            R = df['R_abs [-]'].to_numpy()
            curvas[(p, e)] = (f, A)
            i = int(np.argmax(A))
            # semiancho: banda continua alrededor del pico con A >= A_max/2
            lo = i
            while lo > 0 and A[lo - 1] >= A[i] / 2: lo -= 1
            hi = i
            while hi < len(A) - 1 and A[hi + 1] >= A[i] / 2: hi += 1
            log = open(os.path.join(LOGS, f"{p}_eta{e:g}{suf}.log"), encoding='utf-8').read()
            f4 = 'PASS' if '[F4] pasividad 0 <= alpha <= 1: PASS' in log else 'FAIL'
            filas.append({'PELICULA': p, 'eta_p [-]': e, 'A_max [-]': A[i], 'f(A_max) [Hz]': f[i], f'A medio {f[0]:g}-{f[-1]:g} Hz [-]': A.mean(),
                          'ancho A >= A_max/2 [Hz]': f[hi] - f[lo], 'A min [-]': A.min(), '|R| min [-]': R.min(), 'F4 pasividad': f4})
    tab = pd.DataFrame(filas)
    for p in pels:
        m = tab['PELICULA'] == p
        A0 = tab.loc[m & (tab['eta_p [-]'] == 0.0), 'A_max [-]'].iloc[0]
        tab.loc[m, 'A_max/A_max(0) [-]'] = tab.loc[m, 'A_max [-]'] / A0
        for e in ETAS:
            dA = curvas[(p, e)][1] - curvas[(p, 0.0)][1]
            tab.loc[m & (tab['eta_p [-]'] == e), 'min A(eta)-A(0) [-]'] = dA.min()
            tab.loc[m & (tab['eta_p [-]'] == e), 'max A(eta)-A(0) [-]'] = dA.max()
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, cfg['nombre'] + '.csv')
    tab.to_csv(ruta, index=False, float_format='%.6e')
    pd.set_option('display.width', 250)
    print(tab.to_string(index=False))
    fig, ax = plt.subplots(1, len(pels), figsize=(6 * len(pels), 4.5), squeeze=False)
    ax = ax[0]
    for k, p in enumerate(pels):
        for e in ETAS:
            f, A = curvas[(p, e)]
            ax[k].plot(f, A, '.-' if suf else '-', ms=3, label=f'eta_p = {e:g}')
        ax[k].set_title(f'Tarea_5 (columnas, conectada, celda JFM): PELICULA={p}', fontsize=10)
        ax[k].set_xlabel('f [Hz]'); ax[k].set_ylabel('A [-]'); ax[k].grid(alpha=0.3); ax[k].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(SALIDA, cfg['nombre'] + '.png'), dpi=130)
    print(f"guardados: {ruta} y {cfg['nombre']}.png")


if __name__ == '__main__':
    if '--test' in sys.argv:
        d = os.environ.get('PERMEO_TMP', '.')
        t0 = time.time()
        fl = puerta_P(d)
        imprimir(fl, 'Puerta P (factor de pérdida de la película)')
        print(f"   ({time.time() - t0:.0f} s)")
        print("PUERTAS CON FAIL:", [x[0] for x in fl if not x[4]])
        sys.exit(0 if all(x[4] for x in fl) else 1)
    cfg = ZOOM_FINO if '--zoom-fino' in sys.argv else (ZOOM if '--zoom' in sys.argv else BASE)
    if '--resumen' in sys.argv:
        resumen(cfg)
    elif '--barrido' in sys.argv or '--zoom' in sys.argv or '--zoom-fino' in sys.argv:
        correr_barrido(cfg=cfg)
        resumen(cfg)
    else:
        print("python permeo_perdida.py --test | --barrido | --zoom | --zoom-fino | --resumen [--zoom | --zoom-fino]")
