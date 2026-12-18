#!/usr/bin/env bash
# NFR-01 "zero egress" check for the running compose stack.
#
# 1. The app and ai networks must be declared internal.
# 2. The worker must be on exactly app + ai; api and db only on app.
# 3. From the network namespace of api, worker and db, DNS and TCP to the
#    internet must fail (probe runs with --network container:<id>, so it tests
#    the real container network, whatever tools the image has).
# 4. Negative control: the same probe on a normal (non-internal) network must
#    detect egress. If it does not, the probe proves nothing and the check fails.
#
# Usage: tests/egress/check_egress.sh            (after: docker compose up -d)
#        SKIP_NEGATIVE_CONTROL=1 ...              (only where the host itself is offline)
set -euo pipefail

cd "$(dirname "$0")/../.."
PROJECT=$(docker compose config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["name"])')
PROBE_IMAGE=${PROBE_IMAGE:-python:3.12-slim}
PROBE="$(pwd)/tests/egress/probe.py"
fail=0

run_probe() { # $1 = docker --network value
  docker run --rm --network "$1" -v "$PROBE:/probe.py:ro" "$PROBE_IMAGE" python /probe.py
}

echo "== 1. internal networks"
for net in app ai; do
  internal=$(docker network inspect -f '{{.Internal}}' "${PROJECT}_${net}")
  if [[ "$internal" == "true" ]]; then echo "PASS ${net}: internal"; else echo "FAIL ${net}: internal=$internal"; fail=1; fi
done

echo "== 2. attachments"
expect_nets() { # service, expected space-separated sorted list
  local cid nets
  cid=$(docker compose ps -q "$1")
  if [[ -z "$cid" ]]; then echo "FAIL $1: not running"; fail=1; return; fi
  nets=$(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$cid" \
         | tr ' ' '\n' | sed "s/^${PROJECT}_//" | grep -v '^$' | sort | tr '\n' ' ' | sed 's/ $//')
  if [[ "$nets" == "$2" ]]; then echo "PASS $1: [$nets]"; else echo "FAIL $1: [$nets], expected [$2]"; fail=1; fi
}
expect_nets worker "ai app"
expect_nets api "app"
expect_nets db "app"
# Optional AI services (compose profile "ai"): only on the internal ai network.
OPTIONAL_AI=()
for svc in diarization; do
  if [[ -n "$(docker compose ps -q "$svc" 2>/dev/null)" ]]; then
    expect_nets "$svc" "ai"
    OPTIONAL_AI+=("$svc")
  fi
done

echo "== 3. no egress from containers"
for svc in api worker db "${OPTIONAL_AI[@]}"; do
  cid=$(docker compose ps -q "$svc")
  if [[ -z "$cid" ]]; then echo "FAIL $svc: not running"; fail=1; continue; fi
  if out=$(run_probe "container:$cid"); then echo "PASS $svc: $out"; else echo "FAIL $svc: $out"; fail=1; fi
done

echo "== 4. negative control (non-internal network must show egress)"
if [[ "${SKIP_NEGATIVE_CONTROL:-0}" == "1" ]]; then
  echo "SKIP negative control (SKIP_NEGATIVE_CONTROL=1)"
else
  if out=$(run_probe "${PROJECT}_edge"); then
    echo "FAIL control: probe saw no egress on the edge network, so it cannot detect a leak: $out"
    fail=1
  else
    echo "PASS control: $out"
  fi
fi

if [[ $fail -ne 0 ]]; then echo "EGRESS CHECK FAILED"; exit 1; fi
echo "EGRESS CHECK PASSED"
