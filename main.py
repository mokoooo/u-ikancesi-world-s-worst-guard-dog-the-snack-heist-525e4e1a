#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Wordless scene: a proud guard dog helping a raccoon raid kitchen snacks.

Pure standard library. Deterministic raster drawing at 2x supersampling,
written as a 1024x1024 PNG via zlib/struct.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW = W * SS
CH = H * SS

# Palette (bold, warm, thumbnail-friendly)
INK = (43, 32, 28)
WALL = (250, 231, 199)
WALL2 = (244, 214, 170)
CABINET = (94, 150, 148)
CABINET_D = (70, 120, 118)
COUNTER_TOP = (146, 96, 62)
COUNTER = (110, 69, 44)
FLOOR = (222, 183, 140)
DOG = (232, 176, 106)
DOG_LIGHT = (250, 222, 178)
DOG_DARK = (146, 92, 52)
COLLAR = (214, 62, 62)
GOLD = (250, 199, 64)
RAC = (128, 134, 146)
RAC_DARK = (74, 78, 92)
RAC_LIGHT = (226, 228, 232)
CREAM = (255, 246, 226)
PINK = (244, 130, 140)
RED = (214, 62, 62)
COOKIE = (196, 132, 72)
COOKIE_D = (120, 72, 36)
CHEESE = (250, 199, 64)
GLASS = (178, 222, 228)
SACK = (164, 120, 78)
GREEN = (110, 178, 110)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def fill_all(self, color):
        r, g, b = color
        row = bytes((r, g, b)) * CW
        for y in range(CH):
            self.px[y * CW * 3:(y + 1) * CW * 3] = row

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        r, g, b = color
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        self.px[base:base + n * 3] = bytes((r, g, b)) * n

    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color)

    def rrect(self, x, y, w, h, rad, color):
        # rounded rect via scanlines
        for yy in range(int(y * SS), int((y + h) * SS)):
            fy = yy / SS
            dy = 0.0
            if fy < y + rad:
                dy = (y + rad) - fy
            elif fy > y + h - rad:
                dy = fy - (y + h - rad)
            inset = 0.0
            if dy > 0:
                inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy))
            self._span(yy, int((x + inset) * SS), int((x + w - inset) * SS) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        if rot == 0.0:
            for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
                fy = yy / SS
                t = (fy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self._span(yy, int((cx - dx) * SS), int((cx + dx) * SS), color)
        else:
            # rotated: bounding box + point test (small shapes only)
            rad = max(rx, ry)
            cosr, sinr = math.cos(rot), math.sin(rot)
            for yy in range(int((cy - rad) * SS), int((cy + rad) * SS) + 1):
                fy = yy / SS
                run_start = None
                for xx in range(int((cx - rad) * SS), int((cx + rad) * SS) + 1):
                    fx = xx / SS
                    dx, dy = fx - cx, fy - cy
                    lx = dx * cosr + dy * sinr
                    ly = -dx * sinr + dy * cosr
                    inside = (lx / rx) ** 2 + (ly / ry) ** 2 <= 1.0
                    if inside and run_start is None:
                        run_start = xx
                    elif not inside and run_start is not None:
                        self._span(yy, run_start, xx - 1, color)
                        run_start = None
                if run_start is not None:
                    self._span(yy, run_start, int((cx + rad) * SS), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            fy = yy / SS + 0.25 / SS
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), color)

    def line(self, x1, y1, x2, y2, width, color):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist * SS))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def polyline(self, pts, width, color):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) * SS / 2))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    # outlined variants
    def o_ellipse(self, cx, cy, rx, ry, color, ow=7, rot=0.0):
        self.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
        self.ellipse(cx, cy, rx - ow / 2, ry - ow / 2, color, rot)

    def o_rrect(self, x, y, w, h, rad, color, ow=7):
        self.rrect(x - ow / 2, y - ow / 2, w + ow, h + ow, rad + ow / 2, INK)
        self.rrect(x + ow / 2, y + ow / 2, w - ow, h - ow, max(2, rad - ow / 2), color)

    def o_polygon(self, pts, color, ow=7):
        self.polygon(pts, color)
        closed = list(pts) + [pts[0]]
        self.polyline(closed, ow, INK)


def cookie(c, cx, cy, r):
    c.o_ellipse(cx, cy, r, r * 0.94, COOKIE, 6)
    for dx, dy in [(-0.4, -0.3), (0.25, -0.45), (0.45, 0.2), (-0.15, 0.35), (-0.55, 0.25), (0.1, 0.05)]:
        c.circle(cx + dx * r, cy + dy * r, max(3.5, r * 0.13), COOKIE_D)


def draw():
    c = Canvas()
    c.fill_all(WALL)

    # --- kitchen background ---
    # wall tiles hint (subtle horizontal bands)
    for y in range(330, 620, 72):
        c.rect(0, y, 1024, 4, WALL2)
    # upper cabinets
    for x in (36, 286, 536, 786):
        c.o_rrect(x, 36, 204, 210, 16, CABINET, 8)
        c.rrect(x + 22, 58, 160, 166, 12, CABINET_D)
        c.rrect(x + 34, 70, 136, 142, 10, CABINET)
        c.circle(x + 182, 141, 10, GOLD)
        c.circle(x + 182, 141, 10, GOLD)
    # hanging pan + utensil silhouettes (simple, wordless)
    c.line(120, 262, 120, 300, 10, INK)
    c.o_ellipse(120, 338, 44, 40, RAC_DARK, 7)
    c.o_ellipse(120, 338, 30, 26, RAC, 4)
    c.line(905, 262, 905, 330, 9, INK)
    c.o_ellipse(905, 362, 26, 34, RAC, 6)

    # floor
    c.rect(0, 900, 1024, 124, FLOOR)
    c.rect(0, 900, 1024, 8, COUNTER)

    # --- counter (right side, raccoon stands on it) ---
    c.o_rrect(470, 612, 554, 46, 10, COUNTER_TOP, 8)
    c.rect(492, 658, 510, 246, COUNTER)
    for x in (520, 700, 862):
        c.o_rrect(x, 684, 140, 190, 12, (128, 82, 52), 7)
        c.circle(x + 70, 712, 9, GOLD)

    # snack sack on counter (bulging, behind raccoon)
    c.o_ellipse(918, 556, 66, 62, SACK, 8)
    c.o_polygon([(884, 512), (952, 512), (936, 472), (900, 472)], SACK, 7)
    c.line(886, 512, 950, 512, 9, COOKIE_D)
    cookie(c, 918, 466, 30)
    c.o_ellipse(884, 478, 22, 16, CHEESE, 6, rot=-0.4)

    # tipped cookie jar on counter, mouth toward raccoon, cookies spilling
    c.o_rrect(472, 498, 124, 88, 22, GLASS, 8)
    c.rrect(486, 510, 96, 64, 16, (210, 238, 242))
    cookie(c, 518, 544, 27)
    cookie(c, 564, 538, 24)
    c.o_ellipse(600, 542, 14, 44, (140, 196, 204), 7)  # jar mouth rim
    # spilled snacks trail
    cookie(c, 688, 606, 22)
    cookie(c, 726, 614, 18)
    # cheese wedge
    # cupcake
    c.o_polygon([(946, 612), (1002, 612), (990, 566), (958, 566)], PINK, 7)
    c.o_ellipse(974, 560, 34, 24, CREAM, 7)
    c.circle(974, 532, 13, RED)
    c.line(974, 522, 986, 504, 6, GREEN)

    # --- DOG (big, left, standing on hind legs, boosting raccoon) ---
    # tail wagging: tail + motion arcs
    tail_pts = [(250, 775), (205, 738), (165, 730), (138, 758), (128, 800), (134, 848), (155, 885), (175, 898)]
    c.polyline(tail_pts, 42, INK)
    c.polyline(tail_pts, 27, DOG)
    for r in (152, 192):
        c.arc(235, 745, r, r * 1.18, math.radians(162), math.radians(202), 9, INK)
    # hind legs + feet
    c.o_ellipse(268, 856, 52, 78, DOG, 8, rot=0.25)
    c.o_ellipse(420, 856, 52, 78, DOG, 8, rot=-0.25)
    c.o_ellipse(238, 930, 66, 30, DOG_LIGHT, 8)
    c.o_ellipse(452, 930, 66, 30, DOG_LIGHT, 8)
    for fx in (214, 246, 428, 460):
        c.line(fx, 916, fx, 940, 6, INK)
    # body
    c.o_ellipse(345, 690, 138, 185, DOG, 9)
    c.o_ellipse(355, 725, 88, 132, DOG_LIGHT, 0)
    # far arm: reaching up, paw flat under raccoon's foot (the boost!)
    c.line(438, 610, 618, 622, 62, INK)
    c.line(438, 610, 618, 622, 46, DOG)
    c.o_ellipse(648, 622, 46, 24, DOG_LIGHT, 8)  # boosting paw platform
    # near arm: thumbs-up-ish proud paw
    c.line(262, 620, 150, 545, 62, INK)
    c.line(262, 620, 150, 545, 46, DOG)
    c.o_ellipse(142, 528, 42, 42, DOG_LIGHT, 8)
    c.o_ellipse(166, 482, 18, 36, DOG_LIGHT, 7, rot=-0.15)  # thumb up
    for dx in (-22, 0, 22):
        c.line(142 + dx, 508, 142 + dx, 532, 6, INK)
    # collar + tag (guard dog!)
    c.arc(345, 512, 108, 62, math.radians(15), math.radians(165), 34, INK)
    c.arc(345, 512, 108, 62, math.radians(15), math.radians(165), 22, COLLAR)
    c.o_ellipse(345, 578, 24, 24, GOLD, 6)
    c.circle(345, 578, 7, (196, 146, 32))
    # head
    c.o_ellipse(345, 368, 150, 138, DOG, 9)
    # floppy ears
    c.o_ellipse(212, 372, 46, 104, DOG_DARK, 8, rot=0.28)
    c.o_ellipse(478, 372, 46, 104, DOG_DARK, 8, rot=-0.28)
    c.o_ellipse(220, 386, 24, 74, (172, 116, 70), 0, rot=0.28)
    c.o_ellipse(470, 386, 24, 74, (172, 116, 70), 0, rot=-0.28)
    # muzzle
    c.o_ellipse(345, 442, 92, 66, DOG_LIGHT, 7)
    # huge beaming open grin with tongue
    c.o_ellipse(345, 462, 64, 40, (120, 44, 44), 7)
    c.ellipse(345, 486, 36, 20, PINK)
    c.line(345, 472, 345, 498, 5, (214, 96, 108))
    c.rrect(306, 430, 78, 17, 7, WHITE)  # top teeth inside grin
    c.line(306, 447, 384, 447, 4, INK)
    for tx in (332, 358):
        c.line(tx, 432, tx, 446, 4, INK)
    # nose
    c.o_ellipse(345, 404, 34, 24, INK, 0)
    c.ellipse(333, 396, 11, 7, (110, 96, 92))
    # eyes squeezed shut with pride (happy arcs) + raised brows
    c.arc(268, 352, 34, 26, math.radians(195), math.radians(345), 11, INK)
    c.arc(422, 352, 34, 26, math.radians(195), math.radians(345), 11, INK)
    c.arc(268, 322, 38, 24, math.radians(205), math.radians(335), 9, DOG_DARK)
    c.arc(422, 322, 38, 24, math.radians(205), math.radians(335), 9, DOG_DARK)
    # blush
    c.ellipse(238, 424, 26, 15, (246, 168, 150))
    c.ellipse(452, 424, 26, 15, (246, 168, 150))
    # guard cap perched jauntily (tiny, proud)
    c.o_ellipse(345, 248, 104, 40, CABINET_D, 8)
    c.o_polygon([(252, 262), (438, 262), (478, 292), (212, 292)], CABINET, 7)
    c.o_ellipse(345, 252, 20, 16, GOLD, 5)

    # --- RACCOON (on counter, foot on dog's paw, dragging huge cookie) ---
    # striped tail curling behind
    c.arc(838, 540, 74, 92, math.radians(-70), math.radians(95), 44, INK)
    c.arc(838, 540, 74, 92, math.radians(-70), math.radians(95), 30, RAC)
    for a_deg in (-38, 2, 42, 78):
        a = math.radians(a_deg)
        x, y = 838 + 74 * math.cos(a), 540 + 92 * math.sin(a)
        c.line(x - 13, y - 6, x + 13, y + 6, 13, RAC_DARK)
    # legs: one foot planted on dog's boosting paw, one on counter
    c.line(706, 560, 662, 606, 40, INK)
    c.line(706, 560, 662, 606, 27, RAC)
    c.o_ellipse(652, 612, 30, 15, RAC_DARK, 6)
    c.line(768, 566, 782, 606, 40, INK)
    c.line(768, 566, 782, 606, 27, RAC)
    c.o_ellipse(790, 612, 30, 15, RAC_DARK, 6)
    # body leaning into the heist
    c.o_ellipse(738, 498, 82, 88, RAC, 8, rot=-0.18)
    c.o_ellipse(726, 522, 50, 58, RAC_LIGHT, 0, rot=-0.18)
    # arm dragging oversized cookie
    c.line(692, 512, 616, 548, 38, INK)
    c.line(692, 512, 616, 548, 25, RAC)
    cookie(c, 578, 566, 52)
    c.o_ellipse(620, 546, 20, 17, RAC_DARK, 6)
    # other arm hugging a cupcake to its chest
    c.line(782, 500, 742, 548, 38, INK)
    c.line(782, 500, 742, 548, 25, RAC)
    c.o_polygon([(716, 566), (760, 566), (752, 530), (724, 530)], PINK, 6)
    c.o_ellipse(738, 526, 26, 17, CREAM, 6)
    c.circle(738, 506, 10, RED)
    c.o_ellipse(748, 552, 18, 15, RAC_DARK, 6)
    # head
    c.o_ellipse(724, 384, 80, 72, RAC, 8)
    # ears
    c.o_polygon([(656, 352), (646, 288), (712, 316)], RAC, 7)
    c.o_polygon([(792, 352), (802, 288), (736, 316)], RAC, 7)
    c.polygon([(666, 338), (660, 306), (694, 322)], (196, 150, 152))
    c.polygon([(782, 338), (788, 306), (754, 322)], (196, 150, 152))
    # face mask (bandit!) + light muzzle/cheeks stuffed full
    c.o_ellipse(724, 428, 56, 40, RAC_LIGHT, 6)
    c.ellipse(676, 442, 30, 24, RAC_LIGHT)
    c.ellipse(772, 442, 30, 24, RAC_LIGHT)
    c.o_polygon([(648, 372), (800, 372), (786, 416), (724, 402), (662, 416)], RAC_DARK, 6)
    # smug half-lidded eyes looking sideways at viewer
    for ex in (692, 756):
        c.ellipse(ex, 392, 15, 13, WHITE)
        c.circle(ex - 5, 394, 7, INK)
        c.circle(ex - 7, 390, 2.5, WHITE)
        c.line(ex - 16, 380, ex + 16, 380, 8, INK)  # heavy lid
    # nose + smug stuffed-cheek grin, cookie crumbs
    c.o_ellipse(724, 424, 15, 11, INK, 0)
    c.arc(724, 436, 30, 18, math.radians(25), math.radians(140), 7, INK)
    c.circle(694, 456, 5, COOKIE_D)
    c.circle(756, 452, 4, COOKIE_D)
    c.circle(724, 462, 4, COOKIE)

    # cheese wedge spilled in foreground on counter edge
    c.o_polygon([(472, 618), (552, 618), (552, 562)], CHEESE, 7)
    c.circle(526, 600, 9, (232, 172, 44))
    c.circle(500, 608, 6, (232, 172, 44))
    c.circle(538, 580, 5, (232, 172, 44))

    # sparkle accents (pride / delight)
    for sx, sy, s in [(64, 436, 15), (560, 300, 16), (880, 300, 18), (88, 612, 13)]:
        c.polygon([(sx, sy - s), (sx + s * 0.28, sy - s * 0.28), (sx + s, sy),
                   (sx + s * 0.28, sy + s * 0.28), (sx, sy + s),
                   (sx - s * 0.28, sy + s * 0.28), (sx - s, sy),
                   (sx - s * 0.28, sy - s * 0.28)], GOLD)

    return c


def downsample(c):
    out = bytearray(W * H * 3)
    src = c.px
    for y in range(H):
        for x in range(W):
            i00 = ((y * SS) * CW + x * SS) * 3
            i01 = i00 + 3
            i10 = i00 + CW * 3
            i11 = i10 + 3
            o = (y * W + x) * 3
            for ch in range(3):
                out[o + ch] = (src[i00 + ch] + src[i01 + ch] +
                               src[i10 + ch] + src[i11 + ch] + 2) // 4
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(downsample(draw()))
    path = os.path.join(out_dir, "entry.png")
    try:
        os.unlink(path)
    except OSError:
        pass
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
