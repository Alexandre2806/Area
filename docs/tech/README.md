# Choix techniques

Pour chaque partie, 3 options ont été essayées dans des spikes qui font les mêmes étapes, puis notées sur des critères pondérés.

| Partie | Choix | Écartés | Raison principale | Score | Auteur | Détail |
|---|---|---|---|---|---|---|
| Serveur | **Python + FastAPI** | NestJS, Go | OpenAPI et validation générées depuis le code | 65 / 70 | Thomas | [backend.md](backend.md) |
| Base | **PostgreSQL 17** | MongoDB, SQLite | Déduplication et écritures parallèles garanties par la base | 67 / 70 | Yohan | [persistence.md](persistence.md) |
| Web | **React 19 + Vite** | Vue, Svelte | Bibliothèques accessibles pour le builder, 0 faille | 57 / 65 | Julien | [frontend.md](frontend.md) |
| Mobile | **Kotlin + Compose** | Flutter, React Native | Natif : accessibilité d'office, APK de 7 Mo | 66 / 75 | Alex | [mobile.md](mobile.md) |

## Outils autour

| Partie | Outils |
|---|---|
| Serveur + base | SQLAlchemy, Alembic, psycopg 3 |
| Web | i18next, openapi-typescript + openapi-fetch, Playwright + axe, React Aria |
| Mobile | openapi-generator, `strings.xml` (FR / EN) |

## Spikes

| Partie | Code | Relancer |
|---|---|---|
| Serveur | `spikes/backend/` | `./run-spikes.sh` |
| Base | `spikes/persistence/` | `./run-spikes.sh` |
| Web | `spikes/web/` | `./run-spikes.sh` |
| Mobile | `spikes/mobile/` | `./run-spikes.sh` |
