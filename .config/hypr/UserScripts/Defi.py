#!/usr/bin/env python3
"""🏔️ Mon défi : le défi de l'année (vision, mot, grands objectifs, frise des 12 mois), une période (ex. 3 mois), un chapitre par mois, des objectifs du mois, des grandes missions et des victoires.
   Defi.py          → la fenêtre
   Defi.py --resume → une ligne courte (pour la page « Ma journée »)
Les données sont dans ~/.local/share/atelier-code/defi.json (un seul fichier, lisible, rien n'est supprimé sans ton clic)."""
import os, sys, json, importlib.util, datetime as dt

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.expanduser("~/.local/share/atelier-code")
FICHIER = os.path.join(DOSSIER, "defi.json")
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
CATEGORIES = ["Cyber", "Formation", "Projet", "Personnel", "Autre"]
MAX_OBJECTIFS = 5
MAX_ANNUELS = 5
MOIS3 = ["jan", "fév", "mar", "avr", "mai", "juin", "juil", "août", "sep", "oct", "nov", "déc"]


# ═══════════════════════════ données ═══════════════════════════
def defaut(today=None):
    today = today or dt.date.today()
    return {"debut": today.isoformat(), "fin": (today + dt.timedelta(days=91)).isoformat(),
            "chapitres": {}, "objectifs": {}, "missions": [], "victoires": [], "annees": {}}


def _date(s, repli):
    try: return dt.date.fromisoformat(str(s))
    except ValueError: return repli


def nettoyer(brut, today=None):
    """accepte n'importe quoi : renvoie toujours une structure valide (le fichier peut avoir été édité à la main)"""
    d = defaut(today)
    if not isinstance(brut, dict): return d
    deb, fin = _date(brut.get("debut"), _date(d["debut"], None)), _date(brut.get("fin"), _date(d["fin"], None))
    if fin >= deb: d["debut"], d["fin"] = deb.isoformat(), fin.isoformat()
    ch = brut.get("chapitres")
    if isinstance(ch, dict):
        for k, v in ch.items():
            if isinstance(v, dict): d["chapitres"][str(k)] = {c: str(v.get(c, ""))[:300] for c in ("objectif", "mot", "intentions")}
    ob = brut.get("objectifs")
    if isinstance(ob, dict):
        for k, lst in ob.items():
            if not isinstance(lst, list): continue
            d["objectifs"][str(k)] = [{"t": str(o.get("t", ""))[:150], "fait": bool(o.get("fait")), "echeance": str(o.get("echeance", ""))[:10]}
                                      for o in lst if isinstance(o, dict) and str(o.get("t", "")).strip()][:MAX_OBJECTIFS]
    for m in brut.get("missions", []) if isinstance(brut.get("missions"), list) else []:
        if not isinstance(m, dict) or not str(m.get("nom", "")).strip(): continue
        try: fait, cible = max(0, int(m.get("fait", 0))), max(1, int(m.get("cible", 1)))
        except (TypeError, ValueError): fait, cible = 0, 1
        d["missions"].append({"nom": str(m["nom"])[:60], "fait": fait, "cible": cible, "auto": "ctf" if m.get("auto") == "ctf" else ""})
    for v in brut.get("victoires", []) if isinstance(brut.get("victoires"), list) else []:
        if isinstance(v, dict) and str(v.get("titre", "")).strip():
            d["victoires"].append({"date": str(v.get("date", ""))[:10], "titre": str(v["titre"])[:150],
                                   "cat": str(v.get("cat", "Autre"))[:20], "note": str(v.get("note", ""))[:300]})
    an = brut.get("annees")
    if isinstance(an, dict):
        for k, a in an.items():
            if not (isinstance(a, dict) and str(k).isdigit() and len(str(k)) == 4): continue
            obs = []
            for o in a.get("objectifs", []) if isinstance(a.get("objectifs"), list) else []:
                if not isinstance(o, dict) or not str(o.get("t", "")).strip(): continue
                try: fait, cible = max(0, int(o.get("fait", 0))), max(1, int(o.get("cible", 1)))
                except (TypeError, ValueError): fait, cible = 0, 1
                obs.append({"t": str(o["t"])[:80], "icone": str(o.get("icone", "🎯"))[:4] or "🎯",
                            "type": "case" if o.get("type") == "case" else "chiffre", "fait": fait, "cible": cible})
            d["annees"][str(k)] = {"vision": str(a.get("vision", ""))[:200], "mot": str(a.get("mot", ""))[:40], "objectifs": obs[:MAX_ANNUELS]}
    return d


def charger(chemin=None, today=None):
    try:
        with open(chemin or FICHIER, encoding="utf-8") as f: return nettoyer(json.load(f), today)
    except (OSError, ValueError):
        return defaut(today)


def ecrire(d, chemin=None):
    chemin = chemin or FICHIER
    try:
        os.makedirs(os.path.dirname(chemin), exist_ok=True); tmp = chemin + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tmp, chemin); return True
    except OSError:
        return False


def cle_mois(jour): return f"{jour.year}-{jour.month:02d}"
def nom_mois(cle): a, m = cle.split("-"); return f"{MOIS[int(m) - 1]} {a}"


# ═══════════════════════════ calculs ═══════════════════════════
def periode(d, today):
    deb, fin = dt.date.fromisoformat(d["debut"]), dt.date.fromisoformat(d["fin"])
    total = (fin - deb).days + 1
    if today < deb: return {"etat": "avant", "jour": 0, "total": total, "restants": (deb - today).days, "pct": 0}
    if today > fin: return {"etat": "apres", "jour": total, "total": total, "restants": 0, "pct": 100}
    jour = (today - deb).days + 1
    return {"etat": "en cours", "jour": jour, "total": total, "restants": total - jour, "pct": int(100 * jour / total)}


def missions_avec_auto(d, ctf_resolus):
    """les missions « auto » prennent le nombre de défis CTF réussis"""
    return [dict(m, fait=ctf_resolus) if m["auto"] == "ctf" else dict(m) for m in d["missions"]]


def ctf_resolus(dossier=DOSSIER):
    try:
        with open(os.path.join(dossier, "ctf.json"), encoding="utf-8") as f: r = json.load(f).get("resolus", {})
        return len(r) if isinstance(r, dict) else 0
    except (OSError, ValueError):
        return 0


def progression_mois(d, cle):
    lst = d["objectifs"].get(cle, [])
    return sum(1 for o in lst if o["fait"]), len(lst)


def ajouter_objectif(d, cle, titre, echeance=""):
    titre = titre.strip()
    lst = d["objectifs"].setdefault(cle, [])
    if not titre or len(lst) >= MAX_OBJECTIFS: return False
    if echeance:
        try: dt.date.fromisoformat(echeance)
        except ValueError: return False
    lst.append({"t": titre[:150], "fait": False, "echeance": echeance}); return True


def basculer_objectif(d, cle, i):
    lst = d["objectifs"].get(cle, [])
    if 0 <= i < len(lst): lst[i]["fait"] = not lst[i]["fait"]


def retirer_objectif(d, cle, i):
    lst = d["objectifs"].get(cle, [])
    if 0 <= i < len(lst): del lst[i]


def ajouter_mission(d, nom, cible, auto=False):
    nom = nom.strip()
    try: cible = int(cible)
    except (TypeError, ValueError): return False
    if not nom or cible < 1: return False
    d["missions"].append({"nom": nom[:60], "fait": 0, "cible": cible, "auto": "ctf" if auto else ""}); return True


def mettre_a_jour_mission(d, i, fait):
    try: fait = int(fait)
    except (TypeError, ValueError): return False
    if not (0 <= i < len(d["missions"])) or fait < 0 or d["missions"][i]["auto"]: return False
    d["missions"][i]["fait"] = fait; return True


def ajouter_victoire(d, titre, cat, note, jour):
    if not titre.strip(): return False
    d["victoires"].insert(0, {"date": jour.isoformat(), "titre": titre.strip()[:150], "cat": cat if cat in CATEGORIES else "Autre", "note": note.strip()[:300]})
    return True


# ─── défi de l'année ───
def annee(d, an):
    return d["annees"].setdefault(str(an), {"vision": "", "mot": "", "objectifs": []})


def ajouter_objectif_annee(d, an, titre, icone="🎯", cible=""):
    """cible vide = simple case à cocher ; sinon un chiffre à atteindre (ex. 60 salles)"""
    titre, lst = titre.strip(), annee(d, an)["objectifs"]
    if not titre or len(lst) >= MAX_ANNUELS: return False
    cible = str(cible).strip()
    if cible:
        try: c = int(cible)
        except ValueError: return False
        if c < 1: return False
        lst.append({"t": titre[:80], "icone": (icone.strip() or "🎯")[:4], "type": "chiffre", "fait": 0, "cible": c})
    else:
        lst.append({"t": titre[:80], "icone": (icone.strip() or "🎯")[:4], "type": "case", "fait": 0, "cible": 1})
    return True


def basculer_objectif_annee(d, an, i):
    lst = annee(d, an)["objectifs"]
    if 0 <= i < len(lst) and lst[i]["type"] == "case": lst[i]["fait"] = 0 if lst[i]["fait"] else 1


def maj_objectif_annee(d, an, i, fait):
    try: fait = int(fait)
    except (TypeError, ValueError): return False
    lst = annee(d, an)["objectifs"]
    if not (0 <= i < len(lst)) or fait < 0 or lst[i]["type"] != "chiffre": return False
    lst[i]["fait"] = fait; return True


def retirer_objectif_annee(d, an, i):
    lst = annee(d, an)["objectifs"]
    if 0 <= i < len(lst): del lst[i]


def progression_annee(an, today):
    """jour de l'année, total, jours restants, % (0 avant l'année, 100 après)"""
    deb, fin = dt.date(an, 1, 1), dt.date(an, 12, 31); total = (fin - deb).days + 1
    if today < deb: return {"etat": "avant", "jour": 0, "total": total, "restants": (deb - today).days, "pct": 0}
    if today > fin: return {"etat": "apres", "jour": total, "total": total, "restants": 0, "pct": 100}
    j = (today - deb).days + 1
    return {"etat": "en cours", "jour": j, "total": total, "restants": total - j, "pct": int(100 * j / total)}


def devops_auto():
    """🗺️ parcours DevOps (ParcoursDevops.py) → {"valides", "total", "etape", "titre", "mois", "par_mois": {AAAA-MM: [(titre, fait)]}} ou None.
    Une seule source : le Défi LIT le parcours, il ne recopie rien dans defi.json."""
    if not os.path.exists(os.path.expanduser("~/.local/share/atelier-code/devops-etat.json")): return None
    try:
        import importlib.util
        s = importlib.util.spec_from_file_location("parcours_devops_defi", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ParcoursDevops.py"))
        PD = importlib.util.module_from_spec(s); s.loader.exec_module(PD)
        e = PD.etat(); dd = PD.donnees(); cal = PD.calendrier(e, dd)
        par_mois = {}
        for n, titre, _m, deb, fin, fait in cal:
            j = dt.date(deb.year, deb.month, 1)
            while j <= fin:
                par_mois.setdefault(f"{j.year}-{j.month:02d}", []).append((f"Étape {n} · {titre}", fait))
                j = dt.date(j.year + (j.month == 12), j.month % 12 + 1, 1)
        x = PD.etape_n(dd, e["etape"])
        return {"valides": len([v for v in e["valides"] if v <= 12]), "total": 12, "etape": e["etape"], "titre": x["titre"], "mois": x["mois"], "par_mois": par_mois}
    except Exception:
        return None


def frise(d, an, auto=None):
    """12 couples (objectifs du mois cochés, total) de janvier à décembre · auto = objectifs 🗺️ du parcours en plus"""
    out = []
    for m in range(1, 13):
        k = f"{an}-{m:02d}"; f, t = progression_mois(d, k)
        if auto: a = auto["par_mois"].get(k, []); f += sum(1 for _, x in a if x); t += len(a)
        out.append((f, t))
    return out


def avances(d, an):
    """(objectifs de l'année commencés ou faits, total)"""
    lst = annee(d, an)["objectifs"] if str(an) in d["annees"] else []
    return sum(1 for o in lst if o["fait"] > 0), len(lst)


def jours_objectif_atteint(comptes, cible, today):
    """jours du mois en cours (parmi les 30 derniers jours suivis) où l'objectif quotidien est atteint"""
    n = 0
    for jour, c in (comptes or {}).items():
        try: j = dt.date.fromordinal(int(jour))
        except (ValueError, OverflowError, TypeError): continue
        if j.year == today.year and j.month == today.month and c >= cible: n += 1
    return n


def resume(d, today, dossier=DOSSIER):
    p = periode(d, today); f, t = progression_mois(d, cle_mois(today))
    a, n = avances(d, today.year)
    if n: return f"🏔️ {today.year} : {a}/{n} objectifs avancés · {MOIS3[today.month - 1]}. {f}/{t}"
    if p["etat"] == "avant": txt = f"commence dans {p['restants']} jour(s)"
    elif p["etat"] == "apres": txt = "période terminée"
    else: txt = f"jour {p['jour']} / {p['total']}"
    return f"🏔️ Défi : {txt} · objectifs du mois {f} / {t}" if t else f"🏔️ Défi : {txt} · aucun objectif du mois"


def donnees_objectif(dossier=DOSSIER):
    """(comptes, cible) de l'Objectif du jour, ou ({}, 0) si Objectif.py est absent"""
    try:
        spec = importlib.util.spec_from_file_location("objectif_defi", os.path.join(ICI, "Objectif.py"))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        c = m.calcul(dossier, ecrire=False); return c.get("comptes", {}), c["cible"]
    except Exception:
        return {}, 0


# ═══════════════════════════ fenêtre ═══════════════════════════
def fenetre(integre=False, parent=None, au_changement=None):
    """integre=True : pas de fenêtre à soi ; rend {'sc': zone à insérer, 'rafraichir': recharge et redessine}"""
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    if not integre: GLib.set_prgname("atelier-defi")
    V = Gtk.Orientation.VERTICAL
    css = b"""
    window { background-color: rgba(23, 21, 34, 0.92); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .titre { font-weight: bold; font-size: 13px; color: #c678dd; }
    .jaune { font-weight: bold; font-size: 13px; color: #f9e2af; }
    .muted { color: #9a94b8; font-size: 12px; }
    .gros { font-size: 20px; font-weight: 800; }
    .carte { background-color: alpha(white, 0.05); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
    .chapitre { border: 1px solid alpha(#f9e2af, 0.6); background-color: alpha(#f9e2af, 0.07); }
    progressbar trough { min-height: 12px; border-radius: 6px; background-color: alpha(white, 0.12); }
    progressbar progress { min-height: 12px; border-radius: 6px; background-color: #a6e3a1; background-image: none; }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    button.petit { padding: 0 8px; min-height: 0; }
    entry, textview { background-color: alpha(white, 0.08); color: #e8e6f0; }
    .annee { border: 1px solid alpha(#f9e2af, 0.6); background-image: linear-gradient(to bottom, alpha(#f9e2af, 0.10), alpha(#f9e2af, 0.03)); }
    .vision { font-size: 16px; font-weight: bold; }
    .mot { color: #f9e2af; border: 1px solid alpha(#f9e2af, 0.6); border-radius: 999px; padding: 0 10px; font-size: 12px; }
    progressbar.or progress { background-color: #f9e2af; }
    .an { font-size: 14px; font-weight: bold; padding: 0 6px; }
    button.mois { padding: 0; min-height: 34px; min-width: 34px; font-size: 10px; border-radius: 6px; border: none; background-color: alpha(white, 0.10); }
    button.mois.mi { background-color: alpha(#a6e3a1, 0.30); }
    button.mois.fait { background-color: alpha(#a6e3a1, 0.65); color: #1b1029; }
    button.mois.ici { border: 2px solid #f9e2af; }
    .moisnom { color: #9a94b8; font-size: 11px; }
    .moisnom.ici { color: #f9e2af; font-weight: bold; }
    button.actif { background-color: alpha(#4f9cf9, 0.3); }
    """
    p = Gtk.CssProvider(); p.load_from_data(__import__("CouleurCava").teinter(css))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    today = dt.date.today(); cle = cle_mois(today)
    d = charger(today=today)
    auto = devops_auto()
    def ouvrir_parcours(*_):
        import subprocess
        subprocess.Popen(["python3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ParcoursDevops.py")], start_new_session=True)
    comptes, cible = donnees_objectif()
    nb_ctf = ctf_resolus()

    def cls(w, *n):
        for x in n:
            if x: w.get_style_context().add_class(x)
        return w
    def L(t, *n, wrap=True):
        l = cls(Gtk.Label(label=t, xalign=0), *n); l.set_line_wrap(wrap); return l
    def carte(inner, *n):
        b = Gtk.Box(orientation=V, spacing=6); b.set_border_width(14); b.pack_start(inner, True, True, 0)
        e = cls(Gtk.EventBox(), "carte", *n); e.add(b); return e
    def demander(titre, champs, valeurs=None):
        """petite boîte de saisie : champs = [(étiquette, valeur par défaut)] → liste de textes, ou None si annulé"""
        dlg = Gtk.Dialog(title=titre, transient_for=win, modal=True)
        dlg.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Valider", Gtk.ResponseType.OK)
        box = dlg.get_content_area(); box.set_spacing(6); box.set_border_width(12); ents = []
        for lib, val in champs:
            box.pack_start(L(lib, "muted"), False, False, 0)
            e = Gtk.Entry(); e.set_text(val); e.set_activates_default(True); e.set_width_chars(46); box.pack_start(e, False, False, 0); ents.append(e)
        dlg.set_default_response(Gtk.ResponseType.OK); dlg.show_all()
        r = dlg.run(); res = [e.get_text() for e in ents] if r == Gtk.ResponseType.OK else None
        dlg.destroy(); return res
    def info(t):
        m = Gtk.MessageDialog(transient_for=win, modal=True, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.OK, text=t)
        m.run(); m.destroy()
    def choisir(titre, options):
        dlg = Gtk.Dialog(title=titre, transient_for=win, modal=True)
        dlg.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Valider", Gtk.ResponseType.OK)
        cb = Gtk.ComboBoxText()
        for o in options: cb.append_text(o)
        cb.set_active(0); dlg.get_content_area().set_border_width(12); dlg.get_content_area().pack_start(cb, False, False, 0); dlg.show_all()
        r = dlg.run(); i = cb.get_active() if r == Gtk.ResponseType.OK else None
        dlg.destroy(); return i

    if integre: win = parent
    else:
        win = Gtk.Window(title="Mon défi"); win.set_default_size(820, 900)
        v = win.get_screen().get_rgba_visual()
        if v: win.set_visual(v)
        win.connect("destroy", Gtk.main_quit)
        win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    vue = {"an": today.year, "bas": None}          # année affichée · section ouverte en bas (missions / victoires)
    zone = Gtk.Box(orientation=V, spacing=12); zone.set_border_width(20)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(zone)
    if not integre: win.add(sc)

    def sauver_et_redessiner():
        ecrire(d); dessiner()
        if au_changement:
            try: au_changement()
            except Exception: pass

    def rafraichir():
        """relit le fichier et les chiffres de l'Objectif du jour, puis redessine (onglet affiché de nouveau, retour de fenêtre)"""
        nonlocal d, comptes, cible, nb_ctf
        d = charger(today=today); comptes, cible = donnees_objectif(); nb_ctf = ctf_resolus(); dessiner()

    def ligne_titre(texte, classe, *boutons):
        h = Gtk.Box(spacing=6); h.pack_start(L(texte, classe), True, True, 0)
        for lab, fn in reversed(boutons):
            bt = Gtk.Button(label=lab); bt.connect("clicked", lambda *_, fn=fn: fn()); h.pack_end(bt, False, False, 0)
        return h

    def bloc_annee():
        an = vue["an"]; a = d["annees"].get(str(an), {"vision": "", "mot": "", "objectifs": []})
        b = Gtk.Box(orientation=V, spacing=6)
        b.pack_start(ligne_titre(f"DÉFI DE L'ANNÉE {an}", "jaune", ("✏️  Modifier", modifier_annee)), False, False, 0)
        b.pack_start(L(a["vision"] or "Écris ta vision : ce que tu veux être à la fin de l'année (✏️ Modifier).", "vision" if a["vision"] else "muted"), False, False, 0)
        pa = progression_annee(an, today); h = Gtk.Box(spacing=8)
        if a["mot"]: h.pack_start(cls(Gtk.Label(label="mot : " + a["mot"]), "mot"), False, False, 0)
        h.pack_start(L({"avant": f"commence dans {pa['restants']} jour(s)", "apres": "année terminée",
                        "en cours": f"jour {pa['jour']} / {pa['total']} · {pa['restants']} jour(s) restant(s)"}[pa["etat"]], "muted"), False, False, 0)
        b.pack_start(h, False, False, 0)
        pb = cls(Gtk.ProgressBar(), "or"); pb.set_fraction(pa["pct"] / 100); b.pack_start(pb, False, False, 2)
        # grands objectifs
        b.pack_start(ligne_titre("GRANDS OBJECTIFS", "titre", ("➕  Objectif", nouvel_objectif_annee), ("🔢  Mettre à jour", maj_annee)), False, False, 4)
        if not a["objectifs"]:
            b.pack_start(L(f"3 à {MAX_ANNUELS} grands objectifs : une case (ex. « Entrer au Cnam ») ou un chiffre (ex. « Salles TryHackMe », 60).", "muted"), False, False, 0)
        for i, o in enumerate(a["objectifs"]):
            r = Gtk.Box(spacing=8)
            if o["type"] == "case":
                ck = Gtk.CheckButton(label=f"{o['icone']}  {o['t']}"); ck.set_active(bool(o["fait"]))
                ck.connect("toggled", lambda _w, i=i: (basculer_objectif_annee(d, an, i), sauver_et_redessiner()))
                r.pack_start(ck, True, True, 0)
            else:
                r.pack_start(L(f"{o['icone']}  {o['t']}"), True, True, 0)
                r.pack_start(L(f"{o['fait']} / {o['cible']}", "muted", wrap=False), False, False, 0)
            bx = cls(Gtk.Button(label="✖"), "petit"); bx.set_tooltip_text("Retirer cet objectif")
            bx.connect("clicked", lambda _w, i=i: (retirer_objectif_annee(d, an, i), sauver_et_redessiner())); r.pack_end(bx, False, False, 0)
            b.pack_start(r, False, False, 0)
            if o["type"] == "chiffre":
                pb = Gtk.ProgressBar(); pb.set_fraction(min(1.0, o["fait"] / o["cible"])); b.pack_start(pb, False, False, 0)
        if auto:                                      # 🗺️ objectif automatique : avance tout seul à chaque étape validée
            r = Gtk.Box(spacing=8)
            r.pack_start(L(f"🗺️  Parcours DevOps · étape {auto['etape']} en cours ({auto['titre']})"), True, True, 0)
            r.pack_start(L(f"{auto['valides']} / {auto['total']} étapes", "muted", wrap=False), False, False, 0)
            bo = cls(Gtk.Button(label="🗺️"), "petit"); bo.set_tooltip_text("Ouvrir mon parcours (se met à jour tout seul)"); bo.connect("clicked", ouvrir_parcours)
            r.pack_end(bo, False, False, 0); b.pack_start(r, False, False, 0)
            pb = Gtk.ProgressBar(); pb.set_fraction(auto["valides"] / auto["total"]); b.pack_start(pb, False, False, 0)
        # frise des 12 mois
        b.pack_start(ligne_titre("L'ANNÉE, MOIS PAR MOIS", "titre"), False, False, 4)
        b.pack_start(L("Case = objectifs du mois cochés · clic = le chapitre du mois", "muted"), False, False, 0)
        g = Gtk.Grid(column_spacing=5, row_spacing=6, column_homogeneous=True)
        for m, (f, tt) in enumerate(frise(d, an, auto)):
            k = f"{an}-{m + 1:02d}"; ici = k == cle
            bt = cls(Gtk.Button(label=f"{f}/{tt}" if tt else ("—" if ici else "")), "mois",
                     "fait" if tt and f == tt else "mi" if f else "", "ici" if ici else "")
            bt.set_tooltip_text(nom_mois(k).capitalize()); bt.connect("clicked", lambda _w, k=k: voir_mois(k))
            nm = cls(Gtk.Label(label=MOIS3[m]), "moisnom", "ici" if ici else "")
            mb = Gtk.Box(orientation=V, spacing=2); mb.pack_start(bt, False, False, 0); mb.pack_start(nm, False, False, 0)
            g.attach(mb, m, 0, 1, 1)                                   # un mois = une case (bouton + nom)
        try: import Responsive; Responsive.colonnes(g, 900, 6)        # 📐 12 mois sur 2 lignes de 6 si étroit
        except Exception: pass
        b.pack_start(g, False, False, 0)
        return carte(b, "annee")

    def dessiner():
        for c in zone.get_children(): zone.remove(c)
        # en-tête : titre + ‹ année ›
        h = Gtk.Box(spacing=6); h.pack_start(L("🏔️  Mon défi", "gros"), True, True, 0)
        for lab, pas in (("›", 1), ("‹", -1)):
            bt = Gtk.Button(label=lab); bt.set_tooltip_text("Année suivante" if pas > 0 else "Année précédente")
            bt.connect("clicked", lambda _w, pas=pas: (vue.__setitem__("an", vue["an"] + pas), dessiner())); h.pack_end(bt, False, False, 0)
            if pas > 0: h.pack_end(cls(Gtk.Label(label=str(vue["an"])), "an"), False, False, 0)
        if not integre:
            fe = Gtk.Button(label="✕"); fe.set_tooltip_text("Fermer (Échap)"); fe.connect("clicked", lambda *_: Gtk.main_quit()); h.pack_end(fe, False, False, 6)
        zone.pack_start(h, False, False, 0)
        zone.pack_start(bloc_annee(), False, False, 0)
        # période
        pr = periode(d, today); b = Gtk.Box(orientation=V, spacing=6)
        deb, fin = dt.date.fromisoformat(d["debut"]), dt.date.fromisoformat(d["fin"])
        etat = {"avant": f"commence dans {pr['restants']} jour(s)", "apres": "terminée", "en cours": f"jour {pr['jour']} / {pr['total']}"}[pr["etat"]]
        hh = Gtk.Box(spacing=6); hh.pack_start(L(f"PÉRIODE · {deb.day} {MOIS3[deb.month - 1]}. → {fin.day} {MOIS3[fin.month - 1]}. {fin.year}", "jaune"), True, True, 0)
        hh.pack_end(L(etat, "muted", wrap=False), False, False, 0); b.pack_start(hh, False, False, 0)
        pb = Gtk.ProgressBar(); pb.set_fraction(pr["pct"] / 100); b.pack_start(pb, False, False, 2)
        zone.pack_start(carte(b), False, False, 0)
        # chapitre du mois
        ch = d["chapitres"].get(cle, {"objectif": "", "mot": "", "intentions": ""}); b = Gtk.Box(orientation=V, spacing=4)
        b.pack_start(ligne_titre(f"CHAPITRE DE {MOIS[today.month - 1].upper()}", "jaune", ("✏️  Modifier", lambda: modifier_chapitre(ch))), False, False, 0)
        if auto: b.pack_start(L(f"🗺️  Thème du parcours : {auto['mois']} (étape {auto['etape']} · {auto['titre']})"), False, False, 0)
        b.pack_start(L(f"Objectif principal : {ch.get('objectif') or '—'}  ·  Mot : {ch.get('mot') or '—'}  ·  Intentions : {ch.get('intentions') or '—'}"), False, False, 0)
        zone.pack_start(carte(b, "chapitre"), False, False, 0)
        # objectifs du mois
        f, t = progression_mois(d, cle); b = Gtk.Box(orientation=V, spacing=4)
        auto_mois = (auto or {}).get("par_mois", {}).get(cle, []) if auto else []
        f += sum(1 for _, x in auto_mois if x); t += len(auto_mois)
        b.pack_start(ligne_titre(f"OBJECTIFS DU MOIS · {f} / {t}" if t else "OBJECTIFS DU MOIS", "titre", ("➕  Objectif", nouvel_objectif)), False, False, 0)
        if t: pb = Gtk.ProgressBar(); pb.set_fraction(f / t); b.pack_start(pb, False, False, 2)
        else: b.pack_start(L(f"Aucun objectif pour ce mois (maximum {MAX_OBJECTIFS}).", "muted"), False, False, 0)
        for titre_a, fait_a in auto_mois:          # 🗺️ se cochent tout seuls quand l'étape est validée dans le parcours
            ligne = Gtk.Box(spacing=8)
            ck = Gtk.CheckButton(label="🗺️  " + titre_a); ck.set_active(fait_a); ck.set_sensitive(False)
            ligne.pack_start(ck, True, True, 0)
            bo = cls(Gtk.Button(label="🗺️ auto"), "petit"); bo.set_tooltip_text("Vient de ton parcours DevOps : clic = l'ouvrir"); bo.connect("clicked", ouvrir_parcours)
            ligne.pack_end(bo, False, False, 0); b.pack_start(ligne, False, False, 0)
        for i, o in enumerate(d["objectifs"].get(cle, [])):
            ligne = Gtk.Box(spacing=8)
            ck = Gtk.CheckButton(label=o["t"] + (f"   · avant le {o['echeance']}" if o["echeance"] else "")); ck.set_active(o["fait"])
            ck.connect("toggled", lambda _w, i=i: (basculer_objectif(d, cle, i), sauver_et_redessiner()))
            ligne.pack_start(ck, True, True, 0)
            bx = cls(Gtk.Button(label="✖"), "petit"); bx.set_tooltip_text("Retirer cet objectif")
            bx.connect("clicked", lambda _w, i=i: (retirer_objectif(d, cle, i), sauver_et_redessiner())); ligne.pack_end(bx, False, False, 0)
            b.pack_start(ligne, False, False, 0)
        n = jours_objectif_atteint(comptes, cible, today) if cible else 0
        if cible: b.pack_start(L(f"Objectif du jour atteint {n} jour(s) ce mois-ci.", "muted"), False, False, 2)
        zone.pack_start(carte(b), False, False, 0)
        # boutons du bas : missions, victoires, dates
        ms = missions_avec_auto(d, nb_ctf)
        try:
            import Responsive; bas = Responsive.Rangee(6)          # 📐 passent à la ligne si étroit
        except Exception: bas = Gtk.Box(spacing=6)
        for cle_b, lab in (("missions", f"🎯  Missions de la période ({len(ms)})"), ("victoires", f"✨  Victoires ({len(d['victoires'])})")):
            bt = cls(Gtk.Button(label=lab), "actif" if vue["bas"] == cle_b else "")
            bt.connect("clicked", lambda _w, k=cle_b: (vue.__setitem__("bas", None if vue["bas"] == k else k), dessiner())); bas.pack_start(bt, False, False, 0)
        b1 = Gtk.Button(label="📅  Dates"); b1.set_tooltip_text("Changer les dates de la période"); b1.connect("clicked", lambda *_: changer_dates()); bas.pack_start(b1, False, False, 0)
        zone.pack_start(bas, False, False, 4)
        if vue["bas"] == "missions":
            b = Gtk.Box(orientation=V, spacing=6)
            b.pack_start(ligne_titre("MISSIONS DE LA PÉRIODE", "titre", ("➕  Mission", nouvelle_mission), ("🔢  Mettre à jour", maj_mission)), False, False, 0)
            if not ms: b.pack_start(L("Aucune mission : ajoute-en une (ex. « Salles TryHackMe », objectif 30).", "muted"), False, False, 0)
            for m in ms:
                b.pack_start(L(f"{m['nom']}   {m['fait']} / {m['cible']}" + ("   (se remplit tout seul avec ton CTF)" if m["auto"] else "")), False, False, 0)
                pb = Gtk.ProgressBar(); pb.set_fraction(min(1.0, m["fait"] / m["cible"])); b.pack_start(pb, False, False, 0)
            zone.pack_start(carte(b), False, False, 0)
        elif vue["bas"] == "victoires":
            b = Gtk.Box(orientation=V, spacing=4)
            b.pack_start(ligne_titre("VICTOIRES ET REBONDISSEMENTS", "titre", ("✨  Ajouter", nouvelle_victoire)), False, False, 0)
            if not d["victoires"]: b.pack_start(L("Rien pour l'instant : note ici chaque réussite, même petite.", "muted"), False, False, 0)
            for vv in d["victoires"][:15]:
                b.pack_start(L(f"{vv['date']} · {vv['titre']} · {vv['cat']}" + (f"\n    {vv['note']}" if vv["note"] else "")), False, False, 0)
            zone.pack_start(carte(b), False, False, 0)
        zone.show_all()

    def modifier_annee():
        a = annee(d, vue["an"])
        r = demander(f"Défi de l'année {vue['an']}", [("Ta vision (une phrase : ce que tu veux être en fin d'année)", a["vision"]), ("Mot de l'année", a["mot"])])
        if r: a["vision"], a["mot"] = r[0].strip()[:200], r[1].strip()[:40]; sauver_et_redessiner()
    def nouvel_objectif_annee():
        if len(annee(d, vue["an"])["objectifs"]) >= MAX_ANNUELS: info(f"Déjà {MAX_ANNUELS} grands objectifs : retire-en un (✖) pour en ajouter."); return
        r = demander("Grand objectif de l'année", [("Objectif (ex. Salles TryHackMe)", ""), ("Icône (un emoji)", "🎯"),
                                                   ("Chiffre à atteindre (ex. 60) · vide = simple case à cocher", "")])
        if r and not ajouter_objectif_annee(d, vue["an"], r[0], r[1], r[2]): info("Objectif non ajouté : titre vide ou chiffre invalide.")
        elif r: sauver_et_redessiner()
    def maj_annee():
        lst = annee(d, vue["an"])["objectifs"]; ch = [i for i, o in enumerate(lst) if o["type"] == "chiffre"]
        if not ch: info("Aucun objectif chiffré à mettre à jour (les cases se cochent directement)."); return
        k = choisir("Quel objectif ?", [f"{lst[i]['icone']} {lst[i]['t']} ({lst[i]['fait']} / {lst[i]['cible']})" for i in ch])
        if k is None: return
        i = ch[k]; r = demander(lst[i]["t"], [("Nouveau chiffre", str(lst[i]["fait"]))])
        if r and not maj_objectif_annee(d, vue["an"], i, r[0]): info("Chiffre invalide.")
        elif r: sauver_et_redessiner()
    def voir_mois(k):
        c = d["chapitres"].get(k); obs = d["objectifs"].get(k, [])
        txt = nom_mois(k).capitalize() + "\n\n"
        txt += (f"Objectif principal : {c['objectif'] or '—'}\nMot : {c['mot'] or '—'}\nIntentions : {c['intentions'] or '—'}" if c else "Pas de chapitre écrit pour ce mois.")
        if obs: txt += "\n\nObjectifs du mois :\n" + "\n".join(("  ✅ " if o["fait"] else "  ⬜ ") + o["t"] for o in obs)
        info(txt)

    def modifier_chapitre(ch):
        r = demander(f"Chapitre · {nom_mois(cle)}", [("Objectif principal", ch.get("objectif", "")), ("Mot du mois", ch.get("mot", "")), ("Intentions", ch.get("intentions", ""))])
        if r: d["chapitres"][cle] = {"objectif": r[0].strip(), "mot": r[1].strip(), "intentions": r[2].strip()}; sauver_et_redessiner()
    def nouvel_objectif():
        if len(d["objectifs"].get(cle, [])) >= MAX_OBJECTIFS: info(f"Déjà {MAX_OBJECTIFS} objectifs ce mois-ci : retire-en un (✖) pour en ajouter."); return
        r = demander("Nouvel objectif du mois", [("Objectif", ""), ("Avant le (AAAA-MM-JJ, facultatif)", "")])
        if r and not ajouter_objectif(d, cle, r[0], r[1].strip()): info("Objectif non ajouté : titre vide ou date invalide (format AAAA-MM-JJ).")
        elif r: sauver_et_redessiner()
    def nouvelle_mission():
        r = demander("Nouvelle mission", [("Nom (ex. Salles TryHackMe)", ""), ("Objectif chiffré (ex. 30)", ""), ("Compter mes défis CTF réussis ? (oui / non)", "non")])
        if not r: return
        if not ajouter_mission(d, r[0], r[1], r[2].strip().lower().startswith("o")): info("Mission non ajoutée : nom vide ou objectif invalide.")
        else: sauver_et_redessiner()
    def maj_mission():
        manuelles = [i for i, m in enumerate(d["missions"]) if not m["auto"]]
        if not manuelles: info("Aucune mission à mettre à jour à la main."); return
        k = choisir("Quelle mission ?", [f"{d['missions'][i]['nom']} ({d['missions'][i]['fait']} / {d['missions'][i]['cible']})" for i in manuelles])
        if k is None: return
        i = manuelles[k]; r = demander(d["missions"][i]["nom"], [("Nouveau chiffre", str(d["missions"][i]["fait"]))])
        if r and not mettre_a_jour_mission(d, i, r[0]): info("Chiffre invalide.")
        elif r: sauver_et_redessiner()
    def nouvelle_victoire():
        r = demander("Nouvelle victoire", [("Titre", ""), ("Catégorie (" + ", ".join(CATEGORIES) + ")", "Autre"), ("Note (facultative)", "")])
        if r and ajouter_victoire(d, r[0], r[1].strip().capitalize(), r[2], dt.date.today()): sauver_et_redessiner()
    def changer_dates():
        r = demander("Dates de la période", [("Début (AAAA-MM-JJ)", d["debut"]), ("Fin (AAAA-MM-JJ)", d["fin"])])
        if not r: return
        try: a, z = dt.date.fromisoformat(r[0].strip()), dt.date.fromisoformat(r[1].strip())
        except ValueError: info("Date invalide : écris-la comme 2026-11-01."); return
        if z < a: info("La fin doit être après le début."); return
        d["debut"], d["fin"] = a.isoformat(), z.isoformat(); sauver_et_redessiner()
    dessiner()
    if integre: return {"sc": sc, "rafraichir": rafraichir}
    win.show_all(); Gtk.main()


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "--resume": print(resume(charger(), dt.date.today()))
    elif a in ("-h", "--help"): print(__doc__)
    else:
        if os.popen("pgrep -f 'UserScripts/Defi.py$' | wc -l").read().strip() not in ("0", "1"): sys.exit(0)
        fenetre()
