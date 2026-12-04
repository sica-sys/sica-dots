# nom: Flou en direct (façon Hyprland)
# groupe: 3-Ma déco
# duree: 16
# flou: non
clip() {
  ws 9
  kit info bash -c 'printf "\n  📧 Mail   : sica.demo@exemple.fr\n  🌐 IP     : 192.168.1.42\n  🔑 Code   : 4815-1623-42\n\n"; exec bash'; sleep 2
  titre "🌫️ Flou en direct" "une zone floue, visible aussi dans les vidéos" 2.5; sleep 2
  local g; g=$(hyprctl -j activewindow | jq -r '"\(.at[0]) \(.at[1]) \(.size[0]) \(.size[1])"'); set -- $g
  [ -n "$4" ] && setsid -f python3 "$U/FlouZone.py" "$1" "$2" "$3" $(( $4 / 2 )) >/dev/null 2>&1
  sleep 6; titre "Super+Alt+F" "zone · fenêtre · ou un passage d'une vidéo" 2.5; sleep 3
  pkill -f 'UserScripts/FlouZone.py'; ferme_kits
}
