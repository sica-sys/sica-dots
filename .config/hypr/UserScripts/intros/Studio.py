#!/usr/bin/env python3
"""🎛️ Studio d'intros SICA : une fenêtre pour fabriquer tes intros vidéo sans coder.
  Studio.py                  → le Studio (modèle, fond, éléments, couleurs, formats, son, aperçu, générer)
  Studio.py titres           → ouvre directement l'onglet « Titres des démos » (textes et styles des titres des démos vidéo)
  Studio.py generer MODELE   → génère ce modèle avec tes réglages (fenêtre de progression, puis ouvre la vidéo)
  Studio.py generer --scene FICHIER.json"""
import os, sys, json, subprocess, threading, time, signal, copy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import moteur, modeles

MOTEUR = os.path.join(HERE, "moteur.py")
CACHE = os.path.expanduser("~/.cache/intros-sica")

CSS = b"""
window { background-color: rgba(18, 20, 32, 0.96); color: #e8e6f0; }
label { color: #e8e6f0; }
.titre { font-weight: 800; font-size: 15px; color: #c678dd; }
.sect { color: #9a94b8; font-size: 11px; font-weight: bold; letter-spacing: 1px; }
.muted { color: #9a94b8; font-size: 12px; }
.carte { background-color: alpha(white, 0.05); border-radius: 10px; border: 1px solid alpha(#4f9cf9, 0.3); }
.apercu { background-color: #05060a; border-radius: 8px; border: 1px solid alpha(#4f9cf9, 0.3); }
button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 5px 12px; }
button:hover { background-color: alpha(#4f9cf9, 0.22); }
button.go { background-color: #c678dd; color: #11111b; font-weight: bold; border-color: #c678dd; }
button.danger { border-color: alpha(#ff8aa0, 0.6); color: #ff8aa0; }
entry, spinbutton, textview, combobox button { background-image: none; background-color: #080a12; color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.35); border-radius: 6px; }
textview text { background-color: #080a12; color: #e8e6f0; }
list, row { background-color: transparent; }
row { border-radius: 6px; padding: 2px 4px; }
row:selected { background-color: alpha(#4f9cf9, 0.3); }
progressbar trough { background-color: alpha(white, 0.12); min-height: 12px; border-radius: 6px; }
progressbar progress { background-color: #c678dd; min-height: 12px; border-radius: 6px; }
progressbar.fini progress { background-color: #9ece6a; }
"""


def deja_ouvert():
    """vrai si un AUTRE Studio tourne déjà (sans compter ce processus ni le shell qui l'a lancé)"""
    moi = {os.getpid(), os.getppid()}
    r = subprocess.run(["pgrep", "-f", r"python3?\s.*Studio\.py\s*$"], capture_output=True, text=True)
    return any(int(p) not in moi for p in r.stdout.split())


def gtk():
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    try: gi.require_version("GdkPixbuf", "2.0")
    except Exception: pass
    return Gtk, Gdk, GLib


def style(Gtk, Gdk):
    p = Gtk.CssProvider()
    try: p.load_from_data(__import__("CouleurCava").teinter(CSS))
    except Exception: p.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)


def secondes_txt(s):
    s = int(max(0, s)); return f"{s // 60} min {s % 60:02d} s" if s >= 60 else f"{s} s"


def lancer_generation(chemin_scene, surprogres, surfin):
    """Lance moteur.py generer dans un fil ; surprogres(fraction, texte) et surfin(liste_fichiers, ok) sont appelés depuis ce fil."""
    proc = subprocess.Popen([sys.executable, MOTEUR, "generer", "--scene", chemin_scene], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, start_new_session=True)
    def lire():
        fichiers = []; tot = 1
        for l in proc.stdout:
            l = l.strip()
            if l.startswith("P "):
                try:
                    _, k, tot, i, n, reste = l.split(); k, tot, i, n = int(k), int(tot), int(i), int(n)
                    fm = (k - 1 + i / n) / tot; nom = "" if tot == 1 else f"vidéo {k}/{tot} · "
                    surprogres(fm, f"{nom}image {i}/{n} · reste environ {secondes_txt(float(reste) + (tot - k) * float(reste) * 1.0)}")
                except Exception: pass
            elif l.startswith("FIN "): fichiers.append(l[4:])
        proc.wait(); surfin(fichiers, proc.returncode == 0 and bool(fichiers))
    threading.Thread(target=lire, daemon=True).start()
    return proc


def ouvrir_video(chemin):
    for cmd in (["mpv", "--loop=inf", chemin], ["xdg-open", chemin]):
        try: subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return
        except Exception: continue


# ───────────── fenêtre de progression (menu Rofi → modèle) ─────────────
def progression(args):
    Gtk, Gdk, GLib = gtk(); GLib.set_prgname("intros-progression"); style(Gtk, Gdk)
    if "--scene" in args: chemin = args[args.index("--scene") + 1]
    else:
        nom = args[0] if args else "glitch"; sc = moteur.scene_depuis_modele(nom); os.makedirs(CACHE, exist_ok=True)
        chemin = os.path.join(CACHE, f"scene-{nom}.json"); moteur.ecrire_json(chemin, sc)
    sc = moteur.lire_json(chemin, {}) or {}
    win = Gtk.Window(title="Intro vidéo"); win.set_default_size(560, 220); win.connect("destroy", Gtk.main_quit)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); box.set_border_width(20); win.add(box)
    t = Gtk.Label(label="🎞️  Je dessine ton intro…", xalign=0); t.get_style_context().add_class("titre"); box.pack_start(t, False, False, 0)
    info = Gtk.Label(label="", xalign=0); info.get_style_context().add_class("muted"); info.set_line_wrap(True); box.pack_start(info, False, False, 0)
    barre = Gtk.ProgressBar(); box.pack_start(barre, False, False, 0)
    bt = Gtk.Box(spacing=8); box.pack_end(bt, False, False, 0)
    bann = Gtk.Button(label="Annuler"); bouv = Gtk.Button(label="▶  Ouvrir la vidéo"); bdos = Gtk.Button(label="📂  Dossier")
    bt.pack_start(bann, False, False, 0); bt.pack_end(bouv, False, False, 0); bt.pack_end(bdos, False, False, 0)
    etat = {"fichiers": [], "proc": None}; bouv.set_sensitive(False); bdos.set_sensitive(False)

    def prog(f, txt): GLib.idle_add(lambda: (barre.set_fraction(min(1.0, f)), info.set_text(txt), False)[-1])
    def fin(fichiers, ok):
        def ui():
            etat["fichiers"] = fichiers; barre.set_fraction(1.0 if ok else barre.get_fraction()); bann.set_sensitive(False)
            if ok:
                barre.get_style_context().add_class("fini"); t.set_text("✅  Intro terminée"); info.set_text("\n".join(os.path.basename(f) for f in fichiers))
                bouv.set_sensitive(True); bdos.set_sensitive(True)
                try: subprocess.Popen(["notify-send", "🎞️ Intro prête", os.path.basename(fichiers[0])])
                except Exception: pass
            else: t.set_text("❌  Échec ou annulé"); info.set_text("Rien n'a été abîmé. Réessaie depuis le Studio pour voir le détail.")
            return False
        GLib.idle_add(ui)
    def annuler(*_):
        p = etat["proc"]
        if p and p.poll() is None:
            try: os.killpg(p.pid, signal.SIGTERM)
            except Exception: pass
    bann.connect("clicked", annuler)
    bouv.connect("clicked", lambda *_: etat["fichiers"] and ouvrir_video(etat["fichiers"][0]))
    bdos.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", moteur.dossier_sortie()], start_new_session=True))
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    win.show_all(); etat["proc"] = lancer_generation(chemin, prog, fin); Gtk.main()
    annuler()


# ───────────── le Studio ─────────────
TYPES_NOM = {"texte": "Texte", "terminal": "Terminal", "image": "Image", "forme": "Forme", "radar": "Radar", "cadenas": "Cadenas", "bandeau": "Bandeau", "ondes": "Ondes sonores", "carte": "Carte du monde"}
FONDS = [("etoiles", "Étoiles"), ("matrix", "Pluie Matrix"), ("grille", "Grille synthwave"), ("degrade", "Dégradé"), ("uni", "Couleur unie"),
         ("image", "Ma photo…"), ("video", "Ma vidéo…")]
EFFETS_NOM = {"neon": "Néon", "scanlines": "Scanlines", "glitch": "Glitch RGB", "bruit": "Bruit de télé", "vignette": "Vignette", "vhs": "Effet VHS"}
SONS_NOM = {"aucun": "Aucun", "clavier": "Clavier", "bip": "Bips", "nappe": "Nappe grave", "fichier": "Mon fichier…"}
FORMATS_NOM = [("deux", "Les deux (PC + mobile)"), ("pc", "PC · 16:9"), ("mobile", "Mobile · 9:16"), ("carre", "Carré · 1:1")]
ANIMS_NOM = {"fondu": "Fondu", "machine": "Machine à écrire", "glitch": "Glitch", "neon": "Néon qui clignote", "zoom": "Zoom", "glisse": "Glisse", "aucune": "Aucune"}


def decrire(e):
    ty = e.get("type", "texte")
    if ty == "texte": nom = ("Texte ASCII : " if e.get("style") == "ascii" else "Texte : ") + str(e.get("texte", ""))[:26]
    elif ty == "terminal": nom = "Terminal : " + (str((e.get("lignes") or [""])[0])[:26] or "…")
    elif ty == "image": nom = "Image : " + os.path.basename(e.get("chemin", "?"))[:24]
    elif ty == "forme": nom = "Forme : " + e.get("forme", "cadre")
    elif ty == "cadenas": nom = "Cadenas qui s'ouvre"
    elif ty == "bandeau": nom = "Bandeau : " + str(e.get("texte", ""))[:24]
    elif ty == "ondes": nom = "Ondes : " + str(e.get("texte", ""))[:24]
    elif ty == "carte": nom = "Carte du monde (attaques)"
    else: nom = "Radar"
    return nom


def studio(onglet="intro"):
    Gtk, Gdk, GLib = gtk(); GLib.set_prgname("intros-sica"); style(Gtk, Gdk)
    os.makedirs(CACHE, exist_ok=True); os.makedirs(moteur.SCENES, exist_ok=True)
    sc = moteur.lire_json(moteur.SCENE_COURANTE, None)
    sc = moteur.normaliser(sc) if sc and sc.get("elements") is not None else moteur.scene_depuis_modele("glitch", False)
    E = {"sc": sc, "sel": -1, "bloque": False, "modifie": False, "proc": None, "fichiers": []}
    H, V = Gtk.Orientation.HORIZONTAL, Gtk.Orientation.VERTICAL

    def cls(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w
    def lab(t, *n, wrap=False):
        l = cls(Gtk.Label(label=t, xalign=0), *n); l.set_line_wrap(wrap); return l
    def combo(items):
        c = Gtk.ComboBoxText()
        for t in items: c.append_text(t)
        return c
    def spin(lo, hi, pas, dec=1, val=0):
        s = Gtk.SpinButton.new_with_range(lo, hi, pas); s.set_digits(dec); s.set_value(val); return s
    def msg(texte, titre="Studio d'intros"):
        d = Gtk.MessageDialog(transient_for=win, modal=True, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.OK, text=titre)
        d.format_secondary_text(texte); d.run(); d.destroy()
    def oui_non(texte):
        d = Gtk.MessageDialog(transient_for=win, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO, text=texte)
        r = d.run(); d.destroy(); return r == Gtk.ResponseType.YES
    def choisir_fichier(titre, motifs):
        d = Gtk.FileChooserDialog(title=titre, parent=win, action=Gtk.FileChooserAction.OPEN)
        d.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Choisir", Gtk.ResponseType.OK)
        f = Gtk.FileFilter(); f.set_name(titre)
        for m in motifs: f.add_pattern(m); f.add_pattern(m.upper())
        d.add_filter(f); r = d.run(); p = d.get_filename() if r == Gtk.ResponseType.OK else None; d.destroy(); return p
    def pipette(rappel):
        def tache():
            try:
                time.sleep(.3); out = subprocess.run(["hyprpicker", "-f", "hex"], capture_output=True, text=True, timeout=60).stdout
                import re; m = re.findall(r"#[0-9a-fA-F]{6}", out)
                if m: GLib.idle_add(lambda: (rappel(m[-1]), False)[-1])
            except Exception: GLib.idle_add(lambda: (statut.set_text("La pipette (hyprpicker) n'a pas répondu."), False)[-1])
        threading.Thread(target=tache, daemon=True).start()

    win = Gtk.Window(title="Studio d'intros"); win.set_default_size(1280, 860)
    vis = win.get_screen().get_rgba_visual()
    if vis: win.set_visual(vis)
    win.connect("destroy", lambda *_: (sauver(), Gtk.main_quit()))
    racine = Gtk.Box(orientation=V, spacing=0); win.add(racine)

    # ----- barre du haut : ❓ en premier -----
    haut = Gtk.Box(spacing=12); haut.set_border_width(10); racine.pack_start(haut, False, False, 0)
    baide = Gtk.Button(label="❓  Comment ça marche ?"); cls(baide, "go"); haut.pack_start(baide, False, False, 0)
    haut.pack_start(lab("🎞️  Studio d'intros", "titre"), False, False, 0)
    haut.pack_end(lab("", "muted"), False, False, 0)
    sw_cava = Gtk.Switch(); lab_cava = lab("", "muted")
    haut.pack_end(lab_cava, False, False, 0); haut.pack_end(sw_cava, False, False, 0); haut.pack_end(lab("Suivre la couleur Cava"), False, False, 0)
    baide.connect("clicked", lambda *_: msg(moteur.AIDE, "❓  Comment ça marche ?"))

    # ----- 2 onglets : l'intro (tout ce qui suit) et les titres des démos (TitresDemos.py) -----
    pile = Gtk.Stack(); pile.set_transition_type(Gtk.StackTransitionType.CROSSFADE); racine.pack_start(pile, True, True, 0)
    corps = Gtk.Box(spacing=0); pile.add_titled(corps, "intro", "🎞️  Intro")
    try:
        import TitresDemos; pile.add_titled(TitresDemos.page(), "titres", "🎬  Titres des démos")
    except Exception as ex:
        pile.add_titled(lab(f"Titres des démos indisponibles : {ex}", "muted", wrap=True), "titres", "🎬  Titres des démos")
    choix_onglet = Gtk.StackSwitcher(); choix_onglet.set_stack(pile); haut.pack_start(choix_onglet, False, False, 12)

    # ----- colonne 1 : la scène -----
    c1 = Gtk.Box(orientation=V, spacing=12); c1.set_border_width(14); c1.set_size_request(300, -1)
    sw1 = Gtk.ScrolledWindow(); sw1.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sw1.set_size_request(330, -1); sw1.add(c1); corps.pack_start(sw1, False, False, 0)
    c1.pack_start(lab("MODÈLE DE DÉPART", "sect"), False, False, 0)
    cb_modele = combo([f"{modeles.MODELES[n]['emoji']}  {modeles.MODELES[n]['nom']}" for n in modeles.ORDRE]); c1.pack_start(cb_modele, False, False, 0)
    b_scenes = Gtk.Button(label="📂  Mes scènes enregistrées…"); c1.pack_start(b_scenes, False, False, 0)
    c1.pack_start(lab("FOND", "sect"), False, False, 0)
    cb_fond = combo([n for _, n in FONDS]); c1.pack_start(cb_fond, False, False, 0)
    lab_fond = lab("", "muted", wrap=True); c1.pack_start(lab_fond, False, False, 0)
    c1.pack_start(lab("ENCHAÎNER DES MODÈLES", "sect"), False, False, 0)
    c1.pack_start(lab("Un autre modèle (avec son fond) pendant un moment de la vidéo, puis retour à la suite.", "muted", wrap=True), False, False, 0)
    cb_ins = combo([f"{modeles.MODELES[n]['emoji']}  {modeles.MODELES[n]['nom']}" for n in modeles.ORDRE if n != "vide"]); c1.pack_start(cb_ins, False, False, 0)
    li = Gtk.Box(spacing=6); li.pack_start(lab("de", "muted"), False, False, 0); sp_i0 = spin(0, 40, .5, 1, 0); li.pack_start(sp_i0, True, True, 0)
    li.pack_start(lab("à", "muted"), False, False, 0); sp_i1 = spin(0.5, 40, .5, 1, 5); li.pack_start(sp_i1, True, True, 0); li.pack_start(lab("s", "muted"), False, False, 0)
    c1.pack_start(li, False, False, 0)
    b_ins = Gtk.Button(label="➕  Mettre ce modèle sur ce créneau"); c1.pack_start(b_ins, False, False, 0)
    lab_enc = lab("", "muted", wrap=True); c1.pack_start(lab_enc, False, False, 0)
    b_enc0 = Gtk.Button(label="🗑  Enlever les enchaînements (fonds)"); c1.pack_start(b_enc0, False, False, 0)
    c1.pack_start(lab("OÙ TU LE POSTES", "sect"), False, False, 0)
    radios = {}; prem = None
    for cle, nom in FORMATS_NOM:
        r = Gtk.RadioButton.new_with_label_from_widget(prem, nom); prem = prem or r; radios[cle] = r; c1.pack_start(r, False, False, 0)
    c1.pack_start(lab("DURÉE", "sect"), False, False, 0)
    sp_duree = spin(6, 30, .5, 1, 12); c1.pack_start(sp_duree, False, False, 0)
    c1.pack_start(lab("EFFETS SUR TOUTE LA SCÈNE", "sect"), False, False, 0)
    cks = {}
    gfx = Gtk.FlowBox(); gfx.set_max_children_per_line(2); gfx.set_selection_mode(Gtk.SelectionMode.NONE); c1.pack_start(gfx, False, False, 0)
    for k in moteur.EFFETS:
        c = Gtk.CheckButton(label=EFFETS_NOM[k]); cks[k] = c; gfx.add(c)
    c1.pack_start(lab("SON", "sect"), False, False, 0)
    cb_son = combo([SONS_NOM[k] for k in moteur.SONS]); c1.pack_start(cb_son, False, False, 0)
    lab_son = lab("", "muted", wrap=True); c1.pack_start(lab_son, False, False, 0)
    c1.pack_start(lab("BRUITAGES EN PLUS (se cumulent)", "sect"), False, False, 0)
    cks_plus = {}
    for k, nom in moteur.SONS_PLUS.items():
        c = Gtk.CheckButton(label=nom); cks_plus[k] = c; c1.pack_start(c, False, False, 0)
    c1.pack_start(lab("PALETTE (quand Cava est désactivé)", "sect"), False, False, 0)
    pal_noms = list(moteur.PALETTES.keys()) + ["perso"]
    cb_pal = combo([n if n != "perso" else "perso (pipette)" for n in pal_noms]); c1.pack_start(cb_pal, False, False, 0)
    bpip = Gtk.Box(spacing=6); b_p1 = Gtk.Button(label="Pipette 1"); b_p2 = Gtk.Button(label="Pipette 2"); bpip.pack_start(b_p1, True, True, 0); bpip.pack_start(b_p2, True, True, 0)
    c1.pack_start(bpip, False, False, 0)
    lab_stops = Gtk.Label(xalign=0); lab_stops.set_use_markup(True); c1.pack_start(lab_stops, False, False, 0)

    # ----- colonne 2 : les éléments -----
    c2 = Gtk.Box(orientation=V, spacing=10); c2.set_border_width(14); c2.set_size_request(410, -1); corps.pack_start(c2, False, False, 0)
    ligne = Gtk.Box(spacing=8); c2.pack_start(ligne, False, False, 0)
    ligne.pack_start(lab("ÉLÉMENTS DE LA SCÈNE", "sect"), True, True, 0)
    mb = Gtk.MenuButton(label="+ Ajouter ▾"); ligne.pack_end(mb, False, False, 0)
    menu_add = Gtk.Menu()
    for cle, nom in (("texte", "Texte"), ("ascii", "Texte ASCII"), ("terminal", "Terminal (lignes tapées)"), ("image", "Image / photo"), ("forme", "Forme"), ("radar", "Radar")):
        mi = Gtk.MenuItem(label=nom); mi.connect("activate", lambda _w, c=cle: ajouter(c)); menu_add.append(mi)
    menu_add.show_all(); mb.set_popup(menu_add)
    sw = Gtk.ScrolledWindow(); sw.set_min_content_height(170); sw.set_max_content_height(170); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    lb = Gtk.ListBox(); sw.add(lb); c2.pack_start(sw, False, False, 0)
    carte = cls(Gtk.Box(orientation=V, spacing=8), "carte"); carte.set_border_width(12); c2.pack_start(carte, False, False, 0)
    titre_ed = lab("Réglages de l'élément", "muted"); carte.pack_start(titre_ed, False, False, 0)
    grille = Gtk.Grid(column_spacing=10, row_spacing=6); carte.pack_start(grille, False, False, 0)
    champs = {}     # cle → (ligne_widgets, types)
    rang = [0]
    def champ(cle, libelle, w, types):
        l = lab(libelle, "muted"); grille.attach(l, 0, rang[0], 1, 1); grille.attach(w, 1, rang[0], 1, 1); w.set_hexpand(True)
        champs[cle] = (l, w, types); rang[0] += 1
    e_texte = Gtk.Entry(); champ("texte", "Texte (nom)", e_texte, {"texte", "bandeau", "ondes"})
    tv = Gtk.TextView(); tv.set_wrap_mode(Gtk.WrapMode.NONE); tv.set_left_margin(6); tv.set_top_margin(4)
    sw_tv = Gtk.ScrolledWindow(); sw_tv.set_min_content_height(86); sw_tv.add(tv); champ("lignes", "Lignes (une par ligne)", sw_tv, {"terminal"})
    cb_style = combo(["Normal", "ASCII"]); champ("style", "Style du texte", cb_style, {"texte"})
    sp_debut = spin(0, 40, .1, 1); sp_fin = spin(0, 40, .1, 1)
    bt_temps = Gtk.Box(spacing=6); bt_temps.pack_start(sp_debut, True, True, 0); bt_temps.pack_start(lab("→", "muted"), False, False, 0); bt_temps.pack_start(sp_fin, True, True, 0)
    champ("temps", "Arrive → part (s)", bt_temps, {"texte", "terminal", "image", "forme", "radar", "cadenas", "bandeau", "ondes", "carte"})
    cb_anim = combo([ANIMS_NOM[a] for a in moteur.ANIMS]); champ("anim", "Animation", cb_anim, {"texte", "image", "forme"})
    cb_pos = combo(list(moteur.POSITIONS.keys()) + ["personnalisée"]); champ("pos", "Position", cb_pos, {"texte", "terminal", "image", "forme", "radar", "cadenas", "bandeau", "ondes", "carte"})
    sp_x = spin(0, 100, 1, 0); sp_y = spin(0, 100, 1, 0)
    bt_xy = Gtk.Box(spacing=6); bt_xy.pack_start(lab("x %", "muted"), False, False, 0); bt_xy.pack_start(sp_x, True, True, 0); bt_xy.pack_start(lab("y %", "muted"), False, False, 0); bt_xy.pack_start(sp_y, True, True, 0)
    champ("xy", "Placement fin", bt_xy, {"texte", "terminal", "image", "forme", "radar", "cadenas", "bandeau", "ondes", "carte"})
    sp_taille = spin(10, 500, 2, 0); champ("taille", "Taille", sp_taille, {"texte", "terminal"})
    sp_large = spin(5, 100, 1, 0); champ("largeur", "Largeur (% de l'image)", sp_large, {"image", "ascii"})
    sp_rayon = spin(5, 60, 1, 0); champ("rayon", "Rayon (%)", sp_rayon, {"radar"})
    cb_forme = combo(["cadre", "ligne", "cercle", "barre"]); champ("forme", "Forme", cb_forme, {"forme"})
    bt_wh = Gtk.Box(spacing=6); sp_w = spin(2, 100, 1, 0); sp_h = spin(2, 100, 1, 0)
    bt_wh.pack_start(lab("larg. %", "muted"), False, False, 0); bt_wh.pack_start(sp_w, True, True, 0); bt_wh.pack_start(lab("haut. %", "muted"), False, False, 0); bt_wh.pack_start(sp_h, True, True, 0)
    champ("wh", "Dimensions de la forme", bt_wh, {"forme"})
    # couleur
    bt_col = Gtk.Box(spacing=6); cbtn = Gtk.ColorButton(); b_pal = Gtk.Button(label="Palette"); b_deg = Gtk.Button(label="Dégradé"); b_pip = Gtk.Button(label="Pipette")
    for w in (cbtn, b_pal, b_deg, b_pip): bt_col.pack_start(w, False, False, 0)
    champ("couleur", "Couleur", bt_col, {"texte", "terminal", "forme"})
    lab_col = lab("", "muted"); champ("couleur_info", "", lab_col, {"texte", "terminal", "forme"})
    ck_glow = Gtk.CheckButton(label="Halo néon (si « Néon » est coché)"); champ("glow", "", ck_glow, {"texte", "forme"})
    ck_tape = Gtk.CheckButton(label="Taper lettre par lettre"); champ("tape", "", ck_tape, {"terminal"})
    ck_ok = Gtk.CheckButton(label="Ajouter [ OK ] aux lignes qui finissent par « .. »"); champ("ok", "", ck_ok, {"terminal"})
    sp_pas = spin(.1, 3, .1, 1, .6); champ("pas", "Une ligne toutes les (s)", sp_pas, {"terminal"})
    b_img = Gtk.Button(label="Choisir l'image…"); champ("chemin", "Fichier", b_img, {"image"})
    ck_rond = Gtk.CheckButton(label="Image ronde"); champ("rond", "", ck_rond, {"image"})
    bt_ord = Gtk.Box(spacing=6); carte.pack_start(bt_ord, False, False, 0)
    b_mon = Gtk.Button(label="▲ Monter"); b_des = Gtk.Button(label="▼ Descendre"); b_dup = Gtk.Button(label="⧉ Dupliquer"); b_sup = cls(Gtk.Button(label="Supprimer"), "danger")
    for w in (b_mon, b_des, b_dup, b_sup): bt_ord.pack_start(w, False, False, 0)

    # ----- colonne 3 : aperçu -----
    c3 = Gtk.Box(orientation=V, spacing=10); c3.set_border_width(14); corps.pack_start(c3, True, True, 0)
    c3.pack_start(lab("APERÇU (1 image par format)", "sect"), False, False, 0)
    zone = cls(Gtk.Box(spacing=10), "apercu"); zone.set_border_width(8); zone.set_size_request(-1, 300); c3.pack_start(zone, False, False, 0)
    img_pc = Gtk.Image(); img_mo = Gtk.Image(); zone.pack_start(img_pc, True, True, 0); zone.pack_start(img_mo, False, False, 0)
    ligne_ap = Gtk.Box(spacing=8); c3.pack_start(ligne_ap, False, False, 0)
    ligne_ap.pack_start(lab("Aperçu à", "muted"), False, False, 0); sp_ap = spin(0, 40, .5, 1, 8); ligne_ap.pack_start(sp_ap, False, False, 0); ligne_ap.pack_start(lab("secondes", "muted"), False, False, 0)
    c3.pack_start(lab("CHRONOLOGIE", "sect"), False, False, 0)
    chrono = Gtk.DrawingArea(); chrono.set_size_request(-1, 110); c3.pack_start(chrono, False, False, 0)
    statut = lab("", "muted", wrap=True); c3.pack_start(statut, False, False, 0)
    barre = Gtk.ProgressBar(); c3.pack_start(barre, False, False, 0)
    c3.pack_start(lab("", "muted"), True, True, 0)
    lab_sortie = lab("Sortie : " + moteur.dossier_sortie(), "muted", wrap=True); c3.pack_start(lab_sortie, False, False, 0)
    bt3 = Gtk.Box(spacing=8); c3.pack_start(bt3, False, False, 0)
    b_ap = Gtk.Button(label="Aperçu"); b_save = Gtk.Button(label="Enregistrer ma scène"); b_go = cls(Gtk.Button(label="Générer"), "go"); b_stop = Gtk.Button(label="Annuler"); b_open = Gtk.Button(label="▶  Ouvrir")
    for w in (b_ap, b_save): bt3.pack_start(w, False, False, 0)
    for w in (b_go, b_stop, b_open): bt3.pack_end(w, False, False, 0)
    b_stop.set_sensitive(False); b_open.set_sensitive(False)

    # ───────── logique ─────────
    def elem():
        s = E["sel"]; return E["sc"]["elements"][s] if 0 <= s < len(E["sc"]["elements"]) else None
    def sauver():
        try: moteur.ecrire_json(moteur.SCENE_COURANTE, E["sc"])
        except Exception: pass
    def touche(): E["modifie"] = True; sauver(); chrono.queue_draw(); maj_stops()
    def maj_stops():
        st = moteur.stops_scene(E["sc"])
        lab_stops.set_markup("".join(f'<span background="{moteur.rgb_hex(c)}">     </span> ' for c in st))
        lab_cava.set_text("ON · couleur du moment" if E["sc"].get("cava", True) else "OFF · palette choisie")
        for w in (cb_pal, b_p1, b_p2): w.set_sensitive(not E["sc"].get("cava", True))

    rows = []
    def ligne_texte(e): return f"{decrire(e)}     {e['debut']:.1f} → {e['fin']:.1f}"
    def reconstruire_liste(sel=None):
        for r in lb.get_children(): lb.remove(r)
        rows.clear(); E["bloque"] = True
        for k, e in enumerate(E["sc"]["elements"]):
            l = Gtk.Label(label=f"{k + 1} · {ligne_texte(e)}", xalign=0); l.set_ellipsize(3); rows.append(l); lb.add(l)
        lb.show_all(); E["bloque"] = False
        n = len(E["sc"]["elements"]); s = sel if sel is not None else E["sel"]
        s = min(s, n - 1) if n else -1
        if s >= 0: lb.select_row(lb.get_row_at_index(s))
        else: E["sel"] = -1; remplir()
    def maj_ligne():
        s = E["sel"]
        if 0 <= s < len(rows): rows[s].set_text(f"{s + 1} · {ligne_texte(E['sc']['elements'][s])}")

    def remplir():
        e = elem(); E["bloque"] = True
        try:
            carte.set_sensitive(e is not None)
            if e is None:
                titre_ed.set_text("Aucun élément : « + Ajouter » pour en créer un"); [(l.hide(), w.hide()) for l, w, _ in champs.values()]; return
            ty = e.get("type", "texte"); clef = "ascii" if (ty == "texte" and e.get("style") == "ascii") else ty
            titre_ed.set_text(f"Réglages de l'élément {E['sel'] + 1} · {TYPES_NOM.get(ty, ty)}")
            for cle, (l, w, types) in champs.items():
                (l.show(), w.show()) if (ty in types or clef in types) else (l.hide(), w.hide())
            e_texte.set_text(str(e.get("texte", ""))); tv.get_buffer().set_text("\n".join(str(x) for x in e.get("lignes", [])))
            cb_style.set_active(1 if e.get("style") == "ascii" else 0)
            sp_debut.set_value(e["debut"]); sp_fin.set_value(e["fin"])
            cb_anim.set_active(moteur.ANIMS.index(e["anim"]) if e["anim"] in moteur.ANIMS else 0)
            x, y = e.get("x", .5), e.get("y", .5); sp_x.set_value(round(x * 100)); sp_y.set_value(round(y * 100))
            idx = len(moteur.POSITIONS)
            for k, (n, (px, py)) in enumerate(moteur.POSITIONS.items()):
                if abs(px - x) < .01 and abs(py - y) < .01: idx = k
            cb_pos.set_active(idx)
            sp_taille.set_value(e.get("taille", 26 if ty == "terminal" else 80)); sp_large.set_value(round(float(e.get("largeur", .45 if ty == "texte" else .25)) * 100))
            sp_rayon.set_value(round(float(e.get("rayon", .28)) * 100)); cb_forme.set_active(["cadre", "ligne", "cercle", "barre"].index(e.get("forme", "cadre")) if e.get("forme", "cadre") in ["cadre", "ligne", "cercle", "barre"] else 0)
            sp_w.set_value(round(float(e.get("w", .5)) * 100)); sp_h.set_value(round(float(e.get("h", .4)) * 100))
            spec = e.get("couleur"); st = moteur.stops_scene(E["sc"])
            if e.get("degrade") or spec == "degrade": lab_col.set_text("Dégradé de la palette")
            elif spec in (None, "", "principale"): lab_col.set_text("Couleur de la palette")
            else: lab_col.set_text(f"Couleur choisie : {spec}")
            c = moteur.couleur_el(spec if not e.get("degrade") else "principale", st) or moteur.principale(st)
            rgba = Gdk.RGBA(); rgba.parse(moteur.rgb_hex(c)); cbtn.set_rgba(rgba)
            ck_glow.set_active(bool(e.get("glow", True))); ck_tape.set_active(bool(e.get("tape"))); ck_ok.set_active(bool(e.get("ok")))
            sp_pas.set_value(float(e.get("pas", .6))); ck_rond.set_active(bool(e.get("rond", True)))
            b_img.set_label(os.path.basename(e.get("chemin", "")) or "Choisir l'image…")
        finally:
            E["bloque"] = False

    def depuis(f):
        """enveloppe : ignore les signaux pendant qu'on remplit, protège des erreurs, sauve et met à jour la ligne"""
        def h(*a):
            if E["bloque"] or elem() is None: return
            try: f(elem(), *a)
            except Exception as ex: statut.set_text(f"⚠️ {ex}")
            maj_ligne(); touche()
        return h

    def f_texte(e, *a): e["texte"] = e_texte.get_text()
    def f_lignes(e, *a):
        b = tv.get_buffer(); e["lignes"] = b.get_text(b.get_start_iter(), b.get_end_iter(), True).split("\n")
    def f_style(e, *a): e["style"] = "ascii" if cb_style.get_active() == 1 else "normal"; remplir()
    def f_temps(e, *a): e["debut"] = round(sp_debut.get_value(), 2); e["fin"] = round(max(sp_fin.get_value(), sp_debut.get_value() + .2), 2)
    def f_anim(e, *a): e["anim"] = moteur.ANIMS[max(0, cb_anim.get_active())]
    def f_pos(e, *a):
        k = cb_pos.get_active(); noms = list(moteur.POSITIONS.keys())
        if 0 <= k < len(noms):
            x, y = moteur.POSITIONS[noms[k]]; e["x"], e["y"] = x, y
            E["bloque"] = True; sp_x.set_value(round(x * 100)); sp_y.set_value(round(y * 100)); E["bloque"] = False
    def f_xy(e, *a):
        e["x"] = sp_x.get_value() / 100; e["y"] = sp_y.get_value() / 100
        E["bloque"] = True; cb_pos.set_active(len(moteur.POSITIONS)); E["bloque"] = False
    def f_taille(e, *a): e["taille"] = sp_taille.get_value()
    def f_large(e, *a): e["largeur"] = sp_large.get_value() / 100
    def f_rayon(e, *a): e["rayon"] = sp_rayon.get_value() / 100
    def f_forme(e, *a): e["forme"] = ["cadre", "ligne", "cercle", "barre"][max(0, cb_forme.get_active())]
    def f_wh(e, *a): e["w"] = sp_w.get_value() / 100; e["h"] = sp_h.get_value() / 100
    def f_couleur(e, *a):
        c = cbtn.get_rgba(); e["couleur"] = "#%02x%02x%02x" % (int(c.red * 255), int(c.green * 255), int(c.blue * 255)); e["degrade"] = False; remplir()
    def f_palette(e, *a): e["couleur"] = "principale"; e["degrade"] = False; remplir()
    def f_degrade(e, *a): e["couleur"] = "degrade"; e["degrade"] = True; remplir()
    def f_glow(e, *a): e["glow"] = ck_glow.get_active()
    def f_tape(e, *a): e["tape"] = ck_tape.get_active()
    def f_ok(e, *a): e["ok"] = ck_ok.get_active()
    def f_pas(e, *a): e["pas"] = round(sp_pas.get_value(), 2)
    def f_rond(e, *a): e["rond"] = ck_rond.get_active()
    def f_img(e, *a):
        p = choisir_fichier("Image", ["*.png", "*.jpg", "*.jpeg", "*.webp"])
        if p: e["chemin"] = p; remplir()
    def f_pip(e, *a):
        statut.set_text("🎯 Clique sur une couleur à l'écran (Échap pour annuler)…")
        def ok(h):
            el = elem()
            if el is not None: el["couleur"] = h; el["degrade"] = False; statut.set_text(f"Couleur {h} prise."); remplir(); maj_ligne(); touche()
        pipette(ok)

    e_texte.connect("changed", depuis(f_texte)); tv.get_buffer().connect("changed", depuis(f_lignes)); cb_style.connect("changed", depuis(f_style))
    sp_debut.connect("value-changed", depuis(f_temps)); sp_fin.connect("value-changed", depuis(f_temps)); cb_anim.connect("changed", depuis(f_anim))
    cb_pos.connect("changed", depuis(f_pos)); sp_x.connect("value-changed", depuis(f_xy)); sp_y.connect("value-changed", depuis(f_xy))
    sp_taille.connect("value-changed", depuis(f_taille)); sp_large.connect("value-changed", depuis(f_large)); sp_rayon.connect("value-changed", depuis(f_rayon))
    cb_forme.connect("changed", depuis(f_forme)); sp_w.connect("value-changed", depuis(f_wh)); sp_h.connect("value-changed", depuis(f_wh))
    cbtn.connect("color-set", depuis(f_couleur)); b_pal.connect("clicked", depuis(f_palette)); b_deg.connect("clicked", depuis(f_degrade)); b_pip.connect("clicked", depuis(f_pip))
    ck_glow.connect("toggled", depuis(f_glow)); ck_tape.connect("toggled", depuis(f_tape)); ck_ok.connect("toggled", depuis(f_ok)); sp_pas.connect("value-changed", depuis(f_pas))
    b_img.connect("clicked", depuis(f_img)); ck_rond.connect("toggled", depuis(f_rond))

    def choisie(_lb, row):
        if E["bloque"]: return
        E["sel"] = row.get_index() if row is not None else -1; remplir()
    lb.connect("row-selected", choisie)

    def ajouter(cle):
        els = E["sc"]["elements"]; deb = round(min(E["sc"]["duree"] - 1, max([x["debut"] for x in els] + [0]) + 1.0), 1)
        if cle == "texte": e = {"type": "texte", "texte": "Mon texte", "taille": 80, "degrade": True, "y": .5, "debut": deb, "anim": "fondu"}
        elif cle == "ascii": e = {"type": "texte", "texte": "SICA", "style": "ascii", "largeur": .45, "couleur": "principale", "y": .5, "debut": deb, "anim": "fondu"}
        elif cle == "terminal": e = {"type": "terminal", "lignes": ["$ nmap -sV 10.10.14.7", "22/tcp   open  ssh"], "tape": True, "cps": 24, "taille": 26, "x": .08, "y": .15, "couleur": "#78e6a0", "debut": deb, "anim": "aucune"}
        elif cle == "image":
            p = choisir_fichier("Image", ["*.png", "*.jpg", "*.jpeg", "*.webp"])
            if not p: return
            e = {"type": "image", "chemin": p, "largeur": .22, "rond": True, "x": .5, "y": .5, "debut": deb, "anim": "fondu"}
        elif cle == "forme": e = {"type": "forme", "forme": "cadre", "x": .5, "y": .5, "w": .6, "h": .4, "couleur": "principale", "debut": deb, "anim": "fondu"}
        else: e = {"type": "radar", "x": .5, "y": .45, "rayon": .28, "debut": deb, "fin": min(E["sc"]["duree"], deb + 6), "anim": "aucune"}
        e.setdefault("fin", E["sc"]["duree"]); els.append(e); E["sel"] = len(els) - 1; reconstruire_liste(E["sel"]); touche()
    def deplacer(d):
        els = E["sc"]["elements"]; s = E["sel"]; n = s + d
        if 0 <= s < len(els) and 0 <= n < len(els): els[s], els[n] = els[n], els[s]; E["sel"] = n; reconstruire_liste(n); touche()
    def dupliquer(*_):
        e = elem()
        if e: E["sc"]["elements"].insert(E["sel"] + 1, copy.deepcopy(e)); reconstruire_liste(E["sel"] + 1); touche()
    def supprimer(*_):
        e = elem()
        if e and oui_non("Supprimer cet élément ?"): del E["sc"]["elements"][E["sel"]]; reconstruire_liste(min(E["sel"], len(E["sc"]["elements"]) - 1)); touche()
    b_mon.connect("clicked", lambda *_: deplacer(-1)); b_des.connect("clicked", lambda *_: deplacer(1)); b_dup.connect("clicked", dupliquer); b_sup.connect("clicked", supprimer)

    # --- réglages de la scène ---
    def pose_scene():
        s = E["sc"]; E["bloque"] = True
        try:
            sw_cava.set_active(bool(s.get("cava", True)))
            cb_pal.set_active(pal_noms.index(s.get("palette")) if s.get("palette") in pal_noms else 0)
            t = s.get("fond", {}).get("type", "etoiles"); cb_fond.set_active([k for k, _ in FONDS].index(t) if t in [k for k, _ in FONDS] else 0)
            lab_fond.set_text(os.path.basename(s["fond"].get("chemin", "")) if t in ("image", "video") else "")
            radios.get(s.get("formats", "deux"), radios["deux"]).set_active(True)
            sp_duree.set_value(s["duree"])
            for k, c in cks.items(): c.set_active(k in s.get("effets", []))
            for k, c in cks_plus.items(): c.set_active(k in s.get("son_plus", []))
            lab_enc.set_text("\n".join("• %s s → %s s : %s" % (f["debut"], f["fin"], modeles.MODELES.get(f.get("modele"), {}).get("nom", "autre fond")) for f in s.get("fonds", [])) or "Aucun enchaînement.")
            cb_son.set_active(moteur.SONS.index(s.get("son", "aucun")) if s.get("son", "aucun") in moteur.SONS else 0)
            lab_son.set_text(os.path.basename(s.get("son_fichier", "")) if s.get("son") == "fichier" else "")
            m = s.get("modele"); cb_modele.set_active(modeles.ORDRE.index(m) if m in modeles.ORDRE else -1)
        finally: E["bloque"] = False
        maj_stops()
    def g(f):
        def h(*a):
            if E["bloque"]: return
            try: f(*a)
            except Exception as ex: statut.set_text(f"⚠️ {ex}")
            touche()
        return h
    def s_cava(*a): E["sc"]["cava"] = sw_cava.get_active(); remplir()
    def s_pal(*a): E["sc"]["palette"] = pal_noms[max(0, cb_pal.get_active())]; remplir()
    def s_formats(cle):
        def h(w):
            if w.get_active() and not E["bloque"]: E["sc"]["formats"] = cle; touche()
        return h
    def s_duree(*a): E["sc"]["duree"] = sp_duree.get_value()
    def s_effets(*a): E["sc"]["effets"] = [k for k, c in cks.items() if c.get_active()]
    def s_plus(*a): E["sc"]["son_plus"] = [k for k, c in cks_plus.items() if c.get_active()]
    def inserer(*a):
        noms = [n for n in modeles.ORDRE if n != "vide"]; n = noms[max(0, cb_ins.get_active())]
        try: E["sc"] = moteur.inserer_modele(E["sc"], n, sp_i0.get_value(), sp_i1.get_value())
        except ValueError as ex: statut.set_text("⚠️ " + str(ex)); return
        E["modifie"] = True; pose_scene(); reconstruire_liste(0); sauver(); chrono.queue_draw()
        statut.set_text("✅ %s mis de %s s à %s s (fond compris) — regarde l'aperçu à ce moment." % (modeles.MODELES[n]["nom"], sp_i0.get_value(), sp_i1.get_value()))
    def vider_enc(*a):
        E["sc"]["fonds"] = []; E["modifie"] = True; pose_scene(); sauver(); chrono.queue_draw(); statut.set_text("Enchaînements enlevés (les éléments restent dans la liste).")
    def s_fond(*a):
        t = FONDS[max(0, cb_fond.get_active())][0]; f = E["sc"].setdefault("fond", {})
        if t in ("image", "video"):
            p = choisir_fichier("Photo" if t == "image" else "Vidéo", ["*.png", "*.jpg", "*.jpeg", "*.webp"] if t == "image" else ["*.mp4", "*.mkv", "*.webm", "*.mov"])
            if not p: pose_scene(); return
            E["sc"]["fond"] = {"type": t, "chemin": p, "assombrir": .45}
        else: E["sc"]["fond"] = {"type": t, **({"seed": f.get("seed", 7), "n": 180} if t == "etoiles" else {}), **({"baisse": f["baisse"]} if t == "matrix" and f.get("baisse") else {})}
        lab_fond.set_text(os.path.basename(E["sc"]["fond"].get("chemin", "")))
    def s_son(*a):
        k = moteur.SONS[max(0, cb_son.get_active())]; E["sc"]["son"] = k
        if k == "fichier":
            p = choisir_fichier("Son", ["*.mp3", "*.wav", "*.ogg", "*.flac", "*.m4a"])
            if p: E["sc"]["son_fichier"] = p
            else: E["sc"]["son"] = "aucun"; pose_scene()
        lab_son.set_text(os.path.basename(E["sc"].get("son_fichier", "")) if E["sc"]["son"] == "fichier" else "")
    def pip_perso(i):
        def ok(h):
            l = [c for c in E["sc"].get("palette_perso", [])] + ["#50f0ff", "#ff5ac8"]; l = l[:2]; l[i] = h
            E["sc"]["palette_perso"] = l; E["sc"]["palette"] = "perso"; E["sc"]["cava"] = False; pose_scene(); touche()
        statut.set_text("🎯 Clique sur une couleur à l'écran…"); pipette(ok)
    sw_cava.connect("notify::active", g(s_cava)); cb_pal.connect("changed", g(s_pal)); sp_duree.connect("value-changed", g(s_duree))
    for k, r in radios.items(): r.connect("toggled", s_formats(k))
    for c in cks.values(): c.connect("toggled", g(s_effets))
    for c in cks_plus.values(): c.connect("toggled", g(s_plus))
    b_ins.connect("clicked", lambda *_: inserer()); b_enc0.connect("clicked", lambda *_: vider_enc())
    cb_fond.connect("changed", g(s_fond)); cb_son.connect("changed", g(s_son))
    b_p1.connect("clicked", lambda *_: pip_perso(0)); b_p2.connect("clicked", lambda *_: pip_perso(1))

    def s_modele(*a):
        if E["bloque"]: return
        n = modeles.ORDRE[max(0, cb_modele.get_active())]
        if E["modifie"] and not oui_non("Remplacer la scène actuelle par ce modèle ?\n(l'ancienne est gardée dans « Mes scènes » sous « avant-modèle »)"):
            pose_scene(); return
        try: moteur.ecrire_json(os.path.join(moteur.SCENES, "avant-modele.json"), E["sc"])
        except Exception: pass
        E["sc"] = moteur.scene_depuis_modele(n); E["sel"] = 0; E["modifie"] = False
        pose_scene(); reconstruire_liste(0); sauver(); chrono.queue_draw(); statut.set_text(modeles.MODELES[n]["description"])
    cb_modele.connect("changed", s_modele)

    def mes_scenes(*_):
        d = Gtk.FileChooserDialog(title="Ouvrir une scène", parent=win, action=Gtk.FileChooserAction.OPEN)
        d.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Ouvrir", Gtk.ResponseType.OK); d.set_current_folder(moteur.SCENES)
        f = Gtk.FileFilter(); f.set_name("Scènes"); f.add_pattern("*.json"); d.add_filter(f)
        r = d.run(); p = d.get_filename() if r == Gtk.ResponseType.OK else None; d.destroy()
        if p:
            s = moteur.lire_json(p)
            if s and "elements" in s: E["sc"] = moteur.normaliser(s); E["sel"] = 0; pose_scene(); reconstruire_liste(0); touche(); statut.set_text("Scène ouverte : " + os.path.basename(p))
    b_scenes.connect("clicked", mes_scenes)

    def enregistrer(*_):
        d = Gtk.Dialog(title="Enregistrer ma scène", transient_for=win, modal=True)
        d.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Enregistrer", Gtk.ResponseType.OK)
        en = Gtk.Entry(); en.set_text(E["sc"].get("modele", "ma-scene")); en.set_activates_default(True); d.get_content_area().pack_start(lab("Nom de la scène :"), False, False, 6)
        d.get_content_area().pack_start(en, False, False, 6); d.show_all(); r = d.run(); nom = en.get_text().strip(); d.destroy()
        if r == Gtk.ResponseType.OK and nom:
            nom = "".join(c for c in nom if c.isalnum() or c in "-_ ").strip().replace(" ", "-") or "ma-scene"
            moteur.ecrire_json(os.path.join(moteur.SCENES, nom + ".json"), E["sc"]); E["modifie"] = False; statut.set_text(f"✅ Scène enregistrée : {nom}  (menu Intros → 💾 {nom})")
    b_save.connect("clicked", enregistrer)

    # --- chronologie ---
    def dessiner(_w, cr):
        a = _w.get_allocated_width(); h = _w.get_allocated_height(); els = E["sc"]["elements"]; dur = E["sc"]["duree"]
        cr.set_source_rgba(1, 1, 1, .06); cr.rectangle(0, 0, a, h); cr.fill()
        try: acc = moteur.principale(moteur.stops_scene(E["sc"]))
        except Exception: acc = (198, 120, 221)
        n = max(1, len(els)); bh = min(14, (h - 6) / n)
        for k, e in enumerate(els):
            x0 = a * clamp01(e["debut"] / dur); x1 = a * clamp01(e["fin"] / dur); y = 3 + k * (bh + 2)
            if k == E["sel"]: cr.set_source_rgb(acc[0] / 255, acc[1] / 255, acc[2] / 255)
            else: cr.set_source_rgb(.35, .38, .55)
            cr.rectangle(x0, y, max(2, x1 - x0), bh); cr.fill()
        t = sp_ap.get_value(); cr.set_source_rgb(1, 1, 1); cr.rectangle(a * clamp01(t / dur) - 1, 0, 2, h); cr.fill()
        return False
    def clamp01(x): return max(0.0, min(1.0, x))
    chrono.connect("draw", dessiner); sp_ap.connect("value-changed", lambda *_: chrono.queue_draw())

    # --- aperçu ---
    def apercu(*_):
        sauver(); statut.set_text("🖼️ Je dessine l'aperçu…"); b_ap.set_sensitive(False)
        chemin = os.path.join(CACHE, "scene-apercu.json"); moteur.ecrire_json(chemin, E["sc"]); t = sp_ap.get_value()
        fs = moteur.formats_de(E["sc"])
        def tache():
            res = {}
            for fm in fs:
                png = os.path.join(CACHE, f"apercu-{fm}.png")
                try:
                    r = subprocess.run([sys.executable, MOTEUR, "apercu", chemin, fm, str(t), png], capture_output=True, text=True, timeout=120)
                    if r.returncode == 0 and os.path.exists(png): res[fm] = png
                except Exception: pass
            GLib.idle_add(montrer, res)
        threading.Thread(target=tache, daemon=True).start()
    def montrer(res):
        from gi.repository import GdkPixbuf
        b_ap.set_sensitive(True)
        try:
            if "pc" in res or "carre" in res:
                p = res.get("pc") or res.get("carre"); img_pc.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(p, 470, 270, True))
            else: img_pc.clear()
            if "mobile" in res:
                h = 270 if "pc" in res else 280
                img_mo.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(res["mobile"], 160, h, True))
            else: img_mo.clear()
            statut.set_text("✅ Aperçu à %.1f s" % sp_ap.get_value() if res else "⚠️ L'aperçu n'a pas pu être fait (voir « Comment ça marche »).")
        except Exception as ex: statut.set_text(f"⚠️ {ex}")
        return False
    b_ap.connect("clicked", apercu)

    # --- génération ---
    def generer(*_):
        sauver(); chemin = os.path.join(CACHE, "scene-run.json"); moteur.ecrire_json(chemin, E["sc"])
        b_go.set_sensitive(False); b_stop.set_sensitive(True); b_open.set_sensitive(False); barre.set_fraction(0); barre.get_style_context().remove_class("fini")
        statut.set_text("🎞️ Je dessine ta vidéo… (tu peux continuer à régler, mais attends la fin pour relancer)")
        def prog(f, txt): GLib.idle_add(lambda: (barre.set_fraction(min(1.0, f)), statut.set_text(txt), False)[-1])
        def fin(fichiers, ok):
            def ui():
                b_go.set_sensitive(True); b_stop.set_sensitive(False); E["fichiers"] = fichiers
                if ok:
                    barre.set_fraction(1.0); barre.get_style_context().add_class("fini"); b_open.set_sensitive(True)
                    statut.set_text("✅ Terminé : " + " · ".join(os.path.basename(f) for f in fichiers))
                    try: subprocess.Popen(["notify-send", "🎞️ Intro prête", os.path.basename(fichiers[0])])
                    except Exception: pass
                else: statut.set_text("❌ Échec ou annulé.")
                return False
            GLib.idle_add(ui)
        E["proc"] = lancer_generation(chemin, prog, fin)
    def annuler(*_):
        p = E["proc"]
        if p and p.poll() is None:
            try: os.killpg(p.pid, signal.SIGTERM)
            except Exception: pass
    b_go.connect("clicked", generer); b_stop.connect("clicked", annuler)
    b_open.connect("clicked", lambda *_: E["fichiers"] and ouvrir_video(E["fichiers"][0]))
    win.connect("key-press-event", lambda w, ev: False)

    # --- départ ---
    pose_scene(); reconstruire_liste(0 if E["sc"]["elements"] else -1)
    win.show_all(); remplir(); GLib.idle_add(lambda: (apercu(), False)[-1])
    if onglet == "titres": pile.set_visible_child_name("titres")
    Gtk.main()


def main(a):
    if a and a[0] == "generer": progression(a[1:]); return
    if deja_ouvert(): return
    studio("titres" if a[:1] == ["titres"] else "intro")


if __name__ == "__main__":
    main(sys.argv[1:])
