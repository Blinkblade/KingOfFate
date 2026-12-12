"""UBW sprite pass. Keep the indexed 4225 originals and their individual textures.

The ten solid sprites fit the existing AIR boxes. The eight distant silhouettes
are anchored at their tips for ground contact, with no gameplay collisions.
"""
from random import Random
from PIL import Image, ImageDraw, ImageFilter

# Source, blade length, grip length, half width, guard span/2, lean, profile
MODELS = [
    (0,108,54,11,28,-12,0), (1,140,65,14,32,14,1),
    (2,140,69,12,34,-16,2), (3,175,81,17,41,20,3),
    (4,169,81,14,40,-18,4), (5,240,108,22,54,-32,5),
    (6,279,121,21,60,37,0), (7,204,98,18,49,8,6),
    (8,294,140,28,66,-7,7), (9,267,127,24,61,6,2),
    (7,195,96,21,51,-49,3), (4,215,101,17,49,57,5),
    (8,225,94,28,59,-12,1), (2,185,90,16,55,28,4),
    (9,235,108,28,60,41,6), (6,220,96,22,48,-64,7),
    (5,240,100,21,54,17,2), (3,225,105,20,58,-32,0)
]
# Blade edge, sampled along its length. Fractional widths leave room for the bevel.
EDGES = [
    [(0,.68),(.09,1),(.78,.75),(1,0)],
    [(0,.55),(.14,1),(.24,.68),(.66,.74),(.79,1),(1,0)],
    [(0,1),(.65,.75),(.9,.45),(1,0)],
    [(0,.63),(.12,.88),(.25,.7),(.30,1),(.87,.9),(1,0)],
    [(0,.68),(.08,1),(.17,.72),(.7,.62),(.9,.85),(1,0)],
    [(0,.93),(.13,1),(.19,.60),(.24,.86),(.8,.69),(1,0)],
    [(0,.6),(.11,1),(.15,.81),(.19,.97),(.22,.66),(.75,.8),(1,0)],
    [(0,.60),(.09,.78),(.14,1),(.81,.97),(.93,.62),(1,0)]
]
STEEL = [(195,206,224),(194,157,147),(175,204,214),(210,198,171),
         (174,184,213),(200,160,154),(205,193,201),(185,202,216)]


def mix(a,b,t):
    return tuple(max(0,min(255,round(x+(y-x)*t))) for x,y in zip(a,b))


def sword(bank, index):
    src, length, grip, width, span, lean, style = MODELS[index]
    far = index >= 10
    # Twelve straight, cold-steel blades among six heavier silhouettes.
    slender = index in (0,1,2,4,5,6,9,10,11,13,15,17)
    if slender:
        width = max(6, round(length*.044))
        grip = max(54, round(grip*.84))
        span = round(span*.81)
    sp = bank.sprite(3105,src)
    art = Image.frombytes('RGBA',(sp.width,sp.height),bank.rgba(sp)[0])
    # Read each row separately so the source tilt is applied exactly once.
    rows = []
    for y in range(art.height):
        row = [c[:3] for c in (art.getpixel((x,y)) for x in range(art.width)) if c[3]]
        rows.append(row or [(40,18,29)])
    rng = Random(4225+index)
    ink, brass, ivory = (21,17,27),(129,78,54),(201,171,134)
    steel = mix(STEEL[style], (167,174,184), .34)
    if style in (0,2,6):
        brass,ivory = (81,84,99),(184,194,208)
    if style in (3,5):
        brass,ivory = (110,50,43),(196,140,111)
    if slender:
        steel,brass,ivory = (181,198,219),(86,93,109),(194,205,210)
    image = Image.new('RGBA',(220,length+grip+8))
    draw = ImageDraw.Draw(image)
    def pt(x,y):
        return (110+round(x+lean*y/length),grip+3+round(y))
    def line(coords, color, w=1):
        draw.line([pt(x,y) for x,y in coords],color,width=w,joint='curve')
    def poly(coords,color):
        draw.polygon([pt(x,y) for x,y in coords],color)
    # Stretch the original hilt texture, retaining wrapped grip and pommel.
    r = max(3,round(width*.25))
    for y in range(-grip+1,1):
        row = rows[round(sp.axis_y*(1+y/grip))]
        for x in range(-r,r+1):
            c = row[round((x+r)*(len(row)-1)/(2*r))]
            image.putpixel(pt(x,y),mix(c,ink,.45))
    for y in range(-grip+2,0,3*r):
        line([(-r,y),(r,y+r)],(134,81,54),2)
        line([(-r,y+1),(0,y+r*.5)],brass)
    # Facets follow source pixels with a reflected band of warm light across the steel.
    edge = EDGES[style]
    if slender:
        edge = [(0,.83),(.09,1),(.72,.74),(.89,.46),(1,0)]
    for y in range(length+1):
        t = y/length
        (a,wa),(b,wb) = next((a,b) for a,b in zip(edge,edge[1:]) if b[0]>=t)
        radius = max(1,round(width*(wa+(wb-wa)*(t-a)/(b-a))))
        row = rows[sp.axis_y+round(t*(sp.height-sp.axis_y-1))]
        for x in range(-radius,radius+1):
            u = x/radius
            base = row[round((u+1)*.5*(len(row)-1))]
            metal = mix(ink,steel,.81 if u<0 else .27)
            c = mix(metal,base,.55)
            if slender:
                c = mix(metal,base,.26)
                if abs(x) <= 1:
                    c = (39,35,45)
            elif abs(u)<.18:
                c = mix(ink,(169,29,40),.46 if style in (1,3,5,7) else .12)
            if radius-abs(x)<=(1 if slender else 2):
                c = steel if x<0 else mix(steel,ink,.5)
            streak = abs(t-.27-.065*u-.076*(index%5))
            shine = max(0,1-streak/.19)*.34+max(0,1-streak/.016)*.19
            # Stepped reflections and occasional worn edges, fixed in sprite space.
            c = mix(c,(232,233,226),round(shine*7)/7+rng.uniform(-.035,.035))
            if x==-radius: c = (239,237,218) if t<.86 and y%29>2 else steel
            if x==radius: c = ink
            image.putpixel(pt(x,y),c)
    # Hand-set guard profiles, inset details and thin broken reflections.
    for sign in (-1,1):
        reach = span*sign
        if slender:
            h = (index%3-1)*span*.145
            line([(0,0),(reach*.72,h),(reach,h-2)],ink,6)
            line([(0,-1),(reach*.72,h-1),(reach,h-3)],brass,3)
            line([(0,-2),(reach*.72,h-2)],ivory)
            continue
        h = (-.15,.30,-.45,.08,-.30,.48,-.18,.25)[style]*span
        hook = h + (1 if style%2 else -1)*span*.17
        arm = [(0,-r*2),(reach*.53,h*.58-r),(reach*.88,h-r),
               (reach,hook),(reach*.84,h+r),(reach*.45,h*.6+r),(0,3*r)]
        poly(arm,ink)
        line(arm[:4],brass,max(2,r))
        line(arm[:3],ivory,2)
        line(arm[4:6],(128,70,48),2)
        if style in (1,7):
            # The backswept branches break up the straight cross silhouette.
            arc = [(0,-r*2),(reach*.28,-span*.32),(reach*.61,-span*.43),
                   (reach*.80,-span*.66)]
            line(arc,ink,2*r+1)
            line(arc,brass,r)
            line(arc,ivory)
        if style in (5,6):
            line([(0,r),(reach*.32,span*.32),(reach*.66,span*.48)],ink,r+2)
            line([(0,r),(reach*.32,span*.32),(reach*.66,span*.48)],brass,r-1)
    for y,sz in [(-grip+2*r,r+1),(0,2*r)]:
        if y < 0:
            line([(-sz,y),(sz,y)],ink,2*r+1)
            line([(-sz,y-r),(sz,y-r)],brass,2)
            line([(-sz,y),(0,y)],ivory)
            continue
        if slender:
            poly([(-r,-5),(r,-5),(r+2,2),(0,11),(-r-2,2)],brass)
            line([(-r,-5),(-r,2),(0,11)],ivory)
            continue
        if style in (0,2,4,6):
            # Engraved wheel and recessed boss.
            rad = sz if style in (4,6) else round(sz*.76)
            cx,cy = pt(0,y)
            for scale,color in [(1,ink),(.84,ivory),(.69,brass),(.51,ink),(.23,steel)]:
                a = round(rad*scale)
                draw.ellipse((cx-a,cy-a,cx+a,cy+a),fill=color)
            continue
        if style in (3,5):
            plate = [(-sz,y-sz*.6),(sz,y-sz*.6),(sz*.7,y+sz*.54),(0,y+sz*1.6),
                     (-sz*.7,y+sz*.54)]
            poly(plate,ink)
            line(plate+[plate[0]],brass,2)
            line([(-sz*.5,y),(0,y+sz*.8),(sz*.5,y)],ivory,2)
            continue
        diamond = [(0,y-sz),(-sz,y),(0,y+sz*1.5),(sz,y)]
        poly(diamond,ink)
        line(diamond+[diamond[0]],brass,2)
        line(diamond[:3],ivory)
        poly([(0,y-sz*.7),(-sz*.56,y),(0,y+sz),(sz*.5,y)],(139,14,34))
        line([(0,y-sz*.6),(-sz*.45,y),(0,y+sz*.4)],(182,75,66),2)
    # Small nicks break the bevel without changing its overall silhouette.
    for _ in range(length//17):
        y = rng.randrange(length//7, length*3//4)
        x = rng.randrange(-width//3,width//3)
        line([(x-1,y+2),(x+2,y-1)],mix(ink,steel,.54))
    line([(0,length*.6),(0,length*.74)],mix(steel,ink,.48))
    # A one-pixel dark keyline keeps silver edges readable against light stages.
    mask = image.getchannel('A')
    outline = Image.new('RGBA',image.size,ink)
    outline.putalpha(mask.filter(ImageFilter.MaxFilter(3)))
    outline.alpha_composite(image)
    if far:
        outline.putalpha(outline.getchannel('A').point(lambda a: round(a*.72)))
    outline.paste((0,0,0,0),mask=outline.getchannel('A').point(lambda a: 0 if a else 255))
    box = outline.getbbox()
    anchor = pt(0,length if far else 0)
    return outline.crop(box),(anchor[0]-box[0],anchor[1]-box[1])
