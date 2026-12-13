# Ficha de App Store: KoreX (iOS)

Preparada el 2026-12-12 por orden de Fabian. **Nada de esto se ha enviado a Apple.**
Cada campo va en un bloque de código para copiarlo y pegarlo tal cual en App Store Connect.
Los conteos de caracteres los saca `appstore/contar.py`, no se contaron a mano (ver el reporte).

- **Localización principal propuesta:** Español (México): es el español latino neutro que App Store ofrece para EE. UU. y Latinoamérica.
- **Disponibilidad propuesta:** Estados Unidos (igual que Play). Precio: USD 99.99 al año (lo cobra Apple).
- **Bundle ID:** `com.korexf.app` · **SKU sugerido:** `korex-ios-001`
- **Producto de suscripción:** `com.korexf.app.anual` (está fijado en el código, `frontend/src/lib/appleBilling/index.ts` y `backend/routers/apple_iap.py`)

---

## 1. Nombre (máx. 30)

```
KoreX: Plan para tus deudas
```

Por qué: la marca va primero y después lo que hace la app, sin prometer resultados. «Sal de deudas» suena a promesa (lista roja FTC: «eliminate your debt»), por eso no se usa.

## 2. Subtítulo (máx. 30)

```
Qué pagar hoy, con tus números
```

Alternativa con el mismo largo: `Tu plan diario contra la deuda`

Por qué: resume la función principal (la misión del día, «Hoy · tu único pendiente») y el principio de la marca: todo sale de los números del propio usuario.

## 3. Texto promocional (máx. 170, se puede cambiar sin pasar por revisión)

```
Anota tus deudas, tus fechas de corte y tu ingreso. KoreX te dice qué pagar hoy y estima tu fecha para quedar en $0. Plan gratis o KoreX Anual con 7 días de prueba.
```

## 4. Descripción (máx. 4000)

```
KoreX es una herramienta para planear el pago de tus deudas. Tú anotas tus tarjetas y préstamos, tus fechas de corte, tus pagos mínimos y tu ingreso. KoreX hace las cuentas y te dice cada día qué hacer.

Tu banco te cobra intereses todos los días. KoreX te muestra cuánto y te da un plan para que cada pago cuente.

QUÉ HACE KOREX

• Hoy, tu único pendiente: una sola acción del día (por ejemplo, el pago mínimo que vence antes del corte) con el monto y la fecha.
• Tu fecha estimada sin deudas: calculada con tus saldos, tus tasas y tu ritmo de pago actual. Se recalcula cuando cambian tus datos.
• Calendario de deuda: tus cortes y fechas de pago día por día y cómo baja tu saldo mes a mes.
• Plan de ataque: el orden en que conviene pagar tus deudas (método avalancha: primero la de interés más alto) y cuánto te cobra cada una al día.
• Cuentas: tus deudas y cuentas en una sola vista, con tu crédito disponible y tu utilización estimada.
• Juez de compras: antes de comprar algo, ve cuánto retrasa tu plan.
• Reloj de dinero: cuánto ganas, cuánto gastas y cuánto te sobra por día, semana, mes y año.
• Suscripciones: los cargos que se repiten cada mes, en un mismo lugar.

TUS DATOS

• Tus números los ingresas tú. KoreX no te pide la contraseña de tu banco ni se conecta a él.
• No vendemos tus datos ni usamos publicidad.
• Puedes eliminar tu cuenta y todos tus datos desde la app (Ajustes > Mi cuenta).
• Entra con Apple, con Google o con tu correo. Antes de crear cuenta puedes probar la demo con datos de ejemplo.

PLANES

• Gratis: hasta 2 deudas y el calendario de deuda mes a mes.
• KoreX Anual: deudas ilimitadas, todas las funciones y conexión con tu propia IA para que te acompañe con tus números.

SUSCRIPCIÓN KOREX ANUAL

• Precio: USD 99.99 al año, con renovación automática. El precio en tu moneda aparece en la app antes de confirmar.
• Prueba gratis de 7 días para cuentas elegibles. Si no cancelas antes de que termine, se cobra el primer año.
• El pago se carga a tu cuenta de Apple al confirmar la compra.
• La suscripción se renueva automáticamente salvo que la canceles al menos 24 horas antes de que termine el periodo actual. La renovación se cobra dentro de las 24 horas previas al final del periodo.
• Puedes gestionarla o cancelarla en Ajustes > [tu nombre] > Suscripciones en tu iPhone. «Restaurar compras» está en la pantalla de Planes.

IMPORTANTE

KoreX es software de educación y planificación financiera. No es asesoría financiera, legal ni fiscal. No es un servicio de reparación de crédito, de liquidación de deudas ni de manejo de deudas, y no hace pagos por ti: tú decides y ejecutas tus pagos. Todas las cifras son estimaciones basadas en la información que ingresas; tus resultados dependen de tu ingreso, tus gastos y tus pagos.

Términos de uso: https://korexf.com/terms
Política de privacidad: https://korexf.com/privacy
```

Reglas de marca que respeta (comprobadas a mano en el texto):
- Sin reseñas, calificaciones, cantidad de usuarios ni testimonios.
- Sin competidores; el enemigo es el banco.
- Sin la lista roja (garantizado, eliminar tu deuda, puntaje de crédito, asesor, sin riesgo). Toda cifra se llama estimación.
- La IA se nombra «tu propia IA», sin nombrar ningún asistente.
- No dice «push» ni «notificaciones»: en iOS el registro de push está apagado (`frontend/src/lib/push.ts`: `isAndroidApp()`; el plugin `AppSettings` solo existe en Android).
- No menciona Plaid ni conexión bancaria: Plaid está apagado en código (`backend/routers/transactions.py:176`, `PLAID_IN_APP_ENABLED = False`).
- Cada función nombrada existe en la app (capturas en `capturas/`). Lo de «Gratis: hasta 2 deudas» y «Deudas ilimitadas / Tu IA conectada / Todo ilimitado» copia la pantalla de Planes.

> ⚠️ **Antes de pegar:** «Restaurar compras está en la pantalla de Planes» y «el precio aparece en la app» solo serán ciertos cuando RevenueCat devuelva el producto. Hoy la tarjeta dice «El plan aún no está disponible en App Store» (ver `revision.md`, riesgo R2).

## 5. Palabras clave (máx. 100, separadas por coma, sin espacios)

```
tarjeta,credito,intereses,avalancha,velocity banking,presupuesto,prestamo,calendario,corte,finanzas
```

Reglas: no repite «KoreX» ni las palabras que ya están en el nombre y el subtítulo («plan», «deudas», «pagar», «hoy»), porque App Store ya las indexa. Sin nombres de competidores ni de bancos. «bola de nieve» quedó fuera: la app no ofrece ese método (solo avalancha). «velocity banking» está porque es el nombre del método en los términos de uso y en la app («Velocity Banking engine»).

## 6. Categorías

| | Propuesta | Por qué |
|---|---|---|
| **Principal** | **Finanzas** | Es lo que hace: deudas, intereses, cortes y pagos. Ahí la buscan. Apple revisa con más cuidado las apps de Finanzas, pero KoreX no presta dinero, no mueve fondos ni conecta bancos: entra sin licencias (ver `revision.md`, riesgo 5.1.1(ix)). |
| **Secundaria** | **Productividad** | La app es un pendiente diario y un calendario: «Hoy, tu único pendiente», cortes en su fecha. Encaja mejor que Educación: en Educación esperan cursos o lecciones, y KoreX es una herramienta. |

Alternativa: Educación como secundaria refuerza la defensa legal («herramienta educativa»), pero se pierde la intención de búsqueda de pendientes y calendario. Mi recomendación es Productividad.

## 7. URLs

| Campo | Valor | Estado |
|---|---|---|
| URL de marketing | `https://korexf.com` | existe |
| URL de soporte (obligatoria) | `https://korexf.com` → **falta una página o sección de contacto** | ⚠️ Apple exige que la URL de soporte tenga una forma real de contactar. Hoy korexf.com no tiene correo ni formulario visible (no hay ningún `@korexf.com` en `frontend/src`, y la política de privacidad dice «contáctanos por los canales de soporte del Servicio»). Hay que crear `https://korexf.com/soporte` con un correo de soporte (por ejemplo `soporte@korexf.com`, el que Fabian decida) **antes de enviar**. Cuando exista, esa es la URL a pegar. |
| Política de privacidad (obligatoria) | `https://korexf.com/privacy` | existe (ruta `/privacy` en `frontend/src/App.tsx:79`), **pero no está al día**: ver `privacidad.md` §5 |
| Términos de uso (EULA) | `https://korexf.com/terms` | existe (`/terms`). Va en la descripción y como «Acuerdo de licencia» personalizado, o se usa el EULA estándar de Apple **y además** el enlace en la descripción |

## 8. Copyright

```
2026 Kontrolly Consulting LLC
```

(Apple añade el «©». Es el nombre legal que usan los términos de uso: `frontend/src/features/legal/termsCopy.ts:16`. Debe coincidir con el nombre de la entidad que verifica Apple; si el D-U-N-S dice otro, se usa ese.)

## 9. Otros campos de la ficha

| Campo | Propuesta |
|---|---|
| Clasificación por edad | Responder «No» a todo el cuestionario → 4+. La app no tiene contenido para adultos, ni apuestas, ni chat abierto. (El ranking semanal es opcional, con alias, y no tiene mensajes.) |
| ¿Contenido generado por usuarios? | No (el alias del ranking es opcional y no hay mensajes entre usuarios) |
| Compras dentro de la app | 1 suscripción con renovación automática: `com.korexf.app.anual` |
| Información de contacto para la revisión | Nombre, teléfono y correo de Fabian (lo llena Fabian en persona) |
| Versión | 1.0 (build 1), según `MARKETING_VERSION` y `CURRENT_PROJECT_VERSION` en `project.pbxproj` |
| Novedades de esta versión | No aplica en la 1.0 |
