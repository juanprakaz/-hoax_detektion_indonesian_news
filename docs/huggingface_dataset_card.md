---
language:
  - id
task_categories:
  - text-classification
tags:
  - hoax-detection
  - indonesian
  - news
  - text-classification
  - indobert
pretty_name: Dataset Deteksi Hoaks Berita Indonesia
size_categories:
  - 10K<n<100K
---

# Dataset Deteksi Hoaks Berita Indonesia

Dataset teks berita berbahasa Indonesia untuk tugas **deteksi hoaks** (tugas akhir/skripsi Teknik Informatika). Berisi dua file CSV:

| File | Baris | Ukuran | Isi |
|---|---|---|---|
| `final_merge_dataset.csv` | 80.472 | ± 216 MB | Artikel berita faktual dari Kompas, Tempo, dan Detik |
| `komdigi_hoaks.csv` | 4.188 | ± 13 MB | Artikel klarifikasi hoaks dari Komdigi (Kementerian Komunikasi dan Digital RI) |

- Kode aplikasi: [juanprakaz/-hoax_detektion_indonesian_news](https://github.com/juanprakaz/-hoax_detektion_indonesian_news)
- Bobot model: [Prakaz52/indobert-hoax-hybrid](https://huggingface.co/Prakaz52/indobert-hoax-hybrid)

## 1. `final_merge_dataset.csv`

Artikel berita faktual hasil merge dari tiga portal berita nasional.

| Kolom | Tipe | Deskripsi |
|---|---|---|
| `Judul` | string | Judul artikel |
| `Waktu` | string | Waktu terbit (format berbeda per sumber) |
| `Link` | string | URL artikel asli |
| `Content` | string | Isi teks berita (rata-rata ± 2.397 karakter) |
| `tag1`–`tag5` | string | Tag artikel dari sumber (banyak kosong) |
| `source` | string | Sumber: `kompas` (35.449), `tempo` (25.633), `detik` (19.390) |

**Catatan kualitas data:**
- **Tidak memiliki kolom label.** Dalam pemodelan, data dari portal berita ini dipakai sebagai korpus berita faktual (kelas `Faktual` = 0).
- Terdapat 13.091 `Link` duplikat dan 13.304 `Judul` duplikat — lakukan deduplikasi sebelum dipakai.
- `Content` kosong pada 9 baris.
- `tag4` kosong pada 23.616 baris dan `tag5` kosong pada 44.839 baris.
- Rentang berita 2024–2025; encoding UTF-8.

## 2. `komdigi_hoaks.csv`

Artikel klarifikasi hoaks dari situs Komdigi (`https://komdigi.go.id/berita/berita-hoaks`).

| Kolom | Tipe | Deskripsi |
|---|---|---|
| `id` | int | ID artikel |
| `url` | string | URL artikel Komdigi |
| `title` | string | Judul, umumnya diawali `[HOAKS]` |
| `slug` | string | Slug URL |
| `published_at` | string | Waktu terbit (ISO, `2024-01-27` s.d. `2026-06-26`) |
| `view_count` | int | Jumlah tampilan |
| `excerpt` | string | Ringkasan (kosong pada 3.118 baris) |
| `body_html` | string | Isi artikel dalam HTML |
| `body_text` | string | Isi artikel dalam teks biasa — klaim hoaks + penjelasan |
| `main_image_url` | string | URL gambar utama (kosong pada 5 baris) |
| `category` | string | Semua baris bernilai `Klarifikasi Hoaks` |
| `tags` | string | Tag (kosong pada 2.434 baris) |
| `topics` | string | Topik |

Data ini merepresentasikan kelas `Hoaks` = 1.

## Cara Memuat

Dengan library `datasets`:

```python
from datasets import load_dataset

faktual = load_dataset(
    "Prakaz52/dataset-hoaks-indonesia",
    data_files="final_merge_dataset.csv",
    split="train",
)
komdigi = load_dataset(
    "Prakaz52/dataset-hoaks-indonesia",
    data_files="komdigi_hoaks.csv",
    split="train",
)

print(faktual[0]["Judul"])
print(komdigi[0]["title"])
```

Dengan `pandas` (tanpa `datasets`):

```python
import pandas as pd

faktual = pd.read_csv("hf://datasets/Prakaz52/dataset-hoaks-indonesia/final_merge_dataset.csv")
komdigi = pd.read_csv("hf://datasets/Prakaz52/dataset-hoaks-indonesia/komdigi_hoaks.csv")
```

Atau unduh langsung dengan CLI:

```bash
hf download Prakaz52/dataset-hoaks-indonesia --repo-type dataset --local-dir data
```

## Sumber, Lisensi & Etika

- Konten artikel adalah milik masing-masing sumber: **Kompas**, **Tempo**, **Detik**, dan **Komdigi**.
- Dataset dikumpulkan untuk keperluan **riset akademik** (skripsi), bukan untuk penggunaan komersial.
- Jika menggunakan dataset ini, cantumkan atribusi ke sumber asli masing-masing artikel dan patuhi ketentuan situs sumbernya.
- Dataset ini tidak memuat data pribadi pengguna aplikasi.
