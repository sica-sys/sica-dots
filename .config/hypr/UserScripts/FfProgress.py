#!/usr/bin/env python3
"""⏳ Fenêtre de progression d'un travail ffmpeg (barre, % , temps restant, petit graphique de vitesse, Annuler).
Lancée par FfCommun.sh (ff_run) ; elle lit le fichier « -progress » que ffmpeg écrit pendant qu'il travaille.
  FfProgress.py --fichier PROGRES --duree SECONDES --titre "Titre" --sortie VIDEO_FINALE [--statut FICHIER_VERDICT --pid PID_DU_SCRIPT]
Le verdict (Terminé / Échec) vient de ff_run, pas d'une devinette sur ffmpeg. Annuler = arrête ce ffmpeg-là seulement (celui qui écrit dans PROGRES)."""
import os, sys, time, argparse, subprocess

# ───────────── logique (sans interface, testable) ─────────────
def lire(chemin):
    """Dernières valeurs du fichier -progress de ffmpeg (on ne lit que la fin : il grossit pendant le travail)."""
    try:
        with open(chemin, "rb") as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 4096)); t = f.read().decode("utf8", "ignore")
    except OSError:
        return {}
    d = {}
    for l in t.splitlines():
        if "=" in l:
            k, v = l.split("=", 1); d[k.strip()] = v.strip()
    return d

def temps_fait(d):
    for k in ("out_time_us", "out_time_ms"):     # (out_time_ms est aussi en microsecondes, un vieux défaut de ffmpeg)
        v = d.get(k, "")
        if v.lstrip("-").isdigit() and int(v) >= 0: return int(v) / 1e6
    v = d.get("out_time", "")
    try:
        h, m, s = v.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
    except Exception:
        return 0.0

def vitesse(d):
    v = d.get("speed", "").rstrip("x").strip()
    try: return float(v)
    except ValueError: return None

def hms(s):
    s = max(0, int(s)); h, r = divmod(s, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

def vivant(chemin):
    return subprocess.run(["pgrep", "-f", f"ffmpeg.*-progress {chemin}"], capture_output=True).returncode == 0

def pid_vivant(pid):
    """Le script qui a lancé ffmpeg travaille-t-il encore ? (un processus « zombie » compte comme terminé)"""
    if not pid: return False
    try:
        with open(f"/proc/{pid}/stat") as f: return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return False

def verdict(chemin):
    """« ok » ou « fail » : écrit par ff_run (FfCommun.sh) quand tout est vraiment fini ; « » tant qu'il n'a rien dit."""
    if not chemin: return ""
    try:
        with open(chemin) as f: return f.read().strip()
    except OSError:
        return ""

def decision(avec_verdict, verdict_, progress_end, ffmpeg_en_vie, script_en_vie, age):
    """Que faire à ce battement ? → 'ok' · 'echec' · 'finalisation' (ffmpeg fini, le script continue) · 'suite'.
    Le verdict de ff_run fait foi ; sans lui (ancien mode), on retombe sur « progress=end » / « ffmpeg a disparu »."""
    if verdict_ == "ok": return "ok"
    if verdict_ == "fail": return "echec"
    if not avec_verdict:
        if progress_end: return "ok"
        return "echec" if (not ffmpeg_en_vie and age > 6) else "suite"
    if ffmpeg_en_vie: return "suite"
    if script_en_vie: return "finalisation" if age > 3 else "suite"
    return "echec" if age > 6 else "suite"          # plus de ffmpeg, plus de script, aucun verdict : il a été tué en route

def taille_humaine(n):
    for u in ("o", "Ko", "Mo", "Go"):
        if n < 1024 or u == "Go": return f"{n:.0f} {u}" if u == "o" else f"{n:.1f} {u}".replace(".", ",")
        n /= 1024

# ───────────── fenêtre ─────────────
CSS = b"""
window { background-color: rgba(23, 21, 34, 0.92); color: #e8e6f0; }
label { color: #e8e6f0; }
.titre { font-weight: bold; font-size: 15px; }
.muted { color: #9a94b8; font-size: 12px; }
.gros { font-size: 28px; font-weight: bold; }
progressbar trough { min-height: 14px; border-radius: 8px; background-color: alpha(white, 0.08); }
progressbar progress { min-height: 14px; border-radius: 8px; background-color: #56d6c0; }
progressbar.fini progress { background-color: #9ece6a; }
progressbar.echec progress { background-color: #f0997b; }
button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 5px 14px; }
button:hover { background-color: alpha(#4f9cf9, 0.2); }
"""

def fenetre(a):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("ffprogress")
    V = Gtk.Orientation.VERTICAL

    class Fen(Gtk.Window):
        def __init__(self):
            super().__init__(title=a.titre)
            self.set_default_size(460, 320); self.set_border_width(16)
            p = Gtk.CssProvider(); p.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            self.connect("destroy", Gtk.main_quit)
            self.t0 = time.time(); self.hist = []; self.fini = False; self.annule = False; self.depart = time.time()
            box = Gtk.Box(orientation=V, spacing=9); self.add(box)
            self.titre = Gtk.Label(label="⏳  " + a.titre, xalign=0); self.titre.get_style_context().add_class("titre"); box.pack_start(self.titre, False, False, 0)
            self.nom = Gtk.Label(label=os.path.basename(a.sortie), xalign=0); self.nom.get_style_context().add_class("muted"); self.nom.set_ellipsize(3)
            box.pack_start(self.nom, False, False, 0)
            self.pct = Gtk.Label(label="0 %", xalign=0); self.pct.get_style_context().add_class("gros"); box.pack_start(self.pct, False, False, 0)
            self.barre = Gtk.ProgressBar(); box.pack_start(self.barre, False, False, 0)
            self.info = Gtk.Label(label="Démarrage…", xalign=0); box.pack_start(self.info, False, False, 0)
            self.reste = Gtk.Label(label="", xalign=0); self.reste.get_style_context().add_class("muted"); box.pack_start(self.reste, False, False, 0)
            self.zone = Gtk.DrawingArea(); self.zone.set_size_request(-1, 50); self.zone.connect("draw", self.dessiner); box.pack_start(self.zone, True, True, 0)
            self.btns = Gtk.Box(spacing=8); box.pack_end(self.btns, False, False, 0)
            self.bt_annuler = Gtk.Button(label="⏹️  Annuler"); self.bt_annuler.connect("clicked", self.annuler); self.btns.pack_start(self.bt_annuler, False, False, 0)
            self.show_all()
            GLib.timeout_add(400, self.tick)

        def dessiner(self, w, cr):
            W, H = w.get_allocated_width(), w.get_allocated_height()
            cr.set_source_rgba(1, 1, 1, 0.05); cr.rectangle(0, 0, W, H); cr.fill()
            h = self.hist[-60:]
            if not h: return False
            m = max(max(h), 0.1); n = max(len(h), 2); bw = W / 60.0
            cr.set_source_rgba(0.34, 0.84, 0.75, 0.9)
            for i, v in enumerate(h):
                hh = max(2, (v / m) * (H - 6)); cr.rectangle(i * bw + 1, H - hh - 2, max(1, bw - 2), hh); cr.fill()
            return False

        def annuler(self, *_):
            self.annule = True
            subprocess.run(["pkill", "-f", f"ffmpeg.*-progress {a.fichier}"])
            self.titre.set_text("⏹️  Annulé"); self.info.set_text("Le fichier incomplet est supprimé.")
            self.bt_annuler.set_sensitive(False)
            GLib.timeout_add(1800, lambda: (Gtk.main_quit(), False)[1])

        def tick(self):
            if self.annule or self.fini: return False
            d = lire(a.fichier); t = temps_fait(d); v = vitesse(d)
            if v is not None: self.hist.append(v)
            # l'état des processus d'abord, le verdict ensuite : si le script finit entre les deux, son verdict est déjà écrit
            ff_vivant = vivant(a.fichier); sc_vivant = pid_vivant(a.pid)
            choix = decision(bool(a.statut), verdict(a.statut), d.get("progress") == "end", ff_vivant, sc_vivant, time.time() - self.depart)
            if choix == "ok": self.termine(); return False
            if choix == "echec": self.echec(); return False
            if choix == "finalisation":      # ffmpeg a fini mais le script continue (ex. 2e étape du GIF) : on attend son verdict
                self.barre.set_fraction(1.0); self.pct.set_text("100 %"); self.reste.set_text(""); self.info.set_text("Finalisation…")
                self.zone.queue_draw(); return True
            if a.duree > 0:
                f = min(1.0, t / a.duree); self.barre.set_fraction(f); self.pct.set_text(f"{f * 100:.0f} %")
                self.info.set_text(f"{hms(t)} / {hms(a.duree)}" + (f"  ·  vitesse ×{v:.1f}" if v else ""))
                if v and v > 0 and t > 0: self.reste.set_text(f"Reste environ {hms((a.duree - t) / v)}")
            else:
                self.barre.pulse(); self.info.set_text(f"{hms(t)} traitées" + (f"  ·  vitesse ×{v:.1f}" if v else ""))
            self.zone.queue_draw(); return True

        def termine(self):
            self.fini = True; self.barre.set_fraction(1.0); self.barre.get_style_context().add_class("fini")
            self.pct.set_text("100 %"); self.reste.set_text(""); self.bt_annuler.hide()
            self.titre.set_text("✅  Terminé"); self.info.set_text("Finalisation…")
            self.essais = 0; GLib.timeout_add(500, self.attendre_fichier)

        def attendre_fichier(self):      # (pour le GIF : l'étape finale crée le fichier juste après)
            self.essais += 1
            if os.path.exists(a.sortie) and os.path.getsize(a.sortie) > 0 or self.essais > 24:
                ok = os.path.exists(a.sortie); dossier = ok and os.path.isdir(a.sortie)     # (le détourage de plusieurs images rend un dossier)
                self.info.set_text((f"{os.path.basename(a.sortie.rstrip('/'))}  ·  dossier" if dossier else f"{os.path.basename(a.sortie)}  ·  {taille_humaine(os.path.getsize(a.sortie))}") if ok else "Terminé")
                if ok:
                    if not dossier:
                        lire_b = Gtk.Button(label="▶  Lire"); lire_b.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", a.sortie], start_new_session=True))
                        self.btns.pack_start(lire_b, False, False, 0)
                    dos = Gtk.Button(label="📂  Dossier"); dos.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", a.sortie if dossier else os.path.dirname(a.sortie)], start_new_session=True))
                    self.btns.pack_start(dos, False, False, 0)
                fer = Gtk.Button(label="Fermer"); fer.connect("clicked", lambda *_: Gtk.main_quit()); self.btns.pack_end(fer, False, False, 0)
                self.btns.show_all(); GLib.timeout_add_seconds(90, lambda: (Gtk.main_quit(), False)[1]); return False
            return True

        def echec(self):
            self.fini = True; self.barre.get_style_context().add_class("echec"); self.titre.set_text("❌  Échec")
            self.info.set_text("ffmpeg s'est arrêté. L'original est intact."); self.reste.set_text(""); self.bt_annuler.hide()
            GLib.timeout_add(5000, lambda: (Gtk.main_quit(), False)[1])

    Fen(); Gtk.main()
    for f in (a.fichier, a.statut):      # ménage : la fenêtre est la dernière à lire ces deux fichiers
        try:
            if f: os.remove(f)
        except OSError:
            pass

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--fichier", required=True); p.add_argument("--duree", type=float, default=0.0)
    p.add_argument("--titre", default="Conversion"); p.add_argument("--sortie", default="")
    p.add_argument("--statut", default="", help="fichier où ff_run écrit le verdict final (ok / fail)")
    p.add_argument("--pid", type=int, default=0, help="PID du script qui a lancé ffmpeg")
    a = p.parse_args()
    try: fenetre(a)
    except Exception as e:
        print("FfProgress :", e, file=sys.stderr); sys.exit(1)
