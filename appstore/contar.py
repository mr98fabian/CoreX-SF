"""Cuenta los caracteres de cada campo de ficha.md (los bloques ``` en orden).

Uso: python3 appstore/contar.py
App Store Connect cuenta caracteres Unicode (una «é» = 1), igual que len() en Python.
"""
import re
import sys
from pathlib import Path

CAMPOS = [
    ("Nombre", 30),
    ("Subtítulo", 30),
    ("Texto promocional", 170),
    ("Descripción", 4000),
    ("Palabras clave", 100),
    ("Copyright", None),
]

texto = (Path(__file__).parent / "ficha.md").read_text(encoding="utf-8")
bloques = re.findall(r"```\n(.*?)\n```", texto, re.S)
mal = False
for (nombre, limite), bloque in zip(CAMPOS, bloques):
    n = len(bloque)
    ok = limite is None or n <= limite
    mal |= not ok
    print(f"{nombre:<18} {n:>5} / {limite or '-':<5} {'OK' if ok else 'EXCEDE'}")

kw = bloques[4].split(",")
print(f"Palabras clave: {len(kw)} términos, repetidos: {len(kw) - len(set(kw))}, "
      f"contiene 'korex': {'korex' in bloques[4].lower()}")
sys.exit(1 if mal else 0)
