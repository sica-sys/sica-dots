#!/usr/bin/env python3
"""📻 Radio (Super+Maj+M, 01/12, maquette validée) : une fenêtre au style de Super+Z, sans kanji, sur ton fond d'écran.
   Colonne de gauche : ❤️ Mes radios · 🌍 Pays · 🎵 Styles · 🎧 Ma musique · 🌧️ Ambiance.
   En haut : la station en cours (titre de la chanson si la radio l'envoie), ⏯, ❤️, volume.
   Stations gratuites : Radio Browser (radio-browser.info, base libre), seulement celles qui marchaient au dernier contrôle.
   Liste gardée dans ~/.local/share/sica-radio/stations.json, rafraîchie toute seule si elle a plus de 7 jours.
   La radio joue dans ton lecteur habituel (mpv, socket /tmp/mpv-sica.sock) : « En lecture », le Lecteur, le volume gardé et J'aime la voient.
   Radio.py          → ouvre / ferme la fenêtre
   Radio.py maj      → retélécharge la liste des stations (terminal)"""
import os, sys, json, time, threading, subprocess, urllib.request, urllib.parse, unicodedata
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import MpvIpc as M
DOS = os.path.expanduser("~/.local/share/sica-radio"); os.makedirs(DOS, exist_ok=True)
STATIONS = os.path.join(DOS, "stations.json")
FAVORIS = os.path.join(DOS, "favoris.json")
EN_COURS = os.path.join(DOS, "en-cours.json")
LISTE_KOOL = os.path.expanduser("~/.config/hypr/rofi/online_music.list")
FOND = os.path.expanduser("~/.config/hypr/wallpaper_effects/.wallpaper_modified")
MUSIQUE = os.path.expanduser("~/Musique")
API = "https://de1.api.radio-browser.info/json"
L, H = 960, 640

PAYS = [("FR", "🇫🇷", "France"), ("SN", "🇸🇳", "Sénégal"), ("CI", "🇨🇮", "Côte d'Ivoire"), ("ML", "🇲🇱", "Mali"), ("BF", "🇧🇫", "Burkina"),
        ("GN", "🇬🇳", "Guinée"), ("BJ", "🇧🇯", "Bénin"), ("TG", "🇹🇬", "Togo"), ("NE", "🇳🇪", "Niger"), ("GH", "🇬🇭", "Ghana"),
        ("NG", "🇳🇬", "Nigeria"), ("CM", "🇨🇲", "Cameroun"), ("CD", "🇨🇩", "RD Congo")]
STYLES = [("Afro", ["afrobeat", "afrobeats", "afropop", "african", "afro", "highlife"]),
          ("Coupé-décalé", ["coupe decale", "coupé décalé", "coupe-decale", "coupé-décalé", "zouglou"]),
          ("Rap FR", ["rap francais", "rap français", "french rap", "hip-hop francais", "rap fr", "rap", "hip-hop", "hiphop"]),
          ("Zouk", ["zouk", "kompa", "konpa", "antilles"]),
          ("Mbalax", ["mbalax"]),
          ("Rumba", ["rumba", "ndombolo", "soukous", "congolese"]),
          ("R&B", ["rnb", "r&b", "soul"]),
          ("Hip-hop", ["hip-hop", "hiphop", "rap"]),
          ("Pop", ["pop", "hits", "top 40", "variety", "variété"]),
          ("Jazz", ["jazz"]),
          ("Lo-fi", ["lofi", "lo-fi", "chillhop", "chill"]),
          ("Gospel", ["gospel", "christian", "louange", "worship"]),
          ("Info", ["news", "talk", "information", "actualité", "info"])]
ETIQUETTES = ["afrobeats", "coupe decale", "zouglou", "zouk", "kompa", "mbalax", "rumba", "ndombolo", "rap francais", "lofi", "gospel", "jazz"]
VUES = [("fav", "❤️", "MES RADIOS"), ("pays", "🌍", "PAYS"), ("style", "🎵", "STYLES"), ("musique", "🎧", "MA MUSIQUE"), ("liens", "🔗", "MES LIENS")]
MAX_CARTES = 120


def sans_accents(t):
    return "".join(c for c in unicodedata.normalize("NFD", (t or "").lower()) if unicodedata.category(c) != "Mn")


def lj(p, d):
    try: return json.load(open(p))
    except Exception: return d


def ej(p, d):
    with open(p + ".t", "w") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(p + ".t", p)


def style_de(tags):
    t = sans_accents(tags)
    for nom, mots in STYLES:
        if any(sans_accents(m) in t for m in mots): return nom
    return ""


# ───────────── liste des stations (Radio Browser) ─────────────
def api(chemin):
    r = urllib.request.Request(API + chemin, headers={"User-Agent": "sica-radio/1.0"})
    with urllib.request.urlopen(r, timeout=20) as f: return json.load(f)


def nettoyer(s):
    st = style_de(s.get("tags") or ""); cc = (s.get("countrycode") or "").upper()
    if st == "Rap FR" and cc != "FR": st = "Hip-hop"
    return {"id": s.get("stationuuid"), "nom": (s.get("name") or "").strip()[:80], "url": s.get("url_resolved") or s.get("url"),
            "cc": cc, "pays": s.get("country") or "", "tags": s.get("tags") or "",
            "style": st, "codec": s.get("codec") or "", "kbps": s.get("bitrate") or 0,
            "clics": s.get("clickcount") or 0}


def telecharger():
    """une requête par pays et par style, sans les stations en panne ; ~1 500 stations au plus"""
    vus, res = set(), []
    q = "hidebroken=true&order=clickcount&reverse=true"
    for cc, _, _ in PAYS:
        for s in api(f"/stations/bycountrycodeexact/{cc}?{q}&limit=120"):
            if s.get("stationuuid") not in vus and s.get("url_resolved"): vus.add(s["stationuuid"]); res.append(nettoyer(s))
    for t in ETIQUETTES:
        for s in api(f"/stations/bytagexact/{urllib.parse.quote(t)}?{q}&limit=50"):
            if s.get("stationuuid") not in vus and s.get("url_resolved"): vus.add(s["stationuuid"]); res.append(nettoyer(s))
    for extra in ("tag=rap&countrycode=FR", "tag=hip-hop&countrycode=FR", "tag=coupe", "tag=decale", "tag=zouglou", "tag=mbalax",
                  "tag=senegal", "tag=ivoire", "tag=kompa", "tag=ndombolo"):
        for s in api(f"/stations/search?{extra}&{q}&limit=40"):
            if s.get("stationuuid") not in vus and s.get("url_resolved"): vus.add(s["stationuuid"]); res.append(nettoyer(s))
    res = [s for s in res if s["nom"]]
    ej(STATIONS, {"date": time.time(), "stations": res})
    return res


def stations():
    return lj(STATIONS, {}).get("stations", [])


def ambiance():
    """🔗 Mes liens = TOUTE la liste de l'ancien menu (online_music.list : radios, YouTube, ambiance) — même fichier, rien n'est perdu"""
    res = []
    try:
        for l in open(LISTE_KOOL, encoding="utf-8", errors="replace"):
            if "|" not in l or not l.strip(): continue
            brut, url = l.rstrip("\n").split("|", 1); url = url.strip().split()[0] if url.strip() else ""
            if not url: continue
            nom = brut.replace("YT - ", "").replace("Radio - ", "").replace("FM - ", "").strip(" 📻🎶📹🎹🎧🔥🌧")
            b = (brut + url).lower()
            ic = "🌧️" if "rain" in b else "🔥" if "fire" in b else "🎹" if "piano" in b else "▶️" if "youtu" in b else "📻"
            src = "YouTube" if "youtu" in url else "lien radio"
            res.append({"id": "lien:" + url, "nom": nom, "url": url, "cc": "", "pays": src, "style": "", "ic": ic, "brut": brut})
    except OSError:
        pass
    return res


def ajouter_lien(nom, url):
    with open(LISTE_KOOL, "a", encoding="utf-8") as f: f.write(f"{nom.strip()}|{url.strip()}\n")


def retirer_lien(brut, url):
    lignes = open(LISTE_KOOL, encoding="utf-8", errors="replace").read().splitlines(True)
    garde = [l for l in lignes if not (l.split("|", 1)[0] == brut and url in l)]
    with open(LISTE_KOOL + ".t", "w", encoding="utf-8") as f: f.writelines(garde)
    os.replace(LISTE_KOOL + ".t", LISTE_KOOL)


def fichiers_musique():
    ext = (".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav", ".aac", ".webm")
    res = []
    for d, _, fs in os.walk(MUSIQUE, followlinks=True):
        if "/." in d: continue
        res += [os.path.join(d, f) for f in fs if f.lower().endswith(ext)]
    return sorted(res, key=lambda f: os.path.basename(f).lower())


# ───────────── lecture (mpv) ─────────────
def jouer(s):
    subprocess.run(["pkill", "-f", "mpv.*--no-video"], stderr=subprocess.DEVNULL); time.sleep(0.2)
    M.lancer_mpv("--force-media-title=" + s["nom"], s["url"])
    ej(EN_COURS, {"id": s["id"], "nom": s["nom"], "cc": s.get("cc", ""), "pays": s.get("pays", ""), "style": s.get("style", ""), "t": time.time()})


def etat_mpv():
    ok, path = M.commande("get_property", "path")
    if not ok: return None
    _, titre = M.commande("get_property", "metadata")
    _, pause = M.commande("get_property", "pause")
    _, vol = M.commande("get_property", "volume")
    icy = ""
    if isinstance(titre, dict):
        icy = titre.get("icy-title") or titre.get("title") or ""
        if titre.get("artist") and titre.get("title"): icy = f"{titre['artist']} — {titre['title']}"
    return {"path": path, "titre": icy, "pause": bool(pause), "vol": vol if isinstance(vol, (int, float)) else None}


# ───────────── fenêtre ─────────────
CSS = """
window { background-color: transparent; }
.tete { border-bottom: 1px solid alpha(white, 0.08); padding: 10px 12px; }
label.logo { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 14px; letter-spacing: 4px; color: #ecedf2; }
label.logo-a { color: #c678dd; font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 14px; }
entry.cherche { background-color: alpha(#0e0f14, 0.85); color: #ecedf2; border: 1px solid #c678dd; border-radius: 10px; padding: 6px 12px;
  box-shadow: none; font-family: "JetBrains Mono", monospace; font-size: 12px; }
label.statut { font-family: "JetBrains Mono", monospace; font-size: 10.5px; color: #8d92a3; }
.cote { border-right: 1px solid alpha(white, 0.08); padding: 12px 8px; }
button { background-image: none; background-color: alpha(#1a1c23, 0.85); color: #ecedf2; border: 1px solid #2b2e38; border-radius: 10px;
  box-shadow: none; text-shadow: none; padding: 5px 12px; font-family: "JetBrains Mono", monospace; }
button:hover { border-color: #c678dd; background-color: alpha(#c678dd, 0.14); }
button.vue { font-size: 17px; padding: 6px; min-width: 26px; background-color: transparent; border-color: transparent; }
button.vue.on { background-color: alpha(#c678dd, 0.28); border-color: #c678dd; }
button.puce { border-radius: 999px; padding: 2px 10px; font-size: 12px; }
button.puce.on { background-color: alpha(#c678dd, 0.30); border-color: #c678dd; }
button.carte { border-radius: 12px; padding: 9px 12px; background-color: alpha(#1a1c23, 0.80); }
button.carte.joue { border-color: #c678dd; background-color: alpha(#c678dd, 0.18); }
button.fermer { padding: 4px 11px; }
label.fil { font-family: "JetBrains Mono", monospace; font-size: 10.5px; color: #8d92a3; letter-spacing: 1px; }
label.grand { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 56px; letter-spacing: 4px; color: alpha(white, 0.06); }
.direct { border: 1px solid #2b2e38; background-color: alpha(#1a1c23, 0.80); border-radius: 12px; padding: 12px 14px; }
label.station { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 22px; color: #ecedf2; }
label.titre { color: #c9cee0; font-size: 12.5px; }
label.meta { font-family: "JetBrains Mono", monospace; font-size: 10.5px; color: #8d92a3; letter-spacing: 1px; }
label.num { font-family: "JetBrains Mono", monospace; font-size: 9.5px; color: #8d92a3; border: 1px solid #2b2e38; border-radius: 6px; padding: 0 4px; }
label.nom { font-weight: bold; font-size: 12.5px; color: #ecedf2; }
label.sous { font-size: 11px; color: #8d92a3; }
label.vivant { font-size: 10.5px; color: #5fd38d; }
label.pied { font-family: "JetBrains Mono", monospace; font-size: 10px; color: #8d92a3; letter-spacing: 1px; }
.piedb { border-top: 1px solid alpha(white, 0.08); padding: 7px 12px; }
scale trough { min-height: 4px; border-radius: 4px; background-color: alpha(white, 0.12); }
scale highlight { background-color: #c678dd; border-radius: 4px; }
scale slider { min-width: 12px; min-height: 12px; border-radius: 999px; background-color: #ecedf2; border: none; }
scrolledwindow, viewport, flowbox, flowboxchild { background-color: transparent; padding: 0; }
"""


class Radio:
    def __init__(self):
        self.toutes = stations(); self.amb = ambiance()
        self.favs = lj(FAVORIS, [])
        self.vue = "fav" if self.favs else "pays"; self.filtre = "Tous"
        self.cours = lj(EN_COURS, {})
        self.etat = None
        try:
            import CouleurCava; css = CouleurCava.teinter(CSS); self.ACC = tuple(x / 255 for x in CouleurCava.accent())
        except Exception:
            css = CSS; self.ACC = (0.78, 0.47, 0.87)
        css += "\nbutton, button.vue, button.puce, button.carte { border-radius: 10px; } button.puce { border-radius: 999px; }\n"
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(FOND); k = max(L / pb.get_width(), H / pb.get_height())
            self.fond = pb.scale_simple(int(pb.get_width() * k), int(pb.get_height() * k), GdkPixbuf.InterpType.BILINEAR)
        except Exception:
            self.fond = None
        GLib.set_prgname("radio")
        w = self.w = Gtk.Window(title="📻 Radio"); w.set_decorated(False); w.set_size_request(L, H)
        vis = w.get_screen().get_rgba_visual()
        if vis: w.set_visual(vis)
        w.set_app_paintable(True)
        try:
            gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
            LS.init_for_window(w); LS.set_namespace(w, "radio"); LS.set_layer(w, LS.Layer.OVERLAY)
            LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND)
        except (ValueError, ImportError):
            pass
        p = Gtk.CssProvider(); p.load_from_data(css.encode() if isinstance(css, str) else css)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        ov = Gtk.Overlay(); w.add(ov)
        fondz = Gtk.DrawingArea(); fondz.connect("draw", self.dessiner_fond); ov.add(fondz)
        racine = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); ov.add_overlay(racine)

        # ── en-tête : SICA · recherche · statut · ✕
        tete = self.cls(Gtk.Box(spacing=12), "tete"); racine.pack_start(tete, False, False, 0)
        lb = Gtk.Box(); lb.pack_start(self.cls(Gtk.Label(label="SIC"), "logo"), False, False, 0); lb.pack_start(self.cls(Gtk.Label(label="A"), "logo-a"), False, False, 0)
        tete.pack_start(lb, False, False, 0)
        self.e = self.cls(Gtk.Entry(), "cherche"); self.e.set_placeholder_text("🔎 Chercher une radio…  (Entrée = chercher aussi en ligne)")
        self.e.connect("changed", lambda *_: self.remplir()); self.e.connect("activate", self.chercher_en_ligne)
        tete.pack_start(self.e, True, True, 0)
        self.statut = self.cls(Gtk.Label(xalign=1), "statut"); self.statut.set_use_markup(True); tete.pack_start(self.statut, False, False, 0)
        bx = self.cls(Gtk.Button(label="✕"), "fermer"); bx.connect("clicked", lambda *_: Gtk.main_quit()); tete.pack_start(bx, False, False, 0)

        corps = Gtk.Box(); racine.pack_start(corps, True, True, 0)
        cote = self.cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "cote"); corps.pack_start(cote, False, False, 0)
        self.bvues = {}
        for k, ic, nom in VUES:
            b = self.cls(Gtk.Button(label=ic), "vue"); b.set_tooltip_text(nom.capitalize()); b.connect("clicked", self.changer_vue, k)
            cote.pack_start(b, False, False, 0); self.bvues[k] = b

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); main.set_border_width(16); corps.pack_start(main, True, True, 0)
        haut = Gtk.Overlay(); main.pack_start(haut, False, False, 0)
        self.fil = self.cls(Gtk.Label(xalign=0, valign=Gtk.Align.START), "fil"); haut.add(self.fil)
        grand = self.cls(Gtk.Label(label="RADIO", halign=Gtk.Align.END, valign=Gtk.Align.START), "grand"); haut.add_overlay(grand)
        haut.set_overlay_pass_through(grand, True)
        self.fil.set_size_request(-1, 30)

        # ── station en cours
        d = self.cls(Gtk.Box(spacing=12), "direct"); main.pack_start(d, False, False, 0)
        dv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2); d.pack_start(dv, True, True, 0)
        self.l_meta = self.cls(Gtk.Label(xalign=0), "meta"); self.l_st = self.cls(Gtk.Label(xalign=0), "station")
        self.l_ti = self.cls(Gtk.Label(xalign=0), "titre"); self.l_ti.set_ellipsize(3); self.l_st.set_ellipsize(3)
        for x in (self.l_meta, self.l_st, self.l_ti): dv.pack_start(x, False, False, 0)
        ctl = Gtk.Box(spacing=8); ctl.set_valign(Gtk.Align.CENTER); d.pack_start(ctl, False, False, 0)
        self.b_pp = Gtk.Button(label="❚❚"); self.b_pp.connect("clicked", lambda *_: (M.commande("cycle", "pause"), self.lire_etat()))
        self.b_fav = Gtk.Button(label="🤍"); self.b_fav.set_tooltip_text("Ajouter / retirer de ❤️ Mes radios"); self.b_fav.connect("clicked", self.basculer_fav)
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); self.vol.set_draw_value(False); self.vol.set_size_request(130, -1)
        self.vol_t = 0
        self.vol.connect("value-changed", lambda s: (setattr(self, "vol_t", time.time()), M.commande("set_property", "volume", round(s.get_value()))))
        self.b_stop = Gtk.Button(label="⏹"); self.b_stop.set_tooltip_text("Arrêter la musique"); self.b_stop.connect("clicked", self.stop)
        for x in (self.b_pp, self.b_stop, self.b_fav, self.vol): ctl.pack_start(x, False, False, 0)

        self.l_lab = self.cls(Gtk.Label(xalign=0), "fil"); main.pack_start(self.l_lab, False, False, 0)
        self.ajout = Gtk.Box(spacing=8); main.pack_start(self.ajout, False, False, 0)     # ➕ ajouter un lien (vue 🔗 seulement)
        self.e_nom = self.cls(Gtk.Entry(), "cherche"); self.e_nom.set_placeholder_text("Nom (ex. Skyrock)")
        self.e_url = self.cls(Gtk.Entry(), "cherche"); self.e_url.set_placeholder_text("Lien http(s)://… (radio, YouTube)")
        ba = Gtk.Button(label="➕ Ajouter"); ba.connect("clicked", self.ajouter); self.e_url.connect("activate", self.ajouter)
        self.ajout.pack_start(self.e_nom, False, False, 0); self.ajout.pack_start(self.e_url, True, True, 0); self.ajout.pack_start(ba, False, False, 0)
        self.ajout.set_no_show_all(True)
        for x in (self.e_nom, self.e_url, ba): x.show()
        self.puces = Gtk.FlowBox(); self.puces.set_selection_mode(Gtk.SelectionMode.NONE); self.puces.set_max_children_per_line(14)
        self.puces.set_row_spacing(6); self.puces.set_column_spacing(6); main.pack_start(self.puces, False, False, 0)
        defil = Gtk.ScrolledWindow(); defil.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); defil.set_vexpand(True)
        self.cartes = Gtk.FlowBox(); self.cartes.set_selection_mode(Gtk.SelectionMode.NONE); self.cartes.set_homogeneous(True)
        self.cartes.set_min_children_per_line(2); self.cartes.set_max_children_per_line(2); self.cartes.set_row_spacing(8); self.cartes.set_column_spacing(8)
        self.cartes.set_valign(Gtk.Align.START)
        defil.add(self.cartes); main.pack_start(defil, True, True, 0)

        pied = self.cls(Gtk.Box(), "piedb"); racine.pack_end(pied, False, False, 0)
        self.l_pied = self.cls(Gtk.Label(label="Clic = écouter · Échap = fermer · tape n'importe où = chercher", xalign=0), "pied"); pied.pack_start(self.l_pied, True, True, 0)
        r, g, b = (int(c * 255) for c in self.ACC)
        pied.pack_end(self.cls(Gtk.Label(label=f"PALETTE · CAVA · #{r:02X}{g:02X}{b:02X}"), "pied"), False, False, 0)

        w.connect("key-press-event", self.touche); w.connect("destroy", Gtk.main_quit)
        w.show_all()
        self.changer_vue(None, self.vue)
        self.lire_etat(); GLib.timeout_add_seconds(2, self.lire_etat)
        if not self.toutes or time.time() - lj(STATIONS, {}).get("date", 0) > 7 * 86400:
            self.l_pied.set_text("⬇️ Mise à jour de la liste des stations (Radio Browser)…")
            threading.Thread(target=self.maj_fond, daemon=True).start()

    def cls(self, x, *c):
        for k in c: x.get_style_context().add_class(k)
        return x

    def dessiner_fond(self, z, cr):
        import cairo, math
        W, Hh = z.get_allocated_width(), z.get_allocated_height(); r = 14
        cr.set_operator(cairo.OPERATOR_CLEAR); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
        cr.new_sub_path(); cr.arc(W - r, r, r, -math.pi / 2, 0); cr.arc(W - r, Hh - r, r, 0, math.pi / 2)
        cr.arc(r, Hh - r, r, math.pi / 2, math.pi); cr.arc(r, r, r, math.pi, 3 * math.pi / 2); cr.close_path()
        cr.save(); cr.clip()
        if self.fond:
            Gdk.cairo_set_source_pixbuf(cr, self.fond, (W - self.fond.get_width()) / 2, (Hh - self.fond.get_height()) / 2); cr.paint()
        cr.set_source_rgba(0.075, 0.078, 0.098, 0.84); cr.paint()
        cr.restore()
        cr.new_sub_path(); cr.arc(W - r, r, r, -math.pi / 2, 0); cr.arc(W - r, Hh - r, r, 0, math.pi / 2)
        cr.arc(r, Hh - r, r, math.pi / 2, math.pi); cr.arc(r, r, r, math.pi, 3 * math.pi / 2); cr.close_path()
        cr.set_source_rgba(*self.ACC, 0.55); cr.set_line_width(1); cr.stroke()

    # ───── données affichées ─────
    def maj_fond(self):
        try:
            res = telecharger(); GLib.idle_add(self.apres_maj, res, None)
        except Exception as e:
            GLib.idle_add(self.apres_maj, None, str(e))

    def apres_maj(self, res, err):
        if res: self.toutes = res; self.l_pied.set_text(f"✅ {len(res)} stations à jour · Clic = écouter · Échap = fermer"); self.remplir()
        else: self.l_pied.set_text(f"⚠️ Liste non mise à jour ({(err or '')[:60]}) · on garde l'ancienne")
        return False

    def changer_vue(self, _b, k):
        self.vue = k; self.filtre = "Tous"
        if k == "style":                              # pas de « Tous » dans les styles : on ouvre sur le premier qui a des stations
            presents = {s["style"] for s in self.toutes}
            self.filtre = next((n for n, _ in STYLES if n in presents), "Tous")
        for n, b in self.bvues.items():
            (b.get_style_context().add_class if n == k else b.get_style_context().remove_class)("on")
        self.remplir()

    def liste(self):
        q = sans_accents(self.e.get_text().strip())
        if self.vue == "liens": l = self.amb
        elif self.vue == "musique":
            if not hasattr(self, "fichiers"): self.fichiers = fichiers_musique()
            l = [{"id": "m:tout", "nom": "Tout jouer (mélangé)", "ic": "🔀", "pays": f"{len(self.fichiers)} fichiers", "style": ""},
                 {"id": "m:jaime", "nom": "J'aime", "ic": "❤️", "pays": "tes titres préférés", "style": ""},
                 {"id": "m:albums", "nom": "Albums", "ic": "💿", "pays": "le Lecteur", "style": ""}]
            l += [{"id": "f:" + f, "nom": os.path.splitext(os.path.basename(f))[0], "ic": "🎵", "pays": os.path.basename(os.path.dirname(f)), "style": "", "i": i}
                  for i, f in enumerate(self.fichiers)]
            if q: l = [x for x in l if q in sans_accents(x["nom"] + " " + x["pays"])]
            return l
        elif self.vue == "fav": l = [s for s in self.toutes + self.amb if s["id"] in self.favs]
        elif self.vue == "pays":
            cc = next((c for c, _, n in PAYS if n == self.filtre), None)
            l = [s for s in self.toutes if s["cc"] in {c for c, _, _ in PAYS}] if cc is None else [s for s in self.toutes if s["cc"] == cc]
        else:
            l = self.toutes if self.filtre == "Tous" else [s for s in self.toutes if s["style"] == self.filtre]
        if q: l = [s for s in (self.toutes + self.amb if self.vue in ("pays", "style", "fav") else l) if q in sans_accents(s["nom"] + " " + s.get("tags", "") + " " + s.get("pays", ""))]
        return sorted(l, key=lambda s: -s.get("clics", 0)) if self.vue in ("pays", "style") else l

    def remplir(self):
        nom_vue = next(n for k, _, n in VUES if k == self.vue)
        self.fil.set_text(f"RADIO › {nom_vue}" + (f" › {self.filtre.upper()}" if self.filtre != "Tous" else ""))
        for c in self.puces.get_children(): self.puces.remove(c)
        puces = []
        if self.vue == "pays": self.l_lab.set_text("PAYS"); puces = [("Tous", "🌍 Tous")] + [(n, f"{f} {n}") for _, f, n in PAYS]
        elif self.vue == "style":                     # seulement les styles qui ont des stations
            self.l_lab.set_text("STYLE"); presents = {s["style"] for s in self.toutes}
            puces = [(n, f"{n} ({sum(1 for s in self.toutes if s['style'] == n)})") for n, _ in STYLES if n in presents]
        elif self.vue == "fav": self.l_lab.set_text("TES RADIOS ❤️  (🤍 en haut pour en ajouter)")
        elif self.vue == "liens": self.l_lab.set_text("MES LIENS  (ton ancienne liste : radios, YouTube, ambiance) · 🗑 = retirer")
        else: self.l_lab.set_text("MA MUSIQUE")
        for val, txt in puces:
            b = self.cls(Gtk.Button(label=txt), "puce")
            if val == self.filtre: b.get_style_context().add_class("on")
            b.connect("clicked", self.choisir_filtre, val); self.puces.add(b)
        self.puces.set_visible(bool(puces)); self.puces.show_all()
        self.ajout.set_visible(self.vue == "liens")
        for c in self.cartes.get_children(): self.cartes.remove(c)
        l = self.liste()
        if not l:
            msg = "Rien pour ce choix." if self.toutes else "⬇️ Liste des stations en cours de téléchargement…"
            if self.vue == "fav": msg = "Pas encore de radio préférée : écoute une station puis touche 🤍."
            self.cartes.add(self.cls(Gtk.Label(label=msg, xalign=0), "sous"))
        drap = {c: f for c, f, _ in PAYS}
        for i, s in enumerate(l[:MAX_CARTES]):
            b = self.cls(Gtk.Button(), "carte")
            if s["id"] == self.cours.get("id"): b.get_style_context().add_class("joue")
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3); b.add(v)
            h = Gtk.Box(spacing=8); v.pack_start(h, False, False, 0)
            h.pack_start(self.cls(Gtk.Label(label=f"{i + 1:02d}"), "num"), False, False, 0)
            h.pack_start(Gtk.Label(label=s.get("ic") or drap.get(s.get("cc"), "📻")), False, False, 0)
            n = self.cls(Gtk.Label(label=s["nom"], xalign=0), "nom"); n.set_ellipsize(3); h.pack_start(n, True, True, 0)
            if s["id"] == self.cours.get("id"): h.pack_end(self.cls(Gtk.Label(label="● en direct"), "vivant"), False, False, 0)
            sous = " · ".join(x for x in (s.get("pays"), s.get("style")) if x) + ("  · ❤️" if s["id"] in self.favs else "")
            ls = self.cls(Gtk.Label(label=sous, xalign=0), "sous"); ls.set_ellipsize(3); v.pack_start(ls, False, False, 0)
            b.connect("clicked", self.ecouter, s)
            if s["id"].startswith("lien:"):
                hb = Gtk.Box(spacing=6); hb.pack_start(b, True, True, 0)
                bt = Gtk.Button(label="🗑"); bt.set_tooltip_text("Retirer ce lien (clique 2 fois)"); bt.set_valign(Gtk.Align.CENTER)
                bt.connect("clicked", self.retirer, s); hb.pack_start(bt, False, False, 0); self.cartes.add(hb)
            else:
                self.cartes.add(b)
        if len(l) > MAX_CARTES: self.cartes.add(self.cls(Gtk.Label(label=f"… et {len(l) - MAX_CARTES} autres : affine avec un style ou la recherche", xalign=0), "sous"))
        self.cartes.show_all()
        self.maj_direct()

    def choisir_filtre(self, _b, val):
        self.filtre = val; self.remplir()

    def ecouter(self, _b, s):
        if s["id"].startswith("f:"):                 # un de tes fichiers : la lecture continue avec les suivants (comme l'ancien menu)
            subprocess.run(["pkill", "-f", "mpv.*--no-video"], stderr=subprocess.DEVNULL); time.sleep(0.2)
            M.lancer_mpv(f"--playlist-start={s['i']}", "--loop-playlist", *self.fichiers)
            ej(EN_COURS, {"id": s["id"], "nom": s["nom"], "pays": "Ma musique", "style": "", "t": time.time()})
            self.cours = lj(EN_COURS, {}); self.remplir(); GLib.timeout_add(1500, self.lire_etat); return
        if s["id"].startswith("m:"):
            if s["id"] == "m:tout": subprocess.run(["pkill", "-f", "mpv.*--no-video"], stderr=subprocess.DEVNULL); M.lancer_mpv("--shuffle", "--loop-playlist", MUSIQUE)
            elif s["id"] == "m:jaime": subprocess.Popen(["bash", os.path.join(ICI, "Jaime.sh"), "menu"], start_new_session=True)
            else: subprocess.Popen(["bash", os.path.join(ICI, "AlbumPicker.sh")], start_new_session=True)
            if s["id"] != "m:tout": Gtk.main_quit()
            return
        jouer(s); self.cours = lj(EN_COURS, {}); self.remplir()
        GLib.timeout_add(1500, self.lire_etat)

    def retirer(self, b, s):
        if b.get_label() == "🗑": b.set_label("✓ retirer ?"); return
        retirer_lien(s.get("brut", s["nom"]), s["url"]); self.amb = ambiance(); self.l_pied.set_text(f"🗑 « {s['nom']} » retiré de tes liens"); self.remplir()

    def ajouter(self, *_):
        n, u = self.e_nom.get_text().strip(), self.e_url.get_text().strip()
        if not u.startswith(("http://", "https://")): self.l_pied.set_text("⚠️ Le lien doit commencer par http:// ou https://"); return
        ajouter_lien(n or u, u); self.e_nom.set_text(""); self.e_url.set_text(""); self.amb = ambiance()
        self.l_pied.set_text(f"➕ « {n or u} » ajouté à tes liens"); self.remplir()

    def stop(self, *_):
        subprocess.run(["pkill", "-f", "mpv.*--no-video"], stderr=subprocess.DEVNULL)
        self.cours = {}; ej(EN_COURS, {}); self.lire_etat(); self.remplir()

    def basculer_fav(self, *_):
        i = self.cours.get("id")
        if not i: return
        if i in self.favs: self.favs.remove(i)
        else: self.favs.append(i)
        ej(FAVORIS, self.favs); self.remplir()

    def chercher_en_ligne(self, *_):
        q = self.e.get_text().strip()
        if len(q) < 3: return
        self.l_pied.set_text(f"🔎 Recherche de « {q} » dans Radio Browser…")
        def f():
            try:
                res = [nettoyer(s) for s in api(f"/stations/byname/{urllib.parse.quote(q)}?hidebroken=true&order=clickcount&reverse=true&limit=60") if s.get("url_resolved")]
            except Exception:
                res = []
            def fin():
                vus = {s["id"] for s in self.toutes}; nv = [s for s in res if s["id"] not in vus]
                self.toutes += nv
                if nv: ej(STATIONS, {"date": lj(STATIONS, {}).get("date", time.time()), "stations": self.toutes})
                self.l_pied.set_text(f"🔎 {len(res)} résultat(s) en ligne pour « {q} »"); self.remplir(); return False
            GLib.idle_add(fin)
        threading.Thread(target=f, daemon=True).start()

    # ───── état de la lecture ─────
    def lire_etat(self):
        self.etat = etat_mpv(); self.maj_direct(); return True

    def maj_direct(self):
        c = self.cours; e = self.etat
        drap = {cc: f for cc, f, _ in PAYS}
        joue = e is not None and c.get("nom")
        if joue:
            self.l_meta.set_text(f"{drap.get(c.get('cc'), '📻')} {(c.get('pays') or '').upper()}" + (f" · {c['style'].upper()}" if c.get("style") else ""))
            self.l_st.set_text(c["nom"]); self.l_ti.set_text("♪ " + e["titre"] if e.get("titre") and e["titre"] != c["nom"] else "♪ en direct")
            self.b_pp.set_label("▶" if e["pause"] else "❚❚")
            if e["vol"] is not None and time.time() - self.vol_t > 1.5: self.vol.set_value(e["vol"])
            self.statut.set_markup(f"STATUS: <span foreground='#5fd38d'>● {'EN PAUSE' if e['pause'] else 'EN DIRECT'}</span> · "
                                   f"{GLib.markup_escape_text(c['nom'][:24])} · vol {round(e['vol']) if e['vol'] is not None else '—'} %")
        else:
            self.l_meta.set_text("📻 RADIO"); self.l_st.set_text("Rien en cours"); self.l_ti.set_text("Choisis une station ci-dessous")
            self.b_pp.set_label("❚❚"); self.statut.set_markup("STATUS: ○ ARRÊTÉ")
        self.b_fav.set_label("❤️" if c.get("id") in self.favs else "🤍")

    def touche(self, _w, ev):
        if ev.keyval == Gdk.KEY_Escape: Gtk.main_quit(); return True
        if not (self.e.has_focus() or self.e_nom.has_focus() or self.e_url.has_focus()) and ev.string and ev.string.isprintable() and not (ev.state & Gdk.ModifierType.CONTROL_MASK):
            self.e.grab_focus_without_selecting()
        return False


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "maj":
        print(f"{len(telecharger())} stations enregistrées dans {STATIONS}"); return
    import deroulant
    if not deroulant.basculer("radio"): return
    Radio(); Gtk.main()


if __name__ == "__main__":
    main()
