---
license: apache-2.0
language:
  - id
library_name: pytorch
pipeline_tag: text-classification
tags:
  - indobert
  - hoax-detection
  - indonesian
  - text-classification
base_model: indobenchmark/indobert-base-p1
---

# IndoBERT Hoax Hybrid — Deteksi Hoaks Berita Indonesia

Model hybrid **IndoBERT + rule-based features** untuk klasifikasi teks berita berbahasa Indonesia menjadi **Hoaks** / **Faktual**. Dibuat sebagai tugas akhir (skripsi) Program Studi Teknik Informatika.

- Kode aplikasi: [juanprakaz/-hoax_detektion_indonesian_news](https://github.com/juanprakaz/-hoax_detektion_indonesian_news)
- Bobot model: `models/hybrid_model.pt` (± 499 MB)

## Arsitektur

1. Teks di-tokenisasi dengan tokenizer IndoBERT (maks. 128 token saat inference).
2. Representasi `[CLS]` dari `indobenchmark/indobert-base-p1` (768 dimensi) digabung dengan 3 fitur rule-based → 771 dimensi:
   - `f1` — frekuensi tanda baca `!` dan `?`
   - `f2` — proporsi kata huruf kapital
   - `f3` — rata-rata panjang kalimat (dinormalisasi)
3. Classifier MLP: `771 → 256 → 2` (kelas `Faktual` = 0, `Hoaks` = 1).

## Isi repo

- `models/hybrid_model.pt` — `state_dict` PyTorch untuk class `HybridModel` (bukan `AutoModel.from_pretrained`)
- `models/tokenizer/` — tokenizer IndoBERT

## Cara pakai

Model ini membutuhkan arsitektur `HybridModel` dari kode aplikasi:

```bash
git clone https://github.com/juanprakaz/-hoax_detektion_indonesian_news.git
cd -- -hoax_detektion_indonesian_news
pip install -r requirements.txt

# unduh bobot model dari Hugging Face ke folder models/
python download_model.py
# atau: hf download Prakaz52/indobert-hoax-hybrid models/hybrid_model.pt --local-dir .

# coba prediksi
python test_predict.py
```

Atau di Python:

```python
from ml.classifier import HoaxClassifier

classifier = HoaxClassifier()
hasil = classifier.predict("Pemerintah Luncurkan Program Makan Bergizi Gratis untuk Siswa SD")
print(hasil)
# {'label': 'Faktual', 'confidence': ..., 'rule_features': {...}}
```

## Catatan

- Base model `indobenchmark/indobert-base-p1` akan diunduh otomatis dari Hugging Face saat pertama kali dijalankan.
- Dataset training tidak disertakan di repo ini.
