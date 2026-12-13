/**
 * The ONE door the screens use to sell through a store (decisión de pagos, 2026-12-12):
 * android → Google Play Billing, ios → Apple IAP (RevenueCat), web → not a store (the screen
 * keeps its Stripe checkout). Screens never ask "which store?" beyond isStoreBilling(): the
 * state here carries the store's name, manage URL and localized price/trial lines.
 */
import { useLanguage } from '@/contexts/LanguageContext';
import { getBillingProvider, type BillingProvider } from '@/lib/billing';
import { PLAY_MANAGE_URL } from '@/lib/playBilling';
import { APPLE_MANAGE_URL } from '@/lib/appleBilling';
import { usePlayBilling, type PlayPhase } from '@/hooks/usePlayBilling';
import { useAppleBilling } from '@/hooks/useAppleBilling';

export interface StoreBillingState {
    provider: BillingProvider;
    /** 'Google Play' | 'App Store' — proper store names, never translated */
    storeName: string;
    /** The store's own subscription management page */
    manageUrl: string;
    /** store_source value of a row this store charges (backend vocabulary) */
    storeSource: 'google_play' | 'apple';
    unavailable: boolean;
    phase: PlayPhase;
    buy: () => Promise<void>;
    restore: () => Promise<void>;
    trialLine: string | null;
    priceText: string;
    /** "Cancela durante el periodo gratis desde {store}…" already interpolated */
    footer: string;
    hasTrial: boolean;
}

export function useStoreBilling({ enabled, onActivated }: { enabled: boolean; onActivated?: () => void }): StoreBillingState {
    const provider = getBillingProvider();
    const { t } = useLanguage();
    // Both hooks always run (rules of hooks); only the platform's one is enabled.
    const play = usePlayBilling({ enabled: enabled && provider === 'google_play', onActivated });
    const apple = useAppleBilling({ enabled: enabled && provider === 'apple_iap', onActivated });
    const onApple = provider === 'apple_iap';
    const active = onApple ? apple : play;
    const storeName = onApple ? 'App Store' : 'Google Play';
    return {
        provider,
        storeName,
        manageUrl: onApple ? APPLE_MANAGE_URL : PLAY_MANAGE_URL,
        storeSource: onApple ? 'apple' : 'google_play',
        unavailable: active.unavailable,
        phase: active.phase,
        buy: active.buy,
        restore: active.restore,
        trialLine: active.trialLine,
        priceText: active.priceText,
        footer: t('billing.footer').replace('{store}', storeName),
        hasTrial: !!active.product?.trialPeriod,
    };
}

/** Label of the buy button for the current phase (both stores share the vocabulary). */
export function storeButtonLabel(store: Pick<StoreBillingState, 'phase' | 'hasTrial'>, t: (k: string) => string): string {
    if (store.phase === 'buying') return t('billing.buying');
    if (store.phase === 'verifying') return t('billing.verifying');
    if (store.phase === 'restoring') return t('billing.restoring');
    return store.hasTrial ? t('billing.start') : t('billing.subscribe');
}
