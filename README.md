# Deteksi Hoaks Berita Indonesia — IndoBERT + Rule-Based Hybrid

Aplikasi web untuk mendeteksi hoaks pada teks berita berbahasa Indonesia menggunakan model hybrid **IndoBERT** dan **rule-based feature** (tanda baca, kapitalisasi, panjang kalimat). Dibuat sebagai tugas akhir (skripsi) Program Studi Teknik Informatika.

**Aset publik:**
- Bobot model (Hugging Face): [Prakaz52/indobert-hoax-hybrid](https://huggingface.co/Prakaz52/indobert-hoax-hybrid)
- Dataset (Hugging Face): [Prakaz52/dataset-hoaks-indonesia](https://huggingface.co/datasets/Prakaz52/dataset-hoaks-indonesia)

## Fitur

- **Klasifikasi teks berita** → label **Hoaks** / **Faktual** beserta tingkat keyakinan (confidence).
- **Hybrid model**: representasi konteks dari IndoBERT digabung dengan 3 fitur rule-based:
  - `f1` — frekuensi tanda baca `!` dan `?`
  - `f2` — proporsi kata huruf kapital
  - `f3` — rata-rata panjang kalimat (dinormalisasi)
- **Autentikasi pengguna**: registrasi & login (password di-hash dengan bcrypt), session dengan idle timeout 30 menit.
- **Riwayat klasifikasi**: 50 analisis terakhir per pengguna.
- **Cetak hasil** dalam format PDF.
- **Database MySQL** untuk pengguna, riwayat, dan log cetak.

## Teknologi

| Kategori | Stack |
|---|---|
| Backend | FastAPI, Uvicorn, Jinja2, Starlette Session |
| Machine Learning | PyTorch, Transformers (IndoBERT `indobenchmark/indobert-base-p1`), scikit-learn |
| Database | MySQL (SQLAlchemy + PyMySQL) |
| Auth & PDF | passlib (bcrypt), ReportLab |

## Struktur Project

```
hoax_project/
├── main.py                 # FastAPI app: auth, klasifikasi, riwayat, cetak PDF
├── auth.py                 # Hash & verifikasi password
├── download_model.py       # Unduh bobot model dari Hugging Face
├── reset_password.py       # Utility reset password user (CLI)
├── check_model.py          # Cek isi & jumlah parameter model
├── test_predict.py         # Contoh pemakaian classifier
├── requirements.txt
├── .env.example
├── database/
│   └── hoax_db.sql         # Skema database MySQL (tanpa data pengguna)
├── docs/
│   ├── huggingface_model_card.md
│   └── huggingface_dataset_card.md
├── templates/              # Halaman HTML (login, register, dashboard, riwayat)
├── static/                 # Aset statis
├── ml/
│   ├── classifier.py       # Arsitektur HybridModel & inference
│   ├── train.py            # Training & evaluasi model
│   └── komdigi_hoaks.csv   # Sumber data hoaks Komdigi
└── models/
    └── tokenizer/          # Tokenizer IndoBERT
```

## Cara Kerja Model

1. Teks berita di-tokenisasi dengan tokenizer IndoBERT (maks. 128 token untuk inference).
2. Representasi `[CLS]` (768 dimensi) dari IndoBERT digabung dengan 3 fitur rule-based → vektor 771 dimensi.
3. Classifier MLP (771 → 256 → 2) menghasilkan probabilitas kelas `Faktual` (0) dan `Hoaks` (1).

## Prasyarat

- **Python 3.11** (disarankan) dan `pip`
- **MySQL 8** / MariaDB (misalnya lewat [Laragon](https://laragon.org) atau [XAMPP](https://www.apachefriends.org))
- Koneksi internet — untuk mengunduh dependensi, bobot model (± 499 MB), dan base model IndoBERT dari Hugging Face

---

## Panduan Pakai Aplikasi

### Langkah 1 — Clone repository

```bash
git clone https://github.com/juanprakaz/-hoax_detektion_indonesian_news.git
cd -- -hoax_detektion_indonesian_news
```

> Nama repo diawali tanda `-`, jadi gunakan `cd --` (atau `cd .\-hoax_detektion_indonesian_news` di PowerShell).

Opsional, buat virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Langkah 2 — Install dependency

```powershell
pip install -r requirements.txt
```

### Langkah 3 — Siapkan database MySQL

1. Jalankan MySQL (misalnya buka Laragon → **Start All**, atau XAMPP Control Panel → **Start** MySQL).
2. Buat database `hoax_db`. Ada dua cara:

   **Cara A — import skema** (membuat database + 3 tabel sekaligus, tanpa data):

   ```powershell
   mysql -u root -p < database\hoax_db.sql
   ```

   **Cara B — buat database saja** (tabel `users`, `history`, `cetak` otomatis dibuat oleh SQLAlchemy saat aplikasi pertama kali jalan):

   ```sql
   CREATE DATABASE hoax_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

   Lewat phpMyAdmin (Laragon/XAMPP): buka `http://localhost/phpmyadmin` → tab **SQL** → tempel `CREATE DATABASE hoax_db ...` → **Go**.

Struktur tabel (`database/hoax_db.sql`):

| Tabel | Kolom |
|---|---|
| `users` | `id`, `username` (unik), `email` (unik), `password_hash`, `created_at` |
| `history` | `id`, `text`, `label`, `confidence`, `created_at`, `user_id` → `users.id` |
| `cetak` | `id`, `history_id` → `history.id`, `user_id` → `users.id`, `created_at` |

### Langkah 4 — Konfigurasi `.env`

Salin `.env.example` menjadi `.env`, lalu sesuaikan dengan MySQL lokal:

```powershell
Copy-Item .env.example .env
```

```env
DB_USER=root
DB_PASSWORD=
DB_HOST=localhost
DB_NAME=hoax_db
SESSION_SECRET=<random string panjang>
```

Generate `SESSION_SECRET` dengan:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

> Jika MySQL Anda memakai password (mis. bawaan Laragon adalah `root`), isi `DB_PASSWORD` sesuai password tersebut. Jika `SESSION_SECRET` kosong, aplikasi akan menolak start dengan pesan `SESSION_SECRET belum diatur di file .env`.

### Langkah 5 — Unduh bobot model

Bobot model tersedia di Hugging Face: **[Prakaz52/indobert-hoax-hybrid](https://huggingface.co/Prakaz52/indobert-hoax-hybrid)**.

Cara termudah — unduh otomatis ke `models/hybrid_model.pt` (± 499 MB):

```powershell
python download_model.py
```

Atau manual dengan Hugging Face CLI:

```powershell
hf download Prakaz52/indobert-hoax-hybrid models/hybrid_model.pt --local-dir .
```

> Base model IndoBERT (`indobenchmark/indobert-base-p1`) akan diunduh otomatis dari Hugging Face saat aplikasi pertama kali dijalankan.

### Langkah 6 — Jalankan aplikasi

```powershell
uvicorn main:app --reload
```

Buka **http://127.0.0.1:8000** di browser. (Alternatif: `python -m uvicorn main:app --reload`.)

### Langkah 7 — Menggunakan aplikasi

1. **Registrasi** — klik *Daftar di sini* (atau buka `/register`), isi username, email, dan password (minimal 8 karakter). Setelah berhasil, Anda diarahkan ke halaman login.
2. **Login** — masuk dengan username & password di `/login`. Semua halaman utama (`/`, `/classify`, `/history`, `/cetak/...`) wajib login.
3. **Klasifikasi berita** — di dashboard, tempel teks berita berbahasa Indonesia ke kotak teks, lalu klik tombol analisis. Hasil menampilkan:
   - label **TERDETEKSI HOAKS** atau **TERVERIFIKASI FAKTUAL**,
   - tingkat keyakinan (confidence) dalam persen,
   - nilai fitur rule-based `f1` (tanda baca), `f2` (kapitalisasi), `f3` (panjang kalimat).
4. **Riwayat** — klik menu *Riwayat* (`/history`) untuk melihat 50 hasil klasifikasi terakhir milik akun Anda.
5. **Cetak PDF** — dari hasil klasifikasi atau halaman riwayat, klik tombol cetak untuk mengunduh laporan PDF (`/cetak/{id}`). Setiap cetak tercatat di tabel `cetak`.
6. **Logout** — klik *Logout* (`/logout`). Sesi juga otomatis berakhir bila tidak ada aktivitas selama 30 menit.

### Fitur tambahan untuk pengembang

- **Reset password user** (dari terminal, dengan `.env` dan MySQL aktif):

  ```powershell
  python reset_password.py
  ```

- **Uji classifier tanpa web**:

  ```powershell
  python test_predict.py
  ```

- **Cek bobot model**:

  ```powershell
  python check_model.py
  ```

### Troubleshooting

| Masalah | Penyebab & solusi |
|---|---|
| `RuntimeError: SESSION_SECRET belum diatur di file .env` | Tambahkan `SESSION_SECRET=...` di `.env` (lihat Langkah 4). |
| `Can't connect to MySQL server on 'localhost'` | MySQL belum berjalan, atau `DB_HOST`/`DB_USER`/`DB_PASSWORD` salah — pastikan Laragon/XAMPP MySQL sudah Start. |
| `Access denied for user 'root'@'localhost'` | `DB_PASSWORD` di `.env` tidak sesuai password MySQL. |
| `FileNotFoundError: ... hybrid_model.pt` | Jalankan `python download_model.py` (Langkah 5). |
| Unduhan model / IndoBERT lama atau gagal | Pastikan internet stabil; ulangi `python download_model.py`. File yang sudah ada tidak diunduh ulang. |
| Port 8000 sudah dipakai | Jalankan dengan port lain: `uvicorn main:app --reload --port 8001`. |
| `Unknown database 'hoax_db'` | Database belum dibuat — ulangi Langkah 3. |

---

## Dataset & Melatih Ulang Model

Dataset publik tersedia di Hugging Face: **[Prakaz52/dataset-hoaks-indonesia](https://huggingface.co/datasets/Prakaz52/dataset-hoaks-indonesia)**

| File | Baris | Isi |
|---|---|---|
| `final_merge_dataset.csv` | 80.472 | Artikel berita faktual dari Kompas, Tempo, Detik (tanpa kolom label; ada duplikat) |
| `komdigi_hoaks.csv` | 4.188 | Artikel klarifikasi hoaks Komdigi (`Klarifikasi Hoaks`) |

Detail kolom dan contoh pemakaian ada di [`docs/huggingface_dataset_card.md`](docs/huggingface_dataset_card.md). Unduh dengan:

```powershell
hf download Prakaz52/dataset-hoaks-indonesia --repo-type dataset --local-dir data
```

**Training ulang** (`ml/train.py`) membaca 4 file Excel berlabel di folder `ml/`:
`dataset_cnn_10k_cleaned.xlsx`, `dataset_kompas_4k_cleaned.xlsx`, `dataset_tempo_6k_cleaned.xlsx` (label 0 — Faktual) dan `dataset_turnbackhoax_10_cleaned.xlsx` (label 1 — Hoaks), masing-masing dengan kolom `FullText`. File-file tersebut tidak disertakan di repo ini. Setelah tersedia, jalankan:

```powershell
python ml/train.py
```

Hasil training disimpan ke `models/hybrid_model.pt` dan `models/tokenizer/`.

## Lisensi

Apache License 2.0 — lihat file [LICENSE](LICENSE). Konten dataset tetap milik masing-masing sumbernya (lihat [`docs/huggingface_dataset_card.md`](docs/huggingface_dataset_card.md)).
