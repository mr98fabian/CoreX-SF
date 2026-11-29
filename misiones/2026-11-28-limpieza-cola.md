# Misión: Reconciliar la cola de misiones con main

- **ID:** 2026-11-28-limpieza-cola (misión 28)
- **Estado:** en-auditoria
- **Rama:** `chore/limpieza-cola`, desde `origin/main` = `e0e818a`
- **Repo:** CoreX-SF

## Objetivo

Poner `misiones/cola.md` al día con `origin/main`: marcar `completada` solo las filas con evidencia
de merge, actualizar sus notas y dejar intactas las que no la tienen. Sin cambios de código.

## Criterios de aceptación ejecutables

| # | Criterio | Comando | Resultado esperado |
|---|----------|---------|--------------------|
| 1 | Toda fila `completada` nueva cita su merge commit | `git merge-base --is-ancestor <tip de la rama> origin/main` + `git log origin/main --merges \| grep /<rama>` | exit 0 y un merge por fila |
| 2 | Ninguna fila sin fusionar cambia de estado | `git branch -r --no-merged origin/main` | ninguna de esas ramas aparece en una fila cambiada |
| 3 | Sin conflictos contra main | `git merge-tree --write-tree origin/main chore/limpieza-cola` | exit 0, sin `CONFLICT` |
| 4 | Puerta compartida en verde | `python scripts/verify.py` | `verify: OK` |

## Reporte

### Método

`git fetch origin` y, para cada fila `en-auditoria` o `en-curso`: tip de `origin/<rama>` →
`git merge-base --is-ancestor <tip> origin/main` → merge commit con
`git log origin/main --merges | grep -F "/<rama>"`. Ramas sin fusionar
(`git branch -r --no-merged origin/main`): `chore/skills-proyecto`, `tmp/ci-test-roto`,
`verificacion/push-1-0-9` (M24). Ninguna corresponde a una fila cambiada.

### Filas cambiadas a `completada` (18)

| Fila | Rama | Tip de la rama | PR | Merge en main |
|------|------|----------------|----|---------------|
| 3 | `chore/kit-ia-neutro` | `55d2775` | #6 | `36adbde` |
| 4 | `feat/correos-notificacion` | `3d0388a` | #7 | `baffb64` |
| 5 | `feat/calendario-serie-diaria` | `a446f33` | #8 | `6a885d4` |
| 7 | `perf/command-center-cache` | `299036f` | #9 | `0a163d0` |
| 10 | `chore/ci-bloqueo` | `4f525a3` | #3 | `da1c6b3` |
| 11 | `chore/verificacion-origen` | `2e42f50` | #5 | `2da3256` |
| 12 | `chore/equipo-qa` | `6a2d444` | #12 | `868eae6` |
| 13 | `verificacion/mision-13-smtp` | `657f585` | #23 | `22517c9` |
| 14 | `docs/auditoria-numeros` | `62316a9` | #13 | `ac910cb` |
| 15 | `audit/seguridad-prelanzamiento` | `2476f96` | #19 | `c1b99d9` |
| 16 | `fix/carrera-primer-acceso` | `911e980` | #15 | `65ab9de` |
| 17 | `feat/fuente-unica-numeros` | `d65cbd9` | #14 | `b607c69` |
| 18 | `feat/rediseno-cimientos` | `fe301ca` | #17 | `24905ea` |
| 19 | `feat/rediseno-composicion` | `b7aad76` | #18 | `661f47a` |
| 20 | `fix/plaid-sin-auth` | `555ce66` | #20 | `a110ae9` |
| 21 | `fix/endurecimiento-pre-lanzamiento` | `397055e` | #21 | `9cb8c50` |
| 22 | `feat/reset-password` | `66e795e` | #24 | `95d256a` |
| 23 | `release/1.0.9` | `557d9cd` | #25 | `5428c7d` |

Notas nuevas: cada fila abre con «Fusionada en main (PR #N, merge `hash`)» y conserva rama y
archivo. Los pendientes que siguen vivos fuera del merge se mantienen en la nota para no perderlos:

- **13:** H-1 resuelto en la misión 22.
- **14:** D1–D4 corregidos en la misión 17.
- **15:** 6 medias y 7 bajas siguen pendientes de decisión de Fabian; inventario de Railway pendiente.
- **17:** la sonda de concordancia de Mijo contra producción sigue aparte.
- **19:** prueba del papá y prueba de identidad siguen pendientes de Fabian.
- **21:** la verificación de headers de korexf.com en producción sigue aparte.
- **23:** push verificado en la misión 24; AAB 1.0.9 en Pruebas internas desde 2026-11-28; smoke
  test en emulador API 36.1. Quitadas las notas viejas «push sin verificar» y «subida a Play pendiente».

### Filas que NO toqué

| Fila | Estado | Motivo |
|------|--------|--------|
| 9 | `en-curso` | Hay merge (PR #11, `43c1e06`, rama `docs/mision-9-prueba-stripe`) y la compra de prueba **sí se hizo** el 2026-11-23: el checkout de Stripe (modo test) se pagó, la suscripción quedó en periodo de prueba hasta el 2026-11-30 y los webhooks respondieron 200. El informe fusionado es anterior a esa compra y por eso dice «Todavía no se ha hecho ninguna compra». Lo único pendiente es la decisión FTC sobre el copy de precio/impuestos (trabajada en la M29, PR #28). Además, la cola dice `en-curso` y el archivo `en-auditoria`. Lo decide Mijo. |
| 6 | `bloqueada` | Fuera del alcance (no es `en-auditoria` ni `en-curso`). |
| 24, 26, 27 | sin fila | Por orden de la misión: la M24 vive en `verificacion/push-1-0-9`, sin fusionar. |

### Desviaciones y decisiones

1. **Archivos de misión sin tocar.** Los 18 archivos siguen diciendo `Estado: en-auditoria`;
   la misión pide reconciliar la cola, no los archivos. Si Mijo quiere el cambio, es una línea por archivo.
2. **`completada` escrita por Claude.** La skill `ciclo-mision` prohíbe que Claude escriba
   `completada`; aquí lo hago porque es la orden expresa de esta misión (Mijo con la venia de Fabian).
3. **Commits sin fusionar en el checkout principal:** la rama local `feat/rediseno-composicion` tiene
   `e358532` (skills) y `64d1d9f` (corridas QA) por encima de `b7aad76`. No son trabajo de la M19 y no
   cambian la fila 19, pero no están en main.
4. **`verify.py` no fue no-op:** en una worktree nueva sin `node_modules`, la primera corrida falló
   en vitest, eslint y build (`'tsc' is not recognized`). Fallo del entorno, no del cambio: tras `npm ci`, todo en verde.

### Salida de `python scripts/verify.py` (segunda corrida, tras `npm ci`)

```
verify: backend:pytest OK (30s)
verify: backend:alembic-heads OK (1s)
verify: frontend:vitest OK (60s)
verify: frontend:eslint OK (11s)
verify: frontend:build OK (17s)
verify: OK
```

### `git merge-tree` contra main

```
$ git merge-tree --write-tree origin/main chore/limpieza-cola
8dd1752b3730dbfb3a75a2a9527e706f5a93814d
exit=0
```

Sin conflictos (la rama sale de `origin/main` = `e0e818a` y solo toca `misiones/`).

### Commits de la misión

1. `docs(misiones): misión 28, cola reconciliada con main (18 filas completadas con su merge)`: cola + este archivo.
2. `docs(misiones): Reporte de la misión 28, en-auditoria`: evidencia de `merge-tree`.

### Pendientes de Mijo / Fabian

- Decidir la fila 9: la compra demo ya se hizo (2026-11-23); falta solo la decisión FTC del copy (M29).
- Crear el PR de esta rama (no creado, por orden de la misión).
