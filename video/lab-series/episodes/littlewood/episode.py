#!/usr/bin/env python3
"""Littlewood: an 82-second animation of flat ±1 spectra."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    compose_frame, dashed_line, draw_badge, draw_formula, draw_grid,
    draw_header, draw_title, font, new_canvas, panel, seeded_rng, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "一串正负号，能画出多平的频谱？", "narration": "一串正负号，为什么有时能量集中，有时铺得很开？"},
    {"start": 7.0, "end": 17.0, "subtitle": "把 ±1 序列写成多项式，让 z 沿单位圆转一圈。", "narration": "把序列写成多项式p z。让z沿单位圆转一圈，模长除以根号N，就是归一化频谱。"},
    {"start": 17.0, "end": 29.0, "subtitle": "全是 +1：能量集中在一点；随机序列也不平。", "narration": "全是正一，能量全堆在零频率。随机序列看似杂乱，仍有特别响和几乎听不见的频率。"},
    {"start": 29.0, "end": 40.0, "subtitle": "Rudin–Shapiro 压住上限，Barker 13 压低旁瓣。", "narration": "Rudin–Shapiro把频谱上限压到约根号二。Barker十三的旁瓣更整齐，但两种好性质并不相同。"},
    {"start": 40.0, "end": 51.0, "subtitle": "错开序列，对应相乘再相加，就是自相关。", "narration": "把序列错开u格，对应位置相乘再相加，得到自相关。旁瓣越小，品质因数通常越大。"},
    {"start": 51.0, "end": 62.0, "subtitle": "长度 4 的 −+++：循环错开都正交，频谱四个等高峰。", "narration": "长度四的负正正正，循环错开任意几格都恰好抵消。它的频谱在四个角度上等宽等高。"},
    {"start": 62.0, "end": 73.0, "subtitle": "频谱上限与品质因数，不是同一把尺子。", "narration": "横轴是频谱上限，纵轴是品质因数。压住尖峰和压低旁瓣，并不会自动同时做到。"},
    {"start": 73.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：±1 序列的平坦度", "narration": "打开实验，翻序列、看自相关。样本不能证明一般不存在性。"},
]


BARKER13 = (1, 1, 1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1)


def rudin_shapiro(length: int) -> np.ndarray:
    values = []
    for k in range(length):
        overlaps = 0
        x = k
        while x:
            overlaps += (x & 3) == 3
            x >>= 1
        values.append(-1 if overlaps % 2 else 1)
    return np.asarray(values, dtype=np.int8)


def legendre_sequence(p: int = 101) -> np.ndarray:
    residues = {(k * k) % p for k in range(1, p)}
    base = np.asarray([1 if k == 0 or k in residues else -1 for k in range(p)], dtype=np.int8)
    return np.roll(base, -(p // 4))


def random_sequence(length: int = 32, seed: int = 20261223) -> np.ndarray:
    return np.where(seeded_rng(seed).random(length) < 0.5, 1, -1).astype(np.int8)


def spectrum(sequence, samples: int = 1024) -> np.ndarray:
    values = np.asarray(sequence, dtype=np.float64)
    theta = 2.0 * math.pi * np.arange(samples) / samples
    phases = np.outer(theta, np.arange(len(values)))
    real = np.cos(phases) @ values
    imag = np.sin(phases) @ values
    return np.hypot(real, imag) / math.sqrt(len(values))


def autocorrelation(sequence) -> np.ndarray:
    values = np.asarray(sequence, dtype=np.int64)
    n = len(values)
    return np.asarray([
        int(np.dot(values[: n - shift], values[shift:]))
        for shift in range(n)
    ], dtype=np.int64)


def merit_factor(sequence) -> float:
    values = autocorrelation(sequence)[1:]
    denominator = 2.0 * float(np.dot(values, values))
    return float(len(sequence) ** 2 / denominator) if denominator else math.inf


def periodic_peak(sequence) -> int:
    values = np.asarray(sequence, dtype=np.int64)
    n = len(values)
    return max(abs(int(np.dot(values, np.roll(values, shift)))) for shift in range(1, n))


def pi_tick(value: float) -> str:
    ratio = value / math.pi
    if abs(ratio) < 1e-9:
        return "0"
    return f"{ratio:g}π"


def draw_curve(image, box, xs, ys, xlim, ylim, color, width=4):
    left, top, right, bottom = box
    points = [
        (
            left + (float(x) - xlim[0]) / (xlim[1] - xlim[0]) * (right - left),
            bottom - (float(y) - ylim[0]) / (ylim[1] - ylim[0]) * (bottom - top),
        )
        for x, y in zip(xs, ys, strict=True)
    ]
    ImageDraw.Draw(image).line(points, fill=color, width=width, joint="curve")


def draw_sequence(image, sequence, box, cell_height=54):
    draw = ImageDraw.Draw(image)
    values = np.asarray(sequence)
    left, top, right, _ = box
    width = (right - left) / len(values)
    for index, value in enumerate(values):
        x0 = left + index * width
        color = CYAN if value > 0 else CORAL
        draw.rectangle((x0 + 1, top, x0 + width - 1, top + cell_height), fill=color)
        if width >= 18:
            draw.text((x0 + width / 2, top + cell_height / 2), "+" if value > 0 else "−", font=font(min(24, int(width * 0.72)), True), fill=(8, 13, 24), anchor="mm")


def spectrum_panel(image, sequence, box, color, title: str):
    values = spectrum(sequence)
    ymax = max(1.8, float(np.max(values)) * 1.08)
    theta = 2.0 * math.pi * np.arange(len(values)) / len(values)
    draw_grid(
        image, box, (0.0, 2.0 * math.pi), (0.0, ymax), nx=4, ny=4,
        xlabel="θ", ylabel="|p|/√N", label_size=20,
        xticks=(0.0, math.pi / 2.0, math.pi, 3.0 * math.pi / 2.0, 2.0 * math.pi),
        xformat=pi_tick,
    )
    draw_curve(image, box, theta, values, (0.0, 2.0 * math.pi), (0.0, ymax), color, 4)
    draw = ImageDraw.Draw(image)
    _, target_y = box[0], box[3] - 1.0 / ymax * (box[3] - box[1])
    dashed_line(draw, (box[0], target_y), (box[2], target_y), GREEN, 2, 10)
    draw.text((box[0], box[1] - 48), title, font=font(32, True), fill=color)
    return float(np.min(values)), float(np.max(values)), merit_factor(sequence)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "littlewood")
    draw = ImageDraw.Draw(image)
    draw_title(image, "一串正负，\n能有多平？", (90, 180), size=72, accent=GOLD)
    text_block(image, (95, 445), "每个频率都同样响，\n还是总有几个尖峰？", size=35, color=MUTED, spacing=54)
    draw_badge(image, "Littlewood 多项式", (95, 625), CYAN)
    sequence = rudin_shapiro(32)
    draw_sequence(image, sequence, (730, 190, 1820, 244), 54)
    spectrum_panel(image, sequence, (730, 330, 1820, 805), GOLD, "Rudin–Shapiro · N=32")
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "定义", "littlewood")
    draw_title(image, "让 z 沿单位圆转一圈", (85, 130), size=56, accent=CYAN)
    draw = ImageDraw.Draw(image)
    center = (480, 500)
    radius = 245
    draw.ellipse((center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius), outline=GRID, width=5)
    draw.line((center[0] - radius - 35, center[1], center[0] + radius + 35, center[1]), fill=GRID, width=2)
    draw.line((center[0], center[1] - radius - 35, center[0], center[1] + radius + 35), fill=GRID, width=2)
    angle = -math.pi / 2 + local * 0.8
    point = (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))
    draw.line((center, point), fill=GOLD, width=6)
    draw.ellipse((point[0] - 13, point[1] - 13, point[0] + 13, point[1] + 13), fill=GOLD)
    draw.text((point[0] + 20, point[1] - 20), "z=e^{iθ}", font=font(30, True), fill=GOLD)
    draw.text((center[0] - 22, center[1] + 18), "0", font=font(28), fill=MUTED)
    panel(draw, (870, 230, 1825, 820), fill=PANEL)
    draw_formula(image, "p(z)=Σ a_k z^k", (925, 285), size=48, color=INK)
    draw_formula(image, "a_k ∈ {+1, −1}", (925, 375), size=38, color=CYAN)
    draw_formula(image, "|p(e^{iθ})| / √N", (925, 475), size=40, color=GOLD)
    text_block(image, (925, 585), "平均值恒为 1\n最均匀的目标：处处贴近 1", size=31, color=MUTED, spacing=48)
    return image


def scene_ones_random(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "两个极端", "littlewood")
    draw_title(image, "全正与随机，都不平", (85, 125), size=58, accent=VIOLET)
    examples = (("全是 +1", np.ones(32, dtype=np.int8), CORAL), ("随机 ±1", random_sequence(), CYAN))
    for index, (label, sequence, color) in enumerate(examples):
        left = 80 + index * 920
        draw_sequence(image, sequence, (left, 235, left + 850, 289), 54)
        minimum, maximum, merit = spectrum_panel(image, sequence, (left, 390, left + 850, 790), color, label)
        draw = ImageDraw.Draw(image)
        draw.text((left + 10, 815), f"min {minimum:.2f}   max {maximum:.2f}   F {merit:.2f}", font=font(27, True), fill=INK)
    return image


def scene_rs_barker(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "两种好性质", "littlewood")
    draw_title(image, "压住上限，或压低旁瓣", (85, 125), size=56, accent=GOLD)
    examples = (("Rudin–Shapiro · N=64", rudin_shapiro(64), GOLD), ("Barker 13", np.asarray(BARKER13), GREEN))
    for index, (label, sequence, color) in enumerate(examples):
        left = 80 + index * 920
        draw_sequence(image, sequence, (left, 235, left + 850, 289), 54)
        minimum, maximum, merit = spectrum_panel(image, sequence, (left, 390, left + 850, 790), color, label)
        draw = ImageDraw.Draw(image)
        draw.text((left + 10, 815), f"min {minimum:.3f}   max {maximum:.3f}   F {merit:.2f}", font=font(27, True), fill=INK)
    draw.text((80, 875), "Barker 13 的非周期旁瓣 |C_u| 都不超过 1", font=font(27), fill=GREEN)
    return image


def scene_autocorrelation(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "自相关", "littlewood")
    draw_title(image, "错开以后，还剩多像？", (85, 125), size=56, accent=GREEN)
    sequence = np.asarray(BARKER13)
    correlation = autocorrelation(sequence)
    box = (150, 300, 1250, 760)
    draw_grid(image, box, (0, 13), (-1.3, 1.3), nx=13, ny=4, xlabel="错开 u", ylabel="C_u", label_size=20)
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    zero_y = bottom - (0.0 + 1.3) / 2.6 * (bottom - top)
    draw.line((left, zero_y, right, zero_y), fill=MUTED, width=2)
    for u in range(1, 13):
        x = left + u / 13.0 * (right - left)
        y = bottom - (float(correlation[u]) + 1.3) / 2.6 * (bottom - top)
        draw.rounded_rectangle((x - 22, min(y, zero_y), x + 22, max(y, zero_y)), radius=5, fill=GREEN)
        draw.text((x, y - 12 if correlation[u] >= 0 else y + 12), str(int(correlation[u])), font=font(22, True), fill=INK, anchor="mb" if correlation[u] >= 0 else "ma")
    panel(draw, (1340, 270, 1825, 815), fill=PANEL)
    draw_formula(image, "C(u)=Σ a(k)a(k+u)", (1380, 320), size=31, color=CYAN)
    draw_formula(image, "F=N²/(2Σ C(u)²)", (1380, 415), size=31, color=GOLD)
    draw.text((1380, 520), "Barker 13", font=font(34, True), fill=GREEN)
    draw.text((1380, 585), f"F = {merit_factor(sequence):.2f}", font=font(46, True), fill=INK)
    text_block(image, (1380, 680), "所有旁瓣落在\n|C(u)| ≤ 1 的带里", size=27, color=MUTED, spacing=42)
    return image


def scene_periodic(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "循环错开", "littlewood")
    draw_title(image, "长度 4：四个频率一样响", (85, 125), size=56, accent=CYAN)
    sequence = np.asarray((-1, 1, 1, 1), dtype=np.int8)
    draw_sequence(image, sequence, (100, 245, 650, 299), 54)
    draw = ImageDraw.Draw(image)
    for shift in range(4):
        row = np.roll(sequence, shift)
        draw_sequence(image, row, (100, 350 + shift * 95, 650, 404), 54)
        draw.text((675, 365 + shift * 95), f"循环移位 {shift}", font=font(25), fill=MUTED)
    spectrum_panel(image, sequence, (820, 300, 1810, 790), GOLD, "−+++ 的归一化频谱")
    draw.text((100, 770), "非零循环自相关：0", font=font(32, True), fill=GREEN)
    draw.text((100, 825), "页面穷举 n≤24：只有 n=4 有解", font=font(27), fill=MUTED)
    draw.text((820, 825), "有限穷举 ≠ 一般不存在性证明", font=font(27, True), fill=CORAL)
    return image


def scene_tradeoff(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "两把尺子", "littlewood")
    draw_title(image, "尖峰低，不等于旁瓣小", (85, 125), size=56, accent=VIOLET)
    examples = (
        ("全+1", np.ones(64, dtype=np.int8), CORAL),
        ("随机", random_sequence(64), CYAN),
        ("RS64", rudin_shapiro(64), GOLD),
        ("Legendré101", legendre_sequence(), VIOLET),
        ("Barker13", np.asarray(BARKER13), GREEN),
    )
    points = [(float(np.max(spectrum(seq))), merit_factor(seq)) for _, seq, _ in examples]
    box = (210, 255, 1740, 790)
    transform = draw_grid(
        image, box, (0.9, 5.9), (0.015, 20.0), nx=5, ny=4,
        xlabel="频谱上限 max |p|/√N", ylabel="品质因数 F（对数刻度）",
        xlog=False, ylog=True, label_size=21,
    )
    draw = ImageDraw.Draw(image)
    for (label, _, color), (x, y) in zip(examples, points, strict=True):
        sx, sy = transform(x, y)
        draw.ellipse((sx - 11, sy - 11, sx + 11, sy + 11), fill=color, outline=INK, width=2)
        draw.text((sx + 16, sy - 12), label, font=font(23, True), fill=color)
    draw.text((210, 835), "例子长度不同，图中只比较各条序列自身的两项指标", font=font(26), fill=MUTED)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "littlewood")
    draw = ImageDraw.Draw(image)
    draw_title(image, "按下翻转，\n看频谱呼吸", (90, 175), size=68, accent=GOLD)
    sequence = rudin_shapiro(32)
    draw_sequence(image, sequence, (760, 220, 1810, 274), 54)
    spectrum_panel(image, sequence, (760, 350, 1810, 800), CYAN, "Rudin–Shapiro · N=32")
    draw_badge(image, "互动实验 · ±1 序列的平坦度", (95, 565), CYAN)
    text_block(image, (95, 650), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    text_block(image, (95, 720), "实验演示不代替证明", size=30, color=CORAL, bold=True)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_ones_random, scene_rs_barker,
    scene_autocorrelation, scene_periodic, scene_tradeoff, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    assert len(BARKER13) == 13
    assert np.max(np.abs(autocorrelation(BARKER13)[1:])) <= 1
    assert abs(merit_factor(BARKER13) - 14.08) < 0.02
    assert periodic_peak((-1, 1, 1, 1)) == 0
    assert np.allclose(spectrum((-1, 1, 1, 1))[[0, 256, 512, 768]], 1.0)
    assert np.array_equal(random_sequence(), random_sequence())
    assert np.max(spectrum(rudin_shapiro(64))) < math.sqrt(2.0) + 1e-9


EPISODE = {
    "id": "littlewood",
    "title": "±1 序列的平坦度：尖峰与旁瓣",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 34.0,
    "self_test": self_test,
}
