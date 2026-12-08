import { describe, it, expect } from 'vitest';
import pkg from '../../../package.json';

describe('About · versión de la app', () => {
    it('package.json version matches released build vc12 / v1.0.11', () => {
        expect(pkg.version).toBe('1.0.11');
    });
});
