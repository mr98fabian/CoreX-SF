# Misión: 1.0.11, crash de login (Firebase no inicializado) + 3 detalles de pulido
- **ID:** 2026-11-29-crash-firebase-1-0-11
- **Estado:** en-auditoria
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
- **Fecha:** 2026-11-29
- **Rama y commits:** `fix/crash-firebase-1-0-11` desde `ec516a8`: `6486724` (criterios), `6c0b943` (guarda de push), `b8dd977` (1.0.11 + bloqueo de release), `583369f` (3 detalles).
- **Causa verificada en el log (no supuesta):** `logcat -b crash` de la 1.0.10 = 5 × `FATAL EXCEPTION: CapacitorPlugins` → `IllegalStateException: Default FirebaseApp is not initialized in this process com.korexf.app` en `FirebaseMessaging` ← `PushNotificationsPlugin.register`. `frontend/android/app/google-services.json` no existía en el checkout del build, y `build.gradle` solo aplica google-services si el archivo existe. La excepción salta en el hilo nativo del plugin, así que JS no puede atajarla.
- **Arreglo:** (a) `google-services.json` (proyecto Firebase de KoreX, paquete `com.korexf.app`) colocado en `android/app/`; está en .gitignore y **no** se commitea. (b) `AppSettings.firebaseReady()` nativo (mira el recurso `google_app_id`): JS salta `register()` si falta y envuelve el registro en try/catch con `console.warn`. (c) Gradle aborta las tareas `*Release*` si falta el archivo.
- **Evidencia de los criterios de aceptación:**
  1-2. `push.test.tsx`: 17 passed, incluidos los 4 casos de «push never takes the app down».
  3. Sin el archivo: `./gradlew bundleRelease -PplayUpload` → `google-services.json is missing in android/app/…` · `BUILD FAILED in 15s` (exit 1).
  4. Con el archivo: `bundleRelease` → `BUILD SUCCESSFUL in 51s`; `assembleRelease` → `BUILD SUCCESSFUL in 35s`. `aapt2 dump badging` del APK: `versionCode='12' versionName='1.0.11'`; `aapt2 dump resources`: `string/google_app_id` presente; manifest del AAB: `1.0.11`. Firma del AAB (`keytool -printcert`): la misma huella SHA256 que `korex-1.0.10-vc11.aab` (misma llave de subida).
     - `korex-1.0.11-vc12.aab` SHA-256 `9b432ef672bff6832c5631f621b00e725d8e91979a3dbebba3a29cedfc72d02d`
     - `korex-1.0.11-vc12.apk` SHA-256 `1f057e80e526696d24d0037368a36b956d718710a0af7e6653e3874621a9ae7c` (llave debug de sideload, como en la M33)
  5. `AppMenuSection.test.tsx` passed («KoreX v1.1»); en el emulador, el menú muestra «KoreX v1.0.11».
  6. `useInstalledVersion.test.tsx`: 3 passed. En el emulador, Configuración → Acerca de muestra «KoreX v1.0.11» y Versión «1.0.11»; antes decía «v1.0.0».
  7. `git diff origin/main...HEAD -- useVersionCheck.tsx vite.config.ts backend` → vacío; en el emulador no aparece ningún banner de actualización.
  8. `UserAvatar.test.tsx`: 3 passed (onError → inicial).
  9. C7 en el emulador con la 1.0.11: la app abre con la sesión real guardada sin cerrarse (la 1.0.10 se caía justo ahí); logcat: `FirebaseApp initialization successful`. Cerrar sesión → «Probar demo» (María) → Cerrar sesión → login con la cuenta real (la contraseña la tecleó su dueño) → se carga la sesión real (su nombre y sus deudas, nada del demo) → Cuentas usable. El mismo proceso de principio a fin (sin reiniciar la app); `logcat -b crash` vacío. **PASA.** Las capturas están fuera del repo, en la carpeta de notas compartida.
  10. `python scripts/verify.py --force`: pytest OK, alembic-heads OK, vitest OK, eslint OK, build OK → `verify: OK`.
  11. Sin migraciones (el backend no aparece en el diff).
- **Checklist de auto-verificación:**
  - [x] Diff: 14 archivos, +244/−28 (`git diff --stat origin/main...HEAD`).
  - [x] Fuera de alcance = 0: solo push, build.gradle (versión + guarda), menú, Ajustes/Acerca de, avatar, la misión y la cola.
  - [x] Migraciones: ninguna.
  - [x] grep de `console.log`/`any`/secretos sobre el diff → vacío (los avisos nuevos son `console.warn`, a propósito).
  - [x] Puerta compartida → `verify: OK`.
- **Desviaciones o dudas:**
  - El avatar se extrajo a `components/UserAvatar.tsx` para poder testear el onError; `DashboardLayout` solo lo usa.
  - `cap sync` dejó `capacitor.build.gradle` y `capacitor.settings.gradle` con cambios solo de fin de línea: restaurados.
  - El pie del login sigue diciendo «KoreX Financial System v1.0» (texto fijo, fuera de alcance).
- **Fallos preexistentes:** ninguno.
