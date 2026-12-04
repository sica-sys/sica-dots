"""🖼️ Bureau → 🎨 Personnalisation → Fonds : le moteur (sans fenêtre).
Mêmes actions que le carrousel (WallCarousel.py), Effets + (EffetsPlus.sh --choisir) et Fonds animés (FondAnime.sh jouer / fixe).
Miniatures en cache : ~/.cache/bureau/mini (fonds) · ~/.cache/fond-anime/mini (vidéos, même cache que FondAnime.sh)."""
import os, re, hashlib, subprocess

HOME = os.path.expanduser("~"); U = os.path.join(HOME, ".config/hypr/UserScripts")
WALLUST = os.path.join(HOME, ".config/hypr/scripts/WallustSwww.sh")
CONF = os.path.join(U, "bureau.conf")
FA = os.path.join(HOME, ".cache/fond-anime"); FA_OPT = os.path.join(FA, "options")
MINI = os.path.join(HOME, ".cache/bureau/mini")
IMG = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif")
VID = (".mp4", ".webm", ".mkv", ".mov", ".gif")
EFFETS = [("aucun", "Fond d'origine"), ("pixel", "Pixel art"), ("teinte", "Teinte Cava"), ("theme", "Thème de couleurs")]
THEMES = ["rose-pine", "catppuccin", "tokyo-night", "dracula", "nord", "gruvbox"]


def _xdg(n):
    try: return subprocess.run(["xdg-user-dir", n], capture_output=True, text=True, timeout=2).stdout.strip()
    except Exception: return ""


def dossiers():
    out = []
    for d in ((_xdg("PICTURES") + "/wallpapers") if _xdg("PICTURES") else "", HOME + "/Images/wallpapers", HOME + "/Pictures/wallpapers"):
        if d and os.path.isdir(d) and os.path.realpath(d) not in [os.path.realpath(x) for x in out]: out.append(d)
    return out


def fonds():
    l = []
    for d in dossiers():
        for f in sorted(os.listdir(d), key=str.lower):
            if f.lower().endswith(IMG) and not f.startswith("."): l.append(os.path.join(d, f))
    return l


def www():
    import shutil; return shutil.which("awww") or shutil.which("swww")


def fond_actuel():
    w = www()
    if not w: return ""
    try: o = subprocess.run([w, "query"], capture_output=True, text=True, timeout=2).stdout
    except Exception: return ""
    m = re.search(r"image:\s*(\S.*)$", o, re.M); return m.group(1).strip() if m else ""


def appliquer_fond(path):
    """exactement comme le carrousel : coupe le fond animé, pose l'image, mémorise, couleurs wallust"""
    subprocess.run(["pkill", "-x", "mpvpaper"], capture_output=True)
    try: os.remove(os.path.join(FA, "actif"))
    except FileNotFoundError: pass
    w = www()
    if w: subprocess.Popen([w, "img", path, "--transition-type", "grow", "--transition-pos", "0.5,0.5", "--transition-duration", "1.2",
                            "--transition-fps", "60"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.isfile(WALLUST):
        subprocess.Popen([os.path.join(U, "MemoFond.sh"), path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["bash", "-c", 'sleep 0.6; "$0" "$1"', WALLUST, path], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def miniature(path, larg=240):
    """chemin d'une miniature PNG (créée une fois, gardée en cache)"""
    os.makedirs(MINI, exist_ok=True)
    m = os.path.join(MINI, hashlib.md5(f"{path}:{os.path.getmtime(path) if os.path.exists(path) else 0}:{larg}".encode()).hexdigest()[:16] + ".png")
    if not os.path.exists(m):
        subprocess.run(["magick", path + "[0]", "-thumbnail", f"{larg}x{larg * 9 // 16}^", "-gravity", "center", "-extent", f"{larg}x{larg * 9 // 16}", m],
                       capture_output=True, timeout=30)
    return m if os.path.exists(m) else ""


# ── Effets + (bureau.conf : effet_actif, effet_theme, effets_off)
def conf():
    d = {}
    try:
        for l in open(CONF):
            if "=" in l: k, v = l.rstrip("\n").split("=", 1); d[k] = v
    except OSError: pass
    return d


def set_conf(k, v):
    try: lignes = [l for l in open(CONF) if not l.startswith(k + "=")]
    except OSError: lignes = []
    with open(CONF, "w") as f: f.writelines(lignes + [f"{k}={v}\n"])


def effet_actif(): return conf().get("effet_actif", "none").replace("none", "aucun")
def theme_actif(): return conf().get("effet_theme", "rose-pine")
def effets_visibles(): return [i for i, _ in EFFETS[1:] if i not in conf().get("effets_off", "").split(",")]


def basculer_visible(i):
    off = [x for x in conf().get("effets_off", "").split(",") if x]
    off = [x for x in off if x != i] if i in off else off + [i]
    set_conf("effets_off", ",".join(off))


def choisir_effet(i, theme=None):
    args = ["bash", os.path.join(U, "EffetsPlus.sh"), "--choisir", i] + ([theme] if i == "theme" and theme else [])
    subprocess.Popen(args, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def effets_kool():
    """menu d'effets KooLDots d'origine (comme dans Effets + : on remet d'abord la bonne image de base)"""
    subprocess.Popen(["bash", "-c", 'E="$HOME/.config/hypr/wallpaper_effects"; mon=$(hyprctl monitors -j | jq -r ".[] | select(.focused) | .name"); '
                      'b="$E/.wallpaper_base"; [ -f "$E/.wallpaper_base_$mon" ] && b="$E/.wallpaper_base_$mon"; [ -f "$b" ] && cp -f "$b" "$E/.wallpaper_base"; '
                      'exec "$HOME/.config/hypr/scripts/WallpaperEffects.sh"'], start_new_session=True)


# ── Fonds animés (FondAnime.sh)
def dossier_videos(): return os.path.join(_xdg("VIDEOS") or HOME + "/Vidéos", "Fonds-animés")


def videos():
    d = dossier_videos()
    try: return [os.path.join(d, f) for f in sorted(os.listdir(d), key=str.lower) if f.lower().endswith(VID)]
    except OSError: return []


def video_active():
    try: return open(os.path.join(FA, "actif")).read().strip()
    except OSError: return ""


def mini_video(path):
    m = os.path.join(FA, "mini", hashlib.md5(path.encode()).hexdigest()[:16] + ".png")       # même nom que FondAnime.sh
    if not os.path.exists(m):
        os.makedirs(os.path.dirname(m), exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "quiet", "-y", "-ss", "1", "-i", path, "-frames:v", "1", "-vf", "scale=480:-2", m], capture_output=True, timeout=30)
    return m if os.path.exists(m) else ""


def opt(k, d=""):
    try:
        v = [l.split("=", 1)[1].strip() for l in open(FA_OPT) if l.startswith(k + "=")]
        return v[-1] if v else d
    except OSError: return d


def set_opt(k, v):
    try: lignes = [l for l in open(FA_OPT) if not l.startswith(k + "=")]
    except OSError: lignes = []
    os.makedirs(FA, exist_ok=True)
    with open(FA_OPT, "w") as f: f.writelines(lignes + [f"{k}={v}\n"])
    if video_active() and k in ("cadrage", "leger"): jouer(video_active())        # relance pour appliquer


def jouer(path): subprocess.Popen(["bash", os.path.join(U, "FondAnime.sh"), "jouer", path], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def fond_fixe(): subprocess.Popen(["bash", os.path.join(U, "FondAnime.sh"), "fixe"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ajouter_video():
    """choisir des vidéos (zenity) → copiées dans le dossier des fonds animés"""
    try:
        r = subprocess.run(["zenity", "--file-selection", "--multiple", "--separator=\n", "--title=Ajouter des fonds animés",
                            "--file-filter=Vidéos | *.mp4 *.webm *.mkv *.mov *.gif"], capture_output=True, text=True)
    except FileNotFoundError: return 0
    n = 0; os.makedirs(dossier_videos(), exist_ok=True)
    for f in r.stdout.splitlines():
        if os.path.isfile(f):
            dst = os.path.join(dossier_videos(), os.path.basename(f))
            if not os.path.exists(dst): subprocess.run(["cp", "-n", f, dst]); n += 1
    return n
