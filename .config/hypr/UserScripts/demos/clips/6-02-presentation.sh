# nom: Mode présentation
# groupe: 6-Vidéo
# duree: 14
# flou: non
clip() {
  local deja; deja=$("$U/Presentation.sh" etat)
  titre "🎥 Mode présentation" "cache tes infos perso pour filmer" 2.5; sleep 2
  vu 4 "$U/Presentation.sh" menu
  [ "$deja" = oui ] || "$U/Presentation.sh" _on >/dev/null 2>&1; sleep 3
  titre "Titres, IP, fiche, notifications cachés" "🎥 dans la barre · 🔴 REC pendant un enregistrement" 3; sleep 3.5
  [ "$deja" = oui ] || "$U/Presentation.sh" _off >/dev/null 2>&1; sleep 1
}
