#!/usr/bin/env python3
"""✂️ Détourer au clic : la fenêtre, style « atelier » en verre dépoli (maquette validée le 13/12 :
   https://claude.ai/artifact/25tbsspGp8dZyEXamuyN3J ; avant : HUD du 19/11).
   DetourerClic.py IMAGE [IMAGE…]   (lancé par Super+Z → 🧰 Outils → Détourer, après le choix dans yazi)
   · l'image prend toute la place, COUPÉE EN DEUX : l'original à gauche de la ligne, le résultat détouré (sur damier) à droite ;
     ← → fait glisser la ligne pour comparer
   · à gauche, les OUTILS flottants : G garder · E enlever · C cadre (entourer le sujet) · Ctrl+Z annuler · Suppr tout effacer
     (clic droit = toujours « enlever »)
   · à droite, la MÉTHODE (M : au clic SAM / automatique + modèle), la FINITION (bords doux, garder un peu autour) et l'enregistrement
   · en bas, la PELLICULE des images choisies (Tab = suivante, Maj+Tab = précédente).
   Le calcul est fait par DetourerMoteur.py (python du .venv de l'éditeur Fastfetch). Résultats : ~/Pictures/Convertis/NOM-detoure.png
   (jamais d'écrasement, l'original n'est jamais touché). Re-lancer = fermer."""
import os, sys, json, math, threading, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("detourer-clic"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("detourer-sica")
from VerreFenetre import Verre, Gtk, Gdk, Pango, V, H, lancer
from gi.repository import GdkPixbuf

PY = os.path.expanduser("~/.local/share/simple-fastfetch-theme-manager/.venv/bin/python")
SORTIE = os.path.expanduser("~/Pictures/Convertis")
MODELES = [("bria-rmbg", "📷 photo"), ("isnet-anime", "🎨 dessin"), ("u2net", "⚡ rapide")]

CSS = """
.flotte { background-color: alpha(#10111c, 0.85); }
button.ic label { font-size: 18px; }
button.ic label.lettre { font-size: 9px; font-weight: 700; color: alpha(white, 0.7); }
button.film { background-color: transparent; border: 2px solid transparent; border-radius: 10px; padding: 0; }
button.film.on { border-color: @ACC; }
"""


def nom_libre(base, suffixe="-detoure"):
    d = os.path.join(SORTIE, f"{base}{suffixe}.png"); n = 2
    while os.path.exists(d): d = os.path.join(SORTIE, f"{base}{suffixe}-{n}.png"); n += 1
    return d


def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


class Poste(Verre):
    def __init__(self, images):
        super().__init__("Détourer", "✂️", "atelier · SAM sur ton PC", (1080, 720), CSS)
        self.images = images; self.i = 0; self.points = []; self.cadre = None; self.mode = "garder"; self.methode = "sam"; self.modele = "bria-rmbg"
        self.pix = None; self.apercu = None; self.taille = (1, 1); self.occupe = False; self.encore = False; self.tirage = None; self.coupe = 0.5
        self.moteur = None; self.dest_f = None

        ov = Gtk.Overlay(); self.corps.pack_start(ov, True, True, 0)
        self.zone = Gtk.DrawingArea(); self.zone.connect("draw", self.dessiner)
        self.zone.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK)
        self.zone.connect("button-press-event", self.appui); self.zone.connect("motion-notify-event", self.glisse); self.zone.connect("button-release-event", self.relache)
        ov.add(self.zone)

        # outils (gauche)
        o = self.plaque(V, 6, "flotte"); o.set_halign(Gtk.Align.START); o.set_valign(Gtk.Align.CENTER); o.set_margin_start(14); ov.add_overlay(o)
        self.b_mode = {}
        for k, ic, l, tip in (("garder", "✚", "G", "Garder : clique sur le sujet"), ("enlever", "━", "E", "Enlever : clique sur ce qui doit partir (ou clic droit)"),
                              ("cadre", "⬚", "C", "Cadre : entoure le sujet en glissant")):
            b = self.outil(ic, l, tip, lambda k=k: self.choisir_mode(k)); o.pack_start(b, False, False, 0); self.b_mode[k] = b
        o.pack_start(Gtk.Separator(), False, False, 2)
        o.pack_start(self.outil("↶", "^Z", "Annuler le dernier point (Ctrl+Z)", self.annuler), False, False, 0)
        o.pack_start(self.outil("🗑", "Suppr", "Tout effacer (Suppr)", self.effacer), False, False, 0)

        # réglages (droite)
        r = self.plaque(V, 6, "flotte"); r.set_halign(Gtk.Align.END); r.set_valign(Gtk.Align.START); r.set_margin_end(14); r.set_margin_top(14); r.set_size_request(240, -1); ov.add_overlay(r)
        r.pack_start(self.lbl("MÉTHODE · M", "t"), False, False, 0)
        self.b_meth = {}
        for k, t in (("sam", "✋ Au clic (SAM, précis)"), ("auto", "🤖 Automatique")):
            b = self.bouton(t, lambda k=k: self.choisir_methode(k)); r.pack_start(b, False, False, 0); self.b_meth[k] = b
        self.boite_mod = Gtk.Box(spacing=4); r.pack_start(self.boite_mod, False, False, 0); self.b_mod = {}
        for k, t in MODELES:
            b = self.bouton(t, lambda k=k: self.choisir_modele(k), tip=k); self.boite_mod.pack_start(b, True, True, 0); self.b_mod[k] = b
        x = self.lbl("FINITION", "t"); x.set_margin_top(8); r.pack_start(x, False, False, 0)
        self.adouci = self.curseur(r, "Bords doux", 0, 10, 1); self.marge = self.curseur(r, "Garder un peu autour", 0, 10, 0)
        x = self.lbl("RÉSULTAT", "t"); x.set_margin_top(8); r.pack_start(x, False, False, 0)
        r.pack_start(self.bouton("💾 Enregistrer le PNG · Ctrl+S", self.enregistrer, "p", "plein"), False, False, 0)
        r.pack_start(self.bouton("📋 Copier l'image · Ctrl+C", self.copier), False, False, 0)
        r.pack_start(self.bouton("🖼️ Mettre un fond de couleur…", self.fond), False, False, 0)
        self.dest = self.lbl("", "doux", wrap=True); self.dest.set_max_width_chars(28); r.pack_start(self.dest, False, False, 0)

        # pellicule (bas)
        self.film = self.plaque(H, 8, "flotte"); self.film.set_halign(Gtk.Align.CENTER); self.film.set_valign(Gtk.Align.END); self.film.set_margin_bottom(12); ov.add_overlay(self.film)
        self.b_film = []
        for j, f in enumerate(images):
            b = self.cls(Gtk.Button(), "film"); b.set_tooltip_text(os.path.basename(f))
            try: b.set_image(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(f, 64, 44, True)))
            except Exception: b.set_label(str(j + 1))
            b.set_always_show_image(True); b.connect("clicked", lambda _b, j=j: self.aller_a(j)); self.film.pack_start(b, False, False, 0); self.b_film.append(b)
        self.film.pack_start(self.lbl("", "doux"), False, False, 0); self.n_img = self.film.get_children()[-1]

        self.aide([("G", "garder"), ("E", "enlever"), ("C", "cadre"), ("clic", "poser un point"), ("←→", "comparer"), ("M", "méthode"),
                   ("Tab", "image suivante"), ("Ctrl+S", "PNG transparent"), ("Échap", "fermer")])
        self.connect("key-press-event", self.touche)
        self.connect("destroy", lambda *_: self.moteur and self.moteur.terminate())
        self.choisir_mode("garder", dire=False); self.choisir_methode("sam", calc=False); self.choisir_modele("bria-rmbg", calc=False)
        self.show_all(); self.demarrer()

    # ── petits outils
    def outil(self, ic, lettre, tip, f):
        b = self.cls(Gtk.Button(), "ic"); bx = Gtk.Box(orientation=V); b.add(bx)
        bx.pack_start(self.lbl(ic, x=0.5), False, False, 0); bx.pack_start(self.lbl(lettre, "lettre", x=0.5), False, False, 0)
        b.set_tooltip_text(tip); b.connect("clicked", lambda *_: f()); return b

    def curseur(self, c, texte, a, b, v):
        c.pack_start(self.lbl(texte, "doux"), False, False, 0)
        s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, a, b, 1); s.set_value(v); s.set_digits(0); s.set_value_pos(Gtk.PositionType.RIGHT)
        s.connect("value-changed", lambda *_: GLib.timeout_add(250, lambda: (self.recalculer() if not s.has_grab() else None, False)[1]))
        c.pack_start(s, False, False, 0); return s

    def etat(self, t, ok=False): self.dire(t, ok)

    # ── moteur (rembg dans son .venv)
    def demarrer(self):
        self.etat("démarrage du moteur…")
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
        except Exception as e: self.etat(f"⚠️ moteur arrêté ({e})")

    def reponse(self, d):
        ok = d.get("ok")
        if ok == "pret": self.ouvrir()
        elif ok == "ouvert":
            self.taille = (d["w"], d["h"]); self.charge = True
            self.etat(f"prêt · {os.path.basename(self.images[self.i])} · " + ("clique sur le sujet" if self.methode == "sam" else "calcul automatique…"), ok=True)
            if self.methode == "auto": self.recalculer()
        elif ok in ("apercu", "vide"):
            self.occupe = False
            if ok == "apercu":
                try: self.apercu = GdkPixbuf.Pixbuf.new_from_file(d["png"])
                except Exception: self.apercu = None
                self.etat(f"aperçu prêt en {d['s']} s · {sum(1 for p in self.points if p[2])} à garder · {sum(1 for p in self.points if not p[2])} à enlever", ok=True)
            else: self.apercu = None
            self.zone.queue_draw()
            if self.encore: self.encore = False; self.recalculer()
        elif ok == "enregistre":
            self.dest_f = d["dest"]; self.dest.set_text("→ " + d["dest"].replace(os.path.expanduser("~"), "~"))
            self.etat(f"💾 enregistré · {os.path.basename(d['dest'])}", ok=True)
        elif d.get("erreur"): self.occupe = False; self.etat(f"⚠️ {d['erreur'][:120]}")
        return False

    def ouvrir(self):
        f = self.images[self.i]; self.points = []; self.cadre = None; self.apercu = None; self.charge = False; self.occupe = False; self.encore = False
        try: self.pix = GdkPixbuf.Pixbuf.new_from_file(f)
        except Exception: self.pix = None
        for j, b in enumerate(self.b_film): self.on(b, j == self.i)
        self.n_img.set_text(f" {self.i + 1}/{len(self.images)} ")
        self.etat("analyse de l'image… (la 1re fois ≈ 10 s, ensuite chaque clic ≈ 0,5 s)")
        self.zone.queue_draw(); self.envoyer(cmd="ouvrir", image=f)

    def recalculer(self):
        if not getattr(self, "charge", False): return             # image pas encore chargée par le moteur : « ouvert » relancera le calcul
        if self.occupe: self.encore = True; return
        if self.methode == "sam" and not self.points and not self.cadre: self.apercu = None; self.zone.queue_draw(); return
        self.occupe = True; self.etat("calcul… (automatique : ≈ 1 min sur le processeur)" if self.methode == "auto" else "calcul…")
        self.envoyer(cmd="calculer", methode=self.methode, modele=self.modele, points=self.points, cadre=self.cadre,
                     adouci=self.adouci.get_value(), marge=self.marge.get_value())

    # ── dessin : original à gauche de la ligne, résultat à droite
    def cadrage(self):
        W, Hh = self.zone.get_allocated_width(), self.zone.get_allocated_height(); w, h = self.taille
        g, d, b = 120, 300, 86                                    # place des outils (gauche), des réglages (droite) et de la pellicule (bas)
        s = min((W - g - d) / w, (Hh - 20 - b) / h); return s, g + (W - g - d - w * s) / 2, 10 + (Hh - 20 - b - h * s) / 2

    def dessiner(self, z, cr):
        W, Hh = z.get_allocated_width(), z.get_allocated_height(); A = rgb(self.ACC)
        cr.new_sub_path(); r = 24
        cr.arc(W - r, r, r, -math.pi / 2, 0); cr.arc(W - r, Hh - r, r, 0, math.pi / 2); cr.arc(r, Hh - r, r, math.pi / 2, math.pi); cr.arc(r, r, r, math.pi, 3 * math.pi / 2); cr.close_path()
        cr.clip(); cr.set_source_rgba(0, 0, 0, 0.25); cr.paint()
        if not self.pix:
            return
        s, ox, oy = self.cadrage(); iw, ih = self.taille[0] * s, self.taille[1] * s; xc = ox + iw * self.coupe
        cr.save(); cr.rectangle(ox, oy, xc - ox, ih); cr.clip()
        p = self.pix.scale_simple(max(1, int(iw)), max(1, int(ih)), GdkPixbuf.InterpType.BILINEAR); Gdk.cairo_set_source_pixbuf(cr, p, ox, oy); cr.paint(); cr.restore()
        cr.save(); cr.rectangle(xc, oy, ox + iw - xc, ih); cr.clip(); c = 14
        for j in range(int(oy), int(oy + ih) + c, c):
            for i in range(int(xc) - int(xc) % c, int(ox + iw) + c, c):
                g = 0.19 if (i // c + j // c) % 2 else 0.12; cr.set_source_rgb(g, g, g + 0.03); cr.rectangle(i, j, c, c); cr.fill()
        if self.apercu:
            a = self.apercu.scale_simple(max(1, int(iw)), max(1, int(ih)), GdkPixbuf.InterpType.BILINEAR); Gdk.cairo_set_source_pixbuf(cr, a, ox, oy); cr.paint()
        else:
            cr.set_source_rgba(1, 1, 1, 0.12); p2 = self.pix.scale_simple(max(1, int(iw)), max(1, int(ih)), GdkPixbuf.InterpType.BILINEAR)
            Gdk.cairo_set_source_pixbuf(cr, p2, ox, oy); cr.paint_with_alpha(0.18)
        cr.restore()
        cr.set_source_rgba(1, 1, 1, 0.95); cr.set_line_width(2); cr.move_to(xc, oy); cr.line_to(xc, oy + ih); cr.stroke()
        cr.arc(xc, oy + ih / 2, 14, 0, 2 * math.pi); cr.set_source_rgb(*A); cr.fill()
        self.etiq(cr, "original", ox + 10, oy + 10); self.etiq(cr, "détouré" if self.apercu else "résultat ici", ox + iw - 10, oy + 10, droite=True)
        if self.cadre or self.tirage:
            x1, y1, x2, y2 = self.tirage or self.cadre
            cr.set_source_rgb(*A); cr.set_line_width(2); cr.set_dash([6, 4])
            cr.rectangle(ox + min(x1, x2) * s, oy + min(y1, y2) * s, abs(x2 - x1) * s, abs(y2 - y1) * s); cr.stroke(); cr.set_dash([])
        for x, y, l in self.points:
            cx, cy = ox + x * s, oy + y * s
            cr.arc(cx, cy, 10, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill()
            cr.arc(cx, cy, 8, 0, 2 * math.pi); cr.set_source_rgb(*((0.36, 1, 0.62) if l else (1, 0.31, 0.43))); cr.fill()
            cr.set_source_rgb(1, 1, 1); cr.set_line_width(2.2); cr.move_to(cx - 4, cy); cr.line_to(cx + 4, cy)
            if l: cr.move_to(cx, cy - 4); cr.line_to(cx, cy + 4)
            cr.stroke()

    def etiq(self, cr, t, x, y, droite=False):
        gi_ = __import__("gi"); gi_.require_version("PangoCairo", "1.0"); from gi.repository import PangoCairo
        lay = PangoCairo.create_layout(cr); lay.set_font_description(Pango.FontDescription("Inter 9")); lay.set_text(t, -1); w, h = lay.get_pixel_size()
        x = x - w - 16 if droite else x
        cr.new_sub_path(); r = (h + 6) / 2
        cr.arc(x + r, y + r, r, math.pi / 2, 3 * math.pi / 2); cr.arc(x + w + 16 - r, y + r, r, -math.pi / 2, math.pi / 2); cr.close_path()
        cr.set_source_rgba(0, 0, 0, 0.5); cr.fill(); cr.set_source_rgb(1, 1, 1); cr.move_to(x + 8, y + 3); PangoCairo.show_layout(cr, lay)

    # ── souris
    def vers_image(self, ev):
        s, ox, oy = self.cadrage(); x, y = (ev.x - ox) / s, (ev.y - oy) / s
        return (x, y) if 0 <= x <= self.taille[0] and 0 <= y <= self.taille[1] else None

    def appui(self, _z, ev):
        p = self.vers_image(ev)
        if not p or self.methode != "sam": return True
        if self.mode == "cadre" and ev.button == 1: self.tirage = [p[0], p[1], p[0], p[1]]; return True
        if ev.button in (1, 3):
            garde = 1 if (ev.button == 1 and self.mode != "enlever") else 0
            self.points.append([round(p[0]), round(p[1]), garde]); self.zone.queue_draw(); self.recalculer()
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
            self.zone.queue_draw()
        return True

    # ── clavier
    def touche(self, w, e):
        k = Gdk.keyval_name(e.keyval) or ""; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK
        if k == "Escape": self.close(); return True
        if ctrl:
            f = {"z": self.annuler, "s": self.enregistrer, "c": self.copier}.get(k.lower())
            if f: f(); return True
            return False
        if k in ("g", "G"): self.choisir_mode("garder"); return True
        if k in ("e", "E"): self.choisir_mode("enlever"); return True
        if k in ("c", "C"): self.choisir_mode("cadre"); return True
        if k in ("m", "M"): self.choisir_methode("auto" if self.methode == "sam" else "sam"); return True
        if k in ("Left", "Right"): self.coupe = max(0.0, min(1.0, self.coupe + (-0.1 if k == "Left" else 0.1))); self.zone.queue_draw(); return True
        if k == "Tab": self.aller(1); return True
        if k == "ISO_Left_Tab": self.aller(-1); return True
        if k in ("Delete", "BackSpace"): self.effacer(); return True
        return False

    # ── choix
    def choisir_mode(self, m, dire=True):
        self.mode = m
        for k, b in self.b_mode.items(): self.on(b, k == m)
        if dire: self.etat({"garder": "✚ garder : clique sur le sujet", "enlever": "━ enlever : clique sur ce qui doit partir", "cadre": "⬚ cadre : glisse pour entourer le sujet"}[m])

    def choisir_methode(self, m, calc=True):
        self.methode = m
        for k, b in self.b_meth.items(): self.on(b, k == m)
        self.boite_mod.set_sensitive(m == "auto")
        if calc: self.etat("méthode : " + ("au clic (SAM)" if m == "sam" else "automatique")); self.recalculer()

    def choisir_modele(self, m, calc=True):
        self.modele = m
        for k, b in self.b_mod.items(): self.on(b, k == m)
        if calc and self.methode == "auto": self.recalculer()

    def annuler(self):
        if self.points: self.points.pop()
        elif self.cadre: self.cadre = None
        self.zone.queue_draw(); self.recalculer()

    def effacer(self): self.points = []; self.cadre = None; self.zone.queue_draw(); self.recalculer()

    def aller(self, d): self.aller_a(max(0, min(len(self.images) - 1, self.i + d)))

    def aller_a(self, j):
        if j != self.i: self.i = j; self.ouvrir()

    # ── résultat
    def base(self): return os.path.splitext(os.path.basename(self.images[self.i]))[0]

    def enregistrer(self, fond=None):
        if not self.apercu: self.etat("⚠️ rien à enregistrer : clique d'abord sur le sujet"); return
        self.envoyer(cmd="enregistrer", dest=nom_libre(self.base(), "-detoure" if not fond else "-fond"), fond=fond)

    def copier(self):
        if not self.apercu: return
        self.dest_f = None; self.enregistrer()
        def apres():
            if self.dest_f and os.path.isfile(self.dest_f):
                with open(self.dest_f, "rb") as x: subprocess.run(["wl-copy", "--type", "image/png"], stdin=x)
                self.etat("📋 image copiée · colle-la avec Ctrl+V", ok=True)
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
