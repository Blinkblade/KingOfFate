"""Build indexed airborne bow poses after transcode, before effect conversion."""
import math
from pathlib import Path

from kofassets import sff, sffwrite

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "game/chars/archer/archer.sff"
GROUP = 2690
# Bow image, waist pivot, jump image, screen-space aim, waist relative to AIR axis.
POSES = [
    (3, 65, 88, 4, 12, 6, -152),
    (4, 60, 89, 5, 21, 8, -160),
    (5, 59, 228, 5, 33, 9, -166),
    (6, 62, 224, 6, 40, 10, -170),
    (7, 63, 219, 6, 44, 10, -171),
    (8, 63, 218, 6, 45, 10, -171),
    (9, 114, 227, 6, 45, 8, -172),
    (10, 114, 224, 7, 43, 5, -163),
    (11, 65, 88, 7, 23, 4, -150),
]
# Jump waist and polygon following the belt, coat tails and boots, excluding blades.
LEGS = {
    4: (94, 75, [(69,69),(107,75),(150,106),(153,154),(117,153),
                 (108,184),(77,211),(44,211),(33,137),(62,94)]),
    5: (85, 65, [(64,52),(96,67),(125,81),(147,122),(103,114),(93,117),
                 (75,164),(43,164),(47,121),(18,114)]),
    6: (92, 65, [(69,53),(110,65),(161,65),(136,91),(128,99),
                 (107,101),(97,124),(72,137),(47,128),(49,86),(36,91),(65,68)]),
    7: (89, 66, [(65,61),(108,66),(170,64),(170,95),(127,89),
                 (123,108),(90,112),(75,164),(39,164),(44,111),(51,82),(65,74)]),
}


def inside(x, y, polygon):
    odd = False
    for (a, b), (c, d) in zip(polygon, polygon[1:] + polygon[:1]):
        if (b > y) != (d > y) and x < a + (y-b)*(c-a)/(d-b):
            odd = not odd
    return odd


def compose(source, pose):
    n, px, py, jump, degrees, waist_x, waist_y = pose
    pixels = {}
    lx, ly, outline = LEGS[jump]
    legs = source.sprite(41, jump)
    upper = source.sprite(2650, n)
    for sprite in (upper, legs):
        if sprite.format != 0 or sprite.pal_index != 0:
            raise ValueError("Expected indexed Archer sprites in palette 0")
    for i, colour in enumerate(source._resolve_pixels(legs)[1]):
        y, x = divmod(i, legs.width)
        if colour and inside(x, y, outline):
            # The jump carries twin blades. Fill the bit crossing the rear coat.
            if jump in (6, 7) and x < 68 and y < 91 and colour not in (8, 9, 10, 11):
                colour = 10 if y < 81 else 9
            if jump == 4 and x >= 140 and y >= 130 and colour not in (8, 9, 10, 11):
                continue
            if jump == 5 and x > 99 and y > 112 and colour in (23, 19, 24, 26):
                continue
            pixels[x-lx, y-ly] = colour

    # Overlap the belt and coat as the pelvis tucks under the ribcage.
    for y in range(-10, 9):
        for x in range(-19, 15):
            pixels.setdefault((x, y), 4 if x > -14 else 9)

    # Sample backwards so steep bowstrings stay continuous in the indexed image.
    angle = math.radians(degrees)
    co, si = math.cos(angle), math.sin(angle)
    data = source._resolve_pixels(upper)[1]
    for y in range(-265, 232):
        for x in range(-175, 315):
            u = round(x*co + y*si)
            v = round(y*co - x*si)
            if not (0 <= px+u < upper.width and 0 <= py+v < upper.height):
                continue
            if v > 3 and not (5 <= n <= 10 and u > 87 - v*.10 and v < 135):
                continue
            colour = data[(py+v)*upper.width + px+u]
            if colour:
                pixels[x,y] = colour

    # Connect the lower tip to the drawing hand; the old string ran across
    # the standing coat, which is absent in the crouched silhouette.
    if 5 <= n <= 10:
        hand = -16 if n < 9 else 55
        for v in range(-64, 104):
            u = hand + (80-hand)*(v+64)/167
            point = (round(u*co - v*si), round(u*si + v*co))
            pixels.setdefault(point, 26)

    left = min(x for x,y in pixels)
    top = min(y for x,y in pixels)
    width = max(x for x,y in pixels) - left + 1
    height = max(y for x,y in pixels) - top + 1
    buf = bytearray(width*height)
    for (x,y), colour in pixels.items():
        buf[(y-top)*width+x-left] = colour
    return dict(group=GROUP, number=n, width=width, height=height,
                axis_x=-left-waist_x, axis_y=-top-waist_y, pal_index=0,
                format=0, payload=bytes(buf))


def draw_sword(entry):
    """Keep the hand and bow fixed. Unfold the exposed point as the string draws."""
    n = entry["number"]
    buf = bytearray(entry["payload"])
    w = entry["width"]
    ax = entry["axis_x"]
    if n in range(7, 11):
        old, new = [(193, 165), (218, 179), (244, 197), (243, 218)][n-7]
        # Beyond the bow only the four dedicated blade colours move.
        for row in range(0, len(buf), w):
            start = row + ax + 136
            end = row + ax + old + 1
            strip = buf[start:end]
            if not any(v in (45, 52, 53, 76) for v in strip):
                continue
            for i, v in enumerate(strip):
                if v in (45, 52, 53, 76):
                    buf[start+i] = 0
            for i in range(new-135):
                v = strip[round(i*(old-136)/(new-136))]
                if v in (45, 52, 53, 76):
                    buf[start+i] = v
    # Cool steel on the lit face, keep the dark return and the open flutes.
    entry["payload"] = bytes(buf).translate(bytes.maketrans(bytes([45,76]), bytes([76,13])))
    entry.pop("link", None)


def main():
    source = sff.Sff.load(str(TARGET))
    entries = []
    for sprite in source.sprites:
        if sprite.format != 0 or sprite.group == GROUP:
            raise ValueError("Run immediately after indexed transcode")
        entries.append(dict(group=sprite.group, number=sprite.number,
                            width=sprite.width, height=sprite.height,
                            axis_x=sprite.axis_x, axis_y=sprite.axis_y,
                            pal_index=sprite.pal_index, format=0,
                            payload=source._resolve_pixels(sprite)[1]))
        if sprite.is_linked:
            entries[-1]["link"] = sprite.linked_source_index
        if sprite.group == 3000 and 2 <= sprite.number <= 11:
            draw_sword(entries[-1])
    entries.extend(compose(source, pose) for pose in POSES)
    temp = TARGET.with_suffix(".airbow.tmp")
    temp.write_bytes(sffwrite.build_sff_v2(entries, [p.colours for p in source.palettes]))
    check = sff.Sff.load(str(temp))
    for entry in entries:
        sprite = check.sprite(entry["group"], entry["number"])
        if check._resolve_pixels(sprite)[1] != entry["payload"]:
            raise ValueError("Airborne bow SFF round trip failed")
    temp.replace(TARGET)
    print("Verified %d indexed sprites including %d airborne poses" % (len(entries), len(POSES)))


if __name__ == "__main__":
    main()
