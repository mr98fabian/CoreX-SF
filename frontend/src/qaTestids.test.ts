// Misión 32: la sonda QA (qa/run.mjs) encuentra la UI por data-testid, no por copy.
// Cada id de qa/testids.json tiene que existir en el frontend; si alguien lo renombra o lo borra,
// esto falla en CI en vez de romper la sonda contra producción.
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';

const SRC = resolve(__dirname);
const ids = Object.keys(JSON.parse(readFileSync(resolve(SRC, '../../qa/testids.json'), 'utf8')))
    .filter((k) => !k.startsWith('_'));

function sources(dir: string): string[] {
    return readdirSync(dir).flatMap((name) => {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) return sources(p);
        return /\.tsx$/.test(name) && !/\.test\.tsx$/.test(name) ? [p] : [];
    });
}

// Líneas con un data-testid: el id puede ir literal (data-testid="x"), en una expresión
// (data-testid={cond ? 'x' : 'y'}) o como prop de un componente kx que lo reenvía (testId="x",
// titleTestId="x", greetingTestId="x").
const testidLines = sources(SRC)
    .flatMap((f) => readFileSync(f, 'utf8').split('\n'))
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
