#!/usr/bin/env python3
"""🪟 Applis GTK / Qt à la couleur Cava (option « Couleur Cava dans les applis » des Réglages Cava)
   appelé par ChorusTheme.py à chaque changement de couleur : applis(couleurs)
   CouleurApplis.py           → applique (ou retire, si l'option est sur off) avec la couleur Cava actuelle
   CouleurApplis.py off       → retire tout et remet les thèmes d'origine
   CouleurApplis.py liste     → liste des applis installées et lesquelles prendront la couleur (fenêtre Kitty)
Ce qui est touché (copie d'origine gardée dans ~/.local/state/couleur-applis/ la 1re fois) :
   GTK 3 : bloc « Couleur Cava » à la fin de ~/.config/gtk-3.0/gtk.css (accent + sélection, verre Thunar compris)
   GTK 4 : bloc dans ~/.config/gtk-4.0/gtk.css (applis libadwaita)
   Qt    : thème Kvantum « Cava » (copie de ton thème actuel, couleur de surbrillance changée)
           + palette qt5ct / qt6ct « Cava » (copie de Catppuccin-Mocha)
Les thèmes d'origine ne sont jamais modifiés. Les applis déjà ouvertes changent à leur prochain lancement."""
import os, re, sys, glob, shutil, subprocess, configparser

H = os.path.expanduser("~")
CFG = os.path.join(H, ".config")
ETAT = os.path.join(H, ".local/state/couleur-applis"); os.makedirs(ETAT, exist_ok=True)
BUREAU = os.path.join(CFG, "hypr/UserScripts/bureau.conf")
DEB, FIN = "/* >>> Couleur Cava (CouleurApplis.py) */", "/* <<< Couleur Cava */"
KV = os.path.join(CFG, "Kvantum")
BLEU_CATPPUCCIN = "89b4fa"


def option():
    try:
        for l in open(BUREAU):
            if l.startswith("cava_applis="): v = l.split("=", 1)[1].strip()
        return v == "on"
    except Exception: return False


def lire(p):
    try: return open(p, encoding="utf-8").read()
    except OSError: return ""


def ecrire(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if lire(p) != s: open(p, "w", encoding="utf-8").write(s)


def garder(p):
    """copie d'origine, une seule fois"""
    d = os.path.join(ETAT, p.replace(CFG + "/", "").replace("/", "__"))
    if os.path.exists(d) or os.path.exists(d + ".absent"): return
    if os.path.exists(p): shutil.copy2(p, d)
    else: open(d + ".absent", "w").close()                  # le fichier n'existait pas avant nous


def sans_bloc(s):
    return re.sub(re.escape(DEB) + r".*?" + re.escape(FIN) + r"\n?", "", s, flags=re.S).rstrip("\n") + ("\n" if s.strip() else "")


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def texte_sur(h):
    r, g, b = rgb(h); return "#15131f" if (0.299 * r + 0.587 * g + 0.114 * b) > 140 else "#ffffff"


def css_gtk3(c):
    t = texte_sur(c); r, g, b = rgb(c)
    return f"""{DEB}
@define-color accent_color {c};
@define-color accent_bg_color {c};
@define-color accent_fg_color {t};
@define-color theme_selected_bg_color {c};
@define-color theme_selected_fg_color {t};
@define-color theme_unfocused_selected_bg_color alpha({c}, 0.6);
.thunar .view:selected, .thunar iconview:selected, .thunar row:selected, .thunar *:selected {{ background-color: rgba({r}, {g}, {b}, 0.38); }}
.thunar row:hover, .thunar .view:hover {{ background-color: rgba({r}, {g}, {b}, 0.14); }}
.thunar entry {{ border-color: rgba({r}, {g}, {b}, 0.45); }}
{FIN}
"""


def css_gtk4(c):
    t = texte_sur(c)
    return f"""{DEB}
@define-color accent_color {c};
@define-color accent_bg_color {c};
@define-color accent_fg_color {t};
{FIN}
"""


def gtk(c):
    for v, css in (("gtk-3.0", css_gtk3), ("gtk-4.0", css_gtk4)):
        p = os.path.join(CFG, v, "gtk.css"); garder(p)
        s = sans_bloc(lire(p))
        if c: s = (s.rstrip("\n") + "\n\n" if s.strip() else "") + css(c)
        if s.strip() or os.path.exists(p): ecrire(p, s)


def theme_kvantum_actuel():
    t = ""
    for l in lire(os.path.join(KV, "kvantum.kvconfig")).splitlines():
        if l.startswith("theme="): t = l.split("=", 1)[1].strip()
    return t


def kvantum(c):
    conf = os.path.join(KV, "kvantum.kvconfig")
    if not os.path.exists(conf): return
    garder(conf)
    actuel = theme_kvantum_actuel()
    memo = os.path.join(ETAT, "theme-kvantum-origine")
    if actuel and actuel != "Cava": open(memo, "w").write(actuel)
    origine = lire(memo).strip() or "catppuccin-mocha-blue"
    if not c:
        if actuel == "Cava": ecrire(conf, re.sub(r"(?m)^theme=.*$", f"theme={origine}", lire(conf)))
        return
    src = os.path.join(KV, origine)
    if not os.path.isdir(src): return
    dst = os.path.join(KV, "Cava"); os.makedirs(dst, exist_ok=True)
    hexa = c.lstrip("#").lower()
    for f in os.listdir(src):
        ext = os.path.splitext(f)[1]
        if ext not in (".kvconfig", ".svg"): continue
        s = lire(os.path.join(src, f))
        s = re.sub(BLEU_CATPPUCCIN, hexa, s, flags=re.I)                    # le bleu du thème → la couleur Cava
        if ext == ".kvconfig":
            s = re.sub(r"(?m)^(highlight\.color|inactive\.highlight\.color|link\.visited\.color)=.*$", r"\1=" + c, s)
            s = re.sub(r"(?m)^highlight\.text\.color=.*$", "highlight.text.color=" + texte_sur(c), s)
        ecrire(os.path.join(dst, "Cava" + ext), s)
    ecrire(conf, re.sub(r"(?m)^theme=.*$", "theme=Cava", lire(conf)) if "theme=" in lire(conf) else "[General]\ntheme=Cava\n")


def qtct(c):
    for v in ("qt5ct", "qt6ct"):
        conf = os.path.join(CFG, v, f"{v}.conf")
        if not os.path.exists(conf): continue
        garder(conf)
        s = lire(conf); cs = os.path.join(CFG, v, "colors")
        m = re.search(r"(?m)^color_scheme_path=(.*)$", s)
        actuel = m.group(1).strip() if m else ""
        memo = os.path.join(ETAT, f"{v}-palette-origine")
        if actuel and not actuel.endswith("/Cava.conf"): open(memo, "w").write(actuel)
        origine = lire(memo).strip() or f"$HOME/.config/{v}/colors/Catppuccin-Mocha.conf"
        if not c:
            if actuel.endswith("/Cava.conf"): ecrire(conf, s.replace(actuel, origine))
            continue
        base = lire(os.path.expandvars(origine.replace("$HOME", H)))
        if not base: continue
        ecrire(os.path.join(cs, "Cava.conf"), re.sub(r"#ff" + BLEU_CATPPUCCIN, "#ff" + c.lstrip("#").lower(), base, flags=re.I))
        if m: ecrire(conf, s.replace(actuel, f"$HOME/.config/{v}/colors/Cava.conf"))


def applis(couleurs):
    """couleurs = liste de #rrggbb (la 1re sert d'accent) · option off → on retire tout"""
    c = couleurs[0] if (couleurs and option()) else None
    if c and not re.fullmatch(r"#[0-9a-fA-F]{6}", c): c = None
    gtk(c); kvantum(c); qtct(c)


# ───────────── liste des applis ─────────────
def boite_a_outils(binaire):
    try: out = subprocess.run(["ldd", binaire], capture_output=True, text=True, timeout=5).stdout
    except Exception: out = ""
    d = os.path.dirname(os.path.realpath(binaire))
    if os.path.exists(os.path.join(d, "resources/app.asar")) or "libnode" in out or "electron" in binaire.lower(): return "electron"
    if "libadwaita" in out or "libgtk-4" in out: return "gtk4"
    if "libgtk-3" in out: return "gtk3"
    if "libQt6" in out: return "qt6"
    if "libQt5" in out: return "qt5"
    try:
        if open(binaire, "rb").read(2) == b"#!": return "script"
    except Exception: pass
    return "autre"


def liste():
    vus, res = set(), []
    dossiers = ["/usr/share/applications", "/usr/local/share/applications", os.path.join(H, ".local/share/applications")]
    for f in sorted(sum((glob.glob(os.path.join(d, "*.desktop")) for d in dossiers), [])):
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        try: cp.read(f, encoding="utf-8")
        except Exception: continue
        if "Desktop Entry" not in cp: continue
        e = cp["Desktop Entry"]
        if e.get("NoDisplay", "false") == "true" or e.get("Type", "") != "Application": continue
        nom = e.get("Name[fr]", e.get("Name", os.path.basename(f)))
        exe = (e.get("Exec", "").split() or [""])[0]
        if exe in ("env", "sh", "bash") or not exe: continue
        b = shutil.which(exe) or exe
        if not os.path.exists(b) or nom in vus: continue
        vus.add(nom); res.append((boite_a_outils(b), nom, ""))
    try:
        ids = subprocess.run(["flatpak", "list", "--app", "--columns=application,name"], capture_output=True, text=True).stdout.splitlines()
    except Exception: ids = []
    for l in ids:
        if "\t" not in l: continue
        aid, nom = l.split("\t", 1)
        meta = subprocess.run(["flatpak", "info", "--show-metadata", aid], capture_output=True, text=True).stdout
        if "Electron" in meta or "electron" in meta: t = "electron"
        elif "org.kde.Platform" in meta: t = "qt6" if "/6." in meta else "qt5"
        elif "org.gnome.Platform" in meta: t = "gtk4" if re.search(r"org\.gnome\.Platform/[^/]+/(4[5-9]|[5-9]\d)", meta) else "gtk3"
        else: t = "autre"
        res.append((t, nom, "Flatpak"))
    groupes = [("gtk3", "✅ GTK 3 : la couleur Cava (accent, sélections) au prochain lancement"),
               ("gtk4", "✅ GTK 4 / libadwaita (applis GNOME) : la couleur d'accent au prochain lancement"),
               ("qt5", "✅ Qt 5 (Kvantum « Cava » + palette qt5ct)"), ("qt6", "✅ Qt 6 (Kvantum « Cava » + palette qt6ct)"),
               ("electron", "❌ Electron : gardent leurs couleurs (Spotify → idée 9, avec Spicetify)"),
               ("script", "❔ Lancées par un script : à essayer"), ("autre", "❔ Autre ou terminal : pas concerné")]
    out = ["🪟 Applis et couleur Cava — option : " + ("ON" if option() else "OFF (Réglages Cava → 🪟)"), ""]
    for k, titre in groupes:
        l = sorted({(n, x) for t, n, x in res if t == k})
        if not l: continue
        out.append(f"{titre}  ({len(l)})")
        out += [f"   • {n}" + (f"  [{x}]" if x else "") for n, x in l]
        out.append("")
    out.append("Flatpak GTK : pour qu'ils lisent la couleur, une fois (sans sudo) :")
    out.append("   flatpak override --user --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro")
    p = os.path.join(ETAT, "applis.txt"); open(p, "w").write("\n".join(out) + "\n")
    kitty = os.path.join(H, ".local/kitty.app/bin/kitty"); kitty = kitty if os.path.exists(kitty) else "kitty"
    subprocess.Popen([kitty, "--class", "couleur-applis", "-T", "🪟 Applis et couleur Cava", "less", p], start_new_session=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["liste"]: liste()
    elif a[:1] == ["off"]: gtk(None); kvantum(None); qtct(None)
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from CavaLiquide import conf, palette, rgbhex, hexrgb
        applis([rgbhex(x) for x in (palette(conf(), pour_waybar=True) or [hexrgb("#c678dd")])])
