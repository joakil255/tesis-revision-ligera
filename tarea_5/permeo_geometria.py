# Fase 2, Etapa C: mallas gmsh de la celda axisimétrica (r, z) de medios permeo-elásticos.
# Coordenadas del plano gmsh: x = r [m], y = z [m]. Elementos: triángulos lineales (se usarán P2-P1 de Taylor-Hood en la Etapa D).
#
# Truco geométrico (pedido): el plano de la película está en z = 0 y z = l (el MISMO plano en una celda periódica), así la película
# queda en el borde de la celda y sus dos caras son el borde inferior ('pelicula_inf') y el superior ('pelicula_sup'): no hace falta
# cortar el dominio. Las dos caras tienen la misma velocidad (la película se mueve con el fluido a ambos lados).
#
# Grupos físicos (curvas): fluido (superficie) | pared (rígida, v = 0) | pelicula_inf | pelicula_sup | periodica_inf | periodica_sup | eje
#   cierre = 'pelicula': película elástica en esos bordes
#            'rigido'  : esos bordes pasan a 'pared' (pared fija, equivale a modos apagados)
#            'abierto' : esos bordes pasan a 'periodica_*' (sin película: el fluido atraviesa el plano)
# Tamaño de malla: al menos 2 elementos P2 dentro del espesor viscoso delta_v = sqrt(2 eta/(rho0 w)) en f_max (70 um a 1 kHz) junto a
# paredes y película: h_pared = delta_v/2. Crecimiento gradual con campo Distance+Threshold (pendiente 0.25).
#
# Uso:  python permeo_geometria.py --test
import os
import sys
import math
import numpy as np
import gmsh

ETA_AIRE, RHO0_AIRE = 1.84e-5, 1.204
GRUPOS = {'fluido': 1, 'pared': 2, 'pelicula_inf': 3, 'pelicula_sup': 4, 'periodica_inf': 5, 'periodica_sup': 6, 'eje': 7}


def espesor_viscoso(f, eta=ETA_AIRE, rho0=RHO0_AIRE):
    """delta_v = sqrt(2 eta/(rho0 w)) [m] a la frecuencia f [Hz] (70 um a 1 kHz en aire)."""
    return math.sqrt(2 * eta / (rho0 * 2 * math.pi * f))


def _escala_env():
    """(ESCALA, ESCALA_T) desde PERMEO_ESCALA y PERMEO_ESCALA_T (1/0)."""
    return float(os.environ.get('PERMEO_ESCALA', '1.0')), os.environ.get('PERMEO_ESCALA_T', '0') == '1'


def _construir(nombre, vertices, aristas, periodicas, translacion_z, f_max, factor_malla, h_max, ruta_msh):
    """Construye y mallea un polígono (r, z).
    vertices: lista [(r, z)] en orden antihorario. aristas: lista de (grupo) por arista i: vertices[i] -> vertices[i+1].
    periodicas: lista de pares (i_esclava, i_maestra) de aristas (esclava = maestra + (0, translacion_z)).
    Devuelve un dict con los conteos y la malla escrita en ruta_msh."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add(nombre)
    geo = gmsh.model.geo
    h_w = espesor_viscoso(f_max) / 2 * factor_malla
    h_far = h_max * factor_malla
    pts = [geo.addPoint(r, z, 0, h_far) for (r, z) in vertices]
    n = len(pts)
    lineas = [geo.addLine(pts[i], pts[(i + 1) % n]) for i in range(n)]
    lazo = geo.addCurveLoop(lineas)
    sup = geo.addPlaneSurface([lazo])
    for (i_s, i_m) in periodicas:
        # setPeriodic(dim, esclavas, maestras, transformación afín maestra -> esclava): x_esclava = A x_maestra
        gmsh.model.geo.synchronize()
        T = [1, 0, 0, 0, 0, 1, 0, translacion_z, 0, 0, 1, 0, 0, 0, 0, 1]
        gmsh.model.mesh.setPeriodic(1, [lineas[i_s]], [lineas[i_m]], T)
    geo.synchronize()
    # grupos físicos
    por_grupo = {}
    for i, g in enumerate(aristas):
        por_grupo.setdefault(g, []).append(lineas[i])
    gmsh.model.addPhysicalGroup(2, [sup], GRUPOS['fluido'], 'fluido')
    for g, ls in por_grupo.items():
        gmsh.model.addPhysicalGroup(1, ls, GRUPOS[g], g)
    # campo de tamaño: Distance a paredes y película (no a periódicas ni eje)
    cerca = [lineas[i] for i, g in enumerate(aristas) if g in ('pared', 'pelicula_inf', 'pelicula_sup')]
    fld = gmsh.model.mesh.field
    fd = fld.add("Distance")
    fld.setNumbers(fd, "CurvesList", cerca)
    fld.setNumber(fd, "Sampling", 200)
    ft = fld.add("Threshold")
    fld.setNumber(ft, "InField", fd)
    fld.setNumber(ft, "SizeMin", h_w)
    fld.setNumber(ft, "SizeMax", h_far)
    fld.setNumber(ft, "DistMin", 0.0)
    fld.setNumber(ft, "DistMax", (h_far - h_w) / 0.25)      # pendiente de crecimiento 0.25 (gradual)
    fld.setAsBackgroundMesh(ft)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.model.mesh.generate(2)
    gmsh.write(ruta_msh)
    # datos de la malla para la puerta C
    nodos, _, _ = gmsh.model.mesh.getNodes()
    tipos, _, nodos_el = gmsh.model.mesh.getElements(2)
    info = dict(n_nodos=len(nodos), n_tri=sum(len(t) for t in nodos_el) // 3 if len(tipos) else 0, h_pared=h_w, h_max=h_far)
    # verificación de periodicidad: pares de nodos maestro/esclavo y sus coordenadas
    per = []
    for (i_s, i_m) in periodicas:
        tag_m, ns, nm, _ = gmsh.model.mesh.getPeriodicNodes(1, lineas[i_s])
        cs = np.array([gmsh.model.mesh.getNode(int(t))[0][:2] for t in ns])
        cm = np.array([gmsh.model.mesh.getNode(int(t))[0][:2] for t in nm])
        n_vert_s = len(gmsh.model.mesh.getNodes(1, lineas[i_s], includeBoundary=True)[0])
        n_vert_m = len(gmsh.model.mesh.getNodes(1, lineas[i_m], includeBoundary=True)[0])
        err = float(np.max(np.abs(cs - cm - np.array([0.0, translacion_z])))) if len(cs) else 0.0
        per.append(dict(n_vert_esclava=n_vert_s, n_vert_maestra=n_vert_m, error_coord=err, n_pares=len(ns)))
    info['periodicidad'] = per
    gmsh.finalize()
    return info


def _volumen_malla(ruta_msh):
    """Volumen axisimétrico de la malla: sum 2 pi r_centroide A_tri [m^3] (exacto para triángulos rectos) y por grupo (solo 'fluido')."""
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.open(ruta_msh)
    nodos_tag, coords, _ = gmsh.model.mesh.getNodes()
    xyz = {int(t): coords[3 * i:3 * i + 3] for i, t in enumerate(nodos_tag)}
    V = 0.0
    tipos, _, nodos_el = gmsh.model.mesh.getElements(2)
    for tip, ne in zip(tipos, nodos_el):
        assert tip == 2, "se esperan triángulos lineales"
        tri = np.array(ne, dtype=int).reshape(-1, 3)
        for a, b, c in tri:
            pa, pb, pc = xyz[a], xyz[b], xyz[c]
            A = 0.5 * abs((pb[0] - pa[0]) * (pc[1] - pa[1]) - (pc[0] - pa[0]) * (pb[1] - pa[1]))
            V += 2 * math.pi * (pa[0] + pb[0] + pc[0]) / 3 * A
    gmsh.finalize()
    return V


def _preparar(escala, escala_t, factor_malla):
    esc_env, esct_env = _escala_env()
    escala = esc_env if escala is None else escala
    escala_t = esct_env if escala_t is None else escala_t
    if escala != 1.0 and not escala_t:
        print(f"AVISO [SUPUESTO]: ESCALA = {escala:g} con ESCALA_T = 0: el espesor t de la película NO se escala; la frecuencia de resonancia "
              f"cambia (f1 ~ t/R^2 -> escala como 1/ESCALA^2 a t fijo, y D/m_s no cambia).", flush=True)
    return escala, escala_t


# ------------------------------------------------------------------ C2/C4 (comparten topología): tubo coaxial con película en z = 0 y z = l
def tubo_coaxial(r0, rc, tc, w, t0, escala=None, escala_t=None, cierre='pelicula', f_max=1000.0, factor_malla=1.0, h_max=None,
                 ruta_msh=None, nombre='tubo_coaxial'):
    """Celda de [JFM2017 Fig. 4b] / [WM2022 Fig. 9 a,b,c] (misma topología). Longitudes en [m] (se multiplican por ESCALA).
    Dominio = {0<=r<=r0, 0<=z<=t0} menos el anillo sólido {rc<=r<=rc+w, 0<=z<=tc}.
    Película en z = 0 y z = t0 para 0<=r<=rc. Periódicas en z para rc+w<r<r0. Pared rígida: r = r0, el anillo, y z = t0 con rc<=r<=rc+w
    (cara inferior del anillo de la celda siguiente). Eje r = 0 (v_r = 0).
    Devuelve dict: archivo, grupos, phi, Omega_f [m^3], Omega_celda [m^3], Gamma_p [m^2] (área de UNA película, pi rc^2), R_pelicula [m], l_celda [m]."""
    escala, escala_t = _preparar(escala, escala_t, factor_malla)
    s = escala
    r0, rc, tc, w, t0 = (x * s for x in (r0, rc, tc, w, t0))
    V = [(0, 0), (rc, 0), (rc, tc), (rc + w, tc), (rc + w, 0), (r0, 0), (r0, t0), (rc + w, t0), (rc, t0), (0, t0)]
    g_f = {'pelicula': ('pelicula_inf', 'pelicula_sup'), 'rigido': ('pared', 'pared'), 'abierto': ('periodica_inf', 'periodica_sup')}[cierre]
    # aristas i: V[i] -> V[i+1]
    A = [g_f[0],            # 0: (0,0)-(rc,0) película inferior
         'pared',           # 1: pared interior del anillo r = rc
         'pared',           # 2: tapa del anillo z = tc
         'pared',           # 3: pared exterior del anillo r = rc+w
         'periodica_inf',   # 4: (rc+w,0)-(r0,0)
         'pared',           # 5: pared exterior r = r0
         'periodica_sup',   # 6: (r0,t0)-(rc+w,t0)
         'pared',           # 7: z = t0 sobre el anillo (cara inferior del anillo siguiente)
         g_f[1],            # 8: película superior (rc,t0)-(0,t0)
         'eje']             # 9: eje
    pares = [(6, 4)]
    if cierre == 'abierto':
        pares.append((8, 0))
    sep_min = min(rc, w, r0 - rc - w, tc, t0 - tc if t0 > tc else t0)
    hm = h_max if h_max is not None else min(0.5 * sep_min, 0.002 * s)
    ruta_msh = ruta_msh or f"malla_{nombre}_{cierre}_e{escala:g}_m{factor_malla:g}.msh"
    info = _construir(nombre, V, A, pares, t0, f_max, factor_malla, hm, ruta_msh)
    Om_celda = math.pi * r0**2 * t0
    Om_f = Om_celda - math.pi * ((rc + w)**2 - rc**2) * tc
    info.update(archivo=ruta_msh, grupos=GRUPOS, cierre=cierre, escala=escala, factor_t=(escala if escala_t else 1.0),
                Omega_celda=Om_celda, Omega_f=Om_f, phi=Om_f / Om_celda, Gamma_p=math.pi * rc**2, R_pelicula=rc, l_celda=t0, tipo='tubo_coaxial')
    return info


def jfm_tubos_coaxiales(escala=None, escala_t=None, cierre='pelicula', **kw):
    """C2: celda de [JFM2017 Fig. 4b], en mm: r0 = 23, rc = 17, tc = 20, w = 3, t0 = 30 (g = r0 - rc - w = 3). phi debe dar 0.860 [PAPER]."""
    mm = 1e-3
    return tubo_coaxial(23 * mm, 17 * mm, 20 * mm, 3 * mm, 30 * mm, escala, escala_t, cierre, nombre='jfm', **kw)


def wm_tubo_interno(l=3e-2, R=2.1e-2, rd=1.5e-2, ld=1.5e-2, w=0.2e-2, cierre='abierto', escala=None, escala_t=None, posicion_tubo='centrado', **kw):
    """C4: celda de [WM2022 Fig. 9], en cm: l = 3, R = 2.1, rd = 1.5, ld = 1.5, w = 0.2.
    cierre: 'abierto' (M_a: tubo abierto-abierto sin película) | 'rigido' (M_b: un extremo cerrado con pared rígida) |
            'pelicula' (M_c: ese extremo con película de radio rd, poro conectado) | 'poro_cerrado' (M_e: película de radio R cierra TODO el poro).
    M_a, M_b, M_c tienen la misma topología que la celda de [JFM2017 Fig. 4b] (tubo de longitud ld con película en el plano z = 0 = l): se reutiliza
    tubo_coaxial; en ellas la posición del tubo no importa porque la celda es periódica.
    M_e: la posición del tubo en z IMPORTA. posicion_tubo = 'centrado' ([SUPUESTO] pedido por el usuario) | 'base' (tubo a ras de la película, que es lo
    que sugiere la Fig. 9e de [WM2022]: película arriba y tubo en la base; por periodicidad queda pegado a la película)."""
    if cierre in ('abierto', 'rigido', 'pelicula'):
        return tubo_coaxial(R, rd, ld, w, l, escala, escala_t, cierre, nombre='wm', **kw)
    if cierre != 'poro_cerrado':
        raise ValueError("cierre: abierto | rigido | pelicula | poro_cerrado")
    return _wm_poro_cerrado(l, R, rd, ld, w, escala, escala_t, posicion_tubo, **kw)


def _wm_poro_cerrado(l, R, rd, ld, w, escala, escala_t, posicion_tubo, f_max=1000.0, factor_malla=1.0, h_max=None, ruta_msh=None):
    """M_e: dominio [0,R]x[0,l] menos el anillo {rd<=r<=rd+w, z_a<=z<=z_a+ld}. Película en z = 0 y z = l (0<=r<=R); pared r = R y el anillo."""
    escala, escala_t = _preparar(escala, escala_t, factor_malla)
    s = escala
    l, R, rd, ld, w = (x * s for x in (l, R, rd, ld, w))
    za = (l - ld) / 2 if posicion_tubo == 'centrado' else 0.0
    if posicion_tubo == 'base':
        # a ras de la película: el anillo toca el plano z = 0; para que el dominio siga siendo simplemente conexo se usa el polígono con el anillo en el borde
        V = [(0, 0), (rd, 0), (rd, ld), (rd + w, ld), (rd + w, 0), (R, 0), (R, l), (0, l)]
        A = ['pelicula_inf', 'pared', 'pared', 'pared', 'pelicula_inf', 'pared', 'pelicula_sup', 'eje']
        # el segmento (rd+w,0)-(R,0) también es película; (rd,0)-(rd+w,0) está dentro del anillo (no es frontera)
        A = ['pelicula_inf', 'pared', 'pared', 'pared', 'pelicula_inf', 'pared', 'pelicula_sup', 'eje']
        V = [(0, 0), (rd, 0), (rd, ld), (rd + w, ld), (rd + w, 0), (R, 0), (R, l), (0, l)]
        pares = []
        hole = None
    else:
        V = [(0, 0), (R, 0), (R, l), (0, l)]
        A = ['pelicula_inf', 'pared', 'pelicula_sup', 'eje']
        pares = []
    sep_min = min(rd, w, R - rd - w, ld, l - ld if l > ld else l)
    hm = h_max if h_max is not None else min(0.5 * sep_min, 0.002 * s)
    ruta_msh = ruta_msh or f"malla_wm_poro_cerrado_{posicion_tubo}_e{escala:g}_m{factor_malla:g}.msh"
    if posicion_tubo == 'base':
        info = _construir('wm_cerrado', V, A, pares, l, f_max, factor_malla, hm, ruta_msh)
    else:
        info = _construir_con_agujero('wm_cerrado', V, A, [(rd, za), (rd + w, za), (rd + w, za + ld), (rd, za + ld)], f_max, factor_malla, hm, ruta_msh)
    Om_celda = math.pi * R**2 * l
    Om_f = Om_celda - math.pi * ((rd + w)**2 - rd**2) * ld
    info.update(archivo=ruta_msh, grupos=GRUPOS, cierre='poro_cerrado', escala=escala, factor_t=(escala if escala_t else 1.0), posicion_tubo=posicion_tubo,
                Omega_celda=Om_celda, Omega_f=Om_f, phi=Om_f / Om_celda, Gamma_p=math.pi * R**2, R_pelicula=R, l_celda=l, tipo='wm_poro_cerrado')
    return info


def _construir_con_agujero(nombre, vertices, aristas, agujero, f_max, factor_malla, h_max, ruta_msh):
    """Como _construir pero con un agujero rectangular (anillo sólido) cuya frontera es 'pared'. Sin periodicidad (todo Dirichlet)."""
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.add(nombre)
    geo = gmsh.model.geo
    h_w = espesor_viscoso(f_max) / 2 * factor_malla
    h_far = h_max * factor_malla
    pts = [geo.addPoint(r, z, 0, h_far) for (r, z) in vertices]
    n = len(pts)
    lineas = [geo.addLine(pts[i], pts[(i + 1) % n]) for i in range(n)]
    ph = [geo.addPoint(r, z, 0, h_far) for (r, z) in agujero]
    lh = [geo.addLine(ph[i], ph[(i + 1) % len(ph)]) for i in range(len(ph))]
    sup = geo.addPlaneSurface([geo.addCurveLoop(lineas), geo.addCurveLoop(lh)])
    geo.synchronize()
    por_grupo = {}
    for i, g in enumerate(aristas):
        por_grupo.setdefault(g, []).append(lineas[i])
    por_grupo.setdefault('pared', []).extend(lh)
    gmsh.model.addPhysicalGroup(2, [sup], GRUPOS['fluido'], 'fluido')
    for g, ls in por_grupo.items():
        gmsh.model.addPhysicalGroup(1, ls, GRUPOS[g], g)
    cerca = [lineas[i] for i, g in enumerate(aristas) if g != 'eje'] + lh
    fld = gmsh.model.mesh.field
    fd = fld.add("Distance"); fld.setNumbers(fd, "CurvesList", cerca); fld.setNumber(fd, "Sampling", 200)
    ft = fld.add("Threshold"); fld.setNumber(ft, "InField", fd)
    fld.setNumber(ft, "SizeMin", h_w); fld.setNumber(ft, "SizeMax", h_far); fld.setNumber(ft, "DistMin", 0.0)
    fld.setNumber(ft, "DistMax", (h_far - h_w) / 0.25)
    fld.setAsBackgroundMesh(ft)
    for o, v in (("Mesh.MeshSizeFromPoints", 0), ("Mesh.MeshSizeFromCurvature", 0), ("Mesh.MeshSizeExtendFromBoundary", 0), ("Mesh.Algorithm", 6)):
        gmsh.option.setNumber(o, v)
    gmsh.model.mesh.generate(2)
    gmsh.write(ruta_msh)
    nodos, _, _ = gmsh.model.mesh.getNodes()
    tipos, _, nodos_el = gmsh.model.mesh.getElements(2)
    info = dict(n_nodos=len(nodos), n_tri=sum(len(t) for t in nodos_el) // 3 if len(tipos) else 0, h_pared=h_w, h_max=h_far, periodicidad=[])
    gmsh.finalize()
    return info


def _rect(nombre, R, l, escala, escala_t, cierre, f_max, factor_malla, h_max, ruta_msh, tipo):
    """Rectángulo [0,R]x[0,l]: película/pared/periódica en z = 0 y z = l, pared en r = R, eje r = 0."""
    escala, escala_t = _preparar(escala, escala_t, factor_malla)
    R, l = R * escala, l * escala
    g = {'pelicula': ('pelicula_inf', 'pelicula_sup'), 'rigido': ('pared', 'pared'), 'abierto': ('periodica_inf', 'periodica_sup')}[cierre]
    V = [(0, 0), (R, 0), (R, l), (0, l)]
    A = [g[0], 'pared', g[1], 'eje']
    # arista 2 va (R,l)->(0,l): esclava de la 0 (0,0)->(R,0) con traslación l. Orientación opuesta: gmsh la resuelve con la transformación afín.
    pares = [(2, 0)] if cierre == 'abierto' else []
    hm = h_max if h_max is not None else min(0.5 * min(R, l), 0.002 * escala)
    ruta_msh = ruta_msh or f"malla_{nombre}_{cierre}_e{escala:g}_m{factor_malla:g}.msh"
    info = _construir(nombre, V, A, pares, l, f_max, factor_malla, hm, ruta_msh)
    info.update(archivo=ruta_msh, grupos=GRUPOS, cierre=cierre, escala=escala, factor_t=(escala if escala_t else 1.0), Omega_celda=math.pi * R**2 * l,
                Omega_f=math.pi * R**2 * l, phi=1.0, Gamma_p=math.pi * R**2, R_pelicula=R, l_celda=l, tipo=tipo)
    return info


def cilindro_recto(R, l, escala=None, escala_t=None, cierre='abierto', f_max=1000.0, factor_malla=1.0, h_max=None, ruta_msh=None):
    """C1: cilindro de radio R [m] y longitud de celda l [m], periódico en z (prueba de Zwikker-Kosten). Con cierre != 'abierto' equivale a cerrada_disco."""
    return _rect('cilindro', R, l, escala, escala_t, cierre, f_max, factor_malla, h_max, ruta_msh, 'cilindro_recto')


def cerrada_disco(R, l, escala=None, escala_t=None, cierre='pelicula', f_max=1000.0, factor_malla=1.0, h_max=None, ruta_msh=None):
    """C3: cilindro de radio R [m] cerrado por película en z = 0 y z = l [m] (todo el borde es Dirichlet: poro cerrado)."""
    return _rect('cerrada', R, l, escala, escala_t, cierre, f_max, factor_malla, h_max, ruta_msh, 'cerrada_disco')


# ------------------------------------------------------------------ figura y puerta C
def guardar_figura(ruta_msh, ruta_png, titulo=''):
    """Dibuja la malla (triángulos) y colorea las curvas por grupo físico. Guarda ruta_png."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.open(ruta_msh)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    idx = {int(t): i for i, t in enumerate(tags)}
    xy = coords.reshape(-1, 3)[:, :2]
    tipos, _, ne = gmsh.model.mesh.getElements(2)
    tri = np.vectorize(idx.get)(np.array(ne[0], dtype=int)).reshape(-1, 3)
    fig, ax = plt.subplots(figsize=(6, 7))
    ax.triplot(xy[:, 0] * 1e3, xy[:, 1] * 1e3, tri, lw=0.2, color='0.5')
    col = {'pared': 'k', 'pelicula_inf': 'tab:red', 'pelicula_sup': 'tab:red', 'periodica_inf': 'tab:blue', 'periodica_sup': 'tab:blue', 'eje': 'tab:green'}
    for dim, tag in gmsh.model.getPhysicalGroups(1):
        nombre = gmsh.model.getPhysicalName(dim, tag)
        for ent in gmsh.model.getEntitiesForPhysicalGroup(dim, tag):
            nt, nc, _ = gmsh.model.mesh.getNodes(1, ent, includeBoundary=True)
            c = nc.reshape(-1, 3)
            o = np.argsort(c[:, 1] * 1e3 + c[:, 0])
            ax.plot(c[o, 0] * 1e3, c[o, 1] * 1e3, '.', ms=1.5, color=col.get(nombre, 'm'))
    ax.set_xlabel('r [mm]'); ax.set_ylabel('z [mm]'); ax.set_aspect('equal'); ax.set_title(titulo + '\nnegro: pared, rojo: película, azul: periódica, verde: eje')
    fig.savefig(ruta_png, dpi=150, bbox_inches='tight')
    plt.close(fig)
    gmsh.finalize()


def puerta_C(verbose=True, directorio='.'):
    filas = []
    def fila(n, v, ref, tol, ok, et):
        filas.append((n, v, ref, tol, bool(ok), et))
    casos = [('C1 cilindro_recto (abierto)', lambda: cilindro_recto(0.5e-3, 3e-3, cierre='abierto', ruta_msh=f'{directorio}/m_c1.msh', f_max=1000)),
             ('C2 jfm (pelicula)', lambda: jfm_tubos_coaxiales(ruta_msh=f'{directorio}/m_c2.msh')),
             ('C2 jfm (abierto)', lambda: jfm_tubos_coaxiales(cierre='abierto', ruta_msh=f'{directorio}/m_c2a.msh')),
             ('C3 cerrada_disco', lambda: cerrada_disco(17e-3, 20e-3, ruta_msh=f'{directorio}/m_c3.msh')),
             ('C4 M_c (pelicula rd)', lambda: wm_tubo_interno(cierre='pelicula', ruta_msh=f'{directorio}/m_c4c.msh')),
             ('C4 M_e centrado', lambda: wm_tubo_interno(cierre='poro_cerrado', posicion_tubo='centrado', ruta_msh=f'{directorio}/m_c4e.msh')),
             ('C4 M_e base', lambda: wm_tubo_interno(cierre='poro_cerrado', posicion_tubo='base', ruta_msh=f'{directorio}/m_c4eb.msh'))]
    infos = {}
    for nombre, fn in casos:
        inf = fn(); infos[nombre] = inf
        V = _volumen_malla(inf['archivo'])
        err = abs(V / inf['Omega_f'] - 1)
        fila(f"{nombre}: volumen malla vs analítico [{inf['n_tri']} tri]", f"{err:.1e}", '0', '1e-3', err < 1e-3, '[VERIFICADO]')
        for k, p in enumerate(inf['periodicidad']):
            ok = p['n_vert_esclava'] == p['n_vert_maestra'] and p['error_coord'] < 1e-12 * max(1.0, inf['l_celda'])
            fila(f"{nombre}: periódica {k}: vértices {p['n_vert_esclava']}={p['n_vert_maestra']}, err coord", f"{p['error_coord']:.1e}", 'pares', '1e-12', ok, '[VERIFICADO]')
    phi = infos['C2 jfm (pelicula)']['phi']
    fila('C2 porosidad phi', f"{phi:.4f}", '0.860', '5e-4', abs(phi - 0.860) < 5e-4, '[PAPER]')
    fig = f'{directorio}/permeo_malla_jfm.png'
    guardar_figura(infos['C2 jfm (pelicula)']['archivo'], fig, 'C2 jfm: celda tubos coaxiales')
    guardar_figura(infos['C4 M_e centrado']['archivo'], f'{directorio}/permeo_malla_wm_Me.png', 'C4 M_e (poro cerrado, tubo centrado)')
    fila('figuras de la malla guardadas', os.path.basename(fig), 'archivo', '', os.path.exists(fig), '[VERIFICADO]')
    if verbose:
        print("| Puerta C (nombre)                                                      | valor     | ref   | tolerancia | res  | etiqueta     |")
        for f_ in filas:
            print(f"| {f_[0]:<70} | {f_[1]:>9} | {f_[2]:>5} | {f_[3]:>10} | {'PASS' if f_[4] else 'FAIL':<4} | {f_[5]:<12} |")
        print("\nTamaños de malla: h_pared = delta_v(1 kHz)/2 =", f"{espesor_viscoso(1000)/2*1e6:.1f} um", "(>= 2 elementos P2 en delta_v)")
        for k, v in infos.items():
            print(f"  {k}: nodos {v['n_nodos']}, triángulos {v['n_tri']}, phi = {v['phi']:.4f}")
    return filas


if __name__ == '__main__':
    if '--test' in sys.argv:
        import tempfile
        d = os.environ.get('PERMEO_TMP', '.')
        fl = puerta_C(directorio=d)
        sys.exit(0 if all(x[4] for x in fl) else 1)
    print("python permeo_geometria.py --test")
