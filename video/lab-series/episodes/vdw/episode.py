#!/usr/bin/env python3
"""Van der Waerden game: an 82-second finite-coloring explainer."""
from __future__ import annotations

from functools import lru_cache
from itertools import product

from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    clamp, compose_frame, draw_badge, draw_formula, draw_grid,
    draw_header, draw_polyline, draw_scatter, draw_title, ease, font,
    new_canvas, panel, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "能躲开同色三项等差数列吗？", "narration": "红蓝两色涂数字，能躲开同色三项等差数列吗？"},
    {"start": 7.0, "end": 17.0, "subtitle": "三项同色即失败。", "narration": "三项等差，就是公差相同；三项同色就失败。"},
    {"start": 17.0, "end": 28.0, "subtitle": "N=8：安全染色存在。", "narration": "八个数字可以。红红蓝蓝红红蓝蓝，逐个公差检查，也找不到同色的三项等差数列。"},
    {"start": 28.0, "end": 39.0, "subtitle": "512 种染色，0 种安全。", "narration": "九个数共五百一十二种染色，没有一种安全；所以二色三项的门槛是九。"},
    {"start": 39.0, "end": 50.0, "subtitle": "门槛随长度急剧增大。", "narration": "长度四、五、六时，门槛是三十五、一百七十八、一千一百三十二。"},
    {"start": 50.0, "end": 61.0, "subtitle": "找到不等于搜尽，超时不等于无解。", "narration": "回溯找到一种，就证明存在；搜尽才证明不存在，超时不算。"},
    {"start": 61.0, "end": 72.0, "subtitle": "趋势不是定理。", "narration": "四个数据点很惊人，却证明不了超指数增长；趋势不是定理。"},
    {"start": 72.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：范德瓦尔登游戏", "narration": "打开范德瓦尔登游戏，自己涂一遍，再让电脑替你找出安全染色。"},
]


RED = (246, 82, 96)
BLUE_TILE = (62, 132, 235)
GREEN_TILE = (54, 178, 116)
PALETTE = (RED, BLUE_TILE, GREEN_TILE)


def monochromatic_aps(colors: tuple[int, ...] | list[int], n: int, k: int = 3) -> list[tuple[int, int]]:
    found = []
    for start in range(1, n + 1):
        for difference in range(1, n + 1):
            if start + (k - 1) * difference > n:
                continue
            values = [colors[start + index * difference] for index in range(k)]
            if len(set(values)) == 1:
                found.append((start, difference))
    return found


@lru_cache(maxsize=4)
def all_colorings(n: int, r: int = 2) -> tuple[tuple[int, ...], ...]:
    return tuple(product(range(r), repeat=n))


@lru_cache(maxsize=8)
def brute_count(n: int, k: int = 3, r: int = 2) -> tuple[int, int]:
    valid = 0
    for coloring in all_colorings(n, r):
        padded = (0,) + coloring
        if not monochromatic_aps(padded, n, k):
            valid += 1
    return len(all_colorings(n, r)), valid


@lru_cache(maxsize=8)
def solve(n: int, k: int = 3, r: int = 2) -> tuple[str, tuple[int, ...], int]:
    colors = [0] * (n + 1)
    nodes = 0

    def ok(position: int) -> bool:
        color = colors[position]
        for difference in range(1, position + 1):
            if position - (k - 1) * difference < 1:
                continue
            if all(colors[position - index * difference] == color for index in range(1, k)):
                return False
        return True

    def visit(position: int, used: int) -> bool:
        nonlocal nodes
        nodes += 1
        if position > n:
            return True
        limit = min(used, r - 1)
        for color in range(limit + 1):
            colors[position] = color
            if ok(position) and visit(position + 1, max(used, color + 1)):
                return True
        return False

    found = visit(1, 0)
    return ("found" if found else "none", tuple(colors), nodes)


def draw_tiles(image: Image.Image, colors: tuple[int, ...] | list[int], box, arcs: list[tuple[int, int]] | None = None, reveal: float = 1.0) -> None:
    left, top, right, bottom = box
    n = len(colors)
    cell = (right - left) / n
    draw = ImageDraw.Draw(image)
    visible = int(clamp(reveal) * n + 0.999)
    for start, difference in arcs or []:
        first = start - 1
        last = first + 2 * difference
        center = left + (first + last + 1) * cell / 2.0
        span = (last - first + 1) * cell
        arc_height = min(90.0, span * 0.18)
        color = PALETTE[colors[start - 1]] if len({colors[start - 1 + index * difference] for index in range(3)}) == 1 else GRID
        draw.arc((center - span / 2.0, top - 12 - arc_height, center + span / 2.0, top + 72), 180, 360, fill=color, width=5)
    for index, color_index in enumerate(colors):
        if index >= visible:
            continue
        x0 = left + index * cell + 4
        x1 = left + (index + 1) * cell - 4
        draw.rounded_rectangle((x0, top, x1, bottom), radius=8, fill=PALETTE[color_index], outline=INK, width=2)
        draw.text(((x0 + x1) / 2.0, (top + bottom) / 2.0), str(index + 1), font=font(34, True), fill=INK, anchor="mm")


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题：有限染色", "vdw")
    draw_title(image, "颜色只有两种，\n能躲多久？", (85, 150), size=66, accent=GOLD)
    text_block(image, (92, 405), "同色、等间距、三项\n同时出现就失败", size=33, color=MUTED, spacing=54)
    draw_badge(image, "W2(3) = ?", (92, 640), CORAL)
    colors = (0, 1, 0, 1, 0, 1, 0, 1, 0)
    panel(ImageDraw.Draw(image), (760, 260, 1840, 760), fill=PANEL)
    draw_tiles(image, colors, (800, 410, 1800, 540), arcs=[(1, 4)], reveal=ease(local / 3.0))
    draw = ImageDraw.Draw(image)
    draw.text((1300, 315), "1、5、9：同色三项等差数列", font=font(29, True), fill=CORAL, anchor="mm")
    draw.text((1300, 650), "换一种涂法，能避免吗？", font=font(30), fill=INK, anchor="mm")
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "规则：等差数列", "vdw")
    draw = ImageDraw.Draw(image)
    draw_title(image, "等间距，而且同色", (85, 140), size=60, accent=CYAN)
    draw_formula(image, "a,  a+d,  a+2d", (90, 320), size=50, color=INK)
    text_block(image, (92, 425), "d 是公差\n三项颜色全部相同 => 失败", size=31, color=MUTED, spacing=54)
    panel(draw, (930, 210, 1830, 790), fill=PANEL)
    centers = (1060, 1380, 1700)
    values = (2, 5, 8)
    for index, (center, value) in enumerate(zip(centers, values)):
        active = local > 0.5 + index * 0.8
        draw.rounded_rectangle((center - 100, 390, center + 100, 550), radius=8, fill=RED if active else PANEL_2, outline=INK if active else GRID, width=3)
        draw.text((center, 470), str(value), font=font(54, True), fill=INK if active else MUTED, anchor="mm")
        if index < 2:
            draw.text((center + 160, 470), "+3", font=font(34, True), fill=GOLD, anchor="mm")
    draw.arc((1060, 300, 1700, 500), 180, 360, fill=RED, width=6)
    draw.text((1380, 650), "三项同色：失败", font=font(34, True), fill=RED, anchor="mm")
    return image


def scene_safe_eight(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "N=8：存在安全染色", "vdw")
    draw_title(image, "红红蓝蓝，重复一次", (85, 135), size=58, accent=GREEN)
    colors = (0, 0, 1, 1, 0, 0, 1, 1)
    aps = [(start, difference) for start in range(1, 9) for difference in range(1, 9) if start + 2 * difference <= 8]
    reveal_aps = int(clamp((local - 0.8) / 5.0) * len(aps))
    panel(ImageDraw.Draw(image), (90, 300, 1830, 720), fill=PANEL)
    draw_tiles(image, colors, (160, 455, 1760, 595), arcs=aps[:reveal_aps], reveal=ease(local / 2.0))
    draw = ImageDraw.Draw(image)
    draw.text((960, 350), "逐公差检查：d = 1, 2, 3, 4", font=font(29), fill=MUTED, anchor="mm")
    if local > 5.4:
        draw_badge(image, "单色三项等差数列：0 个", (665, 755), GREEN)
    return image


def scene_nine(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "N=9：穷举所有染色", "vdw")
    draw_title(image, "加到九，全部失败", (85, 130), size=60, accent=CORAL)
    total, valid = brute_count(9, 3, 2)
    draw = ImageDraw.Draw(image)
    panel(draw, (80, 255, 1830, 505), fill=PANEL)
    draw_tiles(image, (0, 1, 0, 1, 0, 1, 0, 1, 0), (140, 365, 1770, 465), arcs=[(1, 4)], reveal=1.0)
    panel(draw, (80, 545, 1160, 850), fill=PANEL)
    draw.text((115, 570), "512 种染色总览", font=font(28, True), fill=INK)
    colorings = all_colorings(9, 2)
    reveal = int(ease((local - 0.5) / 5.8) * len(colorings))
    for index, coloring in enumerate(colorings[:reveal]):
        row, column = divmod(index, 32)
        x = 115 + column * 31
        y = 630 + row * 12
        color = PALETTE[coloring[0]]
        draw.rectangle((x, y, x + 26, y + 8), fill=color)
    draw.text((115, 825), "每小条代表一种完整染色", font=font(20), fill=MUTED)
    panel(draw, (1200, 545, 1830, 850), fill=PANEL)
    draw.text((1515, 600), "安全染色数", font=font(29), fill=MUTED, anchor="mm")
    draw.text((1515, 710), str(valid), font=font(104, True), fill=CORAL, anchor="mm")
    draw.text((1515, 805), f"总数 {total}", font=font(24), fill=MUTED, anchor="mm")
    return image


def scene_parameters(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "参数：长度与颜色数", "vdw")
    draw_title(image, "每加一项，门槛跳一大截", (85, 135), size=56, accent=GOLD)
    draw = ImageDraw.Draw(image)
    values = ((3, 9), (4, 35), (5, 178), (6, 1132))
    for index, (k, value) in enumerate(values):
        left = 85 + index * 435
        active = local > index * 0.65
        panel(draw, (left, 300, left + 390, 700), fill=PANEL)
        draw.text((left + 195, 350), f"k = {k}", font=font(31, True), fill=CYAN, anchor="mm")
        draw.text((left + 195, 500), str(value), font=font(64 if value < 1000 else 56, True), fill=GOLD if active else MUTED, anchor="mm")
        draw.text((left + 195, 620), f"W2({k})", font=font(27), fill=MUTED, anchor="mm")
        if index > 0:
            ratio = value / values[index - 1][1]
            draw.text((left - 20, 760), f"×{ratio:.1f}", font=font(27, True), fill=CORAL, anchor="mm")
    draw_badge(image, "W4(3) = 76", (780, 790), VIOLET)
    return image


def scene_search(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "计算：回溯搜索", "vdw")
    draw_title(image, "三种结束，含义不同", (85, 135), size=58, accent=CYAN)
    draw = ImageDraw.Draw(image)
    states = (("找到", "存在一种安全染色", GREEN), ("搜尽", "所有分支都失败", CORAL), ("超时", "没有搜完，不能结论", GOLD))
    for index, (title, description, color) in enumerate(states):
        left = 80 + index * 600
        panel(draw, (left, 285, left + 550, 820), fill=PANEL)
        draw.text((left + 275, 345), title, font=font(43, True), fill=color, anchor="mm")
        root = (left + 275, 450)
        draw.ellipse((root[0] - 12, root[1] - 12, root[0] + 12, root[1] + 12), fill=INK)
        for branch in range(3):
            end = (left + 100 + branch * 175, 590)
            draw.line((root, end), fill=GRID, width=4)
            draw.ellipse((end[0] - 10, end[1] - 10, end[0] + 10, end[1] + 10), fill=color if branch == index % 3 else GRID)
            if branch == 0:
                draw.line((end, (end[0] - 45, 690)), fill=GRID, width=3)
                draw.line((end, (end[0] + 45, 690)), fill=GRID, width=3)
        draw.text((left + 275, 760), description, font=font(25), fill=MUTED, anchor="mm")
    draw.text((1830, 220), "时间限制是算法限制，不是数学定理", font=font(26), fill=CORAL, anchor="ra")
    return image


def scene_growth(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "开放问题：增长有多快", "vdw")
    draw_title(image, "四个点，方向很清楚", (85, 135), size=58, accent=VIOLET)
    transform = draw_grid(image, (220, 285, 1740, 780), (2.5, 6.5), (0.0, 1200.0), nx=4, ny=5, xlabel="等差长度 k", ylabel="W2(k)", label_size=23)
    points = [(3.0, 9.0), (4.0, 35.0), (5.0, 178.0), (6.0, 1132.0)]
    progress = ease(local / 5.0)
    draw_polyline(image, transform, points, GOLD, 5, progress)
    visible = max(1, int(progress * 4 + 0.999))
    draw_scatter(image, transform, points[:visible], color=CYAN, radius=10)
    draw = ImageDraw.Draw(image)
    for k, value in points[:visible]:
        x, y = transform(k, value)
        draw.text((x, y - 28), str(int(value)), font=font(25, True), fill=INK, anchor="mb")
    if local > 4.0:
        draw.text((1680, 360), "比每个指数都快？", font=font(35, True), fill=CORAL, anchor="ra")
        draw.text((1680, 420), "有限数据不能回答", font=font(28), fill=MUTED, anchor="ra")
    draw_badge(image, "实验演示不代替证明", (90, 825), CORAL)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "vdw")
    draw = ImageDraw.Draw(image)
    draw_title(image, "你来找一种\n躲得掉的涂法", (90, 175), size=66, accent=GOLD)
    text_block(image, (96, 430), "先手动涂\n再让电脑回溯搜索", size=35, color=INK, spacing=56)
    draw_badge(image, "互动实验 · 范德瓦尔登游戏", (96, 625), CYAN)
    text_block(image, (96, 710), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    colors = (0, 0, 1, 1, 0, 0, 1, 1)
    panel(draw, (900, 260, 1830, 780), fill=PANEL)
    draw_tiles(image, colors, (950, 420, 1780, 560), reveal=ease(local / 3.0))
    draw.text((1365, 340), "N=8：安全", font=font(38, True), fill=GREEN, anchor="mm")
    return image


RENDERERS = [
    scene_hook, scene_rule, scene_safe_eight, scene_nine,
    scene_parameters, scene_search, scene_growth, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    assert len(SCENES) == len(RENDERERS) == 8
    assert brute_count(8, 3, 2)[1] > 0
    assert brute_count(9, 3, 2) == (512, 0)
    assert not monochromatic_aps((0,) + (0, 0, 1, 1, 0, 0, 1, 1), 8, 3)
    assert monochromatic_aps((0,) + (0, 1, 0, 1, 0, 1, 0, 1, 0), 9, 3)
    assert solve(8, 3, 2)[0] == "found" and solve(9, 3, 2)[0] == "none"
    print("vdw self-test passed: safe coloring, exhaustive 512 count, backtracking statuses")


EPISODE = {
    "id": "vdw",
    "title": "范德瓦尔登游戏：颜色越多，越躲不开等差数列",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 32.0,
    "self_test": self_test,
}
