# Misión: 1.0.11, crash de login (Firebase no inicializado) + 3 detalles de pulido
- **ID:** 2026-11-29-crash-firebase-1-0-11
- **Estado:** en-curso
- **Rama:** fix/crash-firebase-1-0-11
- **Repo:** CoreX-SF
## Objetivo
Que la app Android no se cierre al iniciar sesión (1.0.10, C7) y que el registro de push nunca
pueda tumbarla; subir a 1.0.11 (versionCode 12) con tres detalles de pulido.
## Contexto
- C7 (2026-11-29): 5 × `FATAL EXCEPTION: CapacitorPlugins` → `IllegalStateException: Default
  FirebaseApp is not initialized` en `PushNotificationsPlugin.register`. El build salió sin
  `frontend/android/app/google-services.json` (gitignored), así que `build.gradle` no aplicó
  google-services. La excepción salta en el hilo nativo del plugin: un try/catch de JS no la ataja.
- El rollout de 1.0.10 en prueba interna está PAUSADO (orden de Fabian) hasta la 1.0.11.
- Mismo mecanismo de versión que la M33: `versionCode`/`versionName` en `android/app/build.gradle`.
## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba (test / comando / artefacto) | Resultado esperado |
|---|----------|-----------------------------------------------|--------------------|
| 1 | Sin Firebase en el build, el push no llama al código nativo que se cae | `npx vitest run src/components/push.test.tsx` («push never takes the app down») | passed |
| 2 | Un `register()` que falla se registra en log y no corta el login | ídem, caso «a failing register()» | passed |
| 3 | Un release sin `google-services.json` no se puede construir | `gradlew bundleRelease` sin el archivo | BUILD FAILED con el mensaje de la guarda |
| 4 | El AAB 1.0.11 lleva Firebase y la versión nueva | `bundleRelease` con el archivo; `aapt2`/`bundletool` sobre el AAB | versionCode 12, versionName 1.0.11, recurso `google_app_id` presente |
| 5 | El menú muestra solo `KoreX v{versionName}` | `npx vitest run src/components/AppMenuSection.test.tsx` | passed («KoreX v1.1») |
| 6 | Acerca de muestra la versión instalada, no `package.json` | `npx vitest run src/hooks/useInstalledVersion.test.tsx`; en el emulador | passed; «v1.0.11» en Ajustes → Acerca de |
| 7 | `useVersionCheck` no cambia (sin banner falso) | `git diff origin/main...HEAD -- frontend/src/hooks/useVersionCheck.tsx frontend/vite.config.ts` | vacío |
| 8 | Avatar caducado → inicial | `npx vitest run src/components/UserAvatar.test.tsx` | passed |
| 9 | C7: demo → salir → login real sin reiniciar, sin crash | emulador + `adb logcat -b crash` vacío tras el login | sesión real cargada, 0 FATAL |
| 10 | Puerta compartida en verde | `python scripts/verify.py` | `verify: OK` (exit 0) |
| 11 | Migraciones | sin cambios en backend | «sin migraciones» |
## No tocar
- Play Console (ni subir el AAB ni reanudar el rollout: Mijo/Fabian).
- `useVersionCheck`, `vite.config.ts`, backend, otras ramas.
- `google-services.json` NO se commitea (gitignored).
## Reporte (lo llena Claude al ejecutar)
