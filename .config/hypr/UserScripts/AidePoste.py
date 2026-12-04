#!/usr/bin/env python3
"""❓ Aide-mémoire : la fenêtre de Super+H (style HUD du Bureau, 18/11) — remplace l'affichage Rofi.
   La liste reste dans AideMemoire.sh (« AideMemoire.sh --liste » = touche⇥action⇥détail) : une seule source à tenir à jour.
   Tape pour filtrer (sans accents) · 📖 Guide complet · 🔎 tous les raccourcis (KeyBinds.sh de KooL). Re-lancer = fermer."""
import os, sys, subprocess, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("aide-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("aide-sica")
from HudFenetre import Hud, Gtk, Pango, V, lancer
from gi.repository import Gdk

CSS = b"""
label.touche { font-family: "JetBrains Mono", monospace; font-size: 11px; color: #ecedf2; background-color: #20232c;
  border: 1px solid #3a3d48; border-bottom-width: 2px; border-radius: 3px; padding: 1px 6px; }
label.fleche { color: #5b6070; font-size: 11px; }
.ligne-aide { padding: 4px 6px; border-bottom: 1px solid #1d1f26; }
"""


def plat(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def liste():
    out = subprocess.run(["bash", os.path.join(HERE, "AideMemoire.sh"), "--liste"], capture_output=True, text=True).stdout
    return [tuple((l.split("\t") + ["", "", ""])[:3]) for l in out.splitlines() if l.strip()]


class Poste(Hud):
    def __init__(self):
        super().__init__("Aide-mémoire", "AIDE", "手引", aide=None, taille=(1040, 720))
        p = Gtk.CssProvider(); p.load_from_data(CSS); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        self.L = liste(); n = sum(1 for k, _a, _d in self.L if not k.startswith("━"))
        self.statut.set_text(f"STATUS: {n} raccourcis · tape pour chercher · Échap = fermer")
        self.entete(["Aide", "Aide-mémoire"], "Aide-mémoire", "", "SUPER+H")
        self.centre.pack_start(self.rangee(self.bouton("📖 Guide complet (tout expliqué + dépannage)", lambda: lancer("python3", os.path.join(HERE, "Guide.py")), "plein"),
                                           self.bouton("🔎 Tous les raccourcis (liste KooL)", lambda: lancer(os.path.expanduser("~/.config/hypr/scripts/KeyBinds.sh")),
                                                       tip="Aussi clic droit sur HINT! dans la barre")), False, False, 0)
        self.q = self.cls(Gtk.Entry(), "champ"); self.q.set_placeholder_text("🔎 Chercher un raccourci ou une action (ex. capture, fond, notes, Alt T)…")
        self.q.connect("changed", lambda *_: self.remplir()); self.centre.pack_start(self.q, False, False, 0)
        self.boite = Gtk.Box(orientation=V, spacing=2); self.centre.pack_start(self.boite, False, False, 0)
        self.connect("key-press-event", self.touche_tapee)
        self.remplir(); self.show_all(); self.q.grab_focus()

    def touche_tapee(self, _w, e):
        if not self.q.has_focus() and e.string and e.string.isprintable() and not e.state & Gdk.ModifierType.CONTROL_MASK:
            self.q.grab_focus(); return False
        return False

    def touches(self, k):
        b = Gtk.Box(spacing=3)
        for mot in k.split(" "):
            if not mot: continue
            if mot in ("→", "/", "·", "ou", "+", "puis"): b.pack_start(self.lbl(mot, "fleche"), False, False, 0)
            else: b.pack_start(self.lbl(mot, "touche"), False, False, 0)
        return b

    def remplir(self):
        for c in self.boite.get_children(): c.destroy()
        q = plat(self.q.get_text().strip()); section = None; vus = 0; carte = None
        for k, a, d in self.L:
            if k.startswith("━"): section = a; carte = None; continue
            if q and q not in plat(f"{k} {a} {d} {section or ''}"): continue
            if carte is None:
                b = Gtk.Box(spacing=10); b.pack_start(self.lbl((section or "").upper(), "etiq"), False, False, 0)
                l = self.cls(Gtk.Box(), "ligne-etiq"); l.set_valign(Gtk.Align.CENTER); b.pack_start(l, True, True, 0)
                self.boite.pack_start(b, False, False, 6)
                carte = self.cls(Gtk.Box(orientation=V), "carte"); self.boite.pack_start(carte, False, False, 0)
            r = self.cls(Gtk.Box(spacing=12), "ligne-aide"); t = self.touches(k); t.set_size_request(250, -1); r.pack_start(t, False, False, 0)
            col = Gtk.Box(orientation=V); r.pack_start(col, True, True, 0)
            col.pack_start(self.lbl(a, "ct", wrap=True), False, False, 0)
            if d: col.pack_start(self.lbl(d, "cd", wrap=True), False, False, 0)
            carte.pack_start(r, False, False, 0); vus += 1
        if not vus: self.boite.pack_start(self.lbl("Rien trouvé. Essaie un autre mot, ou 🔎 Tous les raccourcis (liste KooL).", "cd"), False, False, 10)
        self.boite.show_all()


if __name__ == "__main__":
    Poste(); Gtk.main()
