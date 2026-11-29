# Misión: Pantalla de nueva contraseña tras el enlace de reset
- **ID:** 2026-11-28-pantalla-nueva-contrasena
- **Estado:** en-curso
- **Rama:** feat/reset-password
- **Repo:** CoreX-SF

## Objetivo
Que el enlace «Restablece tu contraseña» lleve a una pantalla donde el usuario escribe la contraseña
nueva y la guarda. Hoy entra a la app con la sesión de recuperación y nunca la cambia.

## Contexto
- Hallazgo H-1 de la misión 13 (PR #23): el enlace lleva a `https://korexf.com/login#…type=recovery`,
  supabase-js abre sesión y `LoginPage` redirige al dashboard. En `frontend/src` no se maneja
  `PASSWORD_RECOVERY` ni hay `updateUser({ password })` fuera de `SettingsPage`.
- `redirectTo` de `resetPasswordForEmail` vive en `frontend/src/features/auth/AuthContext.tsx`
  (`${origin}/login`). El backend no envía correos de reset.
- Las Redirect URLs de Supabase aceptan el origen y `/login` (M13). Si `/reset-password` no está en la
  lista, Supabase cae al Site URL (`https://korexf.com/`). La pantalla debe funcionar en ambos casos:
  la detección de recuperación es global, no depende de la ruta de llegada.
- NO se cambian Site URL ni Redirect URLs sin orden de Fabian.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba (test / comando / artefacto) | Resultado esperado |
|---|----------|-----------------------------------------------|--------------------|
| 1 | Ruta pública `/reset-password`, lazy en `App.tsx` | `npx vitest run src/features/auth/resetPassword.test.tsx` (test que lee `App.tsx?raw`) | passed: `lazy(() => import("@/features/auth/ResetPasswordPage"))` y `<Route path="/reset-password"` fuera de `ProtectedRoute` |
| 2 | Se detecta la sesión de recuperación por el evento `PASSWORD_RECOVERY` **y** por el hash `type=recovery` capturado antes de que supabase-js lo limpie | mismo archivo de test | passed: `isRecoveryHash('#access_token=x&type=recovery')` = true, `#type=signup` = false; el listener marca recuperación con `PASSWORD_RECOVERY` |
| 3 | Con recuperación activa, cualquier ruta (p. ej. `/` o `/login`, donde aterriza hoy el enlace) manda a `/reset-password` en vez de al dashboard | mismo archivo de test | passed: render de `/login` con `isRecovery=true` termina en `/reset-password` |
| 4 | El formulario pide contraseña y confirmación; valida mínimo 6 y que coincidan; llama a `supabase.auth.updateUser({ password })` y redirige a `/dashboard` | mismo archivo de test | passed: no llama con contraseñas distintas o cortas; con válidas llama una vez con `{ password }` y navega a `/dashboard` |
| 5 | Sin sesión (enlace caducado o visita directa) muestra «enlace no válido» y un camino a pedir otro | mismo archivo de test | passed: texto de enlace caducado y enlace a `/login` |
| 6 | Copy en ES y EN, sin inglés en la vista en español | mismo archivo de test (render ES y EN) | passed: textos de `RESET_PASSWORD_COPY.es` / `.en` en pantalla |
| 7 | `resetPasswordForEmail` apunta a `${origin}/reset-password` | mismo archivo de test (lee `AuthContext.tsx?raw`) | passed |
| 8 | UI con tokens kx (mismo cascarón que `/login`), sin gradientes ni emojis | mismo archivo de test (lee `ResetPasswordPage.tsx?raw`) + captura local ES/EN | passed: sin `gradient` ni emoji; captura en `misiones/evidencia/22/` |
| 9 | Puerta compartida en verde | `python scripts/verify.py` | `verify: OK` (exit 0) |
| 10 | Sin migraciones | `git diff --name-only origin/main...HEAD` | ninguna ruta en `backend/alembic/` |

## Pasos
1. Capturar `type=recovery` del hash en `lib/supabase.ts` antes de `createClient`.
2. `AuthContext`: estado `isRecovery` (hash o evento), `updatePassword`, `redirectTo` a `/reset-password`.
3. `ResetPasswordPage` + `resetPasswordCopy.ts` (ES/EN) + guard global de recuperación.
4. Tests Vitest. Puerta. Reporte. PR sin merge.

## No tocar
- Configuración de Auth en Supabase (Site URL, Redirect URLs, plantillas).
- `SettingsPage` (cambio de contraseña con sesión normal).

## Reporte (lo llena Claude al ejecutar)
