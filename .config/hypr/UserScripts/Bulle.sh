#!/usr/bin/env bash
# 🫧 Bulle « deb » (Bubbles) + 🐳 conteneurs Podman (Pods) — module de la barre Cyber
#   Bulle.sh etat    → JSON pour Waybar (🫧 vif = VM allumée · pâle = éteinte · 🐳N = conteneurs en marche)
#   Bulle.sh ouvrir  → va au terminal deb s'il est ouvert, sinon ouvre Bubbles
#   Bulle.sh menu    → menu Rofi (clic droit)
#   Bulle.sh podman  → sous-menu des conteneurs
U="$HOME/.config/hypr/UserScripts"
TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"
APP="de.gonicus.bubbles"
PODS="com.github.marhkb.Pods"
TERMCLASS="org.chromium.guest_os.termina.wayland.org.gnome.Console"   # terminal de la bulle (vu avec hyprctl clients)

vm_on()   { pgrep -f 'crosvm run --name deb' >/dev/null; }
classe()  { hyprctl clients -j 2>/dev/null | jq -e --arg c "$1" 'any(.[]; .class == $c)' >/dev/null; }
focus()   { hyprctl dispatch "hl.dsp.focus({ window = 'class:^($1)\$' })" >/dev/null; }   # syntaxe Lua (l'ancienne « focuswindow » est refusée)
rafraichir() { pkill -RTMIN+12 waybar; }
r()       { rofi -dmenu -i -p "$1" -theme "$TH" "${@:2}"; }
a_podman(){ command -v podman >/dev/null; }

ouvrir_bubbles() {
  if classe "$APP"; then focus "$APP"
  else setsid -f flatpak run "$APP" >/dev/null 2>&1
       vm_on || notify-send -i utilities-terminal "🫧 Bubbles" "Allume « deb » puis clique sur Terminal"
  fi
}
ouvrir_pods() {
  if flatpak info "$PODS" >/dev/null 2>&1; then setsid -f flatpak run "$PODS" >/dev/null 2>&1
  elif command -v pods >/dev/null; then setsid -f pods >/dev/null 2>&1
  else notify-send "🫙 Pods" "Pods n'est pas trouvé (Flatpak $PODS)"; fi
}
terminal_deb() {
  if classe "$TERMCLASS"; then focus "$TERMCLASS"
  else ouvrir_bubbles; fi
}
retour() {
  if [ -n "${MENU_RETOUR:-}" ]; then setsid -f bash -c "$MENU_RETOUR"
  else setsid -f "$U/CyberMenu.sh"; fi
}

case "${1:-}" in
etat)
  n=0; a_podman && n=$(podman ps -q 2>/dev/null | wc -l)
  if vm_on; then t="🫧"; e="allumée (4 cœurs · 7 Go)"; c="on"
  else t="<span alpha='40%'>🫧</span>"; e="éteinte"; c="off"; fi
  [ "$n" -gt 0 ] && t="$t 🐳$n"
  tip="🫧 Bulle deb : $e\n🐳 Podman : $n conteneur(s) en marche\n\nclic = terminal deb (ou Bubbles)\nclic droit = menu"
  printf '{"text":"%s","tooltip":"%s","class":"%s"}\n' "$t" "$tip" "$c"
  ;;

ouvrir) terminal_deb ;;

menu)
  O="❓  Comment ça marche ?\n↩️  Retour\n"
  vm_on && O+="💻  Terminal deb (user@deb)\n" || O+="▶️  Allumer la bulle deb (ouvre Bubbles)\n"
  O+="🪟  Ouvrir Bubbles (réglages, allumer / éteindre)\n"
  O+="🐳  Conteneurs Podman…\n🫙  Ouvrir Pods\n"
  O+="🤖  Expliquer la sélection (IA locale)\n"
  O+="📖  Aide-mémoire de la bulle\n"
  vm_on && O+="⏹️  Forcer l'arrêt de la VM\n"
  c=$(printf "%b" "$O" | r "🫧 Bulle")
  case "$c" in
    *Terminal*|*Allumer*) terminal_deb ;;
    *"Ouvrir Bubbles"*)   ouvrir_bubbles ;;
    *Conteneurs*)         MENU_RETOUR="$0 menu" exec "$0" podman ;;
    *"Ouvrir Pods"*)      ouvrir_pods ;;
    *Expliquer*)          sleep 0.2; exec python3 "$U/IA.py" expliquer ;;
    *Aide*)
      python3 "$U/AideBulle.py" >/dev/null 2>&1
      exec "$0" menu ;;
    *"Forcer"*)
      ok=$(printf "Non\nOui, couper la VM (comme débrancher la prise)" | r "⏹️ Sûr ? Mieux : éteindre depuis Bubbles")
      if [[ "$ok" == Oui* ]]; then
        pkill -TERM -f '/app/bin/crosvm run --name deb'; sleep 1; rafraichir
        notify-send "🫧 Bulle" "VM deb arrêtée"
      fi ;;
    *"Comment ça marche"*) exec python3 "$U/Guide.py" cyber ;;
    *Retour*) retour ;;
  esac
  rafraichir
  ;;

podman)
  if ! a_podman; then notify-send "🐳 Podman" "podman n'est pas installé"; exit 1; fi
  L=$(podman ps -a --format '{{.Names}}|{{.State}}|{{.Image}}' 2>/dev/null |
      awk -F'|' '{ e = ($2 == "running") ? "🟢" : "⚪"; sub(/^.*\//, "", $3); print e "  " $1 "   · " $3 }')
  c=$(printf "❓  Comment ça marche ?\n↩️  Retour\n%s\n🫙  Ouvrir Pods" "${L:-  (aucun conteneur)}" | r "🐳 Conteneurs")
  case "$c" in
    ""|"  (aucun"*) exit 0 ;;
    "❓"*) setsid -f python3 "$U/Guide.py" cyber >/dev/null 2>&1; exit 0 ;;
    *"Ouvrir Pods"*) ouvrir_pods; exit 0 ;;
    *Retour*) retour; exit 0 ;;
  esac
  nom=$(awk '{print $2}' <<<"$c")
  if [[ "$c" == 🟢* ]]; then
    act=$(printf "❓  Comment ça marche ?\n↩️  Retour\n💻  Terminal dans %s\n📜  Journaux\n🔁  Redémarrer\n⏹️  Arrêter" "$nom" | r "🐳 $nom")
  else
    act=$(printf "❓  Comment ça marche ?\n↩️  Retour\n▶️  Démarrer + terminal\n▶️  Démarrer" | r "🐳 $nom")
  fi
  sh_in="podman exec -it $nom sh -c 'command -v bash >/dev/null && exec bash || exec sh'"
  case "$act" in
    "❓"*) setsid -f python3 "$U/Guide.py" cyber >/dev/null 2>&1; exit 0 ;;
    *"+ terminal"*) podman start "$nom" >/dev/null && setsid -f kitty -T "🐳 $nom" -e bash -c "$sh_in" ;;
    *Terminal*)     setsid -f kitty -T "🐳 $nom" -e bash -c "$sh_in" ;;
    *Journaux*)     setsid -f kitty -T "🐳 $nom · journaux" -e bash -c "podman logs --tail 200 -f $nom" ;;
    *Redémarrer*)   podman restart "$nom" >/dev/null && notify-send "🐳 $nom" "redémarré" ;;
    *Arrêter*)      podman stop "$nom" >/dev/null && notify-send "🐳 $nom" "arrêté" ;;
    *Démarrer*)     podman start "$nom" >/dev/null && notify-send "🐳 $nom" "démarré" ;;
    *Retour*)       exec "$0" podman ;;
  esac
  rafraichir
  ;;

*) echo "usage : Bulle.sh etat|ouvrir|menu|podman" ;;
esac
