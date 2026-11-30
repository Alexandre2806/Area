# Choix de la persistance

**Statut :** proposé · **Date :** 30/11 · **Auteur :** Yohan

## Besoin

La base garde tout ce dont le serveur a besoin entre deux requêtes et entre deux redémarrages :

- les **comptes** (local et Google OIDC), les **abonnements aux services** et leurs **tokens délégués**, les **workflows**, leurs **exécutions** : des données très liées entre elles ;
- les **événements déjà vus par les hooks**, pour ne jamais traiter deux fois la même occurrence, même si deux hooks la voient au même instant ou après un redémarrage ;
- la **définition de chaque workflow** (déclencheur, condition, réactions, paramètres), dont la forme varie d'un nœud à l'autre.

Le sujet et nos features imposent aussi :

- des **migrations rejouables depuis zéro**, en local, en CI et dans docker compose ;
- des **écritures en même temps** : l'API, les hooks et l'exécution des workflows tournent ensemble ;
- pour nos features : tokens chiffrés au repos (SEC-CRYPTO), suppression complète d'un compte (SEC-GDPR), sauvegardes et restauration (SYS-BACKUP).

Le back-end est en **Python + FastAPI**, avec SQLAlchemy et Alembic prévus pour la base (voir `docs/tech/backend.md`). La charge est faible : quelques utilisateurs et des hooks toutes les quelques minutes.

## Options étudiées

Trois bases, chacune essayée dans un spike qui fait les mêmes 8 étapes : adresse lue dans `DATABASE_URL`, CRUD d'un utilisateur, CRUD d'un workflow en JSON, requête dans ce JSON, déduplication d'un événement (2 fois, puis 8 threads au même instant), transaction tout ou rien, migration sur des données existantes, sécurité (injection, suppression en cascade). Les 3 spikes ont la même classe `Store` et les mêmes tests. Code et notes : `spikes/persistence/`, comparaison : `spikes/persistence/DISTANCE.md`.

- **PostgreSQL 17** (relationnelle, serveur)
- **MongoDB 8.0** (documents, serveur)
- **SQLite** (relationnelle, fichier)

## Critères et poids

Le poids va de 1 (secondaire) à 3 (décisif). Chaque option est notée de 1 à 5.

| Critère | Poids | Pourquoi ce poids |
|---|---|---|
| Intégrité des données liées (relations, transactions) | 3 | comptes, identités OIDC, tokens, workflows et exécutions se référencent ; un compte supprimé ne doit rien laisser derrière lui (SEC-GDPR) |
| Déduplication et écritures en même temps | 3 | c'est le cœur des hooks : jamais deux fois le même événement, pendant que l'API et les exécutions écrivent aussi |
| Outillage Python et migrations | 3 | SQLAlchemy et Alembic sont choisis avec FastAPI ; les migrations doivent être rejouables depuis zéro dès la S1 |
| Sécurité | 2 | tokens tiers, accès à la base, injection, suppression des données personnelles |
| Souplesse pour la définition des workflows | 2 | la forme des nœuds et de leurs paramètres varie |
| Exploitation (docker compose, sauvegardes) | 1 | un conteneur de plus est un coût faible ; les sauvegardes servent SYS-BACKUP |

## Mesures

| | PostgreSQL | MongoDB | SQLite |
|---|---|---|---|
| Déduplication | clé primaire + `ON CONFLICT DO NOTHING` | index unique + exception | clé primaire + `INSERT OR IGNORE` |
| Écriture pendant une autre transaction d'écriture | passe tout de suite | passe tout de suite | **attend, puis `database is locked`** |
| Transactions | natives | **replica set obligatoire** | natives |
| Suppression en cascade | d'office | **à la main** | **à activer à chaque connexion** |
| Migrations | Alembic | aucun outil, pas de SQLAlchemy ni d'Alembic | Alembic en « batch mode » |
| Authentification | mot de passe obligatoire | **désactivée par défaut** | aucune (fichier) |
| Paquets pour la base | 2 | 2 | 0 |
| Failles connues (`pip-audit`, 30/11) | 0 | 0 | 0 |
| Tests du spike (30/11) | 10 / 10 | 10 / 10 | 10 / 10 |
| Workflows écrits un par un | 1 019 écritures/s | 491 écritures/s | 43 355 écritures/s |
| Requête dans le JSON (médiane) | 0,47 ms | 2,66 ms | 0,37 ms |
| 8 hooks qui écrivent en même temps | 4 897 écritures/s (× 4,8) | 2 915 écritures/s (× 5,9) | 24 284 écritures/s (**× 0,56**) |
| Mémoire du serveur après charge | 31 Mo | 129 Mo | pas de serveur |
| Image Docker | 298 Mo | 952 Mo | pas d'image |

Mesures du 30/11, les 3 bases sur la même machine, au même moment : 2 000 workflows écrits un par un, 200 requêtes dans le JSON, puis 8 hooks qui écrivent 500 événements chacun en même temps (outil : `spikes/persistence/bench/`). Le fichier SQLite était dans le dossier temporaire du système, qui peut être en mémoire : sur un vrai disque, il écrit bien moins vite. Tests, mesures et audits se relancent depuis `spikes/persistence/` : `./run-spikes.sh --bench --audit`.

## Notes

| Critère | Poids | PostgreSQL | MongoDB | SQLite |
|---|---|---|---|---|
| Intégrité des données liées | 3 | 5 | 2 | 4 |
| Déduplication et écritures en même temps | 3 | 5 | 4 | 2 |
| Outillage Python et migrations | 3 | 5 | 2 | 4 |
| Sécurité | 2 | 5 | 2 | 3 |
| Souplesse pour les workflows | 2 | 4 | 5 | 3 |
| Exploitation | 1 | 4 | 3 | 4 |
| **Total pondéré (sur 70)** | | **67** | **41** | **46** |

Justification des notes :

- **Intégrité :** PostgreSQL applique seul les clés étrangères, la suppression en cascade et les transactions. SQLite aussi, mais ses clés étrangères sont désactivées par défaut : un `PRAGMA` oublié sur une connexion et la cascade est ignorée sans erreur. MongoDB n'a pas de relations : chaque cascade s'écrit à la main (`delete_user` dans le spike), et ses transactions n'existent que sur un replica set.
- **Déduplication et écritures en même temps :** les 3 gardent un seul exemplaire d'un événement inséré par 8 threads au même instant (test 5). La différence est la concurrence : SQLite n'accepte qu'un écrivain à la fois pour tout le fichier, et un hook qui écrit pendant une transaction ouverte attend puis échoue (`test_single_writer_blocks_other_writers`). PostgreSQL et MongoDB laissent passer l'écriture tout de suite (`test_open_write_transaction_does_not_block_other_writers`). MongoDB signale le doublon par une exception, PostgreSQL le dit dans la réponse de la requête (`RETURNING`). Les mesures vont dans le même sens : avec 8 hooks au lieu d'un, PostgreSQL écrit 4,8 fois plus vite au total et MongoDB 5,9 fois, alors que SQLite ralentit (× 0,56). SQLite reste le plus rapide en valeur absolue ici, mais la performance n'est pas notre problème : la charge d'AREA est des milliers de fois plus faible que ce que les 3 tiennent. Ce qui compte, c'est qu'un run long ne bloque jamais les hooks.
- **Outillage et migrations :** PostgreSQL est la base la mieux prise en charge par SQLAlchemy et Alembic. SQLite l'est aussi, mais son `ALTER TABLE` limité oblige Alembic à recréer les tables. MongoDB n'est pris en charge ni par SQLAlchemy ni par Alembic : il faudrait un autre outil et des scripts de migration écrits à la main.
- **Sécurité :** PostgreSQL impose un mot de passe dès l'image officielle, gère des rôles et des droits, et les requêtes paramétrées empêchent l'injection. MongoDB démarre sans authentification, l'activer avec un replica set demande un fichier de clé, et un opérateur `{"$ne": ""}` glissé à la place d'un email ressort n'importe quel compte si le code ne filtre pas les types (test 8a). SQLite n'a ni compte ni mot de passe : la protection se limite aux droits sur le fichier.
- **Souplesse :** MongoDB stocke la définition d'un workflow telle quelle. PostgreSQL fait presque aussi bien avec `JSONB` (validé, interrogeable, indexable) tout en gardant les relations pour le reste. SQLite stocke le JSON en texte et sa validité est à vérifier soi-même.
- **Exploitation :** SQLite n'a pas de serveur, mais le serveur et un futur worker dans des conteneurs séparés devraient partager un fichier, ce que SQLite déconseille. PostgreSQL est un conteneur de plus, léger (31 Mo de mémoire après la mesure, image de 298 Mo), sauvegardé avec `pg_dump`. MongoDB demande en plus d'initialiser le replica set, et pèse plus lourd (129 Mo de mémoire, image de 952 Mo).

## Décision

**PostgreSQL 17**, avec **SQLAlchemy** pour l'accès aux données, **Alembic** pour les migrations et **psycopg 3** comme pilote.

- La définition des workflows et les sorties des nœuds sont stockées en `JSONB` ; tout le reste (comptes, identités, abonnements, tokens, workflows, exécutions) est en tables reliées par des clés étrangères.
- Les événements vus par les hooks sont dans une table dont la clé primaire est `(action_id, event_id)` : c'est la base qui garantit qu'une occurrence n'est traitée qu'une fois.

## Compromis assumés

- **Un serveur de plus** à faire tourner, à surveiller (SYS-HEALTH) et à sauvegarder (SYS-BACKUP). Acceptable : docker compose le lance avec le reste, et il ne prend que 31 Mo de mémoire.
- **Plus lent que SQLite en écritures une par une** (1 019 contre 43 355 par seconde ici) : sans importance pour la charge d'AREA. Ce qui compte, c'est qu'une transaction longue ne bloque pas les hooks, ce que SQLite ne garantit pas.
- **Moins naturel que MongoDB** pour la définition des workflows. Compensé par `JSONB`, et la validation des workflows reste faite par le serveur à la sauvegarde.
- **Les tests du serveur demandent un PostgreSQL** (conteneur dans la CI), et non un simple fichier SQLite : c'est plus lent à démarrer, mais on teste la vraie base, avec son vrai comportement en concurrence.

## Sécurité

- Mot de passe et adresse de la base lus uniquement dans l'environnement, jamais dans le code ni le dépôt (SYS-SECRETS).
- Un rôle dédié à l'application, propriétaire de sa seule base, et non le super-utilisateur.
- Requêtes toujours paramétrées (SQLAlchemy) : pas d'injection SQL.
- Tokens tiers chiffrés **par le serveur** avant d'arriver dans la base (SEC-CRYPTO) : la clé n'est jamais dans la base, donc un dump ou une sauvegarde ne contient que des tokens illisibles.
- Suppression d'un compte en cascade par les clés étrangères (SEC-GDPR).
- Pilote audité : 0 faille connue au 30/11 avec `pip-audit`, puis scanné à chaque PR (SEC-DEPS).

## Ce qui ferait changer d'avis

- Si les données devenaient surtout des documents indépendants, sans relations ni transactions : MongoDB.
- Si le serveur restait un seul processus sans hooks en parallèle (pas le cas d'AREA) : SQLite suffirait.

## Question d'architecture (Yohan)

**Polling ou webhooks pour les hooks, et comment ne jamais traiter deux fois la même occurrence ?**

- **Pourquoi elle compte :** les hooks doivent tourner sans client ouvert, et un événement traité deux fois déclenche deux fois les réactions (deux mails, deux messages).
- **Options :** le **polling** (le serveur demande régulièrement « du nouveau ? » : simple, marche partout, mais en retard et coûteux en appels) ; les **webhooks** (le service prévient le serveur : immédiat, mais demande une adresse publique et une vérification de signature) ; un **mélange** par service.
- **Ce que le spike montre déjà :** quelle que soit la façon de détecter, la déduplication peut reposer sur la base. Chaque occurrence reçoit un identifiant stable (`action_id`, `event_id`) ; l'insérer dans `seen_events` dit si elle est nouvelle, même avec 8 hooks au même instant ou après un redémarrage (test 5).
- **Comment trancher :** pour chacun de mes services (Timer, Gmail, GitHub), vérifier s'il propose des webhooks utilisables en local et en démo, et ce qu'est un identifiant stable d'occurrence (ex. l'heure prévue pour le Timer, l'id du message pour Gmail, l'id de l'issue pour GitHub). Décision documentée dans un ADR à la S2, avec la durée de conservation de `seen_events`.

## Preuves

- Spikes : `spikes/persistence/postgresql/`, `spikes/persistence/mongodb/`, `spikes/persistence/sqlite/`, chacun avec son `SPIKE.md` et ses 10 tests.
- Comparaison : `spikes/persistence/DISTANCE.md`.
- Tests, mesures et audits relançables depuis `spikes/persistence/` : `./run-spikes.sh`, `./run-spikes.sh --bench`, `./run-spikes.sh --audit`.

---

**Relu par :** ⏳ Julien
