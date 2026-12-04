#!/usr/bin/env python3
"""📝 Notes : la fenêtre de Super+O (style « verre » arrondi + couleur Cava + grand 記録, maquette validée le 24/11 ; avant : HUD du 18/11) — remplace le petit menu Rofi de Notes.py.
   01 note rapide écrite ici (rangée en haut de 📥 Boîte de réception, comme « Notes.py rapide ») · ➕ nouvelle note · 📝 mes notes
   02 les dernières notes (clic = l'ouvrir) · 03 agenda du mois, ma journée · 04 menu Cyber · 05 « rouvrir la dernière note ».
   Les notes restent dans ~/Notes ; l'éditeur reste Notes.py. Re-lancer = fermer."""
import os, sys, time, datetime as dt, subprocess, shlex
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("notes-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("notes-sica")
from HudFenetre import Gtk, Pango, V, lancer

D = os.path.expanduser("~/Notes"); BOITE = os.path.join(D, "Boite-de-reception.md"); DUREE = os.path.join(D, ".reprise-duree")
NOTES = os.path.join(HERE, "Notes.py")


def notes():
    try: fs = [os.path.join(D, f) for f in os.listdir(D) if f.endswith(".md")]
    except OSError: fs = []
    return sorted(fs, key=os.path.getmtime, reverse=True)


def titre(f):
    try:
        for l in open(f, encoding="utf-8", errors="ignore"):
            l = l.strip().lstrip("#").strip()
            if l: return l[:70]
    except OSError: pass
    return os.path.basename(f)[:-3]


CSS = """
/* 24/11 : style « verre » validé (maquette https://claude.ai/artifact/VrV8DD8LGkmeDg4Ur1TP8v) · #c678dd = couleur Cava */
window.notes-verre { background-color: #14151d;
  background-image: radial-gradient(ellipse at 90% 0%, alpha(#c678dd,0.26), transparent 60%), radial-gradient(ellipse at 0% 100%, alpha(#c678dd,0.12), transparent 60%); color: #eceef5; }
.cote { background-color: alpha(black,0.22); border-right: 1px solid alpha(white,0.10); padding: 16px 10px; }
label.app-ic { font-size: 22px; min-width: 30px; }          /* icônes sans bulle derrière (demande de Sica, 24/11) */
label.app-nom { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 16px; color: #eceef5; }
label.doux { color: #9298ab; font-size: 11px; }
label.sep { color: #9298ab; font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 2px; }
button.nav { background-image: none; background-color: transparent; border: none; box-shadow: none; border-radius: 10px; padding: 8px 10px; color: #9298ab; }
button.nav label { color: #9298ab; }
button.nav:hover { background-color: alpha(white,0.08); }
button.nav:hover label { color: #eceef5; }
button.nav.on { background-color: shade(#c678dd, 0.85); }
button.nav.on label { color: white; }
label.compte { font-family: "JetBrains Mono", monospace; font-size: 10px; background-color: alpha(white,0.08); border-radius: 6px; padding: 1px 6px; }
button.tag { background-image: none; background-color: transparent; border: none; box-shadow: none; border-radius: 8px; padding: 3px 10px; }
button.tag:hover { background-color: alpha(white,0.06); }
label.tag-nom { color: #c678dd; font-size: 12px; }
label.h1 { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 22px; color: #eceef5; }
button.rond { background-image: none; background-color: alpha(white,0.08); border: 1px solid alpha(white,0.10); border-radius: 9px; box-shadow: none; padding: 2px 8px; color: #9298ab; }
button.rond:hover { border-color: #c678dd; }
.banniere { border: 1px solid alpha(white,0.10); border-radius: 16px; padding: 18px 20px;
  background-image: linear-gradient(120deg, mix(#c678dd,#1a1030,0.55), mix(#c678dd,#14151d,0.88)); }
label.kj-banniere { font-size: 112px; font-weight: 900; color: alpha(white,0.13); letter-spacing: 8px; }
label.kj-fond { font-size: 230px; font-weight: 900; color: alpha(#c678dd,0.15); }
label.salut { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 30px; color: white; }
label.blanc-doux { color: alpha(white,0.75); font-size: 12px; }
label.heure { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 38px; color: white; }
.verre { background-color: alpha(white,0.05); border: 1px solid alpha(white,0.10); border-radius: 14px; padding: 12px 14px; }
label.titre-carte { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 14px; color: #eceef5; }
.barre-titre { background-color: #c678dd; border-radius: 2px; min-width: 3px; min-height: 14px; }
entry.champ { background-color: alpha(black,0.25); color: #eceef5; border: 1px solid alpha(white,0.10); border-radius: 11px; padding: 9px 12px; box-shadow: none; }
entry.champ:focus { border-color: #c678dd; }
button.plein { background-image: none; background-color: #c678dd; border: none; border-radius: 11px; box-shadow: none; padding: 8px 16px; }
button.plein label { color: #1b1029; font-weight: bold; }
button.tuile { background-image: none; background-color: alpha(white,0.05); border: 1px solid alpha(white,0.10); border-radius: 12px; box-shadow: none; padding: 9px 10px; }
button.tuile:hover { border-color: #c678dd; background-color: alpha(#c678dd,0.10); }
label.tuile-ic { font-size: 20px; min-width: 28px; }
label.tuile-t { color: #eceef5; font-weight: 600; font-size: 12.5px; }
button.ligne { background-image: none; background-color: alpha(black,0.18); border: 1px solid transparent; border-radius: 10px; box-shadow: none; padding: 6px 10px; }
button.ligne:hover { border-color: alpha(#c678dd,0.5); background-color: alpha(#c678dd,0.12); }
button.ligne.prem { border-color: alpha(#c678dd,0.5); background-color: alpha(#c678dd,0.12); }
label.ligne-ic { font-size: 15px; min-width: 22px; }
label.ligne-t { color: #eceef5; font-weight: 600; font-size: 12.5px; }
label.mono { font-family: "JetBrains Mono", monospace; color: #9298ab; font-size: 11px; }
button.chip { background-image: none; background-color: transparent; border: 1px solid alpha(white,0.10); border-radius: 20px; box-shadow: none; padding: 2px 10px; }
button.chip label { color: #9298ab; font-size: 11px; }
button.chip.on { border-color: #c678dd; background-color: alpha(#c678dd,0.20); }
button.chip.on label { color: #eceef5; }
label.statut { font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 1px; color: #9298ab; }
label.meta { font-family: "JetBrains Mono", monospace; font-size: 10px; color: #9298ab; }
popover, popover.background { border-radius: 12px; }
scrolledwindow, viewport { background-color: transparent; background-image: none; }
"""
# après teinter (qui remet les boutons à 4 px) : ce menu garde ses coins arrondis
ARRONDI = """
button.nav, button.ligne, button.rond { border-radius: 10px; } button.tuile { border-radius: 12px; } button.plein { border-radius: 11px; }
button.chip { border-radius: 20px; } button.tag { border-radius: 8px; }
"""


def etiquettes(L, n=6):
    import re, collections
    c = collections.Counter()
    for f in L:
        try: c.update(t.lower() for t in re.findall(r"(?<![\w&/])#([a-zA-Zéèàç][\w-]+)", open(f, encoding="utf-8", errors="ignore").read()))
        except OSError: pass
    return c.most_common(n)


class Poste(Gtk.Window):
    def __init__(self):
        super().__init__(title="Notes")
        from gi.repository import Gdk
        try: import CouleurCava; css = CouleurCava.teinter(CSS) + ARRONDI
        except Exception: css = CSS + ARRONDI
        pr = Gtk.CssProvider(); pr.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), pr, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.set_default_size(1000, 680); self.cls(self, "notes-verre")
        self.connect("key-press-event", lambda _w, e: (self.close(), True)[1] if e.keyval == Gdk.KEY_Escape else False)
        self.connect("destroy", Gtk.main_quit)
        L = notes()
        try: nb = sum(1 for l in open(BOITE, encoding="utf-8") if l.strip())
        except OSError: nb = 0
        try: self.mn = int(open(DUREE).read().strip())
        except Exception: self.mn = 10
        der = time.strftime("%d/%m", time.localtime(os.path.getmtime(L[0]))) if L else "—"

        ov = Gtk.Overlay(); self.add(ov)                 # le grand 記録 DERRIÈRE le contenu (le contenu est posé par-dessus)
        kj = self.lbl("記\n録", "kj-fond"); kj.set_halign(Gtk.Align.END); kj.set_valign(Gtk.Align.END); kj.set_margin_end(6)
        kj.set_justify(Gtk.Justification.CENTER); ov.add(kj)
        base = Gtk.Box(); ov.add_overlay(base)

        # ── barre de gauche
        cote = self.cls(Gtk.Box(orientation=V, spacing=4), "cote"); cote.set_size_request(205, -1); base.pack_start(cote, False, False, 0)
        app = Gtk.Box(spacing=10); app.set_margin_bottom(12); cote.pack_start(app, False, False, 0)
        app.pack_start(self.lbl("📝", "app-ic"), False, False, 0)
        t = Gtk.Box(orientation=V); t.set_valign(Gtk.Align.CENTER); app.pack_start(t, False, False, 0)
        t.pack_start(self.lbl("Notes", "app-nom"), False, False, 0); t.pack_start(self.lbl("Super+O", "doux"), False, False, 0)
        for txt, n, f, on in (("🏠  Accueil", None, None, True), ("📝  Mes notes", len(L), lambda: self.ouvrir(), False),
                              ("📥  Boîte de réception", nb, lambda: self.ouvrir("boite"), False),
                              ("📅  Agenda du mois", None, lambda: lancer(os.path.join(HERE, "AgendaMeteo.sh"), "agenda"), False),
                              ("☀️  Ma journée", None, lambda: lancer("python3", os.path.join(HERE, "Resume.py")), False),
                              ("🎯  Cyber", None, self.cyber, False)):
            cote.pack_start(self.nav(txt, n, f, on), False, False, 0)
        tags = etiquettes(L)
        if tags:
            s_ = self.lbl("ÉTIQUETTES", "sep"); s_.set_margin_top(12); s_.set_margin_start(10); cote.pack_start(s_, False, False, 0)
            for tg, n in tags:
                b = self.cls(Gtk.Button(), "tag"); bx = Gtk.Box(); b.add(bx)
                bx.pack_start(self.lbl("#" + tg, "tag-nom"), True, True, 0); bx.pack_end(self.lbl(str(n), "doux"), False, False, 0)
                b.set_tooltip_text(f"Ouvrir mes notes, filtrées sur #{tg}")
                b.connect("clicked", lambda _b, tg=tg: self.ouvrir("#" + tg)); cote.pack_start(b, False, False, 0)
        bas = Gtk.Box(); cote.pack_end(bas, False, False, 0); bas.set_margin_start(10); bas.set_margin_end(6)
        self.l_reprise = self.lbl(self.nom_duree(self.mn), "doux")
        bas.pack_start(self.lbl("⏱️ Reprise", "doux"), False, False, 0); bas.pack_end(self.l_reprise, False, False, 0)

        # ── centre
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); base.pack_start(sc, True, True, 0)
        c = Gtk.Box(orientation=V, spacing=14); c.set_border_width(18); sc.add(c); self.centre = c
        h = Gtk.Box(spacing=6); c.pack_start(h, False, False, 0)
        h.pack_start(self.lbl("Accueil", "h1"), False, False, 0)
        bx_ = self.cls(Gtk.Button(label="✕"), "rond"); bx_.connect("clicked", lambda *_: self.close()); h.pack_end(bx_, False, False, 0)

        # bannière : bonjour + chiffres · grand 記録 au milieu · date et heure
        bo = Gtk.Overlay(); c.pack_start(bo, False, False, 0)
        ban = self.cls(Gtk.Box(spacing=16), "banniere"); ban.set_size_request(-1, 124); bo.add(ban)
        k2 = self.lbl("記録", "kj-banniere"); k2.set_halign(Gtk.Align.CENTER); k2.set_valign(Gtk.Align.CENTER); bo.add_overlay(k2); bo.set_overlay_pass_through(k2, True)
        g = Gtk.Box(orientation=V); g.set_valign(Gtk.Align.CENTER); ban.pack_start(g, True, True, 0)
        hr = time.localtime().tm_hour
        g.pack_start(self.lbl(("Bonjour" if 5 <= hr < 18 else "Bonsoir") + ", Sica", "salut"), False, False, 0)
        g.pack_start(self.lbl(f"{len(L)} notes · {nb} lignes dans la boîte · dernière modifiée le {der}", "blanc-doux"), False, False, 0)
        d = Gtk.Box(orientation=V); d.set_valign(Gtk.Align.CENTER); ban.pack_end(d, False, False, 0)
        J = ["Lun.", "Mar.", "Mer.", "Jeu.", "Ven.", "Sam.", "Dim."]; M = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
        n_ = dt.datetime.now()
        d.pack_start(self.lbl(f"{J[n_.weekday()]} {n_.day} {M[n_.month - 1]}", "blanc-doux", x=1), False, False, 0)
        self.l_heure = self.lbl(n_.strftime("%H:%M"), "heure", x=1); d.pack_start(self.l_heure, False, False, 0)
        GLib.timeout_add_seconds(20, lambda: (self.l_heure.set_text(time.strftime("%H:%M")), True)[1])

        # ⚡ note rapide
        v = self.carte("⚡ Note rapide → 📥 Boîte de réception", "Entrée = garder"); c.pack_start(v, False, False, 0)
        l = Gtk.Box(spacing=8); v.pack_start(l, False, False, 0)
        self.rapide = self.cls(Gtk.Entry(), "champ")
        self.rapide.set_placeholder_text("Une ligne… / = menu (mise en forme, @demain, priorité 1!)")
        self.rapide.connect("activate", lambda *_: self.garder()); self.rapide.connect("key-press-event", self.touche_rapide)
        l.pack_start(self.rapide, True, True, 0); l.pack_start(self.bouton("Garder ↵", self.garder, "plein"), False, False, 0)

        # accès rapide
        v = self.carte("Accès rapide"); c.pack_start(v, False, False, 0)
        gr = Gtk.Box(homogeneous=True, spacing=8); v.pack_start(gr, False, False, 0)
        for ic, t_, st, f, prem, tip in (("➕", "Nouvelle note", "page vide", lambda: self.ouvrir(), True, None),
                                         ("📝", "Mes notes", f"{len(L)} notes", lambda: self.ouvrir(), False, None),
                                         ("📥", "Boîte", f"{nb} lignes", lambda: self.ouvrir("boite"), False, None),
                                         ("⚡", "Note rapide", "plusieurs lignes", lambda: self.ouvrir("rapide"), False, "Plusieurs lignes · Ctrl+Entrée = aussi dans Super Productivity")):
            b = self.cls(Gtk.Button(), "tuile", *(("prem",) if prem else ())); bx = Gtk.Box(spacing=10); b.add(bx)
            bx.pack_start(self.lbl(ic, "tuile-ic"), False, False, 0)
            tt = Gtk.Box(orientation=V); tt.set_valign(Gtk.Align.CENTER); bx.pack_start(tt, True, True, 0)
            tt.pack_start(self.lbl(t_, "tuile-t"), False, False, 0); tt.pack_start(self.lbl(st, "doux"), False, False, 0)
            if tip: b.set_tooltip_text(tip)
            b.connect("clicked", lambda _b, f=f: f()); gr.pack_start(b, True, True, 0)

        # dernières notes | agenda + reprise
        duo = Gtk.Box(spacing=12); c.pack_start(duo, False, False, 0)
        v = self.carte("🕘 Dernières notes", "clic = ouvrir"); duo.pack_start(v, True, True, 0)
        for i, f in enumerate(L[:5]):
            b = self.cls(Gtk.Button(), "ligne", *(("prem",) if i == 0 else ())); bx = Gtk.Box(spacing=10); b.add(bx)
            bx.pack_start(self.lbl("📥" if os.path.basename(f).startswith("Boite") else "📄", "ligne-ic"), False, False, 0)
            tl = self.lbl(titre(f).removeprefix("📥").strip(), "ligne-t"); tl.set_ellipsize(Pango.EllipsizeMode.END); bx.pack_start(tl, True, True, 0)
            bx.pack_end(self.lbl(time.strftime("%d/%m", time.localtime(os.path.getmtime(f))), "mono"), False, False, 0)
            b.connect("clicked", lambda _b, f=f: self.ouvrir(f)); v.pack_start(b, False, False, 0)
        if not L: v.pack_start(self.lbl("Aucune note : écris la première avec ➕.", "doux"), False, False, 0)
        v = self.carte("📅 Agenda et journée"); duo.pack_start(v, True, True, 0); v.set_size_request(300, -1)
        for t_, f in (("📅  Agenda du mois", lambda: lancer(os.path.join(HERE, "AgendaMeteo.sh"), "agenda")),
                      ("☀️  Ma journée", lambda: lancer("python3", os.path.join(HERE, "Resume.py")))):
            b = self.cls(Gtk.Button(), "ligne"); bx = Gtk.Box(); b.add(bx)
            bx.pack_start(self.lbl(t_, "ligne-t"), True, True, 0); bx.pack_end(self.lbl("›", "doux"), False, False, 0)
            b.connect("clicked", lambda _b, f=f: f()); v.pack_start(b, False, False, 0)
        tt = self.titre_carte("⏱️ Rouvrir la dernière note"); tt.set_margin_top(6); v.pack_start(tt, False, False, 0)
        v.pack_start(self.chips([(0, "jamais"), (10, "10 min"), (30, "30 min"), (-1, "toujours")], self.mn, self.regler_duree), False, False, 0)

        self.statut = self.lbl(f"STATUS: {len(L)} NOTES · DERNIÈRE MODIFIÉE LE {der} · ~/NOTES" if L else "STATUS: AUCUNE NOTE POUR L'INSTANT", "statut")
        c.pack_start(self.statut, False, False, 0)
        self.show_all(); self.rapide.grab_focus()

    # ── petits outils (style verre) ──
    @staticmethod
    def cls(w, *c):
        for k in c: w.get_style_context().add_class(k)
        return w

    def lbl(self, t, *c, x=0):
        l = Gtk.Label(label=t, xalign=x); return self.cls(l, *c)

    def bouton(self, t, rappel, *c):
        b = self.cls(Gtk.Button(label=t), *c); b.connect("clicked", lambda *_: rappel()); return b

    def nav(self, txt, n, f, on):
        b = self.cls(Gtk.Button(), "nav", *(("on",) if on else ())); bx = Gtk.Box(); b.add(bx)
        bx.pack_start(self.lbl(txt), True, True, 0)
        if n is not None: bx.pack_end(self.lbl(str(n), "compte"), False, False, 0)
        if f: b.connect("clicked", lambda *_: f())
        return b

    def titre_carte(self, t, aide=""):
        h = Gtk.Box(spacing=8); h.pack_start(self.cls(Gtk.Box(), "barre-titre"), False, False, 0)
        h.pack_start(self.lbl(t, "titre-carte"), True, True, 0)
        if aide: h.pack_end(self.lbl(aide, "doux"), False, False, 0)
        return h

    def carte(self, t, aide=""):
        v = self.cls(Gtk.Box(orientation=V, spacing=10), "verre"); v.pack_start(self.titre_carte(t, aide), False, False, 0); return v

    def chips(self, options, actif, rappel):
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_column_spacing(6); fb.set_row_spacing(6); fb.set_max_children_per_line(10)
        btns = {}
        def clic(v):
            for k, b in btns.items(): (b.get_style_context().add_class if k == v else b.get_style_context().remove_class)("on")
            rappel(v)
        for val, t in options:
            b = self.cls(Gtk.Button(label=t), "chip", *(("on",) if val == actif else ())); b.connect("clicked", lambda _b, val=val: clic(val)); fb.add(b); btns[val] = b
        return fb

    # ── « / » dans la note rapide : le même menu que dans Notes (24/11) ──
    def touche_rapide(self, e, ev):
        from gi.repository import Gdk
        if ev.keyval != Gdk.KEY_slash or ev.state & Gdk.ModifierType.CONTROL_MASK: return False
        avant = e.get_text()[:e.get_position()]
        if avant.strip() and not avant[-1].isspace(): return False      # « / » au milieu d'un mot (un chemin…) = un vrai /
        self.menu_slash(); return True

    def menu_slash(self):
        from gi.repository import Gdk
        try: from notes_syntaxe import PRIOS
        except Exception: PRIOS = {}
        e = self.rapide
        def fin(txt):                     # ajouté à la fin de la ligne (comme dans Notes)
            def f():
                s = e.get_text().rstrip(); e.set_text((s + " " if s else "") + txt); e.set_position(-1)
            return f
        def debut(txt):
            def f():
                s = e.get_text(); e.set_text(txt + s.lstrip()); e.set_position(-1)
            return f
        def autour(m):
            def f():
                b = e.get_selection_bounds()
                if b:
                    a, z = b; s = e.get_text(); e.set_text(s[:a] + m + s[a:z] + m + s[z:]); e.set_position(z + 2 * len(m))
                else:
                    pos = e.get_position(); e.insert_text(m + m, pos); e.set_position(pos + len(m))
            return f
        items = [("—", "MISE EN FORME"), ("☐    Case à cocher (tâche)", "- [ ] ", debut("- [ ] ")), ("•    Liste", "- ", debut("- ")),
                 ("H2   Titre", "## ", debut("## ")), ("𝐁    Gras", "**mot**", autour("**")), ("𝐼    Italique", "*mot*", autour("*")),
                 ("</>  Code", "`mot`", autour("`")), ("🔴   Mot en rouge", "{rouge: mot}", fin("{rouge: }")),
                 ("—", "SYNTAXE DES TÂCHES (ajouté à la fin)"),
                 ("📅  Échéance", "@demain · @vendredi · @20/10", fin("@demain")), ("🕑  Échéance + heure", "@demain 14h", fin("@demain 14h")),
                 ("🚦  Début", "^lundi", fin("^lundi")), ("📍  Lieu", "@@La_Poste", fin("@@lieu")), ("⏱  Durée prévue", "~30m", fin("~30m")),
                 ("⏰  Rappel avant l'échéance", "rem:1h", fin("rem:1h")), ("⏰  Rappel à une heure", "rem:8:00", fin("rem:8:00")),
                 ("🔁  Répéter", "@chaque lundi", fin("@chaque lundi")), ("🏷  Tag", "#cyber", fin("#tag")),
                 ("—", "PRIORITÉ")] + [(f"{em}  {n}!  {nom}", "", fin(f"{n}!")) for n, (em, nom, *_r) in PRIOS.items()]
        pop = Gtk.Popover(relative_to=e, position=Gtk.PositionType.BOTTOM)
        lb = Gtk.ListBox(); lb.set_activate_on_single_click(True)
        for lab, astuce, *f in items:
            r = Gtk.ListBoxRow(); h = Gtk.Box(spacing=14); h.set_border_width(3)
            if lab == "—":
                h.pack_start(self.lbl(astuce, "meta"), True, True, 0); r.set_selectable(False); r.set_activatable(False); r.action = None
            else:
                h.pack_start(Gtk.Label(label=lab, xalign=0), True, True, 0)
                if astuce: h.pack_end(self.lbl(astuce, "meta"), False, False, 0)
                r.action = f[0]
            r.add(h); lb.add(r)
        def activer(_lb, r):
            if r and r.action: pop.popdown(); r.action(); e.grab_focus()
        lb.connect("row-activated", activer)
        def echap(_p, ev):                # Échap = garder un vrai « / »
            if ev.keyval == Gdk.KEY_Escape:
                pop.popdown(); pos = e.get_position(); e.insert_text("/", pos); e.set_position(pos + 1); e.grab_focus(); return True
            return False
        pop.connect("key-press-event", echap)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.set_max_content_height(420); sw.set_propagate_natural_height(True); sw.set_propagate_natural_width(True)
        sw.add(lb); pop.add(sw); sw.show_all()
        def premier():
            for r in lb.get_children():
                if r.action: lb.select_row(r); r.grab_focus(); break
        pop.connect("show", lambda *_: GLib.idle_add(premier))
        pop.popup()

    @staticmethod
    def nom_duree(m): return {0: "jamais", -1: "toujours"}.get(m, f"{m} min")

    def ouvrir(self, arg=None):
        lancer("python3", NOTES, *([arg] if arg else []))

    def garder(self):
        t = self.rapide.get_text().strip()
        if not t: return
        if not os.path.exists(BOITE): open(BOITE, "w", encoding="utf-8").write("# 📥 Boîte de réception\n")
        ancien = open(BOITE, encoding="utf-8").read(); tete, _, reste = ancien.partition("\n")        # la plus récente EN HAUT (comme Notes.py)
        with open(BOITE, "w", encoding="utf-8") as f:
            f.write(f"{tete}\n\n**{dt.datetime.now():%d/%m %H:%M}**\n{t}\n" + (("\n" + reste.lstrip("\n")) if reste.strip() else ""))
        self.rapide.set_text(""); self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>📥 GARDÉE</span> · {GLib.markup_escape_text(t[:60])}")

    def regler_duree(self, m):
        open(DUREE, "w").write(str(m)); self.l_reprise.set_text(self.nom_duree(m)); self.statut.set_text(f"STATUS: ⏱️ ROUVRIR LA DERNIÈRE NOTE : {self.nom_duree(m).upper()}")

    def cyber(self):
        env = dict(os.environ, MENU_RETOUR=f"python3 {shlex.quote(os.path.abspath(__file__))}")
        subprocess.Popen(["bash", os.path.join(HERE, "CyberHub.sh")], env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    Poste(); Gtk.main()
