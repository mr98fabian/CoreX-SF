# Notas para la revisión de Apple (App Review)

Hay dos partes: **(A)** el texto para pegar en App Store Connect → Versión → «Información para la revisión de la app» → Notas, y **(B)** los riesgos de rechazo conocidos, cada uno con su evidencia y la respuesta preparada.
Base: rama `feat/ios-capacitor` (commits `c28b1d4`…`c4aa4ac`), revisada el 2026-12-12.

---

## A. Credenciales y notas (para pegar)

**Cuenta de inicio de sesión** (campos «Nombre de usuario» y «Contraseña» de App Store Connect):

```
Usuario:     [CORREO DE LA CUENTA DE REVISIÓN, ej. appreview@korexf.com]
Contraseña:  [la llena Fabian en el panel; no se guarda en el repo]
```

> Esta cuenta **todavía no existe**: hay que crearla (checklist, paso C3). Debe ser una cuenta real con correo y contraseña, ya confirmada, en plan Gratis y **sin compras**, para que el revisor pruebe la suscripción con su propia cuenta Sandbox. Precargarle 3 o 4 deudas ficticias para que no vea pantallas vacías.

**Notas** (en inglés: los revisores trabajan en inglés):

```
KoreX is a debt payoff planning tool. Users type in their own debts (balances, APRs, minimum payments, statement dates) and income; KoreX calculates a payoff order and shows one action per day ("Today · your only to-do"). It does not connect to banks, move money, make payments, lend, or give financial advice. All figures are labeled as estimates.

HOW TO SIGN IN
1) Demo account (above): enter the email and password on the login screen and tap "Iniciar sesión". This is a regular free account with sample data, so you can test the subscription with your Sandbox Apple ID.
2) "Probar demo" (Try demo) on the login screen opens a shared demo with fictional data (persona "María González (Demo)") and all features unlocked, with no account. Purchases are disabled in the shared demo on purpose; please use the account above to test the subscription.
3) "Continuar con Apple" (Sign in with Apple) is offered on the login screen above "Continuar con Google", as Guideline 4.8 requires.
The app's language follows the device; it is shown in Spanish (Latin America). You can switch to English in Ajustes (Settings) > Idioma y apariencia.

SUBSCRIPTION (In-App Purchase, auto-renewable)
- Product: KoreX Anual (com.korexf.app.anual), USD 99.99 per year, with a 7-day free trial as an introductory offer for eligible accounts.
- Where: menu (☰) > Ajustes > Plan > "Ver planes" (screen "Planes"), or any "upgrade" prompt. On iOS every purchase goes through StoreKit (via RevenueCat). The iOS build never opens a web checkout or links to one.
- After a purchase, our server verifies it with RevenueCat before unlocking the plan.
- Restore Purchases: the "Restaurar compras" button is on the same "Planes" screen, under the plan cards.
- Manage or cancel: "Gestionar en App Store" on the same screen opens Apple's subscription page.
- The Free plan stays usable without paying (up to 2 debts and the month-by-month debt calendar).

ACCOUNT DELETION (5.1.1(v))
Ajustes > Mi cuenta > "Eliminar cuenta" deletes the account and all its data from inside the app. The same flow is described at https://korexf.com/eliminar-cuenta.

AI CONNECTION (optional, paid plan)
Users can connect their own AI assistant to read their KoreX data. Nothing is shared until the user explicitly approves it on a consent screen (OAuth). KoreX does not include or pay for any AI model.

Privacy Policy: https://korexf.com/privacy
Terms of Use: https://korexf.com/terms
Contact: [support email / phone, filled in by Fabian]
```

> Las rutas de pantalla de las notas existen en el código: login `data-testid="login-apple"` y «Probar demo» (`LoginPage.tsx`); Ajustes → Plan → «Ver planes» (`SettingsHome.tsx:132`) → `/dashboard/settings/plans` (`PlansPage.tsx`); «Restaurar compras» y «Gestionar en App Store» (`StoreActions.tsx`, `data-testid="play-restore"` / `play-manage`; captura `capturas/crudas/6.9/04-planes-restaurar.png`); «Eliminar cuenta» (`MyAccountPage.tsx`, `/dashboard/settings/cuenta`). La compra en la demo compartida muestra «Crea tu cuenta para elegir un plan» (`PlansPage.tsx:49`), y por eso hace falta la cuenta de revisión.

---

## B. Riesgos de rechazo conocidos y respuesta preparada

Leyenda: 🔴 hay que arreglarlo antes de enviar · 🟡 mitigado, con la respuesta lista · 🟢 cumple.

### Guía 3.1.1: compras dentro de la app

| Punto | Estado | Evidencia | Qué hacer / cómo se responde |
|---|---|---|---|
| El contenido de pago se vende con IAP | 🟢 | `lib/billing.ts`: en iOS `getBillingProvider()` devuelve `apple_iap`; `PlansPage`, `SettingsPage` y `UpgradeModal` llaman `store.buy()` y salen antes del checkout de Stripe | — |
| **Canje de códigos de acceso** («¿Tienes un código? Canjéalo») | 🔴 | `SettingsHome.tsx:136-140` (enlace visible para cualquier cuenta que no sea demo) → `SettingsPage.tsx:850-860` `POST /api/codes/redeem` da meses gratis o Founder **sin pasar por Apple**. La 3.1.1 prohíbe abrir funciones con «license keys» o mecanismos propios | **Ocultar el enlace y la tarjeta del código cuando `getBillingProvider() === 'apple_iap'`** (cambio pequeño de frontend, con test). Los códigos promocionales en iOS se hacen con *Offer Codes* de App Store Connect. Si un usuario que canjeó en la web entra en iOS, su acceso sigue valiendo (3.1.3(b), «Multiplatform services») |
| Usuarios que pagaron en la web (Stripe) o en Android | 🟡 | `Subscription.store_source` (`stripe` / `google_play` / `apple`) | Respuesta: «Users who subscribed on our website can sign in and use what they bought, as 3.1.3(b) allows. The iOS app does not link to, mention, or open any other way to pay.» |
| Página `/calculadora` con «Luego $100 al año en Google Play» | 🟢 en iOS | `CalculadoraPage.tsx:18,339,349`. En iOS no se llega: `LandingGate.tsx:18` manda a `/login` y ninguna pantalla enlaza a `/calculadora` | No usarla en capturas ni en notas. Si algún día se enlaza desde la app, hay que quitarle el llamado a Play en iOS |

### Guía 3.1.2: suscripciones con renovación automática

| Punto | Estado | Evidencia | Qué hacer |
|---|---|---|---|
| Precio, periodo y prueba visibles antes de comprar | 🟡 | La tarjeta usa `priceString` y la oferta introductoria de StoreKit (`appleBilling/index.ts`, `getAppleProduct`). **Hoy, sin clave de RevenueCat, dice «El plan aún no está disponible en App Store»** (captura `crudas/6.9/03-planes.png`) | Configurar RevenueCat y el producto (checklist D) y comprobar en Sandbox que aparezcan «$99.99/año» y la línea de la prueba de 7 días |
| **Enlaces a Términos de uso (EULA) y Política de privacidad en la pantalla de compra** | 🔴 | `PlanCards.tsx`, `PlansPage.tsx` y `StoreActions.tsx` no tienen enlaces a `/terms` ni a `/privacy`. Es una de las causas de rechazo más comunes (2.1 / 3.1.2) | Añadir debajo de «Restaurar compras» dos enlaces, «Términos de uso» y «Privacidad» (ES/EN, `i18n-par`). En la ficha ya están en la descripción (`ficha.md` §4) y en el campo de URL de privacidad |
| Restaurar compras | 🟢 | `StoreActions.tsx` («Restaurar compras» → `restoreApple` → `POST /api/subscriptions/apple/verify`) | — |

### Guía 4.8: servicios de inicio de sesión

| Punto | Estado | Evidencia | Qué hacer / respuesta |
|---|---|---|---|
| Hay Google, así que hace falta Sign in with Apple | 🟢 en código | `LoginPage.tsx`: botón `login-apple` sobre el de Google, en iOS y web; hoja nativa con `@capacitor-community/apple-sign-in` → `supabase.auth.signInWithIdToken` (`appleAuth.ts`) | — |
| **El botón de Apple funciona en el build que se envía** | 🔴 hasta configurarlo | Si el proveedor Apple no está activo en Supabase, la app muestra «Apple aún no está configurado en el panel de Supabase» (`loginCopy.ts`): el revisor lo vería como función rota (2.1) | Checklist C1 y C2: capacidad «Sign in with Apple» en el App ID y en Xcode (hoy **no hay `.entitlements`** en `ios/App`), y Supabase → Providers → Apple con `com.korexf.app` en Client IDs. Probarlo en un iPhone real antes de enviar |
| Diseño del botón | 🟡 | Botón blanco con el logo de Apple y «Continuar con Apple», del mismo tamaño que el de Google y arriba de él | Cumple las HIG (mismo tamaño o más grande, igual de visible). No hay que responder nada salvo que pregunten |

### Guía 5.1.1(v): borrar la cuenta (va de la mano con 4.8)

| Punto | Estado | Evidencia | Qué hacer |
|---|---|---|---|
| Borrar la cuenta desde la app | 🟢 | `DELETE /api/user/me` (`backend/routers/account.py`), pantalla Ajustes → Mi cuenta | — |
| **Revocar el token de Sign in with Apple al borrar la cuenta** | 🟡/🔴 | `account.py` borra los datos y el usuario de Supabase, pero **no llama** al endpoint de Apple `https://appleid.apple.com/auth/revoke`. Apple lo pide a las apps con SIWA desde 2022 | Implementar la revocación con el *client secret* (.p8) al borrar cuentas que tengan el proveedor `apple`. Si no da tiempo, enviar igual y tenerlo como primer arreglo: no suele revisarse en la 1.0, pero es un requisito |
| Confirmación al borrar una cuenta que solo usa Apple | 🟡 | Las cuentas sin contraseña confirman **escribiendo su correo** (`account.py:57-61`). Con «Ocultar mi correo» eso es un `…@privaterelay.appleid.com` largo. Se muestra en la misma pantalla (`account-email`), pero es fricción | Recomendación: para cuentas de Apple, confirmar con un botón y la palabra «ELIMINAR», o volviendo a pedir Apple. Respuesta si preguntan: «The account email is displayed on the same screen; the user confirms by typing it.» |

### Guía 5.2.1 (propiedad intelectual de terceros) y servicios financieros (5.1.1(ix) / 3.2.1(viii))

> Nota: en las guías actuales, la **5.2.1** es «Propiedad intelectual, en general». La regla de **servicios financieros** (apps de préstamos, banca o inversión que deben publicarse desde la cuenta de la entidad regulada) es la **5.1.1(ix)**, y la de préstamos personales es la **3.2.1(viii)**. Cubro las tres porque al revisor de Finanzas le pueden salir cualquiera.

| Punto | Estado | Evidencia | Respuesta preparada |
|---|---|---|---|
| ¿Es un servicio financiero regulado? (5.1.1(ix)) | 🟡 | KoreX no presta, no guarda fondos, no ejecuta pagos ni se conecta a bancos (Plaid apagado: `transactions.py:176`). Se publica desde la cuenta de organización **Kontrolly Consulting LLC**, la misma entidad de los términos (`termsCopy.ts:37`) | «KoreX is planning and education software. It does not provide banking, lending, investment, credit repair, or debt settlement services, does not hold or move user funds, and does not connect to financial institutions. Users enter their own numbers and make their own payments. All results are labeled as estimates. The app is published by Kontrolly Consulting LLC, the company that operates the service.» |
| ¿Préstamos? (3.2.1(viii)) | 🟢 | No ofrece ni intermedia préstamos | — (no aplica) |
| Nombres y logos de bancos o tarjetas (5.2.1) | 🟡 | La demo usa nombres genéricos de redes («Tarjeta Visa», «Mastercard», «Discover») escritos por el usuario ficticio. `Account.logo_url` y `AccountLogo.tsx` muestran logos oficiales que venían de Plaid, que está apagado | En las capturas no hay logos de bancos, solo texto genérico y la inicial «T». Respuesta: «Account names are typed by the user; the app is not affiliated with any bank or card network.» Recomendación: no mostrar logos de marcas de terceros en iOS mientras no haya acuerdo |
| Cifras y promesas (2.3.1 y FTC) | 🟢 | Todas las cifras dicen «estimado»; la descripción no promete resultados (`ficha.md`) | — |

### Otros riesgos que encontré al revisar

| Guía | Riesgo | Estado | Evidencia | Qué hacer |
|---|---|---|---|---|
| 4.2 (funcionalidad mínima) | App hecha con Capacitor (WebView), que puede parecer «un sitio web empaquetado» | 🟡 | Tiene funciones nativas reales: hoja de Sign in with Apple, StoreKit, hápticos y uso sin conexión del cálculo diario | Respuesta: «The app is built for daily use on the phone: native Sign in with Apple, StoreKit subscriptions, haptics, and a daily plan computed from the user's own data. It is not a wrapper around our marketing site.» |
| 2.1 (app completa) | Backend de producción sin la ruta `apple_iap` o sin variables → la compra no activa el plan | 🔴 hasta desplegar | `backend/routers/apple_iap.py` responde 503 sin `REVENUECAT_SECRET_KEY` / `REVENUECAT_WEBHOOK_AUTH` (falla cerrado) | Fusionar `feat/ios-capacitor` en main, desplegar en Railway con las 2 variables y probar una compra Sandbox de punta a punta antes de enviar (checklist D y E) |
| 2.3.3 / 2.3.10 (capturas y metadatos) | Captura de la calculadora web con «Google Play» | 🟢 | Excluida del set de la tienda (`capturas/LEEME.md`) | — |
| 2.1 / requisitos de iPad | `TARGETED_DEVICE_FAMILY = "1,2"` en `project.pbxproj`: la app se declara también para iPad, así que App Store Connect **pedirá capturas de iPad de 13"** y el revisor puede probarla en iPad | 🟡 | `frontend/ios/App/App.xcodeproj/project.pbxproj:316` | Recomendación: dejarla **solo para iPhone** (`TARGETED_DEVICE_FAMILY = 1`) en la 1.0. Si no, tomar capturas en el simulador «iPad Pro 13-inch (M5)» con el mismo script |
| Info.plist | `UIRequiredDeviceCapabilities = armv7` (heredado de la plantilla) y orientaciones horizontales en iPhone | 🟡 | `ios/App/App/Info.plist` | Cambiar a `arm64` y, si la UI no está pensada para horizontal, dejar solo vertical en iPhone |
| 5.1.2(i) (compartir datos con una IA de terceros) | Conectar «tu IA» | 🟢/🟡 | Consentimiento OAuth explícito en `/oauth/consent` | Ya está en las notas (A). Añadirlo a la política de privacidad (ver `privacidad.md` §5.4) |
| 5.1.1 (política de privacidad exacta) | La política no nombra a Apple, RevenueCat ni FormSubmit, y dice que mide páginas y duración de sesión (no es cierto) | 🔴 | `privacyCopy.ts:32, 47, 120` | Corregirla antes de enviar (`privacidad.md` §5) |

## C. Si llega un rechazo

1. Leer el mensaje en el Centro de resoluciones. Contestar **en inglés**, corto, citando la guía y usando las respuestas de la sección B.
2. Si piden un video de la compra o del borrado de cuenta, grabarlo en un iPhone real con la cuenta de revisión y una cuenta Sandbox (`xcrun simctl io <UDID> recordVideo` sirve para el simulador, pero la compra real se graba mejor en el teléfono).
3. Si piden un cambio de código, se abre una misión en `misiones/` con su rama, como siempre. No se parchea directo en `main`.
