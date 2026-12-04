#!/usr/bin/env python3
# Contour des notifications (swaync) à la couleur de la Cava (« Couleur Cava » du menu Bureau).
# + la couleur de cava lancé dans le terminal (~/.config/cava/config). Ne touche plus du tout à Chorus.
# + applis GTK / Qt à la couleur Cava si l'option est sur on (CouleurApplis.py).
import os, sys, subprocess
U = os.path.expanduser('~/.config/hypr/UserScripts'); sys.path.insert(0, U)
from CavaLiquide import conf, palette, rgbhex, hexrgb, melange

SWAYNC = os.path.expanduser('~/.config/swaync/style.css')
MARQUE = '/* ===== Verre (ajout)'


def degrade(cs, a):
    if len(cs) == 1:
        return 'linear-gradient(90deg, alpha(%s, %.2f), alpha(%s, %.2f))' % (cs[0], a, cs[0], a * 0.35)
    return 'linear-gradient(90deg, %s)' % ', '.join('alpha(%s, %.2f)' % (h, a) for h in cs)


def swaync(cs):
    """Réécrit le bloc Verre de swaync (s'il existe) avec la couleur de la Cava."""
    try: s = open(SWAYNC, encoding='utf-8').read()
    except Exception: return
    if MARQUE not in s: return
    c1 = cs[0]; grad = degrade(cs, 0.85) if len(cs) > 1 else 'none'
    b = '''/* ===== Verre (ajout) — notifications, contour à la couleur de la Cava (réécrit par ChorusTheme.py) ===== */
.notification-row .notification-background .notification, .notification {
  background: rgba(21, 18, 31, 0.84); border: 2px solid %(c1)s;
  border-radius: 14px; color: #f4f1ff; box-shadow: none; }
.notification .summary { color: #f4f1ff; font-weight: bold; }
.notification .body, .notification .time { color: #b9b2d6; }
.notification-default-action:hover, .notification-action:hover { background: alpha(%(c1)s, 0.18); }
.close-button { background: %(c1)s; color: #1b1029; border-radius: 50%%; }
.control-center { background: rgba(21, 18, 31, 0.86); border: 2px solid %(c1)s; border-radius: 16px; color: #f4f1ff; }
.control-center .notification-row .notification-background { background: transparent; }
.widget-title > button, .widget-dnd > switch:checked { background: %(c1)s; background-image: %(grad)s; color: #1b1029; }
progressbar progress { background: %(c1)s; background-image: %(grad)s; }
''' % {'c1': c1, 'grad': grad}
    neuf = s[:s.index(MARQUE)].rstrip('\n') + '\n\n' + b
    if neuf != s:
        open(SWAYNC, 'w', encoding='utf-8').write(neuf)
        subprocess.run(['swaync-client', '-rs'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


CAVA = os.path.expanduser('~/.config/cava/config')
DEB, FIN = '# >>> Couleur Cava (menu Bureau)', '# <<< Couleur Cava'


def cava_terminal():
    """cava du terminal : même couleur que la Cava (dégradé bas → haut). En mode wallust, on rend la main à Wallust."""
    try: s = open(CAVA, encoding='utf-8').read()
    except Exception: return
    lignes = s.split('\n'); out = []; dans = False
    for l in lignes:                                   # retire notre ancien bloc et réactive les lignes Wallust
        if l.startswith(DEB): dans = True; continue
        if l.startswith(FIN): dans = False; continue
        if dans: continue
        out.append(l[3:] if l.startswith(';W ') else l)
    c = conf()
    if c.get('cava_couleur', 'wallust') != 'sombre':               # wallust = couleur lue dans le fond d'écran
        cs = palette(c, pour_waybar=True) or [hexrgb('#c678dd')]
        if len(cs) == 1:                               # une couleur : sombre en bas → couleur → clair en haut
            x = cs[0]; cs = [tuple(v * 0.35 for v in x), x, tuple(v + (1 - v) * 0.6 for v in x)]
        bloc = [DEB, 'gradient = 1', 'gradient_count = 8'] + \
               ["gradient_color_%d = '%s'" % (i + 1, rgbhex(melange(cs, i / 7))) for i in range(8)] + [FIN]
        res, mis, sect = [], False, ''
        for l in out:
            t = l.strip()
            if t.startswith('['): sect = t
            if sect == '[color]' and t.split('=')[0].strip() in ('gradient', 'gradient_count', 'foreground') or \
               (sect == '[color]' and t.startswith('gradient_color_')):
                res.append(';W ' + l); continue        # ligne Wallust mise de côté (restaurée en mode wallust)
            res.append(l)
            if t == '[color]' and not mis: res += bloc; mis = True
        out = res
    neuf = '\n'.join(out)
    if neuf != s:
        open(CAVA, 'w', encoding='utf-8').write(neuf)
        subprocess.run(['pkill', '-USR2', '-x', 'cava'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


ROFI_THEMES = os.path.expanduser('~/.config/hypr/rofi/themes')


def rgba(h, a):
    h = h.lstrip('#'); return 'rgba(%d, %d, %d, %.2f)' % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def themes_rofi(cs):
    """Deux thèmes Rofi qui suivent la couleur Cava (choisis avec Super+Ctrl+R) : Cava-Verre-violet et Cava-Verre-opaque."""
    if not os.path.isdir(ROFI_THEMES): return
    c1, c2 = cs[0], cs[-1]
    commun = """configuration { show-icons: true; }
* { font: "JetBrainsMono Nerd Font 13"; text-color: #ece6ff; background-color: transparent; }
window { width: 760px; border-radius: 16px; padding: 14px; %(win)s }
mainbox { spacing: 10px; children: [ inputbar, listview ]; }
inputbar { padding: 11px 14px; border-radius: 10px; spacing: 10px; children: [ prompt, entry ]; %(inp)s }
prompt { text-color: %(c1)s; }
entry { placeholder: "Rechercher…"; placeholder-color: #8a85a8; }
listview { lines: 10; columns: 1; spacing: 5px; scrollbar: false; fixed-height: false; }
element { padding: 10px 12px; border-radius: 9px; spacing: 12px; }
element-icon { size: 26px; }
element-text { vertical-align: 0.5; }
element selected.normal, element selected.active { %(sel)s }
element-text selected { text-color: %(selt)s; }
"""
    violet = commun % {
        'c1': c1,
        'win': 'background-color: rgba(70, 40, 110, 0.42); border: 2px solid; border-color: %s;' % rgba(c1, 0.85),
        'inp': 'background-color: rgba(255, 255, 255, 0.07);',
        'sel': 'background-color: %s; border: 1px solid; border-color: %s;' % (rgba(c1, 0.35), c1),
        'selt': '#ffffff'}
    grad = ', '.join(cs) if len(cs) > 1 else '%s, %s' % (c1, c1)
    opaque = commun % {
        'c1': c1,
        'win': 'background-color: rgba(14, 12, 24, 0.88); border: 2px solid; border-color: %s;' % c1,
        'inp': 'background-color: %s; border: 1px solid; border-color: %s;' % (rgba(c1, 0.10), rgba(c1, 0.40)),
        'sel': 'background-color: %s; background-image: linear-gradient(to right, %s);' % (c1, grad),
        'selt': '#0b0f18'}
    for nom, txt in (('Cava-Verre-violet.rasi', violet), ('Cava-Verre-opaque.rasi', opaque)):
        p = os.path.join(ROFI_THEMES, nom)
        try:
            if not os.path.exists(p) or open(p).read() != txt: open(p, 'w').write(txt)
        except Exception:
            pass


def themes_rofi_plus(cs):
    """Trois thèmes Rofi de plus, aux couleurs de la Cava (Super+Ctrl+R) :
    Cava-Sidebar (d'après « sidebar »), Cava-Sidebar-v2 (d'après « sidebar-v2 »), Cava-FullScreen-v1 (d'après KooL style 3 plein écran)."""
    if not os.path.isdir(ROFI_THEMES): return
    c1 = cs[0]; c2 = cs[-1]
    grad = ', '.join(cs) if len(cs) > 1 else '%s, %s' % (c1, c1)
    sel = 'background-color: %s; background-image: linear-gradient(to right, %s);' % (c1, grad)
    base = """configuration { show-icons: true; }
* { font: "JetBrainsMono Nerd Font 13"; text-color: #ece6ff; background-color: transparent; }
"""
    sidebar = base + """/* Cava-Sidebar : panneau à gauche, toute la hauteur (d'après « sidebar ») — couleurs réécrites par ChorusTheme.py */
window { location: west; anchor: west; height: 100%%; width: 460px; padding: 0px; border: 0px 2px 0px 0px; border-color: %(c1)s;
         background-color: rgba(14, 12, 24, 0.93); }
mainbox { padding: 20px 16px; spacing: 14px; children: [ inputbar, message, listview, mode-switcher ]; }
inputbar { padding: 11px 14px; border-radius: 10px; spacing: 10px; children: [ prompt, entry ];
           background-color: %(fin)s; border: 1px solid; border-color: %(bord)s; }
prompt { text-color: %(c1)s; }
entry { placeholder: "Rechercher…"; placeholder-color: #8a85a8; }
message { padding: 8px 12px; border-radius: 8px; background-color: rgba(255, 255, 255, 0.06); }
textbox { text-color: #b9b2d6; }
listview { columns: 1; lines: 0; dynamic: false; scrollbar: false; fixed-height: false; spacing: 5px; }
element { padding: 10px 12px; border-radius: 9px; spacing: 12px; }
element-icon { size: 26px; }
element-text { vertical-align: 0.5; }
element selected.normal, element selected.active, element selected.urgent { %(sel)s }
element-text selected { text-color: #0b0f18; }
element normal.active, element alternate.active { text-color: %(c2)s; }
element normal.urgent, element alternate.urgent { text-color: #f0997b; }
mode-switcher { spacing: 8px; }
button { padding: 8px 12px; border-radius: 9px; background-color: rgba(255, 255, 255, 0.06); text-color: #ece6ff; }
button selected { background-color: %(c1)s; text-color: #0b0f18; }
error-message { padding: 14px; border-radius: 12px; border: 2px solid; border-color: #f0997b; }
""" % {'c1': c1, 'c2': c2, 'sel': sel, 'fin': rgba(c1, 0.10), 'bord': rgba(c1, 0.40)}

    sidebar2 = base + """/* Cava-Sidebar-v2 : panneau arrondi à gauche, champ en pilule, grande icône de l'élément choisi (d'après « sidebar-v2 ») */
window { location: west; anchor: west; height: 100%%; width: 560px; padding: 26px; border: 2px 2px 2px 0px; border-color: %(c1)s;
         border-radius: 0px 34px 34px 0px; background-color: rgba(14, 12, 24, 0.90); }
mainbox { spacing: 18px; children: [ inputbar, message, listview, icon-current-entry, textbox-current-entry ]; }
inputbar { spacing: 0px; children: [ prompt, entry, textbox-end ]; }
prompt { padding: 12px 16px; border-radius: 22px 0px 0px 22px; background-color: %(c1)s; text-color: #0b0f18; vertical-align: 0.5; }
entry { padding: 12px 14px; background-color: rgba(255, 255, 255, 0.10); placeholder: "Rechercher…"; placeholder-color: #8a85a8; vertical-align: 0.5; }
textbox-end { expand: false; str: " "; width: 22px; border-radius: 0px 22px 22px 0px; background-color: rgba(255, 255, 255, 0.10); }
message { padding: 8px 12px; border-radius: 12px; background-color: rgba(255, 255, 255, 0.06); }
textbox { text-color: #b9b2d6; }
listview { columns: 4; lines: 6; flow: horizontal; dynamic: false; scrollbar: false; fixed-height: false; spacing: 8px; }
element { padding: 10px; border-radius: 16px; spacing: 6px; orientation: vertical; children: [ element-icon, element-text ]; }
element-icon { size: 48px; horizontal-align: 0.5; }
element-text { horizontal-align: 0.5; vertical-align: 0.5; }
element selected.normal, element selected.active, element selected.urgent { %(sel)s }
element-text selected { text-color: #0b0f18; }
element normal.active, element alternate.active { text-color: %(c2)s; }
icon-current-entry { size: 140px; expand: false; horizontal-align: 0.5; }
textbox-current-entry { padding: 12px; border-radius: 16px; background-color: %(c1)s; text-color: #0b0f18; placeholder: " "; horizontal-align: 0.5; }
error-message { padding: 14px; border-radius: 16px; border: 2px solid; border-color: #f0997b; }
""" % {'c1': c1, 'c2': c2, 'sel': sel}

    plein = """/* Cava-FullScreen-v1 : plein écran, bandeau avec le fond d'écran (d'après KooL style 3 – Full screen v1) — couleurs de la Cava */
configuration {
    modi:                       "drun,run,filebrowser";
    show-icons:                 true;
    display-drun:               "  apps";
    display-run:                "  term";
    display-filebrowser:        "  files";
    display-window:             "  window";
    drun-display-format:        "{name}";
    window-format:              "{w} · {c} · {t}";
    hover-select:               true;
    me-select-entry:            "MouseSecondary";
    me-accept-entry:            "MousePrimary";
}
* { font: "JetBrainsMono Nerd Font 13"; text-color: #ece6ff; background-color: transparent; }
window { fullscreen: true; transparency: "real"; location: center; anchor: center; spacing: 0px;
         border: 3px 0px 3px 0px; border-color: %(c1)s; border-radius: 30px; background-color: rgba(14, 12, 24, 0.95); }
mainbox { padding: 12px; orientation: vertical; children: [ inputbar, listbox ]; background-color: transparent; }
inputbar { padding: 10px 10px 50px 10px; margin: 10px; border-radius: 20px; orientation: horizontal;
           children: [ entry, dummy, mode-switcher ]; background-color: transparent;
           background-image: url("~/.config/hypr/rofi/.current_wallpaper_focused", width); }
entry { expand: false; width: 20%%; padding: 10px; border-radius: 12px; background-color: %(c1)s; text-color: #0b0f18;
        cursor: text; placeholder: " 🖥️ Search "; placeholder-color: inherit; }
listbox { spacing: 10px; padding: 10px; orientation: vertical; children: [ message, listview ]; background-color: transparent; }
listview { columns: 5; lines: 5; cycle: true; dynamic: true; scrollbar: true; layout: vertical; fixed-height: true; fixed-columns: true;
           spacing: 10px; margin: 10px; border: 0px; background-color: transparent; }
dummy { expand: true; background-color: transparent; }
mode-switcher { spacing: 10px; background-color: transparent; }
button { width: 5%%; padding: 12px; border-radius: 12px; background-color: rgba(255, 255, 255, 0.08); text-color: #ece6ff; cursor: pointer; }
button selected { background-color: %(c1)s; text-color: #0b0f18; }
scrollbar { border: 0px; handle-color: %(c1)s; handle-width: 3px; padding: 0px; }
element { orientation: vertical; padding: 10px; spacing: 10px; border-radius: 12px; background-color: transparent; cursor: pointer; }
element normal.active, element alternate.active { text-color: %(c2)s; }
element normal.urgent, element alternate.urgent { text-color: #f0997b; }
element selected.normal, element selected.active, element selected.urgent { border-radius: 16px; border: 0px 3px 0px 3px; border-color: %(c1)s; %(sel)s }
element-icon { size: 5%%; background-color: transparent; text-color: inherit; cursor: inherit; }
element-text { vertical-align: 0.5; horizontal-align: 0.5; background-color: transparent; text-color: inherit; cursor: inherit; }
element-text selected { text-color: #0b0f18; }
message { background-color: transparent; border: 0px; }
textbox { margin: 10px; padding: 12px; border-radius: 10px; background-color: %(c1)s; text-color: #0b0f18; vertical-align: 0.5; horizontal-align: 0.5; }
error-message { padding: 12px; border-radius: 20px; background-color: rgba(255, 255, 255, 0.08); }
""" % {'c1': c1, 'c2': c2, 'sel': sel}
    for nom, txt in (('Cava-Sidebar.rasi', sidebar), ('Cava-Sidebar-v2.rasi', sidebar2), ('Cava-FullScreen-v1.rasi', plein)):
        p = os.path.join(ROFI_THEMES, nom)
        try:
            if not os.path.exists(p) or open(p).read() != txt: open(p, 'w').write(txt)
        except Exception:
            pass


def menus_suivent_theme():
    """Met à jour menus-actuel.rasi (le thème que prennent tous mes menus : celui choisi avec Super+Ctrl+R)."""
    try: subprocess.run(["bash", os.path.join(U, "RofiMenus.sh")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except Exception: pass


def main():
    cs = [rgbhex(c) for c in (palette(conf(), pour_waybar=True) or [hexrgb('#c678dd')])]
    swaync(cs)
    cava_terminal()
    themes_rofi(cs)
    themes_rofi_plus(cs)
    menus_suivent_theme()
    try:                                               # 🪟 applis GTK / Qt (option « Couleur Cava dans les applis »)
        from CouleurApplis import applis
        applis(cs)
    except Exception:
        pass


if __name__ == '__main__':
    main()
