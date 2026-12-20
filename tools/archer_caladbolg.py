"""Caladbolg II in Archer's indexed palette, in AIR sprite coordinates."""
from math import asin, hypot, pi

# Pommel, tip, distance to guard, root radius. The guard folds as the bow opens.
# From the first nocked pose through release there is only one shooting line.
DRAW_Y = -179
POSES = {
    2: (13, -165, 159, -17, 63, 10),
    3: (6, -181, 175, -71, 63, 10),
    4: (0, -187, 170, -119, 52, 10),
    20: (9, -183, 161, -151, 45, 10),
    5: (16, DRAW_Y, 157, DRAW_Y, 39, 9),
    6: (12, DRAW_Y, 163, DRAW_Y, 39, 9),
    7: (5, DRAW_Y, 170, DRAW_Y, 39, 9),
    8: (-5, DRAW_Y, 179, DRAW_Y, 39, 8),
    9: (-17, DRAW_Y, 197, DRAW_Y, 39, 7),
    10: (-27, DRAW_Y, 218, DRAW_Y, 39, 6),
    11: (-33, DRAW_Y, 241, DRAW_Y, 39, 5),
}


def colour(u, v, length, guard, root):
    """Shade the conical surface and the lip on the near half of each turn."""
    h = abs(v)
    if not 0 <= u <= length:
        return 0
    d = guard-u
    if d > 0:
        # Blue enamel grip and gilt end cap.
        if u < 8:
            return 0 if h > 5 else 52 if h > 4 or u < 1 else 64 if h > 2 else 27
        radius = 3 + 2*abs(2*u/guard-1)
        if h > radius:
            return 0
        return 52 if h > radius-1 else 63 if v < -1 else 46 if v < 0 else 60

    t = -d/(length-guard)
    radius = (root*(1-.78*t)+.5)*min(1, (length-u)/16)
    turn = 10*t + (10-root)*1.22*t*(1-t)
    radius += max(0, 1-abs(turn-round(turn))*6) * min(1, (length-u)/16)
    if h > radius+.6:
        return 0
    if length-u < 1 or h > radius-.4:
        return 52
    z = v/radius
    # Denser ridges at the grip in arrow form. Offset by the visible arc.
    phase = (turn + asin(z)/pi) % 1
    pitch = (length-guard)/10
    if phase*pitch < 1.4:
        return 60
    if phase*pitch < 2.5:
        return 19
    if phase*pitch < 3.5:
        return 47
    if z < -.65:
        return 19
    if z < -.36:
        return 13
    if z < .04:
        return 23
    if z < .39:
        return 46
    return 76 if z < .62 else 24


def model(n):
    x0, y0, x1, y1, guard, root = POSES[n]
    length = hypot(x1-x0, y1-y0)
    co, si = (x1-x0)/length, (y1-y0)/length
    for x in range(x0-5, x1+1):
        for y in range(y0-22, y1+23):
            u = (x-x0)*co + (y-y0)*si
            v = (y-y0)*co - (x-x0)*si
            ink = colour(u, v, length, guard, root)
            # Twin swept gold wings with a navy inset and a central ridge.
            h = abs(v)
            span = root*1.85 if n < 7 or n == 20 else root*1.48
            edge = guard+3-h*.46
            width = 16-9*h/span
            if h <= span and edge-width <= u <= edge:
                k = (edge-u)/width
                if k < .08 or k > .92 or h > span-1:
                    ink = 52
                elif .35 < k < .61 and h > 4:
                    ink = 60
                elif k < .21 or h < 1:
                    ink = 47
                else:
                    ink = 70 if k > .62 else 27
            if ink:
                yield x, y, ink, u < guard-16


def draw_sword(entry):
    """Remove the embedded blade without erasing the fingers around the grip."""
    n = entry["number"]
    w, ax, ay = entry["width"], entry["axis_x"], entry["axis_y"]
    raw = entry["payload"]
    buf = bytearray(raw)
    old = {45, 52, 53, 76}
    for i, v in enumerate(raw):
        if v not in old:
            continue
        # Reconnect covered parts of the silhouette only where it spans the gap.
        a = b = i
        while a >= 0 and raw[a] in old:
            a -= w
        while b < len(raw) and raw[b] in old:
            b += w
        buf[i] = raw[a if i-a < b-i else b] if a >= 0 and b < len(raw) and raw[a] and raw[b] else 0
    for x, y, ink, grip in model(n):
        if not 0 <= ax+x < w:
            continue
        i = (ay+y)*w + ax+x
        if grip and raw[i] and raw[i] not in old:
            continue
        buf[i] = ink
    entry["payload"] = bytes(buf)
    entry.pop("link", None)
