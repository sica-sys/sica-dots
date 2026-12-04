#!/usr/bin/env python3
"""⬇️ Télécharger une vidéo ou une playlist (yt-dlp), dans UNE fenêtre : lien → aperçu → format → téléchargements en cours.
   Telecharger.py            → ouvre la fenêtre (le lien copié est collé tout seul)
   Telecharger.py LIEN       → ouvre la fenêtre avec ce lien
Une seule fenêtre à la fois (2e lancement = elle revient devant). Fermer pendant un téléchargement : la fenêtre se cache,
le téléchargement continue et une notification dit « Terminé ».
Fichiers : ~/Videos/Téléchargements (une playlist = un sous-dossier, vidéos numérotées). Mêmes formats que l'ancien menu :
vidéo ≤ 1080p mp4 · légère 720p mp4 · audio mp3 + pochette carrée · vidéo + sous-titres fr/en (mkv).
Historique des 12 derniers : ~/.local/share/telecharger/historique.json. N'utilise cet outil que pour des vidéos que tu as le droit de télécharger."""
import os, sys, re, json, time, signal, shutil, threading, subprocess, urllib.request, hashlib

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.environ.get("TELECHARGER_DOSSIER", os.path.expanduser("~/Videos/Téléchargements"))
DATA = os.path.expanduser("~/.local/share/telecharger"); HIST = os.path.join(DATA, "historique.json")
CACHE = os.path.expanduser("~/.cache/telecharger")
MAX_LISTE = 300

FORMATS = [  # clé, icône, nom, détail, options yt-dlp
    ("video1080", "🎬", "Vidéo", "jusqu'à 1080p · mp4", ["-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4"]),
    ("video720", "📱", "Légère", "720p · mp4", ["-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4"]),
    ("audio", "🎵", "Audio", "mp3 + pochette", ["-x", "--audio-format", "mp3", "--audio-quality", "0", "--embed-metadata", "--embed-thumbnail",
                                              "--convert-thumbnails", "jpg", "--ppa",
                                              "ThumbnailsConvertor+FFmpeg_o:-c:v mjpeg -vf crop=\"'if(gt(ih,iw),iw,ih)':'if(gt(iw,ih),ih,iw)'\""]),
    ("soustitres", "💬", "Sous-titres", "vidéo + .srt fr/en", ["-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mkv",
                                                              "--write-subs", "--write-auto-subs", "--sub-langs", "fr.*,en.*", "--embed-subs"]),
]

CSS = """
window { background-color: #171a24; }
label.lab { color: #8f99b0; font-size: 10.5px; font-weight: 800; letter-spacing: 1px; }
label.titre { color: #e8ecf4; font-size: 16px; font-weight: bold; }
label.sous, label.doux { color: #8f99b0; font-size: 12px; }
label.or { color: #f2c06b; font-weight: bold; }
entry { border-radius: 4px; padding: 8px 10px; border: 1px solid alpha(white, 0.14); background-color: #101219; color: #e8ecf4; font-family: monospace; }
entry:focus { border-color: #c678dd; }
button { border-radius: 4px; padding: 6px 12px; background-image: none; box-shadow: none; }
button.go { background-color: #c678dd; border-color: #c678dd; }
button.go label { color: #1b1029; font-weight: bold; }
button.go:disabled { opacity: 0.45; }
button.format { padding: 10px 6px; border: 1px solid alpha(white, 0.12); background-color: #1e2230; }
button.format.on { border-color: #c678dd; background-color: alpha(#c678dd, 0.20); }
button.lien { border: none; background-color: transparent; padding: 0 2px; }
button.lien label { color: #8f99b0; text-decoration-line: underline; font-size: 11.5px; }
.apercu { background-color: #1e2230; border-radius: 4px; padding: 10px; }
.vignette { background-color: #101219; border-radius: 3px; }
.ligne-dl { border: 1px solid alpha(white, 0.10); border-radius: 4px; padding: 8px 10px; }
label.barre { font-family: monospace; font-size: 13px; }
label.info { font-family: monospace; font-size: 11px; color: #8f99b0; }
label.ok { color: #a6e3a1; } label.ko { color: #ff6b7a; }
button.petit { padding: 2px 8px; }
checkbutton label { color: #e8ecf4; }
"""


def ytd():
    return shutil.which("yt-dlp") or (os.path.expanduser("~/.local/bin/yt-dlp") if os.path.exists(os.path.expanduser("~/.local/bin/yt-dlp")) else "")


def est_lien(t): return bool(re.match(r"^https?://\S+$", t.strip()))
def est_playlist(u): return any(x in u for x in ("list=", "/playlist", "/sets/"))
def a_une_video(u): return any(x in u for x in ("watch?v=", "youtu.be/", "&v="))


def hms(s):
    try: s = int(float(s))
    except (TypeError, ValueError): return ""
    h, r = divmod(s, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def presse_papier():
    try: t = subprocess.run(["wl-paste", "-n"], capture_output=True, text=True, timeout=2).stdout.strip()
    except Exception: return ""
    return t if est_lien(t) else ""


def infos(url, liste):
    """→ dict : titre, chaine, duree, vignette, entrees [(titre, durée)] (playlist) — ou {"erreur": …}"""
    y = ytd()
    if not y: return {"erreur": "yt-dlp n'est pas installé : clique « ⟳ Mettre à jour » en bas."}
    cmd = [y, "-J", "--no-warnings"] + (["--flat-playlist", "--playlist-end", str(MAX_LISTE)] if liste else ["--no-playlist"]) + [url]
    try: r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired: return {"erreur": "Le site met trop de temps à répondre."}
    if r.returncode != 0 or not r.stdout.strip():
        der = (r.stderr.strip().splitlines() or ["lien illisible"])[-1].replace("ERROR: ", "")
        return {"erreur": f"Impossible de lire ce lien : {der[:160]}\nSi le lien marche dans le navigateur : « ⟳ Mettre à jour » en bas."}
    d = json.loads(r.stdout)
    vig = d.get("thumbnail") or next((t.get("url") for t in reversed(d.get("thumbnails") or []) if t.get("url")), "")
    ent = [(e.get("title") or "?", e.get("duration")) for e in (d.get("entries") or []) if e]
    if liste and not vig and d.get("entries"):
        e0 = d["entries"][0] or {}; vig = next((t.get("url") for t in reversed(e0.get("thumbnails") or []) if t.get("url")), "")
    return {"titre": d.get("title") or "?", "chaine": d.get("channel") or d.get("uploader") or "", "duree": d.get("duration"),
            "vignette": vig, "entrees": ent, "id": d.get("id") or hashlib.md5(url.encode()).hexdigest()[:10]}


def vignette(url, ident):
    if not url: return ""
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, re.sub(r"\W", "_", ident) + ".img")
    if not os.path.exists(f):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as r, open(f, "wb") as o: o.write(r.read())
        except Exception: return ""
    return f


def historique():
    try: return json.load(open(HIST))
    except Exception: return []


def noter_historique(e):
    h = [e] + [x for x in historique() if x.get("fichier") != e.get("fichier")]
    os.makedirs(DATA, exist_ok=True); json.dump(h[:12], open(HIST, "w"), ensure_ascii=False)


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Téléchargement", "-h", "string:x-canonical-private-synchronous:ytdl", t, c])


def main():
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0"); gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Gio
    GLib.set_prgname("telecharger-sica")
    try: import CouleurCava; css = CouleurCava.teinter(CSS)
    except Exception: css = CSS
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL

    app = Gtk.Application(application_id="fr.sica.telecharger", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
    S = {"win": None, "info": None, "url": "", "format": "video1080", "dossier": OUT, "file": [], "actif": None, "minuteur": 0, "jeton": 0}

    def cls(w, *c):
        for x in c: w.get_style_context().add_class(x)
        return w

    def lbl(t="", *c, wrap=False):
        l = Gtk.Label(label=t, xalign=0); l.set_line_wrap(wrap)
        if not wrap: l.set_ellipsize(3)
        return cls(l, *c)

    def construire():
        p = Gtk.CssProvider(); p.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        win = Gtk.ApplicationWindow(application=app, title="⬇️ Télécharger une vidéo"); win.set_default_size(880, 780); S["win"] = win
        hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("⬇️ Télécharger une vidéo"); hb.set_subtitle("YouTube et la plupart des sites vidéo")
        ba = Gtk.Button(label="❓"); ba.set_tooltip_text("Comment ça marche ?"); ba.set_no_show_all(True); ba.connect("clicked", lambda *_: aide()); hb.pack_start(ba); win.set_titlebar(hb)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        racine = Gtk.Box(orientation=V); win.add(racine); racine.pack_start(sc, True, True, 0)
        b = Gtk.Box(orientation=V, spacing=14); b.set_border_width(16); sc.add(b)

        # ── lien
        b.pack_start(lbl("LIEN", "lab"), False, False, 0)
        l = Gtk.Box(spacing=6); b.pack_start(l, False, False, 0)
        S["entree"] = e = Gtk.Entry(); e.set_placeholder_text("Colle un lien YouTube (ou d'un autre site vidéo)…"); l.pack_start(e, True, True, 0)
        bc = Gtk.Button(label="📋 Coller"); bc.connect("clicked", lambda *_: e.set_text(presse_papier() or e.get_text())); l.pack_start(bc, False, False, 0)
        e.connect("changed", lambda *_: lien_change())

        # ── aperçu
        b.pack_start(lbl("APERÇU", "lab"), False, False, 0)
        ap = cls(Gtk.Box(spacing=14), "apercu"); b.pack_start(ap, False, False, 0)
        S["img"] = Gtk.Image(); cadre = cls(Gtk.EventBox(), "vignette"); cadre.set_size_request(200, 112); cadre.add(S["img"]); ap.pack_start(cadre, False, False, 0)
        col = Gtk.Box(orientation=V, spacing=4); ap.pack_start(col, True, True, 0)
        S["t"] = lbl("Colle un lien pour voir la vidéo ici.", "titre", wrap=True); S["s"] = lbl("", "sous", wrap=True)
        col.pack_start(S["t"], False, False, 0); col.pack_start(S["s"], False, False, 0)
        S["seule"] = Gtk.CheckButton(label="Seulement la vidéo du lien (sans la playlist)"); S["seule"].connect("toggled", lambda *_: maj_bouton())
        col.pack_start(S["seule"], False, False, 0)
        lb = Gtk.Box(spacing=8); col.pack_start(lb, False, False, 0); S["liens"] = lb
        for t, v in (("tout cocher", True), ("tout décocher", False)):
            x = cls(Gtk.Button(label=t), "lien"); x.connect("clicked", lambda _b, v=v: [c.set_active(v) for c in S["cases"]]); lb.pack_start(x, False, False, 0)
        S["liste_sc"] = ls = Gtk.ScrolledWindow(); ls.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); ls.set_min_content_height(150)
        S["liste"] = Gtk.Box(orientation=V, spacing=2); ls.add(S["liste"]); col.pack_start(ls, True, True, 0); S["cases"] = []

        # ── format
        b.pack_start(lbl("FORMAT", "lab"), False, False, 0)
        fg = Gtk.Box(spacing=6, homogeneous=True); b.pack_start(fg, False, False, 0); S["fb"] = {}
        for cle, ic, nom, det, _o in FORMATS:
            x = cls(Gtk.Button(), "format"); bx = Gtk.Box(orientation=V); x.add(bx)
            bx.pack_start(Gtk.Label(label=f"{ic} {nom}"), False, False, 0); bx.pack_start(cls(Gtk.Label(label=det), "doux"), False, False, 0)
            x.connect("clicked", lambda _b, k=cle: choisir_format(k)); fg.pack_start(x, True, True, 0); S["fb"][cle] = x

        # ── dossier + télécharger
        d = Gtk.Box(spacing=8); b.pack_start(d, False, False, 0)
        S["dos"] = lbl("", "doux"); d.pack_start(S["dos"], True, True, 0)
        bd = Gtk.Button(label="Changer…"); bd.connect("clicked", lambda *_: changer_dossier()); d.pack_start(bd, False, False, 0)
        S["go"] = cls(Gtk.Button(label="⬇️ Télécharger"), "go"); S["go"].connect("clicked", lambda *_: telecharger()); d.pack_start(S["go"], False, False, 0)

        # ── téléchargements
        b.pack_start(lbl("TÉLÉCHARGEMENTS", "lab"), False, False, 0)
        S["dl"] = Gtk.Box(orientation=V, spacing=8); b.pack_start(S["dl"], False, False, 0)
        for h in historique()[:6]: ligne_finie(h)

        # ── pied
        pied = Gtk.Box(spacing=10); pied.set_border_width(8); racine.pack_start(Gtk.Separator(), False, False, 0); racine.pack_start(pied, False, False, 0)
        S["ver"] = lbl("yt-dlp …", "doux"); pied.pack_start(S["ver"], False, False, 0)
        bm = Gtk.Button(label="⟳ Mettre à jour"); bm.connect("clicked", lambda w: mettre_a_jour(w)); pied.pack_start(bm, False, False, 0)
        bo = Gtk.Button(label="📂 Dossier"); bo.connect("clicked", lambda *_: (os.makedirs(OUT, exist_ok=True), subprocess.Popen(["xdg-open", OUT]))); pied.pack_start(bo, False, False, 0)
        pied.pack_end(lbl("Échap ou ✕ = fermer · les téléchargements continuent en fond", "doux"), False, False, 0)
        threading.Thread(target=lambda: GLib.idle_add(S["ver"].set_text, "yt-dlp " + (subprocess.run([ytd(), "--version"], capture_output=True, text=True).stdout.strip() if ytd() else "absent")), daemon=True).start()

        win.connect("delete-event", fermer)
        win.connect("key-press-event", lambda _w, ev: (fermer(), True)[1] if ev.keyval == Gdk.KEY_Escape else False)
        choisir_format(S["format"]); maj_apercu(None); win.show_all(); apercu_visible(False)

    # ───── aperçu
    def apercu_visible(liste):
        for k in ("seule", "liens", "liste_sc"): S[k].set_visible(liste)
        if liste: S["seule"].set_visible(a_une_video(S["url"]))

    def lien_change():
        S["jeton"] += 1; j = S["jeton"]
        if S["minuteur"]: GLib.source_remove(S["minuteur"]); S["minuteur"] = 0
        u = S["entree"].get_text().strip()
        if not est_lien(u): S["url"] = ""; S["info"] = None; maj_apercu(None); return
        S["minuteur"] = GLib.timeout_add(500, lambda: (lire(u, j), False)[1])

    def lire(u, j):
        S["minuteur"] = 0; S["url"] = u; S["info"] = None
        S["t"].set_text("🔎 Lecture du lien…"); S["s"].set_text("quelques secondes"); S["img"].clear(); apercu_visible(False); maj_bouton()
        def tache():
            i = infos(u, est_playlist(u)); v = vignette(i.get("vignette", ""), i.get("id", "x")) if "erreur" not in i else ""
            GLib.idle_add(lambda: j == S["jeton"] and maj_apercu(i, v))
        threading.Thread(target=tache, daemon=True).start()

    def maj_apercu(i, v=""):
        for c in S["liste"].get_children(): c.destroy()
        S["cases"] = []
        if i is None:
            S["t"].set_text("Colle un lien pour voir la vidéo ici."); S["s"].set_text("Astuce : copie le lien dans ton navigateur avant d'ouvrir cette fenêtre, il sera collé tout seul.")
            S["img"].clear(); apercu_visible(False); S["info"] = None; maj_bouton(); return False
        if "erreur" in i:
            S["t"].set_text("❌ Lien illisible"); S["s"].set_text(i["erreur"]); S["img"].clear(); apercu_visible(False); S["info"] = None; maj_bouton(); return False
        S["info"] = i; liste = bool(i["entrees"])
        S["t"].set_text(i["titre"])
        tot = sum(int(d or 0) for _, d in i["entrees"])
        S["s"].set_markup(" · ".join(x for x in (GLib.markup_escape_text(i["chaine"]), hms(i["duree"]) if not liste else "",
                                                     f"<span foreground='#f2c06b'><b>playlist de {len(i['entrees'])} vidéo(s)</b></span>" + (f" · {hms(tot)}" if tot else "") if liste else "") if x))
        if v:
            try: S["img"].set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(v, 200, 112, True))
            except Exception: S["img"].clear()
        for n, (t, d) in enumerate(i["entrees"], 1):
            c = Gtk.CheckButton(label=f"{n:02d} · {t}" + (f"   {hms(d)}" if d else "")); c.set_active(True); c.connect("toggled", lambda *_: maj_bouton())
            c.get_child().set_ellipsize(3); S["liste"].pack_start(c, False, False, 0); S["cases"].append(c)
        S["liste"].show_all(); apercu_visible(liste); maj_bouton(); return False

    def choix():
        """→ (nombre de vidéos, items yt-dlp ou None = tout, seule)"""
        i = S["info"]
        if not i: return 0, None, False
        if not i["entrees"]: return 1, None, True
        if S["seule"].get_visible() and S["seule"].get_active(): return 1, None, True
        coch = [str(n) for n, c in enumerate(S["cases"], 1) if c.get_active()]
        return len(coch), (None if len(coch) == len(S["cases"]) else ",".join(coch)), False

    def maj_bouton():
        n, _items, seule = choix(); i = S["info"]
        S["go"].set_sensitive(n > 0); S["go"].set_label(f"⬇️ Télécharger ({n} vidéo{'s' if n > 1 else ''})" if n > 1 else "⬇️ Télécharger")
        dos = S["dossier"] + (f"/{i['titre']}/" if i and i["entrees"] and not seule else "/")
        S["dos"].set_text("📂 " + dos.replace(os.path.expanduser("~"), "~"))

    def choisir_format(k):
        S["format"] = k
        for c, b in S["fb"].items(): (b.get_style_context().add_class if c == k else b.get_style_context().remove_class)("on")

    def changer_dossier():
        d = Gtk.FileChooserDialog(title="Dossier des téléchargements", parent=S["win"], action=Gtk.FileChooserAction.SELECT_FOLDER)
        d.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Choisir", Gtk.ResponseType.OK); os.makedirs(S["dossier"], exist_ok=True); d.set_current_folder(S["dossier"])
        if d.run() == Gtk.ResponseType.OK: S["dossier"] = d.get_filename(); maj_bouton()
        d.destroy()

    # ───── téléchargements (un à la fois, dans l'ordre)
    def telecharger():
        i = S["info"]; n, items, seule = choix()
        if not i or n == 0: return
        fmt = next(f[4] for f in FORMATS if f[0] == S["format"]); nomf = next(f[2] for f in FORMATS if f[0] == S["format"])
        if seule: sortie = os.path.join(S["dossier"], "%(title).150B.%(ext)s"); extra = ["--no-playlist"]
        else:
            sortie = os.path.join(S["dossier"], "%(playlist_title)s", "%(playlist_index)02d - %(title).150B.%(ext)s"); extra = ["--yes-playlist"]
            if items: extra += ["--playlist-items", items]
        titre = i["titre"] if seule or not i["entrees"] else f"{i['titre']} ({n} vidéo{'s' if n > 1 else ''})"
        job = {"titre": f"{titre} · {nomf}", "cmd": [ytd(), "--newline", "--no-colors", "--ignore-errors", "--no-simulate", "--progress", "--progress-template",
               "download:P:%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s|%(progress._total_bytes_str)s|%(info.playlist_index)s|%(info.n_entries)s|%(info.title)s",
               "--print", "after_move:F:%(filepath)s", *fmt, *extra, "-o", sortie, S["url"]],
               "fichiers": [], "proc": None, "annule": False, "n": n}
        ligne_job(job); S["file"].append(job)
        if not S["actif"]: suivant()

    def ligne_job(job):
        r = cls(Gtk.Box(orientation=V, spacing=3), "ligne-dl"); h = Gtk.Box(spacing=8); r.pack_start(h, False, False, 0)
        h.pack_start(lbl(job["titre"]), True, True, 0)
        bx = cls(Gtk.Button(label="✕"), "petit"); bx.set_tooltip_text("Annuler"); bx.connect("clicked", lambda *_: annuler(job)); h.pack_end(bx, False, False, 0)
        job["barre"] = cls(Gtk.Label(xalign=0), "barre"); job["barre"].set_use_markup(True); r.pack_start(job["barre"], False, False, 0)
        job["info"] = lbl("⏳ en attente", "info"); r.pack_start(job["info"], False, False, 0)
        job["ligne"], job["h"], job["bx"] = r, h, bx
        S["dl"].pack_start(r, False, False, 0); S["dl"].reorder_child(r, 0); r.show_all(); job["barre"].hide()

    def barre(pct, coul="#c678dd"):
        k = max(0, min(20, round(pct / 5)))
        return f"<span foreground='{coul}'>{'▰' * k}</span><span foreground='#3a4157'>{'▱' * (20 - k)}</span>"

    def suivant():
        attente = [j for j in S["file"] if j.get("etat") is None]
        if not attente:
            S["actif"] = None
            if S["win"] and not S["win"].get_visible(): app.quit()
            return
        job = attente[0]; job["etat"] = "en cours"; S["actif"] = job
        job["info"].set_text("démarrage…"); job["barre"].show(); job["barre"].set_markup(barre(0))
        threading.Thread(target=executer, args=(job,), daemon=True).start()

    def executer(job):
        os.makedirs(S["dossier"], exist_ok=True); err = []
        try: p = subprocess.Popen(job["cmd"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        except Exception as ex:
            GLib.idle_add(fini, job, 1, [str(ex)]); return
        job["proc"] = p
        threading.Thread(target=lambda: err.extend(p.stderr.read().splitlines()), daemon=True).start()
        for l in p.stdout:
            l = l.strip()
            if l.startswith("P:"):
                pct, vit, eta, taille, idx, nb, t = (l[2:].split("|", 6) + [""] * 7)[:7]
                try: pc = float(pct.strip().rstrip("%"))
                except ValueError: pc = 0
                GLib.idle_add(progres, job, pc, vit.strip(), eta.strip(), taille.strip(), idx, nb, t)
            elif l.startswith("F:"): job["fichiers"].append(l[2:])
        p.wait(); GLib.idle_add(fini, job, p.returncode, err)

    def progres(job, pc, vit, eta, taille, idx, nb, t):
        job["barre"].set_markup(barre(pc))
        quoi = f"vidéo {idx}/{nb} · {t[:60]}" if idx.isdigit() and nb.isdigit() and int(nb) > 1 else ""
        job["info"].set_text("   ".join(x for x in (f"{pc:.0f} %", vit if vit not in ("NA", "Unknown") else "",
                                                       f"reste {eta}" if eta not in ("NA", "Unknown", "") else "", taille if taille != "NA" else "", quoi) if x))
        return False

    def fini(job, rc, err):
        job["etat"] = "fini"; job["bx"].destroy()
        erreurs = [e.replace("ERROR: ", "") for e in err if e.startswith("ERROR")]
        if job["annule"]:
            job["barre"].hide(); job["info"].set_text("✕ annulé"); cls(job["info"], "ko")
        elif job["fichiers"]:
            job["barre"].set_markup(barre(100, "#a6e3a1")); n = len(job["fichiers"])
            job["info"].set_text(f"✔ terminé · {n} fichier{'s' if n > 1 else ''}" + (f" · {len(erreurs)} erreur(s)" if erreurs else "")); cls(job["info"], "ok")
            boutons_fini(job["h"], job["fichiers"][0])
            noter_historique({"titre": job["titre"], "fichier": job["fichiers"][0], "n": n, "quand": time.strftime("%d/%m %H:%M")})
            if not S["win"].get_visible(): notif("✔ Téléchargement terminé", job["titre"])
        else:
            job["barre"].hide(); msg = (erreurs[-1] if erreurs else f"code {rc}")[:150]
            job["info"].set_text(f"❌ échec : {msg} · essaie « ⟳ Mettre à jour »"); cls(job["info"], "ko")
            if not S["win"].get_visible(): notif("❌ Échec du téléchargement", job["titre"])
        suivant(); return False

    def boutons_fini(h, f):
        bl = cls(Gtk.Button(label="▶ Lire"), "petit"); bl.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", f], start_new_session=True))
        bd = cls(Gtk.Button(label="📂"), "petit"); bd.set_tooltip_text("Ouvrir le dossier"); bd.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", os.path.dirname(f)], start_new_session=True))
        h.pack_end(bd, False, False, 0); h.pack_end(bl, False, False, 0); h.show_all()

    def ligne_finie(e):
        if not os.path.exists(e.get("fichier", "")): return
        r = cls(Gtk.Box(orientation=V, spacing=3), "ligne-dl"); h = Gtk.Box(spacing=8); r.pack_start(h, False, False, 0)
        h.pack_start(lbl(e["titre"]), True, True, 0); boutons_fini(h, e["fichier"])
        r.pack_start(cls(Gtk.Label(label=f"✔ terminé · {e['quand']}", xalign=0), "info", "ok"), False, False, 0)
        S["dl"].pack_start(r, False, False, 0)

    def annuler(job):
        job["annule"] = True
        if job.get("proc"):
            try: os.killpg(job["proc"].pid, signal.SIGTERM)
            except OSError: pass
        elif job.get("etat") is None: job["etat"] = "fini"; fini(job, 1, [])

    def mettre_a_jour(bouton):
        bouton.set_sensitive(False); S["ver"].set_text("⟳ mise à jour de yt-dlp…")
        def tache():
            subprocess.run([sys.executable, "-m", "pip", "install", "--user", "-U", "--break-system-packages", "yt-dlp"], capture_output=True, timeout=300)
            v = subprocess.run([ytd(), "--version"], capture_output=True, text=True).stdout.strip() if ytd() else "absent"
            GLib.idle_add(lambda: (S["ver"].set_text(f"yt-dlp {v} ✔"), bouton.set_sensitive(True)))
        threading.Thread(target=tache, daemon=True).start()

    def aide():
        d = Gtk.MessageDialog(parent=S["win"], flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="⬇️ Télécharger une vidéo")
        d.format_secondary_text("1. Copie le lien dans ton navigateur : il est collé tout seul en ouvrant la fenêtre (sinon 📋 Coller).\n"
                                "2. L'aperçu montre la vidéo. Pour une playlist : coche les vidéos voulues, ou « seulement la vidéo du lien ».\n"
                                "3. Choisis le format, puis ⬇️ Télécharger. Tu peux en mettre plusieurs : ils passent l'un après l'autre.\n"
                                "• Les fichiers vont dans ~/Videos/Téléchargements (une playlist = un sous-dossier, vidéos numérotées).\n"
                                "• Tu peux fermer la fenêtre : le téléchargement continue, une notification dit « Terminé ».\n"
                                "• Si un lien qui marche dans le navigateur échoue : « ⟳ Mettre à jour » en bas.\n"
                                "• N'utilise cet outil que pour des vidéos que tu as le droit de télécharger.")
        d.run(); d.destroy()

    def fermer(*_):
        if S["actif"] or any(j.get("etat") is None for j in S["file"]):
            S["win"].hide(); notif("⬇️ Téléchargement en cours", "La fenêtre est cachée, le téléchargement continue."); return True
        app.quit(); return True

    def ligne_de_commande(_app, cl):
        args = cl.get_arguments()[1:]
        if S["win"] is None: construire()
        lien = next((a for a in args if est_lien(a)), "") or presse_papier()
        if lien and lien != S["entree"].get_text().strip(): S["entree"].set_text(lien)
        S["win"].show(); S["win"].present(); S["entree"].grab_focus(); return 0

    app.connect("command-line", ligne_de_commande)
    app.run(sys.argv)


if __name__ == "__main__":
    main()
