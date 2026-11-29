"""A Fruit Fly Brain Pilots a Drone — word-synced compositor. 1080x1920 @24fps.

Genuine FlyDrones browser recordings (captures/frames/*) composited with
drawn fly + neural-network illustration. Every beat keyed to strict
word-level alignment (alignment-body.json, 68/68). No kicker labels.
"""
import json, math, random, sys
from pathlib import Path
import av
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = Path(__file__).resolve().parent
FB = Path('/home/user/yt-tts/reels-studio/graphics/templates/_base/fonts')
FRAMES = D / 'captures' / 'frames'
W, H, FPS = 1080, 1920, 24
WHITE = (238, 245, 252); PEACH = (255, 178, 132); TEAL = (94, 224, 200); GREY = (148, 168, 188)
GREEN = (57, 255, 136); CYAN = (76, 201, 240); GOLD = (255, 205, 102); RED = (255, 110, 110)
VIOLET = (178, 152, 255)
PANEL = (13, 22, 34); PANEL2 = (18, 34, 50); EDGE = (52, 96, 118); DIM = (100, 122, 144)

def ANTON(s): return ImageFont.truetype(str(FB / 'Anton.ttf'), s)
def INTER(s, b=False): return ImageFont.truetype(str(FB / 'Inter.ttf'), s)
def MONO(s): return ImageFont.truetype(str(FB / 'JetBrainsMono.ttf'), s)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eob(x):
    x = clamp(x); c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, p): return a + (b - a) * p

_bg = None
def bg_img():
    global _bg
    if _bg is not None: return _bg.copy()
    im = Image.new('RGB', (W, H), (6, 12, 20))
    px = im.load()
    for y in range(H):
        p = y / H
        c = tuple(int(lerp(a, b, p)) for a, b in zip((7, 14, 24), (10, 20, 32)))
        for x in range(0, W, 4): px[x, y] = c
    im = im.resize((W, H))
    dr = ImageDraw.Draw(im, 'RGBA')
    for gx in range(60, W, 120):
        dr.line([(gx, 0), (gx - 300, H)], fill=(60, 140, 120, 12), width=1)
    for gy in range(200, H, 240):
        dr.line([(0, gy), (W, gy - 120)], fill=(60, 140, 120, 9), width=1)
    _bg = im
    return im.copy()

def rr(dr, box, r, fill=None, outline=None, w=1):
    if box[2] - box[0] < 2 or box[3] - box[1] < 2: return
    dr.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=w)

def text(dr, xy, s, font, fill):
    dr.text(xy, s, font=font, fill=fill)

def headline(dr, lines, y=104, size=82):
    yy = y
    for ln, acc in lines:
        x = 70
        for wd in ln.split(' '):
            clean = wd.replace('*', '')
            key = clean.strip('?.!,')
            col = acc.get(key, acc.get(clean, WHITE)) if isinstance(acc, dict) else WHITE
            text(dr, (x, yy), clean, ANTON(size), col)
            x += dr.textlength(clean + ' ', font=ANTON(size))
        yy += int(size * 1.14)
    return yy

def chip(dr, x, y, s, col=TEAL, fs=21):
    wdt = dr.textlength(s, font=INTER(fs, True)) + 30
    rr(dr, (x, y, x + wdt, y + 44), 22, (7, 24, 28), outline=col, w=2)
    text(dr, (x + 15, y + 9), s, INTER(fs, True), col)
    return wdt

def pill_label(dr, x, y, s, col):
    wdt = dr.textlength(s, font=MONO(20)) + 26
    rr(dr, (x, y, x + wdt, y + 40), 10, (4, 10, 16, 235), outline=col, w=2)
    text(dr, (x + 13, y + 8), s, MONO(20), col)
    return wdt

# ---------------- genuine footage ----------------
class Clip:
    def __init__(self, name):
        self.files = sorted((FRAMES / name).glob('*.jpg'))
        self.cache = {}
    def get(self, t, rate=1.0):
        if not self.files: return None
        idx = min(len(self.files) - 1, max(0, int(t * FPS * rate)))
        if idx not in self.cache:
            if len(self.cache) > 8: self.cache.clear()
            self.cache[idx] = Image.open(self.files[idx]).convert('RGB')
        return self.cache[idx]

CLIPS = {n: Clip(n) for n in ['s2', 'eyes', 'brain', 'motor', 'move', 'swat', 'escape', 'steer', 'live', 'band']}

def paste_cover(dr_im, clip_img, box):
    """Paste clip_img center-cover into box (x0,y0,x1,y1) with rounded mask."""
    x0, y0, x1, y1 = [int(v) for v in box]
    tw, th = x1 - x0, y1 - y0
    if tw < 4 or th < 4: return
    iw, ih = clip_img.size
    sc = max(tw / iw, th / ih)
    nw, nh = int(iw * sc + 0.5), int(ih * sc + 0.5)
    im = clip_img.resize((nw, nh))
    ox, oy = (nw - tw) // 2, (nh - th) // 2
    im = im.crop((ox, oy, ox + tw, oy + th))
    mask = Image.new('L', (tw, th), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, tw, th), radius=22, fill=255)
    dr_im.paste(im, (x0, y0), mask)
    d2 = ImageDraw.Draw(dr_im, 'RGBA')
    d2.rounded_rectangle((x0, y0, x1, y1), radius=22, outline=EDGE, width=3)

def chrome_bar(dr, x, y, wdt, url='spikecalls.github.io/FlyDrones', live_on=True, url_hi=False):
    rr(dr, (x, y, x + wdt, y + 56), 14, PANEL2, outline=EDGE, w=2)
    for i, c in enumerate(((255, 110, 110), (255, 205, 102), (96, 232, 168))):
        dr.ellipse((x + 18 + i * 30, y + 20, x + 34 + i * 30, y + 36), fill=c)
    ux = x + 128
    rr(dr, (ux, y + 10, x + wdt - 118, y + 46), 10, (16, 44, 40) if url_hi else (10, 22, 34), outline=TEAL if url_hi else EDGE, w=2)
    text(dr, (ux + 14, y + 17), '🔒 ' + url, MONO(20), TEAL if url_hi else GREY)
    if live_on:
        rr(dr, (x + wdt - 104, y + 10, x + wdt - 14, y + 46), 10, (30, 16, 16), outline=RED, w=2)
        text(dr, (x + wdt - 88, y + 17), '● LIVE', MONO(20), RED)

# ---------------- drawn fly + network ----------------
def _wing_poly(cx, cy, s, length, lift, flap, phase=0.0):
    """Teardrop wing rooted exactly on the thorax; pointed tip, arched span."""
    rx, ry = cx - 34 * s, cy - 30 * s           # root: top of thorax
    tx, ty = rx + length * s, ry - (lift + flap * 46) * s   # tip
    pts_top, pts_bot = [], []
    for i in range(15):
        u = i / 14
        x = rx + (tx - rx) * u
        yc = ry + (ty - ry) * u - math.sin(u * math.pi) * 22 * s   # gentle arch
        wdt = (58 * s) * (u ** 0.45) * ((1 - u) ** 0.85) * 1.55    # 0 at root and tip, full mid-span
        pts_top.append((x, yc - wdt))
        pts_bot.append((x, yc + wdt * 0.60))
    return pts_top + pts_bot[::-1], (rx, ry), (tx, ty)

def draw_fly(im, cx, cy, s, t, glow=1.0):
    """Stylised fruit fly: red facet eyes, striped abdomen, attached wings."""
    flap = math.sin(t * 26) * 0.5 + math.sin(t * 41) * 0.18
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    # far wing first (darker, slightly higher), then near wing — both rooted on the thorax
    for length, lift, alpha, ph in [(252, 178, 52, 0.9), (286, 138, 78, 0.0)]:
        poly, root, tip = _wing_poly(cx, cy, s, length, lift, flap * (0.82 if ph else 1.0), ph)
        od.polygon(poly, fill=(205, 230, 240, alpha), outline=(205, 230, 240, 150))
        od.line((root, tip), fill=(215, 238, 245, 120), width=max(1, int(2.2 * s)))
        mx = (root[0] + tip[0]) / 2; my = (root[1] + tip[1]) / 2 - 16 * s
        od.line((root, (mx, my)), fill=(215, 238, 245, 70), width=max(1, int(1.6 * s)))
    im.paste(Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'), (0, 0))
    dr = ImageDraw.Draw(im, 'RGBA')
    # wing root cap: a small thorax shoulder the wings visibly grow out of
    dr.ellipse((cx - 52 * s, cy - 46 * s, cx - 6 * s, cy - 8 * s), fill=(122, 104, 58), outline=(190, 164, 100), width=max(1, int(2 * s)))

    # abdomen (striped)
    dr.ellipse((cx - 52 * s, cy - 10 * s, cx + 190 * s, cy + 92 * s), fill=(96, 82, 46), outline=(170, 146, 88), width=max(1, int(2 * s)))
    for i in range(4):
        bx = cx + (30 + i * 42) * s
        dr.line((bx, cy + 2 * s, bx - 6 * s, cy + 80 * s), fill=(16, 14, 10), width=max(1, int(9 * s)))
    # thorax
    dr.ellipse((cx - 95 * s, cy - 34 * s, cx + 10 * s, cy + 66 * s), fill=(122, 104, 58), outline=(190, 164, 100), width=max(1, int(2 * s)))
    # head + red compound eyes
    dr.ellipse((cx - 150 * s, cy - 52 * s, cx - 82 * s, cy + 30 * s), fill=(110, 92, 52))
    for ex in (-132, -104):
        r = 26 * s
        exx, eyy = cx + ex * s, cy - 14 * s
        dr.ellipse((exx - r, eyy - r, exx + r, eyy + r), fill=(168, 34, 34), outline=(230, 90, 80), width=max(1, int(2 * s)))
        for fx in range(-2, 3):
            for fy in range(-2, 3):
                if fx * fx + fy * fy <= 5:
                    dr.ellipse((exx + fx * 9 * s - 2.5 * s, eyy + fy * 9 * s - 2.5 * s, exx + fx * 9 * s + 2.5 * s, eyy + fy * 9 * s + 2.5 * s),
                               fill=(255, 120, 110) if (fx + fy) % 2 else (120, 22, 22))
        if glow > 0:
            dr.ellipse((exx - r * 1.5, eyy - r * 1.5, exx + r * 1.5, eyy + r * 1.5), outline=(255, 90, 80, int(70 * glow)), width=2)
    # antennae + legs
    for sgn in (-1, 1):
        dr.line((cx - 138 * s, cy - 44 * s, cx - (138 + 34 * sgn) * s if False else cx - 160 * s, cy - 84 * s), fill=(140, 118, 70), width=max(1, int(3 * s)))
    for i, lx in enumerate((-70, -30, 20)):
        for sgn in (-1, 1):
            dr.line((cx + lx * s, cy + 56 * s, cx + (lx - 16) * s, cy + 108 * s), fill=(90, 76, 44), width=max(1, int(4 * s)))

_rng = random.Random(7)
NODES = []
for _ in range(52):
    a = _rng.uniform(0, 6.283); rad = math.sqrt(_rng.uniform(0, 1))
    NODES.append((math.cos(a) * rad, math.sin(a) * rad * 0.78, _rng.uniform(0, 6.28)))
EDGES = []
for i, (x1, y1, _) in enumerate(NODES):
    ds = sorted((( (x1-x2)**2 + (y1-y2)**2, j) for j, (x2, y2, _) in enumerate(NODES) if j != i))[:3]
    for d, j in ds:
        if d < 0.16 and (j, i) not in EDGES: EDGES.append((i, j))

def draw_network(dr, cx, cy, R, t, intensity=1.0):
    pts = [(cx + x * R, cy + y * R) for x, y, _ in NODES]
    for i, j in EDGES:
        dr.line((pts[i], pts[j]), fill=(52, 110, 100), width=2)
    # travelling signals
    for k, (i, j) in enumerate(EDGES):
        p = (t * (0.35 + (k % 5) * 0.11) + (k * 0.37) % 1) % 1
        x = lerp(pts[i][0], pts[j][0], p); y = lerp(pts[i][1], pts[j][1], p)
        col = GREEN if k % 3 else CYAN
        r = 5 + 2 * math.sin(t * 6 + k)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=col)
    for n, (x, y, ph) in enumerate(NODES):
        px, py = pts[n]
        fire = 0.5 + 0.5 * math.sin(t * 3.2 + ph)
        r = (5 + 5 * fire) * intensity
        col = (180, 255, 220) if fire > 0.86 else (94, 224, 200)
        if fire > 0.93:
            dr.ellipse((px - r * 2.2, py - r * 2.2, px + r * 2.2, py + r * 2.2), outline=(57, 255, 136, 140), width=2)
        dr.ellipse((px - r, py - r, px + r, py + r), fill=col)

def draw_drone_icon(dr, cx, cy, s, t):
    bob = math.sin(t * 2.4) * 8 * s
    cy += bob
    for dx, dy in [(-120, -34), (120, -34), (-120, 40), (120, 40)]:
        dr.line((cx, cy, cx + dx * s, cy + dy * s), fill=(120, 150, 180), width=max(2, int(7 * s)))
        wdt = (52 + 8 * math.sin(t * 40 + dx)) * s
        dr.ellipse((cx + dx * s - wdt, cy + dy * s - 7 * s, cx + dx * s + wdt, cy + dy * s + 7 * s), outline=CYAN, width=max(2, int(4 * s)))
    rr(dr, (cx - 74 * s, cy - 26 * s, cx + 74 * s, cy + 30 * s), int(16 * s), (30, 60, 110), outline=CYAN, w=max(2, int(3 * s)))
    dr.ellipse((cx - 16 * s, cy - 6 * s, cx + 16 * s, cy + 16 * s), fill=GREEN)

# ---------------- captions ----------------
class Ctx:
    def __init__(self, words, bounds, trig):
        self.words = words; self.bounds = bounds; self.trig = trig

def caption(dr, ctx, t):
    ws = ctx.words
    idx = None
    for i, w in enumerate(ws):
        if w['start'] <= t <= w['end'] + 0.12: idx = i; break
    if idx is None:
        prev = [i for i, w in enumerate(ws) if w['end'] < t]
        if not prev or t - ws[prev[-1]]['end'] > 0.45: return
        idx = prev[-1]
    g = idx // 4 * 4
    chunk = ws[g:g + 4]
    words = [w['disp'].upper() for w in chunk]
    f = ANTON(52)
    widths = [dr.textlength(wd + ' ', font=f) for wd in words]
    total = sum(widths) - 22
    x0 = (W - total) / 2 - 30; y0 = 1668
    rr(dr, (x0, y0, x0 + total + 60, y0 + 92), 18, (4, 10, 16, 235))
    x = x0 + 30
    for j, wd in enumerate(words):
        col = PEACH if g + j == idx else WHITE
        text(dr, (x, y0 + 16), wd, f, col)
        x += widths[j]

def card_in(t, t0, dur=0.35):
    return eob(clamp((t - t0) / dur))

# ---------------- scenes ----------------
def s1(ctx, t, dur):
    im = bg_img(); dr = ImageDraw.Draw(im, 'RGBA')
    B = ctx.bounds[0][0]
    p_pilot = clamp((t - (ctx.trig['pilot'] - B)) / 0.5)
    p_drone = clamp((t - (ctx.trig['drone1'] - B)) / 0.45)
    draw_network(dr, 540, 940, 430, t, intensity=0.5 + 0.5 * p_pilot)
    fly_y = lerp(1000, 860, eo(p_pilot)); fly_s = lerp(1.9, 1.62, eo(p_pilot))
    # cinematic glow behind fly
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((540 - 330, fly_y - 300, 540 + 330, fly_y + 300), fill=(40, 120, 90, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    im.paste(Image.alpha_composite(im.convert('RGBA'), glow).convert('RGB'), (0, 0))
    dr = ImageDraw.Draw(im, 'RGBA')
    draw_fly(im, 520, fly_y, fly_s, t, glow=1.0)
    if p_drone > 0:
        draw_drone_icon(dr, 540, lerp(1560, 1400, eo(p_drone)), 0.9, t)
    headline(dr, [('WHAT IF A *FRUIT* *FLY*', {'FRUIT': GREEN, 'FLY': GREEN}), ('COULD PILOT A *DRONE?*', {'DRONE?': CYAN})], y=104, size=80)
    if p_pilot > 0.4:
        chip(dr, 70, 1520, 'A REAL QUESTION — WITH A LIVE DEMO', col=GOLD, fs=22)
    return im

def s2(ctx, t, dur):
    im = bg_img(); dr = ImageDraw.Draw(im, 'RGBA')
    headline(dr, [('MEET *FlyDrones.*', {'FlyDrones.': GREEN})], y=104, size=96)
    p = card_in(t, 0.02)
    y = int(lerp(520, 430, p))
    chrome_bar(dr, 70, y, 940)
    img = CLIPS['s2'].get(t + 0.4, 1.0)
    if img is not None: paste_cover(im, img, (70, y + 66, 1010, y + 66 + 529))
    dr = ImageDraw.Draw(im, 'RGBA')
    pill_label(dr, 92, y + 88, 'REAL RECORDING · LIVE PAGE', GREEN)
    yy = y + 640
    chip(dr, 70, yy, '850 NEURONS · 4,928 CONNECTIONS', col=TEAL, fs=23)
    chip(dr, 70, yy + 62, 'MiniFly — SYNTHETIC STAND-IN, REAL FLY CELL TYPES', col=GOLD, fs=21)
    chip(dr, 70, yy + 124, 'THE FLY ON TOP IS THE MASCOT — THE BRAIN PILOTS', col=CYAN, fs=21)
    return im

def s3(ctx, t, dur):
    im = bg_img(); dr = ImageDraw.Draw(im, 'RGBA')
    B = ctx.bounds[2][0]
    rel = {k: (v - B) for k, v in ctx.trig.items()}
    headline(dr, [('FROM *CAMERA*', {'CAMERA': CYAN}), ('TO *FLIGHT* COMMANDS.', {'FLIGHT': GREEN})], y=100, size=76)
    # connector pulses behind cards
    for yy in (716, 1086):
        dr.line((540, yy, 540, yy + 74), fill=(52, 96, 118), width=4)
        p = (t * 1.4) % 1
        py = lerp(yy, yy + 74, p)
        dr.ellipse((534, py - 6, 546, py + 6), fill=GREEN if t > rel['activity'] else TEAL)
    stages = [
        ('eyes', 420, 296, 'FLY EYES — CAMERA INPUT', CYAN, rel['visual'], 1.15),
        ('brain', 790, 296, 'SIMULATED BRAIN · MiniFly 850', GREEN, rel['feeds'], 1.15),
        ('motor', 1160, 270, 'DESCENDING NEURONS → THROTTLE · YAW', GOLD, rel['converts'], 1.15),
    ]
    for name, yy, hh, label, col, ton, rate in stages:
        p = card_in(t, max(0.0, ton - 0.25))
        if p <= 0.01: continue
        img = CLIPS[name].get(t - max(0.0, ton - 0.25) + 0.3, rate)
        if img is not None: paste_cover(im, img, (70, yy, 1010, yy + hh))
        dr = ImageDraw.Draw(im, 'RGBA')
        pill_label(dr, 92, yy + 16, label, col)
        if name == 'brain' and t >= rel['brain']:
            rr(dr, (70, yy, 1010, yy + hh), 22, outline=GREEN, w=4)
        if name == 'motor' and t >= rel['activity']:
            pill_label(dr, 640, yy + 16, 'SPIKES → STICK COMMANDS', GREEN)
    if t >= rel['activity']:
        chip(dr, 70, 1470, 'NEURAL ACTIVITY → FLIGHT COMMANDS', col=GREEN, fs=22)
    return im

def s4(ctx, t, dur):
    im = bg_img(); dr = ImageDraw.Draw(im, 'RGBA')
    B = ctx.bounds[3][0]
    rel = {k: (v - B) for k, v in ctx.trig.items()}
    headline(dr, [('THE *BRAIN*', {'BRAIN': GREEN}), ('FLIES THE *DRONE.*', {'DRONE.': CYAN})], y=100, size=78)
    if t < rel['reacts']:
        img = CLIPS['move'].get(t, 1.15); seg = 'MOVE'
    elif t < rel['reacts'] + 1.06:
        img = CLIPS['swat'].get(t - rel['reacts'], 1.0); seg = 'SWAT'
    elif t < rel['controls']:
        img = CLIPS['escape'].get(t - rel['reacts'] - 1.06 + 0.8, 1.1); seg = 'ESCAPE'
    else:
        img = CLIPS['steer'].get(t - rel['controls'], 1.1); seg = 'STEER'
    if img is not None: paste_cover(im, img, (70, 420, 1010, 949))
    dr = ImageDraw.Draw(im, 'RGBA')
    pill_label(dr, 92, 442, 'REAL RECORDING · LIVE PAGE', GREEN)
    if seg == 'SWAT': pill_label(dr, 600, 442, 'SWATTER INCOMING', RED)
    if seg == 'ESCAPE': pill_label(dr, 560, 442, 'GIANT-FIBER ESCAPE', GOLD)
    chips = [('PROCESSES MOVEMENT — OPTIC FLOW', TEAL, rel['movement']),
             ('REACTS TO APPROACHING OBJECTS', RED, rel['reacts']),
             ('STEERS: THROTTLE · YAW · FORWARD', GREEN, rel['controls'])]
    yy = 1000
    for s, col, ton in chips:
        if t >= ton:
            p = card_in(t, ton, 0.3)
            chip(dr, 70, yy, s, col=col, fs=23)
        yy += 64
    if t >= rel['controls']:
        chip(dr, 70, 1260, 'RECORDED LIVE — GESTURES, SWAT + ESCAPE ARE REAL', col=GOLD, fs=21)
    return im

def s5(ctx, t, dur):
    im = bg_img(); dr = ImageDraw.Draw(im, 'RGBA')
    B = ctx.bounds[4][0]
    rel = {k: (v - B) for k, v in ctx.trig.items()}
    p_surp = eob(clamp((t - rel['surprising']) / 0.3)) if t >= rel['surprising'] else 0
    size = int(84 * (0.8 + 0.2 * p_surp)) if p_surp > 0 else 84
    headline(dr, [('RUNNING *LIVE*', {'LIVE': GREEN}), ('IN YOUR *BROWSER.*', {'BROWSER.': CYAN})], y=100, size=size)
    hi = t >= rel['browser']
    chrome_bar(dr, 70, 430, 940, live_on=True, url_hi=hi)
    img = CLIPS['live'].get(t + 0.3, 1.2)
    if img is not None: paste_cover(im, img, (70, 496, 1010, 1025))
    dr = ImageDraw.Draw(im, 'RGBA')
    pill_label(dr, 92, 518, 'REAL RECORDING · LIVE PAGE', GREEN)
    # typed URL under the card
    url = 'spikecalls.github.io/FlyDrones'
    nch = int(len(url) * clamp((t - rel['watch'] + 0.3) / 1.6)) if t >= rel['watch'] - 0.3 else 0
    if nch > 0:
        rr(dr, (70, 1080, 1010, 1152), 14, PANEL, outline=TEAL if hi else EDGE, w=3)
        text(dr, (96, 1098), url[:nch] + ('▌' if nch < len(url) else ''), MONO(34), TEAL if hi else WHITE)
    yy = 1200
    if t >= rel['live']:
        chip(dr, 70, yy, 'NO INSTALL — OPEN THE PAGE, IT RUNS', col=GREEN, fs=23); yy += 62
    if t >= rel['browser']:
        chip(dr, 70, yy, 'BROWSER = MiniFly · FULL MaleCNS NEEDS LOCAL SETUP', col=GOLD, fs=21)
    return im

def s6(ctx, t, dur):
    im = bg_img(); dr = ImageDraw.Draw(im, 'RGBA')
    B = ctx.bounds[5][0]
    rel = {k: (v - B) for k, v in ctx.trig.items()}
    headline(dr, [('ONE *WIRING DIAGRAM.*', {'WIRING': GREEN, 'DIAGRAM.': GREEN}), ('ONE *VIRTUAL DRONE.*', {'VIRTUAL': GOLD, 'DRONE.': CYAN})], y=100, size=74)
    bands = [(400, 'fly'), (672, 'net'), (944, 'band')]
    for yy, kind in bands:
        ton = rel['wiring'] if kind == 'fly' else rel['controlling'] if kind == 'net' else rel['virtual']
        p = card_in(t, max(0.0, ton - 0.15))
        if p <= 0.01: continue
        if kind == 'band':
            img = CLIPS['band'].get(t - ton + 0.4, 1.1)
            if img is not None: paste_cover(im, img, (70, yy, 1010, yy + 250))
            dr = ImageDraw.Draw(im, 'RGBA')
        else:
            rr(dr, (70, yy, 1010, yy + 250), 22, PANEL, outline=EDGE, w=3)
            dr = ImageDraw.Draw(im, 'RGBA')
            if kind == 'fly': draw_fly(im, 500, yy + 118, 0.82, t)
            else: draw_network(dr, 540, yy + 125, 150, t, intensity=1.0)
        dr = ImageDraw.Draw(im, 'RGBA')
        lab = {'fly': ('FRUIT FLY', TEAL), 'net': ('SIMULATED BRAIN — ITS WIRING', GREEN), 'band': ('VIRTUAL DRONE — SIMULATION', GOLD)}[kind]
        pill_label(dr, 92, yy + 16, lab[0], lab[1])
    facts = [('BROWSER DEMO: MiniFly — 850-NEURON SYNTHETIC STAND-IN', TEAL, rel['wiring']),
             ('FULL MaleCNS ~166,000 NEURONS: SEPARATE LOCAL SETUP', VIOLET, rel['controlling']),
             ('VIRTUAL DRONE — NOT A PHYSICAL DRONE, NOT A LIVING FLY', GOLD, rel['virtual'])]
    yy = 1250
    for s, col, ton in facts:
        if t >= ton: chip(dr, 70, yy, s, col=col, fs=20)
        yy += 60
    return im

def build_words():
    align = json.loads((D / 'alignment-body.json').read_text())
    raw = [{'text': w['text'], 'start': float(w['start']), 'end': float(w['end'])} for w in align['words']]
    # display merge: fly + drones -> FlyDrones
    words = []
    i = 0
    while i < len(raw):
        if raw[i]['text'] == 'fly' and i + 1 < len(raw) and raw[i + 1]['text'] == 'drones':
            words.append({'text': 'flydrones', 'disp': 'FlyDrones', 'start': raw[i]['start'], 'end': raw[i + 1]['end']})
            i += 2
        else:
            words.append({**raw[i], 'disp': raw[i]['text']})
            i += 1
    return words, float(align['audio_duration'])

def main():
    narration = json.loads((D / 'narration.json').read_text())[:6]
    import re
    words, dur = build_words()
    bounds = []; idx = 0
    for ln in narration:
        spoken = ln.replace('FlyDrones', 'Fly Drones')
        n = len(re.findall(r"[a-z0-9']+", spoken.lower()))
        seg = words[idx:idx + n] if False else None
        # count on raw token stream: recompute with raw indices
        idx += n
        bounds.append(idx)
    # recompute bounds on raw stream properly
    align = json.loads((D / 'alignment-body.json').read_text())
    raw = [{'text': w['text'], 'start': float(w['start']), 'end': float(w['end'])} for w in align['words']]
    b2 = []; idx = 0
    for ln in narration:
        spoken = ln.replace('FlyDrones', 'Fly Drones')
        n = len(re.findall(r"[a-z0-9']+", spoken.lower()))
        seg = raw[idx:idx + n]; idx += n
        b2.append((seg[0]['start'], seg[-1]['end']))
    bounds = b2
    def wtime(word, within):
        for w in raw:
            if w['text'].lower().strip('.,!?') == word and within[0] - 0.01 <= w['start'] <= within[1] + 0.01:
                return w['start']
        return None
    trig = {
        'pilot': wtime('pilot', bounds[0]), 'drone1': wtime('drone', bounds[0]),
        'visual': wtime('visual', bounds[2]), 'feeds': wtime('feeds', bounds[2]),
        'brain': wtime('brain', bounds[2]), 'converts': wtime('converts', bounds[2]),
        'activity': wtime('activity', bounds[2]),
        'movement': wtime('movement', bounds[3]), 'reacts': wtime('reacts', bounds[3]),
        'controls': wtime('controls', bounds[3]),
        'surprising': wtime('surprising', bounds[4]), 'watch': wtime('watch', bounds[4]),
        'live': wtime('live', bounds[4]), 'browser': wtime('browser', bounds[4]),
        'wiring': wtime('wiring', bounds[5]), 'controlling': wtime('controlling', bounds[5]),
        'virtual': wtime('virtual', bounds[5]),
    }
    print('bounds', [(round(a, 2), round(b, 2)) for a, b in bounds])
    print('trig', {k: (round(v, 2) if v is not None else v) for k, v in trig.items()})
    assert all(v is not None for v in trig.values()), 'missing trigger word'
    ctx = Ctx(words, bounds, trig)
    scenes = [
        (bounds[0][0], bounds[0][1] + 0.32, s1),
        (bounds[1][0], bounds[1][1] + 0.30, s2),
        (bounds[2][0], bounds[2][1] + 0.44, s3),
        (bounds[3][0], bounds[3][1] + 0.34, s4),
        (bounds[4][0], bounds[4][1] + 0.42, s5),
        (bounds[5][0], dur, s6),
    ]
    total = int(dur * FPS) + 6
    out = av.open(str(D / 'body-silent.mp4'), 'w')
    vs = out.add_stream('libx264', rate=FPS)
    vs.width, vs.height, vs.pix_fmt = W, H, 'yuv420p'
    vs.options = {'crf': '19', 'preset': 'veryfast'}
    for f in range(total):
        t = f / FPS
        fn, st, en = scenes[-1][2], scenes[-1][0], dur
        for a, b, f2 in scenes:
            if a - 0.001 <= t < b: fn, st, en = f2, a, b; break
        im = fn(ctx, t - st, max(0.1, en - st))
        dr = ImageDraw.Draw(im, 'RGBA')
        caption(dr, ctx, t)
        frame = av.VideoFrame.from_image(im)
        for pkt in vs.encode(frame): out.mux(pkt)
        if f % 96 == 0: print('frame', f, '/', total, flush=True)
    for pkt in vs.encode(): out.mux(pkt)
    out.close()
    import subprocess, imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(D / 'body-silent.mp4'), '-i', str(D / 'voice-body.wav'),
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', str(D / 'body.mp4')], check=True)
    print('body done', dur)

if __name__ == '__main__':
    main()
