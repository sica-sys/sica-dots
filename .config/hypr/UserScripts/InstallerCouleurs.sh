#!/usr/bin/env bash
# 🎨 Rend « cmatrix », « peaclock », « btop » et « rain » (tapés dans un terminal) aux couleurs de la Cava. Peut être relancé sans risque.
B="$HOME/.config/hypr/UserScripts/bin"; chmod +x "$B"/* 2>/dev/null
Z="$HOME/.zshrc"
if ! grep -qs 'sica-couleurs-fn' "$Z"; then
  cat >> "$Z" <<'F'

# sica-couleurs-fn : cmatrix / peaclock aux couleurs de la Cava (ne pas modifier)
cmatrix()  { "$HOME/.config/hypr/UserScripts/bin/cmatrix" "$@"; }
peaclock() { "$HOME/.config/hypr/UserScripts/bin/peaclock" "$@"; }
F
  echo "✔ cmatrix / peaclock ajoutés dans ~/.zshrc"
fi
if ! grep -qs 'sica-couleurs-btop' "$Z"; then
  cat >> "$Z" <<'F'

# sica-couleurs-btop : btop aux couleurs de la Cava (ne pas modifier)
btop() { "$HOME/.config/hypr/UserScripts/bin/btop" "$@"; }
F
  echo "✔ btop ajouté dans ~/.zshrc"
fi
if ! grep -qs 'sica-couleurs-rain' "$Z"; then
  cat >> "$Z" <<'F'

# sica-couleurs-rain : rain aux couleurs de la Cava (ne pas modifier)
rain() { "$HOME/.config/hypr/UserScripts/bin/rain" "$@"; }
F
  echo "✔ rain ajouté dans ~/.zshrc"
fi
for c in cmatrix peaclock btop rain; do [ -L "$HOME/.local/bin/$c" ] && [ "$(readlink "$HOME/.local/bin/$c")" = "$B/$c" ] && rm -f "$HOME/.local/bin/$c"; done
echo "✔ ouvre un NOUVEAU terminal puis tape : rain"
zsh -ic 'whence -w cmatrix peaclock btop rain' 2>/dev/null
