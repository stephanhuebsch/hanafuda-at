#!/bin/bash
# Bringt das Spiel auf den Server, genau so, wie es im Commit steht (nichts Unfertiges aus dem Arbeitsordner):
#     server/veroeffentlichen.sh              der letzte Commit
#     server/veroeffentlichen.sh <commit>     ein bestimmter, etwa um zu einer früheren Fassung zurückzugehen
#     server/veroeffentlichen.sh --probe      zeigt nur, was sich ändern würde
# Im Ordner für den Server verlieren die Skripte ihre Kommentare, und alles wird vorab komprimiert (server/verkleinern.mjs, braucht Node ab 24).
# Braucht den Eintrag „hanafuda“ in ~/.ssh/config. Bei jedem Push auf main führt GitHub es aus (.github/workflows/veroeffentlichen.yml).
set -euo pipefail

SERVER=${HANAFUDA_SERVER:-hanafuda}
ADRESSE=${HANAFUDA_ADRESSE:-https://hanafuda.at}
# Nur für die Entwicklung, gehört nicht auf den Server. LICENSE und NOTICE müssen mit
WEG=(/.github/ /.gitattributes /.gitignore /CLAUDE.md "/README*.md" /server/ /tests/ /tools/)

cd "$(dirname "$0")/.."
probe=()
commit=HEAD
for wort in "$@"; do
  case $wort in
    --probe) probe=(--dry-run) ;;
    -*) echo "Unbekannt: $wort" >&2; exit 1 ;;
    *) commit=$wort ;;
  esac
done
commit=$(git rev-parse --verify "$commit^{commit}")

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git archive "$commit" | tar -x -C "$tmp"

# Passen die Versionsnummern nicht zusammen, nimmt kein Browser das Update an
version=$(sed -nE 's/^const VERSION = ([0-9]+);.*/\1/p' "$tmp/sw.js")
andere=$(grep -oE '\?v=[0-9]+' "$tmp/index.html" | sort -u)
[ -n "$version" ] && [ "$andere" = "?v=$version" ] || { echo "VERSION in sw.js ($version) und ?v= in index.html (${andere//$'\n'/, }) passen nicht zusammen." >&2; exit 1; }

# Ebenso die Prüfsummen der Bilder: Mit einer falschen lädt der Service Worker das Bild nie. Frühere Fassungen hatten noch keine
[ ! -e "$tmp/tools/bilderliste" ] || node "$tmp/tools/bilderliste/bilderliste.mjs" --pruefen

git diff --quiet HEAD || echo "Hinweis: Was noch nicht committet ist, kommt nicht mit."
[ -n "$(git branch -r --contains "$commit" 2>/dev/null)" ] || echo "Hinweis: Dieser Commit ist noch nicht auf GitHub."
echo "Version $version: $(git log -1 --format='%h %s' "$commit" | cut -c1-90)"

node --expose-internals server/verkleinern.mjs "$tmp"

# --checksum ohne --times: Unveränderte Dateien bleiben unberührt, und Browser laden sie nicht neu.
# Der Benutzer veroeffentlichen darf nur in den Ordner des Spiels schreiben, „.“ ist für ihn /srv/hanafuda (rrsync, s. einrichten.sh)
# --delay-updates, --delete-delay: Erst alles übertragen, dann auf einmal austauschen
rsync -r --checksum --compress --chmod=D755,F644 --delay-updates --delete-delay --itemize-changes "${probe[@]}" \
  "${WEG[@]/#/--exclude=}" "$tmp/" "veroeffentlichen@$SERVER:." | awk '{ n++ } n <= 30 { print } END { if (n > 30) print "… und " n - 30 " weitere"; print n + 0 " Änderungen" }'
[ ${#probe[@]} = 0 ] || exit 0

online=$(curl -fsS --max-time 15 --retry 3 "$ADRESSE/sw.js" | sed -nE 's/^const VERSION = ([0-9]+);.*/\1/p') || true
[ "$online" = "$version" ] || { echo "Übertragen, aber $ADRESSE liefert Version ${online:-(nichts)} statt $version." >&2; exit 1; }
echo "Online: $ADRESSE, Version $version"
