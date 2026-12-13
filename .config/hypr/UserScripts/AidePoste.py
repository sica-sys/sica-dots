#!/usr/bin/env python3
"""❓ Aide-mémoire : la fenêtre de Super+H — style « console » (maquette validée le 12/12 : https://claude.ai/artifact/ApEv8dh1z4ErTjGX4XtM8m).
   La liste reste dans AideMemoire.sh (« AideMemoire.sh --liste » = touche⇥action⇥détail) : une seule source à tenir à jour.
   Tout au clavier : taper = chercher (sans accents) · ↑ ↓ choisir · Tab / Maj+Tab = rubrique · Entrée = lancer le raccourci
   · Ctrl+C = copier les touches · F1 = guide complet · F2 = tous les raccourcis (KooL) · Échap = effacer puis fermer. Re-lancer = fermer."""
import os, sys, subprocess, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("aide-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("aide-sica")
from HudFenetre import Hud, Gtk, Pango, V, lancer
from gi.repository import Gdk

OK, AV = "#5cff9d", "#ffc857"
MODS = {"super": "logo", "ctrl": "ctrl", "alt": "alt", "shift": "shift", "maj": "shift"}
NOMS = {"entrée": "Return", "entree": "Return", "espace": "space", "échap": "Escape", "tab": "Tab", "print": "Print", "impr": "Print",
        "←": "Left", "→": "Right", "↑": "Up", "↓": "Down", "suppr": "Delete", "retour": "BackSpace"}


def plat(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def liste():
    out = subprocess.run(["bash", os.path.join(HERE, "AideMemoire.sh"), "--liste"], capture_output=True, text=True).stdout
    secs = []
    for l in out.splitlines():
        if not l.strip(): continue
        k, a, d = (l.split("\t") + ["", "", ""])[:3]
        if k.startswith("━"): secs.append([a.strip(), []])
        elif secs: secs[-1][1].append((k, a, d))
        else: secs.append(["BASES", [(k, a, d)]])
    return secs


def commande_wtype(k):
    """« Super Ctrl M » → ["wtype", "-M", "logo", "-M", "ctrl", "-k", "m", …] ; None si ce n'est pas un simple raccourci"""
    mots = k.split()
    if not mots or len(mots) > 4: return None
    mods, touche = [], None
    for m in mots:
        b = m.lower()
        if b in MODS and touche is None: mods.append(MODS[b])
        elif touche is None and (len(m) == 1 or b in NOMS or (b[0] == "f" and b[1:].isdigit())):
            touche = NOMS.get(b, m.lower() if len(m) == 1 else m.upper())
        else: return None
    if touche is None or not mods: return None
    cmd = ["wtype"]
    for m in mods: cmd += ["-M", m]
    cmd += ["-k", touche]
    for m in reversed(mods): cmd += ["-m", m]
    return cmd


class Poste(Hud):
    def __init__(self):
        super().__init__("Aide-mémoire", "AIDE", "手引", aide=None, taille=(1040, 720))
        for w in (self.geant, self.kanji): w.set_no_show_all(True); w.hide()
        self.defile.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER); self.centre.set_margin_end(0); self.centre.set_spacing(10)
        A = self.ACC
        p = Gtk.CssProvider(); p.load_from_data(f"""
.con-ligne, .con-trait, .con-val, .con-sec, .con-pied, entry.con-q {{ font-family: "JetBrainsMono Nerd Font", monospace; }}
.con-ligne {{ font-size: 13px; color: #d6dcf0; }} .con-trait, .con-val {{ font-size: 12px; color: #6f7896; }}
.con-sec {{ font-size: 11px; color: {A}; letter-spacing: 1px; margin: 8px 0 2px 4px; }}
.con-pied {{ color: #6f7896; font-size: 11px; }}
entry.con-q {{ background: transparent; border: none; box-shadow: none; color: #ffffff; font-size: 15px; padding: 2px 0; }}
.con-gauche {{ border-right: 1px solid alpha(#ffffff,0.06); padding-right: 10px; }}
.con-droite {{ padding-left: 20px; padding-top: 10px; }}
list.con-arbre, list.con-arbre row {{ background-color: transparent; }}
list.con-arbre row {{ border-radius: 6px; padding: 1px 8px; }}
list.con-arbre row:selected {{ background-color: alpha({A},0.16); }}
list.con-arbre row:selected .con-ligne {{ color: #ffffff; }}
button.con-fil {{ border-radius: 999px; padding: 0 10px; min-height: 22px; background: none; border: 1px solid alpha(#ffffff,0.14); box-shadow: none; }}
button.con-fil label {{ font-size: 12px; color: #6f7896; }}
button.con-fil.on {{ border-color: {A}; background-color: alpha({A},0.15); }}
button.con-fil.on label {{ color: #ffffff; }}
label.cle {{ font-family: "JetBrainsMono Nerd Font"; font-weight: 800; font-size: 20px; color: #ffffff; background-color: #111726;
  border: 1.5px solid {A}; border-bottom-width: 4px; border-radius: 10px; box-shadow: 0 0 8px alpha({A},0.35); padding: 8px 14px; }}
label.plus {{ color: #6f7896; font-size: 16px; }}
label.titre-d {{ font-size: 18px; font-weight: bold; color: #ffffff; }}
label.det {{ color: #8e95b5; font-size: 13px; }}
label.kbd {{ font-family: "JetBrainsMono Nerd Font"; font-size: 12px; color: {OK}; border: 1px solid alpha(#ffffff,0.2); border-radius: 6px; padding: 2px 9px; }}
""".encode()); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        self.S = liste(); self.sec = -1; self.vis = []
        n = sum(len(x[1]) for x in self.S)
        self.statut.set_text(f"STATUS: {n} raccourcis · tape pour chercher · Échap = fermer")
        # invite + recherche
        inv = Gtk.Box(spacing=10); self.centre.pack_start(inv, False, False, 0)
        l = self.lbl("", "con-ligne"); l.set_markup(f"<span foreground='{A}'><b>sica ❯ aide</b></span>"); inv.pack_start(l, False, False, 0)
        self.q = self.cls(Gtk.Entry(), "con-q"); self.q.set_placeholder_text("tape pour chercher… (capture, fond, notes, alt t)")
        self.q.connect("changed", lambda *_: self.remplir(0)); inv.pack_start(self.q, True, True, 0)
        # rubriques en pastilles
        self.fb = Gtk.FlowBox(); self.fb.set_selection_mode(Gtk.SelectionMode.NONE); self.fb.set_max_children_per_line(20)
        self.fb.set_column_spacing(6); self.fb.set_row_spacing(6); self.centre.pack_start(self.fb, False, False, 0)
        self.pastilles = []
        for i, (nom, it) in enumerate([("Tout", None)] + [(s[0], s[1]) for s in self.S]):
            b = self.cls(Gtk.Button(label=nom.capitalize() + (f"  {len(it)}" if it else "")), "con-fil"); b.set_can_focus(False)
            b.connect("clicked", lambda _b, i=i: self.rubrique(i - 1)); self.fb.add(b); self.pastilles.append(b)
        # bas : arbre à gauche, touches en grand à droite
        bas = Gtk.Box(); self.centre.pack_start(bas, True, True, 0)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); self.cls(sc, "con-gauche")
        self.lb = self.cls(Gtk.ListBox(), "con-arbre"); self.lb.set_can_focus(False); sc.add(self.lb); bas.pack_start(sc, True, True, 0)
        self.lb.connect("row-selected", lambda _l, r: self.detail())
        self.lb.connect("row-activated", lambda *_: self.lancer_sel())
        self.droite = self.cls(Gtk.Box(orientation=V, spacing=10), "con-droite"); self.droite.set_size_request(400, -1)
        bas.pack_start(self.droite, False, False, 0)
        self.centre.pack_start(self.lbl("tape = chercher · ↑ ↓ choisir · Tab = rubrique · Entrée = lancer · Ctrl+C = copier · F1 = guide · F2 = tous les raccourcis KooL · Échap = effacer / fermer",
                                        "con-pied", wrap=True), False, False, 0)
        self.connect("key-press-event", self.touche)
        self.rubrique(-1); self.show_all(); self.q.grab_focus()

    def rubrique(self, i):
        self.sec = i
        for j, b in enumerate(self.pastilles): (b.get_style_context().add_class if j - 1 == i else b.get_style_context().remove_class)("on")
        self.remplir(0)

    def remplir(self, sel=0):
        for c in self.lb.get_children(): c.destroy()
        t = plat(self.q.get_text().strip()); self.vis = []
        for i, (nom, it) in enumerate(self.S):
            if self.sec >= 0 and i != self.sec: continue
            it = [x for x in it if not t or t in plat(" ".join(x) + " " + nom)]
            if not it: continue
            r = Gtk.ListBoxRow(); r.set_selectable(False); r.set_activatable(False); r.add(self.lbl(nom.upper(), "con-sec")); self.lb.add(r)
            for j, x in enumerate(it):
                r = Gtk.ListBoxRow(); b = Gtk.Box(spacing=10); r.add(b); r.x = x
                b.pack_start(self.lbl("└─" if j == len(it) - 1 else "├─", "con-trait"), False, False, 0)
                a = self.lbl(x[1], "con-ligne"); a.set_ellipsize(Pango.EllipsizeMode.END); b.pack_start(a, True, True, 0)
                b.pack_end(self.lbl(x[0], "con-val"), False, False, 0)
                self.lb.add(r); self.vis.append(r)
        if not self.vis:
            r = Gtk.ListBoxRow(); r.set_selectable(False); r.add(self.lbl("rien trouvé · F2 = tous les raccourcis (liste KooL)", "con-val")); self.lb.add(r)
        self.lb.show_all()
        if self.vis: self.lb.select_row(self.vis[min(sel, len(self.vis) - 1)])
        else: self.detail()

    def courant(self):
        r = self.lb.get_selected_row(); return getattr(r, "x", None)

    def detail(self):
        for c in self.droite.get_children(): c.destroy()
        x = self.courant()
        if x:
            k, a, d = x
            cles = Gtk.Box(spacing=8); cles.add = lambda w: cles.pack_start(w, False, False, 0)
            for i, m in enumerate(k.split()):
                if m in ("→", "/", "·", "ou", "+", "puis"): cles.add(self.lbl(m, "plus")); continue
                if i and cles.get_children(): cles.add(self.lbl("+", "plus"))
                cles.add(self.lbl(m, "cle"))
            self.droite.pack_start(cles, False, False, 0)
            self.droite.pack_start(self.lbl(a, "titre-d", wrap=True), False, False, 0)
            if d: self.droite.pack_start(self.lbl(d, "det", wrap=True), False, False, 0)
            kb = Gtk.Box(spacing=6)
            kb.pack_start(self.lbl("Entrée = lancer" if commande_wtype(k) else "Entrée = copier", "kbd"), False, False, 0)
            kb.pack_start(self.lbl("Ctrl+C = copier", "kbd"), False, False, 0)
            self.droite.pack_start(kb, False, False, 6)
            r = self.lb.get_selected_row()
            if r: GLib.idle_add(lambda: (self.voir(r), False)[1])
        self.droite.show_all()

    def voir(self, r):
        a = r.get_allocation(); adj = self.lb.get_parent().get_parent().get_vadjustment() if isinstance(self.lb.get_parent(), Gtk.Viewport) else None
        if adj:
            if a.y < adj.get_value(): adj.set_value(a.y)
            elif a.y + a.height > adj.get_value() + adj.get_page_size(): adj.set_value(a.y + a.height - adj.get_page_size())

    def bouger(self, d):
        if not self.vis: return
        r = self.lb.get_selected_row(); i = self.vis.index(r) if r in self.vis else 0
        self.lb.select_row(self.vis[max(0, min(len(self.vis) - 1, i + d))])

    def copier(self):
        x = self.courant()
        if x:
            subprocess.run(["wl-copy"], input=x[0], text=True)
            lancer("notify-send", "-a", "Aide-mémoire", "-t", "2000", "📋 Touches copiées", x[0])

    def lancer_sel(self):
        x = self.courant()
        if not x: return
        cmd = commande_wtype(x[0])
        if not cmd: self.copier(); return
        self.close()   # on ferme d'abord, puis on « appuie » sur les touches pour toi
        lancer("bash", "-c", "sleep 0.35; exec \"$@\"", "_", *cmd)

    def touche(self, _w, e):
        k, ctrl = e.keyval, bool(e.state & Gdk.ModifierType.CONTROL_MASK)
        if k == Gdk.KEY_Escape:
            if self.q.get_text(): self.q.set_text("")
            else: self.close()
            return True
        if k == Gdk.KEY_Down: self.bouger(1); return True
        if k == Gdk.KEY_Up: self.bouger(-1); return True
        if k == Gdk.KEY_Page_Down: self.bouger(10); return True
        if k == Gdk.KEY_Page_Up: self.bouger(-10); return True
        if k == Gdk.KEY_Tab: self.rubrique(self.sec + 1 if self.sec + 1 < len(self.S) else -1); return True
        if k == Gdk.KEY_ISO_Left_Tab: self.rubrique(self.sec - 1 if self.sec >= 0 else len(self.S) - 1); return True
        if k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter): self.lancer_sel(); return True
        if ctrl and k in (Gdk.KEY_c, Gdk.KEY_C) and not self.q.get_selection_bounds(): self.copier(); return True
        if k == Gdk.KEY_F1: lancer("python3", os.path.join(HERE, "Guide.py")); return True
        if k == Gdk.KEY_F2: lancer(os.path.expanduser("~/.config/hypr/scripts/KeyBinds.sh")); return True
        if not self.q.has_focus(): self.q.grab_focus_without_selecting()
        return False


if __name__ == "__main__":
    Poste(); Gtk.main()
