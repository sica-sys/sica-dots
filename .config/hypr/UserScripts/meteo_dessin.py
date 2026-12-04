#!/usr/bin/env python3
"""🎨 Dessins de la météo « Premium & immersif » (maquette validée par Sica le 27/11/2026), en cairo :
   • scene()  : ciel aux vraies couleurs selon l'heure (aube/crépuscule orangés, jour bleu, nuit étoilée),
                soleil ou lune (avec sa phase) sur un arc selon l'heure, nuages flous, toits de la ville
   • icone()  : petites icônes météo dessinées (soleil, lune, nuages, pluie, neige, brouillard, orage), toutes du même style
   • lune()   : phase de la lune (âge, % éclairé, croissante/décroissante, nom)
   • bloc_accueil() : le bloc météo de l'accueil de Super+Z (Bureau.py)
Utilisé par MeteoPoste.py (fenêtre, clic sur la pastille) et Bureau.py (accueil). Données : Meteo.py (Open-Meteo)."""
import math, random, datetime as dt

# ── types de temps (codes WMO d'Open-Meteo) ──
PLUIE = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}
NEIGE = {71, 73, 75, 77, 85, 86}
ORAGE = {95, 96, 99}
BRUME = {45, 48}


def genre(code, jour=True):
    code = code or 0
    if code in ORAGE: return "orage"
    if code in NEIGE: return "neige"
    if code in PLUIE: return "pluie"
    if code in BRUME: return "brouillard"
    if code == 3: return "couvert"
    if code in (1, 2): return "soleil-nuage" if jour else "lune-nuage"
    return "soleil" if jour else "lune"


def hexa(c):
    c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ── lune ──
def lune(quand=None):
    """→ (âge en jours, part éclairée 0..1, croissante ?, nom en français)"""
    quand = quand or dt.datetime.now(dt.timezone.utc)
    ref = dt.datetime(2000, 1, 6, 18, 14, tzinfo=dt.timezone.utc); mois = 29.530588853
    age = ((quand - ref).total_seconds() / 86400) % mois
    illum = (1 - math.cos(2 * math.pi * age / mois)) / 2; crois = age < mois / 2
    noms = [(1.85, "Nouvelle lune"), (5.5, "Premier croissant"), (9.2, "Premier quartier"), (12.9, "Gibbeuse croissante"),
            (16.6, "Pleine lune"), (20.3, "Gibbeuse décroissante"), (24.0, "Dernier quartier"), (27.7, "Dernier croissant"), (99, "Nouvelle lune")]
    return age, illum, crois, next(n for a, n in noms if age < a)


def _disque_lune(cr, x, y, r, illum, crois):
    """disque de lune avec cratères et ombre de la phase"""
    import cairo
    g = cairo.RadialGradient(x - r * .3, y - r * .3, r * .1, x, y, r)
    g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(.7, .9, .9, .93); g.add_color_stop_rgb(1, .7, .71, .78)
    cr.set_source(g); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(0, 0, 0, .08)
    for dx, dy, rr in ((-.32, -.22, .18), (.22, .14, .14), (-.08, .36, .11), (.36, -.3, .09), (-.45, .22, .07), (.08, -.5, .09)):
        cr.arc(x + dx * r, y + dy * r, rr * r, 0, 2 * math.pi); cr.fill()
    # ombre de la phase : un point (x, y) est éclairé si  s·x ≥ (1 − 2f)·√(r² − y²)  (s = côté éclairé : droite si croissante)
    if illum < .985:
        sc = 1 if crois else -1; n = 48
        cr.new_path()
        for i in range(n + 1):                              # limbe côté sombre, de haut en bas
            yy = -r + 2 * r * i / n; xx = -sc * math.sqrt(max(0, r * r - yy * yy)); cr.line_to(x + xx, y + yy)
        for i in range(n, -1, -1):                          # terminateur, de bas en haut
            yy = -r + 2 * r * i / n; xx = sc * (1 - 2 * illum) * math.sqrt(max(0, r * r - yy * yy)); cr.line_to(x + xx, y + yy)
        cr.close_path(); cr.set_source_rgba(.02, .03, .08, .86); cr.fill()


# ── la grande scène ──
def scene(cr, w, h, jour, frac, illum=1.0, crois=False, graine=7, voile=True):
    """jour : soleil levé ? · frac : avancement 0..1 entre lever et coucher (jour) ou coucher et lever (nuit)"""
    import cairo
    frac = max(0.0, min(1.0, frac)); bord = min(frac, 1 - frac)
    # ciel
    g = cairo.LinearGradient(0, 0, 0, h)
    if jour and bord < .12:   arrets = [(0, "#2b4a7e"), (.55, "#8f9fc4"), (.85, "#f2b58a"), (1, "#f7cf9c")]      # aube / crépuscule
    elif jour:                arrets = [(0, "#2f6fc4"), (.7, "#7fb2e6"), (1, "#bcd8f2")]                         # jour
    else:                     arrets = [(0, "#03060f"), (.6, "#0b1730"), (1, "#18294a")]                         # nuit
    for o, c in arrets: g.add_color_stop_rgb(o, *hexa(c))
    cr.set_source(g); cr.rectangle(0, 0, w, h); cr.fill()
    R = random.Random(graine)
    if not jour:                                                         # étoiles
        for _ in range(int(w * h / 2200)):
            cr.set_source_rgba(1, 1, 1, R.choice((.3, .6, .9))); cr.arc(R.uniform(0, w), R.uniform(0, h * .6), R.choice((.6, .9, 1.2)), 0, 2 * math.pi); cr.fill()
    # soleil / lune sur un arc : se lève à droite (le texte est à gauche), se couche à gauche
    sol = h - h * .13; ax = w - w * .1 - frac * w * .8; ay = sol - math.sin(math.pi * frac) * (sol - h * .2); r = h * .135
    halo = cairo.RadialGradient(ax, ay, 0, ax, ay, r * 3.2)
    halo.add_color_stop_rgba(0, *(hexa("#ffe2a6") if jour else hexa("#cdd8ff")), .55); halo.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.set_source(halo); cr.arc(ax, ay, r * 3.2, 0, 2 * math.pi); cr.fill()
    if jour:
        s = cairo.RadialGradient(ax - r * .2, ay - r * .2, r * .05, ax, ay, r)
        s.add_color_stop_rgb(0, 1, .98, .88); s.add_color_stop_rgb(.6, 1, .83, .42); s.add_color_stop_rgb(1, 1, .64, .24)
        cr.set_source(s); cr.arc(ax, ay, r, 0, 2 * math.pi); cr.fill()
    else: _disque_lune(cr, ax, ay, r, illum, crois)
    # nuages : amas de boules floues (volume), bas plus sombre
    haut, bas_ = ((1, 1, 1), (.72, .77, .85)) if jour and bord >= .12 else (((1, .91, .84), (.69, .54, .56)) if jour else ((.36, .42, .53), (.11, .15, .25)))
    for cx, cy, lx, o in ((ax - w * .08, ay + h * .12, w * .2, .85), (ax + w * .1, ay + h * .2, w * .22, .8), (w * .68, h * .34, w * .16, .6),
                          (w * .4, h * .28, w * .22, .5), (w * .86, h * .52, w * .14, .5)):
        for _ in range(26):
            bx = cx + R.uniform(-lx / 2, lx / 2); by = cy + R.uniform(-h * .03, h * .04) - math.cos((bx - cx) / lx * math.pi) * h * .03
            br = R.uniform(h * .08, h * .15) * (1.2 - abs(bx - cx) / lx)
            gg = cairo.RadialGradient(bx, by - br * .3, 0, bx, by, br)
            gg.add_color_stop_rgba(0, *haut, o * .32); gg.add_color_stop_rgba(.5, *bas_, o * .2); gg.add_color_stop_rgba(1, *bas_, 0)
            cr.set_source(gg); cr.arc(bx, by, br, 0, 2 * math.pi); cr.fill()
    # toits de la ville + fenêtres allumées
    teinte = hexa("#1d2433") if jour and bord >= .12 else hexa("#0b0d16")
    fen = hexa("#ffcf7a") if (not jour or bord < .12) else hexa("#c9d6e6")
    x = 0.0; ech = h / 300
    while x < w:
        bw = R.randint(14, 40) * ech; bh = R.randint(18, 70) * ech * (1.6 if .33 < x / w < .58 else 1)
        cr.set_source_rgb(*teinte); cr.rectangle(x, h - bh, bw, bh); cr.fill()
        for _ in range(R.randint(0, 4)):
            cr.set_source_rgba(*fen, R.choice((.4, .7, .9))); cr.rectangle(x + R.uniform(2, max(3, bw - 5)), h - R.uniform(5, max(6, bh - 3)), 2 * ech, 2 * ech); cr.fill()
        x += bw + R.randint(0, 4) * ech
    if voile:                                                            # lisibilité du texte : voile à gauche et en bas
        v = cairo.LinearGradient(0, 0, w, 0); v.add_color_stop_rgba(0, 0, 0, 0, .7); v.add_color_stop_rgba(.45, 0, 0, 0, .15); v.add_color_stop_rgba(1, 0, 0, 0, 0)
        cr.set_source(v); cr.rectangle(0, 0, w, h); cr.fill()
        b = cairo.LinearGradient(0, 0, 0, h); b.add_color_stop_rgba(.65, 0, 0, 0, 0); b.add_color_stop_rgba(1, 0, 0, 0, .85)
        cr.set_source(b); cr.rectangle(0, 0, w, h); cr.fill()


def avancement(d, maintenant=None):
    """(jour ?, frac) à partir des heures de lever et coucher d'Open-Meteo"""
    j = d["daily"]; now = maintenant or dt.datetime.fromisoformat(d["current"]["time"])
    lev = dt.datetime.fromisoformat(j["sunrise"][0]); cou = dt.datetime.fromisoformat(j["sunset"][0])
    if lev <= now <= cou: return True, (now - lev) / (cou - lev)
    if now > cou:
        lev2 = dt.datetime.fromisoformat(j["sunrise"][1]) if len(j["sunrise"]) > 1 else lev + dt.timedelta(days=1)
        return False, (now - cou) / (lev2 - cou)
    cou0 = cou - dt.timedelta(days=1)                                    # avant le lever : nuit commencée la veille
    return False, (now - cou0) / (lev - cou0)


# ── petites icônes ──
def _soleil(cr, x, y, r):
    import cairo
    g = cairo.RadialGradient(x - r * .3, y - r * .3, r * .1, x, y, r); g.add_color_stop_rgb(0, 1, .95, .69); g.add_color_stop_rgb(1, 1, .7, .24)
    cr.set_source(g); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgb(1, .78, .36); cr.set_line_width(max(1.2, r * .28)); cr.set_line_cap(1)
    for k in range(8):
        a = k * math.pi / 4; cr.move_to(x + math.cos(a) * r * 1.45, y + math.sin(a) * r * 1.45); cr.line_to(x + math.cos(a) * r * 1.85, y + math.sin(a) * r * 1.85); cr.stroke()


def _croissant(cr, x, y, r):
    import cairo
    cr.save(); cr.new_path(); cr.arc(x, y, r, 0, 2 * math.pi); cr.clip()
    cr.new_path(); cr.rectangle(x - 2 * r, y - 2 * r, 4 * r, 4 * r); cr.new_sub_path(); cr.arc(x + r * .55, y - r * .35, r * .85, 0, 2 * math.pi)
    cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); cr.clip()
    g = cairo.RadialGradient(x - r * .3, y - r * .3, r * .1, x, y, r); g.add_color_stop_rgb(0, 1, .97, .88); g.add_color_stop_rgb(1, .85, .78, .6)
    cr.set_source(g); cr.paint(); cr.restore()


def _nuage(cr, x, y, s, o=1.0, sombre=False):
    import cairo
    g = cairo.LinearGradient(0, y - s * .5, 0, y + s * .35)
    hautc, basc = ((.75, .77, .84), (.45, .48, .56)) if sombre else ((.96, .95, 1), (.66, .64, .77))
    g.add_color_stop_rgba(0, *hautc, o); g.add_color_stop_rgba(1, *basc, o)
    cr.new_path()
    for cx, cy, rr in ((-.28, .05, .3), (.02, -.15, .38), (.32, .02, .3), (0, .12, .3), (-.5, .2, .2), (.55, .2, .2)):
        cr.new_sub_path(); cr.arc(x + cx * s, y + cy * s, rr * s, 0, 2 * math.pi)
    cr.rectangle(x - .55 * s, y + .05 * s, 1.1 * s, .35 * s)
    cr.set_fill_rule(cairo.FILL_RULE_WINDING); cr.set_source(g); cr.fill()


def icone(cr, quoi, x, y, s):
    """icône météo centrée en (x, y), taille s (largeur ≈ s)"""
    import cairo
    r = s * .2
    if quoi == "soleil": _soleil(cr, x, y, s * .22)
    elif quoi == "lune": _croissant(cr, x, y, s * .3)
    elif quoi == "soleil-nuage": _soleil(cr, x - s * .14, y - s * .14, s * .17); _nuage(cr, x + s * .06, y + s * .1, s * .62)
    elif quoi == "lune-nuage": _croissant(cr, x - s * .12, y - s * .14, s * .22); _nuage(cr, x + s * .06, y + s * .1, s * .62)
    elif quoi == "couvert": _nuage(cr, x - s * .1, y - s * .08, s * .55, .7, True); _nuage(cr, x + s * .06, y + s * .08, s * .66)
    elif quoi in ("pluie", "orage", "neige"):
        _nuage(cr, x, y - s * .1, s * .7, 1, quoi == "orage")
        if quoi == "neige":
            cr.set_source_rgb(.9, .95, 1)
            for dx in (-.2, 0, .2): cr.arc(x + dx * s, y + s * .32, s * .045, 0, 2 * math.pi); cr.fill()
        else:
            cr.set_source_rgb(.5, .7, 1); cr.set_line_width(max(1.2, s * .055)); cr.set_line_cap(1)
            for dx in (-.2, 0, .2): cr.move_to(x + dx * s, y + s * .22); cr.line_to(x + dx * s - s * .05, y + s * .38); cr.stroke()
        if quoi == "orage":
            cr.set_source_rgb(1, .82, .3); cr.move_to(x + s * .02, y + s * .1); cr.line_to(x - s * .08, y + s * .3); cr.line_to(x + s * .02, y + s * .28)
            cr.line_to(x - s * .04, y + s * .45); cr.line_to(x + s * .12, y + s * .22); cr.line_to(x + s * .02, y + s * .24); cr.close_path(); cr.fill()
    elif quoi == "brouillard":
        _nuage(cr, x, y - s * .14, s * .62, .8)
        cr.set_source_rgba(.75, .77, .84, .85); cr.set_line_width(max(1.2, s * .055)); cr.set_line_cap(1)
        for dy in (.2, .34): cr.move_to(x - s * .36, y + dy * s); cr.line_to(x + s * .36, y + dy * s); cr.stroke()


def lune_icone(cr, x, y, r):
    """petite lune avec sa phase du jour (carte « Lune »)"""
    _, illum, crois, _ = lune(); _disque_lune(cr, x, y, r, illum, crois)


# ── bloc de l'accueil de Super+Z ──
CSS = """
.mt-hero { border-radius: 14px; border: 1px solid alpha(white,0.08); }
label.mt-ville { color: white; font-weight: 600; font-size: 14px; }
label.mt-date { color: alpha(white,0.72); font-size: 11px; }
label.mt-temp { color: white; font-size: 58px; font-weight: 300; }
label.mt-desc { color: white; font-size: 16px; font-weight: 500; }
label.mt-doux { color: #b9b5c8; font-size: 11.5px; }
.mt-carte { background-color: alpha(black,0.6); border: 1px solid alpha(white,0.08); border-radius: 12px; padding: 9px 12px; }
.mt-carte:hover { border-color: alpha(#c678dd,0.45); }
label.mt-val { color: white; font-size: 16px; font-weight: 600; }
.mt-heure { border-radius: 10px; padding: 4px 0; }
.mt-heure.mt-mtn { background-color: alpha(#c678dd,0.16); }
label.mt-h { color: #b9b5c8; font-size: 11px; } label.mt-t { color: white; font-size: 13px; font-weight: 600; }
label.mt-pluie { color: #7fb2ff; font-size: 10.5px; } label.mt-sec { color: #7d7891; font-size: 10.5px; }
"""


def heures_a_venir(d, n=8, pas=3):
    """indices horaires à afficher : maintenant puis toutes les `pas` heures"""
    h = d["hourly"]; now = d["current"]["time"][:13]
    k = next((i for i, t in enumerate(h["time"]) if t[:13] == now), 0)
    return list(range(k, min(len(h["time"]), k + n * pas), pas))[:n]


def bloc_accueil(Gtk, ouvrir):
    """widget météo pour l'accueil de Super+Z (lit la dernière météo gardée, sans attendre internet) · ouvrir() = la fenêtre complète"""
    import os, json, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import Meteo
    try: d = json.load(open(Meteo.CACHE, encoding="utf8"))
    except Exception: return None
    from gi.repository import Gdk
    c = d["current"]; jour, frac = avancement(d, dt.datetime.now()); age, illum, crois, _ = lune()
    nom = d.get("_lieu") or Meteo.lieu()[0]
    def cls(w, *k):
        for x in k: w.get_style_context().add_class(x)
        return w
    def lbl(t, *k, x=0):
        l = Gtk.Label(label=t, xalign=x); return cls(l, *k)
    tout = Gtk.EventBox(); tout.set_tooltip_text("Ouvrir la météo complète")
    tout.connect("button-press-event", lambda *_: ouvrir())
    try: tout.get_window and tout.connect("realize", lambda w: w.get_window().set_cursor(Gdk.Cursor.new_from_name(w.get_display(), "pointer")))
    except Exception: pass
    grille = Gtk.Box(spacing=10); tout.add(grille)
    # scène + textes
    ov = Gtk.Overlay(); ov.set_size_request(-1, 190); grille.pack_start(ov, True, True, 0)
    zone = Gtk.DrawingArea()
    def dessiner(wd, cr):
        W, H = wd.get_allocated_width(), wd.get_allocated_height()
        cr.save(); _arrondi(cr, 0, 0, W, H, 14); cr.clip(); scene(cr, W, H, jour, frac, illum, crois); cr.restore()
    zone.connect("draw", dessiner); ov.add(zone)
    txt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); txt.set_border_width(14); ov.add_overlay(txt); ov.set_overlay_pass_through(txt, True)
    hautb = Gtk.Box(); txt.pack_start(hautb, False, False, 0)
    hautb.pack_start(lbl(f"{nom}", "mt-ville"), False, False, 0)
    hautb.pack_end(lbl(dt.datetime.fromisoformat(c["time"]).strftime("mis à jour %H:%M"), "mt-date", x=1), False, False, 0)
    txt.pack_start(lbl(f"{round(c['temperature_2m'])}°", "mt-temp"), False, False, 0)
    txt.pack_start(lbl(Meteo.CODES.get(c["weather_code"], ("", "—"))[1].capitalize(), "mt-desc"), False, False, 0)
    j = d["daily"]
    txt.pack_start(lbl(f"Ressenti {round(c['apparent_temperature'])}° · Lever {j['sunrise'][0][11:16]} · Coucher {j['sunset'][0][11:16]}", "mt-doux"), False, False, 0)
    # à droite : 2 cartes + 8 créneaux
    droite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); droite.set_size_request(360, -1); grille.pack_start(droite, False, False, 0)
    cartes = Gtk.Box(spacing=8, homogeneous=True); droite.pack_start(cartes, False, False, 0)
    for val, nomc in ((f"{c['relative_humidity_2m']} %", "Humidité"), (f"{round(c['wind_speed_10m'])} km/h {Meteo.direction(c['wind_direction_10m'])}", "Vent")):
        b = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "mt-carte"); b.pack_start(lbl(val, "mt-val"), False, False, 0); b.pack_start(lbl(nomc, "mt-doux"), False, False, 0)
        cartes.pack_start(b, True, True, 0)
    hc = cls(Gtk.Grid(column_homogeneous=True, row_spacing=4, column_spacing=4), "mt-carte"); droite.pack_start(hc, True, True, 0)
    h = d["hourly"]
    for n, i in enumerate(heures_a_venir(d)):
        col = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1), "mt-heure", *(("mt-mtn",) if n == 0 else ()))
        col.pack_start(lbl("Maint." if n == 0 else f"{int(h['time'][i][11:13])}h", "mt-h", x=.5), False, False, 0)
        ic = Gtk.DrawingArea(); ic.set_size_request(26, 24)
        g_ = genre(h["weather_code"][i], Meteo.soleil(d["daily"], h["time"][i]))
        ic.connect("draw", lambda wd, cr, g_=g_: icone(cr, g_, wd.get_allocated_width() / 2, wd.get_allocated_height() / 2, 24))
        col.pack_start(ic, False, False, 0)
        col.pack_start(lbl(f"{round(h['temperature_2m'][i])}°", "mt-t", x=.5), False, False, 0)
        p = h["precipitation_probability"][i] or 0
        col.pack_start(lbl(f"💧{p} %" if p >= 20 else "—", "mt-pluie" if p >= 20 else "mt-sec", x=.5), False, False, 0)
        hc.attach(col, n % 4, n // 4, 1, 1)
    return tout


def _arrondi(cr, x, y, w, h, r):
    cr.new_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()
