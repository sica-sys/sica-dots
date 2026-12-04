#!/usr/bin/env python3
"""🌤️ Météo « Premium & immersif » (maquette validée par Sica le 27/11/2026, cahier des charges ChatGPT, style 3) :
menu déroulant sous la pastille météo de la Waybar (clic) · aussi depuis l'accueil de Super+Z.
   Aperçu      : grande scène (ciel aux vraies couleurs de l'heure, soleil ou lune à leur place, nuages, toits),
                 température, ressenti, 4 cartes (humidité, vent, pression, UV), heures (courbe) / 7 jours, lever, coucher, lune
   Prévisions  : les 7 jours en détail et les 24 prochaines heures
   Cartes / Radar pluie / Alertes : ouvrent les bons sites (Open-Meteo ne fournit ni radar ni vigilance officielle)
   Air & UV    : qualité de l'air (indice européen, particules, ozone, NO₂) et UV
   Favoris     : tes villes, un clic = la choisir · Paramètres : chercher une ville
Données : Meteo.py (Open-Meteo, sans clé, même cache que la pastille). Couleur d'accent = couleur Cava. Re-lancer = fermer."""
import os, sys, json, threading, subprocess, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("meteo-poste"): sys.exit(0)
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib
import Meteo, meteo_dessin as MD

LARGEUR, HAUTEUR = 1000, 760
JOURS = ["Lun.", "Mar.", "Mer.", "Jeu.", "Ven.", "Sam.", "Dim."]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

CSS = """
window.meteo { background-color: alpha(#050408,0.97); }
.mt-fond { border: 1px solid alpha(white,0.08); border-radius: 16px; background-color: #050408; }
.mt-side { background-color: alpha(black,0.35); border-right: 1px solid alpha(white,0.08); padding: 14px 10px; }
label.mt-logo { color: white; font-weight: 600; font-size: 14px; }
button.mt-nav { background-image: none; background-color: transparent; border: none; box-shadow: none; border-radius: 10px; padding: 8px 10px; }
button.mt-nav label { color: #b9b5c8; font-size: 12.5px; }
button.mt-nav:hover { background-color: alpha(white,0.04); }
button.mt-nav.on { background-color: alpha(#c678dd,0.35); box-shadow: inset 0 0 0 1px alpha(#c678dd,0.45); }
button.mt-nav.on label { color: white; }
.mt-panneau { background-color: alpha(black,0.6); border: 1px solid alpha(white,0.08); border-radius: 14px; padding: 12px 14px; }
label.mt-titre { color: white; font-weight: 600; font-size: 13.5px; }
label.mt-gros { color: white; font-size: 17px; font-weight: 600; }
button.mt-onglet { background-image: none; background-color: transparent; border: none; box-shadow: none; border-radius: 9px; padding: 4px 14px; }
button.mt-onglet label { color: #b9b5c8; } button.mt-onglet.on { background-color: #c678dd; } button.mt-onglet.on label { color: #1b1029; font-weight: 600; }
button.mt-btn { background-image: none; background-color: alpha(white,0.04); border: 1px solid alpha(white,0.08); border-radius: 10px; box-shadow: none; padding: 5px 12px; }
button.mt-btn label { color: white; } button.mt-btn:hover { border-color: alpha(#c678dd,0.6); }
.mt-jour { background-color: alpha(white,0.025); border: 1px solid alpha(white,0.08); border-radius: 12px; padding: 8px 4px; }
.mt-jour.mt-auj { background-color: alpha(#c678dd,0.14); border-color: alpha(#c678dd,0.45); }
label.mt-ma { color: white; font-weight: 600; } label.mt-mi { color: #b9b5c8; }
label.mt-pied { color: #7d7891; font-size: 11px; } label.mt-ok { color: #5fd38d; font-size: 11px; } label.mt-ko { color: #f2b45c; font-size: 11px; }
entry.mt-champ { background-color: alpha(black,0.5); color: white; border: 1px solid alpha(white,0.12); border-radius: 10px; padding: 8px 10px; }
entry.mt-champ:focus { border-color: #c678dd; }
label.mt-temp.mt-temp-xl { font-size: 84px; }
"""


def cls(w, *k):
    for x in k: w.get_style_context().add_class(x)
    return w


def lbl(t, *k, x=0, wrap=False):
    l = Gtk.Label(label=t, xalign=x); l.set_line_wrap(wrap); return cls(l, *k)


def dessin(l, h, f):
    z = Gtk.DrawingArea(); z.set_size_request(l, h)
    z.connect("draw", lambda w, cr: f(cr, w.get_allocated_width(), w.get_allocated_height())); return z


def trait(nom):
    """icônes au trait de la barre latérale et des cartes (une seule famille, fine, monochrome)"""
    import math
    def f(cr, W, H):
        cr.set_source_rgba(*COUL_ICONE); cr.set_line_width(1.6); cr.set_line_cap(1); cr.set_line_join(1)
        s = min(W, H) / 24; cr.translate((W - 24 * s) / 2, (H - 24 * s) / 2); cr.scale(s, s)
        if nom == "apercu": cr.move_to(3, 11); cr.line_to(12, 4); cr.line_to(21, 11); cr.line_to(21, 20); cr.line_to(3, 20); cr.close_path(); cr.stroke()
        elif nom == "previsions": cr.rectangle(3, 5, 18, 15); cr.stroke(); cr.move_to(3, 10); cr.line_to(21, 10); cr.move_to(8, 3); cr.line_to(8, 7); cr.move_to(16, 3); cr.line_to(16, 7); cr.stroke()
        elif nom == "cartes": cr.move_to(9, 4); cr.line_to(3, 6); cr.line_to(3, 20); cr.line_to(9, 18); cr.line_to(15, 20); cr.line_to(21, 18); cr.line_to(21, 4); cr.line_to(15, 6); cr.close_path(); cr.stroke(); cr.move_to(9, 4); cr.line_to(9, 18); cr.move_to(15, 6); cr.line_to(15, 20); cr.stroke()
        elif nom == "radar": cr.arc(12, 12, 9, 0, 6.29); cr.stroke(); cr.arc(12, 12, 5, 0, 6.29); cr.stroke(); cr.move_to(12, 12); cr.line_to(18, 6); cr.stroke()
        elif nom in ("air", "vent"): cr.move_to(3, 9); cr.line_to(15, 9); cr.arc(15, 6, 3, math.pi / 2, -math.pi / 2 + 2 * math.pi); cr.stroke(); cr.move_to(3, 14); cr.line_to(19, 14); cr.arc_negative(19, 17, 3, -math.pi / 2, math.pi / 2); cr.stroke(); cr.move_to(3, 19); cr.line_to(10, 19); cr.stroke()
        elif nom == "alertes": cr.move_to(6, 16); cr.curve_to(6, 5, 18, 5, 18, 16); cr.line_to(20, 17); cr.line_to(4, 17); cr.close_path(); cr.stroke(); cr.arc(12, 19.5, 1.6, 0, 6.29); cr.stroke()
        elif nom == "favoris": cr.move_to(12, 20); cr.curve_to(4, 14, 2, 9, 6, 6); cr.curve_to(9, 4, 11, 6, 12, 8); cr.curve_to(13, 6, 15, 4, 18, 6); cr.curve_to(22, 9, 20, 14, 12, 20); cr.stroke()
        elif nom == "parametres": cr.arc(12, 12, 3, 0, 6.29); cr.stroke(); [ (cr.move_to(12 + 6 * math.cos(a), 12 + 6 * math.sin(a)), cr.line_to(12 + 9 * math.cos(a), 12 + 9 * math.sin(a)), cr.stroke()) for a in [k * math.pi / 4 for k in range(8)] ]
        elif nom == "goutte": cr.move_to(12, 3); cr.curve_to(12, 3, 18, 10, 18, 14); cr.arc(12, 14, 6, 0, math.pi); cr.curve_to(6, 10, 12, 3, 12, 3); cr.stroke()
        elif nom == "pression": cr.arc(12, 13, 8, 0, 6.29); cr.stroke(); cr.move_to(12, 13); cr.line_to(16, 9); cr.stroke()
        elif nom == "uv": cr.arc(12, 12, 4, 0, 6.29); cr.stroke(); [ (cr.move_to(12 + 6.5 * math.cos(a), 12 + 6.5 * math.sin(a)), cr.line_to(12 + 9 * math.cos(a), 12 + 9 * math.sin(a)), cr.stroke()) for a in [k * math.pi / 4 for k in range(8)] ]
    return f


try:
    import CouleurCava; ACC = CouleurCava._couleurs()[0]; css = CouleurCava.teinter(CSS + MD.CSS)
    css = css.replace("border-radius: 4px", "border-radius: 10px")
except Exception: ACC = "#7180b3"; css = CSS + MD.CSS
COUL_ICONE = (*MD.hexa("#c9c4dc"), 1)


class Fenetre(Gtk.Window):
    def __init__(self):
        super().__init__(title="Météo"); GLib.set_prgname("meteo-sica")
        self.set_size_request(LARGEUR, HAUTEUR); self.set_resizable(False)
        deroulant.poser(self, LARGEUR, "meteo-poste")
        v = self.get_screen().get_rgba_visual()
        if v: self.set_visual(v)
        self.set_app_paintable(True); cls(self, "meteo")
        p = Gtk.CssProvider(); p.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.connect("destroy", Gtk.main_quit)
        self.d = None; self.nom = Meteo.lieu()[0]; self.vieille = False; self.mode = "heures"; self.page = "apercu"
        fond = cls(Gtk.Box(), "mt-fond"); self.add(fond)
        # barre latérale
        side = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2), "mt-side"); side.set_size_request(168, -1); fond.pack_start(side, False, False, 0)
        logo = Gtk.Box(spacing=8); logo.set_margin_bottom(14)
        logo.pack_start(dessin(22, 22, lambda cr, W, H: MD.icone(cr, "lune", W / 2, H / 2, 26)), False, False, 0)
        logo.pack_start(lbl("Météo", "mt-logo"), False, False, 0); side.pack_start(logo, False, False, 0)
        self.navs = {}
        for cle, nom in (("apercu", "Aperçu"), ("previsions", "Prévisions"), ("cartes", "Cartes"), ("radar", "Radar pluie"), ("air", "Air & UV"),
                         ("alertes", "Alertes"), ("favoris", "Favoris"), ("parametres", "Paramètres")):
            b = cls(Gtk.Button(), "mt-nav"); bx = Gtk.Box(spacing=10); b.add(bx)
            bx.pack_start(dessin(18, 18, trait(cle)), False, False, 0); bx.pack_start(lbl(nom), False, False, 0)
            b.connect("clicked", lambda _b, k=cle: self.aller(k)); side.pack_start(b, False, False, 0); self.navs[cle] = b
        # zone principale
        droite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); fond.pack_start(droite, True, True, 0)
        barre = Gtk.Box(); barre.set_margin_top(6); barre.set_margin_end(8); droite.pack_start(barre, False, False, 0)
        bx_ = cls(Gtk.Button(label="✕"), "mt-btn"); bx_.set_tooltip_text("Fermer (Échap, ou re-clic sur la pastille)"); bx_.connect("clicked", lambda *_: self.close())
        barre.pack_end(bx_, False, False, 0)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); droite.pack_start(sc, True, True, 0)
        self.centre = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); self.centre.set_border_width(12); sc.add(self.centre)
        self.centre.pack_start(lbl("Chargement de la météo…", "mt-doux"), False, False, 0)
        self.show_all(); self.charger()

    # ── données ──
    def charger(self, forcer=False):
        def run():
            r = Meteo.donnees()
            GLib.idle_add(self.recu, r)
        if not forcer:
            try:
                d = json.load(open(Meteo.CACHE, encoding="utf8")); self.d = d; self.nom = d.get("_lieu", self.nom); self.vieille = True; self.aller(self.page)
            except Exception: pass
        threading.Thread(target=run, daemon=True).start()

    def recu(self, r):
        if r: self.d, self.nom, self.vieille = r
        elif self.d is None:
            self.vider(); self.centre.pack_start(lbl("⚠️ Pas de connexion et aucune météo gardée. Réessaie dans un moment.", "mt-titre", wrap=True), False, False, 0); self.centre.show_all(); return False
        self.aller(self.page); return False

    # ── navigation ──
    def vider(self):
        for c in self.centre.get_children(): c.destroy()

    def aller(self, cle):
        self.page = cle
        for k, b in self.navs.items(): (b.get_style_context().add_class if k == cle else b.get_style_context().remove_class)("on")
        if self.d is None and cle not in ("favoris", "parametres"): return
        self.vider(); getattr(self, "page_" + cle)(); self.centre.show_all()

    def panneau(self, titre=None, aide=None):
        p = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10), "mt-panneau")
        if titre:
            h = Gtk.Box(); p.pack_start(h, False, False, 0); h.pack_start(lbl(titre, "mt-titre"), False, False, 0)
            if aide: h.pack_end(lbl(aide, "mt-pied", x=1), False, False, 0)
        return p

    def pied(self):
        b = Gtk.Box(spacing=8)
        maj = self.d["current"]["time"][11:16] if self.d else "—"
        b.pack_start(lbl(("⚠️ pas de connexion · météo de " if self.vieille else "● à jour · ") + maj, "mt-ko" if self.vieille else "mt-ok"), False, False, 0)
        b.pack_start(lbl("· Open-Meteo", "mt-pied"), False, False, 0)
        for t, f in (("🔄 Actualiser", lambda *_: self.charger(True)), ("📍 Changer de ville", lambda *_: self.aller("parametres"))):
            x = cls(Gtk.Button(label=t), "mt-btn"); x.connect("clicked", f); b.pack_end(x, False, False, 0)
        return b

    # ── Aperçu ──
    def page_apercu(self):
        d = self.d; c = d["current"]; j = d["daily"]; now = dt.datetime.now()
        jour, frac = MD.avancement(d, now); age, illum, crois, nom_lune = MD.lune()
        ov = Gtk.Overlay(); ov.set_size_request(-1, 270)
        def scene(cr, W, H):
            cr.save(); MD._arrondi(cr, 0, 0, W, H, 16); cr.clip(); MD.scene(cr, W, H, jour, frac, illum, crois); cr.restore()
        ov.add(dessin(-1, 270, scene))
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); t.set_border_width(18); ov.add_overlay(t); ov.set_overlay_pass_through(t, True)
        h = Gtk.Box(); t.pack_start(h, False, False, 0)
        h.pack_start(lbl(self.nom, "mt-ville"), False, False, 0)
        quand = dt.datetime.fromisoformat(c["time"])
        h.pack_end(lbl(f"{JOURS[quand.weekday()]} {quand.day} {MOIS[quand.month - 1]} — {quand:%H:%M}", "mt-date", x=1), False, False, 0)
        tl = lbl(f"{round(c['temperature_2m'])}°", "mt-temp"); tl.get_style_context().add_class("mt-temp-xl"); t.pack_start(tl, False, False, 0)
        t.pack_start(lbl(Meteo.CODES.get(c["weather_code"], ("", "—"))[1].capitalize(), "mt-desc"), False, False, 0)
        t.pack_start(lbl(f"Ressenti {round(c['apparent_temperature'])}°", "mt-doux"), False, False, 0)
        self.centre.pack_start(ov, False, False, 0)
        # 4 cartes
        ind = Gtk.Box(spacing=10, homogeneous=True); self.centre.pack_start(ind, False, False, 0)
        uv = round(c.get("uv_index") or 0); niv = "faible" if uv < 3 else "modéré" if uv < 6 else "élevé" if uv < 8 else "très élevé"
        for ic, val, nomc in (("goutte", f"{c['relative_humidity_2m']} %", "Humidité"),
                              ("vent", f"{round(c['wind_speed_10m'])} km/h {Meteo.direction(c['wind_direction_10m'])}", "Vent"),
                              ("pression", f"{round(c.get('pressure_msl') or 0)} hPa", "Pression"), ("uv", f"{uv}", f"UV · {niv}")):
            b = cls(Gtk.Box(spacing=12), "mt-carte"); b.pack_start(dessin(24, 24, trait(ic)), False, False, 0)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); v.pack_start(lbl(val, "mt-val"), False, False, 0); v.pack_start(lbl(nomc, "mt-doux"), False, False, 0)
            b.pack_start(v, False, False, 0); ind.pack_start(b, True, True, 0)
        # prévisions (heures / 7 jours)
        p = self.panneau(); self.centre.pack_start(p, False, False, 0)
        h = Gtk.Box(); p.pack_start(h, False, False, 0); h.pack_start(lbl("Prévisions horaires" if self.mode == "heures" else "Tendance sur 7 jours", "mt-titre"), False, False, 0)
        ong = Gtk.Box(spacing=4); h.pack_end(ong, False, False, 0)
        for k, t_ in (("heures", "Heures"), ("jours", "7 jours")):
            b = cls(Gtk.Button(label=t_), "mt-onglet", *(("on",) if self.mode == k else ())); b.connect("clicked", lambda _b, k=k: (setattr(self, "mode", k), self.aller("apercu")))
            ong.pack_start(b, False, False, 0)
        if self.mode == "heures":
            hh = d["hourly"]; idx = MD.heures_a_venir(d)
            temps = [hh["temperature_2m"][i] for i in idx]
            cols = [("Maint." if n == 0 else f"{int(hh['time'][i][11:13])}h", MD.genre(hh["weather_code"][i], Meteo.soleil(j, hh["time"][i])),
                     f"{round(hh['temperature_2m'][i])}°", hh["precipitation_probability"][i] or 0) for n, i in enumerate(idx)]
        else:
            temps = [j["temperature_2m_max"][k] for k in range(len(j["time"]))]
            cols = [(("Auj." if k == 0 else JOURS[dt.date.fromisoformat(j["time"][k]).weekday()]), MD.genre(j["weather_code"][k]),
                     f"{round(j['temperature_2m_max'][k])}° / {round(j['temperature_2m_min'][k])}°", j["precipitation_probability_max"][k] or 0) for k in range(len(j["time"]))]
        p.pack_start(dessin(-1, 64, lambda cr, W, H, t=temps: self.courbe(cr, W, H, t)), False, False, 0)
        g = Gtk.Box(homogeneous=True); p.pack_start(g, False, False, 0)
        for n, (heure, gen, temp, pl) in enumerate(cols):
            col = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2), "mt-heure", *(("mt-mtn",) if n == 0 else ()))
            col.pack_start(lbl(heure, "mt-h", x=.5), False, False, 0)
            col.pack_start(dessin(30, 28, lambda cr, W, H, gen=gen: MD.icone(cr, gen, W / 2, H / 2, 28)), False, False, 0)
            col.pack_start(lbl(temp, "mt-t", x=.5), False, False, 0)
            col.pack_start(lbl(f"💧{pl} %" if pl >= 20 else "—", "mt-pluie" if pl >= 20 else "mt-sec", x=.5), False, False, 0)
            g.pack_start(col, True, True, 0)
        # 7 jours
        p = self.panneau("Prévisions sur 7 jours"); self.centre.pack_start(p, False, False, 0)
        g = Gtk.Box(spacing=8, homogeneous=True); p.pack_start(g, False, False, 0)
        for k in range(len(j["time"])):
            dd = dt.date.fromisoformat(j["time"][k]); pl = j["precipitation_probability_max"][k] or 0
            b = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3), "mt-jour", *(("mt-auj",) if k == 0 else ()))
            b.pack_start(lbl("Auj." if k == 0 else JOURS[dd.weekday()], "mt-titre", x=.5), False, False, 0)
            b.pack_start(lbl(f"{dd.day} {MOIS[dd.month - 1]}", "mt-pied", x=.5), False, False, 0)
            b.pack_start(dessin(34, 30, lambda cr, W, H, c_=j["weather_code"][k]: MD.icone(cr, MD.genre(c_), W / 2, H / 2, 30)), False, False, 0)
            mm = Gtk.Box(spacing=6); mm.set_halign(Gtk.Align.CENTER)
            mm.pack_start(lbl(f"{round(j['temperature_2m_max'][k])}°", "mt-ma"), False, False, 0); mm.pack_start(lbl(f"{round(j['temperature_2m_min'][k])}°", "mt-mi"), False, False, 0)
            b.pack_start(mm, False, False, 0); b.pack_start(lbl(f"💧 {pl} %", "mt-pluie", x=.5), False, False, 0)
            g.pack_start(b, True, True, 0)
        # soleil et lune
        a = Gtk.Box(spacing=10, homogeneous=True); self.centre.pack_start(a, False, False, 0)
        for f_, petit, gros, sous in ((lambda cr, W, H: MD.icone(cr, "soleil", W / 2, H / 2, 32), "Lever", j["sunrise"][0][11:16], ""),
                                      (lambda cr, W, H: self.coucher(cr, W, H), "Coucher", j["sunset"][0][11:16], ""),
                                      (lambda cr, W, H: MD.lune_icone(cr, W / 2, H / 2, 16), "Lune", nom_lune, f"{round(illum * 100)} % éclairée")):
            b = cls(Gtk.Box(spacing=12), "mt-carte"); b.pack_start(dessin(36, 36, f_), False, False, 0)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); v.pack_start(lbl(petit, "mt-doux"), False, False, 0); v.pack_start(lbl(gros, "mt-val"), False, False, 0)
            if sous: v.pack_start(lbl(sous, "mt-doux"), False, False, 0)
            b.pack_start(v, False, False, 0); a.pack_start(b, True, True, 0)
        self.centre.pack_start(self.pied(), False, False, 0)

    def courbe(self, cr, W, H, temps):
        """courbe des températures, couleur Cava, un point par colonne (alignés sur les colonnes)"""
        import cairo
        if not temps: return
        n = len(temps); lo, hi = min(temps), max(temps); r, g, b = MD.hexa(ACC)
        pts = [((i + .5) * W / n, H - 10 - (t - lo) / max(1, hi - lo) * (H - 22)) for i, t in enumerate(temps)]
        grad = cairo.LinearGradient(0, 0, 0, H); grad.add_color_stop_rgba(0, r, g, b, .25); grad.add_color_stop_rgba(1, r, g, b, 0)
        cr.move_to(pts[0][0], H); [cr.line_to(x, y) for x, y in pts]; cr.line_to(pts[-1][0], H); cr.close_path(); cr.set_source(grad); cr.fill()
        cr.set_source_rgba(r, g, b, .35); cr.set_line_width(5); cr.move_to(*pts[0]); [cr.line_to(x, y) for x, y in pts[1:]]; cr.stroke()     # lueur
        cr.set_source_rgb(min(1, r + .2), min(1, g + .2), min(1, b + .2)); cr.set_line_width(2); cr.move_to(*pts[0]); [cr.line_to(x, y) for x, y in pts[1:]]; cr.stroke()
        for i, (x, y) in enumerate(pts):
            cr.set_source_rgb(1, 1, 1) if i == 0 else cr.set_source_rgb(min(1, r + .35), min(1, g + .35), min(1, b + .35)); cr.arc(x, y, 4 if i == 0 else 3, 0, 6.29); cr.fill()

    def coucher(self, cr, W, H):
        MD._soleil(cr, W / 2, H * .62, 7)
        cr.set_source_rgb(0.04, 0.04, 0.08); cr.rectangle(0, H * .66, W, H); cr.fill()
        cr.set_source_rgb(1, .62, .24); cr.set_line_width(1.6); cr.move_to(4, H * .66); cr.line_to(W - 4, H * .66); cr.stroke()

    # ── Prévisions (détail) ──
    def page_previsions(self):
        d = self.d; j = d["daily"]; hh = d["hourly"]
        p = self.panneau("Les 7 prochains jours", "MIN · MAX · PLUIE · UV · SOLEIL"); self.centre.pack_start(p, False, False, 0)
        lo = min(j["temperature_2m_min"]); hi = max(j["temperature_2m_max"])
        for k in range(len(j["time"])):
            dd = dt.date.fromisoformat(j["time"][k]); l = Gtk.Box(spacing=12)
            l.pack_start(lbl(("Aujourd'hui" if k == 0 else f"{JOURS[dd.weekday()]} {dd.day} {MOIS[dd.month - 1]}"), "mt-titre"), False, False, 0)
            l.get_children()[0].set_size_request(120, -1)
            l.pack_start(dessin(30, 28, lambda cr, W, H, c_=j["weather_code"][k]: MD.icone(cr, MD.genre(c_), W / 2, H / 2, 28)), False, False, 0)
            dl = lbl(Meteo.CODES.get(j["weather_code"][k], ("", "—"))[1], "mt-doux"); dl.set_size_request(120, -1); l.pack_start(dl, False, False, 0)
            mi, ma = j["temperature_2m_min"][k], j["temperature_2m_max"][k]
            l.pack_start(lbl(f"{round(mi)}°", "mt-mi"), False, False, 0)
            l.pack_start(dessin(160, 10, lambda cr, W, H, mi=mi, ma=ma: self.barre(cr, W, H, mi, ma, lo, hi)), False, False, 0)
            l.pack_start(lbl(f"{round(ma)}°", "mt-ma"), False, False, 0)
            l.pack_end(lbl(f"☀ {j['sunrise'][k][11:16]} → {j['sunset'][k][11:16]}", "mt-pied"), False, False, 0)
            l.pack_end(lbl(f"UV {round(j.get('uv_index_max', [0] * 7)[k] or 0)}", "mt-pied"), False, False, 0)
            l.pack_end(lbl(f"💧 {j['precipitation_probability_max'][k] or 0} %", "mt-pluie"), False, False, 0)
            p.pack_start(l, False, False, 0)
        p = self.panneau("Les 24 prochaines heures"); self.centre.pack_start(p, False, False, 0)
        g = Gtk.Grid(column_homogeneous=True, row_spacing=6); p.pack_start(g, False, False, 0)
        for n, i in enumerate(MD.heures_a_venir(d, 24, 1)):
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            col.pack_start(lbl(f"{int(hh['time'][i][11:13])}h", "mt-h", x=.5), False, False, 0)
            col.pack_start(dessin(26, 24, lambda cr, W, H, i=i: MD.icone(cr, MD.genre(hh["weather_code"][i], Meteo.soleil(j, hh["time"][i])), W / 2, H / 2, 24)), False, False, 0)
            col.pack_start(lbl(f"{round(hh['temperature_2m'][i])}°", "mt-t", x=.5), False, False, 0)
            pl = hh["precipitation_probability"][i] or 0
            col.pack_start(lbl(f"{pl} %" if pl >= 20 else "—", "mt-pluie" if pl >= 20 else "mt-sec", x=.5), False, False, 0)
            g.attach(col, n % 12, n // 12, 1, 1)
        self.centre.pack_start(self.pied(), False, False, 0)

    def barre(self, cr, W, H, mi, ma, lo, hi):
        import cairo
        cr.set_source_rgba(1, 1, 1, .08); MD._arrondi(cr, 0, 0, W, H, H / 2); cr.fill()
        x0 = (mi - lo) / max(1, hi - lo) * W; x1 = (ma - lo) / max(1, hi - lo) * W
        g = cairo.LinearGradient(x0, 0, x1, 0); g.add_color_stop_rgb(0, .48, .72, 1); g.add_color_stop_rgb(1, .95, .7, .36)
        cr.set_source(g); MD._arrondi(cr, x0, 0, max(H, x1 - x0), H, H / 2); cr.fill()

    # ── pages qui ouvrent un site ──
    def liens(self, titre, texte, sites):
        p = self.panneau(titre); self.centre.pack_start(p, False, False, 0)
        p.pack_start(lbl(texte, "mt-doux", wrap=True), False, False, 0)
        la, lo = Meteo.lieu()[1:]
        for t, url in sites:
            b = cls(Gtk.Button(label=t), "mt-btn"); b.set_halign(Gtk.Align.START)
            b.connect("clicked", lambda _b, u=url: subprocess.Popen(["xdg-open", u.format(la=la, lo=lo)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            p.pack_start(b, False, False, 0)

    def page_cartes(self):
        self.liens("Cartes météo", "Les cartes animées (vent, températures, nuages, pluie) s'ouvrent dans ton navigateur, centrées sur ta ville.",
                   [("🌬 Windy — vent, températures, nuages", "https://www.windy.com/?{la},{lo},8"),
                    ("🌡 Météo-France — cartes", "https://meteofrance.com/"),
                    ("🛰 Images satellite (Zoom Earth)", "https://zoom.earth/maps/satellite/#view={la},{lo},8z")])

    def page_radar(self):
        self.liens("Radar pluie", "Le radar de pluie en direct (Open-Meteo n'en fournit pas) s'ouvre dans ton navigateur.",
                   [("🌧 RainViewer — radar en direct", "https://www.rainviewer.com/map.html?loc={la},{lo},9"),
                    ("🌧 Météo-France — pluie dans l'heure", "https://meteofrance.com/meteo-pluie-1h")])

    def page_alertes(self):
        self.liens("Alertes", "Les vigilances officielles (orages, vent, neige, canicule, crues) viennent de Météo-France ; "
                   "Open-Meteo ne les fournit pas. Ouvre la carte de vigilance :",
                   [("⚠️ Vigilance Météo-France", "https://vigilance.meteofrance.fr/fr"), ("🌊 Vigicrues", "https://www.vigicrues.gouv.fr/")])

    # ── Air & UV ──
    def page_air(self):
        p = self.panneau("Qualité de l'air et UV", "INDICE EUROPÉEN · OPEN-METEO"); self.centre.pack_start(p, False, False, 0)
        zone = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); p.pack_start(zone, False, False, 0)
        zone.pack_start(lbl("Chargement…", "mt-doux"), False, False, 0)
        _, la, lo = Meteo.lieu()
        def run():
            try: a = Meteo.air(la, lo)
            except Exception: a = None
            GLib.idle_add(montrer, a)
        def montrer(a):
            for c in zone.get_children(): c.destroy()
            if not a: zone.pack_start(lbl("⚠️ Pas de connexion : qualité de l'air indisponible.", "mt-ko"), False, False, 0); zone.show_all(); return False
            aqi = a.get("european_aqi") or 0
            niv = ["bonne", "correcte", "moyenne", "mauvaise", "très mauvaise", "extrêmement mauvaise"][min(5, int(aqi // 20))]
            g = Gtk.Box(spacing=10, homogeneous=True); zone.pack_start(g, False, False, 0)
            for val, nom in ((f"{round(aqi)}", f"Indice · {niv}"), (f"{round(a.get('pm2_5') or 0)} µg/m³", "Particules PM2.5"), (f"{round(a.get('pm10') or 0)} µg/m³", "Particules PM10"),
                             (f"{round(a.get('ozone') or 0)} µg/m³", "Ozone"), (f"{round(a.get('nitrogen_dioxide') or 0)} µg/m³", "Dioxyde d'azote"), (f"{round(a.get('uv_index') or 0)}", "UV")):
                b = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "mt-carte"); b.pack_start(lbl(val, "mt-val"), False, False, 0); b.pack_start(lbl(nom, "mt-doux"), False, False, 0)
                g.pack_start(b, True, True, 0)
            zone.pack_start(lbl("Indice européen : 0-20 bonne · 20-40 correcte · 40-60 moyenne · 60-80 mauvaise · 80+ très mauvaise. "
                                "UV : 0-2 faible · 3-5 modéré · 6-7 élevé · 8+ très élevé (crème solaire dès 3).", "mt-pied", wrap=True), False, False, 0)
            zone.show_all(); return False
        threading.Thread(target=run, daemon=True).start()

    # ── Favoris ──
    def page_favoris(self):
        p = self.panneau("Mes villes", "UN CLIC = LA CHOISIR"); self.centre.pack_start(p, False, False, 0)
        actuel = Meteo.lieu(); fav = Meteo.favoris()
        if not fav: p.pack_start(lbl("Aucune ville en favori pour l'instant.", "mt-doux"), False, False, 0)
        for nom, la, lo in fav:
            l = Gtk.Box(spacing=8)
            b = cls(Gtk.Button(label=("● " if (round(la, 2), round(lo, 2)) == (round(actuel[1], 2), round(actuel[2], 2)) else "") + nom), "mt-btn")
            b.connect("clicked", lambda _b, n=nom, a=la, o=lo: self.choisir(n, a, o)); l.pack_start(b, True, True, 0)
            x = cls(Gtk.Button(label="✕"), "mt-btn"); x.set_tooltip_text("Retirer des favoris")
            x.connect("clicked", lambda _b, n=nom: (Meteo.garder_favoris([f for f in Meteo.favoris() if f[0] != n]), self.aller("favoris"))); l.pack_start(x, False, False, 0)
            p.pack_start(l, False, False, 0)
        if not any(f[0] == actuel[0] for f in fav):
            b = cls(Gtk.Button(label=f"☆ Ajouter « {actuel[0]} » aux favoris"), "mt-btn"); b.set_halign(Gtk.Align.START)
            b.connect("clicked", lambda *_: (Meteo.garder_favoris(Meteo.favoris() + [actuel]), self.aller("favoris"))); p.pack_start(b, False, False, 0)

    # ── Paramètres : chercher une ville ──
    def page_parametres(self):
        p = self.panneau("Ville de la météo", "AUSSI POUR LA PASTILLE DE LA BARRE"); self.centre.pack_start(p, False, False, 0)
        p.pack_start(lbl(f"Ville actuelle : {Meteo.lieu()[0]}", "mt-doux"), False, False, 0)
        e = cls(Gtk.Entry(), "mt-champ"); e.set_placeholder_text("Chercher une ville (ex. Lyon, Bamako, Dakar…) puis Entrée"); p.pack_start(e, False, False, 0)
        res = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); p.pack_start(res, False, False, 0)
        def chercher(*_):
            t = e.get_text().strip()
            if not t: return
            for c in res.get_children(): c.destroy()
            res.pack_start(lbl("Recherche…", "mt-doux"), False, False, 0); res.show_all()
            def run():
                try: r = Meteo.chercher_ville(t)
                except Exception: r = None
                GLib.idle_add(montrer, r)
            threading.Thread(target=run, daemon=True).start()
        def montrer(r):
            for c in res.get_children(): c.destroy()
            if r is None: res.pack_start(lbl("⚠️ Pas de connexion.", "mt-ko"), False, False, 0)
            elif not r: res.pack_start(lbl("Aucune ville trouvée.", "mt-doux"), False, False, 0)
            for nom, la, lo in r or []:
                b = cls(Gtk.Button(label="📍 " + nom), "mt-btn"); b.set_halign(Gtk.Align.START)
                b.connect("clicked", lambda _b, n=nom.split(",")[0], a=la, o=lo: self.choisir(n, a, o)); res.pack_start(b, False, False, 0)
            res.show_all(); return False
        e.connect("activate", chercher); GLib.idle_add(e.grab_focus)
        p2 = self.panneau("Apparence"); self.centre.pack_start(p2, False, False, 0)
        p2.pack_start(lbl("Les couleurs actives (menu, onglets, courbe) suivent ta couleur Cava. Le ciel suit l'heure : aube, jour, crépuscule, nuit.", "mt-doux", wrap=True), False, False, 0)

    def choisir(self, nom, la, lo):
        Meteo.choisir_lieu(nom, la, lo); self.nom = nom; self.d = None
        subprocess.run(["pkill", "-RTMIN+21", "-x", "waybar"])           # la pastille suit
        self.page = "apercu"; self.vider(); self.centre.pack_start(lbl(f"Météo de {nom}…", "mt-doux"), False, False, 0); self.centre.show_all()
        self.charger(True)


if __name__ == "__main__":
    Fenetre(); Gtk.main()
