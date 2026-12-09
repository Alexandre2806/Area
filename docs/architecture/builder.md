# Forme du builder

Le builder est l'écran du client web où l'on construit un workflow. Il n'existe que sur le web. Il produit la liste de nœuds décrite dans [workflow-model.md](workflow-model.md) et l'envoie au serveur, qui la valide.

## Les options

| Forme | Pour | Contre |
|---|---|---|
| **Canvas** (des blocs qu'on relie à la souris, comme Zapier ou n8n) | très visuel, montre bien les branches | demande une bibliothèque (React Flow), difficile au clavier et au lecteur d'écran, et le canvas permet de dessiner des formes que le modèle refuse (deux déclencheurs, une boucle) |
| **Liste d'étapes** (les nœuds les uns sous les autres) | suit exactement le modèle (une liste ordonnée), faite en HTML simple, utilisable au clavier sans effort | moins visuel ; les deux branches de la condition se lisent l'une sous l'autre au lieu de côte à côte |
| **Assistant** (un écran par étape : déclencheur, puis condition, puis réactions) | guide bien un débutant | lent pour modifier un workflow existant : il faut repasser par toutes les étapes |

## Le choix : une liste d'étapes

- **Elle a la même forme que le modèle.** Un workflow est une liste : un déclencheur, au plus une condition, puis des réactions. Le builder affiche cette liste telle quelle, donc on ne peut pas construire quelque chose que le serveur refusera pour sa forme.
- **Elle est accessible sans bibliothèque.** Des listes, des menus déroulants et des boutons en HTML : tout marche au clavier et au lecteur d'écran (WCAG AA exigé). Les spikes l'ont montré : les 3 frameworks font ce builder en liste avec 0 problème axe (voir `spikes/web/`).
- **Elle est la plus rapide à faire pour le MVP** (16/12), et le jury doit pouvoir y créer le workflow du MVP.

Ce qu'on accepte : le builder est moins joli qu'un canvas. Si le modèle autorisait un jour plusieurs conditions ou des branches imbriquées, il faudrait revoir ce choix (React Flow serait alors la piste, voir `docs/tech/frontend.md`).

## À quoi ça ressemble

Le workflow du MVP : chaque jour à 9 h, si on est en semaine, un message Discord et un mail.

```
Nom : [ Rappel des jours de semaine      ]

1. Déclencheur    [ Timer ▾ ] [ Chaque jour à HH:MM ▾ ]
                  Heure : [ 09:00 ]

2. Condition      [ {{ trigger.weekday }} ] [ n'est pas dans ▾ ] [ saturday, sunday ]

   Si oui
   3. Réaction    [ Discord ▾ ] [ Envoyer un message ▾ ]
                  Message : [ Bonjour, nous sommes {{ trigger.weekday }} ] [ + Insérer une donnée ▾ ]
   4. Réaction    [ Google ▾ ] [ Envoyer un mail ▾ ]
                  Sujet : [ Rappel du {{ trigger.date }} ]               [ + Insérer une donnée ▾ ]
   [ + Ajouter une réaction ]

   Si non
   [ + Ajouter une réaction ]

[ + Ajouter une réaction ]   [ + Ajouter une condition ]   [ Enregistrer ]
```

- Les services, actions et réactions des menus, et les champs de chaque nœud, viennent de `GET /about.json` : rien n'est écrit en dur.
- Chaque nœud a des boutons pour monter, descendre et supprimer.
- « Ajouter une condition » disparaît quand le workflow en a déjà une.

## Le passage des données entre les nœuds

Pour utiliser une valeur d'un nœud précédent, l'utilisateur ne tape pas `{{ … }}` à la main : à côté de chaque champ, le menu « Insérer une donnée » liste les valeurs disponibles, et un clic insère la référence dans le champ.

- Le menu ne propose que les valeurs des nœuds **placés avant** : le déclencheur, les nœuds avant la condition, et les nœuds précédents de la même branche (règle de [workflow-model.md](workflow-model.md)). Les valeurs viennent des `outputs` de chaque action dans `/about.json`.
- Chaque valeur est affichée avec un nom lisible (« Timer · jour de la semaine ») et insérée sous sa forme technique (`{{ trigger.weekday }}`).
- Le client ne remplace jamais une référence par sa valeur : c'est du texte, que le serveur valide à l'enregistrement et remplace à l'exécution.
- Si le serveur refuse le workflow (une référence vers une valeur qui n'existe pas, par exemple), l'erreur s'affiche à côté du nœud concerné.
