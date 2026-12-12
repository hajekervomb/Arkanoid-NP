from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np


SR = 48_000


def main(path: Path) -> None:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le",
        "-acodec", "pcm_s16le", "-ac", "2", "-ar", str(SR), "-",
    ]
    raw = subprocess.check_output(cmd)
    pcm = np.frombuffer(raw, dtype="<i2").reshape(-1, 2)
    x = pcm.astype(np.float64) / 32768.0
    peak = int(np.max(np.abs(pcm.astype(np.int32))))
    frame = SR  # one second
    n_frames = len(x) // frame
    rms = np.array([np.sqrt(np.mean(x[i * frame : (i + 1) * frame] ** 2)) for i in range(n_frames)])
    rms_db = 20 * np.log10(np.maximum(rms, 1e-12))
    adjacent = np.abs(np.diff(x, axis=0))
    seam = abs(float(x[0, 0] - x[-1, 0]))
    typical_high = float(np.percentile(adjacent, 99.99))
    result = {
        "path": str(path.resolve()),
        "duration_s": round(len(x) / SR, 9),
        "sample_rate_hz": SR,
        "channels": int(x.shape[1]),
        "samples_per_channel": len(x),
        "nonfinite_samples": int(np.count_nonzero(~np.isfinite(x))),
        "peak_int16": peak,
        "peak_dbfs": round(20 * np.log10(peak / 32768.0), 4),
        "rms_dbfs": round(20 * np.log10(np.sqrt(np.mean(x * x))), 4),
        "full_scale_samples": int(np.count_nonzero(np.abs(pcm) >= 32767)),
        "one_second_zero_frames": int(np.count_nonzero(rms < 1e-7)),
        "one_second_rms_min_dbfs": round(float(np.min(rms_db)), 3),
        "one_second_rms_max_dbfs": round(float(np.max(rms_db)), 3),
        "loop_seam_sample_jump": round(seam, 9),
        "adjacent_diff_p9999": round(typical_high, 9),
        "loop_seam_below_typical_transient_diff": bool(seam <= typical_high),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
