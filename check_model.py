import torch 
model_path = r'C:\hoax_project\models\hybrid_model.pt' 
state = torch.load(model_path, map_location='cpu', weights_only=False) 
keys = list(state.keys()) 
print('Jumlah layer:', len(keys)) 
print('Keys pertama:', keys[:3]) 
