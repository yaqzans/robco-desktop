import os, tempfile, extras
from types import SimpleNamespace as N
from gi.repository import Gdk
def run(r, shot):
    t = tempfile.mkdtemp(); extras.save_cfg.__globals__['CONF'] = t + '/sound.json'; extras.CFG.update(xp=0, active='', robot=True, amber=False); extras.PROJ = t + '/P'; extras.TAPES = t + '/T'; extras.TODO = t + '/T/todo.txt'; extras.write(extras.TODO, '')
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
    import quests, robot
    r.go(r.questlog); r.shown = 10**9; click('New Quest'); typ('buy ssd'); key('Return'); assert r.page == r.quest and r.args == ('buy ssd',); click('Add Objective'); typ('find caps'); key('Return'); click('Add Objective'); typ('go shop'); key('Return')
    click('[ ] find caps'); assert extras.read(extras.TODO) == '[ ] buy ssd\n    [x] find caps\n    [ ] go shop\n', extras.read(extras.TODO); shot('quest'); xp = extras.CFG['xp']
    r.new_quest('buy ssd'); assert r.args == ('buy ssd (2)',); click('Track'); assert quests.tracked()['name'] == 'buy ssd (2)'; r.go(r.questlog); shot('questlog')
    r.go(r.quest, 'buy ssd'); r.shown = 10**9; click('Complete'); assert extras.CFG['xp'] == xp + 70 and r.banner and r.queue[0][0] == 'happy'; shot('banner'); r.banner = None; r.go(r.quest, 'buy ssd'); r.shown = 10**9; click('Reopen'); assert extras.CFG['xp'] == xp and not quests.find(quests.load(), 'buy ssd')['done']
    extras.write(extras.TODO, 'plain line\n[x] old task\n[ ] next\n  loose step\n'); assert [(q['name'], q['done'], len(q['steps'])) for q in quests.load()] == [('plain line', False, 0), ('old task', True, 0), ('next', False, 1)]
    r.go(r.quest, 'next'); r.shown = 10**9; click('Delete'); typ('yes'); key('Return'); assert not quests.find(quests.load(), 'next')
    extras.write(extras.TODO, ''.join(f'[ ] task {i}\n' + '    [ ] s\n' * 20 for i in range(35)) + '[x] d\n' * 30); r.go(r.questlog, 3); shot('_'); r.go(r.finished, 2); shot('_'); r.go(r.quest, 'task 3'); shot('_'); extras.write(extras.TODO, '[ ] Learn Linux\n    [x] Install Mint\n    [ ] Build something\n'); extras.CFG.update(xp=0, active='')
    # robot: each event is noticed once
    real = robot.battery, robot.downloads, robot.memory_left; r.queue = []; r.told = {'boot': 9e18, 'night': 9e18}; r.cell = 'discharging'; r.known = {'a'}; robot.memory_left = lambda: .5; robot.battery = lambda: (12, 'discharging'); robot.downloads = lambda: {'a', 'game.zip'}
    r.notice(); r.notice(); assert [m for m, _ in r.queue] == ['alert', 'happy'], r.queue; robot.battery = lambda: (13, 'charging'); r.notice(); assert 'Charger' in r.queue[-1][1]; robot.battery, robot.downloads, robot.memory_left = real
    r.queue = []; r.go(r.main); r.shown = 10**9
    for mood, eyes, text in (('ok', 'o o', robot.CHAT[0]), ('happy', '^ ^', 'Download finished: a-long-file-name-from-the-wasteland.zip'), ('alert', 'O O', 'Power cell at 12%. Connect the charger.')): r.step = 1; r.eyes = eyes; r.say(text, mood); shot('robot_' + mood)
    r.bubble = ''; r.mood = 'ok'; r.eyes = 'o o'; r.step = 0
    r.media = [dict(id='x', name='Spotify', status='Playing', title='Blue Moon', artist='Frank Sinatra')]; r.vis = [abs(12 - i) % 9 for i in range(24)]; r.playing = [0, 'On air']; r.go(r.radio); shot('radio'); r.playing = None
    r.go(r.display); shot('display'); extras.CFG['amber'] = True; r.recolor(); r.go(r.main); shot('amber'); extras.CFG['amber'] = False; r.recolor()
    import cairo
    def pix(**k):
        for a, v in dict(band=None, dark=0, warm=0, blink=False, glitch=0, fold=0, slip=0, ghost=None, ghost_a=.6, trail=[]).items(): setattr(r, a, k.get(a, v))
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1040); r.paint(cairo.Context(s), 1920, 1040); s.flush(); return bytes(s.get_data())
    r.go(r.main); r.shown = 10**9; pix(); ghost = cairo.ImageSurface(cairo.FORMAT_RGB24, 1920, 1040); c = cairo.Context(ghost); c.set_source_surface(r.canvas, 0, 0); c.paint(); r.go(r.files); r.shown = 10**9; base = pix(); at = lambda b, x, y: b[(y * 1920 + x) * 4:(y * 1920 + x) * 4 + 4]
    case = [(x, y) for x in range(0, 1920, 7) for y in list(range(0, 34, 3)) + list(range(976, 1040, 3))] + [(x, y) for x in list(range(0, 52, 3)) + list(range(1870, 1920, 3)) for y in range(0, 1040, 7)]
    for k in (dict(dark=4), dict(warm=14), dict(glitch=4), dict(fold=4), dict(fold=9), dict(slip=1), dict(slip=.5), dict(slip=.2), dict(ghost=ghost), dict(trail=[[150, 300, 400, 5]]), dict(band=60.0), dict(band=500.0), dict(band=860.0)):
        b = pix(**k); assert b != base, k; bad = [p for p in case if at(b, *p) != at(base, *p)]; assert not bad, (k, bad[:3])
    r.windows = [(1, 'Claude Code'), (2, 'Brave')]; r.go(r.main); shot('main2'); r.glitch = 4; shot('glitch'); r.glitch = 0; r.windows = []
    # mouse mapping must undo the curve everywhere, including corners
    def fwd(x, y, w=1920, h=1040): k = r.__class__.warp.__globals__['CURVE']; cx, cy = w / 2, h / 2; x2 = cx + (x - cx) * (1 - k * ((y - cy) / cy) ** 2); return x2, cy + (y - cy) * (1 - k * ((x2 - cx) / cx) ** 2)
    for x in range(100, 1850, 50):
        for y in range(60, 980, 40): u = r.unwarp(*fwd(x, y), 1920, 1040); assert abs(u[0] - x) < .01 and abs(u[1] - y) < .01
    r.go(r.main); r.shown = 10**9; pix()
    for i, h in enumerate(r.hits):
        for x, y, t, wd in h[0]: px, py = fwd(x + 8, y + 16); assert r.at(N(x=px, y=py)) == i
    # knobs and switch
    got = []; extras.out = lambda *a: got.append(a) or ''; extras.set_bright = lambda p: got.append(('bright', p)); r.vol, r.lit = 50, 50; old = extras.bright; extras.bright = lambda: 60
    P = lambda x, y=1011, **k: N(x=x, y=y, button=1, type=Gdk.EventType.BUTTON_PRESS, **k)
    r.on_click(None, P(1190)); assert r.vol == 60; r.on_click(None, P(1170)); assert r.vol == 50; r.on_click(None, P(1410)); assert ('bright', 60) in got
    r.on_scroll(None, P(1180, direction=Gdk.ScrollDirection.UP)); assert r.vol == 55; r.on_click(None, P(1694)); assert r.page == r.power; extras.bright = old
    # every entry must stay on the glass at common screen sizes
    for w, h in ((1366, 728), (1600, 860), (1920, 1040), (2560, 1400)):
        for pg, a in ((r.main, ()), (r.programs, (0,)), (r.sounds, ()), (r.display, ()), (r.questlog, ()), (r.quest, ('Learn Linux',))):
            r.go(pg, *a); r.shown = 10**9; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); r.paint(cairo.Context(s), w, h)
            for seg in r.hits:
                for x, y, t, wd in seg[0]: assert x > 88 * w / 1920 and x + (wd or 0) < w * (1 - 88 / 1920) and y + r.ch < h * (1 - 98 / 1040), (w, h, seg[2])
    r.go(r.files); r.shown = 10**9
    # a partial redraw must look exactly like a full one
    full = pix(); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1040); r.paint(cairo.Context(s), 1920, 1040)
    for box in ((100, 60, 300, 90), (1500, 620, 380, 240), (0, 900, 500, 140), (701, 333, 57, 61)): c = cairo.Context(s); c.rectangle(*box); c.clip(); r.paint(c, 1920, 1040)
    s.flush(); got = bytes(s.get_data()); df = [(abs(a - b), i) for i, (a, b) in enumerate(zip(got, full)) if a != b]; worst = max(df, default=(0, 0)); print(f'partial redraw: {len(df)} bytes differ, by at most {worst[0]} of 255'); assert worst[0] <= 6, (worst[0], worst[1] // 4 % 1920, worst[1] // 4 // 1920)
    pix(); print('effects stay on the glass; extras ok')
