#!/usr/bin/env python3
"""🔎 Recherche web : la fenêtre de Super+S (style HUD du Bureau, 18/11) — remplace le menu Rofi de Recherche.sh.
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


def ouvrir(u): lancer("xdg-open", u)


class Poste(Hud):
    def __init__(self):
        super().__init__("Recherche", "WEB", "検索", aide="outils", taille=(940, 640))
        self.entete(["Outils", "Recherche web"], "Recherche", "web", "SUPER+S")
        self.q = self.cls(Gtk.Entry(), "champ"); self.q.set_placeholder_text("Rechercher…  (un mot court + espace pour un autre site : « yt chat qui danse »)")
        self.q.connect("activate", lambda *_: self.chercher()); self.q.connect("changed", lambda *_: self.indiquer())
        self.centre.pack_start(self.q, False, False, 0)
        self.aide = self.lbl("", "attention", wrap=True); self.centre.pack_start(self.aide, False, False, 0)
        self.etiq("Sites · clic = chercher dessus (ou ouvrir le site si rien n'est tapé)")
        self.boite_sites = Gtk.Box(orientation=V); self.centre.pack_start(self.boite_sites, False, False, 0)
        self.etiq("Ajouter un site perso")
        c = self.carte(0, "➕ Nouveau site", meta="ADRESSE AVEC {} = SITE DE RECHERCHE · SANS {} = LIEN DIRECT (S'OUVRE AVEC SON MOT TOUT SEUL)")
        l = Gtk.Box(spacing=6); c.pack_start(l, False, False, 0)
        self.n = self.cls(Gtk.Entry(), "champ"); self.n.set_placeholder_text("Nom (ex. TryHackMe)")
        self.m = self.cls(Gtk.Entry(), "champ"); self.m.set_placeholder_text("Mot court (ex. thm)"); self.m.set_width_chars(10)
        self.u = self.cls(Gtk.Entry(), "champ"); self.u.set_placeholder_text("Adresse (ex. https://www.leboncoin.fr/recherche?text={})")
        l.pack_start(self.n, False, False, 0); l.pack_start(self.m, False, False, 0); l.pack_start(self.u, True, True, 0)
        self.emoji = "⭐"; c.pack_start(self.chips([(e, e) for e in EMOJIS], self.emoji, lambda e: setattr(self, "emoji", e)), False, False, 0)
        c.pack_start(self.rangee(self.bouton("➕ Ajouter", self.ajouter, "plein")), False, False, 0)
        self.centre.pack_start(self.fin(c), False, False, 0)
        self.statut.set_text(f"STATUS: PRÊT · tape puis Entrée · {len(self.sites())} sites · Échap = fermer")
        self.remplir(); self.indiquer(); self.show_all(); self.q.grab_focus()

    def sites(self): return BASE + perso()

    def remplir(self):
        for x in self.boite_sites.get_children(): x.destroy()
        tuiles = []
        for i, (e, n, m, u) in enumerate(self.sites()):
            b = self.cls(Gtk.Button(), "carte"); bx = Gtk.Box(spacing=8); b.add(bx)
            bx.pack_start(self.lbl(e, "gros"), False, False, 0)
            col = Gtk.Box(orientation=V); bx.pack_start(col, True, True, 0)
            col.pack_start(self.lbl(n, "ct"), False, False, 0)
            col.pack_start(self.lbl(("par défaut" if m == "ddg" else f"« {m} … »") if "{}" in u else f"lien direct · « {m} »", "meta"), False, False, 0)
            b.connect("clicked", lambda _b, s=(e, n, m, u): self.sur(s)); b.set_tooltip_text(u)
            if i >= len(BASE):                    # site perso : petit ✕ pour le retirer
                x = self.bouton("✕", lambda m=m: self.retirer(m), "petit", tip="Retirer ce site perso"); x.set_valign(Gtk.Align.CENTER); bx.pack_end(x, False, False, 0)
            tuiles.append(b)
        self.boite_sites.pack_start(self.grille(tuiles, 200), False, False, 0); self.boite_sites.show_all()

    def indiquer(self):
        q = self.q.get_text().strip(); mot = q.split(" ", 1)[0] if q else ""
        cible = next((s for s in self.sites() if s[2] == mot and "{}" in s[3] and " " in q), None)
        if not q: t = "DuckDuckGo par défaut · « yt chat qui danse » = YouTube · « w Linux » = Wikipédia · les !bangs de DuckDuckGo marchent aussi (!aw, !arch…)"
        elif cible: t = f"Entrée = chercher « {q.split(' ', 1)[1]} » sur {cible[0]} {cible[1]}"
        elif any(s[2] == q and "{}" not in s[3] for s in self.sites()): t = f"Entrée = ouvrir {next(s[1] for s in self.sites() if s[2] == q)}"
        else: t = f"Entrée = chercher « {q} » sur 🦆 DuckDuckGo"
        self.aide.set_text(t)

    def chercher(self):
        q = self.q.get_text().strip()
        if not q: return
        mot = q.split(" ", 1)[0]
        for e, n, m, u in self.sites():
            if q == m and "{}" not in u: ouvrir(u); self.close(); return               # « thm » seul = lien direct
            if mot == m and " " in q and "{}" in u: self.ouvrir_q(u, q.split(" ", 1)[1]); return
        self.ouvrir_q(BASE[0][3], q)

    def sur(self, s):
        e, n, m, u = s; q = self.q.get_text().strip()
        if q and "{}" in u: self.ouvrir_q(u, q)
        else: ouvrir(re.sub(r"^(https?://[^/]+).*", r"\1", u) if "{}" in u else u); self.close()

    def ouvrir_q(self, u, q):
        ouvrir(u.replace("{}", urllib.parse.quote(q, safe=""))); self.close()

    def ajouter(self):
        n, m, u = self.n.get_text().strip(), self.m.get_text().replace(" ", "").strip(), self.u.get_text().strip()
        if not (n and m and u): self.aide.set_text("⚠️ Pour ajouter un site : nom, mot court et adresse."); return
        if not u.startswith("http"): u = "https://" + u
        lignes = [l for l in (open(PERSO, encoding="utf-8").read().splitlines() if os.path.exists(PERSO) else []) if f"|{m}|" not in l]
        open(PERSO, "w", encoding="utf-8").write("\n".join(lignes + [f"{self.emoji}|{n}|{m}|{u}"]) + "\n")
        for w in (self.n, self.m, self.u): w.set_text("")
        self.remplir(); self.aide.set_text(f"➕ {n} ajouté · " + (f"« {m} mots » pour chercher dessus" if "{}" in u else f"« {m} » tout seul pour l'ouvrir"))

    def retirer(self, m):
        lignes = [l for l in open(PERSO, encoding="utf-8").read().splitlines() if f"|{m}|" not in l]
        open(PERSO, "w", encoding="utf-8").write("\n".join(lignes) + ("\n" if lignes else "")); self.remplir()


if __name__ == "__main__":
    Poste(); Gtk.main()
