# Misión: Arreglo de indexación de korexf.com (Soft 404 + canónica www)
- **ID:** 2026-12-22-fix-indexacion
- **Estado:** en-auditoria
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

## Reporte
- **Fecha:** 2026-12-22
- **Rama:** `mision/fix-indexacion`, local, sin push, merge ni PR. Worktree: `../KoreX-indexacion`.
- **Base:** `mision/seo-korexf` `79cdb08`, que ya está fusionada en `origin/main` (PR #58, `cd7e459`).
- **Commits:** `8d33cda` criterios · `6dba972` contenido de `/eliminar-cuenta` · `50da4c5` 301 y tests · el último, este reporte.

### Diagnóstico del Soft 404
Medido en producción y en local:
- `/eliminar-cuenta` responde 200 con title y canonical propios, así que no es un problema de status.
- El `<body>` llega vacío (`<div id="root"></div>`), igual que el de la página 404. El mecanismo SEO de la
  misión 38 solo escribe el `<head>`.
- Tras ejecutar JavaScript aparecían solo unas 70 palabras y ningún enlace: el único control era un botón.

**Causa probable:** Google recibe un cuerpo vacío y, al renderizar, una página muy pobre. Google no dice
por qué clasifica una URL como Soft 404; solo lo confirmará la prueba en vivo tras el deploy.
Las demás páginas públicas también tienen el body vacío. No están marcadas, y quedaron fuera de alcance.

### Diagnóstico del www
La premisa de la misión no se cumple hoy: `www` no sirve contenido, ya redirige a la misma ruta sin www.
El problema es que lo hace con **307 (temporal)**, que no le pide a Google cambiar de canónica:
```
https://www.korexf.com/eliminar-cuenta -> HTTP/1.1 307 Temporary Redirect
Location: https://korexf.com/eliminar-cuenta
Server: Vercel
```
Además, `www.korexf.com` **no aparece como dominio** en `corex-web` ni en los otros 5 proyectos de la cuenta
de Vercel (consulta de solo lectura). Ese 307 no sale del código. Mientras siga así, lo esperable es que la
regla nueva de `vercel.json` **no llegue a ejecutarse**. Ver «Pendientes».

### Cambios
- `frontend/src/seo/deleteAccount.ts` (nuevo): texto ES/EN de la página en una sola fuente, y su HTML estático.
- `frontend/src/seo/pages.ts`: campo opcional `body`, que el build escribe dentro de `#root`. Si `index.html`
  pierde su `#root` vacío, el build falla. Descripción más concreta; el title no cambia.
- `DeleteAccountInfoPage.tsx`: lee esa fuente. Mismos pasos y mismo botón; suma cómo se confirma, qué se borra,
  la suscripción, qué hacer si no puedes entrar y enlaces a privacidad e inicio.
- `LanguageContext.tsx`: salen las 8 claves `deleteInfo.*`, que ahora viven en la fuente única.
- `vercel.json`: 301 de `www.korexf.com/*` a `https://korexf.com/*`.
- El texto nuevo se contrastó con `backend/routers/account.py` (confirmación, borrado y reversión si falla).

### Evidencia por criterio
1 y 2. `curl` sobre `dist/`, con un servidor local que aplica los rewrites, redirects y la 404 de `vercel.json`:
```
200 /eliminar-cuenta   <title>Eliminar tu cuenta — KoreX             204 palabras en el body
200 /eliminar-cuenta/  <title>Eliminar tu cuenta — KoreX             204
404 /noexiste          <title>Página no encontrada — KoreX           0
```
3. Test de texto idéntico (está en `myAccount.test.tsx`, no en `src/seo`): passed. Y en Chrome sobre el build:
```
React montado: True | título igual: True | texto igual: True | palabras: 204 | H1: 1 | canonical: https://korexf.com/eliminar-cuenta
```
   Captura sin JS y con JS: `misiones/evidencia/fix-indexacion/hoja-sin-js-y-con-js.png`.
4. `myAccount.test.tsx`: passed, incluidos los dos tests del botón.
5. Test de `src/seo`: passed. Servidor local con `Host: www.korexf.com`: `301 https://korexf.com/eliminar-cuenta`.
   Es una simulación de la regla, no Vercel.
6. `www.korexf.com` en `dist/`: 0 archivos. Sitemap: 6 `<loc>`, todos `https://korexf.com/`.
7. 0 rutas de `backend/`; sin migraciones.
8. **La puerta NO da verde completo.** Se corrieron los mismos checks de `scripts/verify.py`, en paralelo y no
   con el comando único:

| Check | Resultado |
|---|---|
| backend:pytest | FALLA: `test_rtdn_lifecycle_renew_cancel_expire_revoke` |
| backend:alembic-heads | OK, 1 head |
| frontend:vitest | 612 passed, 1 failed (hash CSP) |
| frontend:eslint | OK |
| frontend:build | OK |

### Fallos preexistentes
- `test_rtdn_lifecycle…`: intermitente. Aislado falla 1 de 5 veces en la rama base y 2 de 5 en esta; el backend
  es idéntico. No está en `verify-known-failures.txt` y no se añadió.
- Hash CSP de `seo.test.ts`: ya listado. Es por los saltos CRLF de Windows; con LF el hash calculado es
  `Q0CXdI5a…x3CI=`, el mismo de `vercel.json`.

### Checklist
- Diff: 9 archivos hasta `50da4c5`, más este reporte y la captura. Fuera de alcance: 0.
- Búsqueda de `console.log`, `any` y secretos en el diff: vacía.

### Desviaciones
1. El archivo de la misión no existía en el repo; se creó este.
2. No se hizo push ni PR, aunque `INSTRUCCIONES.md` lo pide: la misión lo prohíbe.
3. El primer build de esta rama no tenía las variables de Supabase y React no montaba. La comprobación con JS
   se repitió con valores ficticios; la evidencia de arriba es la de ese segundo build.

### Pendientes
1. **Fabian, panel de Vercel → `corex-web` → Domains:** añadir `www.korexf.com` con redirección **301** a
   `korexf.com`. Sin esto, lo esperable es que siga el 307.
2. Tras el deploy: `curl -I https://www.korexf.com/calculadora` debe dar 301, y
   `curl -s https://korexf.com/eliminar-cuenta` debe traer el `<h1>`.
3. Mijo: prueba en vivo de `/eliminar-cuenta`, pedir la indexación y enviar el sitemap si falta.
