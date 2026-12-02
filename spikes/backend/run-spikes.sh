#!/usr/bin/env bash
# Lance les 3 spikes back-end : installe les dépendances, passe les tests,
# démarre chaque serveur sur le port 8080 et vérifie /ping, /docs, la validation et /summarize.
#
# Usage, depuis spikes/backend :
#   ./run-spikes.sh                  # les 3 spikes
#   ./run-spikes.sh fastapi          # un seul (fastapi, nestjs ou go)
#   ./run-spikes.sh go --keep        # laisse ce serveur allumé pour tester à la main
#   ./run-spikes.sh --bench          # mesure aussi les performances (outil dans bench/, demande Go)
#   ./run-spikes.sh --bench --seconds 15
#   ./run-spikes.sh --audit          # audite aussi les dépendances (pip-audit, npm audit, govulncheck)
#   ./run-spikes.sh --port 9090      # autre port que 8080
#
# Demande : Python 3, Node.js 20+, Go 1.24+ (voir install-deps.sh).
set -uo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SPIKES=()
BENCH=0; AUDIT=0; KEEP=0; PORT=8080; DURATION=8
while [ $# -gt 0 ]; do
    case "$1" in
        fastapi|nestjs|go) SPIKES+=("$1") ;;
        --bench)   BENCH=1 ;;
        --audit)   AUDIT=1 ;;
        --keep)    KEEP=1 ;;
        --port)    PORT="$2"; shift ;;
        --seconds) DURATION="$2"; shift ;;
        *) echo "Argument inconnu : $1"; exit 2 ;;
    esac
    shift
done
[ ${#SPIKES[@]} -eq 0 ] && SPIKES=(fastapi nestjs go)
# --keep n'a de sens qu'avec un seul spike (sinon les serveurs se battraient pour le port)
[ ${#SPIKES[@]} -ne 1 ] && KEEP=0

export PORT
BASE="http://127.0.0.1:$PORT"
TMP="${TMPDIR:-/tmp}"
SUMMARY=()
VALID='{"name":"demo","trigger":{"service":"timer","action":"every_day"},"reactions":[{"service":"discord","action":"send_message"}]}'
BAD='{"name":"demo","trigger":{"service":"timer","action":"every_day"},"reactions":[]}'

indent() { sed 's/^/    /'; }

# Code HTTP d'une requête (000 si le serveur ne répond pas)
http_code() { curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$@"; }

# Lit un champ d'une réponse JSON
json_field() { python3 -c "import json,sys; print(json.load(sys.stdin).get('$1',''))" 2>/dev/null; }

BENCH_EXE=""
if [ $BENCH -eq 1 ]; then
    if command -v go >/dev/null && (cd "$ROOT/bench" && go build -o "$TMP/area-bench" .); then
        BENCH_EXE="$TMP/area-bench"
    fi
fi

# Vérifie le serveur lancé (PID en argument), puis l'arrête sauf --keep. Retourne 0 si tout est OK.
check_server() {
    local pid="$1" deadline=$((SECONDS + 90)) ping=""
    echo "  Démarrage du serveur (jusqu'à 90 s la première fois)..."
    while [ $SECONDS -lt $deadline ]; do
        ping="$(curl -s --max-time 5 "$BASE/ping" | json_field status)" && [ "$ping" = "ok" ] && break
        sleep 1
    done

    local docs valid bad summary provider
    docs="$(http_code "$BASE/docs")"
    valid="$(http_code -X POST -H 'Content-Type: application/json' -d "$VALID" "$BASE/workflows")"
    bad="$(http_code -X POST -H 'Content-Type: application/json' -d "$BAD" "$BASE/workflows")"
    local resp
    resp="$(curl -s --max-time 60 -X POST -H 'Content-Type: application/json; charset=utf-8' \
        -d '{"text":"Le serveur AREA lance les workflows tout seul, meme sans client ouvert."}' "$BASE/summarize")"
    summary="$(echo "$resp" | json_field summary)"
    provider="$(echo "$resp" | json_field provider)"

    echo "  /ping            : $([ "$ping" = "ok" ] && echo 'OK {"status":"ok"}' || echo ECHEC)"
    echo "  /docs            : HTTP $docs"
    echo "  workflow valide  : HTTP $valid (attendu 201)"
    echo "  sans reaction    : HTTP $bad (attendu 400)"
    echo "  /summarize       : $([ -n "$summary" ] && echo "OK ($provider) : $summary" || echo ECHEC)"

    local ok=1
    [ "$ping" = "ok" ] && [ "$docs" = 200 ] && [ "$valid" = 201 ] && [ "$bad" = 400 ] && [ -n "$summary" ] && ok=0

    if [ $BENCH -eq 1 ] && [ $ok -eq 0 ]; then
        if [ -n "$BENCH_EXE" ]; then
            echo "  Mesure de charge ($DURATION s, 50 connexions) :"
            echo -n "    GET /ping       : "; "$BENCH_EXE" -url "$BASE/ping" -d "${DURATION}s"
            echo -n "    POST /workflows : "; "$BENCH_EXE" -url "$BASE/workflows" -method POST -body "$VALID" -d "${DURATION}s"
            kill -0 "$pid" 2>/dev/null && echo "    Mémoire du serveur : $(( $(ps -o rss= -p "$pid") / 1024 )) Mo"
        else
            echo "  Mesure de charge ignorée : Go est nécessaire pour construire l'outil."
        fi
    fi

    if [ $KEEP -eq 1 ]; then
        echo "  Serveur laissé allumé sur $BASE (PID $pid). Arrête-le avec : kill $pid"
    else
        kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
    fi
    return $ok
}

# Chaque spike renvoie 0 (OK), 1 (ECHEC) ou 2 (ERREUR, message déjà affiché)
err() { echo "  Erreur : $1"; return 2; }

spike_fastapi() {
    command -v python3 >/dev/null || { err "Python 3 introuvable : sudo apt install python3 python3-venv"; return; }
    cd "$ROOT/fastapi" || return 2
    echo "  $(python3 --version)"
    [ -x .venv/bin/python ] || { rm -rf .venv; python3 -m venv .venv || { err "création du .venv en échec"; return; }; }
    .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt || { err "installation des dépendances en échec"; return; }
    echo "  Tests :"
    .venv/bin/python -m pytest -q -p no:cacheprovider | indent
    [ "${PIPESTATUS[0]}" -eq 0 ] || { err "tests en échec"; return; }
    if [ $AUDIT -eq 1 ]; then
        echo "  Audit des dépendances (pip-audit) :"
        .venv/bin/python -m pip install -q --disable-pip-version-check pip-audit
        .venv/bin/python -m pip_audit -r requirements.txt 2>&1 | indent
    fi
    .venv/bin/python main.py >/dev/null 2>&1 &
    check_server $!
}

spike_nestjs() {
    command -v node >/dev/null || { err "node introuvable : installe Node.js 20+"; return; }
    cd "$ROOT/nestjs" || return 2
    echo "  node $(node --version)"
    # réinstalle si package-lock.json a changé depuis la dernière installation
    if [ ! -f node_modules/.package-lock.json ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
        npm ci --no-audit --no-fund || { err "npm ci en échec"; return; }
    fi
    echo "  Tests :"
    npm test --silent 2>&1 | indent
    [ "${PIPESTATUS[0]}" -eq 0 ] || { err "tests en échec"; return; }
    if [ $AUDIT -eq 1 ]; then
        echo "  Audit des dépendances de production (npm audit --omit=dev) :"
        npm audit --omit=dev | indent
        echo "  Audit de toutes les dépendances, développement compris (npm audit) :"
        npm audit | indent
    fi
    npm run build --silent || { err "build en échec"; return; }
    node dist/main.js >/dev/null 2>&1 &
    check_server $!
}

spike_go() {
    command -v go >/dev/null || { err "go introuvable : installe Go 1.24+ (sudo apt install golang-go)"; return; }
    cd "$ROOT/go" || return 2
    echo "  $(go version)"
    echo "  Tests :"
    go test ./... 2>&1 | indent
    [ "${PIPESTATUS[0]}" -eq 0 ] || { err "tests en échec"; return; }
    if [ $AUDIT -eq 1 ]; then
        local vuln
        vuln="$(go env GOPATH)/bin/govulncheck"
        if [ ! -x "$vuln" ]; then
            echo "  Installation de govulncheck..."
            go install golang.org/x/vuln/cmd/govulncheck@latest
        fi
        echo "  Audit (govulncheck) :"
        "$vuln" ./... 2>&1 | indent
    fi
    go build -o "$TMP/area-spike-go" . || { err "build en échec"; return; }
    "$TMP/area-spike-go" >/dev/null 2>&1 &
    check_server $!
}

for spike in "${SPIKES[@]}"; do
    echo
    echo "=== $spike ==="
    start=$SECONDS
    "spike_$spike"
    case $? in 0) status=OK ;; 1) status=ECHEC ;; *) status=ERREUR ;; esac
    SUMMARY+=("$spike|$status|$((SECONDS - start)) s")
done

echo
echo "=== Bilan ==="
printf "%-10s %-10s %s\n" "Spike" "Résultat" "Durée"
for line in "${SUMMARY[@]}"; do IFS='|' read -r a b c <<<"$line"; printf "%-10s %-10s %s\n" "$a" "$b" "$c"; done
