"""🖥️ Terminal et 📝 Neovim (Bureau → Personnalisation) : le moteur. Mêmes fichiers que Kitty_shaders.sh, DashboardNvim.sh,
LualineThemes.sh et NvimModules.sh : la fenêtre ne fait que remplacer leurs menus Rofi."""
import os, re, subprocess
H = os.path.expanduser("~"); NV = os.path.join(H, ".config/nvim")
SHADER_CONF = os.path.join(H, ".config/kitty/kitty-shader.conf")
KITTY = os.path.realpath(os.path.join(H, ".local/kitty.app/bin/kitty"))
SHADERS = [("", "Désactiver"), ("#", "Curseur"), ("cursor-trail-default", "Traînée par défaut"), ("cursor-trail-blaze", "Blaze"), ("cursor-trail-lightning", "Lightning"),
           ("#", "Fonds animés"), ("inside-the-matrix", "Inside the Matrix"), ("fireworks", "Feux d'artifice"),
           ("#", "Effets"), ("pond-ripple", "Pond Ripple (clic)"), ("spotlight", "Spotlight"), ("focus-highlight", "Focus Highlight"), ("dim-inactive-windows", "Dim Inactive"), ("tab-change", "Tab Change"),
           ("#", "Rétro"), ("crt-blue", "CRT bleu"), ("crt", "CRT"), ("tft", "TFT"), ("water", "Water"), ("underwater", "Underwater"), ("bloom", "Bloom"),
           ("#", "Combinaisons"), ("fireworks cursor-trail-lightning", "Feux + Lightning"), ("spotlight focus-highlight", "Spotlight + Focus"), ("crt-blue spotlight", "CRT bleu + Spotlight")]

def shader_actuel():
    try:
        m = re.match(r"custom_shaders\s+(.*)", open(SHADER_CONF).read().strip()); return m.group(1).strip() if m else ""
    except OSError: return ""

def choisir_shader(v):
    open(SHADER_CONF, "w").write(f"custom_shaders {v}\n" if v else "# aucun shader\n")
    for p in subprocess.run(["pgrep", "-x", "kitty"], capture_output=True, text=True).stdout.split():
        try:
            if os.path.realpath(f"/proc/{p}/exe") == KITTY: os.kill(int(p), 10)        # SIGUSR1 = Kitty relit sa config
        except OSError: pass

# ── Neovim
STYLES_DASH = ["snacks-default", "snacks-compact", "dashnvim-hyper", "dashnvim-doom", "alpha-dashboard", "alpha-startify", "alpha-theta", "mini-starter"]
THEMES = ["default", "catppuccin-mocha", "catppuccin-macchiato", "catppuccin-frappe", "tokyonight-night", "tokyonight-storm", "tokyonight-moon",
          "rose-pine", "rose-pine-moon", "kanagawa-wave", "kanagawa-dragon"]
POSITIONS = [("top-right", "haut-droite"), ("top-left", "haut-gauche"), ("bottom-right", "bas-droite"), ("bottom-left", "bas-gauche")]
MODULES = [("which-key", "Espace puis attendre", "on"), ("tips", "astuce FR au démarrage", "on"), ("store", "Espace+S", "on"), ("yanky", "Espace+y", "on"),
           ("float-terminal", "Espace+t", "on"), ("showkeys", "touches à l'écran", "off"), ("neoscroll", "défilement doux", "off"), ("snacks-notifier", "notifications", "on"),
           ("snacks-scroll", "défilement", "off"), ("snacks-indent", "guides d'indentation", "off"), ("bufferline", "onglets en haut", "on"), ("incline", "nom du fichier", "on"),
           ("oil", "Espace+o · dossiers", "on"), ("table-mode", "tableaux", "on"), ("snacks-input", "jolies saisies", "on"), ("snacks-dim", "zen", "on"),
           ("snacks-rename", "renommer", "on"), ("autopairs", "( ) [ ] automatiques", "on"), ("colorizer", "couleurs #hex", "on"), ("undotree", "historique", "on"),
           ("image", "images", "on"), ("leetcode", "exercices", "off"), ("recherche", "recherche", "on"),
           ("autocompletion", "autocomplétion · Tab", "on")]

def lire(nom, defaut=""):
    try: return open(os.path.join(NV, nom)).read().strip() or defaut
    except OSError: return defaut

def ecrire(nom, v): open(os.path.join(NV, nom), "w").write(v + "\n")

def splashes():
    d = os.path.join(H, ".local/share/nvim/milli/splashes")
    try: l = {f.rsplit(".", 1)[0] for f in os.listdir(d)}
    except OSError: l = set()
    return ["random"] + sorted(l | {"fire", "blackhole", "finger", "dancerramp", "skeleton", "vibecat"})

def lualines():
    try: return [l.strip() for l in open(os.path.join(NV, "lualine-themes.txt")) if l.strip()]
    except OSError: return ["auto"]

def module(m):
    d = dict((k, df) for k, _, df in MODULES)
    try:
        v = [l.split("=", 1)[1].strip() for l in open(os.path.join(NV, "modules.conf")) if l.startswith(m + "=")]
        return v[-1] if v else d.get(m, "off")
    except OSError: return d.get(m, "off")

def regler_module(m, on):
    p = os.path.join(NV, "modules.conf")
    try: lignes = [l for l in open(p) if not l.startswith(m + "=")]
    except OSError: lignes = []
    open(p, "w").writelines(lignes + [f"{m}={'on' if on else 'off'}\n"])
    if on: subprocess.Popen(["nvim", "--headless", "+Lazy! install", "+qa"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
