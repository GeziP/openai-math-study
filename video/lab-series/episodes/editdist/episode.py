#!/usr/bin/env python3
"""Deterministic pre-production renderer for the edit-distance episode."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 82.0
A, B = "kitten", "sitting"
BG = (11, 15, 35)
PANEL = (17, 25, 53)
INK = (245, 247, 255)
MUTED = (157, 171, 204)
GRID = (31, 44, 78)
CYAN = (75, 215, 226)
BLUE = (91, 157, 255)
GOLD = (255, 211, 100)
RED = (255, 99, 124)
GREEN = (91, 224, 171)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
FONTS = {
    "title": ImageFont.truetype(str(FONT_BOLD), 70),
    "h2": ImageFont.truetype(str(FONT_BOLD), 44),
    "body": ImageFont.truetype(str(FONT_REGULAR), 34),
    "small": ImageFont.truetype(str(FONT_REGULAR), 27),
    "tiny": ImageFont.truetype(str(FONT_REGULAR), 22),
    "number": ImageFont.truetype(str(FONT_BOLD), 90),
    "subtitle": ImageFont.truetype(str(FONT_REGULAR), 40),
}
SCENE_SPECS = (
    (0.0, 9.0, "kitten → sitting，最少几步？"),
    (9.0, 19.0, "保持 / 替换 / 插入 / 删除"),
    (19.0, 32.0, "D(i,j)=min{…}"),
    (32.0, 44.0, "k→s，e→i，插入 g"),
    (44.0, 57.0, "只算 |i−j| ≤ w"),
    (57.0, 70.0, "整表 56 格；带宽 1、2、4 共 98 格"),
    (70.0, 82.0, "实验演示，不代替证明"),
)
NARRATIONS = json.loads(Path(__file__).with_name("voice").joinpath("lines.json").read_text(encoding="utf-8"))


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def ease(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


def background():
    image = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID, width=1)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID, width=1)
    draw.rectangle((55, 90, 1865, 835), outline=GRID, width=2)
    return image


def header(image, section):
    draw = ImageDraw.Draw(image)
    draw.text((65, 30), "数学小白导览", font=FONTS["small"], fill=MUTED)
    draw.text((W - 65, 30), section, font=FONTS["small"], fill=MUTED, anchor="ra")


def wrapped(draw, xy, text, font, fill, width, gap=12):
    x, y = xy
    lines, current = [], ""
    for char in text:
        if draw.textlength(current + char, font=font) > width and current:
            lines.append(current)
            current = char
        else:
            current += char
    if current:
        lines.append(current)
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += font.size + gap
    return y


def subtitle(image, text, progress):
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(5, 9, 24, 255))
    draw.line((65, 930, W - 65, 930), fill=GRID, width=3)
    draw.line((65, 930, 65 + (W - 130) * clamp(progress), 930), fill=CYAN, width=5)
    wrapped(draw, (110, 958), text, FONTS["subtitle"], INK, W - 220, 8)


def lev(a, b):
    width = len(b) + 1
    table = [[0] * width for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        table[i][0] = i
    for j in range(len(b) + 1):
        table[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            table[i][j] = min(table[i - 1][j - 1] + (a[i - 1] != b[j - 1]),
                              table[i - 1][j] + 1, table[i][j - 1] + 1)
    return table


def backtrace(a, b, table):
    i, j = len(a), len(b)
    path, ops = [(i, j)], []
    while i or j:
        cost = int(i > 0 and j > 0 and a[i - 1] != b[j - 1])
        if i and j and table[i][j] == table[i - 1][j - 1] + cost:
            ops.append("sub" if cost else "match")
            i, j = i - 1, j - 1
        elif i and table[i][j] == table[i - 1][j] + 1:
            ops.append("del")
            i -= 1
        else:
            ops.append("ins")
            j -= 1
        path.append((i, j))
    return path[::-1], ops[::-1]


def band_cells(a, b, w):
    la, lb, inf = len(a), len(b), 10**6
    table = [[inf] * (lb + 1) for _ in range(la + 1)]
    cells = 0
    for j in range(min(lb, w) + 1):
        table[0][j] = j
        cells += 1
    for i in range(1, la + 1):
        for j in range(max(0, i - w), min(lb, i + w) + 1):
            cells += 1
            if j == 0:
                table[i][0] = i
                continue
            cost = int(a[i - 1] != b[j - 1])
            table[i][j] = min(table[i - 1][j - 1] + cost,
                              table[i - 1][j] + 1, table[i][j - 1] + 1)
    return table[la][lb], cells


TABLE = lev(A, B)
PATH, OPS = backtrace(A, B, TABLE)
BAND_RESULTS = tuple(band_cells(A, B, w) for w in (1, 2, 4))


def draw_strings(draw, x=180, y=235, cell=78):
    draw.text((x - 85, y), "A", font=FONTS["h2"], fill=MUTED)
    draw.text((x, y - 75), "B", font=FONTS["h2"], fill=MUTED)
    for j, char in enumerate(B):
        draw.text((x + (j + 0.5) * cell, y - 30), char, font=FONTS["body"], fill=INK, anchor="mm")
    for i, char in enumerate(A):
        draw.text((x - 30, y + (i + 0.5) * cell), char, font=FONTS["body"], fill=INK, anchor="mm")


def draw_table(image, visible_rows=7, visible_cols=8, path_count=0, band=None, active=None, neighbors=False):
    draw = ImageDraw.Draw(image)
    x0, y0, cell = 210, 235, 78
    draw_strings(draw, x0, y0, cell)
    path_set = set(PATH[:path_count])
    for i in range(visible_rows):
        for j in range(visible_cols):
            x, y = x0 + j * cell, y0 + i * cell
            in_band = band is None or abs(i - j) <= band
            fill = CYAN if (i, j) in path_set else PANEL if in_band else (24, 31, 55)
            outline = GOLD if (i, j) == active else GRID
            draw.rectangle((x + 2, y + 2, x + cell - 2, y + cell - 2), fill=fill, outline=outline, width=3 if (i, j) == active else 1)
            draw.text((x + cell / 2, y + cell / 2), str(TABLE[i][j]), font=FONTS["small"], fill=BG if (i, j) in path_set else INK if in_band else MUTED, anchor="mm")
    if neighbors and active:
        i, j = active
        for ni, nj in ((i - 1, j - 1), (i - 1, j), (i, j - 1)):
            if ni >= 0 and nj >= 0:
                x, y = x0 + nj * cell, y0 + ni * cell
                draw.rectangle((x + 5, y + 5, x + cell - 5, y + cell - 5), outline=GOLD, width=4)
    if path_count > 1:
        points = [(x0 + (j + 0.5) * cell, y0 + (i + 0.5) * cell) for i, j in PATH[:path_count]]
        draw.line(points, fill=BLUE, width=6, joint="curve")
    if band is not None:
        draw.line((x0 - band * cell, y0, x0 + cell + band * cell, y0 + cell + band * cell), fill=GREEN, width=4)
        draw.line((x0 - band * cell, y0 + cell + band * cell, x0 + cell - band * cell, y0), fill=GREEN, width=4)
    return draw


def scene_hook(local, duration):
    image = background()
    header(image, "编辑距离计算器")
    draw = ImageDraw.Draw(image)
    draw.text((100, 145), "两个词，最少改几步？", font=FONTS["title"], fill=INK)
    draw.text((150, 330), A, font=FONTS["number"], fill=CYAN)
    draw.text((150, 455), B, font=FONTS["number"], fill=GOLD)
    for i, (label, color) in enumerate((("替换", BLUE), ("插入", GREEN), ("删除", RED))):
        x = 1120 + i * 225
        active = local > 1.5 + i * 1.2
        draw.rounded_rectangle((x, 335, x + 190, 470), radius=8, fill=PANEL, outline=color if active else GRID, width=4)
        draw.text((x + 95, 402), label, font=FONTS["h2"], fill=color if active else MUTED, anchor="mm")
    if local > 5:
        draw.text((1370, 600), "3", font=FONTS["number"], fill=GREEN, anchor="mm")
    return image


def scene_operations(local, duration):
    image = background()
    header(image, "四种对齐动作")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "把编辑看成一条路线", font=FONTS["title"], fill=INK)
    actions = (("保持", CYAN, "A_i = B_j"), ("替换", BLUE, "A_i ≠ B_j"),
               ("插入", GREEN, "向右一格"), ("删除", RED, "向下一格"))
    index = min(3, int(local / 2.2))
    for i, (name, color, detail) in enumerate(actions):
        y = 280 + i * 115
        draw.rounded_rectangle((110, y, 520, y + 82), radius=8, fill=PANEL, outline=color if i == index else GRID, width=4)
        draw.text((145, y + 41), name, font=FONTS["h2"], fill=color, anchor="lm")
        draw.text((550, y + 41), detail, font=FONTS["body"], fill=MUTED, anchor="lm")
    start = (950, 650)
    end = (950 + (0 if index < 2 else 220), 650 - (0 if index < 3 else 220))
    draw.ellipse((start[0] - 18, start[1] - 18, start[0] + 18, start[1] + 18), fill=INK)
    draw.line((start, end), fill=actions[index][1], width=10)
    draw.ellipse((end[0] - 22, end[1] - 22, end[0] + 22, end[1] + 22), outline=actions[index][1], width=5)
    draw.text((1270, 380), "斜走：保持或替换", font=FONTS["h2"], fill=INK)
    draw.text((1270, 470), "横走：插入", font=FONTS["h2"], fill=GREEN)
    draw.text((1270, 560), "竖走：删除", font=FONTS["h2"], fill=RED)
    return image


def scene_recurrence(local, duration):
    image = background()
    header(image, "动态规划")
    draw = ImageDraw.Draw(image)
    draw.text((100, 120), "只看三个邻居", font=FONTS["title"], fill=INK)
    total = 56
    visible = max(1, int(ease(local / 10.0) * total))
    rows = max(1, min(7, (visible + 7) // 8))
    cols = max(1, min(8, visible - (rows - 1) * 8))
    active = (rows - 1, cols - 1)
    draw_table(image, rows, cols, active=active, neighbors=True)
    draw.text((1030, 270), "左上：替换", font=FONTS["h2"], fill=BLUE)
    draw.text((1030, 350), "上方：删除", font=FONTS["h2"], fill=RED)
    draw.text((1030, 430), "左边：插入", font=FONTS["h2"], fill=GREEN)
    wrapped(draw, (1030, 545), "D(i,j)=min{D(i−1,j−1)+cost, D(i−1,j)+1, D(i,j−1)+1}", FONTS["body"], MUTED, 720)
    draw.text((1030, 760), f"已算 {visible} / 56 格", font=FONTS["small"], fill=CYAN)
    return image


def scene_backtrace(local, duration):
    image = background()
    header(image, "回溯最优路线")
    draw = ImageDraw.Draw(image)
    draw.text((100, 120), "右下角是答案", font=FONTS["title"], fill=INK)
    count = max(2, int(ease(local / 6.0) * len(PATH)))
    draw_table(image, path_count=count)
    draw.text((1050, 280), "距离 = 3", font=FONTS["number"], fill=GREEN)
    ops_text = ("k → s", "e → i", "末尾 + g")
    for i, text in enumerate(ops_text):
        y = 450 + i * 85
        color = GOLD if local > 2 + i * 1.5 else MUTED
        draw.text((1050, y), text, font=FONTS["h2"], fill=color)
    return image


def scene_band(local, duration):
    image = background()
    header(image, "只算一条带")
    draw = ImageDraw.Draw(image)
    draw.text((100, 120), "相似的串，贴着对角线", font=FONTS["title"], fill=INK)
    band = (1, 2, 4)[min(2, int(local / 4.0))]
    draw_table(image, band=band)
    draw.text((1050, 290), f"带宽 w = {band}", font=FONTS["number"], fill=GREEN)
    wrapped(draw, (1050, 450), "若带内距离 ≤ w，则任何带外路线都至少需要 w+1 步。", FONTS["body"], MUTED, 700)
    wrapped(draw, (1050, 630), "所以此时带内答案就是精确距离。", FONTS["body"], GREEN, 700)
    return image


def scene_cost(local, duration):
    image = background()
    header(image, "格数 trade-off")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "少算，也可能多算", font=FONTS["title"], fill=INK)
    draw.text((130, 275), "完整表格", font=FONTS["h2"], fill=CYAN)
    draw.rectangle((130, 345, 130 + 56 * 11, 410), fill=CYAN)
    draw.text((780, 345), "56", font=FONTS["number"], fill=CYAN)
    draw.text((130, 510), "带宽 1、2、4 累计", font=FONTS["h2"], fill=GOLD)
    total = sum(cells for _, cells in BAND_RESULTS)
    shown = int(ease(local / 5.0) * total)
    draw.rectangle((130, 585, 130 + shown * 11, 650), fill=GOLD)
    draw.text((130 + total * 11 + 30, 565), str(total), font=FONTS["number"], fill=GOLD)
    wrapped(draw, (130, 735), "重算的代价，可能超过保存整张表。", FONTS["body"], MUTED, 1200)
    return image


def scene_outro(local, duration):
    image = background()
    header(image, "共享子问题")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "把路径搜索变成表格", font=FONTS["title"], fill=INK)
    for i in range(6):
        x = 180 + i * 270
        draw.line((x, 360, x + 420, 630), fill=GRID, width=3)
        draw.line((x + 180, 330, x + 180, 690), fill=GRID, width=3)
    for i in range(12):
        x = 210 + (i % 6) * 270
        y = 390 + (i // 6) * 230
        draw.ellipse((x - 24, y - 24, x + 24, y + 24), fill=CYAN if i % 3 else GOLD)
    draw.text((110, 760), "O(nm) 精确动态规划", font=FONTS["h2"], fill=GREEN)
    wrapped(draw, (1120, 280), "这里展示精确算法。", FONTS["body"], INK, 620)
    wrapped(draw, (1120, 380), "近线性近似、SETH 下界和嵌入结论，都需要另外的定理与证明。", FONTS["body"], MUTED, 620)
    return image


SCENE_RENDERERS = (scene_hook, scene_operations, scene_recurrence, scene_backtrace, scene_band, scene_cost, scene_outro)


def render_frame(time_seconds):
    t = clamp(time_seconds, 0.0, DURATION - 1 / 30)
    index = next((i for i, (_, end, _) in enumerate(SCENE_SPECS) if t < end), len(SCENE_SPECS) - 1)
    start, end, text = SCENE_SPECS[index]
    image = SCENE_RENDERERS[index](t - start, end - start)
    if index < len(SCENE_RENDERERS) - 1 and t > end - 0.4:
        amount = ease((t - (end - 0.4)) / 0.4)
        next_start, next_end, _ = SCENE_SPECS[index + 1]
        image = Image.blend(image, SCENE_RENDERERS[index + 1](0.0, next_end - next_start), amount)
    subtitle(image, text, t / DURATION)
    return image.convert("RGB")


EPISODE = {
    "id": "editdist",
    "title": "两个词，最少改几步？",
    "duration": DURATION,
    "scenes": [{"start": start, "end": end, "subtitle": text, "narration": NARRATIONS[i]}
               for i, (start, end, text) in enumerate(SCENE_SPECS)],
    "render": render_frame,
}
