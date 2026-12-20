"""Generate Archer's combat effects and projectile sprites (Pillow >= 9.1).

All drawing coordinates are relative to the AIR axis. No character palette edits.
Run after build_air_bow.py via scripts/build_archer_art.ps1.
"""
import math
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFilter
from kofassets import sff
from archer_caladbolg import DRAW_Y, model
from archer_ubw import MODELS, sword

ROOT = Path(__file__).resolve().parents[1]
SFF = ROOT / "game/chars/archer/archer.sff"
RED = (170, 22, 39)
BLOOD = (93, 13, 31)
COPPER = (178, 95, 58)
STEEL = (151, 169, 187)
LIGHT = (236, 231, 210)
DARK = (24, 20, 29)
TAU = math.tau


def polar(a, r, aspect=1):
    return math.cos(a) * r * aspect, math.sin(a) * r


class Canvas:
    """Draw at double resolution, trimming the result without moving its origin."""
    def __init__(self, width=440, height=440, origin=(220, 220)):
        self.origin = origin
        self.layer = Image.new("RGBA", (width * 2, height * 2))
        self.pen = ImageDraw.Draw(self.layer)

    def points(self, pts):
        ox, oy = self.origin
        return [(round(2*(x+ox)), round(2*(y+oy))) for x, y in pts]

    def line(self, pts, color, width=1):
        self.pen.line(self.points(pts), color, width=max(1, round(2*width)), joint="curve")

    def poly(self, pts, color):
        self.pen.polygon(self.points(pts), color)

    def ring(self, radius, color, width, aspect=1, start=0, extent=TAU):
        self.line([polar(start+extent*i/100, radius, aspect) for i in range(101)],
                  color, width)

    def flare(self, x, y, radius, color):
        self.poly([(x+dx, y+dy) for dx,dy in
                   (polar(i*TAU/8, radius if i%2 == 0 else radius*.21) for i in range(8))], color)

    def render(self, fade=1, glow=.23, tint=RED):
        width, height = self.layer.size
        layer = self.layer.resize((width//2, height//2), Image.Resampling.LANCZOS)
        halo = Image.new("RGBA", layer.size, tint)
        halo.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda a: a*glow))
        halo.alpha_composite(layer)
        halo.putalpha(halo.getchannel("A").point(lambda a: a*fade if a > 4 else 0))
        # Match the SFF reader's zero RGB convention for transparent pixels.
        halo.paste((0, 0, 0, 0), mask=halo.getchannel("A").point(lambda a: 255 if not a else 0))
        box = halo.getbbox()
        return halo.crop(box), (self.origin[0]-box[0], self.origin[1]-box[1])


def slash(group, frame, count):
    # Ellipse centre and sweep follow each family of cuts in sprite coordinates.
    cx, cy, rx, ry, start, sweep = {
        7200: (22, -202, 157, 90, 1.84, -2.62),
        7210: (28, -148, 157, 33, -1.45, 2.91),
        7220: (18, -146, 164, 97, -.37, 3.18),
        7230: (6, -143, 151, 133, -1.48, 2.58),
        7260: (32, -139, 153, 142, 1.26, -2.84),
    }[group]
    canvas = Canvas(460, 400, (189, 350))
    t = frame/(count-1)
    lo, hi = max(0, t*1.28-.55), min(1, .38+t*1.33)
    def arc(i, scale):
        a = start+sweep*(lo+(hi-lo)*i/72)
        return cx+scale*rx*math.cos(a), cy+scale*ry*math.sin(a)
    # Keep the outer path clean. Break only the trailing edge into brush marks.
    rng = Random(group)
    taper = [math.sin(math.pi*i/72) for i in range(73)]
    rough = [rng.uniform(.6,1.28) for _ in taper]
    for width, color in [(.28, (*BLOOD,122)), (.13, (*RED,188)),
                         (.052, STEEL), (.019, LIGHT)]:
        if group == 7210:
            width *= 1.8
        outer = [arc(i,1) for i in range(73)]
        inner = [arc(i,1-width*taper[i]*rough[i]) for i in range(72,-1,-1)]
        canvas.poly(outer+inner, color)
    for _ in range(23):
        i = rng.randrange(4,64)
        r = rng.uniform(.68,1.04)
        canvas.poly([arc(i,r),arc(i+4,r+.018),arc(i+rng.randrange(5,10),r+.023)],
                    rng.choice([(*RED,170),(*STEEL,145),(*BLOOD,160)]))
    if group == 7260:
        for a,b in [(7,21),(23,55),(56,70)]:
            canvas.line([arc(i,.63) for i in range(a,b)], STEEL, 2)
            canvas.line([arc(i,.59) for i in range(a,b-2)], RED, 4)
    canvas.line([arc(i,1.006) for i in range(46,65)], LIGHT, 2)
    return canvas.render(.86*(1-.74*t**3), .13)


def pulse(group, frame, count):
    t = frame/(count-1)
    canvas = Canvas()
    rng = Random(group)
    if group == 7191:
        # Split silver rim and short cracks, open in the centre.
        r = 36+130*(1-(1-t)**3)
        for i in range(11):
            a = i*TAU/11 + .12*t
            extent = rng.uniform(.32,.56)
            canvas.ring(r, (*STEEL,183), 6, .52, a,extent)
            canvas.ring(r+2, LIGHT, 2, .52, a,extent*.77)
            canvas.ring(r*.74, (*RED,162), 2, .52, -a,.25)
            p = [polar(a+offset,r*size,.52) for offset,size in
                 [(0,1),(.06,.89),(.15,.86),(.10,.72)]]
            canvas.line(p,STEEL,2)
            dist = r + rng.uniform(12,44)*t
            canvas.poly([polar(a,dist,.52),polar(a+.08,dist-9,.52),
                         polar(a+.035,dist+9,.52)], LIGHT)
        return canvas.render(1-.94*t*t,.28,(100,142,194))
    if group == 7240:
        r = 92-60*t
        for i in range(3):
            a = i*TAU/3+t*2.2
            canvas.ring(r, RED, 4, 1,a,1.53)
            canvas.ring(r*.79, STEEL, 2, 1,-a,1.7)
            # Branched projection circuits close in from the broken outer rim.
            for j in range(3):
                b = a+j*.54
                nodes = [polar(b+da,r*k) for da,k in
                         [(0,1.26), (0,1), (.16,.86), (.16,.64), (.28,.49)]]
                canvas.line(nodes, (*RED,212), 3)
                canvas.line(nodes[1:3], LIGHT, 1.5)
                canvas.line([nodes[2], polar(b+.31,r*.84)], COPPER, 2)
            canvas.flare(*polar(a,r), 6, LIGHT)
        canvas.ring(9+22*t,RED,5)
        canvas.flare(0,0, 9+24*t, LIGHT)
        return canvas.render(1-.67*t**3,.47)
    # Contact is thrown forward. Release has a narrower fan and a short backwash.
    hit = group == 7190
    r = (150 if hit else 110)*(1-(1-t)**3)+23
    for i in range(29 if hit else 16):
        a = rng.uniform(-1.36,1.22) if hit else rng.uniform(-.72,.72)
        if i%4 == 0:
            a += math.pi
        d = rng.uniform(.45,1.04)*r
        w = rng.uniform(.015,.085)
        head = d + rng.uniform(6,26)
        foot = d*t**.68
        canvas.poly([polar(a,foot),polar(a+w,(d+foot)*.52),
                     polar(a,head),polar(a-w*.4,d*.94)],
                    rng.choice([COPPER,RED,STEEL,LIGHT]))
    for i,a in enumerate([-.89,.13,.67,2.08,2.95,4.38]):
        length = (125 if hit else 85)*rng.uniform(.53,1.26)*(1-t)**2
        canvas.poly([(0,0),polar(a-.39,length*.21),polar(a,length),
                     polar(a+.14,length*.35)],LIGHT if i%2 else RED)
    canvas.flare(0,0,36*(1-t),LIGHT)
    return canvas.render(1-.91*t**2,.37)


def ground(group, frame, count):
    canvas = Canvas()
    t = frame/(count-1)
    if group == 7280:
        # Counter-rotating toothed rings, projected onto the floor by ZSS.
        for radius, teeth, sign in [(156,24,1),(105,12,-1)]:
            phase = t*TAU/teeth*sign
            canvas.ring(radius,BLOOD,14)
            canvas.ring(radius-8,RED,4)
            canvas.ring(radius+6,STEEL,2)
            rng = Random(teeth)
            for i in range(teeth):
                a = i*TAU/teeth+phase
                tooth = [polar(a+v,radius+h) for v,h in
                         [(-.064,4),(-.047,17),(.047,17),(.064,4)]]
                canvas.poly(tooth, rng.choice([COPPER,(142,65,44),RED]))
                canvas.line(tooth[:3], LIGHT, 1.5)
                canvas.line([polar(a-.03,radius+12),polar(a+.01,radius+7)],BLOOD,3)
                canvas.ring(radius-20,RED,3,1,a,.14)
                if i%3 == 0:
                    canvas.flare(*polar(a,radius-21),5,LIGHT)
        canvas.ring(56,COPPER,3)
        for i in range(6):
            a = TAU*i/6+t*.5
            canvas.line([polar(a,54),polar(a,91)],RED,6)
        return canvas.render(.96,.52)
    rng = Random(7270)
    canvas = Canvas(400,140,(260,113))
    for i in range(12):
        x = rng.uniform(-146,20)*(.15+t)
        h = rng.uniform(14,48)*(1-t)
        canvas.poly([(x-33,0),(x-51,-h),(x-7,-h*.4),(x+35,0)],
                    (*rng.choice([STEEL,(123,108,104),BLOOD]),rng.randrange(48,113)))
    for i in range(13):
        x = rng.uniform(-211,72)*(.15+t)
        y = -rng.uniform(15,80)*4*t*(1-t)-2
        canvas.line([(x,y),(x*.88,y*.84)], COPPER if i%3 else STEEL,1.6)
    return canvas.render(1-.95*t,.07)


def spiral(bank, frame):
    """Reuse the full-draw model, aligning its point with Clsn1.right."""
    pose = bank.sprite(3000, 11)
    palette = bank.palettes[pose.pal_index].colours
    image = Image.new("RGBA", (416, 64))
    pen = ImageDraw.Draw(image)
    ox, oy = 264, 32
    for side in (-1, 1):
        for i in range(3):
            x = ox - 244 + i*44 - frame*8
            y = oy + side*(7 + i*3)
            pen.polygon([(x,y), (x+96,y-side*3), (x+56,y-side*3)], (*RED, 146))
    for x, y, ink, _ in model(11):
        rgb = palette[ink][:3]
        if ink in (13, 46) and abs(x-50-frame*57) < 10:
            rgb = LIGHT
        image.putpixel((ox+x-106, oy+y-DRAW_Y), (*rgb, 255))
    return image, (ox, oy)


def detonation(frame):
    """Two successive pressure fronts followed by cooling shards."""
    c = Canvas()
    rng = Random(3006)
    for start in (0,4):
        if frame < start:
            continue
        age = frame-start
        radius = (42,96,144,163,173,181,188,193,196,197,198,199)[age]
        strength = max(0,1-age/7)
        if not strength:
            continue
        for i in range(26):
            a = i*TAU/26 + start*.44 + rng.uniform(-.09,.09)
            outer = radius*rng.uniform(.66,1.24)
            inner = radius*(.03+.095*age)
            c.poly([polar(a-.23,inner),polar(a-.08,outer*.73),
                    polar(a,outer),polar(a+.12,outer*.68),polar(a+.29,inner)],
                   (*rng.choice([BLOOD,RED,(228,62,29)]),round(204*strength)))
            c.line([polar(a-.1,outer*.58),polar(a,outer*.88)],
                   (255,155,84,round(222*strength)),rng.uniform(1,5))
            if i%3:
                c.ring(radius,(*LIGHT,round(210*strength)),max(1,6-age),1,a,.22)
            if age<4:
                c.poly([polar(a-.23,inner),polar(a-.13,outer*.57),
                        polar(a,outer*.75),polar(a+.16,inner)],(246,108,40,210))
        if age<4:
            for size,color in [(1,(255,191,80)),(.71,LIGHT)]:
                c.poly([polar(j*TAU/33, size*rng.uniform(27,94)*(1-age*.17))
                        for j in range(33)],color)
    rng = Random(3005)
    for i in range(39):
        a = rng.random()*TAU
        distance = (1-.78**(frame+1))*rng.uniform(100,211)
        c.line([polar(a,distance-16),polar(a+.014,distance)],
               rng.choice([COPPER,RED,LIGHT]),rng.uniform(1,3))
    return c.render(min(1,(12-frame)/5),.75,(254,59,14))


def projectile(group, number):
    """Local +X follows travel. The opaque body stays inside the old hit range."""
    phase = number
    angle = math.pi/4 if group == 2700 else 0
    co, si = math.cos(angle), math.sin(angle)
    canvas = Canvas(500,590,(204,252))
    def point(x,y):
        return x*co-y*si, x*si+y*co
    def shape(coords, color):
        canvas.poly([point(x,y) for x,y in coords],color)
    if group == 1205:
        tail, tip = 0,202
    elif group == 2700:
        tail, tip = -75,75
    else:
        tail, tip = -57,135
    # Taper the translucent wake behind the sprite; only the embers move.
    for side in (-1,1):
        length = 68+14*side
        shape([(tail-length,side*12),(tail+13,side*3),(tip-32,side*4),
               (tail+13,side*9)], (*RED,111))
        for i in range(4):
            x = tail+18-(i*23+phase*8)%87
            y = side*(6+((i*7+phase*3)%12))
            canvas.line([point(x,y),point(x+13,y*.88)], (*STEEL,146),1.6)
    if group == 1205:
        w, guard, span = 11, 48, 24
        steel = (148,157,174)
        shape([(tail,-4),(guard,-4),(guard,4),(tail,4)],DARK)
        for x in range(tail+4,guard-3,7):
            canvas.line([point(x,-4),point(x+3,4)], COPPER,2)
        for side in (-1,1):
            h = w*side
            profile = [(guard,h),(tip-34,h*.74)]
            edge = [point(x,y) for x,y in profile] + [point(tip,0)]
            canvas.poly([point(guard,0)] + edge,
                  steel if side < 0 else (57,42,56))
            canvas.line(edge,LIGHT,2)
            bend = -10
            shape([(guard-7,0),(guard+bend-4,span*side),(guard+7,h),(guard+15,0)],COPPER)
            canvas.line([point(guard+bend-4,span*side), point(guard+5,h)],LIGHT,2)
        canvas.line([point(guard,0),point(tip-9,0)],DARK,3)
        canvas.line([point(guard+12,0),point(tip-39,0)],RED,1)
        x = tip-32-phase*9
        shape([(x,-8),(x+5,-8),(x-6,-1),(x-16,-1)],LIGHT)
        shape([(guard-8,0),(guard,-8),(guard+13,0),(guard,8)],DARK)
        canvas.line([point(guard-3,-3),point(guard+8,0),point(guard-3,3)],COPPER,2)
        canvas.flare(*point(tip-32-phase*9,-w*.8),5,LIGHT)
    else:
        for width,color in [(11,DARK),(6,BLOOD),(2,STEEL)]:
            canvas.line([point(tail,0),point(tip-15,0)], color,width)
        for side in (-1,1):
            h = side*12
            shape([(tail-4,h),(tail+16,h*.7),(tail+37,0),(tail+11,0)],RED)
            canvas.line([point(tail-4,h),point(tail+16,h*.7),point(tail+37,0)],STEEL,1.5)
            shape([(tip-40,h),(tip,0),(tip-27,0)],(78,82,96) if side==1 else STEEL)
            canvas.line([point(tip-40,h),point(tip,0)], LIGHT if side<0 else DARK,2)
            shape([(tip-35,h*.56),(tip-10,0),(tip-28,0)],BLOOD)
            for i in range(3):
                x = tail+6+i*7
                canvas.line([point(x,h*.69),point(x+6,0)],DARK,2)
        for x in (tail+32,tip-44,tip-50):
            canvas.line([point(x,-5),point(x,5)],COPPER,2)
        canvas.flare(*point(tip-35,0),[4,7,5][phase],LIGHT)
    return canvas.render(glow=.1)


def draw_charge(frame):
    """Red filaments tighten around the blade, leaving the silver core clear."""
    c = Canvas()
    t = frame/11
    rng = Random(7300)
    for i in range(19):
        a = i*TAU/19 + .25*t
        phase = (rng.random()+t*.85) % 1
        r = (1-phase)*(110-65*t)+11
        def point(distance, angle):
            return math.cos(angle)*distance*1.45, math.sin(angle)*distance
        c.line([point(r+18,a-.13),point(r,a)], (255,38,40,156), 1.1)
        c.flare(*point(r,a), 1+phase*2, (255,157,107,215))
    for side in (-1,1):
        for j in range(2):
            path = []
            for k in range(23):
                u = k/22
                x = -111 + u*202
                wave = math.sin(u*8 - t*7 + j*2) * math.sin(math.pi*u)
                y = side*(7+(15-12*t)*(1+wave)+rng.uniform(-2,2))
                path.append((x,y))
            c.line(path, (197,12,34,176), 2.7)
            c.line(path[4+j:15+j], (255,103,66,205), 1.1)
        # Rotating partial arcs converge on the grip at full draw.
        a = (0 if side == 1 else math.pi) + t*2
        c.ring(66-46*t, (246,35,53,210), 2.3, .43, a, 2.3)
        c.ring(65-46*t, (255,160,103,220), 1, .43, a, 1.3)
    c.flare(0,0,6+18*t**4,(255,202,164,238))
    return c.render(fade=.55+.45*t, glow=1.3, tint=(249,15,36))


def release_wave(frame):
    """Short compression flash and an expanding broken wave at the bow."""
    c = Canvas()
    t = frame/8
    r = 27+108*(1-(1-t)**2)
    for side in (-1,1):
        for j in range(3):
            a = (0 if side == 1 else math.pi)+.19+j*.84+t*.55
            c.ring(r, (230,65,55,190), 6*(1-t), .32, a, .76)
            c.ring(r+3, (*LIGHT,232), 2.7*(1-t), .32, a, .68)
    rng = Random(7301)
    for i in range(24):
        side = 1 if i%2 else -1
        y = side*rng.uniform(12,74)
        x = rng.uniform(-32,52)
        dx = rng.uniform(52,132)
        tail = (x-dx*t, y*(.65+t))
        c.poly([tail, (tail[0]+dx*(1-t),tail[1]*.61),
                (tail[0]+12,tail[1]-side*4)],
               rng.choice([(*LIGHT,186),(255,69,42,193),(*STEEL,140)]))
    if frame < 3:
        length = (137,98,60)[frame]
        c.poly([(-length,0),(-3,-5),(length,0),(3,5)],(*LIGHT,240))
        c.flare(0,0,length*.49, (*LIGHT,245))
    return c.render(fade=(1-t)**1.2, glow=.78, tint=(251,59,37))


def sprites():
    counts = {7190:14,7191:10,7200:4,7210:4,7220:4,7230:4,
              7240:12,7250:7,7260:5,7270:12,7280:11}
    for group,count in counts.items():
        draw = ground if group >= 7270 else pulse if group in (7190,7191,7240,7250) else slash
        for i in range(count):
            yield group,i,draw(group,i,count)
    # Keep the indexed originals intact and sample their texture on every build.
    bank = sff.Sff.load(str(SFF))
    for i in range(12):
        yield 7300,i,draw_charge(i)
    for i in range(8):
        yield 7301,i,release_wave(i)
    for i in range(len(MODELS)):
        yield 3120,i,sword(bank,i)
    for i in range(3):
        yield 3005,i,spiral(bank,i)
    for i in range(12):
        yield 3006,i,detonation(i)
    for group in (1005,1205,2700):
        for i in range(3):
            yield group,i,projectile(group,i)


def main():
    with tempfile.TemporaryDirectory(dir=SFF.parent) as work:
        output = Path(work)/"fx.sff"
        cmd = [sys.executable, str(ROOT/"tools/sffpack/sffpack.py"),
               "set-sprite", str(SFF), "--out", str(output)]
        expected = {}
        for group,number,(image,(x,y)) in sprites():
            key = f"{group},{number}"
            path = Path(work)/f"{group}_{number}.png"
            image.save(path)
            expected[group,number] = (image.tobytes(), x, y)
            cmd += ["--sprite", f"{key}={path}", "--axis", f"{key}={x},{y}"]
        subprocess.run(cmd, check=True)
        check = sff.Sff.load(str(output))
        for key, original in expected.items():
            sp = check.sprite(*key)
            if (check.rgba(sp)[0],sp.axis_x,sp.axis_y) != original:
                raise ValueError(f"Effect pixel or axis mismatch: {key}")
        # Windows scanners can briefly deny renames of the newly written SFF.
        for attempt in range(41):
            try:
                output.replace(SFF)
                break
            except PermissionError as exc:
                if getattr(exc, "winerror", None) != 32 or attempt == 40:
                    raise
                time.sleep(.25)
        print(f"Verified {len(expected)} effects and projectile frames")


if __name__ == "__main__":
    main()
