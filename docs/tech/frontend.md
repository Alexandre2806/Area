# Choix de la techno front-end

**Statut :** proposé · **Date :** 01/12 · **Auteur :** Julien

## Besoin

Le client web sert à utiliser AREA depuis un navigateur : inscription, abonnement aux services, et surtout le **builder**, l'écran où l'on assemble les workflows (il n'existe que sur le web). Le sujet impose :

- un builder avec un déclencheur, plusieurs réactions, au plus une condition, et des références entre nœuds (`{{ trigger.title }}`), validées par le serveur à la sauvegarde ;
- le niveau **WCAG AA** sur les deux clients, avec un rapport d'audit ;
- **deux langues** sur tout le parcours, de l'inscription à la création d'une AREA ;
- le **contrat OpenAPI** comme seul lien avec le serveur ; les frameworks **full-stack** sont fortement déconseillés.

La logique métier reste sur le serveur (`docs/tech/backend.md`) : le client affiche, envoie et montre les erreurs. Le client mobile a son propre document : `docs/tech/mobile.md` (Alex).

## Options étudiées

Trois frameworks d'interface, tous avec Vite et TypeScript, chacun essayé dans un spike qui fait les mêmes 8 étapes : build avec types vérifiés, client généré depuis l'OpenAPI du spike FastAPI, builder en liste, déplacement d'une réaction au clavier, insertion des données `{{ … }}` des nœuds précédents, erreur 400 du serveur affichée sur le bon nœud, changement de langue sans rechargement, 0 problème d'accessibilité détecté par axe. La logique du builder et les tests sont communs aux 3 : seul l'affichage change. Code et notes : `spikes/web/`, comparaison : `spikes/web/DISTANCE.md`.

- **React 19**
- **Vue 3**
- **Svelte 5**

Écartés sans spike, pour ce projet :

- **Next.js, Nuxt, SvelteKit (en mode serveur)** : full-stack, déconseillés par le sujet ; ils mélangent le client et le serveur que le sujet veut séparés.
- **Angular** : son i18n intégrée construit une version de l'application par langue, et changer de langue demande un rechargement de la page. Pour changer à chaud, il faut une bibliothèque en plus, ce qui retire l'intérêt d'un framework « tout compris ».

## Critères et poids

Le poids va de 1 (secondaire) à 3 (décisif). Chaque option est notée de 1 à 5.

| Critère | Poids | Pourquoi ce poids |
|---|---|---|
| Bibliothèques pour la suite du builder | 3 | le builder est le plus gros morceau du web ; sa forme (liste ou canvas) n'est pas encore tranchée, et il faudra aussi la condition à deux branches, l'historique et l'espace admin |
| Accessibilité | 3 | WCAG AA est exigé et audité, et le builder est l'écran le plus dur à rendre accessible |
| Sécurité des dépendances | 2 | chaque paquet est une surface d'attaque, et le scan de chaque PR (SEC-DEPS) bloquera sur les failles |
| Expérience de l'équipe | 2 | une seule personne code le web, en 5 semaines de travail |
| Outillage et écriture du code | 2 | vitesse du build, quantité de code à écrire et à relire |
| Performance | 1 | des workflows de quelques nœuds, sur ordinateur : les écarts mesurés ne se verront pas |

## Mesures

| | React | Vue | Svelte |
|---|---|---|---|
| Étapes du spike atteintes | 8 / 8 | 8 / 8 | 8 / 8 |
| Problèmes axe (WCAG 2.1 A et AA) | 0 | 0 | 0 |
| Accessibilité vérifiée à la compilation | non | non | **oui** |
| Paquets de production | **9** | 30 | 52 |
| Failles connues (`npm audit`, 01/12) | 0 | 0 | **2 modérées** (svelte-i18n, plus maintenue depuis 10/2024) |
| Composants accessibles (téléchargements par semaine) | React Aria, 8,3 M | Reka UI, 3,3 M | Bits UI, 1,8 M |
| Bibliothèque de canvas | React Flow, 21,6 M | Vue Flow, 1,1 M, dernière version en 01/2026 | Svelte Flow, 0,4 M |
| Build avec types vérifiés | **1,0 s** (TypeScript 7) | 2,0 s (TypeScript 6) | 2,7 s (TypeScript 6) |
| Lignes de code du spike | 145 | 123 | **112** |
| JavaScript envoyé (gzip) | 87,7 kB | 48,5 kB | **37,5 kB** |
| Affichage du formulaire (LCP) | 40 à 52 ms | 16 à 28 ms | 20 à 28 ms |
| 200 ajouts de réaction | 1 007 à 1 633 ms | 1 233 à 1 297 ms | **778 à 863 ms** |
| 100 déplacements dans une liste de 201 | **1 413 à 1 446 ms** | 1 749 à 1 754 ms | 1 517 à 1 599 ms |

Mesures du 01/12 sur la même machine, avec Chromium, en 3 séries (outil : `spikes/web/bench/`). Téléchargements : API publique de npm, semaine du 20/11. Tout se relance depuis `spikes/web` : `./run-spikes.sh --audit --bench`.

## Notes

| Critère | Poids | React | Vue | Svelte |
|---|---|---|---|---|
| Bibliothèques pour la suite du builder | 3 | 5 | 3 | 3 |
| Accessibilité | 3 | 4 | 4 | 5 |
| Sécurité des dépendances | 2 | 5 | 4 | 2 |
| Expérience de l'équipe | 2 | 5 | 2 | 2 |
| Outillage et écriture du code | 2 | 4 | 3 | 4 |
| Performance | 1 | 2 | 4 | 5 |
| **Total pondéré (sur 65)** | | **57** | **43** | **45** |

Justification des notes :

- **Bibliothèques pour la suite du builder :** les 3 spikes font le builder en liste avec du HTML simple, donc ils sont à égalité sur ce qui existe aujourd'hui. La différence est pour la suite : React a les bibliothèques les plus utilisées pour les composants accessibles complexes (React Aria) et pour un canvas (React Flow). Vue Flow dépend d'un seul mainteneur et n'a pas bougé depuis 10 mois ; Svelte Flow partage le cœur de React Flow mais a 50 fois moins d'utilisateurs.
- **Accessibilité :** les 3 atteignent 0 problème axe avec le même HTML. Svelte a un point de plus : son compilateur signale lui-même les erreurs courantes, alors que React et Vue demandent un plugin ESLint. React garde un 4 grâce à React Aria pour les composants que le HTML ne fournit pas.
- **Sécurité des dépendances :** React tire 9 paquets de production, Vue 30, Svelte 52. Seul Svelte a des failles connues : svelte-i18n n'est plus maintenue et embarque une vieille version d'esbuild ; la seule correction proposée est de revenir à une version plus ancienne.
- **Expérience :** j'ai livré 5 projets en React + Vite, aucun en Vue ni en Svelte (seulement ce spike). C'est un biais déclaré : voir plus bas, le choix tient sans ce critère.
- **Outillage :** React est le seul à compiler avec TypeScript 7 (build 2 à 3 fois plus rapide), mais demande le plus de code (145 lignes). Svelte est le plus court (112 lignes) mais le plus lent à vérifier. Vue impose un fichier par composant réutilisable.
- **Performance :** Svelte est le plus léger et le plus rapide à ajouter des nœuds ; React est le plus lourd et le plus lent à s'afficher. Toutes les actions restent sous 20 ms, attente de l'affichage comprise : rien de perceptible pour AREA.

**Le choix ne repose pas sur mon expérience :** sans ce critère, React reste devant, avec 47 contre 39 (Vue) et 41 (Svelte). Ce qui décide, ce sont les bibliothèques pour la suite du builder et la sécurité des dépendances. Sur ce que les spikes mesurent directement, les 3 frameworks se valent.

## Décision

**React 19 + Vite + TypeScript**, en application d'une seule page (SPA) qui ne fait qu'appeler l'API, avec :

- **i18next + react-i18next** pour le français et l'anglais ;
- **openapi-typescript + openapi-fetch** pour le client généré depuis le contrat OpenAPI ;
- **Playwright + axe** pour les tests de bout en bout et l'accessibilité, comme dans les spikes ;
- **React Aria** pour les composants accessibles que le HTML ne fournit pas, et **React Flow** seulement si le builder devient un canvas.

## Compromis assumés

- **Le plus lourd des 3** (87,7 kB de JavaScript compressé, contre 37,5 kB pour Svelte). Acceptable : l'application est derrière une connexion, utilisée sur ordinateur, et s'affiche en moins de 60 ms ici.
- **Le plus de code à écrire** (145 lignes contre 112 pour Svelte).
- **Rien ne vérifie l'accessibilité à la compilation.** On compense avec les règles `jsx-a11y` d'oxlint dans le lint et les tests axe à chaque PR, comme dans le spike. Oxlint plutôt qu'ESLint : les plugins ESLint ne gèrent pas encore TypeScript 7 ni ESLint 10.
- **Rien n'est partagé avec le mobile** (Kotlin, voir `docs/tech/mobile.md`) : écrans, traductions et accessibilité sont faits deux fois.

## Sécurité

- React échappe tout texte affiché : les données venues des services (sujet d'un mail, titre d'une issue) ne peuvent pas injecter de HTML. `dangerouslySetInnerHTML` sera interdit par une règle de lint (`react/no-danger`), bloquante en CI.
- Les références `{{ … }}` sont du texte : le client ne les remplace ni ne les évalue, c'est le serveur qui le fait.
- Tokens dans `localStorage` pour le MVP, car le serveur les renvoie en JSON (`/auth/login`). Un script injecté pourrait les lire : le risque reste faible tant que React échappe tout et que `react/no-danger` est bloquant, et le token d'accès expire au bout de 15 minutes. La cible reste un cookie `HttpOnly`, `Secure`, `SameSite`, posé par le serveur, **à décider avec Yohan** ; seul `web/src/api/session.ts` changerait.
- 9 paquets de production et 0 faille connue au 01/12, puis scan à chaque PR (SEC-DEPS).

## Ce qui ferait changer d'avis

- Si le builder reste une liste en HTML simple, sans bibliothèque, et que le poids du client devient important : Svelte, à condition de remplacer svelte-i18n par une bibliothèque maintenue (Paraglide JS) et de refaire l'audit.
- Une faille grave et durable dans React ou i18next.

## Preuves

- Spikes : `spikes/web/react/`, `spikes/web/vue/`, `spikes/web/svelte/`, chacun avec son `SPIKE.md`.
- Code commun et tests : `spikes/web/shared/`, `spikes/web/tests/`, `spikes/web/bench/`.
- Comparaison : `spikes/web/DISTANCE.md`.
- Prototype avec la stack choisie : `prototype/web/react/`, l'écran « Mes workflows ».
- Build, tests, audit et mesures relançables depuis `spikes/web` : `./run-spikes.sh`, `./run-spikes.sh --audit`, `./run-spikes.sh --bench`.
