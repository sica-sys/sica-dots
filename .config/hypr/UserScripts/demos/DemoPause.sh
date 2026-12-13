#!/usr/bin/env bash
# ⏸ Pause de la démo (Super+Maj+*) : la démo s'arrête, l'enregistrement continue, puis ce passage est COUPÉ de la vidéo à la fin.
#   DemoPause.sh          → pause / reprise
#   DemoPause.sh pause | reprendre
RUN="${XDG_RUNTIME_DIR:-/tmp}/demo"; P="$RUN/pause"
pid=$(cat "$RUN/demo.pid" 2>/dev/null)
if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
  [ -z "${1:-}" ] && notify-send -a Démo -t 2000 "⏸ Pause" "Aucune démo en cours"; exit 0
fi
read -r rec t0 < "$RUN/rec" 2>/dev/null
maintenant() { awk -v a="$(date +%s.%N)" -v b="${t0:-0}" 'BEGIN{printf "%.2f", a-b}'; }
pause()     { [ -e "$P" ] && return; maintenant > "$P"; [ "${2:-}" = muet ] && return
              notify-send -a Démo -t 2500 "⏸ Démo en pause" "Place ton flou (Super+Alt+F) · reprise : Super+Maj+* · ce passage sera coupé"; }
reprendre() { [ -e "$P" ] || return; [ -n "$rec" ] && echo "$(cat "$P") $(maintenant)" >> "$RUN/pauses-$rec.txt"; rm -f "$P"; }
case "${1:-}" in pause) pause "$@" ;; reprendre) reprendre ;; *) [ -e "$P" ] && reprendre || pause ;; esac
