import { useEffect, useState } from 'react';
import { Capacitor } from '@capacitor/core';
import { App } from '@capacitor/app';

/**
 * The version shown to the user. In the Android app it is the installed build (App.getInfo(),
 * the same source as the menu); on the web it is the bundle's __APP_VERSION__. useVersionCheck
 * keeps comparing __APP_VERSION__ with /version.json, so this does not touch the update banner.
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
