#!/usr/bin/env python3
"""🌫️ Une zone floue en direct (lancée par Flou.sh) : FlouZone.py X Y L H
Fenêtre presque transparente, sans bordure, épinglée, que les clics traversent : Hyprland floute ce qu'il y a derrière
(même mécanisme que Hyprview). Visible aussi dans les enregistrements. Si le flou de Hyprland est coupé, la zone devient opaque."""
import os, sys, json, subprocess, gi, cairo
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
GLib.set_prgname("flou-zone")
x, y, l, h = (int(float(v)) for v in sys.argv[1:5])

def flou_actif():
    try: return json.loads(subprocess.run(["hyprctl", "getoption", "decoration:blur:enabled", "-j"], capture_output=True, text=True).stdout).get("int", 1) != 0
    except Exception: return True
alpha = 0.06 if flou_actif() else 0.97          # flou coupé (Super+Alt+O) → cache opaque, pour ne rien laisser lire

css = f"window {{ background-color: rgba(24, 22, 34, {alpha}); }}".encode()
p = Gtk.CssProvider(); p.load_from_data(css)
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
w = Gtk.Window(title="flou-zone"); w.set_decorated(False); w.set_default_size(l, h); w.set_accept_focus(False)
v = w.get_screen().get_rgba_visual()
if v: w.set_visual(v)
w.set_app_paintable(False)
w.connect("destroy", Gtk.main_quit)
def placer(*_):
    w.input_shape_combine_region(cairo.Region())      # les clics passent à travers
    pid = os.getpid()
    subprocess.run(["hyprctl", "--batch", f"dispatch resizewindowpixel exact {l} {h},pid:{pid} ; dispatch movewindowpixel exact {x} {y},pid:{pid}"],
                   capture_output=True)
    return False
w.connect("map", lambda *_: GLib.timeout_add(120, placer))
w.show_all()
Gtk.main()
