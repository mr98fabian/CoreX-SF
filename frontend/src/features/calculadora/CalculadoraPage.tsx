/**
 * /calculadora — public debt calculator (misión 37). The trust step of the
 * funnel: no signup, no card, no email. Everything runs in the browser
 * (engine.ts); nothing personal is stored or sent. The only network call is
 * an anonymous funnel counter (view → calculate → Play click).
 */
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Share2, Trash2 } from 'lucide-react';
import { MoneyAmount } from '@/components/MoneyAmount';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePageTitle } from '@/hooks/usePageTitle';
import { AmberRule } from '@/components/kx';
import { ANNUAL_PRICE, TRIAL_DAYS } from '@/lib/pricing';
import { API_BASE } from '@/lib/api';
import { simulate, type SimulationOk, type SimulationResult } from './engine';

const PLAY_URL = 'https://play.google.com/store/apps/details?id=com.korexf.app';
const SHARE_URL = 'https://korexf.com/calculadora'; // always generic: never the person's numbers
const MAX_DEBTS = 10;

/** Anonymous funnel counter. Fire-and-forget: no IDs, no amounts, no cookies. */
function track(event: 'view' | 'calculate' | 'cta_play' | 'share') {
    fetch(`${API_BASE}/api/public/calc-metric`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ event }),
        keepalive: true,
    }).catch(() => undefined);
}

interface DebtRow {
    name: string;
    balance: string;
    apr: string;
    minPayment: string;
}

const emptyRow = (): DebtRow => ({ name: '', balance: '', apr: '', minPayment: '' });

function addMonths(months: number, locale: string): string {
    const now = new Date();
    // mid-month anchor: immune to timezone/day-of-month drift
    const d = new Date(now.getFullYear(), now.getMonth() + months, 15);
    return d.toLocaleDateString(locale, { month: 'long', year: 'numeric' });
}

/** Set the public-page meta tags (description + OG) while mounted. */
function useCalculatorMeta(es: boolean) {
    useEffect(() => {
        const description = es
            ? 'Mete tus deudas y cuánto puedes pagar al mes: en menos de un minuto ves tu fecha libre de deudas y cuánto ahorras frente a pagar solo mínimos. Gratis, sin registro.'
            : 'Enter your debts and what you can pay per month: in under a minute you see your debt-free date and how much you save vs minimum payments. Free, no signup.';
        const title = es ? 'Calculadora para salir de deudas' : 'Debt payoff calculator';
        const prev: Array<[Element, string | null]> = [];
        const set = (selector: string, attr: string, value: string) => {
            const el = document.head.querySelector(selector);
            if (!el) return;
            prev.push([el, el.getAttribute(attr)]);
            el.setAttribute(attr, value);
        };
        set('meta[name="description"]', 'content', description);
        set('meta[property="og:title"]', 'content', `${title} — KoreX`);
        set('meta[property="og:description"]', 'content', description);
        set('meta[property="og:url"]', 'content', SHARE_URL);
        set('meta[name="twitter:title"]', 'content', `${title} — KoreX`);
        set('meta[name="twitter:description"]', 'content', description);
        return () => prev.forEach(([el, old]) => old !== null && el.setAttribute('content', old));
    }, [es]);
}

const inputCls =
    'w-full rounded-lg border border-kx-line bg-transparent px-3 py-2.5 text-[15px] text-kx-ink ' +
    'placeholder:text-kx-ink3 focus:border-kx-amber focus:outline-none';

export default function CalculadoraPage() {
    const { language, setLanguage } = useLanguage();
    const es = language === 'es';
    usePageTitle(es ? 'Calculadora para salir de deudas' : 'Debt payoff calculator');
    useCalculatorMeta(es);
    const locale = es ? 'es-ES' : 'en-US';

    const [rows, setRows] = useState<DebtRow[]>([emptyRow()]);
    const [payment, setPayment] = useState('');
    const [result, setResult] = useState<SimulationResult | null>(null);
    const [shared, setShared] = useState(false);

    useEffect(() => track('view'), []);

    const setRow = (i: number, patch: Partial<DebtRow>) =>
        setRows((rs) => rs.map((r, j) => (j === i ? { ...r, ...patch } : r)));

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        const debts = rows
            .filter((r) => parseFloat(r.balance) > 0)
            .map((r, i) => ({
                name: r.name.trim() || (es ? `Deuda ${i + 1}` : `Debt ${i + 1}`),
                balance: parseFloat(r.balance),
                apr: parseFloat(r.apr) || 0,
                minPayment: parseFloat(r.minPayment) > 0 ? parseFloat(r.minPayment) : null,
            }));
        const r = simulate(debts, parseFloat(payment) || 0);
        setResult(r);
        if (r.status === 'ok') track('calculate');
        // the person just asked for their number: take them to it
        requestAnimationFrame(() =>
            document.getElementById('calc-outcome')?.scrollIntoView({ behavior: 'smooth', block: 'start' }),
        );
    };

    const handleShare = async () => {
        track('share');
        const text = es
            ? 'Calcula gratis tu fecha libre de deudas:'
            : 'Calculate your debt-free date for free:';
        try {
            if (navigator.share) {
                await navigator.share({ title: 'KoreX', text, url: SHARE_URL });
            } else {
                await navigator.clipboard.writeText(SHARE_URL);
                setShared(true);
                setTimeout(() => setShared(false), 2500);
            }
        } catch {
            /* user cancelled the share sheet */
        }
    };

    return (
        <div className="kx-scope min-h-[100dvh]">
            <header className="mx-auto flex max-w-3xl items-center justify-between px-5 py-4">
                <Link to="/" aria-label="KoreX"><img src="/korex-logotipo.svg" alt="KoreX" className="kx-logo h-9" /></Link>
                <nav className="flex items-center gap-3 text-sm">
                    <button onClick={() => setLanguage(es ? 'en' : 'es')} className="rounded-full border border-kx-line px-3 py-1.5 text-xs font-semibold text-kx-ink2" aria-label={es ? 'Cambiar a inglés' : 'Switch to Spanish'}>
                        {es ? 'EN' : 'ES'}
                    </button>
                    <Link to="/login" className="font-semibold text-kx-ink2 hover:text-kx-ink">{es ? 'Entrar' : 'Sign in'}</Link>
                </nav>
            </header>
            <AmberRule className="mx-auto max-w-3xl" />

            <main className="mx-auto max-w-3xl px-5 pb-20">
                <section className="pb-8 pt-10">
                    <p className="kx-label text-kx-amber-soft">{es ? 'Gratis · Sin registro · Nada se guarda' : 'Free · No signup · Nothing is stored'}</p>
                    <h1 className="mt-4 font-editorial text-[38px] font-[400] leading-[1.05] tracking-tight text-kx-ink sm:text-[50px]">
                        {es ? 'Calculadora para salir de deudas' : 'Debt payoff calculator'}
                    </h1>
                    <p className="mt-4 max-w-xl text-[16px] leading-relaxed text-kx-ink2">
                        {es
                            ? 'Mete tus deudas y cuánto puedes pagar al mes. En menos de un minuto ves tu fecha libre de deudas y cuánto te ahorras frente a pagar solo los mínimos. Todo se calcula en tu navegador: no pedimos correo ni guardamos tus números.'
                            : 'Enter your debts and what you can pay per month. In under a minute you see your debt-free date and how much you save vs paying only minimums. Everything runs in your browser: no email asked, none of your numbers are stored.'}
                    </p>
                </section>

                {/* ── Form ── */}
                <form onSubmit={handleSubmit} className="rounded-[var(--kx-radius-card)] border border-kx-line p-5">
                    <div className="space-y-5">
                        {rows.map((r, i) => (
                            <fieldset key={i} className="border-t border-kx-line pt-4 first:border-t-0 first:pt-0">
                                <div className="flex items-center justify-between">
                                    <legend className="kx-label float-left">{es ? `Deuda ${i + 1}` : `Debt ${i + 1}`}</legend>
                                    {rows.length > 1 && (
                                        <button type="button" onClick={() => setRows((rs) => rs.filter((_, j) => j !== i))} aria-label={es ? `Quitar deuda ${i + 1}` : `Remove debt ${i + 1}`} className="text-kx-ink3 hover:text-kx-debt">
                                            <Trash2 className="h-4 w-4" strokeWidth={1.75} />
                                        </button>
                                    )}
                                </div>
                                <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-4">
                                    <label className="col-span-2 sm:col-span-1 text-xs text-kx-ink2">
                                        {es ? 'Nombre' : 'Name'}
                                        <input className={`${inputCls} mt-1`} value={r.name} placeholder={es ? 'Tarjeta' : 'Card'} onChange={(e) => setRow(i, { name: e.target.value })} />
                                    </label>
                                    <label className="text-xs text-kx-ink2">
                                        {es ? 'Saldo' : 'Balance'}
                                        <input className={`${inputCls} mt-1`} inputMode="decimal" type="number" min="0.01" step="0.01" required placeholder="5000" value={r.balance} onChange={(e) => setRow(i, { balance: e.target.value })} data-testid={`calc-balance-${i}`} />
                                    </label>
                                    <label className="text-xs text-kx-ink2">
                                        APR %
                                        <input className={`${inputCls} mt-1`} inputMode="decimal" type="number" min="0" max="100" step="0.01" required placeholder="27" value={r.apr} onChange={(e) => setRow(i, { apr: e.target.value })} data-testid={`calc-apr-${i}`} />
                                    </label>
                                    <label className="col-span-2 sm:col-span-1 text-xs text-kx-ink2">
                                        {es ? 'Mínimo (opcional)' : 'Minimum (optional)'}
                                        <input className={`${inputCls} mt-1`} inputMode="decimal" type="number" min="0" step="0.01" placeholder={es ? 'Lo estimamos' : 'We estimate it'} value={r.minPayment} onChange={(e) => setRow(i, { minPayment: e.target.value })} />
                                    </label>
                                </div>
                            </fieldset>
                        ))}
                    </div>

                    {rows.length < MAX_DEBTS && (
                        <button type="button" onClick={() => setRows((rs) => [...rs, emptyRow()])} className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-kx-amber" data-testid="calc-add-debt">
                            <Plus className="h-4 w-4" strokeWidth={2} /> {es ? 'Añadir otra deuda' : 'Add another debt'}
                        </button>
                    )}

                    <div className="mt-5 border-t border-kx-line pt-5">
                        <label className="block text-xs text-kx-ink2 sm:max-w-xs">
                            {es ? 'Pago mensual total que puedes destinar a tus deudas' : 'Total monthly payment you can put toward your debts'}
                            <input className={`${inputCls} mt-1`} inputMode="decimal" type="number" min="0.01" step="0.01" required placeholder="400" value={payment} onChange={(e) => setPayment(e.target.value)} data-testid="calc-payment" />
                        </label>
                        <button type="submit" className="mt-4 w-full rounded-xl bg-kx-amber px-5 py-3.5 text-sm font-bold text-kx-on-amber sm:w-auto sm:px-10" data-testid="calc-submit">
                            {es ? 'Calcular mi fecha' : 'Calculate my date'}
                        </button>
                        <p className="mt-2 text-xs text-kx-ink3">
                            {es ? 'Si no sabes tu pago mínimo, lo estimamos como lo hace tu banco: interés del mes + 1% del saldo, mínimo $25.' : "If you don't know your minimum, we estimate it like your bank does: monthly interest + 1% of balance, $25 floor."}
                        </p>
                    </div>
                </form>

                {/* ── Outcome ── */}
                <div id="calc-outcome">
                    {result && result.status !== 'ok' && <HonestWarning result={result} es={es} />}
                    {result?.status === 'ok' && (
                        <Results r={result} es={es} locale={locale} onShare={handleShare} shared={shared} />
                    )}
                </div>

                <p className="mt-10 border-t border-kx-line pt-5 text-xs leading-relaxed text-kx-ink3" data-testid="calc-disclaimer">
                    {es
                        ? 'Estimación educativa. No es asesoría financiera ni promesa de crédito. Tus fechas reales dependen de tus cortes y pagos.'
                        : 'Educational estimate. Not financial advice nor a promise of credit. Your real dates depend on your statement cycles and payments.'}
                </p>
            </main>

            <footer className="border-t border-kx-line">
                <div className="mx-auto flex max-w-3xl flex-col gap-3 px-5 py-8 text-xs text-kx-ink3 sm:flex-row sm:items-center sm:justify-between">
                    <p>{es ? 'KoreX es una herramienta educativa: todas las cifras son estimaciones.' : 'KoreX is an educational tool: every figure is an estimate.'}</p>
                    <span className="flex gap-4">
                        <Link to="/terms" className="hover:text-kx-ink2">{es ? 'Términos' : 'Terms'}</Link>
                        <Link to="/privacy" className="hover:text-kx-ink2">{es ? 'Privacidad' : 'Privacy'}</Link>
                    </span>
                </div>
            </footer>
        </div>
    );
}

/** Honest edge-case notices: never a fake date. */
function HonestWarning({ result, es }: { result: Exclude<SimulationResult, SimulationOk>; es: boolean }) {
    return (
        <div className="mt-6 rounded-[var(--kx-radius-card)] border border-kx-line p-5" data-testid="calc-warning" role="status">
            {result.status === 'no_debts' && (
                <p className="text-[15px] text-kx-ink2">{es ? 'Agrega al menos una deuda con saldo mayor que $0.' : 'Add at least one debt with a balance above $0.'}</p>
            )}
            {result.status === 'payment_not_reducing' && (
                <p className="text-[15px] leading-relaxed text-kx-ink">
                    {es ? 'Con ese pago la deuda no baja: el puro interés del mes es ' : "With that payment your debt doesn't go down: this month's interest alone is "}
                    <MoneyAmount value={result.firstMonthInterestCents / 100} className="text-kx-debt" />
                    {es ? '. Sube el pago o el interés te gana.' : '. Raise the payment or the interest wins.'}
                </p>
            )}
            {result.status === 'payment_below_minimums' && (
                <p className="text-[15px] leading-relaxed text-kx-ink">
                    {es ? 'Tu pago no cubre ni los mínimos: necesitas al menos ' : "Your payment doesn't even cover the minimums: you need at least "}
                    <MoneyAmount value={result.requiredCents / 100} />
                    {es ? ' al mes. Sin eso no hay fecha honesta que darte.' : ' per month. Below that there is no honest date to give you.'}
                </p>
            )}
        </div>
    );
}

function Results({ r, es, locale, onShare, shared }: {
    r: SimulationOk; es: boolean; locale: string; onShare: () => void; shared: boolean;
}) {
    const estimate = es ? 'estimado' : 'estimate';
    return (
        <section className="mt-8" data-testid="calc-result" aria-live="polite">
            {/* The number first */}
            <div className="rounded-[var(--kx-radius-card)] border border-kx-amber p-6 text-center">
                <p className="kx-label">{es ? 'Libre de deudas en' : 'Debt-free by'} <span className="text-kx-ink3">({estimate})</span></p>
                {r.avalanche.liquidated ? (
                    <>
                        <p className="mt-2 font-editorial text-[34px] leading-tight text-kx-ink sm:text-[42px]" data-testid="calc-free-date">
                            {addMonths(r.avalanche.months, locale)}
                        </p>
                        <p className="mt-1 text-sm text-kx-ink2">
                            {r.avalanche.months} {es ? 'meses pagando con cabeza' : 'months paying smart'}
                            {r.minimums.liquidated && (
                                <> · <span className="text-kx-ink3 line-through">{r.minimums.months} {es ? 'meses con solo mínimos' : 'months on minimums only'}</span></>
                            )}
                        </p>
                    </>
                ) : (
                    <p className="mt-2 text-[20px] text-kx-ink">{es ? 'Con ese pago la deuda no se liquida (más de 100 años). Sube el pago mensual.' : "With that payment the debt never clears (100+ years). Raise the monthly payment."}</p>
                )}
            </div>

            {r.avalanche.liquidated && (
                <>
                    <dl className="mt-4 grid gap-px overflow-hidden rounded-[var(--kx-radius-card)] border border-kx-line bg-kx-line sm:grid-cols-3">
                        <div className="bg-kx-bg p-4">
                            <dt className="kx-label">{es ? 'Interés que pagarías así' : 'Interest you would pay this way'}</dt>
                            <dd className="mt-1 text-[18px] text-kx-ink"><MoneyAmount value={r.avalanche.totalInterestCents / 100} /></dd>
                        </div>
                        <div className="bg-kx-bg p-4">
                            <dt className="kx-label">{es ? 'Interés con solo mínimos' : 'Interest on minimums only'}</dt>
                            <dd className="mt-1 text-[18px] text-kx-ink">
                                {r.minimums.liquidated
                                    ? <MoneyAmount value={r.minimums.totalInterestCents / 100} />
                                    : <span className="text-sm">{es ? 'No se liquida: la deuda sería eterna' : 'Never clears: the debt would be endless'}</span>}
                            </dd>
                        </div>
                        <div className="bg-kx-bg p-4">
                            <dt className="kx-label">{es ? 'Te ahorras (estimado)' : 'You save (estimate)'}</dt>
                            <dd className="mt-1 text-[18px] text-kx-paid" data-testid="calc-savings">
                                {r.minimums.liquidated
                                    ? <><MoneyAmount value={r.savingsCents / 100} /> · {r.savingsMonths} {es ? 'meses' : 'months'}</>
                                    : <MoneyAmount value={(r.minimums.totalInterestCents - r.avalanche.totalInterestCents) / 100} signed />}
                            </dd>
                        </div>
                    </dl>

                    <BalanceChart r={r} es={es} />

                    {r.payoffOrder.length > 1 && (
                        <div className="mt-4 rounded-[var(--kx-radius-card)] border border-kx-line p-5">
                            <p className="kx-label">{es ? 'Orden de liquidación (primero el APR más alto)' : 'Payoff order (highest APR first)'}</p>
                            <ol className="mt-3 space-y-2">
                                {r.payoffOrder.map((p, i) => (
                                    <li key={p.name} className="flex items-baseline justify-between gap-3 text-[15px]">
                                        <span className="text-kx-ink"><span className="kx-tech mr-2 text-xs text-kx-amber-soft">0{i + 1}</span>{p.name}</span>
                                        <span className="kx-num text-kx-ink2">{addMonths(p.month, locale)}</span>
                                    </li>
                                ))}
                            </ol>
                        </div>
                    )}
                </>
            )}

            {/* Honest CTA, only after the person has their number */}
            <div className="mt-6 rounded-[var(--kx-radius-card)] border border-kx-line p-5 text-center">
                <p className="text-[16px] font-semibold text-kx-ink">
                    {es ? 'La calculadora te da la fecha. KoreX te lleva día a día.' : 'The calculator gives you the date. KoreX walks you there day by day.'}
                </p>
                <a
                    href={PLAY_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={() => track('cta_play')}
                    data-testid="calc-cta-play"
                    className="mt-4 inline-flex items-center gap-2 rounded-xl bg-kx-amber px-6 py-3 text-sm font-bold text-kx-on-amber"
                >
                    {es ? `Prueba KoreX ${TRIAL_DAYS} días` : `Try KoreX for ${TRIAL_DAYS} days`}
                </a>
                <p className="mt-2 text-xs text-kx-ink3">
                    {es ? `Luego $${ANNUAL_PRICE} al año en Google Play. Cancela cuando quieras.` : `Then $${ANNUAL_PRICE} a year on Google Play. Cancel anytime.`}
                </p>
                <button type="button" onClick={onShare} className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-kx-ink2 hover:text-kx-ink" data-testid="calc-share">
                    <Share2 className="h-3.5 w-3.5" strokeWidth={1.75} />
                    {shared ? (es ? 'Enlace copiado' : 'Link copied') : (es ? 'Compartir la calculadora' : 'Share the calculator')}
                </button>
                <p className="mt-1 text-[11px] text-kx-ink3">{es ? 'Se comparte el enlace de la calculadora, nunca tus números.' : 'The calculator link is shared, never your numbers.'}</p>
            </div>
        </section>
    );
}

/** Both curves, balance vs time. Red is reserved for the minimums-only debt. */
function BalanceChart({ r, es }: { r: SimulationOk; es: boolean }) {
    const W = 640, H = 220, PAD = 10;
    const { minPts, avaPts, months } = useMemo(() => {
        const months = Math.max(r.minimums.balancesCents.length, r.avalanche.balancesCents.length) - 1;
        const maxBal = r.minimums.balancesCents[0];
        const pts = (series: number[]) =>
            series
                .map((b, i) => `${PAD + (i / months) * (W - 2 * PAD)},${PAD + (1 - b / maxBal) * (H - 2 * PAD)}`)
                .join(' ');
        // the minimums curve can be 20x longer: both share the same time axis
        return { minPts: pts(r.minimums.balancesCents), avaPts: pts(r.avalanche.balancesCents), months };
    }, [r]);
    const years = Math.round(months / 12);
    return (
        <figure className="mt-4 rounded-[var(--kx-radius-card)] border border-kx-line p-5">
            <figcaption className="kx-label">{es ? 'Tu saldo en el tiempo (estimado)' : 'Your balance over time (estimate)'}</figcaption>
            <svg viewBox={`0 0 ${W} ${H}`} className="mt-3 w-full" role="img"
                aria-label={es ? 'Comparación: saldo con solo mínimos contra saldo con el plan KoreX' : 'Comparison: balance on minimums only vs the KoreX plan'}>
                <polyline points={minPts} fill="none" stroke="var(--kx-debt)" strokeWidth="2" strokeLinejoin="round" />
                <polyline points={avaPts} fill="none" stroke="var(--kx-amber)" strokeWidth="2.5" strokeLinejoin="round" />
                <line x1={PAD} y1={H - PAD} x2={W - PAD} y2={H - PAD} stroke="var(--kx-line)" strokeWidth="1" />
            </svg>
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="flex gap-4">
                    <span className="flex items-center gap-1.5 text-kx-ink2"><span className="inline-block h-0.5 w-5 bg-kx-debt" /> {es ? 'Solo mínimos' : 'Minimums only'}</span>
                    <span className="flex items-center gap-1.5 text-kx-ink2"><span className="inline-block h-0.5 w-5 bg-kx-amber" /> {es ? 'Plan KoreX' : 'KoreX plan'}</span>
                </span>
                <span className="text-kx-ink3">{es ? `Eje: ${months} meses (~${years} años)` : `Axis: ${months} months (~${years} years)`}</span>
            </div>
        </figure>
    );
}
