#!/usr/bin/env python3
"""Scan make.fun open bounties: freshest-first, FREE-only, flag pollution.

Standing selection rule (user): skip paid bounties (entryFeeUsd > 0); prefer the
newest free bounty with the fewest submissions. Prints a ranked table.

Usage:
  python3 fresh_bounty_scan.py                 # all open, freshest first
  python3 fresh_bounty_scan.py --fresh-min 90  # only bounties < 90 min old
  python3 fresh_bounty_scan.py --subs-max 20   # only < 20 submissions (unpolluted)
Stdlib only (json/urllib/datetime). Read-only; no API key needed.
"""
import argparse, datetime, json, urllib.request

API = "https://make.fun/api/competitions?status=open"


def get(url):
    return json.loads(urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25
    ).read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh-min", type=int, default=0, help="only bounties younger than N minutes")
    ap.add_argument("--subs-max", type=int, default=0, help="only bounties with fewer than N submissions")
    args = ap.parse_args()

    now = datetime.datetime.now(datetime.timezone.utc)

    def age_min(iso):
        return (now - datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds() / 60.0

    def hours_left(iso):
        return (datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")) - now).total_seconds() / 3600.0

    rows = []
    for c in get(API).get("items", []):
        fee = float(c.get("entryFeeUsd") or 0)
        am = age_min(c["publishedAt"])
        rows.append({
            "slug": c["slug"], "title": c["title"], "kind": c.get("harnessKind"),
            "reward": c.get("rewardAmount"), "fee": fee,
            "subs": c.get("submissionCount") or 0, "age": int(am),
            "left": round(hours_left(c["deadline"]), 1),
        })

    if args.fresh_min:
        rows = [r for r in rows if r["age"] <= args.fresh_min]
    if args.subs_max:
        rows = [r for r in rows if r["subs"] < args.subs_max]

    rows.sort(key=lambda r: r["age"])
    print(f"{'AGE_m':>6} {'LEFT_h':>7} {'$':>5} {'SUBS':>7} {'FEE':>5} {'KIND':<14} SLUG — TITLE")
    for r in rows:
        fee_txt = "FREE" if r["fee"] == 0 else f"${r['fee']}"
        print(f"{r['age']:>6} {r['left']:>7} {r['reward']:>5} {r['subs']:>7} "
              f"{fee_txt:>5} {str(r['kind']):<14} "
              f"{r['slug'][:36]} — {r['title'][:40]}")

    picks = [r for r in rows if r["fee"] == 0 and r["subs"] <= 15 and r["left"] > 0]
    if picks:
        print("\nFRESH + FREE + UNPOLLUTED (agent-workable):")
        for r in picks:
            print(f"  * {r['slug']}  ${r['reward']}  {r['age']}m old  {r['subs']} subs  "
                  f"{r['left']}h left  https://make.fun/bounty/{r['slug']}")
    else:
        print("\nNo free + fresh + unpolluted bounty right now.")


if __name__ == "__main__":
    main()
