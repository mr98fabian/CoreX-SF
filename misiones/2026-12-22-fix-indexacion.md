# Misión: Arreglo de indexación de korexf.com (Soft 404 + canónica www)
- **ID:** 2026-12-22-fix-indexacion
- **Estado:** en-curso
- **Rama:** `mision/fix-indexacion` (desde `mision/seo-korexf` `79cdb08`)
- **Repo:** CoreX-SF
- **Prohibido:** push, merge, PR y borrar ramas. El merge lo ordena Fabian.

## Objetivo
Que Google deje de clasificar `/eliminar-cuenta` como Soft 404 y que `https://korexf.com` (sin www) sea
el único host, con redirección 301 desde `www`.

## Contexto
Search Console (2026-12-22, `sc-domain:korexf.com`): `/eliminar-cuenta` se rastrea y se puede indexar, pero
sale Soft 404 y la solicitud de indexación fue rechazada. Google eligió `https://www.korexf.com/` como
canónica de la portada, aunque el sitio declara la versión sin www.

## Criterios de aceptación ejecutables
| # | Criterio | Cómo se comprueba | Resultado esperado |
|---|----------|-------------------|--------------------|
| 1 | El HTML crudo de `/eliminar-cuenta` trae su contenido sin ejecutar JS | `curl` sobre el build servido con las rutas de `vercel.json` | 200, title propio, H1 y pasos en el body |
| 2 | Ese contenido no es el de la página de error | `curl` de una ruta inexistente y comparación de los body | 404 y body distinto |
| 3 | El HTML estático y lo que pinta React dicen lo mismo | `vitest run src/seo` | passed |
| 4 | La página conserva su función: pasos y botón a login → zona de peligro | `vitest run src/features/settings/myAccount.test.tsx` | passed |
| 5 | `www` redirige con 301 a la misma ruta sin www | `vitest run src/seo` sobre `vercel.json` | passed |
| 6 | Canonical, sitemap, robots y OG sin `www` | `grep` de `www.korexf.com` en `dist/` | 0 |
| 7 | Sin backend ni migraciones | `git diff --name-only mision/seo-korexf...HEAD` | 0 rutas de `backend/` |
| 8 | Puerta compartida | `python scripts/verify.py` | resultado pegado tal cual |

## No tocar
- Backend, migraciones, producción y la configuración del panel de Vercel.
