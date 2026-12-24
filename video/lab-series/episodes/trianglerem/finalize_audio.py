#!/usr/bin/env python3
"""Apply a reproducible AAC true-peak safety trim after the shared pipeline."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path


EPISODE_ID = "trianglerem"
GAIN_DB = -0.6


def main() -> None:
    dist = Path(__file__).resolve().parent / "dist"
    source = dist / f"{EPISODE_ID}.mp4"
    temporary = dist / f"{EPISODE_ID}.trim.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
        "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
        "-af", f"volume={GAIN_DB}dB", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(temporary),
    ], check=True)
    temporary.replace(source)
    build_path = dist / "build.json"
    if build_path.exists():
        build = json.loads(build_path.read_text(encoding="utf-8"))
        build["output_bytes"] = source.stat().st_size
        build["audio_trim_db"] = GAIN_DB
        build["files"] = sorted(str(path.relative_to(dist)) for path in dist.iterdir() if path.is_file())
        build_path.write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"finalized {source} with {GAIN_DB} dB audio safety trim")


if __name__ == "__main__":
    main()
