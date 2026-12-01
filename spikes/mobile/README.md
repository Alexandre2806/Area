# Spikes mobile

Flutter, Kotlin (Jetpack Compose) et React Native font la même chose :

1. Un écran avec un champ « Adresse du serveur » et un bouton « Tester la connexion ».
2. Le bouton appelle `GET <adresse>/ping` (5 s maximum) et affiche : connecté, adresse invalide, réponse inattendue ou serveur injoignable.
3. Les mêmes 4 tests automatiques sur cet appel (client HTTP simulé).
4. Un APK de release construit en une commande.
5. TalkBack : le champ a un libellé, et le résultat est annoncé dès qu'il change (live region).
6. Retour d'OAuth : l'app s'ouvre sur `area://oauth/callback?code=…` et affiche le code reçu.

## Installer (Ubuntu)

```bash
cd spikes/mobile
./install-deps.sh          # JDK 17, SDK Android, Gradle, Flutter, Node.js 22 (6 à 8 Go, demande sudo)
source ~/.bashrc           # ou ouvrir un nouveau terminal
```

Le script saute ce qui est déjà installé, et finit par `flutter doctor` : aucun problème ne doit être signalé sur Android.

## Lancer

```bash
cd spikes/mobile
./setup.sh                 # une seule fois : génère les projets Android Flutter et React Native
./run-spikes.sh            # tests + APK + durée, taille, deep link pour les 3
./run-spikes.sh --clean    # build à froid
```

Sur un téléphone branché en USB (débogage USB activé, visible dans `adb devices`) :

```bash
cd flutter && flutter run
cd kotlin && ./gradlew installDebug
cd react-native && npx react-native run-android
```

- Adresse du serveur : depuis l'émulateur `http://10.0.2.2:8080` ; depuis un téléphone, l'IP du PC (ex. `http://192.168.1.20:8080`). Serveur : `spikes/backend/fastapi`.
- Tester le deep link : `adb shell am start -a android.intent.action.VIEW -d "area://oauth/callback?code=test123"`.
- Tester TalkBack : l'activer dans les réglages d'accessibilité du téléphone, puis parcourir l'écran.
