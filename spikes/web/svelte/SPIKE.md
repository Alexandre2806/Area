# Spike · Svelte 5 + Vite + TypeScript

## Cadre

- **Mêmes 8 étapes, mêmes tests et même logique pour les 3 frameworks** (React, Vue, Svelte) : la logique du builder et les appels à l'API sont dans `spikes/web/shared/`, les tests dans `spikes/web/tests/`. Seul l'affichage change d'un spike à l'autre : c'est exactement ce qu'on compare. Détail : `spikes/web/DISTANCE.md`.
- **Pas de comparaison au chrono de développement**, comme pour le back-end et la persistance : le temps aurait surtout mesuré que je connais déjà React. La **vitesse d'exécution**, elle, est mesurée (`bench/`).

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. Le projet build, types vérifiés (`svelte-check && vite build`) | oui |
| 2. Client typé généré depuis l'OpenAPI du spike FastAPI ; `GET /ping` affiché | oui |
| 3. Builder en liste : déclencheur, ajouter et supprimer une réaction | oui |
| 4. Déplacer une réaction au clavier, sans perdre le focus | oui |
| 5. Insérer `{{ … }}` : seulement les clés des nœuds précédents | oui |
| 6. L'erreur 400 du serveur s'affiche sur le bon nœud | oui |
| 7. Français / anglais sans recharger la page | oui |
| 8. 0 problème détecté par axe (WCAG 2.1 A et AA) | oui |

Résultat le 01/12 avec `./run-spikes.sh svelte` : **7 tests passent** (étapes 2 à 8 ; l'étape 1 est le build).

## Lancer

```bash
cd spikes/web
./run-spikes.sh svelte                   # build + tests (démarre aussi le spike FastAPI)
./run-spikes.sh svelte --audit --bench   # + audit des dépendances et mesures

# à la main, avec le spike FastAPI lancé sur 8080
npm install
npm run dev --workspace svelte           # http://localhost:5173
```

## Constats

- **Code :** 112 lignes (2 fichiers : `main.ts`, `App.svelte`), hors lignes vides et commentaires : le plus court des 3.
- **Réutiliser un morceau d'interface :** un `{#snippet}` dans le même fichier.
- **État :** des variables `$state` ; on écrit simplement `workflow = …`.
- **i18n :** svelte-i18n ; les textes sont lus avec `$_('clé')`. **Sa dernière version date du 21/10/2024** : la bibliothèque n'est plus maintenue (voir l'audit). L'alternative maintenue, Paraglide JS, n'a pas été essayée.
- **Accessibilité :** 0 problème axe, et **le compilateur de Svelte signale lui-même** les erreurs d'accessibilité courantes (label relié à aucun champ, image sans texte alternatif, clic sans équivalent au clavier…) : `svelte-check` passe avec 0 avertissement. C'est le seul des 3 à le faire sans outil en plus.
- **Outillage :** `svelte-check` ne marche pas encore avec TypeScript 7 : le spike reste sur TypeScript 6. Build avec types vérifiés en 2,7 s, le plus lent des 3.
- **Taille :** 37,5 kB de JavaScript compressé, le plus léger des 3.

## Audit des dépendances

Outil : `npm audit --omit=dev`, le 01/12 : **2 failles modérées**, 52 paquets de production.

svelte-i18n embarque une ancienne version d'esbuild (≤ 0.24.2, [GHSA-67mh-4wv8-2f99](https://github.com/advisories/GHSA-67mh-4wv8-2f99)), qui sert à son outil en ligne de commande. La seule correction proposée est de **revenir** à svelte-i18n 3.7.1 (`npm audit fix --force`). La faille touche le serveur de développement d'esbuild, pas le code livré au navigateur, mais elle ferait échouer un scan de dépendances bloquant (SEC-DEPS).

## Mesures

Même machine pour les 3 spikes, Chromium, 3 séries (outil : `spikes/web/bench/`).

| Mesure | Résultat |
|---|---|
| Affichage du formulaire (LCP) | 20 à 28 ms |
| 200 ajouts de réaction, un par un | 778 à 863 ms (le plus rapide) |
| 100 déplacements dans une liste de 201 réactions | 1 517 à 1 599 ms |

## Ce qui a demandé le plus de travail

- Le choix de la bibliothèque d'i18n : la plus connue n'est plus maintenue et remonte des failles ; la remplaçante (Paraglide) demande un compilateur de messages en plus.
- Le menu « Insérer une donnée » ne revient pas tout seul sur « — Choisir — » : il est remis à zéro par `pick()` dans la logique partagée.

## Ce qu'il faudrait pour aller plus loin

- Remplacer svelte-i18n par Paraglide JS et refaire l'audit.
- Essayer Bits UI (composants accessibles) et Svelte Flow si la forme « canvas » est retenue.
