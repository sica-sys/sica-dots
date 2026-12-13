#!/usr/bin/env python3
"""🧊 VerreFenetre : base commune des fenêtres « verre dépoli » (13/12, maquettes validées par Sica) :
   Notes (Super+O), IA locale (Super+Alt+I), Épingles (Super+Alt+P), Détourer.
   Fond sombre transparent avec des taches de couleur floues (couleur Cava + rose + violet), plaques de verre à coins très arrondis,
   texte Inter, petites touches de clavier dessinées. Le flou vient de Hyprland (règle perso-verre, opacité 0.88)."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
AZERTY = ["ampersand", "eacute", "quotedbl", "apostrophe", "parenleft", "minus", "egrave", "underscore", "ccedilla"]

CSS = """
window.verre { background-color: alpha(#0b0c15, 0.95); color: #eef1fa; font-family: "Inter", sans-serif; font-size: 13.5px;
  background-image: radial-gradient(ellipse at 10% 15%, alpha(@ACC, 0.22), transparent 45%),
                    radial-gradient(ellipse at 92% 20%, alpha(#ff4f8b, 0.20), transparent 45%),
                    radial-gradient(ellipse at 50% 115%, alpha(#7a5aff, 0.28), transparent 55%); }
.plaque { background-color: alpha(white, 0.07); border: 1px solid alpha(white, 0.16); border-radius: 22px;
  box-shadow: inset 0 1px alpha(white, 0.16); padding: 12px 14px; }
.plaque.on, button.plaque.on { background-color: alpha(@ACC, 0.24); border-color: alpha(@ACC, 0.85); }
.pilule { border-radius: 999px; padding: 4px 16px; }
label.titre { font-weight: 800; font-size: 22px; color: white; }
label.nom { font-weight: 700; font-size: 14px; color: white; }
label.t { font-weight: 600; font-size: 11px; color: alpha(white, 0.6); letter-spacing: 1px; }
label.doux { color: alpha(white, 0.6); font-size: 12px; }
label.grand { font-size: 15px; color: #f4f6fc; }
label.ok { color: #5cff9d; }
label.kbd { font-weight: 600; font-size: 10.5px; color: white; background-color: alpha(white, 0.13); border: 1px solid alpha(white, 0.35);
  border-bottom-width: 2px; border-radius: 7px; padding: 0 6px; }
label.aide { color: alpha(white, 0.55); font-size: 11.5px; }
button { background-image: none; box-shadow: none; text-shadow: none; }
button.p { background-color: alpha(white, 0.07); border: 1px solid alpha(white, 0.20); border-radius: 999px; padding: 2px 12px; color: #e9ecf7; }
button.p label { color: #e9ecf7; font-size: 12px; }
button.p:hover, button.ic:hover, button.ligne:hover { background-color: alpha(white, 0.13); border-color: alpha(@ACC, 0.7); }
button.p.on { background-color: alpha(@ACC, 0.28); border-color: alpha(@ACC, 0.85); }
button.p.plein { background-color: @ACC; border-color: @ACC; } button.p.plein label { color: @TXT; font-weight: 700; }
button.ic { background-color: transparent; border: 1px solid transparent; border-radius: 18px; padding: 6px; min-width: 40px; min-height: 40px; }
button.ic label { font-size: 22px; }
button.ic.on { background-color: alpha(@ACC, 0.28); border-color: alpha(@ACC, 0.85); }
button.ligne { background-color: transparent; border: 1px solid transparent; border-radius: 12px; padding: 4px 10px; }
button.ligne.on { background-color: alpha(@ACC, 0.22); border-color: alpha(@ACC, 0.7); }
button.ferme { background-color: alpha(white, 0.08); border: 1px solid alpha(white, 0.18); border-radius: 999px; padding: 0 9px; min-height: 22px; }
entry.nu, entry.nu:focus { background-color: transparent; background-image: none; border: none; box-shadow: none; color: white; font-size: 15px; padding: 4px 2px; caret-color: @ACC; }
textview.nu, textview.nu text { background-color: transparent; color: #f4f6fc; font-size: 15px; caret-color: @ACC; }
scrolledwindow, viewport, list, row { background-color: transparent; background-image: none; }
scale trough { background-color: alpha(white, 0.15); border-radius: 999px; min-height: 4px; } scale highlight { background-color: @ACC; border-radius: 999px; }
scale slider { background-color: white; border-radius: 999px; min-width: 14px; min-height: 14px; border: none; }
tooltip { border-radius: 10px; }
"""


def couleurs():
    try:
        import CouleurCava; return CouleurCava._couleurs()
    except Exception: return ("#2fd6c8", "#101018")


def chiffre(e):
    """touche du haut 1…9 → 0…8, en AZERTY (& é " …) comme en QWERTY ; sinon None"""
    nom = Gdk.keyval_name(e.keyval) or ""
    if nom in AZERTY: return AZERTY.index(nom)
    if len(nom) == 1 and nom in "123456789": return int(nom) - 1
    if 10 <= e.hardware_keycode <= 18: return e.hardware_keycode - 10
    return None


def lancer(*cmd):
    if len(cmd) == 1 and isinstance(cmd[0], (list, tuple)): cmd = cmd[0]
    subprocess.Popen(list(cmd), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Verre(Gtk.Window):
    def __init__(self, titre, icone, raccourci, taille=(1000, 680), css_en_plus=""):
        super().__init__(title=titre)
        self.ACC, self.TXT = couleurs()
        p = Gtk.CssProvider(); p.load_from_data((CSS + css_en_plus).replace("@ACC", self.ACC).replace("@TXT", self.TXT).encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        vis = self.get_screen().get_rgba_visual()
        if vis: self.set_visual(vis)
        self.set_default_size(*taille); self.cls(self, "verre")
        self.connect("destroy", Gtk.main_quit)
        r = Gtk.Box(orientation=V, spacing=12); r.set_border_width(16); self.add(r)
        haut = Gtk.Box(spacing=10); r.pack_start(haut, False, False, 0)
        haut.pack_start(self.lbl(f"{icone}  {titre}", "nom"), False, False, 0)
        haut.pack_start(self.lbl(raccourci, "doux"), False, False, 0)
        self.statut = self.lbl("", "doux"); self.statut.set_ellipsize(Pango.EllipsizeMode.END); haut.pack_start(self.statut, True, True, 8)
        b = self.cls(Gtk.Button(label="✕"), "ferme"); b.set_tooltip_text("Fermer (Échap)"); b.connect("clicked", lambda *_: self.close()); haut.pack_end(b, False, False, 0)
        self.corps = Gtk.Box(spacing=16); r.pack_start(self.corps, True, True, 0)
        self.pied = Gtk.Box(spacing=4); self.pied.set_halign(Gtk.Align.CENTER); r.pack_end(self.pied, False, False, 0)

    # ── petits outils ──
    @staticmethod
    def cls(w, *c):
        for x in c: w.get_style_context().add_class(x)
        return w

    def lbl(self, t, *c, wrap=False, x=0.0, markup=False):
        l = Gtk.Label(xalign=x)
        (l.set_markup if markup else l.set_text)(t)
        if wrap: l.set_line_wrap(True); l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR); l.set_max_width_chars(40)
        return self.cls(l, *c)

    def plaque(self, orient=V, spacing=8, *c):
        return self.cls(Gtk.Box(orientation=orient, spacing=spacing), "plaque", *c)

    def bouton(self, t, f, *c, tip=None):
        b = self.cls(Gtk.Button(label=t), *(c or ("p",)))
        if tip: b.set_tooltip_text(tip)
        b.connect("clicked", lambda *_: f()); return b

    def kbd(self, t): return self.lbl(t, "kbd")

    def aide(self, morceaux):
        """bas de fenêtre : [("Ctrl+N", "nouvelle"), …] → touches dessinées + texte"""
        for i, (k, t) in enumerate(morceaux):
            if i: self.pied.pack_start(self.lbl("·", "aide"), False, False, 4)
            for j, x in enumerate(k.split("+")):
                if j: self.pied.pack_start(self.lbl("+", "aide"), False, False, 0)
                self.pied.pack_start(self.kbd(x), False, False, 0)
            self.pied.pack_start(self.lbl(" " + t, "aide"), False, False, 0)

    def dire(self, t, ok=False):
        self.statut.set_markup(f"<span foreground='#5cff9d'>{GLib.markup_escape_text(t)}</span>" if ok else GLib.markup_escape_text(t))

    @staticmethod
    def on(w, oui):
        (w.get_style_context().add_class if oui else w.get_style_context().remove_class)("on")
