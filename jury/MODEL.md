# Model Juri make.dot.fun

Model ini **mensimulasikan** cara juri menilai entry humor make.dot.fun, supaya kita
bisa memfilter draft sebelum menghabiskan kuota submit. Ini **bukan** algoritma resmi
make.fun — ini proxy internal berdasarkan pola pemenang yang kami amati.

## Dimensi & bobot

Skor akhir 0–100. Lima dimensi, masing-masing 0–100, lalu bobot:

| Dimensi | Bobot | Arti |
|---------|-------|------|
| **Humor** | 35% | Seberapa lucu inti jokes-nya (punchline, timing). |
| **Kejutan** | 25% | Twist/punchline tak terduga; hindari klise. |
| **Kebersihan** | 15% | Gramatika, rapi, tanpa typo, format bersih. |
| **Kepatuhan** | 15% | Patuh brief: kategori, panjang, larangan. |
| **Keaslian** | 10% | Orisinal; bukan daur ulang/meme basi. |

```
skor = 0.35*humor + 0.25*kejutan + 0.15*kebersihan + 0.15*kepatuhan + 0.10*keaslian
```

## Kalibrasi (angka yang saya tetapkan)

- **Penalti klise:** −15 dari kejutan jika memakai template punchline yang sudah umum
  (mis. "…that's what she said", format "AI: I can't do that").
- **Penalti panjang:** −10 dari kebersihan jika melewati batas karakter kategori (ceklis
  per-kategori di `jury/limits.py`).
- **Bonus topicality:** +5 dari kejutan jika menyentuh topik/insider yang relevan konteks
  (tapi bukan meme basi).
- **Gate kepatuhan:** jika melanggar larangan keras brief (NSFW, salah kategori), skor
  kepatuhan = 0 → otomatis gagal target berapa pun dimensi lain.

## Target mock (angka yang saya tetapkan)

Untuk **submit**, draft harus:

| Metrik | Target | Arti |
|--------|--------|------|
| **Skor total** | **≥ 78** | ambang minimum untuk layak submit. |
| **Humor** | ≥ 80 | dimensi dominan; tak boleh jadi titik lemah. |
| **Kejutan** | ≥ 75 | harus ada twist, bukan punchline klise. |
| **Kepatuhan** | = 100 | gate keras; harus patuh brief penuh. |
| **Selisih vs top** | tidak kalah di humor | bandingkan dengan referensi top dari Riset. |

Angka 78 dipilih karena: dari catatan submission kami, entry yang lolos ke shortlist
umumnya solid di humor+kejutan dan bersih secara teknis; di bawah ~78 biasanya ada
kelemahan jelas di humor ATAU melanggar aturan. Kalibrasi ini akan **direvisi** tiap
kali kita menang/kalah — catat di `docs/LESSONS.md`.

## Cara pakai

```bash
python3 jury/score.py bounties/<slug>/main.py --category <kategori>
```

Keluaran: skor per dimensi + skor total + PASS/FAIL terhadap target mock.
Model menilai via heuristik + (opsional) LLM; heuristik menangkap hal mekanis
(panjang, klise, typo), LLM menilai kelucuan.

## Batasan jujur

Model ini **proxy**, bukan juri sungguhan. Skor tinggi ≠ pasti menang; skor rendah
hampir pasti bukan pemenang. Gunakan sebagai **filter murah** sebelum submit, bukan
jaminan.
