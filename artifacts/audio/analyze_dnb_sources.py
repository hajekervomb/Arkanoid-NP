from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np


SR = 48_000


def decode(path: Path) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
        "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(SR), "-",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(np.float64)


def active_span(x: np.ndarray) -> tuple[float, float]:
    hop = SR // 100
    mono = np.max(np.abs(x), axis=1)
    n = len(mono) // hop
    frames = mono[: n * hop].reshape(n, hop).max(axis=1)
    voiced = frames > 10 ** (-50 / 20)
    idx = np.flatnonzero(voiced)
    return (idx[0] / 100, (idx[-1] + 1) / 100) if len(idx) else (0.0, 0.0)


def bpm_scores(x: np.ndarray) -> dict[str, float]:
    mono = x.mean(axis=1)
    # Low band emphasizes kick transients; broadband captures hats and snares.
    spectrum = np.fft.rfft(mono)
    freqs = np.fft.rfftfreq(len(mono), 1 / SR)
    spectrum[(freqs < 40) | (freqs > 220)] = 0
    low = np.fft.irfft(spectrum, len(mono))
    hop = SR // 200
    frame = hop * 4
    n = (len(low) - frame) // hop + 1
    energy = np.array([np.dot(low[i * hop : i * hop + frame], low[i * hop : i * hop + frame]) for i in range(n)])
    flux = np.maximum(0.0, np.diff(np.log1p(energy)))
    flux -= flux.mean()
    corr = np.correlate(flux, flux, mode="full")[len(flux) - 1 :]
    out = {}
    for bpm in (86.0, 172.0, 174.0, 176.0, 178.0, 180.0, 196.0):
        lag = 60.0 * 200.0 / bpm
        k = int(round(lag))
        out[str(int(bpm))] = float(corr[k] / (corr[0] + 1e-12))
    return out


def report(path: Path) -> dict[str, object]:
    x = decode(path)
    duration = len(x) / SR
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x * x)))
    active = active_span(x)
    return {
        "path": str(path),
        "duration_s": round(duration, 6),
        "peak_float": round(peak, 6),
        "peak_dbfs": round(20 * np.log10(max(peak, 1e-12)), 3),
        "rms_dbfs": round(20 * np.log10(max(rms, 1e-12)), 3),
        "active_start_s": active[0],
        "active_end_s": active[1],
        "bpm_scores": bpm_scores(x[: int(25 * SR)]),
    }


if __name__ == "__main__":
    print(json.dumps([report(Path(p)) for p in sys.argv[1:]], indent=2))
