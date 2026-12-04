#!/usr/bin/env python3
"""🧩 Tiroir de la Waybar : masque ou montre les éléments de la barre, un par un.
   Tiroir.py tiroir   → ouvre le tiroir de tuiles (flèche ▾ dans la barre, ou Super+Z → Barres)
   Tiroir.py menu     → petit menu (clic droit sur la flèche) : aide, ouvrir le tiroir, tout réafficher
   Tiroir.py reset    → tout réafficher tout de suite (recharge la barre)
   Tiroir.py generer  → (automatique, appelé par WaybarStartup.sh) écrit la config filtrée et affiche son chemin ; rien si rien n'est masqué
   Tiroir.py etat     → liste ce qui est masqué (terminal)
Ton choix est dans ~/.local/state/waybar-masques.json. Ta vraie config Waybar n'est JAMAIS modifiée :
on fabrique une copie filtrée dans ~/.cache/waybar-tiroir/config, et Waybar démarre avec elle seulement s'il y a des masqués.
Dans un groupe, le premier élément non masqué devient le « chef » (celui qui reste affiché et ouvre les autres au survol)."""
import os, sys, json, re, copy, shutil, subprocess, time, fcntl, traceback

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
WB = os.path.join(HOME, ".config/hypr/waybar")
BASE = os.path.join(WB, "config")
ETAT = os.path.join(HOME, ".local/state/waybar-masques.json")
GEN_DIR = os.path.join(HOME, ".cache/waybar-tiroir")
GEN = os.path.join(GEN_DIR, "config")
STARTUP = os.path.join(HOME, ".config/hypr/scripts/WaybarStartup.sh")
ZONES = ("modules-left", "modules-center", "modules-right")
INTOUCHABLES = {"custom/tiroir"}          # la flèche ▾ ne peut pas être masquée (sinon plus moyen de revenir)
AIDE = "❓  Comment ça marche ?"
EXPLICATION = (
    "Chaque tuile est un élément de ta Waybar. Tuile allumée = visible, tuile éteinte et barrée = masqué. Tu masques ou montres un par un.\n"
    "Les tuiles sont rangées par groupe, comme dans ta barre. Dans un groupe à tiroir (ex. Audio), le premier élément non masqué reste affiché "
    "(le « chef ») et les autres s'ouvrent au survol. Si tu masques le chef, le suivant prend sa place. Si tout le groupe est masqué, il disparaît.\n"
    "Rien n'est supprimé : ta config reste intacte. « Appliquer » recharge la barre (1 seconde). Clic droit sur la flèche = menu (dont « tout réafficher »)."
)

NOMS = {
    "custom/panneau": "Panneau ◧",
    "custom/signal": "Signal téléphone",
    "image#claude": "Icône Claude",
    "custom/hypr_layout": "Disposition", "custom/cava_mviz": "Cava", "custom/playerctl": "Lecteur musique", "hyprland/window": "Titre fenêtre",
    "custom/rec": "Enregistreur", "custom/majs": "Mises à jour", "custom/epingle": "Tâche épinglée", "custom/menu": "Menu",
    "custom/light_dark": "Clair / sombre", "custom/file_manager": "Fichiers", "custom/tty": "Terminal", "custom/browser": "Navigateur",
    "custom/settings": "Réglages", "custom/swaync": "Notifications", "custom/dot_update": "MàJ des dots", "hyprland/workspaces#rw": "Bureaux",
    "clock#date": "Date", "clock": "Heure", "custom/weather2": "Météo", "idle_inhibitor": "Anti-veille", "custom/veille": "Anti-veille", "custom/hint": "Raccourcis (HINT)",
    "custom/airpods": "AirPods", "custom/profil": "Profil", "custom/hyprpicker": "Pipette couleur", "tray": "Zone de notification",
    "backlight": "Luminosité", "battery": "Batterie", "temperature": "Température", "cpu": "CPU", "power-profiles-daemon": "Mode d'énergie",
    "memory": "Mémoire", "disk": "Disque", "pulseaudio": "Volume", "pulseaudio#microphone": "Micro", "custom/nightlight": "Lumière nocturne",
    "custom/power": "Arrêt", "custom/lock": "Verrou", "keyboard-state": "Verr. Maj", "custom/keyboard": "Clavier", "network": "Wi-Fi",
    "custom/ecran": "Temps d'écran", "custom/dictee": "Dictée vocale", "custom/usage": "Consommation Claude",
    "bluetooth": "Bluetooth", "custom/reboot": "Redémarrer", "custom/quit": "Quitter", "custom/logout": "Déconnexion",
}
GROUPES = {
    "group/app_drawer": "Raccourcis d'applis", "group/notify": "Notifications", "group/heure": "Heure", "group/laptop": "Portable",
    "group/mobo_drawer": "Machine (CPU, mémoire…)", "group/audio": "Audio", "group/status": "Session", "group/connections": "Connexions",
    "group/usage": "Consommation Claude", "group/power": "Alimentation", "group/motherboard": "Machine",
}


def nom(m):
    if m in NOMS: return NOMS[m]
    base = m.split("/")[-1].split("#")[0].replace("_", " ").replace("-", " ")
    return base.capitalize()


# ───────────── lecture de la config Waybar (JSON avec commentaires et virgules en trop) ─────────────
def nettoyer(t):
    sortie, i, n, chaine = [], 0, len(t), False
    while i < n:                                            # 1) commentaires // et /* */ (hors chaînes)
        c = t[i]
        if chaine:
            sortie.append(c)
            if c == "\\" and i + 1 < n: sortie.append(t[i + 1]); i += 1
            elif c == '"': chaine = False
        elif c == '"': chaine = True; sortie.append(c)
        elif c == "/" and t[i + 1:i + 2] == "/":
            while i < n and t[i] != "\n": i += 1
            continue
        elif c == "/" and t[i + 1:i + 2] == "*":
            j = t.find("*/", i + 2); i = n if j < 0 else j + 2
            continue
        else: sortie.append(c)
        i += 1
    s = "".join(sortie)
    sortie, i, n, chaine = [], 0, len(s), False
    while i < n:                                            # 2) virgules juste avant } ou ] (hors chaînes)
        c = s[i]
        if chaine:
            sortie.append(c)
            if c == "\\" and i + 1 < n: sortie.append(s[i + 1]); i += 1
            elif c == '"': chaine = False
        elif c == '"': chaine = True; sortie.append(c)
        elif c == ",":
            j = i + 1
            while j < n and s[j] in " \t\r\n": j += 1
            if j < n and s[j] in "}]": i += 1; continue
            sortie.append(c)
        else: sortie.append(c)
        i += 1
    return "".join(sortie)


def lire(chemin, vus=None):
    vus = vus or set()
    chemin = os.path.realpath(os.path.expandvars(os.path.expanduser(chemin)))
    if chemin in vus: return {}
    vus.add(chemin)
    with open(chemin, encoding="utf8") as f: d = json.loads(nettoyer(f.read()))
    if not isinstance(d, dict): raise ValueError("config Waybar à plusieurs barres : non géré")
    res = {}
    for inc in d.get("include", []) or []:
        try: res.update(lire(inc, vus))
        except (OSError, ValueError): pass
    res.update({k: v for k, v in d.items() if k != "include"})
    return res


def charger_config():
    return lire(BASE)


# ───────────── choix de l'utilisateur ─────────────
def lire_caches():
    try:
        with open(ETAT, encoding="utf8") as f: d = json.load(f)
        return [m for m in d.get("caches", []) if isinstance(m, str)]
    except (OSError, ValueError, AttributeError):
        return []


def ecrire_caches(caches):
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    with open(ETAT + ".t", "w", encoding="utf8") as f: json.dump({"caches": sorted(set(caches))}, f, ensure_ascii=False, indent=1)
    os.replace(ETAT + ".t", ETAT)


# ───────────── filtre ─────────────
def filtrer(cfg, caches):
    cfg = copy.deepcopy(cfg)

    def f(liste):
        res = []
        for m in liste:
            if m in caches and m not in INTOUCHABLES: continue
            if m.startswith("group/") and isinstance(cfg.get(m), dict):
                cfg[m]["modules"] = f(cfg[m].get("modules", []))
                if not cfg[m]["modules"]: continue
            res.append(m)
        return res

    for z in ZONES:
        if isinstance(cfg.get(z), list): cfg[z] = f(cfg[z])
    return cfg


def generer():
    """Écrit la config filtrée et affiche son chemin. N'affiche rien (et efface l'ancienne) s'il n'y a rien à masquer ou en cas de doute."""
    caches = set(lire_caches())
    try:
        if not caches: raise ValueError("rien à masquer")
        cfg = filtrer(charger_config(), caches)
        if not any(cfg.get(z) for z in ZONES): raise ValueError("barre vide : on garde la normale")
        os.makedirs(GEN_DIR, exist_ok=True)
        with open(GEN + ".t", "w", encoding="utf8") as f: json.dump(cfg, f, ensure_ascii=False, indent=1)
        with open(GEN + ".t", encoding="utf8") as f: json.load(f)          # relecture : on ne sert jamais un fichier cassé
        os.replace(GEN + ".t", GEN)
        print(GEN)
    except Exception:
        try: os.remove(GEN)
        except OSError: pass


# ───────────── inventaire pour les tuiles ─────────────
def feuilles(cfg, groupe):
    res = []
    for m in cfg.get(groupe, {}).get("modules", []):
        if m.startswith("group/") and isinstance(cfg.get(m), dict): res += feuilles(cfg, m)
        else: res.append(m)
    return res


def sections(cfg):
    """[(titre, [modules], tiroir?)] dans l'ordre de la barre ; les éléments sans groupe sont réunis dans « Seuls »."""
    res, seuls, vus = [], [], set()
    for z in ZONES:
        for m in cfg.get(z, []) or []:
            if m.startswith("custom/separator") or m in INTOUCHABLES or m in vus: continue
            vus.add(m)
            if m.startswith("group/") and isinstance(cfg.get(m), dict):
                fs = [x for x in feuilles(cfg, m) if not x.startswith("custom/separator")]
                if fs: res.append((GROUPES.get(m, nom(m)), fs, "drawer" in cfg[m]))
            else: seuls.append(m)
    if seuls: res.append(("Éléments seuls", seuls, False))
    return res


def etat_tuile(mods, tiroir, m, caches):
    if m in caches: return "masqué"
    vis = [x for x in mods if x not in caches]
    if tiroir and len(mods) > 1: return "chef" if m == vis[0] else "au survol"
    return "visible"


def note_section(mods, tiroir, caches):
    if len(mods) < 2: return ""
    vis = [x for x in mods if x not in caches]
    if not vis: return "groupe masqué"
    if not tiroir: return ""
    if mods[0] in caches: return f"{nom(vis[0])} prend le relais"
    return f"chef : {nom(vis[0])}"


# ───────────── rechargement de la barre ─────────────
def relancer_barre():
    cmd = f'"{STARTUP}" --restart'
    env = os.environ
    if shutil.which("systemd-run"):
        r = subprocess.run(["systemd-run", "--user", "--collect", "--quiet", "--no-block", f"--unit=waybar-restart-tiroir-{int(time.time())}",
                            "--property=KillMode=none", "--setenv=WAYLAND_DISPLAY=" + env.get("WAYLAND_DISPLAY", ""),
                            "--setenv=XDG_RUNTIME_DIR=" + env.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"),
                            "--setenv=HYPRLAND_INSTANCE_SIGNATURE=" + env.get("HYPRLAND_INSTANCE_SIGNATURE", ""),
                            "--setenv=PATH=" + env.get("PATH", "/usr/local/bin:/usr/bin:/bin"),       # 01/12 : garde l'aiguillage Rofi (accordéon) pour les menus des pastilles
                            "/bin/bash", "-c", cmd], capture_output=True)
        if r.returncode == 0: return
    subprocess.Popen(["/bin/bash", "-c", cmd], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def barre_filtree_active():
    """True si la Waybar qui tourne utilise bien la config filtrée (ou s'il n'y a rien à filtrer)."""
    if not lire_caches(): return True
    r = subprocess.run(["pgrep", "-ax", "waybar"], capture_output=True, text=True)
    return GEN in r.stdout


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Tiroir", t, c])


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


def reset():
    ecrire_caches([]); relancer_barre(); notif("🧩 Barre complète", "Tous les éléments sont de nouveau affichés.")


# ───────────── la fenêtre ─────────────
CSS = b"""
window { background-color: transparent; }
.fond { background-color: rgba(30, 27, 38, 0.97); border: 2px solid #6b4a8a; border-radius: 12px; }
label.titre { color: #e5b8f2; font-size: 14px; font-weight: bold; }
label.compte { color: #b8b3c9; font-size: 12px; }
label.groupe { color: #d8d4e6; font-size: 12px; font-weight: bold; }
label.note { color: #e5b8f2; font-size: 11px; }
label.aide { color: #d8d4e6; font-size: 12px; }
label.statut { color: #a6e3a1; font-size: 12px; }
label.alerte { color: #fab387; font-size: 12px; }
.section { background-color: #262233; border-radius: 8px; padding: 8px; }
button { background-image: none; background-color: alpha(white, 0.08); color: #e8e6f0; border: 1px solid alpha(#c678dd, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 10px; }
button:hover { background-color: alpha(#c678dd, 0.28); }
button.tuile { background-color: #3a2a4a; border: 1px solid #c678dd; min-height: 48px; }
button.tuile:checked { background-color: #3a2a4a; }
button.tuile:not(:checked) { background-color: #15131c; border-color: #3a3550; color: #b8b3c9; }
button.tuile:not(:checked) label.tnom { text-decoration: line-through; }
label.tnom { font-size: 12px; font-weight: bold; }
label.tetat { font-size: 10px; }
button.valider { background-color: #c678dd; color: #15131c; font-weight: bold; }
"""


# 01/12 : habillage Super+Z par-dessus l'ancien style (cartes, tuiles fines et arrondies, couleur Cava)
STYLE_SICA = b"""
.fond { background-color: transparent; border: none; border-radius: 0; }
.section { border: 1px solid #2b2e38; background-color: alpha(#1a1c23, 0.80); border-radius: 12px; padding: 10px 12px; }
label.groupe { color: #ecedf2; font-size: 11px; font-weight: bold; letter-spacing: 1px; }
label.note { color: #8d92a3; font-size: 10.5px; }
button { border-radius: 10px; border-color: #2b2e38; background-color: alpha(#1a1c23, 0.85); }
button:hover { border-color: #c678dd; background-color: alpha(#c678dd, 0.16); }
button.tuile { border-radius: 10px; min-height: 42px; background-color: alpha(#c678dd, 0.22); border: 1px solid #c678dd; }
button.tuile:checked { background-color: alpha(#c678dd, 0.22); }
button.tuile:not(:checked) { background-color: alpha(#0e0f14, 0.60); border-color: #2b2e38; color: #8d92a3; }
label.tnom { font-size: 11.5px; } label.tetat { font-size: 10px; color: #8d92a3; }
button.valider { background-color: alpha(#c678dd, 0.30); color: #ecedf2; border-color: #c678dd; font-weight: bold; }
scrolledwindow, viewport { background-color: transparent; }
"""


def tiroir():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    try: import CouleurCava; css = CouleurCava.teinter(CSS)
    except Exception: css = CSS
    import StyleSica as SS                                  # 01/12 : habillage de Super+Z (maquette validée)
    try: import CouleurCava; sty = CouleurCava.teinter(STYLE_SICA)
    except Exception: sty = STYLE_SICA
    css = css + SS.css().encode() + sty
    try: cfg = charger_config()
    except Exception as e:
        notif("🧩 Tiroir : config Waybar illisible", str(e)[:120]); return
    secs = sections(cfg)
    depart = set(lire_caches())
    caches = set(depart)
    GLib.set_prgname("tiroir")
    HAUT = min(600, int(Gdk.Screen.get_default().get_height() * 0.7))          # une couche ignore set_default_size : taille imposée
    w = Gtk.Window(title="🧩 Éléments de la barre"); w.set_size_request(420, HAUT)
    import deroulant; deroulant.poser(w, 420, "tiroir", echap=False)     # menu déroulant sous la flèche (Échap géré plus bas)
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    p = Gtk.CssProvider(); p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def cls(x, c): x.get_style_context().add_class(c); return x

    racine = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); w.add(racine); SS.peindre(racine)
    haut, compte, zb = SS.entete("🧩 BARRE"); racine.pack_start(haut, False, False, 0)
    bx = SS.bouton("✕", "Fermer sans rien changer (Échap ou re-clic sur la flèche)")
    bx.connect("clicked", lambda *_: Gtk.main_quit()); zb.pack_start(bx, False, False, 0)
    fond = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8), "fond"); fond.set_border_width(12); racine.pack_start(fond, True, True, 0)
    fond.pack_start(SS.fil("BARRE › ÉLÉMENTS", "BARRE"), False, False, 0)
    bt_aide = Gtk.Button(label=AIDE); bt_aide.set_no_show_all(True); fond.pack_start(bt_aide, False, False, 0)   # 01/12 : ❓ caché
    txt_aide = cls(Gtk.Label(label=EXPLICATION, xalign=0), "aide"); txt_aide.set_line_wrap(True); txt_aide.set_no_show_all(True)
    fond.pack_start(txt_aide, False, False, 0)
    bt_aide.connect("clicked", lambda *_: (txt_aide.hide() if txt_aide.get_visible() else (txt_aide.set_no_show_all(False), txt_aide.show())))

    defil = Gtk.ScrolledWindow(); defil.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); defil.set_vexpand(True)
    liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); defil.add(liste)
    fond.pack_start(defil, True, True, 0)

    tuiles, notes, total = {}, [], sum(len(m) for _, m, _ in secs)
    bloque = {"v": False}

    def maj():
        bloque["v"] = True
        for (titre, mods, tir), nl in zip(secs, notes):
            nl.set_text(note_section(mods, tir, caches))
            for m in mods:
                b, e = tuiles[m]
                b.set_active(m not in caches)
                e.set_text(etat_tuile(mods, tir, m, caches))
        n_on = sum(1 for _, mods, _ in secs for m in mods if m not in caches)
        compte.set_text(f"{n_on} sur {total} affichés")
        bloque["v"] = False

    def bascule(b, m):
        if bloque["v"]: return
        if b.get_active(): caches.discard(m)
        else: caches.add(m)
        maj()

    for titre, mods, tir in secs:
        s = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "section")
        l1 = Gtk.Box(spacing=6)
        l1.pack_start(cls(Gtk.Label(label=titre, xalign=0), "groupe"), True, True, 0)
        nl = cls(Gtk.Label(label="", xalign=1), "note"); notes.append(nl); l1.pack_end(nl, False, False, 0)
        s.pack_start(l1, False, False, 0)
        fl = Gtk.FlowBox(); fl.set_max_children_per_line(3); fl.set_min_children_per_line(3); fl.set_selection_mode(Gtk.SelectionMode.NONE)
        fl.set_homogeneous(True); fl.set_row_spacing(6); fl.set_column_spacing(6)
        for m in mods:
            b = cls(Gtk.ToggleButton(), "tuile"); b.set_tooltip_text(m)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            tn = cls(Gtk.Label(label=nom(m)), "tnom"); tn.set_line_wrap(True); tn.set_max_width_chars(11); tn.set_justify(Gtk.Justification.CENTER)
            v.pack_start(tn, False, False, 0)                       # nom long sur 2 lignes : le menu reste étroit
            e = cls(Gtk.Label(label=""), "tetat"); v.pack_start(e, False, False, 0)
            b.add(v); b.connect("toggled", bascule, m); tuiles[m] = (b, e); fl.add(b)
        s.pack_start(fl, False, False, 0)
        liste.pack_start(s, False, False, 0)

    # ── 🖥️ Bureau : ce qui est posé sur le fond d'écran (01/12 : horloge) — pas dans la barre, appliqué tout de suite au clic sur « Appliquer »
    HORLOGE = os.path.join(HERE, "Horloge.py")
    bureau = {"horloge": not os.path.exists(os.path.join(HOME, ".local/state/horloge-cachee"))}
    bureau_depart = dict(bureau)
    s = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "section")
    l1 = Gtk.Box(spacing=6); l1.pack_start(cls(Gtk.Label(label="🖥️ Bureau", xalign=0), "groupe"), True, True, 0)
    l1.pack_end(cls(Gtk.Label(label="sur le fond d'écran", xalign=1), "note"), False, False, 0); s.pack_start(l1, False, False, 0)
    fl = Gtk.FlowBox(); fl.set_max_children_per_line(3); fl.set_min_children_per_line(3); fl.set_selection_mode(Gtk.SelectionMode.NONE)
    fl.set_homogeneous(True); fl.set_row_spacing(6); fl.set_column_spacing(6)
    b_h = cls(Gtk.ToggleButton(), "tuile"); b_h.set_tooltip_text("Horloge en haut à gauche du bureau (Horloge.py)")
    vh = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    vh.pack_start(cls(Gtk.Label(label="🕐 Horloge"), "tnom"), False, False, 0)
    e_h = cls(Gtk.Label(label=""), "tetat"); vh.pack_start(e_h, False, False, 0); b_h.add(vh); fl.add(b_h)
    def maj_bureau():
        b_h.set_active(bureau["horloge"]); e_h.set_text("affichée" if bureau["horloge"] else "masquée")
    def bascule_bureau(b):
        bureau["horloge"] = b.get_active(); e_h.set_text("affichée" if bureau["horloge"] else "masquée")
    maj_bureau(); b_h.connect("toggled", bascule_bureau)
    s.pack_start(fl, False, False, 0); liste.pack_start(s, False, False, 0); liste.reorder_child(s, 0)   # en premier, visible sans défiler

    pied = Gtk.Box(spacing=8)
    statut = cls(Gtk.Label(label="", xalign=0), "statut"); statut.set_line_wrap(True); statut.set_max_width_chars(40)
    fond.pack_start(statut, False, False, 0)
    b_tout = Gtk.Button(label="Tout afficher"); pied.pack_start(b_tout, True, True, 0)
    b_ok = cls(Gtk.Button(label="✓ Appliquer et fermer"), "valider"); pied.pack_start(b_ok, True, True, 0)
    b_ann = Gtk.Button(label="Annuler"); pied.pack_start(b_ann, False, False, 0)
    fond.pack_start(pied, False, False, 0)
    racine.pack_end(SS.pied("clic = afficher / masquer · Échap = fermer"), False, False, 0)

    def tout(*_): caches.clear(); bureau["horloge"] = True; maj_bureau(); maj()

    def appliquer(*_):
        if bureau != bureau_depart:
            subprocess.Popen([sys.executable, HORLOGE, "montrer" if bureau["horloge"] else "cacher"], start_new_session=True)
        if caches != depart:
            ecrire_caches(caches); relancer_barre()
            if caches and not any(m not in caches for _, mm, _ in secs for m in mm):
                notif("🧩 Barre sans éléments", "Tout est masqué : clic droit sur ▾ n'est plus visible, lance « Tiroir.py reset » ou Super+Z → Barres.")
        Gtk.main_quit()

    def annuler(*_): Gtk.main_quit()

    def touche(_w, ev):
        if ev.keyval == Gdk.KEY_Escape: annuler()
        return False

    b_tout.connect("clicked", tout); b_ok.connect("clicked", appliquer); b_ann.connect("clicked", annuler)
    w.connect("key-press-event", touche); w.connect("destroy", Gtk.main_quit)
    if not barre_filtree_active():
        statut.set_text("⚠️ La barre qui tourne n'utilise pas ton dernier choix (service systemd ?). Re-clique « Appliquer ».")
        statut.get_style_context().add_class("alerte")
    maj(); w.show_all(); txt_aide.hide(); Gtk.main()


def theme():
    try:
        p = subprocess.run(["bash", os.path.join(HOME, ".config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
        return ["-theme", p] if p and os.path.isfile(p) else []
    except Exception:
        return []


def rofi(prompt, lignes, lines=6):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, *theme(), "-no-custom", "-theme-str", f"listview {{ lines: {lines}; }} element-icon {{ enabled: false; }}"]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return None if r.returncode else r.stdout.rstrip("\n")


def menu():
    """Clic droit sur la flèche : petit menu (rien ne se recharge tant que tu ne choisis pas)."""
    n = len(lire_caches())
    lignes = ["🧩  Ouvrir le tiroir (masquer / montrer)", f"👁️  Tout réafficher ({n} masqué(s))  · recharge la barre" if n else "👁️  Tout réafficher (rien n'est masqué)"]
    c = rofi("🧩 Éléments de la barre", lignes, lines=len(lignes))
    if c is None: return
    if c == AIDE: rofi("❓ Comment ça marche ?", EXPLICATION.split("\n"), lines=3)
    elif c.startswith("🧩"):
        if verrou("tiroir"):
            try: tiroir()
            except Exception: journal_erreur("tiroir")
    elif c.startswith("👁️") and n: reset()


def main():
    a = sys.argv[1:] or ["tiroir"]
    c = a[0]
    if c == "tiroir":
        import deroulant
        if not deroulant.basculer("tiroir"): return       # déjà ouvert : ce second clic l'a fermé
        try: tiroir()
        except Exception: journal_erreur("tiroir")
    elif c == "menu": menu()
    elif c == "reset": reset()
    elif c == "generer": generer()
    elif c == "etat":
        print("masqués :", ", ".join(lire_caches()) or "(rien)")
    else: print(__doc__)


if __name__ == "__main__":
    main()
