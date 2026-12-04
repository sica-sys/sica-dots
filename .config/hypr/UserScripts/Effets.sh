#!/usr/bin/env bash
# 🪄 Effets de fenêtres Hyprland 0.57 : gouttes (variantes de flou), wobble, glow, flou de mouvement.
# Super+Z → 🎨 Personnalisation → 🪄 Effets.  Chaque choix est appliqué tout de suite ET gardé après redémarrage :
#   réglages  : ~/.local/state/effets.conf        (clé=valeur)
#   valeurs d'origine de Hyprland : ~/.local/state/effets.base  (lues une seule fois)
#   mémo Lua  : ~/.local/state/effets-memo.lua    (relu à chaque chargement par user_decorations.lua)
U="$HOME/.config/hypr/UserScripts"; S="$HOME/.local/state"; C="$S/effets.conf"; B="$S/effets.base"; M="$S/effets-memo.lua"
mkdir -p "$S"; touch "$C"
T="$(bash "$U/RofiMenus.sh" 2>/dev/null)"; TO=(); [ -f "$T" ] && TO=(-theme "$T")
get() { local v; v=$(grep -E "^$1=" "$C" 2>/dev/null | tail -1 | cut -d= -f2-); echo "${v:-$2}"; }
set_() { sed -i "/^$1=/d" "$C"; echo "$1=$2" >> "$C"; }
opt() { hyprctl -j getoption "$1" 2>/dev/null | jq -r '.float // .int // .str // empty'; }

# valeurs d'origine : lues une seule fois par clé (servent de « normal » pour que les crans soient relatifs à Hyprland)
touch "$B"
for kv in wobble_intensity:decoration:wobble:intensity drops_speed:decoration:blur:drops:speed heat_shimmer_speed:decoration:blur:heat_shimmer:speed \
          aurora_speed:decoration:blur:aurora:speed water_speed:decoration:blur:water:speed fluid_jar_speed:decoration:blur:fluid_jar:speed \
          motion_samples:decoration:motion_blur:samples glow_range:decoration:glow:range; do
  k=${kv%%:*}; grep -q "^$k=" "$B" || echo "$k=$(opt "${kv#*:}")" >> "$B"
done
base() { local v; v=$(grep -E "^$1=" "$B" | cut -d= -f2-); case "$v" in ""|0|0.0|null) echo "$2" ;; *) echo "$v" ;; esac; }
mul() { awk -v a="$1" -v b="$2" 'BEGIN{printf "%.3f", a*b}'; }

VARIANTES=("kawase|⚪ Flou normal (sans effet)|le flou classique" "drops|💧 Gouttes de pluie|animé : des gouttes coulent sur le flou" "glass|🪟 Verre|le flou se déforme comme du verre épais" "acrylic|🧊 Acrylique|aspect vitré, très discret (baisse la clarté pour le voir)" "heat_shimmer|🔥 Brume de chaleur|animé : l'image derrière ondule doucement" "aurora|🌌 Aurore|animé : ondulation verticale avec des dégradés" "haze|🌫️ Brume|reflets nacrés, statique" "ripple|〰️ Ondulations|réagit au CLIC : des ronds se propagent" "water|🌊 Eau|réagit au pointeur / au clic" "fluid_jar|🫙 Fluide|animé : liquide dans un bocal (peut être instable)")
nom_variante() { local v="$1" e; for e in "${VARIANTES[@]}"; do [ "${e%%|*}" = "$v" ] && { e=${e#*|}; echo "${e%%|*}"; return; }; done; echo "$v"; }
indice_variante() { local v="$1" e; for e in "${VARIANTES[@]}"; do [ "${e%%|*}" = "$v" ] && { echo "${e##*|}"; return; }; done; }
ANIM=("figé" "lent" "normal" "rapide"); ANIMX=(0 0.5 1 2)
WOB=("Très léger" "Doux" "Moyen" "Fort" "Maximum"); WOBX=(0.25 0.5 1 1.75 3)
GLR=("Petit" "Moyen" "Grand"); GLRV=(8 16 28)
MOT=("Faible" "Moyenne" "Haute"); MOTV=(4 8 16)
onoff() { [ "$1" = on ] && echo ON || echo OFF; }

appliquer() {   # écrit le mémo Lua + l'applique en direct
  local var sp wo wi gl gr gc gi mo ms vb
  var=$(get variante drops); sp=$(mul "$(base "${var}_speed" 1)" "${ANIMX[$(get anim 0)]}")
  case "$var" in drops|heat_shimmer|aurora|water|fluid_jar) vb=", $var = { speed = $sp }" ;; *) vb="" ;; esac
  wo=$(get wobble on); wi=$(mul "$(base wobble_intensity 1)" "${WOBX[$(get wobble_niv 2)]}")
  gl=$(get glow off); gr=${GLRV[$(get glow_niv 1)]}
  if [ "$(get glow_cava on)" = on ]; then   # suit la couleur Cava du moment
    gc=$(python3 -c "import sys;sys.path.insert(0,'$U');import CouleurCava as c;print('%02x%02x%02x'%c.accent())" 2>/dev/null); gc=${gc:-c678dd}
    gi="${gc}66"; gc="${gc}ee"
  else gc=$(get glow_couleur "33ccffee"); gi=$(get glow_inactif "$gc"); fi
  mo=$(get motion off); ms=${MOTV[$(get motion_niv 1)]}
  if [ "$(get tout on)" = off ]; then var=kawase; vb=""; wo=off; gl=off; mo=off; fi   # interrupteur général coupé : plus aucun effet
  [ "$wo" = on ] && wo=true || wo=false; [ "$gl" = on ] && gl=true || gl=false; [ "$mo" = on ] && mo=true || mo=false
  local lua
  lua="{ blur = { variant = \"$var\"$vb },
 wobble = { enabled = $wo, intensity = $wi },
 glow = { enabled = $gl, range = $gr, color = \"rgba($gc)\", color_inactive = \"rgba($gi)\" },
 motion_blur = { enabled = $mo, samples = $ms } }"
  printf 'return %s\n' "$lua" > "$M"
  hyprctl eval "hl.config({ decoration = $lua })" >/dev/null 2>&1
  local err; err=$(hyprctl configerrors 2>/dev/null | grep -iE "decoration|wobble|glow|blur|motion" | head -3)
  [ -n "$err" ] && notify-send -u critical "🪄 Effets : un réglage est refusé" "$err"
}
pipette() { sleep 0.3; hyprpicker -f hex 2>/dev/null | grep -oE '#[0-9a-fA-F]{6}' | tail -1; }
choisir() {   # $1 titre · le reste = lignes ; rend le numéro choisi (0 = première ligne de choix)
  # 01/12 : la ligne « ❓ Comment ça marche ? » n'est plus montrée (demande de Sica) ; les numéros rendus restent les mêmes
  local t="$1"; shift
  local cache=0; [ "${1:-}" = "❓  Comment ça marche ?" ] && { cache=1; shift; }
  local r; r=$(printf '%s\n' "$@" | rofi -dmenu -i -no-custom -format i -p "$t" "${TO[@]}" \
    -theme-str 'window { width: 820px; } listview { lines: 12; columns: 1; } element-icon { enabled: false; }')
  [ -n "$r" ] && echo $((r + cache))
}
AIDE="🪄 Effets de fenêtres

• 💧 Style du flou : certains styles réagissent au CLIC (ondulations, eau) ou bougent tout seuls (aurore, brume de chaleur, fluide) ; la notification dit ce qu'il faut attendre. Le flou derrière les fenêtres peut prendre 9 aspects (gouttes de pluie, verre, aurore…). Il se voit surtout si une fenêtre est un peu transparente et que le fond est sombre.
• ⏱️ Animation : figé = très léger pour le PC ; plus ça bouge, plus ça demande à la carte graphique.
• 🌀 Wobble : les fenêtres ondulent quand tu les déplaces. 5 intensités.
• ✨ Glow : un halo (couleur = Cava du moment si « suivre Cava » est ON, sinon pipette) de couleur à l'intérieur des bords de la fenêtre (différent de l'ombre, qui est à l'extérieur). Couleur à la pipette.
• 🏃 Flou de mouvement : traînée pendant qu'on déplace une fenêtre.
• Force du flou, opacité : Super+Alt+O et Super+Ctrl+O.
• 🧪 Aperçu : tout couper 10 secondes, puis tout remettre.
• ↺ Remettre : efface ces réglages ; au prochain rechargement tu retrouves ceux du fichier de config.
Tout est gardé après redémarrage."

sous_wobble() {
  while true; do
    local i; i=$(choisir "🌀 Wobble" "❓  Comment ça marche ?" "↩️  Retour" "⏻  Wobble : $(onoff "$(get wobble on)") · clic = changer" \
      "$([ "$(get wobble_niv 2)" = 0 ] && echo ●  || echo ○)  ${WOB[0]}" "$([ "$(get wobble_niv 2)" = 1 ] && echo ●  || echo ○)  ${WOB[1]}" \
      "$([ "$(get wobble_niv 2)" = 2 ] && echo ●  || echo ○)  ${WOB[2]}" "$([ "$(get wobble_niv 2)" = 3 ] && echo ●  || echo ○)  ${WOB[3]}" \
      "$([ "$(get wobble_niv 2)" = 4 ] && echo ●  || echo ○)  ${WOB[4]} · style Compiz")
    case "$i" in
      "") return ;; 0) rofi -e "$AIDE" "${TO[@]}" ;; 1) return ;;
      2) [ "$(get wobble on)" = on ] && set_ wobble off || set_ wobble on; appliquer ;;
      [3-7]) set_ wobble_niv $((i-3)); set_ wobble on; appliquer; notify-send -u low "🌀 Wobble : ${WOB[$((i-3))]}" "déplace une fenêtre pour juger" ;;
    esac
  done
}

[ "$1" = --reappliquer ] && { appliquer; exit 0; }
while true; do
  v=$(get variante drops); an=$(get anim 0); gn=$(get glow_niv 1); mn=$(get motion_niv 1)
  i=$(choisir "🪄 Effets" \
    "❓  Comment ça marche ?" "↩️  Retour" \
    "⏻  Tous les effets : $(onoff "$(get tout on)") · clic = tout couper / tout remettre" \
    "💧  Flou : style « $(nom_variante "$v") » · clic = choisir" \
    "⏱️  Animation du flou : ${ANIM[$an]} · clic = changer" \
    "🌀  Wobble : $(onoff "$(get wobble on)") · $(get wobble_niv 2 | awk -v n="${WOB[0]}|${WOB[1]}|${WOB[2]}|${WOB[3]}|${WOB[4]}" 'BEGIN{split(n,a,"|")}{print a[$1+1]}')" \
    "✨  Glow (halo intérieur) : $(onoff "$(get glow off)") · taille ${GLR[$gn]}" \
    "🎵  Glow : suivre la couleur Cava : $(onoff "$(get glow_cava on)") · clic = changer" \
    "🎯  Couleur du glow (pipette, coupe le suivi Cava)" \
    "🎯  Couleur du glow des fenêtres inactives (pipette, coupe le suivi Cava)" \
    "🏃  Flou de mouvement : $(onoff "$(get motion off)") · qualité ${MOT[$mn]}" \
    "🧪  Aperçu : tout couper 10 s puis tout remettre" \
    "↺  Remettre (effacer ces réglages)")
  case "$i" in
    "") exit 0 ;;
    0) rofi -e "$AIDE" "${TO[@]}" -theme-str 'window { width: 900px; }' ;;
    1) exec bash "$U/BureauMenu.sh" perso ;;
    2) [ "$(get tout on)" = on ] && set_ tout off || set_ tout on; appliquer
       notify-send -u low "⏻ Effets : $(onoff "$(get tout on)")" "$([ "$(get tout on)" = on ] && echo 'tes réglages sont remis' || echo 'tout est coupé, tes réglages sont gardés')" ;;
    3) names=(); for e in "${VARIANTES[@]}"; do n=${e#*|}; names+=("${n%%|*} · ${n##*|}"); done
       k=$(choisir "💧 Style du flou" "${names[@]}")
       if [ -n "$k" ]; then
         v=${VARIANTES[$k]%%|*}; set_ variante "$v"
         case "$v" in heat_shimmer|aurora|water|fluid_jar) set_ anim 2 ;; esac   # « figé » rendrait ces styles invisibles : on les anime d'office
         appliquer; sleep 0.3
         notify-send -u low "💧 $(nom_variante "$v")" "$(indice_variante "$v")"
       fi ;;
    4) k=$(choisir "⏱️ Animation" "figé · le plus léger" "lent" "normal" "rapide · demande plus au GPU"); [ -n "$k" ] && { set_ anim "$k"; appliquer; } ;;
    5) sous_wobble ;;
    6) if [ "$(get glow off)" = on ]; then
         k=$(choisir "✨ Glow" "⏻  Couper le glow" "Petit" "Moyen" "Grand")
         case "$k" in 0) set_ glow off ;; [1-3]) set_ glow_niv $((k-1)) ;; esac
       else set_ glow on; fi
       appliquer ;;
    7) [ "$(get glow_cava on)" = on ] && set_ glow_cava off || set_ glow_cava on; appliquer ;;
    8) h=$(pipette); [ -n "$h" ] && { set_ glow_cava off; set_ glow_couleur "${h#\#}ee"; appliquer; notify-send -u low "✨ Glow" "couleur $h"; } ;;
    9) h=$(pipette); [ -n "$h" ] && { set_ glow_cava off; set_ glow_inactif "${h#\#}99"; appliquer; notify-send -u low "✨ Glow inactif" "couleur $h"; } ;;
    10) if [ "$(get motion off)" = on ]; then
         k=$(choisir "🏃 Flou de mouvement" "⏻  Couper" "Faible" "Moyenne" "Haute")
         case "$k" in 0) set_ motion off ;; [1-3]) set_ motion_niv $((k-1)) ;; esac
       else set_ motion on; fi
       appliquer ;;
    11) hyprctl eval "hl.config({ decoration = { wobble = { enabled = false }, glow = { enabled = false }, motion_blur = { enabled = false }, blur = { drops = { speed = 0 } } } })" >/dev/null 2>&1
       ( sleep 10; "$0" --reappliquer ) >/dev/null 2>&1 &
       notify-send -u low "🧪 Effets coupés 10 s" "ils reviennent tout seuls"; exit 0 ;;
    12) rm -f "$C" "$M"; hyprctl reload >/dev/null 2>&1; notify-send -u low "↺ Effets remis" "réglages du fichier de config"; exit 0 ;;
  esac
done
