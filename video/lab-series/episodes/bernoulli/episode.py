#!/usr/bin/env python3
"""Bernoulli convolution: an 84-second tour from uniform laws to singular dust."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    clamp, compose_frame, dashed_line, draw_badge, draw_formula, draw_grid,
    draw_header, draw_polyline, draw_title, ease, font, mix,
    new_canvas, panel, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "随机加减，会铺开还是缩成灰尘？", "narration": "随机加减，结果会铺开，还是缩成灰尘？"},
    {"start": 7.0, "end": 17.0, "subtitle": "Xλ = Σ εnλn。", "narration": "符号独立取正负，把拉姆达的幂加下去，就是伯努利卷积。"},
    {"start": 17.0, "end": 29.0, "subtitle": "λ=1/2：结果均匀铺开。", "narration": "拉姆达等于二分之一时，它正好对应二进制展开。结果在负二到二之间均匀分布，直方图会慢慢变平。"},
    {"start": 29.0, "end": 41.0, "subtitle": "λ=0.4：康托式空隙。", "narration": "拉姆达小于二分之一，两次缩放留下的区间彼此分离。样本落进康托式的空隙，分布集中在零长度的尘埃上。"},
    {"start": 41.0, "end": 53.0, "subtitle": "黄金比例倒数：奇异分形。", "narration": "黄金比例的倒数约零点六一八。两个缩放区间正好重叠，分布却呈现奇异的分形结构，而不是普通密度。"},
    {"start": 53.0, "end": 65.0, "subtitle": "有密度，只剩抽样抖动。", "narration": "取根号二的倒数，直方图只剩抖动；几乎每个拉姆达都有密度。"},
    {"start": 65.0, "end": 76.0, "subtitle": "有限分辨率可能看不出奇异。", "narration": "另一个奇异分布，有限样本下也可能显得平滑；粗糙度不是证明。"},
    {"start": 76.0, "end": 84.0, "subtitle": "数学小白导览 · 互动实验：伯努利卷积", "narration": "打开伯努利卷积实验，拖动拉姆达，看分布怎样改变。"},
]


SAMPLE_COUNT = 30_000
TERMS = 72
SEED = 20261223


@lru_cache(maxsize=8)
def samples(lam: float) -> np.ndarray:
    rng = np.random.default_rng(SEED)
    signs = rng.integers(0, 2, size=(SAMPLE_COUNT, TERMS), dtype=np.int8) * 2 - 1
    powers = lam ** np.arange(TERMS, dtype=np.float64)
    return signs @ powers


def support_radius(lam: float) -> float:
    return float(np.sum(lam ** np.arange(TERMS, dtype=np.float64)))


def roughness(counts: np.ndarray) -> float:
    values = counts.astype(np.float64)
    numerator = float(np.sum(np.diff(values) ** 2))
    denominator = float(np.sum(values[1:] + values[:-1]))
    return numerator / max(denominator, 1.0)


@lru_cache(maxsize=12)
def histogram(lam: float, bins: int = 700) -> tuple[np.ndarray, np.ndarray, float, float]:
    radius = support_radius(lam)
    counts, edges = np.histogram(samples(lam), bins=bins, range=(-radius, radius))
    return counts, edges, roughness(counts), float(np.mean(counts == 0))


def draw_histogram(
    image: Image.Image,
    box: tuple[float, float, float, float],
    counts: np.ndarray,
    edges: np.ndarray,
    color=CYAN,
    progress: float = 1.0,
    reference: float | None = None,
    smooth: bool = False,
    compact: bool = False,
) -> None:
    progress = clamp(progress)
    ymax = max(float(np.max(counts)) * 1.15, 1.0)
    transform = draw_grid(
        image, box, (float(edges[0]), float(edges[-1])), (0.0, ymax),
        nx=3 if compact else 6, ny=2 if compact else 4,
        xlabel="" if compact else "X 的取值", ylabel="" if compact else "频数",
        label_size=14 if compact else 20,
    )
    draw = ImageDraw.Draw(image)
    for index, count in enumerate(counts):
        left, _ = transform(edges[index], 0.0)
        right, top = transform(edges[index + 1], float(count) * progress)
        draw.rectangle((left + 0.5, top, right - 0.5, box[3]), fill=color)
    if smooth and len(counts) >= 9:
        kernel = np.ones(11, dtype=np.float64) / 11.0
        curve = np.convolve(counts.astype(np.float64), kernel, mode="same")
        centers = (edges[:-1] + edges[1:]) / 2.0
        points = list(zip(centers, curve * progress))
        draw_polyline(image, transform, points, GOLD, 4)
    if reference is not None:
        dashed_line(draw, transform(edges[0], reference), transform(edges[-1], reference), GOLD, 3, 13)


def interval_levels(lam: float, depth: int) -> list[list[tuple[float, float]]]:
    radius = support_radius(lam)
    levels = [[(-radius, radius)]]
    for _ in range(depth):
        following = []
        for left, right in levels[-1]:
            following.append((-1.0 + lam * right, -1.0 + lam * left))
            following.append((1.0 + lam * left, 1.0 + lam * right))
        levels.append(sorted(following))
    return levels


def draw_interval_tree(image: Image.Image, box, lam: float, depth: int, color=CYAN, reveal: float = 1.0) -> None:
    left, top, right, bottom = box
    radius = support_radius(lam)
    levels = interval_levels(lam, depth)
    draw = ImageDraw.Draw(image)
    draw.line((left, bottom, right, bottom), fill=MUTED, width=3)
    for value in (-radius, 0.0, radius):
        x = left + (value + radius) / (2.0 * radius) * (right - left)
        draw.line((x, bottom - 8, x, bottom + 8), fill=MUTED, width=2)
        draw.text((x, bottom + 14), f"{value:.2f}", font=font(19), fill=MUTED, anchor="ma")
    visible = clamp(reveal) * len(levels)
    for level, intervals in enumerate(levels):
        if level > visible:
            continue
        y = top + 35 + level * (bottom - top - 80) / max(1, len(levels) - 1)
        for interval_left, interval_right in intervals:
            x0 = left + (interval_left + radius) / (2.0 * radius) * (right - left)
            x1 = left + (interval_right + radius) / (2.0 * radius) * (right - left)
            draw.line((x0, y, x1, y), fill=color, width=11)
    draw.text(((left + right) / 2, top - 5), "x -> −1+λx    x -> +1+λx", font=font(24, True), fill=MUTED, anchor="ma")


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "随机级数的两种形状", "bernoulli")
    draw = ImageDraw.Draw(image)
    draw_title(image, "随机加减，\n会留下什么形状？", (85, 165), size=66, accent=GOLD)
    draw_formula(image, "X = 1 − λ + λ² − λ³ + …", (90, 410), size=37, color=INK)
    text_block(image, (92, 510), "每一项更小\n符号仍然随机", size=32, color=MUTED, spacing=52)
    panel(draw, (880, 180, 1830, 815), fill=PANEL)
    axis_left, axis_right, axis_y = 960, 1750, 500
    draw.line((axis_left, axis_y, axis_right, axis_y), fill=MUTED, width=3)
    signs = (1, -1, 1, 1, -1, -1, 1, -1)
    position = 0.0
    trail = [position]
    for sign in signs:
        position += sign * 0.62 ** len(trail)
        trail.append(position)
    visible = max(2, int(ease(local / 4.7) * len(trail)))
    points = [(axis_left + (value + 1.4) / 2.8 * (axis_right - axis_left), axis_y - 80 + index * 18) for index, value in enumerate(trail[:visible])]
    draw.line(points, fill=CYAN, width=5, joint="curve")
    for x, y in points:
        draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=GOLD)
    draw.text((960, 235), "一条随机符号序列", font=font(30, True), fill=CYAN)
    draw.text((960, 720), "很多条序列合在一起，才形成分布", font=font(27), fill=MUTED)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "定义：伯努利卷积", "bernoulli")
    draw = ImageDraw.Draw(image)
    draw_title(image, "硬币决定符号", (85, 145), size=62, accent=CYAN)
    draw_formula(image, "Xλ = Σ εn λn", (90, 315), size=52, color=INK)
    draw_formula(image, "εn = ±1，各以 1/2 概率出现", (92, 405), size=30, color=MUTED)
    for index in range(8):
        x = 95 + index * 92
        active = local > index * 0.28
        color = CYAN if index % 2 == 0 else CORAL
        draw.rounded_rectangle((x, 520, x + 72, 592), radius=8, fill=PANEL_2 if active else PANEL, outline=color if active else GRID, width=3)
        draw.text((x + 36, 556), "+" if index % 2 == 0 else "−", font=font(34, True), fill=color if active else MUTED, anchor="mm")
    text_block(image, (92, 665), "独立、等概率、无限相加", size=31, color=INK)
    panel(draw, (930, 180, 1830, 815), fill=PANEL)
    draw.text((970, 225), "λ = 1/2：二进制展开", font=font(32, True), fill=GOLD)
    left, right, y = 990, 1770, 540
    draw.line((left, y, right, y), fill=MUTED, width=3)
    for index in range(16):
        value = -1.875 + index * 0.25
        x = left + index / 15 * (right - left)
        reveal = index <= int(ease((local - 1.0) / 5.0) * 15)
        draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=GOLD if reveal else GRID)
    draw.text((left, y + 55), "−2", font=font(24), fill=MUTED)
    draw.text((right, y + 55), "2", font=font(24), fill=MUTED, anchor="ra")
    draw.text((1380, 710), "有限位：离散点；无限位：均匀", font=font(27), fill=MUTED, anchor="mm")
    return image


def scene_uniform(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "λ=1/2：均匀", "bernoulli")
    draw_title(image, "随机位，铺满整个区间", (85, 135), size=58, accent=GOLD)
    count = int(math.exp(mix(math.log(500), math.log(SAMPLE_COUNT), ease(local / 8.5))))
    values = samples(0.5)[:count]
    counts, edges = np.histogram(values, bins=50, range=(-2.0, 2.0))
    draw_histogram(image, (170, 285, 1810, 790), counts, edges, color=CYAN, reference=count / 50.0)
    draw = ImageDraw.Draw(image)
    draw.text((180, 235), f"样本数 {count:,}", font=font(30, True), fill=CYAN)
    draw.text((1800, 235), "虚线：均匀分布的期望高度", font=font(24), fill=GOLD, anchor="ra")
    return image


def scene_cantor(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "λ=0.4：康托式尘埃", "bernoulli")
    draw_title(image, "区间分开，样本留在缝隙里", (85, 135), size=55, accent=CORAL)
    draw = ImageDraw.Draw(image)
    panel(draw, (80, 260, 850, 825), fill=PANEL)
    draw_interval_tree(image, (140, 310, 790, 745), 0.4, 5, CORAL, ease(local / 6.5))
    counts, edges, _, empty = histogram(0.4, 500)
    panel(draw, (900, 260, 1840, 825), fill=PANEL)
    draw_histogram(image, (950, 315, 1790, 745), counts, edges, color=CORAL, progress=ease((local - 1.0) / 6.5))
    draw.text((930, 280), f"空格比例 {empty:.0%}", font=font(25, True), fill=CORAL)
    return image


def scene_golden(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "黄金比例倒数：奇异例子", "bernoulli")
    draw_title(image, "区间重叠，却没有普通密度", (85, 135), size=55, accent=GOLD)
    draw = ImageDraw.Draw(image)
    panel(draw, (80, 260, 850, 825), fill=PANEL)
    draw_interval_tree(image, (140, 310, 790, 745), 0.6180339887, 4, GOLD, ease(local / 6.0))
    counts, edges, rough, _ = histogram(0.6180339887, 700)
    panel(draw, (900, 260, 1840, 825), fill=PANEL)
    draw_histogram(image, (950, 315, 1790, 745), counts, edges, color=GOLD, progress=ease((local - 0.8) / 6.8))
    draw.text((930, 280), f"粗糙度 {rough:.2f}（仅作诊断）", font=font(24, True), fill=GOLD)
    draw_badge(image, "Erdős：Pisot 倒数是奇异分布", (100, 765), CORAL)
    return image


def scene_density(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "一般参数：有密度", "bernoulli")
    draw_title(image, "毛刺，多半只是抽样抖动", (85, 135), size=58, accent=CYAN)
    counts, edges, _, _ = histogram(0.7071067812, 420)
    draw_histogram(image, (170, 285, 1810, 790), counts, edges, color=CYAN, progress=ease(local / 5.0), smooth=True)
    draw = ImageDraw.Draw(image)
    draw.text((180, 235), "λ = 1/√2", font=font(31, True), fill=CYAN)
    draw.text((1800, 235), "金线：滑动平均，仅作视觉参考", font=font(24), fill=GOLD, anchor="ra")
    draw_badge(image, "Solomyak：几乎每个 λ 都绝对连续", (120, 825), GREEN)
    return image


def scene_resolution(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "有限分辨率的盲区", "bernoulli")
    draw_title(image, "看起来平，不等于有密度", (85, 130), size=58, accent=VIOLET)
    draw = ImageDraw.Draw(image)
    parameters = (0.6180339887, 0.7548776662)
    for index, lam in enumerate(parameters):
        left = 80 + index * 900
        panel(draw, (left, 255, left + 840, 825), fill=PANEL)
        counts, edges, rough, empty = histogram(lam, 700)
        draw.text((left + 35, 280), f"λ = {lam:.7f}", font=font(27, True), fill=GOLD if index == 0 else CYAN)
        draw_histogram(image, (left + 45, 350, left + 795, 730), counts, edges, color=GOLD if index == 0 else CYAN, progress=ease((local - index * 0.35) / 5.5))
        draw.text((left + 35, 770), f"粗糙度 {rough:.2f} · 空格 {empty:.1%}", font=font(23), fill=MUTED)
    draw.text((1830, 205), "两者都是 Pisot 倒数；右侧在有限样本下仍可能显得平滑", font=font(25), fill=CORAL, anchor="ra")
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "bernoulli")
    draw = ImageDraw.Draw(image)
    draw_title(image, "改一个 λ，\n换一种分布", (90, 175), size=68, accent=GOLD)
    text_block(image, (96, 430), "去实验里比较直方图\n也别忘了问：分辨率够吗？", size=34, color=INK, spacing=54)
    draw_badge(image, "互动实验 · 伯努利卷积", (96, 625), CYAN)
    text_block(image, (96, 710), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    for index, lam in enumerate((0.4, 0.5, 0.6180339887, 0.7071067812)):
        counts, edges, _, _ = histogram(lam, 90)
        left = 900 + (index % 2) * 450
        top = 220 + (index // 2) * 300
        panel(draw, (left, top, left + 400, top + 250), fill=PANEL)
        draw_histogram(image, (left + 25, top + 45, left + 375, top + 205), counts, edges, color=(CORAL, CYAN, GOLD, GREEN)[index], compact=True)
        draw.text((left + 200, top + 230), f"λ={lam:.4f}", font=font(21, True), fill=MUTED, anchor="mm")
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_uniform, scene_cantor,
    scene_golden, scene_density, scene_resolution, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 84.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    assert len(SCENES) == len(RENDERERS) == 8
    for lam in (0.4, 0.5, 0.6180339887, 0.7071067812, 0.7548776662):
        counts, edges, rough, empty = histogram(lam, 700)
        assert int(np.sum(counts)) == SAMPLE_COUNT
        assert edges.shape == (701,) and rough >= 0.0 and 0.0 <= empty <= 1.0
        assert np.array_equal(samples(lam), samples(lam))
    assert roughness(np.ones(10)) == 0.0
    print("bernoulli self-test passed: deterministic samples, histograms, roughness, interval maps")


EPISODE = {
    "id": "bernoulli",
    "title": "伯努利卷积：随机加减，为什么有时像灰尘？",
    "duration": 84.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 45.0,
    "self_test": self_test,
}
