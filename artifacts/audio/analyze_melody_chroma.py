from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np


SR = 48_000
BPM = 180.0
BAR_SECONDS = 4 * 60.0 / BPM

TEMPLATES = {
    "Am9": [0.0, 0.4, 0.7, 1.0, 1.6],
    "Fmaj7": [0.4, 0.7, 0.8, 0.9],
    "Cmaj7": [0.4, 0.7, 1.0, 1.5],
    "G6": [0.4, 0.7, 1.0, 1.7],
}


def decode(path: Path) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
        "-acodec", "pcm_f32le", "-ac", "1", "-ar", str(SR), "-",
    ])
    return np.frombuffer(raw, dtype="<f4").astype(np.float64)


def chroma_track(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    frame = 8192
    hop = 2048
    window = np.hanning(frame)
    freqs = np.fft.rfftfreq(frame, 1.0 / SR)
    midi = 69.0 + 12.0 * np.log2(np.maximum(freqs, 1e-9) / 440.0)
    valid = (freqs >= 82.0) & (freqs <= 2200.0)
    bins = np.flatnonzero(valid)
    midi = midi[bins]
    lower = np.floor(midi).astype(int)
    fraction = midi - lower
    centers = []
    times = []
    for start in range(0, len(x) - frame, hop):
        mag = np.abs(np.fft.rfft(x[start : start + frame] * window))[bins]
        mag = np.log1p(20.0 * mag)
        chroma = np.zeros(12)
        for c, f in ((lower % 12, 1.0 - fraction), ((lower + 1) % 12, fraction)):
            np.add.at(chroma, c, mag * f)
        chroma /= max(np.linalg.norm(chroma), 1e-12)
        centers.append(chroma)
        times.append((start + frame / 2) / SR)
    return np.asarray(centers), np.asarray(times)


def chord_template(name: str) -> np.ndarray:
    pitches = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    root_name = name[:2] if len(name) > 1 and name[1] == "#" else name[:1]
    root = pitches[root_name]
    value = np.zeros(12)
    for interval, weight in zip(TEMPLATES[name], (1.35, 1.0, 0.9, 0.8, 0.65)):
        value[(root + int(interval)) % 12] += weight
    return value / np.linalg.norm(value)


def main(path: Path) -> None:
    x = decode(path)
    chroma, times = chroma_track(x)
    names = list(TEMPLATES)
    templates = np.stack([chord_template(n) for n in names])
    bars = []
    for i in range(int(len(x) / SR / BAR_SECONDS)):
        lo = i * BAR_SECONDS
        hi = (i + 1) * BAR_SECONDS
        selected = chroma[(times >= lo) & (times < hi)]
        if not len(selected):
            continue
        mean = selected.mean(axis=0)
        mean /= max(np.linalg.norm(mean), 1e-12)
        scores = templates @ mean
        order = np.argsort(scores)[::-1]
        bars.append({
            "bar": i + 1,
            "start_s": round(lo, 3),
            "best": names[int(order[0])],
            "score": round(float(scores[order[0]]), 4),
            "runner_up": names[int(order[1])],
            "runner_up_score": round(float(scores[order[1]]), 4),
        })
    print(json.dumps(bars, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
