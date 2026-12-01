# Propuesta: filas FX para el índice (empaquetado, paso 4.1) — NO aplicada

Generada por `proponer_filas_fx.py`. Agrega al índice las **41 filas FX** de `TABLA_FORMA_X.md` que no tienen fila propia
(decisión del usuario, 2026-11-23: «cubierta» = fila propia; no basta aparecer dentro de un mínimo o máximo agregado como ANI2-7,
ANI2-12 o ANI-1). No cambia ninguna cifra ni fila existente.

**Por qué es una propuesta:** las filas del índice se definen en `indice_verificar.py` (lista `FILAS`), que no está en la lista de
scripts aprobados. Si el usuario lo aprueba en la CONSULTA 3, el bloque de abajo se pega en `indice_verificar.py` justo después de
la línea

```python
'T5-R51-C1': 'histórica (superada por ANI2-2: resuelto con 0.05 Hz en P15)'}.get(_r['id'], _r['estado'])
```

(fin del bloque P15) y se regenera el índice con `indice_verificar.py --tabla`.

**Cada fila nueva:** la cifra es A del máximo de la forma x (la base de la tesis), o A iso si el pico no existe en x. La lee el
verificador de la tabla de origen (P14 `anisotropo/tabla_picos.csv`; P15 `anisotropo2/tabla_picos2.csv`); el texto se busca en
`TABLA_FORMA_X.md`, en la línea con el ancla `| FX-n |`. Etiqueta: SUPUESTO (orientación D3), o SUPUESTO (eta_p y orientación)
si eta_p ≠ 0. La figura sale de las listas de `fig_p14a`, `fig_p14b` y `fig_p15`.

## Prueba (en una copia temporal del verificador; no se escribió nada rastreado)

- Filas del índice: 275 → **316** (+41).
- Filas existentes con verificación o estado de texto distintos de antes: **0**.
- Filas nuevas que no dan COINCIDE y TEXTO_OK: **0**.
- DISCREPA: 1 → 1 (**0 nuevas**; la que ya existía es T5-R51-MX91, el doble redondeo
  aceptado por el usuario el 2026-11-16).
- Cabecera que tendría la tabla regenerada: 316 filas (42 históricas). Origen: COINCIDE 313, COINCIDE_COTA_SUP 1, DISCREPA 1, SIN_ORIGEN 1. Texto: 316 de 316 encontradas junto a su ancla. (Tabla generada por `indice_verificar.py --tabla`.)

## Bloque para `indice_verificar.py`

```python
# ---- empaquetado (2026-11-23): filas FX de TABLA_FORMA_X.md sin fila propia en el índice (proponer_filas_fx.py) ----
_TFX = f'{F3}/TABLA_FORMA_X.md'
for id, afirm, cif, spec, extra in [
    ('FX-1', 'forma x: cerrada_jfm_e1, 245 Hz (P15), A del máximo', '0.3726', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '245 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-3', 'forma x: cerrada_jfm_e1, 251 Hz (x: 249 Hz) (P15), A del máximo', '0.9992', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '251 Hz (x: 249 Hz)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-4', 'forma x: cerrada_jfm_e1, 255 Hz (solo x: aparece) (P15), A del máximo', '0.8215', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '255 Hz (solo x: aparece)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-6', 'forma x: cerrada_jfm_e1, 281 Hz (x: 279 Hz) (P15), A del máximo', '0.2144', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '281 Hz (x: 279 Hz)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-8', 'forma x: dead_end_jfm_e1, 890.2 Hz (solo x: 2.º máximo) (P15), A del máximo', '0.9490', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890.2 Hz (solo x: 2.º máximo)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-10', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.9858', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-11', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.8464', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-12', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9246', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-13', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.9669', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-14', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.6089', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-17', 'forma x: mixta_jfm_e1, 891.5 Hz (solo x: 2.º máximo) (P15), A del máximo', '0.8716', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '891.5 Hz (solo x: 2.º máximo)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-18', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.9776', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-19', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.8307', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-20', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9291', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-21', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.9606', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-22', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.6025', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-23', 'forma x: mm_pe_jfm_e1, 522 Hz (P14), A del máximo', '0.7069', ('celda2', _TP, {'caso': 'mm_pe_jfm_e1', 'pico': '522 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p14a.png')),
    ('FX-24', 'forma x: pet_6um_jfm_e1, 538 Hz (P15), A del máximo', '0.2455', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e1', 'pico': '538 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-25', 'forma x: pet_6um_jfm_e1, 748 Hz (P15), A del máximo', '0.2851', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e1', 'pico': '748 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-26', 'forma x: pet_6um_jfm_e1, 993 Hz (P15), A del máximo', '0.2342', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e1', 'pico': '993 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-32', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.5564', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-33', 'forma x: cerrada_wm_e1, 942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.9987', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-34', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda, máximo original), eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.7495', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda, máximo original), eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-35', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.7552', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-36', 'forma x: cerrada_wm_e1, 942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.9339', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-37', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda, máximo original), eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.8989', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda, máximo original), eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-38', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9925', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-39', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda), eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9922', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda), eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-40', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.8538', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-41', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda), eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.7717', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda), eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-42', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.4388', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-43', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda), eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.3827', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda), eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-45', 'forma x: conectada_wm_e1, 830 Hz (2.ª banda) (P14), A del máximo', '0.8214', ('celda2', _TP, {'caso': 'conectada_wm_e1', 'pico': '830 Hz (2.ª banda)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p14a.png')),
    ('FX-46', 'forma x: dead_end_wm_e1, 713 Hz (agudo) (P14), A del máximo', '0.9876', ('celda2', _TP, {'caso': 'dead_end_wm_e1', 'pico': '713 Hz (agudo)'}, 'A_x'),
     dict(resuelto='cota', etiqueta=_SD3, figura='figuras/fig_p14b.png')),
    ('FX-48', 'forma x: mixta_wm_e1, 713 Hz (agudo) (P14), A del máximo', '0.9469', ('celda2', _TP, {'caso': 'mixta_wm_e1', 'pico': '713 Hz (agudo)'}, 'A_x'),
     dict(resuelto='cota', etiqueta=_SD3, figura='figuras/fig_p14b.png')),
    ('FX-49', 'forma x: mixta_wm_e1, 830 Hz (2.ª banda) (P14), A del máximo', '0.8162', ('celda2', _TP, {'caso': 'mixta_wm_e1', 'pico': '830 Hz (2.ª banda)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p14b.png')),
    ('FX-50', 'forma x: M5_e01, 636 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.2009', ('celda2', _TP2, {'caso': 'M5_e01', 'pico': '636 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-52', 'forma x: M7_e01, 358 Hz, eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.4067', ('celda2', _TP2, {'caso': 'M7_e01', 'pico': '358 Hz, eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-54', 'forma x: mm_pe_jfm_e005, 700 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.3259', ('celda2', _TP2, {'caso': 'mm_pe_jfm_e005', 'pico': '700 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-55', 'forma x: pet_6um_jfm_e005, 700 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.3262', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e005', 'pico': '700 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-56', 'forma x: wm_polimida_jfm_e005, 700 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.3259', ('celda2', _TP2, {'caso': 'wm_polimida_jfm_e005', 'pico': '700 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
]:
    fila(id, afirm, cif, '-', _TFX, 'tabla principal', f'| {id} |', spec, **extra)
```
