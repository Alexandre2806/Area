# Contrat de l'API

`openapi.json` décrit toutes les routes du serveur : chemins, corps des requêtes, réponses et erreurs. Le web et le mobile génèrent leur client API depuis ce fichier, et peuvent coder contre le mock sans attendre que le serveur soit fini.

## Lancer le mock

Il faut Node.js. Depuis la racine du dépôt :

```bash
npx @stoplight/prism-cli mock docs/api/openapi.json
```

Le mock écoute sur http://localhost:4010 et répond comme le vrai serveur, avec des valeurs d'exemple. Par exemple :

```bash
curl http://localhost:4010/workflows
```

Pour recevoir des valeurs différentes à chaque appel, ajouter `--dynamic`.

Le mock ne garde rien : un workflow créé avec `POST /workflows` n'apparaît pas ensuite dans `GET /workflows`. Pour ça, il faut le vrai serveur (voir `server/README.md`).

## Erreurs

Les erreurs ont toujours la forme `{"detail": ...}`.

| Code | Quand | `detail` |
|---|---|---|
| 401 | pas connecté | `"not_authenticated"` |
| 404 | le workflow n'existe pas, ou il appartient à un autre utilisateur | `"workflow_not_found"` |
| 422 | le corps de la requête est mal formé (champ manquant, mauvais type…) | la liste des champs en erreur |

`detail` est un code et non une phrase : c'est au client de l'afficher dans la langue de l'utilisateur.

## Mettre à jour le contrat

Le fichier est généré à partir du code du serveur. Après avoir changé une route, depuis `server/` :

```bash
.venv/bin/python -m app.export_openapi
```

Un test vérifie que `openapi.json` correspond au code : s'il échoue, il suffit de relancer cette commande.

## Lancer un workflow et voir son historique

- `POST /workflows/{workflow_id}/run` lance le workflow tout de suite et répond avec l'exécution terminée. Sans corps, le déclencheur reçoit la date, l'heure et le jour actuels (`date`, `time`, `weekday`). On peut aussi choisir ses valeurs : `{"trigger_values": {"weekday": "sunday"}}`.
- `GET /workflows/{workflow_id}/runs` donne l'historique, de la plus récente à la plus ancienne.

Une exécution a le statut `"succeeded"` ou `"failed"`. En cas d'échec, `error` explique quel nœud a échoué et pourquoi, par exemple `"unknown reaction: discord.send_message"`.

## Pas encore dans le contrat

- la connexion et l'inscription, qui seront ajoutées quand elles seront codées.
