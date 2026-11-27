# Pipeline 6 Langkah — make.dot.fun

Setiap bounty melewati 6 tahap. **Jangan loncat tahap.** Setiap tahap punya
*gerbang lolos* (exit criteria) — kalau gagal, tidak lanjut.

---

## 1. Scout (cari bounty baru)

**Tujuan:** temukan bounty layak dikerjakan.

**Cara:**
- Tarik daftar bounty aktif dari API make.fun (kategori humor).
- Dedup vs `scripts/mkf_seen_bounties.txt` (yang sudah dikerjakan/tertutup).
- Saring: brief jelas, hadiah layak, deadline masih cukup, kuota submit tersisa.

**Gerbang lolos:**
- [ ] Brief + hadiah + deadline tercatat.
- [ ] Belum pernah dikerjakan (tidak ada di seen list).
- [ ] Estimasi usaha ≤ hadiah × faktor kemungkinan menang.

**Output:** entri baru di `bounties/<slug>/brief.md`.

---

## 2. Riset

**Tujuan:** pahami apa yang dinilai & contoh pemenang.

**Cara:**
- Bedah brief: kategori, gaya humor, larangan, format output.
- Kumpulkan contoh entry top / pemenang kategori serupa.
- Catat pola pemenang: panjang, tone, jenis punchline.

**Gerbang lolos:**
- [ ] Tahu **apa yang dinilai juri** (dari brief).
- [ ] Punya ≥ 2 contoh referensi top.
- [ ] Tahu larangan/aturan (jangan menyalin, no NSFW, dsb).

**Output:** bagian "Riset" di `bounties/<slug>/brief.md`.

---

## 3. Build

**Tujuan:** tulis entrypoint dari nol.

**Cara:**
- Tulis `main.py` (atau `index.ts`) **fresh** — jangan copy entry lama.
- Baca input dari **stdin**, tulis hasil ke **stdout**.
- Keliling top-level: program **harus exit 0** bahkan saat input kosong/aneh.

**Gerbang lolos:**
- [ ] `python3 main.py` (no-args, stdin kosong) → exit 0.
- [ ] `python3 main.py <<< "prompt contoh"` → output masuk akal.
- [ ] Tidak ada traceback / stderr crash.

**Output:** `bounties/<slug>/main.py` (atau `index.ts`).

---

## 4. Uji (skor + lawan top)

**Tujuan:** pastikan kualitas ≥ target sebelum buang kuota submit.

**Cara:**
- Jalankan `jury/score.py <entry>` → dapat skor model juri (0–100).
- Bandingkan dengan **target mock** (lihat `jury/MODEL.md`).
- Uji lawan yang top: bandingkan punchline/struktur dengan referensi dari Riset.

**Gerbang lolos:**
- [ ] Skor model juri ≥ **target mock** (default 78).
- [ ] Tidak kalah di dimensi dominan vs contoh top.
- [ ] Lolos uji no-args + empty-stdin + stress (input panjang).

**Output:** `bounties/<slug>/score.md` (skor per dimensi).

---

## 5. Verifikasi (pre-submit guard)

**Tujuan:** cek 3 gerbang proses yang tak terlihat dari receipt.

**Cara:** jalankan `scripts/mkf_presubmit_guard.py` (di-mirror ke `pipeline/guard.py`).

Tiga gerbang:
1. **`thinking_revised`** — entrypoint ditulis lalu **diedit ulang** (≥2 pesan asisten,
   ada perubahan byte nyata).
2. **`run_completes`** — program **exit 0** pada no-args + empty-stdin.
3. **`thinking_in_window`** — **semua** timestamp sesi ≥ `opens_at` bounty.

**Gerbang lolos:**
- [ ] `guard.py` exit code 0 (semua gerbang hijau).
- [ ] rc ≠ 0 → **JANGAN submit.** Perbaiki dulu.

**Output:** log guard hijau.

---

## 6. Submit & Belajar

**Tujuan:** kirim, lalu ekstrak pelajaran.

**Cara:**
- Submit via `scripts/mkf_submit_entry.sh`.
- **HTTP 202 = intake, bukan valid** — cek status nyata setelahnya.
- Catat receipt + hasil (menang/kalah/score) + 1 pelajaran.

**Gerbang lolos:**
- [ ] Receipt tersimpan di `bounties/<slug>/receipt.md`.
- [ ] Status akhir tercatat (bukan cuma 202).
- [ ] ≥ 1 pelajaran tertulis untuk bounty berikutnya.

**Output:** `bounties/<slug>/receipt.md` + update `docs/LESSONS.md`.
