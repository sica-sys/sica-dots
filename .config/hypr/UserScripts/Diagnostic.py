#!/usr/bin/env python3
"""🔬 Diagnostic : le rapport SicaCheck dans une vraie fenêtre (Super+Z → 🩺 SANTÉ → 🔬 · bouton de la page Santé)
   Les problèmes sont dépliés, les ✓ sont repliés. « 🔧 Réparer » ne fait que chmod +x et mkdir (rien d'autre), après ton accord.
   Diagnostic.py   → ouvre la fenêtre et lance la vérification"""
import os, sys, subprocess, threading, time, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

U = os.path.expanduser("~/.config/hypr/UserScripts"); SC = U + "/SicaCheck.sh"
GLib.set_prgname("diagnostic")
V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
DROITS = ('U=~/.config/hypr/UserScripts; chmod +x $U/*.sh $U/*.py $U/demos/*.sh $U/demos/clips/*.sh $U/agenda/*.py $U/series/*.sh '
          '~/.config/hypr/scripts/*.sh 2>/dev/null; echo ok')

CSS = b"""
window { background-color: rgba(23, 21, 34, 0.90); color: #e8e6f0; }
label { color: #e8e6f0; }
.emoji { font-size: 54px; }
.score { font-size: 42px; font-weight: bold; }
.phrase { font-size: 14px; color: #b9b4d4; }
.muted { color: #9a94b8; font-size: 12px; }
.carte { background-color: alpha(white, 0.05); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
.hero { border-color: alpha(#c678dd, 0.55); }
.rubrique { background-color: alpha(white, 0.04); border-radius: 10px; border: 1px solid alpha(#4f9cf9, 0.18); padding: 2px 6px; margin: 3px 0; }
.rubrique.pb { border-color: alpha(#f5c66d, 0.6); }
.rubrique.pb.rouge { border-color: alpha(#ff6b6b, 0.8); }
.r-titre { font-weight: bold; font-size: 14px; }
.ligne { padding: 4px 8px; border-radius: 8px; }
.ligne.er { background-color: alpha(#ff6b6b, 0.14); }
.ligne.av { background-color: alpha(#f5c66d, 0.10); }
.i-ok { color: #5fd7a0; font-weight: bold; } .i-av { color: #f5c66d; font-weight: bold; } .i-er { color: #ff6b6b; font-weight: bold; }
.cmd { font-family: monospace; font-size: 11px; color: #56d6c0; }
button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 5px 12px; }
button:hover { background-color: alpha(#4f9cf9, 0.2); }
button.accent { background-color: #c678dd; border-color: #c678dd; }
button.accent label { color: #1b1029; font-weight: bold; }
button.petit { padding: 1px 8px; font-size: 11px; }
progressbar trough { min-height: 10px; border-radius: 6px; background-color: alpha(white, 0.08); }
progressbar progress { min-height: 10px; border-radius: 6px; background-color: #c678dd; }
progressbar.moyen progress { background-color: #c678dd; }
progressbar.mal progress { background-color: #ff6b6b; }
expander title { color: #e8e6f0; }
"""

def cls(w, *n):
    for x in n:
        if x: w.get_style_context().add_class(x)
    return w

def L(t, *n, x=0.0, wrap=False, sel=False):
    l = cls(Gtk.Label(label=t, xalign=x), *n); l.set_line_wrap(wrap); l.set_selectable(sel)
    if wrap: l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    return l

def notif(t, m=""): subprocess.Popen(["notify-send", "-a", "Diagnostic", t, m], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def humeur(p):
    if p >= 95: return "😄", "Ta config va très bien"
    if p >= 80: return "🙂", "Ça va, juste quelques détails"
    if p >= 60: return "😐", "Quelques soucis à regarder"
    return "😟", "Ta config a besoin d'un coup de main"


class Diag:
    def __init__(self):
        p = Gtk.CssProvider(); p.load_from_data(__import__("CouleurCava").teinter(CSS))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.win = Gtk.Window(title="Diagnostic"); self.win.set_default_size(900, 720)
        v = self.win.get_screen().get_rgba_visual()
        if v: self.win.set_visual(v)
        self.win.connect("destroy", Gtk.main_quit)
        self.win.connect("key-press-event", lambda w, e: (Gtk.main_quit(), True)[-1] if e.keyval == Gdk.KEY_Escape else False)
        self.racine = Gtk.Box(orientation=V, spacing=10); self.racine.set_border_width(16); self.win.add(self.racine)
        self.fix = []; self.inst = ""; self.encours = False
        self.lancer()
        self.win.show_all()

    def vider(self):
        for c in self.racine.get_children(): self.racine.remove(c)

    def lancer(self, *_):
        if self.encours: return
        self.encours = True; self.vider()
        self.racine.pack_start(L("🔬  Vérification de la config…\nprogrammes · scripts · chemins · Hyprland · services", "phrase", x=0.5, wrap=True), True, True, 60)
        self.racine.show_all()
        def run():
            try: sortie = subprocess.run(["bash", SC, "json"], capture_output=True, text=True, timeout=180).stdout
            except Exception as ex: sortie = f"er\tDiagnostic\tImpossible de lancer SicaCheck : {ex}\t"
            GLib.idle_add(self.montrer, sortie)
        threading.Thread(target=run, daemon=True).start()

    def montrer(self, sortie):
        self.encours = False; self.vider()
        rub = {}; ordre = []; self.fix = []; self.inst = ""; n = {"ok": 0, "av": 0, "er": 0}
        for ligne in sortie.splitlines():
            t = (ligne.split("\t", 3) + ["", "", ""])[:4]; typ, cat, msg, hint = t
            if typ == "fix": self.fix.append(msg); continue
            if typ == "inst": self.inst = msg; continue
            if typ not in n: continue
            n[typ] += 1
            if cat not in rub: rub[cat] = []; ordre.append(cat)
            rub[cat].append((typ, msg, hint))
        tot = max(sum(n.values()), 1); pc = round(n["ok"] * 100 / tot)
        # ── en-tête ──
        em, ph = humeur(pc)
        hero = Gtk.Box(spacing=16); hero.set_border_width(14); e = cls(Gtk.EventBox(), "carte", "hero"); e.add(hero)
        hero.pack_start(L(em, "emoji"), False, False, 0)
        g = Gtk.Box(orientation=V, spacing=4)
        g.pack_start(L(f"{pc} %", "score"), False, False, 0)
        g.pack_start(L(f"{ph}  ·  ✓ {n['ok']}   ! {n['av']}   ✗ {n['er']}   ·  {time.strftime('%d/%m %H:%M')}", "phrase"), False, False, 0)
        bar = Gtk.ProgressBar(); bar.set_fraction(pc / 100); cls(bar, "mal" if pc < 60 else "moyen" if pc < 95 else "")
        g.pack_start(bar, False, False, 4); hero.pack_start(g, True, True, 0)
        self.racine.pack_start(e, False, False, 0)
        # ── rubriques ──
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.set_vexpand(True)
        liste = Gtk.Box(orientation=V, spacing=2); liste.set_border_width(2); sc.add(liste)
        for cat in ordre:
            items = rub[cat]; ko = [x for x in items if x[0] != "ok"]; bons = [x for x in items if x[0] == "ok"]
            nbe = sum(1 for x in items if x[0] == "er"); nba = sum(1 for x in items if x[0] == "av")
            bloc = Gtk.Box(orientation=V, spacing=2); cls(bloc, "rubrique", "pb" if ko else "", "rouge" if nbe else "")
            resume = f"✓ {len(bons)}" + (f"   ! {nba}" if nba else "") + (f"   ✗ {nbe}" if nbe else "")
            ex = Gtk.Expander(); ex.set_expanded(bool(ko))
            ent = Gtk.Box(spacing=10); ent.pack_start(L(cat, "r-titre"), False, False, 0); ent.pack_start(L(resume, "muted"), False, False, 0); ex.set_label_widget(ent)
            inner = Gtk.Box(orientation=V, spacing=2)
            for typ, msg, hint in ko + bons: inner.pack_start(self.ligne(typ, msg, hint), False, False, 0)
            ex.add(inner); bloc.pack_start(ex, False, False, 2); liste.pack_start(bloc, False, False, 0)
        self.racine.pack_start(sc, True, True, 0)
        # ── barre du bas ──
        bas = Gtk.Box(spacing=6)
        if self.fix:
            b = cls(Gtk.Button(label=f"🔧  Tout réparer ({len(self.fix)})"), "accent"); b.connect("clicked", self.reparer)
            b.set_tooltip_text("chmod +x et mkdir seulement · tu confirmes avant"); bas.pack_start(b, False, False, 0)
        d = Gtk.Button(label="🔐  Réparer les droits"); d.connect("clicked", self.droits)
        d.set_tooltip_text("Remet le droit d'exécution sur tous tes scripts (à faire après l'envoi de nouveaux scripts)"); bas.pack_start(d, False, False, 0)
        if self.inst:
            i = Gtk.Button(label="📋  Copier la commande d'installation"); i.connect("clicked", self.copier_inst)
            i.set_tooltip_text(self.inst); bas.pack_start(i, False, False, 0)
        r = Gtk.Button(label="↻  Relancer"); r.connect("clicked", self.lancer); bas.pack_start(r, False, False, 0)
        t = Gtk.Button(label="🖥️  Version terminal"); t.connect("clicked", lambda *_: subprocess.Popen(["bash", SC], start_new_session=True))
        bas.pack_start(t, False, False, 0)
        fe = Gtk.Button(label="Fermer"); fe.connect("clicked", lambda *_: Gtk.main_quit()); bas.pack_end(fe, False, False, 0)
        ai = Gtk.Button(label="❓"); ai.set_tooltip_text("Comment ça marche ?"); ai.set_no_show_all(True)   # 01/12 : ❓ caché
        ai.connect("clicked", lambda *_: subprocess.Popen([sys.executable, U + "/Guide.py", "sante"], start_new_session=True)); bas.pack_end(ai, False, False, 0)
        self.racine.pack_end(bas, False, False, 0)
        self.racine.show_all()
        return False

    def ligne(self, typ, msg, hint):
        b = Gtk.Box(spacing=8); cls(b, "ligne", typ if typ != "ok" else "")
        b.pack_start(L({"ok": "✓", "av": "!", "er": "✗"}[typ], "i-" + typ), False, False, 0)
        col = Gtk.Box(orientation=V, spacing=1)
        col.pack_start(L(msg, wrap=True, sel=True), False, False, 0)
        if hint: col.pack_start(L("→ " + hint, "cmd", wrap=True, sel=True), False, False, 0)
        b.pack_start(col, True, True, 0)
        if hint and hint.startswith("sudo "):
            c = cls(Gtk.Button(label="📋"), "petit"); c.set_tooltip_text("Copier cette commande")
            c.connect("clicked", lambda *_: (subprocess.run(["wl-copy"], input=hint, text=True), notif("📋 Commande copiée", "Colle-la dans un terminal")))
            b.pack_end(c, False, False, 0)
        return b

    def confirmer(self, titre, texte):
        d = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO, text=titre)
        d.format_secondary_text(texte); r = d.run(); d.destroy(); return r == Gtk.ResponseType.YES

    def reparer(self, *_):
        ap = "\n".join("• " + c[:90] for c in self.fix[:10]) + (f"\n… et {len(self.fix) - 10} autres" if len(self.fix) > 10 else "")
        if not self.confirmer(f"Réparer {len(self.fix)} point(s) ?", "Seulement chmod +x (droit d'exécution) et mkdir (dossier manquant) :\n\n" + ap): return
        for c in self.fix: subprocess.run(["bash", "-c", c], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        notif("🔧 Réparé", f"{len(self.fix)} correction(s)"); self.lancer()

    def droits(self, *_):
        subprocess.run(["bash", "-c", DROITS], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        notif("🔐 Droits réparés", "Tous les scripts sont de nouveau exécutables"); self.lancer()

    def copier_inst(self, *_):
        subprocess.run(["wl-copy"], input=self.inst, text=True); notif("📋 Commande copiée", "Colle-la dans un terminal (elle demande ton mot de passe)")


if __name__ == "__main__":
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Diagnostic.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != os.getpid():
            try: os.kill(int(pid), 15)
            except OSError: pass
    Diag(); Gtk.main()
