#!/bin/sh
# Cuatro APK de PRUEBA (llave y lista de prueba; nunca se publican): 900, 901 buena, 902 se cierra al abrir, 903 la arregla.
#   compilar.sh SALIDA    (modifica el código: correr solo en una copia, como hace GitHub Actions)
set -e
cd "$(dirname "$0")/.."
S=$1; mkdir -p "$S"
openssl genrsa -out "$S/k.pem" 4096 2>/dev/null
MOD=$(openssl rsa -in "$S/k.pem" -noout -modulus | cut -d= -f2)
F=app/src/main/java/mx/lalo/capa/Novedades.kt
python3 - "$F" "$MOD" <<'P'
import re, sys
s = open(sys.argv[1]).read()
open(sys.argv[1], "w").write(re.sub(r'val LLAVE = BigInteger\(.*?, 16\)', f'val LLAVE = BigInteger("{sys.argv[2]}", 16)', s, flags=re.S))
P
keytool -genkeypair -keystore "$S/p.jks" -storepass prueba -keypass prueba -alias p -keyalg RSA -dname CN=prueba 2>/dev/null
printf 'archivo=%s\nalias=p\nclave=prueba\n' "$S/p.jks" > firma.properties
export CAPA_NOVEDADES=http://10.0.2.2:8124/novedades.json
for v in 900 901 902 903; do
    [ $v = 902 ] && cp app/src/main/java/mx/lalo/capa/Capa.kt "$S/Capa.kt" && sed -i 's/^        Ajustes.iniciar(this)$/&\n        if (packageName != "") throw RuntimeException("rota a propósito")/' app/src/main/java/mx/lalo/capa/Capa.kt
    [ $v = 903 ] && cp "$S/Capa.kt" app/src/main/java/mx/lalo/capa/Capa.kt
    CAPA_VERSION=0.$v CAPA_VERSION_CODE=$v ./gradlew -q assembleRelease
    cp app/build/outputs/apk/release/app-release.apk "$S/$v.apk"
done
