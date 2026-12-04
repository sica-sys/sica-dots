#!/usr/bin/env bash
# Désinstalle sica-dots : remet tes anciens fichiers (sauvegardés à l'installation) et retire ceux qu'il avait ajoutés.
#   ./uninstall.sh          demande confirmation
#   ./uninstall.sh --oui    sans confirmation
ST="$HOME/.local/state"; MAN="$ST/sica-dots-manifest"; B=$(cat "$ST/sica-dots-derniere-sauvegarde" 2>/dev/null)
[ -s "$MAN" ] && [ -d "$B" ] || { echo "Rien à défaire : aucune installation de sica-dots trouvée."; exit 1; }
n=$(wc -l < "$MAN"); r=$(grep -c '^R ' "$MAN"); a=$(grep -c '^N ' "$MAN")
echo "Retour en arrière : $r fichiers remis comme avant, $a fichiers ajoutés par sica-dots retirés."
if [ "${1:-}" != "--oui" ]; then read -r -p "Continuer ? [o/N] " rep; case "$rep" in o|O|oui) ;; *) echo "Annulé."; exit 0;; esac; fi
while read -r t f; do
  if [ "$t" = R ]; then [ -e "$B/$f" ] && cp -a "$B/$f" "$HOME/$f"
  else rm -f "$HOME/$f"; fi
done < "$MAN"
rm -f "$MAN"
echo "✓ Retour à ta config d'avant ($n fichiers). La sauvegarde reste dans : $B"
command -v hyprctl >/dev/null && hyprctl reload >/dev/null 2>&1 || true
