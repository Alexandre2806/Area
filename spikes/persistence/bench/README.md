# Outil de mesure des spikes de persistance

Charge le `Store` d'un spike (les 3 ont la même interface), puis mesure dans les mêmes conditions :

1. **Workflows écrits un par un :** 2 000 insertions, chacune validée tout de suite, comme depuis l'API.
2. **Requête dans le JSON :** 200 fois « quels workflows actifs démarrent sur `timer` ? » (la moitié des 2 000), temps médian.
3. **Écritures concurrentes :** 8 hooks, chacun avec sa connexion, écrivent 500 événements chacun en même temps ; débit total, écritures refusées et nombre d'événements gardés.

Il affiche une ligne de tableau Markdown, à coller dans `spikes/persistence/DISTANCE.md`.

## Le plus simple

Depuis `spikes/persistence`, le script démarre les serveurs, passe les tests puis mesure :

```bash
./run-spikes.sh --bench
```

## À la main

```bash
docker compose up -d                                   # PostgreSQL et MongoDB
postgresql/.venv/bin/python bench/bench.py --spike postgresql
mongodb/.venv/bin/python bench/bench.py --spike mongodb
sqlite/.venv/bin/python bench/bench.py --spike sqlite
```

| Option | Rôle | Par défaut |
|---|---|---|
| `--spike` | `postgresql`, `mongodb` ou `sqlite` | obligatoire |
| `--workflows` | workflows écrits un par un | 2000 |
| `--threads` | hooks qui écrivent en même temps | 8 |
| `--events` | événements écrits par chaque hook | 500 |

## À savoir

- L'outil, les serveurs et le script tournent sur la même machine : les chiffres ne valent que pour comparer les 3 bases entre elles, mesurées au même moment.
- Chaque base garde ses réglages par défaut (pas de pool de connexions, pas de mode WAL pour SQLite), comme pour les spikes back-end.
