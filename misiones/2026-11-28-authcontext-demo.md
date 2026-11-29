# Misión 26 — Arreglar el login colgado tras salir de la demo (AuthContext)

**Estado:** en-auditoria
**Rama:** `fix/auth-demo-listen` (desde `origin/main` @ `5428c7d`, rebasada sobre `4486894` el 2026-11-29)
**Origen:** hallazgo de la Misión 24, confirmado en la auditoría. Severidad media-alta: corta el embudo demo → registro.

## Contexto

En `frontend/src/features/auth/AuthContext.tsx`, el `useEffect` con dependencias `[]` hace
`if (getDemoToken() === DEMO_TOKEN) return;` antes de suscribirse a `supabase.auth.onAuthStateChange`.
Si la app arranca en demo, el efecto no vuelve a correr. Al salir de la demo e iniciar sesión con una
cuenta real en la misma ejecución, Supabase autentica, pero la app no recibe el usuario y se queda en
"Iniciando sesión…" hasta que se reinicia.

## Trabajo

1. Reproducir el bug (test de regresión en rojo).
2. Que el cableado de auth dependa de `isDemo`: se suscribe cuando la app sale de la demo y se desuscribe al entrar. Se mantiene el fast-path síncrono de la demo.
3. No romper `PASSWORD_RECOVERY` (M22).
4. Test de regresión demo → login real en una misma ejecución.
5. Puerta completa y, si se puede, humo en el emulador.

Fuera de alcance: push (M24), landing (M25), AAB a Play y cambiar el comportamiento de la demo.

## Criterios de aceptación ejecutables

| # | Criterio | Comando / artefacto | Resultado esperado |
|---|----------|---------------------|--------------------|
| C1 | El bug se reproduce en `main` | `npx vitest run src/features/auth/demoLogin.test.tsx` antes del fix | Rojo: tras salir de la demo no hay listener y `SIGNED_IN` no llega al contexto |
| C2 | Demo → salir → login real sin reinicio | el mismo test después del fix | Verde: `user.id` = el usuario real, `isDemo=false`, `loading=false` |
| C3 | Entrar en la demo suelta el listener de Supabase, y salir lo vuelve a poner | test: `unsubscribe` llamado al entrar en la demo y suscripción nueva al salir | Verde |
| C4 | El fast-path de la demo se mantiene | test: con el token demo en `localStorage`, el primer render ya trae el usuario demo, `loading=false` y no se llama a `getSession` | Verde |
| C5 | La recuperación de contraseña (M22) sigue funcionando | `npx vitest run src/features/auth/recoveryAuth.test.tsx src/features/auth/resetPassword.test.tsx` | Verde |
| C6 | Puerta compartida | `python scripts/verify.py` (pytest, `alembic heads` == 1, vitest, eslint, build) | Todo en verde |
| C7 | Humo manual en el emulador | build web del fix en el AVD `Pixel_7_KoreX`: demo → salir → login real | Entra al dashboard sin reiniciar (captura en `misiones/evidencia/26/`) |

## Reporte

### Commits

| Hash | Qué hace |
|------|----------|
| `4b72895` | Criterios de aceptación ejecutables; estado `en-curso` |
| `5c427e2` | `demoLogin.test.tsx` (3 tests), en rojo antes del fix |
| `3f338b4` | `AuthContext.tsx`: el efecto de Supabase depende de `isDemo`; se vuelve a suscribir al salir de la demo y se desuscribe al entrar. Guarda `cancelled` para que un `getSession` tardío no pise la demo |
| (este) | Reporte y estado `en-auditoria` |

### Evidencia por criterio

| # | Evidencia | Resultado |
|---|-----------|-----------|
| C1 | `evidencia/26/01-test-rojo-antes.txt`: 2 de 3 en rojo (`expected null not to be null` y `expected +0 to be 1`) | ✅ |
| C2 | `02-tests-verde-despues.txt`: `Test Files 3 passed (3)`, `Tests 18 passed (18)` (demoLogin + recoveryAuth + resetPassword) | ✅ |
| C3 | test `entering the demo drops the Supabase listener; leaving it subscribes again`, en verde | ✅ |
| C4 | test `starts in demo synchronously, without touching Supabase`, en verde | ✅ |
| C5 | `recoveryAuth.test.tsx` y `resetPassword.test.tsx` en verde (en el mismo `02-…txt`) | ✅ |
| C6 | `03-verify.txt` (`python scripts/verify.py --force`, tras el rebase sobre `4486894`): pytest, alembic-heads, vitest, eslint y build `OK` | ✅ |
| C7 | `04-arranca-en-demo.png` (la app arranca en demo) y `05-formulario-tras-salir-de-demo.png` (tras salir, formulario de login) | ⏳ **sin cerrar**: la captura no muestra el login real completado |

### Desviaciones

1. **C7 queda pendiente de Fabian.** Cerrarlo exige escribir la contraseña de una cuenta real de producción en el emulador, y eso no lo hace Claude. La captura 05 se renombró (antes `05-login-real-sin-reinicio.png`) porque su nombre prometía más de lo que muestra. El mecanismo lo cubren C2 y C3.
2. **Rebase sobre `origin/main` (`4486894`, M29).** Hubo un conflicto en `misiones/cola.md`: se conservaron las filas de main y se añadió la fila 26.
3. `frontend/android/*.gradle` tenía cambios de fin de línea del `cap sync` de la sesión anterior. Se descartaron y no se commitearon.

### Archivos tocados

`frontend/src/features/auth/AuthContext.tsx`, `frontend/src/features/auth/demoLogin.test.tsx`, este archivo, `misiones/cola.md` y `misiones/evidencia/26/`. Nada fuera de alcance.

### Pendientes de Fabian

- C7: en el AVD con el APK del fix, Probar demo → salir → iniciar sesión con la cuenta de prueba, sin reiniciar. Debe entrar al dashboard.
