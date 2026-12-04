#!/usr/bin/env python3
"""🤖 IA locale : la fenêtre de Super+Alt+I (style HUD du Bureau), maquette validée le 18/11.
   Tout ce que faisait le menu Rofi d'IA.py, dans une fenêtre qui reste ouverte :
   01 question rapide (réponse au fil de l'eau, la conversation continue) · 02 les 7 actions sur le texte sélectionné
   03 écran (capture, OCR) · 04 tes outils · 05 musique · 06 réglages (démarrage instantané, modèle, gestion des modèles).
   Le moteur reste IA.py (mêmes consignes, mêmes réglages dans ~/.config/ia-locale). Re-lancer = fermer."""
import os, sys, threading, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("ia-poste"): sys.exit(0)          # déjà ouverte → Super+Alt+I la ferme
from gi.repository import GLib
GLib.set_prgname("ia-sica")
from HudFenetre import Hud, Gtk, Pango, lancer, V
import IA

IA_PY = os.path.join(HERE, "IA.py")
ACTIONS_UI = [("expliquer", "🔎 Expliquer"), ("traduire", "🌐 Traduire"), ("corriger", "✏️ Corriger → copié"),
              ("poli", "🙂 Reformuler poli"), ("court", "✂️ Reformuler court"), ("pro", "💼 Reformuler pro"), ("resumer", "📝 Résumer")]


class Poste(Hud):
    def __init__(self):
        super().__init__("IA locale", "IA", "知能", aide="ia")
        self.messages = []; self.en_cours = False; self.stop = False; self.sel = IA.selection()
        self.entete(["Outils", "IA locale"], "IA", "locale", "OLLAMA · HORS LIGNE")
        self.ch = self.chiffres([("MODÈLE", IA.modele(), "modèle utilisé"), ("MODÈLES", len(IA.MODELES), "installés"),
                                 ("INSTANT", "oui" if IA.instantane() else "non", "démarrage instantané"),
                                 ("SÉLECTION", self.mots(), "texte surligné")])
        # 01 question
        self.etiq("💬 Question rapide")
        c = self.carte(1, "Pose ta question", "prêt"); self.c1 = c
        l = Gtk.Box(spacing=8); c.pack_start(l, False, False, 0)
        self.q = self.cls(Gtk.Entry(), "champ"); self.q.set_placeholder_text("Ex. : c'est quoi la différence entre TCP et UDP ?")
        self.q.connect("activate", lambda *_: self.envoyer()); l.pack_start(self.q, True, True, 0)
        self.b_env = self.bouton("Envoyer ↵", self.envoyer, "plein"); l.pack_start(self.b_env, False, False, 0)
        boite = self.cls(Gtk.Box(orientation=V, spacing=4), "reponse"); c.pack_start(boite, False, False, 0)
        self.rep_meta = self.lbl("", "meta"); boite.pack_start(self.rep_meta, False, False, 0)
        self.rep = self.lbl("La réponse s'affiche ici, au fil de l'eau. Tu peux enchaîner les questions : l'IA se souvient de la conversation.",
                            "reponse-txt", wrap=True, select=True); boite.pack_start(self.rep, False, False, 0)
        self.b_stop = self.bouton("■ Arrêter", lambda: setattr(self, "stop", True), "chip")
        self.b_cmd = self.bouton("📋 Copier la commande", lambda: self.copier_cmd(), tip="Copie seulement la commande proposée par l'IA")
        c.pack_start(self.rangee(self.bouton("📋 Copier la réponse", lambda: IA.copier(self.rep.get_text())), self.b_cmd,
                                 self.bouton("🔁 Plus de détails", lambda: self.lancer_ia("Donne plus de détails, avec un exemple concret.", "🔁 Plus de détails", copie=False, garder=True)),
                                 self.bouton("🗑️ Nouvelle question", self.nouvelle), self.b_stop), False, False, 0)
        self.centre.pack_start(self.fin(c), False, False, 0)
        # 02 sélection
        self.etiq("✂️ Sur le texte sélectionné")
        c = self.carte(2, "Ta sélection", meta="LE RÉSULTAT S'AFFICHE DANS LA CARTE 01 · « → COPIÉ » = COPIÉ TOUT SEUL"); self.c2 = c
        self.cite = self.lbl("", "cite", wrap=True); c.pack_start(self.cite, False, False, 0)
        c.pack_start(self.rangee(*[self.bouton(t, lambda n=n: self.action(n)) for n, t in ACTIONS_UI],
                                 self.bouton("↻ Relire la sélection", self.relire_sel)), False, False, 0)
        self.montrer_sel(); self.centre.pack_start(self.fin(c), False, False, 0)
        # 03 → 06
        cs = []
        c = self.carte(3, "🖥️ Écran")
        for t, cmd in (("🔤 Capture d'une zone → expliquer / traduire", ["python3", IA_PY, "capture"]),
                       ("🔤 OCR : lire une zone → texte copié (sans IA)", ["bash", os.path.join(HERE, "Texte.sh"), "ocr"]),
                       ("🔤🌐 OCR : lire une zone et la traduire", ["bash", os.path.join(HERE, "Texte.sh"), "ocr-traduire"])):
            c.pack_start(self.bouton(t, lambda cmd=cmd: lancer(cmd)), False, False, 0)
        cs.append(self.fin(c))
        c = self.carte(4, "🧰 Tes outils")
        for t, arg in (("📝 Note en cours → résumer · cases ☐ · corriger", "note"), ("🛡️ Expliquer un scan (~/Pentest/loot)", "scan"),
                       ("☀️ Par quoi commencer aujourd'hui ?", "jour")):
            c.pack_start(self.bouton(t, lambda a=arg: lancer(["python3", IA_PY, a])), False, False, 0)
        c.pack_start(self.bouton("🖥️ Clishe : parler au terminal en français", lambda: lancer(["bash", os.path.join(HERE, "Clishe.sh")])), False, False, 0)
        cs.append(self.fin(c))
        c = self.carte(5, "🎵 Musique", meta="AUSSI DANS LE LECTEUR → 🎧 IA ▾")
        c.pack_start(self.bouton("🎵 Parle-moi de ce titre", lambda: lancer(["python3", IA_PY, "titre"])), False, False, 0)
        c.pack_start(self.bouton("🎧 Playlist d'humeur", lambda: lancer(["python3", IA_PY, "humeur"])), False, False, 0)
        cs.append(self.fin(c))
        c = self.carte(6, "⚙️ Réglages", meta="INSTANTANÉ = MODÈLE GARDÉ EN MÉMOIRE · ~3 GO DE RAM")
        self.interrupteur(c, "⚡ Démarrage instantané", IA.instantane(), self.instantane)
        c.pack_start(self.chips([(m, IA.NOMS[m]) for m in IA.MODELES], IA.modele(), self.choisir_modele), False, False, 0)
        c.pack_start(self.bouton("⚡ Modèles d'IA : télécharger, mesurer la vitesse ↗", lambda: lancer(["bash", os.path.join(HERE, "ModelesIA.sh")])), False, False, 0)
        cs.append(self.fin(c))
        self.centre.pack_start(self.grille(cs, 250), False, False, 0)
        self.statut_maj(); self.show_all(); self.b_stop.hide(); self.b_cmd.hide(); self.q.grab_focus()

    # ── affichage ──
    def mots(self): return f"{len(self.sel.split())} mots" if self.sel else "rien"
    def statut_maj(self, txt="PRÊT"):
        self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>{GLib.markup_escape_text(txt)}</span> · {GLib.markup_escape_text(IA.modele())} · sur le processeur · rien ne sort du PC")
    def montrer_sel(self):
        t = self.sel
        self.cite.set_text(("« " + (t[:300] + ("…" if len(t) > 300 else "")).replace("\n", " ") + " »") if t else
                           "Rien de sélectionné : surligne un texte à la souris (n'importe où), puis clique sur « ↻ Relire la sélection ».")
        self.etat_carte(self.c2, self.mots() if t else "rien", bool(t)); self.ch["SÉLECTION"].set_text(self.mots())
    def relire_sel(self): self.sel = IA.selection(); self.montrer_sel()

    # ── IA ──
    def copier_cmd(self):
        c = IA.premiere_commande(self.rep.get_text())
        if c: IA.copier(c); self.rep_meta.set_text(self.rep_meta.get_text().split(" · 📋")[0] + " · 📋 COMMANDE COPIÉE")
    def nouvelle(self):
        if self.en_cours: return
        self.messages = []; self.b_cmd.hide(); self.rep.set_text("Nouvelle conversation."); self.rep_meta.set_text(""); self.q.set_text(""); self.q.grab_focus()
    def envoyer(self):
        q = self.q.get_text().strip()
        if q and not self.en_cours: self.q.set_text(""); self.lancer_ia(q, q, copie=False, garder=True)
    def action(self, nom):
        if not self.sel: self.relire_sel()
        if not self.sel: return
        titre, emo, consigne, copie = IA.ACTIONS[nom]
        self.lancer_ia(consigne.format(t=IA.couper(self.sel)), f"{emo} {titre}", copie=copie, garder=False)
    def lancer_ia(self, prompt, intitule, copie, garder):
        if self.en_cours: return
        self.en_cours = True; self.stop = False; self.b_stop.show(); self.b_env.set_sensitive(False)
        m = IA.modele(); msgs = (self.messages if garder else []) + [{"role": "user", "content": prompt}]
        self.rep.set_text(""); self.rep_meta.set_text(f"{intitule.upper()[:60]} · {m} · réflexion…")
        self.etat_carte(self.c1, "réfléchit…", True); self.statut_maj("RÉFLÉCHIT…")
        import time; t0 = time.time()
        def ajout(t): GLib.idle_add(lambda: (self.rep.set_text(self.rep.get_text() + t), False)[1])
        def travail():
            err = ""; tout = ""
            try:
                if not IA.ollama_pret(): err = "Ollama ne répond pas (le programme d'IA ne s'est pas lancé)."
                else: tout = IA.discuter(msgs, m, ajout, stop=lambda: self.stop)
            except Exception as e: err = str(e)
            def fini():
                self.en_cours = False; self.b_stop.hide(); self.b_env.set_sensitive(True)
                if err: self.rep.set_text("⚠️ " + err); self.etat_carte(self.c1, "erreur", False); self.statut_maj("ERREUR"); return False
                self.messages = msgs + [{"role": "assistant", "content": tout}]
                self.b_cmd.set_visible(bool(IA.premiere_commande(tout)))
                if copie and tout: IA.copier(IA.nettoyer(tout) if hasattr(IA, "nettoyer") else tout)
                self.rep_meta.set_text(f"{intitule.upper()[:60]} · {m} · {round(time.time() - t0)} s" + (" · COPIÉ" if copie and tout else "") + (" · ARRÊTÉ" if self.stop else ""))
                self.etat_carte(self.c1, "prêt", True); self.statut_maj(); return False
            GLib.idle_add(fini)
        threading.Thread(target=travail, daemon=True).start()

    # ── réglages ──
    def instantane(self, oui):
        if oui != IA.instantane(): threading.Thread(target=IA.basculer_instantane, daemon=True).start()
        self.ch["INSTANT"].set_text("oui" if oui else "non")
    def choisir_modele(self, m):
        IA.set_modele(m); self.ch["MODÈLE"].set_text(m); self.statut_maj()
        if IA.instantane(): threading.Thread(target=IA.charger_modele, args=(True,), daemon=True).start()


if __name__ == "__main__":
    Poste(); Gtk.main()
