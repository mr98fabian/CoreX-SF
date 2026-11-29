# Corrida QA — 2026-11-29 12:16 UTC · 🔴 ROJO

- Destino: https://corex-bbg6pvssp-fabianmurillos-projects-08787709.vercel.app · main en `4ce4724`
- Resultado: 2/8 flujos pasan · limpieza: usuario de borrado eliminado (korexqa05a1c2d4db@euploading.com) · korexqa737fb3c5a8@euploading.com queda de relevo para la próxima corrida
- Regresión contra la última verde 60c91bb (2026-11-29T11:46:55.508Z): **se rompió registro, agregar-deuda, plan, calendario, suscripciones, conectar-ia** entre esa verde y `4ce4724`

| Flujo | Veredicto | Tiempo | Detalle |
|---|---|---|---|
| registro | ❌ FALLA | 32.2 s | no apareció: saludo del panel tras confirmar el correo |
| login | ✅ PASA | 3.8 s | — |
| agregar-deuda | ❌ FALLA | 30.9 s | locator.click: Timeout 30000ms exceeded. |
| plan | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| calendario | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| suscripciones | ❌ FALLA | 30.9 s | locator.click: Timeout 30000ms exceeded. |
| conectar-ia | ❌ FALLA | 20.9 s | no apareció: encabezado «KoreX con tu IA» |
| borrar-cuenta | ✅ PASA | 10.0 s | — |

## Dónde mirar
- **registro**: capturas/03-registro-fallo.png
- **agregar-deuda**: capturas/05-agregar-deuda-fallo.png
- **suscripciones**: capturas/06-suscripciones-fallo.png
- **conectar-ia**: capturas/07-conectar-ia-fallo.png

Capturas en `capturas/`, todas juntas en `hoja-contacto.png`. Datos crudos en `resultado.json`.
