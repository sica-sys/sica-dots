#!/usr/bin/env python3
"""🌐 Traduire : la fenêtre de Super+Ctrl+T (style HUD du Bureau), maquette validée le 18/11.
   Original et traduction côte à côte · 10 langues · ⇄ inverser · moteur « en ligne » (translate-shell : Google, puis Bing)
   ou « IA locale » (Ollama, rien ne sort du PC) · traduction copiée toute seule · 🔊 écouter (en ligne) · OCR · historique.
     TraduirePoste.py            → traduit le texte surligné (sinon le presse-papiers)
     TraduirePoste.py --ocr      → encadrer une zone de l'écran, puis traduire
     TraduirePoste.py "texte"    → traduit ce texte
   Historique (10 dernières) : ~/.local/share/traduire/historique.json · journal : ~/.cache/texte.log (comme Texte.sh). Re-lancer = fermer."""
import os, sys, json, time, threading, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("traduire-poste"): sys.exit(0)
from gi.repository import GLib
GLib.set_prgname("traduire-sica")
from HudFenetre import Hud, Gtk, Pango, V

HIST = os.path.expanduser("~/.local/share/traduire/historique.json"); LOG = os.path.expanduser("~/.cache/texte.log")
CONF = os.path.expanduser("~/.local/share/traduire/moteur")
LANGUES = [("fr", "🇫🇷 français"), ("en", "🇬🇧 anglais"), ("es", "🇪🇸 espagnol"), ("de", "🇩🇪 allemand"), ("it", "🇮🇹 italien"),
           ("pt", "🇵🇹 portugais"), ("ar", "🇸🇦 arabe"), ("zh-CN", "🇨🇳 chinois"), ("ja", "🇯🇵 japonais"), ("ru", "🇷🇺 russe")]
NOM = dict(LANGUES)


def presse(primaire=True):
    for a in ((["wl-paste", "--primary", "--no-newline"],) if primaire else ()) + (["wl-paste", "--no-newline"],):
        try:
            t = subprocess.run(a, capture_output=True, text=True, timeout=3).stdout.strip()
            if t: return t
        except Exception: pass
    return ""


def journal(src, cible, n, ok, moteur):
    try:
        with open(LOG, "a") as f: f.write(f"{time.strftime('%d/%m %H:%M:%S')}  {src or '?'} → {cible}  {n} caractères  {'OK' if ok else 'ÉCHEC'}  ({moteur}, fenêtre)\n")
    except OSError: pass


def detecter(t):
    try:
        o = subprocess.run(["trans", "-no-ansi", "-identify", "--", t[:500]], capture_output=True, text=True, timeout=15).stdout
        for l in o.splitlines():
            if l.startswith("Code"): return l.split()[-1]
    except Exception: pass
    return ""


def en_ligne(t, src, cible):
    for e in ("google", "google", "bing"):         # le service refuse parfois une demande trop rapprochée : on réessaie
        try:
            r = subprocess.run(["trans", "-no-ansi", "-brief", "-no-autocorrect", "-e", e] + (["-s", src] if src else []) + ["-t", cible, "--", t],
                               capture_output=True, text=True, timeout=40).stdout.strip()
            if r: return r
        except Exception: pass
        time.sleep(1)
    return ""


def ia_locale(t, cible):
    import IA
    if not IA.ollama_pret(): raise RuntimeError("Ollama ne répond pas")
    nom = NOM.get(cible, cible).split(" ", 1)[-1]
    consigne = f"Traduis ce texte en {nom}, de façon naturelle et fidèle." + IA.SEUL + "\n\n" + IA.couper(t)
    return IA.nettoyer(IA.discuter([{"role": "user", "content": consigne}], IA.modele(), lambda _t: None)).strip()


def ocr():
    try:
        z = subprocess.run(["slurp"], capture_output=True, text=True).stdout.strip()
        if not z: return ""
        img = tempfile.mktemp(suffix=".png")
        if subprocess.run(["grim", "-g", z, "-s", "2", img]).returncode != 0: subprocess.run(["grim", "-g", z, img])
        langs = "fra+eng" if "fra" in subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout.split() else "eng"
        t = subprocess.run(["tesseract", img, "-", "-l", langs, "--psm", "6"], capture_output=True, text=True).stdout
        os.remove(img); return "\n".join(l.rstrip() for l in t.splitlines()).strip()
    except Exception: return ""


class Poste(Hud):
    def __init__(self, texte):
        super().__init__("Traduire", "TRAD", "翻訳", aide="outils", taille=(1000, 720))
        self.src = ""; self.cible = "fr"; self.en_cours = False
        try: self.moteur = open(CONF).read().strip() or "ligne"
        except OSError: self.moteur = "ligne"
        h = self.entete(["Outils", "Texte et traduction"], "Traduire", "", "SUPER+CTRL+T · SUPER+ALT+T")
        self.centre.pack_start(self.rangee(self.bouton("🔤 Lire une zone et la traduire", self.faire_ocr),
                                           self.bouton("🔤 Lire une zone → copier (sans traduire)", lambda: self.faire_ocr(traduire=False)),
                                           self.bouton("📋 Coller le presse-papiers", lambda: self.mettre(presse(False))),
                                           self.bouton("🎨 Texte stylé ↗", lambda: subprocess.Popen(["python3", os.path.join(HERE, "TexteStyle.py")] + ([self.texte_orig()[:200]] if self.texte_orig() else []),
                                                                                                    start_new_session=True), tip="Lettres spéciales, emoji, ASCII art (avec le texte de gauche)")), False, False, 0)
        self.etiq("Moteur")
        self.centre.pack_start(self.chips([("ligne", "🌐 En ligne · Google, rapide"), ("ia", "🤖 IA locale · hors ligne, privé")], self.moteur, self.choisir_moteur), False, False, 0)
        self.note = self.lbl("", "attention", wrap=True); self.centre.pack_start(self.note, False, False, 0)
        # original | ⇄ | traduction
        duo = Gtk.Box(spacing=10, homogeneous=False); self.centre.pack_start(duo, False, False, 0)
        c1 = self.carte(1, "Original"); self.c1 = c1
        self.orig = Gtk.TextView(); self.orig.set_wrap_mode(Gtk.WrapMode.WORD_CHAR); self.cls(self.orig, "champ")
        s1 = Gtk.ScrolledWindow(); s1.set_min_content_height(170); s1.add(self.orig); c1.pack_start(self.cls(s1, "champ-cadre"), True, True, 0)
        self.info1 = self.lbl("", "meta"); c1.pack_start(self.info1, False, False, 0)
        c1.pack_start(self.rangee(self.bouton("🌐 Traduire  (Ctrl+Entrée)", self.traduire, "plein"), self.bouton("📋 Copier l'original", lambda: self.copier(self.texte_orig()))), False, False, 0)
        duo.pack_start(c1, True, True, 0)
        inv = self.bouton("⇄", self.inverser, "petit", tip="Inverser les langues"); inv.set_valign(Gtk.Align.CENTER); duo.pack_start(inv, False, False, 0)
        c2 = self.carte(2, "Traduction"); self.c2 = c2
        self.trad = self.lbl("", "reponse-txt", wrap=True, select=True); self.trad.set_valign(Gtk.Align.START)
        s2 = Gtk.ScrolledWindow(); s2.set_min_content_height(170); s2.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); s2.add(self.trad)
        c2.pack_start(self.cls(s2, "champ-cadre"), True, True, 0)
        self.info2 = self.lbl("", "meta"); c2.pack_start(self.info2, False, False, 0)
        self.b_ecouter = self.bouton("🔊 Écouter", self.ecouter, tip="Lecture à voix haute (service en ligne)")
        c2.pack_start(self.rangee(self.bouton("📋 Copier la traduction", lambda: self.copier(self.trad.get_text()), "plein"), self.b_ecouter), False, False, 0)
        duo.pack_start(c2, True, True, 0)
        self.etiq("Traduire en")
        self.puces = self.chips(LANGUES, self.cible, self.choisir_cible); self.centre.pack_start(self.puces, False, False, 0)
        self.etiq("Dernières traductions · clic = la rouvrir")
        self.hist_boite = Gtk.Box(orientation=V, spacing=4); self.centre.pack_start(self.hist_boite, False, False, 0)
        self.centre.pack_start(self.lbl("Sans choix de langue : français → anglais, toute autre langue → français. La traduction est copiée toute seule (colle avec Ctrl+V).",
                                        "attention", wrap=True), False, False, 0)
        self.connect("key-press-event", self.touche)
        self.choisir_moteur(self.moteur, sauver=False); self.remplir_hist(); self.show_all()
        if texte == "--ocr": GLib.timeout_add(300, lambda: (self.faire_ocr(), False)[1])
        elif texte == "--ocr-copie": GLib.timeout_add(300, lambda: (self.faire_ocr(traduire=False), False)[1])
        elif texte: self.mettre(texte)
        else: self.statut.set_text("STATUS: PRÊT · surligne un texte puis Super+Ctrl+T, ou écris / colle à gauche")

    # ── outils ──
    def texte_orig(self):
        b = self.orig.get_buffer(); return b.get_text(b.get_start_iter(), b.get_end_iter(), False).strip()
    def copier(self, t):
        if t: subprocess.run(["wl-copy"], input=t, text=True)
    def mettre(self, t, auto=True):
        if not t: return
        self.orig.get_buffer().set_text(t); self.src = ""; self.cible_auto = True
        if auto: self.traduire()
    def touche(self, _w, e):
        from gi.repository import Gdk
        if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and e.state & Gdk.ModifierType.CONTROL_MASK: self.traduire(); return True
        return False
    def choisir_moteur(self, m, sauver=True):
        self.moteur = m
        if sauver:
            os.makedirs(os.path.dirname(CONF), exist_ok=True); open(CONF, "w").write(m)
        self.note.set_markup("<b>IA locale</b> : rien ne sort du PC, plus lent (quelques secondes) et un peu moins précis." if m == "ia" else
                             "<b>En ligne</b> : le texte est envoyé à Google (ou Bing si Google refuse). Pour un texte perso ou un mot de passe, choisis l'IA locale.")
        self.b_ecouter.set_sensitive(m == "ligne")
    def choisir_cible(self, v): self.cible = v; self.cible_auto = False; self.traduire()
    def inverser(self):
        t = self.trad.get_text()
        if not t or self.en_cours: return
        ancienne = self.src or ""; self.orig.get_buffer().set_text(t); self.src = self.cible
        if ancienne: self.cible = ancienne; self.cible_auto = False; self.puces.choisir(ancienne)
        self.traduire()
    def faire_ocr(self, traduire=True):
        self.statut.set_text("STATUS: ENCADRE LA ZONE À LIRE…"); self.hide()
        def montrer(t):
            self.show()
            if not t: self.statut.set_text("STATUS: AUCUN TEXTE TROUVÉ DANS LA ZONE")
            elif traduire: self.mettre(t)
            else:
                self.mettre(t, auto=False); self.copier(t)
                self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>TEXTE LU</span> · {len(t.split())} mots · copié, colle avec Ctrl+V")
            return False
        def travail():
            t = ocr(); GLib.idle_add(montrer, t)
        threading.Thread(target=travail, daemon=True).start()
    def ecouter(self):
        """🔊 lecture à voix haute. Le service de voix en ligne refuse les textes de plus de ~200 caractères
        (il renvoie un mp3 cassé, donc rien ne se lisait) : on découpe par phrase, on télécharge chaque
        morceau, puis mpv les lit à la suite. Un 2e clic pendant la lecture = arrêter. (corrigé le 23/11)"""
        lecture = getattr(self, "lecture", None)
        if lecture and lecture.poll() is None:
            lecture.terminate(); return
        t = self.trad.get_text().strip()
        if not t or t.startswith("⚠️"): return
        self.b_ecouter.set_label("⏳ Préparation…"); self.b_ecouter.set_sensitive(False)
        cible = self.cible

        def morceaux(s, n=180):
            out, cur = [], ""
            for mot in s.replace("\n", " ").split(" "):
                if cur and len(cur) + 1 + len(mot) > n:
                    out.append(cur); cur = mot
                else:
                    cur = (cur + " " + mot).strip()
                if cur.endswith((".", "!", "?", ";", ":")) and len(cur) > n * .5:
                    out.append(cur); cur = ""
            if cur: out.append(cur)
            return out

        def travail():
            d = tempfile.mkdtemp(prefix="traduire-voix-"); fichiers = []
            for i, m in enumerate(morceaux(t[:2000])):
                f = os.path.join(d, f"{i:02d}.mp3")
                try:
                    subprocess.run(["trans", "-no-translate", "-s", cible, "-download-audio-as", f, "--", m],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
                except subprocess.TimeoutExpired:
                    pass
                if os.path.exists(f) and os.path.getsize(f) > 1500: fichiers.append(f)
            GLib.idle_add(jouer, fichiers, d)

        def jouer(fichiers, d):
            self.b_ecouter.set_sensitive(True)
            if not fichiers:
                self.b_ecouter.set_label("🔊 Écouter"); self.statut.set_text("STATUS: VOIX INDISPONIBLE (HORS LIGNE ?)")
                import shutil; shutil.rmtree(d, ignore_errors=True); return False
            self.lecture = subprocess.Popen(["mpv", "--no-video", "--really-quiet", "--no-ytdl", *fichiers],
                                            start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.b_ecouter.set_label("⏹ Arrêter")

            def fin():
                if self.lecture.poll() is None: return True
                self.b_ecouter.set_label("🔊 Écouter")
                import shutil; shutil.rmtree(d, ignore_errors=True); return False
            GLib.timeout_add(400, fin)
            return False
        threading.Thread(target=travail, daemon=True).start()

    # ── traduction ──
    def traduire(self):
        t = self.texte_orig()
        if not t or self.en_cours: return
        self.en_cours = True; moteur = self.moteur; auto = getattr(self, "cible_auto", True)
        self.statut.set_text("STATUS: TRADUCTION…"); self.etat_carte(self.c2, "en cours…", True)
        self.info1.set_text(f"{len(t)} CARACTÈRES")
        def travail():
            src = self.src or (detecter(t) if moteur == "ligne" else "")
            cible = ("en" if src == "fr" else "fr") if auto else self.cible
            err = ""
            try: r = en_ligne(t, src, cible) if moteur == "ligne" else ia_locale(t, cible)
            except Exception as e: r = ""; err = str(e)
            journal(src, cible, len(t), bool(r), moteur)
            GLib.idle_add(self.fini, t, r, src, cible, err, moteur)
        threading.Thread(target=travail, daemon=True).start()
    def fini(self, t, r, src, cible, err, moteur):
        self.en_cours = False; self.src = src; self.cible = cible; self.puces.choisir(cible)
        self.etat_carte(self.c1, (NOM.get(src, src) + " · détecté").upper() if src else "langue auto", True)
        if not r:
            self.trad.set_text("⚠️ " + (err or "Le service en ligne n'a pas répondu. Réessaie, ou choisis 🤖 IA locale. Détails : ~/.cache/texte.log"))
            self.etat_carte(self.c2, "échec", False); self.statut.set_text("STATUS: ÉCHEC"); return False
        self.trad.set_text(r); self.copier(r)
        self.etat_carte(self.c2, NOM.get(cible, cible).upper(), True)
        self.info2.set_text(f"{'GOOGLE / BING' if moteur == 'ligne' else 'IA LOCALE'} · COPIÉE, COLLE AVEC CTRL+V")
        self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>TRADUIT</span> · {GLib.markup_escape_text(NOM.get(src, src or 'auto'))} → {GLib.markup_escape_text(NOM.get(cible, cible))} · déjà copié")
        self.noter_hist(t, r, src, cible); return False

    # ── historique ──
    def lire_hist(self):
        try: return json.load(open(HIST))
        except Exception: return []
    def noter_hist(self, t, r, src, cible):
        h = [x for x in self.lire_hist() if x.get("t") != t][:9]
        h.insert(0, {"t": t[:2000], "r": r[:2000], "src": src, "cible": cible, "quand": time.time()})
        os.makedirs(os.path.dirname(HIST), exist_ok=True); json.dump(h, open(HIST, "w"), ensure_ascii=False); self.remplir_hist()
    def remplir_hist(self):
        for c in self.hist_boite.get_children(): c.destroy()
        h = self.lire_hist()[:5]
        if not h: self.hist_boite.pack_start(self.lbl("Rien pour l'instant.", "cd"), False, False, 0)
        for x in h:
            q = x.get("quand", 0); quand = time.strftime("%H:%M", time.localtime(q)) if time.time() - q < 86400 else time.strftime("%d/%m", time.localtime(q))
            b = self.cls(Gtk.Button(), "chip"); l = Gtk.Box(spacing=10); b.add(l)
            l.pack_start(self.lbl(quand, "meta"), False, False, 0)
            tt = self.lbl(x.get("t", "").replace("\n", " "), "cd"); tt.set_ellipsize(Pango.EllipsizeMode.END); l.pack_start(tt, True, True, 0)
            l.pack_end(self.lbl(f"{(x.get('src') or '?').upper()} → {x.get('cible', '').upper()}", "meta"), False, False, 0)
            b.connect("clicked", lambda _b, x=x: self.rouvrir(x)); self.hist_boite.pack_start(b, False, False, 0)
        self.hist_boite.show_all()
    def rouvrir(self, x):
        self.orig.get_buffer().set_text(x.get("t", "")); self.trad.set_text(x.get("r", "")); self.src = x.get("src", ""); self.cible = x.get("cible", "fr")
        self.puces.choisir(self.cible); self.copier(x.get("r", ""))


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    Poste("" if a == "--vide" else (a or presse(True))); Gtk.main()
