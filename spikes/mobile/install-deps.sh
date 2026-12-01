#!/usr/bin/env bash
# Installe tout ce qu'il faut pour les 3 spikes mobiles (Ubuntu) : JDK 17, SDK Android, Gradle, Flutter, Node.js 22.
# Ce qui est déjà installé est sauté : le script peut être relancé sans risque.
#
# Usage, depuis spikes/mobile :
#   ./install-deps.sh
#   source ~/.zshrc      # ou ouvrir un nouveau terminal
#   ./setup.sh && ./run-spikes.sh
#
# Place nécessaire : environ 6 à 8 Go. Demande le mot de passe sudo.
set -eo pipefail

ANDROID_HOME="$HOME/Android/Sdk"
CMDLINE_TOOLS_URL="https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip"
GRADLE_VERSION="8.11.1"

has() { command -v "$1" >/dev/null 2>&1; }
add_to_zshrc() { grep -qxF "$1" ~/.zshrc || echo "$1" >> ~/.zshrc; }

echo "=== Paquets de base + JDK 17 ==="
sudo apt-get update -q
sudo apt-get install -y -q openjdk-17-jdk unzip zip curl git python3

echo "=== SDK Android ==="
if [ ! -x "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" ]; then
    mkdir -p "$ANDROID_HOME/cmdline-tools"
    tmp="$(mktemp -d)"
    curl -fsSLo "$tmp/tools.zip" "$CMDLINE_TOOLS_URL"
    unzip -q "$tmp/tools.zip" -d "$tmp"
    mv "$tmp/cmdline-tools" "$ANDROID_HOME/cmdline-tools/latest"
    rm -rf "$tmp"
fi
add_to_zshrc 'export ANDROID_HOME=$HOME/Android/Sdk'
add_to_zshrc 'export PATH=$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH'
export ANDROID_HOME PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
yes | sdkmanager --licenses >/dev/null || true
sdkmanager "platform-tools" "platforms;android-35" "build-tools;35.0.0"

echo "=== Gradle $GRADLE_VERSION (wrapper du spike Kotlin) ==="
if [ ! -d "$HOME/.sdkman" ]; then
    curl -s "https://get.sdkman.io?rcupdate=true" | bash
fi
set +e   # les scripts de SDKMAN ne supportent pas set -e
source "$HOME/.sdkman/bin/sdkman-init.sh"
sdk install gradle "$GRADLE_VERSION" </dev/null
set -e

echo "=== Flutter ==="
has flutter || sudo snap install flutter --classic
flutter config --android-sdk "$ANDROID_HOME" >/dev/null
yes | flutter doctor --android-licenses >/dev/null || true

echo "=== Node.js 22 (React Native) ==="
if ! has node || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 20 ]; then
    curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
    sudo apt-get install -y -q nodejs
fi

echo
echo "=== Vérification ==="
java -version 2>&1 | head -1
sdkmanager --version
gradle --version | grep Gradle
node --version
flutter doctor

echo
echo "Fini. Ouvre un nouveau terminal (ou : source ~/.zshrc), puis : ./setup.sh && ./run-spikes.sh"
