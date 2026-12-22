# Misión: SEO de korexf.com — arreglar y dejar bello
- **ID:** 2026-12-22-seo-korexf
- **Estado:** en-curso
- **Rama:** `mision/seo-korexf` (desde `origin/main` `3fb0f86`)
- **Repo:** CoreX-SF
- **Prohibido:** push, merge, PR y tocar producción. La rama queda local para la auditoría de Mijo.

## Objetivo
Que cada página pública de korexf.com tenga título y descripción con búsquedas reales, un FAQ visible
con su JSON-LD idéntico, Open Graph completo y un sitemap sin `/login`.

## Contexto
Auditoría SEO de Mijo (2026-12-22) sobre korexf.com en vivo. Alcance pedido: (1) títulos y descripciones
propios, (2) FAQ visible en `/` y `/calculadora` + `FAQPage`, `Organization` y `SoftwareApplication`,
(3) Open Graph / Twitter completos con un activo existente, (4) sitemap sin `/login`, (5) canonical,
`lang="es"` y un solo H1. Marca: sin competidores, sin promesas, precio real $100/año + impuestos con
7 días de prueba, español, cifras como estimaciones.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba | Resultado esperado |
|---|----------|-------------------|--------------------|
| 1 | Título y descripción propios por página, con las búsquedas pedidas | `vitest run src/seo` | passed |
| 2 | El título que queda tras correr JavaScript es el mismo del HTML | navegador sobre `dist/`: `document.title` == `<title>` del archivo | iguales en las 6 páginas |
| 3 | El FAQ visible coincide EXACTO con el JSON-LD `FAQPage` en `/` y `/calculadora` | navegador sobre `dist/`: textos del DOM == JSON-LD | iguales |
| 4 | `Organization` + `SoftwareApplication` con la oferta real en la portada | `vitest run src/seo` | passed |
| 5 | Sitemap con las 6 rutas y sin `/login` | `dist/sitemap.xml` | 6 `<loc>`, 0 `/login` |
| 6 | Canonical, OG/Twitter, `lang="es"` y un solo H1 por página | navegador sobre `dist/` | todo presente, H1 = 1 |
| 7 | El FAQ se ve nativo en escritorio y móvil | capturas en `misiones/evidencia/` | revisadas |
| 8 | Puerta compartida | `python scripts/verify.py` | `verify: OK` |

## No tocar
- `robots.txt`, backend, producción.

## Reporte
_(se llena al terminar)_
