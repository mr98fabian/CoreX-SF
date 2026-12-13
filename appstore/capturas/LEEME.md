# Capturas de App Store: KoreX iOS

Tomadas el 2026-12-12 en el simulador de Xcode 27.2 (iOS 27.2), con la app nativa compilada desde la rama `feat/ios-capacitor` tal como estaba en disco (con el trabajo iOS sin commitear). Modo oscuro y barra de estado fija en 9:41, batería llena.
**Datos:** la demo compartida («Probar demo», persona ficticia «María González (Demo)», semilla `POST /api/demo/seed`). No aparece ningún dato real de Fabian ni de ningún usuario.

## Tamaños

| Carpeta | Simulador | Píxeles | Tipo en App Store Connect |
|---|---|---|---|
| `*/6.9/` | iPhone 18 Pro Max | 1320 × 2868 | iPhone 6.9" (obligatorio; si se sube este, Apple lo reduce para los demás) |
| `*/6.5/` | iPhone 14 Plus (simulador creado para esto: «KX 14 Plus») | 1284 × 2778 | iPhone 6.5" (opcional si ya está el 6.9") |

El iPhone Xs Max (1242 × 2688) no corre en el runtime iOS 27.2 («Incompatible device»). 1284 × 2778 es otro de los tamaños 6.5" que App Store Connect acepta.

## `tienda/`: para subir (8 por tamaño, en el orden de la ficha)

| # | Archivo | Titular | Base |
|---|---|---|---|
| 01 | `01-inicio-mision-del-dia.png` | Hoy sabes qué pagar: $233.94. | Inicio, tarjeta «Hoy · tu único pendiente» (la misión del día) |
| 02 | `02-calendario.png` | Cada corte, en su fecha. Sin sorpresas. | Calendario de deuda |
| 03 | `03-plan.png` | Primero, la deuda que más te cobra. | Plan de ataque (ruta avalancha) |
| 04 | `04-cuentas.png` | Todas tus deudas en una sola vista. | Cuentas |
| 05 | `05-el-juez.png` | Antes de comprar, mira cuánto te cuesta. | Juez de compras con una compra de ejemplo (Audífonos, $120) |
| 06 | `06-reloj-del-dinero.png` | Lo que te sobra al día: $28.03. | Reloj de dinero |
| 07 | `07-login.png` | Continúa con Apple, Google o tu correo. | Login con «Continuar con Apple» (sin rótulo: no hay datos) |
| 08 | `08-planes.png` | Gratis o KoreX Anual. Sin letra chica. | Planes. **PROVISIONAL, no subir todavía** (ver abajo) |

Todas las que muestran cifras llevan el rótulo **«Ejemplo con datos ficticios · cifras estimadas»** (el mismo de las capturas de Play, misión 31). Cada número de un titular se ve en su pantalla. Las PNG van sin canal alfa.

Se regeneran con: `swift appstore/capturas/componer.swift appstore/capturas` (sin dependencias, solo AppKit).

## `crudas/`: capturas del simulador sin editar

Incluyen además `04-planes-restaurar.png` (el botón «Restaurar compras», útil como evidencia para la revisión) y `10-calculadora-web.png`.

## Sobre «planes» y «calculadora»

- **Planes (08), provisional:** sin la clave de RevenueCat (`VITE_REVENUECAT_IOS_KEY`) ni el producto en App Store Connect, la tarjeta de KoreX Anual dice «El plan aún no está disponible en App Store». Es lo correcto hoy (falla cerrado), pero no sirve para la ficha. **Hay que volver a capturarla** cuando el sandbox devuelva «$99.99/año» y la línea de la prueba de 7 días. Se hace con `herramientas/capturar.sh <UDID> <carpeta>` y se recompone.
- **Calculadora:** `/calculadora` es una página pública de korexf.com. **No se llega a ella dentro de la app iOS**: la app nativa redirige `/` a `/login` (`LandingGate.tsx`) y ninguna pantalla enlaza a `/calculadora`. Además su llamado a la acción dice «Luego $100 al año en Google Play» y enlaza a Play. Por eso **no va en la ficha de App Store** (guía 2.3.3: las capturas deben mostrar la app en uso; 2.3.10: no mencionar otras plataformas). Queda en `crudas/` como referencia para la web. Dentro de la app, las «calculadoras» que sí existen son el Juez de compras (05) y el Reloj de dinero (06), y por eso están en el set.

## Cómo se tomaron (para repetirlo)

La app no se modificó. Se usó una **copia** del `.app` compilado en `/tmp`, con un script inyectado solo en esa copia (`herramientas/driver-*.js`) que toca «Probar demo» y navega por las rutas. `herramientas/capturar.sh` instala la copia, la lanza y hace `xcrun simctl io screenshot` en tiempos fijos. Nada de esto entra al repo ni al build real.
