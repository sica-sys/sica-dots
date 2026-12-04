#!/usr/bin/env bash
# 🔄 Mises à jour apt + Flatpak (icône dans la barre, menu Bureau)
#   MisesAJour.sh etat      → module Waybar : « 🔄 12 », rien du tout quand tout est à jour
#   MisesAJour.sh verifier  → compte les mises à jour (en silence par le minuteur, clic droit sur l'icône) · sans mot de passe, n'installe rien
#   MisesAJour.sh menu      → clic gauche : tout mettre à jour · seulement Flatpak · voir la liste · vérifier maintenant
C="$HOME/.cache/mises-a-jour"; mkdir -p "$C"
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; O=(); [ -f "$T" ] && O=(-theme "$T")
KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
menu() { rofi -dmenu -i -no-custom -p "$1" "${O[@]}" -theme-str "window { width: ${3:-640}px; } listview { lines: ${4:-4}; } element-icon { enabled: false; }" ${2:+-mesg "$2"}; }
na() { local n; n=$(grep -c . "$C/apt" 2>/dev/null); echo "${n:-0}"; }
nf() { local n; n=$(grep -c . "$C/flatpak" 2>/dev/null); echo "${n:-0}"; }
age() { local s; s=$(( ($(date +%s) - $(stat -c %Y "$C/date" 2>/dev/null || echo 0)) / 60 ))
  if [ $s -gt 100000 ]; then echo "jamais vérifié"; elif [ $s -lt 1 ]; then echo "vérifié à l'instant"; elif [ $s -lt 60 ]; then echo "vérifié il y a $s min"; else echo "vérifié il y a $((s/60)) h"; fi; }
rafraichir() { pkill -RTMIN+11 waybar 2>/dev/null; }

verifier() {
  exec 8>"$C/verrou"
  if ! flock -w 150 8; then [ "${1:-}" = dire ] && notify-send -a "Mises à jour" -t 3000 "↻ Une vérification est déjà en cours"; return 0; fi
  # apt : simulation de « apt full-upgrade » (sans sudo) → compte seulement ce qui serait VRAIMENT installé
  #       (« apt list --upgradable » comptait aussi les paquets retenus en déploiement progressif, d'où un nombre qui ne baissait jamais)
  if LC_ALL=C apt-get -s -o Debug::NoLocking=1 full-upgrade > "$C/apt.brut" 2>&1; then
    sed -nE 's/^Inst ([^ ]+) (\[[^]]*\] )?\(([^ ]+).*/\1  \3/p' "$C/apt.brut" > "$C/apt.t" && mv "$C/apt.t" "$C/apt"
  fi
  # Flatpak : on demande à « flatpak update » sa liste, puis on répond non → exactement ce qu'il mettrait à jour
  if command -v flatpak >/dev/null; then
    yes n 2>/dev/null | LC_ALL=C timeout 120 flatpak update > "$C/flatpak.brut" 2>&1
    # on ne compte pas les paquets de langue (*.Locale) : Flatpak les annonce souvent en boucle (« < 135 kB partial ») même juste après une mise à jour
    grep -E '^ *[0-9]+\.' "$C/flatpak.brut" | awk '{print $2}' | grep -v '\.Locale$' | sort -u > "$C/flatpak.t" && mv "$C/flatpak.t" "$C/flatpak"
  else : > "$C/flatpak"; fi
  touch "$C/date"; rafraichir
  exec 8>&-                                        # on rend le verrou AVANT les notifications (sinon il restait bloqué des heures)
  local n=$(( $(na) + $(nf) ))
  [ "${1:-}" = dire ] && { [ $n -eq 0 ] && notify-send -a "Mises à jour" -t 4000 "✅ Tout est à jour" "apt et Flatpak vérifiés à l'instant" \
                                       || notify-send -a "Mises à jour" -t 5000 "🔄 $n mise$([ $n -gt 1 ] && echo s) à jour" "$(na) apt · $(nf) Flatpak"; }
  # plus de notification automatique : des mises à jour dispo ne sont pas un problème (le nombre reste sur l'icône et dans la page Santé)
}

etat() {   # icône toujours visible : 😄 tout va bien · 🙂 12 = mises à jour · 😟 2 = problèmes
  local a f n pct pb e txt cl; a=$(na); f=$(nf); n=$((a + f))
  [ -f "$HOME/.cache/sante/score" ] && read -r pct pb _ < "$HOME/.cache/sante/score"; pb=${pb:-0}
  if [ -z "$pct" ]; then e="🩺"; elif [ "$pct" -ge 95 ]; then e="😄"; elif [ "$pct" -ge 80 ]; then e="🙂"; elif [ "$pct" -ge 60 ]; then e="😐"; else e="😟"; fi
  if [ "$pb" -gt 0 ]; then txt="😟 $pb"; cl=probleme
  elif [ $n -gt 0 ]; then [ "$e" = "😄" ] && e="🙂"; txt="$e $n"; cl=maj
  else txt="$e"; cl=ok; fi
  printf '{"text":"%s","tooltip":"Santé %s · %s\\n%s\\nclic : page Santé · clic droit : menu Santé","class":"%s"}\n' \
    "$txt" "${pct:-?} %" "$([ $n -gt 0 ] && echo "$n mises à jour ($a apt · $f Flatpak)" || echo "tout est à jour")" \
    "$([ "$pb" -gt 0 ] && echo "$pb problème(s) : ouvre la page Santé · " )$(age)" "$cl"
}

terminal() {   # $1 = titre, $2 = commandes
  setsid -f "$KB" --class mises-a-jour -o initial_window_width=110c -o initial_window_height=34c -e bash -c "
    printf '\e[1m🔄 %s\e[0m\n\n' '$1'; $2
    printf '\n\e[1;32m✅ Terminé\e[0m · Entrée pour fermer'; read -r" >/dev/null 2>&1
  ( sleep 3; while pgrep -f 'class mises-a-jour' >/dev/null; do sleep 2; done; "$0" verifier dire ) >/dev/null 2>&1 &   # recompte dès que la fenêtre se ferme, même fermée avec la croix
}

case "${1:-menu}" in
  etat) etat ;;
  verifier) verifier "${2:-}"; "$HOME/.config/hypr/UserScripts/BilanSante.sh" score >/dev/null 2>&1 ;;
  maj-tout)    terminal "apt + Flatpak" "sudo apt update && sudo apt full-upgrade; echo; flatpak update -y" ;;
  maj-flatpak) terminal "Flatpak" "flatpak update -y" ;;   # « verifier dire » = avec une notification du résultat
  menu)
    pkill -x rofi && exit 0
    a=$(na); f=$(nf)
    c=$(printf '%s\n' ${MENU_RETOUR:+"↩️  Retour au menu"} "⬆️  Tout mettre à jour (apt + Flatpak)" "📦  Seulement Flatpak (sans mot de passe)" "🔍  Voir la liste" "↻   Vérifier maintenant" "🛡️  Mise à jour KooL (sauvegarde / réparation)" \
        | menu "🔄 Mises à jour" "$a apt · $f Flatpak · $(age)" 640 6) || exit 0
    case "$c" in
      "❓"*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" sante >/dev/null 2>&1; exit 0 ;;
      "↩️  Retour au menu") setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; exit 0 ;;
      *"Tout mettre"*) terminal "apt + Flatpak" "sudo apt update && sudo apt full-upgrade; echo; flatpak update -y" ;;
      *"Seulement Flatpak"*) terminal "Flatpak" "flatpak update -y" ;;
      *"Voir la liste"*)
        { [ "$a" -gt 0 ] && { echo "━━ apt ($a) ━━"; cat "$C/apt"; }; [ "$f" -gt 0 ] && { echo "━━ Flatpak ($f) ━━"; cat "$C/flatpak"; }; [ $((a+f)) -eq 0 ] && echo "✅ Tout est à jour"; } \
          | menu "🔍 Liste" "$(age)" 820 14 >/dev/null; exec "$0" menu ;;
      *"Mise à jour KooL"*) export MENU_RETOUR="MENU_RETOUR=$(printf %q "${MENU_RETOUR:-}") bash $(printf %q "$0") menu"; exec bash "$HOME/.config/hypr/UserScripts/MajKool.sh" menu ;;
      *"Vérifier"*) notify-send -a "Mises à jour" -t 2000 "↻ Vérification…"; rm -f "$C/notifie"; verifier dire ;;
    esac ;;
esac
