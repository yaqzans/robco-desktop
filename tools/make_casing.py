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
# ---- strip below: side cheeks, a sunken plate, and the POWER corner behind a fold
base, plate = np.maximum(rr(196, 900, 1770, H + 40, 16), (214 + (Y - 984) * .55 - X) * .88), rr(300, 989, 1752, 1034, 5); under = shell >= 0
strip = under & (base < 0); hgt += strip * (14 * ss(0, 16, -base)); cheek = ss(196, 262, X) * (1 - ss(1764, 1772, X) * .5); hgt *= np.where(strip, cheek, 1)
hgt -= strip * 5 * ss(0, 2.5, -plate); fold = strip & (plate < 0); hgt += fold * 5 * (1 - ss(1500, 1506, X)); hgt -= fold * 3 * ss(1556, 1580, X)
def add(d, up, soft=1.5): global hgt; hgt = hgt + up * ss(0, soft, -d)
slots = np.minimum.reduce([rr(448 + 27 * i, 996, 456 + 27 * i, 1026, 4) for i in range(11)]); add(slots - 2.5, -2.5, 3); add(slots, -9, 1.2)
def screw(x, y, a):
    d = np.hypot(X - x, Y - y); global hgt; hgt = hgt - 3 * ss(0, 2, 13 - d) * (d < 13) + np.sqrt(np.maximum(0, 11.5 ** 2 - d * d)) * .62
    c, s = np.cos(a), np.sin(a); p, q = (X - x) * c + (Y - y) * s, -(X - x) * s + (Y - y) * c; hgt = hgt - 6 * np.maximum((np.abs(p) < 6.5) & (np.abs(q) < 1.6), (np.abs(q) < 6.5) & (np.abs(p) < 1.6))
screw(362, 1011, .5); screw(834, 1011, 1.1)
knobs = [(1180, 'VOLUME'), (1400, 'BRIGHT')]; dark = np.zeros((h, w), F); ring = np.zeros((h, w), F)
for x, _ in knobs:
    d = np.hypot(X - x, Y - 1011); t = np.arctan2(Y - 1011, X - x); ring = np.maximum(ring, ss(0, 1, 21.5 - d)); dark = np.maximum(dark, ss(0, 1, 18 - d))
    hgt += 3 * ss(0, 2, 21.5 - d) + 9 * ss(0, 2.5, 17 + .5 * np.sign(np.sin(t * 22)) - d) - 2.5 * ss(0, 2, 12.5 - d)
words = mask(lambda d: [d.text((x * Z, 1012 * Z), s, font=font(n), fill=255, anchor='rm') for x, s, n in [(k - 32, t, 12) for k, t in knobs] + [(1660, 'POWER', 14)]]); hgt += 1.6 * blur(words, .4)
btn = rr(1674, 991, 1714, 1031, 4); add(btn - 4, -2, 2); 
# ---- light
hgt = blur(hgt - hgt.min(), .45); gy, gx = np.gradient(hgt * Z); n = 1 / np.sqrt(gx * gx + gy * gy + 1); nx, ny = -gx * n, -gy * n
lit = np.clip(nx * -.22 + ny * -.62 + n * .75, 0, 1); spec = np.clip(nx * -.12 + ny * -.40 + n * .91, 0, 1) ** 26
occ = np.clip(1 - (blur(hgt, 9) - hgt) / 26, .35, 1.08)
# ---- dull silver, darker on the inner slope
big = noise(260, 200) * .6 + noise(70, 60) * .4; fine = noise(1.1, 1.1); streak = noise(60, 1.2)
alb = np.where(shell < 0, 1 - .62 * ss(.38, .50, u), .74); alb = alb * (.86 + .26 * big) * (.95 + .07 * fine + .03 * streak)
alb = np.where(ring > 0, alb * (1 - .1 * ring), alb) * (1 - .70 * dark) * (1 - .45 * words)
# wear: rubbed edges, small pale chips and fine scratches, no dirt
edge = np.clip((hgt - blur(hgt, 3)) / 2.2, 0, 1); rough = noise(9, 7) * .5 + noise(3.2, 3) * .5; patch = noise(120, 90)
rub = edge * ss(.42, .70, rough) * ss(.35, .75, patch); alb += .42 * rub * (1 - dark)
lip = np.exp(-((u - .05) / .045) ** 2) * (shell < 0) + np.exp(-((u - .375) / .02) ** 2) * (shell < 0) * .8
chip = ss(.60, .63, rough * .72 + patch * .28 + .10 * lip - .07 + .0) * lip; alb += .5 * np.clip(chip, 0, 1)
def scratches(d):
    for _ in range(120): x, y = R.random() * w, R.random() * h; l = R.integers(10, 130); a = R.normal(0, .5) + (1.57 if x < 80 * Z or x > w - 80 * Z else 0); d.line((x, y, x + np.cos(a) * l, y + np.sin(a) * l), fill=int(R.integers(40, 170)))
alb += .20 * mask(scratches) * (u < .5) + .10 * blur(mask(scratches), .6) * (u < .5)
col = np.stack([alb * lit * occ * c for c in (100, 105, 101)], -1) + (spec * (.35 + .65 * big) * (26 * (u < .4) + 9) * (1 - .4 * dark))[..., None]
back = np.stack([(9 + 9 * noise(300, 60)) * c for c in (.9, 1.05, .98)], -1); body = np.clip(np.maximum(ss(0, 1, -shell), ss(0, 1, -base)), 0, 1)[..., None]; shade = (1.18 - .75 * np.exp(-np.maximum(shell, 0) / 7) * (shell >= 0)) * (.35 + .65 * ss(205, 290, X))
col = back * (1 - body) + col * body * np.where(shell < 0, 1, shade)[..., None]; col *= (1 - .85 * ss(0, 1.5, -slots))[..., None]
# ---- the glowing orange button
glow = np.exp(-np.maximum(btn, 0) / 15) * (shell > -30); col += glow[..., None] * np.array([92, 34, 12]) * (np.where(btn > 0, .75, 0))[..., None]
rim = ss(0, 1, -btn); core = ss(0, 1.5, -rr(1681, 998, 1707, 1024, 2)); lamp = np.stack([(222 - 20 * (Y - 991) / 40) * (1 - core) + 150 * core, 98 * (1 - core) + 80 * core, 56 * (1 - core) + 28 * core], -1) * (.9 + .2 * noise(8, 8))[..., None]; bev = np.clip(.5 + (1031 - Y) / 60, .7, 1.12)[..., None]
col = col * (1 - rim[..., None]) + lamp * bev * rim[..., None]
im = Image.fromarray(col.clip(0, 255).astype('u1')).resize((W, H), Image.LANCZOS); im.save(sys.argv[1], quality=94, subsampling=0)
