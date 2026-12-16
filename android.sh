set -x
for i in $(seq 20); do adb shell ping -c1 -W3 juniorguthrie.com && break; adb shell svc wifi disable; adb shell svc data enable; sleep 6; adb shell svc wifi enable; sleep 6; done
adb shell 'echo "chrome --disable-fre --no-default-browser-check --no-first-run --disable-notifications --remote-allow-origins=*" > /data/local/tmp/chrome-command-line'
adb shell am set-debug-app --persistent com.android.chrome; adb shell am force-stop com.android.chrome
adb shell dumpsys package com.android.chrome | grep versionName | head -1; adb shell getprop ro.build.version.release
adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -a android.intent.action.VIEW -d about:blank; sleep 12
adb exec-out screencap -p > out/android-first.png
adb reverse tcp:8123 tcp:8123; adb reverse tcp:8124 tcp:8124; adb reverse tcp:8125 tcp:8125; nohup python proxy.py lite https://lite.juniorandthepush.com 8125 >/dev/null 2>&1 </dev/null &
 nohup python proxy.py band https://www.juniorandthepush.com 8123 >/dev/null 2>&1 </dev/null &
nohup python proxy.py jg https://juniorguthrie.com 8124 >/dev/null 2>&1 </dev/null &
 sleep 3; adb forward tcp:9222 localabstract:chrome_devtools_remote; curl -s http://127.0.0.1:9222/json/version
timeout 900 python lab.py "$1" chrome android; adb exec-out screencap -p > "out/$1-device.png"

pkill -f proxy.py; exit 0
