import math
import torch
import torch.nn as nn

class CausalSelfAttention(nn.Module):
    def __init__(self, n_emb, n_head):
        super().__init__()
        self.n_head = n_head
        self.key = nn.Linear(n_emb, n_emb, bias=False)
        self.query = nn.Linear(n_emb, n_emb, bias=False)
        self.value = nn.Linear(n_emb, n_emb, bias=False)
        self.proj = nn.Linear(n_emb, n_emb, bias=False)

    def forward(self, x, t):
        B, T, C = x.size()
        k = self.key(x).view(B, T, self.n_head, C // self.n_head).transpose(1, 2)
        q = self.query(x).view(B, T, self.n_head, C // self.n_head).transpose(1, 2)
        v = self.value(x).view(B, T, self.n_head, C // self.n_head).transpose(1, 2)
        att = (q @ k.transpose(-2, -1)) / math.sqrt(C // self.n_head)
        mask = torch.tril(torch.ones(T, T, device=x.device)).unsqueeze(0).unsqueeze(0)
        att = att.masked_fill(mask[:, :, :T, :T] == 0, float('-inf'))
        att = torch.softmax(att, dim=-1)
        y = att @ v
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        y = self.proj(y)
        return y

class Block(nn.Module):
    def __init__(self, n_emb, n_head):
        super().__init__()
        self.ln1 = nn.LayerNorm(n_emb)
        self.attn = CausalSelfAttention(n_emb, n_head)
        self.ln2 = nn.LayerNorm(n_emb)
        self.ff = nn.Sequential(nn.Linear(n_emb, 4 * n_emb), nn.GELU(), nn.Linear(4 * n_emb, n_emb))

    def forward(self, x, t):
        x = x + self.attn(self.ln1(x), t)
        x = x + self.ff(self.ln2(x))
        return x

class TinyGPT(nn.Module):
    def __init__(self, vocab_size, n_emb=128, n_head=4, n_layer=2, block_size=256):
        super().__init__()
        self.block_size = block_size
        self.token_emb = nn.Embedding(vocab_size, n_emb)
        self.pos_emb = nn.Embedding(block_size, n_emb)
        self.blocks = nn.ModuleList([Block(n_emb, n_head) for _ in range(n_layer)])
        self.ln_f = nn.LayerNorm(n_emb)
        self.head = nn.Linear(n_emb, vocab_size, bias=False)

    def forward(self, idx):
        b, t = idx.size()
        pos = torch.arange(0, t, device=idx.device).unsqueeze(0)
        x = self.token_emb(idx) + self.pos_emb(pos)
        for block in self.blocks:
            x = block(x, t)
        x = self.ln_f(x)
        logits = self.head(x)
        return logits

    def generate(self, idx, max_new_tokens, stop_id=None):
        for _ in range(max_new_tokens):
            idx_cond = idx[:, -self.block_size:]
            logits = self.forward(idx_cond)
            logits = logits[:, -1, :]
            probs = torch.softmax(logits, dim=-1)
            next_id = torch.argmax(probs, dim=-1, keepdim=True)
            idx = torch.cat([idx, next_id], dim=1)
            if stop_id is not None and next_id.item() == stop_id:
                break
        return idx

