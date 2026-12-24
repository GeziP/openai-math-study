#!/usr/bin/env python3
"""Generate deterministic local Chinese SAPI narration for one episode."""
from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent

SAPI_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$lines = Get-Content -LiteralPath (Join-Path $env:LAB_VOICE_DIR 'lines.json') -Raw -Encoding UTF8 | ConvertFrom-Json

$preferred = @('Microsoft Yaoyao Desktop', 'Microsoft Huihui Desktop', 'Microsoft Yaoyao', 'Microsoft Huihui')
$voices = @($synth.GetInstalledVoices())
$selected = $null
foreach ($name in $preferred) {
    $selected = $voices | Where-Object { $_.VoiceInfo.Name -eq $name -and $_.VoiceInfo.Culture.Name -like 'zh-*' } | Select-Object -First 1
    if ($selected) { break }
}
if (-not $selected) {
    $selected = $voices | Where-Object { $_.VoiceInfo.Culture.Name -like 'zh-*' } | Select-Object -First 1
}
if (-not $selected) {
    throw 'No installed Chinese SAPI voice was found.'
}

$synth.SelectVoice($selected.VoiceInfo.Name)
$synth.Rate = [double]$env:LAB_VOICE_RATE
$synth.Volume = 100
Write-Host ("SAPI voice: {0}, rate: {1}" -f $selected.VoiceInfo.Name, $synth.Rate)

try {
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $path = Join-Path $env:LAB_VOICE_DIR ('scene-{0:D2}.wav' -f ($i + 1))
        $synth.SetOutputToWaveFile($path)
        $synth.Speak($lines[$i])
        $synth.SetOutputToNull()
        Write-Host ("Wrote {0}" -f $path)
    }
}
finally {
    $synth.Dispose()
}
"""


def run_sapi(voice_dir: Path, rate: float = 1.0) -> None:
    encoded = base64.b64encode(SAPI_SCRIPT.encode("utf-16-le")).decode("ascii")
    env = os.environ.copy()
    env["LAB_VOICE_DIR"] = str(voice_dir)
    env["LAB_VOICE_RATE"] = str(rate)
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
        check=True,
        env=env,
    )


def load_episode(path: Path) -> dict:
    spec = importlib.util.spec_from_file_location("lab_episode", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load episode module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.EPISODE


def generate(episode_path: Path, force: bool = False) -> Path:
    episode = load_episode(episode_path)
    voice_dir = episode_path.parent / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    lines = [scene["narration"] for scene in episode["scenes"]]
    lines_path = voice_dir / "lines.json"
    previous = None
    if lines_path.exists():
        try:
            previous = json.loads(lines_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            previous = None
    force = force or previous != lines
    lines_path.write_text(json.dumps(lines, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    expected = [voice_dir / f"scene-{index:02d}.wav" for index in range(1, len(lines) + 1)]
    if not force and all(path.exists() and path.stat().st_size > 44 for path in expected):
        print(f"voice already present: {voice_dir}")
        return voice_dir
    run_sapi(voice_dir)
    missing = [str(path) for path in expected if not path.exists() or path.stat().st_size <= 44]
    if missing:
        raise RuntimeError(f"SAPI did not create narration files: {missing}")
    return voice_dir


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("episode", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    episode_path = args.episode.resolve()
    if not episode_path.exists():
        episode_path = (ROOT / args.episode).resolve()
    generate(episode_path, args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
