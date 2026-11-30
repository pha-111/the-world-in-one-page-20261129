#!/usr/bin/env python3
"""Draw a 1024x1024 newspaper front page summing up the world news of
Sunday 29 November 2026, and write it to $MAKEFUN_OUTPUT_DIR/entry.png.

Everything is drawn from scratch with the Python standard library only:
a hand-written 5x7 bitmap font, a small canvas with rectangle and text
drawing, and a from-scratch PNG encoder (zlib + struct). No network
access, no files read, no randomness, no clock, so every run writes
identical bytes.

Usage: MAKEFUN_OUTPUT_DIR=/output python3 main.py
"""

import os
import struct
import zlib

W, H = 1024, 1024
MARGIN = 28

INK = (0, 0, 0)
PAPER = (255, 255, 255)
FLAG_RED = (170, 21, 27)
FLAG_GOLD = (255, 198, 11)
GREY = (120, 120, 120)

# Hand-written 5x7 bitmap font. Each glyph is 7 rows of 5 characters:
# '#' is ink, '.' is blank. Written by hand for this program.
FONT = {
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".####", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".....", ".####", "#...#", "#...#", ".###.", "....#"),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": (".....", "...#.", ".....", "..##.", "...#.", "...#.", "##..."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", "#...#", ".###.", "....#"),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", ".#..#", "#...#"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
}


class Page:
    """A 1024x1024 RGB canvas stored as one flat bytearray."""

    def __init__(self):
        self.px = bytearray(b"\xff" * (W * H * 3))

    def rect(self, x, y, w, h, color):
        """Fill a solid rectangle, clipped to the canvas."""
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(W, x + w)
        y1 = min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        span = (x1 - x0) * 3
        for yy in range(y0, y1):
            base = (yy * W + x0) * 3
            self.px[base:base + span] = row

    def hline(self, x, y, w, color=INK, thick=2):
        self.rect(x, y, w, thick, color)

    def frame(self, x, y, w, h, color=INK, thick=2):
        self.rect(x, y, w, thick, color)
        self.rect(x, y + h - thick, w, thick, color)
        self.rect(x, y, thick, h, color)
        self.rect(x + w - thick, y, thick, h, color)

    def text_width(self, text, scale):
        if not text:
            return 0
        return len(text) * 6 * scale - scale

    def text(self, text, x, y, scale, color=INK):
        """Draw text at (x, y); unknown characters render as blank."""
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for r in range(7):
                row = glyph[r]
                for c in range(5):
                    if row[c] == "#":
                        self.rect(cx + c * scale, y + r * scale,
                                  scale, scale, color)
            cx += 6 * scale

    def text_centred(self, text, y, scale, color=INK, x0=MARGIN, x1=W - MARGIN):
        w = self.text_width(text, scale)
        self.text(text, x0 + (x1 - x0 - w) // 2, y, scale, color)

    def wrap(self, text, max_w, scale):
        """Split text into lines no wider than max_w pixels."""
        lines = []
        for para in text.split("\n"):
            words = para.split(" ")
            cur = ""
            for word in words:
                trial = word if not cur else cur + " " + word
                if self.text_width(trial, scale) <= max_w or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = word
            if cur:
                lines.append(cur)
        return lines


def png_bytes(page):
    """Encode the canvas as a PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += page.px[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    out = b"\x89PNG\r\n\x1a\n"
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    out += chunk(b"IDAT", comp)
    out += chunk(b"IEND", b"")
    return out


# ---------------------------------------------------------------------------
# The day's news, all verified from real sources on 30 November 2026.
# Headline: Spain's general election (Reuters, Al Jazeera, CNN, Fox).
# ---------------------------------------------------------------------------

MASTHEAD = "THE WORLD IN ONE PAGE"
DATE_LINE = "SUNDAY 29 NOVEMBER 2026"
HEADLINE = "SPAIN TURNS RIGHT"
SUBHEAD = "SANCHEZ OUT AFTER EIGHT YEARS"
SUMMARY = (
    "Spain swung right on Sunday as the conservative People's Party won "
    "the general election, ending eight years of socialist rule. Pedro "
    "Sanchez conceded defeat after the PP and far-right Vox won a combined "
    "majority. Turnout hit about 80 percent, the highest since 1982."
)

STORIES = [
    ("HOUTHIS HIT JEDDAH PORT",
     "The Houthis said they struck Jeddah port and gas and military sites "
     "in Saudi Arabia, in reply to strikes in Yemen. Riyadh has not "
     "confirmed the claims."),
    ("PAKISTAN SENDS TROOPS TO SAUDI ARABIA",
     "Pakistan sent army troops to Saudi Arabia under the Mecca defence "
     "pact to bolster the kingdom's defences against Houthi attacks."),
    ("IRAN 'USED STARLINK' TO HIT US FORCES",
     "The Washington Post reported Iran used Starlink against US forces. "
     "SpaceX called the claim patently false; the Pentagon knew of no "
     "such report."),
    ("BIGGEST US BANK FAILURE SINCE 2024",
     "Regulators seized United Fidelity Bank, with $5.9 billion in assets, "
     "and sold its 22 branches to First Citizens."),
    ("RUSSIA 'DOWNS 1,246 DRONES' IN A NIGHT",
     "Moscow said it shot down 1,246 Ukrainian drones overnight, a near "
     "record. Russian strikes killed at least 10 civilians in Ukraine on "
     "Saturday."),
    ("NETANYAHU OFFERS TO ROTATE PM ROLE",
     "Netanyahu offered to let rival Gadi Eisenkot serve first as prime "
     "minister in a rotating unity government. The two met in Tel Aviv on "
     "Sunday."),
    ("MAGNITUDE 6.2 QUAKE HITS KAMCHATKA",
     "A magnitude 6.2 quake struck deep under Kamchatka, 72 km from "
     "Petropavlovsk-Kamchatsky, in a blizzard. No tsunami threat was "
     "issued."),
    ("BEACH BOYS' MIKE LOVE DIES AT 85",
     "Mike Love, co-founder and frontman of the Beach Boys, died on "
     "Saturday at 85, his spokeswoman said. He sang lead on California "
     "Girls."),
]

BRIEFS = [
    "CRETE: About 1,700 migrants were rescued or reached the island over "
    "the weekend, Greece said.",
    "AFGHANISTAN: A blast at a school in Kunar killed 10 and wounded 110, "
    "most of them children.",
    "SPACE: Shenzhou-23 handed the station key to Shenzhou-24; the first "
    "foreign astronaut heads home.",
    "HEALTH: The WHO sounded the alarm on measles as the US lost its "
    "elimination status.",
    "OIL: OPEC+ put off a decision on 2027 output levels until June 2027, "
    "citing market uncertainty.",
    "SPAIN: Trump cheered the result, calling Sanchez's defeat great news "
    "for Spain.",
]

MARKETS_HEAD = "MARKETS - FRIDAY CLOSE"
MARKETS_LINE = "DOW 50,774.94 +1.2%   S&P 500 7,297.49 +1.6%   NASDAQ 24,129.50 +2.3%"
SOURCES_LINE = "SOURCES: REUTERS, AL JAZEERA, CNN, AP, TASS, SCMP, THE TIMES"

ROW_H = 100
BRIEF_ROW_H = 54


def double_rule(page, y):
    page.hline(MARGIN, y, W - 2 * MARGIN, INK, 2)
    page.hline(MARGIN, y + 5, W - 2 * MARGIN, INK, 2)
    return y + 7


def draw_flag(page, x, y, w, h):
    """The Spanish flag: red, gold, red horizontal stripes."""
    page.frame(x, y, w, h, INK, 2)
    stripe = h // 4
    page.rect(x + 2, y + 2, w - 4, stripe, FLAG_RED)
    page.rect(x + 2, y + 2 + stripe, w - 4, stripe * 2, FLAG_GOLD)
    page.rect(x + 2, y + 2 + stripe * 3, w - 4, stripe, FLAG_RED)


def draw_front_page(page):
    y = 24
    page.text_centred(MASTHEAD, y, 6)
    y += 42 + 8
    page.text_centred(DATE_LINE, y, 2, GREY)
    y += 14 + 8
    y = double_rule(page, y)
    y += 10
    page.text_centred(HEADLINE, y, 6)
    y += 42 + 6
    page.text_centred(SUBHEAD, y, 3)
    y += 21 + 10

    # Headline story: summary text on the left, Spanish flag on the right.
    summary_top = y
    lines = page.wrap(SUMMARY, 700, 2)
    for i, line in enumerate(lines):
        page.text(line, MARGIN, summary_top + i * 17, 2)
    draw_flag(page, 748, summary_top, 248, 84)
    page.text_centred("FEIJOO SET TO BE PM", summary_top + 90, 2,
                      INK, 748, 996)
    y = max(summary_top + len(lines) * 17, summary_top + 90 + 14)
    y += 12
    page.hline(MARGIN, y, W - 2 * MARGIN, INK, 2)
    y += 2 + 10

    # Eight stories in two columns, four rows.
    col_x = [MARGIN, MARGIN + 472 + 24]
    for i, (title, body) in enumerate(STORIES):
        cx = col_x[i % 2]
        cy = y + (i // 2) * ROW_H
        page.text(title, cx, cy, 2)
        blines = page.wrap(body, 472, 2)
        for j, line in enumerate(blines[:4]):
            page.text(line, cx, cy + 14 + 5 + j * 17, 2)
    y += 4 * ROW_H + 10
    page.hline(MARGIN, y, W - 2 * MARGIN, INK, 2)
    y += 2 + 8

    # Briefs in two columns, three rows.
    page.text("IN BRIEF", MARGIN, y, 2)
    y += 14 + 6
    for i, brief in enumerate(BRIEFS):
        cx = col_x[i % 2]
        cy = y + (i // 2) * BRIEF_ROW_H
        blines = page.wrap(brief, 472, 2)
        for j, line in enumerate(blines[:3]):
            page.text(line, cx, cy + j * 17, 2)
    y += 3 * BRIEF_ROW_H + 10
    page.hline(MARGIN, y, W - 2 * MARGIN, INK, 2)
    y += 2 + 8

    # Market close from Friday 27 November (29 November is a Sunday).
    page.text_centred(MARKETS_HEAD, y, 2)
    y += 14 + 4
    page.text_centred(MARKETS_LINE, y, 2)
    y += 14 + 6
    page.text_centred(SOURCES_LINE, y, 2, GREY)
    y += 14 + 8
    # Closing double rule, matching the one under the masthead, so the
    # page is framed top and bottom instead of ending in blank space.
    y = double_rule(page, y)
    return y


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    page = Page()
    draw_front_page(page)
    data = png_bytes(page)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
