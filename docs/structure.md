# Structure du dépôt

Ce document décrit à quoi sert chaque dossier du dépôt, et qui en est responsable. Avant de créer un nouveau dossier, vérifie qu'il n'existe pas déjà ici ; si tu en ajoutes un, mets ce fichier à jour dans la même PR.

## Vue d'ensemble

```
.
├── server/          serveur d'application (API, moteur de workflow, hooks, connecteurs)
├── web/             client web (dont le builder de workflows)
├── mobile/          client mobile Android
├── spikes/          essais de technos en temps limité, avant les choix de stack
├── docs/            toute la documentation du projet
├── planning/        découpage des tâches et tableau Kanban
├── decision/        matrice de décision de l'équipe
└── .github/         CI/CD (GitHub Actions)
```

`docker-compose.yml`, `.env.example`, `README.md`, `HOWTOCONTRIBUTE.md` et `CONTRIBUTING.md` sont à la racine.

## `server/` · Thomas et Yohan

```
server/
├── app/
│   ├── api/          routes HTTP, un fichier par domaine (workflows, auth, services, about.json)
│   ├── engine/       moteur de workflow : validation à la sauvegarde, exécuteur, key paths
│   ├── ai/           nœud IA et interface LLMProvider (vrai modèle + version déterministe)
│   ├── auth/         inscription, confirmation, connexion, OIDC
│   ├── oauth/        flux OAuth2 commun, stockage et chiffrement des tokens
│   ├── hooks/        planificateur et déduplication des événements
│   ├── connectors/   un sous-dossier par service (timer, gmail, github, discord, notion, weather)
│   └── db/           modèles de la base, un fichier par domaine
├── migrations/       migrations de la base, rejouables depuis zéro
├── prompts/          prompts versionnés, un fichier par version
└── tests/            tests unitaires et fonctionnels du serveur
```

| Dossier | Responsable |
|---|---|
| `engine/`, `ai/`, `prompts/` | Thomas |
| `auth/`, `oauth/`, `hooks/`, `migrations/` | Yohan |
| `connectors/` | Yohan (Timer, Google, GitHub), Alex (Discord), Thomas (Notion), Julien (Météo) |
| `api/`, `db/`, `tests/` | partagés : un fichier par domaine, pour ne pas modifier le même fichier à deux |

Règles pour éviter les conflits :
- Un nouveau service se crée en suivant `HOWTOCONTRIBUTE.md`, sans toucher à `engine/`.
- Les migrations se créent une par une : on prévient l'autre avant d'en générer une.

L'organisation interne suppose FastAPI ; elle sera revue si le choix du back-end change.

## `web/` · Julien

```
web/
├── src/
│   ├── pages/        une page par écran du parcours (inscription, services, workflows, historique, admin)
│   ├── components/   composants réutilisables
│   ├── builder/      le builder de workflows (nœuds, condition, insertion des key paths)
│   ├── api/          client API généré depuis le contrat OpenAPI
│   └── i18n/         traductions FR et EN
└── tests/            tests de bout en bout du parcours
```

Les fichiers de configuration du framework (package.json, etc.) sont créés à l'initialisation du projet web.

## `mobile/` · Alex

L'organisation du code dépend du framework choisi : `lib/` pour Flutter, `app/src/main/` pour Kotlin, `src/` pour React Native. Elle est créée à l'initialisation du projet mobile, puis décrite ici. On y trouvera au minimum l'écran de réglage de l'adresse du serveur, le client API généré depuis le contrat OpenAPI et les traductions FR et EN.

## `spikes/` · les 4

Un dossier par techno essayée, avec sa note `SPIKE.md` (durée, où on en était à la fin, ce qui a pris le plus de temps). `spikes/DISTANCE.md` compare les essais.

```
spikes/
├── backend/       fastapi, nestjs, go                (Thomas)
├── persistence/   postgresql, mongodb, sqlite       (Yohan)
├── web/           react, vue, svelte                (Julien)
└── mobile/        flutter, kotlin, react-native     (Alex)
```

Le code des spikes reste dans le dépôt : c'est une preuve pour les docs de choix.

## `docs/`

```
docs/
├── api/            contrat OpenAPI du serveur (généré depuis le code) et mock
├── tech/           docs de choix de stack (backend.md, persistence.md, frontend.md)
├── adr/            Architecture Decision Records, numérotés (0001-nom.md…)
├── architecture/   questions d'archi, doc d'architecture, modèle du moteur
├── planning/       méthode, features, vérification, documentation, journal des changements, contributions
├── security/       fiches de preuve des features SEC
└── a11y/           rapports d'audit d'accessibilité web et mobile
```

| Dossier | Responsable |
|---|---|
| `api/` | Thomas |
| `tech/` | l'auteur de chaque choix (Thomas, Yohan, Julien, Alex) |
| `adr/` | Julien, avec l'auteur de chaque décision |
| `architecture/`, `planning/` | Thomas, chacun complète sa partie |
| `security/` | Yohan |
| `a11y/` | Julien (web) et Alex (mobile) |

## `planning/` · Thomas

Le découpage des tâches (`project-wbs.md`), le tableau Kanban (`board-project.md`) et les priorités (`moscow-v1.md`).

## `decision/` · les 4

La matrice de décision de l'équipe et sa conclusion, `RECOMMENDATION.md`.

## `.github/` · Alex

```
.github/
└── workflows/   CI (lint, tests, build, scans) et CD (déploiement après merge sur main)
```
