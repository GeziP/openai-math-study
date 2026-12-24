# Lab Video Series Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce 38 Chinese science videos, one for each remaining interactive lab, matching the 75-second chaos-game video in quality.

**Architecture:** A shared Python/Pillow/NumPy/FFmpeg framework provides rendering, TTS, audio, subtitles, encoding, and verification. Eight isolated workers create episode modules and final assets in disjoint directories. A supervisor agent integrates branches and runs full-series verification.

**Tech Stack:** Python 3.14, Pillow, NumPy, PowerShell System.Speech, FFmpeg/FFprobe 9, Orca orchestration.

## Global Constraints

- Every episode is 75～90 seconds, 1920×1080, 30fps, H.264/AAC, 48kHz stereo.
- Every episode has Chinese narration, original soundtrack, burned subtitles, SRT, cover, script, storyboard, math notes, and reproducible source.
- Every episode has at least six meaningful scenes and custom mathematical animation.
- Random processes use fixed seeds.
- Workers may only write their assigned episode directories after the framework is merged.
- No pushing, no merging to `main`, no changes to `src/`, `labs_src/`, `tools/`, or `.github/`.

---

### Task 1: Video Factory

**Files:**
- Create: `video/lab-series/framework.py`
- Create: `video/lab-series/render_episode.py`
- Create: `video/lab-series/verify_episode.py`
- Create: `video/lab-series/make_voice.py`
- Create: `video/lab-series/make_audio.py`
- Create: `video/lab-series/template.py`
- Create: `video/lab-series/episodes/totient/`

**Interfaces:**
- `EPISODE = {"id": str, "title": str, "duration": float, "scenes": list[dict], "render": callable}`
- `render_frame(t: float) -> PIL.Image.Image`
- CLI: `py video/lab-series/render_episode.py episodes/<id>/episode.py`
- CLI: `py video/lab-series/verify_episode.py episodes/<id>`

- [ ] **Step 1: Implement shared primitives**

Provide `background`, `draw_header`, `draw_subtitle`, `draw_title`, `draw_counter`, `draw_formula`, `draw_graph`, `draw_grid`, `draw_scatter`, `draw_bar_chart`, `draw_histogram`, `draw_matrix`, `draw_network`, `draw_slider`, `arrow`, `crossfade`, and deterministic RNG helpers.

- [ ] **Step 2: Implement episode renderer**

Load the episode module, validate duration and scene coverage, generate voice WAVs, stream RGB frames to FFmpeg, mix audio, write SRT and cover.

- [ ] **Step 3: Implement verifier**

Check FFprobe fields, decode the full file, run blackdetect and volumedetect, extract one frame per scene, and validate SRT timing.

- [ ] **Step 4: Build the totient reference episode**

Use at least six scenes: hook, definition, scatter plot, pattern, example, CTA. Duration must be at least 75 seconds.

- [ ] **Step 5: Verify and commit**

Run:

```bash
py video/lab-series/render_episode.py episodes/totient/episode.py
py video/lab-series/verify_episode.py episodes/totient
```

Expected: all checks pass. Commit the framework and reference episode.

### Task 2: Eight Episode Batches

**Files:**
- Create only: `video/lab-series/episodes/<assigned-id>/`

**Interfaces:**
- Consumes: the merged `video/lab-series/` framework.
- Produces: one verified episode directory per assigned lab.

- [ ] **Step 1: Read source material**

For each assigned lab, read `labs_src/lab-<id>.html`, `tools/build.py` `LAB_META`, related `src/` blocks, and `video/lab-series/template.py`.

- [ ] **Step 2: Write script, storyboard, and math notes**

Each episode must state the mathematical claim, parameters, simplifications, and what the animation does not prove.

- [ ] **Step 3: Implement custom episode module**

Use the shared framework but write a unique `render_frame(t)` with at least six scenes. Do not reuse another episode's animation with only titles changed.

- [ ] **Step 4: Render and verify each episode**

```bash
py video/lab-series/render_episode.py episodes/<id>/episode.py
py video/lab-series/verify_episode.py episodes/<id>
```

Expected: duration ≥75 seconds and all verification checks pass.

- [ ] **Step 5: Commit the batch**

Commit only the assigned episode directories. Report episode IDs, durations, file sizes, checks, and any blockers.

### Task 3: Integration and Catalog

**Files:**
- Modify: `video/lab-series/manifest.json`
- Create: `video/lab-series/index.html`
- Create: `video/lab-series/README.md`

**Interfaces:**
- Consumes: framework branch and eight batch branches.
- Produces: integrated series branch, catalog, and static gallery.

- [ ] **Step 1: Review and merge each batch**

Check file ownership, math notes, duration, and verification evidence before merging.

- [ ] **Step 2: Update manifest status**

Set each episode to `complete` only after its verifier passes.

- [ ] **Step 3: Generate static gallery**

Create `index.html` with one card per episode, embedded video, title, duration, and link to source. Keep it offline-capable and dependency-free.

- [ ] **Step 4: Write series README**

Document the quality bar, rebuild commands, episode list, voice, seeds, and verification commands.

### Task 4: Full-Series Verification

**Files:**
- Create: `video/lab-series/verify_all.py`

**Interfaces:**
- Consumes: `manifest.json` and all episode directories.
- Produces: machine-readable and human-readable verification summary.

- [ ] **Step 1: Implement aggregate verifier**

Check 38 unique IDs, required files, duration ≥75, resolution, frame rate, codecs, audio, SRT, cover, and per-episode verifier exit code.

- [ ] **Step 2: Run aggregate verification**

```bash
py video/lab-series/verify_all.py
```

Expected: 38/38 complete, 0 failures.

- [ ] **Step 3: Sample high-risk episodes**

Manually inspect at least one frame from every episode and full-playcheck episodes involving random processes, formal claims, and upstream caveats.

- [ ] **Step 4: Commit final series**

Commit manifest, gallery, README, aggregate verifier, and any integration fixes. Keep the branch as-is; do not merge to `main`.
