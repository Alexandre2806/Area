# Modèle des workflows

Un workflow est une **liste ordonnée de nœuds**. Le premier nœud est le déclencheur, les suivants s'exécutent dans l'ordre de la liste.

## Un nœud

| Champ | Contenu |
|---|---|
| `kind` | `"trigger"` (déclencheur), `"condition"` ou `"reaction"` |
| `service` | le service utilisé, par exemple `"timer"` ou `"discord"` ; vide pour la condition |
| `name` | l'action ou la réaction du service, par exemple `"daily_at"` ou `"send_message"` ; vide pour la condition |
| `parameters` | les valeurs des paramètres, par exemple `{"time": "09:00"}` |
| `branch` | vide avant la condition ; `"yes"` ou `"no"` pour un nœud placé dans une branche de la condition |

Les services, leurs actions, leurs réactions et leurs paramètres sont listés par `GET /about.json`. Le serveur refuse un nœud dont l'action ou la réaction n'est pas dans cette liste, ou dont les paramètres ne sont pas valides.

## Les règles

- Il y a **exactement un déclencheur**, et c'est le premier nœud.
- Après lui viennent les réactions, sans nombre maximum.
- Il y a **au plus une condition**. Elle a deux branches : `"yes"` quand elle est vraie, `"no"` quand elle est fausse.
- Les nœuds placés avant la condition n'ont pas de branche. Tous les nœuds placés après elle sont dans la branche `"yes"` ou `"no"`.
- Dans une branche, les nœuds s'exécutent dans l'ordre de la liste.

Si une de ces règles n'est pas respectée, le serveur refuse le workflow avec une erreur 400, qui liste chaque erreur avec la position du nœud concerné (les codes sont dans `docs/api/README.md`).

## Passer des données d'un nœud à l'autre

Un paramètre peut contenir des valeurs produites par un nœud précédent, écrites entre `{{ }}` :

- `{{ trigger.weekday }}` : une valeur du déclencheur ;
- `{{ node_2.title }}` : une valeur du nœud en position 2 dans la liste (le déclencheur est en position 0).

Un nœud ne peut citer que des nœuds qui se sont exécutés avant lui : le déclencheur, les nœuds avant la condition, et les nœuds précédents de sa propre branche.

Les valeurs que publie chaque action sont listées dans `outputs` de `GET /about.json`. Par exemple, les déclencheurs du Timer publient `date`, `time` et `weekday`. La condition publie `result` : `"yes"` ou `"no"`, la branche choisie. Les réactions ne publient rien.

Le serveur refuse à l'enregistrement une valeur qu'aucun de ces nœuds ne publie, par exemple `{{ trigger.wekday }}`. À l'exécution, chaque `{{ }}` est remplacé par sa valeur comme du simple texte, sans jamais être exécuté.

Ce qui n'a pas exactement la forme `{{ source.clé }}` n'est pas une valeur : `{{ trigger }}` ou `{{ trigger.weekday }` (accolade oubliée) restent du texte, envoyé tel quel.

## La condition

La condition compare une valeur à une liste :

| Paramètre | Contenu |
|---|---|
| `value` | la valeur à tester, en général une valeur d'un nœud précédent, par exemple `"{{ trigger.weekday }}"` |
| `operator` | `"is_one_of"` (est dans la liste) ou `"is_not_one_of"` (n'est pas dans la liste) |
| `compare_to` | la liste des valeurs, par exemple `["saturday", "sunday"]` |

Le serveur refuse une condition avec un autre opérateur, ou dont `compare_to` n'est pas une liste de textes.

## Exemple

« Chaque jour à 9 h, si on est en semaine, envoyer un message Discord et un email » :

```json
{
  "name": "Rappel des jours de semaine",
  "nodes": [
    {
      "kind": "trigger",
      "service": "timer",
      "name": "daily_at",
      "parameters": {"time": "09:00"},
      "branch": null
    },
    {
      "kind": "condition",
      "service": null,
      "name": null,
      "parameters": {
        "value": "{{ trigger.weekday }}",
        "operator": "is_not_one_of",
        "compare_to": ["saturday", "sunday"]
      },
      "branch": null
    },
    {
      "kind": "reaction",
      "service": "discord",
      "name": "send_message",
      "parameters": {"message": "Bonjour, nous sommes {{ trigger.weekday }}"},
      "branch": "yes"
    },
    {
      "kind": "reaction",
      "service": "google",
      "name": "send_email",
      "parameters": {"to": "team@area.local", "subject": "Rappel du {{ trigger.date }}"},
      "branch": "yes"
    }
  ]
}
```

## Les exécutions

Chaque fois qu'un workflow se déclenche, le serveur garde une exécution dans l'historique :

| Champ | Contenu |
|---|---|
| `status` | `"running"` (en cours), `"succeeded"` (réussie) ou `"failed"` (échouée) |
| `node_values` | les valeurs produites par chaque nœud, par exemple `{"trigger": {"weekday": "monday"}}` |
| `error` | le message qui explique l'échec, vide si tout s'est bien passé |
| `started_at`, `finished_at` | le début et la fin de l'exécution |

Un workflow désactivé (`enabled` à `false`) ne se déclenche plus, mais il garde son historique.
