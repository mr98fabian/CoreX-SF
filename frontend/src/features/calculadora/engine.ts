// Motor puro de la calculadora pública (misión 37). Sin React, sin red:
// todo corre en el navegador y nada se guarda.
//
// Especificación exacta (verificada al centavo contra
// misiones/2026-12-08-calculadora-verificacion.py):
//   1) interés del mes = saldo inicial × APR/12, redondeado a centavos (half-up)
//   2) se calcula el pago
//   3) nuevo saldo = saldo inicial + interés − pago; el pago nunca supera saldo + interés
// Mínimo estimado (fórmula emisora): interés + 1% del saldo inicial (principal),
// piso $25. Si el usuario escribió su mínimo, manda el MAYOR entre ese y el
// estimado (un mínimo escrito por debajo del interés nunca simula deuda eterna).
//
// Aritmética en centavos enteros (BigInt para el redondeo): nada de floats
// en pasos intermedios, igual que la regla Decimal del backend.

export interface DebtInput {
    name: string;
    /** saldo en dólares */
    balance: number;
    /** APR anual en porcentaje, ej. 27 = 27% */
    apr: number;
    /** pago mínimo mensual en dólares (opcional) */
    minPayment?: number | null;
}

export interface ScenarioResult {
    /** meses hasta liquidar (o el tope si liquidated=false) */
    months: number;
    totalInterestCents: number;
    /** false si se alcanzó el tope de 1.200 meses: no hay fecha */
    liquidated: boolean;
    /** saldo total al cierre de cada mes; índice 0 = saldo inicial */
    balancesCents: number[];
}

export interface PayoffItem {
    name: string;
    /** mes (1-based) en que la avalancha liquida esa deuda */
    month: number;
}

export interface SimulationOk {
    status: "ok";
    minimums: ScenarioResult;
    avalanche: ScenarioResult;
    /** suma de mínimos del primer mes (lo que paga «solo mínimos» hoy) */
    minimumsFirstPaymentCents: number;
    payoffOrder: PayoffItem[];
    /** interés ahorrado: mínimos − avalancha (solo si ambos liquidan) */
    savingsCents: number;
    savingsMonths: number;
}

export type SimulationResult =
    | SimulationOk
    | { status: "no_debts" }
    | { status: "payment_not_reducing"; firstMonthInterestCents: number }
    | { status: "payment_below_minimums"; requiredCents: number };

export const MAX_MONTHS = 1200;
const MIN_FLOOR_CENTS = 2500n;

/** división entera redondeada half-up (equivalente a Decimal ROUND_HALF_UP) */
function roundDiv(n: bigint, d: bigint): bigint {
    return (2n * n + d) / (2n * d);
}

function toCents(dollars: number): bigint {
    return BigInt(Math.round(dollars * 100));
}

interface SimDebt {
    name: string;
    balance: bigint;
    /** APR en millonésimas de la fracción anual: 27% → 270000 */
    aprMicro: bigint;
    userMinCents: bigint;
    interest: bigint;
    doneMonth: number | null;
}

function makeDebts(debts: DebtInput[]): SimDebt[] {
    return debts
        .filter((d) => d.balance > 0)
        .map((d) => ({
            name: d.name,
            balance: toCents(d.balance),
            aprMicro: BigInt(Math.round(d.apr * 10000)),
            userMinCents: d.minPayment ? toCents(d.minPayment) : 0n,
            interest: 0n,
            doneMonth: null,
        }));
}

function monthlyInterest(d: SimDebt): bigint {
    // saldo × APR/12 = balance × aprMicro / 12.000.000, half-up
    return roundDiv(d.balance * d.aprMicro, 12_000_000n);
}

/** interés + 1% del saldo inicial, piso $25, tope saldo + interés; manda el mayor
 *  entre el estimado y el mínimo escrito por el usuario */
function effectiveMinimum(d: SimDebt, interest: bigint): bigint {
    const estimated = interest + roundDiv(d.balance, 100n);
    let min = estimated > MIN_FLOOR_CENTS ? estimated : MIN_FLOOR_CENTS;
    if (d.userMinCents > min) min = d.userMinCents;
    const cap = d.balance + interest;
    return min < cap ? min : cap;
}

function totalBalance(ds: SimDebt[]): bigint {
    return ds.reduce((s, d) => s + d.balance, 0n);
}

/** escenario 1: cada deuda paga solo su mínimo, recalculado cada mes */
function simMinimums(debts: SimDebt[]): ScenarioResult & { firstPaymentCents: number } {
    const ds = debts.map((d) => ({ ...d }));
    const balances: bigint[] = [totalBalance(ds)];
    let totalInterest = 0n;
    let firstPayment = 0n;
    let months = 0;
    while (totalBalance(ds) > 0n && months < MAX_MONTHS) {
        months += 1;
        for (const d of ds) {
            if (d.balance <= 0n) continue;
            const interest = monthlyInterest(d);
            totalInterest += interest;
            const pay = effectiveMinimum(d, interest);
            if (months === 1) firstPayment += pay;
            d.balance = d.balance + interest - pay;
        }
        balances.push(totalBalance(ds));
    }
    return {
        months,
        totalInterestCents: Number(totalInterest),
        liquidated: totalBalance(ds) === 0n,
        balancesCents: balances.map(Number),
        firstPaymentCents: Number(firstPayment),
    };
}

/** escenario 2: mínimos a todas; el excedente del pago total va a la deuda de
 *  mayor APR (desempate: menor saldo); al liquidar una, su pago rueda sola
 *  porque el pago total del mes no cambia */
function simAvalanche(
    debts: SimDebt[],
    totalPaymentCents: bigint,
): ScenarioResult & { payoffOrder: PayoffItem[] } {
    const ds = debts.map((d) => ({ ...d }));
    const balances: bigint[] = [totalBalance(ds)];
    let totalInterest = 0n;
    let months = 0;
    while (totalBalance(ds) > 0n && months < MAX_MONTHS) {
        months += 1;
        const pays = new Map<SimDebt, bigint>();
        let remaining = totalPaymentCents;
        for (const d of ds) {
            if (d.balance <= 0n) continue;
            d.interest = monthlyInterest(d);
            totalInterest += d.interest;
            const min = effectiveMinimum(d, d.interest);
            pays.set(d, min);
            remaining -= min;
        }
        const open = ds
            .filter((d) => d.balance > 0n)
            .sort((a, b) => {
                if (a.aprMicro !== b.aprMicro) return a.aprMicro > b.aprMicro ? -1 : 1;
                return a.balance < b.balance ? -1 : a.balance > b.balance ? 1 : 0;
            });
        for (const d of open) {
            if (remaining <= 0n) break;
            const room = d.balance + d.interest - (pays.get(d) ?? 0n);
            const add = room < remaining ? room : remaining;
            pays.set(d, (pays.get(d) ?? 0n) + add);
            remaining -= add;
        }
        for (const d of ds) {
            if (d.balance <= 0n) continue;
            d.balance = d.balance + d.interest - (pays.get(d) ?? 0n);
            if (d.balance === 0n && d.doneMonth === null) d.doneMonth = months;
        }
        balances.push(totalBalance(ds));
    }
    const payoffOrder = ds
        .filter((d) => d.doneMonth !== null)
        .sort((a, b) => (a.doneMonth as number) - (b.doneMonth as number))
        .map((d) => ({ name: d.name, month: d.doneMonth as number }));
    return {
        months,
        totalInterestCents: Number(totalInterest),
        liquidated: totalBalance(ds) === 0n,
        balancesCents: balances.map(Number),
        payoffOrder,
    };
}

export function simulate(debts: DebtInput[], monthlyPayment: number): SimulationResult {
    const ds = makeDebts(debts);
    if (ds.length === 0) return { status: "no_debts" };

    const paymentCents = toCents(monthlyPayment);
    let firstInterest = 0n;
    let firstMinimums = 0n;
    for (const d of ds) {
        const interest = monthlyInterest(d);
        firstInterest += interest;
        firstMinimums += effectiveMinimum(d, interest);
    }
    if (paymentCents <= firstInterest && firstInterest > 0n) {
        return { status: "payment_not_reducing", firstMonthInterestCents: Number(firstInterest) };
    }
    if (paymentCents < firstMinimums) {
        return { status: "payment_below_minimums", requiredCents: Number(firstMinimums) };
    }

    const minimums = simMinimums(ds);
    const avalanche = simAvalanche(ds, paymentCents);
    const bothLiquidated = minimums.liquidated && avalanche.liquidated;
    return {
        status: "ok",
        minimums,
        avalanche,
        minimumsFirstPaymentCents: minimums.firstPaymentCents,
        payoffOrder: avalanche.payoffOrder,
        savingsCents: bothLiquidated
            ? minimums.totalInterestCents - avalanche.totalInterestCents
            : 0,
        savingsMonths: bothLiquidated ? minimums.months - avalanche.months : 0,
    };
}
