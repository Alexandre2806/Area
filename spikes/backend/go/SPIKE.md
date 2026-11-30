# Spike · Go (bibliothèque standard)

## Cadre

- **Pas de comparaison au chrono :** le temps aurait surtout mesuré ma connaissance préalable de chaque langage. La comparaison se fait sur des critères mesurables (voir `spikes/DISTANCE.md`).

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. `GET /ping` → `{"status":"ok"}` | oui |
| 2. Port lu dans `PORT` (8080 par défaut) | oui |
| 3. Test automatique de `/ping` | oui |
| 4. OpenAPI servie + Swagger | oui, écrite à la main |
| 5. `POST /workflows` refuse un corps invalide (400) | oui |
| 6. `Dockerfile` | oui |
| 7. `POST /summarize` appelle un modèle (Ollama), avec une version déterministe pour les tests | oui |

## Lancer

```bash
go test ./...                  # 7 tests
PORT=8080 go run .             # puis http://localhost:8080/ping et /docs

# avec un vrai modèle (Ollama lancé, modèle téléchargé : ollama pull llama3.2)
LLM_PROVIDER=ollama PORT=8080 go run .

# audit (bibliothèque standard et dépendances)
go install golang.org/x/vuln/cmd/govulncheck@latest
govulncheck ./...
```

## Constats

- **Généré automatiquement :** rien. La description OpenAPI (`openapi.json`) est écrite à la main et peut diverger du code ; la page Swagger charge l'interface depuis un CDN. Des outils existent (swaggo, ogen) mais demandent des annotations ou une génération en plus.
- **Écrit à la main :** toute la validation du workflow, champ par champ, et le format d'erreur 400.
- **Appel au modèle :** le client Go officiel d'Ollama existe (`github.com/ollama/ollama/api`), mais il fait partie du module du serveur Ollama : l'importer tire tout ce module et demande Go 1.26.10 au minimum. Le spike appelle donc l'API REST d'Ollama avec `net/http` : 69 lignes (`llm.go`), contre 21 en Python et 26 en TypeScript avec leur SDK. Le test « modèle en panne → 502 » passe un faux fournisseur à `newMux`.
- **Code :** 171 lignes pour le serveur (2 fichiers), 147 pour la description OpenAPI, 72 pour les tests (hors lignes vides et commentaires).
- **Dépendances :** aucune, uniquement la bibliothèque standard. Binaire unique, image Docker minimale (distroless).
- **Sécurité :** surface de dépendances minimale ; en contrepartie, chaque règle de validation oubliée à la main est une faille possible.

## Audit des dépendances

Outil : `govulncheck`. Aucune dépendance tierce : l'audit ne porte que sur la bibliothèque standard de la version de Go installée. Il se lance avec `.\run-spikes.ps1 -Spike go -Audit`.

## Performances mesurées

Même machine pour les 3 spikes, 50 connexions en parallèle, 8 s par mesure (outil : `spikes/backend/bench/`, relançable avec `.\run-spikes.ps1 -Bench`).

| Mesure | Résultat |
|---|---|
| Démarrage | 8 ms |
| Mémoire au repos | 8 Mo |
| Mémoire après charge | 14 Mo |
| `GET /ping` | 36 271 req/s |
| `POST /workflows` | 36 266 req/s |
| Temps de réponse médian (POST) | 1,1 ms |

## Ce qui a demandé le plus de travail

- La validation, écrite règle par règle : chaque règle oubliée laisse passer un workflow invalide.
- La description OpenAPI, écrite à la main (147 lignes) et à garder synchronisée avec le code.
- L'appel au modèle, fait à la main avec `net/http` (69 lignes) faute de client léger.

## Ce qu'il faudrait pour aller plus loin

- Générer l'OpenAPI depuis le code (ogen, swaggo) ou ajouter un test qui la compare aux routes.
- Utiliser une bibliothèque de validation (go-playground/validator).
- Passer au client officiel d'Ollama avec Go 1.26.10 ou plus.
- Brancher une base (pgx, sqlc) et enregistrer vraiment les workflows.
