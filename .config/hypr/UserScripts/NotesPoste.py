#!/usr/bin/env python3
"""📝 Notes : la fenêtre de Super+O, style « étagère de verre » (verre dépoli, maquette validée le 13/12 :
   https://claude.ai/artifact/15ykECG44Ke674x1aec7jy ; avant : verre arrondi du 24/11, HUD du 18/11).
   · à gauche, un DOCK de carnets : 📥 Boîte, 📝 Toutes, puis tes étiquettes les plus utilisées (#cyber, #a_voir…) · Alt+1…9
   · en haut, la PILULE de note rapide (rangée en haut de 📥 Boîte de réception ; « / » = menu de mise en forme et de syntaxe)
   · au centre, la FEUILLE : la note choisie, qu'on modifie directement (enregistrée toute seule 1 s après la dernière frappe)
   · à droite : aujourd'hui, les notes du carnet (Alt+↑↓), chercher (Ctrl+F), rouvrir la dernière note.
   Les notes restent dans ~/Notes ; le grand éditeur reste Notes.py (Ctrl+Entrée). Re-lancer = fermer."""
import os, sys, re, time, datetime as dt, subprocess, shlex, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("notes-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("notes-sica")
from VerreFenetre import Verre, Gtk, Gdk, Pango, V, H, chiffre, lancer

D = os.path.expanduser("~/Notes"); BOITE = os.path.join(D, "Boite-de-reception.md"); DUREE = os.path.join(D, ".reprise-duree")
NOTES = os.path.join(HERE, "Notes.py")
EMO = {"cyber": "🛡️", "a_voir": "👀", "en-cours": "⏳", "a_faire": "☑️", "cnam": "🎓", "wifi": "📶", "terminal": "🖥️", "shell": "🐚",
       "idee": "💡", "pro": "💼", "thm": "🚩", "python": "🐍", "jeu_terminal": "🎮"}
TAG = re.compile(r"(?<![\w&/])#([a-zA-Zéèàç][\w-]+)")


def notes():
    try: fs = [os.path.join(D, f) for f in os.listdir(D) if f.endswith(".md")]
    except OSError: fs = []
    return sorted(fs, key=os.path.getmtime, reverse=True)


def lire(f):
    try: return open(f, encoding="utf-8", errors="ignore").read()
    except OSError: return ""


def titre(f):
    for l in lire(f).splitlines():
        l = l.strip().lstrip("#").strip()
        if l: return l[:70]
    return os.path.basename(f)[:-3]


def etiquettes(L, n=4):
    c = collections.Counter()
    for f in L: c.update(t.lower() for t in TAG.findall(lire(f)))
    return [t for t, _ in c.most_common(n)]


CSS = """
.dock { padding: 10px 8px; }
textview.nu text { font-size: 14.5px; }
label.heure { font-weight: 800; font-size: 30px; color: white; }
label.badge { font-size: 9.5px; font-weight: 700; background-color: alpha(black, 0.55); border-radius: 6px; padding: 0 4px; color: white; }
button.ligne label { color: #eef1fa; font-size: 12.5px; }
"""


class Poste(Verre):
    def __init__(self):
        super().__init__("Notes", "📝", "Super+O", (1000, 680), CSS)
        self.L = notes(); self.carnet = "toutes"; self.f = None; self.chg = None; self.charge = False; self.q = ""
        try: self.mn = int(open(DUREE).read().strip())
        except Exception: self.mn = 10

        # ── dock des carnets
        dock = self.plaque(V, 6, "dock"); dock.set_valign(Gtk.Align.START); self.corps.pack_start(dock, False, False, 0)
        self.carnets = [("boite", "📥", "Boîte de réception"), ("toutes", "📝", "Toutes mes notes")] + \
                       [("#" + t, EMO.get(t, "🏷️"), "#" + t) for t in etiquettes(self.L)]
        self.b_carnet = {}
        for i, (k, ic, nom) in enumerate(self.carnets, 1):
            b = self.ic(ic, f"{nom}  ·  Alt+{i}", lambda k=k: self.choisir_carnet(k))
            if k == "boite":
                o = Gtk.Overlay(); o.add(b); n = self.nb_boite()
                if n: x = self.lbl(str(n), "badge"); x.set_halign(Gtk.Align.END); x.set_valign(Gtk.Align.END); o.add_overlay(x); o.set_overlay_pass_through(x, True)
                dock.pack_start(o, False, False, 0)
            else: dock.pack_start(b, False, False, 0)
            self.b_carnet[k] = b
        dock.pack_start(Gtk.Separator(), False, False, 4)
        for ic, tip, f in (("📅", "Agenda du mois", lambda: lancer(os.path.join(HERE, "AgendaMeteo.sh"), "agenda")),
                           ("☀️", "Ma journée · Ctrl+J", lambda: lancer("python3", os.path.join(HERE, "Resume.py"))),
                           ("🎯", "Menu Cyber · Ctrl+K", self.cyber), ("＋", "Nouvelle note · Ctrl+N", lambda: self.ouvrir())):
            dock.pack_start(self.ic(ic, tip, f), False, False, 0)

        # ── centre : pilule + feuille
        mil = Gtk.Box(orientation=V, spacing=14); self.corps.pack_start(mil, True, True, 0)
        pil = self.plaque(H, 10, "pilule"); mil.pack_start(pil, False, False, 0)
        pil.pack_start(self.lbl("⚡", "grand"), False, False, 0)
        self.rapide = self.cls(Gtk.Entry(), "nu"); self.rapide.set_placeholder_text("Note rapide → 📥 Boîte…   / = menu (@demain 14h, ~30m, #tag, 2!)")
        self.rapide.connect("activate", lambda *_: self.garder()); self.rapide.connect("key-press-event", self.touche_rapide)
        pil.pack_start(self.rapide, True, True, 0); pil.pack_end(self.kbd("Entrée"), False, False, 0)
        fe = self.plaque(V, 4); fe.set_border_width(0); mil.pack_start(fe, True, True, 0); fe.set_margin_bottom(2)
        self.f_titre = self.lbl("", "titre"); self.f_titre.set_ellipsize(Pango.EllipsizeMode.END); self.f_titre.set_margin_start(10); self.f_titre.set_margin_top(8)
        self.f_meta = self.lbl("", "doux"); self.f_meta.set_margin_start(10)
        fe.pack_start(self.f_titre, False, False, 0); fe.pack_start(self.f_meta, False, False, 0)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); fe.pack_start(sc, True, True, 6)
        self.tv = self.cls(Gtk.TextView(), "nu"); self.tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        for m in ("left", "right"): getattr(self.tv, f"set_{m}_margin")(10)
        self.tv.get_buffer().connect("changed", self.modifie); sc.add(self.tv)

        # ── droite
        dr = Gtk.Box(orientation=V, spacing=12); dr.set_size_request(250, -1); self.corps.pack_start(dr, False, False, 0)
        p = self.plaque(V, 2); dr.pack_start(p, False, False, 0)
        J = ["LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI", "DIMANCHE"]; n_ = dt.datetime.now()
        p.pack_start(self.lbl(f"AUJOURD'HUI · {J[n_.weekday()]} {n_.day}", "t"), False, False, 0)
        self.l_heure = self.lbl(n_.strftime("%H:%M"), "heure"); p.pack_start(self.l_heure, False, False, 0)
        GLib.timeout_add_seconds(20, lambda: (self.l_heure.set_text(time.strftime("%H:%M")), True)[1])
        p = self.plaque(V, 2); dr.pack_start(p, True, True, 0)
        self.l_carnet = self.lbl("", "t"); p.pack_start(self.l_carnet, False, False, 0)
        self.cherche = self.cls(Gtk.Entry(), "nu"); self.cherche.set_placeholder_text("🔍 chercher…  (Ctrl+F)")
        self.cherche.connect("changed", lambda e: (setattr(self, "q", e.get_text().strip().lower()), self.remplir()))
        self.cherche.connect("activate", lambda *_: self.tv.grab_focus()); p.pack_start(self.cherche, False, False, 0)
        sl = Gtk.ScrolledWindow(); sl.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); p.pack_start(sl, True, True, 0)
        self.liste = Gtk.Box(orientation=V, spacing=2); sl.add(self.liste)
        p = self.plaque(V, 6); dr.pack_start(p, False, False, 0)
        p.pack_start(self.lbl("⏱️ ROUVRIR LA DERNIÈRE NOTE", "t"), False, False, 0)
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_max_children_per_line(4); p.pack_start(fb, False, False, 0)
        self.b_duree = {}
        for m, t in ((0, "jamais"), (10, "10 min"), (30, "30 min"), (-1, "toujours")):
            b = self.bouton(t, lambda m=m: self.regler_duree(m)); self.on(b, m == self.mn); fb.add(b); self.b_duree[m] = b

        self.aide([("Alt+1…9", "carnet"), ("Alt+↑↓", "note"), ("Tab", "écrire dans la feuille"), ("Ctrl+Espace", "note rapide"),
                   ("Ctrl+Entrée", "grand éditeur"), ("Ctrl+F", "chercher"), ("Ctrl+N", "nouvelle"), ("Échap", "fermer")])
        self.connect("key-press-event", self.touche)
        self.dire(f"{len(self.L)} notes · ~/Notes")
        self.choisir_carnet("toutes"); self.show_all(); self.rapide.grab_focus()

    def ic(self, t, tip, f):
        b = self.cls(Gtk.Button(label=t), "ic"); b.set_tooltip_text(tip); b.connect("clicked", lambda *_: f()); return b

    def nb_boite(self):
        try: return sum(1 for l in open(BOITE, encoding="utf-8") if l.strip() and not l.startswith("#") and not l.startswith("**"))
        except OSError: return 0

    # ── carnets et liste
    def du_carnet(self):
        if self.carnet == "boite": L = [BOITE] if os.path.exists(BOITE) else []
        elif self.carnet == "toutes": L = self.L
        else: L = [f for f in self.L if self.carnet in (t.lower() for t in ("#" + x for x in TAG.findall(lire(f))))]
        if self.q: L = [f for f in L if self.q in lire(f).lower()]
        return L

    def choisir_carnet(self, k):
        self.carnet = k
        for x, b in self.b_carnet.items(): self.on(b, x == k)
        nom = dict((a, c) for a, _, c in self.carnets).get(k, k)
        self.remplir(); L = self.du_carnet()
        self.l_carnet.set_text(f"{nom.upper()} · {len(L)} NOTE{'S' if len(L) > 1 else ''}")
        self.montrer(L[0] if L else None)

    def remplir(self):
        for c in self.liste.get_children(): c.destroy()
        self.lignes = {}
        L = self.du_carnet()
        for f in L[:40]:
            b = self.cls(Gtk.Button(), "ligne"); bx = Gtk.Box(spacing=8); b.add(bx)
            t = self.lbl(titre(f).removeprefix("📥").strip() or "(vide)"); t.set_ellipsize(Pango.EllipsizeMode.END); bx.pack_start(t, True, True, 0)
            bx.pack_end(self.lbl(time.strftime("%d/%m", time.localtime(os.path.getmtime(f))), "doux"), False, False, 0)
            b.connect("clicked", lambda _b, f=f: self.montrer(f)); self.liste.pack_start(b, False, False, 0); self.lignes[f] = b
        if not L: self.liste.pack_start(self.lbl("Rien ici.", "doux"), False, False, 6)
        self.liste.show_all()
        for f, b in self.lignes.items(): self.on(b, f == self.f)

    def montrer(self, f):
        self.sauver()
        self.f = f; self.charge = True
        self.tv.get_buffer().set_text(lire(f) if f else ""); self.charge = False
        self.tv.set_editable(bool(f))
        self.f_titre.set_text(titre(f) if f else "Aucune note")
        self.f_meta.set_text(f"modifiée le {time.strftime('%d/%m à %H:%M', time.localtime(os.path.getmtime(f)))} · {os.path.basename(f)} · enregistrée toute seule" if f else "Écris ta première note avec ＋ (Ctrl+N).")
        for x, b in getattr(self, "lignes", {}).items(): self.on(b, x == f)

    def bouger(self, d):
        L = self.du_carnet()
        if not L: return
        i = L.index(self.f) if self.f in L else -1
        self.montrer(L[max(0, min(len(L) - 1, i + d))])

    # ── la feuille s'enregistre toute seule
    def modifie(self, *_):
        if self.charge or not self.f: return
        if self.chg: GLib.source_remove(self.chg)
        self.chg = GLib.timeout_add(1000, lambda: (setattr(self, "chg", None), self.sauver())[1]); self.dire("… modification")

    def sauver(self):
        if self.chg: GLib.source_remove(self.chg); self.chg = None
        if not self.f or self.charge: return False
        b = self.tv.get_buffer(); t = b.get_text(b.get_start_iter(), b.get_end_iter(), True)
        if t != lire(self.f):
            open(self.f, "w", encoding="utf-8").write(t); self.dire(f"💾 enregistrée · {titre(self.f)[:40]}", ok=True)
            self.f_titre.set_text(titre(self.f))
        return False

    # ── clavier
    def touche(self, w, e):
        k = Gdk.keyval_name(e.keyval) or ""; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; alt = e.state & Gdk.ModifierType.MOD1_MASK
        if k == "Escape":
            if self.cherche.has_focus() and self.cherche.get_text(): self.cherche.set_text(""); return True
            self.sauver(); self.close(); return True
        if alt and chiffre(e) is not None:
            i = chiffre(e)
            if i < len(self.carnets): self.choisir_carnet(self.carnets[i][0])
            return True
        if alt and k in ("Up", "Down"): self.bouger(-1 if k == "Up" else 1); return True
        if self.rapide.has_focus() and not self.rapide.get_text() and k in ("Up", "Down"): self.bouger(-1 if k == "Up" else 1); return True
        if ctrl and k in ("Return", "KP_Enter"): self.sauver(); self.ouvrir(self.f); return True
        if ctrl and k == "space": self.rapide.grab_focus(); return True
        if ctrl and k in ("f", "F"): self.cherche.grab_focus(); return True
        if ctrl and k in ("n", "N"): self.ouvrir(); return True
        if ctrl and k in ("j", "J"): lancer("python3", os.path.join(HERE, "Resume.py")); return True
        if ctrl and k in ("k", "K"): self.cyber(); return True
        if k == "Tab" and (self.rapide.has_focus() or self.cherche.has_focus()):
            if self.f: self.tv.grab_focus()
            return True
        return False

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
                h.pack_start(self.lbl(astuce, "t"), True, True, 0); r.set_selectable(False); r.set_activatable(False); r.action = None
            else:
                h.pack_start(Gtk.Label(label=lab, xalign=0), True, True, 0)
                if astuce: h.pack_end(self.lbl(astuce, "doux"), False, False, 0)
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
        self.rapide.set_text(""); self.dire(f"📥 gardée · {t[:60]}", ok=True)
        if self.f == BOITE: self.montrer(BOITE)

    def regler_duree(self, m):
        open(DUREE, "w").write(str(m)); self.mn = m
        for x, b in self.b_duree.items(): self.on(b, x == m)
        self.dire(f"⏱️ rouvrir la dernière note : {self.nom_duree(m)}")

    def cyber(self):
        env = dict(os.environ, MENU_RETOUR=f"python3 {shlex.quote(os.path.abspath(__file__))}")
        subprocess.Popen(["bash", os.path.join(HERE, "CyberHub.sh")], env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    Poste(); Gtk.main()
