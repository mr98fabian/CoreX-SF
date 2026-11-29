# Misión 27 — Regenerar las 7 capturas de la tienda con el rediseño

**Estado:** en-curso
**Rama:** `chore/capturas-tienda-1-0-9` (desde `origin/main` @ `4486894`)
**Origen:** el rediseño «Cobre a la vista» (M18/M19) dejó viejas las capturas del listado de Play.

## Contexto

Las 7 capturas del listado de Google Play muestran el diseño anterior. Hay que rehacerlas con las
mismas pantallas y en el mismo orden, con el diseño nuevo del build 1.0.9.

## Trabajo

1. Leer el orden del listado actual. Si no se puede leer, usar el orden de reserva:
   1) apertura/splash, 2) Inicio/dashboard, 3) Calendario, 4) Plan, 5) Cuentas, 6) Suscripciones,
   7) misión del día.
2. Emulador AVD `Pixel_7_KoreX` (Pixel 7, Google Play, API 36.1) con el APK `korex-1.0.9-vc10.apk`.
3. Cuenta demo «María» (datos ficticios, botón «Probar demo»). Ningún dato real en pantalla.
4. Formato PNG 1080×1920 (9:16). Se recorta o se renderiza nativo a 9:16; nunca se estira.
5. Guardar en `misiones/evidencia/27/`.

Fuera de alcance: subir las capturas a Play (lo hacen Mijo o Fabian a mano), cambiar código o copy.

## Criterios de aceptación ejecutables

| # | Criterio | Comando / artefacto | Resultado esperado |
|---|----------|---------------------|--------------------|
| C1 | Build correcto | `adb shell dumpsys package com.korexf.app \| grep version` | `versionName=1.0.9`, `versionCode=10` |
| C2 | Siete capturas, en el orden del listado | `ls misiones/evidencia/27/0[1-7]-*.png` | 7 archivos, numerados en el orden del listado (o el de reserva) |
| C3 | Formato exacto | script de PIL/ffprobe que lista ancho×alto de cada PNG | las 7 = `1080x1920`, PNG |
| C4 | Sin estirar | método documentado en el Reporte (render nativo a 1080×1920 con `wm size`, o recorte) | ninguna captura reescalada en un solo eje |
| C5 | Solo datos ficticios | hoja de contacto `misiones/evidencia/27/hoja-de-contacto.png` | todas las pantallas en sesión demo «María»; sin correos, nombres ni cifras reales |
| C6 | Diseño nuevo | hoja de contacto | paleta y composición «Cobre a la vista» (M18/M19) en las 7 |

## Reporte

_(pendiente)_
