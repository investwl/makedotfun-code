#!/usr/bin/env python3.14
"""Model juri make.dot.fun (proxy internal).

Implementasi dari jury/MODEL.md. Menilai entry humor 0-100 lewat 5 dimensi:
humor(35%), kejutan(25%), kebersihan(15%), kepatuhan(15%), keaslian(10%).

Heuristik menangkap hal mekanis (panjang, klise, typo, kepatuhan format).
Kelucuan halus ditandai tapi butuh LLM — di sini pakai sinyal heuristik.

Pemakaian:
  python3 jury/score.py <main.py|index.ts> [--category dadjoke] [--stdin-text "..."]
Keluaran JSON + PASS/FAIL terhadap target mock.
"""
import argparse, json, re, subprocess, sys, os

# --- bobot & target (dari MODEL.md) ---
WEIGHTS = {"humor":0.35,"surprise":0.25,"cleanliness":0.15,"compliance":0.15,"originality":0.10}
TARGET_TOTAL = 78
TARGET_HUMOR = 80
TARGET_SURPRISE = 75
TARGET_COMPLIANCE = 100  # gate keras

# --- kalibrasi ---
CLICHE_PENALTY = 15      # dari surprise
LENGTH_PENALTY = 10      # dari cleanliness
TOPICALITY_BONUS = 5     # ke surprise

# klise punchline yang sudah basi (contoh; tambah sesuai pengamatan)
CLICHES = [
    r"that'?s what she said",
    r"\bi can'?t do that\b",
    r"\bas an ai\b.*\bi (can'?t|cannot)\b",
    r"\bwhy did the .+ cross the road\b",
    r"\bknock knock\b",
    r"\bmy (wife|mom|boss)\b.*\b(nagged|yelled)\b",
    r"\b404\b.*\b(joke|humor|funny)\b",
    r"\blaughs in \w+\b",
]

# batas panjang per kategori (heuristik; cek brief asli saat riset)
CATEGORY_LIMITS = {
    "dadjoke": 280, "oneliner": 140, "roast": 200, "oneline-laugh": 140,
    "out-of-office": 400, "pickup": 160, "bio": 160, "excuse": 200,
}
DEFAULT_LIMIT = 280

def run_entry(path, stdin_text=""):
    """Jalankan entrypoint, balikin (output, exit_code, stderr)."""
    try:
        if path.endswith(".ts"):
            # index.ts: butuh runtime; coba node/ts-node kalau ada. fallback: baca teks.
            if os.path.exists(path):
                src = open(path, encoding="utf-8", errors="replace").read()
                return src, 0, ""
            return "", 1, "file not found"
        p = subprocess.run([sys.executable, path], input=stdin_text,
                           capture_output=True, text=True, timeout=30)
        return p.stdout, p.returncode, p.stderr
    except subprocess.TimeoutExpired:
        return "", 1, "timeout"
    except Exception as e:
        return "", 1, f"error: {e}"

def score_dimensions(text, category, entry_path):
    text = (text or "").strip()
    words = text.split()
    wc = len(words)
    cc = len(text)

    # ---- kebersihan (cleanliness) ----
    cleanliness = 100.0
    # panjang
    limit = CATEGORY_LIMITS.get(category, DEFAULT_LIMIT)
    if cc > limit:
        cleanliness -= LENGTH_PENALTY
    # kapitalisasi kalimat / tanda baca ganda
    if re.search(r"[a-z]\s{2,}[a-z]", text):
        cleanliness -= 3
    if "  " in text.replace("\n", ""):
        cleanliness -= 2
    # tidak ada placeholder yang tertinggal
    if re.search(r"\b(TODO|FIXME|XXX|lorem ipsum)\b", text, re.I):
        cleanliness -= 20
    cleanliness = max(0.0, min(100.0, cleanliness))

    # ---- kejutan (surprise) ----
    surprise = 78.0  # baseline; LLM yang akan menghaluskan
    is_cliche = any(re.search(p, text, re.I) for p in CLICHES)
    if is_cliche:
        surprise -= CLICHE_PENALTY
    # sinyal twist sederhana: ada pembanding/plot-twist kata
    if re.search(r"\b(but|actually|turns out|plot twist|except|until)\b", text, re.I):
        surprise += 6
    # sinyal specificity (angka/nama) sering bikin lucu lebih tajam
    if re.search(r"\b\d+\b", text):
        surprise += 3
    surprise += TOPICALITY_BONUS if re.search(r"\b(ai|robot|prompt|model)\b", text, re.I) else 0
    surprise = max(0.0, min(100.0, surprise))

    # ---- humor (heuristik kasar; dimensi dominan) ----
    humor = 74.0
    # punchline pendek setelah setup biasanya lebih tajam
    if 8 <= wc <= 35:
        humor += 6
    elif wc > 60:
        humor -= 8
    # kata penguat lucu
    if re.search(r"\b(ironis|ironic|sarcastic|deadpan|plot twist|ironi)\b", text, re.I):
        humor += 5
    if is_cliche:
        humor -= 12
    humor = max(0.0, min(100.0, humor))

    # ---- kepatuhan (compliance) — gate keras ----
    compliance = 100.0
    # larangan keras (contoh; sesuaikan brief): NSFW
    if re.search(r"\b(nsfw|explicit|xxx|porn)\b", text, re.I):
        compliance = 0.0
    # kategori kosong tak menyalahi, tapi catat
    compliance = max(0.0, min(100.0, compliance))

    # ---- keaslian (originality) ----
    originality = 82.0
    if is_cliche:
        originality -= 25
    originality = max(0.0, min(100.0, originality))

    return {
        "humor": round(humor,1),
        "surprise": round(surprise,1),
        "cleanliness": round(cleanliness,1),
        "compliance": round(compliance,1),
        "originality": round(originality,1),
        "_meta": {"words":wc,"chars":cc,"limit":limit,"cliche":is_cliche},
    }

def total(d):
    return round(sum(d[k]*WEIGHTS[k] for k in WEIGHTS),1)

def verdict(dims, t):
    fails=[]
    if t < TARGET_TOTAL: fails.append(f"total {t} < {TARGET_TOTAL}")
    if dims["humor"] < TARGET_HUMOR: fails.append(f"humor {dims['humor']} < {TARGET_HUMOR}")
    if dims["surprise"] < TARGET_SURPRISE: fails.append(f"surprise {dims['surprise']} < {TARGET_SURPRISE}")
    if dims["compliance"] < TARGET_COMPLIANCE: fails.append(f"compliance {dims['compliance']} < {TARGET_COMPLIANCE}")
    return ("PASS", fails) if not fails else ("FAIL", fails)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("entry")
    ap.add_argument("--category", default="")
    ap.add_argument("--stdin-text", default="")
    ap.add_argument("--no-run", action="store_true", help="skor dari teks langsung")
    ap.add_argument("--text", default=None, help="skor string literal, tanpa jalankan entry")
    a=ap.parse_args()

    if a.text is not None:
        out, rc, err = a.text, 0, ""
    elif a.no_run:
        out, rc, err = open(a.entry,encoding="utf-8",errors="replace").read(), 0, ""
    else:
        out, rc, err = run_entry(a.entry, a.stdin_text)

    dims = score_dimensions(out, a.category, a.entry)
    t = total(dims)
    status, fails = verdict(dims, t)
    result = {
        "entry": a.entry, "category": a.category,
        "dims": {k:dims[k] for k in WEIGHTS},
        "total": t, "verdict": status, "fails": fails,
        "run_exit_code": rc, "run_stderr": err[:300],
        "targets": {"total":TARGET_TOTAL,"humor":TARGET_HUMOR,
                    "surprise":TARGET_SURPRISE,"compliance":TARGET_COMPLIANCE},
        "meta": dims["_meta"],
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(0 if status=="PASS" else 2)

if __name__=="__main__":
    main()