# Validation record

## Environments and evidence

| Test environment | Profile | Outcome |
| --- | --- | --- |
| Samsung Galaxy F54 5G | Physical handset | The owner confirmed installation and play after the emulator tests. No handset build fingerprint or ADB log was recorded. |
| Android 16 (API 36) | Android TV, x86, image revision 4, 4 KiB pages | The original failed with `INSTALL_FAILED_DEPRECATED_SDK_VERSION`. The restored build installed and passed the local gameplay checks below. |
| Android 16 (API 36) | Same emulator, `adb install -r --abi armeabi-v7a` | `dumpsys package` showed `primaryCpuAbi=armeabi-v7a`. Google’s `libndk_translation.so` ran the ARM guest. It loaded the existing 120-coin balance, and touch and pause/resume worked. |
| Android 16 (API 36) | Google TV x86_64 with `x86_64,arm64-v8a` and an empty 32-bit ABI list | The restored build failed with `INSTALL_FAILED_NO_MATCHING_ABIS` on a standard install. |
| Android 11 (API 30) | Google APIs phone image, x86, revision 16 | Both builds installed cleanly and reached Unity’s `Gameplay` state. There was no active default network. Installing the locally signed build over the publisher-signed one failed with `INSTALL_FAILED_UPDATE_INCOMPATIBLE`. |

The Android 16 local gameplay check covered a clean install, cold launch, left/right touch input, drawn 3D frames, a non-silent stereo audio capture from an active game session, pause and resume, and return from Home. The per-app firewall denied the game’s network access. A tutorial chest granted 120 coins, and the balance remained 120 after three cold starts. The crash buffer stayed empty during these checks. Legacy service requests failed offline, and one handled economy-initialization error appeared in the logs. The local play tested here proceeded.

## Repeating the emulator check

Use a disposable AVD and verify its available ABI before installing. Start with `adb install original.apk` and then try the locally built APK. Use a fresh AVD for each clean install if the original installs successfully. For the translated ARM test, use a system image that advertises `armeabi-v7a` and confirm that Android chose the intended ABI.

```sh
adb -s EMULATOR_SERIAL shell getprop ro.product.cpu.abilist
adb -s EMULATOR_SERIAL install build/Mountain-Goat-Mountain-Modern.apk
adb -s EMULATOR_SERIAL shell dumpsys package com.zynga.mountaingoat
adb -s EMULATOR_SERIAL shell am start -W -n com.zynga.mountaingoat/com.zynga.ZyngaUnityActivity.ZyngaUnityActivity
adb -s EMULATOR_SERIAL logcat -b crash -d
```

Confirm the emulator has no active network or block the game’s network traffic before offline play. Airplane mode alone can leave virtual Ethernet connected. On the tested Android TV AVD, the `cmd connectivity` debug firewall controls denied networking for the game package. These were emulator-only settings. Dismiss any first-launch system notice or optional Google Play Games screen, play a run, earn a reward, force-stop the package and launch again. Compare the coin balance before and after. Use an emulator screen capture and a game audio capture for rendering and sound evidence.

## ARM64 boundaries

The original provides `libunity.so`, `libmono.so`, `libmain.so` and `libgpg.so` for both 32-bit ABIs. The package supplies neither a matching AArch64 Unity and Mono runtime nor the original Unity project and native source. The manifest patch leaves the ELF binaries unchanged.

Armbat 0.2.1 ran the ARMv7 game to Unity’s `Gameplay` state after almost six minutes inside the 64-bit-only emulator. Portrait mode and **Own window** off let scene loading proceed. A clipped Google Play services prompt stayed in front, so controls were unverified in that setup. This nested test translated ARMv7 to ARM64 in Armbat and ARM64 to x86-64 in the host emulator. [Armbat documentation](https://f-droid.org/en/packages/dev.armbat/)

The runtime tests used 4 KiB pages. Physical ARM64-only devices, 16 KiB runtime compatibility, server features, and full long-term progression were outside the verified scope.
