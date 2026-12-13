#!/usr/bin/env python3
# Grand titre par-dessus l'écran pendant les démos vidéo. Le texte et le style peuvent être changés dans le Studio SICA → « Titres des démos » (Titres.py).
# Usage : DemoTitre.py "Titre" ["sous-titre"] [durée en s] [--clip FICHIER.sh]   → un titre (remplacé par le tien s'il existe)
#         DemoTitre.py --ajouts FICHIER.sh                                       → les titres que tu as ajoutés à ce clip, l'un après l'autre
#         DemoTitre.py --avant                                                   → affiche ce qui passe avant la démo (compte, rien ou le chemin d'une intro)
#         DemoTitre.py --essai "Titre" "sous" durée fx couleur position          → un essai direct (sans fichier)
import os, sys, time
import gi, cairo
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
try:
    gi.require_version('GtkLayerShell', '0.1'); from gi.repository import GtkLayerShell; LS = True
except Exception:
    LS = False
U = os.path.expanduser('~/.config/hypr/UserScripts'); D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, U); sys.path.insert(0, D)
import Titres
try:
    from CavaLiquide import conf, palette, hexrgb
    CS = palette(conf(), pour_waybar=True) or [hexrgb('#c678dd')]
except Exception:
    CS = [(0.78, 0.47, 0.87)]


def montrer(titre, sous, duree, s):
    t0 = time.time()
    win = Gtk.Window(title='demo-titre')
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.set_app_paintable(True)
    if LS:
        GtkLayerShell.init_for_window(win); GtkLayerShell.set_namespace(win, 'demo-titre')
        GtkLayerShell.set_layer(win, GtkLayerShell.Layer.OVERLAY)
        for e in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM, GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
            GtkLayerShell.set_anchor(win, e, True)
        GtkLayerShell.set_exclusive_zone(win, -1)
        try: GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.NONE)
        except Exception: pass
    area = Gtk.DrawingArea(); win.add(area)

    def dessin(w_, cr):
        w, h = w_.get_allocated_width(), w_.get_allocated_height()
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
        Titres.dessiner(cr, w, h, time.time() - t0, duree, titre, sous, s, CS)

    def tick():
        area.queue_draw()
        if time.time() - t0 > duree: win.destroy(); Gtk.main_quit(); return False
        return True

    area.connect('draw', dessin); win.show_all()
    try: win.get_window().input_shape_combine_region(cairo.Region(), 0, 0)    # les clics passent à travers
    except Exception: pass
    GLib.timeout_add(16, tick); Gtk.main()


a = sys.argv[1:]
if a[:1] == ['--avant']:
    av = Titres.charger().get('avant', 'compte')
    print(av if av in ('compte', 'rien') or os.path.isfile(av) else 'compte')
elif a[:1] == ['--ajouts']:
    c = Titres.charger()
    for x in c['ajouts'].get(a[1] if a[1:] else '', []):
        if not (x.get('titre') or x.get('sous')): continue
        s = Titres.style(c, x.get('style')); montrer(x.get('titre', ''), x.get('sous', ''), float(s.get('duree') or 2.5), s)
elif a[:1] == ['--essai']:
    t, so, du, fx, co, po = (a[1:] + ['', '', '2.5', 'glisse', 'cava', 'centre'][len(a[1:]):])[:6]
    montrer(t, so, float(du), {'fx': fx, 'couleur': co, 'position': po})
else:
    clip = ''
    if '--clip' in a: i = a.index('--clip'); clip = a[i + 1] if i + 1 < len(a) else ''; a = a[:i] + a[i + 2:]
    titre = a[0] if a else ''; sous = a[1] if len(a) > 1 else ''
    duree = float(a[2]) if len(a) > 2 else 2.5
    titre, sous, duree, s = Titres.resoudre(clip, titre, sous, duree)
    montrer(titre, sous, duree, s)
