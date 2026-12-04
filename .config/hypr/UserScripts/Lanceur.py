#!/usr/bin/env python3
"""🚀 Lanceur d'applis en accordéon (Super+D, 01/12, maquette validée par Sica)
   Chaque appli = une bande étroite (nom à la verticale + icône en bas). L'appli choisie s'ouvre en grand :
   ton fond d'écran apparaît dedans, avec son icône, son nom et sa description, et une ligne couleur Cava.
   Clavier : tape pour chercher · ← → (ou Tab) pour bouger · Entrée lance · Échap ferme · Super+D re-ferme.
   Souris : survol = choisir · clic = lancer · molette = défiler.
   Les applis que tu lances le plus passent devant : ~/.local/state/lanceur-usage.json
   Aucun résultat + Entrée = lance ce que tu as tapé comme une commande.
   Choix du style : Super+Ctrl+R → « Sica-Accordeon » = ce lanceur ; tout autre thème = l'ancien lanceur Rofi (rofi -show drun)."""
import os, sys, json, math, time, shlex, unicodedata, subprocess
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio, GdkPixbuf, Pango, PangoCairo

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import deroulant
USAGE = os.path.expanduser("~/.local/state/lanceur-usage.json")
FOND = os.path.expanduser("~/.config/hypr/wallpaper_effects/.wallpaper_modified")
L, H = 900, 470            # taille du lanceur
VERT, TETE = False, 0      # VERT = accordéon vertical (menus avec du texte) ; TETE = hauteur de l'en-tête (recherche, titre)
BANDE = 56                 # largeur d'une bande fermée
AUTRES = 9                 # bandes fermées visibles à côté de l'ouverte
RAYON = 14                 # coins toujours arrondis (règle de Sica)
POLICE = "JetBrains Mono"


def sans_accents(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def accent():
    try:
        import CouleurCava; return tuple(x / 255 for x in CouleurCava.accent())
    except Exception:
        return (0.44, 0.50, 0.70)


def lire_usage():
    try: return json.load(open(USAGE))
    except Exception: return {}


def noter_usage(app_id):
    u = lire_usage(); u[app_id] = u.get(app_id, 0) + 1
    os.makedirs(os.path.dirname(USAGE), exist_ok=True)
    with open(USAGE + ".t", "w") as f: json.dump(u, f)
    os.replace(USAGE + ".t", USAGE)


def applis():
    u = lire_usage(); vus = set(); res = []
    for a in Gio.AppInfo.get_all():
        if not a.should_show(): continue
        nom = a.get_display_name() or a.get_name() or ""
        if not nom or nom.lower() in vus: continue
        vus.add(nom.lower())
        mots = " ".join(a.get_keywords() or []) if hasattr(a, "get_keywords") else ""
        res.append({"app": a, "id": a.get_id() or nom, "nom": nom,
                    "desc": a.get_description() or (a.get_generic_name() if hasattr(a, "get_generic_name") else "") or "",
                    "cle": sans_accents(" ".join([nom, a.get_id() or "", mots, a.get_description() or ""]))})
    res.sort(key=lambda x: (-u.get(x["id"], 0), sans_accents(x["nom"])))
    return res


def arrondi(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


class Lanceur:
    def __init__(self, dm=None):
        self.dm = dm; self.code = 1                          # dm = mode menu (remplace « rofi -dmenu »), code = code de sortie
        self.toutes = dm["items"] if dm else applis(); self.vis = list(self.toutes)
        self.sel = min(dm["ligne"], len(self.vis) - 1) if dm and self.vis else 0; self.premier = 0
        self.cur = {}                      # id → [x, largeur] affichés (animés vers la cible)
        self.par = 0.0                     # décalage du fond (parallaxe)
        self.icones = {}; self.ACC = accent()
        self.souris = None
        th = Gtk.IconTheme.get_default(); self.theme = th
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(FOND)
            k = max(L / pb.get_width(), (H * 1.5) / pb.get_height()) if VERT else max(H / pb.get_height(), (L * 1.5) / pb.get_width())
            self.fond = pb.scale_simple(int(pb.get_width() * k), int(pb.get_height() * k), GdkPixbuf.InterpType.BILINEAR)
        except Exception:
            self.fond = None

        w = self.w = Gtk.Window(title="Lanceur"); w.set_decorated(False); w.set_default_size(L, H); w.set_size_request(L, H)
        vis = w.get_screen().get_rgba_visual()
        if vis: w.set_visual(vis)
        w.set_app_paintable(True)
        try:
            gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
            LS.init_for_window(w); LS.set_namespace(w, "lanceur"); LS.set_layer(w, LS.Layer.OVERLAY)
            LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE)
        except (ValueError, ImportError):
            pass
        css = Gtk.CssProvider()
        r, g, b = (int(c * 255) for c in self.ACC)
        css.load_from_data(f"""
window {{ background-color: transparent; }}
entry.cherche {{ background-color: alpha(black, 0.55); color: #e6e9f5; border: 1px solid alpha(white, 0.10);
  border-radius: 10px; padding: 4px 10px; min-height: 0; font-family: "{POLICE}"; font-size: 12px; box-shadow: none; caret-color: rgb({r},{g},{b}); }}
entry.cherche:focus {{ border-color: rgba({r},{g},{b},0.8); }}
entry.cherche image {{ color: #9aa3c0; }}
""".encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        ov = Gtk.Overlay(); w.add(ov)
        self.zone = Gtk.DrawingArea(); self.zone.set_size_request(L, H); ov.add(self.zone)
        self.zone.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.zone.connect("draw", self.dessiner)
        self.zone.connect("motion-notify-event", self.bouge)
        self.zone.connect("button-press-event", self.clic)
        self.zone.connect("scroll-event", self.molette)
        e = self.e = Gtk.SearchEntry(); e.get_style_context().add_class("cherche"); e.set_placeholder_text("Chercher…" if dm else "Chercher une appli…")
        e.set_halign(Gtk.Align.START); e.set_valign(Gtk.Align.START); e.set_margin_start(16); e.set_margin_top(14); e.set_size_request(230, -1)
        e.connect("changed", self.filtrer); e.connect("activate", lambda *_: self.lancer())
        ov.add_overlay(e)
        if dm and (dm["prompt"] or dm["mesg"]):           # titre du menu (-p) et message (-mesg), en haut au centre
            t = Gtk.Label(); t.set_use_markup(True); t.set_halign(Gtk.Align.START); t.set_valign(Gtk.Align.START)
            t.set_margin_start(262); t.set_margin_top(16); t.set_margin_end(80); t.set_line_wrap(True); t.set_max_width_chars(60)
            import html as _h
            txt = f"<span font_family='{POLICE}' weight='bold' size='11000' foreground='#e6e9f5'>{_h.escape(dm['prompt'])}</span>"
            if dm["mesg"]:
                m = dm["mesg"]                       # comme Rofi : le message accepte le balisage (gras, &amp;…) s'il est valide
                try: Pango.parse_markup(m, -1, "\0")
                except Exception: m = _h.escape(m)
                txt += f"\n<span font_family='{POLICE}' size='9000' foreground='#c3c8da'>{m}</span>"
            try: t.set_markup(txt)
            except Exception: t.set_text(dm["prompt"])
            ov.add_overlay(t); t.set_can_focus(False)
        w.connect("key-press-event", self.touche)
        w.connect("destroy", Gtk.main_quit)
        w.show_all(); e.grab_focus()
        self.cibles(); self.par = self.par_cible()
        for k, v in self.tgt.items(): self.cur[k] = list(v)
        GLib.timeout_add(16, self.animer)

    # ───── disposition ─────
    def fenetre(self):
        """indices visibles : la bande choisie reste dans la fenêtre de AUTRES+1 bandes"""
        n = len(self.vis); k = min(AUTRES, max(0, n - 1))
        if self.sel < self.premier: self.premier = self.sel
        if self.sel > self.premier + k: self.premier = self.sel - k
        self.premier = max(0, min(self.premier, max(0, n - k - 1)))
        return list(range(self.premier, min(n, self.premier + k + 1)))

    def cibles(self):
        idx = self.fenetre(); n = len(idx)
        total, x = (H - TETE, TETE) if VERT else (L, 0)
        grande = total - (n - 1) * BANDE if n else total
        self.tgt = {}
        for i in idx:
            lg = grande if i == self.sel else BANDE
            self.tgt[self.vis[i]["id"]] = (x, lg); x += lg
        self.ordre = [self.vis[i] for i in idx]

    def par_cible(self):
        if not self.fond: return 0
        reste = (self.fond.get_height() - H) if VERT else (self.fond.get_width() - L)
        return reste * (self.sel / (len(self.vis) - 1)) if len(self.vis) > 1 else reste / 2

    def animer(self):
        bouge = False
        for k, (tx, tl) in self.tgt.items():
            c = self.cur.get(k)
            if c is None:      # bande qui entre : glisse depuis le bord
                c = self.cur[k] = [tx + (BANDE if tx > (H if VERT else L) / 2 else -BANDE), tl]
            for j, t in ((0, tx), (1, tl)):
                if abs(c[j] - t) > 0.4: c[j] += (t - c[j]) * 0.28; bouge = True
                else: c[j] = t
        tp = self.par_cible()
        if abs(self.par - tp) > 0.5: self.par += (tp - self.par) * 0.2; bouge = True
        else: self.par = tp
        for k in [k for k in self.cur if k not in self.tgt]: del self.cur[k]
        if bouge or getattr(self, "_redessiner", False):
            self._redessiner = False; self.zone.queue_draw()
        return True

    def changer(self, i):
        if not self.vis: return
        i = max(0, min(len(self.vis) - 1, i))
        if i != self.sel or not hasattr(self, "tgt"):
            self.sel = i; self.cibles(); self._redessiner = True

    # ───── icônes ─────
    def icone(self, a, taille):
        cle = (a["id"], taille)
        if cle not in self.icones:
            pb = None
            try:
                if a.get("app"):
                    gi_ = a["app"].get_icon()
                    inf = self.theme.lookup_by_gicon(gi_, taille, Gtk.IconLookupFlags.FORCE_SIZE) if gi_ else None
                    if inf: pb = inf.load_icon()
                elif a.get("icone"):
                    ic = a["icone"]
                    pb = GdkPixbuf.Pixbuf.new_from_file_at_size(ic, taille, taille) if os.path.isabs(ic) else \
                        self.theme.load_icon(ic, taille, Gtk.IconLookupFlags.FORCE_SIZE)
            except Exception:
                pb = None
            self.icones[cle] = pb
        return self.icones[cle]

    # ───── dessin ─────
    def texte(self, cr, t, taille, gras=False, largeur=None):
        lay = PangoCairo.create_layout(cr)
        fd = Pango.FontDescription(f"{POLICE} {'Bold ' if gras else ''}{taille}px".replace("px", "")); fd.set_absolute_size(taille * Pango.SCALE)
        lay.set_font_description(fd); lay.set_text(t, -1)
        if largeur: lay.set_width(int(largeur * Pango.SCALE)); lay.set_ellipsize(Pango.EllipsizeMode.END)
        return lay

    def dessiner(self, _z, cr):
        cr.set_operator(0); cr.paint(); cr.set_operator(2)            # fond transparent
        arrondi(cr, 0.5, 0.5, L - 1, H - 1, RAYON); cr.clip()
        cr.set_source_rgb(0.03, 0.04, 0.07); cr.paint()
        if self.fond:
            if VERT: Gdk.cairo_set_source_pixbuf(cr, self.fond, (L - self.fond.get_width()) / 2, -self.par)
            else: Gdk.cairo_set_source_pixbuf(cr, self.fond, -self.par, (H - self.fond.get_height()) / 2)
            cr.paint()
        if VERT:                                         # en-tête sombre (recherche + titre) puis les bandes empilées
            cr.set_source_rgba(0.02, 0.03, 0.05, 0.72); cr.rectangle(0, 0, L, TETE); cr.fill()
            self.bandes_v(cr)
        a_r, a_g, a_b = self.ACC
        for a in ([] if VERT else self.ordre):
            c = self.cur.get(a["id"]) or self.tgt[a["id"]]
            x, lg = c
            ouv = max(0.0, min(1.0, (lg - BANDE) / max(1, (L - AUTRES * BANDE) - BANDE)))   # 0 fermée → 1 ouverte
            cr.save(); cr.rectangle(x, 0, lg, H); cr.clip()
            # voile sombre (s'efface quand la bande s'ouvre)
            cr.set_source_rgba(0.02, 0.03, 0.05, 0.80 * (1 - ouv) + 0.05); cr.paint()
            if ouv > 0:      # dégradé du bas pour lire le texte
                import cairo
                g = cairo.LinearGradient(0, H * 0.45, 0, H); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.78 * ouv)
                cr.set_source(g); cr.paint()
            survol = self.souris is not None and x <= self.souris < x + lg and ouv < 0.5
            if survol: cr.set_source_rgba(1, 1, 1, 0.05); cr.paint()
            # séparation fine
            cr.set_source_rgba(1, 1, 1, 0.07); cr.rectangle(x + lg - 1, 0, 1, H); cr.fill()
            # bande fermée : nom vertical + petite icône
            fe = 1 - ouv
            if fe > 0.02:
                pb = self.icone(a, 26)
                if pb:
                    cr.save(); Gdk.cairo_set_source_pixbuf(cr, pb, x + lg / 2 - 13, H - 46); cr.paint_with_alpha(fe); cr.restore()
                elif a.get("emoji"):
                    em = self.texte(cr, a["emoji"], 20); _, le = em.get_pixel_extents()
                    cr.move_to(x + lg / 2 - le.width / 2, H - 48); cr.set_source_rgba(1, 1, 1, fe); PangoCairo.show_layout(cr, em)
                lay = self.texte(cr, a["nom"], 12, largeur=H - 120)
                cr.save(); cr.translate(x + lg / 2 - 9, H - 58); cr.rotate(-math.pi / 2)
                cr.set_source_rgba(0.88, 0.90, 0.96, fe); PangoCairo.show_layout(cr, lay); cr.restore()
            # bande ouverte : grande icône, nom, description, ligne Cava
            if ouv > 0.02:
                pb = self.icone(a, 48)
                bx, by = x + 24, H - 92
                if pb or a.get("emoji"):
                    cr.set_source_rgba(1, 1, 1, 0.10 * ouv); arrondi(cr, bx, by, 64, 64, 12); cr.fill()
                else:
                    bx -= 80                                 # pas d'icône : le texte prend toute la place
                if pb:
                    cr.save(); Gdk.cairo_set_source_pixbuf(cr, pb, bx + 8, by + 8); cr.paint_with_alpha(ouv); cr.restore()
                elif a.get("emoji"):
                    em = self.texte(cr, a["emoji"], 34); _, le = em.get_pixel_extents()
                    cr.move_to(bx + 32 - le.width / 2, by + 32 - le.height / 2); cr.set_source_rgba(1, 1, 1, ouv); PangoCairo.show_layout(cr, em)
                lw = max(40, lg - 130 + (0 if (pb or a.get("emoji")) else 80))
                if self.dm:          # menu : le texte entier, sur 3 lignes au plus, calé en bas
                    lay = self.texte(cr, a["nom"], 20, gras=True, largeur=lw)
                    lay.set_wrap(Pango.WrapMode.WORD_CHAR); lay.set_height(-3)
                    _, lo = lay.get_pixel_extents()
                    cr.move_to(bx + 80, by + 32 - lo.height / 2); cr.set_source_rgba(1, 1, 1, ouv); PangoCairo.show_layout(cr, lay)
                    a = dict(a, desc=None)
                else:
                    lay = self.texte(cr, a["nom"], 26, gras=True, largeur=lw)
                    cr.move_to(bx + 80, by + 4); cr.set_source_rgba(1, 1, 1, ouv); PangoCairo.show_layout(cr, lay)
                if a["desc"] is not None:
                    lay = self.texte(cr, a["desc"] or a["id"].replace(".desktop", ""), 12, largeur=lw)
                    cr.move_to(bx + 82, by + 42); cr.set_source_rgba(0.80, 0.83, 0.92, ouv); PangoCairo.show_layout(cr, lay)
                cr.set_source_rgba(a_r, a_g, a_b, ouv); cr.rectangle(x, H - 3, lg, 3); cr.fill()
            cr.restore()
        if not self.vis:
            q = self.e.get_text().strip()
            if self.dm: msg = (f"Rien ne correspond · Entrée = « {q} »" if q and not self.dm["no_custom"] else "Rien ne correspond")
            else: msg = f"Aucune appli · Entrée = lancer « {q} »" if q else "Aucune appli"
            lay = self.texte(cr, msg, 14)
            _, lo = lay.get_pixel_extents(); cr.move_to((L - lo.width) / 2, H / 2); cr.set_source_rgba(0.9, 0.92, 0.97, 0.9)
            PangoCairo.show_layout(cr, lay)
        # compteur
        lay = self.texte(cr, f"{self.sel + 1 if self.vis else 0} / {len(self.vis)}", 11)
        _, lo = lay.get_pixel_extents(); cr.move_to(L - lo.width - 18, 20); cr.set_source_rgba(0.85, 0.88, 0.95, 0.85)
        PangoCairo.show_layout(cr, lay)
        # bord fin
        cr.reset_clip(); arrondi(cr, 0.5, 0.5, L - 1, H - 1, RAYON); cr.set_source_rgba(1, 1, 1, 0.13); cr.set_line_width(1); cr.stroke()

    def bandes_v(self, cr):
        """accordéon VERTICAL : bandes empilées, texte à l'horizontale ; la ligne choisie s'ouvre en grand sur le fond d'écran"""
        import cairo
        a_r, a_g, a_b = self.ACC
        total = H - TETE
        for a in self.ordre:
            y, ht = self.cur.get(a["id"]) or self.tgt[a["id"]]
            ouv = max(0.0, min(1.0, (ht - BANDE) / max(1, (total - AUTRES * BANDE) - BANDE))); fe = 1 - ouv
            cr.save(); cr.rectangle(0, y, L, ht); cr.clip()
            cr.set_source_rgba(0.02, 0.03, 0.05, 0.80 * fe + 0.05); cr.paint()
            if ouv > 0:
                g = cairo.LinearGradient(0, 0, L * 0.8, 0); g.add_color_stop_rgba(0, 0, 0, 0, 0.70 * ouv); g.add_color_stop_rgba(1, 0, 0, 0, 0)
                cr.set_source(g); cr.paint()
            if self.souris is not None and y <= self.souris < y + ht and ouv < 0.5:
                cr.set_source_rgba(1, 1, 1, 0.05); cr.paint()
            cr.set_source_rgba(1, 1, 1, 0.07); cr.rectangle(0, y + ht - 1, L, 1); cr.fill()
            pb = self.icone(a, 20)
            if fe > 0.02:                                # ligne fermée : icône + texte à l'horizontale
                tx = 18
                if pb:
                    cr.save(); Gdk.cairo_set_source_pixbuf(cr, pb, 16, y + ht / 2 - 10); cr.paint_with_alpha(fe); cr.restore(); tx = 46
                elif a.get("emoji"):
                    em = self.texte(cr, a["emoji"], 15); _, le = em.get_pixel_extents()
                    cr.move_to(26 - le.width / 2, y + ht / 2 - le.height / 2); cr.set_source_rgba(1, 1, 1, fe); PangoCairo.show_layout(cr, em); tx = 46
                lay = self.texte(cr, a["nom"], 13, largeur=L - tx - 20); _, lo = lay.get_pixel_extents()
                cr.move_to(tx, y + ht / 2 - lo.height / 2); cr.set_source_rgba(0.88, 0.90, 0.96, fe); PangoCairo.show_layout(cr, lay)
            if ouv > 0.02:                               # ligne ouverte : grand texte en bas à gauche + ligne Cava
                pb = self.icone(a, 40); bx = 22; by = y + ht - 78
                if pb or a.get("emoji"):
                    cr.set_source_rgba(1, 1, 1, 0.10 * ouv); arrondi(cr, bx, by, 56, 56, 12); cr.fill()
                    if pb:
                        cr.save(); Gdk.cairo_set_source_pixbuf(cr, pb, bx + 8, by + 8); cr.paint_with_alpha(ouv); cr.restore()
                    else:
                        em = self.texte(cr, a["emoji"], 30); _, le = em.get_pixel_extents()
                        cr.move_to(bx + 28 - le.width / 2, by + 28 - le.height / 2); cr.set_source_rgba(1, 1, 1, ouv); PangoCairo.show_layout(cr, em)
                    tx = bx + 72
                else:
                    tx = bx
                lay = self.texte(cr, a["nom"], 19, gras=True, largeur=L - tx - 24)
                lay.set_wrap(Pango.WrapMode.WORD_CHAR); lay.set_height(-3)
                _, lo = lay.get_pixel_extents()
                cr.move_to(tx, by + 28 - lo.height / 2); cr.set_source_rgba(1, 1, 1, ouv); PangoCairo.show_layout(cr, lay)
                cr.set_source_rgba(a_r, a_g, a_b, ouv); cr.rectangle(0, y + ht - 3, L, 3); cr.fill()
            cr.restore()

    # ───── actions ─────
    def a_x(self, x):
        for a in self.ordre:
            c = self.cur.get(a["id"]) or self.tgt[a["id"]]
            if c[0] <= x < c[0] + c[1]: return self.vis.index(a)
        return None

    def bouge(self, _z, ev):
        pos = ev.y if VERT else ev.x
        if self.souris is None:            # premier mouvement : on note seulement (évite de changer le choix à l'ouverture)
            self.souris = pos; return
        self.souris = pos
        i = self.a_x(pos)
        if i is not None: self.changer(i)
        self._redessiner = True

    def clic(self, _z, ev):
        i = self.a_x(ev.y if VERT else ev.x)
        if i is not None and ev.button == 1: self.changer(i); self.lancer()

    def molette(self, _z, ev):
        d = ev.delta_y if ev.direction == Gdk.ScrollDirection.SMOOTH else (1 if ev.direction in (Gdk.ScrollDirection.DOWN, Gdk.ScrollDirection.RIGHT) else -1)
        if d: self.changer(self.sel + (1 if d > 0 else -1))
        return True

    def filtrer(self, *_):
        q = sans_accents(self.e.get_text().strip())
        mots = q.split()
        self.vis = [a for a in self.toutes if all(m in a["cle"] for m in mots)] if mots else list(self.toutes)
        if mots:      # classement : nom qui commence par… > un mot du nom qui commence par… > nom qui contient > le reste (description)
            def rang(a):
                n = sans_accents(a["nom"])
                if n.startswith(q): return 0
                if any(w.startswith(mots[0]) for w in n.split()): return 1
                if mots[0] in n: return 2
                return 3
            self.vis.sort(key=rang)
        self.sel = 0; self.premier = 0; self.cibles(); self._redessiner = True

    def raccourci_perso(self, ev):
        """-kb-custom-N de Rofi : la touche choisie renvoie la ligne avec le code de sortie 9+N (Ctrl+S = 10 dans Super+Ctrl+R)"""
        if not self.dm or not self.dm.get("kb"): return False
        M = {"control": Gdk.ModifierType.CONTROL_MASK, "ctrl": Gdk.ModifierType.CONTROL_MASK, "shift": Gdk.ModifierType.SHIFT_MASK,
             "alt": Gdk.ModifierType.MOD1_MASK, "mod1": Gdk.ModifierType.MOD1_MASK, "super": Gdk.ModifierType.SUPER_MASK, "mod4": Gdk.ModifierType.SUPER_MASK}
        tous = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK | Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.SUPER_MASK
        etat = ev.state & tous
        for n, combo in self.dm["kb"]:
            *mods, nom = _re.split(r"[+-]", combo); voulu = 0          # Rofi accepte « Control+s » comme « Control-Delete »
            for m in mods: voulu |= M.get(m.lower(), 0)
            kv = Gdk.keyval_from_name(nom)
            if kv and Gdk.keyval_to_lower(ev.keyval) == Gdk.keyval_to_lower(kv) and (etat & ~Gdk.ModifierType.SHIFT_MASK if not (voulu & Gdk.ModifierType.SHIFT_MASK) else etat) == voulu:
                if self.vis:
                    a = self.vis[self.sel]; f = self.dm["format"]
                    sortie({"i": str(a["index"]), "d": str(a["index"] + 1)}.get(f, a["brut"]))
                else:
                    sortie(self.e.get_text())
                sys.stdout.flush(); self.code = 9 + n; Gtk.main_quit(); return True
        return False

    def touche(self, _w, ev):
        if self.raccourci_perso(ev): return True
        k = ev.keyval; shift = ev.state & Gdk.ModifierType.SHIFT_MASK
        if k == Gdk.KEY_Escape: self.code = 1; Gtk.main_quit(); return True
        if k in (Gdk.KEY_Right, Gdk.KEY_Down) or (k == Gdk.KEY_Tab and not shift): self.changer(self.sel + 1); return True
        if k in (Gdk.KEY_Left, Gdk.KEY_Up, Gdk.KEY_ISO_Left_Tab) or (k == Gdk.KEY_Tab and shift): self.changer(self.sel - 1); return True
        if k == Gdk.KEY_Page_Down: self.changer(self.sel + 5); return True
        if k == Gdk.KEY_Page_Up: self.changer(self.sel - 5); return True
        if k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter): self.lancer(); return True
        return False

    def lancer(self):
        if self.dm:                                      # mode menu : on écrit le choix comme Rofi, puis on ferme
            q = self.e.get_text()
            if self.vis:
                a = self.vis[self.sel]; f = self.dm["format"]
                out = {"i": str(a["index"]), "d": str(a["index"] + 1), "f": q, "F": shlex.quote(q), "q": shlex.quote(a["brut"])}.get(f, a["brut"])
                sortie(out); self.code = 0
            elif q and not self.dm["no_custom"]:
                sortie(q if self.dm["format"] in ("s", "f", "q", "F") else "-1"); self.code = 0
            else:
                return
            sys.stdout.flush(); Gtk.main_quit(); return
        if not self.vis:
            q = self.e.get_text().strip()
            if q: subprocess.Popen(["bash", "-c", q], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            Gtk.main_quit(); return
        a = self.vis[self.sel]; app = a["app"]
        noter_usage(a["id"])
        try:
            terminal = isinstance(app, Gio.DesktopAppInfo) and app.get_boolean("Terminal")
            if terminal:
                cmd = " ".join(p for p in shlex.split(app.get_commandline() or "") if not p.startswith("%"))
                subprocess.Popen(["kitty", "-e", "bash", "-c", cmd], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif isinstance(app, Gio.DesktopAppInfo) and app.get_filename():
                subprocess.Popen(["gtk-launch", os.path.basename(app.get_filename())], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                app.launch([], None)
        except Exception:
            app.launch([], None)
        Gtk.main_quit()


CONFIG_ROFI = os.path.expanduser("~/.config/hypr/rofi/config.rasi")
ROFI_DRUN = ("pkill rofi || true; $HOME/.config/hypr/scripts/RofiFocusedWallpaperLink.sh >/dev/null 2>&1 || true; "
             "rofi -show drun -modi drun,filebrowser,run,window -config $HOME/.config/hypr/rofi/config.rasi")


def accordeon_choisi():
    """vrai si le thème choisi avec Super+Ctrl+R est « Sica-Accordeon » (dernière ligne @theme active de config.rasi)"""
    try:
        actifs = [l for l in open(CONFIG_ROFI) if l.strip().startswith("@theme")]
        return bool(actifs) and "Sica-Accordeon" in actifs[-1]
    except OSError:
        return True


import re as _re
EMOJI = _re.compile(r"^\s*([^\w\s(\[«\"'<>+\-*/=:.,;!?#@$%&|~^`][\ufe0f\u200d\U0001F3FB-\U0001F3FF]*(?:\u200d[^\s][\ufe0f]*)*)\s*")
AVEC_VALEUR = {"-p", "-mesg", "-format", "-selected-row", "-theme", "-theme-str", "-config", "-l", "-lines", "-sep", "-a", "-u",
               "-filter", "-window-title", "-matching", "-width", "-location", "-columns", "-display-columns", "-display-column-separator",
               "-eh", "-dpi", "-ballot-selected-str", "-ballot-unselected-str", "-select", "-only-match", "-ellipsize-mode", "-placeholder"}


def sortie(t):
    """écrit le choix exactement comme reçu (mêmes octets, même s'ils étaient mal encodés)"""
    sys.stdout.buffer.write((t + "\n").encode("utf-8", "surrogateescape")); sys.stdout.flush()


def lire_dmenu(args):
    """options de « rofi -dmenu » (seulement celles utiles ici) + les lignes reçues sur l'entrée standard"""
    o = {"prompt": "", "mesg": "", "format": "s", "ligne": 0, "no_custom": False, "markup": False, "sep": "\n"}
    i = 0
    while i < len(args):
        a = args[i]; v = args[i + 1] if i + 1 < len(args) else ""
        if a in AVEC_VALEUR or a.startswith("-kb-") or a.startswith("-me-"):
            if a.startswith("-kb-custom-") and a[11:].isdigit():          # raccourcis perso (ex. -kb-custom-1 "Control+s" → code de sortie 10)
                o.setdefault("kb", []).extend((int(a[11:]), t.strip()) for t in v.split(",") if t.strip())
            if a == "-p": o["prompt"] = v
            elif a == "-mesg": o["mesg"] = v
            elif a == "-format": o["format"] = v[:1] or "s"
            elif a == "-selected-row": o["ligne"] = int(v) if v.lstrip("-").isdigit() else 0
            elif a == "-sep": o["sep"] = v.encode().decode("unicode_escape") or "\n"
            i += 2; continue
        if a == "-no-custom": o["no_custom"] = True
        elif a == "-markup-rows": o["markup"] = True
        i += 1
    brut = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")   # 01/12 : accepte les octets mal encodés (presse-papiers) sans planter
    lignes = brut.split(o["sep"])
    if lignes and lignes[-1] == "": lignes.pop()
    items = []
    for n, l in enumerate(lignes):
        texte, _, meta = l.partition("\0")
        icone = ""
        for m in meta.split("\x1f")[1:2] if meta.startswith("icon") else []: icone = m
        vu = texte.encode("utf-8", "surrogateescape").decode("utf-8", "replace")      # ce qu'on AFFICHE (le texte renvoyé reste identique)
        vu = _re.sub(r"<[^>]+>", "", vu) if o["markup"] else vu
        import html as _h; vu = _h.unescape(vu) if o["markup"] else vu
        em = EMOJI.match(vu); emoji = ""
        if em and not icone: emoji = em.group(1); vu = vu[em.end():]
        vu = " ".join(vu.split()) or texte.strip() or " "
        items.append({"id": f"{n}", "index": n, "brut": texte, "nom": vu, "desc": "", "emoji": emoji, "icone": icone,
                      "cle": sans_accents(vu)})
    o["items"] = items
    return o


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("--dmenu", "--dmenu-vertical"):   # appelé par ~/.local/lib/sica-rofi/rofi à la place de « rofi -dmenu »
        global L, H, BANDE, AUTRES, VERT, TETE
        if sys.argv[1] == "--dmenu-vertical":           # menus avec du texte : bandes empilées, texte lisible à l'horizontale
            L, H, BANDE, AUTRES, VERT, TETE = 640, 660, 36, 12, True, 60
        dm = lire_dmenu(sys.argv[2:])
        app = Lanceur(dm); Gtk.main(); sys.exit(app.code)
    if not accordeon_choisi():                             # un autre thème choisi dans Super+Ctrl+R → l'ancien lanceur Rofi
        os.execvp("bash", ["bash", "-c", ROFI_DRUN])
    if not deroulant.basculer("lanceur"): return          # Super+D une 2e fois = ferme
    subprocess.run(["pkill", "-x", "rofi"], stderr=subprocess.DEVNULL)
    Lanceur(); Gtk.main()


if __name__ == "__main__":
    main()
