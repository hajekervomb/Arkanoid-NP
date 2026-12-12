from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "workflow.melody-progression-20s-test.json"
OUTPUT = ROOT / "workflow.melody-progression-25s-source.json"


workflow = json.loads(SOURCE.read_text(encoding="utf-8"))
nodes = {int(node["id"]): node for node in workflow["nodes"]}
nodes[99]["widgets_values"] = [25.0, "fixed"]
nodes[98]["widgets_values"] = [25.0, 1]
prompt = nodes[94]["widgets_values"]
prompt[5] = 25.0
nodes[94]["widgets_values"] = prompt
nodes[107]["widgets_values"] = [
    "ace_step_1_5_turbo/arkanoid_l1_melody_progression_25s_source",
    "flac",
]
OUTPUT.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(OUTPUT)
