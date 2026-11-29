// Misión 32: la sonda QA (qa/run.mjs) encuentra la UI por data-testid, no por copy.
// Cada id de qa/testids.json tiene que existir en el frontend; si alguien lo renombra o lo borra,
// esto falla en CI en vez de romper la sonda contra producción.
// Sin node:fs: el build (tsc -b) compila los tests sin tipos de Node, así que se lee con Vite.
import { describe, expect, it } from 'vitest';

const manifest = Object.values(
    import.meta.glob<Record<string, string>>('../../qa/testids.json', { eager: true, import: 'default' }),
)[0] ?? {};
const ids = Object.keys(manifest).filter((k) => !k.startsWith('_'));

const sources = import.meta.glob<string>(['./**/*.tsx', '!./**/*.test.tsx'], { eager: true, query: '?raw', import: 'default' });

// Líneas con un data-testid: el id puede ir literal (data-testid="x"), en una expresión
// (data-testid={cond ? 'x' : 'y'}) o como prop de un componente kx que lo reenvía (testId="x",
// titleTestId="x", greetingTestId="x").
const testidLines = Object.values(sources)
    .flatMap((src) => src.split('\n'))
    .filter((l) => /data-testid|[tT]estId=/.test(l));

describe('data-testid de la sonda QA', () => {
    it('qa/testids.json no está vacío', () => {
        expect(ids.length).toBeGreaterThan(20);
    });
    it.each(ids)('existe data-testid «%s» en frontend/src', (id) => {
        const quoted = new RegExp(`["'\`]${id}["'\`]`);
        expect(testidLines.some((l) => quoted.test(l))).toBe(true);
    });
});
