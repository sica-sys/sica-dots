#!/usr/bin/env bash
# 💾 Sauvegarde Borg sur le SSD externe chiffré (plan validé le 11/12 : https://claude.ai/artifact/AZ8TUcBB3xXhFQvuNUrbAb)
#   Sauvegarde.sh            → une sauvegarde maintenant (ta config et tes fichiers ; PAS de vidéos, films, musique)
#   Sauvegarde.sh liste      → les sauvegardes du coffre
#   Sauvegarde.sh etat       → une ligne pour la page Santé (dernière sauvegarde, place libre)
#   Sauvegarde.sh ouvrir     → déverrouille + monte le SSD (fenêtre pour le mot de passe) puis sauvegarde
#   Sauvegarde.sh restaurer  → ouvre la dernière sauvegarde dans Thunar (~/Sauvegarde-ouverte, lecture seule)
#   Sauvegarde.sh ejecter    → referme tout et éteint le SSD (on peut le débrancher)
#   Sauvegarde.sh guetter    → (service) notification « Sauvegarder maintenant ? » quand le SSD est branché
#   Sauvegarde.sh rappel     → (minuteur quotidien) rappel si la dernière sauvegarde a plus de 7 jours
# Le disque (LUKS « sauvegardes ») est déjà chiffré : le coffre Borg lui-même n'a pas de 2e mot de passe.
# On garde : 7 jours · 4 semaines · 6 mois. Journal : ~/.cache/sauvegarde.log
set -u
M=/media/$USER/sauvegardes
REPO="$M/borg"
LOG=~/.cache/sauvegarde.log
LISTES=~/.local/state/sauvegarde-listes
DERNIERE=~/.local/state/sauvegarde-derniere          # date (secondes) de la dernière sauvegarde réussie
LUKS=/dev/disk/by-uuid/9ec0d0de-5919-4366-ba6c-3be76d006645   # la partition chiffrée du SSD
VUE=~/Sauvegarde-ouverte
export BORG_RELOCATED_REPO_ACCESS_IS_OK=yes BORG_UNKNOWN_UNENCRYPTED_REPO_ACCESS_IS_OK=yes

notif() { notify-send -a "Sauvegarde" -i drive-harddisk "$@"; }
DM=/dev/mapper/luks-${LUKS##*/}                            # le disque déverrouillé (nom donné par udisks)
# 13/12 (revue de sécurité) : « monté » = monté ET c'est bien la partition chiffrée de MON SSD ;
# un autre disque qui s'appellerait aussi « sauvegardes » ne reçoit jamais la sauvegarde
monte() { mountpoint -q "$M" && [ "$(readlink -f "$(findmnt -no SOURCE "$M")")" = "$(readlink -f "$DM" 2>/dev/null)" ]; }

branche() { [ -e "$LUKS" ]; }
ouvrir_disque() {   # déverrouille et monte, en demandant le mot de passe dans une petite fenêtre
  monte && return 0
  branche || { notif "💾 SSD de sauvegarde absent" "Branche-le d'abord."; return 1; }
  kitty --title "Ouvrir le SSD de sauvegarde" -e bash -c "echo '🔐 Mot de passe du SSD de sauvegarde (celui de KeePass, Ctrl+Maj+V pour coller) :'; \
    until udisksctl unlock -b $LUKS; do echo '↻ Pas le bon, réessaie.'; done; udisksctl mount -b $DM >/dev/null" 
  monte
}
case "${1:-}" in
  ouvrir) ouvrir_disque && exec "$0" ;;
  restaurer)
    ouvrir_disque || exit 1
    mkdir -p "$VUE"; mountpoint -q "$VUE" || borg mount --last 1 "$REPO" "$VUE" || { notif "💾 Impossible d'ouvrir la sauvegarde"; exit 1; }
    notif "🔎 Ta dernière sauvegarde est ouverte" "Lecture seule : copie ce que tu veux récupérer. ⏏ Éjecter (page Santé) quand tu as fini."
    exec thunar "$VUE" ;;
  ejecter)
    mountpoint -q "$VUE" && borg umount "$VUE"; rmdir "$VUE" 2>/dev/null
    if monte; then udisksctl unmount -b $DM >/dev/null || { notif "⏏ SSD occupé" "Ferme ce qui l'utilise puis réessaie."; exit 1; }; fi
    branche && udisksctl lock -b "$LUKS" >/dev/null 2>&1; udisksctl power-off -b "$LUKS" >/dev/null 2>&1
    notif "⏏ SSD éjecté" "Tu peux le débrancher."; exit 0 ;;
  guetter)   # tourne en service : regarde toutes les 5 s si le SSD vient d'être branché
    avant=0
    while sleep 5; do
      if branche; then
        if [ $avant = 0 ]; then
          j=$(( ( $(date +%s) - $(cat "$DERNIERE" 2>/dev/null || echo 0) ) / 86400 ))
          r=$(notify-send -a "Sauvegarde" -i drive-harddisk -A sauver="💾 Sauvegarder" -A non="Plus tard" "💾 SSD de sauvegarde branché" \
              "Dernière sauvegarde : $([ -s "$DERNIERE" ] && echo "il y a $j jour(s)" || echo "jamais"). Sauvegarder maintenant ?")
          [ "$r" = sauver ] && "$0" ouvrir &
        fi; avant=1
      else avant=0; fi
    done ;;
  rappel)
    j=$(( ( $(date +%s) - $(cat "$DERNIERE" 2>/dev/null || echo 0) ) / 86400 ))
    [ $j -ge 7 ] && notif -u critical "💾 Pas de sauvegarde depuis $j jours" "Branche ton SSD : une notification te proposera de sauvegarder."
    exit 0 ;;
  liste) monte && borg list "$REPO"; exit ;;
  etat)
    if ! monte; then echo "disque non branché"; exit; fi
    der=$(borg list --last 1 --format '{time}' "$REPO" 2>/dev/null)
    echo "dernière : ${der:-aucune} · libre : $(df -h --output=avail "$M" | tail -1 | tr -d ' ')"; exit ;;
esac

if ! monte; then notif "💾 Disque de sauvegarde absent" "Branche le SSD et déverrouille-le (Thunar ou udisksctl)."; exit 1; fi
[ -d "$REPO" ] || borg init --encryption=none "$REPO" >>"$LOG" 2>&1

# listes pour tout réinstaller (paquets apt installés à la main, Flatpak, pipx)
mkdir -p "$LISTES"
apt-mark showmanual > "$LISTES/apt.txt" 2>/dev/null
flatpak list --app --columns=application > "$LISTES/flatpak.txt" 2>/dev/null
pipx list --short > "$LISTES/pipx.txt" 2>/dev/null

notif "💾 Sauvegarde en cours…" "ta config et tes fichiers (sans vidéos ni musique)"
echo "=== $(date '+%d/%m %H:%M') ===" >> "$LOG"
cd ~ || exit 1
borg create --stats --compression zstd,6 --exclude-caches --one-file-system \
  --exclude "$HOME/.cache" --exclude "$HOME/Vidéos" --exclude "$HOME/Videos" --exclude "$HOME/Musique" --exclude "$HOME/Music" --exclude "$HOME/Games" \
  --exclude "$HOME/.var/app/de.gonicus.bubbles" --exclude "sh:$HOME/.var/app/*/cache" --exclude "$HOME/.local/share/flatpak" --exclude "$HOME/.local/share/containers" --exclude "$HOME/.local/share/pipx" \
  --exclude "$HOME/.local/share/Trash" --exclude "$HOME/.local/share/Steam" --exclude "$HOME/Android" --exclude "$HOME/.android" --exclude "$HOME/.gradle" \
  --exclude "$HOME/.ollama" --exclude "$HOME/.cargo/registry" --exclude "$HOME/go/pkg" --exclude "$HOME/.npm" --exclude "$HOME/.nvm" --exclude "$HOME/.rustup" \
  --exclude 'sh:**/node_modules' --exclude 'sh:**/build' --exclude 'sh:**/.gradle' --exclude 'sh:**/target' --exclude 'sh:**/__pycache__' \
  --exclude 'sh:**/*.iso' --exclude 'sh:**/*.mkv' --exclude 'sh:**/*.mp4' --exclude 'sh:**/*.avi' --exclude 'sh:**/*.qcow2' \
  "$REPO::{now:%Y-%m-%d_%Hh%M}" "$HOME" >>"$LOG" 2>&1
rc=$?
borg prune --keep-daily 7 --keep-weekly 4 --keep-monthly 6 "$REPO" >>"$LOG" 2>&1
borg compact "$REPO" >>"$LOG" 2>&1
taille=$(grep -m1 'This archive' "$LOG" | tail -1)
if [ $rc -le 1 ]; then
  date +%s > "$DERNIERE"
  notif "💾 Sauvegarde finie ✅" "$(grep 'This archive' "$LOG" | tail -1 | awk '{print "cette sauvegarde : "$3" "$4" · compressée "$5" "$6" · nouveau "$7" "$8}')"
else
  notif -u critical "💾 Sauvegarde ratée ❌" "voir ~/.cache/sauvegarde.log"
fi
exit $rc
