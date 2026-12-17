import { useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useLanguage } from '@/contexts/LanguageContext';

/** The password step-up before minting a kx_ token (see hooks/useMintToken). */
export function StepUpPassword({ onConfirm, onCancel, busy }: {
    onConfirm: (password: string) => void;
    onCancel: () => void;
    busy: boolean;
}) {
    const { t } = useLanguage();
    const [password, setPassword] = useState('');
    return (
        <form data-testid="token-step-up" className="space-y-3 rounded-xl border border-kx-line p-4"
            onSubmit={(e) => { e.preventDefault(); if (password) onConfirm(password); }}>
            <p className="flex items-center gap-2 text-sm font-semibold text-kx-ink">
                <ShieldCheck className="h-4 w-4 flex-none text-kx-amber" />{t('connect.stepup.title')}
            </p>
            <p className="text-xs text-kx-ink2">{t('connect.stepup.why')}</p>
            <div className="space-y-1.5">
                <Label htmlFor="token-step-up-password">{t('connect.stepup.password')}</Label>
                <Input id="token-step-up-password" type="password" autoComplete="current-password" autoFocus
                    value={password} onChange={(e) => setPassword(e.target.value)} />
            </div>
            <p className="text-xs text-kx-ink3">{t('connect.stepup.social')}</p>
            <div className="flex flex-wrap gap-2">
                <Button type="submit" variant="premium" disabled={busy || !password}>{t('connect.stepup.confirm')}</Button>
                <Button type="button" variant="outline" onClick={onCancel} disabled={busy}>{t('common.cancel')}</Button>
            </div>
        </form>
    );
}
