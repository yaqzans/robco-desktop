"""Draws the monitor casing, modelled on the terminals in Fallout: New Vegas: python3 tools/make_casing.py casing.jpg
Everything is drawn from scratch as a height map, then lit from above. Needs Pillow and numpy."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, Z = 1920, 1040, 2; w, h = W * Z, H * Z; R = np.random.default_rng(2077); F = np.float32
Y, X = np.mgrid[0:h, 0:w].astype(F); X = (X + .5) / Z; Y = (Y + .5) / Z
def rr(x0, y0, x1, y1, r):
    "signed distance to a rounded box, negative inside"
    qx = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r; qy = np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
def ss(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(a, r): m = float(a.max()) or 1; return np.asarray(Image.fromarray((a / m * 255).clip(0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(r * Z)), F) / 255 * m
def noise(cx, cy): n = R.random((int(H / cy) + 2, int(W / cx) + 2)) * 255; return np.asarray(Image.fromarray(n.astype('u1')).resize((w, h), Image.BICUBIC), F) / 255
def mask(fn): im = Image.new('L', (w, h)); fn(ImageDraw.Draw(im)); return np.asarray(im, F) / 255
def font(n): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', int(n * Z))
# ---- frame: a rounded lip, a flat crown, a step down, then a slope into the glass
shell, glass = rr(5, 4, W - 5, 984, 74), rr(88, 60, W - 88, 942, 70)
di, dg = np.maximum(-shell, 0), np.maximum(glass, 0); u = di / (di + dg + 1e-3)
P = np.interp(u, [0, .03, .07, .13, .20, .36, .39, .43, .46, .54, .60, .80, 1], [0, .42, .68, .90, 1, 1, .96, .62, .56, .55, .50, .30, 0]); hgt = 46 * P * (shell < 0)
# ---- everything around the frame is the metal body, so no corner is left empty. Below it, a full-width control deck
under = shell >= 0; plate = rr(12, 988, W - 12, 1035, 5); fold = under & (plate < 0); hgt += under * 14; hgt -= under * 5 * ss(0, 2.5, -plate)
for x in (232, 640, 1032, 1372, 1590, 1738): hgt -= fold * 3.2 * ss(0, 1, 1.3 - np.abs(X - x))   # seams between the panels
def add(d, up, soft=1.5): global hgt; hgt = hgt + up * ss(0, soft, -d)
SLOTS = [696 + 27 * i for i in range(11)]; slots = np.minimum.reduce([rr(x, 996, x + 8, 1026, 4) for x in SLOTS]); add(slots - 2.5, -2.5, 3); add(slots, -9, 1.2)
def screw(x, y, a, rad=11.5):
    d = np.hypot(X - x, Y - y); global hgt; hgt = hgt - 3 * ss(0, 2, rad + 1.5 - d) * (d < rad + 1.5) + np.sqrt(np.maximum(0, rad ** 2 - d * d)) * .62
    c, s = np.cos(a), np.sin(a); p, q = (X - x) * c + (Y - y) * s, -(X - x) * s + (Y - y) * c; k = rad * .56; hgt = hgt - 6 * np.maximum((np.abs(p) < k) & (np.abs(q) < 1.6), (np.abs(q) < k) & (np.abs(p) < 1.6))
for a in ((36, 1011, .5), (666, 1011, .3), (1006, 1011, 1.1), (1884, 1011, .8), (43, 41, .9, 9), (W - 43, 41, .2, 9), (43, 946, 1.3, 9), (W - 43, 946, .6, 9)): screw(*a)
knobs = [(1142, 'VOLUME'), (1322, 'BRIGHT')]; dark = np.zeros((h, w), F); ring = np.zeros((h, w), F)
for x, _ in knobs:
    d = np.hypot(X - x, Y - 1011); t = np.arctan2(Y - 1011, X - x); ring = np.maximum(ring, ss(0, 1, 24 - d)); dark = np.maximum(dark, ss(0, 1, 20.5 - d))
    hgt += 3 * ss(0, 2, 24 - d) + 9 * ss(0, 2.5, 19.5 + .5 * np.sign(np.sin(t * 22)) - d) - 2.5 * ss(0, 2, 14.5 - d)
words = mask(lambda d: [d.text((x * Z, y * Z), s, font=font(n), fill=255, anchor=a) for x, y, s, n, a in [(k - 34, 1012, t, 12, 'rm') for k, t in knobs] + [(1660, 1012, 'POWER', 14, 'rm'), (1432, 1012, 'COLOR', 12, 'rm'), (1546, 1012, 'LOCK', 12, 'rm')] + [(x, 1027, t, 9, 'mm') for x, t in ((90, 'DISK'), (146, 'NET'), (202, 'CELL'))]]); hgt += 1.6 * blur(words, .4)
btn = rr(1674, 991, 1714, 1031, 4); add(btn - 4, -2, 2)
# parts from the two terminals in the game: amber tags, pale green keys, a rocker switch, a key lock and a maker's badge
tags = np.minimum.reduce([rr(x - 20, 996, x + 20, 1016, 3) for x in (90, 146, 202)]); add(tags - 2.5, 2.5, 2); add(tags, -1.5, 1.5)
KEYS = [(284, 'CLAUDE'), (384, 'WEB'), (484, 'FILES'), (584, 'RADIO')]; keys = np.minimum.reduce([rr(x - 42, 996, x + 42, 1026, 5) for x, _ in KEYS]); add(keys - 3.5, -4, 2); add(keys, 9, 5)
rock = rr(1442, 992, 1492, 1030, 4); add(rock, 3, 2); add(rr(1447, 996, 1487, 1026, 2), -4, 1.5); rk = rr(1449, 998, 1485, 1024, 2); hgt += ss(0, 1.5, -rk) * (5 + 5 * np.clip((1024 - Y) / 26, 0, 1))
dl = np.hypot(X - 1566, Y - 1011); hgt += 5 * ss(0, 2, 15 - dl) - 3 * ss(0, 1.5, 10.5 - dl) + 2 * ss(0, 1, 8 - dl); hole = np.minimum(dl - 2.6, rr(1564.9, 1010, 1567.1, 1018, 1)); add(hole, -9, .8)
badge = rr(1754, 995, 1862, 1027, 4); add(badge, 3, 2); add(rr(1758, 999, 1858, 1023, 2), -2, 1.5); name = mask(lambda d: d.text((1808 * Z, 1011 * Z), 'ROBCO', font=font(20), fill=255, anchor='mm')); hgt += 3 * blur(name, .4)
# ---- light
hgt = blur(hgt - hgt.min(), .45); gy, gx = np.gradient(hgt * Z); n = 1 / np.sqrt(gx * gx + gy * gy + 1); nx, ny = -gx * n, -gy * n
lit = np.clip(nx * -.22 + ny * -.62 + n * .75, 0, 1); spec = np.clip(nx * -.12 + ny * -.40 + n * .91, 0, 1) ** 26
occ = np.clip(1 - (blur(hgt, 9) - hgt) / 26, .35, 1.08)
# ---- dull silver, darker on the inner slope
big = noise(260, 200) * .6 + noise(70, 60) * .4; fine = noise(1.1, 1.1); streak = noise(60, 1.2)
alb = np.where(shell < 0, 1 - .62 * ss(.38, .50, u), .80); chrome = np.maximum.reduce([ss(0, 1, -rock), ss(0, 1, 15 - dl), ss(0, 1, -badge) * (1 - ss(0, 1, -rr(1758, 999, 1858, 1023, 2))), name * .9]); alb = alb * (1 - .7 * ss(0, 1, -rr(1758, 999, 1858, 1023, 2)) * (1 - name)) + .22 * chrome; alb = alb * (.86 + .26 * big) * (.95 + .07 * fine + .03 * streak)
alb = np.where(ring > 0, alb * (1 - .1 * ring), alb) * (1 - .70 * dark) * (1 - .45 * words)
# wear: rubbed edges, small pale chips and fine scratches, no dirt
edge = np.clip((hgt - blur(hgt, 3)) / 2.2, 0, 1); rough = noise(9, 7) * .5 + noise(3.2, 3) * .5; patch = noise(120, 90)
rub = edge * ss(.42, .70, rough) * ss(.35, .75, patch); alb += .42 * rub * (1 - dark)
lip = np.exp(-((u - .05) / .045) ** 2) * (shell < 0) + np.exp(-((u - .375) / .02) ** 2) * (shell < 0) * .8
edges = np.exp(-np.minimum.reduce([np.abs(plate), np.abs(keys - 3), np.abs(rock), np.abs(badge)]) / 3) * under   # the deck is worn where hands and tools touch it
chip2 = ss(.585, .62, rough * .75 + patch * .25 + .07 * edges - .035) * (edges > .12) * (1 - dark); alb += .32 * chip2
chip = ss(.60, .63, rough * .72 + patch * .28 + .10 * lip - .07 + .0) * lip; alb += .5 * np.clip(chip, 0, 1)
def scratches(d):
    for _ in range(170): x, y = R.random() * w, R.random() * h; l = R.integers(10, 130); a = R.normal(0, .5) + (1.57 if x < 80 * Z or x > w - 80 * Z else 0); d.line((x, y, x + np.cos(a) * l, y + np.sin(a) * l), fill=int(R.integers(40, 170)))
alb += .20 * mask(scratches) * (u < .5) + .10 * blur(mask(scratches), .6) * (u < .5)
col = np.stack([alb * lit * occ * c for c in (100, 105, 101)], -1) + (spec * (.35 + .65 * big) * (26 * (u < .4) + 9) * (1 - .4 * dark))[..., None]
shade = np.where(shell < 0, 1, (1.10 - .72 * np.exp(-np.maximum(shell, 0) / 6)) * (.80 + .30 * noise(210, 70)))
paint = lambda m, c: col * (1 - m[..., None]) + np.array(c, F) * (lit * occ * (.80 + .22 * rough) + .10 * spec)[..., None] * m[..., None]
col = paint(ss(0, 1, -tags), (104, 74, 26)); col = paint(ss(0, 1, -keys) * (1 - .75 * chip2), (150, 168, 138)); col = paint(ss(0, 1, -rk), (74, 78, 76))
keytext = mask(lambda d: [d.text((x * Z, 1011.5 * Z), t, font=font(13), fill=255, anchor='mm') for x, t in KEYS]); col *= (1 - .86 * keytext * (.75 + .25 * rough))[..., None]
rmark = mask(lambda d: [d.text((x * Z, 1011 * Z), t, font=font(11), fill=255, anchor='mm') for x, t in ((1458, 'G'), (1476, 'A'))]); col += 90 * rmark[..., None]
col *= shade[..., None]; col *= (1 - .85 * ss(0, 1.5, -np.minimum(slots, hole)))[..., None]
# ---- the glowing orange button
glow = np.exp(-np.maximum(btn, 0) / 15) * (shell > -30); col += glow[..., None] * np.array([92, 34, 12]) * (np.where(btn > 0, .75, 0))[..., None]
rim = ss(0, 1, -btn); core = ss(0, 1.5, -rr(1681, 998, 1707, 1024, 2)); lamp = np.stack([(222 - 20 * (Y - 991) / 40) * (1 - core) + 150 * core, 98 * (1 - core) + 80 * core, 56 * (1 - core) + 28 * core], -1) * (.9 + .2 * noise(8, 8))[..., None]; bev = np.clip(.5 + (1031 - Y) / 60, .7, 1.12)[..., None]
col = col * (1 - rim[..., None]) + lamp * bev * rim[..., None]
im = Image.fromarray(col.clip(0, 255).astype('u1')).resize((W, H), Image.LANCZOS); im.save(sys.argv[1], quality=94, subsampling=0)
