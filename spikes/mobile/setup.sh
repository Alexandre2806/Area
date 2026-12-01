#!/usr/bin/env bash
# Génère ce que les outils produisent eux-mêmes (projets Android Flutter et React Native, wrapper Gradle),
# puis ajoute le deep link OAuth aux manifestes. À lancer une seule fois, depuis spikes/mobile.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "=== flutter ==="
cd "$ROOT/flutter"
if [ ! -d android ]; then
    flutter create --platforms android --org com.area --project-name area_spike .
    rm -f test/widget_test.dart                     # test d'exemple, remplacé par test/ping_test.dart
    flutter pub add http
    python3 "$ROOT/patch_manifest.py" android/app/src/main/AndroidManifest.xml
fi

echo "=== kotlin ==="
cd "$ROOT/kotlin"
[ -x gradlew ] || gradle wrapper --gradle-version 8.11.1

echo "=== react-native ==="
cd "$ROOT/react-native"
if [ ! -d android ]; then
    tmp="$(mktemp -d)"
    npx --yes @react-native-community/cli@latest init AreaSpike --directory "$tmp/app" --skip-git-init
    cp -rn "$tmp/app/." .                           # -n : garde App.tsx, src/ et __tests__/ du spike
    rm -rf "$tmp" __tests__/App.test.tsx            # test d'exemple, remplacé par __tests__/ping.test.ts
    python3 "$ROOT/patch_manifest.py" android/app/src/main/AndroidManifest.xml
fi

echo "Prêt : ./run-spikes.sh"
