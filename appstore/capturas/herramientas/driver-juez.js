// Screenshot driver, El Juez with an example purchase (only in a /tmp copy of the build)
(function () {
  if (sessionStorage.getItem('kx-shot-ran')) return;
  sessionStorage.setItem('kx-shot-ran', '1');
  const go = (p) => { history.pushState({}, '', p); dispatchEvent(new PopStateEvent('popstate')); };
  const click = (t) => { const e = [...document.querySelectorAll('button,a')].find(x => x.textContent.trim().startsWith(t)); if (e) e.click(); };
  const fill = (sel, v) => { const e = document.querySelector(sel); if (!e) return; Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(e, v); e.dispatchEvent(new Event('input', { bubbles: true })); };
  const plan = [
    [5000, () => click('Probar demo')],
    [20000, () => go('/dashboard/judge')],
    [28000, () => { fill('input[placeholder="0.00"]', '120'); fill('input[placeholder="Ej. audífonos"]', 'Audífonos'); }],
    [30000, () => click('Juzgar')],
    [32000, () => document.activeElement?.blur?.()],
  ];
  plan.forEach(([t, f]) => setTimeout(() => { try { f(); } catch (e) { console.log(e); } }, t));
})();
