#!/usr/bin/env python3
"""🍎 Bad Apple (ou n'importe quelle vidéo) jouée en caractères dans le terminal, avec le son
   BadApple.py                 → menu (Super+Z → 🎬 Vidéo · Super+Alt+Z) : choisir la vidéo et le style
   BadApple.py jouer VIDÉO [STYLE]   → joue dans le terminal actuel (Échap / q / Ctrl+C = arrêter)
Styles : pixels (gros carrés gris, comme la vidéo badapplePy) · braille (points très fins, comme sur Reddit) · lettres · points · blocs
Comment ça marche : ffmpeg découpe la vidéo en images (30/s) réduites à la taille du terminal, en niveaux de gris ;
chaque pixel devient un caractère plus ou moins « rempli » ; on réaffiche 30 fois par seconde, calé sur le son (mpv)."""
import os, sys, time, shutil, signal, select, subprocess, termios, tty, glob, itertools

U = os.path.dirname(os.path.abspath(__file__))
H = os.path.expanduser("~")
TH = (__import__("subprocess").run(["bash", __import__("os").path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip() or os.path.join(H, ".config/hypr/rofi/themes/Cava-Verre-opaque.rasi"))
FPS = 30
RAMPES = {"lettres": " .:-=+*#%@", "points": " ·∙•●", "blocs": " ░▒▓█"}
STYLES = [("pixels", "🟫  Gros pixels gris (comme la vidéo badapplePy)"),
          ("braille", "⣿  Braille : points très fins (le plus détaillé, comme sur Reddit)"),
          ("lettres", "@  Lettres : l'ASCII classique  . : - = + * # % @"),
          ("points", "•  Points : · ∙ • ●"),
          ("blocs", "█  Blocs : ░ ▒ ▓ █")]
YT = "https://www.youtube.com/watch?v=oUGzGzcXNb0"                   # la vidéo montrée sur la page badapplePy
DERNIER = os.path.join(H, ".cache/badapple-style")                    # le dernier style choisi revient en premier
PIXELS = 64                                                           # largeur en gros pixels (style pixels)
VIDS = [os.path.join(H, d) for d in ("Vidéos", "Videos", "Téléchargements", "Downloads")]


def taille_video(v):
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip().split(",")
        return int(o[0]), int(o[1])
    except Exception: return 4, 3


SEUIL = bytes(1 if i > 110 else 0 for i in range(256))
BR = [chr(0x2800 + i) for i in range(256)]
BITS = ((0, 0, 0x01), (0, 1, 0x02), (0, 2, 0x04), (1, 0, 0x08), (1, 1, 0x10), (1, 2, 0x20), (0, 3, 0x40), (1, 3, 0x80))


def braille(px, w, h):
    """2 × 4 pixels → 1 caractère braille (⠀ à ⣿). Astuce rapide : chaque rangée de 0/1 est lue comme un grand nombre,
    on additionne les 8 rangées (×1, ×2, ×4…) d'un coup, sans boucle sur chaque caractère."""
    lignes = []
    for y in range(0, h - 3, 4):
        acc = 0
        for dx, dy, b in BITS:
            r = px[(y + dy) * w:(y + dy + 1) * w][dx::2].translate(SEUIL)
            acc += int.from_bytes(r, "big") * b
        lignes.append(acc.to_bytes(w // 2, "big").decode("latin-1").translate(BR))
    return "\n".join(lignes)


def rampe(px, w, h, chars):
    n = len(chars) - 1
    t = [chars[i * n // 255] for i in range(256)]
    return "\n".join(px[y * w:(y + 1) * w].decode("latin-1").translate(t) for y in range(h))


GRIS = bytes(min(255, (i + 8) // 16 * 17) for i in range(256))       # 16 gris : moins de codes couleur à envoyer


def pixels(px, w, h, k):
    """1 pixel = un carré gris de 2k × k caractères (fond coloré + espaces)"""
    lignes = []
    for y in range(h):
        r = px[y * w:(y + 1) * w].translate(GRIS)
        l = "".join(f"\033[48;2;{g};{g};{g}m" + " " * (2 * k * len(list(run))) for g, run in itertools.groupby(r)) + "\033[0m"
        lignes += [l] * k
    return "\n".join(lignes)


def jouer(v, style="braille"):
    time.sleep(0.3)                                      # laisse Kitty prendre sa taille finale
    cols, rows = shutil.get_terminal_size((160, 45)); rows -= 1
    vw, vh = taille_video(v)
    # on garde les proportions de la vidéo (un caractère est ~2 fois plus haut que large ; un point braille est carré)
    px_l = 2 if style == "braille" else 1                       # pixels par caractère en largeur
    w = cols * px_l; h = int(w * vh / vw) if style == "braille" else int(w * vh / vw / 2)
    if h > rows * (4 if style == "braille" else 1):             # trop haute : on réduit la largeur
        h = rows * (4 if style == "braille" else 1); w = int(h * vw / vh) if style == "braille" else int(h * 2 * vw / vh)
    if style == "braille": w -= w % 2; h -= h % 4
    w, h = max(w, 2), max(h, 4)
    k = 1; larg, haut = (w // 2, h // 4) if style == "braille" else (w, h)     # taille affichée en caractères
    if style == "pixels":
        w = min(PIXELS, cols // 2); h = max(1, round(w * vh / vw))
        if h > rows: h = rows; w = max(1, round(h * vw / vh))
        k = max(1, min(cols // (2 * w), rows // h)); larg, haut = 2 * k * w, k * h
    taille = w * h
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-i", v, "-vf", f"fps={FPS},scale={w}:{h},format=gray",
                           "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE, bufsize=taille * 4)
    try: son = subprocess.Popen(["mpv", "--no-video", "--really-quiet", "--title=BadApple", v], stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError: son = None                 # pas de mpv : l'image sans le son
    fd = sys.stdin.fileno(); ancien = termios.tcgetattr(fd) if sys.stdin.isatty() else None
    out = sys.stdout
    def fin(*_):
        for p in (ff, son):
            try: p and p.kill()
            except Exception: pass
        out.write("\033[0m\033[?25h\033[?1049l"); out.flush()
        if ancien: termios.tcsetattr(fd, termios.TCSADRAIN, ancien)
        sys.exit(0)
    signal.signal(signal.SIGINT, fin); signal.signal(signal.SIGTERM, fin)
    if ancien: tty.setcbreak(fd)
    marge_haut = "\n" * max(0, (rows - haut) // 2)
    gauche = " " * max(0, (cols - larg) // 2)                                    # centrée
    out.write("\033[?1049h\033[?25l\033[2J"); out.flush()
    t0 = time.monotonic(); i = 0
    while True:
        px = ff.stdout.read(taille)
        if not px or len(px) < taille: break
        retard = time.monotonic() - (t0 + i / FPS); i += 1
        if retard > 1 / FPS: continue                    # en retard sur le son : on saute cette image
        if retard < 0: time.sleep(-retard)
        img = braille(px, w, h) if style == "braille" else pixels(px, w, h, k) if style == "pixels" \
            else rampe(px, w, h, RAMPES.get(style, RAMPES["lettres"]))
        out.write("\033[H" + marge_haut + gauche + img.replace("\n", "\n" + gauche)); out.flush()
        if ancien and select.select([sys.stdin], [], [], 0)[0]:
            if sys.stdin.read(1) in ("q", "\x1b"): break
    fin()


def rofi(prompt, lignes, mesg="", sel=0):
    c = ["rofi", "-dmenu", "-i", "-p", prompt, "-theme", TH, "-format", "i", "-selected-row", str(sel)] + (["-mesg", mesg] if mesg else [])
    r = subprocess.run(c, input="\n".join(lignes), capture_output=True, text=True).stdout.strip()
    return int(r) if r.isdigit() else None


def menu():
    vids = []
    for d in VIDS:
        vids += glob.glob(os.path.join(d, "**", "*.mp4"), recursive=True) + glob.glob(os.path.join(d, "**", "*.webm"), recursive=True) \
              + glob.glob(os.path.join(d, "**", "*.mkv"), recursive=True)
    vids = sorted(set(vids), key=lambda f: ("apple" not in f.lower(), -os.path.getmtime(f)))[:40]   # Bad Apple en premier
    lignes = [("🍎  " if "apple" in f.lower() else "🎬  ") + os.path.relpath(f, H) for f in vids]
    haut = []                                                         # 01/12 : plus de ligne ❓
    bas = ["🌐  Trouver la vidéo Bad Apple!! (YouTube)"] + (["↩️  Retour"] if os.environ.get("MENU_RETOUR") else [])
    k = rofi("🍎 Vidéo dans le terminal", haut + lignes + bas,
             "Une vidéo en noir et blanc (comme Bad Apple!!) rend le mieux · Échap ou q pour arrêter la lecture", sel=0)
    if k is None: return
    if k >= len(vids):
        e = bas[k - len(vids)]
        if e.startswith("🌐"): subprocess.Popen(["xdg-open", YT], start_new_session=True)
        elif e.startswith("↩️"): subprocess.Popen(["bash", "-c", os.environ["MENU_RETOUR"]], start_new_session=True)
        return
    try: d = open(DERNIER).read().strip()
    except OSError: d = "pixels"
    ordre = [x for x in STYLES if x[0] == d] + [x for x in STYLES if x[0] != d]
    s = rofi("Style", [x[1] for x in ordre], "Le dernier style choisi est en premier · tu peux en changer à chaque fois")
    if s is None: return
    style = ordre[s][0]
    try: os.makedirs(os.path.dirname(DERNIER), exist_ok=True); open(DERNIER, "w").write(style)
    except OSError: pass
    kitty = os.path.join(H, ".local/kitty.app/bin/kitty"); kitty = kitty if os.path.exists(kitty) else "kitty"
    subprocess.Popen([kitty, "--class", "badapple", "-T", "🍎 Bad Apple", "-o", "font_size=5",
                      sys.executable, os.path.abspath(__file__), "jouer", vids[k], style], start_new_session=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["jouer"] and len(a) >= 2: jouer(a[1], a[2] if len(a) > 2 else "pixels")
    else: menu()
