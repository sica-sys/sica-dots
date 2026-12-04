#!/usr/bin/env bash
# Lance Gradia en mode capture interactive (sélection d'abord, édition ensuite)
if command -v gradia >/dev/null 2>&1; then
  exec gradia --screenshot=INTERACTIVE
else
  exec flatpak run be.alexandervanhee.gradia --screenshot=INTERACTIVE
fi
