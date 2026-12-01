#!/usr/bin/env bash
# Pour chaque spike mobile : passe les tests, construit l'APK de release (signé avec la clé de debug),
# mesure la durée et la taille, et vérifie que l'APK déclare le deep link area://oauth/callback.
#
# Usage, depuis spikes/mobile (après ./setup.sh) :
#   ./run-spikes.sh                  # les 3 spikes
#   ./run-spikes.sh flutter          # un seul (flutter, kotlin ou react-native)
#   ./run-spikes.sh --clean          # build à froid : efface d'abord les builds précédents
set -uo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SPIKES=(); CLEAN=0
for arg in "$@"; do
    case "$arg" in
        flutter|kotlin|react-native) SPIKES+=("$arg") ;;
        --clean) CLEAN=1 ;;
        *) echo "Argument inconnu : $arg"; exit 2 ;;
    esac
done
[ ${#SPIKES[@]} -eq 0 ] && SPIKES=(flutter kotlin react-native)
[ -z "${ANDROID_HOME:-}" ] && { echo "ANDROID_HOME n'est pas défini (voir README.md)"; exit 1; }
AAPT2="$(ls "$ANDROID_HOME"/build-tools/*/aapt2 2>/dev/null | tail -1)"

SUMMARY=()
for spike in "${SPIKES[@]}"; do
    echo
    echo "=== $spike ==="
    cd "$ROOT/$spike" || continue
    start=$SECONDS; status="OK"
    case "$spike" in
        flutter)
            [ $CLEAN -eq 1 ] && flutter clean >/dev/null
            flutter test || status="ECHEC (tests)"
            [ "$status" = OK ] && { flutter build apk --release || status="ECHEC (build)"; }
            apk=build/app/outputs/flutter-apk/app-release.apk ;;
        kotlin)
            [ $CLEAN -eq 1 ] && ./gradlew -q clean
            ./gradlew -q testReleaseUnitTest || status="ECHEC (tests)"
            [ "$status" = OK ] && { ./gradlew -q assembleRelease || status="ECHEC (build)"; }
            apk=app/build/outputs/apk/release/app-release.apk ;;
        react-native)
            [ $CLEAN -eq 1 ] && (cd android && ./gradlew -q clean)
            npx jest || status="ECHEC (tests)"
            [ "$status" = OK ] && { (cd android && ./gradlew -q assembleRelease) || status="ECHEC (build)"; }
            apk=android/app/build/outputs/apk/release/app-release.apk ;;
    esac
    duration=$((SECONDS - start))

    size="-"; deeplink="-"
    if [ "$status" = OK ] && [ -f "$apk" ]; then
        size="$(du -m "$apk" | cut -f1) Mo"
        if "$AAPT2" dump xmltree --file AndroidManifest.xml "$apk" | grep -q 'android:scheme.*"area"'; then
            deeplink="oui"; else deeplink="non"; fi
    fi
    echo "  $status en $duration s · APK : $size · deep link déclaré : $deeplink"
    SUMMARY+=("$spike|$status|$duration s|$size|$deeplink")
done

echo
echo "=== Bilan ==="
printf "%-14s %-18s %-8s %-8s %s\n" "Spike" "Tests + build" "Durée" "APK" "Deep link"
for line in "${SUMMARY[@]}"; do
    IFS='|' read -r a b c d e <<<"$line"
    printf "%-14s %-18s %-8s %-8s %s\n" "$a" "$b" "$c" "$d" "$e"
done
