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
pilot2 = [f"coroutine_guided growing {model} pilot2-{model}-coroutine_guided-growing-{i}"
          for model in ["deepseek", "qwen"] for i in range(1, 4)]
pilot2 += [f"{arm} {task} glm pilot2-glm-{arm}-{task}" for arm in ARMS for task in ["growing", "steady"]]
random.Random(20261217).shuffle(pilot2)
check = [f"{arm} check passthrough check-{arm}" for arm in ARMS]
probe = ["coroutine_guided probe passthrough probe-1"]
for name, lines in [("batch.txt", batch), ("pilot.txt", pilot), ("pilot2.txt", pilot2), ("check.txt", check), ("probe.txt", probe)]:
    with open(name, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(line + "\n" for line in lines))
    print(name, len(lines))
