#!/bin/bash
# Fabrique l'appli Android. Step-by-step guide in English: android/README.md
#   bash android/construire.sh public [numéro] [-essai]   sans le jeu : l'appli demande la ROM d'Oracle of Ages (USA)
#                                                         et applique le patch (no game inside: this one can be shared)
#   bash android/construire.sh prive  [numéro] [-essai]   le jeu est déjà dedans : jamais en ligne, il contient une
#                                                         ROM complète (whole ROM inside: never share it)
# La version est celle du jeu (le fichier VERSION). numéro : celui qu'Android compare, toujours plus grand ; tiré de la
# version si on n'en donne pas (1.0.5 -> 10005).   -essai : pour la mise au point
# Réglages (settings) : ANDROID_HOME  PATCH  ROM  APP_ID  APP_NAME  APP_VERSION  KEYSTORE  KEYSTORE_PASS_FILE  OUT
# La clé doit rester la même : sans elle, Android refuse les mises à jour (elle n'est pas sur GitHub).
set -e
arret() { echo "$1" >&2; echo "(guide: android/README.md)" >&2; exit 1; }
absolu() { case "$1" in ''|/*|[A-Za-z]:*) printf '%s' "$1";; *) printf '%s/%s' "$PWD" "$1";; esac; }
for v in PATCH ROM KEYSTORE KEYSTORE_PASS_FILE OUT; do printf -v "$v" '%s' "$(absolu "${!v}")"; done
cd "$(dirname "$0")"
# (sous Windows, les outils Android veulent des chemins C:/… ; ailleurs, on ne touche à rien)
chemin() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else printf '%s' "$1"; fi; }

SORTE="$1"; ESSAI="$3"; VERSION="${APP_VERSION:-$(tr -d '[:space:]' < ../VERSION)}"
NUMERO="${2:-$(printf '%s' "$VERSION" | awk -F. '{ print $1 * 10000 + $2 * 100 + $3 }')}"
A_NOUS=oui; [ -z "$PATCH$APP_ID" ] || A_NOUS=   # un autre jeu, une autre appli : pas nos mises à jour
[ "$SORTE" = private ] && SORTE=prive
[ "$SORTE" = prive ] || [ "$SORTE" = public ] || arret "Usage: bash android/construire.sh public|prive [version code]"
case "$NUMERO" in *[!0-9]*) arret "Le numéro doit être un nombre / the version code must be a number: $NUMERO";; esac

# Les outils
SDK="${ANDROID_HOME:-/d/Android/sdk}"; command -v cygpath >/dev/null && SDK="$(cygpath -u "$SDK")"
BT="$SDK/build-tools/35.0.0"; JAR="$SDK/platforms/android-35/android.jar"
[ -d "$BT" ] && [ -f "$JAR" ] || arret "SDK Android incomplet / Android SDK not found or incomplete in $SDK: build-tools;35.0.0 and platforms;android-35 are needed (set ANDROID_HOME)"
if [ -n "$JAVA_HOME" ]; then J="$JAVA_HOME"; command -v cygpath >/dev/null && J="$(cygpath -u "$J")"; PATH="$J/bin:$PATH"; fi
for o in java javac jar; do command -v $o >/dev/null || arret "Il manque $o / $o not found: install a JDK (17 or later)"; done

# La clé
KEYSTORE="${KEYSTORE:-$PWD/cle.jks}"; KEYSTORE_PASS_FILE="${KEYSTORE_PASS_FILE:-$PWD/cle.txt}"
[ -f "$KEYSTORE" ] && [ -f "$KEYSTORE_PASS_FILE" ] || arret "Pas de clé de signature / no signing key: $KEYSTORE + $KEYSTORE_PASS_FILE. Make your own, once."

T="$(mktemp -d)"; W="$(chemin "$T")"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T/assets" "$T/cls" "$T/dex"

# La page du jeu, avec le patch ou la ROM
cp -r jeu "$T/assets/jeu"
rm -f "$T/assets/jeu/jeu.gbc" "$T/assets/jeu/gulls.bps"
if [ "$SORTE" = prive ]; then
  ROM="${ROM:-$PWD/../out/gulls_of_life.gbc}"
  [ -f "$ROM" ] || arret "Pas de ROM / ROM not found: $ROM"
  cp "$ROM" "$T/assets/jeu/jeu.gbc"
else
  if [ -z "$PATCH" ]; then
    PATCH="$PWD/../out/livraisons/romhacking-v$VERSION/gulls_of_life.bps"
    if [ ! -f "$PATCH" ]; then                    # pas fabriqué ici : celui de la version publiée
      # (VERSION est peut-être la prochaine, pas encore publiée : la dernière, alors)
      SITE="https://github.com/soaresden/ZeldaGullsOfLife/releases"; PATCH="$T/gulls.bps"
      curl -fsSL -o "$PATCH" "$SITE/download/v$VERSION/gulls_of_life.bps" || curl -fsSL -o "$PATCH" "$SITE/latest/download/gulls_of_life.bps" \
        || arret "Patch introuvable / could not download the patch"
    fi
  fi
  [ -f "$PATCH" ] && [ "$(head -c 4 "$PATCH")" = BPS1 ] || arret "Pas un patch BPS / not a BPS patch: $PATCH"
  cp "$PATCH" "$T/assets/jeu/gulls.bps"
fi

# La version : l'appli demande à GitHub s'il y en a une plus récente (jeu/maj.js). Sans ce fichier, elle ne demande rien.
rm -f "$T/assets/jeu/version.txt"
[ -z "$A_NOUS" ] || printf '%s' "$VERSION" > "$T/assets/jeu/version.txt"

# Le nom affiché
if [ -n "$APP_NAME" ]; then
  N="$(printf '%s' "$APP_NAME" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/"/\&quot;/g; s/[\\&|]/\\&/g')"
  sed "s|android:label=\"[^\"]*\"|android:label=\"$N\"|" AndroidManifest.xml > "$T/AndroidManifest.xml"
else cp AndroidManifest.xml "$T/"; fi

"$BT/aapt2" compile --dir res -o "$W/res.zip"
"$BT/aapt2" link ${ESSAI:+--debug-mode} ${APP_ID:+--rename-manifest-package "$APP_ID"} -o "$W/a.apk" -I "$(chemin "$JAR")" --manifest "$W/AndroidManifest.xml" \
  --min-sdk-version 26 --target-sdk-version 35 --version-code "$NUMERO" --version-name "$VERSION" "$W/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -Xlint:-deprecation -nowarn -bootclasspath "$(chemin "$JAR")" -d "$W/cls" java/fr/soaresden/gullsoflife/Jeu.java
jar cf "$W/cls.jar" -C "$W/cls" .
java -cp "$(chemin "$BT/lib/d8.jar")" com.android.tools.r8.D8 --release --min-api 26 --lib "$(chemin "$JAR")" --output "$W/dex" "$W/cls.jar"
# (par jar : sous Windows, aapt2 écrit des chemins avec des \ qu'Android ne sait pas lire)
jar uf0 "$W/a.apk" -C "$W" assets/jeu -C "$W/dex" classes.dex
NOM=android; [ "$SORTE" = prive ] && NOM=PRIVE   # le nom dit lequel ne doit jamais sortir d'ici
OUT="${OUT:-$PWD/../out/livraisons/GullsOfLife-v$VERSION-$NOM$ESSAI.apk}"
mkdir -p "$(dirname "$OUT")"
"$BT/zipalign" -f 4 "$W/a.apk" "$W/b.apk"
java -jar "$(chemin "$BT/lib/apksigner.jar")" sign --ks "$(chemin "$KEYSTORE")" --ks-pass "file:$(chemin "$KEYSTORE_PASS_FILE")" --v4-signing-enabled false --out "$(chemin "$OUT")" "$W/b.apk"
java -jar "$(chemin "$BT/lib/apksigner.jar")" verify --verbose "$(chemin "$OUT")" | head -4
ls -l "$OUT"
