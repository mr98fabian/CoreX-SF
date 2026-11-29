# Misión 24 — Cierre de la prueba de push: `FIREBASE_SERVICE_ACCOUNT_JSON` en Railway + re-verificación en el build 1.0.9

**Estado:** en-curso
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

_(pendiente)_
