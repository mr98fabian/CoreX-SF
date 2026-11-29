import { useState } from 'react';

/** The account photo (Google's avatar_url); when there is none or it no longer loads (an
 * expired URL showed a broken image + "Avatar"), the initial takes its place. */
export function UserAvatar({ url, email }: { url?: string | null; email?: string | null }) {
    const [broken, setBroken] = useState<string | null>(null);
    if (url && url !== broken) {
        return (
            <img
                src={url}
                alt="Avatar"
                onError={() => setBroken(url)}
                className="h-8 w-8 rounded-full ring-2 ring-kx-line "
                data-testid="user-avatar-img"
            />
        );
    }
    return (
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-kx-raised text-xs font-bold text-kx-ink ring-2 ring-kx-line " data-testid="user-avatar-initial">
            {(email?.[0] || 'U').toUpperCase()}
        </div>
    );
}
