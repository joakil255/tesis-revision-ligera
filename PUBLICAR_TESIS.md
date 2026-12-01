# Publicar el repositorio para la tesis: tags y archivo para el comité

Guía para el autor. **Ningún comando de esta guía se ejecutó desde la sesión de trabajo**, salvo las pruebas de `git archive` del
§3, que se hicieron en una carpeta temporal y luego se borraron. Los tags se crean y empujan desde tu clon, porque el proxy de las
sesiones en la nube solo deja empujar ramas: el 2026-11-16, `git push origin validado-2026-11-16` dio `HTTP 403`
(`regresion/logs/verificacion_final/INFORME_VERIFICACION.md`, l. 98–103).

## 0. Por qué el comité no entra por un enlace público

- `papers/` tiene 6 archivos (19 MB), entre ellos los PDF de los artículos de Venegas y Boutin y el libro de Allard y Atalla, que
  **tienen derechos de autor** (`papers/README.md`). No se pueden redistribuir.
- Por eso el repositorio es **privado** y debe seguir siéndolo. El repositorio no tiene licencia (todos los derechos reservados;
  decisión del autor, 2026-11-22), así que nadie puede reutilizar el código sin tu permiso.
- El comité o el profesor guía pueden acceder de dos formas:
  1. **Invitación como colaborador** en GitHub (Settings → Collaborators, con rol *Read*). Ven todo, incluido `papers/`, sin que el
     repositorio deje de ser privado.
  2. **Un archivo comprimido del tag final sin `papers/`** (§3), por correo o por la plataforma de la universidad. Es también lo
     que se subiría a Zenodo si más adelante quieres un DOI. Zenodo publica el archivo, así que en ese caso conviene decidir
     antes una licencia.

## 1. Tag de la validación: `validado-2026-11-16` sobre `75d4a49`

`75d4a49` es el merge de la PR #39, con la regresión completa verificada: 33/33 PASA. El tag se creó en un contenedor que ya no
existe y **no está en GitHub** (el 2026-11-22, `git ls-remote --tags origin` no devolvió ningún tag). En tu clon, con `main` al
día:

```bash
git fetch origin
```

```bash
git tag -l validado-2026-11-16
```

Si el comando anterior no muestra nada, créalo con el mismo mensaje aprobado el 2026-11-16 (copiado del informe, l. 103):

```bash
git tag -a validado-2026-11-16 75d4a49 -m "Regresión completa verificada sobre 75d4a49 el 2026-11-16: 33/33 PASA (15 referencias de comparar.py; tarea_5 C1–C11, C1v, C2v; 3 pruebas cruzadas; validación elástica; test_biot_coeficientes). Entorno 9e7c0b9d…4cd0. Informe: regresion/logs/verificacion_final/INFORME_VERIFICACION.md (rama verificacion-final, 9ea45b2)."
```

Y empújalo:

```bash
git push origin validado-2026-11-16
```

## 2. Tag final: `tesis-v1.0`

Después de mergear la PR del empaquetado en `main`:

```bash
git checkout main
```

```bash
git pull origin main
```

Comprueba que el código de cálculo no cambió desde `75d4a49`. Este comando no debe listar nada: desde ese commit solo cambiaron
registros de `regresion/logs/` y documentos, tablas, figuras y scripts de resultados de `tarea_5/resultados_fase3/`.

```bash
git diff --name-only 75d4a49 HEAD -- tarea_1 tarea_2 tarea_3 tarea_4 comun ':(glob)tarea_5/*.py' regresion ':(exclude)regresion/logs'
```

Si no lista nada, crea el tag sobre el commit de `main` (aquí `HEAD`) y empújalo:

```bash
git tag -a tesis-v1.0 HEAD -m "Versión citada en la tesis: código sin cambios desde 75d4a49 (33/33 PASA)"
```

```bash
git push origin tesis-v1.0
```

`CITATION.cff` dice `version: "1.0"` y `date-released: 2026-11-22`. Si creas el tag otro día, cambia esa fecha **antes** de mergear
(o en un commit sobre `main` antes del tag), para que el archivo del tag diga la fecha real. El DOI y la URL del release quedan
vacíos hasta que existan.

## 3. Archivo del tag sin `papers/` (para el comité o para Zenodo)

Probado el 2026-11-22 con git 2.43.0 sobre la rama del empaquetado (mismo contenido que tendrá el tag). Se usa el *pathspec* de
exclusión `':(exclude)papers'`; si tu versión de git lo rechaza, usa la alternativa del final de esta sección.

**Completo** (todo lo rastreado menos `papers/`; 5665 archivos; **256 MB** en `.tar.gz`, **259 MB** en `.zip`, unos 40 s):

```bash
git archive --format=tar.gz --prefix=C-digos_tesis-tesis-v1.0/ -o C-digos_tesis-tesis-v1.0.tar.gz tesis-v1.0 -- . ':(exclude)papers'
```

```bash
git archive --format=zip --prefix=C-digos_tesis-tesis-v1.0/ -o C-digos_tesis-tesis-v1.0.zip tesis-v1.0 -- . ':(exclude)papers'
```

**Liviano** (además sin las cachés de celda, `*/cache/*`, que ocupan unos 400 MB sin comprimir; 4778 archivos; **100 MB** en
`.tar.gz`). Las cachés solo aceleran las corridas FEM nuevas: sin ellas, `Tarea_5.py` recalcula la celda. Las tablas, las figuras y
`indice_verificar.py` no las leen.

```bash
git archive --format=tar.gz --prefix=C-digos_tesis-tesis-v1.0/ -o C-digos_tesis-tesis-v1.0-liviano.tar.gz tesis-v1.0 -- . ':(exclude)papers' ':(exclude,glob)**/cache/**'
```

Comprobación: debe dar `0` (ningún archivo de `papers/` dentro):

```bash
tar -tzf C-digos_tesis-tesis-v1.0.tar.gz | grep -c "/papers/"
```

**Si tu git no acepta el pathspec**, marca `papers/` como no exportable **solo en tu clon** (el archivo
`.git/info/attributes` no se versiona) y archiva sin pathspec. Probado el 2026-11-22: excluye los 6 archivos de `papers/` y solo
deja la entrada vacía de la carpeta `papers/`.

```bash
echo "papers/** export-ignore" >> .git/info/attributes
```

```bash
git archive --format=tar.gz --prefix=C-digos_tesis-tesis-v1.0/ -o C-digos_tesis-tesis-v1.0.tar.gz tesis-v1.0
```

## 4. Lo que queda del lado del autor

- Crear y empujar los dos tags (§1 y §2): desde la sesión en la nube no se puede.
- Ajustar `date-released` en `CITATION.cff` si el tag no es del 2026-11-22.
- Decidir una licencia antes de publicar en Zenodo o hacer público cualquier archivo (hoy no hay licencia).
- No hacer público el repositorio mientras `papers/` esté en él.
