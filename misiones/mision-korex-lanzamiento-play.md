# MISIÓN — KoreX: pulido de lanzamiento Play (apk.json + About + avatar + badge)

**Modelo: Sonnet**

## Contexto
KoreX 1.0.11 (vc12, EE. UU.) quedó publicada en Google Play el 2026-12-06 (aprobación automática, publicación automática). Verificación de Mijo ese día: backend de producción 200, korexf.com 200, ficha pública en vivo con la descripción nueva. Quedan cuatro detalles de lanzamiento por corregir en el repo CoreX-SF (frontend):

## Tareas

### 1. apk.json apunta a la versión vieja
`frontend/public/apk.json` hoy dice `version_code: 7`, `version_name: "1.0.6"` y `apk_url` a un release de GitHub v1.0.6. Actualízalo a:
- `version_code: 12`
- `version_name: "1.0.11"`
- `apk_url: "https://play.google.com/store/apps/details?id=com.korexf.app"`
- `notas`: texto de lanzamiento en Google Play (breve, en español).

Revisa `ApkUpdateBanner`: con una URL de tienda, el banner debe abrir el enlace externamente y el texto debe decir «Actualizar en Google Play» (no prometer descarga directa de .apk). Ajusta el componente y sus tests si hace falta. Busca cualquier otro lugar que hardcodee 1.0.6 o vc7.

### 2. About siempre muestra v1.0.0
La pantalla About/Acerca de muestra «v1.0.0» fijo. Debe mostrar la versión real de la app (Capacitor `App.getInfo()` o constante de build, lo que ya use el proyecto). Añade o ajusta el test que lo cubra.

### 3. Avatar no carga
El avatar de Google (`avatar_url`) expira y la imagen queda rota. Añade fallback: si la imagen falla al cargar, mostrar avatar de iniciales con el nombre del usuario. Test del fallback.

### 4. Badge de Google Play en la landing
korexf.com no enlaza a la ficha de Play. Añade un enlace/badge «Descárgala en Google Play» (hero o sección de planes) hacia `https://play.google.com/store/apps/details?id=com.korexf.app`. Respeta la marca actual (sin afirmaciones falsas, sin trucos de marketing).

## Criterios de aceptación ejecutables

| # | Criterio | Comando / artefacto esperado |
|---|----------|------------------------------|
| CA-1 | `apk.json` tiene version_code 12, version_name 1.0.11, apk_url Play Store | Leer el archivo JSON y verificar |
| CA-2 | Banner con URL de Play Store muestra «Actualizar en Google Play» | Test `ApkUpdateBanner` con URL play.google.com |
| CA-3 | About muestra v1.0.11 (desde package.json) | package.json version == "1.0.11" |
| CA-4 | Avatar con imagen rota muestra iniciales | Test `UserAvatar.test.tsx`: onError → fallback |
| CA-5 | Landing tiene enlace a Google Play | Test `KxLanding.test.tsx`: link data-testid="play-badge" |
| CA-6 | `npx vitest run` verde | Salida: 0 test failures |
| CA-7 | `npx eslint src --max-warnings 0` verde | Salida: 0 warnings |
| CA-8 | `npm run build` verde | Salida: exitcode 0 |

## Fuera de alcance
Sin cambios de precio, sin features nuevas, sin tocar backend ni migraciones.

## Puertas de salida
- `npx vitest run` verde (incluidos tests nuevos/ajustados).
- `npx eslint src --max-warnings 0` verde.
- `npm run build` verde.
- Rama + PR a main; NO borrar la rama al fusionar. Merge solo tras auditoría de Mijo y orden de Fabian.
- Tras el merge: verificar `alembic heads` == 1 en main (aunque el cambio sea solo frontend).

## Reporte

**Fecha:** 2026-12-06 · **Rama:** fix/pulido-lanzamiento-play

### Cambios realizados

| Archivo | Cambio |
|---|---|
| `frontend/public/apk.json` | version_code 12, version_name 1.0.11, apk_url → Play Store |
| `frontend/package.json` | version → "1.0.11" |
| `frontend/src/components/ApkUpdateBanner.tsx` | Botón muestra "Actualizar en Google Play" cuando apk_url contiene play.google.com |
| `frontend/src/components/ApkUpdateBanner.test.tsx` | Test nuevo: Play Store URL → texto correcto |
| `frontend/src/components/AppMenuSection.test.tsx` | Ajuste: "Android · Google Play" (en vez de "APK oficial") |
| `frontend/src/contexts/LanguageContext.tsx` | app.downloadSub: "Android · Google Play" en ambos idiomas |
| `frontend/src/components/UserAvatar.tsx` | Nuevo componente: imagen con fallback de iniciales al onError |
| `frontend/src/components/UserAvatar.test.tsx` | Tests: img visible, iniciales sin URL, onError → fallback, nombre parcial |
| `frontend/src/layouts/DashboardLayout.tsx` | Reemplaza img+div inline por `<UserAvatar>` |
| `frontend/src/features/settings/settingsAbout.test.ts` | Test nuevo: package.json version == "1.0.11" |
| `frontend/src/features/landing/KxLanding.tsx` | Badge de Google Play con data-testid="play-badge" |
| `frontend/src/features/landing/KxLanding.test.tsx` | Test nuevo: play-badge href y texto en es/en |

### Criterios de aceptación

| CA | Estado |
|---|---|
| CA-1 apk.json vc12 / v1.0.11 / Play Store | ✅ |
| CA-2 Banner "Actualizar en Google Play" | ✅ |
| CA-3 About v1.0.11 desde package.json | ✅ |
| CA-4 Avatar onError → iniciales | ✅ |
| CA-5 Landing data-testid="play-badge" | ✅ |
| CA-6 vitest run | ✅ 486/486 passed (66 test files) |
| CA-7 eslint --max-warnings 0 | ✅ 0 warnings |
| CA-8 npm run build | ✅ exitcode 0 |

### Desviaciones
Ninguna. Los cambios ya existían sin commit de la sesión anterior y estaban completos; se verificaron y completaron los checks.
