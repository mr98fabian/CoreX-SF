# Misión: data-testid estables para la sonda QA
- **ID:** 2026-11-29-data-testid-sonda
- **Estado:** en-auditoria
- **Rama:** feat/data-testid-sonda
- **Repo:** CoreX-SF

## Objetivo
Que la sonda `qa/run.mjs` deje de romperse cuando cambia el copy: cada elemento que hoy encuentra por
texto o por rol en los 8 flujos lleva un `data-testid` estable, y la sonda los usa primero (el texto
queda solo como respaldo).

## Contexto
- La M30 (PR #33, ya fusionado en main como `4ce4724`) arregló el síntoma con un regex en
  `qa/run.mjs:113` («¡Cuenta creada!» → «Cuenta creada.»). Esta misión quita la causa.
- Fuente única: `qa/testids.json` lista cada id que la sonda usa. Un test de Vitest exige que cada id
  exista como `data-testid` en `frontend/src`, así un renombre rompe CI y no la sonda en producción.
- Se reutilizan los que ya existían (`login-submit`, `delete-start`, `delete-continue`, `delete-secret`,
  `delete-forever`, `due-day-input`).
- Sin cambios de copy ni de comportamiento: solo atributos `data-testid`.
- Modo estricto de la sonda: `QA_SOLO_TESTID=1` desactiva el respaldo por texto, para probar que los
  testids existen de verdad en el deploy contra el que corre.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba | Resultado esperado |
|---|----------|-------------------|--------------------|
| 1 | Cada id de `qa/testids.json` existe en el frontend | `cd frontend && npx vitest run src/qaTestids.test.ts` | rojo antes de añadir los atributos, verde después |
| 2 | La sonda usa testid primero y texto solo de respaldo | `grep -c "tid(" qa/run.mjs` y lectura del diff | todos los localizadores por texto/rol pasan por `tid()` |
| 3 | Copy y comportamiento intactos | `git diff origin/main...HEAD -- frontend/src` solo añade `data-testid` | cero líneas de copy cambiadas; vitest completo verde |
| 4 | Sonda 8/8 con los testids reales | `cd qa && QA_SOLO_TESTID=1 QA_BASE_URL=<preview de la rama> node run.mjs --regresion` | `VERDE`, 8 × PASA, corrida en `qa/corridas/`, `qa/ultima-verde.json` actualizado; si no se puede, se dice tal cual |
| 5 | Puerta compartida | `python scripts/verify.py` | `verify: OK` |
| 6 | Migraciones | sin migraciones | diff sin `backend/alembic` |

## No tocar
- Copy (ES/EN), estilos, lógica. Backend.

## Reporte (lo llena Claude al ejecutar)
- **Fecha:** 2026-11-29
- **Rama y commits:** `feat/data-testid-sonda` desde `origin/main` `4ce4724` (el PR #33 de la M30 ya estaba fusionado: no hay dependencia abierta).
  - `a3b4c95` criterios · `9e4dbfd` test en rojo · `4c1b26b` data-testid en la app · `c053bc6` sonda a testid-primero
  - `e191193` el test lee con `import.meta.glob` (el primer push rompió el build de Vercel: `tsc -b` compila los tests sin tipos de Node)
  - `9b14e72` corridas de la sonda + ajuste de la sonda para previews (ver desviación 2) · este commit, Reporte.

### Evidencia de los criterios
1. Test `frontend/src/qaTestids.test.ts` (38 casos, uno por id de `qa/testids.json`):
   - en rojo en `9e4dbfd`: `Tests  31 failed | 7 passed (38)` (los 7 verdes son los testids que ya existían: `login-submit`, `delete-start`, `delete-continue`, `delete-secret`, `delete-forever`, `due-day-input` y el del manifiesto no vacío).
   - en verde tras `4c1b26b`/`e191193`: `Tests  38 passed (38)`; `npx tsc -b` → exit 0.
2. `grep -c "tid(" qa/run.mjs` → `36`. Los únicos `getBy*` que quedan fuera de `tid()` son el canario (texto inexistente a propósito) y el respaldo de la casilla de términos (`Acepto los`), que solo se usa si el clic en la casilla no la marca. Los datos del usuario («QA Tarjeta Prueba», «QA Streaming», «Hola, QA») se buscan dentro del contenedor con testid: son datos, no copy.
3. Copy intacto. Comparé cada línea quitada de `frontend/src` con las añadidas sin los atributos `data-testid`/`testId`:
```
lineas - 33 + 45 | + sin equivalente: 3 | - sin equivalente: 1
   export function BankHeader({ greeting, title }: {      ← misma firma partida en 3 líneas
   greeting?: string; title?: string;
   }) {
   export function BankHeader({ greeting, title }: { greeting?: string; title?: string }) {
```
   Cero cadenas de copy cambiadas. Los componentes `kx` (`BankHeader`, `Section`, `PrimaryPill`) reciben una prop opcional (`titleTestId`, `greetingTestId`, `testId`) que solo pinta `data-testid`; sin ella el HTML es idéntico.
4. Sonda contra la preview de Vercel de esta rama (`corex-bbg6pvssp-…vercel.app`, commit `e191193`), en modo estricto (`QA_SOLO_TESTID=1`: sin respaldo por texto):
   - `qa/corridas/2026-11-29_1216/`: 🔴 2/8. Pasaron login y borrar-cuenta (ya por testid); el resto cayó porque el enlace de confirmación del correo vuelve a `korexf.com` (la preview no está en las Redirect URLs de Supabase) y la corrida seguía sin sesión en la preview.
   - `qa/corridas/2026-11-29_1218/`: 🟢 **8/8**, `"soloTestid": true` en `resultado.json`:
```
PASA      registro
PASA      login
PASA      agregar-deuda
PASA      plan
PASA      calendario
PASA      suscripciones
PASA      conectar-ia
PASA      borrar-cuenta
VERDE · reporte: …/qa/corridas/2026-11-29_1218/reporte.md
```
   - `qa/ultima-verde.json` actualizado por la propia sonda (`2026-11-29T12:18:48.600Z`, carpeta `corridas/2026-11-29_1218`). Ojo: su campo `commit` es el de `main` (`4ce4724`, lo lee de `git ls-remote`), no el de la preview; el destino real está en el reporte de la corrida.
   - **Contra producción (korexf.com) todavía no se puede dar 8/8 en modo estricto**: los testids llegan allí con el deploy tras el merge. En modo normal (con respaldo) la sonda sigue funcionando contra producción igual que antes.
5. Puerta (`python scripts/verify.py`): `backend:pytest OK (41s)` · `backend:alembic-heads OK (1s)` · `frontend:vitest OK (77s)` · `frontend:eslint OK (16s)` · `frontend:build OK (24s)` · `verify: OK`
6. Sin migraciones: el diff no toca `backend/`.

### Checklist
- Diff (sin `qa/corridas`): 17 archivos, +212 −73.
- Archivos: `frontend/src/**` (11 componentes + el test), `qa/run.mjs`, `qa/testids.json`, `qa/ultima-verde.json`, `qa/corridas/2026-11-29_1216|1218/`, `misiones/2026-11-29-data-testid-sonda.md`, `misiones/cola.md`. Todos dentro del alcance (app = solo atributos).
- `grep` de `console.log|any|sk_live|sk_test|whsec_|PRIVATE KEY` en el diff: vacío.
- El token del enlace de acceso de Vercel solo se pasó por variable de entorno; `grep` del token en `qa/` → vacío.

### Desviaciones y decisiones
1. El test de rojo se reescribió dos veces tras el rojo: para aceptar ids reenviados por props `kx` (`testId=`) y para leer con `import.meta.glob` en vez de `node:fs` (el build de Vercel falló con `TS2307 node:fs`; `verify.py` lo habría cazado, pero se empujó antes de correrla). El criterio no cambió.
2. Dos cambios en la sonda para poder correr contra una preview, sin efecto en producción:
   - `QA_VERCEL_SHARE`: si existe, cada contexto abre primero el enlace de acceso temporal de Vercel (la preview está protegida). El enlace lo creé con la herramienta de Vercel; caduca el 2026-11-30 11:15 y no está en el repo.
   - Si el enlace de confirmación aterriza en otro origen que `BASE` (pasa solo con previews), la sonda entra en `BASE` con la misma clave. Contra korexf.com los orígenes coinciden y no hace nada.
   Estos dos cambios entraron en el commit de corridas `9b14e72` junto con los artefactos; lo anoto.
3. Usuario de relevo: copié `qa/.estado/relevo.json` del checkout principal antes de cada corrida y lo devolví después, para que la cadena de borrado siga entera y no queden cuentas QA huérfanas. Queda de relevo `korexqa08f75f0e05@euploading.com` (desechable), que borrará la próxima corrida diaria.

### Pendientes de Fabian
- Tras el merge y el deploy: `cd qa && QA_SOLO_TESTID=1 node run.mjs --regresion` contra korexf.com para cerrar el 8/8 en producción.
- Opcional: añadir el patrón de previews a las Redirect URLs de Supabase evitaría el reingreso (no lo toqué).
