# Chaos Game Video Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Render a reproducible 75-second Chinese science video explaining how the chaos game produces the Sierpinski triangle.

**Architecture:** A Python renderer generates deterministic point clouds and 1080p frames with Pillow/NumPy, streams raw frames to FFmpeg, and muxes locally synthesized Chinese narration with an original generated soundtrack. PowerShell uses the installed Chinese SAPI voice for offline TTS.

**Tech Stack:** Python 3.14, Pillow, NumPy, PowerShell System.Speech, FFmpeg/FFprobe 9.

## Global Constraints

- Output: 1920x1080, 30fps, 75 seconds, H.264/AAC MP4.
- Fixed random seed for every point cloud.
- Chinese narration and burned-in Simplified Chinese subtitles.
- No third-party music or footage.
- All generated files live under `video/chaos-game/`.
- Final video must pass FFprobe, frame sampling, black-frame detection, and audio peak checks.

---

### Task 1: Script, Storyboard, and Voice Assets

**Files:**
- Create: `video/chaos-game/script.md`
- Create: `video/chaos-game/storyboard.md`
- Create: `video/chaos-game/make_voice.ps1`
- Create: `video/chaos-game/voice/scene-01.wav` through `scene-07.wav`

**Interfaces:**
- Produces: seven mono WAV files named `scene-01.wav` through `scene-07.wav`.
- Scene start seconds: `0, 6, 18, 32, 48, 62, 72`.
- Scene durations: `6, 12, 14, 16, 14, 10, 3`.

- [ ] **Step 1: Write the narration script**

```text
01 如果随机也有形状，你信吗？看下去。
02 画一个三角形，随便选一个起点。每一步，随机挑一个顶点，朝它走一半，在落点画一个点。重复。
03 一个点，十个点，一百个点，一千个点。看起来，只是一团混乱。
04 但当点数来到一万、十万，混乱突然退场。一个三角形，连同中间层层空洞，从随机里浮现。
05 秘密藏在三个角里。把整个图形缩小一半，正好得到三个相同的副本。它们拼在一起，又是原来的三角形。这就叫自相似。
06 如果改成走三分之一，点会变成一小撮尘埃；如果走百分之五十五，三块开始重叠。随机规则里，藏着几何。
07 打开数学小白导览，亲手玩一局。
```

- [ ] **Step 2: Write the storyboard with the seven timed beats from the design doc.**

- [ ] **Step 3: Implement offline TTS**

```powershell
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice = $synth.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Name -eq 'Microsoft Yaoyao Desktop' } | Select-Object -First 1
if ($voice) { $synth.SelectVoice($voice.VoiceInfo.Name) }
$synth.Rate = 1
$synth.SetOutputToWaveFile($path)
$synth.Speak($text)
$synth.Dispose()
```

- [ ] **Step 4: Generate and measure all seven WAV files**

Run: `powershell -NoProfile -ExecutionPolicy Bypass -File video/chaos-game/make_voice.ps1`

Expected: seven WAV files exist and each is shorter than its scene duration.

### Task 2: Deterministic Animation Renderer

**Files:**
- Create: `video/chaos-game/render.py`
- Create: `video/chaos-game/dist/silent.mp4`

**Interfaces:**
- `chaos_points(vertices, ratio, count, seed) -> list[tuple[float, float, int]]`
- `render_frame(time_seconds) -> PIL.Image.Image`
- `write_srt(path) -> None`
- `main() -> int`

- [ ] **Step 1: Implement point generation**

```python
def chaos_points(vertices, ratio, count, seed):
    rng = np.random.default_rng(seed)
    point = np.array([0.5, 0.5], dtype=float)
    out = []
    for _ in range(count + 30):
        index = int(rng.integers(0, len(vertices)))
        point = ratio * point + (1.0 - ratio) * vertices[index]
        out.append((float(point[0]), float(point[1]), index))
    return out[30:]
```

- [ ] **Step 2: Implement the seven scene renderers**

Scene functions: `scene_hook`, `scene_rule`, `scene_chaos`, `scene_reveal`, `scene_self_similarity`, `scene_parameters`, `scene_outro`.

Each returns a 1920x1080 RGB Pillow image and draws its own subtitle strip.

- [ ] **Step 3: Implement frame streaming**

```python
proc = subprocess.Popen(
    ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", "1920x1080", "-r", "30", "-i", "-", "-an",
     "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", "video/chaos-game/dist/silent.mp4"],
    stdin=subprocess.PIPE,
)
for frame_index in range(75 * 30):
    proc.stdin.write(np.asarray(render_frame(frame_index / 30), dtype=np.uint8).tobytes())
```

- [ ] **Step 4: Add self-test mode**

Run: `py video/chaos-game/render.py --self-test`

Expected: point counts, image size, scene boundaries, and SRT timing assertions pass.

- [ ] **Step 5: Render silent video**

Run: `py video/chaos-game/render.py`

Expected: `dist/silent.mp4` is 75 seconds, 1920x1080, 30fps.

### Task 3: Soundtrack, Mix, and Final Encode

**Files:**
- Create: `video/chaos-game/make_audio.py`
- Create: `video/chaos-game/dist/mix.wav`
- Create: `video/chaos-game/dist/chaos-game.mp4`
- Create: `video/chaos-game/dist/chaos-game.srt`
- Create: `video/chaos-game/dist/cover.png`

**Interfaces:**
- Consumes: `voice/scene-01.wav` through `scene-07.wav`.
- Produces: 48kHz stereo `mix.wav`, final MP4, SRT, PNG cover.

- [ ] **Step 1: Implement original ambient audio**

```python
sample_rate = 48000
duration = 75.0
t = np.arange(int(sample_rate * duration)) / sample_rate
bed = 0.015 * np.sin(2 * np.pi * 110 * t) + 0.008 * np.sin(2 * np.pi * 164.81 * t)
```

Add slow amplitude modulation, soft transition noises, and a final fade.

- [ ] **Step 2: Mix narration at scene start times**

Convert each voice WAV to 48kHz stereo, read PCM samples, and add it to the mix at `0, 6, 18, 32, 48, 62, 72` seconds. Normalize the voice bus before adding the quiet bed.

- [ ] **Step 3: Encode final MP4**

```bash
ffmpeg -y -i video/chaos-game/dist/silent.mp4 -i video/chaos-game/dist/mix.wav \
  -c:v copy -c:a aac -b:a 192k \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -t 75 video/chaos-game/dist/chaos-game.mp4
```

- [ ] **Step 4: Export SRT and cover**

Write subtitles from the same scene timing table. Export the 40-second reveal frame as `cover.png`.

### Task 4: Verification and Documentation

**Files:**
- Create: `video/chaos-game/README.md`
- Modify: `video/chaos-game/README.md` with measured results.

**Interfaces:**
- Consumes: final MP4, SRT, cover, render sources.
- Produces: reproducible build instructions and verification record.

- [ ] **Step 1: Probe the final file**

Run: `ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,sample_rate,channels -of json video/chaos-game/dist/chaos-game.mp4`

Expected: duration about 75, H.264, 1920x1080, 30fps, AAC, 48kHz stereo.

- [ ] **Step 2: Extract one frame per scene**

Run: `ffmpeg -y -ss 3 -i video/chaos-game/dist/chaos-game.mp4 -frames:v 1 video/chaos-game/dist/check-01.png` and repeat at `12, 25, 40, 55, 67, 74` seconds.

- [ ] **Step 3: Check black frames and audio peaks**

```bash
ffmpeg -i video/chaos-game/dist/chaos-game.mp4 -vf blackdetect=d=0.2:pix_th=0.05 -an -f null -
ffmpeg -i video/chaos-game/dist/chaos-game.mp4 -af volumedetect -vn -f null -
```

Expected: no unintended black interval; max volume below 0 dBFS.

- [ ] **Step 4: Document and commit**

Record actual duration, file size, voice, random seed, and verification commands in `README.md`, then commit all video sources and final assets.
