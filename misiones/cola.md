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
| 3 | Kit IA: neutralizar la marca en `lib/aiKit.ts` | completada | Fusionada en main (PR #6, merge `36adbde`); rama `chore/kit-ia-neutro`; archivo `misiones/2026-11-22-kit-ia-neutro.md` |
| 4 | Correos de notificación (canal email del motor de avisos) | completada | Fusionada en main (PR #7, merge `baffb64`); rama `feat/correos-notificacion`; archivo `misiones/2026-11-23-correos-notificacion.md` |
| 5 | Calendario que se actualiza solo (serie diaria real del motor) | completada | Fusionada en main (PR #8, merge `6a885d4`); rama `feat/calendario-serie-diaria`; archivo `misiones/2026-11-23-calendario-serie-diaria.md` |
| 6 | Apple IAP (pagos iOS) | bloqueada | Espera inscripción Apple Developer + Mac |
| 7 | Command-center rápido + caché stale-while-revalidate | completada | Fusionada en main (PR #9, merge `0a163d0`); rama `perf/command-center-cache`; archivo `misiones/2026-11-22-command-center-cache.md` |
| 8 | Integración de Stripe Managed Payments (checkout web) | completada | Deuda de la misión 1: la compra web falla (Lemon rechazado); archivo `misiones/2026-11-22-integracion-stripe.md` |
| 9 | Prueba de pagos demo de Stripe (teléfono virtual) | en-curso | Prueba de punta a punta de la misión 8 en modo test; archivo `misiones/2026-11-22-prueba-pagos-stripe.md` |
| 10 | CI en GitHub con bloqueo real de merge | completada | Fusionada en main (PR #3, merge `da1c6b3`); rama `chore/ci-bloqueo`; archivo `misiones/2026-11-22-ci-bloqueo.md` |
| 11 | Verificación en origen (aceptación antes del código + hook que bloquea) | completada | Fusionada en main (PR #5, merge `2da3256`); rama `chore/verificacion-origen`; archivo `misiones/2026-11-22-verificacion-origen.md` |
| 12 | Fase 2: equipo de agentes QA (Probador, Revisor UX, Regresión) | completada | Fusionada en main (PR #12, merge `868eae6`); rama `chore/equipo-qa`; archivo `misiones/2026-11-24-equipo-qa.md` |
| 14 | Auditoría total de números (que todo concuerde) | completada | Fusionada en main (PR #13, merge `ac910cb`); rama `docs/auditoria-numeros`; archivo `misiones/2026-11-24-auditoria-numeros.md`; D1–D4 corregidos en la misión 17 |
| 13 | Verificación en producción del SMTP propio de Supabase Auth (Resend) | completada | Fusionada en main (PR #23, merge `22517c9`); rama `verificacion/mision-13-smtp`; archivo `misiones/2026-11-25-smtp-supabase.md`; H-1 resuelto en la misión 22 |
| 17 | Fuente única de números (corrección de la Misión 14, D1–D4) | completada | Fusionada en main (PR #14, merge `b607c69`); rama `feat/fuente-unica-numeros`; archivo `misiones/2026-11-24-fuente-unica-numeros.md`; Sonda de concordancia de Mijo contra producción: sigue aparte |
| 16 | Fix: HTTP 500 intermitente en el primer acceso de cuentas nuevas (carrera en get-or-create) | completada | Fusionada en main (PR #15, merge `65ab9de`); rama `fix/carrera-primer-acceso`; archivo `misiones/2026-11-25-carrera-primer-acceso.md` |
| 18 | Rediseño «Cobre a la vista» — A: Cimientos (tokens, línea, iconos, barra, apertura) | completada | Fusionada en main (PR #17, merge `24905ea`); rama `feat/rediseno-cimientos`; archivo `misiones/2026-11-25-rediseno-cimientos.md` |
| 15 | Auditoría de seguridad pre-lanzamiento (modo AUDITOR) | completada | Fusionada en main (PR #19, merge `c1b99d9`); rama `audit/seguridad-prelanzamiento`; archivo `misiones/2026-11-25-auditoria-seguridad.md`; 6 medias y 7 bajas siguen pendientes de decisión de Fabian; inventario de Railway pendiente de `railway login` |
| 20 | **Fix seguridad (H-01): apagar Plaid sin auth en producción** | completada | Fusionada en main (PR #20, merge `a110ae9`); rama `fix/plaid-sin-auth`; archivo `misiones/2026-11-25-plaid-sin-auth.md` |
| 19 | Rediseño «Cobre a la vista» — B: Composición (5 pantallas, ceremonia de $0, login, estados) | completada | Fusionada en main (PR #18, merge `661f47a`); rama `feat/rediseno-composicion`; archivo `misiones/2026-11-25-rediseno-composicion.md`; pendientes de Fabian aparte: prueba del papá y prueba de identidad |
| 21 | Endurecimiento pre-lanzamiento (H-02, H-05, H-06) | completada | Fusionada en main (PR #21, merge `9cb8c50`); rama `fix/endurecimiento-pre-lanzamiento`; archivo `misiones/2026-11-27-endurecimiento-pre-lanzamiento.md`; verificación de headers de korexf.com en producción: sigue aparte |
| 22 | Pantalla de nueva contraseña tras el enlace de reset (H-1 de la M13) | completada | Fusionada en main (PR #24, merge `95d256a`); rama `feat/reset-password`; archivo `misiones/2026-11-28-pantalla-nueva-contrasena.md`; Redirect URLs de Supabase sin tocar |
| 23 | Build 1.0.9: H-04 (Capacitor) + H-12 (APK) y prueba en teléfono físico | completada | Fusionada en main (PR #25, merge `5428c7d`); rama `release/1.0.9`; archivo `misiones/2026-11-28-build-1-0-9.md`; push verificado en la misión 24; AAB 1.0.9 en Pruebas internas desde 2026-11-28; smoke test en emulador API 36.1 |
| 24 | Cierre de la prueba de push (FIREBASE_SERVICE_ACCOUNT_JSON + token en 1.0.9) | completada | Fusionada en main (PR #29, merge `96616e4`); Rama `verificacion/push-1-0-9`; archivo `misiones/2026-11-28-cierre-push.md`; sin cambios de código; gate cumplido (token + push de prueba); la variable ya estaba en Railway, el false venía de la demo; bug AuthContext.tsx:72 reportado |
| 25 | Landing sin competencia: fuera UFF, "2 meses gratis" y "$0 en cada corte" absoluto | completada | Rama `fix/landing-sin-competencia`; archivo `misiones/2026-11-28-landing-sin-competencia.md`; regla sin competidores (decisión de Fabian, 2026-11-14) |
| 29 | Copy de precio y prueba antes del lanzamiento (FTC) | completada | Fusionada en main (PR #28, merge `4486894`); Rama `fix/copy-precio-prueba-ftc`; archivo `misiones/2026-11-29-copy-precio-prueba.md`; decisión de Fabian (2026-11-29): arreglar el copy antes del lanzamiento; pendiente de Fabian: Play EE. UU. USD 99.99 vs web USD 100.00 + impuestos (panel) |
| 26 | Fix: login colgado tras salir de la demo (AuthContext) | completada | Fusionada en main (PR #31, merge `202c970`); Rama `fix/auth-demo-listen`; archivo `misiones/2026-11-28-authcontext-demo.md`; hallazgo de la M24; pendiente de Fabian: humo C7 con cuenta real en el emulador |
| 30 | Registro «roto» en producción: sonda QA 0/8 desde el 26 nov | completada | Fusionada en main (PR #33, merge `4ce4724`); Rama `fix/sonda-qa-registro`; archivo `misiones/2026-11-29-registro-roto-qa.md`; causa: la sonda esperaba «¡Cuenta creada!» (copy de la M19), el registro funcionaba; corrida verde `2026-11-29_1146` 8/8; 21 cuentas QA huérfanas borradas (2026-11-29, orden de Fabian) |
| 31 | Capturas diseñadas para Play Store («Cobre a la vista») | completada | Fusionada en main (PR #34, merge `e7115d6`); Rama `feat/capturas-disenadas`; archivo `misiones/2026-11-29-capturas-disenadas.md`; base: capturas de la M27 (demo María); 7 PNG en `scripts/capturas-tienda/salida/`; pendiente de Fabian: subirlas a Play |
| 32 | data-testid estables para la sonda QA (8 flujos) | completada | Fusionada en main (PR #35, merge `0b1b4c9`); Rama `feat/data-testid-sonda`; archivo `misiones/2026-11-29-data-testid-sonda.md`; quita la causa de la M30 (sonda atada al copy); 8/8 estricto contra la preview (`corridas/2026-11-29_1218`); pendiente de Fabian: 8/8 estricto en korexf.com tras el deploy |
| 33 | Build 1.0.10 (versionCode 11): M25, M26, M29 y M32 | completada | Fusionada en main (PR #36, merge `3790651`); Rama `release/1.0.10`; archivo `misiones/2026-11-29-build-1-0-10.md`; AAB `korex-1.0.10-vc11.aab` (SHA-256 `66ed0bad…40fe5`) en `~/.korex-keys/builds`, firmado con la llave de subida de la 1.0.9; pendiente de Fabian: subirlo a Play |
## Fase 2 — Equipo de agentes QA (SOLO con la app al 100%)
Probador (Playwright, flujos reales tras cada deploy + smoke test diario), Revisor UX
(reseña priorizada) y Regresión (flujos críticos tras cada merge). Los hallazgos entran
a esta cola como misiones. Orden de Fabian (2026-11-22): primero la app al 100%.
## Reglas de la cola
- Una misión a la vez por repo, salvo que Fabian diga lo contrario.
- Toda misión terminada queda `en-auditoria` hasta que Mijo la revise.
