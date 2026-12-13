// Screenshot driver (only in a /tmp copy of the simulator build; never in the repo)
(function () {
  if (sessionStorage.getItem('kx-shot-ran')) return;
  sessionStorage.setItem('kx-shot-ran', '1');
  const go = (p) => { window.scrollTo(0, 0); history.pushState({}, '', p); dispatchEvent(new PopStateEvent('popstate')); setTimeout(() => window.scrollTo(0, 0), 300); };
  const click = (t) => { const e = [...document.querySelectorAll('button,a')].find(x => x.textContent.trim().startsWith(t)); if (e) e.click(); };
  const show = (sel, block) => { const e = document.querySelector(sel); if (e) e.scrollIntoView({ block: block || 'center' }); };
  const fill = (sel, v) => { const e = document.querySelector(sel); if (!e) return; Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(e, v); e.dispatchEvent(new Event('input', { bubbles: true })); };
  const plan = [
    [5000, () => click('Probar demo')],
    [24000, () => go('/dashboard/settings/plans')],
    [36000, () => show('[data-testid="play-restore"]')],
    [46000, () => go('/dashboard/judge')],
    [62000, () => go('/dashboard/money-clock')],
    [78000, () => go('/dashboard/calendar')],
    [94000, () => go('/dashboard/action-plan')],
    [110000, () => go('/dashboard/accounts')],
    [124000, () => go('/calculadora')],
    [130000, () => { fill('[data-testid="calc-balance-0"]', '5000'); fill('[data-testid="calc-apr-0"]', '24'); fill('[data-testid="calc-payment"]', '400'); }],
    [132000, () => document.querySelector('[data-testid="calc-submit"]')?.click()],
    [134000, () => { document.activeElement?.blur?.(); show('[data-testid="calc-result"]', 'start'); }],
  ];
  plan.forEach(([t, f]) => setTimeout(() => { try { f(); } catch (e) { console.log(e); } }, t));
})();
