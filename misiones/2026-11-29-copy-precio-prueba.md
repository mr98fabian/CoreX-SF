# Misión 29: Copy de precio y prueba antes del lanzamiento (FTC)
- **ID:** 2026-11-29-copy-precio-prueba
- **Estado:** en-auditoria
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
- **Fecha:** 2026-11-29
- **Rama y commits:** `fix/copy-precio-prueba-ftc` desde `origin/main` @ `e0e818a`. Sin merge.
  - `1e16515` criterios de aceptación (este archivo, fila 29 de la cola en `en-curso`).
  - `da3f686` fix: la prueba de Play se dice en días; fuera `billing.trialMonth`; fuera el widget de referidos; tests.
  - `04b10b9` capturas antes/después.
  - (este commit) Reporte y estado `en-auditoria`.

### Inventario de superficies (paso 1)
Búsqueda en `frontend/src` (sin tests), `backend` (sin venv/tests) y Play Console de `TRIAL_DAYS`,
`taxNote`, `ANNUAL_PRICE`, `.annual`, `$100`, `mes gratis`, `month free`, `free month`, `P1M`, `/año`, `/yr`.

| # | Dónde | Texto exacto (antes) | Ruta | Quedó así | Por qué |
|---|-------|----------------------|------|-----------|---------|
| 1 | `components/kx/PlanCards.tsx:43-44` | `$100.00` + `/año + impuestos` · `/yr + tax` | Web | Igual | Ya cumplía (M23): `taxNote` pegado al precio |
| 2 | `components/kx/PlanCards.tsx:48` | «7 días gratis, luego $100.00/año + impuestos» · «7-day free trial, then $100.00/yr + tax» | Web | Igual | Ya cumplía; días desde `TRIAL_DAYS` |
| 3 | `components/kx/PlanCards.tsx:66` | «Cancela durante los 7 días gratis y no se cobra nada. Precios en USD.» · EN «Cancel during the 7-day free trial…» | Web | Igual | Ya cumplía |
| 4 | `components/kx/PlanCards.tsx:43,46` con `store` | `store.price` / `store.trialLine` (lo que da Play) | Play | Precio intacto; la línea de prueba ahora es «7 días gratis, luego <precio Play>/año» | Ver #9 |
| 5 | `components/UpgradeModal.tsx:102,106,126` | `$100.00/año + impuestos`, «7 días gratis, luego $100.00/año + impuestos», pie «Cancela durante los 7 días gratis…» | Web | Igual | Ya cumplía |
| 6 | `components/UpgradeModal.tsx:102,105` con `onPlay` | `play.priceText` / `play.trialLine` | Play | Ver #9 | — |
| 7 | `features/landing/KxLanding.tsx:73` | «100 dólares al año + impuestos» · «100 dollars a year + tax»; «Empiezas gratis, con 7 días…» | Web | Igual | Ya cumplía; el resto del copy es de la M25 |
| 8 | `features/landing/KxLanding.tsx:192`, `features/settings/PlansPage.tsx`, `SettingsPage.tsx` | Embeben `PlanCards` | Web/Play | Cubiertas por #1–#4 | — |
| 9 | `hooks/usePlayBilling.ts:22,33` + `contexts/LanguageContext.tsx:948` | Si Play reporta `P1M` → `billing.trialMonth` = «1 mes gratis» / «1 month free»; `P{n}M` → «{n·30} días gratis»; comentario «1 mes gratis, luego MX$1,799.00/año» | Play | `playTrialText`: `P{n}D` → «{n} días gratis» / «{n} days free», `P{n}W` → `{7n}` días; cualquier periodo en meses → sin línea nuestra. Clave `billing.trialMonth` borrada | Play Console tiene la oferta `prueba-7-dias` = 7 días (P7D, criterio 3): la app ya mostraba «7 días gratis», pero la rama «1 mes» era una promesa lista para salir con un cambio de panel. Un mes no tiene número exacto de días (28–31): aproximarlo a 30 sería inexacto, así que la hoja de compra de Play (que siempre lo dice) es la única fuente en ese caso |
| 10 | `lib/playBilling/index.ts:31` | Comentario `("P1M", "P30D")` | — | `("P7D" for the prueba-7-dias offer)` | Documentar lo real |
| 11 | `components/ReferralProgram.tsx:36,83-84,105,147` (en Ajustes › Suscripción) | Toast «Comparte con amigos para ganar un mes gratis»; «Invita amigos y gana 1 mes gratis por cada registro»; paso 3 «1 mes gratis»; «0 referidos · 0 meses ganados» (EN «earn a free month», «1 free month per signup», «1 free month») | Web y app | **Retirado** (componente borrado y quitado de `SettingsPage.tsx`) | El backend no tiene recompensa de referidos (criterio 5: ni endpoint ni tabla; `?ref=` no se lee en ningún sitio). Era una promesa sin entrega: FTC § 5. Queda como pendiente de producto (ver Pendientes) |
| 12 | `contexts/LanguageContext.tsx:949-951` | `billing.trialDays` «{n} días gratis» / «{n} days free»; `billing.then` «luego {price}/año»; `billing.footer` «Cancela durante el periodo gratis desde Google Play…» | Play | Igual | Correctos; el precio de Play ya incluye/gestiona impuestos (M23: no se califica) |
| 13 | `contexts/LanguageContext.tsx:781` `sub.year` «/año» | — | — | Igual | Clave sin uso con precio |
| 14 | `features/settings/OwnerCodesPanel.tsx:75` | «Meses gratis» / «Free months» | Panel del dueño | Igual (excepción explícita en el test) | Es la unidad de un código promocional que crea el dueño a mano y el backend sí concede; no es la prueba ni una promesa pública |
| 15 | `features/actionplan/PlanAxis.tsx`, `features/attack/AttackPage.tsx` | Comentarios «the free month» / «debt-free month» | — | Igual | El mes en que se acaba la deuda, no una oferta |
| 16 | `features/legal/termsCopy.ts:77,169` | «ONE HUNDRED U.S. DOLLARS ($100.00)» | — | Igual | Tope de responsabilidad de los Términos, no precio |
| 17 | `backend/routers/subscriptions.py:49-51,108-109` | `TRIAL_DAYS = 7` → `trial_period_days` de Stripe | Stripe | Igual | Ya en 7 días |
| 18 | Play Console › `korex_annual` › plan `annual` › oferta `prueba-7-dias` | Fase «Prueba gratuita»: **7 días**; precio EE. UU. **USD 99.99** («Sin IVA») | Play | Sin tocar | Ver Pendientes de panel |

### Evidencia de los criterios de aceptación
1. **Sin «mes gratis».** `npx vitest run src/lib/priceTax.test.tsx` →
   `✓ Trial copy = 7 days (Misión 29) > no visible source promises a free month`. El barrido sobre
   `origin/main` encontraba 3 archivos (`LanguageContext.tsx` 1, `ReferralProgram.tsx` 5,
   `usePlayBilling.ts` 1). Grep del gate (`grep -rniE "1 mes gratis|un mes gratis|month free|free month"`,
   sin tests) → solo `PlanAxis.tsx:3,42` y `AttackPage.tsx:5,10` («debt-free month», comentarios) y
   `OwnerCodesPanel.tsx:75` («Free months», unidad de los códigos del dueño, `backend/routers/admin.py:31`). Ninguna es la prueba.
2. **Play en días.** `✓ … > Play offer P7D reads "7 días gratis" / "7 days free"` y
   `✓ … > a month-long Play period is never rendered by us (no "1 mes" line)`.
   `playBilling.test.tsx` pasa con el fixture cambiado de `P30D` a `P7D` (lo real).
3. **Oferta real de Play (lectura de Play Console, 2026-11-29, sin cambios):** `korex_annual` → plan
   básico `annual` («Anual, renovación automática», activo, 175 países) → oferta `prueba-7-dias`
   (activa) → fase «Prueba gratuita» = **7 días**.
4. **Precio web + impuestos.** Los 6 casos `✓ Web price + tax (es|en) > plan cards / upgrade modal /
   landing` y `✓ Google Play route stays untouched`. Grep del gate sobre cada precio web
   (`formatMoney(p|paid.annual)` / `${ANNUAL_PRICE}`): `PlanCards.tsx:43` (+`taxNote` en :44),
   `:48`, `UpgradeModal.tsx:102`, `:106`, `KxLanding.tsx:73` → todos con `taxNote`.
5. **Referidos.** `grep -rliE "referral|referido" backend --include=*.py` (sin venv/tests) → vacío; y
   el `?ref=` del enlace no se lee en ningún punto del frontend ni del backend. Widget retirado.
6. **Pantalla viva** (demo local «Probar demo», backend 8001 con `sqlite:///./korex.db`, vite de la worktree):
   - Antes: `misiones/evidencia/29/antes-ajustes-referidos-1-mes-gratis.jpg` (Ajustes › Suscripción:
     «Invita amigos y gana 1 mes gratis por cada registro», paso «1 mes gratis»). Los planes salen
     «No pudimos cargar» solo porque ese vite corría en 5180, fuera del CORS local (5173/5174); el después corre en 5174.
   - Después ES: `despues-ajustes-sin-referidos-7-dias.jpg`; DOM de la tarjeta: «KoreX Anual$100.00/año
     + impuestos7 días gratis, luego $100.00/año + impuestos…»; pie «Cancela durante los 7 días gratis
     y no se cobra nada. Precios en USD.»; `innerText` sin «Referidos» ni «mes gratis».
   - Después EN: `despues-ajustes-en-100-yr-tax.jpg`; DOM: «KoreX Annual$100.00/yr + tax7-day free trial,
     then $100.00/yr + tax…» · «Cancel during the 7-day free trial and nothing is charged. Prices in USD.»
   - La línea de Play no se puede pintar en web (necesita el plugin nativo); la cubre el criterio 2.
7. **Puerta compartida:** `python scripts/verify.py --force` →
   ```
   verify: backend:pytest OK (33s)
   verify: backend:alembic-heads OK (1s)
   verify: frontend:vitest OK (61s)
   verify: frontend:eslint OK (12s)
   verify: frontend:build OK (19s)
   verify: OK
   ```
8. **Un head:** `alembic heads` → `a7d4e2c9f1b3 (head)`. Sin migraciones en el diff.

### Checklist de auto-verificación
- [x] Diff → `git diff --stat origin/main...HEAD`: `13 files changed, 91 insertions(+), 169 deletions(-)` (más este Reporte).
- [x] Fuera de alcance = 0 → archivos: `ReferralProgram.tsx` (borrado), `SettingsPage.tsx` (quitar el
      widget), `LanguageContext.tsx` (1 clave), `usePlayBilling.ts`, `playBilling/index.ts` (comentario),
      tests (`priceTax`, `playBilling`, `upgradeSavings`: quitar el mock del componente borrado),
      `misiones/…`. Todo dentro de «copy de precio y prueba».
- [x] Migraciones: ninguna; 1 head.
- [x] Sin `console.log`, secretos ni `any` nuevos → grep del checklist sobre el diff: vacío.
- [x] Puerta compartida → `verify: OK`.

### Desviaciones y decisiones
1. **Periodos de Play en meses no se pintan.** La misión pide «7 días» en la oferta de Play; Play hoy
   reporta P7D, así que ya sale «7 días gratis». Para un periodo en meses no hay número de días exacto
   y escribir «7 días» sería falso: se deja sin línea nuestra (la hoja de compra de Play lo dice) y se
   trata como discrepancia de panel.
2. **Referidos retirado, no reescrito.** Sin backend no hay recompensa que anunciar con ningún texto.
3. **Sin test en rojo separado:** el barrido nuevo cae en rojo sobre `origin/main` (3 archivos, criterio 1),
   y va en el mismo commit que el fix porque el test importa `playTrialText`, que nace con él.
4. Nada cambiado en Stripe, Play ni el precio.

### Pendientes (Fabian / panel, sin tocar desde código)
1. **Precio de Play ≠ precio web:** Play Console `korex_annual` › `annual` › EE. UU. = **USD 99.99**
   («Sin IVA»); Stripe/web = **USD 100.00 + impuestos**. Para que lo mostrado coincida entre canales:
   o poner Play EE. UU. en USD 100.00, o aceptar la diferencia de 1 centavo (cada canal muestra su
   propio precio, así que no hay texto falso dentro de cada uno). Decisión de Fabian.
2. **Programa de referidos:** si se quiere, es una feature nueva (backend que lea `?ref=`, conceda y
   registre la recompensa) y un copy que diga exactamente lo que concede. Hoy no existe.
