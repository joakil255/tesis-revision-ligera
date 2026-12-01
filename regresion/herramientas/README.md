# Herramientas de la refactorización de tarea_5

| Archivo | Para qué |
| --- | --- |
| `verificar_entorno.sh` | Comprueba versiones, `PETSc.ScalarType = complex128` y que el hash del entorno sea el de `regresion/entorno.txt` (si no, las tolerancias de 1e-10 no valen). Necesita micromamba. Para la lista de qué paquete difiere: `regresion/verificar_entorno.py`. |
| `renombrar_tokenize.py` | `renombrar(src, mapa, ...)`: cambia identificadores usando `tokenize` (solo nombres de código: no toca textos, comentarios, atributos `x.nombre` ni argumentos `f(nombre=...)`). **Usar esto, no regex, para renombrar en `Tarea_5.py`** (ver trampas en `tarea_5/HOJA_DE_RUTA_REFACTOR.md`). |
| `medir_tiempos_C1.sh` | Tiempo de C1 alternando dos versiones de git (por defecto `origin/main` vs `HEAD`). |
| `refactor_t5_historico/r5.py`, `r6.py`, `r7.py` | Scripts que aplicaron los pasos R5–R7 (registro histórico). **Ya están aplicados: no volver a correrlos** (fallan a propósito por las aserciones de texto). Los pasos R1–R4 y R8 se hicieron con ediciones en la sesión; sus diffs están en los commits `1d8aaf1`…`3ad548c`. |
