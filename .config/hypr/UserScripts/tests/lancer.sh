#!/usr/bin/env bash
# 🧪 Lance tous les tests de mes scripts (fichiers tests/test_*.py) · rien n'est modifié, on vérifie seulement.
cd "$(dirname "$0")" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s . -p 'test_*.py' "$@"
