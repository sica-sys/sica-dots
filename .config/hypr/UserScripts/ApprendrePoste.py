#!/usr/bin/env python3
"""🎓 Apprendre : la fenêtre de Super+Alt+G, style « ligne de métro » en verre dépoli (maquette validée le 13/12 :
   https://claude.ai/artifact/FMGHa6nfUnrJ3zViePW3cz ; avant : la rubrique Apprendre de l'ancienne fenêtre Bureau.py).
   · en haut, ton PARCOURS DEVOPS en ligne de métro (13 stations, « tu es ici », le but de l'étape) · Ctrl+P = l'ouvrir
   · à gauche, les SALLES = les rubriques d'Apprendre (Réviser, Coder, IA, Terminal, Cyber, Se repérer) · Alt+1…6
   · au centre, les TUILES de la salle (flèches + Entrée, ou la lettre de la tuile depuis n'importe quelle salle)
   · à droite, tes RÉVISIONS du jour (objectif, cartes dues, série, paquets) · Entrée sur rien / R = réviser.
   Les lignes viennent de BureauMenu.sh liste (une seule source, comme l'anneau Super+Z) ; les chiffres de BureauVivant.apprendre()."""
import os, sys, math, threading, subprocess, gi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("apprendre-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("apprendre-sica")
from VerreFenetre import Verre, Gtk, Gdk, Pango, V, H, chiffre
gi.require_version("PangoCairo", "1.0"); from gi.repository import PangoCairo

BM = os.path.join(HERE, "BureauMenu.sh")
LETTRES = {"revisions": "R", "objectif": "O", "atelier": "A", "reseau": "N", "webatelier": "W", "cryptoatelier": "K", "logs": "L", "ctf": "F",
           "entretien": "E", "thm": "T", "thmsalle": "S", "clishe": "C", "arct": "Y", "gshell": "G", "gshellnew": "U", "modelesia": "M",
           "guide": "Q", "aide": "H"}
COURTS = ["Linux", "Système", "Bash+Git", "Réseau 1", "Réseau 2", "Python 1", "Python 2", "HTML/CSS", "Nginx", "Podman", "CI/CD", "Ansible", "k3s"]
PAQUETS = {"cybersecurite": ("🛡️", "cybersécurité"), "developpement": ("💻", "développement"), "linux": ("🐧", "linux"), "resaux": ("🌐", "réseaux"), "reseaux": ("🌐", "réseaux")}

CSS = """
button.tuile { background-color: alpha(white, 0.07); border: 1px solid alpha(white, 0.16); border-radius: 20px; padding: 12px 14px; }
button.tuile:hover { background-color: alpha(white, 0.12); }
button.tuile.on { background-color: alpha(@ACC, 0.20); border-color: alpha(@ACC, 0.85); }
button.tuile label { color: #eef1fa; }
label.tic { font-size: 26px; }
label.ex { color: #ffc857; font-size: 10.5px; }
label.gros { font-weight: 800; font-size: 30px; color: white; }
button.salle { background-color: transparent; border: 1px solid transparent; border-radius: 14px; padding: 8px 12px; }
button.salle:hover { background-color: alpha(white, 0.08); }
button.salle.on { background-color: alpha(@ACC, 0.22); border-color: alpha(@ACC, 0.8); }
button.salle label { color: #eef1fa; font-weight: 500; }
label.but { font-weight: 700; font-size: 15px; color: white; }
progressbar trough { background-color: alpha(white, 0.12); border-radius: 6px; min-height: 6px; border: none; }
progressbar progress { background-color: @ACC; border-radius: 6px; min-height: 6px; border: none; }
"""


def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def separer(t):
    t = t.strip(); p = t.split(" ", 1)
    ic, reste = (p[0], p[1].strip()) if len(p) == 2 and p[0] and not p[0][0].isalnum() else ("•", t)
    nom, det = reste, ""
    for sep in (" : ", " (", " · "):
        if sep in reste:
            i = reste.index(sep)
            if i < len(nom): nom, det = reste[:i], reste[i + len(sep):].rstrip(")")
    return ic, nom.strip(), det.strip()


def charger():
    """[(icône, nom de la salle, [(ic, nom, détail, clé, lettre, examen)])] depuis BureauMenu.sh liste"""
    out = subprocess.run(["bash", BM, "liste"], capture_output=True, text=True, timeout=20).stdout
    salles = []; cour = None
    for l in out.splitlines():
        c = (l.split("\t") + [""] * 5)[:5]
        if c[0] != "apprendre": continue
        if c[1] == "cat":
            ic, nom = (c[2].strip().split(" ", 1) + [""])[:2]; cour = None
            if "PARCOURS" in nom.upper(): continue
            cour = (ic, nom.strip().capitalize().replace("Ia ", "IA "), []); salles.append(cour); continue
        if cour is None or c[3].startswith("@"): continue
        ic, nom, det = separer(c[2]); cle = c[3]
        for x in ("exercices corrigés + examen", "(+ examen)", "+ examen", "(", ")"): det = det.replace(x, "")
        det = " ".join(det.split()).strip(" ,·")
        cour[2].append((ic, nom, det, cle, LETTRES.get(cle, ""), "examen" in c[2]))
    pris = {t[4] for s in salles for t in s[2] if t[4]}                 # une lettre libre pour les lignes ajoutées plus tard
    for s in salles:
        for i, t in enumerate(s[2]):
            if not t[4]:
                x = next((ch for ch in t[1].upper() if ch.isalpha() and ch not in pris and ch not in "PZ"), "")
                pris.add(x); s[2][i] = t[:4] + (x,) + t[5:]
    return salles


class Poste(Verre):
    def __init__(self):
        super().__init__("Apprendre", "🎓", "Super+Alt+G", (1100, 720), CSS)
        self.salles = charger(); self.s = 0; self.t = 0; self.d = None; self.dv = None
        self.s = next((i for i, s in enumerate(self.salles) if "cyber" in s[1].lower()), 0)
        r = self.corps.get_parent(); r.remove(self.corps)
        boite = Gtk.Box(orientation=V, spacing=14); r.pack_start(boite, True, True, 0); r.reorder_child(boite, 1)

        # ── métro
        m = self.plaque(V, 2); boite.pack_start(m, False, False, 0)
        self.l_metro = self.lbl("🗺️ MON PARCOURS DEVOPS · …", "t"); m.pack_start(self.l_metro, False, False, 0)
        self.metro = Gtk.DrawingArea(); self.metro.set_size_request(-1, 70); self.metro.connect("draw", self.dessin_metro)
        self.metro.add_events(Gdk.EventMask.BUTTON_PRESS_MASK); self.metro.connect("button-press-event", lambda *_: self.ouvrir("devops")); m.pack_start(self.metro, False, False, 0)
        b = Gtk.Box(spacing=14); m.pack_start(b, False, False, 0)
        self.l_but = self.lbl("", "but"); b.pack_start(self.l_but, False, False, 0)
        self.l_but2 = self.lbl("", "doux"); self.l_but2.set_ellipsize(Pango.EllipsizeMode.END); b.pack_start(self.l_but2, True, True, 0)

        co = Gtk.Box(spacing=14); boite.pack_start(co, True, True, 0); self.corps = co
        # ── salles
        sa = self.plaque(V, 4); sa.set_size_request(200, -1); sa.set_valign(Gtk.Align.FILL); co.pack_start(sa, False, False, 0)
        self.b_salle = []
        for i, (ic, nom, ts) in enumerate(self.salles):
            bt = self.cls(Gtk.Button(), "salle"); bx = Gtk.Box(spacing=10); bt.add(bx)
            bx.pack_start(self.lbl(ic), False, False, 0); bx.pack_start(self.lbl(nom), True, True, 0); bx.pack_end(self.kbd(str(i + 1)), False, False, 0)
            bt.connect("clicked", lambda _b, i=i: self.choisir_salle(i)); sa.pack_start(bt, False, False, 0); self.b_salle.append(bt)
        # ── tuiles
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); co.pack_start(sc, True, True, 0)
        self.grille = Gtk.FlowBox(); self.grille.set_selection_mode(Gtk.SelectionMode.NONE); self.grille.set_homogeneous(True)
        self.grille.set_min_children_per_line(2); self.grille.set_max_children_per_line(2); self.grille.set_column_spacing(12); self.grille.set_row_spacing(12)
        self.grille.set_valign(Gtk.Align.START); sc.add(self.grille); self.grille.set_focus_vadjustment(sc.get_vadjustment())   # la tuile choisie reste visible
        # ── révisions
        dr = Gtk.Box(orientation=V, spacing=14); dr.set_size_request(270, -1); co.pack_start(dr, False, False, 0)
        p = self.plaque(V, 8); dr.pack_start(p, False, False, 0)
        p.pack_start(self.lbl("🎯 AUJOURD'HUI", "t"), False, False, 0)
        h = Gtk.Box(spacing=14); p.pack_start(h, False, False, 0)
        self.anneau = Gtk.DrawingArea(); self.anneau.set_size_request(78, 78); self.anneau.connect("draw", self.dessin_anneau); h.pack_start(self.anneau, False, False, 0)
        v = Gtk.Box(orientation=V); v.set_valign(Gtk.Align.CENTER); h.pack_start(v, True, True, 0)
        self.l_dues = self.lbl("…", "gros"); v.pack_start(self.l_dues, False, False, 0)
        self.l_dues2 = self.lbl("cartes à revoir", "doux", wrap=True); self.l_dues2.set_max_width_chars(22); v.pack_start(self.l_dues2, False, False, 0)
        p.pack_start(self.bouton("▶ Réviser maintenant · R", lambda: self.ouvrir("revisions"), "p", "plein"), False, False, 0)
        self.p_pq = self.plaque(V, 4); dr.pack_start(self.p_pq, False, False, 0)
        self.l_pq = self.lbl("📚 MES PAQUETS", "t"); self.p_pq.pack_start(self.l_pq, False, False, 0)

        self.aide([("Alt+1…6", "salle"), ("←→↑↓", "tuile"), ("Entrée", "ouvrir"), ("lettre", "tuile directe"), ("Ctrl+P", "parcours"), ("Échap", "fermer")])
        self.connect("key-press-event", self.touche)
        self.dire("lecture de tes révisions…")
        self.choisir_salle(self.s); self.show_all()
        threading.Thread(target=self.lire, daemon=True).start()

    # ── données vivantes (en arrière-plan : la fenêtre s'ouvre tout de suite)
    def lire(self):
        try: import BureauVivant as BV; d = BV.apprendre()
        except Exception: d = None
        etapes = []
        try:
            import ParcoursDevops as P; etapes = [(e.get("n"), e.get("titre", "")) for e in P.donnees().get("etapes", [])]
        except Exception: pass
        GLib.idle_add(self.montrer, d, etapes)

    def montrer(self, d, etapes):
        self.d = d or {}; self.etapes = etapes; dv = self.d.get("devops")
        if dv:
            self.l_metro.set_text(f"🗺️ MON PARCOURS DEVOPS · ÉTAPE {dv['n']} SUR {dv['sur']} · {dv['mois'].upper()} · CTRL+P = OUVRIR")
            self.l_but.set_text(dv["titre"]); self.l_but2.set_text(dv["but"])
        self.l_dues.set_text(str(self.d.get("dues", "?")))
        self.l_dues2.set_text(f"cartes à revoir\nsérie {self.d.get('serie', 0)} j · {self.d.get('reussite30', 0)} % réussies (30 j)")
        self.l_pq.set_text(f"📚 MES PAQUETS · {self.d.get('total', 0)} CARTES")
        for nom, v in sorted(self.d.get("paquets", {}).items(), key=lambda x: -x[1].get("dues", 0)):
            l = Gtk.Box(spacing=8); self.p_pq.pack_start(l, False, False, 0)
            l.pack_start(self.lbl(" ".join(PAQUETS.get(nom, ("🃏", nom)))), True, True, 0); l.pack_end(self.lbl(f"{v.get('dues', 0)} dues", "doux"), False, False, 0)
            pb = Gtk.ProgressBar(); vues = v.get("total", 0) - v.get("nouvelles", 0); pb.set_fraction(vues / max(v.get("total", 1), 1))
            pb.set_tooltip_text(f"{vues} cartes déjà vues sur {v.get('total', 0)}"); self.p_pq.pack_start(pb, False, False, 0)
        self.p_pq.show_all(); self.metro.queue_draw(); self.anneau.queue_draw()
        self.dire(f"objectif {self.d.get('fait', 0)}/{self.d.get('cible', 20)} cartes aujourd'hui", ok=self.d.get("fait", 0) >= self.d.get("cible", 20))
        return False

    # ── dessins
    def dessin_metro(self, w, cr):
        W, Hh = w.get_allocated_width(), w.get_allocated_height(); A = rgb(self.ACC)
        dv = (self.d or {}).get("devops") or {"n": 1, "sur": 13}; n, sur = dv["n"], dv["sur"]
        noms = [t for _, t in getattr(self, "etapes", [])] or [""] * sur
        x0, x1, y = 36, W - 36, 30
        cr.set_source_rgba(1, 1, 1, 0.18); cr.set_line_width(4); cr.move_to(x0, y); cr.line_to(x1, y); cr.stroke()
        X = lambda i: x0 + (x1 - x0) * i / max(1, sur - 1)
        cr.set_source_rgba(*A, 0.9); cr.move_to(x0, y); cr.line_to(X(n - 1), y); cr.stroke()
        for i in range(sur):
            x = X(i); ici = i == n - 1; fait = i < n - 1
            cr.new_path()
            if ici:
                cr.arc(x, y, 17, 0, 2 * math.pi); cr.set_source_rgba(*A, 0.25); cr.fill()
            cr.arc(x, y, 10, 0, 2 * math.pi); cr.set_source_rgb(*(A if ici or fait else (0.1, 0.11, 0.16))); cr.fill_preserve()
            cr.set_source_rgba(1, 1, 1, 1 if ici else 0.35); cr.set_line_width(3); cr.stroke()
            court = COURTS[i] if i < len(COURTS) else (noms[i].split()[0] if i < len(noms) and noms[i] else "")
            self.texte(cr, f"{i + 1}·{court}", x, y + 25, 8.5, 1 if ici else 0.55, gras=ici)
            if ici: self.texte(cr, "tu es ici", x, y - 22, 8.5, 1, gras=True, c=A)
            cr.new_path()

    def dessin_anneau(self, w, cr):
        W = w.get_allocated_width(); c = W / 2; r = c - 7; A = rgb(self.ACC); d = self.d or {}
        f, cb = d.get("fait", 0), max(d.get("cible", 20), 1)
        cr.set_line_width(8); cr.set_source_rgba(1, 1, 1, 0.14); cr.arc(c, c, r, 0, 2 * math.pi); cr.stroke()
        cr.set_source_rgb(*A); cr.set_line_cap(1); cr.arc(c, c, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * max(0.02, min(1, f / cb))); cr.stroke()
        self.texte(cr, f"{f}/{cb}", c, c, 11, 1, gras=True)

    @staticmethod
    def texte(cr, t, x, y, taille, alpha=1.0, gras=False, c=(1, 1, 1)):
        lay = PangoCairo.create_layout(cr); lay.set_font_description(Pango.FontDescription(f"Inter {'Bold ' if gras else ''}{taille}")); lay.set_text(t, -1)
        w, h = lay.get_pixel_size(); cr.set_source_rgba(*c, alpha); cr.move_to(x - w / 2, y - h / 2); PangoCairo.show_layout(cr, lay)

    # ── salles et tuiles
    def choisir_salle(self, i):
        self.s = max(0, min(i, len(self.salles) - 1)); self.t = 0
        for j, b in enumerate(self.b_salle): self.on(b, j == self.s)
        for c in self.grille.get_children(): c.destroy()
        self.b_tuiles = []
        for k, (ic, nom, det, cle, lettre, ex) in enumerate(self.salles[self.s][2]):
            b = self.cls(Gtk.Button(), "tuile"); o = Gtk.Overlay(); b.add(o)
            v = Gtk.Box(orientation=V, spacing=2); o.add(v)
            v.pack_start(self.lbl(ic, "tic"), False, False, 0); v.pack_start(self.lbl(nom, "nom"), False, False, 0)
            dl = self.lbl(det, "doux", wrap=True); dl.set_max_width_chars(28); dl.set_lines(2); dl.set_ellipsize(Pango.EllipsizeMode.END); v.pack_start(dl, False, False, 0)
            if lettre: x = self.kbd(lettre); x.set_halign(Gtk.Align.END); x.set_valign(Gtk.Align.START); o.add_overlay(x)
            if ex: x = self.lbl("✓ examen", "ex"); x.set_halign(Gtk.Align.END); x.set_valign(Gtk.Align.END); o.add_overlay(x)
            b.connect("clicked", lambda _b, cle=cle: self.ouvrir(cle)); self.grille.add(b); self.b_tuiles.append(b)
        self.grille.show_all(); self.marquer()

    def marquer(self):
        for j, b in enumerate(self.b_tuiles):
            self.on(b, j == self.t)
            if j == self.t: b.grab_focus()

    def bouger(self, d):
        if self.b_tuiles: self.t = max(0, min(len(self.b_tuiles) - 1, self.t + d)); self.marquer()

    def touche(self, w, e):
        k = Gdk.keyval_name(e.keyval) or ""; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; alt = e.state & Gdk.ModifierType.MOD1_MASK
        if k == "Escape": self.close(); return True
        if alt and chiffre(e) is not None: self.choisir_salle(chiffre(e)); return True
        if ctrl and k in ("p", "P"): self.ouvrir("devops"); return True
        if ctrl or alt: return False
        if k == "Left": self.bouger(-1); return True
        if k == "Right": self.bouger(1); return True
        if k == "Up":
            if self.t >= 2: self.bouger(-2)
            else: self.choisir_salle(self.s - 1)
            return True
        if k == "Down":
            if self.t + 2 < len(self.b_tuiles): self.bouger(2)
            else: self.choisir_salle(self.s + 1)
            return True
        if k in ("Return", "KP_Enter", "space"):
            ts = self.salles[self.s][2]; self.ouvrir(ts[self.t][3] if ts else "revisions"); return True
        if len(k) == 1 and k.isalpha():
            for s in self.salles:
                for t in s[2]:
                    if t[4] == k.upper(): self.ouvrir(t[3]); return True
        return False

    def ouvrir(self, cle):
        env = dict(os.environ, BUREAU_RETOUR=f"python3 {os.path.abspath(__file__)}")
        subprocess.Popen(["bash", BM, "@@" + cle], env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.close()


if __name__ == "__main__":
    Poste(); Gtk.main()
