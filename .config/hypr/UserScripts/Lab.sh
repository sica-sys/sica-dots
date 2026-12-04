#!/usr/bin/env bash
# 🖥️ lab : ton serveur d'entraînement (VM Debian sans fenêtre, parcours DevOps) — pastille de la barre Cyber
#   Lab.sh etat    → JSON pour la Waybar (pâle = éteint · vif = allumé · ⏳ = démarre)
#   Lab.sh clic    → éteint : l'allume · allumé : ouvre un terminal SSH (ssh lab)
#   Lab.sh menu    → menu du clic droit (❓ en premier)
# La VM : libvirt « lab » (qemu:///system), 2 cœurs · 2 Go · 20 Go, adresse fixe 192.168.122.4, clé ~/.ssh/id_ed25519_lab
# Raccourci SSH : ~/.ssh/config → Host lab (aussi dans Super+C)
C="qemu:///system"; VM="lab"; SIG=20
TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"
r()        { rofi -dmenu -i -no-custom -p "$1" -theme "$TH" "${@:2}"; }
allumee()  { [ "$(virsh -c $C domstate $VM 2>/dev/null)" = "running" ]; }
ssh_pret() { ssh -o BatchMode=yes -o ConnectTimeout=2 lab true 2>/dev/null; }
rafraichir() { pkill -RTMIN+$SIG waybar 2>/dev/null; }
terminal() { setsid -f kitty --class lab-ssh --title "🖥️ lab (ssh)" ssh lab >/dev/null 2>&1; }

allumer() {
  allumee && return 0
  virsh -c $C start $VM >/dev/null 2>&1 || { notify-send "🖥️ lab" "Impossible de démarrer la VM (voir Virtual Machine Manager)"; return 1; }
  rafraichir; notify-send -t 3000 "🖥️ lab" "Démarrage… (≈ 15 s)"
  for _ in $(seq 1 30); do ssh_pret && break; sleep 2; done
  rafraichir; ssh_pret && notify-send -t 3000 "🖥️ lab" "Prêt : clic sur la pastille ou Super+C → lab"
}

case "${1:-etat}" in
etat)
  if ! allumee; then t="<span alpha='40%'>🖥️ lab</span>"; e="éteint"; c="off"
  elif ssh_pret; then t="🖥️ lab"; e="allumé · SSH prêt"; c="on"
  else t="🖥️ lab ⏳"; e="démarrage…"; c="boot"; fi
  tip="🖥️ Serveur lab (Debian) : $e\n\nclic = allumer / terminal SSH\nclic droit = menu\nSuper+C → lab"
  printf '{"text":"%s","tooltip":"%s","class":"%s"}\n' "$t" "$tip" "$c" ;;
clic)
  if allumee; then terminal; else allumer && terminal; fi ;;
menu)
  O="❓  Comment ça marche ?\n"
  allumee && O+="💻  Terminal SSH (sica@lab)\n⏹️  Éteindre proprement\n" || O+="▶️  Allumer\n"
  O+="📸  Photo de la VM (avant un exercice)\n↩️  Revenir à une photo\n🗑️  Supprimer une photo\n🪟  Ouvrir dans Virtual Machine Manager"
  c=$(printf "$O" | r "🖥️ lab" -mesg "Ton serveur d'entraînement · tout ce que tu fais reste dans la VM")
  case "$c" in
    ❓*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" cyber >/dev/null 2>&1
         notify-send -t 12000 "🖥️ lab · comment ça marche" "Une VM Debian sans fenêtre, utilisée en SSH comme un vrai serveur.\n• clic : allumer puis terminal SSH\n• 📸 photo avant un exercice, ↩️ pour revenir en arrière\n• dans un terminal : ssh lab" ;;
    💻*) terminal ;;
    ▶️*) allumer ;;
    ⏹️*) virsh -c $C shutdown $VM >/dev/null 2>&1; notify-send -t 3000 "🖥️ lab" "Extinction propre en cours…"; sleep 2; rafraichir ;;
    📸*) nom="photo-$(date +%Y%m%d-%H%M)"
         if virsh -c $C snapshot-create-as $VM "$nom" --description "Photo Sica" >/dev/null 2>&1; then notify-send "📸 lab" "Photo « $nom » prise"
         else notify-send "📸 lab" "Photo impossible (voir Virtual Machine Manager)"; fi ;;
    ↩️*) p=$(virsh -c $C snapshot-list $VM --name 2>/dev/null | grep . | sort -r | r "↩️ Revenir à…" -mesg "La VM revient exactement à cet instant (ce qui a été fait après est perdu)")
         [ -n "$p" ] && ok=$(printf "Non\nOui, revenir à « %s »" "$p" | r "Sûr ?") && [[ "$ok" == Oui* ]] && \
           { virsh -c $C snapshot-revert $VM "$p" >/dev/null 2>&1 && notify-send "↩️ lab" "Revenu à « $p »" || notify-send "↩️ lab" "Échec du retour"; rafraichir; } ;;
    🗑️*) p=$(virsh -c $C snapshot-list $VM --name 2>/dev/null | grep . | sort -r | r "🗑️ Supprimer…")
         [ -n "$p" ] && ok=$(printf "Non\nOui, supprimer « %s »" "$p" | r "Sûr ?") && [[ "$ok" == Oui* ]] && \
           { virsh -c $C snapshot-delete $VM "$p" >/dev/null 2>&1 && notify-send "🗑️ lab" "Photo « $p » supprimée"; } ;;
    🪟*) setsid -f virt-manager --connect $C --show-domain-console $VM >/dev/null 2>&1 ;;
  esac ;;
esac
