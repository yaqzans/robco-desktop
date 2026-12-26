"""Search, projects, holotapes, radio, info panel and screen effects for robco.py. Helpers arrive through bind()."""
import json, math, os, random, re, shutil, struct, subprocess, threading, time, traceback, urllib.parse, urllib.request
import gi
gi.require_version('Gst', '1.0'); gi.require_version('Wnck', '3.0')
from gi.repository import Gdk, Gio, GLib, Gst, Gtk, Wnck
import cairo, quests
HOME = os.path.expanduser('~'); PROJ = os.path.join(HOME, 'Projects'); TAPES = os.path.join(HOME, 'Documents', 'Holotapes'); TODO = os.path.join(TAPES, 'todo.txt')
CLAUDE, GH = (shutil.which(x) or os.path.join(HOME, '.local/bin', x) for x in ('claude', 'gh'))
STATIONS = [('Mojave Classics (1930s-60s vinyl)', 'https://icecast.walmradio.com:8443/classic'), ('Old Time Radio Shows', 'https://icecast.walmradio.com:8443/otr'), ('Classic Country', 'http://strm112.1.fm/ccountry_mobile_mp3'), ('Radio Paradise (mix)', 'https://stream.radioparadise.com/mp3-128')]
SKIP = {'node_modules', '__pycache__', 'venv', 'snap', 'target', 'dist'}
def bind(ns): globals().update({k: ns[k] for k in ('Row', 'spawn', 'out', 'sound', 'CFG', 'apps', 'save_cfg', 'updating', 'guard', 'launch')})
def term(cwd, *cmd, wait=False):
    a = ['gnome-terminal', '--maximize', '--working-directory=' + cwd]
    if wait: cmd = ('bash', '-c', '"$@"; echo; read -rp "Press Enter to close."', 'x', *cmd)
    spawn(*a, *(('--',) + cmd if cmd else ()))
def git(p, *a):
    try: return subprocess.run(('git', '-C', p) + a, capture_output=True, text=True, timeout=6, env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'}).stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return ''
def git_state(p):
    if not os.path.isdir(os.path.join(p, '.git')): return 'no git'
    n = len(git(p, 'status', '--porcelain').splitlines()); r = git(p, 'remote', 'get-url', 'origin'); up = git(p, 'rev-list', '--count', '@{u}..HEAD') if r else ''
    return ', '.join(([f'{n} unsaved change' + 's' * (n != 1)] if n else ['clean']) + (['on GitHub'] if 'github.com' in r else []) + ([f'{up} to upload'] if up not in ('', '0') else []))
def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = p + '.tmp'
    with open(t, 'w') as f: f.write(text)
    os.replace(t, p)
def mtime(p):
    try: return os.path.getmtime(p)
    except OSError: return 0
def read(p):
    try: return open(p, errors='replace').read()
    except OSError: return ''
def dbus(name, path, iface, method, args=None):
    r = Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(name, path, iface, method, args, None, 0, 700, None)
    return r.unpack() if r else ()
def players():
    try: return [n for n in dbus('org.freedesktop.DBus', '/', 'org.freedesktop.DBus', 'ListNames')[0] if n.startswith('org.mpris.MediaPlayer2.')]
    except GLib.Error: return []
def now(p):
    try: m = dbus(p, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'GetAll', GLib.Variant('(s)', ('org.mpris.MediaPlayer2.Player',)))[0]
    except GLib.Error: return None
    d = m.get('Metadata', {}); a = d.get('xesam:artist') or ['']; return dict(id=p, name=(p.split('.') + ['Player'])[3].capitalize(), status=m.get('PlaybackStatus', '?'), title=str(d.get('xesam:title') or 'Unknown'), artist=', '.join(a) if isinstance(a, list) else str(a))

_b = sorted(os.listdir('/sys/class/backlight')) if os.path.isdir('/sys/class/backlight') else []; BL = f'/sys/class/backlight/{_b[0]}/' if _b else '/nonexistent/'
def bright(): return round(100 * int(read(BL + 'brightness') or 0) / int(read(BL + 'max_brightness') or 1))
def set_bright(p):
    v = int(max(5, min(100, p)) / 100 * int(read(BL + 'max_brightness') or 0))
    out('busctl', 'call', 'org.freedesktop.login1', '/org/freedesktop/login1/session/auto', 'org.freedesktop.login1.Session', 'SetBrightness', 'ssu', 'backlight', _b[0], str(v)) if _b else None

class Extras:
    def extras_init(self, live):
        self.live = live; self.entry = None; self.query = ''; self.files_cache = (0, []); self.indexing = self.scanning = False; self.info = {}; self.gits = {}; self.repos = None; self.tape = None; self.play = None; self.playing = None; self.radio_error = ''
        self.media = []; self.vis = [0] * 24; self.mon = None; self.weather = ''; self.windows = []; self.dark = 0; self.band = None; self.warm = 0; self.glitch = 0; self.fold = 0; self.vol, self.lit = 50, 50; self.saver = None; self.seen = 0; self.slip = 0; self.ghost = None; self.ghost_a = 0; self.trail = []; self.banner = None; self.shift = 0
        if live:
            Gst.init(None); Wnck.set_client_type(Wnck.ClientType.PAGER); self.warm = 14; GLib.timeout_add(40, self.warmup)
            GLib.timeout_add_seconds(6, guard(self.ambient)); self.poll_controls(); GLib.timeout_add_seconds(1800, guard(lambda: (self.get_weather(), True)[1])); GLib.timeout_add_seconds(10, guard(self.idle)); self.get_weather()
    def bg(self, fn, done, fail=None):
        def work():
            try: r = fn()
            except Exception: traceback.print_exc(); r = fail
            if r is not None: GLib.idle_add(lambda: (guard(done)(r), False)[1])
        if not self.live: done(fn()); return
        threading.Thread(target=work, daemon=True).start()
    def ask(self, label, cb, text=''): self.entry = [label, text, cb]; self.area.queue_draw()
    # ---- search
    def index(self):
        t, L = self.files_cache
        if time.time() - t > 120 and not self.indexing:
            self.indexing = True
            def done(r): self.indexing = False; self.files_cache = (time.time(), r); self.page == self.search and self.redo()
            self.bg(self.walk, done, [])
        return self.files_cache[1]
    def walk(self):
        L = []
        for r, ds, fs in os.walk(HOME):
            ds[:] = [d for d in ds if not d.startswith('.') and d not in SKIP]
            L += [os.path.join(r, x) for x in ds + fs if not x.startswith('.')]
            if len(L) > 40000: break
        return L
    def search(self):
        q = self.query.lower(); hit = lambda n: (0 if n.lower().startswith(q) else 1 if ' ' + q in n.lower() else 2, n.lower()); A = sorted((a for a in apps() if q in a[0].lower()), key=lambda a: hit(a[0]))[:8] if q else []
        pages = [(n, f) for n, f in (('Projects', lambda: self.go(self.projects)), ('Quest Log', lambda: self.go(self.questlog)), ('Holotapes', lambda: self.go(self.tapes)), ('Radio', lambda: self.go(self.radio)), ('System Status', lambda: self.go(self.status)), ('Sound Settings', lambda: self.go(self.sounds)), ('Display', lambda: self.go(self.display)), ('Hack Terminal', self.newgame), ('Power', lambda: self.go(self.power))) if q and q in n.lower()]
        P = [p for p in self.plist() if q in p.lower()][:4] if q else []; F = sorted((f for f in self.index() if q in os.path.basename(f).lower()), key=lambda f: hit(os.path.basename(f)))[:7] if len(q) > 1 else []
        L = self.head('Search') + [Row('> ' + n[:40], lambda a=a: launch(a)) for n, a in A] + [Row(f'> {n:<41} terminal page', f) for n, f in pages[:3]]
        L += [Row(f'> {p[:40]:<41} project', lambda p=p: self.go(self.project, p)) for p in P] + [Row('> ' + os.path.relpath(f, HOME)[-56:], lambda f=f: spawn('xdg-open', f)) for f in F]
        return (L if len(L) > 4 else L + [Row('No matches.' if q else 'Type to search.')])[:23]
    def set_query(self, q):
        self.query = q
        if self.page != self.search: self.go(self.search)
        self.sel = 0; self.redo()
    # ---- projects
    def plist(self):
        try: return sorted((d for d in os.listdir(PROJ) if os.path.isdir(os.path.join(PROJ, d)) and not d.startswith('.')), key=str.lower)
        except OSError: return []
    def projects(self):
        P = self.plist()
        if not self.scanning and time.time() - self.gits.get('', 0) > 8:
            self.scanning = True
            def done(r): self.scanning = False; self.gits = r; r[''] = time.time(); self.page == self.projects and self.redo()
            self.bg(lambda: {p: git_state(os.path.join(PROJ, p)) for p in P}, done, {})
        L = self.head('Projects') + ([Row(f'> {p[:26]:<27}{self.gits.get(p, "checking...")[:30]}', lambda p=p: self.go(self.project, p)) for p in P[:14]] or [Row('No projects yet.')])
        return L + [Row(), Row('> New Project', lambda: self.ask('New project name: ', self.new_project)), Row('> Download from GitHub', lambda: self.go(self.github))] + self.back()
    def new_project(self, n):
        n = re.sub(r'[^\w.-]+', '-', n.strip()).strip('-.')[:80]
        if n:
            p = os.path.join(PROJ, n)
            try:
                if not os.path.exists(p): os.makedirs(p); git(p, 'init', '-b', 'main')
            except OSError as e: print(e); self.go(self.projects); return
            self.gits[''] = 0; self.go(self.project, n)
    def project(self, n):
        p = os.path.join(PROJ, n)
        if not os.path.isdir(p): return self.head(n[:50]) + [Row('This project no longer exists.'), Row(), Row('> Back', lambda: self.go(self.projects))]
        if time.time() - self.info.get(n, (0,))[0] > 5:
            def load(): g = os.path.isdir(os.path.join(p, '.git')); return (git_state(p), git(p, 'remote', 'get-url', 'origin') if g else '', (git(p, 'log', '-1', '--format=%s (%cr)')[:50] or 'nothing saved to git yet') if g else '')
            def done(x): self.info[n] = (time.time(),) + x; self.page == self.project and self.args == (n,) and self.redo()
            self.info[n] = (time.time(),) + self.info.get(n, (0, 'checking...', '', ''))[1:]; self.bg(load, done, ('unknown', '', ''))
        _, state, r, latest = self.info[n]; m = re.search(r'github\.com[:/](.+?)(\.git)?$', r)
        L = self.head(n[:50]) + [Row('Status: ' + state)] + ([Row('Latest: ' + latest)] if latest else []) + [Row(), Row('> Open Claude Code Here', lambda: term(p, CLAUDE)), Row('> Continue Last Claude Session', lambda: term(p, CLAUDE, '--continue')),
            Row('> Open Folder', lambda: spawn('xdg-open', p)), Row('> Command Line Here', lambda: term(p))]
        if m: L += [Row('> Open on GitHub', lambda: spawn('xdg-open', 'https://github.com/' + m[1])), Row('> Get Latest from GitHub', lambda: term(p, 'git', 'pull', '--ff-only', wait=True))]
        return L + [Row(), Row('> Back', lambda: self.go(self.projects))]
    def github(self):
        if self.repos is None:
            def load():
                try: r = subprocess.run((GH, 'repo', 'list', '--limit', '14', '--json', 'nameWithOwner'), capture_output=True, text=True, timeout=20); return [x['nameWithOwner'] for x in json.loads(r.stdout)] if r.returncode == 0 else False
                except (OSError, ValueError, subprocess.TimeoutExpired): return False
            def done(r): self.repos = r; self.page == self.github and self.redo()
            self.repos = '...'; self.bg(load, done)
        L = self.head('Download from GitHub')
        if self.repos == '...': L.append(Row('Contacting GitHub...'))
        elif self.repos is False: L += [Row('Not signed in to GitHub, or GitHub is unreachable.'), Row(), Row('> Sign In', lambda: (setattr(self, 'repos', None), term(HOME, GH, 'auth', 'login', '--web', '--git-protocol', 'https', wait=True), self.go(self.projects)))]
        else: L += [Row('> ' + r[:56], lambda r=r: self.clone(r)) for r in self.repos] or [Row('You have no repositories yet.')]
        return L + [Row(), Row('> Enter Another (owner/name)', lambda: self.ask('Repository: ', self.clone)), Row('> Refresh', lambda: (setattr(self, 'repos', None), self.redo())), Row('> Back', lambda: self.go(self.projects))]
    def clone(self, r):
        r = re.sub(r'^https://github\.com/|\.git$|/$', '', r.strip())
        if re.fullmatch(r'[\w.-]+/[\w.-]+', r) and not r.startswith('-'): os.makedirs(PROJ, exist_ok=True); self.gits[''] = 0; term(PROJ, GH, 'repo', 'clone', r, wait=True); self.go(self.projects)
        elif r: self.ask('Use the form owner/name: ', self.clone)
    # ---- holotapes
    def tapes(self):
        try: T = sorted((f for f in os.listdir(TAPES) if f.endswith('.txt') and f != 'todo.txt'), key=lambda f: -mtime(os.path.join(TAPES, f)))
        except OSError: T = []
        return self.head('Holotapes') + ([Row('> ' + f[:-4][:54], lambda f=f: self.open_tape(f)) for f in T[:15]] or [Row('No holotapes recorded.')]) + [Row(), Row('> Record New Holotape', lambda: self.ask('Holotape name: ', self.new_tape))] + self.back()[1:]
    def new_tape(self, n):
        n = re.sub(r'[^\w .-]+', '', n).strip(' .')[:50]
        if n:
            if n.lower() == 'todo': n = 'todo notes'
            p = os.path.join(TAPES, n + '.txt')
            if not os.path.exists(p): write(p, '')
            self.open_tape(n + '.txt')
    def open_tape(self, f): t = read(os.path.join(TAPES, f)); self.tape = [f, t, len(t)]; self.go(self.editor)
    def wrap(self, w=100):
        "visual lines as (start, text)"; res = []; i = 0
        for line in self.tape[1].split('\n'):
            for k in range(0, max(1, len(line) + (len(line) % w == 0 and len(line) > 0)), w): res.append((i + k, line[k:k+w]))
            i += len(line) + 1
        return res
    def editor(self):
        W = self.wrap(); c = max(i for i, (s, _) in enumerate(W) if s <= self.tape[2]); top = max(0, c - 18); self.caret = (c - top + 2, self.tape[2] - W[c][0])
        L = [Row(f'HOLOTAPE: {self.tape[0][:-4]}'), Row()] + [Row(t) for _, t in W[top:top+19]]
        return L + [Row('> Save and Close', self.close_tape, row=22), Row('> Delete', self.del_tape, col=24, row=22), Row('> Open in Text Editor', lambda: (self.close_tape(), spawn('xed', os.path.join(TAPES, self.tape[0]))), col=40, row=22)]
    def save_tape(self):
        try: write(os.path.join(TAPES, self.tape[0]), self.tape[1]); return True
        except OSError as e: print(e); return False
    def close_tape(self):
        if self.save_tape(): self.go(self.tapes)
        else: self.ask('COULD NOT SAVE (disk problem). Enter to keep editing. ', lambda _: None)
    def del_tape(self):
        def yes(a):
            if a.strip().lower() == 'yes': spawn('gio', 'trash', os.path.join(TAPES, self.tape[0])); GLib.timeout_add(500, lambda: (self.page == self.tapes and self.redo(), False)[1]); self.go(self.tapes)
        self.ask('Type yes to move this holotape to the trash: ', yes)
    def edit_key(self, k, ch):
        f, t, c = self.tape
        if k == 'Escape': self.close_tape(); return True
        if k == 'BackSpace': t, c = t[:max(0, c-1)] + t[c:], max(0, c - 1)
        elif k == 'Delete': t = t[:c] + t[c+1:]
        elif k in ('Return', 'KP_Enter'): t, c = t[:c] + '\n' + t[c:], c + 1
        elif k == 'Left': c = max(0, c - 1)
        elif k == 'Right': c = min(len(t), c + 1)
        elif k in ('Up', 'Down', 'Home', 'End'):
            W = self.wrap(); i = max(j for j, (s, _) in enumerate(W) if s <= c); x = c - W[i][0]
            if k in ('Up', 'Down'): i = max(0, min(len(W) - 1, i + (1 if k == 'Down' else -1)))
            c = W[i][0] + (0 if k == 'Home' else len(W[i][1]) if k == 'End' else min(x, len(W[i][1])))
        elif ch: t, c = t[:c] + ch + t[c:], c + 1
        else: return False
        changed = t != self.tape[1]; self.tape = [f, t, c]
        if changed: self.save_tape(); sound('hover', .04)
        self.redo(); return True
    # ---- radio
    def tune(self, i):
        self.stop_radio()
        for m in self.media:
            if m['status'] == 'Playing': self.media_cmd(m, 'Pause')
        self.play = Gst.ElementFactory.make('playbin', None)
        if not self.play: self.radio_error = 'Radio parts are missing.'; self.redo(); return
        self.play.set_property('uri', STATIONS[i][1]); self.play.set_property('volume', .8); self.playing = [i, 'Tuning...']; self.radio_error = ''
        b = self.play.get_bus(); b.add_signal_watch(); b.connect('message', self.on_gst); self.play.set_state(Gst.State.PLAYING); self.redo()
    def on_gst(self, bus, m):
        if not self.playing or not self.play: return
        if m.type == Gst.MessageType.ERROR: self.radio_error = 'No signal from ' + STATIONS[self.playing[0]][0]; self.stop_radio()
        elif m.type == Gst.MessageType.TAG:
            ok, t = m.parse_tag().get_string('title')
            if ok and t: self.playing[1] = t
        elif m.type == Gst.MessageType.STATE_CHANGED and m.src == self.play and self.playing[1] == 'Tuning...' and m.parse_state_changed()[1] == Gst.State.PLAYING: self.playing[1] = 'On air'
        else: return
        if self.page == self.radio: self.redo()
    def stop_radio(self):
        if self.play: self.play.get_bus().remove_signal_watch(); self.play.set_state(Gst.State.NULL)
        self.play = self.playing = None
        if self.page == self.radio: self.redo()
    def media_cmd(self, m, c):
        def send():
            try: dbus(m['id'], '/org/mpris/MediaPlayer2', 'org.mpris.MediaPlayer2.Player', c)
            except GLib.Error: pass
            return True
        self.bg(send, lambda _: GLib.timeout_add(400, lambda: (self.poll_media(), False)[1]))
    def poll_media(self): self.bg(lambda: [x for x in map(now, players()) if x], self.got_media)
    def got_media(self, r):
        if r != self.media:
            self.media = r
            if self.page == self.radio: self.redo()
    def spotify(self):
        spawn('spotify') if subprocess.run(['which', 'spotify'], stdout=subprocess.DEVNULL).returncode == 0 else spawn('flatpak', 'run', 'com.spotify.Client') if os.path.exists('/var/lib/flatpak/app/com.spotify.Client') or os.path.exists(HOME + '/.local/share/flatpak/app/com.spotify.Client') else spawn('xdg-open', 'https://open.spotify.com')
    def radio(self):
        L = self.head('Radio') + [Row(f'> {n:<44}{"[PLAYING]" if self.playing and self.playing[0] == i else ""}', lambda i=i: self.stop_radio() if self.playing and self.playing[0] == i else self.tune(i)) for i, (n, _) in enumerate(STATIONS)]
        L += [Row(('Now: ' + self.playing[1])[:60] if self.playing else self.radio_error or 'Radio off.'), Row()]
        sp = next((m for m in self.media if m['name'] == 'Spotify'), None) or next((m for m in self.media if m['status'] == 'Playing'), None) or (self.media[0] if self.media else None)
        if sp: L += [Row(f'{sp["name"]}: {sp["title"]}' [:60]), Row(f'by {sp["artist"]}'[:60] if sp['artist'] else ''), Row('> Pause' if sp['status'] == 'Playing' else '> Play', lambda: self.media_cmd(sp, 'PlayPause')), Row('> Next Track', lambda: self.media_cmd(sp, 'Next')), Row('> Previous Track', lambda: self.media_cmd(sp, 'Previous'))]
        if not sp or sp['name'] != 'Spotify': L.append(Row('> Open Spotify', self.spotify))
        return L + self.back()
    def start_vis(self):
        if self.mon or not self.live: return
        try: self.mon = subprocess.Popen(['parec', '-d', '@DEFAULT_MONITOR@', '--format=s16le', '--rate=8000', '--channels=1', '--latency-msec=60'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError: return
        def loop(p):
            co = [2 * math.cos(2 * math.pi * 70 * (3700 / 70) ** (i / 23) / 8000) for i in range(24)]
            while True:
                b = p.stdout.read(1600)
                if len(b) < 1600: return
                x = struct.unpack('<800h', b)[-400:]; v = []
                for c in co:
                    s1 = s2 = 0.0
                    for y in x: s1, s2 = y + c * s1 - s2, s1
                    v.append(max(0, min(8, (10 * math.log10((s1*s1 + s2*s2 - c*s1*s2) / 160000 + 1) - 18) / 5)))
                GLib.idle_add(self.set_vis, v)
        threading.Thread(target=loop, args=(self.mon,), daemon=True).start()
    def set_vis(self, v):
        self.vis = [max(a, b - 1.2) for a, b in zip(v, self.vis)]
        if self.page == self.radio: self.dirty(self.x0 + 64 * self.cw, self.y0 + 5 * self.ch, 26 * self.cw, 10 * self.ch)
        return False
    def stop_vis(self):
        if self.mon: self.mon.kill(); self.mon.wait(); self.mon = None; self.vis = [0] * 24
    # ---- display page
    def display(self):
        def put(k, v): CFG[k] = v; save_cfg(); self.recolor(); self.redo()
        def city(c): CFG['city'] = c.strip()[:40]; CFG.pop('geo', None); save_cfg(); self.weather = ''; self.get_weather(); self.redo()
        t = lambda k, n: Row(f'> {n:<28}[{"ON" if CFG[k] else "OFF"}]', lambda: put(k, not CFG[k]))
        b = lambda d: (set_bright(bright() + d), self.redo())
        return self.head('Display') + [Row('Brightness  ' + '[' + '#' * (bright() // 5) + '.' * (20 - bright() // 5) + f'] {bright()}%'), Row('> Brighter', lambda: b(10)), Row('> Dimmer', lambda: b(-10)), Row(), Row(f'> {"Color":<28}[{"AMBER" if CFG["amber"] else "GREEN"}]', lambda: put('amber', not CFG['amber'])), t('flicker', 'Flicker and Glitches'), t('band', 'Rolling Band'), t('glow', 'Afterglow'), t('robot', 'Robot Helper'), t('saver', 'Screensaver (5 minutes)'), Row(), Row('> Preview Screensaver', lambda: self.show_saver()),
            Row(f'> {"Weather City":<28}[{CFG["city"] or "NOT SET"}]', lambda: self.ask('City (blank turns weather off): ', city, CFG['city'])), Row('Setting a city looks up weather on open-meteo.com.')] + self.back()
    # ---- weather and info panel
    def get_weather(self):
        if not CFG['city'] or not self.live: return
        def load():
            def get(u): return json.load(urllib.request.urlopen(u, timeout=12))
            try:
                if 'geo' not in CFG: r = get('https://geocoding-api.open-meteo.com/v1/search?count=1&name=' + urllib.parse.quote(CFG['city']))['results'][0]; CFG['geo'] = [r['latitude'], r['longitude']]; save_cfg()
                c = get('https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=temperature_2m,weather_code' % tuple(CFG['geo']))['current']; k = c['weather_code']
                return f'{c["temperature_2m"]:.0f}C ' + ('clear' if k < 2 else 'cloudy' if k < 4 else 'fog' if k < 50 else 'rain' if k < 70 or 80 <= k < 83 else 'snow' if k < 80 or k < 87 else 'storm')
            except (OSError, ValueError, KeyError, IndexError): return 'no signal'
        self.bg(load, lambda r: (setattr(self, 'weather', r), self.area.queue_draw()))
    def scan_windows(self):
        if not self.live: return
        s = Wnck.Screen.get_default(); s.force_update(); self.windows = [(w.get_xid(), w.get_name()) for w in s.get_windows() if w.get_window_type() == Wnck.WindowType.NORMAL and not w.is_skip_tasklist()][:8]
    def show_window(self, xid):
        Wnck.Screen.get_default().force_update(); w = Wnck.Window.get(xid)
        if w: w.activate(Gtk.get_current_event_time() or 1)
        self.scan_windows(); self.area.queue_draw()
    def panel(self, cr, x0, y0):
        x = x0 + 66 * self.cw; L = [time.strftime('%H:%M'), time.strftime('%A'), time.strftime('%d %B %Y'), '']
        if CFG['city']: L.append(f'{CFG["city"][:18]}: {self.weather or "..."}')
        try: b = next(f'/sys/class/power_supply/{d}/' for d in os.listdir('/sys/class/power_supply') if d.startswith('BAT')); L.append(f'Power cell: {read(b + "capacity").strip()}% {read(b + "status").strip().lower()}')
        except (StopIteration, OSError): pass
        if self.playing: L.append(('Radio: ' + self.playing[1])[:36])
        if getattr(self, 'upd', False): L.append('Updates installing')
        q = quests.tracked()
        if q: s = next((t for d, t in q['steps'] if not d), ''); L += ['', ('QUEST: ' + q['name'])[:36]] + (['[ ] ' + s[:32]] if s else [])
        for i, l in enumerate(L): self.text(cr, x, y0 + (4 + i) * self.ch, l)
        y = 5 + len(L); self.text(cr, x, y0 + y * self.ch, 'RUNNING:' if self.windows else 'RUNNING: none')
        for i, (xid, name) in enumerate(self.windows[:max(0, 22 - y)]):
            t = '> ' + re.sub(r'[^\x20-\x7e]', '', name).strip()[:32]; self.hits.append(([(x, y0 + (y + 1 + i) * self.ch, t, 35 * self.cw)], lambda x=xid: self.show_window(x), t))
    # ---- working controls on the casing: volume knob, brightness knob, power switch
    def controls(self, cr, w, h):
        sx, sy = w / 1920, h / 1040; q = min(sx, sy)
        for x, v in ((1180, self.vol), (1400, self.lit)):
            a = math.radians(135 + 270 * max(0, min(100, v)) / 100); cr.set_line_cap(cairo.LINE_CAP_ROUND)
            for o, c, t in ((1, (0, 0, 0, .6), 3.4), (0, (.72, .75, .72, 1), 2.6)): cr.set_source_rgba(*c); cr.set_line_width(t * q); cr.move_to(x * sx + math.cos(a) * 4 * q, 1011 * sy + o + math.sin(a) * 4 * q); cr.line_to(x * sx + math.cos(a) * 12 * q, 1011 * sy + o + math.sin(a) * 12 * q); cr.stroke()
    def control_at(self, e):
        if not self.case: return None
        x, y = e.x * 1920 / self.case[0], e.y * 1040 / self.case[1]
        if not 986 <= y <= 1036: return None
        return 'volume' if abs(x - 1180) < 28 else 'bright' if abs(x - 1400) < 28 else 'power' if 1668 <= x <= 1720 else None
    def turn(self, which, step):
        if which == 'volume': self.set_volume(self.vol + step)
        else: set_bright(self.lit + step); self.lit = bright()
        sound('hover', .03); self.redo() if self.page in (self.sounds, self.display) else self.area.queue_draw()
    def press_control(self, e):
        c = self.control_at(e)
        if c == 'power': sound('select'); self.go(self.power)
        elif c: self.turn(c, 10 if e.x * 1920 / self.case[0] >= (1180 if c == 'volume' else 1400) else -10)
        return bool(c)
    def on_scroll(self, w, e):
        c = self.control_at(e); s = {Gdk.ScrollDirection.UP: 5, Gdk.ScrollDirection.DOWN: -5}.get(e.direction)
        if c in ('volume', 'bright') and s: self.turn(c, s)
    def set_volume(self, v): self.vol = max(0, min(100, v)); out('pactl', 'set-sink-volume', '@DEFAULT_SINK@', f'{self.vol}%')
    def poll_controls(self):
        def load(): m = re.search(r'(\d+)%', out('pactl', 'get-sink-volume', '@DEFAULT_SINK@')); return (int(m[1]) if m else 0, bright())
        def done(v):
            if v != (self.vol, self.lit): self.vol, self.lit = v; self.area.queue_draw()
        self.bg(load, done)
    def extra_draw(self, cr, x0, y0):
        if self.page == self.radio:
            x = x0 + 64 * self.cw
            for r in range(8): self.text(cr, x, y0 + (5 + r) * self.ch, ''.join('#' if v >= 8 - r - .5 else ' ' for v in self.vis))
            self.text(cr, x, y0 + 13 * self.ch, '=' * 24)
    # ---- effects
    def recolor(self): self.set_color((1.0, .72, .26) if CFG['amber'] else (.18, 1.0, .46)); self.area.queue_draw()
    def afterglow(self):
        "page change: the old picture fades out while the new one loses sync for a moment"
        self.trail = []
        if not self.live or not self.canvas or self.covered(): return
        if CFG['glow']:
            s = self.canvas; self.ghost = cairo.ImageSurface(cairo.FORMAT_RGB24, s.get_width(), s.get_height()); c = cairo.Context(self.ghost); c.set_source_surface(s, 0, 0); c.paint(); self.ghost_a = .6
        if CFG['flicker']: self.slip = 1
        if self.ghost or self.slip: self.shift += 1; GLib.timeout_add(40, self.settle, self.shift, time.time())
    def settle(self, n, t0):
        if n != self.shift: return False
        a = max(0, 1 - (time.time() - t0) / .38); self.slip = a * a if self.slip else 0; self.ghost_a = .6 * a
        if not a: self.ghost = None
        self.area.queue_draw(); return a > 0
    def draw_ghost(self, cr):
        if self.ghost and self.ghost.get_width() == self.canvas.get_width() and self.ghost.get_height() == self.canvas.get_height(): cr.set_operator(cairo.OPERATOR_LIGHTEN); cr.set_source_surface(self.ghost, 0, 0); cr.paint_with_alpha(self.ghost_a); cr.set_operator(cairo.OPERATOR_OVER)
    def select(self, i):
        "move the highlight and leave a fading trail behind it"
        if i != self.sel and self.live and CFG['glow'] and self.sel < len(self.hits):
            new = not self.trail; self.trail += [[x - 4, y, (wd or len(t) * self.cw) + 8, 6] for x, y, t, wd in self.hits[self.sel][0]]
            if new: GLib.timeout_add(50, self.fade)
        self.sel = i
    def fade(self):
        for t in self.trail: t[3] -= 1; self.dirty(t[0], t[1], t[2], self.ch)
        self.trail = [t for t in self.trail if t[3] > 0]; return bool(self.trail)
    def draw_trail(self, cr):
        for x, y, w, a in self.trail: cr.set_source_rgba(*self.color(), .06 * a); cr.rectangle(x, y, w, self.ch); cr.fill()
    def flick(self):
        if CFG['flicker'] and self.live: self.dark = 4; self.jolt(4); GLib.timeout_add(35, self.unflick)
    def unflick(self): self.dark -= 1; self.area.queue_draw(); return self.dark > 0
    def jolt(self, n):
        "sync wobble: strips of the picture slip sideways for a few frames"
        start = self.glitch <= 0; self.glitch = n
        if start: GLib.timeout_add(45, self.unjolt)
    def unjolt(self): self.glitch -= 1; self.area.queue_draw(); return self.glitch > 0
    def ambient(self):
        if self.covered() or self.fold or self.saver: return True
        c = random.random()
        if CFG['band'] and c < .45: self.start_band()
        elif CFG['flicker'] and c < .62: self.jolt(3)
        elif CFG['flicker'] and c < .85 and self.dark <= 0: self.dark = 2; GLib.timeout_add(45, self.unflick)
        return True
    def collapse(self, then):
        "picture shrinks to a line, then a dot, like switching off an old tube"
        if not self.live: then(); return
        if self.fold: return
        self.fold = 1
        def step():
            self.fold += 1; self.area.queue_draw()
            if self.fold == 13: then()
            if self.fold > 60: self.fold = 0; self.warm = 14; GLib.timeout_add(40, self.warmup); self.go(self.main); return False
            return True
        sound('select'); GLib.timeout_add(40, step)
    def paint(self, cr, w, h):
        if self.glitch <= 0: self.paint_all(cr, w, h); return
        cr.push_group(); self.paint_all(cr, w, h); p = cr.pop_group(); cr.set_source(p); cr.paint(); cr.save(); self.glass(cr, w, h, 16); cr.clip(); y = 0
        while y < h:
            n = random.randint(18, 150); o = random.choice((0, 0, 3, -4, 8, -12)) * min(1, self.glitch / 3)
            if o: cr.save(); cr.rectangle(0, y, w, n); cr.clip(); cr.translate(o, 0); cr.set_source(p); cr.paint(); cr.restore()
            y += n
        cr.restore()
    def warmup(self): self.warm -= 1; self.area.queue_draw(); return self.warm > 0
    def covered(self): w = Wnck.Screen.get_default().get_active_window(); return bool(w and not w.is_minimized() and (w.is_maximized() or w.is_fullscreen()))
    def start_band(self):
        if CFG['band'] and self.band is None and not self.covered(): self.band = -120; GLib.timeout_add(50, self.roll)
        return True
    def roll(self):
        w, h = self.area.get_allocated_width(), self.area.get_allocated_height(); self.area.queue_draw_area(0, int(self.band), w, 150); self.band += 24
        if self.band > h: self.band = None; return False
        self.area.queue_draw_area(0, int(self.band), w, 130); return True
    def effects(self, cr, w, h):
        "drawn on the glass only, never on the monitor casing"
        if self.band is None and self.dark <= 0 and self.warm <= 0 and self.glitch <= 0 and not self.fold: return
        cr.save(); self.glass(cr, w, h); cr.clip(); self.effects_glass(cr, w, h); cr.restore()
    def effects_glass(self, cr, w, h):
        if self.band is not None:
            g = cairo.LinearGradient(0, self.band, 0, self.band + 120); g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(.8, 1, 1, 1, .055); g.add_color_stop_rgba(1, 1, 1, 1, 0); cr.set_source(g); cr.rectangle(0, self.band, w, 120); cr.fill()
        if self.glitch > 0:
            cr.set_source_rgba(.7, 1, .8, .10)
            for _ in range(26): cr.rectangle(random.randint(80, w), random.randint(40, h), random.randint(20, 260), random.choice((1, 2, 2, 3)))
            cr.fill()
        if self.fold:
            f = self.fold; cr.set_source_rgb(0, .012, .004); a = max(0, 1 - f / 6)
            if f <= 6: k = h / 2 * (1 - a) - 2; cr.rectangle(0, 0, w, k); cr.rectangle(0, h - k, w, k); cr.fill()
            else: cr.paint()
            if f < 13: hw = w / 2 * (1 if f <= 6 else max(.004, 1 - (f - 6) / 6)); cr.set_source_rgba(.75, 1, .85, .9); cr.rectangle(w / 2 - hw, h / 2 - 2, hw * 2, 4); cr.fill()
            return
        if self.dark > 0: cr.set_source_rgba(0, 0, 0, (0, .12, .4, .2, .55)[self.dark]); cr.paint()
        if self.warm > 0: k = h / 2 * self.warm / 14; cr.set_source_rgb(0, 0, 0); cr.rectangle(0, 0, w, k); cr.rectangle(0, h - k, w, k); cr.fill()
    # ---- screensaver
    def idle(self):
        if not CFG['saver'] or self.saver: return True
        try: ms = dbus('org.cinnamon.Muffin.IdleMonitor', '/org/cinnamon/Muffin/IdleMonitor/Core', 'org.cinnamon.Muffin.IdleMonitor', 'GetIdletime')[0]
        except GLib.Error: return True
        a = Wnck.Screen.get_default().get_active_window()
        if ms > 300000 and not (a and a.is_fullscreen()):
            self.bg(lambda: any(x and x['status'] == 'Playing' for x in map(now, players())), lambda busy: None if busy else self.show_saver())
        return True
    def show_saver(self):
        if self.saver: return
        w = self.saver = Gtk.Window(type=Gtk.WindowType.POPUP); d = Gdk.Display.get_default(); r = (d.get_primary_monitor() or d.get_monitor(0)).get_geometry(); w.move(r.x, r.y); w.resize(r.width, r.height); a = Gtk.DrawingArea(); w.add(a)
        st = dict(x=200, y=200, dx=6, dy=4, start=time.time(), ptr=None); art = ['+---------------------------+', '|   R O B C O   I N D .     |', '|   UNIFIED OPERATING SYS   |', '+---------------------------+']; bw, bh = int(29 * self.cw), int(5 * self.ch)
        def draw(_, cr):
            cr.set_source_rgb(0, .02, .01); cr.paint()
            for i, l in enumerate(art + [time.strftime('%H:%M').center(29)]): self.text(cr, st['x'], st['y'] + i * self.ch, l)
        def step():
            if self.saver is not w: return False
            p = d.get_default_seat().get_pointer().get_position()[1:]; st['ptr'] = st['ptr'] or p
            try: ms = dbus('org.cinnamon.Muffin.IdleMonitor', '/org/cinnamon/Muffin/IdleMonitor/Core', 'org.cinnamon.Muffin.IdleMonitor', 'GetIdletime')[0]
            except GLib.Error: ms = 0
            if time.time() - st['start'] > 1 and (p != st['ptr'] or ms < 700): w.destroy(); self.saver = None; return False
            a.queue_draw_area(int(st['x']) - 8, int(st['y']) - 4, bw + 16, bh + 8)
            if not 0 < st['x'] + st['dx'] < r.width - bw: st['dx'] *= -1
            if not 0 < st['y'] + st['dy'] < r.height - bh: st['dy'] *= -1
            st['x'] += st['dx']; st['y'] += st['dy']; a.queue_draw_area(int(st['x']) - 8, int(st['y']) - 4, bw + 16, bh + 8); return True
        a.connect('draw', draw); w.show_all(); GLib.timeout_add(100, step)
    # ---- hooks called by robco.py
    def on_page(self):
        self.entry = None; self.flick()
        if self.page == self.radio: self.poll_media(); self.start_vis()
        else: self.stop_vis()
        if self.page == self.main: self.scan_windows()
    def extras_refresh(self):
        if self.covered(): return
        self.poll_controls()
        if self.page == self.main: self.scan_windows(); self.upd = updating(); self.notice(); self.area.queue_draw()
        elif self.page == self.radio: self.poll_media()
    def key_extra(self, e, k):
        u = Gdk.keyval_to_unicode(e.keyval); mod = e.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.SUPER_MASK); ch = chr(u) if u >= 32 and u != 127 and not mod else ''
        if self.entry:
            if k == 'Escape': self.entry = None
            elif k == 'BackSpace': self.entry[1] = self.entry[1][:-1]
            elif k in ('Return', 'KP_Enter'): _, t, cb = self.entry; self.entry = None; sound('select'); cb(t)
            elif ch and len(self.entry[1]) < 70: self.entry[1] += ch; sound('hover', .04)
            self.area.queue_draw(); return True
        if self.page == self.editor: return self.edit_key(k, ch)
        if self.page == self.search and k == 'BackSpace': self.set_query(self.query[:-1]) if len(self.query) > 1 else self.go(self.main); return True
        if ch and self.page not in (self.hack, self.boot) and (ch != ' ' or self.page == self.search): self.set_query((self.query if self.page == self.search else '') + ch); sound('hover', .04); return True
        return False
