#!/usr/bin/env python3
"""Etapa 3: aplica a los scripts los cambios aprobados por el usuario (regresion/PROPUESTA_COLUMNAS_UNIDADES.md).

Cada reemplazo exige que el texto original aparezca EXACTAMENTE una vez (si no, se detiene sin escribir nada).
Uso:
    python3 regresion/etapa3_parches.py <dir_destino>     escribe las versiones modificadas en <dir_destino>/<ruta> (para revisar)
    python3 regresion/etapa3_parches.py --aplicar         sobrescribe los archivos del repo
"""
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARCA = '[regresión]'

# ---------------------------------------------------------------- unidades de los parámetros nominales (sección B)
UNIDADES_NOMINAL = ("{'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', "
                    "'rho1': 'kg/m^3', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', "
                    "'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa', 'a': 'm', 'eta': 'Pa.s', "
                    "'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}")


class Parche:
    def __init__(self, ruta):
        self.ruta = ruta
        with open(os.path.join(RAIZ, ruta), encoding='utf-8') as fh:
            self.original = fh.read()
        self.texto = self.original

    def reemplazar(self, viejo, nuevo):
        n = self.texto.count(viejo)
        if n != 1:
            raise SystemExit(f'{self.ruta}: el texto aparece {n} veces (se esperaba 1):\n{viejo}')
        self.texto = self.texto.replace(viejo, nuevo)

    def reemplazar_linea(self, patron, funcion):
        """patron: regex de UNA línea completa (con grupo 'ind' = sangría). funcion(match) -> texto nuevo."""
        ms = list(re.finditer(patron, self.texto, flags=re.M))
        if len(ms) != 1:
            raise SystemExit(f'{self.ruta}: el patrón aparece {len(ms)} veces (se esperaba 1): {patron}')
        m = ms[0]
        self.texto = self.texto[:m.start()] + funcion(m) + self.texto[m.end():]

    def agregar_al_final(self, bloque):
        sep = '' if self.texto.endswith('\n') else '\n'
        self.texto = self.texto + sep + bloque


# ---------------------------------------------------------------- variantes con CSV (secciones A, B, C)
def renombres_y_zs(p, nombre_R, zc=None):
    """Renombra columnas y parámetros (A, B) y agrega Z_s, z_s (C) antes de escribir el CSV de resultados.
    zc: (rho_eq, K_eq) como texto, para agregar Zc y kc en el mismo bloque."""
    p.reemplazar_linea(r"^(?P<ind>[ \t]*)datos = \{'f_Hz': freq\}$",
                       lambda m: f"{m['ind']}_UNID = {{'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}}   # {MARCA} unidades de las series\n"
                                 f"{m['ind']}datos = {{'f [Hz]': freq}}")
    for parte, expr in (('Re', 'arr.real'), ('Im', 'arr.imag'), ('abs', 'np.abs(arr)')):
        p.reemplazar(f"datos[f'{{nombre}}_{parte}'] = {expr}", f"datos[f'{{nombre}}_{parte} [{{_UNID[nombre]}}]'] = {expr}")
    p.reemplazar_linea(r"^(?P<ind>[ \t]*)for k_, v_ in nominal\.items\(\):$",
                       lambda m: f"{m['ind']}UNIDADES_NOMINAL = {UNIDADES_NOMINAL}   # {MARCA}\n{m.group(0)}")
    p.reemplazar("parametros[f'{k_} (nominal)'] = ", "parametros[f'{k_} (nominal) [{UNIDADES_NOMINAL[k_]}]'] = ")

    def bloque_zs(m):
        ind = m['ind']
        s = (f"{ind}# {MARCA} impedancia de superficie en el plano x_front (cara de la muestra), con la R ya calculada\n"
             f"{ind}_Zs = rho0 * c0 * (1 + {nombre_R}) / (1 - {nombre_R})\n"
             f"{ind}datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag\n"
             f"{ind}datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag\n")
        if zc:
            s += (f"{ind}# {MARCA} impedancia característica y número de onda del fluido equivalente (los rho_eq, K_eq de la forma débil)\n"
                  f"{ind}_Zc = np.sqrt({zc[0]} * {zc[1]}); _kc = 2 * np.pi * freq * np.sqrt({zc[0]} / {zc[1]})\n"
                  f"{ind}datos['Zc_Re [Pa.s/m]'] = _Zc.real; datos['Zc_Im [Pa.s/m]'] = _Zc.imag\n"
                  f"{ind}datos['kc_Re [1/m]'] = _kc.real; datos['kc_Im [1/m]'] = _kc.imag\n")
        return s + m.group(0)
    p.reemplazar_linea(r"^(?P<ind>[ \t]*)pd\.DataFrame\(datos\)\.to_csv\(.*$", bloque_zs)


def parche_err(p):
    """Descomenta el bloque de sensibilidades (aprobado) y verifica que queda idéntico al de tarea3_diagnostico.py."""
    ini = '#if CALCULAR_ERRORES:\n'
    fin = "#    banda_A = (datos['A_inf [-]'], datos['A_sup [-]'])\n"
    i0 = p.texto.index(ini); i1 = p.texto.index(fin) + len(fin)
    lineas = p.texto[i0:i1].split('\n')
    nuevas = []
    for ln in lineas:
        if ln.startswith('#'):
            ln = ln[1:]
        elif ln.startswith(' #'):           # una línea venía comentada con un espacio antes del '#'
            ln = ' ' + ln[2:]
        nuevas.append(ln)
    bloque = '\n'.join(nuevas)
    with open(os.path.join(RAIZ, 'tarea_3/tarea3_diagnostico.py'), encoding='utf-8') as fh:
        diag = fh.read()
    j0 = diag.index('if CALCULAR_ERRORES:\n    # Verificación')
    j1 = diag.index("    banda_A = (datos['A_inf [-]'], datos['A_sup [-]'])\n") + len("    banda_A = (datos['A_inf [-]'], datos['A_sup [-]'])\n")
    sin_vacias = lambda t: [ln for ln in t.split('\n') if ln.strip()]   # el '#' solo del original queda como línea vacía
    if sin_vacias(bloque) != sin_vacias(diag[j0:j1]):
        import difflib
        print(''.join(difflib.unified_diff(diag[j0:j1].splitlines(True), bloque.splitlines(True), 'diagnostico', 'err descomentado')))
        raise SystemExit('tarea3_err.py: el bloque descomentado NO es idéntico al de tarea3_diagnostico.py')
    p.texto = p.texto[:i0] + bloque + p.texto[i1:]


def parche_materiales(p):
    renombres_y_zs(p, 'R_m')
    viejo = "                  'K_eq_Re [Pa]': np.real(K_eq_n) * np.ones(len(freq)), 'K_eq_Im [Pa]': np.imag(K_eq_n) * np.ones(len(freq))}\n"
    p.reemplazar(viejo, viejo +
                 f"    # {MARCA} impedancia característica y número de onda del fluido equivalente (los rho_eq, K_eq de la forma débil)\n"
                 "    _Zc = np.sqrt(rho_eq_n * K_eq_n) * np.ones(len(freq)); _kc = 2 * np.pi * freq * np.sqrt(rho_eq_n / K_eq_n)\n"
                 "    extra_cols.update({'Zc_Re [Pa.s/m]': _Zc.real, 'Zc_Im [Pa.s/m]': _Zc.imag, 'kc_Re [1/m]': _kc.real, 'kc_Im [1/m]': _kc.imag})\n")


def parche_biot(p):
    renombres_y_zs(p, 'R_m')
    # unidades de los coeficientes de Biot y de las bandas (aprobado por el usuario, 2026-11-10)
    p.reemplazar_linea(r"^(?P<ind>[ \t]*)for k_ in \('rho11', 'rho12', 'rho22', 'P', 'Q', 'R', 'gam', 'rho_t', 'K_f', 'rho_eq'\):$",
                       lambda m: f"{m['ind']}_UB = {{'rho11': 'kg/m^3', 'rho12': 'kg/m^3', 'rho22': 'kg/m^3', 'P': 'Pa', 'Q': 'Pa', 'R': 'Pa', "
                                 f"'gam': '-', 'rho_t': 'kg/m^3', 'K_f': 'Pa', 'rho_eq': 'kg/m^3'}}   # {MARCA} unidades\n{m.group(0)}")
    p.reemplazar("extra_cols[f'Biot_{k_}_Re'] =", "extra_cols[f'Biot_{k_}_Re [{_UB[k_]}]'] =")
    p.reemplazar("extra_cols[f'Biot_{k_}_Im'] =", "extra_cols[f'Biot_{k_}_Im [{_UB[k_]}]'] =")
    for b in ("'bandas_marco_rigido_licito'", "'bandas_limp_Kc/Kf<0.05'", "'bandas_limp_Kc/Kf<0.2_umbral_no_verificado'"):
        p.reemplazar(b + ': bandas(', b[:-1] + " [Hz]': bandas(")
    viejo = "extra_cols['FSI [-]'] = FSI\n"
    p.reemplazar(viejo, viejo +
                 f"# {MARCA} Zc y kc del fluido de los poros con MARCO RÍGIDO (JCAL, bc.fluido_poros), por volumen total: rho_g = rho_eq/phi, K_g = K_f/phi\n"
                 "_rho_p = np.array([c['rho_eq'] for c in cfs]); _K_p = np.array([c['K_f'] for c in cfs])\n"
                 "_Zc = np.sqrt(_rho_p * _K_p) / nominal['phi']; _kc = w_arr * np.sqrt(_rho_p / _K_p)\n"
                 "extra_cols.update({'Zc_marco_rigido_Re [Pa.s/m]': _Zc.real, 'Zc_marco_rigido_Im [Pa.s/m]': _Zc.imag,\n"
                 "                   'kc_marco_rigido_Re [1/m]': _kc.real, 'kc_marco_rigido_Im [1/m]': _kc.imag})\n")


# ---------------------------------------------------------------- lectores (sección E)
def parche_validacion_biot(p):
    p.reemplazar("def leer_nominal(csv_param):\n    d = pd.read_csv(csv_param)\n    v = dict(zip(d['parametro'], d['valor']))\n",
                 "def columna(df, *nombres):   # " + MARCA + " acepta los nombres nuevos (con unidad) y los antiguos\n"
                 "    for n in nombres:\n"
                 "        if n in df.columns:\n"
                 "            return df[n].values\n"
                 "    raise KeyError(f'ninguna de las columnas {nombres} está en el CSV')\n\n"
                 "def leer_nominal(csv_param):\n    d = pd.read_csv(csv_param)\n    v = dict(zip(d['parametro'], d['valor']))\n"
                 "    v = {(k.split(' (nominal)')[0] + ' (nominal)' if ' (nominal)' in k else k): x for k, x in v.items()}   # " + MARCA + " quita la unidad\n")
    p.reemplazar("        f = res['f_Hz'].values\n        R_fem = res['R_Re'].values + 1j * res['R_Im'].values\n",
                 "        f = columna(res, 'f [Hz]', 'f_Hz')\n        R_fem = columna(res, 'R_Re [-]', 'R_Re') + 1j * columna(res, 'R_Im [-]', 'R_Im')\n")
    p.reemplazar("    Rg = g['R_Re'].values + 1j * g['R_Im'].values\n",
                 "    Rg = columna(g, 'R_Re [-]', 'R_Re') + 1j * columna(g, 'R_Im [-]', 'R_Im')\n")
    p.reemplazar("        Rb = b['R_Re'].values + 1j * b['R_Im'].values\n",
                 "        Rb = columna(b, 'R_Re [-]', 'R_Re') + 1j * columna(b, 'R_Im [-]', 'R_Im')\n")
    p.reemplazar("        res[fac] = r['R_Re'].values + 1j * r['R_Im'].values\n",
                 "        res[fac] = columna(r, 'R_Re [-]', 'R_Re') + 1j * columna(r, 'R_Im [-]', 'R_Im')\n")


def parche_comparar_tmm(p):
    p.reemplazar("df = pd.read_csv(csv_path)\nf = df['f_Hz'].values\n",
                 "df = pd.read_csv(csv_path)\n"
                 "def columna(*nombres):   # " + MARCA + " acepta los nombres nuevos (con unidad) y los antiguos\n"
                 "    return df[next(n for n in nombres if n in df.columns)].values\n"
                 "f = columna('f [Hz]', 'f_Hz')\n")
    p.reemplazar("R_f = df['R_Re'].values + 1j*df['R_Im'].values\n",
                 "R_f = columna('R_Re [-]', 'R_Re') + 1j*columna('R_Im [-]', 'R_Im')\n")


# ---------------------------------------------------------------- bloques agregados al final (tarea_1, tarea_2, Tarea_3)
SENS_POST = '''
def _post_sens(R_nom, R_pert, idx, freq_full):
    """Misma combinación que las variantes: perturbación +1 sigma de cada parámetro, suma cuadrática, interpolada a todo el barrido."""
    A_nom = 1 - np.abs(R_nom)**2
    var = {k: 0.0 for k in ('R_Re', 'R_Im', 'R_abs', 'R_cplx', 'A')}
    col = {}
    for key, Ri in R_pert.items():
        dR = Ri - R_nom
        dRabs = np.abs(Ri) - np.abs(R_nom)
        dA = (1 - np.abs(Ri)**2) - A_nom
        var['R_Re'] = var['R_Re'] + dR.real**2
        var['R_Im'] = var['R_Im'] + dR.imag**2
        var['R_abs'] = var['R_abs'] + dRabs**2
        var['R_cplx'] = var['R_cplx'] + np.abs(dR)**2
        var['A'] = var['A'] + dA**2
        col[f'dR_abs_por_{key}(+1sigma) [-]'] = np.interp(freq_full, freq_full[idx], dRabs)
        col[f'dA_por_{key}(+1sigma) [-]'] = np.interp(freq_full, freq_full[idx], dA)
    sd = {k: np.interp(freq_full, freq_full[idx], np.sqrt(v)) for k, v in var.items()}
    col['R_Re_err_std [-]'] = sd['R_Re']; col['R_Im_err_std [-]'] = sd['R_Im']
    col['R_abs_err_std [-]'] = sd['R_abs']; col['R_complejo_err_std [-]'] = sd['R_cplx']
    col['A_err_std [-]'] = sd['A']
    return col, sd
'''

BLOQUE_T1 = f'''
# ===================== {MARCA} SALIDA CSV (agregado al final; no cambia nada de lo anterior) =====================
# En el tubo vacío no hay muestra ni micrófonos: R, A y Z no aplican. Se guarda la presión en la pared de fondo.
_p_back = np.asarray(p_back)
pd.DataFrame({{'f [Hz]': freq, 'p_fondo_Re [Pa]': _p_back.real, 'p_fondo_Im [Pa]': _p_back.imag, 'p_fondo_abs [Pa]': np.abs(_p_back)}}).to_csv(
    'resultados_tarea1.csv', index=False, float_format='%.10e', encoding='utf-8')
print(f'CSV guardado: resultados_tarea1.csv ({{len(freq)}} filas)')
'''

BLOQUE_T2 = f'''
# ===================== {MARCA} CSV, IMPEDANCIAS Y SENSIBILIDAD (agregado al final; no cambia nada de lo anterior) =====================
import pandas as pd
{SENS_POST}
def _jcal(w_val, par):
    """Mismas expresiones JCAL del bucle principal (copia literal), con los parámetros de 'par'."""
    rho0, phi, sigma_flow, alpha_inf = par['rho0'], par['phi'], par['sigma'], par['alpha_inf']
    Lambda_v, Lambda_t = par['Lambda'], par['Lambda_p']
    G_v = np.sqrt(1 + 1j * w_val * (2 * rho0 * alpha_inf * eta_air) / (sigma_flow**2 * phi**2 * Lambda_v**2))
    rho_eff = rho0 * alpha_inf * (1 + (sigma_flow * phi) / (1j * w_val * rho0 * alpha_inf) * G_v)
    G_t = np.sqrt(1 + 1j * w_val * (rho0 * Pr * Lambda_t**2) / (16 * eta_air))
    K_eff = (gamma_air * P0) / (gamma_air - (gamma_air - 1) / (1 + (8 * eta_air) / (1j * w_val * rho0 * Pr * Lambda_t**2) * G_t))
    return rho_eff / phi, K_eff / phi

def _barrido(par, idx):
    """Mismas formas, ensamblado, solver y sondas que el barrido principal, con los parámetros de 'par' (frecuencias freq[idx])."""
    rho0, c0 = par['rho0'], par['c0']
    F_air_ = ((1.0 / rho0) * ufl.inner(ufl.grad(p), ufl.grad(q)) -
              (omega_c**2 / (rho0 * c0**2)) * ufl.inner(p, q)) * dx(AIR)
    F_porous_ = ((1.0 / rho_c_ufl) * ufl.inner(ufl.grad(p), ufl.grad(q)) -
                 (omega_c**2 / K_c_ufl) * ufl.inner(p, q)) * dx(POROUS)
    a_form_ = fem.form(F_air_ + F_porous_)
    L_form_ = fem.form(1j * omega_c * rho0 * ufl.inner(vn_c, q) * ds(INLET))
    o1, o2 = [], []
    for f in freq[idx]:
        w_val = 2 * np.pi * f
        omega_c.value = w_val
        rho_eq, K_eq = _jcal(w_val, par)
        rho_c_ufl.value = rho_eq
        K_c_ufl.value = K_eq
        A = assemble_matrix(a_form_)
        A.assemble()
        b = assemble_vector(L_form_)
        b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        solver = PETSc.KSP().create(domain.comm)
        solver.setOperators(A)
        solver.setType(PETSc.KSP.Type.PREONLY)
        solver.getPC().setType(PETSc.PC.Type.LU)
        solver.getPC().setFactorSolverType("mumps")
        solver.solve(b, ph.x.petsc_vec)
        ph.x.scatter_forward()
        o1.append(probe(ph, pt_mic1)[0]); o2.append(probe(ph, pt_mic2)[0])
        solver.destroy(); A.destroy(); b.destroy()
    return np.asarray(o1), np.asarray(o2)

def _calc_R(p1, p2, freqs):
    """Mismo procesamiento de dos micrófonos de arriba (c0 nominal)."""
    k_ = 2 * np.pi * freqs / c0
    H_ = p2 / p1
    return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)

nominal = {{'phi': phi, 'sigma': sigma_flow, 'alpha_inf': alpha_inf, 'Lambda': Lambda_v, 'Lambda_p': Lambda_t, 'rho0': rho0, 'c0': c0}}
incert = {{'phi': 0.03, 'sigma': 0.10, 'alpha_inf': 0.05, 'Lambda': 0.10, 'Lambda_p': 0.10, 'rho0': 0.005, 'c0': 0.003}}   # 1 sigma relativa (aprobado)
idx_s = np.arange(len(freq))      # sensibilidad en todas las frecuencias

_UNID = {{'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}}
datos = {{'f [Hz]': freq}}
for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr), ('H12', H12), ('R', R_m)):
    datos[f'{{nombre}}_Re [{{_UNID[nombre]}}]'] = arr.real
    datos[f'{{nombre}}_Im [{{_UNID[nombre]}}]'] = arr.imag
    datos[f'{{nombre}}_abs [{{_UNID[nombre]}}]'] = np.abs(arr)
datos['A [-]'] = A_m
_Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)        # impedancia de superficie en x_front (cara del poroso)
datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag
_eq = [_jcal(2 * np.pi * f, nominal) for f in freq]          # rho_eq, K_eq por volumen total (los de la forma débil)
_rho = np.array([e[0] for e in _eq]); _K = np.array([e[1] for e in _eq])
datos['rho_eq_Re [kg/m^3]'] = _rho.real; datos['rho_eq_Im [kg/m^3]'] = _rho.imag
datos['K_eq_Re [Pa]'] = _K.real; datos['K_eq_Im [Pa]'] = _K.imag
_Zc = np.sqrt(_rho * _K); _kc = 2 * np.pi * freq * np.sqrt(_rho / _K)
datos['Zc_Re [Pa.s/m]'] = _Zc.real; datos['Zc_Im [Pa.s/m]'] = _Zc.imag
datos['kc_Re [1/m]'] = _kc.real; datos['kc_Im [1/m]'] = _kc.imag

print("Sensibilidades: línea base con el mismo código de las perturbaciones...")
_q1, _q2 = _barrido(nominal, idx_s)
_dif = max(np.max(np.abs(_q1 - p_mic1_arr[idx_s]) / np.abs(p_mic1_arr[idx_s])), np.max(np.abs(_q2 - p_mic2_arr[idx_s]) / np.abs(p_mic2_arr[idx_s])))
print(f"Verificación: la línea base de sensibilidad reproduce el barrido principal con diferencia relativa máx = {{_dif:.2e}}")
verif_ok = _dif < 1e-10
if not verif_ok:
    print("ADVERTENCIA: la línea base de sensibilidad NO reproduce el barrido principal (> 1e-10); no se escriben las sensibilidades.")
else:
    R_nom_s = _calc_R(_q1, _q2, freq[idx_s])
    R_pert = {{}}
    for key in incert:
        val = dict(nominal); val[key] = nominal[key] * (1 + incert[key])
        R_pert[key] = _calc_R(*_barrido(val, idx_s), freq[idx_s])
        print(f"  [{{key}}] listo")
    _col, _sd = _post_sens(R_nom_s, R_pert, idx_s, freq)
    datos.update(_col)
    datos['R_abs_inf [-]'] = np.clip(np.abs(R_m) - _sd['R_abs'], 0, 1)
    datos['R_abs_sup [-]'] = np.clip(np.abs(R_m) + _sd['R_abs'], 0, 1)
    datos['A_inf [-]'] = np.clip(A_m - _sd['A'], 0, 1)
    datos['A_sup [-]'] = np.clip(A_m + _sd['A'], 0, 1)

pd.DataFrame(datos).to_csv('resultados_tarea2.csv', index=False, float_format='%.10e', encoding='utf-8')
UNIDADES_NOMINAL = {UNIDADES_NOMINAL}
parametros = {{'h_tube [m]': h_tube, 'L_air [m]': L_air, 'd_porous [m]': d_porous, 'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1,
              'v_n [m/s]': v_n, 'meshsize_air [m]': meshsize_air, 'meshsize_porous [m]': meshsize_porous,
              'eta_air [Pa.s]': eta_air, 'gamma_air [-]': gamma_air, 'P0 [Pa]': P0, 'Pr [-]': Pr,
              'verificacion_linea_base_sensibilidad [-]': _dif}}
for k_, v_ in nominal.items():
    parametros[f'{{k_}} (nominal) [{{UNIDADES_NOMINAL[k_]}}]'] = v_
for k_inc, v_inc in incert.items():
    parametros[f'incert_rel_{{k_inc}} [-]'] = v_inc
pd.DataFrame({{'parametro': list(parametros.keys()), 'valor': list(parametros.values())}}).to_csv(
    'parametros_tarea2.csv', index=False, float_format='%.10e', encoding='utf-8')
print(f'CSV guardados: resultados_tarea2.csv ({{len(freq)}} filas, {{len(datos)}} columnas) y parametros_tarea2.csv')
'''

BLOQUE_T3 = f'''
# ===================== {MARCA} CSV, IMPEDANCIA Y SENSIBILIDAD (agregado al final; no cambia nada de lo anterior) =====================
import pandas as pd
{SENS_POST}
def _barrido(par, idx):
    """Mismas formas, ensamblado, condiciones de borde, solver y sondas que el barrido principal, con los parámetros de 'par'."""
    E_c = par['E_s'] * (1 + 1j * par['eta_s'])
    lmbda_s = E_c * par['nu_s'] / ((1 + par['nu_s']) * (1 - 2 * par['nu_s']))
    mu_s = E_c / (2 * (1 + par['nu_s']))
    rho_s, rho0, c0 = par['rho_s'], par['rho0'], par['c0']
    def sigma_(u_): return 2.0 * mu_s * epsilon(u_) + lmbda_s * ufl.tr(epsilon(u_)) * ufl.Identity(3)
    F_solid_ = (ufl.inner(sigma_(u), epsilon(w)) - omega_c**2 * rho_s * ufl.inner(u, w)) * dx(SOLID)
    F_air_ = (ufl.inner(ufl.grad(p), ufl.grad(q)) - (omega_c / c0)**2 * ufl.inner(p, q)) * dx(AIR)
    F_cpl_ = (
        ufl.inner(p('+') * n_s, w('+')) * dS
        - rho0 * omega_c**2 * ufl.inner(ufl.dot(u('+'), n_a), q('+')) * dS
    )
    a_form_ = fem.form(F_solid_ + F_air_ + F_cpl_)
    L_form_ = fem.form(1j * omega_c * rho0 * ufl.inner(vn_c, q) * ds(INLET))
    A_ = fem_petsc.create_matrix(a_form_)
    o1, o2 = [], []
    for f in freq[idx]:
        omega_c.value = PETSc.ScalarType(2 * np.pi * f)
        A_.zeroEntries()
        fem_petsc.assemble_matrix(A_, a_form_, bcs=bcs)
        A_.assemble()
        b = fem_petsc.assemble_vector(L_form_)
        fem_petsc.apply_lifting(b, [a_form_], bcs=[bcs])
        b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        fem_petsc.set_bc(b, bcs)
        solver = PETSc.KSP().create(domain.comm)
        solver.setOperators(A_)
        solver.setType(PETSc.KSP.Type.PREONLY)
        solver.getPC().setType(PETSc.PC.Type.LU)
        solver.getPC().setFactorSolverType("mumps")
        solver.solve(b, wh.x.petsc_vec)
        wh.x.scatter_forward()
        ph = wh.sub(1).collapse()
        o1.append(probe(ph, pt_mic1)[0]); o2.append(probe(ph, pt_mic2)[0])
        solver.destroy()
        b.destroy()
    A_.destroy()
    return np.asarray(o1), np.asarray(o2)

def _calc_R(p1, p2, freqs):
    """Mismo procesamiento de dos micrófonos de arriba (c0 nominal)."""
    with np.errstate(divide='ignore', invalid='ignore'):
        k_ = 2 * np.pi * freqs / c0
        H_ = p2 / (p1 + 1e-15)
        return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)

nominal = {{'E_s': E_s, 'nu_s': nu_s, 'rho_s': rho_s, 'eta_s': eta_s, 'rho0': rho0, 'c0': c0}}
incert = {{'E_s': 0.10, 'nu_s': 0.02, 'rho_s': 0.03, 'eta_s': 0.10, 'rho0': 0.005, 'c0': 0.003}}   # 1 sigma relativa (aprobado)
PASO_FREQ_SENS = 4
idx_s = np.unique(np.r_[np.arange(0, len(freq), PASO_FREQ_SENS), len(freq) - 1])

_UNID = {{'p_mic1': 'Pa', 'p_mic2': 'Pa', 'H12': '-', 'R': '-'}}
datos = {{'f [Hz]': freq}}
for nombre, arr in (('p_mic1', p_mic1_arr), ('p_mic2', p_mic2_arr), ('H12', H12), ('R', R_m)):
    datos[f'{{nombre}}_Re [{{_UNID[nombre]}}]'] = arr.real
    datos[f'{{nombre}}_Im [{{_UNID[nombre]}}]'] = arr.imag
    datos[f'{{nombre}}_abs [{{_UNID[nombre]}}]'] = np.abs(arr)
datos['A [-]'] = A_m
_Zs = rho0 * c0 * (1 + R_m) / (1 - R_m)        # impedancia de superficie en x_front (cara de las columnas)
datos['Zs_Re [Pa.s/m]'] = _Zs.real; datos['Zs_Im [Pa.s/m]'] = _Zs.imag
datos['zs_Re [-]'] = (_Zs / (rho0 * c0)).real; datos['zs_Im [-]'] = (_Zs / (rho0 * c0)).imag

print(f"Sensibilidades: línea base con el mismo código + {{len(incert)}} parámetros x {{len(idx_s)}} frecuencias...")
_q1, _q2 = _barrido(nominal, idx_s)
_dif = max(np.max(np.abs(_q1 - p_mic1_arr[idx_s]) / np.abs(p_mic1_arr[idx_s])), np.max(np.abs(_q2 - p_mic2_arr[idx_s]) / np.abs(p_mic2_arr[idx_s])))
print(f"Verificación: la línea base de sensibilidad reproduce el barrido principal con diferencia relativa máx = {{_dif:.2e}}")
verif_ok = _dif < 1e-10
if not verif_ok:
    print("ADVERTENCIA: la línea base de sensibilidad NO reproduce el barrido principal (> 1e-10); no se escriben las sensibilidades.")
else:
    R_nom_s = _calc_R(_q1, _q2, freq[idx_s])
    R_pert = {{}}
    for key in incert:
        val = dict(nominal); val[key] = nominal[key] * (1 + incert[key])
        R_pert[key] = _calc_R(*_barrido(val, idx_s), freq[idx_s])
        print(f"  [{{key}}] listo")
    _col, _sd = _post_sens(R_nom_s, R_pert, idx_s, freq)
    datos.update(_col)
    datos['R_abs_inf [-]'] = np.clip(np.abs(R_m) - _sd['R_abs'], 0, 1)
    datos['R_abs_sup [-]'] = np.clip(np.abs(R_m) + _sd['R_abs'], 0, 1)
    datos['A_inf [-]'] = np.clip(A_m - _sd['A'], 0, 1)
    datos['A_sup [-]'] = np.clip(A_m + _sd['A'], 0, 1)

pd.DataFrame(datos).to_csv('resultados_tarea3_columnas_FSI.csv', index=False, float_format='%.10e', encoding='utf-8')
UNIDADES_NOMINAL = {UNIDADES_NOMINAL}
parametros = {{'h_tube [m]': h_tube, 'L_air1 [m]': L_air1, 'L_air2 [m]': L_air2, 'N_cols [-]': N_cols,
              'w_col [m]': w_col, 'd_col [m]': d_col, 'h_col [m]': h_col, 'gap_x [m]': gap_x,
              'sep_mic [m]': sep_mic, 'dist_mic1 [m]': dist_mic1, 'v_n [m/s]': v_n,
              'meshsize_air [m]': meshsize_air, 'meshsize_solid [m]': meshsize_solid,
              'PASO_FREQ_SENS [-]': PASO_FREQ_SENS, 'verificacion_linea_base_sensibilidad [-]': _dif}}
for k_, v_ in nominal.items():
    parametros[f'{{k_}} (nominal) [{{UNIDADES_NOMINAL[k_]}}]'] = v_
for k_inc, v_inc in incert.items():
    parametros[f'incert_rel_{{k_inc}} [-]'] = v_inc
pd.DataFrame({{'parametro': list(parametros.keys()), 'valor': list(parametros.values())}}).to_csv(
    'parametros_tarea3_columnas_FSI.csv', index=False, float_format='%.10e', encoding='utf-8')
print(f'CSV guardados: resultados_tarea3_columnas_FSI.csv ({{len(freq)}} filas, {{len(datos)}} columnas) y parametros_tarea3_columnas_FSI.csv')
'''


def construir():
    parches = []
    p = Parche('tarea_1/tarea_1.py'); p.agregar_al_final(BLOQUE_T1); parches.append(p)
    p = Parche('tarea_2/tarea_2.py'); p.agregar_al_final(BLOQUE_T2); parches.append(p)
    p = Parche('tarea_3/Tarea_3.py'); p.agregar_al_final(BLOQUE_T3); parches.append(p)
    p = Parche('tarea_3/tarea3_err.py'); parche_err(p); renombres_y_zs(p, 'R_m_nom'); parches.append(p)
    p = Parche('tarea_3/tarea3_diagnostico.py'); renombres_y_zs(p, 'R_m_nom'); parches.append(p)
    p = Parche('tarea_3/tarea3_vidrio.py'); renombres_y_zs(p, 'R_m', zc=('rho_eq_n', 'K_eq_n')); parches.append(p)
    p = Parche('tarea_3/tarea3_rapido.py'); renombres_y_zs(p, 'R_m'); parches.append(p)
    for ruta in ('tarea_3/tarea3_materiales.py', 'tarea_4/tarea3_materiales.py'):
        p = Parche(ruta); parche_materiales(p); parches.append(p)
    for ruta in ('tarea_4/Tarea_4.py', 'tarea_4/tarea3_biot.py'):
        p = Parche(ruta); parche_biot(p); parches.append(p)
    p = Parche('tarea_4/validacion_biot.py'); parche_validacion_biot(p); parches.append(p)
    p = Parche('tarea_4/comparar_tmm.py'); parche_comparar_tmm(p); parches.append(p)
    return parches


def main():
    if len(sys.argv) != 2:
        print(__doc__); return 2
    parches = construir()
    for p in parches:
        compile(p.texto, p.ruta, 'exec')      # error de sintaxis -> se detiene antes de escribir
    if sys.argv[1] == '--aplicar':
        destino = RAIZ
    else:
        destino = sys.argv[1]
    for p in parches:
        ruta = os.path.join(destino, p.ruta)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, 'w', encoding='utf-8') as fh:
            fh.write(p.texto)
        print(f'{p.ruta}: escrito ({len(p.original)} -> {len(p.texto)} bytes)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
