#!/usr/bin/env python3
"""Propuesta de filas FX-n para el índice (empaquetado, paso 4.1). NO edita indice_verificar.py ni INDICE_TESIS.md.

Qué hace:
  1. Lee TABLA_FORMA_X.csv y toma las filas FX sin fila propia en el índice (columna ids_indice = «—»; decisión del usuario,
     2026-11-23: «cubierta» = fila propia, no basta aparecer dentro de un mínimo o máximo agregado).
  2. Genera, para cada una, una fila del índice con la cifra de la forma x (A_x; A_iso si el pico no existe en x), leída por
     `indice_verificar.py` de la tabla de origen (P14: anisotropo/tabla_picos.csv; P15: anisotropo2/tabla_picos2.csv), con el
     documento TABLA_FORMA_X.md y el ancla «| FX-n |». La columna «figura» sale de las listas PICOS de fig_p14a, fig_p14b y fig_p15.
  3. Prueba el bloque en una COPIA temporal de indice_verificar.py (con RAIZ apuntando al repo; no escribe nada rastreado):
     las filas existentes deben dar la misma verificación y el mismo estado de texto que sin el bloque, y las nuevas,
     COINCIDE y TEXTO_OK.
  4. Escribe PROPUESTA_INDICE_FX.md: el bloque listo para pegar, dónde pegarlo y el resultado de la prueba.
Si la prueba falla, termina con código 1 y no escribe la propuesta.

Uso (desde la raíz del repo): /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/proponer_filas_fx.py
"""
import importlib.util
import os
import sys
import tempfile

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, '..', '..'))
F3 = 'tarea_5/resultados_fase3'
ANCLA_INSERCION = "'T5-R51-C1': 'histórica (superada por ANI2-2: resuelto con 0.05 Hz en P15)'}.get(_r['id'], _r['estado'])\n"


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def figuras_por_pico():
    """{(tabla, caso, pico): 'figuras/fig_xxx.png'} desde las listas PICOS de los scripts de figuras."""
    d = os.path.join(AQUI, 'figuras')
    sys.path.insert(0, d)
    out = {}
    for nombre in ('fig_p14a', 'fig_p14b', 'fig_p15'):
        m = cargar(os.path.join(d, f'{nombre}.py'), nombre)
        for p in m.PICOS:
            t = p.get('tabla', 'anisotropo/tabla_picos.csv')
            out.setdefault((t, p['caso'], p['pico']), f'figuras/{nombre}.png')
            for e in p.get('extra', []):
                out.setdefault((e.get('tabla', t), p['caso'], e['pico']), f'figuras/{nombre}.png')
    return out


def bloque():
    t = pd.read_csv(os.path.join(AQUI, 'TABLA_FORMA_X.csv'), dtype=str, keep_default_na=False)
    figs = figuras_por_pico()
    sin = t[t.ids_indice == '—']
    L = ['# ---- empaquetado (2026-11-23): filas FX de TABLA_FORMA_X.md sin fila propia en el índice (proponer_filas_fx.py) ----',
         "_TFX = f'{F3}/TABLA_FORMA_X.md'",
         'for id, afirm, cif, spec, extra in [']
    for _, r in sin.iterrows():
        tabla = 'anisotropo2/tabla_picos2.csv' if r.fuente == 'P15' else 'anisotropo/tabla_picos.csv'
        var = '_TP2' if r.fuente == 'P15' else '_TP'
        lado = 'x' if r.A_x != '' else 'iso'
        cif = f'{float(r[f"A_{lado}"]):.4f}'
        eta = float(r.eta_p or 0)
        etiqueta = ('_SED3' if eta else '_SD3') if lado == 'x' else ("'SUPUESTO (eta_p)'" if eta else "'VERIFICADO'")
        forma = 'forma x' if lado == 'x' else 'forma isótropa (el pico no existe en x)'
        afirm = f'{forma}: {r.caso}, {r.pico} ({r.fuente}), A del máximo'
        estado = r[f'estado_{lado}'] or '—'
        fig = figs.get((tabla, r.caso, r.pico), 'no')
        filtro = {'caso': r.caso, 'pico': r.pico}
        L.append(f"    ({r.id!r}, {afirm!r}, {cif!r}, ('celda2', {var}, {filtro!r}, 'A_{lado}'),\n"
                 f"     dict(resuelto={estado!r}, etiqueta={etiqueta}, figura={fig!r})),")
    L += [']:', "    fila(id, afirm, cif, '-', _TFX, 'tabla principal', f'| {id} |', spec, **extra)", '']
    return '\n'.join(L), len(sin)


def probar(codigo):
    orig = cargar(os.path.join(AQUI, 'indice_verificar.py'), 'iv_orig')
    base = {r['id']: (r['verif'], r['texto']) for r in orig.verificar()}
    src = open(os.path.join(AQUI, 'indice_verificar.py'), encoding='utf-8').read()
    assert src.count(ANCLA_INSERCION) == 1, 'no se encontró el punto de inserción'
    linea_raiz = "RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))"
    assert src.count(linea_raiz) == 1
    src = src.replace(ANCLA_INSERCION, ANCLA_INSERCION + '\n\n' + codigo).replace(linea_raiz, f'RAIZ = {RAIZ!r}')
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, 'indice_verificar_con_fx.py')
        open(ruta, 'w', encoding='utf-8').write(src)
        mod = cargar(ruta, 'iv_fx')
        filas = mod.verificar()
        cab = mod.tabla_md(filas).split('\n')[0]
    cambiadas = [r['id'] for r in filas if r['id'] in base and (r['verif'], r['texto']) != base[r['id']]]
    nuevas = [r for r in filas if r['id'] not in base]
    malas = [f"{r['id']}: {r['verif']} / {r['texto']}" for r in nuevas if r['verif'] != 'COINCIDE' or r['texto'] != 'TEXTO_OK']
    return dict(n_base=len(base), n_total=len(filas), n_nuevas=len(nuevas), cambiadas=cambiadas, malas=malas, cab=cab,
                discrepa_base=sum(v[0] == 'DISCREPA' for v in base.values()),
                discrepa_total=sum(r['verif'] == 'DISCREPA' for r in filas))


def main():
    os.chdir(RAIZ)
    if 'TABLA_FORMA_X' in open(os.path.join(AQUI, 'indice_verificar.py'), encoding='utf-8').read():
        print('La propuesta ya está aplicada en indice_verificar.py (CONSULTA 3, 2026-11-23): no se reescribe PROPUESTA_INDICE_FX.md.')
        return
    codigo, n = bloque()
    res = probar(codigo)
    print(f"filas del índice: {res['n_base']} → {res['n_total']} (+{res['n_nuevas']}); existentes cambiadas: {len(res['cambiadas'])}; "
          f"nuevas que no dan COINCIDE + TEXTO_OK: {len(res['malas'])}; DISCREPA {res['discrepa_base']} → {res['discrepa_total']}")
    if res['cambiadas'] or res['malas'] or res['n_nuevas'] != n or res['discrepa_total'] != res['discrepa_base']:
        print('ERROR:', res['cambiadas'], res['malas'])
        sys.exit(1)
    md = f"""# Propuesta: filas FX para el índice (empaquetado, paso 4.1) — NO aplicada

Generada por `proponer_filas_fx.py`. Agrega al índice las **{n} filas FX** de `TABLA_FORMA_X.md` que no tienen fila propia
(decisión del usuario, 2026-11-23: «cubierta» = fila propia; no basta aparecer dentro de un mínimo o máximo agregado como ANI2-7,
ANI2-12 o ANI-1). No cambia ninguna cifra ni fila existente.

**Por qué es una propuesta:** las filas del índice se definen en `indice_verificar.py` (lista `FILAS`), que no está en la lista de
scripts aprobados. Si el usuario lo aprueba en la CONSULTA 3, el bloque de abajo se pega en `indice_verificar.py` justo después de
la línea

```python
{ANCLA_INSERCION.strip()}
```

(fin del bloque P15) y se regenera el índice con `indice_verificar.py --tabla`.

**Cada fila nueva:** la cifra es A del máximo de la forma x (la base de la tesis), o A iso si el pico no existe en x. La lee el
verificador de la tabla de origen (P14 `anisotropo/tabla_picos.csv`; P15 `anisotropo2/tabla_picos2.csv`); el texto se busca en
`TABLA_FORMA_X.md`, en la línea con el ancla `| FX-n |`. Etiqueta: SUPUESTO (orientación D3), o SUPUESTO (eta_p y orientación)
si eta_p ≠ 0. La figura sale de las listas de `fig_p14a`, `fig_p14b` y `fig_p15`.

## Prueba (en una copia temporal del verificador; no se escribió nada rastreado)

- Filas del índice: {res['n_base']} → **{res['n_total']}** (+{res['n_nuevas']}).
- Filas existentes con verificación o estado de texto distintos de antes: **{len(res['cambiadas'])}**.
- Filas nuevas que no dan COINCIDE y TEXTO_OK: **{len(res['malas'])}**.
- DISCREPA: {res['discrepa_base']} → {res['discrepa_total']} (**0 nuevas**; la que ya existía es T5-R51-MX91, el doble redondeo
  aceptado por el usuario el 2026-11-16).
- Cabecera que tendría la tabla regenerada: {res['cab']}

## Bloque para `indice_verificar.py`

```python
{codigo}```
"""
    open(os.path.join(AQUI, 'PROPUESTA_INDICE_FX.md'), 'w', encoding='utf-8').write(md)
    print('PROPUESTA_INDICE_FX.md escrita')


if __name__ == '__main__':
    main()
