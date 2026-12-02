# Spike · Vue 3 + Vite + TypeScript

## Cadre

- **Mêmes 8 étapes, mêmes tests et même logique pour les 3 frameworks** (React, Vue, Svelte) : la logique du builder et les appels à l'API sont dans `spikes/web/shared/`, les tests dans `spikes/web/tests/`. Seul l'affichage change d'un spike à l'autre : c'est exactement ce qu'on compare. Détail : `spikes/web/DISTANCE.md`.
- **Pas de comparaison au chrono de développement**, comme pour le back-end et la persistance : le temps aurait surtout mesuré que je connais déjà React. La **vitesse d'exécution**, elle, est mesurée (`bench/`).

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. Le projet build, types vérifiés (`vue-tsc && vite build`) | oui |
| 2. Client typé généré depuis l'OpenAPI du spike FastAPI ; `GET /ping` affiché | oui |
| 3. Builder en liste : déclencheur, ajouter et supprimer une réaction | oui |
| 4. Déplacer une réaction au clavier, sans perdre le focus | oui |
| 5. Insérer `{{ … }}` : seulement les clés des nœuds précédents | oui |
| 6. L'erreur 400 du serveur s'affiche sur le bon nœud | oui |
| 7. Français / anglais sans recharger la page | oui |
| 8. 0 problème détecté par axe (WCAG 2.1 A et AA) | oui |

Résultat le 01/12 avec `./run-spikes.sh vue` : **7 tests passent** (étapes 2 à 8 ; l'étape 1 est le build).

## Lancer

```bash
cd spikes/web
./run-spikes.sh vue                    # build + tests (démarre aussi le spike FastAPI)
./run-spikes.sh vue --audit --bench    # + audit des dépendances et mesures

# à la main, avec le spike FastAPI lancé sur 8080
npm install
npm run dev --workspace vue            # http://localhost:5173
```

## Constats

- **Code :** 123 lignes (3 fichiers : `main.ts`, `App.vue`, `ActionSelect.vue`), hors lignes vides et commentaires.
- **Réutiliser un morceau d'interface :** il faut un **fichier `.vue` à part** (`ActionSelect.vue`), avec ses props et ses événements déclarés.
- **État :** des `ref()`. Le template peut écrire `workflow = …` : Vue le transforme en `workflow.value = …`. Le raccourci `v-model` n'est pas utilisé, car il modifie l'objet sur place alors que la logique partagée renvoie un nouveau workflow.
- **i18n :** vue-i18n ; les textes sont lus avec `t('clé')`.
- **Outillage :** `vue-tsc` (la vérification des types dans les fichiers `.vue`) ne marche pas encore avec TypeScript 7 : le spike reste sur TypeScript 6. Build avec types vérifiés en 2,0 s.
- **Accessibilité :** 0 problème axe ; rien n'est vérifié à la compilation (il existe `eslint-plugin-vuejs-accessibility`).
- **Taille :** 48,5 kB de JavaScript compressé.

## Audit des dépendances

Outil : `npm audit --omit=dev`, le 01/12 : **0 faille connue**, 30 paquets de production (dont le compilateur de Vue, livré avec le paquet `vue`).

## Mesures

Même machine pour les 3 spikes, Chromium, 3 séries (outil : `spikes/web/bench/`).

| Mesure | Résultat |
|---|---|
| Affichage du formulaire (LCP) | 16 à 28 ms |
| 200 ajouts de réaction, un par un | 1 233 à 1 297 ms |
| 100 déplacements dans une liste de 201 réactions | 1 749 à 1 754 ms (le plus lent) |

## Ce qui a demandé le plus de travail

- Le menu « Insérer une donnée » ne revient pas tout seul sur « — Choisir — » (sa valeur liée ne change pas) : il est remis à zéro par `pick()` dans la logique partagée.
- Typer les événements dans le template (`$event.target as HTMLInputElement`).

## Ce qu'il faudrait pour aller plus loin

- Ajouter `eslint-plugin-vuejs-accessibility` au lint.
- Essayer Reka UI (composants accessibles) et Vue Flow si la forme « canvas » est retenue.
