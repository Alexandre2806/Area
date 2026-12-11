# Installe le SDK Android
FROM eclipse-temurin:21-jdk-noble AS sdk
ARG CMDLINE_TOOLS=commandlinetools-linux-17093898_latest.zip
ARG CMDLINE_TOOLS_SHA1=004febf4fc1c08a429c3a8bb9811ce5b48c69652
ENV ANDROID_HOME=/opt/android-sdk
ENV PATH=$PATH:$ANDROID_HOME/cmdline-tools/latest/bin
RUN apt-get update \
    && apt-get install -y --no-install-recommends unzip \
    && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /tmp/tools.zip "https://dl.google.com/android/repository/$CMDLINE_TOOLS" \
    && echo "$CMDLINE_TOOLS_SHA1  /tmp/tools.zip" | sha1sum -c - \
    && mkdir -p "$ANDROID_HOME/cmdline-tools" \
    && unzip -q /tmp/tools.zip -d "$ANDROID_HOME/cmdline-tools" \
    && mv "$ANDROID_HOME/cmdline-tools/cmdline-tools" "$ANDROID_HOME/cmdline-tools/latest" \
    && rm /tmp/tools.zip
RUN yes | sdkmanager --licenses > /dev/null \
    && sdkmanager "platforms;android-37.2" "build-tools;37.0.0"

# Construit l'APK
FROM sdk AS build
WORKDIR /app
COPY . .
RUN ./gradlew --no-daemon assembleDebug

# Copie l'APK dans le volume
FROM busybox:1.37
COPY --from=build /app/app/build/outputs/apk/debug/app-debug.apk /client.apk
CMD ["cp", "/client.apk", "/apk/client.apk"]
