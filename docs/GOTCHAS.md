# Gotcha & Pelajaran make.dot.fun

Sumber pengetahuan dari skill + riwayat submission. Perbarui tiap kali menang/kalah.

## Pitfall historis (sumber reject)
- **Reject 6x (26 Nov)** kebanyakan **pelanggaran PROSES**, bukan kualitas konten.
- 5 dari 6 reject = langgar gate server. `HTTP 202` = intake, bukan valid.
- **`thinking_in_window`**: SEMUA timestamp sesi harus ≥ `opens_at`. Sesi yang mulai
  sebelum listing buka = gagal walau selisih hanya menit (kasus nyata: 172 ts s.d.
  1j12m sebelum opens_at).
- **`run_completes`**: grader sembunyikan stdout/stderr, hanya laporkan "exit code 1".
  Selalu uji sendiri: no-args + empty-stdin. Bungkus top-level.
- **`thinking_revised`**: entrypoint dari ≥2 assistant messages (tulis lalu edit, ubah
  byte nyata). Write-sekali = FAIL.
- **`thinking_own_work`**: ≥30% authored, ≤40% unwritten, ≥1 file ditulis ≥2 message.

## API gotcha
- Respons list = `{"items":[...],"next_cursor":...}`, BUKAN bare list.
- `entryFeeUsd` TIDAK bisa dipercaya sebagai gate free/paid — verifikasi manual.
- `GET /api/competitions?q=` DIABAIKAN (bukan endpoint search).
- `status --submission` butuh UUID penuh (prefix = no match).
- `--commit` butuh SHA 40-char penuh.
- **2 cap terpisah 5/UTC-day** (global antar-bounty + per-competition), reset 00:00 UTC.
- Keypair CLI = array 64 int; address = base58 32-byte TERAKHIR (bukan 64-byte penuh).
- Jangan pernah print API key (ikut ter-upload ke repo).

## Keputusan user
- Skip bounty berbayar; prioritaskan fresh + free + least-polluted.
- One-liner: boleh submit draft kuat tanpa loop 10x.
- Game/engine: wajib ≥10 iterasi.
- JANGAN catat entri/submit per-bounty ke memory (keputusan user) — status otoritatif
  ada di profil make.fun, bukan di memory.

## Kelemahan pipeline lama (ditemukan saat inventaris 27 Nov)
- **10 dari 23 entry lokal tidak tercatat `done`** — pipeline lama bocor state.
  Folder entry dibuat tapi tak pernah masuk `done.txt`/receipt (detail di
  `bounties/RECONCILIATION.md`).
- Tidak ada registrasi cron aktif di host untuk script mkf, padahal komentar script
  menyebut "cron every 15m" — pipeline otomatis mungkin tidak jalan.
- Tidak ada status per-submission lokal (submitted/graded/rejected) → sulit belajar
  dari hasil. Karena itu repo ini menyimpan `bounties/registry.json` + receipt.
