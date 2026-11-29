import { useEffect, useState } from 'react';
import { Capacitor } from '@capacitor/core';
import { App } from '@capacitor/app';

/**
 * Version the user actually has installed.
 * Native (Capacitor): versionName from the APK/IPA via `App.getInfo()` — same source as the app menu.
 * Web: the build's `__APP_VERSION__`. `useVersionCheck` keeps comparing against `__APP_VERSION__`;
 * this hook is display-only.
 */
export function useInstalledVersion(): string {
    const [version, setVersion] = useState<string>(__APP_VERSION__);
    useEffect(() => {
        if (!Capacitor.isNativePlatform()) return;
        let alive = true;
        App.getInfo().then((i) => { if (alive && i.version) setVersion(i.version); }).catch(() => undefined);
        return () => { alive = false; };
    }, []);
    return version;
}
