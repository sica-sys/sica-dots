#!/usr/bin/env bash
# 🍅 Bouton Pomodoro de la barre Cyber : toujours visible
#   (sans argument) → JSON pour Waybar : 🍅 au repos, le temps qui reste quand il tourne
#   clic            → démarre (menu) s'il est arrêté, sinon ⏸ pause / ▶ reprendre
P="$HOME/.config/hypr/UserScripts/Pomodoro.py"
case "$1" in
  clic) if python3 "$P" etat 2>/dev/null | grep -q '"pomodoro-'; then python3 "$P" pause; else python3 "$P" menu; fi ;;
  *) python3 - "$P" <<'PY'
import json, subprocess, sys
try:
    j = json.loads(subprocess.run(["python3", sys.argv[1], "etat"], capture_output=True, text=True, timeout=5).stdout)
except Exception:
    j = {}
if j.get("text"):
    print(json.dumps(j))
else:
    try: n = subprocess.run(["python3", sys.argv[1], "compte"], capture_output=True, text=True, timeout=5).stdout.strip() or "0"
    except Exception: n = "0"
    print(json.dumps({"text": "🍅", "class": "pomodoro-repos", "tooltip": "Pomodoro : clic = démarrer · clic droit = menu · 🍅 ×%s aujourd'hui" % n}))
PY
  ;;
esac
