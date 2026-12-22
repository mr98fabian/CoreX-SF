/**
 * /eliminar-cuenta — public (no session): how to delete a KoreX account and its data. This is the
 * URL declared in Play Console (Data safety → account deletion). The button signs the user in and
 * lands them on Ajustes → Mi Cuenta, at the danger zone. Text and classes come from
 * seo/deleteAccount.ts, which also writes this page's static HTML at build time.
 */
import { Link, useNavigate } from 'react-router-dom';
import { useLanguage } from '@/contexts/LanguageContext';
import { useAuth } from '@/features/auth/AuthContext';
import { DELETE_ACCOUNT, DELETE_ACCOUNT_CLASS as k } from '@/seo/deleteAccount';
import { usePageSeo } from '@/seo/usePageSeo';
import { rememberReturnTo } from '@/lib/returnTo';

export const DELETE_TARGET = '/dashboard/settings/cuenta#eliminar';

export default function DeleteAccountInfoPage() {
    const { language } = useLanguage();
    usePageSeo('/eliminar-cuenta', language);
    const { user } = useAuth();
    const navigate = useNavigate();

    const go = () => {
        if (user) return navigate(DELETE_TARGET);
        rememberReturnTo(DELETE_TARGET);
        navigate('/login');
    };

    const copy = DELETE_ACCOUNT[language];
    return (
        <main className={k.page}>
            <div className={k.column}>
                <header className={k.header}>
                    <h1 className={k.h1}>{copy.title}</h1>
                    <p className={k.lead}>{copy.lead}</p>
                </header>
                <ol data-testid="delete-info-steps" className={k.steps}>
                    {copy.steps.map((text, i) => (
                        <li key={text} className={k.step}>
                            <span className={k.number}>{i + 1}</span>
                            <p className={k.stepText}>{text}</p>
                        </li>
                    ))}
                </ol>
                {copy.sections.map(({ heading, paragraphs }) => (
                    <section key={heading} className={k.section}>
                        <h2 className={k.h2}>{heading}</h2>
                        {paragraphs.map((p) => <p key={p} className={k.text}>{p}</p>)}
                    </section>
                ))}
                <button type="button" data-testid="delete-info-go" onClick={go} className={k.button}>
                    {copy.button}
                </button>
                <nav className={k.links}>
                    <Link to="/privacy" className={k.link}>{copy.privacy}</Link>
                    <Link to="/" className={k.link}>{copy.home}</Link>
                </nav>
            </div>
        </main>
    );
}
