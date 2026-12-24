#!/usr/bin/env python3
"""Generate the offline gallery and series README from manifest and verification reports."""
from __future__ import annotations

import html
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "manifest.json"


def load_episodes() -> list[dict]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    episodes: list[dict] = []
    for item in manifest["episodes"]:
        episode_id = item["id"]
        report = json.loads((ROOT / "episodes" / episode_id / "verification.json").read_text(encoding="utf-8"))
        if report.get("passed") is not True:
            raise ValueError(f"Cannot catalog unverified episode: {episode_id}")
        episodes.append({
            **item,
            "duration": float(report["media"]["format"]["duration"]),
            "bytes": int(report["media"]["format"]["size"]),
            "scenes": len(report.get("srt_entries", [])),
            "lufs": report.get("audio", {}).get("integrated_lufs"),
        })
    return episodes


def format_bytes(size: int) -> str:
    return f"{size / (1024 * 1024):.2f} MiB"


RELEASE_BASE = "https://github.com/GeziP/openai-math-study/releases/download/videos-v1"


def render_card(episode: dict) -> str:
    episode_id = episode["id"]
    title = html.escape(episode["title"])
    batch = episode["batch"]
    duration = episode["duration"]
    size = format_bytes(episode["bytes"])
    scenes = episode["scenes"]
    return f"""
      <article class="episode" data-batch="{batch}" data-search="{episode_id} {html.escape(episode['title'], quote=True)}">
        <video controls preload="none" poster="episodes/{episode_id}/dist/cover.png">
          <source src="episodes/{episode_id}/dist/{episode_id}.mp4" type="video/mp4">
          <source src="{RELEASE_BASE}/{episode_id}.mp4" type="video/mp4">
        </video>
        <div class="episode-body">
          <div class="episode-kicker">批次 {batch:02d} · {scenes} 场</div>
          <h2>{title}</h2>
          <div class="episode-meta">{duration:.3f} 秒 · {size}</div>
          <nav class="episode-links" aria-label="{title} 交付文件">
            <a href="episodes/{episode_id}/dist/{episode_id}.srt">字幕</a>
            <a href="episodes/{episode_id}/script.md">旁白稿</a>
            <a href="episodes/{episode_id}/storyboard.md">分镜</a>
            <a href="episodes/{episode_id}/math-notes.md">数学说明</a>
            <a href="episodes/{episode_id}/episode.py">源码</a>
            <a href="episodes/{episode_id}/verification.json">验收报告</a>
          </nav>
        </div>
      </article>"""


def build_html(episodes: list[dict]) -> str:
    cards = "\n".join(render_card(episode) for episode in episodes)
    options = "\n".join(f'<option value="{batch}">批次 {batch:02d}</option>' for batch in range(1, 9))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>互动实验科普视频系列</title>
  <style>
    :root {{ color-scheme: dark; --bg: #080d18; --panel: #111a28; --line: #26364a; --ink: #f2f7fa; --muted: #97a9bc; --accent: #45dcd7; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: var(--bg); color: var(--ink); font-family: "Microsoft YaHei UI", "Microsoft YaHei", system-ui, sans-serif; line-height: 1.5; }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    header {{ border-bottom: 1px solid var(--line); background: #0b1320; }}
    .header-inner {{ max-width: 1500px; margin: 0 auto; padding: 28px 24px 22px; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(28px, 4vw, 44px); line-height: 1.15; letter-spacing: 0; }}
    .summary {{ margin: 0; color: var(--muted); }}
    main {{ max-width: 1500px; margin: 0 auto; padding: 24px; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: end; margin-bottom: 20px; }}
    label {{ display: grid; gap: 6px; color: var(--muted); font-size: 14px; }}
    input, select {{ min-height: 42px; border: 1px solid var(--line); border-radius: 6px; background: #0d1623; color: var(--ink); padding: 8px 12px; font: inherit; }}
    input {{ width: min(420px, 100%); }}
    .count {{ margin-left: auto; color: var(--muted); align-self: center; }}
    .gallery {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 420px), 1fr)); gap: 20px; }}
    .episode {{ overflow: hidden; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); }}
    video {{ display: block; width: 100%; aspect-ratio: 16 / 9; background: #000; }}
    .episode-body {{ padding: 16px; }}
    .episode-kicker {{ color: var(--accent); font-size: 13px; margin-bottom: 6px; }}
    h2 {{ margin: 0 0 8px; font-size: 20px; line-height: 1.35; letter-spacing: 0; }}
    .episode-meta {{ color: var(--muted); font-size: 14px; }}
    .episode-links {{ display: flex; flex-wrap: wrap; gap: 8px 14px; margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--line); font-size: 14px; }}
    .empty {{ display: none; color: var(--muted); padding: 40px 0; }}
    footer {{ max-width: 1500px; margin: 0 auto; padding: 24px; color: var(--muted); border-top: 1px solid var(--line); }}
    @media (max-width: 560px) {{ main, .header-inner, footer {{ padding-left: 14px; padding-right: 14px; }} .count {{ margin-left: 0; width: 100%; }} }}
  </style>
</head>
<body>
  <header>
    <div class="header-inner">
      <h1>互动实验科普视频系列</h1>
      <p class="summary">38 支中文数学实验短片 · 1920×1080 · 30fps · 中文配音与原创音轨</p>
    </div>
  </header>
  <main>
    <div class="filters">
      <label>搜索<input id="search" type="search" placeholder="标题或编号"></label>
      <label>批次<select id="batch"><option value="all">全部批次</option>{options}</select></label>
      <div class="count" id="count">{len(episodes)} 支视频</div>
    </div>
    <section class="gallery" id="gallery">{cards}
    </section>
    <div class="empty" id="empty">没有匹配的视频。</div>
  </main>
  <footer>所有视频均为实验演示，不代替数学证明。离线打开本文件即可播放。</footer>
  <script>
    const search = document.getElementById('search');
    const batch = document.getElementById('batch');
    const cards = [...document.querySelectorAll('.episode')];
    const count = document.getElementById('count');
    const empty = document.getElementById('empty');
    function applyFilters() {{
      const query = search.value.trim().toLowerCase();
      const selected = batch.value;
      let visible = 0;
      for (const card of cards) {{
        const matchesQuery = card.dataset.search.toLowerCase().includes(query);
        const matchesBatch = selected === 'all' || card.dataset.batch === selected;
        const show = matchesQuery && matchesBatch;
        card.hidden = !show;
        if (show) visible += 1;
      }}
      count.textContent = `${{visible}} 支视频`;
      empty.style.display = visible ? 'none' : 'block';
    }}
    search.addEventListener('input', applyFilters);
    batch.addEventListener('change', applyFilters);
  </script>
</body>
</html>
"""


def build_readme(episodes: list[dict]) -> str:
    rows = []
    for episode in episodes:
        rows.append(
            f"| {episode['id']} | {episode['title']} | {episode['batch']} | {episode['duration']:.3f}s | "
            f"{episode['bytes']:,} B | {episode['scenes']} | {episode['lufs']} LUFS |"
        )
    table = "\n".join(rows)
    return f"""# 互动实验科普视频系列

38 支中文互动实验科普短片，全部对标 `video/chaos-game/dist/chaos-game.mp4`。每支均为 1920×1080、30fps、H.264/AAC、48kHz 立体声，时长 75～90 秒，包含中文配音、原创合成音轨、烧录字幕、SRT、封面、旁白稿、分镜、数学说明和可复现源码。

## 观看

直接用浏览器打开 `index.html`。页面不依赖外部框架，可按标题或编号搜索，并按批次筛选。`<video>` 默认优先加载本地 `episodes/<id>/dist/<id>.mp4`，若本地未下载成片则回退至 GitHub Release `videos-v1` 直链播放。

## 分发与仓库瘦身

Git 仓库保留全部源码、旁白稿、分镜、数学说明、SRT 字幕、封面 PNG 与验收证据（`verification.json`、`dist/build.json`、`dist/audio-report.json`）。全部 39 支成片 MP4（含 `video/chaos-game` 参考样片）托管于 GitHub Release `videos-v1`，可复现的配音 `.wav` 不入库。

## 质量与数学边界

- 每支至少 6 个有意义分镜，并使用该实验专属的数学动画。
- 随机过程使用固定种子；确定性计算不伪装成随机实验。
- 数学说明明确参数、简化、有限数据范围和证明边界。
- 动画用于解释和实验演示，不代替数学证明。

## 重建

依赖：Python 3.14、Pillow、NumPy、PowerShell 中文 SAPI 语音、FFmpeg/FFprobe 9。

```powershell
py video/lab-series/render_episode.py episodes/<id>/episode.py --self-test
py video/lab-series/render_episode.py episodes/<id>/episode.py
py video/lab-series/verify_episode.py episodes/<id>
```

批次 7（`billiard`、`bernoulli`、`vdw`、`crossing`、`trianglerem`）在共享管线之后额外提供了 `finalize_audio.py`，用于对 AAC 音轨做 `-0.6 dB` 真峰值安全修剪；若完整重渲染上述 5 集，请在 `render_episode.py` 后执行对应目录的 `finalize_audio.py`，再运行 `verify_episode.py`。

生成目录与系列文档：

```powershell
py video/lab-series/build_catalog.py
```

## 验收

```powershell
py video/lab-series/verify_all.py
```

快速核对已有报告：

```powershell
py video/lab-series/verify_all.py --reuse-reports
```

仅校验仓库内受控源码、封面、字幕、文档与验收报告（不含本地 MP4/WAV 时使用）：

```powershell
py video/lab-series/verify_all.py --source-only
```

总体验收结果写入 `verification-summary.json`。每支的详细证据位于对应 episode 的 `verification.json`、`dist/audio-report.json` 和 `dist/build.json`。

## Episode 清单

| ID | 标题 | 批次 | 时长 | 文件大小 | 场数 | 响度 |
|---|---|---:|---:|---:|---:|---:|
{table}

## 配音与随机种子

配音由本机中文 SAPI 生成，优先使用 `Microsoft Yaoyao Desktop` 或 `Microsoft Huihui Desktop`。各集随机种子记录在 `episode.py` 和 `dist/build.json` 中；无随机过程的 episode 使用固定元数据种子或明确标注不适用。

## 文件说明

- `framework.py`：共享绘图、图表、字幕和转场 primitives。
- `render_episode.py`：单集加载、配音、渲染、混音、编码与打包。
- `verify_episode.py`：FFprobe、完整解码、黑帧、音量、SRT、封面和抽帧检查。
- `verify_all.py`：38 集总体验收。
- `build_catalog.py`：从 manifest 和验收报告生成本 README 与 `index.html`。
"""


def main() -> int:
    episodes = load_episodes()
    (ROOT / "index.html").write_text(build_html(episodes), encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme(episodes), encoding="utf-8")
    print(f"wrote {ROOT / 'index.html'} and {ROOT / 'README.md'} for {len(episodes)} episodes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
