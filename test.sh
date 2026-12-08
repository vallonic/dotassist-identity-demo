#!/usr/bin/env bash
# Runs the three demos one after another and checks each: no token while signed out, a token
# that verify.py accepts once signed in, none again after signing out.
set -euo pipefail
cd "$(dirname "$0")"
jar=$(mktemp); trap 'rm -f "$jar"; kill "${pid:-0}" 2>/dev/null || true' EXIT
failed=0

check() { # name port command...
    local name=$1 port=$2; shift 2
    "$@" >/dev/null 2>&1 & pid=$!
    for _ in $(seq 1 50); do curl -s -o /dev/null "http://localhost:$port/" && break; sleep 0.1; done
    local base="http://localhost:$port" out
    : > "$jar"

    out=$(curl -s -o /dev/null -w '%{http_code}' -b "$jar" "$base/assistant-token")
    [ "$out" = 401 ] || { echo "$name: signed out gave $out, expected 401"; failed=1; }

    curl -s -o /dev/null -c "$jar" -b "$jar" -X POST "$base/login?user=kim"
    curl -s -b "$jar" "$base/" | grep -q 'getToken' || { echo "$name: no getToken on the signed-in page"; failed=1; }
    token=$(curl -s -b "$jar" "$base/assistant-token" | python3 -c 'import json,sys; print(json.load(sys.stdin)["token"])')
    if python3 verify.py "$token" | grep -q '"sub": "1001"'; then echo "$name: ok"; else echo "$name: token refused"; python3 verify.py "$token" || true; failed=1; fi

    curl -s -o /dev/null -c "$jar" -b "$jar" -X POST "$base/logout"
    out=$(curl -s -o /dev/null -w '%{http_code}' -b "$jar" "$base/assistant-token")
    [ "$out" = 401 ] || { echo "$name: after sign-out gave $out, expected 401"; failed=1; }

    kill "$pid"; wait "$pid" 2>/dev/null || true
}

check node 3001 node node/server.mjs
check php 3002 php -S localhost:3002 php/index.php
check python 3003 python3 python/app.py
exit $failed
