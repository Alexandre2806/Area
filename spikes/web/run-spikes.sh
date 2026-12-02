#!/usr/bin/env bash
# Lance les 3 spikes web : installe les dépendances, construit chaque spike (types vérifiés),
# puis passe les mêmes tests de bout en bout (Playwright + axe) contre le spike FastAPI de Thomas.
# En option : audit des dépendances et mesures (taille, vitesse).
#
# Usage, depuis spikes/web :
#   ./run-spikes.sh                 # les 3 spikes
#   ./run-spikes.sh vue             # un seul (react, vue ou svelte)
#   ./run-spikes.sh --audit         # audite aussi les dépendances de production (npm audit)
#   ./run-spikes.sh --bench         # mesure aussi taille et vitesse (lignes à coller dans DISTANCE.md)
#
# Demande : Node 20+ et Python 3.10+ (pour le spike FastAPI).
set -uo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
API="$ROOT/../backend/fastapi"
SPIKES=()
AUDIT=0; BENCH=0
for arg in "$@"; do
    case "$arg" in
        react|vue|svelte) SPIKES+=("$arg") ;;
        --audit) AUDIT=1 ;;
        --bench) BENCH=1 ;;
        *) echo "Argument inconnu : $arg"; exit 2 ;;
    esac
done
[ ${#SPIKES[@]} -eq 0 ] && SPIKES=(react vue svelte)

cd "$ROOT" || exit 1
echo "Installation des dépendances..."
npm install --no-fund --no-audit --silent || exit 1
npx playwright install chromium >/dev/null || exit 1
# Le spike FastAPI garde son propre environnement Python ; son code n'est pas modifié.
if [ ! -x "$API/.venv/bin/python" ]; then
    python3 -m venv "$API/.venv" && "$API/.venv/bin/pip" install -q -r "$API/requirements.txt" || exit 1
fi

# Lignes de code du spike, sans les lignes vides ni les commentaires.
count_lines() { cat "$1"/src/* | grep -cvE '^\s*($|//|<!--)'; }

# Paquets installés pour la production par ce spike (sans le spike lui-même).
count_packages() { npm ls --workspace "$1" --omit=dev --all --parseable 2>/dev/null | grep node_modules | grep -vc '/spike-'; }

# Taille du JavaScript envoyé au navigateur, compressé (gzip), en kB.
js_size() { cat "$1"/dist/assets/*.js | gzip -9 | wc -c | awk '{printf "%.1f kB", $1/1024}'; }

SUMMARY=(); SIZES=(); SPEEDS=()
for spike in "${SPIKES[@]}"; do
    echo
    echo "=== $spike ==="
    status="OK"

    start=$(date +%s%N)
    if npm run build --workspace "$spike" >"$ROOT/$spike/build.log" 2>&1; then
        build_ms=$(( ($(date +%s%N) - start) / 1000000 ))
        echo "  Build (types vérifiés) : ${build_ms} ms"
    else
        status="ECHEC (build)"; cat "$ROOT/$spike/build.log"
    fi

    if [ "$status" = "OK" ]; then
        echo "  Tests :"
        SPIKE="$spike" npx playwright test tests 2>&1 | grep -E '✓|✘|passed|failed' | sed 's/^/    /'
        [ "${PIPESTATUS[0]}" -eq 0 ] || status="ECHEC (tests)"
    fi

    if [ $AUDIT -eq 1 ]; then
        echo "  Audit des dépendances de production (npm audit) :"
        npm audit --workspace "$spike" --omit=dev 2>&1 | sed 's/^/    /'
    fi

    if [ $BENCH -eq 1 ] && [ "$status" = "OK" ]; then
        SIZES+=("| $spike | ${build_ms} ms | $(js_size "$spike") | $(count_packages "$spike") | $(count_lines "$spike") |")
        SPEEDS+=("$(SPIKE="$spike" npx playwright test bench 2>&1 | grep -E "^\| $spike ")")
    fi

    rm -f "$ROOT/$spike/build.log"
    SUMMARY+=("$spike|$status")
done

echo
echo "=== Bilan ==="
for line in "${SUMMARY[@]}"; do IFS='|' read -r a b <<<"$line"; printf "%-8s %s\n" "$a" "$b"; done

if [ $BENCH -eq 1 ]; then
    echo
    echo "Lignes à coller dans DISTANCE.md :"
    echo "| Spike | Build (types vérifiés) | JS envoyé (gzip) | Paquets de production | Lignes de code |"
    echo "|---|---|---|---|---|"
    printf '%s\n' "${SIZES[@]}"
    echo
    echo "| Spike | Affichage (LCP, médiane de 5) | 200 ajouts de réaction | 100 déplacements dans une liste de 201 |"
    echo "|---|---|---|---|"
    printf '%s\n' "${SPEEDS[@]}"
fi
