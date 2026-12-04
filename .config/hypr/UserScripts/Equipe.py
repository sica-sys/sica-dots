#!/usr/bin/env python3
"""🤖 Équipe Sica : de petits agents Claude (Claude Code lancé en arrière-plan, `claude -p`), chacun avec un seul métier.
   Equipe.py            → la fenêtre (Super+Z → 🤖 Équipe)
   Equipe.py essai AGENT [fichier] → affiche ce qui serait envoyé (rien n'est lancé, rien n'est consommé)
Règles : jamais de lancement automatique · AUCUN outil pour les agents (ils ne lisent ni n'écrivent de fichiers eux-mêmes :
la fenêtre leur donne le texte et range leur réponse dans « À valider ») · refus si la session dépasse 80 % ou si le plafond
du jour des agents est atteint · chaque passage est compté dans ~/.local/share/claude-usage/agents.json (menu ✳ → Détailler).
Tes cartes Anki ne sont jamais touchées : les cartes validées vont dans tes cartes perso des Révisions."""
import os, sys, re, json, time, glob, uuid, subprocess, threading, importlib.util, datetime as dt

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
DOS = os.path.expanduser("~/.local/share/equipe"); AVAL = os.path.join(DOS, "a_valider")
HIST = os.path.join(DOS, "historique.json"); REGL = os.path.join(DOS, "reglages.json")
AGENTS_JSON = os.path.expanduser("~/.local/share/claude-usage/agents.json")
NOTES = os.path.expanduser("~/Notes"); RELUS = os.path.expanduser("~/Documents/relus")
COURS = [os.path.expanduser("~/Bureau/Cnam"), os.path.expanduser("~/Notes/cyber"), os.path.expanduser("~/Notes")]
MODELE = "sonnet"                 # use moins le forfait qu'Opus
SEUIL_SESSION = 80                # au-delà, les agents refusent de partir
TAILLE_MAX = 24000                # caractères envoyés au plus (un cours trop long est coupé)


def module(nom, f):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(ICI, f)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def lire_json(p, defaut):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return defaut


def ecrire_json(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".t", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".t", p)


def reglages(): return {"plafond": 10, **lire_json(REGL, {})}      # plafond = % de la session que les agents peuvent prendre par jour


# ───────────── les agents ─────────────
CONSIGNE = ("Tu fais partie de l'équipe d'assistants de Sica (Sica), débutant en programmation qui se forme à la cybersécurité (objectif red team) "
            "et suit des cours au Cnam. Réponds en français simple. Réponds UNIQUEMENT avec le JSON demandé, sans texte autour, sans bloc ```.")

AGENTS = {
    "cartes": {"ic": "🃏", "nom": "Cartes", "role": "transforme un cours en cartes de révision",
               "lit": "le cours que tu choisis", "propose": "8 à 15 cartes « question ; réponse »", "fichier": True},
    "coach": {"ic": "🎯", "nom": "Coach cyber", "role": "ton plan d'entraînement du jour",
              "lit": "Ma progression, ton objectif, ton défi", "propose": "un plan du jour (exercices ciblés + 1 idée de salle THM)", "fichier": False},
    "video": {"ic": "🎬", "nom": "Vidéo", "role": "prépare une vidéo avec ton Studio et tes démos",
              "lit": "ton idée + tes clips de démo + les modèles d'intro", "propose": "un plan de tournage, une intro SICA prête, un titre et une description", "fichier": False, "question": True},
    "relecteur": {"ic": "✉️", "nom": "Relecteur", "role": "relit une lettre, un CV en texte, une candidature",
                  "lit": "le document que tu choisis", "propose": "une version corrigée + 3 conseils (l'original n'est jamais modifié)", "fichier": True},
}


def clips_fichiers():
    """{nom exact du clip: chemin du script}"""
    out = {}
    for f in sorted(glob.glob(os.path.join(ICI, "demos", "clips", "*.sh"))):
        for l in open(f, encoding="utf-8", errors="replace").read().splitlines()[:15]:
            m = re.match(r"#\s*nom\s*:\s*(.*)", l)
            if m: out[m.group(1).strip()] = f; break
    return out


def clips_demo():
    """{groupe: [nom (durée s)]} lus dans demos/clips/*.sh (champs # groupe: / # nom: / # duree:)"""
    out = {}
    for f in sorted(glob.glob(os.path.join(ICI, "demos", "clips", "*.sh"))):
        ch = {}
        for l in open(f, encoding="utf-8", errors="replace").read().splitlines()[:15]:
            m = re.match(r"#\s*(groupe|nom|duree)\s*:\s*(.*)", l)
            if m: ch[m.group(1)] = m.group(2).strip()
        if ch.get("groupe") and ch.get("nom"): out.setdefault(ch["groupe"].split("-", 1)[-1], []).append(f"{ch['nom']} ({re.sub(r'[^0-9]', '', ch.get('duree', '')) or '15'} s)")
    return out


def demande(cle, fichier=None):
    """→ (texte envoyé à l'agent, petit résumé de ce qu'il reçoit)"""
    if cle == "cartes":
        tx = open(fichier, encoding="utf-8", errors="replace").read()[:TAILLE_MAX]
        return (f"Voici un cours (« {os.path.basename(fichier)} ») :\n<<<\n{tx}\n>>>\n"
                "Propose 8 à 15 cartes de révision sur les points importants. Questions courtes et précises, réponses en une ou deux phrases. "
                'Format : {"cartes": [{"q": "...", "a": "..."}]}', f"{os.path.basename(fichier)} · {len(tx)} caractères")
    if cle == "coach":
        P = module("progres_eq", "Progres.py"); O = module("objectif_eq", "Objectif.py"); D = module("defi_eq", "Defi.py")
        d = P.tout_calculer(ecrire=False); c = O.calcul(ecrire=False); df = D.charger(); an = df.get("annees", {}).get(str(dt.date.today().year), {})
        themes = {k: [(t, ok, tot) for t, ok, tot in d["quiz"][k]["themes"]] for k in d["quiz"]}
        infos = {"objectif_du_jour": f"{c['fait']}/{c['cible']} exercices, série {c['serie']} jour(s)", "cartes_a_revoir": d["rev"]["dues"],
                 "themes_par_atelier (theme, reussites, essais)": themes, "a_revoir": [(t, tx) for _, _, t, tx, _ in d["faibles"]],
                 "a_decouvrir": [t for _, _, t in d["neufs"]], "defi_de_l_annee": an.get("vision", ""), "grands_objectifs": [o["t"] for o in an.get("objectifs", [])]}
        return (f"Voici où en est Sica aujourd'hui ({dt.date.today():%d/%m/%Y}) :\n{json.dumps(infos, ensure_ascii=False)}\n"
                "Propose un plan du jour réaliste (1 h à 2 h) : 3 exercices ciblés dans ses ateliers (en priorité ses points faibles), "
                "un nombre de cartes à revoir, et 1 idée de salle TryHackMe adaptée à son niveau. Explique en une phrase pourquoi chaque point. "
                'Format : {"titre": "...", "etapes": [{"quoi": "...", "pourquoi": "...", "duree_min": 20}], "conseil": "..."}', "Ma progression + objectif + défi")
    if cle == "video":
        sys.path.insert(0, os.path.join(ICI, "intros")); M = module("modeles_eq", os.path.join("intros", "modeles.py")); Mo = module("moteur_eq", os.path.join("intros", "moteur.py"))
        intros = {n: M.MODELES[n]["description"] for n in M.ORDRE}
        outils = ["Mode présentation (cache tes infos perso)", "Enregistrer l'écran (formats 16:9, 9:16, 1:1)", "Flou en direct ou après coup",
                  "Titres à l'écran", "Diaporama photos → vidéo", "Boîte à outils vidéo (convertir, montage)", "Studio d'intros SICA"]
        return (f"Sica veut faire une vidéo. Son idée : « {fichier} ».\nSes clips de démo déjà prêts (groupe : clips) : {json.dumps(clips_demo(), ensure_ascii=False)}\n"
                f"Ses outils vidéo (menu Super+Alt+Z) : {json.dumps(outils, ensure_ascii=False)}\nModèles d'intro du Studio : {json.dumps(intros, ensure_ascii=False)}\n"
                f"Palettes de couleurs : {json.dumps(list(Mo.PALETTES), ensure_ascii=False)}\n"
                "Ses clips de démo se jouent ET s'enregistrent TOUT SEULS (sa config se présente seule). Choisis le mode :\n"
                "- \"demo\" si le sujet peut se montrer avec ses clips (sa config, son bureau, sa musique, ses outils…) : donne la liste ordonnée des clips "
                "(noms EXACTS, sans la durée entre parenthèses, 2 à 12 clips, durée totale proche de ce qu'il demande) et le texte de voix off pour chaque clip ;\n"
                "- \"tournage\" sinon (tuto cyber, salle THM, teaser de marque, vidéo de candidature…) : un plan à filmer avec ses outils.\n"
                "Dans les deux cas : un titre, une accroche, le modèle d'intro et la palette qui collent au sujet (titre d'intro court, MAJUSCULES possibles), une description et des tags. "
                'Format : {"mode": "demo" ou "tournage", "titre": "...", "accroche": "...", "clips": [{"nom": "nom exact", "voix": "texte de voix off"}], '
                '"plan": [{"partie": "...", "quoi": "...", "duree_s": 20, "outil": "..."}], "intro": {"modele": "glitch", "titre": "...", "sous": "...", "palette": "cyan-magenta"}, '
                '"description": "...", "tags": ["...", "..."]}  (clips vide en mode tournage, plan vide en mode demo)',
                f"ton idée : « {fichier[:60]} » + {sum(len(v) for v in clips_demo().values())} clips + {len(intros)} modèles d'intro")
    if cle == "relecteur":
        tx = open(fichier, encoding="utf-8", errors="replace").read()[:TAILLE_MAX]
        return (f"Voici un document de candidature (« {os.path.basename(fichier)} ») :\n<<<\n{tx}\n>>>\n"
                "Corrige l'orthographe, la grammaire et les tournures maladroites SANS changer le sens ni inventer d'informations. "
                'Format : {"corrige": "texte complet corrigé", "corrections": ["avant → après", "..."], "conseils": ["...", "...", "..."]}',
                f"{os.path.basename(fichier)} · {len(tx)} caractères")
    raise ValueError(cle)


def claude_bin():
    """chemin complet : lancé depuis le menu, le bureau ne regarde pas ~/.local/bin (erreur « fichier introuvable » du 10/11)"""
    import shutil
    return shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")


def commande(texte):
    """Claude Code sans aucun outil, sans connecteurs, avec un mode d'emploi court (la consigne), sans session gardée,
    réponse en JSON avec les tokens consommés"""
    return [claude_bin(), "-p", texte, "--model", MODELE, "--system-prompt", CONSIGNE, "--tools", "", "--strict-mcp-config",
            "--disable-slash-commands", "--permission-mode", "dontAsk", "--no-session-persistence", "--output-format", "json"]


def extraire_json(t):
    t = t.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1])


# ───────────── forfait ─────────────
def forfait():
    """(session %, semaine %) depuis le menu ✳ Claude (données de moins de 2 min) · (None, None) si indisponible"""
    try:
        U = module("usage_eq", "UsageClaude.py"); u = U.donnees(); d = u["d"] or {}
        return U.pct(d.get("five_hour")), U.pct(d.get("seven_day"))
    except Exception: return None, None


def tokens_du_jour():
    return sum(lire_json(AGENTS_JSON, {}).get(dt.date.today().isoformat(), {}).values())


def part_du_jour():
    """% de la session déjà pris aujourd'hui par les agents (mesuré avant / après chaque passage)"""
    return round(sum(h.get("session_pct", 0) for h in lire_json(HIST, []) if h.get("jour") == dt.date.today().isoformat()), 1)


def peut_partir():
    s, _ = forfait()
    if s is not None and s >= SEUIL_SESSION: return False, f"Session déjà à {round(s)} % : les agents attendent la remise à zéro."
    if part_du_jour() >= reglages()["plafond"]: return False, f"Plafond du jour atteint ({reglages()['plafond']} % de session pour les agents)."
    return True, ""


def compter(cle, sortie, avant):
    u = sortie.get("usage") or {}
    tok = sum(int(u.get(k, 0) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    j = dt.date.today().isoformat(); a = lire_json(AGENTS_JSON, {}); a.setdefault(j, {}); a[j][AGENTS[cle]["nom"]] = a[j].get(AGENTS[cle]["nom"], 0) + tok
    ecrire_json(AGENTS_JSON, a)
    try: U = module("usage_eq", "UsageClaude.py"); U.donnees(force=True); apres, _ = forfait()
    except Exception: apres = None
    delta = round(max(0.0, (apres or 0) - (avant or 0)), 1) if apres is not None and avant is not None else 0.0
    h = lire_json(HIST, []); h.append({"jour": j, "t": int(time.time()), "agent": cle, "tokens": tok, "session_pct": delta}); ecrire_json(HIST, h[-300:])
    return tok, delta


# ───────────── passage d'un agent ─────────────
def lancer(cle, fichier=None):
    """→ (ok, message) ; la proposition va dans À valider"""
    ok, pourquoi = peut_partir()
    if not ok: return False, pourquoi
    texte, quoi = demande(cle, fichier); avant, _ = forfait()
    r = subprocess.run(commande(texte), capture_output=True, text=True, timeout=600, cwd=DOS if os.path.isdir(DOS) else None)
    try: sortie = json.loads(r.stdout)
    except ValueError: return False, "Réponse illisible de Claude Code : " + (r.stderr or r.stdout)[-300:]
    tok, delta = compter(cle, sortie, avant)
    if sortie.get("is_error"): return False, "Claude Code a refusé ou planté : " + str(sortie.get("result", ""))[:300]
    try: prop = extraire_json(sortie.get("result", ""))
    except ValueError: return False, "L'agent n'a pas répondu au bon format. Réponse gardée dans l'historique."
    os.makedirs(AVAL, exist_ok=True)
    ecrire_json(os.path.join(AVAL, f"{int(time.time())}-{cle}.json"),
                {"id": uuid.uuid4().hex[:8], "agent": cle, "t": int(time.time()), "source": fichier, "quoi": quoi, "prop": prop, "tokens": tok, "session_pct": delta})
    return True, f"{AGENTS[cle]['ic']} {AGENTS[cle]['nom']} a fini · {tok:,} tokens · ~{delta} % de session".replace(",", " ")


def propositions():
    out = []
    for f in sorted(glob.glob(os.path.join(AVAL, "*.json")), reverse=True):
        d = lire_json(f, None)
        if d: d["_f"] = f; out.append(d)
    return out


def resume(p):
    pr = p["prop"]
    if p["agent"] == "cartes": c = pr.get("cartes", []); return f"{len(c)} cartes · « {c[0]['q'][:60]} »…" if c else "aucune carte"
    if p["agent"] == "coach": return pr.get("titre", "Plan du jour") + f" · {len(pr.get('etapes', []))} étapes"
    if p["agent"] == "video":
        if pr.get("mode") == "demo": return f"{pr.get('titre', 'Vidéo')} · 🎞️ démo auto de {len(pr.get('clips', []))} clips · intro {pr.get('intro', {}).get('modele', '?')}"
        return f"{pr.get('titre', 'Vidéo')} · 🎥 {len(pr.get('plan', []))} parties à filmer · intro {pr.get('intro', {}).get('modele', '?')}"
    return f"{os.path.basename(p.get('source') or '')} · {len(pr.get('corrections', []))} corrections, {len(pr.get('conseils', []))} conseils"


def accepter(p, paquet=None):
    pr = p["prop"]
    if p["agent"] == "cartes":
        R = module("revisions_eq", "Revisions.py"); e = R.Etat(); n = 0
        for c in pr.get("cartes", []):
            if c.get("q") and c.get("a") and e.ajouter(paquet or "perso", c["q"], c["a"]): n += 1
        msg = f"🃏 {n} carte(s) ajoutée(s) à tes Révisions (« {paquet or 'perso'} »)"
    elif p["agent"] == "coach":
        lignes = [f"# 🎯 {pr.get('titre', 'Plan du jour')}", ""]
        for s in pr.get("etapes", []): lignes.append(f"- [ ] {s.get('quoi', '')} ~{s.get('duree_min', 20)}m  <!-- {s.get('pourquoi', '')} -->")
        if pr.get("conseil"): lignes += ["", f"> {pr['conseil']}"]
        lignes += ["", "_proposé par l'agent Coach cyber_"]
        ch = os.path.join(NOTES, dt.datetime.now().strftime("%Y-%m-%d_%Hh%M%S") + ".md"); open(ch, "w", encoding="utf-8").write("\n".join(lignes) + "\n")
        msg = "🎯 Plan du jour gardé dans tes Notes"
    elif p["agent"] == "video":
        it = pr.get("intro", {}); demo = pr.get("mode") == "demo" and pr.get("clips")
        lignes = [f"# 🎬 {pr.get('titre', 'Ma vidéo')}", "", f"> {pr.get('accroche', '')}", ""]
        if demo:
            lignes.append("## Démo automatique (clips) + voix off")
            for c in pr.get("clips", []): lignes.append(f"- **{c.get('nom', '')}** · 🎙 {c.get('voix', '')}")
        else:
            lignes.append("## Plan à filmer")
            for s in pr.get("plan", []): lignes.append(f"- [ ] **{s.get('partie', '')}** · {s.get('quoi', '')} ~{s.get('duree_s', 20)}s · _{s.get('outil', '')}_")
        lignes += ["", f"## Intro : {it.get('modele', 'glitch')} · « {it.get('titre', '')} » · {it.get('palette', '')}", "", "## Description", pr.get("description", ""),
                   "", " ".join("#" + re.sub(r"\W+", "", x) for x in pr.get("tags", [])), "", "_proposé par l'agent Vidéo_"]
        ch = os.path.join(NOTES, dt.datetime.now().strftime("%Y-%m-%d_%Hh%M%S") + ".md"); open(ch, "w", encoding="utf-8").write("\n".join(lignes) + "\n")
        M = module("modeles_eq", os.path.join("intros", "modeles.py")); sc = M.charger_modele(it.get("modele", "glitch"), it.get("titre"), it.get("sous"))
        if it.get("palette"): sc["palette"] = it["palette"]
        sce = os.path.expanduser(f"~/.cache/intros-sica/scene-agent-{int(time.time())}.json"); ecrire_json(sce, sc)
        if demo:
            fic = clips_fichiers(); fs = [fic[c["nom"]] for c in pr["clips"] if c.get("nom") in fic]
            if not fs: raise ValueError("aucun des clips proposés n'existe")
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "monter", sce, pr.get("titre", "video-agent")] + fs, start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=open(os.path.join(DOS, "monter.log"), "w"))
            msg = f"🎬 Voix off dans tes Notes · intro en préparation, puis la démo ({len(fs)} clips) se joue et s'enregistre. Super+Alt+Échap = arrêter"
        else:
            subprocess.Popen([sys.executable, os.path.join(ICI, "intros", "Studio.py"), "generer", "--scene", sce], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            msg = "🎬 Plan gardé dans tes Notes · l'intro se fabrique (une fenêtre de progression s'ouvre)"
    else:
        os.makedirs(RELUS, exist_ok=True); base = os.path.splitext(os.path.basename(p.get("source") or "document"))[0]
        ch = os.path.join(RELUS, f"{base} (relu {dt.date.today():%d-%m}).md")
        txt = pr.get("corrige", "") + "\n\n---\n## Corrections\n" + "\n".join("- " + c for c in pr.get("corrections", [])) + "\n\n## Conseils\n" + "\n".join("- " + c for c in pr.get("conseils", []))
        open(ch, "w", encoding="utf-8").write(txt); msg = f"✉️ Copie relue gardée : {ch.replace(os.path.expanduser('~'), '~')}"
    os.remove(p["_f"]); return msg


def refuser(p): os.remove(p["_f"])


# ───────────── fenêtre ─────────────
CSS = b"""
window { background-color: rgba(24, 21, 34, 0.97); }
label { color: #ece9f5; }
.titre { font-size: 20px; font-weight: 800; }
.lab { color: #a29cb8; font-size: 11.5px; font-weight: bold; letter-spacing: 1px; }
.sous { color: #a29cb8; font-size: 12px; }
.ag { background-color: alpha(white, 0.05); border: 1px solid alpha(#c678dd, 0.25); border-radius: 8px; }
.ic { background-color: alpha(#c678dd, 0.2); border-radius: 6px; min-width: 36px; min-height: 36px; font-size: 19px; }
.prop { background-color: alpha(white, 0.08); border-radius: 6px; }
.forfait { background-color: alpha(white, 0.08); border-radius: 8px; }
.mono { font-family: monospace; }
button { background-image: none; background-color: alpha(white, 0.07); color: #ece9f5; border: 1px solid alpha(white, 0.14); border-radius: 4px; box-shadow: none; text-shadow: none; padding: 5px 11px; }
button:hover { background-color: alpha(#c678dd, 0.25); }
button.go { background-color: #c678dd; border-color: #c678dd; } button.go label { color: #1b1029; font-weight: bold; }
.ok { color: #a6e3a1; } .ko { color: #f38ba8; } .attente { color: #f9e2af; }
textview, textview text { background-color: alpha(black, 0.25); color: #ece9f5; }
"""


def carres(p, n=20, c="#f9e2af"):
    k = 0 if p is None else max(0, min(n, round(n * p / 100)))
    return f"<span font_family='monospace' foreground='{c}'>{'▰' * k}</span><span font_family='monospace' foreground='#5a5470'>{'▱' * (n - k)}</span>"


def fenetre():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("equipe")
    try: import CouleurCava; css = CouleurCava.teinter(CSS)
    except Exception: css = CSS
    p = Gtk.CssProvider(); p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    V = Gtk.Orientation.VERTICAL
    w = Gtk.Window(title="Équipe Sica"); w.set_default_size(900, 760)
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.connect("destroy", Gtk.main_quit)
    w.connect("key-press-event", lambda _w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); w.add(sc)
    corps = Gtk.Box(orientation=V, spacing=12); corps.set_border_width(18); sc.add(corps)
    etat = {"occupe": None, "msg": ""}

    def cls(x, *c):
        for k in c:
            if k: x.get_style_context().add_class(k)
        return x

    def L(t, *c, wrap=False, markup=False):
        l = cls(Gtk.Label(xalign=0), *c); l.set_line_wrap(wrap)
        (l.set_markup if markup else l.set_text)(t); return l

    def choisir_fichier(titre, depart):
        d = Gtk.FileChooserDialog(title=titre, transient_for=w, action=Gtk.FileChooserAction.OPEN)
        d.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Choisir", Gtk.ResponseType.OK)
        f = Gtk.FileFilter(); f.set_name("Texte (.md, .txt)"); f.add_pattern("*.md"); f.add_pattern("*.txt"); d.add_filter(f)
        if os.path.isdir(depart): d.set_current_folder(depart)
        r = d.run(); ch = d.get_filename() if r == Gtk.ResponseType.OK else None; d.destroy(); return ch

    def confirmer(cle, fichier):
        texte, quoi = demande(cle, fichier)
        m = Gtk.MessageDialog(transient_for=w, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.OK_CANCEL,
                              text=f"Lancer {AGENTS[cle]['ic']} {AGENTS[cle]['nom']} ?")
        m.format_secondary_text(f"Il reçoit : {quoi} (~{len(texte) // 4:,} tokens envoyés).\nModèle : {MODELE} · aucun outil · rien n'est modifié sans ton ✓.\n"
                                f"Ça consomme ton forfait Claude (souvent 1 à 3 % de la session).".replace(",", " "))
        r = m.run(); m.destroy(); return r == Gtk.ResponseType.OK

    def demarrer(cle):
        if etat["occupe"]: return
        fichier = None
        if AGENTS[cle]["fichier"]:
            fichier = choisir_fichier("Quel cours ?" if cle == "cartes" else "Quel document relire ?", COURS[0] if cle == "cartes" else os.path.expanduser("~/Documents"))
            if not fichier: return
        if AGENTS[cle].get("question"):
            dl = Gtk.Dialog(title="🎬 Ta vidéo", transient_for=w, modal=True); dl.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Continuer", Gtk.ResponseType.OK)
            bx = dl.get_content_area(); bx.set_border_width(12); bx.set_spacing(6)
            bx.pack_start(Gtk.Label(label="De quoi parle ta vidéo ? (ex. « présenter ma config Hyprland en 2 min », « teaser 30 s de ma marque SICA »)", xalign=0, wrap=True), False, False, 0)
            en = Gtk.Entry(); en.set_activates_default(True); en.set_width_chars(60); bx.pack_start(en, False, False, 0)
            dl.set_default_response(Gtk.ResponseType.OK); dl.show_all(); r = dl.run(); fichier = en.get_text().strip(); dl.destroy()
            if r != Gtk.ResponseType.OK or not fichier: return
        ok, pourquoi = peut_partir()
        if not ok: etat["msg"] = "⛔ " + pourquoi; construire(); return
        if not confirmer(cle, fichier): return
        etat["occupe"] = cle; etat["msg"] = f"⏳ {AGENTS[cle]['ic']} {AGENTS[cle]['nom']} travaille… (tu peux faire autre chose)"; construire()
        def fil():
            try: ok, msg = lancer(cle, fichier)
            except Exception as e: ok, msg = False, f"Erreur : {e}"
            GLib.idle_add(fini, ok, msg)
        threading.Thread(target=fil, daemon=True).start()

    def fini(ok, msg):
        etat["occupe"] = None; etat["msg"] = ("✅ " if ok else "⚠️ ") + msg; construire()
        subprocess.Popen(["notify-send", "-a", "Équipe Sica", "🤖 Équipe", msg]); return False

    def voir(p):
        d = Gtk.Dialog(title=f"{AGENTS[p['agent']]['ic']} {AGENTS[p['agent']]['nom']}", transient_for=w, modal=True)
        d.set_default_size(640, 520); d.add_buttons("Fermer", Gtk.ResponseType.CLOSE)
        tv = Gtk.TextView(); tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR); tv.set_editable(False); tv.set_left_margin(10); tv.set_top_margin(10)
        pr = p["prop"]
        if p["agent"] == "cartes": t = "\n\n".join(f"❓ {c.get('q')}\n💡 {c.get('a')}" for c in pr.get("cartes", []))
        elif p["agent"] == "coach": t = pr.get("titre", "") + "\n\n" + "\n".join(f"☐ {s.get('quoi')} ({s.get('duree_min', '?')} min)\n   ↳ {s.get('pourquoi', '')}" for s in pr.get("etapes", [])) + ("\n\n💬 " + pr.get("conseil", "") if pr.get("conseil") else "")
        elif p["agent"] == "video":
            it = pr.get("intro", {})
            corps_v = ("🎞️ DÉMO AUTOMATIQUE (se joue et s'enregistre seule)\n" + "\n".join(f"▸ {c.get('nom')}\n   🎙 {c.get('voix')}" for c in pr.get("clips", []))) if pr.get("mode") == "demo" \
                else ("🎥 PLAN À FILMER\n" + "\n".join(f"☐ {s.get('partie')} · {s.get('quoi')} ({s.get('duree_s')} s)\n   ↳ {s.get('outil')}" for s in pr.get("plan", [])))
            t = (f"🎬 {pr.get('titre', '')}\n💬 {pr.get('accroche', '')}\n\n" + corps_v
                 + f"\n\nINTRO : {it.get('modele')} · « {it.get('titre')} » · {it.get('sous', '')} · palette {it.get('palette')}\n\nDESCRIPTION\n{pr.get('description', '')}\n\n" + " ".join("#" + x for x in pr.get("tags", [])))
        else: t = "CORRECTIONS\n" + "\n".join("• " + c for c in pr.get("corrections", [])) + "\n\nCONSEILS\n" + "\n".join("• " + c for c in pr.get("conseils", [])) + "\n\nTEXTE CORRIGÉ\n" + pr.get("corrige", "")
        tv.get_buffer().set_text(t); s2 = Gtk.ScrolledWindow(); s2.add(tv); d.get_content_area().pack_start(s2, True, True, 0)
        d.show_all(); d.run(); d.destroy()

    def garder(p):
        paquet = None
        if p["agent"] == "cartes":
            R = module("revisions_eq", "Revisions.py"); paquets = sorted({c["paquet"] for c in R.Etat().cartes()} | {"perso"})
            dl = Gtk.Dialog(title="Dans quel paquet ?", transient_for=w, modal=True); dl.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Ajouter", Gtk.ResponseType.OK)
            cb = Gtk.ComboBoxText()
            for x in paquets: cb.append_text(x)
            cb.set_active(paquets.index("perso")); dl.get_content_area().set_border_width(12); dl.get_content_area().pack_start(cb, False, False, 0); dl.show_all()
            r = dl.run(); paquet = cb.get_active_text(); dl.destroy()
            if r != Gtk.ResponseType.OK: return
        try: etat["msg"] = "✅ " + accepter(p, paquet)
        except Exception as e: etat["msg"] = f"⚠️ {e}"
        construire()

    def construire():
        for c in corps.get_children(): corps.remove(c)
        h = Gtk.Box(spacing=10); h.pack_start(L("🤖  Équipe Sica", "titre"), False, False, 0)
        h.pack_start(L(f"⏳ {AGENTS[etat['occupe']]['nom']} travaille" if etat["occupe"] else "aucun agent en cours", "attente" if etat["occupe"] else "sous"), False, False, 6)
        bx = Gtk.Button(label="✕"); bx.connect("clicked", lambda *_: Gtk.main_quit()); h.pack_end(bx, False, False, 0)
        ba = Gtk.Button(label="❓"); ba.set_tooltip_text(__doc__.split("\n", 1)[1].strip()); h.pack_end(ba, False, False, 0)
        corps.pack_start(h, False, False, 0)
        # forfait
        s, sem = forfait(); part = part_du_jour(); pl = reglages()["plafond"]
        f = cls(Gtk.EventBox(), "forfait"); fb = Gtk.Box(orientation=V, spacing=2); fb.set_border_width(10); f.add(fb)
        for nom, val, coul, fin in (("Session ", s, "#f9e2af", f"{round(s) if s is not None else '—'} %"), ("Semaine ", sem, "#a6e3a1", f"{round(sem) if sem is not None else '—'} %"),
                                    ("Agents  ", 100 * part / pl if pl else 0, "#e5b8f2", f"~{part} % de session aujourd'hui · plafond {pl} %")):
            fb.pack_start(L(f"<span font_family='monospace'>{nom}</span> {carres(val, c=coul)}  {fin}", markup=True), False, False, 0)
        corps.pack_start(f, False, False, 0)
        if etat["msg"]: corps.pack_start(L(etat["msg"], "ok" if etat["msg"].startswith("✅") else "ko" if etat["msg"][:1] in "⚠⛔" else "attente", wrap=True), False, False, 0)
        # agents
        hist = lire_json(HIST, [])
        g = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True); corps.pack_start(g, False, False, 0)
        for i, (cle, a) in enumerate(AGENTS.items()):
            e = cls(Gtk.EventBox(), "ag"); b = Gtk.Box(orientation=V, spacing=6); b.set_border_width(12); e.add(b)
            t = Gtk.Box(spacing=8); t.pack_start(cls(Gtk.Label(label=a["ic"]), "ic"), False, False, 0)
            tt = Gtk.Box(orientation=V); tt.pack_start(L(f"<b>{a['nom']}</b>", markup=True), False, False, 0); tt.pack_start(L(a["role"], "sous", wrap=True), False, False, 0)
            t.pack_start(tt, True, True, 0); b.pack_start(t, False, False, 0)
            b.pack_start(L(f"• lit : {a['lit']}\n• propose : {a['propose']}\n• aucun outil · rien sans ton ✓", "sous", wrap=True), False, False, 0)
            der = [x for x in hist if x["agent"] == cle]
            b.pack_start(L(f"dernier passage : {dt.datetime.fromtimestamp(der[-1]['t']):%d/%m %H:%M} · {der[-1]['tokens']:,} tokens · ~{der[-1]['session_pct']} %".replace(",", " ") if der else "jamais lancé", "sous", "mono"), False, False, 0)
            bt = cls(Gtk.Button(label="▶ Décrire ma vidéo" if a.get("question") else "▶ Lancer" if not a["fichier"] else ("▶ Choisir un cours" if cle == "cartes" else "▶ Choisir un document")), "go")
            bt.set_sensitive(etat["occupe"] is None); bt.connect("clicked", lambda _b, k=cle: demarrer(k)); b.pack_start(bt, False, False, 0)
            g.attach(e, i % 2, i // 2, 1, 1)
        # à valider
        props = propositions()
        corps.pack_start(L(f"📥  À VALIDER · {len(props)}", "lab"), False, False, 4)
        if not props: corps.pack_start(L("Rien pour l'instant : lance un agent, sa proposition arrivera ici.", "sous"), False, False, 0)
        for pp in props:
            e = cls(Gtk.EventBox(), "prop"); r = Gtk.Box(spacing=8); r.set_border_width(8); e.add(r)
            r.pack_start(Gtk.Label(label=AGENTS[pp["agent"]]["ic"]), False, False, 0)
            r.pack_start(L(f"<b>{AGENTS[pp['agent']]['nom']}</b> · {GLib.markup_escape_text(resume(pp))}  <span foreground='#a29cb8'>({dt.datetime.fromtimestamp(pp['t']):%d/%m %H:%M})</span>", markup=True, wrap=True), True, True, 0)
            bs = Gtk.Box(spacing=4)
            for lab, fn, c in (("👁 Voir", voir, ""), ("✓ Garder", garder, "go"), ("✕", lambda x: (refuser(x), construire()), "")):
                b2 = cls(Gtk.Button(label=lab), c); b2.connect("clicked", lambda _b, fn=fn, x=pp: fn(x)); bs.pack_start(b2, False, False, 0)
            r.pack_end(bs, False, False, 0); corps.pack_start(e, False, False, 0)
        corps.pack_start(L("Règles : rien d'automatique · aucun outil pour les agents · refus au-delà de 80 % de session ou du plafond du jour · "
                           "tout est compté dans ✳ Claude → Détailler → Par agent · tes cartes Anki ne sont jamais touchées.", "sous", wrap=True), False, False, 8)
        corps.show_all()

    construire(); w.show_all(); Gtk.main()


def monter(scene, titre, clips):
    """intro du Studio → démo des clips (enregistrée par Demo.sh) → intro collée devant : « … avec intro.mp4 »"""
    notif = lambda t, c="": subprocess.run(["notify-send", "-a", "Équipe Sica", t, c])
    sys.path.insert(0, os.path.join(ICI, "intros")); import moteur as Mo      # import normal : le rendu en parallèle (multiprocessing) doit pouvoir retrouver le module
    sc = lire_json(scene, {}); intro = Mo.nom_sortie(sc, "pc"); notif("🎬 Intro en préparation…", "la démo démarre juste après")
    ok_intro = Mo.rendre(sc, "pc", intro)
    t0 = time.time(); notif("🎬 La démo commence", f"{len(clips)} clips · Super+Alt+Échap = arrêter")
    subprocess.run([os.path.join(ICI, "demos", "Demo.sh"), titre] + clips)
    vids = [f for f in glob.glob(os.path.expanduser("~/Videos/Demos/**/*.mp4"), recursive=True) if os.path.getmtime(f) > t0 and "avec intro" not in f]
    if not vids: notif("🎬 Démo finie", "pas d'enregistrement (option « Enregistrer » coupée dans Super+Alt+Z ?)"); return
    demo = max(vids, key=os.path.getmtime)
    if not ok_intro: notif("🎬 Démo enregistrée (sans intro)", demo); return
    def a_du_son(f): return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip())
    def taille(f):
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip()
        return tuple(int(x) for x in o.split(",")[:2]) if o else (1920, 1080)
    W, H = taille(demo); sortie = demo[:-4] + " avec intro.mp4"; cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", intro, "-i", demo]
    entrees = []
    for i, f in enumerate((intro, demo)):
        if a_du_son(f): entrees.append(f"[{i}:a]aresample=48000[a{i}]")
        else: cmd += ["-f", "lavfi", "-t", "0.1", "-i", "anullsrc=r=48000:cl=stereo"]; entrees.append(None)
    filtre = []; k = 2
    for i in (0, 1):
        filtre.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v{i}]")
        if entrees[i]: filtre.append(entrees[i])
        else: filtre.append(f"[{k}:a]apad,atrim=0:{float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', (intro, demo)[i]], capture_output=True, text=True).stdout.strip() or 1)}[a{i}]"); k += 1
    filtre.append("[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    r = subprocess.run(cmd + ["-filter_complex", ";".join(filtre), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", sortie], capture_output=True, text=True)
    if r.returncode == 0 and os.path.exists(sortie):
        notif("🎬 Vidéo prête, avec l'intro", sortie.replace(os.path.expanduser("~"), "~")); subprocess.Popen(["xdg-open", sortie], start_new_session=True)
    else: notif("🎬 Démo enregistrée, intro à coller à la main", r.stderr[-200:])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "monter": monter(a[1], a[2], a[3:]); sys.exit(0)
    if a and a[0] == "essai":
        cle = a[1] if len(a) > 1 else "coach"; texte, quoi = demande(cle, a[2] if len(a) > 2 else None)
        print(f"Agent : {cle} · reçoit : {quoi} · ~{len(texte) // 4} tokens\nCommande : claude -p <texte> " + " ".join(commande("")[3:]))
        print("─" * 60); print(texte[:1500] + ("…" if len(texte) > 1500 else ""))
        ok, pourquoi = peut_partir(); print("─" * 60); print("Peut partir :", "oui" if ok else "non · " + pourquoi)
    elif a and a[0] in ("-h", "--help"): print(__doc__)
    else: fenetre()
