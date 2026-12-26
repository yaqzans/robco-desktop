"""Draws the silver monitor casing: python3 tools/make_casing.py casing.jpg"""
import math, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
random.seed(2077); W, H, Z = 1920, 1040, 2; w, h = W * Z, H * Z          # drawn at double size, then shrunk
def F(n, bold=True): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), int(n * Z))
def box(a): return tuple(int(v * Z) for v in a)
def soft(m, r): return m.filter(ImageFilter.GaussianBlur(r * Z))
def rmask(b, r): m = Image.new('L', (w, h)); ImageDraw.Draw(m).rounded_rectangle(box(b), int(r * Z), fill=255); return m
def noise(nx, ny, lo, hi): n = Image.new('L', (nx, ny)); n.putdata([random.randint(lo, hi) for _ in range(nx * ny)]); return n.resize((w, h), Image.BICUBIC)
def grad(stops):
    g = Image.new('RGB', (1, h)); px = []
    for y in range(h):
        t = y / h; i = max(j for j, s in enumerate(stops) if s[0] <= t); a, b = stops[i], stops[min(i + 1, len(stops) - 1)]; k = (t - a[0]) / ((b[0] - a[0]) or 1); px.append(tuple(int(p + (q - p) * k) for p, q in zip(a[1], b[1])))
    g.putdata(px); return g.resize((w, h))
def paste(c, m): img.paste(Image.new('RGB', (w, h), c), (0, 0), m)
def k(m, f): return m.point([int(v * f) for v in range(256)])
# brushed silver
img = grad([(0, (206, 210, 213)), (.05, (180, 184, 188)), (.45, (158, 162, 166)), (.88, (146, 150, 154)), (.93, (168, 172, 176)), (1, (118, 122, 126))])
brush = ImageChops.add(noise(24, h, 0, 255).point([v // 2 for v in range(256)]), noise(150, h // 2, 0, 255).point([v // 2 for v in range(256)]))
img = Image.blend(img, Image.merge('RGB', [brush] * 3), .17); paste((255, 255, 255), k(noise(9, 5, 0, 255), .10)); paste((40, 44, 50), k(noise(8, 6, 0, 255), .10))
def raised(b, r, up=True, t=3, s=.75):
    "bevelled edge lit from above"
    m = rmask(b, r); hi = ImageChops.subtract(m, ImageChops.offset(m, 0, int(t * Z))); lo = ImageChops.subtract(m, ImageChops.offset(m, 0, -int(t * Z)))
    paste((255, 255, 255) if up else (20, 22, 25), k(soft(hi, .7), s)); paste((20, 22, 25) if up else (255, 255, 255), k(soft(lo, .7), s))
# outer body edge
body = rmask((4, 3, W - 4, H - 3), 16); paste((26, 28, 31), ImageChops.invert(body)); raised((4, 3, W - 4, H - 3), 16, t=4)
# control strip: slightly recessed panel along the bottom
paste((0, 0, 0), k(rmask((22, 973, W - 22, 1029), 8), .10)); raised((22, 973, W - 22, 1029), 8, up=False, t=2)
# side vents
def slot(b, r=3): paste((14, 15, 17), rmask(b, r)); raised((b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1), r, up=False, t=1.6, s=.9)
def many(boxes, r, dark=(13, 14, 16)):
    m = Image.new('L', (w, h)); d = ImageDraw.Draw(m)
    for b in boxes: d.rounded_rectangle(box(b), int(r * Z), fill=255)
    lit = ImageChops.subtract(ImageChops.offset(m, 0, int(2 * Z)), m); sh = ImageChops.subtract(ImageChops.offset(m, 0, -int(1.5 * Z)), m)
    paste((250, 252, 255), k(lit, .75)); paste((40, 43, 48), k(sh, .5)); paste(dark, m)
many([(x, y, x + 26, y + 5) for x in (19, W - 45) for g in (190, 640) for y in range(g, g + 170, 11)], 2.4)
# seams between plates
sd = Image.new('L', (w, h)); d = ImageDraw.Draw(sd)
for y in (150, 505, 860): d.line(box((8, y, 64, y)), fill=255, width=Z); d.line(box((W - 64, y, W - 8, y)), fill=255, width=Z)
for x in (360, W - 360): d.line(box((x, 5, x, 36)), fill=255, width=Z)
paste((255, 255, 255), k(ImageChops.offset(sd, Z, Z), .7)); paste((24, 26, 29), k(sd, .85))
# fasteners
def ball(x, y, r, c=(176, 180, 184)):
    paste((0, 0, 0), k(soft(rmask((x - r - 1, y - r + 1, x + r + 1, y + r + 3), r + 1), 1.4), .6)); paste(c, rmask((x - r, y - r, x + r, y + r), r)); raised((x - r, y - r, x + r, y + r), r, t=r * .45, s=.7)
def screw(x, y, a):
    ball(x, y, 8.5); d = ImageDraw.Draw(img)
    for q in (a, a + 90): c, s = math.cos(math.radians(q)) * 5, math.sin(math.radians(q)) * 5; d.line(box((x - c, y - s, x + c, y + s)), fill=(34, 36, 40), width=int(2.2 * Z))
for x, y, a in ((26, 24, 20), (W - 26, 24, 65), (40, 1001, 10), (W - 40, 1001, 50)): screw(x, y, a)
for x in list(range(110, 340, 74)) + list(range(400, 1530, 124)) + list(range(1582, 1840, 74)): ball(x, 20, 3.4)
for y in (110, 172, 480, 530, 838, 882): ball(32, y, 3.4); ball(W - 32, y, 3.4)
# sloped frame around the glass: light falls from above, so the top slope is dark and the bottom one bright
o, i = (56, 35, W - 56, 969), (80, 52, W - 80, 950); f = ImageChops.subtract(rmask(o, 34), rmask(i, 40))
paste((0, 0, 0), k(ImageChops.subtract(soft(rmask((o[0] - 3, o[1] - 1, o[2] + 3, o[3] + 5), 36), 4), rmask(o, 34)), .55))
A, B, C, D = (o[0], o[1]), (o[2], o[1]), (o[2], o[3]), (o[0], o[3]); a, b, c_, e = (A[0] + 120, A[1] + 90), (B[0] - 120, B[1] + 90), (C[0] - 120, C[1] - 90), (D[0] + 120, D[1] - 90)
for poly, c in (((A, B, b, a), (92, 96, 100)), ((D, C, c_, e), (196, 200, 204)), ((A, a, e, D), (128, 132, 136)), ((B, b, c_, C), (140, 144, 148))):
    m = Image.new('L', (w, h)); ImageDraw.Draw(m).polygon([box(p) for p in poly], fill=255); paste(c, ImageChops.multiply(m, f))
img = Image.blend(img, Image.composite(Image.merge('RGB', [brush] * 3), img, f), .10); raised(o, 34, t=1.6, s=.9); paste((12, 13, 14), rmask(i, 40))
# speaker grille
paste((0, 0, 0), k(rmask((72, 979, 300, 1023), 6), .16)); raised((72, 979, 300, 1023), 6, up=False, t=1.4)
many([(x + (6 if r % 2 else 0), 984 + r * 7, x + (6 if r % 2 else 0) + 4.6, 988.6 + r * 7) for r in range(5) for x in range(81, 285, 12)], 2.3)
def engrave(x, y, s, n, anchor='mm', c=(36, 38, 42)):
    d = ImageDraw.Draw(img); d.text((x * Z, (y + 1) * Z), s, font=F(n), fill=(236, 239, 242), anchor=anchor); d.text((x * Z, y * Z), s, font=F(n), fill=c, anchor=anchor)
# nameplate
b = (W / 2 - 215, 978, W / 2 + 215, 1024); paste((0, 0, 0), k(soft(rmask((b[0], b[1] + 2, b[2], b[3] + 3), 5), 2), .6)); paste((34, 36, 39), rmask(b, 5)); raised(b, 5, t=1.5, s=.6)
d = ImageDraw.Draw(img); d.rounded_rectangle(box((b[0] + 5, b[1] + 5, b[2] - 5, b[3] - 5)), 3 * Z, outline=(168, 172, 176), width=Z)
d.text((W / 2 * Z, 995 * Z), 'R O B C O   I N D U S T R I E S', font=F(14), fill=(216, 220, 224), anchor='mm'); d.text((W / 2 * Z, 1012 * Z), 'UNIFIED OPERATING SYSTEM  -  MODEL RB-2077', font=F(8.5, False), fill=(168, 172, 176), anchor='mm')
for x in (b[0] + 14, b[2] - 14): ball(x, 1001, 3)
# printed service label
d.rounded_rectangle(box((345, 984, 520, 1018)), 2 * Z, fill=(206, 208, 206), outline=(60, 62, 66), width=Z)
for y, s in ((991, 'SERIAL NO. 52EE5-E7-E8'), (1001, '115V  60HZ  2.4A'), (1011, 'NO USER PARTS INSIDE')): d.text((353 * Z, y * Z), s, font=F(7.4), fill=(38, 40, 44), anchor='lm')
for n, x in enumerate(range(478, 514, 3)): d.line(box((x, 988, x, 1003)), fill=(38, 40, 44), width=(1 + n * 7 % 3) * Z // 2 or 1)
# knobs: pointers are drawn live by robco.py at the real level
def knob(x, label):
    y = 1001; d = ImageDraw.Draw(img)
    for t in range(11): a = math.radians(135 + 27 * t); d.line(box((x + math.cos(a) * 22, y + math.sin(a) * 22, x + math.cos(a) * 26, y + math.sin(a) * 26)), fill=(36, 38, 42), width=Z)
    paste((0, 0, 0), k(soft(rmask((x - 18, y - 14, x + 20, y + 24), 19), 3), .7)); paste((44, 46, 50), rmask((x - 18, y - 18, x + 18, y + 18), 18)); d = ImageDraw.Draw(img)
    for t in range(36): a = math.radians(t * 10); d.line(box((x + math.cos(a) * 15.5, y + math.sin(a) * 15.5, x + math.cos(a) * 18, y + math.sin(a) * 18)), fill=(92, 96, 100), width=Z)
    paste((150, 154, 158), rmask((x - 14, y - 14, x + 14, y + 14), 14)); raised((x - 14, y - 14, x + 14, y + 14), 14, t=4, s=.6); engrave(x - 32, y, label, 9.5, 'rm')
knob(1420, 'VOLUME'); knob(1580, 'BRIGHT')
# power rocker, lamp socket
paste((18, 19, 21), rmask((1672, 984, 1716, 1018), 4)); raised((1672, 984, 1716, 1018), 4, up=False, t=1.4); paste((122, 30, 26), rmask((1676, 988, 1712, 1014), 3)); paste((178, 62, 52), rmask((1676, 988, 1712, 1000), 3)); d = ImageDraw.Draw(img); d.line(box((1694, 991, 1694, 997)), fill=(240, 225, 220), width=2 * Z); d.ellipse(box((1690, 1004, 1698, 1012)), outline=(240, 225, 220), width=int(1.4 * Z)); engrave(1664, 1001, 'POWER', 9.5, 'rm')
ball(1810, 1001, 11, (120, 124, 128)); paste((10, 11, 12), rmask((1803, 994, 1817, 1008), 7)); engrave(1790, 1001, 'ON', 9.5, 'rm')
# light wear: fine scratches and slightly dull corners, all grey
m = Image.new('L', (w, h)); d = ImageDraw.Draw(m)
for _ in range(170): x, y = random.random() * w, random.random() * h; l = random.randint(12, 170); d.line((x, y, x + l, y + l * random.uniform(-.35, .35)), fill=random.randint(20, 105))
m = ImageChops.multiply(m, ImageChops.invert(rmask(i, 40))); paste((60, 63, 68), k(ImageChops.offset(m, 0, 2), .6)); paste((250, 252, 255), k(m, .8))
img = img.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.8, 60, 2))
# ---- age: whitened chips, cracks, scuffs and a dent (white and grey only, no dirt)
def age(im):
    rnd = random.Random(1950); S = 3
    def L(v=0): return Image.new('L', (W, H), v)
    def lay(c, m, f=1): im.paste(Image.new('RGB', (W, H), c), (0, 0), m.point([int(v * f) for v in range(256)]))
    def cloud(cell, seed): q = random.Random(seed); n = Image.new('L', (W // cell + 2, H // cell + 2)); n.putdata([q.randint(0, 255) for _ in range(n.width * n.height)]); return n.resize((W, H), Image.BICUBIC)
    glass = L(); ImageDraw.Draw(glass).rounded_rectangle((80, 52, W - 80, 950), 40, fill=255); metal = ImageChops.invert(glass)
    # dull, oxidised patches
    bright = ImageChops.multiply(metal, im.convert('L').point([255 if v > 84 else 0 for v in range(256)]).filter(ImageFilter.MinFilter(3)))
    haze = ImageChops.multiply(cloud(150, 5), cloud(47, 6)); lay((226, 229, 231), ImageChops.multiply(haze.point([max(0, min(255, (v - 70) * 3)) for v in range(256)]), bright), .30); lay((92, 96, 101), ImageChops.multiply(ImageChops.multiply(cloud(120, 8), cloud(31, 9)).point([max(0, min(255, (v - 95) * 3)) for v in range(256)]), bright), .30)
    # chips: ragged flakes, most of them along the body edge, the frame and the corners
    big = Image.new('L', (W * S // 2, H * S // 2)); d = ImageDraw.Draw(big); q = S / 2
    def flake(x, y, r, stretch=1.0, turn=0.0):
        pts = []
        for i in range(11): a = i / 11 * 6.283; k = r * rnd.uniform(.45, 1.15); u, v = math.cos(a) * k * stretch, math.sin(a) * k; pts.append(((x + u * math.cos(turn) - v * math.sin(turn)) * q, (y + u * math.sin(turn) + v * math.cos(turn)) * q))
        d.polygon(pts, fill=255)
    for _ in range(150):
        side = rnd.random(); t = rnd.random(); near = abs(rnd.gauss(0, 3))
        if side < .30: flake(t * W, 5 + near, rnd.uniform(1, 4.6), rnd.uniform(1, 3))
        elif side < .5: flake(t * W, H - 6 - near, rnd.uniform(1, 4.2), rnd.uniform(1, 3))
        elif side < .75: flake(rnd.choice((6 + near, W - 7 - near)), t * H, rnd.uniform(1, 4.6), rnd.uniform(1, 2.6), 1.57)
        else: x, y, a = rnd.choice(((58 + near, t * 900 + 45, 1.57), (W - 58 - near, t * 900 + 45, 1.57), (80 + t * (W - 160), 37 + near, 0), (80 + t * (W - 160), 967 - near, 0))); flake(x, y, rnd.uniform(.8, 3), rnd.uniform(1, 3.2), a)
    for cx, cy in ((9, 8), (W - 10, 8), (9, H - 9), (W - 10, H - 9)):
        for _ in range(16): flake(cx + rnd.gauss(0, 13), cy + rnd.gauss(0, 9), rnd.uniform(1.2, 5.5), rnd.uniform(1, 2))
    for x, y, r in ((318, 30, 9), (1612, 9, 11), (12, 590, 10), (W - 14, 300, 9), (640, 1033, 10), (1270, 966, 7)):
        for _ in range(7): flake(x + rnd.gauss(0, r), y + rnd.gauss(0, r * .45), rnd.uniform(2, r * .8), rnd.uniform(1, 2.2), rnd.uniform(-.4, .4))
    chip = ImageChops.multiply(big.resize((W, H), Image.LANCZOS), metal)
    lay((44, 47, 52), ImageChops.subtract(ImageChops.offset(chip, 0, -1), chip), .85); lay((250, 251, 252), ImageChops.subtract(ImageChops.offset(chip, 1, 1), chip), .8); lay((233, 235, 236), chip); lay((196, 200, 204), ImageChops.multiply(chip, cloud(3, 12)), .8)
    # hairline cracks with pale lips
    big = Image.new('L', (W * S // 2, H * S // 2)); d = ImageDraw.Draw(big)
    def crack(x, y, a, n):
        for i in range(n):
            a += rnd.gauss(0, .38); l = rnd.uniform(4, 10); nx, ny = x + math.cos(a) * l, y + math.sin(a) * l; d.line((x * q, y * q, nx * q, ny * q), fill=255 - i * 120 // n, width=2 if i < n * .5 else 1); x, y = nx, ny
            if n > 5 and rnd.random() < .22: crack(x, y, a + rnd.choice((-.8, .8)), n // 3)
    for c in ((14, 12, .75, 11), (W - 12, H - 30, 3.7, 12), (1612, 6, 1.9, 7), (6, 590, .1, 8), (W - 6, 300, 3.2, 8), (640, 1036, -1.1, 8), (745, 990, 3.4, 9), (300, 1012, .3, 6)): crack(*c)
    cr = ImageChops.multiply(big.resize((W, H), Image.LANCZOS), metal); lay((248, 250, 251), ImageChops.lighter(ImageChops.offset(cr, 1, 1), ImageChops.offset(cr, -1, 0)), .75); lay((30, 32, 36), cr, .95)
    # scuffs: bundles of short parallel strokes
    m = L(); d = ImageDraw.Draw(m)
    for x, y, a, n in ((180, 24, .1, 16), (1000, 14, -.05, 18), (1730, 26, .2, 14), (34, 420, 1.45, 16), (W - 34, 580, 1.7, 16), (610, 1002, .15, 26), (1250, 1003, -.2, 22), (1040, 961, 0, 18), (32, 905, 1.2, 12)):
        for _ in range(n): u, v, l = x + rnd.gauss(0, 20), y + rnd.gauss(0, 7), rnd.uniform(6, 42); t = a + rnd.gauss(0, .07); d.line((u, v, u + math.cos(t) * l, v + math.sin(t) * l), fill=rnd.randint(50, 190))
    m = ImageChops.multiply(m, metal); lay((70, 74, 79), ImageChops.offset(m, 0, 1), .45); lay((246, 248, 250), m, .85)
    # a shallow dent in the lower left of the frame
    for o, c, f in ((-3, (40, 43, 48), .55), (3, (255, 255, 255), .6)): m = L(); ImageDraw.Draw(m).ellipse((590, 956 + o, 634, 968 + o), fill=255); e = L(); ImageDraw.Draw(e).ellipse((590, 956, 634, 968), fill=255); lay(c, ImageChops.multiply(ImageChops.subtract(e, m).filter(ImageFilter.GaussianBlur(1.6)), metal), f)
    # rubbed nameplate and a torn corner on the service label
    m = L(); d = ImageDraw.Draw(m)
    for _ in range(46): u, v = rnd.uniform(748, 1168), rnd.uniform(980, 1021); l = rnd.uniform(4, 30); d.line((u, v, min(1172, u + l), v + rnd.uniform(-2, 2)), fill=rnd.randint(40, 170))
    lay((196, 200, 204), m, .7); d = ImageDraw.Draw(im); d.polygon(((520, 1018), (499, 1018), (505, 1011), (511, 1012), (514, 1005), (520, 1003)), fill=(168, 172, 176)); d.line((499, 1018, 505, 1011, 511, 1012, 514, 1005, 520, 1003), fill=(246, 247, 246)); d.line((345, 996, 352, 994, 361, 997), fill=(160, 163, 164))
    return im
age(img).save(sys.argv[1], quality=93, subsampling=0)
