# Misión: Verificación en producción del SMTP propio de Supabase Auth (Resend)
- **ID:** 2026-11-25-smtp-supabase
- **Estado:** en-curso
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
- **Fecha:**
