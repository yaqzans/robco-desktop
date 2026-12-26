"""Quest log: a to-do list with objectives, XP and levels. Saved as plain text in Holotapes/todo.txt."""
import re, sys
from gi.repository import GLib
import extras
STEP = 200   # XP per level
def bind(ns): globals().update({k: ns[k] for k in ('Row', 'sound', 'CFG', 'save_cfg')})
def load():
    Q = []
    for l in extras.read(extras.TODO).splitlines():
        if not l.strip(): continue
        m = re.match(r'\s*\[([ xX])\]\s*(.*)', l); done, t = (m[1] != ' ', m[2].strip()) if m else (False, l.strip())
        if l[0].isspace() and Q: Q[-1]['steps'].append([done, t])
        else: Q.append(dict(name=t, done=done, steps=[]))
    return Q
def save(Q):
    box = lambda d: '[x] ' if d else '[ ] '
    try: extras.write(extras.TODO, ''.join(box(q['done']) + q['name'] + '\n' + ''.join('    ' + box(d) + t + '\n' for d, t in q['steps']) for q in Q)); return True
    except OSError as e: print(e, file=sys.stderr); return False
def find(Q, name): return next((q for q in Q if q['name'] == name), None)
def tracked():
    Q = [q for q in load() if not q['done']]; return find(Q, CFG['active']) or (Q[0] if Q else None)
def worth(q): return 50 + 10 * len(q['steps'])

class Quests:
    def show_banner(self, title, sub=''):
        b = self.banner = (title[:50], sub[:50]); self.area.queue_draw()
        if self.live: GLib.timeout_add(3500, lambda: (self.banner is b and (setattr(self, 'banner', None), self.area.queue_draw()), False)[1])
    def draw_banner(self, cr, x0, y0, cols):
        if not self.banner: return
        L = [t for t in self.banner if t]; n = max(map(len, L)) + 6; x = x0 + (cols - n) // 2 * self.cw; y = y0 + 9 * self.ch
        cr.set_source_rgb(0, .05, .02); cr.rectangle(x - 6, y - 4, n * self.cw + 12, (len(L) + 2) * self.ch + 8); cr.fill()
        self.text(cr, x, y, '\n'.join(['=' * n] + [t.center(n) for t in L] + ['=' * n]))
    def edit(self, name, fn):
        "reload, change one quest, save: never overwrites edits made in another program"
        Q = load(); q = find(Q, name)
        if q: fn(Q, q)
        if q and not save(Q): self.show_banner('COULD NOT SAVE', 'Disk problem'); return False
        return bool(q)
    def add_xp(self, n):
        a = CFG['xp'] // STEP; CFG['xp'] = max(0, CFG['xp'] + n); save_cfg(); return CFG['xp'] // STEP > a
    def questlog(self, pg=0):
        Q = [q for q in load() if not q['done']]; done = sum(q['done'] for q in load()); per = 10; pages = max(1, -(-len(Q) // per)); pg = max(0, min(pg, pages - 1)); xp = CFG['xp']; act = tracked()
        L = self.head('Quest Log') + [Row(f'Level {xp // STEP + 1}  [' + '#' * (xp % STEP // 10) + '.' * (20 - xp % STEP // 10) + f'] {xp % STEP}/{STEP} XP'), Row()]
        for q in Q[pg*per:(pg+1)*per]:
            n = len(q['steps']); L.append(Row(f'> {"*" if act and q["name"] == act["name"] else " "} {q["name"][:44]:<46}' + (f'{sum(d for d, _ in q["steps"])}/{n}' if n else ''), lambda n=q['name']: self.go(self.quest, n)))
        if not Q: L.append(Row('No active quests.'))
        L += [Row(), Row('> New Quest', lambda: self.ask('Quest name: ', self.new_quest))]
        if done: L.append(Row(f'> Completed Quests ({done})', lambda: self.go(self.finished, 0)))
        if pages > 1: L.append(Row(f'> More Quests (page {pg+1} of {pages})', lambda: self.go(self.questlog, (pg + 1) % pages)))
        return L + self.back()[1:]
    def finished(self, pg):
        Q = [q for q in load() if q['done']]; per = 12; pages = max(1, -(-len(Q) // per)); pg = min(pg, pages - 1)
        L = self.head('Completed Quests') + ([Row('>   ' + q['name'][:50], lambda n=q['name']: self.go(self.quest, n)) for q in Q[pg*per:(pg+1)*per]] or [Row('None yet.')]) + [Row()]
        if pages > 1: L.append(Row(f'> More (page {pg+1} of {pages})', lambda: self.go(self.finished, (pg + 1) % pages)))
        return L + [Row('> Back', lambda: self.go(self.questlog))]
    def new_quest(self, s):
        s = ' '.join(s.split())
        if not s: return
        Q = load(); n, i = s, 2
        while find(Q, n): n = f'{s} ({i})'; i += 1
        if save(Q + [dict(name=n, done=False, steps=[])]): self.go(self.quest, n); sound('good')
        else: self.show_banner('COULD NOT SAVE', 'Disk problem')
    def quest(self, name):
        q = find(load(), name); back = [Row('> Back', lambda: self.go(self.questlog))]
        if not q: return self.head('Quest Log') + [Row('This quest no longer exists.'), Row()] + back
        def flip(i, t):
            def f(Q, q):
                if i < len(q['steps']) and q['steps'][i][1] == t: q['steps'][i][0] = not q['steps'][i][0]
            if self.edit(name, f): sound('good')
            self.redo()
        def add(s):
            s = ' '.join(s.split())
            if s: self.edit(name, lambda Q, q: q['steps'].append([False, s]))
            self.redo()
        def drop(a):
            if a.strip().lower() == 'yes': self.edit(name, lambda Q, q: Q.remove(q)); self.go(self.questlog)
        def track(): CFG['active'] = name; save_cfg(); self.redo()
        L = self.head('Completed' if q['done'] else 'Quest') + [Row(name[:90]), Row()]
        for i, (d, t) in enumerate(q['steps'][:11]): s = f'[{"x" if d else " "}] {t[:52]}'; L.append(Row('  ' + s) if q['done'] else Row('> ' + s, lambda i=i, t=t: flip(i, t)))
        if len(q['steps']) > 11: L.append(Row(f'  and {len(q["steps"]) - 11} more in todo.txt'))
        if q['steps']: L.append(Row())
        if q['done']: L.append(Row('> Reopen Quest', lambda: self.reopen(name)))
        else:
            L.append(Row('> Complete Quest', lambda: self.complete(name)))
            if len(q['steps']) < 11: L.append(Row('> Add Objective', lambda: self.ask('Objective: ', add)))
            t = tracked(); L.append(Row('  Tracked on the main screen') if t and t['name'] == name else Row('> Track This Quest', track))
        return L + [Row('> Delete Quest', lambda: self.ask('Type yes to delete this quest: ', drop))] + back
    def complete(self, name):
        got = []
        def f(Q, q):
            if not q['done']: q['done'] = True; got.append(worth(q))
        if self.edit(name, f) and got:
            up = self.add_xp(got[0]); sound('quest'); self.go(self.questlog); self.show_banner('QUEST COMPLETED', name)
            self.cheer(f'Level {CFG["xp"] // STEP + 1} reached! Upgrades pending.' if up else f'Quest completed. +{got[0]} XP.')
    def reopen(self, name):
        got = []
        def f(Q, q):
            if q['done']: q['done'] = False; got.append(worth(q))
        if self.edit(name, f) and got: self.add_xp(-got[0])
        self.go(self.quest, name)
