# 📝 Notes, note rapide, boîte de réception
<!-- ouvrir: 📝 Ouvrir les notes | python3 ~/.config/hypr/UserScripts/Notes.py -->
<!-- ouvrir: ⚡ Note rapide | python3 ~/.config/hypr/UserScripts/Notes.py rapide -->
<!-- ouvrir: 📋 Syntaxe des tâches | python3 ~/.config/hypr/UserScripts/Guide.py syntaxe -->

**Super+O** = petit menu : tes notes · nouvelle note · ⚡ note rapide · 📥 boîte de réception · 📅 agenda · ☀️ résumé du jour.

## Écrire
- Markdown mis en forme pendant qu'on tape : `# titre`, `**gras**`, `*italique*`, `` `code` ``, `- liste`, `- [ ] case`.
- **`/` en début de ligne** = le menu de mise en forme et de priorité, au clavier (flèches + Entrée). Échap = écrire un vrai `/`.
- **Priorité** : `1!` à `5!` en fin de ligne → 🟥 urgent … 🟦 quand tu as le temps. La pastille apparaît dans la liste.
- **#tags** : `#cyber`, `#courses`… proposés après 2 lettres (Tab pour prendre). Puces des tags sous la recherche.
- **💬 Commentaire caché** : `<!-- ton commentaire -->` (menu Aa → 💬, ou `/`). Affiché en gris italique, **jamais envoyé à Super Productivity**. Sélectionne du texte puis 💬 pour le mettre en commentaire.
- Ctrl+N nouvelle · Ctrl+F chercher · Ctrl+P épingler · Ctrl+Entrée cocher une case. Tout est enregistré tout seul.

## ✨ Mise en forme et barre d'outils
- Boutons : **➖** trait coloré · **🚩** drapeau · **📍** gérer tes lieux (`@@home`, carte pour les vrais lieux) · **🎯 Cyber** (notes de machines).
- Tâches **terminées** descendues en bas, avec une petite case pour les voir ; une ligne peut être **barrée en rouge**.
- **Pourcentage** de progression des cases cochées, **échéance** harmonisée (🚩 en retard), curseur coloré bien visible.
- Menu `/` : défile s'il est grand, Échap = écrire un vrai `/`.

## 🎯 Notes cyber
- **Super+O → 🎯 Cyber** ou clic sur 🎯 THM : 🆕 nouvelle note de machine (nom, IP, source THM / HTB / labo, modèle) · 📂 notes cyber · 🧩 modèles (ajouter / retirer, séparés THM / HTB / labo).

## ↩️ Annuler / refaire
- **Ctrl+Z** = annuler (autant de fois que tu veux) · **Ctrl+Maj+Z** ou **Ctrl+Y** = refaire.
- Rappelé en bas de la fenêtre des notes. L'historique repart de zéro quand tu changes de note.

## 📅 Échéance, lieu, rappel → page « 📋 Syntaxe des tâches »
- Écris `@demain 14h`, `@@La_Poste`, `~30m`, `rem:1h`, `@chaque lundi`, `!1` sur la ligne d'une tâche : pastilles de couleur, rappel par notification, envoi vers Super Productivity.
- Bouton **📋 Syntaxe ▾** (en haut de la note) = un clic ajoute l'exemple · **Aa → 📅** = formulaire avec calendrier.
- Tous les exemples à copier-coller sont dans la page suivante du guide : **📋 Syntaxe des tâches** (aussi : `Guide.py syntaxe`).

## 🗒️ Note normale ↔ 📋 Tâches (cfait)
- Le bouton en bas bascule le type de la note. La syntaxe ci-dessus marche dans les deux ; « Tâches » rappelle juste la syntaxe en bas.
- cfait (l'appli, GitHub trougnouf/cfait) utilise cette même syntaxe : `!1` priorité, `@date`, `@@lieu`, `~durée`, `rem:`, `@every`, `#tag`.

## ↩️ Rouvrir sur la dernière note
- Tu fermes Notes puis tu rouvres : si c'est dans les **10 min**, tu retombes sur la même note ; après, page neuve. Elle n'est reprise qu'**une fois**.
- Change la durée : **Super+O → ⏱️ Rouvrir la dernière note** (10 min → 30 min → toujours → jamais).

## Vers Super Productivity (facultatif, ✅ → SP ▾)
- **Chaque case → 1 tâche** : chaque `- [ ]` devient une tâche ; les lignes juste en dessous vont dans ses notes.
- Aussi : la ligne du curseur · la sélection · toute la note.

## ⚡ Note rapide
- Entrée = rangée dans 📥 Boîte de réception (avec la date) · Ctrl+Entrée = aussi dans Super Productivity · Maj+Entrée = nouvelle ligne.

## ⚠️ Pièges
- Une case cochée `- [x]` n'est pas envoyée à Super Productivity.
- Super Productivity doit être ouvert (API locale) pour recevoir les tâches.
