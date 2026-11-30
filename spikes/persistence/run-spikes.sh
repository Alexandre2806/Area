#!/usr/bin/env bash
# Lance les 3 spikes de persistance : démarre les serveurs (docker compose), installe les
# dépendances, passe les tests, et en option mesure les performances et audite les dépendances.
#
# Usage, depuis spikes/persistence :
#   ./run-spikes.sh                  # les 3 spikes
#   ./run-spikes.sh sqlite           # un seul (postgresql, mongodb ou sqlite)
#   ./run-spikes.sh --bench          # mesure aussi les performances (lignes à coller dans DISTANCE.md)
#   ./run-spikes.sh --audit          # audite aussi les dépendances (pip-audit)
#   ./run-spikes.sh --keep           # laisse les serveurs allumés à la fin
#
# Demande : Python 3.10+, et Docker avec docker compose pour postgresql et mongodb.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SPIKES=()
BENCH=0; AUDIT=0; KEEP=0
for arg in "$@"; do
    case "$arg" in
        postgresql|mongodb|sqlite) SPIKES+=("$arg") ;;
        --bench) BENCH=1 ;;
        --audit) AUDIT=1 ;;
        --keep)  KEEP=1 ;;
        *) echo "Argument inconnu : $arg"; exit 2 ;;
    esac
done
[ ${#SPIKES[@]} -eq 0 ] && SPIKES=(postgresql mongodb sqlite)

PYTHON="$(command -v python3 || command -v python)"
[ -z "$PYTHON" ] && { echo "Python 3 introuvable"; exit 1; }

SUMMARY=(); BENCH_ROWS=(); SERVERS_STARTED=0

# Attend que la base réponde vraiment (jusqu'à 90 s la première fois : téléchargement des images).
wait_db() {
    local spike="$1" deadline=$((SECONDS + 90))
    while [ $SECONDS -lt $deadline ]; do
        if (cd "$ROOT/$spike" && .venv/bin/python - <<'EOF' >/dev/null 2>&1
from store import Store
s = Store()
s.init()
s.close()
EOF
        ); then return 0; fi
        sleep 2
    done
    return 1
}

run_spike() {
    local spike="$1" start=$SECONDS status="OK"
    echo
    echo "=== $spike ==="
    cd "$ROOT/$spike" || return 1

    if [ "$spike" != "sqlite" ]; then
        command -v docker >/dev/null || { echo "  docker introuvable"; SUMMARY+=("$spike|ERREUR (docker)|0 s"); return; }
        docker compose -f "$ROOT/docker-compose.yml" up -d "$spike" >/dev/null || { SUMMARY+=("$spike|ERREUR (compose)|0 s"); return; }
        SERVERS_STARTED=1
    fi

    [ -x .venv/bin/python ] || "$PYTHON" -m venv .venv
    .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt || status="ERREUR (pip)"

    if [ "$spike" != "sqlite" ] && [ "$status" = "OK" ]; then
        echo "  Attente du serveur..."
        wait_db "$spike" || status="ERREUR (serveur injoignable)"
    fi

    if [ "$status" = "OK" ]; then
        echo "  Tests :"
        .venv/bin/python -m pytest -q -p no:cacheprovider | sed 's/^/    /'
        [ "${PIPESTATUS[0]}" -eq 0 ] || status="ECHEC (tests)"
    fi

    if [ $AUDIT -eq 1 ]; then
        echo "  Audit des dépendances (pip-audit) :"
        .venv/bin/python -m pip install -q --disable-pip-version-check pip-audit
        .venv/bin/python -m pip_audit -r requirements.txt 2>&1 | sed 's/^/    /'
    fi

    if [ $BENCH -eq 1 ] && [ "$status" = "OK" ]; then
        echo "  Mesures :"
        local row
        row="$(.venv/bin/python "$ROOT/bench/bench.py" --spike "$spike")"
        echo "    $row"
        BENCH_ROWS+=("$row")
        if [ "$spike" != "sqlite" ]; then
            local cid
            cid="$(docker compose -f "$ROOT/docker-compose.yml" ps -q "$spike")"
            echo "    Mémoire du serveur après la mesure : $(docker stats --no-stream --format '{{.MemUsage}}' "$cid")"
            echo "    Taille de l'image : $(docker image inspect "$(docker inspect --format '{{.Config.Image}}' "$cid")" --format '{{.Size}}' | awk '{printf "%.0f Mo", $1/1000000}')"
        fi
    fi

    SUMMARY+=("$spike|$status|$((SECONDS - start)) s")
}

for spike in "${SPIKES[@]}"; do run_spike "$spike"; done

if [ $SERVERS_STARTED -eq 1 ] && [ $KEEP -eq 0 ]; then
    docker compose -f "$ROOT/docker-compose.yml" down -v >/dev/null 2>&1
fi

echo
echo "=== Bilan ==="
printf "%-12s %-32s %s\n" "Spike" "Résultat" "Durée"
for line in "${SUMMARY[@]}"; do IFS='|' read -r a b c <<<"$line"; printf "%-12s %-32s %s\n" "$a" "$b" "$c"; done

if [ ${#BENCH_ROWS[@]} -gt 0 ]; then
    echo
    echo "Lignes à coller dans DISTANCE.md :"
    echo "| Base | Workflows écrits un par un | Requête dans le JSON (médiane) | 8 hooks qui écrivent en même temps | Écritures refusées | Événements gardés |"
    echo "|---|---|---|---|---|---|"
    for row in "${BENCH_ROWS[@]}"; do echo "$row"; done
fi
