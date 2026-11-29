import { useState, type FormEvent, type ReactNode } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff } from 'lucide-react';
import { useAuth } from './AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePageTitle } from '@/hooks/usePageTitle';
import LoadingScreen from '@/components/LoadingScreen';
import { RESET_PASSWORD_COPY, type ResetPasswordCopy } from './resetPasswordCopy';

const MIN_LENGTH = 6; // Supabase Auth default minimum, same rule as sign-up

interface FieldErrors { password?: string; confirm?: string }

function validateNewPassword(password: string, confirm: string, c: ResetPasswordCopy): FieldErrors {
    const errors: FieldErrors = {};
    if (!password) errors.password = c.errPasswordRequired;
    else if (password.length < MIN_LENGTH) errors.password = c.errPasswordMin;
    if (!confirm) errors.confirm = c.errConfirmPassword;
    else if (password && confirm !== password) errors.confirm = c.errPasswordsMismatch;
    return errors;
}

function errorMessage(err: unknown, c: ResetPasswordCopy): string {
    const e = err as { code?: string; message?: string } | null;
    const code = e?.code ?? '';
    const msg = (e?.message ?? '').toLowerCase();
    if (code === 'same_password' || msg.includes('different from the old')) return c.errSamePassword;
    if (code === 'weak_password' || msg.includes('weak')) return c.errWeakPassword;
    return c.errFailed;
}

function Shell({ children }: { children: ReactNode }) {
    return (
        <div className="h-[100dvh] overflow-y-auto overflow-x-hidden bg-[#060810]">
            <div className="min-h-full flex items-center justify-center px-6 py-4">
                <div className="w-full max-w-[380px] sm:max-w-md">
                    <div className="mb-5 flex items-center justify-center gap-3">
                        <img src="/korex-isotipo.svg" alt="" aria-hidden="true" className="h-12 w-12" />
                        <span className="font-editorial text-[26px] text-kx-ink">KoreX</span>
                    </div>
                    <div className="bg-kx-raised border border-kx-line rounded-2xl p-5 sm:p-6">{children}</div>
                </div>
            </div>
        </div>
    );
}

function PasswordField({ id, label, value, onChange, error, show, onToggle, c }: {
    id: string; label: string; value: string; onChange: (v: string) => void; error?: string;
    show: boolean; onToggle: () => void; c: ResetPasswordCopy;
}) {
    return (
        <div>
            <label htmlFor={id} className="block text-sm font-medium text-kx-ink2 mb-1.5">{label}</label>
            <div className="relative">
                <input
                    id={id}
                    type={show ? 'text' : 'password'}
                    value={value}
                    onChange={(e) => onChange(e.target.value)}
                    autoComplete="new-password"
                    aria-invalid={error ? true : undefined}
                    className={`w-full px-4 py-3 pr-12 bg-kx-raised border rounded-xl text-kx-ink placeholder:text-kx-ink3 outline-none transition-colors ${error
                        ? 'border-[color-mix(in_srgb,var(--kx-debt)_50%,transparent)] focus:ring-2 focus:ring-kx-debt'
                        : 'border-kx-line focus:border-[color-mix(in_srgb,var(--kx-amber)_60%,transparent)] focus:ring-2 focus:ring-kx-amber'}`}
                />
                <button
                    type="button"
                    onClick={onToggle}
                    aria-label={show ? c.hide : c.show}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-kx-ink2 hover:text-kx-ink transition-colors"
                >
                    {show ? <EyeOff className="w-5 h-5" strokeWidth={2} /> : <Eye className="w-5 h-5" strokeWidth={2} />}
                </button>
            </div>
            {error && <p className="mt-1 text-xs text-kx-debt">{error}</p>}
        </div>
    );
}

/** Public route reached from the password-reset e-mail: set the new password, then go to the plan. */
export default function ResetPasswordPage() {
    const { language } = useLanguage();
    const c = RESET_PASSWORD_COPY[language === 'en' ? 'en' : 'es'];
    usePageTitle(c.pageTitle);
    const { session, loading, updatePassword } = useAuth();
    const navigate = useNavigate();

    const [password, setPassword] = useState('');
    const [confirm, setConfirm] = useState('');
    const [show, setShow] = useState(false);
    const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
    const [error, setError] = useState('');
    const [saving, setSaving] = useState(false);

    if (loading) return <LoadingScreen />;

    if (!session) {
        return (
            <Shell>
                <div className="text-center" data-testid="reset-invalid">
                    <h1 className="text-xl font-bold text-kx-ink">{c.invalidTitle}</h1>
                    <p className="text-kx-ink2 text-sm mt-2">{c.invalidLead}</p>
                    <Link
                        to="/login"
                        className="mt-6 inline-flex w-full min-h-[52px] items-center justify-center rounded-xl font-semibold text-sm bg-kx-amber text-kx-on-amber transition-transform duration-200 active:scale-[0.98]"
                    >
                        {c.requestNew}
                    </Link>
                </div>
            </Shell>
        );
    }

    const handleSubmit = async (e: FormEvent) => {
        e.preventDefault();
        setError('');
        const errors = validateNewPassword(password, confirm, c);
        setFieldErrors(errors);
        if (errors.password || errors.confirm) return;
        setSaving(true);
        try {
            await updatePassword(password);
            navigate('/dashboard', { replace: true });
        } catch (err) {
            setError(errorMessage(err, c));
            setSaving(false);
        }
    };

    return (
        <Shell>
            <div className="text-center mb-6">
                <h1 className="text-xl font-bold text-kx-ink">{c.title}</h1>
                <p className="text-kx-ink2 text-sm mt-1">{c.lead}</p>
            </div>
            {error && (
                <div role="alert" data-testid="reset-error" className="mb-4 px-4 py-3 rounded-lg bg-[color-mix(in_srgb,var(--kx-debt)_10%,transparent)] border border-[color-mix(in_srgb,var(--kx-debt)_20%,transparent)] text-kx-debt text-sm">
                    {error}
                </div>
            )}
            <form onSubmit={handleSubmit} className="space-y-4" noValidate data-testid="reset-form">
                <PasswordField
                    id="new-password" label={c.password} value={password} error={fieldErrors.password}
                    onChange={(v) => { setPassword(v); setFieldErrors((f) => ({ ...f, password: undefined })); }}
                    show={show} onToggle={() => setShow((s) => !s)} c={c}
                />
                <PasswordField
                    id="confirm-password" label={c.confirmPassword} value={confirm} error={fieldErrors.confirm}
                    onChange={(v) => { setConfirm(v); setFieldErrors((f) => ({ ...f, confirm: undefined })); }}
                    show={show} onToggle={() => setShow((s) => !s)} c={c}
                />
                <button
                    type="submit"
                    disabled={saving}
                    data-testid="reset-submit"
                    className="w-full min-h-[52px] rounded-xl font-semibold text-sm bg-kx-amber text-kx-on-amber transition-transform duration-200 active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    {saving ? c.saving : c.save}
                </button>
            </form>
        </Shell>
    );
}
