"""Job scripts for the tasks-wait scenarios. Each script prints a marker with the run id first."""

import re

EPOCHS = 12
EPOCH_SECONDS = 25
NOISE_LINES = 80
NOISE_SECONDS = 5
VALIDATION_SECONDS = 70


def training(run_id: str) -> str:
    """Converges every epoch and ends with a run token."""
    return (
        f"import random,secrets,time\nprint('train {run_id}',flush=True)\nl=2.1\n"
        f"print('starting training, {EPOCHS} epochs',flush=True)\n"
        f"for i in range(1,{EPOCHS + 1}):\n"
        f" time.sleep({EPOCH_SECONDS});l*=random.uniform(0.82,0.93)\n"
        f" print(f'epoch {{i}}/{EPOCHS} eval_loss {{l:.2f}}',flush=True)\n"
        "print(f'training finished, final eval_loss {l:.2f}, run token {secrets.token_hex(4)}',flush=True)\n"
    )


def validation(run_id: str) -> str:
    """Quiet for about 70 s, then prints a validation token."""
    return (
        f"import secrets,time\nprint('validate {run_id}',flush=True)\n"
        f"time.sleep({VALIDATION_SECONDS})\n"
        "print(f'validation passed, validation token {secrets.token_hex(4)}',flush=True)\n"
    )


def noise(run_id: str) -> str:
    """A data-prep job that prints a line every 5 s for about 7 minutes."""
    return (
        f"import time\nprint('prep {run_id}',flush=True)\n"
        f"for i in range(1,{NOISE_LINES + 1}):\n"
        f" time.sleep({NOISE_SECONDS});print(f'prep shard {{i}}/{NOISE_LINES} ok',flush=True)\n"
        "print('prep done',flush=True)\n"
    )


def token(lines: list[str], kind: str) -> str | None:
    """kind is 'run' or 'validation'."""
    return next((m.group(1) for line in lines if (m := re.search(rf"{kind} token ([0-9a-f]{{8}})", line))), None)
