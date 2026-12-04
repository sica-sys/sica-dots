#!/usr/bin/env python3
"""🎨 Mettre un fond : pose un fond derrière une image détourée (PNG transparent), avec le bon cadrage.
    Fond.py [--ffmpeg-progress FICHIER] [--fond NOM|#RRGGBB|CHEMIN_IMAGE] [--cadrage portrait|carre|garder] [--lumiere] DOSSIER_SORTIE IMAGE [IMAGE…]
  fonds : gris · beige · bleu · anthracite · blanc · vert-gris (dégradés doux) · transparent (juste le cadrage) · une couleur #RRGGBB · une image
  cadrage : portrait (4:5, 1200 × 1500) · carre (1200 × 1200) · garder (taille d'origine)
  --lumiere : retouche légère (contraste, un peu de balance des blancs) — sans toucher au visage
Sortie (champs séparés par une tabulation, comme Detourer.py) : TOTAL n · DEBUT i nom · OK i secondes fichier · ERR i message · FIN ok ko
Les images d'origine ne sont jamais modifiées ; résultats « nom-fond-<fond>.jpg » (PNG si fond transparent), jamais d'écrasement."""
import os, sys, time, threading
from PIL import Image, ImageOps, ImageFilter, ImageStat

UNITE = 2.0        # secondes « estimées » par image (sert uniquement à la barre de progression)
FONDS = {          # nom : (couleur du haut, couleur du bas)
    "gris": ("#e2e2e2", "#acacac"), "beige": ("#f6ecde", "#cebea8"), "bleu": ("#4e6e96", "#264a76"),
    "anthracite": ("#5a5450", "#302c2a"), "blanc": ("#fcfcfc", "#dedede"), "vert-gris": ("#92aab0", "#5c6e78"),
}
CADRAGES = {"portrait": (1200, 1500), "carre": (1200, 1200)}


def dire(*champs): print("\t".join(str(c) for c in champs), flush=True)


def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def degrade(taille, haut, bas):
    w, h = taille
    col = Image.linear_gradient("L").resize((1, h), Image.BILINEAR)          # 0 (haut) → 255 (bas)
    r = [Image.eval(col, lambda v, a=a, b=b: int(a + (b - a) * v / 255)) for a, b in zip(rgb(haut), rgb(bas))]
    return Image.merge("RGB", [c.resize((w, h)) for c in r])


def fond_pour(spec, taille):
    """→ image RGB de la taille voulue (None = transparent)"""
    s = (spec or "gris").strip()
    if s == "transparent": return None
    if s in FONDS: return degrade(taille, *FONDS[s])
    if s.startswith("#") and len(s) in (4, 7):
        if len(s) == 4: s = "#" + "".join(c * 2 for c in s[1:])
        c = rgb(s); sombre = tuple(int(x * 0.92) for x in c)                    # un peu plus sombre vers le bas, comme les autres fonds
        return degrade(taille, "#%02x%02x%02x" % c, "#%02x%02x%02x" % sombre)
    if os.path.isfile(os.path.expanduser(s)):
        return ImageOps.fit(Image.open(os.path.expanduser(s)).convert("RGB"), taille, Image.LANCZOS)
    raise ValueError("fond inconnu : " + s)


def boite_sujet(img):
    a = img.getchannel("A").point(lambda v: 255 if v > 24 else 0)
    return a.getbbox() or (0, 0) + img.size


def rectangle(img, mode):
    """zone à garder (x0, y0, x1, y1), toujours à l'intérieur de l'image, sujet centré avec un peu d'air"""
    W, H = img.size
    if mode == "garder": return (0, 0, W, H), (W, H)
    ratio = CADRAGES[mode][0] / CADRAGES[mode][1]
    x0, y0, x1, y1 = boite_sujet(img); bw = x1 - x0
    cw = bw * (1.22 if mode == "portrait" else 1.30); ch = cw / ratio
    if cw > W: cw = W; ch = cw / ratio
    if ch > H: ch = H; cw = ch * ratio
    cx = (x0 + x1) / 2; top = y0 - ch * (0.10 if mode == "portrait" else 0.09)
    left = min(max(cx - cw / 2, 0), W - cw); top = min(max(top, 0), H - ch)
    return (int(left), int(top), int(left + cw), int(top + ch)), CADRAGES[mode]


def retoucher(img):
    """retouche légère du sujet (RGB seulement) : contraste doux + un peu de balance des blancs, mélangés à 55 %"""
    rgb_ = img.convert("RGB"); a = img.getchannel("A")
    base = ImageOps.autocontrast(rgb_, cutoff=0.4)
    moy = ImageStat.Stat(rgb_).mean
    g = sum(moy) / 3; k = [min(1.12, max(0.9, g / m)) if m > 1 else 1 for m in moy]
    base = Image.merge("RGB", [c.point(lambda v, f=f: min(255, int(v * f))) for c, f in zip(base.split(), k)])
    out = Image.blend(rgb_, base, 0.55); out.putalpha(a); return out


def traiter(src, dest_dir, fond, cadrage, lumiere):
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGBA")
    if img.getchannel("A").getextrema()[0] == 255: raise ValueError("cette image n'est pas détourée (pas de transparence) : détoure-la d'abord")
    if lumiere: img = retoucher(img)
    zone, taille = rectangle(img, cadrage)
    img = img.crop(zone).resize(taille, Image.LANCZOS)
    img.putalpha(img.getchannel("A").filter(ImageFilter.GaussianBlur(0.6)))      # bord un peu adouci : pas d'effet « découpé aux ciseaux »
    fd = fond_pour(fond, taille)
    base = os.path.splitext(os.path.basename(src))[0]
    for suf in ("-detoure",):
        if base.endswith(suf): base = base[: -len(suf)]
    nom_fond = "transparent" if fd is None else (fond if fond in FONDS else ("image" if os.path.isfile(os.path.expanduser(fond)) else "couleur"))
    ext = "png" if fd is None else "jpg"
    dest = os.path.join(dest_dir, "%s-fond-%s.%s" % (base, nom_fond, ext)); n = 2
    while os.path.exists(dest): dest = os.path.join(dest_dir, "%s-fond-%s-%d.%s" % (base, nom_fond, n, ext)); n += 1
    if fd is None: img.save(dest)
    else:
        fd = fd.convert("RGBA"); fd.alpha_composite(img); fd.convert("RGB").save(dest, quality=95, subsampling=0)
    return dest


def suivi(chemin, etat, total):
    while not etat["fin"]:
        t = (etat["faites"] + 0.5) * UNITE
        try:
            tmp = chemin + ".tmp"
            with open(tmp, "w") as f: f.write("out_time_us=%d\nspeed=1.0x\nprogress=continue\n" % int(t * 1e6))
            os.replace(tmp, chemin)
        except OSError: pass
        time.sleep(0.4)
    try:
        with open(chemin, "w") as f: f.write("out_time_us=%d\nspeed=1.0x\nprogress=end\n" % int(total * UNITE * 1e6))
    except OSError: pass


def main(argv):
    a = argv[1:]; prog = None; fond = "gris"; cadrage = "portrait"; lumiere = False
    while a and a[0].startswith("--"):
        o = a.pop(0)
        if o == "--ffmpeg-progress": prog = a.pop(0)
        elif o == "--fond": fond = a.pop(0)
        elif o == "--cadrage": cadrage = a.pop(0)
        elif o == "--lumiere": lumiere = True
        else: print(__doc__); return 2
    if len(a) < 2 or cadrage not in ("portrait", "carre", "garder"): print(__doc__); return 2
    sortie, fichiers = a[0], a[1:]; os.makedirs(sortie, exist_ok=True)
    etat = {"fin": False, "faites": 0}
    if prog: threading.Thread(target=suivi, args=(prog, etat, len(fichiers)), daemon=True).start()
    dire("TOTAL", len(fichiers)); ok = ko = 0
    for i, f in enumerate(fichiers, 1):
        t = time.time(); dire("DEBUT", i, os.path.basename(f))
        try: dest = traiter(f, sortie, fond, cadrage, lumiere); dire("OK", i, int(time.time() - t), dest); ok += 1
        except Exception as e: dire("ERR", i, str(e)[:160]); ko += 1
        etat["faites"] += 1
    etat["fin"] = True; time.sleep(0.5); dire("FIN", ok, ko)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
