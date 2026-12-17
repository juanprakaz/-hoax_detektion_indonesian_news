# Deteksi Hoaks Berita Indonesia — IndoBERT + Rule-Based Hybrid

Aplikasi web untuk mendeteksi hoaks pada teks berita berbahasa Indonesia menggunakan model hybrid **IndoBERT** dan **rule-based feature** (tanda baca, kapitalisasi, panjang kalimat). Dibuat sebagai tugas akhir (skripsi) Program Studi Teknik Informatika.

**Bobot model:** [Prakaz52/indobert-hoax-hybrid](https://huggingface.co/Prakaz52/indobert-hoax-hybrid) (Hugging Face)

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
├── reset_password.py       # Utility reset password user
├── check_model.py          # Cek isi & jumlah parameter model
├── test_predict.py         # Contoh pemakaian classifier
├── requirements.txt
├── .env.example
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

## Menjalankan Aplikasi

### 1. Clone & install dependency

```bash
git clone https://github.com/juanprakaz/-hoax_detektion_indonesian_news.git
cd -- -hoax_detektion_indonesian_news
pip install -r requirements.txt
```

### 2. Siapkan database MySQL

Buat database, misalnya `hoax_db`. Tabel (`users`, `history`, `cetak`) dibuat otomatis oleh SQLAlchemy saat aplikasi pertama kali dijalankan.

### 3. Konfigurasi `.env`

Salin `.env.example` menjadi `.env`, lalu isi:

```env
DB_USER=root
DB_PASSWORD=
DB_HOST=localhost
DB_NAME=hoax_db
SESSION_SECRET=<random string panjang>
```

### 4. Unduh bobot model

Bobot model tersedia di Hugging Face: **[Prakaz52/indobert-hoax-hybrid](https://huggingface.co/Prakaz52/indobert-hoax-hybrid)**

Cara termudah — unduh otomatis ke folder `models/`:

```bash
python download_model.py
```

Atau manual dengan Hugging Face CLI:

```bash
hf download Prakaz52/indobert-hoax-hybrid models/hybrid_model.pt --local-dir .
```

| File | Ukuran | Keterangan |
|---|---|---|
| `models/hybrid_model.pt` | ± 499 MB | Bobot model hybrid hasil training (dari Hugging Face) |
| `ml/final_merge_dataset.csv` | ± 216 MB | Dataset gabungan hasil preprocessing; tidak disertakan, hanya diperlukan untuk melatih ulang |

Untuk melatih ulang model, letakkan `final_merge_dataset.csv` di folder `ml/` lalu jalankan `python ml/train.py`.

> Base model IndoBERT (`indobenchmark/indobert-base-p1`) akan diunduh otomatis dari Hugging Face saat pertama kali dijalankan.

### 5. Jalankan

```bash
uvicorn main:app --reload
```

Buka `http://127.0.0.1:8000` lalu register dan login.

## Lisensi

Apache License 2.0 — lihat file [LICENSE](LICENSE).
