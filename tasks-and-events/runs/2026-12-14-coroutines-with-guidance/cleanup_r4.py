"""Cancel any job of a run that is still running after the runner exited, and record it.

Usage: cleanup_r4.py LABEL   (reads runs/LABEL/run_id.txt, writes runs/LABEL/cleanup.json when it finds a job)
"""

import json
import os
import sys
import time
from pathlib import Path

if not os.environ.get("HF_TOKEN"):
    os.environ["HF_TOKEN"] = (Path.home() / ".cache" / "huggingface" / "token").read_text().strip()
from huggingface_hub import HfApi  # noqa: E402

run = Path(__file__).resolve().parent / "runs" / sys.argv[1]
rid = (run / "run_id.txt").read_text().strip() if (run / "run_id.txt").exists() else None
if rid:
    api = HfApi()
    found = []
    for j in api.list_jobs(labels={"exp_run": rid}):
        if j.status.stage not in {"COMPLETED", "ERROR", "CANCELED", "DELETED"}:
            api.cancel_job(job_id=j.id)
            found.append({"id": j.id, "stage": j.status.stage, "at": time.time()})
    if found:
        (run / "cleanup.json").write_text(json.dumps(found, indent=1), encoding="utf-8")
        print("cleanup cancelled", found)
