"""Diff de dos versiones de un script Python a nivel de tokens (tokenize): lista los tokens que cambian, separando textos (STRING y partes
de f-strings), comentarios y código. Sirve para auditar un cambio de salida intencional (p. ej. el renombre de columnas de la Etapa 3 de
tarea_5/HOJA_DE_RUTA_REFACTOR.md): debe cambiar solo lo previsto.
Uso: python3 regresion/herramientas/diff_tokens.py <viejo.py> <nuevo.py>      (o <ref_git>:<ruta> para leer de git, p. ej. HEAD:tarea_5/Tarea_5.py)
"""
import difflib
import io
import subprocess
import sys
import tokenize

TEXTO = {tokenize.STRING} | {getattr(tokenize, n) for n in ('FSTRING_START', 'FSTRING_MIDDLE', 'FSTRING_END') if hasattr(tokenize, n)}
IGNORAR = {tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}


def leer(arg):
    if ':' in arg and not arg.startswith('/'):
        return subprocess.run(['git', 'show', arg], capture_output=True, text=True, check=True).stdout
    return open(arg, encoding='utf-8').read()


def tokens(src):
    return [(t.type, t.string, t.start[0]) for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type not in IGNORAR]


def clase(tipo):
    return 'texto' if tipo in TEXTO else ('comentario' if tipo == tokenize.COMMENT else 'codigo')


def main(a, b):
    ta, tb = tokens(leer(a)), tokens(leer(b))
    sm = difflib.SequenceMatcher(a=[(t, s) for t, s, _ in ta], b=[(t, s) for t, s, _ in tb], autojunk=False)
    n = {'texto': 0, 'comentario': 0, 'codigo': 0}
    for op, i0, i1, j0, j1 in sm.get_opcodes():
        if op == 'equal':
            continue
        viejos, nuevos = ta[i0:i1], tb[j0:j1]
        for t in viejos + nuevos:
            n[clase(t[0])] += 1
        lin = f'{viejos[0][2] if viejos else "-"} -> {nuevos[0][2] if nuevos else "-"}'
        print(f'[{op}] líneas {lin}')
        for t, s, _ in viejos:
            print(f'    - {clase(t):10s} {s!r}')
        for t, s, _ in nuevos:
            print(f'    + {clase(t):10s} {s!r}')
    print(f'tokens cambiados (viejos + nuevos): {n}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
