# nom: Coffres chiffrés
# groupe: 9-Cyber
# duree: 12
# flou: non
clip() {
  [ -f "$U/Coffre.sh" ] || return 0
  titre "🔐 Coffres chiffrés" "gocryptfs · se referment tout seuls" 2.5; sleep 2
  vu 7 bash "$U/Coffre.sh" menu
}
