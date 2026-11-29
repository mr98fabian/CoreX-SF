# Misión 34: Cierre de la cola + M15 (decisión de riesgos) + inventario de Railway
- **ID:** 2026-11-29-cierre-cola-m15
- **Estado:** en-auditoria
- **Rama:** chore/cierre-cola-m15 (desde `origin/main` = `d583622`)
- **Repo:** CoreX-SF
- **Modo:** solo documentación (cero cambios de código de la app)

## Objetivo
Dejar la cola fiel a `main` (re-verificar las filas que cerró el PR #37 y decidir la fila 9) y cerrar
la M15 con la decisión de Fabian del 2026-11-27: qué hallazgos se arreglan antes del lanzamiento y
cuáles se aceptan como riesgo hasta enero, verificando en el código lo que ya se dio por arreglado.

## Contexto
- Decisión de Fabian (2026-11-27, en el chat, no estaba en el repo):
  - **Arreglar antes del lanzamiento:** H-02, H-04, H-05, H-06, H-07, H-08, H-12, H-13.
  - **Aceptar como riesgo hasta enero:** H-03, H-09, H-10, H-11, H-14.
- H-02/H-05/H-06 → M21 (merge `9cb8c50`). H-04/H-12 → M23 (merge `5428c7d`).
- H-07, H-08 y H-13 se confirman en panel (Supabase / Railway).
- Misión 6 (Apple IAP) sigue bloqueada: no se toca.
- Si una verificación demuestra que algo NO está arreglado, se reporta; no se arregla aquí.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba | Resultado esperado |
|---|----------|-------------------|--------------------|
| 1 | Las filas 24, 26, 29, 30, 31, 32 y 33 apuntan a merges que están en `main` | `git merge-base --is-ancestor <hash> origin/main` para 96616e4, 202c970, 4486894, 4ce4724, e7115d6, 0b1b4c9, 3790651 | exit 0 en los 7 |
| 2 | Fila 9 decidida con evidencia del repo | `misiones/2026-11-22-prueba-pagos-stripe.md` contiene `cs_test_a0Oj5…` pagado 2026-11-23, `sub_1Uf7be…` en prueba hasta el 30 nov y cancelada, webhooks 200; merges `43c1e06` (PR #11) y `4486894` (M29, copy FTC) en `main` | fila 9 `completada` citando esa evidencia |
| 3 | H-02 arreglado en código | `backend/rate_limit.py` (clave = usuario o IP real con proxies de confianza), `main.py` dependencia global `enforce_default_limit`; `pytest tests/test_rate_limit_keys.py` | código presente; tests passed |
| 4 | H-05 arreglado en código | `backend/requirements.txt` | pyjwt ≥ 2.15, python-multipart ≥ 0.0.31, starlette ≥ 1.3.1 |
| 5 | H-06 arreglado en código | `vercel.json` headers; `pytest tests/test_vercel_headers.py` | CSP con `frame-ancestors 'none'` + `X-Frame-Options: DENY`; tests passed |
| 6 | H-04 arreglado en código | `frontend/package.json` + `package-lock.json` | `@capacitor/android` y `core` ≥ 8.3.5 |
| 7 | H-12 arreglado en código | `AndroidManifest.xml`, `app/build.gradle` | `allowBackup="false"`, `minifyEnabled true` |
| 8 | H-07, H-08, H-13 documentados para panel | ruta exacta del panel + qué comprobar + estado visible desde el repo | anotado en la M15 y en el Reporte, sin valores de secretos |
| 9 | H-03, H-09, H-10, H-11, H-14 registrados como riesgo aceptado | anotación en `misiones/2026-11-25-auditoria-seguridad.md` | fecha 2026-11-27 y revisión en enero 2027 |
| 10 | Inventario de Railway por nombre, o comando exacto si no hay acceso | `railway whoami` / `railway variables --json` (solo claves) | lista de nombres vs esperados, o comandos en el Reporte |
| 11 | Puerta compartida en verde | `python scripts/verify.py --force` | `verify: OK` (exit 0) |
| 12 | Sin secretos ni archivos fuera de `misiones/` | `git diff --name-only origin/main...HEAD` + grep de secretos | solo `misiones/`; grep vacío |

## No tocar
- Código de la app. Misión 6. AAB 1.0.10, humo C7, precio de Play, corrida de la sonda M32.
- Las corridas QA sin commitear del checkout principal.

## Reporte (lo llena Claude al ejecutar)
- **Fecha:** 2026-11-29
- **Rama y commit:** `chore/cierre-cola-m15` desde `origin/main` = `d583622` (main ya no estaba en `24f9b97`).
- **Evidencia de los criterios de aceptación:**
  1. `git merge-base --is-ancestor` → `96616e4 OK · 202c970 OK · 4486894 OK · 4ce4724 OK · e7115d6 OK · 0b1b4c9 OK · 3790651 OK`.
     Las filas 24, 26, 29, 30, 31, 32 y 33 del PR #37 están bien: **no se tocaron**.
  2. Fila 9 → `completada`. Evidencia en el Reporte de `misiones/2026-11-22-prueba-pagos-stripe.md` (ejecución
     2026-11-23): checkout `cs_test_a0Oj5…` con `payment_status=paid` (`amount_total=0`, prueba), suscripción
     `sub_1Uf7be…` *Trialing until* Nov 30, cancelada «Immediately» en el paso 6, entregas del webhook
     `customer.subscription.created`, `invoice.paid`, `checkout.session.completed` y `customer.subscription.deleted`
     todas en 200. La M28 (`misiones/2026-11-28-limpieza-cola.md`, fila 9) dejaba como único pendiente la decisión FTC
     del copy, que cerró la M29 (`4486894` en main). Merges `43c1e06` (PR #11) y `b862fc5` (copy de 7 días) en main.
     El archivo de la misión 9 pasa de `en-auditoria` a `completada` para que coincida con la cola.
  3. H-02: `backend/rate_limit.py` (clave usuario/IP real), `backend/main.py:45`
     `dependencies=[Depends(enforce_default_limit)]`.
  4. H-05: `PyJWT[crypto]==2.15.1`, `python-multipart==0.0.34`, `starlette==1.10.0`, `fastapi==0.165.0`.
  5. H-06: `vercel.json` → `frame-ancestors 'none'` en la CSP y `X-Frame-Options: DENY`.
     `pytest tests/test_rate_limit_keys.py tests/test_vercel_headers.py -q` → 10 passed.
  6. H-04: `@capacitor/android` 8.6.3 y `@capacitor/core` 8.6.3 (`package-lock.json`).
  7. H-12: `android:allowBackup="false"` (AndroidManifest.xml:5), `minifyEnabled true` (build.gradle:49).
  8. H-07, H-08 y H-13: ruta de panel y qué comprobar en la anotación de `misiones/2026-11-25-auditoria-seguridad.md`.
     Nada de esto se ve desde el repo salvo: H-08 (M13 dejó Resend + 100 correos/h) y H-13 (el código sigue
     aceptando la variable vacía: `routers/google_play.py:256`).
  9. H-03, H-09, H-10, H-11, H-14: riesgo aceptado el 2026-11-27, revisión en enero de 2027 (misma anotación).
  10. Railway (inventario hecho el 2026-11-29 con permiso de Fabian, **solo nombres**): CLI `railway 4.30.3` con
      sesión; proyecto `KoreX`, entorno `production`, un único servicio `CoreX-SF`. `railway variables --json`
      filtrado a claves → 31 nombres: `ACCESS_CODE_HMAC_KEY DATABASE_URL EMAIL_FROM FIREBASE_SERVICE_ACCOUNT_JSON
      FRONTEND_URL GOOGLE_PLAY_PACKAGE_NAME GOOGLE_PLAY_PRODUCT_ID GOOGLE_PLAY_SERVICE_ACCOUNT_JSON GOOGLE_RTDN_AUDIENCE
      MCP_REMOTE_ENABLED OWNER_USER_ID PLAID_CLIENT_ID PLAID_SECRET RESEND_API_KEY STRIPE_PRICE_FREEDOM_ANNUAL
      STRIPE_SECRET_KEY STRIPE_WEBHOOK_SECRET SUPABASE_ANON_KEY SUPABASE_SERVICE_ROLE_KEY SUPABASE_URL` + 11
      `RAILWAY_*` que pone la plataforma.
      Contra lo que lee el código:
      - **Falta `GOOGLE_RTDN_SERVICE_ACCOUNT` → H-13 NO está arreglado en producción.** `/api/google-play/rtdn`
        acepta cualquier JWT OIDC de Google con nuestra audiencia. No se arregla aquí: hay que crear la variable en
        Railway (el email de la cuenta de servicio de la suscripción push de Pub/Sub de RTDN), o abrir una misión de
        código para volverla obligatoria.
      - Faltan y caen en un valor por defecto correcto: `ENVIRONMENT` (por defecto `production`: sin SQLite de
        respaldo ni modo dev), `OAUTH_ISSUER_URL`, `WEBAUTHN_ORIGINS`, `RATE_LIMIT_DEFAULT` (120/min),
        `TRUSTED_PROXY_CIDRS` (rangos privados/CGNAT), `STRIPE_API_BASE/VERSION`, `STRIPE_MANAGE_URL`,
        `EMAIL_DRY_RUN`, `VERCEL` (solo aplica en Vercel). `SUPABASE_JWT_SECRET` solo sirve para proyectos HS256
        antiguos y `ACCESS_CODE_HMAC_KEY` sí está. `DEMO_MODE_ENABLED` vale `true` por defecto: la demo está activa
        en producción, como se quiere («Probar demo»). `ALLOWED_ORIGINS` es una lista en `main.py`, no una variable.
      - Sobran `PLAID_CLIENT_ID` y `PLAID_SECRET`: Plaid está apagado en código (M20, `PLAID_IN_APP_ENABLED =
        False`, rutas en 404), así que no hay exposición. Se pueden borrar de Railway (decisión de Fabian).
      Para repetirlo:
      ```
      cd backend
      railway link -p KoreX -e production -s CoreX-SF
      railway variables --json | python -c "import json,sys; print(*sorted(json.load(sys.stdin)), sep=chr(10))"
      ```
  11. `python scripts/verify.py --force` → `backend:pytest OK · backend:alembic-heads OK · frontend:vitest OK ·
      frontend:eslint OK · frontend:build OK · verify: OK` (exit 0). `--ci`/`--base` no existen en `verify.py` y
      no hay rama `master` (solo `main`): se usó la forma sin flags, con `--force` para saltar la caché.
  12. Ver checklist.
- **Checklist de auto-verificación:**
  - [x] Diff y alcance → `git diff --name-only origin/main...HEAD`: `misiones/2026-11-22-prueba-pagos-stripe.md`,
        `misiones/2026-11-25-auditoria-seguridad.md`, `misiones/2026-11-29-cierre-cola-m15.md`, `misiones/cola.md`.
        Solo `misiones/`; cero código de la app.
  - [x] Migraciones → sin migraciones; `alembic-heads OK`.
  - [x] Sin secretos → grep de `sk_live|sk_test|whsec_|PRIVATE KEY|eyJ` sobre el diff: solo casa esta misma línea (el patrón escrito), ningún valor. Ningún valor de variable.
  - [x] Puerta compartida → criterio 11.
- **Desviaciones o dudas:**
  - Ninguna verificación del código mostró algo marcado como arreglado que no lo esté. En producción, H-13 no
    está arreglado: falta `GOOGLE_RTDN_SERVICE_ACCOUNT` en Railway (criterio 10).
  - H-13 está en la lista «arreglar antes del lanzamiento», pero en código la variable sigue siendo opcional. Si
    Fabian quiere que sea obligatoria (fallar cerrado sin ella), eso es una misión de código aparte.
  - La regla de la cola dice que solo Mijo marca `completada`; la fila 9 se marcó por la orden explícita de esta
    misión. Mijo la revisa en la auditoría.
- **Pendiente de Fabian:** H-07 (interruptor HIBP), H-08 (límite de correos), H-13 (crear `GOOGLE_RTDN_SERVICE_ACCOUNT`
  en Railway; confirmado que falta) y, si quiere, borrar `PLAID_CLIENT_ID`/`PLAID_SECRET`.
