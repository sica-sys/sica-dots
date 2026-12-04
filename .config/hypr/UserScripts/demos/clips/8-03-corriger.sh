# nom: IA : corriger et reformuler
# groupe: 8-IA locale
# duree: 26
# flou: non
clip() {
  ia_prete
  titre "✏️ Corriger un message" "le texte corrigé est copié tout seul" 2.5; sleep 2
  printf '%s' "bonjour, je voudrai savoir si vous ete disponible demain pour un rendez vous svp" | wl-copy --primary
  lance python3 "$U/IA.py" action corriger; sleep 10; ferme_ia
  titre "💬 Reformuler" "plus poli · plus court · plus pro" 2.5; sleep 1
  lance python3 "$U/IA.py" action poli; sleep 10; ferme_ia
}
