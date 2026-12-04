#!/usr/bin/env python3
"""📶 Signal de ta connexion, quelle qu'elle soit : partage du Galaxy S22 (4G/5G lus par adb), n'importe quel Wi-Fi (école…) ou câble, + vraie qualité d'internet.
   Signal.py waybar    → JSON de la pastille « 📶 5G ▂▄__ 36 % » + infobulle à barres (comme ✳ Claude)
   Signal.py fenetre   → menu déroulant sous la pastille : jauges + graphique en direct (relevé chaque seconde)
   Signal.py menu      → menu rofi (clic droit) : aide, connecter le téléphone, copier un relevé
   Signal.py connecter → passe adb en sans fil (téléphone branché en USB une fois après chaque redémarrage du téléphone)
   Signal.py etat      → relevé dans le terminal
adb lit `dumpsys telephony.registry` sur le téléphone (rien n'est modifié dessus). Historique des 10 dernières minutes :
~/.cache/signal/historique.json ; adresse adb sans fil retenue dans ~/.cache/signal/adb-adresse."""
import os, sys, re, json, time, html, math, fcntl, subprocess, threading, traceback

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
CACHE_DIR = os.path.expanduser("~/.cache/signal")
HIST = os.path.join(CACHE_DIR, "historique.json")
ADRESSE = os.path.join(CACHE_DIR, "adb-adresse")
PORT = 5555
INVALIDE = 2147483647
SIGNAL_WB = "18"
AIDE = "❓  Comment ça marche ?"
EXPLICATION = [
    "📶 La pastille montre le réseau du téléphone (4G, 5G) et sa force en %. Survol = détail en barres, clic = graphique en direct.",
    "🔌 Le PC lit le signal du téléphone avec adb (débogage USB). Après chaque redémarrage du TÉLÉPHONE : branche-le une fois en USB, puis menu → 🔌 Connecter le téléphone. Ensuite tu peux débrancher.",
    "🎯 Pour trouver le meilleur endroit : ouvre le graphique, déplace le téléphone doucement (10 s par endroit) et regarde où la courbe monte.",
    "🟢 vert ≥ 60 % · 🟡 jaune 30 à 60 % · 🔴 rouge < 30 %. Signal = force reçue (dBm), Qualité = signal propre ou brouillé (dB), Internet = vrai test vers 1.1.1.1.",
    "🏫 DNS école : au Cnam, les DNS externes sont bloqués. Clic droit → « DNS école : activer » prend ceux de l'école (ton mot de passe est demandé dans une petite fenêtre). En rentrant : « désactiver ». Si tu oublies, la pastille passe en rouge avec 🏫 ?",
    "🔒 Rien n'est modifié sur le téléphone : on lit seulement ce qu'il affiche. Sans adb, seule la ligne Internet reste.",
]
BANDES = [(0, 599, "B1 · 2100"), (1200, 1949, "B3 · 1800"), (2750, 3449, "B7 · 2600"), (3450, 3799, "B8 · 900"),
          (6150, 6449, "B20 · 800"), (9210, 9659, "B28 · 700"), (9920, 10359, "B32 · 1500"), (37750, 38249, "B38 · 2600")]
VERT, JAUNE, ROUGE, GRIS = "#a6e3a1", "#f9e2af", "#f38ba8", "#a9a3bd"
_VERROUS = []


def run(cmd, t=5):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=t).stdout
    except Exception: return ""


def borne(x): return int(max(0, min(100, round(x))))
def pct_rsrp(d): return None if d is None else borne((d + 125) / 50 * 100)        # -125 dBm = 0 %, -75 dBm = 100 %
def pct_sinr(d): return None if d is None else borne((d + 5) / 30 * 100)          # -5 dB = 0 %, 25 dB = 100 %
def couleur(p): return GRIS if p is None else VERT if p >= 60 else JAUNE if p >= 30 else ROUGE
def niveau(p): return "hors" if p is None else "bon" if p >= 60 else "moyen" if p >= 30 else "faible"


# ───────────── adb ─────────────
def appareils():
    return [l.split("\t")[0] for l in run(["adb", "devices"], 4).splitlines()[1:] if l.endswith("\tdevice")]


def passerelle():
    m = re.search(r"default via (\S+)", run(["ip", "route", "show", "default"], 2))
    return m.group(1) if m else None


def appareil():
    """le téléphone : sans fil d'abord (adresse retenue, réessayée au plus toutes les 30 s), sinon USB"""
    devs = appareils()
    tcp = [d for d in devs if ":" in d]
    if tcp: return tcp[0]
    try: adr = open(ADRESSE).read().strip()
    except OSError: adr = ""
    essai = ADRESSE + ".essai"
    if adr and adr.split(":")[0] == passerelle() and (not os.path.exists(essai) or time.time() - os.path.getmtime(essai) > 30):
        open(essai, "w").close()
        if "connected" in run(["adb", "connect", adr], 4):
            devs = appareils(); tcp = [d for d in devs if ":" in d]
            if tcp: return tcp[0]
    usb = [d for d in devs if ":" not in d]
    return usb[0] if usb else None


def connecter():
    """USB → sans fil : adb tcpip, puis connexion à l'adresse du téléphone (la passerelle du partage de connexion)"""
    usb = [d for d in appareils() if ":" not in d]
    if not usb: return False, "Branche le téléphone en USB (débogage USB activé), puis réessaie."
    gw = passerelle()
    if not gw: return False, "Pas de connexion réseau : active le partage de connexion du téléphone."
    run(["adb", "-s", usb[0], "tcpip", str(PORT)], 8); time.sleep(3)
    adr = f"{gw}:{PORT}"
    if "connected" not in run(["adb", "connect", adr], 6): return False, "Le téléphone ne répond pas en sans fil. Accepte « Autoriser le débogage » sur l'écran."
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(ADRESSE, "w") as f: f.write(adr)
    return True, f"Connecté sans fil ({adr}). Tu peux débrancher le câble."


def entier(m):
    if not m: return None
    v = int(m.group(1))
    return None if v in (INVALIDE, -INVALIDE) or v == 0 else v


def lire_telephone(dev):
    """→ dict : reseau, operateur, bande, lte_rsrp, lte_sinr, nr_rsrp, nr_sinr (None si absent)"""
    out = run(["adb", "-s", dev, "shell", "dumpsys telephony.registry"], 6)
    if "mSignalStrength=" not in out: return None
    r = {"reseau": "?", "operateur": "", "bande": ""}
    for l in out.splitlines():
        if "mSignalStrength=" in l and entier(re.search(r"\brsrp=(-?\d+)", l)) is not None:
            r["lte_rsrp"] = entier(re.search(r"\brsrp=(-?\d+)", l))
            r["lte_sinr"] = entier(re.search(r"\brssnr=(-?\d+)", l))
            r["nr_rsrp"] = entier(re.search(r"ssRsrp = (-?\d+)", l))
            r["nr_sinr"] = entier(re.search(r"ssSinr = (-?\d+)", l))
            break
    for l in out.splitlines():
        if "mServiceState=" in l and "mDataRegState=0(IN_SERVICE)" in l:
            m = re.search(r"mOperatorAlphaShort=([^,]+)", l); r["operateur"] = m.group(1).strip() if m else ""
            m = re.search(r"mChannelNumber=(\d+)", l)
            if m:
                c = int(m.group(1)); r["bande"] = next((n for a, b, n in BANDES if a <= c <= b), "")
            m = re.search(r"getRilDataRadioTechnology=\d+\((\w+)\)", l); r["techno"] = m.group(1) if m else ""
            break
    m = re.search(r"TelephonyDisplayInfo \{network=(\w+), overrideNetwork=(\w+)", out)
    net, over = (m.group(1), m.group(2)) if m else (r.get("techno", ""), "NONE")
    r["reseau"] = ("5G" if over in ("NR_NSA", "NR_NSA_MMWAVE", "NR_ADVANCED") or net == "NR" else
                   "4G+" if over == "LTE_CA" or over == "LTE_ADVANCED_PRO" else "4G" if net.startswith("LTE") else
                   "3G" if net in ("UMTS", "HSPA", "HSPAP", "HSDPA", "HSUPA") else "2G" if net in ("EDGE", "GPRS", "GSM") else net or "?")
    return r


def ping():
    m = re.search(r"time=([\d.]+)", run(["ping", "-c", "1", "-W", "2", "1.1.1.1"], 4))
    return float(m.group(1)) if m else None


def pct_internet(ms, perte):
    if ms is None: return 0
    return borne(100 - max(0, ms - 30) / 3.7 - perte * 2)            # 30 ms = 100 %, 400 ms = 0 %, chaque % perdu coûte 2 points


# ───────────── Wi-Fi et câble ─────────────
def interface():
    m = re.search(r"default via \S+ dev (\S+)", run(["ip", "route", "show", "default"], 2))
    return m.group(1) if m else None


def lire_wifi(dev):
    o = run(["iw", "dev", dev, "link"], 3)
    if "Connected" not in o: return None
    g = lambda r: (re.search(r, o) or [None, None])[1]
    sig, freq, deb = g(r"signal: (-?\d+)"), g(r"freq: ([\d.]+)"), g(r"rx bitrate: ([\d.]+)")
    f = float(freq) if freq else 0
    return {"ssid": g(r"SSID: (.+)") or "Wi-Fi", "dbm": int(sig) if sig else None,
            "bande": "6 GHz" if f > 5925 else "5 GHz" if f > 4900 else "2,4 GHz" if f else "", "debit": float(deb) if deb else None}


def lire_cable(dev):
    try: v = int(open(f"/sys/class/net/{dev}/speed").read())
    except (OSError, ValueError): v = -1
    return {"vitesse": v if v > 0 else None}


def pct_wifi(d): return None if d is None else borne((d + 90) / 60 * 100)          # -90 dBm = 0 %, -30 dBm = 100 %
def pct_debit(m): return None if m is None else borne(m / 300 * 100)              # 300 Mbit/s radio et plus = 100 %


# ───────────── un relevé complet ─────────────
def releve():
    """mode tel (partage du S22 lu par adb) · wifi (n'importe quel Wi-Fi) · cable · aucun ; mêmes champs d'affichage pour tous"""
    ms = ping(); s = {"t": time.time(), "ms": ms, "adb": False}
    dev = interface()
    t = None
    if dev and not dev.startswith(("en", "eth")):
        a = appareil(); t = lire_telephone(a) if a else None
    if t:
        s.update(t); s["adb"] = True; s["mode"] = "tel"
        lte, nr = pct_rsrp(t.get("lte_rsrp")), pct_rsrp(t.get("nr_rsrp"))
        s["signal"] = max([p for p in (lte, nr) if p is not None], default=None)
        q = [p for p in (pct_sinr(t.get("lte_sinr")), pct_sinr(t.get("nr_sinr"))) if p is not None]
        s["qualite"] = max(q) if q else None
        rsrp = t.get("nr_rsrp") if s["signal"] is not None and pct_rsrp(t.get("nr_rsrp")) == s["signal"] else t.get("lte_rsrp")
        sinr = max([v for v in (t.get("lte_sinr"), t.get("nr_sinr")) if v is not None], default=None)
        s.update(court=t.get("reseau", ""), titre=" · ".join(x for x in (t.get("operateur") or "Téléphone", t.get("reseau"), t.get("bande")) if x),
                 sig_txt=dbm(rsrp, "dBm"), qual_nom="Qualité", qual_txt=dbm(sinr, "dB"), qual_aide="signal propre ou brouillé (SINR)",
                 sig_aide="force reçue par le téléphone (RSRP)")
    elif dev and dev.startswith(("en", "eth")):
        c = lire_cable(dev); v = c["vitesse"]
        s.update(mode="cable", signal=100, qualite=100 if v and v >= 1000 else 70 if v else None, court="🔌",
                 titre="Câble" + (f" · {v // 1000} Gbit/s" if v and v >= 1000 else f" · {v} Mbit/s" if v else ""),
                 sig_txt="branché", qual_nom="Vitesse", qual_txt=(f"{v} Mbit/s" if v else ""), qual_aide="vitesse de la prise réseau",
                 sig_aide="connexion par câble : pas d'ondes")
    elif dev:
        w = lire_wifi(dev)
        if w:
            s.update(mode="wifi", signal=pct_wifi(w["dbm"]), qualite=pct_debit(w["debit"]), court="Wi-Fi",
                     titre=" · ".join(x for x in (w["ssid"], w["bande"]) if x), sig_txt=dbm(w["dbm"], "dBm"),
                     qual_nom="Débit radio", qual_txt=(f"{round(w['debit'])} Mbit/s" if w["debit"] else ""),
                     qual_aide="vitesse entre le PC et la borne Wi-Fi", sig_aide="force du Wi-Fi reçue par le PC")
    if "mode" not in s:
        s.update(mode="aucun", signal=None, qualite=None, court="", titre="Pas de connexion", sig_txt="", qual_nom="Qualité", qual_txt="",
                 qual_aide="", sig_aide="")
    return s


def historique():
    try:
        with open(HIST, encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return []


def depuis_changement(h, s):
    """📶 garde seulement les mesures depuis le dernier changement de connexion (téléphone → câble, wifi…) :
    plus de « faux rouge » qui mélange l'ancienne connexion (ou la coupure) avec la nouvelle"""
    mode = s.get("mode"); i = len(h)
    while i > 0 and h[i - 1].get("mode") == mode: i -= 1
    return h[i:]


def noter(s):
    h = depuis_changement([x for x in historique() if s["t"] - x["t"] < 600], s) + [s]
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(HIST + ".t", "w", encoding="utf8") as f: json.dump(h, f)
    os.replace(HIST + ".t", HIST)
    return h


def perte(h, dernier=24):
    l = h[-dernier:]
    return round(100 * sum(1 for x in l if x.get("ms") is None) / len(l)) if l else 0


def barres4(p): n = 0 if p is None else math.ceil(p / 25); return "".join(c if i < n else "_" for i, c in enumerate("▂▄▆█"))
def barre10(p): n = 0 if p is None else round(p / 10); return "▰" * n + "▱" * (10 - n)
def dbm(v, u): return "" if v is None else f"{v} {u}"


def infobulle(s, pp):
    ip = pct_internet(s.get("ms"), pp)
    net = "—" if s.get("ms") is None else f"{round(s['ms'])} ms · {pp} % perdu"
    sig, q = s.get("signal"), s.get("qualite")
    ic = "🔌" if s.get("mode") == "cable" else "📶"
    mot = {"bon": "Bon signal", "moyen": "Signal moyen, ça peut ramer", "faible": "Signal faible : cherche un meilleur endroit", "hors": "Pas de réseau"}[niveau(sig)]
    if s.get("mode") == "cable": mot = "Connexion par câble"
    pied = mot + "\nClic : graphique · clic droit : menu"
    po = portail()
    if po: pied = f"📡 Portail téléphone ouvert · {po[1]} appareil(s) connecté(s)\n" + pied
    if s.get("mode") == "wifi" and os.path.exists(ADRESSE):
        pied += "\n(partage du S22 : 4G/5G visibles une fois adb connecté)"
    lignes = [f"<b>{html.escape(ic + ' ' + s.get('titre', ''))}</b>", "<tt>" +
              (f"Signal    <span foreground='{couleur(sig)}'>{barre10(sig)}</span>  {sig if sig is not None else '—'} %  <span foreground='{GRIS}'>{html.escape(s.get('sig_txt', ''))}</span>\n" if s.get("mode") != "aucun" else "") +
              (f"{s.get('qual_nom', 'Qualité'):<10}<span foreground='{couleur(q)}'>{barre10(q)}</span>  {q if q is not None else '—'} %  <span foreground='{GRIS}'>{html.escape(s.get('qual_txt', ''))}</span>\n" if s.get("mode") != "aucun" else "") +
              f"Internet  <span foreground='{couleur(ip)}'>{barre10(ip)}</span>  {net}" + dns_tt() + "</tt>", "", f"<span foreground='{GRIS}'>{pied}</span>"]
    return "\n".join(lignes)


def dns_tt():
    e = dns_ecole()
    if not e: return ""
    t, d = dns_ligne(e); c = ROUGE if e == "oubli" else GRIS
    return f"\nDNS       <span foreground='{ROUGE if e == 'oubli' else '#cdd6f4'}'>{html.escape(t)}</span>  <span foreground='{c}'>{html.escape(d)}</span>"


def waybar():
    s = releve(); h = noter(s); pp = perte(h); sig = s.get("signal")
    if s["mode"] == "cable": texte = "🔌 " + (s["qual_txt"] or "câble")
    elif s["mode"] == "aucun": texte = "📶 ✕"
    else: texte = f"📶 {s['court']} {barres4(sig)} {sig if sig is not None else '—'} %"
    po = portail()
    if po: texte += " · 📡"
    classe = s["mode"] if s["mode"] in ("cable", "aucun") else niveau(sig)
    e = dns_ecole()
    if e == "ecole": texte += " · 🏫"
    elif e == "oubli":
        texte += " · 🏫 ?"; classe = "faible"              # rouge : mode école oublié à la maison
        if not os.path.exists(DNS_OUBLI):                  # une seule notification
            os.makedirs(CACHE_DIR, exist_ok=True); open(DNS_OUBLI, "w").close()
            notif("🏫 DNS école oublié ?", "Tu n'es plus sur eduroam : clic droit sur 📶 → désactiver, sinon les sites ne s'ouvriront pas.")
    print(json.dumps({"text": texte, "tooltip": infobulle(s, pp), "class": classe}, ensure_ascii=False))


# ───────────── 📡 portail téléphone (Portail.py) ─────────────
PORTAIL = os.path.join(HERE, "Portail.py")
def portail():
    """None si fermé, sinon (True, nombre d'appareils)"""
    e = run([sys.executable, PORTAIL, "etat"], 5).split()
    return (True, int(e[1])) if e and e[0] == "ouvert" else None
def portail_cmd(a): subprocess.Popen([sys.executable, PORTAIL, a], start_new_session=True)


# ───────────── rofi ─────────────
def theme():
    try:
        p = subprocess.run(["bash", os.path.join(HERE, "RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
        return ["-theme", p] if p and os.path.isfile(p) else []
    except Exception: return []


def rofi(prompt, lignes, lines=8):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, *theme(), "-no-custom", "-theme-str", f"listview {{ lines: {lines}; }} element-icon {{ enabled: false; }}"]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return None if r.returncode else r.stdout.rstrip("\n")


# ───────────── 🏫 DNS école (script ~/.local/bin/dns-ecole, ajouté le 30/11) ─────────────
DNS_ECOLE = os.path.expanduser("~/.local/bin/dns-ecole")
DNS_COPIE = "/etc/resolv.conf.maison"                 # existe seulement quand le mode école est actif
DNS_RESEAU_ECOLE = "eduroam"
DNS_OUBLI = os.path.join(CACHE_DIR, "dns-oubli-prevenu")
def dns_ecole():
    """None si le script n'existe pas · « maison » · « ecole » · « oubli » (mode école actif hors du Wi-Fi de l'école)"""
    if not os.path.exists(DNS_ECOLE): return None
    if not os.path.exists(DNS_COPIE): return "maison"
    actives = run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"], 3).splitlines()
    reseaux = [l.rsplit(":", 1)[0] for l in actives if l.endswith(("wireless", "ethernet"))]
    if not reseaux or DNS_RESEAU_ECOLE in reseaux: return "ecole"   # pas connecté du tout : pas d'alerte, le 🏫 reste
    return "oubli"                                                  # connecté à un AUTRE réseau (maison…) : alerte rouge
def dns_serveurs():
    try: return [l.split()[1] for l in open("/etc/resolv.conf") if l.startswith("nameserver")]
    except Exception: return []
def dns_ligne(e):
    """texte de la ligne DNS (infobulle et fenêtre)"""
    d = dns_serveurs(); premier = (d[0] + ("…" if len(d) > 1 else "")) if d else ""
    return {"maison": ("🏠 maison", premier), "ecole": ("🏫 école", premier),
            "oubli": ("🏫 école oublié ?", "clic droit → désactiver")}[e]
def dns_basculer():
    """petite fenêtre kitty flottante : sudo y demande ton mot de passe (rien n'est installé dans le système)"""
    a = "off" if dns_ecole() in ("ecole", "oubli") else "on"
    # syntaxe Lua de ta config Hyprland : fenêtre kitty flottante, centrée ; --hold la garde ouverte pour lire le résultat
    subprocess.run(["hyprctl", "dispatch", f'hl.dsp.exec_cmd("kitty --class dns-ecole -T DNS-ecole --hold {DNS_ECOLE} {a}", '
                    '{ float = true, size = {620, 220}, center = true })'], capture_output=True)
    for _ in range(60):                                # attend la fin (60 s max) puis rafraîchit la pastille
        time.sleep(1)
        if not run(["pgrep", "-f", "class dns-ecole"], 2).strip(): break
    try: os.remove(DNS_OUBLI)
    except OSError: pass
    rafraichir()


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Signal", t, c])
def rafraichir(): subprocess.run(["pkill", "-RTMIN+" + SIGNAL_WB, "-x", "waybar"], stderr=subprocess.DEVNULL)


def texte_releve(s, pp):
    return re.sub(r"<[^>]+>", "", html.unescape(infobulle(s, pp))).rsplit("\n\n", 1)[0]


def menu():
    if subprocess.run(["pkill", "-x", "rofi"]).returncode == 0: return
    po = portail()
    e = dns_ecole()
    lignes = [AIDE] + (["🏫  DNS école : " + ("désactiver (retour maison)" if e in ("ecole", "oubli") else "activer (à l'école)")] if e else [])
    lignes += ["📡  Portail téléphone : " + ("fermer" if po else "ouvrir")]
    if po: lignes += ["🔳  QR code du portail", "📱  Changer le téléphone autorisé", "🔑  Nouveau mot de passe du portail"]
    lignes += ["📈  Ouvrir le graphique", "🔌  Connecter le téléphone (câble → sans fil)", "📋  Copier un relevé"]
    while True:
        c = rofi("📶 Signal du téléphone", lignes, lines=len(lignes))
        if c is None: return
        if c == AIDE: rofi("❓ Comment ça marche ?", EXPLICATION, lines=len(EXPLICATION)); continue
        if c.startswith("🏫"): dns_basculer()
        elif c.startswith("📡"): portail_cmd("basculer")
        elif c.startswith("🔳"): portail_cmd("qr")
        elif c.startswith("📱"): portail_cmd("telephone")
        elif c.startswith("🔑"): portail_cmd("mdp")
        elif c.startswith("📈"): subprocess.Popen([sys.executable, os.path.abspath(__file__), "fenetre"], start_new_session=True)
        elif c.startswith("🔌"):
            ok, m = connecter(); notif("📶 " + ("Téléphone connecté" if ok else "Pas connecté"), m); rafraichir()
        elif c.startswith("📋"):
            s = releve(); h = noter(s); t = time.strftime("%d/%m %H:%M") + " · " + texte_releve(s, perte(h))
            subprocess.run(["wl-copy"], input=t, text=True); notif("📋 Relevé copié", t)
        return


# ───────────── fenêtre (menu déroulant) ─────────────
CSS = """
/* 24/11 : habillage HUD comme Super+Z (poste de contrôle + coins de visée), disposition inchangée · #c678dd = couleur Cava */
window { background-color: transparent; }
.fond { background-color: alpha(#131419, 0.97); border: 1px solid #2b2e38; border-radius: 4px; padding: 14px;
  background-image: linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd);
  background-size: 16px 2px, 2px 16px, 16px 2px, 2px 16px; background-position: left top, left top, right bottom, right bottom; background-repeat: no-repeat; }
label.titre { color: #ecedf2; font-family: "Space Grotesk", sans-serif; font-size: 18px; font-weight: bold; letter-spacing: 1px; }
label.sous { color: #8d92a3; font-family: "JetBrains Mono", monospace; font-size: 10.5px; letter-spacing: 1px; }
label.kanji { color: alpha(#c678dd, 0.55); font-size: 20px; font-weight: bold; }
label.nom { color: #ecedf2; font-size: 13px; }
label.aide { color: #8d92a3; font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 1px; }
label.puce { color: #8d92a3; font-size: 12px; border: 1px solid #2b2e38; border-radius: 4px; padding: 2px 10px; }
.graphe { background-color: alpha(#1a1c23, 0.78); border: 1px solid #2b2e38; border-radius: 4px; padding: 10px;
  background-image: linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd), linear-gradient(#c678dd,#c678dd);
  background-size: 10px 1px, 1px 10px, 10px 1px, 1px 10px; background-position: left top, left top, right bottom, right bottom; background-repeat: no-repeat; }
button { background-image: none; background-color: alpha(#1a1c23, 0.9); color: #ecedf2; border: 1px solid #2b2e38;
         border-radius: 4px; box-shadow: none; text-shadow: none; padding: 5px 12px; }
button:hover { border-color: #c678dd; background-color: alpha(#c678dd, 0.12); }
button.onglet { border: 1px solid #2b2e38; background-color: alpha(#1a1c23, 0.9); color: #8d92a3; padding: 7px; border-radius: 4px; font-weight: bold; }
button.onglet.on { border-color: #c678dd; background-color: alpha(#c678dd, 0.16); color: #ecedf2; box-shadow: inset 0 -2px 0 #c678dd; }
label.logo { border: 1px solid #c678dd; background-color: alpha(#c678dd, 0.16); border-radius: 4px; font-size: 16px; }
label.logo-petit { background-color: alpha(white, 0.06); border-radius: 4px; }
.statut { border: 1px solid alpha(#5fd38d, 0.5); background-color: alpha(#5fd38d, 0.07); border-radius: 4px; padding: 10px 12px; }
.statut.ferme { border-color: #2b2e38; background-color: alpha(#1a1c23, 0.78); }
label.gros { font-family: "Space Grotesk", sans-serif; font-size: 22px; font-weight: bold; color: #5fd38d; }
.stat { background-color: alpha(#1a1c23, 0.78); border: 1px solid #2b2e38; border-radius: 4px; padding: 6px 9px; }
label.chiffre { font-family: "Space Grotesk", sans-serif; font-size: 17px; font-weight: bold; color: #ecedf2; }
.app { background-color: alpha(#1a1c23, 0.78); border: 1px solid #2b2e38; border-radius: 4px; padding: 8px 10px; }
.conf { border: 1px solid #f38ba8; background-color: alpha(#f38ba8, 0.08); border-radius: 4px; padding: 10px; }
button.rouge { color: #f38ba8; border-color: alpha(#f38ba8, 0.6); }
button.rouge:hover { background-color: alpha(#f38ba8, 0.18); }
button.accent { color: #1b1029; border-color: #c678dd; background-color: #c678dd; font-weight: bold; }
label.ok { color: #5fd38d; font-size: 12px; } label.ko { color: #f38ba8; font-size: 12px; }
label.jauges { color: #ecedf2; font-size: 13px; }
label.pied { color: #8d92a3; font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 1px; border-top: 1px solid #2b2e38; padding-top: 8px; }
""".encode()
# 24/11 : « plus arrondi » (demande de Sica) — seulement pour ce menu, les autres fenêtres gardent le style A (4 px)
ARRONDI = b"""
.fond { border-radius: 14px; background-image: none; }
.graphe, .statut, .stat, .app, .conf { border-radius: 12px; background-image: none; }
button, button.onglet { border-radius: 10px; }
label.logo, label.logo-petit { border-radius: 10px; }
label.puce { border-radius: 10px; }
"""
LARGEUR = 420
FENETRE_S = 120                    # le graphique montre les 2 dernières minutes


def fenetre():
    import deroulant
    if not deroulant.basculer("signal"): return
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    try: import CouleurCava; css = CouleurCava.teinter(CSS)
    except Exception: css = CSS
    css += ARRONDI                                       # après teinter : ce menu garde ses coins arrondis (demande de Sica, 24/11)
    GLib.set_prgname("signal")
    w = Gtk.Window(title="📶 Signal"); w.set_size_request(LARGEUR, -1); w.set_resizable(False)
    deroulant.poser(w, LARGEUR, "signal")
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    p = Gtk.CssProvider(); p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def cls(x, *c):
        for k in c: x.get_style_context().add_class(k)
        return x

    fond = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12), "fond"); w.add(fond)
    CASE, ECART = 8, 2                                   # petits carrés : même taille dans les jauges et le graphique
    VIDE = (1, 1, 1, 0.09)

    def hexa(c): return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def carres(cr, x, y, n, k, coul):
        for i in range(n):
            cr.set_source_rgba(*(hexa(coul) + (1,) if i < k else VIDE))
            cr.rectangle(x + i * (CASE + ECART), y, CASE, CASE); cr.fill()

    # ── en-tête : un seul ✕ (ferme le menu, ne touche jamais au portail)
    tete = Gtk.Box(spacing=10); fond.pack_start(tete, False, False, 0)
    ic = cls(Gtk.Label(label="📶"), "logo"); ic.set_size_request(34, 34); tete.pack_start(ic, False, False, 0)
    tt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); tt.set_valign(Gtk.Align.CENTER); tete.pack_start(tt, True, True, 0)
    titre = cls(Gtk.Label(label="Connexion", xalign=0), "titre"); sous = cls(Gtk.Label(label="lecture…", xalign=0), "sous")
    titre.set_ellipsize(3); sous.set_ellipsize(3)
    tt.pack_start(titre, False, False, 0); tt.pack_start(sous, False, False, 0)
    bx = Gtk.Button(label="✕"); bx.set_valign(Gtk.Align.CENTER); bx.set_tooltip_text("Fermer ce menu (ou Échap, ou re-clic sur la pastille)")
    bx.connect("clicked", lambda *_: Gtk.main_quit()); tete.pack_end(bx, False, False, 0)
    kj = cls(Gtk.Label(label="信号"), "kanji"); kj.set_valign(Gtk.Align.CENTER); tete.pack_end(kj, False, False, 0)   # « signal » (style Super+Z)

    # ── onglets (boutons carrés)
    ongl = Gtk.Box(homogeneous=True, spacing=4); fond.pack_start(ongl, False, False, 0)
    pile = Gtk.Stack(); pile.set_hhomogeneous(True); pile.set_vhomogeneous(False); pile.set_interpolate_size(True)
    fond.pack_start(pile, False, False, 0)
    pied = cls(Gtk.Label(xalign=0), "pied"); pied.set_use_markup(True); pied.set_ellipsize(3); fond.pack_end(pied, False, False, 0)
    o_cx, o_po = cls(Gtk.Button(label="📶 Connexion"), "onglet"), cls(Gtk.Button(), "onglet")
    l_po = Gtk.Label(); l_po.set_use_markup(True); o_po.add(l_po)
    ongl.pack_start(o_cx, True, True, 0); ongl.pack_start(o_po, True, True, 0)
    etat = {"h": [x for x in historique() if time.time() - x["t"] < FENETRE_S], "occupe": False, "fin": False, "s": None, "page": "cx"}

    def page(nom):
        etat["page"] = nom; pile.set_visible_child_name(nom)
        for b, n in ((o_cx, "cx"), (o_po, "po")):
            (b.get_style_context().add_class if n == nom else b.get_style_context().remove_class)("on")
        entete()
    o_cx.connect("clicked", lambda *_: page("cx")); o_po.connect("clicked", lambda *_: page("po"))

    # ── page 📶 Connexion : jauges ▰▰▰▱▱ exactement comme l'infobulle de ✳ Claude (texte à chasse fixe)
    pc = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); pile.add_named(pc, "cx")
    jl = cls(Gtk.Label(xalign=0), "jauges"); jl.set_use_markup(True); pc.pack_start(jl, False, False, 0)

    gbox = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "graphe"); pc.pack_start(gbox, False, False, 0)
    hl = Gtk.Box(); gbox.pack_start(hl, False, False, 0)
    hl.pack_start(cls(Gtk.Label(label="SIGNAL · 2 DERNIÈRES MINUTES", xalign=0), "aide"), True, True, 0)
    hl.pack_end(cls(Gtk.Label(label="MAINTENANT →", xalign=1), "aide"), False, False, 0)
    zone = Gtk.DrawingArea(); zone.set_size_request(-1, 110); gbox.pack_start(zone, False, False, 0)
    stats = Gtk.Box(homogeneous=True, spacing=6); pc.pack_start(stats, False, False, 0)
    st_l = {}
    for k in ("meilleur", "pire", "moyenne"):
        b = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "stat"); stats.pack_start(b, True, True, 0)
        b.pack_start(cls(Gtk.Label(label=k, xalign=0), "aide"), False, False, 0)
        st_l[k] = cls(Gtk.Label(label="—", xalign=0), "chiffre"); b.pack_start(st_l[k], False, False, 0)
    gcx = Gtk.Box(homogeneous=True, spacing=6); pc.pack_start(gcx, False, False, 0)

    def copier(*_):
        s = releve(); h = noter(s); t = time.strftime("%d/%m %H:%M") + " · " + texte_releve(s, perte(h))
        subprocess.run(["wl-copy"], input=t, text=True); notif("📋 Relevé copié", t)

    def lire_s22(*_):
        def f():
            ok, m = connecter(); notif("📶 " + ("Téléphone connecté" if ok else "Pas connecté"), m); rafraichir()
        threading.Thread(target=f, daemon=True).start()

    def aide(*_):
        threading.Thread(target=lambda: rofi("❓ Comment ça marche ?", EXPLICATION, lines=len(EXPLICATION)), daemon=True).start()
    for t, f, info in (("📋 Copier", copier, "Copier un relevé"), ("🔌 Lire le S22", lire_s22, "Lire le signal 4G/5G du S22 (adb sans fil)"),
                       ("❓ Aide", aide, "Comment ça marche ?")):
        b = Gtk.Button(label=t); b.set_tooltip_text(info); b.connect("clicked", f); gcx.pack_start(b, True, True, 0)

    # ── page 📡 Portail
    pp_ = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); pile.add_named(pp_, "po")
    statut = cls(Gtk.Box(spacing=10), "statut"); pp_.pack_start(statut, False, False, 0)
    sb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); statut.pack_start(sb, True, True, 0)
    st_t = cls(Gtk.Label(xalign=0), "titre"); st_s = cls(Gtk.Label(xalign=0), "sous"); st_s.set_line_wrap(True)
    sb.pack_start(st_t, False, False, 0); sb.pack_start(st_s, False, False, 0)
    st_n = cls(Gtk.Label(xalign=1), "gros"); st_n.set_use_markup(True); statut.pack_end(st_n, False, False, 0)
    liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); pp_.pack_start(liste, False, False, 0)
    gpo = Gtk.Box(homogeneous=True, spacing=6); pp_.pack_start(gpo, False, False, 0)
    for t, a, info in (("🔳 QR code", "qr", "QR code à scanner avec le téléphone"), ("📱 Autre tél.", "telephone", "Le prochain téléphone qui se connecte devient le seul autorisé"),
                       ("🔑 Nouveau mdp", "mdp", "Nouveau mot de passe (puis rescanner le QR code)")):
        b = Gtk.Button(label=t); b.set_tooltip_text(info); b.connect("clicked", lambda _b, a=a: portail_cmd(a)); gpo.pack_start(b, True, True, 0)
    b_fermer = cls(Gtk.Button(label="⏹️ Fermer le portail"), "rouge"); pp_.pack_start(b_fermer, False, False, 0)
    conf = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8), "conf"); pp_.pack_start(conf, False, False, 0)
    lc = cls(Gtk.Label(label="Ton téléphone sera déconnecté du portail. Fermer quand même ?", xalign=0), "nom"); lc.set_line_wrap(True)
    conf.pack_start(lc, False, False, 0)
    gc = Gtk.Box(homogeneous=True, spacing=6); conf.pack_start(gc, False, False, 0)
    b_non, b_oui = Gtk.Button(label="Non, garder"), cls(Gtk.Button(label="Oui, fermer"), "rouge")
    gc.pack_start(b_non, True, True, 0); gc.pack_start(b_oui, True, True, 0)
    b_ouvrir = cls(Gtk.Button(label="▶️ Ouvrir le portail"), "accent"); pp_.pack_start(b_ouvrir, False, False, 0)
    note = cls(Gtk.Label(xalign=0), "aide"); note.set_line_wrap(True); pp_.pack_start(note, False, False, 0)
    po = {"info": None, "attente": ""}

    def basculer_portail(msg):
        po["attente"] = msg; conf.hide(); portail_cmd("basculer"); montrer_portail(po["info"])
    b_fermer.connect("clicked", lambda *_: (conf.show_all(), b_fermer.hide()))
    b_non.connect("clicked", lambda *_: (conf.hide(), b_fermer.show()))
    b_oui.connect("clicked", lambda *_: basculer_portail("Fermeture… le wifi du PC revient sur la box"))
    b_ouvrir.connect("clicked", lambda *_: basculer_portail("Ouverture…"))

    def appareil_ligne(icone, nom, detail, classe, dbm=None):
        l = cls(Gtk.Box(spacing=10), "app")
        i = cls(Gtk.Label(label=icone), "logo-petit"); i.set_size_request(30, 30); l.pack_start(i, False, False, 0)
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); b.set_valign(Gtk.Align.CENTER); l.pack_start(b, True, True, 0)
        b.pack_start(cls(Gtk.Label(label=nom, xalign=0), "nom"), False, False, 0)
        b.pack_start(cls(Gtk.Label(label=detail, xalign=0), classe), False, False, 0)
        if dbm is not None:
            p = pct_wifi(dbm); z = Gtk.DrawingArea(); z.set_size_request(5 * (CASE + ECART) - ECART, CASE); z.set_valign(Gtk.Align.CENTER)
            z.connect("draw", lambda _z, cr: carres(cr, 0, 0, 5, math.ceil((p or 0) / 20), couleur(p))); l.pack_end(z, False, False, 0)
        return l

    def montrer_portail(info):
        if not info: return False
        if po["attente"] and po["info"] is not None and info["ouvert"] != po["info"]["ouvert"]: po["attente"] = ""
        po["info"] = info; o = info["ouvert"]
        l_po.set_markup("📡 Portail " + ("<span foreground='#a6e3a1'>● ouvert</span>" if o else "<span foreground='#a9a3bd'>○ fermé</span>"))
        ctx = statut.get_style_context(); (ctx.remove_class if o else ctx.add_class)("ferme")
        st_t.set_text("Portail ouvert" if o else "Portail fermé")
        st_s.set_text(po["attente"] or ("« Sica-Portail »" + (f" · depuis {info['depuis']}" if info["depuis"] else "") if o
                                        else f"le wifi du PC est sur « {info['avant'] or 'la box'} »"))
        n = len(info["appareils"]); st_n.set_markup(f"{n}<span size='small' foreground='#a9a3bd'> appareil{'s' if n > 1 else ''}</span>" if o else "")
        for c in liste.get_children(): c.destroy()
        if o:
            vus = {a["mac"]: a["dbm"] for a in info["appareils"]}; tel = info["telephone"]
            if tel: liste.pack_start(appareil_ligne("📱", "Ton téléphone", f"✔ connecté · {vus[tel]} dBm" if tel in vus else "○ pas connecté",
                                                    "ok" if tel in vus else "aide", vus.get(tel)), False, False, 0)
            for m in vus:
                if m != tel: liste.pack_start(appareil_ligne("❔", "Appareil inconnu", "✖ bloqué" if tel else "connecté (pas de verrou)", "ko"), False, False, 0)
            r = Gtk.Box(spacing=8); r.pack_start(cls(Gtk.Label(label="🔒 Tout autre appareil", xalign=0), "aide"), True, True, 0)
            r.pack_end(cls(Gtk.Label(label="bloqué" if tel else "mot de passe seulement", xalign=1), "ko" if tel else "aide"), False, False, 0)
            liste.pack_start(r, False, False, 0); liste.show_all()
        for x in (liste, gpo): x.set_visible(o)
        b_fermer.set_visible(o and not conf.get_visible() and not po["attente"])
        b_ouvrir.set_visible(not o and not po["attente"])
        if not o: conf.hide()
        note.set_text("" if o else "Seul ton téléphone pourra s'y connecter (déjà mémorisé)." if info["telephone"] else "Le premier téléphone qui s'y connecte sera mémorisé.")
        note.set_visible(not o)
        entete(); return False

    def entete():
        if etat["page"] == "po":
            ic.set_text("📡"); titre.set_text("PORTAIL TÉLÉPHONE"); sous.set_text("LE WIFI DU PC PARTAGE LE CÂBLE")
            i = po["info"] or {}; pied.set_markup("STATUS: " + ("<span foreground='#5fd38d'>● OUVERT</span>" if i.get("ouvert") else "○ FERMÉ") + " · SICA-PORTAIL"); return
        s = etat["s"]
        if not s: return
        ic.set_text("🔌" if s["mode"] == "cable" else "📶"); titre.set_text((s.get("titre", "") or "Connexion").upper())
        sous.set_text({"tel": "partage du S22", "wifi": "Wi-Fi", "cable": "câble réseau",
                       "aucun": "pas de connexion"}.get(s["mode"], "").upper())
        en = s.get("ms") is not None
        pied.set_markup("STATUS: " + ("<span foreground='#5fd38d'>● EN LIGNE</span>" if en else "<span foreground='#f38ba8'>● HORS LIGNE</span>")
                        + " · " + {"tel": "PARTAGE DU S22", "wifi": "WI-FI", "cable": "CÂBLE", "aucun": "AUCUNE CONNEXION"}.get(s["mode"], "") + " · RELEVÉ CHAQUE SECONDE")

    def infos_portail():
        try: return json.loads(run([sys.executable, PORTAIL, "infos"], 5) or "null")
        except Exception: return None

    try: import CouleurCava; ACC = tuple(x / 255 for x in CouleurCava.accent())
    except Exception: ACC = (0.78, 0.47, 0.87)

    def dessiner(_z, cr):
        """courbe lisse du signal (couleur Cava) avec un dégradé dessous ; 3 lignes de repère : 100, 50, 0 %"""
        import cairo
        W, H = _z.get_allocated_width(), _z.get_allocated_height(); haut, bas = 8, H - 4; now = time.time()
        y = lambda p: bas - (bas - haut) * max(0, min(100, p)) / 100
        cr.set_line_width(1); cr.set_source_rgba(1, 1, 1, 0.08)
        for p in (100, 50, 0): cr.move_to(0, int(y(p)) + .5); cr.line_to(W, int(y(p)) + .5); cr.stroke()
        cr.set_source_rgba(1, 1, 1, 0.3); cr.select_font_face("JetBrains Mono"); cr.set_font_size(9)
        for p in (100, 50): cr.move_to(2, y(p) + 11); cr.show_text(str(p))
        pts = [(W * (1 - (now - x["t"]) / FENETRE_S), y(x["signal"])) for x in etat["h"] if x.get("signal") is not None and now - x["t"] <= FENETRE_S]
        if not pts: return
        pts.sort(); pts.append((W, pts[-1][1]))
        def trace():
            cr.move_to(*pts[0])
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                m = (x0 + x1) / 2; cr.curve_to(m, y0, m, y1, x1, y1)
        trace(); cr.line_to(W, bas); cr.line_to(pts[0][0], bas); cr.close_path()
        g = cairo.LinearGradient(0, haut, 0, bas); g.add_color_stop_rgba(0, *ACC, 0.42); g.add_color_stop_rgba(1, *ACC, 0)
        cr.set_source(g); cr.fill()
        trace(); cr.set_source_rgba(*ACC, 1); cr.set_line_width(2); cr.stroke()
        xe, ye = pts[-1]; cr.set_source_rgba(*ACC, 0.25); cr.arc(xe - 4, ye, 7, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*ACC, 1); cr.arc(xe - 4, ye, 3.5, 0, 2 * math.pi); cr.fill()

    zone.connect("draw", dessiner)

    def montrer(s):
        etat["h"] = depuis_changement([x for x in etat["h"] if s["t"] - x["t"] < FENETRE_S], s) + [s]
        etat["s"] = s; pp = perte(etat["h"], 30); entete()
        sig, q, ip = s.get("signal"), s.get("qualite"), pct_internet(s.get("ms"), pp)
        vals = {"signal": (sig, f"{sig if sig is not None else '—'} %", "Signal", s.get("sig_txt", "")),
                "qualite": (q, f"{q if q is not None else '—'} %", s.get("qual_nom", "Qualité"), s.get("qual_txt", "")),
                "internet": (ip, f"{ip if ip is not None else '—'} %", "Internet", f"{round(s['ms'])} ms · {pp} % perdu" if s.get("ms") is not None else "pas de réponse")}
        jl.set_markup("\n".join(f"<tt>{html.escape(f'{nom:<10}')}<span foreground='{couleur(p)}'>{barre10(p)}</span>  {html.escape(t)}"
                                 f"  <span foreground='{GRIS}'>{html.escape(aide_)}</span></tt>" for p, t, nom, aide_ in vals.values())
                    + ("<tt>" + dns_tt() + "</tt>" if dns_ecole() else ""))
        l = [x["signal"] for x in etat["h"] if x.get("signal") is not None]
        if l:
            st_l["meilleur"].set_text(f"{max(l)} %"); st_l["pire"].set_text(f"{min(l)} %"); st_l["moyenne"].set_text(f"{round(sum(l) / len(l))} %")
        zone.queue_draw()
        etat["occupe"] = False
        return False

    def boucle():
        n = 0
        while not etat["fin"]:
            if not etat["occupe"]:
                etat["occupe"] = True
                try: s = releve()
                except Exception: s = {"t": time.time(), "ms": None, "adb": False}
                GLib.idle_add(montrer, s)
            if n % 2 == 0: GLib.idle_add(montrer_portail, infos_portail())
            n += 1; time.sleep(1)

    w.connect("destroy", Gtk.main_quit)
    w.show_all(); conf.hide()
    i0 = infos_portail(); montrer_portail(i0)
    page("po" if i0 and i0["ouvert"] else "cx")
    threading.Thread(target=boucle, daemon=True).start()
    Gtk.main(); etat["fin"] = True


def etat_cmd():
    s = releve(); h = noter(s); print(texte_releve(s, perte(h)))
    print("appareil adb :", appareil() or "aucun")


def main():
    a = sys.argv[1] if len(sys.argv) > 1 else "waybar"
    try:
        if a == "waybar": waybar()
        elif a == "fenetre": fenetre()
        elif a == "menu": menu()
        elif a == "connecter": ok, m = connecter(); print(m)
        elif a == "etat": etat_cmd()
        else: print(__doc__)
    except Exception:
        if a == "waybar": print(json.dumps({"text": "📶 ?", "tooltip": "Signal : erreur (voir ~/.cache/signal-erreur.log)"}))
        os.makedirs(os.path.expanduser("~/.cache"), exist_ok=True)
        with open(os.path.expanduser("~/.cache/signal-erreur.log"), "w") as f: f.write(traceback.format_exc())


if __name__ == "__main__":
    main()
