"""Renombra identificadores en código Python usando tokenize: solo tokens NAME de código (no strings, no comentarios, no atributos x.nombre,
no argumentos con nombre f(nombre=...)). Dentro de f-strings, solo los nombres dentro de {...} (Python >= 3.12 tokeniza f-strings)."""
import io
import keyword
import tokenize


def renombrar(src, mapa, desde_linea=1, hasta_linea=10**9, excluir=()):
    """mapa: {nombre: reemplazo}. excluir: lista de (linea_ini, linea_fin) que no se tocan."""
    toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    cambios = []
    prof = 0
    for i, t in enumerate(toks):
        if t.type == tokenize.OP and t.string in '([{':
            prof += 1
        elif t.type == tokenize.OP and t.string in ')]}':
            prof -= 1
        if t.type != tokenize.NAME or t.string not in mapa or keyword.iskeyword(t.string):
            continue
        ln = t.start[0]
        if not (desde_linea <= ln <= hasta_linea) or any(a <= ln <= b for a, b in excluir):
            continue
        prev = toks[i - 1] if i else None
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if prev is not None and prev.type == tokenize.OP and prev.string == '.':
            continue                                     # atributo
        if nxt is not None and nxt.type == tokenize.OP and nxt.string == '=' and prof > 0:
            continue                                     # argumento con nombre
        cambios.append((t.start, t.end, mapa[t.string]))
    lineas = src.split('\n')
    for (l0, c0), (l1, c1), nuevo in sorted(cambios, reverse=True):
        assert l0 == l1
        s = lineas[l0 - 1]
        lineas[l0 - 1] = s[:c0] + nuevo + s[c1:]
    return '\n'.join(lineas), len(cambios)
