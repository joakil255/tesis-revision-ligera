# Fase 2, Etapa I: diseño de una celda permeo-elástica para las columnas (15x30x50 mm) del tubo.
# Objetivo: celda mucho más pequeña que la del JFM para que quepan >= 3 celdas en el ancho de 15 mm de la columna, con f_g dentro de 200-800 Hz.
# Geometría: celda C2 de [JFM2017] escalada (PERMEO_ESCALA, 0.1 -> celda de 4.6 mm de diámetro y 3 mm de largo) con el espesor t INDEPENDIENTE (ESCALA_T = 0).
# Estimación rápida: f1 = (lam1/R)^2 sqrt(D/m_s)/(2 pi) (flexión) o la membrana (mu1/R) sqrt(T/m_s)/(2 pi) ([MM2020 Ec. 20a]), restando 8-12 % por la carga del fluido
#   ([PAPER] JFM 313 -> 277 Hz = -11.5 %; WM 224 -> 205 Hz = -8.5 %). Con flexión y tensión se usan los modos numéricos de la Etapa A.
# Después se verifican con la celda de la Etapa D (FEniCSx) los 5 mejores candidatos.
# Los presets de película son [SUPUESTO] (no medidos).
#
# Uso:  python permeo_diseno.py            (barrido + verificación de los 5 mejores; necesita FEniCSx)
#       python permeo_diseno.py --test     (prueba rápida)
import os
import sys
import itertools
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import permeo_modos_pelicula as pm
import biot_coeficientes as bc

C0 = bc.c0_aire(bc.AIRE)
MM = 1e-3
# celda C2 de [JFM2017] (mm): r0 = 23, rc = 17, tc = 20, w = 3, t0 = 30
R_FILM0, DIAM0, LARGO0 = 17 * MM, 46 * MM, 30 * MM
ANCHO_COLUMNA = 15 * MM
CARGA_FLUIDO = 0.10          # [SUPUESTO] reducción de f1 por carga de fluido: 8-12 % ([PAPER] 11.5 % JFM, 8.5 % WM)

PRESETS = {                  # [SUPUESTO] salvo los marcados [PAPER]; rho_p [kg/m^3]
    'elastomero_10um': dict(E=1e7, nu=0.49, rho_p=1100.0, t=10e-6),
    'elastomero_20um': dict(E=1e7, nu=0.49, rho_p=1100.0, t=20e-6),
    'pet_6um': dict(E=4e9, nu=0.38, rho_p=1390.0, t=6e-6),
    'jfm_pei [PAPER]': dict(E=6.9e9, nu=0.36, rho_p=1200.0, t=75e-6),
}


def f1_vacio(pel: pm.Pelicula, R):
    """f1 [Hz] en vacío del disco empotrado de radio R [m]: flexión pura (T=0) analítica; con T>0 modos numéricos (flexión+tensión)."""
    if pel.T == 0.0:
        return pm.modos_disco_analitico(pel, R, 1)[0][0] / (2 * np.pi)
    return pm.modos_numericos(pel, R, 1, nel=120).omega[0] / (2 * np.pi)


def avisos(pel, R, f_g):
    """Avisos de validez: t/R > 0.1 (placa delgada dudosa); deflexión grande frente a t (presión ~ 2 rho0 c0 v_n con v_n = 1e-5 m/s del tubo [SUPUESTO]);
    presets [SUPUESTO]."""
    av = []
    if pel.t / R > 0.1:
        av.append('t/R>0.1')
    p = 2 * bc.AIRE['rho0'] * C0 * 1e-5
    w0 = p * R**4 / (64 * pel.D + 4 * pel.T * R**2 * 1.0)            # clamped uniform load; el término T R^2 aproxima la rigidez de membrana
    if w0 > 0.5 * pel.t:
        av.append(f'deflexion {w0/pel.t:.1f} t')
    return av


def barrido(escalas=(0.05, 0.1, 0.2), presets=None, Ts=(0.0, 0.01, 0.1), factores_E=(1.0,)):
    """Estimación rápida para todas las combinaciones. Devuelve DataFrame ordenado por cercanía de f_g estimado al centro de la banda 200-800 Hz."""
    presets = presets or PRESETS
    filas = []
    for esc, (nombre, pr), T, fE in itertools.product(escalas, presets.items(), Ts, factores_E):
        pel = pm.Pelicula(pr['E'] * fE, pr['nu'], pr['rho_p'], pr['t'], T)
        R = R_FILM0 * esc
        f1 = f1_vacio(pel, R)
        f_g_est = f1 * (1 - CARGA_FLUIDO)
        celdas = ANCHO_COLUMNA / (DIAM0 * esc)
        ell = max(DIAM0, LARGO0) * esc
        lam_min = C0 / 1000.0
        filas.append(dict(escala=esc, celda_mm=f"{DIAM0*esc*1e3:.1f}x{LARGO0*esc*1e3:.1f}", R_mm=R * 1e3, t_um=pel.t * 1e6, E_Pa=pel.E, T_Nm=T, preset=nombre,
                          f1_vacio_Hz=f1, f_g_est_Hz=f_g_est, celdas_por_ancho=celdas, l_sobre_lambda_min=ell / lam_min,
                          avisos=';'.join(avisos(pel, R, f_g_est))))
    df = pd.DataFrame(filas)
    df['en_banda'] = (df.f_g_est_Hz >= 200) & (df.f_g_est_Hz <= 800)
    df['cumple'] = df.en_banda & (df.celdas_por_ancho >= 3) & (df.avisos == '')
    df['dist'] = np.abs(np.log(df.f_g_est_Hz / 400.0))
    return df.sort_values(['cumple', 'dist'], ascending=[False, True]).reset_index(drop=True)


def verificar(df, n=5, directorio='.', f_lo=100.0, f_hi=1000.0, paso=10.0):
    """Verifica con la celda de la Etapa D los n mejores candidatos que cumplen: f_a, f_g, ancho de banda atípica. Necesita FEniCSx."""
    import permeo_geometria as pg
    import permeo_celda as pc
    res = []
    for k, fila in df[df.cumple].head(n).iterrows():
        pel = pm.Pelicula(fila.E_Pa, PRESETS_NU(fila.preset), PRESETS_RHO(fila.preset), fila.t_um * 1e-6, fila.T_Nm)
        info = pg.jfm_tubos_coaxiales(escala=fila.escala, escala_t=False, ruta_msh=f"{directorio}/dis_{k}.msh")
        cel = pc.CeldaPermeo(info, pel, verbose=False)
        fa, fg, f, sol = pc.barrido_resonancias(cel, 8, f_lo, f_hi, paso, 'abierta', paso_fino=2.0)
        res.append(dict(fila, f_a_Hz=fa, f_g_Hz=fg, ancho_banda_Hz=(fg - fa) if (fa and fg) else np.nan))
    return pd.DataFrame(res)


def PRESETS_NU(nombre):
    return PRESETS[nombre]['nu']


def PRESETS_RHO(nombre):
    return PRESETS[nombre]['rho_p']


def recomendar(ver: pd.DataFrame):
    """Candidato recomendado: f_g verificado en 200-800 Hz, >= 3 celdas por ancho y banda atípica más ancha."""
    ok = ver[(ver.f_g_Hz >= 200) & (ver.f_g_Hz <= 800) & (ver.celdas_por_ancho >= 3)].copy()
    return ok.sort_values('ancho_banda_Hz', ascending=False).head(1) if len(ok) else None


if __name__ == '__main__':
    d = os.environ.get('PERMEO_TMP', '.')
    df = barrido()
    cols = ['escala', 'celda_mm', 'R_mm', 't_um', 'E_Pa', 'T_Nm', 'preset', 'f1_vacio_Hz', 'f_g_est_Hz', 'celdas_por_ancho', 'l_sobre_lambda_min', 'avisos', 'cumple']
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
    print(df[cols].head(15).to_string(float_format=lambda x: f"{x:.3g}"))
    df.to_csv('permeo_diseno_barrido.csv', index=False)
    print(f"\n{df.cumple.sum()} de {len(df)} combinaciones cumplen (f_g est. en 200-800 Hz, >=3 celdas por ancho de 15 mm, sin avisos de t/R ni deflexión).")
    print("AVISO: los presets de película son [SUPUESTO] (no medidos); la estimación de f_g resta 10 % ([SUPUESTO]: 8-12 % de los papers).")
    if '--test' in sys.argv:
        # prueba rápida: la estimación reproduce 313 Hz y -11.5 % -> 277 Hz de [JFM2017] en la celda original
        pel = pm.Pelicula(**PRESETS['jfm_pei [PAPER]'])
        f1 = f1_vacio(pel, R_FILM0)
        print(f"[test] f1 vacío JFM = {f1:.1f} Hz (paper 313) -> con -10 %: {f1*0.9:.1f} Hz (paper f_g = 277)")
        assert abs(f1 - 313) < 0.5
        sys.exit(0)
    try:
        ver = verificar(df, 5, d)
        print(ver[cols + ['f_a_Hz', 'f_g_Hz', 'ancho_banda_Hz']].to_string(float_format=lambda x: f"{x:.3g}"))
        ver.to_csv('permeo_diseno_verificado.csv', index=False)
        rec = recomendar(ver)
        print("\nCANDIDATO RECOMENDADO:\n", rec[cols + ['f_a_Hz', 'f_g_Hz', 'ancho_banda_Hz']].to_string(float_format=lambda x: f"{x:.3g}") if rec is not None else "ninguno cumple tras la verificación")
    except ImportError:
        print("[verificación omitida: sin FEniCSx]")
