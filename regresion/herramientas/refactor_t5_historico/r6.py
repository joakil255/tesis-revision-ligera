"""R6: validaciones F1-F5 y E en funciones (mismas líneas impresas, mismo orden). Uso: python3 r6.py <Tarea_5.py>"""
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def bloque(ini, fin):
    i0 = s.index(ini)
    i1 = s.index(fin, i0)
    return i0, i1, s[i0:i1]


def indentar(txt, n=4):
    return '\n'.join((' ' * n + ln if ln.strip() else ln) for ln in txt.split('\n'))


# ---- F5: avisos_validez() -> avisos_validez(cfg, geo)
a = 'def avisos_validez():\n'
assert s.count(a) == 1
s = s.replace(a, 'def avisos_validez(cfg, geo):\n')
a = '\navisos_validez()\n'
assert s.count(a) == 1
s = s.replace(a, '\navisos_validez(cfg, geo)\n')

# ---- quitar nF de nivel de módulo (solo lo usaba F1)
a = "nF = len(cfg.freq)\nif cfg.informe_tiempos:\n"
assert s.count(a) == 1
s = s.replace(a, "if cfg.informe_tiempos:\n")

# ---- F1
i0, i1, b = bloque("# ===================== F1: CONTROLES DE ENERGÍA =====================\n",
                   "# ===================== F2: FEM capa1d vs TMM")
cuerpo = b.split('if cfg.control_energia:\n', 1)[1].rstrip('\n')
assert cuerpo.startswith('    alpha_inf_ctrl')
f1 = ('# ===================== F1: CONTROLES DE ENERGÍA =====================\n'
      'def control_energia(cfg, geo, sis, rho_poro, phi_mat):\n'
      '    """F1: el mismo sistema con un fluido sin pérdidas y con columnas de aire, en 3 frecuencias: A debe ser ~0."""\n'
      '    nF = len(cfg.freq)\n'
      + cuerpo + '\n\n\n'
      'if cfg.control_energia:\n'
      '    control_energia(cfg, geo, sis, rho_poro, phi_mat)\n\n')
s = s[:i0] + f1 + s[i1:]

# ---- F2
i0, i1, b = bloque("# ===================== F2: FEM capa1d vs TMM", "# ===================== F3:")
cab = b.split('\n', 1)[0] + '\n'
cuerpo = b.split("if cfg.geometria == 'capa1d':\n", 1)[1].rstrip('\n')
f2 = (cab + 'def validacion_capa1d(cfg, geo, fluido, phi_mat, R_m, A_m):\n'
      '    """F2: en capa1d, FEM contra la matriz de transferencia 1D con el mismo fluido equivalente (verifica el ensamblaje)."""\n'
      + cuerpo + '\n\n\n'
      "if cfg.geometria == 'capa1d':\n"
      '    validacion_capa1d(cfg, geo, fluido, phi_mat, R_m, A_m)\n\n')
s = s[:i0] + f2 + s[i1:]

# ---- F3
i0, i1, b = bloque("# ===================== F3:", "# ===================== F4: PASIVIDAD =====================\n")
cab = b.split('\n', 1)[0] + '\n'
cuerpo = b.split('\n', 1)[1].rstrip('\n')
assert cuerpo.startswith('casos_F3 = {}\n')
cuerpo = cuerpo.replace('verbose=(rank == 0)', 'verbose=(sis.comm.rank == 0)')
f3 = (cab + 'def comparar_cierres(cfg, geo, sis, phi_mat, A_m):\n'
      '    """F3: absorción con película elástica, rígida y sin películas (misma figura). Devuelve {caso: A(f)} o {} si no aplica."""\n'
      + indentar(cuerpo) + '\n    return casos_F3\n\n\n'
      'casos_F3 = comparar_cierres(cfg, geo, sis, phi_mat, A_m)\n\n')
s = s[:i0] + f3 + s[i1:]

# ---- F4 y E
i0, i1, b = bloque("# ===================== F4: PASIVIDAD =====================\n",
                   "# ===================== ERRORES, CSV Y GRÁFICOS (solo rango 0) =====================\n")
cuerpo = b.split('\n', 1)[1].rstrip('\n')
assert cuerpo.startswith('pas_ok = ')
f4 = ('# ===================== F4: PASIVIDAD y E: Re H > 0 =====================\n'
      'def pasividad(cfg, A_m, rho_poro):\n'
      '    """F4: 0 <= A <= 1; E: Re(j w rho) > 0. Imprime las dos líneas y devuelve el estado de F4."""\n'
      + indentar(cuerpo) + '\n    return pas_ok\n\n\n'
      'pas_ok = pasividad(cfg, A_m, rho_poro)\n\n')
s = s[:i0] + f4 + s[i1:]
open(p, 'w', encoding='utf-8').write(s)
print('R6 aplicado a', p)
