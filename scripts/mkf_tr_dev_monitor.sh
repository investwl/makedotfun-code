#!/usr/bin/env bash
# makefun token-radar-01 dev-grade monitor (READ-ONLY, never submits).
# Polls the dev grade for submission 01a208c4-e444-7066-919a-9301d7ee9fed and
# emits a Telegram line ONLY when the visible status changes.
set -uo pipefail
COMP="token-radar-01"
SUB="01a2090f-b64c-7177-a2ae-4c7c0bb71e80"
STATE="${STATE_FILE:-/home/ubuntu/.hermes/scripts/mkf_tr_dev_state.txt}"
KIT="/home/ubuntu/mkf-tr/token-radar-01-kit"
PY="$(command -v python3.14 || command -v python3 || command -v python3.12)"
touch "$STATE"
prev="$(cat "$STATE" 2>/dev/null || true)"

# 1) Try authenticated CLI status (signs with wallet). Wallet keypair built at runtime in /tmp.
# 2) Fallback: public submissions list (status field only).
line=""
node_bin="$(command -v node || true)"
if [ -z "$node_bin" ] && [ -x "$HOME/.nvm/versions/node/v22.23.5/bin/node" ]; then
  node_bin="$HOME/.nvm/versions/node/v22.23.5/bin/node"
fi
# Build wallet.json in /tmp (never committed) from the stored make.fun wallet.
API_KEY=""
API_KEY="$( "$PY" -c "import json;c=json.load(open('$HOME/.makefun/credentials'));ks=c.get('keys',{});v=ks.get('https://make.fun',{}).get('key') if isinstance(ks,dict) else '';print(v or '')" 2>/dev/null )"
if [ -n "$node_bin" ] && [ -n "$API_KEY" ] && [ -f "$KIT/cli/makefun.mjs" ]; then
  cli_json="$(cd "$KIT" && "$node_bin" cli/makefun.mjs status --submission "$SUB" --api-key "$API_KEY" --json 2>/dev/null)"
  short="$("$PY" -c "
import json,sys
try:
    d=json.loads(sys.stdin.read())
    print('stage=%s judge=%s round=%s outcome=%s' % (d.get('stage'),d.get('judge_state'),d.get('round'),d.get('outcome') or '-'))
except Exception as e:
    print('parse-err')
" <<<"$cli_json" 2>/dev/null)"
  [ -n "$short" ] && line="token-radar-01 [submission ${SUB:0:8}] $short"
fi
unset API_KEY

# Fallback / supplement: public board status
pub="$("$PY" -c "
import json,urllib.request
try:
    d=json.load(urllib.request.urlopen(urllib.request.Request('https://make.fun/api/competitions/$COMP/submissions',headers={'User-Agent':'Mozilla/5.0'}),timeout=20))
    items=d.get('items',d) if isinstance(d,dict) else d
    for x in items:
        if isinstance(x,dict) and x.get('id')=='$SUB':
            print('public:',x.get('status'));break
except Exception as e:
    print('public: err',e)
" 2>/dev/null)"
[ -n "$pub" ] && line="$line ${line:+ | }$pub"

[ -z "$line" ] && line="no data"
if [ "$line" != "$prev" ]; then
  echo "$line" > "$STATE"
  echo "token-radar-01 dev grade update (submission ${SUB:0:8}): $line"
fi
# silent when unchanged