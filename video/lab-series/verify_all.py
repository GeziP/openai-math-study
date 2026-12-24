#!/usr/bin/env python3
"""Run full-series media, deliverable, manifest, and reproducibility checks."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parents[1]
MANIFEST = ROOT / "manifest.json"
VERIFIER = ROOT / "verify_episode.py"
SUMMARY = ROOT / "verification-summary.json"
EXPECTED_IDS = (
    "primes", "liouville", "convergents", "egyptian", "gaussian",
    "modpow", "elliptic", "totient", "ramsey", "heilbronn",
    "maxcut", "ap3", "editdist", "subsetsum", "courtade",
    "matmul", "wl", "superstring", "sat", "shuffle",
    "fourier", "littlewood", "mahler", "latticeenergy", "propeller",
    "randomwalk", "ising", "vdp", "catmap", "standardmap",
    "billiard", "bernoulli", "vdw", "crossing", "trianglerem",
    "percolation", "fpp", "signmatrix",
)


def required_files(episode_id: str, source_only: bool = False) -> list[Path]:
    folder = ROOT / "episodes" / episode_id
    files = [
        folder / "episode.py",
        folder / "script.md",
        folder / "storyboard.md",
        folder / "math-notes.md",
        folder / "voice" / "lines.json",
        folder / "verification.json",
        folder / "dist" / f"{episode_id}.srt",
        folder / "dist" / "cover.png",
        folder / "dist" / "audio-report.json",
        folder / "dist" / "build.json",
    ]
    if not source_only:
        files.append(folder / "dist" / f"{episode_id}.mp4")
    return files


def inspect_report(episode_id: str, source_only: bool = False) -> tuple[dict, list[str]]:
    folder = ROOT / "episodes" / episode_id
    errors: list[str] = []
    report_path = folder / "verification.json"
    video_path = folder / "dist" / f"{episode_id}.mp4"
    if not report_path.exists():
        return {}, ["missing verification.json"]
    if not source_only and not video_path.exists():
        return {}, ["missing MP4"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("episode") != episode_id:
        errors.append("verification report id mismatch")
    if report.get("passed") is not True:
        errors.append("verification report passed is not true")
    failed = [item["name"] for item in report.get("checks", []) if not item.get("passed")]
    if failed:
        errors.append(f"failed checks: {', '.join(failed)}")

    media = report.get("media", {})
    streams = media.get("streams", [])
    video = next((item for item in streams if item.get("codec_type") == "video"), {})
    audio = next((item for item in streams if item.get("codec_type") == "audio"), {})
    duration = float(media.get("format", {}).get("duration", 0.0))
    size = int(media.get("format", {}).get("size", 0))
    if not 75.0 <= duration <= 90.0:
        errors.append(f"duration out of range: {duration}")
    if video.get("codec_name") != "h264" or video.get("pix_fmt") != "yuv420p":
        errors.append("video codec/pixel format mismatch")
    if (video.get("width"), video.get("height")) != (1920, 1080):
        errors.append("resolution mismatch")
    if video.get("r_frame_rate") != "30/1" or video.get("avg_frame_rate") != "30/1":
        errors.append("frame rate mismatch")
    if audio.get("codec_name") != "aac" or int(audio.get("sample_rate", 0)) != 48_000 or int(audio.get("channels", 0)) != 2:
        errors.append("audio codec/rate/channels mismatch")
    if source_only:
        actual_size = size
    else:
        actual_size = video_path.stat().st_size
        if size != actual_size:
            errors.append(f"report size {size} != actual size {actual_size}")
    if actual_size <= 2_000_000:
        errors.append("MP4 unexpectedly small")
    if len(report.get("srt_entries", [])) < 6:
        errors.append("SRT has fewer than six entries")

    with Image.open(folder / "dist" / "cover.png") as cover:
        if cover.size != (1920, 1080) or cover.mode != "RGB":
            errors.append(f"cover mismatch: {cover.size} {cover.mode}")

    wavs = list((folder / "voice").glob("scene-*.wav"))
    if not source_only and (len(wavs) < 6 or any(path.stat().st_size <= 44 for path in wavs)):
        errors.append("missing or empty narration WAVs")
    for name in ("script.md", "storyboard.md", "math-notes.md"):
        if (folder / name).stat().st_size <= 200:
            errors.append(f"{name} is empty or too short")

    source = (folder / "episode.py").read_text(encoding="utf-8")
    uses_randomness = bool(re.search(r"random\.|default_rng|Random\(", source))
    if uses_randomness and not re.search(r"\bseed\b|\bSEED\b", source):
        errors.append("random process without explicit seed")

    details = {
        "id": episode_id,
        "duration_seconds": duration,
        "bytes": actual_size,
        "scenes": len(report.get("srt_entries", [])),
        "checks": len(report.get("checks", [])),
        "failed_checks": failed,
        "integrated_lufs": report.get("audio", {}).get("integrated_lufs"),
        "true_peak_dbfs": report.get("audio", {}).get("true_peak_dbfs"),
        "narration_wavs": len(wavs) if not source_only else len(report.get("srt_entries", [])),
    }
    return details, errors


def verify_one(episode_id: str, reuse_reports: bool, source_only: bool = False) -> dict:
    errors: list[str] = []
    missing = [str(path.relative_to(REPO_ROOT)) for path in required_files(episode_id, source_only=source_only) if not path.exists()]
    if missing:
        errors.append(f"missing files: {', '.join(missing)}")
    verifier_output = ""
    if not reuse_reports and not source_only and not missing:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, "-B", str(VERIFIER), str(ROOT / "episodes" / episode_id)],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        verifier_output = result.stdout
        if result.returncode != 0:
            errors.append(f"verify_episode.py exit {result.returncode}")
    details, report_errors = inspect_report(episode_id, source_only=source_only)
    errors.extend(report_errors)
    return {
        **details,
        "passed": not errors,
        "errors": errors,
        "verifier_tail": verifier_output.splitlines()[-8:],
    }


def load_manifest() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ids = [item["id"] for item in manifest.get("episodes", [])]
    if len(ids) != 38 or len(set(ids)) != 38:
        raise ValueError("manifest must contain 38 unique episode ids")
    if set(ids) != set(EXPECTED_IDS):
        raise ValueError("manifest ids differ from the approved 38-episode plan")
    for item in manifest["episodes"]:
        if item.get("status") != "complete":
            raise ValueError(f"manifest status is not complete: {item['id']}")
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-reports", action="store_true", help="Trust existing verification.json instead of rerunning media checks")
    parser.add_argument("--source-only", action="store_true", help="Verify tracked sources, covers, SRTs, docs, and verification reports without local MP4/WAV files")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--output", type=Path, default=SUMMARY)
    args = parser.parse_args(argv)
    if args.jobs < 1 or args.jobs > 8:
        parser.error("--jobs must be between 1 and 8")

    manifest = load_manifest()
    rows: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(verify_one, item["id"], args.reuse_reports, args.source_only): item["id"] for item in manifest["episodes"]}
        for future in concurrent.futures.as_completed(futures):
            row = future.result()
            rows.append(row)
            print(f"[{'PASS' if row['passed'] else 'FAIL'}] {row['id']}", flush=True)

    order = {episode_id: index for index, episode_id in enumerate(EXPECTED_IDS)}
    rows.sort(key=lambda row: order[row["id"]])
    passed = sum(row["passed"] for row in rows)
    summary = {
        "passed": passed == 38,
        "complete": passed,
        "total": 38,
        "reused_reports": args.reuse_reports,
        "source_only": args.source_only,
        "episodes": rows,
    }
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("\nEpisode       Duration   Bytes       Checks  Result")
    for row in rows:
        print(f"{row['id']:<13} {row['duration_seconds']:>7.3f}s  {row['bytes']:>10,}  {row['checks']:>6}  {'PASS' if row['passed'] else 'FAIL'}")
    print(f"\n{passed}/38 complete; summary: {args.output}")
    if passed != 38:
        for row in rows:
            if not row["passed"]:
                print(f"\n{row['id']}:")
                for error in row["errors"]:
                    print(f"  - {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
