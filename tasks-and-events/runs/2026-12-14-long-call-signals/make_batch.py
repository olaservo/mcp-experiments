"""Write batch.txt for the first step: none and description, 4 fan-out and 4 check-first tasks, 2 samples, DeepSeek
and Qwen, 64 runs in a shuffled order (seed fixed, so the file can be rebuilt)."""
import random
import tasks_lcs as data

rows = [
    f"{arm} {t['id']} {model} {model}-{arm}-{t['id']}-{s}"
    for arm in ("none", "description") for t in data.TASKS for model in ("deepseek", "qwen") for s in (1, 2)
]
random.Random(20261217).shuffle(rows)
open("batch.txt", "w", newline="\n").write("\n".join(rows) + "\n")
print(len(rows), "runs")
