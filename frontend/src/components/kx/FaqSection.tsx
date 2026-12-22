/**
 * Public FAQ: hairline rows on native <details>, so it works with keyboard and screen readers and
 * the answers stay in the page for crawlers. Text from seo/faq.ts, shared with the FAQPage JSON-LD.
 */
import { Plus } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { FAQ } from '@/seo/faq';

export function FaqSection({ split = false, className = '' }: { split?: boolean; className?: string }) {
    const { language } = useLanguage();
    const es = language !== 'en';
    return (
        <section data-testid="faq" aria-labelledby="faq-title" className={className}>
            <div className={split ? 'grid gap-8 lg:grid-cols-[0.8fr_1.2fr]' : 'space-y-5'}>
                <h2 id="faq-title" className="font-editorial text-[34px] font-[400] leading-tight text-kx-ink">
                    {es ? 'Preguntas frecuentes' : 'Frequently asked questions'}
                </h2>
                <div className="border-b border-kx-line">
                    {FAQ[es ? 'es' : 'en'].map(({ q, a }, i) => (
                        <details key={q} open={i === 0} className="group border-t border-kx-line">
                            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-4 [&::-webkit-details-marker]:hidden">
                                <h3 className="text-[16px] font-semibold text-kx-ink">{q}</h3>
                                <Plus className="h-5 w-5 flex-none text-kx-amber transition-transform duration-200 group-open:rotate-45 motion-reduce:transition-none" strokeWidth={1.75} aria-hidden="true" />
                            </summary>
                            <p className="max-w-[62ch] pb-5 text-[15px] leading-relaxed text-kx-ink2">{a}</p>
                        </details>
                    ))}
                </div>
            </div>
        </section>
    );
}
