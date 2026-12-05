#!/bin/sh
# acquire.sh — wait for a Phase A transfer to land, then verify it.
# Usage (Linux side): acquire.sh <local-file.apk> <expected-size> <expected-sha256> [port]
# Get size+sha first via phone_shell: stat -c %s <p> ; sha256sum <p>
set -eu
F=$1; SIZE=$2; SHA=$3; PORT=${4:-8925}
URL="http://127.0.0.1:$PORT/$(basename "$F")"
echo "target: $SIZE bytes, sha256 $SHA"
stall=0; last=0
while :; do
  cur=$(stat -c %s "$F" 2>/dev/null || echo 0)
  [ "$cur" -ge "$SIZE" ] && break
  if [ "$cur" -eq "$last" ]; then
    stall=$((stall+10))
    if [ "$stall" -ge 120 ]; then
      echo "STALLED at $cur bytes — re-push from the phone and re-run this script:" >&2
      echo "  nohup sh -c 'curl -X PUT --data-binary @<phone-path> $URL' >/dev/null 2>&1 &" >&2
      exit 2
    fi
  else
    stall=0; last=$cur
  fi
  sleep 10
done
echo "size OK ($SIZE)"
echo "$SHA  $F" | sha256sum -c - || { echo "HASH MISMATCH — delete and re-push" >&2; exit 3; }
unzip -t "$F" >/dev/null && echo "VALID ZIP — acquired" || { echo "CORRUPT ZIP — re-acquire" >&2; exit 4; }
