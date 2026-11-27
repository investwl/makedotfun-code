#!/bin/bash
# make.fun fresh-bounty monitor (cron every 15m).
# Emits ONLY never-seen-before bounties, split FREE (agent-workable) vs PAID (skip).
# Deterministic + silent when nothing genuinely new -> cron monitor-gate stays quiet.
set -euo pipefail
STATE="/home/ubuntu/.hermes/scripts/mkf_seen_bounties.txt"
touch "$STATE"
FRESH_MIN="${FRESH_MIN:-180}"
PY="$(command -v python3.14 || command -v python3 || command -v python3.12)"
"$PY" - "$FRESH_MIN" "$STATE" <<'PYEOF'
import sys, json, urllib.request, datetime
fresh_min=int(sys.argv[1]); state=sys.argv[2]
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=25).read().decode())
d=get("https://make.fun/api/competitions?status=open")
now=datetime.datetime.now(datetime.timezone.utc)
def age_min(iso):
    t=datetime.datetime.fromisoformat(iso.replace("Z","+00:00"))
    return (now-t).total_seconds()/60.0
def left_h(iso):
    t=datetime.datetime.fromisoformat(iso.replace("Z","+00:00"))
    return round((t-now).total_seconds()/3600,1)
seen=set(open(state).read().split())
free=[]; paid=[]
for c in d.get("items",[]):
    slug=c["slug"]
    am=age_min(c["publishedAt"])
    if slug in seen or am>fresh_min:
        continue
    fee=float(c.get("entryFeeUsd") or 0)
    rec=dict(slug=slug,title=c["title"],reward=c.get("rewardAmount"),fee=fee,
             subs=c.get("submissionCount") or 0,age=int(am),left=left_h(c["deadline"]))
    (free if fee==0 else paid).append(rec)
    seen.add(slug)
prev=set(open(state).read().split())
if seen-prev:
    open(state,"w").write("\n".join(sorted(seen))+"\n")
if not free and not paid:
    print()
else:
    if free:
        print("## 🟢 NEW + FREE (agent-workable)")
        for r in sorted(free,key=lambda x:x["age"]):
            print(f"- **{r['slug']}** — {r['title']}\n  ${r['reward']} · {r['age']}m old · {r['subs']} subs · {r['left']}h left · https://make.fun/bounty/{r['slug']}")
    if paid:
        print("## 💰 NEW but PAID (skip per rule)")
        for r in sorted(paid,key=lambda x:x["age"]):
            print(f"- {r['slug']} — ${r['reward']} · fee ${r['fee']} · {r['subs']} subs · {r['age']}m old")
PYEOF
