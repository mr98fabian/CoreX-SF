/**
 * Ajustes → Notificaciones, web and app: what we tell you, by family (GET/PUT /api/push/families).
 * plan = cuts and the day's mission · progreso = paid-off debts and the payday notice. Each family
 * gets at most one notice a day; the phone and e-mail switches above still decide the channel.
 */
import { useEffect, useState } from 'react';
import { CalendarClock, TrendingUp, type LucideIcon } from 'lucide-react';
import { Switch } from '@/components/ui/switch';
import { useLanguage } from '@/contexts/LanguageContext';
import { apiFetch } from '@/lib/api';

type Family = 'plan' | 'progreso';
type Families = Record<Family, boolean>;

const ROWS: { family: Family; icon: LucideIcon; title: string; sub: string }[] = [
    { family: 'plan', icon: CalendarClock, title: 'notices.plan', sub: 'notices.planSub' },
    { family: 'progreso', icon: TrendingUp, title: 'notices.progreso', sub: 'notices.progresoSub' },
];

export function NoticeFamiliesRow() {
    const { t } = useLanguage();
    const [families, setFamilies] = useState<Families | null>(null);
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        apiFetch<Families>('/api/push/families').then(setFamilies).catch(() => setFamilies(null));
    }, []);

    if (families === null) return null;

    const toggle = (family: Family) => async (next: boolean) => {
        setBusy(true);
        try {
            setFamilies(await apiFetch<Families>('/api/push/families', { method: 'PUT', body: JSON.stringify({ [family]: next }) }));
        } catch { /* the switch keeps showing the saved state */ } finally {
            setBusy(false);
        }
    };

    return (
        <div data-testid="notice-families" className="space-y-2">
            <p className="text-xs text-kx-ink2">{t('notices.familiesSub')}</p>
            {ROWS.map(({ family, icon: Icon, title, sub }) => (
                <div key={family} className="flex items-center justify-between gap-3 rounded-lg border border-kx-line p-3">
                    <div className="flex min-w-0 items-start gap-3">
                        <Icon className="mt-0.5 h-4 w-4 flex-none text-kx-amber" />
                        <div className="min-w-0">
                            <p className="text-sm font-semibold text-kx-ink">{t(title)}</p>
                            <p className="text-xs text-kx-ink2">{t(sub)}</p>
                        </div>
                    </div>
                    <Switch data-testid={`family-${family}`} checked={families[family]} disabled={busy}
                        onCheckedChange={toggle(family)} aria-label={t(title)} />
                </div>
            ))}
        </div>
    );
}
