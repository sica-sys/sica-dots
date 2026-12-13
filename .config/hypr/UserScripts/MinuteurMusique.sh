#!/usr/bin/env bash
# 🌙 Minuteur de sommeil pour Tauon Sica PC (menu de Tauon → « Minuteur de sommeil… », 10/12)
#   Choix : 15 · 30 · 45 · 60 · 90 min, ou fin du morceau. À la fin : le son baisse doucement pendant 30 s, puis pause,
#   puis le volume est remis comme avant. Relancer le menu pendant qu'il tourne = voir le temps restant ou l'annuler.
#   MinuteurMusique.sh go MINUTES|fin   → lance sans menu (tests)
P=tauonsica
RUN="${XDG_RUNTIME_DIR:-/tmp}"; PIDF="$RUN/minuteur-musique.pid"; FINF="$RUN/minuteur-musique.fin"
actif() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
notif() { notify-send -a "Tauon Sica" -i alarm-symbolic "$@"; }

fondu_et_pause() {
  local v0 i v; v0=$(playerctl -p $P volume 2>/dev/null || echo 1)
  for i in $(seq 29 -1 0); do
    v=$(awk -v a="$v0" -v i="$i" 'BEGIN{printf "%.3f", a*i/30}'); playerctl -p $P volume "$v" 2>/dev/null; sleep 1
  done
  playerctl -p $P pause 2>/dev/null; sleep 0.5; playerctl -p $P volume "$v0" 2>/dev/null
  notif "🌙 Bonne nuit" "La musique est en pause."
}

if [ "${1:-}" = go ]; then
  echo $$ > "$PIDF"; trap 'rm -f "$PIDF" "$FINF"' EXIT
  if [ "${2:-}" = fin ]; then
    echo fin > "$FINF"
    t=$(playerctl -p $P metadata mpris:trackid 2>/dev/null)
    while [ "$(playerctl -p $P metadata mpris:trackid 2>/dev/null)" = "$t" ]; do sleep 1; done
    playerctl -p $P pause 2>/dev/null; notif "🌙 Fin du morceau" "La musique est en pause."
  else
    m=${2:-30}; echo $(( $(date +%s) + m * 60 )) > "$FINF"
    sleep $(( m * 60 - 30 )); fondu_et_pause
  fi
  exit 0
fi

if actif; then
  f=$(cat "$FINF" 2>/dev/null); [ "$f" = fin ] && reste="à la fin du morceau" || reste="dans $(( (f - $(date +%s) + 59) / 60 )) min"
  c=$(printf '%s\n' "⏹️  Annuler le minuteur (pause $reste)" "↩️  Le garder" | rofi -dmenu -i -no-custom -p "🌙 Minuteur" -theme-str 'element-icon { enabled: false; }')
  case "$c" in "⏹️"*) kill "$(cat "$PIDF")" 2>/dev/null; rm -f "$PIDF" "$FINF"; notif "🌙 Minuteur annulé" ;; esac
  exit 0
fi
c=$(printf '%s\n' "🌙  15 min" "🌙  30 min" "🌙  45 min" "🌙  1 h" "🌙  1 h 30" "🎵  À la fin du morceau" \
    | rofi -dmenu -i -no-custom -p "🌙 Mettre en pause dans…" -mesg "Le son baisse doucement pendant 30 s, puis pause" -theme-str 'element-icon { enabled: false; }') || exit 0
case "$c" in
  *"15 min"*) m=15 ;; *"30 min"*) m=30 ;; *"45 min"*) m=45 ;; *"1 h 30"*) m=90 ;; *"1 h"*) m=60 ;; *"fin du morceau"*) m=fin ;; *) exit 0 ;;
esac
setsid -f bash "$0" go "$m" >/dev/null 2>&1
[ "$m" = fin ] && notif "🌙 Minuteur" "Pause à la fin du morceau" || notif "🌙 Minuteur" "Pause dans $m min (le son baisse 30 s avant)"
