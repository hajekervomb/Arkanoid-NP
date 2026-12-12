from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np


SR = 48_000
SOURCE_BPM = 172.0
TARGET_BPM = 180.0
CYCLE_SECONDS = 20.0
CYCLE_BARS = 15
LOOP_SECONDS = 120.0
STEP_SECONDS = 60.0 / TARGET_BPM / 4.0
PEAK_TARGET = 31318.0 / 32768.0


def decode(path: Path) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
        "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(SR), "-",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(np.float64)


def stretch_source(source: Path) -> np.ndarray:
    source_seconds = CYCLE_BARS * 4 * 60.0 / SOURCE_BPM
    tempo = TARGET_BPM / SOURCE_BPM
    audio_filter = (
        f"atrim=start=0:end={source_seconds:.10f},asetpts=PTS-STARTPTS,"
        f"rubberband=tempo={tempo:.10f}:pitch=1:transients=crisp,"
        f"atrim=end={CYCLE_SECONDS:.3f},asetpts=PTS-STARTPTS"
    )
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(source), "-af", audio_filter,
        "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(SR), "-",
    ]
    raw = subprocess.check_output(cmd)
    x = np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(np.float64)
    target = int(round(CYCLE_SECONDS * SR))
    if len(x) < target:
        x = np.pad(x, ((0, target - len(x)), (0, 0)))
    return x[:target]


def fft_noise(seconds: float, low: float, high: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    noise = rng.standard_normal(n)
    spec = np.fft.rfft(noise)
    freq = np.fft.rfftfreq(n, 1.0 / SR)
    band = np.zeros_like(freq)
    lo, hi = max(0.0, low), min(SR / 2.0, high)
    band[(freq >= lo) & (freq <= hi)] = 1.0
    # Soft shoulders avoid ringing from an abrupt rectangular mask.
    band[(freq >= lo * 0.72) & (freq < lo)] = (freq[(freq >= lo * 0.72) & (freq < lo)] - lo * 0.72) / (lo * 0.28)
    band[(freq > hi) & (freq <= hi * 1.28)] = (hi * 1.28 - freq[(freq > hi) & (freq <= hi * 1.28)]) / (hi * 0.28)
    out = np.fft.irfft(spec * band, n)
    return out / (np.max(np.abs(out)) + 1e-12)


def attack_env(t: np.ndarray, attack: float, decay: float) -> np.ndarray:
    return (1.0 - np.exp(-t / max(attack, 1e-6))) * np.exp(-t / decay)


def make_kick() -> np.ndarray:
    t = np.arange(int(0.34 * SR)) / SR
    freq = 48.0 + 118.0 * np.exp(-t / 0.023)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * attack_env(t, 0.0012, 0.115)
    click = fft_noise(0.012, 2500, 15000, 11)[: len(t)]
    if len(click) < len(t):
        click = np.pad(click, (0, len(t) - len(click)))
    click *= (1.0 - np.exp(-t / 0.0004)) * np.exp(-t / 0.0022)
    out = 0.88 * body + 0.12 * click
    return out / (np.max(np.abs(out)) + 1e-12)


def make_snare(seed: int, ghost: bool = False) -> np.ndarray:
    duration = 0.16 if ghost else 0.30
    t = np.arange(int(duration * SR)) / SR
    noise = fft_noise(duration, 1100, 8200, seed)
    noise *= attack_env(t, 0.0007, 0.042 if ghost else 0.085)
    tone = np.sin(2 * np.pi * (185.0 if not ghost else 170.0) * t)
    tone *= attack_env(t, 0.0010, 0.034 if ghost else 0.058)
    out = 0.82 * noise + 0.18 * tone
    out *= 0.34 if ghost else 1.0
    return out / (np.max(np.abs(out)) + 1e-12)


def make_hat(seed: int, opened: bool = False) -> np.ndarray:
    duration = 0.16 if opened else 0.055
    t = np.arange(int(duration * SR)) / SR
    noise = fft_noise(duration, 6000, 18000, seed)
    decay = 0.035 if opened else 0.009
    out = noise * attack_env(t, 0.00025, decay)
    return out / (np.max(np.abs(out)) + 1e-12)


def add_event(dst: np.ndarray, sample: np.ndarray, seconds: float, gain: float, pan: float) -> None:
    start = int(round(seconds * SR))
    if start >= len(dst):
        return
    end = min(len(dst), start + len(sample))
    seg = sample[: end - start]
    left = np.sqrt(0.5 * (1.0 - pan))
    right = np.sqrt(0.5 * (1.0 + pan))
    np.add.at(dst[:, 0], slice(start, end), gain * left * seg)
    np.add.at(dst[:, 1], slice(start, end), gain * right * seg)


def add_kick_ducking(dst: np.ndarray, kick_times: list[float], depth: float = 0.14) -> None:
    gain = np.ones((len(dst), 1))
    t = np.arange(int(0.20 * SR)) / SR
    duck = 1.0 - depth * np.exp(-t / 0.060)
    for when in kick_times:
        start = int(round(when * SR))
        end = min(len(dst), start + len(duck))
        gain[start:end, 0] *= duck[: end - start]
    dst *= gain


def build_drums(total_seconds: float) -> tuple[np.ndarray, list[float]]:
    drums = np.zeros((int(total_seconds * SR), 2), dtype=np.float64)
    kick_times: list[float] = []
    kicks = [make_kick() for _ in range(4)]
    snares = [make_snare(101 + i) for i in range(4)]
    ghosts = [make_snare(201 + i, ghost=True) for i in range(4)]
    hats = [make_hat(301 + i) for i in range(8)]
    opens = [make_hat(401 + i, opened=True) for i in range(4)]
    steps_per_cycle = CYCLE_BARS * 16

    for cycle in range(int(round(total_seconds / CYCLE_SECONDS))):
        cycle_start = cycle * CYCLE_SECONDS
        for bar in range(CYCLE_BARS):
            bar_start = cycle_start + bar * 16 * STEP_SECONDS

            for step in range(16):
                when = bar_start + step * STEP_SECONDS
                if step % 4 == 0:
                    hat_gain, hat_pan = 0.105, -0.12
                    add_event(drums, hats[(bar + step + cycle) % len(hats)], when, hat_gain, hat_pan)
                elif step % 2 == 0:
                    hat_gain, hat_pan = 0.062, 0.18
                    add_event(drums, hats[(bar + step + cycle + 3) % len(hats)], when, hat_gain, hat_pan)
                else:
                    hat_gain, hat_pan = 0.038, (-0.28 if step % 4 == 1 else 0.28)
                    add_event(drums, hats[(bar + step + cycle + 5) % len(hats)], when, hat_gain, hat_pan)

            # Two-step DnB backbeat with occasional syncopated kick fragments.
            kick_steps = [0, 8]
            if bar % 4 == 1:
                kick_steps.append(6)
            if bar % 8 == 5:
                kick_steps.append(10)
            if bar % 8 == 7:
                kick_steps = [0, 7, 8, 14]
            for n, step in enumerate(kick_steps):
                when = bar_start + step * STEP_SECONDS
                add_event(drums, kicks[(bar + n + cycle) % len(kicks)], when, 0.44, 0.0)
                kick_times.append(when)

            for step in (4, 12):
                when = bar_start + step * STEP_SECONDS
                add_event(drums, snares[(bar + step + cycle) % len(snares)], when, 0.36, -0.03)

            ghost_step = (14, 11, 15)[bar % 3]
            add_event(
                drums, ghosts[(bar + cycle) % len(ghosts)],
                bar_start + ghost_step * STEP_SECONDS, 0.17, 0.22,
            )

            if bar in (3, 7, 11, 14):
                add_event(drums, opens[(bar + cycle) % len(opens)], bar_start, 0.18, 0.12)

        # A short original snare roll separates every 15-bar phrase without a silence.
        fill_start = cycle_start + (CYCLE_BARS - 1) * 16 * STEP_SECONDS + 12 * STEP_SECONDS
        for i, step in enumerate(np.linspace(0, 3, 8, endpoint=False)):
            add_event(drums, ghosts[(cycle + i) % len(ghosts)], fill_start + step * STEP_SECONDS / 2, 0.11, 0.0)

    return drums, kick_times


def build_bed(source: Path) -> tuple[np.ndarray, list[float]]:
    cycle = stretch_source(source)
    edge = int(0.006 * SR)
    fade = np.linspace(0.0, 1.0, edge, endpoint=False) ** 2
    cycle[:edge] *= fade[:, None]
    cycle[-edge:] *= fade[::-1, None]
    bed = np.tile(cycle, (int(round(LOOP_SECONDS / CYCLE_SECONDS)), 1))
    # Perceptual width: tiny opposite-polarity side content remains below audibility.
    side = 0.006 * np.roll(bed, 3, axis=1)
    bed = bed + side - side.mean(axis=1, keepdims=True)
    return bed, []


def render(source: Path, output: Path) -> None:
    total_samples = int(round(LOOP_SECONDS * SR))
    bed, _ = build_bed(source)
    drums, kick_times = build_drums(LOOP_SECONDS)
    bed = bed[:total_samples]
    drums = drums[:total_samples]
    add_kick_ducking(bed, kick_times)
    mix = 0.84 * bed + drums

    # Slight asymmetric saturation rounds only isolated peaks; it is not a limiter.
    ceiling = 1.35
    mix = ceiling * np.tanh(mix / ceiling)
    peak = float(np.max(np.abs(mix)))
    mix *= PEAK_TARGET / peak

    edge = int(0.006 * SR)
    fade = np.linspace(0.0, 1.0, edge, endpoint=False) ** 2
    mix[:edge] *= fade[:, None]
    mix[-edge:] *= fade[::-1, None]
    pcm = np.clip(np.rint(mix * 32768.0), -32768, 32767).astype("<i2")

    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
        "-c:a", "flac", "-compression_level", "8",
        "-metadata", "title=Arkanoid Level 1 - Liquid DnB 180 loop",
        str(output),
    ]
    subprocess.run(cmd, input=pcm.tobytes(), check=True)

    print(f"source={source}")
    print(f"output={output}")
    print(f"samples_per_channel={total_samples}")
    print(f"source_tempo={SOURCE_BPM:.0f} target_tempo={TARGET_BPM:.0f}")
    print(f"duration={total_samples / SR:.6f}")
    print(f"peak_before_int16={np.max(np.abs(mix)):.6f}")
    print(f"int16_peak={int(np.max(np.abs(pcm.astype(np.int32))))}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    render(args.source, args.output)


if __name__ == "__main__":
    main()
