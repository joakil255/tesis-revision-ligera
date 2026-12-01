#!/usr/bin/env python3
"""Informe de impacto de la corrección de lame() (2026-11-11) sobre los datos de tarea_3: dato nuevo frente a dato antiguo.

Solo lee CSV y escribe  resultados_regenerados/INFORME_IMPACTO.md  (no modifica ningún dato). Sin interpretación física.
Pares comparados:
    tarea3_rapido        antiguo = referencia de git ANTERIOR a la corrección (git show 7108232^:regresion/referencias/tarea_3/tarea3_rapido/…)
    tarea3_materiales_*  antiguo = recalculado con el código de ed51c02^ (carpeta <salida>_codigo_previo_lame, regenerar_tarea3.py --codigo)
    nuevo                = <carpeta nueva>/<caso>/resultados_*.csv
Uso:  python3 regresion/informe_impacto.py [carpeta_nueva] [carpeta_antigua]
      (por defecto resultados_regenerados/2026-11-12 y resultados_regenerados/2026-11-12_codigo_previo_lame)

Métricas por archivo (sobre la misma rejilla de frecuencias, que se comprueba):
    máx |dR|      máx de |R_nueva - R_antigua| (R complejo), con la frecuencia donde ocurre
    máx d|R|      máx de | |R|_nueva - |R|_antigua |
    máx dA        máx de |A_nueva - A_antigua|
    pico de A     frecuencia y valor del máximo de A (antiguo y nuevo), desplazamiento en pasos de malla y cambio relativo del valor
Columnas de sensibilidad (dR_abs_por_*, dA_por_*, *_err_std, R_abs_inf/sup, A_inf/sup, dif_linea_base_*): cambio relativo
    = máx_f |nueva - antigua| / máx_f |antigua| de esa columna (normalizado por el máximo de la columna, para no dividir por ceros).
Criterio "rehacer la figura" (APROBADO por el usuario, 2026-11-12), figuras de R y A (|R| y A contra f, lineal o logarítmica):
    sí      se cumple alguna: (i) el pico de A se mueve >= 1 paso de malla, (ii) el valor del pico de A cambia > 2 %, (iii) máx d|R| > 0.01
    no      se cumplen todas: cambio del valor del pico < 0.1 %, máx d|R| < 1e-3, máx dA < 0.1 % del pico antiguo de A
    dudoso  el resto
Figuras de sensibilidad/incertidumbre (bandas): se reporta aparte según el cambio relativo máximo de las bandas (sí > 2 %, no < 0.1 %).
"""
import io
import os
import subprocess
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATERIALES = ['EPDM', 'silicona', 'poliuretano_elastomero', 'corcho', 'resina_epoxi']
COMMIT_ANTIGUO_RAPIDO = '7108232^'     # referencia de tarea3_rapido anterior a la regeneración posterior a la corrección


def col(d, nombre):
    """Columna cuyo nombre empieza por <nombre> seguido de ' [' (o igual a <nombre>)."""
    c = [x for x in d.columns if x == nombre or x.startswith(nombre + ' [')]
    if len(c) != 1:
        raise KeyError(f'{nombre}: {len(c)} columnas')
    return d[c[0]].to_numpy()


def es_sens(c):
    return (c.startswith('dR_abs_por_') or c.startswith('dA_por_') or c.endswith('_err_std') or
            c.split(' [')[0] in ('R_abs_inf', 'R_abs_sup', 'A_inf', 'A_sup') or c.startswith('dif_linea_base'))


def comparar(ant, nue):
    f = col(nue, 'f')
    if ant.shape[0] != nue.shape[0] or not np.allclose(col(ant, 'f'), f, rtol=0, atol=1e-9):
        raise SystemExit('las rejillas de frecuencia no coinciden')
    Ra, Rn = col(ant, 'R_Re') + 1j * col(ant, 'R_Im'), col(nue, 'R_Re') + 1j * col(nue, 'R_Im')
    Aa, An = col(ant, 'A'), col(nue, 'A')
    dR, dabs, dA = np.abs(Rn - Ra), np.abs(np.abs(Rn) - np.abs(Ra)), np.abs(An - Aa)
    paso = float(np.median(np.diff(f)))
    ia, in_ = int(np.argmax(Aa)), int(np.argmax(An))
    m = {'dR': dR.max(), 'f_dR': f[dR.argmax()], 'dabs': dabs.max(), 'dA': dA.max(), 'f_dA': f[dA.argmax()],
         'f_pico_a': f[ia], 'A_pico_a': Aa[ia], 'f_pico_n': f[in_], 'A_pico_n': An[in_],
         'desp_pasos': (f[in_] - f[ia]) / paso, 'cambio_pico': abs(An[in_] - Aa[ia]) / abs(Aa[ia]) if Aa[ia] else np.inf,
         'dA_rel_pico': dA.max() / abs(Aa[ia]) if Aa[ia] else np.inf}
    if abs(m['desp_pasos']) >= 1 or m['cambio_pico'] > 0.02 or m['dabs'] > 0.01:
        m['rehacer'] = 'sí'
    elif m['cambio_pico'] < 1e-3 and m['dabs'] < 1e-3 and m['dA_rel_pico'] < 1e-3:
        m['rehacer'] = 'no'
    else:
        m['rehacer'] = 'dudoso'
    sens = {}
    for c in nue.columns:
        if es_sens(c) and c in ant.columns:
            a, n = ant[c].to_numpy(float), nue[c].to_numpy(float)
            den = np.abs(a).max()
            sens[c] = (np.abs(n - a).max() / den if den > 0 else (0.0 if np.abs(n - a).max() == 0 else np.inf))
    m['sens'] = sens
    return m


def valor_rapido_antiguo():
    ruta = 'regresion/referencias/tarea_3/tarea3_rapido/resultados_tarea3.csv'
    txt = subprocess.run(['git', '-C', RAIZ, 'show', f'{COMMIT_ANTIGUO_RAPIDO}:{ruta}'], capture_output=True, text=True, check=True).stdout
    return pd.read_csv(io.StringIO(txt))


def main():
    nueva = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(RAIZ, 'resultados_regenerados', '2026-11-12')
    antigua = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else nueva + '_codigo_previo_lame'
    pares = [('tarea3_rapido', valor_rapido_antiguo(), pd.read_csv(os.path.join(nueva, 'tarea3_rapido', 'resultados_tarea3.csv')),
              f'git {COMMIT_ANTIGUO_RAPIDO} (referencia previa)')]
    for mat in MATERIALES:
        caso = f'tarea3_materiales_{mat}'
        pares.append((caso, pd.read_csv(os.path.join(antigua, caso, f'resultados_tarea3_{mat}.csv')),
                      pd.read_csv(os.path.join(nueva, caso, f'resultados_tarea3_{mat}.csv')), 'recalculado con ed51c02^'))
    res = [(c, o, comparar(a, n)) for c, a, n, o in pares]

    L = ['# Informe de impacto de la corrección de `lame()` sobre los datos de tarea_3', '',
         'Generado por `regresion/informe_impacto.py` (solo lee CSV). Sin interpretación física. Antiguo = código con `lame()` mal leído '
         '(`mu_, lm_ = lame(...)`); nuevo = código actual. Criterio de la columna "rehacer la figura" (**aprobado**): '
         'ver cabecera de `regresion/informe_impacto.py` (criterio aprobado por el usuario el 2026-11-12).', '',
         '## R y A', '',
         '| Caso | origen del dato antiguo | máx \\|dR\\| (f) | máx d\\|R\\| | máx dA (f) | pico de A antiguo | pico de A nuevo | desplaz. [pasos] | cambio del valor del pico | rehacer la figura |',
         '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for c, o, m in res:
        L.append(f"| {c} | {o} | {m['dR']:.3e} ({m['f_dR']:.1f} Hz) | {m['dabs']:.3e} | {m['dA']:.3e} ({m['f_dA']:.1f} Hz) | "
                 f"{m['A_pico_a']:.4e} a {m['f_pico_a']:.1f} Hz | {m['A_pico_n']:.4e} a {m['f_pico_n']:.1f} Hz | {m['desp_pasos']:+.2f} | "
                 f"{m['cambio_pico']*100:.3g} % | **{m['rehacer']}** |")
    L += ['', '## Sensibilidad e incertidumbre (cambio relativo = máx |nueva − antigua| / máx |antigua| de cada columna)', '',
          '**Atención: en las columnas de sensibilidad e incertidumbre el cambio mezcla dos modificaciones**, la corrección de `lame()` y la linealización de R y A (P13). Para `tarea3_rapido` y `tarea3_materiales_*` el dato antiguo es anterior a ambas, y no se corrió una versión intermedia (decisión del usuario), así que no se puede separar cuánto se debe a cada una. En R y A, en cambio, la diferencia es solo la de `lame()`.', '',
          '| Caso | columna con mayor cambio | cambio máx | bandas R_abs_inf/sup | bandas A_inf/sup | figura de bandas |', '| --- | --- | --- | --- | --- | --- |']
    for c, o, m in res:
        s = m['sens']
        peor = max(s, key=s.get)
        rb = max(v for k, v in s.items() if k.split(' [')[0] in ('R_abs_inf', 'R_abs_sup'))
        ab = max(v for k, v in s.items() if k.split(' [')[0] in ('A_inf', 'A_sup'))
        b = max(rb, ab)
        L.append(f"| {c} | `{peor.split(' [')[0]}` | {s[peor]*100:.3g} % | {rb*100:.3g} % | {ab*100:.3g} % | **{'sí' if b > 0.02 else 'no' if b < 1e-3 else 'dudoso'}** |")
    L += ['', '## Detalle por columna de sensibilidad (cambio relativo en %)', '']
    nombres = list(res[0][2]['sens'])
    L.append('| Columna | ' + ' | '.join(c.replace('tarea3_materiales_', 'mat_') for c, _, _ in res) + ' |')
    L.append('| --- |' + ' --- |' * len(res))
    for k in nombres:
        L.append(f"| `{k.split(' [')[0]}` | " + ' | '.join(f"{m['sens'].get(k, float('nan'))*100:.3g}" for _, _, m in res) + ' |')
    L += ['', '## Notas', '',
          '- **resina_epoxi**: A es del orden de 1e-5 en ambos datos (máx dA = 3.95e-5; pico en el borde de 1000 Hz) y máx d|R| = 2.0e-5. El criterio da "sí" por el cambio relativo del pico (245 %); en un eje lineal la diferencia absoluta es inapreciable, en escala logarítmica sí se vería. **Decisión del usuario: se rehace la figura.** Las figuras nuevas ya las produjo la corrida de esta sesión (`resultados_regenerados/2026-11-12/tarea3_materiales_resina_epoxi/*.png`; los PNG no se versionan en git).',
          '- `tarea3_rapido` antiguo = referencia congelada con el código previo (commit 7a832f7, entorno de entonces); nuevo = corrida de esta sesión (entorno 9e7c0b9d…).',
          '- `tarea3_materiales_*` antiguo = corrida de esta sesión con el código de ed51c02^ (sin linealización P13, con el error de `lame()`); '
          'ese código es anterior también a la linealización de R y A en las sensibilidades (P13, 385bbbc): en las columnas de sensibilidad la diferencia puede mezclar ambos cambios; en R y A la diferencia es la de `lame()`.',
          '- Los casos no afectados por la corrección no se compararon ni se recalcularon (ver la sección siguiente).', '',
         '## No afectados por la corrección', '',
         'Razones tomadas del código actual y de `regresion/diagnostico_p9/INFORME.md` (sección 5); no se corrió nada nuevo para esta sección.', '',
         '| Dato | Razón por la que `lame()` no lo tocaba |', '| --- | --- |',
         '| `tarea3_vidrio.py` (y `tarea3_materiales.py` con el material por defecto, esferas de vidrio) | Modelo de fluido equivalente de esqueleto rígido (incógnita solo la presión p, sin FSI): no hay sólido elástico y por tanto no se calculan λ ni μ. `tarea3_vidrio.py` no contiene ninguna llamada a `lame()`; en `tarea3_materiales.py` el camino que usa `lame()` solo se recorre con `modelo=\'elastico\'`. |',
         '| `Tarea_3.py` | Arma `lmbda_s` y `mu_s` con nombres explícitos (`E_c * nu_s / ((1 + nu_s)(1 - 2 nu_s))` y `E_c / (2 (1 + nu_s))`) y vuelve a resolver para la sensibilidad; no usa la función `lame()`. Por eso su verificación ya daba 0. |',
         '| R y A de `tarea3_diagnostico.py` | El barrido principal usa las constantes compiladas `lmbda_s` y `mu_s`, correctas. `lame()` solo se llamaba en `barrido_sens` y `resolver_diag`, que alimentan las columnas de sensibilidad e incertidumbre, `dif_linea_base_sens_vs_principal_R` y el bloque de diagnóstico impreso, no R, A ni las presiones de los micrófonos. (Esas columnas sí cambian: `tarea3_diagnostico.py` no se recalculó.) |',
         '| `tarea_4`, `tarea_5` | No usan estas rutas (según el contexto de la corrección, 2026-11-11). |', '']
    ruta = os.path.join(RAIZ, 'resultados_regenerados', 'INFORME_IMPACTO.md')
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L))
    print(f'escrito {ruta}')
    for c, o, m in res:
        print(f"{c:42s} dR {m['dR']:.2e} dA {m['dA']:.2e} pico {m['f_pico_a']:.0f}->{m['f_pico_n']:.0f} Hz rehacer={m['rehacer']}")


if __name__ == '__main__':
    sys.exit(main())
