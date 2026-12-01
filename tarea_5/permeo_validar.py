# Fase 2: corre TODAS las puertas (A, B, C, D1-D8, E, F1-F5) y escribe la tabla PASS/FAIL (puerta, valor, referencia, tolerancia, etiqueta).
# Necesita el entorno con FEniCSx complejo (D, E, F). Etiquetas: [PAPER] dato publicado, [VERIFICADO] comprobado por cálculo analítico, [SUPUESTO] decisión nuestra.
# Tiempo: ~1-1.5 h con todo (D4/D5, D7 y D8 son las partes largas). Opciones:  --rapido (omite D4/D5, D7, D8 y la corrida de tubo)
# Salida: permeo_validacion.csv y permeo_validacion.md
#
# Uso:  python permeo_validar.py --test            (todo)          python permeo_validar.py --test --rapido
import os
import re
import sys
import time
import subprocess
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import permeo_modos_pelicula as pm
import permeo_analitico as pa
import permeo_geometria as pg


def _tabla(filas, grupo):
    return [dict(puerta=f"{grupo}: {f[0]}", valor=f[1], referencia=f[2], tolerancia=f[3], resultado='PASS' if f[4] else 'FAIL', etiqueta=f[5]) for f in filas]


_RE_F5 = re.compile(r"\[F5\] (\d)/3 (.*?): valor = ([-+\d.eE]+) \(umbral <= ([-+\d.eE]+)\) -> (OK|AVISO)")


def verificar_F5(txt):
    """F5 [Etapa 4 de HOJA_DE_RUTA_FAILS.md]: pasa si se imprimen las 3 comprobaciones (ids 1, 2 y 3, una vez cada una) y el estado de cada
    una es coherente con su valor y umbral (AVISO si valor > umbral, OK si no). Antes se contaban líneas '[F5]' (>=2 en capa1d; >=3 en la
    tabla publicada), lo que no comprobaba si la condición ocurría. Devuelve (ok, texto)."""
    m = _RE_F5.findall(txt)
    ids = sorted(int(x[0]) for x in m)
    coherente = all((x[4] == 'AVISO') == (float(x[2]) > float(x[3])) for x in m)
    estados = ','.join(f"{x[0]}:{x[4]}" for x in sorted(m))
    return (ids == [1, 2, 3] and coherente), f"{len(m)}/3 impresas ({estados}); coherente={coherente}"


def puerta_F(directorio, rapido=False):
    """F1-F5 corriendo Tarea_5.py en geometría capa1d (rápida) con motor de celda: parsea las líneas [F1] [F2] [F3] [F4] [F5] de su salida."""
    directorio = os.path.abspath(directorio)     # se usa como cwd Y como PERMEO_CACHE: una ruta relativa se aplicaría dos veces (tmp/tmp/...)
    env =dict(os.environ, GEOMETRIA='capa1d', NO_SHOW='1', FREQ_RANGO='100,1000,19', PERMEO_CACHE=directorio, COMPARAR_CIERRES='1', PERMEO_MORF='conectada',
               PERMEO_MOTOR='celda', MATERIAL='permeo_jfm', PELICULA='jfm_pei')
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Tarea_5.py')
    t0 = time.time()
    out = subprocess.run([sys.executable, ruta], cwd=directorio, env=env, capture_output=True, text=True, timeout=7200)
    txt = out.stdout + out.stderr
    filas = []
    def fila(n, v, r, t, ok, e): filas.append((n, v, r, t, bool(ok), e))
    m = re.search(r"\[F1\] Control SIN PÉRDIDAS.*?:\s*\[(.*?)\]", txt)
    if m:
        v = max(abs(float(x)) for x in m.group(1).split())
        fila('F1 control sin pérdidas: max |A|', f"{v:.1e}", '~0', '1e-8', v < 1e-8, '[VERIFICADO]')
    m = re.search(r"\[F1\] Control columnas de AIRE.*?:\s*\[(.*?)\]", txt)
    if m:
        v = max(abs(float(x)) for x in m.group(1).split())
        fila('F1 control columnas de aire: max |A|', f"{v:.1e}", '~0', '1e-8', v < 1e-8, '[VERIFICADO]')
    m = re.search(r"\[F2\] max \|A_FEM - A_TMM\| = ([\d.e+-]+)", txt)
    if m:
        v = float(m.group(1))
        fila('F2 FEM capa1d vs TMM: max |A_FEM-A_TMM| (verifica ensamblaje, no física)', f"{v:.2e}", '0', '1e-3', v < 1e-3, '[VERIFICADO]')
    m = re.search(r"\[F3\] max \|A_elástica - A_rígida\| = ([\d.]+) \(a (\d+) Hz\); max \|A_elástica - A_sin\| = ([\d.]+)", txt)
    if m:
        fila('F3 [info] max |A_elástica - A_rígida| [Hz]', f"{m.group(1)} ({m.group(2)} Hz)", '', '', True, '[SUPUESTO]')
        fila('F3 [info] max |A_elástica - A_sin películas|', m.group(3), '', '', True, '[SUPUESTO]')
    else:
        fila('F3 tres casos en la misma figura', 'no generada', 'figura', '', False, '[VERIFICADO]')
    m = re.search(r"\[F4\] pasividad 0 <= alpha <= 1: (\w+) \(A min = ([\d.e+-]+), A max = ([\d.]+)\)", txt)
    if m:
        fila('F4 pasividad 0<=alpha<=1', f"[{m.group(2)},{m.group(3)}]", '[0,1]', '1e-9', m.group(1) == 'PASS', '[VERIFICADO]')
    ok5, valor5 = verificar_F5(txt)
    fila('F5 comprobaciones de validez (1 l/lambda_min, 2 l/dim. muestra, 3 rigidez f_max/f1 cargada): 3 impresas y estado coherente con el umbral',
         valor5, '3/3, coherente', '', ok5, '[VERIFICADO]')
    fila(f'F Tarea_5.py capa1d terminó sin error ({time.time()-t0:.0f} s)', f"rc={out.returncode}", '0', '', out.returncode == 0, '[VERIFICADO]')
    if out.returncode != 0:
        print(txt[-3000:])
    return filas


def main(rapido=False):
    d = os.environ.get('PERMEO_TMP', '.')
    os.makedirs(d, exist_ok=True)
    tabla = []
    t0 = time.time()
    tabla += _tabla(pm.puerta_A(verbose=False), 'A')
    tabla += _tabla(pa.puerta_B(verbose=False), 'B')
    tabla += _tabla(pg.puerta_C(verbose=False, directorio=d), 'C')
    import permeo_celda as pc
    import permeo_efectivo as pe
    tabla += _tabla(pc.puerta_D1_D2_D3(d), 'D1-D3')
    if not rapido:
        tabla += _tabla(pc.puerta_D4_D5(d), 'D4-D5')
    tabla += _tabla(pc.puerta_D6(d), 'D6')
    if not rapido:
        tabla += _tabla(pc.puerta_D7(d), 'D7')
        tabla += _tabla(pc.puerta_D8(d), 'D8')
    tabla += _tabla(pe.puerta_E(d), 'E (asintótico, térmico, interp.)')
    if not rapido:
        tabla += _tabla(pe.puerta_E_celda(d), 'E (celda)')
        tabla += _tabla(puerta_F(d), 'F')
    df = pd.DataFrame(tabla)
    df.to_csv('permeo_validacion.csv', index=False, encoding='utf-8')
    with open('permeo_validacion.md', 'w', encoding='utf-8') as fh:
        fh.write('| puerta | valor | referencia | tolerancia | resultado | etiqueta |\n|---|---|---|---|---|---|\n')
        for r in tabla:
            fh.write(f"| {r['puerta']} | {r['valor']} | {r['referencia']} | {r['tolerancia']} | {r['resultado']} | {r['etiqueta']} |\n")
        notas = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'permeo_validacion_notas.md')   # notas fijas (p. ej. discrepancias con el paper)
        if os.path.exists(notas):
            fh.write(open(notas, encoding='utf-8').read())
    pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 80); pd.set_option('display.max_rows', 500)
    print(df.to_string(index=False))
    nf = (df.resultado == 'FAIL').sum()
    print(f"\n{len(df)} filas, {nf} FAIL ({time.time()-t0:.0f} s). Tabla en permeo_validacion.csv / permeo_validacion.md")
    return nf


if __name__ == '__main__':
    if '--test' in sys.argv:
        sys.exit(0 if main('--rapido' in sys.argv) == 0 else 1)
    print("python permeo_validar.py --test [--rapido]")
