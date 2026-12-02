# Spikes web · comparaison

## Ce qu'on compare

Les 3 spikes (React, Vue, Svelte) construisent le même **mini-builder**, en 8 étapes tirées de ce que le sujet demande au client web :

1. Le projet build, avec les types vérifiés.
2. Un client typé, généré depuis l'OpenAPI du **spike FastAPI de Thomas**, appelle `GET /ping`.
3. Un builder en liste : un déclencheur, des réactions qu'on ajoute et qu'on supprime.
4. On déplace une réaction **au clavier**, sans perdre le focus.
5. « Insérer une donnée » ne propose que les clés des nœuds **précédents** (`{{ trigger.title }}`, `{{ node_2.message_id }}`), lues dans un faux `about.json`.
6. À l'enregistrement, l'**erreur 400** du serveur s'affiche à côté du bon nœud.
7. Français / anglais **sans recharger** la page.
8. **0 problème** détecté par axe (WCAG 2.1 A et AA).

Pour que seule la différence de framework compte, tout le reste n'existe qu'une fois :

```
spikes/web/
├── shared/          logique du builder, appels à l'API, textes FR/EN, faux about.json (aucun framework)
├── tests/           les mêmes tests de bout en bout (Playwright + axe) pour les 3 spikes
├── bench/           la même mesure de vitesse pour les 3 spikes
├── react/ vue/ svelte/   seulement l'affichage : c'est ce qu'on compare
└── run-spikes.sh    build, tests, audit (--audit) et mesures (--bench)
```

## Distance parcourue

Les 3 spikes atteignent les 8 étapes : les 7 tests passent pour chacun (l'étape 1 est le build). La distance est donc la même ; la différence est dans la **manière** d'y arriver et dans ce que chaque framework **coûte** (taille, dépendances, failles, vitesse).

**Pourquoi pas de comparaison au chrono de développement :** comme pour le back-end et la persistance, le temps aurait surtout mesuré que je connais déjà React (5 projets), pas le framework. La maîtrise de l'équipe est donc un critère à part, noté ouvertement dans `docs/tech/frontend.md`. En revanche, la **vitesse d'exécution** dans le navigateur est mesurée.

## Ce que le framework fait pour nous

| | React | Vue | Svelte |
|---|---|---|---|
| Réutiliser un morceau d'interface | fonction composant, même fichier | **fichier `.vue` à part** | `{#snippet}`, même fichier |
| État | `useState` | `ref()` | `$state` |
| i18n | i18next + react-i18next | vue-i18n | svelte-i18n, **plus maintenue depuis 10/2024** |
| Vérification des types | **TypeScript 7** (`tsc`) | TypeScript 6 (`vue-tsc`) | TypeScript 6 (`svelte-check`) |
| Accessibilité vérifiée à la compilation | non (plugin ESLint à ajouter) | non (plugin ESLint à ajouter) | **oui, par le compilateur** |
| Menu remis à zéro après un choix | tout seul (valeur contrôlée) | à la main (`pick()`) | à la main (`pick()`) |

## Mesures

Pour relancer : `./run-spikes.sh --audit --bench` depuis `spikes/web` (mesures du 01/12, même machine, Chromium).

| Spike | Build (types vérifiés) | JS envoyé (gzip) | Paquets de production | Failles connues (`npm audit`) | Lignes de code |
|---|---|---|---|---|---|
| react | 1 031 ms | 87,7 kB | 9 | 0 | 145 |
| vue | 2 004 ms | 48,5 kB | 30 | 0 | 123 |
| svelte | 2 689 ms | 37,5 kB | 52 | **2 modérées** (esbuild via svelte-i18n) | 112 |

Code commun aux 3, compté une seule fois : 82 lignes dans `shared/` (logique, API, i18n), 68 lignes de tests. Le client `openapi-fetch` (1 paquet) est commun aux 3.

**Vitesse d'exécution**, 3 séries (outil : `bench/bench.spec.ts`) :

| Spike | Affichage du formulaire (LCP) | 200 ajouts de réaction | 100 déplacements dans une liste de 201 |
|---|---|---|---|
| react | 40 à 52 ms | 1 007 à 1 633 ms | 1 413 à 1 446 ms |
| vue | 16 à 28 ms | 1 233 à 1 297 ms | 1 749 à 1 754 ms |
| svelte | 20 à 28 ms | 778 à 863 ms | 1 517 à 1 599 ms |

Chaque clic attend que le framework ait affiché le changement avant le suivant. Une action coûte donc entre 4 et 18 ms selon le framework, **attente comprise** : bien en dessous de ce qu'une personne perçoit (environ 100 ms). Les écarts existent, mais aucun ne se verra dans AREA, qui affichera des workflows de quelques nœuds.

## Constats communs, à remonter au back-end

- **L'erreur 400 n'est pas dans le contrat.** Le spike FastAPI renvoie `{error, details: [{field, message}]}`, mais son OpenAPI décrit encore l'erreur 422 par défaut : le client généré ne connaît pas ce format, il est décrit à la main dans `shared/api.ts`. Le sujet demande que le contrat couvre aussi les erreurs.
- **Les messages d'erreur du serveur sont en anglais** (messages de Pydantic). Le client affiche ses propres textes traduits, choisis selon le champ refusé : le serveur devrait renvoyer des codes d'erreur stables plutôt que des phrases.
- **Nommer les nœuds par identifiant, pas par position.** Si `{{ node_2.x }}` désigne « la 2e réaction », déplacer une réaction change en silence la donnée utilisée. Le spike nomme les nœuds par un identifiant fixe (`node_7`) : c'est à décider avec Thomas pour le moteur.

## Ce qu'on en retient

- **Svelte** est le plus court à écrire, le plus léger et le plus rapide à ajouter des nœuds, et le seul à vérifier l'accessibilité à la compilation. Mais sa bibliothèque d'i18n la plus connue n'est plus maintenue et remonte 2 failles, et ses bibliothèques pour la suite du builder (composants accessibles, canvas) sont les moins utilisées.
- **Vue** est entre les deux pour la taille et le code, sans faille, mais c'est le plus lent à déplacer des nœuds, et chaque composant réutilisable demande son propre fichier.
- **React** est le plus lourd à charger (87,7 kB) et le plus long à écrire, mais il a le moins de dépendances (9), aucune faille, le build le plus rapide (TypeScript 7) et le plus grand choix de bibliothèques pour la suite du builder. C'est aussi le framework que je maîtrise.

Le choix final, avec les critères pondérés, est dans `docs/tech/frontend.md`.
