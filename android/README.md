# Building the Android app

The app is a small web page (`jeu/`) that plays the game with [binjgb](https://github.com/binji/binjgb), inside a
one-file Java shell (`java/`). There is no Gradle and no Android Studio project: one script calls the Android tools in order.

It takes about ten seconds and gives you an APK of about 1 MB, with no ROM inside. On first launch, the app asks for
*Oracle of Ages* (USA) and applies the patch.

## What you need

- **Bash.** On Windows, use Git Bash, which comes with [Git](https://git-scm.com/).
- **A JDK**, version 17. `java`, `javac` and `jar` must be in your `PATH`, or `JAVA_HOME` must be set.
- **The Android SDK**, with these two packages:

  ```bash
  sdkmanager "build-tools;35.0.0" "platforms;android-35"
  ```

  (`sdkmanager.bat` on Windows, or tick them in Android Studio's SDK Manager.)

- **`ANDROID_HOME`**, set to the SDK folder, for example `export ANDROID_HOME='C:\Android\sdk'`.
- **Your own signing key.** Mine is not in this repository. Make yours once, and choose the password:

  ```bash
  printf '%s' 'your-password' > android/cle.txt
  keytool -genkeypair -keystore android/cle.jks -storepass:file android/cle.txt -alias key -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Your Name"
  ```

  Git ignores both files. Keep them safe: without the same key, Android refuses to update an app that is already installed.

## Build it

From the root of the repository:

```bash
bash android/construire.sh public
```

The APK is written to `out/livraisons/`. If the patch isn't on your disk, the script downloads the one from the release.

Your APK is signed with your key, so Android won't install it over the official app. Uninstall the official app first
(this deletes its saves), or give yours another app id, as below.

## Build it for your own patch

Everything can be changed from outside, without editing the code:

```bash
PATCH=seed.bps APP_ID=com.example.gullsrandomizer APP_NAME="Gulls Randomizer" APP_VERSION=1.0 OUT=dist/randomizer.apk \
  bash android/construire.sh public 1
```

| Setting | What it is | Default |
|---|---|---|
| `PATCH` | the BPS patch to put in the app | the patch of the release |
| `APP_ID` | the app's id: with its own, your app installs next to the official one | `fr.soaresden.gullsoflife` |
| `APP_NAME` | the name under the icon | Gulls of Life |
| `APP_VERSION` | the version people see | the game's (the `VERSION` file) |
| `OUT` | the APK to write | in `out/livraisons/` |
| `KEYSTORE`, `KEYSTORE_PASS_FILE` | your key, and the file that holds its password | `android/cle.jks`, `android/cle.txt` |
| last number (`1` here) | the version code: Android only updates to the same number or a higher one | from the version: 1.0.5 gives 10005 |

Good to know for a randomizer:

- **Any BPS patch works**, as long as it is made from *Oracle of Ages* (USA, CRC32 `3800a387`). The app reads the expected
  result in the patch itself, so there is no checksum to change in the code.
- **Give each seed its own ROM checksum** (bytes `0x14E` and `0x14F` of the header). The four save slots use it to tell two
  games apart. If it doesn't change, a slot saved in one seed can be loaded in another.
- **The game's own save file is shared** by every seed installed under the same app id. After installing a new seed, start a
  new file in the game, or clear the app's data in Android first.
- **Your app doesn't look for updates.** The official app asks GitHub whether a newer version of *Gulls of Life* is out and
  downloads its patch (`jeu/maj.js`). It only does so when `assets/jeu/version.txt` exists, and the script leaves that file
  out as soon as you set `PATCH` or `APP_ID`.
- **`construire.sh prive`** puts a whole ROM in the app (`ROM=game.gbc`). Never share that one.

## A new seed without rebuilding

From one seed to the next, only `assets/jeu/gulls.bps` changes. Build the app once, then swap that file. This needs Java,
`zipalign` and `apksigner`, but not `aapt2`, `javac` or the Android platform.

```python
import zipfile

with zipfile.ZipFile("base.apk") as base, zipfile.ZipFile("unaligned.apk", "w") as out:
    for item in base.infolist():
        if item.filename.startswith("META-INF/") or item.filename == "assets/jeu/gulls.bps":
            continue
        out.writestr(item, base.read(item))      # same compression as before
    out.write("seed.bps", "assets/jeu/gulls.bps", zipfile.ZIP_DEFLATED)
```

Then align and sign, always in this order:

```bash
BT="$ANDROID_HOME/build-tools/35.0.0"
"$BT/zipalign" -f 4 unaligned.apk aligned.apk
java -jar "$BT/lib/apksigner.jar" sign --ks cle.jks --ks-pass file:cle.txt --v4-signing-enabled false --out seed.apk aligned.apk
```

## The same build, command by command

This is what the script does, if you want to write it in another language. Run it from the `android/` folder.

```bash
BT="$ANDROID_HOME/build-tools/35.0.0"
JAR="$ANDROID_HOME/platforms/android-35/android.jar"
mkdir -p work/assets work/classes work/dex

# 1. The page that plays the game, with the patch next to it
cp -r jeu work/assets/jeu
cp ../seed.bps work/assets/jeu/gulls.bps

# 2. The icon, the theme and the manifest: an APK with no code yet
"$BT/aapt2" compile --dir res -o work/res.zip
"$BT/aapt2" link -o work/app.apk -I "$JAR" --manifest AndroidManifest.xml \
  --rename-manifest-package com.example.gullsrandomizer --min-sdk-version 26 --target-sdk-version 35 \
  --version-code 1 --version-name 1.0 work/res.zip

# 3. The Java shell, turned into Android code
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$JAR" -d work/classes java/fr/soaresden/gullsoflife/Jeu.java
jar cf work/classes.jar -C work/classes .
java -cp "$BT/lib/d8.jar" com.android.tools.r8.D8 --release --min-api 26 --lib "$JAR" --output work/dex work/classes.jar

# 4. The page and the code go into the APK
jar uf0 work/app.apk -C work assets/jeu -C work/dex classes.dex

# 5. Align, then sign: signing has to come last
"$BT/zipalign" -f 4 work/app.apk work/aligned.apk
java -jar "$BT/lib/apksigner.jar" sign --ks cle.jks --ks-pass file:cle.txt --v4-signing-enabled false --out work/signed.apk work/aligned.apk
```

- In step 4, use `jar` or Python's `zipfile`, not the `-A` option of `aapt2`: on Windows it writes file names with
  backslashes, and Android can't find them.
- Keep `emulateur/LICENSE-binjgb.txt` and `LICENSE-police.txt` in the app: they are the licenses of the emulator and of the font.

To try the APK on a phone with USB debugging on: `adb install -r work/signed.apk`.
