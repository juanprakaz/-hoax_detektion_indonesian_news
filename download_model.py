"""Unduh bobot model hybrid dari Hugging Face ke folder models/."""

import os

from huggingface_hub import hf_hub_download

REPO_ID = "Prakaz52/indobert-hoax-hybrid"
FILENAME = "models/hybrid_model.pt"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    target = os.path.join(BASE_DIR, "models", "hybrid_model.pt")
    if os.path.exists(target):
        print(f"Model sudah tersedia: {target}")
        return

    print(f"Mengunduh {FILENAME} dari {REPO_ID} (~499 MB)...")
    path = hf_hub_download(repo_id=REPO_ID, filename=FILENAME, local_dir=BASE_DIR)
    print(f"Selesai: {path}")


if __name__ == "__main__":
    main()
