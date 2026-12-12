#!/usr/bin/env python3
"""recolor_effects -- shift Archer's effect sprites onto the character's theme palette.

The source pack ships effects in blue-violet / cyan / pink, which clash with the
red-coat character. This rewrites the effect groups (7190-7280) as PNG RGBA with
a hue shift only -- value structure, alpha and shape are preserved -- so they no
longer depend on a palette slot.

★ Must be re-run after ``scripts/build_archer_art.ps1``: transcode rebuilds the
whole container from the source pack and would drop the recolour.

    python tools/recolor_effects.py [--dry-run]

Exit codes: 0 ok, 1 failure, 2 usage, 3 IO.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from kofassets import pngio, sff  # noqa: E402

SFF = os.path.join(REPO, 'game', 'chars', 'archer', 'archer.sff')
TMP_DIR = os.path.join(REPO, '.tmp', 'fx')
TMP_SFF = os.path.join(REPO, '.tmp', 'archer_recoloured.sff')

# group -> (hue, saturation multiplier, grey tint, value multiplier, vfloor, sfloor, note)
PLAN = {
    7190: (44, 1.00, 0.10, 1.08, 0.0, 0.0, 'hit spark  pink -> gold-white'),
    7191: (40, 1.00, 0.05, 1.00, 0.0, 0.0, 'guard spark  keep neutral, slightly warm'),
    7200: (4, 1.35, 0.10, 1.40, 0.60, 0.70, 'slash  blue-violet -> vivid crimson'),
    7210: (34, 1.00, 0.07, 1.00, 0.0, 0.0, 'slash  white -> warm white'),
    7220: (2, 1.35, 0.10, 1.45, 0.60, 0.70, 'slash  deep blue -> vivid crimson'),
    7230: (34, 1.00, 0.07, 1.00, 0.0, 0.0, 'slash  white -> warm white'),
    7240: (44, 1.20, 0.08, 1.08, 0.0, 0.0, 'arrow trail  cyan -> gold'),
    7250: (38, 1.25, 0.08, 1.08, 0.0, 0.0, 'energy ball  cyan -> amber'),
    7260: (34, 1.00, 0.07, 1.00, 0.0, 0.0, 'slash  white -> warm white'),
    7270: (30, 1.00, 0.08, 1.00, 0.0, 0.0, 'ground shock  grey -> warm grey'),
    7280: (None, 1.00, 0.00, 1.00, 0.0, 0.0, 'UBW ground gear  untouched'),
}


def rgb_to_hsv(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0:
        h = 0.0
    elif mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return h * 60.0, (0.0 if mx == 0 else d / mx), mx / 255.0


def hsv_to_rgb(h, s, v):
    h = (h % 360.0) / 60.0
    i = int(h)
    f = h - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i % 6]
    return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))


def main(argv):
    dry = '--dry-run' in argv
    if not os.path.exists(SFF):
        print('ERROR: no such container: %s' % SFF)
        return 3

    container = sff.Sff.load(SFF)
    os.makedirs(TMP_DIR, exist_ok=True)
    cmds = []
    for group, (hue, satmul, grey, vmul, vfloor, sfloor, note) in PLAN.items():
        nums = sorted(x.number for x in container.sprites if x.group == group)
        for n in nums:
            sp = container.sprite(group, n)
            rgba, _ = container.rgba(sp, sp.pal_index)
            out = bytearray(rgba)
            if hue is not None:
                for i in range(0, len(out), 4):
                    if out[i + 3] == 0:
                        continue
                    h, sat, v = rgb_to_hsv(out[i], out[i + 1], out[i + 2])
                    if sat < 0.10:
                        nh, ns = hue, grey
                    else:
                        nh, ns = hue, min(1.0, sat * satmul)
                    vv = v * vmul
                    if vfloor > 0.0:
                        vv = vfloor + (1.0 - vfloor) * min(1.0, vv)
                        ns = max(ns, sfloor)
                    out[i], out[i + 1], out[i + 2] = hsv_to_rgb(nh, ns, min(1.0, vv))
            path = os.path.join(TMP_DIR, 'fx_%d_%d.png' % (group, n))
            pngio.write_rgba(path, sp.width, sp.height, bytes(out))
            cmds.append((group, n, path))
        print('  group %-5d %2d sprites  %s' % (group, len(nums), note))

    print('recoloured %d sprites' % len(cmds))
    if dry:
        print('dry run: nothing written back')
        return 0

    args = [sys.executable, os.path.join(HERE, 'sffpack', 'sffpack.py'),
            'set-sprite', SFF, '--out', TMP_SFF]
    for g, n, p in cmds:
        args += ['--sprite', '%d,%d=%s' % (g, n, p)]
    r = subprocess.run(args, capture_output=True, text=True)
    print(r.stdout.strip()[-900:])
    if r.returncode != 0:
        print('ERROR: set-sprite failed')
        if r.stderr.strip():
            print(r.stderr.strip()[-600:])
        return 1

    after = sff.Sff.load(TMP_SFF)
    if len(after.sprites) != len(container.sprites):
        print('ERROR: sprite count changed (%d -> %d); refusing to publish'
              % (len(container.sprites), len(after.sprites)))
        return 1
    shutil.copyfile(TMP_SFF, SFF)
    print('published recoloured effects -> %s' % SFF)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
