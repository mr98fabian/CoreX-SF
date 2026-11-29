# Misión 29: Copy de precio y prueba antes del lanzamiento (FTC)
- **ID:** 2026-11-29-copy-precio-prueba
- **Estado:** en-curso
- **Rama:** fix/copy-precio-prueba-ftc
- **Repo:** CoreX-SF

## Objetivo
Lo que se muestra = lo que se cobra = lo que dura la prueba. Todo precio web lleva «+ impuestos»
(Stripe cobra $100 + impuesto: factura de prueba de la M9 = $106.60) y toda mención a la prueba dice
7 días, en ES y EN, en la web y en la oferta de Play.

## Contexto
- Decisión de Fabian (2026-11-29): arreglar el copy antes del lanzamiento.
- `TRIAL_DAYS = 7` en `frontend/src/lib/pricing.ts` y en `backend/routers/subscriptions.py` (Stripe).
- Pistas de Mijo: `billing.trialMonth` («1 mes gratis» / «1 month free») usada por
  `usePlayBilling.ts` cuando Play reporta P1M; `ReferralProgram.tsx` promete «1 mes gratis».
- Fuera de alcance: cambiar precio, prueba o productos de Play/Stripe; resto del copy del landing
  (M25); subir nada a Play Console.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba (test / comando / artefacto) | Resultado esperado |
|---|----------|-----------------------------------------------|--------------------|
| 1 | Ninguna fuente visible promete un mes gratis (prueba ni referidos) | `priceTax.test.tsx` › «no visible source promises a free month» (barre todo `src/**/*.{ts,tsx}` sin tests) + `grep -rniE "1 mes gratis\|un mes gratis\|month free\|free month" frontend/src --include=*.ts --include=*.tsx \| grep -v "\.test\."` | passed; grep sin coincidencias de oferta |
| 2 | La oferta de Play se dice en días: P7D → «7 días gratis» / «7 days free»; un periodo en meses no pinta línea nuestra | `priceTax.test.tsx` › «Play offer P7D…» y «a month-long Play period…» | passed |
| 3 | La oferta real de Play es de 7 días | Lectura de Play Console (`korex_annual` › plan `annual` › oferta `prueba-7-dias`, fase «Prueba gratuita») | «7 días» |
| 4 | Todo precio web del plan lleva «+ impuestos» / «+ tax» (tarjetas, modal, landing) | `priceTax.test.tsx` › «Web price + tax» (ES y EN) | passed |
| 5 | La recompensa de referidos no se promete si el backend no la da | `grep -rniE "referr" backend --include=*.py` (sin venv/tests) + el widget fuera de Ajustes | sin endpoint de referidos → widget retirado |
| 6 | Superficies vivas: Ajustes › Suscripción en ES/EN | Capturas en `misiones/evidencia/29/` (demo local, backend 8001) + texto del DOM | sin referidos; «7 días gratis, luego $100.00/año + impuestos» · «7-day free trial, then $100.00/yr + tax» |
| 7 | Puerta compartida en verde | `python scripts/verify.py` | `verify: OK` (exit 0) |
| 8 | Sin migraciones: un solo head | `alembic heads` (lo corre verify) | exactamente 1 `(head)` |

## Pasos
1. Auditar todas las superficies con precio o prueba (tabla en el Reporte).
2. Corregir copy y tests; retirar lo que promete algo que no existe.
3. Capturas antes/después; verify; Reporte; PR.

## No tocar
- Precio, prueba y productos de Stripe/Play; copy del landing fuera de precio/prueba (M25).

## Reporte (lo llena Claude al ejecutar)
