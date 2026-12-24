#!/usr/bin/env python3
"""Create an original synthesized score, mix narration, and normalize loudly."""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

from make_voice import load_episode


SAMPLE_RATE = 48_000


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def convert_voice(episode_path: Path) -> list[Path]:
    episode = load_episode(episode_path)
    episode_dir = episode_path.parent
    converted_dir = episode_dir / "dist" / "voice-48k"
    converted_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for index, scene in enumerate(episode["scenes"], 1):
        source = episode_dir / "voice" / f"scene-{index:02d}.wav"
        target = converted_dir / f"scene-{index:02d}.wav"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
            "-ac", "2", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(target),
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


def add_at(target: np.ndarray, source: np.ndarray, start_seconds: float) -> None:
    start = int(round(start_seconds * SAMPLE_RATE))
    end = min(len(target), start + len(source))
    if end > start:
        target[start:end] += source[: end - start]


def narration_bus(paths: list[Path], scenes: list[dict], total_samples: int) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    bus = np.zeros((total_samples, 2), dtype=np.float32)
    activity = np.zeros(total_samples, dtype=np.float32)
    timings: list[dict] = []
    for index, (path, scene) in enumerate(zip(paths, scenes, strict=True), 1):
        voice = read_wave(path)
        duration = len(voice) / SAMPLE_RATE
        available = scene["end"] - scene["start"] - 0.65
        if duration > available:
            raise ValueError(
                f"Narration {index:02d} lasts {duration:.2f}s but scene only allows {available:.2f}s; shorten the script"
            )
        peak = float(np.max(np.abs(voice)))
        if peak <= 1e-6:
            raise ValueError(f"Narration {index:02d} is silent: {path}")
        voice *= 0.72 / peak
        fade_samples = min(int(0.035 * SAMPLE_RATE), len(voice) // 4)
        if fade_samples:
            ramp = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
            voice[:fade_samples] *= ramp[:, None]
            voice[-fade_samples:] *= ramp[::-1, None]
        start_seconds = scene["start"] + 0.25
        add_at(bus, voice, start_seconds)
        first = int(start_seconds * SAMPLE_RATE)
        last = min(total_samples, first + len(voice))
        activity[first:last] = 1.0
        timings.append({"scene": index, "start": start_seconds, "duration": round(duration, 3), "end": round(start_seconds + duration, 3)})
    return bus, activity, timings


def soundtrack(total_samples: int, seed: int, scene_starts: list[float]) -> np.ndarray:
    """Additive synthesis only: no loops, samples, or external audio assets."""
    t = np.arange(total_samples, dtype=np.float32) / SAMPLE_RATE
    bed = (
        0.020 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.011 * np.sin(2.0 * np.pi * 164.81 * t + 0.4)
        + 0.007 * np.sin(2.0 * np.pi * 220.0 * t + 1.1)
        + 0.004 * np.sin(2.0 * np.pi * 277.18 * t + 2.0)
    )
    slow = 0.70 + 0.30 * np.sin(2.0 * np.pi * 0.045 * t + 0.3)
    bed *= slow
    stereo = np.column_stack((bed, np.roll(bed, 37))).astype(np.float32)

    rng = np.random.default_rng(seed)
    for start in scene_starts[1:]:
        length = int(0.55 * SAMPLE_RATE)
        noise = rng.normal(0.0, 1.0, length).astype(np.float32)
        noise = np.convolve(noise, np.ones(9, dtype=np.float32) / 9.0, mode="same")
        envelope = np.sin(np.linspace(0.0, np.pi, length, dtype=np.float32)) ** 2
        whoosh = noise * envelope * 0.016
        add_at(stereo, np.column_stack((whoosh, np.roll(whoosh, 29))), max(0.0, start - 0.25))

    fade_in = int(1.2 * SAMPLE_RATE)
    fade_out = int(2.0 * SAMPLE_RATE)
    stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)[:, None]
    stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)[:, None]
    return stereo


def normalize_loudness(source: Path, target: Path) -> dict:
    first = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(source),
            "-af", "loudnorm=I=-16:TP=-2.0:LRA=11:print_format=json", "-f", "null", "-",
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
    second = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-i", str(source), "-af", filters,
            "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(target),
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )
    return {"first_pass": measured, "second_pass_log": second.stderr}


def build_audio(episode_path: Path) -> dict:
    episode_path = episode_path.resolve()
    episode = load_episode(episode_path)
    episode_dir = episode_path.parent
    dist = episode_dir / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    paths = convert_voice(episode_path)
    total_samples = int(round(episode["duration"] * SAMPLE_RATE))
    voice, activity, timings = narration_bus(paths, episode["scenes"], total_samples)
    seed = int(episode.get("seed", 20261223))
    bed = soundtrack(total_samples, seed, [scene["start"] for scene in episode["scenes"]])
    mix = voice + bed * (0.42 + 0.58 * (1.0 - activity[:, None]))
    peak = float(np.max(np.abs(mix)))
    if peak > 0.88:
        mix *= 0.88 / peak
    mix_path = dist / "mix.wav"
    normalized_path = dist / "mix-normalized.wav"
    write_wave(mix_path, mix)
    loudness = normalize_loudness(mix_path, normalized_path)

    output = dist / f"{episode['id']}.mp4"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(dist / "silent.mp4"), "-i", str(normalized_path),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-t", str(episode["duration"]),
        "-movflags", "+faststart", str(output),
    ])
    report = {
        "episode": episode["id"],
        "seed": seed,
        "sample_rate": SAMPLE_RATE,
        "narration": timings,
        "pre_normalize_peak": round(float(np.max(np.abs(mix))), 6),
        "loudnorm": loudness,
        "output": str(output),
    }
    (dist / "audio-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {output} ({output.stat().st_size:,} bytes)")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("episode", type=Path)
    parser.add_argument("--self-test", action="store_true", help="Validate narration fit and synthesize a short audio test")
    args = parser.parse_args(argv)
    episode_path = args.episode.resolve()
    if not episode_path.exists():
        episode_path = (Path(__file__).resolve().parent / args.episode).resolve()
    if args.self_test:
        episode = load_episode(episode_path)
        paths = convert_voice(episode_path)
        total = int(episode["duration"] * SAMPLE_RATE)
        voice, activity, _ = narration_bus(paths, episode["scenes"], total)
        assert len(voice) == total and np.count_nonzero(activity) > total * 0.3
        assert float(np.max(np.abs(voice))) <= 0.721
        print(f"audio self-test passed: {len(paths)} narration clips fit their scenes")
        return 0
    build_audio(episode_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
