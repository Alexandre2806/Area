# Outil de mesure de charge

Envoie des requêtes en continu à un serveur pendant une durée fixe, avec plusieurs connexions en parallèle, puis affiche le débit (requêtes par seconde), le temps de réponse médian (p50), le temps de réponse des 1 % les plus lents (p99) et le nombre d'erreurs.

Il sert à comparer les 3 spikes back-end dans les mêmes conditions.

## Le plus simple

Depuis `spikes/backend`, le script lance chaque serveur puis le mesure :

```powershell
.\run-spikes.ps1 -Bench              # les 3 spikes, 8 s par mesure
.\run-spikes.ps1 -Bench -Seconds 15  # mesures plus longues
```

## À la main

```bash
go build -o bench .
./bench -url http://127.0.0.1:8080/ping -c 50 -d 8s
./bench -url http://127.0.0.1:8080/workflows -method POST \
  -body '{"name":"demo","trigger":{"service":"timer","action":"every_day"},"reactions":[{"service":"discord","action":"send_message"}]}'
```

| Option | Rôle | Par défaut |
|---|---|---|
| `-url` | adresse à mesurer | obligatoire |
| `-method` | `GET` ou `POST` | `GET` |
| `-body` | corps JSON pour un `POST` | vide |
| `-c` | connexions en parallèle | 50 |
| `-d` | durée de la mesure | 8s |

## À savoir

- L'outil et le serveur tournent sur la même machine : les chiffres dépendent du processeur, et ne valent que pour comparer les spikes entre eux.
- FastAPI tourne avec un seul processus (uvicorn par défaut) et NestJS sur un seul thread ; Go utilise tous les cœurs. C'est le comportement par défaut de chaque techno, sans réglage.
