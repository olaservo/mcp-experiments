"""Write the batch, pilot, check and probe files. Lines: ARM TASK MODEL_KEY LABEL, shuffled with a fixed seed."""

import random

ARMS = ["undeclared", "typed"]
MODELS = ["deepseek", "qwen", "glm", "haiku", "luna"]
PER_ARM = {"start": 24, "growing": 12, "later": 6}

batch = [f"{arm} {task} {model} {model}-{arm}-{task}-{i}"
         for model in MODELS for arm in ARMS for task, n in PER_ARM.items() for i in range(1, n + 1)]
random.Random(20261218).shuffle(batch)
pilot = [f"{arm} {task} {model} pilot-{model}-{arm}-{task}"
         for model in ["deepseek", "qwen"] for arm in ARMS for task in PER_ARM]
random.Random(20261219).shuffle(pilot)
check = [f"{arm} check passthrough check-{arm}" for arm in ARMS]
probe = [f"{arm} probe passthrough probe-{arm}" for arm in ARMS]
for name, lines in [("batch.txt", batch), ("pilot.txt", pilot), ("check.txt", check), ("probe.txt", probe)]:
    with open(name, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
