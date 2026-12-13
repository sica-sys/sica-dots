#!/usr/bin/env python3
"""◧ Panneau Sica : glisse depuis le bord droit (couche GtkLayerShell), ouvert par la pastille ◧ de la Waybar ou Super+X.
   Heure + météo · 9 boutons rapides · volume, micro, luminosité · musique en cours ·
   « Masqués de la barre » = tout ce que tu masques dans le tiroir 󰅀 arrive ici tout seul (clic = même clic que dans la barre) ·
   Mon PC (CPU, RAM, température, batterie). Style HUD (maquette 2 validée le 18/11), tient sans défiler.
   Panneau.py          → ouvre / ferme (second appel = ferme)
   Panneau.py waybar   → JSON de la pastille ◧
Fermer : Échap, re-clic sur ◧ (ou Super+X), ou ✕. Rien ne se ferme tout seul."""
import os, sys, re, json, glob, time, html, math, shutil, signal, subprocess, threading, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
H = os.path.expanduser("~/.config/hypr")
RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
VEILLE_PID = os.path.join(RUN, "panneau-veille.pid")
LARGEUR = 380
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
VERT, JAUNE, ROUGE, BLEU, GRIS = "#a6e3a1", "#f9e2af", "#f38ba8", "#89b4fa", "#a9a3bd"


def sh(cmd, t=3):
    try: return subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception: return ""


def lancer(cmd):
    if cmd: subprocess.Popen(["bash", "-c", os.path.expandvars(cmd)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ───────────── état du PC ─────────────
_cpu = {"av": None}


def cpu():
    with open("/proc/stat") as f: v = [int(x) for x in f.readline().split()[1:]]
    idle, tot = v[3] + v[4], sum(v)
    av, _cpu["av"] = _cpu["av"], (idle, tot)
    if not av or tot == av[1]: return 0
    return round(100 * (1 - (idle - av[0]) / (tot - av[1])))


def ram():
    m = {}
    for l in open("/proc/meminfo"):
        k, v = l.split(":"); m[k] = int(v.split()[0])
    return round(100 * (1 - m["MemAvailable"] / m["MemTotal"]))


def temperature():
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            if open(h + "/name").read().strip() in ("coretemp", "k10temp"): return round(int(open(h + "/temp1_input").read()) / 1000)
        except OSError: pass
    try: return round(int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000)
    except OSError: return None


def batterie():
    """(%, en charge ?) des deux batteries du T480 réunies"""
    now = full = 0; charge = False
    for b in glob.glob("/sys/class/power_supply/BAT*"):
        try:
            n = int(open(b + "/energy_now").read()); f = int(open(b + "/energy_full").read())
            now += n; full += f
            if open(b + "/status").read().strip() in ("Charging", "Full"): charge = True
        except (OSError, ValueError): pass
    try: charge = charge or open("/sys/class/power_supply/AC/online").read().strip() == "1"
    except OSError: pass
    return (round(100 * now / full) if full else None), charge


def disque(): u = shutil.disk_usage("/"); return round(100 * u.used / u.total)
def profil():
    """13/12 : profil d'énergie de Pop!_OS (system76-power) : battery | balanced | performance"""
    o = sh(["system76-power", "profile"]); m = re.search(r"Power Profile: (\w+)", o)
    return {"Battery": "battery", "Balanced": "balanced", "Performance": "performance"}.get(m.group(1), "") if m else ""


def energie():
    """13/12 : {heures, watts, pct, sante, mode} via Batteries.py"""
    try:
        import Batteries as B; d = B.lire_tout(); us = [b["usure"] for b in d["bats"] if b["usure"]]
        return {"h": d["heures"], "w": d["watts"], "pct": d["pct"], "sante": min(us) if us else None, "mode": d["mode"]}
    except Exception: return None


# ───────────── son, lumière, musique ─────────────
def volume(cible):
    o = sh(["wpctl", "get-volume", cible]); m = re.search(r"([\d.]+)", o)
    return (round(float(m.group(1)) * 100) if m else 0), "MUTED" in o


def mettre_volume(cible, p): subprocess.Popen(["wpctl", "set-volume", "-l", "1.5", cible, f"{p / 100:.2f}"])


def lumiere():
    try: return round(100 * int(sh(["brightnessctl", "g"])) / int(sh(["brightnessctl", "m"])))
    except ValueError: return None


def musique():
    o = sh(["playerctl", "metadata", "--format", "{{status}}\t{{title}}\t{{artist}}\t{{mpris:artUrl}}\t{{xesam:url}}\t{{position}}\t{{mpris:length}}"], 2)
    if not o or "\t" not in o: return None
    st, ti, ar, art, url, pos, lg = (o.split("\t") + [""] * 7)[:7]
    num = lambda x: int(x) // 1000000 if x.strip().isdigit() else 0
    return {"etat": st, "titre": ti, "artiste": ar, "art": pochette_de(art, url), "pos": num(pos), "duree": num(lg)}


def pochette_de(art, url):
    """même méthode que la fenêtre En lecture (NowPlaying.py) : image du lecteur, sinon la pochette en cache, sinon cover.jpg du dossier"""
    import urllib.parse, hashlib
    c = urllib.parse.unquote(art[7:]) if art.startswith("file://") else ""
    if c and os.path.isfile(c): return c
    chemin = urllib.parse.unquote(url[7:]) if url.startswith("file://") else ""
    if not chemin: return ""
    d = os.path.dirname(chemin)
    c = os.path.expanduser("~/.cache/album-covers/") + hashlib.md5(d.encode()).hexdigest()[:16] + ".jpg"
    if os.path.isfile(c): return c
    for n in ("cover.jpg", "cover.png", "folder.jpg", "Folder.jpg", "front.jpg"):
        if os.path.isfile(os.path.join(d, n)): return os.path.join(d, n)
    return ""


# ───────────── boutons rapides ─────────────
def wifi():
    if any(l.endswith(":802-3-ethernet") for l in sh(["nmcli", "-t", "-f", "NAME,TYPE", "con", "show", "--active"]).splitlines()): return True, "câble"   # 13/12
    s = next((l.rsplit(":", 1)[0] for l in sh(["nmcli", "-t", "-f", "NAME,TYPE", "con", "show", "--active"]).splitlines() if l.endswith(":802-11-wireless")), "")
    return bool(s), s or "pas connecté"


def bluetooth():
    on = "Powered: yes" in sh(["bluetoothctl", "show"])
    noms = [l.split(" ", 2)[2] for l in sh(["bluetoothctl", "devices", "Connected"]).splitlines() if l.count(" ") >= 2]
    return on, (noms[0] if noms else ("allumé" if on else "éteint"))


def ne_pas_deranger():
    return sh(["swaync-client", "-D"]) == "true"


def veille_bloquee():
    """👁 même état que la Waybar (custom/veille) : veille bloquée = hypridle en pause"""
    try: return subprocess.run([os.path.join(HERE, "Veille.sh"), "etat"], capture_output=True, text=True, timeout=3).stdout.strip() == "oui"
    except Exception: return False


def basculer_veille():
    try:                                                     # ancien blocage du panneau (systemd-inhibit) : on l'arrête s'il traîne
        os.kill(int(open(VEILLE_PID).read()), signal.SIGTERM); os.remove(VEILLE_PID)
    except Exception: pass
    subprocess.run([os.path.join(HERE, "Veille.sh"), "toggle"], timeout=5)


def lumiere_nuit():
    try: d = json.loads(sh([os.path.join(H, "scripts/Hyprsunset.sh"), "status"]))
    except ValueError: return False, ""
    cl = d.get("class", ""); cl = " ".join(cl) if isinstance(cl, list) else cl
    return ("on" in cl or "active" in cl), re.sub(r"<[^>]+>", "", d.get("tooltip", "")).split("\n")[0][:30]


def dictee():
    try: d = json.loads(sh(["python3", os.path.join(HERE, "Dictee.py"), "waybar"]))
    except ValueError: return False, ""
    return d.get("class") != "repos", "j'écoute" if d.get("class") == "ecoute" else "prête"


# ───────────── éléments masqués du tiroir ─────────────
def masques():
    """[(nom lisible, icône/texte, définition du module)] pour chaque élément masqué dans le tiroir"""
    try:
        import Tiroir
        cfg, caches = Tiroir.charger_config(), Tiroir.lire_caches()
        if isinstance(cfg, list): cfg = cfg[0]
    except Exception:
        return []
    out = []
    for m in caches:
        d = cfg.get(m, {}) if isinstance(cfg.get(m), dict) else {}
        out.append((Tiroir.nom(m), m, d))
    return out


def texte_module(m, d):
    """ce que la barre afficherait (icône ou texte court)"""
    if m == "backlight":
        p = lumiere(); return "☀️", (f"{p} %" if p is not None else "")
    if d.get("exec"):
        o = sh(["bash", "-c", os.path.expandvars(d["exec"])], 4)
        if d.get("return-type") == "json":
            try: o = json.loads(o.splitlines()[0]).get("text", "")
            except (ValueError, IndexError): o = ""
        o = re.sub(r"<[^>]+>", "", html.unescape(o)).strip()
        if o:
            ic, _, reste = o.partition(" ")
            return ic, reste
    f = re.sub(r"<[^>]+>", "", d.get("format", ""))
    f = re.sub(r"\{[^}]*\}\S*", "", f).strip()      # {usage}%, {used:0.1f}G… : morceaux que seule la barre sait remplir → retirés
    return (f.split()[0] if f else "•"), ""


# ───────────── pastille Waybar ─────────────
def waybar():
    n = len(masques())
    print(json.dumps({"text": "◧", "tooltip": f"Panneau · {n} élément(s) masqué(s) dedans\nClic ou Super+X : ouvrir / fermer", "class": "panneau"}, ensure_ascii=False))


# ───────────── la fenêtre ─────────────
CSS = b"""
/* style HUD du Bureau (maquette 2 validee le 18/11) : sombre, coins nets, cadres fins, accent = couleur Cava */
window { background-color: transparent; }
.fond { background-color: #131419; border: 1px solid #2b2e38; border-right: none; border-radius: 4px 0 0 4px; padding: 12px 14px;
  background-image: linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd); background-size: 12px 1px, 1px 12px;
  background-position: left top, left top; background-repeat: no-repeat; }
label { color: #ecedf2; }
.heure { font-family: "Space Grotesk", sans-serif; font-size: 30px; font-weight: bold; }
.date { color: #8d92a3; font-size: 11.5px; }
.avatar { background-color: alpha(#c678dd, 0.16); border: 1px solid #c678dd; border-radius: 4px; min-width: 38px; min-height: 38px; font-weight: bold; font-size: 16px; color: #c678dd; }
.section { color: #5b6070; font-size: 9.5px; letter-spacing: 2px; font-family: "JetBrains Mono", monospace; }
.petit { color: #8d92a3; font-size: 10.5px; font-family: "JetBrains Mono", monospace; }
button { background-image: none; background-color: #20232c; color: #ecedf2; border: 1px solid #2b2e38; border-radius: 4px; box-shadow: none; text-shadow: none; padding: 4px; }
button:hover { border-color: #c678dd; background-color: alpha(#c678dd, 0.12); }
button.tuile { padding: 6px 7px; background-color: alpha(#1a1c23, 0.9); }
button.tuile.on { background-color: alpha(#c678dd, 0.16); border-color: #c678dd; }
button.tuile label.ic { font-size: 16px; }
button.tuile.mini { padding: 4px 2px; } button.tuile.mini label.ic { font-size: 14px; } button.tuile.mini label.nom { font-size: 9.5px; }
button.tuile label.nom { font-size: 11px; font-weight: bold; }
button.tuile label.etat { color: #5b6070; font-size: 9.5px; font-family: "JetBrains Mono", monospace; }
button.tuile.on label.etat { color: #c678dd; }
button.ctrl { padding: 2px 9px; }
button.ctrl.plein { background-color: #c678dd; border-color: #c678dd; } button.ctrl.plein label { color: #1b1029; font-weight: bold; }
.carte { background-color: alpha(#1a1c23, 0.9); border: 1px solid #2b2e38; border-radius: 4px; padding: 8px;
  background-image: linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd);
  background-size: 9px 1px, 1px 9px, 9px 1px, 1px 9px; background-position: left top, left top, right bottom, right bottom; background-repeat: no-repeat; }
.titre-musique { font-weight: bold; font-size: 13px; }
"""


# 01/12 : habillage de Super+Z (maquette https://claude.ai/artifact/24rdisdFYgzVa96mWzzfQK validée) par-dessus l'ancien style
STYLE_SICA = b"""
.fond { background-color: transparent; background-image: none; border: none; border-radius: 0; padding: 0 12px 12px 12px; }
.carte, .sica-carte { background-color: alpha(#1a1c23, 0.80); background-image: none; border: 1px solid #2b2e38; border-radius: 12px; padding: 10px 12px; }
.heure { font-size: 32px; }
.section { color: #8d92a3; font-size: 10px; letter-spacing: 1px; }
button { border-radius: 10px; }
button.tuile { border-radius: 10px; padding: 7px 8px; background-color: alpha(#0e0f14, 0.60); }
button.tuile.on { background-color: alpha(#c678dd, 0.22); border-color: #c678dd; }
button.tuile label.nom { font-size: 11px; }
button.tuile.on label.etat { color: #ecedf2; }
button.ctrl { border-radius: 10px; }
scrolledwindow, viewport { background-color: transparent; }
button.tuile.alerte { border-color: #ffc857; background-color: alpha(#ffc857, 0.12); } button.tuile.alerte label.etat { color: #ffc857; }
label.num { color: #5b6070; font-size: 9.5px; font-family: "JetBrains Mono", monospace; }
.en-gros { font-size: 26px; font-weight: 800; color: #5cff9d; font-family: "JetBrains Mono", monospace; }
.en-gros.bas { color: #ffc857; }
.gourmand { color: #ffc857; font-size: 11px; border: 1px solid alpha(#ffc857, 0.3); background-color: alpha(#ffc857, 0.08); border-radius: 8px; padding: 3px 8px; }
button.prof { border-radius: 999px; padding: 1px 6px; } button.prof label { font-size: 11px; }
button.prof.on { border-color: #c678dd; background-color: alpha(#c678dd, 0.18); }
.curseur-actif { border-left: 2px solid #c678dd; }
"""


def panneau():
    import deroulant
    if not deroulant.basculer("panneau"): return
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
    try: import CouleurCava; css = CouleurCava.teinter(CSS) + CouleurCava.teinter(STYLE_SICA); _a = CouleurCava._couleurs()[0]
    except Exception: css = CSS + STYLE_SICA; _a = "#c678dd"
    import StyleSica as SS
    css = css + SS.css().encode()
    ACC = tuple(int(_a[i:i + 2], 16) / 255 for i in (1, 3, 5))
    GLib.set_prgname("panneau")
    w = Gtk.Window(title="◧ Panneau"); w.set_decorated(False); w.set_size_request(LARGEUR, -1)
    try:
        gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
        LS.init_for_window(w); LS.set_namespace(w, "panneau"); LS.set_layer(w, LS.Layer.OVERLAY)
        for e in (LS.Edge.TOP, LS.Edge.RIGHT, LS.Edge.BOTTOM): LS.set_anchor(w, e, True)
        LS.set_margin(w, LS.Edge.TOP, deroulant.HAUT_MENU); LS.set_margin(w, LS.Edge.BOTTOM, 6); LS.set_margin(w, LS.Edge.RIGHT, 8)   # 8 = bord droit de la barre
        LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND)
    except (ValueError, ImportError): pass
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    deroulant.souder(w)          # menu soudé à la barre (02/12)
    p = Gtk.CssProvider(); p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    V = Gtk.Orientation.VERTICAL

    def cls(x, *c):
        for k in c:
            if k: x.get_style_context().add_class(k)
        return x

    def L(t, *c, x=0): return cls(Gtk.Label(label=t, xalign=x), *c)

    racine = Gtk.Box(orientation=V); w.add(racine); SS.peindre(racine)
    tete, statut, zb = SS.entete(""); racine.pack_start(tete, False, False, 0)
    etat_statut = {"wifi": "", "batt": ""}
    def maj_statut():
        statut.set_markup("STATUS: <span foreground='#5fd38d'>● EN LIGNE</span>" + "".join(f" · {GLib.markup_escape_text(x)}" for x in (etat_statut["wifi"], etat_statut["batt"]) if x))
    bt = SS.bouton("󰅀", "Tiroir : choisir ce qui va dans la barre ou ici"); bt.connect("clicked", lambda *_: lancer(f"python3 {HERE}/Tiroir.py tiroir"))
    bx = SS.bouton("✕", "Fermer (Échap, ◧ ou Super+X)"); bx.connect("clicked", lambda *_: Gtk.main_quit())
    zb.pack_start(bt, False, False, 0); zb.pack_start(bx, False, False, 0)
    fond = cls(Gtk.Box(orientation=V, spacing=10), "fond")
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(fond); racine.pack_start(sc, True, True, 0)
    racine.pack_end(SS.pied("1…9 Tab ←→ B"), False, False, 0)
    fil = Gtk.Box(); fil.set_margin_top(6); fond.pack_start(fil, False, False, 0)   # 13/12 : fil d'Ariane retiré (place pour ⚡ Énergie)

    # ── heure + météo (carte) ──
    ch = SS.carte(); fond.pack_start(ch, False, False, 0)
    hl = Gtk.Box(spacing=12); ch.pack_start(hl, False, False, 0)   # 13/12 : heure et date sur une ligne
    lh = L("", "heure"); ld = L("", "date"); ld.set_line_wrap(True); ld.set_valign(Gtk.Align.CENTER); hl.pack_start(lh, False, False, 0); hl.pack_start(ld, True, True, 0)

    def meteo():
        try:
            d = json.load(open(os.path.expanduser("~/.cache/meteo/derniere.json")))
            import Meteo; c = d["current"]
            return f" · {Meteo.icone(c['weather_code'], bool(c.get('is_day', 1)))} {round(c['temperature_2m'])}° {d.get('_lieu', '')}"
        except Exception: return ""

    def heure():
        n = dt.datetime.now(); lh.set_text(n.strftime("%H:%M"))
        ld.set_text(f"{JOURS[n.weekday()]} {n.day} {MOIS[n.month - 1]}{meteo()}"); return True

    # ── boutons rapides ──
    cb = SS.carte(); fond.pack_start(cb, False, False, 0)
    cb.pack_start(L("BOUTONS RAPIDES", "section"), False, False, 0)
    grille = Gtk.Grid(column_spacing=6, row_spacing=6, column_homogeneous=True); cb.pack_start(grille, False, False, 0)
    tuiles = {}

    def tuile(cle, ic, nom, clic, clic_droit=None, info=""):
        b = cls(Gtk.Button(), "tuile"); bb = Gtk.Box(spacing=6); col = Gtk.Box(orientation=V, spacing=0)
        a = L(ic, "ic"); n = L(nom, "nom"); e = L("", "etat"); n.set_line_wrap(True); n.set_max_width_chars(9); e.set_ellipsize(3)   # 2 lignes plutôt que « Ne pas dér… »
        bb.pack_start(a, False, False, 0); bb.pack_start(col, True, True, 0); col.pack_start(n, False, False, 0); col.pack_start(e, False, False, 0)
        nu = L(str(len(tuiles) + 1), "num"); nu.set_valign(Gtk.Align.START); bb.pack_end(nu, False, False, 0)   # 13/12 : touche 1…9
        b.add(bb); b.set_tooltip_text((info or nom) + f"\nTouche {len(tuiles) + 1}")
        b.connect("button-press-event", lambda _b, ev: ((clic_droit or clic)() if ev.button == 3 else clic(), GLib.timeout_add(700, maj_tuiles))[1] and False)
        tuiles[cle] = (b, e); b.clic = clic; return b

    def mod(m, k="on-click"):
        try:
            import Tiroir; c = Tiroir.charger_config(); c = c[0] if isinstance(c, list) else c
            return c.get(m, {}).get(k, "")
        except Exception: return ""

    defs = [
        ("wifi", "📶", "Wi-Fi", lambda: lancer("nm-connection-editor"), None, "Réseaux (ouvre les réglages ; ne coupe jamais ta connexion)"),
        ("bt", "🎧", "Bluetooth", lambda: lancer("bluetoothctl power " + ("off" if bluetooth()[0] else "on")), lambda: lancer("blueman-manager"), "Clic : allumer / éteindre · clic droit : appareils"),
        ("dnd", "🔕", "Ne pas déranger", lambda: lancer("swaync-client -d"), None, "Couper les notifications"),
        ("veille", "👁", "Veille bloquée", basculer_veille, None, "L'écran ne se verrouille plus tout seul"),
        ("nuit", "🌙", "Lumière nuit", lambda: lancer(mod("custom/nightlight") or f"{H}/scripts/Hyprsunset.sh toggle"), None, "Filtre de lumière bleue"),
        ("theme", "🌓", "Thème", lambda: lancer(mod("custom/light_dark") or f"{H}/scripts/ThemeChanger.sh"), None, "Clair / sombre"),
        ("dictee", "🎙", "Dictée", lambda: lancer(f"python3 {HERE}/Dictee.py basculer"), lambda: lancer(f"python3 {HERE}/Dictee.py menu"), "Clic : parler / écrire · clic droit : réglages"),
        ("pipette", "🖊", "Pipette", lambda: (Gtk.main_quit(), lancer("sleep 0.3; hyprpicker -a")), None, "Copier une couleur de l'écran"),
        ("rec", "⏺", "Enregistrer", lambda: lancer(mod("custom/rec") or f"{HERE}/Presentation.sh clic"), lambda: lancer(mod("custom/rec", "on-click-right")), "Enregistrer l'écran"),
    ]
    for i, (k, ic, nom, f, fd, info) in enumerate(defs): grille.attach(tuile(k, ic, nom, f, fd, info), i % 3, i // 3, 1, 1)

    def etat_tuiles():
        """lu hors de l'interface (commandes lentes) → appliqué ensuite"""
        r = {}
        try: r["wifi"] = wifi()
        except Exception: r["wifi"] = (False, "")
        try: r["bt"] = bluetooth()
        except Exception: r["bt"] = (False, "")
        d = ne_pas_deranger(); r["dnd"] = (d, "oui" if d else "non")
        v = veille_bloquee(); r["veille"] = (v, "batterie ↓" if v else "non")
        r["nuit"] = lumiere_nuit(); r["dictee"] = dictee()
        r["theme"] = (False, "clair / sombre"); r["pipette"] = (False, "couleur"); r["rec"] = (False, "écran")
        return r

    def appliquer_tuiles(r):
        for k, (on, txt) in r.items():
            if k not in tuiles: continue
            b, e = tuiles[k]; e.set_text(txt or "")
            if k == "wifi": etat_statut["wifi"] = txt or ""; maj_statut()
            ctx = b.get_style_context(); al = k == "veille" and on   # 13/12 : veille bloquée = orange (l'écran et le PC ne dorment plus)
            (ctx.add_class if on and not al else ctx.remove_class)("on"); (ctx.add_class if al else ctx.remove_class)("alerte")
        return False

    def maj_tuiles():
        threading.Thread(target=lambda: GLib.idle_add(appliquer_tuiles, etat_tuiles()), daemon=True).start(); return False

    # ── curseurs ──
    curs = SS.carte(spacing=6); fond.pack_start(curs, False, False, 0)
    echelles = {}; lignes_curs = []

    def carres(z, cr, pct, n=20, bouton=True):
        """01/12 : curseur arrondi (piste + partie remplie couleur Cava + petit rond) au lieu des petits carrés"""
        W, Hh = z.get_allocated_width(), z.get_allocated_height(); p = max(0, min(pct, 100)) / 100
        h = 6; y = (Hh - h) / 2; r = h / 2; mg = 7 if bouton else 0
        def pilule(x0, x1):
            if x1 - x0 < h: x1 = x0 + h
            cr.new_sub_path(); cr.arc(x1 - r, y + r, r, -math.pi / 2, math.pi / 2); cr.arc(x0 + r, y + r, r, math.pi / 2, 3 * math.pi / 2); cr.close_path()
        cr.set_source_rgba(1, 1, 1, 0.10); pilule(mg, W - mg); cr.fill()
        xp = mg + (W - 2 * mg) * p
        if p > 0: cr.set_source_rgba(*(ACC + (1,))); pilule(mg, xp); cr.fill()
        if bouton:
            cr.set_source_rgb(0.93, 0.93, 0.95); cr.arc(max(mg, min(W - mg, xp)), Hh / 2, 6.5, 0, 2 * math.pi); cr.fill()

    def curseur(cle, ic, fn):
        r = Gtk.Box(spacing=8); li = L(ic, x=0.5); li.set_size_request(22, -1); r.pack_start(li, False, False, 0)   # icônes de même largeur : curseurs alignés
        z = Gtk.DrawingArea(); z.set_size_request(-1, 16); z.set_hexpand(True); z.set_tooltip_text("Clic ou glisser pour régler")
        z.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK | Gdk.EventMask.SCROLL_MASK)
        v = L("", "petit", x=1); v.set_width_chars(5)
        r.pack_start(z, True, True, 0); r.pack_start(v, False, False, 0); curs.pack_start(r, False, False, 0)
        etat = {"pct": 0, "glisse": False}
        def poser(p, envoyer=True):
            p = int(max(0, min(100, p))); etat["pct"] = p; v.set_text(f"{p} %"); z.queue_draw()
            if envoyer: fn(p)
        z.connect("draw", lambda z, cr: carres(z, cr, etat["pct"]))
        def appui(z, ev):
            if ev.button != 1: return False
            etat["glisse"] = True; poser(100 * ev.x / max(1, z.get_allocated_width())); return True
        def glisse(z, ev):          # seulement en gardant le bouton appuyé (jamais au simple survol)
            if etat["glisse"] and ev.state & Gdk.ModifierType.BUTTON1_MASK: poser(100 * ev.x / max(1, z.get_allocated_width()))
            return True
        z.connect("button-press-event", appui)
        z.connect("motion-notify-event", glisse)
        z.connect("button-release-event", lambda *_: (etat.update(glisse=False), False)[1])
        z.connect("scroll-event", lambda z, ev: (poser(etat["pct"] + (5 if ev.direction == Gdk.ScrollDirection.UP else -5)), True)[1])
        echelles[cle] = (z, poser, etat); r.cle = cle; lignes_curs.append(r)

    curseur("son", "🔊", lambda p: mettre_volume("@DEFAULT_AUDIO_SINK@", p))
    curseur("micro", "🎙", lambda p: mettre_volume("@DEFAULT_AUDIO_SOURCE@", p))
    curseur("lumiere", "☀️", lambda p: subprocess.Popen(["brightnessctl", "-q", "s", f"{max(1, p)}%"]))

    def poser_curseur(cle, p):
        z, poser, e = echelles[cle]
        if p is None or e["glisse"]: return
        poser(p, envoyer=False)

    # ── musique ──
    cmus = SS.carte(spacing=6); fond.pack_start(cmus, False, False, 0)
    lmus = L("EN LECTURE", "section"); cmus.pack_start(lmus, False, False, 0)
    mus = Gtk.Box(spacing=10); cmus.pack_start(mus, False, False, 0)
    pochette = Gtk.Image(); pochette.set_size_request(48, 48); pochette.set_valign(Gtk.Align.CENTER); mus.pack_start(pochette, False, False, 0)
    mb = Gtk.Box(orientation=V, spacing=3); mus.pack_start(mb, True, True, 0)
    mt = L("", "titre-musique"); ma = L("", "petit"); mt.set_ellipsize(3); ma.set_ellipsize(3)
    mb.pack_start(mt, False, False, 0); mb.pack_start(ma, False, False, 0)
    mp = Gtk.Box(spacing=6); mb.pack_start(mp, False, False, 0)
    mp0 = L("", "petit"); mp1 = L("", "petit"); mprog = Gtk.DrawingArea(); mprog.set_size_request(-1, 10); mprog.set_hexpand(True)
    prog = {"pct": 0}; mprog.connect("draw", lambda z, cr: carres(z, cr, prog["pct"], 30, bouton=False))
    mp.pack_start(mp0, False, False, 0); mp.pack_start(mprog, True, True, 0); mp.pack_start(mp1, False, False, 0)
    mc = Gtk.Box(spacing=4); mb.pack_start(mc, False, False, 0); bplay = {}
    for lab, a in (("⏮", "previous"), ("⏯", "play-pause"), ("⏭", "next")):
        b = cls(Gtk.Button(label=lab), "ctrl", "plein" if a == "play-pause" else ""); b.connect("clicked", lambda _b, a=a: (subprocess.Popen(["playerctl", a]), GLib.timeout_add(400, maj_lent))); mc.pack_start(b, False, False, 0)
        bplay[a] = b
    bl = cls(Gtk.Button(label="🎼"), "ctrl"); bl.set_tooltip_text("Ouvrir le Lecteur (file d'attente, albums)")
    bl.connect("clicked", lambda *_: lancer(f"python3 {HERE}/Lecteur.py file")); mc.pack_start(bl, False, False, 0)
    mmss = lambda s: f"{s // 60}:{s % 60:02d}"
    etat_art = {"url": None}

    def montrer_musique(m):
        if not m: cmus.hide(); return
        cmus.show(); mt.set_text(m["titre"] or "—"); ma.set_text(("⏸ " if m["etat"] == "Paused" else "") + (m["artiste"] or ""))
        bplay["play-pause"].set_label("⏸" if m["etat"] == "Playing" else "▶")
        prog["pct"] = 100 * m["pos"] / m["duree"] if m.get("duree") else 0; mprog.queue_draw()
        mp0.set_text(mmss(m["pos"]) if m.get("duree") else ""); mp1.set_text(mmss(m["duree"]) if m.get("duree") else "")
        if m["art"] != etat_art["url"]:
            etat_art["url"] = m["art"]
            try:
                if m["art"]: pochette.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(m["art"], 48, 48, True))
                else: pochette.set_from_icon_name("audio-x-generic", Gtk.IconSize.DIALOG)
            except Exception: pochette.set_from_icon_name("audio-x-generic", Gtk.IconSize.DIALOG)

    # ── ⚡ énergie (13/12, maquette https://claude.ai/artifact/1aZxwP5sqvmMbWaGtTyfxK) ──
    cen = SS.carte(spacing=6); fond.pack_start(cen, False, False, 0)
    te = Gtk.Box(); cen.pack_start(te, False, False, 0)
    te.pack_start(L("⚡ ÉNERGIE", "section"), True, True, 0); te.pack_end(L("B = détail", "petit", x=1), False, False, 0)
    eb = Gtk.EventBox(); ebx = Gtk.Box(spacing=12); eb.add(ebx); cen.pack_start(eb, False, False, 0)
    eb.set_tooltip_text("Clic ou B : fenêtre Batteries (qui consomme, usure)")
    eb.connect("button-press-event", lambda *_: (lancer(f"python3 {HERE}/Batteries.py"), Gtk.main_quit()))
    en_h = L("—", "en-gros"); ebx.pack_start(en_h, False, False, 0)
    en_t = L("", "petit"); en_t.set_line_wrap(True); ebx.pack_start(en_t, True, True, 0)
    en_g = L("", "gourmand"); en_g.set_ellipsize(3); cen.pack_start(en_g, False, False, 0)
    pr = Gtk.Box(spacing=6, homogeneous=True); cen.pack_start(pr, False, False, 0); bprof = {}
    for k, t in (("battery", "🍃 Économie"), ("balanced", "⚖ Équilibré"), ("performance", "🚀 Perf.")):
        b = cls(Gtk.Button(label=t), "prof"); b.set_can_focus(False)
        b.connect("clicked", lambda _b, k=k: (subprocess.Popen(["system76-power", "profile", k]), GLib.timeout_add(800, maj_lent)))
        pr.pack_start(b, True, True, 0); bprof[k] = b
    cpu_snap = {}

    def lire_energie():
        """hors interface : énergie + le programme le plus gourmand (écart avec la mesure précédente)"""
        try:
            import Batteries as B, time as _t
            now = (_t.monotonic(), B.instant_cpu()); av = cpu_snap.get("a"); cpu_snap["a"] = now
            g = B.gourmands(av[1], now[1], now[0] - av[0], 1) if av else []
        except Exception: g = []
        GLib.idle_add(montrer_energie, energie(), g)

    def montrer_energie(e, g):
        if not e: cen.hide(); return False
        h = e["h"]; hh = f"{int(h)} h {int(h * 60) % 60:02d}" if h else ("100 %" if e["mode"] != "batterie" else "—")
        en_h.set_text(hh); ctx = en_h.get_style_context(); (ctx.add_class if e["mode"] == "batterie" and h and h < 1 else ctx.remove_class)("bas")
        etat = {"batterie": "restantes", "charge": "avant d'être pleines", "secteur": "branché"}.get(e["mode"], "")
        en_t.set_text(" · ".join(x for x in (etat, f"{round(e['pct'])} %" if e["pct"] is not None else "", f"{e['w']:.1f} W" if e["w"] else "",
                                              f"batteries saines à {round(e['sante'])} %" if e["sante"] and e["sante"] >= 80 else (f"⚠ santé {round(e['sante'])} %" if e["sante"] else "")) if x))
        if g: en_g.set_text(f"🍽 le plus gourmand : {g[0][0]} · {round(g[0][1])} % d'un cœur"); en_g.show()
        else: en_g.hide()
        return False

    # ── mon PC ──
    cpc = SS.carte(spacing=6); fond.pack_start(cpc, False, False, 0)
    tp = Gtk.Box(); cpc.pack_start(tp, False, False, 0)
    tp.pack_start(L("MON PC", "section"), True, True, 0)
    lprof = L("", "petit", x=1); tp.pack_end(lprof, False, False, 0)
    zone = Gtk.DrawingArea(); zone.set_size_request(-1, 70); cpc.pack_start(zone, False, False, 0)
    pc = {"v": []}

    # ── masqués de la barre ──
    cm = SS.carte(spacing=6); fond.pack_start(cm, False, False, 0)
    tm = Gtk.Box(); cm.pack_start(tm, False, False, 0)
    lm = L("MASQUÉS DE LA BARRE", "section"); tm.pack_start(lm, True, True, 0); tm.pack_end(L("depuis le tiroir 󰅀", "petit", x=1), False, False, 0)
    gm = Gtk.Grid(column_spacing=5, row_spacing=5, column_homogeneous=True); cm.pack_start(gm, False, False, 0)
    vide = L("Rien de masqué : masque un élément dans le tiroir 󰅀, il arrive ici.", "petit"); vide.set_line_wrap(True); cm.pack_start(vide, False, False, 0)

    def montrer_masques(lst):
        for c in gm.get_children(): gm.remove(c)
        lm.set_text(f"MASQUÉS DE LA BARRE · {len(lst)}")
        for i, (nom, m, d, ic, txt) in enumerate(lst):
            b = cls(Gtk.Button(), "tuile"); bb = Gtk.Box(orientation=V)
            a = L(ic, "ic", x=0.5); a.set_ellipsize(3); a.set_max_width_chars(4); bb.pack_start(a, False, False, 0)   # 13/12 : icône seule, nom au survol
            cls(b, "mini")
            b.add(bb)
            aide = "Clic : comme dans la barre" + (" · clic droit : son clic droit" if d.get("on-click-right") else "")
            if m == "backlight": aide = "Molette : plus / moins lumineux"
            b.set_tooltip_text(f"{nom}" + (f" · {txt}" if txt else "") + f"\n{aide}")

            def clic(_b, ev, d=d):
                k = "on-click-right" if ev.button == 3 else "on-click-middle" if ev.button == 2 else "on-click"
                if d.get(k): lancer(d[k])
                return False
            b.connect("button-press-event", clic)
            if m == "backlight":
                b.add_events(Gdk.EventMask.SCROLL_MASK)
                b.connect("scroll-event", lambda _b, ev: (subprocess.Popen(["brightnessctl", "-q", "s", "5%+" if ev.direction == Gdk.ScrollDirection.UP else "5%-"]), False)[1])
            gm.attach(b, i % 8, i // 8, 1, 1)
        gm.show_all(); vide.set_visible(not lst)
        return False

    def lire_masques():
        out = []
        for nom, m, d in masques():
            try: ic, txt = texte_module(m, d)
            except Exception: ic, txt = "•", ""
            out.append((nom, m, d, ic, txt))
        GLib.idle_add(montrer_masques, out)

    def hexa(c): return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def dessiner(_z, cr):
        W = _z.get_allocated_width(); n = len(pc["v"]) or 1; pas = W / n
        for i, (nom, val, txt, coul) in enumerate(pc["v"]):
            cx, cy, r = pas * i + pas / 2, 25, 21
            cr.new_path(); cr.set_line_width(4); cr.set_source_rgba(1, 1, 1, 0.1); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.stroke()
            if val:
                cr.new_path(); cr.set_source_rgb(*hexa(coul)); cr.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(val, 100) / 100); cr.stroke()
            cr.new_path(); cr.set_source_rgb(0.93, 0.91, 0.96); cr.select_font_face("Sans", 0, 1); cr.set_font_size(12)
            e = cr.text_extents(txt); cr.move_to(cx - e.width / 2 - e.x_bearing, cy + e.height / 2); cr.show_text(txt)
            cr.new_path(); cr.set_source_rgb(0.66, 0.64, 0.74); cr.select_font_face("Sans", 0, 0); cr.set_font_size(11)
            e = cr.text_extents(nom); cr.move_to(cx - e.width / 2 - e.x_bearing, 64); cr.show_text(nom)

    zone.connect("draw", dessiner)

    def couleur(p, haut=(60, 85)): return VERT if p < haut[0] else JAUNE if p < haut[1] else ROUGE

    def maj_pc():
        c, r, t = cpu(), ram(), temperature(); b, ch = batterie()
        pc["v"] = [("CPU", c, f"{c}%", couleur(c)), ("RAM", r, f"{r}%", couleur(r, (70, 90))),
                   ("Temp.", t or 0, f"{t}°" if t is not None else "—", couleur(t or 0, (65, 80))),
                   ("Disque", disque(), f"{disque()}%", couleur(disque(), (75, 90)))]   # 13/12 : la batterie est dans ⚡ Énergie
        etat_statut["batt"] = f"🔋 {b} %" if b is not None else ""; maj_statut()
        zone.queue_draw(); return True

    # (Verrouiller / Veille / Éteindre retirés le 18/11 : le menu d'extinction suffit)

    # ── mises à jour régulières ──
    def lent():
        """son, lumière, musique, profil : lus hors interface"""
        s, m = volume("@DEFAULT_AUDIO_SINK@"), volume("@DEFAULT_AUDIO_SOURCE@")
        return {"son": s[0], "micro": m[0], "lumiere": lumiere(), "musique": musique(), "profil": profil(), "disque": disque()}

    def appliquer_lent(r):
        poser_curseur("son", r["son"]); poser_curseur("micro", r["micro"]); poser_curseur("lumiere", r["lumiere"])
        montrer_musique(r["musique"]); lprof.set_text("")
        for k, b in bprof.items(): (b.get_style_context().add_class if k == r["profil"] else b.get_style_context().remove_class)("on")
        return False

    def maj_lent():
        threading.Thread(target=lambda: GLib.idle_add(appliquer_lent, lent()), daemon=True).start(); return False

    heure(); cpu(); maj_pc()
    w.connect("destroy", Gtk.main_quit)
    w.show_all(); vide.hide()
    # ── clavier (13/12) : 1…9 boutons (& é " … sans Maj), Tab = curseur suivant, ← → = le régler, Espace = pause, B = batteries ──
    AZ = ("ampersand", "eacute", "quotedbl", "apostrophe", "parenleft", "minus", "egrave", "underscore", "ccedilla")
    actif = {"i": 0}

    def marquer_curseur():
        for j, r in enumerate(lignes_curs): (r.get_style_context().add_class if j == actif["i"] else r.get_style_context().remove_class)("curseur-actif")

    def touche(_w, e):
        k = e.keyval; nom = Gdk.keyval_name(k) or ""
        if k == Gdk.KEY_Escape: Gtk.main_quit(); return True
        n = AZ.index(nom) if nom in AZ else (int(nom) - 1 if len(nom) == 1 and nom in "123456789" else None)
        if n is not None:
            cles = list(tuiles)
            if n < len(cles): tuiles[cles[n]][0].clic(); GLib.timeout_add(700, maj_tuiles)
            return True
        if k in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab):
            actif["i"] = (actif["i"] + (-1 if k == Gdk.KEY_ISO_Left_Tab else 1)) % len(lignes_curs); marquer_curseur(); return True
        if k in (Gdk.KEY_Left, Gdk.KEY_Right):
            z, poser, et = echelles[lignes_curs[actif["i"]].cle]; poser(et["pct"] + (5 if k == Gdk.KEY_Right else -5)); return True
        if k == Gdk.KEY_space: subprocess.Popen(["playerctl", "play-pause"]); GLib.timeout_add(400, maj_lent); return True
        if k in (Gdk.KEY_b, Gdk.KEY_B): lancer(f"python3 {HERE}/Batteries.py"); Gtk.main_quit(); return True
        return False
    w.connect("key-press-event", touche); marquer_curseur()

    maj_tuiles(); maj_lent(); threading.Thread(target=lire_masques, daemon=True).start()
    threading.Thread(target=lire_energie, daemon=True).start()
    GLib.timeout_add_seconds(5, lambda: (threading.Thread(target=lire_energie, daemon=True).start(), True)[1])
    GLib.timeout_add_seconds(1, heure)
    GLib.timeout_add_seconds(2, maj_pc)
    GLib.timeout_add_seconds(3, lambda: (maj_lent(), True)[1])
    GLib.timeout_add_seconds(5, lambda: (maj_tuiles(), True)[1])
    GLib.timeout_add_seconds(10, lambda: (threading.Thread(target=lire_masques, daemon=True).start(), True)[1])
    Gtk.main()


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "ouvrir"
    if a == "waybar": waybar()
    elif a in ("ouvrir", "basculer"): panneau()
    else: print(__doc__)
