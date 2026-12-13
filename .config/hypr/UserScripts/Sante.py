#!/usr/bin/env python3
"""🩺 Page « Santé » (Super+Shift+D · clic sur 😄 dans la barre · menu Bureau) — style HUD du Bureau (maquette validée le 18/11).
Bilan de santé + mises à jour + sauvegardes dans une seule fenêtre. Les vérifications viennent de BilanSante.sh tsv puis
SicaCheck.sh json (une seule source pour le score) ; rien n'est installé sans ton clic, jamais de sudo lancé tout seul."""
import os, sys, subprocess, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gi.repository import GLib
GLib.set_prgname("sante")
from HudFenetre import Hud, Gtk, Pango, V

U = os.path.expanduser("~/.config/hypr/UserScripts")
C = os.path.expanduser("~/.cache/mises-a-jour")
ICONES = {"Bureau": "🖥️", "Scripts": "📜", "Programmes": "📦", "Services": "🔌", "Système": "💾"}


def lancer(*cmd):
    subprocess.Popen(list(cmd), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def lignes(f):
    try: return [l for l in open(f).read().splitlines() if l.strip()]
    except OSError: return []

# SicaCheck → les 5 catégories de la page
CAT_MAP = {"Programmes": "Programmes", "Scripts": "Scripts", "Fichiers de réglages": "Scripts",
           "Chemins appelés par les raccourcis et Super+Z": "Scripts", "Hyprland": "Bureau", "Bureau": "Bureau",
           "Services": "Services", "Disque": "Système", "Système": "Système"}
COMMANDES = ("sudo ", "chmod ", "mkdir ", "pipx ", "ollama ", "swaync", "bash ", "/home", "~/")
JOURNAL = os.path.expanduser("~/.cache/sante/reparations.log")

def fusion(json_txt):
    """lignes de « SicaCheck.sh json » → ([cat, type, texte, détail, commande, gravité], …) ; type ok | pb ; gravité av | er.
    Le score de la page = celui de SicaCheck (une seule source)."""
    R, extra = [], []
    for l in json_txt.splitlines():
        p = l.split("\t") + [""] * 4
        t = p[0]
        if t in ("ok", "av", "er"):
            cat = CAT_MAP.get(p[1], p[1] or "Bureau"); conseil = p[3]
            cmd = conseil if conseil.startswith(COMMANDES) else ""
            R.append([cat, "ok" if t == "ok" else "pb", p[2], "" if cmd else conseil, cmd, "" if t == "ok" else t])
        elif t in ("fix", "inst") and p[2]: extra.append(p[2])
    return R, extra

def journal(n=5):
    """dernières réparations automatiques : [(horodatage, catégorie, texte)] du plus récent au plus ancien + total des 7 derniers jours"""
    try: L = [l.split("\t") for l in open(JOURNAL, encoding="utf-8").read().splitlines() if l.count("\t") >= 2]
    except OSError: return [], 0
    L = [(int(a), b, c) for a, b, c in (x[:3] for x in L) if a.isdigit()]
    L.sort(reverse=True)
    sem = sum(1 for x in L if time.time() - x[0] < 7 * 86400)
    return L[:n], sem

def humeur(p):
    if p >= 95: return "😄", "Ta config va très bien"
    if p >= 80: return "🙂", "Ça va, juste quelques détails"
    if p >= 60: return "😐", "Quelques soucis à regarder"
    return "😟", "Ta config a besoin d'un coup de main"

def il_y_a(ts):
    m = int((time.time() - ts) / 60)
    if m < 1: return "à l'instant"
    if m < 60: return f"il y a {m} min"
    if m < 48 * 60: return f"il y a {m // 60} h"
    return f"il y a {m // 1440} jours"

VM = "/usr/local/sbin/ventilo-mode"

class Sante(Hud):
    def __init__(self):
        super().__init__("Santé", "SANTÉ", "健康", aide="sante", taille=(1040, 720))
        self.ouverte = None
        for w in (self.geant, self.kanji): w.set_no_show_all(True); w.hide()   # style console : plus de grand mot ni de kanji
        self.attente("🩺  Vérification de ta config…"); self.show_all(); self.verifier()

    def attente(self, texte):
        for c in self.centre.get_children(): c.destroy()
        self.statut.set_text("STATUS: VÉRIFICATION…")
        l = self.lbl(texte, "sous"); l.set_xalign(0.5); self.centre.pack_start(l, True, True, 60); self.centre.show_all()

    def verifier(self, *_, maj=False):
        def run():
            if maj: subprocess.run([f"{U}/MisesAJour.sh", "verifier"])   # « Revérifier » recompte aussi les mises à jour
            subprocess.run([f"{U}/BilanSante.sh", "tsv"], capture_output=True, text=True)   # répare ce qui peut l'être (et l'écrit dans le journal)
            out = subprocess.run([f"{U}/SicaCheck.sh", "json"], capture_output=True, text=True, timeout=240).stdout   # PUIS le score
            GLib.idle_add(self.afficher, out)
        threading.Thread(target=run, daemon=True).start()

    def jauge(self, p, n=10):
        k = max(0, min(n, round(p * n / 100))); l = self.lbl("", "cd")
        l.set_markup(f"<span foreground='{self.ACC}'>{'▰' * k}</span><span foreground='#3a3d48'>{'▱' * (n - k)}</span>"); return l

    def afficher(self, sortie):
        for c in self.centre.get_children(): c.destroy()
        R, extra = fusion(sortie)
        n_av = sum(1 for r in R if r[5] == "av"); n_er = sum(1 for r in R if r[5] == "er")
        bons = sum(1 for r in R if r[1] == "ok"); total = max(len(R), 1)
        pct = round(bons * 100 / total); emo, phrase = humeur(pct)
        pbs = sorted([r for r in R if r[1] == "pb"], key=lambda r: r[5] != "er")
        self.score = (pct, bons, n_av, n_er, total)
        a, f = len(lignes(f"{C}/apt")), len(lignes(f"{C}/flatpak"))
        try: quand = il_y_a(os.path.getmtime(f"{C}/date"))
        except OSError: quand = "jamais vérifié"
        mode, rpm, tp = self.ventilo_etat()
        bats = self.batteries()
        dd = subprocess.run([f"{U}/SauvegardeConfig.sh", "derniere"], capture_output=True, text=True).stdout.strip()
        self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>{emo} {pct} %</span> · {a + f} mise(s) à jour"
                               + (f" · ventilo {mode} {rpm} RPM · {tp}" if os.path.exists(VM) else ""))
        # en-tête
        self.entete(["Santé et sauvegardes"], "Santé", "& sauvegardes", "SUPER+SHIFT+D")
        cmds = [r[4] for r in pbs if r[4]] + [x for x in extra if x not in [r[4] for r in pbs]]
        acts = [self.bouton("↻ Revérifier", lambda: (self.attente("🩺  Vérification de la config et des mises à jour…"), self.verifier(maj=True)), "chip",
                            tip="Refaire le bilan et recompter les mises à jour")]
        if cmds: acts.append(self.bouton("📋 Copier les commandes à faire", lambda: (subprocess.run(["wl-copy"], input="\n".join(cmds), text=True),
                                         lancer("notify-send", "-a", "Santé", "📋 Commandes copiées", "Colle-les dans un terminal"))))
        try:
            import json as _j, datetime as _d
            n = _j.load(open(os.path.expanduser("~/.cache/pomodoro/compte.json"))).get(_d.date.today().isoformat(), 0)
        except Exception: n = 0
        r = self.rangee(*acts); self._cartes = []
        self.centre.pack_start(r, False, False, 0)
        # chiffres
        self.chiffres([(emo, f"{pct} %", f"santé de la config · {bons} ✓ sur {total}"),
                       ("MAJ", a + f, f"{a} apt · {f} Flatpak" if a + f else "tout est à jour"),
                       ("BAT", " · ".join(f"{p} %" for _n, p in bats) or "—", " · ".join(nm for nm, _p in bats) or "batteries"),
                       ("PHOTO", il_y_a(int(dd)).replace("il y a ", "") if dd.isdigit() else "aucune", "dernière sauvegarde")])
        if n: self.centre.pack_start(self.lbl(f"🍅  ×{n} Pomodoro aujourd'hui", "astuce"), False, False, 0)
        # 01 familles
        self.etiq("État de la config · clic sur une famille = le détail")
        c = self.carte(1, f"{len(set(x[0] for x in R))} familles de vérifications", f"{bons} / {total}", True); self.c_cats = c
        cats = [k for k in ICONES if any(x[0] == k for x in R)] + [k for k in dict.fromkeys(x[0] for x in R) if k and k not in ICONES]
        for k in cats:
            rc = [x for x in R if x[0] == k]; n_ok = sum(1 for x in rc if x[1] != "pb"); p = round(n_ok * 100 / max(len(rc), 1))
            b = self.cls(Gtk.Button(), "lien"); l = Gtk.Box(spacing=12); b.add(l)
            nom = self.lbl(f"{ICONES.get(k, '•')}  {k}", "ct"); nom.set_size_request(150, -1); l.pack_start(nom, False, False, 0)
            l.pack_start(self.jauge(p), False, False, 0)
            l.pack_end(self.lbl(f"{n_ok}/{len(rc)}  {'✅' if n_ok == len(rc) else '⚠️'}", "meta"), False, False, 0)
            c.pack_start(b, False, False, 0)
            det = Gtk.Box(orientation=V, spacing=2); det.set_margin_start(26); det.set_no_show_all(True)
            for x in rc:
                det.pack_start(self.lbl(("✓  " if x[1] == "ok" else ("✗  " if x[5] == "er" else "!  ")) + x[2], "cd", wrap=True), False, False, 0)
            for w in det.get_children(): w.show()
            c.pack_start(det, False, False, 0)
            b.connect("clicked", lambda _b, d=det: d.set_visible(not d.get_visible()))
        self.centre.pack_start(self.fin(c), False, False, 0)
        # 02 problèmes · 03 journal
        cs = []
        c = self.carte(2, "⚠️ Ce qui fait baisser le score", f"{len(pbs)}" if pbs else "rien", bool(pbs))
        if not pbs: c.pack_start(self.lbl("Rien : toutes les vérifications sont bonnes.", "cd", wrap=True), False, False, 0)
        for x in pbs:
            c.pack_start(self.lbl(("❌  " if x[5] == "er" else "❕  ") + x[2], "ct", wrap=True), False, False, 0)
            if x[3]: c.pack_start(self.lbl(x[3], "cd", wrap=True), False, False, 0)
            if x[4]: c.pack_start(self.lbl("→ " + x[4], "meta", wrap=True, select=True), False, False, 0)
        cs.append(self.fin(c))
        J, sem = journal(5)
        c = self.carte(3, "🔧 Journal des réparations auto", f"{sem} cette semaine" if sem else "0 cette semaine", bool(sem))
        if J:
            for ts, cat, txt in J: c.pack_start(self.lbl(f"{time.strftime('%d/%m %H:%M', time.localtime(ts))}  ·  {txt}   ({cat})", "cd", wrap=True), False, False, 0)
        else: c.pack_start(self.lbl("Rien à réparer pour l'instant : quand la page répare quelque chose toute seule (droits, Waybar…), c'est noté ici.", "cd", wrap=True), False, False, 0)
        c.pack_start(self.rangee(self.bouton("📂 Voir tout le journal", self.voir_journal), self.bouton("🗑️ Vider", self.vider_journal)), False, False, 0)
        cs.append(self.fin(c))
        self.centre.pack_start(self.grille(cs, 300, meme_hauteur=False, colonnes=2), False, False, 0)
        # actions
        self.etiq("Actions")
        cs = []
        c = self.carte(4, "🔄 Mises à jour", str(a + f) if a + f else "à jour", bool(a + f), meta=f"VÉRIFIÉ {quand.upper()}")
        c.pack_start(self.lbl("✅  Tout est à jour" if a + f == 0 else f"{a + f} disponibles · {a} apt · {f} Flatpak", "cd"), False, False, 0)
        c.pack_start(self.rangee(*[self.bouton(t, lambda x=x: self.maj(None, x), *(("plein",) if acc and a + f else ("chip",)))
                                   for t, x, acc in (("⬆️ Tout mettre à jour", "maj-tout", True), ("📦 Flatpak seul", "maj-flatpak", False),
                                                     ("🔍 Liste", "menu", False), ("↻ Vérifier", "verifier", False))]), False, False, 0)
        cs.append(self.fin(c))
        c = self.carte(5, "🔬 SicaCheck", f"{pct} %", n_er == 0, meta=f"✓ {bons}  ! {n_av}  ✗ {n_er}")
        self.b_sica = self.bouton("↻ Vérifier", lambda: self.sicacheck_verifier(self.b_sica), tip="Refait le diagnostic en silence")
        c.pack_start(self.rangee(self.b_sica, self.bouton("🔍 Ouvrir le Diagnostic", lambda: lancer("python3", f"{U}/Diagnostic.py"), tip="Rapport complet (propose de réparer)"),
                                 self.bouton("🔧 Réparer les droits", self.reparer_droits, tip="Remet le droit d'exécution sur tous tes scripts"),
                                 self.bouton("🔍 Contrôler les raccourcis", lambda: lancer("python3", f"{U}/ControleRaccourcis.py"),
                                             tip="Vérifie que chaque raccourci appelle un script qui existe")), False, False, 0)
        cs.append(self.fin(c))
        c = self.carte(7, "🔋 Batteries")
        for nm, p in bats:
            l = Gtk.Box(spacing=8); l.pack_start(self.lbl(nm, "cd"), True, True, 0); l.pack_end(self.lbl(f"{p} %", "meta"), False, False, 0)
            l.pack_end(self.jauge(p), False, False, 0); c.pack_start(l, False, False, 0)
        if self.batt_txt: c.pack_start(self.lbl(self.batt_txt, "cd", wrap=True), False, False, 0)
        c.pack_start(self.rangee(self.bouton("⚡ Qui consomme ? · temps restant · usure", lambda: lancer("python3", f"{U}/Batteries.py"), "plein"),
                                 self.bouton("📈 Mémoriser la santé du jour", lambda: (subprocess.run(["python3", f"{U}/Batteries.py", "mesurer"], capture_output=True),
                                             subprocess.run(["notify-send", "-a", "Batteries", "📈 Santé des batteries mémorisée"])),
                                             tip="Une mesure par jour (usure et cycles), comparée aux suivantes")), False, False, 0)
        cs.append(self.fin(c))
        on = subprocess.run(["python3", f"{U}/Session.py", "etat"], capture_output=True, text=True).stdout.strip() == "oui"
        c = self.carte(8, "🧠 Session", "activée" if on else "coupée", on, meta="APPLIS SAUVEGARDÉES TOUTES LES 2 MIN ET À LA DÉCONNEXION, ROUVERTES À LA CONNEXION")
        def bascule(v, c=c):
            if v != (subprocess.run(["python3", f"{U}/Session.py", "etat"], capture_output=True, text=True).stdout.strip() == "oui"):
                subprocess.run(["python3", f"{U}/Session.py", "bascule"], capture_output=True)
            self.etat_carte(c, "activée" if v else "coupée", v)
        self.interrupteur(c, "Se souvenir de ma session", on, bascule)
        cs.append(self.fin(c))
        photos = [l.split("\t", 1) for l in subprocess.run([f"{U}/SauvegardeConfig.sh", "liste"], capture_output=True, text=True).stdout.splitlines() if "\t" in l]
        self.photos = [p[0] for p in photos]
        c = self.carte(9, "⏪ Remonter le temps", il_y_a(int(dd)).replace("il y a ", "") if dd.isdigit() else "aucune", dd.isdigit(),
                       meta="~/SAUVEGARDES-CONFIG · LISTE = LES 10 DERNIÈRES PHOTOS")
        combo = Gtk.ComboBoxText()
        for _p, _l in photos: _l = _l.replace("⏪ ", ""); combo.append_text(_l if len(_l) <= 38 else _l[:37] + "…")
        if photos: combo.set_active(0)
        for _c in combo.get_cells(): _c.set_property("ellipsize", Pango.EllipsizeMode.END)
        self.combo = combo; rang = Gtk.Box(spacing=6); rang.pack_start(combo, True, True, 0)
        rang.pack_start(self.bouton("📂", self.photo_dossier, "petit", tip="Ouvrir cette photo dans yazi"), False, False, 0); c.pack_start(rang, False, False, 0)
        c.pack_start(self.rangee(self.bouton("📸 Photo maintenant", self.photo, "plein"), self.bouton("⏪ Restaurer / voir ce point…", self.photo_point),
                                 self.bouton("🗂️ Tout le dossier", lambda: lancer("bash", "-c", f'source <(sed -n "/^ouvrir_dossier/,/^}}/p" "{U}/SauvegardeConfig.sh"); ouvrir_dossier "$HOME/Sauvegardes-config"'))), False, False, 0)
        cs.append(self.fin(c))
        em = subprocess.run([f"{U}/SauvegardeConfig.sh", "etat-maj"], capture_output=True, text=True).stdout.strip().split("|")
        if len(em) == 3 and em[0].isdigit():
            txt = f"Photo complète : {il_y_a(int(em[0]))} · Hyprland {em[1] or '?'}"
            if em[1] and em[2] and em[1] != em[2]: txt += f" → {em[2]} (MAJ faite)"
        else: txt = "Aucune photo : à faire juste avant de mettre Hyprland / KooL à jour"
        c = self.carte(10, "🛡️ Avant la MAJ Hyprland", meta="CONFIG COMPLÈTE + LISTE DES PAQUETS + VERSION · JAMAIS EFFACÉE TOUTE SEULE")
        c.pack_start(self.lbl(txt, "cd", wrap=True), False, False, 0)
        self.b_avant = self.bouton("🛡️ Photo complète avant la MAJ", lambda: self.avant_maj(self.b_avant), "plein"); c.pack_start(self.rangee(self.b_avant), False, False, 0)
        cs.append(self.fin(c))
        try: ek = subprocess.run(["bash", f"{U}/MajKool.sh", "etat"], capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception: ek = ""
        c = self.carte(11, "🛡️ Mise à jour KooL", meta="APRÈS « COPY.SH --UPGRADE » : REMET TES RÉGLAGES")
        c.pack_start(self.lbl(ek or "Après une mise à jour KooL, remet tes réglages.", "cd", wrap=True), False, False, 0)
        c.pack_start(self.rangee(*[self.bouton(t, lambda x=x: lancer("bash", f"{U}/MajKool.sh", "fenetre", x), *(("plein",) if acc else ("chip",)))
                                   for t, x, acc in (("🔁 Réparer après la MAJ", "apres", True), ("📋 Ce qui a changé", "rapport", False),
                                                     ("🟡 Comparer", "comparer", False), ("🧹 Nettoyer", "nettoyer", False))]), False, False, 0)
        cs.append(self.fin(c))
        # 12 · 💾 disque de sauvegarde (Borg, SSD externe chiffré) — ajouté le 12/12
        SV = f"{U}/Sauvegarde.sh"
        try: der = int(open(os.path.expanduser("~/.local/state/sauvegarde-derniere")).read().strip())
        except Exception: der = 0
        monte = os.path.ismount(f"/media/{os.environ.get('USER', 'hote')}/sauvegardes")
        branche = os.path.exists("/dev/disk/by-uuid/9ec0d0de-5919-4366-ba6c-3be76d006645")
        recent = der and time.time() - der < 7 * 86400
        etat_ssd = "ouvert" if monte else ("branché, verrouillé" if branche else "débranché")
        c = self.carte(12, "💾 Disque de sauvegarde", il_y_a(der).replace("il y a ", "") if der else "jamais", bool(recent),
                       meta="SSD EXTERNE CHIFFRÉ · TA CONFIG ET TES FICHIERS (SANS VIDÉOS NI MUSIQUE) · 7 J · 4 SEM · 6 MOIS")
        info = f"SSD : {etat_ssd}"
        if monte:
            info += " · " + subprocess.run([SV, "etat"], capture_output=True, text=True).stdout.strip()
        if not recent: info += "\n⚠️ Plus de 7 jours sans sauvegarde : branche le SSD." if der else "\n⚠️ Aucune sauvegarde encore."
        c.pack_start(self.lbl(info, "cd", wrap=True), False, False, 0)
        c.pack_start(self.rangee(self.bouton("💾 Sauvegarder maintenant", lambda: lancer("bash", SV, "ouvrir"), "plein"),
                                 self.bouton("🔎 Restaurer un fichier", lambda: lancer("bash", SV, "restaurer")),
                                 self.bouton("⏏ Éjecter", lambda: lancer("bash", SV, "ejecter"), "chip")), False, False, 0)
        cs.append(self.fin(c))
        self.centre.pack_start(self.grille(cs, 300, meme_hauteur=False, colonnes=2), False, False, 0)
        self.console(r, pct, a + f, bats)
        self.centre.show_all(); return False

    # ── style « console + tableau » (maquette validée le 12/12 : https://claude.ai/artifact/1mRG7xi2nvov2tAauLz32h) ──
    NEUTRES = {3, 7, 8, 10, 11}      # cartes sans « bon / pas bon »
    INVERSES = {2, 4}                # cartes où « actif » veut dire « il y a quelque chose à faire »

    def carte(self, n, titre, etat=None, actif=True, meta=""):
        c = super().carte(n, titre, etat, actif, meta); c.n, c.titre, c.actif = n, titre, actif
        if hasattr(self, "_cartes"): self._cartes.append(c)
        return c

    def etat_carte(self, c, texte, actif=True):
        super().etat_carte(c, texte, actif); c.actif = actif
        if getattr(c, "maj_ligne", None): c.maj_ligne()

    def historique(self, pct):
        import json, datetime
        f = os.path.expanduser("~/.local/state/sante-historique.json")
        try: h = json.load(open(f))
        except Exception: h = {}
        h[datetime.date.today().isoformat()] = pct
        h = dict(sorted(h.items())[-30:])
        try: json.dump(h, open(f, "w"))
        except OSError: pass
        jours = [(datetime.date.today() - datetime.timedelta(days=i)) for i in range(6, -1, -1)]
        return [(j.strftime("%a")[:3], h.get(j.isoformat())) for j in jours]

    def console(self, acts, pct, nmaj, bats):
        OK, AV = "#5cff9d", "#ffc857"
        for w in (self.geant, self.kanji): w.hide(); w.set_no_show_all(True)
        self.centre.set_margin_end(0)
        cartes = sorted(self._cartes, key=lambda c: c.n or 0)
        for w in cartes + [acts]:
            if w.get_parent(): w.get_parent().remove(w)
        for w in self.centre.get_children(): w.destroy()
        # 1) haut : 4 gros chiffres + santé des 7 derniers jours
        try: der = int(open(os.path.expanduser("~/.local/state/sauvegarde-derniere")).read().strip())
        except Exception: der = 0
        vieux = not der or time.time() - der > 7 * 86400
        haut = Gtk.Box(spacing=14); self.centre.pack_start(haut, False, False, 0)
        ch = Gtk.Box(spacing=8, homogeneous=True); haut.pack_start(ch, True, True, 0)
        for val, lib, col in ((f"{pct} %", "santé", OK if pct >= 90 else AV), (str(nmaj), "mises à jour", AV if nmaj else OK),
                              (" · ".join(str(p) for _n, p in bats) + " %" if bats else "—", "batteries", "#ffffff"),
                              (il_y_a(der).replace("il y a ", "") if der else "jamais", "sauvegarde", AV if vieux else OK)):
            b = self.cls(Gtk.Box(orientation=V, spacing=2), "con-chiffre")
            v = self.lbl("", "con-gros"); v.set_markup(f"<span foreground='{col}'>{GLib.markup_escape_text(val)}</span>"); v.set_ellipsize(Pango.EllipsizeMode.END)
            b.pack_start(v, False, False, 0); b.pack_start(self.lbl(lib, "con-petit"), False, False, 0); ch.pack_start(b, True, True, 0)
        hist = self.historique(pct)
        da = Gtk.DrawingArea(); da.set_size_request(250, 74); haut.pack_start(da, False, False, 0)
        def dessiner(w, cr):
            W, Hh = w.get_allocated_width(), w.get_allocated_height(); n = len(hist); g = 6; bw = (W - g * (n - 1)) / n; hb = Hh - 16
            for i, (j, v) in enumerate(hist):
                x = i * (bw + g)
                if v is None: cr.set_source_rgba(1, 1, 1, .08); h = 4
                else:
                    cr.set_source_rgba(*((.36, 1, .62, .85) if v >= 90 else (1, .78, .34, .9))); h = max(4, hb * v / 100)
                cr.rectangle(x, hb - h, bw, h); cr.fill()
                cr.set_source_rgba(.44, .47, .59, 1); cr.select_font_face("JetBrainsMono Nerd Font"); cr.set_font_size(10)
                e = cr.text_extents(j); cr.move_to(x + (bw - e.width) / 2, Hh - 2); cr.show_text(j)
        da.connect("draw", dessiner); da.set_tooltip_text("Santé de la config, 7 derniers jours (gris = page pas ouverte ce jour-là)")
        self.centre.pack_start(acts, False, False, 0)
        # 2) bas : arborescence à gauche, détail de la ligne choisie à droite
        bas = Gtk.Box(spacing=0); self.centre.pack_start(bas, True, True, 0)
        gauche = self.cls(Gtk.Box(orientation=V, spacing=4), "con-gauche"); bas.pack_start(gauche, True, True, 0)
        inv = self.lbl("", "con-ligne"); inv.set_markup(f"<span foreground='{self.ACC}'>sica ❯</span> sante --tout"); gauche.pack_start(inv, False, False, 0)
        lb = Gtk.ListBox(); self.cls(lb, "con-arbre"); gauche.pack_start(lb, False, False, 0)
        pile = Gtk.Stack(); pile.set_transition_type(Gtk.StackTransitionType.CROSSFADE); pile.set_transition_duration(120)
        droite = self.cls(Gtk.Box(orientation=V), "con-droite"); droite.set_size_request(430, -1); droite.pack_start(pile, False, False, 0)
        bas.pack_start(droite, False, False, 0)
        for i, c in enumerate(cartes):
            row = Gtk.ListBoxRow(); l = Gtk.Box(spacing=8); row.add(l)
            l.pack_start(self.lbl("└──" if i == len(cartes) - 1 else "├──", "con-trait"), False, False, 0)
            sig = self.lbl("", "con-ligne"); l.pack_start(sig, False, False, 0)
            nom = self.lbl(c.titre, "con-ligne"); nom.set_ellipsize(Pango.EllipsizeMode.END); l.pack_start(nom, True, True, 0)
            val = self.lbl("", "con-val"); l.pack_end(val, False, False, 0)
            def maj(c=c, sig=sig, val=val):
                t = c.etat.get_text().lstrip("●○ ").strip()
                alerte = False if c.n in self.NEUTRES else (c.actif if c.n in self.INVERSES else not c.actif)
                sig.set_markup(f"<span foreground='{AV if alerte else OK}'>{'!' if alerte else '✓'}</span>"); val.set_text(t)
            c.maj_ligne = maj; maj()
            pile.add_named(c, str(i)); row.carte = c; lb.add(row)
        lb.connect("row-selected", lambda _l, r: r and pile.set_visible_child_name(str(r.get_index())))
        def action(_l, r):        # Entrée = le bouton principal de la carte
            bs = []
            def cherche(w):
                if isinstance(w, Gtk.Button): bs.append(w)
                elif isinstance(w, Gtk.Container): w.foreach(cherche)
            cherche(r.carte)
            pl = [b for b in bs if b.get_style_context().has_class("plein")]
            if pl or bs: (pl or bs)[0].clicked()
        lb.connect("row-activated", action)
        premier = next((i for i, c in enumerate(cartes) if c.n == 2 and c.actif), 0)   # s'il y a un problème, on l'ouvre direct
        self.centre.pack_start(self.lbl("↑ ↓ choisir une ligne · Entrée = l'action principale · Échap = fermer", "con-pied"), False, False, 0)
        def choisir():   # après show_all, sinon la pile garde la 1re carte
            r = lb.get_row_at_index(premier); lb.select_row(r); pile.set_visible_child_name(str(premier)); r.grab_focus(); return False
        GLib.idle_add(choisir)
        if not getattr(self, "_css_con", False):
            self._css_con = True; p = Gtk.CssProvider(); A = self.ACC
            p.load_from_data(f"""
.con-chiffre {{ background-color: #0c1019; border: 1px solid alpha(#ffffff,0.06); border-radius: 10px; padding: 10px 12px; }}
.con-gros {{ font-family: "JetBrainsMono Nerd Font"; font-weight: 800; font-size: 24px; }}
.con-petit, .con-pied {{ color: #6f7896; font-size: 11px; font-family: "JetBrainsMono Nerd Font"; }}
.con-gauche {{ border-right: 1px solid alpha(#ffffff,0.06); padding-right: 12px; }}
.con-droite {{ padding-left: 14px; }}
list.con-arbre, list.con-arbre row {{ background-color: transparent; }}
list.con-arbre row {{ border-radius: 6px; padding: 2px 6px; }}
list.con-arbre row:selected {{ background-color: alpha({A},0.16); }}
list.con-arbre row:selected label {{ color: #ffffff; }}
.con-ligne, .con-trait, .con-val {{ font-family: "JetBrainsMono Nerd Font"; font-size: 13px; color: #d6dcf0; }}
.con-trait, .con-val {{ color: #6f7896; }}
""".encode())
            Gtk.StyleContext.add_provider_for_screen(self.get_screen(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)

    def ventilo_etat(self):
        try: mode = open("/etc/thinkfan-modes/actuel").read().strip()
        except OSError: mode = "auto"
        rpm = tp = "?"
        try:
            for l in subprocess.run(["sensors"], capture_output=True, text=True, timeout=3).stdout.splitlines():
                if l.startswith("fan1"): rpm = l.split()[1]
                elif l.startswith("Package"): tp = l.split()[3].lstrip("+")
        except Exception: pass
        return mode, rpm, tp

    def batteries(self):
        """[(nom, %)] + self.batt_txt (état et usure) via Batteries.py"""
        self.batt_txt = ""; out = []
        try:
            import importlib.util as _iu
            sp = _iu.spec_from_file_location("batt_sante", f"{U}/Batteries.py"); bm = _iu.module_from_spec(sp); sp.loader.exec_module(bm)
            bd = bm.lire_tout()
            out = [(b["etiquette"].split(" (")[0], round(b["pct"])) for b in bd["bats"] if b["pct"] is not None]
            us = "  ·  ".join("%s : usure %d %%" % (b["nom"], round(b["usure"])) for b in bd["bats"] if b["usure"] is not None)
            self.batt_txt = bm.etat_phrase(bd) + (("\n" + us) if us else "")
        except Exception: pass
        return out

    def reparer_droits(self):
        subprocess.run(["bash", "-c", "U=~/.config/hypr/UserScripts; chmod +x $U/*.sh $U/*.py $U/demos/*.sh $U/demos/clips/*.sh $U/agenda/*.py $U/series/*.sh ~/.config/hypr/scripts/*.sh 2>/dev/null"])
        lancer("notify-send", "-a", "Santé", "🔧 Droits réparés", "Tous les scripts sont de nouveau exécutables")

    def maj(self, _b, cmd):
        if cmd == "verifier":
            lancer("notify-send", "-a", "Mises à jour", "-t", "2000", "↻ Vérification des mises à jour…")
            def run():
                subprocess.run([f"{U}/MisesAJour.sh", "verifier", "dire"]); GLib.idle_add(self.verifier)
            threading.Thread(target=run, daemon=True).start(); return
        lancer(f"{U}/MisesAJour.sh", cmd)


    def sicacheck_verifier(self, b):
        b.set_sensitive(False); b.set_label("🔬  Vérification…")
        lancer("notify-send", "-a", "SicaCheck", "-t", "2000", "🔬 Vérification de la config…")
        def run():
            r = subprocess.run(["bash", f"{U}/SicaCheck.sh", "court"], capture_output=True, text=True).stdout.strip()
            subprocess.run(["notify-send", "-a", "SicaCheck", "🔬 SicaCheck", r or "terminé"])
            GLib.idle_add(self.verifier)
        threading.Thread(target=run, daemon=True).start()

    def avant_maj(self, b):
        b.set_sensitive(False); b.set_label("🛡️  Photo en cours…")
        def run():
            subprocess.run([f"{U}/SauvegardeConfig.sh", "avantmaj"]); GLib.idle_add(self.verifier)
        threading.Thread(target=run, daemon=True).start()

    def photo_dossier(self, *_):
        i = self.combo.get_active()
        if 0 <= i < len(self.photos): lancer("bash", "-c", f'source <(sed -n "/^ouvrir_dossier/,/^}}/p" "{U}/SauvegardeConfig.sh"); ouvrir_dossier "$1"', "_", self.photos[i])

    def photo_point(self, *_):
        i = self.combo.get_active()
        if 0 <= i < len(self.photos): lancer("bash", f"{U}/SauvegardeConfig.sh", "point", self.photos[i])

    def voir_journal(self, *_):
        KB = os.path.expanduser("~/.local/kitty.app/bin/kitty")
        if not os.path.exists(KB): KB = "kitty"
        cmd = ("tac ~/.cache/sante/reparations.log 2>/dev/null | while IFS=$'\\t' read -r t c m; do "
               "printf '%s  ·  %s  (%s)\\n' \"$(date -d @$t '+%d/%m/%Y %H:%M')\" \"$m\" \"$c\"; done | less -R")
        lancer(KB, "--class", "journal-sante", "-e", "bash", "-c", cmd)

    def vider_journal(self, *_):
        try: open(JOURNAL, "w").close()
        except OSError: pass
        self.attente("🩺  Vérification de la config…"); self.verifier()

    def photo(self, *_):
        def run():
            subprocess.run([f"{U}/SauvegardeConfig.sh", "photo", "force"])
            subprocess.run(["notify-send", "-a", "Remonter le temps", "📸 Photo de la config prise"]); GLib.idle_add(self.verifier)
        threading.Thread(target=run, daemon=True).start()


if __name__ == "__main__":
    Sante(); Gtk.main()
