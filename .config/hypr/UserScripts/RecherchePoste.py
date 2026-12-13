#!/usr/bin/env python3
"""🔎 Recherche web : la fenêtre de Super+S — style « aiguillage » (maquette validée le 12/12 : https://claude.ai/artifact/4ShktzhJatGVAZHdwktw8U).
   Une ligne géante · le site choisi s'allume dans le rail et l'adresse exacte s'affiche avant Entrée · Tab / Alt+1…9 = site
   (touches du haut, marche en AZERTY sans Maj) · Ctrl+Entrée = fenêtre privée · Ctrl+↑ ↓ = dernières recherches
   · Ctrl+N = ajouter un site perso · Ctrl+Suppr = retirer le site perso choisi · Échap = fermer.
   Tape puis Entrée = DuckDuckGo · un mot court devant = un autre site (« yt chat qui danse », « w Linux ») · les !bangs marchent
   · clic sur une tuile = chercher sur ce site (ou ouvrir le site si rien n'est tapé) · sites perso ajoutés / retirés dans la fenêtre.
   Sites perso : UserScripts/recherche-sites.conf (emoji|nom|mot|adresse, {} = la recherche) — le même fichier qu'avant. Re-lancer = fermer."""
import os, sys, re, subprocess, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("recherche-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("recherche-sica")
from HudFenetre import Hud, Gtk, Pango, V, lancer

PERSO = os.path.join(HERE, "recherche-sites.conf")
BASE = [("🦆", "DuckDuckGo", "ddg", "https://duckduckgo.com/?q={}"), ("📚", "Wikipédia", "w", "https://fr.wikipedia.org/w/index.php?search={}"),
        ("▶️", "YouTube", "yt", "https://www.youtube.com/results?search_query={}"), ("🐙", "GitHub", "gh", "https://github.com/search?q={}"),
        ("🗺️", "Carte", "map", "https://www.openstreetmap.org/search?query={}"), ("🌐", "Traduction", "tr", "https://www.deepl.com/translator#auto/fr/{}"),
        ("🔍", "Google", "g", "https://www.google.com/search?q={}")]
EMOJIS = ["⭐", "🛡️", "🛒", "🎮", "📰", "🎵", "🎬", "📦", "💼", "🧠", "🏠", "💬"]


def perso():
    try: return [tuple(l.rstrip("\n").split("|", 3)) for l in open(PERSO, encoding="utf-8") if l.count("|") >= 3]
    except OSError: return []


HIST = os.path.expanduser("~/.local/share/recherche/historique.json")
AZERTY = ("ampersand", "eacute", "quotedbl", "apostrophe", "parenleft", "minus", "egrave", "underscore", "ccedilla")


def chiffre(e):
    """touche du haut 1…9 → 0…8, que le clavier soit en AZERTY (& é " …) ou pas ; sinon None"""
    from gi.repository import Gdk
    nom = Gdk.keyval_name(e.keyval) or ""
    if nom in AZERTY: return AZERTY.index(nom)
    if len(nom) == 1 and nom in "123456789": return int(nom) - 1
    if 10 <= e.hardware_keycode <= 18: return e.hardware_keycode - 10
    return None


def ouvrir(u, prive=False):
    """prive=True : JAMAIS en fenêtre normale (13/12, revue de sécurité) — Firefox ou Zen en navigation privée, sinon on refuse"""
    if not prive: lancer("xdg-open", u); return
    import shutil
    if shutil.which("firefox"): lancer("firefox", "--private-window", u)
    elif shutil.which("flatpak") and subprocess.run(["flatpak", "info", "app.zen_browser.zen"], capture_output=True).returncode == 0:
        lancer("flatpak", "run", "app.zen_browser.zen", "--private-window", u)
    else: lancer("notify-send", "-a", "Recherche", "🕶️ Pas de navigateur privé", "Aucun Firefox ni Zen trouvé : recherche privée annulée.")


def lire_hist():
    import json
    try: return json.load(open(HIST))
    except Exception: return []


def noter_hist(site, q):
    import json
    h = [x for x in lire_hist() if x != [site, q]][:29]; h.insert(0, [site, q])
    os.makedirs(os.path.dirname(HIST), exist_ok=True); json.dump(h, open(HIST, "w"), ensure_ascii=False)


class Poste(Hud):
    def __init__(self):
        super().__init__("Recherche", "WEB", "検索", aide="outils", taille=(940, 600))
        for w in (self.geant, self.kanji): w.set_no_show_all(True); w.hide()
        self.defile.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER); self.centre.set_margin_end(0); self.centre.set_border_width(0); self.centre.set_spacing(0)
        self.force = None; self.i_hist = -1; A = self.ACC
        from gi.repository import Gdk
        p = Gtk.CssProvider(); p.load_from_data(f"""
.ai-zone {{ padding: 40px 50px 12px 50px; }}
.ai-ligne {{ border-bottom: 2px solid {A}; padding-bottom: 6px; }}
label.ai-inv {{ color: {A}; font-size: 22px; font-weight: bold; }}
entry.ai-q {{ background: transparent; border: none; box-shadow: none; color: #ffffff; font-family: "JetBrainsMono Nerd Font"; font-size: 24px; font-weight: 600; }}
label.ai-badge {{ background-color: {A}; color: #05070c; font-weight: 800; border-radius: 999px; padding: 2px 12px; font-size: 14px; }}
label.ai-dest {{ font-family: "JetBrainsMono Nerd Font"; font-size: 12px; color: #6f7896; }}
button.ai-s {{ border-radius: 12px; padding: 8px 4px; background: none; border: 1px solid alpha(#ffffff,0.08); box-shadow: none; min-width: 92px; }}
button.ai-s.on {{ border-color: {A}; background-color: alpha({A},0.13); box-shadow: 0 4px 14px alpha({A},0.25); }}
label.ai-e {{ font-size: 22px; }} label.ai-n {{ font-size: 11.5px; color: #ffffff; }} label.ai-m {{ font-size: 10.5px; color: #6f7896; font-family: "JetBrainsMono Nerd Font"; }}
.ai-bas {{ border-top: 1px solid alpha(#ffffff,0.06); }}
label.ai-t {{ font-family: "JetBrainsMono Nerd Font"; font-size: 11px; color: {A}; letter-spacing: 1px; }}
button.ai-h {{ border-radius: 6px; padding: 1px 8px; background: none; border: none; box-shadow: none; }}
button.ai-h label {{ font-size: 12.5px; color: #d6dcf0; }} button.ai-h.on {{ background-color: alpha({A},0.16); }}
entry.ai-champ {{ background-color: alpha(#000000,0.3); border: 1px solid alpha(#ffffff,0.1); border-radius: 8px; color: #ffffff; padding: 4px 8px; }}
.ai-pied {{ font-family: "JetBrainsMono Nerd Font"; font-size: 11px; color: #6f7896; border-top: 1px solid alpha(#ffffff,0.06); padding: 6px 14px; }}
""".encode()); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        # ligne géante
        z = self.cls(Gtk.Box(orientation=V, spacing=8), "ai-zone"); self.centre.pack_start(z, False, False, 0)
        li = self.cls(Gtk.Box(spacing=12), "ai-ligne"); z.pack_start(li, False, False, 0)
        li.pack_start(self.lbl("❯", "ai-inv"), False, False, 0)
        self.badge = self.lbl("", "ai-badge"); self.badge.set_valign(Gtk.Align.CENTER); self.badge.set_no_show_all(True); li.pack_start(self.badge, False, False, 0)
        self.q = self.cls(Gtk.Entry(), "ai-q"); self.q.set_placeholder_text("cherche quelque chose…"); li.pack_start(self.q, True, True, 0)
        self.q.connect("changed", lambda *_: self.indiquer()); self.q.connect("activate", lambda *_: self.chercher())
        self.dest = self.lbl("", "ai-dest"); self.dest.set_ellipsize(Pango.EllipsizeMode.END); z.pack_start(self.dest, False, False, 0)
        # rail des sites
        self.rail = Gtk.FlowBox(); self.rail.set_selection_mode(Gtk.SelectionMode.NONE); self.rail.set_max_children_per_line(12)
        self.rail.set_column_spacing(8); self.rail.set_row_spacing(8); self.rail.set_min_children_per_line(5); self.rail.set_homogeneous(True); self.rail.set_margin_bottom(18)
        self.rail.set_margin_start(20); self.rail.set_margin_end(20); self.centre.pack_start(self.rail, False, False, 0)
        # bas : dernières recherches | sites perso
        bas = self.cls(Gtk.Box(homogeneous=True), "ai-bas"); self.centre.pack_start(bas, True, True, 0)
        self.hb = Gtk.Box(orientation=V, spacing=2); self.hb.set_border_width(12); bas.pack_start(self.hb, True, True, 0)
        self.pb = Gtk.Box(orientation=V, spacing=4); self.pb.set_border_width(12); bas.pack_start(self.pb, True, True, 0)
        self.centre.pack_start(self.lbl("un mot court devant = un site · Tab / Maj+Tab = site · Alt+1…9 = site · Entrée = chercher · Ctrl+Entrée = fenêtre privée · "
                                        "Ctrl+↑ ↓ = dernières recherches · Ctrl+N = ajouter un site · Échap = fermer", "ai-pied", wrap=True), False, False, 0)
        self.connect("key-press-event", self.touche)
        self.statut.set_text(f"STATUS: PRÊT · {len(self.sites())} sites · Échap = fermer")
        self.remplir(); self.remplir_bas(); self.indiquer(); self.show_all(); self.q.grab_focus()

    def sites(self): return BASE + perso()

    # ── quel site ? ──
    def choix(self):
        """(index du site, texte à chercher, préfixe tapé ?)"""
        q = self.q.get_text(); S = self.sites(); mot = q.split(" ", 1)[0]
        if " " in q:
            for i, s in enumerate(S):
                if s[2] == mot and "{}" in s[3]: return i, q.split(" ", 1)[1].strip(), True
        return (self.force if self.force is not None else 0), q.strip(), False

    def remplir(self):
        for c in self.rail.get_children(): c.destroy()
        self.tuiles = []
        for i, (e, n, m, u) in enumerate(self.sites()):
            b = self.cls(Gtk.Button(), "ai-s"); b.set_can_focus(False); col = Gtk.Box(orientation=V, spacing=1); b.add(col)
            for t, c in ((e, "ai-e"), (n, "ai-n"), ((f"Alt+{i + 1} · " if i < 9 else "") + m, "ai-m")):
                l = self.lbl(t, c); l.set_xalign(0.5); col.pack_start(l, False, False, 0)
            b.set_tooltip_text(u); b.connect("clicked", lambda _b, i=i: self.forcer(i)); self.rail.add(b); self.tuiles.append(b)
        self.rail.show_all(); self.indiquer()

    def forcer(self, i):
        q = self.q.get_text(); i0, reste, pref = self.choix()
        if pref: self.q.set_text(reste)                        # on enlève le « yt » tapé : la pastille le remplace
        self.force = i % len(self.sites()); self.indiquer(); self.q.grab_focus_without_selecting(); self.q.set_position(-1)

    def indiquer(self):
        if not hasattr(self, "tuiles"): return
        i, reste, pref = self.choix(); S = self.sites(); e, n, m, u = S[i]
        for j, b in enumerate(self.tuiles): (b.get_style_context().add_class if j == i else b.get_style_context().remove_class)("on")
        if pref or self.force is not None: self.badge.set_text(f"{e} {n}"); self.badge.show()
        else: self.badge.hide()
        q = self.q.get_text().strip()
        direct = next((s for s in S if s[2] == q and "{}" not in s[3]), None)
        if direct: t = f"Entrée → ouvrir <span foreground='#5cff9d'>{GLib.markup_escape_text(direct[3])}</span>"
        elif reste and "{}" in u: t = "Entrée → <span foreground='#5cff9d'>" + GLib.markup_escape_text(u.replace("{}", urllib.parse.quote(reste, safe=""))) + "</span>"
        elif "{}" not in u: t = f"Entrée → ouvrir <span foreground='#5cff9d'>{GLib.markup_escape_text(u)}</span>"
        else: t = f"Entrée sans rien = ouvrir {GLib.markup_escape_text(n)} · « yt chat qui danse », « w Linux », les !bangs marchent"
        self.dest.set_markup(t)

    def chercher(self, prive=False):
        q = self.q.get_text().strip(); S = self.sites()
        direct = next((s for s in S if s[2] == q and "{}" not in s[3]), None)
        if direct: ouvrir(direct[3], prive); self.close(); return
        i, reste, _p = self.choix(); e, n, m, u = S[i]
        if "{}" not in u: ouvrir(u, prive); self.close(); return
        if not reste: ouvrir(re.sub(r"^(https?://[^/]+).*", r"\1", u), prive); self.close(); return
        if not prive: noter_hist(m, reste)                     # une recherche privée ne va pas dans l'historique
        ouvrir(u.replace("{}", urllib.parse.quote(reste, safe="")), prive); self.close()

    # ── bas ──
    def remplir_bas(self):
        for c in self.hb.get_children() + self.pb.get_children(): c.destroy()
        self.hb.pack_start(self.lbl("DERNIÈRES RECHERCHES · CTRL+↑ ↓", "ai-t"), False, False, 0)
        S = {s[2]: s for s in self.sites()}; h = lire_hist()[:6]
        if not h: self.hb.pack_start(self.lbl("rien pour l'instant", "ai-m"), False, False, 0)
        for k, (m, q) in enumerate(h):
            b = self.cls(Gtk.Button(), "ai-h"); b.set_can_focus(False)
            l = self.lbl(f"{S.get(m, ('🦆',))[0]}  " + (f"{m} · " if m != "ddg" else "") + q); l.set_ellipsize(Pango.EllipsizeMode.END); b.add(l)
            if k == self.i_hist: b.get_style_context().add_class("on")
            b.connect("clicked", lambda _b, k=k: self.rappeler(k)); self.hb.pack_start(b, False, False, 0)
        self.pb.pack_start(self.lbl("SITES PERSO · CTRL+N AJOUTER · CTRL+SUPPR RETIRER", "ai-t"), False, False, 0)
        P = perso()
        self.pb.pack_start(self.lbl("  ".join(f"{e} {n} ({m})" for e, n, m, _u in P) or "aucun", "ai-m", wrap=True), False, False, 0)
        self.form = Gtk.Box(orientation=V, spacing=4); self.form.set_no_show_all(True)
        self.n = self.cls(Gtk.Entry(), "ai-champ"); self.n.set_placeholder_text("Nom (ex. TryHackMe)")
        self.m = self.cls(Gtk.Entry(), "ai-champ"); self.m.set_placeholder_text("Mot court (ex. thm)")
        self.u = self.cls(Gtk.Entry(), "ai-champ"); self.u.set_placeholder_text("Adresse, {} = la recherche · Entrée = ajouter")
        for w in (self.n, self.m, self.u): self.form.pack_start(w, False, False, 0); w.show(); w.connect("activate", lambda *_: self.ajouter())
        self.pb.pack_start(self.form, False, False, 0); self.hb.show_all(); self.pb.show_all()

    def rappeler(self, k):
        h = lire_hist()
        if not (0 <= k < len(h)): return
        self.i_hist = k; m, q = h[k]; S = self.sites()
        self.force = next((i for i, s in enumerate(S) if s[2] == m), 0); self.q.set_text(q); self.q.set_position(-1); self.remplir_bas(); self.indiquer()

    def ajouter(self):
        n, m, u = self.n.get_text().strip(), self.m.get_text().replace(" ", "").strip(), self.u.get_text().strip()
        if not (n and m and u): self.dest.set_text("⚠️ Pour ajouter un site : nom, mot court et adresse."); return
        if not u.startswith("http"): u = "https://" + u
        lignes = [l for l in (open(PERSO, encoding="utf-8").read().splitlines() if os.path.exists(PERSO) else []) if f"|{m}|" not in l]
        open(PERSO, "w", encoding="utf-8").write("\n".join(lignes + [f"⭐|{n}|{m}|{u}"]) + "\n")
        self.remplir(); self.remplir_bas(); self.q.grab_focus(); self.dest.set_text(f"➕ {n} ajouté · Alt+chiffre ou « {m} … »")

    def retirer(self):
        i, _r, _p = self.choix()
        if i < len(BASE): self.dest.set_text("Ce site est de base : seuls les sites perso se retirent."); return
        m = self.sites()[i][2]
        lignes = [l for l in open(PERSO, encoding="utf-8").read().splitlines() if f"|{m}|" not in l]
        open(PERSO, "w", encoding="utf-8").write("\n".join(lignes) + ("\n" if lignes else "")); self.force = None; self.remplir(); self.remplir_bas()

    def touche(self, _w, e):
        from gi.repository import Gdk
        k = e.keyval; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; alt = e.state & Gdk.ModifierType.MOD1_MASK
        if k == Gdk.KEY_Escape:
            if self.form.get_visible(): self.form.hide(); self.q.grab_focus(); return True
            self.close(); return True
        if self.form.get_visible() and self.form.get_focus_child(): return False
        if k == Gdk.KEY_Tab: self.forcer((self.choix()[0]) + 1); return True
        if k == Gdk.KEY_ISO_Left_Tab: self.forcer(self.choix()[0] - 1); return True
        n = chiffre(e)
        if alt and n is not None and n < 9: self.forcer(n); return True   # touches 1…9 du haut (AZERTY : & é " ' ( - è _ ç, sans Maj)
        if ctrl and k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter): self.chercher(prive=True); return True
        if ctrl and k == Gdk.KEY_Up: self.rappeler(self.i_hist + 1); return True
        if ctrl and k == Gdk.KEY_Down: self.rappeler(max(0, self.i_hist - 1)); return True
        if ctrl and k in (Gdk.KEY_n, Gdk.KEY_N): self.form.show(); self.n.grab_focus(); return True
        if ctrl and k == Gdk.KEY_Delete: self.retirer(); return True
        return False


if __name__ == "__main__":
    Poste(); Gtk.main()
