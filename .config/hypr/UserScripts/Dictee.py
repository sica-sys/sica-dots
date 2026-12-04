#!/usr/bin/env python3
"""🎙️ Dictée vocale : tu parles, le texte s'écrit là où est ton curseur (dans n'importe quelle application). Tout reste sur ton PC.
   Dictee.py basculer → lance l'écoute ; un 2e appel l'arrête, transcrit et tape le texte (clic sur 🎙️ dans la Waybar, ou Super+Z → Barres)
   Dictee.py menu     → réglages (clic droit sur 🎙️) : aide, langue, ponctuation à la voix, modèle, dernières dictées, installation
   Dictee.py waybar   → texte JSON de la pastille (🎙️ au repos, 🔴 pendant l'écoute)
   Dictee.py etat     → vérifie ce qui est installé (terminal)
   Dictee.py installer → (une seule fois, dans un terminal) copie la commande d'installation du moteur
Moteur : faster-whisper (reconnaissance vocale libre, sur ton processeur, sans internet une fois le modèle téléchargé). Micro : pw-record (PipeWire).
Réglages dans ~/.local/state/dictee.json, historique dans ~/.local/state/dictee-historique.json."""
import os, sys, re, json, time, shutil, signal, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ETAT = os.path.expanduser("~/.local/state")
REGL = os.path.join(ETAT, "dictee.json")
HIST = os.path.join(ETAT, "dictee-historique.json")
SESSION = os.path.join(ETAT, "dictee-session.json")        # présent pendant l'écoute : {"pid":…, "wav":…, "t":…}
OCCUPE = os.path.join(ETAT, "dictee-occupe")                # présent pendant la transcription
WAV_DIR = "/tmp/dictee"
SIGNAL = "16"
MAX_SEC = 300                                               # filet de sécurité : l'écoute s'arrête toute seule après 5 minutes
AIDE = "❓  Comment ça marche ?"
EXPLICATION = [
    "🎙️ Un clic sur le micro de la Waybar (ou Super+Z → Barres → Dictée vocale) lance l'écoute ; il devient 🔴. Parle normalement.",
    "⏹️ Un 2e clic arrête, transcrit ta voix en texte (quelques secondes) et le TAPE là où est ton curseur : traitement de texte, navigateur, terminal, Neovim…",
    "🔒 Tout se passe sur ton PC : le micro est enregistré dans un fichier temporaire, transcrit par faster-whisper, puis le fichier est effacé. Rien ne part sur internet (sauf le téléchargement du modèle, une seule fois).",
    "✍️ Ponctuation à la voix (réglable) : dis « virgule », « point », « point d'interrogation », « à la ligne », « deux points »… et ils s'écrivent.",
    "🌍 Langue = celle que tu PARLES : français, anglais, automatique ; ou « français → anglais (traduit) » : tu parles français, le texte anglais s'écrit (traduction faite sur ton PC, vers l'anglais seulement). Modèle : « base » (rapide) ou « small » (plus juste, un peu plus lent sur ton ThinkPad).",
    "📜 Les 10 dernières dictées sont gardées : tu peux en recopier une dans le presse-papiers si le texte est tombé au mauvais endroit.",
]
CMD_INSTALL = ('pip install --user --break-system-packages faster-whisper && '
               'python3 -c "from faster_whisper import WhisperModel; WhisperModel(\'small\', device=\'cpu\', compute_type=\'int8\'); print(\'Modèle small prêt\')"')
LANGUES = [("fr", "français"), ("en", "anglais"), ("auto", "automatique"), ("fr>en", "français → anglais (traduit)")]


# ───────────── réglages ─────────────
def reglages():
    r = {"langue": "fr", "modele": "small", "ponctuation": True}
    try:
        with open(REGL, encoding="utf8") as f: r.update({k: v for k, v in json.load(f).items() if k in r})
    except (OSError, ValueError, AttributeError):
        pass
    return r


def sauver_reglages(r):
    os.makedirs(ETAT, exist_ok=True)
    with open(REGL + ".t", "w", encoding="utf8") as f: json.dump(r, f, ensure_ascii=False)
    os.replace(REGL + ".t", REGL)


def historique():
    try:
        with open(HIST, encoding="utf8") as f: return [x for x in json.load(f) if isinstance(x, dict) and x.get("texte")]
    except (OSError, ValueError):
        return []


def noter(texte):
    h = historique(); h.append({"texte": texte, "quand": time.strftime("%d/%m %H:%M")})
    os.makedirs(ETAT, exist_ok=True)
    with open(HIST + ".t", "w", encoding="utf8") as f: json.dump(h[-10:], f, ensure_ascii=False)
    os.replace(HIST + ".t", HIST)


def signaler(): subprocess.run(["pkill", "-RTMIN+" + SIGNAL, "-x", "waybar"], stderr=subprocess.DEVNULL)


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Dictée", "-t", "3500", t, c])


# ───────────── écoute ─────────────
def session():
    try:
        with open(SESSION, encoding="utf8") as f: s = json.load(f)
        os.kill(int(s["pid"]), 0)
        return s
    except (OSError, ValueError, KeyError, TypeError):
        try: os.remove(SESSION)
        except OSError: pass
        return None


def commande_micro(wav):
    if shutil.which("pw-record"): return ["pw-record", "--rate", "16000", "--channels", "1", "--format", "s16", wav]
    if shutil.which("parecord"): return ["parecord", "--rate=16000", "--channels=1", "--file-format=wav", wav]
    if shutil.which("arecord"): return ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", wav]
    return None


def demarrer():
    os.makedirs(WAV_DIR, exist_ok=True); os.makedirs(ETAT, exist_ok=True)
    wav = os.path.join(WAV_DIR, f"dictee-{int(time.time())}.wav")
    cmd = commande_micro(wav)
    if not cmd: notif("🎙️ Pas de micro utilisable", "Il manque pw-record (PipeWire), parecord ou arecord."); return
    if not moteur_ok(): notif("🎙️ Moteur de dictée absent", "Installe-le une fois : dans un terminal, lance « python3 ~/.config/hypr/UserScripts/Dictee.py installer » (copie la commande), puis colle-la."); return
    p = subprocess.Popen(["timeout", str(MAX_SEC)] + cmd if shutil.which("timeout") else cmd, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(SESSION, "w", encoding="utf8") as f: json.dump({"pid": p.pid, "wav": wav, "t": time.time()}, f)
    signaler(); notif("🔴 Je t'écoute", "Reclique sur 🎙️ pour arrêter et écrire le texte.")


def arreter_et_ecrire():
    s = session()
    if not s: return
    try: os.killpg(int(s["pid"]), signal.SIGINT)
    except OSError:
        try: os.kill(int(s["pid"]), signal.SIGINT)
        except OSError: pass
    for _ in range(30):                                      # on laisse l'enregistreur finir d'écrire le fichier
        try: os.kill(int(s["pid"]), 0)
        except OSError: break
        time.sleep(0.1)
    try: os.remove(SESSION)
    except OSError: pass
    wav = s["wav"]
    if not os.path.isfile(wav) or os.path.getsize(wav) < 4000:
        signaler(); notif("🎙️ Rien entendu", "Vérifie ton micro."); return
    open(OCCUPE, "w").close(); signaler()
    try:
        r = reglages()
        texte = transcrire(wav, r["langue"], r["modele"])
        if not texte: notif("🎙️ Je n'ai rien compris", "Parle un peu plus fort ou plus près du micro."); return
        if r["ponctuation"]: texte = ponctuer(texte, "en" if r["langue"] == "fr>en" else r["langue"])
        taper(texte); noter(texte)
    except Exception as e:
        notif("🎙️ Erreur de dictée", str(e)[:140])
    finally:
        try: os.remove(OCCUPE)
        except OSError: pass
        try: os.remove(wav)
        except OSError: pass
        signaler()


def basculer():
    if os.path.exists(OCCUPE): notif("🎙️ Transcription en cours…"); return
    if session(): arreter_et_ecrire()
    else: demarrer()


# ───────────── transcription et écriture ─────────────
def moteur_ok():
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def lire_wav(chemin):
    """Lit le .wav nous-mêmes (16 bits) → tableau de nombres entre -1 et 1 à 16 kHz. On évite ainsi la bibliothèque « av » de faster-whisper,
    qui plante avec certaines versions (« open() got an unexpected keyword argument 'metadata_errors' »)."""
    import wave
    import numpy as np
    with wave.open(chemin, "rb") as w:
        n, cx, taux, larg = w.getnframes(), w.getnchannels(), w.getframerate(), w.getsampwidth()
        brut = w.readframes(n)
    if larg != 2: raise ValueError("format audio inattendu")
    a = np.frombuffer(brut, dtype=np.int16).astype(np.float32) / 32768.0
    if cx > 1: a = a.reshape(-1, cx).mean(axis=1)
    if taux != 16000 and len(a): a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / taux)), np.arange(len(a)), a).astype(np.float32)
    return a


def transcrire(wav, langue, modele):
    from faster_whisper import WhisperModel
    os.environ["HF_HUB_OFFLINE"] = "1"                       # d'abord hors ligne : aucun accès réseau, même pas pour chercher une mise à jour
    try:
        m = WhisperModel(modele, device="cpu", compute_type="int8")
    except Exception:                                         # modèle jamais téléchargé (ex. « base ») : on le télécharge UNE fois, avec internet
        os.environ["HF_HUB_OFFLINE"] = "0"
        try:
            import huggingface_hub.constants as hc; hc.HF_HUB_OFFLINE = False
        except Exception: pass
        notif("🎙️ Téléchargement du modèle « " + modele + " »", "Une seule fois, avec internet. Un peu de patience.")
        m = WhisperModel(modele, device="cpu", compute_type="int8")
    try: audio = lire_wav(wav)
    except Exception: audio = wav                            # plan B : on laisse faster-whisper lire le fichier
    tache = "translate" if langue == "fr>en" else "transcribe"            # « fr>en » : tu parles français, le texte anglais s'écrit
    lg = "fr" if langue == "fr>en" else (None if langue == "auto" else langue)
    segs, _ = m.transcribe(audio, language=lg, task=tache, vad_filter=True, beam_size=1)
    return " ".join(s.text.strip() for s in segs).strip()


PONCT_FR = [
    (r"\s*points? d['’]interrogation\b[.,]?", " ?"), (r"\s*points? d['’]exclamation\b[.,]?", " !"),
    (r"\s*points? de suspension\b[.,]?", "…"), (r"\s*deux[- ]points\b[.,]?", " :"), (r"\s*points?[- ]virgule\b[.,]?", " ;"),
    (r"\s*(?:à la ligne|nouvelle ligne)\b[.,]?", "\n"), (r"\s*ouvrez? la parenthèse\b[.,]?", " ("), (r"\s*fermez? la parenthèse\b[.,]?", ")"),
    (r"\s*virgule\b[.,]?", ","), (r"\s*\bpoint\b[.,]?", "."),
]
PONCT_EN = [
    (r"\s*question mark\b[.,]?", "?"), (r"\s*exclamation (?:mark|point)\b[.,]?", "!"), (r"\s*colon\b[.,]?", ":"), (r"\s*semicolon\b[.,]?", ";"),
    (r"\s*(?:new line|newline)\b[.,]?", "\n"), (r"\s*comma\b[.,]?", ","), (r"\s*(?:period|full stop)\b[.,]?", "."),
]


def ponctuer(t, langue):
    for motif, rempl in (PONCT_EN if langue == "en" else PONCT_FR):
        t = re.sub(motif, rempl, t, flags=re.IGNORECASE)
    t = re.sub(r"([.,;:?!])\1+", r"\1", t)                    # « .. » → « . »
    t = re.sub(r"\s+([,.])", r"\1", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n[ \t]+", "\n", t)
    return t.strip()


def taper(texte):
    if shutil.which("wtype"):
        r = subprocess.run(["wtype", "--", texte + " "], capture_output=True)
        if r.returncode == 0: return
    if shutil.which("wl-copy"):                               # plan B : presse-papiers + Ctrl+V
        subprocess.run(["wl-copy"], input=texte, text=True)
        if shutil.which("wtype"): subprocess.run(["wtype", "-M", "ctrl", "v", "-m", "ctrl"])
        else: notif("🎙️ Texte copié", "Colle-le avec Ctrl+V (wtype est absent).")


# ───────────── Waybar ─────────────
def waybar():
    s = session()
    if os.path.exists(OCCUPE): print(json.dumps({"text": "⏳ …", "tooltip": "Dictée : transcription en cours…", "class": "occupe"}, ensure_ascii=False)); return
    if s:
        sec = int(time.time() - s.get("t", time.time()))
        print(json.dumps({"text": f"🔴 {sec // 60}:{sec % 60:02d}", "tooltip": "Dictée : je t'écoute\nClic : arrêter et écrire le texte", "class": "ecoute"}, ensure_ascii=False)); return
    r = reglages()
    lg = dict(LANGUES)[r["langue"]] if r["langue"] in dict(LANGUES) else r["langue"]
    print(json.dumps({"text": "🎙️", "tooltip": f"Dictée vocale ({lg}, modèle {r['modele']})\nClic : dicter · clic droit : réglages", "class": "repos"}, ensure_ascii=False))


# ───────────── rofi ─────────────
def theme():
    try:
        p = subprocess.run(["bash", os.path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
        return ["-theme", p] if p and os.path.isfile(p) else []
    except Exception:
        return []


def rofi(prompt, lignes, mesg=None, lines=10):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, *theme(), "-no-custom", "-theme-str", f"listview {{ lines: {lines}; }} element-icon {{ enabled: false; }}"]
    if mesg: cmd += ["-mesg", mesg]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return None if r.returncode else r.stdout.rstrip("\n")


def court(t, n=80):
    t = t.replace("\n", " ⏎ ")
    return t if len(t) <= n else t[: n - 1] + "…"


def menu():
    while True:
        r = reglages(); ecoute = bool(session())
        lg = dict(LANGUES).get(r["langue"], r["langue"])
        lignes = [AIDE, "⏹️  Arrêter et écrire le texte" if ecoute else "🎙️  Dicter maintenant",
                  f"🌍  Langue : {lg}  (clic = changer)", f"✍️  Ponctuation à la voix : {'oui' if r['ponctuation'] else 'non'}  (clic = changer)",
                  f"🧠  Modèle : {r['modele']}  (base = rapide, small = plus juste)", "📜  Dernières dictées"]
        c = rofi("🎙️ Dictée vocale", lignes, lines=len(lignes))
        if c is None: return
        if c == AIDE: rofi("❓ Comment ça marche ?", EXPLICATION, lines=len(EXPLICATION))
        elif c.startswith(("🎙️", "⏹️")): basculer(); return
        elif c.startswith("🌍"):
            cles = [k for k, _ in LANGUES]; r["langue"] = cles[(cles.index(r["langue"]) + 1) % len(cles)] if r["langue"] in cles else "fr"; sauver_reglages(r)
        elif c.startswith("✍️"): r["ponctuation"] = not r["ponctuation"]; sauver_reglages(r)
        elif c.startswith("🧠"): r["modele"] = "base" if r["modele"] == "small" else "small"; sauver_reglages(r)
        elif c.startswith("📜"): dernieres()


def dernieres():
    h = list(reversed(historique()))
    if not h: notif("🎙️ Aucune dictée pour l'instant"); return
    lignes = [f"{x['quand']}  ·  {court(x['texte'])}" for x in h]
    c = rofi("📜 Recopier laquelle ?", lignes, mesg="Choisis une dictée : elle est copiée dans le presse-papiers (Ctrl+V)", lines=min(len(lignes), 10))
    if c is not None and shutil.which("wl-copy"):
        subprocess.run(["wl-copy"], input=h[lignes.index(c)]["texte"], text=True); notif("📜 Copiée", "Colle avec Ctrl+V")


def installer():
    ok_m, ok_w = moteur_ok(), bool(shutil.which("wtype"))
    mic = [c for c in ("pw-record", "parecord", "arecord") if shutil.which(c)]
    lignes = [f"{'✅' if ok_m else '❌'}  Moteur faster-whisper", f"{'✅' if ok_w else '❌'}  wtype (écrire le texte)", f"{'✅' if mic else '❌'}  Micro ({mic[0] if mic else 'aucun outil trouvé'})"]
    if not ok_m: lignes.append("📋  Copier la commande d'installation du moteur")
    if not ok_w: lignes.append("📋  Copier la commande pour installer wtype")
    c = rofi("🔧 Dictée : vérification", lignes, mesg="Colle la commande copiée dans un terminal, puis reviens ici", lines=len(lignes))
    if c and c.startswith("📋") and shutil.which("wl-copy"):
        cmd = CMD_INSTALL if "moteur" in c else "sudo apt install -y wtype"
        subprocess.run(["wl-copy"], input=cmd, text=True); notif("📋 Commande copiée", "Colle-la dans un terminal (Ctrl+Maj+V dans Kitty).")


def etat_cmd():
    print("moteur faster-whisper :", "ok" if moteur_ok() else "ABSENT")
    print("wtype :", shutil.which("wtype") or "ABSENT")
    print("micro :", next((c for c in ("pw-record", "parecord", "arecord") if shutil.which(c)), "ABSENT"))
    print("réglages :", reglages())


def main():
    a = sys.argv[1:] or ["menu"]
    c = a[0]
    if c == "basculer": basculer()
    elif c == "menu": menu()
    elif c == "waybar": waybar()
    elif c == "etat": etat_cmd()
    elif c == "installer": installer()
    else: print(__doc__)


if __name__ == "__main__":
    main()
