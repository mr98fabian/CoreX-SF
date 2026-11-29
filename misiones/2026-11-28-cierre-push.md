# Misión 24 — Cierre de la prueba de push: `FIREBASE_SERVICE_ACCOUNT_JSON` en Railway + re-verificación en el build 1.0.9

**Estado:** en-auditoria
**Rama:** `verificacion/push-1-0-9` (desde `origin/main` @ `5428c7d`)
**Origen:** deuda de la Misión 23: el smoke test del 1.0.9 no pudo verificar el token push porque producción respondía `/api/push/config` → `{"enabled":false}`.

## Trabajo pedido

1. Localizar la llave de cuenta de servicio de Firebase (`corex-financial`) sin exponer su contenido.
2. Cargar `FIREBASE_SERVICE_ACCOUNT_JSON` en el servicio backend de producción de Railway (el que sirve `corex-sf-production.up.railway.app`).
3. Redesplegar y esperar a que health esté OK.
4. `GET /api/push/config` en producción → `{"enabled":true}`.
5. Registrar el token push con el build 1.0.9 (AVD `Pixel_7_KoreX`, API 36.1, APK `korex-1.0.9-vc10.apk`) y, si se puede, enviar un push de prueba.
6. Reporte en este archivo, evidencia en `misiones/evidencia/24/` y la cola en `en-auditoria`.

Fuera de alcance: subir el AAB a Play, regenerar capturas de la tienda y poner cualquier secreto en el repo, el chat o el Reporte. Si hace falta código, se DETIENE y se reporta.

## Criterios de aceptación ejecutables

| # | Criterio | Comando / artefacto | Resultado esperado |
|---|----------|---------------------|--------------------|
| C1 | La variable existe en Railway y es un JSON de cuenta de servicio válido del proyecto correcto | `railway variables -s CoreX-SF -e production --json`, parseado localmente imprimiendo solo `type`, `project_id` y el prefijo de `private_key_id` | `service_account`, `corex-financial`, la llave vigente |
| C2 | Producción arranca con el canal push activo | `railway logs` → línea de arranque de avisos | `Notices: hourly loop started (push, email)` |
| C3 | `/api/push/config` da `enabled:true` a un usuario real | logs de Railway durante el arranque del 1.0.9 con una cuenta real + que la app siga hasta `POST /api/push/devices` (`PushSetup.tsx` solo registra si `serverCanPush()` es true) | `GET /api/push/config` 200 seguido de `POST /api/push/devices` 200 |
| C4 | El token del 1.0.9 queda registrado | fila en `push_devices` del usuario de prueba (sin imprimir el token) + `dumpsys package` | 1 fila viva (`dead_at` null), `versionName=1.0.9`, `versionCode=10` |
| C5 | Llega un push de prueba | `push_engine.fcm_send` contra ese token + captura de la bandeja + `dumpsys notification` | `fcm_send: ok` y la notificación de KoreX visible en el canal `korex_avisos` |
| C6 | Ningún secreto en el repo | `grep -rE "private_key\|fcm_token\|eyJ" misiones/evidencia/24 misiones/2026-11-28-cierre-push.md` | 0 coincidencias con valores (solo nombres de campo en este texto) |

## Reporte

**Resultado: gate cumplido.** El token push del 1.0.9 se registra sin error y el push de prueba llega al teléfono.
**Hallazgo principal:** el diagnóstico de la M23 era incorrecto. `FIREBASE_SERVICE_ACCOUNT_JSON` **ya estaba** en Railway. El `enabled:false` venía de que la prueba se hizo con el usuario demo, que el backend excluye a propósito.

### Commits

- `f62cbae`: criterios de aceptación y fila de la cola en `en-curso`.
- (este commit): Reporte, evidencia y la cola en `en-auditoria`.

### Paso a paso

1. **Llave.** No está en `C:\Users\Khine\.korex-keys\` (solo hay keystore y builds). Está en `~/Downloads`, en dos versiones: `corex-financial-firebase-adminsdk-fbsvc-6514a4ce7f.json` (21-nov 17:20, la vigente) y `…-42013bd5c1.json` (anterior). No se imprimió ni se copió al repo. Se recomienda moverla a `.korex-keys`.
2. **Railway.** La CLI no tenía sesión; Fabian hizo `railway login`. Servicio `CoreX-SF`, entorno `production`, `RAILWAY_PUBLIC_DOMAIN=corex-sf-production.up.railway.app`. La variable **ya existía**: 2385 caracteres, JSON válido, `type=service_account`, `project_id=corex-financial` y `private_key_id` con prefijo `6514a4` (coincide con la llave vigente). **No se modificó.**
3. **Redespliegue.** No hizo falta, porque la variable ya estaba cargada. El despliegue vigente arranca con `Notices: hourly loop started (push, email)`.
4. **`/api/push/config`.** `backend/routers/push.py:40` devuelve `push_engine.configured() and user_id != DEMO_USER_ID`, así que **la demo siempre recibe `false`**. Con una cuenta real responde 200 y la app sigue hasta `POST /api/push/devices`, que solo ocurre si `serverCanPush()` es true (`PushSetup.tsx`).
5. **Emulador.** AVD `Pixel_7_KoreX` con el APK `korex-1.0.9-vc10.apk` reinstalado (`versionName=1.0.9`, `versionCode=10`). Se usó una cuenta de prueba real creada por Fabian en producción (decisión de Fabian, 2026-11-28), con datos sembrados al azar a petición suya: 5 cuentas, 6 flujos y 6 suscripciones. `POST /api/push/devices` respondió 200 y dejó una fila `push_devices` viva (android, es, `token_len=142`). Push de prueba con `push_engine.fcm_send` (mismo código y misma llave que producción): `ok`. La notificación aparece en la bandeja (canal `korex_avisos`, color ámbar).

### Evidencia por criterio

| # | Evidencia | Resultado |
|---|-----------|-----------|
| C1 | Paso 2 (metadatos sin valores) | ✅ |
| C2 | `evidencia/24/04-railway-push.log`, línea `hourly loop started (push, email)` | ✅ |
| C3 | `04-railway-push.log`: `GET /api/push/config` 200 a las 05:14:40–41 UTC, seguido de `POST /api/push/devices` 200 | ✅ (inferido del flujo; el body no se registra en los logs) |
| C4 | `02-version-instalada.txt` + `05-registro-token.txt` | ✅ |
| C5 | `01-push-de-prueba-recibido.png` + `03-notificacion-dumpsys.txt` + `fcm_send: ok` | ✅ |
| C6 | `grep` de patrones de secreto en la evidencia y en este archivo → `0` | ✅ |

`04-railway-push.log` se sube con `git add -f` (el `.gitignore` ignora `*.log`). Las IPs de cliente están sustituidas por `<ip>`; el resto es el log tal cual.

`python scripts/verify.py` no se corrió porque la misión no cambia código: solo toca `misiones/` y ningún check de la puerta cubre esos archivos.

### Desviaciones y hallazgos

1. **No se tocó Railway.** La variable ya estaba bien; sobrescribirla no aportaba nada y era un riesgo.
2. **BUG (requiere código, NO arreglado; se reporta según la misión).** En `frontend/src/features/auth/AuthContext.tsx:72`, si la app arranca con la sesión demo, el `useEffect` retorna antes de suscribirse a `supabase.auth.onAuthStateChange`. Por eso, tras **salir de la demo e iniciar sesión con una cuenta real en la misma ejecución**, Supabase autentica (`last_sign_in_at` se actualiza) pero la app no recibe el usuario y se queda en "Iniciando sesión…". Reiniciar la app lo resuelve, porque la sesión persistida entra directa. Reproducido en el 1.0.9 el 2026-11-28. Afecta al embudo demo → registro, así que se propone una misión aparte.
3. El push de prueba se envió desde un script local con `push_engine.fcm_send`, porque no existe un endpoint de prueba. El token se leyó de la base y no se imprimió.

### Pendientes de Fabian

- Decidir si se abre la misión del bug de `AuthContext.tsx:72`.
- Mover la llave de `~/Downloads` a `~/.korex-keys` y decidir si se revoca la versión anterior (`42013bd5c1`).
- La cuenta de prueba (`hesfabianmr@…`) y sus datos sembrados quedan en producción; decidir si se conservan.
