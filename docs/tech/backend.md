# Choix de la techno back-end

**Statut :** proposé · **Date :** 28/11 · **Auteur :** Thomas

## Besoin

Le serveur d'application porte l'API REST utilisée par le web et le mobile, le moteur de workflow, les hooks qui tournent sans client ouvert, les connecteurs des services et le nœud IA. Le sujet impose :

- une description **OpenAPI servie** par le serveur, et un test qui échoue si le code et la description divergent ;
- une **validation à la sauvegarde** des workflows (structure et key paths) ;
- un lancement par **docker compose**, le port lu dans l'environnement ;
- pour nos features : un nœud IA avec un vrai modèle et une version déterministe (AI-NODE), des prompts versionnés (AI-PROMPT).

La charge, elle, est faible : quelques utilisateurs et des hooks qui interrogent les services toutes les quelques minutes.

## Options étudiées

Trois technos, chacune essayée dans un spike qui fait les mêmes 7 étapes (`/ping`, port en variable d'environnement, test, OpenAPI + Swagger, validation d'un workflow, Dockerfile, appel à un modèle d'IA avec une version déterministe), puis un audit des dépendances. Code et notes : `spikes/backend/`, comparaison : `spikes/DISTANCE.md`.

- **Python + FastAPI**
- **TypeScript + NestJS**
- **Go**, bibliothèque standard

## Critères et poids

Le poids va de 1 (secondaire) à 3 (décisif). Chaque option est notée de 1 à 5.

| Critère | Poids | Pourquoi ce poids |
|---|---|---|
| Rapidité de développement | 3 | 5 semaines de travail pour tout le socle et 10 features |
| Facilité (ce que la techno fait pour nous) | 3 | OpenAPI et validation sont exigées : les avoir automatiquement évite du code à maintenir |
| Écosystème IA | 3 | AI-NODE et AI-PROMPT sont au cœur de nos features |
| Sécurité | 2 | tokens tiers, comptes, dépendances à surveiller (SEC-DEPS) |
| Expérience de l'équipe | 2 | le serveur est codé à deux, sans temps pour apprendre un langage |
| Performance | 1 | la charge prévue est très faible devant ce que les 3 options tiennent |

## Mesures

| | FastAPI | NestJS | Go |
|---|---|---|---|
| OpenAPI | générée depuis le code | générée, avec un décorateur par champ | écrite à la main |
| Validation | par les modèles | par décorateurs | à la main |
| Appel au modèle (Ollama) | SDK officiel, 21 lignes | SDK officiel, 26 lignes | `net/http`, 69 lignes |
| Lignes de code, hors commentaires (serveur + tests) | 63 + 40 | 111 + 57 | 171 + 72, plus 147 d'OpenAPI |
| Paquets installés | 19 | 427 | 0 |
| Failles connues, dernières versions | 0 | 0 en production, 18 modérées en développement | aucune dépendance tierce |
| `POST /workflows` | 1 518 req/s | 4 390 req/s | 36 266 req/s |
| Mémoire après charge | 67 Mo | 209 Mo | 14 Mo |
| Démarrage | 510 ms | 334 ms | 8 ms |

Performances mesurées sur la même machine, 50 connexions en parallèle, 8 s par mesure (outil : `spikes/backend/bench/`). Audits du 28/11 : `pip-audit`, `npm audit`, `govulncheck`.

## Notes

| Critère | Poids | FastAPI | NestJS | Go |
|---|---|---|---|---|
| Rapidité de développement | 3 | 5 | 3 | 2 |
| Facilité | 3 | 5 | 4 | 2 |
| Écosystème IA | 3 | 5 | 3 | 2 |
| Sécurité | 2 | 4 | 3 | 4 |
| Expérience de l'équipe | 2 | 5 | 3 | 1 |
| Performance | 1 | 2 | 3 | 5 |
| **Total pondéré (sur 70)** | | **65** | **45** | **33** |

Justification des notes :

- **Rapidité et facilité :** FastAPI fait le même serveur en 63 lignes et 2 fichiers, avec OpenAPI et validation générées depuis les modèles. NestJS les génère aussi, mais demande un décorateur par champ et une structure en modules. En Go, la validation et l'OpenAPI s'écrivent et se maintiennent à la main, avec le risque qu'elles divergent du code.
- **Écosystème IA :** mesuré à l'étape 7. Python et TypeScript appellent le modèle avec le SDK officiel d'Ollama en 21 et 26 lignes. En Go, le client officiel fait partie du module du serveur Ollama et demande Go 1.26.10 au minimum : le spike passe par `net/http`, en 69 lignes. Au-delà de l'appel au modèle, Python a les outils dont nos features ont besoin pour mesurer : métriques d'évaluation et comparaison de prompts (AI-PROMPT, et AI-EVAL en réserve).
- **Sécurité :** Go n'a aucune dépendance, mais chaque règle de validation oubliée est une faille. FastAPI valide automatiquement, avec 19 paquets et 0 faille connue en dernières versions. NestJS valide aussi, mais installe 427 paquets : 0 faille en production, 18 modérées dans les outils de test, et NestJS 12 ne s'installe pas sans passer le projet en ESM. Les versions du départ des spikes (vieilles de quelques mois) avaient 8 failles en Python et 11 en NestJS : le scan à chaque PR est indispensable.
- **Expérience :** Thomas et Yohan, qui codent le serveur, connaissent Python ; TypeScript est connu en partie ; Go est nouveau pour l'équipe. Confirmé par Yohan le 28/11.
- **Performance :** Go est environ 24 fois plus rapide que FastAPI ici, mais FastAPI tient déjà environ 1 500 requêtes par seconde, des milliers de fois la charge prévue.

## Décision

**Python + FastAPI**, avec SQLAlchemy et Alembic pour la base (voir `docs/tech/persistence.md`).

## Compromis assumés

- **Performance :** FastAPI est le plus lent des trois. C'est acceptable vu la charge d'AREA ; si besoin, on lance plusieurs processus uvicorn ou on sort un traitement lourd dans un worker.
- **Typage :** Python vérifie les types moins strictement que TypeScript ou Go. On compense avec les modèles Pydantic aux frontières de l'API, des annotations de type partout et les tests.
- **Image Docker** plus lourde qu'avec Go (image Python slim contre un binaire unique).

## Sécurité

- Validation de toutes les entrées par les modèles Pydantic : un corps invalide est refusé avant d'atteindre le code.
- Peu de dépendances directes (19 paquets installés), 0 faille connue au 28/11 avec `pip-audit`, scannées ensuite à chaque PR (SEC-DEPS).
- Secrets et clés lus uniquement dans l'environnement, jamais dans le code (SYS-SECRETS).

## Ce qui ferait changer d'avis

- Une charge bien plus forte que prévue, ou un besoin de temps réel : Go redeviendrait intéressant.
- Une équipe bien plus à l'aise en TypeScript : NestJS.

## Preuves

- Spikes : `spikes/backend/fastapi/`, `spikes/backend/nestjs/`, `spikes/backend/go/`, chacun avec son `SPIKE.md`.
- Comparaison : `spikes/DISTANCE.md`.
- Mesures relançables depuis `spikes/backend/` : `./run-spikes.sh --bench` pour les performances, `./run-spikes.sh --audit` pour les failles.
