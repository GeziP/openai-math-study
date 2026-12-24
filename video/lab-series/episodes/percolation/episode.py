#!/usr/bin/env python3
"""Percolation: an 82-second custom animation of clusters and criticality."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BG, BLUE, CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2,
    FONTS, VIOLET, arrow, clamp, compose_frame, dashed_line, draw_badge,
    draw_counter, draw_formula, draw_grid, draw_header, draw_polyline, draw_scatter,
    draw_slider, draw_title, ease, font, mix, new_canvas, panel, text_block,
)


SEED = 8128
DURATION = 82.0

SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "随机通道，何时突然贯穿整张网？", "narration": "一条条随机通道，什么时候会让水突然贯穿整张网？"},
    {"start": 7.0, "end": 17.0, "subtitle": "每条边独立开放，连成一个个连通团。", "narration": "把方格网的每条边独立以概率 p 打开。连在一起的开放边和节点，组成一个连通团。"},
    {"start": 17.0, "end": 29.0, "subtitle": "同一张底图，p 越大，小团不断合并。", "narration": "p 很小时，水路碎成小团。p 变大，小团不断合并；同一张底图上，已打开的边不会消失。"},
    {"start": 29.0, "end": 41.0, "subtitle": "最大团膨胀，还可能横跨左右边界。", "narration": "看最大连通团。它开始增长缓慢，接近临界值时却突然膨胀，还可能同时接触左右边界。"},
    {"start": 41.0, "end": 53.0, "subtitle": "图越大，贯穿概率曲线越陡；p_c=1/2。", "narration": "把图变大，横向贯通的概率曲线越来越陡。二维方格网的边渗流，临界概率严格等于二分之一。"},
    {"start": 53.0, "end": 65.0, "subtitle": "临界点的大团布满空洞，占比缓慢下降。", "narration": "但临界点不等于出现占正比例的无限团。有限图里的大团布满空洞，最大团占比会缓慢下降。"},
    {"start": 65.0, "end": 76.0, "subtitle": "低于临界无无限团，高于临界出现无限团的概率为正。", "narration": "低于临界值，只有有限团；高于临界值，出现无限团的概率为正。这是相变，不是渐变开关。"},
    {"start": 76.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：渗流", "narration": "打开渗流实验，亲手寻找那个突然贯通的瞬间。"},
]


@lru_cache(maxsize=64)
def edge_uniforms(size: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    horizontal = rng.random((size, size - 1))
    vertical = rng.random((size - 1, size))
    return horizontal, vertical


@lru_cache(maxsize=256)
def analyse_grid(size: int, probability: float, seed: int) -> dict:
    horizontal_u, vertical_u = edge_uniforms(size, seed)
    horizontal = horizontal_u < probability
    vertical = vertical_u < probability
    count = size * size
    parent = list(range(count))
    sizes = [1] * count

    def find(node: int) -> int:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(first: int, second: int) -> None:
        first, second = find(first), find(second)
        if first == second:
            return
        if sizes[first] < sizes[second]:
            first, second = second, first
        parent[second] = first
        sizes[first] += sizes[second]

    for y in range(size):
        for x in range(size - 1):
            if horizontal[y, x]:
                union(y * size + x, y * size + x + 1)
    for y in range(size - 1):
        for x in range(size):
            if vertical[y, x]:
                union(y * size + x, (y + 1) * size + x)

    roots = np.array([find(node) for node in range(count)], dtype=np.int32)
    left_roots = {int(roots[y * size]) for y in range(size)}
    spanning_roots = {
        int(roots[y * size + size - 1]) for y in range(size)
        if int(roots[y * size + size - 1]) in left_roots
    }
    largest = max(left_roots | set(map(int, roots)), key=lambda root: sizes[root])
    span_root = max(spanning_roots, key=lambda root: sizes[root]) if spanning_roots else -1
    return {
        "horizontal": horizontal,
        "vertical": vertical,
        "roots": roots,
        "sizes": sizes,
        "largest": largest,
        "span_root": span_root,
        "spans": bool(spanning_roots),
    }


def component_color(root: int, analysis: dict) -> tuple[int, int, int]:
    if root == analysis["span_root"]:
        return GOLD
    if root == analysis["largest"]:
        return CYAN
    if analysis["sizes"][root] == 1:
        return GRID
    palette = (GREEN, VIOLET, BLUE, CORAL, CYAN)
    return palette[root % len(palette)]


def draw_lattice(
    image: Image.Image,
    box: tuple[int, int, int, int],
    size: int,
    probability: float,
    seed: int = SEED,
    reveal: float = 1.0,
    boundary: bool = True,
) -> dict:
    analysis = analyse_grid(size, probability, seed)
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    step_x = (right - left) / max(1, size - 1)
    step_y = (bottom - top) / max(1, size - 1)
    edge_count = 2 * size * (size - 1)
    shown_edges = int(edge_count * clamp(reveal))
    edge_index = 0

    for y in range(size):
        for x in range(size - 1):
            color = GRID
            width = 1
            if analysis["horizontal"][y, x] and edge_index < shown_edges:
                root = int(analysis["roots"][y * size + x])
                color, width = component_color(root, analysis), 3
            draw.line((left + x * step_x, top + y * step_y, left + (x + 1) * step_x, top + y * step_y), fill=color, width=width)
            edge_index += 1
    for y in range(size - 1):
        for x in range(size):
            color = GRID
            width = 1
            if analysis["vertical"][y, x] and edge_index < shown_edges:
                root = int(analysis["roots"][y * size + x])
                color, width = component_color(root, analysis), 3
            draw.line((left + x * step_x, top + y * step_y, left + x * step_x, top + (y + 1) * step_y), fill=color, width=width)
            edge_index += 1

    radius = max(2.0, min(step_x, step_y) * 0.16)
    for y in range(size):
        for x in range(size):
            node = y * size + x
            sx, sy = left + x * step_x, top + y * step_y
            color = component_color(int(analysis["roots"][node]), analysis)
            draw.ellipse((sx - radius, sy - radius, sx + radius, sy + radius), fill=color)
    if boundary:
        draw.line((left, top - 10, left, bottom + 10), fill=GOLD, width=4)
        draw.line((right, top - 10, right, bottom + 10), fill=GOLD, width=4)
    return analysis


@lru_cache(maxsize=3)
def span_curve(size: int) -> tuple[np.ndarray, np.ndarray]:
    probabilities = np.linspace(0.30, 0.70, 21)
    rates = []
    for probability in probabilities:
        hits = 0
        for trial in range(64):
            seed = 20_000 + size * 1_003 + trial * 97
            hits += int(analyse_grid(size, float(probability), seed)["spans"])
        rates.append(hits / 64)
    return probabilities, np.array(rates)


@lru_cache(maxsize=1)
def critical_size_curve() -> tuple[np.ndarray, np.ndarray]:
    sizes = np.array((10, 20, 40, 80), dtype=np.int32)
    values = []
    for size in sizes:
        ratios = []
        for trial in range(24):
            seed = 40_000 + int(size) * 1_009 + trial * 193
            analysis = analyse_grid(int(size), 0.5, seed)
            ratios.append(analysis["sizes"][analysis["largest"]] / (int(size) ** 2))
        values.append(float(np.mean(ratios)))
    return sizes, np.array(values)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "percolation")
    draw = ImageDraw.Draw(image)
    draw_title(image, "小路何时\n连成洪流？", (90, 175), size=74, accent=GOLD)
    probability = mix(0.12, 0.88, ease(local / (duration - 0.5)))
    draw_formula(image, f"p = {probability:.2f}", (95, 420), size=54, color=CYAN)
    draw_slider(image, (95, 535), 610, probability, "每条边开放的概率", f"{probability:.2f}", CYAN)
    panel(draw, (820, 145, 1840, 865), fill=PANEL)
    analysis = draw_lattice(image, (930, 205, 1730, 805), 28, probability)
    state = "左右贯穿" if analysis["spans"] else "仍是分离的水路"
    draw_badge(image, state, (1030, 825), GOLD if analysis["spans"] else MUTED)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "规则", "percolation")
    draw = ImageDraw.Draw(image)
    draw_title(image, "随机打开每条边", (85, 150), size=60, accent=CYAN)
    draw_formula(image, "P(边开放) = p", (90, 300), size=43, color=CYAN)
    text_block(image, (90, 395), "开放边把节点连起来\n形成连通团", size=36, color=INK, spacing=56)
    text_block(image, (90, 565), "彼此独立的边\n同一张底图可单调耦合", size=29, color=MUTED, spacing=46)
    panel(draw, (800, 145, 1840, 865), fill=PANEL)
    reveal = ease((local - 0.4) / 7.5)
    draw_lattice(image, (900, 205, 1740, 825), 9, 0.42, reveal=reveal)
    draw_badge(image, "金色边界：左 → 右", (1070, 830), GOLD)
    return image


def scene_comparison(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "单调耦合", "percolation")
    draw = ImageDraw.Draw(image)
    draw_title(image, "同一组随机数，只改 p", (80, 125), size=56, accent=VIOLET)
    for index, (probability, box, color) in enumerate([
        (0.32, (80, 270, 810, 810), GREEN),
        (0.58, (1080, 270, 1810, 810), GOLD),
    ]):
        draw_formula(image, f"p = {probability:.2f}", (box[0], 205), size=46, color=color)
        analysis = draw_lattice(image, box, 24, probability)
        ratio = analysis["sizes"][analysis["largest"]] / (24 * 24)
        draw.text((box[0], 825), f"最大团占比 {ratio:.1%}", font=font(30, True), fill=color)
    arrow(draw, (875, 535), (1025, 535), MUTED, 5, 18)
    draw.text((950, 475), "p 增大", font=font(27, True), fill=MUTED, anchor="mm")
    if local > 5.0:
        draw_badge(image, "已开放的边不会关闭", (735, 160), CYAN)
    return image


def scene_anatomy(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "连通团解剖", "percolation")
    draw = ImageDraw.Draw(image)
    draw_title(image, "临界附近，大团出现", (80, 150), size=58, accent=CYAN)
    draw_formula(image, "L = 30,  p = 0.50", (85, 275), size=38, color=INK)
    analysis = draw_lattice(image, (800, 145, 1810, 855), 30, 0.50)
    ratio = analysis["sizes"][analysis["largest"]] / 900
    draw_counter(image, f"{ratio:.0%}", "最大团占比", (85, 390), CYAN)
    legend = [("最大团", CYAN), ("左右贯穿团", GOLD), ("孤立点", GRID), ("其他团", GREEN)]
    for index, (label, color) in enumerate(legend):
        y = 625 + index * 48
        draw.ellipse((90, y + 6, 112, y + 28), fill=color)
        draw.text((130, y), label, font=FONTS["body"], fill=MUTED)
    if local > 4.0:
        pulse = 0.5 + 0.5 * math.sin(local * 4.0)
        color = tuple(int(mix(a, b, pulse)) for a, b in zip(GOLD, INK))
        draw_badge(image, "贯穿：是" if analysis["spans"] else "贯穿：否", (85, 825), color)
    return image


def scene_curves(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "有限尺寸相变", "percolation")
    draw = ImageDraw.Draw(image)
    draw_title(image, "图越大，转折越陡", (75, 125), size=58, accent=GOLD)
    transform = draw_grid(image, (150, 260, 1810, 790), (0.30, 0.70), (0.0, 1.0), nx=4, ny=4, xlabel="开放概率 p", ylabel="左右贯穿概率")
    dashed_line(draw, transform(0.5, 0.0), transform(0.5, 1.0), GOLD, 3, 13)
    progress = ease((local - 0.4) / 8.7)
    for size, color in [(10, GREEN), (30, CYAN), (50, VIOLET)]:
        probabilities, rates = span_curve(size)
        draw_polyline(image, transform, zip(probabilities, rates), color, 5, progress)
    for index, (size, color) in enumerate(((10, GREEN), (30, CYAN), (50, VIOLET))):
        draw_badge(image, f"L={size}", (150 + index * 150, 185), color)
    draw_badge(image, "p_c = 1/2（严格结果）", (1390, 185), GOLD)
    draw.text((150, 835), "每个点：64 次固定种子试验", font=FONTS["small"], fill=MUTED)
    return image


def scene_critical_size(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "临界点有限尺寸", "percolation")
    draw = ImageDraw.Draw(image)
    draw_title(image, "大，不等于占满", (75, 125), size=58, accent=VIOLET)
    sizes, ratios = critical_size_curve()
    transform = draw_grid(
        image, (150, 300, 1010, 790), (8, 100), (0.0, 0.8), nx=4, ny=4,
        xlabel="图的边长 L（对数刻度）", ylabel="最大团占比", xlog=True,
        xticks=(10, 20, 40, 80), xformat=lambda value: f"{value:g}",
    )
    progress = ease((local - 0.3) / 8.0)
    draw_polyline(image, transform, zip(sizes, ratios), VIOLET, 6, progress)
    visible = max(1, int(math.ceil(len(sizes) * progress)))
    draw_scatter(image, transform, list(zip(sizes[:visible], ratios[:visible])), color=GOLD, radius=8)
    for index, size in enumerate((10, 20, 40)):
        x = 1120 + index * 225
        panel(draw, (x, 260, x + 190, 610), fill=PANEL)
        example = draw_lattice(image, (x + 15, 285, x + 175, 445), size, 0.5, seed=50_000 + size)
        example_ratio = example["sizes"][example["largest"]] / (size * size)
        draw.text((x + 95, 485), f"L={size}", font=font(26, True), fill=MUTED, anchor="ma")
        draw.text((x + 95, 535), f"{example_ratio:.2f}", font=font(34, True), fill=VIOLET, anchor="ma")
    draw_badge(image, "有限样本趋势 ≠ 临界指数证明", (1120, 675), CORAL)
    return image


def scene_theta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "无限格点", "percolation")
    draw = ImageDraw.Draw(image)
    draw_title(image, "相变：无限团出现", (75, 130), size=58, accent=CYAN)
    transform = draw_grid(image, (140, 280, 1120, 760), (0.2, 0.8), (0.0, 1.0), nx=6, ny=4, xlabel="p", ylabel="θ(p)")
    draw_polyline(image, transform, [(0.2, 0.0), (0.5, 0.0)], GREEN, 7)
    branch = [(0.505, 0.03), (0.53, 0.20), (0.58, 0.48), (0.65, 0.72), (0.8, 0.88)]
    reveal = ease((local - 1.0) / 5.0)
    draw_polyline(image, transform, branch, CYAN, 7, reveal)
    dashed_line(draw, transform(0.5, 0.0), transform(0.5, 0.9), GOLD, 4, 14)
    draw.text((*transform(0.5, 0.95),), "1/2", font=font(32, True), fill=GOLD, anchor="mm")
    cards = [
        ("p < 1/2", "θ(p) = 0", "只有有限团", GREEN),
        ("p = 1/2", "θ(p) = 0", "临界点仍无无限团", GOLD),
        ("p > 1/2", "θ(p) > 0", "无限团以正概率出现", CYAN),
    ]
    active = min(2, int(max(0.0, local - 2.0) / 2.4))
    for index, (label, formula, note, color) in enumerate(cards):
        x = 1210
        y = 235 + index * 190
        outline = color if index <= active else GRID
        panel(draw, (x, y, 1830, y + 155), fill=PANEL, outline=outline)
        draw.text((x + 28, y + 22), label, font=font(30, True), fill=color)
        draw.text((x + 28, y + 70), formula, font=font(38, True), fill=INK)
        draw.text((x + 28, y + 120), note, font=font(23), fill=MUTED)
    draw_badge(image, "有限图贯穿 ≠ 无限图证明", (140, 820), CORAL)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "percolation")
    draw = ImageDraw.Draw(image)
    probability = 0.46 + 0.12 * math.sin(local * 0.8)
    draw_lattice(image, (930, 150, 1810, 850), 30, probability)
    panel(draw, (70, 150, 820, 850), fill=(10, 17, 29), outline=GRID)
    draw_title(image, "找到那个\n突然贯通的瞬间", (115, 215), size=62, accent=GOLD)
    text_block(image, (120, 455), "拖动 p，观察连通团合并", size=36, color=INK, bold=True)
    draw_badge(image, "互动实验 · 渗流", (120, 555), CYAN)
    text_block(image, (120, 650), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (120, 705), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_comparison, scene_anatomy,
    scene_curves, scene_critical_size, scene_theta, scene_cta,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, DURATION, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


EPISODE = {
    "id": "percolation",
    "title": "渗流：小路何时连成洪流？",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 34.0,
}
