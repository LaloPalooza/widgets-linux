#!/bin/sh
# Compila la Capa de Lalo para Android y deja el APK en dist/lalo-capa.apk.
# Versión: 0.N, donde N = número de commits que tocan android/ (siempre sube, así Android acepta la actualización).
# Firma: android/firma.properties (fuera de git) → llave propia; sin él se firma con la de depuración (aviso abajo).
set -e
cd "$(dirname "$0")"
: "${ANDROID_HOME:=/opt/android-sdk}"; export ANDROID_HOME
N=$(git rev-list --count HEAD -- . 2>/dev/null || echo 1); N=$((N + 1))
export CAPA_VERSION="0.$N" CAPA_VERSION_CODE="$N"
[ -f firma.properties ] || echo "AVISO: sin firma.properties; el APK sale con la llave de depuración y no se instala encima de uno firmado con la llave propia." >&2
./gradlew -q testDebugUnitTest assembleRelease
mkdir -p ../dist
cp app/build/outputs/apk/release/app-release.apk ../dist/lalo-capa.apk
echo "../dist/lalo-capa.apk versión $CAPA_VERSION ($(du -h ../dist/lalo-capa.apk | cut -f1))"
