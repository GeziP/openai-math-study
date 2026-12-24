#!/usr/bin/env python3
"""Verify media streams, full decode, black frames, loudness, subtitles, and scene samples."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from render_episode import load_episode, validate_episode


def run(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace")


def parse_srt(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig").strip()
    blocks = re.split(r"\n\s*\n", text)
    entries: list[dict] = []
    time_pattern = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3}) --> (\d{2}):(\d{2}):(\d{2}),(\d{3})")
    for expected_index, block in enumerate(blocks, 1):
        lines = block.splitlines()
        if len(lines) < 3 or int(lines[0]) != expected_index:
            raise ValueError(f"Malformed SRT block {expected_index}")
        match = time_pattern.fullmatch(lines[1].strip())
        if not match:
            raise ValueError(f"Malformed SRT timestamp in block {expected_index}")
        values = [int(value) for value in match.groups()]
        start = values[0] * 3600 + values[1] * 60 + values[2] + values[3] / 1000
        end = values[4] * 3600 + values[5] * 60 + values[6] + values[7] / 1000
        entries.append({"start": start, "end": end, "text": " ".join(lines[2:]).strip()})
    return entries


def verify(episode_dir: Path) -> dict:
    episode_path = episode_dir / "episode.py"
    episode = load_episode(episode_path)
    validate_episode(episode)
    dist = episode_dir / "dist"
    video_path = dist / f"{episode['id']}.mp4"
    srt_path = dist / f"{episode['id']}.srt"
    cover_path = dist / "cover.png"
    required = [
        episode_path, video_path, srt_path, cover_path,
        episode_dir / "script.md", episode_dir / "storyboard.md", episode_dir / "math-notes.md",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing deliverables: {missing}")

    checks: list[dict] = []

    def check(name: str, passed: bool, detail) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    probe_result = run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,size,bit_rate:stream=index,codec_name,codec_type,width,height,pix_fmt,r_frame_rate,avg_frame_rate,sample_rate,channels,duration",
        "-of", "json", str(video_path),
    ])
    check("ffprobe", probe_result.returncode == 0, probe_result.stderr.strip() or "ok")
    if probe_result.returncode != 0:
        raise RuntimeError(probe_result.stderr)
    probe = json.loads(probe_result.stdout)
    video = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    audio = next(stream for stream in probe["streams"] if stream["codec_type"] == "audio")
    duration = float(probe["format"]["duration"])
    size = int(probe["format"]["size"])
    check("duration_range", 75.0 <= duration <= 90.0, f"{duration:.3f}s")
    check("duration_match", abs(duration - float(episode["duration"])) <= 0.08, f"expected {episode['duration']:.3f}s")
    check("resolution", video["width"] == 1920 and video["height"] == 1080, f"{video['width']}x{video['height']}")
    check("frame_rate", video["r_frame_rate"] == "30/1" and video["avg_frame_rate"] == "30/1", f"{video['r_frame_rate']} / {video['avg_frame_rate']}")
    check("video_codec", video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p", f"{video['codec_name']} / {video['pix_fmt']}")
    check("audio_codec", audio["codec_name"] == "aac" and int(audio["sample_rate"]) == 48_000 and int(audio["channels"]) == 2, f"{audio['codec_name']} / {audio['sample_rate']}Hz / {audio['channels']}ch")
    check("file_size", size > 2_000_000, f"{size:,} bytes")

    decode = run(["ffmpeg", "-v", "error", "-i", str(video_path), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"])
    check("full_decode", decode.returncode == 0 and not decode.stderr.strip(), decode.stderr.strip() or "no decode errors")

    black = run([
        "ffmpeg", "-hide_banner", "-i", str(video_path), "-an",
        "-vf", "blackdetect=d=0.25:pix_th=0.02:pic_th=0.98", "-f", "null", "-",
    ])
    black_segments = re.findall(r"black_start:[^\r\n]+", black.stderr)
    check("black_frames", black.returncode == 0 and not black_segments, black_segments or "no black segments >= 0.25s")

    volume = run(["ffmpeg", "-hide_banner", "-i", str(video_path), "-vn", "-af", "volumedetect", "-f", "null", "-"])
    mean_match = re.search(r"mean_volume:\s*(-?[\d.]+) dB", volume.stderr)
    max_match = re.search(r"max_volume:\s*(-?[\d.]+) dB", volume.stderr)
    mean_volume = float(mean_match.group(1)) if mean_match else None
    max_volume = float(max_match.group(1)) if max_match else None
    check("mean_volume", mean_volume is not None and -35.0 <= mean_volume <= -10.0, f"{mean_volume} dBFS")
    check("peak_volume", max_volume is not None and max_volume <= -0.3, f"{max_volume} dBFS")

    loudness = run(["ffmpeg", "-hide_banner", "-i", str(video_path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    integrated_matches = re.findall(r"I:\s*(-?[\d.]+) LUFS", loudness.stderr)
    true_peak_matches = re.findall(r"Peak:\s*(-?[\d.]+) dBFS", loudness.stderr)
    integrated = float(integrated_matches[-1]) if integrated_matches else None
    true_peak = float(true_peak_matches[-1]) if true_peak_matches else None
    check("integrated_loudness", integrated is not None and -18.0 <= integrated <= -14.0, f"{integrated} LUFS")
    check("true_peak", true_peak is not None and true_peak <= -1.0, f"{true_peak} dBFS")

    entries = parse_srt(srt_path)
    check("srt_scene_count", len(entries) == len(episode["scenes"]) >= 6, f"{len(entries)} entries")
    srt_ok = len(entries) == len(episode["scenes"])
    previous_end = 0.0
    for entry, scene in zip(entries, episode["scenes"], strict=False):
        srt_ok &= abs(entry["start"] - scene["start"]) <= 0.001
        srt_ok &= abs(entry["end"] - scene["end"]) <= 0.001
        srt_ok &= entry["text"] == scene["subtitle"]
        srt_ok &= entry["start"] >= previous_end - 0.001 and entry["end"] > entry["start"]
        previous_end = entry["end"]
    srt_ok &= bool(entries) and abs(entries[-1]["end"] - duration) <= 0.08
    check("srt_timing_and_text", srt_ok, "scene timing, ordering, text, and final duration")

    with Image.open(cover_path) as cover:
        check("cover", cover.size == (1920, 1080) and cover.mode == "RGB", f"{cover.size} {cover.mode}")

    samples: list[dict] = []
    for index, scene in enumerate(episode["scenes"], 1):
        timestamp = (scene["start"] + scene["end"]) / 2.0
        frame_path = dist / f"check-scene-{index:02d}.png"
        result = run([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{timestamp:.3f}", "-i", str(video_path),
            "-frames:v", "1", "-update", "1", str(frame_path),
        ])
        if result.returncode != 0 or not frame_path.exists():
            check(f"scene_{index:02d}_frame", False, result.stderr.strip() or "frame extraction failed")
            continue
        with Image.open(frame_path) as frame:
            array = np.asarray(frame.convert("RGB"))
            content_std = float(array[100:920].std())
            subtitle_bright = int(np.count_nonzero(array[950:1050].max(axis=2) > 175))
            sampled_colors = len(np.unique(array[100:920:12, ::12].reshape(-1, 3), axis=0))
            passed = frame.size == (1920, 1080) and content_std > 8.0 and subtitle_bright > 500 and sampled_colors > 40
            detail = f"t={timestamp:.2f}s, content_std={content_std:.1f}, subtitle_pixels={subtitle_bright}, colors={sampled_colors}"
            check(f"scene_{index:02d}_frame", passed, detail)
            samples.append({"scene": index, "timestamp": timestamp, "content_std": round(content_std, 2), "subtitle_pixels": subtitle_bright, "sampled_colors": sampled_colors, "file": str(frame_path.relative_to(episode_dir))})

    voice_files = [episode_dir / "voice" / f"scene-{index:02d}.wav" for index in range(1, len(episode["scenes"]) + 1)]
    check("narration_files", all(path.exists() and path.stat().st_size > 44 for path in voice_files), f"{len(voice_files)} Chinese SAPI WAVs")
    docs_ok = all((episode_dir / name).stat().st_size > 200 for name in ("script.md", "storyboard.md", "math-notes.md"))
    check("documentation", docs_ok, "script, storyboard, and math notes are nonempty")

    report = {
        "episode": episode["id"],
        "title": episode["title"],
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "media": probe,
        "audio": {"mean_volume_dbfs": mean_volume, "max_volume_dbfs": max_volume, "integrated_lufs": integrated, "true_peak_dbfs": true_peak},
        "samples": samples,
        "srt_entries": entries,
    }
    (episode_dir / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode_dir", type=Path)
    args = parser.parse_args(argv)
    episode_dir = args.episode_dir.resolve()
    if not episode_dir.exists():
        episode_dir = (Path(__file__).resolve().parent / args.episode_dir).resolve()
    report = verify(episode_dir)
    for item in report["checks"]:
        status = "PASS" if item["passed"] else "FAIL"
        print(f"[{status}] {item['name']}: {item['detail']}")
    print(f"verification {'PASSED' if report['passed'] else 'FAILED'}: {report['episode']}")
    print(f"report: {episode_dir / 'verification.json'}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
