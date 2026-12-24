#!/usr/bin/env python3
"""Render the 75-second chaos-game explainer.

Usage:
    py video/chaos-game/render.py --self-test
    py video/chaos-game/render.py --frame 40 --output dist/frame-40.png
    py video/chaos-game/render.py
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
W, H = 1920, 1080
FPS = 30
DURATION = 75.0
SEED = 11

BG = (8, 12, 38)
BG_2 = (12, 18, 48)
INK = (242, 245, 255)
MUTED = (151, 163, 196)
GRID = (25, 34, 70)
A = (255, 112, 128)
B = (72, 220, 220)
C = (255, 209, 102)
VERTEX_COLORS = (A, B, C)

FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")

CLOUD_SIZE = 820
CLOUD_ORIGIN = (550, 60)
VERTICES = np.array(((0.50, 0.02), (0.02, 0.98), (0.98, 0.98)), dtype=np.float64)
SCENE_STARTS = (0.0, 6.0, 18.0, 32.0, 47.0, 61.0, 71.0)
SCENE_ENDS = (6.0, 18.0, 32.0, 47.0, 61.0, 71.0, 75.0)
SCENE_NAMES = (
    "scene_hook",
    "scene_rule",
    "scene_chaos",
    "scene_reveal",
    "scene_self_similarity",
    "scene_parameters",
    "scene_outro",
)
SUBTITLES = (
    "随机，也有形状？",
    "选一个顶点，朝它走一半，重复。",
    "看起来，只是一团混乱。",
    "混乱退场，三角形从随机里浮现。",
    "三个一半，拼回整体。",
    "改规则，就改形状。",
    "数学小白导览，打开互动实验。",
)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(str(path), size=size)


FONTS = {
    "title": font(76, True),
    "big": font(92, True),
    "h2": font(52, True),
    "body": font(38),
    "small": font(28),
    "tiny": font(22),
    "subtitle": font(42),
    "number": font(104, True),
}


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def mix(a, b, amount: float):
    return a + (b - a) * amount


def to_screen(point) -> tuple[float, float]:
    x, y = point
    return CLOUD_ORIGIN[0] + x * CLOUD_SIZE, CLOUD_ORIGIN[1] + y * CLOUD_SIZE


def chaos_points(vertices, ratio: float, count: int, seed: int = SEED):
    rng = np.random.default_rng(seed)
    point = np.array((0.50, 0.50), dtype=np.float64)
    out = np.empty((count, 3), dtype=np.float64)
    for i in range(count + 30):
        index = int(rng.integers(0, len(vertices)))
        point = ratio * point + (1.0 - ratio) * vertices[index]
        if i >= 30:
            out[i - 30, 0] = point[0]
            out[i - 30, 1] = point[1]
            out[i - 30, 2] = index
    return out


@lru_cache(maxsize=3)
def full_cloud(name: str):
    ratio = {"half": 0.50, "third": 1.0 / 3.0, "overlap": 0.55}[name]
    return chaos_points(VERTICES, ratio, 100_000, SEED)


@lru_cache(maxsize=32)
def cloud_image(name: str, count: int) -> Image.Image:
    points = full_cloud(name)[:count]
    px = np.clip((points[:, 0] * CLOUD_SIZE).astype(np.int32), 0, CLOUD_SIZE - 1)
    py = np.clip((points[:, 1] * CLOUD_SIZE).astype(np.int32), 0, CLOUD_SIZE - 1)
    index = py * CLOUD_SIZE + px
    colors = np.asarray(VERTEX_COLORS, dtype=np.float32)[points[:, 2].astype(np.int32)]

    density = np.bincount(index, minlength=CLOUD_SIZE * CLOUD_SIZE).astype(np.float32)
    sums = np.zeros((CLOUD_SIZE * CLOUD_SIZE, 3), dtype=np.float32)
    np.add.at(sums, index, colors)
    rgb = sums / np.maximum(density[:, None], 1.0)
    alpha = 255.0 * (1.0 - np.exp(-density / 0.85))

    rgba = np.zeros((CLOUD_SIZE * CLOUD_SIZE, 4), dtype=np.uint8)
    rgba[:, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[:, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    image = Image.fromarray(rgba.reshape(CLOUD_SIZE, CLOUD_SIZE, 4), mode="RGBA")
    glow = image.filter(ImageFilter.GaussianBlur(4.0))
    return Image.alpha_composite(glow, image)


def with_opacity(image: Image.Image, opacity: float) -> Image.Image:
    opacity = clamp(opacity)
    if opacity >= 0.999:
        return image
    result = image.copy()
    result.putalpha(result.getchannel("A").point(lambda value: int(value * opacity)))
    return result


def paste_cloud(base: Image.Image, name: str, count: int, opacity: float = 1.0) -> None:
    cloud = with_opacity(cloud_image(name, count), opacity)
    base.alpha_composite(cloud, CLOUD_ORIGIN)


def crossfade_clouds(base: Image.Image, first: tuple[str, int], second: tuple[str, int], amount: float) -> None:
    amount = ease(amount)
    paste_cloud(base, first[0], first[1], 1.0 - amount)
    paste_cloud(base, second[0], second[1], amount)


def background() -> Image.Image:
    image = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID, width=1)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID, width=1)
    draw.rectangle((0, 0, W, 930), fill=BG + (255,))
    for x in range(40, W, 80):
        for y in range(40, 930, 80):
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(34, 45, 82, 255))
    return image


def draw_header(image: Image.Image, section: str) -> None:
    draw = ImageDraw.Draw(image)
    draw.text((70, 34), "数学小白导览", font=FONTS["small"], fill=MUTED)
    draw.text((W - 70, 34), section, font=FONTS["small"], fill=MUTED, anchor="ra")


def draw_subtitle(image: Image.Image, text: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(5, 8, 24, 255))
    draw.line((70, 930, W - 70, 930), fill=(46, 58, 96, 255), width=2)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=B, width=4)

    max_width = W - 180
    lines = []
    current = ""
    for char in text:
        trial = current + char
        if draw.textlength(trial, font=FONTS["subtitle"]) > max_width and current:
            lines.append(current)
            current = char
        else:
            current = trial
    if current:
        lines.append(current)
    lines = lines[:2]
    total_height = len(lines) * 54
    y = 960 + (110 - total_height) // 2
    for line in lines:
        draw.text((W // 2, y), line, font=FONTS["subtitle"], fill=INK, anchor="ma")
        y += 54


def triangle_outline(draw: ImageDraw.ImageDraw, vertices, color, width: int = 4) -> None:
    points = [to_screen(vertex) for vertex in vertices]
    draw.line(points + [points[0]], fill=color, width=width, joint="curve")


def draw_vertices(image: Image.Image, labels: bool = True, highlight: int | None = None) -> None:
    draw = ImageDraw.Draw(image)
    for i, vertex in enumerate(VERTICES):
        x, y = to_screen(vertex)
        color = VERTEX_COLORS[i]
        radius = 15 if highlight == i else 11
        if highlight == i:
            draw.ellipse((x - 28, y - 28, x + 28, y + 28), outline=color, width=4)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
        if labels:
            draw.text((x, y - 34), chr(65 + i), font=FONTS["body"], fill=color, anchor="ms")


def dashed_line(draw: ImageDraw.ImageDraw, start, end, color, width: int = 4, dash: int = 14) -> None:
    x0, y0 = start
    x1, y1 = end
    length = math.hypot(x1 - x0, y1 - y0)
    if length == 0:
        return
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    position = 0.0
    while position < length:
        stop = min(length, position + dash)
        draw.line((x0 + ux * position, y0 + uy * position, x0 + ux * stop, y0 + uy * stop), fill=color, width=width)
        position += dash * 1.8


def arrow(draw: ImageDraw.ImageDraw, start, end, color, width: int = 6) -> None:
    x0, y0 = start
    x1, y1 = end
    draw.line((x0, y0, x1, y1), fill=color, width=width)
    angle = math.atan2(y1 - y0, x1 - x0)
    head = 20
    left = (x1 - head * math.cos(angle - 0.45), y1 - head * math.sin(angle - 0.45))
    right = (x1 - head * math.cos(angle + 0.45), y1 - head * math.sin(angle + 0.45))
    draw.polygon((end, left, right), fill=color)


def sierpinski(draw: ImageDraw.ImageDraw, vertices, depth: int, color, width: int = 3) -> None:
    if depth == 0:
        points = [to_screen(vertex) for vertex in vertices]
        draw.line(points + [points[0]], fill=color, width=width, joint="curve")
        return
    a, b, c = vertices
    ab, bc, ca = (a + b) / 2.0, (b + c) / 2.0, (c + a) / 2.0
    sierpinski(draw, (a, ab, ca), depth - 1, color, width)
    sierpinski(draw, (ab, b, bc), depth - 1, color, width)
    sierpinski(draw, (ca, bc, c), depth - 1, color, width)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background()
    draw_header(image, "混沌游戏")
    if local < 2.0:
        crossfade_clouds(image, ("half", 1_000), ("half", 10_000), local / 2.0)
    else:
        crossfade_clouds(image, ("half", 10_000), ("half", 100_000), (local - 2.0) / 3.2)
    triangle_outline(ImageDraw.Draw(image), VERTICES, (74, 88, 132), 3)
    draw = ImageDraw.Draw(image)
    title_alpha = int(255 * ease(local / 1.2))
    title_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    title_draw = ImageDraw.Draw(title_layer)
    title_draw.text((110, 210), "随机，", font=FONTS["title"], fill=INK + (title_alpha,))
    title_draw.text((110, 310), "也有形状？", font=FONTS["title"], fill=INK + (title_alpha,))
    title_draw.text((112, 445), "混沌游戏", font=FONTS["h2"], fill=B + (title_alpha,))
    image = Image.alpha_composite(image, title_layer)
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = background()
    draw_header(image, "规则只有一句")
    draw = ImageDraw.Draw(image)
    triangle_outline(draw, VERTICES, (92, 108, 156), 4)

    sequence = (0, 2, 1, 0)
    points = [np.array((0.50, 0.50))]
    for index in sequence:
        points.append((points[-1] + VERTICES[index]) / 2.0)

    step_length = 2.55
    step = min(3, int(local / step_length))
    phase = clamp((local - step * step_length) / 1.35)
    move = ease(phase)
    current = points[step]
    target = points[step + 1]
    shown = mix(current, target, move)

    for i in range(step):
        x, y = to_screen(points[i + 1])
        draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill=VERTEX_COLORS[sequence[i]])

    selected = sequence[step]
    draw_vertices(image, labels=True, highlight=selected)
    start = to_screen(current)
    end = to_screen(shown)
    vertex = to_screen(VERTICES[selected])
    dashed_line(draw, start, vertex, VERTEX_COLORS[selected], 3, 12)
    if math.hypot(end[0] - start[0], end[1] - start[1]) > 3:
        arrow(draw, start, end, VERTEX_COLORS[selected], 7)
    draw.ellipse((end[0] - 12, end[1] - 12, end[0] + 12, end[1] + 12), fill=INK, outline=VERTEX_COLORS[selected], width=4)

    draw.text((110, 220), "随机选顶点", font=FONTS["h2"], fill=INK)
    draw.text((110, 300), "朝它走 1/2", font=FONTS["h2"], fill=VERTEX_COLORS[selected])
    draw.text((110, 405), "P_new = (P + V) / 2", font=FONTS["body"], fill=MUTED)
    draw.text((110, 470), "落点画一个点", font=FONTS["body"], fill=MUTED)
    draw.text((110, 535), "重复", font=FONTS["body"], fill=MUTED)
    return image


def scene_chaos(local: float, duration: float) -> Image.Image:
    image = background()
    draw_header(image, "随机累积")
    counts = (1, 10, 100, 1_000)
    segment = duration / len(counts)
    index = min(len(counts) - 1, int(local / segment))
    phase = (local - index * segment) / segment
    if index < len(counts) - 1:
        crossfade_clouds(image, ("half", counts[index]), ("half", counts[index + 1]), phase)
    else:
        paste_cloud(image, "half", counts[index])
    triangle_outline(ImageDraw.Draw(image), VERTICES, (66, 80, 124), 3)
    draw = ImageDraw.Draw(image)
    draw.text((110, 235), f"{counts[index]:,}", font=FONTS["number"], fill=INK)
    draw.text((110, 375), "个点", font=FONTS["h2"], fill=MUTED)
    draw.text((110, 500), "看起来，", font=FONTS["h2"], fill=INK)
    draw.text((110, 570), "只是一团混乱。", font=FONTS["h2"], fill=INK)
    return image


def scene_reveal(local: float, duration: float) -> Image.Image:
    image = background()
    draw_header(image, "结构浮现")
    if local < 6.0:
        paste_cloud(image, "half", 10_000)
        count = 10_000
    else:
        crossfade_clouds(image, ("half", 10_000), ("half", 100_000), (local - 6.0) / 3.0)
        count = 100_000
    triangle_outline(ImageDraw.Draw(image), VERTICES, (66, 80, 124), 3)
    draw = ImageDraw.Draw(image)
    draw.text((110, 235), f"{count:,}", font=FONTS["number"], fill=INK)
    draw.text((110, 375), "个点", font=FONTS["h2"], fill=MUTED)
    draw.text((110, 500), "混乱退场", font=FONTS["h2"], fill=B)
    draw.text((110, 570), "结构浮现", font=FONTS["h2"], fill=B)
    return image


def scene_self_similarity(local: float, duration: float) -> Image.Image:
    image = background()
    draw_header(image, "为什么是三角形")
    paste_cloud(image, "half", 100_000, 0.16)
    draw = ImageDraw.Draw(image)
    sierpinski(draw, VERTICES, 4, (104, 122, 174), 3)

    a, b, c = VERTICES
    ab, bc, ca = (a + b) / 2.0, (b + c) / 2.0, (c + a) / 2.0
    copies = ((a, ab, ca), (ab, b, bc), (ca, bc, c))
    active = min(2, int(max(0.0, local - 2.0) / 3.0))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    for i, copy in enumerate(copies):
        if i > active:
            continue
        points = [to_screen(vertex) for vertex in copy]
        color = VERTEX_COLORS[i]
        overlay_draw.polygon(points, fill=color + (28,))
        overlay_draw.line(points + [points[0]], fill=color + (255,), width=6, joint="curve")
        center = np.mean(copy, axis=0)
        x, y = to_screen(center)
        overlay_draw.text((x, y), "1/2", font=FONTS["h2"], fill=color + (255,), anchor="mm")
    image = Image.alpha_composite(image, overlay)
    draw = ImageDraw.Draw(image)
    draw.text((110, 225), "三个一半", font=FONTS["h2"], fill=INK)
    draw.text((110, 295), "拼回整体", font=FONTS["h2"], fill=INK)
    draw.text((110, 420), "自相似", font=FONTS["big"], fill=C)
    draw.text((110, 545), "整体里有更小的自己", font=FONTS["body"], fill=MUTED)
    return image


def scene_parameters(local: float, duration: float) -> Image.Image:
    image = background()
    draw_header(image, "改规则，就改形状")
    states = (
        ("half", "c = 1/2", "经典分形", B),
        ("third", "c = 1/3", "空洞更细", C),
        ("overlap", "c = 0.55", "三块重叠", A),
    )
    segment = duration / 3.0
    index = min(2, int(local / segment))
    phase = (local - index * segment) / segment
    if index < 2:
        crossfade_clouds(image, (states[index][0], 100_000), (states[index + 1][0], 100_000), phase)
    else:
        paste_cloud(image, states[index][0], 100_000)
    triangle_outline(ImageDraw.Draw(image), VERTICES, (66, 80, 124), 3)
    draw = ImageDraw.Draw(image)
    name, label, description, color = states[index]
    draw.text((110, 235), label, font=FONTS["big"], fill=color)
    draw.text((110, 375), description, font=FONTS["h2"], fill=INK)
    draw.text((110, 485), "停留比例 c", font=FONTS["body"], fill=MUTED)
    draw.text((110, 545), "每一步：P → cP + (1-c)V", font=FONTS["body"], fill=MUTED)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background()
    draw_header(image, "亲手玩一局")
    draw = ImageDraw.Draw(image)
    sierpinski(draw, VERTICES, 5, B, 3)
    draw.text((110, 220), "随机规则里", font=FONTS["title"], fill=INK)
    draw.text((110, 320), "藏着几何", font=FONTS["title"], fill=C)
    draw.text((110, 485), "数学小白导览", font=FONTS["h2"], fill=B)
    draw.text((110, 560), "gezip.github.io/openai-math-study/", font=FONTS["body"], fill=MUTED)
    draw.text((110, 625), "互动实验：混沌游戏", font=FONTS["body"], fill=MUTED)
    return image


SCENES = (
    scene_hook,
    scene_rule,
    scene_chaos,
    scene_reveal,
    scene_self_similarity,
    scene_parameters,
    scene_outro,
)


def scene_index(time_seconds: float) -> int:
    for i, end in enumerate(SCENE_ENDS):
        if time_seconds < end:
            return i
    return len(SCENES) - 1


def render_frame(time_seconds: float) -> Image.Image:
    time_seconds = clamp(time_seconds, 0.0, DURATION - 1.0 / FPS)
    index = scene_index(time_seconds)
    start, end = SCENE_STARTS[index], SCENE_ENDS[index]
    image = SCENES[index](time_seconds - start, end - start)

    transition = 0.45
    if index < len(SCENES) - 1 and time_seconds > end - transition:
        amount = (time_seconds - (end - transition)) / transition
        next_image = SCENES[index + 1](0.0, SCENE_ENDS[index + 1] - SCENE_STARTS[index + 1])
        image = Image.blend(image, next_image, ease(amount))

    if time_seconds < 0.45:
        image = Image.blend(Image.new("RGBA", (W, H), BG + (255,)), image, ease(time_seconds / 0.45))
    if time_seconds > DURATION - 0.45:
        image = Image.blend(image, Image.new("RGBA", (W, H), BG + (255,)), ease((time_seconds - (DURATION - 0.45)) / 0.45))

    draw_subtitle(image, SUBTITLES[index], time_seconds / DURATION)
    return image.convert("RGB")


def srt_time(seconds: float) -> str:
    milliseconds = int(round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def write_srt(path: Path) -> None:
    blocks = []
    for i, (start, end, text) in enumerate(zip(SCENE_STARTS, SCENE_ENDS, SUBTITLES), 1):
        blocks.append(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n")
    path.write_text("\n".join(blocks), encoding="utf-8")


def self_test() -> None:
    assert len(SCENES) == len(SCENE_STARTS) == len(SCENE_ENDS) == len(SUBTITLES) == 7
    assert SCENE_STARTS[0] == 0.0 and SCENE_ENDS[-1] == DURATION
    assert all(SCENE_ENDS[i] == SCENE_STARTS[i + 1] for i in range(6))
    for name, ratio in (("half", 0.5), ("third", 1.0 / 3.0), ("overlap", 0.55)):
        points = full_cloud(name)
        assert points.shape == (100_000, 3)
        assert np.all((points[:, :2] >= 0.0) & (points[:, :2] <= 1.0))
        assert set(np.unique(points[:, 2])).issubset({0, 1, 2})
    for time_seconds in (0.0, 3.0, 12.0, 25.0, 40.0, 55.0, 67.0, 74.0):
        frame = render_frame(time_seconds)
        assert frame.size == (W, H) and frame.mode == "RGB"
    DIST.mkdir(parents=True, exist_ok=True)
    write_srt(DIST / "chaos-game.srt")
    print("self-test passed: 7 scenes, 3 deterministic clouds, 8 sample frames")


def render_video() -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    write_srt(DIST / "chaos-game.srt")
    output = DIST / "silent.mp4"
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    started = time.time()
    try:
        for frame_index in range(int(DURATION * FPS)):
            frame = render_frame(frame_index / FPS)
            process.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
            if frame_index % 150 == 0:
                elapsed = time.time() - started
                print(f"frame {frame_index:4d}/{int(DURATION * FPS)}  {elapsed:6.1f}s", flush=True)
    finally:
        process.stdin.close()
    code = process.wait()
    if code != 0:
        raise SystemExit(code)
    render_frame(40.0).save(DIST / "cover.png")
    print(f"rendered {output} in {time.time() - started:.1f}s")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--frame", type=float)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if args.frame is not None:
        output = args.output or DIST / f"frame-{args.frame:05.1f}.png"
        output.parent.mkdir(parents=True, exist_ok=True)
        render_frame(args.frame).save(output)
        print(output)
        return 0
    render_video()
    return 0


if __name__ == "__main__":
    sys.exit(main())
