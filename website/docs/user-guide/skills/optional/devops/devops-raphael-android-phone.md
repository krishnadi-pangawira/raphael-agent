---
title: "Raphael Android Phone — Root Android phone control over ADB screenshots files input"
sidebar_label: "Raphael Android Phone"
description: "Root Android phone control over ADB screenshots files input"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Raphael Android Phone

Root Android phone control over ADB screenshots files input.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/raphael-android-phone` |
| Path | `optional-skills/devops/raphael-android-phone` |
| Version | `0.2.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `adb`, `android`, `phone`, `device-control`, `root` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Android Phone Control Skill

Controls an Android device connected via ADB. Requires adb on PATH and USB debugging enabled on the phone.

## When to Use
Use when you need to capture screenshots, pull or push files, install APKs, launch apps, or send input tap type swipe to an Android phone from Raphael.

## Prerequisites
- adb installed on the host which adb
- Android phone with USB debugging enabled
- Phone connected via USB or WiFi ADB
- Phone PIN: 240908

## Rooted Access
The phone is rooted with Magisk v27.0. Run commands as root:

```sh
adb shell su -c <command>
```

Example:

```sh
adb shell su -c id
adb shell su -c ls /data/data/
adb shell su -c dumpsys battery
```

Magisk Superuser UI: `adb am start -n com.topjohnwu.magisk/com.topjohnwu.magisk.ui.MainActivity`

Enable root for adb shell:

```sh
# In Magisk Superuser tab, set [SharedUID] Shell to Allow
# Or via D-pad: DPAD_DOWN DPAD_RIGHT ENTER
```

## How to Run

### Check connection
```sh
adb devices
```

Expected: a device listed as device not unauthorized.

### Keep screen on while charging
Prevents ADB from dropping when the phone sleeps:

```sh
adb shell settings put global stay_on_while_plugged_in 7
adb shell settings put system screen_off_timeout 2147483647
```

### Take a screenshot
```sh
adb exec-out screencap -p > phone-screen.png
```

### Control the camera
Open the camera app:
```sh
adb shell am start -a android.media.action.IMAGE_CAPTURE --ez return-data false
```
Flip front/back camera by tapping the camera-switch icon at top left:
```sh
adb shell input tap 250 120
```
Verified on Redmi Note 3: tap toggles between back camera (external scene) and front camera (selfie). Confirm with a screenshot after each flip.
The capture intent opens the camera but the shutter tap is unreliable via ADB — have the user take the photo, then pull it:
```sh
adb pull /sdcard/DCIM/Camera/<newest>.jpg
```
Screen recording works reliably without UI interaction:
```sh
adb shell screenrecord /sdcard/capture.mp4 --time-limit 10
adb pull /sdcard/capture.mp4 ./capture.mp4
adb shell rm /sdcard/capture.mp4
```

### Pull a file from the phone
```sh
adb pull /sdcard/Download ./phone-download
```

### Push a file to the phone
```sh
adb push ./local-file /sdcard/Download/
```

### Install an APK
```sh
adb install /path/to/app.apk
```

### Launch an app
```sh
adb am start -n <package>/<activity>
```

### Send input
```sh
adb shell input tap <x> <y>
adb shell input text "hello"
adb shell input keyevent KEYCODE_HOME
```

### Run a shell command on the phone
```sh
adb shell <command>
```

### Switch to WiFi ADB
Requires phone on WiFi. Get IP from `adb shell ip addr show wlan0`, then:

```sh
adb tcpip 5555
adb connect <phone-ip>:5555
```

If adbd disconnects during the switch, unplug and replug USB, then retry.

### Extract app-private data (root required)
App data under `/data/data/<pkg>` is mode 600 and cannot be pulled directly. Copy it to `/sdcard` as root first, then pull:

```sh
adb shell su -c 'cp /data/data/<pkg>/databases/<db> /sdcard/<db> && chmod 644 /sdcard/<db>'
adb pull /sdcard/<db> ./<db>
adb shell rm /sdcard/<db>
```

WAL/-shm files may be locked by the running app and fail to copy — pull the main `.db` only, or stop the app first.

### Send an alert via Session messenger
Session (`network.loki.messenger`) registers a share intent. Pre-fill a message and open the share dialog:

```sh
adb shell am start -a android.intent.action.SEND \
  -t text/plain \
  -n network.loki.messenger/org.thoughtcrime.securesms.ShareActivity \
  -e android.intent.extra.TEXT "<message>"
```

User taps a contact to send. Works without network on the phone if Session is already set up.

### Forward a port from PC to phone
`adb forward` tunnels a local PC port to a port listening on the phone. Works without network — entirely over USB ADB:

```sh
adb forward tcp:<local-port> tcp:<phone-port>
```

Example — mini HTTP server on the phone via netcat, exposed to the PC:
```sh
# On phone (root shell):
nohup /data/local/tmp/kenzosrv 59382 >/dev/null 2>&1 &
# On PC:
adb forward tcp:59382 tcp:59382
curl http://localhost:59382/
```

Remove a forward: `adb forward --remove tcp:<port>`. List forwards: `adb forward --list`.


```sh
adb shell input keyevent KEYCODE_WAKEUP
adb shell input swipe 300 1700 700 300 500
adb shell input text <pin>
adb shell input keyevent KEYCODE_ENTER
```

## Quick Reference
| Action | Command |
|---|---|
| List devices | adb devices |
| Screenshot | adb exec-out screencap -p > out.png |
| Keep screen on | adb shell settings put global stay_on_while_plugged_in 7; adb shell settings put system screen_off_timeout 2147483647 |
| Pull files | adb pull &lt;remote> &lt;local> |
| Push files | adb push &lt;local> &lt;remote> |
| Install APK | adb install &lt;file.apk> |
| List packages | adb shell pm list packages |
| Launch app | adb am start -n &lt;pkg>/&lt;activity> |
| Tap screen | adb shell input tap &lt;x> &lt;y> |
| Type text | adb shell input text "text" |
| Key event | adb shell input keyevent <code> |
| WiFi ADB | adb tcpip 5555; adb connect &lt;ip>:5555 |
| Unlock PIN | adb shell input keyevent KEYCODE_WAKEUP; adb shell input swipe 300 1700 700 300 500; adb shell input text &lt;pin>; adb shell input keyevent KEYCODE_ENTER |
| Battery info | adb shell dumpsys battery |
| Storage | adb shell df -h /sdcard |
| Camera flip | adb shell input tap 250 120 |
| Screen record | adb shell screenrecord /sdcard/file.mp4 --time-limit N |
| App-private data | su -c 'cp ... /sdcard/...' then adb pull |
| Session alert | am start -a SEND -t text/plain -n ... -e android.intent.extra.TEXT "&lt;msg>" |
| Port forward | adb forward tcp:&lt;local> tcp:&lt;phone> |
| WiFi IP | adb shell ip addr show wlan0 |
| Root check | adb shell su -c id |
| Magisk UI | adb am start -n com.topjohnwu.magisk/.ui.MainActivity |

## Pitfalls
- If adb devices shows unauthorized, check the phone screen for the USB debugging authorization dialog and tap Allow.
- If the phone sleeps, ADB may drop. Enable Stay awake in Developer Options while charging.
- WiFi ADB requires WiFi connection and authorization dialog; USB ADB is more reliable.
- PIN entry requires waking the screen first; KEYCODE_WAKEUP then swipe to the keypad.
- Root via su requires Magisk Superuser approval for com.android.shell.
- `input text` truncates long strings and mangles `>`, `&&`, and quotes in Termux — for multi-line or complex commands, use `adb shell su -c <command>` directly instead.
- Never run `fastboot flashing lock` on a Xiaomi device — unlocking again requires Xiaomi's official Mi Unlock token (signed by Xiaomi's servers), which cannot be bypassed via fastboot or EDL. A locked bootloader rejects all flash, erase, and boot commands.

## Phone specifics
- Model: Redmi Note 3 (kenzo), Android 10, arm64-v8a
- IP: 192.168.101.216 (WiFi "304")
- Storage: 23GB free
- Battery: ~85%, stays on while charging
- Cameras: 2 (front + back)
- Sensors: magnetometer, proximity, light
- USB ADB: f174bc3d (device)
- WiFi ADB: 192.168.101.216:5555 (may need re-auth)
- PIN: 240908
- Root: Magisk v27.0, Ramdisk Yes
- Session package: network.loki.messenger (share intent for alerts)
- Piggy Bank Pro package: com.github.emavgl.piggybankpro (empty movements.db, zero transactions)

## Verification
Run adb devices and confirm your phone appears as device. Then:

```sh
adb shell getprop ro.product.model
adb shell su -c id
```

Expected: Redmi Note 3, then uid=0(root).
