# Misión: Pantalla de nueva contraseña tras el enlace de reset
- **ID:** 2026-11-28-pantalla-nueva-contrasena
- **Estado:** en-auditoria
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
- **Fecha:** 2026-11-28
- **Rama y commit:** `feat/reset-password` @ `15be5d1` (código) + este commit (Reporte).

### Evidencia de los criterios de aceptación
`npx vitest run src/features/auth` → `Test Files 2 passed (2) · Tests 15 passed (15)`
(`resetPassword.test.tsx` 13 + `recoveryAuth.test.tsx` 2).

1. **Ruta pública lazy — PASA.** Test «/reset-password is a public lazy route»: `lazy(() => import("@/features/auth/ResetPasswordPage"))`
   y `<Route path="/reset-password" …>` declarada antes de `<ProtectedRoute>`.
2. **Detección — PASA.** `isRecoveryHash` (`lib/recoveryLink.ts`) lee el hash al cargar el módulo; `lib/supabase.ts` lo importa
   antes de `createClient(`. `recoveryAuth.test.tsx` usa el `AuthProvider` real: `PASSWORD_RECOVERY` → `isRecovery=true`.
3. **Guard global — PASA.** Test «in recovery, /login goes to /reset-password». En vivo (vite local, puerto 5182):
   `http://localhost:5182/login#access_token=fake&type=recovery` → `location.pathname = "/reset-password"`.
4. **Formulario — PASA.** Corta (`abc`) → «Mínimo 6 caracteres»; distintas → «Las contraseñas no coinciden»; sin llamada.
   Válidas → `updatePassword('Secreta-123')` una vez → `/dashboard`. `recoveryAuth.test.tsx`: `updateUser({ password: 'Secreta-123' })`
   y `isRecovery` vuelve a `false`; si Supabase rechaza (`same_password`) sigue en recuperación y se ve el error.
   Captura del formulario con validación: `misiones/evidencia/22/formulario-validacion-es.jpg`.
5. **Enlace caducado — PASA.** Sin sesión: «Este enlace ya no sirve» + enlace a `/login`. Capturas
   `misiones/evidencia/22/enlace-caducado-es.jpg` y `enlace-caducado-en.jpg`.
6. **ES/EN — PASA.** Test de render en ES (sin palabras en inglés) y EN; mismas claves en ambos idiomas.
7. **redirectTo — PASA.** `resetPasswordForEmail(email, { redirectTo: `${origin}/reset-password` })`.
8. **Marca — PASA.** Sin `gradient` ni emoji; iconos `lucide-react`; cascarón kx igual que `/login` (capturas arriba).
9. **Puerta compartida — PASA.**
   ```
   verify: backend:pytest OK (33s)
   verify: backend:alembic-heads OK (1s)
   verify: frontend:vitest OK (54s)
   verify: frontend:eslint OK (10s)
   verify: frontend:build OK (16s)
   verify: OK
   ```
10. **Sin migraciones — PASA.** Ninguna ruta en `backend/` (lista abajo).

### Checklist de auto-verificación
- [x] Diff → `git diff --stat origin/main...HEAD`: 14 archivos, +578 −4 (9 de `frontend/src`, 3 capturas, misión y cola).
- [x] Fuera de alcance = 0 → `git diff --name-only origin/main...HEAD`: `frontend/src/App.tsx`, `frontend/src/features/auth/{AuthContext,RecoveryGate,ResetPasswordPage}.tsx`,
  `resetPasswordCopy.ts`, dos tests, `frontend/src/lib/{recoveryLink,supabase}.ts`, `misiones/…`. Todas dentro de lo que pide la misión.
- [x] Migraciones: ninguna (sin rutas en `backend/`); `alembic heads` = 1 en la puerta.
- [x] Sin `console.log`, secretos ni `any` nuevos → el grep de la plantilla sale vacío (exit 1).
- [x] Puerta → `verify: OK` (arriba).

### Redirect URLs (comprobado, NO tocado)
- Backend: no envía resets (`grep redirectTo backend` → 0). El único `redirectTo` de reset es el del frontend, ahora `/reset-password`.
- Según la M13, las Redirect URLs aceptan el origen y `/login`. No pude leer el panel desde aquí (el MCP de Supabase no expone la
  configuración de Auth). **Si `https://korexf.com/reset-password` no está en la lista, Supabase cae al Site URL (`https://korexf.com/`)**
  y el guard global lleva igualmente a `/reset-password`: funciona en ambos casos. Lo limpio es añadirla (orden de Fabian).

### Desviaciones o dudas
1. El copy vive en `resetPasswordCopy.ts` (patrón de `loginCopy.ts`, que usan las pantallas de auth), no en `LanguageContext`.
   Tipado: `en: ResetPasswordCopy` obliga a que existan las mismas claves en los dos idiomas.
2. La captura del formulario usa una sesión falsa puesta solo en el localStorage del navegador local (no toca Supabase);
   se borró después. La prueba de punta a punta con un correo real queda para producción.
3. Trabajé en un worktree (`KoreX-m22`) para no cambiar la rama del checkout compartido.

### Pendientes de Fabian
- Añadir `https://korexf.com/reset-password` a Supabase › Authentication › URL Configuration › Redirect URLs (opcional: sin ella funciona vía Site URL).
- Tras desplegar: pedir un reset con una cuenta de prueba y comprobar que el enlace abre «Crea tu nueva contraseña».
