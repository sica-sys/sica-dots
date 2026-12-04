#!/usr/bin/env bash
# 🧮 Calculatrice et convertisseur malin dans Rofi (Super+Ctrl+C ou menu Bureau)
# On écrit en français : « 20 € en $ », « 5 km en miles », « 72 °F en °C », « 1,5 Go en Mo », « 25 % de 1840 », « 2h30 en min »
# 1re ligne : 🧮 Carnet de calcul (Carnet.py) : plusieurs lignes, variables, somme, moyenne
# Entrée = calcule, affiche le résultat et le copie · la fenêtre reste ouverte pour enchaîner · Échap = fermer
# Moteur : qalc (libqalculate) · taux des devises mis à jour une fois par jour
ETAT="$HOME/.local/state"; HIST="$ETAT/calcul-historique"; mkdir -p "$ETAT"; touch "$HIST"
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; O=(); [ -f "$T" ] && O=(-theme "$T")
command -v qalc >/dev/null || { notify-send -a Calcul "❌ qalc manquant" "À installer : sudo apt install qalc"; exit 1; }
pkill -x rofi && exit 0

# taux de change : mise à jour en fond, une fois par jour
[ -n "$(find "$ETAT/calcul-taux" -mmin -1440 2>/dev/null)" ] || { touch "$ETAT/calcul-taux"; setsid -f qalc -e 1 >/dev/null 2>&1; }

vers_qalc() {   # français → qalc
  sed -E -e 's/([0-9]),([0-9])/\1.\2/g' \
         -e 's/ (en|vers|=>|->) / to /g' \
         -e 's/%[[:space:]]*(de|du|des|d’|d'"'"')[[:space:]]*/% * /g' \
         -e 's/€/EUR/g; s/\$/USD/g; s/£/GBP/g; s/¥/JPY/g' \
         -e 's/\b([0-9.]+)[[:space:]]*h[[:space:]]*([0-9]+)\b/\1 h \2 min/g' \
         -e 's/\bTo\b/TB/g; s/\bGo\b/GB/g; s/\bMo\b/MB/g; s/\bKo\b/kB/g; s/\bko\b/kB/g' \
         -e 's/\bjours?\b/d/g; s/\bheures?\b/h/g; s/\bsemaines?\b/week/g; s/\bans?\b/year/g' <<<"$1"
}
en_francais() { # résultat qalc → affichage français
  sed -E -e 's/^(≈|=)[[:space:]]*//' -e 's/([0-9])\.([0-9])/\1,\2/g' \
         -e 's/ ?USD\b/ $/g; s/ ?EUR\b/ €/g; s/ ?GBP\b/ £/g' \
         -e 's/\bTB\b/To/g; s/\bGB\b/Go/g; s/\bMB\b/Mo/g; s/\bkB\b/Ko/g' <<<"$1"
}

CARNET="🧮  Carnet de calcul : variables, plusieurs lignes, somme…"
AIDE="❓  Comment ça marche ?"
msg="Écris en français : 20 € en \$ · 5 km en miles · 1,5 Go en Mo · 25 % de 1840 · 2h30 en min"
while :; do
  mapfile -t L < <({ [ -n "$MENU_RETOUR" ] && echo "←  Retour au menu"; echo "$CARNET"; tac "$HIST" | awk '!v[$0]++' | head -15; })
  # -format 'i|f' : numéro de la ligne choisie + texte réellement tapé (le texte tapé gagne sur les anciens calculs)
  rep=$(printf '%s\n' "${L[@]}" | rofi -dmenu -i -format 'i|f' -p "🧮" "${O[@]}" -mesg "$msg" \
      -theme-str 'listview { lines: 8; } element-icon { enabled: false; } entry { placeholder: "Calcul ou conversion…"; }') || exit 0
  idx="${rep%%|*}"; tape="${rep#*|}"
  if [ -n "$tape" ]; then
    c="$tape"
    case "${L[$idx]:-}" in "$AIDE"|"$CARNET"|"←  Retour au menu") c="${L[$idx]}" ;; esac
  else
    c="${L[$idx]:-}"
  fi
  [ -n "$c" ] || exit 0
  [ "$c" = "←  Retour au menu" ] && { setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; exit 0; }
  [ "$c" = "$AIDE" ] && exec python3 "$HOME/.config/hypr/UserScripts/Guide.py" calcul
  [ "$c" = "$CARNET" ] && { export MENU_RETOUR="${MENU_RETOUR:-$0}"; exec python3 "$HOME/.config/hypr/UserScripts/Carnet.py"; }
  if [[ "$c" == *"  =  "* ]]; then                 # une ligne de l'historique : on recopie son résultat
    r="${c##*  =  }"; printf '%s' "$r" | wl-copy
    msg="<b>= $(sed 's/&/\&amp;/g; s/</\&lt;/g' <<<"$r")</b>   <span alpha='55%'>(copié)</span>"; continue
  fi
  brut=$(qalc -t -- "$(vers_qalc "$c")" 2>&1 | tail -1)
  r=$(en_francais "$brut")
  if [ -z "$r" ] || grep -qiE 'error|erreur|warning|avertissement' <<<"$brut"; then
    msg="<span foreground='#f0997b'>Je n'ai pas compris « $(sed 's/&/\&amp;/g; s/</\&lt;/g' <<<"$c") »</span> · exemple : 20 € en \$"
    continue
  fi
  printf '%s' "$r" | wl-copy
  echo "$c  =  $r" >> "$HIST"; tail -100 "$HIST" > "$HIST.t" && mv "$HIST.t" "$HIST"
  msg="<b>$(sed 's/&/\&amp;/g; s/</\&lt;/g' <<<"$c")  =  $(sed 's/&/\&amp;/g; s/</\&lt;/g' <<<"$r")</b>   <span alpha='55%'>(copié · Ctrl+V)</span>"
done
