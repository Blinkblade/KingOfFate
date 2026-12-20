"""Build Caladbolg poses in Archer's indexed palette and AIR coordinates."""
from math import cos, hypot, sin
from random import Random
from typing import NamedTuple

from PIL import Image, ImageDraw
from archer_caladbolg import DRAW_Y, POSES as BLADES, model


class Pose(NamedTuple):
    drop: int  # hip and shoulder drop from the source standing pose
    turn: int  # shoulder offset, independent of hips
    elbow: tuple  # near elbow
    grip: tuple  # centre of bow hand
    bend: int  # bow limb deflection
    tilt: float  # bow tip forward, radians
    cloth: int  # wind at the knee
    hand: tuple = ()  # free hand centre after loose


# The loaded hand is derived from the pommel. Hold the front arm on target
# during the loose. Only the fingers open and the drawing elbow rolls back.
POSES = {
    20: Pose(3, 16, (-26, -199), (103, -167), 0, 0.28, 6),
    5: Pose(7, 13, (-24, -195), (98, -167), 1, 0.16, 5),
    6: Pose(11, 10, (-29, -191), (99, -167), 2, 0.06, 5),
    7: Pose(15, 6, (-36, -187), (101, -167), 3, 0.02, 4),
    8: Pose(18, 2, (-45, -184), (105, -167), 6, 0, 5),
    9: Pose(20, -1, (-56, -182), (109, -167), 10, 0, 8),
    10: Pose(21, -3, (-65, -182), (112, -167), 14, 0, 12),
    11: Pose(22, -4, (-71, -183), (114, -167), 17, 0, 16),
    21: Pose(22, -4, (-71, -183), (114, -167), 17, 0, 21),
    12: Pose(22, -5, (-73, -183), (115, -167), 13, 0, 24, (-34, -182)),
    17: Pose(22, -6, (-76, -173), (115, -167), -4, 0.01, 29, (-41, -186)),
    18: Pose(21, -6, (-75, -164), (115, -167), 2, 0.03, 35, (-47, -190)),
    19: Pose(19, -5, (-73, -156), (114, -167), 0, 0.04, 38, (-49, -191)),
    13: Pose(16, -3, (-68, -152), (110, -164), 0, 0.10, 32, (-46, -182)),
    14: Pose(12, -1, (-64, -148), (96, -156), 0, 0.22, 24, (-33, -161)),
    22: Pose(8, 0, (-55, -151), (72, -140), 0, 0.33, 16, (-27, -136)),
    15: Pose(4, -3, (-41, -154), (42, -126), 0, 0.43, 9, (-27, -115)),
}


def layer(bank, n):
    sp = bank.sprite(3000, n)
    return {
        (i % sp.width - sp.axis_x, i // sp.width - sp.axis_y): c
        for i, c in enumerate(bank._resolve_pixels(sp)[1])
        if c
    }


ORIGIN = (165, 390)


def xy(x, y):
    return round(x) + ORIGIN[0], round(y) + ORIGIN[1]


def stance(put, src, p):
    """Flex the knees under the hips. Work upwards from unchanging boot soles."""
    # 1000,11 has no bow crossing the boots. The red panels can move
    # independently over the dark inner coat and boots.
    for v in range(-159 + p.drop, 8):
        rise = max(0, min(1, (-v - 31) / (128 - p.drop)))
        y = v - round(p.drop * rise)
        knee = max(0, 1 - abs(y + 76) / 52)
        waist = round((p.turn * 0.45) * rise)
        if (0, y) in src:
            gap = round(knee * p.drop) + 1
            for x in range(-gap, gap + 1):
                put(waist + x, v, src[0, y])
        for side in (-1, 1):
            shift = waist + round(knee * p.drop * (0.75 if side > 0 else -0.36))
            # Follow just the outer red lapel. Preserve the black trouser
            # leg between it and the darker red lining.
            edge = max(
                (x for x in range(14, 80) if src.get((side * x, y)) in (8, 9, 10, 11)), default=0
            )
            inside = edge
            while inside > 6 and src.get((side * (inside - 1), y)) in (8, 9, 10, 11):
                inside -= 1
            for x in range(0, 84):
                c = src.get((side * x, y))
                if c and (x < inside or x > edge or not edge):
                    put(side * x + shift, v, c)
            if not edge:
                continue
            flow = p.cloth if side < 0 else p.cloth * 0.19
            u = min(1, max(0, (y + 150) / 106))
            extra = round(flow * u**2.2)
            start = round(extra * 0.41)
            for d in range(start):
                put(shift + side * (inside + d), v, 9 if d > 2 else 4)
            width = edge - inside
            for d in range(width + extra - start + 1):
                ink = src.get(
                    (side * (inside + round(d * width / max(1, width + extra - start))), y), 8
                )
                put(shift + side * (inside + start + d), v, ink)


def sleeve(draw, a, b, radius, cuff=False):
    """Pixel folds and metal bracer in the local axes of a sleeve."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    flip = -1 if dx < 0 else 1

    def poly(ink, *points):
        draw.polygon(
            [
                xy(a[0] + t * dx - h * flip * dy / length, a[1] + t * dy + h * flip * dx / length)
                for t, h in points
            ],
            fill=ink,
        )

    r = radius
    poly(
        8,
        (-0.08, -5),
        (0.08, -r),
        (0.36, -r - 1),
        (0.68, -r + 1),
        (0.96, -7),
        (1.07, -4),
        (1.06, 4),
        (0.93, 7),
        (0.63, r - 1),
        (0.22, r),
        (0, r - 3),
        (-0.08, 4),
    )
    poly(
        10,
        (-0.05, -4),
        (0.09, -r + 1),
        (0.37, -r),
        (0.65, -r + 2),
        (0.96, -6),
        (1.04, -3),
        (0.98, 5),
        (0.62, r - 2),
        (0.17, r - 1),
        (0, 5),
    )
    poly(
        9,
        (0.03, 2),
        (0.42, r - 4),
        (0.23, 0),
        (0.67, 5),
        (0.94, 3),
        (0.91, 6),
        (0.62, r - 2),
        (0.2, r - 1),
        (0, 4),
    )
    poly(
        11,
        (0.04, -4),
        (0.18, -r + 2),
        (0.44, -r + 2),
        (0.31, -4),
        (0.69, -r + 3),
        (0.83, -3),
        (0.62, 0),
        (0.27, -2),
        (0.12, 1),
    )
    poly(8, (0.74, -r + 1), (0.94, -6), (0.86, -6), (0.71, 0))
    if cuff:
        poly(2, (0.47, -7), (1, -7), (1, 6), (0.51, 7))
        poly(5, (0.50, -6), (0.96, -6), (0.97, 5), (0.54, 6))
        poly(18, (0.53, -5), (0.92, -5), (0.95, 0), (0.56, 1))
        poly(13, (0.55, -4), (0.91, -4), (0.89, -2), (0.56, -2))
        poly(23, (0.59, -4), (0.74, -4), (0.62, -3))


def bow(draw, put, release, p, n, blade):
    # Source 3100,12 has a clean grip. Map both ends of the string with
    # exactly the same transform as the tips, including bow rotation.
    co, si = cos(p.tilt), sin(p.tilt)
    gx, gy = p.grip

    def limb_scale(v):
        # The grip is at chest level. Keep the lower tip clear of the
        # leading boot through maximum rebound and throughout recovery.
        return 0.928 if v < 0 else 0.798

    def point(x, y):
        u, v = x - 115, y + 205
        k = max(0, (abs(v) - 22) / (154 if v < 0 else 156))
        u -= p.bend * k * k
        v *= limb_scale(v)
        v += p.bend * k * (0.56 if v < 0 else -0.56)
        return gx + co * u - si * v, gy + co * v + si * u

    top, bottom = point(48, -379), point(48, -23)
    if n not in (14, 22, 15):
        if n == 12:
            anchor = BLADES[11][:2]
        elif blade and n != 20:
            anchor = BLADES[blade][:2]
        else:
            anchor = point(48, -213)
            if n in (17, 18):
                anchor = (anchor[0] + {17: 10, 18: -4}[n], DRAW_Y)
        path = [xy(*pt) for pt in (top, anchor, bottom)]
        draw.line([(x - 1, y) for x, y in path], fill=26)
        draw.line(path, fill=13)
        # Outline the lit strand on both sides at character scale.
        for start, end in zip(path, path[1:]):
            draw.line([(x + 1, y) for x, y in (start, end)], fill=19)
    # Draw by inverse lookup, including the very thin ends of the limbs.
    # The grip itself remains in front of the far wrist.
    rng = Random(7301)
    for yy in range(-380, 0):
        for xx in range(-95, 195):
            x, y = xx - gx, yy - gy
            u, v = co * x + si * y, -si * x + co * y
            scale = limb_scale(v)
            extent = (154 if v < 0 else 156) * scale - 0.56 * p.bend
            k = max(0, (abs(v) - 22 * scale) / extent)
            a = round(115 + u + p.bend * k * k)
            b = round(-205 + (v + p.bend * k * (0.56 if v > 0 else -0.56)) / scale)
            if a < (96 if -222 <= b <= -188 else 48) or b > -23:
                continue
            if a < 54 and -371 < b < -29:
                continue
            ink = release.get((a, b))
            # The release cel also contains a moving red lapel behind the
            # lower limb. Only the grip contains skin and sleeve colours.
            if not ink or (b > -188 and ink not in (19, 24, 26)):
                continue
            if ink not in (14, 15, 16, 17):
                if n == 15:
                    continue
                if n in (14, 22):
                    fade = abs(b + 205) - (112 if n == 14 else 42) + (a * 5 % 17)
                    if fade > 0:
                        if rng.random() < 0.025 and fade < 64:
                            tx = xx - rng.randint(1, 20)
                            put(tx, yy, 13)
                            put(tx + 1, yy - 1, 19)
                        continue
                    if fade > -5:
                        ink = 19
            put(xx, yy, ink)


def build(bank):
    release, legs, grip = (layer(bank, n) for n in (12, 14, 6))
    for n, p in POSES.items():
        img = Image.new("P", (430, 402))
        draw = ImageDraw.Draw(img)
        buf = img.load()

        def put(x, y, ink):
            buf[xy(x, y)] = ink

        blade = 11 if n == 21 else n if n in BLADES else None
        stance(put, legs, p)
        gx, gy = p.grip
        # The wrist sits below the arrow rest. Straighten the far elbow
        # as the shoulders settle behind the line of aim.
        shoulder = (p.turn + 24, -201 + p.drop)
        elbow = ((shoulder[0] + gx) * 0.5, (shoulder[1] + gy) * 0.5 + max(0, 114 - gx) * 0.35)
        sleeve(draw, shoulder, elbow, 10)
        sleeve(draw, elbow, (gx - 5, gy), 8)
        sleeve(draw, (p.turn - 8, -207 + p.drop), p.elbow, 11)
        if n in (14, 22, 15):
            draw.ellipse([xy(gx - 9, gy - 7), xy(gx + 7, gy + 6)], fill=14)
        bow(draw, put, release, p, n, blade)
        # Neck and head are one rigid piece. Keep the original armour,
        # shoulder contours and the buckle at the waist.
        for (x, y), ink in release.items():
            if y < -159 and -25 <= x <= 34 and (y < -222 or -17 <= x <= 30 or y >= -184):
                shift = p.turn * min(1, 0.45 + (-159 - y) / 85)
                nod = round(max(0, min(1, (-y - 204) / 16)) * p.drop * 0.12)
                put(x + shift + nod, y + p.drop + nod, ink)

        if blade:
            hx = BLADES[blade][0] + 13
            sleeve(draw, p.elbow, (hx - 6, DRAW_Y), 8, True)
            for x, y, ink, _ in model(blade):
                put(x, y, ink)
            for (x, y), ink in grip.items():
                if -15 <= x <= 8 and -214 <= y <= -199 and 14 <= ink <= 17:
                    put(x + hx + 3, y + 206 + DRAW_Y, ink)
        else:
            hx, hy = p.hand
            sleeve(draw, p.elbow, (hx - 5, hy), 8, True)
            draw.ellipse([xy(hx - 9, hy - 5), xy(hx + 2, hy + 4)], fill=15)
            # Fingers point towards the bow as they slip off the string.
            angle = {
                12: 0.20,
                17: 0.05,
                18: -0.12,
                19: -0.24,
                13: -0.05,
                14: 0.48,
                22: 0.67,
                15: 1.48,
            }[n]
            co, si = cos(angle), sin(angle)
            for (x, y), ink in release.items():
                if x <= -85 and -210 <= y <= -182:
                    u, v = (-95 - x) * 0.88, (y + 198) * 0.8
                    put(hx + co * u - si * v, hy + si * u + co * v, ink)
        if n == 12:
            # The interpolated release pose can draw before the first
            # projectile sprite. Keep the same contour for this single tick,
            # precisely under the first flight cel. No second hitbox.
            for x, y, ink, _ in model(11):
                put(x, y, ink)
        left, upper, right, lower = img.getbbox()
        yield dict(
            group=3000,
            number=n,
            width=right - left,
            height=lower - upper,
            axis_x=ORIGIN[0] - left,
            axis_y=ORIGIN[1] - upper,
            pal_index=0,
            format=0,
            payload=img.crop((left, upper, right, lower)).tobytes(),
        )
