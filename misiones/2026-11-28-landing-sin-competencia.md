# Misión 25: quitar lo feo del landing (UFF, "2 meses gratis", "$0 en cada corte")
- **ID:** 2026-11-28-landing-sin-competencia
- **Estado:** en-curso
- **Rama:** fix/landing-sin-competencia
- **Repo:** CoreX-SF

## Objetivo
El landing deja de compararse con competidores y deja de afirmar cosas falsas o absolutas:
fuera la comparación con United First Financial, fuera "2 meses gratis" (no hay plan mensual)
y "$0 en cada corte" pasa a ser una meta, no una promesa.

## Contexto
- Regla de fondo (decisión de Fabian, 2026-11-14): el marketing de KoreX NO se compara con UFF ni
  con ningún competidor ("nosotros somos nosotros") y no lleva cifras inventadas.
- `frontend/src/lib/pricing.ts`: "Sold only as an annual plan" → "equivale a 2 meses gratis" es falso.
- Regla D2 del motor: el corte a $0 solo se hace si el efectivo proyectado lo cubre.
- Archivo principal: `frontend/src/features/landing/KxLanding.tsx` (+ `KxLanding.test.tsx`).

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba (test / comando / artefacto) | Resultado esperado |
|---|----------|-----------------------------------------------|--------------------|
| 1 | "Nuestra historia" sin comparación: solo titular + párrafo "Sin gurús…" | `npx vitest run src/features/landing/KxLanding.test.tsx` (test `Nuestra historia sin competidores`) | passed; la sección no contiene "United First", "$3,500" ni "2019" |
| 2 | Planes: "Un solo pago al año. Cancela cuando quieras." (EN "One payment a year. Cancel anytime.") | mismo archivo de test, en ES y EN | passed |
| 3 | Hecho: "Apunta a $0 en cada corte" + descripción con la condición del efectivo (ES/EN) | mismo archivo de test, en ES y EN | passed |
| 4 | Ningún competidor por nombre en el texto visible del frontend | `grep -rniE "united first\|\bUFF\b\|money ?max" frontend/src frontend/index.html frontend/public` | sin salida |
| 5 | "2 meses gratis" / "2 months free" no aparece en ningún lado | `grep -rniE "2 meses gratis\|2 months free\|twoMonthsFree" frontend/src` | sin salida |
| 6 | Comentarios sin "sourced comparison" / "competitor comparison" | `grep -n "sourced\|competitor" frontend/src/features/landing/KxLanding.tsx` | sin salida |
| 7 | Precio ($100/año, 7 días gratis) sigue visible en Planes; números de María intactos | test existente de María + captura `misiones/evidencia/25/` | passed; se ve en la captura |
| 8 | "Nuestra historia" y Planes se ven completas, antes y después | `misiones/evidencia/25/antes-*.png`, `despues-*.png` (ES y EN) | se ven las dos secciones completas |
| 9 | Puerta compartida en verde | `python scripts/verify.py` | `verify: OK` (exit 0) |
| 10 | Sin migraciones: un solo head | `cd backend && python -m alembic heads` | exactamente 1 `(head)` |
| 11 | CI del PR en verde | checks `backend` y `frontend` del PR | success |

## Pasos
1. Criterios (este commit). 2. Tests en rojo. 3. Copy ES/EN + comentarios + clave muerta. 4. Reporte.

## No tocar
- Precio, planes, el resto del copy, el error local "No pudimos cargar los planes".
- Números de María (fijados en `backend/tests/test_demo_persona.py`).

## Reporte (lo llena Claude al ejecutar)
_pendiente_
