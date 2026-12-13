#!/usr/bin/env python3
"""🧩 HudFenetre : base commune des fenêtres au style « poste de contrôle » HUD (le même que le Bureau, Super+Z).
   En-tête SICA / STATUS · grand mot en haut à droite + kanji (couleur Cava) · contenu qui défile · cartes numérotées.
   Utilisé par IAPoste.py (Super+Alt+I) et TraduirePoste.py (Super+Ctrl+T). Le style vient de Bureau.CSS (une seule source)."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL

CSS_EN_PLUS = """
.reponse { background-color: alpha(#000000,0.22); border: 1px solid #2b2e38; border-radius: 4px; padding: 10px 12px; }
label.reponse-txt { color: #ecedf2; font-size: 13px; }
label.cite { color: #8d92a3; font-size: 12px; border-left: 2px solid #c678dd; padding-left: 10px; }
entry.champ, textview.champ, textview.champ text { background-color: #0d0e12; color: #ecedf2; }
entry.champ { border: 1px solid #2b2e38; border-radius: 4px; padding: 8px 10px; }
.champ-cadre { border: 1px solid #2b2e38; border-radius: 4px; background-color: #0d0e12; padding: 6px; }
button.plein { background-color: #c678dd; border-color: #c678dd; background-image: none; border-radius: 4px; padding: 4px 12px; box-shadow: none; }
button.plein label { color: #1b1029; font-weight: bold; }
label.attention { color: #8d92a3; font-size: 11px; }
"""


def lancer(*cmd):
    """lancer(["prog", "arg"]) ou lancer("prog", "arg") : les deux formes marchent (bug du 19/11 : la 2e ne lançait rien)"""
    if len(cmd) == 1 and isinstance(cmd[0], (list, tuple)): cmd = cmd[0]
    subprocess.Popen(list(cmd), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Hud(Gtk.Window):
    def __init__(self, titre, mot, kanji, statut="", aide=None, taille=(1040, 680)):
        super().__init__(title=titre)
        try:
            import Bureau, CouleurCava
            css = CouleurCava.teinter(Bureau.CSS + CSS_EN_PLUS); self.ACC = CouleurCava._couleurs()[0]
        except Exception:
            import Bureau; css = Bureau.CSS + CSS_EN_PLUS; self.ACC = "#c678dd"
        p = Gtk.CssProvider(); p.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.set_default_size(*taille); self.cls(self, "hud")
        self.connect("key-press-event", lambda _w, e: (self.close(), True)[1] if e.keyval == Gdk.KEY_Escape else False)
        self.connect("destroy", Gtk.main_quit)
        racine = Gtk.Box(orientation=V); self.add(racine)
        # en-tête
        haut = self.cls(Gtk.Box(spacing=12), "haut"); racine.pack_start(haut, False, False, 0)
        m = Gtk.Label(); m.set_markup(f"SIC<span foreground='{self.ACC}'>A</span>"); self.cls(m, "marque"); haut.pack_start(m, False, False, 0)
        self.statut = self.lbl(statut, "etat-h"); self.statut.set_ellipsize(Pango.EllipsizeMode.END); haut.pack_start(self.statut, True, True, 0)
        b = self.cls(Gtk.Button(label="✕"), "petit"); b.connect("clicked", lambda *_: self.close()); haut.pack_end(b, False, False, 0)
        if aide:
            b = self.cls(Gtk.Button(label="❓"), "petit"); b.set_tooltip_text("Comment ça marche ?"); b.connect("clicked", lambda *_: lancer(["python3", os.path.join(HERE, "Guide.py"), aide]))
            haut.pack_end(b, False, False, 0)
        # décor (grand mot + kanji) derrière le contenu qui défile
        ov = Gtk.Overlay(); racine.pack_start(ov, True, True, 0); ov.add(Gtk.Box())
        g = self.lbl(mot, "geant"); g.set_halign(Gtk.Align.END); g.set_valign(Gtk.Align.START); g.set_margin_top(4); g.set_margin_end(14)
        k = self.lbl("\n".join(kanji), "kanji"); k.set_halign(Gtk.Align.END); k.set_valign(Gtk.Align.CENTER); k.set_margin_end(18); k.set_justify(Gtk.Justification.CENTER)
        self.geant = g; self.kanji = k
        for w in (g, k): ov.add_overlay(w); ov.set_overlay_pass_through(w, True)
        sc = self.cls(Gtk.ScrolledWindow(), "transparent"); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); ov.add_overlay(sc)
        self.centre = Gtk.Box(orientation=V, spacing=14); self.centre.set_border_width(20); self.centre.set_margin_end(56); sc.add(self.centre)
        self.defile = sc
        if os.environ.get("HUD_DEFILER"):     # test des captures sans clavier : HUD_DEFILER="0.85:3" = descendre de 0,85 écran après 3 s
            f, _, d = os.environ["HUD_DEFILER"].partition(":")
            GLib.timeout_add(int(float(d or 2) * 1000), lambda: (sc.get_vadjustment().set_value(sc.get_vadjustment().get_page_size() * float(f)), False)[1])
        prov = Gtk.CssProvider(); g.get_style_context().add_provider(prov, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        def taille_mot(*_):                       # le grand mot tient dans la moitié droite (comme le Bureau)
            W = ov.get_allocated_width()
            if W > 50:
                px = int(max(48, min(100, 100 * W * 0.40 / max(1, 62 * len(mot)))))
                prov.load_from_data(f"label.geant {{ font-size: {px}px; }}".encode())
            return False
        ov.connect("size-allocate", lambda *_: GLib.idle_add(taille_mot))

    # ── petits outils ──
    @staticmethod
    def cls(w, *c):
        for x in c: w.get_style_context().add_class(x)
        return w

    def lbl(self, t, *c, wrap=False, x=0, select=False):
        l = Gtk.Label(label=t, xalign=x); l.set_line_wrap(wrap)
        if wrap: l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        l.set_selectable(select); return self.cls(l, *c)

    def bouton(self, t, rappel, *c, tip=None):
        b = self.cls(Gtk.Button(label=t), *(c or ("chip",)))
        if tip: b.set_tooltip_text(tip)
        b.connect("clicked", lambda *_: rappel()); return b

    def entete(self, chemin, titre, accent="", tag=""):
        self.centre.pack_start(self.lbl("BUREAU › " + " › ".join(x.upper() for x in chemin), "ariane"), False, False, 0)
        h = Gtk.Box(spacing=12); self.centre.pack_start(h, False, False, 0)
        t = self.lbl("", "h1"); t.set_markup(GLib.markup_escape_text(titre) + (f" <span foreground='{self.ACC}'>{GLib.markup_escape_text(accent)}</span>" if accent else ""))
        h.pack_start(t, False, False, 0)
        if tag: tg = self.lbl(tag, "tag"); tg.set_valign(Gtk.Align.CENTER); h.pack_start(tg, False, False, 0)
        return h

    def etiq(self, t):
        b = Gtk.Box(spacing=10); b.pack_start(self.lbl(t.upper(), "etiq"), False, False, 0)
        l = self.cls(Gtk.Box(), "ligne-etiq"); l.set_valign(Gtk.Align.CENTER); b.pack_start(l, True, True, 0)
        self.centre.pack_start(b, False, False, 0); return b

    def chiffres(self, liste):
        """[(petit tag, valeur, libellé)] → rangée de gros chiffres ; renvoie {tag: label valeur} pour les mettre à jour"""
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_homogeneous(True)
        fb.set_min_children_per_line(2); fb.set_max_children_per_line(4); fb.set_column_spacing(10); fb.set_row_spacing(10)
        vals = {}
        for tg, val, lib in liste:
            c = self.cls(Gtk.Box(spacing=10), "chiffre", "vise"); col = Gtk.Box(orientation=V); c.pack_start(col, True, True, 0)
            v = self.lbl(str(val), "gros"); v.set_ellipsize(Pango.EllipsizeMode.END); col.pack_start(v, False, False, 0)
            col.pack_start(self.lbl(lib, "cl"), False, False, 0); c.pack_end(self.lbl(tg, "small-tag"), False, False, 0)
            fb.add(c); vals[tg] = v
        self.centre.pack_start(fb, False, False, 0); return vals

    def carte(self, n, titre, etat=None, actif=True, meta=""):
        c = self.cls(Gtk.Box(orientation=V, spacing=9), "carte", "vise")
        t = Gtk.Box(spacing=8); c.pack_start(t, False, False, 0)
        if n: t.pack_start(self.lbl(f"{n:02d}", "num"), False, False, 0)
        t.pack_start(self.lbl(titre, "ct", wrap=True), True, True, 0)
        c.etat = self.lbl("", "pt-on"); t.pack_end(c.etat, False, False, 0)
        if etat is not None: self.etat_carte(c, etat, actif)
        if meta: c.meta = self.lbl(meta, "meta"); c.meta.set_line_wrap(True)
        return c

    def etat_carte(self, c, texte, actif=True):
        c.etat.set_text(("● " if actif else "○ ") + texte if texte else "")
        ctx = c.etat.get_style_context(); ctx.remove_class("pt-on"); ctx.remove_class("pt-off"); ctx.add_class("pt-on" if actif else "pt-off")

    @staticmethod
    def fin(c):
        if getattr(c, "meta", None): c.pack_end(c.meta, False, False, 0)
        return c

    def grille(self, elements, mini=260, meme_hauteur=True, colonnes=1):
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_homogeneous(meme_hauteur); fb.set_valign(Gtk.Align.START)
        fb.set_min_children_per_line(colonnes); fb.set_max_children_per_line(max(4, colonnes)); fb.set_column_spacing(10); fb.set_row_spacing(10)
        for e in elements: e.set_size_request(mini, -1); fb.add(e)
        return fb

    def chips(self, options, actif, rappel):
        """options [(valeur, texte)] → pastilles, une seule allumée ; rappel(valeur) ; renvoie la boîte (avec .choisir(v))"""
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_column_spacing(4); fb.set_row_spacing(4)
        fb.set_max_children_per_line(30); fb.set_min_children_per_line(1); btns = {}
        def allumer(v):
            for k, b in btns.items(): (b.get_style_context().add_class if k == v else b.get_style_context().remove_class)("on")
        def clic(v): allumer(v); rappel(v)
        for v, t in options:
            b = self.cls(Gtk.Button(label=t), "chip", *(("on",) if v == actif else ())); b.connect("clicked", lambda _b, v=v: clic(v)); fb.add(b); btns[v] = b
        fb.choisir = allumer; return fb

    def rangee(self, *boutons):
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_column_spacing(6); fb.set_row_spacing(6)
        fb.set_max_children_per_line(10); fb.set_min_children_per_line(1)
        for b in boutons: fb.add(b)
        return fb

    def interrupteur(self, c, texte, actif, rappel):
        l = Gtk.Box(spacing=6); l.pack_start(self.lbl(texte, "cd"), True, True, 0)
        sw = Gtk.Switch(); sw.set_active(actif); sw.set_valign(Gtk.Align.CENTER); sw.connect("notify::active", lambda w, _p: rappel(w.get_active()))
        l.pack_end(sw, False, False, 0); c.pack_start(l, False, False, 0); return sw
