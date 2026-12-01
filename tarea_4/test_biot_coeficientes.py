# Tests unitarios de biot_coeficientes.py (validación 6a y parte de 6b/6d). Ejecutar:  python test_biot_coeficientes.py
import numpy as np
from biot_coeficientes import *

A = AIRE
c0 = c0_aire(A)

def esferas(a=0.5e-3, phi=0.40, **extra):
    """JCAL de un empaquetado de esferas con las MISMAS relaciones que el modelo 'granular' de tarea3_materiales.py."""
    beta = (1 - phi)**(1/3)
    K0 = (a**2 / (3 * beta**2)) * ((2 + 3 * beta**5) / (beta * (3 + 2 * beta**5)) - 1)
    th0 = (a**2 / 15) * ((5 - 9 * beta + 5 * beta**3 - beta**6) / beta**3)
    p = dict(phi=phi, sigma=A['eta_aire'] / K0, alpha_inf=(3 - phi) / 2, Lambda=a * (2/9) * phi * (3 - phi) / (1 - phi),
             Lambda_p=a * (2/3) * phi / (1 - phi), k0_p=th0, rho1=(1 - phi) * 2500.0, E_s=1e8, nu_s=0.3, eta_s=0.05, Ks=None, **A)
    p.update(extra)
    return p

espuma = dict(phi=0.97, sigma=25e3, alpha_inf=1.02, Lambda=90e-6, Lambda_p=180e-6, k0_p=4e-9, rho1=30.0,
              E_s=1.5e5, nu_s=0.3, eta_s=0.1, Ks=None, **A)     # SUPUESTO típico de espuma blanda (no es dato medido)

resultados = []
def check(nombre, ok, detalle=''):
    resultados.append((nombre, bool(ok)))
    print(('PASA  ' if ok else 'FALLA ') + nombre + (f'   [{detalle}]' if detalle else ''))

# ---- 1. límites de alpha(w) y K(w)
p = esferas()
w_hf = 2 * np.pi * 1e9
check('alpha(w->inf) = alpha_inf', abs(alpha_JKD(w_hf, p['phi'], p['sigma'], p['alpha_inf'], p['Lambda'], A['rho0'], A['eta_aire']) / p['alpha_inf'] - 1) < 1e-3)
w_lf = 2 * np.pi * 1e-4
rho_lf = A['rho0'] * alpha_JKD(w_lf, p['phi'], p['sigma'], p['alpha_inf'], p['Lambda'], A['rho0'], A['eta_aire'])
check('rho_eq(w->0) -> phi sigma/(j w)   (5.37)', abs(1j * w_lf * rho_lf / (p['phi'] * p['sigma']) - 1) < 1e-3)
K_hf = K_Lafarge(w_hf, p['phi'], p['Lambda_p'], p['k0_p'], A['rho0'], A['kappa'], A['c_p'], A['gamma'], A['P_0'])
K_lf = K_Lafarge(w_lf, p['phi'], p['Lambda_p'], p['k0_p'], A['rho0'], A['kappa'], A['c_p'], A['gamma'], A['P_0'])
check('K(w->inf) = gamma P0 (adiabático)', abs(K_hf / (A['gamma'] * A['P_0']) - 1) < 1e-3)
check('K(w->0) = P0 (isotérmico)', abs(K_lf / A['P_0'] - 1) < 1e-3)

# ---- 2. JCAL de esferas = modelo 'granular' validado de tarea3_materiales.py (por volumen total: /phi)
def propiedades_granular(omega, a, phi, rho0, eta, kappa, c_p, gamma, P_0):      # copia literal de tarea3_materiales.py
    j = 1j
    beta = (1 - phi)**(1/3)
    K_0 = (a**2 / (3 * beta**2)) * ((2 + 3 * beta**5) / (beta * (3 + 2 * beta**5)) - 1)
    theta_0 = (a**2 / 15) * ((5 - 9 * beta + 5 * beta**3 - beta**6) / beta**3)
    alpha_inf = (3 - phi) / 2
    Lambda_v = a * (2/9) * phi * (3 - phi) / (1 - phi)
    Lambda_t = a * (2/3) * (phi / (1 - phi))
    omega_v = (phi * eta) / (rho0 * K_0 * alpha_inf)
    omega_t = (phi * kappa) / (rho0 * c_p * theta_0)
    M_v = (8 * K_0 * alpha_inf) / (phi * Lambda_v**2)
    M_t = (8 * theta_0) / (phi * Lambda_t**2)
    K_w = K_0 / ((j * omega / omega_v) + np.sqrt(1 + (j * omega / omega_v) * (M_v / 2)))
    th_w = theta_0 / ((j * omega / omega_t) + np.sqrt(1 + (j * omega / omega_t) * (M_t / 2)))
    return eta / (j * omega * K_w), 1 / ((phi / P_0) * (1 - ((gamma - 1) / gamma) * j * omega * rho0 * c_p * (th_w / (phi * kappa))))
err = 0
for f in (100, 300, 635, 1000, 5000):
    w = 2 * np.pi * f
    rg, Kg = propiedades_granular(w, 0.5e-3, 0.40, A['rho0'], A['eta_aire'], A['kappa'], A['c_p'], A['gamma'], A['P_0'])
    re, Ke = fluido_poros(w, p)
    err = max(err, abs(re / p['phi'] / rg - 1), abs(Ke / p['phi'] / Kg - 1))
check("JCAL(esferas)/phi == propiedades_granular (rho y K)", err < 1e-12, f'err={err:.1e}')

# ---- 3. identidades algebraicas de Biot
w = 2 * np.pi * 400
for nombre, par in (('esferas', esferas()), ('espuma', espuma)):
    cf = coef_biot(w, par)
    phi = par['phi']
    ok1 = abs(cf['rho11'] + cf['rho12'] - par['rho1']) < 1e-9 * par['rho1']
    ok2 = abs(cf['rho12'] + cf['rho22'] - phi * A['rho0']) < 1e-12
    ok3 = abs(cf['Q'] / cf['R'] - (1 - phi) / phi) < 1e-12
    ok4 = abs(cf['gam'] + phi * (1 + cf['Q'] / cf['R']) - phi**2 * A['rho0'] / cf['rho22']) < 1e-12      # = phi/alpha (cap. 13)
    ok5 = abs(cf['cK']) < 1e-12
    check(f'identidades rho11+rho12=rho1, rho12+rho22=phi rho0, Q/R=(1-phi)/phi, gamma+phi(1+Q/R)=phi^2 rho0/rho22, cK=0 [{nombre}]', ok1 and ok2 and ok3 and ok4 and ok5)

# ---- 4. P,Q,R generales (6.18)-(6.20) con Ks -> infinito == simplificados (6.26)-(6.28)
c_s = coef_biot(w, esferas())
c_g = coef_biot(w, esferas(Ks=1e30))
check('P,Q,R generales con Ks->inf == simplificados', all(abs(c_g[k] / c_s[k] - 1) < 1e-9 for k in ('P', 'Q', 'R')))
c_f = coef_biot(w, esferas(Ks=3.5e10))
check('cK = Kb/Ks = 1 - phi(1+Q/R)  (6.A / cap. 13)', abs(c_f['cK'] - c_f['Kb'] / 3.5e10) < 1e-6 * abs(c_f['Kb'] / 3.5e10), f"cK={c_f['cK']:.3e}")

# ---- 5. phi -> 1, sigma -> 0, marco liviano: una onda es la del aire (k = w/c0); sin pérdidas
pl = dict(phi=0.99999, sigma=1e-9, alpha_inf=1.0, Lambda=1e3, Lambda_p=1e3, k0_p=1e3, rho1=1e-6, E_s=1.0, nu_s=0.3, eta_s=0.0, Ks=None, **A)
cf = coef_biot(w, pl, sin_perdidas=True)
d, mu, d3 = ondas_biot(w, cf)
k_aire = w / c0
dmin = min(d, key=lambda z: abs(abs(z) - k_aire))
check('phi->1, sigma->0: una onda compresional = onda del aire (w/c0)', abs(dmin / k_aire - 1) < 1e-3 and abs(dmin.imag) < 1e-3 * k_aire, f'|d|/k0={abs(dmin)/k_aire:.6f}')

# ---- 6. TMM 1D: determinante == forma cerrada (6.107)-(6.108) y límite rígido
for nombre, par, l in (('esferas', esferas(), 0.05), ('espuma', espuma, 0.05)):
    mx = 0
    for f in (100, 250, 635, 1000):
        wf = 2 * np.pi * f
        z1, z2 = impedancia_capa_biot(wf, par, l, metodo='det'), impedancia_capa_biot(wf, par, l, metodo='cerrada')
        mx = max(mx, abs(z1 / z2 - 1))
    check(f'TMM: det(6.106) == forma cerrada (6.107)-(6.108) [{nombre}]', mx < 1e-8, f'max rel={mx:.1e}')

pr = esferas(E_s=1e16)
mx = 0
for f in (100, 300, 700, 1000):
    wf = 2 * np.pi * f
    mx = max(mx, abs(impedancia_capa_biot(wf, pr, 0.05) / impedancia_capa_rigida(wf, pr, 0.05) - 1))
check('E->inf: Biot -> fluido equivalente de marco rígido sobre pared rígida', mx < 1e-3, f'max rel={mx:.1e}')

# ---- 7. controles físicos del TMM
Rl = [abs(R_de_Z(impedancia_capa_biot(2 * np.pi * f, esferas(), 0.05, sin_perdidas=True), A['rho0'], c0)) for f in (100, 400, 900)]
check('sin pérdidas (eta_s=0, alpha=alpha_inf, K=gamma P0): |R| = 1', max(abs(r - 1) for r in Rl) < 1e-9, f'{Rl}')
Rp = [abs(R_de_Z(impedancia_capa_biot(2 * np.pi * f, esferas(), 0.05), A['rho0'], c0)) for f in np.linspace(100, 1000, 50)]
check('con pérdidas: |R| <= 1 (signo e^{+jwt}: pasividad)', max(Rp) <= 1 + 1e-12 and min(Rp) < 1, f'max|R|={max(Rp):.6f}')

# ---- 8. Zwikker-Kosten y limp
check('f_d = sigma phi^2/(2 pi rho1)', abs(f_desacople(espuma) - espuma['sigma'] * espuma['phi']**2 / (2 * np.pi * espuma['rho1'])) < 1e-9)

print()
print(f'{sum(ok for _, ok in resultados)}/{len(resultados)} tests pasan')
raise SystemExit(0 if all(ok for _, ok in resultados) else 1)
