# App Privacy (etiqueta de privacidad), respuestas del cuestionario

Revisado contra el código el 2026-12-12: rama `feat/ios-capacitor` en el commit `c4aa4ac` (árbol limpio salvo `appstore/`), que es lo que se va a subir. **Toda respuesta lleva su evidencia en código.** Si el código cambia antes del envío (por ejemplo, se activa Plaid o push en iOS), esta etiqueta deja de valer y hay que rehacerla.

Recordatorio de Apple: cuenta como «recolectado» lo que sale del dispositivo y queda guardado más tiempo del que dura la petición, ya sea en nuestros servidores (Railway + Supabase) o en los de un **socio** que procesa datos por nosotros (RevenueCat, FormSubmit). Lo que pasa solo en el teléfono no cuenta.

---

## 1. Pregunta inicial

**¿Tú o tus socios recolectan datos de esta app?** → **Sí.**

## 2. Rastreo (tracking)

**¿Se usa algún dato para rastrear?** → **No, en todos los tipos.** No hace falta el aviso de ATT (App Tracking Transparency).

Evidencia:
- No hay SDK de publicidad ni de analítica en el bundle: `frontend/package.json` solo trae Capacitor, `@capacitor-community/apple-sign-in`, `@revenuecat/purchases-capacitor` y `@supabase/supabase-js`. La búsqueda de `posthog|gtag|mixpanel|amplitude|sentry|segment|clarity|hotjar` en `frontend/src` no encuentra ninguna librería (solo la ruta `/dashboard/analytics` de la app y comentarios).
- En `frontend/src` y `frontend/ios` no aparecen `AdSupport`, `ATTrackingManager`, `AppTrackingTransparency`, `collectDeviceIdentifiers`, `setAdjustID` ni `setAppsflyerID`. Sin esas llamadas, RevenueCat no lee el IDFA.
- La política de privacidad dice «We do NOT use tracking cookies / analytics cookies from third parties / advertising pixels» (`frontend/src/features/legal/privacyCopy.ts:52`).

## 3. Tipos de datos a marcar

Todos: **vinculados a la identidad = Sí** (salvo donde se dice otra cosa), **rastreo = No**, **propósito = Funcionalidad de la app** (App Functionality).

| # | Categoría Apple → tipo | ¿Vinculado? | Propósito | Qué es, y evidencia en código |
|---|---|---|---|---|
| 1 | **Información de contacto → Nombre** | Sí | Funcionalidad | Nombre del registro con correo, de Google o de Apple (Apple lo manda solo en el primer inicio de sesión). Se guarda en Supabase Auth `user_metadata.full_name`. `frontend/src/lib/appleAuth.ts` (`scopes: 'email name'`, `appleFullName`), `frontend/src/features/auth/AuthContext.tsx:149-150` (`updateUser({ data: { full_name } })`), y el saludo «Hola, María» (`MyAccountPage.tsx:73`). Tabla `users.name` en `backend/models.py:12`. |
| 2 | **Información de contacto → Correo electrónico** | Sí | Funcionalidad | Inicio de sesión (Supabase Auth), correos de aviso del motor (`backend/email_engine.py`, interruptor `user_settings.email_enabled`, `models.py:121`) y el formulario de reporte (fila 9). Con «Ocultar mi correo» de Apple se guarda el correo de retransmisión. **No** se marca «Publicidad o marketing del desarrollador»: los correos son avisos del plan (misión, corte, celebración), no promociones. |
| 3 | **Información financiera → Otra información financiera** | Sí | Funcionalidad | Lo que el usuario **escribe a mano**: saldos, tasas, pagos mínimos, días de corte y de pago, límites de crédito (`Account`, `models.py:16-44`); ingresos y gastos recurrentes (`CashflowItem`, `:47`); movimientos (`Transaction`, `:70`; `MovementLog`, `:83`); suscripciones recurrentes (`RecurringSubscription`, `:274`); metas (`Goal`, `HouseGoal`) e historial de cortes (`CutHistory`, `:356`). |
| 4 | **Compras → Historial de compras** | Sí | Funcionalidad | La suscripción: plan, estado, tienda, fin del periodo (`Subscription`, `models.py:95-111`, `store_source='apple'`). RevenueCat recibe la compra de StoreKit y la asocia al `appUserID` = id de usuario de KoreX (`frontend/src/lib/appleBilling/index.ts`, `Purchases.configure({ apiKey, appUserID: userId })`), y el servidor la lee (`backend/routers/apple_iap.py`, `GET /v1/subscribers/{user_id}`). El manifiesto del SDK declara `PurchaseHistory` (`purchases-ios-spm/Sources/PrivacyInfo.xcprivacy`); en KoreX va **vinculado** porque lo atamos al id de usuario. |
| 5 | **Identificadores → ID de usuario** | Sí | Funcionalidad | El UUID de Supabase: está en todas las tablas (`user_id`) y se manda a RevenueCat como `appUserID` (ver fila 4). |
| 6 | **Identificadores → ID del dispositivo** | Sí | Funcionalidad | **El SDK de RevenueCat manda el IDFV** (identifierForVendor) en la cabecera `X-Apple-Device-Identifier` de cada petición. Pasa en el modo por defecto `.automatic` (`purchases-ios-spm/Sources/Purchasing/Configuration.swift:182` y `:675-708`; `Networking/HTTPClient/HTTPClient.swift:173`), y la app no lo cambia. RevenueCat lo asocia al `appUserID`. No es el IDFA. |
| 7 | **Datos de uso → Interacción con el producto** | Sí | Funcionalidad | Puntos por hábitos (check-in, pago registrado, corte en $0) con fecha (`EngagementPoint`, `models.py:375`), liga semanal (`LeagueWeek`, `:388`) y registro de avisos enviados (`EmailLog`). Lo marco por prudencia: son interacciones guardadas y vinculadas al usuario, aunque no sea analítica. |
| 8 | **Contenido del usuario → Otro contenido del usuario** | Sí | Funcionalidad | Textos libres que escribe el usuario: alias opcional del ranking y nombre y tono que le pone a su IA (`CoachProfile`, `models.py:313-324`). |
| 9 | **Contenido del usuario → Atención al cliente** | Sí | Funcionalidad | El widget de reporte del panel (`frontend/src/components/FeedbackWidget.tsx`, montado en `layouts/DashboardLayout.tsx:225`, también en iOS) manda **correo (obligatorio), mensaje, tipo, prioridad, ruta de la pantalla, navegador, sistema operativo y tamaño de pantalla** a un tercero, **FormSubmit** (`formsubmit.co`, línea 116), que lo reenvía a un Gmail personal. |

> Datos de diagnóstico: **no se marcan.** No hay SDK de fallos (ni Crashlytics, ni Sentry) en iOS. El «navegador / SO / pantalla» del widget va dentro de la solicitud de soporte (fila 9), solo si el usuario la envía.

## 4. Lo que NO se marca, y por qué

| Tipo | Por qué no | Evidencia |
|---|---|---|
| Información financiera → **Información de pago** | La tarjeta la procesa Apple; KoreX nunca la ve. | `lib/billing.ts`: en iOS el único camino es `apple_iap`, nunca Stripe. |
| Información financiera → **Información crediticia** | No se pide ni se calcula puntaje de crédito. «Utilización estimada» sale de los saldos que escribe el usuario (fila 3). | `AccountsPage` / regla legal: nunca hablar de credit score. |
| **Cuentas bancarias conectadas (Plaid)** | **Plaid está apagado en código**: las rutas `/api/plaid/*` no se montan y encender el interruptor tumba el arranque. | `backend/routers/transactions.py:176` `PLAID_IN_APP_ENABLED = False`; misión 20 (`misiones/2026-11-25-plaid-sin-auth.md`). **Si se reactiva, hay que actualizar esta etiqueta antes.** |
| **Ubicación** (precisa o aproximada) | No se pide ubicación. La zona horaria (`user_settings.timezone`) no es ubicación para Apple. | Sin `NSLocation*` en `ios/App/App/Info.plist`. |
| **Contactos, fotos, audio, salud, historial de navegación o búsqueda, información sensible** | La app no los pide ni los toca. | `Info.plist` no tiene ninguna clave `*UsageDescription`. |
| **Token de notificaciones push** | En iOS **no se registra push**: `startPush` necesita el plugin nativo `AppSettings`, que solo existe en Android, y la UI de push sale solo con `isAndroidApp()`. | `frontend/src/lib/push.ts:15-17, 84-87`; `PushSetup.tsx:29`; `AppSettingsPlugin.kt` (solo en `android/`). |
| **Contador de la calculadora** (`/api/public/calc-metric`) | Es anónimo y solo en la web pública; no se llega a él en iOS. | `backend/routers/public.py:92-108` |

## 5. Huecos que hay que cerrar ANTES de enviar (la etiqueta y la política deben decir lo mismo)

1. **La política de privacidad (`/privacy`) no nombra a Apple, a RevenueCat ni a FormSubmit.** Su lista de terceros (`privacyCopy.ts:47` en inglés, `:120` en español) solo tiene Supabase, Google, Vercel, Railway, Stripe y Google Play. Hay que añadir (ES y EN, regla `i18n-par`):
   - **Apple**: Sign in with Apple (nombre y correo, o correo de retransmisión) y el cobro de la suscripción en iOS.
   - **RevenueCat**: valida la compra de App Store; recibe el id de cuenta, el historial de compra y el identificador de proveedor del dispositivo (IDFV).
   - **FormSubmit**: reenvía los reportes del formulario de ayuda (correo, mensaje y datos técnicos de la pantalla).
2. **La política dice que recolecta «Pages visited, features used, and session duration» y «Browser type and device information»** (`privacyCopy.ts:32`), pero en el código no hay nada que registre páginas ni duración de sesión. Hay que corregir la política para que diga lo que la app hace de verdad, o marcar más datos de uso. Recomiendo corregir la política.
3. **FormSubmit con un Gmail personal en el código del cliente** (`FeedbackWidget.tsx:116`): la dirección queda pública dentro del bundle y los reportes pasan por un tercero que no está en la política. Lo mejor es mandarlos al backend propio o a un correo de soporte de korexf.com (el mismo de la URL de soporte, ver `ficha.md` §7).
4. **Conexión con «tu IA»** (OAuth/MCP, `/oauth/consent`): el usuario autoriza que **su propio** asistente lea sus datos. No es recolección nuestra ni un socio nuestro, así que no se marca en la etiqueta. Pero la guía 5.1.2(i) pide decir claramente cuándo se comparten datos personales con una IA de terceros y pedir permiso explícito. La pantalla de consentimiento es ese permiso; hay que mencionarlo en la política y en las notas al revisor (`revision.md`).

## 6. Zonas grises (decisión tomada, para que Fabian la vea)

- **Foto de perfil de Google** (`avatar_url` en `user_metadata`): es un enlace a la imagen de Google, no una foto que el usuario suba desde el teléfono. **No** la marco como «Fotos o videos». Si Apple pregunta, se responde así.
- **Bloqueo de la app con passkey (WebAuthn)** (`WebAuthnCredential`, `models.py:291`): se guarda solo la llave pública de la passkey. No es un dato biométrico (la biometría no sale del dispositivo) ni encaja en ningún tipo de Apple. No se marca.
- **Interacción con el producto (fila 7):** se puede discutir, pero marcarla de más no causa rechazos y marcarla de menos sí.

## 7. Resumen para pegar en App Store Connect

```
Datos vinculados a ti (Funcionalidad de la app; ninguno se usa para rastrear):
- Información de contacto: Nombre, Correo electrónico
- Información financiera: Otra información financiera
- Compras: Historial de compras
- Identificadores: ID de usuario, ID del dispositivo
- Datos de uso: Interacción con el producto
- Contenido del usuario: Otro contenido del usuario, Atención al cliente
Datos usados para rastrearte: ninguno
Datos no vinculados a ti: ninguno
```

## 8. Manifiesto de privacidad (`PrivacyInfo.xcprivacy`)

La app **no tiene** `PrivacyInfo.xcprivacy` propio en `frontend/ios/App/App/`; solo traen el suyo los SDK (RevenueCat: `UserDefaults` CA92.1 y `PurchaseHistory`). Apple pide manifiesto a nivel de app si se usan *required reason APIs*, y la capa web de Capacitor usa `UserDefaults` y `localStorage`. Va en el checklist (`checklist-envio.md`, paso B4): crear el manifiesto con `NSPrivacyTracking=false`, los tipos de la sección 7 y `NSPrivacyAccessedAPICategoryUserDefaults` (CA92.1).
