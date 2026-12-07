#!/usr/bin/env bash
# Fabrique les PDF (versions courte et longue de chaque langue) et l'image
# d'aperçu des réseaux sociaux, à partir du site généré par outils/generer.py.
#
#   outils/pdf.sh [_site]
#
# Il faut Chrome, Chromium ou Edge. Variable NAVIGATEUR pour en imposer un.
set -euo pipefail

sortie=$(realpath "${1:-_site}")
liste="$sortie/.a-imprimer"
[ -f "$liste" ] || { echo "Pas de $liste : lancer d'abord outils/generer.py" >&2; exit 1; }

nav=${NAVIGATEUR:-}
for candidat in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge; do
  [ -n "$nav" ] && break
  nav=$(command -v "$candidat" || true)
done
[ -n "$nav" ] || { echo "Aucun navigateur Chrome trouvé" >&2; exit 1; }

profil=$(mktemp -d)
trap 'rm -rf "$profil"' EXIT
opts=(--headless=new --disable-gpu --no-first-run --no-default-browser-check
      --hide-scrollbars --user-data-dir="$profil" --virtual-time-budget=15000)
# Sur les machines de GitHub, le bac à sable de Chrome n'a pas les droits
# nécessaires ; on n'y ouvre que nos propres pages.
[ -n "${CI:-}" ] && opts+=(--no-sandbox)

while IFS=$'\t' read -r page pdf; do
  [ -n "$page" ] || continue
  "$nav" "${opts[@]}" --no-pdf-header-footer --print-to-pdf="$sortie/$pdf" "file://$sortie/$page" 2>/dev/null
  [ -s "$sortie/$pdf" ] || { echo "PDF non produit : $pdf" >&2; exit 1; }
  echo "PDF : $pdf"
done < "$liste"

"$nav" "${opts[@]}" --window-size=1200,630 --screenshot="$sortie/og.png" "file://$sortie/index.html" 2>/dev/null
[ -s "$sortie/og.png" ] || { echo "Image d'aperçu non produite" >&2; exit 1; }
echo "Aperçu : og.png"

rm -f "$liste"
