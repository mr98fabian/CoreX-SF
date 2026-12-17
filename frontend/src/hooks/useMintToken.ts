import { useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useToast } from '@/components/ui/use-toast';
import { isStepUpError } from '@/lib/aiKit';

type Mint = (password?: string) => Promise<string>;

/**
 * Mints a kx_ token and, when the server asks for a recent sign-in (403 reauth_required, rule M4
 * 2026-12-17), keeps the same request pending until the user confirms their password
 * (render <StepUpPassword> while `pending`). The password is sent once and never kept here.
 */
export function useMintToken(onMinted: (token: string) => void) {
    const { t } = useLanguage();
    const { toast } = useToast();
    const [creating, setCreating] = useState(false);
    const [pending, setPending] = useState<Mint | null>(null);

    const run = async (mint: Mint, password?: string) => {
        setCreating(true);
        try {
            onMinted(await mint(password));
            setPending(null);
        } catch (err) {
            const kind = isStepUpError(err);
            if (kind === 'reauth' && !password) setPending(() => mint);
            else toast({ title: t(kind === 'wrong' ? 'connect.stepup.wrong' : 'connect.stepup.failed'), variant: 'destructive' });
        } finally {
            setCreating(false);
        }
    };

    return {
        creating,
        pending: pending !== null,
        mint: (fn: Mint) => run(fn),
        confirm: (password: string) => (pending ? run(pending, password) : Promise.resolve()),
        cancel: () => setPending(null),
    };
}
