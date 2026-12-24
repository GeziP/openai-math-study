#!/usr/bin/env python3
"""Preproduction renderer for the shortest-common-superstring episode."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H, FPS, DURATION, SEED = 1920, 1080, 30, 80.0, 128
BG = (8, 14, 33)
PANEL = (16, 25, 52)
INK = (243, 246, 255)
MUTED = (151, 164, 197)
GRID = (30, 42, 75)
CYAN = (72, 220, 220)
GOLD = (255, 209, 102)
CORAL = (255, 112, 128)
GREEN = (126, 224, 151)
VIOLET = (177, 145, 255)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")


def font(size, bold=False):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), size)


F = {name: font(size, bold) for name, size, bold in (
    ("title", 68, True), ("h2", 43, True), ("body", 31, False),
    ("small", 24, False), ("sub", 40, False), ("num", 80, True),
)}


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def background(section):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 80):
        d.line((x, 0, x, 930), fill=GRID)
    for y in range(0, 930, 80):
        d.line((0, y, W, y), fill=GRID)
    d.rectangle((0, 930, W, H), fill=(5, 8, 24))
    d.text((70, 30), "数学小白导览", font=F["small"], fill=MUTED)
    d.text((W - 70, 30), section, font=F["small"], fill=MUTED, anchor="ra")
    return im


def text(d, xy, s, size="body", fill=INK, anchor=None):
    d.text(xy, s, font=F[size], fill=fill, anchor=anchor)


def subtitle(im, s, progress):
    d = ImageDraw.Draw(im)
    d.line((70, 930, W - 70, 930), fill=(48, 60, 100), width=2)
    d.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=CYAN, width=4)
    lines, current = [], ""
    for ch in s:
        if d.textlength(current + ch, font=F["sub"]) > W - 180 and current:
            lines.append(current)
            current = ch
        else:
            current += ch
    if current:
        lines.append(current)
    y = 960 + (110 - min(2, len(lines)) * 50) // 2
    for line in lines[:2]:
        text(d, (W // 2, y), line, "sub", INK, "ma")
        y += 50


def overlap(a, b):
    for length in range(min(len(a), len(b)), 0, -1):
        if a[-length:] == b[:length]:
            return length
    return 0


def word(im, x, y, s, cell=68, color=CYAN, highlight=(), alpha_color=None):
    d = ImageDraw.Draw(im)
    for i, ch in enumerate(s):
        fill = GOLD if i in highlight else (alpha_color or color)
        d.rectangle((x + i * cell, y, x + (i + 1) * cell - 2, y + cell), fill=fill)
        text(d, (x + i * cell + cell / 2 - 1, y + cell / 2), ch, "h2", BG, "mm")


def arrow(d, p0, p1, color, width=4):
    d.line((p0, p1), fill=color, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a = 16
    left = (p1[0] - a * math.cos(ang - .45), p1[1] - a * math.sin(ang - .45))
    right = (p1[0] - a * math.cos(ang + .45), p1[1] - a * math.sin(ang + .45))
    d.polygon((p1, left, right), fill=color)


def scene_hook(local, duration):
    im = background("最短公共超串")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 120), "三个碎词，怎样拼得最短？", "title", INK, "ma")
    word(im, 180, 280, "cat", 70, CYAN)
    word(im, 430, 280, "ate", 70, VIOLET)
    word(im, 680, 280, "tea", 70, GREEN)
    text(d, (W // 2, 430), "首尾相接：9 个字母", "h2", MUTED, "ma")
    phase = ease((local - 2.0) / 2.5)
    y = 560 + int((1 - phase) * 70)
    word(im, 610, y, "catea", 96, GOLD)
    text(d, (W // 2, 740), "压住重叠：只要 5 个", "num", GOLD, "ma")
    text(d, (W // 2, 850), "最短 ≠ 随便找一种拼法", "h2", CORAL, "ma")
    return im


def scene_overlap(local, duration):
    im = background("重叠的定义")
    d = ImageDraw.Draw(im)
    text(d, (100, 120), "u 的最长后缀 = v 的最长前缀", "h2")
    word(im, 180, 300, "cat", 100, CYAN)
    shift = int(80 * ease((local - 2.0) / 2.0))
    if shift:
        d.rectangle((160, 285, 500, 415), outline=GOLD, width=5)
        arrow(d, (520, 350), (620 + shift, 510), GOLD, 6)
        word(im, 620 + shift, 510, "ate", 90, VIOLET, (0, 1))
        word(im, 620 + shift, 720, "tea", 90, GREEN, (0, 1))
    d.rounded_rectangle((1040, 300, 1760, 760), radius=12, fill=PANEL, outline=GOLD, width=3)
    text(d, (1400, 350), "ov(cat, ate) = 2", "title", GOLD, "ma")
    text(d, (1400, 470), "ov(ate, tea) = 2", "title", GREEN, "ma")
    text(d, (1400, 610), "总长度", "h2", MUTED, "ma")
    text(d, (1400, 680), "3+3+3−2−2 = 5", "num", INK, "ma")
    return im


def scene_dp(local, duration):
    im = background("精确解：状态压缩 DP")
    d = ImageDraw.Draw(im)
    text(d, (100, 110), "把排列变成可复用的状态", "h2")
    nodes = [(360, 360, "cat", CYAN), (960, 280, "ate", VIOLET), (1320, 580, "tea", GREEN)]
    pairs = [(0, 1, 2), (1, 2, 2), (0, 2, 0), (2, 1, 1), (1, 0, 0), (2, 0, 0)]
    for a, b, weight in pairs:
        x0, y0, _, color = nodes[a]
        x1, y1, _, _ = nodes[b]
        d.line((x0 + 55, y0, x1 - 55, y1), fill=color if weight else GRID, width=5 if weight else 2)
        if weight:
            text(d, ((x0 + x1) / 2, (y0 + y1) / 2 - 18), str(weight), "body", color, "mm")
    for x, y, label, color in nodes:
        d.ellipse((x - 65, y - 65, x + 65, y + 65), fill=color)
        text(d, (x, y), label, "h2", BG, "mm")
    states = [("001", "cat"), ("011", "ate"), ("111", "tea")]
    active = min(2, int(local / 3.0))
    for i, (mask, last) in enumerate(states):
        x = 250 + i * 480
        fill = GOLD if i == active else PANEL
        d.rounded_rectangle((x, 760, x + 360, 880), radius=10, fill=fill, outline=GOLD, width=3)
        text(d, (x + 180, 790), f"mask={mask}", "body", BG if i == active else INK, "ma")
        text(d, (x + 180, 840), f"last={last}", "body", BG if i == active else MUTED, "ma")
    text(d, (W // 2, 680), "DP[已用集合, 末尾词] = 最大重叠总和", "title", GOLD, "ma")
    return im


def scene_greedy(local, duration):
    im = background("贪心：先拿眼前最大的")
    d = ImageDraw.Draw(im)
    text(d, (100, 120), "每次合并当前重叠最长的一对", "h2")
    step = 1 if local < 5 else 2
    if step == 1:
        word(im, 170, 310, "cat", 90, CYAN)
        word(im, 680, 310, "ate", 90, VIOLET, (0, 1))
        arrow(d, (480, 355), (640, 355), GOLD, 6)
        text(d, (W // 2, 500), "重叠 2：cat + ate → cate", "title", GOLD, "ma")
        word(im, 710, 600, "tea", 90, GREEN, (0, 1))
        text(d, (W // 2, 770), "下一步：cate + tea → catea", "h2", MUTED, "ma")
    else:
        word(im, 570, 410, "catea", 110, GOLD)
        text(d, (W // 2, 620), "长度 5：这一次，贪心 = 最优", "num", GREEN, "ma")
        text(d, (W // 2, 780), "一个成功例子，不是通用保证", "h2", CORAL, "ma")
    return im


def rep(s, k):
    return s * k


def scene_adversarial(local, duration):
    im = background("对抗例子：第一步就可能走错")
    d = ImageDraw.Draw(im)
    k = 3
    words = ["c" + rep("ab", k), rep("ba", k), rep("ab", k) + "c"]
    colors = [CYAN, VIOLET, GREEN]
    for i, s in enumerate(words):
        word(im, 160, 210 + i * 105, s, 48, colors[i])
    text(d, (W // 2, 570), "贪心先合并 X 与 Z：最长重叠 6", "h2", CORAL, "ma")
    word(im, 440, 650, words[0] + "c", 55, CORAL)
    word(im, 1030, 650, words[1], 55, VIOLET)
    text(d, (W // 2, 760), "结果长度 14；最优只需要 10", "title", GOLD, "ma")
    text(d, (W // 2, 850), "贪心 4k+2；最优 2k+4", "h2", MUTED, "ma")
    return im


def scene_ratio(local, duration):
    im = background("比值趋向 2")
    d = ImageDraw.Draw(im)
    text(d, (100, 110), "对抗族：长度差随 k 拉开", "h2")
    box = (150, 230, 1180, 790)
    d.rectangle(box, fill=PANEL, outline=(62, 77, 118), width=2)
    for value in (0, 10, 20, 30):
        y = 760 - value * 16
        d.line((170, y, 1160, y), fill=GRID)
        text(d, (135, y), str(value), "small", MUTED, "rm")
    points_g, points_o = [], []
    for k in range(2, 8):
        x = 260 + (k - 2) * 140
        yg = 760 - (4 * k + 2) * 16
        yo = 760 - (2 * k + 4) * 16
        points_g.append((x, yg))
        points_o.append((x, yo))
        text(d, (x, 810), str(k), "small", MUTED, "ma")
        d.ellipse((x - 7, yg - 7, x + 7, yg + 7), fill=CORAL)
        d.ellipse((x - 7, yo - 7, x + 7, yo + 7), fill=GREEN)
    d.line(points_g, fill=CORAL, width=5)
    d.line(points_o, fill=GREEN, width=5)
    text(d, (1260, 300), "贪心 ÷ 最优", "h2", MUTED)
    for i, k in enumerate(range(2, 8)):
        ratio = (4 * k + 2) / (2 * k + 4)
        text(d, (1260, 380 + i * 55), f"k={k}: {ratio:.3f}", "body", GOLD)
    text(d, (1560, 410), "→ 2", "num", GOLD, "ma")
    text(d, (1260, 790), "下界，不是上界", "h2", CORAL)
    return im


def scene_boundary(local, duration):
    im = background("从字符串到基因组")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 120), "重叠很美，现实还有噪声", "title", INK, "ma")
    genome = "ATTAGACCTGCCGGAATAC"
    word(im, 180, 310, genome, 76, CYAN)
    covered = set(range(2, len(genome) - 2))
    for i in (0, 1, len(genome) - 2, len(genome) - 1):
        x = 180 + i * 76
        d.rectangle((x, 300, x + 74, 390), outline=CORAL, width=6)
    for j, (a, b) in enumerate(((0, 10), (5, 15), (9, len(genome)))):
        y = 470 + j * 90
        word(im, 180 + a * 76, y, genome[a:b], 76, [VIOLET, GREEN, GOLD][j])
    text(d, (W // 2, 760), "两端漏覆盖 · 重复片段 · 错误拼接", "h2", CORAL, "ma")
    text(d, (W // 2, 850), "实验演示不代替证明 · 打开最短公共超串互动实验", "body", MUTED, "ma")
    return im


SCENE_STARTS = (0.0, 10.0, 21.0, 34.0, 47.0, 61.0, 73.0)
SCENE_ENDS = (10.0, 21.0, 34.0, 47.0, 61.0, 73.0, 80.0)
SCENE_FUNCS = (scene_hook, scene_overlap, scene_dp, scene_greedy, scene_adversarial, scene_ratio, scene_boundary)
SCENE_NAMES = ("scene_hook", "scene_overlap", "scene_dp", "scene_greedy", "scene_adversarial", "scene_ratio", "scene_boundary")
SUBTITLES = (
    "cat + ate + tea → catea；9 → 5。",
    "ov(u,v) = 最长“u 的后缀 = v 的前缀”。",
    "DP[已用集合, 末尾词] = 最大重叠总和。",
    "贪心：当前重叠最长的一对先合并。",
    "贪心 4k+2；最优 2k+4。",
    "比值 → 2；下界 ≠ 通用上界。",
    "实验演示不代替证明；打开最短公共超串互动实验。",
)
NARRATIONS = (
    "cat、ate、tea 首尾相接要九字母，重叠后只要 catea，五个。",
    "重叠就是一个词的最长后缀，等于另一个词的最长前缀。",
    "精确算法把排列变成状态：记录用过哪些词、最后停在哪个词。",
    "贪心每次合并重叠最长的一对。这个例子成功，不代表它总对。",
    "对抗例子中，贪心先抓最长重叠，却堵死后续。k=3 时，十四对十。",
    "贪心长度 4k+2，最优 2k+4，比值趋向二。但这只是下界。",
    "不实现或验证二倍近似稿件。打开互动实验。",
)
SCENES = [dict(start=s, end=e, subtitle=u, narration=n) for s, e, u, n in
          zip(SCENE_STARTS, SCENE_ENDS, SUBTITLES, NARRATIONS)]


def render_frame(time_seconds: float) -> Image.Image:
    t = clamp(time_seconds, 0.0, DURATION - 1.0 / FPS)
    index = next((i for i, end in enumerate(SCENE_ENDS) if t < end), len(SCENE_ENDS) - 1)
    start, end = SCENE_STARTS[index], SCENE_ENDS[index]
    im = SCENE_FUNCS[index](t - start, end - start)
    if index < len(SCENE_FUNCS) - 1 and t > end - .35:
        amount = ease((t - (end - .35)) / .35)
        nxt = SCENE_FUNCS[index + 1](0.0, SCENE_ENDS[index + 1] - SCENE_STARTS[index + 1])
        im = Image.blend(im, nxt, amount)
    subtitle(im, SUBTITLES[index], t / DURATION)
    return im


EPISODE = {
    "id": "superstring",
    "title": "最短公共超串",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
}
