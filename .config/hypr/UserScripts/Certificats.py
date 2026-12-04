#!/usr/bin/env python3
"""🏆 Mes certificats et projets : tes PDF de certificats rangés par thème, les projets de ta fiche pro, et un choix de ceux à mettre sur le CV.
   Certificats.py            → ouvre la page (Échap = fermer)
   Certificats.py choisir    → liste rofi : choisis un certificat, il s'ouvre
   Certificats.py liste      → texte (terminal)      Certificats.py dossier  → ouvre le dossier des certificats
   Dossier lu : ~/Documents/Certificats/<sous-dossier>/*.pdf  (un PDF ajouté apparaît tout seul).
   Titres, organismes et dates : ~/FichePerso/pro/certificats.conf  (une ligne : fichier | titre | organisme | AAAA-MM-JJ) ; un PDF absent du fichier
   apparaît avec son nom de fichier, sans date (rien n'est inventé).
   ➕ « Mettre à jour ma fiche pro » : tu coches les certificats à mettre sur le CV → les lignes CERTIFICAT= de pro.conf sont réécrites (copie pro.conf.bak avant)."""
import os, sys, re, subprocess, shutil, datetime as dt

RACINE = os.path.expanduser("~/Documents/Certificats")
D = os.path.expanduser("~/FichePerso/pro")
CONF = os.path.join(D, "certificats.conf")
PROCONF = os.path.join(D, "pro.conf")
THEMES = [("cybersecurite", "🛡️", "Cybersécurité", "Cyber"), ("devellopement", "🖥️", "Développement", "Dév"), ("maintenance", "🔧", "Maintenance", "Maintenance")]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def lire_conf(chemin=None):
    """{nom_de_fichier: (titre, organisme, date iso)}"""
    d = {}
    try:
        for l in open(chemin or CONF, encoding="utf-8"):
            l = l.strip()
            if not l or l.startswith("#"): continue
            p = [x.strip() for x in l.split("|")] + ["", "", "", ""]
            d[p[0]] = (p[1], p[2], p[3])
    except OSError:
        pass
    return d


def titre_depuis_fichier(nom):
    t = os.path.splitext(nom)[0]; t = re.sub(r"[_\-]+", " ", t)
    return re.sub(r"\s+", " ", t).strip() or nom


def lire_date(iso):
    try: return dt.date.fromisoformat(iso)
    except (ValueError, TypeError): return None


def date_courte(iso):
    d = lire_date(iso)
    return "%s %d" % (MOIS[d.month - 1], d.year) if d else ""


def date_longue(iso):
    d = lire_date(iso)
    return "%d %s %d" % (d.day, MOIS[d.month - 1], d.year) if d else ""


def scanner(racine=None, conf=None):
    """→ liste de dict(theme, fichier, chemin, titre, org, date), triée par thème puis date récente d'abord"""
    racine = racine or RACINE; conf = conf if conf is not None else lire_conf()
    out = []
    for dossier, _i, _n, _t in THEMES:
        rep = os.path.join(racine, dossier)
        try: noms = sorted(os.listdir(rep))
        except OSError: continue
        for nom in noms:
            if not nom.lower().endswith(".pdf"): continue
            t, o, d = conf.get(nom, ("", "", ""))
            out.append({"theme": dossier, "fichier": nom, "chemin": os.path.join(rep, nom), "titre": t or titre_depuis_fichier(nom), "org": o, "date": d})
    ordre = {t[0]: i for i, t in enumerate(THEMES)}
    out.sort(key=lambda c: (ordre[c["theme"]], -(lire_date(c["date"]) or dt.date.min).toordinal(), c["titre"]))
    return out


def ligne_pro(c): return "CERTIFICAT=%s | %s | %s" % (c["titre"], date_courte(c["date"]), c["org"])


def actuels(texte_conf):
    """titres déjà présents dans pro.conf (lignes CERTIFICAT=)"""
    return [l.split("=", 1)[1].split("|")[0].strip() for l in texte_conf.splitlines() if l.startswith("CERTIFICAT=")]


def reecrire_pro(texte_conf, choisis):
    """remplace TOUTES les lignes CERTIFICAT= par celles des certificats choisis (à la place de la 1re) ; le reste est inchangé"""
    nouvelles = [ligne_pro(c) for c in choisis]
    out = []; mis = False
    for l in texte_conf.split("\n"):
        if l.startswith("CERTIFICAT="):
            if not mis: out += nouvelles; mis = True
            continue
        out.append(l)
    if not mis:
        out += nouvelles
    return "\n".join(out)


def projets():
    """[(nom, lien)] depuis les lignes PROJET= de pro.conf"""
    res = []
    try:
        for l in open(PROCONF, encoding="utf-8"):
            if l.startswith("PROJET="):
                p = [x.strip() for x in l.split("=", 1)[1].split("|")] + ["", "", ""]
                if p[0]: res.append((p[0], p[2]))
    except OSError:
        pass
    return res


def ouvrir(chemin):
    subprocess.Popen(["xdg-open", chemin], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def lien_web(l): return l if l.startswith("http") else "https://" + l


def sauver_pro(choisis):
    """→ chemin de la copie de sécurité"""
    avant = open(PROCONF, encoding="utf-8").read()
    bak = PROCONF + ".bak"; shutil.copyfile(PROCONF, bak)
    tmp = PROCONF + ".tmp"; open(tmp, "w", encoding="utf-8").write(reecrire_pro(avant, choisis)); os.replace(tmp, PROCONF)
    return bak


def theme_info(code): return next(t for t in THEMES if t[0] == code)


# ───────────── fenêtre ─────────────
def fenetre():
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("certificats")
    css = b"""
    window { background-color: rgba(23, 21, 34, 0.94); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .gros { font-size: 20px; font-weight: 800; }
    .theme { color: #9a94b8; font-weight: bold; font-size: 12px; }
    .muted { color: #9a94b8; font-size: 12px; }
    .carte { background-color: alpha(white, 0.05); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    button.chip { border-radius: 999px; padding: 4px 14px; }
    button.chip-actif { background-color: #89b4fa; color: #11111b; font-weight: bold; }
    button.go { background-color: #56d6c0; color: #11111b; font-weight: bold; border-color: #56d6c0; }
    """
    p = Gtk.CssProvider()
    try: p.load_from_data(__import__("CouleurCava").teinter(css))
    except Exception: p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    V = Gtk.Orientation.VERTICAL

    def cls(w, *n):
        for x in n:
            if x: w.get_style_context().add_class(x)
        return w

    def L(t, *n, wrap=False):
        l = cls(Gtk.Label(label=t, xalign=0), *n); l.set_line_wrap(wrap); return l

    win = Gtk.Window(title="Certificats"); win.set_default_size(980, 760)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    etat = {"filtre": "tous", "liste": scanner()}
    corps = Gtk.Box(orientation=V, spacing=12); corps.set_border_width(18)
    tete = Gtk.Box(spacing=8); titre = L("", "gros"); tete.pack_start(titre, True, True, 0); corps.pack_start(tete, False, False, 0)
    puces = Gtk.Box(spacing=8); corps.pack_start(puces, False, False, 0)
    zone = Gtk.Box(orientation=V, spacing=4)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(zone)
    carte = cls(Gtk.EventBox(), "carte"); cb = Gtk.Box(orientation=V); cb.set_border_width(12); cb.pack_start(sc, True, True, 0); carte.add(cb)
    corps.pack_start(carte, True, True, 0)
    bas = Gtk.Box(spacing=8); corps.pack_start(bas, False, False, 0)
    info = L("", "muted", wrap=True); corps.pack_start(info, False, False, 0)
    win.add(corps)

    def vider(b):
        for c in b.get_children(): b.remove(c)

    def dessiner(*_):
        vider(puces); vider(zone)
        liste = etat["liste"]; titre.set_text("🏆  Mes certificats  ·  %d au total" % len(liste))
        choix = [("tous", "Tous %d" % len(liste))] + [(t[0], "%s %d" % (t[3], sum(1 for c in liste if c["theme"] == t[0]))) for t in THEMES]
        for code, lib in choix:
            b = cls(Gtk.Button(label=lib), "chip", "chip-actif" if etat["filtre"] == code else "")
            b.connect("clicked", lambda _b, c=code: (etat.update(filtre=c), dessiner())); puces.pack_start(b, False, False, 0)
        for code, ico, nom, _c in THEMES:
            lst = [c for c in liste if c["theme"] == code and etat["filtre"] in ("tous", code)]
            if not lst: continue
            zone.pack_start(cls(Gtk.Label(label="%s  %s" % (ico, nom.upper()), xalign=0), "theme"), False, False, 6)
            for c in lst:
                r = Gtk.Box(spacing=10); r.pack_start(Gtk.Label(label=c["titre"], xalign=0), True, True, 0)
                sub = " · ".join(x for x in (c["org"], date_longue(c["date"])) if x)
                r.pack_start(L(sub, "muted"), False, False, 0)
                b = Gtk.Button(label="📄 Ouvrir"); b.connect("clicked", lambda _b, ch=c["chemin"]: ouvrir(ch)); r.pack_end(b, False, False, 0)
                zone.pack_start(r, False, False, 2)
        pr = projets()
        if pr and etat["filtre"] == "tous":
            zone.pack_start(cls(Gtk.Label(label="🐙  PROJETS", xalign=0), "theme"), False, False, 10)
            for nom, lien in pr:
                r = Gtk.Box(spacing=10); r.pack_start(Gtk.Label(label=nom, xalign=0), True, True, 0)
                r.pack_start(L(lien, "muted"), False, False, 0)
                if lien:
                    b = Gtk.Button(label="🔗 Ouvrir"); b.connect("clicked", lambda _b, l=lien: ouvrir(lien_web(l))); r.pack_end(b, False, False, 0)
                zone.pack_start(r, False, False, 2)
        if not liste: zone.pack_start(L("Aucun PDF trouvé dans %s" % RACINE.replace(os.path.expanduser("~"), "~"), "muted"), False, False, 8)
        zone.show_all(); puces.show_all()
        info.set_text("Un PDF ajouté dans les dossiers apparaît ici au prochain lancement. Titres et dates : ~/FichePerso/pro/certificats.conf   ·   Échap = fermer")

    def mettre_a_jour(*_):
        try: deja = actuels(open(PROCONF, encoding="utf-8").read())
        except OSError: info.set_text("Je ne trouve pas pro.conf"); return
        dlg = Gtk.Dialog(title="Mettre à jour ma fiche pro", transient_for=win, modal=True)
        dlg.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Écrire dans pro.conf", Gtk.ResponseType.OK)
        dlg.set_default_size(620, 560); box = dlg.get_content_area(); box.set_spacing(6); box.set_border_width(12)
        box.pack_start(L("Coche les certificats à mettre sur le CV (4 ou 5 suffisent pour une page) :", "muted", wrap=True), False, False, 0)
        sc2 = Gtk.ScrolledWindow(); sc2.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); inner = Gtk.Box(orientation=V, spacing=2); sc2.add(inner)
        box.pack_start(sc2, True, True, 0); cases = []
        for c in etat["liste"]:
            cbx = Gtk.CheckButton(label="%s  (%s)" % (c["titre"], " · ".join(x for x in (c["org"], date_courte(c["date"])) if x)))
            cbx.set_active(c["titre"] in deja); inner.pack_start(cbx, False, False, 0); cases.append((cbx, c))
        dlg.show_all(); r = dlg.run(); choisis = [c for cbx, c in cases if cbx.get_active()]; dlg.destroy()
        if r != Gtk.ResponseType.OK: return
        if not choisis: info.set_text("Rien de coché : pro.conf n'a pas changé."); return
        choisis.sort(key=lambda c: -(lire_date(c["date"]) or dt.date.min).toordinal())
        bak = sauver_pro(choisis)
        info.set_text("✅ %d certificat(s) écrits dans pro.conf (copie de l'ancien : %s). Refais ton CV : 💼 Pro… → 🧾." % (len(choisis), bak.replace(os.path.expanduser("~"), "~")))

    b1 = cls(Gtk.Button(label="➕  Mettre à jour ma fiche pro"), "go"); b1.connect("clicked", mettre_a_jour); bas.pack_start(b1, False, False, 0)
    b2 = Gtk.Button(label="📂  Ouvrir le dossier"); b2.connect("clicked", lambda *_: ouvrir(RACINE)); bas.pack_start(b2, False, False, 0)
    dessiner(); win.show_all(); Gtk.main()


def deja_ouvert():
    """vrai si une AUTRE fenêtre de cet outil tourne déjà (sans compter ce processus ni le shell qui l'a lancé)"""
    moi = {os.getpid(), os.getppid()}
    r = subprocess.run(["pgrep", "-f", r"python3?\s.*Certificats\.py(\s|$)"], capture_output=True, text=True)
    return any(int(p) not in moi for p in r.stdout.split())


def main(argv):
    a = argv[1] if len(argv) > 1 else ""
    if a == "dossier": ouvrir(RACINE); return 0
    if a == "liste":
        for c in scanner(): print("%-14s %-48s %-26s %s" % (c["theme"], c["titre"], c["org"], date_longue(c["date"])))
        return 0
    if a == "choisir":
        liste = scanner()
        if not liste: subprocess.run(["notify-send", "🏆 Certificats", "Aucun PDF dans " + RACINE]); return 1
        lignes = ["%s  %s%s" % (theme_info(c["theme"])[1], c["titre"], (" · " + date_courte(c["date"])) if c["date"] else "") for c in liste]
        th = (subprocess.run(["bash", os.path.join(os.path.dirname(os.path.abspath(__file__)), "RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
              or os.path.expanduser("~/.config/hypr/rofi/themes/Cava-Verre-opaque.rasi"))
        r = subprocess.run(["rofi", "-dmenu", "-i", "-format", "i", "-p", "📄 Certificat", "-theme", th, "-mesg", "Choisis un certificat : il s'ouvre"],
                           input="\n".join(lignes), capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip().isdigit(): ouvrir(liste[int(r.stdout)]["chemin"])
        return 0
    if a in ("-h", "--help"): print(__doc__); return 0
    if deja_ouvert(): return 0
    fenetre(); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
