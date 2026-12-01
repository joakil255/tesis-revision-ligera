# Fase 2, Etapa E: fluido equivalente permeo-elástico para el tubo de impedancia.
# Devuelve rho_eq(w) [kg/m^3] y K_eq(w) = 1/C(w) [Pa] POR POROS, con la firma que espera fluido_poros() de biot_coeficientes.py:
#     par['fluido_poros'] = callable  w -> (rho_eq, K_eq)    (aire en los poros; el tubo divide por phi: rho_g = rho_poro/phi, K_g = K_poro/phi)
# Coherente con impedancia_capa_rigida:  Z = -j Zc/phi / tan(k l),  Zc = sqrt(rho_eq K_eq),  k = w sqrt(rho_eq/K_eq).
#
# Motores: 'celda' (Etapa D: K(w) -> rho = 1/(j w K)) | 'asintotico' (Etapa B4 sobre una base JCAL de MATERIALES; [SUPUESTO]: sin películas reales).
# Morfologías [WM2022 Secs. 4-6]:
#   conectada: rho de la celda con películas; C = beta
#   cerrada  : rho' de la celda cerrada ([WM2022 sec. 5]); C = beta
#   dead_end : rho de la celda con película rígida (modos apagados); C(w) de B3 [WM2022 Ecs. 55-58]
#   mixta    : rho de la celda conectada con películas; C(w) de B3 [WM2022 Ecs. 57 y 59]
# Térmico: 'adiabatico' (por defecto, beta = 1/(gamma P0)) | 'lafarge' (K_Lafarge de biot_coeficientes con k0' = <tau> y Lambda' = 2 Omega_f/(Gamma_s+Gamma_p)).
#   Con dead_end/mixta el poro ciego queda adiabático [SUPUESTO].
#
# Uso:  python permeo_efectivo.py --test
import os
import sys
import csv
import math
from dataclasses import replace
import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import biot_coeficientes as bc
import permeo_modos_pelicula as pm
import permeo_analitico as pa

AIRE = bc.AIRE
PELICULAS = {   # [PAPER] salvo 'propio' y los presets [SUPUESTO]
    'jfm_pei':          pm.Pelicula(E=6.9e9, nu=0.36, rho_p=1200.0, t=75e-6),                 # [JFM2017 sec. 4.1]
    'wm_polimida':      pm.Pelicula(E=2.5e9, nu=0.34, rho_p=1420.0, t=76e-6),                 # [WM2022 sec. 8.1]
    'mm_pe':            pm.Pelicula(E=2.0e9, nu=0.36, rho_p=800.0, t=50e-6, T=1.0),           # [MM2020 sec. 6]
    'propio':           pm.Pelicula(E=1.0e9, nu=0.35, rho_p=1000.0, t=50e-6, T=0.0),          # PLANTILLA: rellenar E, nu, rho_p, t, T
    'elastomero_20um':  pm.Pelicula(E=1e7, nu=0.49, rho_p=1100.0, t=20e-6),                   # [SUPUESTO], no medido
    'elastomero_10um':  pm.Pelicula(E=1e7, nu=0.49, rho_p=1100.0, t=10e-6),                   # [SUPUESTO], no medido
    'pet_6um':          pm.Pelicula(E=4e9, nu=0.38, rho_p=1390.0, t=6e-6),                    # [SUPUESTO], no medido
}


class FluidoPermeo:
    """Tabla (f, rho, C) por poro con interpolación PCHIP (log|rho| y fase desenrollada; C en Re/Im) cuando w no coincide con un nodo.
    En los nodos devuelve el valor exacto de la tabla. Con `evaluador` (f -> (rho, C) exactos, motor de celda) la tabla se DENSIFICA bajo demanda
    [Etapa 2, FAIL E]: antes de interpolar en f fuera de los nodos se verifica cada intervalo que contiene un f pedido con un cálculo exacto en
    un punto de prueba a + g (b - a), g = (3 - sqrt 5)/2 ~ 0.382 (no en el punto medio: así los puntos de prueba no coinciden con los puntos
    medios de una rejilla uniforme, que es donde se mide la interpolación en la puerta E). Si el error de PCHIP en el punto de prueba
    (max de |rho_i/rho_e - 1| y |C_i/C_e - 1|) es <= tol el intervalo queda verificado SIN modificar la tabla; si no, el punto de prueba se
    agrega como nodo y se repite en los dos subintervalos (hasta max_niveles, o ancho < df_min, que se acepta con aviso). PCHIP no es
    estrictamente local (la derivada en un nodo depende de sus dos intervalos): al insertar un nodo se invalida también la verificación de los
    intervalos vecinos [Etapa 2, intento 2]. ok[i] = tol con la que se verificó el intervalo [f_i, f_i+1] (0 = sin verificar); vale si
    0 < ok[i] <= tol. tol = 1e-4 (el punto de prueba único subestima el error real hasta ~20x: medido en la Etapa 2, intento 1).
    `guardar(f, rho, C, ok)` persiste la tabla y las marcas."""

    G_PRUEBA = (3 - math.sqrt(5)) / 2

    def __init__(self, f, rho, C, phi, etiqueta='', evaluador=None, guardar=None, ok=None, tol=1e-4, max_niveles=14, df_min=1e-3, verbose=False):
        o = np.argsort(f)
        self.f, self.rho, self.C = np.asarray(f, dtype=float)[o], np.asarray(rho)[o], np.asarray(C)[o]
        self.phi, self.etiqueta = phi, etiqueta
        self.evaluador, self.guardar, self.tol, self.max_niveles, self.df_min, self.verbose = evaluador, guardar, tol, max_niveles, df_min, verbose
        self.ok = (np.zeros(max(len(self.f) - 1, 0)) if ok is None else np.asarray(ok, float)[o][:-1].copy()) if len(self.f) else np.zeros(0)
        self.n_evaluaciones = 0                    # cálculos exactos hechos por la densificación (costo)
        self._interpolantes()

    def _interpolantes(self):
        self._i_a = PchipInterpolator(self.f, np.log(np.abs(self.rho)))
        self._i_p = PchipInterpolator(self.f, np.unwrap(np.angle(self.rho)))
        self._i_cr = PchipInterpolator(self.f, self.C.real)
        self._i_ci = PchipInterpolator(self.f, self.C.imag)

    def _pchip(self, f):
        return np.exp(self._i_a(f) + 1j * self._i_p(f)), self._i_cr(f) + 1j * self._i_ci(f)

    def _indice_nodo(self, f):
        j = np.clip(np.searchsorted(self.f, f), 0, len(self.f) - 1)
        jm = np.clip(j - 1, 0, len(self.f) - 1)
        j = np.where(np.abs(self.f[jm] - f) < np.abs(self.f[j] - f), jm, j)
        es = np.isclose(self.f[j], f, rtol=1e-12, atol=0)
        return j, es

    def _verificado(self, iv):
        return (self.ok[iv] > 0) & (self.ok[iv] <= self.tol * (1 + 1e-12))

    def densificar(self, f_q):
        """Verifica (y si hace falta subdivide) los intervalos de la tabla que contienen f_q. Devuelve el nº de cálculos exactos hechos."""
        if self.evaluador is None:
            return 0
        f_q = np.atleast_1d(np.asarray(f_q, dtype=float))
        f_q = f_q[(f_q > self.f[0]) & (f_q < self.f[-1])]
        n0, aceptados_min = self.n_evaluaciones, 0
        for nivel in range(self.max_niveles + 1):
            j, es = self._indice_nodo(f_q)
            iv = np.unique(np.searchsorted(self.f, f_q[~es]) - 1)
            iv = iv[(iv >= 0) & (iv < len(self.ok))]
            iv = iv[~self._verificado(iv)]
            if len(iv) == 0:
                break
            a, b = self.f[iv], self.f[iv + 1]
            angosto = (b - a) < self.df_min
            if nivel == self.max_niveles or angosto.all():
                self.ok[iv] = self.tol; aceptados_min += len(iv)
                break
            self.ok[iv[angosto]] = self.tol; aceptados_min += int(angosto.sum())
            iv, a, b = iv[~angosto], a[~angosto], b[~angosto]
            p = a + self.G_PRUEBA * (b - a)
            rho_i, C_i = self._pchip(p)
            rho_e, C_e = self.evaluador(p)
            self.n_evaluaciones += len(p)
            err = np.maximum(np.abs(rho_i / rho_e - 1), np.abs(C_i / C_e - 1))
            bien = err <= self.tol
            self.ok[iv[bien]] = self.tol             # intervalo verificado: la tabla NO se toca
            if (~bien).any():                        # se agrega el punto de prueba como nodo; los dos subintervalos quedan por verificar
                malos = iv[~bien]
                vecinos = np.concatenate([malos - 1, malos, malos + 1])           # cambian las derivadas PCHIP en f_i y f_i+1
                self.ok[vecinos[(vecinos >= 0) & (vecinos < len(self.ok))]] = 0.0
                ok_nuevo = np.insert(self.ok, malos + 1, 0.0)
                self.f = np.insert(self.f, iv[~bien] + 1, p[~bien])
                self.rho = np.insert(self.rho, iv[~bien] + 1, rho_e[~bien])
                self.C = np.insert(self.C, iv[~bien] + 1, C_e[~bien])
                self.ok = ok_nuevo
                self._interpolantes()
            if self.verbose:
                print(f"  [densificar] nivel {nivel}: {len(p)} pruebas, {int((~bien).sum())} nodos nuevos, error máx {err.max():.2e} (tol {self.tol:g})")
        if aceptados_min and self.verbose:
            print(f"  [densificar] AVISO: {aceptados_min} intervalos aceptados por ancho mínimo/niveles sin cumplir tol")
        if self.n_evaluaciones > n0 and self.guardar is not None:
            self.guardar(self.f, self.rho, self.C, np.append(self.ok, 0.0))
        return self.n_evaluaciones - n0

    def rho_C(self, f):
        f = np.atleast_1d(np.asarray(f, dtype=float))
        j, es = self._indice_nodo(f)
        if es.all():
            return self.rho[j].copy(), self.C[j].copy()
        self.densificar(f[~es])
        j, es = self._indice_nodo(f)
        rho, C = self._pchip(f)
        rho[es], C[es] = self.rho[j[es]], self.C[j[es]]
        return rho, C

    def __call__(self, w):
        """Firma de fluido_poros: w [rad/s] (escalar o array) -> (rho_eq [kg/m^3], K_eq [Pa]) por poro."""
        escalar = np.ndim(w) == 0
        rho, C = self.rho_C(np.atleast_1d(w) / (2 * np.pi))
        return (rho[0], 1.0 / C[0]) if escalar else (rho, 1.0 / C)


def numero_onda_Z(rho, K, w):
    """kc = w sqrt(rho/K) = w sqrt(rho C) con la rama Im(kc) <= 0 (e^{+jwt}); Zc = rho w / kc [Pa.s/m].
    Zc se toma como rho w / kc (no como sqrt(rho K)): así Zc kc = rho w para cualquier (rho, K), también con Re(K) < 0, donde las dos raíces
    principales por separado quedan en ramas opuestas (mismo defecto que se corrigió en biot_coeficientes.impedancia_capa_rigida, P12).
    Con fluidos físicos con Re(K) > 0 es idéntico a sqrt(rho K) salvo redondeo."""
    kc = w * np.sqrt(rho / K)
    kc = np.where(kc.imag > 0, -kc, kc)
    return kc, rho * w / kc


def absorcion_capa(fluido, f, l, phi, par=AIRE):
    """alpha = 1 - |R|^2 de una capa de espesor l [m] rígidamente respaldada de este fluido (impedancia_capa_rigida de biot_coeficientes).
    Se evalúa con k con la rama Im<=0 (para que tan(k l) esté bien definida en el semiplano correcto)."""
    w = 2 * np.pi * np.asarray(f)
    rho, K = fluido(w)
    kc, Zc = numero_onda_Z(rho, K, w)
    Z = -1j * Zc / phi / np.tan(kc * l)
    c0 = bc.c0_aire(par)
    R = bc.R_de_Z(Z, par['rho0'], c0)
    return 1 - np.abs(R)**2


# ------------------------------------------------------------------ compresibilidad
def beta_adiabatica(par=AIRE):
    return 1.0 / (par['gamma'] * par['P_0'])


def C_dead_end(f, phi_c, G, D, beta_c, par=AIRE):
    """C(w) = phi_c beta_c(w) + (1-phi_c)/(1/beta_DE + D/G(w))  [WM2022 Ecs. 55-56], beta_DE = 1/(gamma P0) (poro ciego adiabático [SUPUESTO]).
    phi_c: fracción de fluido en poros conectados [-]; G [m^3] (Ec. 58); D = E_p I [N.m]; beta_c [1/Pa] (adiabático o Lafarge)."""
    return phi_c * beta_c + (1 - phi_c) / (par['gamma'] * par['P_0'] + D / G)


# ------------------------------------------------------------------ motor asintótico (B4 sobre una base JCAL)
def base_jcal(nombre):
    """Base porosa JCAL de MATERIALES de Tarea_4 (copiada de allí; sin importar Tarea_4 que arranca FEniCSx): 'espuma_blanda' | 'esferas'."""
    def jcal_esferas(a, phi):
        beta = (1 - phi)**(1 / 3)
        K0 = (a**2 / (3 * beta**2)) * ((2 + 3 * beta**5) / (beta * (3 + 2 * beta**5)) - 1)
        th0 = (a**2 / 15) * ((5 - 9 * beta + 5 * beta**3 - beta**6) / beta**3)
        return dict(phi=phi, sigma=AIRE['eta_aire'] / K0, alpha_inf=(3 - phi) / 2, Lambda=a * (2 / 9) * phi * (3 - phi) / (1 - phi),
                    Lambda_p=a * (2 / 3) * phi / (1 - phi), k0_p=th0)
    if nombre == 'espuma_blanda':
        return dict(**AIRE, phi=0.97, sigma=25e3, alpha_inf=1.02, Lambda=90e-6, Lambda_p=180e-6, k0_p=AIRE['eta_aire'] / 25e3)
    if nombre == 'esferas':
        return dict(**AIRE, **jcal_esferas(0.5e-3, 0.40))
    raise ValueError("BASE_POROSA: celda | espuma_blanda | esferas")


def rho_asintotico(f, base, pel, Gamma_p, Omega_f, chi=1.0, regimen='auto', verbose=True):
    """rho_eq*(w) [kg/m^3] por poro: H* de B4 sobre la base (rho_base = rho0 alpha_JKD). regimen: 'cuasirigido' [MM2020 Ec. 43] | 'flexible' [MM2020 Ec. 57] |
    'auto' (cuasi-rígido si su validez (Ec. 44) se cumple en toda la banda, si no muy flexible (Ec. 58), si no cuasi-rígido con aviso). [SUPUESTO]: sin películas reales."""
    w = 2 * np.pi * np.asarray(f)
    al = bc.alpha_JKD(w, base['phi'], base['sigma'], base['alpha_inf'], base['Lambda'], base['rho0'], base['eta_aire'])
    Hb = pa.H_base_desde_rho(w, base['rho0'] * al)
    Rel = pa.R_el(pel, Gamma_p, Omega_f)
    if verbose:
        print(f"  [asintótico] [SUPUESTO] chi = {chi} (O(1)), sin películas reales sobre la base; R_el = {Rel:.3g} N/m^4")
    rq, okq = pa.validez_cuasirigido(w, Hb, chi, Rel)
    rf, okf = pa.validez_muy_flexible(w, Hb, chi, Rel)
    if verbose:
        pa.imprimir_validez(f, rq, okq, 'cuasi-rígido Ec. 44 (w << R_el K/|chi|)')
        pa.imprimir_validez(f, rf, okf, 'muy flexible Ec. 58 (w >> R_el |chi| K)')
    if regimen == 'auto':
        regimen = 'cuasirigido' if okq.all() else ('flexible' if okf.all() else 'cuasirigido')
        if verbose and not (okq.all() or okf.all()):
            print("  AVISO: ninguna condición de validez se cumple en toda la banda; se usa cuasi-rígido (resultado FUERA de validez).")
    H = pa.H_cuasirigido(w, Hb, chi, Rel) if regimen == 'cuasirigido' else pa.H_muy_flexible(w, Hb, chi, Rel)
    return H / (1j * w), regimen


# ------------------------------------------------------------------ motor de celda
def _clave(morf, celda, pel_nombre, pel, N, factor_malla, escala, termico, motor, extra=''):
    # eta_p (pérdida de la película) solo entra en la clave si es != 0: con eta_p = 0 la clave (y la caché) es la de siempre
    etap = f"_etap{pel.eta_p:g}" if getattr(pel, 'eta_p', 0.0) else ''
    return (f"{morf}_{extra}{celda}_{pel_nombre}_E{pel.E:.3g}_T{pel.T:g}{etap}_N{N}_m{factor_malla:g}_e{escala:g}_{termico}_{motor}{extra}").replace('+', '')


def tabla_celda(morf, celda, pel, f, N, factor_malla, escala, termico, directorio='.', pel_nombre='propio', verbose=True, cierre=None):
    """Calcula (o lee de caché permeo_tabla_<clave>.csv) K, rho, C por poro en las frecuencias f [Hz] con la celda de la Etapa D. Devuelve dict.
    [Etapa 2, FAIL E] Los valores en f son SIEMPRE exactos: las f que no están en la caché se calculan con la celda y se agregan a la tabla
    (antes: si la caché cubría el rango con otra rejilla se interpolaba con PCHIP, error de hasta ~1e1 entre f_a y f_g). La tabla completa
    (t['tab']) y un evaluador exacto (t['evaluador']) permiten a FluidoPermeo densificar bajo demanda (columna ok_der = intervalo verificado)."""
    import permeo_celda as pc
    clave = _clave(morf, celda, pel_nombre, pel, N, factor_malla, escala, termico, 'celda', extra=(f'cierre-{cierre}_' if cierre else ''))
    ruta = os.path.join(directorio, f"permeo_tabla_{clave}.csv")
    f = np.asarray(f, dtype=float)
    tab = dict(f=np.zeros(0), K=np.zeros(0, complex), rho=np.zeros(0, complex), C=np.zeros(0, complex), ok=np.zeros(0))
    if os.path.exists(ruta):
        d = np.atleast_1d(np.genfromtxt(ruta, delimiter=',', names=True))
        tab = dict(f=d['f'], K=d['K_Re'] + 1j * d['K_Im'], rho=d['rho_Re'] + 1j * d['rho_Im'], C=d['C_Re'] + 1j * d['C_Im'],
                   ok=(np.asarray(d['ok_der'], float) if 'ok_der' in d.dtype.names else np.zeros(len(d))))
    estado = dict(cel=None, meta=None)

    def preparar():
        if estado['cel'] is None:
            estado['meta'] = _meta(morf, celda, escala, factor_malla, directorio, cierre)
            estado['cel'] = pc.CeldaPermeo(estado['meta']['_info'], pel, verbose=verbose)
            estado['meta']['Omega_f'] = estado['cel'].Omega_f
        return estado['cel'], estado['meta']

    def evaluar(fs):
        """Cálculo exacto de la celda en fs [Hz] -> (K, rho, C)."""
        cel, meta = preparar()
        sol = cel.resolver(fs, N=(0 if meta['_cierre'] == 'rigido' else N))
        C = _compresibilidad(morf, fs, pel, meta['_info'], meta, termico, cel, escala, cierre)
        return sol['K'], sol['rho'], C

    def guardar(ft, rho_t, C_t, ok_t, K_t=None):
        K_t = 1 / (1j * 2 * np.pi * ft * rho_t) if K_t is None else K_t
        with open(ruta, 'w', newline='') as fh:
            w_ = csv.writer(fh)
            w_.writerow(['f', 'K_Re', 'K_Im', 'rho_Re', 'rho_Im', 'C_Re', 'C_Im', 'ok_der'])
            for i in range(len(ft)):
                w_.writerow([f"{ft[i]:.12g}", f"{K_t[i].real:.12e}", f"{K_t[i].imag:.12e}", f"{rho_t[i].real:.12e}", f"{rho_t[i].imag:.12e}",
                             f"{C_t[i].real:.12e}", f"{C_t[i].imag:.12e}", f"{float(ok_t[i]):g}"])

    en_tabla = np.array([np.isclose(tab['f'], x, rtol=1e-9, atol=0).any() for x in f], bool) if len(tab['f']) else np.zeros(len(f), bool)
    faltan = f[~en_tabla]
    if len(faltan):
        if verbose:
            print(f"  [tabla] {len(faltan)} de {len(f)} frecuencias no están en la caché: cálculo exacto" + (f" (se agregan a {ruta})" if len(tab['f']) else ''))
        K_n, rho_n, C_n = evaluar(faltan)
        # agregar nodos exactos: la verificación (ok) de los intervalos que tocan un nodo nuevo y de sus vecinos se invalida (PCHIP no es local)
        f_all = np.concatenate([tab['f'], faltan]); o = np.argsort(f_all, kind='stable')
        ok_all = np.concatenate([tab['ok'], np.zeros(len(faltan))])[o]
        nuevo = np.concatenate([np.zeros(len(tab['f']), bool), np.ones(len(faltan), bool)])[o]
        for k in np.flatnonzero(nuevo):
            ok_all[max(k - 2, 0):k + 2] = 0.0
        tab = dict(f=f_all[o], K=np.concatenate([tab['K'], K_n])[o], rho=np.concatenate([tab['rho'], rho_n])[o],
                   C=np.concatenate([tab['C'], C_n])[o], ok=ok_all)
        tab['ok'][-1] = 0.0
        guardar(tab['f'], tab['rho'], tab['C'], tab['ok'], tab['K'])
    elif verbose:
        print(f"  [tabla] caché {ruta}")
    j = np.array([np.argmin(np.abs(tab['f'] - x)) for x in f], int)
    if estado['meta'] is not None:
        meta = estado['meta']
    else:
        meta = _meta(morf, celda, escala, factor_malla, directorio, cierre)
    out = dict(f=f, K=tab['K'][j], rho=tab['rho'][j], C=tab['C'][j], clave=clave, tab=tab,
               evaluador=(lambda fs: evaluar(np.asarray(fs, float))[1:]), guardar=guardar)
    if 'termo' in meta:
        out['termo'] = meta['termo']
    out.update({k: v for k, v in meta.items() if k != 'termo'})
    return out


def _meta(morf, celda, escala, factor_malla, directorio, cierre_forzado=None):
    import permeo_geometria as pg
    mm = 1e-3
    tag = f"{directorio}/mal_{morf}_{cierre_forzado or ''}_{celda}_e{escala:g}_m{factor_malla:g}.msh"
    if morf == 'cerrada':
        if celda == 'wm':   # [wm-cerrada D1] celda M_e de [WM2022 Fig. 9e]: película de radio R = 21 mm que cierra todo el poro, tubo centrado [SUPUESTO]
            info = pg.wm_tubo_interno(cierre='poro_cerrado', escala=escala, factor_malla=factor_malla, ruta_msh=tag)
        else:
            info = pg.cerrada_disco(17 * mm, 20 * mm, escala=escala, cierre='pelicula', factor_malla=factor_malla, ruta_msh=tag)
        cierre = 'pelicula'
    else:
        cierre = cierre_forzado or ('rigido' if morf == 'dead_end' else 'pelicula')
        if celda == 'wm':
            info = pg.wm_tubo_interno(cierre=cierre, escala=escala, factor_malla=factor_malla, ruta_msh=tag)
        else:
            info = pg.jfm_tubos_coaxiales(escala=escala, cierre=cierre, factor_malla=factor_malla, ruta_msh=tag)
    return dict(_info=info, _cierre=cierre, _celda=celda, phi_celda=info['phi'], Gamma_p=info['Gamma_p'], R_pelicula=info['R_pelicula'], l_celda=info['l_celda'])


def _compresibilidad(morf, f, pel, info, meta, termico, cel, escala, cierre=None):
    """C(w) por poro [1/Pa]. Térmico lafarge: k0' y Lambda' de la celda (cel.termico()). dead_end/mixta: B3 con la película de radio R_pelicula,
    profundidad l_DE = longitud de tubo de la celda y fracción conectada phi_c [SUPUESTO: poro ciego ADICIONAL de igual radio, ver doc]."""
    w = 2 * np.pi * np.asarray(f)
    if termico == 'lafarge':
        th = cel.termico()
        meta['termo'] = th
        Kc = bc.K_Lafarge(w, 1.0, th['Lambda_p'], th['k0p'], AIRE['rho0'], AIRE['kappa'], AIRE['c_p'], AIRE['gamma'], AIRE['P_0'])
        beta_c = 1.0 / Kc                       # phi = 1 porque k0' está definido por volumen de poro (promedio sobre el fluido)
    else:
        beta_c = beta_adiabatica() * np.ones(len(w), complex)
    if morf in ('conectada', 'cerrada'):
        return beta_c
    if cierre == 'abierto':          # sin película en el poro ciego: el gas del poro ciego participa como el conectado
        return beta_c
    mm = 1e-3
    R = info['R_pelicula']
    # [wm-cerrada D2] profundidad del poro ciego = longitud del tubo de la celda: tc = 20 mm [JFM2017]; ld = 15 mm [WM2022]. Antes se miraba
    # info['tipo'] != 'wm', pero tubo_coaxial devuelve siempre tipo 'tubo_coaxial', así que la celda WM usaba 20 mm.
    l_DE = (1.5e-2 * info['escala']) if meta.get('_celda') == 'wm' else (20 * mm * info['escala'])
    Om_DE = math.pi * R**2 * l_DE
    Om_c = info['Omega_f']
    phi_c = Om_c / (Om_c + Om_DE)
    meta['phi_conectado_B3'], meta['l_DE'] = phi_c, l_DE
    if cierre == 'rigido':           # película rígida: G -> 0, el gas del poro ciego no se comprime (solo el conectado)
        return phi_c * beta_c
    pelt = replace(pel, t=pel.t * info.get('factor_t', 1.0))          # conserva eta_p
    G = pa.G_dead_end_bessel(w, pelt, R, l_DE)
    return C_dead_end(f, phi_c, G, pelt.D, beta_c)


def crear_fluido(morf='conectada', motor='celda', pel_nombre='jfm_pei', pel=None, f=None, N=8, base='celda', termico='adiabatico', escala=1.0,
                 factor_malla=1.0, celda='jfm', phi=None, directorio='.', verbose=True, cierre=None):
    """Construye el FluidoPermeo (callable w -> (rho_eq, K_eq) por poro) para la banda f [Hz]. phi: porosidad del material (por defecto la de la celda).
    El motor 'asintotico' usa una base JCAL (BASE_POROSA = espuma_blanda | esferas) y B4: [SUPUESTO] (sin películas reales)."""
    pel = pel or PELICULAS[pel_nombre]
    f = np.asarray(f, dtype=float)
    if morf not in ('conectada', 'cerrada', 'dead_end', 'mixta'):
        raise ValueError("PERMEO_MORF: conectada | cerrada | dead_end | mixta")
    if motor == 'celda':
        t = tabla_celda(morf, celda, pel, f, N, factor_malla, escala, termico, directorio, pel_nombre, verbose, cierre)
        tb = t['tab']
        fl = FluidoPermeo(tb['f'], tb['rho'], tb['C'], phi if phi is not None else t['phi_celda'], t['clave'], evaluador=t['evaluador'], guardar=t['guardar'],
                          ok=tb['ok'], verbose=verbose)
        fl.tabla = t
        return fl
    if motor != 'asintotico':
        raise ValueError("PERMEO_MOTOR: celda | asintotico")
    if morf == 'cerrada':
        raise NotImplementedError("morfología 'cerrada' solo con motor 'celda' (B4 no cubre poros cerrados)")
    bj = base_jcal(base if base != 'celda' else 'espuma_blanda')
    mm = 1e-3
    pelt = replace(pel)                                                # copia (conserva eta_p)
    Gp, Of = math.pi * (17 * mm * escala)**2, math.pi * (23 * mm)**2 * 30 * mm * escala**3 - math.pi * ((20 * mm)**2 - (17 * mm)**2) * 20 * mm * escala**3
    if morf == 'dead_end':
        rho = bc.fluido_poros(2 * np.pi * f, bj)[0]
        regimen = 'base rígida'
    else:
        rho, regimen = rho_asintotico(f, bj, pelt, Gp, Of, verbose=verbose)
    beta_b = 1.0 / bc.fluido_poros(2 * np.pi * f, bj)[1]
    if morf in ('dead_end', 'mixta'):
        R, l_DE = 17 * mm * escala, 20 * mm * escala
        phi_c = Of / (Of + math.pi * R**2 * l_DE)
        G = pa.G_dead_end_bessel(2 * np.pi * f, pelt, R, l_DE)
        C = C_dead_end(f, phi_c, G, pelt.D, beta_b)
    else:
        C = beta_b
    fl = FluidoPermeo(f, rho, C, phi if phi is not None else bj['phi'], f'asintotico_{morf}_{regimen}')
    fl.regimen = regimen
    return fl


# ------------------------------------------------------------------ puerta E
def puerta_E(directorio='.'):
    filas = []
    def fila(n, v, r, t, ok, e): filas.append((n, v, r, t, bool(ok), e))
    f = np.linspace(100, 1000, 37)
    # asintótico (rápido): Re H > 0, absorción pasiva, interpolación
    for morf in ('conectada', 'dead_end', 'mixta'):
        fl = crear_fluido(morf, 'asintotico', 'jfm_pei', f=f, base='espuma_blanda', verbose=False)
        rho, K = fl(2 * np.pi * f)
        ReH = (1j * 2 * np.pi * f * rho).real
        fila(f"E asintotico/{morf}: Re H > 0 (min)", f"{ReH.min():.2e}", '>0', '', ReH.min() > 0, '[VERIFICADO]')
        a = absorcion_capa(fl, f, 0.05, fl.phi)
        fila(f"E asintotico/{morf}: 0 <= alpha <= 1", f"[{a.min():.3f},{a.max():.3f}]", '[0,1]', '1e-9', a.min() > -1e-9 and a.max() < 1 + 1e-9, '[VERIFICADO]')
    fl = crear_fluido('mixta', 'asintotico', 'jfm_pei', f=f, base='espuma_blanda', verbose=False)
    fi = np.linspace(105, 995, 91)
    rho_i, _ = fl.rho_C(fi)
    fe = crear_fluido('mixta', 'asintotico', 'jfm_pei', f=fi, base='espuma_blanda', verbose=False)    # exacto en los puntos intermedios
    rho_e, _ = fe.rho_C(fi)
    err = np.max(np.abs(rho_i / rho_e - 1))
    fila('E interpolación PCHIP (log|rho|, fase) en puntos intermedios', f"{err:.2e}", '0', '2e-2', err < 2e-2, '[VERIFICADO]')
    # k0' con celda cilindro (necesita FEniCSx)
    try:
        import permeo_geometria as pg, permeo_celda as pc
        inf = pg.cilindro_recto(0.5e-3, 3e-3, cierre='abierto', ruta_msh=f'{directorio}/e_cil.msh')
        c = pc.CeldaPermeo(inf, verbose=False)
        th = c.termico()
        e = abs(th['k0p'] / (0.5e-3**2 / 8) - 1)
        fila("E k0' = R^2/8 (cilindro)", f"{e:.2e}", '0', '1e-3', e < 1e-3, '[VERIFICADO]')
        fila("E Lambda' = R (cilindro: 2 Omega/(2 pi R l) = R)", f"{th['Lambda_p']/0.5e-3-1:.1e}", '0', '1e-6', abs(th['Lambda_p'] / 0.5e-3 - 1) < 1e-6, '[VERIFICADO]')
    except ImportError as ex:
        fila("E k0' = R^2/8", 'n/d (sin dolfinx)', '', '', False, '[VERIFICADO]')
    return filas


def puerta_E_celda(directorio='.'):
    """Puerta E con el motor de celda (necesita FEniCSx): Re H>0, 0<=alpha<=1 por morfología y térmico, interpolación PCHIP contra cálculo exacto."""
    filas = []
    def fila(n, v, r, t, ok, e): filas.append((n, v, r, t, bool(ok), e))
    f = np.linspace(100, 1000, 31)
    for morf, term in (('conectada', 'adiabatico'), ('cerrada', 'adiabatico'), ('dead_end', 'adiabatico'), ('mixta', 'adiabatico'), ('conectada', 'lafarge')):
        fl = crear_fluido(morf, 'celda', 'jfm_pei', f=f, N=8, termico=term, directorio=directorio, verbose=False)
        rho, K = fl(2 * np.pi * f)
        ReH = (1j * 2 * np.pi * f * rho).real
        a = absorcion_capa(fl, f, 0.05, fl.phi)
        tag = f"{morf}/{term}"
        fila(f"E celda {tag}: Re H > 0 (min)", f"{ReH.min():.2e}", '>0', '', ReH.min() > 0, '[VERIFICADO]')
        fila(f"E celda {tag}: 0 <= alpha <= 1", f"[{a.min():.3f},{a.max():.3f}]", '[0,1]', '1e-9', a.min() > -1e-9 and a.max() < 1 + 1e-9, '[VERIFICADO]')
        if term == 'lafarge':
            th = fl.tabla.get('termo')
            fila("E lafarge: k0' [m^2] y Lambda' [m] de la celda JFM", f"{th['k0p']:.3e}", f"L'={th['Lambda_p']*1e3:.1f} mm", '', True, '[VERIFICADO]')
    fi = np.linspace(115, 985, 30)
    fl = crear_fluido('conectada', 'celda', 'jfm_pei', f=f, N=8, directorio=directorio, verbose=False)
    rho_i, _ = fl.rho_C(fi)
    dir_exacto = os.path.join(directorio, 'exacto'); os.makedirs(dir_exacto, exist_ok=True)       # otra caché: si no, el 'exacto' saldría de la tabla interpolada
    fe = crear_fluido('conectada', 'celda', 'jfm_pei', f=fi, N=8, directorio=dir_exacto, verbose=False)
    rho_e = fe.rho
    err = np.abs(rho_i / rho_e - 1)
    fila('E celda interpolación PCHIP vs exacto (puntos intermedios, max)', f"{err.max():.2e}", '0', '2e-2', err.max() < 2e-2, '[VERIFICADO]')
    fuera = (fi < 200) | (fi > 350)
    fila('E celda interpolación: max FUERA de 200-350 Hz (banda f_a-f_g)', f"{err[fuera].max():.2e}", '0', '2e-2', err[fuera].max() < 2e-2, '[VERIFICADO]')
    fila('E celda interpolación: mediana', f"{np.median(err):.2e}", '', '', True, '[VERIFICADO]')
    fila('E celda interpolación: f del máximo error [Hz]', f"{fi[np.argmax(err)]:.0f}", '', '', True, '[VERIFICADO]')
    return filas


if __name__ == '__main__':
    if '--test' in sys.argv:
        d = os.environ.get('PERMEO_TMP', '.')
        fl = puerta_E_celda(d) if 'celda' in sys.argv else puerta_E(d)
        print("| Puerta E | valor | ref | tol | res | etiqueta |")
        for x in fl:
            print(f"| {x[0]:<60} | {x[1]:>14} | {x[2]:>5} | {x[3]:>6} | {'PASS' if x[4] else 'FAIL'} | {x[5]} |")
        sys.exit(0 if all(x[4] for x in fl) else 1)
    print("python permeo_efectivo.py --test")
