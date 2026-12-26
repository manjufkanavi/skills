#!/usr/bin/env bash
# Validate the mini-swe-agent harness end-to-end:
#   1. mini binary reachable
#   2. Splash serving the configured model
#   3. one-shot run creates the expected sentinel file with exact content
# Usage: bash smoke_test.sh   (exit 0 = PASS)
# NOTE: a run can take a few minutes (model cold-load); wrap with a generous timeout.
set -u
export PATH="$HOME/.local/bin:$PATH"

ENV_FILE="$HOME/Library/Application Support/mini-swe-agent/.env"
SENTINEL_FILE="SMOKE_TEST_OK.txt"
SENTINEL_TEXT="MINI_SMOKE_PASS"

die() { echo "FAIL: $1"; exit 1; }

command -v mini >/dev/null 2>&1 || die "mini not on PATH (expected ~/.local/bin)"
[ -f "$ENV_FILE" ] || die "global .env missing: $ENV_FILE"

MODEL="$(grep -E '^MSWEA_MODEL_NAME=' "$ENV_FILE" | head -1 | cut -d= -f2-)"
[ -n "$MODEL" ] || die "MSWEA_MODEL_NAME not set in $ENV_FILE"

curl -sf --max-time 5 http://127.0.0.1:8000/v1/models | grep -q "$MODEL" \
  || die "Splash (127.0.0.1:8000) not serving '$MODEL' — check launchd ai.inco.splash"

WORK="$(mktemp -d)"
cd "$WORK" || die "cannot enter temp dir $WORK"

mini --exit-immediately \
  -t "Create a file named ${SENTINEL_FILE} in the current working directory containing exactly ${SENTINEL_TEXT} and nothing else. Verify its content with cat, then finish your work by issuing: echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT" \
  >"$WORK/run.log" 2>&1
RC=$?

if [ $RC -ne 0 ]; then
  echo "---- last 30 lines of run log ----"; tail -30 "$WORK/run.log" 2>/dev/null
  echo "artifacts kept at: $WORK"
  die "mini exited $RC"
fi
[ -f "$SENTINEL_FILE" ] || { echo "artifacts kept at: $WORK"; die "sentinel file $SENTINEL_FILE not created"; }

GOT="$(tr -d '\n' < "$SENTINEL_FILE")"
if [ "$GOT" != "$SENTINEL_TEXT" ]; then
  echo "artifacts kept at: $WORK"
  die "unexpected content: '$GOT'"
fi

rm -rf "$WORK"
echo "PASS: harness healthy (model=$MODEL, rc=0, sentinel ok)"
