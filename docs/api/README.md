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
| 400 | lien de confirmation faux ou expiré | `"invalid_confirmation_link"` |
| 400 | workflow refusé à l'enregistrement (voir plus bas) | la liste des erreurs |
| 400 | connexion d'un service : `state` faux, expiré ou déjà utilisé | `"invalid_oauth_state"` |
| 400 | connexion d'un service : `return_to` hors des adresses autorisées | `"invalid_return_to"` |
| 400 | connexion d'un service refusée par l'utilisateur | `"oauth_denied"` |
| 401 | pas connecté, ou token d'accès faux ou expiré | `"not_authenticated"` |
| 401 | mauvais email ou mot de passe | `"invalid_credentials"` |
| 401 | refresh token faux ou expiré | `"invalid_refresh_token"` |
| 403 | email pas encore confirmé | `"email_not_confirmed"` |
| 404 | le workflow n'existe pas, ou il appartient à un autre utilisateur | `"workflow_not_found"` |
| 404 | service inconnu | `"service_not_found"` |
| 404 | désabonnement d'un service pas connecté | `"subscription_not_found"` |
| 409 | email déjà inscrit | `"email_already_registered"` |
| 429 | trop de tentatives (en-tête `Retry-After` en secondes) | `"too_many_attempts"` |
| 502 | le service a refusé l'échange du code | `"oauth_exchange_failed"` |
| 503 | service pas configuré sur le serveur (identifiants OAuth absents) | `"service_not_configured"` |
| 422 | le corps de la requête est mal formé (champ manquant, mauvais type…) | la liste des champs en erreur |

`detail` est un code et non une phrase : c'est au client de l'afficher dans la langue de l'utilisateur.

## Workflow refusé à l'enregistrement

`POST /workflows` et `PUT /workflows/{workflow_id}` vérifient le workflow avant de l'enregistrer : d'abord sa forme (les règles de `docs/architecture/workflow-model.md`), puis chaque nœud par rapport au catalogue de `GET /about.json`, puis les valeurs citées entre `{{ }}`. Chaque étape n'a lieu que si la précédente n'a trouvé aucune erreur.

Un workflow refusé reçoit un 400 avec la liste de toutes ses erreurs :

```json
{
  "detail": [
    {"node": 0, "code": "invalid_parameter", "value": "time: must be of type time"},
    {"node": 3, "code": "unknown_reaction", "value": "discord.send_mesage"}
  ]
}
```

- `node` : la position du nœud dans `nodes` (0 = le déclencheur), `null` quand l'erreur concerne tout le workflow ;
- `code` : ce qui ne va pas, à traduire par le client (tableau ci-dessous) ;
- `value` : le morceau fautif, à afficher tel quel ; `null` quand il n'y a rien à montrer. Il reprend ce que l'utilisateur a envoyé : il s'affiche comme du texte, jamais comme du HTML.

| `code` | Exemple de `value` | Quand |
|---|---|---|
| `missing_trigger` | | le premier nœud n'est pas un déclencheur |
| `extra_trigger` | | un déclencheur ailleurs qu'en première position |
| `extra_condition` | | une deuxième condition |
| `unexpected_branch` | | une branche sur un nœud placé avant la condition, ou dans un workflow sans condition |
| `missing_branch` | | pas de branche sur un nœud placé après la condition |
| `missing_reaction` | | aucune réaction dans tout le workflow |
| `unknown_action` | `timer.daily_att` | le déclencheur n'est pas dans `GET /about.json` |
| `unknown_reaction` | `discord.send_mesage` | la réaction n'est pas dans `GET /about.json` |
| `invalid_parameter` | `time: required` | un paramètre manque, est en trop ou n'a pas le bon type ; `value` est le message du connecteur, en anglais |
| `invalid_condition` | | opérateur inconnu, ou `compare_to` qui n'est pas une liste de textes |
| `unknown_value` | `{{ trigger.wekday }}` | aucun nœud qui s'exécute avant celui-ci ne publie cette valeur |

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

## Se connecter

1. `POST /auth/register` avec `{"email", "password"}` (8 caractères minimum) : un mail de confirmation est envoyé.
2. Le lien du mail appelle `GET /auth/confirm?token=…`. `POST /auth/resend-confirmation` renvoie un lien.
3. `POST /auth/login` répond `{"access_token", "refresh_token", "token_type"}`.
4. Chaque route protégée attend l'en-tête `Authorization: Bearer <access_token>`.
5. Le token d'accès dure 15 min. `POST /auth/refresh` avec `{"refresh_token"}` en donne un nouveau.

## Connecter un service (Google, Discord)

1. Dans `GET /about.json`, le champ `oauth` de chaque service donne le compte à connecter (`gmail` → `"google"`, `discord` → `"discord"`, `timer` → `null`).
2. `GET /oauth/{compte}/authorize?return_to=<adresse du client>` (connecté) répond `{"url"}` : ouvrir cette adresse dans le navigateur. `return_to` doit avoir une origine (schéma, hôte, port) exactement listée dans `OAUTH_RETURN_ORIGINS` : par défaut `http://localhost:8081`, `http://localhost:5173` et `area://oauth`.
3. L'utilisateur accepte chez le service, qui renvoie vers `GET /oauth/{compte}/callback`. Le serveur garde les tokens puis redirige vers `return_to`, toujours avec `service`, et avec `error` seulement en cas d'échec. Le client recharge ensuite `GET /oauth/subscriptions` pour connaître l'état réel :

| Résultat | Redirection |
|---|---|
| connecté | `return_to?service=google` |
| refusé par l'utilisateur | `return_to?service=google&error=oauth_denied` |
| code refusé par le service | `return_to?service=google&error=oauth_exchange_failed` |

Sans `return_to`, le callback répond en JSON (`{"service", "status": "connected"}` ou une erreur), utile depuis `/docs`.

4. `GET /oauth/subscriptions` liste les comptes connectés. `DELETE /oauth/{compte}` en déconnecte un.
