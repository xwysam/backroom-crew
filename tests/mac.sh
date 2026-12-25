#!/bin/bash
# Installs dist/BackroomCrew.dmg like a new user on this Mac and checks the app from the first start to the end. Usage: bash tests/mac.sh dist/BackroomCrew.dmg
set -u; D="$(mktemp -d)"; O=tests/out; mkdir -p $O; bad=0; ok() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; bad=1; fi; }
hdiutil attach -quiet -nobrowse -mountpoint "$D/dmg" "$1"; ditto "$D/dmg/Backroom Crew.app" "$D/Backroom Crew.app"; hdiutil detach -quiet "$D/dmg"; A="$D/Backroom Crew.app/Contents/MacOS/BackroomCrew"
ok "the app is whole" 'codesign --verify --strict "$D/Backroom Crew.app"'; ok "it runs on both kinds of chips" '[ "$(lipo -archs "$A" | wc -w)" -eq 2 ]'
export BC_DIR="$HOME/bc-test" KIT_WORK="$HOME/bc-work" BC_FRESH=1 BC_AUTO=1 KIT_NO_TOUR=1
alive() { curl -s -m 3 -o /dev/null http://127.0.0.1:8841/words; }; gone() { for i in $(seq 1 40); do alive || pgrep -f "$BC_DIR/panel.py" >/dev/null || return 0; sleep 1; done; return 1; }
left() { for i in $(seq 1 40); do kill -0 $P 2>/dev/null || return 0; sleep 1; done; sample $P 1 -file "$O/stuck.txt" >/dev/null 2>&1; kill -9 $P; return 1; }
up() { for i in $(seq 1 $1); do alive && return 0; kill -0 $P 2>/dev/null || return 1; sleep 2; done; return 1; }
"$A" >"$O/app.txt" 2>&1 & P=$!; sleep 6; screencapture -x "$O/install.png" || true
ok "a first installation reaches the desk" 'up 900'; sleep 8; screencapture -x "$O/desk.png" || true
[ $bad = 0 ] || { tail -60 "$BC_DIR/install-log.txt" "$BC_DIR/desk-log.txt"; cat "$O/app.txt"; }
ok "the desk speaks for a Mac" 'curl -s http://127.0.0.1:8841/words | grep -q "\"_os\": *\"mac\""'
kill -TERM $P; ok "the app itself quits" 'left'; ok "quitting ends the desk" 'gone'
"$A" >>"$O/app.txt" 2>&1 & P=$!; ok "the second start is quick" 'up 45'; kill -9 $P; ok "a crash of the window ends the desk too" 'gone'
cp "$BC_DIR"/*-log.txt $O/ 2>/dev/null; E=$(ls -t "$BC_DIR"/engine/installs/*/environments/*/venv/bin/python | head -1); ok "the engine is there" '[ -x "$E" ]'; web() { "$E" -c 'import urllib.request as u; print(u.urlopen("https://pypi.org/simple/pip/",timeout=30).status)' 2>&1 | tail -1; }; echo "     without help: $(env -u SSL_CERT_FILE bash -c "$(declare -f web); E='$E'; web")"; ok "the engine reaches the internet safely" '[ "$(SSL_CERT_FILE=/etc/ssl/cert.pem web)" = 200 ]'
echo "$E" > $O/engine.txt; echo "$D/Backroom Crew.app/Contents/Helpers/whisper-cli" > $O/ears.txt; exit $bad
