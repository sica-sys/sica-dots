#!/usr/bin/env python3
"""📱 Appli « Sica » du Galaxy S22 : aller-retour PC ⇄ téléphone par adb (sans fil), sans internet.
   AppSica.py envoyer   → 1) récupère le journal du téléphone (réponses de révision, cartes ajoutées, épingles ✓ ✕ +)
                          2) l'applique sur le PC (comme si tu l'avais fait ici) 3) renvoie objectif.json, revisions.json, epingles.json
   AppSica.py json      → affiche ce qui serait envoyé (rien n'est envoyé)
Tes cartes Anki restent en lecture seule : seules tes réponses et tes cartes ajoutées sont enregistrées, comme sur le PC.
Si la fenêtre Révisions est ouverte sur le PC, le journal attend qu'elle soit fermée (sinon elle écraserait les réponses du téléphone).
Le fichier arrive dans Android/data/fr.sica.app/files/objectif.json (dossier de l'appli). Rien ne passe par internet.
Lancé toutes les 10 min par le minuteur ~/.config/systemd/user/appsica.timer."""
import os, sys, json, time, subprocess, tempfile, importlib.util, datetime as dt

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
PAQUET = "fr.sica.app"
DOSSIER = f"/sdcard/Android/data/{PAQUET}/files"
CIBLE = f"{DOSSIER}/objectif.json"
APPLIQUES = os.path.expanduser("~/.cache/appsica/appliques.json")     # identifiants des actions déjà appliquées (pas de doublon)
J3 = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]


def module(nom, f):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(ICI, f)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def donnees():
    O = module("objectif_app", "Objectif.py"); c = O.calcul(ecrire=False)
    if c["atteint"]: ph = f"🎉 Objectif atteint : {c['fait']} exercices. Bravo !"
    elif c["fait"] == 0: ph = f"Il t'en reste {c['reste']} : une session de révisions suffit pour démarrer."
    elif c["reste"] <= 5: ph = f"Plus que {c['reste']} : tu y es presque !"
    else: ph = f"{c['fait']} de faits, il en reste {c['reste']}. Continue comme ça."
    jours = []
    for k in range(6, -1, -1):
        j = c["today"] - k; ok = c["comptes"].get(j, 0) >= c["cible"]
        jours.append({"j": J3[dt.date.fromordinal(j).weekday()], "etat": "ok" if ok else "ici" if k == 0 else "rate" if O.jour_rate(c["comptes"], c["cible"], j, c["today"]) else "vide"})
    sem = [{"txt": f"S{s['num']} · {s['atteints']}/7" + (" 🏆" if s["atteints"] == 7 else ""), "top": s["atteints"] == 7, "ici": s["en_cours"]}
           for s in O.semaines(c["comptes"], c["cible"], c["today"], 4)]
    pri = []
    try:
        Jn = module("journee_app", "Journee.py")
        for _, ic, titre, tag, detail, _, _ in Jn.actions_prioritaires(c, Jn.lire_prio())[:3]: pri.append({"ic": ic, "titre": titre, "detail": " · ".join(x for x in (tag, detail) if x)})
    except Exception: pass
    return {"fait": c["fait"], "cible": c["cible"], "cibles": list(O.CIBLES), "serie": c["serie"], "phrase": ph, "maj": dt.datetime.now().strftime("%H:%M"),
            "jours": jours, "semaines": sem, "priorites": pri}


def revisions():
    R = module("revisions_app", "Revisions.py"); e = R.Etat()
    revoir, nv = e.file(None); s = e.stats()
    paquets = []
    for p in sorted({c["paquet"] for c in e.cartes()}):
        r, n = e.file(p); paquets.append({"id": p, "nom": R.nom_paquet(p), "revoir": len(r), "nouvelles": len(n)})
    cartes = []
    for c in revoir + nv:
        lab = R.proposer(e.etat_carte(c["id"]) or R.nouvel_etat())
        cartes.append({"id": c["id"], "paquet": c["paquet"], "chap": c.get("chap", ""), "q": c["q"], "a": c["a"], "revoir": c in revoir,
                       "lab": [lab[g] for g in (1, 2, 3, 4)]})
    tot = sum(x["total"] for x in s["paquets"].values()); vues = tot - sum(x["nouvelles"] for x in s["paquets"].values())
    focus = None
    if R.focus_etape():
        try: f = module("devops_app", "ParcoursDevops.py").focus(); focus = {"etape": f["etape"], "titre": f["titre"], "paquet": f["paquet"]}
        except Exception: pass
    return {"paquets": paquets, "cartes": cartes, "serie": s["serie"], "vues": vues, "total": tot, "limite": e.limite(), "choix": list(R.NOUVELLES_CHOIX),
            "focus": focus}


def epingles():
    E = module("epingle_app", "Epingle.py"); out = []
    for x in E.charger():
        titre, detail, prio = E.decoder(x["texte"]); out.append({"id": x["id"], "titre": titre, "detail": detail, "prio": prio or "", "texte": x["texte"]})
    return out


def defi():
    D = module("defi_app", "Defi.py"); today = dt.date.today(); d = D.charger(today=today); cle = D.cle_mois(today)
    an = d.get("annees", {}).get(str(today.year), {"vision": "", "mot": "", "objectifs": []})
    pa = D.progression_annee(today.year, today); pr = D.periode(d, today); ch = d["chapitres"].get(cle, {})
    auto = D.devops_auto()
    obs_an = list(an.get("objectifs", []))
    if auto: obs_an.append({"t": f"Parcours DevOps · étape {auto['etape']} en cours", "icone": "🗺️", "type": "chiffre", "fait": auto["valides"], "cible": auto["total"], "auto": True})
    obs_mois = [{"t": o["t"], "fait": o["fait"], "echeance": o["echeance"]} for o in d["objectifs"].get(cle, [])]
    if auto: obs_mois += [{"t": "🗺️ " + tt, "fait": ff, "echeance": "", "auto": True} for tt, ff in auto["par_mois"].get(cle, [])]
    return {"an": today.year, "vision": an.get("vision", ""), "mot_an": an.get("mot", ""), "objectifs_an": obs_an,
            "annee": {"jour": pa["jour"], "total": pa["total"]}, "frise": D.frise(d, today.year, auto), "mois_ici": today.month,
            "theme": (auto or {}).get("mois", ""),
            "periode": {"debut": d["debut"], "fin": d["fin"], "jour": pr["jour"], "total": pr["total"], "etat": pr["etat"]},
            "mois": {"cle": cle, "nom": D.nom_mois(cle), "objectif": ch.get("objectif", ""), "mot": ch.get("mot", ""), "intentions": ch.get("intentions", ""),
                     "objectifs": obs_mois}}


def devops():
    try: return module("devops_app", "ParcoursDevops.py").aujourdhui()
    except Exception: return {}


def progres():
    P = module("progres_app", "Progres.py"); d = P.tout_calculer(ecrire=False); J = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]
    ateliers = [{"cle": "code", "nom": "🧑‍💻 Atelier de code", "pct": round(100 * (d["code"]["comprises"] + d["code"]["defis_faits"]) / max(1, d["code"]["recettes"] + d["code"]["defis"])),
                 "themes": [{"t": "Recettes comprises", "ok": d["code"]["comprises"], "tot": d["code"]["recettes"]}, {"t": "Défis réussis", "ok": d["code"]["defis_faits"], "tot": d["code"]["defis"]}]}]
    for cle, nom, _ in P.MODULES:
        q = d["quiz"][cle]; ateliers.append({"cle": cle, "nom": nom, "pct": round(100 * P.fraction_quiz(q["themes"])),
                                             "themes": [{"t": t, "ok": ok, "tot": P.OBJECTIF, "essais": tot, "taux": P.taux(ok, tot)} for t, ok, tot in q["themes"]]})
    r = d["rev"]
    return {"semaine": [{"j": J[dt.date.fromordinal(j).weekday()], "n": n} for j, n in d["act"]], "serie": d["serie"],
            "rev": {"vues": r["vues"], "total": r["total"], "mures": r["mures"], "dues": r["dues"], "reussite30": r["reussite30"], "reponses30": r["reponses30"]},
            "ateliers": ateliers}


NOTES = os.path.expanduser("~/Notes")
BOITE = os.path.join(NOTES, "Boite-de-reception.md")


def notes():
    """toutes les notes .md de ~/Notes (sauf la corbeille), épinglées d'abord puis les plus récentes"""
    try: ep = open(os.path.join(NOTES, ".epingles"), encoding="utf-8").read().split()
    except OSError: ep = []
    out = []
    for racine, dossiers, fichiers in os.walk(NOTES):
        dossiers[:] = [x for x in dossiers if not x.startswith(".")]
        for f in fichiers:
            if not f.endswith(".md"): continue
            ch = os.path.join(racine, f); rel = os.path.relpath(ch, NOTES)
            try: tx = open(ch, encoding="utf-8").read()
            except OSError: continue
            titre = next((l.strip().lstrip("#").strip() for l in tx.splitlines() if l.strip()), "") or "(sans titre)"
            out.append({"nom": rel, "titre": titre[:80], "texte": tx, "mtime": int(os.path.getmtime(ch)), "epinglee": rel in ep})
    out.sort(key=lambda n: (not n["epinglee"], -n["mtime"]))
    return out


def dans_boite(texte):
    """même chose que la note rapide de Notes.py : la plus récente en haut, avec sa date"""
    if not os.path.exists(BOITE): open(BOITE, "w", encoding="utf-8").write("# 📥 Boîte de réception\n")
    ancien = open(BOITE, encoding="utf-8").read(); tete, _, reste = ancien.partition("\n")
    with open(BOITE, "w", encoding="utf-8") as f:
        f.write(f"{tete}\n\n**{dt.datetime.now():%d/%m %H:%M}** 📱\n{texte.strip()}\n" + (("\n" + reste.lstrip("\n")) if reste.strip() else ""))


def note_modifiee(nom, texte, base):
    """écrit la note modifiée sur le téléphone ; si elle a aussi changé sur le PC depuis, la version du téléphone est gardée à côté"""
    ch = os.path.realpath(os.path.join(NOTES, nom))
    if not ch.startswith(os.path.realpath(NOTES) + os.sep) or not ch.endswith(".md"): return
    if os.path.exists(ch) and int(os.path.getmtime(ch)) > int(base or 0):
        ch = ch[:-3] + " (téléphone).md"
    with open(ch, "w", encoding="utf-8") as f: f.write(texte)


def revisions_ouvertes():
    return subprocess.run(["pgrep", "-f", r"^(/usr/bin/)?python3 \S*Revisions\.py"], capture_output=True).returncode == 0


def importer(dev):
    """journal du téléphone → PC. Renvoie le nombre d'actions appliquées, ou None si rien / reporté."""
    attendre_rev = revisions_ouvertes()      # fenêtre Révisions ouverte : ses réponses attendent, le reste (partages, notes, épingles) passe
    pret = subprocess.run(["adb", "-s", dev, "shell", f"[ -f {DOSSIER}/journal.json ] && mv {DOSSIER}/journal.json {DOSSIER}/journal-envoi.json; [ -f {DOSSIER}/journal-envoi.json ] && echo oui"],
                          capture_output=True, text=True, timeout=15).stdout.strip()
    if pret != "oui": return None
    with tempfile.TemporaryDirectory() as d:
        loc = os.path.join(d, "j.json")
        if subprocess.run(["adb", "-s", dev, "pull", f"{DOSSIER}/journal-envoi.json", loc], capture_output=True, timeout=20).returncode: return None
        try: lignes = [json.loads(l) for l in open(loc, encoding="utf-8") if l.strip()]
        except ValueError: lignes = []
    try: faits = set(json.load(open(APPLIQUES)))
    except (OSError, ValueError): faits = set()
    R = module("revisions_app", "Revisions.py"); e = R.Etat(); E = module("epingle_app", "Epingle.py"); n = 0; reportees = []
    for a in lignes:
        uid = a.get("uid")
        if not uid or uid in faits: continue
        t = a.get("t")
        if attendre_rev and (t in ("note", "carte") or (t == "reglage" and a.get("cle") == "nouvelles")):
            reportees.append(a); continue
        try:
            if t == "note" and a.get("g") in (1, 2, 3, 4):     # le jour de la RÉPONSE sur le téléphone (avant : le jour de la synchro → série cassée)
                jour = dt.date.fromtimestamp(a["ts"]).toordinal() if a.get("ts") else None
                e.noter(a["id"], int(a["g"]), bool(a.get("echec")), today=jour)
            elif t == "carte" and a.get("q") and a.get("a"): e.ajouter(a.get("paquet") or "perso", a["q"], a["a"])
            elif t in ("ep_fait", "ep_retire") and a.get("id"): E.retirer_id(a["id"])
            elif t == "ep_ajout" and a.get("texte"): E.ajouter(a["texte"])
            elif t == "note_modif" and a.get("nom") and "texte" in a: note_modifiee(a["nom"], a["texte"], a.get("base"))
            elif t == "note_nouvelle" and a.get("texte", "").strip():
                ch = os.path.join(NOTES, dt.datetime.fromtimestamp(a.get("ts", time.time())).strftime("%Y-%m-%d_%Hh%M%S") + ".md")
                if not os.path.exists(ch) or a.get("remplace"): open(ch, "w", encoding="utf-8").write(a["texte"])   # « remplace » = la même note nouvelle, retouchée
            elif t == "partage" and a.get("texte", "").strip(): dans_boite(a["texte"])
            elif t == "devops_fait":                     # ✓ Fait sur le téléphone = la tâche du jour du parcours DevOps est cochée
                PD = module("devops_app", "ParcoursDevops.py"); ed = PD.etat(); x, j = PD.tache_du_jour(ed, PD.donnees())
                if j is not None and int(a.get("jour", j + 1)) == j + 1: PD.basculer(ed, "jours", x["n"], j)
            elif t in ("defi_mois", "defi_an"):
                D = module("defi_app", "Defi.py"); dd = D.charger(); i = int(a.get("i", -1))
                if t == "defi_mois":
                    lst = dd["objectifs"].get(a.get("cle", ""), [])
                    if 0 <= i < len(lst): lst[i]["fait"] = bool(a.get("fait"))
                else:
                    an = D.annee(dd, int(a.get("an", dt.date.today().year)))["objectifs"]
                    if 0 <= i < len(an) and an[i]["type"] == "case": an[i]["fait"] = 1 if a.get("fait") else 0
                D.ecrire(dd)
            elif t == "reglage" and a.get("cle") == "nouvelles" and int(a.get("v", 0)) in R.NOUVELLES_CHOIX: e.d["reglages"]["nouvelles"] = int(a["v"])
            elif t == "reglage" and a.get("cle") == "cible":
                O = module("objectif_app", "Objectif.py")
                if int(a.get("v", 0)) in O.CIBLES: cfg = O.lire_reglages(); cfg["cible"] = int(a["v"]); O.ecrire_reglages(cfg)
            else: continue
            faits.add(uid); n += 1
        except Exception as ex:
            print("action ignorée :", t, ex)
    if not attendre_rev: e.sauver()
    if reportees:   # remises dans le journal du téléphone, pour le prochain passage
        txt = "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in reportees)
        subprocess.run(["adb", "-s", dev, "shell", f"cat >> {DOSSIER}/journal.json"], input=txt, text=True, capture_output=True, timeout=15)
    os.makedirs(os.path.dirname(APPLIQUES), exist_ok=True)
    json.dump(sorted(faits)[-3000:], open(APPLIQUES, "w"))
    subprocess.run(["adb", "-s", dev, "shell", f"rm -f {DOSSIER}/journal-envoi.json"], capture_output=True, timeout=15)
    if n: subprocess.run(["pkill", "-RTMIN+14", "-x", "waybar"])      # pastille 📌 à jour
    return n


def appareil():
    try:
        S = module("signal_app", "Signal.py"); return S.appareil()
    except Exception: return None


def pousser(dev, nom, contenu):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f: json.dump(contenu, f, ensure_ascii=False); tmp = f.name
    try:
        r = subprocess.run(["adb", "-s", dev, "push", tmp, f"{DOSSIER}/{nom}.tmp"], capture_output=True, text=True, timeout=30)
        if r.returncode: raise RuntimeError(r.stderr.strip()[:200])
        subprocess.run(["adb", "-s", dev, "shell", f"mv {DOSSIER}/{nom}.tmp {DOSSIER}/{nom}"], capture_output=True, timeout=15)   # jamais un fichier à moitié écrit
    finally: os.remove(tmp)


def envoyer():
    dev = appareil()
    if not dev: print("téléphone introuvable (adb) : branche-le une fois ou clic droit sur 📶 → Connecter"); return 1
    subprocess.run(["adb", "-s", dev, "shell", f"mkdir -p {DOSSIER}"], capture_output=True, timeout=15)
    n = importer(dev)
    if n: print(f"journal du téléphone : {n} action(s) appliquée(s)")
    if revisions_ouvertes(): print("réponses de révision en attente : la fenêtre Révisions est ouverte sur le PC")
    try:
        d = donnees(); pousser(dev, "objectif.json", d); pousser(dev, "revisions.json", revisions()); pousser(dev, "devops.json", devops()); pousser(dev, "epingles.json", epingles()); pousser(dev, "notes.json", notes()); pousser(dev, "defi.json", defi()); pousser(dev, "progres.json", progres())
    except Exception as ex: print("envoi raté :", ex); return 1
    subprocess.run(["adb", "-s", dev, "shell", "am", "broadcast", "-a", "fr.sica.app.MAJ", "-n", f"{PAQUET}/.ObjectifWidget"], capture_output=True, timeout=15)
    print(f"envoyé : {d['fait']}/{d['cible']} · série {d['serie']} · {d['maj']}"); return 0


DERNIER = os.path.expanduser("~/.cache/appsica/dernier-envoi")


def agenda_vers_telephone(dev):
    """📅 agenda partagé : le téléphone (DAVx⁵ → http://localhost:5232) atteint Radicale du PC par le lien adb (adb reverse).
    Refait à chaque reconnexion ; rien n'est ouvert sur le réseau."""
    try:
        deja = "tcp:5232" in subprocess.run(["adb", "-s", dev, "reverse", "--list"], capture_output=True, text=True, timeout=10).stdout
        if not deja: subprocess.run(["adb", "-s", dev, "reverse", "tcp:5232", "tcp:5232"], capture_output=True, timeout=10)
    except Exception:
        pass


def verifier():
    """lancé chaque minute : synchro tout de suite si le téléphone a quelque chose à donner (partage, réponse…), sinon toutes les 10 min"""
    dev = appareil()
    if not dev: return 0
    agenda_vers_telephone(dev)
    attend = subprocess.run(["adb", "-s", dev, "shell", f"[ -s {DOSSIER}/journal.json ] && echo oui"], capture_output=True, text=True, timeout=10).stdout.strip() == "oui"
    try: age = time.time() - os.path.getmtime(DERNIER)
    except OSError: age = 1e9
    if not attend and age < 600: return 0
    r = envoyer()
    if r == 0: os.makedirs(os.path.dirname(DERNIER), exist_ok=True); open(DERNIER, "w").close()
    return r


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "envoyer"
    if a == "json": print(json.dumps({"objectif": donnees(), "revisions": revisions(), "epingles": epingles()}, ensure_ascii=False, indent=1)[:3000])
    elif a == "envoyer": sys.exit(envoyer())
    elif a == "verifier": sys.exit(verifier())
    else: print(__doc__)
