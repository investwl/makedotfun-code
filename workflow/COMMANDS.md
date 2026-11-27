# Peta Workflow → Perintah Nyata

Workflow 6-langkah dipetakan ke perintah/endpoint **sungguhan** make.dot.fun.
Ini koreksi dari asumsi awal — entry Python **tidak membaca stdin**; ia menulis
`output/entry.txt` + `print`, memilih dari daftar kandidat via `score()` internal.

## 1. Scout — cari bounty baru
```
GET https://make.fun/api/competitions?status=open     # publik, UA Mozilla/5.0
```
Script: `scripts/mkf_fresh_monitor.sh` (cron 15m, emit hanya yang baru).
Dedup vs `scripts/mkf_seen_bounties.txt` (1 slug/baris).
Filter: `entryFeeUsd` 0/None (tapi TIDAK bisa dipercaya 100% — cek manual).
Skip: sosial/video/growth, `<6 jam` ke deadline.

## 2. Riset — bedah brief + contoh top
```
GET https://make.fun/api/competitions/<slug>/requirements   # publik
GET https://make.fun/api/competitions/<slug>                # +rewardsNow
GET https://make.fun/api/competitions/<slug>/submissions    # top ~50
GET https://make.fun/api/competitions/<slug>/leaderboard    # publik
```
Catat: kategori, batas panjang, larangan, gaya pemenang.
NOTE: `/standings` dan `/entries` BUKAN route. `GET /api/competitions?q=` DIABAIKAN.

## 3. Build — tulis entry dari nol
Template: `skills/makefun-bounty/templates/oneliner-main.py`.
Pola: `CANDIDATES` → `score()` (rating kata "COMEDY") → `choose()` → `write_entry()`.
- Tulis ke `output/entry.txt` (fallback `/output/entry.txt` saat PermissionError).
- `print(text)` ke stdout. **Wajib exit 0** bahkan saat edge case.
- Keliling top-level dengan `raise SystemExit(main())`.

## 4. Uji — skor model juri + lawan top
```
python3 jury/score.py bounties/<slug>/main.py --category <kategori>
```
Target mock: total ≥78, humor ≥80, kejutan ≥75, kepatuhan =100.
Bandingkan punchline vs contoh top dari step 2.

## 5. Verifikasi — pre-submit guard (3 gate server)
```
python3 scripts/mkf_presubmit_guard.py --bundle <bundle.json> \
    --entrypoint <main.py> [--repo <dir>] [--opens-at <iso>]
```
3 gate yang dulu menolak entry nyata:
1. `thinking_in_window` — session `first_at` ≥ `opens_at`.
2. `run_completes` — exit 0 pada no-args & empty-stdin.
3. `thinking_revised` — (ADVISORY) entrypoint dari ≥2 assistant messages.
**rc ≠ 0 → JANGAN submit.**
Gate lain di server: `thinking_own_work`, `transcripts_witnessed`,
`thinking_reproduces`, `thinking_wellformed`.

## 6. Submit & Belajar
```
bash scripts/mkf_submit_entry.sh SLUG KIT REPO REPO_URL FULL_SHA TITLE
# butuh env: MKF_BUNDLE, MKF_EVIDENCE_DIR; opsional MKF_ENTRYPOINT, MKF_OPENS_AT
```
Di dalamnya: guard → `makefun check` → `makefun submit` (Node + keypair wallet).
**HTTP 202 = intake, BUKAN valid.** Cek status nyata:
```
node cli/makefun.mjs status --submission <UUID> --api-key <KEY> --json  # UUID penuh
```
Verifikasi otoritatif: profil `https://make.fun/u/<handle>` (blok Record+Solutions).
Catat receipt + 1 pelajaran → `bounties/<slug>/` + `docs/LESSONS.md`.
