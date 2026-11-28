# Corrida QA — 2026-11-26 03:15 UTC · 🔴 ROJO

- Destino: https://korexf.com · main en `661f47a`
- Resultado: 1/8 flujos pasan · limpieza: usuario de borrado eliminado (korexqa86050b8c3b@euploading.com)
- Regresión contra la última verde 24905ea (2026-11-25T22:45:03.225Z): **se rompió registro, login, agregar-deuda, plan, calendario, suscripciones, conectar-ia** entre esa verde y `661f47a`

| Flujo | Veredicto | Tiempo | Detalle |
|---|---|---|---|
| registro | ❌ FALLA | 37.2 s | locator.waitFor: Timeout 30000ms exceeded. |
| login | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| agregar-deuda | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| plan | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| calendario | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| suscripciones | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| conectar-ia | ⏸ NO CORRIÓ | 0.0 s | dependía de un flujo que falló |
| borrar-cuenta | ✅ PASA | 10.3 s | — |

## Dónde mirar
- **registro**: capturas/02-registro-fallo.png

Capturas en `capturas/`, todas juntas en `hoja-contacto.png`. Datos crudos en `resultado.json`.
