# Checklist de envío a App Store: KoreX iOS

Para el día en que Apple apruebe la cuenta de desarrollador de Kontrolly. Preparado el 2026-12-12. **Nada se ha enviado.**
Quién hace qué: 👤 **Fabian en persona** (identidad, firmas, banca, datos legales) · 🤖 **Mijo/Claude** (código, configuración técnica, textos, capturas) · 👥 los dos (Fabian da acceso o aprueba y Claude ejecuta).

Orden: A → B → C → D → E → F → G. B se puede hacer **ya**, sin esperar a Apple.

---

## A. Cuenta, acuerdos, impuestos y banca (App Store Connect)

| # | Paso | Quién |
|---|---|---|
| A1 | Entrar a App Store Connect con el Apple ID de la cuenta de organización y aceptar el **Apple Developer Program License Agreement** vigente | 👤 |
| A2 | **Negocios** (Business, antes «Acuerdos, impuestos y banca») → aceptar el acuerdo de **Paid Applications** (apps de pago). Sin él no se pueden vender suscripciones y el producto no aparece en Sandbox | 👤 |
| A3 | Cargar la **cuenta bancaria** de Kontrolly Consulting LLC (banco, ABA/routing, número de cuenta, titular igual al nombre legal) | 👤 |
| A4 | **Formularios de impuestos**: W-9 de EE. UU. (EIN de la LLC). Revisar si piden más formularios por país | 👤 |
| A5 | Esperar a que el estado de Paid Applications diga **Activo** (puede tardar de horas a días) | 👤 (revisa) |
| A6 | **Usuarios y acceso**: si Claude va a operar App Store Connect o la API, crear una **clave de API de App Store Connect** (rol App Manager) y guardarla fuera del repo. Fabian decide si da ese acceso; sin él, Claude prepara y Fabian pega | 👤 crea · 🤖 usa |

## B. Arreglos en el código antes del build (se puede empezar ya)

Cada uno es una misión con su rama, siguiendo `misiones/INSTRUCCIONES.md`. Vienen de `revision.md` §B y `privacidad.md` §5.

| # | Paso | Quién | Prioridad |
|---|---|---|---|
| B1 | Ocultar «¿Tienes un código? Canjéalo» (`SettingsHome.tsx:136-140`) y la tarjeta de canje cuando `getBillingProvider() === 'apple_iap'`. Con test (guía 3.1.1) | 🤖 | 🔴 |
| B2 | Enlaces «Términos de uso» y «Privacidad» en la pantalla de Planes, bajo «Restaurar compras» (`StoreActions.tsx` / `PlansPage.tsx`), en ES y EN (guía 3.1.2) | 🤖 | 🔴 |
| B3 | Política de privacidad (`privacyCopy.ts`, ES/EN): añadir Apple, RevenueCat (IDFV, historial de compra) y FormSubmit (o reemplazarlo); quitar «páginas visitadas y duración de sesión»; mencionar la conexión con tu IA. Fabian aprueba el texto legal | 🤖 redacta · 👤 aprueba | 🔴 |
| B4 | Crear `frontend/ios/App/App/PrivacyInfo.xcprivacy`: `NSPrivacyTracking=false`, los tipos de datos de `privacidad.md` §7 y `NSPrivacyAccessedAPICategoryUserDefaults` (CA92.1) | 🤖 | 🔴 |
| B5 | `project.pbxproj`: `TARGETED_DEVICE_FAMILY = 1` (solo iPhone en la 1.0). Si no, faltan capturas de iPad de 13" | 🤖 | 🟡 |
| B6 | `Info.plist`: `UIRequiredDeviceCapabilities` de `armv7` a `arm64`; solo orientación vertical en iPhone | 🤖 | 🟡 |
| B7 | Revocar el token de Sign in with Apple al borrar la cuenta (`backend/routers/account.py` → `https://appleid.apple.com/auth/revoke`, con la clave .p8 de C1) | 🤖 | 🟡 (requisito; puede ir justo después de la 1.0) |
| B8 | Página de soporte `https://korexf.com/soporte` con un correo de contacto real. Fabian elige el correo y lo crea | 👤 correo · 🤖 página | 🔴 (URL obligatoria) |
| B9 | FeedbackWidget: dejar de mandar reportes a un Gmail personal por FormSubmit; mandarlos al backend o al correo de soporte de B8 | 🤖 | 🟡 |
| B10 | Encabezado de Planes cortado en iOS («claros, sin letra chica» aparece suelto arriba del título; se ve en la captura 08) | 🤖 | 🟡 |
| B11 | Correr la verificación de CI (eslint, build, pytest) y fusionar `feat/ios-capacitor` en `main` cuando Fabian lo ordene | 🤖 · 👤 ordena | 🔴 |

## C. Identificador, Sign in with Apple y cuenta de revisión

| # | Paso | Quién |
|---|---|---|
| C1 | developer.apple.com → Identifiers → registrar App ID **`com.korexf.app`** con la capacidad **Sign in with Apple**. Crear una **clave (.p8) de Sign in with Apple** y anotar Key ID y Team ID. La .p8 se guarda en el gestor de secretos, **nunca en el repo** | 👤 crea la clave (cuenta) · 🤖 guía |
| C2 | Xcode: en el target App, añadir la capacidad **Sign in with Apple** (genera el `.entitlements`, hoy no existe) y elegir el Team. Supabase → Authentication → Providers → **Apple**: activarlo y poner `com.korexf.app` en Client IDs (más Services ID, Team ID, Key ID y .p8 si se usa también en la web). Probar «Continuar con Apple» en un iPhone real | 🤖 Xcode · 👥 Supabase (Fabian da acceso) |
| C3 | Crear la **cuenta de revisión** (correo + contraseña, por ejemplo `appreview@korexf.com`), confirmada, en plan Gratis, **sin compras**, con 3 o 4 deudas ficticias. La contraseña la guarda Fabian y la pega él en App Store Connect | 🤖 crea y carga datos · 👤 contraseña |
| C4 | App Store Connect → Apps → **+ Nueva app**: plataforma iOS, nombre `KoreX: Plan para tus deudas`, idioma principal Español (México), bundle `com.korexf.app`, SKU `korex-ios-001`, acceso completo | 👤 (o 🤖 con la clave de A6) |

## D. Suscripción y RevenueCat

| # | Paso | Quién |
|---|---|---|
| D1 | App Store Connect → la app → **Suscripciones** → crear grupo «KoreX» → suscripción con ID de producto **`com.korexf.app.anual`** (exacto: está fijado en `frontend/src/lib/appleBilling/index.ts:14` y `backend/routers/apple_iap.py:49`), duración **1 año** | 🤖 prepara · 👤 o 🤖 con A6 |
| D2 | Precio: **USD 99.99** (EE. UU.); dejar que Apple calcule los demás países o limitar disponibilidad a EE. UU. | 👤 decide |
| D3 | **Oferta introductoria**: Prueba gratis, **7 días**, todos los territorios disponibles. (El código la lee de `introPrice`, `appleBilling/index.ts:71`) | 🤖 |
| D4 | Localización de la suscripción (ES y EN): nombre visible «KoreX Anual», descripción corta. Captura de revisión de la pantalla de Planes con el precio (la nueva de E3) | 🤖 |
| D5 | Generar la **clave compartida específica de la app** (App-Specific Shared Secret) y una **clave de In-App Purchase (.p8)** para RevenueCat | 👤 (cuenta) |
| D6 | RevenueCat: crear proyecto → app iOS `com.korexf.app` → pegar la .p8 de IAP / shared secret → importar el producto `com.korexf.app.anual` | 👥 |
| D7 | Claves de RevenueCat: **clave pública de iOS** (`appl_…`) → `VITE_REVENUECAT_IOS_KEY` en el entorno del build de iOS; **clave secreta** (`sk_…`) → `REVENUECAT_SECRET_KEY` en Railway | 👤 copia los valores · 🤖 configura. Nunca en el repo |
| D8 | RevenueCat → Integrations → **Webhook** a `https://<backend de producción>/api/subscriptions/apple/webhook` con un header Authorization inventado; ese mismo valor exacto va en `REVENUECAT_WEBHOOK_AUTH` en Railway | 🤖 |
| D9 | App Store Connect → la app → App Information → **URL de notificaciones del servidor de App Store** (V2): la que da RevenueCat | 🤖 |

## E. Backend y prueba de punta a punta

| # | Paso | Quién |
|---|---|---|
| E1 | Desplegar en Railway la versión con `apple_iap` y las dos variables de D7/D8. Comprobar que `/api/subscriptions/apple/verify` ya no responde 503 | 🤖 (👤 aprueba el despliegue a producción) |
| E2 | Crear un **tester de Sandbox** (Usuarios y acceso → Sandbox) e iniciar sesión con él en el iPhone de prueba (Ajustes → App Store → Cuenta de Sandbox) | 👤 |
| E3 | En un build de desarrollo, con la cuenta de revisión: Planes muestra «$99.99/año» y la línea de la prueba de 7 días → comprar → el servidor activa el plan → «Restaurar compras» funciona → «Gestionar en App Store» abre la página de Apple. **Volver a capturar Planes** (`capturas/herramientas/capturar.sh`) y recomponer (`swift appstore/capturas/componer.swift appstore/capturas`) | 🤖 · 👤 en su iPhone |
| E4 | Borrar una cuenta de prueba creada con Apple y comprobar que se borra todo (y que se revoca el token si B7 ya está) | 🤖 |

## F. Build y TestFlight

| # | Paso | Quién |
|---|---|---|
| F1 | `npm run build` + `npx cap sync ios` con `VITE_REVENUECAT_IOS_KEY` de producción | 🤖 |
| F2 | Xcode: firma automática con el Team de Kontrolly, versión **1.0**, build **1** (sube +1 en cada subida). Product → Archive → Distribute → App Store Connect | 🤖 (en la Mac de Fabian, con su sesión de Xcode) |
| F3 | **Cumplimiento de exportación**: la app solo usa HTTPS/cifrado estándar → «No» al cifrado propio. Para no contestarlo en cada build: `ITSAppUsesNonExemptEncryption = NO` en `Info.plist` | 🤖 |
| F4 | TestFlight: probar en **TestFlight interno** (Fabian y quien él diga) el login con Apple, Google y correo, la demo, la compra Sandbox, restaurar y borrar cuenta | 👥 |

## G. Ficha y envío a revisión

| # | Paso | Quién |
|---|---|---|
| G1 | Pegar los campos de `ficha.md` (nombre, subtítulo, promocional, descripción, palabras clave, URLs, copyright, categorías Finanzas / Productividad). Correr antes `python3 appstore/contar.py` | 🤖 |
| G2 | Subir las capturas de `capturas/tienda/6.9/` (1320 × 2868) y, opcional, `6.5/` (1284 × 2778), en el orden 01→08 con la 08 **ya recapturada** (E3) | 🤖 |
| G3 | **App Privacy**: contestar con `privacidad.md` §7, después de que B3 esté publicado (la política y la etiqueta deben coincidir) | 🤖 |
| G4 | Clasificación por edad: «No» en todo → 4+ (`ficha.md` §9) | 🤖 |
| G5 | **Información para la revisión**: usuario y contraseña de C3, las notas de `revision.md` §A, y el nombre, teléfono y correo de contacto | 🤖 notas · 👤 contraseña y contacto |
| G6 | En la versión 1.0, **añadir la suscripción `com.korexf.app.anual` a la versión** (sección «Compras dentro de la app y suscripciones»). La primera suscripción **solo se revisa junto con una versión de la app** | 🤖 |
| G7 | Elegir el build de TestFlight, publicación **manual** después de la aprobación (para revisar todo antes de salir) | 👤 decide |
| G8 | **Enviar a revisión** | 👤 aprieta el botón (es el envío a Apple) |
| G9 | Si hay rechazo: `revision.md` §C | 👥 |

---

### Resumen de lo que hace Fabian en persona

A1–A5 (acuerdos, banca, impuestos) · A6 (si da clave de API) · B3 y B8 (aprueba la política y elige el correo de soporte) · C1 (claves en la cuenta de Apple) · C3 (contraseña de la cuenta de revisión) · D2 (precio y países) · D5/D7 (claves de Apple y RevenueCat) · E1 (aprueba producción) · E2 (tester Sandbox en su iPhone) · G5 (datos de contacto) · G7–G8 (decisión y envío).
