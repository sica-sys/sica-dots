# nom: IA : expliquer une erreur
# groupe: 8-IA locale
# duree: 26
# flou: non
clip() {
  ia_prete; ws 9
  kit err bash -c 'cd /tmp; ls /dossier/inexistant; echo; chmod 600 /etc/passwd; exec bash'; sleep 2
  titre "Une erreur dans le terminal ?" "on la sélectionne puis on demande à l'IA" 2.5; sleep 2
  printf '%s' "chmod: modification des droits de '/etc/passwd': Opération non permise" | wl-copy --primary
  vu 3 python3 "$U/IA.py" expliquer
  lance python3 "$U/IA.py" action expliquer; sleep 16
  ferme_ia; ferme_kits
}
