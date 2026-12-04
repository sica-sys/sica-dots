"""🪟 Bureau → 🎨 Personnalisation → Fenêtres et effets : le moteur (sans fenêtre).
Les réglages sont ceux de Effets.sh (~/.local/state/effets.conf) et appliqués par « Effets.sh --reappliquer » ;
les animations sont celles de Animations.sh (préréglage copié dans UserConfigs/user_animations.lua + hyprctl reload).
Rien de nouveau : la fenêtre pilote les mêmes fichiers que les menus et raccourcis (Super+Shift+A, Effets)."""
import os, re, filecmp, shutil, subprocess

H = os.path.expanduser("~/.config/hypr")
EFFETS_SH = os.path.join(H, "UserScripts", "Effets.sh")
CONF = os.path.expanduser("~/.local/state/effets.conf")
ANIM_DIR = os.path.join(H, "animations")
ANIM_CIBLE = os.path.join(H, "UserConfigs", "user_animations.lua")

VARIANTES = [("kawase", "⚪ Normal"), ("drops", "💧 Gouttes"), ("glass", "🪟 Verre"), ("acrylic", "🧊 Acrylique"),
             ("heat_shimmer", "🔥 Brume de chaleur"), ("aurora", "🌌 Aurore"), ("haze", "🌫️ Brume"),
             ("ripple", "〰️ Ondulations"), ("water", "🌊 Eau"), ("fluid_jar", "🫙 Fluide")]
VITESSES = ["figé", "lent", "normal", "rapide"]
WOBBLE = ["Très léger", "Doux", "Moyen", "Fort", "Maximum"]
GLOW = ["Petit", "Moyen", "Grand"]
MOTION = ["Faible", "Moyenne", "Haute"]
DEFAUTS = {"tout": "on", "variante": "drops", "anim": "0", "wobble": "on", "wobble_niv": "2", "glow": "off", "glow_niv": "1",
           "glow_cava": "on", "motion": "off", "motion_niv": "1"}
ANIMES = {"heat_shimmer", "aurora", "water", "fluid_jar"}        # « figé » les rendrait invisibles (même règle que Effets.sh)


def variantes_reelles():
    """les clés exactes viennent de Effets.sh (VARIANTES=…) : si le script change, la fenêtre suit"""
    try:
        t = open(EFFETS_SH, encoding="utf-8").read(); m = re.search(r"^VARIANTES=\((.*)\)\s*$", t, re.M)
        out = [(e.split("|")[0], e.split("|")[1]) for e in re.findall(r'"([^"]+)"', m.group(1))]
        return [(k, n.replace(" (sans effet)", "").replace("Flou normal", "Normal").replace("Gouttes de pluie", "Gouttes")) for k, n in out] or VARIANTES
    except Exception: return VARIANTES


def lire():
    d = dict(DEFAUTS)
    try:
        for l in open(CONF):
            if "=" in l: k, v = l.rstrip("\n").split("=", 1); d[k] = v
    except OSError: pass
    return d


def ecrire(cle, val, appliquer=True):
    try: lignes = [l for l in open(CONF) if not l.startswith(cle + "=")]
    except OSError: lignes = []
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    with open(CONF, "w") as f: f.writelines(lignes + [f"{cle}={val}\n"])
    if cle == "variante" and val in ANIMES and lire().get("anim") == "0": ecrire("anim", "2", False)
    if appliquer: reappliquer()


def reappliquer():
    subprocess.Popen(["bash", EFFETS_SH, "--reappliquer"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pipette():
    """→ « rrggbb » ou "" (hyprpicker, l'écran se fige jusqu'au clic)"""
    try: out = subprocess.run(["hyprpicker", "-f", "hex"], capture_output=True, text=True, timeout=60).stdout
    except Exception: return ""
    m = re.findall(r"#([0-9a-fA-F]{6})", out); return m[-1].lower() if m else ""


def actifs(d):
    if d.get("tout") == "off": return 0
    return sum((d.get("variante") != "kawase", d.get("wobble") == "on", d.get("glow") == "on", d.get("motion") == "on"))


def animations():
    try: return sorted((f[:-4] for f in os.listdir(ANIM_DIR) if f.endswith(".lua")), key=lambda s: s.lower())
    except OSError: return []


def animation_actuelle():
    for n in animations():
        try:
            if filecmp.cmp(os.path.join(ANIM_DIR, n + ".lua"), ANIM_CIBLE, shallow=False): return n
        except OSError: pass
    return ""


def choisir_animation(nom):
    src = os.path.join(ANIM_DIR, nom + ".lua")
    if not os.path.isfile(src): return False
    shutil.copyfile(src, ANIM_CIBLE)
    subprocess.Popen(["hyprctl", "reload"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True
