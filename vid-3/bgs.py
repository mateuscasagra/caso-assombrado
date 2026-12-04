# -*- coding: utf-8 -*-
"""Cenários do ep. 3 desenhados 100% em código (sem IA): rua de subúrbio à noite, sala com sofá vermelho,
janela com persiana de lona trancada. Saída: bg/*.png em 1296x2304 (mundo da câmera)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
os.makedirs(OUT, exist_ok=True)
W, H = 1296, 2304
LINE = (16, 12, 12)

# pontos usados pelo render (ep3.py)
STREET_VP = (648, 980)
CLOCK = (648, 470, 95)            # relógio de parede da sala (cx, cy, r)
SOFA_SEAT_Y = 1590                # altura do assento (quadril de quem senta)
CANVAS = (200, 430, 1096, 1880)   # lona da persiana na cena "janela"
LOCKS = [(380, 1872), (916, 1872)]
SALA_LOCK = (1025, 1188)
TV = (120, 1150, 470, 1390)        # tela da TV no quarto
MONITOR = (880, 760, 1180, 1000)   # monitor cardíaco na UTI
DOOR = (360, 560, 936, 1770)       # folha da porta da frente (sprite separado: porta_folha.png)


def snoise(w, h, cell, seed):
    rng = np.random.default_rng(seed)
    gw, gh = w // cell + 3, h // cell + 3
    a = (rng.random((gh, gw)) * 255).astype(np.uint8)
    im = Image.fromarray(a).resize((gw * cell, gh * cell), Image.BICUBIC).crop((cell, cell, cell + w, cell + h))
    return np.asarray(im, np.float32) / 255


def fbm(w, h, cells, seed):
    out, tot = np.zeros((h, w), np.float32), 0
    for i, c in enumerate(cells):
        g = 0.5 ** i
        out += snoise(w, h, c, seed + i) * g
        tot += g
    return out / tot


def lerp(a, b, u):
    return a + (b - a) * u


def mix(c1, c2, u):
    return tuple(int(lerp(a, b, u)) for a, b in zip(c1, c2))


def dark(c, k):
    return tuple(int(v * k) for v in c)


class Canvas:
    def __init__(self, stops):
        """stops: [(y, cor)] gradiente vertical"""
        ys = np.arange(H, dtype=np.float32)
        self.a = np.zeros((H, W, 3), np.float32)
        for ch in range(3):
            col = np.interp(ys, [s[0] for s in stops], [s[1][ch] for s in stops])
            self.a[:, :, ch] = col[:, None]

    def layer(self):
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def over(self, lay, blur=0):
        if blur:
            lay = lay.filter(ImageFilter.GaussianBlur(blur))
        l = np.asarray(lay, np.float32)
        al = l[..., 3:4] / 255
        self.a = self.a * (1 - al) + l[..., :3] * al

    def draw(self, fn, blur=0):
        lay = self.layer()
        fn(ImageDraw.Draw(lay))
        self.over(lay, blur)

    def glow(self, cx, cy, rx, color, k, ry=None):
        ry = ry or rx
        x0, x1 = max(0, int(cx - rx * 3)), min(W, int(cx + rx * 3))
        y0, y1 = max(0, int(cy - ry * 3)), min(H, int(cy + ry * 3))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        self.a[y0:y1, x0:x1] += g[..., None] * np.array(color, np.float32) * k

    def tint(self, mul, add=(0, 0, 0)):
        self.a = self.a * np.array(mul, np.float32) + np.array(add, np.float32)

    def grain(self, amt, seed):
        self.a += np.random.default_rng(seed).normal(0, amt, (H, W, 1)).astype(np.float32)

    def save(self, name):
        Image.fromarray(np.clip(self.a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
        print("ok", name)


# ================================================================== RUA
def house(d, x, base, s, body, roof, lit, chimney=False, glows=None):
    w, hb, rf = 1000 * s, 560 * s, 330 * s
    lw = max(2, int(10 * s))
    x0, x1 = x - w / 2, x + w / 2
    d.rectangle((x0, base - hb, x1, base), fill=body, outline=LINE, width=lw)
    for k in range(1, 7):     # tábuas de madeira (siding)
        yy = base - hb * k / 7
        d.line((x0 + lw, yy, x1 - lw, yy), fill=dark(body, 0.82), width=max(1, lw // 3))
    if chimney:
        d.rectangle((x + w * 0.22, base - hb - rf * 0.9, x + w * 0.32, base - hb - rf * 0.3), fill=dark(roof, 1.15), outline=LINE, width=lw)
    d.polygon([(x0 - 50 * s, base - hb + 4 * s), (x, base - hb - rf), (x1 + 50 * s, base - hb + 4 * s)], fill=roof, outline=LINE, width=lw)
    # porta
    dw, dh = 130 * s, 270 * s
    d.rectangle((x - dw / 2, base - dh, x + dw / 2, base), fill=(52, 34, 26), outline=LINE, width=lw)
    d.ellipse((x + dw * 0.25, base - dh * 0.5, x + dw * 0.25 + 14 * s, base - dh * 0.5 + 14 * s), fill=(200, 170, 80))
    # janelas com persiana de lona (luz abafada)
    for sx in (-1, 1):
        cx = x + sx * w * 0.3
        ww, wh = 190 * s, 170 * s
        top = base - hb * 0.72
        fill = (150, 112, 62) if lit else (46, 44, 52)
        d.rectangle((cx - ww / 2, top, cx + ww / 2, top + wh), fill=fill, outline=(150, 146, 136), width=max(1, int(lw * 1.1)))
        d.line((cx - ww / 2 + lw, top + wh * 0.82, cx + ww / 2 - lw, top + wh * 0.82), fill=dark(fill, 0.6), width=max(1, lw))
        if lit and glows is not None:
            glows.append((cx, top + wh / 2, ww * 0.9, (255, 170, 80), 0.12))
    if glows is not None:   # luz da varanda
        glows.append((x, base - dh * 1.08, 60 * s + 6, (255, 190, 110), 0.35))
    # arbustos
    for sx in (-1, 1):
        bx = x + sx * w * 0.42
        d.ellipse((bx - 90 * s, base - 110 * s, bx + 90 * s, base + 10 * s), fill=(14, 30, 22), outline=LINE, width=max(1, lw // 2))


def rua():
    vx, vy = STREET_VP
    c = Canvas([(0, (4, 6, 18)), (vy - 200, (18, 26, 46)), (vy, (36, 46, 68)), (vy + 1, (10, 14, 14)), (H, (16, 24, 20))])
    # estrelas
    rng = np.random.default_rng(3)
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    for _ in range(260):
        x, y = rng.random() * W, rng.random() * (vy - 200)
        r = rng.random() * 1.6 + 0.4
        d.ellipse((x - r, y - r, x + r, y + r), fill=(220, 225, 255, int(120 + rng.random() * 135)))
    c.over(lay)
    # lua
    mx, my = 1010, 300
    c.glow(mx, my, 330, (60, 80, 120), 0.55)
    c.glow(mx, my, 110, (160, 175, 210), 0.5)
    c.draw(lambda d: d.ellipse((mx - 64, my - 64, mx + 64, my + 64), fill=(232, 232, 218, 255)))
    c.draw(lambda d: [d.ellipse((mx + a - r, my + b - r, mx + a + r, my + b + r), fill=(200, 200, 186, 160))
                      for a, b, r in ((-20, -14, 14), (18, 10, 10), (-6, 26, 8), (26, -24, 6))])
    # nuvens
    n = fbm(W, H, (260, 120, 50), 9)
    yy = np.arange(H)[:, None]
    m = np.clip((n - 0.5) * 3.2, 0, 1) * np.clip((vy - 160 - yy) / 300, 0, 1)
    lit = np.clip(1 - np.hypot(np.arange(W)[None, :] - mx, yy - my) / 700, 0, 1)
    cc = np.stack([lerp(26, 90, lit), lerp(32, 98, lit), lerp(50, 124, lit)], -1)
    c.a = c.a * (1 - m[..., None] * 0.85) + cc * m[..., None] * 0.85
    # linha de árvores no horizonte
    t1 = snoise(W, 1, 90, 5)[0] * 0.7 + snoise(W, 1, 25, 6)[0] * 0.3
    pts = [(x, vy - 30 - t1[x] * 130) for x in range(0, W, 4)] + [(W, vy + 2), (0, vy + 2)]
    c.draw(lambda d: d.polygon(pts, fill=(8, 12, 18, 255)))
    # gramados, calçada, rua
    S = lambda y: (y - vy) / (H - vy)
    hw = lambda s: lerp(16, 470, s)
    sw = lambda s: lerp(5, 140, s)

    def ground(d):
        d.polygon([(vx - 16, vy + 2), (vx - 470 - 140, H), (vx + 470 + 140, H), (vx + 16, vy + 2)], fill=(58, 60, 66, 255))
        d.polygon([(vx - 14, vy + 2), (vx - 470, H), (vx + 470, H), (vx + 14, vy + 2)], fill=(28, 30, 36, 255))
        d.ellipse((vx - 120, vy - 6, vx + 120, vy + 22), fill=(28, 30, 36, 255))   # balão do beco sem saída
        for k in range(14):            # faixa central tracejada em perspectiva
            s0, s1 = (k + 0.15) / 14, (k + 0.6) / 14
            s0, s1 = s0 ** 1.8, s1 ** 1.8
            y0, y1 = vy + s0 * (H - vy), vy + s1 * (H - vy)
            w0, w1 = lerp(1, 12, s0), lerp(1, 12, s1)
            d.polygon([(vx - w0, y0), (vx + w0, y0), (vx + w1, y1), (vx - w1, y1)], fill=(150, 130, 60, 200))
        for sg in (-1, 1):             # meio-fio
            d.line((vx + sg * 14, vy + 2, vx + sg * 470, H), fill=(80, 82, 88, 255), width=6)
    c.draw(ground)
    asph = snoise(W, H, 3, 12)
    road = np.zeros((H, W), bool)
    ys = np.arange(H)[:, None]
    xs = np.arange(W)[None, :]
    s_ = np.clip((ys - vy) / (H - vy), 0, 1)
    road = (ys > vy) & (np.abs(xs - vx) < hw(s_))
    c.a[road] += ((asph[road] - 0.5) * 14)[:, None]
    # casas + postes, de trás pra frente
    glows = []
    cols = [((74, 84, 100), (40, 36, 44)), ((96, 76, 64), (46, 30, 28)), ((64, 82, 76), (34, 40, 44)),
            ((128, 110, 60), (60, 44, 30)), ((86, 86, 96), (38, 34, 42)), ((100, 70, 74), (44, 30, 34))]
    items = []
    for i, s in enumerate((0.03, 0.055, 0.09, 0.15, 0.25, 0.41, 0.68)):
        items.append(("h", s, -1, i))
    for i, s in enumerate((0.042, 0.072, 0.12, 0.2, 0.33, 0.54)):
        items.append(("h", s, 1, i + 3))
    for s, sg in ((0.06, 1), (0.13, -1), (0.27, 1), (0.5, -1)):
        items.append(("l", s, sg, 0))
    items.sort(key=lambda it: it[1])
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    # casa dos Carson no fim da rua (de frente)
    house(d, vx, vy + 4, 0.085, (88, 80, 96), (40, 32, 40), True, True, glows)
    for kind, s, sg, i in items:
        y = vy + s * (H - vy)
        if kind == "h":
            edge = hw(s) + sw(s) + lerp(10, 320, s)
            w = 1000 * s
            x = vx + sg * (edge + w / 2)
            body, roof = cols[i % len(cols)]
            house(d, x, y - lerp(4, 60, s), s, body, roof, (i * 7) % 3 != 0, i % 2 == 0, glows)
        else:
            px = vx + sg * (hw(s) + sw(s) * 0.5)
            ph = 1150 * s
            lw = max(2, int(16 * s))
            d.line((px, y, px, y - ph), fill=(30, 30, 34, 255), width=lw)
            ax = px - sg * 150 * s
            d.line((px, y - ph, ax, y - ph - 20 * s), fill=(30, 30, 34, 255), width=lw)
            d.polygon([(ax - 34 * s, y - ph - 20 * s), (ax + 34 * s, y - ph - 20 * s), (ax + 22 * s, y - ph + 6 * s), (ax - 22 * s, y - ph + 6 * s)],
                      fill=(40, 40, 44, 255))
            glows.append((ax, y - ph, 40 * s + 4, (255, 210, 150), 0.9))
            glows.append((ax, y - ph + 30 * s, 260 * s + 10, (255, 170, 90), 0.22))
            glows.append(("pool", ax, y, 380 * s, 70 * s))
    c.over(lay)
    for g in glows:
        if g[0] == "pool":
            _, x, y, rx, ry = g
            c.glow(x, y, rx, (255, 170, 90), 0.16, ry)
        else:
            c.glow(*g)
    # textura do gramado + cerca e caixa de correio em primeiro plano
    gr = fbm(W, H, (40, 12, 4), 30)
    lawn = (ys > vy) & ~road & (np.abs(xs - vx) > hw(s_) + sw(s_))
    c.a[lawn] *= (0.7 + gr[lawn] * 0.6)[:, None]

    def fg(d):
        L = LINE + (255,)
        for k in range(9):
            x = -20 + k * 36
            y = 1990 + k * 22
            d.polygon([(x, y), (x + 12, y - 18), (x + 24, y), (x + 24, y + 150), (x, y + 150)], fill=(150, 146, 140, 255), outline=L)
        d.line((-20, 2040, 300, 2216), fill=(150, 146, 140, 255), width=12)
        d.line((-20, 2100, 300, 2276), fill=(150, 146, 140, 255), width=12)
        d.rectangle((1080, 1900, 1096, 2140), fill=(60, 44, 34, 255), outline=L, width=3)
        d.rounded_rectangle((1030, 1830, 1150, 1910), 30, fill=(40, 60, 90, 255), outline=L, width=5)
        d.rectangle((1150, 1840, 1160, 1880), fill=(200, 40, 40, 255))
    c.draw(fg)
    # neblina no horizonte
    fog = np.exp(-((np.arange(H) - (vy + 20)) / 140.0) ** 2)[:, None, None]
    c.a = c.a * (1 - fog * 0.35) + np.array((60, 70, 92), np.float32) * fog * 0.35
    c.tint((0.8, 0.86, 1.0))
    c.grain(4, 1)
    c.save("rua")


# ================================================================== SALA
def draw_window(d, x0, y0, x1, y1, lock_xy=None, s=1.0):
    fr = (150, 146, 136, 255)
    d.rectangle((x0 - 26 * s, y0 - 26 * s, x1 + 26 * s, y1 + 26 * s), fill=fr, outline=LINE + (255,), width=int(6 * s))
    canvas = (128, 112, 86, 255)
    d.rectangle((x0, y0, x1, y1), fill=canvas, outline=LINE + (255,), width=int(4 * s))
    step = max(30, int(70 * s))
    for x in range(int(x0) + step, int(x1), step):
        d.line((x, y0 + 30 * s, x, y1 - 40 * s), fill=(104, 90, 68, 255), width=max(1, int(3 * s)))
    d.rounded_rectangle((x0 - 10 * s, y0 - 4 * s, x1 + 10 * s, y0 + 34 * s), int(16 * s), fill=(96, 82, 62, 255), outline=LINE + (255,), width=int(4 * s))
    d.rectangle((x0 - 6 * s, y1 - 44 * s, x1 + 6 * s, y1 - 10 * s), fill=(84, 62, 40, 255), outline=LINE + (255,), width=int(4 * s))
    d.rectangle((x0 - 40 * s, y1 + 26 * s, x1 + 40 * s, y1 + 50 * s), fill=(170, 164, 152, 255), outline=LINE + (255,), width=int(5 * s))
    if lock_xy:
        lx, ly = lock_xy
        d.rectangle((lx - 14 * s, ly - 46 * s, lx + 14 * s, ly - 20 * s), fill=(150, 150, 156, 255), outline=LINE + (255,), width=int(3 * s))
        d.arc((lx - 12 * s, ly - 30 * s, lx + 12 * s, ly - 4 * s), 180, 360, fill=(170, 170, 176, 255), width=int(5 * s))
        d.rounded_rectangle((lx - 18 * s, ly - 16 * s, lx + 18 * s, ly + 16 * s), int(5 * s), fill=(196, 152, 58, 255), outline=LINE + (255,), width=int(3 * s))


def sala():
    WALL_B = 1560
    c = Canvas([(0, (36, 32, 38)), (WALL_B, (54, 46, 46)), (WALL_B + 1, (60, 40, 28)), (H, (74, 50, 34))])

    def wall(d):
        for x in range(0, W, 72):
            d.rectangle((x, 120, x + 30, 1240), fill=(0, 0, 0, 22))
        for y in range(200, 1240, 120):
            for x in range(36, W, 144):
                xx = x + (72 if (y // 120) % 2 else 0)
                d.ellipse((xx - 7, y - 7, xx + 7, y + 7), fill=(0, 0, 0, 26))
        d.rectangle((0, 86, W, 124), fill=(74, 64, 58, 255), outline=LINE + (255,), width=4)
        d.rectangle((0, 1240, W, WALL_B), fill=(46, 32, 28, 255))
        d.rectangle((0, 1232, W, 1252), fill=(70, 50, 40, 255), outline=LINE + (255,), width=4)
        for x in range(30, W, 210):
            d.rectangle((x, 1290, x + 170, 1500), outline=(64, 46, 38, 255), width=5)
        d.rectangle((0, WALL_B - 30, W, WALL_B), fill=(64, 46, 36, 255), outline=LINE + (255,), width=4)
    c.draw(wall)

    # porta da cozinha (luz quente)
    def door(d):
        d.rectangle((30, 690, 300, WALL_B), fill=(118, 84, 48, 255))
        d.rectangle((30, 690, 300, WALL_B), outline=(86, 64, 50, 255), width=22)
        d.rectangle((30, 690, 300, WALL_B), outline=LINE + (255,), width=5)
        d.rectangle((70, 900, 160, 1060), fill=(140, 104, 62, 255))     # armário ao fundo
        d.rectangle((60, 1200, 280, 1240), fill=(96, 70, 44, 255))
    c.draw(door)
    c.glow(165, 1100, 220, (255, 170, 80), 0.28, 420)
    c.draw(lambda d: d.polygon([(40, WALL_B), (300, WALL_B), (620, H), (-200, H)], fill=(255, 170, 90, 34)), blur=30)

    # piso de tábuas em perspectiva
    def floor(d):
        vx, vy = 648, 700
        for k in range(-14, 26):
            xb = -800 + k * 110 + 800
            xt = vx + (xb - vx) * (WALL_B - vy) / (H - vy)
            d.line((xt, WALL_B, xb, H), fill=(40, 26, 18, 255), width=4)
        rng = np.random.default_rng(4)
        for _ in range(60):
            y = WALL_B + rng.random() ** 1.6 * (H - WALL_B)
            x = rng.random() * W
            d.line((x, y, x + 40 + (y - WALL_B) * 0.1, y), fill=(42, 28, 20, 200), width=3)
        # tapete
        d.polygon([(170, 1760), (1126, 1760), (1260, 2120), (36, 2120)], fill=(84, 26, 32, 255), outline=LINE + (255,))
        d.polygon([(206, 1784), (1090, 1784), (1196, 2090), (100, 2090)], outline=(160, 120, 60, 255), width=8)
    c.draw(floor)

    # janela com persiana de lona trancada
    c.draw(lambda d: draw_window(d, 860, 560, 1190, 1190, SALA_LOCK, 0.62))
    for (x, y, rx, ry) in ((860, 875, 14, 330), (1190, 875, 14, 330), (1025, 560, 180, 12)):
        c.glow(x, y, rx, (120, 150, 210), 0.35, ry)

    # relógio de parede (sem ponteiros: animados no render)
    cx, cy, r = CLOCK

    def clock(d):
        d.ellipse((cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14), fill=(70, 44, 30, 255), outline=LINE + (255,), width=6)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(206, 198, 178, 255), outline=LINE + (255,), width=4)
        for k in range(12):
            a = math.radians(k * 30)
            r0 = r * (0.78 if k % 3 == 0 else 0.86)
            d.line((cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * r * 0.94, cy - math.cos(a) * r * 0.94),
                   fill=LINE + (255,), width=6 if k % 3 == 0 else 3)
    c.draw(clock)
    # quadro de família
    c.draw(lambda d: (d.rectangle((330, 360, 480, 560), fill=(96, 70, 44, 255), outline=LINE + (255,), width=5),
                      d.rectangle((350, 380, 460, 540), fill=(60, 70, 84, 255)),
                      [d.ellipse((x - 16, 430, x + 16, 462), fill=(150, 120, 96, 255)) for x in (380, 410, 440)]))

    # sofá vermelho
    def sofa(d):
        red, dk, lt = (150, 30, 36, 255), (100, 18, 24, 255), (176, 44, 50, 255)
        L = LINE + (255,)
        d.rounded_rectangle((230, 1290, 1066, 1600), 60, fill=red, outline=L, width=8)
        for x0 in (270, 535, 800):
            d.rounded_rectangle((x0, 1320, x0 + 230, 1560), 40, fill=lt, outline=dk, width=5)
        d.rounded_rectangle((250, 1540, 1046, 1640), 30, fill=red, outline=L, width=7)
        d.line((515, 1548, 515, 1636), fill=dk, width=5)
        d.line((780, 1548, 780, 1636), fill=dk, width=5)
        d.rectangle((250, 1630, 1046, 1730), fill=dk, outline=L, width=7)
        for sx in (170, 1006):
            d.rounded_rectangle((sx, 1400, sx + 120, 1740), 50, fill=red, outline=L, width=8)
        for lx in (220, 1076):
            d.rectangle((lx - 12, 1736, lx + 12, 1776), fill=(40, 26, 20, 255), outline=L, width=4)
    c.draw(sofa)
    c.draw(lambda d: d.ellipse((150, 1720, 1146, 1800), fill=(0, 0, 0, 90)), blur=14)
    c.tint((0.86, 0.9, 1.06))
    c.glow(1025, 875, 300, (70, 90, 140), 0.12)
    c.grain(3.5, 2)
    c.save("sala")


# ================================================================== JANELA (close)
def janela():
    c = Canvas([(0, (40, 36, 42)), (H, (30, 26, 30))])

    def wall(d):
        for x in range(0, W, 80):
            d.rectangle((x, 0, x + 34, H), fill=(0, 0, 0, 26))
    c.draw(wall)
    x0, y0, x1, y1 = CANVAS
    c.draw(lambda d: draw_window(d, x0, y0, x1, y1, None, 1.6))
    # textura da lona: dobras verticais + ruído
    yy, xx = np.mgrid[y0 + 8:y1 - 70, x0 + 8:x1 - 8].astype(np.float32)
    fold = 0.9 + 0.08 * np.sin(xx / 46.0) + 0.05 * np.sin(xx / 13.0 + 1) + (snoise(W, H, 6, 21)[y0 + 8:y1 - 70, x0 + 8:x1 - 8] - 0.5) * 0.12
    c.a[y0 + 8:y1 - 70, x0 + 8:x1 - 8] *= fold[..., None]
    # costura
    c.draw(lambda d: [d.line((x, y0 + 60, x, y1 - 90), fill=(90, 78, 58, 200), width=3) for x in range(x0 + 30, x1, 112)])
    c.draw(lambda d: [d.line((x0 + 30, y, x1 - 30, y), fill=(90, 78, 58, 140), width=2) for y in range(y0 + 70, y1 - 90, 18) if (y // 18) % 4 == 0])
    # luz fria vazando pelas bordas
    for (x, y, rx, ry) in ((x0, (y0 + y1) / 2, 18, 760), (x1, (y0 + y1) / 2, 18, 760), ((x0 + x1) / 2, y0, 470, 16), ((x0 + x1) / 2, y1, 470, 14)):
        c.glow(x, y, rx, (120, 150, 210), 0.32, ry)
    # placas das travas (cadeados animados no render)
    c.draw(lambda d: [(d.rectangle((lx - 34, ly - 110, lx + 34, ly - 52), fill=(150, 150, 156, 255), outline=LINE + (255,), width=5),
                       d.ellipse((lx - 12, ly - 92, lx + 12, ly - 68), fill=(60, 60, 64, 255))) for lx, ly in LOCKS])
    c.tint((0.88, 0.9, 1.05))
    c.grain(3.5, 3)
    c.save("janela")

# ================================================================== QUARTO (festa do pijama)
def quarto():
    FL = 1560
    c = Canvas([(0, (26, 34, 52)), (FL, (40, 50, 70)), (FL + 1, (52, 44, 60)), (H, (66, 56, 74))])

    def wall(d):
        L = LINE + (255,)
        for (x0, y0, x1, y1, col) in ((90, 420, 330, 760, (200, 80, 110)), (380, 300, 560, 540, (70, 150, 200)), (1010, 460, 1220, 760, (240, 190, 70))):
            d.rectangle((x0, y0, x1, y1), fill=col + (255,), outline=L, width=5)
            d.ellipse((x0 + 30, y0 + 30, x1 - 30, y1 - 60), fill=dark(col, 0.6) + (255,))
            d.rectangle((x0 + 20, y1 - 50, x1 - 20, y1 - 25), fill=(250, 250, 240, 200))
        d.rectangle((0, FL - 26, W, FL), fill=(60, 66, 90, 255), outline=L, width=4)
        d.rectangle((60, 1430, 540, 1700), fill=(110, 76, 50, 255), outline=L, width=6)
        d.line((60, 1560, 540, 1560), fill=L, width=5)
        x0, y0, x1, y1 = TV
        d.rounded_rectangle((x0 - 20, y0 - 20, x1 + 20, y1 + 20), 16, fill=(24, 24, 28, 255), outline=L, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(60, 90, 140, 255))
        d.rectangle((250, y1 + 20, 340, 1432), fill=(30, 30, 34, 255))
        d.rounded_rectangle((420, 1470, 520, 1530), 10, fill=(200, 40, 40, 255), outline=L, width=4)
        d.rounded_rectangle((700, 1190, 1250, 1300), 30, fill=(110, 76, 50, 255), outline=L, width=6)
        d.rectangle((690, 1380, 1270, 1620), fill=(120, 80, 170, 255), outline=L, width=6)
        d.rounded_rectangle((720, 1300, 980, 1400), 40, fill=(240, 236, 226, 255), outline=L, width=5)
        d.polygon([(690, 1450), (1270, 1430), (1270, 1620), (690, 1620)], fill=(150, 104, 200, 255), outline=L)
        for x in range(720, 1260, 70):
            d.ellipse((x, 1500, x + 26, 1526), fill=(250, 214, 90, 200))
        d.ellipse((560, 1720, 860, 1930), fill=(60, 170, 150, 255), outline=L, width=6)
        d.arc((600, 1740, 820, 1860), 200, 340, fill=(40, 120, 106, 255), width=6)
    c.draw(wall)
    c.draw(lambda d: draw_window(d, 600, 330, 900, 900, (750, 892), 0.6))
    for (x, y, rx, ry) in ((600, 615, 12, 300), (900, 615, 12, 300)):
        c.glow(x, y, rx, (120, 150, 210), 0.3, ry)
    pts = [(x, 160 + 50 * math.sin(x / W * math.pi * 3) ** 2) for x in range(0, W + 1, 8)]
    c.draw(lambda d: d.line(pts, fill=(30, 30, 34, 255), width=4))
    for k, x in enumerate(range(40, W, 96)):
        y = 160 + 50 * math.sin(x / W * math.pi * 3) ** 2 + 14
        col = ((255, 200, 90), (255, 120, 160), (120, 220, 255))[k % 3]
        c.draw(lambda d, x=x, y=y, col=col: d.ellipse((x - 9, y - 9, x + 9, y + 12), fill=col + (255,)))
        c.glow(x, y, 46, col, 0.18)
    c.glow(295, 1300, 260, (90, 140, 220), 0.25)
    c.tint((0.85, 0.88, 1.05))
    c.grain(3.5, 5)
    c.save("quarto")


# ================================================================== UTI NEONATAL
def hospital():
    c = Canvas([(0, (18, 34, 40)), (1500, (30, 52, 58)), (1501, (40, 58, 62)), (H, (54, 74, 78))])

    def room(d):
        L = LINE + (255,)
        for x in range(0, W, 160):
            d.line((x, 1500, x, 0), fill=(26, 44, 50, 255), width=3)
        d.rectangle((0, 1470, W, 1500), fill=(70, 96, 100, 255), outline=L, width=4)
        d.rounded_rectangle((70, 820, 330, 1460), 20, fill=(176, 186, 190, 255), outline=L, width=6)
        d.rectangle((110, 870, 290, 990), fill=(30, 60, 70, 255), outline=L, width=4)
        for k in range(3):
            d.ellipse((110 + k * 64, 1040, 160 + k * 64, 1090), fill=(90, 100, 104, 255), outline=L, width=4)
        d.rectangle((150, 1150, 250, 1380), fill=(220, 230, 236, 120), outline=L, width=4)
        d.rectangle((300, 1380, 1000, 1440), fill=(190, 196, 200, 255), outline=L, width=6)
        for lx in (360, 940):
            d.rectangle((lx - 14, 1440, lx + 14, 1900), fill=(150, 156, 160, 255), outline=L, width=4)
        d.line((360, 1860, 940, 1860), fill=(150, 156, 160, 255), width=14)
        d.rectangle((340, 1300, 960, 1380), fill=(230, 236, 240, 255), outline=L, width=5)
        d.ellipse((560, 1235, 640, 1315), fill=(214, 168, 130, 255), outline=L, width=5)
        d.rounded_rectangle((620, 1250, 820, 1320), 30, fill=(250, 214, 90, 255), outline=L, width=5)
        d.line([(290, 960), (420, 1010), (520, 1180), (590, 1270)], fill=(200, 230, 240, 255), width=8)
        x0, y0, x1, y1 = MONITOR
        d.rectangle((1015, y1, 1045, 1880), fill=(150, 156, 160, 255), outline=L, width=4)
        d.rounded_rectangle((x0 - 20, y0 - 20, x1 + 20, y1 + 20), 16, fill=(60, 66, 70, 255), outline=L, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(6, 16, 12, 255))
    c.draw(room)
    dome = c.layer()
    dd = ImageDraw.Draw(dome)
    dd.rounded_rectangle((330, 1050, 970, 1385), 120, fill=(170, 220, 240, 50), outline=(200, 240, 255, 200), width=6)
    dd.line((420, 1100, 520, 1090), fill=(255, 255, 255, 120), width=8)
    c.over(dome)
    c.glow(650, 600, 600, (120, 200, 210), 0.12)
    c.glow(650, 1250, 260, (255, 220, 160), 0.12)
    c.tint((0.86, 0.92, 1.0))
    c.grain(3.5, 6)
    c.save("hospital")


# ================================================================== PORTA DA FRENTE
def porta():
    FL = 1784
    c = Canvas([(0, (34, 30, 36)), (FL, (50, 42, 44)), (FL + 1, (58, 38, 26)), (H, (74, 50, 34))])
    x0, y0, x1, y1 = DOOR

    def room(d):
        L = LINE + (255,)
        for x in range(0, W, 72):
            d.rectangle((x, 0, x + 30, 1400), fill=(0, 0, 0, 22))
        d.rectangle((0, 1400, W, FL), fill=(46, 32, 28, 255))
        d.rectangle((0, 1392, W, 1412), fill=(70, 50, 40, 255), outline=L, width=4)
        d.rectangle((0, FL - 26, W, FL), fill=(64, 46, 36, 255), outline=L, width=4)
        # batente
        d.rectangle((x0 - 46, y0 - 46, x1 + 46, y1 + 4), fill=(120, 96, 76, 255), outline=L, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(10, 8, 8, 255))
        # cabideiro e vaso de guarda-chuva
        d.line((1060, 700, 1240, 700), fill=(90, 64, 44, 255), width=18)
        for hx in (1090, 1150, 1210):
            d.line((hx, 700, hx, 760), fill=(170, 150, 90, 255), width=8)
        d.polygon([(1110, 760), (1190, 760), (1220, 1100), (1080, 1100)], fill=(80, 40, 46, 255), outline=L)    # casaco
        d.rectangle((1080, 1600, 1200, 1784), fill=(60, 70, 90, 255), outline=L, width=5)
        d.line((1110, 1600, 1100, 1420), fill=(30, 30, 34, 255), width=8)
        # tapete
        d.polygon([(400, 1820), (900, 1820), (960, 1960), (340, 1960)], fill=(110, 80, 50, 255), outline=L)
        d.text((650, 1890), "BEM-VINDO", font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 44), fill=(70, 50, 30, 255), anchor="mm")
        # piso
        for k in range(-10, 22):
            xb = k * 110
            xt = 648 + (xb - 648) * 0.35
            d.line((xt, FL, xb, H), fill=(40, 26, 18, 255), width=4)
    c.draw(room)
    # luz fria vazando por baixo da porta
    c.draw(lambda d: d.rectangle((x0 + 6, y1 - 2, x1 - 6, y1 + 14), fill=(150, 180, 230, 255)))
    c.glow((x0 + x1) / 2, y1 + 30, 330, (120, 150, 210), 0.35, 40)
    c.tint((0.86, 0.9, 1.05))
    c.grain(3.5, 7)
    c.save("porta")
    # folha da porta (sprite)
    w, h = x1 - x0, y1 - y0
    leaf = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(leaf)
    L = LINE + (255,)
    d.rectangle((0, 0, w - 1, h - 1), fill=(84, 54, 34, 255), outline=L, width=6)
    for row, (py0, py1) in enumerate(((60, 380), (430, 750), (800, 1150))):
        for px0, px1 in ((50, 268), (308, 526)):
            d.rectangle((px0, py0, px1, py1), fill=(96, 62, 40, 255), outline=(60, 38, 24, 255), width=6)
            d.rectangle((px0 + 18, py0 + 18, px1 - 18, py1 - 18), outline=(110, 74, 48, 255), width=3)
    d.ellipse((w / 2 - 14, 330, w / 2 + 14, 358), fill=(200, 200, 190, 255), outline=L, width=4)      # olho mágico
    d.ellipse((470, 600, 530, 660), fill=(200, 160, 70, 255), outline=L, width=5)                   # maçaneta
    d.rounded_rectangle((480, 470, 520, 540), 8, fill=(190, 150, 60, 255), outline=L, width=4)      # tranca
    d.line((420, 420, 470, 470), fill=(170, 170, 176, 255), width=6)                                 # corrente
    lf = np.asarray(leaf, np.float32)
    lf[..., :3] *= np.array((0.86, 0.9, 1.05), np.float32)
    Image.fromarray(np.clip(lf, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "porta_folha.png"))
    print("ok porta_folha")


if __name__ == "__main__":
    rua()
    sala()
    janela()
    quarto()
    hospital()
    porta()
