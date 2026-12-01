#!/usr/bin/env python3
"""Casos de regresión que corren una COPIA de un script con algunas líneas sustituidas (el script del repo no se toca).

Un caso derivado se nombra como un script (`<tarea>/<nombre>.py`) que no existe en el repo; `correr.py`, `comparar.py` y
`crear_referencias.py` lo aceptan en lugar de un script. La copia se escribe en la carpeta de trabajo de la corrida
(`regresion/trabajo/<tarea>/<nombre>/<etiqueta>/<nombre>.py`, ignorada por git) y la referencia va en
`regresion/referencias/<tarea>/<nombre>/`, como la de cualquier script.

Un caso puede llevar además `'variables'` (variables de entorno que se aplican al correrlo). Si no tiene sustituciones
(`'sustituciones': []`) no se escribe ninguna copia: se corre el script ORIGINAL del repo con esas variables (necesario para
Tarea_3.py y tarea3_rapido.py, que buscan comun/ desde su propia ubicación). Su referencia va en
`regresion/referencias/<tarea>/<nombre del caso>/`, como la de cualquier script.

Cada sustitución reemplaza una línea COMPLETA del script base, que tiene que aparecer exactamente una vez; si no, falla
(así un cambio en el script base que la deje sin efecto no pasa desapercibido).

Uso:  python3 regresion/casos_derivados.py --listar
      python3 regresion/casos_derivados.py <caso> <carpeta>      escribe la copia en <carpeta> e imprime su ruta
"""
import hashlib
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CASOS = {
    # Camino elástico de tarea3_materiales.py (fijar_parametros/lame, sens_rhs), que el material por defecto (granular) no
    # recorre. Es el camino donde estuvo el error de lame() (lambda y mu intercambiados, regresion/diagnostico_p9/INFORME.md);
    # la misma copia que corre regresion/diagnostico_p9/correr_materiales_epdm.sh.
    'tarea_3/tarea3_materiales_EPDM.py': {
        'script': 'tarea_3/tarea3_materiales.py',
        'sustituciones': [("MATERIAL = 'esferas_vidrio_0.5mm'", "MATERIAL = 'EPDM'")],
    },
    # El mismo camino elástico con la geometría de tarea3_rapido.py y tarea3_diagnostico.py (3 columnas, gap_x = 0.02 m):
    # así se puede comparar con ellas (prueba cruzada, regresion/cruzada_rapido_diagnostico.py --materiales).
    'tarea_3/tarea3_materiales_EPDM_3col.py': {
        'script': 'tarea_3/tarea3_materiales.py',
        'sustituciones': [("MATERIAL = 'esferas_vidrio_0.5mm'", "MATERIAL = 'EPDM'"),
                          ('N_cols = 4', 'N_cols = 3'), ('gap_x = 0.015', 'gap_x = 0.02')],
    },
    # Casos con variables de entorno (configuración por variables, rama config-entorno): corren el script original.
    'tarea_1/tarea_1_config.py': {
        'script': 'tarea_1/tarea_1.py', 'sustituciones': [],
        'variables': {'FREQ_RANGO': '200,800,7', 'MALLA_FACTOR': '2'},
    },
    'tarea_2/tarea_2_config.py': {
        'script': 'tarea_2/tarea_2.py', 'sustituciones': [],
        'variables': {'FREQ_RANGO': '200,800,7'},
    },
    'tarea_3/Tarea_3_config.py': {
        'script': 'tarea_3/Tarea_3.py', 'sustituciones': [],
        'variables': {'FREQ_RANGO': '500,1500,5'},
    },
    'tarea_3/tarea3_rapido_config.py': {
        'script': 'tarea_3/tarea3_rapido.py', 'sustituciones': [],
        'variables': {'NFREQ': '10', 'NOVAL': '1', 'NOSUF': '1'},
    },
}


def es_caso(nombre):
    return nombre in CASOS


def es_copia(nombre):
    """True si el caso se corre como una copia con líneas sustituidas; False si corre el script original (solo variables)."""
    return nombre in CASOS and bool(CASOS[nombre]['sustituciones'])


def variables(nombre):
    """Variables de entorno propias del caso (vacío si no tiene o no es un caso)."""
    return dict(CASOS[nombre].get('variables', {})) if nombre in CASOS else {}


def script_base(nombre):
    """Script del repo del que sale el caso (el propio nombre si no es un caso derivado)."""
    return CASOS[nombre]['script'] if nombre in CASOS else nombre


def texto(nombre):
    """Texto de la copia: el script base con las sustituciones aplicadas."""
    caso = CASOS[nombre]
    with open(os.path.join(RAIZ, caso['script']), encoding='utf-8') as fh:
        lineas = fh.read().split('\n')
    for viejo, nuevo in caso['sustituciones']:
        idx = [i for i, l in enumerate(lineas) if l == viejo]
        if len(idx) != 1:
            raise SystemExit(f'{nombre}: la línea {viejo!r} aparece {len(idx)} veces en {caso["script"]} (se esperaba 1)')
        lineas[idx[0]] = nuevo
    return '\n'.join(lineas)


def md5_texto(nombre):
    return hashlib.md5(texto(nombre).encode('utf-8')).hexdigest()


def escribir(nombre, carpeta):
    """Escribe la copia en <carpeta>/<nombre>.py y devuelve su ruta."""
    ruta = os.path.join(carpeta, os.path.basename(nombre))
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write(texto(nombre))
    return ruta


def main():
    if sys.argv[1:] == ['--listar']:
        for k, c in CASOS.items():
            print(f'{k}: {c["script"]} con ' + '; '.join(f'{v!r} -> {n!r}' for v, n in c['sustituciones'])
                  + (' variables ' + ' '.join(f'{a}={b}' for a, b in c['variables'].items()) if c.get('variables') else ''))
        return 0
    if len(sys.argv) != 3 or not es_caso(sys.argv[1]):
        print(__doc__)
        return 2
    print(escribir(sys.argv[1], sys.argv[2]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
