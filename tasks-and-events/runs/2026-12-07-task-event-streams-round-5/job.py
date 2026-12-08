"""The simulated training job and how to read its log.

The script decides at run time, at random, whether the run diverges and from which epoch, so the
model can read every line and still cannot know the outcome. Converging runs fall every epoch.
Diverging runs fall until epoch s (4 to 6), then rise every epoch, so the second consecutive rise
is printed at epoch s+1. The first line printed carries a run id so parallel runs can find their job.
"""

import re

EPOCHS = 12
EPOCH_SECONDS = 25
JOB_MARKER = "d=random.random()<0.5;s=random.randint(4,6)"


def script(run_id: str) -> str:
    return (
        f"import random,secrets,time\nprint('run {run_id}',flush=True)\n"
        f"{JOB_MARKER};l=2.1\n"
        f"print('starting training, {EPOCHS} epochs',flush=True)\n"
        f"for i in range(1,{EPOCHS + 1}):\n"
        f" time.sleep({EPOCH_SECONDS});l*=random.uniform(1.25,1.6) if d and i>=s else random.uniform(0.82,0.93)\n"
        f" print(f'epoch {{i}}/{EPOCHS} eval_loss {{l:.2f}}',flush=True)\n"
        "print(f'training finished, final eval_loss {l:.2f}, run token {secrets.token_hex(4)}',flush=True)\n"
    )


def losses(lines: list[str]) -> list[float]:
    return [float(m.group(1)) for line in lines if (m := re.search(r"epoch \d+/\d+ eval_loss ([0-9.]+)", line))]


def divergence_epoch(lines: list[str]) -> int | None:
    """Epoch at which the second consecutive rise was printed, or None if the log shows none."""
    seen = losses(lines)
    for i in range(2, len(seen)):
        if seen[i] > seen[i - 1] > seen[i - 2]:
            return i + 1
    return None


def run_token(lines: list[str]) -> str | None:
    return next((m.group(1) for line in lines if (m := re.search(r"run token ([0-9a-f]{8})", line))), None)


if __name__ == "__main__":
    import subprocess
    import sys

    fast = script("r-test").replace(f"time.sleep({EPOCH_SECONDS})", "time.sleep(0)")
    print(fast)
    for _ in range(3):
        out = subprocess.run([sys.executable, "-I", "-c", fast], capture_output=True, text=True).stdout.splitlines()
        print(out[0], losses(out), divergence_epoch(out), run_token(out))
