#!/usr/bin/env bash
# 🎥 Mode présentation : cacher ce qui est perso pendant qu'on filme (Super+Z → 🎬 Vidéo · menu Démos Super+Alt+Z)
#   Presentation.sh          → bascule on / off
#   Presentation.sh menu     → petit menu : activer / désactiver · 🌫️ Flou (zones floues en direct, flou dans une vidéo)
#   Presentation.sh on | off · Presentation.sh etat (oui/non) · Presentation.sh rec (module de la barre)
# Caché : titre de la fenêtre, titre de la musique, 👤 fiche, IP / VPN / TryHackMe (barre Cyber), notifications (Ne pas déranger),
#         fastfetch au lancement d'un terminal · Ajouté : 🎥 / 🔴 REC dans la barre
# La barre principale n'est PAS modifiée : on lance une copie temporaire allégée, la vraie revient à la sortie.
W="$HOME/.config/hypr/waybar"; C="$HOME/.cache/presentation"; mkdir -p "$C"
F="$C/actif"; TMP="$C/barre.jsonc"
lancer_barre() { pkill -x waybar; sleep 0.5; setsid -f waybar -c "$1" -s "$W/style.css" >/dev/null 2>&1; }

on() {
  # la copie allégée part de la barre FILTRÉE par le tiroir (les éléments masqués restent masqués)
  SRC="$(python3 "$HOME/.config/hypr/UserScripts/Tiroir.py" generer 2>/dev/null)"; [ -n "$SRC" ] && [ -f "$SRC" ] || SRC="$(readlink -f "$W/config")"
  python3 - "$SRC" "$TMP" "$0" <<'PY'
import re, sys
src, dst, moi = sys.argv[1:4]
s = open(src, encoding="utf-8").read()
caches = ["hyprland/window", "custom/playerctl", "custom/profil", "custom/cyber_ip", "custom/cyber_thm", "custom/cyber_nord"]
# on retire ces modules des listes modules-left / center / right (pas leurs définitions)
for m in caches:
    s = re.sub(r'"' + re.escape(m) + r'"\s*,?(?!\s*:)', "", s)
# badge 🎥 / 🔴 REC au début du centre (s'il n'y est pas déjà)
if not re.search(r'"custom/rec"\s*,?(?!\s*:)', s):
    s = re.sub(r'("modules-center"\s*:\s*\[)', r'\1 "custom/rec",', s, count=1)
rec = ('"custom/rec": { "exec": "%s rec", "return-type": "json", "interval": 1, '
       '"on-click": "%s clic", "tooltip": true },\n' % (moi, moi))
s = s.replace("{", "{\n" + rec, 1)
open(dst, "w", encoding="utf-8").write(s)
PY
  [ -s "$TMP" ] || { notify-send -a "Mode présentation" "❌ Impossible de préparer la barre"; exit 1; }
  touch "$F"
  notify-send -a "Mode présentation" -t 3000 "🎥 Mode présentation activé" "Infos perso cachées · notifications en pause · clic sur 🎥 pour sortir"
  sleep 1; command -v swaync-client >/dev/null && swaync-client -dn >/dev/null 2>&1
  lancer_barre "$TMP"
}

off() {
  rm -f "$F"
  pkill -f 'UserScripts/FlouZone.py'          # les zones floues partent avec le mode
  command -v swaync-client >/dev/null && swaync-client -df >/dev/null 2>&1
  # retour à la vraie barre par WaybarStartup.sh : il applique le filtre du tiroir (sinon les éléments masqués réapparaissent)
  pkill -x waybar; sleep 0.5; setsid -f "$HOME/.config/hypr/scripts/WaybarStartup.sh" --restart >/dev/null 2>&1
  notify-send -a "Mode présentation" -t 3000 "🎥 Mode présentation terminé" "Tout est revenu comme avant"
}

# changer de barre depuis un clic sur la barre elle-même : on sort de son groupe de processus pour ne pas être arrêté avec elle
detache() { if command -v systemd-run >/dev/null; then systemd-run --user --scope --quiet "$0" "_$1" >/dev/null 2>&1 & disown
            else setsid -f "$0" "_$1" >/dev/null 2>&1; fi; }

case "${1:-}" in
  etat) [ -f "$F" ] && echo oui || echo non ;;
  rec)   # 🔴 REC (enregistrement) > 🍅 Pomodoro > 🎥 mode présentation > rien (invisible)
    P=$(python3 "$HOME/.config/hypr/UserScripts/Pomodoro.py" etat 2>/dev/null)
    if pgrep -x wf-recorder >/dev/null; then echo '{"text":"🔴 REC","tooltip":"Enregistrement en cours · mode présentation actif","class":"rec"}'
    elif [ -n "$P" ] && ! grep -q '"text": ""' <<<"$P"; then echo "$P"
    elif [ -f "$F" ]; then echo '{"text":"🎥","tooltip":"Mode présentation actif (infos perso cachées)\nclic = quitter le mode","class":"presentation"}'
    else echo '{"text":"","tooltip":"","class":"rien"}'; fi ;;          # barre normale, pas d'enregistrement : invisible
  clic)  # clic sur le badge : ⏸/▶ le Pomodoro s'il tourne, sinon sort du mode présentation
    if python3 "$HOME/.config/hypr/UserScripts/Pomodoro.py" etat 2>/dev/null | grep -q pomodoro; then python3 "$HOME/.config/hypr/UserScripts/Pomodoro.py" pause
    elif [ -f "$F" ]; then detache off; fi ;;
  menu)
    TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"
    [ -f "$F" ] && a="🎥  Désactiver le mode présentation (actif)" || a="🎥  Activer le mode présentation"
    c=$(printf '%s\n' ${MENU_RETOUR:+"↩️  Retour"} "$a" "🌫️  Flou… (zone, fenêtre, vidéo)" "🧹  Retirer les zones floues" | rofi -dmenu -i -p "🎥 Présentation" -theme "$TH" \
        -mesg "Cache tes infos perso pour filmer · les zones floues partent à la sortie du mode")
    case "$c" in
      🎥*) [ -f "$F" ] && detache off || detache on ;;
      🌫️*) MENU_RETOUR="$0 menu" exec "$HOME/.config/hypr/UserScripts/Flou.sh" ;;
      🧹*) pkill -f 'UserScripts/FlouZone.py'; exec "$0" menu ;;
      ❓*) exec python3 "$HOME/.config/hypr/UserScripts/Guide.py" video ;;
      ↩️*) [ -n "${MENU_RETOUR:-}" ] && setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1 ;;
    esac ;;
  on)  detache on ;;
  off) detache off ;;
  _on) on ;;
  _off) off ;;
  *)   [ -f "$F" ] && detache off || detache on ;;
esac
