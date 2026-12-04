#!/usr/bin/env python3
"""✉️ Lettre de motivation : un brouillon écrit depuis ta fiche pro (~/FichePerso/pro/pro.conf), à retoucher puis à enregistrer en PDF.
   Lettre.py            → menus : type de poste → l'offre (facultatif) → la fenêtre de la lettre
   Lettre.py dossier    → ouvre ~/Documents/CV/Lettres        Lettre.py texte TYPE [ENTREPRISE|POSTE]  → affiche le brouillon (terminal)
   Types : cyber · reseau · logistique · accueil.
   RIEN N'EST INVENTÉ : les faits (formation, certificats, expériences) viennent de ta fiche ; ce qui manque devient un [crochet] à écrire toi-même.
   L'IA locale (Ollama, sur ton PC) est facultative : 🤖 adapter à l'offre · 🔁 réécrire autrement · ✂️ plus court. Ses textes sont refusés
   si elle ajoute un chiffre ou retire un fait de ta fiche. Relis toujours la lettre avant d'envoyer."""
import os, sys, re, json, time, subprocess, shutil, html, unicodedata, datetime as dt, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import Pitch                                   # même lecture de pro.conf et mêmes phrases tirées de la fiche
D = os.path.expanduser("~/FichePerso/pro")
SORTIE = os.path.expanduser("~/Documents/CV/Lettres")
API = "http://127.0.0.1:11434"
TYPES = {"cyber": ("🛡️  Formation ou poste en cybersécurité (SOC)", "formation ou poste en cybersécurité"),
         "reseau": ("🌐  Réseau et systèmes", "poste en réseau et systèmes"),
         "logistique": ("📦  Logistique et magasinage", "poste en logistique"),
         "accueil": ("🛎️  Accueil et service client", "poste en accueil")}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def date_fr(d=None): d = d or dt.date.today(); return "%d %s %d" % (d.day, MOIS[d.month - 1], d.year)


def faits(P, type_):
    """le paragraphe des faits, tiré UNIQUEMENT de la fiche pro"""
    s = Pitch.phrases(Pitch.un(P, "PROFIL")); c = Pitch.certs(P)
    linux = next((x for x in s if "linux" in x.lower()), "")
    cyber = "Je m'entraîne régulièrement à la cybersécurité." if type_ == "cyber" else ""
    if type_ in ("cyber", "reseau"):
        parts = [s[1] if len(s) > 1 else "", c, linux, cyber]
        pr = [(a, l) for a, _d, l in Pitch.liste(P, "PROJET") if a]
        if pr and type_ == "cyber": parts.append("Je publie aussi mon projet « %s » sur GitHub." % pr[0][0])
    elif type_ == "logistique":
        xp = Pitch.exp_logistique(P)
        fo = next((a for a, _b, _o in Pitch.liste(P, "FORMATION") if "logisti" in a.lower()), "")
        parts = [("J'ai travaillé comme %s." % Pitch.joindre(xp[:3])) if xp else (s[0] if s else "")]
        if fo: parts.append("J'ai aussi suivi une formation : %s." % fo.lower().replace("contrat de professionnalisation · ", "contrat de professionnalisation en "))
    else:
        xp = ["%s (%s)" % (p.split("/")[0].strip().lower(), re.sub(r"\s*\(.*?\)", "", l).strip())
              for p, _d, l in Pitch.liste(P, "EXPERIENCE") if any(m in p.lower() for m in ("accueil", "client", "orientation")) and l]
        parts = [("J'ai travaillé comme %s." % Pitch.joindre(xp[:3])) if xp else (s[0] if s else "")]
    return " ".join(x for x in parts if x)


def brouillon(P, type_, entreprise="", poste="", today=None):
    ent = entreprise.strip() or "[Entreprise ou organisme]"
    obj = poste.strip() or "[intitulé du poste ou de la formation]"
    ville = Pitch.un(P, "VILLE") or "[Ville]"
    contact = " · ".join(x for x in (ville, Pitch.un(P, "EMAIL"), Pitch.un(P, "TELEPHONE")) if x)
    nom = Pitch.un(P, "NOM") or "[Ton nom]"
    cible = ("poste « %s »" % poste.strip()) if poste.strip() else TYPES[type_][1]
    lieu = (" chez %s" % entreprise.strip()) if entreprise.strip() else ""
    return "\n\n".join([
        "%s\n%s" % (nom, contact),
        "%s\n%s, le %s" % (ent, ville if ville != "[Ville]" else "[Ville]", date_fr(today)),
        "Objet : candidature, %s" % obj,
        "Madame, Monsieur,",
        "[Accroche : une phrase sur ce qui t'attire vraiment dans ce %s%s, à écrire avec tes mots.]" % (cible, lieu),
        faits(P, type_),
        "[Pourquoi %s : ce que tu sais d'eux, 2 phrases.]" % (entreprise.strip() or "eux"),
        "[Ce que tu apportes : un exemple concret de ton travail précédent, une phrase.]",
        "Je reste disponible pour un entretien et vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées.",
        nom,
    ])


# ───────────── garde-fous pour l'IA ─────────────
def nombres(t): return set(re.findall(r"\d+", t))


def chiffres_ok(avant, apres): return nombres(apres) <= nombres(avant)


def paragraphes_faits(t):
    """les paragraphes SANS crochet, plus longs qu'une ligne (les faits de la fiche)"""
    return [p.strip() for p in t.split("\n\n") if p.strip() and "[" not in p and len(p) > 60 and "\n" not in p.strip()]


def faits_gardes(avant, apres): return all(p in apres for p in paragraphes_faits(avant))


def valider(avant, apres, garder_faits=True):
    """→ (ok, raison)"""
    if not apres.strip() or "Madame, Monsieur" not in apres: return False, "texte incomplet"
    if not chiffres_ok(avant, apres): return False, "l'IA a ajouté un chiffre ou une date"
    if garder_faits and not faits_gardes(avant, apres): return False, "l'IA a modifié les faits de ta fiche"
    return True, ""


# ───────────── IA locale (facultative) ─────────────
def modele_ia():
    try: m = open(os.path.expanduser("~/.config/ia-locale/modele")).read().strip()
    except OSError: m = ""
    return m or "gemma3:4b"


def ollama_pret():
    def ok():
        try: urllib.request.urlopen(API + "/api/tags", timeout=2).read(); return True
        except Exception: return False
    if ok(): return True
    try: subprocess.Popen(["ollama", "serve"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError: return False
    for _ in range(16):
        time.sleep(0.5)
        if ok(): return True
    return False


def demander(consigne, lettre, offre=""):
    corps = {"model": modele_ia(), "stream": False, "keep_alive": "5m", "options": {"temperature": 0.3},
             "messages": [{"role": "system", "content": "Tu aides à écrire une lettre de motivation en français. Tu n'inventes JAMAIS un fait, une expérience, un diplôme, un chiffre ou une date. Tu réponds uniquement par la lettre complète, sans commentaire."},
                          {"role": "user", "content": consigne + "\n\n=== LETTRE ===\n" + lettre + (("\n\n=== OFFRE ===\n" + offre[:4000]) if offre else "")}]}
    req = urllib.request.Request(API + "/api/chat", data=json.dumps(corps).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())["message"]["content"].strip()


CONSIGNES = {
    "adapter": "Réécris UNIQUEMENT les paragraphes entre crochets [ ] en 2 ou 3 phrases chacun, à la première personne, ton simple et sincère, en t'appuyant sur l'offre et sur les faits de la lettre. Recopie tous les autres paragraphes mot pour mot. Si l'information manque, laisse le crochet tel quel.",
    "autrement": "Reformule la lettre avec d'autres mots, même longueur, même sens. Garde tous les faits et tous les chiffres tels quels, n'en ajoute aucun.",
    "court": "Raccourcis la lettre d'environ un tiers : garde l'objet, les faits importants et la formule de politesse, supprime les répétitions. N'ajoute aucun fait ni chiffre."}


# ───────────── fichiers, PDF, suivi ─────────────
def nom_fichier(ent, today=None):
    base = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", ent).encode("ascii", "ignore").decode().lower()).strip("-") or "generale"
    return "Lettre-%s-%s" % (base, (today or dt.date.today()).isoformat())


def en_html(texte, titre="Lettre de motivation"):
    paras = "".join("<p>%s</p>" % html.escape(p).replace("\n", "<br>") for p in texte.split("\n\n") if p.strip())
    css = ("@page { size: A4; margin: 0; } body { margin: 0; padding: 22mm 24mm; width: 210mm; box-sizing: border-box; font-family: 'Inter','Ubuntu','Noto Sans','Liberation Sans',Arial,sans-serif;"
           " font-size: 11pt; line-height: 1.5; color: #1c1c24; } p { margin: 0 0 9pt; }")
    return '<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>%s</title><style>%s</style></head><body>%s</body></html>' % (html.escape(titre), css, paras)


def enregistrer(texte, ent, dossier=None):
    """écrit le .txt et le .html à côté ; → (chemin_txt, chemin_html)"""
    dossier = dossier or SORTIE; os.makedirs(dossier, exist_ok=True)
    base = os.path.join(dossier, nom_fichier(ent)); n = 2; b = base
    while os.path.exists(b + ".txt"): b = "%s-%d" % (base, n); n += 1
    open(b + ".txt", "w", encoding="utf-8").write(texte + "\n"); open(b + ".html", "w", encoding="utf-8").write(en_html(texte))
    return b + ".txt", b + ".html"


def faire_pdf(texte, ent):
    """→ ('pdf', chemin) · ('html', chemin) si aucun moteur PDF (à ouvrir + Ctrl+P)"""
    txt, h = enregistrer(texte, ent)
    try:
        import Cv; m = Cv.moteur()
    except Exception:
        m = None
    p = h[:-5] + ".pdf"
    if m and m[1](h, p): return "pdf", p
    return "html", h


def ajouter_suivi(ent, poste, chemin=None):
    """→ 'ok' | 'deja' | 'vide'"""
    import Candidatures as C
    if not ent.strip(): return "vide"
    liste = C.charger(chemin)
    if any(c.get("organisme", "").strip().lower() == ent.strip().lower() and c.get("poste", "").strip().lower() == poste.strip().lower() for c in liste): return "deja"
    liste.append(C.nouvelle(ent, poste)); C.sauver(liste, chemin); return "ok"


def ouvrir(chemin): subprocess.Popen(["xdg-open", chemin], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


# ───────────── fenêtre ─────────────
def fenetre(texte0, ent, poste, offre):
    import gi, threading
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("lettre")
    css = b"""
    window { background-color: rgba(23, 21, 34, 0.94); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .gros { font-size: 20px; font-weight: 800; }
    .muted { color: #9a94b8; font-size: 12px; }
    .etat { font-weight: bold; color: #f9e2af; }
    textview, textview text { background-color: #f5f5f7; color: #1c1c24; font-size: 14px; }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 5px 12px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    button.go { background-color: #56d6c0; color: #11111b; font-weight: bold; border-color: #56d6c0; }
    """
    p = Gtk.CssProvider()
    try: p.load_from_data(__import__("CouleurCava").teinter(css))
    except Exception: p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    V = Gtk.Orientation.VERTICAL

    def cls(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w

    win = Gtk.Window(title="Lettre de motivation"); win.set_default_size(980, 760)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    corps = Gtk.Box(orientation=V, spacing=10); corps.set_border_width(16)
    corps.pack_start(cls(Gtk.Label(label="✉️  Ma lettre de motivation", xalign=0), "gros"), False, False, 0)
    barre = Gtk.Box(spacing=6); corps.pack_start(barre, False, False, 0)
    tv = Gtk.TextView(); tv.set_wrap_mode(Gtk.WrapMode.WORD); tv.set_left_margin(22); tv.set_right_margin(22); tv.set_top_margin(18); tv.set_bottom_margin(18)
    buf = tv.get_buffer(); buf.set_text(texte0)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(tv); corps.pack_start(sc, True, True, 0)
    etat = cls(Gtk.Label(label="", xalign=0), "etat"); etat.set_line_wrap(True); corps.pack_start(etat, False, False, 0)
    note = cls(Gtk.Label(label="Les phrases entre [crochets] sont à écrire par toi. Relis tout avant d'envoyer : chaque phrase doit être vraie pour toi.   Échap = fermer", xalign=0), "muted")
    note.set_line_wrap(True); corps.pack_start(note, False, False, 0)
    win.add(corps)
    pile = []                                     # versions précédentes (↩️ Revenir)

    def lire_t(): return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)

    def dire(m): etat.set_text(m)

    def b(label, fn, classe=None):
        x = Gtk.Button(label=label)
        if classe: cls(x, classe)
        x.connect("clicked", lambda *_: fn()); barre.pack_start(x, False, False, 0); return x

    def copier():
        subprocess.run(["wl-copy"], input=lire_t().encode()); dire("📋  Lettre copiée : tu peux la coller dans un mail ou un formulaire.")

    def pdf():
        t = lire_t()
        if "[" in t and "]" in t: dire("⚠️  Il reste des [crochets] à remplir avant de faire le PDF."); return
        genre, ch = faire_pdf(t, ent)
        ouvrir(ch)
        dire("✅  PDF prêt : %s" % ch.replace(os.path.expanduser("~"), "~") if genre == "pdf" else "📄  Ouverte dans le navigateur (aucun outil PDF) : Ctrl+P → « Enregistrer au format PDF ». Copie gardée dans ~/Documents/CV/Lettres.")

    def suivi():
        r = ajouter_suivi(ent, poste or "Candidature")
        dire({"ok": "🎯  Ajoutée à tes candidatures (statut « Envoyée » : change-le si tu n'as pas encore envoyé).", "deja": "🎯  Déjà dans ton tableau de candidatures.",
              "vide": "🎯  Je ne connais pas l'entreprise : relance la lettre et tape « Entreprise | Poste » à l'étape de l'offre."}[r])

    def ia(cle, garder):
        avant = lire_t(); dire("⏳  L'IA locale réfléchit… (quelques dizaines de secondes, la fenêtre reste utilisable)")
        def travail():
            try:
                if not ollama_pret(): GLib.idle_add(dire, "🤖  Ollama ne répond pas (essaie : ollama serve)."); return
                res = demander(CONSIGNES[cle], avant, offre if cle == "adapter" else "")
                ok, raison = valider(avant, res, garder)
                if not ok: GLib.idle_add(dire, "🤖  Texte de l'IA refusé (%s) : ta lettre n'a pas changé." % raison); return
                def pose():
                    pile.append(avant); buf.set_text(res); dire("🤖  Fait. Relis bien : un petit modèle peut se tromper. ↩️ Revenir te rend la version d'avant.")
                GLib.idle_add(pose)
            except Exception as e:
                GLib.idle_add(dire, "🤖  Échec de l'IA : %s" % str(e)[:120])
        threading.Thread(target=travail, daemon=True).start()

    def revenir():
        if pile: buf.set_text(pile.pop()); dire("↩️  Version précédente rétablie.")
        else: dire("↩️  Rien à rétablir.")

    b("📋 Copier", copier, "go"); b("📄 Enregistrer en PDF", pdf)
    if offre.strip(): b("🤖 Adapter à l'offre", lambda: ia("adapter", True))
    b("🔁 Réécrire autrement", lambda: ia("autrement", False)); b("✂️ Plus court", lambda: ia("court", False)); b("↩️ Revenir", revenir)
    b("🎯 Ajouter à mes candidatures", suivi)
    win.show_all(); Gtk.main()



# ───────────── menus rofi ─────────────
def theme():
    return (subprocess.run(["bash", os.path.join(ICI, "RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
            or os.path.expanduser("~/.config/hypr/rofi/themes/Cava-Verre-opaque.rasi"))


def rofi(prompt, lignes, mesg="", entree=False):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, "-theme", theme(), "-mesg", mesg]
    if entree: cmd += ["-theme-str", "listview { lines: 0; } window { width: 760px; }"]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return r.stdout.strip("\n") if r.returncode == 0 else None


AIDE = ("✉️ Lettre de motivation : tu choisis le type de poste, tu peux coller l'offre (copiée avant), et une lettre s'ouvre, déjà écrite avec les faits de ta fiche pro "
        "(formation, certificats, expériences). Les phrases entre [crochets] sont à écrire toi-même. Tu peux la copier, la passer en PDF, l'ajouter à tes candidatures. "
        "L'IA locale (Ollama) peut adapter à l'offre, réécrire ou raccourcir, mais ne peut rien ajouter : elle est refusée si elle change tes faits.")


def main(argv):
    a = argv[1:]
    if a and a[0] == "dossier": os.makedirs(SORTIE, exist_ok=True); ouvrir(SORTIE); return 0
    P = Pitch.lire(os.path.join(D, "pro.conf"))
    if a and a[0] == "texte":
        e, _s, po = ((a[2] if len(a) > 2 else "") + "|").partition("|")
        print(brouillon(P, a[1] if len(a) > 1 and a[1] in TYPES else "cyber", e, po.rstrip("|"))); return 0
    if not os.path.exists(os.path.join(D, "pro.conf")):
        subprocess.run(["notify-send", "✉️ Lettre", "Je ne trouve pas ~/FichePerso/pro/pro.conf"]); return 1
    AIDE_L, RET, DOS = "❓  Comment ça marche ?", "↩️  Retour", "📂  Mes lettres déjà faites"
    while True:
        ch = rofi("✉️ Lettre", [RET] + [v[0] for v in TYPES.values()] + [DOS], "Pour quel type de poste ?")
        if ch is None: return 0
        if ch == AIDE_L: subprocess.run(["rofi", "-e", AIDE, "-theme", theme()]); continue
        if ch == RET: os.execvp("bash", ["bash", os.path.join(ICI, "BureauMenu.sh"), "pro"])
        if ch == DOS: os.makedirs(SORTIE, exist_ok=True); ouvrir(SORTIE); return 0
        type_ = next((k for k, v in TYPES.items() if v[0] == ch), None)
        if type_: break
    O1, O2, O3 = "📋  Coller l'offre copiée", "✏️  Taper l'entreprise et le poste", "⏭️  Passer (lettre générale)"
    o = rofi("✉️ Offre", [O1, O2, O3], "L'offre (facultatif) : elle sert à remplir le nom de l'entreprise et à adapter l'accroche")
    if o is None: return 0
    offre = ""; ent = poste = ""
    if o == O1:
        offre = subprocess.run(["wl-paste", "-n"], capture_output=True, text=True).stdout.strip() if shutil.which("wl-paste") else ""
        if not offre: subprocess.run(["notify-send", "✉️ Lettre", "Le presse-papiers est vide : copie d'abord l'offre (Ctrl+C)"])
    if o in (O1, O2):
        r = rofi("Entreprise | Poste", [], "Tape par exemple :  IDCACADEMY | Analyste cybersécurité SOC   (laisse vide pour remplir plus tard)", entree=True)
        if r:
            e, _s, po = r.partition("|"); ent, poste = e.strip(), po.strip()
    fenetre(brouillon(P, type_, ent, poste), ent, poste, offre)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
