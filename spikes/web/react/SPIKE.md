# Spike · React 19 + Vite + TypeScript

## Cadre

- **Mêmes 8 étapes, mêmes tests et même logique pour les 3 frameworks** (React, Vue, Svelte) : la logique du builder et les appels à l'API sont dans `spikes/web/shared/`, les tests dans `spikes/web/tests/`. Seul l'affichage change d'un spike à l'autre : c'est exactement ce qu'on compare. Détail : `spikes/web/DISTANCE.md`.
- **Pas de comparaison au chrono de développement**, comme pour le back-end et la persistance : le temps aurait surtout mesuré que je connais déjà React. La **vitesse d'exécution**, elle, est mesurée (`bench/`).

## Étapes atteintes

| Étape | Atteinte |
|---|---|
| 1. Le projet build, types vérifiés (`tsc && vite build`) | oui |
| 2. Client typé généré depuis l'OpenAPI du spike FastAPI ; `GET /ping` affiché | oui |
| 3. Builder en liste : déclencheur, ajouter et supprimer une réaction | oui |
| 4. Déplacer une réaction au clavier, sans perdre le focus | oui |
| 5. Insérer `{{ … }}` : seulement les clés des nœuds précédents | oui |
| 6. L'erreur 400 du serveur s'affiche sur le bon nœud | oui |
| 7. Français / anglais sans recharger la page | oui |
| 8. 0 problème détecté par axe (WCAG 2.1 A et AA) | oui |

Résultat le 01/12 avec `./run-spikes.sh react` : **7 tests passent** (étapes 2 à 8 ; l'étape 1 est le build).

## Lancer

```bash
cd spikes/web
./run-spikes.sh react                  # build + tests (démarre aussi le spike FastAPI)
./run-spikes.sh react --audit --bench  # + audit des dépendances et mesures

# à la main, avec le spike FastAPI lancé sur 8080
npm install
npm run dev --workspace react          # http://localhost:5173
```

## Constats

- **Code :** 145 lignes (2 fichiers : `main.tsx`, `App.tsx`), hors lignes vides et commentaires. Le plus long des 3 : JSX répète les attributs, et chaque champ a son `onChange`.
- **Réutiliser un morceau d'interface :** une fonction composant (`ActionSelect`) dans le même fichier.
- **État :** `useState`, mis à jour en remplaçant l'objet. C'est la façon normale de faire en React, donc la logique partagée (qui renvoie toujours un nouveau workflow) s'y branche sans adaptation.
- **i18n :** i18next + react-i18next ; les textes sont lus avec `t('clé')`.
- **Outillage :** le seul des 3 qui compile avec **TypeScript 7** (le compilateur natif) : build avec types vérifiés en 1,0 s, contre 2,0 s (Vue) et 2,7 s (Svelte), restés sur TypeScript 6.
- **Accessibilité :** 0 problème axe, mais rien ne vérifie l'accessibilité à la compilation : il faudra ajouter `eslint-plugin-jsx-a11y` au lint.
- **Taille :** 87,7 kB de JavaScript compressé, le plus lourd des 3 (React DOM + i18next).

## Audit des dépendances

Outil : `npm audit --omit=dev`, le 01/12 : **0 faille connue**, 9 paquets de production.

## Mesures

Même machine pour les 3 spikes, Chromium, 3 séries (outil : `spikes/web/bench/`).

| Mesure | Résultat |
|---|---|
| Affichage du formulaire (LCP) | 40 à 52 ms |
| 200 ajouts de réaction, un par un | 1 007 à 1 633 ms |
| 100 déplacements dans une liste de 201 réactions | 1 413 à 1 446 ms (le plus rapide) |

## Ce qui a demandé le plus de travail

- Rien de propre à React : le menu « Insérer une donnée » se remet tout seul sur « — Choisir — », parce que sa valeur est contrôlée par React.

## Ce qu'il faudrait pour aller plus loin

- Ajouter `eslint-plugin-jsx-a11y` pour attraper les erreurs d'accessibilité avant les tests.
- Essayer React Aria (composants accessibles) et React Flow si la forme « canvas » du builder est retenue.
