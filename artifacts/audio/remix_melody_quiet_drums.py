from __future__ import annotations

import argparse
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf


PERCUSSION_LOW_GAIN_DB = -12.0
PERCUSSION_HIGH_GAIN_DB = -6.0
PERCUSSION_SPLIT_HZ = 140.0
MELODY_BAND_BOOST_DB = 1.8
TARGET_PEAK_DBFS = -1.0


def split_hpss(x: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    mid = 0.5 * (x[:, 0] + x[:, 1])
    side = 0.5 * (x[:, 0] - x[:, 1])
    mids = []
    sides = []
    for channel in (mid, side):
        harmonic, percussive = librosa.effects.hpss(
            channel.astype(np.float32),
            kernel_size=31,
            power=2.0,
            margin=3.0,
        )
        mids.append((harmonic.astype(np.float64), percussive.astype(np.float64)))
        sides.append((harmonic.astype(np.float64), percussive.astype(np.float64)))
    (mh, mp), (sh, sp) = mids[0], sides[0]
    harmonic = np.stack((mh + sh, mh - sh), axis=1)
    percussive = np.stack((mp + sp, mp - sp), axis=1)
    return harmonic, percussive


def melody_eq(x: np.ndarray) -> np.ndarray:
    spectrum = np.fft.rfft(x, axis=0)
    freq = np.fft.rfftfreq(len(x), 1.0 / 48_000)
    safe = np.maximum(freq, 1.0)
    # Smooth presence lift centered around the lead's upper harmonics.
    boost_db = MELODY_BAND_BOOST_DB * np.exp(-0.5 * (np.log2(safe / 2200.0) / 0.9) ** 2)
    boost_db[freq < 650.0] *= np.clip((freq[freq < 650.0] - 300.0) / 350.0, 0.0, 1.0)
    gain = 10.0 ** (boost_db / 20.0)
    return np.fft.irfft(spectrum * gain[:, None], len(x), axis=0)


def split_percussion(x: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    spectrum = np.fft.rfft(x, axis=0)
    freq = np.fft.rfftfreq(len(x), 1.0 / sr)
    ratio = np.maximum(freq, 1e-9) / PERCUSSION_SPLIT_HZ
    low_weight = 1.0 / np.sqrt(1.0 + ratio**8)
    low = np.fft.irfft(spectrum * low_weight[:, None], len(x), axis=0)
    return low, x - low


def main(source: Path, output: Path) -> None:
    audio, sr = sf.read(source, dtype="float64", always_2d=True)
    if sr != 48_000 or audio.shape[1] != 2:
        raise ValueError(f"Expected 48 kHz stereo, got {sr} Hz / {audio.shape[1]} channels")

    harmonic, percussive = split_hpss(audio, sr)
    harmonic = melody_eq(harmonic)
    kick_band, snare_and_hats = split_percussion(percussive, sr)
    low_gain = 10.0 ** (PERCUSSION_LOW_GAIN_DB / 20.0)
    high_gain = 10.0 ** (PERCUSSION_HIGH_GAIN_DB / 20.0)
    mix = harmonic + low_gain * kick_band + high_gain * snare_and_hats

    peak = float(np.max(np.abs(mix)))
    target = 10.0 ** (TARGET_PEAK_DBFS / 20.0)
    mix *= target / peak
    sf.write(output, mix, sr, format="FLAC", subtype="PCM_24")

    def rms_db(x: np.ndarray) -> float:
        return float(20.0 * np.log10(max(np.sqrt(np.mean(x * x)), 1e-12)))

    print(f"source={source}")
    print(f"output={output}")
    print(f"duration_s={len(audio) / sr:.6f}")
    print(f"harmonic_rms_dbfs={rms_db(harmonic):.3f}")
    print(f"percussive_rms_dbfs={rms_db(percussive):.3f}")
    print(f"kick_band_gain_db={PERCUSSION_LOW_GAIN_DB:.1f}")
    print(f"snare_hat_gain_db={PERCUSSION_HIGH_GAIN_DB:.1f}")
    print(f"percussion_split_hz={PERCUSSION_SPLIT_HZ:.1f}")
    print(f"melody_band_boost_db={MELODY_BAND_BOOST_DB:.1f}")
    print(f"final_peak_dbfs={20.0 * np.log10(max(float(np.max(np.abs(mix))), 1e-12)):.3f}")
    print(f"final_rms_dbfs={rms_db(mix):.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.source, args.output)
