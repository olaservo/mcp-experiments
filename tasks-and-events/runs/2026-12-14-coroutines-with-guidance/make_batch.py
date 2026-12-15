"""Write batch.txt and pilot.txt. Lines: ARM TASK MODEL_KEY LABEL, shuffled with a fixed seed."""

import random

ARMS = ["coroutine", "coroutine_description", "coroutine_guided", "handle"]
MODELS = ["deepseek", "qwen", "glm"]
PER_ARM = {"growing": 12, "steady": 3, "report": 3}

batch = [f"{arm} {task} {model} {model}-{arm}-{task}-{i}"
         for model in MODELS for arm in ARMS for task, n in PER_ARM.items() for i in range(1, n + 1)]
random.Random(20261215).shuffle(batch)
pilot = [f"{arm} {task} {model} pilot-{model}-{arm}-{task}"
         for model in ["deepseek", "qwen"] for arm in ARMS for task in ["growing", "report"]]
random.Random(20261216).shuffle(pilot)
check = [f"{arm} check passthrough check-{arm}" for arm in ARMS]
for name, lines in [("batch.txt", batch), ("pilot.txt", pilot), ("check.txt", check)]:
    with open(name, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(line + "\n" for line in lines))
    print(name, len(lines))
