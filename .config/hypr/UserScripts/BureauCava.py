"""🎵 Bureau → 🎨 Personnalisation → Cava et platine : le moteur (mêmes clés de bureau.conf et mêmes relances que BureauMenu.sh cava|platine)."""
import os, subprocess
U = os.path.expanduser("~/.config/hypr/UserScripts"); CONF = os.path.join(U, "bureau.conf")
STYLES = ["blocs", "braille", "ondes", "fines", "ombre", "liquide", "bulles", "sica", "collines", "pluie"]
COULEURS = [("wallust", "wallust"), ("#39ff6a", "vert"), ("#c678dd", "rose"), ("#4f9cf9", "bleu"), ("#56d6c0", "turquoise"), ("#f0997b", "corail"),
            ("#f5c66d", "or"), ("#e8e6f0", "blanc"), ("degrade", "dégradé"), ("sombre", "sombre")]
HAUTEURS = ["petite", "moyenne", "haute", "grande"]; OPACITES = ["100", "90", "75", "60", "45"]
P_POS = ["bas-droite", "bas-gauche", "bas-centre", "haut-droite", "haut-gauche", "centre"]; P_TAILLES = ["petite", "moyenne", "grande"]

def lire():
    d = {}
    try:
        for l in open(CONF):
            if "=" in l: k, v = l.rstrip("\n").split("=", 1); d[k] = v
    except OSError: pass
    return d

def get(k, defaut=""): return lire().get(k, defaut)

def set_(k, v):
    try: lignes = [l for l in open(CONF) if not l.startswith(k + "=")]
    except OSError: lignes = []
    with open(CONF, "w") as f: f.writelines(lignes + [f"{k}={v}\n"])

def _relancer(script, actif):
    subprocess.run(["pkill", "-f", f"UserScripts/{script}"], capture_output=True)
    if actif: subprocess.Popen(["python3", os.path.join(U, script)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def relancer_cava(): _relancer("CavaLiquide.py", get("cava_haut", "off") == "on" or get("cava_bas", "off") == "on")
def relancer_platine(): _relancer("Platine.py", get("platine", "on") == "on")

def regler(k, v):
    """écrit le réglage puis relance ce qu'il faut (comme le menu)"""
    set_(k, v)
    if k in ("cava_haut", "cava_bas", "cava_bas_hauteur"): relancer_cava()
    elif k.startswith("platine"):
        relancer_platine()
    elif k == "cava_applis": subprocess.Popen(["python3", os.path.join(U, "CouleurApplis.py")], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def favoris(): return [x for x in get("cava_favoris", "").split(",") if x]

def pipette():
    import re
    try: o = subprocess.run(["hyprpicker", "-f", "hex"], capture_output=True, text=True, timeout=60).stdout
    except Exception: return ""
    m = re.findall(r"#[0-9a-fA-F]{6}", o); return m[-1] if m else ""

def ajouter_favori(h):
    f = [h] + [x for x in favoris() if x.lower() != h.lower()]; set_("cava_favoris", ",".join(f[:8]))
