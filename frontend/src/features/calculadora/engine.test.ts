// Tests de la misión 37 (calculadora pública). Los 3 casos exactos fueron
// verificados al centavo por Mijo el 2026-12-08 con
// misiones/2026-12-08-calculadora-verificacion.py — si un número cambia aquí,
// cambia primero allí.
import { describe, expect, it } from "vitest";
import { simulate } from "./engine";
import type { SimulationOk } from "./engine";

function ok(result: ReturnType<typeof simulate>): SimulationOk {
    if (result.status !== "ok") throw new Error(`esperaba ok, llegó ${result.status}`);
    return result;
}

describe("engine calculadora — casos exactos de la misión", () => {
    it("minimos 5000 @ 27%: 240 meses, $10.074,33 de interés, primer mínimo $162,50", () => {
        const r = ok(simulate([{ name: "Tarjeta", balance: 5000, apr: 27 }], 300));
        expect(r.minimums.months).toBe(240);
        expect(r.minimums.totalInterestCents).toBe(1007433);
        expect(r.minimums.liquidated).toBe(true);
        expect(r.minimumsFirstPaymentCents).toBe(16250);
    });

    it("fijo 300 sobre 5000 @ 27%: 22 meses, $1.337,32 de interés", () => {
        const r = ok(simulate([{ name: "Tarjeta", balance: 5000, apr: 27 }], 300));
        expect(r.avalanche.months).toBe(22);
        expect(r.avalanche.totalInterestCents).toBe(133732);
        expect(r.avalanche.liquidated).toBe(true);
    });

    it("avalancha A 2000@30% + B 3000@10%, $400/mes: A mes 7, B mes 14, $439,87", () => {
        const r = ok(
            simulate(
                [
                    { name: "A", balance: 2000, apr: 30 },
                    { name: "B", balance: 3000, apr: 10 },
                ],
                400,
            ),
        );
        expect(r.avalanche.months).toBe(14);
        expect(r.avalanche.totalInterestCents).toBe(43987);
        expect(r.payoffOrder).toEqual([
            { name: "A", month: 7 },
            { name: "B", month: 14 },
        ]);
    });
});

describe("engine calculadora — bordes", () => {
    it("pago por debajo de la suma de mínimos: aviso con el mínimo necesario, sin fecha", () => {
        // 10.000 @ 24%: interés mes 1 = 200, mínimo estimado = 200 + 100 = 300
        const r = simulate([{ name: "A", balance: 10000, apr: 24 }], 250);
        expect(r.status).toBe("payment_below_minimums");
        if (r.status === "payment_below_minimums") {
            expect(r.requiredCents).toBe(30000);
        }
    });

    it("pago que no supera el interés del mes: aviso «la deuda no baja»", () => {
        const r = simulate([{ name: "A", balance: 10000, apr: 24 }], 150);
        expect(r.status).toBe("payment_not_reducing");
    });

    it("tope de 1.200 meses en solo-mínimos: liquidated=false, nunca una fecha", () => {
        const r = ok(simulate([{ name: "A", balance: 100000000, apr: 36 }], 5000000));
        expect(r.minimums.months).toBe(1200);
        expect(r.minimums.liquidated).toBe(false);
    });

    it("APR 0: sin interés, liquida por principal", () => {
        const r = ok(simulate([{ name: "A", balance: 100, apr: 0 }], 50));
        expect(r.avalanche.months).toBe(2);
        expect(r.avalanche.totalInterestCents).toBe(0);
    });

    it("deuda ya en $0 se ignora; sin deudas reales → no_debts", () => {
        expect(simulate([{ name: "A", balance: 0, apr: 20 }], 100).status).toBe("no_debts");
        expect(simulate([], 100).status).toBe("no_debts");
        const r = ok(
            simulate(
                [
                    { name: "A", balance: 0, apr: 20 },
                    { name: "B", balance: 100, apr: 0 },
                ],
                50,
            ),
        );
        expect(r.payoffOrder).toEqual([{ name: "B", month: 2 }]);
    });

    it("pago mayor que la deuda total: 1 mes y el pago nunca supera saldo + interés", () => {
        const r = ok(simulate([{ name: "A", balance: 500, apr: 12 }], 600));
        expect(r.avalanche.months).toBe(1);
        expect(r.avalanche.totalInterestCents).toBe(500); // 500 * 12%/12
    });

    it("mínimo escrito por debajo del estimado no simula deuda eterna: manda el estimado", () => {
        // 1000 @ 24% con mínimo escrito de $5 → se usa el estimado (interés + 1%, piso $25)
        const r = ok(simulate([{ name: "A", balance: 1000, apr: 24, minPayment: 5 }], 100));
        expect(r.minimums.liquidated).toBe(true);
        expect(r.minimums.months).toBe(74);
        expect(r.minimums.totalInterestCents).toBe(88690);
    });

    it("mínimo escrito por encima del estimado sí manda", () => {
        const r = ok(simulate([{ name: "A", balance: 1000, apr: 0, minPayment: 100 }], 200));
        expect(r.minimums.months).toBe(10);
    });

    it("la gráfica trae ambas curvas desde el saldo inicial", () => {
        const r = ok(simulate([{ name: "A", balance: 5000, apr: 27 }], 300));
        expect(r.minimums.balancesCents[0]).toBe(500000);
        expect(r.avalanche.balancesCents[0]).toBe(500000);
        expect(r.avalanche.balancesCents[r.avalanche.months]).toBe(0);
        expect(r.savingsCents).toBe(1007433 - 133732);
        expect(r.savingsMonths).toBe(240 - 22);
    });
});
