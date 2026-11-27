# Submission mechanics: bundle, keypair, submit, status, auto-enter

Concrete command-level recipes that apply to EVERY make.fun bounty type (coding, dashboard, VM, chess…). For the dashboard-specific contract see `judged-artifact-dashboard.md`; for the game/CSV source-bundle flow see `game-bounty-flow.md`.

## 1. Build the transcript bundle
Run from INSIDE the unpacked kit dir (the kit's `cli/makefun.mjs`). Dry-run first — it lists the sessions it found, writes nothing, and names any missing run fact.

```
node cli/makefun.mjs bundle --repo <repo-dir> --out /tmp/<name>.tar.gz \
  --harness hermes --harness-version 0.22.6 \
  --provider sensenova --model sensenova-6.8-flash --effort low \
  --mcp none --dry-run
```

Then re-run without `--dry-run` to write it. Notes:
- The five run facts (harness, version, provider, model, effort) are REQUIRED for entries received from 2026-11-17; a placeholder (`auto`/`custom`/`default`/`unknown`/`none`) counts as no value. Only `--effort default` and `--effort none` are real effort levels.
- `--mcp none` is correct when the harness config names no MCP servers (common here). If the harness log records servers, name them instead or it refuses.
- **Do NOT pass `--instructions none` if bundle already collected instruction files** (SOUL.md, config.yaml, CLAUDE.md…). It errors: `--instructions none says the agent ran with no instruction file, but bundle took N`. Omit the flag so the record says `collected`.
- A successful run prints the byte size and sha256 of the tarball; keep that sha — it is what the signed entry message names.

### 1b. A `handed-off` prompt origin needs `--prompt-via` AND a parent chain
When the build session did not start with the person's own typed words (a fresh isolated store whose opening message is the agent's task brief, or an agent-started continuation), its prompt is `handed-off`, not `typed`. Two hard requirements:
- `--prompt-origin handed-off` REFUSES to bundle until you also pass `--prompt-via "<what started it>"` — one clause naming the trigger. Omitting it leaves you with no bundle at all.
- A `handed-off` origin also requires the parent-session chain (`--parent-session <file>`), repeated nearest-parent-first. Without it `bundle` writes nothing and says the prompt is marked handed-off with no chain that reaches it.

**Export the parent session with the sanctioned reader, never raw `sqlite3`.** Raw `sqlite3` on the gateway store is blocked ("is a SQLite database open in this gateway process"), and `SessionDB.get_messages_as_conversation` returns a REDUCED shape the parser rejects. Reliable export:
```python
from hermes.db import SessionDB
from pathlib import Path
sid = "<parent-session-id>"
db = SessionDB(Path("/home/ubuntu/.hermes/state.db"), read_only=True)
sess = db.get_session(sid)                       # session dict
rows = db._conn.execute(
    "select * from messages where session_id=? order by id", (sid,)).fetchall()
# decode any bytes fields, rebuild content blocks, then:
sess["messages"] = [reconstruct(r) for r in rows]
json.dump(sess, open("/tmp/parent.json", "w"))    # ONE session object, messages NESTED
```
Isolated build stores have NULL `parent_session_id`, so the chain comes from the MAIN gateway store, not the isolated one. Full rows include archived/compacted history so the export opens with the session's genuine first prompt.

Declare the provider/model the session ACTUALLY recorded (query the store's `sessions.model`), even when it differs from the one requested — a build can silently fall back mid-run and `transcripts_run_record` still passes on the truthful declaration.

## 2. Build the Solana keypair JSON for `submit --keypair`
`submit` wants a solana-keygen JSON: a flat array of **64 integers** = 32-byte seed ‖ 32-byte pubkey.

```python
import json, os
w = json.load(open('/home/ubuntu/.makefun_wallet.txt'))
raw = bytes.fromhex(w['seed_hex']) + bytes.fromhex(w['pub_hex'])   # exactly 64 bytes
assert len(raw) == 64
json.dump([int(b) for b in raw], open('/tmp/kp.json','w')); os.chmod('/tmp/kp.json', 0o600)
```

- The `base58` third-party module is NOT installed and `base64.b58decode` does not exist — do not attempt to decode `secret64_b58`; use the hex fields.
- Create it in `/tmp`, mode 600, and NEVER commit it or print it.

## 3. Submit
```
K=$(python3.14 -c "import json;c=json.load(open('/home/ubuntu/.makefun/credentials'));print(c['keys']['https://make.fun']['key'])")
node cli/makefun.mjs submit --competition <slug> \
  --repo-url https://github.com/<owner>/<repo> --commit <full-40-char-sha> \
  --title "<name>" --bundle /tmp/<name>.tar.gz \
  --keypair /tmp/kp.json --api-key "$K" \
  --kit <kit-dir> --no-wait --json
```
- `--commit` must be the FULL 40-char sha on a branch of the repo; a short sha is refused.
- `--api-key` reads `keys["https://make.fun"].key` (per-origin map, not `keys["origin"]`).
- The JSON response carries `submission_id`, `round`, `status`, `claim_code` (owner-private — keep it out of the reply), `transcript_bundle_sha256`.

## 4. Verify validity
```
node cli/makefun.mjs status --submission <full-uuid> --api-key "$K" --json
```
- **Read validity from `next_steps[].why`** (e.g. "Round N passed every validity check, and its grading on the dev phase is under way"). This CLI version can serialise `checks[]` with `result`/`name` empty, so `sum(result=='pass')` returns 0 and looks like a failure when it is not.
- For an actual failure, the failing `checks[]` entry's `reason` + `fix` text is the diagnosis; fix and resubmit (quota permitting).
- **`run_completes` fails when the graded entrypoint exits non-zero (typically exit 1).** The grader keeps the run's stdout/stderr and shows none of it, so the status names only the exit code — you get no traceback, and HTTP 202 intake does not clear this gate (it fires at grading). Reproduce it locally instead of guessing: run the entrypoint exactly as the grader does across varied inputs until it fails, then harden it — wrap the main path in error handling, guard unvalidated/edge inputs, and confirm a clean `exit 0` on every input class before resubmitting.
- `stage` / `judge_state` / `outcome` / `deadlines.{entries_close,result_due}` tell the grading state — see `judged-artifact-dashboard.md` for the plain-language framing.

## 5. Quota
- Quota is **per-competition**: attempts spent on one bounty do NOT reduce another's allowance. Each bounty has its own 5-per-UTC-day and 10-total.
- `status --competition <slug>` prints `left today`, `daily limit left`, `left in all`, `can submit now`. Check it before promising a resubmission.

## 6. Auto-enter pipeline (discover → worker)
Pattern for "automatically enter every fresh FREE bounty" while keeping quality gates. Two cron jobs plus a helper:

- **Discover** (`no_agent` cron, every 30m): a stdlib script that pulls `GET /api/competitions?status=open`, keeps only `entryFeeUsd` 0/None, drops slugs already in `queue`/`done`/`seen`, skips anything the user cannot complete fully autonomously (TikTok/X/video/social-post bounties — no creds; growth/capital bounties), skips < ~6h-left (not enough time for the iteration gate), appends fresh survivors to a queue file, and prints only NEW ones (empty stdout = silent tick).
- **Worker** (agent cron, every ~3h, one bounty per run): pops one eligible bounty by value/deadline, downloads the kit, creates the GitHub repo, does the required N iterations of deep audit + real testing, verifies a clean deterministic build, then calls the submit helper, verifies the gate, and marks the slug `done`. One bounty per run keeps quality high and avoids overlapping builds.
- **Guardrails to bake into the worker prompt**: free only (never pay/approve), max 2 submissions per bounty, minimum N iterations + audit + green build before any submit, standard-library only, never print secrets, skip social/video/capital bounties, and a one-line report per run.
- Reusable submit helper script shape: read the API key from credentials, build the /tmp keypair from the hex fields, run `bundle` with the five declared facts, then `submit --no-wait --json`, then print the submission id.
