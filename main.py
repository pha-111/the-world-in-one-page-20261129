#!/usr/bin/env python3
"""Draw a 1024x1024 newspaper front page summing up the world news of
Sunday 29 November 2026, and write it to $MAKEFUN_OUTPUT_DIR/entry.png.

Drawn from scratch with the Python standard library only: a hand-written
5x7 bitmap font, a small vector drawing layer, and a from-scratch PNG
encoder (zlib + struct). No network access, no files read, no randomness,
so every run writes identical bytes.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 characters ('1' = ink).
# Written by hand for this program: capitals, lower case, digits, punctuation.
# ---------------------------------------------------------------------------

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
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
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
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
}

ADV = 6  # character advance in font units (5 glyph + 1 space)


def text_width(text, scale):
    """Pixel width of text at the given scale (no trailing space)."""
    if not text:
        return 0
    return (len(text) * ADV - 1) * scale


def wrap_words(text, max_width, scale):
    """Split text into lines that fit max_width pixels at scale."""
    lines = []
    for word in text.split(" "):
        if not lines:
            lines.append(word)
            continue
        trial = lines[-1] + " " + word
        if text_width(trial, scale) <= max_width:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


# ---------------------------------------------------------------------------
# Colours.
# ---------------------------------------------------------------------------

PAPER = (247, 243, 232)
INK = (24, 24, 24)
RED = (158, 28, 28)
SKY = (214, 226, 232)
NAVY = (38, 68, 96)
NAVY_DARK = (28, 52, 76)
GREY = (110, 110, 108)
SMOKE = (150, 148, 142)
ORANGE = (214, 110, 28)
WHITE = (250, 250, 248)
GOLD = (196, 148, 44)
BLUE = (40, 80, 160)
GREEN = (20, 110, 60)
FLAG_RED = (170, 21, 27)
FLAG_YELLOW = (252, 209, 22)
GROUND = (226, 222, 210)
RULE = (200, 196, 184)


# ---------------------------------------------------------------------------
# Canvas: an RGB pixel buffer with simple vector drawing and text.
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(bytes(bg) * (w * h))

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def fill(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            self.buf[base:base + len(row)] = row

    def hline(self, x, y, w, color, thick=1):
        self.fill(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        """Filled disc."""
        for dy in range(-r, r + 1):
            half = int(math.sqrt(r * r - dy * dy))
            self.fill(cx - half, cy + dy, 2 * half + 1, 1, color)

    def ring(self, cx, cy, r, color):
        """Thin circle outline."""
        for a in range(360):
            ang = math.radians(a)
            self.px(cx + int(r * math.cos(ang)), cy + int(r * math.sin(ang)), color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        """Filled triangle, scanline fill."""
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            if y < by:
                t1 = (y - ay) / (by - ay) if by != ay else 0.0
                xa = ax + (bx - ax) * t1
            else:
                t1 = (y - by) / (cy - by) if cy != by else 0.0
                xa = bx + (cx - bx) * t1
            t2 = (y - ay) / (cy - ay)
            xb = ax + (cx - ax) * t2
            lo, hi = int(min(xa, xb)), int(max(xa, xb))
            self.fill(lo, y, hi - lo + 1, 1, color)

    def burst(self, cx, cy, r, color):
        """Starburst: filled disc plus radiating spikes."""
        self.disc(cx, cy, r // 2, color)
        for k in range(8):
            ang = math.radians(k * 45)
            x1 = cx + int((r // 2) * math.cos(ang))
            y1 = cy + int((r // 2) * math.sin(ang))
            x2 = cx + int(r * math.cos(ang))
            y2 = cy + int(r * math.sin(ang))
            self.line(x1, y1, x2, y2, color)
            self.line(x1 + 1, y1, x2 + 1, y2, color)

    # -- text ---------------------------------------------------------------
    def glyph(self, x, y, ch, scale, color):
        rows = FONT.get(ch)
        if rows is None:
            rows = FONT["?"]
        for r in range(7):
            row = rows[r]
            for c in range(5):
                if row[c] == "1":
                    self.fill(x + c * scale, y + r * scale, scale, scale, color)

    def text(self, x, y, s, scale, color, bold=False):
        cx = x
        for ch in s:
            self.glyph(cx, y, ch, scale, color)
            if bold:
                self.glyph(cx + 1, y, ch, scale, color)
            cx += ADV * scale
        return cx

    def text_center(self, x, y, w, s, scale, color, bold=False):
        tw = text_width(s, scale) + (scale if bold else 0)
        return self.text(x + (w - tw) // 2, y, s, scale, color, bold)

    def para(self, x, y, w, s, scale, color, leading=None):
        """Draw wrapped paragraph; return y just below the last line."""
        if leading is None:
            leading = 7 * scale + 4
        for line in wrap_words(s, w, scale):
            self.text(x, y, line, scale, color)
            y += leading
        return y


# ---------------------------------------------------------------------------
# PNG encoder: 8-bit RGB, no filtering, zlib-compressed IDAT.
# ---------------------------------------------------------------------------

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(canvas, path):
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.buf[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------------------
# Small pictograms (46x46) drawn inside a bordered box.
# ---------------------------------------------------------------------------

def draw_icon(cv, x, y, kind):
    cv.fill(x, y, 46, 46, WHITE)
    cv.fill(x, y, 46, 2, INK)
    cv.fill(x, y + 44, 46, 2, INK)
    cv.fill(x, y, 2, 46, INK)
    cv.fill(x + 44, y, 2, 46, INK)
    cx, cy = x + 23, y + 23
    if kind == "burst":
        cv.burst(cx, cy, 16, ORANGE)
        cv.disc(cx - 12, cy + 12, 4, SMOKE)
        cv.disc(cx + 13, cy - 11, 4, SMOKE)
    elif kind == "pakflag":
        cv.vline(x + 8, y + 8, 30, INK, 2)
        cv.fill(x + 10, y + 8, 26, 22, GREEN)
        cv.fill(x + 10, y + 8, 6, 22, WHITE)
        cv.disc(cx + 3, cy - 4, 6, WHITE)
        cv.disc(cx + 5, cy - 4, 5, GREEN)
        cv.disc(cx + 8, cy - 7, 2, WHITE)
    elif kind == "screen":
        cv.fill(cx - 14, cy - 12, 28, 20, INK)
        cv.fill(cx - 11, cy - 9, 22, 14, WHITE)
        cv.line(cx - 8, cy - 5, cx + 8, cy - 5, BLUE)
        cv.line(cx - 8, cy - 1, cx + 4, cy - 1, BLUE)
        cv.line(cx - 8, cy + 3, cx + 0, cy + 3, BLUE)
        cv.fill(cx - 2, cy + 8, 4, 6, INK)
        cv.fill(cx - 9, cy + 14, 18, 3, INK)
    elif kind == "chart":
        cv.fill(cx - 14, cy + 2, 7, 12, BLUE)
        cv.fill(cx - 4, cy - 4, 7, 18, BLUE)
        cv.fill(cx + 6, cy - 10, 7, 24, BLUE)
        cv.line(cx - 16, cy - 12, cx + 14, cy + 14, RED)
        cv.line(cx - 15, cy - 12, cx + 15, cy + 14, RED)
        cv.triangle(cx + 8, cy + 8, cx + 16, cy + 16, cx + 8, cy + 16, RED)
    elif kind == "missile":
        cv.triangle(cx - 4, cy - 16, cx + 4, cy - 16, cx, cy - 22, INK)
        cv.fill(cx - 4, cy - 16, 8, 22, GREY)
        cv.triangle(cx - 4, cy + 6, cx - 11, cy + 14, cx - 4, cy + 10, RED)
        cv.triangle(cx + 4, cy + 6, cx + 11, cy + 14, cx + 4, cy + 10, RED)
        cv.line(x + 6, y + 40, x + 40, y + 6, RED)
        cv.line(x + 7, y + 40, x + 41, y + 6, RED)
    elif kind == "parliament":
        cv.triangle(cx - 16, cy - 6, cx + 16, cy - 6, cx, cy - 16, INK)
        cv.fill(cx - 14, cy - 6, 28, 3, INK)
        cv.fill(cx - 12, cy - 3, 4, 16, INK)
        cv.fill(cx - 2, cy - 3, 4, 16, INK)
        cv.fill(cx + 8, cy - 3, 4, 16, INK)
        cv.fill(cx - 16, cy + 13, 32, 3, INK)
    elif kind == "quake":
        cv.line(x + 8, y + 10, x + 16, y + 18, INK)
        cv.line(x + 16, y + 18, x + 12, y + 26, INK)
        cv.line(x + 12, y + 26, x + 22, y + 34, INK)
        cv.line(x + 30, y + 8, x + 24, y + 18, INK)
        cv.line(x + 24, y + 18, x + 30, y + 28, INK)
        cv.line(x + 30, y + 28, x + 26, y + 36, INK)
        cv.disc(cx - 10, cy + 14, 3, GREY)
        cv.disc(cx + 10, cy + 12, 3, GREY)
        cv.disc(cx + 2, cy + 16, 2, SMOKE)
    elif kind == "note":
        cv.fill(cx + 2, cy - 14, 3, 26, INK)
        cv.fill(cx + 5, cy - 14, 10, 3, INK)
        cv.fill(cx + 5, cy - 11, 3, 8, INK)
        cv.disc(cx - 2, cy + 14, 5, INK)
        cv.disc(cx - 2, cy + 14, 2, WHITE)


# ---------------------------------------------------------------------------
# The front page.
# ---------------------------------------------------------------------------

LEAD_KICKER = "SPAIN DECIDES"
LEAD_HEADLINE = ("SPAIN TURNS RIGHT", "SANCHEZ OUT AFTER EIGHT YEARS")
LEAD_SUMMARY = (
    "Pedro Sanchez conceded defeat after the People's Party and the "
    "far-right Vox won 186 seats, a majority. Alberto Nunez Feijoo is set "
    "to become prime minister, with Vox entering government for the first "
    "time since 1975."
)

# (kicker, headline, summary, icon)
STORIES = [
    ("GULF", "HOUTHIS HIT JEDDAH PORT",
     "Houthis say they struck Jeddah port and Saudi targets.",
     "burst"),
    ("GULF", "PAKISTAN SENDS TROOPS TO SAUDI ARABIA",
     "Pakistan will send troops to back Saudi Arabia.",
     "pakflag"),
    ("MIDDLE EAST", "IRAN 'USED STARLINK TO HIT US FORCES'",
     "A report says Iran used Starlink to attack US forces.",
     "screen"),
    ("UNITED STATES", "BIGGEST US BANK FAILURE SINCE 2024",
     "United Fidelity Bank seized; 22 branches go to First Citizens.",
     "chart"),
    ("UKRAINE", "RUSSIA 'DOWNS 1,246 DRONES' IN ONE NIGHT",
     "Moscow says it downed 1,246 drones; 10 civilians killed.",
     "missile"),
    ("ISRAEL", "NETANYAHU OFFERS TO ROTATE PM ROLE",
     "Netanyahu offers a rotating premiership with Eisenkot.",
     "parliament"),
    ("RUSSIA", "MAGNITUDE 6.2 QUAKE HITS KAMCHATKA",
     "A magnitude 6.2 earthquake strikes the Kamchatka Peninsula.",
     "quake"),
    ("OBITUARY", "BEACH BOYS' MIKE LOVE DIES AT 85",
     "Mike Love, a co-founder of the Beach Boys, dies at 85.",
     "note"),
]

BRIEFS = [
    "Crete rescues 1,700 migrants in its 'most difficult' boat operation.",
    "World court rejects Argentina's bid to halt Falklands oil project.",
    "Afghan school blast kills 10 and wounds more than 110.",
    "Shenzhou crews hand over the keys to China's space station.",
    "WHO sounds the alarm as the fight against measles falters.",
    "Mixed Team Table Tennis World Cup opens in Chengdu.",
]

MARKET_PREFIX = "MARKETS FRI: "
MARKET_LINE = "Dow +1.2% 50,774.94; S&P +1.6% 7,297.49; Nasdaq +2.3% 24,129.50"


def draw_lead_picture(cv, x, y, w, h):
    cv.fill(x, y, w, h, SKY)
    # clouds
    cv.disc(x + 120, y + 22, 12, WHITE)
    cv.disc(x + 140, y + 18, 15, WHITE)
    cv.disc(x + 160, y + 24, 11, WHITE)
    cv.disc(x + 820, y + 16, 10, WHITE)
    cv.disc(x + 838, y + 20, 13, WHITE)
    # ground
    cv.fill(x, y + 70, w, h - 70, GROUND)
    cv.fill(x, y + 70, w, 2, NAVY_DARK)
    # flag pole and the Spanish flag, right of the box
    cv.vline(x + 700, y + 12, 58, INK, 3)
    cv.fill(x + 703, y + 12, 60, 10, FLAG_RED)
    cv.fill(x + 703, y + 22, 60, 10, FLAG_YELLOW)
    cv.fill(x + 703, y + 32, 60, 10, FLAG_RED)
    # ballot paper sliding into the slot (drawn before the box, so the
    # box covers its lower edge and it reads as inserted, not pasted on)
    cv.fill(x + 455, y + 20, 30, 28, WHITE)
    cv.fill(x + 455, y + 20, 30, 2, INK)
    cv.fill(x + 455, y + 46, 30, 2, INK)
    cv.line(x + 462, y + 32, x + 467, y + 38, RED)
    cv.line(x + 467, y + 38, x + 478, y + 24, RED)
    # ballot box
    cv.fill(x + 380, y + 44, 180, 52, NAVY)
    cv.fill(x + 380, y + 44, 180, 3, NAVY_DARK)
    cv.fill(x + 440, y + 41, 60, 4, WHITE)
    cv.text(x + 392, y + 62, "VOTA", 2, WHITE, bold=True)
    # caption
    cv.text(x + 12, y + 80, "SPAIN VOTES", 1, INK, bold=True)
    # frame
    cv.fill(x, y, w, 2, INK)
    cv.fill(x, y + h - 2, w, 2, INK)
    cv.fill(x, y, 2, h, INK)
    cv.fill(x + w - 2, y, 2, h, INK)


def draw_page():
    cv = Canvas(W, H, PAPER)
    mx = 36                      # left margin
    cw = W - 2 * mx              # content width: 952
    right = mx + cw

    # -- masthead -----------------------------------------------------------
    y = 26
    cv.text_center(mx, y, cw, "THE WORLD IN ONE PAGE", 5, INK, bold=True)
    y = 68
    cv.text(mx, y, "VOL. I - No. 29", 1, INK)
    cv.text_center(mx, y, cw, "SUNDAY, 29 NOVEMBER 2026", 2, INK, bold=True)
    rt = "PRICE: FREE"
    cv.text(right - text_width(rt, 1), y, rt, 1, INK)
    y = 90
    cv.hline(mx, y, cw, INK, 3)
    cv.hline(mx, y + 5, cw, INK, 1)

    # -- lead story ---------------------------------------------------------
    y = 106
    cv.text(mx, y, LEAD_KICKER, 2, RED, bold=True)
    y = 124
    for line in LEAD_HEADLINE:
        cv.text_center(mx, y, cw, line, 4, INK, bold=True)
        y += 34
    y = 192
    y = cv.para(mx, y, cw, LEAD_SUMMARY, 2, INK)

    # -- lead picture -------------------------------------------------------
    y = 250
    draw_lead_picture(cv, mx, y, cw, 100)
    y = 360
    cv.hline(mx, y, cw, INK, 3)

    # -- eight stories, two columns x four rows -----------------------------
    col_w = 466
    col_x = [mx, mx + col_w + 20]
    row_h = 108
    row_gap = 8
    y0 = 372
    for i, (kicker, headline, summary, icon) in enumerate(STORIES):
        col = i % 2
        row = i // 2
        bx = col_x[col]
        by = y0 + row * (row_h + row_gap)
        draw_icon(cv, bx, by, icon)
        tx = bx + 58
        tw = col_w - 58
        cv.text(tx, by + 2, kicker, 1, RED, bold=True)
        hy = by + 13
        for line in wrap_words(headline, tw, 3):
            cv.text(tx, hy, line, 3, INK, bold=True)
            hy += 24
        sy = by + 63
        for line in wrap_words(summary, tw, 2):
            cv.text(tx, sy, line, 2, INK)
            sy += 18
        if col == 0:
            cv.vline(bx + col_w + 10, by, row_h, RULE, 1)

    # -- briefs ---------------------------------------------------------------
    y = 836
    cv.hline(mx, y, cw, INK, 3)
    y = 846
    cv.text(mx, y, "IN BRIEF", 2, RED, bold=True)
    y = 868
    for i, item in enumerate(BRIEFS):
        col = i % 2
        row = i // 2
        bx = col_x[col]
        by = y + row * 34
        cv.fill(bx, by + 5, 6, 6, RED)
        iy = by
        for line in wrap_words(item, col_w - 16, 2):
            cv.text(bx + 16, iy, line, 2, INK)
            iy += 18

    # -- market line ----------------------------------------------------------
    y = 978
    cv.hline(mx, y, cw, INK, 1)
    y = 988
    cv.text(mx, y, MARKET_PREFIX, 2, RED, bold=True)
    cv.text(mx + text_width(MARKET_PREFIX, 2), y, MARKET_LINE, 2, INK)
    y = 1012
    cv.hline(mx, y, cw, INK, 3)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = draw_page()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
