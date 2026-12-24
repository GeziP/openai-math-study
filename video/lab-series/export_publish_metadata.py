#!/usr/bin/env python3
"""Export Bilibili / YouTube publishing metadata for all 39 science videos."""
from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parents[1]
MANIFEST = ROOT / "manifest.json"
RELEASE_BASE = "https://github.com/GeziP/openai-math-study/releases/download/videos-v1"
LIVE_BASE = "https://gezip.github.io/openai-math-study"


def read_summary_line(lab_meta_path: Path, lab_id: str) -> str:
    txt = lab_meta_path.read_text(encoding="utf-8")
    pattern = re.compile(rf'"{re.escape(lab_id)}":\s*\("[^"]*",\s*"[^"]*",\s*"([^"]*)"\)')
    match = pattern.search(txt)
    return match.group(1) if match else ""


def extract_title_from_script(script_path: Path) -> str:
    if not script_path.exists():
        return ""
    for line in script_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def make_tags(title: str, lab_id: str, batch: int) -> list[str]:
    base = ["数学科普", "可视化数学", "数学小白导览", "互动实验", "数学思维"]
    clean = re.split(r"[：:，,？?]", title)[0].strip()
    if clean and clean not in base:
        base.insert(0, clean)
    if lab_id == "chaos":
        base.extend(["分形", "混沌游戏", "谢尔宾斯基三角形"])
    elif batch == 1:
        base.append("数论")
    elif batch == 2:
        base.extend(["数论", "组合数学"])
    elif batch == 3:
        base.append("算法")
    elif batch == 4:
        base.append("理论计算机")
    elif batch == 5:
        base.extend(["分析", "几何"])
    elif batch == 6:
        base.extend(["动力系统", "物理"])
    elif batch == 7:
        base.extend(["混沌", "图论"])
    elif batch == 8:
        base.extend(["概率", "渗流"])
    deduped: list[str] = []
    for tag in base:
        if tag not in deduped:
            deduped.append(tag)
    return deduped[:10]


def make_entry(
    ep_id: str,
    lab_id: str,
    batch: int,
    title: str,
    video_title: str,
    duration: float,
    asset_filename: str,
    cover_rel: str,
    srt_rel: str,
    summary: str,
) -> dict:
    live_lab_url = f"{LIVE_BASE}/labs/{lab_id}.html"
    release_url = f"{RELEASE_BASE}/{asset_filename}"
    bilibili_title = f"【数学可视化】{video_title}"
    if len(bilibili_title) > 80:
        bilibili_title = bilibili_title[:79] + "…"
    description = "\n".join([
        f"{video_title}（对应互动实验：{title}）",
        summary,
        "",
        f"▶ 在线动手玩互动实验：{live_lab_url}",
        f"▶ 视频合集页：{LIVE_BASE}/videos.html",
        f"▶ 源码与数学说明：https://github.com/GeziP/openai-math-study/tree/main/video/{'chaos-game' if ep_id == 'chaos-game' else 'lab-series/episodes/' + ep_id}",
        "",
        "说明：本片为教学与实验演示，用于建立直觉，不代替数学证明。",
        "开源项目「数学小白导览」（文字 CC BY 4.0，代码 MIT，非 OpenAI 官方）。",
    ])
    return {
        "id": ep_id,
        "lab_id": lab_id,
        "batch": batch,
        "asset_filename": asset_filename,
        "release_url": release_url,
        "live_lab_url": live_lab_url,
        "title": title,
        "video_title": video_title,
        "duration_seconds": round(duration, 3),
        "bilibili_title": bilibili_title,
        "description": description,
        "tags": make_tags(title, lab_id, batch),
        "cover_path": cover_rel,
        "srt_path": srt_rel,
    }


def main() -> int:
    build_py = REPO_ROOT / "tools" / "build.py"
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries: list[dict] = []

    chaos_script = REPO_ROOT / "video" / "chaos-game" / "script.md"
    entries.append(make_entry(
        ep_id="chaos-game",
        lab_id="chaos",
        batch=0,
        title="混沌游戏：自相似图形",
        video_title=extract_title_from_script(chaos_script) or "随机丢点，为什么长出数学分形？",
        duration=75.0,
        asset_filename="chaos-game.mp4",
        cover_rel="video/chaos-game/dist/cover.png",
        srt_rel="video/chaos-game/dist/chaos-game.srt",
        summary=read_summary_line(build_py, "chaos"),
    ))

    for item in manifest["episodes"]:
        ep_id = item["id"]
        ep_dir = ROOT / "episodes" / ep_id
        build_info = json.loads((ep_dir / "dist" / "build.json").read_text(encoding="utf-8"))
        report = json.loads((ep_dir / "verification.json").read_text(encoding="utf-8"))
        duration = float(report["media"]["format"]["duration"])
        video_title = build_info.get("title") or report.get("title") or item["title"]
        entries.append(make_entry(
            ep_id=ep_id,
            lab_id=ep_id,
            batch=int(item["batch"]),
            title=item["title"],
            video_title=video_title,
            duration=duration,
            asset_filename=f"{ep_id}.mp4",
            cover_rel=f"video/lab-series/episodes/{ep_id}/dist/cover.png",
            srt_rel=f"video/lab-series/episodes/{ep_id}/dist/{ep_id}.srt",
            summary=read_summary_line(build_py, ep_id),
        ))

    if len(entries) != 39:
        raise ValueError(f"Expected 39 metadata entries, got {len(entries)}")

    out_json = ROOT / "publish-metadata.json"
    out_md = ROOT / "publish-metadata.md"
    out_json.write_text(json.dumps({"version": 1, "release_tag": "videos-v1", "count": len(entries), "videos": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 39 支科普视频分发元数据（B 站 / YouTube）",
        "",
        "由 `export_publish_metadata.py` 自动生成。每支视频包含标题、简介、标签、封面路径、SRT 字幕路径、Release 下载直链与对应互动实验直链。",
        "",
        "| 批次 | ID | 视频标题 | 时长 | 互动实验 | 成片资产 |",
        "|---:|---|---|---:|---|---|",
    ]
    for e in entries:
        batch_label = "参考样片" if e["batch"] == 0 else f"批次 {e['batch']:02d}"
        lines.append(f"| {batch_label} | `{e['id']}` | {e['video_title']} | {e['duration_seconds']:.1f}s | [实验页]({e['live_lab_url']}) | `{e['asset_filename']}` |")
    lines.append("")
    for e in entries:
        batch_label = "参考样片" if e["batch"] == 0 else f"批次 {e['batch']:02d}"
        lines.extend([
            f"## {e['id']} · {e['title']}（{batch_label}）",
            "",
            f"- **推荐标题**：{e['bilibili_title']}",
            f"- **时长**：{e['duration_seconds']:.1f}s",
            f"- **标签**：{'、'.join(e['tags'])}",
            f"- **封面**：`{e['cover_path']}`",
            f"- **字幕**：`{e['srt_path']}`",
            f"- **直链**：{e['release_url']}",
            "",
            "```text",
            e["description"],
            "```",
            "",
        ])
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"exported {len(entries)} video entries to {out_json} and {out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
