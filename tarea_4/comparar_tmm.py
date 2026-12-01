import sys
import numpy as np, pandas as pd
import biot_coeficientes as bc

def jcal_esferas(a, phi):
    beta = (1 - phi)**(1/3)
    K0 = (a**2/(3*beta**2))*((2+3*beta**5)/(beta*(3+2*beta**5)) - 1)
    th0 = (a**2/15)*((5-9*beta+5*beta**3-beta**6)/beta**3)
    return dict(phi=phi, sigma=bc.AIRE['eta_aire']/K0, alpha_inf=(3-phi)/2,
                Lambda=a*(2/9)*phi*(3-phi)/(1-phi), Lambda_p=a*(2/3)*phi/(1-phi), k0_p=th0)

csv_path, mat = sys.argv[1], sys.argv[2]          # mat: espuma | esferas
if mat == 'espuma':
    par = dict(**bc.AIRE, phi=0.97, sigma=25e3, alpha_inf=1.02, Lambda=90e-6, Lambda_p=180e-6,
               k0_p=bc.AIRE['eta_aire']/25e3, rho1=30.0, E_s=1.5e5, nu_s=0.30, eta_s=0.10, Ks=None)
else:
    par = dict(**bc.AIRE, **jcal_esferas(0.5e-3, 0.40), rho1=1500.0, E_s=1e8, nu_s=0.30, eta_s=0.05, Ks=None)

df = pd.read_csv(csv_path)
def columna(*nombres):   # [regresión] acepta los nombres nuevos (con unidad) y los antiguos
    return df[next(n for n in nombres if n in df.columns)].values
f = columna('f [Hz]', 'f_Hz')
c0 = bc.c0_aire(par)
R_t = np.array([bc.R_de_Z(bc.impedancia_capa_biot(2*np.pi*fi, par, 0.05), par['rho0'], c0) for fi in f])
A_t = 1 - np.abs(R_t)**2
A_f = df['A [-]'].values
R_f = columna('R_Re [-]', 'R_Re') + 1j*columna('R_Im [-]', 'R_Im')
print("max |A_FEM - A_TMM|  =", np.max(np.abs(A_f - A_t)))
print("max ||R|_FEM - |R|_TMM| =", np.max(np.abs(np.abs(R_f) - np.abs(R_t))))
print("max |R_FEM - R_TMM|  =", np.max(np.abs(R_f - R_t)))
for k in range(0, len(f), 11):
    print(f"{f[k]:6.0f} Hz  A_FEM={A_f[k]:.4f}  A_TMM={A_t[k]:.4f}")