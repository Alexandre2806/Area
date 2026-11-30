# Spikes persistance · comparaison

## Ce qu'on compare

Les 3 spikes (PostgreSQL, MongoDB, SQLite) font la même chose, en 8 étapes tirées de ce que le serveur AREA demandera à sa base. Ils exposent la même classe `Store` (Python, comme le serveur) et passent les mêmes tests :

1. L'adresse de la base est lue dans la variable d'environnement `DATABASE_URL`.
2. Créer, relire et modifier un utilisateur.
3. Créer, relire et modifier un workflow, dont la définition (déclencheur, condition, réactions) est du JSON.
4. Chercher dans ce JSON : « quels workflows actifs démarrent sur le service `timer` ? », la question que posent les hooks.
5. **Déduplication :** le même événement inséré 2 fois, puis par 8 threads au même instant, n'est gardé qu'une fois.
6. **Transaction :** créer un compte et son premier workflow ensemble ; si la 2e écriture échoue, la 1re est annulée.
7. **Migration :** ajouter un champ à une table qui contient déjà des données, sans les perdre.
8. **Sécurité :** une tentative d'injection est traitée comme une donnée ; supprimer un compte supprime ses workflows.

Un 10e test, propre à chaque base, montre ce qui se passe quand un hook écrit pendant qu'une autre transaction d'écriture est ouverte.

En plus, les dépendances de chaque spike sont auditées (`pip-audit`), et les performances mesurées avec le même outil (`bench/bench.py`).

## Distance parcourue

Les 3 spikes atteignent les 8 étapes. La différence est dans la **manière** d'y arriver : ce que la base garantit seule, et ce qu'il faut écrire (et ne pas oublier) dans le code.

**Pourquoi pas de comparaison au chrono :** comme pour le back-end, le temps aurait surtout mesuré ce que je connaissais déjà de chaque base. On compare sur des critères mesurables ; l'expérience de l'équipe est un critère à part, noté ouvertement dans `docs/tech/persistence.md`.

## Ce que la base fait pour nous

| | PostgreSQL | MongoDB | SQLite |
|---|---|---|---|
| Déduplication des événements | clé primaire + `ON CONFLICT DO NOTHING` | index unique + exception `DuplicateKeyError` | clé primaire + `INSERT OR IGNORE` |
| Transactions | natives | **seulement sur un replica set**, à démarrer et initialiser | natives |
| Écritures en même temps | oui, verrous par ligne | oui, verrous par document | **un seul écrivain** pour tout le fichier |
| Clés étrangères, suppression en cascade | oui, d'office | **non**, cascade écrite à la main | oui, mais **désactivées par défaut** (`PRAGMA` à chaque connexion) |
| Définition des workflows en JSON | `JSONB`, validé, interrogeable, indexable | document natif, indexable | texte + `json_extract`, validité à vérifier soi-même |
| Migrations | `ALTER TABLE` complet, Alembic | pas d'outil intégré, scripts à la main ; pas pris en charge par SQLAlchemy ni Alembic | `ALTER TABLE` limité, Alembic en « batch mode » |
| Injection | requêtes paramétrées | **opérateurs `$…` à filtrer à la main** | requêtes paramétrées |
| Authentification | mot de passe obligatoire (image officielle) | **désactivée par défaut** ; avec replica set, il faut en plus un `keyFile` | aucune : droits sur le fichier |
| Serveur à faire tourner | oui, un conteneur | oui, un conteneur en replica set | non, un fichier |
| Paquets installés pour la base | 2 (`psycopg`, `psycopg-binary`) | 2 (`pymongo`, `dnspython`) | 0 (bibliothèque standard) |
| Failles connues (`pip-audit`, 30/11) | 0 | 0 | 0 |
| Lignes de code, hors commentaires (`Store` + tests) | 91 + 94 | 89 + 96 | 103 + 99 |

## Performances

Outil : `bench/bench.py`. Pour relancer les 3 sur la même machine : `./run-spikes.sh --bench`, puis coller les lignes affichées ici.

Ce qui est mesuré : 2 000 workflows écrits un par un (comme depuis l'API), 200 fois la requête « workflows qui démarrent sur `timer` », puis 8 hooks qui écrivent 500 événements chacun en même temps, chacun avec sa connexion.

| Base | Workflows écrits un par un | Requête dans le JSON (médiane) | 8 hooks qui écrivent en même temps | Écritures refusées | Événements gardés |
|---|---|---|---|---|---|
| postgresql | 1 019 écritures/s | 0,47 ms | 4 897 écritures/s | 0 | 4000/4000 |
| mongodb | 491 écritures/s | 2,66 ms | 2 915 écritures/s | 0 | 4000/4000 |
| sqlite | 43 355 écritures/s | 0,37 ms | 24 284 écritures/s | 0 | 4000/4000 |

Mesures du 30/11, les 3 bases sur la même machine (celle de Yohan), au même moment. Le fichier SQLite est dans le dossier temporaire du système, qui peut être en mémoire : sur un vrai disque, SQLite écrit beaucoup moins vite (environ 1 000 écritures/s mesurées sur un autre environnement).

| | PostgreSQL | MongoDB | SQLite |
|---|---|---|---|
| Mémoire du serveur après la mesure | 31 Mo | 129 Mo | pas de serveur |
| Taille de l'image Docker | 298 Mo (`postgres:17-alpine`) | 952 Mo (`mongo:8.0`) | pas d'image |
| Gain avec 8 écrivains au lieu d'un | × 4,8 | × 5,9 | × 0,56 (baisse) |

## Ce qu'on en retient

- **SQLite** est le plus simple (rien à installer, pas de serveur) et le plus rapide ici, mais n'accepte qu'**un écrivain à la fois** : son débit baisse quand 8 hooks écrivent ensemble, et une transaction un peu longue (un run de workflow) bloque les autres jusqu'à l'erreur `database is locked`. Dans AREA, l'API, les hooks et les exécutions écrivent en même temps. Ses clés étrangères désactivées par défaut sont un piège pour la suppression des comptes.
- **MongoDB** est le plus naturel pour stocker la définition d'un workflow, mais tout ce qui relie les données (comptes, abonnements, tokens, workflows, exécutions) est à écrire et à garantir dans le code : cascade, contrôle des types contre l'injection, migrations. Ses transactions et son authentification demandent de la configuration en plus. C'est aussi le plus lent et le plus lourd ici (129 Mo de mémoire, image de 952 Mo).
- **PostgreSQL** garantit seul l'unicité, les transactions, les relations et les écritures concurrentes, et `JSONB` garde la souplesse d'un document pour la définition des workflows. Son coût : un serveur à faire tourner, mais léger (31 Mo de mémoire après la mesure), et le débit en écriture est multiplié par 5 quand 8 hooks écrivent ensemble.

Le choix final, avec les critères pondérés, est dans `docs/tech/persistence.md`.
