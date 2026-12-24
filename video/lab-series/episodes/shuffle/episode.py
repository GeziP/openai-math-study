#!/usr/bin/env python3
"""Preproduction renderer for the shuffle and mixing-time episode."""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H, FPS, DURATION, SEED = 1920, 1080, 30, 80.0, 238
BG = (8, 13, 35)
PANEL = (16, 24, 54)
INK = (243, 246, 255)
MUTED = (151, 164, 197)
GRID = (30, 42, 77)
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


def card_color(card, n):
    hue = int(300 * card / max(1, n - 1))
    return (int(80 + 150 * hue / 360), int(190 - 90 * hue / 360), int(235 - 120 * hue / 360))


def deck(im, x, y, cards, cell_w=70, cell_h=92, n=16):
    d = ImageDraw.Draw(im)
    for i, card in enumerate(cards):
        color = card_color(card, n)
        d.rounded_rectangle((x + i * cell_w, y, x + (i + 1) * cell_w - 3, y + cell_h),
                            radius=5, fill=color, outline=INK, width=1)
        text(d, (x + i * cell_w + cell_w / 2, y + cell_h / 2), str(card), "body", BG, "mm")


def thorp(cards, bits):
    h = len(cards) // 2
    out = []
    for i in range(h):
        first, second = (cards[i], cards[i + h]) if bits[i] else (cards[i + h], cards[i])
        out.extend((first, second))
    return out


def riffle(cards, seed):
    rng = random.Random(seed)
    n = len(cards)
    flags = [rng.randrange(2) for _ in range(n)]
    cut = sum(flags)
    left, right, out = cards[:cut], cards[cut:], []
    a = b = 0
    for flag in flags:
        if flag and a < len(left):
            out.append(left[a]); a += 1
        elif b < len(right):
            out.append(right[b]); b += 1
        elif a < len(left):
            out.append(left[a]); a += 1
    return out


def successions(cards):
    return sum(cards[i + 1] == cards[i] + 1 for i in range(len(cards) - 1))


ROWS8 = [list(range(8))]
ROW_RNG = random.Random(SEED)
for _ in range(7):
    ROWS8.append(thorp(ROWS8[-1], tuple(ROW_RNG.randrange(2) for _ in range(4))))


def scene_hook(local, duration):
    im = background("洗牌：几次才算洗匀？")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 120), "看起来乱，不等于真的随机", "title", INK, "ma")
    deck(im, 160, 330, list(range(16)), 70, 100)
    rng = random.Random(SEED)
    shuffled = list(range(16)); rng.shuffle(shuffled)
    deck(im, 1080, 330, shuffled, 45, 100)
    text(d, (480, 500), "有序", "h2", CYAN, "ma")
    text(d, (1440, 500), "随机？", "h2", GOLD, "ma")
    text(d, (W // 2, 680), "要比较的是整副牌的分布", "num", GOLD, "ma")
    text(d, (W // 2, 810), "不是某一个看起来正常的指标", "h2", CORAL, "ma")
    return im


def scene_thorp(local, duration):
    im = background("Thorp 洗牌规则")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "上下配对，每对抛一枚硬币", "h2")
    cards = list(range(8))
    deck(im, 180, 240, cards[:4], 100, 105, 8)
    deck(im, 180, 420, cards[4:], 100, 105, 8)
    text(d, (70, 285), "上", "h2", CYAN)
    text(d, (70, 465), "下", "h2", VIOLET)
    bits = (1, 0, 1, 1)
    for i, bit in enumerate(bits):
        y = 275 + i * 0
        x = 180 + i * 100
        d.line((x + 48, 350, x + 48, 415), fill=GOLD, width=4)
        d.ellipse((x + 15, 365, x + 80, 430), fill=GOLD)
        text(d, (x + 48, 397), "正" if bit else "反", "body", BG, "mm")
    deck(im, 900, 340, thorp(cards, bits), 100, 105, 8)
    text(d, (1330, 500), "一次只用", "h2", MUTED)
    text(d, (1330, 565), "4", "num", GOLD)
    text(d, (1420, 605), "比特", "h2", MUTED)
    text(d, (W // 2, 700), "位置变化是规整的，不是任意排列", "h2", CYAN, "ma")
    text(d, (W // 2, 810), "N = 8；固定硬币序列 1,0,1,1", "body", MUTED, "ma")
    return im


def scene_rows(local, duration):
    im = background("原邻居对数")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "每多洗一次，旧结构继续碎裂", "h2")
    shown = min(len(ROWS8), 2 + int(local / 1.8))
    for r, cards in enumerate(ROWS8[:shown]):
        y = 190 + r * 92
        text(d, (110, y + 42), f"{r} 次", "body", MUTED)
        deck(im, 240, y, cards, 78, 76, 8)
        text(d, (930, y + 38), f"原邻居 {successions(cards)}", "h2", GOLD if r else MUTED)
    text(d, (1210, 260), "N−1 = 7", "num", CYAN)
    text(d, (1210, 390), "↓", "num", MUTED)
    text(d, (1210, 520), "越来越少", "h2", GOLD)
    text(d, (1210, 660), "但这只是", "body", MUTED)
    text(d, (1210, 720), "一个统计量", "h2", CORAL)
    text(d, (W // 2, 850), "固定种子的重复洗牌；不据此声称已经混合", "body", MUTED, "ma")
    return im


def scene_riffle(local, duration):
    im = background("拉链式洗牌")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "随机切牌，再随机交错", "h2")
    cards = list(range(16))
    cut = 6
    deck(im, 160, 250, cards[:cut], 78, 100)
    deck(im, 160, 470, cards[cut:], 78, 100)
    merged = riffle(cards, SEED)
    phase = ease((local - 1.0) / 4.0)
    count = max(1, int(phase * 16))
    deck(im, 880, 360, merged[:count], 55, 100)
    text(d, (W // 2, 680), "每次投入更多随机比特", "title", GOLD, "ma")
    text(d, (W // 2, 790), "52 张牌洗 7 次：全变差距离 < 0.5", "h2", CYAN, "ma")
    return im


def scene_tv(local, duration):
    im = background("全变差距离")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "比较整个分布，不只看邻居", "h2")
    box = (140, 220, 1190, 790)
    d.rectangle(box, fill=PANEL, outline=(62, 77, 118), width=2)
    for value in (0, .25, .5, .75, 1):
        y = 760 - value * 500
        d.line((170, y, 1160, y), fill=GRID)
        text(d, (125, y), f"{value:.2f}", "small", MUTED, "rm")
    series = [("Thorp 8", [1, .9996, .994, .898, .537, .203, .124, .063, .032, .016, .008, .004], CORAL),
              ("拉链 52", [1, 1, 1, 1, .924, .614, .334, .167, .085, .043, .022, .011], CYAN)]
    for name, values, color in series:
        points = []
        for i, value in enumerate(values):
            x = 210 + i * 82
            y = 760 - value * 500
            points.append((x, y))
            d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=color)
            text(d, (x, 810), str(i + 1), "small", MUTED, "ma")
        d.line(points, fill=color, width=5)
    text(d, (1240, 280), "Thorp 8 张", "h2", CORAL)
    text(d, (1240, 350), "精确枚举", "body", MUTED)
    text(d, (1240, 470), "拉链 52 张", "h2", CYAN)
    text(d, (1240, 540), "Bayer–Diaconis", "body", MUTED)
    text(d, (1240, 680), "先不动，", "h2", GOLD)
    text(d, (1240, 745), "再突然下降", "h2", GOLD)
    text(d, (W // 2, 855), "TV = 0 才表示两个分布完全相同", "body", MUTED, "ma")
    return im


def scene_bits(local, duration):
    im = background("统计量会骗人")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 110), "N = 1024；Thorp 洗 11 次", "title", GOLD, "ma")
    text(d, (220, 280), "实际使用的随机比特", "h2", MUTED)
    d.rectangle((220, 360, 220 + 5632 / 8769 * 1420, 450), fill=CYAN)
    text(d, (240, 385), "5632", "num", BG)
    text(d, (220, 530), "全部牌序所需比特  log2(1024!)", "h2", MUTED)
    d.rectangle((220, 610, 1640, 700), fill=GOLD)
    text(d, (240, 625), "8769", "num", BG)
    d.rectangle((220 + 5632 / 8769 * 1420, 610, 1640, 700), fill=CORAL)
    text(d, (W // 2, 780), "可到达排列 ≤ 全部排列的 2^-3137", "num", CORAL, "ma")
    text(d, (W // 2, 870), "原邻居正常，远远不等于整副牌随机", "h2", INK, "ma")
    return im


def scene_boundary(local, duration):
    im = background("直觉、计算与证明")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 120), "小规模精确计算", "title", GREEN, "ma")
    text(d, (W // 2, 225), "大规模统计模拟", "title", CYAN, "ma")
    text(d, (W // 2, 330), "都不是混合定理的证明", "title", CORAL, "ma")
    d.rounded_rectangle((380, 470, 1540, 690), radius=12, fill=PANEL, outline=GOLD, width=3)
    text(d, (W // 2, 510), "Thorp：Θ(log N) 次足以混合？", "h2", GOLD, "ma")
    text(d, (W // 2, 600), "页面不验证稿件宣称", "body", MUTED, "ma")
    text(d, (W // 2, 770), "实验演示不代替证明", "num", GOLD, "ma")
    text(d, (W // 2, 870), "打开洗牌互动实验", "h2", MUTED, "ma")
    return im


SCENE_STARTS = (0.0, 10.0, 21.0, 34.0, 47.0, 61.0, 73.0)
SCENE_ENDS = (10.0, 21.0, 34.0, 47.0, 61.0, 73.0, 80.0)
SCENE_FUNCS = (scene_hook, scene_thorp, scene_rows, scene_riffle, scene_tv, scene_bits, scene_boundary)
SCENE_NAMES = ("scene_hook", "scene_thorp", "scene_rows", "scene_riffle", "scene_tv", "scene_bits", "scene_boundary")
SUBTITLES = (
    "洗牌次数 t；离完全随机还有多远？",
    "配对 (i, i+N/2)；每对一枚硬币。",
    "原邻居对数：N−1 → 越来越少。",
    "52 张牌：第 7 次，全变差距离 < 0.5。",
    "TV(P_t, uniform)；0 = 完全相同。",
    "5632 < 8769；一个指标正常 ≠ 整副牌随机。",
    "实验演示不代替证明；打开洗牌互动实验。",
)
NARRATIONS = (
    "牌看起来乱了，就算洗匀了吗？要比较整副牌的分布。",
    "Thorp 洗牌把上下半配对，每对抛一枚硬币决定先后。",
    "反复洗，原邻居越来越少；但一个统计量正常，不代表整副牌随机。",
    "拉链式洗牌随机切牌再交错；五十二张牌七次，全变差距离低于一半。",
    "全变差距离比较整个分布。拉链式先几乎不动，再突然下降。",
    "一千零二十四张牌洗十一次，只用五千六百三十二比特；全部牌序约需八千七百六十九。",
    "不证明 Thorp 的 Θ(log N) 宣称。打开互动实验。",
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
    "id": "shuffle",
    "title": "洗牌：几次才算洗匀？",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
}
