# Misión: capturas diseñadas para Play Store
- **ID:** 2026-11-29-capturas-disenadas
- **Estado:** en-auditoria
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
- **Fecha:** 2026-11-29
- **Rama y commits:** `feat/capturas-disenadas` · `ea6afe2` criterios + bases copiadas de la M27 · `7af56e9` compositor y 7 PNG · este commit, Reporte.
- **Cómo se genera cada imagen:** `cd qa && npm ci` (una vez, trae Playwright) y `node scripts/capturas-tienda/componer.mjs`.
  El script arma una página HTML de 1080×1920 por captura (fondo `#020617`, línea de cobre de 96 px, rótulo
  superior en Inter, titular en Fraunces con el número héroe en ámbar `#FBBF24`), mete la captura real en un marco
  de dispositivo (pantalla de 760 px; 720 px en la 06 por el subtítulo) colocado 44 px bajo el titular, añade el
  rótulo «Ejemplo con datos ficticios · cifras estimadas» y la fotografía con Chromium. La 07 no lleva marco:
  recorta la franja del isotipo de `01-apertura.png` (y 560–1360) sin barra de estado. Después compone la hoja de contacto.

### Titulares e imágenes
| # | Titular | Base | Salida |
|---|---------|------|--------|
| 1 | Debes ≈ $18,400. Y un plan para salir. | `02-inicio` | `scripts/capturas-tienda/salida/01-inicio.png` |
| 2 | Hoy sabes exactamente qué pagar: $795. | `07-mision-del-dia` | `salida/02-mision-del-dia.png` |
| 3 | Cada corte, en su fecha. Sin sorpresas. | `03-calendario` | `salida/03-calendario.png` |
| 4 | Ataca la deuda cara primero. Sin pensar. | `04-plan` | `salida/04-plan.png` |
| 5 | Todas tus deudas en una sola vista. | `05-cuentas` | `salida/05-cuentas.png` |
| 6 | Tus suscripciones, bajo control. (+ «Tu punto de partida: agrégalas y ve lo que te cobran cada mes.») | `06-suscripciones` | `salida/06-suscripciones.png` |
| 7 | Hoy: $795. Mañana: más cerca de $0. | `01-apertura` | `salida/07-apertura.png` |

Hoja de contacto (evidencia de las 7): `scripts/capturas-tienda/salida/hoja-de-contacto.png`

![hoja](../scripts/capturas-tienda/salida/hoja-de-contacto.png)

### Evidencia de los criterios
1. Cifras: la hoja de contacto de la M27 muestra «DEBES ≈ $18,400.00» en `02-inicio` y «Tu ataque de hoy · Ataca la Tarjeta de tienda con $795.00» en `07-mision-del-dia` (también «$795.00» en `04-plan`). Coinciden; no se inventó nada.
2. Bases idénticas a la M27 (`git hash-object` == blob de `origin/chore/capturas-tienda-1-0-9`):
```
igual 01-apertura.png 0398495da767459ef045b35b7f453fee82037c8f
igual 02-inicio.png e3f385c5036f3ad51bb8e7ca1b826e1214b4b26d
igual 03-calendario.png 12ecc3378be98c32fe7d40f5741f56ffebcf754a
igual 04-plan.png 0f1280e737031cd72f85f6d5e7e3db03bc634807
igual 05-cuentas.png c27aa4995d5b7a1a6e6a9d5cb6a632b745c62210
igual 06-suscripciones.png d5802781fb0a232ed86c9f1ddcb6cb5f41508934
igual 07-mision-del-dia.png 1dc485149b67f23cbd0ebd7b27483c3a1da531a6
```
3–5. Log de `node scripts/capturas-tienda/componer.mjs` (tamaño leído también de la cabecera PNG: las 7 son 1080×1920):
```
ok 01 1080x1920 base=02-inicio titular=261px (<= 384) device=401..1784 rotulo=true fraunces=true
ok 02 1080x1920 base=07-mision-del-dia titular=261px (<= 384) device=401..1784 rotulo=true fraunces=true
ok 03 1080x1920 base=03-calendario titular=261px (<= 384) device=401..1784 rotulo=true fraunces=true
ok 04 1080x1920 base=04-plan titular=261px (<= 384) device=401..1784 rotulo=true fraunces=true
ok 05 1080x1920 base=05-cuentas titular=261px (<= 384) device=401..1784 rotulo=true fraunces=true
ok 06 1080x1920 base=06-suscripciones titular=364px (<= 384) device=504..1816 rotulo=true fraunces=true
ok 07 1080x1920 base=01-apertura titular=261px (<= 384) device=-..- rotulo=true fraunces=true
ok: 7 imágenes + hoja de contacto en …\scripts\capturas-tienda\salida
```
6. Hoja de contacto: arriba.
7. Puerta: ver abajo.
8. Sin migraciones: el diff no toca `backend/`.

### Checklist
- Diff: `git diff --stat origin/main...HEAD` → 19 archivos, 182 inserciones (texto) + PNG binarias.
- Fuera de alcance = 0: `misiones/2026-11-29-capturas-disenadas.md`, `misiones/cola.md`, `scripts/capturas-tienda/**` (base/, componer.mjs, salida/). Cero archivos de app.
- Sin secretos ni `any`; los dos `console.log` del grep son el log del propio script (es su verificación), no código de app.
- Puerta compartida (`python scripts/verify.py`): `backend:pytest OK (35s)` · `backend:alembic-heads OK (1s)` · `frontend:vitest OK (57s)` · `frontend:eslint OK (13s)` · `frontend:build OK (21s)` · `verify: OK`

### Desviaciones y decisiones
1. No existe la skill `aso-screenshots` (ni en el repo ni en `~/.claude/skills`): se aplicaron las reglas del brief.
2. Orden titular → captura: el 1 va sobre Inicio (donde se ve $18,400) y no sobre la apertura; la apertura (isotipo) cierra la serie como 7. Así cada titular cae sobre la pantalla que lo prueba y el isotipo solo aparece en la captura de apertura.
3. La skill `brand-design-system` está desfasada respecto al rediseño M18/M19 (habla de `ignition #FF5B3D`); se usaron los tokens vigentes de `kx.css` («Cobre a la vista»). La línea de cobre es el único degradado y es el token `--kx-stripe` de la app.
4. Las bases PNG entraron en el commit de criterios (`ea6afe2`) por un `git add -A`; no cambia nada, pero lo anoto.
5. Las fuentes (Fraunces, Inter) vienen de Google Fonts al componer: hace falta red. El log comprueba que Fraunces cargó.

### Pendientes de Fabian
- Subirlas a la ficha de Play (no se subió nada) y decidir si la 7 cierra la serie o se omite.
