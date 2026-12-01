#!/usr/bin/env python3
"""Figura P15: celda isótropa frente a canales en x en la celda JFM (jfm_pei, escala 1, eta_p = 0), donde la orientación cambia
la forma de los picos y no solo su altura (anisotropo2/RESULTADOS_ANISO2.md §4.1):
  (a) conectada, 262 Hz: el pico baja y se corre (ANI2-1, ANI2-2);
  (b) cerrada, grupo 245–281 Hz: el pico iso de 261 Hz desaparece en x y aparece uno en 255 Hz; el máximo del grupo pasa de
      260.97 Hz (iso, ANI2-13) a 249.33 Hz (x, ANI2-4);
  (c) dead_end y (d) mixta, 890 Hz: en x la banda se parte en dos máximos (ANI2-5, ANI2-6). Con eta_p = 0 los picos son más
      angostos que el paso de los zooms gruesos: se dibujan solo las muestras (sin unir), como los de 713 Hz en fig_p14b.
Lógica común (curvas por unión de zooms, marcadores comprobados contra la tabla y el índice): p14.py. Tabla de picos:
anisotropo2/tabla_picos2.csv. Lado iso: zooms de P15 (anisotropo2/corridas/*_iso_*) y de la campaña (campana/ZF*, ZG*;
cierre/campana/DE*, MX*), todos con escala 1, eta_p = 0 y la película por defecto (corrida.log). Lado x: anisotropo2/corridas/*_x_*.

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_p15.py
Salida: figuras/fig_p15.png y .pdf
"""
import p14

A2 = 'anisotropo2/corridas/'
T2 = 'anisotropo2/tabla_picos2.csv'
C, CC = 'campana/', 'cierre/campana/'


def z(caso, lado, *ventanas):
    return [A2 + f'{caso}_{lado}_{v}' for v in ventanas]


PICOS = [
    dict(titulo='(a) JFM conectada\n262 Hz', caso='conectada_jfm_e1', tabla=T2, pico='262 Hz', ventana=(258, 266),
         ticks=[258, 262, 266],
         iso=z('conectada_jfm_e1', 'iso', '200-320-61', '258-266-33', '261.75-263.25-31'),
         iso_fino=A2 + 'conectada_jfm_e1_iso_261.75-263.25-31',
         x=z('conectada_jfm_e1', 'x', '200-320-61', '258-266-33', '262.75-264.25-31'),
         x_fino=A2 + 'conectada_jfm_e1_x_262.75-264.25-31',
         indice=[('ANI2-1', 'x', '0.9439'), ('ANI2-2', 'iso', '0.9805')]),
    dict(titulo='(b) JFM cerrada\n245–281 Hz', caso='cerrada_jfm_e1', tabla=T2, pico='grupo 245–281 Hz: máximo del grupo',
         ventana=(243, 283), ticks=[245, 260, 275],
         iso=[C + 'ZF1', C + 'ZG1'] + z('cerrada_jfm_e1', 'iso', '244.5-246-31', '245.05-245.35-31', '250.25-251.75-31',
                                         '250.9-251.2-31', '260.8-261.1-31', '280-281.5-31', '280.55-280.85-31'),
         iso_fino=A2 + 'cerrada_jfm_e1_iso_260.8-261.1-31',
         x=z('cerrada_jfm_e1', 'x', '244-284-161', '244-245.5-31', '244.55-244.85-31', '248.5-250-31', '249.2-249.5-31',
             '254.5-256-31', '255.2-255.5-31', '260.5-261.5-21', '278.5-280-31', '279.05-279.35-31'),
         x_fino=A2 + 'cerrada_jfm_e1_x_249.2-249.5-31',
         indice=[('ANI2-4', 'x', '0.9992')], nota=(0.97, 0.97, 'right', 'top'),
         extra=[dict(lado='iso', pico='245 Hz', fino=A2 + 'cerrada_jfm_e1_iso_245.05-245.35-31'),
                dict(lado='x', pico='245 Hz', fino=A2 + 'cerrada_jfm_e1_x_244.55-244.85-31'),
                dict(lado='iso', pico='251 Hz (x: 249 Hz)', fino=A2 + 'cerrada_jfm_e1_iso_250.9-251.2-31'),
                dict(lado='x', pico='255 Hz (solo x: aparece)', fino=A2 + 'cerrada_jfm_e1_x_255.2-255.5-31'),
                dict(lado='iso', pico='261 Hz (solo iso: desaparece en x)', fino=A2 + 'cerrada_jfm_e1_iso_260.8-261.1-31',
                     indice=[('ANI2-13', 'iso', '0.9596')]),
                dict(lado='iso', pico='281 Hz (x: 279 Hz)', fino=A2 + 'cerrada_jfm_e1_iso_280.55-280.85-31'),
                dict(lado='x', pico='281 Hz (x: 279 Hz)', fino=A2 + 'cerrada_jfm_e1_x_279.05-279.35-31')]),
    dict(titulo='(c) JFM dead_end\n890 Hz', caso='dead_end_jfm_e1', tabla=T2, pico='890 Hz: máximo de la banda',
         ventana=(889.5, 892.5), ticks=[890, 891, 892],
         iso=[C + 'ZF2', C + 'ZG2', CC + 'DE01', CC + 'DE002'], iso_fino=CC + 'DE002',
         x=z('dead_end_jfm_e1', 'x', '888-896-33', '890-891-21', '890.05-890.35-31', '890.14-890.2-31', '890.30-890.80-51',
             '890.51-890.61-51', '891-892.5-31', '891.68-891.74-31', '891.7-892-31'),
         x_fino=A2 + 'dead_end_jfm_e1_x_891.68-891.74-31',
         indice=[('ANI2-5', 'x', '0.9945')], puntos=True, nota=(0.5, 0.97, 'center', 'top'),
         extra=[dict(lado='x', pico='890.2 Hz (solo x: 2.º máximo)', fino=A2 + 'dead_end_jfm_e1_x_890.14-890.2-31')]),
    dict(titulo='(d) JFM mixta\n890 Hz', caso='mixta_jfm_e1', tabla=T2, pico='890 Hz: máximo de la banda',
         ventana=(889.5, 892.5), ticks=[890, 891, 892],
         iso=[C + 'ZF3', C + 'ZG3', CC + 'MX01', CC + 'MX002'], iso_fino=CC + 'MX002',
         x=z('mixta_jfm_e1', 'x', '888-896-33', '890.25-891.25-21', '890.25-890.55-31', '890.35-890.41-31',
             '890.45-890.95-51', '890.67-890.77-51', '891-892.5-31', '891.4-891.7-31', '891.52-891.58-31'),
         x_fino=A2 + 'mixta_jfm_e1_x_890.35-890.41-31',
         indice=[('ANI2-6', 'x', '0.9884')], puntos=True,
         extra=[dict(lado='x', pico='891.5 Hz (solo x: 2.º máximo)', fino=A2 + 'mixta_jfm_e1_x_891.52-891.58-31')]),
]

if __name__ == '__main__':
    p14.dibujar(PICOS, 'fig_p15')
