#!/usr/bin/env python3
"""news-image-20261203: draws a one-page newspaper front page (1024x1024)
summing up the world news of Thursday 3 December 2026, pixel by pixel,
using only the Python standard library. Writes /output/entry.png.
All artwork is procedural; the bitmap font below is hand-written.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---- palette ----
PAPER = (247, 243, 232)
PAPER2 = (238, 232, 214)
INK = (18, 18, 18)
RED = (176, 32, 32)
NAVY = (16, 44, 84)
NAVY2 = (24, 64, 116)
GOLD = (212, 160, 32)
GREY = (110, 110, 108)
WHITE = (255, 255, 255)
SKY = (135, 190, 225)
SKY2 = (90, 150, 200)
GREEN = (34, 120, 60)
ORANGE = (224, 110, 20)
DARK = (40, 40, 44)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.clip = None  # (x0, y0, x1, y1) or None
        self.px = bytearray(w * h * 3)
        self.rect(0, 0, w, h, bg)

    def set_clip(self, x, y, w, h):
        self.clip = (x, y, x + w, y + h)

    def clear_clip(self):
        self.clip = None

    def set(self, x, y, c):
        if self.clip is not None:
            if not (self.clip[0] <= x < self.clip[2] and self.clip[1] <= y < self.clip[3]):
                return
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if self.clip is not None:
            x0 = max(x0, self.clip[0])
            y0 = max(y0, self.clip[1])
            x1 = min(x1, self.clip[2])
            y1 = min(y1, self.clip[3])
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = c
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.rect(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for dy in range(-r, r + 1):
                dx = int(math.sqrt(max(0, r * r - dy * dy)))
                self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)
        else:
            steps = max(24, int(2 * math.pi * r))
            for i in range(steps):
                a = 2 * math.pi * i / steps
                self.set(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), c)

    def ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            dx = int(rx * math.sqrt(max(0.0, 1.0 - (dy * dy) / float(ry * ry))))
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def triangle(self, p0, p1, p2, c):
        pts = sorted([p0, p1, p2], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        def interp(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / float(yb - ya)
        for y in range(y0, y2 + 1):
            if y < y1:
                xa = interp(x0, y0, x2, y2, y)
                xb = interp(x0, y0, x1, y1, y)
            else:
                xa = interp(x0, y0, x2, y2, y)
                xb = interp(x1, y1, x2, y2, y)
            xlo, xhi = int(min(xa, xb)), int(max(xa, xb))
            self.rect(xlo, y, xhi - xlo + 1, 1, c)

    def polygon(self, pts, c):
        # scanline fill, even-odd
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (x1 - x0) * (y - y0) / float(y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, int(xs[j + 1]) - int(xs[j]) + 1, 1, c)

    def vgrad(self, x, y, w, h, c0, c1):
        for i in range(h):
            t = i / max(1, h - 1)
            c = (int(c0[0] + (c1[0] - c0[0]) * t),
                 int(c0[1] + (c1[1] - c0[1]) * t),
                 int(c0[2] + (c1[2] - c0[2]) * t))
            self.rect(x, y + i, w, 1, c)

    def star(self, cx, cy, r, c, rot=-math.pi / 2):
        pts = []
        for i in range(10):
            ang = rot + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.42
            pts.append((int(cx + rr * math.cos(ang)), int(cy + rr * math.sin(ang))))
        self.polygon(pts, c)

    def frame(self, x, y, w, h, c, t=2):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", comp) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---- hand-written 5x7 bitmap font (uppercase, digits, punctuation) ----
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "\u2022": ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
    ">": ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
}

CHAR_W = 6  # advance per character, in font units


def text_width(s, scale):
    return len(s) * CHAR_W * scale - scale


def draw_text(cv, x, y, s, scale, color, align="left"):
    w = text_width(s, scale)
    if align == "center":
        x -= w // 2
    elif align == "right":
        x -= w
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT["?"])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    cv.rect(cx + c * scale, y + r * scale, scale, scale, color)
        cx += CHAR_W * scale
    return w


def wrap_text(s, scale, maxw):
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_block(cv, x, y, s, scale, color, maxw, leading=None):
    """Draw wrapped text; returns total height used."""
    if leading is None:
        leading = 7 * scale + 3
    lines = wrap_text(s, scale, maxw)
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * leading, ln, scale, color)
    return len(lines) * leading


# ---- pictograms: each draws inside (x, y, w, h) ----

def pic_lead(cv, x, y, w, h):
    """Beijing: sky, sun, mountains, Great Wall, China + N. Korea flags."""
    cv.vgrad(x, y, w, h, (168, 208, 235), (226, 238, 246))
    cv.circle(x + int(w * 0.82), y + int(h * 0.24), max(8, h // 6), (240, 190, 60))
    # mountains
    cv.polygon([(x, y + h), (x + int(w * 0.30), y + int(h * 0.42)),
                (x + int(w * 0.55), y + h)], (120, 150, 110))
    cv.polygon([(x + int(w * 0.42), y + h), (x + int(w * 0.72), y + int(h * 0.36)),
                (x + w, y + h)], (96, 128, 92))
    # wall zigzag across the lower third
    base = y + int(h * 0.78)
    pts = []
    seg = w // 6
    for i in range(7):
        pts.append((x + i * seg, base - (10 if i % 2 == 0 else 26)))
    for i in range(6):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], (122, 84, 52), 7)
    # wall towers
    for tx in (x + int(w * 0.12), x + int(w * 0.52), x + int(w * 0.86)):
        cv.rect(tx - 9, base - 34, 18, 34, (122, 84, 52))
        cv.rect(tx - 11, base - 40, 22, 7, (96, 64, 40))
        cv.rect(tx - 3, base - 30, 6, 8, (40, 30, 20))
    cv.rect(x, base + 4, w, h - (base + 4 - y), (84, 122, 74))
    # flag poles with China (left) and North Korea (right) flags
    pole_y = y + 8
    cv.vline(x + 14, pole_y, 34, INK, 2)
    cv.rect(x + 16, pole_y, 44, 24, (222, 32, 32))
    cv.star(x + 28, pole_y + 9, 6, (255, 222, 0))
    cv.circle(x + 46, pole_y + 5, 1, (255, 222, 0))
    cv.circle(x + 50, pole_y + 11, 1, (255, 222, 0))
    cv.circle(x + 46, pole_y + 17, 1, (255, 222, 0))
    cv.circle(x + 40, pole_y + 20, 1, (255, 222, 0))
    cv.vline(x + w - 16, pole_y, 34, INK, 2)
    cv.rect(x + w - 62, pole_y, 44, 24, (222, 32, 32))
    cv.rect(x + w - 62, pole_y, 44, 4, (30, 80, 180))
    cv.rect(x + w - 62, pole_y + 20, 44, 4, (30, 80, 180))
    cv.circle(x + w - 40, pole_y + 12, 7, WHITE)
    cv.circle(x + w - 40, pole_y + 12, 5, (222, 32, 32))
    cv.star(x + w - 40, pole_y + 12, 4, WHITE)


def pic_parliament(cv, x, y, w, h):
    """New Delhi: parliament building with dome + tricolour flag, vote tally."""
    cv.vgrad(x, y, w, h, (214, 228, 240), (240, 240, 232))
    # tricolour flag on a pole at left
    cv.vline(x + 10, y + 8, 30, INK, 2)
    cv.rect(x + 12, y + 8, 30, 7, (255, 153, 51))
    cv.rect(x + 12, y + 15, 30, 7, WHITE)
    cv.rect(x + 12, y + 22, 30, 7, (19, 136, 8))
    cv.circle(x + 27, y + 18, 3, NAVY2, fill=False)
    # building
    bx, by = x + int(w * 0.18), y + int(h * 0.42)
    bw, bh = int(w * 0.64), int(h * 0.42)
    cv.rect(bx, by, bw, bh, (196, 172, 138))
    cv.rect(bx - 6, by + bh - 8, bw + 12, 8, (160, 134, 100))
    # dome
    cv.ellipse(bx + bw // 2, by, bw // 4, int(h * 0.20), (150, 110, 70))
    cv.rect(bx + bw // 2 - 2, by - int(h * 0.20) - 6, 4, 8, GOLD)
    # columns
    for i in range(5):
        cxp = bx + 8 + i * ((bw - 16) // 4)
        cv.rect(cxp, by + 8, 6, bh - 8, (232, 214, 178))
    # vote tally bar
    ty = y + h - 16
    cv.rect(x + 8, ty, w - 16, 10, (220, 220, 214))
    cv.rect(x + 8, ty, int((w - 16) * 363 / 529), 10, GREEN)
    cv.rect(x + 8 + int((w - 16) * 363 / 529), ty, 2, 10, WHITE)


def pic_space(cv, x, y, w, h):
    """Low orbit: Earth arc, satellite, beam."""
    cv.rect(x, y, w, h, (10, 16, 40))
    for sx, sy in ((8, 10), (30, 26), (52, 8), (74, 30), (20, 44), (88, 12), (96, 40)):
        if sx < w and sy < h:
            cv.rect(x + sx, y + sy, 2, 2, WHITE)
    # Earth arc at bottom (clipped to the panel by the caller)
    cv.circle(x + w // 2, y + h + 62, 82, (40, 110, 200))
    cv.rect(x, y + h - 14, w, 14, (30, 90, 170))
    cv.rect(x, y + h - 14, w, 3, (90, 170, 230))
    # satellite
    sx, sy = x + int(w * 0.55), y + int(h * 0.30)
    cv.rect(sx - 26, sy - 4, 18, 8, (40, 90, 170))
    cv.rect(sx + 8, sy - 4, 18, 8, (40, 90, 170))
    cv.rect(sx - 8, sy - 7, 16, 14, (200, 200, 200))
    cv.rect(sx - 8, sy - 7, 16, 3, GOLD)
    cv.circle(sx + 14, sy - 10, 3, WHITE, fill=False)
    # beam down to Earth
    cv.line(sx, sy + 8, x + int(w * 0.45), y + h - 16, (255, 220, 80), 3)
    cv.circle(x + int(w * 0.45), y + h - 16, 5, (255, 220, 80))


def pic_strikes(cv, x, y, w, h):
    """Kyiv / Kharkiv: skyline, explosions, smoke."""
    cv.vgrad(x, y, w, h, (70, 70, 84), (150, 140, 130))
    # skyline
    base = y + h - 18
    heights = (0.42, 0.60, 0.34, 0.55, 0.46, 0.66, 0.38)
    bw = w // 7
    for i, hf in enumerate(heights):
        bh = int(h * hf)
        cv.rect(x + i * bw + 2, base - bh, bw - 4, bh, (44, 44, 52))
        for wy in range(base - bh + 8, base - 6, 12):
            cv.rect(x + i * bw + 6, wy, 4, 5, (240, 200, 90))
    cv.rect(x, base, w, 18, (30, 30, 36))
    # explosion bursts
    for ex, ey, er in ((int(w * 0.28), int(h * 0.30), 16),
                       (int(w * 0.72), int(h * 0.22), 20)):
        cv.star(x + ex, y + ey, er, (255, 170, 30))
        cv.star(x + ex, y + ey, er // 2, (255, 230, 120))
    # smoke
    for sx, sy, sr in ((int(w * 0.28), int(h * 0.16), 10),
                       (int(w * 0.72), int(h * 0.10), 12),
                       (int(w * 0.55), int(h * 0.14), 8)):
        cv.circle(x + sx, y + sy, sr, (120, 118, 112))
        cv.circle(x + sx + 8, y + sy + 3, sr - 3, (140, 138, 132))


def pic_boat(cv, x, y, w, h):
    """Mauritania: capsized boat, waves, life ring."""
    cv.vgrad(x, y, w, h, (150, 200, 230), (210, 228, 240))
    cv.circle(x + int(w * 0.80), y + int(h * 0.20), 12, (245, 210, 90))
    # sea
    sy = y + int(h * 0.55)
    cv.rect(x, sy, w, h - (sy - y), (28, 96, 160))
    for i in range(4):
        wx = x + 6 + i * (w // 4)
        cv.ellipse(wx, sy + 10 + (i % 2) * 14, 26, 5, (120, 180, 220))
    # capsized hull (upside down)
    hx, hy = x + int(w * 0.30), sy - 6
    cv.polygon([(hx, hy), (hx + 64, hy), (hx + 56, hy - 16), (hx + 8, hy - 16)],
               (120, 72, 40))
    cv.rect(hx + 4, hy - 22, 56, 6, (90, 54, 30))
    cv.line(hx + 14, hy - 22, hx + 10, hy - 34, (90, 54, 30), 3)
    # life ring floating
    cv.circle(x + int(w * 0.74), sy + 22, 13, (240, 90, 30))
    cv.circle(x + int(w * 0.74), sy + 22, 7, (28, 96, 160))
    cv.rect(x + int(w * 0.74) - 13, sy + 19, 26, 6, WHITE)
    cv.rect(x + int(w * 0.74) - 3, sy + 9, 6, 26, WHITE)


def pic_slopaganda(cv, x, y, w, h):
    """Oxford Word of the Year: phone screen + megaphone + AI spark."""
    cv.vgrad(x, y, w, h, (236, 224, 250), (250, 244, 250))
    # phone
    px, py = x + int(w * 0.10), y + int(h * 0.10)
    pw, ph = int(w * 0.44), int(h * 0.78)
    cv.rect(px, py, pw, ph, (30, 30, 38))
    cv.rect(px + 4, py + 4, pw - 8, ph - 8, (245, 245, 250))
    draw_text(cv, px + 10, py + 12, "AI", 3, (150, 40, 180))
    for i in range(3):
        cv.rect(px + 10, py + 40 + i * 10, pw - 20 - i * 8, 4, (170, 170, 180))
    cv.rect(px + 10, py + ph - 16, pw - 20, 6, (150, 40, 180))
    # megaphone
    mx, my = x + int(w * 0.60), y + int(h * 0.30)
    cv.polygon([(mx, my), (mx + 34, my - 16), (mx + 34, my + 16)], (200, 60, 60))
    cv.rect(mx - 12, my - 6, 12, 12, (150, 40, 40))
    cv.rect(mx - 16, my - 6, 4, 12, (120, 30, 30))
    # sound waves
    for i, r in enumerate((8, 14, 20)):
        cv.circle(mx + 40, my, r, (200, 60, 60), fill=False)
    # spark stars
    cv.star(x + int(w * 0.86), y + int(h * 0.16), 7, GOLD)
    cv.star(x + int(w * 0.12), y + int(h * 0.86), 5, GOLD)


def pic_caine(cv, x, y, w, h):
    """Michael Caine: clapperboard, gold star, 1933-2026."""
    cv.vgrad(x, y, w, h, (40, 40, 48), (80, 78, 88))
    # clapperboard
    bx, by = x + int(w * 0.14), y + int(h * 0.22)
    bw, bh = int(w * 0.72), int(h * 0.52)
    cv.rect(bx, by, bw, bh, (24, 24, 28))
    for i in range(5):
        sx = bx + i * (bw // 5)
        cv.polygon([(sx, by), (sx + bw // 10, by), (sx + bw // 10 - 8, by + 12),
                    (sx - 8, by + 12)], WHITE)
    cv.rect(bx, by + 12, bw, 3, WHITE)
    for i in range(3):
        cv.rect(bx + 10, by + 22 + i * 9, bw - 20 - i * 14, 3, (200, 200, 210))
    # gold star above
    cv.star(x + w // 2, y + int(h * 0.14), 12, GOLD)
    cv.star(x + int(w * 0.10), y + int(h * 0.80), 6, GOLD)
    cv.star(x + int(w * 0.90), y + int(h * 0.82), 6, GOLD)


def pic_oil(cv, x, y, w, h):
    """Brent crude: barrel + pumpjack + price tag."""
    cv.vgrad(x, y, w, h, (250, 238, 210), (240, 214, 170))
    # pumpjack silhouette
    jx, jy = x + int(w * 0.72), y + int(h * 0.30)
    cv.polygon([(jx - 26, jy + 34), (jx - 4, jy - 22), (jx + 4, jy - 22),
                (jx + 26, jy + 34)], (60, 56, 50))
    cv.line(jx - 4, jy - 22, jx - 40, jy - 34, (60, 56, 50), 4)
    cv.line(jx + 4, jy - 22, jx + 34, jy - 10, (60, 56, 50), 4)
    cv.circle(jx, jy - 22, 5, (60, 56, 50))
    # barrel
    bx, by = x + int(w * 0.10), y + int(h * 0.34)
    bw, bh = int(w * 0.34), int(h * 0.52)
    cv.rect(bx, by, bw, bh, (40, 44, 52))
    cv.ellipse(bx + bw // 2, by, bw // 2, 6, (70, 76, 86))
    cv.rect(bx, by + bh // 3, bw, 4, (90, 96, 106))
    cv.rect(bx, by + 2 * bh // 3, bw, 4, (90, 96, 106))
    # oil drop
    cv.circle(x + int(w * 0.52), y + int(h * 0.72), 8, (20, 20, 24))
    cv.triangle((x + int(w * 0.52) - 8, y + int(h * 0.72) - 2),
                (x + int(w * 0.52) + 8, y + int(h * 0.72) - 2),
                (x + int(w * 0.52), y + int(h * 0.72) - 18), (20, 20, 24))


def pic_cobalt(cv, x, y, w, h):
    """DR Congo cobalt: mine rock + blue crystals + cart."""
    cv.vgrad(x, y, w, h, (226, 220, 208), (200, 188, 164))
    # rock face
    cv.polygon([(x, y + h), (x + int(w * 0.45), y + int(h * 0.18)),
                (x + w, y + h)], (120, 108, 96))
    cv.polygon([(x + int(w * 0.45), y + int(h * 0.18)),
                (x + int(w * 0.75), y + int(h * 0.45)), (x + w, y + h),
                (x + int(w * 0.30), y + h)], (96, 86, 76))
    # blue crystals
    for cxp, cyp, s in ((0.30, 0.62, 14), (0.48, 0.74, 18), (0.62, 0.60, 12),
                        (0.72, 0.78, 15)):
        px, py = x + int(w * cxp), y + int(h * cyp)
        cv.polygon([(px, py - s), (px + s // 2, py), (px, py + s // 2),
                    (px - s // 2, py)], (30, 90, 200))
        cv.polygon([(px, py - s), (px + s // 2, py), (px, py + s // 2)],
                   (70, 140, 230))
    # mine cart
    cxp, cyp = x + int(w * 0.12), y + int(h * 0.78)
    cv.rect(cxp, cyp, 34, 16, (70, 60, 50))
    cv.circle(cxp + 8, cyp + 18, 5, INK)
    cv.circle(cxp + 26, cyp + 18, 5, INK)
    cv.line(x, cyp + 24, x + w, cyp + 24, (90, 80, 70), 2)


def pic_storm(cv, x, y, w, h):
    """California storm: dark cloud, rain, lightning, flood waves."""
    cv.vgrad(x, y, w, h, (120, 130, 150), (70, 80, 100))
    # cloud
    cy = y + int(h * 0.30)
    for cxp, r in ((0.28, 20), (0.45, 26), (0.62, 22), (0.78, 16)):
        cv.circle(x + int(w * cxp), cy, r, (52, 56, 66))
    cv.rect(x + int(w * 0.16), cy - 4, int(w * 0.68), 20, (52, 56, 66))
    # lightning bolt
    bx = x + int(w * 0.52)
    cv.polygon([(bx, cy + 10), (bx - 12, cy + 34), (bx - 2, cy + 34),
                (bx - 10, cy + 52), (bx + 12, cy + 26), (bx + 2, cy + 26)],
               (255, 220, 60))
    # rain
    for i in range(9):
        rx = x + 10 + i * (w // 9)
        cv.line(rx, cy + 18, rx - 6, cy + 52, (160, 200, 240), 2)
    # flood waves at bottom
    wy = y + h - 18
    for i in range(3):
        cv.ellipse(x + w // 2, wy + i * 6, w // 2 - 6, 5, (40, 110, 190))
        cv.ellipse(x + w // 2, wy + i * 6, w // 2 - 6, 3, (90, 170, 230))


def pic_epstein(cv, x, y, w, h):
    """US House: Capitol dome + released files."""
    cv.vgrad(x, y, w, h, (232, 228, 218), (214, 206, 190))
    # capitol dome
    cxp = x + w // 2
    base = y + int(h * 0.72)
    cv.rect(x + int(w * 0.16), base, int(w * 0.68), 8, (220, 214, 200))
    cv.rect(x + int(w * 0.24), base - 14, int(w * 0.52), 14, (228, 222, 208))
    cv.ellipse(cxp, base - 14, int(w * 0.20), int(h * 0.20), (200, 192, 172))
    cv.rect(cxp - 2, base - 14 - int(h * 0.20) - 8, 4, 10, (160, 150, 130))
    for i in range(5):
        cv.rect(x + int(w * 0.28) + i * int(w * 0.09), base - 12, 5, 12, (180, 172, 152))
    # documents
    dx, dy = x + int(w * 0.08), y + int(h * 0.10)
    cv.rect(dx, dy, 34, 42, WHITE)
    cv.frame(dx, dy, 34, 42, INK, 1)
    for i in range(4):
        cv.rect(dx + 5, dy + 7 + i * 8, 24 - i * 3, 3, (120, 120, 126))
    dx2 = x + int(w * 0.70)
    cv.rect(dx2, dy + 6, 34, 42, WHITE)
    cv.frame(dx2, dy + 6, 34, 42, INK, 1)
    for i in range(4):
        cv.rect(dx2 + 5, dy + 13 + i * 8, 24 - i * 3, 3, (120, 120, 126))
    # red FILES stamp
    sx, sy = x + int(w * 0.36), y + int(h * 0.62)
    cv.frame(sx, sy, 66, 20, RED, 2)
    draw_text(cv, sx + 6, sy + 4, "FILES", 2, RED)


# ---- layout ----

def story_col(cv, x, y, w, kicker, head_lines, deck, pic_fn):
    cv.set_clip(x, y, w, 224)
    draw_text(cv, x, y, kicker, 2, RED)
    pic_fn(cv, x, y + 20, w, 76)
    hy = y + 104
    for ln in head_lines:
        draw_text(cv, x, hy, ln, 3, INK)
        hy += 24
    draw_block(cv, x, hy + 6, deck, 2, INK, w, leading=16)
    cv.clear_clip()


def side_story(cv, x, y, w, kicker, head_lines, deck, pic_fn):
    cv.set_clip(x, y, w, 132)
    pic_fn(cv, x, y + 6, 100, 116)
    tx = x + 112
    tw = w - 112
    draw_text(cv, tx, y + 2, kicker, 2, RED)
    hy = y + 22
    for ln in head_lines:
        draw_text(cv, tx, hy, ln, 3, INK)
        hy += 24
    draw_block(cv, tx, hy + 4, deck, 2, INK, tw, leading=17)
    cv.clear_clip()


def build():
    cv = Canvas(W, H, PAPER)
    cv.frame(8, 8, 1008, 1008, INK, 3)

    # masthead
    draw_text(cv, W // 2, 22, "THE WORLD IN ONE DAY", 7, INK, align="center")
    cv.rect(16, 80, 992, 38, RED)
    draw_text(cv, W // 2, 92, "THURSDAY \u2022 3 DECEMBER 2026", 4, WHITE, align="center")
    cv.hline(16, 126, 992, INK, 2)
    cv.hline(16, 130, 992, INK, 1)

    # ---- lead story (left) ----
    cv.set_clip(20, 136, 580, 268)
    draw_text(cv, 20, 138, "LEAD STORY - ASIA", 2, RED)
    pic_lead(cv, 20, 158, 580, 100)
    draw_text(cv, 20, 266, "KIM MEETS XI IN", 5, INK)
    draw_text(cv, 20, 304, "BEIJING", 5, INK)
    draw_block(cv, 20, 346, "KIM JONG UN IN BEIJING FOR HIS FIRST STATE "
               "VISIT TO CHINA IN 15 YEARS. XI PLEDGES CLOSER TIES.",
               2, INK, 580, leading=17)
    cv.clear_clip()

    # ---- right column ----
    cv.vline(608, 136, 264, GREY, 1)
    side_story(cv, 616, 136, 388, "INDIA",
               ["INDIA VOTES", "FOR 850 SEATS"],
               "BILLS PASS 363-166. SEATS 790 TO 850. A THIRD FOR WOMEN.",
               pic_parliament)
    cv.hline(616, 268, 388, GREY, 1)
    side_story(cv, 616, 272, 388, "SPACE",
               ["CHINA TESTS", "SPACE WEAPON"],
               "SECRET LOW-ORBIT TEST IN OCTOBER. U.S. OFFICIALS CONFIRM IT.",
               pic_space)

    # ---- divider + rows of four ----
    cv.hline(16, 412, 992, INK, 2)
    cv.hline(16, 652, 992, INK, 1)
    for vx in (258, 504, 750):
        cv.vline(vx, 424, 452, GREY, 1)

    cols2 = [
        (20, "WAR IN UKRAINE", ["MISSILES HIT", "KYIV, KHARKIV"],
         "UK ENVOY HOME HIT. 8 DEAD IN KYIV. 6 DEAD IN KHARKIV.",
         pic_strikes),
        (266, "MIGRANT BOAT", ["BOAT SINKS", "MAURITANIA"],
         "SCORES DEAD, DOZENS MISSING AS A MIGRANT BOAT OVERTURNS.",
         pic_boat),
        (512, "WORD OF THE YEAR", ["OXFORD PICKS", '"SLOPAGANDA"'],
         "AI-MADE ONLINE PROPAGANDA IS OXFORD'S WORD OF 2026.",
         pic_slopaganda),
        (758, "OBITUARY", ["MICHAEL CAINE", "DIES AT 93"],
         "TWO-TIME OSCAR WINNER. TRIBUTES POUR IN FOR THE SCREEN LEGEND.",
         pic_caine),
    ]
    for x, kicker, heads, deck, fn in cols2:
        story_col(cv, x, 424, 232, kicker, heads, deck, fn)

    cols3 = [
        (20, "ENERGY", ["OIL ABOVE $96", "A BARREL"],
         "BRENT JUMPS AS HORMUZ SHIPPING FEARS GROW.", pic_oil),
        (266, "MINING - CONGO", ["COBALT EXPORT", "HALTED"],
         "WORLD'S TOP PRODUCER STOPS EXPORTS TO LIFT PRICES.", pic_cobalt),
        (512, "WEATHER - U.S.", ["STORM HITS", "CALIFORNIA"],
         "LIFE-THREATENING FLASH-FLOOD WARNINGS IN LOS ANGELES.", pic_storm),
        (758, "U.S. POLITICS", ["HOUSE ACTS ON", "EPSTEIN FILES"],
         "BILL FORCES RELEASE OF MORE EPSTEIN FILES.", pic_epstein),
    ]
    for x, kicker, heads, deck, fn in cols3:
        story_col(cv, x, 660, 232, kicker, heads, deck, fn)

    # ---- markets strip ----
    cv.rect(16, 888, 992, 48, NAVY)
    draw_text(cv, W // 2, 906,
              "MARKETS: BRENT CRUDE ABOVE $96 - SENSEX -852 TO 83,630 - INDIA GDP +7.9%",
              2, WHITE, align="center")

    # ---- also today ----
    line1a = "ALSO TODAY: "
    line1b = "TRIBUTES TO BUFFETT GO ON - ESTONIA SHUTS BORDER WITH RUSSIA"
    w1 = text_width(line1a + line1b, 2)
    x1 = (W - w1) // 2
    draw_text(cv, x1, 950, line1a, 2, RED)
    draw_text(cv, x1 + text_width(line1a, 2), 950, line1b, 2, INK)
    draw_text(cv, W // 2, 974,
              "INDIA-NZ TEST DRAWN - UN PROBE ON LEBANON - PNG SAYS NO TO BOUGAINVILLE",
              2, INK, align="center")
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = write_png(build(), path)
    print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
