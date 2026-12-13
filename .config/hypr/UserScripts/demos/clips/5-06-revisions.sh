# nom: Révisions (cartes à répétition espacée)
# groupe: 5-Productivité
# duree: 9
# flou: non
clip() {
  titre "🃏 Révisions" "mes cartes à revoir aujourd'hui, 100 % sur le PC" 2.5; sleep 2
  lance python3 "$U/Revisions.py"; sleep 5.5; ferme_py Revisions.py
}
