import torch
import torch.nn as nn
from transformers import AutoTokenizer, AutoModel
import re
import os
import numpy as np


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
        cls_output = outputs.last_hidden_state[:, 0, :]
        combined = torch.cat([cls_output, rule_features], dim=1)
        return self.classifier(combined)

def extract_rule_features(text):
    if not isinstance(text, str):
        text = ""
    f1 = len(re.findall(r'[!?]', text)) / (len(text) + 1e-9)
    words = text.split()
    f2 = sum(1 for w in words if w.isupper() and len(w) > 1) / (len(words) + 1e-9)
    sentences = [s for s in re.split(r'[.!?]+', text) if s.strip()]
    avg_len = np.mean([len(s.split()) for s in sentences]) if sentences else 0
    f3 = min(avg_len / 50.0, 1.0)
    return [f1, f2, f3]

class HoaxClassifier:
    def __init__(self):
        self.device = torch.device('cpu')

        # BASE_DIR = folder root project (naik 1 level dari folder ml/)
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_path = os.path.join(BASE_DIR, "models")

        print("Loading tokenizer...")
        self.tokenizer = AutoTokenizer.from_pretrained(os.path.join(model_path, "tokenizer"))

        print("Loading IndoBERT...")
        bert_model = AutoModel.from_pretrained("indobenchmark/indobert-base-p1")
        self.model = HybridModel(bert_model)
        self.model.load_state_dict(torch.load(
            os.path.join(model_path, "hybrid_model.pt"),
            map_location=self.device,
            weights_only=False
        ))
        self.model.eval()
        print("Model siap.")

    def predict(self, text: str):
        rule_features = extract_rule_features(text)
        encoding = self.tokenizer(
            text,
            max_length=128,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )
        with torch.no_grad():
            outputs = self.model(
                input_ids=encoding['input_ids'],
                attention_mask=encoding['attention_mask'],
                rule_features=torch.tensor([rule_features], dtype=torch.float)
            )
            probs = torch.softmax(outputs, dim=1)
            pred = torch.argmax(probs, dim=1).item()
            confidence = probs[0][pred].item()

        label = "Hoaks" if pred == 1 else "Faktual"
        return {
            "label": label,
            "confidence": round(confidence * 100, 2),
            "rule_features": {
                "f1_punctuation": round(rule_features[0], 4),
                "f2_capitalization": round(rule_features[1], 4),
                "f3_sentence_length": round(rule_features[2], 4)
            }
        }