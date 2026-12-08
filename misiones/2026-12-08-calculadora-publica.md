# Misión: calculadora gratis de deudas en korexf.com
- **ID:** 2026-12-08-calculadora-publica (misión 37)
- **Estado:** en-curso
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
- **Fecha:**
- **Rama y commit:**
- **Evidencia de los criterios de aceptación:**
- **Checklist de auto-verificación:**
- **Desviaciones o dudas:**
