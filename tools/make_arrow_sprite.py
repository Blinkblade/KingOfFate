#!/usr/bin/env python3
"""make_arrow_sprite -- draw 265's diagonal arrow and append it to the container.

The engine's ``projectile{}`` has **no rotation parameter** (the compiler's
parameter table in ``bytecode.go`` only knows projscale / projclsnscale /
projpriority / projremovetime ...; ``projangle`` exists solely as a
``ProjVar(projangle)`` query). So the arrow body has to be drawn along the
flight path itself.

★ This is a post-processing step like ``recolor_effects.py``: ``transcode``
rebuilds the whole container from the source pack and drops sprites that were
added with ``set-sprite``. ``scripts/build_archer_art.ps1`` calls this after the
recolour step.

    python tools/make_arrow_sprite.py [--dry-run]

Exit codes: 0 ok, 1 failure, 3 IO.
"""
from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from kofassets import pngio  # noqa: E402

SFF = os.path.join(REPO, 'game', 'chars', 'archer', 'archer.sff')
TMP_PNG = os.path.join(REPO, '.tmp', 'arrow', 'arrow_2700_0.png')
TMP_SFF = os.path.join(REPO, '.tmp', 'archer_arrow.sff')

GROUP, NUMBER = 2700, 0
W, H = 160, 160
AX, AY = 80, 80

# flight direction must match the projectile velocity in archer.zss (8, 8)
DX, DY = 8.0, 8.0
L = math.hypot(DX, DY)
UX, UY = DX / L, DY / L            # along the shaft
PX, PY = -UY, UX                   # perpendicular

TAIL = (26.0, 26.0)
LEN = 150.0
TIP = (TAIL[0] + UX * LEN, TAIL[1] + UY * LEN)

SHAFT_W = 4.0
HEAD_W = 16.0
HEAD_LEN = 38.0
FLETCH_LEN = 30.0
TRAIL_LEN = 46.0
GLOW = 5.0

CRIMSON = (214, 44, 44)
CRIMSON_HI = (255, 132, 110)
GOLD = (255, 196, 66)
GOLD_HI = (255, 244, 200)
WHITE = (255, 248, 236)


def seg_dist(px, py, ax, ay, bx, by):
    """distance to segment + parameter t in [0,1]"""
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    c1 = vx * wx + vy * wy
    if c1 <= 0:
        return math.hypot(px - ax, py - ay), 0.0
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - bx, py - by), 1.0
    t = c1 / c2
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy)), t


def blend(dst, src, a):
    """src over dst, both (r,g,b,a) with a in 0..255"""
    sa = a / 255.0
    da = dst[3] / 255.0
    oa = sa + da * (1 - sa)
    if oa <= 0:
        return (0, 0, 0, 0)
    out = []
    for c in range(3):
        out.append(int((src[c] * sa + dst[c] * da * (1 - sa)) / oa))
    return (out[0], out[1], out[2], int(oa * 255))


def render():
    buf = [(0, 0, 0, 0)] * (W * H)
    for y in range(H):
        for x in range(W):
            d, t = seg_dist(x, y, TAIL[0], TAIL[1], TIP[0], TIP[1])
            along = t * LEN
            px = x - TAIL[0]
            py = y - TAIL[1]
            side = px * PX + py * PY          # signed distance across the shaft

            # 1) soft glow around the whole arrow
            if d < GLOW + SHAFT_W:
                ga = int(70 * max(0.0, 1.0 - (d - SHAFT_W) / GLOW)) if d > SHAFT_W else 70
                buf[y * W + x] = blend(buf[y * W + x], CRIMSON, ga)

            # 2) trail behind the tail, fading out
            if along <= 0:
                back = math.hypot(px, py)
                if back < TRAIL_LEN and abs(side) < 6.0:
                    fa = int(150 * (1 - back / TRAIL_LEN) * (1 - abs(side) / 6.0))
                    if fa > 0:
                        buf[y * W + x] = blend(buf[y * W + x], WHITE, fa)

            # 3) fletching: three small blades near the tail
            if FLETCH_LEN * 0.15 < along < FLETCH_LEN:
                k = 1.0 - abs(along - FLETCH_LEN * 0.55) / (FLETCH_LEN * 0.45)
                reach = 9.0 * k
                if abs(side) < reach and abs(side) > 1.0:
                    buf[y * W + x] = blend(buf[y * W + x], CRIMSON_HI, 235)

            # 4) arrow head
            if along > LEN - HEAD_LEN:
                k = (LEN - along) / HEAD_LEN
                half = HEAD_W * k
                if abs(side) <= half:
                    a = 255 if abs(side) <= half - 1.5 else int(255 * (half - abs(side)) / 1.5)
                    col = GOLD_HI if abs(side) < half * 0.28 else GOLD
                    buf[y * W + x] = blend(buf[y * W + x], col, a)
                    continue

            # 5) shaft with a centre highlight
            if d <= SHAFT_W:
                a = 255 if d <= SHAFT_W - 1.2 else int(255 * (SHAFT_W - d) / 1.2)
                col = CRIMSON_HI if abs(side) < 1.1 else CRIMSON
                buf[y * W + x] = blend(buf[y * W + x], col, a)

    out = bytearray(W * H * 4)
    for i, (r, g, b, a) in enumerate(buf):
        out[i * 4:i * 4 + 4] = bytes((r, g, b, a))
    return bytes(out)


def main(argv):
    dry = '--dry-run' in argv
    if not os.path.exists(SFF):
        print('ERROR: no such container: %s' % SFF)
        return 3

    os.makedirs(os.path.dirname(TMP_PNG), exist_ok=True)
    pngio.write_rgba(TMP_PNG, W, H, render())
    print('drew arrow %d,%d  %dx%d axis %d,%d  direction (%.2f, %.2f) = %.1f deg'
          % (GROUP, NUMBER, W, H, AX, AY, UX, UY, math.degrees(math.atan2(UY, UX))))
    if dry:
        print('dry run: nothing written back')
        return 0

    args = [sys.executable, os.path.join(HERE, 'sffpack', 'sffpack.py'),
            'set-sprite', SFF, '--out', TMP_SFF,
            '--sprite', '%d,%d=%s' % (GROUP, NUMBER, TMP_PNG),
            '--axis', '%d,%d=%d,%d' % (GROUP, NUMBER, AX, AY)]
    r = subprocess.run(args, capture_output=True, text=True)
    print(r.stdout.strip()[-700:])
    if r.returncode != 0:
        print('ERROR: set-sprite failed')
        if r.stderr.strip():
            print(r.stderr.strip()[-500:])
        return 1
    shutil.copyfile(TMP_SFF, SFF)
    print('published diagonal arrow -> %s' % SFF)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
