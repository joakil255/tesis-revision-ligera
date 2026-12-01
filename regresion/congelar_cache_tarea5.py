#!/usr/bin/env python3
"""Congela las tablas de celda (solo CSV) de la pasada A en regresion/referencias_tarea5/<caso>/cache_tablas/ (caché fija de C1-C10)."""
import glob, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casos_tarea5 as ct
pasada = sys.argv[1] if len(sys.argv) > 1 else 'A'
for c in ct.CON_CACHE_FIJA:
    src = ct.dir_trabajo(pasada, c) + ('_cache_serie/cache' if c == 'C10' else '/cache_vacio')
    dst = os.path.join(ct.DREF, c, 'cache_tablas')
    shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    tablas = sorted(glob.glob(os.path.join(src, '*.csv')))
    for t in tablas:
        shutil.copy2(t, dst)
    with open(os.path.join(dst, 'LEEME.txt'), 'w', encoding='utf-8') as fh:
        fh.write(f'Tablas de celda congeladas (solo CSV; las mallas .msh se regeneran en cada corrida) de la pasada {pasada}, caso {c}.\n'
                 f'Origen: {os.path.relpath(src, ct.RAIZ)}. Las usa: python3 regresion/casos_tarea5.py <pasada> --cache-fija\n')
    print(f'{c}: {len(tablas)} tablas -> {os.path.relpath(dst, ct.RAIZ)}')
