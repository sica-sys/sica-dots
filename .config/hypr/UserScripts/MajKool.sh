#!/usr/bin/env bash
# 🛡️ Mise à jour KooL : AVANT (photo) · APRÈS (réparation) · rapport en couleur · comparer · nettoyer
#   MajKool.sh menu | avant | apres | rapport | comparer | nettoyer | etat | fenetre <action>
C="$HOME/.config"; H="$C/hypr"; U="$H/UserScripts"
KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
EXCL='/v[0-9]+\.[0-9]|: v[0-9]+\.[0-9]|wallpaper_effects|wallust|\.pyc|__pycache__|/\.cache|LegacyConfigs|\.current_wallpaper|\.initial_startup|\.bak|~$|rapport-maj|apres-maj'
VERT=$'\e[32m'; JAUNE=$'\e[33m'; BLEU=$'\e[34m'; ROUGE=$'\e[31m'; GRIS=$'\e[90m'; GRAS=$'\e[1m'; RAZ=$'\e[0m'

derniere_sauvegarde() {   # la sauvegarde de copy.sh la plus récente (hypr-backup-back-up_MMJJ_HHMM) ; jamais hypr-backup-lua-…
  local d; d="$(ls -d "$C"/hypr-backup-back-up_* 2>/dev/null | sort | tail -1)"
  if [ -n "$d" ] && [ -d "$d/UserScripts" ]; then echo "$d"; return; fi
  ls -dt "$C"/hypr-* 2>/dev/null | grep -v 'hypr-backup-lua' | while read -r d; do [ -d "$d/UserScripts" ] && { echo "$d"; break; }; done
}
suffixe() { case "$1" in *hypr-backup-*) echo "${1##*hypr-backup-}";; esac; }
quand() { local x="${1#back-up_}"; [ ${#x} -ge 9 ] && echo "${x:2:2}/${x:0:2} ${x:5:2}h${x:7:2}" || echo "?"; }

etat() {
  local B S; B="$(derniere_sauvegarde)"; S="$(suffixe "$B")"
  if [ -n "$S" ]; then echo "Dernière sauvegarde de copy.sh : $(quand "$S") · « Réparer » remet tes réglages dessus"
  elif [ -n "$B" ]; then echo "Sauvegarde de copy.sh trouvée : $(basename "$B")"
  else echo "Aucune sauvegarde KooL : elle apparaît après « copy.sh --upgrade »"; fi
}

avant() { bash "$U/SauvegardeConfig.sh" avantmaj; }

apres() {
  local B S REP SEUIL n=0 f
  B="$(derniere_sauvegarde)"
  [ -n "$B" ] || { echo "❌ Je ne trouve pas la sauvegarde de copy.sh (~/.config/hypr-…). Lance d'abord la mise à jour KooL."; return 1; }
  S="$(suffixe "$B")"
  echo "Sauvegarde utilisée : $B"
  REP="$(ls -t "$B"/v[0-9]* 2>/dev/null | tail -1)"; [ -n "$REP" ] || REP="$B/initial-boot.sh"
  echo; echo "== 1. Tes fichiers perso (scripts, menus, règles…) =="
  if [ -e "$REP" ]; then
    SEUIL="@$(( $(stat -c %Y "$REP") + 3600 ))"
    while read -r f; do
      f="${f#./}"
      case "$f" in configs/system_keybinds.lua|lua/keybinds.lua) continue;; esac
      mkdir -p "$H/$(dirname "$f")"; cp -a "$B/$f" "$H/$f"; n=$((n+1))
    done < <(cd "$B" && find . -type f -newermt "$SEUIL" ! -path './wallpaper_effects/*' ! -path './wallust/*' ! -path '*/wallust/*' \
      ! -path './LegacyConfigs/*' ! -name '.current_wallpaper*' ! -name '.initial_startup_done' ! -name '*.pyc' ! -path '*__pycache__*')
    echo "ok : $n fichiers remis en place"
  else echo "⚠️ repère de version introuvable : étape ignorée"; fi
  echo; echo "== 2. Raccourcis (Super+W, Super+Maj+W, descriptions en français) =="
  if [ -f "$B/configs/system_keybinds.lua" ]; then
    cp -b "$B/configs/system_keybinds.lua" "$H/configs/system_keybinds.lua" && echo "ok : ton fichier remis (celui de KooL gardé en system_keybinds.lua~)"
  else echo "⚠️ ancien system_keybinds.lua introuvable"; fi
  if [ -n "$S" ]; then
    echo; echo "== 3. Thèmes rofi =="
    [ -d "$C/rofi-backup-$S" ] && { mkdir -p "$C/rofi"; cp -rn "$C/rofi-backup-$S/." "$C/rofi/" 2>/dev/null; echo "ok (rien d'écrasé)"; } || echo "(pas de sauvegarde rofi)"
    echo; echo "== 4. Dock =="
    [ -f "$C/nwg-dock-hyprland-backup-$S/style.css" ] && cp -b "$C/nwg-dock-hyprland-backup-$S/style.css" "$C/nwg-dock-hyprland/style.css" && echo "ok" || echo "(rien à faire)"
    echo; echo "== 5. wlogout (la version de KooL est gardée dans wlogout.apres-maj) =="
    if [ -d "$C/wlogout-backup-$S" ]; then rm -rf "$C/wlogout.apres-maj"; cp -a "$C/wlogout" "$C/wlogout.apres-maj" 2>/dev/null; cp -a "$C/wlogout-backup-$S/." "$C/wlogout/" && echo ok; else echo "(rien à faire)"; fi
    echo; echo "== 6. Thèmes Kvantum / qt5ct / qt6ct =="
    for d in Kvantum qt5ct qt6ct; do [ -d "$C/$d-backup-$S" ] && cp -rn "$C/$d-backup-$S/." "$C/$d/" 2>/dev/null && echo "$d ok"; done
  else echo; echo "(pas de dossiers *-backup-… : rofi/dock/wlogout/Qt non touchés)"; fi
  echo; echo "== 7. Droits d'exécution + rechargement =="
  find "$H/UserScripts" "$H/scripts" "$C/fastfetch" -type f \( -name '*.sh' -o -name '*.py' \) -exec chmod +x {} + 2>/dev/null
  command -v hyprctl >/dev/null && hyprctl reload >/dev/null 2>&1
  echo "ok"
  echo; echo "✅ Terminé. Déconnecte-toi puis reconnecte-toi (ou redémarre) pour tout prendre en compte."
}

# remplit $T/diff (KooL a modifié) · $T/nouveau (nouveau chez KooL) · $T/disparu (dans ta sauvegarde, plus là) · $T/total
analyse() {
  local B S b n d l x dir nm rel; B="$(derniere_sauvegarde)"; S="$(suffixe "$B")"
  T="$(mktemp -d)"; : > "$T/diff"; : > "$T/nouveau"; : > "$T/disparu"; : > "$T/toi"; echo 0 > "$T/total"
  [ -n "$S" ] || return 1
  local MARQ; MARQ="$(ls -t "$H"/v[0-9]* 2>/dev/null | head -1)"    # le repère de version = l'heure de la mise à jour KooL
  for b in "$C"/*-backup-"$S"; do
    [ -d "$b" ] || continue; n=$(basename "$b"); d="${n%%-backup-*}"; [ -d "$C/$d" ] || continue
    echo $(( $(cat "$T/total") + $(find "$b" -type f 2>/dev/null | grep -v -E "$EXCL" | wc -l) )) > "$T/total"
    while IFS= read -r l; do
      case "$l" in
        "Files "*" differ") x="${l#Files }"; x="${x%% and *}"; rel="${x#$b/}"
          if [ -n "$MARQ" ] && [ "$C/$d/$rel" -nt "$MARQ" ]; then echo "$d|$rel" >> "$T/toi"; else echo "$d|$rel" >> "$T/diff"; fi ;;
        "Only in $b"*) x="${l#Only in }"; dir="${x%%: *}"; nm="${x#*: }"; rel="${dir#$b}/$nm"; echo "$d|${rel#/}" >> "$T/disparu" ;;
        "Only in $C/$d"*) x="${l#Only in }"; dir="${x%%: *}"; nm="${x#*: }"; rel="${dir#$C/$d}/$nm"; echo "$d|${rel#/}" >> "$T/nouveau" ;;
      esac
    done < <(LC_ALL=C diff -rq "$b" "$C/$d" 2>/dev/null | grep -v -E "$EXCL")
  done
}

montre() {   # $1 titre couleur · $2 fichier · $3 couleur · $4 note
  local n; n=$(grep -c . "$2"); [ "$n" -gt 0 ] || return 0
  printf '\n%s%s%s %s(%s)%s\n' "$3" "$1" "$RAZ" "$GRIS" "$n" "$RAZ"; [ -n "$4" ] && printf '%s  %s%s\n' "$GRIS" "$4" "$RAZ"
  head -14 "$2" | sed "s#^\([^|]*\)|#   $3\1$RAZ/#"; [ "$n" -gt 14 ] && printf '   %s… et %s autres (liste complète : %s)%s\n' "$GRIS" "$((n-14))" "$H/rapport-maj.txt" "$RAZ"
}

rapport() {
  local B S nd nn nx nt tot ident
  B="$(derniere_sauvegarde)"; S="$(suffixe "$B")"
  [ -n "$S" ] || { echo "Aucune sauvegarde de copy.sh trouvée (elle apparaît après « copy.sh --upgrade »)."; return 1; }
  analyse
  nt=$(grep -c . "$T/toi"); nd=$(grep -c . "$T/diff"); nn=$(grep -c . "$T/nouveau"); nx=$(grep -c . "$T/disparu"); tot=$(cat "$T/total"); ident=$((tot - nd - nt - nx)); [ $ident -lt 0 ] && ident=0
  { echo "# Sauvegarde du $(quand "$S") — ce que la mise à jour KooL a changé"; echo "## modifiés par KooL"; sed 's#|#/#' "$T/diff"; echo "## modifiés par toi depuis la maj"; sed 's#|#/#' "$T/toi"; echo "## nouveaux chez KooL"; sed 's#|#/#' "$T/nouveau"; echo "## dans ta sauvegarde, plus présents"; sed 's#|#/#' "$T/disparu"; } > "$H/rapport-maj.txt"
  printf '%s📋 Ce que la mise à jour KooL a changé%s  %s(sauvegarde du %s)%s\n\n' "$GRAS" "$RAZ" "$GRIS" "$(quand "$S")" "$RAZ"
  printf '%s■ %s identiques à ta sauvegarde%s   %s■ %s modifiés par KooL%s   %s■ %s nouveaux chez KooL%s   %s■ %s disparus%s   %s■ %s modifiés par toi depuis%s\n' "$VERT" "$ident" "$RAZ" "$JAUNE" "$nd" "$RAZ" "$BLEU" "$nn" "$RAZ" "$ROUGE" "$nx" "$RAZ" "$GRIS" "$nt" "$RAZ"
  montre "🟡 KooL a modifié ces fichiers (ton ancien est gardé dans la sauvegarde)" "$T/diff" "$JAUNE" "→ menu « Comparer » : voir côte à côte, garder le tien ou celui de KooL"
  montre "⚪ Modifiés par TOI depuis la mise à jour (normal, rien à comparer)" "$T/toi" "$GRIS" ""
  montre "🔵 Nouveau chez KooL (rien à faire)" "$T/nouveau" "$BLEU" ""
  montre "🔴 Dans ta sauvegarde mais plus là" "$T/disparu" "$ROUGE" ""
  rm -rf "$T"
}

comparer() {
  local B S L c k old new TT O; B="$(derniere_sauvegarde)"; S="$(suffixe "$B")"
  [ -n "$S" ] || { notify-send -a "Mise à jour KooL" "Aucune sauvegarde de copy.sh trouvée"; return 1; }
  analyse; L="$T/diff"
  [ -s "$L" ] || { notify-send -a "Mise à jour KooL" "✅ Rien à comparer" "KooL n'a modifié aucun de tes fichiers"; rm -rf "$T"; return 0; }
  TT="$(bash "$U/RofiMenus.sh")"; O=(); [ -f "$TT" ] && O=(-theme "$TT")
  while true; do
    c=$(sed 's#|#/#' "$L" | rofi -dmenu -i -no-custom -p "🟡 Comparer" "${O[@]}" -mesg "Choisis un fichier modifié par KooL (Échap pour finir)" -theme-str 'window { width: 820px; } listview { lines: 12; } element-icon { enabled: false; }') || break
    k=$(printf '%s\n' "👀  Voir les différences" "↩️  Garder le MIEN (ma sauvegarde)" "🆕  Garder celui de KooL" \
        | rofi -dmenu -i -no-custom -p "$c" "${O[@]}" -theme-str 'window { width: 640px; } listview { lines: 3; } element-icon { enabled: false; }') || continue
    d="${c%%/*}"; rel="${c#*/}"; old="$C/$d-backup-$S/$rel"; new="$C/$d/$rel"
    case "$k" in
      *"Voir"*) setsid -f "$KB" --class maj-kool -e bash -c "diff -u --color=always '$old' '$new' | less -R" >/dev/null 2>&1 ;;
      *"MIEN"*) cp -b "$old" "$new" && notify-send -a "Mise à jour KooL" "↩️ Ton fichier remis" "$c (celui de KooL gardé en ~)"; grep -vxF "$(echo "$c" | sed 's#/#|#')" "$L" > "$L.n"; mv "$L.n" "$L" ;;
      *"KooL"*) notify-send -a "Mise à jour KooL" "🆕 Celui de KooL gardé" "$c" ;;
    esac
  done
  rm -rf "$T"
}

nettoyer() {
  local B S g n ok=0 dest d
  B="$(derniere_sauvegarde)"; S="$(suffixe "$B")"
  printf '%s🧹 Nettoyer les vieilles copies%s\n%sRien n'"'"'est supprimé : tout est DÉPLACÉ (tu peux tout remettre).%s\n' "$GRAS" "$RAZ" "$GRIS" "$RAZ"
  [ -n "$S" ] || { echo "Je ne trouve pas de sauvegarde récente de copy.sh : je ne touche à rien."; return 1; }
  printf '\n%sDernière génération gardée : %s%s\n' "$VERT" "$(quand "$S")" "$RAZ"
  local A="$(mktemp)"
  ls -d "$C"/*-backup-back-up_* 2>/dev/null | grep -v -- "-backup-$S\$" > "$A"
  ls -d "$C"/hypr-backup-lua-* 2>/dev/null | sort | head -n -1 >> "$A"
  n=$(grep -c . "$A")
  printf '\n%s📂 ~/.config : %s dossiers de sauvegarde plus anciens%s\n' "$JAUNE" "$n" "$RAZ"
  sed "s#$C/#   #" "$A" | head -60
  if [ "$n" -gt 0 ]; then
    dest="$HOME/vieilles-copies-config"
    read -r -p $'\nDéplacer ces '"$n"$' dossiers vers ~/vieilles-copies-config ? [o/N] ' g
    case "$g" in o|O|oui) mkdir -p "$dest"; while read -r d; do mv "$d" "$dest/"; done < "$A"; echo "✅ Déplacés : $dest"; ok=1;; *) echo "Annulé.";; esac
  fi
  rm -f "$A"
  local J="$(mktemp)"
  find "$U" -maxdepth 1 \( -name '.diag-deco.txt' -o -name '.nvim-test.txt' -o -name '.pro-test.txt' -o -name '.sp-test.txt' -o -name '.test-bordure.txt' \
      -o -name 'burp-deb*.txt' -o -name 'bulle-setup-deb.txt' -o -name '*.bak-*' -o -name '.recap-corrige.md' -o -name '.README-depot.md.bak' -o -name '__pycache__' \
      -o -name 'AvantMajKool.sh' -o -name 'RestaurerApresMaj.sh' \) 2>/dev/null | sort > "$J"
  n=$(grep -c . "$J")
  printf '\n%s📜 UserScripts : %s fichiers de test, brouillons ou anciennes versions%s\n' "$JAUNE" "$n" "$RAZ"
  sed "s#$U/#   #" "$J"
  if [ "$n" -gt 0 ]; then
    read -r -p $'\nLes déplacer dans UserScripts/_to_delete ? [o/N] ' g
    case "$g" in o|O|oui) mkdir -p "$U/_to_delete"; while read -r d; do mv "$d" "$U/_to_delete/"; done < "$J"; echo "✅ Déplacés : $U/_to_delete (supprime ce dossier quand tout va bien)";; *) echo "Annulé.";; esac
  fi
  rm -f "$J"
}

terminal() {   # $1 = titre, $2 = action
  setsid -f "$KB" --class maj-kool -o initial_window_width=120c -o initial_window_height=38c -e bash -c "
    printf '\e[1m🛡️ %s\e[0m\n\n' '$1'; bash '$0' $2
    printf '\n\e[1;32m✅ Fini\e[0m · Entrée pour fermer'; read -r" >/dev/null 2>&1
}

case "${1:-menu}" in
  avant) avant ;;
  apres) apres ;;
  rapport) rapport ;;
  comparer) comparer ;;
  nettoyer) nettoyer ;;
  etat) etat ;;
  fenetre)
    case "${2:-}" in
      apres) terminal "Réparation après la mise à jour KooL" apres ;;
      rapport) terminal "Ce que la mise à jour a changé" rapport ;;
      nettoyer) terminal "Nettoyer les vieilles copies" nettoyer ;;
      comparer) comparer ;;
    esac ;;
  menu)
    pkill -x rofi && exit 0
    T0="$(bash "$U/RofiMenus.sh")"; O=(); [ -f "$T0" ] && O=(-theme "$T0")
    c=$(printf '%s\n' "❓  Comment ça marche ?" ${MENU_RETOUR:+"↩️  Retour"} "🛟  AVANT la mise à jour : photo complète" "🔁  APRÈS la mise à jour : tout réparer" "📋  Voir ce que la maj a changé" "🟡  Comparer : garder le mien ou celui de KooL" "⏪  Remonter le temps (Super+Ctrl+Z)" "🧹  Nettoyer les vieilles copies" \
      | rofi -dmenu -i -no-custom -p "🛡️ Mise à jour KooL" "${O[@]}" \
        -theme-str 'window { width: 760px; } listview { lines: 8; } element-icon { enabled: false; }' \
        -mesg "$(etat)") || exit 0
    case "$c" in
      "❓"*) setsid -f python3 "$U/Guide.py" majkool >/dev/null 2>&1 ;;
      "↩️"*) setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1 ;;
      *"AVANT"*) setsid -f bash "$U/SauvegardeConfig.sh" avantmaj >/dev/null 2>&1 ;;
      *"APRÈS"*) terminal "Réparation après la mise à jour KooL" apres ;;
      *"Voir ce que"*) terminal "Ce que la mise à jour a changé" rapport ;;
      *"Comparer"*) comparer ;;
      *"Remonter"*) setsid -f bash "$U/BilanSante.sh" >/dev/null 2>&1 ;;
      *"Nettoyer"*) terminal "Nettoyer les vieilles copies" nettoyer ;;
    esac ;;
esac
