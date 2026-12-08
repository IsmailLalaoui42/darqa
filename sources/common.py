"""Palette et utilitaires partages par les scripts de generation des livrables."""
from __future__ import annotations

import math


def oklch_to_hex(l: float, c: float, h: float) -> str:
    """Convertit OKLCH (L en 0-1, C, h en degres) en hex sRGB (formats qui n'acceptent pas OKLCH)."""
    a = c * math.cos(math.radians(h))
    b = c * math.sin(math.radians(h))
    l_ = l + 0.3963377774 * a + 0.2158037573 * b
    m_ = l - 0.1055613458 * a - 0.0638541728 * b
    s_ = l - 0.0894841775 * a - 1.2914855480 * b
    L, M, S = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * L - 3.3077115913 * M + 0.2309699292 * S
    g = -1.2684380046 * L + 2.6097574011 * M - 0.3413193965 * S
    bb = -0.0041960863 * L - 0.7034186147 * M + 1.7076147010 * S

    def enc(x: float) -> int:
        x = max(0.0, min(1.0, x))
        x = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
        return round(x * 255)

    return "#{:02X}{:02X}{:02X}".format(enc(r), enc(g), enc(bb))


# Palette maison (OKLCH), convertie pour Excel, PowerPoint et matplotlib.
LIGHT = {
    "bg": oklch_to_hex(0.99, 0.005, 240), "bg2": oklch_to_hex(0.96, 0.008, 240),
    "fg": oklch_to_hex(0.11, 0.012, 240), "muted": oklch_to_hex(0.45, 0.013, 240),
    "line": oklch_to_hex(0.88, 0.010, 240),
}
DARK = {
    "bg": oklch_to_hex(0.07, 0.012, 240), "bg2": oklch_to_hex(0.11, 0.012, 240),
    "fg": oklch_to_hex(0.96, 0.005, 240), "muted": oklch_to_hex(0.70, 0.014, 240),
    "line": oklch_to_hex(0.20, 0.012, 240),
}
ACCENT = oklch_to_hex(0.72, 0.18, 38)
ACCENT_SOFT = oklch_to_hex(0.85, 0.08, 38)
# Variante d'accent plus sombre pour le texte sur fond clair (contraste AA).
ACCENT_INK = oklch_to_hex(0.55, 0.17, 38)

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def fr_num(x: float, dec: int = 0) -> str:
    """Nombre au format francais avec espace insecable fine comme separateur de milliers."""
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s


if __name__ == "__main__":
    print(LIGHT, DARK, ACCENT, ACCENT_SOFT, ACCENT_INK)
