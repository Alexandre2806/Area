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
| 400 | connexion d'un service : `state` faux, expiré ou déjà utilisé | `"invalid_oauth_state"` |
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

1. `GET /oauth/{service}/authorize` (connecté) répond `{"url"}` : ouvrir cette adresse dans le navigateur.
2. L'utilisateur accepte chez le service, qui renvoie vers `GET /oauth/{service}/callback`. Le serveur garde les tokens et répond `{"service", "status": "connected"}`.
3. `GET /oauth/subscriptions` liste les services connectés. `DELETE /oauth/{service}` en déconnecte un.
