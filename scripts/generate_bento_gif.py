#!/usr/bin/env python3
"""
Generate a Warm Bento animated GIF (800x540, < 500 KB) for LinkedIn posts.

Pure Pillow, no Remotion/Chromium needed. Layout: input card -> core card ->
two output cards, plus a row of three stat cards and a footer. All cards are
visible from frame 0. Animation is ambient only: dots travel along the arrows
and a pastel spotlight cycles through the three pipeline stages.

Requirements:
    pip install Pillow

Usage:
    python3 scripts/generate_bento_gif.py --config post.json --output out.gif
    python3 scripts/generate_bento_gif.py --example > post.json   # print a sample config

Config keys (all strings unless noted):
    title, subtitle
    input_badge, input_lines (list, max 4)
    core_badge, core_title (list of 1-2 words, one per line)
    out1_title, out1_sub, out2_title, out2_sub
    stats: list of 3 [big, small] pairs
    footer_mono, footer_note
"""

import argparse
import glob
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

EXAMPLE = {
    "title": "393 unread to 0.",
    "subtitle": "One WhatsApp message to my own agent.",
    "input_badge": "WhatsApp",
    "input_lines": ["check all unread,", "mark them read,", "give me the", "important ones"],
    "core_badge": "local",
    "core_title": ["Hermes", "Agent"],
    "out1_title": "Gmail",
    "out1_sub": "393 unread -> 0",
    "out2_title": "GitHub",
    "out2_sub": "gh workflow disable",
    "stats": [["393 to 0", "unread emails"], ["~200", "read and triaged"], ["1", "workflow disabled"]],
    "footer_mono": "github.com/NousResearch/hermes-agent",
    "footer_note": "Built on a Linux box. Run from WhatsApp.",
}

S = 2  # supersample factor
W, H = 800 * S, 540 * S
INK = (26, 26, 26)
PAPER = (246, 244, 237)
YEL = (254, 240, 138)
BLU = (191, 219, 254)
GRN = (220, 252, 231)
ORG = (254, 215, 170)
WHITE = (255, 255, 255)
ACCENT = (234, 88, 12)

SANS_B = ["/usr/share/fonts/noto/NotoSans-Bold.ttf", "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
          "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Helvetica.ttc",
          "C:\\Windows\\Fonts\\arialbd.ttf"]
SANS = ["/usr/share/fonts/noto/NotoSans-Regular.ttf", "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf", "/System/Library/Fonts/Helvetica.ttc",
        "C:\\Windows\\Fonts\\arial.ttf"]
MONO = ["/usr/share/fonts/noto/NotoSansMono-Bold.ttf", "/usr/share/fonts/liberation/LiberationMono-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf", "/System/Library/Fonts/Menlo.ttc",
        "C:\\Windows\\Fonts\\consolab.ttf"]


def pick(cands):
    for c in cands:
        for p in glob.glob(c):
            return p
    raise SystemExit("No usable font found; edit SANS_B/SANS/MONO paths in this script.")


FONT_PATHS = {"b": pick(SANS_B), "r": pick(SANS), "m": pick(MONO)}


def font(kind, size):
    return ImageFont.truetype(FONT_PATHS[kind], size * S)


def card(d, box, fill=WHITE, r=14, w=3):
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle((x0 + 4 * S, y0 + 4 * S, x1 + 4 * S, y1 + 4 * S), radius=r * S, fill=INK)
    d.rounded_rectangle((x0, y0, x1, y1), radius=r * S, fill=fill, outline=INK, width=w * S)


def badge(d, xy, text, fill):
    x, y = xy
    f = font("b", 13)
    tw = d.textlength(text, font=f)
    d.rounded_rectangle((x * S, y * S, x * S + tw + 16 * S, (y + 22) * S), radius=11 * S,
                        fill=fill, outline=INK, width=2 * S)
    d.text((x * S + 8 * S, (y + 3) * S), text, font=f, fill=INK)


def text(d, xy, t, f, fill=INK):
    d.text((xy[0] * S, xy[1] * S), t, font=f, fill=fill)


def connector(d, p0, p1, phase, active):
    (x0, y0), (x1, y1) = p0, p1
    d.line((x0 * S, y0 * S, x1 * S, y1 * S), fill=INK, width=3 * S)
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (2.6, -2.6):
        d.line((x1 * S, y1 * S, (x1 + 10 * math.cos(ang + da)) * S, (y1 + 10 * math.sin(ang + da)) * S),
               fill=INK, width=3 * S)
    for k in (0, 0.5):
        t = (phase + k) % 1
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        r = 5 if active else 4
        d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S),
                  fill=ACCENT if active else INK, outline=INK, width=S)


def render_frame(cfg, ph):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    stage = int(ph * 3)
    text(d, (40, 26), cfg["title"], font("b", 36))
    text(d, (40, 72), cfg["subtitle"], font("r", 19), (70, 70, 70))

    card(d, (40, 125, 270, 290), fill=YEL if stage == 0 else WHITE)
    badge(d, (56, 141), cfg["input_badge"], WHITE if stage == 0 else YEL)
    fm = font("m", 15)
    for j, line in enumerate(cfg["input_lines"][:4]):
        text(d, (56, 178 + j * 24), line, fm)

    card(d, (330, 150, 480, 265), fill=BLU if stage == 1 else WHITE)
    badge(d, (344, 165), cfg["core_badge"], WHITE if stage == 1 else BLU)
    for j, line in enumerate(cfg["core_title"][:2]):
        text(d, (344, 196 + j * 28), line, font("b", 24))

    card(d, (540, 125, 760, 195), fill=GRN if stage == 2 else WHITE)
    text(d, (556, 138), cfg["out1_title"], font("b", 20))
    text(d, (556, 166), cfg["out1_sub"], font("m", 16))
    card(d, (540, 220, 760, 290), fill=ORG if stage == 2 else WHITE)
    text(d, (556, 233), cfg["out2_title"], font("b", 20))
    text(d, (556, 261), cfg["out2_sub"], font("m", 15))

    connector(d, (272, 207), (326, 207), ph, stage == 0)
    connector(d, (482, 190), (536, 160), ph, stage == 1)
    connector(d, (482, 225), (536, 255), ph, stage == 1)

    for k, ((big, small), col) in enumerate(zip(cfg["stats"][:3], (GRN, BLU, ORG))):
        x0 = 40 + k * 243
        card(d, (x0, 330, x0 + 226, 440), fill=col)
        text(d, (x0 + 16, 344), big, font("b", 34))
        text(d, (x0 + 16, 396), small, font("r", 17))

    text(d, (40, 468), cfg["footer_mono"], font("m", 17))
    text(d, (40, 498), cfg["footer_note"], font("r", 15), (90, 90, 90))
    return img.resize((800, 540), Image.Resampling.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", help="JSON file with card text (see --example)")
    ap.add_argument("--output", default="post_animated.gif")
    ap.add_argument("--frames", type=int, default=24)
    ap.add_argument("--ms", type=int, default=90, help="ms per frame")
    ap.add_argument("--example", action="store_true", help="print sample config and exit")
    a = ap.parse_args()

    if a.example:
        print(json.dumps(EXAMPLE, indent=2))
        return
    cfg = dict(EXAMPLE)
    if a.config:
        with open(a.config, encoding="utf-8") as fh:
            cfg.update(json.load(fh))

    frames = [render_frame(cfg, i / a.frames) for i in range(a.frames)]
    pal = frames[0].quantize(colors=48, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(a.output, save_all=True, append_images=q[1:], duration=a.ms, loop=0, optimize=True, disposal=1)
    kb = os.path.getsize(a.output) // 1024
    print(f"{a.output}: {a.frames} frames, {kb} KB")
    if kb >= 500:
        print("WARNING: over the 500 KB cap; reduce --frames or palette colors.", file=sys.stderr)


if __name__ == "__main__":
    main()
