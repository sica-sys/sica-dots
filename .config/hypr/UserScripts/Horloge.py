#!/usr/bin/env python3
"""🕐 Horloge du bureau (01/12, maquette validée par Sica) : en haut à gauche, posée sur le fond d'écran (sous les fenêtres).
   Heures pleines, minutes en contour, juste dessous et alignées au même bord ; le jour en écriture (Yellowtail) à la verticale
   À CÔTÉ des chiffres (jamais dessus) ; la date en petit dessous. Couleur Cava, rafraîchie à chaque minute.
   Ne prend aucun clic (les clics passent au bureau). Relancer = fermer.
   Horloge.py cacher / montrer / etat → utilisé par le tiroir de la barre (▾ → section « Bureau ») ; le choix est retenu
   dans ~/.local/state/horloge-cachee (si ce fichier existe, l'horloge ne s'affiche pas au démarrage).
   Polices libres : Outfit + Yellowtail (~/.local/share/fonts/Sica-Horloge)."""
import os, sys, time, signal, fcntl, subprocess
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo
import cairo

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
CHIFFRES = 150            # taille des chiffres (px)
JOUR = 76                 # taille du jour écrit
ECART = 8                 # espace entre les chiffres et le jour (pas de chevauchement)
GAUCHE, HAUT = 70, 70     # place sur l'écran (sous la barre)
L, H = 430, 390


def couleur():
    """couleur Cava éclaircie (comme la maquette : 70 % accent, 30 % blanc)"""
    try:
        import CouleurCava; r, g, b = (x / 255 for x in CouleurCava.accent())
    except Exception:
        r, g, b = 0.44, 0.50, 0.70
    return tuple(c * 0.7 + 0.3 for c in (r, g, b)), (r, g, b)


def layout(cr, texte, police, taille, chiffres=False):
    lay = PangoCairo.create_layout(cr)
    fd = Pango.FontDescription(police); fd.set_absolute_size(taille * Pango.SCALE)
    lay.set_font_description(fd); lay.set_text(texte, -1)
    if chiffres:      # chiffres de même largeur : 05 et 51 tombent l'un sous l'autre
        al = Pango.AttrList(); al.insert(Pango.attr_font_features_new("tnum")); lay.set_attributes(al)
    return lay


def dessiner(_z, cr):
    cr.set_operator(cairo.OPERATOR_CLEAR); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
    t = time.localtime(); clair, acc = couleur()
    hh = layout(cr, time.strftime("%H", t), "Outfit ExtraBold", CHIFFRES, True)
    mm = layout(cr, time.strftime("%M", t), "Outfit ExtraBold", CHIFFRES, True)
    _, lh = hh.get_pixel_extents(); _, lm = mm.get_pixel_extents()
    pas = int(CHIFFRES * 0.84)                              # interligne serré, comme la maquette
    x0 = 6 - min(lh.x, lm.x); y0 = 4 - lh.y
    larg = max(lh.x + lh.width, lm.x + lm.width) - min(lh.x, lm.x)
    # ombre douce pour rester lisible sur tous les fonds
    for lay, y, plein in ((hh, y0, True),):          # ombre seulement sous les heures (sous le contour elle faisait un 2e trait)
        cr.save(); cr.translate(x0 + 2, y + 3); cr.move_to(0, 0); PangoCairo.layout_path(cr, lay)
        cr.set_source_rgba(0, 0, 0, 0.28)
        if plein: cr.fill()
        else: cr.set_line_width(5); cr.stroke()
        cr.restore()
    # heures pleines
    cr.new_path(); cr.move_to(x0, y0); cr.set_source_rgb(*clair); PangoCairo.show_layout(cr, hh)
    # minutes en contour
    cr.new_path(); cr.save(); cr.translate(x0, y0 + pas); cr.move_to(0, 0); PangoCairo.layout_path(cr, mm)
    cr.set_source_rgb(*clair); cr.set_line_width(3.6); cr.stroke(); cr.restore()
    # jour écrit, à la verticale, À CÔTÉ des chiffres, centré sur les deux lignes
    j = layout(cr, JOURS[t.tm_wday], "Yellowtail", JOUR)
    lj, _ = j.get_pixel_extents()                           # encre réelle du mot (pas la boîte de ligne, trop large)
    haut_chiffres = pas + lm.y + lm.height - lh.y
    cx = 6 + larg + ECART + lj.height / 2
    cy = 4 + haut_chiffres / 2
    cr.save(); cr.translate(cx, cy); cr.rotate(-1.5707963)
    px, py = -lj.x - lj.width / 2, -lj.y - lj.height / 2          # centre de l'encre du mot sur (cx, cy)
    cr.move_to(px + 2, py + 2); cr.set_source_rgba(0, 0, 0, 0.30); PangoCairo.show_layout(cr, j)
    cr.move_to(px, py); cr.set_source_rgb(*acc); PangoCairo.show_layout(cr, j)
    cr.restore()
    # date en petit, sous les chiffres, même bord gauche
    d = layout(cr, f"{JOURS[t.tm_wday]} {t.tm_mday} {MOIS[t.tm_mon - 1]}".upper(), "JetBrains Mono Bold", 13)
    al = Pango.AttrList(); al.insert(Pango.attr_letter_spacing_new(2 * Pango.SCALE)); d.set_attributes(al)
    _, ld = d.get_pixel_extents()
    cr.move_to(6 + 4 - ld.x, 4 + haut_chiffres + 14)
    cr.set_source_rgba(1, 1, 1, 0.85); PangoCairo.show_layout(cr, d)


CACHEE = os.path.expanduser("~/.local/state/horloge-cachee")
RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp")


def tourne():
    try: os.kill(int(open(os.path.join(RUN, "horloge.pid")).read()), 0); return True
    except Exception: return False


def commande(a):
    if a == "cacher":
        open(CACHEE, "w").close()
        if tourne():
            try: os.kill(int(open(os.path.join(RUN, "horloge.pid")).read()), signal.SIGTERM)
            except Exception: pass
    elif a == "montrer":
        try: os.remove(CACHEE)
        except OSError: pass
        if not tourne(): subprocess.Popen(["setsid", "-f", sys.executable, os.path.abspath(__file__)])
    print("cachee" if os.path.exists(CACHEE) else "visible")


def main():
    if len(sys.argv) > 1: return commande(sys.argv[1])
    if os.path.exists(CACHEE): return                      # masquée dans le tiroir de la barre
    verrou = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "horloge.lock"), "w")
    pidf = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "horloge.pid")
    try: fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:          # déjà affichée → on la ferme (bascule)
        try: os.kill(int(open(pidf).read()), signal.SIGTERM)
        except Exception: pass
        return
    open(pidf, "w").write(str(os.getpid()))
    w = Gtk.Window(title="Horloge"); w.set_decorated(False); w.set_size_request(L, H)
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    try:
        gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
        LS.init_for_window(w); LS.set_namespace(w, "horloge"); LS.set_layer(w, LS.Layer.BOTTOM)
        LS.set_anchor(w, LS.Edge.TOP, True); LS.set_anchor(w, LS.Edge.LEFT, True)
        LS.set_margin(w, LS.Edge.TOP, HAUT); LS.set_margin(w, LS.Edge.LEFT, GAUCHE)
        LS.set_keyboard_mode(w, LS.KeyboardMode.NONE); LS.set_exclusive_zone(w, -1)
    except (ValueError, ImportError):
        pass
    z = Gtk.DrawingArea(); z.connect("draw", dessiner); w.add(z)
    w.connect("realize", lambda *_: w.input_shape_combine_region(cairo.Region()))   # les clics passent au travers
    w.connect("destroy", Gtk.main_quit)
    signal.signal(signal.SIGTERM, lambda *_: GLib.idle_add(Gtk.main_quit))
    etat = {"min": None}

    def tic():
        m = time.strftime("%H%M%d")
        if m != etat["min"]: etat["min"] = m; z.queue_draw()
        return True
    GLib.timeout_add_seconds(1, tic)
    w.show_all(); Gtk.main()


if __name__ == "__main__":
    main()
