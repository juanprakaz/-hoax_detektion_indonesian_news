import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml.classifier import HoaxClassifier

c = HoaxClassifier()

tests = [
    # Faktual
    "Pemerintah Luncurkan Program Makan Bergizi Gratis untuk Siswa SD di Seluruh Indonesia",
    "Anggaran MBG 2025 Ditetapkan Rp 71 Triliun dalam APBN",
    "Kepala BGN Pastikan MBG Tetap Berjalan Selama Libur Sekolah",
    # Hoaks
    "MBG Mengandung Bahan Berbahaya, Ratusan Siswa Dirawat di Rumah Sakit",
    "Dana MBG Dikorupsi Pejabat, Makanan Tidak Pernah Sampai ke Siswa",
    "MBG Hanya Kedok untuk Tanamkan Chip Pelacak pada Anak-anak Indonesia",
]

for t in tests:
    result = c.predict(t)
    print(f"[{result['label']}] {result['confidence']}% | {t}")