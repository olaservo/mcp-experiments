"""Checks that the listed arm's server instructions hold the same lines as the groups arm's get_group description.

  python harbor/open-requests/listing_check.py <ptc-groups trial>/agent/surface.json <ptc-search-listed trial>/agent/surface.json
"""

import json
import sys
from pathlib import Path

groups, listed = (json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:3])
description = next(t["description"] for t in groups["tools"] if "get_group" in t["description"])
from_groups = []
for line in description[description.index("Groups:"):].splitlines()[1:]:
    if not line.strip().startswith("- "):
        break
    from_groups.append(line.strip())
text = listed["instruction"]
inner = text[text.index("<instructions>") + len("<instructions>"):text.index("</instructions>")]
from_listed = [line.strip() for line in inner.splitlines() if line.strip()]
print(f"{len(from_groups)} lines in the get_group description, {len(from_listed)} in the instructions, {'equal' if from_groups == from_listed else 'DIFFERENT'}")
sys.exit(from_groups != from_listed)
