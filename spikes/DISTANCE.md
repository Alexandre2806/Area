# Spikes back-end · comparaison

## Ce qu'on compare

Les 3 spikes (FastAPI, NestJS, Go) font la même chose, en 7 étapes, de la plus simple à ce que le sujet et nos features exigent vraiment du serveur :

1. `GET /ping` répond `{"status":"ok"}`.
2. Le port est lu dans la variable d'environnement `PORT` (8080 par défaut).
3. Un test automatique vérifie `/ping`.
4. La description OpenAPI est servie, avec une interface Swagger.
5. `POST /workflows` refuse un corps invalide avec une erreur 400 claire.
6. Un `Dockerfile` lance le serveur.
7. `POST /summarize` appelle un modèle d'IA (Ollama), avec une version déterministe pour les tests et une erreur 502 claire si le modèle ne répond pas. C'est la base d'AI-NODE.

En plus, les dépendances de chaque spike sont auditées (`pip-audit`, `npm audit`, `govulncheck`).

## Distance parcourue

Les 3 spikes atteignent les 7 étapes. La distance est donc la même ; la différence est dans la **manière** d'y arriver : ce que la techno fait pour nous, et ce qu'il faut écrire à la main.

**Pourquoi pas de comparaison au chrono :** le temps mis pour chaque spike aurait surtout mesuré notre connaissance préalable de chaque langage (Python est connu de l'équipe, Go ne l'est pas), pas la techno elle-même. On compare donc sur des critères mesurables, et l'expérience de l'équipe devient un critère à part, noté ouvertement dans `docs/tech/backend.md`.

## Ce qui est fait pour nous

| | FastAPI | NestJS | Go |
|---|---|---|---|
| OpenAPI | générée depuis le code | générée, avec un décorateur par champ | écrite à la main |
| Validation du corps | par les modèles | par décorateurs | à la main |
| Appel au modèle | SDK officiel `ollama`, 21 lignes | SDK officiel `ollama`, 26 lignes | client officiel inclus dans le module du serveur Ollama (Go ≥ 1.26.10) ; fait avec `net/http`, 69 lignes |
| Lignes de code, hors commentaires (serveur + tests) | 63 + 40, 2 fichiers | 111 + 57, 7 fichiers | 171 + 72, plus 147 d'OpenAPI |
| Paquets installés | 19 | 427 | 0 |
| Failles connues (dernières versions) | 0 | 0 en production, 18 modérées en développement (Jest) | aucune dépendance tierce : seule la bibliothèque standard est vérifiée |
| Montée de version | sans souci | NestJS 12 passé en ESM uniquement : on reste en 11 | sans souci |
| Image Docker | python slim | node slim | distroless, binaire unique |

## Performances

Même machine pour les 3 spikes, 50 connexions en parallèle, 8 s par mesure. Outil : `spikes/backend/bench/` ; pour relancer : `./run-spikes.sh --bench`.

| | FastAPI | NestJS | Go |
|---|---|---|---|
| Démarrage | 510 ms | 334 ms | 8 ms |
| Mémoire au repos | 67 Mo | 91 Mo | 8 Mo |
| Mémoire après charge | 67 Mo | 209 Mo | 14 Mo |
| `GET /ping` | 1 921 req/s | 7 968 req/s | 36 271 req/s |
| `POST /workflows` | 1 518 req/s | 4 390 req/s | 36 266 req/s |
| Temps de réponse médian (POST) | 32,5 ms | 10,2 ms | 1,1 ms |

FastAPI tourne ici avec un seul processus et NestJS sur un seul thread, Go sur tous les cœurs : c'est le comportement par défaut de chaque techno, sans réglage.

## Ce qu'on en retient

- **Go** est de loin le plus performant et le plus léger, mais tout ce que le sujet exige (OpenAPI, validation) est à écrire et à maintenir à la main, et l'appel au modèle aussi : 69 lignes contre 21 et 26.
- **NestJS** génère l'OpenAPI et la validation, et a un SDK officiel pour le modèle, au prix d'une structure plus lourde, de beaucoup de dépendances et d'une montée de version difficile (NestJS 12).
- **FastAPI** est le plus court à écrire, génère OpenAPI et validation depuis le code et appelle le modèle avec le SDK officiel ; c'est le plus lent, mais il tient environ 1 500 requêtes par seconde, des milliers de fois plus que ce qu'AREA demandera (des hooks toutes les quelques minutes, quelques utilisateurs).

Le choix final, avec les critères pondérés, est dans `docs/tech/backend.md`.
