import pandas as pd
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModel
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.utils.class_weight import compute_class_weight
import torch.nn as nn
import torch.optim as optim
import re
import os

# ============================================================
# 1. LOAD & MERGE DATASET
# ============================================================
def load_dataset():
    base_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ml")
    cnn = pd.read_excel(os.path.join(base_path, "dataset_cnn_10k_cleaned.xlsx"))
    kompas = pd.read_excel(os.path.join(base_path, "dataset_kompas_4k_cleaned.xlsx"))
    tempo = pd.read_excel(os.path.join(base_path, "dataset_tempo_6k_cleaned.xlsx"))
    hoax = pd.read_excel(os.path.join(base_path, "dataset_turnbackhoax_10_cleaned.xlsx"))
    cnn["label"] = 0
    kompas["label"] = 0
    tempo["label"] = 0
    hoax["label"] = 1
    df = pd.concat([cnn, kompas, tempo, hoax], ignore_index=True)
    return df

# ============================================================
# 2. RULE-BASED FEATURE EXTRACTION
# ============================================================
def extract_rule_features(text):
    if not isinstance(text, str):
        text = ""
    # f1: frekuensi tanda baca emotif (!, ?)
    f1 = len(re.findall(r'[!?]', text)) / (len(text) + 1e-9)
    # f2: proporsi huruf kapital tidak wajar
    words = text.split()
    if len(words) == 0:
        f2 = 0.0
    else:
        caps_words = sum(1 for w in words if w.isupper() and len(w) > 1)
        f2 = caps_words / len(words)
    # f3: panjang kalimat ternormalisasi
    sentences = re.split(r'[.!?]+', text)
    sentences = [s for s in sentences if s.strip()]
    avg_len = np.mean([len(s.split()) for s in sentences]) if sentences else 0
    f3 = min(avg_len / 50.0, 1.0)
    return [f1, f2, f3]

# ============================================================
# 3. DATASET CLASS
# ============================================================
class HoaxDataset(Dataset):
    def __init__(self, texts, labels, tokenizer, max_len=256):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_len = max_len
        self.rule_features = [extract_rule_features(t) for t in texts]

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        encoding = self.tokenizer(
            str(self.texts[idx]),
            max_length=self.max_len,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )
        return {
            'input_ids': encoding['input_ids'].squeeze(),
            'attention_mask': encoding['attention_mask'].squeeze(),
            'rule_features': torch.tensor(self.rule_features[idx], dtype=torch.float),
            'label': torch.tensor(self.labels[idx], dtype=torch.long)
        }

# ============================================================
# 4. MODEL HYBRID
# ============================================================
class HybridModel(nn.Module):
    def __init__(self, bert_model, num_rule_features=3, num_classes=2):
        super(HybridModel, self).__init__()
        self.bert = bert_model
        self.classifier = nn.Sequential(
            nn.Linear(768 + num_rule_features, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, num_classes)
        )

    def forward(self, input_ids, attention_mask, rule_features):
        outputs = self.bert(input_ids=input_ids, attention_mask=attention_mask)
        cls_output = outputs.last_hidden_state[:, 0, :]  # CLS token
        combined = torch.cat([cls_output, rule_features], dim=1)  # 768 + 3 = 771
        return self.classifier(combined)

# ============================================================
# 5. MAIN TRAINING
# ============================================================
def main():
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Menggunakan device: {device}")

    # Load data
    print("Loading dataset...")
    df = load_dataset()
    df = df.dropna(subset=['FullText'])
    df['FullText'] = df['FullText'].astype(str)

    texts = df['FullText'].tolist()
    labels = df['label'].tolist()

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )
    print(f"Train: {len(X_train)}, Test: {len(X_test)}")

    # Tokenizer
    print("Loading IndoBERT tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained("indobenchmark/indobert-base-p1")

    # Dataset & DataLoader
    train_dataset = HoaxDataset(X_train, y_train, tokenizer)
    test_dataset = HoaxDataset(X_test, y_test, tokenizer)
    train_loader = DataLoader(train_dataset, batch_size=8, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=8)

    # Model
    print("Loading IndoBERT model...")
    bert_model = AutoModel.from_pretrained("indobenchmark/indobert-base-p1")
    model = HybridModel(bert_model).to(device)

    # Class weights untuk handle imbalance
    class_weights = compute_class_weight('balanced', classes=np.array([0, 1]), y=y_train)
    weights = torch.tensor(class_weights, dtype=torch.float).to(device)
    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = optim.AdamW(model.parameters(), lr=2e-5)

    # Training loop
    print("Mulai training...")
    for epoch in range(3):
        model.train()
        total_loss = 0
        for i, batch in enumerate(train_loader):
            input_ids = batch['input_ids'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            rule_features = batch['rule_features'].to(device)
            labels_batch = batch['label'].to(device)

            optimizer.zero_grad()
            outputs = model(input_ids, attention_mask, rule_features)
            loss = criterion(outputs, labels_batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

            if (i + 1) % 100 == 0:
                print(f"Epoch {epoch+1}, Step {i+1}/{len(train_loader)}, Loss: {total_loss/(i+1):.4f}")

        print(f"Epoch {epoch+1} selesai. Avg Loss: {total_loss/len(train_loader):.4f}")

    # Evaluasi
    print("Evaluasi model...")
    model.eval()
    all_preds, all_labels = [], []
    with torch.no_grad():
        for batch in test_loader:
            input_ids = batch['input_ids'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            rule_features = batch['rule_features'].to(device)
            labels_batch = batch['label'].to(device)
            outputs = model(input_ids, attention_mask, rule_features)
            preds = torch.argmax(outputs, dim=1)
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels_batch.cpu().numpy())

    print("\nClassification Report:")
    print(classification_report(all_labels, all_preds, target_names=['Faktual', 'Hoaks']))

    # Simpan model
    models_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
    os.makedirs(models_dir, exist_ok=True)
    torch.save(model.state_dict(), os.path.join(models_dir, "hybrid_model.pt"))
    tokenizer.save_pretrained(os.path.join(models_dir, "tokenizer"))
    print(f"Model tersimpan di {models_dir}")

if __name__ == "__main__":
    main()