# On a paired test phone with the isolated development APK freshly installed.
# Does not remove apps, clear another app's data, or reset the device log.
set -eu
serial=${1:?ADB serial}
out=${2:?fresh evidence directory}
mkdir "$out"
app=org.projectjudas.studiolane
device(){ adb -s "$serial" "$@"; }
device shell getprop ro.product.model
device shell getprop ro.build.version.sdk
for mode in first reload; do
  device shell am start -W -n "$app/org.projectjudas.runtime.JudasActivity"
  pid=$(device shell pidof "$app" | tr -d '\r')
  test -n "$pid"
  echo "$mode $pid"
  sleep 13
  device logcat -d --pid="$pid" -v raw -s Judas.Native:I | grep 'JS: P[VRT] ' > "$out/$mode.log"
  grep -q 'JS: PT \[600,' "$out/$mode.log"
  device shell am force-stop "$app"
done
python3 -B "$(dirname "$0")/verify.py" "$P/ref-first.log" "$out/first.log" "$out/reload.log"
