import os, tempfile, time, extras
from types import SimpleNamespace as N
from gi.repository import Gdk
def run(r, shot):
    t = tempfile.mkdtemp(); extras.save_cfg.__globals__['CONF'] = t + '/sound.json'; extras.CFG.update(xp=0, active='', notices=True, amber=False); extras.PROJ = t + '/P'; extras.TAPES = t + '/T'; extras.TODO = t + '/T/todo.txt'; extras.write(extras.TODO, '')
    extras.apps = lambda: [('Brave', None), ('Calculator', None), ('Files', None)]
    def key(k): r.on_key(None, N(keyval=Gdk.keyval_from_name(k), state=0)); r.shown = 10**9
    def typ(s): [key({' ': 'space', '.': 'period'}.get(c, c)) for c in s]
    def click(label):
        shot('_'); i = next(i for i, h in enumerate(r.hits) if h[2].startswith('> ' + label)); r.hits[i][1](); r.shown = 10**9
    r.go(r.main); r.shown = 10**9; typ('brav'); assert r.page == r.search and r.query == 'brav'; shot('search'); assert 'Brave' in r.hits[0][2], r.hits[0][2]
    key('BackSpace'); assert r.query == 'bra'; key('Escape'); assert r.page == r.main
    r.go(r.projects); r.shown = 10**9; click('New Project'); typ('my app'); key('Return'); r.info.clear(); assert r.page == r.project and os.path.isdir(extras.PROJ + '/my-app/.git'); open(extras.PROJ + '/my-app/a', 'w').close(); r.redo(); shot('project'); r.go(r.projects); shot('projects'); assert '1 unsaved' in r.gits['my-app'], r.gits
    r.go(r.tapes); r.shown = 10**9; click('Record'); typ('log one'); key('Return'); assert r.page == r.editor; typ('hello world'); key('Return'); typ('x' * 205); [key('Left') for _ in range(5)]; key('Up'); key('Home'); key('BackSpace'); key('End'); shot('editor'); xs = [h[0][0] for h in r.hits]; assert all(a[0] + a[3] <= b[0] for a, b in zip(xs, xs[1:]))
    want = 'hello world\n' + 'x' * 205; got = r.tape[1]; assert len(got) == len(want) - 1, (len(got), len(want)); key('Escape'); assert extras.read(extras.TAPES + '/log one.txt') == got; shot('tapes')
    import quests, notices
    r.go(r.questlog); r.shown = 10**9; click('New Quest'); typ('buy ssd'); key('Return'); assert r.page == r.quest and r.args == ('buy ssd',); click('Add Objective'); typ('find caps'); key('Return'); click('Add Objective'); typ('go shop'); key('Return')
    click('[ ] find caps'); assert extras.read(extras.TODO) == '[ ] buy ssd\n    [x] find caps\n    [ ] go shop\n', extras.read(extras.TODO); shot('quest'); xp = extras.CFG['xp']
    r.new_quest('buy ssd'); assert r.args == ('buy ssd (2)',); click('Track'); assert quests.tracked()['name'] == 'buy ssd (2)'; r.go(r.questlog); shot('questlog')
    r.go(r.quest, 'buy ssd'); r.shown = 10**9; click('Complete'); assert extras.CFG['xp'] == xp + 70 and r.banner and '+70 XP' in r.queue[-1][0]; shot('banner'); r.banner = None; r.go(r.quest, 'buy ssd'); r.shown = 10**9; click('Reopen'); assert extras.CFG['xp'] == xp and not quests.find(quests.load(), 'buy ssd')['done']
    extras.write(extras.TODO, 'plain line\n[x] old task\n[ ] next\n  loose step\n'); assert [(q['name'], q['done'], len(q['steps'])) for q in quests.load()] == [('plain line', False, 0), ('old task', True, 0), ('next', False, 1)]
    r.go(r.quest, 'next'); r.shown = 10**9; click('Delete'); typ('yes'); key('Return'); assert not quests.find(quests.load(), 'next')
    extras.write(extras.TODO, ''.join(f'[ ] task {i}\n' + '    [ ] s\n' * 20 for i in range(35)) + '[x] d\n' * 30); r.go(r.questlog, 3); shot('_'); r.go(r.finished, 2); shot('_'); r.go(r.quest, 'task 3'); shot('_'); extras.write(extras.TODO, '[ ] Learn Linux\n    [x] Install Mint\n    [ ] Build something\n'); extras.CFG.update(xp=0, active='')
    # system messages: each event is noticed once
    real = notices.battery, notices.downloads, notices.memory_left; r.queue = []; r.told = {'boot': 9e18}; r.cell = 'discharging'; r.known = {'a'}; notices.memory_left = lambda: .5; notices.battery = lambda: (12, 'discharging'); notices.downloads = lambda: {'a', 'game.zip'}
    r.notice(); r.notice(); assert [m[2] for m in r.queue] == [True, False], r.queue; notices.battery = lambda: (13, 'charging'); r.notice(); assert 'Charger' in r.queue[-1][0]; notices.battery, notices.downloads, notices.memory_left = real
    did = []; r.queue = []; r.go(r.main); r.shown = 10**9; r.msg = ('Download finished: a-file.zip. Click here to open.', lambda: did.append(1), False, 9); r.typed = 99; shot('message')
    px, py = r.x0 + 200, r.cur[1] + 16; k = r.__class__.warp.__globals__['CURVE']; mx = 960 + (px - 960) * (1 - k * ((py - 520) / 520) ** 2); e = N(x=mx, y=520 + (py - 520) * (1 - k * ((mx - 960) / 960) ** 2)); assert r.at(e) is None and r.press_notice(e) and did == [1] and not r.msg and not r.press_notice(e)
    # sums, timers and web search in the search box
    for q, a in (('12*7', '84'), ('(2+3)^2', '25'), ('10/4', '2.5'), ('-3 + 1', '-2'), ('1/0', None), ('9^9^9', None), ('2024', None), ('()', None), ('1.2.3+1', None), ('5+', None), ('((((1', None)): assert extras.calc(q) == a, (q, extras.calc(q))
    for q, a in (('timer 10 tea', (600, 'tea')), ('timer 90s', (90, '')), ('timer 2 hours nap', (7200, 'nap')), ('timer 5 stew', (300, 'stew')), ('timer 0', None), ('timer', None), ('timers 5', None)): assert notices.parse_timer(q) == a, (q, notices.parse_timer(q))
    r.set_query('12*7'); shot('_'); assert '84' in r.hits[0][2] and 'Search the web' in r.hits[-1][2], r.hits
    r.set_query('claude'); assert any('Claude Code' in h[2] for h in r.hits + [(0, 0, x.text) for x in r.rows]); assert not any('Claude Code' in x.text for x in r.main())
    r.set_query('timer 10 tea'); r.shown = 10**9; click('Start timer'); assert r.page == r.main and len(r.timers) == 1; shot('timer'); r.timers[0] = (0, 'tea'); r.queue = []; pop = []; real = notices.spawn; notices.spawn = lambda *a: pop.append(a); assert not r.run_timers() and 'tea' in r.queue[0][0] and pop[0][0] == 'notify-send'; notices.spawn = real   # no real popup; r.queue = []
    # hacking levels
    for i, (n, xp, w) in enumerate(r.newgame.__func__.__globals__['LEVELS']):
        w = w.split(); assert len(set(map(len, w))) == 1 and len(set(w)) == len(w) >= 10, n
        for _ in range(20):
            r.newgame(i); assert len(r.g['pos']) == 10 and all(''.join(r.g['mem'][p:p+len(v)]) == v and p % 40 + len(v) <= 40 for p, v in r.g['pos'].items())
        [r.trick(a, b) for a, b in r.groups()[:3]]; x = extras.CFG['xp']; shot('_'); r.guess(r.g['answer']); assert extras.CFG['xp'] == x + xp; r.redo(); shot('hack' + str(i))
    r.go(r.levels); shot('levels'); extras.CFG['xp'] = 0; r.queue = []; r.level = 1
    r.media = [dict(id='x', name='Spotify', status='Playing', title='Blue Moon', artist='Frank Sinatra')]; r.vis = [abs(12 - i) % 9 for i in range(24)]; r.playing = [0, 'On air']; r.go(r.radio); shot('radio'); r.playing = None
    r.go(r.display); shot('display'); extras.CFG['amber'] = True; r.recolor(); r.go(r.main); shot('amber'); extras.CFG['amber'] = False; r.recolor()
    import cairo
    LIB = r.__class__.warp.__globals__['LIB']; print('fast drawing:', bool(LIB))
    def pix(**k):
        for a, v in dict(band=None, dark=0, warm=0, blink=False, glitch=0, fold=0, slip=0, fx=None, garble=0, ghost=None, ghost_a=.6, trail=[]).items(): setattr(r, a, k.get(a, v))
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1040); r.paint(cairo.Context(s), 1920, 1040); s.flush(); return bytes(s.get_data())
    r.go(r.main); r.shown = 10**9; pix(); ghost = cairo.ImageSurface(cairo.FORMAT_RGB24, 1920, 1040); c = cairo.Context(ghost); c.set_source_surface(r.canvas, 0, 0); c.paint(); r.go(r.files); r.shown = 10**9; base = pix(); at = lambda b, x, y: b[(y * 1920 + x) * 4:(y * 1920 + x) * 4 + 4]
    case = [(x, y) for x in range(0, 1920, 7) for y in list(range(0, 34, 3)) + list(range(976, 1040, 3))] + [(x, y) for x in list(range(0, 52, 3)) + list(range(1870, 1920, 3)) for y in range(0, 1040, 7)]
    for k in (dict(dark=4), dict(warm=14), dict(glitch=4), dict(fold=4), dict(fold=9), dict(slip=1), dict(slip=.5), dict(slip=.2), dict(ghost=ghost), dict(trail=[[150, 300, 400, 5]]), *[dict(fx=(f, time.time() - d * .45, d, .3)) for f, (d, _) in r.FAULTS.items() if f != 'garble' and (LIB or f in ('wobble', 'tear'))], dict(garble=.1), dict(band=60.0), dict(band=500.0), dict(band=860.0)):
        b = pix(**k); assert b != base, k; bad = [p for p in case if at(b, *p) != at(base, *p)]; assert not bad, (k, bad[:3])
    if LIB:   # the fast and the slow way must draw the same picture
        r.__class__.warp.__globals__['LIB'] = None; slow = pix(); r.__class__.warp.__globals__['LIB'] = LIB; d = [abs(a - b) for a, b in zip(base[1::4], slow[1::4])]; print(f'fast and slow differ by {sum(d) / len(d):.2f} of 255 on average'); assert sum(d) / len(d) < 1.5
    for f, (d, _) in r.FAULTS.items(): r.fx = (f, time.time() - d * .45, d, .3); r.garble = .1 if f == 'garble' else 0; shot('fault_' + f)
    r.fx = None; r.garble = 0
    r.windows = [(1, 'Claude Code'), (2, 'Brave')]; r.go(r.main); shot('main2'); r.glitch = 4; shot('glitch'); r.glitch = 0; r.windows = []
    # mouse mapping must undo the curve everywhere, including corners
    def fwd(x, y, w=1920, h=1040): k = r.__class__.warp.__globals__['CURVE']; cx, cy = w / 2, h / 2; x2 = cx + (x - cx) * (1 - k * ((y - cy) / cy) ** 2); return x2, cy + (y - cy) * (1 - k * ((x2 - cx) / cx) ** 2)
    for x in range(100, 1850, 50):
        for y in range(60, 980, 40): u = r.unwarp(*fwd(x, y), 1920, 1040); assert abs(u[0] - x) < .01 and abs(u[1] - y) < .01
    r.go(r.main); r.shown = 10**9; pix()
    for i, h in enumerate(r.hits):
        for x, y, t, wd in h[0]: px, py = fwd(x + 8, y + 16); assert r.at(N(x=px, y=py)) == i
    # knobs and switch
    lv = [0]; real_read = extras.read; sb = []; was = extras.BL, extras._b, extras.out; extras.BL, extras._b = '/x/', ['x']; extras.read = lambda p: '7500' if 'max' in p else str(lv[0]); extras.out = lambda *a: sb.append(int(a[-1])) or ''
    for p in range(101): extras.set_bright(p); lv[0] = sb[-1]; assert extras.bright() == p, (p, extras.bright())
    assert sb == sorted(sb) and sb[0] == 225 and sb[-1] == 7500; extras.read = real_read; extras.BL, extras._b, extras.out = was
    got = []; extras.out = lambda *a: got.append(a) or ''; extras.set_bright = lambda p: got.append(('bright', p)); r.vol, r.lit = 50, 50; B1 = Gdk.ModifierType.BUTTON1_MASK
    P = lambda x, y=1011, **k: N(**{**dict(x=x, y=y, button=1, state=B1, type=Gdk.EventType.BUTTON_PRESS), **k})
    def tap(x): r.on_click(None, P(x)); r.on_release(None, P(x)); assert not r.drag
    tap(1152); assert r.vol == 55; tap(1132); assert r.vol == 50; tap(1332); assert ('bright', 55) in got
    r.on_click(None, P(1142)); r.on_move(None, P(1142, 951)); assert r.vol == 75; r.on_move(None, P(1262, 600)); assert r.vol == 100; r.on_move(None, P(1142, 1011)); assert r.vol == 50; r.on_move(None, P(1022, 1030)); assert r.vol == 0; shot('readout'); r.on_release(None, P(1022, 1030)); assert not r.drag
    r.on_click(None, P(1142)); r.on_move(None, P(1162, state=0)); assert not r.drag   # button let go outside the window
    r.vol = 50; r.on_scroll(None, P(1142, direction=Gdk.ScrollDirection.UP)); assert r.vol == 54; r.on_scroll(None, P(1142, direction=Gdk.ScrollDirection.SMOOTH, get_scroll_deltas=lambda: (True, 0, .25))); assert r.vol == 53
    r.on_click(None, P(1694)); assert r.page == r.power_page; r.readout = None; r.vol = r.lit = 50; r.needle = dict(volume=50, bright=50)
    # every part of the deck does its job
    did = []; ex = extras.__dict__; keep = ex['spawn']; ex['spawn'] = r.open_claude.__func__.__globals__['spawn'] = lambda *a, **k: did.append(a); r.browser = lambda: did.append(('web',)); r.tune = lambda i: (did.append(('tune', i)), setattr(r, 'playing', [i, 'On air']))
    press = lambda x, y=1011: (r.on_click(None, P(x, y)), r.on_release(None, P(x, y)))
    press(284); assert did[-1] in (('claude-desktop',), ('xdg-open', 'https://claude.ai')); press(384); assert did[-1] == ('web',); press(484); assert r.page == r.files; press(584); assert r.page == r.radio; press(146); assert r.page == r.status
    r.go(r.main); press(830); assert did[-1] == ('tune', 0) and r.playing; r.lamps = [True, False, True]; r.tube = .8; r.over = 'key1'; r.down = 'key0'; shot('deck'); r.down = r.over = None; r.lamps = [False] * 3; press(830); assert not r.playing
    press(1467); assert extras.CFG['amber']; shot('deck_amber'); press(1467); assert not extras.CFG['amber']; shot('_'); press(1566); assert did[-1] == ('cinnamon-screensaver-command', '--lock'); r.queue = []; [press(x, y) for x, y in ((20, 20), (1905, 500), (1808, 1011), (900, 20), (30, 970))]; assert 'Percussive' in r.queue[-1][0]; r.queue = []
    assert all(r.control_at(P(x, y)) is None for x in range(140, 1790, 55) for y in range(70, 940, 40)); ex['spawn'] = r.open_claude.__func__.__globals__['spawn'] = keep; del r.browser, r.tune
    keep = ex['read']; fake = {'/proc/diskstats': '   8  0 sda 1 0 100 0 1 0 50 0\n', '/proc/net/dev': 'a\nb\n lo: 5 0 0 0 0 0 0 0 5\n wlan0: 10 0 0 0 0 0 0 0 20\n'}; ex['read'] = lambda p: fake.get(p, ''); cov = r.covered; r.covered = lambda: False; r.run_lamps(); r.run_lamps(); assert r.lamps[:2] == [False, False]
    fake['/proc/diskstats'] = fake['/proc/diskstats'].replace('100', '180'); r.run_lamps(); assert r.lamps[:2] == [True, False]; r.run_lamps(); fake['/proc/net/dev'] = fake['/proc/net/dev'].replace(' 20', ' 90'); r.run_lamps(); assert r.lamps[:2] == [False, True]; ex['read'] = keep; r.covered = cov; r.lamps = [False] * 3
    # every entry must stay on the glass at common screen sizes
    for w, h in ((1366, 728), (1600, 860), (1920, 1040), (2560, 1400)):
        for pg, a in ((r.main, ()), (r.programs, (0,)), (r.sounds, ()), (r.display, ()), (r.levels, ()), (r.questlog, ()), (r.quest, ('Learn Linux',))):
            r.go(pg, *a); r.shown = 10**9; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); r.paint(cairo.Context(s), w, h)
            for seg in r.hits:
                for x, y, t, wd in seg[0]: assert x > 88 * w / 1920 and x + (wd or 0) < w * (1 - 88 / 1920) and y + r.ch < h * (1 - 98 / 1040), (w, h, seg[2])
    r.go(r.files); r.shown = 10**9
    # a partial redraw must look exactly like a full one
    full = pix(); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1040); r.paint(cairo.Context(s), 1920, 1040)
    for box in ((100, 60, 300, 90), (1500, 620, 380, 240), (0, 900, 500, 140), (701, 333, 57, 61), (1110, 980, 80, 60)): c = cairo.Context(s); c.rectangle(*box); c.clip(); r.paint(c, 1920, 1040)
    s.flush(); got = bytes(s.get_data()); df = [(abs(a - b), i) for i, (a, b) in enumerate(zip(got, full)) if a != b]; worst = max(df, default=(0, 0)); print(f'partial redraw: {len(df)} bytes differ, by at most {worst[0]} of 255'); assert worst[0] <= 6, (worst[0], worst[1] // 4 % 1920, worst[1] // 4 // 1920)
    pix(); print('effects stay on the glass; extras ok')
