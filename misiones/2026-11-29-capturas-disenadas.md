# Misión: capturas diseñadas para Play Store
- **ID:** 2026-11-29-capturas-disenadas
- **Estado:** en-curso
- **Rama:** feat/capturas-disenadas
- **Repo:** CoreX-SF

## Objetivo
Convertir las 7 capturas reales de la misión 27 (1080×1920, demo «María») en 7 PNG diseñadas de
1080×1920 para la ficha de Play Store, con la marca «Cobre a la vista», sin inventar pantallas ni cifras.

## Contexto
- Base: `misiones/evidencia/27/*.png` de la rama `chore/capturas-tienda-1-0-9` (copiadas tal cual a
  `scripts/capturas-tienda/base/`). No se regeneran.
- No existe la skill `aso-screenshots`: se aplican las reglas del brief (3 primeras pesan más, una idea
  por captura, beneficio primero, texto corto, contraste fuerte, titular ≤ 20 % del alto) y la skill
  `brand-design-system` con los tokens vigentes de `frontend/src/styles/kx.css` (pizarra `#020617`,
  ámbar `#F59E0B`/`#FBBF24`, tinta hueso `#F5F2EC`, Fraunces para titulares, como en la app).
- Correspondencia titular → captura base (las 7 se usan una vez; el isotipo solo aparece en la de
  apertura, que es la propia captura `01-apertura`):

| # | Titular | Base |
|---|---------|------|
| 1 | Debes ≈ $18,400. Y un plan para salir. | `02-inicio.png` |
| 2 | Hoy sabes exactamente qué pagar: $795. | `07-mision-del-dia.png` |
| 3 | Cada corte, en su fecha. Sin sorpresas. | `03-calendario.png` |
| 4 | Ataca la deuda cara primero. Sin pensar. | `04-plan.png` |
| 5 | Todas tus deudas en una sola vista. | `05-cuentas.png` |
| 6 | Tus suscripciones, bajo control. | `06-suscripciones.png` (vacía: punto de partida) |
| 7 | Hoy: $795. Mañana: más cerca de $0. | `01-apertura.png` (isotipo) |

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba (test / comando / artefacto) | Resultado esperado |
|---|----------|-----------------------------------------------|--------------------|
| 1 | Las cifras de los titulares salen de las capturas de María | hoja de contacto de la M27: «Debes ≈ $18,400» en `02-inicio`, «Tu ataque de hoy $795.00» en `07-mision-del-dia` | ambas visibles; si no, se para |
| 2 | Las bases son las PNG de la M27 sin regenerar | `git hash-object scripts/capturas-tienda/base/*.png` vs `git ls-tree origin/chore/capturas-tienda-1-0-9 misiones/evidencia/27/` | hashes idénticos |
| 3 | 7 PNG de 1080×1920 generadas por script | `node scripts/capturas-tienda/componer.mjs` | log: 7 líneas `ok NN 1080x1920` |
| 4 | Titular ≤ 20 % del alto (≤ 384 px) | el mismo log mide el bloque del titular en cada imagen | `titular <= 384` en las 7 |
| 5 | Cifras etiquetadas como ejemplo/estimación (FTC) | el log comprueba que cada imagen lleva el rótulo «Ejemplo con datos ficticios · cifras estimadas» | presente en las 7 |
| 6 | Diseño revisable | una sola hoja de contacto `scripts/capturas-tienda/salida/hoja-de-contacto.png` | se ven las 7 en orden |
| 7 | Puerta compartida en verde | `python scripts/verify.py` | `verify: OK` (exit 0) |
| 8 | Migraciones | sin migraciones | diff sin `backend/alembic` |

## No tocar
- Código de la app. Play Console (no se sube nada).

## Reporte (lo llena Claude al ejecutar)
