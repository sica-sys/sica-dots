#!/usr/bin/env python3
"""🎨 StyleSica : l'habillage de Super+Z (sans kanji) pour les autres fenêtres (01/12, maquettes validées par Sica).
   Fond d'écran flouté-assombri dans la fenêtre, bord fin couleur Cava, coins arrondis, en-tête « SICA » + titre + statut,
   fil d'Ariane « A › B » avec un grand mot pâle à droite, cartes arrondies, pied « PALETTE · CAVA · #xxxxxx ».
   Utilisé par Tiroir.py (🧩) et UsageClaude.py (✳).
       import StyleSica as SS
       css = SS.css()                                   # à ajouter APRÈS le CSS de la fenêtre
       SS.peindre(boite_racine)                         # fond d'écran + voile + bord
       tete, statut, boutons = SS.entete("🧩 BARRE")    # statut = Gtk.Label (markup), boutons = Gtk.Box pour ✕, 🔄…
       SS.fil("BARRE › ÉLÉMENTS", "BARRE") ; SS.pied("clic = …")"""
import os, math
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf

FOND = os.path.expanduser("~/.config/hypr/wallpaper_effects/.wallpaper_modified")
RAYON = 14
_CACHE = {}


def accent():
    try:
        import CouleurCava; return tuple(x / 255 for x in CouleurCava.accent())
    except Exception:
        return (0.44, 0.50, 0.70)


def hexa():
    r, g, b = (int(c * 255) for c in accent()); return f"#{r:02X}{g:02X}{b:02X}"


def css():
    a = hexa()
    return f"""
.sica-tete {{ border-bottom: 1px solid alpha(white, 0.08); padding: 10px 12px; }}
label.sica-logo {{ font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 13px; letter-spacing: 4px; color: #ecedf2; }}
label.sica-a {{ font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 13px; color: {a}; }}
label.sica-titre {{ font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 14px; letter-spacing: 1px; color: #ecedf2; }}
label.sica-statut {{ font-family: "JetBrains Mono", monospace; font-size: 10.5px; color: #8d92a3; }}
label.sica-fil {{ font-family: "JetBrains Mono", monospace; font-size: 10.5px; color: #8d92a3; letter-spacing: 1px; }}
label.sica-grand {{ font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 40px; letter-spacing: 3px; color: alpha(white, 0.06); }}
.sica-pied {{ border-top: 1px solid alpha(white, 0.08); padding: 7px 12px; }}
label.sica-pied {{ font-family: "JetBrains Mono", monospace; font-size: 10px; color: #8d92a3; letter-spacing: 1px; }}
.sica-carte {{ border: 1px solid #2b2e38; background-color: alpha(#1a1c23, 0.80); border-radius: 12px; padding: 10px 12px; }}
button.sica-x {{ background-image: none; background-color: alpha(#1a1c23, 0.85); color: #ecedf2; border: 1px solid #2b2e38;
  border-radius: 10px; box-shadow: none; padding: 2px 10px; min-height: 0; }}
button.sica-x:hover {{ border-color: {a}; background-color: alpha({a}, 0.16); }}
"""


def _fond(w, h):
    cle = (w, h)
    if cle not in _CACHE:
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(FOND); k = max(w / pb.get_width(), h / pb.get_height())
            _CACHE.clear(); _CACHE[cle] = pb.scale_simple(max(1, int(pb.get_width() * k)), max(1, int(pb.get_height() * k)), GdkPixbuf.InterpType.BILINEAR)
        except Exception:
            _CACHE[cle] = None
    return _CACHE[cle]


def _arrondi(cr, w, h, r=RAYON, soude=False):
    """soude=True : haut carré (menu soudé à la barre, voir deroulant.souder)"""
    cr.new_sub_path()
    if soude: cr.move_to(0, 0); cr.line_to(w, 0)
    else: cr.arc(w - r, r, r, -math.pi / 2, 0)
    cr.arc(w - r, h - r, r, 0, math.pi / 2); cr.arc(r, h - r, r, math.pi / 2, math.pi)
    if not soude: cr.arc(r, r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def peindre(boite):
    """dessine sous les enfants de `boite` : fond d'écran (couvrant), voile sombre, bord fin Cava, coins arrondis"""
    acc = accent()

    def dessin(wd, cr):
        W, H = wd.get_allocated_width(), wd.get_allocated_height()
        so = wd.get_style_context().has_class("sica-soude")
        cr.save(); _arrondi(cr, W - 1, H - 1, soude=so); cr.clip()
        pb = _fond(W, H)
        if pb:
            Gdk.cairo_set_source_pixbuf(cr, pb, (W - pb.get_width()) / 2, (H - pb.get_height()) / 2); cr.paint()
        cr.set_source_rgba(0.075, 0.078, 0.098, 0.88); cr.paint(); cr.restore()
        cr.save(); cr.translate(0.5, 0.5)
        if so:                                      # soudé : pas de trait en haut, il touche la barre
            r = RAYON; cr.move_to(0, -1); cr.line_to(0, H - 1 - r); cr.arc_negative(r, H - 1 - r, r, math.pi, math.pi / 2)
            cr.line_to(W - 1 - r, H - 1); cr.arc_negative(W - 1 - r, H - 1 - r, r, math.pi / 2, 0); cr.line_to(W - 1, -1)
        else: _arrondi(cr, W - 1, H - 1)
        cr.set_source_rgba(*acc, 0.55); cr.set_line_width(1); cr.stroke(); cr.restore()
        return False
    boite.connect("draw", dessin)
    boite.set_app_paintable(True) if hasattr(boite, "set_app_paintable") else None


def _cls(x, *c):
    for k in c: x.get_style_context().add_class(k)
    return x


def entete(titre):
    """→ (boîte, label statut, boîte des boutons)"""
    h = _cls(Gtk.Box(spacing=10), "sica-tete")
    lg = Gtk.Box(); lg.pack_start(_cls(Gtk.Label(label="SIC"), "sica-logo"), False, False, 0); lg.pack_start(_cls(Gtk.Label(label="A"), "sica-a"), False, False, 0)
    h.pack_start(lg, False, False, 0)
    t = _cls(Gtk.Label(label=titre, xalign=0), "sica-titre"); h.pack_start(t, True, True, 0)
    st = _cls(Gtk.Label(xalign=1), "sica-statut"); st.set_use_markup(True); st.set_ellipsize(3); h.pack_start(st, False, False, 0)
    bt = Gtk.Box(spacing=6); h.pack_start(bt, False, False, 0)
    return h, st, bt


def bouton(texte, info=""):
    b = _cls(Gtk.Button(label=texte), "sica-x")
    if info: b.set_tooltip_text(info)
    return b


def fil(texte, grand=""):
    """fil d'Ariane à gauche + grand mot pâle à droite (comme « RECHERCHE » dans Super+Z)"""
    ov = Gtk.Overlay()
    f = _cls(Gtk.Label(label=texte, xalign=0, valign=Gtk.Align.START), "sica-fil"); f.set_size_request(-1, 26); ov.add(f)
    if grand:
        g = _cls(Gtk.Label(label=grand, halign=Gtk.Align.END, valign=Gtk.Align.START), "sica-grand"); ov.add_overlay(g); ov.set_overlay_pass_through(g, True)
    ov.fil = f
    return ov


def pied(texte):
    p = _cls(Gtk.Box(), "sica-pied")
    t = _cls(Gtk.Label(label=texte, xalign=0), "sica-pied"); t.set_ellipsize(3); t.set_width_chars(4)   # ne pousse jamais la largeur de la fenêtre
    p.pack_start(t, True, True, 0)
    p.pack_end(_cls(Gtk.Label(label=f"PALETTE · CAVA · {hexa()}"), "sica-pied"), False, False, 0)
    return p


def carte(orientation=Gtk.Orientation.VERTICAL, spacing=8):
    return _cls(Gtk.Box(orientation=orientation, spacing=spacing), "sica-carte")
