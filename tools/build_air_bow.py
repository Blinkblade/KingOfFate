"""Build indexed airborne bow poses after transcode, before effect conversion."""
import math
from pathlib import Path

from archer_caladbolg import DRAW_Y, draw_sword, model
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


def aim_bow(source, entry):
    """Move the arms about the shoulders, retaining the standing body and feet."""
    n = entry["number"]
    drawn = n <= 11
    aim = DRAW_Y
    # Pull the nocking hand back and extend the bow hand along the same line.
    wrist = {5: 20, 6: 15, 7: 10, 8: 5, 9: -1, 10: -6, 11: -9, 12: 47, 13: 45}[n]
    reach = {5: -14, 6: -10, 7: -7, 8: -4, 9: -2}.get(n, 0)

    # Use the unoccluded face and bow from release. The original draw has
    # the old weapon baked across the eyes, fingers and upper bow limb.
    def layer(number):
        sp = source.sprite(3000, number)
        buf = source._resolve_pixels(sp)[1]
        return {(i % sp.width-sp.axis_x, i // sp.width-sp.axis_y): c
                for i,c in enumerate(buf) if c}

    # Use the standing canvas throughout the draw. The old overhead frame
    # has no room above the shoulder for the top limb of an upright bow.
    if drawn:
        canvas = source.sprite(3000, 11)
        entry.update(width=canvas.width, height=canvas.height,
                     axis_x=canvas.axis_x, axis_y=canvas.axis_y)
    pose = layer(11 if drawn else n)
    release = layer(12 if drawn else n)
    pixels = {(x,y): c for (x,y),c in pose.items()
              if y >= -173 and (x < 30 or y < -62)
              and x < (65 if drawn else 80) and c != 26}
    # The lower tip obscures the front boot. Recover it from the same stance
    # after the bow is gone, keeping the original axis and coat tails.
    pixels.update({(x,y): c for (x,y),c in layer(14).items() if x >= 30 and y >= -62})
    drop = aim + 211
    for (x,y),ink in release.items():
        if y >= -173 or (ink == 26 and 41 <= x <= 49):
            continue
        if x < -15 and drawn:
            continue
        if x < 30:
            pixels[x,y] = ink
        elif x < 97 and -213 <= y <= -190:
            # Unfold the bow arm without raising the wrist.
            v = y + round(drop*(x-30)/67)
            u = x + round(reach*(x-30)/67)
            pixels[u, v] = ink
            if x in (46, 47, 48, 49) and ink != 26:
                pixels.setdefault((u-1,v), ink)

    # Flex the limbs around the grip while keeping the tips clear of the boots.
    for (x,y),ink in release.items():
        if x < 43 or y > -36 or (x < 50 and y > -377):
            continue
        if x < 97 and -221 <= y <= -145:
            continue
        if y < -145 or x >= (77 if y < -64 else 67):
            shift = drop if y <= -180 else round(drop*(-36-y)/144)
            flex = min(1, (y+381)/160, (-36-y)/110)
            pixels.setdefault((x+round(reach*max(0,flex)), y+shift), ink)

    if drawn:
        # Use the bent drawing arm from the nocking pose. Pivot the upper
        # sleeve at the shoulder, and the bracer and fist at the elbow.
        elbow_y = aim - 7
        elbow_dx = round((wrist+9)*0.75)
        for (x,y),ink in release.items():
            if -55 <= x < -12 and -222 < y < -184:
                v = y+round((elbow_y+202)*(-12-x)/43)
                u = x+round(elbow_dx*(-12-x)/43)
                pixels[u, v] = ink
                pixels.setdefault((u,v+1), ink)
        for (x,y),ink in layer(6).items():
            if -59 <= x <= 8 and -213 <= y <= -199 and ink not in (45,52,53,76):
                if x > -15 and ink not in (14,15,16,17):
                    continue
                u = (x+59)/56
                target = x+round(elbow_dx*(1-u)+(wrist+3)*u)
                v = y+205+aim-round((1-u)*7)
                pixels[target,v] = ink
                pixels.setdefault((target+1,v), ink)

    # The string converges at the nock while held and snaps forward at release.
    for x0,y0,x1,y1 in [(48,-381+drop,wrist,aim),(wrist,aim,68,-36)]:
        for y in range(y0,y1):
            x = round(x0+(x1-x0)*(y-y0)/(y1-y0))
            pixels.setdefault((x,y),26)
    if drawn:
        for x,y,ink,grip in model(n):
            if grip and abs(x-wrist)<13 and pixels.get((x,y)) in (14,15,16,17):
                continue
            pixels[x,y] = ink

    w, h = entry["width"], entry["height"]
    buf = bytearray(w*h)
    for (x,y),ink in pixels.items():
        u,v = entry["axis_x"]+x, entry["axis_y"]+y
        if 0 <= u < w and 0 <= v < h:
            buf[v*w+u] = ink
    entry["payload"] = bytes(buf)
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
        if sprite.group == 3000 and 2 <= sprite.number <= 4:
            draw_sword(entries[-1])
        if sprite.group == 3000 and 5 <= sprite.number <= 13:
            aim_bow(source, entries[-1])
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
