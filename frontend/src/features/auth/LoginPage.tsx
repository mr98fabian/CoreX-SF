import { useState, useMemo, useEffect } from 'react';
import { Navigate, Link } from 'react-router-dom';
import { Capacitor } from '@capacitor/core';
import { returnToOr } from '@/lib/returnTo';
import { preloadDashboard } from '@/lib/preloadRoutes';
import { isAppleCanceled, isAppleLoginOffered } from '@/lib/appleAuth';
import { useAuth } from './AuthContext';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useLanguage } from '@/contexts/LanguageContext';
import { LOGIN_COPY, type LoginCopy } from './loginCopy';
import { CopperLine } from '@/components/kx';

// ──────────────────────────────────────────────
// Password Requirements
// ──────────────────────────────────────────────

interface Requirement {
    label: string;
    met: boolean;
}

function getPasswordRequirements(password: string, c: LoginCopy): Requirement[] {
    return [
        { label: c.reqLength, met: password.length >= 6 },
        { label: c.reqUpper, met: /[A-Z]/.test(password) },
        { label: c.reqLower, met: /[a-z]/.test(password) },
        { label: c.reqNumber, met: /\d/.test(password) },
        { label: c.reqSpecial, met: /[^A-Za-z0-9]/.test(password) },
    ];
}

type StrengthLevel = 'empty' | 'weak' | 'fair' | 'good' | 'strong';

interface StrengthResult {
    level: StrengthLevel;
    score: number;
    label: string;
    color: string;
}

function getPasswordStrength(password: string, c: LoginCopy): StrengthResult {
    if (!password) return { level: 'empty', score: 0, label: '', color: '' };
    const reqs = getPasswordRequirements(password, c);
    const metCount = reqs.filter(r => r.met).length;
    const clamped = Math.max(1, Math.min(4, Math.ceil((metCount / reqs.length) * 4)));

    const map: Record<number, Omit<StrengthResult, 'score'>> = {
        1: { level: 'weak', label: c.strength.weak, color: '#ef4444' },
        2: { level: 'fair', label: c.strength.fair, color: '#f97316' },
        3: { level: 'good', label: c.strength.good, color: '#eab308' },
        4: { level: 'strong', label: c.strength.strong, color: '#22c55e' },
    };
    return { ...map[clamped], score: clamped };
}

// ──────────────────────────────────────────────
// Validation
// ──────────────────────────────────────────────

interface ValidationErrors {
    email?: string;
    confirmEmail?: string;
    password?: string;
    confirmPassword?: string;
    fullName?: string;
    terms?: string;
}

function validateForm(
    mode: 'signin' | 'signup',
    fields: {
        email: string; confirmEmail: string;
        password: string; confirmPassword: string;
        fullName: string; acceptedTerms: boolean;
    },
    c: LoginCopy,
): ValidationErrors {
    const errors: ValidationErrors = {};
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!fields.email.trim()) {
        errors.email = c.errEmailRequired;
    } else if (!emailRegex.test(fields.email)) {
        errors.email = c.errEmailFormat;
    }

    if (!fields.password) {
        errors.password = c.errPasswordRequired;
    } else if (fields.password.length < 6) {
        errors.password = c.errPasswordMin;
    }

    if (mode === 'signup') {
        if (!fields.fullName.trim()) {
            errors.fullName = c.errNameRequired;
        } else if (fields.fullName.trim().length < 2) {
            errors.fullName = c.errNameMin;
        }

        if (!fields.confirmEmail.trim()) {
            errors.confirmEmail = c.errConfirmEmail;
        } else if (fields.confirmEmail !== fields.email) {
            errors.confirmEmail = c.errEmailsMismatch;
        }

        if (!fields.confirmPassword) {
            errors.confirmPassword = c.errConfirmPassword;
        } else if (fields.confirmPassword !== fields.password) {
            errors.confirmPassword = c.errPasswordsMismatch;
        }

        if (!fields.acceptedTerms) {
            errors.terms = c.errTerms;
        }
    }

    return errors;
}

// ──────────────────────────────────────────────
// Input Component
// ──────────────────────────────────────────────

function FormInput({
    id, label, type = 'text', value, onChange, placeholder, error, autoComplete,
    children,
}: {
    id: string; label: string; type?: string;
    value: string; onChange: (v: string) => void;
    placeholder?: string; error?: string; autoComplete?: string;
    children?: React.ReactNode;
}) {
    return (
        <div>
            <label htmlFor={id} className="block text-sm font-medium text-kx-ink2 mb-1.5">
                {label}
            </label>
            <div className="relative">
                <input
                    id={id}
                    type={type}
                    value={value}
                    onChange={(e) => onChange(e.target.value)}
                    placeholder={placeholder}
                    autoComplete={autoComplete}
                    className={`w-full px-4 py-3 bg-kx-raised border rounded-xl text-kx-ink placeholder:text-kx-ink3 outline-none transition-all
 ${error
 ? 'border-[color-mix(in_srgb,var(--kx-debt)_50%,transparent)] focus:ring-2 focus:ring-kx-debt'
 : 'border-kx-line focus:border-[color-mix(in_srgb,var(--kx-amber)_60%,transparent)] focus:ring-2 focus:ring-kx-amber'
 } ${children ? 'pr-12' : ''}`}
                />
                {children}
            </div>
            {error && <p className="mt-1 text-xs text-kx-debt">{error}</p>}
        </div>
    );
}

// ──────────────────────────────────────────────
// Login Page
// ──────────────────────────────────────────────

type ViewState = 'signin' | 'signup' | 'forgot' | 'success';

export default function LoginPage() {
    const { t, language } = useLanguage();
    const c = LOGIN_COPY[language === 'en' ? 'en' : 'es'];
    // Back from Mi Cuenta → Eliminar para siempre (features/settings/MyAccountPage)
    const accountDeleted = new URLSearchParams(window.location.search).get('cuenta') === 'eliminada';
    usePageTitle(t('nav.signIn'));
    useEffect(preloadDashboard, []); // the panel's code is ready by the time sign-in succeeds
    const { user, loading, signInWithGoogle, signInWithApple, signInWithPassword, signUp, resetPassword, signInAsDemo } = useAuth();

    const [view, setView] = useState<ViewState>('signin');
    const [email, setEmail] = useState('');
    const [confirmEmail, setConfirmEmail] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [fullName, setFullName] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);
    const [acceptedTerms, setAcceptedTerms] = useState(false);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [isGoogleLoading, setIsGoogleLoading] = useState(false);
    const [isAppleLoading, setIsAppleLoading] = useState(false);
    const [isDemoLoading, setIsDemoLoading] = useState(false);
    const [error, setError] = useState('');
    const [successMessage, setSuccessMessage] = useState('');
    const [fieldErrors, setFieldErrors] = useState<ValidationErrors>({});

    const strength = useMemo(() => getPasswordStrength(password, c), [password, c]);
    const requirements = useMemo(() => getPasswordRequirements(password, c), [password, c]);

    if (user && !loading) return <Navigate to={returnToOr('/dashboard')} replace />; // back to an assistant's consent if one sent us

    const clearForm = () => {
        setEmail(''); setConfirmEmail('');
        setPassword(''); setConfirmPassword('');
        setFullName(''); setAcceptedTerms(false);
        setError(''); setSuccessMessage('');
        setFieldErrors({});
    };

    const switchView = (v: ViewState) => { clearForm(); setView(v); };

    const clearFieldError = (field: keyof ValidationErrors) =>
        setFieldErrors(prev => ({ ...prev, [field]: undefined }));

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setSuccessMessage('');

        // Forgot password flow
        if (view === 'forgot') {
            if (!email.trim()) {
                setFieldErrors({ email: c.errEmailRequired });
                return;
            }
            setIsSubmitting(true);
            try {
                await resetPassword(email);
                setSuccessMessage(c.resetSent);
            } catch (err: unknown) {
                setError(err instanceof Error ? err.message : c.resetFailed);
            } finally {
                setIsSubmitting(false);
            }
            return;
        }

        // Validate
        const mode = view === 'signin' ? 'signin' : 'signup';
        const errors = validateForm(mode, {
            email, confirmEmail, password, confirmPassword, fullName, acceptedTerms,
        }, c);
        if (Object.keys(errors).length > 0) {
            setFieldErrors(errors);
            return;
        }
        setFieldErrors({});
        setIsSubmitting(true);

        try {
            if (view === 'signin') {
                await signInWithPassword(email, password);
            } else {
                const { confirmEmail: needsConfirmation } = await signUp(email, password, fullName);
                if (needsConfirmation) {
                    setView('success');
                }
            }
        } catch (err: unknown) {
            const message = err instanceof Error ? err.message : c.unexpected;
            if (message.includes('Invalid login credentials')) {
                setError(c.invalidCredentials);
            } else if (message.includes('already registered')) {
                setError(c.alreadyRegistered);
            } else {
                setError(message);
            }
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleGoogleLogin = async () => {
        setIsGoogleLoading(true);
        setError('');
        try {
            await signInWithGoogle();
        } catch (err) {
            const msg = err instanceof Error ? err.message : '';
            if (msg.includes('redirect') || msg.includes('callback')) {
                setError(c.googleRedirect);
            } else if (msg.includes('provider') || msg.includes('not enabled')) {
                setError(c.googleNotConfigured);
            } else {
                setError(msg || c.googleFailed);
            }
            setIsGoogleLoading(false);
        }
    };

    // App Review 4.8: ofrecer Google obliga a ofrecer Apple. Shown on native iOS only; web
    // stays hidden until the Supabase Apple provider exists (VITE_APPLE_WEB_LOGIN, see
    // isAppleLoginOffered) and the Android (Play) build keeps only Google + correo.
    // Closing Apple's sheet is not an error.
    const showApple = isAppleLoginOffered(Capacitor.isNativePlatform(), Capacitor.getPlatform());
    const handleAppleLogin = async () => {
        setIsAppleLoading(true);
        setError('');
        try {
            await signInWithApple();
        } catch (err) {
            if (!isAppleCanceled(err)) {
                const msg = err instanceof Error ? err.message : '';
                if (msg.includes('provider') || msg.includes('not enabled')) {
                    setError(c.appleNotConfigured);
                } else {
                    setError(msg || c.appleFailed);
                }
            }
        } finally {
            setIsAppleLoading(false);
        }
    };

    const handleDemoLogin = async () => {
        setIsDemoLoading(true);
        setError('');
        try {
            await signInAsDemo();
            // Fire-and-forget seed — uses raw fetch (NOT apiFetch) to avoid
            // the 401 auto-signout handler which would kill the demo session.
            const apiBase = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8001' : '');
            fetch(`${apiBase}/api/demo/seed`, {
                method: 'POST',
                headers: {
                    'Authorization': 'Bearer demo-stress-test-token',
                    'Content-Type': 'application/json',
                },
            }).catch(() => { /* non-blocking — dashboard still loads with existing data */ });
        } catch (err) {
            setError(err instanceof Error ? err.message : c.demoFailed);
            setIsDemoLoading(false);
        }
    };

    if (loading) {
        return (
            <div className="kx-scope h-[100dvh] flex items-center justify-center">
                <div className="h-8 w-8 animate-spin rounded-full border-2 border-kx-amber border-t-transparent" />
            </div>
        );
    }

    // ── Animated Success State ──
    if (view === 'success') {
        return (
            <div className="h-[100dvh] flex items-center justify-center bg-kx-raised relative overflow-hidden px-4">
                <Styles />
                <div className="relative z-10 w-full max-w-md text-center animate-slide-in">
                    <div className="bg-kx-raised border border-kx-line rounded-2xl shadow-2xl p-10">
                        {/* Animated Checkmark */}
                        <div className="mx-auto w-20 h-20 rounded-full bg-[color-mix(in_srgb,var(--kx-paid)_10%,transparent)] border-2 border-kx-paid flex items-center justify-center mb-6 animate-success-pop">
                            <svg className="w-10 h-10 text-kx-paid" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" className="animate-check-draw" />
                            </svg>
                        </div>
                        <h2 data-testid="signup-success" className="text-2xl font-bold text-kx-ink mb-2">{c.createdTitle}</h2>
                        <p className="text-kx-ink2 mb-2">
                            {c.createdSent}
                        </p>
                        <p className="text-kx-amber font-mono text-sm mb-6 break-all">{email}</p>
                        <p className="text-kx-ink3 text-sm mb-8">
                            {c.createdHint}
                        </p>
                        <button
                            onClick={() => switchView('signin')}
                            className="w-full py-3 rounded-xl font-semibold text-sm
                                bg-kx-amber text-kx-on-amber
                                  hover:shadow-lg 
                                active:scale-[0.98] transition-all duration-300"
                        >
                            {c.goToSignIn}
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    // ── Eye Toggle Button ──
    const EyeToggle = ({ show, onToggle }: { show: boolean; onToggle: () => void }) => (
        <button
            type="button"
            onClick={onToggle}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-kx-ink2 hover:text-kx-ink transition-colors"
            tabIndex={-1}
        >
            {show ? (
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
                </svg>
            ) : (
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
            )}
        </button>
    );

    return (
        <div className="h-[100dvh] overflow-y-auto overflow-x-hidden bg-[#060810] relative">
            <Styles />

            {/* min-h-full centers when content fits (sign in / forgot — no scroll),
                and allows scrolling only when it overflows (sign up has many fields). */}
            <div className="relative min-h-full flex items-center justify-center px-6 py-4">
            <div className="relative z-10 w-full max-w-[380px] sm:max-w-md">
                {/* Misión 19 (§6.1): logo 48 px + name, the copper line already open as the horizon,
                    one sentence. No hero number on this screen. */}
                <div className="mb-5 space-y-4" data-testid="login-head">
                    <div className="flex items-center justify-center gap-3">
                        <img src="/korex-isotipo.svg" alt="" aria-hidden="true" className="h-12 w-12" data-testid="login-logo" />
                        <span className="font-editorial text-[26px] text-kx-ink">KoreX</span>
                    </div>
                    <CopperLine done={1} label={c.tagline} />
                    <p className="kx-screen-title text-center text-kx-ink" data-testid="login-tagline">{c.tagline}</p>
                </div>

                {/* Card */}
                <div className="bg-kx-raised border border-kx-line rounded-2xl shadow-2xl p-5 sm:p-6">
                    {/* Tabs */}
                    {view !== 'forgot' && (
                        <div className="flex bg-kx-raised rounded-xl p-1 mb-6">
                            {(['signin', 'signup'] as const).map((tab) => (
                                <button
                                    key={tab}
                                    type="button"
                                    onClick={() => switchView(tab)}
                                    data-testid={tab === 'signin' ? 'auth-tab-signin' : 'auth-tab-signup'}
                                    className={`flex-1 min-h-[44px] rounded-lg text-sm font-medium transition-colors duration-300 ${view === tab
 ? 'bg-kx-surface2 text-kx-ink'
 : 'text-kx-ink2 hover:text-kx-ink'
 }`}
                                >
                                    {tab === 'signin' ? c.tabSignIn : c.tabSignUp}
                                </button>
                            ))}
                        </div>
                    )}

                    {/* Forgot Header */}
                    {view === 'forgot' && (
                        <div className="text-center mb-6 animate-slide-in">
                            <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-[color-mix(in_srgb,var(--kx-amber)_10%,transparent)] mb-3">
                                <svg className="w-6 h-6 text-kx-amber" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                                    <path strokeLinecap="round" strokeLinejoin="round" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
                                </svg>
                            </div>
                            <h2 className="text-xl font-bold text-kx-ink ">{c.resetTitle}</h2>
                            <p className="text-kx-ink2 text-sm mt-1">{c.resetLead}</p>
                        </div>
                    )}

                    {/* Messages */}
                    {accountDeleted && (
                        <div data-testid="account-deleted" className="mb-4 px-4 py-3 rounded-lg border border-kx-line text-kx-ink text-sm">
                            {t('account.deleted')}
                        </div>
                    )}
                    {successMessage && (
                        <div className="mb-4 px-4 py-3 rounded-lg bg-[color-mix(in_srgb,var(--kx-paid)_10%,transparent)] border border-[color-mix(in_srgb,var(--kx-paid)_20%,transparent)] text-kx-paid text-sm animate-slide-in">
                            {successMessage}
                        </div>
                    )}
                    {error && (
                        <div data-testid="auth-error" className="mb-4 px-4 py-3 rounded-lg bg-[color-mix(in_srgb,var(--kx-debt)_10%,transparent)] border border-[color-mix(in_srgb,var(--kx-debt)_20%,transparent)] text-kx-debt text-sm animate-slide-in">
                            {error}
                        </div>
                    )}

                    {/* Form */}
                    <form onSubmit={handleSubmit} className="space-y-4 animate-slide-in" key={view}>
                        {/* Full Name — sign up */}
                        {view === 'signup' && (
                            <FormInput
                                id="fullName" label={c.fullName} value={fullName}
                                onChange={(v) => { setFullName(v); clearFieldError('fullName'); }}
                                placeholder={c.fullNamePlaceholder} error={fieldErrors.fullName}
                            />
                        )}

                        {/* Email */}
                        <FormInput
                            id="email" label={c.email} type="email" value={email}
                            onChange={(v) => { setEmail(v); clearFieldError('email'); }}
                            placeholder={c.emailPlaceholder} error={fieldErrors.email}
                            autoComplete="email"
                        />

                        {/* Confirm Email — sign up */}
                        {view === 'signup' && (
                            <FormInput
                                id="confirmEmail" label={c.confirmEmail} type="email" value={confirmEmail}
                                onChange={(v) => { setConfirmEmail(v); clearFieldError('confirmEmail'); }}
                                placeholder={c.emailPlaceholder} error={fieldErrors.confirmEmail}
                                autoComplete="off"
                            />
                        )}

                        {/* Password (hidden on forgot) */}
                        {view !== 'forgot' && (
                            <>
                                <FormInput
                                    id="password" label={c.password}
                                    type={showPassword ? 'text' : 'password'}
                                    value={password}
                                    onChange={(v) => { setPassword(v); clearFieldError('password'); }}
                                    placeholder="••••••••" error={fieldErrors.password}
                                    autoComplete={view === 'signup' ? 'new-password' : 'current-password'}
                                >
                                    <EyeToggle show={showPassword} onToggle={() => setShowPassword(!showPassword)} />
                                </FormInput>

                                {/* Password Requirements — sign up */}
                                {view === 'signup' && password.length > 0 && (
                                    <div className="animate-slide-in space-y-2">
                                        {/* Strength Bar */}
                                        <div className="flex gap-1.5">
                                            {[1, 2, 3, 4].map((i) => (
                                                <div
                                                    key={i}
                                                    className="h-1.5 flex-1 rounded-full transition-all duration-500"
                                                    style={{
                                                        backgroundColor: i <= strength.score ? strength.color : 'rgb(51 65 85 / 0.6)',
                                                    }}
                                                />
                                            ))}
                                        </div>
                                        <div className="flex items-center justify-between">
                                            <span className="text-xs font-medium" style={{ color: strength.color }}>
                                                {strength.label}
                                            </span>
                                        </div>

                                        {/* Requirements Checklist */}
                                        <div className="grid grid-cols-1 gap-1 pt-1">
                                            {requirements.map((req) => (
                                                <div key={req.label} className="flex items-center gap-2 text-xs">
                                                    {req.met ? (
                                                        <svg className="w-3.5 h-3.5 text-kx-paid flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="3">
                                                            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                                                        </svg>
                                                    ) : (
                                                        <svg className="w-3.5 h-3.5 text-kx-ink3 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="3">
                                                            <circle cx="12" cy="12" r="9" />
                                                        </svg>
                                                    )}
                                                    <span className={req.met ? 'text-kx-paid' : 'text-kx-ink3'}>
                                                        {req.label}
                                                    </span>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}

                                {/* Confirm Password — sign up */}
                                {view === 'signup' && (
                                    <FormInput
                                        id="confirmPassword" label={c.confirmPassword}
                                        type={showConfirmPassword ? 'text' : 'password'}
                                        value={confirmPassword}
                                        onChange={(v) => { setConfirmPassword(v); clearFieldError('confirmPassword'); }}
                                        placeholder="••••••••" error={fieldErrors.confirmPassword}
                                        autoComplete="new-password"
                                    >
                                        <EyeToggle show={showConfirmPassword} onToggle={() => setShowConfirmPassword(!showConfirmPassword)} />
                                    </FormInput>
                                )}
                            </>
                        )}

                        {/* Forgot link — sign in */}
                        {view === 'signin' && (
                            <div className="text-right">
                                <button type="button" onClick={() => switchView('forgot')}
                                    className="text-sm text-kx-amber hover:text-kx-amber transition-colors">
                                    {c.forgot}
                                </button>
                            </div>
                        )}

                        {/* Terms — sign up */}
                        {view === 'signup' && (
                            <div className="pt-1">
                                <label className="flex items-start gap-3 cursor-pointer group">
                                    <div className="relative mt-0.5">
                                        <input
                                            type="checkbox"
                                            checked={acceptedTerms}
                                            onChange={(e) => { setAcceptedTerms(e.target.checked); clearFieldError('terms'); }}
                                            data-testid="signup-terms"
                                            className="sr-only peer"
                                        />
                                        <div className={`w-5 h-5 rounded-md border-2 transition-all duration-200
 flex items-center justify-center
 ${acceptedTerms
 ? 'bg-kx-amber border-kx-amber'
 : fieldErrors.terms
 ? 'border-[color-mix(in_srgb,var(--kx-debt)_50%,transparent)] bg-transparent'
 : 'border-kx-line bg-transparent group-hover:border-kx-line'
 }`}>
                                            {acceptedTerms && (
                                                <svg className="w-3 h-3 text-kx-ink" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="3">
                                                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                                                </svg>
                                            )}
                                        </div>
                                    </div>
                                    <span className="text-sm text-kx-ink2 leading-tight">
                                        {c.agreePrefix}
                                        <Link to="/terms" target="_blank" className="text-kx-amber hover:text-kx-amber underline underline-offset-2">
                                            {c.terms}
                                        </Link>
                                        {c.and}
                                        <Link to="/privacy" target="_blank" className="text-kx-amber hover:text-kx-amber underline underline-offset-2">
                                            {c.privacy}
                                        </Link>
                                    </span>
                                </label>
                                {fieldErrors.terms && (
                                    <p className="mt-1.5 text-xs text-kx-debt ml-8">{fieldErrors.terms}</p>
                                )}
                            </div>
                        )}

                        {/* Submit */}
                        <button
                            type="submit"
                            disabled={isSubmitting}
                            data-testid="login-submit"
                            className="w-full min-h-[52px] rounded-xl font-semibold text-sm transition-all duration-300
                                bg-kx-amber text-kx-on-amber
                                  hover:shadow-lg 
                                active:scale-[0.98]
                                disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:shadow-none"
                        >
                            {isSubmitting ? (
                                <span className="inline-flex items-center gap-2">
                                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-kx-line border-t-transparent" />
                                    {view === 'forgot' ? c.sending : view === 'signup' ? c.creating : c.signingIn}
                                </span>
                            ) : (
                                view === 'forgot' ? c.sendReset : view === 'signup' ? c.createAccount : c.signIn
                            )}
                        </button>

                        {view === 'signin' && (
                            <button type="button" onClick={handleDemoLogin} disabled={isDemoLoading || isSubmitting} data-testid="login-demo"
                                className="w-full min-h-[52px] rounded-xl border border-kx-line text-sm font-semibold text-kx-ink transition-colors hover:border-kx-ink3 disabled:opacity-50 disabled:cursor-not-allowed">
                                {isDemoLoading ? c.loading : c.tryDemo}
                            </button>
                        )}

                        {/* Back — forgot */}
                        {view === 'forgot' && (
                            <button type="button" onClick={() => switchView('signin')}
                                className="w-full text-sm text-kx-ink3 hover:text-kx-ink transition-colors py-2">
                                {c.backToSignIn}
                            </button>
                        )}
                    </form>

                    {/* Divider + Google */}
                    {view !== 'forgot' && (
                        <>
                            <div className="flex items-center gap-4 my-6">
                                <div className="flex-1 h-px bg-kx-raised" />
                                <span className="text-xs text-kx-ink3 uppercase tracking-wider">{c.or}</span>
                                <div className="flex-1 h-px bg-kx-raised" />
                            </div>
                            {showApple && (
                                <button
                                    type="button"
                                    onClick={handleAppleLogin}
                                    disabled={isAppleLoading || isGoogleLoading || isSubmitting}
                                    data-testid="login-apple"
                                    className="w-full flex items-center justify-center gap-3 py-3 mb-3 rounded-xl
                                        bg-white text-black text-sm font-medium
                                        hover:bg-white/90 transition-all duration-300
                                        active:scale-[0.98]
                                        disabled:opacity-50 disabled:cursor-not-allowed"
                                >
                                    {isAppleLoading ? (
                                        <span className="h-5 w-5 animate-spin rounded-full border-2 border-black/30 border-t-transparent" />
                                    ) : (
                                        // Apple's official mark (Sign in with Apple white button style)
                                        <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                                            <path d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.033 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.56-1.702" />
                                        </svg>
                                    )}
                                    {c.apple}
                                </button>
                            )}
                            <button
                                type="button"
                                onClick={handleGoogleLogin}
                                disabled={isGoogleLoading || isAppleLoading || isSubmitting}
                                className="w-full flex items-center justify-center gap-3 py-3 rounded-xl
                                    bg-kx-raised border border-kx-line text-kx-ink text-sm font-medium
                                    hover:bg-kx-raised hover:border-kx-line transition-all duration-300
                                    active:scale-[0.98]
                                    disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                {isGoogleLoading ? (
                                    <span className="h-5 w-5 animate-spin rounded-full border-2 border-kx-line border-t-transparent" />
                                ) : (
                                    <svg className="w-5 h-5" viewBox="0 0 24 24">
                                        <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 01-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" />
                                        <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                                        <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
                                        <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
                                    </svg>
                                )}
                                {c.google}
                            </button>

                        </>
                    )}
                </div>

                {/* Footer */}
                <div className="text-center mt-6">
                    <p className="text-xs text-kx-ink3 flex items-center justify-center gap-1.5">
                        <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                            <path d="M7 11V7a5 5 0 0110 0v4" />
                        </svg>
                        {c.secured}
                    </p>
                    <p className="text-xs text-kx-ink3 mt-2 flex items-center justify-center gap-1.5">
                        {c.version}
                    </p>
                </div>
            </div>
            </div>
        </div>
    );
}

// ── Shared Components ──

function Styles() {
    return (
        <style>{`
 @keyframes float {
 0%, 100% { transform: translateY(0) scale(1); }
 50% { transform: translateY(-20px) scale(1.05); }
 }
 @keyframes slideIn {
 from { opacity: 0; transform: translateY(12px); }
 to { opacity: 1; transform: translateY(0); }
 }
 @keyframes successPop {
 0% { transform: scale(0); opacity: 0; }
 50% { transform: scale(1.2); }
 100% { transform: scale(1); opacity: 1; }
 }
 @keyframes checkDraw {
 from { stroke-dashoffset: 24; }
 to { stroke-dashoffset: 0; }
 }
 .animate-slide-in { animation: slideIn 0.3s ease-out; }
 .animate-splash-in {
 opacity: 0;
 animation: splashIn 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
 }
 @keyframes splashIn {
 from { opacity: 0; transform: translateY(-20px) scale(0.85); filter: blur(8px); }
 to { opacity: 1; transform: translateY(0) scale(1); filter: blur(0); }
 }
 .animate-success-pop { animation: successPop 0.5s cubic-bezier(0.34, 1.56, 0.64, 1) forwards; }
 .animate-check-draw {
 stroke-dasharray: 24;
 stroke-dashoffset: 24;
 animation: checkDraw 0.4s ease-out 0.3s forwards;
 }
 `}</style>
    );
}
