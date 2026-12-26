"""Draws the startup and login pictures with the terminal's own code: python3 tools/make_boot.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import cairo, robco
W, H = 1920, 1080; OUT = os.path.join(ROOT, 'boot'); P = os.path.join(OUT, 'plymouth')
r = robco.Robco(False); r.vol, r.lit = 60, 70; r.blink = False; Row = robco.Row
def page(rows):
    r.page, r.args, r.rows, r.shown = r.boot, (), rows, 10**9; s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); r.paint(cairo.Context(s), W, H); return s
def crop(s, x, y, w, h, name):
    o = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); c = cairo.Context(o); c.set_source_surface(s, -x, -y); c.paint(); o.write_to_png(os.path.join(P, name + '.png'))
def box(a, b):
    "smallest box holding every pixel that changed"
    A, B, n = bytes(a.get_data()), bytes(b.get_data()), a.get_stride(); ys = [y for y in range(H) if A[y*n:y*n+n] != B[y*n:y*n+n]]
    xs = [x for y in ys for x in range(W) if A[y*n+x*4:y*n+x*4+4] != B[y*n+x*4:y*n+x*4+4]]; return min(xs), ys[0], max(xs) - min(xs) + 1, ys[-1] - ys[0] + 1
pos = []
def lines(name, rows, empty):
    prev = empty; n = 0
    for i in range(len(rows)):
        if not rows[i].text: continue
        s = page(rows[:i+1]); b = box(prev, s); crop(s, *b, f'{name}{n}'); pos.append(f'{name}.x[{n}] = {b[0]}; {name}.y[{n}] = {b[1]};'); n += 1; prev = s
    pos.append(f'{name}.n = {n};'); return prev
empty = page([]); crop(empty, 0, 0, W, H, 'screen')
boot = r.boot(); last = lines('boot', boot, empty)
full = page(boot + [Row(row=21), Row('LOADING  [' + '#' * 40 + ']')]); none = page(boot + [Row(row=21), Row('LOADING  [' + '.' * 40 + ']')])
b = box(last, none); f = box(none, full); crop(none, *b, 'bar'); y = b[1]; crop(full, f[0], y, f[2], b[3], 'fill'); pos.append(f'bar.x = {b[0]}; bar.y = {y}; fill.x = {f[0]};')
head = [Row('ROBCO INDUSTRIES UNIFIED OPERATING SYSTEM', center=True), Row('COPYRIGHT 2075-2077 ROBCO INDUSTRIES', center=True), Row(), Row()]
for n, L in dict(halt=['>SET HALT', '', 'Closing programs', 'Saving holotapes', 'Releasing power cell', '', 'It will be safe to close the lid when the screen goes dark.'], again=['>SET HALT RESTART', '', 'Closing programs', 'Saving holotapes', 'Restarting terminal'], update=['>RUN UPDATE', '', 'Installing updates.', 'DO NOT TURN OFF THIS TERMINAL.']).items(): lines(n, head + [Row(t) for t in L], empty)
open(os.path.join(P, 'robco.script'), 'w').write(open(os.path.join(ROOT, 'tools', 'robco.script.in')).read().replace('@POSITIONS@', '\n'.join(pos)))
page(head[:2] + [Row('-Authorized Personnel Only-', center=True)]).write_to_png(os.path.join(OUT, 'login.png'))
