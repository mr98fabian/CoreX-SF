# Misión: calculadora gratis de deudas en korexf.com
- **ID:** 2026-12-08-calculadora-publica (misión 37)
- **Estado:** en-auditoria
- **Rama:** feat/calculadora-publica
- **Repo:** CoreX-SF

**Autorización:** Fabian, 2026-12-08 («Prepara la misión de la calculadora»).
**Lanzamiento:** tras el merge del PR #42 (orden de Fabian). Mijo audita;
Fabian aprueba el merge. Rama nueva + PR con CI verde; nunca borrar la
rama tras el merge.

## Objetivo
Página pública `/calculadora` en korexf.com: sin registro, sin tarjeta,
sin pedir correo. La persona mete sus deudas y cuánto puede pagar al mes
y ve en menos de 60 segundos: su fecha libre de deudas, cuánto interés
paga en total y cuánto se ahorra contra pagar solo mínimos. Es el paso de
confianza del embudo (redes → calculadora → prueba KoreX 7 días).

Frase del embudo: «La calculadora te da la fecha. KoreX te lleva día a día.»

## Entradas
- Lista de deudas (1 a 10): nombre, saldo, APR %, pago mínimo (opcional;
  si no lo da, se estima interés + 1% del saldo, piso $25).
- Pago mensual total que puede destinar a deudas.
- Botón «Calcular». Sin cuentas, sin guardar datos personales: todo corre
  en el navegador.

## Matemática (especificación exacta)
Simulación mensual, dos escenarios. Orden de cada mes, sin ambigüedad:
(1) interés = saldo inicial × APR/12, redondeado a centavos;
(2) se calcula el pago; (3) nuevo saldo = saldo inicial + interés − pago.
El pago final nunca supera saldo + interés.

**Mínimo estimado (fórmula emisora, tipo Chase/Amex):** interés del mes
+ 1% del saldo inicial (principal), piso $25. El 1% es sobre el saldo
inicial, NO sobre saldo+interés. Si el usuario escribió su mínimo, se
usa el mayor entre ese y el estimado (así un mínimo escrito por debajo
del interés nunca simula una deuda eterna en silencio).

1. **Solo mínimos:** cada deuda paga su mínimo estimado cada mes
   (recalculado sobre el saldo decreciente).
2. **Avalancha KoreX:** mínimos a todas; el excedente del pago mensual
   total va a la deuda de mayor APR (desempate: menor saldo). Al
   liquidar una, su pago rueda a la siguiente (bola de nieve de pagos,
   orden avalancha).
Salidas: meses hasta libre de deudas en cada escenario, interés total en
cada escenario, ahorro en $ y en meses, fecha libre de deudas, orden de
liquidación con fecha por deuda, gráfica saldo vs tiempo (ambas curvas).

Casos borde: pago total < suma de mínimos → aviso honesto «tu pago no
cubre ni los mínimos: necesitas al menos $X al mes» y sin fecha falsa;
pago ≤ interés total → aviso «con ese pago la deuda no baja: sube el
pago o el interés te gana»; tope de simulación 1.200 meses (si se
alcanza, se reporta «no se liquida con ese pago», nunca una fecha);
APR 0; deuda ya en $0; pago mayor que la deuda total.

**Tests obligatorios (verificados al centavo por Mijo el 2026-12-08,
script `verificacion-matematica.py` junto a esta misión — portar esos
casos a los tests unitarios):**
- $5.000 al 27% APR, solo mínimos → **240 meses, $10.074,33 de
  interés**, primer mínimo $162,50 ($112,50 interés + $50 principal).
- $5.000 al 27% APR, pago fijo $300/mes → **22 meses, $1.337,32**.
- Avalancha dos deudas: A $2.000 al 30% + B $3.000 al 10%, pago total
  $400/mes → **A liquidada en el mes 7, B en el mes 14, interés total
  $439,87** (el excedente ataca A primero).

Corrección registrada: la primera versión de esta misión decía 236
meses / $9.864; ese número salía de calcular el 1% sobre
(saldo + interés). La fórmula emisora (1% del principal) da 240 /
$10.074,33 — es la que manda, porque el primer mínimo debe parecerse
al del estado de cuenta real de la persona.

## Diseño y copy
- Mobile-first, español primero, números que cuadran entre sí.
- Identidad KoreX de la landing (dark-slate + ámbar/dorado); rojo solo
  para la deuda/interés en la gráfica comparativa.
- CTA honesto tras el resultado: «Prueba KoreX 7 días» con precio
  visible ($100/año) y link a Play. Sin cuenta atrás falsa, sin anclas
  falsas, sin pedir correo para ver el resultado (regla de marca).
- Disclaimer educativo visible: «Estimación educativa. No es asesoría
  financiera ni promesa de crédito. Tus fechas reales dependen de tus
  cortes y pagos.»
- SEO: título «Calculadora para salir de deudas», meta descripción,
  tarjeta OG para compartir; botón compartir: link genérico a la
  calculadora (nunca los montos de deuda de la persona en la URL —
  compartir su resultado no debe filtrar sus saldos a quien reciba el
  link ni quedar en historiales).

## Técnica
- Frontend solamente (ruta pública en el frontend actual); sin migración
  de base de datos. Si algo toca backend, verificar `alembic heads` == 1
  antes de proponer merge.
- La matemática vive en un módulo puro con tests unitarios (los casos de
  arriba + borde). Nada de lógica enterrada en el componente.
- Bucle visual obligatorio: screenshots escritorio y móvil con
  Playwright, mirarlos y corregir en pasos pequeños. Evidencia en la
  carpeta de la misión.
- Contador anónimo de cálculos (sin datos personales) para medir el
  embudo: vistas → cálculos → clics a Play.

## Criterios de aceptación (compuerta de Mijo)
1. Los 3 tests matemáticos pasan exactos.
2. Resultado completo en <60 s de uso, legible en móvil 360px.
3. Sin registro ni correo en ningún paso; disclaimer visible.
4. Screenshots mirados por el constructor y por Mijo antes del PR.
5. CI verde; PR listo para la orden de merge de Fabian.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba (test / comando / artefacto) | Resultado esperado |
|---|----------|-----------------------------------------------|--------------------|
| 1 | Solo mínimos $5.000 @ 27%: 240 meses, $10.074,33 interés, primer mínimo $162,50 | `cd frontend && npx vitest run src/features/calculadora/engine.test.ts -t "minimos 5000"` | passed, al centavo |
| 2 | Pago fijo $300 sobre $5.000 @ 27%: 22 meses, $1.337,32 | `npx vitest run src/features/calculadora/engine.test.ts -t "fijo 300"` | passed |
| 3 | Avalancha A $2.000@30% + B $3.000@10%, $400/mes: A mes 7, B mes 14, $439,87 | `npx vitest run src/features/calculadora/engine.test.ts -t "avalancha"` | passed |
| 4 | Bordes: pago < mínimos, pago ≤ interés, tope 1.200 meses, APR 0, deuda $0, pago > deuda, mínimo escrito < estimado | mismos tests, grupo `bordes` | passed; nunca devuelve fecha falsa |
| 5 | `/calculadora` pública: sin registro/correo, disclaimer visible, CTA con $100/año y link a Play | screenshots Playwright escritorio + 360px en `misiones/evidencia/2026-12-08-calculadora/` | se ve resultado completo, disclaimer y CTA |
| 6 | Legible en móvil 360px, identidad kx (dark-slate + ámbar, rojo solo deuda/interés en gráfica) | mismas capturas, hoja de contacto revisada | sin desbordes ni texto cortado |
| 7 | ES y EN a la par (i18n-par): toda clave usada existe en ambos idiomas | captura en EN + grep de claves `calc.` en `LanguageContext.tsx` | cero claves faltantes |
| 8 | SEO: título «Calculadora para salir de deudas», meta descripción y OG; compartir = link genérico sin montos | `curl` / view-source + código del botón compartir | title/meta presentes; URL compartida sin datos |
| 9 | Contador anónimo del embudo (view / calculate / cta_play) sin datos personales | test backend `pytest tests/test_public_metrics.py` + código del POST | 204, solo evento + timestamp en log |
| 10 | Matemática en módulo puro, no en el componente | `engine.ts` sin imports de React; el componente solo llama a `simulate()` | revisión de diff |
| 11 | Puerta compartida en verde | `python scripts/verify.py` | `verify: OK` (exit 0) |
| 12 | Sin migraciones: un solo head | `cd backend && python -m alembic heads` | exactamente 1 `(head)` |

## No tocar
- Motor financiero de la app (`velocity_engine.py`, `core_engine/`): la calculadora es un módulo puro aparte en el frontend.
- Nada de cuentas, correo ni almacenamiento de montos del usuario.

## Reporte (lo llena Claude al ejecutar)
- **Fecha:** 2026-12-08
- **Rama y commit:** `feat/calculadora-publica`, HEAD `b04300b`

### Commits de la misión
| Hash | Qué hace |
|---|---|
| `6dd7dde` | docs: criterios de aceptación ejecutables; misión y cola en `en-curso` |
| `c134c0a` | test: 12 tests Vitest del motor, en rojo (fallaban porque `engine.ts` no existía) |
| `010b827` | feat: motor puro `engine.ts` — simulación en centavos exactos con BigInt |
| `8663530` | feat: página `/calculadora` (ES/EN, gráfica, CTA honesto, disclaimer, SEO) + ruta lazy en `App.tsx` |
| `61553c7` | feat: contador anónimo `/api/public/calc-metric` + `tests/test_public_metrics.py` |
| `b04300b` | docs: evidencia visual (8 capturas + hoja de contacto + `captura.mjs`) |

### Evidencia de los criterios de aceptación
| # | Criterio | Evidencia |
|---|---|---|
| 1 | Mínimos $5.000@27% → 240 meses, $10.074,33, primer mínimo $162,50 | `npx vitest run src/features/calculadora/engine.test.ts` → `Test Files 1 passed · Tests 12 passed`; aserciones al centavo: `months === 240`, `totalInterestCents === 1007433n→1007433`, `minimumsFirstPaymentCents === 16250` |
| 2 | Fijo $300 → 22 meses, $1.337,32 | mismo run: `months === 22`, `totalInterestCents === 133732` ✓ |
| 3 | Avalancha A@30%+B@10%, $400 → A mes 7, B mes 14, $439,87 | mismo run: `payoffOrder` = [A mes 7, B mes 14], `totalInterestCents === 43987` ✓. Visible también en `mobile360-es-resultado.png` (Deuda 1 julio 2027, Deuda 2 febrero 2028, ahorro $439,87) |
| 4 | Bordes sin fecha falsa | mismo run, grupo `bordes` (8 tests): below_minimums con `requiredCents`, not_reducing, tope 1.200 → `liquidated:false` sin fecha, APR 0, sin deudas, pago>deuda, mínimo escrito < y > estimado ✓ |
| 5 | Pública sin registro, disclaimer, CTA $100/año + Play | `misiones/evidencia/2026-12-08-calculadora/` — 8 PNG + `hoja-de-contacto.png`. Ningún campo de correo; disclaimer exacto visible; CTA «Prueba KoreX 7 días» con «$100 al año en Google Play» (lee `ANNUAL_PRICE`/`TRIAL_DAYS` de `lib/pricing.ts`) |
| 6 | Legible 360px, identidad kx, rojo solo en gráfica | `mobile360-*-{form,resultado}.png`: sin desbordes; tokens kx (dark-slate + ámbar); `--kx-debt` solo en la curva de mínimos |
| 7 | ES y EN a la par | Capturas `*-en-*.png`. **Desviación:** no hay claves `calc.` en `LanguageContext` — las páginas públicas usan ternarios inline `es ? … : …` (patrón de `KxLanding.tsx`); imposible usar una clave sin definir |
| 8 | SEO + compartir sin montos | Hook `useCalculatorMeta` pone title «Calculadora para salir de deudas — KoreX», meta description y OG/twitter en mount (restaura en unmount). Botón compartir usa `SHARE_URL` fija `https://korexf.com/calculadora` — ningún monto viaja en la URL |
| 9 | Contador anónimo | `pytest tests/test_public_metrics.py` → `3 passed`. 204 sin cuerpo; 422 para evento desconocido; caplog demuestra que al log solo llega `calc_metric event=<nombre>` |
| 10 | Módulo puro | `engine.ts` sin ningún import de React (solo tipos propios); `CalculadoraPage.tsx` llama `simulate()` y pinta |
| 11 | Puerta compartida | `python scripts/verify.py` → pytest OK (73s) · alembic-heads OK · vitest OK · eslint OK · build OK · `verify: OK` |
| 12 | Un solo head | incluido en verify (`backend:alembic-heads OK`); sin migraciones nuevas en el diff |

### Checklist de auto-verificación
- `git diff --stat origin/main...HEAD` (sin evidencia): 9 archivos, +1.053 — todos dentro del alcance (calculadora, ruta, contador, misión/cola).
- «No tocar» respetado: `velocity_engine.py` y `core_engine/` intactos.
- Sin migraciones; `backend/.env` y secretos intactos; grep `console.log` / `: any` en `features/calculadora/` → 0.
- Temporales limpiados (`qa/tmp-*.mjs` borrados, preview :4173 apagado).

### Desviaciones o dudas
1. **La misión decía «frontend solamente», pero el contador del embudo necesita un receptor** → endpoint mínimo `/api/public/calc-metric` sin DB ni migración: valida evento, rate limit 60/5min por IP, incrementa contador en memoria y escribe una línea de log; el embudo se mide en los logs de Railway. Alternativa descartada: tabla nueva (contradecía «sin migración»).
2. **i18n por ternarios inline, no claves** (criterio 7): es el patrón existente de todas las páginas públicas; meterlas en `LanguageContext` las cargaría en el bundle de la app.
3. **OG en SPA**: el hook muta las meta en cliente; un scraper sin JS (WhatsApp/Telegram) verá el OG global de `index.html`. OG por ruta exige prerender/edge — fuera del alcance; se anota por si Fabian lo quiere después.
4. **Fecha mostrada** ancla al día 15 del mes resultante (evita bailes de timezone, regla de fechas del proyecto); el copy ya dice que es estimación.
5. Warnings de deprecación `on_event` en pytest: preexistentes en `main`, no tocados.
