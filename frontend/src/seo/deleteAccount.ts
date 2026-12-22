/**
 * The text of /eliminar-cuenta. One source for the React page (DeleteAccountInfoPage) and for the
 * HTML the build writes inside #root, which is what Google reads before running JavaScript: with an
 * empty body and little text the page was classified as a Soft 404 (misión 39).
 * Every claim mirrors backend/routers/account.py. Runs in Node (vite.config.ts): no browser, React
 * or '@/' imports.
 */
export interface DeleteAccountCopy {
    title: string;
    lead: string;
    steps: string[];
    sections: Array<{ heading: string; paragraphs: string[] }>;
    button: string;
    privacy: string;
    home: string;
}

export const DELETE_ACCOUNT: Record<'es' | 'en', DeleteAccountCopy> = {
    es: {
        title: 'Eliminar tu cuenta de KoreX',
        lead: 'Puedes eliminar tu cuenta y todos tus datos cuando quieras, desde la app o desde korexf.com. No tienes que escribirnos ni esperar una aprobación.',
        steps: ['Inicia sesión en KoreX.', 'Ve a Ajustes → Mi Cuenta.', 'Toca Eliminar mi cuenta y confirma.'],
        sections: [
            {
                heading: 'Cómo confirmas que eres tú',
                paragraphs: ['Si entras con correo y contraseña, te pedimos la contraseña. Si entras sin contraseña, por ejemplo con Google, escribes el correo de tu cuenta.'],
            },
            {
                heading: 'Qué datos se borran',
                paragraphs: [
                    'Se borran tus cuentas, deudas, pagos, metas, historial y conexiones con tu IA. También tus ajustes, los dispositivos que reciben avisos y tu acceso a KoreX.',
                    'Se borra al confirmar y es permanente: no hay forma de recuperarlo. Si algo falla en el proceso, no se borra nada y puedes intentarlo de nuevo.',
                ],
            },
            {
                heading: 'Qué pasa con tu suscripción',
                paragraphs: ['Si pagas una suscripción, cancélala en la tienda donde la compraste (Google Play o la web): eliminar la cuenta no la cancela. Los registros de esa compra los guarda la tienda.'],
            },
            {
                heading: 'Si no puedes entrar',
                paragraphs: ['Si olvidaste tu contraseña, restablécela desde la pantalla de inicio de sesión y después sigue los tres pasos.'],
            },
        ],
        button: 'Iniciar sesión para eliminar mi cuenta',
        privacy: 'Política de privacidad',
        home: 'Ir al inicio',
    },
    en: {
        title: 'Delete your KoreX account',
        lead: 'You can delete your account and all your data anytime, from the app or from korexf.com. You don\'t need to write to us or wait for approval.',
        steps: ['Sign in to KoreX.', 'Go to Settings → My Account.', 'Tap Delete my account and confirm.'],
        sections: [
            {
                heading: 'How you confirm it\'s you',
                paragraphs: ['If you sign in with an email and password, we ask for the password. If you sign in without one, for example with Google, you type your account\'s email.'],
            },
            {
                heading: 'What data is erased',
                paragraphs: [
                    'Your accounts, debts, payments, goals, history and AI connections are erased. So are your settings, the devices that get notices and your KoreX sign-in.',
                    'It\'s erased when you confirm, and it\'s permanent: there\'s no way to get it back. If something fails along the way, nothing is erased and you can try again.',
                ],
            },
            {
                heading: 'What happens to your subscription',
                paragraphs: ['If you pay for a subscription, cancel it in the store where you bought it (Google Play or the web): deleting the account doesn\'t cancel it. The store keeps the records of that purchase.'],
            },
            {
                heading: 'If you can\'t sign in',
                paragraphs: ['If you forgot your password, reset it from the sign-in screen and then follow the three steps.'],
            },
        ],
        button: 'Sign in to delete my account',
        privacy: 'Privacy policy',
        home: 'Go to the home page',
    },
};

/** Shared by the page and the built HTML, so the first paint already looks like the page. */
export const DELETE_ACCOUNT_CLASS = {
    page: 'kx-scope min-h-screen bg-kx-bg px-5 py-10',
    column: 'mx-auto max-w-md space-y-6',
    header: 'space-y-1.5',
    h1: 'text-2xl font-semibold text-kx-ink',
    lead: 'text-[14.5px] text-kx-ink2',
    steps: 'space-y-3',
    step: 'flex items-center gap-3 rounded-[20px] border border-kx-line bg-kx-surface p-[16px]',
    number: 'kx-num flex h-7 w-7 flex-none items-center justify-center rounded-full bg-kx-amber text-sm font-bold text-kx-on-amber',
    stepText: 'text-[15px] font-semibold text-kx-ink',
    section: 'space-y-1.5',
    h2: 'text-[16px] font-semibold text-kx-ink',
    text: 'text-[14px] leading-relaxed text-kx-ink2',
    button: 'kx-press block w-full rounded-xl bg-kx-amber py-3.5 text-center text-sm font-bold text-kx-on-amber',
    links: 'flex justify-center gap-6 text-[13.5px]',
    link: 'text-kx-ink2 underline underline-offset-4 hover:text-kx-ink',
};

/** Static twin of DeleteAccountInfoPage, in Spanish (the language every public page is served in). */
export function deleteAccountHtml(): string {
    const c = DELETE_ACCOUNT.es;
    const k = DELETE_ACCOUNT_CLASS;
    const steps = c.steps.map((s, i) => `<li class="${k.step}"><span class="${k.number}">${i + 1}</span><p class="${k.stepText}">${s}</p></li>`);
    const sections = c.sections.map(({ heading, paragraphs }) =>
        `<section class="${k.section}"><h2 class="${k.h2}">${heading}</h2>${paragraphs.map((p) => `<p class="${k.text}">${p}</p>`).join('')}</section>`);
    return [
        `<main class="${k.page}"><div class="${k.column}">`,
        `<header class="${k.header}"><h1 class="${k.h1}">${c.title}</h1><p class="${k.lead}">${c.lead}</p></header>`,
        `<ol class="${k.steps}">${steps.join('')}</ol>`,
        ...sections,
        `<a href="/login" class="${k.button}">${c.button}</a>`,
        `<nav class="${k.links}"><a href="/privacy" class="${k.link}">${c.privacy}</a><a href="/" class="${k.link}">${c.home}</a></nav>`,
        '</div></main>',
    ].join('\n');
}
