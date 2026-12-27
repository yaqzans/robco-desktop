"""Messages typed on the terminal's own prompt line (battery, downloads, updates, timers), and the timer itself."""
import os, re, time
import extras
from gi.repository import GLib
PARTIAL = ('.crdownload', '.part', '.tmp', '.download')
def bind(ns): globals().update({k: ns[k] for k in ('CFG', 'sound', 'spawn', 'updating')})
def battery():
    try:
        b = next(f'/sys/class/power_supply/{d}/' for d in sorted(os.listdir('/sys/class/power_supply')) if d.startswith('BAT')); return int(extras.read(b + 'capacity')), extras.read(b + 'status').strip().lower()
    except (StopIteration, OSError, ValueError): return None, ''
def memory_left():
    try: m = {l.split(':')[0]: int(l.split()[1]) for l in extras.read('/proc/meminfo').splitlines()[:6]}; return m['MemAvailable'] / m['MemTotal']
    except (KeyError, ValueError, IndexError): return 1
def folder(): return GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.join(extras.HOME, 'Downloads')
def downloads():
    try: n = set(os.listdir(folder()))
    except OSError: return set()
    return {x for x in n if not x.startswith('.') and not x.endswith(PARTIAL) and not any(x + p in n for p in PARTIAL)}
def parse_timer(q):
    "'timer 10 tea' -> (600, 'tea'). Minutes unless s or h is given"
    m = re.fullmatch(r'timer\s+(\d{1,4})\s*(s|sec|secs|seconds?|m|min|mins|minutes?|h|hours?)?(?:\s+(.*))?', q.strip(), re.I)
    if not m: return None
    n = int(m[1]) * {'s': 1, 'h': 3600}.get((m[2] or 'm')[0].lower(), 60); return (n, (m[3] or '').strip()[:40]) if 0 < n <= 86400 else None
def span(n): n = max(0, int(n)); return f'{n // 3600}:{n % 3600 // 60:02}:{n % 60:02}' if n >= 3600 else f'{n // 60:02}:{n % 60:02}'

class Notices:
    def notices_init(self, live):
        self.msg = None; self.typed = 0; self.queue = []; self.told = {}; self.known = downloads() if live else set(); self.cell = battery()[1]; self.timers = []
        if live: GLib.timeout_add(500, extras.guard(self.notice_tick))
    def tell(self, text, act=None, alert=False, stay=9):
        "queue a message; act runs when the message is clicked"
        n = (text[:92], act, alert, stay); self.queue.insert(0, n) if alert else self.queue.append(n); del self.queue[8:]
    def once(self, key, gap):
        if time.time() - self.told.get(key, -1e9) < gap: return False
        self.told[key] = time.time(); return True
    def notice(self):
        "look around for something worth telling"
        pct, st = battery()
        if pct is not None and st != 'discharging': self.told.pop('low', None)
        if pct is not None and pct <= 20 and st == 'discharging' and self.once('low', 300): self.tell(f'WARNING: Power cell at {pct}%. Connect the charger.', alert=True)
        if st != self.cell:
            if 'discharging' in (st, self.cell) and st: self.tell('Running on the power cell.' if st == 'discharging' else 'Charger connected.', stay=5)
            self.cell = st
        d = downloads(); new = d - self.known; self.known = d
        if len(new) == 1: f = min(new); self.tell(f'Download finished: {f[:48]}. Click here to open.', lambda: spawn('xdg-open', os.path.join(folder(), f)), stay=45)
        elif new: self.tell(f'{len(new)} downloads finished. Click here to see them.', lambda: spawn('xdg-open', folder()), stay=45)
        if memory_left() < .08 and self.once('mem', 600): self.tell('WARNING: Memory is almost full. Close something.', alert=True)
        if os.path.exists('/run/reboot-required') and not getattr(self, 'upd', False) and self.once('boot', 3600): self.tell('A restart is needed to finish updates. Click here for Power.', lambda: self.go(self.power_page), stay=20)
    def notice_tick(self):
        if self.page != self.main or self.shown < self.total or self.fold or self.covered(): return True
        if self.msg and time.time() > self.until: self.msg = None; self.notice_dirty()
        if not CFG['notices']: self.queue.clear()
        elif self.queue and (not self.msg or self.queue[0][2] and not self.msg[2]):
            m = self.msg = self.queue.pop(0); self.typed = 0; self.until = time.time() + m[3] + len(m[0]) / 20; sound('bad' if m[2] else 'type', .3); GLib.timeout_add(40, self.type_notice, m)
        return True
    def type_notice(self, m):
        if self.msg is not m or self.page != self.main: self.typed = 99; return False
        self.typed += 3; self.notice_dirty(); return self.typed < len(m[0])
    def notice_dirty(self): self.dirty(self.x0, self.cur[1], 94 * self.cw, self.ch)
    def prompt(self): return self.msg[0][:self.typed] if self.msg and self.page == self.main and CFG['notices'] else ''
    def press_notice(self, e):
        if not self.prompt() or not self.msg[1] or not self.case or self.shown < self.total: return False
        x, y = self.unwarp(e.x, e.y, *self.case[:2])
        if not (self.x0 <= x <= self.x0 + (len(self.msg[0]) + 1) * self.cw and self.cur[1] - 6 <= y < self.cur[1] + self.ch + 6): return False
        act = self.msg[1]; self.msg = None; sound('select'); act(); self.area.queue_draw(); return True
    # ---- timers
    def add_timer(self, secs, name):
        self.timers.append((time.time() + secs, name)); self.timers.sort(key=lambda t: t[0]); sound('good')
        if self.live and len(self.timers) == 1: GLib.timeout_add_seconds(1, extras.guard(self.run_timers))
        self.go(self.main)
    def run_timers(self):
        while self.timers and time.time() >= self.timers[0][0]:
            name = self.timers.pop(0)[1]; text = 'Timer finished' + (': ' + name if name else '.'); sound('quest'); self.tell(text, alert=True, stay=30); spawn('notify-send', '-i', 'alarm-symbolic', 'RobCo Terminal', text)
        return bool(self.timers)
    def clear_timers(self): self.timers.clear(); self.go(self.main)
