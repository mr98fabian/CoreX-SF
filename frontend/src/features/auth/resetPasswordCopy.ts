/** Visible copy of ResetPasswordPage. Spanish first; English is how a US product would say it. */
const es = {
    pageTitle: 'Nueva contraseña',
    title: 'Crea tu nueva contraseña',
    lead: 'Escríbela dos veces. Al guardarla entras directo a tu plan.',
    password: 'Nueva contraseña',
    confirmPassword: 'Confirma la nueva contraseña',
    show: 'Mostrar contraseña',
    hide: 'Ocultar contraseña',
    save: 'Guardar contraseña',
    saving: 'Guardando...',
    errPasswordRequired: 'Escribe la nueva contraseña',
    errPasswordMin: 'Mínimo 6 caracteres',
    errConfirmPassword: 'Confirma la nueva contraseña',
    errPasswordsMismatch: 'Las contraseñas no coinciden',
    errSamePassword: 'La nueva contraseña debe ser distinta de la anterior',
    errWeakPassword: 'Esa contraseña es demasiado débil. Prueba con una más larga.',
    errFailed: 'No se pudo guardar la contraseña. Inténtalo de nuevo.',
    invalidTitle: 'Este enlace ya no sirve',
    invalidLead: 'Los enlaces para restablecer la contraseña caducan y solo se usan una vez. Pide uno nuevo.',
    requestNew: 'Pedir un enlace nuevo',
};

export type ResetPasswordCopy = typeof es;

const en: ResetPasswordCopy = {
    pageTitle: 'New password',
    title: 'Create your new password',
    lead: "Enter it twice. Once it's saved, you go straight to your plan.",
    password: 'New password',
    confirmPassword: 'Confirm new password',
    show: 'Show password',
    hide: 'Hide password',
    save: 'Save password',
    saving: 'Saving...',
    errPasswordRequired: 'Enter your new password',
    errPasswordMin: 'At least 6 characters',
    errConfirmPassword: 'Confirm your new password',
    errPasswordsMismatch: "Passwords don't match",
    errSamePassword: 'Your new password must be different from your old one',
    errWeakPassword: 'That password is too weak. Try a longer one.',
    errFailed: "We couldn't save your password. Please try again.",
    invalidTitle: 'This link has expired',
    invalidLead: 'Password reset links expire and work only once. Request a new one.',
    requestNew: 'Request a new link',
};

export const RESET_PASSWORD_COPY = { es, en } as const;
