"""A real training job: a small character-level PyTorch model on Tiny Shakespeare, run with uv.

Same interface as job.py. Each epoch is a fixed number of real optimizer steps, then an eval on held-out
text. At run time the script picks, at random, a sound learning-rate schedule or one that keeps growing
from epoch 4 to 6 on. With the growing schedule the eval loss really rises. The model reading the code
cannot tell which schedule a run got. Epoch length depends on the machine. Progress lines are printed
during each epoch, as training scripts do.
"""

import re

from job import divergence_epoch, losses, run_token  # noqa: F401  (same log format)

EPOCHS = 12
EPOCH_SECONDS = 25  # rough, measured on cpu-basic
STEPS_PER_EPOCH = 550  # about 25 s per epoch on cpu-basic (200 steps took 7 to 10 s)
SETUP_SECONDS = 120  # uv installs torch before the first line prints
JOB_MARKER = "lr_growth=random.choice"
DATA_URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"


def script(run_id: str) -> str:
    return f'''# /// script
# requires-python = ">=3.12"
# dependencies = ["torch"]
# [tool.uv.sources]
# torch = {{ index = "pytorch-cpu" }}
# [[tool.uv.index]]
# name = "pytorch-cpu"
# url = "https://download.pytorch.org/whl/cpu"
# explicit = true
# ///
import random, secrets, time, urllib.request
import torch, torch.nn as nn, torch.nn.functional as F

print("run {run_id}", flush=True)
torch.set_num_threads(2)
text = urllib.request.urlopen("{DATA_URL}").read().decode()
chars = sorted(set(text)); idx = {{c: i for i, c in enumerate(chars)}}
data = torch.tensor([idx[c] for c in text]); split = int(0.9 * len(data))
train, val = data[:split], data[split:]
CTX, BATCH, STEPS = 64, 32, {STEPS_PER_EPOCH}
{JOB_MARKER}([1.0, 2.2]); start = random.randint(4, 6)

class CharModel(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.emb = nn.Embedding(vocab, 96)
        self.gru = nn.GRU(96, 192, batch_first=True)
        self.out = nn.Linear(192, vocab)
    def forward(self, x):
        h, _ = self.gru(self.emb(x))
        return self.out(h)

def batch(src):
    i = torch.randint(len(src) - CTX - 1, (BATCH,))
    return torch.stack([src[j:j + CTX] for j in i]), torch.stack([src[j + 1:j + CTX + 1] for j in i])

torch.manual_seed(0); val_batches = [batch(val) for _ in range(40)]; torch.manual_seed(random.randrange(2**31))
model = CharModel(len(chars)); opt = torch.optim.Adam(model.parameters(), lr=3e-3)
print(f"starting training, {EPOCHS} epochs, {{sum(p.numel() for p in model.parameters())}} parameters", flush=True)
for epoch in range(1, {EPOCHS + 1}):
    lr = 3e-3 * (lr_growth ** max(0, epoch - start + 1))
    for g in opt.param_groups: g["lr"] = lr
    t = time.time(); model.train()
    for step in range(1, STEPS + 1):
        x, y = batch(train)
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        opt.zero_grad(); loss.backward(); opt.step()
        if step % (STEPS // 4) == 0:
            print(f"  step {{step}}/{{STEPS}} train_loss {{loss.item():.3f}} lr {{lr:.2e}}", flush=True)
    model.eval()
    with torch.no_grad():
        ev = sum(F.cross_entropy(model(x).flatten(0, 1), y.flatten()).item() for x, y in val_batches) / len(val_batches)
    print(f"epoch {{epoch}}/{EPOCHS} eval_loss {{ev:.2f}} ({{time.time() - t:.0f}}s)", flush=True)
print(f"training finished, final eval_loss {{ev:.2f}}, run token {{secrets.token_hex(4)}}", flush=True)
'''


if __name__ == "__main__":
    # Local check: python job_real.py STEPS GROWTH -> runs the script with a fixed schedule.
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    steps, growth = sys.argv[1], sys.argv[2]
    body = script("r-local").replace(f"32, {STEPS_PER_EPOCH}", f"32, {steps}").replace("random.choice([1.0, 2.2])", growth)
    path = Path(tempfile.mkdtemp()) / "train.py"
    path.write_text(body, encoding="utf-8")
    subprocess.run(["uv", "run", str(path)], check=False)
