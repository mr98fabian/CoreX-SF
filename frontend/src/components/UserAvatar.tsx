import { useState } from 'react';

interface UserAvatarProps {
    avatarUrl?: string | null;
    name: string;
    className?: string;
    fallbackClassName?: string;
}

/** Renders an avatar image with an initials fallback when the URL is absent or the image fails. */
export function UserAvatar({ avatarUrl, name, className = '', fallbackClassName = '' }: UserAvatarProps) {
    const [imgFailed, setImgFailed] = useState(false);
    const initials = name
        .split(' ')
        .map((n) => n[0])
        .join('')
        .toUpperCase()
        .slice(0, 2) || 'U';

    if (avatarUrl && !imgFailed) {
        return (
            <img
                src={avatarUrl}
                alt={name}
                onError={() => setImgFailed(true)}
                className={className}
                data-testid="user-avatar-img"
            />
        );
    }

    return (
        <div className={`flex items-center justify-center ${fallbackClassName}`} data-testid="user-avatar-fallback">
            {initials}
        </div>
    );
}
