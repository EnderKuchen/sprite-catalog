#!/usr/bin/env bash
# Einziger Weg, den Katalog zu veröffentlichen: prüfen, nur catalog.json committen, pushen, live kontrollieren.
set -euo pipefail
cd "$(dirname "$0")"
git remote get-url origin | grep -qi '/sprite-catalog\(\.git\)\?$' || { echo "Falsches Repository"; exit 1; }
git fetch -q origin +main:refs/remotes/origin/main
old=$(mktemp); git show origin/main:catalog.json > "$old"
other=$( { git diff --name-only origin/main; git ls-files --others --exclude-standard; } | grep -vx 'catalog.json' || true)
[ -z "$other" ] || { echo "ABGELEHNT: Nur catalog.json darf geändert werden, nicht: $other"; exit 1; }
python3 validate.py
python3 check_update.py "$old" catalog.json
[ "${1:-}" = "--dry-run" ] && { echo "Probelauf, nichts veröffentlicht"; exit 0; }
v=$(python3 -c "import json;print(json.load(open('catalog.json'))['catalogVersion'])")
git add catalog.json
git commit -q -m "Katalog $v: ${1:-Tagesprüfung}"
git push -q origin HEAD:main
for _ in $(seq 1 22); do
  if curl -fsS "https://raw.githubusercontent.com/EnderKuchen/sprite-catalog/main/catalog.json" | cmp -s - catalog.json; then echo "Veröffentlicht und live: $v"; exit 0; fi
  sleep 15
done
echo "Gepusht, aber die öffentliche Adresse zeigt noch den alten Stand: $v"; exit 2
