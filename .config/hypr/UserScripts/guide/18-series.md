# 🎬 Mes séries

Super+Alt+A (ou Super+Z → 🎞️ Mes séries) ouvre ta vitrine de séries : la fiche de la série choisie à gauche, un carrousel d'affiches à droite.

## Utiliser
- ← → ou la molette : changer de série · clic sur une affiche : la mettre au centre · clic sur l'affiche du centre ou Entrée : reprendre
- ▶ Reprendre : repart là où tu t'étais arrêté (même la seconde) · ⏭ Suivant : l'épisode d'après
- Les pastilles 1 ✓ 2 ✓ ▶ 3 … sont les épisodes : ✓ = vu · ▶ = en cours · clic = lancer celui-là · ☰ Épisodes = la même liste en menu
- Onglets : ▶ En cours · 📚 Toutes · ✅ Terminées (une série passe en Terminées quand tu finis le dernier épisode)

## Ajouter, retirer, changer l'affiche
- ➕ Ajouter : un lien, un fichier vidéo ou un dossier d'épisodes (l'affiche est prise dans la vidéo)
- 🖼 Affiche : changer l'image (lien, image de ton PC, ou nouvelle capture de la vidéo)
- ➖ Retirer : enlever une série de la liste (tes vidéos ne sont pas touchées)
- Astuce : choisis le DOSSIER d'une série (pas un seul fichier) pour avoir les pastilles d'épisodes et la reprise automatique

## Couleur du contour
Le contour de la fenêtre et de l'affiche prend la couleur Cava. Pour le désactiver : Super+Z → 🎚️ Réglages Cava → 🖼️ Contour Cava des fenêtres (on / off). Même réglage pour le centre de contrôle.

## Si ça ne marche pas
- `python3 ~/.config/hypr/UserScripts/Series.py --donnees` montre ce que le script voit (séries, épisodes, état)
- erreurs : ~/.cache/series.log
- l'ancienne grille : `SERIES_ANCIEN=1 bash ~/.config/hypr/UserScripts/series/MesSeries.sh`
