# Misión: data-testid estables para la sonda QA
- **ID:** 2026-11-29-data-testid-sonda
- **Estado:** en-curso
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
