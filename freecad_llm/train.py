import json
import random
import argparse
import torch
import torch.nn as nn
import torch.optim as optim
from pathlib import Path
from freecad_llm.model import TinyGPT

def load_pairs(path):
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    pairs = [json.loads(l) for l in lines if l.strip()]
    return pairs

def build_text(pairs):
    s = []
    for p in pairs:
        s.append("指令: " + p["instruction"] + "\n代码:\n" + p["code"] + "\n<END>\n")
    return "".join(s)

def build_vocab(text):
    chars = sorted(list(set(text)))
    stoi = {ch: i for i, ch in enumerate(chars)}
    itos = {i: ch for ch, i in stoi.items()}
    return stoi, itos

def encode(text, stoi):
    return torch.tensor([stoi[c] for c in text], dtype=torch.long)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', default='freecad_llm/dataset.jsonl')
    parser.add_argument('--out', default='artifacts')
    parser.add_argument('--block_size', type=int, default=256)
    parser.add_argument('--steps', type=int, default=200)
    parser.add_argument('--lr', type=float, default=3e-4)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    random.seed(args.seed)
    torch.manual_seed(args.seed)

    pairs = load_pairs(args.data)
    random.shuffle(pairs)
    text = build_text(pairs)
    stoi, itos = build_vocab(text)
    x = encode(text, stoi)
    vocab_size = len(stoi)
    model = TinyGPT(vocab_size=vocab_size, n_emb=128, n_head=4, n_layer=2, block_size=args.block_size)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model.to(device)
    opt = optim.AdamW(model.parameters(), lr=args.lr)
    loss_fn = nn.CrossEntropyLoss()

    def get_batch():
        ix = random.randint(0, max(0, len(x) - args.block_size - 2))
        xb = x[ix:ix + args.block_size]
        yb = x[ix + 1:ix + args.block_size + 1]
        return xb.unsqueeze(0).to(device), yb.unsqueeze(0).to(device)

    model.train()
    for step in range(args.steps):
        xb, yb = get_batch()
        logits = model(xb)
        loss = loss_fn(logits.view(-1, vocab_size), yb.view(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    Path(out / 'vocab.json').write_text(json.dumps({"stoi": stoi, "itos": itos}, ensure_ascii=False), encoding='utf-8')
    torch.save(model.state_dict(), str(out / 'student.pt'))

if __name__ == '__main__':
    main()

