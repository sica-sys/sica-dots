#!/usr/bin/env python3
"""📖 Guide : tout ce qu'on peut faire, expliqué (Super+H → 1re ligne · Super+Z → ❓ Aide · « ❓ Comment ça marche ? » des menus)
   Guide.py            → la 1re page (🚀 Démarrer)
   Guide.py PAGE       → une page précise (ex. Guide.py notes · Guide.py flou · Guide.py depannage)
Les pages sont des fichiers Markdown dans UserScripts/guide/ (tu peux les modifier) :
   1re ligne « # Titre » · ## sous-titres · - listes · **gras** · `code`
   <!-- ouvrir: Libellé | commande --> = un bouton ▶ qui lance l'outil"""
import os, re, sys, glob, subprocess, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guide")
GLib.set_prgname("guide")
V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
ALIAS = {"demarrer": "01", "barre": "02", "menus": "03", "superz": "03", "notes": "04", "agenda": "05", "resume": "05",
         "calcul": "06", "carnet": "06", "ia": "07", "cyber": "08", "bulle": "08", "coffre": "08", "video": "09", "flou": "09",
         "demos": "09", "presentation": "09", "perso": "10", "personnalisation": "10", "couleur": "10", "musique": "11",
         "jaime": "11", "sante": "12", "sauvegardes": "12", "outils": "13", "pomodoro": "13", "recherche": "13", "depannage": "99", "syntaxe": "04b", "dessiner": "04c", "dessin": "04c", "formes": "04c", "clishe": "15", "terminal": "15", "cfait": "04b", "echeance": "04b", "rappel": "04b",
         "fonds": "10a", "carrousel": "10a", "fenetres": "10b", "animations": "10b", "opacite": "10b", "cava": "10c", "platine": "10c", "bordure": "10c", "waybar": "10d", "rofi": "10d", "kitty": "10e", "fastfetch": "10e", "neovim": "10f", "nvim": "10f",
         "espaces": "16", "especes": "16", "tiroirs": "16", "scratchpad": "16", "droits": "00", "chmod": "00", "badapple": "14", "ascii": "14",
         "series": "18", "majkool": "19", "maj": "19", "kool": "19"}

CSS = b"""
window { background-color: rgba(23, 21, 34, 0.92); color: #e8e6f0; }
label { color: #e8e6f0; }
.cote { background-color: alpha(white, 0.03); border-right: 1px solid alpha(#4f9cf9, 0.2); }
.titre-app { font-weight: bold; font-size: 16px; }
list, row { background-color: transparent; }
row { border-radius: 8px; padding: 7px 10px; margin: 1px 4px; }
row:selected { background-color: alpha(#c678dd, 0.28); }
row:hover { background-color: alpha(white, 0.06); }
textview, textview text { background-color: transparent; color: #e8e6f0; font-size: 14px; }
entry { background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45); border-radius: 8px; padding: 5px 8px; }
button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
button:hover { background-color: alpha(#c678dd, 0.25); }
.muted { color: #9a94b8; font-size: 11px; }
"""


def pages():
    r = []
    for f in sorted(glob.glob(os.path.join(D, "*.md"))):
        t = open(f, encoding="utf-8").read()
        titre = next((l[2:].strip() for l in t.splitlines() if l.startswith("# ")), os.path.basename(f))
        r.append((f, titre, t))
    return r


def cle(f): return os.path.basename(f).split("-")[0]            # « 10 », « 10a »…
def est_sous(f): return bool(re.match(r"^\d+[a-z]$", cle(f)))     # 10a = sous-page de 10


class Guide:
    def __init__(self, debut):
        p = Gtk.CssProvider(); p.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.win = Gtk.Window(title="Guide"); self.win.set_default_size(1000, 680)
        v = self.win.get_screen().get_rgba_visual()
        if v: self.win.set_visual(v)
        self.win.connect("destroy", Gtk.main_quit)
        self.win.connect("key-press-event", self.touches)
        self.P = pages(); self.charge = False; self.ouvert = set()
        corps = Gtk.Box()
        cote = Gtk.Box(orientation=V, spacing=8); cote.set_border_width(12); cote.set_size_request(300, -1)
        cote.pack_start(self.c(Gtk.Label(label="📖  Guide", xalign=0), "titre-app"), False, False, 0)
        self.cherche = Gtk.SearchEntry(placeholder_text="Chercher (ex. flou, chmod, tags)…")
        self.cherche.connect("search-changed", lambda *_: self.remplir()); cote.pack_start(self.cherche, False, False, 0)
        self.liste = Gtk.ListBox(); self.liste.connect("row-selected", self.choisie)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(self.liste)
        cote.pack_start(sc, True, True, 0)
        cote.pack_start(self.c(Gtk.Label(label="Échap = fermer · ↑↓ = changer de page", xalign=0), "muted"), False, False, 0)
        ec = self.c(Gtk.EventBox(), "cote"); ec.add(cote); corps.pack_start(ec, False, False, 0)
        droite = Gtk.Box(orientation=V, spacing=10); droite.set_border_width(18)
        self.vue = Gtk.TextView(); self.vue.set_editable(False); self.vue.set_cursor_visible(False)
        self.vue.set_wrap_mode(Gtk.WrapMode.WORD_CHAR); self.vue.set_left_margin(6); self.vue.set_right_margin(6); self.vue.set_pixels_below_lines(4)
        b = self.buf = self.vue.get_buffer()
        b.create_tag("h1", scale=1.6, weight=800, foreground="#c678dd", pixels_below_lines=8)
        b.create_tag("h2", scale=1.2, weight=700, foreground="#4f9cf9", pixels_above_lines=10)
        b.create_tag("gras", weight=800)
        b.create_tag("code", family="monospace", foreground="#56d6c0", background="#2a2640")
        b.create_tag("puce", foreground="#c678dd", weight=800)
        b.create_tag("trouve", background="#5a4a20")
        sv = Gtk.ScrolledWindow(); sv.add(self.vue); sv.set_vexpand(True)
        droite.pack_start(sv, True, True, 0)
        self.boutons = Gtk.Box(spacing=6); droite.pack_start(self.boutons, False, False, 0)
        corps.pack_start(droite, True, True, 0)
        self.win.add(corps); self.win.show_all()
        self.remplir(debut)

    @staticmethod
    def c(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w

    def remplir(self, choisir=None):
        q = self.cherche.get_text().strip().lower()
        self.charge = True
        for r in self.liste.get_children(): self.liste.remove(r)
        if choisir:                                      # la page demandée ouvre son groupe
            for f, _, _t in self.P:
                if os.path.basename(f).startswith(choisir) and est_sous(f): self.ouvert.add(cle(f)[:-1]); break
        a_des_sous = {cle(f)[:-1] for f, _, _t in self.P if est_sous(f)}
        premier = None
        for f, titre, t in self.P:
            if q and q not in t.lower(): continue
            sous = est_sous(f)
            if sous and not q and cle(f)[:-1] not in self.ouvert: continue
            lab = ("      ↳  " + titre) if sous else (("▾  " if cle(f) in self.ouvert else "▸  ") + titre if cle(f) in a_des_sous and not q else titre)
            r = Gtk.ListBoxRow(); l = Gtk.Label(label=lab, xalign=0); l.set_ellipsize(Pango.EllipsizeMode.END); r.add(l); r.f = f
            self.liste.add(r)
            if premier is None: premier = r
            if choisir and os.path.basename(f).startswith(choisir): premier = r; choisir = "x"
        self.liste.show_all(); self.charge = False
        if premier: self.liste.select_row(premier)

    def choisie(self, _l, r):
        if r is None or self.charge: return
        t = next(x for f, _, x in self.P if f == r.f); self.afficher(t)
        k = cle(r.f)                                      # clic sur une page qui a des sous-pages : on déplie son groupe
        if not est_sous(r.f) and k not in self.ouvert and any(est_sous(f) and cle(f)[:-1] == k for f, _, _t in self.P) and not self.cherche.get_text().strip():
            self.ouvert.add(k); GLib.idle_add(lambda: (self.remplir(os.path.basename(r.f)), False)[-1])

    def lancer(self, cmd):
        """▶ bouton : lance l'outil, même si le script a perdu son droit d'exécution ; une erreur s'affiche au lieu de se perdre"""
        parts = cmd.split(" ", 1); prem = os.path.expanduser(parts[0])
        if os.path.isfile(prem) and not os.access(prem, os.X_OK):
            cmd = ("bash " if prem.endswith(".sh") else "") + cmd
        log = os.path.expanduser("~/.cache/guide-bouton.log")
        script = ('( %s ) 2>>"%s"; rc=$?; { [ $rc -eq 126 ] || [ $rc -eq 127 ]; } && notify-send "⚠️ Le bouton n\'a pas marché" '
                  '"Code $rc — détail dans ~/.cache/guide-bouton.log"' % (cmd, log))
        try:
            os.makedirs(os.path.dirname(log), exist_ok=True)
            subprocess.Popen(["bash", "-c", script], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as ex:
            subprocess.Popen(["notify-send", "⚠️ Bouton du guide", str(ex)])

    def afficher(self, t):
        b = self.buf; b.set_text("")
        for c in self.boutons.get_children(): self.boutons.remove(c)
        for lab, cmd in re.findall(r"<!--\s*ouvrir:\s*(.+?)\s*\|\s*(.+?)\s*-->", t):
            bt = Gtk.Button(label="▶  " + lab); bt.set_tooltip_text(cmd)
            bt.connect("clicked", lambda _b, cmd=cmd: self.lancer(cmd))
            self.boutons.pack_start(bt, False, False, 0)
        self.boutons.show_all()
        for l in t.splitlines():
            if l.strip().startswith("<!--"): continue
            fin = b.get_end_iter()
            if l.startswith("# "): b.insert_with_tags_by_name(fin, l[2:] + "\n", "h1"); continue
            if l.startswith("## "): b.insert_with_tags_by_name(fin, l[3:] + "\n", "h2"); continue
            m = re.match(r"(\s*)- (.*)", l)
            if m:
                b.insert(b.get_end_iter(), m.group(1) * 2); b.insert_with_tags_by_name(b.get_end_iter(), "•  ", "puce"); l = m.group(2)
            for i, bout in enumerate(re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", l)):
                if bout.startswith("**") and bout.endswith("**"): b.insert_with_tags_by_name(b.get_end_iter(), bout[2:-2], "gras")
                elif bout.startswith("`") and bout.endswith("`"): b.insert_with_tags_by_name(b.get_end_iter(), bout[1:-1], "code")
                else: b.insert(b.get_end_iter(), bout)
            b.insert(b.get_end_iter(), "\n")
        q = self.cherche.get_text().strip()
        if q:                                            # le mot cherché surligné
            it = b.get_start_iter()
            while True:
                r = it.forward_search(q, Gtk.TextSearchFlags.CASE_INSENSITIVE, None)
                if not r: break
                b.apply_tag_by_name("trouve", r[0], r[1]); it = r[1]
        self.vue.scroll_to_iter(b.get_start_iter(), 0, False, 0, 0)

    def touches(self, _w, e):
        if e.keyval == Gdk.KEY_Escape: Gtk.main_quit(); return True
        if e.keyval in (Gdk.KEY_Down, Gdk.KEY_Up) and not self.cherche.has_focus():
            rows = self.liste.get_children(); r = self.liste.get_selected_row()
            if rows and r:
                i = rows.index(r) + (1 if e.keyval == Gdk.KEY_Down else -1)
                if 0 <= i < len(rows): self.liste.select_row(rows[i])
            return True
        return False


if __name__ == "__main__":
    a = (sys.argv[1] if len(sys.argv) > 1 else "").lower()
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Guide.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != os.getpid():
            try: os.kill(int(pid), 15)
            except OSError: pass
    Guide(ALIAS.get(a, a) or "01"); Gtk.main()
