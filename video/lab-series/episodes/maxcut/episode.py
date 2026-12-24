#!/usr/bin/env python3
"""Deterministic pre-production renderer for the max-cut episode."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 82.0
SEED = 20261223
BG = (9, 14, 34)
PANEL = (15, 23, 50)
INK = (244, 247, 255)
MUTED = (154, 169, 202)
GRID = (30, 42, 76)
BLUE = (74, 188, 255)
ORANGE = (255, 157, 76)
GREEN = (94, 224, 174)
RED = (255, 100, 126)
GOLD = (255, 214, 102)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")

FONTS = {
    "title": ImageFont.truetype(str(FONT_BOLD), 72),
    "h2": ImageFont.truetype(str(FONT_BOLD), 46),
    "body": ImageFont.truetype(str(FONT_REGULAR), 34),
    "small": ImageFont.truetype(str(FONT_REGULAR), 27),
    "tiny": ImageFont.truetype(str(FONT_REGULAR), 22),
    "number": ImageFont.truetype(str(FONT_BOLD), 96),
    "subtitle": ImageFont.truetype(str(FONT_REGULAR), 40),
}

SCENE_SPECS = (
    (0.0, 8.0, "最多能切断几条边？"),
    (8.0, 18.0, "跨组边数 = 割的大小"),
    (18.0, 29.0, "随机：E[割] = m/2"),
    (29.0, 41.0, "局部改进：只保证不再变好"),
    (41.0, 53.0, "五边形：OPT = 4"),
    (53.0, 68.0, "GW ≥ 0.87856 × SDP ≥ 0.87856 × OPT"),
    (68.0, 82.0, "实验演示，不代替证明"),
)

VERTICES = tuple(
    (1285 + 255 * math.cos(-math.pi / 2 + 2 * math.pi * i / 5),
     430 + 255 * math.sin(-math.pi / 2 + 2 * math.pi * i / 5))
    for i in range(5)
)
EDGES = tuple((i, (i + 1) % 5) for i in range(5))
RNG = random.Random(SEED)
RANDOM_SIDES = tuple(tuple(RNG.randrange(2) for _ in range(5)) for _ in range(24))
VECTORS = tuple(
    (math.cos(-math.pi / 2 + 4 * math.pi * i / 5),
     math.sin(-math.pi / 2 + 4 * math.pi * i / 5))
    for i in range(5)
)
NARRATIONS = json.loads(Path(__file__).with_name("voice").joinpath("lines.json").read_text(encoding="utf-8"))


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3 - 2 * value)


def background() -> Image.Image:
    image = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID, width=1)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID, width=1)
    draw.rectangle((55, 90, 820, 820), fill=PANEL + (255,), outline=GRID, width=2)
    return image


def header(image: Image.Image, section: str) -> None:
    draw = ImageDraw.Draw(image)
    draw.text((65, 30), "数学小白导览", font=FONTS["small"], fill=MUTED)
    draw.text((W - 65, 30), section, font=FONTS["small"], fill=MUTED, anchor="ra")


def wrapped(draw: ImageDraw.ImageDraw, xy, text: str, font, fill, max_width: int, gap: int = 12):
    x, y = xy
    lines, current = [], ""
    for char in text:
        if draw.textlength(current + char, font=font) > max_width and current:
            lines.append(current)
            current = char
        else:
            current += char
    if current:
        lines.append(current)
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += font.size + gap
    return y


def subtitle(image: Image.Image, text: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(5, 9, 24, 255))
    draw.line((65, 930, W - 65, 930), fill=GRID, width=3)
    draw.line((65, 930, 65 + (W - 130) * clamp(progress), 930), fill=BLUE, width=5)
    wrapped(draw, (110, 958), text, FONTS["subtitle"], INK, W - 220, 8)


def cut_value(sides) -> int:
    return sum(sides[a] != sides[b] for a, b in EDGES)


def draw_graph(image: Image.Image, sides, highlight_edge=None, glow: float = 1.0) -> None:
    draw = ImageDraw.Draw(image)
    for index, (a, b) in enumerate(EDGES):
        cut = sides[a] != sides[b]
        width = 10 if cut else 3
        color = GREEN if cut else (72, 88, 124)
        if index == highlight_edge:
            color = GOLD
            width = 14
        draw.line((VERTICES[a], VERTICES[b]), fill=color, width=width)
        if cut and glow > 0:
            mx, my = (VERTICES[a][0] + VERTICES[b][0]) / 2, (VERTICES[a][1] + VERTICES[b][1]) / 2
            radius = 8 + 5 * glow
            draw.ellipse((mx - radius, my - radius, mx + radius, my + radius), outline=GOLD, width=2)
    for i, (x, y) in enumerate(VERTICES):
        color = BLUE if sides[i] == 0 else ORANGE
        draw.ellipse((x - 27, y - 27, x + 27, y + 27), fill=color, outline=INK, width=3)
        draw.text((x, y), "AB"[sides[i]], font=FONTS["small"], fill=BG, anchor="mm")
        draw.text((x, y - 45), f"v{i}", font=FONTS["tiny"], fill=MUTED, anchor="ms")


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background()
    header(image, "最大割游戏")
    draw = ImageDraw.Draw(image)
    wrapped(draw, (90, 150), "一张图，最多能切断几条边？", FONTS["title"], INK, 660)
    draw.text((92, 470), "两种颜色", font=FONTS["h2"], fill=BLUE)
    draw.text((92, 535), "只数跨组的边", font=FONTS["h2"], fill=ORANGE)
    count = min(5, int(ease(local / 4.5) * 5) + 1)
    sides = (0, 1, 1, 0, 1)
    draw_graph(image, sides, highlight_edge=(count - 1) % 5, glow=1.0)
    draw.text((1120, 770), f"切断 {count} / 5", font=FONTS["h2"], fill=GREEN, anchor="mm")
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = background()
    header(image, "定义")
    draw = ImageDraw.Draw(image)
    draw.text((90, 140), "最大割", font=FONTS["title"], fill=INK)
    draw.text((92, 255), "OPT = max |δ(S)|", font=FONTS["h2"], fill=GREEN)
    wrapped(draw, (92, 350), "δ(S)：一端在 S，另一端在补集的边。", FONTS["body"], MUTED, 650)
    wrapped(draw, (92, 510), "精确求解 NP 难；近似算法承诺不会离最优太远。", FONTS["body"], MUTED, 650)
    phase = int(local / 2.5) % 2
    sides = (0, 1, 1, 1, 1) if phase == 0 else (1, 0, 0, 0, 0)
    draw_graph(image, sides, highlight_edge=0)
    draw.text((1285, 770), "这条边被切断", font=FONTS["body"], fill=GOLD, anchor="mm")
    return image


def scene_random(local: float, duration: float) -> Image.Image:
    image = background()
    header(image, "随机分组")
    draw = ImageDraw.Draw(image)
    draw.text((90, 140), "随机，也有保证", font=FONTS["title"], fill=INK)
    draw.text((92, 275), "P(边被切断) = 1/2", font=FONTS["h2"], fill=BLUE)
    draw.text((92, 355), "E[割] = m / 2", font=FONTS["number"], fill=GREEN)
    wrapped(draw, (92, 525), "五边形只有 5 条边，所以随机平均约 2.5 条。", FONTS["body"], MUTED, 650)
    index = min(len(RANDOM_SIDES) - 1, int(local / 3.0))
    sides = RANDOM_SIDES[index]
    draw_graph(image, sides)
    draw.text((1285, 770), f"这一次：{cut_value(sides)} 条", font=FONTS["h2"], fill=INK, anchor="mm")
    return image


def scene_local(local: float, duration: float) -> Image.Image:
    image = background()
    header(image, "局部改进")
    draw = ImageDraw.Draw(image)
    draw.text((90, 140), "一步步变好", font=FONTS["title"], fill=INK)
    wrapped(draw, (92, 275), "换色后若切断更多边，就接受这次换色。", FONTS["body"], MUTED, 650)
    flip = ease((local - 3.0) / 1.5) if local >= 3.0 else 0.0
    sides = [0, 1, 1, 0, 0]
    if flip > 0.5:
        sides[4] = 1
    draw_graph(image, sides)
    value = 2 if flip <= 0.5 else 4
    draw.text((92, 500), f"割 = {value}", font=FONTS["number"], fill=GREEN)
    wrapped(draw, (92, 640), "停在这里：没有单点换色能继续改进。", FONTS["small"], MUTED, 650)
    if 2.5 < local < 5.0:
        x, y = VERTICES[4]
        draw.ellipse((x - 44, y - 44, x + 44, y + 44), outline=GOLD, width=5)
    return image


def scene_exact(local: float, duration: float) -> Image.Image:
    image = background()
    header(image, "精确最优")
    draw = ImageDraw.Draw(image)
    draw.text((90, 140), "小图，可以数完", font=FONTS["title"], fill=INK)
    wrapped(draw, (92, 265), "32 种染色两两互补，等价于 16 种割；再固定 v₀ 的颜色，只看 16 个代表。", FONTS["body"], MUTED, 660)
    representatives = []
    for mask in range(16):
        representatives.append(tuple((mask >> i) & 1 for i in range(1, 5)))
    representatives.sort(key=lambda s: cut_value((0,) + s))
    active = min(15, int(local / 3.0))
    for i, sides in enumerate(representatives):
        col, row = i % 4, i // 4
        x, y = 95 + col * 175, 470 + row * 72
        color = GREEN if cut_value((0,) + sides) == 4 else PANEL
        draw.rounded_rectangle((x, y, x + 150, y + 54), radius=8, fill=color, outline=GRID, width=2)
        draw.text((x + 75, y + 27), f"{''.join(map(str, (0,) + sides))}  {cut_value((0,) + sides)}", font=FONTS["tiny"], fill=INK if color == GREEN else MUTED, anchor="mm")
        if i == active:
            draw.rounded_rectangle((x - 4, y - 4, x + 154, y + 58), radius=10, outline=GOLD, width=3)
    draw_graph(image, (0, 1, 1, 0, 1))
    draw.text((1285, 770), "OPT = 4", font=FONTS["number"], fill=GREEN, anchor="mm")
    return image


def scene_gw(local: float, duration: float) -> Image.Image:
    image = background()
    header(image, "Goemans–Williamson")
    draw = ImageDraw.Draw(image)
    draw.text((90, 135), "从颜色到向量", font=FONTS["title"], fill=INK)
    draw.text((92, 255), "SDP = 4.5225", font=FONTS["h2"], fill=GOLD)
    draw.text((92, 330), "GW 期望 = 4", font=FONTS["h2"], fill=GREEN)
    wrapped(draw, (92, 445), "把点放到单位圆上，再用随机过原点的直线分组。", FONTS["body"], MUTED, 650)
    draw.text((92, 610), "4 / 4.5225 ≈ 0.8845", font=FONTS["body"], fill=MUTED)
    center = VERTICES[0][0], 435
    radius = 255
    draw.ellipse((center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius), outline=GRID, width=3)
    angle = -math.pi / 2 + local / duration * math.pi * 2
    dx, dy = math.cos(angle), math.sin(angle)
    draw.line((center[0] - dx * 330, center[1] - dy * 330, center[0] + dx * 330, center[1] + dy * 330), fill=GOLD, width=5)
    sides = tuple(int(vx * dx + vy * dy >= 0) for vx, vy in VECTORS)
    for i, (vx, vy) in enumerate(VECTORS):
        px, py = center[0] + radius * vx, center[1] + radius * vy
        draw.line((center, (px, py)), fill=(BLUE if sides[i] == 0 else ORANGE), width=7)
        draw.ellipse((px - 24, py - 24, px + 24, py + 24), fill=BLUE if sides[i] == 0 else ORANGE, outline=INK, width=3)
    draw.text((1285, 770), f"这一刀：{cut_value(sides)} 条", font=FONTS["h2"], fill=INK, anchor="mm")
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background()
    header(image, "近似算法")
    draw = ImageDraw.Draw(image)
    draw.text((90, 135), "0.878 从哪里来？", font=FONTS["title"], fill=INK)
    box = (105, 275, 760, 760)
    x0, y0, x1, y1 = box
    draw.line((x0, y1, x1, y1), fill=MUTED, width=2)
    draw.line((x0, y0, x0, y1), fill=MUTED, width=2)
    points = []
    for i in range(181):
        theta = 0.01 + (math.pi - 0.02) * i / 180
        ratio = 2 * theta / (math.pi * (1 - math.cos(theta)))
        px = x0 + (x1 - x0) * theta / math.pi
        py = y1 - (y1 - y0) * (ratio - 0.84) / 0.91
        points.append((px, py))
    shown = max(2, int(len(points) * ease(local / 5.0)))
    draw.line(points[:shown], fill=BLUE, width=5)
    theta_star = 2.3311
    ratio_star = 2 * theta_star / (math.pi * (1 - math.cos(theta_star)))
    sx = x0 + (x1 - x0) * theta_star / math.pi
    sy = y1 - (y1 - y0) * (ratio_star - 0.84) / 0.91
    if local > 3:
        draw.ellipse((sx - 12, sy - 12, sx + 12, sy + 12), fill=RED)
        draw.text((sx - 15, sy - 45), "≈ 0.87856", font=FONTS["small"], fill=RED, anchor="ms")
    wrapped(draw, (880, 260), "每条边的概率与 SDP 份额之比，最低点约为 0.87856。", FONTS["body"], MUTED, 850)
    wrapped(draw, (880, 430), "这是一条定理保证，不是这张小图碰巧算出的好成绩。", FONTS["body"], MUTED, 850)
    draw.text((880, 650), "打开互动实验：最大割游戏", font=FONTS["h2"], fill=GREEN)
    return image


SCENE_RENDERERS = (scene_hook, scene_definition, scene_random, scene_local, scene_exact, scene_gw, scene_outro)


def render_frame(time_seconds: float) -> Image.Image:
    t = clamp(time_seconds, 0.0, DURATION - 1 / 30)
    index = next((i for i, (_, end, _) in enumerate(SCENE_SPECS) if t < end), len(SCENE_SPECS) - 1)
    start, end, text = SCENE_SPECS[index]
    image = SCENE_RENDERERS[index](t - start, end - start)
    if index < len(SCENE_RENDERERS) - 1 and t > end - 0.4:
        amount = ease((t - (end - 0.4)) / 0.4)
        next_start, next_end, _ = SCENE_SPECS[index + 1]
        following = SCENE_RENDERERS[index + 1](0.0, next_end - next_start)
        image = Image.blend(image, following, amount)
    subtitle(image, text, t / DURATION)
    return image.convert("RGB")


EPISODE = {
    "id": "maxcut",
    "title": "一张图，最多能切断几条边？",
    "duration": DURATION,
    "scenes": [
        {"start": start, "end": end, "subtitle": text,
         "narration": NARRATIONS[i]}
        for i, (start, end, text) in enumerate(SCENE_SPECS)
    ],
    "render": render_frame,
}
