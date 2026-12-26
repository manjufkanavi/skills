#!/bin/bash
# Per-commit APK bisect harness for headless emulators.
# Usage: bash apk-bisect-harness.sh <commit> [flutter_bin] [project_dir]
# Reports ONE line: RESULT=<commit>: ALIVE|DEAD pid=.. isolate_errors=.. focus_pid=..
#
# Assumes: adb device already connected (adb connect done by caller),
# emulator booted, ANDROID_HOME/JAVA_HOME exported by caller.
set -u
COMMIT=${1:?usage: apk-bisect-harness.sh <commit>}
FLUTTER=${2:-$HOME/tools/flutter/bin/flutter}
PROJ=${3:-/path/to/mobile}
PKG=com.example.app            # adjust: applicationId under test
ADB="adb -s 127.0.0.1:5555"
STATS=/tmp/png-stats.py        # copy of scripts/png-stats.py on this host

cd "$PROJ"/../ || exit 1
git reset --hard -q "$COMMIT" 2>/dev/null
git checkout -q "$COMMIT" 2>/dev/null || { echo "CHECKOUT_FAILED $COMMIT"; exit 1; }
cd mobile 2>/dev/null || cd "$PROJ"
"$FLUTTER" pub get >/dev/null 2>&1
BUILD_OUT=$(timeout 500 "$FLUTTER" build apk --debug --split-per-abi 2>&1 | tail -1)
echo "BUILD: $BUILD_OUT"
case "$BUILD_OUT" in *Built*) ;; *) echo "BUILD_FAILED"; exit 1;; esac
APK=build/app/outputs/flutter-apk/app-x86_64-debug.apk

$ADB uninstall "$PKG" >/dev/null 2>&1
$ADB push "$APK" /data/local/tmp/h.apk >/dev/null 2>&1
$ADB shell pm install -r -g /data/local/tmp/h.apk 2>&1 | tail -1
$ADB logcat -c
$ADB shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 8
PID=$($ADB shell pidof "$PKG" | tr -d '\r' || true)
if [ -z "$PID" ]; then
  # retry once — first launch after install can race the package scanner
  $ADB shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
  sleep 10
  PID=$($ADB shell pidof "$PKG" | tr -d '\r' || true)
fi
sleep 3
PID=$($ADB shell pidof "$PKG" | tr -d '\r' || true)
ERRS=$($ADB logcat -d -s flutter 2>/dev/null | grep -c 'Could not prepare isolate' || true)
$ADB shell input tap 540 1000 >/dev/null 2>&1
sleep 2
FOCUS=$($ADB shell dumpsys input_method 2>/dev/null | grep -m1 mFocusedWindowClient | grep -o 'mPid=[0-9]*' | cut -d= -f2 || true)
$ADB exec-out screencap -p > /tmp/shot_bisect.png 2>/dev/null
STATS_OUT=$(python3 "$STATS" /tmp/shot_bisect.png 2>/dev/null | awk '{print $3, $4, $5}' || true)
if [ -n "$PID" ] && [ "${ERRS:-0}" = "0" ]; then
  echo "RESULT=$COMMIT: ALIVE pid=$PID isolate_errors=$ERRS focus_pid=${FOCUS:-none} $STATS_OUT"
else
  echo "RESULT=$COMMIT: DEAD pid='${PID:-none}' isolate_errors=$ERRS focus_pid=${FOCUS:-none} $STATS_OUT"
fi
# NOTE: a guest reboot mid-test produces fake DEAD (no pid, black capture,
# zero framework logs). Re-run any DEAD whose logcat shows boot churn.
