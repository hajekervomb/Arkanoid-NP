from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "workflow.melody-progression-25s-source.json"
OUTPUT = ROOT / "workflow.melody-progression-45s-second-movement.json"
SEED = 35


workflow = json.loads(SOURCE.read_text(encoding="utf-8"))
nodes = {int(node["id"]): node for node in workflow["nodes"]}
nodes[102]["widgets_values"] = [SEED, "fixed"]
nodes[3]["widgets_values"][0] = SEED
values = nodes[94]["widgets_values"]
values[2] = SEED
nodes[94]["widgets_values"] = values
nodes[107]["widgets_values"] = [
    "ace_step_1_5_turbo/arkanoid_l1_melody_second_variation_25s_source",
    "flac",
]
OUTPUT.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(OUTPUT)
