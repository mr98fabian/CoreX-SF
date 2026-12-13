// Tarjetas Open Graph por ruta (misión SEO, 2026-12-12).
// Una PNG de 1200×630 por ruta pública con su propio titular, en la marca «Cobre a la vista»
// (mismos tokens que scripts/capturas-tienda/componer.mjs). Sin cifras de usuarios, sin ratings.
// PNG y no WebP a propósito: WhatsApp, LinkedIn y Facebook no garantizan WebP en og:image.
//
// Uso:  cd qa && npm ci   (una vez: trae Playwright; usa el Google Chrome instalado)
//       node scripts/og-images/componer.mjs
// Salida: frontend/public/og/{inicio,calculadora,planes,login}.png
// Las rutas que las usan están en frontend/src/seo/pages.ts.
import { createRequire } from 'node:module';
import { readFileSync, mkdirSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, '..', '..');
const require = createRequire(join(ROOT, 'qa', 'package.json'));
const { chromium } = require('playwright');

const W = 1200, H = 630;
// El precio sale de la fuente comercial única, no se copia a mano.
const PRICE = readFileSync(join(ROOT, 'frontend', 'src', 'lib', 'pricing.ts'), 'utf-8').match(/ANNUAL_PRICE = (\d+)/)[1];
const T = {
  bg: '#020617', surface: '#111C33', line: '#2C3D5E',
  ink: '#F5F2EC', ink2: '#AEB9CB', ink3: '#8C9AB0', amberText: '#FBBF24',
  stripe: 'linear-gradient(100deg, #FDE68A 0%, #FBBF24 30%, #F59E0B 62%, #D97706 100%)',
};

// El texto entre [corchetes] va en ámbar. Copy alineado con la página de destino.
const CARDS = [
  { file: 'inicio', kicker: 'Velocity banking, sin letra chica', titular: 'Tu deuda, [pintada en el tiempo].',
    sub: 'KoreX te dice qué pagar hoy para salir antes.', url: 'korexf.com' },
  { file: 'calculadora', kicker: 'Calculadora gratis', titular: '¿Cuándo terminas de [pagar tus deudas]?',
    sub: 'Tu fecha estimada en menos de un minuto. Sin registro.', url: 'korexf.com/calculadora' },
  { file: 'planes', kicker: 'Planes', titular: 'Empieza [gratis]. Conecta tu IA cuando pagues.',
    sub: `Plan anual: $${PRICE} USD al año (+ impuestos en la web).`, url: 'korexf.com/planes' },
  { file: 'login', kicker: 'Entrar', titular: 'Tu plan de hoy [te espera].',
    sub: 'Entra a tu cuenta o prueba el demo sin registrarte.', url: 'korexf.com/login' },
];
const ROTULO = 'Las cifras de KoreX son estimaciones.';

const svgUri = (f) => `data:image/svg+xml;base64,${readFileSync(f).toString('base64')}`;
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const amber = (s) => esc(s).replace(/\[(.+?)\]/g, '<span class="a">$1</span>');
const LOGO = svgUri(join(ROOT, 'frontend', 'public', 'korex-logotipo.svg'));
const ISO = svgUri(join(ROOT, 'frontend', 'public', 'korex-isotipo.svg'));
const FONTS = 'https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,340..560&family=Inter:wght@500;600&display=block';

const html = (c) => `<!doctype html><html lang="es"><head><meta charset="utf-8">
<link rel="stylesheet" href="${FONTS}">
<style>
  *{margin:0;padding:0;box-sizing:border-box}
  html,body{width:${W}px;height:${H}px;overflow:hidden;background:${T.bg};color:${T.ink}}
  .frame{position:absolute;inset:28px;border:1.5px solid ${T.line};border-radius:28px;background:
     radial-gradient(900px 500px at 100% 100%, rgba(251,191,36,.07), transparent 60%)}
  .logo{position:absolute;left:76px;top:66px;height:40px}
  .iso{position:absolute;right:78px;top:150px;height:330px;opacity:.13}
  #copy{position:absolute;left:76px;right:330px;top:150px}
  .stripe{width:84px;height:5px;border-radius:3px;background:${T.stripe};margin-bottom:22px}
  .kicker{font:600 20px/1 Inter,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:${T.ink2}}
  h1{margin-top:18px;font-family:Fraunces,Georgia,serif;font-weight:420;font-size:64px;line-height:1.06;
     letter-spacing:-.015em;text-wrap:balance;font-variation-settings:"opsz" 144}
  h1 .a{color:${T.amberText}}
  .sub{margin-top:20px;font:500 25px/1.35 Inter,sans-serif;color:${T.ink2};text-wrap:balance}
  .foot{position:absolute;left:76px;right:78px;bottom:62px;display:flex;justify-content:space-between;
     font:500 18px/1 Inter,sans-serif;color:${T.ink3}}
  .foot .u{color:${T.ink2};font-weight:600}
</style></head><body>
<div class="frame"></div>
<img class="logo" src="${LOGO}" alt="">
<img class="iso" src="${ISO}" alt="">
<div id="copy"><div class="stripe"></div><div class="kicker">${esc(c.kicker)}</div>
<h1>${amber(c.titular)}</h1><p class="sub">${esc(c.sub)}</p></div>
<div class="foot"><span class="u">${esc(c.url)}</span><span>${ROTULO}</span></div>
</body></html>`;

const OUT = join(ROOT, 'frontend', 'public', 'og');
mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
let fallos = 0;
for (const c of CARDS) {
  await page.setContent(html(c), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  const m = await page.evaluate(() => ({
    copyBottom: Math.round(document.getElementById('copy').getBoundingClientRect().bottom),
    footTop: Math.round(document.querySelector('.foot').getBoundingClientRect().top),
    fraunces: document.fonts.check('64px Fraunces'),
  }));
  const file = join(OUT, `${c.file}.png`);
  await page.screenshot({ path: file, clip: { x: 0, y: 0, width: W, height: H } });
  const kb = Math.round(statSync(file).size / 1024);
  const ok = m.copyBottom < m.footTop - 16 && m.fraunces && kb < 300;
  if (!ok) fallos++;
  console.log(`${ok ? 'ok' : 'FALLO'} ${c.file}.png ${W}x${H} ${kb} KB copy..${m.copyBottom} pie@${m.footTop} fraunces=${m.fraunces}`);
}
await browser.close();
console.log(fallos ? `FALLO: ${fallos} tarjeta(s) fuera de regla` : `ok: ${CARDS.length} tarjetas en ${OUT}`);
process.exit(fallos ? 1 : 0);
