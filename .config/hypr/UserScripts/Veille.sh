#!/usr/bin/env bash
# 👁 Veille bloquée = hypridle en pause. UN SEUL état pour la Waybar (custom/veille) et la tuile du Panneau.
#   Veille.sh status → JSON pour la Waybar · Veille.sh etat → oui (bloquée) / non · Veille.sh toggle → bascule
case "${1:-status}" in
  status)
    if pgrep -x hypridle >/dev/null; then
      printf '%s\n' '{"text": " ", "class": "normale", "tooltip": "Veille normale : l’écran se verrouille tout seul\nClic : bloquer la veille"}'
    else
      printf '%s\n' '{"text": " ", "class": "bloquee", "tooltip": "👁 Veille bloquée : l’écran ne se verrouille plus\nClic : remettre la veille"}'
    fi ;;
  etat) pgrep -x hypridle >/dev/null && echo non || echo oui ;;
  toggle)
    if pgrep -x hypridle >/dev/null; then pkill -x hypridle; else setsid -f hypridle >/dev/null 2>&1; fi
    sleep 0.3; pkill -RTMIN+19 waybar 2>/dev/null ;;
esac
