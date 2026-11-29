# Cola de misiones — Oficina de Mijo
Estados: `pendiente` → `en-curso` → `en-auditoria` → `completada` (solo Mijo marca
completada, tras auditar y con orden de Fabian). Claude ejecuta; Mijo audita; Fabian
aprueba merges.
## CoreX-SF (la app)
| # | Misión | Estado | Nota |
|---|--------|--------|------|
| 0 | Limpieza completa y optimización de rendimiento | completada | PRIORIDAD ALTA: app lenta en producción; archivo `misiones/2026-11-22-limpieza-optimizacion.md` |
| 1 | Textos legales: Lemon Squeezy → Stripe Managed Payments (ES/EN) | completada | Prompt de Mijo ya escrito (mision-legal-stripe-mor) |
| 2 | Push: plantillas en inglés según idioma del dispositivo | completada | Hoy el copy de push es solo ES; archivo `misiones/2026-11-22-push-plantillas-en.md` |
| 2b | Push: pulido visual de notificaciones (Android) | completada | Pedido de Fabian: elegantes y profesionales; misma rama `feat/push-en-y-pulido`; archivo `misiones/2026-11-22-push-pulido-visual.md` |
| 3 | Kit IA: neutralizar la marca en `lib/aiKit.ts` | en-auditoria | Rama `chore/kit-ia-neutro`; archivo `misiones/2026-11-22-kit-ia-neutro.md` |
| 4 | Correos de notificación (canal email del motor de avisos) | en-auditoria | Rama `feat/correos-notificacion`; archivo `misiones/2026-11-23-correos-notificacion.md` |
| 5 | Calendario que se actualiza solo (serie diaria real del motor) | en-auditoria | Rama `feat/calendario-serie-diaria`; archivo `misiones/2026-11-23-calendario-serie-diaria.md` |
| 6 | Apple IAP (pagos iOS) | bloqueada | Espera inscripción Apple Developer + Mac |
| 7 | Command-center rápido + caché stale-while-revalidate | en-auditoria | Rama `perf/command-center-cache`; archivo `misiones/2026-11-22-command-center-cache.md` |
| 8 | Integración de Stripe Managed Payments (checkout web) | completada | Deuda de la misión 1: la compra web falla (Lemon rechazado); archivo `misiones/2026-11-22-integracion-stripe.md` |
| 9 | Prueba de pagos demo de Stripe (teléfono virtual) | en-curso | Prueba de punta a punta de la misión 8 en modo test; archivo `misiones/2026-11-22-prueba-pagos-stripe.md` |
| 10 | CI en GitHub con bloqueo real de merge | en-auditoria | Rama `chore/ci-bloqueo`; archivo `misiones/2026-11-22-ci-bloqueo.md` |
| 11 | Verificación en origen (aceptación antes del código + hook que bloquea) | en-auditoria | Rama `chore/verificacion-origen`; archivo `misiones/2026-11-22-verificacion-origen.md` |
| 12 | Fase 2: equipo de agentes QA (Probador, Revisor UX, Regresión) | en-auditoria | Rama `chore/equipo-qa`; archivo `misiones/2026-11-24-equipo-qa.md` |
| 14 | Auditoría total de números (que todo concuerde) | en-auditoria | Rama `docs/auditoria-numeros`; archivo `misiones/2026-11-24-auditoria-numeros.md`; espera aprobación de Fabian (D1-D4) antes de la corrección de Opus |
| 13 | Verificación en producción del SMTP propio de Supabase Auth (Resend) | en-auditoria | Solo verificación; rama `verificacion/mision-13-smtp`; archivo `misiones/2026-11-25-smtp-supabase.md`; origen: hallazgo del Probador M12 (rate limit del correo integrado); 4/4 criterios en verde, rate limit 100/h; hallazgo H-1: falta la pantalla de nueva contraseña (propuesta de misión) |
| 17 | Fuente única de números (corrección de la Misión 14, D1–D4) | en-auditoria | Rama `feat/fuente-unica-numeros`; archivo `misiones/2026-11-24-fuente-unica-numeros.md`; Mijo corre la sonda de concordancia contra producción tras el despliegue |
| 16 | Fix: HTTP 500 intermitente en el primer acceso de cuentas nuevas (carrera en get-or-create) | en-auditoria | Rama `fix/carrera-primer-acceso`; archivo `misiones/2026-11-25-carrera-primer-acceso.md`; hallazgo QA canario-1004; el Probador QA confirma en su siguiente corrida |
| 18 | Rediseño «Cobre a la vista» — A: Cimientos (tokens, línea, iconos, barra, apertura) | en-auditoria | Rama `feat/rediseno-cimientos`; archivo `misiones/2026-11-25-rediseno-cimientos.md`; fuente: `misiones/2026-11-25-direccion-de-arte.md`; criterio 8 (fotogramas ≤ 32 ms) aceptado por Fabian como herencia de main (2026-11-25) |
| 15 | Auditoría de seguridad pre-lanzamiento (modo AUDITOR) | en-auditoria | Rama `audit/seguridad-prelanzamiento`; archivo `misiones/2026-11-25-auditoria-seguridad.md`; resultado: 0 críticos, 1 alto (→ misión 20), 6 medias y 7 bajas pendientes de decisión de Fabian; inventario de Railway pendiente de `railway login` |
| 20 | **Fix seguridad (H-01): apagar Plaid sin auth en producción** | en-auditoria | PRIORIDAD: por delante de cualquier feature; rama `fix/plaid-sin-auth`; archivo `misiones/2026-11-25-plaid-sin-auth.md`; nace de la misión 15 |
| 19 | Rediseño «Cobre a la vista» — B: Composición (5 pantallas, ceremonia de $0, login, estados) | en-auditoria | Rama `feat/rediseno-composicion`; archivo `misiones/2026-11-25-rediseno-composicion.md`; pendientes de Fabian: prueba del papá y prueba de identidad; avance de Cuentas = fracción pagada (decidido 2026-11-25) |
| 21 | Endurecimiento pre-lanzamiento (H-02, H-05, H-06) | en-auditoria | Rama `fix/endurecimiento-pre-lanzamiento`; archivo `misiones/2026-11-27-endurecimiento-pre-lanzamiento.md`; Mijo verifica los headers de korexf.com en producción tras el deploy |
| 22 | Pantalla de nueva contraseña tras el enlace de reset (H-1 de la M13) | en-auditoria | Rama `feat/reset-password`; archivo `misiones/2026-11-28-pantalla-nueva-contrasena.md`; Redirect URLs de Supabase sin tocar |
| 23 | Build 1.0.9: H-04 (Capacitor) + H-12 (APK) y prueba en teléfono físico | en-auditoria | Rama `release/1.0.9`; archivo `misiones/2026-11-28-build-1-0-9.md`; versión ya en main (1.0.9/vc10); AAB/APK fuera del repo; smoke test en emulador (API 36.1); push sin verificar: producción con `/api/push/config` = enabled:false; subida a Play pendiente (falta cuenta de servicio) |
| 24 | Cierre de la prueba de push (FIREBASE_SERVICE_ACCOUNT_JSON + token en 1.0.9) | en-auditoria | Rama `verificacion/push-1-0-9`; archivo `misiones/2026-11-28-cierre-push.md`; sin cambios de código; gate cumplido (token + push de prueba); la variable ya estaba en Railway, el false venía de la demo; bug AuthContext.tsx:72 reportado |
| 25 | Landing sin competencia: fuera UFF, "2 meses gratis" y "$0 en cada corte" absoluto | completada | Rama `fix/landing-sin-competencia`; archivo `misiones/2026-11-28-landing-sin-competencia.md`; regla sin competidores (decisión de Fabian, 2026-11-14) |
| 29 | Copy de precio y prueba antes del lanzamiento (FTC) | en-auditoria | Rama `fix/copy-precio-prueba-ftc`; archivo `misiones/2026-11-29-copy-precio-prueba.md`; decisión de Fabian (2026-11-29): arreglar el copy antes del lanzamiento; pendiente de Fabian: Play EE. UU. USD 99.99 vs web USD 100.00 + impuestos (panel) |
| 26 | Fix: login colgado tras salir de la demo (AuthContext) | en-auditoria | Rama `fix/auth-demo-listen`; archivo `misiones/2026-11-28-authcontext-demo.md`; hallazgo de la M24; pendiente de Fabian: humo C7 con cuenta real en el emulador |
## Fase 2 — Equipo de agentes QA (SOLO con la app al 100%)
Probador (Playwright, flujos reales tras cada deploy + smoke test diario), Revisor UX
(reseña priorizada) y Regresión (flujos críticos tras cada merge). Los hallazgos entran
a esta cola como misiones. Orden de Fabian (2026-11-22): primero la app al 100%.
## Reglas de la cola
- Una misión a la vez por repo, salvo que Fabian diga lo contrario.
- Toda misión terminada queda `en-auditoria` hasta que Mijo la revise.
