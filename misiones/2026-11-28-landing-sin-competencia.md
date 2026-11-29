# Misión 25: quitar lo feo del landing (UFF, "2 meses gratis", "$0 en cada corte")
- **ID:** 2026-11-28-landing-sin-competencia
- **Estado:** en-auditoria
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
| 4 | Ningún competidor por nombre en el texto visible del frontend | `grep -rniE "united first\|\bUFF\b\|money ?max" frontend/src frontend/index.html frontend/public --exclude=*.test.tsx` | sin salida |
| 5 | "2 meses gratis" / "2 months free" no aparece en ningún lado | `grep -rniE "2 meses gratis\|2 months free\|twoMonthsFree" frontend/src --exclude=*.test.tsx` | sin salida |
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
- **Fecha:** 2026-11-28
- **Rama y commit:** `fix/landing-sin-competencia` desde `origin/main` (5428c7d)
  - `e601491` docs(misiones): criterios de aceptación (este archivo + fila de la cola en `en-curso`)
  - `595d4c9` test(landing): 6 tests nuevos en rojo (historia ES/EN, Planes ES/EN, hecho ES/EN); 6 failed | 1 passed
  - `feaaf18` fix(landing): copy ES/EN, comentarios y clave muerta `upgrade.twoMonthsFree`
  - este commit: Reporte y estado `en-auditoria`
- **Evidencia de los criterios de aceptación:**
  1–3. `npx vitest run src/features/landing/KxLanding.test.tsx` → `Tests  7 passed (7)` (en rojo antes del fix: `6 failed | 1 passed`).
  4. `grep -rniE "united first|\bUFF\b|money ?max" frontend/src frontend/index.html frontend/public --exclude=*.test.tsx` → sin salida (exit 1).
  5. `grep -rniE "2 meses gratis|2 months free|twoMonthsFree" frontend/src --exclude=*.test.tsx` → sin salida (exit 1).
  6. `grep -n "sourced\|competitor" frontend/src/features/landing/KxLanding.tsx` → sin salida (exit 1).
  7. Test de María sigue en verde ($13.12 → $2.95). Texto de Planes capturado después del cambio (Playwright, `despues-planes-es`):
     `PLANES Empieza gratis. Conecta tu IA cuando pagues. Un solo pago al año. Cancela cuando quieras. GRATIS $0.00 … KOREX ANUAL $100.00/año + impuestos 7 días gratis, luego $100.00/año + impuestos …`
  8. `misiones/evidencia/25/`: `antes-` y `despues-` × `planes`, `historia`, `hechos` × `es`, `en` (12 PNG). Texto de historia después:
     `NUESTRA HISTORIA KoreX nació de una deuda real. … Sin gurús ni programas de miles de dólares: los trucos que usan los que saben de dinero, a un precio justo.` (EN igual, sin la caja UFF).
  9. `python scripts/verify.py`:
     ```
     verify: backend:pytest OK (36s)
     verify: backend:alembic-heads OK (1s)
     verify: frontend:vitest OK (62s)
     verify: frontend:eslint OK (18s)
     verify: frontend:build OK (24s)
     verify: OK
     ```
  10. `alembic heads` → `a7d4e2c9f1b3 (head)` (uno). Sin migraciones en el diff.
  11. CI del PR: se verifica en el PR (checks `backend` y `frontend`).
- **Checklist de auto-verificación:**
  - [x] Diff → `git diff --stat origin/main...HEAD`: LanguageContext.tsx 1 −, KxLanding.test.tsx +48, KxLanding.tsx 14 ±, este archivo, cola.md +1 (más las capturas de este commit).
  - [x] Fuera de alcance = 0: solo landing, su test, la clave muerta del diccionario y archivos de misión.
  - [x] Migraciones = 1 head (ver 10).
  - [x] Sin `console.log`, secretos ni `any` nuevos → grep del diff sin salida (exit 1).
  - [x] Puerta compartida → `verify: OK` (ver 9).
- **Desviaciones o dudas:**
  1. Borré la clave `upgrade.twoMonthsFree` de `LanguageContext.tsx`: no la usa ningún archivo (grep) y el gate pide que "2 meses gratis" no aparezca en ningún lado.
  2. Los greps de los criterios 4 y 5 excluyen `*.test.tsx`: el test nombra esos textos a propósito para impedir que vuelvan.
  3. El copy cambiado sigue inline (`es ? … : …`) como el resto del landing; no lo migré al diccionario para no partir el archivo en dos fuentes (el resto del copy está fuera de alcance). Pares ES/EN completos.
  4. El comentario de cabecera dice ahora "no comparisons with other programs (decided 2026-11-14)", sin la palabra "competitor" para que el criterio 6 quede limpio.
  5. El error local "No pudimos cargar los planes" era CORS (vite en un puerto distinto de 5173); con vite en 5173 y backend en 8001 (SQLite explícito) Planes carga completa. No toqué nada de eso.
- **Fallos preexistentes:** ninguno.
- **Pendientes de Fabian:** ninguno; revisar las capturas y ordenar el merge tras la auditoría.
