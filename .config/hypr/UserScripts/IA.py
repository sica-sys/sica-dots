#!/usr/bin/env python3
"""🤖 IA locale (Ollama, 100 % sur le PC) — réponses en français
   IA.py               → menu 🤖 IA locale                          (Super+Alt+I)
   IA.py expliquer     → actions sur le texte sélectionné (ancien menu ; la fenêtre IA les a dans sa carte 02)
   IA.py question      → fenêtre « question rapide »
   IA.py action NOM    → expliquer · traduire · corriger · poli · court · pro · resumer (sur la sélection)
   IA.py capture       → encadrer une zone → texte lu (OCR) → expliqué / traduit
   IA.py note NOM FICHIER → resumer · cases · corriger une note (bouton 🤖 des notes)
   IA.py scan          → expliquer un résultat nmap / nikto de ~/Pentest/loot
   IA.py jour          → par quoi commencer aujourd'hui (tâches SP + rendez-vous)
   IA.py titre         → parle-moi du titre en cours (playerctl)
   IA.py humeur        → playlist d'humeur choisie dans ta musique, jouée avec mpv
   IA.py instantane    → démarrage instantané oui / non (modèle gardé en mémoire)
   IA.py prechauffer   → charge le modèle si « instantané » est activé (au démarrage)
   IA.py modele        → passe au modèle suivant (gemma3:4b → qwen2.5-coder:7b → ceux du Hub)
   ModelesIA.sh        → ⚡ Hub des modèles : choisir, télécharger un modèle léger, mesurer la vitesse
 Dans le terminal (lien ~/.local/bin/ia) :
   ia "trouver les gros fichiers"   → propose une commande, puis « Exécuter ? o/N »
   commande 2>&1 | ia               → explique la sortie / l'erreur
   ia -e "texte"                    → explique un texte"""
import os, sys, json, re, subprocess, threading, urllib.request, urllib.parse, time, random, glob, shutil, importlib.util, datetime as dt

API = "http://127.0.0.1:11434"
U = os.path.expanduser("~/.config/hypr/UserScripts")
CONF = os.path.expanduser("~/.config/ia-locale"); os.makedirs(CONF, exist_ok=True)
ETAT = os.path.expanduser("~/.local/state/ia-locale"); os.makedirs(ETAT, exist_ok=True)
TH = (__import__("subprocess").run(["bash", __import__("os").path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip() or os.path.expanduser("~/.config/hypr/rofi/themes/Cava-Verre-opaque.rasi"))
LOOT = os.path.expanduser("~/Pentest/loot")
MUSIQUE = os.path.expanduser("~/.cache/album-covers/index.txt")
RETOUR_ORIG = os.environ.get("MENU_RETOUR", "")     # menu qui nous a ouverts (Super+Z…)
MODELES = ["gemma3:4b", "qwen2.5-coder:7b"]
NOMS = {"gemma3:4b": "🧠 gemma3:4b (rapide)", "qwen2.5-coder:7b": "💻 qwen2.5-coder:7b (commandes, plus lent)"}
# + modèles ajoutés avec le Hub des modèles (ModelesIA.sh) : un nom par ligne dans ~/.config/ia-locale/modeles_extra
class _Noms(dict):
    def __missing__(self, k): return "🤖 " + k
try:
    for _l in open(os.path.join(CONF, "modeles_extra"), encoding="utf-8").read().split():
        if _l not in MODELES and "embed" not in _l: MODELES.append(_l)
except OSError: pass
NOMS = _Noms(NOMS)
SYSTEME = ("Tu es un assistant Linux local sur le PC de Sica : Pop!_OS, Hyprland, shell zsh, terminal Kitty. "
           "Réponds TOUJOURS en français, de façon courte, claire et concrète. Utilise des blocs ```bash pour les commandes. "
           "Évite sudo sauf si c'est indispensable, et dis-le alors clairement. N'invente pas d'options qui n'existent pas.")
P_EXPLIQUER = ("Explique ce texte copié depuis un terminal ou une fenêtre.\n"
               "- Si c'est une commande : ce qu'elle fait, les options importantes, et les risques éventuels.\n"
               "- Si c'est une erreur ou une sortie de programme : ce que ça veut dire, la cause probable, et comment corriger (avec la commande).\n"
               "- Si c'est un texte dans une autre langue : traduis-le en français.\n"
               "Sois concis (une douzaine de lignes au plus).\n\n```\n{t}\n```")
P_COMMANDE = ("Donne UNE commande pour : {t}\n"
              "Réponds exactement sous cette forme : d'abord un bloc ```bash contenant seulement la commande (une ligne si possible), "
              "puis une seule phrase en français qui l'explique.")
SEUL = " Réponds UNIQUEMENT par le texte final : pas de titre, pas de commentaire, pas de guillemets, pas de bloc de code."
# action : (titre, emoji, consigne, copier le résultat automatiquement)
ACTIONS = {
    "expliquer": ("Expliquer", "🔎", P_EXPLIQUER, False),
    "traduire":  ("Traduire en français", "🌐", "Traduis ce texte en français, de façon naturelle. Si le texte est déjà en français, traduis-le en anglais." + SEUL + "\n\n{t}", False),
    "corriger":  ("Corriger l'orthographe", "✏️", "Corrige l'orthographe, la grammaire et la ponctuation de ce texte, sans changer son style, sa langue ni son sens." + SEUL + "\n\n{t}", True),
    "poli":      ("Reformuler plus poli", "💬", "Réécris ce texte de façon plus polie et aimable, dans la même langue, sans le rallonger inutilement." + SEUL + "\n\n{t}", True),
    "court":     ("Reformuler plus court", "💬", "Réécris ce texte en beaucoup plus court, en gardant l'essentiel, dans la même langue." + SEUL + "\n\n{t}", True),
    "pro":       ("Reformuler plus pro", "💬", "Réécris ce texte dans un style professionnel et clair, dans la même langue." + SEUL + "\n\n{t}", True),
    "resumer":   ("Résumer", "📝", "Résume ce texte en français en 3 à 5 puces courtes (« - »), sans phrase d'introduction.\n\n{t}", False),
}
P_CASES = ("Transforme cette note en liste de tâches concrètes et courtes, une par ligne, au format exact « - [ ] tâche ». "
           "Garde les priorités écrites en fin de ligne (ex. 1!). Pas d'autre texte.\n\n{t}")
P_SCAN = ("Voici le résultat d'un outil de sécurité ({o}) lancé sur une machine de test que j'ai le droit d'analyser "
          "(TryHackMe, lab perso). Explique en français, avec des puces courtes :\n"
          "1) ce qui a été trouvé (ports, services, versions, alertes),\n2) ce qui mérite l'attention et pourquoi,\n"
          "3) les vérifications à faire ensuite.\nSois concis.\n\n```\n{t}\n```")
P_JOUR = ("Nous sommes {d}, il est {h}. Voici mon programme du jour.\nRendez-vous :\n{rv}\nTâches (Super Productivity, "
          "une priorité 1! est urgente, 5 l'est peu) :\n{ta}\n\nDis-moi par quoi commencer et dans quel ordre faire le reste, "
          "en 4 lignes maximum, avec une raison courte à chaque fois. Tiens compte des heures des rendez-vous.")
P_TITRE = ("Parle-moi de ce morceau que j'écoute : « {ti} » de {ar}{al}.\nEn quelques puces : l'artiste, le genre, l'époque, "
           "l'ambiance, puis 3 à 5 artistes proches à écouter. Ne cite jamais les paroles. "
           "Si tu ne connais pas ce titre ou cet artiste, dis-le franchement et parle seulement du genre probable.")
P_HUMEUR = ("Voici les dossiers de ma musique (genre / artiste) :\n{c}\n\nJe veux une playlist pour l'humeur : « {h} ».\n"
            "Choisis entre 3 et 8 dossiers de cette liste qui vont le mieux avec cette humeur. "
            "Réponds UNIQUEMENT par les lignes choisies, recopiées exactement, une par ligne, sans rien d'autre.")
DANGER = re.compile(r"\brm\s+-[a-zA-Z]*[rf]|\bsudo\b|\bdd\b|\bmkfs|\bshred\b|>\s*/dev/sd|\bchmod\s+-R\s+777|:\(\)\s*\{|\bcurl\b.*\|\s*(ba|z)?sh")

# ───────────────────────────── réglages ─────────────────────────────
def lire_conf(nom, defaut=""):
    try: return open(os.path.join(CONF, nom)).read().strip()
    except OSError: return defaut

def ecrire_conf(nom, v): open(os.path.join(CONF, nom), "w").write(v)

def modele():
    m = lire_conf("modele"); return m if m in MODELES else MODELES[0]

def set_modele(m): ecrire_conf("modele", m)

def instantane(): return lire_conf("instantane", "non") == "oui"

def garder(): return -1 if instantane() else "5m"

# ───────────────────────────── Ollama ─────────────────────────────
def ollama_pret():
    """vrai si Ollama répond ; sinon essaie de le lancer (8 s max)"""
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

def poster(chemin, corps, timeout=600):
    req = urllib.request.Request(API + chemin, data=json.dumps(corps).encode(), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)

def discuter(messages, m, morceau, stop=lambda: False):
    """envoie la conversation à Ollama et appelle morceau(texte) au fil de la réponse ; renvoie le texte complet"""
    corps = {"model": m, "stream": True, "keep_alive": garder(),
             "messages": [{"role": "system", "content": SYSTEME}] + messages, "options": {"temperature": 0.3}}
    tout = ""
    with poster("/api/chat", corps) as rep:
        for ligne in rep:
            if stop(): break
            if not ligne.strip(): continue
            d = json.loads(ligne)
            if d.get("error"): raise RuntimeError(d["error"])
            t = d.get("message", {}).get("content", "")
            if t: tout += t; morceau(t)
            if d.get("done"): break
    return tout

def demander_court(question):
    """réponse complète d'un coup (sans fenêtre)"""
    return discuter([{"role": "user", "content": question}], modele(), lambda t: None)

def charger_modele(oui):
    """⚡ garde le modèle en mémoire (oui) ou le libère tout de suite (non)"""
    if not ollama_pret(): return False
    try: poster("/api/generate", {"model": modele(), "keep_alive": -1 if oui else 0}, timeout=180).read(); return True
    except Exception: return False

# ───────────────────────────── outils ─────────────────────────────
def selection():
    for a in (["wl-paste", "--primary", "--no-newline"], ["wl-paste", "--no-newline"]):
        try:
            t = subprocess.run(a, capture_output=True, text=True, timeout=3).stdout.strip()
            if t: return t
        except Exception: pass
    return ""

def couper(t, n=6000):
    return t if len(t) <= n else "[…début coupé…]\n" + t[-n:]

def premiere_commande(t):
    m = re.search(r"```(?:bash|sh|zsh|shell)?\s*\n(.*?)```", t, re.S)
    return m.group(1).strip() if m else ""

def nettoyer(t):
    """enlève un éventuel bloc ``` ou des guillemets autour d'un texte corrigé"""
    t = t.strip()
    m = re.fullmatch(r"```[a-zA-Z]*\n(.*?)\n?```", t, re.S)
    if m: t = m.group(1).strip()
    if len(t) > 1 and t[0] in "«\"“" and t[-1] in "»\"”": t = t[1:-1].strip()
    return t

def notif(titre, texte=""): subprocess.Popen(["notify-send", "-a", "IA locale", "-i", "dialog-information", titre, texte])

def copier(t): subprocess.run(["wl-copy"], input=t, text=True)

def rofi(prompt, lignes, mesg=None, mot_de_passe=False, libre=False):
    a = ["rofi", "-dmenu", "-i", "-p", prompt, "-theme", TH]
    if mesg: a += ["-mesg", mesg]
    if not libre and lignes: a += ["-no-custom"]
    return subprocess.run(a, input="\n".join(lignes), capture_output=True, text=True).stdout.strip()

def retour():
    if os.environ.get("MENU_RETOUR"): subprocess.Popen(["setsid", "-f", "bash", "-c", os.environ["MENU_RETOUR"]])

def moi(*args):
    """relance ce script (nouvelle fenêtre, détachée)"""
    subprocess.Popen([sys.executable, os.path.abspath(__file__), *args], start_new_session=True)

def manque(cmd, paquet):
    if shutil.which(cmd): return False
    copier(f"sudo apt install -y {paquet}")
    notif(f"🤖 {cmd} n'est pas installé", f"Commande copiée, colle-la dans un terminal :\nsudo apt install -y {paquet}")
    return True

def apercu(t, n=6):
    l = t.splitlines()
    return "\n".join(x[:110] for x in l[:n]) + ("\n…" if len(l) > n else "")

def esc(t): return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# ───────────────────────────── terminal ─────────────────────────────
def terminal(args):
    if not ollama_pret(): sys.exit("🤖 Ollama ne répond pas (essaie : ollama serve)")
    m = modele(); gris, fin = "\033[2m", "\033[0m"
    ecrire = lambda t: (sys.stdout.write(t), sys.stdout.flush())
    if not sys.stdin.isatty():                                   # commande 2>&1 | ia
        entree = couper(sys.stdin.read().strip())
        if not entree: sys.exit("🤖 rien à expliquer")
        q = P_EXPLIQUER.format(t=entree) + (f"\n\nQuestion : {' '.join(args)}" if args else "")
        print(f"{gris}🤖 {m} explique…{fin}"); discuter([{"role": "user", "content": q}], m, ecrire); print(); return
    if not args or args[0] in ("-h", "--help"): print(__doc__); return
    if args[0] == "-e":
        print(f"{gris}🤖 {m} explique…{fin}")
        discuter([{"role": "user", "content": P_EXPLIQUER.format(t=' '.join(args[1:]))}], m, ecrire); print(); return
    print(f"{gris}🤖 {m} cherche une commande…{fin}")
    rep = discuter([{"role": "user", "content": P_COMMANDE.format(t=' '.join(args))}], m, ecrire); print()
    cmd = premiere_commande(rep)
    if not cmd: return
    try: tty = open("/dev/tty")
    except OSError: return
    if DANGER.search(cmd):
        sys.stdout.write("⚠️  Commande sensible (suppression, sudo, disque…). Tape « oui » pour exécuter : "); sys.stdout.flush()
        if tty.readline().strip().lower() != "oui": print("Annulé."); return
    else:
        sys.stdout.write("▶️  Exécuter ? [o/N] "); sys.stdout.flush()
        if tty.readline().strip().lower() not in ("o", "oui", "y"): print("Annulé (la commande reste ci-dessus pour la copier)."); return
    subprocess.run(["bash", "-c", cmd])

# ───────────────────────────── fenêtre ─────────────────────────────
def fenetre(titre="Question rapide", texte="", prompt=None, affiche="", auto_copie=False, extras=(),
            placeholder="Pose ta question… (Entrée)", bouton_selection=True):
    """fenêtre de discussion. prompt = 1re demande envoyée tout de suite · extras = [(libellé, fonction(réponse) -> message)]"""
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, Pango
    GLib.set_prgname("ia-locale")
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    css = b"""
    window { background-color: rgba(23, 21, 34, 0.90); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .titre { font-size: 18px; font-weight: 800; }
    .muted { color: #9a94b8; font-size: 12px; }
    .carte { background-color: alpha(white, 0.05); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
    .extrait { font-family: monospace; font-size: 12px; color: #b9b4d4; }
    textview, textview text { background-color: transparent; color: #e8e6f0; font-size: 14px; }
    entry { background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#c678dd, 0.5);
            border-radius: 10px; padding: 8px 12px; box-shadow: none; caret-color: #c678dd; }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    button.vert { border-color: alpha(#5fd7a0, 0.7); }
    button:disabled { opacity: 0.4; }
    """
    p = Gtk.CssProvider(); p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    def cls(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w

    etat = {"m": modele(), "hist": [], "stop": False, "occupe": False, "rep": ""}
    win = Gtk.Window(title="IA locale"); win.set_default_size(680, 620)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    box = Gtk.Box(orientation=V, spacing=10); box.set_border_width(18); win.add(box)

    haut = Gtk.Box(orientation=H, spacing=8)
    haut.pack_start(cls(Gtk.Label(label="🤖  " + titre, xalign=0), "titre"), True, True, 0)
    bmod = Gtk.Button(label=NOMS[etat["m"]]); bmod.set_tooltip_text("Changer de modèle (gardé en mémoire)")
    haut.pack_end(bmod, False, False, 0); box.pack_start(haut, False, False, 0)

    if prompt is not None:
        l = cls(Gtk.Label(label=apercu(texte) or "(rien)", xalign=0), "extrait"); l.set_line_wrap(True)
        l.set_ellipsize(Pango.EllipsizeMode.END); l.set_lines(6); l.set_selectable(True)
        e = cls(Gtk.EventBox(), "carte"); bb = Gtk.Box(); bb.set_border_width(10); bb.add(l); e.add(bb)
        box.pack_start(e, False, False, 0)

    vue = Gtk.TextView(); vue.set_editable(False); vue.set_cursor_visible(False); vue.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    vue.set_left_margin(6); vue.set_right_margin(6)
    buf = vue.get_buffer()
    buf.create_tag("gras", weight=Pango.Weight.BOLD)
    buf.create_tag("code", family="monospace", foreground="#5fd7a0")
    buf.create_tag("bloc", family="monospace", foreground="#5fd7a0", paragraph_background="#2b2840")
    buf.create_tag("question", foreground="#c678dd", weight=Pango.Weight.BOLD)
    sc = Gtk.ScrolledWindow(); sc.add(vue); sc.set_vexpand(True)
    e = cls(Gtk.EventBox(), "carte"); bb = Gtk.Box(); bb.set_border_width(10); bb.pack_start(sc, True, True, 0); e.add(bb)
    box.pack_start(e, True, True, 0)

    champ = Gtk.Entry(); champ.set_placeholder_text(placeholder if prompt is None else "Une question sur ce texte ? (Entrée)")
    box.pack_start(champ, False, False, 0)
    statut = cls(Gtk.Label(label="", xalign=0), "muted"); statut.set_line_wrap(True); box.pack_start(statut, False, False, 0)

    bas = Gtk.Box(orientation=H, spacing=6)
    bcop = Gtk.Button(label="📋 Copier"); bcmd = Gtk.Button(label="📋 Copier la commande")
    bplus = Gtk.Button(label="🔁 Plus de détails"); bstop = Gtk.Button(label="⏹️ Stop")
    bnouv = Gtk.Button(label="🗑️ Nouveau"); bsel = Gtk.Button(label="🔎 Sélection…")
    bsel.set_tooltip_text("Actions sur le texte sélectionné (Super+Alt+I)")
    for b in (bcop, bcmd, bplus, bstop): bas.pack_start(b, False, False, 0)
    bx = []
    for lib, fn in extras:
        b = cls(Gtk.Button(label=lib), "vert"); bas.pack_start(b, False, False, 0); bx.append(b)
        b.connect("clicked", lambda _b, fn=fn: statut.set_text(fn(etat["rep"]) or ""))
    bfer = Gtk.Button(label="✖"); bas.pack_end(bfer, False, False, 0)
    if prompt is None:
        bas.pack_end(bnouv, False, False, 0)
        if bouton_selection: bas.pack_end(bsel, False, False, 0)
    box.pack_start(bas, False, False, 0)

    def boutons():
        o = etat["occupe"]
        for b in [bcop, bplus, bnouv, bsel, bmod] + bx: b.set_sensitive(not o and (b not in [bcop, bplus] + bx or bool(etat["rep"])))
        bcmd.set_visible(bool(premiere_commande(etat["rep"]))); bcmd.set_sensitive(not o)
        bstop.set_visible(o); champ.set_sensitive(not o)

    def joli(t):
        """remet la mise en forme (gras, `code`, blocs ```) sur le dernier morceau de réponse"""
        fin = buf.get_end_iter(); debut = buf.get_iter_at_mark(buf.get_mark("rep"))
        buf.delete(debut, fin)
        for i, morceau in enumerate(re.split(r"```[a-zA-Z]*\n?", t)):
            if i % 2: buf.insert_with_tags_by_name(buf.get_end_iter(), morceau.rstrip("\n") + "\n", "bloc"); continue
            for bout in re.split(r"(\*\*[^*]+\*\*|`[^`\n]+`)", morceau):
                if bout.startswith("**") and bout.endswith("**") and len(bout) > 4: buf.insert_with_tags_by_name(buf.get_end_iter(), bout[2:-2], "gras")
                elif bout.startswith("`") and bout.endswith("`") and len(bout) > 2: buf.insert_with_tags_by_name(buf.get_end_iter(), bout[1:-1], "code")
                else: buf.insert(buf.get_end_iter(), re.sub(r"^#+\s*", "", bout, flags=re.M))

    def bas_de_page():
        vue.scroll_to_mark(buf.get_insert(), 0, False, 0, 1); return False

    def demander(question, aff, copie=False):
        if etat["occupe"]: return
        if buf.get_char_count(): buf.insert(buf.get_end_iter(), "\n\n")
        buf.insert_with_tags_by_name(buf.get_end_iter(), aff + "\n", "question")
        buf.create_mark("rep", buf.get_end_iter(), True)
        etat.update(occupe=True, stop=False, rep=""); etat["hist"].append({"role": "user", "content": question})
        chaud = " (modèle déjà en mémoire)" if instantane() else " (sur le processeur : 10 à 30 s avant les premiers mots)"
        statut.set_text(f"⏳ {etat['m']} réfléchit…{chaud}"); boutons()
        t0 = time.time()
        def morceau(t):
            def aj():
                etat["rep"] += t; buf.insert(buf.get_end_iter(), t); buf.place_cursor(buf.get_end_iter()); bas_de_page(); return False
            GLib.idle_add(aj)
        def fini(err=None):
            etat["occupe"] = False
            if err: buf.insert(buf.get_end_iter(), f"\n⚠️ {err}"); statut.set_text("⚠️ erreur")
            else:
                etat["hist"].append({"role": "assistant", "content": etat["rep"]}); joli(etat["rep"])
                fait = ""
                if copie and etat["rep"].strip() and not etat["stop"]:
                    copier(nettoyer(etat["rep"])); fait = " · 📋 copié, Ctrl+V pour coller"
                statut.set_text(f"✓ {etat['m']} · {time.time() - t0:.0f} s" + (" · arrêté" if etat["stop"] else "") + fait + " · Échap pour fermer")
            boutons(); GLib.idle_add(bas_de_page); return False
        def travail():
            if not ollama_pret():
                GLib.idle_add(fini, "Ollama ne répond pas. Lance-le avec : ollama serve"); return
            try: discuter(etat["hist"], etat["m"], morceau, lambda: etat["stop"]); GLib.idle_add(fini)
            except Exception as ex: GLib.idle_add(fini, str(ex))
        threading.Thread(target=travail, daemon=True).start()

    def envoyer(*_):
        q = champ.get_text().strip()
        if q: champ.set_text(""); demander(q, "❓ " + q)
    def changer(*_):
        etat["m"] = MODELES[(MODELES.index(etat["m"]) + 1) % len(MODELES)]; set_modele(etat["m"]); bmod.set_label(NOMS[etat["m"]])
    def nouveau(*_): etat.update(hist=[], rep=""); buf.set_text(""); statut.set_text(""); boutons(); champ.grab_focus()

    champ.connect("activate", envoyer)
    bmod.connect("clicked", changer)
    bcop.connect("clicked", lambda *_: (copier(nettoyer(etat["rep"])), statut.set_text("📋 copié")))
    bcmd.connect("clicked", lambda *_: (copier(premiere_commande(etat["rep"])), statut.set_text("📋 commande copiée")))
    bplus.connect("clicked", lambda *_: demander("Donne plus de détails, avec un exemple concret.", "🔁 Plus de détails"))
    bstop.connect("clicked", lambda *_: etat.update(stop=True))
    bnouv.connect("clicked", nouveau)
    bsel.connect("clicked", lambda *_: (moi("expliquer"), Gtk.main_quit()))
    bfer.connect("clicked", lambda *_: Gtk.main_quit())

    win.show_all(); boutons(); champ.grab_focus()
    if prompt is not None: demander(prompt, affiche, auto_copie)
    Gtk.main()

def une_seule_fenetre():
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/IA.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != os.getpid() and int(pid) != os.getppid():
            try:
                cmd = open(f"/proc/{pid}/cmdline").read()
                if "prechauffer" in cmd or "humeur" in cmd: continue
                os.kill(int(pid), 15)
            except OSError: pass

# ───────────────────────────── actions ─────────────────────────────
def action_texte(nom, t, origine="sélection"):
    titre, emo, consigne, copie = ACTIONS[nom]
    if not t: notif("🤖 Rien de sélectionné", "Sélectionne du texte, puis Super+Alt+I"); return
    une_seule_fenetre()
    ligne1 = t.splitlines()[0][:70] + ("…" if len(t) > 70 or "\n" in t else "")
    fenetre(f"{titre} · {origine}", t, consigne.format(t=couper(t)), f"{emo} {ligne1}", copie)

MENU_SEL = [("🔎  Expliquer", "expliquer"), ("🌐  Traduire en français", "traduire"),
            ("✏️  Corriger l'orthographe  → corrigé et copié", "corriger"),
            ("💬  Reformuler plus poli  → copié", "poli"), ("💬  Reformuler plus court  → copié", "court"),
            ("💬  Reformuler plus pro  → copié", "pro"), ("📝  Résumer", "resumer")]

def menu_selection(t=None, origine="sélection"):
    t = selection() if t is None else t
    if not t: notif("🤖 Rien de sélectionné", "Sélectionne du texte, puis Super+Alt+I"); return
    lignes = (["↩️  Retour"] if os.environ.get("MENU_RETOUR") else []) + [a for a, _ in MENU_SEL]
    r = rofi("🤖 " + origine.capitalize(), lignes, mesg=esc(apercu(t, 4)))
    if r.startswith(("←", "↩️")): retour(); return
    for a, nom in MENU_SEL:
        if r == a: action_texte(nom, t, origine); return

def ocr_zone():
    if manque("tesseract", "tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng") or manque("slurp", "slurp") or manque("grim", "grim"): return ""
    z = subprocess.run(["slurp"], capture_output=True, text=True).stdout.strip()
    if not z: return ""
    img = os.path.join(ETAT, "capture.png")
    if subprocess.run(["grim", "-g", z, "-s", "2", img]).returncode: subprocess.run(["grim", "-g", z, img])
    langs = "fra+eng" if "fra" in subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout.split() else "eng"
    t = subprocess.run(["tesseract", img, "-", "-l", langs, "--psm", "6"], capture_output=True, text=True).stdout
    try: os.remove(img)
    except OSError: pass
    return re.sub(r"\n{3,}", "\n\n", "\n".join(l.rstrip() for l in t.splitlines())).strip()

def capture():
    time.sleep(0.2)
    t = ocr_zone()
    if not t: notif("🔤 Aucun texte trouvé dans la zone"); return
    menu_selection(t, "capture d'écran")

# ── notes ──
def sp_module():
    spec = importlib.util.spec_from_file_location("spw", f"{U}/superprod/sp-waybar.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def cases_vers_sp(rep):
    cases = [m.group(1).strip() for m in re.finditer(r"^\s*[-*]\s\[ \]\s+(.+)$", rep, re.M)]
    if not cases: return "⚠️ aucune case ☐ dans la réponse"
    try:
        m = sp_module()
        for c in cases: m.api("POST", "/tasks", {"title": c[:200], "dueDay": dt.date.today().isoformat()})
        try: m.rafraichir()
        except Exception: pass
        return f"✅ {len(cases)} tâche{'s' if len(cases) > 1 else ''} ajoutée{'s' if len(cases) > 1 else ''} à Super Productivity (aujourd'hui)"
    except Exception:
        return "❌ Super Productivity : fermé ou API locale désactivée"

def sauver_avant(f):
    d = os.path.join(ETAT, "notes-avant"); os.makedirs(d, exist_ok=True)
    shutil.copy2(f, os.path.join(d, f"{dt.datetime.now():%Y-%m-%d_%Hh%M%S}_" + os.path.basename(f)))

def ajouter_note(f, titre):
    def fn(rep):
        sauver_avant(f)
        with open(f, "a", encoding="utf-8") as h: h.write(f"\n\n## {titre}\n{nettoyer(rep)}\n")
        return "➕ ajouté à la fin de la note"
    return fn

def remplacer_note(f):
    def fn(rep):
        sauver_avant(f); open(f, "w", encoding="utf-8").write(nettoyer(rep) + "\n")
        return "✍️ note remplacée (l'ancienne version est gardée dans ~/.local/state/ia-locale/notes-avant)"
    return fn

def note(nom, f):
    try: t = open(f, encoding="utf-8").read().strip()
    except OSError: notif("🤖 Note introuvable", f); return
    if not t: notif("🤖 La note est vide"); return
    une_seule_fenetre()
    titre_note = os.path.basename(f)
    if nom == "resumer":
        fenetre("Résumer la note", t, ACTIONS["resumer"][2].format(t=couper(t)), f"📝 {titre_note}",
                extras=[("➕ Ajouter à la note", ajouter_note(f, "🤖 Résumé"))])
    elif nom == "cases":
        fenetre("La note en cases ☐", t, P_CASES.format(t=couper(t)), f"☐ {titre_note}",
                extras=[("✅ Chaque case → SP", cases_vers_sp), ("➕ Ajouter à la note", ajouter_note(f, "☐ Tâches"))])
    elif nom == "corriger":
        fenetre("Corriger la note", t, ACTIONS["corriger"][2].format(t=couper(t, 8000)), f"✏️ {titre_note}",
                extras=[("✍️ Remplacer la note", remplacer_note(f))])

def menu_note():
    """depuis le menu IA : choisir la note en cours (la plus récente) puis l'action"""
    d = os.path.expanduser("~/Notes")
    fs = sorted([x for x in glob.glob(os.path.join(d, "*.md"))], key=os.path.getmtime, reverse=True)[:15]
    if not fs: notif("📝 Aucune note dans ~/Notes"); return
    r = rofi("📝 Quelle note ?", [("✏️ " if i == 0 else "📄 ") + os.path.basename(x) for i, x in enumerate(fs)],
             mesg="La plus récente en premier (celle que tu viens de modifier)")
    if not r: retour(); return
    f = os.path.join(d, r.split(" ", 1)[1])
    a = rofi("🤖 " + os.path.basename(f), ["📝  Résumer", "☐  En cases ☐ (→ tâches Super Productivity)", "✏️  Corriger"])
    nom = {"📝": "resumer", "☐": "cases", "✏️": "corriger"}.get(a.split(" ", 1)[0]) if a else None
    if nom: note(nom, f)

# ── cyber ──
def scan():
    fs = sorted(glob.glob(os.path.join(LOOT, "*")), key=os.path.getmtime, reverse=True)
    fs = [x for x in fs if os.path.isfile(x)][:20]
    if not fs: notif("🛡️ Aucun résultat dans ~/Pentest/loot", "Lance d'abord un scan depuis le menu 🛡️ Cyber"); return
    def lib(x):
        n = os.path.basename(x); age = dt.datetime.fromtimestamp(os.path.getmtime(x)).strftime("%d/%m %H:%M")
        emo = "🎯" if n.startswith("nmap") else "🕷️" if n.startswith("nikto") else "📄"
        return f"{emo} {n}   ·  {age}"
    _tete = ["↩️  Retour"] if os.environ.get("MENU_RETOUR") else []
    lignes = _tete + [lib(x) for x in fs]
    r = rofi("🛡️ Expliquer quel scan ?", lignes, mesg="Le plus récent en premier · résultats de ~/Pentest/loot")
    if not r or r.startswith(("←", "↩️")): retour(); return
    f = fs[lignes.index(r) - len(_tete)]
    try: t = open(f, encoding="utf-8", errors="replace").read().strip()
    except OSError: return
    if not t: notif("🛡️ Ce fichier est vide"); return
    n = os.path.basename(f); outil = n.split("_")[0] if "_" in n else n
    une_seule_fenetre()
    fenetre(f"Expliquer ce scan · {n}", t, P_SCAN.format(o=outil, t=couper(t, 7000)), f"🛡️ {n}")

# ── résumé du jour ──
def jour():
    try:
        spec = importlib.util.spec_from_file_location("resume", f"{U}/Resume.py")
        r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
        rv, ta = r.rendezvous(), r.taches()
    except Exception: rv, ta = [], None
    if ta is None: notif("☀️ Super Productivity est fermé", "Ouvre-le pour que l'IA voie tes tâches")
    if not rv and not ta: notif("☀️ Rien de prévu aujourd'hui", "Aucun rendez-vous ni tâche Super Productivity"); return
    rvt = "\n".join(f"- {h or 'journée'} : {t}" for h, t in rv) or "- aucun"
    tat = "\n".join(f"- {h + ' : ' if h else ''}{t}" for h, t, _i in (ta or [])) or "- aucune"
    n = dt.datetime.now(); jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    une_seule_fenetre()
    fenetre("Par quoi commencer aujourd'hui ?", f"📅 Rendez-vous\n{rvt}\n✅ Tâches\n{tat}",
            P_JOUR.format(d=f"{jours[n.weekday()]} {n:%d/%m}", h=f"{n:%H:%M}", rv=rvt, ta=tat), "☀️ Mon programme du jour")

# ── musique ──
def titre():
    def pc(f):
        return subprocess.run(["playerctl", "metadata", "--format", f], capture_output=True, text=True).stdout.strip()
    if manque("playerctl", "playerctl"): return
    ti, ar, al = pc("{{title}}"), pc("{{artist}}"), pc("{{album}}")
    if not ti:
        url = pc("{{xesam:url}}")
        ti = os.path.splitext(os.path.basename(urllib.parse.unquote(url)))[0] if url else ""
    if not ti: notif("🎵 Aucune musique en cours"); return
    if not ar:      # fichier sans étiquettes : on devine l'artiste avec le dossier (~/Musique/genre/artiste/…)
        m = re.search(r"/Musique/([^/]+)/([^/]+)/", urllib.parse.unquote(pc("{{xesam:url}}")))
        ar = m.group(2).replace("_", " ") if m else "un artiste inconnu"
        if " - " in ti and ar == "un artiste inconnu": ar, ti = ti.split(" - ", 1)
    une_seule_fenetre()
    fenetre("Parle-moi de ce titre", f"🎵 {ti}\n👤 {ar}" + (f"\n💿 {al}" if al else ""),
            P_TITRE.format(ti=ti, ar=ar, al=f" (album « {al} »)" if al else ""), f"🎵 {ti} — {ar}")

def catalogue():
    try: pistes = [l.strip() for l in open(MUSIQUE, encoding="utf-8") if l.strip()]
    except OSError: return {}, []
    groupes = {}
    for p in pistes:
        i = p.find("/Musique/"); rel = p[i + 9:] if i >= 0 else os.path.basename(p)
        parts = rel.split("/")
        g = f"{parts[0]} / {parts[1].replace('_', ' ')}" if len(parts) > 2 else f"{parts[0]} / (titres seuls)"
        groupes.setdefault(g, []).append(p)
    return groupes, pistes

def humeur():
    if manque("mpv", "mpv"): return
    groupes, pistes = catalogue()
    if not pistes: notif("🎧 Liste de musique introuvable", "Ouvre une fois la grille ♪ Tous les titres pour la créer"); return
    choix = ["😌  calme", "💻  pour coder", "🔥  motivation", "🎉  fête", "🌧️  mélancolique", "🌙  le soir, pour se poser"]
    r = rofi("🎧 Humeur (ou écris la tienne)", (["↩️  Retour"] if os.environ.get("MENU_RETOUR") else []) + choix, libre=True,
             mesg="Choisis ou tape une humeur : l'IA choisit des artistes de ta musique, puis mpv la joue")
    if not r: return
    if r.startswith(("←", "↩️")): retour(); return
    h = re.sub(r"^\W+\s*", "", r).strip() or r
    notif("🎧 Playlist d'humeur", f"« {h} » : l'IA choisit dans ta musique…")
    noms = sorted(groupes)
    ok = []
    if ollama_pret():
        try:
            rep = demander_court(P_HUMEUR.format(c="\n".join(noms), h=h))
            bas = {n.lower(): n for n in noms}
            for l in rep.splitlines():
                l = re.sub(r"^[\s\-*•\d.)]+", "", l).strip().strip("`\"«» ").lower()
                if l in bas and bas[l] not in ok: ok.append(bas[l])
                else:
                    for k, n in bas.items():
                        if l and len(l) > 3 and (l in k or k.split(" / ")[-1] == l.split(" / ")[-1]) and n not in ok: ok.append(n); break
        except Exception: pass
    liste = [p for g in ok for p in groupes[g]]
    if not liste: liste = list(pistes); ok = ["(au hasard : l'IA n'a rien trouvé)"]
    random.shuffle(liste); liste = liste[:60]
    pl = os.path.join(ETAT, "humeur.m3u"); open(pl, "w", encoding="utf-8").write("\n".join(liste) + "\n")
    subprocess.run(["pkill", "-f", "mpv.*--no-video"]); time.sleep(0.2)
    subprocess.Popen(["setsid", "-f", "mpv", "--no-video", "--title=AlbumPicker", "--input-ipc-server=/tmp/mpv-sica.sock", f"--playlist={pl}"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    notif(f"🎧 Playlist « {h} » · {len(liste)} titres", "\n".join("• " + g for g in ok[:8]))

# ── réglages ──
def basculer_instantane():
    oui = not instantane(); ecrire_conf("instantane", "oui" if oui else "non")
    if oui:
        notif("⚡ Démarrage instantané : oui", f"Chargement de {modele()} en mémoire (~3 Go de RAM)…")
        ok = charger_modele(True)
        notif("⚡ Prêt" if ok else "⚠️ Ollama ne répond pas", "La 1re question partira tout de suite" if ok else "Il sera chargé à la prochaine question")
    else:
        charger_modele(False); notif("⚡ Démarrage instantané : non", "Mémoire libérée · le modèle se charge à chaque 1re question")

def menu():
    m = modele()
    lignes = [
        ("💬  Question rapide", "question"),
        ("── SUR LE TEXTE SÉLECTIONNÉ ──", None),
        ("🔎  Expliquer", "a:expliquer"), ("🌐  Traduire", "a:traduire"), ("✏️  Corriger  → copié", "a:corriger"),
        ("💬  Reformuler (poli · court · pro)…", "sel"), ("📝  Résumer", "a:resumer"),
        ("── ÉCRAN ──", None),
        ("🔤  Capture d'une zone → lire le texte → expliquer / traduire", "capture"),
        ("🔤  OCR : lire une zone → texte copié (sans IA)", "ocr"),
        ("🔤🌐  OCR : lire une zone et la traduire (sans IA)", "ocrtrad"),
        ("── TES OUTILS ──", None),
        ("📝  Note en cours → résumer · en cases ☐ (→ tâches SP) · corriger", "note"),
        ("🛡️  Expliquer ce scan (nmap / nikto de ~/Pentest/loot)", "scan"),
        ("☀️  Par quoi commencer aujourd'hui ? (tâches SP + rendez-vous)", "jour"),
        ("🖥️  Clishe : parler à ton terminal en français (menu complet)", "clishe"),
        ("── 🎵 MUSIQUE ──", None),
        ("🎵  Parle-moi de ce titre", "titre"),
        ("🎧  Playlist d'humeur (calme, pour coder, motivation…)", "humeur"),
        ("── RÉGLAGES ──", None),
        (f"⚡  Démarrage instantané : {'oui' if instantane() else 'non'}  (modèle gardé en mémoire, ~3 Go de RAM)", "instantane"),
        (f"⚡  Modèles d'IA : {m} (changer, télécharger un plus rapide, mesurer la vitesse)", "hub"),
    ]
    if RETOUR_ORIG: lignes.insert(1, ("↩️  Retour", "retour"))
    sel = selection()
    mesg = ("Sélection : " + esc(sel.splitlines()[0][:80])) if sel else "Rien de sélectionné : les actions « texte » le demanderont"
    r = rofi("🤖 IA locale", [l for l, _ in lignes], mesg=mesg)
    if not r: return
    k = dict(lignes).get(r)
    if k is None: return menu()                       # un titre de section : on rouvre
    os.environ["MENU_RETOUR"] = f"python3 {os.path.abspath(__file__)}"
    if k == "question": une_seule_fenetre(); fenetre()
    elif k.startswith("a:"): action_texte(k[2:], sel)
    elif k == "sel": menu_selection(sel)
    elif k == "capture": capture()
    elif k == "note": menu_note()
    elif k == "scan": scan()
    elif k == "jour": jour()
    elif k == "titre": titre()
    elif k == "clishe": subprocess.Popen(["setsid", "-f", "bash", os.path.join(U, "Clishe.sh")], env=dict(os.environ))
    elif k in ("ocr", "ocrtrad"): time.sleep(0.2); subprocess.Popen(["setsid", "-f", "bash", os.path.join(U, "Texte.sh"), "ocr" if k == "ocr" else "ocr-traduire"], env=dict(os.environ))
    elif k == "humeur": humeur()
    elif k == "instantane": basculer_instantane(); menu()
    elif k == "modele":
        set_modele(MODELES[(MODELES.index(m) + 1) % len(MODELES)])
        if instantane(): threading.Thread(target=charger_modele, args=(True,)).start()
        menu()
    elif k == "hub": subprocess.Popen(["setsid", "-f", "bash", os.path.join(U, "ModelesIA.sh")], env=dict(os.environ))
    elif k == "guide": subprocess.Popen(["setsid", "-f", "python3", f"{U}/Guide.py", "ia"])
    elif k == "retour": subprocess.Popen(["setsid", "-f", "bash", "-c", RETOUR_ORIG])

if __name__ == "__main__":
    a = sys.argv[1:]
    c = a[0] if a else ""
    if os.path.basename(sys.argv[0]) == "ia": terminal(a)
    elif c == "modele":
        m = MODELES[(MODELES.index(modele()) + 1) % len(MODELES)]; set_modele(m)
        notif("🤖 IA locale", f"Modèle : {NOMS[m]}")
    elif c == "prechauffer":
        if instantane(): charger_modele(True)
    elif c == "instantane": basculer_instantane()
    elif c == "question": une_seule_fenetre(); fenetre()
    elif c == "expliquer": menu_selection()
    elif c == "action" and len(a) > 1 and a[1] in ACTIONS: action_texte(a[1], selection())
    elif c == "capture": capture()
    elif c == "note" and len(a) > 2: note(a[1], a[2])
    elif c == "note": menu_note()
    elif c == "scan": scan()
    elif c == "jour": jour()
    elif c == "titre": titre()
    elif c == "humeur": humeur()
    elif c == "menu": menu()                          # l'ancien menu Rofi (au cas où)
    else: os.execvp("python3", ["python3", os.path.join(U, "IAPoste.py")])   # sans argument : la fenêtre IA (18/11)
