# Mountain Goat Mountain Revived

## Download and install on Android

**[Download the APK](https://github.com/SiddSynth/mountain-goat-mountain-revived/releases/download/v1.4.6-revived/Mountain-Goat-Mountain-Revived.apk)** · v1.4.6 · 53 MB

1. Tap the download link on your phone.
2. Open `Mountain-Goat-Mountain-Revived.apk` from **Downloads** and tap **Install**.
3. Launch **Goat**. If Google Play Games opens a sign-in or upgrade screen, tap **Cancel** or use **Back** to return to the game.

The build requires 32-bit ARM support on phones. If you already have the publisher-signed copy installed, preserve any saves you need before switching. The two builds use different signing keys, so Android requires a clean install. Uninstalling the old copy removes its local data. [Release notes and SHA-256](https://github.com/SiddSynth/mountain-goat-mountain-revived/releases/tag/v1.4.6-revived)

Mountain Goat Mountain 1.4.6 runs again on my Samsung Galaxy F54 5G. This repository contains the local build and verification tools I used to restore it. The compatibility change raises the app’s target API from 23 to 24 and leaves the original 32-bit Unity runtime and game data in place.

**Project Resurrection · 30 Days of Curiosity, Day 17/30**

Siddharth Sharma

## Why Android rejected the original

The original APK declares `targetSdkVersion=23`. Android 15 raised its minimum installable target to API 24, and the Android 16 emulator returned `INSTALL_FAILED_DEPRECATED_SDK_VERSION` for this exact APK. The same emulator accepted the rebuilt APK through ordinary `adb install`. [Android Developers](https://developer.android.com/about/versions/15/behavior-changes-all#minimum-target-api-level)

The CPU requirement is independent. The game uses Unity 4.6.6f2 with Mono. The APK’s native libraries contain 32-bit ARMv7 and x86 code. A 64-bit-only Android 16 image accepted neither ABI and returned `INSTALL_FAILED_NO_MATCHING_ABIS`. [Android ABI documentation](https://developer.android.com/ndk/guides/abis)

![Evidence viewer showing the recorded Android 16 install results and APK verification output](docs/evidence/install-comparison.png)

The evidence viewer shows excerpts from the recorded ADB session and a fresh rebuild, with local file paths omitted.

<details>
<summary>Android 16 system screenshot after successful install</summary>

![Android 16 older-app notice shown when first launching Goat](docs/evidence/android-16-legacy-notice.png)

</details>

| Property | Original | Restored |
| --- | --- | --- |
| Package and version | `com.zynga.mountaingoat` 1.4.6 (33) | `com.zynga.mountaingoat` 1.4.6 (33) |
| Minimum API | 10 | 10 |
| Target API | 23 | 24 |
| Native ABIs | `armeabi-v7a`, `x86` | `armeabi-v7a`, `x86` |
| Android 16 on a compatible ABI | Installer rejects the target API | Installs and reaches offline gameplay |
| Signing | Publisher signature | Local signing key, APK Signature Schemes v1, v2 and v3 |

## What the build does

```mermaid
flowchart LR
    A[Local original APK] --> B[Verify source hash and signature]
    B --> C[Change binary manifest target to 24]
    C --> D[Align archive with zipalign]
    D --> E[Sign with a local key]
    E --> F[Verify payloads, alignment and signatures]
```

`tools/patch_apk.py` locates the typed target SDK attribute (`0x01010270`) through the binary XML resource map. In this release the value begins at byte 8244 of `AndroidManifest.xml`. It changes `17 00 00 00` to `18 00 00 00` in hexadecimal. The script rebuilds the ZIP without the old signature metadata and checks the exact expected manifest bytes. All 1,960 other payload entries keep the same bytes and ZIP compression method, including DEX, managed assemblies, resources and native libraries.

`tools/restore.py` checks the original’s SHA-256 and publisher signature, runs the patch, uses `zipalign -P 16 -f 4`, signs with `apksigner`, and verifies the signed result before writing the output. The original native ELF load segments retain their 4 KiB alignment. ZIP alignment does not alter that property. [zipalign](https://developer.android.com/tools/zipalign) · [apksigner](https://developer.android.com/tools/apksigner)

Tools used for analysis and testing include Python and its ZIP/struct modules, Android SDK Build Tools 35.0.0, AAPT, JADX, ADB, the Android Emulator, JDK 21, scrcpy, and FFmpeg. The rebuild uses Python and the SDK Build Tools with a JDK. The decompiler and emulator are unnecessary for the build itself.

## Reproduce locally

You need Python 3.11 or newer, a JDK on `PATH`, Android SDK Build Tools 35.0.0 or newer, and the original APK obtained separately. Add SDK Platform Tools to `PATH` for ADB. Run these examples from the repository root. Substitute the actual path to your SDK Build Tools directory.

```text
Original SHA-256
2454eea3dfbaa2eff1ee7542b6ba4927256ca83949cde764d2d8433d362bce10
```

```sh
python tools/restore.py inspect path/to/original.apk
keytool -genkeypair -storetype PKCS12 -keystore path/to/local-signing.p12 -alias goat-local -keyalg RSA -keysize 3072 -sigalg SHA256withRSA -validity 7300 -dname "CN=Local Compatibility Build"
python tools/restore.py build path/to/original.apk build/Mountain-Goat-Mountain-Modern.apk --build-tools path/to/android-sdk/build-tools/35.0.0 --keystore path/to/local-signing.p12
python tools/restore.py verify path/to/original.apk build/Mountain-Goat-Mountain-Modern.apk --build-tools path/to/android-sdk/build-tools/35.0.0
```

Use the same local key for future rebuilds you intend to install as updates to your local copy. The script prompts for its password or reads `RESURRECTION_KEYSTORE_PASSWORD` for automation. A build signed with another key will have a different APK digest. The payload verification compares the meaningful changes independently of that digest.

## Verified results and limits

- **Galaxy F54 5G:** I installed the restored APK and confirmed that the game runs on my phone. The handset’s Android build number and ADB logs were outside the recorded test session.
- **Android 16, x86 emulator:** Verified offline rendering, touch, audio output, pause and resume, and a 120-coin balance across three cold starts.
- **Android 16, translated ARMv7:** The emulator selected `armeabi-v7a` through Google’s native bridge. Gameplay, touch, pause and resume, and the saved 120-coin balance were observed.
- **Android 11, x86 emulator:** Both builds installed cleanly and reached Unity’s gameplay state with no active default network.
- **64-bit-only Android:** Direct installation failed. In a separate nested-translation experiment, Armbat got the original to Unity’s `Gameplay` state, while a clipped Google Play services prompt prevented a playability check. Physical ARM64-only phones remain untested.

See [validation details and reproduction checks](docs/validation.md) for emulator profiles and test boundaries. Online services and long-term progression are outside the verified scope.

## Attribution

Zynga developed the original **Mountain Goat Mountain**. The game, artwork, audio, trademarks and proprietary code belong to their respective owners. Project Resurrection is an independent compatibility project. GitHub Releases hosts the compatibility APK. To reproduce the build locally, supply your own original APK.
