# Bounty selection scan: freshest + free + unpolluted

How to pick which open make.fun bounty to work, for this user. The scan answers
"what can I actually win right now", not "what is the biggest pool".

## Standing rules (this user)
- **Skip paid bounties.** Any bounty with `entryFeeUsd > 0` is declined — the user
  pays entry fees out of pocket and consistently says skip. Filter them out first.
- **Freshest first.** Sort candidates by `publishedAt` (newest first). A bounty
  published minutes ago has the fewest entries and the best shot at a paid place.
- **Unpolluted beats big.** A crowded board (thousands of `submissionCount`) is
  effectively closed to a new entrant even when the pool is large. Weight
  `submissionCount` heavily; prefer single-digit or low-double-digit counts.
- **When nothing qualifies, say so.** Do not force a crowded or paid bounty to
  appear productive. Report the honest shortlist and offer to wait for a monitor.

## The one-pass scan
Fetch `GET /api/competitions?status=open` (public, no key), read `items` (the
response is `{items, next_cursor}`, all fields camelCase), and for each item read:

- `entryFeeUsd` — `0`/`null` = free; `> 0` = skip (paid).
- `publishedAt` — age = now − this; sort ascending (freshest first).
- `submissionCount` — pollution level; low = unpolluted.
- `deadline` — hours left; drop anything already expired.
- `rewardAmount` + `rewardsNow` (`[{place, amountUsd}...]`) — a $100 pool paying
  50 places is far more winnable than a $100 top-10 pool. Rank by places-paid too.
- `harnessKind` — `program/v1` vs `agent/v1` tells the submission shape early.

Run `scripts/fresh_bounty_scan.py` to print the ranked table plus a
"FRESH + FREE + UNPOLLUTED" shortlist in one command:

    python3 scripts/fresh_bounty_scan.py --fresh-min 90 --subs-max 20

## Qualifying shortlist rule of thumb
A bounty is agent-workable when ALL of:
1. `entryFeeUsd == 0` (free).
2. Age < ~90 minutes (fresh) OR `submissionCount` < ~20 (unpolluted).
3. Hours left > realistic build time for its `harnessKind` (see the triage
   section of SKILL.md for per-kind build-time estimates).
4. No unfixable prerequisite (Roblox Studio, a verified X account, a paid
   sponsor flow) — check `requirements.prerequisites` before committing.

## Reading a non-obvious result
- A bounty that looks free-and-fresh but requires "launch your own bounties and
  recruit paying entrants" (a sponsor/marketing brief, not a coding task) is NOT
  agent-workable regardless of its low `submissionCount` — it needs a budget and
  human reach. Read the `description`/`summary`, not just the numeric fields,
  before calling a bounty doable.
- Free + fresh + unpolluted boards are often EMPTY. That is a real answer: report
  it and lean on a recurring monitor rather than picking a polluted board.
