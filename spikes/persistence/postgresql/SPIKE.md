# Spike · PostgreSQL

## Cadre

- **Mêmes étapes pour les 3 bases** (PostgreSQL, MongoDB, SQLite), toutes tirées de ce que le serveur AREA demandera à sa base : comptes, workflows, déduplication des événements des hooks. Le code est en Python, comme le serveur (voir `docs/tech/backend.md`).
- **Pas de comparaison au chrono :** comme pour le back-end, le temps aurait surtout mesuré ce que je connaissais déjà de chaque base. La comparaison se fait sur des critères mesurables (voir `spikes/persistence/DISTANCE.md`).
- Les 3 spikes ont la même classe `Store` et les mêmes tests : seule la base change.

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. Adresse de la base lue dans `DATABASE_URL` | oui |
| 2. Créer, relire et modifier un utilisateur | oui |
| 3. Créer, relire et modifier un workflow (définition JSON) | oui, colonne `JSONB` relue directement en `dict` |
| 4. Chercher dans le JSON : workflows actifs qui démarrent sur `timer` | oui, opérateurs `->` / `->>` + index sur l'expression |
| 5. Le même événement inséré 2 fois, puis par 8 threads en même temps, n'est gardé qu'une fois | oui, clé primaire + `ON CONFLICT DO NOTHING` |
| 6. Transaction : compte + workflow, tout ou rien | oui, `with conn.transaction()` |
| 7. Migration : ajouter un champ sans perdre les données | oui, `ALTER TABLE … ADD COLUMN IF NOT EXISTS` |
| 8. Sécurité : injection traitée comme du texte, suppression en cascade | oui, clés étrangères actives d'office |

Résultat le 30/11 avec `./run-spikes.sh` : **10 tests passent**.

## Lancer

```bash
cd spikes/persistence
./run-spikes.sh postgresql            # démarre PostgreSQL 17 (docker compose), 10 tests
./run-spikes.sh postgresql --bench    # + mesures
./run-spikes.sh postgresql --audit    # + audit des dépendances

# à la main
docker compose up -d postgresql
cd postgresql && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest            # adresse par défaut : postgresql://area:area@localhost:55432/area_spike
```

## Constats

- **Plusieurs écrivains en même temps :** les verrous portent sur les lignes. Pendant qu'une transaction d'écriture est ouverte, un hook écrit un autre événement sans attendre (`test_open_write_transaction_does_not_block_other_writers`, avec un délai max de 200 ms). C'est le cas d'AREA : API, hooks et exécutions écrivent en même temps.
- **Déduplication portée par la base :** la clé primaire `(action_id, event_id)` et `ON CONFLICT DO NOTHING RETURNING 1` disent en une requête si l'événement est nouveau, même quand 8 hooks l'insèrent au même instant. Aucun verrou à écrire dans le code.
- **JSONB :** la définition du workflow est stockée en JSON binaire, validée à l'insertion, interrogeable (`definition -> 'trigger' ->> 'service'`) et indexable. On garde la souplesse d'un document pour les nœuds sans renoncer aux relations pour le reste.
- **Intégrité :** clés étrangères et `ON DELETE CASCADE` actives sans réglage : supprimer un compte supprime ses workflows (utile pour SEC-GDPR).
- **Transactions :** natives, sans configuration ; une exception dans le bloc annule tout.
- **Migrations :** `ALTER TABLE` complet, et c'est la base la mieux prise en charge par SQLAlchemy et Alembic (le choix du back-end).
- **Sécurité :** l'image officielle refuse de démarrer sans mot de passe ; comptes et droits par rôle ; requêtes paramétrées (`%s`) contre l'injection SQL. Le chiffrement des tokens (SEC-CRYPTO) se fera dans le serveur, pas dans la base, pour que la clé ne soit jamais dans la base.
- **Coût :** un serveur de plus à faire tourner (un conteneur dans docker compose).
- **Code :** 91 lignes pour le `Store` (dont 21 de schéma SQL), 94 pour les tests (hors lignes vides, commentaires et docstrings).
- **Dépendances :** 2 paquets (`psycopg`, `psycopg-binary`), plus `pytest`.

## Audit des dépendances

Outil : `pip-audit`, le 30/11, sur `requirements.txt` (psycopg 3.3.9, pytest 9.2.0) : **0 faille connue**.

## Performances mesurées

Mesure du 30/11 sur la machine de Yohan, les 3 bases au même moment, avec `./run-spikes.sh --bench` (outil : `bench/bench.py`) : 2 000 workflows écrits un par un, 200 requêtes dans le JSON, puis 8 hooks qui écrivent 500 événements chacun en même temps.

| Mesure | Résultat |
|---|---|
| Workflows écrits un par un | 1 019 écritures/s |
| Requête dans le JSON (médiane) | 0,47 ms |
| 8 hooks qui écrivent en même temps | 4 897 écritures/s, au total |
| Écritures refusées | 0 |
| Événements gardés | 4 000 / 4 000 |
| Mémoire du serveur après la mesure | 31 Mo |
| Taille de l'image Docker (`postgres:17-alpine`) | 298 Mo |

À 8 écrivains, le débit total est près de 5 fois celui d'un seul : les hooks écrivent vraiment en parallèle.

## Ce qui a demandé le plus de travail

- Le démarrage du serveur pour les tests : attendre qu'il réponde vraiment, pas seulement que le conteneur soit lancé (boucle d'attente dans `run-spikes.sh`).

## Ce qu'il faudrait pour aller plus loin

- Écrire le schéma avec SQLAlchemy et le créer par une migration Alembic rejouable depuis zéro (tâche S1 du 30/11 → 01/12).
- Un pool de connexions (`psycopg_pool`) pour l'API et les hooks.
- Tester une sauvegarde puis une restauration avec `pg_dump` / `pg_restore` (utile pour SYS-BACKUP).
