# Inventario del código repetido del tubo (Paso 1 del módulo común `comun/tubo.py`)

Rama `modulo-comun-tubo`, desde `origin/main` @ `b36c28e` (merge del PR #23). **Solo lectura: no se editó ningún script.** Este documento espera tu aprobación (sección 5) antes de crear `comun/` y de mover nada.

Scripts comparados: `tarea_3/Tarea_3.py`, `tarea_3/tarea3_rapido.py` (la variante **oficial** de `tarea_3`, según `tarea_3/VARIANTES.md`, 2026-11-11), `tarea_4/Tarea_4.py` y `tarea_5/Tarea_5.py`. Las otras variantes se resumen en la sección 4 (informativo).

## 1. Cómo se comparó

1. Se extrajo cada fragmento (líneas citadas abajo, sobre `b36c28e`) y se hizo `diff -u` literal entre pares (sección 3).
2. Además, `ast` de Python con la docstring quitada y el nombre de la función normalizado: dos funciones "idénticas" tienen el mismo AST. Esto no distingue comentarios ni espacios, que sí aparecen en el diff.
3. Criterio de las categorías:
   - **Idéntica**: mismo AST y diff sin cambios de código (a lo sumo una docstring o un comentario).
   - **Equivalente con cambios de nombre**: mismas operaciones **en el mismo orden**, con otros nombres de variables, argumentos en lugar de globales, o método en lugar de función. Mismo resultado bit a bit esperable (se verifica con la regresión, no solo por lectura).
   - **Distinta**: otras operaciones, otra estructura, o equivalente solo en un caso particular (por ejemplo, solo en serie).

## 2. Tabla resumen

| Función | `Tarea_3.py` | `tarea3_rapido.py` | `Tarea_4.py` | `Tarea_5.py` | Veredicto | Propuesta |
| --- | --- | --- | --- | --- | --- | --- |
| **log** | no existe (usa `print`, sin `flush`) | `log` (l. 39) | `log` (l. 51) | `log` (l. 48) | rapido = T4 = T5: **idéntica** (diff vacío). T3: no tiene | **mover** (rapido, T4, T5). T3 no se toca |
| **reflexión** (R de dos micrófonos) | `_calc_R` (l. 363) y un bloque en línea (l. 266–271) | `calc_R_1` (l. 376) | `calc_R_1` (l. 224) | `reflexion(p1, p2, f, geo)` (l. 288) | rapido = T4: **idéntica** (solo cambia la docstring). T3 (las dos formas) y T5: **equivalente con cambios de nombre** (`freqs`/`f_`/`f`, `k_air`/`k_`, `H12`/`H_`, `geo.sep_mic`/`sep_mic`). T5 devuelve además `H12` | **mover** como `reflexion(p1, p2, f, c0, sep_mic, x_1) -> (H12, R)`; cada script conserva su nombre local como envoltorio de una línea |
| **absorcion** | no existe (en línea: `1 - np.abs(R_m)**2`, l. 271) | no existe (en línea, l. 519) | no existe (en línea, l. 567) | `absorcion(R)` (l. 298) | solo T5 la define; las otras tres escriben la misma expresión en línea | **mover** la de T5. Opcional (tu decisión, P3 abajo): reemplazar la línea en línea del barrido principal de T3, rapido y T4 |
| **localizar** (celda de cada micrófono) | `probe(fun, point)` (l. 219): **distinta** | `localizar(point)` (l. 354) | `localizar(point)` (l. 392) | `SistemaTubo.localizar` (l. 383) | rapido = T4: **idéntica**. T5: **equivalente con cambios de nombre** (`self.bb`, `self.domain`, `self.n_owned`). T3: **distinta** (no filtra celdas propias, evalúa en el acto y devuelve el valor; equivale a las otras solo en serie) | **mover** `localizar(point, bb, domain, n_owned)` (rapido, T4, T5). T3 no se toca |
| **leer_mics** | no existe (`probe` sobre `wh.sub(1).collapse()` en cada frecuencia): **distinta** | `leer_mics` (l. 364) | `leer_mics` (l. 402) | `SistemaTubo.leer_mics` (l. 389) | rapido = T4: **idéntica** (rapido tiene una docstring más). T5: **equivalente tras parametrizar**, pero no hace la copia `ph.x.array[:] = wh_.x.array[map_p]` (T5 resuelve solo la presión) y hace `scatter_forward` sobre la función que evalúa, no sobre otra | **mover solo la parte común** (evaluar en los dos puntos y `allreduce`): `evaluar_mics(fun, pts_celdas, comm)`. El `scatter_forward` y la copia por `map_p` se quedan en cada script (sección 3.5) |
| **KSP / MUMPS** | `solver = PETSc.KSP().create(...)` en el barrido principal (l. 240) y en `_barrido` (l. 349): **distinta** (un KSP nuevo por frecuencia, destruido después, **sin** `setFromOptions`) | `nuevo_ksp` (l. 339) | `nuevo_ksp` (l. 371) | `SistemaTubo.ksp` (l. 374) | rapido = T4: **idéntica**. T5: **equivalente con cambios de nombre** (`self.comm`, `self.A`, `self._ksp` en lugar de `comm`, `A`, `_ksp_unico`). T3: **distinta** | **mover** la creación `crear_ksp_mumps(comm, A)` (rapido, T4, T5); la caché (`_ksp_unico` / `self._ksp`) queda en cada script. T3 no se toca |
| **`mat_mumps_icntl_14 = 100`** (opción de PETSc antes de factorizar) | l. 15 | l. 35 | l. 44 | l. 38 | **idéntica** en las cuatro (T3 y las demás variantes también) | opcional (P4 abajo): `configurar_mumps()` |
| **bandas** (texto de bandas de frecuencia, `bandas(mask)`) | no existe | no existe | `bandas` (l. 446), usa `freq` global | no existe | única, sin duplicado en estos cuatro. Se repite en `tarea3_biot.py` (copia de T4) | **mover** a petición, con `freq` como argumento. Ver P1 |
| **bandas ±1σ** (suma cuadrática de las sensibilidades y `clip`) | `_post_sens` (l. 301): **distinta** (interpola) | bloque en `escribir` (l. 532): **distinta** | bloque (l. 581) | bloque (l. 515) | T4 = T5: **idénticas** (diff vacío, sección 3.7). rapido: **distinta numéricamente** (`dRabs` y `dA` a primer orden con fórmula analítica en lugar de `Rk = R_m + dR`; P13, `regresion/diagnostico_c0/INFORME.md`). T3: otra | **no mover** salvo que lo apruebes (P1): el bloque arma columnas del CSV (los nombres no se pueden tocar) |

**Resumen de efecto:** de las 7 funciones que pediste, 6 quedan en `comun/` (`log`, `reflexion`, `absorcion`, `localizar`, la parte común de `leer_mics`, `crear_ksp_mumps`) y `bandas` espera tu respuesta. Ninguna es **distinta numéricamente** entre `rapido`, `Tarea_4` y `Tarea_5` en lo que se mueve; las únicas distintas numéricamente son los bloques ±1σ de rapido y T3, que no se mueven. `Tarea_3.py` queda casi intacta: solo comparte la reflexión (y la absorción, si apruebas P3).

## 3. Diffs literales

Todos con `diff -u` entre los fragmentos extraídos (sobre `b36c28e`). Un diff vacío significa texto idéntico. Líneas de cada fragmento: `rapido` = `tarea3_rapido.py`, `T4` = `Tarea_4.py`, `T5` = `Tarea_5.py`, `T3` = `Tarea_3.py`.

### 3.1 `log` (rapido l. 39–41, T4 l. 51–53, T5 l. 48–50)

```
rapido -> T4: (vacío)
rapido -> T5: (vacío)
```

Texto común:

```python
def log(*a):
    if rank == 0:
        print(*a, flush=True)
```

`rank = comm.rank` con `comm = MPI.COMM_WORLD` en las tres. `Tarea_3.py` no tiene `log`: imprime con `print` (sin `flush`, en todos los procesos), así que cambiarlo sería otro cambio de comportamiento, no un movimiento.

### 3.2 Reflexión

```diff
### rapido -> T4  (rapido l. 376-381, T4 l. 224-229)
 def calc_R_1(p1, p2, f_):
-    """Procesamiento de dos micrófonos (mismos valores nominales que el código original)."""
+    """Procesamiento de dos micrófonos (idéntico a tarea3_materiales.py)."""
     with np.errstate(divide='ignore', invalid='ignore'):
         k_ = 2 * np.pi * f_ / c0
         H_ = p2 / (p1 + 1e-15)
```

```diff
### rapido -> T3._calc_R  (T3 l. 363-368)
-def calc_R_1(p1, p2, f_):
-    """Procesamiento de dos micrófonos (mismos valores nominales que el código original)."""
+def _calc_R(p1, p2, freqs):
+    """Mismo procesamiento de dos micrófonos de arriba (c0 nominal)."""
     with np.errstate(divide='ignore', invalid='ignore'):
-        k_ = 2 * np.pi * f_ / c0
+        k_ = 2 * np.pi * freqs / c0
         H_ = p2 / (p1 + 1e-15)
         return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)
```

```diff
### T4 -> T5  (T4 l. 224-229, T5 l. 288-295)
-def calc_R_1(p1, p2, f_):
-    """Procesamiento de dos micrófonos (idéntico a tarea3_materiales.py)."""
+def reflexion(p1, p2, f, geo):
+    """Procesamiento ISO 10534-2 de dos micrófonos (idéntico a Tarea_4.py): devuelve (H12, R), con R referida al plano x_front.
+    Acepta escalares (sensibilidades, controles F1) o arreglos (barridos): mismas operaciones en los dos casos."""
     with np.errstate(divide='ignore', invalid='ignore'):
-        k_ = 2 * np.pi * f_ / c0
-        H_ = p2 / (p1 + 1e-15)
-        return (H_ - np.exp(-1j * k_ * sep_mic)) / (np.exp(1j * k_ * sep_mic) - H_) * np.exp(2j * k_ * x_1)
+        k_ = 2 * np.pi * f / c0
+        H12 = p2 / (p1 + 1e-15)
+        R = (H12 - np.exp(-1j * k_ * geo.sep_mic)) / (np.exp(1j * k_ * geo.sep_mic) - H12) * np.exp(2j * k_ * geo.x_1)
+        return H12, R
```

Bloque en línea de `Tarea_3.py` (l. 266–271), que calcula `H12`, `R_m` y `A_m` del barrido principal:

```python
with np.errstate(divide='ignore', invalid='ignore'):
    k_air = 2 * np.pi * freq / c0
    H12   = p_mic2_arr / (p_mic1_arr + 1e-15)

    R_m   = (H12 - np.exp(-1j * k_air * sep_mic)) / (np.exp(1j * k_air * sep_mic) - H12) * np.exp(2j * k_air * x_1)
    A_m   = 1 - np.abs(R_m)**2
```

Mismas operaciones y mismo orden que `reflexion` de T5 (`k_air` = `k_`, `H12` = `H12`).

Lo que **cambia entre scripts y no es la función**: el valor de `c0`. En `Tarea_3.py` y `tarea3_rapido.py`, `c0 = 340.0`; en `Tarea_4.py` y `Tarea_5.py`, `c0 = np.sqrt(gamma P_0 / rho0)` (≈ 413.27 m/s en T5, según su hoja de ruta). Se pasa como argumento, así que cada script sigue usando el suyo. Lo mismo `sep_mic` (5.24e-2 en los cuatro) y `x_1` (`x_front - mic1_posx`, pero `x_front` depende de la geometría).

### 3.3 `localizar` / `probe`

```diff
### rapido -> T4  (rapido l. 354-358, T4 l. 392-396)
(vacío)

### T4 -> T5  (T5 l. 383-387, método de SistemaTubo)
-def localizar(point):
-    cands = geometry.compute_collisions_points(bb, point)
-    cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
-    cells = np.asarray([c for c in cells if c < n_owned], dtype=np.int32)
-    return cells[:1]
+    def localizar(self, point):
+        cands = geometry.compute_collisions_points(self.bb, point)
+        cells = geometry.compute_colliding_cells(self.domain, cands, point).links(0)
+        cells = np.asarray([c for c in cells if c < self.n_owned], dtype=np.int32)
+        return cells[:1]

### T4 -> T3.probe  (T3 l. 219-222)
-def localizar(point):
+def probe(fun, point):
     cands = geometry.compute_collisions_points(bb, point)
     cells = geometry.compute_colliding_cells(domain, cands, point).links(0)
-    cells = np.asarray([c for c in cells if c < n_owned], dtype=np.int32)
-    return cells[:1]
+    return np.asarray(fun.eval(point, cells[:1])).reshape(-1)
```

`probe` de T3 no filtra `c < n_owned` y evalúa de inmediato. En serie `n_owned` es el total de celdas, así que el filtro no quita nada y la primera celda es la misma; con MPI no es equivalente. Por eso se considera **distinta** y no se toca (T3 solo corre en serie).

### 3.4 KSP

```diff
### rapido -> T4  (rapido l. 338-349, T4 l. 370-381)
(idéntico; el diff solo muestra el comentario de la línea siguiente en rapido, fuera de la función)

### T4 -> T5  (T5 l. 374-381)
-_ksp_unico = None
-def nuevo_ksp():
-    global _ksp_unico
-    if _ksp_unico is not None: return _ksp_unico
-    k_ = PETSc.KSP().create(comm)
-    k_.setOperators(A)
-    k_.setType(PETSc.KSP.Type.PREONLY)
-    k_.getPC().setType(PETSc.PC.Type.LU)
-    k_.getPC().setFactorSolverType("mumps")
-    k_.setFromOptions()
-    _ksp_unico = k_
-    return k_
+    def ksp(self):
+        """KSP/MUMPS único (se crea la primera vez; luego solo se refactoriza)."""
+        if self._ksp is not None: return self._ksp
+        k_ = PETSc.KSP().create(self.comm)
+        k_.setOperators(self.A); k_.setType(PETSc.KSP.Type.PREONLY)
+        k_.getPC().setType(PETSc.PC.Type.LU); k_.getPC().setFactorSolverType("mumps")
+        k_.setFromOptions(); self._ksp = k_
+        return k_
```

El orden de llamadas a PETSc es el mismo en los tres: `create`, `setOperators`, `setType(PREONLY)`, `getPC().setType(LU)`, `getPC().setFactorSolverType("mumps")`, `setFromOptions`. En `Tarea_3.py` (l. 240 y 349) el solver se crea y se destruye en cada frecuencia, con las mismas cinco llamadas **sin** `setFromOptions`; podría dar lo mismo (la opción de MUMPS es global), pero no está demostrado y la regla es no unificar lo que no se probó idéntico.

### 3.5 `leer_mics`

```diff
### rapido -> T4  (rapido l. 364-374, T4 l. 402-411)
 def leer_mics(wh_):
-    """p en ambos micrófonos a partir de un vector solución en W (sin collapse por frecuencia)."""
     wh_.x.scatter_forward()
     ph.x.array[:] = wh_.x.array[map_p]
     out = []
(el resto idéntico)

### T4 -> T5  (T5 l. 389-398, método de SistemaTubo)
-def leer_mics(wh_):
-    wh_.x.scatter_forward()
-    ph.x.array[:] = wh_.x.array[map_p]
-    out = []
-    for pt, cell in ((pt_mic1, cell_mic1), (pt_mic2, cell_mic2)):
-        val = 0j
-        if len(cell) > 0:
-            val = complex(np.asarray(ph.eval(pt, cell)).reshape(-1)[0])
-        out.append(comm.allreduce(val, op=MPI.SUM))
-    return out[0], out[1]
+    def leer_mics(self, fun):
+        """Presión compleja en los dos micrófonos (suma MPI: solo el proceso dueño de la celda aporta)."""
+        fun.x.scatter_forward()
+        out = []
+        for pt, cell in ((self.pt_mic1, self.cell_mic1), (self.pt_mic2, self.cell_mic2)):
+            val = 0j
+            if len(cell) > 0:
+                val = complex(np.asarray(fun.eval(pt, cell)).reshape(-1)[0])
+            out.append(self.comm.allreduce(val, op=MPI.SUM))
+        return out[0], out[1]
```

Por qué solo la parte común: en rapido y T4 el `scatter_forward` se hace sobre el vector solución `wh_` (espacio mixto), luego se copia la presión a `ph` por `map_p` y se evalúa `ph`; en T5 se hace sobre la misma función que se evalúa. Si la función común hiciera el `scatter_forward`, en rapido/T4 lo haría sobre `ph` además del de `wh_`: una comunicación MPI más que no debería cambiar valores, pero no es un movimiento puro. Se deja en cada script y se mueve el bucle de evaluación y `allreduce`, que es lo repetido.

### 3.6 `bandas` (solo `Tarea_4.py`, l. 446–449)

```python
def bandas(mask):
    if not mask.any(): return 'ninguna'
    idx = np.where(mask)[0]; cortes = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    return '; '.join(f'{freq[c[0]]:.0f}-{freq[c[-1]]:.0f} Hz' for c in cortes)
```

Usa `freq` global. No existe en `Tarea_3.py`, `tarea3_rapido.py` ni `Tarea_5.py`. Hay otra copia idéntica en `tarea_4/tarea3_biot.py` (l. 444).

### 3.7 Bloque ±1σ (T4 l. 581–603, T5 l. 515–537, rapido l. 532–554)

```diff
### T4 -> T5
(vacío)

### T4 -> rapido
         for key in incert:
             dR = dRc[key]
-            Rk = R_m + dR
-            dRabs = np.abs(Rk) - np.abs(R_m)
-            dA = (1 - np.abs(Rk)**2) - A_m
+            dRabs = (np.conj(R_m) * dR).real / np.abs(R_m)    # d|R| a primer orden
+            dA = -2 * (np.conj(R_m) * dR).real                 # dA a primer orden (A = 1 - |R|^2)
```

Distinta numéricamente (a propósito: rapido linealiza, T4 y T5 evalúan `R_m + dR`; ver `regresion/diagnostico_c0/INFORME.md`). Unificarla cambiaría `dR_abs_por_*`, `dA_por_*` y las bandas de rapido.

## 4. Otras variantes (informativo; no entran en la propuesta salvo que lo pidas)

Comparación por AST de las mismas funciones en el resto de scripts de `tarea_3` y `tarea_4`:

| Script | Qué repite | Relación con los cuatro de arriba |
| --- | --- | --- |
| `tarea_4/tarea3_biot.py` | `log`, `calc_R_1`, `nuevo_ksp`, `localizar`, `leer_mics`, `bandas` | **AST idéntico** al de `Tarea_4.py` en las seis (es el mismo script con otro material por defecto, `tarea_4/VARIANTES.md`) |
| `tarea_3/tarea3_materiales.py` y `tarea_4/tarea3_materiales.py` | `log`, `calc_R_1`, `nuevo_ksp` (dos veces), `localizar` (dos veces), `leer_mics`, `leer_mics_f` | copias idénticas entre sí (mismo md5 `13554ef0…`). `log`, `calc_R_1`, `localizar`, la `nuevo_ksp` de la l. 463 y `leer_mics` tienen el **mismo AST** que rapido/T4; la `nuevo_ksp` de la l. 686 y `leer_mics_f` son otras |
| `tarea_3/tarea3_diagnostico.py` | `probe`, `calc_R` | `probe` = la de `Tarea_3.py`; `calc_R` = `_calc_R` de `Tarea_3.py` (mismo AST). KSP por frecuencia, como T3 |
| `tarea_3/tarea3_vidrio.py` | `probe`, `calc_R`, un KSP global | `probe` = la de `Tarea_3.py`; `calc_R` es la misma fórmula y el mismo orden que `_calc_R`, con otros nombres de variable (`k_air`, `H12`): equivalente con cambios de nombre |

Estas variantes **no se tocan** en la propuesta: no las nombraste, y `tarea_3/tarea3_materiales.py` y `tarea_4/tarea3_materiales.py` deben seguir siendo copias idénticas (la regresión cubre la de `tarea_4` solo mientras lo sean, `regresion/README.md` sección 4). Consecuencia: `tarea3_biot.py` quedaría como el único duplicado de `Tarea_4.py` con las funciones en línea (P2).

## 5. Propuesta de `comun/tubo.py` y preguntas para aprobar

### 5.1 Qué contendría (firmas)

Funciones puras (solo numpy; sin dolfinx), Paso 3:

| Función | Firma | Quién la usa |
| --- | --- | --- |
| `log` | `log(*a)`: imprime solo en el rango 0 de `MPI.COMM_WORLD` | rapido, T4, T5 |
| `reflexion` | `reflexion(p1, p2, f, c0, sep_mic, x_1) -> (H12, R)` | rapido (`calc_R_1`), T4 (`calc_R_1`), T5 (`reflexion`), T3 (`_calc_R` y bloque en línea) |
| `absorcion` | `absorcion(R) -> 1 - np.abs(R)**2` | T5; ver P3 |
| `bandas` | `bandas(mask, freq)` | T4; ver P1 |

Con dolfinx / PETSc (importados dentro de la función, para que el módulo se pueda importar sin ellos), Paso 4:

| Función | Firma | Quién la usa |
| --- | --- | --- |
| `localizar` | `localizar(point, bb, domain, n_owned)` | rapido, T4, T5 |
| `evaluar_mics` | `evaluar_mics(fun, pts_celdas, comm)`: evalúa en cada (punto, celda) y suma con `allreduce`; sin `scatter_forward` | rapido, T4, T5 |
| `crear_ksp_mumps` | `crear_ksp_mumps(comm, A)`: las seis llamadas de la sección 3.4, en ese orden; devuelve el KSP | rapido, T4, T5 |

En cada script se conservan los nombres locales (`calc_R_1`, `localizar`, `leer_mics`, `nuevo_ksp`, `reflexion`, `SistemaTubo.ksp`…) como envoltorios finos que llaman a `tubo`, para que los puntos de uso no cambien (T4 llama a `calc_R_1` 6 veces). El diff queda en cada script como "cuerpo de la función → llamada".

### 5.2 Cómo se importa

`sys.path.insert(0, <raíz del repo>)` en la cabecera de cada script (el repo se resuelve desde `__file__`, igual que hoy `Tarea_4.py` y `Tarea_5.py` hacen con `biot_coeficientes`) y `from comun import tubo`. Sin instalar nada. `regresion/correr.py` lanza los scripts desde el repo (`cwd` = carpeta de trabajo, script por su ruta del repo), así que `__file__` apunta al repo y funciona; `permeo_validar.py` lanza `Tarea_5.py` igual. Los casos derivados escriben una copia, pero solo existen para `tarea3_materiales.py`, que no se toca.

### 5.3 Verificación después de cada función movida

Entorno ya creado en esta sesión y verificado: `ENTORNO OK`, hash `9e7c0b9d…4cd0` (igual al de las referencias), `mpirun` presente.

Por cada commit, en los scripts **editados** (interpreto "los casos de tarea_3 y tarea_4" así; dime si quieres los 11 en cada paso):

- `comparar.py` de `Tarea_3.py` (≈ 20 min; solo en los commits que lo tocan: reflexión y, si se aprueba P3, absorción), `tarea3_rapido.py` (≈ 1 min), `Tarea_4.py` (< 1 min).
- Regresión de `Tarea_5.py` con caché fija, C1–C10 (≈ 5 min), incluido C10 con `mpirun -n 2` (T1: solo con la tabla de celda en caché).
- Dos fallos seguidos: me detengo y reporto.

Paso 5: `comparar.py --todos` de `tarea_3` y `tarea_4` y la regresión completa de `tarea_5` con C1v, C2v y C11 (≈ 85 min, en segundo plano).

### 5.4 Preguntas

- **P1. ¿Qué son las "bandas"?** Hay dos cosas con ese nombre. (a) `bandas(mask)`, el texto de bandas de frecuencia de `Tarea_4.py` (único, sin duplicado). (b) Las bandas ±1σ (`R_abs_inf/sup`, `A_inf/sup`): T4 = T5, pero rapido y T3 son distintas numéricamente y el bloque escribe columnas del CSV. Propuesta: mover (a) con `freq` como argumento (un commit, riesgo nulo); **no** mover (b).
- **P2. `tarea3_biot.py`.** Es el mismo script que `Tarea_4.py` y tiene las mismas seis funciones en línea. Propuesta: no tocarlo (sigue pasando su referencia con el código que tiene) y que decidas aparte si se vuelve a una sola copia (P2 de la hoja de `regresion`). Si prefieres que importe `comun` igual que `Tarea_4.py`, se agrega como commit aparte al final.
- **P3. `absorcion` en línea.** Mover la función de T5 y, además, reemplazar `A_m = 1 - np.abs(R_m)**2` del barrido principal en T3, rapido y T4 por `tubo.absorcion(R_m)`. Es la misma expresión; en T3 queda dentro del bloque que se reemplaza por la llamada a `reflexion`. No reemplazaría las demás apariciones (`dA = (1 - np.abs(Rk)**2) - A_m`, `1 - abs(calc_R_1(...))**2`, etc.: usan `abs` incorporado o mezclan términos). ¿Sí o solo la función de T5?
- **P4. `PETSc.Options()["mat_mumps_icntl_14"] = 100`.** Idéntica en los cuatro scripts. Si la agrego como `configurar_mumps()`, cada script la llama en el mismo lugar de la cabecera, antes de leer la malla. Propuesta: sí (es "configuración del solver lineal"), como último commit del Paso 4. ¿Sí o no?
- **P5. Alcance de `Tarea_3.py`.** Solo comparte la reflexión (y la absorción si P3 = sí). Su `log`, `probe`, KSP y bloque ±1σ son distintos y quedan. ¿De acuerdo en que `Tarea_3.py` y `tarea3_rapido.py` sean los dos scripts de `tarea_3` que se editan?
- **P6. Rama.** `modulo-comun-tubo` sale de `origin/main` @ `b36c28e`. Esta sesión tenía asignada la rama `claude/practical-hamilton-e647j2` (mismo commit); hago commits y push en `modulo-comun-tubo`, como pediste.

## 6. Notas que no son del inventario

- `log_mem` (rapido y T4, idéntica; T5 la quitó en R8) no estaba en tu lista y no se propone mover.
- `regresion/herramientas/` y `regresion/referencias*` no se tocan.
- Ninguna referencia se regenera; tampoco se cambia el nombre de ninguna columna de CSV (P12: `Tarea_5.py` conserva sus nombres sin unidad donde ya los tiene).
