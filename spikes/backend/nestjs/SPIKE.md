# Spike · TypeScript + NestJS

## Cadre

- **Pas de comparaison au chrono :** le temps aurait surtout mesuré ma connaissance préalable de chaque langage. La comparaison se fait sur des critères mesurables (voir `spikes/DISTANCE.md`).

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. `GET /ping` → `{"status":"ok"}` | oui |
| 2. Port lu dans `PORT` (8080 par défaut) | oui |
| 3. Test automatique de `/ping` | oui |
| 4. OpenAPI servie + Swagger | oui |
| 5. `POST /workflows` refuse un corps invalide (400) | oui |
| 6. `Dockerfile` | oui |
| 7. `POST /summarize` appelle un modèle (Ollama), avec une version déterministe pour les tests | oui |

## Lancer

```bash
npm install
npm test                       # 7 tests
npm run build
PORT=8080 npm start            # puis http://localhost:8080/ping et /docs

# avec un vrai modèle (Ollama lancé, modèle téléchargé : ollama pull llama3.2)
LLM_PROVIDER=ollama PORT=8080 npm start

# audit des dépendances
npm audit                      # tout
npm audit --omit=dev           # seulement ce qui part en production
```

## Constats

- **Généré automatiquement :** la description OpenAPI et Swagger via `@nestjs/swagger`, mais seulement pour ce qui est annoté : chaque champ doit porter un décorateur `@ApiProperty()`, en plus des décorateurs de validation.
- **Écrit à la main :** la structure module / contrôleur / DTO, la configuration de TypeScript et de Jest, le format d'erreur 400.
- **Appel au modèle :** client officiel `ollama` (un paquet npm). L'adaptateur fait 26 lignes (`llm.ts`), injecté par Nest via un jeton : le test « modèle en panne → 502 » le remplace avec `overrideProvider`.
- **Version de NestJS :** la 12 (août 2026) n'est plus livrée qu'en modules ESM ; Jest et ts-jest ne la chargent plus sans passer tout le projet en ESM. Le spike reste donc sur la dernière 11 (11.2.12). TypeScript 7 n'est pas encore pris en charge par ts-jest : le spike utilise TypeScript 6.
- **Code :** 111 lignes pour le serveur (7 fichiers), 57 pour les tests (hors lignes vides et commentaires).
- **Dépendances :** 9 directes et 8 de développement, 427 paquets installés (environ 160 Mo de `node_modules`).
- **Sécurité :** validation par `class-validator` avec `whitelist` (les champs inconnus sont retirés) ; beaucoup de dépendances transitives à surveiller.

## Audit des dépendances

Outil : `npm audit`, le 28/11, avec les dernières versions compatibles.

| Périmètre | Failles connues |
|---|---|
| Production (`--omit=dev`) | **0** |
| Développement | 18 modérées, toutes dans `glob` et `minimatch` tirés par Jest ; la correction proposée demande un changement de version majeure |

Avec les versions du départ du spike (NestJS 10), `npm audit` trouvait 11 failles, dont 6 hautes, notamment dans `multer` (tiré par `@nestjs/platform-express`).

## Performances mesurées

Même machine pour les 3 spikes, 50 connexions en parallèle, 8 s par mesure (outil : `spikes/backend/bench/`, relançable avec `.\run-spikes.ps1 -Bench`).

| Mesure | Résultat |
|---|---|
| Démarrage | 334 ms |
| Mémoire au repos | 91 Mo |
| Mémoire après charge | 209 Mo |
| `GET /ping` | 7 968 req/s |
| `POST /workflows` | 4 390 req/s |
| Temps de réponse médian (POST) | 10,2 ms |

## Ce qui a demandé le plus de travail

- Deux décorateurs par champ : un pour Swagger (`@ApiProperty`), un ou plusieurs pour la validation.
- La configuration : TypeScript, Jest, ts-jest, et le choix du nom d'erreur selon le DTO validé.
- La montée de version : NestJS 12 n'est plus livré qu'en ESM, et ts-jest ne prend pas encore TypeScript 7.

## Ce qu'il faudrait pour aller plus loin

- Passer le projet en ESM (Jest en mode ESM ou Vitest) pour suivre NestJS 12.
- Brancher une base (TypeORM ou Prisma) et enregistrer vraiment les workflows.
- Valider les key paths `{{ … }}` dès la sauvegarde.
- Appeler un vrai modèle avec Ollama lancé.
- Remplacer les outils de test qui tirent des dépendances vulnérables.
