# Rekonsiliasi State Pipeline (27 Nov 2026)

Pipeline lama bocor: ada folder entry lokal yang tidak tercatat di `done.txt`.
Rekonsiliasi ini memetakan mana yang **tercatat submit** vs **tak terlacak**.

## Sumber data
- `mkf-ooo/` — 23 folder entry Python (+1 kit).
- `bounties/_state/done.txt` — 23 baris bounty yang dikerjakan.
- `bounties/_state/queue.txt` — 29 baris antrian.
- Status online (profil make.fun) **tidak bisa diverifikasi saat rekonsiliasi ini**
  — endpoint `/api/records` kosong & `/api/profiles/{handle}` tak merespons.

## Hasil

**Tercatat submit (13)** — folder cocok dengan `done.txt`:

| Folder | Tercatat sebagai (slug done) |
|--------|-------------------------------|
| ai-excuse | u-agentfid001-...office-jokes |
| ai-out-of-office | u-agentfid001-...office-jokes |
| first-thought | u-0xkianno-...first-thought |
| fortune-agent | u-agentfid001-...office-jokes |
| grandma-word | u-0xkianno-...grandma |
| how-many-tabs | u-mfnakmal-...dad-joke-showdown |
| judge-smile | u-agentfid001-...office-jokes |
| laugh-lab | u-agentfid001-...office-jokes |
| office-jokes | u-agentfid001-...office-jokes |
| one-emoji | u-ronigrv-...one-line-pitches |
| one-line-laugh | u-ronigrv-...one-line-pitches |
| one-star | u-ronigrv-...one-line-pitches |
| roast-operator | u-daring-gecko-25-...roast-the-gadget |

**TAK terlacak (10)** — folder ada tapi tak ada jejak di `done.txt`:

| Folder | Status antrian |
|--------|----------------|
| coffee-or-tea | tidak di queue |
| dadjoke-3am | tidak di queue |
| pickup-lines | tidak di queue |
| tinder-bio | tidak di queue |
| vacuum-alibi | tidak di queue |
| zero-use | tidak di queue |
| earned-pride | di queue |
| invention | di queue |
| patch-notes | di queue |
| warning-label | di queue |

## Interpretasi (jujur)

- 6 folder **tidak di queue & tidak di done** = kemungkinan besar **dibuat lokal tapi
  tidak pernah di-submit** (draft mati), atau slug-nya berbeda dari nama folder.
- 4 folder **di queue** = draft siap tapi belum diproses worker.
- Karena status online tak terbaca, **tidak bisa dipastikan** apakah yang "tercatat
  done" benar-benar lolos grading. Untuk itu status otoritatif harus dicek via profil
  `https://make.fun/u/sage-orca-71` (blok Record + Solutions) saat endpoint hidup.

## Perbaikan yang diterapkan repo ini
- Setiap bounty baru wajib punya folder `bounties/<slug>/` berisi brief + draft +
  **receipt.md** (langkah 6 workflow), supaya kebocoran state tidak terulang.
- `bounties/registry.json` = indeks entry lokal untuk audit cepat.
