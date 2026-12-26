"""Draws the installer's header picture (header.jpg): an overgrown city at sunrise. Our own drawing, no game material."""
import math, random, sys
import cairocffi as cairo, cv2, numpy as np
W, H, SX, SY = 1920, 900, 1330, 400   # the size, the sun
R = random.Random(11)

def layer():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); return s, cairo.Context(s)
def arr(s): return np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4).copy()
def over(img, a, blur=0):
    if blur: a = cv2.GaussianBlur(a, (0, 0), blur)
    al = a[:, :, 3:].astype(np.float32) / 255
    return img * (1 - al) + a[:, :, :3]
def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def lit(x, y): return max(0, 1 - math.hypot((x - SX) / 900, (y - SY) / 520))

def leaf(c, x, y, l, a, w=.38):
    c.save(); c.translate(x, y); c.rotate(a); c.move_to(0, 0)
    c.curve_to(l * .3, -l * w, l * .75, -l * w * .7, l, 0); c.curve_to(l * .75, l * w * .7, l * .3, l * w, 0, 0); c.restore()
def foliage(c, x, y, rx, ry, dark, light, size, dens=1.0):
    n = int(rx * ry / size ** 2 * 5 * dens) + 6
    for i in range(n):
        t = i / n; a = R.random() * 6.283; d = math.sqrt(R.random())
        px, py = x + math.cos(a) * rx * d, y + math.sin(a) * ry * d
        up = (1 - (py - y) / ry) / 2
        k = min(1, max(0, t * .55 * up + .45 * up * lit(px, py) + R.uniform(-.12, .12)))
        c.set_source_rgb(*mix(dark, light, k)); leaf(c, px, py, size * R.uniform(.7, 1.5), R.random() * 6.283); c.fill()
def drape(c, x, y, l, dark, light, size):
    px = x; k = R.uniform(.1, .7)
    for i in range(int(l / (size * .42))):
        yy = y + i * size * .42; px += R.uniform(-.8, .8)
        s = size * (1 - .55 * i * size * .42 / l)
        c.set_source_rgb(*mix(dark, light, min(1, max(0, k * (.4 + lit(px, yy)) + R.uniform(-.1, .1)))))
        leaf(c, px, yy, s, 1.57 + R.uniform(-1.1, 1.1)); c.fill()

def tower(c, x, w, top, base, wall, hole, green, green2, cell, size, tilt=0):
    """A ruined block: a broken top, windows, plants on the roof, the ledges and down the walls."""
    c.save(); c.translate(x + w / 2, base); c.rotate(tilt); c.translate(-(x + w / 2), -base)
    pts = []; n = max(4, int(w / cell)); y = top + R.uniform(0, 40)
    for i in range(n + 1):
        pts.append((x + w * i / n, y))
        if R.random() < .55: y = top + abs(R.gauss(0, 1)) * cell * 2.2
        pts.append((x + w * i / n, y))
    c.move_to(x, base)
    for p in pts: c.line_to(*p)
    c.line_to(x + w, base); c.close_path()
    g = cairo.LinearGradient(x, 0, x + w, 0); s = 1 if x + w / 2 < SX else 0
    a, b = mix(wall, (0, .05, .07), .28), mix(wall, (1, .8, .5), .26)
    g.add_color_stop_rgb(0, *(a if s else b)); g.add_color_stop_rgb(1, *(b if s else a)); c.set_source(g); c.fill_preserve(); c.save(); c.clip()
    for r in range(int((base - top) / cell) + 1):
        yy = top + r * cell
        for i in range(n):
            if R.random() < .13: continue
            q = R.random()
            c.set_source_rgba(*(mix(wall, (1, .86, .6), .5) if q > .965 else hole), .85)
            c.rectangle(x + (i + .2) * w / n, yy + cell * .22, w / n * .6, cell * .5); c.fill()
        c.set_source_rgba(1, .9, .7, .10); c.rectangle(x, yy, w, cell * .1); c.fill()
    for _ in range(int(w / 26)):   # collapsed parts
        a, b, q = x + R.random() * w, top + R.random() ** 1.6 * (base - top) * .8, cell * R.uniform(.8, 2.2)
        c.set_source_rgba(*hole, .95); c.move_to(a, b)
        for k in range(7): c.line_to(a + math.cos(k * .9) * q * R.uniform(.5, 1.2), b + math.sin(k * .9) * q * R.uniform(.6, 1.5))
        c.close_path(); c.fill()
    c.restore()
    for p in pts[::2]:
        if R.random() < .8: foliage(c, p[0], p[1], cell * R.uniform(1, 2), cell * R.uniform(.5, 1.2), green, green2, size)
    for _ in range(int(w / size * .95)):
        px = x + R.random() * w
        i = min(len(pts) - 1, int((px - x) / w * len(pts)))
        drape(c, px, pts[i][1], R.random() ** 1.8 * (base - pts[i][1]) * .8 + 14, green, green2, size)
    for _ in range(int(w / 40)):
        foliage(c, x + R.random() * w, R.uniform(top + 60, base), cell * R.uniform(.7, 1.7), cell * R.uniform(.5, 1), green, green2, size)
    c.restore()

def haze(img, color, y0, y1, k):
    m = np.clip((np.arange(H) - y0) / (y1 - y0), 0, 1)[:, None, None] * k
    return img * (1 - m) + np.array(color[::-1], np.float32) * 255 * m

# the sky
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
stops = [(0, (.06, .30, .42)), (.28, (.20, .52, .58)), (.48, (.72, .78, .60)), (.62, (.98, .80, .50)), (1, (.95, .7, .42))]
img = np.stack([np.interp(yy / H, [s[0] for s in stops], [s[1][2 - i] for s in stops]) for i in range(3)], 2).astype(np.float32) * 255
noise = np.zeros((H, W), np.float32); rs = np.random.RandomState(4)
for o in range(6):
    n = cv2.resize(rs.rand(3 * 2 ** o + 1, 4 * 2 ** o + 1).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); noise += n / 1.8 ** o
noise = (noise - noise.min()) / (noise.max() - noise.min())
cl = np.clip((noise - .47) * 3.2, 0, 1) * np.clip(1.25 - yy / 520, 0, 1)
near = np.exp(-(((xx - SX) / 620) ** 2 + ((yy - SY) / 330) ** 2))
cloud = np.stack([.62 + .05 * near, .74 + .16 * near, .72 + .28 * near], 2) * 255
img = img * (1 - cl[..., None] * .75) + cloud * cl[..., None] * .75
d = np.hypot(xx - SX, yy - SY)
glow = (np.exp(-d / 210) * .85 + np.exp(-(d / 62) ** 4) * .9)[..., None]
img = img + (255 - img) * np.clip(glow * np.array([.62, .88, 1.0], np.float32), 0, 1)

# far, middle and near blocks
s, c = layer()
x = -40
while x < W:
    w = R.uniform(46, 110)
    if abs(x + w / 2 - SX) > 95: tower(c, x, w, R.uniform(210, 420), H, (.42, .62, .60), (.33, .53, .54), (.30, .52, .44), (.62, .74, .48), 13, 5, R.uniform(-.02, .02))
    x += w + R.uniform(-4, 50)
img = over(img, arr(s), 1.1); img = haze(img, (.93, .83, .58), 330, 760, .8)

s, c = layer()   # the broken bridge
col = (.27, .43, .41)
c.set_source_rgb(*col)
def deck(x): return 560 + (x - 900) ** 2 / 26000
for tx in (985, 1640):
    for off in (-17, 11): c.rectangle(tx + off, 262, 8, 420)
    for y in (276, 350, 430, 510): c.rectangle(tx - 17, y, 36, 9)
c.fill(); c.set_line_width(4.5)
def cable(a, b, sag, y0=270, y1=270, end=1.0):
    p = []
    for i in range(61):
        t = i / 60 * end; p.append((a + (b - a) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
    c.set_source_rgb(*col); c.set_line_width(4.5); c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; c.stroke(); return p
c1, c2 = cable(985, 1640, 250, end=.4), cable(1640, 985, 250, end=.27)
c3, c4 = cable(985, 560, 60, 270, 560), cable(1640, 2000, 60, 270, 560)
c.set_line_width(1.6)
for q in (c1, c2, c3, c4):
    for p in q[3::4]: c.move_to(*p); c.line_to(p[0], max(p[1], deck(p[0]) + 2))
c.stroke()
for a, b in ((520, 1232), (1478, 2000)):
    c.move_to(a, deck(a)); [c.line_to(q, deck(q)) for q in range(a, b, 8)]
    e = b if b < W else W; c.line_to(e + 6, deck(e) + 14); c.line_to(e - 14, deck(e) + 24)
    [c.line_to(q, deck(q) + 19) for q in range(e - 16, a, -8)]; c.close_path(); c.fill()
c.set_line_width(2)
for bx, sg in ((1232, 1), (1478, -1)):
    for k in range(6): c.move_to(bx - sg * 6, deck(bx) + 6 + k * 2); c.curve_to(bx + sg * 14, deck(bx) + 8, bx + sg * (18 + k * 3), deck(bx) + 26, bx + sg * (12 + k * 4), deck(bx) + 38 + k * 7)
c.stroke()
g1, g2 = (.17, .36, .28), (.66, .72, .34)
for q in [R.uniform(560, 1225) for _ in range(46)] + [R.uniform(1484, 1920) for _ in range(34)]:
    drape(c, q, deck(q) + 4, R.uniform(18, 105), g1, g2, 7)
    foliage(c, q, deck(q), R.uniform(8, 22), 6, g1, g2, 6)
for p in c1[4:] + c2[4:] + c3[6::2] + c4[6::2]:
    if R.random() < .5: drape(c, *p, R.uniform(10, 46), g1, g2, 6)
for tx in (985, 1640):
    for _ in range(26): drape(c, tx + R.uniform(-18, 20), R.uniform(262, 500), R.uniform(30, 170), g1, g2, 7)
    foliage(c, tx, 264, 30, 12, g1, g2, 7)
img = over(img, arr(s), .5); img = haze(img, (.80, .78, .52), 480, 860, .62)

s, c = layer()
for x, w, top, t in ((-30, 190, 120, .015), (205, 130, 300, -.03), (395, 165, 215, .045), (640, 120, 400, -.02), (1745, 190, 150, -.035), (1610, 110, 440, .02)):
    tower(c, x, w, top, H + 40, (.23, .42, .41), (.09, .23, .25), (.08, .27, .20), (.60, .70, .26), 21, 9, t)
img = over(img, arr(s), .3)
s, c = layer()   # the tree tops between them
for i in range(150):
    x = R.uniform(-40, W + 40); foliage(c, x, 715 + 34 * math.sin(x / 130) + R.uniform(-22, 60), R.uniform(34, 84), R.uniform(22, 46), (.05, .22, .17), (.52, .66, .24), 11, .9)
img = over(img, arr(s)); img = haze(img, (.42, .62, .46), 560, 900, .34)

# light through the air
ang = np.arctan2(yy - SY, xx - SX); rays = np.zeros((H, W), np.float32)
for _ in range(26):
    a0, wd = R.uniform(-math.pi, math.pi), R.uniform(.012, .05); rays += np.exp(-((np.angle(np.exp(1j * (ang - a0)))) / wd) ** 2).astype(np.float32) * R.uniform(.3, 1)
k = (np.clip(rays, 0, 1) * .17 * np.exp(-d / 620) + .20 * np.exp(-d / 330))[..., None]
img = img + (255 - img) * k * np.array([.45, .85, 1.0], np.float32)

# the dark plants in front
s, c = layer()
dk, dl = (.012, .075, .07), (.08, .24, .15)
def frond(x, y, l, a, bend):
    p = [(x, y)]; n = 34
    for i in range(n): a += bend / n; x += math.cos(a) * l / n; y += math.sin(a) * l / n; p.append((x, y))
    for i, (px, py) in enumerate(p[2:]):
        t = i / n; q = l * .30 * math.sin(math.pi * min(1, t * .9 + .12)); d = math.atan2(p[i + 2][1] - p[i + 1][1], p[i + 2][0] - p[i + 1][0])
        c.set_source_rgb(*mix(dk, dl, R.random() * .7 + .3 * t))
        for sg in (-1, 1): leaf(c, px, py, q, d + sg * 1.05, .10); c.fill()
for i in range(74):
    x = R.uniform(-60, W + 60); e = abs(x / W - .5) * 2
    frond(x, H + 24, R.uniform(120, 190) + 190 * e ** 2, -1.57 + R.uniform(-.9, .9), R.uniform(-1.3, 1.3))
def vine(x, l, w):
    c.set_line_cap(cairo.LINE_CAP_ROUND); a, b, y = R.uniform(-60, 60), R.uniform(-50, 50), 0
    c.set_source_rgb(*dk); c.set_line_width(w); c.move_to(x, -10); c.curve_to(x + a, l * .35, x + b, l * .7, x + R.uniform(-20, 20), l); c.stroke()
    for i in range(int(l / 9)):
        t = i / (l / 9); px = x * 1 + 3 * a * t * (1 - t) ** 2 + 3 * b * t * t * (1 - t)
        if R.random() < .62: c.set_source_rgb(*mix(dk, dl, R.random())); leaf(c, px, t * l, R.uniform(11, 24), R.uniform(.2, 2.9)); c.fill()
for x in [R.uniform(-10, 330) for _ in range(9)] + [R.uniform(1600, 1930) for _ in range(12)] + [R.uniform(420, 1560) for _ in range(9)]:
    e = abs(x / W - .5) * 2; vine(x, R.uniform(50, 120) + 330 * e ** 3 * R.random(), R.uniform(1.6, 5))
for i in range(120):
    t = R.random(); x = R.choice([t ** 2 * 520 - 30, W + 30 - t ** 2 * 520]); foliage(c, x, R.uniform(-22, 22 + 60 * (1 - t)), 60, 26, dk, dl, 17, .8)
img = over(img, arr(s), .8)
s, c = layer(); c.set_source_rgba(.06, .16, .18, .9); c.set_line_width(2.6)   # birds
for _ in range(17):
    x, y, q = R.gauss(1130, 120), R.gauss(250, 45), R.uniform(5, 12)
    c.move_to(x - q, y - q * .3); c.curve_to(x - q * .5, y - q * .7, x - q * .1, y - q * .2, x, y); c.curve_to(x + q * .1, y - q * .2, x + q * .5, y - q * .8, x + q, y - q * .4); c.stroke()
img = over(img, arr(s))
img += np.random.RandomState(1).normal(0, 2.2, (H, W, 1)).astype(np.float32)
cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else 'header.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 86])
