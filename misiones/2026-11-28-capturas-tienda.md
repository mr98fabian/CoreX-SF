# Misión 27 — Regenerar las 7 capturas de la tienda con el rediseño

**Estado:** en-auditoria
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

### Qué se hizo

1. **Orden.** El listado de Play no se pudo leer: `play.google.com/store/apps/details?id=com.korexf.app` da 404, porque la app no tiene ficha pública (solo Pruebas internas). Se usó el orden de reserva.
2. **Emulador.** AVD `Pixel_7_KoreX` (Pixel 7, `google_apis_playstore`, API 36.1). Se reinstaló `korex-1.0.9-vc10.apk` y se hizo `pm clear` para partir de una sesión limpia. Después: «Probar demo» → María.
3. **Formato sin recorte ni estirado.** `adb shell wm size 1080x1920` hace que la app se renderice nativa a 9:16, y `screencap` devuelve 1080×1920 directo. Ninguna imagen se reescaló ni se recortó. Al terminar se volvió a `wm size reset`.
4. **Barra de estado limpia.** Se usó el modo demo de SystemUI: 9:41, wifi lleno, batería 100 % y sin notificaciones.

### Capturas (`misiones/evidencia/27/`)

| # | Archivo | Pantalla |
|---|---------|----------|
| 1 | `01-apertura.png` | Apertura (splash con el mapache) |
| 2 | `02-inicio.png` | Inicio: «Debes ≈ $18,400», libre de deudas en febrero de 2028 |
| 3 | `03-calendario.png` | Calendario de deuda: noviembre de 2026, «el color es tu deuda» |
| 4 | `04-plan.png` | Plan de ataque: «Libre de deudas · estimado · Febrero de 2028» |
| 5 | `05-cuentas.png` | Cuentas: efectivo de $3,350 y crédito con utilización del 76.7 % |
| 6 | `06-suscripciones.png` | Suscripciones (**estado vacío**, ver desviación 1) |
| 7 | `07-mision-del-dia.png` | Misión del día: «Hoy · tu único pendiente» + «Tu ataque de hoy $795» + Confirmar (se llega con «Ver cómo hacerlo» desde Inicio) |

### Evidencia por criterio

| # | Evidencia | Resultado |
|---|-----------|-----------|
| C1 | `version-instalada.txt`: `versionName=1.0.9`, `versionCode=10` | ✅ |
| C2 | 7 archivos `01-…07-` en el orden de reserva | ✅ |
| C3 | `formato.txt` (ffprobe): las 7 son `png,1080,1920` | ✅ |
| C4 | Render nativo con `wm size 1080x1920` (paso 3): sin reescalar ni recortar | ✅ |
| C5 | `hoja-de-contacto.png`: todas en demo «María», datos ficticios del seed `MARIA`, sin correos ni nombres reales | ✅ |
| C6 | `hoja-de-contacto.png`: paleta y composición «Cobre a la vista» en las 7 | ✅ |

`python scripts/verify.py` no se corrió: la misión no toca código, solo `misiones/`.

### Desviaciones

1. **La 6 (Suscripciones) sale vacía**: «Aún no has añadido suscripciones», $0 al mes. El seed demo `MARIA` (`backend/routers/demo.py`) no trae suscripciones. No se añadieron a mano porque la demo es un único usuario compartido en producción, y lo que se escribe ahí lo ve cualquier visitante.
2. **La 7 (misión del día)** no es una pantalla aparte: es la tarjeta de misión más la acción «Tu ataque de hoy» dentro de Plan, abierta con «Ver cómo hacerlo».

### Pendientes de Fabian

- Decidir la 6: subirla vacía, omitirla o abrir una misión de código que añada suscripciones ficticias al seed `MARIA` y rehacer la captura.
- Subir las 7 a Play Console a mano (fuera de alcance).
