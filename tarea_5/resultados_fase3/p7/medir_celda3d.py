import sys, time
sys.path.insert(0, '/home/user/C-digos_tesis/tarea_5')
import permeo_celda3d as c3, permeo_modos_pelicula as pm
pel = pm.Pelicula(E=2e9, nu=0.36, rho_p=800.0, t=50e-6, T=1.0)
t = time.time(); info = c3.malla_cuarto('g.msh', h_pared=0.25e-3); print('malla', f'{time.time()-t:.1f} s', flush=True)
t = time.time(); cel = c3.Celda3D(info, pel, N=6, verbose=True); print('ensamblaje', f'{time.time()-t:.1f} s', flush=True)
t = time.time(); s = cel.resolver([500.0], N=6); print('1 frecuencia', f'{time.time()-t:.1f} s', 'K', s['K'][0], flush=True)
