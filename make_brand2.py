# -*- coding: utf-8 -*-
"""CASO ASSOMBRADO — logo (800x800) e banner (2560x1440).

Cenários: gerados por IA (Figma, brand/ai/*.png). Por cima, desenhados em código no estilo "boneco palito"
(cabeça grande, contorno grosso, olhos expressivos): caipira com lampião, mulher assustada, vulto com olhos
brilhando e dentes pontudos, letreiro Poppins branco/amarelo com brilho e selo vermelho "CASO REAL".
"""
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "brand")
FONT = os.path.join(B, "fonts")
YELLOW, WHITE, RED, LINE = (255, 204, 32), (255, 255, 255), (220, 30, 38), (24, 18, 16)
SKIN, SKIN_D = (246, 220, 186), (214, 172, 132)
RNG = np.random.default_rng(3)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT, f"Poppins-{name}.ttf"), int(size))


def layer(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def blur_comp(base, lay, r):
    base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r)) if r else lay)


def glow(base, box, color, alpha, r, shape="ellipse"):
    lay = layer(base.size)
    getattr(ImageDraw.Draw(lay), shape)(box, fill=color + (alpha,))
    blur_comp(base, lay, r)


def shade_fill(base, mask, top, bottom):
    """preenche a máscara com gradiente vertical (top -> bottom)"""
    l, t, r, b = mask.getbbox()
    h = b - t
    g = np.zeros((base.size[1], base.size[0], 4), np.uint8)
    yy = np.clip((np.arange(base.size[1]) - t) / max(h, 1), 0, 1)[:, None]
    for i in range(3):
        g[..., i] = (top[i] + (bottom[i] - top[i]) * yy).astype(np.uint8)
    g[..., 3] = np.asarray(mask)
    base.alpha_composite(Image.fromarray(g, "RGBA"))


# ------------------------------------------------------------------ rosto
def face(img, cx, cy, r, lw, look=0.35, mood="scared"):
    d = ImageDraw.Draw(img)
    ex, ey, er = r * 0.37, -r * 0.02, r * 0.25
    for sgn in (-1, 1):
        x0 = cx + sgn * ex
        d.ellipse((x0 - er, cy + ey - er * 1.1, x0 + er, cy + ey + er * 1.1), fill=WHITE, outline=LINE, width=lw)
        pr = er * 0.46
        px, py = x0 + er * look, cy + ey + er * 0.05
        d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=LINE)
        d.ellipse((px - pr * 0.55, py - pr * 0.65, px - pr * 0.05, py - pr * 0.15), fill=WHITE)
        # sobrancelha em "/\" (medo)
        d.line((x0 - er * 0.95, cy + ey - er * 1.55 + sgn * er * 0.32 * (-1),
                x0 + er * 0.95, cy + ey - er * 1.55 - sgn * er * 0.32 * (-1)), fill=LINE, width=int(lw * 1.25))
    # bochechas
    for sgn in (-1, 1):
        glow(img, (cx + sgn * r * 0.62 - r * 0.16, cy + r * 0.28 - r * 0.08, cx + sgn * r * 0.62 + r * 0.16,
                   cy + r * 0.28 + r * 0.08), (235, 120, 110), 90, r * 0.05)
    d = ImageDraw.Draw(img)
    if mood == "scared":
        mw, mt, mb = r * 0.2, cy + r * 0.38, cy + r * 0.74
        d.ellipse((cx - mw, mt, cx + mw, mb), fill=(78, 18, 26), outline=LINE, width=lw)
        d.chord((cx - mw * 0.75, mt + (mb - mt) * 0.45, cx + mw * 0.75, mb - lw * 0.6), 0, 180, fill=(232, 96, 108))
        d.rectangle((cx - mw * 0.55, mt + lw * 0.6, cx + mw * 0.55, mt + (mb - mt) * 0.18), fill=(250, 250, 245))
    # gotas de suor
    for k, (sx, sy, s) in enumerate([(cx + r * 0.82, cy - r * 0.5, 1.0), (cx - r * 0.9, cy - r * 0.25, 0.7)]):
        rr = r * 0.13 * s
        d.polygon([(sx, sy - rr * 2.3), (sx - rr, sy), (sx + rr, sy)], fill=(96, 186, 255))
        d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr * 1.1), fill=(96, 186, 255), outline=(40, 110, 190), width=max(1, lw // 3))
        d.ellipse((sx - rr * 0.45, sy - rr * 0.4, sx - rr * 0.05, sy + rr * 0.05), fill=(225, 245, 255))


def head(img, cx, cy, r, lw, warm_side=1):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    shade_fill(img, m, SKIN, SKIN_D)
    # luz quente do lampião de um lado, sombra fria do outro
    lay = layer(img.size)
    ImageDraw.Draw(lay).ellipse((cx + warm_side * r * 0.25 - r * 0.9, cy - r * 0.6, cx + warm_side * r * 0.25 + r * 0.9, cy + r * 1.1),
                                fill=(255, 170, 80, 70))
    lay = lay.filter(ImageFilter.GaussianBlur(r * 0.25))
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), m))
    img.alpha_composite(lay)
    ImageDraw.Draw(img).ellipse((cx - r, cy - r, cx + r, cy + r), outline=LINE, width=lw)


def straw_hat(img, cx, cy, r, lw):
    d = ImageDraw.Draw(img)
    brim = (cx - r * 1.55, cy - r * 1.02, cx + r * 1.55, cy - r * 0.46)
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse(brim, fill=255)
    shade_fill(img, m, (234, 192, 110), (176, 128, 60))
    crown = (cx - r * 0.82, cy - r * 1.62, cx + r * 0.82, cy - r * 0.4)
    m2 = Image.new("L", img.size, 0)
    ImageDraw.Draw(m2).chord(crown, 180, 360, fill=255)
    shade_fill(img, m2, (240, 202, 122), (196, 148, 74))
    d = ImageDraw.Draw(img)
    # trama da palha
    for i in range(-6, 7):
        x = cx + i * r * 0.22
        d.line((x, brim[1] + r * 0.12, x + r * 0.08, brim[3] - r * 0.1), fill=(160, 112, 50), width=max(1, lw // 3))
    for i in range(-3, 4):
        x = cx + i * r * 0.2
        d.line((x, crown[1] + r * 0.2, x + r * 0.05, cy - r * 1.0), fill=(170, 120, 56), width=max(1, lw // 3))
    d.ellipse(brim, outline=LINE, width=lw)
    d.chord(crown, 180, 360, outline=LINE, width=lw)
    d.rectangle((cx - r * 0.8, cy - r * 0.98, cx + r * 0.8, cy - r * 0.8), fill=(150, 34, 30), outline=LINE, width=max(1, lw // 2))


def lantern(img, x, y, s, lw):
    """(x, y) = ponto da alça; s = altura"""
    glow(img, (x - s * 3.2, y - s * 2.4, x + s * 3.2, y + s * 4.0), (255, 150, 50), 95, s * 1.1)
    glow(img, (x - s * 1.1, y - s * 0.2, x + s * 1.1, y + s * 2.0), (255, 200, 110), 150, s * 0.35)
    d = ImageDraw.Draw(img)
    d.arc((x - s * 0.35, y - s * 0.25, x + s * 0.35, y + s * 0.45), 180, 360, fill=LINE, width=lw)
    d.polygon([(x - s * 0.32, y + s * 0.15), (x + s * 0.32, y + s * 0.15), (x + s * 0.22, y + s * 0.3), (x - s * 0.22, y + s * 0.3)],
              fill=(60, 50, 44), outline=LINE)
    d.rounded_rectangle((x - s * 0.28, y + s * 0.3, x + s * 0.28, y + s * 0.95), s * 0.1, fill=(255, 214, 140), outline=LINE, width=lw)
    d.ellipse((x - s * 0.1, y + s * 0.45, x + s * 0.1, y + s * 0.8), fill=(255, 250, 220))
    d.rectangle((x - s * 0.34, y + s * 0.95, x + s * 0.34, y + s * 1.08), fill=(60, 50, 44), outline=LINE)


# ------------------------------------------------------------------ personagens de corpo inteiro
def caipira(img, x, y, H, lamp=True):
    lw = max(3, int(H * 0.014))
    r = H * 0.2
    cx, cy = x, y - H + r * 1.35
    sh_y, hip_y = cy + r * 0.92, y - H * 0.24
    # sombra
    glow(img, (x - H * 0.24, y - H * 0.03, x + H * 0.24, y + H * 0.035), (0, 0, 0), 190, H * 0.02)
    d = ImageDraw.Draw(img)
    # pernas + botinas
    for dx in (-1, 1):
        d.line((x + dx * H * 0.05, hip_y, x + dx * H * 0.075, y - H * 0.02), fill=LINE, width=lw)
        d.ellipse((x + dx * H * 0.075 - H * 0.045 + dx * H * 0.02, y - H * 0.04, x + dx * H * 0.075 + H * 0.045 + dx * H * 0.02, y + H * 0.005),
                  fill=(70, 42, 26), outline=LINE, width=max(1, lw // 2))
    # bermuda
    pants = [(x - H * 0.135, hip_y - H * 0.06), (x + H * 0.135, hip_y - H * 0.06), (x + H * 0.13, hip_y + H * 0.06), (x - H * 0.13, hip_y + H * 0.06)]
    pm = Image.new("L", img.size, 0)
    ImageDraw.Draw(pm).polygon(pants, fill=255)
    shade_fill(img, pm, (78, 102, 140), (40, 54, 80))
    ImageDraw.Draw(img).polygon(pants, outline=LINE, width=lw)
    ImageDraw.Draw(img).line((x, hip_y - H * 0.01, x, hip_y + H * 0.06), fill=LINE, width=max(1, lw // 2))
    # camisa xadrez
    body = [(x - H * 0.085, sh_y), (x + H * 0.085, sh_y), (x + H * 0.14, hip_y - H * 0.04), (x - H * 0.14, hip_y - H * 0.04)]
    bm = Image.new("L", img.size, 0)
    ImageDraw.Draw(bm).polygon(body, fill=255)
    shade_fill(img, bm, (210, 62, 48), (140, 34, 28))
    plaid = layer(img.size)
    pd = ImageDraw.Draw(plaid)
    step = H * 0.045
    for i in range(-8, 9):
        pd.line((x + i * step, sh_y, x + i * step, hip_y), fill=(60, 10, 10, 90), width=max(2, lw // 2))
    for j in range(0, 12):
        yy = sh_y + j * step
        pd.line((x - H * 0.2, yy, x + H * 0.2, yy), fill=(255, 210, 190, 60), width=max(2, lw // 2))
    plaid.putalpha(ImageChops.multiply(plaid.getchannel("A"), bm))
    img.alpha_composite(plaid)
    d = ImageDraw.Draw(img)
    d.polygon(body, outline=LINE, width=lw)
    d.line((x, sh_y + H * 0.01, x, hip_y - H * 0.05), fill=(90, 20, 16), width=max(1, lw // 2))
    for k in range(3):
        by_ = sh_y + H * 0.05 + k * H * 0.08
        d.ellipse((x - lw * 0.7, by_ - lw * 0.7, x + lw * 0.7, by_ + lw * 0.7), fill=(240, 230, 210))
    # braço esquerdo levantado (mão na cabeça, assustado)
    d.line((x - H * 0.08, sh_y + H * 0.03, x - H * 0.24, sh_y - H * 0.04), fill=LINE, width=lw)
    d.line((x - H * 0.24, sh_y - H * 0.04, x - H * 0.2, sh_y - H * 0.17), fill=LINE, width=lw)
    d.ellipse((x - H * 0.2 - lw * 1.6, sh_y - H * 0.17 - lw * 1.6, x - H * 0.2 + lw * 1.6, sh_y - H * 0.17 + lw * 1.6), fill=SKIN, outline=LINE, width=max(1, lw // 2))
    # braço direito segurando o lampião
    hx, hy = x + H * 0.27, sh_y + H * 0.2
    d.line((x + H * 0.08, sh_y + H * 0.03, x + H * 0.2, sh_y + H * 0.13), fill=LINE, width=lw)
    d.line((x + H * 0.2, sh_y + H * 0.13, hx, hy), fill=LINE, width=lw)
    if lamp:
        lantern(img, hx, hy + lw, H * 0.12, max(2, lw // 1))
    d = ImageDraw.Draw(img)
    d.ellipse((hx - lw * 1.6, hy - lw * 1.6, hx + lw * 1.6, hy + lw * 1.6), fill=SKIN, outline=LINE, width=max(1, lw // 2))
    head(img, cx, cy, r, lw, warm_side=1)
    face(img, cx, cy, r, lw, look=-0.35)
    straw_hat(img, cx, cy, r, lw)


def mulher(img, x, y, H):
    lw = max(3, int(H * 0.014))
    r = H * 0.2
    cx, cy = x, y - H + r * 1.05
    sh_y = cy + r * 0.92
    glow(img, (x - H * 0.22, y - H * 0.03, x + H * 0.22, y + H * 0.035), (0, 0, 0), 190, H * 0.02)
    d = ImageDraw.Draw(img)
    # cabelo atrás
    hm = Image.new("L", img.size, 0)
    ImageDraw.Draw(hm).rounded_rectangle((cx - r * 1.12, cy - r * 1.1, cx + r * 1.12, cy + r * 2.0), int(r * 0.9), fill=255)
    shade_fill(img, hm, (52, 32, 24), (28, 16, 12))
    ImageDraw.Draw(img).rounded_rectangle((cx - r * 1.12, cy - r * 1.1, cx + r * 1.12, cy + r * 2.0), int(r * 0.9), outline=LINE, width=lw)
    for dx in (-1, 1):
        ImageDraw.Draw(img).line((x + dx * H * 0.04, y - H * 0.12, x + dx * H * 0.05, y - H * 0.02), fill=LINE, width=lw)
        ImageDraw.Draw(img).ellipse((x + dx * H * 0.05 - H * 0.04, y - H * 0.04, x + dx * H * 0.05 + H * 0.04, y), fill=(120, 30, 40), outline=LINE, width=max(1, lw // 2))
    # vestido longo
    dress = [(x - H * 0.08, sh_y), (x + H * 0.08, sh_y), (x + H * 0.19, y - H * 0.11), (x - H * 0.19, y - H * 0.11)]
    dm = Image.new("L", img.size, 0)
    ImageDraw.Draw(dm).polygon(dress, fill=255)
    shade_fill(img, dm, (40, 150, 150), (18, 82, 86))
    d = ImageDraw.Draw(img)
    for k in range(9):   # bolinhas do vestido
        px_ = x + (RNG.random() - 0.5) * H * 0.22
        py_ = sh_y + H * 0.08 + RNG.random() * (y - H * 0.16 - sh_y - H * 0.08)
        d.ellipse((px_ - lw, py_ - lw, px_ + lw, py_ + lw), fill=(250, 220, 120))
    d.polygon(dress, outline=LINE, width=lw)
    d.line((x - H * 0.19, y - H * 0.13, x + H * 0.19, y - H * 0.13), fill=(250, 210, 90), width=max(2, lw))
    # braços: mãos juntas no peito (medo)
    for dx in (-1, 1):
        d.line((x + dx * H * 0.075, sh_y + H * 0.03, x + dx * H * 0.13, sh_y + H * 0.16), fill=LINE, width=lw)
        d.line((x + dx * H * 0.13, sh_y + H * 0.16, x + dx * H * 0.02, sh_y + H * 0.11), fill=LINE, width=lw)
    d.ellipse((x - lw * 2.2, sh_y + H * 0.11 - lw * 1.8, x + lw * 2.2, sh_y + H * 0.11 + lw * 1.8), fill=SKIN, outline=LINE, width=max(1, lw // 2))
    head(img, cx, cy, r, lw, warm_side=1)
    # franja
    d = ImageDraw.Draw(img)
    d.chord((cx - r * 1.02, cy - r * 1.08, cx + r * 1.02, cy - r * 0.05), 180, 360, fill=(46, 28, 20), outline=LINE, width=lw)
    face(img, cx, cy + r * 0.08, r * 0.95, lw, look=0.35)
    d = ImageDraw.Draw(img)
    for dx in (-1, 1):   # brincos dourados
        d.ellipse((cx + dx * r * 1.0 - r * 0.1, cy + r * 0.25, cx + dx * r * 1.0 + r * 0.1, cy + r * 0.45), outline=(240, 190, 60), width=lw)


def vulto(img, x, y, s, body=True):
    """(x, y) = centro da cabeça"""
    r = s * 0.5
    if body:
        lay = layer(img.size)
        ld = ImageDraw.Draw(lay)
        ld.polygon([(x - r * 0.8, y + r * 0.4), (x + r * 0.8, y + r * 0.4), (x + r * 1.5, y + r * 4.5), (x - r * 1.5, y + r * 4.5)], fill=(8, 8, 10, 235))
        ld.ellipse((x - r, y - r, x + r, y + r), fill=(20, 19, 22, 250))
        blur_comp(img, lay, r * 0.05)
    gl = layer(img.size)
    gd = ImageDraw.Draw(gl)
    for sgn in (-1, 1):
        gd.ellipse((x + sgn * r * 0.4 - r * 0.38, y - r * 0.5, x + sgn * r * 0.4 + r * 0.38, y + r * 0.22), fill=(255, 245, 210, 210))
    blur_comp(img, gl, r * 0.24)
    d = ImageDraw.Draw(img)
    for sgn in (-1, 1):
        d.ellipse((x + sgn * r * 0.4 - r * 0.17, y - r * 0.27, x + sgn * r * 0.4 + r * 0.17, y + r * 0.02), fill=(255, 255, 248))
    if body:
        mw, my0 = r * 0.66, y + r * 0.3
        d.chord((x - mw, my0 - r * 0.28, x + mw, my0 + r * 0.42), 0, 180, fill=(30, 6, 8))
        n = 10
        for i in range(n):
            tx = x - mw * 0.9 + i * (mw * 1.8 / (n - 1))
            d.polygon([(tx - r * 0.07, my0 + r * 0.06), (tx + r * 0.07, my0 + r * 0.06), (tx, my0 + r * 0.26)], fill=(244, 240, 226))
        for i in range(n - 1):
            tx = x - mw * 0.8 + i * (mw * 1.6 / (n - 2))
            d.polygon([(tx - r * 0.06, my0 + r * 0.4), (tx + r * 0.06, my0 + r * 0.4), (tx, my0 + r * 0.24)], fill=(226, 222, 208))


# ------------------------------------------------------------------ texto
def big_text(img, xy, text, f, fill, glow_c, glow_a=150, glow_r=30, stroke=0, anchor="mm"):
    lay = layer(img.size)
    ImageDraw.Draw(lay).text(xy, text, font=f, fill=glow_c + (glow_a,), anchor=anchor, stroke_width=stroke + int(f.size * 0.06),
                             stroke_fill=glow_c + (glow_a,))
    blur_comp(img, lay, glow_r)
    sh = layer(img.size)
    ImageDraw.Draw(sh).text((xy[0] + f.size * 0.03, xy[1] + f.size * 0.06), text, font=f, fill=(0, 0, 0, 220), anchor=anchor,
                            stroke_width=stroke + int(f.size * 0.04), stroke_fill=(0, 0, 0, 220))
    blur_comp(img, sh, f.size * 0.06)
    ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(10, 8, 8))


def stamp(img, cx, cy, text, size, angle=-8):
    f = font("Black", size)
    l, t, r_, b = ImageDraw.Draw(img).textbbox((0, 0), text, font=f)
    pw, ph = int(r_ - l + size * 1.0), int(b - t + size * 0.7)
    lay = layer((pw + 40, ph + 40))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((20, 20, 20 + pw, 20 + ph), int(size * 0.25), fill=RED + (255,), outline=(255, 255, 255, 255), width=max(3, size // 12))
    ld.text((20 + pw / 2, 20 + ph / 2 + size * 0.04), text, font=f, fill=WHITE, anchor="mm")
    lay = lay.rotate(angle, expand=True, resample=Image.BICUBIC)
    sh = layer(img.size)
    sh.alpha_composite(Image.new("RGBA", lay.size, (0, 0, 0, 160)).convert("RGBA"), (0, 0))
    glow(img, (cx - pw * 0.55, cy - ph * 0.5, cx + pw * 0.55, cy + ph * 0.7), (0, 0, 0), 150, size * 0.3, "rectangle")
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def grade(img, vignette=0.6, grain=5):
    w, h = img.size
    arr = np.asarray(img.convert("RGB"), np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    arr *= (1 - vignette * np.clip(d, 0, 1) ** 2.4)[..., None]
    arr += RNG.normal(0, grain, (h, w))[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ banner
def banner():
    S = 2
    W, H = 2560 * S, 1440 * S
    bg = Image.open(os.path.join(B, "ai", "bg_banner.png")).convert("RGB").resize((W, H), Image.LANCZOS)
    bg = bg.filter(ImageFilter.UnsharpMask(3, 60, 2))
    bg = ImageEnhance.Brightness(bg).enhance(1.12)
    img = bg.convert("RGBA")
    # escurece o miolo para o letreiro
    lay = layer(img.size)
    ImageDraw.Draw(lay).ellipse((W * 0.2, H * 0.3, W * 0.8, H * 0.72), fill=(0, 0, 0, 120))
    blur_comp(img, lay, W * 0.06)
    # vulto na porta da casa (porta: x≈1050/1536, y≈450/864)
    vulto(img, int(W * 0.80), int(H * 0.555), int(W * 0.032))
    # olhos na mata
    vulto(img, int(W * 0.06), int(H * 0.47), int(W * 0.012), body=False)
    vulto(img, int(W * 0.93), int(H * 0.40), int(W * 0.010), body=False)
    vulto(img, int(W * 0.47), int(H * 0.52), int(W * 0.008), body=False)
    # personagens na estrada / no mato (dentro da área segura 507–2053 x 508–931)
    caipira(img, int(W * 0.255), int(H * 0.655), int(H * 0.30))
    mulher(img, int(W * 0.205), int(H * 0.648), int(H * 0.25))
    # letreiro
    cx = int(W * 0.555)
    big_text(img, (cx, int(H * 0.428)), "CASO", font("Black", 170 * S), WHITE, (255, 255, 255), 60, 22 * S)
    big_text(img, (cx, int(H * 0.535)), "ASSOMBRADO", font("Black", 146 * S), YELLOW, (255, 150, 20), 160, 30 * S)
    big_text(img, (cx, int(H * 0.617)), "casos reais de terror do Brasil  •  animados", font("SemiBold", 40 * S),
             (238, 232, 222), (0, 0, 0), 0, 1)
    stamp(img, int(cx + 330 * S), int(H * 0.37), "CASO REAL", 40 * S, angle=-9)
    out = grade(img, 0.55, 4).resize((2560, 1440), Image.LANCZOS)
    out.save(os.path.join(B, "banner_2560x1440.png"), optimize=True)
    pv = out.convert("RGBA")
    d = ImageDraw.Draw(pv)
    d.rectangle((507, 508, 2053, 931), outline=(0, 255, 0, 255), width=4)
    pv.convert("RGB").resize((1280, 720), Image.LANCZOS).save(os.path.join(B, "_preview_banner_area_segura.png"))


# ------------------------------------------------------------------ logo
def logo(titulo=True):
    S = 2
    W = 800 * S
    bg = Image.open(os.path.join(B, "ai", "bg_logo.png")).convert("RGB").resize((W, W), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(1.15).filter(ImageFilter.GaussianBlur(1.5 * S))
    img = bg.convert("RGBA")
    # vulto na porta escura (porta: x≈645/1024, y≈470/1024)
    vulto(img, int(W * 0.80), int(W * 0.40), int(W * 0.095))
    # rosto grande do caipira
    cx, cy, r = W * 0.39, W * 0.55, W * 0.215
    lw = int(W * 0.012)
    glow(img, (cx - r * 1.3, cy - r * 1.0, cx + r * 1.3, cy + r * 1.5), (0, 0, 0), 170, r * 0.2)
    glow(img, (cx - r * 0.6, cy + r * 0.2, cx + r * 2.0, cy + r * 2.2), (255, 150, 50), 110, r * 0.45)   # lampião fora de quadro
    # ombros / camisa
    bm = Image.new("L", img.size, 0)
    ImageDraw.Draw(bm).chord((cx - r * 1.25, cy + r * 0.75, cx + r * 1.25, cy + r * 3.2), 180, 360, fill=255)
    shade_fill(img, bm, (210, 62, 48), (120, 30, 24))
    ImageDraw.Draw(img).chord((cx - r * 1.25, cy + r * 0.75, cx + r * 1.25, cy + r * 3.2), 180, 360, outline=LINE, width=lw)
    head(img, cx, cy, r, lw, warm_side=1)
    face(img, cx, cy, r, lw, look=0.45)
    straw_hat(img, cx, cy, r, lw)
    nome = "logo_800x800.png" if titulo else "logo_800x800_sem_titulo.png"
    if not titulo:
        return _logo_fim(img, nome)
    # faixa com o nome
    by = int(W * 0.805)
    band = layer(img.size)
    bd = ImageDraw.Draw(band)
    bd.rounded_rectangle((W * 0.17, by - 80 * S, W * 0.83, by + 80 * S), 24 * S, fill=(12, 8, 8, 240), outline=YELLOW + (255,), width=6 * S)
    img.alpha_composite(band)
    big_text(img, (W / 2, by - 27 * S), "CASO", font("Black", 66 * S), WHITE, (255, 255, 255), 50, 10 * S)
    big_text(img, (W / 2, by + 36 * S), "ASSOMBRADO", font("Black", 50 * S), YELLOW, (255, 150, 20), 140, 12 * S)
    _logo_fim(img, nome)


def _logo_fim(img, nome):
    out = grade(img, 0.45, 3).resize((800, 800), Image.LANCZOS)
    out.save(os.path.join(B, nome), optimize=True)
    m = Image.new("L", (800, 800), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 799, 799), fill=255)
    pv = Image.new("RGBA", (800, 800), (24, 24, 24, 255))
    pv.paste(out, (0, 0), m)
    small = pv.resize((98, 98), Image.LANCZOS)
    pv.alpha_composite(small.convert("RGBA"), (690, 10))
    pv.convert("RGB").save(os.path.join(B, "_preview_" + nome.replace(".png", "_redondo.png")))


if __name__ == "__main__":
    import sys
    if "--sem-titulo" in sys.argv:
        logo(titulo=False)
    else:
        banner()
        logo()
    print("ok")
