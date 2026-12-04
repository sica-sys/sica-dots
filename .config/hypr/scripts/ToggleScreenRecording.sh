#!/usr/bin/env bash

record_dir="$HOME/Videos/Recordings"
mkdir -p "$record_dir"

if pgrep -x wf-recorder >/dev/null; then
    pkill -INT -x wf-recorder
    notify-send "🎥 Enregistrement" "⏹️ Enregistrement arrêté" -t 2500
    exit 0
fi

m=$(find "$record_dir" -name 'video-*.mp4' -printf '%f\n' 2>/dev/null | grep -oE '^video-[0-9]+' | grep -oE '[0-9]+' | sort -n | tail -1); n=$(( 10#${m:-0} + 1 ))
file="$record_dir/video-$(printf '%02d' "$n")_$(date '+%d-%m_%Hh%M').mp4"     # ex. video-12_11-10_01h48.mp4

# Son du PC : le "monitor" de la sortie audio actuelle (enceintes, casque, AirPods...)
audio=()
sink=$(pactl get-default-sink 2>/dev/null)
[ -n "$sink" ] && audio=(--audio="${sink}.monitor")

fmt=$(cat "$HOME/.local/state/video-format.conf" 2>/dev/null); fmt="${fmt:-paysage}"
notify-send "🎥 Enregistrement" "▶️ Enregistrement démarré${audio:+ (avec le son)} · format : $fmt" -t 2500

wf-recorder "${audio[@]}" -f "$file"

if [ -f "$file" ]; then
    notify-send "🎥 Enregistrement" "💾 Sauvegardé : $(basename "$file")" -t 3000
    # format choisi avec Super+Shift+Favoris (vertical, carré, léger, GIF…) — paysage = rien à faire
    F="$HOME/.config/hypr/UserScripts/FormatVideo.sh"; [ -x "$F" ] && "$F" convertir "$file"
fi
