#!/usr/bin/env python3
"""🌐 Traduire : la fenêtre de Super+Ctrl+T — style « miroir » (maquette validée le 12/12 : https://claude.ai/artifact/Evprhjxegr6gdAx9hJvFuD).
   Original à gauche (traduit en direct quand tu t'arrêtes d'écrire, moteur en ligne) · molette de langues au milieu (Alt+↑ ↓)
   · traduction à droite · en bas : dernières traductions (Ctrl+↑ ↓) et derniers textes copiés (Alt+1…5, mots de passe masqués).
   Clavier : Ctrl+Entrée traduire · Ctrl+I inverser · Ctrl+L écouter · Ctrl+M moteur · Ctrl+O lire une zone · Ctrl+Maj+O lire → copier · Ctrl+S 🎨 texte stylé · Échap fermer.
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
           ("pt", "🇵🇹 portugais"), ("ar", "🇸🇦 arabe"), ("zh-CN", "🇨🇳 chinois"), ("ja", "🇯🇵 japonais"), ("ru", "🇷🇺 russe"),
           ("ko", "🇰🇷 coréen"), ("nl", "🇳🇱 néerlandais"), ("pl", "🇵🇱 polonais"), ("tr", "🇹🇷 turc"), ("uk", "🇺🇦 ukrainien"),
           ("ro", "🇷🇴 roumain"), ("el", "🇬🇷 grec"), ("sv", "🇸🇪 suédois"), ("hi", "🇮🇳 hindi"), ("vi", "🇻🇳 vietnamien"),
           ("id", "🇮🇩 indonésien"), ("sw", "🇰🇪 swahili"), ("bm", "🇲🇱 bambara"), ("wo", "🇸🇳 wolof"), ("he", "🇮🇱 hébreu"), ("fa", "🇮🇷 persan")]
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


def copies_recents(n=5):
    """derniers textes copiés (cliphist), SANS ce qui ressemble à un mot de passe, un identifiant ou un lien :
    on ne garde que les vraies phrases (au moins 3 mots). Rien n'est envoyé tant que tu ne choisis pas."""
    try: L = subprocess.run(["cliphist", "list"], capture_output=True, timeout=3).stdout.decode("utf-8", "replace").splitlines()   # un caractère cassé ne doit pas tout vider
    except Exception: return []
    out = []
    for l in L[:80]:
        idx, _, t = l.partition("\t"); t = t.strip()
        if not t or "[[ binary" in t or len(t.split()) < 3 or t.startswith(("http", "/", "~")): continue
        if any(x.get("apercu") == t for x in out): continue
        out.append({"id": idx, "apercu": t})
        if len(out) >= n: break
    return out


class Poste(Hud):
    OK = "#5cff9d"

    def __init__(self, texte):
        super().__init__("Traduire", "TRAD", "翻訳", aide="outils", taille=(1040, 680))
        for w in (self.geant, self.kanji): w.set_no_show_all(True); w.hide()
        self.defile.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER); self.centre.set_margin_end(0); self.centre.set_spacing(0)
        self.centre.set_border_width(0)
        self.src = ""; self.cible = "fr"; self.cible_auto = True; self.en_cours = False; self.minuteur = None; self.i_hist = -1
        try: self.moteur = open(CONF).read().strip() or "ligne"
        except OSError: self.moteur = "ligne"
        A = self.ACC
        from gi.repository import Gdk
        p = Gtk.CssProvider(); p.load_from_data(f"""
.mi-t {{ font-family: "JetBrainsMono Nerd Font"; font-size: 11px; color: #6f7896; letter-spacing: 1px; }}
textview.mi-orig, textview.mi-orig text {{ background-color: transparent; color: #ffffff; font-size: 19px; caret-color: {A}; }}
label.mi-trad {{ font-size: 19px; color: {A}; }}
.mi-mol {{ border-left: 1px solid alpha(#ffffff,0.06); border-right: 1px solid alpha(#ffffff,0.06);
  background-image: linear-gradient(transparent, alpha({A},0.06) 45%, alpha({A},0.06) 55%, transparent); }}
label.mi-l {{ font-size: 12px; color: alpha(#6f7896,0.5); }}
label.mi-l1 {{ font-size: 13px; color: #6f7896; }}
label.mi-on {{ font-size: 16px; color: #ffffff; border: 1.5px solid {A}; border-radius: 999px; padding: 2px 12px; box-shadow: 0 0 12px alpha({A},0.35); }}
.mi-bas {{ border-top: 1px solid alpha(#ffffff,0.06); }}
button.mi-p {{ border-radius: 10px; padding: 2px 10px; background: none; border: 1px solid alpha(#ffffff,0.08); box-shadow: none; }}
button.mi-p label {{ font-size: 12px; color: #8e95b5; }}
button.mi-p.on {{ border-color: {A}; }} button.mi-p.on label {{ color: #ffffff; }}
button.mi-m {{ border-radius: 999px; padding: 0 10px; min-height: 22px; background: none; border: 1px solid alpha(#ffffff,0.14); box-shadow: none; }}
button.mi-m label {{ font-size: 11.5px; color: #6f7896; }} button.mi-m.on {{ border-color: {A}; }} button.mi-m.on label {{ color: #ffffff; }}
.mi-pied {{ font-family: "JetBrainsMono Nerd Font"; font-size: 11px; color: #6f7896; border-top: 1px solid alpha(#ffffff,0.06); padding: 6px 14px; }}
""".encode()); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        # moteur dans l'en-tête
        self.b_mot = {}
        for m, t in (("ligne", "🌍 en ligne"), ("ia", "🤖 IA locale")):
            b = self.cls(Gtk.Button(label=t), "mi-m"); b.set_can_focus(False); b.connect("clicked", lambda _b, m=m: self.choisir_moteur(m))
            self.b_mot[m] = b
        bx = Gtk.Box(spacing=6); [bx.pack_start(b, False, False, 0) for b in self.b_mot.values()]
        self.statut.get_parent().pack_end(bx, False, False, 8); bx.show_all()
        # miroir : original | molette | traduction
        co = Gtk.Box(); co.set_size_request(-1, 330); self.centre.pack_start(co, True, True, 0)
        g = Gtk.Box(orientation=V, spacing=8); g.set_border_width(18); co.pack_start(g, True, True, 0)
        self.t1 = self.lbl("ORIGINAL", "mi-t"); g.pack_start(self.t1, False, False, 0)
        self.orig = self.cls(Gtk.TextView(), "mi-orig"); self.orig.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        s1 = Gtk.ScrolledWindow(); s1.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.AUTOMATIC); s1.add(self.orig); g.pack_start(s1, True, True, 0)
        self.orig.get_buffer().connect("changed", self.tape)
        self.mol = self.cls(Gtk.Box(orientation=V, spacing=4), "mi-mol"); self.mol.set_size_request(150, -1); self.mol.set_valign(Gtk.Align.FILL)
        co.pack_start(self.mol, False, False, 0)
        d = Gtk.Box(orientation=V, spacing=8); d.set_border_width(18); co.pack_start(d, True, True, 0)
        self.t2 = self.lbl("TRADUCTION", "mi-t"); d.pack_start(self.t2, False, False, 0)
        self.trad = self.lbl("", "mi-trad", wrap=True, select=True); self.trad.set_valign(Gtk.Align.START); self.trad.set_max_width_chars(10)
        s2 = Gtk.ScrolledWindow(); s2.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.AUTOMATIC); s2.add(self.trad); d.pack_start(s2, True, True, 0)
        self.info2 = self.lbl("", "mi-t"); d.pack_start(self.info2, False, False, 0)
        self.b_ecouter = Gtk.Button(label="🔊 Écouter")   # caché : piloté par Ctrl+L (garde le code d'écoute d'avant)
        # bas : dernières traductions | derniers copiés
        bas = self.cls(Gtk.Box(spacing=0, homogeneous=True), "mi-bas"); self.centre.pack_start(bas, False, False, 0)
        self.hb = Gtk.Box(orientation=V, spacing=4); self.hb.set_border_width(12); bas.pack_start(self.hb, True, True, 0)
        self.cb = Gtk.Box(orientation=V, spacing=4); self.cb.set_border_width(12); bas.pack_start(self.cb, True, True, 0)
        self.centre.pack_start(self.lbl("tape = traduit en direct · Alt+↑ ↓ langue · Ctrl+Entrée traduire · Ctrl+I inverser · Ctrl+L écouter · Ctrl+M moteur · "
                                        "Ctrl+O lire une zone · Ctrl+S texte stylé · Ctrl+↑ ↓ historique · Alt+1…5 un texte copié · Échap fermer", "mi-pied", wrap=True), False, False, 0)
        self.connect("key-press-event", self.touche)
        self.choisir_moteur(self.moteur, sauver=False); self.molette(); self.remplir_hist(); self.remplir_copies(); self.show_all()
        if texte == "--ocr": GLib.timeout_add(300, lambda: (self.faire_ocr(), False)[1])
        elif texte == "--ocr-copie": GLib.timeout_add(300, lambda: (self.faire_ocr(traduire=False), False)[1])
        elif texte: self.mettre(texte)
        else: self.statut.set_text("STATUS: PRÊT · écris à gauche, ou surligne un texte puis Super+Ctrl+T")
        self.orig.grab_focus()
        if os.environ.get("TRAD_DEBUG"):
            def dbg():
                for n, w in (("fenetre", self), ("co", self.mol.get_parent()), ("mol", self.mol), ("trad", self.trad), ("orig", self.orig)):
                    a = w.get_allocation(); print(n, a.x, a.width, w.get_preferred_width(), flush=True)
                return False
            GLib.timeout_add(2500, dbg)

    # ── molette de langues ──
    def molette(self):
        for c in self.mol.get_children(): c.destroy()
        codes = [c for c, _n in LANGUES]; i = codes.index(self.cible) if self.cible in codes else 0
        self.mol.pack_start(self.lbl("Alt+↑", "mi-t"), False, False, 10)
        esp = Gtk.Box(); self.mol.pack_start(esp, True, True, 0)
        for dlt in range(-3, 4):
            n = LANGUES[(i + dlt) % len(LANGUES)][1]
            l = self.lbl(n, "mi-on" if dlt == 0 else ("mi-l1" if abs(dlt) == 1 else "mi-l")); l.set_xalign(0.5)
            if dlt == 0: l.set_halign(Gtk.Align.CENTER)
            self.mol.pack_start(l, False, False, 0)
        esp = Gtk.Box(); self.mol.pack_start(esp, True, True, 0)
        self.mol.pack_start(self.lbl("Alt+↓", "mi-t"), False, False, 10)
        self.mol.show_all()
        self.t2.set_text("TRADUCTION · " + NOM.get(self.cible, self.cible).split(" ", 1)[-1].upper())

    def tourner(self, d):
        codes = [c for c, _n in LANGUES]; i = codes.index(self.cible) if self.cible in codes else 0
        self.cible = codes[(i + d) % len(codes)]; self.cible_auto = False; self.molette(); self.plus_tard(500)

    # ── outils ──
    def texte_orig(self):
        b = self.orig.get_buffer(); return b.get_text(b.get_start_iter(), b.get_end_iter(), False).strip()
    def copier(self, t):
        if t: subprocess.run(["wl-copy"], input=t, text=True)
    def mettre(self, t, auto=True):
        if not t: return
        self.calme = True; self.orig.get_buffer().set_text(t); self.calme = False; self.src = ""; self.cible_auto = True
        if auto: self.traduire()
    def tape(self, *_):
        if getattr(self, "calme", False): return
        self.src = ""
        if self.moteur == "ligne": self.plus_tard(1100)    # traduit tout seul quand tu t'arrêtes d'écrire (l'IA locale attend Ctrl+Entrée)
    def plus_tard(self, ms):
        if self.minuteur: GLib.source_remove(self.minuteur)
        self.minuteur = GLib.timeout_add(ms, lambda: (setattr(self, "minuteur", None), self.traduire(), False)[2])
    def choisir_moteur(self, m, sauver=True):
        self.moteur = m
        if sauver:
            os.makedirs(os.path.dirname(CONF), exist_ok=True); open(CONF, "w").write(m)
        for k, b in self.b_mot.items(): (b.get_style_context().add_class if k == m else b.get_style_context().remove_class)("on")
        self.b_mot["ligne"].set_tooltip_text("Envoyé à Google (ou Bing). Pour un texte perso, prends l'IA locale.")
        self.b_mot["ia"].set_tooltip_text("Rien ne sort du PC, plus lent : Ctrl+Entrée pour traduire.")
    def inverser(self):
        t = self.trad.get_text()
        if not t or self.en_cours: return
        ancienne = self.src or ""; self.calme = True; self.orig.get_buffer().set_text(t); self.calme = False; self.src = self.cible
        if ancienne: self.cible = ancienne; self.cible_auto = False; self.molette()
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
    def touche(self, _w, e):
        from gi.repository import Gdk
        if os.environ.get("TRAD_DEBUG"): print("touche", Gdk.keyval_name(e.keyval), int(e.state), flush=True)
        k = e.keyval; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK; alt = e.state & Gdk.ModifierType.MOD1_MASK; maj = e.state & Gdk.ModifierType.SHIFT_MASK
        if k == Gdk.KEY_Escape: self.close(); return True
        if alt and k in (Gdk.KEY_Up, Gdk.KEY_Down): self.tourner(-1 if k == Gdk.KEY_Up else 1); return True
        nom = Gdk.keyval_name(e.keyval) or ""; AZ = ("ampersand", "eacute", "quotedbl", "apostrophe", "parenleft", "minus", "egrave", "underscore", "ccedilla")
        n = AZ.index(nom) if nom in AZ else (int(nom) - 1 if len(nom) == 1 and nom in "12345" else (e.hardware_keycode - 10 if 10 <= e.hardware_keycode <= 14 else None))
        if alt and n is not None and n < 5: self.prendre_copie(n); return True   # touches 1 à 5 du haut : marche en AZERTY (& é " ' () sans Maj
        if ctrl and k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter): self.traduire(); return True
        if ctrl and k in (Gdk.KEY_Up, Gdk.KEY_Down): self.naviguer_hist(1 if k == Gdk.KEY_Up else -1); return True
        if ctrl and k in (Gdk.KEY_i, Gdk.KEY_I): self.inverser(); return True
        if ctrl and k in (Gdk.KEY_l, Gdk.KEY_L): self.ecouter(); return True
        if ctrl and k in (Gdk.KEY_m, Gdk.KEY_M): self.choisir_moteur("ia" if self.moteur == "ligne" else "ligne"); return True
        if ctrl and k in (Gdk.KEY_o, Gdk.KEY_O): self.faire_ocr(traduire=not maj); return True
        if ctrl and k in (Gdk.KEY_s, Gdk.KEY_S):   # 🎨 Texte stylé (lettres spéciales, emoji, ASCII art) avec le texte de gauche
            subprocess.Popen(["python3", os.path.join(HERE, "TexteStyle.py")] + ([self.texte_orig()[:200]] if self.texte_orig() else []), start_new_session=True); return True
        return False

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
        self.statut.set_text("STATUS: TRADUCTION…"); self.info2.set_text("… en cours")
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
        self.en_cours = False; self.src = src; self.cible = cible; self.molette()
        self.t1.set_text(("ORIGINAL · détecté : " + NOM.get(src, src).split(" ", 1)[-1]).upper() if src else "ORIGINAL")
        if t != self.texte_orig() and self.moteur == "ligne": self.plus_tard(300)   # tu as continué d'écrire pendant ce temps
        if not r:
            self.trad.set_text("⚠️ " + (err or "Le service en ligne n'a pas répondu. Réessaie, ou choisis 🤖 IA locale. Détails : ~/.cache/texte.log"))
            self.info2.set_text(""); self.statut.set_text("STATUS: ÉCHEC"); return False
        self.trad.set_text(r); self.copier(r)
        self.info2.set_text(f"✓ COPIÉE TOUTE SEULE · {'GOOGLE / BING' if moteur == 'ligne' else 'IA LOCALE'}")
        self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>TRADUIT</span> · {GLib.markup_escape_text(NOM.get(src, src or 'auto'))} → {GLib.markup_escape_text(NOM.get(cible, cible))} · déjà copié")
        if src != cible: self.noter_hist(t, r, src, cible)   # pas d'« anglais → anglais » dans l'historique
        return False

    # ── historique ──
    def lire_hist(self):
        try: return json.load(open(HIST))
        except Exception: return []
    def noter_hist(self, t, r, src, cible):
        h = [x for x in self.lire_hist() if x.get("t") != t][:9]
        h.insert(0, {"t": t[:2000], "r": r[:2000], "src": src, "cible": cible, "quand": time.time()})
        os.makedirs(os.path.dirname(HIST), exist_ok=True); json.dump(h, open(HIST, "w"), ensure_ascii=False); self.remplir_hist()
    def remplir_hist(self):
        for c in self.hb.get_children(): c.destroy()
        self.hb.pack_start(self.lbl("⟲ DERNIÈRES TRADUCTIONS · CTRL+↑ ↓", "mi-t"), False, False, 0)
        h = self.lire_hist()[:4]
        if not h: self.hb.pack_start(self.lbl("rien pour l'instant", "mi-t"), False, False, 0)
        for n, x in enumerate(h):
            b = self.cls(Gtk.Button(), "mi-p"); b.set_can_focus(False)
            l = self.lbl(f"{(x.get('src') or '?').upper()}→{x.get('cible', '').upper()}  " + x.get("t", "").replace("\n", " ")[:60] + "  →  " + x.get("r", "").replace("\n", " ")[:60])
            l.set_ellipsize(Pango.EllipsizeMode.END); b.add(l); b.x = x
            if n == self.i_hist: b.get_style_context().add_class("on")
            b.connect("clicked", lambda _b, x=x: self.rouvrir(x)); self.hb.pack_start(b, False, False, 0)
        self.hb.show_all()
    def naviguer_hist(self, d):
        h = self.lire_hist()[:4]
        if not h: return
        self.i_hist = max(0, min(len(h) - 1, self.i_hist + d)); self.rouvrir(h[self.i_hist]); self.remplir_hist()
    def remplir_copies(self):
        for c in self.cb.get_children(): c.destroy()
        self.cb.pack_start(self.lbl("📋 DERNIERS COPIÉS · ALT+1…5 · SANS MOTS DE PASSE", "mi-t"), False, False, 0)
        self.copies = copies_recents(5)
        if not self.copies: self.cb.pack_start(self.lbl("aucune phrase copiée récemment", "mi-t"), False, False, 0)
        for n, x in enumerate(self.copies):
            b = self.cls(Gtk.Button(), "mi-p"); b.set_can_focus(False)
            l = self.lbl(f"{n + 1}  " + x["apercu"][:110]); l.set_ellipsize(Pango.EllipsizeMode.END); b.add(l)
            b.connect("clicked", lambda _b, n=n: self.prendre_copie(n)); self.cb.pack_start(b, False, False, 0)
        self.cb.show_all()
    def prendre_copie(self, n):
        if n >= len(getattr(self, "copies", [])): return
        try: t = subprocess.run(["cliphist", "decode", self.copies[n]["id"]], capture_output=True, timeout=3).stdout.decode("utf-8", "replace").strip()
        except Exception: t = self.copies[n]["apercu"]
        self.mettre(t or self.copies[n]["apercu"])
    def rouvrir(self, x):
        self.calme = True; self.orig.get_buffer().set_text(x.get("t", "")); self.calme = False
        self.trad.set_text(x.get("r", "")); self.src = x.get("src", ""); self.cible = x.get("cible", "fr"); self.molette(); self.copier(x.get("r", ""))


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    Poste("" if a == "--vide" else (a or presse(True))); Gtk.main()
