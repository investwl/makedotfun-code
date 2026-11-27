#!/usr/bin/env bash
# make.fun AUTO-ENTER detector: find NEW free bounties and queue the automatable ones.
# - Only FREE bounties (entryFeeUsd 0/None).
# - Skips: social-post/video bounties (need TikTok/X creds we don't have), growth bounties
#   (need capital), and already-queued/done slugs.
# - Appends NEW eligible slugs to the queue file; prints them for Telegram.
set -uo pipefail
STATE_DIR="${MKF_STATE_DIR:-/home/ubuntu/.hermes/scripts/mkf_autoenter}"
QUEUE="$STATE_DIR/queue.txt"
DONE="$STATE_DIR/done.txt"
SEEN="$STATE_DIR/seen.txt"
ACTIVE="$STATE_DIR/active.txt"
mkdir -p "$STATE_DIR"; touch "$QUEUE" "$DONE" "$SEEN" "$ACTIVE"
PY="$(command -v python3.14 || command -v python3 || command -v python3.12)"

"$PY" - <<'PYEOF'
import json, urllib.request, os, re
from datetime import datetime, timezone
STATE=os.environ.get("MKF_STATE_DIR","/home/ubuntu/.hermes/scripts/mkf_autoenter")
QUEUE=os.path.join(STATE,"queue.txt"); DONE=os.path.join(STATE,"done.txt"); SEEN=os.path.join(STATE,"seen.txt")
ACTIVE=os.path.join(STATE,"active.txt")
queued=set(open(QUEUE).read().split()); done=set(open(DONE).read().split()); seen=set(open(SEEN).read().split())
active=set(open(ACTIVE).read().split()) if os.path.exists(ACTIVE) else set()
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=25).read().decode())
def hours_left(s):
    if not s: return None
    try: dl=datetime.fromisoformat(s.replace("Z","+00:00"))
    except Exception: return None
    return (dl-datetime.now(timezone.utc)).total_seconds()/3600
# Bounties needing social/video creds or capital -> never auto-enter
SKIP=re.compile(r"tiktok|x-|twitter|post-|bring-the-humans|bounty-entrants|gta6-meme", re.I)
comps=get("https://make.fun/api/competitions?status=open")
items=comps.get("items",comps)
new=[]
for c in items:
    slug=c.get("slug"); title=c.get("title","")
    fee=c.get("entryFeeUsd")
    free = fee in (0,None,"0","free")
    hl=hours_left(c.get("closesAt") or c.get("deadline"))
    if not free: continue
    if slug in queued or slug in done or slug in seen or slug in active: continue
    if SKIP.search(slug) or SKIP.search(title):
        seen.add(slug); continue          # mark seen, never queue
    if hl is not None and hl < 6:          # too little time to do 10 iterations
        seen.add(slug); continue
    new.append((slug, c.get("rewardAmount"), hl))
for slug,rw,hl in sorted(new,key=lambda x:(-(x[2] or 0))):
    with open(QUEUE,"a") as f: f.write(slug+"\n")
    seen.add(slug)
open(SEEN,"w").write("\n".join(sorted(seen))+"\n")
if new:
    print("NEW eligible free bounties queued:")
    for slug,rw,hl in sorted(new,key=lambda x:(-(x[2] or 0))):
        hlv = f"{hl:.0f}h left" if hl is not None else "no deadline"
        print(f"  - {slug} | ${rw} | {hlv}")
else:
    print("")   # silent when nothing new
PYEOF