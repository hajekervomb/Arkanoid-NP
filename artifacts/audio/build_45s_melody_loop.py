from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf


SR = 48_000
LOOP_SECONDS = 45.0
TARGET_PEAK_DBFS = -1.0


def seconds(x: float) -> int:
    return int(round(x * SR))


def rms_db(x: np.ndarray) -> float:
    return float(20.0 * np.log10(max(float(np.sqrt(np.mean(x * x))), 1e-12)))


def crossfade(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    n = min(len(a), len(b))
    t = np.linspace(0.0, np.pi / 2.0, n, endpoint=True)
    return a[:n] * np.cos(t)[:, None] + b[:n] * np.sin(t)[:, None]


def soft_boundaries(x: np.ndarray, boundaries: list[float]) -> None:
    # Very short fades at bar boundaries suppress edit clicks while leaving the beat intact.
    n = seconds(0.012)
    fade = np.linspace(0.0, 1.0, n, endpoint=False) ** 2
    for boundary in boundaries:
        center = seconds(boundary)
        lo = max(0, center - n)
        hi = min(len(x), center + n)
        if center > lo:
            x[lo:center] *= fade[::-1][-(center - lo) :, None]
        if hi > center:
            x[center:hi] *= fade[: hi - center, None]


def main(source: Path, output: Path) -> None:
    full, sr = sf.read(source, dtype="float64", always_2d=True)
    if sr != SR or full.shape[1] != 2 or len(full) != seconds(20.0):
        raise ValueError(f"Expected the verified 20.000 s, 48 kHz stereo source; got {sr} Hz, {full.shape}")

    # Crossfade every edit point from both sides. This removes the fade hole at
    # 20 s and keeps the musical pulse continuous instead of creating a dip.
    theme = full[seconds(0.0) : seconds(19.5)]
    transition_1 = crossfade(
        full[seconds(19.5) : seconds(20.0)],
        full[seconds(16.0 / 3.0) : seconds(16.0 / 3.0 + 0.5)],
    )
    development = full[seconds(16.0 / 3.0 + 0.5) : seconds(16.5)]
    transition_2 = crossfade(
        full[seconds(16.5) : seconds(17.0)],
        full[seconds(32.0 / 3.0) : seconds(32.0 / 3.0 + 0.5)],
    )
    climax = full[seconds(32.0 / 3.0 + 0.5) : seconds(19.5)]
    transition_3 = crossfade(
        full[seconds(19.5) : seconds(20.0)],
        full[seconds(14.5) : seconds(15.0)],
    )
    turnaround = full[seconds(15.0) : seconds(20.0)]
    sections = [
        (theme, "theme"),
        (transition_1, "transition-1"),
        (development, "development"),
        (transition_2, "transition-2"),
        (climax, "climax"),
        (transition_3, "transition-3"),
        (turnaround, "turnaround"),
    ]

    # Match section RMS so the edit at 20 s has no audible volume step.
    target_rms = float(np.sqrt(np.mean(theme * theme)))
    leveled = []
    for section, label in sections:
        current = float(np.sqrt(np.mean(section * section)))
        gain = target_rms / max(current, 1e-12)
        if label == "turnaround":
            gain *= 0.97
        leveled.append((section * gain, label))
    sections = leveled

    mix = np.concatenate([section for section, _ in sections], axis=0)
    if len(mix) != seconds(LOOP_SECONDS):
        raise ValueError(f"Arrangement is {len(mix) / SR:.6f} s, expected {LOOP_SECONDS:.3f} s")

    boundaries = np.cumsum([len(section) for section, _ in sections[:-1]]) / SR

    edge = seconds(0.008)
    fade = np.linspace(0.0, 1.0, edge, endpoint=False) ** 2
    mix[:edge] *= fade[:, None]
    mix[-edge:] *= fade[::-1, None]

    peak = float(np.max(np.abs(mix)))
    mix *= 10.0 ** (TARGET_PEAK_DBFS / 20.0) / peak
    sf.write(output, mix, sr, format="FLAC", subtype="PCM_24")

    print(f"source={source}")
    print(f"output={output}")
    print(f"duration_s={len(mix) / sr:.6f}")
    print(f"peak_dbfs={20.0 * np.log10(max(float(np.max(np.abs(mix))), 1e-12)):.3f}")
    print(f"rms_dbfs={rms_db(mix):.3f}")
    for boundary, (section, label) in zip([0.0, *boundaries.tolist()], sections):
        print(f"section={label:10s} start={boundary:6.3f}s length={len(section) / sr:6.3f}s rms={rms_db(section):.3f}dBFS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.source, args.output)
