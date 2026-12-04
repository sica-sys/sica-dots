# 🔧 Réparer les droits des scripts (chmod +x)
<!-- ouvrir: 🔧 Réparer les droits maintenant | bash -c 'U=~/.config/hypr/UserScripts; chmod +x $U/*.sh $U/*.py $U/demos/*.sh $U/demos/clips/*.sh $U/agenda/*.py $U/series/*.sh ~/.config/hypr/scripts/*.sh 2>/dev/null; notify-send "🔧 Droits réparés" "Tous les scripts sont de nouveau exécutables"' -->

**Quand ?** Un menu ne s'ouvre plus, « Permission denied », ou après une mise à jour de scripts envoyée par Claude : l'envoi d'un fichier fait perdre son droit d'exécution.

**Que faire ?** Clique sur le bouton ▶ ci-dessus (ou Super+Z → ❓ AIDE → 🔧 Réparer les droits). C'est tout : plus besoin de le redemander.

La commande, si tu préfères la taper :
- `bash -c 'U=~/.config/hypr/UserScripts; chmod +x $U/*.sh $U/*.py $U/demos/*.sh $U/demos/clips/*.sh $U/agenda/*.py $U/series/*.sh ~/.config/hypr/scripts/*.sh; echo ok'`

Aussi dans la page Santé : bouton **🔧 Réparer les droits**.

Rien d'autre n'est modifié : seulement le droit « exécutable » des scripts.
