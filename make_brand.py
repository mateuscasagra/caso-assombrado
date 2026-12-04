# -*- coding: utf-8 -*-
"""Identidade visual do canal CAUSO ASSOMBRADO — logo (800x800) e banner do YouTube (2560x1440).

Estética: bonecos palito 2D (cabeça grande, olhos expressivos) sobre cenário noturno escuro e cinematográfico
(casa de interior com janela acesa, mata, neblina, lua), letreiro branco + amarelo com brilho, selo vermelho.
Tudo desenhado por código (sem imagens de terceiros). Uso: python make_brand.py
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "brand")
os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/"
YELLOW, WHITE, RED, BLACK = (255, 208, 40), (255, 255, 255), (214, 32, 40), (12, 10, 12)
SKIN, LINE = (240, 214, 178), (28, 22, 20)
RNG = np.random.default_rng(7)


# ------------------------------------------------------------------ utilidades
def lin_grad(w, h, stops):
    """gradiente vertical: stops = [(pos 0..1, (r,g,b)), ...]"""
    y = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 1, 3))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (y >= p0) & (y <= p1)
        f = np.clip((y - p0) / max(p1 - p0, 1e-6), 0, 1)
        out = np.where(m[..., None], np.array(c0) + (np.array(c1) - np.array(c0)) * f[..., None], out)
    return np.repeat(out, w, axis=1)


def radial(w, h, cx, cy, r, color, strength=1.0, power=2.0):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** power * strength
    return a[..., None] * np.array(color)[None, None, :], a


def smooth_noise(w, h, scale, octaves=4, seed=0):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale * 2 ** o))
        g = rng.random((s * h // w + 2, s + 2))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += np.asarray(im, np.float32) / 255 * amp
        tot += amp
        amp *= 0.5
    return acc / tot


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def glow_text(base, xy, text, font, fill, glow=(255, 190, 40), glow_r=28, glow_a=160, stroke=0, anchor="mm"):
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(xy, text, font=font, fill=glow + (glow_a,), anchor=anchor, stroke_width=stroke + 6,
                             stroke_fill=glow + (glow_a,))
    base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(glow_r)))
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 6, xy[1] + 10), text, font=font, fill=(0, 0, 0, 200), anchor=anchor,
                            stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(base).text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=BLACK)


# ------------------------------------------------------------------ cenário noturno
def night_scene(w, h, horizon=0.62, house_x=0.70, moon=(0.83, 0.18), seed=1):
    sky = lin_grad(w, h, [(0, (6, 9, 20)), (0.45, (16, 28, 46)), (horizon, (38, 52, 66)), (1, (10, 10, 12))])
    mc, _ = radial(w, h, moon[0] * w, moon[1] * h, 0.42 * w, (70, 90, 110), 0.9, 1.6)
    sky += mc
    # estrelas
    n = int(w * h / 9000)
    for _ in range(n):
        x, y = RNG.integers(0, w), RNG.integers(0, int(h * horizon * 0.8))
        sky[y, x] = np.maximum(sky[y, x], RNG.integers(90, 200))
    img = to_img(sky).convert("RGBA")
    d = ImageDraw.Draw(img)
    # lua
    mx, my, mr = moon[0] * w, moon[1] * h, 0.035 * w
    halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((mx - mr * 2.2, my - mr * 2.2, mx + mr * 2.2, my + mr * 2.2), fill=(190, 210, 230, 70))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(mr)))
    d.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(226, 232, 236))
    d.ellipse((mx - mr * 0.45, my - mr * 0.5, mx - mr * 0.15, my - mr * 0.2), fill=(205, 212, 218))
    d.ellipse((mx + mr * 0.2, my + mr * 0.1, mx + mr * 0.55, my + mr * 0.45), fill=(208, 215, 220))

    hy = int(h * horizon)
    # mata distante (silhueta recortada)
    def treeline(base_y, amp, color, rough, sd):
        rng = np.random.default_rng(sd)
        xs = np.arange(0, w + 8, 8)
        ys = base_y - amp * (0.5 + 0.5 * np.sin(xs / w * rng.uniform(3, 6) * math.pi + rng.uniform(0, 6)))
        ys -= rng.random(len(xs)) * rough
        pts = [(0, h)] + list(zip(xs.tolist(), ys.tolist())) + [(w, h)]
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).polygon(pts, fill=color)
        return lay.filter(ImageFilter.GaussianBlur(1.2))
    img.alpha_composite(treeline(hy - 0.02 * h, 0.07 * h, (20, 28, 34, 255), 0.03 * h, seed))
    # neblina distante
    fog = smooth_noise(w, h, 5, 4, seed + 3)
    band = np.exp(-((np.arange(h) - hy) / (0.10 * h)) ** 2)[:, None]
    fa = (fog * band * 150).astype(np.uint8)
    img.alpha_composite(Image.merge("RGBA", [Image.new("L", img.size, 150), Image.new("L", img.size, 165),
                                               Image.new("L", img.size, 175), Image.fromarray(fa)]))
    img.alpha_composite(treeline(hy + 0.03 * h, 0.12 * h, (9, 12, 14, 255), 0.05 * h, seed + 1))

    # casa de interior com janela acesa
    hx, hw, hh = house_x * w, 0.16 * w, 0.13 * h
    by = hy + 0.06 * h
    win_glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(win_glow)
    gd.ellipse((hx - hw * 0.9, by - hh * 1.5, hx + hw * 0.9, by + hh * 0.6), fill=(255, 150, 60, 70))
    img.alpha_composite(win_glow.filter(ImageFilter.GaussianBlur(0.05 * w)))
    d = ImageDraw.Draw(img)
    d.rectangle((hx - hw / 2, by - hh, hx + hw / 2, by), fill=(14, 13, 14))
    d.polygon([(hx - hw * 0.62, by - hh), (hx, by - hh * 1.75), (hx + hw * 0.62, by - hh)], fill=(10, 9, 10))
    # janelas e porta
    ww_, wh_ = hw * 0.16, hh * 0.32
    for ox in (-0.28, 0.28):
        x0, y0 = hx + ox * hw - ww_ / 2, by - hh * 0.72
        d.rectangle((x0, y0, x0 + ww_, y0 + wh_), fill=(255, 176, 80))
        d.line((x0 + ww_ / 2, y0, x0 + ww_ / 2, y0 + wh_), fill=(60, 30, 10), width=max(2, int(w / 900)))
        d.line((x0, y0 + wh_ / 2, x0 + ww_, y0 + wh_ / 2), fill=(60, 30, 10), width=max(2, int(w / 900)))
    d.rectangle((hx - hw * 0.07, by - hh * 0.62, hx + hw * 0.07, by), fill=(40, 22, 12))

    # chão / estrada de terra
    ground = lin_grad(w, h, [(0, (0, 0, 0)), (horizon, (22, 20, 18)), (1, (8, 7, 7))])
    gm = np.zeros((h, w), np.uint8)
    gm[hy + int(0.05 * h):] = 255
    gimg = to_img(ground).convert("RGBA")
    gimg.putalpha(Image.fromarray(gm).filter(ImageFilter.GaussianBlur(0.02 * h)))
    img.alpha_composite(gimg)
    road = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(road).polygon([(hx - hw * 0.05, by), (hx + hw * 0.05, by), (w * 0.62, h), (w * 0.18, h)],
                                 fill=(48, 40, 32, 200))
    img.alpha_composite(road.filter(ImageFilter.GaussianBlur(0.01 * w)))
    # neblina rasteira
    fog2 = smooth_noise(w, h, 3, 4, seed + 9)
    band2 = np.clip((np.arange(h) - hy) / (0.3 * h), 0, 1)[:, None] * np.exp(-((np.arange(h) - h * 0.85) / (0.25 * h)) ** 2)[:, None]
    fa2 = (np.clip(fog2 - 0.35, 0, 1) * band2 * 230).astype(np.uint8)
    img.alpha_composite(Image.merge("RGBA", [Image.new("L", img.size, 120), Image.new("L", img.size, 130),
                                               Image.new("L", img.size, 140), Image.fromarray(fa2)]))
    return img


def finish(img, vignette=0.75, grain=6):
    w, h = img.size
    arr = np.asarray(img.convert("RGB"), np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    arr *= (1 - vignette * np.clip(d, 0, 1) ** 2.2)[..., None]
    arr += RNG.normal(0, grain, arr.shape[:2])[..., None]
    return to_img(arr)


# ------------------------------------------------------------------ bonecos palito
def stick_person(img, x, y, s, shirt=(70, 110, 160), pants=(60, 50, 40), hat=False, lamp=False, scared=True):
    """(x, y) = pés; s = altura total em px."""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lw = max(3, int(s * 0.012))
    head_r = s * 0.17
    hcx, hcy = x, y - s + head_r
    body_top, body_bot = hcy + head_r * 0.85, y - s * 0.30
    # sombra no chão
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((x - s * 0.2, y - s * 0.03, x + s * 0.2, y + s * 0.03), fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s * 0.02)))
    # pernas (palito)
    for dx in (-0.06, 0.06):
        d.line((x + dx * s * 0.6, body_bot, x + dx * s, y), fill=LINE, width=lw)
        d.ellipse((x + dx * s - s * 0.035, y - s * 0.02, x + dx * s + s * 0.035, y + s * 0.01), fill=LINE)
    # corpo (camisa trapezoidal)
    d.polygon([(x - s * 0.09, body_top), (x + s * 0.09, body_top), (x + s * 0.13, body_bot), (x - s * 0.13, body_bot)],
              fill=shirt, outline=LINE, width=lw)
    d.rectangle((x - s * 0.13, body_bot - s * 0.035, x + s * 0.13, body_bot), fill=pants, outline=LINE, width=lw)
    # braços (palito): um levantado de medo, outro segurando lampião
    ax, ay = x - s * 0.08, body_top + s * 0.05
    d.line((ax, ay, x - s * 0.25, body_top - s * 0.06), fill=LINE, width=lw)
    d.line((x - s * 0.25, body_top - s * 0.06, x - s * 0.21, body_top - s * 0.17), fill=LINE, width=lw)
    bx = x + s * 0.08
    hand = (x + s * 0.26, body_top + s * 0.22)
    d.line((bx, ay, hand[0], hand[1]), fill=LINE, width=lw)
    img.alpha_composite(lay)
    if lamp:
        lx, ly = hand[0], hand[1] + s * 0.02
        gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse((lx - s * 0.5, ly - s * 0.45, lx + s * 0.5, ly + s * 0.55), fill=(255, 160, 60, 110))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(s * 0.18)))
        d2 = ImageDraw.Draw(img)
        d2.line((lx, ly - s * 0.02, lx, ly + s * 0.03), fill=LINE, width=lw)
        d2.rounded_rectangle((lx - s * 0.04, ly + s * 0.03, lx + s * 0.04, ly + s * 0.13), s * 0.015, fill=(255, 200, 110),
                             outline=LINE, width=lw)
        d2.ellipse((lx - s * 0.018, ly + s * 0.06, lx + s * 0.018, ly + s * 0.1), fill=(255, 245, 210))
    # cabeça
    d = ImageDraw.Draw(img)
    d.ellipse((hcx - head_r, hcy - head_r, hcx + head_r, hcy + head_r), fill=SKIN, outline=LINE, width=lw)
    face(img, hcx, hcy, head_r, lw, scared)
    if hat:   # chapéu de palha
        d.ellipse((hcx - head_r * 1.45, hcy - head_r * 0.98, hcx + head_r * 1.45, hcy - head_r * 0.52),
                  fill=(214, 172, 92), outline=LINE, width=lw)
        d.chord((hcx - head_r * 0.8, hcy - head_r * 1.55, hcx + head_r * 0.8, hcy - head_r * 0.35), 180, 360,
                fill=(224, 184, 104), outline=LINE, width=lw)
        d.line((hcx - head_r * 0.78, hcy - head_r * 0.82, hcx + head_r * 0.78, hcy - head_r * 0.82),
               fill=(150, 40, 30), width=lw * 2)


def face(img, cx, cy, r, lw, scared=True):
    d = ImageDraw.Draw(img)
    ex, ey, er = r * 0.36, -r * 0.05, r * 0.24
    for sgn in (-1, 1):
        x0 = cx + sgn * ex
        d.ellipse((x0 - er, cy + ey - er, x0 + er, cy + ey + er), fill=WHITE, outline=LINE, width=lw)
        pr = er * 0.42
        px = x0 + er * 0.35   # olhando de lado, desconfiado
        d.ellipse((px - pr, cy + ey - pr, px + pr, cy + ey + pr), fill=LINE)
        d.ellipse((px - pr * 0.35, cy + ey - pr * 0.6, px + pr * 0.1, cy + ey - pr * 0.15), fill=WHITE)
        # sobrancelha levantada
        d.line((x0 - er * 0.9, cy + ey - er * 1.35 - sgn * er * 0.2, x0 + er * 0.9, cy + ey - er * 1.35 + sgn * er * 0.2),
               fill=LINE, width=lw)
    if scared:
        d.ellipse((cx - r * 0.17, cy + r * 0.35, cx + r * 0.17, cy + r * 0.68), fill=(70, 20, 25), outline=LINE, width=lw)
        d.chord((cx - r * 0.12, cy + r * 0.5, cx + r * 0.12, cy + r * 0.7), 0, 180, fill=(220, 90, 100))
        # gota de suor
        sx, sy = cx + r * 0.78, cy - r * 0.45
        d.polygon([(sx, sy - r * 0.28), (sx - r * 0.12, sy), (sx + r * 0.12, sy)], fill=(90, 180, 255))
        d.ellipse((sx - r * 0.12, sy - r * 0.1, sx + r * 0.12, sy + r * 0.14), fill=(90, 180, 255))
        d.ellipse((sx - r * 0.05, sy - r * 0.05, sx, sy + r * 0.02), fill=(220, 240, 255))


def ghoul(img, x, y, s, eyes_only=False):
    """vulto: cabeça escura, olhos brancos brilhando e sorriso de dentes pontudos. (x,y) = centro da cabeça."""
    r = s * 0.5
    if not eyes_only:
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.ellipse((x - r, y - r, x + r, y + r), fill=(32, 30, 34, 245))
        ld.polygon([(x - r * 0.75, y + r * 0.6), (x + r * 0.75, y + r * 0.6), (x + r * 1.3, y + r * 4), (x - r * 1.3, y + r * 4)],
                   fill=(22, 20, 24, 235))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r * 0.04)))
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    for sgn in (-1, 1):
        gd.ellipse((x + sgn * r * 0.38 - r * 0.32, y - r * 0.42, x + sgn * r * 0.38 + r * 0.32, y + r * 0.2),
                   fill=(255, 250, 230, 200))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(r * 0.22)))
    d = ImageDraw.Draw(img)
    for sgn in (-1, 1):
        d.ellipse((x + sgn * r * 0.38 - r * 0.15, y - r * 0.25, x + sgn * r * 0.38 + r * 0.15, y + r * 0.03), fill=(255, 255, 245))
    if not eyes_only:
        mw, my0 = r * 0.62, y + r * 0.28
        d.chord((x - mw, my0 - r * 0.25, x + mw, my0 + r * 0.38), 0, 180, fill=(18, 6, 8))
        n = 9
        for i in range(n):
            tx = x - mw * 0.92 + i * (mw * 1.84 / (n - 1))
            d.polygon([(tx - r * 0.07, my0 + r * 0.05), (tx + r * 0.07, my0 + r * 0.05), (tx, my0 + r * 0.22)], fill=(240, 236, 220))
            d.polygon([(tx - r * 0.06, my0 + r * 0.36), (tx + r * 0.06, my0 + r * 0.36), (tx, my0 + r * 0.22)], fill=(230, 226, 210))


def stamp(img, cx, cy, text, size, angle=-8):
    f = ImageFont.truetype(F + "seguibl.ttf", size)
    tmp = ImageDraw.Draw(img)
    l, t, r_, b = tmp.textbbox((0, 0), text, font=f)
    pw, ph = int(r_ - l + size * 0.9), int(b - t + size * 0.6)
    lay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((0, 0, pw - 1, ph - 1), int(size * 0.22), fill=RED + (255,))
    ld.text((pw / 2, ph / 2), text, font=f, fill=WHITE, anchor="mm")
    lay = lay.rotate(angle, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


# ------------------------------------------------------------------ banner 2560x1440
def banner():
    S = 2
    W, H = 2560 * S, 1440 * S
    img = night_scene(W, H, horizon=0.66, house_x=0.78, moon=(0.70, 0.30), seed=3)
    # vultos na mata (olhos brilhando)
    ghoul(img, int(0.865 * W), int(0.555 * H), 70 * S)
    ghoul(img, int(0.93 * W), int(0.60 * H), 48 * S)
    ghoul(img, int(0.255 * W), int(0.585 * H), 34 * S, eyes_only=True)
    ghoul(img, int(0.12 * W), int(0.56 * H), 26 * S, eyes_only=True)
    # escurece o miolo para o letreiro
    arr = np.asarray(img, np.float32)
    _, a = radial(W, H, W / 2, H / 2, 0.36 * W, (0, 0, 0), 0.55, 1.2)
    arr[..., :3] *= (1 - a)[..., None]
    img = Image.fromarray(arr.astype(np.uint8), "RGBA")
    # caipira com lampião (dentro da área segura, à esquerda do título)
    stick_person(img, int(0.255 * W), int(0.655 * H), 330 * S, shirt=(180, 70, 50), pants=(70, 60, 50), hat=True, lamp=True)
    # letreiro (área segura: 1546x423 no centro)
    cx = int(0.54 * W)
    glow_text(img, (cx, int(0.445 * H)), "CAUSO", ImageFont.truetype(F + "seguibl.ttf", 150 * S), WHITE,
              glow=(255, 255, 255), glow_r=20 * S, glow_a=70)
    glow_text(img, (cx, int(0.545 * H)), "ASSOMBRADO", ImageFont.truetype(F + "seguibl.ttf", 132 * S), YELLOW,
              glow=(255, 170, 30), glow_r=26 * S, glow_a=150)
    glow_text(img, (cx, int(0.628 * H)), "casos reais de terror do Brasil  •  animados",
              ImageFont.truetype(F + "seguisb.ttf", 40 * S), (235, 230, 220), glow=(0, 0, 0), glow_r=6 * S, glow_a=0)
    stamp(img, int(cx + 470 * S), int(0.385 * H), "CASO REAL", 38 * S, angle=-9)
    img = finish(img, 0.7, 5).resize((2560, 1440), Image.LANCZOS)
    img.save(os.path.join(OUT, "banner_2560x1440.png"), optimize=True)
    # prévia com as áreas de corte (TV / desktop / celular)
    pv = img.convert("RGBA")
    d = ImageDraw.Draw(pv)
    d.rectangle((507, 508, 2053, 931), outline=(0, 255, 0, 255), width=4)          # seguro p/ todos
    d.rectangle((0, 508 - 0, 2560, 931), outline=(0, 160, 255, 255), width=2)
    pv.convert("RGB").resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, "_preview_banner_areas.png"))


# ------------------------------------------------------------------ logo 800x800 (aparece em círculo)
def logo():
    S = 2
    W = 800 * S
    img = night_scene(W, W, horizon=0.78, house_x=0.5, moon=(0.78, 0.2), seed=11)
    img = img.filter(ImageFilter.GaussianBlur(3 * S))
    ghoul(img, int(0.22 * W), int(0.30 * W), 70 * S, eyes_only=True)
    ghoul(img, int(0.80 * W), int(0.42 * W), 54 * S, eyes_only=True)
    # rosto grande do caipira assustado (só cabeça + chapéu)
    d = ImageDraw.Draw(img)
    cx, cy, r = W * 0.5, W * 0.56, W * 0.27
    lw = int(W * 0.012)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((cx - r * 1.1, cy - r * 0.95, cx + r * 1.1, cy + r * 1.25), fill=(0, 0, 0, 170))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(r * 0.15)))
    lg = Image.new("RGBA", img.size, (0, 0, 0, 0))   # luz do lampião vinda de baixo
    ImageDraw.Draw(lg).ellipse((cx - r * 1.4, cy - r * 0.4, cx + r * 1.4, cy + r * 2.0), fill=(255, 150, 60, 90))
    img.alpha_composite(lg.filter(ImageFilter.GaussianBlur(r * 0.4)))
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=SKIN, outline=LINE, width=lw)
    face(img, cx, cy, r, lw, scared=True)
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r * 1.5, cy - r * 1.0, cx + r * 1.5, cy - r * 0.5), fill=(214, 172, 92), outline=LINE, width=lw)
    d.chord((cx - r * 0.82, cy - r * 1.6, cx + r * 0.82, cy - r * 0.35), 180, 360, fill=(224, 184, 104), outline=LINE, width=lw)
    d.line((cx - r * 0.8, cy - r * 0.84, cx + r * 0.8, cy - r * 0.84), fill=(150, 40, 30), width=lw * 2)
    # faixa com o nome
    f = ImageFont.truetype(F + "seguibl.ttf", 74 * S)
    by = int(W * 0.865)
    band = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(band).rounded_rectangle((W * 0.14, by - 62 * S, W * 0.86, by + 62 * S), 20 * S, fill=(14, 10, 10, 235),
                                           outline=YELLOW + (255,), width=5 * S)
    img.alpha_composite(band)
    ImageDraw.Draw(img).text((W / 2, by), "CAUSO", font=f, fill=YELLOW, anchor="mm")
    img = finish(img, 0.55, 4).resize((800, 800), Image.LANCZOS)
    img.save(os.path.join(OUT, "logo_800x800.png"), optimize=True)
    # prévia redonda como aparece no YouTube
    m = Image.new("L", (800, 800), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 799, 799), fill=255)
    pv = Image.new("RGBA", (800, 800), (24, 24, 24, 255))
    pv.paste(img, (0, 0), m)
    pv.convert("RGB").save(os.path.join(OUT, "_preview_logo_round.png"))


if __name__ == "__main__":
    banner()
    logo()
    print("ok:", OUT)
