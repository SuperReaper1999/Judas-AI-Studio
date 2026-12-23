set -eu
failed=0
for api in ${APIS:-firefox chromium}; do
 case "$api" in firefox|chromium) ;; *) exit 2;; esac
 if [ "$api" = firefox ];then export BROWSER_EXE="$HOME/.cache/ms-playwright/firefox-1555/firefox/firefox";else export BROWSER_EXE="$HOME/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome";fi
 dir="$P/$api$1"
 timeout 240 node "$S/portability/browser.cjs" "$api" "$P/web" "$dir" >"$dir.log" 2>&1 || { tail -6 "$dir.log"; failed=1; continue; }
 python3 -B "$S/portability/verify.py" "$P/ref-first.log" "$dir/first.log" "$dir/reload.log" >"$dir/report.json" || { failed=1; continue; }
 cat "$dir/report.json"
done
exit "$failed"
