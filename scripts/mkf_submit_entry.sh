#!/usr/bin/env bash
# Usage: mkf_submit_entry.sh slug kit repo repo-url full-sha title
# Supply MKF_BUNDLE with a prevalidated native-evidence bundle. No invented run facts.
set -euo pipefail
SLUG="$1"; KIT="$2"; REPO="$3"; REPO_URL="$4"; SHA="$5"; TITLE="$6"
export PATH="$HOME/.nvm/versions/node/v22.23.5/bin:$PATH"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]]
[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]]
[[ -z "$(git -C "$REPO" status --porcelain)" ]]
: "${MKF_BUNDLE:?Provide the validated bundle from the actual authoring session}"
[[ -s "$MKF_BUNDLE" ]]
: "${MKF_EVIDENCE_DIR:?Provide an owner-readable evidence directory outside the repo}"
# ENTRYPOINT is the file the grader runs (main.py / main.ts) inside REPO. Used by
# the run_completes exit-0 check. Window check enforces only when MKF_OPENS_AT is
# set (the competition opens_at, ISO8601); otherwise it warns.
mkdir -p "$MKF_EVIDENCE_DIR"; chmod 700 "$MKF_EVIDENCE_DIR"
ENTRYPOINT="${MKF_ENTRYPOINT:-$REPO/main.py}"
python3 "$HOME/.hermes/scripts/mkf_presubmit_guard.py" \
  --bundle "$MKF_BUNDLE" --entrypoint "$ENTRYPOINT" --repo "$REPO" \
  ${MKF_OPENS_AT:+--opens-at "$MKF_OPENS_AT"} \
  | tee "$MKF_EVIDENCE_DIR/presubmit-guard.log"
GUARD_RC=${PIPESTATUS[0]}
if [[ "$GUARD_RC" -ne 0 ]]; then
  echo "PRESUBMIT GUARD FAILED (rc=$GUARD_RC): see $MKF_EVIDENCE_DIR/presubmit-guard.log"
  echo "A server gate (thinking_in_window / run_completes) will reject this entry. Fix it; do NOT submit."
  exit 1
fi
cd "$KIT"
node cli/makefun.mjs check --kit "$KIT" --repo "$REPO" --transcripts "$MKF_BUNDLE" > "$MKF_EVIDENCE_DIR/check-final-private.log" 2>&1
KP="$HOME/.makefun_wallet_cli.json"
[[ -f "$KP" ]]
umask 077
node cli/makefun.mjs submit --competition "$SLUG" \
 --repo-url "$REPO_URL" --commit "$SHA" --title "$TITLE" \
 --bundle "$MKF_BUNDLE" --keypair "$KP" --kit "$KIT" --no-wait --json \
 > "$MKF_EVIDENCE_DIR/intake-private.json" 2> "$MKF_EVIDENCE_DIR/intake-stderr-private.log"
python3 - "$MKF_EVIDENCE_DIR/intake-private.json" "$SHA" <<'PY'
import json,sys
p=sys.argv[1];d=json.load(open(p));sid=d.get('submission_id') or d.get('id');commit=d.get('commit_sha') or d.get('commit') or d.get('receipt',{}).get('commit')
assert sid, 'No intake id: inspect private receipt; do not retry blindly'
assert not commit or commit==sys.argv[2], 'Intake commit mismatch'
print('SUBMITTED',sid,'commit',commit or sys.argv[2],'status',d.get('status'))
PY
