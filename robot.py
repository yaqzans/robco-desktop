"""The robot helper on the main screen: reacts to battery, downloads, updates, quests and the time of day."""
import os, random, textwrap, time
import extras, quests
from extras import GLib, read
COL, ROW, WIDE = 33, 7, 29   # place on the main page, in letters
CHAT = ('All systems nominal.', 'Have a pleasant and productive day.', 'I have counted the pixels. All present.', 'Dust levels acceptable.', 'Please do not feed the terminal.', 'I was built to last. The warranty was not.', 'Hack Terminal is good practice.', 'Type anything to search.',
        'Radio reception is good today.', 'War is bad for uptime.', 'Scanning for bottle caps... none found.', 'My other body is a toaster.')
PARTIAL = ('.crdownload', '.part', '.tmp', '.download')
def bind(ns): globals().update({k: ns[k] for k in ('CFG', 'sound', 'updating')})
def battery():
    try:
        b = next(f'/sys/class/power_supply/{d}/' for d in sorted(os.listdir('/sys/class/power_supply')) if d.startswith('BAT')); return int(read(b + 'capacity')), read(b + 'status').strip().lower()
    except (StopIteration, OSError, ValueError): return None, ''
def memory_left():
    try: m = {l.split(':')[0]: int(l.split()[1]) for l in read('/proc/meminfo').splitlines()[:6]}; return m['MemAvailable'] / m['MemTotal']
    except (KeyError, ValueError, IndexError): return 1
def downloads():
    d = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.join(extras.HOME, 'Downloads')
    try: n = set(os.listdir(d))
    except OSError: return set()
    return {x for x in n if not x.startswith('.') and not x.endswith(PARTIAL) and not any(x + p in n for p in PARTIAL)}
def art(eyes, up=False, step=0):
    a, b = (('\\', '/') if up else ('/', '\\')); h = ('o', 'o') if up else (' ', ' '); f = ('U', 'U') if not up else (' ', ' ')
    return ['        .-----.', f'  {h[0]}    /  {eyes}  \\    {h[1]}', f'   {a if up else " "}   |  ===  |   {b if up else " "}', f'   {" " if not up else a} .-\'-------\'-. {" " if not up else b}', f'   {a if not up else " "}|  R O B C O  |{b if not up else " "}',
            f'  {f[0] if not up else " "} |  [:::::]  | {f[1] if not up else " "}', '    |___________|', '      |_|   |_|', '     /__|   |__\\' if not step else '    /__|   |__\\ ']

class Robot:
    def robot_init(self, live):
        self.bubble = ''; self.said = 0; self.mood = 'ok'; self.eyes = 'o o'; self.step = 0; self.until = 0; self.next_chat = time.time() + 25; self.told = {}; self.known = downloads() if live else set(); self.cell = battery()[1]; self.queue = []; self.sleepy = False
        if live: self.queue.append(('ok', 'Welcome back.')); GLib.timeout_add(450, extras.guard(self.robot_tick))
    def say(self, text, mood='ok'):
        self.bubble = text; self.mood = mood; self.said = 0 if self.live else len(text); self.until = time.time() + 5 + len(text) / 12; self.next_chat = time.time() + random.randint(90, 200)
        if self.live: GLib.timeout_add(60, self.talk, text)
        self.robot_dirty()
    def talk(self, text):
        if self.bubble != text or self.page != self.main: self.said = len(self.bubble); return False
        self.said += 3; self.robot_dirty(); return self.said < len(text)
    def cheer(self, text): self.queue.insert(0, ('happy', text))
    def once(self, key, gap):
        if time.time() - self.told.get(key, -1e9) < gap: return False
        self.told[key] = time.time(); return True
    def notice(self):
        "look around for something worth saying"
        pct, st = battery(); h = time.localtime().tm_hour; q = self.queue
        if pct is not None and st != 'discharging': self.told.pop('low', None)
        if pct is not None and pct <= 20 and st == 'discharging' and self.once('low', 300): q.insert(0, ('alert', f'Power cell at {pct}%. Connect the charger.'))
        if st != self.cell:
            if 'discharging' in (st, self.cell) and st: q.append(('ok', 'Running on the power cell.' if st == 'discharging' else 'Charger connected. Thank you.'))
            self.cell = st
        d = downloads(); new = d - self.known; self.known = d
        if new: q.append(('happy', f'Download finished: {min(new)[:40]}' if len(new) == 1 else f'{len(new)} downloads finished.'))
        if memory_left() < .08 and self.once('mem', 600): q.append(('alert', 'Memory is almost full. Close something.'))
        if os.path.exists('/run/reboot-required') and not getattr(self, 'upd', False) and self.once('boot', 3600): q.append(('ok', 'A restart is needed to finish updates.'))
        self.sleepy = h < 5
        if self.sleepy and self.once('night', 3600): q.append(('ok', f'It is {time.strftime("%H:%M")}. Even robots recharge.'))
    def robot_tick(self):
        if not CFG['robot'] or self.page != self.main or self.shown < self.total or self.fold or self.covered(): return True
        t = time.time(); old = (self.eyes, self.step, self.bubble)
        if self.bubble and t > self.until: self.bubble = ''; self.mood = 'ok'
        if not self.bubble and self.queue: m, s = self.queue.pop(0); self.say(s, m); sound('bad' if m == 'alert' else 'hover')
        elif not self.bubble and t > self.next_chat and not self.sleepy: q = quests.tracked(); self.say('Active quest: ' + q['name'][:50] if q and random.random() < .4 else random.choice(CHAT))
        r = random.random()
        if self.mood == 'ok': self.eyes = '- -' if self.sleepy and not self.bubble else '- -' if r < .10 and self.eyes != '- -' else random.choice(('o o', 'o o', ' oo', 'oo ')) if r < .25 else 'o o' if self.eyes == '- -' else self.eyes
        else: self.eyes = {'happy': '^ ^', 'alert': 'O O'}[self.mood]
        if self.mood == 'happy' or r > .96: self.step ^= 1
        if (self.eyes, self.step, self.bubble) != old: self.robot_dirty()
        return True
    def robot_dirty(self):
        if self.page == self.main: self.dirty(self.x0 + COL * self.cw, self.y0 + ROW * self.ch, WIDE * self.cw, 15 * self.ch)
    def draw_robot(self, cr, x0, y0):
        if not CFG['robot']: return
        L = art(self.eyes, self.mood == 'happy' and self.step, self.step)
        if self.sleepy and not self.bubble: L[0] += '  z Z'
        self.text(cr, x0 + (COL + 4) * self.cw, y0 + (ROW + 6) * self.ch, '\n'.join(L))
        if self.bubble:
            W = textwrap.wrap(self.bubble, WIDE - 4)[:4]; n = self.said; B = []
            for l in W: B.append('| ' + l[:max(0, n)].ljust(WIDE - 4) + ' |'); n -= len(l) + 1
            B = ['.' + '-' * (WIDE - 2) + '.'] + B + ["'" + '-' * 13 + 'v' + '-' * (WIDE - 16) + "'"]; self.text(cr, x0 + COL * self.cw, y0 + (ROW + 6 - len(B)) * self.ch, '\n'.join(B))
    def press_robot(self, e):
        if not CFG['robot'] or self.page != self.main or not self.case or self.shown < self.total: return False
        x, y = self.unwarp(e.x, e.y, *self.case[:2]); c, r = (x - self.x0) / self.cw - COL, (y - self.y0) / self.ch - ROW
        if not (4 <= c <= 25 and 6 <= r <= 15): return False
        q = quests.tracked(); self.say('Active quest: ' + q['name'][:50] if q and random.random() < .4 else random.choice(CHAT), 'happy'); self.eyes = '^ ^'; sound('select'); return True
