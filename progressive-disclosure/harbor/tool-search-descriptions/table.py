"""The published rows and the card's tables, with the measures of ../one-mechanism/table.py. Calls no model.

python table.py rows  <kit out>/rows <rows.jsonl>
python table.py table <rows.jsonl>
"""

import importlib.util
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location("one_mechanism_table", Path(__file__).resolve().parents[1] / "one-mechanism/table.py")
shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shared)

G = "groups-nohint-many"
shared.SAME_JOB = [("lookup-nohint-listed-many", G), ("lookup-plain-listed-many", G)]
shared.OTHER = [("lookup-nohint-listed-many", "lookup-plain-listed-many")]

if __name__ == "__main__":
    shared.rows(Path(sys.argv[2]), Path(sys.argv[3])) if sys.argv[1] == "rows" else shared.table(Path(sys.argv[2]))
