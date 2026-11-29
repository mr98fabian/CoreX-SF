// Compositor de capturas de Play Store (misión 31).
// Toma las 7 capturas reales de la misión 27 (base/, demo «María», 1080×1920) y las compone en
// 7 PNG diseñadas de 1080×1920 con la marca «Cobre a la vista». No inventa pantallas ni cifras:
// cada titular usa números que se ven en su captura base o en la de la misión del día.
//
// Uso:  cd qa && npm ci   (una vez: trae Playwright)
//       node scripts/capturas-tienda/componer.mjs
// Salida: scripts/capturas-tienda/salida/NN-*.png + hoja-de-contacto.png
// El log es la verificación: tamaño, alto del titular (≤ 20 % = 384 px) y rótulo de ejemplo.
import { createRequire } from 'node:module';
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, '..', '..');
const require = createRequire(join(ROOT, 'qa', 'package.json'));
const { chromium } = require('playwright');

const W = 1080, H = 1920, MAX_TITULAR = Math.round(H * 0.2);
const ROTULO = 'Ejemplo con datos ficticios · cifras estimadas';

// Tokens de frontend/src/styles/kx.css (rediseño «Cobre a la vista»).
const T = {
  bg: '#020617', surface: '#111C33', line: '#2C3D5E',
  ink: '#F5F2EC', ink2: '#AEB9CB', ink3: '#8C9AB0', amberText: '#FBBF24',
  stripe: 'linear-gradient(100deg, #FDE68A 0%, #FBBF24 30%, #F59E0B 62%, #D97706 100%)',
};

// El número héroe va entre [corchetes]: se pinta en ámbar. Uno por pantalla.
const SLIDES = [
  { n: '01', base: '02-inicio', kicker: 'Tu deuda, de frente', titular: 'Debes ≈ [$18,400]. Y un plan para salir.' },
  { n: '02', base: '07-mision-del-dia', kicker: 'Tu misión de hoy', titular: 'Hoy sabes exactamente qué pagar: [$795].' },
  { n: '03', base: '03-calendario', kicker: 'Calendario de cortes', titular: 'Cada corte, en su fecha. Sin sorpresas.' },
  { n: '04', base: '04-plan', kicker: 'Plan de ataque', titular: 'Ataca la deuda cara primero. Sin pensar.' },
  { n: '05', base: '05-cuentas', kicker: 'Cuentas', titular: 'Todas tus deudas en una sola vista.' },
  { n: '06', base: '06-suscripciones', kicker: 'Suscripciones', titular: 'Tus suscripciones, bajo control.',
    sub: 'Tu punto de partida: agrégalas y ve lo que te cobran cada mes.' },
  { n: '07', base: '01-apertura', kicker: 'KoreX', titular: 'Hoy: [$795]. Mañana: más cerca de $0.', sangre: true },
];

// Ancho de la pantalla dentro del marco: más estrecho si el titular lleva subtítulo.
// Franja del isotipo en 01-apertura (y de origen, alto) y dónde se coloca.
const RECORTE = { src: 560, h: 800, dst: 760 };
const DW = (s) => (s.sub ? 720 : 760);
const dataUri = (f) => `data:image/png;base64,${readFileSync(f).toString('base64')}`;
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const heroe = (s) => esc(s).replace(/\[(.+?)\]/g, '<span class="n">$1</span>');

const FONTS = 'https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,340..560&family=Inter:wght@500;600&display=block';

function html(s) {
  const img = dataUri(join(HERE, 'base', `${s.base}.png`));
  const pantalla = s.sangre
    ? `<div class="recorte"><img src="${img}"></div>`
    : `<div class="device"><img src="${img}"></div>`;
  return `<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="${FONTS}">
<style>
  *{margin:0;padding:0;box-sizing:border-box}
  html,body{width:${W}px;height:${H}px;overflow:hidden;background:${T.bg};color:${T.ink}}
  /* Apertura: se recorta la franja del isotipo de la captura real (sin barra de estado ni gesto). */
  .recorte{position:absolute;left:0;top:${RECORTE.dst}px;width:${W}px;height:${RECORTE.h}px;overflow:hidden}
  .recorte img{position:absolute;left:0;top:-${RECORTE.src}px;width:${W}px;height:${H}px}
  #titular{position:absolute;left:84px;right:84px;top:${s.sangre ? 240 : 96}px}
  .stripe{width:96px;height:6px;border-radius:3px;background:${T.stripe};margin-bottom:28px}
  .kicker{font:600 26px/1 Inter,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:${T.ink2}}
  h1{margin-top:22px;font-family:Fraunces,Georgia,serif;font-weight:420;font-size:86px;line-height:1.04;
     letter-spacing:-.015em;text-wrap:balance;font-variation-settings:"opsz" 144}
  h1 .n{color:${T.amberText};font-variant-numeric:lining-nums tabular-nums;white-space:nowrap}
  .sub{text-wrap:balance;margin-top:20px;font:500 32px/1.3 Inter,sans-serif;color:${T.ink2}}
  .device{position:absolute;left:50%;transform:translateX(-50%);top:0;
     width:${DW(s) + 28}px;padding:14px;border-radius:64px;background:${T.surface};
     border:2px solid ${T.line}}
  .device img{display:block;width:${DW(s)}px;height:${Math.round(DW(s) * H / W)}px;border-radius:50px}
  .rotulo{position:absolute;left:0;right:0;bottom:30px;text-align:center;
     font:500 24px/1 Inter,sans-serif;color:${T.ink3}}
</style></head><body>
${pantalla}
<div id="titular"><div class="stripe"></div><div class="kicker">${esc(s.kicker)}</div>
<h1>${heroe(s.titular)}</h1>${s.sub ? `<p class="sub">${esc(s.sub)}</p>` : ''}</div>
<div class="rotulo">${ROTULO}</div>
</body></html>`;
}

const OUT = join(HERE, 'salida');
mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const hechos = [];
let fallos = 0;
for (const s of SLIDES) {
  await page.setContent(html(s), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  const m = await page.evaluate(() => {
    const dev = document.querySelector('.device');
    if (dev) dev.style.top = `${Math.round(document.getElementById('titular').getBoundingClientRect().bottom + 44)}px`;
    const t = document.getElementById('titular').getBoundingClientRect();
    const d = document.querySelector('.device')?.getBoundingClientRect();
    return {
      titular: Math.round(t.height), titularBottom: Math.round(t.bottom),
      deviceTop: d ? Math.round(d.top) : null, deviceBottom: d ? Math.round(d.bottom) : null,
      rotulo: document.querySelector('.rotulo')?.textContent ?? '',
      fraunces: document.fonts.check('86px Fraunces'),
    };
  });
  const file = join(OUT, `${s.n}-${s.base.replace(/^\d+-/, '')}.png`);
  await page.screenshot({ path: file, clip: { x: 0, y: 0, width: W, height: H } });
  const ok = m.titular <= MAX_TITULAR && m.rotulo === ROTULO && m.fraunces
    && (m.deviceTop === null || (m.deviceTop > m.titularBottom && m.deviceBottom <= H - 70));
  if (!ok) fallos++;
  console.log(`${ok ? 'ok' : 'FALLO'} ${s.n} ${W}x${H} base=${s.base} titular=${m.titular}px (<= ${MAX_TITULAR}) `
    + `device=${m.deviceTop ?? '-'}..${m.deviceBottom ?? '-'} rotulo=${m.rotulo === ROTULO} fraunces=${m.fraunces}`);
  hechos.push(file);
}

// Hoja de contacto: las 7 en orden, a 1/4 de tamaño.
const cw = W / 4, ch = H / 4;
const hoja = `<!doctype html><html><body style="margin:0;background:#000;display:flex;gap:12px;padding:12px">
${hechos.map((f) => `<img src="${dataUri(f)}" style="width:${cw}px;height:${ch}px">`).join('')}</body></html>`;
const hw = 12 + hechos.length * (cw + 12), hh = ch + 24;
await page.setViewportSize({ width: hw, height: hh });
await page.setContent(hoja, { waitUntil: 'load' });
await page.screenshot({ path: join(OUT, 'hoja-de-contacto.png'), clip: { x: 0, y: 0, width: hw, height: hh } });
await browser.close();
writeFileSync(join(OUT, 'titulares.txt'), SLIDES.map((s) => `${s.n}  ${s.titular.replace(/[[\]]/g, '')}  ← base/${s.base}.png`).join('\n') + '\n');
console.log(fallos ? `FALLO: ${fallos} imagen(es) fuera de regla` : `ok: ${hechos.length} imágenes + hoja de contacto en ${OUT}`);
process.exit(fallos ? 1 : 0);
