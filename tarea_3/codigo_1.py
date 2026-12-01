import numpy as np
import matplotlib.pyplot as plt 
j = 1j

## parametros del fluido (aire a 20°C y condiciones ambiente):

rho_0 = 1.204           # Densidad [kg/m^3]
eta = 1.84e-5           # Viscosidad dinámica [Pa.s]
kappa = 0.02567           # Conductividad térmica [W/mK]
c_p = 1006            # Capacidad calorífica [J/kg]
gamma = 1.4               # Razón de calores específicos
P_0 = 101325              # Presión de equilibrio [Pa]

## parametros del material granular (arreglo de esferas de vidrio):

a = 0.5e-3              # Radio de las esferas [m]
phi = 0.4               # Porosidad 
d = 0.05                # Espesor del material [m] (5 cm)

## defino mi parametro geometrico beta para los posteriores calculos:

beta = (1 - phi)**(1/3)

## Macroparametros necesarios para el calculo en materiales granulares (arreglo de esferas)

K_0 = (a**2 / (3 * beta**2)) * ((2 + 3 * beta**5) / (beta * (3 + 2 * beta**5)) - 1) # Permeabilidad estatica viscosa para material granular
theta_0 = (a**2 / 15) * ((5 - 9 * beta + 5 * beta**3 - beta**6) / beta**3) # Permeabilidad estatica termica para material granular
alpha_inf = (3 - phi) / 2 # tortuosidad
Lambda_v = a * (2/9) * phi * (3 - phi) / (1 - phi) # Tamaño caracteristico viscoso
Lambda_t = a * (2/3) * (phi / (1 - phi)) # Tamaño caractaristico termico 

## Los parametros anteriores no bastan para calcular los datos buscados. Necesito los siguientes:

omega_v = (phi * eta) / (rho_0 * K_0 * alpha_inf) # Frecuencia caracteristica viscosa
omega_t = (phi * kappa) / (rho_0 * c_p * theta_0) # Frecuencia caractaristica termica
M_v = (8 * K_0 * alpha_inf) / (phi * Lambda_v**2) # Factor de Forma viscoso
M_t = (8 * theta_0) / (phi * Lambda_t**2)         # Factor de forma termico

# 5. Rango de frecuencias
omega_ratio = np.logspace(-3, 3, 1000)
omega = omega_ratio * omega_t # Frecuencia angular
f = omega / (2 * np.pi)

## Los parametros anteriores se utilizaran para definir los siguientes:

K_omega = K_0 / ((j * omega / omega_v) + np.sqrt(1 + (j * omega / omega_v) * (M_v / 2))) # Permeabilidad dinamica viscosa [m^2]

theta_omega = theta_0 / ((j * omega / omega_t) + np.sqrt(1 + (j * omega / omega_t) * (M_t / 2))) # Permeabilidad dinamica termica [m^2]

## Parametros dinamicos de la rama viscosa/inercial:

rho_omega = eta / (j * omega * K_omega)                 # Densidad dinamica [kg/m^3]
alpha_omega = (phi * eta) / (j * omega * rho_0 * K_omega) # Tortuosidad dinamica
sigma_omega = eta / K_omega                             # Resistividad al flujo dinamica [Pa.s/m^2]

## Calculo de la compresibilidad dinamica efectiva y modulo de compresibilidad:

C_omega = (phi/P_0) * (1 - ((gamma -1)/gamma) * j * omega * rho_0 * c_p * (theta_omega/(phi*kappa))) # Compresibilidad dinamica efectiva C(w) [1/Pa]
K_bulk_omega = 1 / C_omega                               # Modulo de compresibilidad dinámico K(w) [Pa]

## Calculo de las propiedades del medio equivalente:

Z_c = np.sqrt(rho_omega * K_bulk_omega)                 # Impedancia caracteristica Z_c(w) [Pa.s/m]
k_c = omega * np.sqrt(rho_omega / K_bulk_omega)         # Numero de onda dinámico k_c(w) [rad/m]

## Calculo de la velocidad del sonido:

C_c = np.sqrt((j * omega * K_omega) / (eta * C_omega))

## calculo de impedancia superficial, reflexion y absorcion (con respaldo rigido a distancia d):

c_0 = np.sqrt(gamma * P_0 / rho_0)                      # Velocidad del sonido en aire libre [m/s]
Z_0 = rho_0 * c_0                                       # Impedancia del aire libre [Pa.s/m]
Z_w = -j * Z_c / np.tan(k_c * d)                        # Impedancia superficial Z_w(w) [Pa.s/m]
R_omega = (Z_w - Z_0) / (Z_w + Z_0)                     # Coeficiente de reflexión R(w)
A_omega = 1 - np.abs(R_omega)**2                        # Coeficiente de absorción A(w)

## parametros normalizados
C_0 = np.sqrt(gamma*P_0/rho_0)
k_0 = omega/C_0

C_n = C_c/C_0
k_n = k_c/k_0


# GRAFICADO POR CATEGORÍAS (GRUPOS INDIVIDUALES)

# GRUPO 1: PROPIEDADES MICROSCÓPICAS EFECTIVAS (Permeabilidades y Compresibilidad local)
fig1, ax1 = plt.subplots(1, 3, figsize=(16, 4.5))

ax1[0].loglog(omega_ratio, np.abs(K_omega), color='black', linewidth=1.5, label=r'$|\mathcal{K}(\omega)|$ [m$^2$]')
ax1[0].loglog(omega_ratio, np.abs(theta_omega), color='gray', linewidth=1.5, linestyle='--', label=r'$|\theta(\omega)|$ [m$^2$]')
ax1[0].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax1[0].set_title(r'Permeabilidades Dinámicas', fontsize=11, pad=10)
ax1[0].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax1[0].set_ylabel(r'Permeabilidad [m$^2$]', fontsize=10)
ax1[0].legend(loc='lower left', fontsize=8.5)
ax1[0].grid(True, which="both", ls="--", alpha=0.3)

ax1[1].loglog(omega_ratio, np.abs(C_omega), color='black', linewidth=1.5, label=r'$|\mathbf{C}(\omega)|$ [1/Pa]')
ax1[1].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax1[1].set_title(r'Compresibilidad Efectiva Dinámica', fontsize=11, pad=10)
ax1[1].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax1[1].set_ylabel(r'$\mathbf{C}(\omega)$ [1/Pa]', fontsize=10)
ax1[1].legend(loc='upper right', fontsize=8.5)
ax1[1].grid(True, which="both", ls="--", alpha=0.3)

ax1[2].loglog(omega_ratio, np.abs(K_bulk_omega)/1e5, color='black', linewidth=1.5, label=r'$|K(\omega)|$ [$\times 10^5$ Pa]')
ax1[2].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax1[2].set_title(r'Módulo de Compresibilidad Dinámico', fontsize=11, pad=10)
ax1[2].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax1[2].set_ylabel(r'$K(\omega)$ [$\times 10^5$ Pa]', fontsize=10)
ax1[2].legend(loc='upper left', fontsize=8.5)
ax1[2].grid(True, which="both", ls="--", alpha=0.3)

fig1.tight_layout()
plt.show()

# GRUPO 2: VARIABLES DE LA RAMA VISCOSA
fig2, ax2 = plt.subplots(1, 3, figsize=(16, 4.5))

ax2[0].loglog(omega_ratio, np.real(rho_omega), color='black', linewidth=1.5, label=r'Parte Real $Re(\rho)$')
ax2[0].loglog(omega_ratio, -np.imag(rho_omega), color='gray', linewidth=1.5, label=r'$-Im(\rho)$')
ax2[0].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax2[0].set_title(r'Densidad Dinámica Equivalente', fontsize=11, pad=10)
ax2[0].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax2[0].set_ylabel(r'$\rho(\omega)$ [kg/m$^3$]', fontsize=10)
ax2[0].legend(loc='upper right', fontsize=8.5)
ax2[0].grid(True, which="both", ls="--", alpha=0.3)

ax2[1].semilogx(omega_ratio, np.real(alpha_omega), color='black', linewidth=1.5, label=r'Parte Real $Re(\alpha)$')
ax2[1].semilogx(omega_ratio, -np.imag(alpha_omega), color='gray', linewidth=1.5, label=r'$-Im(\alpha)$')
ax2[1].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax2[1].set_title(r'Tortuosidad Dinámica', fontsize=11, pad=10)
ax2[1].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax2[1].set_ylabel(r'$\alpha(\omega)$', fontsize=10)
ax2[1].legend(loc='upper right', fontsize=8.5)
ax2[1].grid(True, which="both", ls="--", alpha=0.3)

ax2[2].loglog(omega_ratio, np.real(sigma_omega), color='black', linewidth=1.5, label=r'Parte Real $Re(\sigma)$')
ax2[2].loglog(omega_ratio, -np.imag(sigma_omega), color='gray', linewidth=1.5, label=r'$-Im(\sigma)$')
ax2[2].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax2[2].set_title(r'Resistividad al Flujo Dinámica', fontsize=11, pad=10)
ax2[2].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax2[2].set_ylabel(r'$\sigma(\omega)$ [Pa s/m$^2$]', fontsize=10)
ax2[2].legend(loc='upper right', fontsize=8.5)
ax2[2].grid(True, which="both", ls="--", alpha=0.3)

fig2.tight_layout()
plt.show()

# GRUPO 3: PROPIEDADES MACROSCÓPICAS DE PROPAGACIÓN
fig3, ax3 = plt.subplots(1, 3, figsize=(16, 4.5))

ax3[0].loglog(omega_ratio, np.real(Z_c), color='black', linewidth=1.5, label=r'Parte Real $Re(Z_c)$')
ax3[0].loglog(omega_ratio, -np.imag(Z_c), color='gray', linewidth=1.5, label=r'$-Im(Z_c)$')
ax3[0].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax3[0].set_title(r'Impedancia Característica $Z_c(\omega)$', fontsize=11, pad=10)
ax3[0].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax3[0].set_ylabel(r'$Z_c(\omega)$ [Pa s/m]', fontsize=10)
ax3[0].legend(loc='lower left', fontsize=8.5)
ax3[0].grid(True, which="both", ls="--", alpha=0.3)

ax3[1].loglog(omega_ratio, np.real(k_n), color='black', linewidth=1.5, label=r'Parte Real $Re(k_c/k_0)$')
ax3[1].loglog(omega_ratio, -np.imag(k_n), color='gray', linewidth=1.5, label=r'$-Im(k_c/k_0)$')
ax3[1].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax3[1].axhline(y=1.0, color='blue', linestyle='--', linewidth=1)
ax3[1].set_xlim([1e-3, 1e3])
ax3[1].set_ylim([1e-2, 1e2])
ax3[1].set_title(r'Número de Onda Normalizado $k_c/k_0$', fontsize=11, pad=10)
ax3[1].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax3[1].set_ylabel(r'$k_c / k_0$', fontsize=10)
ax3[1].legend(loc='lower left', fontsize=8.5)
ax3[1].grid(True, which="both", ls="--", alpha=0.3)

ax3[2].semilogx(omega_ratio, np.real(C_n), color='black', linewidth=1.5, label=r'Parte Real $Re(\mathcal{C}/c_0)$')
ax3[2].semilogx(omega_ratio, np.imag(C_n), color='gray', linewidth=1.5, label=r'Parte Imag $Im(\mathcal{C}/c_0)$')
ax3[2].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax3[2].axhline(y=1.0, color='blue', linestyle='--', linewidth=1)
ax3[2].set_xlim([1e-3, 1e3])
ax3[2].set_ylim([0, 1.2])
ax3[2].set_title(r'Velocidad del Sonido Normalizada $\mathcal{C}/c_0$', fontsize=11, pad=10)
ax3[2].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax3[2].set_ylabel(r'$\mathcal{C} / c_0$', fontsize=10)
ax3[2].legend(loc='upper left', fontsize=8.5)
ax3[2].grid(True, which="both", ls="--", alpha=0.3)

fig3.tight_layout()
plt.show()

# GRUPO 4: RESPUESTA ACÚSTICA SUPERFICIAL (Tubo de Impedancia)
fig4, ax4 = plt.subplots(1, 3, figsize=(16, 4.5))

ax4[0].loglog(omega_ratio, np.real(Z_w / Z_0), color='black', linewidth=1.5, label=r'$Re(Z_w / Z_0)$')
ax4[0].loglog(omega_ratio, np.abs(np.imag(Z_w / Z_0)), color='gray', linewidth=1.5, label=r'$|Im(Z_w / Z_0)|$')
ax4[0].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax4[0].set_title(r'Impedancia Superficial $Z_w(\omega) / Z_0$', fontsize=11, pad=10)
ax4[0].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax4[0].set_ylabel(r'$Z_w / Z_0$', fontsize=10)
ax4[0].legend(loc='lower left', fontsize=8.5)
ax4[0].grid(True, which="both", ls="--", alpha=0.3)

ax4[1].semilogx(omega_ratio, np.abs(R_omega), color='black', linewidth=1.5, label=r'Módulo $|R(\omega)|$')
ax4[1].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax4[1].set_xlim([1e-3, 1e3])
ax4[1].set_ylim([0, 1.05])
ax4[1].set_title(r'Coeficiente de Reflexión $R(\omega)$', fontsize=11, pad=10)
ax4[1].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax4[1].set_ylabel(r'$|R(\omega)|$', fontsize=10)
ax4[1].legend(loc='lower left', fontsize=8.5)
ax4[1].grid(True, which="both", ls="--", alpha=0.3)

ax4[2].semilogx(omega_ratio, A_omega, color='black', linewidth=1.5, label=r'Absorción $\mathcal{A}(\omega)$')
ax4[2].axvline(x=1.0, color='red', linestyle='--', linewidth=1)
ax4[2].set_xlim([1e-3, 1e3])
ax4[2].set_ylim([0, 1.05])
ax4[2].set_title(r'Coeficiente de Absorción $\mathcal{A}(\omega)$', fontsize=11, pad=10)
ax4[2].set_xlabel(r'$\omega / \omega_t$', fontsize=10)
ax4[2].set_ylabel(r'$\mathcal{A}(\omega)$', fontsize=10)
ax4[2].legend(loc='upper left', fontsize=8.5)
ax4[2].grid(True, which="both", ls="--", alpha=0.3)

fig4.tight_layout()
plt.show()