#!/usr/bin/env python3
"""🎨 Couleur Cava du moment pour les fenêtres (Santé, Diagnostic, Guide, Carnet, Résumé, Infos, Notes).
   Utilisé par ces scripts : teinter(css) remplace les violet/bleu fixes par la couleur Cava actuelle
   (la plus vive du dégradé de ~/.config/cava/config, sinon la bordure Hyprland, sinon l'ancien violet).
   Test : python3 CouleurCava.py"""
import os, re, colorsys, subprocess

VIOLET, BLEU, SOMBRE = "#c678dd", "#4f9cf9", "#1b1029"
_cache = None


def accent():
    """→ (r, g, b) de la couleur Cava actuelle"""
    try:
        best = None
        for l in open(os.path.expanduser("~/.config/cava/config"), encoding="utf-8", errors="replace"):
            m = re.match(r"\s*gradient_color_\d+\s*=\s*['\"]?#([0-9a-fA-F]{6})", l)
            if not m: continue
            c = tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
            h, sa, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
            if v < 0.35 or sa < 0.25: continue
            if best is None or sa * v > best[0]: best = (sa * v, c)
        if best: return best[1]
    except Exception: pass
    try:
        t = subprocess.run(["hyprctl", "-j", "getoption", "general:col.active_border"], capture_output=True, text=True, timeout=3).stdout
        h = re.findall(r"[0-9a-fA-F]{8}", t)
        if h: c = h[0][2:]; return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except Exception: pass
    return (198, 120, 221)          # l'ancien violet


def _hex(c): return "#%02x%02x%02x" % c


def _couleurs():
    global _cache
    if _cache: return _cache
    r, g, b = accent()
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    _cache = (_hex((r, g, b)), SOMBRE if lum > 0.45 else "#ffffff")      # texte sombre sur couleur claire, blanc sur couleur foncée
    return _cache


def teinter(css):
    """remplace le violet (#c678dd) et le bleu (#4f9cf9) par la couleur Cava ; le texte des boutons accent suit la luminosité.
       Accepte du texte (str) ou des octets (bytes) et rend le même type."""
    acc, txt = _couleurs()
    octets = isinstance(css, (bytes, bytearray))
    s = css.decode("utf-8") if octets else css
    s = s.replace(SOMBRE, txt).replace(VIOLET, acc).replace(BLEU, acc)
    s = boutons_carres(s)
    return s.encode("utf-8") if octets else s


def boutons_carres(css):
    """24/11/2026 : Sica veut des coins TOUJOURS arrondis (10 px ; tuiles 12 px) dans toutes les fenêtres (avant : style A carré 4 px)"""
    def regle(m):
        sel, corps = m.group(1), m.group(2)
        if "button" not in sel: return m.group(0)
        r = "12px" if any(k in sel for k in ("tuile", "mini", "mois", "note")) else "10px"     # 24/11 : Sica veut TOUJOURS arrondi
        return sel + "{" + re.sub(r"border-radius:\s*[^;]+;", f"border-radius: {r};", corps) + "}"
    return re.sub(r"([^{}]+)\{([^{}]*)\}", regle, css)


if __name__ == "__main__":
    print("couleur Cava :", _couleurs()[0], "· texte des boutons :", _couleurs()[1])
