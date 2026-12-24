#!/usr/bin/env python3
"""Ising model: an 82-second animation of order, heat, and finite size."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BLUE, CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2,
    VIOLET, clamp, compose_frame, draw_badge, draw_formula, draw_grid,
    draw_header, draw_polyline, draw_scatter, draw_slider, draw_title,
    ease, font, new_canvas, panel, seeded_rng, text_block,
)


SEED = 20261223
TC = 2.0 / math.log(1.0 + math.sqrt(2.0))
UP = CYAN
DOWN = (30, 47, 67)

SCENES = [
    {"start": 0.0, "end": 8.0, "subtitle": "温度怎样改变一块磁铁？", "narration": "每个小磁针只能向上或向下。温度升高，整齐的队伍为什么会散开？"},
    {"start": 8.0, "end": 19.0, "subtitle": "同向能量低，热扰动让高能量也有机会。", "narration": "相邻自旋同向，能量更低；反向则更高。温度带来热扰动，让高能量构型也有机会出现。"},
    {"start": 19.0, "end": 31.0, "subtitle": "低温有序，高温无序。", "narration": "低温下，邻居彼此带动，整块磁铁几乎朝一个方向。高温下，热扰动占上风，向上和向下随机混杂。"},
    {"start": 31.0, "end": 45.0, "subtitle": "有限样本提示多尺度磁畴结构。", "narration": "靠近临界温度，磁畴大大小小同时出现。放大一小块，仍能看到曲折边界；有限样本只能提示这种多尺度结构。"},
    {"start": 45.0, "end": 58.0, "subtitle": "绿线精确，点为有限样本。", "narration": "把绝对磁化强度对温度画成曲线，低温接近一，高温接近零。二维方格模型的无限体积临界温度可以精确算出来。"},
    {"start": 58.0, "end": 71.0, "subtitle": "有限尺寸会磨圆峰，不能证明极限。", "narration": "但电脑里的磁铁只有有限几格。有限尺寸会把临界行为磨圆，测得的磁化率峰也会移动；数值实验不能证明标度极限。"},
    {"start": 71.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：伊辛模型", "narration": "打开伊辛模型互动实验，拖动温度，在有序与无序之间亲眼观察相变。"},
]


def metropolis(spins: np.ndarray, temperature: float, sweeps: int, seed: int) -> np.ndarray:
    rng = seeded_rng(seed)
    size = spins.shape[0]
    for _ in range(sweeps):
        for _ in range(size * size):
            x = int(rng.integers(size))
            y = int(rng.integers(size))
            spin = int(spins[y, x])
            neighbors = int(spins[y, (x + 1) % size] + spins[y, (x - 1) % size] + spins[(y + 1) % size, x] + spins[(y - 1) % size, x])
            delta = 2.0 * spin * neighbors
            if delta <= 0.0 or rng.random() < math.exp(-delta / temperature):
                spins[y, x] = -spin
    return spins


@lru_cache(maxsize=12)
def snapshot(size: int, temperature: float, seed: int, sweeps: int) -> np.ndarray:
    rng = seeded_rng(seed)
    spins = rng.choice(np.array((-1, 1), dtype=np.int8), size=(size, size))
    spins = metropolis(spins, temperature, sweeps, seed + 1)
    if spins.sum() < 0:
        spins = -spins
    return spins.copy()


@lru_cache(maxsize=1)
def finite_scan() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    temperatures = np.array((2.05, 2.15, 2.25, TC, 2.35, 2.45, 2.55))
    rows = []
    peaks = []
    for index, size in enumerate((12, 24, 48)):
        values = []
        chis = []
        for temperature in temperatures:
            readings = []
            for sample in range(3):
                spins = snapshot(size, float(temperature), SEED + 100 + index * 20 + sample, 180)
                readings.append(abs(float(spins.mean())))
            values.append(float(np.mean(readings)))
            chis.append(size * size * float(np.var(readings)) / temperature)
        rows.append(values)
        peaks.append(float(temperatures[int(np.argmax(chis))]))
    return temperatures, np.asarray(rows), np.asarray(peaks), np.array((12, 24, 48))


def onsager(temperature: float) -> float:
    if temperature >= TC:
        return 0.0
    return float((1.0 - math.sinh(2.0 / temperature) ** -4) ** 0.125)


def paint_spins(image: Image.Image, spins: np.ndarray, box, reveal: float = 1.0, boundaries: bool = False) -> None:
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    size = spins.shape[0]
    width = int(right - left)
    height = int(bottom - top)
    cell_x = width / size
    cell_y = height / size
    count = int(size * size * clamp(reveal))
    for y in range(size):
        for x in range(size):
            index = y * size + x
            if index >= count:
                color = PANEL_2
            else:
                color = UP if spins[y, x] > 0 else DOWN
            draw.rectangle((left + x * cell_x, top + y * cell_y, left + (x + 1) * cell_x, top + (y + 1) * cell_y), fill=color)
    if boundaries:
        for y in range(size):
            for x in range(size):
                if y * size + x >= count:
                    continue
                if x + 1 < size and spins[y, x] != spins[y, x + 1]:
                    sx = left + (x + 1) * cell_x
                    draw.line((sx, top + y * cell_y, sx, top + (y + 1) * cell_y), fill=CORAL, width=2)
                if y + 1 < size and spins[y, x] != spins[y + 1, x]:
                    sy = top + (y + 1) * cell_y
                    draw.line((left + x * cell_x, sy, left + (x + 1) * cell_x, sy), fill=CORAL, width=2)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "伊辛模型", "ising")
    draw_title(image, "温度，\n怎样改变磁铁？", (100, 180), accent=GOLD)
    text_block(image, (108, 450), "每个小磁针\n只有两个方向", size=38, color=MUTED, spacing=58)
    draw_badge(image, "有序 ↔ 无序", (108, 635), CYAN)
    rng = seeded_rng(SEED + 10)
    target = np.ones((12, 12), dtype=np.int8)
    random_spins = rng.choice(np.array((-1, 1), dtype=np.int8), size=(12, 12))
    progress = ease((local - 0.8) / 5.0)
    threshold = progress * 2.0
    current = np.where(random_spins + rng.random((12, 12)) < threshold, target, random_spins)
    paint_spins(image, current, (1000, 180, 1800, 840), boundaries=False)
    draw = ImageDraw.Draw(image)
    draw.text((1000, 155), "↑ +1", font=font(28, True), fill=CYAN)
    draw.text((1800, 155), "↓ −1", font=font(28, True), fill=MUTED, anchor="ra")
    return image


def scene_energy(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "能量与热扰动", "ising")
    draw_title(image, "同向更省能量，温度负责搅乱", (90, 140), size=54, accent=CORAL)
    draw = ImageDraw.Draw(image)
    pairs = ((1, 1, "同向", -1.0, CYAN), (1, -1, "反向", 1.0, CORAL), (-1, -1, "同向", -1.0, CYAN))
    for index, (first, second, label, energy, color) in enumerate(pairs):
        y = 275 + index * 165
        draw.rounded_rectangle((90, y, 780, y + 130), radius=8, fill=PANEL, outline=color, width=3)
        for column, spin in enumerate((first, second)):
            x = 150 + column * 150
            draw.text((x, y + 60), "↑" if spin > 0 else "↓", font=font(60, True), fill=color, anchor="mm")
        draw.line((245, y + 65, 285, y + 65), fill=color, width=5)
        draw.text((380, y + 48), label, font=font(30, True), fill=INK)
        draw.text((650, y + 48), f"H={energy:+.0f}", font=font(30), fill=color, anchor="mm")
    panel(draw, (850, 250, 1830, 825), fill=PANEL)
    draw_formula(image, "H = −Σ J σ_i σ_j", (900, 295), size=48, color=INK)
    draw_formula(image, "P(σ) ∝ exp(−H/T)", (900, 385), size=46, color=GOLD)
    temperature = 0.6 + 4.4 * clamp((local - 1.0) / 8.0)
    draw_slider(image, (910, 540), 760, (temperature - 0.5) / 4.5, "温度 T", f"{temperature:.2f}", CORAL)
    draw.text((910, 625), "低温：反转需要更高能量", font=font(28), fill=CYAN)
    draw.text((910, 685), "高温：高能量构型也常出现", font=font(28), fill=CORAL)
    draw.text((910, 765), "J = 1，k_B = 1，无外场", font=font(24), fill=MUTED)
    return image


def scene_temperature(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "低温、临界、高温", "ising")
    draw_title(image, "同一模型，三种温度", (90, 140), size=58, accent=VIOLET)
    states = ((1.5, "T = 1.5 · 有序", CYAN), (TC, "T = T_c · 多尺度", GOLD), (3.5, "T = 3.5 · 无序", CORAL))
    for index, (temperature, label, color) in enumerate(states):
        left = 80 + index * 610
        spins = snapshot(48, temperature, SEED + 30 + index, 500)
        reveal = ease((local - index * 0.45) / 4.2)
        paint_spins(image, spins, (left, 300, left + 520, 820), reveal=reveal, boundaries=index == 1)
        draw = ImageDraw.Draw(image)
        draw.text((left, 235), label, font=font(28, True), fill=color)
        draw.text((left, 840), f"|m|={abs(float(spins.mean())):.3f}", font=font(24), fill=MUTED)
    draw_badge(image, "Metropolis · 周期边界 · 固定种子", (1210, 180), GREEN)
    return image


def scene_domains(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "临界附近的磁畴边界", "ising")
    draw_title(image, "大小磁畴，同时在场", (90, 140), size=58, accent=CORAL)
    spins = snapshot(64, TC, SEED + 41, 700)
    paint_spins(image, spins, (100, 265, 800, 865), boundaries=True)
    panel(ImageDraw.Draw(image), (880, 255, 1810, 855), fill=PANEL)
    phase = 0.5 + 0.5 * math.sin(local * 0.7)
    center_x = int(18 + 24 * phase)
    center_y = int(22 + 18 * (0.5 + 0.5 * math.cos(local * 0.5)))
    patch = spins[max(0, center_y - 5):min(64, center_y + 6), max(0, center_x - 5):min(64, center_x + 6)]
    expanded = np.kron(patch, np.ones((11, 11), dtype=np.int8))
    paint_spins(image, expanded, (930, 305, 1760, 835), boundaries=True)
    draw = ImageDraw.Draw(image)
    draw.text((100, 225), "64×64 · 红线为离散界面", font=font(26), fill=MUTED)
    draw.text((930, 270), "同一网格的局部放大", font=font(26), fill=CORAL)
    draw_badge(image, "放大 ≠ 连续标度极限", (1050, 185), GOLD)
    return image


def scene_magnetization(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "磁化强度曲线", "ising")
    draw_title(image, "从接近 1，到接近 0", (90, 140), size=58, accent=GREEN)
    transform = draw_grid(image, (190, 275, 1790, 790), (0.5, 4.5), (0.0, 1.08), nx=8, ny=5, xlabel="温度 T", ylabel="绝对磁化强度 |m|", xticks=(1, 1.5, 2, 2.5, 3, 3.5, 4))
    xs = np.linspace(0.55, TC - 0.01, 180)
    draw_polyline(image, transform, zip(xs, [onsager(float(x)) for x in xs]), GREEN, 6, clamp(local / 7.0))
    draw = ImageDraw.Draw(image)
    draw.line((transform(TC, 0.0), transform(TC, 1.0)), fill=(91, 105, 122), width=2)
    temperatures, rows, _, _ = finite_scan()
    values = rows[2]
    count = min(len(temperatures), 1 + int(clamp((local - 1.0) / 7.0) * len(temperatures)))
    draw_scatter(image, transform, list(zip(temperatures[:count], values[:count])), color=GOLD, radius=9)
    draw.text((1650, 300), "T_c ≈ 2.269", font=font(28, True), fill=INK)
    draw.text((190, 830), "绿：无限体积 Onsager 公式    金：48×48 有限样本均值", font=font(24), fill=MUTED)
    draw_badge(image, "有限点不要求落在精确曲线上", (1120, 185), CORAL)
    return image


def scene_finite_size(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "有限尺寸的边界", "ising")
    draw_title(image, "磁铁不够大，峰会移动", (90, 140), size=58, accent=GOLD)
    draw = ImageDraw.Draw(image)
    temperatures, rows, peaks, sizes = finite_scan()
    for index, size in enumerate(sizes):
        y = 275 + index * 175
        value = rows[index, int(np.argmin(abs(temperatures - TC)))]
        draw.text((100, y + 15), f"N = {size}", font=font(34, True), fill=(CYAN, VIOLET, GOLD)[index])
        width = int(1120 * ease((local - index * 0.5) / 5.0))
        draw.rounded_rectangle((270, y, 270 + width, y + 58), radius=8, fill=(CYAN, VIOLET, GOLD)[index])
        draw.text((1430, y + 10), f"T_c 附近 |m|≈{value:.3f}", font=font(26), fill=INK)
        draw.text((270, y + 75), f"本次 χ_N 采样峰：T≈{peaks[index]:.3f}", font=font(24), fill=MUTED)
    panel(draw, (80, 790, 1830, 880), fill=PANEL)
    draw_formula(image, "有限 N 的涨落与峰位  ≠  无限体积定理", (120, 815), size=34, color=CORAL)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "ising")
    draw = ImageDraw.Draw(image)
    paint_spins(image, snapshot(40, TC, SEED + 51, 500), (1030, 175, 1810, 825), boundaries=True)
    panel(draw, (70, 150, 930, 850), fill=(10, 17, 29))
    draw_title(image, "有序与无序\n只差一点温度", (120, 220), size=66, accent=GOLD)
    draw_formula(image, "T_c ≈ 2.269", (124, 465), size=52, color=CYAN)
    draw_badge(image, "互动实验 · 伊辛模型", (124, 575), GREEN)
    text_block(image, (124, 680), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (124, 735), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [scene_hook, scene_energy, scene_temperature, scene_domains, scene_magnetization, scene_finite_size, scene_cta]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS)


EPISODE = {
    "id": "ising",
    "title": "伊辛模型：温度怎样改变一块磁铁？",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 48.0,
}
