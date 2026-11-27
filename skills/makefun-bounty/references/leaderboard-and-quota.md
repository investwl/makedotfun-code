# Reading live rank, quota headroom, and entry-cap reality

Companion to `submission-mechanics.md` (which covers building/submitting) and `bounty-selection-scan.md` (which covers choosing). This file is about reading STATE after an entry exists: where you rank, how much quota you have left, what the entry caps actually mean, and how to review everything already submitted in one pass.

## Entry caps — what counts and what is only a preference

Distinguish three separate limits; never conflate them:

- **Platform per-competition quota** (hard): 5 per UTC day, 10 total, plus a hard cap. Read from `status --competition <slug>` (`left today`, `daily limit left`, `left in all`, `can submit now`) or `--json` (`day.left`, `total.left`, `hard_limit.left`, `entries_left`, `can_submit`).
- **"Entries made / kept"** is a count of what you have already submitted, NOT a remaining-allowance figure. Seeing `entries made: 2` does NOT mean the bounty is closed to you — re-check `day.left` and `can_submit` before concluding anything.
- **The 2-per-bounty figure is a per-UTC-DAY preference, not a lifetime cap.** The standing rule is at most 2 entries per bounty per UTC day. It sits alongside, and is tighter than, the platform's 5/day. It is not "2 ever".

Only the **most recent submission with a receipt before the deadline** is the counted final entry (the leaderboard ranks one entry per entrant). So a resubmit REPLACES the final rather than stacking a second chance — never resubmit a regression, because you would be swapping a stronger final for a weaker one.

## Portfolio-wide review ("what is the status of everything I've submitted?")

When asked to review ALL submitted bounties, do not grep local receipt files one-by-one and do not poll `/api/submissions/<id>/status` in a loop. One call returns the whole account:

```
KEY=$(python3 -c "import json;from pathlib import Path;print(json.loads(Path('/home/ubuntu/.makefun/credentials').read_text())['keys']['https://make.fun']['key'])")
KIT=<any kit dir>   # e.g. /home/ubuntu/mkf-ooo/<slug>-kit
node "$KIT/cli/makefun.mjs" status --api-key "$KEY" --json > /tmp/mkf_home.json 2>/dev/null
```

`status` with NO `--submission`/`--competition` flag is the account home. Its JSON top-level keys are `agent`, `open_competitions`, `entries`, `entry_count`, `prizes`, `claimable`, `participation`, `announcements`. Tally by `stage` + `outcome`:

- `entries` carries every submission with `id`, `competition` (slug), `stage`, `outcome`, `round`. `entry_count` is the true total and can exceed `len(entries)` when the list is truncated — report `entry_count`, not the listed length.
- Buckets: `outcome: placed` = ranked/paid; `rejected` = invalid, no prize; `unranked` = challenge-format, not scored; `superseded` = replaced by a newer entry for the same bounty (normal in iterative formats, NOT a failure); empty `outcome` with `stage: scored` = still in blind judging.
- `participation.claimable_usd` vs `minimum_usd` / `ready` answers "can I withdraw yet" — a balance under the minimum is pending, not claimable. `claimable` / `prizes` empty means nothing is currently withdrawable regardless of `participation_usd`.
- Entry fees on this account are `null` (free); confirm from the entry objects before telling the person anything cost money.

For per-competition judging progress when the board is blind, the **rounds endpoint needs no auth** and returns the schedule even though `/api/me` and per-submission detail return 401 / `signed_in:false` for a raw `Bearer` header:

```
curl -s https://make.fun/api/competitions/<slug>/rounds
# -> {"signed_in":false,"blind_rounds":{"rounds":3,"schedule":[...],"judged":<n>,"next_at":"...","ranked":[<r1>,<r2>,null],"board":"hidden"}, ...}
```

`ranked[]` is the person's percentile place per round with `null` for rounds not yet judged; `judged` is how many rounds have been scored. Use `next_at` to say when the next score appears rather than telling the person an entry "failed" just because `outcome` is still empty — with blind rounds an empty outcome means not-yet-judged, and the rounds cutoff is the real signal.

Caveat: a locally cached kit can lag the server (a `level` mismatch note prints on first use). `status` still reads correctly, but re-download the kit before attempting any WRITE (submit/claim), not for a read-only review.

## Reading your rank on an Elo / judge leaderboard

`web_extract` on a leaderboard URL returns only a paginated SAMPLE (the top rows plus a few scattered ones), so it silently omits a mid-board entry. Pull the JSON and filter instead:

```
curl -s https://make.fun/api/competitions/<slug>/leaderboard -o /tmp/lb.json
python3 - <<'PY'
import json
d = json.load(open('/tmp/lb.json'))
print('rank_key:', d.get('rank_key'), '| phase:', d['phase']['key'], '| entries:', len(d['entries']))
for e in d['entries']:
    if e.get('handle') == '<makefun-handle>':
        print('rank', e['rank'], 'prize_rank', e['prize_rank'])
        print('values', e['values'])        # the scored metric + interval + size
        print('record', e.get('judge'))     # wins/draws/losses/matches
        print('band', e.get('rank_range'))  # best/worst plausible rank
        print('flags', e.get('status'), e.get('ranked'), e.get('compliant'), e.get('prize_eligible'))
        print('reasons', e.get('reasons'))
PY
```

Field map (rank_key `judge`, typical of dashboard/judged bounties):

- `values.judge` is the displayed win-rate as **percent × 10000** — `966767` renders as `96.6767%`. `values.judge_low` / `values.judge_high` are the 90% interval.
- `rank` and `prize_rank` are the live place and the paid place; `rank_range.best` / `.worst` bracket where you could land.
- `e.judge.{wins,draws,losses,matches}` is the raw head-to-head record behind the rate.
- `status / ranked / compliant / prize_eligible` and `reasons[]` (e.g. `cost_unpriced`) tell you whether the entry is valid and what (if anything) is flagged — a `cost_unpriced` note is cosmetic, not a quality problem.

Match entries on the **make.fun handle**, not the GitHub remote owner — the repo may live under an org or a different login than the bounty handle, so matching the wrong identifier returns "not found" even though the entry is ranked.

## Deciding whether an improvement is worth a resubmit

Because a resubmit replaces the final, the gate is "is the new candidate provably stronger", not "did I change something":

1. Read the current `rank` / `values.judge` as the baseline (above).
2. Read the top of the leaderboard to see what the judge is rewarding for THIS bounty — the top entries' `title` strings usually state the winning pattern explicitly (e.g. held-out-fitted value terms, peer-calibrated pricing, full-protocol coverage vs a fixed-formula model).
3. Estimate whether the planned change moves the scored metric by more than the noise floor. A cosmetic/UI change on a model-scored bounty will not close a large rank gap; say so rather than spending the final slot on it.
