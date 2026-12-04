#!/usr/bin/env python3
"""⏳ Temps d'écran : combien de temps chaque application a été au premier plan, aujourd'hui et cette semaine.
   TempsEcran.py panneau → ouvre le panneau (clic sur le sablier de la Waybar, ou Super+Z → Barres)
   TempsEcran.py menu    → menu rofi (clic droit sur le sablier) : aide, pause, ignorer une appli, remise à zéro
   TempsEcran.py waybar  → texte JSON du sablier (lance aussi le suivi s'il ne tourne pas)
   TempsEcran.py demon   → le suivi en arrière-plan (lancé tout seul) : toutes les 5 s, il note l'application active
   TempsEcran.py etat    → résumé dans le terminal
Rien n'est envoyé nulle part : un petit fichier par jour dans ~/.local/share/temps-ecran/ (AAAA-MM-JJ.json).
On ne note que le NOM de l'application (pas le contenu, pas le titre de la fenêtre)."""
import os, sys, json, math, time, subprocess, fcntl, traceback, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DATA = os.path.expanduser("~/.local/share/temps-ecran")
REGLAGES = os.path.expanduser("~/.local/state/temps-ecran.json")     # {"pause": bool, "ignore": [classes]}
PAS = 5                                                                # secondes entre deux relevés
AIDE = "❓  Comment ça marche ?"
EXPLICATION = [
    "⏳ Toutes les 5 secondes, un petit suivi en arrière-plan note quelle application est au premier plan, et ajoute 5 secondes à son compteur du jour.",
    "🔒 Seul le NOM de l'application est noté (jamais le contenu ni le titre de la fenêtre). Tout reste dans ~/.local/share/temps-ecran/, rien ne sort de ton PC.",
    "⏳ Le sablier de la Waybar affiche le total du jour ; un clic ouvre le panneau (anneau par application, onglet Semaine).",
    "😴 Pas de relevé quand l'écran est verrouillé, ni en pause (menu → Mettre en pause).",
    "🚫 « Ignorer une application » l'enlève du compte (ex. le lecteur de musique). « Remettre à zéro » efface seulement aujourd'hui.",
]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
J3 = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
BEAUX = {"kitty": "Terminal (Kitty)", "firefox": "Firefox", "zen": "Zen Browser", "zen-browser": "Zen Browser", "obsidian": "Obsidian",
         "code": "VS Code", "discord": "Discord", "thunar": "Fichiers", "org.gnome.nautilus": "Fichiers", "spotify": "Spotify",
         "com.super_productivity.superproductivity": "Super Productivity", "org.keepassxc.keepassxc": "KeePassXC", "mpv": "mpv",
         "brave-browser": "Brave", "chromium": "Chromium", "google-chrome": "Chrome", "telegram-desktop": "Telegram"}
COULEURS = ["#c678dd", "#74c7ec", "#a6e3a1", "#f9e2af", "#fab387", "#f38ba8", "#89b4fa", "#b3aec6"]


_VERROUS = []


def verrou(nom):
    """Une seule fenêtre à la fois (verrou de fichier ; plus fiable que pgrep, qui comptait aussi le « sh -c » de Waybar)."""
    f = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), nom + ".lock"), "w")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return False
    _VERROUS.append(f); return True


def journal_erreur(nom):
    """Si la fenêtre plante, on note pourquoi dans ~/.cache/<nom>-erreur.log et on prévient."""
    d = os.path.expanduser("~/.cache"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, nom + "-erreur.log")
    with open(p, "w", encoding="utf8") as f: f.write(traceback.format_exc())
    subprocess.Popen(["notify-send", "-a", nom, "⚠️ " + nom + " : erreur", "Détail dans " + p])


# ───────────── données ─────────────
def jour_fichier(d): return os.path.join(DATA, d.isoformat() + ".json")


def lire_jour(d):
    try:
        with open(jour_fichier(d), encoding="utf8") as f: j = json.load(f)
        return {k: int(v) for k, v in j.get("apps", {}).items()}
    except (OSError, ValueError, AttributeError):
        return {}


def ecrire_jour(d, apps):
    os.makedirs(DATA, exist_ok=True)
    p = jour_fichier(d)
    with open(p + ".t", "w", encoding="utf8") as f: json.dump({"apps": apps}, f, ensure_ascii=False)
    os.replace(p + ".t", p)


def reglages():
    try:
        with open(REGLAGES, encoding="utf8") as f: r = json.load(f)
    except (OSError, ValueError):
        r = {}
    return {"pause": bool(r.get("pause")), "ignore": [x for x in r.get("ignore", []) if isinstance(x, str)]}


def sauver_reglages(r):
    os.makedirs(os.path.dirname(REGLAGES), exist_ok=True)
    with open(REGLAGES + ".t", "w", encoding="utf8") as f: json.dump(r, f, ensure_ascii=False)
    os.replace(REGLAGES + ".t", REGLAGES)


def beau(classe):
    c = classe.lower()
    if c in BEAUX: return BEAUX[c]
    x = classe.split(".")[-1] if "." in classe else classe
    return x.replace("-", " ").replace("_", " ").strip().capitalize() or classe


def sans_ignores(apps):
    ign = set(reglages()["ignore"])
    return {k: v for k, v in apps.items() if k not in ign}


def trier(apps):
    return sorted(apps.items(), key=lambda kv: -kv[1])


def duree(s):
    m = int(round(s / 60))
    if s < 30: return "0 min"
    if m < 60: return f"{m} min"
    return f"{m // 60} h {m % 60:02d}"


def date_fr(d): return f"{JOURS[d.weekday()].capitalize()} {d.day} {MOIS[d.month - 1]}"


# ───────────── le suivi ─────────────
def classe_active():
    try:
        r = subprocess.run(["hyprctl", "activewindow", "-j"], capture_output=True, text=True, timeout=3)
        return (json.loads(r.stdout).get("class") or "").strip() if r.returncode == 0 and r.stdout.strip() else ""
    except Exception:
        return ""


def ecran_verrouille():
    return subprocess.run(["pgrep", "-x", "hyprlock"], capture_output=True).returncode == 0


def demon_actif():
    r = subprocess.run(["pgrep", "-fc", "TempsEcran.py demon"], capture_output=True, text=True).stdout.strip()
    return r not in ("", "0")


def lancer_demon():
    if not demon_actif():
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "demon"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def demon():
    r = subprocess.run(["pgrep", "-fc", "TempsEcran.py demon"], capture_output=True, text=True).stdout.strip()
    if r not in ("", "0", "1"): return                       # déjà un suivi en route
    while True:
        try:
            if not reglages()["pause"] and not ecran_verrouille():
                c = classe_active()
                if c:
                    d = dt.date.today(); apps = lire_jour(d)
                    apps[c] = apps.get(c, 0) + PAS
                    ecrire_jour(d, apps)
        except Exception:
            pass
        time.sleep(PAS)


# ───────────── rofi ─────────────
def theme():
    try:
        p = subprocess.run(["bash", os.path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
        return ["-theme", p] if p and os.path.isfile(p) else []
    except Exception:
        return []


def rofi(prompt, lignes, mesg=None, lines=10):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, *theme(), "-no-custom", "-theme-str", f"listview {{ lines: {lines}; }} element-icon {{ enabled: false; }}"]
    if mesg: cmd += ["-mesg", mesg]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return None if r.returncode else r.stdout.rstrip("\n")


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Temps d'écran", t, c])


def menu():
    while True:
        r = reglages()
        lignes = ["📊  Ouvrir le panneau",
                  "▶️  Reprendre le suivi" if r["pause"] else "⏸️  Mettre en pause le suivi",
                  "🚫  Ignorer une application", "🗑️  Remettre à zéro aujourd'hui"]
        if r["ignore"]: lignes.append(f"👁️  Reprendre en compte une appli ignorée ({len(r['ignore'])})")
        c = rofi("⏳ Temps d'écran", lignes, lines=len(lignes))
        if c is None: return
        if c == AIDE: rofi("❓ Comment ça marche ?", EXPLICATION, lines=len(EXPLICATION))
        elif c.startswith("📊"): panneau(); return
        elif c[0] in "⏸▶":
            r["pause"] = not r["pause"]; sauver_reglages(r); signaler(); notif("⏳ Suivi en pause" if r["pause"] else "⏳ Suivi repris")
        elif c.startswith("🚫"):
            apps = trier(sans_ignores(lire_jour(dt.date.today())))
            if not apps: notif("Rien à ignorer pour l'instant"); continue
            ch = rofi("🚫 Ignorer laquelle ?", [f"{beau(k)}  ·  {duree(v)}" for k, v in apps], lines=min(len(apps), 12))
            if ch:
                i = [f"{beau(k)}  ·  {duree(v)}" for k, v in apps].index(ch)
                r["ignore"].append(apps[i][0]); sauver_reglages(r); signaler(); notif("🚫 Ignorée", beau(apps[i][0]))
        elif c.startswith("🗑️"):
            if rofi("🗑️ Remettre à zéro aujourd'hui ?", ["Oui, effacer aujourd'hui", "Non"], lines=2) == "Oui, effacer aujourd'hui":
                try: os.remove(jour_fichier(dt.date.today()))
                except OSError: pass
                signaler()
        elif c.startswith("👁️"):
            ch = rofi("👁️ Reprendre laquelle ?", [beau(k) for k in r["ignore"]], lines=min(len(r["ignore"]), 12))
            if ch:
                r["ignore"] = [k for k in r["ignore"] if beau(k) != ch]; sauver_reglages(r); signaler()


def signaler():
    subprocess.run(["pkill", "-RTMIN+15", "-x", "waybar"], stderr=subprocess.DEVNULL)


# ───────────── Waybar ─────────────
def waybar():
    lancer_demon()
    apps = sans_ignores(lire_jour(dt.date.today()))
    total = sum(apps.values())
    top = trier(apps)[:3]
    tip = "Temps d'écran aujourd'hui : " + duree(total) + ("  (suivi en pause)" if reglages()["pause"] else "")
    if top: tip += "\n" + "\n".join(f"{beau(k)} : {duree(v)}" for k, v in top)
    tip += "\n\nClic : panneau · clic droit : menu"
    print(json.dumps({"text": "⏳", "tooltip": tip, "class": "pause" if reglages()["pause"] else "ecran"}, ensure_ascii=False))


# ───────────── le panneau ─────────────
CSS = b"""
window { background-color: transparent; }
.fond { background-color: rgba(30, 27, 38, 0.97); border: 2px solid #6b4a8a; border-radius: 12px; padding: 14px; }
label.date { color: #b8b3c9; font-size: 13px; }
label.total { color: #e5b8f2; font-size: 15px; font-weight: bold; }
label.ligne { color: #e8e6f0; font-size: 13px; }
label.duree { color: #b8b3c9; font-size: 13px; }
label.vide { color: #b8b3c9; font-size: 13px; }
button { background-image: none; background-color: alpha(white, 0.08); color: #e8e6f0; border: 1px solid alpha(#c678dd, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 6px 14px; }
button:hover { background-color: alpha(#c678dd, 0.28); }
button.onglet:checked { background-color: #c678dd; color: #15131c; font-weight: bold; }
"""


def hexrgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def donnees_jour():
    apps = trier(sans_ignores(lire_jour(dt.date.today())))
    return apps, sum(v for _, v in apps)


def donnees_semaine():
    auj = dt.date.today(); res = []
    for i in range(6, -1, -1):
        d = auj - dt.timedelta(days=i)
        res.append((d, sum(sans_ignores(lire_jour(d)).values())))
    return res


def position_sous_pastille(largeur=420, haut_barre=44):
    """x où placer la fenêtre pour qu'elle tombe juste sous la pastille cliquée (là où est la souris)."""
    try:
        c = json.loads(subprocess.run(["hyprctl", "cursorpos", "-j"], capture_output=True, text=True, timeout=2).stdout)
        mons = json.loads(subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True, timeout=2).stdout)
        cx = c["x"]; m = next((m for m in mons if m["x"] <= cx < m["x"] + m["width"] / (m.get("scale") or 1)), mons[0])
        mw = m["width"] / (m.get("scale") or 1)
        return int(max(8, min(cx - m["x"] - largeur / 2, mw - largeur - 8)))
    except Exception:
        return None


def panneau():
    pidf = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "ecran-panneau.pid")
    if not verrou("ecran-panneau"):                     # déjà ouvert : un second clic sur la pastille le ferme
        try: os.kill(int(open(pidf).read().strip()), 15)
        except Exception: pass
        return
    with open(pidf, "w") as f: f.write(str(os.getpid()))
    x_pos = position_sous_pastille()
    import gi, deroulant
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    try:
        gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell; LS = True
    except Exception:
        LS = False
    try: import CouleurCava; css = CouleurCava.teinter(CSS)
    except Exception: css = CSS
    GLib.set_prgname("ecran-temps")
    w = Gtk.Window(title="⏳ Temps d'écran"); w.set_default_size(420, 10); w.set_resizable(False)
    if LS:      # vrai menu déroulant posé sur la barre, sous la pastille
        GtkLayerShell.init_for_window(w); GtkLayerShell.set_namespace(w, "ecran-temps")
        GtkLayerShell.set_layer(w, GtkLayerShell.Layer.OVERLAY)
        for e, m in ((GtkLayerShell.Edge.TOP, deroulant.HAUT_MENU), (GtkLayerShell.Edge.LEFT, max(0, (x_pos if x_pos is not None else 8) - deroulant.OREILLE))):   # même écart que les autres menus
            GtkLayerShell.set_anchor(w, e, True); GtkLayerShell.set_margin(w, e, m)
        try: GtkLayerShell.set_keyboard_mode(w, GtkLayerShell.KeyboardMode.ON_DEMAND)
        except Exception: pass
    else: w.set_decorated(False)
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    if LS: deroulant.souder(w)          # menu soudé à la barre (02/12)
    p = Gtk.CssProvider(); p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    etat = {"onglet": "jour", "plus": False, "pret": False, "arme": False, "dedans": False}

    def cls(x, c): x.get_style_context().add_class(c); return x

    fond = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12), "fond"); fond.set_border_width(16); w.add(fond)
    onglets = Gtk.Box(spacing=8); fond.pack_start(onglets, False, False, 0)
    corps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); fond.pack_start(corps, False, False, 0)
    boutons = {}
    for cle, lab in (("jour", "Aujourd'hui"), ("semaine", "Semaine")):
        b = cls(Gtk.ToggleButton(label=lab), "onglet"); boutons[cle] = b; onglets.pack_start(b, False, False, 0)

    def choisir(b, cle):
        if not b.get_active():
            if etat["onglet"] == cle: b.set_active(True)
            return
        etat["onglet"] = cle
        for k, o in boutons.items():
            if k != cle and o.get_active(): o.set_active(False)
        construire()

    for cle, b in boutons.items(): b.connect("toggled", choisir, cle)
    boutons["jour"].set_active(True)
    ba = cls(Gtk.Button(label="❓"), "aide"); ba.set_tooltip_text("Comment ça marche ?"); ba.set_no_show_all(True)   # 01/12 : ❓ caché
    ba.connect("clicked", lambda *_: subprocess.Popen(["python3", os.path.abspath(__file__), "menu"])); onglets.pack_end(ba, False, False, 0)
    bx = cls(Gtk.Button(label="✕"), "aide"); bx.set_tooltip_text("Fermer (ou Échap, ou re-clic sur le sablier)")
    bx.connect("clicked", lambda *_: Gtk.main_quit()); onglets.pack_end(bx, False, False, 0)

    def anneau(da, cr, apps, total):
        wd, hd = da.get_allocated_width(), da.get_allocated_height(); cx, cy = wd / 2, hd / 2; rr = min(wd, hd) / 2 - 12
        cr.set_line_width(18); cr.set_source_rgb(*hexrgb("#262233")); cr.arc(cx, cy, rr, 0, 2 * math.pi); cr.stroke()
        a0 = -math.pi / 2
        for i, (k, v) in enumerate(apps):
            a = 2 * math.pi * v / total
            cr.set_source_rgb(*hexrgb(COULEURS[i % len(COULEURS)])); cr.arc(cx, cy, rr, a0, a0 + max(a - 0.04, 0.02)); cr.stroke(); a0 += a
        cr.set_source_rgb(*hexrgb("#e8e6f0")); cr.select_font_face("Sans", 0, 1); cr.set_font_size(19)
        t = duree(total); e = cr.text_extents(t); cr.move_to(cx - e.width / 2 - e.x_bearing, cy + 2); cr.show_text(t)
        cr.set_source_rgb(*hexrgb("#b8b3c9")); cr.select_font_face("Sans", 0, 0); cr.set_font_size(11)
        t = "aujourd'hui"; e = cr.text_extents(t); cr.move_to(cx - e.width / 2 - e.x_bearing, cy + 20); cr.show_text(t)

    def barres(da, cr, jours):
        wd, hd = da.get_allocated_width(), da.get_allocated_height()
        mx = max([s for _, s in jours] + [60]); n = len(jours); lg = wd / n; bas = hd - 20
        for i, (d, s) in enumerate(jours):
            h = (bas - 22) * s / mx
            cr.set_source_rgb(*hexrgb("#e5b8f2" if d == dt.date.today() else "#6b4a8a"))
            cr.rectangle(i * lg + lg * 0.2, bas - h, lg * 0.6, max(h, 3)); cr.fill()
            cr.set_source_rgb(*hexrgb("#b8b3c9")); cr.select_font_face("Sans", 0, 0); cr.set_font_size(10)
            t = J3[d.weekday()]; e = cr.text_extents(t); cr.move_to(i * lg + lg / 2 - e.width / 2 - e.x_bearing, hd - 5); cr.show_text(t)
            t = duree(s).replace(" min", "m").replace(" h ", "h"); e = cr.text_extents(t); cr.move_to(i * lg + lg / 2 - e.width / 2 - e.x_bearing, bas - h - 5); cr.show_text(t)

    def construire():
        for c in corps.get_children(): corps.remove(c)
        if etat["onglet"] == "jour":
            apps, total = donnees_jour()
            ent = Gtk.Box(); ent.pack_start(cls(Gtk.Label(label=date_fr(dt.date.today()), xalign=0), "date"), True, True, 0)
            ent.pack_end(cls(Gtk.Label(label=duree(total), xalign=1), "total"), False, False, 0); corps.pack_start(ent, False, False, 0)
            if total <= 0:
                corps.pack_start(cls(Gtk.Label(label="Rien d'enregistré pour l'instant.", xalign=0), "vide"), False, False, 0)
            else:
                ds = apps[:5]; reste = sum(v for _, v in apps[5:])
                if reste > 0: ds = ds + [("autres", reste)]
                rangee = Gtk.Box(spacing=18)
                da = Gtk.DrawingArea(); da.set_size_request(140, 140); da.connect("draw", lambda d, cr: anneau(d, cr, ds, total)); rangee.pack_start(da, False, False, 0)
                lg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); lg.set_valign(Gtk.Align.CENTER)
                lignes = apps[:8] if etat["plus"] else apps[:3]
                for i, (k, v) in enumerate(lignes):
                    l = Gtk.Box(spacing=8)
                    pt = Gtk.Label(); pt.set_markup(f'<span foreground="{COULEURS[i % len(COULEURS)] if i < 5 else COULEURS[5 % len(COULEURS)]}">●</span>')
                    l.pack_start(pt, False, False, 0)
                    l.pack_start(cls(Gtk.Label(label=beau(k), xalign=0), "ligne"), True, True, 0)
                    l.pack_end(cls(Gtk.Label(label=duree(v), xalign=1), "duree"), False, False, 0); lg.pack_start(l, False, False, 0)
                rangee.pack_start(lg, True, True, 0); corps.pack_start(rangee, False, False, 0)
                if len(apps) > 3:
                    pb = Gtk.Button(label="VOIR MOINS ▴" if etat["plus"] else "VOIR PLUS ▸"); pb.set_halign(Gtk.Align.START)
                    pb.connect("clicked", lambda *_: (etat.update(plus=not etat["plus"]), construire())); corps.pack_start(pb, False, False, 0)
        else:
            jours = donnees_semaine(); tot = sum(s for _, s in jours)
            ent = Gtk.Box(); ent.pack_start(cls(Gtk.Label(label="7 derniers jours", xalign=0), "date"), True, True, 0)
            ent.pack_end(cls(Gtk.Label(label=duree(tot), xalign=1), "total"), False, False, 0); corps.pack_start(ent, False, False, 0)
            da = Gtk.DrawingArea(); da.set_size_request(380, 170); da.connect("draw", lambda d, cr: barres(d, cr, jours)); corps.pack_start(da, False, False, 0)
            corps.pack_start(cls(Gtk.Label(label=f"Moyenne : {duree(tot / 7)} par jour", xalign=0), "vide"), False, False, 0)
        corps.show_all(); w.resize(420, 10)

    def maj():
        if not etat["pret"]: return True
        construire(); return True

    def touche(_w, ev):
        if ev.keyval == Gdk.KEY_Escape: Gtk.main_quit()
        return False

    w.add_events(Gdk.EventMask.KEY_PRESS_MASK)
    w.connect("focus-in-event", lambda *_: (etat.update(arme=True), False)[1])
    w.connect("key-press-event", touche); w.connect("destroy", Gtk.main_quit)
    construire(); w.show_all()
    GLib.timeout_add(900, lambda: (etat.update(pret=True), False)[1])       # on n'écoute la perte de focus qu'après l'ouverture
    GLib.timeout_add(5000, maj)
    Gtk.main()


def etat_cmd():
    apps, total = donnees_jour()
    print("Aujourd'hui :", duree(total), "· suivi", "actif" if demon_actif() else "arrêté", "· pause" if reglages()["pause"] else "")
    for k, v in apps[:10]: print(f"  {beau(k):<24} {duree(v)}")


def main():
    a = sys.argv[1:] or ["panneau"]
    c = a[0]
    if c == "panneau":
        lancer_demon()
        try: panneau()
        except Exception: journal_erreur("ecran-temps")
    elif c == "menu": menu()
    elif c == "waybar": waybar()
    elif c == "demon": demon()
    elif c == "etat": etat_cmd()
    else: print(__doc__)


if __name__ == "__main__":
    main()
