#!/usr/bin/env python3
"""Compara un entorno conda/micromamba instalado con la lista explícita de las referencias (regresion/entorno_explicito.txt).

Uso:
    python regresion/verificar_entorno.py [prefijo_del_entorno]

Sin argumento verifica el entorno del intérprete que lo ejecuta (sys.prefix); si ese no es un entorno conda, usa CONDA_PREFIX.
Por ejemplo, con el entorno de las referencias:
    /tmp/claude-0/mm/envs/fx_desde_yml/bin/python regresion/verificar_entorno.py
    python3 regresion/verificar_entorno.py /tmp/claude-0/mm/envs/fx_desde_yml

Compara, paquete por paquete, nombre, versión, build y md5 (lee <prefijo>/conda-meta/*.json; no necesita micromamba ni conda).
Además informa el hash del entorno con la misma definición de regresion/entorno.txt (sha256 de las líneas "url#md5" ordenadas).
Código de salida: 0 = idéntico a la lista explícita; 1 = hay diferencias (se listan todas); 2 = no se encontró el entorno o la lista.
Solo usa la biblioteca estándar.
"""
import glob
import hashlib
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
LISTA = os.path.join(AQUI, 'entorno_explicito.txt')
ENTORNO_TXT = os.path.join(AQUI, 'entorno.txt')


def hash_lineas(lineas):
    """sha256 de las líneas 'url#md5' ordenadas, cada una terminada en '\\n' (= `grep ^https | sort | sha256sum` en locale C)."""
    return hashlib.sha256(''.join(x + '\n' for x in sorted(lineas)).encode()).hexdigest()


def paquete_desde_url(url):
    """(nombre, versión, build) desde el nombre de archivo conda: <nombre>-<versión>-<build>.conda|.tar.bz2."""
    fn = url.rsplit('/', 1)[-1]
    for ext in ('.conda', '.tar.bz2'):
        if fn.endswith(ext):
            fn = fn[:-len(ext)]
    nombre, version, build = fn.rsplit('-', 2)
    return nombre, version, build


def leer_lista(ruta=LISTA):
    """{nombre: dict(version, build, md5, url)} y las líneas 'url#md5' de la lista explícita."""
    pk, lineas = {}, []
    with open(ruta, encoding='utf-8') as fh:
        for linea in fh:
            linea = linea.strip()
            if not linea.startswith('https'):
                continue
            lineas.append(linea)
            url, _, md5 = linea.partition('#')
            n, v, b = paquete_desde_url(url)
            pk[n] = {'version': v, 'build': b, 'md5': md5, 'url': url}
    return pk, lineas


def leer_instalado(prefijo):
    """{nombre: dict(version, build, md5, url)} y las líneas 'url#md5' de <prefijo>/conda-meta/*.json."""
    pk, lineas = {}, []
    for f in sorted(glob.glob(os.path.join(prefijo, 'conda-meta', '*.json'))):
        with open(f, encoding='utf-8') as fh:
            d = json.load(fh)
        if 'name' not in d:          # p. ej. conda-meta/history u otros json sin paquete
            continue
        url, md5 = d.get('url', ''), d.get('md5', '')
        pk[d['name']] = {'version': d.get('version', ''), 'build': d.get('build', ''), 'md5': md5, 'url': url}
        if url.startswith('https'):
            lineas.append(f'{url}#{md5}')
    return pk, lineas


def hash_referencia():
    try:
        with open(ENTORNO_TXT, encoding='utf-8') as fh:
            m = re.search(r'hash_entorno[^:]*:\s*([0-9a-f]{64})', fh.read())
        return m.group(1) if m else None
    except OSError:
        return None


def prefijo_por_defecto():
    if os.path.isdir(os.path.join(sys.prefix, 'conda-meta')):
        return sys.prefix
    return os.environ.get('CONDA_PREFIX') or sys.prefix


def prefijo_de_python(py):
    """Prefijo del entorno de un intérprete <prefijo>/bin/python (sin resolver enlaces: el python del entorno suele ser un enlace)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(py)))


def diferencias(prefijo):
    """Lista de diferencias (texto) entre el entorno instalado en `prefijo` y la lista explícita, y un dict con el resumen.

    Lanza FileNotFoundError si no hay conda-meta en `prefijo` o falta la lista explícita.
    """
    if not os.path.isdir(os.path.join(prefijo, 'conda-meta')):
        raise FileNotFoundError(f'no es un entorno conda (no hay conda-meta/): {prefijo}')
    ref, lineas_ref = leer_lista()
    act, lineas_act = leer_instalado(prefijo)
    difs = []
    for n in sorted(set(ref) | set(act)):
        r, a = ref.get(n), act.get(n)
        if a is None:
            difs.append(f'falta en el entorno: {n} {r["version"]} {r["build"]} (md5 {r["md5"]})')
            continue
        if r is None:
            difs.append(f'sobra en el entorno (no está en la lista): {n} {a["version"]} {a["build"]} (md5 {a["md5"]})')
            continue
        campos = [f'{k}: lista {r[k]} / entorno {a[k]}' for k in ('version', 'build', 'md5') if r[k] != a[k]]
        if campos:
            difs.append(f'{n}: ' + '; '.join(campos))
    resumen = {'prefijo': prefijo, 'n_lista': len(ref), 'n_entorno': len(act),
               'hash_lista': hash_lineas(lineas_ref), 'hash_entorno': hash_lineas(lineas_act), 'hash_referencias': hash_referencia()}
    return difs, resumen


def aviso_entorno(prefijo, contexto):
    """Para comparar.py / comparar_tarea5.py: imprime una línea de estado o un AVISO (nunca falla ni cambia el código de salida)."""
    try:
        difs, res = diferencias(prefijo)
    except Exception as e:  # noqa: BLE001 - es solo un aviso
        print(f'AVISO ({contexto}): no se pudo verificar el entorno {prefijo}: {e}')
        print('       Las tolerancias de 1e-10 se midieron con el entorno de regresion/entorno_explicito.txt.')
        return False
    if not difs:
        print(f'entorno ({contexto}): {prefijo} = regresion/entorno_explicito.txt ({res["n_lista"]} paquetes, hash {res["hash_entorno"][:8]}…)')
        return True
    print(f'AVISO ({contexto}): el entorno {prefijo} NO es el de las referencias '
          f'({len(difs)} diferencias con regresion/entorno_explicito.txt; hash {res["hash_entorno"][:8]}… en vez de {res["hash_lista"][:8]}…).')
    for d in difs[:10]:
        print(f'       - {d}')
    if len(difs) > 10:
        print(f'       … y {len(difs) - 10} más (lista completa: python3 regresion/verificar_entorno.py {prefijo})')
    print('       La comparación sigue, pero las tolerancias (piso de ruido 0) se midieron con el entorno de las referencias:')
    print('       una falla puede deberse al entorno y no al código.')
    return False


def main():
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] in ('-h', '--help')):
        print(__doc__)
        return 2
    prefijo = os.path.abspath(sys.argv[1]) if len(sys.argv) == 2 else prefijo_por_defecto()
    try:
        difs, res = diferencias(prefijo)
    except FileNotFoundError as e:
        print(f'ERROR: {e}')
        return 2
    print(f'entorno:          {res["prefijo"]}')
    print(f'paquetes:         {res["n_entorno"]} en el entorno, {res["n_lista"]} en regresion/entorno_explicito.txt')
    print(f'hash del entorno: {res["hash_entorno"]}')
    print(f'hash de la lista: {res["hash_lista"]}')
    if res['hash_referencias'] and res['hash_referencias'] != res['hash_lista']:
        print(f'AVISO: la lista explícita no da el hash de regresion/entorno.txt ({res["hash_referencias"]})')
    if not difs:
        print('ENTORNO OK: idéntico a regresion/entorno_explicito.txt (nombre, versión, build y md5 de todos los paquetes)')
        return 0
    print(f'ENTORNO DISTINTO: {len(difs)} diferencias con regresion/entorno_explicito.txt')
    for d in difs:
        print(f'  - {d}')
    print('Las tolerancias de la regresión (1e-10, piso de ruido 0) se midieron con el entorno de la lista explícita.')
    print('Recrear: micromamba create -y -p <ruta> -f regresion/entorno_explicito.txt')
    return 1


if __name__ == '__main__':
    sys.exit(main())
