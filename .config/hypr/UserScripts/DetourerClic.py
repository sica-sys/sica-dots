#!/usr/bin/env python3
"""✂️ Détourer au clic : la fenêtre (style HUD du Bureau, maquette validée le 19/11).
   DetourerClic.py IMAGE [IMAGE…]   (lancé par Super+Z → 🧰 Outils → Détourer, après le choix dans yazi)
   Clic gauche = garder · clic droit = enlever · mode « Cadre » = entourer le sujet · aperçu transparent à droite.
   Méthode « Au clic » (SAM, ~/.rembg/models/sam) ou « Automatique » (bria-rmbg / isnet-anime / u2net, comme avant).
   Le calcul est fait par DetourerMoteur.py (python du .venv de l'éditeur Fastfetch). Résultats : ~/Pictures/Convertis/NOM-detoure.png
   (jamais d'écrasement, l'original n'est jamais touché). Re-lancer = fermer."""
import os, sys, json, threading, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("detourer-clic"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("detourer-sica")
from HudFenetre import Hud, Gtk, Pango, V, lancer
from gi.repository import Gdk, GdkPixbuf

PY = os.path.expanduser("~/.local/share/simple-fastfetch-theme-manager/.venv/bin/python")
SORTIE = os.path.expanduser("~/Pictures/Convertis")


def nom_libre(base, suffixe="-detoure"):
    d = os.path.join(SORTIE, f"{base}{suffixe}.png"); n = 2
    while os.path.exists(d): d = os.path.join(SORTIE, f"{base}{suffixe}-{n}.png"); n += 1
    return d


class Poste(Hud):
    def __init__(self, images):
        super().__init__("Détourer", "✂", "切抜", aide=None, taille=(1080, 720))
        self.images = images; self.i = 0; self.points = []; self.cadre = None; self.mode = "points"; self.methode = "sam"; self.modele = "bria-rmbg"
        self.pix = None; self.apercu = None; self.taille = (1, 1); self.occupe = False; self.encore = False; self.tirage = None
        self.entete(["Outils", "Détourer"], "Détourer", "au clic", "SAM · SUR TON PC")
        self.centre.pack_start(self.lbl("Clique sur ce que tu veux garder (souvent 1 clic suffit). Clic droit sur ce qui doit partir. "
                                        "Ou « ▭ Cadre » pour entourer le sujet.", "astuce", wrap=True), False, False, 0)
        duo = Gtk.Box(spacing=10, homogeneous=True); self.centre.pack_start(duo, False, False, 0)
        # 01 image
        c = self.carte(1, "Ton image", "0 point", True); self.c1 = c
        self.zone = Gtk.DrawingArea(); self.zone.set_size_request(-1, 300); self.zone.connect("draw", self.dessin_image)
        self.zone.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK)
        self.zone.connect("button-press-event", self.appui); self.zone.connect("motion-notify-event", self.glisse); self.zone.connect("button-release-event", self.relache)
        c.pack_start(self.zone, True, True, 0)
        self.chips_mode = self.chips([("points", "🎯 Points"), ("cadre", "▭ Cadre")], "points", lambda m: setattr(self, "mode", m))
        c.pack_start(self.rangee(self.chips_mode, self.bouton("↩ Annuler le dernier", self.annuler), self.bouton("🗑 Tout effacer", self.effacer)), False, False, 0)
        c.pack_start(self.lbl("CLIC GAUCHE = GARDER · CLIC DROIT = ENLEVER · CTRL+Z = ANNULER", "meta"), False, False, 0)
        duo.pack_start(c, True, True, 0)
        # 02 aperçu
        c = self.carte(2, "Aperçu (fond transparent)", "en attente", False); self.c2 = c
        self.zone2 = Gtk.DrawingArea(); self.zone2.set_size_request(-1, 300); self.zone2.connect("draw", self.dessin_apercu); c.pack_start(self.zone2, True, True, 0)
        c.pack_start(self.rangee(self.bouton("💾 Enregistrer le PNG", self.enregistrer, "plein"), self.bouton("📋 Copier l'image", self.copier),
                                 self.bouton("🖼️ Mettre un fond de couleur…", self.fond)), False, False, 0)
        self.dest = self.lbl("", "meta"); self.dest.set_ellipsize(Pango.EllipsizeMode.START); c.pack_start(self.dest, False, False, 0)
        duo.pack_start(c, True, True, 0)
        # 03 méthode · 04 finition
        duo2 = Gtk.Box(spacing=10, homogeneous=True); self.centre.pack_start(duo2, False, False, 0)
        c = self.carte(3, "Méthode")
        c.pack_start(self.chips([("sam", "🎯 Au clic (SAM, précis)"), ("auto", "⚡ Automatique (comme avant)")], "sam", self.choisir_methode), False, False, 0)
        c.pack_start(self.chips([("bria-rmbg", "bria-rmbg"), ("isnet-anime", "isnet-anime"), ("u2net", "u2net")], "bria-rmbg", self.choisir_modele), False, False, 0)
        c.pack_start(self.lbl("« Automatique » = l'outil devine le sujet tout seul (ton détourage d'avant, modèle au choix). « Au clic » = c'est toi qui choisis.",
                              "cd", wrap=True), False, False, 0)
        duo2.pack_start(c, True, True, 0)
        c = self.carte(4, "Finition")
        self.adouci = self.curseur(c, "Bord adouci", 0, 10, 1); self.marge = self.curseur(c, "Garder un peu autour", 0, 10, 0)
        self.b_prec = self.bouton("⬅ Image précédente", lambda: self.aller(-1)); self.b_suiv = self.bouton("Image suivante ➡", lambda: self.aller(1))
        c.pack_start(self.rangee(self.b_prec, self.b_suiv), False, False, 0)
        self.n_img = self.lbl("", "meta"); c.pack_start(self.n_img, False, False, 0)
        duo2.pack_start(c, True, True, 0)
        self.connect("key-press-event", lambda _w, e: (self.annuler(), True)[1] if e.keyval in (Gdk.KEY_z, Gdk.KEY_Z) and e.state & Gdk.ModifierType.CONTROL_MASK else False)
        self.connect("destroy", lambda *_: self.moteur and self.moteur.terminate())
        self.moteur = None; self.show_all(); self.demarrer()

    # ── petits outils ──
    def curseur(self, c, texte, a, b, v):
        l = Gtk.Box(spacing=8); l.pack_start(self.lbl(texte, "cd"), False, False, 0)
        s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, a, b, 1); s.set_value(v); s.set_digits(0); s.set_hexpand(True)
        s.connect("value-changed", lambda *_: GLib.timeout_add(250, lambda: (self.recalculer() if not s.has_grab() else None, False)[1]))
        l.pack_start(s, True, True, 0); l.pack_start(self.lbl("PX", "meta"), False, False, 0); c.pack_start(l, False, False, 0); return s

    def etat(self, t): self.statut.set_markup(t)

    # ── moteur (rembg dans son .venv) ──
    def demarrer(self):
        self.etat("STATUS: DÉMARRAGE DU MOTEUR…")
        self.moteur = subprocess.Popen([PY, os.path.join(HERE, "DetourerMoteur.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, text=True, bufsize=1)
        threading.Thread(target=self.lire, daemon=True).start()

    def lire(self):
        for l in self.moteur.stdout:
            try: d = json.loads(l)
            except ValueError: continue
            GLib.idle_add(self.reponse, d)

    def envoyer(self, **d):
        try: self.moteur.stdin.write(json.dumps(d, ensure_ascii=False) + "\n"); self.moteur.stdin.flush()
        except Exception as e: self.etat(f"STATUS: ⚠️ moteur arrêté ({e})")

    def reponse(self, d):
        ok = d.get("ok")
        if ok == "pret": self.ouvrir()
        elif ok == "ouvert":
            self.taille = (d["w"], d["h"])
            self.etat(f"STATUS: <span foreground='#5fd38d'>PRÊT</span> · {GLib.markup_escape_text(os.path.basename(self.images[self.i]))} · "
                      f"{'clique sur le sujet' if self.methode == 'sam' else 'calcul automatique…'}")
            if self.methode == "auto": self.recalculer()
        elif ok in ("apercu", "vide"):
            self.occupe = False
            if ok == "apercu":
                try: self.apercu = GdkPixbuf.Pixbuf.new_from_file(d["png"])
                except Exception: self.apercu = None
                self.etat_carte(self.c2, f"calculé · {d['s']} s", True)
                self.etat(f"STATUS: <span foreground='#5fd38d'>APERÇU PRÊT</span> · {sum(1 for p in self.points if p[2])} à garder · "
                          f"{sum(1 for p in self.points if not p[2])} à enlever")
            else: self.apercu = None; self.etat_carte(self.c2, "en attente", False)
            self.zone2.queue_draw()
            if self.encore: self.encore = False; self.recalculer()
        elif ok == "enregistre":
            self.dest.set_text("→ " + d["dest"].replace(os.path.expanduser("~"), "~"))
            self.etat(f"STATUS: <span foreground='#5fd38d'>💾 ENREGISTRÉ</span> · {GLib.markup_escape_text(os.path.basename(d['dest']))}")
        elif d.get("erreur"): self.occupe = False; self.etat(f"STATUS: ⚠️ {GLib.markup_escape_text(d['erreur'][:120])}")
        return False

    def ouvrir(self):
        f = self.images[self.i]; self.points = []; self.cadre = None; self.apercu = None
        try: self.pix = GdkPixbuf.Pixbuf.new_from_file(f)
        except Exception: self.pix = None
        self.n_img.set_text(f"IMAGE {self.i + 1} SUR {len(self.images)} · {os.path.basename(f).upper()}")
        self.b_prec.set_sensitive(self.i > 0); self.b_suiv.set_sensitive(self.i < len(self.images) - 1)
        self.etat("STATUS: ANALYSE DE L'IMAGE… (la 1re fois ≈ 10 s, ensuite chaque clic ≈ 0,5 s)")
        self.maj_points(); self.zone.queue_draw(); self.zone2.queue_draw(); self.envoyer(cmd="ouvrir", image=f)

    def recalculer(self):
        if self.occupe: self.encore = True; return
        if self.methode == "sam" and not self.points and not self.cadre:
            self.apercu = None; self.zone2.queue_draw(); self.etat_carte(self.c2, "en attente", False); return
        self.occupe = True; self.etat_carte(self.c2, "calcul…", True)
        self.envoyer(cmd="calculer", methode=self.methode, modele=self.modele, points=self.points, cadre=self.cadre,
                     adouci=self.adouci.get_value(), marge=self.marge.get_value())

    # ── dessin ──
    def cadrage(self, z):
        W, H = z.get_allocated_width(), z.get_allocated_height(); w, h = self.taille
        s = min(W / w, H / h); return s, (W - w * s) / 2, (H - h * s) / 2

    def dessin_image(self, z, cr):
        if not self.pix: return
        s, ox, oy = self.cadrage(z); p = self.pix.scale_simple(max(1, int(self.taille[0] * s)), max(1, int(self.taille[1] * s)), GdkPixbuf.InterpType.BILINEAR)
        Gdk.cairo_set_source_pixbuf(cr, p, ox, oy); cr.paint()
        import math
        if self.cadre or self.tirage:
            x1, y1, x2, y2 = self.tirage or self.cadre
            cr.set_source_rgb(*[int(self.ACC[i:i + 2], 16) / 255 for i in (1, 3, 5)]); cr.set_line_width(2); cr.set_dash([6, 4])
            cr.rectangle(ox + min(x1, x2) * s, oy + min(y1, y2) * s, abs(x2 - x1) * s, abs(y2 - y1) * s); cr.stroke(); cr.set_dash([])
        for x, y, l in self.points:
            cx, cy = ox + x * s, oy + y * s
            cr.arc(cx, cy, 10, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill()
            cr.arc(cx, cy, 8, 0, 2 * math.pi); cr.set_source_rgb(*((0.37, 0.83, 0.55) if l else (1, 0.42, 0.48))); cr.fill()
            cr.set_source_rgb(1, 1, 1); cr.set_line_width(2.2)
            cr.move_to(cx - 4, cy); cr.line_to(cx + 4, cy)
            if l: cr.move_to(cx, cy - 4); cr.line_to(cx, cy + 4)
            cr.stroke()

    def dessin_apercu(self, z, cr):
        W, H = z.get_allocated_width(), z.get_allocated_height(); c = 12
        for j in range(0, H, c):
            for i in range(0, W, c):
                g = 0.17 if (i // c + j // c) % 2 else 0.11; cr.set_source_rgb(g, g, g + 0.02); cr.rectangle(i, j, c, c); cr.fill()
        if not self.apercu: return
        w, h = self.apercu.get_width(), self.apercu.get_height(); s = min(W / w, H / h)
        p = self.apercu.scale_simple(max(1, int(w * s)), max(1, int(h * s)), GdkPixbuf.InterpType.BILINEAR)
        Gdk.cairo_set_source_pixbuf(cr, p, (W - w * s) / 2, (H - h * s) / 2); cr.paint()

    # ── souris ──
    def vers_image(self, ev):
        s, ox, oy = self.cadrage(self.zone); x, y = (ev.x - ox) / s, (ev.y - oy) / s
        return (x, y) if 0 <= x <= self.taille[0] and 0 <= y <= self.taille[1] else None

    def appui(self, _z, ev):
        p = self.vers_image(ev)
        if not p or self.methode != "sam": return True
        if self.mode == "cadre" and ev.button == 1: self.tirage = [p[0], p[1], p[0], p[1]]; return True
        if ev.button in (1, 3): self.points.append([round(p[0]), round(p[1]), 1 if ev.button == 1 else 0]); self.maj_points(); self.recalculer()
        return True

    def glisse(self, _z, ev):
        if self.tirage and ev.state & Gdk.ModifierType.BUTTON1_MASK:
            p = self.vers_image(ev)
            if p: self.tirage[2], self.tirage[3] = p; self.zone.queue_draw()
        return True

    def relache(self, _z, ev):
        if self.tirage:
            x1, y1, x2, y2 = self.tirage; self.tirage = None
            if abs(x2 - x1) > 8 and abs(y2 - y1) > 8: self.cadre = [round(min(x1, x2)), round(min(y1, y2)), round(max(x1, x2)), round(max(y1, y2))]; self.recalculer()
            self.maj_points()
        return True

    def maj_points(self):
        n = len(self.points); self.etat_carte(self.c1, f"{n} point{'s' if n > 1 else ''}" + (" + cadre" if self.cadre else ""), bool(n or self.cadre)); self.zone.queue_draw()

    def annuler(self):
        if self.points: self.points.pop()
        elif self.cadre: self.cadre = None
        self.maj_points(); self.recalculer()

    def effacer(self): self.points = []; self.cadre = None; self.maj_points(); self.recalculer()

    def choisir_methode(self, m):
        self.methode = m; self.etat(f"STATUS: méthode : {'au clic (SAM)' if m == 'sam' else 'automatique'}"); self.recalculer()

    def choisir_modele(self, m):
        self.modele = m
        if self.methode == "auto": self.recalculer()

    def aller(self, d):
        self.i = max(0, min(len(self.images) - 1, self.i + d)); self.ouvrir()

    # ── résultat ──
    def base(self): return os.path.splitext(os.path.basename(self.images[self.i]))[0]

    def enregistrer(self, fond=None):
        if not self.apercu: self.etat("STATUS: ⚠️ rien à enregistrer : clique d'abord sur le sujet"); return
        self.envoyer(cmd="enregistrer", dest=nom_libre(self.base(), "-detoure" if not fond else "-fond"), fond=fond)

    def copier(self):
        if not self.apercu: return
        self.enregistrer()
        def apres():
            f = self.dest.get_text().replace("→ ", "").replace("~", os.path.expanduser("~"), 1)
            if os.path.isfile(f):
                with open(f, "rb") as x: subprocess.run(["wl-copy", "--type", "image/png"], stdin=x)
                self.etat("STATUS: <span foreground='#5fd38d'>📋 IMAGE COPIÉE</span> · colle-la avec Ctrl+V")
            return False
        GLib.timeout_add(1500, apres)

    def fond(self):
        if not self.apercu: return
        d = Gtk.ColorChooserDialog(title="Couleur du fond", transient_for=self); d.set_use_alpha(False)
        if d.run() == Gtk.ResponseType.OK:
            c = d.get_rgba(); self.enregistrer(fond="#%02x%02x%02x" % (int(c.red * 255), int(c.green * 255), int(c.blue * 255)))
        d.destroy()


if __name__ == "__main__":
    imgs = [os.path.abspath(a) for a in sys.argv[1:] if os.path.isfile(a)]
    if not imgs: print("Usage : DetourerClic.py IMAGE [IMAGE…]"); sys.exit(1)
    Poste(imgs); Gtk.main()
