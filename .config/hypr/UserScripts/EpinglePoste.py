#!/usr/bin/env python3
"""📌 Tâche épinglée : la fenêtre de Super+Alt+P (style HUD du Bureau, 18/11) — remplace le menu Rofi d'Epingle.py.
   01 épingler un texte (syntaxe des Notes : @demain 14h ~30m @@lieu rem:1h 2! #tag) · 02 tes tâches du jour dans Super Productivity
   03 tes épingles (✅ fait / ✕ retirer / tout retirer) · 04 la carte : coin de l'écran, l'afficher.
   Le moteur reste Epingle.py (~/.local/state/taches-epinglees.json, rappels, carte, pastille Waybar). Re-lancer = fermer."""
import os, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("epingle-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("epingle-sica")
from HudFenetre import Hud, Gtk, Pango, V
import Epingle as E


class Poste(Hud):
    def __init__(self):
        super().__init__("Tâche épinglée", "ÉPINGLE", "付箋", aide=None, taille=(980, 660))
        self.entete(["Agenda", "Tâche épinglée"], "Tâche", "épinglée", "SUPER+ALT+P")
        self.ch = self.chiffres([("📌", "…", "épingles"), ("COIN", E.reglages()["coin"], "coin de la carte"),
                                 ("CARTE", "…", "sur l'écran"), ("SP", "…", "tâches du jour")])
        self.etiq("Épingler")
        c = self.carte(1, "✍️ Un texte", meta="SYNTAXE DES NOTES : @DEMAIN 14H · ~30M · @@LIEU · REM:1H (RAPPEL) · 2! (PRIORITÉ) · #TAG")
        l = Gtk.Box(spacing=8); c.pack_start(l, False, False, 0)
        self.t = self.cls(Gtk.Entry(), "champ"); self.t.set_placeholder_text("Ex. : Réviser le chapitre 3 @demain 18h ~45m 2!")
        self.t.connect("activate", lambda *_: self.epingler(self.t.get_text())); l.pack_start(self.t, True, True, 0)
        l.pack_start(self.bouton("📌 Épingler ↵", lambda: self.epingler(self.t.get_text()), "plein"), False, False, 0)
        self.centre.pack_start(self.fin(c), False, False, 0)
        cs = []
        self.c_sp = self.carte(2, "✅ Super Productivity · aujourd'hui", "…", True, meta="CLIC = ÉPINGLER CETTE TÂCHE")
        self.sp_boite = Gtk.Box(orientation=V, spacing=4); self.c_sp.pack_start(self.sp_boite, False, False, 0)
        self.sp_boite.pack_start(self.lbl("Lecture de Super Productivity…", "cd"), False, False, 0); cs.append(self.fin(self.c_sp))
        self.c_ep = self.carte(3, "📋 Mes épingles", meta="✅ FAIT ET ✕ RETIRER ENLÈVENT L'ÉPINGLE (ET SES RAPPELS)")
        self.ep_boite = Gtk.Box(orientation=V, spacing=4); self.c_ep.pack_start(self.ep_boite, False, False, 0); cs.append(self.fin(self.c_ep))
        c = self.carte(4, "📐 La carte sur l'écran", meta="LA CARTE S'AFFICHE TANT QU'IL Y A UNE ÉPINGLE · PASTILLE 📌 DANS LA BARRE")
        c.pack_start(self.chips([(k, k) for k in E.COINS], E.reglages()["coin"], self.coin), False, False, 0)
        c.pack_start(self.bouton("👁️ Afficher la carte", self.afficher), False, False, 0); cs.append(self.fin(c))
        self.centre.pack_start(self.grille(cs, 300, meme_hauteur=False, colonnes=2), False, False, 0)
        self.statut.set_text("STATUS: PRÊT · écris puis Entrée pour épingler")
        self.maj(); self.show_all(); self.t.grab_focus()
        threading.Thread(target=lambda: GLib.idle_add(self.montrer_sp, E.taches_sp()), daemon=True).start()

    def maj(self):
        l = E.charger(); self.ch["📌"].set_text(str(len(l)))
        self.ch["CARTE"].set_text("affichée" if E.carte_active() else ("masquée" if os.path.exists(E.MASQUEE) else "non"))
        for c in self.ep_boite.get_children(): c.destroy()
        if not l: self.ep_boite.pack_start(self.lbl("Aucune épingle pour l'instant.", "cd"), False, False, 0)
        for p in l:
            r = Gtk.Box(spacing=6); prio = E.decoder(p["texte"])[2]
            x = self.lbl(f"{E.PRIOS[prio][0] if prio else '📌'}  {E.resume(p, 60)}", "cd"); x.set_ellipsize(Pango.EllipsizeMode.END); r.pack_start(x, True, True, 0)
            r.pack_end(self.bouton("✕", lambda i=p["id"]: self.retirer(i, "✕ retirée"), "petit", tip="Retirer l'épingle"), False, False, 0)
            r.pack_end(self.bouton("✅", lambda i=p["id"]: self.retirer(i, "✅ faite"), "petit", tip="Fait : retirer l'épingle"), False, False, 0)
            self.ep_boite.pack_start(r, False, False, 0)
        if len(l) > 1: self.ep_boite.pack_start(self.bouton("🗑️ Tout retirer", self.tout), False, False, 0)
        self.etat_carte(self.c_ep, str(len(l)), bool(l)); self.ep_boite.show_all()

    def montrer_sp(self, ts):
        for c in self.sp_boite.get_children(): c.destroy()
        if ts is None: self.sp_boite.pack_start(self.lbl("Super Productivity ne répond pas : ouvre-le, ou épingle un texte (carte 01).", "cd", wrap=True), False, False, 0); n = "fermé"
        elif not ts: self.sp_boite.pack_start(self.lbl("Aucune tâche aujourd'hui.", "cd"), False, False, 0); n = "0"
        else:
            n = str(len(ts))
            for t in ts[:10]:
                b = self.cls(Gtk.Button(), "chip"); x = self.lbl("📌  " + t, "cd"); x.set_ellipsize(Pango.EllipsizeMode.END); b.add(x)
                b.connect("clicked", lambda _b, t=t: self.epingler(t)); self.sp_boite.pack_start(b, False, False, 0)
        self.ch["SP"].set_text(n); self.etat_carte(self.c_sp, n, ts is not None); self.sp_boite.show_all(); return False

    def epingler(self, t):
        t = t.strip()
        if not t: return
        E.ajouter(t); self.t.set_text(""); self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>📌 ÉPINGLÉE</span> · {GLib.markup_escape_text(t[:60])}")
        GLib.timeout_add(500, lambda: (self.maj(), False)[1])

    def retirer(self, i, quoi):
        E.retirer_id(i); self.statut.set_text(f"STATUS: {quoi}"); self.maj()

    def tout(self):
        E.tout_retirer(); self.statut.set_text("STATUS: 🗑️ toutes les épingles retirées"); self.maj()

    def coin(self, k):
        E.regler(coin=k); E.lancer_carte(force=True); self.ch["COIN"].set_text(k)

    def afficher(self):
        try: os.remove(E.MASQUEE)
        except OSError: pass
        E.lancer_carte(force=True); GLib.timeout_add(800, lambda: (self.maj(), False)[1])


if __name__ == "__main__":
    Poste(); Gtk.main()
