# Deterministic replication bounties (csv-reader-speed, sokoban, exact-output replays)

## What it is
A bounty whose deliverable is a module whose `run(input)` returns the EXACT output of a reference program (e.g. csv-reader 1.0.0), graded on byte-equality against a hidden scored set, plus speed (must beat the baseline). Gate = byte-exact on the practice set; reward = top-N places by speed on the scored set.

## Dev leaderboard is DEGENERATE — judge the scored set, not dev cpu_us
- The dev-phase leaderboard `entries[].values.cpu_us` is polluted: top entries show 10-50ms because they HARDCODE the practice set's expected answers (the kit ships the practice `cases.json`). They will score 0 on the hidden scored set. A real parser (e.g. 178ms) ranks far below them in dev yet is the only kind that scores.
- Do NOT conclude "I'm not top-10" from a dev rank of ~9500. The real competition is the scored set after the deadline; dev rank among hardcoders is meaningless.
- Your own entry's real parse time IS visible in the leaderboard (`entries[].values.cpu_us`, e.g. 2.23s) — that is the real number, not the 10ms hardcode artifacts above it.
- **Server timing is NOISY and the leaderboard shows best-per-entrant**: a locally-faster parser can grade WORSE on the server (v5 178ms local graded 2.33s vs v2 208ms local graded 2.23s — ±0.1-0.2s noise dominates the parse delta), and the leaderboard keeps only the best entry per wallet (a newer submission replaces the older once graded; a graded-but-unranked one is simply absent, which looks like "not entered" but is only lag/noise). Judge an improvement by its LOCAL full-pipeline time and the final-heat rules, never by dev rank or one noisy server run.

## Final-heat grading pipeline (competition.yaml) — the "filterization"
- **The real filter is the GATE on the SCORED set, not a separate anti-cheat pass.** The scored set is drawn by `generator/draw.ts` from a drand round emitted only AFTER entries close (e.g. round 34199652, first at/after final-phase start) — nobody, organisers included, knows it while entries are open. Hardcoders (practice-set hardcode) FAIL the gate there -> `passed=0` -> rank below every passing entry -> no reward.
- **Gate**: scorer compares each answer to the reference; `passed=1` only when EVERY case is byte-identical. Any miss -> no reward regardless of speed.
- **Timing**: only passing entries are timed. The **30 fastest entrants** are the contenders (house baseline always runs but takes none of their seats). Each run in a fresh 1-CPU container: **1 untimed warm-up + 9 timed rounds**; CPU time = **trimmed mean** (drop 2 fastest + 2 slowest).
- **Ranking**: places by CPU time on the scored set, least first. A later entry passes an earlier only if faster at **95% confidence (one-sided)** over the repeated runs; equal times go to the earlier receipt.
- **Reward**: top 1-10 ($10 each) but ONLY if the entry beats the house baseline (csv-reader 1.0.0) at 95% confidence. A house bot finishing in a paid place HOLDS it and the prize is not awarded (no entry moves up).
- **Playoff**: the paid places + 2 more then race **30 more rounds** among themselves.
- **Determinism**: every entry is executed TWICE on the set and the two outputs must match **byte for byte** (non-deterministic -> problem).
- **Consequence**: improving parse speed DOES improve final-heat odds (trimmed mean reduces noise), but it will NOT reliably move the dev rank (one noisy run + degenerate pollution). Judge improvement by local full-pipeline time + final-heat rules, never by dev rank.

## Verify byte-exactness: practice set + randomized stress
- Compare `JSON.stringify(yourRun(input))` to `JSON.stringify(refRun(input))` on every practice case (expect 6/6) AND on 400+ randomized broken-CSV inputs (quotes, lone CR, CRLF, U+FEFF, unterminated quotes, stray CR, quote junk) — 0 diffs. The scored set is hidden, so practice alone is not enough confidence.
- Reference behavior is subtle: a lone CR inside an unquoted field is DROPPED (stray_cr error) while the field continues; CRLF is one row separator; `""` inside quotes is one literal quote; quote_junk after a closing quote continues the field. Any micro-optimization must preserve these, or it silently breaks byte-exactness on the scored set.

## Parser speed: shared result vars > lookup-table > charCodeAt loop > regex exec
- **The biggest lever is ELIMINATING the per-field result object.** Returning `{value, ended, added}` from readUnquoted/readQuoted allocates one object per field (~1M objects on an 11MB set) — V8 does not escape-analyze it away, and the GC pressure nearly DOUBLES the parse time. Replace the returned object with closure-level `rv/re/ra` variables the reader writes and the caller reads: parse drops ~178ms -> ~114ms (~1.6-1.9x). Byte-exactness is unchanged. Do this BEFORE any scan micro-optimization.
- Per-char scan with a Uint8Array delimiter table (`DT[c]` one access + one branch) is ~14% faster than 3 direct comparisons (`c===44||c===10||c===13`) in a tight loop.
- Regex exec (`/[,\n\r]/g` with `lastIndex`) is SLOWER than the per-char loop despite native scanning — one match object allocated per field dominates.
- **Do NOT use 3x String.indexOf (one per delimiter)**: `text.indexOf('\r', pos)` scans to the next CR or the END of the string, so on data with no CR it scans to the end for EVERY field -> O(n^2). Native indexOf speed does not rescue an O(n^2) loop.
- The house `--no-incremental-marking` flag (set via `setFlagsFromString` in main.ts) neither helps nor hurts (~0.6s either way); keep it (matches the baseline).
- **The final heat runs COLD (fresh container per run), so the COLD parse is what counts, not the warm bench.** Cold first run ~260ms vs warm steady ~150ms on the same set. The cold cost is JIT compilation of the hot scan loop PLUS allocation/GC of ~2M field strings — and **a TINY warmup genuinely helps**: ~200 tiny dummy parses (1.6ms) drop cold parse 260→~184ms because the JIT fully optimizes the hot loop. Do NOT use a LARGE warmup: a 1MB dummy input measured 294-309ms, the extra GC pressure outweighs the JIT gain. N=200 is the measured optimum (N=2000 → 223ms, worse). GC flags (`--no-incremental-marking`, `--max-semi-space-size`) are neutral on the cold run. Warm the JIT with a tiny input, never a big one.
- **Do NOT hand-roll the output JSON.stringify**: a manual serializer (fast-path `'"'+s+'"'` for clean strings) measured 96ms vs native 84ms on a 12MB output — native stringify is faster despite its per-char escape check. Keep `JSON.stringify(answers)`.
- Full-pipeline local breakdown for an ~11MB practice set: parse ~0.18s + JSON.parse ~28ms + JSON.stringify ~98ms + node startup ~0.3s ≈ 0.6s. Server time (~2.2s) is dominated by ~1.6s gVisor/container overhead — immutable, so parse speed is the only lever you control.

## Submit details
- `makefun submit --competition <slug> --source <repo> --commit <FULL-40-char-sha> --keypair <file> --no-recording-check` — a short SHA is REFUSED ("expected the full 40-character sha").
- The grade (passed, cpu_us) is NOT in `GET /api/submissions/<id>/status` (values: {} even in owner view) — read it from the LEADERBOARD entry (`entries[].values`), not the submission status.
- keypair file: read `keys[origin].keypair_file` from `~/.makefun/credentials` (the API key is in the same file; never print it).
