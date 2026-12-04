#!/usr/bin/env python3
"""🎤 Paroles : cherche les paroles du titre en cours sur LRCLIB (gratuit, sans compte), les garde en cache.
   Utilisé par Lecteur.py (onglet « Paroles »). Test : python3 Paroles.py "Artiste" "Titre" [Album] [durée en s]
   Cache : ~/.cache/paroles/ (une réponse « introuvable » est gardée 3 jours pour ne pas redemander)."""
import os, re, sys, json, time, hashlib, urllib.parse, urllib.request

CACHE = os.path.expanduser("~/.cache/paroles")
UA = "sica-dots Lecteur (https://github.com/sica-sys/sica-dots)"
API = "https://lrclib.net/api"


def _get(url, timeout=6):
    r = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(r, timeout=timeout) as f: return json.loads(f.read().decode("utf-8"))


def nettoyer(t):
    """enlève (feat. …), [Official Video], - Remastered… pour mieux retrouver le titre"""
    t = re.sub(r"[\(\[][^\)\]]*[\)\]]", " ", t or "")
    t = re.sub(r"\s[-–]\s(remaster|remastered|live|version|radio edit|bonus).*$", " ", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


def parser_synchro(txt):
    """'[01:23.45] texte' → [(83.45, 'texte'), …] trié"""
    r = []
    for l in (txt or "").splitlines():
        m = re.match(r"\s*((?:\[\d+:\d+(?:[.:]\d+)?\]\s*)+)(.*)$", l)
        if not m: continue
        for h in re.findall(r"\[(\d+):(\d+)(?:[.:](\d+))?\]", m.group(1)):
            frac = float("0." + h[2]) if h[2] else 0.0
            r.append((int(h[0]) * 60 + int(h[1]) + frac, m.group(2).strip()))
    return sorted(r, key=lambda x: x[0])


def _norm(s): return re.sub(r"[^\w]+", " ", s.lower()).strip()


def refrain(lignes):
    """lignes : liste de textes. → (indice de la 1re ligne du refrain ou None, ensemble des indices des lignes répétées)"""
    compte = {}
    for i, l in enumerate(lignes):
        n = _norm(l)
        if len(n) >= 10: compte.setdefault(n, []).append(i)
    rep = {n: ix for n, ix in compte.items() if len(ix) >= 2}
    if not rep: return None, set()
    meilleur = max(rep.values(), key=lambda ix: (len(ix), -ix[0]))
    # le refrain commence à la 1re ligne répétée qui précède (sans trou) la ligne la plus répétée
    deb = meilleur[0]
    while deb > 0 and _norm(lignes[deb - 1]) in rep: deb -= 1
    return deb, {i for ix in rep.values() for i in ix}


def _cle(artiste, titre, album, duree):
    return hashlib.md5(f"{artiste}|{titre}|{album}|{int(duree or 0) // 5}".lower().encode()).hexdigest()


def chercher(artiste, titre, album="", duree=0):
    """→ dict(synchro=[(t, texte)…], texte='…', instrumental=bool, source='LRCLIB') ou None si introuvable"""
    artiste, titre, album = (artiste or "").strip(), (titre or "").strip(), (album or "").strip()
    if not titre: return None
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, _cle(artiste, titre, album, duree) + ".json")
    try:
        d = json.load(open(f, encoding="utf-8"))
        if d.get("trouve"): return {"synchro": [tuple(x) for x in d["synchro"]], "texte": d["texte"], "instrumental": d.get("instrumental", False), "source": "LRCLIB · cache"}
        if time.time() - d.get("quand", 0) < 3 * 86400: return None
    except Exception: pass
    res = None
    try:
        q = {"track_name": titre, "artist_name": artiste}
        if album: q["album_name"] = album
        if duree: q["duration"] = int(duree)
        try: res = _get(API + "/get?" + urllib.parse.urlencode(q))
        except Exception: res = None
        if not res or not (res.get("syncedLyrics") or res.get("plainLyrics") or res.get("instrumental")):
            q2 = {"track_name": nettoyer(titre)}
            if artiste: q2["artist_name"] = nettoyer(artiste)
            lst = _get(API + "/search?" + urllib.parse.urlencode(q2))
            lst = [x for x in lst if x.get("syncedLyrics") or x.get("plainLyrics")]
            if duree: lst.sort(key=lambda x: abs((x.get("duration") or 0) - duree))
            res = lst[0] if lst else None
            if res and duree and abs((res.get("duration") or 0) - duree) > 12: res = None   # ce n'est sans doute pas le même morceau
    except Exception:
        return None                                                                     # réseau coupé : on ne garde rien en cache
    if not res or not (res.get("syncedLyrics") or res.get("plainLyrics") or res.get("instrumental")):
        try: json.dump({"trouve": False, "quand": time.time()}, open(f, "w", encoding="utf-8"))
        except Exception: pass
        return None
    sync = parser_synchro(res.get("syncedLyrics") or "")
    texte = res.get("plainLyrics") or "\n".join(t for _, t in sync)
    out = {"synchro": sync, "texte": texte, "instrumental": bool(res.get("instrumental"))}
    try: json.dump(dict(out, trouve=True), open(f, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception: pass
    return dict(out, source="LRCLIB")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2: print(__doc__); sys.exit(0)
    r = chercher(a[0], a[1], a[2] if len(a) > 2 else "", float(a[3]) if len(a) > 3 else 0)
    if not r: print("introuvable"); sys.exit(1)
    print("synchronisées" if r["synchro"] else "texte seul", "·", len(r["synchro"]) or len(r["texte"].splitlines()), "lignes · source", r["source"])
