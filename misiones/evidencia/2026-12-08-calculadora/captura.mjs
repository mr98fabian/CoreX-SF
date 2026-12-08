// Bucle visual de la misión 37: capturas de /calculadora en escritorio y 360px,
// ES y EN, formulario y resultado + hoja de contacto. Requiere el preview en :4173.
import { chromium } from 'playwright';

const BASE = 'http://localhost:4173/calculadora';
// Se ejecuta copiado dentro de qa/ (ahí vive playwright); la salida va por env
const OUT = (process.env.CAPTURA_OUT ?? '.') + '/';

async function fill(page) {
    await page.getByTestId('calc-balance-0').fill('2000');
    await page.getByTestId('calc-apr-0').fill('30');
    await page.getByTestId('calc-add-debt').click();
    await page.getByTestId('calc-balance-1').fill('3000');
    await page.getByTestId('calc-apr-1').fill('10');
    await page.getByTestId('calc-payment').fill('400');
    await page.getByTestId('calc-submit').click();
    await page.getByTestId('calc-result').waitFor();
    await page.waitForTimeout(600); // scroll suave
}

const shots = [];
const browser = await chromium.launch();
for (const [tag, viewport] of [['desktop', { width: 1280, height: 900 }], ['mobile360', { width: 360, height: 780 }]]) {
    for (const lang of ['es', 'en']) {
        const ctx = await browser.newContext({ viewport, deviceScaleFactor: 1 });
        const page = await ctx.newPage();
        await page.goto(BASE);
        // el botón muestra el idioma AL QUE cambia: si ofrece `lang`, hay que pulsarlo
        await page.getByTestId('calc-submit').waitFor();
        const toggle = page.locator('header button').first();
        if ((await toggle.innerText()).trim().toLowerCase() === lang) await toggle.click();
        await page.waitForTimeout(300);
        const form = `${OUT}${tag}-${lang}-form.png`;
        await page.screenshot({ path: form, fullPage: true });
        shots.push(form);
        await fill(page);
        const result = `${OUT}${tag}-${lang}-resultado.png`;
        await page.screenshot({ path: result, fullPage: true });
        shots.push(result);
        await ctx.close();
    }
}

// Hoja de contacto: una sola imagen con todas las capturas a 1/3
const sharp = await import('sharp').then(m => m.default).catch(() => null);
if (sharp) {
    const cols = 4, scale = 3;
    const metas = await Promise.all(shots.map(async p => ({ p, m: await sharp(p).metadata() })));
    const cw = Math.max(...metas.map(x => Math.ceil(x.m.width / scale)));
    const ch = Math.max(...metas.map(x => Math.ceil(x.m.height / scale)));
    const rows = Math.ceil(shots.length / cols);
    const tiles = await Promise.all(metas.map(async (x, i) => ({
        input: await sharp(x.p).resize({ width: Math.ceil(x.m.width / scale) }).png().toBuffer(),
        left: (i % cols) * cw, top: Math.floor(i / cols) * ch,
    })));
    await sharp({ create: { width: cw * cols, height: ch * rows, channels: 3, background: '#0b1220' } })
        .composite(tiles).png().toFile(`${OUT}hoja-de-contacto.png`);
    console.log('hoja-de-contacto.png lista');
} else {
    console.log('sin sharp: quedan las capturas sueltas');
}
await browser.close();
console.log(shots.map(s => s.split(/[\\/]/).pop()).join('\n'));
