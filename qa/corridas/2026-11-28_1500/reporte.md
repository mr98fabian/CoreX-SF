# Corrida QA — 2026-11-28 15:00 UTC · 🔴 ROJO

- Destino: https://korexf.com · main en `9cb8c50`
- Resultado: 0/8 flujos pasan · limpieza: sin usuario de borrado
- Regresión contra la última verde 24905ea (2026-11-25T22:45:03.225Z): **se rompió registro, login, agregar-deuda, plan, calendario, suscripciones, conectar-ia, borrar-cuenta** entre esa verde y `9cb8c50`

| Flujo | Veredicto | Tiempo | Detalle |
|---|---|---|---|
| registro | ❌ FALLA | 37.8 s | locator.waitFor: Timeout 30000ms exceeded. |
| login | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| agregar-deuda | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| plan | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| calendario | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| suscripciones | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| conectar-ia | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| borrar-cuenta | ❌ FALLA | 35.3 s | no se pudo crear el usuario desechable: locator.waitFor: Timeout 30000ms exceeded. |

## Dónde mirar
- **registro**: capturas/02-registro-fallo.png
- **borrar-cuenta**: capturas/03-borrar-cuenta-fallo.png

Capturas en `capturas/`, todas juntas en `hoja-contacto.png`. Datos crudos en `resultado.json`.
