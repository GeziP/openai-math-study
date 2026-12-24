#!/usr/bin/env python3
"""Pre-production renderer for the Gaussian moat episode. Rendering is not run here."""
from __future__ import annotations

import math
from collections import deque
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 82.0
FPS = 30
SEED = 20261223
RMAX = 180
BG = (7, 15, 24)
PANEL = (13, 29, 42)
INK = (239, 248, 255)
MUTED = (145, 174, 193)
GRID = (25, 48, 65)
CYAN = (75, 222, 220)
BLUE = (91, 157, 255)
GOLD = (255, 206, 99)
CORAL = (255, 112, 126)
GREEN = (108, 226, 158)

SCENE_TIMES = ((0, 7), (7, 17), (17, 29), (29, 41), (41, 53), (53, 67), (67, 82))
SUBTITLES = (
    "高斯整数 a + bi",
    "N(a+bi) = a² + b²",
    "5 = (2+i)(2−i)，3 仍是素数",
    "每步距离 ≤ D",
    "D = √2 → 2",
    "碰到窗口 ≠ 走到无穷远",
    "实验演示，不代替证明。",
)
NARRATIONS = (
    "整数换成 a 加 b i，复平面上也会出现新的素数星图。",
    "实部、虚部非零时，a 平方加 b 平方是素数，它就是高斯素数；坐标轴还要额外检查。",
    "五等于二加 i 乘二减 i，所以五不再是高斯素数。三却仍然不可分解。素数规则在复平面里变了模样。",
    "现在从原点出发，每一步只能跳到距离不超过 D 的高斯素数。步长很小时，你只能在一小座岛里活动。",
    "把 D 从根号二调到二，岛会急剧变大。颜色表示最少需要几步，细线记录广度优先搜索走过的路径。",
    "继续增大到根号十，岛可能碰到有限窗口的边缘。这时不能宣布它无限延伸，只能把窗口放大，继续计算。",
    "护城河问题问：每个固定步长下，岛是否都有限？小步长有计算证据，一般情形仍开放。实验不代替证明；去换个窗口。",
)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


@lru_cache(maxsize=32)
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / name), size)


F = {
    "title": font(78, True), "h2": font(52, True), "body": font(36),
    "small": font(28), "tiny": font(22), "number": font(96, True), "sub": font(42),
}


def background(section: str) -> Image.Image:
    image = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID, width=1)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID, width=1)
    draw.rectangle((0, 0, W, 930), fill=BG + (255,))
    text(draw, (70, 34), "数学小白导览 · 数论 I", "small", MUTED)
    text(draw, (W - 70, 34), section, "small", MUTED, "ra")
    return image


def text(draw: ImageDraw.ImageDraw, xy, value: str, size: str = "body", color=INK, anchor=None) -> None:
    draw.text(xy, value, font=F[size], fill=color, anchor=anchor)


def subtitle(image: Image.Image, value: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(4, 9, 15, 255))
    draw.line((70, 930, W - 70, 930), fill=(37, 66, 84), width=2)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=CYAN, width=4)
    text(draw, (W // 2, 1003), value, "sub", INK, "mm")


@lru_cache(maxsize=1)
def ordinary_primes() -> tuple[bool, ...]:
    limit = 2 * RMAX * RMAX + 10
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit) + 1):
        if sieve[p]:
            start = p * p
            sieve[start:limit + 1:p] = b"\x00" * (((limit - start) // p) + 1)
    return tuple(bool(value) for value in sieve)


def is_gaussian_prime(a: int, b: int) -> bool:
    a, b = abs(a), abs(b)
    if a == 0 and b == 0:
        return False
    sieve = ordinary_primes()
    if a == 0 or b == 0:
        value = a + b
        return value % 4 == 3 and sieve[value]
    return sieve[a * a + b * b]


@lru_cache(maxsize=4)
def gaussian_points(radius: int) -> tuple[tuple[int, int], ...]:
    return tuple(
        (a, b)
        for a in range(-radius, radius + 1)
        for b in range(-radius, radius + 1)
        if is_gaussian_prime(a, b)
    )


def hop_offsets(k: int) -> tuple[tuple[int, int], ...]:
    bound = math.isqrt(k)
    return tuple(
        (dx, dy)
        for dx in range(-bound, bound + 1)
        for dy in range(-bound, bound + 1)
        if (dx or dy) and dx * dx + dy * dy <= k
    )


@lru_cache(maxsize=4)
def explore(radius: int, k: int) -> dict:
    primes = set(gaussian_points(radius))
    hop = {(0, 0): 0}
    parent = {(0, 0): None}
    queue = deque([(0, 0)])
    offsets = hop_offsets(k)
    while queue:
        a, b = queue.popleft()
        for dx, dy in offsets:
            node = (a + dx, b + dy)
            if node in primes and node not in hop:
                hop[node] = hop[(a, b)] + 1
                parent[node] = (a, b)
                queue.append(node)
    members = tuple(node for node in hop if node != (0, 0))
    max_abs = max((max(abs(a), abs(b)) for a, b in hop), default=0)
    enclosed = max_abs + math.isqrt(k) <= radius
    return {"hop": hop, "parent": parent, "members": members, "enclosed": enclosed, "radius": radius, "k": k}


def plane(draw: ImageDraw.ImageDraw, box, radius: int, reveal: float = 1.0) -> tuple[float, float, float]:
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    scale = min(w, h) / (2 * radius + 2)
    draw.rectangle(box, outline=GRID, width=2)
    for a in range(-radius, radius + 1, max(1, radius // 6)):
        xx = cx + a * scale
        draw.line((xx, y, xx, y + h), fill=GRID, width=1)
    for b in range(-radius, radius + 1, max(1, radius // 6)):
        yy = cy + b * scale
        draw.line((x, yy, x + w, yy), fill=GRID, width=1)
    draw.line((x, cy, x + w, cy), fill=(65, 90, 108), width=2)
    draw.line((cx, y, cx, y + h), fill=(65, 90, 108), width=2)
    points = gaussian_points(radius)
    shown = int(len(points) * clamp(reveal))
    for a, b in points[:shown]:
        px, py = cx + a * scale, cy - b * scale
        draw.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(78, 104, 122))
    return cx, cy, scale


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("复平面")
    draw = ImageDraw.Draw(image)
    text(draw, (100, 130), "整数世界，多了一个方向", "title", CYAN)
    text(draw, (100, 265), "a + bi：实部与虚部都是整数", "h2", MUTED)
    cx, cy, scale = plane(draw, (110, 360, 1050, 500), 12, ease(local / 4.0))
    for a, b in ((-4, 3), (2, 2), (5, -1), (-6, -2)):
        px, py = cx + a * scale, cy - b * scale
        color = GOLD if (a, b) == (2, 2) else CYAN
        draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=color)
        text(draw, (px + 15, py - 15), f"{a}{'+' if b >= 0 else '−'}{abs(b)}i", "small", color)
    text(draw, (1280, 475), "Z[i]", "number", CYAN)
    text(draw, (1280, 610), "复平面上的整点", "body", MUTED)
    return image


def scene_norm(local: float, duration: float) -> Image.Image:
    image = background("范数")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "用范数识别高斯素数", "h2")
    text(draw, (120, 255), "N(a+bi) = a² + b²", "number", GOLD)
    cx, cy, scale = plane(draw, (110, 370, 900, 470), 10, 1.0)
    for a, b in ((2, 2), (1, 1), (3, 0), (2, 0), (0, 3), (4, 1)):
        px, py = cx + a * scale, cy - b * scale
        prime = is_gaussian_prime(a, b)
        color = CYAN if prime else CORAL
        radius = 10 if prime else 8
        draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=color)
        text(draw, (px + 16, py - 16), f"{a}+{b}i · N={a*a+b*b}", "small", color)
    text(draw, (1100, 400), "a,b ≠ 0", "h2", CYAN)
    text(draw, (1100, 475), "a²+b² 是素数即可", "body", INK)
    text(draw, (1100, 590), "坐标轴", "h2", GOLD)
    text(draw, (1100, 665), "还要检查 ≡ 3 (mod 4)", "body", INK)
    return image


def scene_factor(local: float, duration: float) -> Image.Image:
    image = background("分解")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "同样是 5，命运却不同", "h2")
    cx, cy, scale = plane(draw, (110, 270, 980, 540), 8, 1.0)
    p1, p2, p3 = (2, 1), (2, -1), (3, 0)
    for (a, b), color, label in ((p1, CYAN, "2+i"), (p2, CYAN, "2−i"), (p3, GOLD, "3")):
        px, py = cx + a * scale, cy - b * scale
        draw.ellipse((px - 14, py - 14, px + 14, py + 14), fill=color)
        text(draw, (px + 20, py - 20), label, "h2", color)
    text(draw, (1190, 350), "5 = (2+i)(2−i)", "title", CYAN)
    text(draw, (1190, 465), "所以 5 不是高斯素数", "body", MUTED)
    text(draw, (1190, 600), "3 仍是高斯素数", "title", GOLD)
    text(draw, (1190, 715), "坐标轴素数要 ≡ 3 (mod 4)", "body", MUTED)
    return image


def draw_island(draw: ImageDraw.ImageDraw, box, radius: int, k: int, reveal: float = 1.0, boundary: bool = False) -> None:
    data = explore(radius, k)
    x, y, right, bottom = box
    w, h = right - x, bottom - y
    cx, cy = x + w / 2, y + h / 2
    scale = min(w, h) / (2 * radius + 2)
    draw.rectangle(box, outline=GRID, width=2)
    for a, b in gaussian_points(radius):
        px, py = cx + a * scale, cy - b * scale
        draw.ellipse((px - 1.5, py - 1.5, px + 1.5, py + 1.5), fill=(54, 75, 91))
    hop = data["hop"]
    parent = data["parent"]
    ordered = sorted(hop, key=lambda node: (hop[node], node))
    shown = max(1, int(len(ordered) * clamp(reveal)))
    for node in ordered[1:shown]:
        previous = parent[node]
        if previous is None:
            continue
        ax, ay = cx + previous[0] * scale, cy - previous[1] * scale
        bx, by = cx + node[0] * scale, cy - node[1] * scale
        draw.line((ax, ay, bx, by), fill=(46, 100, 111), width=1)
    max_hop = max(hop.values())
    for node in ordered[:shown]:
        px, py = cx + node[0] * scale, cy - node[1] * scale
        if node == (0, 0):
            color, r = INK, 6
        else:
            phase = hop[node] / max(1, max_hop)
            color = (
                int(90 + 150 * phase),
                int(220 - 90 * phase),
                int(230 - 120 * phase),
            )
            r = 3.5
        draw.ellipse((px - r, py - r, px + r, py + r), fill=color)
    if boundary and not data["enclosed"]:
        draw.rectangle(box, outline=CORAL, width=6)
        text(draw, (x + w - 18, y + 24), "岛碰到窗口", "small", CORAL, "ra")


def scene_rule(local: float, duration: float) -> Image.Image:
    image = background("跳跃规则")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "只踩高斯素数，每步不超过 D", "h2")
    box = (140, 270, 1020, 560)
    data = explore(30, 2)
    cx, cy, scale = plane(draw, box, 30, 1.0)
    d_pixels = math.sqrt(2) * scale * (1 + 2 * ease(local / 3.0))
    draw.ellipse((cx - d_pixels, cy - d_pixels, cx + d_pixels, cy + d_pixels), outline=GOLD, width=5)
    for node in data["members"][:30]:
        px, py = cx + node[0] * scale, cy - node[1] * scale
        draw.line((cx, cy, px, py), fill=(47, 94, 107), width=2)
        draw.ellipse((px - 6, py - 6, px + 6, py + 6), fill=CYAN)
    draw.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=INK)
    text(draw, (1280, 360), "D = √k", "number", GOLD)
    text(draw, (1280, 500), "距离平方 ≤ k", "h2", CYAN)
    text(draw, (1280, 610), "原点只是起点", "body", MUTED)
    text(draw, (1280, 670), "之后每一点都必须是素数", "body", MUTED)
    return image


def scene_small_island(local: float, duration: float) -> Image.Image:
    image = background("小岛")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "步长稍增，岛急剧变大", "h2")
    draw_island(draw, (100, 270, 900, 810), 60, 2, ease(local / 5.0))
    draw_island(draw, (1020, 270, 1820, 810), 100, 4, ease((local - 2.0) / 5.0))
    text(draw, (500, 225), "D = √2 · R = 60", "body", GOLD, "mm")
    text(draw, (1420, 225), "D = 2 · R = 100", "body", GOLD, "mm")
    data = explore(60, 2)
    left = data
    right = explore(100, 4)
    text(draw, (500, 850), f"{len(left['members']):,} 个可达素数", "body", CYAN, "mm")
    text(draw, (1420, 850), f"{len(right['members']):,} 个可达素数", "body", CYAN, "mm")
    return image


def scene_growing_island(local: float, duration: float) -> Image.Image:
    image = background("岛在长大")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "步长稍增，岛急剧变大", "h2")
    draw_island(draw, (100, 270, 900, 810), 100, 4, ease(local / 5.0))
    draw_island(draw, (1020, 270, 1820, 810), 140, 8, ease((local - 2.0) / 5.0))
    text(draw, (500, 225), "D = 2 · R = 100", "body", GOLD, "mm")
    text(draw, (1420, 225), "D = √8 · R = 140", "body", GOLD, "mm")
    left, right = explore(100, 4), explore(140, 8)
    text(draw, (500, 850), f"{len(left['members']):,} 个可达素数", "body", CYAN, "mm")
    text(draw, (1420, 850), f"{len(right['members']):,} 个可达素数", "body", CYAN, "mm")
    return image


def scene_window(local: float, duration: float) -> Image.Image:
    image = background("有限窗口")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "D = √10：窗口开始不够用", "h2")
    data = explore(180, 10)
    draw_island(draw, (120, 260, 1300, 840), 180, 10, ease(local / 5.5), boundary=True)
    text(draw, (1380, 350), f"{len(data['members']):,}", "number", CORAL if not data["enclosed"] else CYAN)
    text(draw, (1380, 470), "个可达素数", "h2", MUTED)
    text(draw, (1380, 585), "R = 180", "body", GOLD)
    text(draw, (1380, 680), "碰到边界", "h2", CORAL)
    text(draw, (1380, 750), "只说明窗口太小", "body", MUTED)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("开放问题")
    draw = ImageDraw.Draw(image)
    text(draw, (105, 145), "每座岛都有限吗？", "title", CYAN)
    text(draw, (105, 270), "Gaussian moat problem", "h2", GOLD)
    draw.rounded_rectangle((130, 405, 1790, 770), radius=16, fill=PANEL, outline=GRID, width=2)
    text(draw, (190, 465), "小步长", "h2", GREEN)
    text(draw, (190, 540), "已有大量计算与验证", "body", INK)
    text(draw, (190, 645), "一般固定 D", "h2", CORAL)
    text(draw, (190, 720), "是否都有限，仍是开放问题", "body", INK)
    text(draw, (130, 845), "相关稿件宣称需要独立审查；本片只展示局部实验。", "small", MUTED)
    return image


SCENE_FUNCTIONS = (scene_hook, scene_norm, scene_factor, scene_rule, scene_small_island, scene_window, scene_outro)


def scene_index(t: float) -> int:
    for i, (_, end) in enumerate(SCENE_TIMES):
        if t < end:
            return i
    return len(SCENE_TIMES) - 1


def render_frame(time_seconds: float) -> Image.Image:
    t = clamp(time_seconds, 0.0, DURATION - 1.0 / FPS)
    index = scene_index(t)
    start, end = SCENE_TIMES[index]
    image = SCENE_FUNCTIONS[index](t - start, end - start)
    transition = 0.4
    if index < len(SCENE_FUNCTIONS) - 1 and t > end - transition:
        amount = ease((t - end + transition) / transition)
        next_start, next_end = SCENE_TIMES[index + 1]
        following = SCENE_FUNCTIONS[index + 1](0.0, next_end - next_start)
        image = Image.blend(image, following, amount)
    subtitle(image, SUBTITLES[index], t / DURATION)
    return image.convert("RGB")


EPISODE = {
    "id": "gaussian",
    "title": "高斯素数护城河",
    "duration": DURATION,
    "seed": SEED,
    "scenes": [
        {"start": start, "end": end, "subtitle": SUBTITLES[i], "narration": NARRATIONS[i]}
        for i, (start, end) in enumerate(SCENE_TIMES)
    ],
    "render": render_frame,
}
