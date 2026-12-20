"""Indexed Caladbolg key poses, in the standing fighter's AIR coordinates."""
from math import hypot
from random import Random
from typing import NamedTuple

from PIL import Image, ImageDraw
from archer_caladbolg import DRAW_Y, model


class Pose(NamedTuple):
    lean: int           # shoulder displacement relative to the fixed belt
    rear: int           # string hand until release, wrist thereafter
    elbow: tuple
    front: int          # bow grip
    bend: int           # limb deflection relative to the grip
    wind: int           # coat lag
    lift: int = 0       # free hand after release
    lower: int = 0      # bow hand during recovery


# Both feet stay planted. The elbow leads the draw, the wrist follows.
# The string passes the resting position once before the limbs settle.
POSES = {
    5:  Pose( 10,  22, (-26,-166),  88,  0,  0),
    6:  Pose(  8,  16, (-34,-173),  93,  4,  2),
    7:  Pose(  4,   8, (-44,-181),  99, 10,  6),
    8:  Pose( -1,  -2, (-55,-192), 105, 17, 12),
    9:  Pose( -7, -12, (-65,-202), 110, 24, 23),
    10: Pose(-12, -21, (-74,-208), 113, 30, 34),
    11: Pose(-15, -26, (-79,-211), 115, 34, 46),
    12: Pose(-19, -78, (-54,-220), 116, -9, 52, -17),
    17: Pose(-22,-103, (-69,-219), 116,  5, 61, -31),
    18: Pose(-18,-118, (-76,-213), 115, -2, 70, -39),
    19: Pose(-10,-110, (-68,-207), 115,  1, 53, -28),
    13: Pose( -2, -94, (-60,-192), 110,  0, 30,   6),
    14: Pose(  2, -72, (-53,-171),  94,  0, 16,  34, 22),
    15: Pose(  2, -42, (-39,-161),  61,  0,  5,  59, 49),
}


def layer(bank, n):
    sp = bank.sprite(3000, n)
    data = bank._resolve_pixels(sp)[1]
    return {(i % sp.width-sp.axis_x, i // sp.width-sp.axis_y): c
            for i,c in enumerate(data) if c}


def sleeve(draw, a, b, radius, cuff=False):
    """Construct a tapered sleeve in bone-local coordinates."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = hypot(dx,dy)
    def poly(ink, *points):
        draw.polygon([(round(a[0]+t*dx-h*dy/length)+160,
                       round(a[1]+t*dy+h*dx/length)+370) for t,h in points], fill=ink)
    r = radius
    poly(8, (-.12,-3), (0,-r), (.30,-r-1), (.8,-r+2), (1.08,-5),
         (1.1,4), (.8,r-1), (.15,r+1), (-.12,5))
    poly(9, (-.08,-3), (.04,-r+1), (.52,-r+1), (1,-5), (1,5),
         (.62,r-1), (0,r-1))
    poly(10, (.03,-r+2), (.38,-r+1), (.9,-5), (.96,3), (.76,5),
         (.39,2), (.55,6), (.09,5))
    poly(11, (.08,-r+3), (.32,-r+2), (.25,-5), (.69,-5), (.83,-2),
         (.51,0), (.38,-2), (.16,1))
    poly(8, (.15,r), (.45,r-3), (.33,2), (.59,r-2))
    if cuff:
        poly(2, (.55,-8), (.98,-7), (1,6), (.61,7))
        poly(5, (.59,-6), (.96,-5), (.97,4), (.64,6))
        poly(18, (.61,-5), (.92,-4), (.94,0), (.63,-1))
        poly(13, (.63,-5), (.91,-4), (.90,-3), (.64,-3))


def build(bank):
    """Return a dedicated draw and recoil sequence in the original palette."""
    release, legs, grip = (layer(bank, n) for n in (12,14,6))
    for n,p in POSES.items():
        held = n <= 11
        img = Image.new("P", (420, 382))
        draw = ImageDraw.Draw(img)
        buf = img.load()

        def put(x,y,ink):
            buf[x+160,y+370] = ink

        # The bow and the glove come from the unobstructed release pose.
        # Both tips bend back while the grip stays at one height.
        string_x = p.rear if held else p.front-68-p.bend*2
        top = (p.front-67-p.bend, -349+round(.53*p.bend))
        bottom = (p.front-47-p.bend, -36-round(.38*p.bend))
        if not p.lower:
            draw.line([(x+160,y+370) for x,y in (top,(string_x,DRAW_Y),bottom)], fill=26)
        front_shoulder = (22+p.lean, -201)
        front_elbow = ((front_shoulder[0]+p.front)//2, -186+round((115-p.front)*.63))
        sleeve(draw, front_shoulder, front_elbow, 10)
        sleeve(draw, front_elbow, (p.front-6,-170+p.lower), 8)
        sleeve(draw, (-9+p.lean,-207), p.elbow, 11)

        # Keep the original boot contact and belt. Sweep only the coat panels,
        # leaving the interior of the legs and the knee armour intact.
        for (x,y),ink in legs.items():
            if y >= -166:
                put(x,y,ink)
        w = p.wind
        if w > 6:
            def panel(ink, *pts):
                draw.polygon([(x+160,y+370) for x,y in pts], fill=ink)
            tail = -48-w
            hem = -54-round(.93*w)
            panel(8, (-19,-156),(-42,-127),(tail+10,hem-19),(tail,hem-6),
                  (tail+2,hem+4),(-52,-72),(-29,-107))
            panel(9, (-19,-156),(-42,-126),(tail+6,hem-15),(tail,hem),
                  (tail+20,hem-4),(-50,-82),(-24,-132))
            panel(10, (-20,-156),(-42,-126),(tail+10,hem-17),
                  (tail+3,hem-4),(tail+28,hem-14),(-43,-112))
            panel(11, (-20,-153),(-42,-124),(tail+13,hem-18),(-44,-117))
            panel(8, (-25,-134),(-49,-92),(tail+10,hem+7),(-55,-92))
            if w >= 20:
                panel(10, (-34,-132), (tail+19,hem-10), (tail-8,hem-7),
                      (tail+9,hem-4), (-53,-108))
                panel(8, (tail+4,hem+1), (tail+26,hem-7), (tail+19,hem))
                panel(11, (tail+14,hem-17), (tail+9,hem-12), (-53,-118))
            panel(9, (19,-152),(38,-127),(58+w//3,-68-w//3),
                  (58,-55-w//3),(39,-96))
            panel(11, (21,-149),(36,-125),(55+w//3,-73-w//3),(46,-95))

        # Torso twists from the belt. Translate the entire head with the neck.
        for (x,y),ink in release.items():
            if y < -166 and -15 <= x < 30 and ink != 26:
                shift = round(p.lean*min(1,(-166-y)/42))
                put(x+shift,y,ink)
        if p.lower:
            # The palm closes over the gap previously occupied by the grip.
            u, v = 160+p.front, 200+p.lower
            draw.polygon([(u-9,v+2),(u-4,v-7),(u+5,v-5),(u+6,v+6),(u-4,v+7)], fill=14)
        shards = Random(7301)
        for (x,y),ink in release.items():
            if x < 43 or y > -36 or (x < 50 and y > -377):
                continue
            if x < 97 and -221 <= y <= -145:
                continue
            if y >= -145 and x < (77 if y < -64 else 67):
                continue
            if p.lower:
                # Lower the glove and break up the projected bow from the tips.
                if ink in (14,15,16,17):
                    put(x+p.front-115,y+32+p.lower,ink)
                elif n == 14:
                    distance = abs(y+202)
                    edge = 59 + ((x*3+7)%19) - distance
                    if edge > 0:
                        put(x+p.front-115,y+32+p.lower,ink if edge > 6 else 19)
                    elif shards.random() < .014:
                        u = 160+x+shards.randint(-32,0)
                        v = 370+y+shards.randint(20,46)
                        draw.polygon([(u,v),(u+5,v-8),(u+3,v-1)],
                                     fill=shards.choice((19,21,24,27)))
                continue
            v = y + (32 if y <= -180 else round(32*(-36-y)/144))
            t = max(0, (abs(v+170)-23)/(156 if v < -170 else 111))
            u = x+p.front-115-round(p.bend*t*t)
            v += round(p.bend*t*(.53 if v < -170 else -.38))
            # Spring past neutral on release. Backfill rows between samples
            # when the bow straightens and gains vertical extent.
            if p.bend < 0 and (x,y+1) in release and y < -36:
                put(u,v+1,ink)
            put(u,v,ink)

        if held:
            sleeve(draw, p.elbow, (p.rear-6,DRAW_Y), 8, cuff=True)
            for x,y,ink,_ in model(n):
                put(x,y,ink)
            for (x,y),ink in grip.items():
                if -15 <= x <= 8 and -213 <= y <= -199 and ink in (14,15,16,17):
                    put(x+p.rear+3,y+205+DRAW_Y,ink)
        else:
            hand = DRAW_Y+p.lift
            sleeve(draw, p.elbow, (p.rear,hand), 8, cuff=True)
            for (x,y),ink in release.items():
                if x <= -85 and -210 <= y <= -182:
                    if p.lower:
                        # Turn the palm towards the hip as the elbow relaxes.
                        u, v = x+86, y+198
                        if n == 14:
                            put(p.rear+round(.8*u+.6*v),hand+round(-.6*u+.8*v),ink)
                        else:
                            put(p.rear+v,hand-u,ink)
                    else:
                        put(x+p.rear+86,y+198+hand,ink)

        left, upper, right, lower = img.getbbox()
        yield dict(group=3000, number=n, width=right-left, height=lower-upper,
                   axis_x=160-left, axis_y=370-upper, pal_index=0, format=0,
                   payload=img.crop((left,upper,right,lower)).tobytes())
