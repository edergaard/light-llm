import json
import torch
import torch.nn as nn
import torch.nn.utils.prune as prune
from pathlib import Path
from freecad_llm.model import TinyGPT

def main():
    path = Path('artifacts')
    vocab = json.loads(Path(path / 'vocab.json').read_text(encoding='utf-8'))
    vocab_size = len(vocab['stoi'])
    model = TinyGPT(vocab_size=vocab_size)
    state = torch.load(str(path / 'student.pt'), map_location='cpu')
    model.load_state_dict(state)
    for m in model.modules():
        if isinstance(m, nn.Linear):
            prune.l1_unstructured(m, name='weight', amount=0.3)
            prune.remove(m, 'weight')
    qmodel = torch.quantization.quantize_dynamic(model, {nn.Linear}, dtype=torch.qint8)
    Path(path).mkdir(parents=True, exist_ok=True)
    torch.save(qmodel, str(path / 'student_pruned_quantized.pt'))

if __name__ == '__main__':
    main()

