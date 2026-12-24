#!/usr/bin/env python3
"""Totient: an 82-second custom mathematical animation."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BG, CONTENT_BOTTOM, CORAL, CYAN, FONTS, GOLD, GREEN, GRID, H, INK, MUTED,
    PANEL, PANEL_2, VIOLET, W, arrow, clamp, compose_frame, dashed_line, draw_badge,
    draw_counter, draw_formula, draw_graph, draw_grid, draw_header, draw_polyline,
    draw_scatter, draw_title, ease, finish_frame, font, mix, new_canvas, panel,
    seeded_rng, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "φ(n) 会取到哪些数？", "narration": "一、二、四、六、八、十二。十四呢？"},
    {"start": 7.0, "end": 17.0, "subtitle": "φ(n)：1～n 中与 n 互素的数有多少个？", "narration": "欧拉函数数互素的数。一、五、七、十一与十二互素，所以φ十二等于四。"},
    {"start": 17.0, "end": 30.0, "subtitle": "重复值常见，14 却不在其中。", "narration": "把前二十个函数值排成一列。重复的值不少，但十四没有出现。这不是偶然，背后是素因子留下的约束。"},
    {"start": 30.0, "end": 43.0, "subtitle": "素数满足 φ(p)=p−1，贴在 y=n 上。", "narration": "每个点是n，φn。素数p满足φp等于p减一，贴着对角线。合数通常更低。点越多，分界越清楚。"},
    {"start": 43.0, "end": 54.0, "subtitle": "n>2 时，φ(n) 必为偶数。", "narration": "n大于二时，φn一定是偶数。因为互素的数k，总与n减k成对出现。"},
    {"start": 54.0, "end": 65.0, "subtitle": "φ(n)=4 有多个解；φ(n)=14 无解。", "narration": "φn等于四，五、八、十、十二都符合。φn等于十四无解，而且十四是最小的空位。"},
    {"start": 65.0, "end": 76.0, "subtitle": "V(x) 增长，但只占 x 的一小部分。", "narration": "一百万以内，取值数量V(x)仍在增长，却只占x的一小部分。数据趋势不代替证明。"},
    {"start": 76.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：欧拉函数", "narration": "打开欧拉函数互动实验，查一查你想到的值。"},
]


@lru_cache(maxsize=4)
def totient_table(limit: int) -> tuple[int, ...]:
    phi = list(range(limit + 1))
    is_prime = bytearray(b"\x01") * (limit + 1)
    if limit >= 0:
        is_prime[0] = 0
    if limit >= 1:
        phi[1] = 1
        is_prime[1] = 0
    for p in range(2, limit + 1):
        if is_prime[p]:
            for multiple in range(p, limit + 1, p):
                phi[multiple] -= phi[multiple] // p
            if p * p <= limit:
                is_prime[p * p::p] = b"\x00" * ((limit - p * p) // p + 1)
    return tuple(phi)


@lru_cache(maxsize=1)
def large_scale_data() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    value_limit = 1_000_000
    sieve_limit = 6_000_000
    phi = np.arange(sieve_limit + 1, dtype=np.int64)
    sieve = np.ones(sieve_limit + 1, dtype=bool)
    sieve[:2] = False
    for candidate in range(2, math.isqrt(sieve_limit) + 1):
        if sieve[candidate]:
            sieve[candidate * candidate::candidate] = False
    for candidate in np.flatnonzero(sieve[2:]) + 2:
        p = int(candidate)
        phi[p::p] -= phi[p::p] // p
    phi[1] = 1
    present = np.zeros(value_limit + 1, dtype=bool)
    values = phi[1:]
    present[values[values <= value_limit]] = True
    cumulative = np.cumsum(present, dtype=np.int64)
    xs = np.unique(np.geomspace(10, value_limit // 2, 420).astype(np.int64))
    ratio = cumulative[xs] / xs
    doubling = cumulative[2 * xs] / cumulative[xs]
    return xs, ratio, doubling


def color_mix(first, second, amount: float):
    amount = ease(amount)
    return tuple(int(mix(a, b, amount)) for a, b in zip(first, second))


def is_prime(number: int) -> bool:
    if number < 2:
        return False
    return all(number % divisor for divisor in range(2, math.isqrt(number) + 1))


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "欧拉函数", "totient")
    draw = ImageDraw.Draw(image)
    draw_title(image, "哪些数，\n会出现？", (100, 180), accent=GOLD)
    text_block(image, (108, 440), "从 φ(n) 的输出里\n寻找空位", size=38, color=MUTED, spacing=58)
    draw_badge(image, "82 秒数学实验", (108, 640), CYAN)

    panel(draw, (1050, 175, 1830, 810), fill=PANEL)
    draw.text((1100, 210), "φ 的值", font=FONTS["h3"], fill=MUTED)
    values = [1, 2, 4, 6, 8, 10, 12, 14]
    for index, value in enumerate(values):
        row, column = divmod(index, 2)
        x = 1100 + column * 330
        y = 290 + row * 112
        appear = ease((local - index * 0.28) / 0.55)
        if value == 14:
            pulse = 0.5 + 0.5 * math.sin(local * 5.0)
            outline = color_mix(CORAL, GOLD, pulse)
            draw.rounded_rectangle((x, y, x + 280, y + 86), radius=8, fill=(39, 24, 35), outline=outline, width=4)
            draw.text((x + 140, y + 43), "14 ?", font=font(44, True), fill=color_mix(MUTED, CORAL, appear), anchor="mm")
        else:
            fill = color_mix(PANEL_2, (22, 65, 68), appear)
            draw.rounded_rectangle((x, y, x + 280, y + 86), radius=8, fill=fill, outline=color_mix(GRID, CYAN, appear), width=2)
            draw.text((x + 140, y + 43), str(value), font=font(44, True), fill=color_mix(MUTED, INK, appear), anchor="mm")
    if local > 3.3:
        draw.text((1100, 755), "为什么没有 14？", font=FONTS["body"], fill=CORAL)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "定义：互素计数", "totient")
    draw = ImageDraw.Draw(image)
    draw_title(image, "从 12 开始数", (90, 140), size=58, accent=CYAN)
    selected = {1, 5, 7, 11}
    reveal = int(clamp(local / 5.0) * 12)
    for number in range(1, 13):
        row, column = divmod(number - 1, 4)
        x = 100 + column * 158
        y = 295 + row * 142
        if number <= reveal:
            coprime = number in selected
            fill = (18, 63, 62) if coprime else (43, 28, 40)
            outline = CYAN if coprime else (102, 54, 69)
            value_color = INK if coprime else (155, 112, 124)
        else:
            fill, outline, value_color = PANEL_2, GRID, MUTED
        draw.rounded_rectangle((x, y, x + 134, y + 116), radius=8, fill=fill, outline=outline, width=3)
        draw.text((x + 67, y + 58), str(number), font=font(42, True), fill=value_color, anchor="mm")
        if number <= reveal:
            label = "互素" if number in selected else "有公因子"
            draw.text((x + 67, y + 136), label, font=font(18), fill=CYAN if number in selected else CORAL, anchor="ma")

    panel(draw, (810, 270, 1820, 825), fill=PANEL)
    draw_formula(image, "φ(n) = #{k ≤ n : gcd(k,n)=1}", (870, 325), size=39, color=INK)
    draw.line((870, 405, 1750, 405), fill=GRID, width=2)
    draw_counter(image, 4, "个互素的数", (900, 470), GOLD)
    draw.text((900, 700), "1, 5, 7, 11", font=font(46, True), fill=CYAN)
    if local > 6.2:
        draw_badge(image, "φ(12) = 4", (1350, 540), GOLD)
    return image


def scene_sequence(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "把函数值排成一列", "totient")
    draw = ImageDraw.Draw(image)
    draw_title(image, "重复很多，空位也在", (90, 140), size=58, accent=VIOLET)
    panel(draw, (80, 260, 1840, 815), fill=PANEL)
    phi = totient_table(20)
    for number in range(1, 21):
        row, column = divmod(number - 1, 10)
        x = 112 + column * 169
        y = 300 + row * 222
        shown = number <= 1 + int(clamp(local / 6.8) * 20)
        value = phi[number]
        outline = VIOLET if shown else GRID
        draw.rounded_rectangle((x, y, x + 142, y + 184), radius=8, fill=PANEL_2, outline=outline, width=2)
        draw.text((x + 16, y + 12), f"n={number}", font=font(21), fill=MUTED)
        draw.text((x + 71, y + 98), str(value) if shown else "·", font=font(54, True), fill=INK if shown else GRID, anchor="mm")
    if local > 7.0:
        draw.rounded_rectangle((1230, 742, 1560, 798), radius=8, fill=(49, 25, 36), outline=CORAL, width=3)
        draw.text((1395, 770), "输出值 14：缺席", font=font(26, True), fill=CORAL, anchor="mm")
        text_block(image, (1600, 746), "不是随机漏掉，而是结构限制", size=25, color=CORAL)
    return image


def scene_scatter(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "散点：n 与 φ(n)", "totient")
    draw_title(image, "素数贴着 y = n", (80, 132), size=54, accent=GOLD)
    text_block(image, (80, 215), "金色：素数\n青色：合数", size=26, color=MUTED, spacing=40)
    box = (270, 235, 1830, 815)
    limit = 300
    count = min(limit, 12 + int(ease(local / 8.5) * (limit - 12)))
    transform = draw_grid(image, box, (0, limit), (0, limit), nx=6, ny=6, xlabel="n", ylabel="φ(n)")
    dashed_line(draw := ImageDraw.Draw(image), transform(0, 0), transform(limit, limit), (117, 101, 63), 3, 13)
    phi = totient_table(limit)
    points = [(number, phi[number]) for number in range(1, count + 1)]
    colors = [GOLD if is_prime(number) else CYAN for number in range(1, count + 1)]
    draw_scatter(image, transform, points, colors=colors, radius=3.4)
    focus = max(2, min(count, 7 + int(local * 17)))
    x, y = transform(focus, phi[focus])
    draw.ellipse((x - 13, y - 13, x + 13, y + 13), outline=INK, width=3)
    draw.rounded_rectangle((x + 18, y - 54, x + 170, y + 2), radius=8, fill=PANEL_2, outline=GOLD, width=2)
    draw.text((x + 94, y - 26), f"({focus}, {phi[focus]})", font=font(22, True), fill=INK, anchor="mm")
    draw.text((80, 760), f"已画 {count} 个点", font=FONTS["body"], fill=CYAN)
    return image


def scene_parity(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "规律：输出值的奇偶", "totient")
    draw_title(image, "2 之后，\n全是偶数", (85, 175), size=66, accent=GREEN)
    draw_formula(image, "n > 2  ⇒  φ(n) even", (90, 430), size=39, color=GREEN)
    panel(ImageDraw.Draw(image), (75, 525, 565, 825), fill=PANEL)
    draw = ImageDraw.Draw(image)
    draw.text((105, 555), "互素的数成对出现", font=FONTS["body"], fill=MUTED)
    draw_formula(image, "k  ↔  n − k", (105, 625), size=46, color=INK)
    if local > 3.0:
        draw_badge(image, "5 ↔ 8  (n=13)", (105, 730), CYAN)

    phi = totient_table(49)
    reveal = min(48, int(clamp((local - 0.5) / 7.0) * 48))
    for index, number in enumerate(range(2, 50)):
        row, column = divmod(index, 8)
        x = 680 + column * 140
        y = 205 + row * 142
        shown = index < reveal
        special = number <= 2
        fill = (48, 39, 22) if special else ((17, 57, 48) if shown else PANEL_2)
        outline = GOLD if special else (GREEN if shown else GRID)
        draw.rounded_rectangle((x, y, x + 116, y + 116), radius=8, fill=fill, outline=outline, width=2)
        draw.text((x + 58, y + 27), str(number), font=font(19), fill=MUTED, anchor="ma")
        draw.text((x + 58, y + 72), str(phi[number]) if shown else "·", font=font(34, True), fill=INK if shown else GRID, anchor="mm")
    draw.text((680, 825), "上：n    下：φ(n)", font=FONTS["small"], fill=MUTED)
    return image


def scene_preimages(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "原像查询：一个值，几个 n？", "totient")
    draw_title(image, "4 有多个解，14 没有", (90, 140), size=58, accent=CORAL)
    draw = ImageDraw.Draw(image)
    phi = totient_table(60)
    for panel_index, (left, target, solutions, color) in enumerate([
        (80, 4, [5, 8, 10, 12], GOLD),
        (970, 14, [], CORAL),
    ]):
        panel(draw, (left, 270, left + 870, 805), fill=PANEL)
        draw_formula(image, f"φ(n) = {target}", (left + 55, 315), size=58, color=color)
        if solutions:
            for index, number in enumerate(solutions):
                row, column = divmod(index, 2)
                x = left + 60 + column * 360
                y = 440 + row * 130
                active = local > 1.0 + index * 0.55
                draw.rounded_rectangle((x, y, x + 300, y + 96), radius=8, fill=(46, 40, 22) if active else PANEL_2, outline=color if active else GRID, width=3)
                draw.text((x + 150, y + 48), f"n = {number}", font=font(36, True), fill=INK if active else MUTED, anchor="mm")
            draw.text((left + 60, 735), "四个例子", font=FONTS["body"], fill=GOLD)
        else:
            reveal = clamp((local - 5.0) / 2.0)
            for index in range(30):
                x = left + 55 + (index % 10) * 76
                y = 445 + (index // 10) * 76
                fill = color_mix(PANEL_2, (55, 27, 38), reveal)
                draw.rounded_rectangle((x, y, x + 60, y + 60), radius=6, fill=fill, outline=GRID, width=1)
                draw.text((x + 30, y + 30), str(index + 1), font=font(19), fill=MUTED, anchor="mm")
            draw.text((left + 55, 715), "最小的取不到的偶数", font=FONTS["body"], fill=CORAL)
    return image


def scene_large_scale(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "大尺度：有限数据的趋势", "totient")
    draw_title(image, "空位仍然很多", (90, 140), size=58, accent=VIOLET)
    xs, ratios, doubling = large_scale_data()
    progress = clamp(local / 8.5)
    left_box = (160, 290, 900, 770)
    right_box = (1080, 290, 1820, 770)
    decades = [10, 100, 1_000, 10_000, 100_000, 1_000_000]
    xformat = lambda value: f"10^{int(round(math.log10(value)))}"
    left = draw_grid(
        image, left_box, (10, 1_000_000), (0.0, 0.7), nx=4, ny=4,
        xlabel="x（对数刻度）", ylabel="V(x) / x", yformat=lambda value: f"{value:.2f}",
        xlog=True, xticks=decades, xformat=xformat,
    )
    right = draw_grid(
        image, right_box, (10, 500_000), (1.8, 2.05), nx=4, ny=5,
        xlabel="x（对数刻度）", ylabel="V(2x) / V(x)", yformat=lambda value: f"{value:.2f}",
        xlog=True, xticks=decades[:-1], xformat=xformat,
    )
    draw_polyline(image, left, zip(xs, ratios), CYAN, 5, progress)
    draw_polyline(image, right, zip(xs, doubling), GOLD, 5, progress)
    dashed_line(ImageDraw.Draw(image), right(10, 2.0), right(500_000, 2.0), (105, 91, 57), 3, 12)
    draw = ImageDraw.Draw(image)
    draw.text((160, 235), "不同取值的数量 V(x)", font=FONTS["body"], fill=CYAN)
    draw.text((1080, 235), "把范围翻倍", font=FONTS["body"], fill=GOLD)
    draw.text((1820, 185), "数据趋势 ≠ 证明", font=font(30, True), fill=CORAL, anchor="ra")
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "totient")
    draw = ImageDraw.Draw(image)
    transform = draw_grid(image, (770, 155, 1830, 850), (0, 300), (0, 300), nx=5, ny=5)
    phi = totient_table(300)
    draw_scatter(image, transform, [(n, phi[n]) for n in range(1, 301)], color=(35, 72, 83), radius=3)
    dashed_line(draw, transform(0, 0), transform(300, 300), (70, 73, 60), 3, 12)
    panel(draw, (70, 150, 760, 850), fill=(10, 17, 29), outline=GRID)
    draw_title(image, "哪些数\n会出现？", (120, 220), size=70, accent=GOLD)
    text_block(image, (124, 445), "去实验里找答案", size=42, color=INK, bold=True)
    draw_badge(image, "互动实验 · 欧拉函数", (124, 555), CYAN)
    text_block(image, (124, 650), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (124, 705), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_sequence, scene_scatter,
    scene_parity, scene_preimages, scene_large_scale, scene_cta,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    phi = totient_table(60)
    assert phi[12] == 4
    assert [n for n in range(1, 13) if phi[n] == 4] == [5, 8, 10, 12]
    assert not [n for n in range(1, 61) if phi[n] == 14]
    assert all(phi[n] % 2 == 0 for n in range(3, 61))
    assert all(phi[p] == p - 1 for p in range(2, 60) if is_prime(p))
    first = large_scale_data()
    second = large_scale_data()
    assert all(np.array_equal(a, b) for a, b in zip(first, second, strict=True))
    assert render_frame(40.0).tobytes() == render_frame(40.0).tobytes()
    print("totient self-test passed: definition, preimages, parity, prime diagonal, deterministic data")


EPISODE = {
    "id": "totient",
    "title": "欧拉函数：哪些数会出现？",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 39.0,
    "self_test": self_test,
}
