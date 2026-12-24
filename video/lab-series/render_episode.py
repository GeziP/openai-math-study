#!/usr/bin/env python3
"""Render, narrate, subtitle, score, encode, and package one lab episode."""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from framework import FPS, H, W
from make_audio import build_audio
from make_voice import generate


ROOT = Path(__file__).resolve().parent


def load_episode(path: Path) -> dict:
    spec = importlib.util.spec_from_file_location(f"lab_episode_{abs(hash(str(path)))}", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load episode module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.EPISODE


def validate_episode(episode: dict) -> None:
    required = {"id", "title", "duration", "scenes", "render"}
    if not required.issubset(episode):
        raise ValueError(f"EPISODE is missing keys: {sorted(required - set(episode))}")
    if not isinstance(episode["id"], str) or not episode["id"].replace("-", "").replace("_", "").isalnum():
        raise ValueError("Episode id must be a safe filename component")
    if not isinstance(episode["title"], str) or not episode["title"].strip():
        raise ValueError("Episode title must be nonempty")
    if not callable(episode["render"]):
        raise ValueError("EPISODE['render'] must be callable")
    duration = float(episode["duration"])
    if not math.isfinite(duration) or not 75.0 <= duration <= 90.0:
        raise ValueError("Episode duration must be between 75 and 90 seconds")
    scenes = episode["scenes"]
    if len(scenes) < 6:
        raise ValueError("Each episode needs at least six meaningful scenes")
    expected_start = 0.0
    for index, scene in enumerate(scenes, 1):
        if not {"start", "end", "subtitle", "narration"}.issubset(scene):
            raise ValueError(f"Scene {index} is missing required fields")
        start, end = float(scene["start"]), float(scene["end"])
        if not math.isfinite(start) or not math.isfinite(end) or abs(start - expected_start) > 1e-6 or end <= start:
            raise ValueError(f"Scene {index} must start at {expected_start:.3f}s and have positive duration")
        if not str(scene["subtitle"]).strip() or not str(scene["narration"]).strip():
            raise ValueError(f"Scene {index} needs nonempty subtitle and narration")
        expected_start = end
    if abs(expected_start - duration) > 1e-6:
        raise ValueError(f"Scenes end at {expected_start:.3f}s but duration is {duration:.3f}s")


def srt_time(seconds: float) -> str:
    milliseconds = int(round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def write_srt(episode: dict, path: Path) -> None:
    blocks = []
    for index, scene in enumerate(episode["scenes"], 1):
        blocks.append(f"{index}\n{srt_time(scene['start'])} --> {srt_time(scene['end'])}\n{scene['subtitle']}\n")
    path.write_text("\n".join(blocks), encoding="utf-8")


def self_test(episode: dict) -> None:
    validate_episode(episode)
    sample_times = sorted({0.0, episode["duration"] - 1.0 / FPS, *[
        (scene["start"] + scene["end"]) / 2.0 for scene in episode["scenes"]
    ]})
    for timestamp in sample_times:
        frame = episode["render"](timestamp)
        if not isinstance(frame, Image.Image) or frame.size != (W, H) or frame.mode != "RGB":
            raise ValueError(f"render_frame({timestamp:.2f}) must return a {W}x{H} RGB Pillow image")
        array = np.asarray(frame)
        if float(array.std()) < 4.0:
            raise ValueError(f"render_frame({timestamp:.2f}) appears blank")
    hook = episode.get("self_test")
    if callable(hook):
        hook()
    print(f"self-test passed: {len(episode['scenes'])} scenes, {len(sample_times)} RGB frames, duration {episode['duration']:.3f}s")


def render_video(episode: dict, episode_path: Path) -> Path:
    episode_dir = episode_path.parent
    dist = episode_dir / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    write_srt(episode, dist / f"{episode['id']}.srt")
    output = dist / "silent.mp4"
    duration = float(episode["duration"])
    frame_count = int(round(duration * FPS))
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-threads", "4", "-movflags", "+faststart", str(output),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    started = time.time()
    try:
        assert process.stdin is not None
        for frame_index in range(frame_count):
            frame = episode["render"](frame_index / FPS)
            process.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
            if frame_index % 150 == 0:
                elapsed = time.time() - started
                print(f"frame {frame_index:4d}/{frame_count}  {elapsed:6.1f}s", flush=True)
    finally:
        if process.stdin:
            process.stdin.close()
    code = process.wait()
    if code != 0:
        raise RuntimeError(f"FFmpeg video encoder exited with code {code}")
    cover_time = float(episode.get("cover_time", episode["scenes"][min(3, len(episode["scenes"]) - 1)]["start"] + 2.0))
    episode["render"](cover_time).save(dist / "cover.png")
    print(f"rendered {output} in {time.time() - started:.1f}s")
    return output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--frame", type=float, help="Render one preview frame instead of the full episode")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--skip-voice", action="store_true", help="Reuse existing voice WAVs")
    args = parser.parse_args(argv)
    if args.episode is None:
        parser.error("an episode.py path is required")
    episode_path = args.episode.resolve()
    if not episode_path.exists():
        episode_path = (ROOT / args.episode).resolve()
    episode = load_episode(episode_path)
    validate_episode(episode)
    if args.self_test:
        self_test(episode)
        return 0
    if args.frame is not None:
        output = args.output or episode_path.parent / "dist" / f"frame-{args.frame:06.2f}.png"
        output.parent.mkdir(parents=True, exist_ok=True)
        episode["render"](args.frame).save(output)
        print(output)
        return 0
    if not args.skip_voice:
        generate(episode_path)
    else:
        missing = [index for index in range(1, len(episode["scenes"]) + 1) if not (episode_path.parent / "voice" / f"scene-{index:02d}.wav").exists()]
        if missing:
            raise FileNotFoundError(f"Missing narration WAVs: {missing}")
    dist = episode_path.parent / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    render_video(episode, episode_path)
    audio_report = build_audio(episode_path)
    output = dist / f"{episode['id']}.mp4"
    build = {
        "id": episode["id"], "title": episode["title"], "duration": episode["duration"],
        "fps": FPS, "width": W, "height": H, "scenes": len(episode["scenes"]),
        "seed": episode.get("seed", 20261223), "output_bytes": output.stat().st_size,
        "files": [str(path.relative_to(episode_path.parent)) for path in sorted(dist.iterdir()) if path.is_file()],
        "narration_clips": audio_report["narration"],
    }
    (dist / "build.json").write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"complete: {output} ({output.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
