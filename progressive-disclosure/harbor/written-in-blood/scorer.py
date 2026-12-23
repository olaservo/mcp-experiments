"""How to start the scorer container. BLOOD_DIR holds `blood-0.0.20` (the release) and `src` (the repository at that tag).

SCORER_SSH, when set, is the host that has Docker, and BLOOD_DIR is a path on it.
"""
import base64, os
from pathlib import Path

def command():
    d = os.environ["BLOOD_DIR"]; code = base64.b64encode((Path(__file__).parent / "runner.py").read_bytes()).decode()
    start = f"import base64;exec(compile(base64.b64decode('{code}'),'runner.py','exec'))"
    run = ("docker run --rm -i --network none --cap-drop ALL --security-opt no-new-privileges --memory 4g --cpus 2 --pids-limit 512 --read-only "
           f'--tmpfs /tmp:exec,size=3g -v {d}/blood-0.0.20:/opt/blood:ro -v {d}/src:/src:ro blood-scorer:local python3 -I -c "{start}"')
    return ["ssh", os.environ["SCORER_SSH"], run] if os.environ.get("SCORER_SSH") else ["sh", "-c", run]
