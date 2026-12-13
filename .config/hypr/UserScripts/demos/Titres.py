#!/usr/bin/env python3
"""🎬 Titres des démos : tes textes et styles à la place de ceux écrits dans les clips (réglés dans le Studio SICA → onglet « Titres des démos »).
Fichier : ~/.config/intros-sica/titres-demos.json (hors de ~/.config/hypr : pas de rechargement de Hyprland à chaque changement)
  {"defaut": {style}, "avant": "compte" | "rien" | "/chemin/intro.mp4",
   "titres": {"CLIP.sh|Titre d'origine": {"titre": "…", "sous": "…", "style": {…}}},
   "ajouts": {"CLIP.sh": [{"titre": "…", "sous": "…", "style": {…}}]}}
Style : {"fx": fondu|glisse|machine|neon|glitch, "couleur": cava|sica|vert|#rrggbb, "position": haut|centre|bas, "duree": secondes ou absent (= celle du clip)}
Un champ vide = le texte d'origine du clip. Les titres écrits avec une variable ($…) gardent leur texte automatique (le style par défaut s'applique)."""
import os, re, json, math, random

D = os.path.dirname(os.path.abspath(__file__)); CLIPS = os.path.join(D, "clips")
FICHIER = os.path.expanduser("~/.config/intros-sica/titres-demos.json")
FX = {"glisse": "Glissé", "fondu": "Fondu", "machine": "Machine à écrire", "neon": "Néon", "glitch": "Glitch"}
COULEURS = {"cava": "Cava", "sica": "Violet SICA", "vert": "Vert terminal"}
HEX = {"sica": "#c678dd", "vert": "#78e6a0"}
POSITIONS = {"haut": "Haut", "centre": "Centre", "bas": "Bas"}
DEFAUT = {"fx": "glisse", "couleur": "cava", "position": "centre"}
RE_TITRE = re.compile(r'(?<![\w-])titre\s+"([^"]*)"(?:\s+"([^"]*)")?(?:\s+([0-9.]+))?')


def charger():
    try: c = json.load(open(FICHIER, encoding="utf-8"))
    except Exception: c = {}
    c.setdefault("defaut", dict(DEFAUT)); c.setdefault("avant", "compte"); c.setdefault("titres", {}); c.setdefault("ajouts", {})
    return c


def sauver(c):
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    tmp = FICHIER + ".tmp"; json.dump(c, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, FICHIER)


def style(c, perso=None):
    s = dict(DEFAUT); s.update({k: v for k, v in c.get("defaut", {}).items() if v not in (None, "")})
    if perso: s.update({k: v for k, v in perso.items() if v not in (None, "")})
    return s


def resoudre(clip, titre, sous, duree):
    """→ (titre, sous, durée, style) à afficher pour ce titre de ce clip."""
    c = charger(); p = c["titres"].get(f"{clip}|{titre}", {})
    s = style(c, p.get("style"))
    return (p.get("titre") or titre), (p.get("sous") or sous), float(s.get("duree") or duree), s


def clips():
    """[(groupe, fichier, nom, [(titre, sous, duree, modifiable)])] lus dans les fichiers des clips."""
    out = []
    for f in sorted(os.listdir(CLIPS)):
        if not f.endswith(".sh"): continue
        txt = open(os.path.join(CLIPS, f), encoding="utf-8").read()
        nom = (re.search(r"^# nom: (.+)$", txt, re.M) or [None, f])[1]
        grp = (re.search(r"^# groupe: (.+)$", txt, re.M) or [None, "Autres"])[1]
        T, vus = [], set()
        for l in txt.splitlines():
            if l.lstrip().startswith("#"): continue
            for m in RE_TITRE.finditer(l):
                t = m.group(1)
                if t in vus: continue
                vus.add(t); T.append((t, m.group(2) or "", float(m.group(3) or 2.5), "$" not in t))
        out.append((grp, f, nom, T))
    return out


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def couleurs(s, cava):
    """→ liste de couleurs (r,g,b) du grand titre : la palette Cava, ou une seule couleur."""
    k = s.get("couleur", "cava")
    if k == "cava": return cava or [rgb("#c678dd")]
    return [rgb(HEX.get(k, k if str(k).startswith("#") else "#c678dd"))]


def dessiner(cr, w, h, t, duree, titre, sous, s, cava, echelle=1.0, graine=7):
    """Dessine le titre à l'instant t (s) sur une surface w×h. Même dessin pour la démo et l'aperçu du Studio."""
    import cairo
    fx = s.get("fx", "glisse"); fondu = .35
    a = min(1, t / fondu, max(0, (duree - t) / fondu)); a = a * a * (3 - 2 * a)
    dy = (1 - a) * 18 * echelle if fx == "glisse" else 0
    cy = {"haut": h * .22, "centre": h / 2, "bas": h * .78}.get(s.get("position", "centre"), h / 2)
    taille = (76 if len(titre) < 24 else 56) * echelle; st = 28 * echelle
    CS = couleurs(s, cava)
    # machine à écrire : le titre puis le sous-titre apparaissent lettre par lettre
    if fx == "machine":
        n = max(1, len(titre) + len(sous)); k = int(min(1, t / max(.4, duree * .45)) * n + .5)
        titre_v, sous_v = titre[:k], sous[:max(0, k - len(titre))]; alpha = min(1, max(0, (duree - t) / fondu))
    else:
        titre_v, sous_v, alpha = titre, sous, a
    if fx == "glitch":
        alpha = 1 if .05 < t < duree - .05 else 0
    bh = (190 if sous else 140) * echelle
    cr.set_source_rgba(.07, .06, .1, .55 * alpha); cr.rectangle(0, cy - bh / 2 + dy, w, bh); cr.fill()
    yt = cy + (0 if sous else 26 * echelle) + dy; ys = cy + 62 * echelle + dy

    def ecrire(txt, complet, tl, poids, y, grad, dx=0, couleur=None, al=1.0):
        if not txt: return
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, poids); cr.set_font_size(tl)
        e = cr.text_extents(complet); x = (w - e.width) / 2 - e.x_bearing + dx   # centré sur le texte COMPLET : la machine à écrire ne fait pas bouger le début
        if couleur:
            cr.set_source_rgba(*couleur, al)
        elif grad and len(CS) > 1:
            g = cairo.LinearGradient(x, 0, x + e.width, 0)
            for i, c in enumerate(CS): g.add_color_stop_rgba(i / (len(CS) - 1), *c, al)
            cr.set_source(g)
        else:
            cr.set_source_rgba(*(CS[0] if grad else (.95, .94, 1.0)), al)
        cr.move_to(x, y); cr.show_text(txt)

    def tout(dx=0, couleur=None, al=1.0, ombre=False):
        if ombre:
            ecrire(titre_v, titre, taille, cairo.FONT_WEIGHT_BOLD, yt + 3 * echelle, False, dx + 3 * echelle, (0, 0, 0), .55 * al)
            ecrire(sous_v, sous, st, cairo.FONT_WEIGHT_NORMAL, ys + 3 * echelle, False, dx + 3 * echelle, (0, 0, 0), .55 * al); return
        ecrire(titre_v, titre, taille, cairo.FONT_WEIGHT_BOLD, yt, True, dx, couleur, al)
        ecrire(sous_v, sous, st, cairo.FONT_WEIGHT_NORMAL, ys, False, dx, None if couleur is None else couleur, al)

    if alpha <= 0: return
    tout(ombre=True, al=alpha)
    if fx == "neon":                                   # halo : le texte repeint en couches de plus en plus larges, + un grésillement au début
        gres = 1.0 if t > .6 else (0.35 if int(t * 22) % 3 == 0 else 1.0)
        cr.save(); cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(taille)
        e = cr.text_extents(titre); x = (w - e.width) / 2 - e.x_bearing
        cr.move_to(x, yt); cr.text_path(titre_v)
        for lw, al in ((22, .06), (14, .09), (8, .13), (4, .2)):
            cr.set_line_width(lw * echelle); cr.set_source_rgba(*CS[0], al * alpha * gres); cr.stroke_preserve()
        cr.new_path(); cr.restore(); alpha *= gres
    if fx == "glitch" and (t < .45 or t > duree - .4):  # décalage rouge / cyan + bandes
        rnd = random.Random(int(t * 30) + graine); d = rnd.uniform(-9, 9) * echelle
        tout(dx=d, couleur=(1, .2, .35), al=.7); tout(dx=-d, couleur=(.2, .95, 1), al=.7)
        for _ in range(3):
            yb = cy + rnd.uniform(-bh / 2, bh / 2); cr.set_source_rgba(1, 1, 1, .08); cr.rectangle(0, yb, w, rnd.uniform(2, 7) * echelle); cr.fill()
    tout(al=alpha)
    if fx == "machine" and int(t * 2.5) % 2 == 0 and len(titre_v) + len(sous_v) < len(titre) + len(sous):   # curseur qui clignote
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(taille)
        e = cr.text_extents(titre); x = (w - e.width) / 2 - e.x_bearing + cr.text_extents(titre_v).x_advance
        if len(titre_v) < len(titre): cr.set_source_rgba(*CS[0], alpha); cr.rectangle(x + 4 * echelle, yt - taille * .75, 6 * echelle, taille * .85); cr.fill()
