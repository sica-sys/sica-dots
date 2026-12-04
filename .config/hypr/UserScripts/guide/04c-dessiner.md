# ✏️ Dessiner dans Notes
<!-- ouvrir: 📝 Ouvrir les notes | python3 ~/.config/hypr/UserScripts/Notes.py -->

Le même menu que **Espace d** dans Neovim : des cadres, des bulles, un titre encadré, des lignes et des flèches, dessinés avec des caractères. Les lignes dessinées s'affichent en police à chasse fixe pour rester bien droites.

## Ouvrir le menu

- **Ctrl+D** : le menu s'ouvre au curseur. Tape **une lettre** pour dessiner tout de suite, ou flèches + Entrée.
- Bouton **✏️ Dessiner ▾** dans la barre d'outils.
- **/** en début de ligne : la section DESSINER est dans ton menu habituel.

Le dessin se fait **autour de la ligne du curseur**, ou de **toutes les lignes sélectionnées**. Le retrait (espaces au début) est gardé.

## Les lettres après Ctrl+D

| Lettre | Forme | Résultat |
|---|---|---|
| s | Cadre simple | `┌──────┐` |
| a | Cadre arrondi | `╭──────╮` |
| d | Cadre double | `╔══════╗` |
| g | Cadre gras | `┏━━━━━━┓` |
| p | Bulle de parole | se termine par `╰─▸` |
| b | Bulle de pensée | se termine par `○` |
| t | Titre encadré | le texte en MAJUSCULES dans un cadre double |
| l | Ligne simple | `────────` sous la ligne |
| = | Ligne double | `════════` |
| . | Ligne pointillée | `┄┄┄┄┄┄┄┄` |
| f | Flèche… | → ← ↔ ⇒ ⟶ ⟵ ⟷ ↑ ↓ au curseur |
| o | Flèches auto on/off | voir plus bas |
| ? | Cette page | |

## Flèches automatiques

Pendant que tu tapes :

```
->   devient  →
=>   devient  ⇒
<-   devient  ←
<->  devient  ↔
```

- **Ctrl+Z juste après** = garder le texte tapé (`->` reste `->`).
- Jamais dans du `code` entre accents graves.
- Les couper : Ctrl+D puis **o** (ou ⚙ Flèches auto on/off). Les remettre : pareil.

## À savoir

- Ctrl+Z annule un dessin entier d'un coup.
- Un emoji compte pour 2 cases : les cadres restent alignés.
- Les blocs de couleur `:::bleu … :::` (bouton ▭ Bloc) sont autre chose : un fond coloré, pas un dessin.
