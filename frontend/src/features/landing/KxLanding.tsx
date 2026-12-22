/**
 * Landing (Fase 6) in unison with the app: same tokens, stripe, fonts and data
 * rules. Sober hero with THE CALENDAR as the public demo (example data,
 * labeled), the plan table from the same source as the app (server limits +
 * billing prices) and the founder story. KoreX stands on its own: no
 * comparisons with other programs (decided 2026-11-14).
 * Wide on desktop, one column on mobile.
 */
import { useEffect, useMemo, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { CalendarDays, ListChecks, Wallet } from 'lucide-react';
import { MoneyAmount } from '@/components/MoneyAmount';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePageSeo } from '@/seo/usePageSeo';
import { buildMonths } from '@/lib/calendarSeries';
import { DebtCalendar } from '@/components/kx/DebtCalendar';
import { FaqSection } from '@/components/kx/FaqSection';
import { PlanCards } from '@/components/kx/PlanCards';
import { ANNUAL_PRICE, TRIAL_DAYS, taxNote } from '@/lib/pricing';
import { AmberRule, Section } from '@/components/kx';
import { VelocityCalculatorModal } from './VelocityCalculatorModal';

// María: a fictional person, the same one the public demo loads (backend
// routers/demo.py). $18,400 across 4 cards; the month-end balances and the
// figures below are the engine's own output for her data, pinned by
// backend/tests/test_demo_persona.py. Always shown labeled "Datos de ejemplo".
const EXAMPLE_START = 18400;
// Misión 17: from THE cash route (debt_path) on 2026-11-24, D1-D4 applied;
// recomputed after the bug Amex fix (2026-12-12) and pinned as MARIA_TIMELINE.
const EXAMPLE_TIMELINE = [17868, 15669, 14479, 13449, 12396, 11319, 10219, 9094, 7944, 6769, 5569, 4344, 3094, 1760, 459, 0];
const EXAMPLE_MONTHS = 15;
const EXAMPLE_INTEREST_AVOIDED = 30774; // vs paying only the minimums (engine estimate)
// Daily interest at the start of her plan vs month 12 (engine; pinned in test_demo_persona.py)
const EXAMPLE_DAILY_BEFORE = 13.12;
const EXAMPLE_DAILY_MONTH12 = 2.81;

const STATUS = {
    live: { es: 'Disponible hoy', en: 'Available today' },
    building: { es: 'En construcción', en: 'In progress' },
    soon: { es: 'Próximamente', en: 'Coming later' },
} as const;

export default function KxLanding() {
    const { language, setLanguage } = useLanguage();
    const es = language === 'es';
    const navigate = useNavigate();
    const [calcOpen, setCalcOpen] = useState(false);
    // /planes is the landing opened at its plans section (shareable pricing URL)
    const { pathname } = useLocation();
    usePageSeo(pathname === '/planes' ? '/planes' : '/', language);
    useEffect(() => {
        if (pathname === '/planes') document.getElementById('planes')?.scrollIntoView();
    }, [pathname]);

    const months = useMemo(() => {
        const now = new Date();
        const timeline = EXAMPLE_TIMELINE.map((total_balance, i) => {
            const d = new Date(now.getFullYear(), now.getMonth() + i, 1);
            return { date: `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-01`, total_balance };
        });
        return buildMonths(timeline, EXAMPLE_START, now);
    }, []);
    // Example paydays: every other Friday
    const paydays = (y: number, m: number) => {
        const set = new Set<number>();
        for (let d = 1; d <= new Date(y, m + 1, 0).getDate(); d++) {
            const date = new Date(y, m, d);
            if (date.getDay() === 5 && Math.floor(date.getTime() / (7 * 864e5)) % 2 === 0) set.add(d);
        }
        return set;
    };

    const steps = [
        { icon: Wallet, t: es ? 'Anota tus deudas' : 'Add your debts', d: es ? 'Tarjetas, préstamos y tu cuenta de cheques. Sin conectar tu banco si no quieres.' : 'Cards, loans and your checking account. No bank link required.' },
        { icon: ListChecks, t: es ? 'KoreX arma tu ruta' : 'KoreX builds your route', d: es ? 'Te dice qué deuda atacar primero y con cuánto, un día a la vez.' : 'It tells you which debt to attack first and with how much, one day at a time.' },
        { icon: CalendarDays, t: es ? 'Mira el rojo volverse verde' : 'Watch red turn green', d: es ? 'Tu calendario muestra tu deuda en el tiempo hasta el día en que llega a $0.' : 'Your calendar shows your debt over time until the day it hits $0.' },
    ];

    const facts = [
        { t: es ? `${ANNUAL_PRICE} dólares al año ${taxNote(true)}` : `${ANNUAL_PRICE} dollars a year ${taxNote(false)}`, d: es ? `Precio publicado abajo. Empiezas gratis, con ${TRIAL_DAYS} días de prueba, y cancelas cuando quieras.` : `Price listed below. Start free, with a ${TRIAL_DAYS}-day trial, cancel anytime.` },
        { t: es ? 'Avalancha estricta' : 'Strict avalanche', d: es ? 'Primero la deuda de interés más alto. Cada estado de cuenta se paga completo a su vencimiento, y el corte solo se adelanta si ahorra interés o baja un uso alto.' : 'Highest interest first. Each statement is paid in full by its due date, and a card is paid before it closes only if that saves interest or lowers high utilization.' },
        { t: es ? 'Hecho en español' : 'Built in Spanish', d: es ? 'Pensado en español desde el primer día, no traducido después.' : 'Designed in Spanish from day one, not translated later.' },
        { t: es ? 'Funciona con tu IA' : 'Works with your AI', d: es ? 'Conecta tu asistente de IA para que registre pagos y te explique tu plan.' : 'Connect your AI assistant to log payments and explain your plan.' },
    ];
    const ladder: { status: keyof typeof STATUS; t: string; d: string }[] = [
        { status: 'live', t: es ? 'Deuda' : 'Debt', d: es ? 'Tu ruta para llegar a $0: qué pagar hoy y cuándo quedas libre.' : 'Your route to $0: what to pay today and when you are free.' },
        { status: 'building', t: es ? 'Ahorro' : 'Savings', d: es ? 'Lo que pagabas en deudas se convierte en tu fondo de emergencia.' : 'What you paid on debt becomes your emergency fund.' },
        { status: 'soon', t: es ? 'Educación' : 'Education', d: es ? 'Aprender cómo funciona el dinero, a tu ritmo y en tu idioma.' : 'Learn how money works, at your pace and in your language.' },
        { status: 'soon', t: es ? 'Patrimonio' : 'Wealth', d: es ? 'Poner tu dinero a trabajar a largo plazo.' : 'Put your money to work for the long term.' },
    ];

    return (
        <div className="kx-scope min-h-[100dvh]">
            {/* Top bar */}
            <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
                <img src="/korex-logotipo.svg" alt="KoreX" className="kx-logo h-9" />
                <nav className="flex items-center gap-3 text-sm">
                    <button onClick={() => setLanguage(es ? 'en' : 'es')} className="rounded-full border border-kx-line px-3 py-1.5 text-xs font-semibold text-kx-ink2" aria-label={es ? 'Cambiar a inglés' : 'Switch to Spanish'}>
                        {es ? 'EN' : 'ES'}
                    </button>
                    <Link to="/login" className="font-semibold text-kx-ink2 hover:text-kx-ink">{es ? 'Entrar' : 'Sign in'}</Link>
                </nav>
            </header>
            <AmberRule className="mx-auto max-w-6xl" />

            {/* Hero: phrase + editorial headline on the left, the calendar on the right */}
            <section className="mx-auto grid max-w-6xl gap-10 px-5 pb-16 pt-10 lg:grid-cols-[1.05fr_1fr] lg:items-center lg:pt-16">
                <div>
                    <p className="kx-label text-kx-amber-soft">{es ? 'Velocity banking, sin letra chica' : 'Velocity banking, no fine print'}</p>
                    <h1 className="mt-4 font-editorial text-[44px] font-[400] leading-[1.02] tracking-tight text-kx-ink sm:text-[58px]">
                        {es ? <>Tu deuda,<br />pintada en el tiempo.</> : <>Your debt,<br />painted on time.</>}
                    </h1>
                    <p className="mt-5 max-w-md text-[16.5px] leading-relaxed text-kx-ink2">
                        {es ? 'Empieza en rojo y se aclara mes a mes, hasta el día en que todo se pone verde. KoreX te dice qué pagar hoy para llegar antes.'
                            : 'It starts red and clears month by month, until the day everything turns green. KoreX tells you what to pay today to get there sooner.'}
                    </p>
                    <div className="mt-7 flex flex-wrap gap-3">
                        <button onClick={() => setCalcOpen(true)} className="rounded-xl bg-kx-amber px-5 py-3 text-sm font-bold text-kx-on-amber">
                            {es ? 'Calcula tu fecha gratis' : 'Calculate your date free'}
                        </button>
                        <button onClick={() => navigate('/login')} className="rounded-xl border border-kx-line px-5 py-3 text-sm font-semibold text-kx-ink">
                            {es ? 'Probar el demo' : 'Try the demo'}
                        </button>
                    </div>
                    <p className="mt-3 text-xs text-kx-ink3">{es ? 'Sin registro para calcular. Las cifras son estimaciones.' : 'No signup to calculate. Figures are estimates.'}</p>
                    <a
                        href="https://play.google.com/store/apps/details?id=com.korexf.app"
                        target="_blank"
                        rel="noopener noreferrer"
                        data-testid="play-badge"
                        className="mt-5 inline-flex items-center gap-2 rounded-xl border border-kx-line px-4 py-2.5 text-sm font-semibold text-kx-ink hover:bg-kx-raised transition-colors"
                    >
                        <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden="true" fill="currentColor"><path d="M3.18 23.76A2 2 0 0 1 2 22V2A2 2 0 0 1 3.18.24l11.47 11.76-11.47 11.76zM20.14 13.38l-2.68 1.55-2.65-2.72 2.65-2.71 2.68 1.55a2 2 0 0 1 0 3.33zM5.37 1.17 16.1 12l-2.65 2.72L5.37 1.17z"/></svg>
                        {es ? 'Descárgala en Google Play' : 'Get it on Google Play'}
                    </a>
                </div>
                <Section tone="neutral" title={es ? 'Datos de ejemplo · María, persona ficticia' : 'Example data · María, a fictional person'}>
                    <dl className="mb-4 grid grid-cols-3 gap-3 border-b border-kx-line pb-4">
                        <div><dt className="kx-label">{es ? 'Deuda · 4 tarjetas' : 'Debt · 4 cards'}</dt><dd className="mt-1 text-[17px] text-kx-ink"><MoneyAmount value={EXAMPLE_START} /></dd></div>
                        <div><dt className="kx-label">{es ? 'Libre en' : 'Free in'}</dt><dd className="kx-num mt-1 text-[17px] text-kx-ink">{EXAMPLE_MONTHS} {es ? 'meses' : 'months'}</dd></div>
                        <div><dt className="kx-label">{es ? 'Interés evitado' : 'Interest avoided'}</dt><dd className="mt-1 text-[17px] text-kx-paid"><MoneyAmount value={EXAMPLE_INTEREST_AVOIDED} /></dd></div>
                    </dl>
                    <DebtCalendar months={months} maxDebt={EXAMPLE_START} paydays={paydays} example />
                    <p data-testid="maria-daily" className="mt-3 text-[13px] text-kx-ink2">
                        {es ? 'Su deuda le cobraba ' : 'Her debt charged her '}<MoneyAmount value={EXAMPLE_DAILY_BEFORE} />{es ? ' cada día. A los 12 meses de su plan: ' : ' every day. After 12 months on her plan: '}<MoneyAmount value={EXAMPLE_DAILY_MONTH12} />.
                    </p>
                    <p data-testid="maria-note" className="mt-3 text-xs text-kx-ink3">{es ? 'Ejemplo calculado por el motor de KoreX con los datos de María. Interés evitado frente a pagar solo los mínimos. Supone pagos a tiempo y sin deuda nueva; tus resultados dependen de tus ingresos y gastos. Estimaciones, no promesas.' : "Example computed by KoreX's engine from María's data. Interest avoided vs paying only the minimums. Assumes on-time payments and no new debt; your results depend on your income and spending. Estimates, not promises."}</p>
                </Section>
            </section>

            {/* Verifiable facts only: no ratings, user counts or testimonials */}
            <section className="mx-auto max-w-6xl px-5 pb-16">
                <ul className="grid gap-px overflow-hidden rounded-[var(--kx-radius-card)] border border-kx-line bg-kx-line sm:grid-cols-2 lg:grid-cols-4">
                    {facts.map(({ t, d }) => (
                        <li key={t} className="bg-kx-bg p-5">
                            <p className="text-[15px] font-semibold text-kx-ink">{t}</p>
                            <p className="mt-1 text-sm leading-relaxed text-kx-ink2">{d}</p>
                        </li>
                    ))}
                </ul>
            </section>

            {/* The ladder: only level 1 is live; the rest are labeled honestly */}
            <section className="mx-auto max-w-6xl px-5 pb-16">
                <p className="kx-label">{es ? 'El camino completo' : 'The full path'}</p>
                <h2 className="mt-3 max-w-2xl font-editorial text-[34px] font-[400] leading-tight text-kx-ink">
                    {es ? 'Salir de deudas es el primer escalón, no el último.' : 'Getting out of debt is the first step, not the last.'}
                </h2>
                <ol className="mt-6 grid gap-6 md:grid-cols-4">
                    {ladder.map(({ t, d, status }, i) => (
                        <li key={t} className={`border-t pt-5 ${status === 'live' ? 'border-kx-amber' : 'border-kx-line'}`}>
                            <span className="flex items-center justify-between gap-2">
                                <span className="kx-tech text-xs text-kx-amber-soft">0{i + 1}</span>
                                <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${status === 'live' ? 'border-kx-amber text-kx-amber' : 'border-kx-line text-kx-ink3'}`}>
                                    {STATUS[status][es ? 'es' : 'en']}
                                </span>
                            </span>
                            <h3 className={`mt-3 text-lg font-semibold ${status === 'live' ? 'text-kx-ink' : 'text-kx-ink2'}`}>{t}</h3>
                            <p className="mt-1.5 text-sm leading-relaxed text-kx-ink2">{d}</p>
                        </li>
                    ))}
                </ol>
            </section>

            {/* How it works — 3 steps, one line each */}
            <section className="mx-auto max-w-6xl px-5 pb-16">
                <p className="kx-label">{es ? 'Cómo funciona' : 'How it works'}</p>
                <ol className="mt-5 grid gap-6 md:grid-cols-3">
                    {steps.map(({ icon: Icon, t, d }, i) => (
                        <li key={t} className="border-t border-kx-line pt-5">
                            <span className="flex items-center gap-2.5">
                                <span className="kx-tech text-xs text-kx-amber-soft">0{i + 1}</span>
                                <Icon className="h-5 w-5 text-kx-ink2" strokeWidth={1.75} aria-hidden="true" />
                            </span>
                            <h2 className="mt-3 text-lg font-semibold text-kx-ink">{t}</h2>
                            <p className="mt-1.5 text-sm leading-relaxed text-kx-ink2">{d}</p>
                        </li>
                    ))}
                </ol>
            </section>

            {/* Plans — same source as the app */}
            <section id="planes" className="mx-auto max-w-6xl px-5 pb-16">
                <div className="grid gap-8 lg:grid-cols-[0.8fr_1.2fr]">
                    <div>
                        <p className="kx-label">{es ? 'Planes' : 'Plans'}</p>
                        <h2 className="mt-3 font-editorial text-[34px] font-[400] leading-tight text-kx-ink">{es ? 'Empieza gratis. Conecta tu IA cuando pagues.' : 'Start free. Connect your AI when you pay.'}</h2>
                        <p className="mt-3 text-sm leading-relaxed text-kx-ink2">
                            {es ? 'Un solo pago al año. Cancela cuando quieras.' : 'One payment a year. Cancel anytime.'}
                        </p>
                    </div>
                    <PlanCards onChoose={() => navigate('/login')} ctaLabel={(p) => (es ? `Empezar con ${p.name}` : `Start with ${p.name}`)} />
                </div>
            </section>

            <FaqSection split className="mx-auto max-w-6xl px-5 pb-16" />

            {/* Founder story */}
            <section className="mx-auto max-w-3xl px-5 pb-20">
                <p className="kx-label">{es ? 'Nuestra historia' : 'Our story'}</p>
                <p className="mt-4 font-editorial text-[24px] font-[400] leading-snug text-kx-ink">
                    {es ? 'KoreX nació de una deuda real. Nuestro fundador está saliendo de sus propias deudas con este mismo sistema, paso a paso.'
                        : 'KoreX was born from real debt. Our founder is getting out of his own debt with this very system, step by step.'}
                </p>
                <p className="mt-3 text-[15px] leading-relaxed text-kx-ink2">
                    {es ? 'Sin gurús ni programas de miles de dólares: los trucos que usan los que saben de dinero, a un precio justo.'
                        : 'No gurus, no thousand-dollar programs: the tricks people who know money use, at a fair price.'}
                </p>
            </section>

            <footer className="border-t border-kx-line">
                <div className="mx-auto flex max-w-6xl flex-col gap-3 px-5 py-8 text-xs text-kx-ink3 sm:flex-row sm:items-center sm:justify-between">
                    <p>{es ? 'KoreX es una herramienta educativa: todas las cifras son estimaciones, no asesoría financiera.' : 'KoreX is an educational tool: every figure is an estimate, not financial advice.'}</p>
                    <span className="flex gap-4">
                        <Link to="/terms" className="hover:text-kx-ink2">{es ? 'Términos' : 'Terms'}</Link>
                        <Link to="/privacy" className="hover:text-kx-ink2">{es ? 'Privacidad' : 'Privacy'}</Link>
                    </span>
                </div>
            </footer>

            <VelocityCalculatorModal open={calcOpen} onOpenChange={setCalcOpen} isEs={es} />
        </div>
    );
}
