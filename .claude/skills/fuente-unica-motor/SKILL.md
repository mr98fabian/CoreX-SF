---
name: fuente-unica-motor
description: Llevar una cifra nueva o cambiada de KoreX desde el motor (`backend/velocity_engine.py`, `debt_path`) hasta la pantalla sin que ningún router ni componente calcule por su cuenta, con test de concordancia primero en rojo. Úsala SIEMPRE que una pantalla muestre un número de dinero o fecha nuevo, que dos pantallas digan cifras distintas, o que se toque `debt_path`, `get_daily_mission`, `compare_paths` o el calendario.
---

# Una cifra, una fuente

La misión 17 (`misiones/2026-11-24-fuente-unica-numeros.md`) existió porque cada pantalla calculaba
su propia versión del mismo número (deuda total, cierre de mes, disponible, fecha de libertad) y no
coincidían. Esta skill es el procedimiento para que no vuelva a pasar. Las reglas de dominio
(Decimal, cuantizar solo al presentar, avalancha, escudo) siguen en `velocity-domain`.

## Por qué divergen (el mecanismo)

Cada copia de la fórmula hace un supuesto distinto: excedente mensual promedio contra caja fechada
real, `* 30` contra días del calendario, o interés incluido u omitido. Por separado son razonables,
pero juntas son incoherentes, y el usuario ve dos verdades en dos pestañas. La única defensa estable
es que **la cuenta exista una sola vez**.

## Las capas

| Capa | Hace | No hace |
|---|---|---|
| `velocity_engine.py` (`debt_path`, `get_daily_mission`, `compare_paths`) | Toda la aritmética, en `Decimal`, desde la caja fechada real (D4) | Formatear para pantalla |
| `routers/*.py` (p. ej. `strategy.py`) | Reunir datos del usuario (filtrados por `user_id`), llamar al motor y serializar | Sumar, restar ni proyectar |
| `useKxSummary.ts`, `calendarSeries.ts` | Leer el resultado del motor y repartirlo a las pantallas | Recalcular |
| Pantallas | Mostrar con `<MoneyAmount>`, rotuladas como estimación | `* 30`, `* 365`, `/ 365` ni `start - end` sobre dinero |

Decisiones D1–D4 de Fabian (faltante, corte a $0, «Disponible para tu plan» = `ataque`, fecha desde
`debt_path`): ver la sección «Contexto» del archivo de la misión 17. No se reinterpretan sin su orden.

## Procedimiento

1. **Test de concordancia primero, en rojo**, en `backend/tests/test_concordancia.py`: el número nuevo
   debe ser igual en el endpoint de la pantalla y en el motor (patrón de `test_deuda_total_igual_en_todas`).
   Commit aparte: `test(concordancia): … en rojo`.
2. **Motor**: añade o extiende la función en `velocity_engine.py`. Si ya existe una cifra parecida,
   derívala de ella; no abras una ruta paralela.
3. **Router**: solo pasa el valor. Si te encuentras escribiendo `+`, `-` o `*` sobre dinero, esa línea va al motor.
4. **Frontend**: consume vía `useKxSummary`/`calendarSeries`. Si una pantalla nueva muestra dinero,
   añade su archivo a `FILES` en `frontend/src/lib/fuenteUnica.test.ts` para que el guardián
   (`FORBIDDEN`) la vigile.
5. **Rótulo honesto**: toda cifra se etiqueta como estimación (FTC); si un supuesto D2 la degrada
   (p. ej. «No alcanza para dejar la tarjeta en $0»), el porqué se dice en pantalla.

## Verificación

```bash
cd backend && ./venv/Scripts/python.exe -m pytest tests/test_concordancia.py
cd frontend && npx vitest run src/lib/fuenteUnica.test.ts
python scripts/verify.py
```

Si cambias un test viejo porque codificaba la regla anterior, anota en el test a qué decisión (D1–D4) responde.
