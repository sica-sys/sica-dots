#!/usr/bin/env python3
"""🧭 Menus déroulants de la Waybar : la fenêtre GTK est posée juste sous la pastille cliquée (couche GtkLayerShell,
donc absente de Super+A), ne se ferme jamais toute seule, et se ferme par Échap, un second clic sur la pastille ou ✕.
Utilisé par Tiroir.py (flèche 󰅀), Epingle.py liste (📌) et agenda/agenda_gui.py menu (date).
    import deroulant
    if not deroulant.basculer("tiroir"): return       # déjà ouvert → le second clic l'a fermé
    w = Gtk.Window(); deroulant.poser(w, 420, "tiroir")"""
import os, json, fcntl, signal, subprocess

RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
HAUT_MENU = 0            # 0 = menu soudé au bas de la barre (la barre réserve déjà sa place : 36 px)
OREILLE = 12             # rayon des arrondis creux qui raccordent le menu à la barre
_VERROUS = []


def basculer(nom):
    """Vrai = on peut ouvrir le menu. S'il est déjà ouvert : on le ferme (second clic sur la pastille) et on renvoie Faux."""
    f = open(os.path.join(RUN, nom + ".lock"), "w"); pidf = os.path.join(RUN, nom + ".pid")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        try: os.kill(int(open(pidf).read().strip()), signal.SIGTERM)
        except (OSError, ValueError): pass
        return False
    _VERROUS.append(f)
    with open(pidf, "w") as p: p.write(str(os.getpid()))
    return True


def x_sous_souris(largeur):
    """position x pour centrer un menu de cette largeur sous la souris (donc sous la pastille cliquée), sans sortir de l'écran"""
    try:
        c = json.loads(subprocess.run(["hyprctl", "cursorpos", "-j"], capture_output=True, text=True, timeout=2).stdout)
        mons = json.loads(subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True, timeout=2).stdout)
        m = next((m for m in mons if m["x"] <= c["x"] < m["x"] + m["width"] / (m.get("scale") or 1)), mons[0])
        mw = m["width"] / (m.get("scale") or 1)
        return int(max(8, min(c["x"] - m["x"] - largeur / 2, mw - largeur - 8)))
    except Exception:
        return 8


def poser(w, largeur, nom, echap=True):
    """Transforme la fenêtre w en menu déroulant sous la pastille. echap=False si la fenêtre gère déjà Échap elle-même.
    Renvoie Vrai si GtkLayerShell est là (sinon : simple fenêtre sans bord)."""
    import gi
    from gi.repository import Gtk, Gdk
    w.set_decorated(False)
    if echap: w.connect("key-press-event", lambda _w, e: (Gtk.main_quit(), True)[1] if e.keyval == Gdk.KEY_Escape else False)
    try:
        gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
    except (ValueError, ImportError):
        return False
    LS.init_for_window(w); LS.set_namespace(w, nom); LS.set_layer(w, LS.Layer.OVERLAY)
    for e, m in ((LS.Edge.TOP, HAUT_MENU), (LS.Edge.LEFT, max(0, x_sous_souris(largeur) - OREILLE))):
        LS.set_anchor(w, e, True); LS.set_margin(w, e, m)
    LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND)
    souder(w)
    return True


_CSS_FAIT = []


def souder(w):
    """Menu soudé à la barre (maquette validée le 02/12) : haut carré sans bordure, deux « oreilles » creuses
    qui le raccordent au bas de la barre. Appelé par poser() ; les menus qui se posent eux-mêmes l'appellent aussi."""
    import math, gi
    from gi.repository import Gtk, Gdk
    if not _CSS_FAIT:
        css = Gtk.CssProvider(); css.load_from_data(b".sica-soude { border-top-left-radius: 0; border-top-right-radius: 0; border-top-width: 0; }")
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1); _CSS_FAIT.append(css)
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    R = OREILLE

    def couleur(enfant):
        try:
            c = enfant.get_style_context().get_property("background-color", Gtk.StateFlags.NORMAL)
            if c.alpha > 0.3: return (c.red, c.green, c.blue, c.alpha)
        except Exception: pass
        return (0.075, 0.078, 0.098, 0.93)          # même voile sombre que StyleSica.peindre

    def preparer(*_):
        e = w.get_child()
        if e is None or e.get_style_context().has_class("sica-soude"): return
        e.get_style_context().add_class("sica-soude"); e.set_margin_start(R); e.set_margin_end(R)

    def dessin(_w, cr):
        e = w.get_child()
        if e is None: return False
        W = w.get_allocated_width(); cr.set_source_rgba(*couleur(e))
        for cx, x0 in ((0, 0), (W, W - R)):          # carré moins un quart de cercle = arrondi creux
            cr.new_path(); cr.rectangle(x0, 0, R, R); cr.new_sub_path(); cr.arc(cx, R, R, 0, 2 * math.pi)
            cr.set_fill_rule(1); cr.fill()            # 1 = EVEN_ODD : on garde le carré sans le cercle
        return False
    w.connect("show", preparer); w.connect("draw", dessin); preparer()
