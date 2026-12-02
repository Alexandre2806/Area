# Spike · Python + FastAPI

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
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows : .venv\Scripts\pip
.venv/bin/python -m pytest                  # 7 tests
PORT=8080 .venv/bin/python main.py          # puis http://localhost:8080/ping et /docs

# avec un vrai modèle (Ollama lancé, modèle téléchargé : ollama pull llama3.2)
LLM_PROVIDER=ollama PORT=8080 .venv/bin/python main.py

# audit des dépendances
.venv/bin/pip install pip-audit && .venv/bin/pip-audit -r requirements.txt
```

## Constats

- **Généré automatiquement :** la description OpenAPI (`/openapi.json`) et l'interface Swagger (`/docs`), à partir du code et des modèles Pydantic. La validation du corps vient aussi des modèles.
- **Écrit à la main :** le passage des erreurs de validation de 422 (comportement par défaut de FastAPI) à 400 avec un format d'erreur clair.
- **Appel au modèle :** client officiel `ollama` (un paquet pip). L'adaptateur fait 21 lignes (`llm.py`) : une interface, une version déterministe, la version Ollama. Le test « modèle en panne → 502 » remplace le fournisseur en une ligne (`dependency_overrides`).
- **Code :** 63 lignes pour le serveur (2 fichiers), 40 pour les tests (hors lignes vides et commentaires).
- **Dépendances :** 5 dans `requirements.txt`, 19 paquets installés au total.
- **Sécurité :** la validation par modèles refuse les types et champs invalides avant d'entrer dans le code ; l'image Docker part de `python:3.12-slim`.

## Audit des dépendances

Outil : `pip-audit`, le 28/11, sur `requirements.txt`.

| Versions | Failles connues |
|---|---|
| Dernières versions (FastAPI 0.165, uvicorn 0.54, pytest 9.2, httpx 0.29, ollama 0.6.3) | **0** |
| Versions épinglées au départ du spike (FastAPI 0.115, pytest 8.3) | 8 : 7 dans Starlette 0.41 (tirée par FastAPI), 1 dans pytest |

Le deuxième résultat montre pourquoi le scan à chaque PR (SEC-DEPS) est utile : des versions vieilles de quelques mois avaient déjà 8 failles connues, corrigées en montant de version.

## Performances mesurées

Même machine pour les 3 spikes, 50 connexions en parallèle, 8 s par mesure (outil : `spikes/backend/bench/`, relançable avec `./run-spikes.sh --bench`).

| Mesure | Résultat |
|---|---|
| Démarrage | 510 ms |
| Mémoire au repos | 67 Mo |
| Mémoire après charge | 67 Mo |
| `GET /ping` | 1 921 req/s |
| `POST /workflows` | 1 518 req/s |
| Temps de réponse médian (POST) | 32,5 ms |

## Ce qui a demandé le plus de travail

- Passer les erreurs de validation de 422 (comportement par défaut) à 400 avec un format clair : un gestionnaire d'erreur à écrire, le reste est généré.
- Mettre les dépendances à jour : les versions du départ avaient 8 failles connues.

## Ce qu'il faudrait pour aller plus loin

- Brancher la base (SQLAlchemy + Alembic) et enregistrer vraiment les workflows.
- Valider les key paths `{{ … }}` dès la sauvegarde.
- Appeler un vrai modèle avec Ollama lancé, puis ajouter timeout, quota et cache (AI-NODE).
- Un test qui compare l'OpenAPI générée au contrat commité.
- Plusieurs processus uvicorn si la charge l'exige un jour.
