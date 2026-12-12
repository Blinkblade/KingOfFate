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

from PIL import Image, ImageDraw, ImageFilter
from kofassets import sff

ROOT = Path(__file__).resolve().parents[1]
SFF = ROOT / "game/chars/archer/archer.sff"
RED = (244, 36, 52)
GOLD = (255, 174, 50)
LIGHT = (255, 248, 211)
DARK = (48, 13, 38)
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

    def render(self, fade=1):
        width, height = self.layer.size
        layer = self.layer.resize((width//2, height//2), Image.Resampling.LANCZOS)
        halo = Image.new("RGBA", layer.size, (255, 71, 17))
        halo.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda a: a*.78))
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
    for scale, width, color in [(1,.34,(*RED,145)), (1,.18,RED),
                                (1,.085,GOLD), (1,.036,LIGHT), (.81,.026,(*GOLD,188))]:
        if group == 7210:
            width *= 1.8
        outer = [arc(i,scale) for i in range(73)]
        inner = [arc(i,scale-width*math.sin(math.pi*i/72)) for i in reversed(range(73))]
        canvas.poly(outer+inner, color)
    if group == 7260:
        canvas.line([arc(i, .63) for i in range(16,72)], LIGHT, 3)
        canvas.line([arc(i, .58) for i in range(9,62)], RED, 5)
    rng = Random(group)
    for _ in range(15):
        i = rng.randrange(4,68)
        r = rng.uniform(.65,1.08)
        canvas.line([arc(i,r),arc(i+3,r+.03)], GOLD, rng.uniform(.6,2))
    canvas.flare(*arc(66,1), 9, LIGHT)
    return canvas.render(1-.74*t**3)


def pulse(group, frame, count):
    t = frame/(count-1)
    canvas = Canvas()
    rng = Random(group)
    if group == 7191:
        # A hollow shield keeps both silhouettes visible during perfect guard.
        r = 36+130*(1-(1-t)**3)
        for size, color, width in [(r, GOLD, 5), (r-7, LIGHT, 2), (r*.69, RED, 3)]:
            canvas.ring(size, color, width, .52)
        for i in range(8):
            a = i*TAU/8+t
            canvas.ring(r+11, LIGHT, 3, .52, a,.39)
            canvas.flare(*polar(a,r,.52), 7, LIGHT)
    elif group == 7240:
        r = 92-60*t
        for i in range(3):
            a = i*TAU/3+t*2.2
            canvas.ring(r, GOLD, 3, 1,a,1.53)
            canvas.ring(r*.79, RED, 4, 1,-a,1.7)
            canvas.flare(*polar(a,r), 12, LIGHT)
        canvas.flare(0,0, 12+34*t, LIGHT)
    else:
        # Angular contact sparks and a compact, asymmetric bowstring flash.
        hit = group == 7190
        r = (150 if hit else 110)*(1-(1-t)**3)+23
        canvas.ring(r, (*RED,165), 3)
        for i in range(16 if hit else 9):
            a = rng.random()*TAU
            distance = rng.uniform(.59,1.08)*r
            start = distance*t**.65
            mid = (distance+start)*.5
            canvas.poly([polar(a,start),polar(a+.046,mid),polar(a,distance+22),
                         polar(a-.046,mid)], GOLD if i%3 else LIGHT)
        for angle in (.28, 1.85, 3.42, 4.99):
            length = (140 if hit else 94)*(1-t)**2
            canvas.poly([(0,0),polar(angle-.45,length*.24),polar(angle,length),
                         polar(angle+.45,length*.24)], LIGHT)
        canvas.flare(0,0,49*(1-t),LIGHT)
    return canvas.render(1-.91*t**2)


def ground(group, frame, count):
    canvas = Canvas()
    t = frame/(count-1)
    if group == 7280:
        # Counter-rotating toothed rings, projected onto the floor by ZSS.
        for radius, teeth, sign in [(156,24,1),(105,12,-1)]:
            phase = t*TAU/teeth*sign
            canvas.ring(radius,RED,9)
            canvas.ring(radius-8,GOLD,3)
            canvas.ring(radius+6,LIGHT,2)
            for i in range(teeth):
                a = i*TAU/teeth+phase
                canvas.poly([polar(a+v,radius+h) for v,h in
                             [(-.064,4),(-.047,17),(.047,17),(.064,4)]], GOLD)
                canvas.flare(*polar(a,radius-21),6,LIGHT)
        canvas.ring(56,GOLD,3)
        for i in range(6):
            a = TAU*i/6+t*.5
            canvas.line([polar(a,54),polar(a,91)],RED,6)
        return canvas.render(.88)
    rng = Random(7270)
    canvas = Canvas(400,140,(260,113))
    for i in range(25):
        x = rng.uniform(-211,72)*(.15+t)
        y = -rng.uniform(15,83)*4*t*(1-t)-2
        canvas.line([(x,y),(x*.85,y*.72)], GOLD if i%3 else LIGHT,1.7)
    for i in range(8):
        x = rng.uniform(-148, 12)*(.15+t)
        h = rng.uniform(16,49)*(1-t)
        canvas.poly([(x-33,0),(x-32,-h),(x-7,-h*.4),(x+35,0)],(255,176,102,90))
    return canvas.render(1-.95*t)

def projectile(group, number):
    """Local +X follows travel. The opaque body stays inside the old hit range."""
    rain = group == 3105
    variant = number % 10 if rain else 0
    phase = number//10 if rain else number
    angle = math.pi/2 if rain else math.pi/4 if group == 2700 else 0
    co, si = math.cos(angle), math.sin(angle)
    canvas = Canvas(500,590,(204,252))
    def point(x,y):
        return x*co-y*si, x*si+y*co
    def shape(coords, color):
        canvas.poly([point(x,y) for x,y in coords],color)
    if rain:
        tip = [110,142,142,177,171,242,281,206,296,269][variant]
        tail = -round(tip*.47)
    elif group == 1205:
        tail, tip = 0,202
    elif group == 2700:
        tail, tip = -75,75
    else:
        tail, tip = -57,135
    # Taper the translucent wake behind the sprite; only the embers move.
    for side in (-1,1):
        length = 68+14*side
        shape([(tail-length,side*12),(tail+13,side*3),(tip-32,side*4),
               (tail+13,side*9)], (*RED,132))
        for i in range(4):
            x = tail+18-(i*23+phase*8)%87
            y = side*(6+((i*7+phase*3)%12))
            canvas.line([point(x,y),point(x+13,y*.88)], (*GOLD,185),1.6)
    if rain or group == 1205:
        w = [8, 12, 9, 15, 12, 17, 14, 12, 21, 18][variant] if rain else 11
        guard = 0 if rain else 48
        span = 23+variant*2 if rain else 24
        steel = [(177,214,255), (254,170,86), (255,92,89)][variant%3]
        shape([(tail,-4),(guard,-4),(guard,4),(tail,4)],DARK)
        for x in range(tail+4,guard-3,7):
            canvas.line([point(x,-4),point(x+3,4)], GOLD,2)
        for side in (-1,1):
            h = w*side
            profile = [(guard,h),(tip-34,h*.74)]
            if rain and variant % 3 == 1:
                profile = [(guard,h), (tip*.24,h*1.18), (tip*.36,h*.65),
                           (tip*.73,h*.65), (tip*.77,h), (tip*.87,h*.74)]
            elif rain and variant % 3 == 2:
                profile = [(guard,h*.66), (tip*.21,h), (tip*.8,h), (tip*.94,h*.55)]
            edge = [point(x,y) for x,y in profile] + [point(tip,0)]
            canvas.poly([point(guard,0)] + edge,
                  steel if side < 0 else (118,23,52))
            canvas.line(edge,LIGHT,2)
            bend = (-1,0,1)[variant%3]*10
            shape([(guard-7,0),(guard+bend-4,span*side),(guard+7,h),(guard+15,0)],GOLD)
            canvas.line([point(guard+bend-4,span*side), point(guard+5,h)],LIGHT,2)
        canvas.line([point(guard,0),point(tip,0)],LIGHT,2)
        if rain:
            for i in range(variant//3+1):
                x = tip*(.17+.095*i)
                shape([(x-6,0),(x,-4),(x+6,0),(x,4)], GOLD)
                canvas.flare(*point(x,0), 3, LIGHT)
        canvas.flare(*point(guard,0),12,RED)
        canvas.flare(*point(guard,0),6,LIGHT)
        canvas.flare(*point(tail,0),6,GOLD)
        canvas.flare(*point(tip-32-phase*9,-w*.8),8,LIGHT)
    else:
        heavy = group == 3005
        for width,color in [(10,DARK),(7,RED),(2,LIGHT)]:
            canvas.line([point(tail,0),point(tip-15,0)], color,width)
        for side in (-1,1):
            h = side*(17 if heavy else 12)
            shape([(tail-4,h),(tail+16,h*.7),(tail+37,0),(tail+11,0)],RED)
            canvas.line([point(tail-4,h),point(tail+16,h*.7),point(tail+37,0)],GOLD,2)
            shape([(tip-40,h),(tip,0),(tip-27,0)],GOLD if side==1 else LIGHT)
            shape([(tip-35,h*.56),(tip-10,0),(tip-28,0)],RED)
            if heavy:
                canvas.line([point(tip-69,h),point(tip-50,h*.35)],GOLD,3)
        for x in (tail+32,tip-44,tip-50):
            canvas.line([point(x,-5),point(x,5)],GOLD,2)
        canvas.flare(*point(tip-35,0),[6,10,8][phase],LIGHT)
    return canvas.render()


def sprites():
    counts = {7190:14,7191:10,7200:4,7210:4,7220:4,7230:4,
              7240:12,7250:7,7260:5,7270:12,7280:11}
    for group,count in counts.items():
        draw = ground if group >= 7270 else pulse if group in (7190,7191,7240,7250) else slash
        for i in range(count):
            yield group,i,draw(group,i,count)
    for group in (1005,1205,2700,3005,3105):
        for i in range(30 if group == 3105 else 3):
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
        output.replace(SFF)
        print(f"Verified {len(expected)} effects and projectile frames")


if __name__ == "__main__":
    main()
