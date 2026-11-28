# Misión: Verificación en producción del SMTP propio de Supabase Auth (Resend)
- **ID:** 2026-11-25-smtp-supabase
- **Estado:** en-auditoria
- **Rama:** verificacion/mision-13-smtp
- **Repo:** CoreX-SF
- **Tipo:** solo verificación (cero código de producto)

## Objetivo
Comprobar en producción que el SMTP propio configurado el 2026-11-25 en Supabase Auth rompe el límite
de correos del correo integrado y que confirmación, restablecimiento y login siguen funcionando.

## Contexto
- Hallazgo de origen (Probador de la Misión 12): con el correo integrado de Supabase, 3–4 registros en
  15 min hacían fallar el siguiente con «email rate limit exceeded».
- Configurado el 2026-11-25 en Supabase Auth: SMTP de Resend `smtp.resend.com:465`, remitente
  `avisos@korexf.com`, nombre «KoreX»; plantillas en español (Confirm signup, Reset password, Change
  email); límite de correos 100/hora; llave «KoreX backend» desplegada en Railway.
- El archivo de la misión no existía en el repo: este primer commit lo crea con los criterios
  (INSTRUCCIONES.md, paso 2).
- Cuentas desechables: `mr98fabian+mx13a@gmail.com` … `+mx13e@gmail.com` (la bandeja la ve Fabian).

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba (test / comando / artefacto) | Resultado esperado |
|---|----------|-----------------------------------------------|--------------------|
| 1 | Límite roto | Script de registro (`POST /auth/v1/signup`, mismas opciones que `AuthContext.signUp`) con los 5 correos `+mx13a…e`, seguidos; salida con hora y estado de cada uno en `misiones/evidencia/13/registros.txt` | 5 × HTTP 200, ninguno con «email rate limit exceeded», todo en < 10 min |
| 2 | Correo correcto | Cabeceras y cuerpo del correo de confirmación recibido en Gmail; captura en `misiones/evidencia/13/` | `From:` en `@korexf.com`, nombre KoreX, asunto de KoreX, cuerpo en español |
| 3 | Reset | `POST /auth/v1/recover` para una cuenta desechable; correo recibido; su enlace abre sesión de recuperación y se cambia la contraseña; login con la nueva | Correo en español desde `@korexf.com`; enlace → sesión; `PUT /auth/v1/user` 200; login con la nueva 200 |
| 4 | Flujo intacto | Enlace de confirmación de un registro nuevo → redirige a `https://korexf.com`; luego `POST /auth/v1/token?grant_type=password` | Redirect a korexf.com (Redirect URLs sin cambios); login 200 con `access_token` |
| 5 | Puerta compartida | `python scripts/verify.py` | `verify: OK` (exit 0), o fallo preexistente documentado |

## No tocar
- Site URL, Redirect URLs ni ninguna otra configuración de Auth.
- Configuración del motor de notificaciones (usa la API de Resend, no este SMTP).
- Código de producto. Solo `misiones/` y `misiones/evidencia/13/`.
- Ninguna llave ni contraseña en el chat ni en archivos. Nunca la cuenta real de Fabian ni datos reales.

## Reporte (lo llena Claude al ejecutar)
- **Fecha:** 2026-11-28 (17:37–17:42, UTC-6)
- **Rama y commits:** `verificacion/mision-13-smtp` desde `origin/main` 9cb8c50
  - c611050 — criterios de aceptación ejecutables + cola en-curso
  - (este commit) — evidencia en `misiones/evidencia/13/` + Reporte + cola en-auditoria
- **Método:** script local que llama a la API de Supabase Auth de producción con la llave pública
  (anon) leída de `frontend/.env` sin imprimirla, con las mismas opciones que `AuthContext.signUp`
  (`data.full_name`, `redirect_to=https://korexf.com`) y `resetPassword` (`redirect_to=…/login`).
  Contraseñas aleatorias por cuenta, guardadas solo en el scratchpad de la sesión (fuera del repo),
  nunca impresas. Correos leídos con el conector de Gmail (solo lectura). Rate limit leído en el panel
  de Supabase (solo lectura). No se cambió ninguna configuración.

### Evidencia de los criterios de aceptación
1. **Límite roto — PASA.** `misiones/evidencia/13/registros.txt`:
   ```
   2026-11-28 17:37:51 -0600  mr98fabian+mx13a@gmail.com  HTTP 200  confirmation_sent_at=2026-11-28T23:37:51.398542663Z
   2026-11-28 17:37:51 -0600  mr98fabian+mx13b@gmail.com  HTTP 200  confirmation_sent_at=2026-11-28T23:37:52.195859826Z
   2026-11-28 17:37:52 -0600  mr98fabian+mx13c@gmail.com  HTTP 200  confirmation_sent_at=2026-11-28T23:37:52.786338348Z
   2026-11-28 17:37:52 -0600  mr98fabian+mx13d@gmail.com  HTTP 200  confirmation_sent_at=2026-11-28T23:37:53.441857459Z
   2026-11-28 17:37:53 -0600  mr98fabian+mx13e@gmail.com  HTTP 200  confirmation_sent_at=2026-11-28T23:37:54.088281291Z
   total: 4.0 s
   ```
   5 de 5 en 4 s, ninguno con «email rate limit exceeded». Entrega real: los 5 correos están en INBOX
   (Gmail los agrupa en un solo hilo, `messageCount 5`) → `misiones/evidencia/13/gmail-entrega.txt`.
   Supabase `auth_logs`: 5 × `user_confirmation_requested`, sin errores de envío.
2. **Correo correcto — PASA.** Captura `misiones/evidencia/13/correos-recibidos.png` (render de
   cabeceras y HTML del cuerpo tal como los devuelve la API de Gmail; token recortado).
   `From: KoreX <avisos@korexf.com>`, asunto «Confirma tu cuenta de KoreX», cuerpo en español
   («Confirma tu cuenta… Confirmar tu correo»).
3. **Reset — PASA en el servidor; hallazgo en la app (ver H-1).** `misiones/evidencia/13/reset.txt`:
   ```
   2026-11-28 17:39:00 -0600  POST recover mr98fabian+mx13e@gmail.com -> HTTP 200
   2026-11-28 17:39:19 -0600  GET verify (recovery) -> HTTP 303  Location=https://korexf.com/login#…  type=recovery  access_token=sí
   2026-11-28 17:39:19 -0600  PUT /auth/v1/user (nueva contraseña) -> HTTP 200
   2026-11-28 17:39:19 -0600  login con la NUEVA -> HTTP 200  access_token=sí
   2026-11-28 17:39:20 -0600  login con la VIEJA -> HTTP 400  Invalid login credentials
   ```
   Correo «Restablece tu contraseña de KoreX» desde `KoreX <avisos@korexf.com>`, en español (captura).
4. **Flujo intacto — PASA.** `misiones/evidencia/13/flujo-confirmacion-login.txt`:
   ```
   2026-11-28 17:38:48 -0600  GET verify -> HTTP 303  Location=https://korexf.com#…  type=signup  access_token=sí  error=-
   2026-11-28 17:38:48 -0600  login password mr98fabian+mx13e@gmail.com -> HTTP 200  access_token=sí  email_confirmed_at=2026-11-28T23:38:48.821656Z
   ```
   El enlace de confirmación sigue redirigiendo a `https://korexf.com` (Redirect URLs aceptan el origen
   y `/login`). Configuración de Auth no tocada.
5. **Puerta compartida — PASA.** `python scripts/verify.py` en la rama:
   ```
   verify: backend:pytest OK (27s)
   verify: backend:alembic-heads OK (1s)
   verify: frontend:vitest OK (53s)
   verify: frontend:eslint OK (12s)
   verify: frontend:build OK (17s)
   verify: OK
   ```
   (Un primer intento falló en frontend con `'tsc' is not recognized`: el worktree no tenía
   `frontend/node_modules`; tras enlazarlo, verde. Sin fallos preexistentes.)

### Valor final del rate limit
Panel Supabase › Authentication › Rate Limits: **«Rate limit for sending emails» = 100 correos/hora**.
(Resto, sin tocar: token refreshes 150/5 min, verifications 30/5 min, sign-ups/sign-ins 30/5 min.)

### Cuentas desechables creadas (para limpiar después)
| Correo | Estado |
|---|---|
| mr98fabian+mx13a@gmail.com | registrada, sin confirmar |
| mr98fabian+mx13b@gmail.com | registrada, sin confirmar |
| mr98fabian+mx13c@gmail.com | registrada, sin confirmar |
| mr98fabian+mx13d@gmail.com | registrada, sin confirmar |
| mr98fabian+mx13e@gmail.com | confirmada, contraseña restablecida, con login |

Se borran desde Supabase › Authentication › Users (no lo hice: borrar en producción queda para Fabian).

### Hallazgos (fuera de alcance; no se arreglaron)
- **H-1 (importante): la app no tiene pantalla de «nueva contraseña».** El enlace de reset lleva a
  `https://korexf.com/login#…type=recovery`; supabase-js abre sesión y `LoginPage.tsx:191` redirige al
  dashboard. En `frontend/src` no hay manejo de `PASSWORD_RECOVERY` ni llamada a
  `updateUser({ password })` (`grep -rn "recovery\|PASSWORD_RECOVERY" frontend/src` → 0 resultados).
  Un usuario real entra a la app pero nunca llega a cambiar la contraseña. Propuesta: misión nueva.
- **H-2 (menor): plantillas con un `>` suelto** tras el enlace (`</p>>` en Confirm signup y Reset
  password; se ve en la captura). Y son texto mínimo, sin marca. Se corrige en Supabase › Emails.
- **H-3 (observación):** `auth_logs` 23:38:01 UTC muestra un `GET /verify` con referer korexf.com y
  error 400 «Verify requires a verification type», 7 s después de los envíos y antes de mis llamadas.
  No es de esta verificación; puede ser un escáner de enlaces o un clic. Sin impacto observado.

### Checklist de auto-verificación
- Archivos tocados (`git diff --name-only origin/main...HEAD`): solo `misiones/cola.md`, `misiones/2026-11-25-smtp-supabase.md` y
  `misiones/evidencia/13/*` (ver `git diff --name-only` abajo). Cero código de producto.
- Sin migraciones. Sin secretos: ni llave ni contraseña en el repo ni en el chat.

### Desviaciones
1. El archivo de la misión no existía en `origin/main`; lo creé en el commit 1 (INSTRUCCIONES, paso 2).
2. No usé el Probador de la M12: usa buzones mail.tm y un solo registro por corrida; la misión pedía 5
   correos Gmail concretos seguidos. Hice el «registro manual equivalente» con la API, que es la misma
   llamada que hace el formulario.
3. La captura es un render de los datos de la API de Gmail, no una captura de la interfaz de Gmail.
4. Trabajé en un worktree (`KoreX-m13`) para no cambiar la rama del checkout compartido.

### Pendientes de Fabian
- Decidir la misión para H-1 (pantalla de nueva contraseña) y corregir H-2 en las plantillas.
- Borrar las 5 cuentas desechables cuando lo vea oportuno.
