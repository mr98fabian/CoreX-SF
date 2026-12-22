# Misión: SEO de korexf.com — arreglar y dejar bello
- **ID:** 2026-12-22-seo-korexf
- **Estado:** en-auditoria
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
- **Fecha:** 2026-12-22
- **Rama:** `mision/seo-korexf`, local, sin push, merge ni PR. Worktree: `../KoreX-seo`.
- **Commits:** `f4090fb` criterios · `2933f2a` código y tests · `116e3cc` descripción de Términos · el último, este reporte.

### Hallazgo principal
El HTML de producción ya traía un título con «salir de deudas». Al correr JavaScript, `usePageTitle` lo
cambiaba por «KoreX | Tu deuda, pintada en el tiempo», que es el que vio la auditoría y el que puede leer
Google al renderizar. Ahora el HTML del build y React leen la misma fuente, `frontend/src/seo/pages.ts`,
y un test falla si se separan.

### Títulos (antes = tras JavaScript · después)
| Página | Antes | Después |
|---|---|---|
| `/` | KoreX \| Tu deuda, pintada en el tiempo (HTML: KoreX — Plan para salir de deudas, día a día) | KoreX — Plan para salir de deudas con velocity banking |
| `/calculadora` | KoreX \| Calculadora para salir de deudas | Calculadora para salir de deudas: velocity banking en español \| KoreX |
| `/planes` | KoreX \| Tu deuda, pintada en el tiempo (HTML: Planes y precio — KoreX) | Planes y precio de KoreX, la app para salir de deudas |
| `/terms` | KoreX \| Términos del Servicio | Términos de servicio — KoreX |
| `/privacy` | KoreX \| Política de Privacidad | Política de privacidad — KoreX |
| `/eliminar-cuenta` | KoreX \| Eliminar tu cuenta de KoreX | Eliminar tu cuenta — KoreX |

### Meta descripciones
| Página | Antes | Después |
|---|---|---|
| `/` | KoreX ordena tus deudas en un calendario y te dice qué pagar hoy para salir antes, con la estrategia velocity banking. Calculadora gratis, sin registro. Las cifras son estimaciones. | Tu deuda, pintada en el tiempo: KoreX la ordena en un calendario y te dice qué pagar hoy para salir de deudas. Calculadora gratis, cifras estimadas. |
| `/calculadora` | Mete tus deudas y cuánto puedes pagar al mes: en menos de un minuto ves tu fecha estimada libre de deudas y cuánto ahorrarías frente a pagar solo mínimos. Gratis, sin registro. | Escribe tus deudas y cuánto puedes pagar al mes. Ves tu fecha estimada libre de deudas y el interés frente a pagar solo mínimos. Gratis, sin registro. |
| `/planes` | Empieza gratis. El plan anual de KoreX cuesta $100 USD al año (+ impuestos en la web) e incluye conectar tu IA. Cancela cuando quieras. | Empieza gratis. KoreX Anual cuesta $100 USD al año + impuestos, con 7 días de prueba, deudas ilimitadas y tu IA conectada. Cancela cuando quieras. |
| `/terms` | Términos de servicio de KoreX. | Las reglas de uso de KoreX: qué hace la herramienta, por qué no es asesoría financiera, tus responsabilidades y cómo se cancela una cuenta. |
| `/privacy` | Cómo KoreX trata y protege tus datos. | Qué datos guarda KoreX, para qué los usa, cómo los protege y cómo puedes pedir que se borren. |
| `/eliminar-cuenta` | Cómo pedir que KoreX borre tu cuenta y tus datos. | Sin cambio (ya era propia). |

### JSON-LD
- `/`: `Organization` y `SoftwareApplication` ya existían. La oferta anual suma ahora los 7 días de prueba,
  el periodo de un año y que el impuesto va aparte. Se añade `FAQPage`.
- `/calculadora`: `FAQPage`, nuevo.
- FAQ de 6 preguntas en una sola fuente (`seo/faq.ts`) para la sección visible y el JSON-LD.

### Open Graph, sitemap e higiene
- **og:image:** ya había tarjetas propias de 1200×630 en `frontend/public/og/`; se usan esas. Sin pendientes.
- **Sitemap:** 6 rutas, sin `/login`. `lastmod` es la fecha del build (2026-12-22 en esta comprobación).
- Canonical, `lang="es"` y H1 único: ya estaban bien; comprobados. `robots.txt` sin tocar.

### Evidencia por criterio
1 y 4. `vitest run`: los tests de `src/seo` de títulos, ofertas y FAQ pasan.
2, 3 y 6. Chromium sobre `dist/`, con las rutas de `vercel.json` y la API simulada:
```
OK  / | JS==HTML true | H1 1 | lang es | canonical https://korexf.com/ | OG true | ld Organization+SoftwareApplication+FAQPage | faq==ld true
OK  /calculadora | JS==HTML true | H1 1 | lang es | canonical https://korexf.com/calculadora | OG true | ld FAQPage | faq==ld true
OK  /planes | JS==HTML true | H1 1 | lang es | canonical https://korexf.com/planes | OG true | ld - | faq==ld null
OK  /terms | JS==HTML true | H1 1 | lang es | canonical https://korexf.com/terms | OG true | ld - | faq==ld null
OK  /privacy | JS==HTML true | H1 1 | lang es | canonical https://korexf.com/privacy | OG true | ld - | faq==ld null
OK  /eliminar-cuenta | JS==HTML true | H1 1 | lang es | canonical https://korexf.com/eliminar-cuenta | OG true | ld - | faq==ld null
desborde horizontal / false
desborde horizontal /calculadora false
https://korexf.com/ https://korexf.com/calculadora https://korexf.com/planes https://korexf.com/terms https://korexf.com/privacy https://korexf.com/eliminar-cuenta 2026-12-22
fallos 0
```
5. Última línea de rutas del bloque anterior: 6 `<loc>`, sin `/login`.
7. `misiones/evidencia/seo-korexf/hoja-faq.png` (escritorio y móvil; sin desborde horizontal).
8. **`python scripts/verify.py` NO dio `verify: OK`: salió con exit 2** por el fallo intermitente de abajo.
   Después, los mismos checks por separado sobre el código final: pytest 920 passed · alembic 1 head
   (corrido antes; la rama no toca backend) · eslint 0 · build 0 · vitest 607 passed, 1 failed (conocido).

### Checklist
- Diff: 15 rutas de código, tests, misión, cola y evidencia; 0 archivos de backend; sin migraciones.
- Búsqueda de `console.log`, `any` y secretos en el diff: vacía.

### Fallos preexistentes
- `frontend:vitest`, hash CSP de `seo.test.ts`: ya listado en `verify-known-failures.txt`. Solo pasa en
  Windows, por los saltos de línea CRLF; con LF el hash coincide con el de `vercel.json`.
- `backend:pytest`, `test_rtdn_lifecycle_renew_cancel_expire_revoke`: intermitente. Falló en `verify.py` y
  en 4 de 6 corridas aisladas; pasó en 2 corridas completas. El backend de la rama es idéntico a
  `origin/main` `3fb0f86`. Causa probable, sin confirmar: el test manda eventos con hora futura y el
  servidor los recorta a la hora actual. No se añadió a la lista de conocidos porque silenciaría todo pytest.

### Desviaciones y dudas
1. La rama sale de `origin/main`, no del `main` local, que está 63 commits atrás y no tiene el SEO que corre
   en producción. Se usó un worktree para no tocar los archivos sin commitear de la carpeta principal.
2. El frontend es Vite + React, no Next.js.
3. El lema de la portada pasó del título a la descripción: con los dos el título llegaba a 73 caracteres y
   Google suele cortar cerca de 60. El de `/calculadora` mide 69 porque lleva las dos frases pedidas.
4. `/planes` es la misma portada, así que muestra el FAQ, pero sin JSON-LD para no triplicarlo.
5. **Para decidir:** la calculadora simula avalancha (APR más alto primero), no una línea de crédito. El
   título pedido la llama «velocity banking en español»; conviene validar que no confunda.
6. Google limita desde 2023 los resultados enriquecidos de FAQ a sitios de gobierno y salud. El marcado es
   válido, pero no hay que esperar el desplegable en el buscador.

### Pendientes
- Tras el merge y el deploy: reenviar el sitemap en Search Console y pedir reindexar `/` y `/calculadora`.
- La portada no enlaza a `/calculadora` (abre un modal). Un enlace ayudaría a posicionarla; fuera de alcance.
