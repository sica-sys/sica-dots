#!/usr/bin/env python3
"""🏠 Bureau : Super+Z en vraie fenêtre (rubriques à gauche, recherche partout, outils en tuiles).
   Bureau.py            → s'ouvre sur 🏠 Accueil (recherche active + ⭐ souvent utilisés + état)
   Bureau.py video      → s'ouvre directement sur une rubrique (Super+Alt+Z = video)
   2e appui sur le raccourci = ferme la fenêtre.
UNE SEULE SOURCE : les lignes viennent de « BureauMenu.sh liste » (le même menu que Rofi), et chaque tuile lance
« BureauMenu.sh @@clé » : exactement le même outil qu'avant. Un outil ajouté dans BureauMenu.sh apparaît ici tout seul.
Souvent utilisés : compteur dans ~/.local/share/bureau/usage.json (seulement les clés et un nombre)."""
import os, sys, re, json, subprocess, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
BM = os.path.join(HERE, "BureauMenu.sh")
USAGE = os.path.expanduser("~/.local/share/bureau/usage.json")
ME = f"python3 {os.path.abspath(__file__)} --montrer"      # « ↩️ Retour » d'un sous-menu : ramène le Bureau devant (sans le fermer)

RUBRIQUES = [  # id, icône, nom, raccourci
    ("accueil", "🏠", "Accueil", ""),
    ("barres", "🧭", "Barres et bureau", ""),
    ("perso", "🎨", "Personnalisation", ""),
    ("musique", "🎵", "Musique et séries", ""),
    ("outils", "🧰", "Outils", ""),
    ("apprendre", "🎓", "Apprendre", "Super+Alt+G"),
    ("agenda", "📅", "Agenda, notes, météo", ""),
    ("pro", "💼", "Pro", ""),
    ("video", "🎬", "Vidéo", "Super+Alt+Z"),
    ("sante", "🩺", "Santé et sauvegardes", "Super+Shift+D"),
]
PAR_DEFAUT = ["resume", "revisions", "atelier", "devops", "notes", "carrousel", "albums"]   # avant d'avoir des habitudes
CACHER = {"@tout", "@complet", "@perso", "@musique", "@outils", "@apprendre", "@agenda", "@pro", "@video", "@barres"}

CSS = """
/* Style « poste de contrôle » (Dribbble Dizzion) + HUD Sakura Claws — validé le 16/11 · accent = couleur Cava (#c678dd remplacé par teinter) */
window.hud { background-color: #131419; color: #ecedf2; }      /* sans carreaux (choix de Sica, 16/11) */
.haut { background-color: alpha(#131419,0.94); border-bottom: 1px solid #2b2e38; padding: 8px 12px; }
label.marque { font-family: "Space Grotesk", sans-serif; font-weight: bold; letter-spacing: 6px; font-size: 15px; color: #ecedf2; }
label.etat-h, label.pied, label.ariane, label.meta, label.small-tag { font-family: "JetBrains Mono", monospace; }
label.etat-h { font-size: 10.5px; color: #8d92a3; }
label.pied { font-size: 10px; color: #5b6070; }
entry.cherche { border-radius: 4px; padding: 7px 10px; border: 1px solid #2b2e38; background-color: #0d0e12; color: #ecedf2; }
entry.cherche:focus { border-color: #c678dd; }
.rail { background-color: alpha(#0d0e12,0.75); border-right: 1px solid #2b2e38; padding: 8px 6px; }
button.rail { border: none; background-image: none; background-color: transparent; border-radius: 4px; padding: 6px; min-width: 40px; min-height: 40px; box-shadow: none; }
button.rail label { font-size: 18px; }
button.rail:hover { background-color: #1a1c23; }
button.rail.on { background-color: alpha(#c678dd,0.16); box-shadow: inset 2px 0 0 #c678dd; }
label.geant { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 150px; letter-spacing: 6px; color: alpha(#c678dd,0.22); }   /* plein, couleur Cava */
label.kanji { font-size: 46px; font-weight: bold; color: alpha(#c678dd,0.45); }      /* kanji plus voyant, à la couleur Cava (16/11) */
label.ariane { font-size: 10.5px; color: #5b6070; letter-spacing: 1px; }
label.h1 { font-family: "Space Grotesk", sans-serif; font-size: 30px; font-weight: bold; color: #ecedf2; }
label.tag { font-family: "JetBrains Mono", monospace; font-size: 10px; color: #c678dd; border: 1px solid #c678dd; border-radius: 3px; padding: 1px 6px; }
label.sous { color: #8d92a3; font-size: 12.5px; }
.chiffre, .carte, button.carte { background-color: alpha(#1a1c23,0.78); border: 1px solid #2b2e38; border-radius: 4px; padding: 11px 13px; }   /* un peu transparentes : le décor se devine derrière */
.vise { background-image: linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd);
  background-size: 10px 1px, 1px 10px, 10px 1px, 1px 10px; background-position: left top, left top, right bottom, right bottom; background-repeat: no-repeat; }
button.carte { background-image: linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd);
  background-size: 10px 1px, 1px 10px, 10px 1px, 1px 10px; background-position: left top, left top, right bottom, right bottom; background-repeat: no-repeat; box-shadow: none; }
button.carte:hover, button.carte:focus { border-color: #c678dd; background-color: alpha(#20232c,0.9); }
label.gros { font-family: "Space Grotesk", sans-serif; font-size: 26px; color: #ecedf2; }
label.small-tag { font-size: 9.5px; color: #5b6070; }
label.cl { color: #8d92a3; font-size: 11.5px; }
label.num { font-family: "JetBrains Mono", monospace; font-size: 10px; color: #c678dd; background-color: alpha(#c678dd,0.14); border-radius: 3px; padding: 1px 5px; }
label.ct { color: #ecedf2; font-weight: 600; font-size: 13px; }
label.cd { color: #8d92a3; font-size: 11.5px; }
label.pt-on { color: #5fd38d; font-size: 11px; } label.pt-off { color: #5b6070; font-size: 11px; }
label.meta { font-size: 9.5px; color: #5b6070; }
label.etiq { font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 2px; color: #5b6070; }
.ligne-etiq { background-color: #2b2e38; min-height: 1px; }
button.chip { border: 1px solid #2b2e38; background-image: none; background-color: #20232c; border-radius: 3px; padding: 3px 8px; box-shadow: none; }
button.chip label { font-size: 11.5px; color: #ecedf2; }
button.chip.on { border-color: #c678dd; background-color: alpha(#c678dd,0.16); }
button.chip.on label { color: #c678dd; }
button.onglet { border: 1px solid #2b2e38; background-image: none; background-color: transparent; border-radius: 4px; padding: 5px 10px; box-shadow: none; }
button.onglet.on { border-color: #c678dd; background-color: alpha(#c678dd,0.16); }
button.petit { border-radius: 4px; padding: 4px 10px; background-image: none; box-shadow: none; }
button.accent { background-color: #c678dd; border-color: #c678dd; }
button.accent label { color: #1b1029; font-weight: bold; }
button.rouge label { color: #ff6b7a; }
switch { border-radius: 3px; } switch slider { border-radius: 2px; }
switch:checked { background-color: #c678dd; }
label.flou { color: #f2c06b; font-size: 10.5px; border: 1px solid #f2c06b; border-radius: 3px; padding: 0 4px; }
label.astuce { color: #8d92a3; font-size: 11px; border-left: 2px solid #c678dd; padding-left: 8px; }
.deplie { border: 1px solid #c678dd; border-radius: 4px; padding: 8px 10px; background-color: alpha(#1a1c23,0.9); }
button.lien { border: none; background-image: none; background-color: transparent; padding: 2px 4px; box-shadow: none; }
button.lien label { color: #ecedf2; }
.cadre { background-color: #0b0b0e; }
flowboxchild { padding: 0; }
button.vignette { border: 1px solid #2b2e38; background-image: none; background-color: #0d0e12; border-radius: 3px; padding: 3px; box-shadow: none; }
button.vignette:hover { border-color: #c678dd; }
button.vignette.on { border: 2px solid #c678dd; background-color: alpha(#c678dd,0.16); }
scrolledwindow.transparent, scrolledwindow.transparent viewport { background-color: transparent; background-image: none; }
"""


def lire():
    """{rubrique: [(type, texte, clé, aide)]} depuis BureauMenu.sh liste (+ la rubrique Vidéo)"""
    d = {r[0]: [] for r in RUBRIQUES}
    try: out = subprocess.run(["bash", BM, "liste"], capture_output=True, text=True, timeout=15).stdout
    except Exception: out = ""
    for l in out.splitlines():
        p = l.split("\t")
        if len(p) >= 5 and p[0] in d: d[p[0]].append((p[1], p[2], p[3], p[4]))
    d["video"] = [("it", f"{ic}  {n} : {det}", cle, "") for ic, n, det, cle in CREER] + \
                 [("it", f"▶  {c[1]}", "clip:" + c[4], c[0].split("-", 1)[-1] + " · démo") for c in clips()]      # pour la recherche
    return d


def couper(texte):
    """« 🖼️  Carrousel de fonds (détail) » → (icône, nom, détail, état on/off ou '')"""
    t = texte.strip(); ic, _, reste = t.partition(" "); reste = reste.strip()
    if not re.match(r"^\W", ic): ic, reste = "•", t
    etat = ""; m = re.search(r"\s*:\s*(on|off|oui|non)$", reste)
    if m: etat = "on" if m.group(1) in ("on", "oui") else "off"; reste = reste[:m.start()]
    nom, det = reste, ""
    pos = [(reste.find(sep), sep) for sep in (" : ", " (", " · ") if sep in reste]
    if pos:
        i, sep = min(pos); nom, det = reste[:i], reste[i + len(sep):]
        if sep == " (" and det.endswith(")") and det.count("(") < det.count(")"): det = det[:-1]   # « Nom (détail) » → détail sans la « ) » finale
    return ic, nom.strip(), det.strip(), etat


def simple(t):
    """minuscules sans accents : « Révisions » = « revisions »"""
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def usage():
    try: return json.load(open(USAGE))
    except Exception: return {}


def noter_usage(cle):
    u = usage(); u[cle] = u.get(cle, 0) + 1
    os.makedirs(os.path.dirname(USAGE), exist_ok=True)
    with open(USAGE + ".t", "w") as f: json.dump(u, f)
    os.replace(USAGE + ".t", USAGE)


# ───────────── 🎬 Vidéo (Super+Alt+Z : démos, réglages d'enregistrement, outils de création) ─────────────
DEMOS = os.path.join(HERE, "demos")
OPT = os.path.expanduser("~/.local/state/demos-options.conf")
FORMAT = os.path.expanduser("~/.local/state/video-format.conf")
RUN_DEMO = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "demo", "demo.pid")
FORMATS = [("paysage", "Paysage"), ("vertical", "Vertical 9:16"), ("carre", "Carré 1:1"), ("leger", "Léger < 10 Mo"), ("gif", "GIF")]
OPTIONS = [("rec", "● Enregistrer la démo", ""), ("son", "♪ Son de la musique", ""), ("titres", "T Titres à l'écran", ""),
           ("flou_auto", "◐ Flou automatique", "infos perso floutées")]
CREER = [("⏺️", "Enregistrer l'écran", "avec le format choisi", "cmd:FormatVideo.sh menu"),
         ("⬇️", "Télécharger une vidéo", "YouTube, playlists…", "telecharger"),
         ("🎞️", "Intros vidéo SICA", "modèles, texte, couleurs, son", "intros"),
         ("🖼️", "Diaporama", "photos → vidéo", "diapo"),
         ("🌫️", "Flou", "en direct ou dans une vidéo", "flou"),
         ("🧰", "Boîte à outils vidéo", "convertir, montage, Bad Apple…", "outilsvideo")]


def clips():
    """[(groupe « N-Nom », nom, durée s, flou, chemin)] lus dans l'en-tête de chaque clip, triés"""
    out = []
    for f in sorted(os.listdir(os.path.join(DEMOS, "clips"))):
        if not f.endswith(".sh"): continue
        ch = os.path.join(DEMOS, "clips", f); champs = {}
        try:
            for l in open(ch, encoding="utf-8"):
                m = re.match(r"^# (\w+):\s*(.*)", l)
                if m: champs[m.group(1)] = m.group(2).strip()
                elif l.strip() and not l.startswith("#"): break
        except OSError: continue
        if "groupe" in champs:
            out.append((champs["groupe"], champs.get("nom", f), int(re.sub(r"\D", "", champs.get("duree", "")) or 15), champs.get("flou") == "oui", ch))
    return sorted(out, key=lambda c: (int(c[0].split("-")[0]) if c[0].split("-")[0].isdigit() else 99, c[0], c[4]))


def duree(s): return f"{s // 60} min {s % 60:02d}" if s >= 60 else f"{s} s"


def opt(cle, defaut="oui"):
    try:
        v = [l.split("=", 1)[1].strip() for l in open(OPT) if l.startswith(cle + "=")]
        return v[-1] if v else defaut
    except OSError: return defaut


def set_opt(cle, val):
    try: lignes = [l for l in open(OPT) if not l.startswith(cle + "=")]
    except OSError: lignes = []
    os.makedirs(os.path.dirname(OPT), exist_ok=True)
    with open(OPT, "w") as f: f.writelines(lignes + [f"{cle}={val}\n"])


def format_actuel():
    try: return open(FORMAT).read().strip() or "paysage"
    except OSError: return "paysage"


def presentation():
    try: return subprocess.run([os.path.join(HERE, "Presentation.sh"), "etat"], capture_output=True, text=True, timeout=5).stdout.strip() == "oui"
    except Exception: return False


def demo_en_cours(): return os.path.exists(RUN_DEMO)


def lancer_demo(titre, chemins):
    subprocess.Popen([os.path.join(DEMOS, "Demo.sh"), titre, *chemins], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def lancer(cle):
    noter_usage(cle)
    env = dict(os.environ, BUREAU_RETOUR=ME, MENU_RETOUR=ME)
    if cle.startswith("clip:"):
        c = cle[5:]; nom = next((x[1] for x in clips() if x[4] == c), "Démo"); return lancer_demo(nom, [c])
    if cle.startswith("cmd:"): cmd = ["bash", *[os.path.join(HERE, cle[4:].split()[0])], *cle[4:].split()[1:]]
    else: cmd = ["bash", BM, "@@" + cle]
    subprocess.Popen(cmd, env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def etat_ligne():
    """santé · batteries · mises à jour (lus dans les fichiers déjà tenus à jour)"""
    morceaux = []
    try:
        pct = int(open(os.path.expanduser("~/.cache/sante/score")).read().split()[0])
        e = "😄" if pct >= 95 else "🙂" if pct >= 80 else "😐" if pct >= 60 else "😟"; morceaux.append(f"{e} santé {pct} %")
    except Exception: pass
    bats = []
    for b in ("BAT0", "BAT1"):
        try: bats.append(open(f"/sys/class/power_supply/{b}/capacity").read().strip() + " %")
        except OSError: pass
    if bats: morceaux.append("🔋 " + " · ".join(bats))
    n = 0
    for f in ("apt", "flatpak"):
        try: n += sum(1 for l in open(os.path.expanduser(f"~/.cache/mises-a-jour/{f}")) if l.strip())
        except OSError: pass
    morceaux.append(f"🔄 {n} mise(s) à jour" if n else "🔄 tout est à jour")
    return "   ·   ".join(morceaux)


def main():
    import deroulant, fcntl
    if "--montrer" in sys.argv:                           # déjà ouvert ? on le ramène devant au lieu de le fermer
        sys.argv.remove("--montrer")
        try:
            f = open(os.path.join(deroulant.RUN, "bureau.lock"), "a"); fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(f, fcntl.LOCK_UN); f.close()
        except OSError:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(bureau-sica)$' })"], capture_output=True); return
    if not deroulant.basculer("bureau"): return          # déjà ouvert → ce 2e appui le ferme
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("bureau-sica")
    try: import meteo_dessin; CSS_METEO = meteo_dessin.CSS          # 27/11 : bloc météo de l'accueil
    except Exception: CSS_METEO = ""
    try: import CouleurCava; css = CouleurCava.teinter(CSS + CSS_METEO)
    except Exception: css = CSS + CSS_METEO
    p = Gtk.CssProvider(); p.load_from_data(css.encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    data = lire()
    debut = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in data else "accueil"

    def cls(w, *c):
        for x in c: w.get_style_context().add_class(x)
        return w

    def lbl(t, *c, wrap=False, x=0):
        l = Gtk.Label(label=t, xalign=x); l.set_line_wrap(wrap)
        if wrap: l.set_max_width_chars(34)
        return cls(l, *c)

    import BureauEffets as FX
    try: import CouleurCava; ACC = CouleurCava._couleurs()[0]
    except Exception: ACC = "#15a5ca"
    DECOR = {"accueil": ("SICA", "司令"), "perso": ("PERSO", "色と光"), "musique": ("MUSIQUE", "音楽"), "outils": ("OUTILS", "道具"),
             "apprendre": ("APPRENDRE", "学び"), "agenda": ("AGENDA", "予定"), "pro": ("PRO", "仕事"), "video": ("VIDÉO", "映像"),
             "barres": ("BARRES", "操作"), "sante": ("SANTÉ", "健康"), "recherche": ("RECHERCHE", "探す")}
    SOUS_PERSO = [("fenetres", "🪟 Fenêtres et effets", "🪟 FENÊTRES"), ("fonds", "🖼️ Fonds", "🖼️ FOND D'ÉCRAN"), ("cava", "🎵 Cava et platine", "🎵 COULEURS ET MUSIQUE"),
                  ("terminal", "🖥️ Terminal", "🖥️ TERMINAL"), ("neovim", "📝 Neovim", "📝 NEOVIM"), ("fiche", "👤 Fiche perso", "👤 FICHE PERSO")]

    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, Gio
    ICO = os.path.join(HERE, "icones")
    ICONES_DEMOS = {"KooL Dots, natif": "demos/kool.svg", "Système": "demos/systeme.svg", "Ma déco": "demos/deco.svg", "Musique": "demos/musique.svg",   # 10/12 : icônes maison, plus de logos
                    "Productivité": "demos/productivite.svg", "Teaser": "demos/teaser.svg", "Vidéo": "demos/video.svg", "Mes outils": "demos/outils.svg",
                    "IA locale": "demos/ia.svg", "Cyber": "demos/cyber.svg"}
    ICONES_TUILES = {"series": "cinema.svg", "certifs": "azure-app-service-certificates.svg"}
    _cache_pix = {}
    def pix(nom, larg, haut=None):
        """image d'icones/ à la taille voulue ; dans les SVG, #c678dd devient la couleur Cava"""
        k = (nom, larg, haut)
        if k in _cache_pix: return _cache_pix[k]
        f = os.path.join(ICO, nom); p_ = None
        try:
            if f.endswith(".svg"):
                data = open(f, encoding="utf-8").read().replace("#c678dd", ACC).encode()
                p_ = GdkPixbuf.Pixbuf.new_from_stream_at_scale(Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(data)), larg, haut or larg, True, None)
            else: p_ = GdkPixbuf.Pixbuf.new_from_file_at_scale(f, larg, haut or larg, True)
        except Exception: p_ = None
        _cache_pix[k] = p_; return p_

    win = Gtk.Window(title="🏠 Bureau"); win.set_default_size(1100, 700); cls(win, "hud")
    racine = Gtk.Box(orientation=V); win.add(racine)

    # ── haut : marque · recherche (active d'office) · état · ❓ · ✕
    haut = cls(Gtk.Box(spacing=12), "haut"); racine.pack_start(haut, False, False, 0)
    m = lbl("", "marque"); m.set_markup(f"SIC<span foreground='{ACC}'>A</span>"); haut.pack_start(m, False, False, 0)
    q = cls(Gtk.Entry(), "cherche"); q.set_placeholder_text("🔎 Chercher dans tout le bureau (ex. cava, vidéo, mot de passe)… · Entrée = ouvrir le 1er")
    haut.pack_start(q, True, True, 0)
    etat_h = lbl("", "etat-h"); etat_h.set_use_markup(True); haut.pack_start(etat_h, False, False, 0)
    ba = cls(Gtk.Button(label="❓"), "petit"); ba.set_tooltip_text("Comment ça marche ?")
    ba.connect("clicked", lambda *_: subprocess.Popen(["python3", os.path.join(HERE, "Guide.py"), "menus"], start_new_session=True))
    bx = cls(Gtk.Button(label="✕"), "petit"); bx.set_tooltip_text("Fermer (Échap, ou Super+Z)"); bx.connect("clicked", lambda *_: Gtk.main_quit())
    haut.pack_start(ba, False, False, 0); haut.pack_start(bx, False, False, 0)

    def maj_etat_h():
        morceaux = ["STATUS: <span foreground='#5fd38d'>ACTIF</span>"]
        try: morceaux.append(f"santé {int(open(os.path.expanduser('~/.cache/sante/score')).read().split()[0])} %")
        except Exception: pass
        bats = []
        for bt in ("BAT0", "BAT1"):
            try: bats.append(open(f"/sys/class/power_supply/{bt}/capacity").read().strip() + " %")
            except OSError: pass
        if bats: morceaux.append("🔋 " + " · ".join(bats))
        etat_h.set_markup(" · ".join(morceaux))
    maj_etat_h()

    # ── corps : rail d'icônes · zone (filigrane géant + kanji par-dessus, laissent passer les clics)
    corps = Gtk.Box(orientation=H); racine.pack_start(corps, True, True, 0)
    rail = cls(Gtk.Box(orientation=V, spacing=4), "rail"); corps.pack_start(rail, False, False, 0)
    ext = Gtk.Overlay(); corps.pack_start(ext, True, True, 0)      # couche du fond (décor) puis, par-dessus, le contenu qui défile
    ov = Gtk.Overlay(); ext.add(ov); ov.add(Gtk.Box())
    sc = cls(Gtk.ScrolledWindow(), "transparent"); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); ext.add_overlay(sc)
    centre = Gtk.Box(orientation=V, spacing=14); centre.set_border_width(22); sc.add(centre)
    centre.set_margin_end(56)                                     # bande de droite réservée au kanji (plus de cartes dessous)
    geant = lbl("SICA", "geant"); geant.set_halign(Gtk.Align.END); geant.set_valign(Gtk.Align.START); geant.set_margin_top(6); geant.set_margin_end(14)
    kanji = lbl("", "kanji"); kanji.set_halign(Gtk.Align.END); kanji.set_valign(Gtk.Align.CENTER); kanji.set_margin_end(18); kanji.set_justify(Gtk.Justification.CENTER)
    GEANT = {"px": 0, "prov": Gtk.CssProvider()}; geant.get_style_context().add_provider(GEANT["prov"], Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
    def taille_geant(*_):
        """le grand mot tient dans la moitié droite, en haut (taille recalculée selon le mot et la largeur)"""
        from gi.repository import Pango
        W = ext.get_allocated_width()
        if W < 50: return False
        lay = Pango.Layout(geant.get_pango_context()); fd = Pango.FontDescription("Space Grotesk Bold"); fd.set_absolute_size(100 * Pango.SCALE)
        lay.set_font_description(fd); lay.set_text(geant.get_text(), -1); w100 = lay.get_pixel_size()[0] + 6 * len(geant.get_text())
        px = int(max(48, min(100, 100 * W * 0.45 / max(w100, 1))))
        if px != GEANT["px"]:
            GEANT["px"] = px; GEANT["prov"].load_from_data(f"label.geant {{ font-size: {px}px; }}".encode())
        return False
    ext.connect("size-allocate", lambda *_: GLib.idle_add(taille_geant))
    fond_deco = Gtk.DrawingArea(); FOND = {"rid": None}
    def dessin_fond(w, cr):
        """le décor de la rubrique, en PLEIN FOND (toute la page), sombre pour rester lisible"""
        import math
        W, Hh = w.get_allocated_width(), w.get_allocated_height(); rid = FOND["rid"]
        r_, g_, b_ = (int(ACC[i:i + 2], 16) / 255 for i in (1, 3, 5))
        if rid == "musique":                                   # 🎵 la platine néon, en grand et en léger
            cx, cy, R = W * 0.62, Hh * 0.55, min(W, Hh) * 0.46
            cr.push_group()
            for k in range(6, 0, -1):
                cr.arc(cx, cy, R + k * R * 0.045, 0, 2 * math.pi); cr.set_source_rgba(r_, g_, b_, 0.07); cr.fill()
            cr.arc(cx, cy, R, 0, 2 * math.pi); cr.set_source_rgb(0.05, 0.05, 0.06); cr.fill(); cr.set_line_width(max(1, R / 100))
            for k in range(1, 22):
                rk = R * (1 - k * 0.032)
                if rk <= R * 0.36: break
                cr.arc(cx, cy, rk, 0, 2 * math.pi); gg = 0.16 if k % 2 else 0.11; cr.set_source_rgb(gg, gg, gg + 0.01); cr.stroke()
            cr.arc(cx, cy, R, 0, 2 * math.pi); cr.set_line_width(max(2, R / 40)); cr.set_source_rgb(r_, g_, b_); cr.stroke()
            cr.arc(cx, cy, R * 0.34, 0, 2 * math.pi); cr.set_source_rgb(r_, g_, b_); cr.fill()
            for i, h in enumerate((10, 22, 15, 30, 18, 26, 12, 20, 9, 24, 14)):
                hh = h * Hh / 300; cr.rectangle(cx - R * 0.5 + i * R * 0.095, Hh - 8 - hh, R * 0.06, hh); cr.set_source_rgba(r_, g_, b_, 0.9); cr.fill()
            cr.pop_group_to_source(); cr.paint_with_alpha(0.30); return
        f = {"perso": "decors/perso.svg", "outils": "decors/outils.svg", "apprendre": "decors/apprendre.svg", "agenda": "decors/agenda.svg",
             "pro": "decors/pro.png", "video": "decors/video.svg"}.get(rid)
        if not f or W < 10: return
        p_ = pix(f, W, Hh)                                     # toute la page, sans déformer (contenu centré)
        if p_ is None: return
        Gdk.cairo_set_source_pixbuf(cr, p_, (W - p_.get_width()) / 2, (Hh - p_.get_height()) / 2)
        cr.paint_with_alpha(0.45 if rid == "pro" else 0.55)
    fond_deco.connect("draw", dessin_fond)
    ov.add_overlay(fond_deco)
    for w_ in (geant, kanji): ov.add_overlay(w_)      # tout le décor est DERRIÈRE le contenu

    pied = cls(Gtk.Box(spacing=16), "haut"); racine.pack_start(pied, False, False, 0)
    pied_g = lbl("FPS: 60 · TRACKING", "pied"); pied.pack_start(pied_g, False, False, 0)
    pied.pack_start(lbl("Entrée = ouvrir · Échap = fermer · taper n'importe où = chercher", "pied"), False, False, 0)
    pied.pack_end(lbl(f"PALETTE · CAVA · {ACC.upper()}", "pied"), False, False, 0)

    S = {"rub": debut, "premiere": None, "sous": sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] in [x[0] for x in SOUS_PERSO] else "fenetres", "anim": None}
    boutons_rub = {}

    def decor(rid):
        g, k = DECOR.get(rid, ("SICA", "司令")); geant.set_text(g); kanji.set_text("\n".join(k))
        GLib.idle_add(taille_geant)
        FOND["rid"] = rid; fond_deco.queue_draw()
        n = [r[0] for r in RUBRIQUES].index(rid) + 1 if rid in [r[0] for r in RUBRIQUES] else 0
        pied_g.set_text(f"FPS: 60 · TRACKING · RUBRIQUE {n:02d}" if n else "FPS: 60 · TRACKING")

    def vider():
        if S.get("anim"): GLib.source_remove(S["anim"]); S["anim"] = None
        for c in centre.get_children(): c.destroy()
        S["premiere"] = None

    def entete(chemin, titre, accent="", tag="", sous="", aide=None, actions=()):
        centre.pack_start(lbl("BUREAU › " + " › ".join(x.upper() for x in chemin), "ariane"), False, False, 0)
        h = Gtk.Box(spacing=12); centre.pack_start(h, False, False, 0)
        t = lbl("", "h1"); t.set_markup(GLib.markup_escape_text(titre) + (f" <span foreground='{ACC}'>{GLib.markup_escape_text(accent)}</span>" if accent else ""))
        h.pack_start(t, False, False, 0)
        if tag: tg = lbl(tag, "tag"); tg.set_valign(Gtk.Align.CENTER); h.pack_start(tg, False, False, 0)
        if aide or actions:                    # boutons sous le titre (la droite reste libre pour le grand mot)
            rb = Gtk.Box(spacing=8); centre.pack_start(rb, False, False, 0)
            if aide:
                b = cls(Gtk.Button(label="❓ Comment ça marche ?"), "petit"); b.connect("clicked", lambda *_: lancer(aide)); b.set_no_show_all(True); rb.pack_start(b, False, False, 0)
            for txt, f, *c in actions:
                b = cls(Gtk.Button(label=txt), "petit", *c); b.connect("clicked", f); rb.pack_start(b, False, False, 0)
        if sous: centre.pack_start(lbl(sous, "sous", wrap=True), False, False, 0)

    def anneau(pct, taille=46):
        z = Gtk.DrawingArea(); z.set_size_request(taille, taille)
        r_, g_, b_ = (int(ACC[i:i + 2], 16) / 255 for i in (1, 3, 5))
        def dessin(_w, cr):
            import math; c = taille / 2; ra = c - 5
            cr.set_line_width(5); cr.set_source_rgba(1, 1, 1, 0.10); cr.arc(c, c, ra, 0, 2 * math.pi); cr.stroke()
            if pct > 0: cr.set_source_rgb(r_, g_, b_); cr.arc(c, c, ra, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(pct, 100) / 100); cr.stroke()
            cr.set_source_rgb(0.93, 0.93, 0.95); cr.select_font_face("monospace", 0, 0); cr.set_font_size(10)
            t = f"{pct}%"; e = cr.text_extents(t); cr.move_to(c - e.width / 2 - e.x_bearing, c + e.height / 2); cr.show_text(t)
        z.connect("draw", dessin); return z

    def chiffres(liste):
        """[(petit tag, valeur, libellé)] ou ("anneau", pct, libellé) → rangée de gros chiffres (2 à 4 par ligne)"""
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_homogeneous(True)
        fb.set_min_children_per_line(2); fb.set_max_children_per_line(4); fb.set_column_spacing(10); fb.set_row_spacing(10)
        for tg, val, lib in liste:
            c = cls(Gtk.Box(spacing=10), "chiffre", "vise")
            if tg == "anneau": c.pack_start(anneau(val), False, False, 0); c.pack_start(lbl(lib, "cl", wrap=True), False, False, 0)
            else:
                col = Gtk.Box(orientation=V); c.pack_start(col, True, True, 0)
                col.pack_start(lbl(str(val), "gros"), False, False, 0); col.pack_start(lbl(lib, "cl"), False, False, 0)
                c.pack_end(lbl(tg, "small-tag"), False, False, 0)
            fb.add(c)
        centre.pack_start(fb, False, False, 0)

    def etiq(t):
        b = Gtk.Box(spacing=10); b.pack_start(lbl(t.upper(), "etiq"), False, False, 0)
        l_ = cls(Gtk.Box(), "ligne-etiq"); l_.set_valign(Gtk.Align.CENTER); b.pack_start(l_, True, True, 0)
        centre.pack_start(b, False, False, 0)

    def grille(elements, mini=240):
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_homogeneous(True)
        fb.set_min_children_per_line(1); fb.set_max_children_per_line(4); fb.set_column_spacing(10); fb.set_row_spacing(10)
        for e in elements: e.set_size_request(mini, -1); fb.add(e)
        return fb

    def tete_carte(boite, n, titre, actif=None):
        t = Gtk.Box(spacing=8); boite.pack_start(t, False, False, 0)
        if n: t.pack_start(lbl(f"{n:02d}", "num"), False, False, 0)
        t.pack_start(lbl(titre, "ct", wrap=True), True, True, 0)
        if actif is not None: t.pack_end(lbl("● actif" if actif else "○ coupé", "pt-on" if actif else "pt-off"), False, False, 0)

    def carte(n, titre, actif=None, meta=""):
        c = cls(Gtk.Box(orientation=V, spacing=9), "carte", "vise"); tete_carte(c, n, titre, actif)
        if meta: c.meta = lbl(meta, "meta")
        return c

    def fin_carte(c):
        if getattr(c, "meta", None): c.pack_end(c.meta, False, False, 0)
        return c

    def tuile(ic, nom, det, etat, cle, ou="", n=0):
        b = cls(Gtk.Button(), "carte"); b.set_relief(Gtk.ReliefStyle.NONE)
        bb = Gtk.Box(orientation=V, spacing=6); b.add(bb)
        if cle in ICONES_TUILES and pix(ICONES_TUILES[cle], 30):
            l_ = Gtk.Box(spacing=8); bb.pack_start(l_, False, False, 0)
            l_.pack_start(Gtk.Image.new_from_pixbuf(pix(ICONES_TUILES[cle], 30)), False, False, 0)
            tete_carte(l_, n, nom, (etat == "on") if etat else None)
        else: tete_carte(bb, n, f"{ic}  {nom}", (etat == "on") if etat else None)
        sous = " · ".join(x for x in (ou, det) if x)
        if sous: bb.pack_start(lbl(sous, "cd", wrap=True), False, False, 0)
        b.connect("clicked", lambda *_: lancer(cle))      # le Bureau reste ouvert
        return b

    def chips(options, actif, rappel):
        """options [(valeur, texte)] → boutons-pastilles, un seul allumé ; rappel(valeur)"""
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_column_spacing(4); fb.set_row_spacing(4)
        fb.set_max_children_per_line(30); fb.set_min_children_per_line(1)
        btns = {}
        def clic(v):
            for k, b in btns.items(): (b.get_style_context().add_class if k == v else b.get_style_context().remove_class)("on")
            rappel(v)
        for v, t in options:
            b = cls(Gtk.Button(label=t), "chip", *(("on",) if v == actif else ())); b.connect("clicked", lambda _b, v=v: clic(v)); fb.add(b); btns[v] = b
        return fb

    def interrupteur(actif, rappel):
        sw = Gtk.Switch(); sw.set_active(actif); sw.set_valign(Gtk.Align.CENTER); sw.set_halign(Gtk.Align.END)
        sw.connect("notify::active", lambda w, _p: rappel(w.get_active())); return sw

    def ajouter_tuiles(liste, ou_par_cle=None, numeros=True):
        tu = []
        for i, it in enumerate(liste, 1):
            t = tuile(it[1], it[2], it[3], it[4], it[5], (ou_par_cle or {}).get(it[5], ""), i if numeros else 0); tu.append(t)
            if S["premiere"] is None: S["premiere"] = t
        centre.pack_start(grille(tu), False, False, 0)

    def items_visibles(rid):
        """[(type, ic, nom, det, etat, cle, aide)] sans Retour / renvois de rubriques ; l'aide ❓ à part"""
        out, aide = [], None
        for ty, texte, cle, ind in data.get(rid, []):
            if ty == "cat": out.append(("cat", texte)); continue
            if cle in CACHER or texte.startswith("↩️"): continue
            if texte.startswith("❓  Comment ça marche"): aide = cle; continue
            ic, nom, det, etat = couper(texte); out.append(("it", ic, nom, det or ind, etat, cle, ind))
        return out, aide

    # ───── 🎨 Personnalisation ─────
    def montrer_perso():
        items, aide = items_visibles("perso"); sp = S["sous"]; nom_sp = next(x[1] for x in SOUS_PERSO if x[0] == sp)
        idx = [x[0] for x in SOUS_PERSO].index(sp) + 1
        entete(["Personnalisation", nom_sp.split(" ", 1)[1]], *({"fenetres": ("Fenêtres", "& effets")}.get(sp, (nom_sp.split(" ", 1)[1], ""))),
               tag=f"SOUS-PAGE {idx} / {len(SOUS_PERSO)}", aide=aide)
        ong = Gtk.Box(spacing=6); centre.pack_start(ong, False, False, 0)
        for k, t, _c in SOUS_PERSO:
            b = cls(Gtk.Button(label=t), "onglet", *(("on",) if k == sp else ())); b.connect("clicked", lambda _b, k=k: (S.update(sous=k), montrer_rubrique("perso"))); ong.pack_start(b, False, False, 0)
        if sp == "fenetres": page_effets(); centre.show_all(); return
        if sp == "fonds": page_fonds(); centre.show_all(); return
        if sp == "cava": page_cava(); centre.show_all(); return
        if sp == "terminal": page_terminal(); centre.show_all(); return
        if sp == "neovim": page_neovim(); centre.show_all(); return
        cat = next(x[2] for x in SOUS_PERSO if x[0] == sp); bloc, dedans = [], False
        for it in items:
            if it[0] == "cat": dedans = it[1] == cat; continue
            if dedans: bloc.append(it)
        etiq(f"{len(bloc)} outil(s) · s'ouvrent comme avant, en attendant leur vraie page")
        ajouter_tuiles(bloc); centre.show_all()

    def page_effets():
        d = FX.lire(); anims = FX.animations(); actu = FX.animation_actuelle()
        def rafraichir(): GLib.timeout_add(250, lambda: (montrer_rubrique("perso"), False)[1])
        chiffres([("ANIM", len(anims), "styles d'animation"), ("BLUR", len(FX.variantes_reelles()), "styles de flou"),
                  ("FX", FX.actifs(d), "effets allumés"), ("anneau", round(100 * FX.actifs(d) / 4), "effets allumés\nsur 4")])
        etiq("Animations · Super+Shift+A")
        c = carte(1, "🎬  Style d'animation", True, f"ACTUEL : {(actu or '—').upper()} · {len(anims)} STYLES")
        c.pack_start(chips([(a, a) for a in anims], actu, lambda v: (FX.choisir_animation(v), rafraichir())), False, False, 0)
        centre.pack_start(fin_carte(c), False, False, 0)

        etiq("Effets de fenêtres")
        cs = []
        c = carte(2, "⏻  Tous les effets", d["tout"] == "on", "COUPER = PLUS AUCUN EFFET")
        c.pack_start(interrupteur(d["tout"] == "on", lambda v: (FX.ecrire("tout", "on" if v else "off"), rafraichir())), False, False, 0); cs.append(fin_carte(c))
        c = carte(3, "💧  Style du flou", d["variante"] != "kawase", f"VITESSE : {FX.VITESSES[int(d.get('anim', 0))].upper()}")
        c.pack_start(chips(FX.variantes_reelles(), d["variante"], lambda v: (FX.ecrire("variante", v), rafraichir())), False, False, 0)
        c.pack_start(lbl("Vitesse de l'animation du flou", "cd"), False, False, 0)
        c.pack_start(chips([(str(i), t) for i, t in enumerate(FX.VITESSES)], d.get("anim", "0"), lambda v: FX.ecrire("anim", v)), False, False, 0); cs.append(fin_carte(c))
        c = carte(4, "🌀  Wobble", d["wobble"] == "on", "LES FENÊTRES ONDULENT QUAND TU LES DÉPLACES")
        c.pack_start(interrupteur(d["wobble"] == "on", lambda v: (FX.ecrire("wobble", "on" if v else "off"), rafraichir())), False, False, 0)
        c.pack_start(chips([(str(i), t) for i, t in enumerate(FX.WOBBLE)], d.get("wobble_niv", "2"), lambda v: FX.ecrire("wobble_niv", v)), False, False, 0); cs.append(fin_carte(c))
        c = carte(5, "✨  Glow (halo intérieur)", d["glow"] == "on", "TAILLE · COULEUR")
        c.pack_start(interrupteur(d["glow"] == "on", lambda v: (FX.ecrire("glow", "on" if v else "off"), rafraichir())), False, False, 0)
        c.pack_start(chips([(str(i), t) for i, t in enumerate(FX.GLOW)], d.get("glow_niv", "1"), lambda v: FX.ecrire("glow_niv", v)), False, False, 0)
        lc = Gtk.Box(spacing=6); c.pack_start(lc, False, False, 0)
        lc.pack_start(lbl("🎵 suit la couleur Cava", "cd"), True, True, 0)
        lc.pack_end(interrupteur(d.get("glow_cava", "on") == "on", lambda v: FX.ecrire("glow_cava", "on" if v else "off")), False, False, 0)
        lp = Gtk.Box(spacing=6); c.pack_start(lp, False, False, 0)
        def pip(cle, alpha):
            def go(*_):
                h = FX.pipette()
                if h: FX.ecrire("glow_cava", "off", False); FX.ecrire(cle, h + alpha); rafraichir()
            return go
        for t, cle, al in (("🎯 Couleur (pipette)", "glow_couleur", "ee"), ("🎯 Fenêtres inactives", "glow_inactif", "99")):
            b = cls(Gtk.Button(label=t), "chip"); b.connect("clicked", pip(cle, al)); lp.pack_start(b, False, False, 0)
        cs.append(fin_carte(c))
        c = carte(6, "🏃  Flou de mouvement", d["motion"] == "on", "TRAÎNÉE FLOUE DERRIÈRE LES FENÊTRES")
        c.pack_start(interrupteur(d["motion"] == "on", lambda v: (FX.ecrire("motion", "on" if v else "off"), rafraichir())), False, False, 0)
        c.pack_start(chips([(str(i), t) for i, t in enumerate(FX.MOTION)], d.get("motion_niv", "1"), lambda v: FX.ecrire("motion_niv", v)), False, False, 0); cs.append(fin_carte(c))
        centre.pack_start(grille(cs, 300), False, False, 0)
        centre.pack_start(lbl("Flou et opacité : sur leurs raccourcis Super+Alt+O et Super+Ctrl+O. Chaque choix s'applique tout de suite et reste après un redémarrage.", "astuce", wrap=True), False, False, 0)

    # ───── 🖼️ Fonds ─────
    import BureauFonds as FD, threading

    def galerie(chemins, actuel, mini_de, choisir, hauteur=330, larg=176):
        """vignettes avec la VRAIE image (miniatures faites en arrière-plan, au fur et à mesure)"""
        scg = Gtk.ScrolledWindow(); scg.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); scg.set_min_content_height(hauteur)
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_homogeneous(True); fb.set_max_children_per_line(8)
        fb.set_column_spacing(8); fb.set_row_spacing(8); scg.add(fb)
        btns, images = {}, {}
        def clic(c):
            for k, b in btns.items(): (b.get_style_context().add_class if k == c else b.get_style_context().remove_class)("on")
            choisir(c)
        for c in chemins:
            b = cls(Gtk.Button(), "vignette", *(("on",) if c == actuel else ())); b.set_relief(Gtk.ReliefStyle.NONE); b.set_tooltip_text(os.path.basename(c))
            bx_ = Gtk.Box(orientation=V, spacing=4); b.add(bx_)
            im = Gtk.Image(); im.set_size_request(larg, larg * 9 // 16); bx_.pack_start(im, False, False, 0)
            nm = lbl(os.path.splitext(os.path.basename(c))[0], "meta"); nm.set_ellipsize(3); nm.set_max_width_chars(20); bx_.pack_start(nm, False, False, 0)
            b.connect("clicked", lambda _b, c=c: clic(c)); fb.add(b); btns[c] = b; images[c] = im
        etat = {"fini": False}
        scg.connect("destroy", lambda *_: etat.update(fini=True))
        def poser(c, m):
            if etat["fini"] or not m: return False
            try: images[c].set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(m, larg, larg * 9 // 16, False))
            except Exception: pass
            return False
        def travail():
            ordre = ([actuel] if actuel in chemins else []) + [c for c in chemins if c != actuel]
            for c in ordre:
                if etat["fini"]: return
                GLib.idle_add(poser, c, mini_de(c))
        threading.Thread(target=travail, daemon=True).start()
        return scg

    def page_fonds():
        ff, vids = FD.fonds(), FD.videos(); act, vact = FD.fond_actuel(), FD.video_active()
        noms_eff = dict(FD.EFFETS)
        chiffres([("WALL", len(ff), "fonds d'écran"), ("ANIM", len(vids), "fonds animés"),
                  ("FX", noms_eff.get(FD.effet_actif(), "—"), "effet + actuel"), ("LIVE", "oui" if vact else "non", "fond animé en cours")])
        etiq("Fond d'écran · clic = appliquer · même dossier que le carrousel")
        c = carte(1, "🖼️  Choisir un fond", True, f"ACTUEL : {os.path.basename(act).upper() if act else '—'} · {len(ff)} FONDS")
        c.pack_start(galerie(ff, act, FD.miniature, FD.appliquer_fond), True, True, 0)
        bc = cls(Gtk.Button(label="↗ Carrousel plein écran (Super+W)"), "chip"); bc.set_halign(Gtk.Align.START); bc.connect("clicked", lambda *_: lancer("carrousel")); c.pack_start(bc, False, False, 0)
        centre.pack_start(fin_carte(c), False, False, 0)

        etiq("✨ Effets + · Super+Shift+W")
        cs = []
        c = carte(2, "✨  Effet sur le fond", FD.effet_actif() != "aucun", f"THÈME : {FD.theme_actif().upper()}")
        c.pack_start(chips(FD.EFFETS, FD.effet_actif(), lambda v: FD.choisir_effet(v, FD.theme_actif())), False, False, 0)
        c.pack_start(lbl("Thème de couleurs", "cd"), False, False, 0)
        c.pack_start(chips([(t, t) for t in FD.THEMES], FD.theme_actif(), lambda v: (FD.set_conf("effet_theme", v), FD.choisir_effet("theme", v))), False, False, 0); cs.append(fin_carte(c))
        c = carte(3, "👁️  Effets visibles dans la liste", None, "« GÉRER LES EFFETS + »")
        for i, n in FD.EFFETS[1:]:
            l_ = Gtk.Box(spacing=6); l_.pack_start(lbl(n, "cd"), True, True, 0)
            l_.pack_end(interrupteur(i in FD.effets_visibles(), lambda v, i=i: FD.basculer_visible(i)), False, False, 0); c.pack_start(l_, False, False, 0)
        cs.append(fin_carte(c))
        c = carte(4, "󰸉  Effets KooLDots d'origine", None, "MENU DE KOOL")
        b_ = cls(Gtk.Button(label="↗ Ouvrir les effets KooL"), "chip"); b_.connect("clicked", lambda *_: FD.effets_kool()); c.pack_start(b_, False, False, 0); cs.append(fin_carte(c))
        centre.pack_start(grille(cs, 280), False, False, 0)

        etiq(f"🎞️ Fonds animés · {len(vids)} vidéos · {FD.dossier_videos().replace(os.path.expanduser('~'), '~')}")
        c = carte(5, "🎞️  Fond animé", bool(vact), f"EN COURS : {os.path.basename(vact).upper() if vact else 'AUCUN'}")
        c.pack_start(galerie(vids, vact, FD.mini_video, FD.jouer, 200), True, True, 0)
        lb = Gtk.Box(spacing=6); c.pack_start(lb, False, False, 0)
        for t, f in (("🖼️ Revenir au fond fixe", lambda *_: (FD.fond_fixe(), GLib.timeout_add(600, lambda: (montrer_rubrique("perso"), False)[1]))),
                     ("➕ Ajouter une vidéo…", lambda *_: threading.Thread(target=lambda: (FD.ajouter_video(), GLib.idle_add(montrer_rubrique, "perso")), daemon=True).start()),
                     ("📂 Ouvrir le dossier", lambda *_: subprocess.Popen(["xdg-open", FD.dossier_videos()], start_new_session=True))):
            b_ = cls(Gtk.Button(label=t), "chip"); b_.connect("clicked", f); lb.pack_start(b_, False, False, 0)
        centre.pack_start(fin_carte(c), False, False, 0)
        cs = []
        c = carte(6, "🔲  Cadrage de la vidéo", None, "ENTIER · REMPLIR · ÉTIRER")
        c.pack_start(chips([("entier", "entier"), ("remplir", "remplir"), ("etirer", "étirer")], FD.opt("cadrage", "entier"), lambda v: FD.set_opt("cadrage", v)), False, False, 0); cs.append(fin_carte(c))
        c = carte(7, "⚙️  Options des fonds animés", None, "")
        for k, t, d in (("leger", "⚡ Mode léger (30 images/s)", "oui"), ("couleurs", "🎨 Couleurs Cava / bordures depuis le fond", "oui"),
                        ("pause_batterie", "🔋 Pause sur batterie", "non"), ("pause_verrou", "🔒 Pause écran verrouillé", "oui")):
            l_ = Gtk.Box(spacing=6); l_.pack_start(lbl(t, "cd"), True, True, 0)
            l_.pack_end(interrupteur(FD.opt(k, d) == "oui", lambda v, k=k: FD.set_opt(k, "oui" if v else "non")), False, False, 0); c.pack_start(l_, False, False, 0)
        cs.append(fin_carte(c))
        centre.pack_start(grille(cs, 300), False, False, 0)

    # ───── 🎵 Cava et platine ─────
    import BureauCava as CV

    def ligne_sw(c, texte, actif, rappel):
        l_ = Gtk.Box(spacing=6); l_.pack_start(lbl(texte, "cd"), True, True, 0); l_.pack_end(interrupteur(actif, rappel), False, False, 0); c.pack_start(l_, False, False, 0)

    def page_cava():
        d = CV.lire(); g = lambda k, df: d.get(k, df)
        rafr = lambda: GLib.timeout_add(300, lambda: (montrer_rubrique("perso"), False)[1])
        zones = sum(g(k, "off") == "on" for k in ("cava_haut", "cava_bas", "bordure_cava"))
        chiffres([("STYLE", g("cava_style", "blocs"), "style Cava"), ("COUL", dict(CV.COULEURS).get(g("cava_couleur", "wallust"), g("cava_couleur", "wallust")), "couleur Cava"),
                  ("ON", zones, "zones Cava allumées"), ("PLAT", "néon" if g("platine", "on") == "on" else "coupée", "platine")])
        etiq("🎚️ Cava")
        c = carte(1, "󰺢  Style (haut + bas)", True, "10 STYLES")
        c.pack_start(chips([(x, x) for x in CV.STYLES], g("cava_style", "blocs"), lambda v: CV.regler("cava_style", v)), False, False, 0)
        centre.pack_start(fin_carte(c), False, False, 0)
        c = carte(2, "󰏘  Couleur (haut + bas)", True, "★ = TES COULEURS (8 MAX) · 🎯 = PIPETTE")
        opts = CV.COULEURS + [(h, "★ " + h) for h in CV.favoris()]
        c.pack_start(chips(opts, g("cava_couleur", "wallust"), lambda v: CV.regler("cava_couleur", v)), False, False, 0)
        def pip(*_):
            h = CV.pipette()
            if h: CV.regler("cava_couleur", h); CV.ajouter_favori(h); rafr()
        b_ = cls(Gtk.Button(label="🎯 Prendre une couleur à l'écran (pipette)"), "chip"); b_.set_halign(Gtk.Align.START); b_.connect("clicked", pip); c.pack_start(b_, False, False, 0)
        centre.pack_start(fin_carte(c), False, False, 0)
        cs = []
        c = carte(3, "󰽰  Cava liquide (haut)", g("cava_haut", "off") == "on"); ligne_sw(c, "afficher", g("cava_haut", "off") == "on", lambda v: (CV.regler("cava_haut", "on" if v else "off"), rafr())); cs.append(fin_carte(c))
        c = carte(4, "󰕾  Barre Cava (bas)", g("cava_bas", "off") == "on", "HAUTEUR")
        ligne_sw(c, "afficher", g("cava_bas", "off") == "on", lambda v: (CV.regler("cava_bas", "on" if v else "off"), rafr()))
        c.pack_start(chips([(x, x) for x in CV.HAUTEURS], g("cava_bas_hauteur", "moyenne"), lambda v: CV.regler("cava_bas_hauteur", v)), False, False, 0); cs.append(fin_carte(c))
        c = carte(5, "󰂵  Transparence", None, "OPACITÉ EN %")
        c.pack_start(chips([(x, x + " %") for x in CV.OPACITES], g("cava_opacite", "90"), lambda v: CV.regler("cava_opacite", v)), False, False, 0); cs.append(fin_carte(c))
        c = carte(6, "󰹑  Bordure et contour Cava", g("bordure_cava", "off") == "on", "FENÊTRES · SÉRIES · CENTRE…")
        b_ = cls(Gtk.Button(label="↗ Réglages de la bordure Cava"), "chip"); b_.connect("clicked", lambda *_: subprocess.Popen([os.path.join(HERE, "BordureMenu.sh")], start_new_session=True, env=dict(os.environ, MENU_RETOUR=ME))); c.pack_start(b_, False, False, 0); cs.append(fin_carte(c))
        c = carte(7, "🪟  Couleur Cava dans les applis", g("cava_applis", "off") == "on", "GTK / QT · AU PROCHAIN LANCEMENT")
        ligne_sw(c, "activer", g("cava_applis", "off") == "on", lambda v: (CV.regler("cava_applis", "on" if v else "off"), rafr()))
        b_ = cls(Gtk.Button(label="🔍 Quelles applis la prennent ?"), "chip"); b_.connect("clicked", lambda *_: lancer("pcavliste")); c.pack_start(b_, False, False, 0); cs.append(fin_carte(c))
        centre.pack_start(grille(cs, 280), False, False, 0)
        etiq("💿 Platine")
        cs = []
        c = carte(8, "󰎆  Platine", g("platine", "on") == "on", "SUR LE BUREAU"); ligne_sw(c, "afficher", g("platine", "on") == "on", lambda v: (CV.regler("platine", "on" if v else "off"), rafr())); cs.append(fin_carte(c))
        c = carte(9, "󰁌  Position", None); c.pack_start(chips([(x, x) for x in CV.P_POS], g("platine_pos", "bas-droite"), lambda v: CV.regler("platine_pos", v)), False, False, 0); cs.append(fin_carte(c))
        c = carte(10, "󰩨  Taille", None); c.pack_start(chips([(x, x) for x in CV.P_TAILLES], g("platine_taille", "moyenne"), lambda v: CV.regler("platine_taille", v)), False, False, 0); cs.append(fin_carte(c))
        centre.pack_start(grille(cs, 260), False, False, 0)

    # ───── 🖥️ Terminal et 📝 Neovim ─────
    import BureauTerminal as TM

    def page_terminal():
        actu = TM.shader_actuel(); vrais = [x for x in TM.SHADERS if x[0] != "#"]
        nom = dict(vrais).get(actu, actu or "Désactiver")
        chiffres([("SHDR", len(vrais) - 4, "shaders Kitty\n+ 3 combinaisons"), ("FAM", sum(x[0] == "#" for x in TM.SHADERS), "familles"),
                  ("ACT", 0 if not actu else len(actu.split()), "shader(s) actif(s)"), ("FF", "↗", "éditeur Fastfetch")])
        etiq("🖥️ Shaders Kitty (Super+Alt+K) · s'applique tout de suite aux terminaux ouverts")
        c = carte(1, "  Shader du terminal", bool(actu), f"ACTUEL : {nom.upper()}")
        bloc = Gtk.Box(orientation=V, spacing=4); c.pack_start(bloc, False, False, 0)
        groupe = [("", "Désactiver")]
        def vider_groupe(titre=None):
            if groupe: bloc.pack_start(chips(list(groupe), actu, lambda v: (TM.choisir_shader(v), GLib.timeout_add(200, lambda: (montrer_rubrique("perso"), False)[1]))), False, False, 0)
            groupe.clear()
            if titre: bloc.pack_start(lbl(titre.upper(), "meta"), False, False, 0)
        for v, t in TM.SHADERS[1:]:
            if v == "#": vider_groupe(t)
            else: groupe.append((v, t))
        vider_groupe()
        centre.pack_start(fin_carte(c), False, False, 0)
        c = carte(2, "🦊  Fastfetch : éditeur de thème", None, "LOGO · POKÉMON · DÉTOURAGE")
        b_ = cls(Gtk.Button(label="↗ Ouvrir l'éditeur Fastfetch"), "chip"); b_.set_halign(Gtk.Align.START); b_.connect("clicked", lambda *_: lancer("pfastfetch")); c.pack_start(b_, False, False, 0)
        centre.pack_start(grille([fin_carte(c)], 280), False, False, 0)

    def page_neovim():
        rafr = lambda: GLib.timeout_add(250, lambda: (montrer_rubrique("perso"), False)[1])
        on = sum(TM.module(m) == "on" for m, _, _ in TM.MODULES); lual = TM.lualines()
        chiffres([("MOD", len(TM.MODULES), "modules"), ("anneau", round(100 * on / len(TM.MODULES)), f"modules allumés\n{on} sur {len(TM.MODULES)}"),
                  ("THM", len(TM.THEMES), "thèmes"), ("LUAL", len(lual), "thèmes Lualine")])
        etiq("📊 Dashboard (Super+Alt+N) · effet au prochain lancement de Neovim")
        cs = []
        c = carte(1, "📊  Accueil de Neovim", True, "8 STYLES")
        c.pack_start(chips([(x, x) for x in TM.STYLES_DASH], TM.lire("dashboard-choice", "snacks-default"), lambda v: TM.ecrire("dashboard-choice", v)), False, False, 0)
        ligne_sw(c, "Fichiers récents", TM.lire("dashboard-recent", "on") == "on", lambda v: TM.ecrire("dashboard-recent", "on" if v else "off"))
        ligne_sw(c, "Logo animé « milli »", TM.lire("dashboard-milli", "off") == "on", lambda v: (TM.ecrire("dashboard-milli", "on" if v else "off"), rafr()))
        cs.append(fin_carte(c))
        c = carte(2, "🎨  Thème de couleurs", None, f"ACTUEL : {TM.lire('colorscheme', 'default').upper()}")
        c.pack_start(chips([(x, x) for x in TM.THEMES], TM.lire("colorscheme", "default"), lambda v: TM.ecrire("colorscheme", v)), False, False, 0); cs.append(fin_carte(c))
        c = carte(3, "🏷️  Position des noms de fenêtre", None, "INCLINE")
        c.pack_start(chips(TM.POSITIONS, TM.lire("incline-pos", "top-right"), lambda v: TM.ecrire("incline-pos", v)), False, False, 0); cs.append(fin_carte(c))
        centre.pack_start(grille(cs, 280), False, False, 0)
        if TM.lire("dashboard-milli", "off") == "on":
            sp = TM.splashes(); c = carte(4, "✨  Animation « milli » (splash)", True, f"{len(sp) - 1} ANIMATIONS + RANDOM")
            c.pack_start(chips([(x, x) for x in sp], TM.lire("dashboard-splash", "random"), lambda v: TM.ecrire("dashboard-splash", v)), False, False, 0)
            centre.pack_start(fin_carte(c), False, False, 0)
        etiq(f"🎨 Barre Lualine · {len(lual)} thèmes")
        c = carte(5, "  Thème de la barre", None, f"ACTUEL : {TM.lire('lualine-theme', 'auto').upper()}")
        c.pack_start(chips([(x, x) for x in lual], TM.lire("lualine-theme", "auto"), lambda v: TM.ecrire("lualine-theme", v)), False, False, 0)
        centre.pack_start(fin_carte(c), False, False, 0)
        etiq(f"🧩 Modules (Super+Alt+M) · {on} allumés sur {len(TM.MODULES)} · effet au prochain lancement")
        ms = []
        for m, d, _df in TM.MODULES:
            b = cls(Gtk.Box(spacing=8), "chiffre"); col = Gtk.Box(orientation=V); b.pack_start(col, True, True, 0)
            col.pack_start(lbl(m, "cd"), False, False, 0); col.pack_start(lbl(d, "meta"), False, False, 0)
            b.pack_end(interrupteur(TM.module(m) == "on", lambda v, m=m: (TM.regler_module(m, v), rafr())), False, False, 0); ms.append(b)
        centre.pack_start(grille(ms, 200), False, False, 0)

    # ───── 🎬 Vidéo ─────
    sel = set(); ouvert = {"g": None}

    def pellicule():
        z = Gtk.DrawingArea(); z.set_size_request(-1, 26); dec = {"x": 0}
        def dessin(w, cr):
            W = w.get_allocated_width(); cr.set_source_rgb(0.04, 0.04, 0.05); cr.rectangle(0, 0, W, 26); cr.fill()
            cr.set_source_rgb(0.17, 0.17, 0.19); x = -dec["x"]
            while x < W: cr.rectangle(x, 6, 14, 14); cr.fill(); x += 30
        z.connect("draw", dessin)
        def avance():
            dec["x"] = (dec["x"] + 1) % 30; z.queue_draw(); return True
        if not S.get("anim"): S["anim"] = GLib.timeout_add(60, avance)
        else: GLib.timeout_add(60, lambda: (z.queue_draw(), z.get_mapped())[1])
        return z

    def montrer_video():
        C = clips(); groupes = []
        for c in C:
            if c[0] not in groupes: groupes.append(c[0])
        visite = [c for c in C if "Teaser" not in c[0]]
        centre.pack_start(pellicule(), False, False, 0)
        def ma_selection(*_):
            if sel: lancer_demo("Ma sélection", [c[4] for c in C if c[4] in sel]); Gtk.main_quit(); return
            ouvert["g"] = ouvert["g"] or groupes[0]; S["aide_sel"] = True; montrer_rubrique("video")
        acts = [(f"▶ Visite complète · {duree(sum(c[2] for c in visite))}", lambda *_: (lancer_demo("Visite complète", [c[4] for c in visite]), Gtk.main_quit()), "accent"),
                (f"☑ Lancer ma sélection ({len(sel)})" if sel else "☑ Ma sélection", ma_selection)]
        if demo_en_cours(): acts.append(("■ Arrêter la démo", lambda *_: (subprocess.run(["pkill", "-f", "demos/Demo.sh"]), montrer_rubrique("video")), "rouge"))
        entete(["Vidéo", "Démos"], "Studio", "vidéo", "REC · TRACK 01", f"{len(groupes)} groupes · {len(C)} clips · réglages d'enregistrement · créer", "gd:video", acts)
        nb_opt = sum(opt(k) == "oui" for k, *_ in OPTIONS)
        chiffres([("CLIPS", len(C), "clips de démo"), ("GRP", len(groupes), "groupes"), ("FMT", dict(FORMATS).get(format_actuel(), "Paysage"), "format"),
                  ("anneau", round(100 * nb_opt / len(OPTIONS)), f"enregistrement\n{nb_opt} options sur {len(OPTIONS)}")])
        etiq("Démos · chaque groupe est une image de la pellicule")
        cartes = []
        for i, g in enumerate(groupes, 1):
            cg = [c for c in C if c[0] == g]; nom = g.split("-", 1)[-1]
            b = cls(Gtk.Button(), "carte", "cadre"); bb = Gtk.Box(orientation=V, spacing=4); b.add(bb)
            vg = Gtk.DrawingArea(); vg.set_size_request(-1, 110); h_ = (i * 47) % 360
            ic_nom = ICONES_DEMOS.get(nom)
            def dv(w, cr, h_=h_, ic_nom=ic_nom):
                import colorsys; W, Hh = w.get_allocated_width(), w.get_allocated_height()
                r1, g1, b1 = colorsys.hls_to_rgb(h_ / 360, 0.2, 0.45); cr.set_source_rgb(r1, g1, b1); cr.rectangle(0, 0, W, Hh); cr.fill()
                ic_g = pix(ic_nom, int(W * 0.9), int(Hh * 0.9)) if ic_nom else None      # l'icône remplit la vignette
                if ic_g is not None:
                    Gdk.cairo_set_source_pixbuf(cr, ic_g, (W - ic_g.get_width()) / 2, (Hh - ic_g.get_height()) / 2); cr.paint()
                else:
                    cr.set_source_rgba(1, 1, 1, 0.8); cr.move_to(W / 2 - 7, Hh / 2 - 9); cr.line_to(W / 2 + 9, Hh / 2); cr.line_to(W / 2 - 7, Hh / 2 + 9); cr.close_path(); cr.fill()   # ▶ dessiné
            vg.connect("draw", dv); bb.pack_start(vg, False, False, 0)
            bb.pack_start(lbl(("★ " if g.startswith("1-") else "") + nom, "ct"), False, False, 0)
            bb.pack_start(lbl(f"{len(cg)} clip{'s' if len(cg) > 1 else ''} · {duree(sum(c[2] for c in cg))}", "meta"), False, False, 0)
            b.connect("clicked", lambda _b, g=g: (ouvert.update(g=None if ouvert["g"] == g else g), montrer_rubrique("video")))
            cartes.append(b)
        centre.pack_start(grille(cartes, 180), False, False, 0)
        if ouvert["g"]:
            cg = [c for c in C if c[0] == ouvert["g"]]
            boite = cls(Gtk.Box(orientation=V, spacing=4), "deplie"); centre.pack_start(boite, False, False, 0)
            h = Gtk.Box(spacing=8); boite.pack_start(h, False, False, 0)
            h.pack_start(lbl(ouvert["g"].split("-", 1)[-1], "ct"), False, False, 0)
            if S.pop("aide_sel", False):
                boite.pack_start(lbl("☑ Ma sélection : coche les clips que tu veux (dans un ou plusieurs groupes), puis reclique sur « ☑ Lancer ma sélection ».", "astuce", wrap=True), False, False, 0)
            bt = cls(Gtk.Button(label=f"▶ Tout le groupe · {duree(sum(c[2] for c in cg))}"), "petit", "accent")
            bt.connect("clicked", lambda *_: (lancer_demo(ouvert["g"].split("-", 1)[-1], [c[4] for c in cg]), Gtk.main_quit())); h.pack_end(bt, False, False, 0)
            for c in cg:
                l = Gtk.Box(spacing=8); boite.pack_start(l, False, False, 0)
                cb = Gtk.CheckButton(); cb.set_active(c[4] in sel); cb.set_tooltip_text("Cocher pour « Ma sélection »")
                cb.connect("toggled", lambda w, p=c[4]: (sel.add(p) if w.get_active() else sel.discard(p), montrer_rubrique("video")))
                l.pack_start(cb, False, False, 0)
                bc = cls(Gtk.Button(label=f"▶ {c[1]}"), "lien"); bc.set_relief(Gtk.ReliefStyle.NONE)
                bc.connect("clicked", lambda _b, c=c: (lancer_demo(c[1], [c[4]]), Gtk.main_quit())); l.pack_start(bc, False, False, 0)
                if c[3]: l.pack_start(lbl("◐ flouté", "flou"), False, False, 0)
                l.pack_end(lbl(duree(c[2]), "meta"), False, False, 0)
        etiq("Enregistrement")
        regl = []
        for i, (cle, titre, sous) in enumerate(OPTIONS, 1):
            c = carte(i, titre, opt(cle) == "oui", sous.upper() if sous else "")
            c.pack_start(interrupteur(opt(cle) == "oui", lambda v, k=cle: (set_opt(k, "oui" if v else "non"), GLib.timeout_add(200, lambda: (montrer_rubrique("video"), False)[1]))), False, False, 0)
            regl.append(fin_carte(c))
        c = carte(len(OPTIONS) + 1, "🎥 Mode présentation", presentation(), "INFOS PERSO CACHÉES PARTOUT")
        c.pack_start(interrupteur(presentation(), lambda v: subprocess.Popen([os.path.join(HERE, "Presentation.sh"), "on" if v else "off"], start_new_session=True)), False, False, 0); regl.append(fin_carte(c))
        c = carte(len(OPTIONS) + 2, "🎬 Format de la vidéo", True, "")
        def choisir_format(f):
            os.makedirs(os.path.dirname(FORMAT), exist_ok=True); open(FORMAT, "w").write(f + "\n"); GLib.timeout_add(200, lambda: (montrer_rubrique("video"), False)[1])
        c.pack_start(chips(FORMATS, format_actuel(), choisir_format), False, False, 0); regl.append(fin_carte(c))
        centre.pack_start(grille(regl, 240), False, False, 0)
        centre.pack_start(lbl("Pendant un enregistrement : Super+Alt+F = début / fin d'un passage flouté · Super+Alt+Échap = arrêter", "astuce", wrap=True), False, False, 0)
        etiq("Créer")
        ajouter_tuiles([("it", ic, n, det, "", cle, "") for ic, n, det, cle in CREER])
        centre.pack_start(pellicule(), False, False, 0)
        centre.show_all()

    # ───── autres rubriques, accueil, recherche ─────
    # ───── 🧭 Pages « en direct » : Outils, Apprendre, Agenda, Pro, Barres, Santé (données lues par BureauVivant.py)
    import BureauVivant as BV

    def carres(pct, n=10):
        """▰▰▰▱▱ à la couleur Cava (comme l'infobulle Claude)"""
        k = max(0, min(n, round((pct or 0) * n / 100)))
        l_ = lbl("", "jauge"); l_.set_markup(f"<span foreground='{ACC}'>{'▰' * k}</span><span foreground='#3a3d48'>{'▱' * (n - k)}</span>"); return l_

    def bouton(c, texte, rappel, *classes):
        b_ = cls(Gtk.Button(label=texte), "chip", *classes); b_.set_halign(Gtk.Align.START); b_.connect("clicked", lambda *_: rappel()); c.pack_start(b_, False, False, 0); return b_

    def ligne_txt(c, gauche, droite="", classe="cd"):
        l_ = Gtk.Box(spacing=8); g_ = lbl(gauche, classe, wrap=True); l_.pack_start(g_, True, True, 0)
        if droite: l_.pack_end(lbl(droite, "meta"), False, False, 0)
        c.pack_start(l_, False, False, 0); return l_

    def rafr_rub(rid, ms=400): GLib.timeout_add(ms, lambda: (montrer_rubrique(rid), False)[1])

    def documents(chemins, larg=120):
        """vignettes PORTRAIT avec la vraie 1re page des PDF ; clic = ouvrir"""
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_max_children_per_line(8); fb.set_min_children_per_line(2)
        fb.set_column_spacing(8); fb.set_row_spacing(8); images = {}
        for c in chemins:
            b = cls(Gtk.Button(), "vignette"); b.set_relief(Gtk.ReliefStyle.NONE); b.set_tooltip_text(c.replace(os.path.expanduser("~"), "~"))
            bx_ = Gtk.Box(orientation=V, spacing=4); b.add(bx_)
            im = Gtk.Image(); im.set_size_request(larg, int(larg * 1.414)); bx_.pack_start(im, False, False, 0)
            nm = lbl(os.path.splitext(os.path.basename(c))[0], "meta"); nm.set_ellipsize(3); nm.set_max_width_chars(14); bx_.pack_start(nm, False, False, 0)
            b.connect("clicked", lambda _b, c=c: subprocess.Popen(["xdg-open", c], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            fb.add(b); images[c] = im
        fini = {"v": False}; fb.connect("destroy", lambda *_: fini.update(v=True))
        def poser(c, m):
            if fini["v"] or not m: return False
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file(m); h_ = int(larg * pb.get_height() / max(pb.get_width(), 1))
                images[c].set_from_pixbuf(pb.scale_simple(larg, min(h_, int(larg * 1.5)), GdkPixbuf.InterpType.BILINEAR))
            except Exception: pass
            return False
        threading.Thread(target=lambda: [GLib.idle_add(poser, c, BV.mini_pdf(c)) for c in chemins if not fini["v"]], daemon=True).start()
        return fb

    def graphe_7j(bilan):
        """7 colonnes de petits carrés : réussies (Cava) sur ratées (gris), comme dans Révisions"""
        z = Gtk.DrawingArea(); z.set_size_request(-1, 92)
        r_, g_, b_ = (int(ACC[i:i + 2], 16) / 255 for i in (1, 3, 5)); jours = "lmmjvsd"
        def dessin(w, cr):
            import datetime as dt
            W, Hh = w.get_allocated_width(), w.get_allocated_height(); col = W / max(len(bilan), 1); mx = max([ok + ko for _, ok, ko in bilan] + [1])
            for i, (j, ok, ko) in enumerate(bilan):
                n_ok, n_ko = round(8 * ok / mx), round(8 * ko / mx); x = i * col + col / 2 - 4
                for k in range(8):
                    y = Hh - 18 - (k + 1) * 9
                    if k < n_ok: cr.set_source_rgb(r_, g_, b_)
                    elif k < n_ok + n_ko: cr.set_source_rgba(1, 1, 1, 0.42)
                    else: cr.set_source_rgba(1, 1, 1, 0.07)
                    cr.rectangle(x, y, 8, 8); cr.fill()
                cr.set_source_rgba(1, 1, 1, 0.55); cr.select_font_face("monospace", 0, 0); cr.set_font_size(9)
                tx = jours[dt.date.fromordinal(j).weekday()] + (f" {ok + ko}" if ok + ko else ""); e = cr.text_extents(tx); cr.move_to(x + 4 - e.width / 2, Hh - 4); cr.show_text(tx)
        z.connect("draw", dessin); return z

    def vivant(rid):
        if rid == "agenda":
            d = BV.agenda(); m = d["meteo"]
            chiffres([("RDV", len(d["rdv"]), "rendez-vous aujourd'hui"), ("TEMP", f"{m.get('maintenant', '–')}°", f"{m.get('ciel', 'météo')}"),
                      ("PLUIE", f"{m.get('pluie', 0)} %", "risque de pluie"), ("NOTES", len(d["notes"]), "notes épinglées")])
            etiq("En direct · aujourd'hui")
            cs = []
            c = carte(1, "📅  Aujourd'hui", bool(d["rdv"]), "CLIC = AGENDA DU MOIS")
            for h_, txt in d["rdv"][:6]: ligne_txt(c, txt, h_)
            if not d["rdv"]: ligne_txt(c, "Rien de prévu aujourd'hui.")
            bouton(c, "➕ Ajouter un rendez-vous", lambda: lancer("ajout")); bouton(c, "📆 Les 7 prochains jours", lambda: lancer("semaine")); cs.append(fin_carte(c))
            try: import Resume as RS; ic = RS.icone(m.get("code"))
            except Exception: ic = "☁️"
            c = carte(2, f"{ic}  Météo", None, f"MIN {m.get('min', '–')}° · MAX {m.get('max', '–')}°")
            g_ = lbl("", "gros"); g_.set_markup(f"<span size='xx-large'>{ic}</span>  {m.get('maintenant', '–')}°"); c.pack_start(g_, False, False, 0)
            ligne_txt(c, m.get("ciel", ""), f"pluie {m.get('pluie', 0)} %"); bouton(c, "☁️ Météo détaillée", lambda: lancer("meteo")); cs.append(fin_carte(c))
            c = carte(3, "📌  Notes épinglées", None, "CLIC = OUVRIR LA NOTE")
            for nom, chemin in d["notes"][:5]:
                b_ = cls(Gtk.Button(label="📝 " + nom), "lien"); b_.set_relief(Gtk.ReliefStyle.NONE); b_.set_halign(Gtk.Align.START)
                b_.connect("clicked", lambda _b, ch=chemin: subprocess.Popen(["xdg-open", ch], start_new_session=True)); c.pack_start(b_, False, False, 0)
            bouton(c, "⚡ Note rapide", lambda: lancer("noterapide")); cs.append(fin_carte(c))
            c = carte(4, "🔔  Résumé au démarrage", d["resume_auto"] != "off", "QUAND TU TE CONNECTES")
            c.pack_start(chips([("notif", "notification"), ("fenetre", "fenêtre"), ("off", "rien")], d["resume_auto"], lambda v: FD.set_conf("resume_auto", v)), False, False, 0); cs.append(fin_carte(c))
            centre.pack_start(grille(cs, 260), False, False, 0)
        elif rid == "apprendre":
            d = BV.apprendre()
            chiffres([("anneau", round(100 * min(d["fait"], d["cible"]) / max(d["cible"], 1)), f"objectif du jour\n{d['fait']} / {d['cible']} cartes"),
                      ("SÉRIE", f"{d['serie']} j", "jours d'affilée"), ("DUES", d["dues"], "cartes à revoir"), ("30 J", f"{d['reussite30']} %", "réussite sur 30 jours")])
            etiq("En direct · ta progression")
            cs = []
            c = carte(1, "🃏  Révisions · 7 derniers jours", d["dues"] > 0 or d["fait"] < d["cible"], "▪ COULEUR = RÉUSSIES · ▪ GRIS = RATÉES")
            c.pack_start(graphe_7j(d["bilan"]), False, False, 0); bouton(c, "▶ Réviser maintenant", lambda: lancer("revisions"), "on"); cs.append(fin_carte(c))
            c = carte(2, "📚  Mes paquets", None, f"{d['total']} CARTES · {d['nouvelles']} JAMAIS VUES")
            for nom, v in sorted(d["paquets"].items(), key=lambda x: -x[1].get("total", 0)):
                vues = v.get("total", 0) - v.get("nouvelles", 0); l_ = Gtk.Box(spacing=8); c.pack_start(l_, False, False, 0)
                l_.pack_start(lbl(nom, "cd"), True, True, 0); l_.pack_end(lbl(f"{v.get('dues', 0)} dues · {vues}/{v.get('total', 0)}", "meta"), False, False, 0)
                l_.pack_end(carres(100 * vues / max(v.get("total", 1), 1)), False, False, 0)
            cs.append(fin_carte(c))
            dv = d.get("devops")
            if dv:
                c = carte(3, f"🗺️  DevOps · étape {dv['n']} / {dv['sur']}", True, dv["mois"].upper())
                c.pack_start(carres(100 * (dv["n"] - 1) / max(dv["sur"], 1), 13), False, False, 0)
                ligne_txt(c, dv["titre"], "", "ct"); ligne_txt(c, dv["but"]); bouton(c, "🗺️ Ouvrir mon parcours", lambda: lancer("devops")); cs.append(fin_carte(c))
            centre.pack_start(grille(cs, 280), False, False, 0)
        elif rid == "pro":
            d = BV.pro()
            chiffres([("CAND", len(d["candid"]), "candidatures"), ("RELANCE", len(d["relances"]), "à relancer"), ("CV", len(d["cvs"]), "CV en PDF"), ("CERT", len(d["certifs"]), "certificats")])
            etiq("En direct · candidatures")
            c = carte(1, "🎯  Mes candidatures", bool(d["candid"]), "RELANCE CONSEILLÉE À J+7")
            if d["candid"]:
                c.pack_start(lbl(" · ".join(f"{k} : {v}" for k, v in d["statuts"].items()), "cd", wrap=True), False, False, 0)
                for x in d["relances"][:4]: ligne_txt(c, f"🔔 {x.get('organisme', '?')} · {x.get('poste', '')}", "à relancer")
            else: ligne_txt(c, "Aucune candidature enregistrée pour l'instant.")
            bouton(c, "➕ Ajouter une candidature", lambda: lancer("candidajout"), "on"); bouton(c, "🎯 Ouvrir le tableau", lambda: lancer("candid"))
            centre.pack_start(fin_carte(c), False, False, 0)
            etiq("Mes CV · la vraie 1re page · clic = ouvrir")
            if d["cvs"]: centre.pack_start(documents(d["cvs"]), False, False, 0)
            if d["cartes"]: etiq("Cartes de visite"); centre.pack_start(documents(d["cartes"], 150), False, False, 0)
            if d["certifs"]: etiq(f"Certificats · {len(d['certifs'])} PDF"); centre.pack_start(documents([x["chemin"] for x in d["certifs"]], 110), False, False, 0)
        elif rid == "outils":
            d = BV.outils(); po = d["pomo"]
            chiffres([("POMO", ("⏸ " if po.get("en_pause") else "") + BV.duree(d["pomo_reste"]) if po.get("actif") else "—", "pomodoro en cours" if po.get("actif") else "pas de pomodoro"),
                      ("🍅", d["tomates"], "tomates aujourd'hui"), ("IA", len(d["modeles"]), "modèles d'IA locaux"),
                      ("🔐", sum(o for _, o in d["coffres"]), f"coffre(s) ouvert(s) sur {len(d['coffres'])}")])
            etiq("En direct")
            cs = []
            c = carte(1, "🍅  Pomodoro", bool(po.get("actif")), (po.get("phase", "") or "").upper() or "25 MIN TRAVAIL · 5 MIN PAUSE")
            if po.get("actif"): ligne_txt(c, ("☕ Pause" if po.get("phase") != "travail" else "🍅 Travail") + (f" · {po.get('titre')}" if po.get("titre") else ""), BV.duree(d["pomo_reste"]))
            bouton(c, "🍅 Démarrer / gérer", lambda: lancer("pomodoro"), "on"); cs.append(fin_carte(c))
            c = carte(2, "🤖  IA locale", bool(d["modeles"]), "OLLAMA · SUR LE PROCESSEUR")
            for mo in d["modeles"][:5]: ligne_txt(c, mo)
            if not d["modeles"]: ligne_txt(c, "Ollama ne répond pas ou aucun modèle.")
            bouton(c, "🤖 Poser une question", lambda: lancer("ia")); cs.append(fin_carte(c))
            c = carte(3, "🔐  Coffres chiffrés", any(o for _, o in d["coffres"]), "GOCRYPTFS · SANS SUDO")
            for nom, o in d["coffres"]: ligne_txt(c, nom, "● ouvert" if o else "○ fermé")
            bouton(c, "🔐 Ouvrir / fermer", lambda: lancer("coffre")); cs.append(fin_carte(c))
            centre.pack_start(grille(cs, 260), False, False, 0)
        elif rid == "barres":
            d = BV.barres(); cl = d["claude"]
            chiffres([("BARRE", "Cyber" if d["cyber"] else "Normale", "barre affichée"), ("⏳", BV.duree(d["ecran"]), "temps d'écran aujourd'hui"),
                      ("anneau", int(cl.get("5h") or 0), "Claude\nsur 5 h"), ("🙈", d["masques"], "éléments masqués")])
            etiq("En direct")
            cs = []
            c = carte(1, "🛡️  Barre affichée", True, "SUPER+ALT+Y")
            c.pack_start(chips([("normale", "🧭 Normale"), ("cyber", "🛡️ Cyber")], "cyber" if d["cyber"] else "normale",
                               lambda v: (v == "cyber") != d["cyber"] and (subprocess.Popen([os.path.join(HERE, "CyberBar.sh")], start_new_session=True), rafr_rub("barres", 1500))), False, False, 0)
            bouton(c, "↻ Recharger la barre", lambda: lancer("refresh")); bouton(c, "🙈 Masquer / montrer des éléments", lambda: lancer("tiroir")); cs.append(fin_carte(c))
            c = carte(2, "⏳  Temps d'écran · aujourd'hui", None, f"TOTAL {BV.duree(d['ecran']).upper()}")
            mx = max([s for _, s in d["apps"][:6]] + [1])
            for a, s in d["apps"][:6]:
                l_ = Gtk.Box(spacing=8); c.pack_start(l_, False, False, 0); nm = lbl(a.split(".")[-1].replace("_", " "), "cd"); nm.set_ellipsize(3); nm.set_max_width_chars(16)
                l_.pack_start(nm, True, True, 0); l_.pack_end(lbl(BV.duree(s), "meta"), False, False, 0); l_.pack_end(carres(100 * s / mx, 8), False, False, 0)
            bouton(c, "⏳ Détail de la semaine", lambda: lancer("ecran")); cs.append(fin_carte(c))
            c = carte(3, "✳  Consommation Claude", None, f"REMISE À ZÉRO {str(cl.get('reset', '')).upper()}")
            for k, nom in (("5h", "sur 5 heures"), ("7j", "sur 7 jours")):
                l_ = Gtk.Box(spacing=8); c.pack_start(l_, False, False, 0); l_.pack_start(lbl(nom, "cd"), True, True, 0)
                l_.pack_end(lbl(f"{int(cl.get(k) or 0)} %", "meta"), False, False, 0); l_.pack_end(carres(cl.get(k)), False, False, 0)
            bouton(c, "✳ Détail", lambda: lancer("usage")); cs.append(fin_carte(c))
            dc = d["dictee"]
            c = carte(4, "🎙️  Dictée vocale", d["dictee_on"], f"LANGUE {str(dc.get('langue', 'fr')).upper()} · MODÈLE {str(dc.get('modele', '')).upper()}")
            bouton(c, "🎙️ Lancer / arrêter", lambda: (lancer("dictee"), rafr_rub("barres", 1200)), "on"); cs.append(fin_carte(c))
            centre.pack_start(grille(cs, 260), False, False, 0)
        elif rid == "sante":
            d = BV.sante()
            ch = [("anneau", d["score"], f"santé du système {d['humeur']}"), ("MAJ", d["maj"], "mises à jour")]
            ch += [(b, f"{v} %", "batterie " + ("interne" if b == "BAT0" else "amovible")) for b, v in d["bats"]]
            chiffres(ch[:4])
            etiq("En direct")
            cs = []
            c = carte(1, f"{d['humeur']}  État de santé", d["score"] >= 80, "SICACHECK · JOURNAL · VENTILO")
            c.pack_start(carres(d["score"]), False, False, 0); bouton(c, "🩺 Ouvrir le bilan complet", lambda: lancer("sante"), "on"); cs.append(fin_carte(c))
            c = carte(2, "🔄  Mises à jour", d["maj"] > 0, "APT + FLATPAK")
            ligne_txt(c, f"{d['maj']} en attente" if d["maj"] else "Tout est à jour."); bouton(c, "🔄 Voir / installer", lambda: lancer("maj")); cs.append(fin_carte(c))
            c = carte(3, "🔋  Batteries", None, "INTERNE · AMOVIBLE")
            for b, v in d["bats"]:
                l_ = Gtk.Box(spacing=8); c.pack_start(l_, False, False, 0); l_.pack_start(lbl("interne" if b == "BAT0" else "amovible", "cd"), True, True, 0)
                l_.pack_end(lbl(f"{v} %", "meta"), False, False, 0); l_.pack_end(carres(v), False, False, 0)
            if d["bat_txt"]: ligne_txt(c, d["bat_txt"].split("·", 1)[-1].strip())
            bouton(c, "🔋 Usure, cycles, temps restant", lambda: lancer("batteries")); cs.append(fin_carte(c))
            c = carte(4, "☑️  Se souvenir de la session", d["session"], "ROUVRE TES APPLIS À LA CONNEXION")
            ligne_sw(c, "activer", d["session"], lambda v: (v != d["session"]) and (subprocess.run(["python3", os.path.join(HERE, "Session.py"), "bascule"], capture_output=True), rafr_rub("sante")))
            cs.append(fin_carte(c))
            centre.pack_start(grille(cs, 260), False, False, 0)
        else: return False
        return True

    def montrer_rubrique(rid):
        vider(); decor(rid); r = next(x for x in RUBRIQUES if x[0] == rid)
        if rid == "accueil": return montrer_accueil()
        if rid == "video": return montrer_video()
        if rid == "perso": return montrer_perso()
        items, aide = items_visibles(rid)
        nb = sum(1 for it in items if it[0] == "it")
        mots = r[2].split(" ", 1)
        entete([r[2]], mots[0], mots[1] if len(mots) > 1 else "", r[3] or f"{nb} OUTILS", "", aide)
        if rid in ("agenda", "apprendre", "pro", "outils", "barres", "sante"):
            try: vivant(rid)
            except Exception as e_: centre.pack_start(lbl(f"⚠️ données en direct indisponibles : {e_}", "astuce", wrap=True), False, False, 0)
        bloc, titre_bloc = [], None
        for it in items + [("cat", None)]:
            if it[0] == "cat":
                if bloc: etiq(titre_bloc or "outils"); ajouter_tuiles(bloc); bloc = []
                titre_bloc = it[1].split(" ", 1)[-1] if it[1] and re.match(r"^\W", it[1]) else it[1]
            else: bloc.append(it)
        centre.show_all()

    def tous_items():
        vus, out = set(), []
        for r in RUBRIQUES:
            if r[0] == "accueil": continue
            for it in items_visibles(r[0])[0]:
                if it[0] == "it" and it[5] not in vus: vus.add(it[5]); out.append((it, f"{r[1]} {r[2]}"))
        return out

    def montrer_accueil():
        entete(["Accueil"], "Bon retour,", "Sica", "STATUS · ACTIF", "Tape pour chercher, ou choisis une rubrique à gauche.")
        ch = []
        try: ch.append(("anneau", int(open(os.path.expanduser("~/.cache/sante/score")).read().split()[0]), "santé du\nsystème"))
        except Exception: pass
        for bt in ("BAT0", "BAT1"):
            try: ch.append((bt, open(f"/sys/class/power_supply/{bt}/capacity").read().strip() + " %", "batterie"))
            except OSError: pass
        n = 0
        for f in ("apt", "flatpak"):
            try: n += sum(1 for l in open(os.path.expanduser(f"~/.cache/mises-a-jour/{f}")) if l.strip())
            except OSError: pass
        ch.append(("MAJ", n, "mises à jour" if n else "tout est à jour"))
        chiffres(ch[:4])
        tous = {it[5]: (it, ou) for it, ou in tous_items()}
        for it in items_visibles("accueil")[0]:
            if it[0] == "it" and it[5] not in tous: tous[it[5]] = (it, "🏠 Accueil")
        u = usage(); cles = [c for c, _ in sorted(u.items(), key=lambda x: -x[1]) if c in tous][:8]
        for c in PAR_DEFAUT:
            if len(cles) >= 8: break
            if c in tous and c not in cles: cles.append(c)
        etiq("⭐ Souvent utilisés" + ("" if u else " · se remplit selon ce que tu ouvres"))
        ajouter_tuiles([tous[c][0] for c in cles], {c: tous[c][1] for c in cles})
        # 🌤️ météo (27/11, maquette « Premium & immersif ») : dernière météo gardée, clic = la fenêtre complète
        try:
            import meteo_dessin, Meteo
            bm = meteo_dessin.bloc_accueil(Gtk, lambda: subprocess.Popen([sys.executable, os.path.join(HERE, "MeteoPoste.py")], start_new_session=True,
                                                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            if bm: etiq("🌤️ Météo · " + Meteo.lieu()[0]); centre.pack_start(bm, False, False, 0)
        except Exception: pass
        etiq("❓ Aide")
        ajouter_tuiles([tous[c][0] for c in ("guide", "aide", "droits") if c in tous], numeros=False)
        centre.show_all()

    def montrer_recherche(t):
        vider(); decor("recherche"); mots = simple(t).split()
        res = [(it, ou) for it, ou in tous_items() + [(it, "🏠 Accueil") for it in items_visibles("accueil")[0] if it[0] == "it"]
               if all(m in simple(f"{it[2]} {it[3]} {it[6]} {ou}") for m in mots)]
        vus = set(); res = [x for x in res if not (x[0][5] in vus or vus.add(x[0][5]))]
        entete(["Recherche"], "« " + t + " »", "", f"{len(res)} RÉSULTAT(S)", "Entrée = ouvrir le 1er" if res else "Rien trouvé : essaie un autre mot.")
        S["premiere"] = None
        if res: ajouter_tuiles([x[0] for x in res], {x[0][5]: x[1] for x in res})
        centre.show_all()

    def choisir(rid):
        S["rub"] = rid; q.set_text("")
        for k, b in boutons_rub.items(): (b.get_style_context().add_class if k == rid else b.get_style_context().remove_class)("on")
        montrer_rubrique(rid)

    for i, (rid, ic, nom, rk) in enumerate(RUBRIQUES):
        b = cls(Gtk.Button(label=ic), "rail"); b.set_tooltip_text(nom + (f" · {rk}" if rk else ""))
        b.connect("clicked", lambda _b, r=rid: choisir(r)); rail.pack_start(b, False, False, 0); boutons_rub[rid] = b
        if i == 0: rail.pack_start(Gtk.Separator(), False, False, 4)

    def tape(*_):
        t = q.get_text().strip()
        if t:
            for b in boutons_rub.values(): b.get_style_context().remove_class("on")
            montrer_recherche(t)
        else: choisir(S["rub"])
    q.connect("changed", tape)
    q.connect("activate", lambda *_: S["premiere"] and S["premiere"].clicked())

    def touche(_w, e):
        if e.keyval == Gdk.KEY_Escape:
            if q.get_text(): q.set_text(""); return True
            Gtk.main_quit(); return True
        if not q.has_focus() and e.string and e.string.isprintable() and not (e.state & Gdk.ModifierType.CONTROL_MASK):
            q.grab_focus(); q.set_text(q.get_text() + e.string); q.set_position(-1); return True   # taper n'importe où = chercher
        return False
    win.connect("key-press-event", touche)
    win.connect("destroy", Gtk.main_quit)
    choisir(debut)
    win.show_all(); q.grab_focus()
    if os.environ.get("BUREAU_DEFILER"):          # test des captures : descend de N écrans (sans clavier)
        GLib.timeout_add(1500, lambda: (sc.get_vadjustment().set_value(sc.get_vadjustment().get_page_size() * float(os.environ["BUREAU_DEFILER"])), False)[1])
    Gtk.main()


if __name__ == "__main__":
    main()
