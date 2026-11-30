# Spike · MongoDB

## Cadre

- **Mêmes étapes pour les 3 bases** (PostgreSQL, MongoDB, SQLite), toutes tirées de ce que le serveur AREA demandera à sa base : comptes, workflows, déduplication des événements des hooks. Le code est en Python, comme le serveur (voir `docs/tech/backend.md`).
- **Pas de comparaison au chrono :** comme pour le back-end, le temps aurait surtout mesuré ce que je connaissais déjà de chaque base. La comparaison se fait sur des critères mesurables (voir `spikes/persistence/DISTANCE.md`).
- Les 3 spikes ont la même classe `Store` et les mêmes tests : seule la base change.

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. Adresse de la base lue dans `DATABASE_URL` | oui |
| 2. Créer, relire et modifier un utilisateur | oui |
| 3. Créer, relire et modifier un workflow (définition JSON) | oui, le workflow est un document |
| 4. Chercher dans le JSON : workflows actifs qui démarrent sur `timer` | oui, `definition.trigger.service` + index |
| 5. Le même événement inséré 2 fois, puis par 8 threads en même temps, n'est gardé qu'une fois | oui, index unique + `DuplicateKeyError` |
| 6. Transaction : compte + workflow, tout ou rien | oui, mais **seulement sur un replica set** |
| 7. Migration : ajouter un champ sans perdre les données | oui, script `update_many` écrit à la main |
| 8. Sécurité : injection refusée, suppression en cascade | oui, mais les deux sont **à écrire dans le code** |

Résultat le 30/11 avec `./run-spikes.sh` : **10 tests passent**.

## Lancer

```bash
cd spikes/persistence
./run-spikes.sh mongodb            # démarre MongoDB 8.0 en replica set (docker compose), 10 tests
./run-spikes.sh mongodb --bench    # + mesures
./run-spikes.sh mongodb --audit    # + audit des dépendances

# à la main
docker compose up -d mongodb
cd mongodb && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest         # adresse par défaut : mongodb://localhost:57017/area_spike?replicaSet=rs0&directConnection=true
```

## Constats

- **Transactions seulement sur un replica set :** même avec un seul serveur, il faut le lancer en replica set (`--replSet rs0`) puis l'initialiser (`rs.initiate`). C'est fait dans `docker-compose.yml` par le healthcheck : une configuration en plus, et un piège si on l'oublie en production.
- **Authentification désactivée par défaut**, et l'activer avec un replica set demande en plus un fichier de clé partagé (`keyFile`) avec des droits précis. Le spike tourne donc sans mot de passe : à corriger avant tout vrai déploiement.
- **Injection NoSQL :** si un JSON reçu par l'API contient `{"$ne": ""}` à la place d'un email, MongoDB le prend pour un opérateur et renvoie n'importe quel compte. Le spike refuse tout ce qui n'est pas une chaîne (`_check_text`) ; il faut y penser à chaque requête.
- **Pas de clés étrangères :** supprimer un compte ne supprime pas ses workflows. La cascade est écrite à la main, dans une transaction (`delete_user`). Même chose pour toute relation : comptes, abonnements, tokens, workflows, exécutions.
- **Déduplication :** un index unique `(action_id, event_id)` fait le travail ; le doublon arrive sous forme d'exception (`DuplicateKeyError`) à attraper.
- **Workflows :** c'est là que MongoDB est le plus naturel, la définition est un document lu et écrit tel quel.
- **Migrations :** pas de schéma, donc pas d'outil de migration intégré ; chaque changement est un script à écrire, versionner et rejouer soi-même. Alembic et SQLAlchemy (choisis avec FastAPI dans `docs/tech/backend.md`) ne prennent pas en charge MongoDB : il faudrait un autre outil (ODM).
- **Code :** 89 lignes pour le `Store`, 96 pour les tests (hors lignes vides, commentaires et docstrings).
- **Dépendances :** 2 paquets (`pymongo`, `dnspython`), plus `pytest`.

## Audit des dépendances

Outil : `pip-audit`, le 30/11, sur `requirements.txt` (pymongo 4.20.2, pytest 9.2.0) : **0 faille connue**.

## Performances mesurées

Mesure du 30/11 sur la machine de Yohan, les 3 bases au même moment, avec `./run-spikes.sh --bench` (outil : `bench/bench.py`) : 2 000 workflows écrits un par un, 200 requêtes dans le JSON, puis 8 hooks qui écrivent 500 événements chacun en même temps.

| Mesure | Résultat |
|---|---|
| Workflows écrits un par un | 491 écritures/s |
| Requête dans le JSON (médiane) | 2,66 ms |
| 8 hooks qui écrivent en même temps | 2 915 écritures/s, au total |
| Écritures refusées | 0 |
| Événements gardés | 4 000 / 4 000 |
| Mémoire du serveur après la mesure | 129 Mo |
| Taille de l'image Docker (`mongo:8.0`) | 952 Mo |

Le plus lent des 3 ici, avec 4 fois la mémoire de PostgreSQL et une image 3 fois plus lourde. Les écritures en parallèle passent bien (6 fois le débit d'un seul écrivain).

## Ce qui a demandé le plus de travail

- Faire marcher les transactions : replica set à démarrer et à initialiser, collections à créer avant la transaction, adresse de connexion avec `replicaSet` et `directConnection`.
- Remplacer ce que les bases relationnelles font seules : cascade à la suppression, contrôle des types contre l'injection, script de migration.

## Ce qu'il faudrait pour aller plus loin

- Activer l'authentification avec un `keyFile` et un utilisateur limité à la base `area`.
- Essayer un ODM (Beanie ou MongoEngine) pour voir ce qu'il apporte en validation et en migrations.
- Tester `mongodump` / `mongorestore` pour les sauvegardes.
