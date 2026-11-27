# make.dot.fun — Pipeline Code & Workflow

Repo ini menyimpan **kode, workflow, skill, dan model juri** untuk memenangkan bounty di [make.dot.fun](https://make.fun).

## Filosofi (3 kunci)

1. **Tulis dari nol** — jangan daur ulang entry lama; setiap bounty dijawab fresh.
2. **Uji lawan yang top** — bandingkan draft dengan pemenang/juara sebelum submit.
3. **Jangan submit sebelum semua check lolos** — pre-submit gate wajib hijau semua.

## Workflow 6 langkah

Lihat [workflow/PIPELINE.md](workflow/PIPELINE.md). Ringkas:

| # | Tahap | Output | Gerbang lolos |
|---|-------|--------|----------------|
| 1 | **Scout** | daftar bounty baru layak | ada brief + hadiah + deadline jelas |
| 2 | **Riset** | brief terurai + contoh top | tahu gaya & apa yang dinilai |
| 3 | **Build** | entrypoint `main.py`/`index.ts` | jalan `python3 main.py` tanpa error |
| 4 | **Uji** | skor model juri + vs top | skor ≥ target mock |
| 5 | **Verifikasi** | pre-submit guard hijau | window + exit-0 + revisi OK |
| 6 | **Submit & Belajar** | receipt + pelajaran | tercatat di `bounties/` |

## Model juri

Lihat [jury/MODEL.md](jury/MODEL.md). Model mensimulasikan penilaian make.dot.fun
(humor, kejutan, kebersihan, kepatuhan) dengan bobot + kalibrasi.

## Struktur

```
workflow/    pipeline 6 langkah + checklist gerbang
jury/        model juri + kalibrasi + target mock
skills/      skill makefun-bounty (di-mirror dari Hermes)
pipeline/    kode inti: scout, build, test-vs-top, guard
scripts/     script operasional (monitor, submit, dsb.)
bounties/    catatan per-bounty: brief, draft, skor, receipt, pelajaran
docs/        catatan proses & keputusan
```

## Prinsip penting (dari pengalaman)

- Kebanyakan reject dulu bukan karena kualitas konten, tapi **pelanggaran proses**
  (window submit, exit code, revisi). Karena itu gerbang Verifikasi itu wajib.
- Receipt HTTP `202` = **intake**, bukan berarti valid — cek status nyata setelahnya.
