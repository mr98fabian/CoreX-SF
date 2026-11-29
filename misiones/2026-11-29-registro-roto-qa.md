# Misión: Investigar el registro roto en producción (sonda QA 0/8)

- **ID:** 2026-11-29-registro-roto-qa (misión 30)
- **Estado:** en-auditoria
- **Rama:** `fix/sonda-qa-registro`, desde `origin/main` = `60c91bb`
- **Repo:** CoreX-SF

## Objetivo

Encontrar por qué la sonda QA da 0/8 desde la última verde (`24905ea`, 25 nov), arreglar la causa
y dejar una corrida QA completa en verde contra main, con `qa/ultima-verde.json` apuntándola.

## Criterios de aceptación ejecutables

| # | Criterio | Comando / artefacto | Resultado esperado |
|---|----------|---------------------|--------------------|
| 1 | Causa raíz con evidencia (qué falla, dónde, desde cuándo) | captura del fallo + `resultado.json` de cada corrida + `git log` | causa nombrada y primer commit rojo identificado |
| 2 | Descartar o confirmar la sonda | `cd qa && node run.mjs --regresion` contra main | el fallo se explica por la sonda o por la app |
| 3 | Arreglo en su rama, sin tocar nada fuera del registro o la sonda | `git diff --stat origin/main` | solo `qa/` y `misiones/` (o el camino del registro) |
| 4 | Corrida QA completa en verde | `qa/corridas/<fecha>/reporte.md` | 8/8 PASA, limpieza hecha |
| 5 | Puntero actualizado | `qa/ultima-verde.json` | apunta a la corrida del criterio 4 |
| 6 | Puerta compartida | `python scripts/verify.py` | `verify: OK` |

## Reporte (lo llena Claude al ejecutar)
- **Fecha:** 2026-11-29
- **Rama y commits:** `fix/sonda-qa-registro` · `f8f676a` (criterios) · `e17837c` (arreglo de la sonda + corrida verde) · este commit (reporte)

### Causa raíz
**El registro de producción no estaba roto: estaba rota la sonda.**
- La sonda (`qa/run.mjs`, `registrar()`) espera el encabezado exacto `getByRole('heading', { name: '¡Cuenta creada!' })`.
- La misión 19 (rediseño, merge `661f47a`, 2026-11-26 02:50 UTC) quitó las exclamaciones del login por la regla de tono: `frontend/src/features/auth/loginCopy.ts:29` pasó de `'¡Cuenta creada!'` a `'Cuenta creada.'`.
- El nombre deja de coincidir, el `waitFor` agota sus 30 s y los 8 flujos caen, porque todos dependen del registro. `borrar-cuenta` falla por la misma llamada.
- **Desde cuándo:** la primera corrida roja es `2026-11-26_0315` contra `661f47a`, el primer commit con la M19. No es la del 28 nov: hay **11 corridas rojas**, no 5 (`2026-11-26_0315` … `2026-11-29_1115`). Todas tienen el mismo detalle: `locator.waitFor: Timeout 30000ms exceeded.`
- **Evidencia de que la app funcionaba:** la captura `capturas/02-registro-fallo.png` de `2026-11-28_1500` (local, ignorada por git) muestra la tarjeta «Cuenta creada.» con el correo de verificación enviado. Además, Supabase Auth tiene las cuentas de esas corridas creadas (ver «Pendiente»). El limitador de la M21, el SMTP de la M13 y la configuración de Auth no intervienen.

### Qué se cambió
- `qa/run.mjs:113`: el encabezado se busca con `/^¡?Cuenta creada[.!]?$/`, que vale con y sin exclamaciones. Es una sola línea.
- Nada de la app, del backend ni de la configuración de Auth. El registro de usuarios reales no cambia.

### Evidencia
1. Causa: la sección anterior; `git log` sitúa `661f47a` entre la última verde (`24905ea`) y la primera roja.
2. Sonda descartada como origen de un fallo real: con el arreglo, la misma sonda contra producción da 8/8.
3. Diff: solo `qa/` y `misiones/` (`git diff --stat origin/main`).
4. Corrida verde: `qa/corridas/2026-11-29_1146/` contra `60c91bb`, **8/8 PASA**; limpieza: el usuario de borrado se eliminó por la UI y el de relevo queda para la próxima corrida (diseño de la sonda).
5. `qa/ultima-verde.json` → `corridas/2026-11-29_1146`, commit `60c91bb`.
6. Puerta: `python scripts/verify.py` → `verify: árbol limpio, nada que verificar` (`misiones/evidencia/30/verify.txt`). La puerta solo mira cambios sin commitear de la app, y esta rama no toca código de la app (`qa/` está fuera de `verify.py` y del CI, ver `qa/README.md`). Las suites completas las corre el CI del PR.

### Pendiente
- ~~21 cuentas desechables huérfanas~~ **Borradas el 2026-11-29 por orden de Fabian.** Eran 21 `korexqa…@` (mail.tm), todas sin confirmar, creadas por las 11 corridas rojas entre el 2026-11-26 03:15 y el 2026-11-29 11:15. Antes de borrar se comprobó que tenían 0 filas en las 24 tablas de `public` con `user_id`. Se borraron de `auth.users` con `DELETE … RETURNING` (21 filas). Después quedan 0 `korexqa` sin confirmar y 1 confirmada: la de relevo de la corrida verde, que se queda a propósito.
- **Fragilidad:** la sonda se ata al copy visible, así que cualquier cambio de texto la vuelve a romper. Propuesta: añadir `data-testid` en las pantallas que la sonda recorre. Eso toca la app, así que va como misión aparte si Fabian la quiere.
- La misión pedía registrar a mano con `mr98fabian+qa…@gmail.com`. No hizo falta: la captura y la corrida verde reproducen y prueban el flujo completo, con confirmación real por correo, sin crear más cuentas.
