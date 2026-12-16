"""Bug Amex (2026-12-12, aprobado por Fabian): la misión diaria mandó pagar el estado completo de la
Amex ($2,686.37) el día de su corte, semanas antes de su vencimiento, en vez de atacar Upstart (32.3%).

Causa original: mission_obligations buscaba el último corte ANTES de hoy, así que el corte de HOY no
era «el estado actual» sino un «corte a $0» con fecha de acción hoy.

V3 (2026-12-16): el fix v2 seguía usando el saldo total como "estado" cuando el statement real era
desconocido (sin CutHistory del ciclo actual). El fix v3 reserva solo el mínimo + aviso en ese caso.
Los tests de este archivo que antes esperaban el saldo completo como "estado" ahora esperan "minimo"
+ aviso, porque el saldo total NO es el statement.

Reglas de Fabian que estos tests fijan:
- Avalancha estricta por APR; el estado completo se paga en su fecha de vencimiento, no antes.
- Statement desconocido → solo mínimo + aviso; nunca el saldo total bajo ninguna etiqueta.
- El corte es obligación SOLO si (a) ahorra interés real (tarjeta fuera de gracia) o (b) la
  utilización supera 10%. En otro caso es opcional y nunca va por delante de la avalancha.
- La misión nunca instruye pagar algo no urgente antes que la avalancha.
- Un faltante se juzga con el efectivo fechado del día de la obligación (D1/D2).
Todas las cifras son estimaciones."""
from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from velocity_engine import (MissionAccount, card_in_grace, corte_reason, generate_action_plan, get_daily_mission,
                             mission_obligations)

HOY = date(2026, 12, 12)  # día de corte de la Amex
DIAS = [HOY + timedelta(days=i) for i in range(120)]
NOMINA = [{"name": "Nómina", "amount": D("2600"), "dates": {x for x in DIAS if x.day in (1, 15)}}]
CAJA, ESCUDO = D("6000"), D("1000")


def amex(**kw):
    base = dict(name="Amex Gold", balance=D("2686.37"), interest_rate=D("28.74"), min_payment=D("80"),
                debt_subtype="credit_card", closing_day=12, due_day=6)
    base.update(kw)
    return MissionAccount(**base)


def upstart():
    return MissionAccount(name="Upstart", balance=D("9463.94"), interest_rate=D("32.30"), min_payment=D("331.04"),
                          debt_subtype="personal_loan", due_day=5)


def visa(**kw):
    base = dict(name="Visa", balance=D("1500"), interest_rate=D("24.99"), min_payment=D("45"),
                debt_subtype="credit_card", closing_day=21, due_day=15)
    base.update(kw)
    return MissionAccount(**base)


# Con el último corte registrado en $0 (12-nov) y sin historial: el caso es el mismo.
HISTORIAL = [dict(last_cut_date=date(2026, 11, 12), last_cut_reported=D("0")), dict()]


# ── Regresión: el caso real de Fabian ─────────────────────────────────────

@pytest.mark.parametrize("hist", HISTORIAL)
def test_caso_amex_la_mision_manda_atacar_upstart_no_pagar_la_amex(hist):
    r = get_daily_mission([amex(**hist), upstart()], CAJA, ESCUDO, NOMINA, [], today=HOY)
    m = r["mision"]
    # V3: statement unknown → Amex reserves only its minimum ($80), NOT the full balance.
    # More cash available → bigger avalanche attack on Upstart (was $1982.59, now $4588.96).
    assert (m["tipo"], m["cuenta"], m["fecha_accion"]) == ("avalancha", "Upstart", HOY)
    assert m["monto"] == D("4588.96")  # V4: exact (was >1982 in v3)
    # la Amex reserva solo el MÍNIMO (statement desconocido), con aviso
    [o] = [o for o in r["obligaciones"] if o["cuenta"] == "Amex Gold"]
    assert o["tipo"] == "minimo"
    assert o["monto"] == D("80")  # min_payment, NOT 2686.37
    assert o.get("aviso") == "falta_estado"
    assert not [o for o in r["obligaciones"] if o["fecha_accion"] == HOY]
    assert r["faltante"] is None and r["degradadas"] == []


def test_el_corte_de_hoy_es_el_estado_actual():
    # V3: stale cut from previous cycle → statement unknown → minimo + aviso (was "estado" with full balance)
    [o] = mission_obligations([amex(last_cut_date=date(2026, 11, 12), last_cut_reported=D("0"))], HOY)
    assert o["tipo"] == "minimo" and o["fecha_accion"] == date(2027, 1, 6)
    assert o.get("aviso") == "falta_estado"
    # al día siguiente sigue siendo minimo (statement sigue desconocido)
    [o2] = mission_obligations([amex()], HOY + timedelta(days=1))
    assert (o2["tipo"], o2["fecha_accion"]) == ("minimo", date(2027, 1, 6))


@pytest.mark.parametrize("hist", HISTORIAL)
def test_caso_amex_el_gps_ataca_upstart_hoy_y_paga_la_amex_el_6_de_enero(hist):
    # V3: on day 1 (Dec 12) statement is unknown → minimo. But the GPS *simulates* the cut on
    # Dec 12 (closing_day), setting last_cut_reported = balance. So from Dec 13 onwards the
    # statement IS known and the Jan 6 payment is "estado". The day-1 attack is bigger because
    # the reserve is only $80 (minimum) instead of $2686.37.
    plan = generate_action_plan([amex(**hist), upstart()], NOMINA, [], CAJA, shield_target=ESCUDO, start=HOY, days=40)
    hoy = [m for m in plan if m["date"] == HOY.isoformat()]
    assert len(hoy) == 1 and hoy[0]["type"] == "attack" and hoy[0]["destination"] == "Upstart"
    assert hoy[0]["amount"] == 4588.96  # V4: exact (was >1982 in v3)
    # After the simulated cut, the Amex statement is known → "estado" in the GPS
    amex_obs = [m for m in plan if m["destination"] == "Amex Gold" and m["type"] == "obligation"]
    assert len(amex_obs) == 1
    assert (amex_obs[0]["obligacion"], amex_obs[0]["amount"]) == ("estado", 2686.37)
    assert not [m for m in plan if m["type"] == "faltante"]
    assert min(D(str(m["funding_balance_after"])) for m in plan) >= ESCUDO - D("0.01")


# ── Casos donde el corte SÍ es obligación ───────────────────────────────────

def test_corte_es_obligacion_si_ahorra_interes_real():
    # el estado del 21-nov ($1,500) venció el 15-dic sin pagarse: la Visa revuelve (sin gracia)
    acc = visa(last_cut_date=date(2026, 11, 21), last_cut_reported=D("1500"), statement_due=date(2026, 12, 15))
    hoy = date(2026, 12, 19)  # corte 21-dic − 2
    assert not card_in_grace(acc, hoy) and corte_reason(acc, hoy) == "interes"
    r = get_daily_mission([acc, upstart()], CAJA, ESCUDO, NOMINA, [], today=hoy)
    m = r["mision"]
    assert (m["tipo"], m["cuenta"], m["monto"], m["fecha_accion"], m["fecha_evento"]) == \
        ("corte", "Visa", D("1500"), hoy, date(2026, 12, 21))
    assert m["copy"] == "Deja la Visa en $0 — paga a más tardar el 19 de diciembre para que reporte $0 el 21 de diciembre"
    assert r["ataque"] > 0 and r["objetivo"] == "Upstart"  # el resto sigue yendo a la avalancha
    # cuatro días antes el corte ya está reservado, pero hoy toca la avalancha (aún no es urgente)
    r = get_daily_mission([acc, upstart()], CAJA, ESCUDO, NOMINA, [], today=date(2026, 12, 16))
    assert ("corte", "Visa") in [(o["tipo"], o["cuenta"]) for o in r["obligaciones"]]
    assert r["mision"]["tipo"] == "avalancha"


def test_corte_es_obligacion_si_la_utilizacion_supera_10():
    # V4: statement must be KNOWN for the corte logic to run. The Nov 21 cut reported $0 (paid in
    # full → in grace); the 2000 is new charges since. Known $0 past due → falls through to corte.
    acc = visa(balance=D("2000"), credit_limit=D("5000"),
              last_cut_date=date(2026, 11, 21), last_cut_reported=D("0"))
    hoy = date(2026, 12, 19)
    assert card_in_grace(acc, hoy) and corte_reason(acc, hoy) == "utilizacion"
    obs = mission_obligations([acc], hoy)
    corte, estado = obs
    # baja solo hasta el 10% del límite ($500); el resto es el estado del 15-ene, pagado en su fecha
    assert (corte["tipo"], corte["monto"], corte["fecha_accion"], corte["motivo"]) == ("corte", D("1500"), hoy, "utilizacion")
    assert corte["copy"] == ("Baja la Visa a $500.00 — paga $1,500.00 a más tardar el 19 de diciembre "
                             "para que reporte 10% de uso o menos el 21 de diciembre")
    assert (estado["tipo"], estado["monto"], estado["fecha_accion"]) == ("estado", D("500"), date(2027, 1, 15))
    r = get_daily_mission([acc, upstart()], CAJA, ESCUDO, NOMINA, [], today=hoy)
    assert (r["mision"]["tipo"], r["mision"]["monto"]) == ("corte", D("1500"))


def test_utilizacion_de_10_o_menos_no_es_obligacion():
    # V4: known $0 statement so the fall-through to projected statement works.
    acc = visa(balance=D("500"), credit_limit=D("5000"),
              last_cut_date=date(2026, 11, 21), last_cut_reported=D("0"))
    hoy = date(2026, 12, 19)
    assert corte_reason(acc, hoy) is None
    assert [o["tipo"] for o in mission_obligations([acc], hoy)] == ["estado"]
    r = get_daily_mission([acc, upstart()], CAJA, ESCUDO, NOMINA, [], today=hoy)
    assert (r["mision"]["tipo"], r["mision"]["cuenta"]) == ("avalancha", "Upstart")


def test_bajar_utilizacion_sin_efectivo_no_se_hace_y_todo_queda_en_el_estado():
    # D2: con $1,200 de caja y escudo $1,000 no alcanza para bajar $1,500 antes del corte: ese pulido se
    # omite y lo debido pasa al estado del 15-ene (decidido contra el efectivo de su propia fecha)
    # V4: known $0 so the fall-through to corte logic works.
    acc = visa(balance=D("2000"), credit_limit=D("5000"),
              last_cut_date=date(2026, 11, 21), last_cut_reported=D("0"))
    r = get_daily_mission([acc], D("1200"), ESCUDO, NOMINA, [], today=date(2026, 12, 19))
    assert {"cuenta": "Visa", "tipo": "corte", "monto_completo": D("1500")} in r["degradadas"]
    [o] = [o for o in r["obligaciones"] if o["cuenta"] == "Visa"]
    assert (o["tipo"], o["monto"], o["fecha_accion"]) == ("estado", D("2000"), date(2027, 1, 15))


# ── El GPS cobra interés al corte según la gracia real, no solo si reporta $0 ──

def test_gps_sin_gracia_y_sin_efectivo_el_corte_cobra_interes():
    acc = visa(last_cut_date=date(2026, 11, 21), last_cut_reported=D("1500"), statement_due=date(2026, 12, 15))
    plan = generate_action_plan([acc], [], [], D("0"), shield_target=D("0"), start=date(2026, 12, 19), days=5)
    assert not [m for m in plan if m["type"] in ("obligation", "attack")]
    from velocity_engine import _cash_plan
    state = _cash_plan([acc], [], [], D("0"), shield_target=D("0"), start=date(2026, 12, 19), days=5)["state"]
    assert state[0].balance > D("1500")  # el interés del ciclo se cargó en el corte del 21-dic


def test_gps_en_gracia_el_corte_no_cobra_interes_aunque_reporte_saldo():
    from velocity_engine import _cash_plan
    state = _cash_plan([visa()], [], [], D("0"), shield_target=D("0"), start=date(2026, 12, 19), days=5)["state"]
    assert state[0].balance == D("1500")
