#!/usr/bin/env bash
# 🌫️ Flou : en direct (façon Hyprland) ou dans une vidéo (après coup, comme avant)
#   Flou.sh            → menu
#   Flou.sh raccourci  → Super+Alt+F : pendant un enregistrement = début / fin d'un passage flouté (comme avant), sinon le menu
#   Flou.sh zone | fenetre | retirer
U="$HOME/.config/hypr/UserScripts"; TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"
r() { rofi -dmenu -i -p "$1" -theme "$TH" "${@:2}"; }
n_zones() { pgrep -fc 'UserScripts/FlouZone.py'; true; }
lancer() { setsid -f python3 "$U/FlouZone.py" "$@" >/dev/null 2>&1; }
geo() { read -r a b <<<"$1"; x=${a%,*}; y=${a#*,}; l=${b%x*}; h=${b#*x}; }

zone() {
  g=$(slurp -d -b '#c678dd22' -c '#c678dd' -w 2 2>/dev/null) || return
  geo "$g"; lancer "$x" "$y" "$l" "$h"; notify-send -a Flou -t 2000 "🌫️ Zone floue ajoutée" "Retirer : menu Flou → 🧹"
}
fenetre() {
  ws=$(hyprctl activeworkspace -j | jq '.id')
  g=$(hyprctl clients -j | jq -r --argjson ws "$ws" '.[] | select(.workspace.id == $ws and .class != "flou-zone" and .mapped) | "\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"' \
      | slurp -r -b '#c678dd22' -c '#c678dd' -w 2 2>/dev/null) || return
  geo "$g"; lancer "$x" "$y" "$l" "$h"; notify-send -a Flou -t 2000 "🌫️ Fenêtre floutée" "Le cache reste à cet endroit si la fenêtre bouge"
}
retirer() { pkill -f 'UserScripts/FlouZone.py' && notify-send -a Flou -t 2000 "🧹 Zones floues retirées"; }
retour() { if [ -n "${MENU_RETOUR:-}" ]; then setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; fi; }

menu() {
  n=$(n_zones)
  c=$(printf '%s\n' ${MENU_RETOUR:+"↩️  Retour"} "── EN DIRECT (façon Hyprland : se voit tout de suite et dans l'enregistrement) ──" \
        "🌫️  Flouter une zone (tracer un rectangle)" "🪟  Flouter une fenêtre (clic dessus)" \
        "🧹  Retirer les zones floues ($n)" \
        "── DANS UNE VIDÉO (comme avant, après coup) ──" \
        "◐  Début / fin d'un passage flouté (pendant un enregistrement, ou Super+Alt+F)" \
        "◐  Flouter une vidéo déjà faite" | r "🌫️ Flou" -mesg "La zone floue reste là jusqu'à 🧹 Retirer (ou la sortie du mode présentation)")
  case "$c" in
    *"Flouter une zone"*)   sleep 0.2; zone ;;
    *"Flouter une fenêtre"*) sleep 0.2; fenetre ;;
    *Retirer*)  retirer; exec "$0" ;;
    *"passage flouté"*) exec python3 "$U/demos/DemoFlou.py" ;;
    *"déjà faite"*)     exec python3 "$U/demos/DemoFlou.py" --apres ;;
    *"Comment ça marche"*) exec python3 "$U/Guide.py" flou ;;
    *Retour*) retour ;;
    "── "*) exec "$0" ;;
  esac
}

case "${1:-}" in
  zone) zone ;; fenetre) fenetre ;; retirer) retirer ;;
  raccourci) if pgrep -x wf-recorder >/dev/null; then exec python3 "$U/demos/DemoFlou.py"; else menu; fi ;;
  *) menu ;;
esac
