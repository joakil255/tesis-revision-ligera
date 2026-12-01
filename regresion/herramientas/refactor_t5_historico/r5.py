"""R5: un solo procesamiento ISO 10534-2 (reflexion) en lugar de calc_R_1 + R_A. Uso: python3 r5.py <Tarea_5.py>"""
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8').read()
reps = [
("""def calc_R_1(p1, p2, f_):
    \"\"\"Procesamiento de dos micrófonos (idéntico a Tarea_4.py).\"\"\"
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * f_ / c0
        H_ = p2 / (p1 + 1e-15)
        return (H_ - np.exp(-1j * k_ * geo.sep_mic)) / (np.exp(1j * k_ * geo.sep_mic) - H_) * np.exp(2j * k_ * geo.x_1)
""",
"""def reflexion(p1, p2, f, geo):
    \"\"\"Procesamiento ISO 10534-2 de dos micrófonos (idéntico a Tarea_4.py): devuelve (H12, R), con R referida al plano x_front.
    Acepta escalares (sensibilidades, controles F1) o arreglos (barridos): mismas operaciones en los dos casos.\"\"\"
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * f / c0
        H12 = p2 / (p1 + 1e-15)
        R = (H12 - np.exp(-1j * k_ * geo.sep_mic)) / (np.exp(1j * k_ * geo.sep_mic) - H12) * np.exp(2j * k_ * geo.x_1)
        return H12, R


def absorcion(R):
    \"\"\"A = 1 - |R|^2.\"\"\"
    return 1 - np.abs(R)**2
"""),
("""    def __init__(self, cfg, geo, comm):
        self.comm = comm
""", """    def __init__(self, cfg, geo, comm):
        self.comm, self.geo = comm, geo
"""),
("""                R0 = calc_R_1(p1, p2, f)
""", """                R0 = reflexion(p1, p2, f, self.geo)[1]
"""),
("""                    dRc[key][i] = calc_R_1(p1 + d1, p2 + d2, f) - R0
""", """                    dRc[key][i] = reflexion(p1 + d1, p2 + d2, f, self.geo)[1] - R0
"""),
("""def R_A(p1, p2):
    with np.errstate(divide='ignore', invalid='ignore'):
        k_air = 2 * np.pi * cfg.freq / c0
        H12 = p2 / (p1 + 1e-15)
        R = (H12 - np.exp(-1j * k_air * geo.sep_mic)) / (np.exp(1j * k_air * geo.sep_mic) - H12) * np.exp(2j * k_air * geo.x_1)
        return H12, R, 1 - np.abs(R)**2
H12, R_m, A_m = R_A(p_mic1_arr, p_mic2_arr)
""", """H12, R_m = reflexion(p_mic1_arr, p_mic2_arr, cfg.freq, geo)
A_m = absorcion(R_m)
"""),
("""            Ac.append(1 - abs(calc_R_1(q1, q2, cfg.freq[i_]))**2)
""", """            Ac.append(1 - abs(reflexion(q1, q2, cfg.freq[i_], geo)[1])**2)
"""),
("""        casos_F3[nombre] = R_A(a1, a2)[2]
""", """        casos_F3[nombre] = absorcion(reflexion(a1, a2, cfg.freq, geo)[1])
"""),
]
for a, b in reps:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
assert 'calc_R_1' not in s and 'R_A(' not in s
open(p, 'w', encoding='utf-8').write(s)
print('R5 aplicado a', p)
