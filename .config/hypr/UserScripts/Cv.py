#!/usr/bin/env python3
"""📄 Mon CV : crée un CV en PDF (1 page A4) depuis ta fiche pro (~/FichePerso/pro/pro.conf).
   Cv.py classique|sobre|cyber   → ~/Documents/CV/CV-<Nom>-<modèle>.pdf (+ le .html à côté)
   Cv.py moteur                  → dit quel programme sert à fabriquer le PDF
   • classique : photo ronde, 2 colonnes, bandeau de couleur ;  • sobre : 1 colonne, sans photo (lu par les logiciels de tri) ;
   • cyber : comme classique + « Projets & labs » + ton GitHub.
   Les informations viennent TOUTES de pro.conf : tu y changes une ligne, tu relances, le CV est à jour.
   Moteur PDF (le 1er trouvé) : weasyprint · chromium / chrome / brave en mode « sans fenêtre » · wkhtmltopdf.
   Aucun trouvé : le CV s'ouvre dans le navigateur (Ctrl+P → « Enregistrer au format PDF », la mise en page A4 est déjà prête)."""
import os, sys, html, base64, shutil, subprocess, mimetypes

D = os.path.expanduser("~/FichePerso/pro")
SORTIE = os.path.expanduser("~/Documents/CV")
MODELES = ("classique", "sobre", "cyber")


def lire(chemin):
    d = {}
    for l in open(chemin, encoding="utf-8"):
        if "=" in l and not l.lstrip().startswith("#"):
            k, v = l.rstrip("\n").split("=", 1); d.setdefault(k.strip(), []).append(v.strip())
    return d


def trois(x):
    p = [s.strip() for s in x.split("|")] + ["", "", ""]
    return p[0], p[1], p[2]


def photo_uri(P):
    p = os.path.expanduser((P.get("PHOTO") or [""])[0])
    if p and not os.path.isabs(p): p = os.path.join(D, p)
    if not p or not os.path.exists(p): return ""
    try:
        mt = mimetypes.guess_type(p)[0] or "image/png"
        return "data:%s;base64,%s" % (mt, base64.b64encode(open(p, "rb").read()).decode())
    except OSError:
        return ""


E = html.escape


def donnees(P):
    un = lambda k: (P.get(k) or [""])[0]
    li = lambda k: [x for x in P.get(k, []) if x]
    gh = un("GITHUB").replace("https://", "").replace("http://", "").rstrip("/")
    contact = [x for x in (un("EMAIL"), un("TELEPHONE"), un("VILLE")) if x]
    return {"nom": un("NOM"), "titre": un("TITRE"), "profil": un("PROFIL"), "contact": contact, "github": gh,
            "linkedin": un("LINKEDIN").replace("https://", "").rstrip("/"),
            "comp": li("COMPETENCE"), "certs": [trois(x) for x in li("CERTIFICAT")], "forma": [trois(x) for x in li("FORMATION")],
            "xp": [trois(x) for x in li("EXPERIENCE")], "int": li("INTERET"), "projets": [trois(x) for x in li("PROJET")],
            "photo": photo_uri(P)}


def bloc(titre, lignes, cls="t"):
    if not lignes: return ""
    out = '<h2>%s</h2>' % E(titre)
    for a, b, c in lignes:
        sous = " · ".join(s for s in (c, b) if s)
        out += '<div class="it"><b>%s</b>%s</div>' % (E(a), '<span>%s</span>' % E(sous) if sous else "")
    return out


def tags(items):
    return '<div class="tags">%s</div>' % "".join("<i>%s</i>" % E(t) for t in items) if items else ""


BASE = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { width: 210mm; height: 297mm; overflow: hidden; font-family: "Inter","Ubuntu","Noto Sans","Liberation Sans","DejaVu Sans",Arial,sans-serif; font-size: 10.8pt; line-height: 1.42; color: #1c1c24; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
h1 { margin: 0; font-size: 24pt; line-height: 1.1; }
h2 { margin: 16pt 0 5pt; font-size: 9.4pt; letter-spacing: .09em; text-transform: uppercase; color: %(acc)s; }
p { margin: 0 0 4pt; }
.it { margin: 0 0 7pt; } .it b { display: block; } .it span { display: block; color: #5a5f73; font-size: 9.6pt; }
.tags i { display: inline-block; font-style: normal; font-size: 9.4pt; padding: 2pt 8pt; margin: 0 3pt 3pt 0; border-radius: 99pt; background: %(tag)s; color: %(tagc)s; }
.contact { font-size: 9pt; }
"""


def css(acc, tag, tagc, extra=""):
    return (BASE % {"acc": acc, "tag": tag, "tagc": tagc}) + extra


def tete_contact(d, couleur="#44485a"):
    c = list(d["contact"])
    if d["github"]: c.append(d["github"])
    if d["linkedin"]: c.append(d["linkedin"])
    return '<div class="contact" style="color:%s">%s</div>' % (couleur, E("  ·  ".join(c)))


def modele_classique(d, cyber=False):
    acc = "#3b5bdb" if not cyber else "#0f766e"
    sty = css(acc, "#e8ecff" if not cyber else "#d9f3ef", "#2a3a8f" if not cyber else "#0b4f49", """
.haut { display: flex; align-items: center; gap: 16pt; padding: 18mm 16mm 7mm; border-bottom: 3pt solid %(a)s; }
.haut img { width: 28mm; height: 28mm; border-radius: 50%%; object-fit: cover; flex: none; }
.titre { color: #44485a; margin: 3pt 0 3pt; font-size: 10.4pt; }
.cols { display: flex; gap: 11mm; padding: 4mm 16mm 0; }
.cols > div { flex: 1; min-width: 0; }
""" % {"a": acc})
    haut = '<div class="haut">%s<div><h1>%s</h1><div class="titre">%s</div>%s</div></div>' % (
        '<img src="%s">' % d["photo"] if d["photo"] else "", E(d["nom"]), E(d["titre"]), tete_contact(d))
    g = ""
    if d["profil"]: g += "<h2>Profil</h2><p>%s</p>" % E(d["profil"])
    if d["comp"]: g += "<h2>Compétences</h2>" + tags(d["comp"])
    g += bloc("Certifications", d["certs"])
    if cyber and d["projets"]: g += bloc("Projets & labs", d["projets"])
    r = bloc("Expérience", d["xp"]) + bloc("Formation", d["forma"])
    if d["int"]: r += "<h2>Centres d'intérêt</h2>" + tags(d["int"])
    return "<style>%s</style>%s<div class='cols'><div>%s</div><div>%s</div></div>" % (sty, haut, g, r)


def modele_sobre(d):
    sty = css("#000", "#eee", "#000", """
body { padding: 17mm 18mm; font-size: 10.8pt; }
h1 { font-size: 24pt; } h2 { border-bottom: 0.6pt solid #000; padding-bottom: 1.5pt; color: #000; margin-top: 11pt; }
.titre { margin: 3pt 0 2pt; font-size: 10.6pt; }
""")
    haut = '<h1>%s</h1><div class="titre">%s</div>%s' % (E(d["nom"]), E(d["titre"]), tete_contact(d, "#000"))
    corps = ""
    if d["profil"]: corps += "<h2>Profil</h2><p>%s</p>" % E(d["profil"])
    if d["comp"]: corps += "<h2>Compétences</h2><p>%s</p>" % E(" · ".join(d["comp"]))
    corps += bloc("Expérience professionnelle", d["xp"]) + bloc("Formation", d["forma"]) + bloc("Certifications", d["certs"])
    if d["int"]: corps += "<h2>Centres d'intérêt</h2><p>%s</p>" % E(" · ".join(d["int"]))
    return "<style>%s</style>%s%s" % (sty, haut, corps)


def construire(modele, P):
    d = donnees(P)
    corps = modele_sobre(d) if modele == "sobre" else modele_classique(d, cyber=(modele == "cyber"))
    return '<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>CV %s</title></head><body>%s</body></html>' % (E(d["nom"]), corps), d


def moteur():
    """(nom, fonction(html, pdf)) du 1er outil trouvé, sinon None"""
    if shutil.which("weasyprint"):
        return "weasyprint", lambda h, p: subprocess.run(["weasyprint", h, p], capture_output=True, timeout=120).returncode == 0
    for nom in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave", "brave-browser", "chrome"):
        b = shutil.which(nom)
        if b:
            def f(h, p, b=b):
                r = subprocess.run([b, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                                    "--print-to-pdf=" + p, "file://" + h], capture_output=True, timeout=120)
                return os.path.exists(p) and os.path.getsize(p) > 1000
            return nom, f
    if shutil.which("wkhtmltopdf"):
        return "wkhtmltopdf", lambda h, p: subprocess.run(["wkhtmltopdf", "-q", "--page-size", "A4", "-B", "0", "-T", "0", "-L", "0", "-R", "0", h, p], capture_output=True, timeout=120).returncode == 0 and os.path.exists(p)
    return None


def notifier(titre, texte):
    try: subprocess.run(["notify-send", titre, texte])
    except Exception: pass


def main():
    arg = (sys.argv[1] if len(sys.argv) > 1 else "classique").lower()
    if arg == "moteur":
        m = moteur(); print(m[0] if m else "aucun"); return 0
    if arg not in MODELES: print("modèle inconnu : " + arg, file=sys.stderr); return 2
    chemin = os.path.join(D, "pro.conf")
    if not os.path.exists(chemin): notifier("📄 Mon CV", "Je ne trouve pas ~/FichePerso/pro/pro.conf"); return 1
    P = lire(chemin)
    page, d = construire(arg, P)
    os.makedirs(SORTIE, exist_ok=True)
    base = os.path.join(SORTIE, "CV-%s-%s" % ("-".join((d["nom"] or "moi").title().split()), arg))
    h, p = base + ".html", base + ".pdf"
    open(h, "w", encoding="utf-8").write(page)
    m = moteur()
    if m and m[1](h, p):
        subprocess.Popen(["xdg-open", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        notifier("✅ CV prêt (%s)" % arg, p.replace(os.path.expanduser("~"), "~")); return 0
    subprocess.Popen(["xdg-open", h], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    notifier("📄 CV ouvert dans le navigateur", "Aucun outil PDF trouvé : Ctrl+P → « Enregistrer au format PDF » (A4, sans marges)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
