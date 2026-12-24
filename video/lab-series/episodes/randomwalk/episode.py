#!/usr/bin/env python3
"""Random walk: an 82-second animation of displacement scales."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BLUE, CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2,
    VIOLET, arrow, clamp, compose_frame, dashed_line, draw_badge,
    draw_formula, draw_grid, draw_header, draw_polyline, draw_scatter,
    draw_title, ease, font, new_canvas, panel, seeded_rng, text_block,
)


SEED = 20261223
STEPS = np.array(((1, 0), (-1, 0), (0, 1), (0, -1)), dtype=np.int64)
DIRECTION_LABELS = ("东", "西", "北", "南")

SCENES = [
    {"start": 0.0, "end": 8.0, "subtitle": "随机游走：乱走，也能预测？", "narration": "每步都随机，走很多步会走多远？随机里藏着稳定的尺度。"},
    {"start": 8.0, "end": 19.0, "subtitle": "每步等概率走一格，E[|S_n|²]=n。", "narration": "每次等概率向上、下、左、右走一格。方向独立，距离平方的平均值每步增加一。"},
    {"start": 19.0, "end": 32.0, "subtitle": "单条路径会波动，整体呈现 √n 尺度。", "narration": "单条路径可能绕回原点，也可能冲得很远。把许多路径放在一起，终点却逐渐铺成以根号n为尺度的圆盘。"},
    {"start": 32.0, "end": 45.0, "subtitle": "双对数图上的斜率约为 1/2。", "narration": "如果横轴和纵轴都取对数，距离正比于n的几分之一次幂，就会变成直线。普通随机游走的斜率是二分之一。"},
    {"start": 45.0, "end": 59.0, "subtitle": "自回避行走通常伸得更远。", "narration": "加一条规则：不许踩回走过的格子。自回避行走被空间挤开，通常伸得更远；二维理论预言距离约n的四分之三次方。"},
    {"start": 59.0, "end": 71.0, "subtitle": "有限步数能比较快慢，不能证明速度为零。", "narration": "先固定路口方向，再让行人出发。陷阱会拖慢脚步；有限步数能比较快慢，却不能证明长期速度为零。"},
    {"start": 71.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：随机游走", "narration": "打开随机游走互动实验，换规则、改步数，亲手看看随机如何积累成尺度。"},
]


def path_from_directions(directions) -> np.ndarray:
    return np.vstack((np.zeros((1, 2), dtype=np.int64), np.cumsum(STEPS[list(directions)], axis=0)))


@lru_cache(maxsize=1)
def hero_path() -> np.ndarray:
    rng = seeded_rng(SEED + 1)
    return path_from_directions(rng.integers(0, 4, 150))


@lru_cache(maxsize=1)
def ensemble() -> np.ndarray:
    rng = seeded_rng(SEED + 2)
    directions = rng.integers(0, 4, size=(96, 128))
    steps = STEPS[directions]
    paths = np.concatenate((np.zeros((96, 1, 2), dtype=np.int64), np.cumsum(steps, axis=1)), axis=1)
    return paths


@lru_cache(maxsize=1)
def measurements() -> tuple[np.ndarray, np.ndarray, float]:
    rng = seeded_rng(SEED + 3)
    ns = np.array((8, 16, 32, 64, 128, 256), dtype=np.int64)
    values = []
    for n in ns:
        directions = rng.integers(0, 4, size=(600, int(n)))
        endpoints = STEPS[directions].sum(axis=1)
        values.append(float(np.sqrt(np.mean(np.sum(endpoints * endpoints, axis=1)))))
    slope = float(np.polyfit(np.log2(ns), np.log2(values), 1)[0])
    return ns, np.asarray(values), slope


@lru_cache(maxsize=1)
def saw_path() -> np.ndarray:
    rng = seeded_rng(SEED + 4)
    points = [(0, 0)]
    occupied = {(0, 0)}
    while len(points) < 96:
        x, y = points[-1]
        options = [(x + dx, y + dy) for dx, dy in STEPS if (x + int(dx), y + int(dy)) not in occupied]
        if not options:
            break
        point = options[int(rng.integers(len(options)))]
        occupied.add(point)
        points.append(point)
    return np.asarray(points, dtype=np.int64)


def draw_path(draw: ImageDraw.ImageDraw, points, transform, color, width=3, progress=1.0) -> None:
    count = max(2, int(len(points) * clamp(progress)))
    screen = [transform(int(x), int(y)) for x, y in points[:count]]
    draw.line(screen, fill=color, width=width, joint="curve")


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "随机游走", "randomwalk")
    draw_title(image, "乱走，\n也能预测？", (100, 180), accent=CYAN)
    text_block(image, (108, 450), "没有方向偏好\n却有稳定的距离尺度", size=38, color=MUTED, spacing=58)
    draw_formula(image, "R_n  ≈  √n", (108, 650), size=64, color=GOLD)
    points = hero_path()
    transform = draw_grid(image, (930, 165, 1820, 825), (-28, 30), (-25, 25), nx=6, ny=6)
    draw_path(draw := ImageDraw.Draw(image), points, transform, BLUE, 5, ease(local / 6.4))
    count = max(1, int(len(points) * clamp(local / 6.4)))
    x, y = points[min(count, len(points)) - 1]
    sx, sy = transform(int(x), int(y))
    radius = 12 + 5 * math.sin(local * 4.0)
    draw.ellipse((sx - radius, sy - radius, sx + radius, sy + radius), outline=CORAL, width=4)
    draw.ellipse((sx - 5, sy - 5, sx + 5, sy + 5), fill=CORAL)
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "规则与均方位移", "randomwalk")
    draw_title(image, "一步一格，方向独立", (90, 140), size=58, accent=GOLD)
    points = path_from_directions((0, 2, 3, 1))
    transform = draw_grid(image, (760, 245, 1740, 790), (-2, 5), (-3, 3), nx=7, ny=6)
    draw = ImageDraw.Draw(image)
    draw_path(draw, points, transform, GRID, 6)
    step = min(3, int(local / 2.1))
    phase = ease((local - step * 2.1) / 1.2)
    for index in range(step):
        sx, sy = transform(*points[index + 1])
        draw.ellipse((sx - 7, sy - 7, sx + 7, sy + 7), fill=CYAN)
    start = transform(*points[step])
    target = transform(*points[step + 1])
    shown = (start[0] + (target[0] - start[0]) * phase, start[1] + (target[1] - start[1]) * phase)
    arrow(draw, start, shown, GOLD, 7, 18)
    draw.ellipse((shown[0] - 10, shown[1] - 10, shown[0] + 10, shown[1] + 10), fill=INK)
    for index, ((dx, dy), label) in enumerate(zip(STEPS, DIRECTION_LABELS)):
        x = 140 + (index % 2) * 250
        y = 310 + (index // 2) * 165
        active = index == (0, 2, 3, 1)[step]
        draw.rounded_rectangle((x, y, x + 210, y + 120), radius=8, fill=(43, 39, 23) if active else PANEL, outline=GOLD if active else GRID, width=3)
        draw.text((x + 105, y + 44), label, font=font(38, True), fill=GOLD if active else MUTED, anchor="mm")
        draw.text((x + 105, y + 90), "1/4", font=font(24), fill=MUTED, anchor="mm")
    panel(draw, (80, 635, 680, 835), fill=PANEL)
    draw_formula(image, "E[|S_n|²] = n", (120, 675), size=52, color=CYAN)
    draw.text((120, 755), "每一步贡献 1", font=font(28), fill=MUTED)
    return image


def scene_ensemble(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "从一条路径到一团终点", "randomwalk")
    draw_title(image, "随机波动，稳定尺度", (90, 140), size=58, accent=VIOLET)
    transform = draw_grid(image, (170, 250, 1820, 820), (-28, 28), (-28, 28), nx=7, ny=7)
    draw = ImageDraw.Draw(image)
    radius = math.sqrt(128)
    center = transform(0, 0)
    edge = transform(radius, 0)
    px_radius = edge[0] - center[0]
    draw.ellipse((center[0] - px_radius, center[1] - px_radius, center[0] + px_radius, center[1] + px_radius), outline=(83, 103, 128), width=3)
    progress = clamp(local / 8.0)
    colors = (CYAN, BLUE, VIOLET)
    for index, points in enumerate(ensemble()):
        draw_path(draw, points, transform, colors[index % 3], 1, progress)
        if local > 2.0 + index * 0.025:
            sx, sy = transform(*points[-1])
            draw.ellipse((sx - 2, sy - 2, sx + 2, sy + 2), fill=colors[index % 3])
    draw.text((90, 210), "96 条路径 · n = 128", font=font(30, True), fill=INK)
    draw.text((1830, 210), "虚线半径 √128 ≈ 11.3", font=font(28), fill=MUTED, anchor="ra")
    return image


def scene_exponent(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "测量尺度指数", "randomwalk")
    draw_title(image, "把翻倍画成直线", (90, 140), size=58, accent=GOLD)
    ns, values, slope = measurements()
    transform = draw_grid(image, (220, 265, 1740, 790), (2.5, 8.5), (1.0, 6.0), nx=6, ny=5, xlabel="log₂ n", ylabel="log₂ R_n", xticks=(3, 4, 5, 6, 7, 8), yticks=(1, 2, 3, 4, 5, 6))
    xs = np.log2(ns)
    ys = np.log2(values)
    reference = 0.5 * (xs - 3) + ys[0]
    draw_polyline(image, transform, zip(xs, reference), (105, 93, 60), 4, clamp(local / 5.0))
    count = min(len(ns), 1 + int(clamp((local - 1.0) / 7.0) * len(ns)))
    draw_scatter(image, transform, list(zip(xs[:count], ys[:count])), color=CYAN, radius=9)
    draw = ImageDraw.Draw(image)
    draw.text((1430, 305), "参考斜率 1/2", font=font(32, True), fill=GOLD)
    draw.text((1430, 355), f"本次拟合 {slope:.3f}", font=font(28), fill=MUTED)
    draw.text((220, 835), "固定样本 600 × 6；有限数据只显示趋势", font=font(24), fill=MUTED)
    return image


def scene_self_avoiding(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "改变规则：自回避", "randomwalk")
    draw_title(image, "不许回头，空间把路挤开", (90, 140), size=58, accent=CORAL)
    saw = saw_path()
    ordinary = hero_path()[:len(saw)]
    for left, points, color, title in ((90, ordinary, CYAN, "普通游走"), (990, saw, CORAL, "自回避行走")):
        transform = draw_grid(image, (left + 20, 285, left + 820, 780), (-24, 26), (-24, 24), nx=5, ny=5)
        draw_path(draw := ImageDraw.Draw(image), points, transform, color, 4, ease(local / 8.0))
        draw.text((left + 20, 225), title, font=font(34, True), fill=color)
    draw_badge(image, "贪心避让示意：非均匀 SAW 采样", (1110, 190), GOLD)
    draw.text((95, 835), "√96 ≈ 9.8", font=font(30, True), fill=CYAN)
    draw.text((995, 835), "理论尺度 96^(3/4) ≈ 30.4", font=font(30, True), fill=CORAL)
    return image


@lru_cache(maxsize=1)
def rwre_data():
    rng = seeded_rng(SEED + 5)
    size = 16
    weights = np.exp(rng.normal(0.0, 0.85, size=(size, size, 4)))
    weights[:, :, 0] *= 2.0
    probabilities = weights / weights.sum(axis=2, keepdims=True)
    walkers = []
    for _ in range(5):
        x = y = 0
        points = [(x, y)]
        for _ in range(160):
            direction = int(rng.choice(4, p=probabilities[x % size, y % size]))
            dx, dy = STEPS[direction]
            x, y = x + int(dx), y + int(dy)
            points.append((x, y))
        walkers.append(np.asarray(points, dtype=np.int64))
    return probabilities, walkers


def scene_environment(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "随机环境中的随机游走", "randomwalk")
    draw_title(image, "路口先固定，行人再出发", (90, 140), size=58, accent=GREEN)
    probabilities, walkers = rwre_data()
    size = probabilities.shape[0]
    left, top, cell = 170, 270, 34
    draw = ImageDraw.Draw(image)
    for y in range(size):
        for x in range(size):
            east = probabilities[x, y, 0]
            amount = clamp((east - 0.25) / 0.6)
            color = tuple(int(a + (b - a) * amount) for a, b in zip((23, 39, 47), (34, 104, 91)))
            draw.rectangle((left + x * cell, top + y * cell, left + (x + 1) * cell, top + (y + 1) * cell), fill=color)
    colors = (CYAN, GOLD, CORAL, VIOLET, GREEN)
    transform = draw_grid(image, (750, 270, 1790, 800), (-18, 25), (-18, 25), nx=6, ny=6)
    for index, points in enumerate(walkers):
        progress = ease((local - 1.5 - index * 0.2) / 7.5)
        draw_path(draw, points, transform, colors[index], 4, progress)
        count = max(1, int(len(points) * clamp(progress)))
        sx, sy = transform(*points[count - 1])
        draw.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), fill=colors[index])
    draw.text((170, 830), "固定环境：16×16", font=font(26), fill=MUTED)
    draw.text((750, 830), "5 条 160 步示意轨迹", font=font(26), fill=MUTED)
    draw_badge(image, "有限时间 ≠ 零速度证明", (1250, 190), CORAL)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "randomwalk")
    draw = ImageDraw.Draw(image)
    points = hero_path()
    transform = draw_grid(image, (880, 170, 1830, 840), (-28, 30), (-25, 25), nx=5, ny=5)
    draw_path(draw, points, transform, (38, 72, 86), 4, 1.0)
    panel(draw, (70, 150, 790, 850), fill=(10, 17, 29))
    draw_title(image, "随机，\n也有尺度", (120, 220), size=70, accent=GOLD)
    draw_formula(image, "R_n ≈ n^ν", (124, 465), size=58, color=CYAN)
    draw_badge(image, "互动实验 · 随机游走", (124, 575), GREEN)
    text_block(image, (124, 680), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (124, 735), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [scene_hook, scene_rule, scene_ensemble, scene_exponent, scene_self_avoiding, scene_environment, scene_cta]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS)


EPISODE = {
    "id": "randomwalk",
    "title": "随机游走：乱走，为什么只走远 √n？",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 36.0,
}
