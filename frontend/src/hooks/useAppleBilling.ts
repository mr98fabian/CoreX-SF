/**
 * Apple In-App Purchase flow for the iOS build: RevenueCat SDK → POST
 * /api/subscriptions/apple/verify → refetch /api/subscriptions/status. The server grants;
 * the app only reports. The price shown is Apple's localized one, never a hardcoded figure.
 * Mirrors usePlayBilling so the screens treat both stores the same (useStoreBilling).
 */
import { useCallback, useContext, useEffect, useState } from 'react';
import { QueryClientContext } from '@tanstack/react-query';
import { useAuth } from '@/features/auth/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useToast } from '@/components/ui/use-toast';
import { fetchSubStatus } from '@/lib/planLimits';
import { appleErrorCode, getAppleProduct, purchaseApple, restoreApple, verifyAppleSubscription, type AppleProduct } from '@/lib/appleBilling';
import { playTrialText, type PlayPhase } from '@/hooks/usePlayBilling';

export interface AppleBillingState {
    product: AppleProduct | null;
    unavailable: boolean;
    phase: PlayPhase;
    buy: () => Promise<void>;
    restore: () => Promise<void>;
    trialLine: string | null;
    priceText: string;
}

export function useAppleBilling({ enabled, onActivated }: { enabled: boolean; onActivated?: () => void }): AppleBillingState {
    const { user, isDemo } = useAuth();
    const { t } = useLanguage();
    const { toast } = useToast();
    // Optional on purpose: screens rendered without a provider (tests, web) keep working
    const qc = useContext(QueryClientContext);
    const [product, setProduct] = useState<AppleProduct | null>(null);
    const [unavailable, setUnavailable] = useState(false);
    const [phase, setPhase] = useState<PlayPhase>('idle');
    const userId = user?.id;

    // The price loads even in the demo (like Play); buying/restoring is what the demo blocks.
    useEffect(() => {
        if (!enabled || !userId) return;
        let alive = true;
        getAppleProduct(userId)
            .then((p) => { if (alive) setProduct(p); })
            .catch(() => { if (alive) setUnavailable(true); });
        return () => { alive = false; };
    }, [enabled, userId, isDemo]);

    const refresh = useCallback(async () => {
        await qc?.invalidateQueries({ queryKey: ['subscription-status'] });
        await fetchSubStatus();
        onActivated?.();
    }, [qc, onActivated]);

    const restore = useCallback(async () => {
        if (isDemo || !userId) {
            toast({ title: t('billing.demo') });
            return;
        }
        setPhase('restoring');
        try {
            await restoreApple(userId);
            const r = await verifyAppleSubscription();
            toast({ title: r.granted ? t('billing.restored') : t('billing.nothingToRestore').replace('{store}', 'App Store') });
            if (r.granted) await refresh();
        } catch {
            toast({ title: t('billing.failed'), description: t('billing.failedDesc'), variant: 'destructive' });
        } finally {
            setPhase('idle');
        }
    }, [isDemo, userId, refresh, t, toast]);

    const buy = useCallback(async () => {
        if (isDemo || !userId) {
            toast({ title: t('billing.demo') });
            return;
        }
        setPhase('buying');
        try {
            await purchaseApple(userId); // Apple's own sheet
            setPhase('verifying');
            const r = await verifyAppleSubscription(); // the server grants, never the app
            if (r.granted) {
                toast({ title: t('billing.active') });
                await refresh();
            } else {
                toast({ title: t('billing.notActive').replace('{store}', 'App Store'), variant: 'destructive' });
            }
        } catch (e) {
            const code = appleErrorCode(e);
            if (code === 'USER_CANCELED') {
                toast({ title: t('billing.canceled'), description: t('billing.canceledDesc') });
            } else if (code === 'PENDING') { // Ask to Buy / deferred: Apple confirms later
                toast({ title: t('billing.pending'), description: t('billing.pendingDesc').replace('{store}', 'App Store') });
            } else {
                toast({ title: t('billing.failed'), description: t('billing.failedDesc'), variant: 'destructive' });
            }
        } finally {
            setPhase('idle');
        }
    }, [isDemo, userId, t, toast, refresh]);

    // Off the Apple flow nothing is computed: the screen keeps its own USD figures
    const priceText = !enabled ? '' : product?.formattedPrice ?? (unavailable ? t('billing.unavailable').replace('{store}', 'App Store') : t('billing.priceLoading'));
    const trial = playTrialText(product?.trialPeriod ?? null, t);
    const trialLine = trial && product?.formattedPrice ? `${trial}, ${t('billing.then').replace('{price}', product.formattedPrice)}` : null;
    return { product, unavailable, phase, buy, restore, trialLine, priceText };
}
