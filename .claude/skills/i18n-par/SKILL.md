---
name: i18n-par
description: Añadir o cambiar texto visible en KoreX siempre en ES y EN a la vez, vía el diccionario de `frontend/src/contexts/LanguageContext.tsx`. Úsala SIEMPRE que se escriba o cambie copy en el frontend (botones, rótulos, toasts, errores, pantallas nuevas), y cuando aparezca en pantalla una clave cruda tipo `accounts.algo` o un texto en el idioma equivocado.
---

# Texto visible: siempre el par ES/EN

`LanguageContext.tsx` es el archivo más tocado del repo (45 commits). Casi todos esos cambios
son "añadir la pareja que faltó" o "corregir un texto que solo existía en un idioma".

## Cómo está montado (hechos)

- Un solo diccionario plano: `translations: Record<string, Record<"en"|"es", string>>`.
  TypeScript ya obliga a que cada clave tenga `en` **y** `es`: si falta uno, no compila.
- `t(key)` devuelve **la clave cruda** si no existe (`if (!entry) return key`). Un typo en
  `t("acounts.title")` no rompe el build: sale `acounts.title` en pantalla, en producción.
- ~37 archivos esquivan el diccionario con `language === "es" ? … : …` inline. Es deuda conocida.
  En código nuevo no se añade más; en archivos que ya tocas, migrar el texto que cambies.

## Al añadir texto

1. Clave con prefijo de pantalla/feature: `accounts.`, `dashboard.`, `settings.`, `common.`.
   Antes de crear una, busca si ya existe una con el mismo texto (`common.save`, `common.cancel`…).
2. Escribe `es` primero y con cuidado: es el idioma principal de los usuarios. `en` no es una traducción
   literal; es como lo diría un producto financiero de EE. UU.
3. Cifras de dinero: **no** las metas dentro del string. El string trae el texto y el componente pone
   `<MoneyAmount>`. Si hace falta interpolar, usa un marcador (`{amount}`) y `useFormatMoney`.
4. Copy con claims financieros (ahorro, fecha de libertad, "sin deudas en…"): se etiqueta como
   estimación y pasa por la skill `legal-expert-usa`.
5. Push y emails tienen sus propias plantillas por idioma en el backend; esto es solo para el frontend.

## Verificación (antes de dar el cambio por hecho)

Claves usadas con `t("…")` que no existen en el diccionario (debe salir `0`):

```bash
cd frontend
grep -rhoE '\bt\("[a-zA-Z0-9_.]+"' src --include=*.ts --include=*.tsx | sed 's/t("//;s/"//' | sort -u > /tmp/used
grep -oE '^\s+"[a-zA-Z0-9_.]+":' src/contexts/LanguageContext.tsx | tr -d ' ":' | sort -u > /tmp/def
comm -23 /tmp/used /tmp/def
```

Luego mira la pantalla con el idioma en inglés (botón "Try Demo") y en español. El build verde
no prueba que el texto se vea bien: el español suele salir más largo que el inglés y rompe botones estrechos.
