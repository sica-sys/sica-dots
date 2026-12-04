#!/usr/bin/env python3
"""🗂️ Espaces spéciaux (« tiroirs » Hyprland) : la fenêtre de Super+Shift+Z (style HUD du Bureau, 18/11) — remplace le menu Rofi.
   Une tuile par espace (avec les vraies fenêtres qu'il contient) · clic = l'ouvrir / le fermer · 📤 = y envoyer la fenêtre où tu étais
   avant d'ouvrir celle-ci · ✕ = retirer l'espace (ses fenêtres reviennent sur ton bureau : rien n'est perdu) · ➕ ajouter un espace.
   Liste : UserScripts/especes.txt (un nom par ligne, la même qu'avant) · « Especes.sh ouvrir NOM » marche toujours. Re-lancer = fermer."""
import os, sys, json, re, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("espaces-poste"): sys.exit(0)


def hc(*a):
    try: return json.loads(subprocess.run(["hyprctl", "-j", *a], capture_output=True, text=True, timeout=3).stdout)
    except Exception: return {} if a and a[0] in ("activewindow", "activeworkspace") else []


AVANT = hc("activewindow")                     # la fenêtre où tu étais, retenue AVANT que celle-ci s'ouvre
from gi.repository import GLib
GLib.set_prgname("espaces-sica")
from HudFenetre import Hud, Gtk, Pango, V

LISTE = os.path.join(HERE, "especes.txt"); LOG = os.path.expanduser("~/.cache/especes.log")


def noms():
    try: L = [l.strip() for l in open(LISTE) if re.fullmatch(r"[a-z0-9_-]+", l.strip())]
    except OSError: L = []
    return list(dict.fromkeys(L)) or ["notes"]


def disp(expr):
    with open(LOG, "a") as f: f.write(f"{time.strftime('%T')} fenêtre : {expr}\n")
    subprocess.run(["hyprctl", "dispatch", expr], capture_output=True)


class Poste(Hud):
    def __init__(self):
        super().__init__("Espaces spéciaux", "ESPACES", "引出", aide="especes", taille=(980, 660))
        self.entete(["Outils", "Espaces spéciaux"], "Espaces", "spéciaux", "SUPER+SHIFT+Z")
        self.centre.pack_start(self.lbl("Un espace spécial = un bureau caché qui s'ouvre par-dessus ce que tu fais, puis se referme (un « tiroir »). "
                                        "Clic sur une tuile = l'ouvrir / le fermer.", "sous", wrap=True), False, False, 0)
        self.ch = self.chiffres([("ESPACES", "…", "dans ta liste"), ("FENÊTRES", "…", "rangées dedans"), ("OUVERT", "…", "affiché maintenant"), ("MAX", 97, "limite de Hyprland")])
        t = (AVANT or {}).get("title") or ""; cl = (AVANT or {}).get("class") or ""
        self.avant = (AVANT or {}).get("address") if t or cl else None
        self.etiq("📤 Envoyer une fenêtre")
        self.info_avant = self.lbl((f"Fenêtre retenue : « {t[:70]} » ({cl}) · clic sur 📤 d'une tuile pour l'y ranger") if self.avant else
                                   "Aucune fenêtre retenue : place-toi sur une fenêtre, puis rouvre Super+Shift+Z.", "astuce", wrap=True)
        self.centre.pack_start(self.info_avant, False, False, 0)
        self.etiq("Tes espaces")
        self.boite = Gtk.Box(orientation=V); self.centre.pack_start(self.boite, False, False, 0)
        self.etiq("➕ Ajouter un espace")
        l = Gtk.Box(spacing=8); self.centre.pack_start(l, False, False, 0)
        self.nouveau = self.cls(Gtk.Entry(), "champ"); self.nouveau.set_placeholder_text("Nom : lettres, chiffres, - ou _ (ex. notes, musique, cyber)")
        self.nouveau.connect("activate", lambda *_: self.ajouter()); l.pack_start(self.nouveau, True, True, 0)
        l.pack_start(self.bouton("➕ Ajouter", self.ajouter, "plein"), False, False, 0)
        self.remplir(); self.show_all()

    def etat(self):
        clients = hc("clients"); mons = hc("monitors")
        ouverts = {m.get("specialWorkspace", {}).get("name", "") for m in mons}
        par = {}
        for c in clients:
            w = c.get("workspace", {}).get("name", "")
            if w.startswith("special:"): par.setdefault(w[8:], []).append(c)
        return par, {o[8:] for o in ouverts if o.startswith("special:")}

    def remplir(self, msg=None):
        for x in self.boite.get_children(): x.destroy()
        par, ouverts = self.etat(); L = noms()
        autres = [n for n in par if n not in L]           # espaces qui ont des fenêtres mais ne sont pas dans ta liste (ex. stash)
        tuiles = []
        for i, n in enumerate(L + autres, 1):
            fen = par.get(n, []); ouvert = n in ouverts
            c = self.carte(i, f"🗂️ {n}", "ouvert" if ouvert else f"{len(fen)} fenêtre{'s' if len(fen) > 1 else ''}", ouvert or bool(fen),
                           meta="PAS DANS TA LISTE" if n in autres else "")
            for f in fen[:4]:
                x = self.lbl(f"▫ {f.get('class', '?')} · {f.get('title', '')}", "cd"); x.set_ellipsize(Pango.EllipsizeMode.END); c.pack_start(x, False, False, 0)
            if len(fen) > 4: c.pack_start(self.lbl(f"… et {len(fen) - 4} autre(s)", "meta"), False, False, 0)
            if not fen: c.pack_start(self.lbl("vide", "cd"), False, False, 0)
            bts = [self.bouton("🔼 Fermer" if ouvert else "🔽 Ouvrir", lambda n=n: self.basculer(n), "plein")]
            if self.avant: bts.append(self.bouton("📤 Ranger ici", lambda n=n: self.envoyer(n), tip="Envoie la fenêtre retenue dans cet espace"))
            if n not in autres: bts.append(self.bouton("✕", lambda n=n: self.retirer(n), "petit", tip="Retirer cet espace (ses fenêtres reviennent sur ton bureau)"))
            c.pack_start(self.rangee(*bts), False, False, 0); tuiles.append(self.fin(c))
        self.boite.pack_start(self.grille(tuiles, 280, meme_hauteur=False, colonnes=2), False, False, 0); self.boite.show_all()
        self.ch["ESPACES"].set_text(str(len(L))); self.ch["FENÊTRES"].set_text(str(sum(len(v) for v in par.values())))
        self.ch["OUVERT"].set_text(", ".join(sorted(ouverts)) or "aucun")
        nf = sum(len(v) for v in par.values()); self.statut.set_text(msg or f"STATUS: {len(L)} espaces · {nf} fenêtre{'s' if nf > 1 else ''} rangée{'s' if nf > 1 else ''} · clic = ouvrir / fermer")

    # ── actions (mêmes commandes que Especes.sh) ──
    def basculer(self, n):
        disp(f'hl.dsp.workspace.toggle_special("{n}")'); self.close()        # l'espace s'affiche : cette fenêtre se retire

    def envoyer(self, n):
        disp(f'hl.dsp.window.move({{ workspace = "special:{n}", follow = false, window = "address:{self.avant}" }})')
        subprocess.Popen(["notify-send", "-a", "Espaces", f"📤 Fenêtre rangée dans « {n} »", "Ouvre-le avec Super+Shift+Z"])
        self.avant = None; self.info_avant.set_text(f"📤 Rangée dans « {n} ». Pour en ranger une autre : place-toi dessus, puis rouvre Super+Shift+Z.")
        GLib.timeout_add(400, lambda: (self.remplir(), False)[1])

    def ajouter(self):
        n = re.sub(r"[^a-z0-9_-]", "", self.nouveau.get_text().lower().replace(" ", "-"))
        if not n: self.statut.set_text("STATUS: ⚠️ nom vide ou invalide (lettres, chiffres, - ou _)"); return
        if n in noms(): self.statut.set_text(f"STATUS: « {n} » existe déjà"); return
        if len(noms()) >= 97: self.statut.set_text("STATUS: ⚠️ 97 espaces maximum (limite de Hyprland)"); return
        with open(LISTE, "a") as f: f.write(n + "\n")
        self.nouveau.set_text(""); self.remplir(f"STATUS: ➕ espace « {n} » ajouté · range une fenêtre dedans avec 📤")

    def retirer(self, n):
        par, ouverts = self.etat(); fen = par.get(n, [])
        ws = (hc("activeworkspace") or {}).get("id", 1)
        for f in fen: disp(f'hl.dsp.window.move({{ workspace = {ws}, follow = false, window = "address:{f.get("address")}" }})')
        if fen: time.sleep(0.4)
        par, ouverts = self.etat()
        if par.get(n): self.remplir(f"STATUS: ⚠️ « {n} » garde {len(par[n])} fenêtre(s) : ouvre-le, déplace-les à la main, puis réessaie"); return
        if n in ouverts: disp(f'hl.dsp.workspace.toggle_special("{n}")')
        L = [x for x in noms() if x != n]; open(LISTE, "w").write("\n".join(L) + "\n")
        self.remplir(f"STATUS: ➖ « {n} » retiré" + (f" · {len(fen)} fenêtre(s) ramenée(s) sur ton bureau" if fen else ""))


if __name__ == "__main__":
    Poste(); Gtk.main()
