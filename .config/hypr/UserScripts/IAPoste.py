#!/usr/bin/env python3
"""🤖 IA locale : la fenêtre de Super+Alt+I, style « orbe » en verre dépoli (maquette validée le 13/12 :
   https://claude.ai/artifact/AySQQ7QkrQHuLnbZ4QwveH ; avant : HUD du 18/11).
   · à gauche, un ORBE à la couleur Cava qui respire pendant que l'IA réfléchit, et les 7 actions sur ton texte sélectionné
     posées en cercle autour (clic, Alt+1…7 en AZERTY & é " …, ou F1…F7)
   · à droite, la RÉPONSE dans une plaque de verre (au fil de l'eau ; la conversation continue), la PILULE pour poser une question,
     et les autres outils en pastilles (écran, OCR, note, scan, journée, Clishe, musique, réglages).
   Le moteur reste IA.py (mêmes consignes, mêmes réglages dans ~/.config/ia-locale). Re-lancer = fermer."""
import os, sys, math, time, threading, gi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("ia-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("ia-sica")
from VerreFenetre import Verre, Gtk, Gdk, Pango, V, H, chiffre, lancer
import IA

IA_PY = os.path.join(HERE, "IA.py")
ACTIONS_UI = [("expliquer", "💡", "Expliquer"), ("traduire", "🌐", "Traduire"), ("corriger", "✏️", "Corriger"), ("poli", "🙂", "Poli"),
              ("court", "✂️", "Plus court"), ("pro", "💼", "Pro"), ("resumer", "📄", "Résumer")]

CSS = """
label.rep { font-size: 14.5px; color: #f4f6fc; }
label.cite { color: alpha(white, 0.6); font-size: 12px; border-left: 2px solid @ACC; padding-left: 10px; }
"""


def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


class Poste(Verre):
    def __init__(self):
        super().__init__("IA locale", "🤖", "Super+Alt+I", (1040, 700), CSS)
        self.messages = []; self.en_cours = False; self.stop = False; self.sel = IA.selection(); self.t = 0.0; self.zones = []; self.survol = None; self.der = None

        # ── l'orbe et ses actions
        self.zone = Gtk.DrawingArea(); self.zone.set_size_request(430, 430)
        self.zone.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.zone.connect("draw", self.dessiner); self.zone.connect("button-press-event", self.clic)
        self.zone.connect("motion-notify-event", self.bouge); self.zone.connect("leave-notify-event", lambda *_: (setattr(self, "survol", None), self.zone.queue_draw()))
        g = Gtk.Box(orientation=V); g.set_valign(Gtk.Align.CENTER); g.pack_start(self.zone, False, False, 0); self.corps.pack_start(g, False, False, 0)

        # ── droite
        d = Gtk.Box(orientation=V, spacing=12); self.corps.pack_start(d, True, True, 0)
        p = self.plaque(V, 8); d.pack_start(p, True, True, 0)
        self.cite = self.lbl("", "cite", wrap=True); self.cite.set_max_width_chars(60); p.pack_start(self.cite, False, False, 0)
        self.meta = self.lbl("", "t"); p.pack_start(self.meta, False, False, 0)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); p.pack_start(sc, True, True, 0); self.sc = sc
        self.rep = self.lbl("La réponse arrive ici, au fil de l'eau. Tu peux enchaîner les questions : l'IA se souvient de la conversation.", "rep", wrap=True)
        self.rep.set_max_width_chars(60); self.rep.set_selectable(True); self.rep.set_valign(Gtk.Align.START); sc.add(self.rep)
        fb = self.rangee(); p.pack_start(fb, False, False, 0)
        fb.add(self.bouton("📋 Copier", lambda: IA.copier(self.rep.get_text())))
        self.b_cmd = self.bouton("⌨️ Commande", self.copier_cmd); fb.add(self.b_cmd)
        fb.add(self.bouton("🔁 Détails", self.details))
        fb.add(self.bouton("🗑️ Nouvelle", self.nouvelle))
        self.b_stop = self.bouton("■ Arrêter", lambda: setattr(self, "stop", True)); fb.add(self.b_stop)
        self.b_mod = self.bouton("", self.modele_suivant, "p", tip="Changer de modèle (Ctrl+M)"); self.on(self.b_mod, True); fb.add(self.b_mod)
        pil = self.plaque(H, 10, "pilule"); d.pack_start(pil, False, False, 0)
        pil.pack_start(self.lbl("💬", "grand"), False, False, 0)
        self.q = self.cls(Gtk.Entry(), "nu"); self.q.set_placeholder_text("Pose ta question… (ex. : la différence entre TCP et UDP ?)")
        self.q.connect("activate", lambda *_: self.envoyer()); pil.pack_start(self.q, True, True, 0); pil.pack_end(self.kbd("Entrée"), False, False, 0)
        fb = self.rangee(); d.pack_start(fb, False, False, 0)
        for t, cmd, tip in (("📷 Écran", ["python3", IA_PY, "capture"], "Capture d'une zone → expliquer / traduire · Ctrl+E"),
                            ("🔤 OCR", ["bash", os.path.join(HERE, "Texte.sh"), "ocr"], "Lire le texte d'une zone, sans IA"),
                            ("🔤🌐 OCR + trad.", ["bash", os.path.join(HERE, "Texte.sh"), "ocr-traduire"], "Lire une zone et la traduire"),
                            ("📝 Note", ["python3", IA_PY, "note"], "Résumer · cases ☐ · corriger"),
                            ("🛡️ Scan", ["python3", IA_PY, "scan"], "Expliquer un scan de ~/Pentest/loot · Ctrl+S"),
                            ("☀️ Journée", ["python3", IA_PY, "jour"], "Par quoi commencer aujourd'hui ? · Ctrl+J"),
                            ("🖥️ Clishe", ["bash", os.path.join(HERE, "Clishe.sh")], "Parler au terminal en français"),
                            ("🎵 Titre", ["python3", IA_PY, "titre"], "Parle-moi de la musique en cours"),
                            ("🎧 Humeur", ["python3", IA_PY, "humeur"], "Playlist d'humeur"),
                            ("📦 Modèles…", ["bash", os.path.join(HERE, "ModelesIA.sh")], "Télécharger, mesurer la vitesse")):
            fb.add(self.bouton(t, lambda cmd=cmd: lancer(cmd), tip=tip))
        self.b_inst = self.bouton("", self.instantane, tip="Modèle gardé en mémoire (~3 Go de RAM) : réponses sans attente"); fb.add(self.b_inst)

        self.aide([("Alt+1…7", "action"), ("Ctrl+R", "relire la sélection"), ("Ctrl+Maj+C", "copier"), ("Ctrl+D", "détails"), ("Ctrl+L", "nouvelle"), ("Ctrl+M", "modèle"), ("Échap", "fermer")])
        self.connect("key-press-event", self.touche)
        self.montrer_sel(); self.maj_reglages(); self.statut_maj()
        self.show_all(); self.b_stop.hide(); self.b_cmd.hide(); self.q.grab_focus()
        GLib.timeout_add(40, self.animer)

    def rangee(self):
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_max_children_per_line(8); fb.set_min_children_per_line(5); fb.set_column_spacing(4); fb.set_row_spacing(4); return fb

    # ── dessin de l'orbe
    def animer(self):
        self.t += 0.04 * (3 if self.en_cours else 1); self.zone.queue_draw(); return True

    def dessiner(self, w, cr):
        W, Hh = w.get_allocated_width(), w.get_allocated_height(); cx, cy = W / 2, Hh / 2; R = min(W, Hh) / 2
        r, g, b = rgb(self.ACC); souffle = 1 + (0.06 if self.en_cours else 0.025) * math.sin(self.t * 2)
        ro = R * 0.33 * souffle
        import cairo
        halo = cairo.RadialGradient(cx, cy, ro * 0.6, cx, cy, ro * 1.9)
        halo.add_color_stop_rgba(0, r, g, b, 0.45 if self.en_cours else 0.28); halo.add_color_stop_rgba(1, r, g, b, 0)
        cr.set_source(halo); cr.arc(cx, cy, ro * 1.9, 0, 2 * math.pi); cr.fill()
        gr = cairo.RadialGradient(cx - ro * 0.35, cy - ro * 0.4, ro * 0.05, cx, cy, ro)
        gr.add_color_stop_rgba(0, 1, 1, 1, 0.85); gr.add_color_stop_rgba(0.35, r, g, b, 0.75); gr.add_color_stop_rgba(0.8, 0.47, 0.35, 1, 0.45); gr.add_color_stop_rgba(1, 0.47, 0.35, 1, 0.1)
        cr.set_source(gr); cr.arc(cx, cy, ro, 0, 2 * math.pi); cr.fill()
        self.texte(cr, IA.modele(), cx, cy - 9, 11, (1, 1, 1), gras=True)
        self.texte(cr, "réfléchit…" if self.en_cours else ("prête" if not self.sel else f"{len(self.sel.split())} mots choisis"), cx, cy + 9, 10, (1, 1, 1), alpha=0.8)
        self.zones = []; bw, bh = 96, 62
        for i, (n, ic, nom) in enumerate(ACTIONS_UI):
            a = -math.pi / 2 + i * 2 * math.pi / 7; x, y = cx + R * 0.74 * math.cos(a) - bw / 2, cy + R * 0.74 * math.sin(a) - bh / 2
            on = n == self.der; sv = i == self.survol
            self.arrondi(cr, x, y, bw, bh, 18)
            if on: cr.set_source_rgba(r, g, b, 0.30)
            else: cr.set_source_rgba(1, 1, 1, 0.14 if sv else 0.08)
            cr.fill_preserve(); cr.set_line_width(1)
            if on or sv: cr.set_source_rgba(r, g, b, 0.9)
            else: cr.set_source_rgba(1, 1, 1, 0.2)
            cr.stroke()
            self.texte(cr, ic, x + bw / 2, y + 22, 15, (1, 1, 1))
            self.texte(cr, nom, x + bw / 2, y + 45, 10.5, (1, 1, 1), alpha=0.95 if self.sel else 0.5)
            self.arrondi(cr, x - 6, y - 7, 20, 17, 6); cr.set_source_rgba(0.1, 0.1, 0.16, 0.9); cr.fill()
            self.texte(cr, str(i + 1), x + 4, y + 1.5, 9, (1, 1, 1), gras=True)
            self.zones.append((x, y, bw, bh, n))

    @staticmethod
    def arrondi(cr, x, y, w, h, r):
        cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()

    @staticmethod
    def texte(cr, t, x, y, taille, c, gras=False, alpha=1.0):
        gi.require_version("PangoCairo", "1.0"); from gi.repository import PangoCairo
        lay = PangoCairo.create_layout(cr); lay.set_font_description(Pango.FontDescription(f"Inter {'Bold ' if gras else ''}{taille}")); lay.set_text(t, -1)
        w, h = lay.get_pixel_size(); cr.set_source_rgba(*c, alpha); cr.move_to(x - w / 2, y - h / 2); PangoCairo.show_layout(cr, lay)

    def ici(self, ev):
        for i, (x, y, w, h, n) in enumerate(self.zones):
            if x <= ev.x <= x + w and y <= ev.y <= y + h: return i
        return None

    def bouge(self, _w, ev):
        i = self.ici(ev)
        if i != self.survol: self.survol = i; self.zone.queue_draw()

    def clic(self, _w, ev):
        i = self.ici(ev)
        if i is not None: self.action(ACTIONS_UI[i][0])
        return True

    # ── clavier
    def touche(self, w, e):
        k = Gdk.keyval_name(e.keyval) or ""; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; alt = e.state & Gdk.ModifierType.MOD1_MASK
        maj = e.state & Gdk.ModifierType.SHIFT_MASK
        if k == "Escape": self.close(); return True
        if alt and chiffre(e) is not None and chiffre(e) < 7: self.action(ACTIONS_UI[chiffre(e)][0]); return True
        if k.startswith("F") and k[1:].isdigit() and 1 <= int(k[1:]) <= 7: self.action(ACTIONS_UI[int(k[1:]) - 1][0]); return True
        if not ctrl: return False
        k = k.lower()
        if k == "c" and maj: IA.copier(self.rep.get_text()); self.dire("📋 réponse copiée", ok=True); return True
        f = {"r": self.relire_sel, "d": self.details, "l": self.nouvelle, "m": self.modele_suivant, "period": lambda: setattr(self, "stop", True),
             "e": lambda: lancer(["python3", IA_PY, "capture"]), "s": lambda: lancer(["python3", IA_PY, "scan"]),
             "j": lambda: lancer(["python3", IA_PY, "jour"])}.get(k)
        if f: f(); return True
        return False

    # ── affichage
    def statut_maj(self, txt="prête"):
        self.dire(f"{txt} · {IA.modele()} · sur le processeur · rien ne sort du PC", ok=txt == "prête")

    def montrer_sel(self):
        t = self.sel
        self.cite.set_text(("✂ ta sélection : « " + (t[:220] + ("…" if len(t) > 220 else "")).replace("\n", " ") + " »  ·  Ctrl+R = relire") if t else
                           "✂ rien de sélectionné : surligne un texte n'importe où, puis Ctrl+R. Les 7 actions autour de l'orbe s'en servent.")
        self.zone.queue_draw()

    def relire_sel(self): self.sel = IA.selection(); self.montrer_sel()

    def maj_reglages(self):
        self.b_mod.set_label(f"🧠 {IA.modele()}")
        self.b_inst.set_label("⚡ Instantané" if IA.instantane() else "⚡ Instantané : non"); self.on(self.b_inst, IA.instantane())

    # ── IA
    def copier_cmd(self):
        c = IA.premiere_commande(self.rep.get_text())
        if c: IA.copier(c); self.dire("⌨️ commande copiée", ok=True)

    def details(self): self.lancer_ia("Donne plus de détails, avec un exemple concret.", "🔁 Plus de détails", copie=False, garder=True)

    def nouvelle(self):
        if self.en_cours: return
        self.messages = []; self.b_cmd.hide(); self.rep.set_text("Nouvelle conversation."); self.meta.set_text(""); self.der = None; self.q.set_text(""); self.q.grab_focus()

    def envoyer(self):
        q = self.q.get_text().strip()
        if q and not self.en_cours: self.q.set_text(""); self.der = None; self.lancer_ia(q, "💬 " + q, copie=False, garder=True)

    def action(self, nom):
        if not self.sel: self.relire_sel()
        if not self.sel: self.dire("⚠️ rien de sélectionné : surligne un texte, puis Ctrl+R"); return
        titre, emo, consigne, copie = IA.ACTIONS[nom]; self.der = nom
        self.lancer_ia(consigne.format(t=IA.couper(self.sel)), f"{emo} {titre}", copie=copie, garder=False)

    def lancer_ia(self, prompt, intitule, copie, garder):
        if self.en_cours: return
        self.en_cours = True; self.stop = False; self.b_stop.show()
        m = IA.modele(); msgs = (self.messages if garder else []) + [{"role": "user", "content": prompt}]
        self.rep.set_text(""); self.meta.set_text(f"{intitule.upper()[:70]} · {m} · réflexion…"); self.statut_maj("réfléchit…")
        t0 = time.time()
        def ajout(t): GLib.idle_add(lambda: (self.rep.set_text(self.rep.get_text() + t), self.bas(), False)[2])
        def travail():
            err = ""; tout = ""
            try:
                if not IA.ollama_pret(): err = "Ollama ne répond pas (le programme d'IA ne s'est pas lancé)."
                else: tout = IA.discuter(msgs, m, ajout, stop=lambda: self.stop)
            except Exception as e: err = str(e)
            def fini():
                self.en_cours = False; self.b_stop.hide()
                if err: self.rep.set_text("⚠️ " + err); self.statut_maj("erreur"); return False
                self.messages = msgs + [{"role": "assistant", "content": tout}]
                self.b_cmd.set_visible(bool(IA.premiere_commande(tout)))
                if copie and tout: IA.copier(IA.nettoyer(tout) if hasattr(IA, "nettoyer") else tout)
                self.meta.set_text(f"{intitule.upper()[:70]} · {m} · {round(time.time() - t0)} s" + (" · COPIÉ" if copie and tout else "") + (" · ARRÊTÉ" if self.stop else ""))
                self.statut_maj(); return False
            GLib.idle_add(fini)
        threading.Thread(target=travail, daemon=True).start()

    def bas(self):
        a = self.sc.get_vadjustment(); a.set_value(a.get_upper())

    # ── réglages
    def modele_suivant(self):
        L = IA.MODELES; m = L[(L.index(IA.modele()) + 1) % len(L)] if IA.modele() in L else L[0]
        IA.set_modele(m); self.maj_reglages(); self.statut_maj(); self.zone.queue_draw()
        if IA.instantane(): threading.Thread(target=IA.charger_modele, args=(True,), daemon=True).start()

    def instantane(self):
        threading.Thread(target=lambda: (IA.basculer_instantane(), GLib.idle_add(self.maj_reglages)), daemon=True).start()
        self.dire("⚡ démarrage instantané : changement en cours…")


if __name__ == "__main__":
    Poste(); Gtk.main()
