# Choix de la techno mobile

**Statut :** proposé · **Date :** 02/12 · **Auteur :** Alex

## Besoin

Le client mobile Android utilise l'API REST du serveur (voir `docs/tech/backend.md`). Il doit :

- se connecter à un serveur dont l'adresse est saisie par l'utilisateur ;
- revenir dans l'app après une connexion OAuth, par le deep link `area://oauth/callback` ;
- être **accessible** : champs lus par TalkBack, résultats annoncés dès qu'ils changent ;
- utiliser un client API généré depuis le contrat OpenAPI, et être traduit en français et en anglais ;
- avoir des tests automatiques et un APK construit en une commande.

Le client vise **Android seulement**, et il est codé par une seule personne (Alex).

## Options étudiées

Trois technos, chacune essayée dans un spike qui fait les mêmes 6 étapes : écran avec un champ « Adresse du serveur » et un bouton « Tester la connexion », appel `GET /ping` (5 s maximum) avec 4 résultats possibles, les mêmes 4 tests, un APK de release, TalkBack (libellé du champ et live region), deep link OAuth. Code et notes : `spikes/mobile/`.

- **Flutter** (Dart)
- **Kotlin + Jetpack Compose** (natif)
- **React Native** (TypeScript)

## Critères et poids

Le poids va de 1 (secondaire) à 3 (décisif). Chaque option est notée de 1 à 5.

| Critère | Poids | Pourquoi ce poids |
|---|---|---|
| Accessibilité | 3 | exigée par le sujet et vérifiée en soutenance |
| Retour d'OAuth (deep link) | 3 | sans lui, aucun service ne peut être connecté depuis le mobile |
| Rapidité de développement | 3 | une seule personne pour tout le client mobile |
| Client OpenAPI et traductions | 2 | exigés pour le client mobile |
| Build, taille et CI | 2 | l'APK est construit dans la CI et dans docker compose |
| Sécurité | 2 | tokens et code OAuth sur le téléphone, dépendances à surveiller (SEC-DEPS) |

## Mesures

| | Flutter | Kotlin | React Native |
|---|---|---|---|
| Tests (4 tests d'appel au serveur) | 4 / 4 | OK | 4 / 4 |
| APK de release construit | OK | OK | OK |
| Durée tests + build | 7 s | 3 s | 6 s |
| Taille de l'APK | 46 Mo | 7 Mo | 53 Mo |
| Deep link détecté dans l'APK | oui | non | non |
| Libellé du champ (TalkBack) | `labelText` | `label` | `accessibilityLabel` |
| Résultat annoncé (live region) | `Semantics(liveRegion: true)` | `semantics { liveRegion }` | `accessibilityLiveRegion` |
| Lignes de l'app (écran + appel) | 68 + 35 | 73 + 42 | 52 + 36 |
| Lignes des tests | 35 | 31 | 32 |
| Projet Android | généré par `setup.sh`, puis manifeste modifié | écrit dans le spike | généré par `setup.sh`, puis manifeste modifié |

Mesures de `./run-spikes.sh`, lancé par Alex. Lignes comptées commentaires compris.

## Notes

| Critère | Poids | Flutter | Kotlin | React Native |
|---|---|---|---|---|
| Accessibilité | 3 | 4 | 5 | 4 |
| Retour d'OAuth | 3 | 5 | 3 | 3 |
| Rapidité de développement | 3 | 4 | 4 | 4 |
| Client OpenAPI et traductions | 2 | 5 | 5 | 4 |
| Build, taille et CI | 2 | 3 | 5 | 2 |
| Sécurité | 2 | 4 | 5 | 2 |
| **Total pondéré (sur 75)** | | **63** | **66** | **49** |

Justification des notes :

- **Accessibilité :** les 3 spikes font la même chose (libellé du champ, live region). Compose est le toolkit d'Android lui-même : les composants Material ont leurs infos TalkBack d'office, et les outils d'Android (Accessibility Scanner, tests de sémantique Compose) s'appliquent directement. Flutter dessine ses propres widgets et traduit son arbre `Semantics` pour TalkBack ; React Native passe par des vues natives, mais avec des propriétés propres à React Native.
- **Retour d'OAuth :** seul l'APK Flutter est détecté avec le deep link. Le manifeste Kotlin déclare pourtant `area://oauth/callback` dans le code du spike, sans étape de génération : le « non » vient soit de l'APK, soit de la détection du script. À vérifier sur l'émulateur (voir « Compromis assumés »).
- **Rapidité :** les 3 spikes font la même chose en 88 à 115 lignes. Flutter et React Native rechargent l'app à chaud ; Kotlin évite l'étape de génération et de modification du projet Android, et Android Studio le prend en charge sans plugin.
- **OpenAPI et traductions :** `openapi-generator` produit un client Dart, Kotlin ou TypeScript. Kotlin a les traductions d'office (`strings.xml`), Flutter aussi (`flutter_localizations`) ; React Native demande une bibliothèque en plus.
- **Build et taille :** Kotlin construit le plus vite (3 s) un APK 6 à 7 fois plus petit (7 Mo contre 46 et 53), avec seulement le JDK et le SDK Android. Flutter demande en plus son SDK ; React Native demande Node.js et un `node_modules` en plus de Gradle.
- **Sécurité :** Kotlin n'utilise que les bibliothèques AndroidX de Google, et a accès directement au Keystore d'Android pour les tokens. Flutter ajoute le paquet `http`. React Native installe tout un arbre npm, à surveiller paquet par paquet.

## Décision

**Kotlin + Jetpack Compose**, avec `openapi-generator` pour le client API et les ressources Android (`strings.xml`) pour le français et l'anglais.

## Compromis assumés

- **Deep link à confirmer :** il est déclaré dans le manifeste, mais pas détecté dans l'APK. Avant la S2, Alex le vérifie sur l'émulateur avec `adb shell am start -a android.intent.action.VIEW -d "area://oauth/callback?code=test123"`.
- **Android seulement :** pas d'iOS possible plus tard sans tout réécrire. Acceptable : le sujet ne demande qu'Android.
- **Pas de rechargement à chaud complet** comme avec Flutter ou React Native ; l'aperçu Compose d'Android Studio compense pour les écrans.
- **Pas de langage en commun avec le web**, contrairement à React Native si le web est en React.

## Sécurité

- Tokens rangés dans le Keystore d'Android, jamais en clair dans les préférences.
- Retour d'OAuth avec PKCE : un scheme comme `area://` peut être déclaré par une autre app, le code seul ne doit donc pas suffire.
- HTTP en clair (`usesCleartextTraffic`) seulement pour le serveur local de développement, HTTPS sinon.
- Dépendances Gradle scannées à chaque PR (SEC-DEPS).

## Ce qui ferait changer d'avis

- Si le deep link ne marche pas sur l'émulateur avec Kotlin : Flutter, le seul détecté dans l'APK.
- Si une version iOS devenait nécessaire : Flutter.

## Preuves

- Spikes : `spikes/mobile/flutter/`, `spikes/mobile/kotlin/`, `spikes/mobile/react-native/`.
- Mesures relançables depuis `spikes/mobile/` : `./setup.sh` une fois, puis `./run-spikes.sh` (`--clean` pour un build à froid).
