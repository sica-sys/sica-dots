# 📋 Syntaxe des tâches (cfait)
<!-- ouvrir: 📝 Ouvrir les notes | python3 ~/.config/hypr/UserScripts/Notes.py -->
<!-- ouvrir: ⚡ Note rapide | python3 ~/.config/hypr/UserScripts/Notes.py rapide -->

Même syntaxe que l'appli **cfait** (GitHub trougnouf/cfait). Elle marche dans **toutes** les notes, sur la ligne d'une tâche, dans n'importe quel ordre. Les mots français ET anglais sont acceptés.

## 📋 À copier-coller pour tester
- `- [ ] Test complet @demain 14h @@La_Poste ~30m rem:1h !2 #test`
- `- [ ] Test rappel rem:in 2m`
- `- [ ] Test anglais @tomorrow 2pm @@home ~1h30 rem:10m !1`
- `- [ ] Yoga @chaque lundi ~1h @@maison`
- `- [ ] Payer le loyer @20/10 rem:1j !1`

## 📅 Échéance (@ ou due:)
- `@aujourdhui` · `@demain` · `@après-demain`
- `@vendredi` · `@lundi` (le prochain)
- `@20/10` · `@20/10/2026` · `@2026-10-20`
- `@2j` (dans 2 jours) · `@1sem` · `@1mois`
- Anglais : `@today` `@tomorrow` `@friday`

## 🕑 Avec une heure
- `@demain 14h` · `@demain 14h30` · `@demain 14:30` · `@vendredi 9h`
- Anglais : `@tomorrow 2pm` · `@friday 9am`
- ⚠️ `2:53` = 02h53 du matin. Pour l'après-midi : `14:53`.

## 🚦 Début (^)
- `^lundi` · `^demain` · `^2026-12-01` : « à commencer à partir de ».

## 📍 Lieu (@@)
- `@@maison` · `@@La_Poste` (le `_` devient une espace)

## ⏱ Durée prévue (~)
- `~15m` · `~30m` · `~2h` · `~1h30` · `~1j`

## ⏰ Rappel (rem:) → une notification sur le PC
- **AVANT l'échéance** : `rem:10m` · `rem:1h` · `rem:1j` (il faut une échéance avec heure, sinon c'est 9h00 ce jour-là)
- **À une heure précise** : `rem:8:00` · `rem:14:30`
- **DANS X minutes (le plus simple pour tester)** : `rem:in 2m` · `rem:dans 5m` · `rem:+10m` (compté depuis le moment où tu l'écris)
- La notification part même si Notes est fermé. Voir les rappels en attente : `systemctl --user list-timers`
- En bas de la fenêtre, après la sauvegarde : `⏰ rappel programmé à 14:00`, ou `⚠️ rappel déjà passé` si l'heure est derrière toi.

## 🔁 Répétition
- `@chaque jour` · `@chaque semaine` · `@chaque lundi` · `@chaque mois` · `@chaque année`
- Notée dans la tâche envoyée à Super Productivity (pas encore répétée automatiquement).

## ❗ Priorité · 🏷 Tag
- `!1` (urgent) … `!5` (quand tu as le temps), ou `1!` … `5!` en fin de ligne
- `#cyber` · `#courses`

## 🎨 Les couleurs dans la note
- 🟦 bleu = échéance / début · 🟩 vert = lieu · 🟧 orange = durée · 🟪 violet = rappel · 🟦 cyan = répétition
- Gris italique = `<!-- commentaire caché -->`

## ⏰ Plusieurs rappels sur une ligne
- Jusqu'à 3 par ligne : `rem:1j rem:1h` (la veille et 1 h avant) · `rem:29/10_14h rem:30/10_9h` (le 29/10 à 14h, le 30/10 à 9h).
- Après la sauvegarde, la petite ligne du bas prend la **couleur de la priorité** de la tâche (1! rouge … 5! bleu).
- Un rappel déjà passé ne sonne pas : la ligne du bas le dit.

## 🗓️ Barre des échéances (en bas)
- Elle montre les prochaines échéances et rappels de la note : la plus proche à gauche, la plus lointaine à droite.
- Celle de la ligne où tu écris a un **contour blanc néon**. Bouton **Aa** = 3 tailles. **+N** ouvre la liste complète. Un clic va à la ligne.
- 🚩 en rouge = **en retard** (la date est passée et la tâche n'est pas cochée).
- La première pastille **📊 ▰▰▱▱▱ 40 %** donne l'avancement des cases de la note (🏁 à 100 %, avec une notification).

## 🔴 Mot en couleur
- `Aa Mise en forme ▾` → 🔴 🟢 🟡 🔵 : le mot du curseur (ou la sélection) devient `{rouge: mot}`. Les accolades sont grisées.

## 🔗 Pages liées
- Écris `[[nom de la page]]` : le lien est souligné en turquoise. **Ctrl+clic** dessus ouvre la note qui a ce titre, ou la crée si elle n'existe pas.
- `Aa Mise en forme ▾` → 🔗 Lien vers une page : choisis une note récente ou tape un nom.
- Le bouton **🔗 Liens** (barre du haut) liste les pages que la note cite et les notes qui la citent.

## ▭ Blocs encadrés
- Écris `:::bleu Mon titre`, puis tes lignes, puis `:::` seul sur sa ligne : tout ce qui est entre les deux est dans une boîte colorée.
- Couleurs : bleu, vert, jaune, rouge, violet, gris. Le titre est facultatif.
- Raccourci : `Aa Mise en forme ▾` → ▭ Bloc encadré… (sélectionne des lignes pour les encadrer).

## ➔ Flèche · ▭ Cadre ASCII
- `📋 Syntaxe ▾` → ➔ Flèche… : 4 boutons ← ↑ ↓ →, un clic insère la flèche au curseur.
- `📋 Syntaxe ▾` → ▭ Cadre ASCII : encadre le texte sélectionné dans un rectangle `+----+` (sans sélection, pose un cadre vide sous la ligne).

## ➖ Trait de séparation
- Une ligne `---` seule devient un trait fin sur toute la largeur.
- `---rouge` (ou bleu, vert, jaune, violet, gris) : trait coloré. `---vert Mon titre` : le titre apparaît au milieu (le début `---vert` se cache dès que tu quittes la ligne).
- Le bouton **➖** de la barre du haut te laisse choisir la couleur.

## ✓ Tâches terminées
- Quand tu coches une tâche (clic sur la case ou Ctrl+Entrée), elle **descend** sous une ligne « ✓ Terminé (n) » tout en bas de la note. Si tu la décoches, elle remonte.
- La petite case **✓ Tâches terminées (n)** au-dessus de la barre des échéances les montre ou les cache. Les tâches rangées ne comptent plus dans les échéances.
- Seules les cases au début de ligne bougent (pas les sous-tâches décalées).

## S̶ Barré en rouge
- `~~mot~~` : mot barré et rouge. Aussi dans `Aa Mise en forme ▾` → Barré en rouge.

## 🚩 Drapeau
- Le bouton **🚩** met (ou enlève) un drapeau sur la ligne du curseur : la ligne prend un fond rouge sombre. La pastille de la barre d'échéances porte aussi le 🚩.
- En haut de la liste des notes, le bouton **🚩 n** ne montre que les notes avec un drapeau.

## 📍 Lieux
- Quand tu écris `@@` puis une ou deux lettres, les lieux déjà utilisés sont proposés (les plus utilisés d'abord) : **Tab** ou clic pour prendre.
- Le bouton **📍** gère les lieux : adresse, renommer (dans toutes les notes), supprimer.
- Un lieu **avec une adresse** est souligné et **Ctrl+clic** ouvre la carte. Sans adresse (`@@maison`), c'est un simple mot : Ctrl+clic te propose d'en ajouter une.
- Les adresses restent dans `~/Notes/.lieux.json`, sur ton PC.

## 👁️ Curseur
- Le curseur est turquoise et la ligne où tu écris est légèrement éclairée.

## ✅ Vers Super Productivity (facultatif)
- ✅ → SP envoie la tâche avec sa **date, son heure, sa durée prévue**. Lieu, répétition et rappel vont dans ses notes. Le titre est nettoyé (plus de @date, @@lieu…).

## ⚠️ Pièges
- Une case cochée `- [x]` n'est pas envoyée.
- `rem:1h` = 1 h **avant** · `rem:8:00` = **à** 8h.
- Si la date n'est pas comprise, la ligne reste colorée mais la tâche part « aujourd'hui ».
