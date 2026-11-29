# Misión 34: Cierre de la cola + M15 (decisión de riesgos) + inventario de Railway
- **ID:** 2026-11-29-cierre-cola-m15
- **Estado:** en-curso
- **Rama:** chore/cierre-cola-m15 (desde `origin/main` = `d583622`)
- **Repo:** CoreX-SF
- **Modo:** solo documentación (cero cambios de código de la app)

## Objetivo
Dejar la cola fiel a `main` (re-verificar las filas que cerró el PR #37 y decidir la fila 9) y cerrar
la M15 con la decisión de Fabian del 2026-11-27: qué hallazgos se arreglan antes del lanzamiento y
cuáles se aceptan como riesgo hasta enero, verificando en el código lo que ya se dio por arreglado.

## Contexto
- Decisión de Fabian (2026-11-27, en el chat, no estaba en el repo):
  - **Arreglar antes del lanzamiento:** H-02, H-04, H-05, H-06, H-07, H-08, H-12, H-13.
  - **Aceptar como riesgo hasta enero:** H-03, H-09, H-10, H-11, H-14.
- H-02/H-05/H-06 → M21 (merge `9cb8c50`). H-04/H-12 → M23 (merge `5428c7d`).
- H-07, H-08 y H-13 se confirman en panel (Supabase / Railway).
- Misión 6 (Apple IAP) sigue bloqueada: no se toca.
- Si una verificación demuestra que algo NO está arreglado, se reporta; no se arregla aquí.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba | Resultado esperado |
|---|----------|-------------------|--------------------|
| 1 | Las filas 24, 26, 29, 30, 31, 32 y 33 apuntan a merges que están en `main` | `git merge-base --is-ancestor <hash> origin/main` para 96616e4, 202c970, 4486894, 4ce4724, e7115d6, 0b1b4c9, 3790651 | exit 0 en los 7 |
| 2 | Fila 9 decidida con evidencia del repo | `misiones/2026-11-22-prueba-pagos-stripe.md` contiene `cs_test_a0Oj5…` pagado 2026-11-23, `sub_1Uf7be…` en prueba hasta el 30 nov y cancelada, webhooks 200; merges `43c1e06` (PR #11) y `4486894` (M29, copy FTC) en `main` | fila 9 `completada` citando esa evidencia |
| 3 | H-02 arreglado en código | `backend/rate_limit.py` (clave = usuario o IP real con proxies de confianza), `main.py` dependencia global `enforce_default_limit`; `pytest tests/test_rate_limit_keys.py` | código presente; tests passed |
| 4 | H-05 arreglado en código | `backend/requirements.txt` | pyjwt ≥ 2.15, python-multipart ≥ 0.0.31, starlette ≥ 1.3.1 |
| 5 | H-06 arreglado en código | `vercel.json` headers; `pytest tests/test_vercel_headers.py` | CSP con `frame-ancestors 'none'` + `X-Frame-Options: DENY`; tests passed |
| 6 | H-04 arreglado en código | `frontend/package.json` + `package-lock.json` | `@capacitor/android` y `core` ≥ 8.3.5 |
| 7 | H-12 arreglado en código | `AndroidManifest.xml`, `app/build.gradle` | `allowBackup="false"`, `minifyEnabled true` |
| 8 | H-07, H-08, H-13 documentados para panel | ruta exacta del panel + qué comprobar + estado visible desde el repo | anotado en la M15 y en el Reporte, sin valores de secretos |
| 9 | H-03, H-09, H-10, H-11, H-14 registrados como riesgo aceptado | anotación en `misiones/2026-11-25-auditoria-seguridad.md` | fecha 2026-11-27 y revisión en enero 2027 |
| 10 | Inventario de Railway por nombre, o comando exacto si no hay acceso | `railway whoami` / `railway variables --json` (solo claves) | lista de nombres vs esperados, o comandos en el Reporte |
| 11 | Puerta compartida en verde | `python scripts/verify.py --force` | `verify: OK` (exit 0) |
| 12 | Sin secretos ni archivos fuera de `misiones/` | `git diff --name-only origin/main...HEAD` + grep de secretos | solo `misiones/`; grep vacío |

## No tocar
- Código de la app. Misión 6. AAB 1.0.10, humo C7, precio de Play, corrida de la sonda M32.
- Las corridas QA sin commitear del checkout principal.

## Reporte (lo llena Claude al ejecutar)
