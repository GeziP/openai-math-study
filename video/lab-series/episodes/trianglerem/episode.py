#!/usr/bin/env python3
"""Triangle removal: an 84-second animation of a random greedy process."""
from __future__ import annotations

import math
from functools import lru_cache
from itertools import combinations

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    compose_frame, dashed_line, draw_badge, draw_formula, draw_grid,
    draw_header, draw_polyline, draw_scatter, draw_title, ease, font,
    new_canvas, panel, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "随机删到没有三角形，会剩多少？", "narration": "随机删三角形直到没有，会剩多少边？"},
    {"start": 7.0, "end": 17.0, "subtitle": "每次恰好删 3 条边。", "narration": "每步等概率选完整三角形，删三条边；蓝边还可能删，橙边不会。"},
    {"start": 17.0, "end": 29.0, "subtitle": "E=C(n,2)−3T。", "narration": "看九个点的一次固定种子运行。三角形逐个消失，蓝边慢慢变橙，剩余边数沿三步一档下降。"},
    {"start": 29.0, "end": 41.0, "subtitle": "66−3×18=12。", "narration": "十二个点原有六十六条边。这次删掉十八个三角形，剩下十二条，而且剩下的图再也凑不出三角形。"},
    {"start": 41.0, "end": 53.0, "subtitle": "比值在有限数据中缓慢靠近常数。", "narration": "把点数增大，剩余边数除以 n 的三分之二次方，比值在有限数据中慢慢靠近一个常数。横轴用对数刻度。"},
    {"start": 53.0, "end": 65.0, "subtitle": "np²~1 => p~n^(-1/2)。", "narration": "共同邻居降到约一时，游戏结束；这只是标度直觉。"},
    {"start": 65.0, "end": 76.0, "subtitle": "完美删法存在，随机却很难命中。", "narration": "七点有完美删法，但一千次随机运行只有约百分之二十八删光。"},
    {"start": 76.0, "end": 84.0, "subtitle": "数学小白导览 · 互动实验：随机删三角形", "narration": "打开实验重复运行，看余边波动；趋势不证明精确常数。"},
]


SEED = 20261223
FANO_TRIPLES = ((1, 2, 3), (1, 4, 5), (1, 6, 7), (2, 4, 6), (2, 5, 7), (3, 4, 7), (3, 5, 6))


def full_graph(n: int) -> np.ndarray:
    edges = np.ones((n, n), dtype=bool)
    np.fill_diagonal(edges, False)
    return edges


def run_process(n: int, seed: int, keep_history: bool = False):
    rng = np.random.default_rng(seed)
    triples = np.asarray(list(combinations(range(n), 3)), dtype=np.int32)
    rng.shuffle(triples)
    edges = full_graph(n)
    removed = 0
    history = []
    for a, b, c in triples:
        if edges[a, b] and edges[a, c] and edges[b, c]:
            edges[a, b] = edges[b, a] = False
            edges[a, c] = edges[c, a] = False
            edges[b, c] = edges[c, b] = False
            removed += 1
            if keep_history:
                history.append(((int(a), int(b), int(c)), edges.copy()))
    return edges, removed, history


def edge_count(edges: np.ndarray) -> int:
    return int(np.triu(edges, 1).sum())


def triangle_count(edges: np.ndarray) -> int:
    n = len(edges)
    return sum(1 for a, b, c in combinations(range(n), 3) if edges[a, b] and edges[a, c] and edges[b, c])


def edge_alive(edges: np.ndarray, a: int, b: int) -> bool:
    return any(edges[a, w] and edges[b, w] for w in range(len(edges)) if w != a and w != b)


def screen_point(point, center, scale):
    return center[0] + float(point[0]) * scale, center[1] - float(point[1]) * scale


def circle_nodes(n: int, radius: float = 0.9) -> np.ndarray:
    angles = np.linspace(-math.pi / 2.0, 3.0 * math.pi / 2.0, n, endpoint=False)
    return np.column_stack((radius * np.cos(angles), radius * np.sin(angles)))


def draw_graph_state(image: Image.Image, edges: np.ndarray, center, scale: float, last: tuple[int, int, int] | None = None, node_radius: int = 8) -> None:
    draw = ImageDraw.Draw(image)
    n = len(edges)
    points = circle_nodes(n)
    for a, b in combinations(range(n), 2):
        if not edges[a, b]:
            continue
        color = CYAN if edge_alive(edges, a, b) else GOLD
        draw.line((screen_point(points[a], center, scale), screen_point(points[b], center, scale)), fill=color, width=3 if n <= 12 else 2)
    if last is not None:
        for a, b in combinations(last, 2):
            dashed_line(draw, screen_point(points[a], center, scale), screen_point(points[b], center, scale), CORAL, 4, 10)
    for point in points:
        x, y = screen_point(point, center, scale)
        draw.ellipse((x - node_radius, y - node_radius, x + node_radius, y + node_radius), fill=INK, outline=CYAN, width=2)


@lru_cache(maxsize=1)
def n9_history():
    return run_process(9, SEED, keep_history=True)


@lru_cache(maxsize=1)
def n12_history():
    return run_process(12, SEED, keep_history=True)


@lru_cache(maxsize=1)
def scale_data():
    specification = ((10, 40), (20, 30), (40, 20), (80, 10), (160, 6))
    rows = []
    for n, repetitions in specification:
        values = np.asarray([edge_count(run_process(n, SEED + 1000 * n + index)[0]) for index in range(repetitions)], dtype=np.float64)
        mean = float(np.mean(values))
        standard_error = float(np.std(values, ddof=1) / math.sqrt(repetitions))
        rows.append((n, repetitions, mean, standard_error, mean / n**1.5))
    return tuple(rows)


@lru_cache(maxsize=1)
def fano_statistics():
    values = [edge_count(run_process(7, SEED + 700_000 + index)[0]) for index in range(1000)]
    return float(np.mean(np.asarray(values) == 0.0)), 6


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "随机贪心过程", "trianglerem")
    draw = ImageDraw.Draw(image)
    draw_title(image, "一直删三角形，\n最后会剩什么？", (85, 165), size=64, accent=GOLD)
    text_block(image, (92, 420), "完全图出发\n直到没有完整三角形", size=33, color=MUTED, spacing=54)
    edges, _, history = n12_history()
    panel(draw, (760, 175, 1830, 825), fill=PANEL)
    index = int(ease(local / 4.7) * len(history))
    current = full_graph(12) if index == 0 else history[index - 1][1]
    last = None if index == 0 else history[index - 1][0]
    draw_graph_state(image, current, (1295, 500), 270, last=last, node_radius=6)
    draw.text((1295, 235), "K12", font=font(34, True), fill=CYAN, anchor="mm")
    draw.text((1295, 755), f"已删三角形 {index}", font=font(31, True), fill=GOLD, anchor="mm")
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "规则：等概率删除", "trianglerem")
    draw = ImageDraw.Draw(image)
    draw_title(image, "蓝边还可能消失，橙边不会", (85, 135), size=55, accent=CYAN)
    panel(draw, (80, 275, 1080, 825), fill=PANEL)
    points = np.array(((-0.8, -0.55), (0.0, 0.75), (0.8, -0.55)))
    center, scale = (580, 555), 260.0
    for a, b in combinations(range(3), 2):
        dashed_line(draw, screen_point(points[a], center, scale), screen_point(points[b], center, scale), CORAL, 7, 13)
    for point in points:
        x, y = screen_point(point, center, scale)
        draw.ellipse((x - 16, y - 16, x + 16, y + 16), fill=INK, outline=CYAN, width=3)
    draw.text((580, 330), "当前完整三角形", font=font(31, True), fill=CORAL, anchor="mm")
    draw.text((580, 760), "三条边同时删除", font=font(30, True), fill=GOLD, anchor="mm")
    panel(draw, (1120, 275, 1840, 825), fill=PANEL)
    draw.line((1190, 420, 1390, 420), fill=CYAN, width=8)
    draw.text((1430, 420), "仍在某个三角形中", font=font(28), fill=CYAN, anchor="lm")
    draw.line((1190, 540, 1390, 540), fill=GOLD, width=8)
    draw.text((1430, 540), "再也不会被删除", font=font(28), fill=GOLD, anchor="lm")
    draw_formula(image, "E = C(n,2) − 3T", (1210, 665), size=38, color=INK)
    return image


def scene_step_by_step(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "n=9：一次固定种子运行", "trianglerem")
    draw = ImageDraw.Draw(image)
    draw_title(image, "三角形逐个退场", (85, 135), size=58, accent=VIOLET)
    _, removed, history = n9_history()
    index = min(removed, int(ease(local / 8.3) * (removed + 1)))
    current = full_graph(9) if index == 0 else history[index - 1][1]
    last = None if index == 0 else history[index - 1][0]
    panel(draw, (80, 255, 1230, 850), fill=PANEL)
    draw_graph_state(image, current, (655, 555), 275, last=last, node_radius=9)
    panel(draw, (1270, 255, 1840, 850), fill=PANEL)
    draw.text((1555, 330), "剩余边数", font=font(29), fill=MUTED, anchor="mm")
    draw.text((1555, 445), str(edge_count(current)), font=font(88, True), fill=GOLD, anchor="mm")
    draw.text((1555, 555), "已删三角形", font=font(29), fill=MUTED, anchor="mm")
    draw.text((1555, 650), str(index), font=font(72, True), fill=CYAN, anchor="mm")
    draw.text((1555, 770), f"完整三角形 {triangle_count(current)}", font=font(25), fill=CORAL, anchor="mm")
    return image


def scene_residual(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "n=12：终态与不变量", "trianglerem")
    draw = ImageDraw.Draw(image)
    draw_title(image, "剩下的，都是橙边", (85, 135), size=58, accent=GOLD)
    _, removed, history = n12_history()
    index = min(removed, int(ease(local / 6.3) * (removed + 1)))
    current = full_graph(12) if index == 0 else history[index - 1][1]
    panel(draw, (80, 255, 1160, 850), fill=PANEL)
    draw_graph_state(image, current, (620, 555), 260, node_radius=7)
    panel(draw, (1200, 255, 1840, 850), fill=PANEL)
    draw_formula(image, "66 − 3T", (1260, 340), size=48, color=INK)
    draw.text((1260, 455), f"T = {index}", font=font(38, True), fill=CYAN)
    draw.text((1260, 535), f"E = {edge_count(current)}", font=font(54, True), fill=GOLD)
    if index == removed:
        draw_badge(image, "无完整三角形", (1260, 680), GREEN)
        draw.text((1260, 770), "余数性质：E = C(12,2) mod 3", font=font(24), fill=MUTED)
    return image


def scene_scaling(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "缩放：E/n^(3/2)", "trianglerem")
    draw_title(image, "点越多，比值越稳定", (85, 130), size=58, accent=CYAN)
    rows = scale_data()
    ns = [row[0] for row in rows]
    ratios = [row[4] for row in rows]
    transform = draw_grid(
        image, (210, 285, 1770, 780), (8.0, 200.0), (0.24, 0.40),
        nx=5, ny=4, xlabel="点数 n（对数刻度）", ylabel="E / n^(3/2)",
        xlog=True, xticks=ns, label_size=22,
    )
    progress = ease(local / 6.0)
    draw_polyline(image, transform, list(zip(ns, ratios)), CYAN, 5, progress)
    visible = max(1, int(progress * len(rows) + 0.999))
    draw_scatter(image, transform, list(zip(ns[:visible], ratios[:visible])), color=GOLD, radius=9)
    draw = ImageDraw.Draw(image)
    reference = 1.0 / (2.0 * math.sqrt(2.0))
    dashed_line(draw, transform(8.0, reference), transform(200.0, reference), GREEN, 3, 13)
    draw.text((1760, transform(160.0, reference)[1] - 18), "1/(2√2) ≈ 0.354", font=font(25, True), fill=GREEN, anchor="ra")
    for n, repetitions, mean, standard_error, ratio in rows[:visible]:
        x, y = transform(n, ratio)
        _, upper = transform(n, ratio + standard_error / n**1.5)
        _, lower = transform(n, ratio - standard_error / n**1.5)
        draw.line((x, upper, x, lower), fill=GOLD, width=3)
        draw.text((x, y + 30), f"{ratio:.3f}", font=font(21), fill=INK, anchor="ma")
    draw.text((1800, 225), "竖线：±1 标准误；样本次数有限", font=font(24), fill=MUTED, anchor="ra")
    return image


def scene_heuristic(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "标度直觉：共同邻居", "trianglerem")
    draw_title(image, "np² 降到一，游戏就结束", (85, 130), size=56, accent=GREEN)
    draw = ImageDraw.Draw(image)
    _, removed, history = n12_history()
    fractions = (0.0, 0.33, 0.66, 1.0)
    for index, fraction in enumerate(fractions):
        left = 80 + index * 450
        panel(draw, (left, 300, left + 410, 690), fill=PANEL)
        state = min(removed, int(fraction * removed))
        edges = full_graph(12) if state == 0 else history[state - 1][1]
        draw_graph_state(image, edges, (left + 205, 495), 125, node_radius=4)
        density = edge_count(edges) / math.comb(12, 2)
        draw.text((left + 205, 735), f"p={density:.2f}  np²={12 * density * density:.1f}", font=font(22), fill=MUTED, anchor="mm")
    draw_formula(image, "np² ~ 1  =>  p ~ n^(-1/2)  =>  E ~ n^(3/2)", (960, 830), size=35, color=INK, anchor="ma")
    draw.text((1830, 225), "这是启发式，不是证明", font=font(26, True), fill=CORAL, anchor="ra")
    return image


def scene_fano(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "n=7：完美分解存在", "trianglerem")
    draw = ImageDraw.Draw(image)
    draw_title(image, "数学上能删光，随机却很难", (85, 130), size=56, accent=VIOLET)
    success, random_edges = fano_statistics()
    panel(draw, (80, 260, 1120, 850), fill=PANEL)
    draw.text((600, 310), "Fano 平面：7 个三角形覆盖 21 条边", font=font(28, True), fill=GREEN, anchor="mm")
    for index, triple in enumerate(FANO_TRIPLES):
        row, column = divmod(index, 2)
        x = 140 + column * 450
        y = 405 + row * 82
        active = local > index * 0.35
        draw.rounded_rectangle((x, y, x + 390, y + 58), radius=8, fill=(18, 58, 47) if active else PANEL_2, outline=GREEN if active else GRID, width=2)
        draw.text((x + 195, y + 29), " · ".join(str(value) for value in triple), font=font(27, True), fill=INK if active else MUTED, anchor="mm")
    draw.text((600, 805), "不重不漏 => E=0", font=font(29, True), fill=GREEN, anchor="mm")
    panel(draw, (1160, 260, 1840, 850), fill=PANEL)
    random_final, _, _ = run_process(7, SEED + 700_000)
    draw_graph_state(image, random_final, (1500, 520), 180, node_radius=8)
    draw.text((1500, 310), "一次随机运行", font=font(29, True), fill=CORAL, anchor="mm")
    draw.text((1500, 755), f"剩 {edge_count(random_final)} 条边", font=font(31, True), fill=GOLD, anchor="mm")
    draw.text((1500, 815), f"1000 次删光比例 {success:.1%}", font=font(24), fill=MUTED, anchor="mm")
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "trianglerem")
    draw = ImageDraw.Draw(image)
    draw_title(image, "重复运行，\n看剩余边数波动", (90, 175), size=66, accent=GOLD)
    text_block(image, (96, 430), "有限数据说明趋势\n不证明精确常数", size=34, color=INK, spacing=54)
    draw_badge(image, "互动实验 · 随机删三角形", (96, 625), CYAN)
    text_block(image, (96, 710), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    rows = scale_data()
    transform = draw_grid(image, (900, 260, 1820, 780), (8.0, 200.0), (0.24, 0.40), nx=4, ny=4, xlog=True, xticks=[row[0] for row in rows], label_size=18)
    draw_polyline(image, transform, [(row[0], row[4]) for row in rows], CYAN, 4, ease(local / 3.0))
    draw_scatter(image, transform, [(row[0], row[4]) for row in rows], color=GOLD, radius=7)
    return image


RENDERERS = [
    scene_hook, scene_rule, scene_step_by_step, scene_residual,
    scene_scaling, scene_heuristic, scene_fano, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 84.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    assert len(SCENES) == len(RENDERERS) == 8
    edges, removed, history = n12_history()
    assert edge_count(edges) == math.comb(12, 2) - 3 * removed
    assert triangle_count(edges) == 0
    assert removed == 18 and edge_count(edges) == 12
    covered = [tuple(sorted(edge)) for triple in FANO_TRIPLES for edge in combinations(triple, 2)]
    assert len(covered) == len(set(covered)) == math.comb(7, 2)
    assert len(scale_data()) == 5 and 0.0 <= fano_statistics()[0] <= 1.0
    print("trianglerem self-test passed: edge invariant, terminal state, Fano cover, scaling data")


EPISODE = {
    "id": "trianglerem",
    "title": "随机删三角形：为什么最后总剩下一些边？",
    "duration": 84.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 45.0,
    "self_test": self_test,
}
