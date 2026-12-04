#!/usr/bin/env python3
"""🎞️ Moteur des intros vidéo SICA : une « scène » (fond + éléments + effets) dessinée image par image (Pillow + NumPy), assemblée par ffmpeg.
Rien à lancer à la main : le Studio (Studio.py) et le menu (IntrosMenu.sh) s'en servent. En ligne de commande :
  moteur.py generer [--modele NOM | --scene FICHIER]   fait la ou les vidéos (PC / mobile / carré selon la scène), affiche P… puis FIN…
  moteur.py apercu FICHIER_SCENE FORMAT SECONDES SORTIE.png      une seule image
  moteur.py modeles | etat CLE | cycle CLE | textes TITRE [SOUS] | test"""
import os, sys, json, math, time, subprocess, shutil, tempfile, colorsys, wave, datetime, multiprocessing
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))      # …/UserScripts pour CouleurCava
import modeles

FPS = 30
FORMATS = {"pc": (1280, 720), "mobile": (1080, 1920), "carre": (1080, 1080)}
NOMS_FORMAT = {"pc": "PC · 16:9", "mobile": "Mobile · 9:16", "carre": "Carré · 1:1", "deux": "PC + mobile"}
CONF = os.path.expanduser("~/.config/intros-sica")
SCENE_COURANTE = os.path.join(CONF, "scene.json")
TEXTES = os.path.join(CONF, "textes.conf")
SCENES = os.path.join(CONF, "scenes")

PALETTES = {
    "cyan-magenta": [(80, 240, 255), (90, 150, 255), (180, 120, 255), (255, 90, 200)],
    "vert": [(120, 255, 170), (60, 230, 140), (40, 200, 255)],
    "bleu-violet": [(90, 160, 255), (130, 120, 255), (200, 120, 255)],
    "orange": [(255, 220, 110), (255, 140, 70), (255, 80, 110)],
}
POSITIONS = {"haut": (.5, .16), "tiers haut": (.5, .33), "centre": (.5, .5), "tiers bas": (.5, .67), "bas": (.5, .84)}
ANIMS = ["fondu", "machine", "glitch", "neon", "zoom", "glisse", "aucune"]
EFFETS = ["neon", "scanlines", "glitch", "bruit", "vignette", "vhs"]
SONS = ["aucun", "clavier", "bip", "nappe", "fichier"]
# bruitages en plus (se cumulent avec le son choisi) : placés tout seuls au bon moment
SONS_PLUS = {"whoosh": "Whoosh (quand ça apparaît)", "glitch": "Glitch (parasites)", "impact": "Impact grave", "riser": "Montée avant l'impact",
             "ping": "Ping de radar", "alarme": "Sirène d'alerte", "decrypt": "Déchiffrage rapide", "acces": "Accès accordé (3 notes)", "tv": "Parasites TV"}

AIDE = """Comment ça marche ?

• Un script Python DESSINE chaque image de la vidéo (30 par seconde), puis ffmpeg les colle en MP4. Rien n'est monté à la main.
• Une intro est une SCÈNE : un fond (étoiles, pluie Matrix, grille, ta photo ou vidéo…), des ÉLÉMENTS (texte, texte ASCII, terminal, image, forme, radar) qui arrivent et partent à la seconde que tu choisis, et des EFFETS sur toute l'image.
• Tu pars d'un MODÈLE (Glitch, Matrix, Boot, Scan, Terminal hacker, Néon, Synthwave, VHS, Fin de vidéo, ou une scène vide) puis tu changes ce que tu veux : textes, couleurs, moments, ordre, fond, son.
• « Où tu le postes » : PC (16:9), mobile (9:16), carré (1:1) ou les deux d'un coup. Chaque format est dessiné à sa vraie taille, rien n'est recadré.
• « Suivre la couleur Cava » : activé, la vidéo prend ta couleur Cava du moment ; désactivé, tu choisis une palette (ou des couleurs prises à l'écran avec la pipette).
• « Enchaîner des modèles » : mets un autre modèle (avec son fond) de telle seconde à telle seconde, ex. radar 0-5 s puis écran de connexion 5-10 s, dans la même vidéo.
• « Bruitages en plus » : whoosh, glitch, impact, ping de radar, sirène… se cumulent avec le son choisi et se placent tout seuls selon la scène.
• Aperçu = une seule image, rapide. Générer = la vidéo complète (quelques minutes sur ce PC : le bouton Aperçu sert à régler avant).
• Les vidéos sont rangées dans ~/Videos/Intros-SICA. Ta scène est sauvegardée toute seule (~/.config/intros-sica)."""


# ───────────── utilitaires ─────────────
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ease(t):
    t = clamp(t); return 4 * t * t * t if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def hex_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def rgb_hex(c): return "#%02x%02x%02x" % tuple(int(v) for v in c)


def dossier_sortie():
    v = ""
    try: v = subprocess.run(["xdg-user-dir", "VIDEOS"], capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception: pass
    if not v or v == os.path.expanduser("~"): v = os.path.expanduser("~/Videos")
    d = os.path.join(v, "Intros-SICA"); os.makedirs(d, exist_ok=True); return d


_CAND = {
    "sans_b": ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"],
    "mono": ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/TTF/DejaVuSansMono.ttf"],
    "mono_b": ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf"],
}
@lru_cache(maxsize=None)
def police(nom, px):
    px = max(6, int(px))
    for p in _CAND[nom]:
        try: return ImageFont.truetype(p, px)
        except OSError: pass
    try:
        req = {"sans_b": "sans:bold", "mono": "monospace", "mono_b": "monospace:bold"}[nom]
        f = subprocess.run(["fc-match", "-f", "%{file}", req], capture_output=True, text=True, timeout=3).stdout
        return ImageFont.truetype(f, px)
    except Exception:
        return ImageFont.load_default()


# ───────────── couleurs ─────────────
def stops_cava():
    try:
        import CouleurCava
        r, g, b = CouleurCava.accent()
    except Exception:
        r, g, b = (80, 240, 255)
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    def hsv(h2, s2, v2): return tuple(int(x * 255) for x in colorsys.hsv_to_rgb(h2 % 1, clamp(s2), clamp(v2)))
    return [hsv(h, s * .5, 1.0), (r, g, b), hsv(h + .14, s, max(v, .9))]


def stops_scene(sc):
    if sc.get("cava", True): return stops_cava()
    p = sc.get("palette", "cyan-magenta")
    if p == "perso":
        l = [hex_rgb(c) for c in sc.get("palette_perso", []) if c]
        if len(l) >= 2: return l
        if len(l) == 1: return [l[0], l[0]]
        p = "cyan-magenta"
    return PALETTES.get(p, PALETTES["cyan-magenta"])


def principale(stops): return stops[len(stops) // 2]


def couleur_el(spec, stops, defaut=(230, 235, 255)):
    """→ (r, g, b) ou None pour « dégradé »"""
    if spec in (None, "", "principale"): return principale(stops)
    if spec == "clair": return stops[0]
    if spec == "degrade": return None
    if spec == "discret": return (150, 160, 200)
    try: return hex_rgb(spec)
    except Exception: return defaut


def degrade_np(w, h, stops):
    xs = np.linspace(0, 1, max(2, w)); seg = len(stops) - 1
    p = xs * seg; k = np.minimum(p.astype(int), seg - 1); f = p - k
    st = np.array(stops, float); c = st[k] * (1 - f)[:, None] + st[k + 1] * f[:, None]
    return np.broadcast_to(c[None, :, :], (h, w, 3)).astype(np.uint8)


def couche_depuis_masque(mask, couleur, stops, degrade):
    w, h = mask.size
    if degrade: rgb = Image.fromarray(degrade_np(w, h, stops), "RGB")
    else: rgb = Image.new("RGB", (w, h), couleur)
    out = rgb.convert("RGBA"); out.putalpha(mask); return out


def halo(layer, s, passes=((8, .9), (18, .6), (34, .35))):
    acc = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    for r, al in passes:
        g = layer.filter(ImageFilter.GaussianBlur(max(1.0, r * s)))
        g.putalpha(g.getchannel("A").point(lambda v, k=al: int(v * k)))
        acc.alpha_composite(g)
    acc.alpha_composite(layer)
    return acc


def poser(img, layer, x, y, alpha=1.0):
    """colle layer (RGBA) sur img (RGBA) avec son coin haut-gauche en (x, y) ; ce qui dépasse est coupé"""
    W, H = img.size; w, h = layer.size; x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.004: return
    part = layer.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    if alpha < .996: part.putalpha(part.getchannel("A").point(lambda v, k=alpha: int(v * k)))
    img.alpha_composite(part, (x0, y0))


def art_ascii(texte, rows=6):
    """texte → lignes de blocs (▀ ▄ █) : le style « ASCII » des titres"""
    f = police("sans_b", 120); bb = f.getbbox(texte)
    w, h = max(1, bb[2] - bb[0]), max(1, bb[3] - bb[1])
    m = Image.new("L", (w + 4, h + 4), 0); ImageDraw.Draw(m).text((2 - bb[0], 2 - bb[1]), texte, font=f, fill=255)
    R = rows * 2; cols = max(1, round(m.size[0] * R / m.size[1]))
    a = np.array(m.resize((cols, R), Image.LANCZOS)) > 110
    out = []
    for r in range(rows):
        top, bot = a[2 * r], a[2 * r + 1]
        out.append("".join(" " if not t and not b else "▀" if t and not b else "▄" if b and not t else "█" for t, b in zip(top, bot)))
    return out


# contours très simplifiés des continents (longitude, latitude) : la carte est dessinée en points
CONTINENTS = [
    [(-168,66),(-162,70),(-140,70),(-125,70),(-95,73),(-80,73),(-62,60),(-56,52),(-67,45),(-70,42),(-76,35),(-81,31),(-80,25),(-83,29),(-90,29),(-97,27),(-97,21),(-92,18),(-88,21),(-87,15),(-83,10),(-79,8),(-85,11),(-92,15),(-105,20),(-110,24),(-113,31),(-118,34),(-124,40),(-124,48),(-135,58),(-150,60),(-165,60)],
    [(-55,60),(-45,60),(-20,70),(-20,82),(-60,82),(-72,78),(-55,68)],
    [(-120,72),(-90,80),(-65,82),(-80,73),(-100,70)],
    [(-24,64),(-14,64),(-18,66)],
    [(-80,9),(-72,12),(-62,10),(-50,0),(-35,-6),(-39,-15),(-48,-26),(-58,-38),(-65,-42),(-68,-52),(-72,-54),(-75,-45),(-72,-30),(-70,-18),(-80,-5)],
    [(-10,36),(-9,43),(-2,44),(-5,48),(2,51),(8,54),(10,57),(5,60),(5,62),(15,69),(25,71),(40,68),(60,70),(80,73),(105,78),(140,72),(170,70),(180,68),(180,65),(160,60),(155,52),(142,53),(140,45),(130,42),(127,35),(122,40),(120,30),(110,20),(108,15),(105,9),(100,13),(103,2),(98,8),(97,17),(92,22),(88,22),(80,15),(77,8),(73,17),(70,22),(66,25),(58,24),(55,17),(44,12),(43,15),(39,21),(35,28),(32,31),(35,36),(27,37),(26,40),(23,37),(20,40),(18,40),(16,38),(12,42),(8,44),(3,43),(-1,38),(-6,36)],
    [(-17,21),(-10,30),(-6,36),(10,37),(11,33),(20,32),(32,31),(35,28),(43,12),(51,12),(40,-3),(40,-15),(35,-25),(27,-34),(18,-34),(12,-17),(13,-6),(9,3),(5,5),(-8,4),(-17,14)],
    [(-5,50),(1,51),(2,53),(-2,56),(-3,58),(-6,58),(-5,54),(-3,53)],
    [(130,31),(135,34),(140,36),(142,40),(141,43),(145,44),(141,45),(140,41),(136,36),(131,34)],
    [(114,-22),(122,-18),(130,-12),(137,-12),(142,-11),(146,-19),(153,-26),(150,-37),(141,-38),(135,-34),(129,-32),(115,-34)],
    [(95,5),(104,-3),(106,-6),(100,-1)], [(109,2),(117,7),(119,1),(116,-4),(110,-3)], [(105,-6),(114,-8),(106,-7)],
    [(131,-1),(141,-3),(150,-10),(141,-9),(134,-4)], [(172,-34),(178,-38),(175,-41),(167,-46),(172,-41)], [(44,-25),(50,-15),(49,-12),(43,-17)],
]
# d'où partent les attaques de la carte (longitude, latitude)
ATTAQUES = [(-74,40.7),(116.4,39.9),(37.6,55.7),(-46.6,-23.5),(77.2,28.6),(139.7,35.7),(151.2,-33.9),(3.4,6.5),(-99.1,19.4),(55.3,25.2),(28.9,41),(-118.2,34)]


# ───────────── scène ─────────────
def normaliser(sc):
    sc = json.loads(json.dumps(sc))
    sc["duree"] = float(clamp(float(sc.get("duree", 12)), 4, 40))
    sc.setdefault("fond", {"type": "etoiles"}); sc.setdefault("effets", []); sc.setdefault("cava", True)
    sc.setdefault("palette", "cyan-magenta"); sc.setdefault("formats", "deux"); sc.setdefault("son", "aucun"); sc.setdefault("son_plus", []); sc.setdefault("fonds", [])
    els = []
    for e in sc.get("elements", []):
        e.setdefault("type", "texte"); e["debut"] = float(e.get("debut", 0)); e["fin"] = float(e.get("fin", sc["duree"]))
        e.setdefault("anim", "aucune" if e["type"] in ("terminal", "radar", "cadenas", "bandeau", "ondes", "carte") else "fondu")
        els.append(e)
    sc["elements"] = els
    return sc


def formats_de(sc):
    f = sc.get("formats", "deux")
    return ["pc", "mobile"] if f == "deux" else [f if f in FORMATS else "pc"]


def lire_json(p, defaut=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return defaut


def ecrire_json(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def textes_perso():
    t = {"titre": modeles.TITRE_DEFAUT, "sous": ""}
    try:
        for l in open(TEXTES, encoding="utf-8"):
            if "=" in l:
                k, v = l.split("=", 1); t[k.strip()] = v.strip()
    except OSError: pass
    return t


def ecrire_textes(titre, sous=None):
    t = textes_perso(); t["titre"] = titre.strip() or modeles.TITRE_DEFAUT
    if sous is not None: t["sous"] = sous.strip()
    os.makedirs(CONF, exist_ok=True)
    with open(TEXTES, "w", encoding="utf-8") as f: f.write("".join(f"{k}={v}\n" for k, v in t.items()))


GLOBALES = ("formats", "cava", "palette", "palette_perso", "son", "son_fichier", "son_plus")


def scene_depuis_modele(nom, garder_globales=True):
    t = textes_perso(); sc = modeles.charger_modele(nom, t["titre"], t["sous"] or None)
    if garder_globales:
        cur = lire_json(SCENE_COURANTE, {}) or {}
        for k in GLOBALES:
            if k in cur and not (k == "palette" and cur.get("cava", True)): sc[k] = cur[k]
        if "palette" in cur and not cur.get("cava", True): sc["palette"] = cur["palette"]
    return normaliser(sc)


def inserer_modele(sc, nom, t0, t1):
    """Met un autre modèle (ses éléments + son fond) entre t0 et t1 de la scène ; ce que la scène avait dans ce créneau est coupé."""
    sc = normaliser(sc); tx = textes_perso(); m = normaliser(modeles.charger_modele(nom, tx["titre"], tx["sous"] or None))
    t0 = max(0.0, float(t0)); t1 = float(t1)
    if t1 <= t0 + .3: raise ValueError("la fin doit être après le début")
    sc["duree"] = float(clamp(max(sc["duree"], t1), 4, 40)); t1 = min(t1, sc["duree"])
    nouv = []
    for e in sc["elements"]:                      # on libère le créneau
        d, f = e["debut"], e["fin"]
        if f <= t0 or d >= t1: nouv.append(e); continue
        if d < t0: e = dict(e, fin=t0); nouv.append(e)
        elif f > t1: nouv.append(dict(e, debut=t1))
    for e in m["elements"]:                       # les éléments du modèle, décalés de t0 et coupés à t1
        d = t0 + e["debut"]
        if d >= t1: continue
        nouv.append(dict(e, debut=d, fin=min(t1, t0 + e["fin"])))
    sc["elements"] = sorted(nouv, key=lambda e: e["debut"])
    sc["fonds"] = [s for s in sc.get("fonds", []) if s["fin"] <= t0 or s["debut"] >= t1] + [{"debut": t0, "fin": t1, "fond": m["fond"], "modele": nom}]
    sc["fonds"].sort(key=lambda s: s["debut"])
    sc["effets"] = sorted(set(sc.get("effets", [])) | set(m.get("effets", [])))
    return sc


# ───────────── dessin ─────────────
class Rendu:
    def __init__(self, scene, fmt):
        self.sc = normaliser(scene); self.fmt = fmt
        self.W, self.H = FORMATS[fmt]; self.portrait = self.H > self.W
        self.s = self.W / 1280 * (1.12 if self.portrait else 1.0)
        self.dur = self.sc["duree"]; self.stops = stops_scene(self.sc)
        self.fx = set(self.sc["effets"]); self.cache = {}
        self.els = [self._adapter(e) for e in self.sc["elements"]]
        f = self.sc["fond"]; self.fond_t = f.get("type", "etoiles")
        defauts = {"etoiles": "#06070c", "matrix": "#020804", "grille": "#0a0418", "uni": "#07080d", "degrade": "#08081a", "image": "#000000", "video": "#000000"}
        self.fond_rgb = hex_rgb(f.get("couleur") or defauts.get(self.fond_t, "#07080d"))
        self._init_fond()
        self.sub = []
        for sg in self.sc.get("fonds", []):        # un fond différent pendant un créneau (enchaînement de modèles)
            cs = dict(self.sc, fond=sg["fond"], elements=[], effets=[], fonds=[]); self.sub.append((float(sg["debut"]), float(sg["fin"]), Rendu(cs, fmt)))
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        d = np.sqrt(((xx - self.W / 2) / (self.W / 2)) ** 2 + ((yy - self.H / 2) / (self.H / 2)) ** 2)
        self.vign = (1 - .55 * clamp(1, 0, 1) * np.clip(d - .35, 0, 1) ** 1.6)[:, :, None].astype(np.float32) if "vignette" in self.fx else None

    def _adapter(self, e):
        e = dict(e)
        sur = e.pop("portrait" if self.portrait else "paysage", None); e.pop("paysage" if self.portrait else "portrait", None)
        if isinstance(sur, dict): e.update(sur)
        if "pos" in e and "x" not in e and "y" not in e and e["pos"] in POSITIONS:
            e["x"], e["y"] = POSITIONS[e["pos"]]
        e.setdefault("x", .5); e.setdefault("y", .5)
        return e

    # ----- fonds -----
    def _init_fond(self):
        W, H, s = self.W, self.H, self.s; f = self.sc["fond"]
        base = Image.new("RGBA", (W, H), self.fond_rgb + (255,))
        t = self.fond_t
        if t == "etoiles":
            rng = np.random.default_rng(int(f.get("seed", 7))); n = int(f.get("n", 180)) * (W * H) // (1280 * 720)
            self.etoiles = list(zip(rng.integers(0, W, n).tolist(), rng.integers(0, H, n).tolist(), rng.uniform(40, 180, n).tolist(), rng.uniform(0, 6.28, n).tolist()))
        elif t == "matrix":
            rng = np.random.default_rng(42); self.cell = max(12, int(22 * s)); self.cols = W // self.cell; self.rows = H // self.cell + 2
            self.m_off = rng.uniform(0, self.rows + 30, self.cols); self.m_sp = rng.uniform(.35, .95, self.cols) * 30
            self.m_gl = rng.integers(0, 24, (self.rows, self.cols, 8))
            self.m_font = police("mono_b", self.cell)
        elif t == "degrade":
            hh = np.linspace(0, 1, H)[:, None, None]; c0 = np.array((8, 8, 20), float); c1 = np.array(principale(self.stops), float) * .28
            a = (c0 * (1 - hh) + c1 * hh) * np.ones((1, W, 1)); base = Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")
        elif t == "grille":
            hy = int(H * .55); a = np.zeros((H, W, 3), float)
            top = np.array((10, 4, 24), float); bot = np.array((70, 14, 80), float)
            ys = np.linspace(0, 1, hy)[:, None, None]; a[:hy] = (top * (1 - ys) + bot * ys) * np.ones((1, W, 1))
            a[hy:] = np.array((14, 4, 30), float)
            base = Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")
            R = int(.15 * min(W, H)); cx, cy = W // 2, int(H * .55 - R * .15); sun = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
            sd = np.zeros((2 * R, 2 * R, 4), np.uint8); yy, xx = np.mgrid[0:2 * R, 0:2 * R]
            ins = (xx - R) ** 2 + (yy - R) ** 2 <= R * R; g = (yy / (2 * R))[:, :, None]
            col = np.array((255, 230, 120), float) * (1 - g) + np.array((255, 60, 150), float) * g
            sd[..., :3] = col.astype(np.uint8); sd[..., 3] = ins * 255
            for k in range(7):                                             # bandes sombres du soleil (plus fines vers le haut)
                y0 = int(R * (.95 + k * .16)); y1 = int(y0 + R * .02 * (k + 1))
                if y0 < 2 * R: sd[y0:min(2 * R, y1), :, 3] = 0
            sun = Image.fromarray(sd, "RGBA"); base.alpha_composite(sun, (cx - R, cy - R))
            self.hy = hy
        elif t in ("image", "video"):
            p = f.get("chemin", ""); im = None
            try:
                if t == "image": im = Image.open(p).convert("RGB")
                elif f.get("frames") and os.path.isdir(f["frames"]):
                    self.v_frames = sorted(x for x in os.listdir(f["frames"]) if x.endswith(".png")); im = None
                elif f.get("apercu"): im = Image.open(f["apercu"]).convert("RGB")
            except Exception: im = None
            if im is not None:
                k = max(W / im.size[0], H / im.size[1]); im = im.resize((int(im.size[0] * k) + 1, int(im.size[1] * k) + 1), Image.LANCZOS)
                l, tp = (im.size[0] - W) // 2, (im.size[1] - H) // 2
                base = im.crop((l, tp, l + W, tp + H)).convert("RGBA")
            sombre = float(f.get("assombrir", .45))
            if sombre > 0: base = Image.blend(base, Image.new("RGBA", (W, H), (0, 0, 0, 255)), sombre)
        self.base = base

    def fond(self, t, i):
        img = self._fond_un(t, i)
        for d, f, r in self.sub:
            if d <= t < f:
                a = min(1.0, (t - d) / .35, (f - t) / .35) if f - d > .8 else 1.0
                img = Image.blend(img, r._fond_un(t, i), float(clamp(a, 0, 1))) if a < 1 else r._fond_un(t, i)
                break
        return img

    def _fond_un(self, t, i):
        W, H, s = self.W, self.H, self.s; img = self.base.copy(); ty = self.fond_t
        if ty == "etoiles":
            d = ImageDraw.Draw(img)
            for x, y, b, ph in self.etoiles:
                v = int(min(255, b * (.6 + .4 * math.sin(t * 2.2 + ph)))); d.point((x, y), fill=(v, v, min(255, v + 15), 255))
        elif ty == "matrix":
            bz = self.sc["fond"].get("baisse"); fade = 1.0
            if bz: fade = 1 - .75 * ease((t - bz[0]) / max(.1, bz[1] - bz[0]))
            d = ImageDraw.Draw(img); k = int(t * 5) % 8; L = 16; per = self.rows + 30
            chars = "01<>/\\[]{}=+*#$%ABCDEF"
            for c in range(self.cols):
                head = (self.m_off[c] + self.m_sp[c] * t) % per - 8
                for r in range(max(0, int(head) - L), min(self.rows, int(head) + 1)):
                    dist = head - r
                    if not 0 <= dist < L: continue
                    col = (200, 255, 210) if dist < 1 else (20, int(max(30, 230 - dist * 14)), 60)
                    col = tuple(int(v * fade) for v in col) + (255,)
                    d.text((c * self.cell, r * self.cell), chars[self.m_gl[r, c, k] % len(chars)], font=self.m_font, fill=col)
        elif ty == "grille":
            d = ImageDraw.Draw(img); hy = self.hy; c = principale(self.stops); lc = tuple(int(v) for v in c)
            for k in range(16):
                z = ((k + t * 1.1) % 16) / 16; y = hy + (H - hy) * z ** 2.3
                al = int(60 + 190 * z); d.line([0, y, W, y], fill=lc + (al,), width=max(1, int(1 + 2 * z * s)))
            for j in range(-14, 15):
                xf = W / 2 + j * W * .025; xn = W / 2 + j * W * .30
                d.line([xf, hy, xn, H], fill=lc + (150,), width=max(1, int(2 * s)))
            d.line([0, hy, W, hy], fill=lc + (255,), width=max(2, int(3 * s)))
        elif ty == "video" and getattr(self, "v_frames", None):
            try:
                p = os.path.join(self.sc["fond"]["frames"], self.v_frames[i % len(self.v_frames)])
                img = Image.open(p).convert("RGBA")
                if self.sc["fond"].get("assombrir", .45) > 0:
                    img = Image.blend(img, Image.new("RGBA", img.size, (0, 0, 0, 255)), float(self.sc["fond"].get("assombrir", .45)))
            except Exception: pass
        return img

    # ----- animations -----
    def anim(self, e, t):
        u = t - e["debut"]; da = max(.05, float(e.get("duree_anim", .8))); an = e["anim"]; s = self.s
        a, dy, zoom = 1.0, 0.0, 1.0
        if an in ("fondu", "glitch"): a = ease(u / da)
        elif an == "zoom": k = ease(u / da); a = k; zoom = 1.35 - .35 * k
        elif an == "glisse": k = ease(u / da); a = k; dy = (1 - k) * 70 * s
        elif an == "neon":
            fl = 1.4
            if u < fl:
                on = ((int(u * 22) * 7919) % 13) / 13 < (u / fl) ** .8 * .9 + .05
                a = 1.0 if on else .12
        if e["fin"] < self.dur - .05:
            a *= clamp((e["fin"] - t) / max(.05, float(e.get("sortie", .4))))
        return a, dy, zoom, u

    # ----- éléments -----
    def couche_texte(self, e, txt):
        key = ("t", txt, e.get("taille"), e.get("police", "sans"), e.get("gras"), e.get("style"), e.get("couleur"), e.get("degrade"), e.get("largeur"), e.get("glow", True))
        if key in self.cache: return self.cache[key]
        s, W = self.s, self.W; glow = e.get("glow", True) and "neon" in self.fx
        degrade = bool(e.get("degrade")) or e.get("couleur") == "degrade"
        col = couleur_el(e.get("couleur"), self.stops) or principale(self.stops)
        pad = int(110 * s) if glow else int(10 * s)
        if not txt.strip(): self.cache[key] = None; return None
        if e.get("style") == "ascii":
            lignes = art_ascii(txt.upper() if False else txt, int(e.get("lignes_ascii", 6)))
            cols = max(len(l) for l in lignes); f = police("mono", 20); cw = max(1.0, f.getlength("█"))
            px = max(6, int(float(e.get("largeur", .5)) * W / (cols * cw / 20)))
            fnt = police("mono", px); asc, desc = fnt.getmetrics(); lh = asc + desc; cw = fnt.getlength("█")
            tw, th = int(cols * cw) + 2, lh * len(lignes)
            mask = Image.new("L", (tw + 2 * pad, th + 2 * pad), 0); d = ImageDraw.Draw(mask)
            for k, l in enumerate(lignes): d.text((pad, pad + k * lh), l, font=fnt, fill=255)
        else:
            px = float(e.get("taille", 60)) * s; nom = "sans_b" if e.get("police", "sans") == "sans" else ("mono_b" if e.get("gras") else "mono")
            fnt = police(nom, px)
            for _ in range(14):
                if fnt.getlength(txt) <= .92 * W - 2 * pad + 2 * pad * 0: break
                px *= .92; fnt = police(nom, px)
            bb = fnt.getbbox(txt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
            mask = Image.new("L", (tw + 2 * pad, th + 2 * pad), 0); ImageDraw.Draw(mask).text((pad - bb[0], pad - bb[1]), txt, font=fnt, fill=255)
        lay = couche_depuis_masque(mask, col, self.stops, degrade)
        if glow: lay = halo(lay, s)
        self.cache[key] = lay; return lay

    def dessiner_texte(self, e, img, t, i, a, dy, zoom, u):
        txt = str(e.get("texte", "")); curs = False
        if e["anim"] == "machine":
            n = int(max(0, u) * float(e.get("cps", 14))); curs = int(t * 2) % 2 == 0 or n < len(txt)
            txt = txt[:n] + ("▌" if curs else "")
        lay = self.couche_texte(e, txt)
        if lay is None: return
        w, h = lay.size
        if abs(zoom - 1) > .002:
            lay = lay.resize((max(1, int(w * zoom)), max(1, int(h * zoom))), Image.BILINEAR); w, h = lay.size
        x0, y0 = e["x"] * self.W - w / 2, e["y"] * self.H + dy - h / 2
        poser(img, lay, x0, y0, a)
        if e["anim"] == "glitch" and a > .05:
            rng = np.random.default_rng(900 + i)
            if u < 2.4: self.glitch_zone(img, (x0, y0, w, h), rng, int(14 * (1 - ease((u) / 1.8)) + 3), 6)
            elif rng.random() < .1: self.glitch_zone(img, (x0, y0, w, h), rng, int(rng.integers(3, 12)), 3)

    def glitch_zone(self, img, box, rng, amt, bandes):
        x, y, w, h = [int(v) for v in box]; W, H = img.size
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 - x0 < 4 or y1 - y0 < 4: return
        a = np.array(img.crop((x0, y0, x1, y1)))
        dx = max(1, int(amt * self.s))
        r = np.roll(a[:, :, 0], dx, axis=1); b = np.roll(a[:, :, 2], -dx, axis=1); a[:, :, 0] = r; a[:, :, 2] = b
        hh = a.shape[0]
        for _ in range(bandes):
            yy = int(rng.integers(0, max(1, hh - 6))); bh = int(rng.integers(4, 26)); sh = int(rng.integers(-40, 40) * self.s)
            a[yy:yy + bh] = np.roll(a[yy:yy + bh], sh, axis=1)
        img.paste(Image.fromarray(a, "RGBA"), (x0, y0))

    def couleur_ligne(self, L, col):
        low = L.lower()
        if "open" in low or "[ ok" in low or "✓" in L or "granted" in low or "verrouillée" in low: return (90, 235, 150)
        return col

    def dessiner_terminal(self, e, img, t, i, a):
        s, W, H = self.s, self.W, self.H; lignes = [str(x) for x in e.get("lignes", [])]
        if not lignes: return
        hor = self.cache.get(("h", id(e)))
        if hor is None:
            hor = []; d0 = e["debut"]; tt = d0
            if e.get("tape"):
                cps = float(e.get("cps", 24))
                for L in lignes:
                    if L.startswith("$ ") or e.get("tape_tout"): du = len(L) / cps; hor.append((tt, tt + du, L)); tt += du + .3
                    else: hor.append((tt, tt, L)); tt += .12
            else:
                pas = float(e.get("pas", .6))
                for k, L in enumerate(lignes): hor.append((d0 + k * pas, d0 + k * pas, L))
            self.cache[("h", id(e))] = hor
        px = float(e.get("taille", 24)) * s; X, Y = e["x"] * W, e["y"] * H
        mx = max(len(L) for L in lignes) + (8 if e.get("ok") else 1)
        lim = .96 * W - X
        if mx * .602 * px > lim: px = max(8, lim / (mx * .602))
        f = police("mono", px); lh = int(px * 1.55); col = couleur_el(e.get("couleur", "#78c896"), self.stops, (120, 200, 150)) or principale(self.stops)
        lay = Image.new("RGBA", (int(W - X) + 4, lh * len(lignes) + int(px)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); last = None
        for k, (t0, t1, L) in enumerate(hor):
            if t < t0: break
            txt = L if t >= t1 else L[:int(len(L) * (t - t0) / max(1e-6, t1 - t0))]
            if L.startswith("$ ") and txt and not e.get("tape_tout"): c = tuple(principale(self.stops))
            else: c = self.couleur_ligne(L, col)
            d.text((0, k * lh), txt, font=f, fill=tuple(int(v) for v in c) + (255,)); w = f.getlength(txt)
            if e.get("ok") and L.rstrip().endswith("..") and t >= t1:
                if t >= t1 + .25: d.text((w + px * .6, k * lh), "[ OK ]", font=f, fill=(80, 255, 150, 255))
                elif int(t * 6) % 2 == 0: d.text((w + px * .6, k * lh), "...", font=f, fill=(200, 180, 90, 255))
            last = (k, w)
        if e.get("curseur", True) and last and int(t * 2) % 2 == 0:
            k, w = last; d.rectangle([w + 3, k * lh + px * .12, w + 3 + px * .55, k * lh + px * 1.05], fill=(80, 255, 150, 255))
        poser(img, lay, X, Y, a)

    def dessiner_radar(self, e, img, t, i, a):
        R = int(float(e.get("rayon", .28)) * min(self.W, self.H)); c = R + 12; u = t - e["debut"]
        lay = Image.new("RGBA", (2 * c, 2 * c), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); col = tuple(int(v) for v in principale(self.stops))
        dim = tuple(int(v * .4) for v in col)
        for rr in (R, int(R * .66), int(R * .33)): d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=dim + (255,), width=2)
        d.line([c - R, c, c + R, c], fill=dim + (200,), width=1); d.line([c, c - R, c, c + R], fill=dim + (200,), width=1)
        ang = (u * 2.4) % (2 * math.pi)
        for k in range(40, -1, -1):
            a2 = ang - k * .03; d.line([c, c, c + R * math.cos(a2), c + R * math.sin(a2)], fill=col + (int(130 * (1 - k / 40)),), width=3)
        for px_, py_ in ((-.4, -.3), (.47, -.13), (.2, .5), (-.57, .23), (.03, -.67)):
            X, Y = c + px_ * R, c + py_ * R; pa = math.atan2(py_, px_) % (2 * math.pi)
            close = min(abs(pa - ang), 2 * math.pi - abs(pa - ang)); lit = max(0, 1 - close / .6); r = max(3, int(R * .02))
            d.ellipse([X - r, Y - r, X + r, Y + r], fill=(int(60 + 80 * lit), int(80 + 175 * lit), 120, 255))
        poser(img, lay, e["x"] * self.W - c, e["y"] * self.H - c, a)

    def dessiner_forme(self, e, img, t, i, a, u):
        W, H, s = self.W, self.H, self.s; fm = e.get("forme", "cadre"); col = couleur_el(e.get("couleur"), self.stops) or principale(self.stops)
        col = tuple(int(v) for v in col); glow = e.get("glow", True) and "neon" in self.fx; wd = max(2, int(3 * s))
        cx, cy = e["x"] * W, e["y"] * H
        if fm == "ligne":
            k = ease(u / .9) if e.get("anim") == "grandit" else 1.0; w = float(e.get("w", .3)) * W * k
            if w < 2: return
            lay = Image.new("RGBA", (int(w) + 4, wd + 4), col + (255,)); poser(img, lay, cx - w / 2, cy - wd / 2, a); return
        key = ("f", fm, e.get("w"), e.get("h"), col, glow)
        lay = self.cache.get(key)
        if lay is None:
            w = int(float(e.get("w", .5)) * W); h = int(float(e.get("h", .4)) * H); pad = int(110 * s) if glow else 8
            lay = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            if fm == "cercle": d.ellipse([pad, pad, pad + w, pad + h], outline=col + (255,), width=wd)
            elif fm == "barre": d.rectangle([pad, pad, pad + w, pad + h], outline=col + (255,), width=2)
            else: d.rounded_rectangle([pad, pad, pad + w, pad + h], radius=int(14 * s), outline=col + (255,), width=wd)
            if glow: lay = halo(lay, s)
            self.cache[key] = lay
        if fm == "barre":
            lay = lay.copy(); w = int(float(e.get("w", .5)) * W); h = int(float(e.get("h", .4)) * H); pad = int(110 * s) if glow else 8
            k = clamp(u / max(.1, e["fin"] - e["debut"])); ImageDraw.Draw(lay).rectangle([pad + 3, pad + 3, pad + 3 + int((w - 6) * k), pad + h - 3], fill=col + (255,))
        poser(img, lay, cx - lay.size[0] / 2, cy - lay.size[1] / 2, a)

    def dessiner_image(self, e, img, t, i, a, dy, zoom):
        key = ("i", e.get("chemin"), e.get("largeur"), e.get("rond", True))
        lay = self.cache.get(key)
        if lay is None:
            try: im = Image.open(e.get("chemin", "")).convert("RGBA")
            except Exception: self.cache[key] = False; return
            w = int(float(e.get("largeur", .25)) * self.W); k = w / im.size[0]; im = im.resize((w, max(1, int(im.size[1] * k))), Image.LANCZOS)
            if e.get("rond", True):
                m = min(im.size); im = im.crop(((im.size[0] - m) // 2, (im.size[1] - m) // 2, (im.size[0] - m) // 2 + m, (im.size[1] - m) // 2 + m))
                mk = Image.new("L", im.size, 0); ImageDraw.Draw(mk).ellipse([0, 0, m - 1, m - 1], fill=255); im.putalpha(mk)
                ring = tuple(int(v) for v in principale(self.stops)); d = ImageDraw.Draw(im); d.ellipse([0, 0, m - 1, m - 1], outline=ring + (255,), width=max(3, int(4 * self.s)))
            lay = im; self.cache[key] = lay
        if lay is False: return
        w, h = lay.size
        if abs(zoom - 1) > .002: lay = lay.resize((max(1, int(w * zoom)), max(1, int(h * zoom))), Image.BILINEAR); w, h = lay.size
        poser(img, lay, e["x"] * self.W - w / 2, e["y"] * self.H + dy - h / 2, a)

    def dessiner_cadenas(self, e, img, t, i, a):
        """un cadenas qui tremble puis s'ouvre à « ouvre » secondes après son arrivée"""
        W, H, s = self.W, self.H, self.s; u = t - e["debut"]; ouvre = float(e.get("ouvre", 3.0))
        h = int(float(e.get("taille", .4)) * H); w = int(h * .62); glow = e.get("glow", True) and "neon" in self.fx
        k = ease((u - ouvre) / .5); pad = int(70 * s) if glow else 8
        col = tuple(int(v) for v in principale(self.stops)) if u >= ouvre else (255, 106, 106)
        dx = 0.0
        if ouvre - .8 < u < ouvre: dx = math.sin(u * 62) * 5 * s * (u - (ouvre - .8)) / .8
        lay = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        tw = max(4, int(w * .11)); r = int(w * .26); xl, xr = pad + w // 2 - r, pad + w // 2 + r
        top = pad + int(h * .5); lift = int(k * h * .22); cy = pad + int(h * .43) - lift
        d.arc([xl, cy - r, xr, cy + r], 180, 360, fill=col + (255,), width=tw)
        d.line([xr, cy, xr, top + int(h * .04)], fill=col + (255,), width=tw)
        d.line([xl, cy, xl, (top + h * .04) * (1 - k) + (cy + h * .07) * k], fill=col + (255,), width=tw)
        d.rounded_rectangle([pad, top, pad + w, pad + h], radius=int(w * .1), fill=col + (255,))
        kx, ky = pad + w // 2, top + int((h - (top - pad)) * .42); kr = int(w * .075)
        d.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=(8, 10, 22, 255))
        d.polygon([(kx - kr // 2, ky), (kx + kr // 2, ky), (kx + kr, ky + int(kr * 2.6)), (kx - kr, ky + int(kr * 2.6))], fill=(8, 10, 22, 255))
        if glow: lay = halo(lay, s)
        poser(img, lay, e["x"] * W - lay.size[0] / 2 + dx, e["y"] * H - lay.size[1] / 2, a)

    def dessiner_bandeau(self, e, img, t, i, a, u):
        """un bandeau (nom + ligne de titre) qui glisse depuis la gauche, comme à la télé"""
        W, H, s = self.W, self.H, self.s; w = int(float(e.get("w", .7)) * W); h = int(float(e.get("h", .2)) * H)
        k = ease(u / .7)
        if e["fin"] < self.dur - .05: k = min(k, ease((e["fin"] - t) / .6))
        if k <= .004: return
        col = tuple(int(v) for v in (couleur_el(e.get("couleur"), self.stops) or principale(self.stops)))
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rectangle([0, 0, w - 1, h - 1], fill=(10, 12, 26, 232)); bar = max(8, int(16 * s)); d.rectangle([0, 0, bar, h - 1], fill=col + (255,))
        d.rectangle([0, h - max(3, int(4 * s)), w - 1, h - 1], fill=col + (150,))
        px = h * .42; titre = str(e.get("texte", "")); sous = str(e.get("sous", "")); pad = bar + int(26 * s)
        f = police("sans_b", px)
        for _ in range(12):
            if f.getlength(titre) <= w - pad - 20 * s: break
            px *= .9; f = police("sans_b", px)
        d.text((pad, h * (.38 if sous else .5)), titre, font=f, fill=(238, 240, 255, 255), anchor="lm")
        if sous: d.text((pad, h * .75), sous, font=police("mono", h * .17), fill=col + (255,), anchor="lm")
        x0 = e["x"] * W - w / 2; x0 -= (1 - k) * (x0 + w)
        poser(img, lay, x0, e["y"] * H - h / 2, a)

    # ----- effets sur toute l'image -----
    def _couleur_x(self, f):
        """couleur du dégradé de la palette à la position f (0 → 1)"""
        st = self.stops; f = clamp(f) * (len(st) - 1); k = min(int(f), len(st) - 2); r = f - k
        return tuple(int(st[k][j] * (1 - r) + st[k + 1][j] * r) for j in range(3))

    def dessiner_ondes(self, e, img, t, i, a, u):
        """des barres de type Cava qui dansent puis dessinent la silhouette du titre"""
        txt = str(e.get("texte", "")); s, W = self.s, self.W
        if not txt.strip(): return
        key = ("o", txt, e.get("taille"), e.get("barres"))
        d = self.cache.get(key)
        if d is None:
            px = float(e.get("taille", 220)) * s; fnt = police("sans_b", px)
            for _ in range(14):
                if fnt.getlength(txt) <= .86 * W: break
                px *= .92; fnt = police("sans_b", px)
            bb = fnt.getbbox(txt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
            m = Image.new("L", (tw, th), 0); ImageDraw.Draw(m).text((-bb[0], -bb[1]), txt, font=fnt, fill=255)
            arr = np.array(m) > 110; n = int(e.get("barres", 54)); tops, bots = [], []
            for k in range(n):
                c0, c1 = int(k * tw / n), max(int(k * tw / n) + 1, int((k + 1) * tw / n)); rows = np.where(arr[:, c0:c1].any(axis=1))[0]
                if len(rows): tops.append(float(rows[0])); bots.append(float(rows[-1]))
                else: tops.append(th / 2 - 2.0); bots.append(th / 2 + 2.0)
            d = (tw, th, n, tops, bots); self.cache[key] = d
        tw, th, n, tops, bots = d
        kf = ease((u - float(e.get("forme", 3.0))) / 1.6); lay = Image.new("RGBA", (tw + 8, th + 8), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        pas = tw / n; bw = max(2.0, pas * .64); cy = th / 2 + 4; env = clamp(u / .5)
        for k in range(n):
            beat = .62 + .38 * abs(math.sin(u * 3.4 + k * .21))
            amp = th * .5 * (.12 + .88 * abs(math.sin(u * (4.2 + (k * 7 % 5) * .9) + k * 1.7))) * beat * env
            top = cy - amp + (tops[k] + 4 - (cy - amp)) * kf; bot = cy + amp + (bots[k] + 4 - (cy + amp)) * kf
            if bot - top < 3: top, bot = cy - 1.5, cy + 1.5
            x = 4 + k * pas + (pas - bw) / 2; c = self._couleur_x(k / max(1, n - 1))
            dr.rounded_rectangle([x, top, x + bw, bot], radius=bw / 2, fill=c + (255,))
        poser(img, lay, e["x"] * W - lay.size[0] / 2, e["y"] * self.H - lay.size[1] / 2, a)

    def dessiner_carte(self, e, img, t, i, a, u):
        """une carte du monde en points avec des attaques (arcs rouges) qui visent une cible"""
        W, H, s = self.W, self.H, self.s
        cw = float(e.get("w", .86)) * W; lat0, lat1 = 78.0, -56.0; ch = cw * (lat0 - lat1) / 360.0
        key = ("c", int(cw))
        d = self.cache.get(key)
        if d is None:
            terre = Image.new("L", (360, 180), 0); dt = ImageDraw.Draw(terre)
            for poly in CONTINENTS: dt.polygon([(lo + 180, 90 - la) for lo, la in poly], fill=255)
            arr = np.array(terre) > 0; lay = Image.new("RGBA", (int(cw) + 20, int(ch) + 20), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
            col = tuple(int(v * .55) for v in principale(self.stops)); r = max(1.6, cw / 360 * 1.15)
            for la in np.arange(lat0, lat1, -3.0):
                for lo in np.arange(-178.0, 180.0, 3.0):
                    if arr[int(90 - la), int(lo + 180)]:
                        x = 10 + (lo + 180) / 360 * cw; y = 10 + (lat0 - la) / (lat0 - lat1) * ch
                        dr.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,))
            d = lay; self.cache[key] = d
        ox, oy = e["x"] * W - cw / 2 - 10, e["y"] * H - ch / 2 - 10
        poser(img, d, ox, oy, min(1.0, u / .8) * a)
        def pt(lo, la): return ox + 10 + (lo + 180) / 360 * cw, oy + 10 + (lat0 - la) / (lat0 - lat1) * ch
        cible = pt(*e.get("cible", (2.3, 48.9))); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        rouge = (255, 90, 90); n_ok = 0; sources = e.get("sources", ATTAQUES)
        for k, (lo, la) in enumerate(sources):
            t0 = .9 + k * float(e.get("pas", .55)); v = u - t0
            if v < 0: continue
            sx, sy = pt(lo, la); dx, dy = cible[0] - sx, cible[1] - sy; dist = math.hypot(dx, dy)
            cx_, cy_ = (sx + cible[0]) / 2, (sy + cible[1]) / 2 - dist * .28
            p = clamp(v / .9); n_ok += 1 if p >= 1 else 0
            pr = 3 + 14 * clamp(v / 1.2); fade = 1 - clamp(v / 1.2)
            dr.ellipse([sx - 3 * s, sy - 3 * s, sx + 3 * s, sy + 3 * s], fill=rouge + (255,))
            if fade > 0: dr.ellipse([sx - pr * s, sy - pr * s, sx + pr * s, sy + pr * s], outline=rouge + (int(200 * fade),), width=max(1, int(2 * s)))
            seg = 28; vie = 1 - clamp((v - .9) / 2.2)
            for q in range(seg):
                f0, f1 = q / seg * p, (q + 1) / seg * p
                if f1 <= f0: continue
                def bz(f): return ((1 - f) ** 2 * sx + 2 * (1 - f) * f * cx_ + f * f * cible[0], (1 - f) ** 2 * sy + 2 * (1 - f) * f * cy_ + f * f * cible[1])
                al = int(255 * vie * (.25 + .75 * (q / seg)))
                if al > 3: dr.line([bz(f0), bz(f1)], fill=rouge + (al,), width=max(2, int(3 * s)))
            if 0 < v - .9 < 1.0:
                rr = (v - .9) * 40 * s; dr.ellipse([cible[0] - rr, cible[1] - rr, cible[0] + rr, cible[1] + rr], outline=(120, 230, 160, int(220 * (1 - (v - .9)))), width=max(1, int(2 * s)))
        r2 = 5 * s; dr.ellipse([cible[0] - r2, cible[1] - r2, cible[0] + r2, cible[1] + r2], fill=(120, 230, 160, 255))
        poser(img, lay, 0, 0, a)
        f = police("mono", (22 if not self.portrait else 27) * s); L = Image.new("RGBA", (int(W * .8), int(40 * s)), (0, 0, 0, 0))
        ImageDraw.Draw(L).text((0, 0), "MENACES DÉTECTÉES : %02d   //   BLOQUÉES : %02d" % (min(len(sources), n_ok + (1 if n_ok < len(sources) and u > .9 else 0)), n_ok), font=f, fill=tuple(int(v) for v in principale(self.stops)) + (255,))
        poser(img, L, W * .07, max(6, oy - 46 * s), a)

    def effets(self, img, i, t):
        rgb = np.array(img.convert("RGB")); W, H, s = self.W, self.H, self.s
        rng = np.random.default_rng(7000 + i)
        if "glitch" in self.fx:
            p = .85 if t < 1.2 else .12
            if rng.random() < p:
                dx = max(1, int(rng.integers(3, 14) * s)); a = rgb.astype(np.int16); out = a.copy()
                out[:, :, 0] = np.roll(a[:, :, 0], dx, axis=1); out[:, :, 2] = np.roll(a[:, :, 2], -dx, axis=1); rgb = np.clip(out, 0, 255).astype(np.uint8)
                for _ in range(int(rng.integers(3, 8))):
                    y = int(rng.integers(0, max(1, H - 20))); h = int(rng.integers(4, 26)); sh = int(rng.integers(-40, 40) * s); rgb[y:y + h] = np.roll(rgb[y:y + h], sh, axis=1)
        if "vhs" in self.fx:
            a = rgb.astype(np.int16); dx = max(2, int(3 * s)); out = a.copy()
            out[:, :, 0] = np.roll(a[:, :, 0], dx, axis=1); out[:, :, 2] = np.roll(a[:, :, 2], -dx, axis=1)
            y = int(((t * .25) % 1) * H); bh = max(20, int(H * .05)); out[y:y + bh] = np.roll(out[y:y + bh], int(14 * s), axis=1)
            y2 = int(((t * .6) % 1) * H); out[y2:y2 + max(4, int(6 * s))] += 38
            out = out + rng.normal(0, 9, out.shape[:2])[:, :, None].astype(np.int16)
            rgb = np.clip(out, 0, 255).astype(np.uint8)
            im = Image.fromarray(rgb); d = ImageDraw.Draw(im); f = police("mono_b", 30 * s)
            if int(t * 2) % 2 == 0 or t < 1: d.text((int(.05 * W), int(.06 * H)), "PLAY ▶", font=f, fill=(235, 235, 240))
            rgb = np.array(im)
        if "bruit" in self.fx:
            rgb = np.clip(rgb.astype(np.int16) + rng.normal(0, 9, rgb.shape[:2])[:, :, None].astype(np.int16), 0, 255).astype(np.uint8)
        if "scanlines" in self.fx:
            a = rgb.astype(np.int16); a[1::2] -= 14; rgb = np.clip(a, 0, 255).astype(np.uint8)
        if self.vign is not None: rgb = (rgb.astype(np.float32) * self.vign).astype(np.uint8)
        if t > self.dur - .7:
            k = clamp((t - (self.dur - .7)) / .7); fr = np.array(self.fond_rgb, np.float32)
            rgb = (rgb.astype(np.float32) * (1 - k) + fr * k).astype(np.uint8)
        return Image.fromarray(rgb, "RGB")

    # ----- une image -----
    def frame(self, i):
        t = i / FPS; img = self.fond(t, i)
        for e in self.els:
            if not (e["debut"] <= t < e["fin"]): continue
            a, dy, zoom, u = self.anim(e, t)
            if a <= .004: continue
            ty = e["type"]
            if ty == "texte": self.dessiner_texte(e, img, t, i, a, dy, zoom, u)
            elif ty == "terminal": self.dessiner_terminal(e, img, t, i, a)
            elif ty == "radar": self.dessiner_radar(e, img, t, i, a)
            elif ty == "forme": self.dessiner_forme(e, img, t, i, a, u)
            elif ty == "image": self.dessiner_image(e, img, t, i, a, dy, zoom)
            elif ty == "cadenas": self.dessiner_cadenas(e, img, t, i, a)
            elif ty == "bandeau": self.dessiner_bandeau(e, img, t, i, a, u)
            elif ty == "ondes": self.dessiner_ondes(e, img, t, i, a, u)
            elif ty == "carte": self.dessiner_carte(e, img, t, i, a, u)
        return self.effets(img, i, t)


# ───────────── son ─────────────
def faire_audio(sc, chemin):
    """Fabrique un petit fichier son (clics de clavier, bips ou nappe grave + bruitages en plus) → True si fait"""
    mode = sc.get("son", "aucun"); plus = set(sc.get("son_plus", [])) & set(SONS_PLUS)
    base = mode in ("clavier", "bip", "nappe")
    if not base and not plus: return False
    if mode == "fichier": return False
    sr = 44100; dur = float(sc["duree"]); n = int(sr * dur); out = np.zeros(n, np.float32); rng = np.random.default_rng(3)
    def mix(t0, snd, vol=1.0):
        a = int(t0 * sr)
        if a >= n or a + len(snd) <= 0: return
        if a < 0: snd = snd[-a:]; a = 0
        b = min(n, a + len(snd)); out[a:b] += snd[:b - a] * vol
    def clic():
        m = int(sr * .03); x = rng.normal(0, 1, m) * np.exp(-np.arange(m) / (sr * .004)); return (x * .35).astype(np.float32)
    def bip(f=880, d=.07):
        m = int(sr * d); x = np.sin(2 * np.pi * f * np.arange(m) / sr) * np.exp(-np.arange(m) / (sr * d * .6)); return (x * .3).astype(np.float32)
    def thunk():
        m = int(sr * .45); tt = np.arange(m) / sr; x = np.sin(2 * np.pi * (90 - 40 * tt) * tt) * np.exp(-tt * 7); return (x * .6).astype(np.float32)
    # ---- bruitages en plus ----
    def passe_bas(x, k): return np.convolve(x, np.ones(k) / k, mode="same")
    def whoosh(d=.55):
        m = int(sr * d); tt = np.arange(m) / sr; x = passe_bas(rng.normal(0, 1, m), 30) * 3.0
        return (x * np.sin(np.pi * tt / d) ** 2 * .55).astype(np.float32)
    def glitch(d=.28):
        out_ = np.zeros(int(sr * d), np.float32); p = 0
        while p < len(out_) - 200:
            L = int(sr * rng.uniform(.012, .05)); f = rng.choice((220, 440, 1760, 3520)); tt = np.arange(L) / sr
            seg = np.sign(np.sin(2 * np.pi * f * tt)) * .22 if rng.random() < .5 else rng.normal(0, .25, L)
            seg = np.round(seg * 4) / 4; out_[p:p + L] += seg[:len(out_) - p].astype(np.float32); p += L + int(sr * rng.uniform(0, .03))
        return out_
    def impact():
        m = int(sr * 1.5); tt = np.arange(m) / sr
        x = np.sin(2 * np.pi * (62 - 30 * np.minimum(tt, 1)) * tt) * np.exp(-tt * 2.6) + passe_bas(rng.normal(0, 1, m), 60) * np.exp(-tt * 9) * 1.4
        return (x * .75).astype(np.float32)
    def riser(d=1.4):
        m = int(sr * d); tt = np.arange(m) / sr; f = 180 + 1500 * (tt / d) ** 2
        x = np.sin(2 * np.pi * np.cumsum(f) / sr) * .3 + passe_bas(rng.normal(0, 1, m), 8) * .5
        return (x * (tt / d) ** 1.8 * .5).astype(np.float32)
    def ping():
        m = int(sr * 1.1); tt = np.arange(m) / sr; x = np.sin(2 * np.pi * 1450 * tt) * np.exp(-tt * 5)
        e = np.zeros(m, np.float32); k = int(sr * .18); e[k:] = x[:m - k] * .35
        return ((x + e) * .35).astype(np.float32)
    def alarme(d=1.2):
        m = int(sr * d); tt = np.arange(m) / sr; f = np.where((tt * 3.3).astype(int) % 2 == 0, 740, 960)
        return (np.sin(2 * np.pi * np.cumsum(f) / sr) * np.minimum(1, (d - tt) * 4) * .28).astype(np.float32)
    def decrypt(d=.6):
        o = np.zeros(int(sr * d), np.float32); p = 0
        while p < len(o) - 400:
            L = int(sr * .03); f = rng.uniform(900, 2800); tt = np.arange(L) / sr
            o[p:p + L] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 70) * .22).astype(np.float32); p += L
        return o
    def acces():
        o = np.zeros(int(sr * .9), np.float32)
        for k, f in enumerate((523.3, 659.3, 784.0)):
            m = int(sr * .45); tt = np.arange(m) / sr; s = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 6) * .26
            a = int(sr * .11 * k); o[a:a + m] += s.astype(np.float32)
        return o
    def tv(d=.3):
        m = int(sr * d); tt = np.arange(m) / sr
        return (rng.normal(0, 1, m) * .22 * np.exp(-tt * 9) * (1 + .5 * np.sin(2 * np.pi * 60 * tt))).astype(np.float32)
    # ---- le son choisi (clavier / bips / nappe) ----
    for e in (sc["elements"] if base else []):
        t0 = float(e.get("debut", 0)); ty = e.get("type")
        if ty == "terminal":
            ls = [str(x) for x in e.get("lignes", [])]; tt = t0
            if e.get("tape"):
                cps = float(e.get("cps", 24))
                for L in ls:
                    if L.startswith("$ "):
                        for k, ch in enumerate(L):
                            if ch != " ": mix(tt + k / cps, clic() if mode != "bip" else bip(1200, .02), .8)
                        tt += len(L) / cps + .3
                    else: mix(tt, clic() if mode != "bip" else bip(660, .04), .6); tt += .12
            else:
                pas = float(e.get("pas", .6))
                for k, L in enumerate(ls):
                    mix(t0 + k * pas, clic() if mode == "clavier" else bip(880, .05), .7)
                    if e.get("ok") and L.rstrip().endswith(".."): mix(t0 + k * pas + .25, bip(1320, .05), .5)
        elif ty == "texte":
            if e.get("anim") == "machine":
                for k in range(len(str(e.get("texte", "")))): mix(t0 + k / float(e.get("cps", 14)), clic(), .8)
            elif mode in ("clavier", "nappe"): mix(t0, thunk(), .9)
            else: mix(t0, bip(988, .09), .8)
        elif ty in ("radar", "image", "forme") and mode == "bip": mix(t0, bip(740, .06), .5)
        elif ty == "cadenas": mix(t0 + float(e.get("ouvre", 3.0)), thunk() if mode != "bip" else bip(520, .14), .9)
        elif ty == "bandeau": mix(t0, clic() if mode == "clavier" else bip(660, .08), .7)
    if mode == "nappe":
        tt = np.arange(n) / sr; pad = np.zeros(n, np.float32)
        for f, v in ((55, .5), (82.4, .35), (110.3, .3), (164.9, .15)):
            pad += (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * f * 2.003 * tt)) * v
        pad *= (.6 + .4 * np.sin(2 * np.pi * .25 * tt)) * np.minimum(1, tt / 1.5) * np.minimum(1, (dur - tt) / 1.5) * .22
        out += pad.astype(np.float32)
    # ---- les bruitages en plus, placés selon la scène ----
    if plus:
        coupures = [float(s["debut"]) for s in sc.get("fonds", [])]          # moments où un autre modèle prend la place
        textes = [e for e in sc["elements"] if e.get("type") == "texte" and e.get("anim") != "machine"]
        if "whoosh" in plus:
            for e in sc["elements"]:
                if e.get("type") in ("texte", "image", "bandeau", "carte", "forme") and e.get("anim") != "machine": mix(float(e["debut"]) - .12, whoosh(), .8)
        if "glitch" in plus:
            for e in sc["elements"]:
                if e.get("anim") == "glitch": mix(float(e["debut"]), glitch(), .9)
            for c in coupures + ([0.0] if "glitch" in sc.get("effets", []) else []): mix(c, glitch(), .9)
        if "impact" in plus:
            if textes: mix(float(textes[0]["debut"]), impact(), .9)
            for c in coupures: mix(c, impact(), .8)
            for e in sc["elements"]:
                if e.get("type") == "cadenas": mix(float(e["debut"]) + float(e.get("ouvre", 3.0)), impact(), .8)
        if "riser" in plus:
            if textes: mix(float(textes[0]["debut"]) - 1.4, riser(), .9)
            for c in coupures: mix(c - 1.4, riser(), .8)
        if "ping" in plus:
            for e in sc["elements"]:
                if e.get("type") == "radar":
                    tt = float(e["debut"]) + .3
                    while tt < float(e["fin"]) - .3: mix(tt, ping(), .8); tt += 1.4
        if "alarme" in plus:
            for e in sc["elements"]:
                if e.get("type") == "bandeau": mix(float(e["debut"]), alarme(), .9)
        if "decrypt" in plus:
            for e in sc["elements"]:
                if e.get("type") in ("terminal", "cadenas"): mix(float(e["debut"]), decrypt(), .9)
        if "acces" in plus:
            for e in sc["elements"]:
                if e.get("type") == "cadenas": mix(float(e["debut"]) + float(e.get("ouvre", 3.0)) + .1, acces(), .9)
                elif e.get("type") == "terminal" and e.get("ok"):
                    mix(float(e["debut"]) + float(e.get("pas", .6)) * len(e.get("lignes", [])) + .2, acces(), .8)
        if "tv" in plus:
            for c in [0.0] + coupures: mix(c, tv(), 1.0)
            for e in sc["elements"]:
                if e.get("type") == "image": mix(float(e["debut"]), tv(.2), .7)
    m = np.max(np.abs(out)); out = out / m * .85 if m > .85 else out
    fo = int(sr * .6); out[-fo:] *= np.linspace(1, 0, fo)
    with wave.open(chemin, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype(np.int16).tobytes())
    return True


# ───────────── fabrication d'une vidéo ─────────────
_R = None
def _init(sc, fmt):
    global _R; _R = Rendu(sc, fmt)
def _frame(i): return _R.frame(i).tobytes()


def nom_sortie(sc, fmt):
    d = dossier_sortie(); base = f"intro-{sc.get('modele', 'perso')}-{ {'pc': 'pc', 'mobile': 'mobile', 'carre': 'carre'}[fmt] }"
    p = os.path.join(d, base + ".mp4"); k = 2
    while os.path.exists(p): p = os.path.join(d, f"{base}-{k}.mp4"); k += 1
    return p


def preparer_fond_video(sc, fmt, tmp):
    for k, f in enumerate([sc["fond"]] + [s["fond"] for s in sc.get("fonds", [])]): _un_fond_video(sc, f, fmt, tmp, k)


def _un_fond_video(sc, f, fmt, tmp, k=0):
    if f.get("type") != "video" or not f.get("chemin"): return
    W, H = FORMATS[fmt]; dd = os.path.join(tmp, "fondvideo%d" % k); os.makedirs(dd, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f["chemin"], "-t", str(sc["duree"]), "-vf",
                    f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", os.path.join(dd, "%04d.png")], check=False)
    f["frames"] = dd


def rendre(sc, fmt, sortie, progres=None, nb_proc=None):
    sc = normaliser(sc); n = int(sc["duree"] * FPS); W, H = FORMATS[fmt]; tmp = tempfile.mkdtemp(prefix="intros-")
    proc = None
    try:
        preparer_fond_video(sc, fmt, tmp)
        wav = os.path.join(tmp, "son.wav"); a_son = faire_audio(sc, wav)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
        if a_son: cmd += ["-i", wav]
        elif sc.get("son") == "fichier" and sc.get("son_fichier") and os.path.exists(sc["son_fichier"]):
            cmd += ["-i", sc["son_fichier"]]; a_son = True
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
        if a_son: cmd += ["-c:a", "aac", "-b:a", "160k", "-af", f"afade=t=out:st={max(0, sc['duree'] - 1):.2f}:d=1", "-t", f"{sc['duree']:.2f}", "-shortest"]
        cmd += ["-movflags", "+faststart", sortie]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        nb = nb_proc or max(1, min(4, os.cpu_count() or 2))
        ctx = multiprocessing.get_context("fork")
        with ctx.Pool(nb, initializer=_init, initargs=(sc, fmt)) as pool:
            for k, buf in enumerate(pool.imap(_frame, range(n), chunksize=2)):
                proc.stdin.write(buf)
                if progres: progres(k + 1, n)
        proc.stdin.close(); rc = proc.wait()
        return rc == 0 and os.path.exists(sortie)
    finally:
        if proc and proc.poll() is None: proc.kill()
        shutil.rmtree(tmp, ignore_errors=True)


def apercu(sc, fmt, t, sortie):
    sc = normaliser(sc); tmp = None
    f = sc["fond"]
    if f.get("type") == "video" and f.get("chemin"):
        tmp = tempfile.mkdtemp(prefix="intros-"); png = os.path.join(tmp, "f.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", f["chemin"], "-frames:v", "1", png], check=False)
        if os.path.exists(png): f["apercu"] = png
    try:
        r = Rendu(sc, fmt); im = r.frame(int(clamp(t, 0, sc["duree"] - .04) * FPS)); im.save(sortie); return True
    finally:
        if tmp: shutil.rmtree(tmp, ignore_errors=True)


# ───────────── ligne de commande ─────────────
def _cycle(cle):
    sc = lire_json(SCENE_COURANTE, None) or scene_depuis_modele("glitch", False)
    if cle == "formats":
        o = ["deux", "pc", "mobile", "carre"]; sc["formats"] = o[(o.index(sc.get("formats", "deux")) + 1) % 4] if sc.get("formats", "deux") in o else "deux"
    elif cle == "cava": sc["cava"] = not sc.get("cava", True)
    elif cle == "son":
        o = ["aucun", "clavier", "bip", "nappe"]; c = sc.get("son", "aucun"); sc["son"] = o[(o.index(c) + 1) % 4] if c in o else "aucun"
    ecrire_json(SCENE_COURANTE, sc); return etat(cle)


def etat(cle):
    sc = lire_json(SCENE_COURANTE, {}) or {}
    if cle == "formats": return NOMS_FORMAT.get(sc.get("formats", "deux"), "PC + mobile")
    if cle == "cava": return "ON" if sc.get("cava", True) else "OFF"
    if cle == "son": return {"aucun": "sans son", "clavier": "clavier", "bip": "bips", "nappe": "nappe", "fichier": "mon fichier"}.get(sc.get("son", "aucun"), "sans son")
    if cle == "titre": return textes_perso()["titre"]
    return ""


def generer(sc):
    sc = normaliser(sc); fs = formats_de(sc); fin = []
    for k, fm in enumerate(fs):
        sortie = nom_sortie(sc, fm); t0 = time.time()
        def prog(i, n, k=k, t0=t0):
            if i % 5 == 0 or i == n:
                el = time.time() - t0; reste = el / max(1, i) * (n - i)
                print(f"P {k + 1} {len(fs)} {i} {n} {reste:.0f}", flush=True)
        ok = rendre(sc, fm, sortie, prog)
        print(("FIN " if ok else "ECHEC ") + sortie, flush=True)
        if ok: fin.append(sortie)
    return fin


def main(a):
    if not a: print(AIDE); return 0
    c = a[0]
    if c == "generer":
        sc = None
        if "--scene" in a: sc = lire_json(a[a.index("--scene") + 1])
        elif "--modele" in a:
            sc = scene_depuis_modele(a[a.index("--modele") + 1])
        if not sc: print("ECHEC scène introuvable"); return 1
        return 0 if generer(sc) else 1
    if c == "apercu": sc = lire_json(a[1]); return 0 if apercu(sc, a[2], float(a[3]), a[4]) else 1
    if c == "modeles":
        for n in modeles.ORDRE: print(f"{n}\t{modeles.MODELES[n]['emoji']}  {modeles.MODELES[n]['nom']}\t{modeles.MODELES[n]['description']}")
        return 0
    if c == "etat": print(etat(a[1])); return 0
    if c == "cycle": print(_cycle(a[1])); return 0
    if c == "textes":
        ecrire_textes(a[1], a[2] if len(a) > 2 else None); print("ok"); return 0
    if c == "test":
        tmp = tempfile.mkdtemp(prefix="intros-test-"); print("dossier", tmp)
        for n in modeles.ORDRE:
            sc = scene_depuis_modele(n, False)
            for fm in ("pc", "mobile"):
                t0 = time.time(); p = os.path.join(tmp, f"{n}-{fm}.png"); apercu(sc, fm, min(sc["duree"] - 1, 8.5), p); print(n, fm, f"{time.time() - t0:.2f}s")
        return 0
    print(AIDE); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
