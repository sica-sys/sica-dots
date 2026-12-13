#!/usr/bin/env python3
"""📌 Épingles : la fenêtre de Super+Alt+P, style « frise du jour » en verre dépoli (maquette validée le 13/12 :
   https://claude.ai/artifact/Y6ibkx1zWD1iK5oRLnwgBc ; avant : HUD du 18/11).
   · la FRISE de la journée : les épingles qui ont une heure aujourd'hui sont posées à leur heure, trait rose = maintenant
   · la PILULE pour épingler (syntaxe des Notes : @demain 14h ~30m @@lieu rem:1h 2! #tag)
   · tes tâches du jour dans Super Productivity (Alt+1…5 = les épingler)
   · à droite, la PILE de toutes tes épingles (la 1re = celle de la carte sur l'écran) et le mini-écran pour choisir le coin.
   Le moteur reste Epingle.py (~/.local/state/taches-epinglees.json, rappels, carte, pastille Waybar). Re-lancer = fermer."""
import os, sys, math, threading, datetime as dt, gi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("epingle-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("epingle-sica")
from VerreFenetre import Verre, Gtk, Gdk, Pango, V, H, chiffre, lancer
gi.require_version("PangoCairo", "1.0"); from gi.repository import PangoCairo
import Epingle as E

CSS = """
button.carte { background-color: alpha(white, 0.07); border: 1px solid alpha(white, 0.16); border-radius: 18px; padding: 8px 12px; }
button.carte.on { background-color: alpha(@ACC, 0.24); border-color: alpha(@ACC, 0.85); }
button.carte label { color: #eef1fa; }
button.tache { background-color: transparent; border: 1px solid transparent; border-radius: 12px; padding: 3px 8px; }
button.tache:hover { background-color: alpha(white, 0.10); }
button.tache label { color: #eef1fa; }
"""


def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def arrondi(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2); cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()


def texte(cr, t, x, y, taille, alpha=1.0, gras=False, centre=True):
    lay = PangoCairo.create_layout(cr); lay.set_font_description(Pango.FontDescription(f"Inter {'Bold ' if gras else ''}{taille}")); lay.set_text(t, -1)
    w, h = lay.get_pixel_size(); cr.set_source_rgba(1, 1, 1, alpha); cr.move_to(x - (w / 2 if centre else 0), y - h / 2); PangoCairo.show_layout(cr, lay); return w


class Poste(Verre):
    def __init__(self):
        super().__init__("Épingles", "📌", "Super+Alt+P", (1000, 660), CSS)
        self.sel = 0; self.sp = []; self.confirme = False; self.l = []

        g = Gtk.Box(orientation=V, spacing=14); self.corps.pack_start(g, True, True, 0)
        fr = self.plaque(V, 4); g.pack_start(fr, False, False, 0)
        self.l_jour = self.lbl("", "t"); fr.pack_start(self.l_jour, False, False, 0)
        self.frise = Gtk.DrawingArea(); self.frise.set_size_request(-1, 170); self.frise.connect("draw", self.dessin_frise)
        self.frise.add_events(Gdk.EventMask.BUTTON_PRESS_MASK); self.frise.connect("button-press-event", self.clic_frise); fr.pack_start(self.frise, False, False, 0)
        self.l_sans = self.lbl("", "doux"); fr.pack_start(self.l_sans, False, False, 0)
        GLib.timeout_add_seconds(30, lambda: (self.frise.queue_draw(), True)[1])

        pil = self.plaque(H, 10, "pilule"); g.pack_start(pil, False, False, 0)
        pil.pack_start(self.lbl("📌", "grand"), False, False, 0)
        self.t = self.cls(Gtk.Entry(), "nu"); self.t.set_placeholder_text("épingler…   @demain 14h  ~30m  @@lieu  rem:1h  2!  #tag")
        self.t.connect("activate", lambda *_: self.epingler(self.t.get_text())); pil.pack_start(self.t, True, True, 0); pil.pack_end(self.kbd("Entrée"), False, False, 0)

        sp = self.plaque(V, 2); g.pack_start(sp, True, True, 0)
        sp.pack_start(self.lbl("✅ SUPER PRODUCTIVITY · AUJOURD'HUI · ALT+1…5 = ÉPINGLER", "t"), False, False, 0)
        self.sp_boite = Gtk.Box(orientation=V, spacing=0); sp.pack_start(self.sp_boite, False, False, 0)
        self.sp_boite.pack_start(self.lbl("Lecture de Super Productivity…", "doux"), False, False, 0)

        d = Gtk.Box(orientation=V, spacing=10); d.set_size_request(290, -1); self.corps.pack_start(d, False, False, 0)
        d.pack_start(self.lbl("SUR L'ÉCRAN · ↑↓ CHOISIR · ESPACE = FAIT · SUPPR = RETIRER", "t", wrap=True), False, False, 0)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); d.pack_start(sc, True, True, 0)
        self.pile = Gtk.Box(orientation=V, spacing=8); sc.add(self.pile)
        c = self.plaque(H, 12); d.pack_start(c, False, False, 0)
        self.mini = Gtk.DrawingArea(); self.mini.set_size_request(130, 76); self.mini.connect("draw", self.dessin_mini)
        self.mini.add_events(Gdk.EventMask.BUTTON_PRESS_MASK); self.mini.connect("button-press-event", self.clic_mini); c.pack_start(self.mini, False, False, 0)
        cc = Gtk.Box(orientation=V, spacing=6); cc.set_valign(Gtk.Align.CENTER); c.pack_start(cc, True, True, 0)
        cc.pack_start(self.lbl("📐 LA CARTE", "t"), False, False, 0)
        self.l_carte = self.lbl("", "doux", wrap=True); cc.pack_start(self.l_carte, False, False, 0)
        cc.pack_start(self.bouton("👁️ Afficher · Ctrl+V", self.afficher), False, False, 0)

        self.aide([("Entrée", "épingler"), ("↑↓", "choisir"), ("Espace", "fait"), ("Suppr", "retirer"), ("Ctrl+Suppr", "tout retirer"),
                   ("Alt+1…5", "tâche du jour"), ("Alt+flèches", "coin"), ("Échap", "fermer")])
        self.connect("key-press-event", self.touche)
        self.maj(); self.show_all(); self.t.grab_focus()
        threading.Thread(target=lambda: GLib.idle_add(self.montrer_sp, E.taches_sp()), daemon=True).start()

    # ── données
    def heure_du_jour(self, p):
        _, info = E.analyser(p["texte"])
        if info.get("heure") and (info.get("date") in (None, dt.date.today())): return info["heure"][0] + info["heure"][1] / 60
        return None

    def maj(self):
        self.l = E.charger(); self.sel = max(0, min(self.sel, len(self.l) - 1))
        for c in self.pile.get_children(): c.destroy()
        if not self.l: self.pile.pack_start(self.lbl("Aucune épingle. Écris-en une dans la pilule, puis Entrée.", "doux", wrap=True), False, False, 0)
        self.cartes = []
        for i, p in enumerate(self.l):
            titre, detail, prio = E.decoder(p["texte"])
            b = self.cls(Gtk.Button(), "carte"); bx = Gtk.Box(orientation=V, spacing=1); b.add(bx)
            t = self.lbl(f"{E.PRIOS[prio][0] if prio else '📌'}  {titre}", "nom"); t.set_ellipsize(Pango.EllipsizeMode.END); bx.pack_start(t, False, False, 0)
            dd = self.lbl(detail or "sans échéance", "doux"); dd.set_ellipsize(Pango.EllipsizeMode.END); bx.pack_start(dd, False, False, 0)
            b.set_tooltip_text(p["texte"]); b.connect("clicked", lambda _b, i=i: self.choisir(i))
            if i: b.set_opacity(max(0.55, 1 - 0.12 * i))
            self.pile.pack_start(b, False, False, 0); self.cartes.append(b)
        self.choisir(self.sel, montrer=False); self.pile.show_all()
        n = len(self.l); h = [p for p in self.l if self.heure_du_jour(p) is not None]
        J = ["LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI", "DIMANCHE"]; a = dt.datetime.now()
        self.l_jour.set_text(f"{J[a.weekday()]} {a.day} · {n} ÉPINGLE{'S' if n > 1 else ''} · {len(h)} AUJOURD'HUI À HEURE FIXE")
        self.l_sans.set_text(f"+ {n - len(h)} sans heure aujourd'hui (dans la pile à droite)" if n - len(h) else "")
        self.l_carte.set_text(f"coin : {E.reglages()['coin']} · " + ("affichée" if E.carte_active() else ("masquée" if os.path.exists(E.MASQUEE) else "pas affichée")))
        self.frise.queue_draw(); self.mini.queue_draw()

    def choisir(self, i, montrer=True):
        if not self.l: return
        self.sel = max(0, min(i, len(self.l) - 1)); self.confirme = False
        for j, b in enumerate(self.cartes): self.on(b, j == self.sel)
        self.frise.queue_draw()
        if montrer: self.dire(E.resume(self.l[self.sel], 80))

    # ── frise
    def bornes(self):
        hs = [self.heure_du_jour(p) for p in self.l]; hs = [h for h in hs if h is not None]
        n = dt.datetime.now(); m = n.hour + n.minute / 60
        return min([8, math.floor(m)] + [math.floor(h) for h in hs]), max([22, math.ceil(m)] + [math.ceil(h) for h in hs])

    def dessin_frise(self, w, cr):
        W, Hh = w.get_allocated_width(), w.get_allocated_height(); a, b = self.bornes(); m0, m1 = 30, W - 30
        X = lambda h: m0 + (h - a) / max(1, b - a) * (m1 - m0); ya = Hh - 40
        cr.set_source_rgba(1, 1, 1, 0.25); cr.set_line_width(2); cr.move_to(m0, ya); cr.line_to(m1, ya); cr.stroke()
        pas = 2 if b - a > 10 else 1
        for h in range(a, b + 1, pas): texte(cr, f"{h}h", X(h), ya + 16, 9, 0.55)
        n = dt.datetime.now(); xm = X(n.hour + n.minute / 60)
        cr.set_source_rgba(1, 0.31, 0.55, 1); cr.set_line_width(2); cr.move_to(xm, 34); cr.line_to(xm, ya + 6); cr.stroke()
        texte(cr, f"maintenant {n:%H:%M}", xm, 22, 8.5, 0.9)
        r, g, bb = rgb(self.ACC); self.zones = []; rangs = []
        for i, p in enumerate(self.l):
            h = self.heure_du_jour(p)
            if h is None: continue
            titre = E.decoder(p["texte"])[0]; titre = titre if len(titre) <= 22 else titre[:21] + "…"
            lay = PangoCairo.create_layout(cr); lay.set_font_description(Pango.FontDescription("Inter 9.5")); lay.set_text(titre, -1); tw = lay.get_pixel_size()[0] + 24
            x = max(4, min(W - tw - 4, X(h) - tw / 2)); rang = 0
            while any(rg == rang and not (x + tw < x2 or x > x2 + w2) for rg, x2, w2 in rangs): rang += 1
            rangs.append((rang, x, tw)); y = ya - 58 - rang * 34
            cr.set_source_rgba(1, 1, 1, 0.35); cr.set_line_width(1.5); cr.move_to(X(h), y + 26); cr.line_to(X(h), ya); cr.stroke()
            cr.arc(X(h), ya, 4, 0, 2 * math.pi); cr.set_source_rgba(r, g, bb, 1); cr.fill()
            arrondi(cr, x, y, tw, 26, 13); on = i == self.sel
            cr.set_source_rgba(r, g, bb, 0.30) if on else cr.set_source_rgba(1, 1, 1, 0.10); cr.fill_preserve()
            cr.set_source_rgba(r, g, bb, 0.95) if on else cr.set_source_rgba(1, 1, 1, 0.25); cr.set_line_width(1); cr.stroke()
            texte(cr, titre, x + tw / 2, y + 13, 9.5, 1.0, gras=on); self.zones.append((x, y, tw, 26, i))
        if not self.zones: texte(cr, "Rien à heure fixe aujourd'hui · ex. : « Réviser OSI @aujourd'hui 20h »", W / 2, ya - 50, 10, 0.5)

    def clic_frise(self, _w, ev):
        for x, y, w, h, i in getattr(self, "zones", []):
            if x <= ev.x <= x + w and y <= ev.y <= y + h: self.choisir(i); return True
        return True

    # ── mini-écran du coin
    def dessin_mini(self, w, cr):
        W, Hh = w.get_allocated_width(), w.get_allocated_height(); r, g, b = rgb(self.ACC)
        arrondi(cr, 1, 1, W - 2, Hh - 2, 10); cr.set_source_rgba(1, 1, 1, 0.3); cr.set_line_width(1.5); cr.stroke()
        coin = E.reglages()["coin"]; self.rects = {}
        for k in E.COINS:
            x = 7 if "gauche" in k else W - 7 - 40; y = 7 if "haut" in k else Hh - 7 - 20; self.rects[k] = (x, y)
            arrondi(cr, x, y, 40, 20, 5)
            if k == coin: cr.set_source_rgba(r, g, b, 0.5); cr.fill_preserve(); cr.set_source_rgba(r, g, b, 1)
            else: cr.set_source_rgba(1, 1, 1, 0.25)
            cr.set_line_width(1); cr.stroke()

    def clic_mini(self, _w, ev):
        W, Hh = self.mini.get_allocated_width(), self.mini.get_allocated_height()
        self.coin(("haut" if ev.y < Hh / 2 else "bas") + "-" + ("gauche" if ev.x < W / 2 else "droite")); return True

    # ── clavier
    def touche(self, w, e):
        k = Gdk.keyval_name(e.keyval) or ""; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; alt = e.state & Gdk.ModifierType.MOD1_MASK
        vide = not self.t.get_text()
        if k == "Escape":
            if not vide: self.t.set_text(""); return True
            self.close(); return True
        if alt and chiffre(e) is not None:
            i = chiffre(e)
            if i < len(self.sp): self.epingler(self.sp[i])
            return True
        if alt and k in ("Left", "Right", "Up", "Down"):
            c = E.reglages()["coin"]; v, hz = c.split("-")
            if k in ("Up", "Down"): v = "haut" if k == "Up" else "bas"
            else: hz = "gauche" if k == "Left" else "droite"
            self.coin(f"{v}-{hz}"); return True
        if ctrl and k in ("v", "V"): self.afficher(); return True
        if ctrl and k == "Delete":
            if not self.confirme: self.confirme = True; self.dire("⚠️ Ctrl+Suppr encore une fois = retirer TOUTES les épingles"); return True
            self.tout(); return True
        if vide and k in ("Up", "Left"): self.choisir(self.sel - 1); return True
        if vide and k in ("Down", "Right"): self.choisir(self.sel + 1); return True
        if vide and k == "space" and self.l: self.retirer(self.l[self.sel]["id"], "✅ faite"); return True
        if vide and k == "Delete" and self.l: self.retirer(self.l[self.sel]["id"], "✕ retirée"); return True
        return False

    # ── actions
    def montrer_sp(self, ts):
        for c in self.sp_boite.get_children(): c.destroy()
        self.sp = ts or []
        if ts is None: self.sp_boite.pack_start(self.lbl("Super Productivity ne répond pas : ouvre-le, ou épingle un texte dans la pilule.", "doux", wrap=True), False, False, 0)
        elif not ts: self.sp_boite.pack_start(self.lbl("Aucune tâche aujourd'hui.", "doux"), False, False, 0)
        for i, t in enumerate(self.sp[:9]):
            b = self.cls(Gtk.Button(), "tache"); bx = Gtk.Box(spacing=8); b.add(bx)
            bx.pack_start(self.lbl(str(i + 1), "doux"), False, False, 0)
            x = self.lbl(t); x.set_ellipsize(Pango.EllipsizeMode.END); bx.pack_start(x, True, True, 0)
            b.set_tooltip_text("Épingler cette tâche"); b.connect("clicked", lambda _b, t=t: self.epingler(t)); self.sp_boite.pack_start(b, False, False, 0)
        self.sp_boite.show_all(); return False

    def epingler(self, t):
        t = t.strip()
        if not t: return
        E.ajouter(t); self.t.set_text(""); self.dire(f"📌 épinglée · {t[:60]}", ok=True)
        GLib.timeout_add(500, lambda: (self.maj(), False)[1])

    def retirer(self, i, quoi):
        E.retirer_id(i); self.dire(quoi, ok=True); self.maj()

    def tout(self):
        E.tout_retirer(); self.confirme = False; self.dire("🗑️ toutes les épingles retirées", ok=True); self.maj()

    def coin(self, k):
        E.regler(coin=k); E.lancer_carte(force=True); self.dire(f"📐 carte en {k}", ok=True); self.maj()

    def afficher(self):
        try: os.remove(E.MASQUEE)
        except OSError: pass
        E.lancer_carte(force=True); GLib.timeout_add(800, lambda: (self.maj(), False)[1])


if __name__ == "__main__":
    Poste(); Gtk.main()
