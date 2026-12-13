/**
 * Store builds only (Play / App Store): "Restaurar compras" — Apple REQUIRES it visible on
 * iOS (App Review 3.1.1) and Play users expect it too — and, when the row is charged by this
 * store, "Gestionar en <tienda>" (the store's own subscription page). Never a Stripe link here.
 * data-testids keep their historical play-* names: the QA probe knows them (misión 32).
 */
import { useLanguage } from '@/contexts/LanguageContext';
import type { StoreBillingState } from '@/hooks/useStoreBilling';

export function StoreActions({ store, storeSource }: { store: StoreBillingState; storeSource?: string | null }) {
    const { t } = useLanguage();
    return (
        <div className="flex flex-col items-center gap-2" data-testid="play-store-actions">
            {storeSource === store.storeSource && (
                <a href={store.manageUrl} target="_blank" rel="noopener noreferrer" data-testid="play-manage"
                    className="kx-press block w-full rounded-xl border border-kx-line py-3 text-center text-sm font-semibold text-kx-ink">
                    {t('billing.manage').replace('{store}', store.storeName)}
                </a>
            )}
            <button type="button" onClick={store.restore} disabled={store.phase !== 'idle'} data-testid="play-restore"
                className="text-xs font-semibold text-kx-ink2 underline-offset-2 hover:underline disabled:opacity-50">
                {store.phase === 'restoring' ? t('billing.restoring') : t('billing.restore')}
            </button>
        </div>
    );
}
