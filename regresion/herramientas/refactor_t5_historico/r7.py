"""R7: salidas (CSV, parámetros, figuras) en funciones y flujo en main(). Uso: python3 r7.py <Tarea_5.py>
Las definiciones (def/class), imports, constantes y el assert se quedan a nivel de módulo; las sentencias de la corrida pasan a main()
en el mismo orden (con los comentarios pegados encima)."""
import ast
import sys

p = sys.argv[1]
src = open(p, encoding='utf-8').read()
L = src.split('\n')

# ---------- 1) bloque de salidas -> escribir_resultados(...) + figuras(...)
t = ast.parse(src)
ult = t.body[-1]
assert isinstance(ult, ast.If) and ast.unparse(ult.test) == 'rank == 0'
cuerpo = L[ult.lineno:ult.end_lineno]                     # líneas del cuerpo (indentadas 4)
k = next(i for i, l in enumerate(cuerpo) if l == '    plt.figure(figsize=(10, 5))')
res, fig = cuerpo[:k], cuerpo[k:]
while res and not res[-1].strip():
    res.pop()
assert res[-1].lstrip().startswith("print(f'CSV guardados:")
salidas = (['def escribir_resultados(cfg, geo, comm, phi_mat, p_mic1_arr, p_mic2_arr, H12, R_m, A_m, rho_poro, C_eq, dRc, casos_F3, pas_ok):',
            '    """CSV de resultados (con sensibilidades y casos F3) y de parámetros. Devuelve las bandas ±1σ de |R| y A (o None)."""']
           + res + ['    return banda_R, banda_A', '', '',
                    'def figuras(cfg, R_m, A_m, banda_R, banda_A, casos_F3):',
                    '    """Figuras de |R|, A, A en escala log y comparación de cierres (F3); resumen final; plt.show() salvo NO_SHOW."""']
           + fig)
L = L[:ult.lineno - 1] + ['# ===================== CSV Y GRÁFICOS (solo rango 0) ====================='] + salidas
src = '\n'.join(L).rstrip('\n') + '\n'
# quitar la cabecera vieja del bloque (quedó justo antes)
src = src.replace('# ===================== ERRORES, CSV Y GRÁFICOS (solo rango 0) =====================\n'
                  '# ===================== CSV Y GRÁFICOS (solo rango 0) =====================\n',
                  '# ===================== CSV Y GRÁFICOS (solo rango 0) =====================\n')

# ---------- 2) sentencias de la corrida -> main()
t = ast.parse(src)
L = src.split('\n')
CONST = {'comm', 'rank', 'MATERIALES', 'AIR', 'SOLID', 'INLET', 'rho0', 'c0', 'v_n', 'nominal', 'incert'}
def se_queda(n):
    if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.Assert)):
        return True
    if isinstance(n, ast.Assign):
        nombres = set()
        for tg in n.targets:
            for x in ast.walk(tg):
                if isinstance(x, ast.Name): nombres.add(x.id)
        return bool(nombres) and nombres <= CONST or 'PETSc.Options()' in ast.unparse(n)
    if isinstance(n, ast.Expr):
        return n.lineno < 50          # faulthandler.enable(), sys.path.insert(...)
    return False

mover = []
for n in t.body:
    if se_queda(n):
        continue
    ini = n.lineno
    while ini - 2 >= 0 and L[ini - 2].lstrip().startswith('#'):    # comentarios pegados encima
        ini -= 1
    mover.append((ini, n.end_lineno))
quitar = set()
cuerpo_main = []
for ini, fin in mover:
    bloque = L[ini - 1:fin]
    cuerpo_main += bloque + ['']
    quitar.update(range(ini, fin + 1))
nuevo = [l for i, l in enumerate(L, start=1) if i not in quitar]
# colapsar líneas vacías repetidas (más de 2 seguidas) que quedaron al quitar sentencias
limpio = []
for l in nuevo:
    if not l.strip() and len(limpio) >= 2 and not limpio[-1].strip() and not limpio[-2].strip():
        continue
    limpio.append(l)
while cuerpo_main and not cuerpo_main[-1].strip():
    cuerpo_main.pop()
cuerpo_main += ['', '# CSV y gráficos (solo rango 0)', 'if comm.rank == 0:',
                '    banda_R, banda_A = escribir_resultados(cfg, geo, comm, phi_mat, p_mic1_arr, p_mic2_arr, H12, R_m, A_m, rho_poro, C_eq, dRc, casos_F3, pas_ok)',
                '    figuras(cfg, R_m, A_m, banda_R, banda_A, casos_F3)']
main_txt = ['', '', '# ===================== CORRIDA =====================',
            'def main():',
            '    """Una corrida completa: configuración, fluido equivalente, malla, barrido, validaciones F1-F5 y salidas (mismo orden que antes)."""']
main_txt += [('    ' + l if l.strip() else l) for l in cuerpo_main]
main_txt += ['', '', "if __name__ == '__main__':", '    main()', '']
src = '\n'.join(limpio).rstrip('\n') + '\n' + '\n'.join(main_txt)

# ---------- 3) dentro de main y de construir_malla: el rango sale de comm
a = '    if rank == 0:\n        gmsh.initialize()'
assert src.count(a) == 1
src = src.replace(a, '    if comm.rank == 0:\n        gmsh.initialize()')
open(p, 'w', encoding='utf-8').write(src)
print('R7 (paso 1-2) aplicado a', p, '| sentencias movidas a main():', len(mover))
