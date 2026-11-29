---
name: ciclo-mision
description: Ciclo de commits de una misión de KoreX (pendiente → en-curso → en-auditoria), con la forma exacta de cada commit, del Reporte y de la fila de la cola. Úsala SIEMPRE que Fabian diga "corre la misión X", "abre la misión", "cierra la misión", "haz el reporte", o cuando se toque `misiones/cola.md` o un archivo `misiones/AAAA-MM-DD-*.md`.
---

# Ciclo de una misión

La fuente de verdad es `misiones/INSTRUCCIONES.md`; léelo primero. Esta skill es la parte que
el historial repite y que no hace falta pensar de nuevo cada vez: el orden de los commits y su forma.

## Secuencia de commits (siempre en este orden, en la rama que dicta la misión)

| # | Commit | Contenido |
|---|--------|-----------|
| 1 | `docs(misiones): misión N — criterios de aceptación ejecutables (<tema>)` | Sección «Criterios de aceptación ejecutables» llena (formato `misiones/plantilla.md`); estado `en-curso` en el archivo y en `cola.md` |
| 2 | `test(<scope>): tests de <tema> de la misión N, en rojo` | Solo si un criterio es un test nuevo. Debe fallar por la razón correcta antes del código |
| 3…k | `feat\|fix\|perf(<scope>): <qué cambia para el usuario> (misión N)` | El trabajo. Un commit por pieza revisable, no uno gigante |
| k+1 | `docs(misiones): Reporte de la misión N, en-auditoria` | Evidencia por criterio + salida de `python scripts/verify.py`; estado `en-auditoria` en archivo y cola |

Después: push de la rama y PR hacia `main`. Nunca merge.

## Reglas que el historial muestra que se olvidan

- **El criterio va antes del código.** Si la misión llega sin criterios, el commit 1 los escribe.
  Cada criterio = comando o test + resultado esperado, o artefacto observable. "Funciona" no es criterio.
- **Nunca `completada`.** Ese estado lo pone Mijo con orden de Fabian. Lo máximo que escribe Claude es `en-auditoria`.
- **Decisiones de Fabian se anotan con fecha** en la nota de la cola y en el archivo:
  `docs(misiones): misión N, <decisión> (decisión de Fabian)`. Sin fecha, la decisión se pierde.
- **Fallo preexistente** → evidencia de que ya fallaba en `main` en el Reporte + línea en
  `scripts/verify-known-failures.txt` con el id de la misión. No se arregla en silencio.
- **Alcance**: el Reporte lista los archivos tocados; cualquiera fuera de la misión se justifica o se revierte.

## Fila de la cola

```
| N | <Título> | en-curso | Rama `feat/...`; archivo `misiones/AAAA-MM-DD-slug.md`; <pendientes de Fabian / decisiones con fecha> |
```

## Reporte mínimo (sección «Reporte» del archivo)

1. Commits de la misión (hash corto + qué hace cada uno).
2. Tabla criterio → comando → salida real pegada (no parafraseada).
3. Salida de `python scripts/verify.py`.
4. Desviaciones y decisiones tomadas, numeradas, cada una con su porqué.
5. Pendientes que dependen de Fabian, explícitos.

Al cerrar, el bloque para Mijo va según la skill `reporte-mijo`.
