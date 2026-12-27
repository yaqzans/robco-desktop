#!/usr/bin/python3
"""Fallout-style terminal desktop. Mouse: click entries. Keys: arrows, Enter, Backspace."""
import ctypes, json, math, os, random, re, shutil, subprocess, sys, time, traceback
import gi
gi.require_version('Gtk', '3.0'); gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Gio, Pango, PangoCairo
import cairo, extras, quests, notices
HOME = os.path.expanduser('~'); HERE = os.path.dirname(os.path.abspath(__file__)); CONF = os.path.join(HERE, 'sound.json')
G = (0.18, 1.0, 0.46); FONT = 'Fixedsys Excelsior, FSEX302, VT323, monospace'; CURVE = .035; LIVE = False
LEVELS = [('Very Easy', 10, 'VAULT WATER POWER STEEL RADIO GUARD NIGHT TOWER TRADE CRATE LASER METAL RIVER ROBOT SCRAP STONE TRUCK WAGON WASTE GHOUL'),
    ('Easy', 20, 'SETTLER CARAVAN RANGERS OUTPOST DESERTS SHELTER REACTOR CIRCUIT NETWORK STATION TRADERS RAIDERS PLASMAS MACHINE VICTORY MISSION TERRAIN COUNTER CENTRAL WARNING'),
    ('Average', 30, 'SCAVENGER RADIATION PRISONERS WASTELAND GENERATOR EXPLOSIVE TREATMENT CONDITION TERMINALS CHEMICALS DANGEROUS EQUIPMENT HYDRAULIC MECHANISM OPERATION PERIMETER SATELLITE'),
    ('Hard', 50, 'MAINTENANCE SURROUNDING INDEPENDENT TEMPERATURE ENGINEERING EXPERIMENTS CALIBRATION CONTAMINATE COMBINATION ELECTRICITY INFORMATION INSTRUMENTS PERFORMANCE DESTRUCTION EXPLORATION RESTRICTION TRANSMITTER')]   # name, XP, words of one length
CFG = dict(volume=60, clicks=True, hover=True, typing=True, results=True, hum=False, amber=False, flicker=True, band=True, saver=True, notices=True, glow=True, xp=0, active='', city='')
try:
    with open(CONF) as f: _c = json.load(f)
    if isinstance(_c, dict):
        CFG.update({k: v for k, v in _c.items() if k in CFG and type(v) is type(CFG[k])}); CFG['volume'] = max(0, min(100, CFG['volume'])); CFG['xp'] = max(0, CFG['xp'])
        if isinstance(_c.get('geo'), list) and len(_c['geo']) == 2: CFG['geo'] = _c['geo']
except (OSError, ValueError): pass
try: LIB = ctypes.CDLL(os.path.join(HERE, 'warp.so')); LIB.warp.restype = None; LIB.warp.argtypes = [ctypes.c_void_p] * 3 + [ctypes.c_int] * 7 + [ctypes.c_float] + [ctypes.c_void_p] * 3 + [ctypes.c_int] * 2 + [ctypes.c_uint32] * 2
except (OSError, AttributeError): LIB = None
def guard(fn):
    "timer wrapper: log an error and keep the timer alive (it retries on the next tick)"
    def run(*a):
        try: return fn(*a)
        except Exception: traceback.print_exc(); return True
    return run
KIND = dict(select='clicks', hover='hover', type='typing', bad='results', good='results', quest='results', thump='clicks', boot='clicks', hum='hum'); last = {}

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

for _m in (extras, quests, notices): _m.bind(globals())

class Robco(notices.Notices, quests.Quests, extras.Extras, Gtk.Window):
    def __init__(self, live=True):
        super().__init__(title='RobCo Terminal'); self.hits = []; self.sel = 0; self.level = 1; self.clip = None; self.garble = 0; self.blink = True; self.case = None; self.cpu0 = None; self.cur = (0, 0, 1, 1); self.job = 0; self.page = None; self.box = None; self.cw, self.ch = 16, 32; self.px = 32; self.x0, self.y0, self.M = 140, 84, 40; self.canvas = None; self.extras_init(live); self.recolor_quiet()
        self.area = Gtk.DrawingArea(); self.add(self.area); self.area.connect('draw', lambda w, cr: self.paint(cr, w.get_allocated_width(), w.get_allocated_height()))
        if live:
            self.set_type_hint(Gdk.WindowTypeHint.DESKTOP); self.set_decorated(False); self.set_skip_taskbar_hint(True); self.set_skip_pager_hint(True); self.set_keep_below(True); self.stick()
            self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK); self.area.connect('scroll-event', self.on_scroll); self.area.add_events(Gdk.EventMask.LEAVE_NOTIFY_MASK); self.area.connect('leave-notify-event', lambda *_: self.drag or self.point(None)); self.area.connect('button-release-event', self.on_release)
            self.area.connect('motion-notify-event', self.on_move); self.area.connect('button-press-event', self.on_click); self.connect('key-press-event', self.on_key); self.connect('destroy', Gtk.main_quit)
            self.fit(); self.get_screen().connect('monitors-changed', lambda *_: self.fit()); self.get_screen().connect('size-changed', lambda *_: self.fit())
            GLib.timeout_add(500, guard(self.tick)); GLib.timeout_add(2000, guard(self.refresh)); GLib.timeout_add(9500, guard(lambda: (sound('hum'), True)[1]))
        self.notices_init(live); self.go(self.boot if live else self.main)
    def set_color(self, c):
        global G
        G = c; self.case = None
    def color(self): return G
    def recolor_quiet(self): self.set_color((1.0, .72, .26) if CFG['amber'] else (.18, 1.0, .46))
    def fit(self):
        d = Gdk.Display.get_default(); r = (d.get_primary_monitor() or d.get_monitor(0)).get_workarea(); box = (r.x, r.y, r.width, r.height)
        if box != self.box: self.box = box; self.move(r.x, r.y); self.resize(r.width, r.height)
    # ---- pages
    def go(self, page, *a):
        self.afterglow()
        self.page, self.args, self.sel = page, a, 0; self.rows = self.build_rows(); self.total = sum(len(r.text) + 1 for r in self.rows); self.shown = 0; self.job += 1; self.on_page()
        sound('type', .3); GLib.timeout_add(30, self.typing, self.job); self.area.queue_draw()
    def build_rows(self):
        try: return self.page(*self.args)
        except Exception:
            traceback.print_exc(); return self.head('Error') + [Row('This page could not be loaded.')] + self.back()
    def redo(self): self.rows = self.build_rows(); self.shown = self.total = sum(len(r.text) + 1 for r in self.rows); self.area.queue_draw()
    def typing(self, job):
        if job != self.job: return False
        self.shown += 9 if self.page == self.boot else 90; self.area.queue_draw()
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
        user = os.environ.get('USER', 'user').capitalize()
        return self.head('Server 1') + [Row(f'Welcome, {user}. Type to search.'), Row('_' * 60)] + [Row('> ' + t, f) for t, f in (
            ('Claude Code', self.open_claude), ('Claude Desktop', self.open_claude_app),
            ('Web Browser', lambda: self.browser()), ('Projects', lambda: self.go(self.projects)), ('File System', lambda: self.go(self.files)), ('Programs', lambda: self.go(self.programs, 0)),
            ('Quest Log', lambda: self.go(self.questlog)), ('Holotapes', lambda: self.go(self.tapes)), ('Radio', lambda: self.go(self.radio)), ('Command Line', lambda: spawn('gnome-terminal')), ('System Status', lambda: self.go(self.status)), ('Sound Settings', lambda: self.go(self.sounds)), ('Display', lambda: self.go(self.display)),
            ('System Settings', lambda: spawn('cinnamon-settings')), ('Hack Terminal', lambda: self.go(self.levels)), ('Power', lambda: self.go(self.power_page)))]
    def open_claude(self): spawn('gnome-terminal', '--maximize', '--working-directory=' + (extras.PROJ if os.path.isdir(extras.PROJ) else HOME), '--', extras.CLAUDE)
    def open_claude_app(self): spawn('claude-desktop') if shutil.which('claude-desktop') else spawn('xdg-open', 'https://claude.ai')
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
        return L + [Row(), Row(f'Uptime      {up//3600}h {up%3600//60}m'), Row(f'Free Space  {d.free//10**9} GB'), Row('Maintenance ' + ('Updates installing. Do not power off.' if updating() else 'None')), Row(), Row('> Update Manager', lambda: spawn('mintupdate')), Row('> Task Manager', lambda: spawn('gnome-system-monitor'))] + self.back()
    def sounds(self):
        vol = round(self.vol); muted = 'yes' in out('pactl', 'get-sink-mute', '@DEFAULT_SINK@')
        def master(v): self.turn_to('volume', v); self.redo()
        def mute(): out('pactl', 'set-sink-mute', '@DEFAULT_SINK@', 'toggle'); self.redo()
        def put(k, v): CFG[k] = v; save_cfg(); self.redo(); sound(next(n for n in ('select', 'hover', 'type', 'good', 'hum') if k == 'volume' or KIND[n] == k))
        t = lambda k, n: Row(f'> {n:<24}[{"ON" if CFG[k] else "OFF"}]', lambda: put(k, not CFG[k]))
        v = CFG['volume']
        return self.head('Sound Settings') + [Row('Laptop Volume    ' + bar(vol / 100, 20) + (' MUTED' if muted else '')), Row('> Louder', lambda: master(vol + 10)), Row('> Quieter', lambda: master(vol - 10)), Row('> Unmute' if muted else '> Mute', mute), Row(),
            Row('Terminal Volume  ' + bar(v / 100, 20)), Row('> Louder', lambda: put('volume', min(100, v + 10))), Row('> Quieter', lambda: put('volume', max(0, v - 10))), Row(),
            t('clicks', 'Key Clicks'), t('hover', 'Hover Ticks'), t('typing', 'Text Printing'), t('results', 'Hacking Results'), t('hum', 'Monitor Hum'), Row('> Speakers and Microphone', lambda: spawn('cinnamon-settings', 'sound'))] + self.back()
    def power_page(self):
        L = self.head('Power Control') + [Row('> Lock Terminal', lambda: self.collapse(lambda: spawn('cinnamon-screensaver-command', '--lock')))]
        if updating(): L += [Row(), Row('Updates are installing. Restart and shutdown disabled.')]
        else: L += [Row('> ' + n, lambda f=f: self.collapse(lambda: spawn('cinnamon-session-quit', f))) for n, f in (('Log Out', '--logout'), ('Restart', '--reboot'), ('Shut Down', '--power-off'))]
        return L + self.back()
    # ---- hacking
    def levels(self): return self.head('Hack Terminal') + [Row('Choose the security level.'), Row()] + [Row(f'> {n:<14}{len(w.split()[0]):>2} letters   +{xp} XP', lambda i=i: self.newgame(i)) for i, (n, xp, w) in enumerate(LEVELS)] + self.back()
    def newgame(self, level=None):
        if level is not None: self.level = level
        W = LEVELS[self.level][2].split(); k = len(W[0]); w = random.sample(W, 10); s = [random.choice('!@#$%^&*-_=+?/|;:.,\'"()[]{}<>') for _ in range(408)]; pos = {}
        for i, x in enumerate(w): a = i * 40 + random.randint(0, 39 - k); s[a:a+k] = x; pos[a] = x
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
        if w == g['answer']: g['log'] += ['>' + w, '>Exact match!', '>Please wait', '>while system', '>is accessed.']; g['state'] = 'won'; xp = LEVELS[self.level][1]; g['log'].append(f'>+{xp} XP'); sound('good'); self.add_xp(xp) and self.tell(f'Level {CFG["xp"] // quests.STEP + 1} reached.')
        else:
            g['tries'] -= 1; g['log'] += ['>' + w, '>Entry denied', f'>{sum(a == b for a, b in zip(w, g["answer"]))}/{len(w)} correct.']; sound('bad')
            if not g['tries']: g['state'] = 'lost'
        self.sel = 0; self.redo()
    def trick(self, a, b):
        g = self.g; g['used'].add(a); g['log'].append('>' + ''.join(g['mem'][a:b])); duds = [p for p, w in g['pos'].items() if w != g['answer']]
        if duds and random.random() < .8: p = random.choice(duds); k = len(g['pos'].pop(p)); g['mem'][p:p+k] = '.' * k; g['log'].append('>Dud removed.')
        else: g['tries'] = 4; g['log'] += ['>Allowance', '>replenished.']
        sound('good'); self.redo()
    def hack(self):
        g = self.g; mem = ''.join(g['mem'])
        if g['state'] == 'lost': return [Row(row=9), Row('TERMINAL LOCKED', center=True), Row(), Row('PLEASE CONTACT AN ADMINISTRATOR', center=True), Row(), Row('> Try Another Terminal', self.newgame), Row('> Change Level', lambda: self.go(self.levels))] + self.back()[1:]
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
        l = PangoCairo.create_layout(cr); f = Pango.FontDescription(FONT); f.set_absolute_size(self.px * Pango.SCALE); l.set_font_description(f)
        a = Pango.AttrList(); a.insert(Pango.attr_font_features_new('liga=0, calt=0')); l.set_attributes(a); l.set_text(s, -1); return l
    def text(self, cr, x, y, s, inv=False, width=None):
        if self.clip and (y > self.clip[3] or y + (s.count('\n') + 1) * self.ch < self.clip[1] or x > self.clip[2]): return
        if self.garble: s = ''.join(random.choice('#%&@$?/\\=+*0123456789ABCDEF') if c > ' ' and random.random() < self.garble else c for c in s)
        l = self.layout(cr, s)
        if inv:
            cr.set_source_rgba(*G, .9); cr.rectangle(x - 4, y, (width or len(s) * self.cw) + 8, self.ch); cr.fill(); cr.set_source_rgb(.06 * (G[0] > .5), .07, .02); cr.move_to(x, y); PangoCairo.show_layout(cr, l); return
        cr.set_source_rgba(*G, .12)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)): cr.move_to(x + dx, y + dy); PangoCairo.show_layout(cr, l)
        cr.set_source_rgba(*G, .92); cr.move_to(x, y); PangoCairo.show_layout(cr, l)
    def glass(self, c, w, h, m=0):
        L, T, R, B = 88 * w / 1920 + m, 60 * h / 1040 + m, w - 88 * w / 1920 - m, h - 98 * h / 1040 - m; k = 78; b = 16
        c.new_path(); c.move_to(L + k, T + b/2); c.curve_to(w*.35, T - b/2, w*.65, T - b/2, R - k, T + b/2); c.curve_to(R - 10, T + b/2, R - b/2, T + 10, R - b/2, T + k)
        c.curve_to(R + b/2, h*.35, R + b/2, h*.65, R - b/2, B - k); c.curve_to(R - b/2, B - 10, R - 10, B - b/2, R - k, B - b/2); c.curve_to(w*.65, B + b/2, w*.35, B + b/2, L + k, B - b/2)
        c.curve_to(L + 10, B - b/2, L + b/2, B - 10, L + b/2, B - k); c.curve_to(L - b/2, h*.65, L - b/2, h*.35, L + b/2, T + k); c.curve_to(L + b/2, T + 10, L + 10, T + b/2, L + k, T + b/2); c.close_path()
    # curved glass: rows, then columns, are squeezed towards the edges. unwarp() is the exact inverse, used for the mouse
    def unwarp(self, x, y, w, h):
        cx, cy = w / 2, h / 2; ys = cy + (y - cy) / (1 - CURVE * ((x - cx) / cx) ** 2); return cx + (x - cx) / (1 - CURVE * ((ys - cy) / cy) ** 2), ys
    def warp(self, cr, w, h, box):
        "canvas -> curved glass. warp.so also lays the casing on top; without it cairo does the same work, slower"
        x1, y1, x2, y2 = box; D = self.distort(w, h); src, over = self.canvas, self.case[3]; self.mid.flush()
        if LIB:
            buf = lambda s: (ctypes.c_uint32 * (s.get_stride() // 4 * h)).from_buffer(s.get_data()); off, gain, noise, roll, ghost = D or (None, None, None, 0, 0)
            LIB.warp(buf(src), buf(over), buf(self.mid), src.get_stride() // 4, w, h, x1, y1, x2, y2, CURVE, off, gain, noise, roll, ghost, sum(int(255 * v) << k for v, k in zip(G, (16, 8, 0))), random.getrandbits(31))
            self.mid.mark_dirty(); cr.set_source_surface(self.mid, 0, 0); cr.rectangle(x1, y1, x2 - x1, y2 - y1); cr.fill(); return
        cx, cy = w / 2, h / 2; t = cairo.Context(self.mid); t.set_operator(cairo.OPERATOR_SOURCE)
        for y in range(max(0, int(y1) - self.M) // 4 * 4, min(h, int(y2) + self.M), 4):
            dx = -D[0][y] / 256 if D else 0; k = 1 - CURVE * ((y + 2 - cy) / cy) ** 2; p = cairo.SurfacePattern(src); p.set_extend(cairo.EXTEND_PAD); p.set_filter(cairo.FILTER_BILINEAR); p.set_matrix(cairo.Matrix(1 / k, 0, 0, 1, cx - cx / k - dx, 0)); t.set_source(p); t.rectangle(x1 - 2, y, x2 - x1 + 4, 4); t.fill()
        for x in range(max(0, int(x1)) // 4 * 4, min(w, int(x2) + 1), 4):
            k = 1 - CURVE * ((x + 2 - cx) / cx) ** 2; p = cairo.SurfacePattern(self.mid); p.set_extend(cairo.EXTEND_PAD); p.set_filter(cairo.FILTER_BILINEAR); p.set_matrix(cairo.Matrix(1, 0, 0, 1 / k, 0, cy - cy / k)); cr.set_source(p); cr.rectangle(x, y1, 4, y2 - y1); cr.fill()
        cr.set_source_surface(over, 0, 0); cr.paint()
    def dirty(self, x, y, w, h): self.area.queue_draw_area(int(x) - self.M, int(y) - self.M, int(w) + 2 * self.M, int(h) + 2 * self.M)
    def build(self, w, h):
        bg = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); c = cairo.Context(bg); g = cairo.RadialGradient(w/2, h/2, 0, w/2, h/2, w*.58); g.add_color_stop_rgb(0, .02 + G[0] * .12 * (G[0] > .5), .17 * (G[1] if G[1] > .9 else .55), .08 * (G[1] > .9) + .02); g.add_color_stop_rgb(1, .005 + .04 * (G[0] > .5), .05 * (G[1] if G[1] > .9 else .5), .015); c.set_source(g); c.paint()
        ov = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(ov); c.set_source_rgba(0, 0, 0, .24)
        for y in range(0, h, 4): c.rectangle(0, y, w, 2)
        c.fill(); g = cairo.RadialGradient(w/2, h/2, h*.5, w/2, h/2, w*.6); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .5); c.set_source(g); c.paint()
        for i in range(26): self.glass(c, w, h, i); c.set_source_rgba(0, 0, 0, .34 * (1 - i / 26) ** 1.5); c.set_line_width(2.2); c.stroke()
        self.glass(c, w, h, 5); c.set_source_rgba(.75, 1, .85, .07); c.set_line_width(2); c.stroke()
        case = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); k = cairo.Context(case); k.set_source_rgb(.62, .64, .66); k.paint()
        try: im = GdkPixbuf.Pixbuf.new_from_file(os.path.join(HERE, 'casing.jpg')); k.save(); k.scale(w / im.get_width(), h / im.get_height()); Gdk.cairo_set_source_pixbuf(k, im, 0, 0); k.paint(); k.restore()
        except GLib.Error as e: print(e, file=sys.stderr)
        for i in range(8): self.glass(k, w, h, -8 + i); v = .09 - .009 * i; k.set_source_rgb(v, v, v); k.set_line_width(2); k.stroke()
        for i in range(30): self.glass(k, w, h, -8 - i); k.set_source_rgba(*G, .085 * (1 - i / 30) ** 2); k.set_line_width(2.2); k.stroke()   # screen light on the frame
        k.set_operator(cairo.OPERATOR_CLEAR); self.glass(k, w, h); k.fill(); c.set_source_surface(case, 0, 0); c.paint(); self.case = (w, h, bg, ov)
    def paint_all(self, out_cr, w, h):
        if not self.case or self.case[:2] != (w, h): self.px = max(8, round(32 * min(w / 1920, h / 1040))); self.x0, self.y0, self.M = round(140 * w / 1920), round(84 * h / 1040), int(max(w, h) * .02) + 4; self.build(w, h); self.canvas = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); self.mid = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        x1, y1, x2, y2 = out_cr.clip_extents(); box = max(0, math.floor(x1)), max(0, math.floor(y1)), min(w, math.ceil(x2)), min(h, math.ceil(y2)); 
        if box[1] >= h * (1 - 70 / 1040): out_cr.set_source_surface(self.case[3], 0, 0); out_cr.paint(); self.controls(out_cr, w, h); return   # only the casing below the glass changed
        self.clip = (box[0] - self.M - 8, box[1] - self.M - 8, box[2] + self.M + 8, box[3] + self.M + 8); cr = cairo.Context(self.canvas); cr.rectangle(box[0] - self.M, box[1] - self.M, box[2] - box[0] + 2 * self.M, box[3] - box[1] + 2 * self.M); cr.clip()
        a, b = self.layout(cr, 'M' * 10).get_pixel_size(); self.cw, self.ch = a / 10, b; cr.set_source_surface(self.case[2], 0, 0); cr.paint()
        x0, y0 = self.x0, self.y0; cols = int((w - 2 * x0) / self.cw); left = self.shown; r = -1; self.hits = []; draw = []; pr = (x0, y0)
        for R in self.rows:
            if left <= 0: break
            r = R.row if R.row is not None else r + 1; t = R.text[:left]; left -= len(R.text) + 1; x = x0 + (R.col + ((cols - len(R.text)) // 2 if R.center else 0)) * self.cw; y = y0 + r * self.ch; pr = (x + len(t) * self.cw, y)
            if R.act: wd = 46 if self.page == self.programs else 30 if self.page == self.main else 60 if self.page not in (self.hack, self.editor) else len(t); self.hits.append(([(x, y, t, wd * self.cw)], R.act, t))
            else: draw.append((x, y, t))
        if self.page == self.hack and self.shown >= self.total and self.g['state'] == 'play':
            def seg(a, b): return [(x0 + ((7 if q < 17 else 28) + max(a, q*12) % 12) * self.cw, y0 + (5 + q % 17) * self.ch, ''.join(self.g['mem'][max(a, q*12):min(b, q*12+12)]), None) for q in range(a // 12, (b - 1) // 12 + 1)]
            spots = [(p, seg(p, p + len(v)), lambda v=v: self.guess(v), '>' + v) for p, v in self.g['pos'].items()] + [(a, seg(a, b), lambda a=a, b=b: self.trick(a, b), '>' + ''.join(self.g['mem'][a:b])) for a, b in self.groups()]
            self.hits = [s[1:] for s in sorted(spots, key=lambda s: s[0])] + self.hits
        for d in draw: self.text(cr, *d)
        if self.shown >= self.total:
            if self.page == self.main: self.panel(cr, x0, y0)
            self.extra_draw(cr, x0, y0)
        self.sel = min(self.sel, max(0, len(self.hits) - 1)); self.draw_trail(cr)
        for i, (segs, _, _) in enumerate(self.hits):
            if self.page == self.hack and self.shown >= self.total and i < len(self.hits) - 2 and i != self.sel: continue
            for x, y, t, wd in segs: self.text(cr, x, y, t, i == self.sel, wd)
        done = self.shown >= self.total; yb = y0 + min(24, int((h * (1 - 138 / 1040) - y0) / self.ch) - 1) * self.ch
        if done and self.page == self.hack and self.g['state'] == 'play': px, yb = x0 + 48 * self.cw, y0 + 21 * self.ch; lab = self.hits[self.sel][2] if self.sel < len(self.hits) - 2 else '>'
        else: px, lab = x0, '>' + (self.query if self.page == self.search else self.prompt())
        if self.entry: px, lab = x0, '>' + self.entry[0] + self.entry[1]; done = True
        if done and self.page != self.boot: self.text(cr, px, yb, lab); pr = (px + len(lab) * self.cw, yb)
        if self.page == self.editor and not self.entry: pr = (x0 + self.caret[1] * self.cw, y0 + self.caret[0] * self.ch)
        if done: self.draw_banner(cr, x0, y0, cols)
        self.draw_readout(cr, x0, yb)
        self.cur = (int(pr[0]) - 2, int(pr[1]), int(self.cw) + 6, int(self.ch))
        if self.blink: cr.set_source_rgba(*G, .92); cr.rectangle(pr[0] + 1, pr[1] + 3, self.cw, self.ch - 6); cr.fill()
        self.draw_ghost(cr); self.clip = None; cr = out_cr; self.canvas.flush(); self.warp(cr, w, h, box); self.controls(cr, w, h); self.effects(cr, w, h)
    # ---- input
    def at(self, e):
        if not self.case: return None
        ex, ey = self.unwarp(e.x, e.y, *self.case[:2]); return next((i for i, (s, _, _) in enumerate(self.hits) for x, y, t, w in s if x - 4 <= ex <= x + (w or len(t) * self.cw) + 4 and y <= ey < y + self.ch), None)
    def on_move(self, w, e):
        if self.drag_knob(e): return
        i = self.at(e)
        if i is not None and i != self.sel: sound('hover', .05); self.select(i)
    def run(self, i):
        if self.fold: return
        if self.page == self.boot: self.go(self.main); return
        if self.shown < self.total: self.shown = self.total; self.area.queue_draw(); return
        if i is not None and i < len(self.hits): sound('select'); self.hits[i][1]()
    def on_click(self, w, e):
        if e.type != Gdk.EventType.BUTTON_PRESS: return
        if e.button == 1 and self.press_control(e): return
        if e.button == 1 and self.at(e) is None and self.press_notice(e): return
        if e.button == 1: self.run(self.at(e))
        elif e.button == 3: self.go(self.main)
    def on_key(self, w, e):
        k = Gdk.keyval_name(e.keyval) or ''; n = max(1, len(self.hits))
        if self.key_extra(e, k): return True
        if k in ('Down', 'Right'): self.select((self.sel + 1) % n); sound('hover', .05)
        elif k in ('Up', 'Left'): self.select((self.sel - 1) % n); sound('hover', .05)
        elif k in ('Return', 'KP_Enter'): self.run(self.sel)
        elif k in ('BackSpace', 'Escape'): self.go(self.main)
        else: return False
        return True

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--shots':   # test: render every page, play a game
        r = Robco(False)
        def shot(n):
            r.shown = 10**9; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1040); r.paint(cairo.Context(s), 1920, 1040); t = time.time(); r.paint(cairo.Context(s), 1920, 1040); t = time.time() - t; s.write_to_png(f'{sys.argv[2]}/{n}.png'); print(f'{n}: {len(r.hits)} entries, {t*1000:.0f} ms')
        shot('main')
        for n, p, a in (('boot', r.boot, ()), ('files', r.files, ()), ('programs', r.programs, (0,)), ('status', r.status, ()), ('sounds', r.sounds, ()), ('power', r.power_page, ())): r.go(p, *a); shot(n)
        for _ in range(200):
            r.newgame(_ % 4); assert sorted(r.g['pos'].values()) == sorted(set(r.g['pos'].values()))
            for a, b in r.groups()[:2]: r.trick(a, b)
        r.newgame(1); [r.trick(a, b) for a, b in r.groups()[:1]]; r.guess(next(w for w in r.g['pos'].values() if w != r.g['answer'])); shot('hack'); r.guess(r.g['answer']); assert r.g['state'] == 'won'; r.redo(); shot('won')
        import tests; tests.run(r, shot)
        r.newgame(); [r.guess(w) for w in [w for w in r.g['pos'].values() if w != r.g['answer']][:4]]; assert r.g['state'] == 'lost'; shot('locked'); print('game ok')
    else:
        import fcntl
        lock = open(os.path.join(HERE, '.lock'), 'w')
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: sys.exit('already running')
        LIVE = True; sound('boot'); r = Robco(); r.show_all(); Gtk.main()
