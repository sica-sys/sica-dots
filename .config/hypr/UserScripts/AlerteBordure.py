#!/usr/bin/env python3
"""🔴 Batterie faible : le contour de la fenêtre active pulse en rouge, de plus en plus vite.

Lancé par ~/.local/bin/alerte-batterie.sh (l'alerte des 3 notifications) quand la batterie passe à 15 % sans chargeur.
  15 % → pulsation douce (≈ 2,2 s) · 10 % → rapide (≈ 0,74 s) · 5 % et moins → clignotement agressif allumé/éteint (0,25 s)
  par rafales : 10 s de clignotement puis 20 s de rouge fixe (3 fois moins de batterie).
S'arrête tout seul dès que le chargeur est branché ou que la batterie remonte au-dessus de 15 % :
le contour normal revient (et la bordure Cava, mise en pause pendant l'alerte, reprend).

  AlerteBordure.py            → surveille et pulse tant qu'il le faut (un seul à la fois)
  AlerteBordure.py essai 12   → montre 8 s ce que ça donne à 12 %, puis remet tout comme avant
"""
import os, sys, time, math, glob, signal, subprocess

U = os.path.expanduser("~/.config/hypr/UserScripts")
PID = "/tmp/alerte-bordure-%d.pid" % os.getuid()
SEUIL = 15
RESTAURE = '''
local home = os.getenv("HOME") or ""
local ok = pcall(dofile, home .. "/.config/hypr/UserConfigs/user_decorations.lua")
if not ok then pcall(dofile, home .. "/.config/hypr/lua/decorations.lua") end
'''


def session_hyprland():
    """depuis un service de fond, hyprctl ne connaît pas la session : on prend la plus récente dans $XDG_RUNTIME_DIR/hypr"""
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"): return
    d = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid()), "hypr")
    try:
        s = max((os.path.join(d, x) for x in os.listdir(d)), key=os.path.getmtime)
        os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = os.path.basename(s)
    except Exception: pass


def hypr(lua):
    try: subprocess.run(["hyprctl", "eval", lua], capture_output=True, timeout=2)
    except Exception: pass


def batterie():
    """→ (pourcentage des 2 batteries, sur batterie ?)"""
    tot = plein = 0; decharge = False
    for b in glob.glob("/sys/class/power_supply/BAT*"):
        try:
            tot += int(open(b + "/energy_now").read()); plein += int(open(b + "/energy_full").read())
            decharge |= open(b + "/status").read().strip() == "Discharging"
        except OSError: pass
    return (round(100 * tot / plein) if plein else 100), decharge


def periode(pct):
    """durée d'une pulsation (secondes) : 15 % doux (2,2 s) → 10 % rapide (0,74 s) → 5 % et moins : clignotement agressif (0,25 s)"""
    if pct <= 5: return 0.25
    if pct <= 10: return 0.74 + (pct - 5) * 0                                      # palier rapide de 6 à 10 %
    return 0.74 + (min(pct, SEUIL) - 10) * (2.2 - 0.74) / (SEUIL - 10)


def cava_pids():
    r = subprocess.run(["pgrep", "-f", r"python3 \S*CavaBordure\.py$"], capture_output=True, text=True)
    return [int(p) for p in r.stdout.split()]


class Alerte:
    def __init__(self):
        self.cava = []; self.actif = False

    def debut(self):
        if self.actif: return
        self.cava = cava_pids()
        for p in self.cava:
            try: os.kill(p, signal.SIGSTOP)           # la bordure Cava attend pendant l'alerte
            except OSError: pass
        hypr('hl.curve("alerteLin", { type = "bezier", points = { { 0, 0 }, { 1, 1 } } }) '
             'hl.animation({ leaf = "border", enabled = true, speed = 0.5, bezier = "alerteLin" })')   # couleur changée tout de suite
        hypr('hl.config({ general = { border_size = 4 } })')
        self.actif = True

    def poser(self, k):
        """k = 0…1 : intensité du rouge (contour + halo)"""
        r = int(110 + 145 * k); g = int(20 * (1 - k)); a = int(80 + 175 * k)
        c = "rgba(%02x%02x%02x%02x)" % (r, g, 30, a)
        hypr('hl.config({ general = { col = { active_border = { colors = { "%s", "%s" }, angle = 0 } } }, '
             'decoration = { shadow = { enabled = true, range = %d, render_power = 2, color = "%s" }, '
             'glow = { enabled = true, color = "%s", color_inactive = "%s" } } })'          # le glow (halo intérieur) pulse aussi
             % (c, c, 8 + int(22 * k), "rgba(ff1e1e%02x)" % int(60 + 150 * k), "rgba(ff2a2a%02x)" % int(70 + 185 * k), "rgba(ff2a2a%02x)" % int(40 + 80 * k)))

    def fin(self, *_):
        if self.actif:
            hypr(RESTAURE)                              # le contour d'origine revient
            for p in self.cava:
                try: os.kill(p, signal.SIGCONT)        # la bordure Cava reprend (et repose ses couleurs)
                except OSError: pass
            self.actif = False


def pulser(alerte, pct, duree=None):
    """pulse jusqu'à la fin de « duree » (essai) ou jusqu'au prochain relevé de batterie (10 s)"""
    t0 = time.time(); fin = t0 + (duree or 10); dernier = None
    while time.time() < fin:
        p = periode(pct); t = (time.time() - t0) % p / p
        k = (0.5 - 0.5 * math.cos(2 * math.pi * t)) if pct > 5 else (1.0 if t < 0.5 else 0.0)   # ≤ 5 % : allumé / éteint, franc
        k = round(k * 7) / 7                                       # 8 niveaux suffisent à l'œil
        if k != dernier: alerte.poser(k); dernier = k              # 🔋 on n'envoie à Hyprland que si la couleur change
        time.sleep(0.05)


def repos(alerte, duree=20):
    """rouge fixe (rien n'est redessiné = presque pas de batterie) ; → True si le chargeur est branché entre-temps"""
    alerte.poser(0.6)
    for _ in range(int(duree / 2)):
        time.sleep(2)
        pct, decharge = batterie()
        if not decharge or pct > SEUIL: return True
    return False


def main():
    if not subprocess.run(["pgrep", "-x", "Hyprland"], capture_output=True).returncode == 0: return 0   # seulement dans Hyprland
    session_hyprland(); a = Alerte()
    for s in (signal.SIGTERM, signal.SIGINT): signal.signal(s, lambda *_: (a.fin(), sys.exit(0)))
    if len(sys.argv) > 1 and sys.argv[1] == "essai":
        pct = int(sys.argv[2]) if len(sys.argv) > 2 else 12
        a.debut(); pulser(a, pct, 8); a.fin(); return 0
    try:                                                 # un seul à la fois
        old = int(open(PID).read()); os.kill(old, 0); return 0
    except Exception: pass
    open(PID, "w").write(str(os.getpid()))
    try:
        while True:
            pct, decharge = batterie()
            if not decharge or pct > SEUIL: break        # chargeur branché ou batterie remontée : on arrête
            a.debut(); pulser(a, pct)
            if pct <= 5 and repos(a): break              # 🔋 ≤ 5 % : par rafales (10 s de clignotement, 20 s de rouge fixe)
    finally:
        a.fin()
        try: os.remove(PID)
        except OSError: pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
