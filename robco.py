#!/usr/bin/python3
"""Fallout-style terminal desktop. Mouse: click entries. Keys: arrows, Enter, Backspace."""
import json, math, os, random, re, shutil, subprocess, sys, time, traceback
import gi
gi.require_version('Gtk', '3.0'); gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, PangoCairo
import cairo, extras
HOME = os.path.expanduser('~'); HERE = os.path.dirname(os.path.abspath(__file__)); CONF = os.path.join(HERE, 'sound.json')
G = (0.18, 1.0, 0.46); FONT = 'FSEX302, VT323, monospace'; PX = 32; CURVE = .035; M = 40; LIVE = False
WORDS = "SETTLER CARAVAN RANGERS OUTPOST DESERTS SHELTER REACTOR CIRCUIT NETWORK STATION TRADERS RAIDERS PLASMAS MACHINE VICTORY MISSION TERRAIN COUNTER CENTRAL WARNING".split()
CFG = dict(volume=60, clicks=True, hover=True, typing=True, results=True, hum=False, amber=False, flicker=True, band=True, saver=True, anim=True, city='')
try:
    with open(CONF) as f: _c = json.load(f)
    if isinstance(_c, dict):
        CFG.update({k: v for k, v in _c.items() if k in CFG and type(v) is type(CFG[k])}); CFG['volume'] = max(0, min(100, CFG['volume']))
        if isinstance(_c.get('geo'), list) and len(_c['geo']) == 2: CFG['geo'] = _c['geo']
except (OSError, ValueError): pass
def guard(fn):
    "timer wrapper: log an error and keep the timer alive (it retries on the next tick)"
    def run(*a):
        try: return fn(*a)
        except Exception: traceback.print_exc(); return True
    return run
KIND = dict(select='clicks', hover='hover', type='typing', bad='results', good='results', boot='clicks', hum='hum'); last = {}

def spawn(*cmd, cwd=HOME):
    try: subprocess.Popen(cmd, cwd=cwd, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e: print(e, file=sys.stderr)
def out(*cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.TimeoutExpired): return ''
def sound(n, gap=0):
    if not LIVE or not CFG[KIND[n]] or not CFG['volume'] or time.time() - last.get(n, 0) < gap: return
    last[n] = time.time(); spawn('paplay', f'--volume={int(65536 * CFG["volume"] / 100)}', os.path.join(HERE, 'sounds', n + '.wav'))
_upd = [0, False]
def updating():
    if time.time() - _upd[0] > 4:
        _upd[:] = [time.time(), subprocess.run(['pgrep', '-f', r'(^|/)(dpkg|apt-get|aptd|mintupgrade)( |$)'], stdout=subprocess.DEVNULL).returncode == 0 or bool(re.search('Installing updates|Upgrading', out('systemd-inhibit', '--list', '--no-pager')))]
    return _upd[1]
def count(p):
    try: return sum(not x.startswith('.') for x in os.listdir(p))
    except OSError: return 0
def launch(a):
    try: a.launch([], None)
    except GLib.Error as e: print(e, file=sys.stderr)
def bar(f, n=30):
    k = round(max(0, min(1, f)) * n); return '[' + '#' * k + '.' * (n - k) + f'] {f*100:3.0f}%'
_apps = [0, []]
def apps():
    if time.time() - _apps[0] > 30: _apps[:] = [time.time(), load_apps()]
    return _apps[1]
def load_apps():
    a = {x.get_name(): x for x in Gio.AppInfo.get_all() if x.should_show()}; return [(n, a[n]) for n in sorted(a, key=str.lower)]

def save_cfg():
    try:
        with open(CONF + '.tmp', 'w') as f: json.dump(CFG, f)
        os.replace(CONF + '.tmp', CONF)
    except OSError as e: print(e, file=sys.stderr)

class Row:
    def __init__(self, text='', act=None, center=False, col=0, row=None): self.text, self.act, self.center, self.col, self.row = text, act, center, col, row

extras.bind(globals())

class Robco(extras.Extras, Gtk.Window):
    def __init__(self, live=True):
        super().__init__(title='RobCo Terminal'); self.hits = []; self.sel = 0; self.blink = True; self.case = None; self.cpu0 = None; self.cur = (0, 0, 1, 1); self.job = 0; self.page = None; self.box = None; self.cw, self.ch = 16, 32; self.extras_init(live); self.recolor_quiet()
        self.area = Gtk.DrawingArea(); self.add(self.area); self.area.connect('draw', lambda w, cr: self.paint(cr, w.get_allocated_width(), w.get_allocated_height()))
        if live:
            self.set_type_hint(Gdk.WindowTypeHint.DESKTOP); self.set_decorated(False); self.set_skip_taskbar_hint(True); self.set_skip_pager_hint(True); self.set_keep_below(True); self.stick()
            self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
            self.area.connect('motion-notify-event', self.on_move); self.area.connect('button-press-event', self.on_click); self.connect('key-press-event', self.on_key); self.connect('destroy', Gtk.main_quit)
            self.fit(); self.get_screen().connect('monitors-changed', lambda *_: self.fit()); self.get_screen().connect('size-changed', lambda *_: self.fit())
            GLib.timeout_add(500, guard(self.tick)); GLib.timeout_add(2000, guard(self.refresh)); GLib.timeout_add(9500, guard(lambda: (sound('hum'), True)[1]))
        self.go(self.boot if live else self.main)
    def set_color(self, c):
        global G
        G = c; self.case = None
    def recolor_quiet(self): self.set_color((1.0, .72, .26) if CFG['amber'] else (.18, 1.0, .46))
    def fit(self):
        d = Gdk.Display.get_default(); r = (d.get_primary_monitor() or d.get_monitor(0)).get_workarea(); box = (r.x, r.y, r.width, r.height)
        if box != self.box: self.box = box; self.move(r.x, r.y); self.resize(r.width, r.height)
    # ---- pages
    def go(self, page, *a):
        self.page, self.args, self.sel = page, a, 0; self.rows = self.build_rows(); self.total = sum(len(r.text) + 1 for r in self.rows); self.shown = 0; self.job += 1; self.on_page()
        sound('type', .3); GLib.timeout_add(30, self.typing, self.job); self.area.queue_draw()
    def build_rows(self):
        try: return self.page(*self.args)
        except Exception:
            traceback.print_exc(); return self.head('Error') + [Row('This page could not be loaded.')] + self.back()
    def redo(self): self.rows = self.build_rows(); self.shown = self.total = sum(len(r.text) + 1 for r in self.rows); self.area.queue_draw()
    def typing(self, job):
        if job != self.job: return False
        self.shown += 9 if self.page == self.boot else 42; self.area.queue_draw()
        if self.shown < self.total:
            if self.page == self.boot: sound('type', .62)
            return True
        if self.page == self.boot: GLib.timeout_add(900, lambda: self.job == job and self.go(self.main) or False)
        return False
    def head(self, sub): return [Row('ROBCO INDUSTRIES UNIFIED OPERATING SYSTEM', center=True), Row('COPYRIGHT 2075-2077 ROBCO INDUSTRIES', center=True), Row(f'-{sub}-', center=True), Row()]
    def back(self): return [Row(), Row('> Back', lambda: self.go(self.main))]
    def boot(self):
        return [Row(t) for t in ('WELCOME TO ROBCO INDUSTRIES (TM) TERMLINK', '', '>SET TERMINAL/INQUIRE', '', 'RIT-V300', '', '>SET FILE/PROTECTION=OWNER:RWED ACCOUNTS.F', '>SET HALT RESTART/MAINT', '',
            'Initializing Robco Industries(TM) MF Boot Agent v2.3.0', 'RETROS BIOS', 'RBIOS-4.02.08.00 52EE5.E7.E8', 'Copyright 2201-2203 Robco Ind.', 'Uppermem: 64 KB', 'Root (5A8)', 'Maintenance Mode', '', '>RUN DEBUG/ACCOUNTS.F')]
    def main(self):
        claude, proj = extras.CLAUDE, extras.PROJ if os.path.isdir(extras.PROJ) else HOME; user = os.environ.get('USER', 'user').capitalize()
        return self.head('Server 1') + [Row(f'Welcome, {user}. Type to search.'), Row('_' * 60)] + [Row('> ' + t, f) for t, f in (
            ('Claude Code', lambda: spawn('gnome-terminal', '--maximize', '--working-directory=' + proj, '--', claude)), ('Claude Desktop', lambda: spawn('claude-desktop') if shutil.which('claude-desktop') else spawn('xdg-open', 'https://claude.ai')),
            ('Web Browser', lambda: self.browser()), ('Projects', lambda: self.go(self.projects)), ('File System', lambda: self.go(self.files)), ('Programs', lambda: self.go(self.programs, 0)),
            ('Holotapes', lambda: self.go(self.tapes)), ('Radio', lambda: self.go(self.radio)), ('Command Line', lambda: spawn('gnome-terminal')), ('System Status', lambda: self.go(self.status)), ('Sound Settings', lambda: self.go(self.sounds)), ('Display', lambda: self.go(self.display)),
            ('System Settings', lambda: spawn('cinnamon-settings')), ('Hack Terminal', self.newgame), ('Power', lambda: self.go(self.power)))]
    def browser(self):
        a = Gio.AppInfo.get_default_for_type('x-scheme-handler/https', False)
        if a: launch(a)
    def files(self):
        L = self.head('File System')
        for d in ('', 'Projects', 'Documents', 'Downloads', 'Pictures', 'Music', 'Videos'):
            p = os.path.join(HOME, d)
            if os.path.isdir(p): L.append(Row(f'> {d or "Home":<14}{count(p):>4} items', lambda p=p: spawn('xdg-open', p)))
        return L + self.back()
    def programs(self, pg):
        A = apps(); per = 28; pages = max(1, -(-len(A) // per)); pg = max(0, min(pg, pages - 1)); L = self.head(f'Programs, page {pg+1} of {pages}')
        for i, (n, a) in enumerate(A[pg*per:(pg+1)*per]): L.append(Row('> ' + n[:40], lambda a=a: launch(a), col=48 * (i // 14), row=4 + i % 14))
        L.append(Row(row=18))
        if pg + 1 < pages: L.append(Row('> Next Page', lambda: self.go(self.programs, pg + 1)))
        if pg: L.append(Row('> Previous Page', lambda: self.go(self.programs, pg - 1)))
        return L + self.back()[1:]
    def status(self):
        m = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo')}; c = list(map(int, open('/proc/stat').readline().split()[1:9])); idle, tot = c[3] + c[4], sum(c)
        p = self.cpu0 or (0, 0); self.cpu0 = (idle, tot); d = shutil.disk_usage('/'); up = int(float(open('/proc/uptime').read().split()[0]))
        L = self.head('System Status') + [Row('Processor   ' + bar(1 - (idle - p[0]) / max(1, tot - p[1]))), Row('Memory      ' + bar(1 - m['MemAvailable'] / m['MemTotal'])), Row('Storage     ' + bar(d.used / d.total))]
        try: L.append(Row('Power Cell  ' + bar(int(open(next(f'/sys/class/power_supply/{b}/capacity' for b in os.listdir('/sys/class/power_supply') if b.startswith('BAT'))).read()) / 100)))
        except (StopIteration, OSError, ValueError): pass
        return L + [Row(), Row(f'Uptime      {up//3600}h {up%3600//60}m'), Row(f'Free Space  {d.free//10**9} GB'), Row('Maintenance ' + ('Updates installing. Do not power off.' if updating() else 'None'))] + self.back()
    def sounds(self):
        x = re.search(r'(\d+)%', out('pactl', 'get-sink-volume', '@DEFAULT_SINK@')); vol = int(x[1]) if x else 0; muted = 'yes' in out('pactl', 'get-sink-mute', '@DEFAULT_SINK@')
        def master(v): out('pactl', 'set-sink-volume', '@DEFAULT_SINK@', f'{max(0, min(100, v))}%'); self.redo()
        def mute(): out('pactl', 'set-sink-mute', '@DEFAULT_SINK@', 'toggle'); self.redo()
        def put(k, v): CFG[k] = v; save_cfg(); self.redo(); sound(next(n for n in ('select', 'hover', 'type', 'good', 'hum') if k == 'volume' or KIND[n] == k))
        t = lambda k, n: Row(f'> {n:<24}[{"ON" if CFG[k] else "OFF"}]', lambda: put(k, not CFG[k]))
        v = CFG['volume']
        return self.head('Sound Settings') + [Row('Laptop Volume    ' + bar(vol / 100, 20) + (' MUTED' if muted else '')), Row('> Louder', lambda: master(vol + 10)), Row('> Quieter', lambda: master(vol - 10)), Row('> Unmute' if muted else '> Mute', mute), Row(),
            Row('Terminal Volume  ' + bar(v / 100, 20)), Row('> Louder', lambda: put('volume', min(100, v + 10))), Row('> Quieter', lambda: put('volume', max(0, v - 10))), Row(),
            t('clicks', 'Key Clicks'), t('hover', 'Hover Ticks'), t('typing', 'Text Printing'), t('results', 'Hacking Results'), t('hum', 'Monitor Hum'), Row('> Speakers and Microphone', lambda: spawn('cinnamon-settings', 'sound'))] + self.back()
    def power(self):
        L = self.head('Power Control') + [Row('> Lock Terminal', lambda: self.collapse(lambda: spawn('cinnamon-screensaver-command', '--lock')))]
        if updating(): L += [Row(), Row('Updates are installing. Restart and shutdown disabled.')]
        else: L += [Row('> ' + n, lambda f=f: self.collapse(lambda: spawn('cinnamon-session-quit', f))) for n, f in (('Log Out', '--logout'), ('Restart', '--reboot'), ('Shut Down', '--power-off'))]
        return L + self.back()
    # ---- hacking
    def newgame(self):
        w = random.sample(WORDS, 10); s = [random.choice('!@#$%^&*-_=+?/|;:.,\'"()[]{}<>') for _ in range(408)]; pos = {}
        for i, x in enumerate(w): a = i * 40 + random.randint(0, 32); s[a:a+7] = x; pos[a] = x
        self.g = dict(mem=s, pos=pos, answer=random.choice(w), tries=4, log=[], state='play', used=set(), base=random.randint(0xF000, 0xFC00)); self.go(self.hack)
    def groups(self):
        g, res = self.g, []
        for r in range(34):
            line = ''.join(g['mem'][r*12:r*12+12])
            for i, c in enumerate(line):
                if c in '([{<':
                    j = line.find(')]}>'['([{<'.index(c)], i)
                    if j > 0 and not re.search('[A-Z]', line[i:j+1]) and r * 12 + i not in g['used']: res.append((r * 12 + i, r * 12 + j + 1))
        return res
    def guess(self, w):
        g = self.g
        if g['state'] != 'play': return
        if w == g['answer']: g['log'] += ['>' + w, '>Exact match!', '>Please wait', '>while system', '>is accessed.']; g['state'] = 'won'; sound('good')
        else:
            g['tries'] -= 1; g['log'] += ['>' + w, '>Entry denied', f'>{sum(a == b for a, b in zip(w, g["answer"]))}/7 correct.']; sound('bad')
            if not g['tries']: g['state'] = 'lost'
        self.sel = 0; self.redo()
    def trick(self, a, b):
        g = self.g; g['used'].add(a); g['log'].append('>' + ''.join(g['mem'][a:b])); duds = [p for p, w in g['pos'].items() if w != g['answer']]
        if duds and random.random() < .8: p = random.choice(duds); del g['pos'][p]; g['mem'][p:p+7] = '.' * 7; g['log'].append('>Dud removed.')
        else: g['tries'] = 4; g['log'] += ['>Allowance', '>replenished.']
        sound('good'); self.redo()
    def hack(self):
        g = self.g; mem = ''.join(g['mem'])
        if g['state'] == 'lost': return [Row(row=9), Row('TERMINAL LOCKED', center=True), Row(), Row('PLEASE CONTACT AN ADMINISTRATOR', center=True), Row(), Row('> Try Another Terminal', self.newgame)] + self.back()[1:]
        L = [Row('ROBCO INDUSTRIES (TM) TERMLINK PROTOCOL'), Row('ENTER PASSWORD NOW' if g['tries'] > 1 else '!!! WARNING: LOCKOUT IMMINENT !!!'), Row(), Row(f'{g["tries"]} ATTEMPT(S) LEFT: ' + '\u2588 ' * g['tries']), Row()]
        L += [Row(f'0x{g["base"]+r*12:04X} {mem[r*12:r*12+12]}  0x{g["base"]+(r+17)*12:04X} {mem[(r+17)*12:(r+18)*12]}') for r in range(17)]
        L += [Row(l, col=48, row=5 + i) for i, l in enumerate(g['log'][-15:])]
        return L + [Row(row=22), Row('> New Game', self.newgame), Row('> Back', lambda: self.go(self.main), col=20, row=23)]
    # ---- timers
    def refresh(self):
        if self.live: self.fit()   # the taskbar may appear or change size after login
        self.extras_refresh()
        if self.page == self.status and self.shown >= self.total: self.redo()
        return True
    def tick(self): self.blink = not self.blink; self.dirty(*self.cur); return True
    # ---- drawing
    def layout(self, cr, s):
        l = PangoCairo.create_layout(cr); f = Pango.FontDescription(FONT); f.set_absolute_size(PX * Pango.SCALE); l.set_font_description(f)
        a = Pango.AttrList(); a.insert(Pango.attr_font_features_new('liga=0, calt=0')); l.set_attributes(a); l.set_text(s, -1); return l
    def text(self, cr, x, y, s, inv=False, width=None):
        l = self.layout(cr, s)
        if inv:
            cr.set_source_rgba(*G, .9); cr.rectangle(x - 4, y, (width or len(s) * self.cw) + 8, self.ch); cr.fill(); cr.set_source_rgb(.06 * (G[0] > .5), .07, .02); cr.move_to(x, y); PangoCairo.show_layout(cr, l); return
        cr.set_source_rgba(*G, .12)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)): cr.move_to(x + dx, y + dy); PangoCairo.show_layout(cr, l)
        cr.set_source_rgba(*G, .92); cr.move_to(x, y); PangoCairo.show_layout(cr, l)
    def glass(self, c, w, h, m=0):
        L, T, R, B = 66 + m, 44 + m, w - 66 - m, h - 56 - m; k = 46; b = 16
        c.new_path(); c.move_to(L + k, T + b/2); c.curve_to(w*.35, T - b/2, w*.65, T - b/2, R - k, T + b/2); c.curve_to(R - 10, T + b/2, R - b/2, T + 10, R - b/2, T + k)
        c.curve_to(R + b/2, h*.35, R + b/2, h*.65, R - b/2, B - k); c.curve_to(R - b/2, B - 10, R - 10, B - b/2, R - k, B - b/2); c.curve_to(w*.65, B + b/2, w*.35, B + b/2, L + k, B - b/2)
        c.curve_to(L + 10, B - b/2, L + b/2, B - 10, L + b/2, B - k); c.curve_to(L - b/2, h*.65, L - b/2, h*.35, L + b/2, T + k); c.curve_to(L + b/2, T + 10, L + 10, T + b/2, L + k, T + b/2); c.close_path()
    def wear(self, k, w, h, rnd):
        "light age: faint stains, thin scratches and rubbed corners"
        for _ in range(16):
            x, y = rnd.choice(((rnd.random() * w, rnd.choice((8, h - 14))), (rnd.choice((14, w - 14)), rnd.random() * h))); q = rnd.randint(40, 130)
            g = cairo.RadialGradient(x, y, 0, x, y, q); g.add_color_stop_rgba(0, .20, .11, .04, .20); g.add_color_stop_rgba(1, .2, .11, .04, 0); k.set_source(g); k.rectangle(x - q, y - q, 2 * q, 2 * q); k.fill()
        for _ in range(75):
            x, y, l, t = rnd.random() * w, rnd.random() * h, rnd.randint(6, 60), rnd.uniform(-.6, .6)
            for o, c in ((1, (0, 0, 0, .28)), (0, (.8, .77, .62, rnd.uniform(.06, .22)))): k.set_source_rgba(*c); k.set_line_width(1); k.move_to(x, y + o); k.line_to(x + l, y + l * t + o); k.stroke()
        for _ in range(60):
            c = rnd.choice(((3, 3), (w - 3, 3), (3, h - 3), (w - 3, h - 3))); x, y = c[0] + rnd.gauss(0, 34), c[1] + rnd.gauss(0, 12); k.set_source_rgba(.62, .59, .48, rnd.uniform(.1, .35)); k.arc(x, y, rnd.uniform(.7, 2.6), 0, 7); k.fill()
    # curved glass: rows, then columns, are squeezed towards the edges. unwarp() is the exact inverse, used for the mouse
    def unwarp(self, x, y, w, h):
        cx, cy = w / 2, h / 2; ys = cy + (y - cy) / (1 - CURVE * ((x - cx) / cx) ** 2); return cx + (x - cx) / (1 - CURVE * ((ys - cy) / cy) ** 2), ys
    def warp(self, cr, w, h, box):
        cx, cy = w / 2, h / 2; x1, y1, x2, y2 = box; t = cairo.Context(self.mid); t.set_operator(cairo.OPERATOR_SOURCE)
        for y in range(max(0, int(y1) - M) // 4 * 4, min(h, int(y2) + M), 4):
            k = 1 - CURVE * ((y + 2 - cy) / cy) ** 2; p = cairo.SurfacePattern(self.canvas); p.set_extend(cairo.EXTEND_PAD); p.set_filter(cairo.FILTER_BILINEAR); p.set_matrix(cairo.Matrix(1 / k, 0, 0, 1, cx - cx / k, 0)); t.set_source(p); t.rectangle(x1 - 2, y, x2 - x1 + 4, 4); t.fill()
        for x in range(max(0, int(x1)) // 4 * 4, min(w, int(x2) + 1), 4):
            k = 1 - CURVE * ((x + 2 - cx) / cx) ** 2; p = cairo.SurfacePattern(self.mid); p.set_extend(cairo.EXTEND_PAD); p.set_filter(cairo.FILTER_BILINEAR); p.set_matrix(cairo.Matrix(1, 0, 0, 1 / k, 0, cy - cy / k)); cr.set_source(p); cr.rectangle(x, y1, 4, y2 - y1); cr.fill()
    def dirty(self, x, y, w, h): self.area.queue_draw_area(int(x) - M, int(y) - M, int(w) + 2 * M, int(h) + 2 * M)
    def build(self, w, h):
        bg = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); c = cairo.Context(bg); g = cairo.RadialGradient(w/2, h/2, 0, w/2, h/2, w*.58); g.add_color_stop_rgb(0, .02 + G[0] * .12 * (G[0] > .5), .17 * (G[1] if G[1] > .9 else .55), .08 * (G[1] > .9) + .02); g.add_color_stop_rgb(1, .005 + .04 * (G[0] > .5), .05 * (G[1] if G[1] > .9 else .5), .015); c.set_source(g); c.paint()
        ov = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(ov); c.set_source_rgba(0, 0, 0, .24)
        for y in range(0, h, 4): c.rectangle(0, y, w, 2)
        c.fill(); g = cairo.RadialGradient(w/2, h/2, h*.5, w/2, h/2, w*.6); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .5); c.set_source(g); c.paint()
        c.save(); self.glass(c, w, h, 14); c.clip(); g = cairo.LinearGradient(0, 40, 0, h * .30); g.add_color_stop_rgba(0, .85, 1, .9, .085); g.add_color_stop_rgba(1, .85, 1, .9, 0)
        c.move_to(0, 0); c.line_to(w, 0); c.line_to(w, h * .10); c.curve_to(w * .7, h * .27, w * .3, h * .27, 0, h * .10); c.close_path(); c.set_source(g); c.fill(); c.restore()
        for i in range(26): self.glass(c, w, h, i); c.set_source_rgba(0, 0, 0, .34 * (1 - i / 26) ** 1.5); c.set_line_width(2.2); c.stroke()
        self.glass(c, w, h, 5); c.set_source_rgba(.75, 1, .85, .07); c.set_line_width(2); c.stroke()
        case = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); k = cairo.Context(case); g = cairo.LinearGradient(0, 0, 0, h)
        for o, v in ((0, .30), (.05, .24), (.9, .19), (1, .11)): g.add_color_stop_rgb(o, v, v * .98, v * .86)
        k.set_source(g); k.paint(); rnd = random.Random(4)
        for _ in range(5000): k.set_source_rgba(*(rnd.choice(((0,)*3, (1, 1, .9)))), .05); k.rectangle(rnd.random() * w, rnd.random() * h, rnd.choice((1, 1, 2, 9)), 1); k.fill()
        for i in range(14): self.glass(k, w, h, -14 + i); v = .05 + .012 * i if i < 7 else .02; k.set_source_rgb(v, v, v * .9); k.set_line_width(2); k.stroke()
        for x in (24, w - 24):
            for y in (22, h - 24):
                k.arc(x, y, 8, 0, 7); k.set_source_rgb(.12, .12, .1); k.fill(); k.arc(x - 1, y - 1, 6, 0, 7); k.set_source_rgb(.33, .32, .28); k.fill(); k.set_source_rgb(.1, .1, .09); k.set_line_width(2); k.move_to(x - 4, y - 3); k.line_to(x + 3, y + 2); k.stroke()
        k.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); k.set_font_size(15); k.set_source_rgb(.48, .46, .38); k.move_to(w/2 - 62, h - 17); k.show_text('R O B C O   I N D'); k.new_path(); k.arc(w - 110, h - 23, 5, 0, 7); k.set_source_rgb(*G); k.fill()
        self.wear(k, w, h, rnd)
        k.set_operator(cairo.OPERATOR_CLEAR); self.glass(k, w, h); k.fill(); c.set_source_surface(case, 0, 0); c.paint(); self.case = (w, h, bg, ov)
    def paint_all(self, out_cr, w, h):
        if not self.case or self.case[:2] != (w, h): self.build(w, h); self.canvas = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); self.mid = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        x1, y1, x2, y2 = out_cr.clip_extents(); box = max(0, math.floor(x1)), max(0, math.floor(y1)), min(w, math.ceil(x2)), min(h, math.ceil(y2)); cr = cairo.Context(self.canvas); cr.rectangle(box[0] - M, box[1] - M, box[2] - box[0] + 2 * M, box[3] - box[1] + 2 * M); cr.clip()
        a, b = self.layout(cr, 'M' * 10).get_pixel_size(); self.cw, self.ch = a / 10, b; cr.set_source_surface(self.case[2], 0, 0); cr.paint()
        x0, y0 = 140, 84; cols = int((w - 2 * x0) / self.cw); left = self.shown; r = -1; self.hits = []; draw = []; pr = (x0, y0)
        for R in self.rows:
            if left <= 0: break
            r = R.row if R.row is not None else r + 1; t = R.text[:left]; left -= len(R.text) + 1; x = x0 + (R.col + ((cols - len(R.text)) // 2 if R.center else 0)) * self.cw; y = y0 + r * self.ch; pr = (x + len(t) * self.cw, y)
            if R.act: wd = 46 if self.page == self.programs else 60 if self.page not in (self.hack, self.editor) else len(t); self.hits.append(([(x, y, t, wd * self.cw)], R.act, t))
            else: draw.append((x, y, t))
        if self.page == self.hack and self.shown >= self.total and self.g['state'] == 'play':
            def seg(a, b): return [(x0 + ((7 if q < 17 else 28) + max(a, q*12) % 12) * self.cw, y0 + (5 + q % 17) * self.ch, ''.join(self.g['mem'][max(a, q*12):min(b, q*12+12)]), None) for q in range(a // 12, (b - 1) // 12 + 1)]
            spots = [(p, seg(p, p + 7), lambda v=v: self.guess(v), '>' + v) for p, v in self.g['pos'].items()] + [(a, seg(a, b), lambda a=a, b=b: self.trick(a, b), '>' + ''.join(self.g['mem'][a:b])) for a, b in self.groups()]
            self.hits = [s[1:] for s in sorted(spots, key=lambda s: s[0])] + self.hits
        for d in draw: self.text(cr, *d)
        if self.shown >= self.total:
            if self.page == self.main: self.panel(cr, x0, y0)
            self.extra_draw(cr, x0, y0)
        self.sel = min(self.sel, max(0, len(self.hits) - 1))
        for i, (segs, _, _) in enumerate(self.hits):
            if self.page == self.hack and self.shown >= self.total and i < len(self.hits) - 2 and i != self.sel: continue
            for x, y, t, wd in segs: self.text(cr, x, y, t, i == self.sel, wd)
        done = self.shown >= self.total; yb = y0 + min(24, int((h - 56 - 40 - y0) / self.ch) - 1) * self.ch
        if done and self.page == self.hack and self.g['state'] == 'play': px, yb = x0 + 48 * self.cw, y0 + 21 * self.ch; lab = self.hits[self.sel][2] if self.sel < len(self.hits) - 2 else '>'
        else: px, lab = x0, '>' + (self.query if self.page == self.search else '')
        if self.entry: px, lab = x0, '>' + self.entry[0] + self.entry[1]; done = True
        if done and self.page != self.boot: self.text(cr, px, yb, lab); pr = (px + len(lab) * self.cw, yb)
        if self.page == self.editor and not self.entry: pr = (x0 + self.caret[1] * self.cw, y0 + self.caret[0] * self.ch)
        self.cur = (int(pr[0]) - 2, int(pr[1]), int(self.cw) + 6, int(self.ch))
        if self.blink: cr.set_source_rgba(*G, .92); cr.rectangle(pr[0] + 1, pr[1] + 3, self.cw, self.ch - 6); cr.fill()
        cr = out_cr; self.canvas.flush(); self.warp(cr, w, h, box); cr.set_source_surface(self.case[3], 0, 0); cr.paint(); self.effects(cr, w, h)
    # ---- input
    def at(self, e):
        if not self.case: return None
        ex, ey = self.unwarp(e.x, e.y, *self.case[:2]); return next((i for i, (s, _, _) in enumerate(self.hits) for x, y, t, w in s if x - 4 <= ex <= x + (w or len(t) * self.cw) + 4 and y <= ey < y + self.ch), None)
    def on_move(self, w, e):
        i = self.at(e)
        if i is not None and i != self.sel: sound('hover', .05); self.sel = i; self.area.queue_draw()
    def run(self, i):
        if self.fold: return
        if self.page == self.boot: self.go(self.main); return
        if self.shown < self.total: self.shown = self.total; self.area.queue_draw(); return
        if i is not None and i < len(self.hits): sound('select'); self.hits[i][1]()
    def on_click(self, w, e):
        if e.type != Gdk.EventType.BUTTON_PRESS: return
        if e.button == 1: self.run(self.at(e))
        elif e.button == 3: self.go(self.main)
    def on_key(self, w, e):
        k = Gdk.keyval_name(e.keyval) or ''; n = max(1, len(self.hits))
        if self.key_extra(e, k): return True
        if k in ('Down', 'Right'): self.sel = (self.sel + 1) % n; sound('hover', .05)
        elif k in ('Up', 'Left'): self.sel = (self.sel - 1) % n; sound('hover', .05)
        elif k in ('Return', 'KP_Enter'): self.run(self.sel)
        elif k in ('BackSpace', 'Escape'): self.go(self.main)
        else: return False
        self.area.queue_draw(); return True

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--shots':   # test: render every page, play a game
        r = Robco(False)
        def shot(n):
            r.shown = 10**9; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1040); r.paint(cairo.Context(s), 1920, 1040); t = time.time(); r.paint(cairo.Context(s), 1920, 1040); t = time.time() - t; s.write_to_png(f'{sys.argv[2]}/{n}.png'); print(f'{n}: {len(r.hits)} entries, {t*1000:.0f} ms')
        shot('main')
        for n, p, a in (('boot', r.boot, ()), ('files', r.files, ()), ('programs', r.programs, (0,)), ('status', r.status, ()), ('sounds', r.sounds, ()), ('power', r.power, ())): r.go(p, *a); shot(n)
        for _ in range(200):
            r.newgame(); assert sorted(r.g['pos'].values()) == sorted(set(r.g['pos'].values()))
            for a, b in r.groups()[:2]: r.trick(a, b)
        r.newgame(); [r.trick(a, b) for a, b in r.groups()[:1]]; r.guess(next(w for w in r.g['pos'].values() if w != r.g['answer'])); shot('hack'); r.guess(r.g['answer']); assert r.g['state'] == 'won'; r.redo(); shot('won')
        import tests; tests.run(r, shot)
        r.newgame(); [r.guess(w) for w in [w for w in r.g['pos'].values() if w != r.g['answer']][:4]]; assert r.g['state'] == 'lost'; shot('locked'); print('game ok')
    else:
        import fcntl
        lock = open(os.path.join(HERE, '.lock'), 'w')
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: sys.exit('already running')
        LIVE = True; sound('boot'); r = Robco(); r.show_all(); Gtk.main()
