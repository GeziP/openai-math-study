#!/usr/bin/env python3
"""Preproduction renderer for the Weisfeiler-Leman color-refinement episode."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H, FPS, DURATION, SEED = 1920, 1080, 30, 80.0, 133
BG = (9, 13, 35)
PANEL = (16, 24, 54)
INK = (243, 246, 255)
MUTED = (151, 164, 197)
GRID = (30, 42, 78)
CYAN = (72, 220, 220)
GOLD = (255, 209, 102)
CORAL = (255, 112, 128)
GREEN = (126, 224, 151)
VIOLET = (177, 145, 255)
BLUE = (112, 164, 255)
COLORS = (CYAN, GOLD, CORAL, GREEN, VIOLET, BLUE, (240, 150, 220), (160, 210, 170))
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")


def font(size, bold=False):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), size)


F = {name: font(size, bold) for name, size, bold in (
    ("title", 70, True), ("h2", 44, True), ("body", 31, False),
    ("small", 24, False), ("sub", 40, False), ("num", 82, True),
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


def circle_positions(cx, cy, radius, n, phase=-math.pi / 2):
    return [(cx + radius * math.cos(phase + math.tau * i / n),
             cy + radius * math.sin(phase + math.tau * i / n)) for i in range(n)]


def draw_graph(im, pos, edges, colors, pulse=0.0, labels=True):
    d = ImageDraw.Draw(im)
    for a, b in edges:
        d.line((pos[a], pos[b]), fill=(81, 97, 141), width=4)
    for i, (x, y) in enumerate(pos):
        color = COLORS[colors[i] % len(COLORS)]
        r = 23 + int(4 * pulse)
        if pulse:
            d.ellipse((x - r - 9, y - r - 9, x + r + 9, y + r + 9), outline=color, width=3)
        d.ellipse((x - r, y - r, x + r, y + r), fill=color, outline=INK, width=2)
        if labels:
            text(d, (x, y), str(i), "small", BG, "mm")


def tree_positions(cx, cy, leaf_side):
    pos = [(cx - 150 + i * 50, cy + 80) for i in range(7)]
    pos.append((cx - 150 + leaf_side * 50, cy - 55))
    return pos


def hist(im, x, y, values, title, max_count=4):
    d = ImageDraw.Draw(im)
    text(d, (x, y - 48), title, "h2", MUTED)
    for i, value in enumerate(values):
        h = value * 42
        d.rectangle((x + i * 74, y + 168 - h, x + i * 74 + 54, y + 168),
                    fill=COLORS[i % len(COLORS)])
        text(d, (x + i * 74 + 27, y + 145 - h), str(value), "body", INK, "ms")


def scene_hook(local, duration):
    im = background("颜色细化：Weisfeiler–Leman")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 135), "同一张网，换一个画法？", "title", INK, "ma")
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (2, 6), (6, 7)]
    p1 = circle_positions(500, 480, 190, 8)
    p2 = circle_positions(1420, 480, 190, 8, -1.2)
    pulse = 1 if 1.0 < local % 2.0 < 1.7 else 0
    draw_graph(im, p1, edges, [0] * 8, pulse)
    draw_graph(im, p2, edges, [0] * 8, pulse)
    text(d, (500, 745), "图 G", "h2", CYAN, "ma")
    text(d, (1420, 745), "图 H", "h2", VIOLET, "ma")
    text(d, (W // 2, 470), "?", "num", GOLD, "mm")
    text(d, (W // 2, 840), "点数相同、边数相同，还不够", "h2", MUTED, "ma")
    return im


def scene_rule(local, duration):
    im = background("一轮颜色传话")
    d = ImageDraw.Draw(im)
    text(d, (100, 120), "每个点只做一件事：看邻居", "h2")
    pos = circle_positions(490, 500, 170, 6)
    edges = [(i, (i + 1) % 6) for i in range(6)]
    colors = [0, 1, 1, 0, 2, 2]
    draw_graph(im, pos, edges, colors, 0)
    selected = int(local // 2) % 6
    x, y = pos[selected]
    d.ellipse((x - 45, y - 45, x + 45, y + 45), outline=GOLD, width=5)
    text(d, (760, 240), "自己的颜色", "h2", GOLD)
    text(d, (760, 330), "+", "num", MUTED)
    text(d, (760, 420), "邻居颜色的多重集", "h2", CYAN)
    text(d, (760, 510), "排序后比较，不计顺序", "body", MUTED)
    d.rounded_rectangle((720, 600, 1680, 790), radius=12, fill=PANEL, outline=GOLD, width=3)
    text(d, (1200, 640), "signature = (c(v), sort(c(u)…))", "title", GOLD, "ma")
    text(d, (1200, 730), "相同签名 → 相同新颜色", "h2", INK, "ma")
    return im


def scene_trees(local, duration):
    im = background("两棵树：第二轮露馅")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "度数相同，第一轮仍相同", "h2")
    e = [(i, i + 1) for i in range(6)] + [(2, 7)]
    eh = [(i, i + 1) for i in range(6)] + [(3, 7)]
    round_no = 0 if local < 3 else (1 if local < 6 else 2)
    if round_no == 0:
        cg = ch = [0] * 8
    elif round_no == 1:
        cg = [1, 2, 3, 2, 1, 1, 1, 1]
        ch = [1, 2, 2, 3, 2, 1, 1, 1]
    else:
        cg = [2, 3, 4, 3, 2, 2, 1, 5]
        ch = [2, 3, 2, 4, 3, 2, 1, 6]
    draw_graph(im, tree_positions(510, 390, 2), e, cg, 1 if round_no == 2 else 0)
    draw_graph(im, tree_positions(1410, 390, 3), eh, ch, 1 if round_no == 2 else 0)
    text(d, (510, 580), "图 G", "h2", CYAN, "ma")
    text(d, (1410, 580), "图 H", "h2", VIOLET, "ma")
    hg = [1] * 8
    hh = [1] * 8
    if round_no >= 1:
        hg = [4, 4, 1]
        hh = [4, 4, 1]
    if round_no == 2:
        hg = [1, 3, 2, 1, 1, 0]
        hh = [1, 3, 2, 1, 0, 1]
    hist(im, 280, 680, hg, "G 的颜色直方图", 4)
    hist(im, 1180, 680, hh, "H 的颜色直方图", 4)
    same = round_no < 2
    text(d, (W // 2, 610), "相同" if same else "不同！", "num", GREEN if same else CORAL, "ma")
    text(d, (W // 2, 840), f"第 {round_no} 轮", "h2", GOLD, "ma")
    return im


def scene_blind(local, duration):
    im = background("一维 WL 的盲区")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 120), "每个点都有 2 个邻居", "title", GOLD, "ma")
    p1 = circle_positions(510, 450, 190, 6)
    p2 = circle_positions(700, 370, 105, 3) + circle_positions(1560, 370, 105, 3)
    p2 = circle_positions(1240, 380, 95, 3) + circle_positions(1510, 530, 95, 3)
    draw_graph(im, p1, [(i, (i + 1) % 6) for i in range(6)], [0] * 6, 0)
    draw_graph(im, p2, [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)], [0] * 6, 0)
    text(d, (510, 700), "一个六边形", "h2", CYAN, "ma")
    text(d, (1375, 730), "两个三角形", "h2", VIOLET, "ma")
    d.rounded_rectangle((650, 790, 1270, 890), radius=10, fill=PANEL, outline=CORAL, width=3)
    text(d, (960, 840), "直方图相同，结构却不同", "h2", CORAL, "ma")
    text(d, (W // 2, 230), "一维细化：所有点永远同色", "h2", MUTED, "ma")
    return im


def scene_2wl(local, duration):
    im = background("二维 WL：给点对染色")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "一对点，要看所有中转点 w", "h2")
    p1 = circle_positions(460, 410, 170, 5)
    inner1 = circle_positions(460, 410, 85, 5)
    e1 = [(i, (i + 1) % 5) for i in range(5)] + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
    draw_graph(im, p1 + inner1, e1, [0] * 10, 0, False)
    p2 = circle_positions(1430, 410, 170, 5)
    inner2 = circle_positions(1430, 410, 85, 5)
    e2 = [(i, (i + 1) % 5) for i in range(5)] + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 1) % 5) for i in range(5)]
    draw_graph(im, p2 + inner2, e2, [0] * 10, 0, False)
    text(d, (460, 640), "Petersen", "h2", CYAN, "ma")
    text(d, (1430, 640), "五棱柱", "h2", VIOLET, "ma")
    text(d, (W // 2, 270), "c′(i,j) ← 所有 (c(i,w), c(w,j)) 的多重集", "body", GOLD, "ma")
    text(d, (W // 2, 730), "初始 3 类 → 第 1 轮 5 类 → 直方图不同", "title", GOLD, "ma")
    text(d, (W // 2, 830), "每图每轮：n^3 个三元组", "h2", CORAL, "ma")
    return im


def neighborhood(im, cx, cy, kind):
    d = ImageDraw.Draw(im)
    text(d, (cx, cy - 190), "同一个点的邻居", "h2", MUTED, "ma")
    if kind == "rook":
        pos = circle_positions(cx, cy, 130, 6)
        edges = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)]
        label = "车图：两个三角形"
        color = CYAN
    else:
        pos = circle_positions(cx, cy, 130, 6)
        edges = [(i, (i + 1) % 6) for i in range(6)]
        label = "Shrikhande：一个六边形"
        color = VIOLET
    draw_graph(im, pos, edges, [0] * 6, 0)
    text(d, (cx, cy + 210), label, "h2", color, "ma")


def scene_srg(local, duration):
    im = background("二维 WL 也分不开")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 105), "16 点、6 正则、公共邻居数相同", "title", GOLD, "ma")
    text(d, (W // 2, 205), "2-WL 的颜色统计始终相同", "h2", MUTED, "ma")
    neighborhood(im, 530, 510, "rook")
    neighborhood(im, 1390, 510, "shrikhande")
    d.rounded_rectangle((650, 760, 1270, 875), radius=10, fill=PANEL, outline=CORAL, width=3)
    text(d, (960, 817), "它们并不同构", "num", CORAL, "ma")
    return im


def scene_boundary(local, duration):
    im = background("便宜的必要条件")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 130), "颜色统计不同 => 一定不同构", "title", GREEN, "ma")
    text(d, (W // 2, 240), "颜色统计相同，不能推出同构", "title", CORAL, "ma")
    steps = [("1-WL", "看邻居", CYAN), ("2-WL", "看点对", GOLD), ("k-WL", "看 k 元组", VIOLET)]
    for i, (name, desc, color) in enumerate(steps):
        x = 290 + i * 470
        d.rounded_rectangle((x, 390, x + 360, 610), radius=12, fill=PANEL, outline=color, width=3)
        text(d, (x + 180, 430), name, "num", color, "ma")
        text(d, (x + 180, 550), desc, "h2", INK, "ma")
        text(d, (x + 180, 665), f"约 n^{i + 2}", "h2", MUTED, "ma")
        if i < 2:
            text(d, (x + 415, 485), "→", "num", MUTED, "mm")
    text(d, (W // 2, 760), "更强，但也更贵；固定维数仍有盲区", "h2", GOLD, "ma")
    text(d, (W // 2, 850), "实验演示不代替证明 · 打开颜色细化互动实验", "body", MUTED, "ma")
    return im


SCENE_STARTS = (0.0, 10.0, 21.0, 34.0, 47.0, 61.0, 73.0)
SCENE_ENDS = (10.0, 21.0, 34.0, 47.0, 61.0, 73.0, 80.0)
SCENE_FUNCS = (scene_hook, scene_rule, scene_trees, scene_blind, scene_2wl, scene_srg, scene_boundary)
SCENE_NAMES = ("scene_hook", "scene_rule", "scene_trees", "scene_blind", "scene_2wl", "scene_srg", "scene_boundary")
SUBTITLES = (
    "同一张图，还是两张不同的图？",
    "新签名 =（自己的颜色，邻居颜色的多重集）。",
    "第 1 轮相同；第 2 轮不同。",
    "统计不同可证伪；相同不能证明同构。",
    "每轮检查 n^3 个三元组 (i, j, w)。",
    "二维也分不开，不代表同构。",
    "实验演示不代替证明；打开颜色细化互动实验。",
)
NARRATIONS = (
    "两张图点数、边数都相同，它们同构吗？颜色细化是一个便宜的预检。",
    "每轮把“自己的颜色、邻居颜色的多重集”作为新签名；相同签名染成同色。",
    "第一轮只看度数，两棵树相同；第二轮邻居的度数传进来，颜色直方图不同。",
    "但六边形和两个三角形永远同色。统计不同可证伪，统计相同却不能证明同构。",
    "二维 WL 给点对染色，枚举所有中转点。Petersen 与五棱柱第一轮就被分开。",
    "Shrikhande 与车图连二维也分不开，但邻居一个是六边形，一个是两个三角形。",
    "更高维更贵，仍有盲区。不证明复杂度宣称。",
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
    "id": "wl",
    "title": "颜色细化：Weisfeiler–Leman",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
}
