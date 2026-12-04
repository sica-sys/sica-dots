#!/usr/bin/env python3
"""✂️ Moteur du détourage au clic (lancé par DetourerClic.py avec le python du .venv de l'éditeur Fastfetch, là où est rembg).
   Il lit une demande JSON par ligne sur l'entrée et répond une ligne JSON. Il garde l'image analysée en mémoire :
   1re analyse ≈ 7 s (modèle SAM léger, ~/.rembg/models/sam), puis chaque clic ≈ 0,3 s.
     {"cmd": "ouvrir", "image": CHEMIN}
     {"cmd": "calculer", "methode": "sam"|"auto", "modele": "bria-rmbg", "points": [[x, y, 1|0]…], "cadre": [x1, y1, x2, y2] | null,
      "adouci": px, "marge": px}                         → {"ok": "apercu", "png": aperçu, "s": secondes}
     {"cmd": "enregistrer", "dest": CHEMIN, "fond": "#rrggbb" | null}
   Les images d'origine ne sont jamais modifiées."""
import sys, os, json, time, hashlib, tempfile, warnings
warnings.filterwarnings("ignore")
from PIL import Image, ImageFilter
from rembg import new_session, remove


class EncodeurMemoire:
    """l'analyse de l'image (l'étape lente) n'est refaite que si l'image change"""
    def __init__(self, vrai): self.vrai, self.cle, self.res = vrai, None, None
    def get_inputs(self): return self.vrai.get_inputs()
    def run(self, sortie, entrees):
        a = next(iter(entrees.values())); k = hashlib.md5(a.tobytes()).hexdigest()
        if k != self.cle: self.cle, self.res = k, self.vrai.run(sortie, entrees)
        return self.res


SESSIONS = {}
def session(nom):
    if nom not in SESSIONS:
        if nom == "sam":
            s = new_session("sam", sam_model="sam_vit_b_01ec64", sam_quant=True); s.encoder = EncodeurMemoire(s.encoder)
        else: s = new_session(nom)
        SESSIONS[nom] = s
    return SESSIONS[nom]


def repondre(**d): print(json.dumps(d, ensure_ascii=False), flush=True)


ETAT = {"img": None, "res": None}
APERCU = os.path.join(tempfile.gettempdir(), f"detourer-apercu-{os.getuid()}.png")


def finition(res, adouci, marge):
    a = res.getchannel("A")
    if marge > 0: a = a.filter(ImageFilter.MaxFilter(int(marge) * 2 + 1))
    if adouci > 0: a = a.filter(ImageFilter.GaussianBlur(adouci))
    res.putalpha(a); return res


def traiter(d):
    c = d.get("cmd")
    if c == "ouvrir":
        ETAT["img"] = Image.open(d["image"]).convert("RGB"); ETAT["res"] = None
        repondre(ok="ouvert", w=ETAT["img"].width, h=ETAT["img"].height)
    elif c == "calculer":
        img = ETAT["img"]; t = time.time()
        if d.get("methode") == "sam":
            prompt = [{"type": "point", "data": [int(x), int(y)], "label": int(l)} for x, y, l in d.get("points", [])]
            if d.get("cadre"): prompt.append({"type": "rectangle", "data": [int(v) for v in d["cadre"]], "label": 0})
            if not prompt: repondre(ok="vide"); return
            res = remove(img, session=session("sam"), sam_prompt=prompt)
        else:
            res = remove(img, session=session(d.get("modele") or "bria-rmbg"))
        res = finition(res.convert("RGBA"), float(d.get("adouci", 0)), float(d.get("marge", 0)))
        ETAT["res"] = res
        ap = res.copy(); ap.thumbnail((1000, 1000)); ap.save(APERCU)
        repondre(ok="apercu", png=APERCU, s=round(time.time() - t, 1))
    elif c == "enregistrer":
        res = ETAT["res"]
        if res is None: repondre(erreur="rien à enregistrer"); return
        if d.get("fond"):
            f = Image.new("RGBA", res.size, d["fond"]); f.alpha_composite(res); res = f.convert("RGB")
        os.makedirs(os.path.dirname(d["dest"]), exist_ok=True); res.save(d["dest"]); repondre(ok="enregistre", dest=d["dest"])


repondre(ok="pret")
for ligne in sys.stdin:
    if not ligne.strip(): continue
    try: traiter(json.loads(ligne))
    except Exception as e: repondre(erreur=f"{type(e).__name__}: {e}")
