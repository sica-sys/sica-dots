#!/usr/bin/env python3
"""ℹ️ Infos d'une vidéo / d'un son : page lisible faite avec ffprobe (codec, taille, débit, GPS, appareil, avertissements…).
  Infos.py FICHIER          → fenêtre
  Infos.py --texte FICHIER  → le même rapport en texte (tests / terminal)"""
import json, os, re, subprocess, sys

def sonde(chemin):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-show_chapters", "-of", "json", chemin],
                       capture_output=True, text=True)
    return json.loads(r.stdout or "{}")

def taille(n):
    n = float(n)
    for u in ("o", "Ko", "Mo", "Go"):
        if n < 1024 or u == "Go": return f"{n:.0f} {u}" if u == "o" else f"{n:.1f} {u}".replace(".", ",")
        n /= 1024

def hms(s):
    s = float(s); h, r = divmod(int(s), 3600); m, sec = divmod(r, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"

def debit(b):
    try: b = float(b)
    except (TypeError, ValueError): return "?"
    return f"{b / 1e6:.1f} Mb/s".replace(".", ",") if b >= 1e6 else f"{b / 1e3:.0f} kb/s"

def fps(r):
    try: a, b = r.split("/"); return float(a) / float(b) if float(b) else 0.0
    except Exception: return 0.0

def gps(tag):
    """'+48.8584+002.2945+035.000/' (ISO 6709) → (lat, lon) ou None"""
    m = re.match(r"^([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)", tag or "")
    return (float(m.group(1)), float(m.group(2))) if m else None

def tags_de(d):
    t = {}
    for k, v in (d.get("tags") or {}).items(): t[k.lower()] = v
    return t

def rapport(d, chemin):
    f = d.get("format", {}); fl = d.get("streams", []); L = []; avis = []
    ft = tags_de(f)
    L += ["📄  FICHIER", f"  Nom       : {os.path.basename(chemin)}", f"  Taille    : {taille(f.get('size') or os.path.getsize(chemin))}"]
    if f.get("duration"): L.append(f"  Durée     : {hms(f['duration'])}  ({float(f['duration']):.1f} s)")
    if f.get("bit_rate"): L.append(f"  Débit     : {debit(f['bit_rate'])}")
    L.append(f"  Conteneur : {f.get('format_long_name', f.get('format_name', '?'))}")
    for s in fl:
        t = tags_de(s)
        if s.get("codec_type") == "video" and s.get("disposition", {}).get("attached_pic") != 1:
            w, h = s.get("width"), s.get("height"); rot = 0
            for sd in s.get("side_data_list", []) or []:
                if "rotation" in sd: rot = int(float(sd["rotation"]))
            if t.get("rotate"): rot = int(t["rotate"])
            L += ["", "🎞️  VIDÉO", f"  Codec     : {s.get('codec_long_name', s.get('codec_name'))}" + (f"  ({s['profile']})" if s.get("profile") else ""),
                  f"  Taille    : {w} × {h}" + (f"  (pivotée de {abs(rot)}°)" if rot else "")]
            ips = fps(s.get("avg_frame_rate", "0/0")); L.append(f"  Images    : {ips:.2f} par seconde".replace(".", ",") if ips else "  Images    : ?")
            if s.get("bit_rate"): L.append(f"  Débit     : {debit(s['bit_rate'])}")
            L.append(f"  Couleurs  : {s.get('pix_fmt', '?')}" + (f" · {s['color_transfer']}" if s.get("color_transfer") else ""))
            if s.get("color_transfer") in ("smpte2084", "arib-std-b67"): avis.append("Cette vidéo est en HDR : sur un écran normal, les couleurs peuvent paraître ternes (convertir en SDR pour partager).")
            if w and h and int(w) * int(h) >= 3840 * 2160 // 2: avis.append("Très grande vidéo : 📐 Redimensionner en 1080p la rendrait beaucoup plus légère.")
            if s.get("codec_name") in ("hevc", "av1"): avis.append(f"Codec {s['codec_name'].upper()} : certains appareils, sites et vieux lecteurs ne le lisent pas — 🔄 Convertir en H.264 règle ça.")
            r, a = s.get("r_frame_rate", ""), s.get("avg_frame_rate", "")
            if r and a and abs(fps(r) - fps(a)) > 1: avis.append("Nombre d'images variable (typique d'un enregistrement d'écran) : peut gêner certains logiciels de montage.")
        elif s.get("codec_type") == "audio":
            L += ["", "🔊  SON" + (f"  ({t['language']})" if t.get("language") not in (None, "und") else ""), f"  Codec     : {s.get('codec_long_name', s.get('codec_name'))}",
                  f"  Canaux    : {s.get('channel_layout', s.get('channels'))}  ·  {s.get('sample_rate', '?')} Hz"]
            if s.get("bit_rate"): L.append(f"  Débit     : {debit(s['bit_rate'])}")
        elif s.get("codec_type") == "subtitle":
            L += ["", "📝  SOUS-TITRES" + (f"  ({t['language']})" if t.get("language") else ""), f"  Format    : {s.get('codec_name')}"]
    if not any(s.get("codec_type") == "audio" for s in fl): avis.append("Aucune piste son dans ce fichier.")
    ch = d.get("chapters", [])
    if ch:
        L += ["", f"📑  CHAPITRES ({len(ch)})"]
        for c in ch[:15]: L.append(f"  {hms(float(c['start_time']))}  {tags_de(c).get('title', '')}")
    meta = {**ft}
    for s in fl:
        for k, v in tags_de(s).items(): meta.setdefault(k, v)
    ligne = []
    noms = {"title": "Titre", "artist": "Artiste", "album": "Album", "date": "Date", "creation_time": "Créé le", "encoder": "Logiciel", "comment": "Commentaire",
            "com.apple.quicktime.make": "Appareil (marque)", "com.apple.quicktime.model": "Appareil (modèle)", "make": "Appareil (marque)", "model": "Appareil (modèle)",
            "com.android.version": "Android", "major_brand": None, "minor_version": None, "compatible_brands": None, "handler_name": None, "vendor_id": None,
            "language": None, "encoded_by": "Encodé par", "genre": "Genre", "track": "Piste"}
    for k, v in meta.items():
        if k in ("location", "com.apple.quicktime.location.iso6709", "location-eng"): continue
        n = noms.get(k, k if k not in noms else None)
        if n is None or not str(v).strip(): continue
        ligne.append(f"  {n:<18}: {str(v)[:80]}")
    pos = gps(meta.get("location") or meta.get("com.apple.quicktime.location.iso6709") or meta.get("location-eng"))
    if ligne or pos:
        L += ["", "🏷️  MÉTADONNÉES"] + ligne
        if pos:
            L.append(f"  Position GPS      : {pos[0]:.5f}, {pos[1]:.5f}")
            L.append(f"  Carte             : https://www.openstreetmap.org/?mlat={pos[0]}&mlon={pos[1]}#map=15/{pos[0]}/{pos[1]}")
            avis.append("⚠️ Ce fichier contient l'endroit exact où il a été filmé. Avant de le publier : 🖼️ Image → 🧹 Retirer les métadonnées.")
    if avis: L += ["", "💡  À SAVOIR"] + [f"  • {x}" for x in avis]
    return "\n".join(L)

def texte(chemin):
    d = sonde(chemin)
    if not d.get("format"): return f"Impossible de lire « {chemin} » (ce n'est pas un fichier vidéo ou audio ?)"
    return rapport(d, chemin)

CSS = b"""
window { background-color: rgba(23, 21, 34, 0.94); }
textview, textview text { background-color: transparent; color: #e8e6f0; font-family: "JetBrainsMono Nerd Font", monospace; font-size: 13px; }
button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 5px 14px; }
button:hover { background-color: alpha(#4f9cf9, 0.2); }
"""

def fenetre(chemin):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("ffinfos")
    w = Gtk.Window(title="Infos : " + os.path.basename(chemin)); w.set_default_size(660, 700); w.set_border_width(14)
    p = Gtk.CssProvider(); p.load_from_data(__import__("CouleurCava").teinter(CSS))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    w.connect("destroy", Gtk.main_quit)
    w.connect("key-press-event", lambda _w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else None)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); w.add(box)
    txt = texte(chemin)
    sc = Gtk.ScrolledWindow(); tv = Gtk.TextView(); tv.set_editable(False); tv.set_cursor_visible(False); tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    tv.set_left_margin(8); tv.set_right_margin(8); tv.get_buffer().set_text(txt); sc.add(tv); box.pack_start(sc, True, True, 0)
    bt = Gtk.Box(spacing=8); box.pack_end(bt, False, False, 0)
    def copier(_b):
        try: subprocess.run(["wl-copy"], input=txt, text=True, timeout=3)
        except Exception: pass
    b1 = Gtk.Button(label="📋  Copier"); b1.connect("clicked", copier); bt.pack_start(b1, False, False, 0)
    b2 = Gtk.Button(label="▶  Lire"); b2.connect("clicked", lambda _b: subprocess.Popen(["mpv", chemin], start_new_session=True)); bt.pack_start(b2, False, False, 0)
    b3 = Gtk.Button(label="Fermer"); b3.connect("clicked", lambda _b: Gtk.main_quit()); bt.pack_end(b3, False, False, 0)
    w.show_all(); Gtk.main()

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--texte": print(texte(a[1]))
    elif a: fenetre(a[0])
    else: print(__doc__)
