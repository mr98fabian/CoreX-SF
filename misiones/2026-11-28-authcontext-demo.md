# Misión 26 — Arreglar el login colgado tras salir de la demo (AuthContext)

**Estado:** en-curso
**Rama:** `fix/auth-demo-listen` (desde `origin/main` @ `5428c7d`)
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

_(pendiente)_
