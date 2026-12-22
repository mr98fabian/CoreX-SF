/**
 * The public FAQ (landing and /calculadora). One source for both the visible section
 * (FaqSection) and the FAQPage JSON-LD: Google requires the two texts to be identical.
 * Plain strings on purpose. Runs in Node (vite.config.ts): no browser, React or '@/' imports.
 */
import { ANNUAL_PRICE, TAX_QUALIFIER, TRIAL_DAYS } from '../lib/pricing';

export interface FaqItem {
    q: string;
    a: string;
}

/** Debts allowed on the free plan. Pinned to PLAN_LIMITS.starter by seo.test.ts. */
export const FREE_DEBT_LIMIT = 2;

export const FAQ: Record<'es' | 'en', FaqItem[]> = {
    es: [
        {
            q: '¿Qué deuda pago primero?',
            a: 'La que tiene el interés (APR) más alto, mientras pagas al menos el mínimo de todas las demás. Cada dólar extra va a la deuda que más te cuesta. Cuando la terminas, ese pago pasa a la siguiente.',
        },
        {
            q: '¿Qué es velocity banking?',
            a: 'Es una estrategia que usa una línea de crédito como cuenta de paso. Tu ingreso entra ahí y baja el saldo diario, que es sobre el que el banco cobra interés, y desde la línea haces pagos grandes a tus deudas. Solo tiene sentido si te sobra dinero cada mes y la línea cobra menos que la deuda que pagas. Para usar KoreX no necesitas una línea de crédito.',
        },
        {
            q: '¿Cuánto cuesta KoreX?',
            a: `Puedes empezar gratis con hasta ${FREE_DEBT_LIMIT} deudas. KoreX Anual cuesta $${ANNUAL_PRICE} USD al año ${TAX_QUALIFIER.es}, con ${TRIAL_DAYS} días de prueba, y se renueva cada año hasta que canceles. Si cancelas durante la prueba, no se cobra nada.`,
        },
        {
            q: '¿Necesito conectar mi banco?',
            a: 'No. Anotas a mano tus tarjetas, tus préstamos y tu cuenta de cheques, y KoreX arma tu plan con eso. KoreX no mueve tu dinero: cada pago lo haces tú.',
        },
        {
            q: '¿La calculadora es gratis?',
            a: 'Sí. No pide registro, correo ni tarjeta. El cálculo se hace en tu navegador y no guardamos tus números. La fecha y el ahorro que ves son estimaciones.',
        },
        {
            q: '¿Esto es asesoría financiera?',
            a: 'No. KoreX es una guía educativa para pagar tus propias deudas con tus propios números. Todas las cifras son estimaciones y la decisión siempre es tuya. Si tu caso es delicado, consulta a un profesional.',
        },
    ],
    en: [
        {
            q: 'Which debt do I pay first?',
            a: 'The one with the highest interest rate (APR), while you pay at least the minimum on all the others. Every extra dollar goes to the debt that costs you most. When it is paid off, that payment moves to the next one.',
        },
        {
            q: 'What is velocity banking?',
            a: 'It is a strategy that uses a line of credit as a pass-through account. Your income goes in and lowers the daily balance, which is what the bank charges interest on, and you make large payments to your debts from the line. It only makes sense if you have money left over each month and the line charges less than the debt you are paying. You do not need a line of credit to use KoreX.',
        },
        {
            q: 'How much does KoreX cost?',
            a: `You can start free with up to ${FREE_DEBT_LIMIT} debts. KoreX Annual costs $${ANNUAL_PRICE} USD a year ${TAX_QUALIFIER.en}, with a ${TRIAL_DAYS}-day trial, and renews every year until you cancel. If you cancel during the trial, nothing is charged.`,
        },
        {
            q: 'Do I need to connect my bank?',
            a: 'No. You enter your cards, loans and checking account by hand, and KoreX builds your plan from that. KoreX does not move your money: you make every payment yourself.',
        },
        {
            q: 'Is the calculator free?',
            a: 'Yes. No signup, email or card. The calculation runs in your browser and we do not store your numbers. The date and savings you see are estimates.',
        },
        {
            q: 'Is this financial advice?',
            a: 'No. KoreX is an educational guide to paying off your own debts with your own numbers. Every figure is an estimate and the decision is always yours. If your situation is complicated, talk to a professional.',
        },
    ],
};

/** FAQPage in Spanish, the language every public page is served in. */
export function faqStructuredData(): object {
    return {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        inLanguage: 'es',
        mainEntity: FAQ.es.map(({ q, a }) => ({
            '@type': 'Question',
            name: q,
            acceptedAnswer: { '@type': 'Answer', text: a },
        })),
    };
}
