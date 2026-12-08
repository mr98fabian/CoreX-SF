"""Verificación independiente de la matemática de la calculadora KoreX.

Fórmula de mínimo (emisora, tipo Chase/Amex):
  interés del mes = saldo inicial * APR/12   (redondeado a centavos)
  mínimo estimado = interés + 1% del saldo inicial (principal), piso $25,
                    nunca más que saldo + interés
Orden mensual: interés sobre saldo inicial -> pago -> nuevo saldo.

Corrección 2026-12-08: la primera versión de la misión decía
236 meses / $9.864 para $5.000 al 27% en mínimos. Ese número salía de
calcular el 1% sobre (saldo + interés). Con la fórmula emisora
(1% del principal) el resultado correcto es 240 meses / $10.074,33,
con primer mínimo de $162,50 (= $112,50 interés + $50 principal).
"""
from decimal import Decimal, ROUND_HALF_UP

D = Decimal


def cents(x: Decimal) -> Decimal:
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def monthly_interest(balance: Decimal, apr: Decimal) -> Decimal:
    return cents(balance * apr / 12)


def estimated_minimum(balance: Decimal, interest: Decimal) -> Decimal:
    return min(max(cents(interest + D("0.01") * balance), D("25.00")),
               balance + interest)


def sim_minimums(balance: str, apr: str) -> tuple[int, Decimal, Decimal]:
    b, a = D(balance), D(apr)
    months, total, first = 0, D("0"), D("0")
    while b > 0 and months < 1200:
        interest = monthly_interest(b, a)
        total += interest
        pay = estimated_minimum(b, interest)
        if months == 0:
            first = pay
        b = b + interest - pay
        months += 1
    return months, total, first


def sim_fixed(balance: str, apr: str, payment: str) -> tuple[int, Decimal]:
    b, a, p = D(balance), D(apr), D(payment)
    months, total = 0, D("0")
    while b > 0 and months < 1200:
        interest = monthly_interest(b, a)
        total += interest
        b = b + interest - min(p, b + interest)
        months += 1
    return months, total


def sim_avalanche(debts: list[tuple[str, str, str]],
                  total_payment: str) -> tuple[int, Decimal, dict[str, int]]:
    """debts: (nombre, saldo, APR). Pago total fijo; mínimos a todas,
    excedente a mayor APR (desempate: menor saldo)."""
    ds = [{"n": n, "b": D(b), "apr": D(a), "done": None} for n, b, a in debts]
    total_pay = D(total_payment)
    months, total_interest = 0, D("0")
    while any(d["b"] > 0 for d in ds) and months < 1200:
        months += 1
        pays: dict[str, Decimal] = {}
        remaining = total_pay
        for d in ds:
            if d["b"] > 0:
                d["interest"] = monthly_interest(d["b"], d["apr"])
                total_interest += d["interest"]
                mn = estimated_minimum(d["b"], d["interest"])
                pays[d["n"]] = mn
                remaining -= mn
        for d in sorted((d for d in ds if d["b"] > 0),
                        key=lambda d: (-d["apr"], d["b"])):
            if remaining <= 0:
                break
            room = (d["b"] + d["interest"]) - pays[d["n"]]
            add = min(room, remaining)
            pays[d["n"]] += add
            remaining -= add
        for d in ds:
            if d["b"] > 0:
                d["b"] = d["b"] + d["interest"] - pays[d["n"]]
                if d["b"] == 0 and d["done"] is None:
                    d["done"] = months
    return months, total_interest, {d["n"]: d["done"] for d in ds}


if __name__ == "__main__":
    m, t, first = sim_minimums("5000", "0.27")
    assert (m, t, first) == (240, D("10074.33"), D("162.50")), (m, t, first)
    print(f"mínimos $5.000@27%: {m} meses, interés ${t}, primer mínimo ${first}")

    m, t = sim_fixed("5000", "0.27", "300")
    assert (m, t) == (22, D("1337.32")), (m, t)
    print(f"fijo $300 $5.000@27%: {m} meses, interés ${t}")

    m, t, done = sim_avalanche([("A", "2000", "0.30"), ("B", "3000", "0.10")], "400")
    assert (m, t, done) == (14, D("439.87"), {"A": 7, "B": 14}), (m, t, done)
    print(f"avalancha A$2.000@30% B$3.000@10% pago $400: {m} meses, "
          f"interés ${t}, A liquidada mes {done['A']}, B mes {done['B']}")

    print("OK: los 3 casos de la misión cuadran al centavo.")
