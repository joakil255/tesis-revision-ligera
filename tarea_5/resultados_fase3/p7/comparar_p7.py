# P7: compara el canal resuelto (canal_resuelto.py) con la TMM de la capa homogeneizada, o con otra corrida resuelta.
#
# Lado homogeneizado: pe.crear_fluido('conectada', 'celda', ...) con la caché de celda COPIADA en la carpeta de la corrida (riesgo 6 de
# PLAN_P7.md: las tablas no son bit a bit; se usa una copia fija) y pe.absorcion_capa(fluido, f, N t0, phi): capa de espesor N t0 con fondo
# rígido. Las películas rígidas del control (iii) usan cierre='rigido' (decisión E4: crear_fluido lo admite sin editar permeo_*.py).
#
# Métricas (definidas antes de ver resultados):
#   - criterio 2 de PLAN_P7.md §4: max|A_res − A_hom| fuera de la banda del pico (= la banda del zoom de PLAN_P7.md §3.1, 'zoom' de CASOS);
#     pico = máximo de A en la banda del zoom (rejilla de 0.5 Hz, con refinamiento parabólico de 3 puntos): |Δf_pico|/f_pico y |ΔA_pico|.
#   - control (iii): error relativo max_f |A_res − A_TMM|/A_TMM (decisión del usuario, 2026-11-14); el absoluto se informa.
#   - control (i): --contra <csv de otra corrida>: max|ΔA| en las frecuencias comunes.
#
# Uso:
#   python comparar_p7.py --caso V0_N10 --corrida corridas/V0_N10
#   python comparar_p7.py --caso A4 --corrida corridas/A4 --contra corridas/A2/canal_A2_N5.csv
#   python comparar_p7.py --tubo <csv referencia> <csv otro> <json de salida>     (Diseño B, CSV de Tarea_5.py)
import os
import sys
import csv
import json
import argparse
import math
from dataclasses import replace
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(AQUI, '..', '..')))
sys.path.insert(0, AQUI)

CASOS_PICO = ('A2', 'A1')     # casos con criterio 2 (PLAN_P7.md §4)
F_GRUESA = np.linspace(100.0, 1000.0, 100)      # rejilla gruesa de PLAN_P7.md §3.1
MEDIO_ANCHO = 35.0           # [Hz] banda del pico = [f_g - 35, f_g + 35] (decisión del usuario, 2026-11-14)


def banda_pico(f, A):
    """Regla fijada antes de evaluar (decisión del usuario, 2026-11-14): f_g = máximo local de A_res en la rejilla gruesa (el de mayor A si
    hay varios); banda = [f_g - 35, f_g + 35] Hz redondeada hacia afuera a 0.5 Hz. (La banda del plan, 330–400 Hz en A2, tomada del
    tubo M6, dejaba el máximo del canal en el borde.)"""
    idx = np.array([int(np.argmin(np.abs(f - x))) for x in F_GRUESA if np.isclose(f, x, rtol=0, atol=1e-6).any()])
    a = A[idx]
    loc = [k for k in range(1, len(idx) - 1) if a[k] > a[k - 1] and a[k] > a[k + 1]]
    if not loc:
        return None, None
    k = max(loc, key=lambda k: a[k])
    fg = f[idx[k]]
    return fg, (math.floor((fg - MEDIO_ANCHO) * 2) / 2, math.ceil((fg + MEDIO_ANCHO) * 2) / 2)


def leer_csv(ruta):
    with open(ruta) as fh:
        filas = list(csv.DictReader(fh))
    f = np.array([float(r['f [Hz]']) for r in filas])
    A = np.array([float(r['A_res [-]']) for r in filas])
    o = np.argsort(f)
    return f[o], A[o]


def pico(f, A, banda):
    """(f_pico, A_pico) del máximo de A en la banda, con refinamiento parabólico sobre los 3 puntos vecinos."""
    sel = np.flatnonzero((f >= banda[0] - 1e-9) & (f <= banda[1] + 1e-9))
    i = sel[np.argmax(A[sel])]
    if 0 < i < len(f) - 1 and i - 1 in sel and i + 1 in sel:
        y0, y1, y2 = A[i - 1], A[i], A[i + 1]
        den = y0 - 2 * y1 + y2
        d = 0.5 * (y0 - y2) / den if den != 0 else 0.0
        h = f[i + 1] - f[i]
        return f[i] + d * h, y1 - 0.25 * (y0 - y2) * d, bool(sel[0] < i < sel[-1])
    return f[i], A[i], False


def tmm(caso, f, carpeta_cache):
    import canal_resuelto as cr
    import permeo_efectivo as pe
    cfg = cr.CASOS[caso]
    pel = replace(pe.PELICULAS[cfg['pelicula']], T=cfg['T'])
    cierre = None if cfg['cierre'] == 'pelicula' else cfg['cierre']
    fl = pe.crear_fluido('conectada', 'celda', cfg['pelicula'], pel=pel, f=f, N=cr.N_MODOS, termico='adiabatico', escala=cfg['escala'],
                         factor_malla=cfg['malla'], celda='jfm', directorio=carpeta_cache, verbose=False, cierre=cierre)
    return fl


def comparar_tubo(ruta_a, ruta_b, salida):
    """Diseño B: dos CSV de Tarea_5.py (a = referencia, p. ej. isótropa; b = la otra). max|Δ| en R_Re, R_Im y A en todas las f; criterio
    2/4 con la banda del pico por la misma regla (banda_pico sobre A de la referencia). Sin zoom: el pico se refina con la parábola de 3
    puntos sobre la rejilla de 100 f (paso 9.09 Hz)."""
    import pandas as pd

    def leer(ruta):          # 'x.csv+y.csv' = unión (rejilla de 100 f + zoom), ordenada y sin f repetidas
        d = pd.concat([pd.read_csv(r) for r in ruta.split('+')], ignore_index=True).sort_values('f [Hz]')
        return d.loc[~np.isclose(d['f [Hz]'].diff().fillna(1.0).to_numpy(), 0.0, rtol=0, atol=1e-6)].reset_index(drop=True)
    a, b = leer(ruta_a), leer(ruta_b)
    assert np.allclose(a['f [Hz]'], b['f [Hz]'], rtol=0, atol=1e-9), "las rejillas de frecuencia no coinciden"
    f = a['f [Hz]'].to_numpy()
    res = dict(a=ruta_a, b=ruta_b, n_f=int(len(f)))
    for c in ('R_Re [-]', 'R_Im [-]', 'A [-]'):
        d = np.abs(a[c].to_numpy() - b[c].to_numpy()); i = int(np.argmax(d))
        res[f"max_d_{c.split(' ')[0]}"] = float(d[i]); res[f"f_max_d_{c.split(' ')[0]}"] = float(f[i])
    Aa, Ab = a['A [-]'].to_numpy(), b['A [-]'].to_numpy()
    fg, banda = banda_pico(f, Aa)
    if banda:
        fuera = (f < banda[0] - 1e-9) | (f > banda[1] + 1e-9)
        d = np.abs(Ab - Aa); k = int(np.argmax(d * fuera))
        fa, pa_, _ = pico(f, Aa, banda); fb, pb, _ = pico(f, Ab, banda)
        res.update(f_g=float(fg), banda_pico=list(banda), max_abs_fuera=float(d[k]), f_max_abs_fuera=float(f[k]), f_pico_a=float(fa),
                   A_pico_a=float(pa_), f_pico_b=float(fb), A_pico_b=float(pb), df_pico_rel=float(abs(fb - fa) / fa), dA_pico=float(abs(pb - pa_)),
                   max_rel_fuera=float(np.max(d[fuera] / np.abs(Aa[fuera]))))
    print(f"[tubo] {ruta_b} frente a {ruta_a}: " + ", ".join(f"{k} = {v:.4g}" if isinstance(v, float) else f"{k} = {v}" for k, v in res.items()
                                                          if k not in ('a', 'b')))
    with open(salida, 'w') as fh:
        json.dump(res, fh, indent=1)


def main():
    if '--tubo' in sys.argv:
        i = sys.argv.index('--tubo')
        comparar_tubo(sys.argv[i + 1], sys.argv[i + 2], sys.argv[i + 3])
        return
    ap = argparse.ArgumentParser()
    ap.add_argument('--caso', required=True)
    ap.add_argument('--corrida', required=True, help='carpeta con canal_<caso>_N<N>.csv y cache/')
    ap.add_argument('--contra', help='CSV de otra corrida resuelta (control (i))')
    args = ap.parse_args()
    import canal_resuelto as cr
    cfg = cr.CASOS[args.caso]
    N = cfg['N']
    ruta = os.path.join(args.corrida, f"canal_{args.caso}_N{N}.csv")
    f, A = leer_csv(ruta)
    meta = json.load(open(os.path.join(args.corrida, f"meta_{args.caso}_N{N}.json")))
    res = dict(caso=args.caso, csv=ruta, n_f=int(len(f)), f_min=float(f[0]), f_max=float(f[-1]))
    if args.contra:
        f2, A2 = leer_csv(args.contra)
        comunes = np.array([x for x in f if np.isclose(f2, x, rtol=0, atol=1e-6).any()])
        a1 = np.array([A[np.argmin(abs(f - x))] for x in comunes])
        a2 = np.array([A2[np.argmin(abs(f2 - x))] for x in comunes])
        d = np.abs(a1 - a2)
        i = int(np.argmax(d))
        res.update(contra=args.contra, n_comunes=int(len(comunes)), max_dA=float(d[i]), f_max_dA=float(comunes[i]))
        salida = os.path.join(args.corrida, f"control_i_{args.caso}.json")
        print(f"[control (i)] {args.caso} frente a {args.contra}: {len(comunes)} f comunes, max|ΔA| = {d[i]:.3e} a {comunes[i]:g} Hz")
    else:
        cache = os.path.join(args.corrida, 'cache')
        fl = tmm(args.caso, f, cache)
        L = N * meta['t0']
        import permeo_efectivo as pe
        At = pe.absorcion_capa(fl, f, L, fl.phi)
        d = A - At
        rel = np.abs(d) / np.abs(At)
        i, j = int(np.argmax(np.abs(d))), int(np.argmax(rel))
        res.update(L=L, phi=float(fl.phi), max_abs=float(abs(d[i])), f_max_abs=float(f[i]), max_rel=float(rel[j]), f_max_rel=float(f[j]),
                   A_res_max=float(A.max()), A_tmm_max=float(At.max()))
        print(f"[TMM] {args.caso}: L = N t0 = {L*1e3:.4g} mm, phi = {fl.phi:.4f}; max|ΔA| = {abs(d[i]):.3e} a {f[i]:g} Hz; "
              f"max|ΔA|/A_TMM = {rel[j]:.3e} a {f[j]:g} Hz")
        fg, banda = banda_pico(f, A) if args.caso in CASOS_PICO else (None, None)
        if banda:
            en = f[(f >= banda[0] - 1e-9) & (f <= banda[1] + 1e-9)]
            rejilla = banda[0] + 0.5 * np.arange(int(round((banda[1] - banda[0]) / 0.5)) + 1)
            faltan = [x for x in rejilla if not np.isclose(en, x, rtol=0, atol=1e-6).any()]
            res.update(f_g_gruesa=float(fg), zoom_completo=(len(faltan) == 0), zoom_faltan=len(faltan))
            print(f"[banda del pico] f_g = {fg:.2f} Hz -> {banda[0]:g}–{banda[1]:g} Hz; rejilla de 0.5 Hz completa: {len(faltan) == 0} "
                  f"(faltan {len(faltan)})")
            dentro = ~((f < banda[0] - 1e-9) | (f > banda[1] + 1e-9))
            res.update(max_rel_fuera=float(np.max(rel[~dentro])), max_rel_dentro=float(np.max(rel[dentro])))
            fuera = (f < banda[0] - 1e-9) | (f > banda[1] + 1e-9)
            k = int(np.argmax(np.abs(d) * fuera))
            fr, Ar, int_r = pico(f, A, banda)
            fh_, Ah, int_h = pico(f, At, banda)
            res.update(banda_pico=list(banda), max_abs_fuera=float(abs(d[k])), f_max_abs_fuera=float(f[k]),
                       f_pico_res=float(fr), A_pico_res=float(Ar), f_pico_hom=float(fh_), A_pico_hom=float(Ah),
                       df_pico_rel=float(abs(fr - fh_) / fh_), dA_pico=float(abs(Ar - Ah)), pico_interior=bool(int_r and int_h))
            print(f"[criterio 2] fuera de {banda[0]:g}–{banda[1]:g} Hz: max|ΔA| = {abs(d[k]):.3e} a {f[k]:g} Hz (umbral 0.01); "
                  f"pico res {fr:.2f} Hz / {Ar:.4f}, hom {fh_:.2f} Hz / {Ah:.4f}: |Δf|/f = {abs(fr-fh_)/fh_:.3e} (umbral 0.01), "
                  f"|ΔA_pico| = {abs(Ar-Ah):.3e} (umbral 0.03); pico interior a la banda: {int_r and int_h}")
        with open(os.path.join(args.corrida, f"comparacion_{args.caso}.csv"), 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['f [Hz]', 'A_res [-]', 'A_hom [-]', 'dA [-]', 'dA_rel [-]'])
            for x, a, b, c, e in zip(f, A, At, d, rel):
                w.writerow([f"{x:.9g}", f"{a:.12e}", f"{b:.12e}", f"{c:.12e}", f"{e:.12e}"])
        salida = os.path.join(args.corrida, f"resumen_{args.caso}.json")
    with open(salida, 'w') as fh:
        json.dump(res, fh, indent=1)


if __name__ == '__main__':
    main()
