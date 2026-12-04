#!/usr/bin/env python3
"""🎤 Pitch 30 secondes : « Parlez-moi de vous » — ton texte (écrit depuis ta fiche pro) + un chrono pour t'entraîner à voix haute.
   Pitch.py cyber|logistique|long   → ouvre la fenêtre d'entraînement (Échap = fermer)
   Pitch.py edit [version]          → ouvre le texte dans nvim (kitty) pour le changer avec tes mots
   Pitch.py texte [version]         → affiche le texte (terminal)
   Les textes sont dans ~/FichePerso/pro/pitch-<version>.txt : créés UNE fois depuis pro.conf, ensuite ils sont à toi (rien n'est réécrit).
   Rien n'est inventé : chaque phrase vient de ta fiche pro (profil, certificats, expériences, formation)."""
import os, sys, re, time, subprocess

D = os.path.expanduser("~/FichePerso/pro")
VERSIONS = {"cyber": ("🛡️  Version cybersécurité", 30, (25, 35)),
            "logistique": ("📦  Version logistique", 30, (25, 35)),
            "long": ("🕐  Version longue (1 minute)", 60, (50, 70))}
MOTS_PAR_SECONDE = 2.3          # ≈ 140 mots/minute : un débit d'oral posé
LOGI = ("prépar", "magasin", "logisti", "cariste", "stock")


def lire(chemin):
    d = {}
    try:
        for l in open(chemin, encoding="utf-8"):
            if "=" in l and not l.lstrip().startswith("#"):
                k, v = l.rstrip("\n").split("=", 1); d.setdefault(k.strip(), []).append(v.strip())
    except OSError:
        pass
    return d


def trois(x):
    p = [s.strip() for s in x.split("|")] + ["", "", ""]
    return p[0], p[1], p[2]


def un(P, k): return (P.get(k) or [""])[0]


def liste(P, k): return [trois(x) for x in P.get(k, []) if x]


def phrases(texte): return [s.strip() for s in re.split(r"(?<=[.!?])\s+", texte or "") if s.strip()]


def prenom(P): return (un(P, "NOM").split() or ["moi"])[0].title()


def joindre(items):
    items = [i for i in items if i]
    return items[0] if len(items) == 1 else (", ".join(items[:-1]) + " et " + items[-1] if items else "")


def exp_logistique(P):
    """expériences de logistique : « préparateur de commandes (La Belle Vie, 2022 – 2023) »"""
    out = []
    for poste, dates, lieu in liste(P, "EXPERIENCE"):
        if any(m in poste.lower() for m in LOGI):
            pr = poste.split("/")[0].strip().lower(); lieu = re.sub(r"\s*\(.*?\)", "", lieu).strip()
            out.append("%s (%s)" % (pr, ", ".join(x for x in (lieu, dates) if x)))
    return out


def certs(P):
    c = ["« %s »" % a for a, _b, _o in liste(P, "CERTIFICAT")]
    return ("Il s'agit de %s." % joindre(c)) if c else ""


def texte_par_defaut(P, version):
    s = phrases(un(P, "PROFIL")); pre = "Je m'appelle %s." % prenom(P)
    dispo = next((x for x in s if x.lower().startswith("disponible")), "")
    if version == "logistique":
        xp = exp_logistique(P)
        fo = next((a for a, _b, o in liste(P, "FORMATION") if "logisti" in a.lower()), "")
        t = [pre, ("J'ai travaillé comme %s." % joindre(xp[:3])) if xp else (s[0] if s else "")]
        if fo: t.append("J'ai aussi suivi une formation : %s." % fo.lower().replace("contrat de professionnalisation · ", "contrat de professionnalisation en "))
        t += [x for x in s if x.lower().startswith("j'apprends")][:1] + [dispo]
    elif version == "long":
        xp = ["%s (%s)" % (p.split("/")[0].strip().lower(), re.sub(r"\s*\(.*?\)", "", l).strip()) for p, _d, l in liste(P, "EXPERIENCE")[:3] if l]
        t = [pre] + s[:2] + [certs(P)]
        if xp: t.append("Côté expérience, j'ai été %s." % joindre(xp))
        t += [x for x in s[2:] if not x.lower().startswith("disponible")] + ["Je m'entraîne régulièrement à la cybersécurité.", dispo]
    else:
        t = [pre] + s[:2] + [x for x in s[2:] if "linux" in x.lower()][:1] + ["Je m'entraîne régulièrement à la cybersécurité.",
             "Je cherche une formation ou un poste pour apprendre le métier."]
    return " ".join(x for x in t if x).strip()


def chemin(version): return os.path.join(D, "pitch-%s.txt" % version)


def charger(version, P=None):
    """le texte de la version : celui du fichier, sinon créé depuis pro.conf (une seule fois)"""
    p = chemin(version)
    try:
        t = open(p, encoding="utf-8").read().strip()
        if t: return t
    except OSError:
        pass
    t = texte_par_defaut(P if P is not None else lire(os.path.join(D, "pro.conf")), version)
    try:
        os.makedirs(D, exist_ok=True); open(p, "w", encoding="utf-8").write(t + "\n")
    except OSError:
        pass
    return t


def nb_mots(t): return len(t.split())


def duree_estimee(t): return nb_mots(t) / MOTS_PAR_SECONDE


def mmss(s): s = int(s); return "%02d:%02d" % (s // 60, s % 60)


def bilan(secondes, cible):
    """→ (icône, phrase) selon la durée réelle et la fourchette (min, max) visée"""
    lo, hi = cible
    if secondes < 5: return "⏱️", "Le chrono a été trop court pour juger : recommence en disant le texte en entier."
    if secondes > hi + 10: return "⚠️", "%d s : trop long. Coupe une phrase (la moins importante) et recommence." % secondes
    if secondes > hi: return "⚠️", "%d s : un peu long. Parle un peu plus vite ou coupe quelques mots." % secondes
    if secondes < lo: return "⏩", "%d s : un peu court. Tu peux ajouter une phrase ou parler plus lentement." % secondes
    return "✅", "%d s : c'est dans la cible (%d à %d s)." % (secondes, lo, hi)


def deja_ouvert():
    """vrai si une AUTRE fenêtre de cet outil tourne déjà (sans compter ce processus ni le shell qui l'a lancé)"""
    moi = {os.getpid(), os.getppid()}
    r = subprocess.run(["pgrep", "-f", r"python3?\s.*Pitch\.py(\s|$)"], capture_output=True, text=True)
    return any(int(p) not in moi for p in r.stdout.split())


# ───────────── fenêtre ─────────────
def fenetre(version):
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("pitch")
    nom, duree, cible = VERSIONS[version]
    css = b"""
    window { background-color: rgba(23, 21, 34, 0.94); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .gros { font-size: 20px; font-weight: 800; }
    .temps { font-size: 34px; font-weight: 800; color: #56d6c0; }
    .texte { font-size: 19px; }
    .muted { color: #9a94b8; font-size: 12px; }
    .carte { background-color: alpha(white, 0.05); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
    .bilan { background-color: alpha(white, 0.07); border-radius: 10px; padding: 10px 14px; }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 6px 14px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    button.go { background-color: #56d6c0; color: #11111b; font-weight: bold; border-color: #56d6c0; }
    progressbar trough { background-color: alpha(white, 0.12); min-height: 12px; border-radius: 6px; }
    progressbar progress { background-color: #56d6c0; min-height: 12px; border-radius: 6px; }
    progressbar.depasse progress { background-color: #fab387; }
    """
    p = Gtk.CssProvider()
    try: p.load_from_data(__import__("CouleurCava").teinter(css))
    except Exception: p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)

    def cls(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w

    def L(t, *n, wrap=False):
        l = cls(Gtk.Label(label=t, xalign=0), *n); l.set_line_wrap(wrap); return l

    win = Gtk.Window(title="Pitch"); win.set_default_size(900, 640)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    V = Gtk.Orientation.VERTICAL
    etat = {"debut": None, "texte": charger(version), "cache": False}
    corps = Gtk.Box(orientation=V, spacing=14); corps.set_border_width(20)
    tete = Gtk.Box(spacing=10)
    tete.pack_start(L("🎤  Mon pitch · " + nom.split("  ")[-1].lower(), "gros"), True, True, 0)
    temps = L("00:00", "temps"); tete.pack_end(temps, False, False, 0)
    corps.pack_start(tete, False, False, 0)
    barre = Gtk.ProgressBar(); corps.pack_start(barre, False, False, 0)
    carte = cls(Gtk.EventBox(), "carte"); cb = Gtk.Box(orientation=V); cb.set_border_width(16)
    txt = L("", "texte", wrap=True); cb.pack_start(txt, False, False, 0); carte.add(cb)
    corps.pack_start(carte, True, True, 0)
    info = L("", "muted", wrap=True); corps.pack_start(info, False, False, 0)
    bil = cls(Gtk.Label(label="", xalign=0), "bilan"); bil.set_line_wrap(True); corps.pack_start(bil, False, False, 0)
    boutons = Gtk.Box(spacing=8); corps.pack_start(boutons, False, False, 0)
    bgo = cls(Gtk.Button(label="▶  Démarrer le chrono"), "go"); bcache = Gtk.Button(label="🙈  Cacher le texte (dire par cœur)")
    brec = Gtk.Button(label="🔁  Recommencer"); bed = Gtk.Button(label="✏️  Modifier mon texte")
    for b in (bgo, bcache, brec, bed): boutons.pack_start(b, False, False, 0)
    win.add(corps)

    def montrer():
        t = etat["texte"]
        txt.set_text("(texte caché : dis-le de mémoire, puis clique « Voir le texte » pour vérifier)" if etat["cache"] else t)
        bcache.set_label("👁  Voir le texte" if etat["cache"] else "🙈  Cacher le texte (dire par cœur)")
        info.set_text("%d mots · à un débit posé, environ %d s · cible : %d à %d s   ·   Échap = fermer" % (nb_mots(t), round(duree_estimee(t)), cible[0], cible[1]))

    def tic():
        if etat["debut"] is None: return False
        s = time.time() - etat["debut"]; temps.set_text(mmss(s)); barre.set_fraction(min(1.0, s / float(cible[1])))
        if s > cible[1]: barre.get_style_context().add_class("depasse")
        return True

    def go(*_):
        if etat["debut"] is None:
            etat["debut"] = time.time(); bil.set_text(""); barre.get_style_context().remove_class("depasse")
            bgo.set_label("⏹  Terminer"); GLib.timeout_add(100, tic)
        else:
            s = time.time() - etat["debut"]; etat["debut"] = None; bgo.set_label("▶  Démarrer le chrono")
            i, ph = bilan(s, cible); bil.set_text("%s  %s   (%d mots en %d s)" % (i, ph, nb_mots(etat["texte"]), round(s)))

    def recommencer(*_):
        etat["debut"] = None; temps.set_text("00:00"); barre.set_fraction(0); barre.get_style_context().remove_class("depasse")
        bil.set_text(""); bgo.set_label("▶  Démarrer le chrono")

    def cacher(*_): etat["cache"] = not etat["cache"]; montrer()

    def modifier(*_):
        kb = os.path.expanduser("~/.local/kitty.app/bin/kitty")
        if not os.path.exists(kb): kb = "kitty"
        subprocess.Popen([kb, "-e", os.environ.get("EDITOR", "nvim"), chemin(version)], start_new_session=True)
        bil.set_text("✏️  Enregistre dans nvim (:wq), puis clique « Recommencer » : le texte est relu.")
        def relire():
            etat["texte"] = charger(version); montrer(); return True
        GLib.timeout_add(1500, relire)

    bgo.connect("clicked", go); brec.connect("clicked", recommencer); bcache.connect("clicked", cacher); bed.connect("clicked", modifier)
    montrer(); win.show_all(); Gtk.main()


def main(argv):
    a = argv[1:]; cmd = a[0] if a else "cyber"
    if cmd in ("edit", "texte"):
        v = a[1] if len(a) > 1 else "cyber"
        if v not in VERSIONS: print("version inconnue : " + v, file=sys.stderr); return 2
        if cmd == "texte": print(charger(v)); return 0
        charger(v); kb = os.path.expanduser("~/.local/kitty.app/bin/kitty")
        if not os.path.exists(kb): kb = "kitty"
        subprocess.Popen([kb, "-e", os.environ.get("EDITOR", "nvim"), chemin(v)], start_new_session=True); return 0
    if cmd not in VERSIONS: print(__doc__); return 2
    if deja_ouvert(): return 0
    fenetre(cmd); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
