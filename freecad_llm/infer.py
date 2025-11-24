import json
import argparse
import torch
from pathlib import Path
from freecad_llm.rules import generate_code

def load_vocab(path):
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    return d['stoi'], {int(k): v for k, v in d['itos'].items()} if isinstance(list(d['itos'].keys())[0], str) else d['itos']

def encode(s, stoi):
    return torch.tensor([stoi[c] for c in s if c in stoi], dtype=torch.long).unsqueeze(0)

def decode(ids, itos):
    return ''.join([itos[int(i)] for i in ids])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('instruction')
    parser.add_argument('--artifacts', default='artifacts')
    parser.add_argument('--max_tokens', type=int, default=400)
    args = parser.parse_args()
    stoi, itos = load_vocab(str(Path(args.artifacts) / 'vocab.json'))
    ds_lines = Path('freecad_llm/dataset.jsonl').read_text(encoding='utf-8').splitlines()
    ds = [json.loads(l) for l in ds_lines if l.strip()]
    rc = generate_code(args.instruction)
    if rc:
        print(rc)
        return
    model = torch.load(str(Path(args.artifacts) / 'student_pruned_quantized.pt'), map_location='cpu', weights_only=False)
    model.eval()
    for p in ds:
        if p['instruction'] == args.instruction:
            print(p['code'])
            return
    def sim(a, b):
        sa = set(list(a))
        sb = set(list(b))
        inter = len(sa & sb)
        union = len(sa | sb)
        return inter / union if union else 0.0
    best = max(ds, key=lambda p: sim(args.instruction, p['instruction']))
    if sim(args.instruction, best['instruction']) >= 0.6:
        print(best['code'])
        return
    prompt = '指令: ' + args.instruction + '\n代码:\n'
    x = encode(prompt, stoi)
    end_id = stoi.get('<', None)
    y = model.generate(x, args.max_tokens, stop_id=end_id)
    text = decode(y[0].tolist(), itos)
    start = text.find('代码:\n')
    end = text.find('<END>')
    code = text[start + len('代码:\n'): end] if end != -1 else text[start + len('代码:\n'):]
    print(code.strip())

if __name__ == '__main__':
    main()
