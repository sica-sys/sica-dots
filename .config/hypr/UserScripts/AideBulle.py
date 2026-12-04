#!/usr/bin/env python3
"""📖 Aide-mémoire de la bulle « deb » : une fenêtre où tout est lisible (texte sélectionnable pour copier les commandes)."""
import os, sys, html, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib

SECTIONS = [
    ("S'Y RETROUVER", [
        "🖥️  **pop-os** = ton PC  ·  🐧 **deb** = la bulle (invite `user@deb:~`) : regarde toujours l'invite avant de taper",
        "📁  le `~/.config` de deb n'est **pas** celui de pop-os",
        "🟠  bordure **orange** = fenêtre de la bulle (pas ton PC)",
        "📝  pas de nano : `cat > fichier <<'EOF'` … `EOF`",
    ]),
    ("RÉSEAU ET VPN TRYHACKME", [
        "🎯  `thm` = VPN TryHackMe **dans la bulle** · `thm-ip` voir l'adresse · `thm-off` couper. Le `.ovpn` se télécharge avec `zen` (tryhackme.com/access)",
        "🖥️  le 🎯 de la barre = VPN du **PC**, pas celui de la bulle. THM affiche « connecté » dès que l'un des deux est monté",
        "📡  pas de ping (ICMP bloqué) : teste Internet avec `curl -sI https://debian.org | head -1`",
        "🧪  tester ta cible THM (VPN `thm` actif) : `curl -sI -m 5 http://IP | head -3`  ou  `nmap -Pn -p 22,80 IP`",
    ]),
    ("OUTILS", [
        "🧰  `nmap` · `ffuf` · `gobuster` · `nikto` · `whatweb` · `jq` · `fzf` · `rg`",
        "⌨️  alias : `scan` · `serve` · `ll` · `..`",
        "🦊  `zen` = Zen Browser  ·  🕷️ `burp` = Burp Suite (proxy 127.0.0.1:8080 dans Zen)",
        "📦  paquets : `~/.config/home-manager/home.nix` puis `home-manager switch`",
        "🤖  sélectionne du texte dans deb puis **Super+Alt+I** → Expliquer = explication en français",
    ]),
    ("PRUDENCE : SCANS ET RÉSEAU", [
        "🛡️  la bulle est une vraie VM (KVM) : ce qu'elle fait ne touche pas tes fichiers du PC, sauf dossier partagé. Le risque, c'est le **réseau** : elle sort sur Internet et voit sans doute ton réseau maison (box, téléphone…)",
        "🎯  ne scanne **que** l'IP donnée par THM pour ta machine (VPN `thm` actif, adresses en `10.x.x.x`)",
        "🚫  jamais `nmap` sur `192.168.x.x` (ton réseau maison) ni sur des adresses publiques ou de vrais sites : sans autorisation c'est parfois illégal et ça peut faire planter la box",
        "🔎  commandes ciblées : `nmap -Pn -p 22,80 IP`  ·  évite `nmap -sn 192.168.1.0/24` qui balaie tout le réseau",
        "🧱  **pare-feu actif dans la bulle** (`ufw`) : entrées refusées, sorties libres vers Internet et le VPN THM, réseau maison `192.168.1.x` bloqué (sauf DNS et DHCP de la box). `sudo ufw status numbered` pour voir · `sudo ufw disable` pour couper en cas de souci",
        "🫧  **règle n°1 = Bubbles** (`allow 11111/tcp`, ajoutée le 14/11) : c'est par ce port que Bubbles ouvre le terminal. Ne pas la supprimer, sinon le bouton Terminal reste grisé et charge sans fin",
        "✅  test : `curl -sI https://debian.org | head -1` doit répondre · `curl -sI -m 3 http://192.168.1.254` ne doit **rien** afficher (box bloquée)",
        "⚠️  la bulle est branchée directement sur ton réseau maison (`192.168.1.132`) : si tu changes de réseau, adapte les règles (`sudo ufw status`)",
        "🏠  scanner ton réseau maison (appareils à toi) : plutôt depuis le **PC** → `nmap -sn 192.168.1.0/24`",
        "🔓  depuis la bulle, pour un exercice : `sudo ufw disable` → scan → `sudo ufw --force enable` (**à remettre après**, sinon la bulle reste ouverte sur ton réseau)",
        "🎯  autoriser une seule adresse (ex. un téléphone à toi) : `sudo ufw insert 1 allow out to 192.168.1.XX` · pour la retirer : `sudo ufw status numbered` puis `sudo ufw delete NUMERO`",
    ]),
]

CSS = b"""
window { background-color: rgba(18, 20, 32, 0.97); color: #e8e6f0; }
label { color: #e8e6f0; font-size: 14px; }
.titre { font-weight: 800; font-size: 17px; color: #c678dd; }
.sect { color: #9a94b8; font-size: 11px; font-weight: bold; letter-spacing: 1px; }
.muted { color: #9a94b8; font-size: 12px; }
button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#c678dd, 0.5);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 6px 16px; }
button:hover { background-color: alpha(#c678dd, 0.25); }
scrolledwindow { background: transparent; }
"""


def balisage(t, accent):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", lambda m: f'<tt><span foreground="{accent}">{m.group(1)}</span></tt>', t)


def main():
    accent, css = "#c678dd", CSS
    try:
        import CouleurCava
        css = CouleurCava.teinter(CSS)
        accent = CouleurCava._couleurs()[0]
    except Exception: pass
    GLib.set_prgname("aide-bulle")
    p = Gtk.CssProvider()
    try: p.load_from_data(css)
    except Exception: p.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    win = Gtk.Window(title="📖 Aide-mémoire de la bulle")
    win.set_default_size(980, 640); win.set_type_hint(Gdk.WindowTypeHint.DIALOG); win.set_position(Gtk.WindowPosition.CENTER)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval in (Gdk.KEY_Escape, Gdk.KEY_q) else None)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); box.set_border_width(18); win.add(box)
    t = Gtk.Label(label="📖  Aide-mémoire de la bulle « deb »", xalign=0); t.get_style_context().add_class("titre"); box.pack_start(t, False, False, 0)
    m = Gtk.Label(label="Tu peux sélectionner du texte pour copier une commande · Échap pour fermer", xalign=0); m.get_style_context().add_class("muted"); box.pack_start(m, False, False, 4)
    sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); box.pack_start(sw, True, True, 0)
    inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); inner.set_border_width(4); sw.add(inner)
    for titre, lignes in SECTIONS:
        s = Gtk.Label(label=titre, xalign=0); s.get_style_context().add_class("sect"); inner.pack_start(s, False, False, 6)
        for l in lignes:
            lb = Gtk.Label(xalign=0); lb.set_markup(balisage(l, accent)); lb.set_line_wrap(True); lb.set_selectable(True); lb.set_max_width_chars(110)
            inner.pack_start(lb, False, False, 0)
    bt = Gtk.Button(label="Fermer"); bt.connect("clicked", lambda *_: Gtk.main_quit()); bt.set_halign(Gtk.Align.END); box.pack_end(bt, False, False, 0)
    win.show_all(); Gtk.main()


if __name__ == "__main__":
    main()
