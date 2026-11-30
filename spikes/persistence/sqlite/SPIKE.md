# Spike · SQLite

## Cadre

- **Mêmes étapes pour les 3 bases** (PostgreSQL, MongoDB, SQLite), toutes tirées de ce que le serveur AREA demandera à sa base : comptes, workflows, déduplication des événements des hooks. Le code est en Python, comme le serveur (voir `docs/tech/backend.md`).
- **Pas de comparaison au chrono :** comme pour le back-end, le temps aurait surtout mesuré ce que je connaissais déjà de chaque base. La comparaison se fait sur des critères mesurables (voir `spikes/persistence/DISTANCE.md`).
- Les 3 spikes ont la même classe `Store` et les mêmes tests : seule la base change.

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. Adresse de la base lue dans `DATABASE_URL` | oui (chemin du fichier) |
| 2. Créer, relire et modifier un utilisateur | oui |
| 3. Créer, relire et modifier un workflow (définition JSON) | oui |
| 4. Chercher dans le JSON : workflows actifs qui démarrent sur `timer` | oui, `json_extract` + index sur l'expression |
| 5. Le même événement inséré 2 fois, puis par 8 threads en même temps, n'est gardé qu'une fois | oui, clé primaire + `INSERT OR IGNORE` |
| 6. Transaction : compte + workflow, tout ou rien | oui, `BEGIN` / `ROLLBACK` à la main |
| 7. Migration : ajouter un champ sans perdre les données | oui, `ALTER TABLE … ADD COLUMN` |
| 8. Sécurité : injection traitée comme du texte, suppression en cascade | oui, mais les clés étrangères sont **désactivées par défaut** |

## Lancer

```bash
cd spikes/persistence
./run-spikes.sh sqlite            # 10 tests
./run-spikes.sh sqlite --bench    # + mesures
./run-spikes.sh sqlite --audit    # + audit des dépendances

# à la main
cd sqlite && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest
```

## Constats

- **Rien à installer :** `sqlite3` est dans la bibliothèque standard de Python, la base est un simple fichier. Aucun serveur, aucun conteneur.
- **Un seul écrivain à la fois pour tout le fichier :** pendant qu'une transaction d'écriture est ouverte, toute autre écriture attend, puis échoue avec `database is locked` après son délai (5 s par défaut). Le test `test_single_writer_blocks_other_writers` le montre. Dans AREA, l'API, les hooks et l'exécution des workflows écrivent en même temps : un run un peu long bloquerait les hooks.
- **Clés étrangères désactivées par défaut :** il faut `PRAGMA foreign_keys = ON` à **chaque** connexion, sinon `ON DELETE CASCADE` est ignoré sans aucune erreur. Un oubli laisserait des workflows et des tokens orphelins après la suppression d'un compte.
- **Pas de réseau :** la base est un fichier local. Le serveur et un futur worker (ou une sauvegarde) dans des conteneurs séparés devraient partager ce fichier par un volume, ce que SQLite déconseille.
- **JSON :** stocké en texte et interrogé avec `json_extract`, avec un index sur l'expression. Ça marche, mais la validité n'est vérifiée que par un `CHECK (json_valid(...))` à écrire soi-même.
- **Migrations :** `ALTER TABLE` est limité (pas de modification ni de suppression de colonne directe) ; Alembic contourne en recréant la table (« batch mode »).
- **Sécurité :** aucun compte ni mot de passe, la seule protection est le droit d'accès au fichier. Les requêtes paramétrées (`?`) empêchent l'injection SQL.
- **Code :** 103 lignes pour le `Store`, 99 pour les tests (hors lignes vides, commentaires et docstrings).
- **Dépendances :** aucune pour la base ; `pytest` pour les tests.

## Audit des dépendances

Outil : `pip-audit`, le 30/11, sur `requirements.txt` (pytest 9.2.0 seulement) : **0 faille connue**.

## Performances mesurées

Mesure du 30/11 sur la machine de Yohan, les 3 bases au même moment, avec `./run-spikes.sh --bench` (outil : `bench/bench.py`) : 2 000 workflows écrits un par un, 200 requêtes dans le JSON, puis 8 hooks qui écrivent 500 événements chacun en même temps.

| Mesure | Résultat |
|---|---|
| Workflows écrits un par un | 43 355 écritures/s |
| Requête dans le JSON (médiane) | 0,37 ms |
| 8 hooks qui écrivent en même temps | 24 284 écritures/s, au total |
| Écritures refusées | 0 (le délai de 5 s suffit : chaque écriture est très courte) |
| Événements gardés | 4 000 / 4 000 |

- **Le plus rapide des 3 ici**, de loin : pas de réseau ni de serveur, la base est dans le processus. Le fichier de mesure est créé dans le dossier temporaire du système, qui peut être en mémoire selon la machine : sur un vrai disque, le chiffre serait plus bas (environ 1 000 écritures/s mesurées sur un autre environnement).
- **À 8 écrivains, le débit total baisse** (24 284 contre 43 355 avec un seul) : les écritures passent l'une après l'autre et se gênent. PostgreSQL et MongoDB, eux, gagnent 5 à 6 fois en parallèle.

## Ce qui a demandé le plus de travail

- Comprendre pourquoi un test de suppression en cascade passait sans rien supprimer : les clés étrangères sont désactivées par défaut.
- Le test de déduplication en parallèle : une connexion SQLite créée dans un thread ne peut pas être utilisée par un autre ; chaque « hook » doit ouvrir la sienne.

## Ce qu'il faudrait pour aller plus loin

- Le mode WAL (`PRAGMA journal_mode = WAL`) laisse lire pendant une écriture, mais garde **un seul écrivain** : ça ne règle pas le problème des hooks.
- Passer par SQLAlchemy + Alembic (batch mode) pour comparer les migrations dans les mêmes conditions que PostgreSQL.
