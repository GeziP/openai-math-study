#!/usr/bin/env python3
"""Van der Pol oscillator: an 82-second limit-cycle animation."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    arrow, clamp, compose_frame, dashed_line, draw_badge, draw_formula,
    draw_grid, draw_header, draw_polyline, draw_title, ease, font,
    new_canvas, panel, text_block,
)


SEED = 20261223
COLORS = (CYAN, CORAL, GOLD, VIOLET)

SCENES = [
    {"start": 0.0, "end": 8.0, "subtitle": "振荡从哪里获得自己的节律？", "narration": "有的系统会自己振荡。不同初值，最后却奔向同一条闭曲线。"},
    {"start": 8.0, "end": 19.0, "subtitle": "小振幅加能量，大振幅耗能量。", "narration": "位置x和速度y组成相图。小振幅时系统获得能量，大振幅时耗散能量。"},
    {"start": 19.0, "end": 32.0, "subtitle": "不同初值，靠近同一条闭曲线。", "narration": "从圆心、远处和下方出发，轨道起初完全不同，却都螺旋着靠近同一条闭曲线。这就是稳定极限环。"},
    {"start": 32.0, "end": 45.0, "subtitle": "μ 改变轨道形状。", "narration": "改变非线性强度μ。μ很小时，极限环接近圆；μ变大后，轨道被拉成尖角，运动变成缓慢积累、突然释放。"},
    {"start": 45.0, "end": 58.0, "subtitle": "大 μ 时出现弛豫振荡。", "narration": "看位置随时间变化的波形，大μ时一段慢慢爬升，接着快速跳变。这叫弛豫振荡，周期也随μ明显变长。"},
    {"start": 58.0, "end": 71.0, "subtitle": "极限环是孤立的，不是任意圆周。", "narration": "极限环不是一族同心圆，而是孤立的闭轨道，会吸引周围状态。数值轨道展示稳定性，但不代替唯一性的理论证明。"},
    {"start": 71.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：范德波尔振子", "narration": "打开范德波尔振子互动实验，点击相图放入新轨道，观察它们如何找到共同的节律。"},
]


def derivative(x: float, y: float, mu: float) -> tuple[float, float]:
    return y, -x - mu * (x * x - 1.0) * y


def rk4_step(x: float, y: float, dt: float, mu: float) -> tuple[float, float]:
    k1 = derivative(x, y, mu)
    k2 = derivative(x + dt * k1[0] / 2.0, y + dt * k1[1] / 2.0, mu)
    k3 = derivative(x + dt * k2[0] / 2.0, y + dt * k2[1] / 2.0, mu)
    k4 = derivative(x + dt * k3[0], y + dt * k3[1], mu)
    return (
        x + dt * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]) / 6.0,
        y + dt * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]) / 6.0,
    )


@lru_cache(maxsize=24)
def orbit(mu: float, x0: float, y0: float, horizon: float = 32.0, dt: float = 0.015) -> tuple[np.ndarray, np.ndarray]:
    count = int(horizon / dt)
    xs = np.empty(count + 1)
    ys = np.empty(count + 1)
    xs[0], ys[0] = x0, y0
    x, y = x0, y0
    for index in range(count):
        x, y = rk4_step(x, y, dt, mu)
        xs[index + 1], ys[index + 1] = x, y
    return xs, ys


@lru_cache(maxsize=8)
def waveform(mu: float) -> tuple[np.ndarray, np.ndarray, float]:
    dt = 0.01
    xs, ys = orbit(mu, 0.05, 0.0, horizon=80.0, dt=dt)
    times = np.arange(len(xs)) * dt
    crossings = np.flatnonzero((xs[:-1] < 0.0) & (xs[1:] >= 0.0) & (times[:-1] > 25.0))
    if len(crossings) < 2:
        raise ValueError("Insufficient zero crossings for period estimate")
    start = float(times[crossings[-2]])
    period = float(times[crossings[-1]] - start)
    mask = (times >= start) & (times <= start + period)
    return times[mask] - start, xs[mask], period


def draw_orbit(image: Image.Image, xs, ys, transform, color, width=4, progress=1.0, dot=False) -> None:
    count = max(2, int(len(xs) * clamp(progress)))
    points = [(transform(float(x), float(y))) for x, y in zip(xs[:count], ys[:count])]
    ImageDraw.Draw(image).line(points, fill=color, width=width, joint="curve")
    if dot:
        x, y = points[-1]
        ImageDraw.Draw(image).ellipse((x - 8, y - 8, x + 8, y + 8), fill=color, outline=INK, width=2)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "范德波尔振子", "vdp")
    draw_title(image, "振幅，\n是谁选定的？", (100, 180), accent=GOLD)
    text_block(image, (108, 450), "从不同初值出发\n找到共同的节律", size=38, color=MUTED, spacing=58)
    draw_badge(image, "稳定极限环", (108, 635), CYAN)
    xs, ys = orbit(1.0, 3.0, 2.2, 26.0, 0.01)
    transform = draw_grid(image, (920, 165, 1810, 830), (-3.4, 3.4), (-3.6, 3.6), nx=6, ny=6, xlabel="位置 x", ylabel="速度 y")
    draw_orbit(image, xs, ys, transform, CYAN, 5, ease(local / 5.5), dot=True)
    return image


def scene_energy(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "能量输入与耗散", "vdp")
    draw_title(image, "小振幅加油，大振幅刹车", (90, 140), size=58, accent=CORAL)
    draw = ImageDraw.Draw(image)
    draw.line((160, 590, 1770, 590), fill=MUTED, width=4)
    for x, label in ((260, "−1"), (960, "0"), (1660, "+1")):
        draw.line((x, 565, x, 615), fill=MUTED, width=4)
        draw.text((x, 635), label, font=font(30, True), fill=INK, anchor="ma")
    draw.rounded_rectangle((160, 260, 960, 540), radius=8, fill=(18, 58, 59), outline=CYAN, width=3)
    draw.rounded_rectangle((960, 260, 1770, 540), radius=8, fill=(57, 29, 40), outline=CORAL, width=3)
    draw.text((560, 340), "|x| < 1", font=font(52, True), fill=CYAN, anchor="mm")
    draw.text((560, 430), "负阻尼 · 获得能量", font=font(32), fill=INK, anchor="mm")
    draw.text((1365, 340), "|x| > 1", font=font(52, True), fill=CORAL, anchor="mm")
    draw.text((1365, 430), "正阻尼 · 耗散能量", font=font(32), fill=INK, anchor="mm")
    arrow(draw, (560, 510), (560, 470), CYAN, 6)
    arrow(draw, (1365, 470), (1365, 510), CORAL, 6)
    draw_formula(image, "x′ = y", (110, 720), size=46, color=INK)
    draw_formula(image, "y′ = −x − μ(x²−1)y", (390, 720), size=46, color=GOLD)
    draw.text((110, 815), "E = (x²+y²)/2，E′ = −μ(x²−1)y²", font=font(28), fill=MUTED)
    return image


def scene_convergence(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "四个初值，一个吸引子", "vdp")
    draw_title(image, "轨道盘旋着汇合", (90, 140), size=58, accent=VIOLET)
    transform = draw_grid(image, (160, 250, 1800, 825), (-3.5, 3.5), (-3.8, 3.8), nx=7, ny=7, xlabel="x", ylabel="y")
    seeds = ((0.05, 0.0), (3.0, 2.2), (-2.8, -1.5), (1.0, -2.5))
    for index, (x0, y0) in enumerate(seeds):
        xs, ys = orbit(1.0, x0, y0, 30.0, 0.015)
        progress = ease((local - index * 0.35) / 9.0)
        draw_orbit(image, xs, ys, transform, COLORS[index], 4, progress, dot=True)
        sx, sy = transform(x0, y0)
        ImageDraw.Draw(image).ellipse((sx - 6, sy - 6, sx + 6, sy + 6), fill=COLORS[index])
    draw = ImageDraw.Draw(image)
    draw.text((90, 205), "μ = 1 · RK4 积分", font=font(28), fill=MUTED)
    draw.text((1810, 205), "有限时间：趋近，不要求精确重合", font=font(24), fill=MUTED, anchor="ra")
    return image


def scene_parameters(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "改变非线性强度", "vdp")
    draw_title(image, "同一个方程，不同的环", (90, 140), size=58, accent=GOLD)
    for index, mu in enumerate((0.2, 1.0, 3.0)):
        left = 80 + index * 610
        xs, ys = orbit(mu, 0.05, 0.0, 60.0, 0.02)
        mask = np.arange(len(xs)) > len(xs) // 3
        transform = draw_grid(image, (left + 10, 290, left + 570, 810), (-3.5, 3.5), (-14.0, 14.0), nx=4, ny=4)
        draw_orbit(image, xs[mask], ys[mask], transform, COLORS[index], 3, ease(local / 6.0))
        draw = ImageDraw.Draw(image)
        draw.text((left + 10, 230), f"μ = {mu:g}", font=font(34, True), fill=COLORS[index])
    draw_badge(image, "三图共用坐标范围", (1220, 185), CYAN)
    return image


def scene_waveforms(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "位置随时间变化", "vdp")
    draw_title(image, "缓慢积累，突然释放", (90, 140), size=58, accent=CORAL)
    for index, mu in enumerate((0.2, 3.0)):
        left = 90 + index * 900
        times, values, period = waveform(mu)
        transform = draw_grid(image, (left + 30, 300, left + 810, 720), (0.0, period * 1.05), (-2.4, 2.4), nx=6, ny=4, xlabel="一个周期内的时间", ylabel="x(t)")
        draw_polyline(image, transform, zip(times, values), COLORS[index], 5, ease(local / 7.0))
        draw = ImageDraw.Draw(image)
        draw.text((left + 30, 230), f"μ = {mu:g}", font=font(34, True), fill=COLORS[index])
        draw.text((left + 30, 755), f"数值周期 ≈ {period:.3f}", font=font(28), fill=MUTED)
        if index == 1:
            minimum = int(np.argmin(values))
            maximum = int(np.argmax(values))
            for position, label in ((minimum, "慢"), (maximum, "跳")):
                sx, sy = transform(float(times[position]), float(values[position]))
                draw.ellipse((sx - 8, sy - 8, sx + 8, sy + 8), fill=GOLD)
                draw.text((sx, sy - 20), label, font=font(24, True), fill=GOLD, anchor="mb")
    draw.text((90, 835), "μ→0：近正弦，T→2π    大 μ：T≈(3−2ln2)μ", font=font(28), fill=MUTED)
    return image


def scene_isolation(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "为什么叫极限环", "vdp")
    draw_title(image, "孤立的闭轨道", (90, 140), size=58, accent=GREEN)
    left_transform = draw_grid(image, (90, 280, 860, 810), (-3.4, 3.4), (-3.6, 3.6), nx=5, ny=5)
    xs, ys = orbit(1.0, 0.05, 0.0, 32.0, 0.015)
    draw_orbit(image, xs, ys, left_transform, CYAN, 5, ease(local / 5.0))
    for index, seed in enumerate(((1.8, 0.0), (-2.2, 0.3), (0.2, 2.2))):
        xs, ys = orbit(1.0, seed[0], seed[1], 28.0, 0.02)
        draw_orbit(image, xs, ys, left_transform, COLORS[index + 1], 2, ease((local - 1.0) / 7.0))
    right_transform = draw_grid(image, (1050, 280, 1810, 810), (-3.4, 3.4), (-3.6, 3.6), nx=5, ny=5)
    draw = ImageDraw.Draw(image)
    for radius in (0.8, 1.4, 2.0, 2.6):
        points = [(radius * math.cos(a), radius * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 200)]
        draw_polyline(image, right_transform, points, (68, 91, 117), 3, 1.0)
    draw.text((475, 230), "极限环：附近轨道被吸引", font=font(28, True), fill=CYAN, anchor="ma")
    draw.text((1430, 230), "普通圆周运动：半径由初值决定", font=font(28, True), fill=MUTED, anchor="ma")
    draw_badge(image, "数值演示 ≠ 唯一性证明", (1210, 835), CORAL)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "vdp")
    draw = ImageDraw.Draw(image)
    xs, ys = orbit(1.0, 3.0, 2.2, 30.0, 0.015)
    transform = draw_grid(image, (970, 170, 1820, 840), (-3.5, 3.5), (-3.8, 3.8), nx=5, ny=5)
    draw_orbit(image, xs, ys, transform, (38, 72, 86), 4, 1.0, dot=True)
    panel(draw, (70, 150, 870, 850), fill=(10, 17, 29))
    draw_title(image, "让系统\n自己找到节律", (120, 220), size=66, accent=GOLD)
    draw_formula(image, "x″ − μ(1−x²)x′ + x = 0", (124, 465), size=34, color=CYAN)
    draw_badge(image, "互动实验 · 范德波尔振子", (124, 575), VIOLET)
    text_block(image, (124, 680), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (124, 735), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [scene_hook, scene_energy, scene_convergence, scene_parameters, scene_waveforms, scene_isolation, scene_cta]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS)


EPISODE = {
    "id": "vdp",
    "title": "范德波尔振子：振荡从哪里获得节律？",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 49.0,
}
