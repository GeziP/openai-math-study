#!/usr/bin/env python3
"""First-passage percolation: an 82-second Dijkstra and geodesic animation."""
from __future__ import annotations

import heapq
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BLUE, CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    arrow, clamp, compose_frame, dashed_line, draw_badge, draw_counter,
    draw_formula, draw_grid, draw_header, draw_polyline, draw_scatter, draw_title, ease,
    font, mix, new_canvas, panel, text_block,
)


SEED = 6108
DURATION = 82.0
MAIN_SIZE = 81
MAIN_SOURCE = (40, 40)

SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "随机路费，长出一个怎样的球？", "narration": "如果每条路的通行时间都随机，最快的路会组成什么形状？"},
    {"start": 7.0, "end": 17.0, "subtitle": "Dijkstra 求出到每个路口的最短用时。", "narration": "给每条边独立抽取通行时间。从中心出发，Dijkstra 算法求出到每个路口的最短用时。"},
    {"start": 17.0, "end": 29.0, "subtitle": "B(t) 是粗糙但不断扩大的随机球。", "narration": "把用时不超过 t 的路口染色，就得到一个不断长大的随机球。边界很粗糙，但并非毫无规律。"},
    {"start": 29.0, "end": 41.0, "subtitle": "测地线共享路段，再逐渐分叉。", "narration": "从中心向不同终点画出最快路线，就是测地线。它们会共享一些路段，再逐渐分叉。"},
    {"start": 41.0, "end": 53.0, "subtitle": "原子分布显出菱形直边。", "narration": "换成只取一或三的路费，球会显出菱形直边；指数路费的球则更接近圆形。"},
    {"start": 53.0, "end": 65.0, "subtitle": "有限样本的波动斜率接近 1/3。", "narration": "比较不同距离上的用时波动。有限样本的斜率接近三分之一，而不是独立变量相加的二分之一。"},
    {"start": 65.0, "end": 76.0, "subtitle": "B(t)/t 收敛到固定凸形状。", "narration": "形状定理说，球除以 t 在时间趋于无穷时收敛到固定凸形状。有限网格只能展示直觉。"},
    {"start": 76.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：首次通过渗流", "narration": "打开首次通过渗流实验，换一种路费分布。"},
]


@lru_cache(maxsize=24)
def weight_arrays(size: int, kind: str, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    if kind == "exp":
        right = rng.exponential(1.0, size=(size, size))
        down = rng.exponential(1.0, size=(size, size))
    elif kind == "uniform":
        right = rng.uniform(0.0, 2.0, size=(size, size))
        down = rng.uniform(0.0, 2.0, size=(size, size))
    elif kind == "two":
        right = np.where(rng.random((size, size)) < 0.8, 1.0, 3.0)
        down = np.where(rng.random((size, size)) < 0.8, 1.0, 3.0)
    else:
        raise ValueError(f"Unknown edge-weight distribution: {kind}")
    return right, down


@lru_cache(maxsize=24)
def dijkstra_field(size: int, kind: str, seed: int, source: tuple[int, int]) -> tuple[np.ndarray, np.ndarray]:
    right, down = weight_arrays(size, kind, seed)
    count = size * size
    distance = np.full(count, np.inf, dtype=np.float64)
    previous = np.full(count, -1, dtype=np.int32)
    start = source[1] * size + source[0]
    distance[start] = 0.0
    heap = [(0.0, start)]
    while heap:
        current_distance, node = heapq.heappop(heap)
        if current_distance > distance[node]:
            continue
        x, y = node % size, node // size
        neighbours = []
        if x + 1 < size:
            neighbours.append((node + 1, float(right[y, x])))
        if x > 0:
            neighbours.append((node - 1, float(right[y, x - 1])))
        if y + 1 < size:
            neighbours.append((node + size, float(down[y, x])))
        if y > 0:
            neighbours.append((node - size, float(down[y - 1, x])))
        for neighbour, weight in neighbours:
            candidate = current_distance + weight
            if candidate < distance[neighbour]:
                distance[neighbour] = candidate
                previous[neighbour] = node
                heapq.heappush(heap, (candidate, neighbour))
    return distance, previous


def path_to(previous: np.ndarray, target: int) -> list[int]:
    path = []
    node = target
    while node >= 0:
        path.append(node)
        node = int(previous[node])
    return path[::-1]


def path_cost(path: list[int], size: int, kind: str, seed: int) -> float:
    right, down = weight_arrays(size, kind, seed)
    total = 0.0
    for first, second in zip(path, path[1:]):
        x, y = first % size, first // size
        if second == first + 1:
            total += float(right[y, x])
        elif second == first - 1:
            total += float(right[y, x - 1])
        elif second == first + size:
            total += float(down[y, x])
        elif second == first - size:
            total += float(down[y - 1, x])
        else:
            raise ValueError("Path contains a non-grid edge")
    return total


def arrival_color(fraction: float) -> tuple[int, int, int]:
    fraction = clamp(fraction)
    return tuple(int(mix(first, second, fraction)) for first, second in zip(BLUE, CORAL))


def draw_fpp_map(
    image: Image.Image,
    box: tuple[int, int, int, int],
    size: int,
    distance: np.ndarray,
    previous: np.ndarray,
    time_limit: float,
    paths: tuple[list[int], ...] = (),
    show_tree: bool = False,
    show_frontier: bool = False,
    circle_cells: float | None = None,
) -> dict:
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    cell = min((right - left) / size, (bottom - top) / size)
    origin_x = left + ((right - left) - cell * size) / 2
    origin_y = top + ((bottom - top) - cell * size) / 2
    reached = distance.reshape(size, size) <= time_limit
    count = int(np.count_nonzero(reached))

    for y in range(size):
        for x in range(size):
            node = y * size + x
            if reached[y, x]:
                fraction = float(distance[node] / max(time_limit, 1e-9))
                color = arrival_color(fraction)
                draw.rectangle((origin_x + x * cell + 0.5, origin_y + y * cell + 0.5, origin_x + (x + 1) * cell - 0.5, origin_y + (y + 1) * cell - 0.5), fill=color)
            else:
                draw.rectangle((origin_x + x * cell + 0.5, origin_y + y * cell + 0.5, origin_x + (x + 1) * cell - 0.5, origin_y + (y + 1) * cell - 0.5), fill=PANEL_2, outline=GRID, width=1)

    def centre(node: int) -> tuple[float, float]:
        x, y = node % size, node // size
        return origin_x + (x + 0.5) * cell, origin_y + (y + 0.5) * cell

    if show_tree:
        for node in range(size * size):
            parent = int(previous[node])
            if parent >= 0 and reached[node // size, node % size]:
                draw.line((centre(parent), centre(node)), fill=(38, 91, 104), width=1)
    if show_frontier:
        for y in range(size):
            for x in range(size):
                if not reached[y, x]:
                    continue
                node = y * size + x
                sx, sy = origin_x + x * cell, origin_y + y * cell
                if x + 1 == size or not reached[y, x + 1]:
                    draw.line((sx + cell, sy, sx + cell, sy + cell), fill=GOLD, width=2)
                if x == 0 or not reached[y, x - 1]:
                    draw.line((sx, sy, sx, sy + cell), fill=GOLD, width=2)
                if y + 1 == size or not reached[y + 1, x]:
                    draw.line((sx, sy + cell, sx + cell, sy + cell), fill=GOLD, width=2)
                if y == 0 or not reached[y - 1, x]:
                    draw.line((sx, sy, sx + cell, sy), fill=GOLD, width=2)

    if circle_cells is not None:
        source = int(np.argmin(distance))
        sx, sy = centre(source)
        radius = circle_cells * cell
        draw.ellipse((sx - radius, sy - radius, sx + radius, sy + radius), outline=INK, width=2)

    palette = (INK, GOLD, CYAN, GREEN, VIOLET)
    for index, path in enumerate(paths):
        points = [centre(node) for node in path]
        if len(points) > 1:
            draw.line(points, fill=palette[index % len(palette)], width=3, joint="curve")
        if points:
            x, y = points[-1]
            draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=palette[index % len(palette)])
    source = int(np.argmin(distance))
    sx, sy = centre(source)
    draw.ellipse((sx - 5, sy - 5, sx + 5, sy + 5), fill=INK, outline=GOLD, width=2)
    return {"cell": cell, "origin": (origin_x, origin_y), "count": count, "reached": reached, "centre": centre}


def geodesic_targets(distance: np.ndarray, size: int, time_limit: float, count: int = 14) -> list[int]:
    source = int(np.argmin(distance))
    sx, sy = source % size, source // size
    targets = []
    used = set()
    for index in range(count):
        angle = 2.0 * math.pi * index / count + 0.17
        dx, dy = math.cos(angle), math.sin(angle)
        for radius in range(size, 0, -1):
            x = sx + int(round(dx * radius))
            y = sy + int(round(dy * radius))
            if 0 <= x < size and 0 <= y < size:
                node = y * size + x
                if distance[node] <= time_limit and node not in used:
                    targets.append(node)
                    used.add(node)
                    break
    return targets


@lru_cache(maxsize=1)
def fluctuation_statistics() -> tuple[np.ndarray, np.ndarray, float]:
    size = 129
    source = (64, 64)
    ns = np.array((8, 16, 32, 64), dtype=np.int32)
    samples = np.empty((96, len(ns)), dtype=np.float64)
    for trial in range(96):
        distance, _ = dijkstra_field(size, "exp", 60_000 + trial * 101, source)
        start = source[1] * size + source[0]
        samples[trial] = [distance[start + int(n)] for n in ns]
    deviations = np.std(samples, axis=0, ddof=1)
    slope = float(np.polyfit(np.log2(ns), np.log2(deviations), 1)[0])
    return ns, deviations, slope


def draw_weighted_graph(image: Image.Image, local: float) -> None:
    size = 7
    seed = 7108
    right, down = weight_arrays(size, "exp", seed)
    distance, previous = dijkstra_field(size, "exp", seed, (0, 0))
    target = 2 * size + 3
    shortest = path_to(previous, target)
    alternative = [0, size, 2 * size, 2 * size + 1, 2 * size + 2, 2 * size + 3]
    draw = ImageDraw.Draw(image)
    left, top, step = 890, 240, 112
    reveal = int(clamp(local / 3.0) * (2 * size * (size - 1)))
    edge_index = 0
    for y in range(size):
        for x in range(size - 1):
            start = (left + x * step, top + y * step)
            end = (left + (x + 1) * step, top + y * step)
            color = GRID if edge_index >= reveal else MUTED
            draw.line((start, end), fill=color, width=3)
            if edge_index < reveal:
                draw.text(((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 - 20), f"{right[y, x]:.1f}", font=font(19), fill=MUTED, anchor="mm")
            edge_index += 1
    for y in range(size - 1):
        for x in range(size):
            start = (left + x * step, top + y * step)
            end = (left + x * step, top + (y + 1) * step)
            color = GRID if edge_index >= reveal else MUTED
            draw.line((start, end), fill=color, width=3)
            if edge_index < reveal:
                draw.text(((start[0] + end[0]) / 2 + 22, (start[1] + end[1]) / 2), f"{down[y, x]:.1f}", font=font(19), fill=MUTED, anchor="mm")
            edge_index += 1
    for node in range(size * size):
        x, y = left + (node % size) * step, top + (node // size) * step
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=CYAN if node in (0, target) else PANEL_2, outline=INK, width=2)
    draw.text((left, top - 45), "边权 = 通行时间", font=font(26, True), fill=MUTED)
    path_progress = ease((local - 3.0) / 4.5)
    shown = max(2, int(math.ceil(len(shortest) * path_progress)))
    for path, color, width in [(alternative, CORAL, 3), (shortest[:shown], GOLD, 6)]:
        points = [(left + (node % size) * step, top + (node // size) * step) for node in path]
        draw.line(points, fill=color, width=width, joint="curve")
    shortest_cost = path_cost(shortest, size, "exp", seed)
    alternative_cost = path_cost(alternative, size, "exp", seed)
    draw_badge(image, f"最短 {shortest_cost:.2f}", (905, 845), GOLD)
    draw_badge(image, f"另一条 {alternative_cost:.2f}", (1220, 845), CORAL)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "fpp")
    draw = ImageDraw.Draw(image)
    draw_title(image, "随机路费\n长出一个球", (85, 180), size=68, accent=GOLD)
    distance, previous = dijkstra_field(MAIN_SIZE, "exp", SEED, MAIN_SOURCE)
    time_limit = mix(3.0, 14.0, ease(local / (duration - 0.4)))
    geometry = draw_fpp_map(image, (760, 145, 1830, 865), MAIN_SIZE, distance, previous, time_limit, show_frontier=True)
    draw_formula(image, f"t = {time_limit:4.1f}", (90, 420), size=52, color=CYAN)
    draw_counter(image, geometry["count"], "个路口已到达", (90, 520), CYAN)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "最短路", "fpp")
    draw = ImageDraw.Draw(image)
    draw_title(image, "每条边都有路费", (80, 145), size=58, accent=CYAN)
    draw_formula(image, "T(v) = min [T(u) + w(u,v)]", (85, 275), size=35, color=INK)
    text_block(image, (85, 385), "从中心向外\nDijkstra 逐次确定\n当前最短的到达时间", size=34, color=MUTED, spacing=52)
    draw_badge(image, "边权非负", (85, 690), GREEN)
    draw_weighted_graph(image, local)
    return image


def scene_growth(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "Dijkstra 生长", "fpp")
    draw = ImageDraw.Draw(image)
    draw_title(image, "把“到得了”画出来", (75, 125), size=56, accent=VIOLET)
    distance, previous = dijkstra_field(MAIN_SIZE, "exp", SEED, MAIN_SOURCE)
    time_limit = mix(5.0, 14.0, ease(local / (duration - 0.5)))
    geometry = draw_fpp_map(image, (150, 235, 900, 855), MAIN_SIZE, distance, previous, time_limit, show_tree=True, show_frontier=True)
    draw_formula(image, "B(t) = {v : T(v) ≤ t}", (1030, 250), size=39, color=INK)
    draw_counter(image, f"{time_limit:.1f}", "当前时间 t", (1030, 365), GOLD)
    draw_counter(image, geometry["count"], "可达路口", (1420, 365), CYAN)
    text_block(image, (1030, 585), "蓝：较早到达\n红：较晚到达\n金：当前生长前沿", size=31, color=MUTED, spacing=50)
    return image


def scene_geodesics(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "测地线", "fpp")
    draw = ImageDraw.Draw(image)
    draw_title(image, "最快的路，会分叉", (75, 125), size=56, accent=GOLD)
    distance, previous = dijkstra_field(MAIN_SIZE, "exp", SEED, MAIN_SOURCE)
    time_limit = 14.0
    targets = geodesic_targets(distance, MAIN_SIZE, time_limit, 14)
    visible = max(1, int(math.ceil(len(targets) * ease(local / 8.0))))
    paths = tuple(path_to(previous, target) for target in targets[:visible])
    draw_fpp_map(image, (150, 220, 1210, 855), MAIN_SIZE, distance, previous, time_limit, paths=paths)
    panel(draw, (1270, 245, 1830, 790), fill=PANEL)
    draw_formula(image, "测地线", (1310, 290), size=48, color=GOLD)
    text_block(image, (1310, 390), "两点之间\n通行时间最短的路线", size=31, color=INK, spacing=50)
    draw.text((1310, 575), f"已画 {visible} / {len(targets)} 条", font=font(34, True), fill=CYAN)
    text_block(image, (1310, 650), "固定终点\n固定随机环境", size=25, color=MUTED, spacing=38)
    return image


def scene_distributions(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "换一种路费", "fpp")
    draw = ImageDraw.Draw(image)
    draw_title(image, "分布改变边界", (75, 125), size=56, accent=CYAN)
    states = [("exp", "指数分布", BLUE, (80, 255, 810, 830)), ("two", "P(1)=0.8，P(3)=0.2", GOLD, (1080, 255, 1810, 830))]
    for kind, label, color, box in states:
        distance, previous = dijkstra_field(MAIN_SIZE, kind, SEED, MAIN_SOURCE)
        radius = 10
        time_limit = float(distance[MAIN_SOURCE[1] * MAIN_SIZE + MAIN_SOURCE[0] + radius])
        draw.text((box[0], 225), label, font=font(31, True), fill=color)
        draw_fpp_map(image, box, MAIN_SIZE, distance, previous, time_limit, circle_cells=radius)
    draw_badge(image, "虚线圆只作尺度对照", (720, 170), MUTED)
    return image


def scene_fluctuations(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "KPZ 数值迹象", "fpp")
    draw = ImageDraw.Draw(image)
    draw_title(image, "波动增长，有多快？", (75, 125), size=56, accent=VIOLET)
    ns, deviations, slope = fluctuation_statistics()
    transform = draw_grid(
        image, (165, 275, 1780, 770), (6, 80), (0.5, 8.0), nx=4, ny=4,
        xlabel="沿横轴距离 n（对数刻度）", ylabel="标准差",
        xlog=True, ylog=True, xticks=(8, 16, 32, 64),
        xformat=lambda value: f"{value:g}", yformat=lambda value: f"{value:g}",
    )
    first_x, first_y = float(np.log2(ns[0])), float(np.log2(deviations[0]))
    for exponent, color in [(0.5, CORAL), (1.0 / 3.0, GREEN)]:
        points = [(6.0, 2 ** (first_y + exponent * (6.0 - first_x))), (80.0, 2 ** (first_y + exponent * (80.0 - first_x)))]
        draw_polyline(image, transform, points, color, 3)
    progress = ease((local - 0.5) / 7.5)
    draw_polyline(image, transform, zip(ns, deviations), CYAN, 6, progress)
    visible = max(1, int(math.ceil(len(ns) * progress)))
    draw_scatter(image, transform, list(zip(ns[:visible], deviations[:visible])), color=GOLD, radius=8)
    draw_badge(image, f"96 次固定种子抽样，斜率 {slope:.2f}", (1030, 180), CYAN)
    draw.text((165, 235), "红色参考 1/2：独立变量相加", font=font(24, True), fill=CORAL)
    draw.text((930, 235), "绿色参考 1/3：KPZ 预言", font=font(24, True), fill=GREEN)
    return image


def scene_shape_theorem(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "形状定理", "fpp")
    draw = ImageDraw.Draw(image)
    draw_title(image, "放大以后，留下固定形状", (75, 125), size=54, accent=GOLD)
    distance, previous = dijkstra_field(MAIN_SIZE, "exp", SEED, MAIN_SOURCE)
    progress = ease(local / 7.0)
    for index, time_limit in enumerate((7.0, 14.0)):
        box = (110 + index * 830, 275, 790 + index * 830, 825)
        draw.text((box[0], 220), f"t = {time_limit:.0f}", font=font(34, True), fill=CYAN if index == 0 else GOLD)
        draw_fpp_map(image, box, MAIN_SIZE, distance, previous, time_limit * progress, show_frontier=True)
    draw_formula(image, "B(t) / t  →  U", (660, 845), size=40, color=INK, anchor="ma")
    draw_badge(image, "有限图展示直觉，不证明收敛", (1190, 170), CORAL)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "fpp")
    draw = ImageDraw.Draw(image)
    distance, previous = dijkstra_field(MAIN_SIZE, "exp", SEED, MAIN_SOURCE)
    targets = geodesic_targets(distance, MAIN_SIZE, 14.0, 10)
    paths = tuple(path_to(previous, target) for target in targets)
    draw_fpp_map(image, (900, 150, 1810, 850), MAIN_SIZE, distance, previous, 14.0, paths=paths)
    panel(draw, (70, 150, 810, 850), fill=(10, 17, 29), outline=GRID)
    draw_title(image, "换一种路费\n看看球的边界", (115, 215), size=62, accent=GOLD)
    text_block(image, (120, 455), "指数、均匀，或只取 1 与 3", size=34, color=INK, bold=True)
    draw_badge(image, "互动实验 · 首次通过渗流", (120, 555), CYAN)
    text_block(image, (120, 650), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (120, 705), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_growth, scene_geodesics,
    scene_distributions, scene_fluctuations, scene_shape_theorem, scene_cta,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, DURATION, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


EPISODE = {
    "id": "fpp",
    "title": "首次通过渗流：随机路费长出一个球",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 35.0,
}
