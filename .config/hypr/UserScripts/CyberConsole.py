#!/usr/bin/env python3
"""🛡️ Console Cyber : la boîte à outils de la barre Cyber en style console (maquette « console » aimée par Sica, 10/12)
   Menu déroulant sous la pastille 🛡️ (GtkLayerShell) : Échap, second clic sur 🛡️ ou ✕ pour fermer.
   À gauche l'arborescence des outils (par famille), à droite le détail de l'outil choisi.
   Tape pour filtrer · ↑ ↓ choisir · Entrée lancer (dans Kitty, via « CyberMenu.sh choix ») · clic = choisir, double-clic = lancer."""
import os, sys, subprocess, unicodedata
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import deroulant
CM = os.path.join(ICI, "CyberMenu.sh")
LARG, HAUT = 900, 540

# famille, ligne exacte du menu CyberMenu.sh, nom court, ce que ça fait, où vont les résultats
OUTILS = [
    ("reseau", "Scan reseau local", "scan-local", "Liste les appareils de ton réseau (nmap -sn).", "~/Pentest/loot/nmap_…"),
    ("reseau", "Scan cible (nmap)", "nmap", "Ports ouverts et services d'une cible. Tu donnes l'IP ou le nom.", "~/Pentest/loot/nmap_…"),
    ("reseau", "Wireshark", "wireshark", "Capture et lecture du trafic réseau, paquet par paquet.", "fenêtre Wireshark"),
    ("web", "Nuclei (vulns web)", "nuclei", "Cherche des failles connues sur un site avec des modèles.", "~/Pentest/loot/nuclei_…"),
    ("web", "WhatWeb (technos)", "whatweb", "Quelles technos utilise un site (serveur, CMS, versions).", "~/Pentest/loot/whatweb_…"),
    ("web", "ffuf (fuzzing web)", "ffuf", "Trouve des dossiers et pages cachés avec une liste de mots.", "~/Pentest/loot/ffuf_…"),
    ("web", "wafw00f (detecte WAF)", "wafw00f", "Détecte s'il y a un pare-feu applicatif devant le site.", "~/Pentest/loot/wafw00f_…"),
    ("web", "Nikto (scan web)", "nikto", "Scan classique d'un serveur web : fichiers sensibles, en-têtes.", "~/Pentest/loot/nikto_…"),
    ("smb", "smbclient (partages SMB)", "smbclient", "Liste les dossiers partagés Windows d'une machine.", "~/Pentest/loot/smbclient_…"),
    ("smb", "enum4linux (enumeration SMB)", "enum4linux", "Utilisateurs, groupes et partages d'une machine Windows/Samba.", "~/Pentest/loot/enum4linux_…"),
    ("mots-de-passe", "hydra (mots de passe en ligne)", "hydra", "Teste des mots de passe sur un service (SSH, FTP…). Seulement sur tes labos.", "~/Pentest/loot/hydra_…"),
    ("mots-de-passe", "john (casser des hachages)", "john", "Retrouve un mot de passe à partir de son hachage.", "~/Pentest/loot/john_…"),
    ("mots-de-passe", "hashcat (casser des hachages)", "hashcat", "Comme john, avec choix du type de hachage.", "~/Pentest/loot/hashcat_…"),
    ("exploits", "searchsploit (exploits connus)", "searchsploit", "Cherche des exploits publics pour un logiciel et sa version.", "~/Pentest/loot/searchsploit_…"),
    ("exploits", "Metasploit (exploitation)", "metasploit", "La console msfconsole pour tester une faille en labo.", "terminal Kitty"),
    ("wifi", "airgeddon (audit Wi-Fi)", "airgeddon", "Audit de ton propre Wi-Fi (demande sudo).", "terminal Kitty"),
    ("osint", "Pseudo (sherlock)", "sherlock", "Sur quels sites existe un pseudo.", "~/Pentest/loot/sherlock_…"),
    ("osint", "Email (holehe)", "holehe", "Sur quels sites une adresse e-mail a un compte.", "~/Pentest/loot/holehe_…"),
    ("osint", "SpiderFoot (web)", "spiderfoot", "OSINT automatique dans le navigateur.", "page web locale"),
    ("osint", "Metadonnees (exiftool)", "exiftool", "Lit les métadonnées d'un fichier (photo, PDF…).", "~/Pentest/loot/exiftool_…"),
    ("osint", "recon-ng (OSINT)", "recon-ng", "Framework OSINT en modules.", "terminal Kitty"),
    ("osint", "theHarvester (emails/domaine)", "theharvester", "E-mails et sous-domaines d'un domaine.", "~/Pentest/loot/theHarvester_…"),
    ("outils", "🔐 Coffres chiffrés", "coffres", "Ouvrir ou fermer tes coffres chiffrés.", "menu Coffres"),
    ("outils", "🫧 Bulle deb · conteneurs Podman", "bulle", "Tes conteneurs Podman (bulles) pour tester sans risque.", "menu Bulles"),
    ("outils", "🤖 IA locale : expliquer la selection", "ia-selection", "L'IA locale explique le texte sélectionné.", "fenêtre IA"),
    ("outils", "🛡️ IA : expliquer ce scan (nmap / nikto)", "ia-scan", "L'IA locale explique un résultat de scan.", "fenêtre IA"),
    ("outils", "Notes de pentest", "notes", "Tes notes dans Neovim.", "~/Pentest/notes"),
    ("aide", "❓ Comment ça marche ?", "aide", "Le guide de la boîte à outils cyber.", "Guide"),
]
FAMILLES = {"reseau": "🌐 reseau", "web": "🕸️ web", "smb": "📁 smb", "mots-de-passe": "🔑 mots-de-passe", "exploits": "💥 exploits",
            "wifi": "📡 wifi", "osint": "🕵️ osint", "outils": "🧰 outils", "aide": "❓ aide"}


def sans_accents(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def accent():
    try:
        import CouleurCava; return "#%02x%02x%02x" % tuple(CouleurCava.accent())
    except Exception:
        return "#ff3e8a"


class Console:
    def __init__(self):
        A = accent()
        css = Gtk.CssProvider(); css.load_from_data(f"""
.console {{ background-color: #070a12; border: 1px solid alpha({A},0.45); border-radius: 14px; }}
.console * {{ font-family: "JetBrains Mono"; }}
.barre {{ color: #6f7896; font-size: 11px; padding: 8px 14px; border-bottom: 1px solid alpha(white,0.06); }}
.ok {{ color: #5cff9d; }}
.invite {{ color: {A}; font-weight: bold; font-size: 15px; }}
entry.cmd {{ background: transparent; border: none; box-shadow: none; color: #ffffff; font-size: 15px; caret-color: {A}; padding: 0; min-height: 0; }}
list, row {{ background: transparent; }}
row {{ padding: 1px 8px; border-radius: 6px; }}
row:selected {{ background-color: alpha({A},0.18); }}
row:selected label {{ color: #ffffff; }}
.fam {{ color: #3fe0ff; font-weight: bold; }}
.arbre {{ color: #d6dcf0; font-size: 13px; }}
.detail-titre {{ color: #ffffff; font-size: 20px; font-weight: bold; }}
.chemin {{ color: #3fe0ff; font-size: 11px; }}
.texte {{ color: #d6dcf0; font-size: 13px; }}
.kbd {{ color: #5cff9d; border: 1px solid alpha(white,0.18); border-radius: 6px; padding: 1px 7px; font-size: 11px; }}
.pied {{ color: #6f7896; font-size: 11px; padding: 6px 14px; border-top: 1px solid alpha(white,0.06); }}
.sep {{ background-color: alpha(white,0.06); min-width: 1px; }}
button.fermer {{ background: transparent; border: none; color: #6f7896; padding: 0 6px; min-height: 0; }}
""".encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        w = self.w = Gtk.Window(title="Console Cyber"); w.set_default_size(LARG, HAUT); w.set_size_request(LARG, HAUT)
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); boite.get_style_context().add_class("console"); w.add(boite)
        deroulant.poser(w, LARG, "cyberconsole", echap=False)
        try:                                                   # le clavier va directement dans la console (on tape tout de suite)
            gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
            LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE)
        except (ValueError, ImportError):
            pass

        haut = Gtk.Box(spacing=8); haut.get_style_context().add_class("barre")
        haut.pack_start(Gtk.Label(label="● ● ●  sica@cyber — boîte à outils", xalign=0), True, True, 0)
        loot = Gtk.Label(label="loot → ~/Pentest/loot"); loot.get_style_context().add_class("ok"); haut.pack_start(loot, False, False, 0)
        f = Gtk.Button(label="✕"); f.get_style_context().add_class("fermer"); f.connect("clicked", lambda *_: Gtk.main_quit()); haut.pack_start(f, False, False, 0)
        boite.pack_start(haut, False, False, 0)

        corps = Gtk.Box(); boite.pack_start(corps, True, True, 0)
        gauche = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); gauche.set_margin_start(16); gauche.set_margin_top(12); gauche.set_margin_end(10)
        ligne = Gtk.Box(spacing=8)
        inv = Gtk.Label(label="sica ❯"); inv.get_style_context().add_class("invite"); ligne.pack_start(inv, False, False, 0)
        e = self.e = Gtk.Entry(); e.get_style_context().add_class("cmd"); e.set_placeholder_text("tape : nmap, web, mot de passe, pseudo…")
        e.connect("changed", lambda *_: self.remplir()); e.connect("activate", lambda *_: self.lancer())
        ligne.pack_start(e, True, True, 0); gauche.pack_start(ligne, False, False, 0)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.liste = Gtk.ListBox(); self.liste.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.liste.connect("row-selected", lambda *_: self.detail()); self.liste.connect("row-activated", lambda *_: self.lancer())
        sc.add(self.liste); gauche.pack_start(sc, True, True, 0)
        corps.pack_start(gauche, True, True, 0)
        sep = Gtk.Box(); sep.get_style_context().add_class("sep"); corps.pack_start(sep, False, False, 0)
        droite = self.droite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); droite.set_size_request(340, -1)
        droite.set_margin_start(18); droite.set_margin_end(18); droite.set_margin_top(18)
        self.t = Gtk.Label(xalign=0); self.t.get_style_context().add_class("detail-titre"); self.t.set_line_wrap(True)
        self.c = Gtk.Label(xalign=0); self.c.get_style_context().add_class("chemin"); self.c.set_line_wrap(True)
        self.x = Gtk.Label(xalign=0); self.x.get_style_context().add_class("texte"); self.x.set_line_wrap(True); self.x.set_max_width_chars(34)
        self.s = Gtk.Label(xalign=0); self.s.get_style_context().add_class("chemin"); self.s.set_line_wrap(True)
        k = Gtk.Label(label="Entrée = lancer"); k.get_style_context().add_class("kbd"); k.set_halign(Gtk.Align.START)
        for wd in (self.t, self.c, self.x, self.s, k): droite.pack_start(wd, False, False, 0)
        corps.pack_start(droite, False, False, 0)
        pied = Gtk.Label(label="↑↓ choisir · Entrée lancer · double-clic lancer · Échap fermer · seulement sur tes labos et tes machines", xalign=0)
        pied.get_style_context().add_class("pied"); boite.pack_start(pied, False, False, 0)
        w.connect("key-press-event", self.touche); w.connect("destroy", Gtk.main_quit)
        self.remplir(); w.show_all(); e.grab_focus()

    def remplir(self):
        for r in self.liste.get_children(): self.liste.remove(r)
        q = sans_accents(self.e.get_text().strip()); self.lignes = []
        for fam, nom in FAMILLES.items():
            outs = [o for o in OUTILS if o[0] == fam and (not q or q in sans_accents(" ".join((o[0], o[1], o[2], o[3]))))]
            if not outs: continue
            r = Gtk.ListBoxRow(); r.set_selectable(False); r.set_activatable(False)
            l = Gtk.Label(label=nom + "/", xalign=0); l.get_style_context().add_class("fam"); r.add(l); self.liste.add(r)
            for i, o in enumerate(outs):
                r = Gtk.ListBoxRow(); r.outil = o
                l = Gtk.Label(label=("└── " if i == len(outs) - 1 else "├── ") + o[2], xalign=0); l.get_style_context().add_class("arbre")
                r.add(l); self.liste.add(r); self.lignes.append(r)
        if not self.lignes:
            r = Gtk.ListBoxRow(); r.set_selectable(False); r.add(Gtk.Label(label="aucun outil trouvé", xalign=0)); self.liste.add(r)
        self.liste.show_all()
        if self.lignes: self.liste.select_row(self.lignes[0])
        self.detail()

    def detail(self):
        r = self.liste.get_selected_row(); o = getattr(r, "outil", None) if r else None
        if not o:
            for wd in (self.t, self.c, self.x, self.s): wd.set_text("")
            return
        self.t.set_text(o[2]); self.c.set_text(f"~/cyber/{o[0]}/{o[2]}"); self.x.set_text(o[3]); self.s.set_text("résultat → " + o[4])

    def bouger(self, d):
        if not self.lignes: return
        r = self.liste.get_selected_row(); i = self.lignes.index(r) if r in self.lignes else 0
        r = self.lignes[max(0, min(len(self.lignes) - 1, i + d))]; self.liste.select_row(r)
        a = r.get_allocation(); adj = self.liste.get_parent().get_parent().get_vadjustment() if isinstance(self.liste.get_parent(), Gtk.Viewport) else None
        if adj: adj.clamp_page(a.y - 24, a.y + a.height + 24)

    def touche(self, w, ev):
        k = Gdk.keyval_name(ev.keyval)
        if k == "Escape": Gtk.main_quit(); return True
        if k == "Down": self.bouger(1); return True
        if k == "Up": self.bouger(-1); return True
        if k in ("Return", "KP_Enter"): self.lancer(); return True
        return False

    def lancer(self):
        r = self.liste.get_selected_row(); o = getattr(r, "outil", None) if r else None
        if not o: return
        subprocess.Popen(["bash", CM, "choix", o[1]], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Gtk.main_quit()


def main():
    if not deroulant.basculer("cyberconsole"): return     # second clic sur 🛡️ = ferme
    Console(); Gtk.main()


if __name__ == "__main__":
    main()
