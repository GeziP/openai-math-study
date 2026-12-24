#!/usr/bin/env python3
"""Create the original soundtrack, mix narration, and encode the final MP4."""
from __future__ import annotations

import argparse
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
VOICE = ROOT / "voice"
SAMPLE_RATE = 48_000
DURATION = 75.0
SCENE_STARTS = (0.0, 6.0, 18.0, 32.0, 47.0, 61.0, 71.0)


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def convert_voice() -> list[Path]:
    converted_dir = DIST / "voice-48k"
    converted_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for index in range(1, 8):
        source = VOICE / f"scene-{index:02d}.wav"
        target = converted_dir / f"scene-{index:02d}.wav"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(source), "-ac", "2", "-ar", str(SAMPLE_RATE),
            "-c:a", "pcm_s16le", str(target),
        ])
        paths.append(target)
    return paths


def read_wave(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as handle:
        channels = handle.getnchannels()
        width = handle.getsampwidth()
        rate = handle.getframerate()
        if width != 2 or rate != SAMPLE_RATE or channels != 2:
            raise ValueError(f"Unexpected WAV format: {path}")
        data = np.frombuffer(handle.readframes(handle.getnframes()), dtype=np.int16)
    return data.reshape(-1, 2).astype(np.float32) / 32768.0


def write_wave(path: Path, audio: np.ndarray) -> None:
    pcm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(pcm.tobytes())


def normalize_loudness(source: Path, target: Path) -> None:
    first = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(source),
            "-af", "loudnorm=I=-16:TP=-2.0:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )
    matches = re.findall(r"\{[\s\S]*?\}", first.stderr)
    if not matches:
        raise RuntimeError("FFmpeg loudnorm did not return measurements")
    import json
    measured = json.loads(matches[-1])
    filters = (
        "loudnorm=I=-16:TP=-2.0:LRA=11"
        f":measured_I={measured['input_i']}"
        f":measured_LRA={measured['input_lra']}"
        f":measured_TP={measured['input_tp']}"
        f":measured_thresh={measured['input_thresh']}"
        f":offset={measured['target_offset']}"
        ":linear=true:print_format=summary"
    )
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(source), "-af", filters, "-ar", str(SAMPLE_RATE),
        "-c:a", "pcm_s16le", str(target),
    ])


def add_at(target: np.ndarray, source: np.ndarray, start_seconds: float) -> None:
    start = int(round(start_seconds * SAMPLE_RATE))
    end = min(len(target), start + len(source))
    if end > start:
        target[start:end] += source[: end - start]


def narration_bus(paths: list[Path], total_samples: int) -> tuple[np.ndarray, np.ndarray]:
    bus = np.zeros((total_samples, 2), dtype=np.float32)
    activity = np.zeros(total_samples, dtype=np.float32)
    for start, path in zip(SCENE_STARTS, paths):
        voice = read_wave(path)
        peak = float(np.max(np.abs(voice)))
        if peak > 0:
            voice *= 0.72 / peak
        fade_samples = min(int(0.04 * SAMPLE_RATE), len(voice) // 4)
        if fade_samples:
            ramp = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
            voice[:fade_samples] *= ramp[:, None]
            voice[-fade_samples:] *= ramp[::-1, None]
        add_at(bus, voice, start)
        first = int(start * SAMPLE_RATE)
        last = min(total_samples, first + len(voice))
        activity[first:last] = 1.0
    return bus, activity


def soundtrack(total_samples: int) -> np.ndarray:
    t = np.arange(total_samples, dtype=np.float32) / SAMPLE_RATE
    bed = (
        0.018 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.010 * np.sin(2.0 * np.pi * 164.81 * t + 0.4)
        + 0.006 * np.sin(2.0 * np.pi * 220.0 * t + 1.1)
    )
    slow = 0.70 + 0.30 * np.sin(2.0 * np.pi * 0.045 * t + 0.3)
    bed *= slow

    stereo = np.column_stack((bed, np.roll(bed, 37))).astype(np.float32)
    rng = np.random.default_rng(11)
    for start in SCENE_STARTS[1:]:
        length = int(0.55 * SAMPLE_RATE)
        noise = rng.normal(0.0, 1.0, length).astype(np.float32)
        noise = np.convolve(noise, np.ones(9, dtype=np.float32) / 9.0, mode="same")
        envelope = np.sin(np.linspace(0.0, np.pi, length, dtype=np.float32)) ** 2
        whoosh = noise * envelope * 0.018
        add_at(stereo, np.column_stack((whoosh, whoosh)), max(0.0, start - 0.25))

    fade_in = int(1.2 * SAMPLE_RATE)
    fade_out = int(2.0 * SAMPLE_RATE)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)[:, None]
    return stereo


def self_test(paths: list[Path]) -> None:
    total = int(DURATION * SAMPLE_RATE)
    voice, activity = narration_bus(paths, total)
    bed = soundtrack(total)
    mix = voice + bed * (0.45 + 0.55 * (1.0 - activity[:, None]))
    assert len(mix) == total
    assert np.max(np.abs(mix)) < 1.0
    assert np.count_nonzero(activity) > total * 0.45
    print(f"audio self-test passed: {DURATION:.1f}s, peak {np.max(np.abs(mix)):.3f}")


def build() -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    paths = convert_voice()
    total = int(DURATION * SAMPLE_RATE)
    voice, activity = narration_bus(paths, total)
    bed = soundtrack(total)
    mix = voice + bed * (0.45 + 0.55 * (1.0 - activity[:, None]))
    peak = float(np.max(np.abs(mix)))
    if peak > 0.88:
        mix *= 0.88 / peak
    write_wave(DIST / "mix.wav", mix)
    normalize_loudness(DIST / "mix.wav", DIST / "mix-normalized.wav")

    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(DIST / "silent.mp4"), "-i", str(DIST / "mix-normalized.wav"),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-t", str(DURATION), "-movflags", "+faststart",
        str(DIST / "chaos-game.mp4"),
    ])
    print(f"wrote {DIST / 'chaos-game.mp4'}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    paths = convert_voice()
    if args.self_test:
        self_test(paths)
        return 0
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
