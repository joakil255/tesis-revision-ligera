"""(c) ¿Cambia el resultado con otras opciones de MUMPS? (P9/P11)

Misma matriz y mismo vector (forma principal del script, y forma con fem.Constant tal como la fija barrido_sens), resueltos con
distintas opciones de MUMPS. La base es la configuración del script (ICNTL(14) = 100, el resto por defecto de PETSc).
  ICNTL(7)  ordenamiento: 0 AMD, 2 AMF, 3 SCOTCH, 4 PORD, 5 METIS, 6 QAMD (si no está compilado, MUMPS usa otro y lo informa)
  ICNTL(8)  escalado: 0 ninguno, 7 simultáneo fila/columna, 77 automático
  ICNTL(6)  permutación a diagonal con entradas grandes: 0 ninguna, 7 automática
  ICNTL(10) refinamiento iterativo: 3 pasos
  CNTL(1)   umbral de pivoteo: 0.1, 0.5
Se informa, para cada opción y forma, la diferencia contra su propia base (p_mic1 relativa, |dR|, |dA|) y el residuo;
al final, la dispersión máxima de cada forma frente a la diferencia entre las dos formas.
Uso: python e3_opciones_mumps.py <diagnostico|err>
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo as M  # noqa: E402

OPCIONES = [
    ('ICNTL(7)=0 AMD', {'mat_mumps_icntl_7': 0}),
    ('ICNTL(7)=2 AMF', {'mat_mumps_icntl_7': 2}),
    ('ICNTL(7)=3 SCOTCH', {'mat_mumps_icntl_7': 3}),
    ('ICNTL(7)=4 PORD', {'mat_mumps_icntl_7': 4}),
    ('ICNTL(7)=5 METIS', {'mat_mumps_icntl_7': 5}),
    ('ICNTL(7)=6 QAMD', {'mat_mumps_icntl_7': 6}),
    ('ICNTL(8)=0 sin escalado', {'mat_mumps_icntl_8': 0}),
    ('ICNTL(8)=7', {'mat_mumps_icntl_8': 7}),
    ('ICNTL(8)=77', {'mat_mumps_icntl_8': 77}),
    ('ICNTL(6)=0', {'mat_mumps_icntl_6': 0}),
    ('ICNTL(6)=7', {'mat_mumps_icntl_6': 7}),
    ('ICNTL(10)=3 refinamiento', {'mat_mumps_icntl_10': 3}),
    ('CNTL(1)=0.1', {'mat_mumps_cntl_1': 0.1}),
    ('CNTL(1)=0.5', {'mat_mumps_cntl_1': 0.5}),
]

var = sys.argv[1]
M.log_cabecera(f'e3_opciones_mumps.py {var}')
t0 = time.time()
ns = M.cargar(var, os.path.join(M.RAIZ, 'regresion', 'trabajo', 'diagnostico_p9', f'e3_{var}'))
print(f'# md5 del script de producción: {ns["_md5_script"]}')
freq = ns['freq']
M.fijar_constantes(ns, ns['nominal'], como_el_script=True)
disp = {'principal': [0.0, 0.0], 'sens': [0.0, 0.0]}
entre = 0.0
for i in M.FRECUENCIAS[var]:
    f = freq[i]
    print(f'\nf = {f:.2f} Hz')
    bases = {}
    for forma in ('principal', 'sens'):
        base = M.resolver_en(ns, forma, f)
        bases[forma] = base
        print(f'  [{forma}] base (opciones del script): |R| = {abs(base["R"]):.10f}, A = {base["A_abs"]:.6e}, residuo = {base["residuo"]:.1e}'
              f' | ICNTL(14)={base["icntl14"]}, INFOG(7)={base["infog7"]}')
        for nombre, opts in OPCIONES:
            x, inf = M.resolver_sistema(ns, base['_A'], base['_b'], opts)
            efectivo = ', '.join(f'{k.replace("mat_mumps_", "")}={inf[k]:g}' for k in opts) + f', INFOG(7)={inf["infog7"]}'
            p1, p2 = M.sondas(ns, x)
            o = {'p1': p1, **M.R_A(ns, p1, p2, f)}
            dp, dR, dA = M.dif(o, base)
            disp[forma][0] = max(disp[forma][0], dR); disp[forma][1] = max(disp[forma][1], dp)
            print(f'  [{forma}] {nombre:26s} p_mic1 rel = {dp:.2e} | |dR| = {dR:.2e} | |dA| = {dA:.2e} | '
                  f'residuo = {M.residuo(base["_A"], x, base["_b"]):.1e} | efectivo: {efectivo}')
            x.destroy()
    dp, dR, dA = M.dif(bases['sens'], bases['principal'])
    entre = max(entre, dR)
    print(f'  forma sens vs principal (opciones del script): p_mic1 rel = {dp:.2e} | |dR| = {dR:.2e} | |dA| = {dA:.2e}')
print('\nResumen (máximo en las frecuencias probadas):')
for forma, (dR, dp) in disp.items():
    print(f'  dispersión por opciones de MUMPS, forma {forma:9s}: |dR| = {dR:.2e}, p_mic1 rel = {dp:.2e}')
print(f'  diferencia entre las dos formas (script):           |dR| = {entre:.2e}')
print(f'# tiempo total {time.time() - t0:.0f} s')
