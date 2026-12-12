from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "workflow.official.json"
OUTPUT = ROOT / "workflow.melody-progression-20s-test.json"
SEED = 31
DURATION = 20.0
BPM = 180
PROMPT = (
    "Atmospheric instrumental liquid drum and bass at 180 BPM in A minor. "
    "A clear memorable lead melody introduces the track immediately and develops "
    "across a four-chord progression, Am9 then Fmaj7 then Cmaj7 then G6, repeating "
    "every four bars with a lyrical answering motif. Airy glassy retro analog "
    "synthesizer lead, warm wide 1980s pads, deep soft sine sub bass, crisp light "
    "two-step breakbeat, restrained punchy snare, sixteenth-note hi-hats, spacious "
    "stereo depth, subtle tape haze and transparent headroom for arcade gameplay "
    "sound effects. Introspective late-night sci-fi mood. Instrumental, no vocals, "
    "no spoken words, no sampled breaks, no borrowed melody, completely original "
    "composition."
)


def main() -> None:
    workflow = json.loads(SOURCE.read_text(encoding="utf-8"))
    nodes = {int(node["id"]): node for node in workflow["nodes"]}

    nodes[99]["widgets_values"] = [DURATION, "fixed"]
    nodes[98]["widgets_values"] = [DURATION, 1]
    nodes[102]["widgets_values"] = [SEED, "fixed"]
    nodes[3]["widgets_values"][0] = SEED
    nodes[94]["widgets_values"] = [
        PROMPT,
        "",
        SEED,
        "fixed",
        BPM,
        DURATION,
        "4",
        "en",
        "A minor",
        True,
        3.0,
        0.72,
        0.9,
        0,
        0,
    ]
    nodes[107]["widgets_values"] = [
        "ace_step_1_5_turbo/arkanoid_l1_melody_progression_20s_test",
        "flac",
    ]

    OUTPUT.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
