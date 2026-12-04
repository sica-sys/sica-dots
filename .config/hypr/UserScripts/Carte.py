#!/usr/bin/env python3
"""🪪 Carte de visite (85 × 55 mm) depuis ta fiche pro (~/FichePerso/pro/pro.conf), avec un QR code fabriqué sur place.
   Carte.py sobre|sombre|cyber → ~/Pictures/Convertis/carte-<style>.pdf (+ .png si Chromium/Chrome/Brave est installé, + .html)
   Carte.py liens                → liste des liens possibles pour le QR (GitHub, LinkedIn, site) · Carte.py lien NOM → mémorise le choix
   • sobre : fond blanc, texte noir (impression) ;  • sombre : aux couleurs Cava du moment ;  • cyber : style terminal.
   Aucun outil PDF trouvé : la carte s'ouvre dans le navigateur (Ctrl+P → « Enregistrer au format PDF »)."""
import os, sys, html, shutil, subprocess

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import Cv, QrMini

D = Cv.D
SORTIE = os.path.expanduser("~/Pictures/Convertis")
CHOIX = os.path.join(D, "carte-lien.txt")
STYLES = ("sobre", "sombre", "cyber")
E = html.escape


def liens(P):
    un = lambda k: (P.get(k) or [""])[0]
    return [(n, u) for n, u in (("github", un("GITHUB")), ("linkedin", un("LINKEDIN")), ("site", un("SITE"))) if u]


def lien_choisi(P):
    L = liens(P)
    try: voulu = open(CHOIX).read().strip()
    except OSError: voulu = ""
    for n, u in L:
        if n == voulu: return n, u
    return L[0] if L else ("", "")


def court(u): return u.replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")


def accent_cava():
    try:
        import CouleurCava
        r, g, b = CouleurCava.accent(); return "#%02x%02x%02x" % (r, g, b)
    except Exception:
        return "#c678dd"


def clair(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5)); return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.55


def carte_html(style, P):
    d = Cv.donnees(P); nom, url = lien_choisi(P)
    qr = QrMini.svg(url, "currentColor") if url else ""
    titre = d["titre"].split("(")[-1].rstrip(")").strip().capitalize() if "(" in d["titre"] else d["titre"]
    contact = [x for x in d["contact"]]
    if style == "sobre":   fond, texte, acc, doux, bord = "#ffffff", "#16161d", "#3b5bdb", "#44485a", "none"
    elif style == "sombre":
        acc = accent_cava(); fond, texte, doux, bord = "#15121f", "#f4f1ff", "#c9c3e6", "2px solid " + acc
    else:                  fond, texte, acc, doux, bord = "#06060a", "#8cf0b4", "#8cf0b4", "#5fb384", "1px solid #8cf0b4"
    photo = ('<img class="ph" src="%s">' % d["photo"]) if d["photo"] and style != "cyber" else ""
    if style == "cyber":
        corps = ('<div class="mono"><div class="d">$ whoami</div><div class="n">%s</div><div class="d">$ cat profil.txt</div>'
                 '<div>%s</div><div>%s</div>%s%s</div>') % (
            "sica", E(d["nom"] + (" · " + d["contact"][-1] if d["contact"] else "")),
            E(titre), "".join("<div>%s</div>" % E(x) for x in contact[:1]), "<div>%s</div>" % E(court(url)) if url else "")
    else:
        corps = '<div class="bloc"><div class="n">%s</div><div class="t">%s</div><div class="c">%s</div>%s</div>' % (
            E(d["nom"]), E(titre), "".join("<div>%s</div>" % E(x) for x in contact),
            '<div class="l">%s</div>' % E(court(url)) if url else "")
    css = """
@page { size: 85mm 55mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: %(fond)s; }
body { width: 85mm; height: 55mm; overflow: hidden; -webkit-print-color-adjust: exact; print-color-adjust: exact;
       font-family: "Inter","Ubuntu","Noto Sans","Liberation Sans","DejaVu Sans",Arial,sans-serif; color: %(texte)s; }
.carte { width: 85mm; height: 55mm; position: relative; padding: 6mm 6.5mm; display: flex; gap: 4.5mm; align-items: flex-start;
         background: %(fond)s; border: %(bord)s; border-radius: %(rayon)s; }
.ph { width: 19mm; height: 19mm; border-radius: 50%%; object-fit: cover; flex: none; %(cadre)s }
.n { font-size: 14.5pt; font-weight: 700; line-height: 1.15; }
.t { font-size: 8.4pt; color: %(doux)s; margin: 1mm 0 4.5mm; }
.c { font-size: 7.6pt; color: %(doux)s; line-height: 1.5; }
.l { font-size: 7.6pt; color: %(acc)s; font-weight: 600; margin-top: .6mm; }
.qr { position: absolute; right: 5mm; bottom: 4.5mm; width: 18mm; height: 18mm; padding: 1.3mm; background: %(plaque)s; color: %(qrc)s; border-radius: 1mm; }
.qr svg { display: block; width: 100%%; height: 100%%; }
.mono { font-family: "JetBrains Mono","DejaVu Sans Mono",monospace; font-size: 7.6pt; line-height: 1.7; }
.mono .n { font-size: 15pt; letter-spacing: 1px; margin: 0 0 .5mm; } .mono .d { color: %(doux)s; }
""" % {"fond": fond, "texte": texte, "acc": acc, "doux": doux, "bord": bord, "rayon": "0" if style == "sobre" else ("2.4mm" if style == "sombre" else "1mm"),
       "cadre": "border: .6mm solid %s;" % acc if style == "sombre" else "", "qrc": "#0b0b12", "plaque": "#ffffff" if style != "cyber" else "#e8fff2"}
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Carte %s</title><style>%s</style></head><body>'
            '<div class="carte">%s%s<div class="qr">%s</div></div></body></html>') % (E(d["nom"]), css, photo, corps, qr)


def chrome():
    for n in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave", "brave-browser", "chrome"):
        b = shutil.which(n)
        if b: return b
    return None


def notifier(t, x):
    try: subprocess.run(["notify-send", t, x])
    except Exception: pass


def ouvrir(p): subprocess.Popen(["xdg-open", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def fabriquer(style):
    P = Cv.lire(os.path.join(D, "pro.conf"))
    if not lien_choisi(P)[1]: notifier("🪪 Carte de visite", "Aucun lien pour le QR : remplis GITHUB= (ou LINKEDIN=) dans pro.conf")
    os.makedirs(SORTIE, exist_ok=True)
    base = os.path.join(SORTIE, "carte-" + style); h, pdf, png = base + ".html", base + ".pdf", base + ".png"
    open(h, "w", encoding="utf-8").write(carte_html(style, P))
    b = chrome(); fait = []
    if b:
        subprocess.run([b, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + h], capture_output=True, timeout=120)
        subprocess.run([b, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=4",
                        "--window-size=322,208", "--screenshot=" + png, "file://" + h], capture_output=True, timeout=120)
    elif shutil.which("weasyprint"):
        subprocess.run(["weasyprint", h, pdf], capture_output=True, timeout=120)
    fait = [x for x in (png, pdf) if os.path.exists(x) and os.path.getsize(x) > 500]
    if fait:
        ouvrir(fait[0]); notifier("✅ Carte créée (%s)" % style, "\n".join(x.replace(os.path.expanduser("~"), "~") for x in fait))
    else:
        ouvrir(h); notifier("🪪 Carte ouverte dans le navigateur", "Aucun outil PDF trouvé : Ctrl+P → « Enregistrer au format PDF »")
    return 0


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "sobre"
    if a == "liens":
        P = Cv.lire(os.path.join(D, "pro.conf")); cur = lien_choisi(P)[0]
        for n, u in liens(P): print("%s  %s%s" % ({"github": "🐙", "linkedin": "💼", "site": "🌐"}[n], n, "   ✔ " + court(u) if n == cur else "   " + court(u)))
    elif a == "lien" and len(sys.argv) > 2: open(CHOIX, "w").write(sys.argv[2].strip()); notifier("🔗 Lien du QR", sys.argv[2])
    elif a in STYLES: sys.exit(fabriquer(a))
    else: print(__doc__)
