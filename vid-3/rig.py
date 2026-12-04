# -*- coding: utf-8 -*-
"""Rig de animação dos bonecos palito (estilo do canal): partes cacheadas (cabeça, tronco) + membros desenhados
por quadro a partir de ângulos -> braços, pernas, tronco e cabeça se movem de forma contínua.

Ângulos em graus: 0 = apontando para BAIXO; positivo = gira para a DIREITA da tela.
Unidades: tudo proporcional a H (altura do personagem).
"""
import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

import chars as C

LINE = C.LINE
SS = 2   # supersampling do desenho por quadro

# proporções (frações de H, medidas a partir do chão)
HEAD_R = 0.2
HEAD_CY = 0.79
SHOULDER_Y = 0.6
HIP_Y = 0.255
UPPER_ARM, FORE_ARM = 0.145, 0.135
THIGH, SHIN = 0.13, 0.125

POSES = {
    "stand":      dict(lean=0, tilt=0, la=(-12, -6), ra=(12, 6), ll=(-6, 0), rl=(6, 0)),
    "hands_face": dict(lean=-3, tilt=-3, la=(-120, -96), ra=(120, 96), ll=(-7, 0), rl=(7, 0)),
    "hands_up":   dict(lean=-4, tilt=-4, la=(-130, -12), ra=(130, 12), ll=(-9, 0), rl=(9, 0)),
    "flinch":     dict(lean=-9, tilt=-10, la=(-60, 120), ra=(60, -120), ll=(-14, 8), rl=(4, -4)),
    "point_r":    dict(lean=2, tilt=4, la=(-12, -6), ra=(95, 0), ll=(-6, 0), rl=(6, 0)),
    "point_l":    dict(lean=-2, tilt=-4, la=(-95, 0), ra=(12, 6), ll=(-6, 0), rl=(6, 0)),
    "phone":      dict(lean=0, tilt=4, la=(-12, -6), ra=(40, 115), ll=(-6, 0), rl=(6, 0)),
    "phone_up":   dict(lean=0, tilt=0, la=(-12, -6), ra=(120, 50), ll=(-6, 0), rl=(6, 0)),
    "cross":      dict(lean=-2, tilt=-6, la=(-25, 115), ra=(25, -115), ll=(-6, 0), rl=(6, 0)),
    "shrug":      dict(lean=0, tilt=8, la=(-55, -75), ra=(55, 75), ll=(-6, 0), rl=(6, 0)),
    "reach":      dict(lean=8, tilt=10, la=(-30, 40), ra=(55, 25), ll=(-6, 0), rl=(10, 0)),
    "write":      dict(lean=10, tilt=14, la=(-25, 60), ra=(45, 40), ll=(-6, 0), rl=(8, 0)),
    "laugh":      dict(lean=-4, tilt=-8, la=(-20, 100), ra=(20, -20), ll=(-6, 0), rl=(6, 0)),
    "wave":       dict(lean=0, tilt=6, la=(-12, -6), ra=(150, 25), ll=(-6, 0), rl=(6, 0)),
    "chin":       dict(lean=0, tilt=6, la=(-25, 110), ra=(25, -150), ll=(-6, 0), rl=(6, 0)),
    "run":        dict(lean=12, tilt=6, la=(-40, 60), ra=(40, 60), ll=(-30, 20), rl=(30, 30)),
    "rule":       dict(lean=0, tilt=-3, la=(-12, -6), ra=(150, 28), ll=(-6, 0), rl=(6, 0)),
    "sit":        dict(lean=0, tilt=3, la=(-40, 95), ra=(40, -95), ll=(-12, 0), rl=(12, 0)),
    "key":        dict(lean=0, tilt=5, la=(-12, -6), ra=(55, 75), ll=(-6, 0), rl=(6, 0)),
    "hug":        dict(lean=4, tilt=6, la=(-60, -70), ra=(60, 70), ll=(-6, 0), rl=(6, 0)),
    "bat":        dict(lean=0, tilt=0, la=(-12, -6), ra=(30, 140), ll=(-8, 0), rl=(8, 0)),
    "reach_up":   dict(lean=6, tilt=10, la=(-30, 20), ra=(118, 14), ll=(-8, 0), rl=(8, 0)),
    "hold_hand":  dict(lean=0, tilt=4, la=(-12, -6), ra=(35, 10), ll=(-6, 0), rl=(6, 0)),
}


def lerp(a, b, u):
    return a + (b - a) * u


def lerp_pose(p, q, u):
    out = {}
    for k in p:
        if isinstance(p[k], tuple):
            out[k] = tuple(lerp(a, b, u) for a, b in zip(p[k], q[k]))
        else:
            out[k] = lerp(p[k], q[k], u)
    return out


def _seg(x, y, ang, ln):
    a = math.radians(ang)
    return x + math.sin(a) * ln, y + math.cos(a) * ln


# ------------------------------------------------------------------ partes cacheadas
@lru_cache(maxsize=None)
def head_part(spec, H, mood, eyes, look, mouth_open):
    """cabeça + cabelo + acessórios; âncora no centro da cabeça. Retorna (img, cx, cy) em escala SS."""
    s = dict(spec)
    Hs = H * SS
    r = HEAD_R * Hs * s.get("head", 1.0)
    W = int(r * 4.2)
    img = Image.new("RGBA", (W, int(r * 4.6)), (0, 0, 0, 0))
    cx, cy = W / 2, r * 2.0
    lw = max(3, int(Hs * 0.014))
    hair, hcol = s.get("hair", "short"), s.get("hair_col", (40, 26, 18))
    if hair in ("pony", "bun", "curly"):
        C.hair_back(img, cx, cy, r, lw, hair, hcol)
    if s.get("headphones"):
        d = ImageDraw.Draw(img)
        d.arc((cx - r * 1.05, cy + r * 0.3, cx + r * 1.05, cy + r * 1.5), 20, 160, fill=(30, 30, 34), width=int(lw * 1.6))
        for sg in (-1, 1):
            d.rounded_rectangle((cx + sg * r * 0.95 - r * 0.16, cy + r * 0.85, cx + sg * r * 0.95 + r * 0.16, cy + r * 1.2), int(r * 0.06),
                                fill=s.get("hp_col", (220, 40, 60)), outline=LINE, width=max(1, lw // 2))
    C.head(img, cx, cy, r, lw, s.get("skin", (238, 200, 160)))
    if hair == "braids":
        ImageDraw.Draw(img).chord((cx - r * 1.03, cy - r * 1.08, cx + r * 1.03, cy - r * 0.1), 180, 360, fill=hcol, outline=LINE, width=lw)
        if s.get("headband"):
            ImageDraw.Draw(img).arc((cx - r * 1.0, cy - r * 1.02, cx + r * 1.0, cy - r * 0.2), 190, 350, fill=s["headband"], width=int(lw * 2))
    else:
        C.hair_front(img, cx, cy, r, lw, hair, hcol)
    m = mood
    if mouth_open and mood in ("calm", "worried", "determined", "talk", "smirk"):
        m = "talk"
    fr = r * (0.95 if hair in ("long", "pony", "bun", "braids") else 1.0)
    fcy = cy + (r * 0.06 if hair in ("long", "pony", "bun", "braids") else 0)
    if m == "smirk":
        C.face(img, cx, fcy, fr, lw, "smirk", eyes, look)
    elif m == "laugh":
        C.face(img, cx, fcy, fr, lw, "calm", "closed", look)
        d = ImageDraw.Draw(img)
        d.chord((cx - fr * 0.26, fcy + fr * 0.3, cx + fr * 0.26, fcy + fr * 0.75), 0, 180, fill=(90, 24, 30), outline=LINE, width=lw)
    else:
        C.face(img, cx, fcy, fr, lw, m, eyes, look)
    if s.get("glasses"):
        d = ImageDraw.Draw(img)
        er = fr * 0.33
        for sg in (-1, 1):
            ex = cx + sg * fr * 0.37
            d.rounded_rectangle((ex - er, fcy - er * 0.95, ex + er, fcy + er * 0.95), int(er * 0.35), outline=(30, 30, 34), width=int(lw * 1.1))
        d.line((cx - fr * 0.05, fcy - er * 0.2, cx + fr * 0.05, fcy - er * 0.2), fill=(30, 30, 34), width=lw)
    if s.get("earrings"):
        d = ImageDraw.Draw(img)
        for dx in (-1, 1):
            d.ellipse((cx + dx * r * 1.0 - r * 0.09, cy + r * 0.25, cx + dx * r * 1.0 + r * 0.09, cy + r * 0.43), outline=(240, 190, 60), width=lw)
    if s.get("hat"):
        C.hat(img, cx, cy, r, lw, s["hat"])
    return img, cx, cy


@lru_cache(maxsize=None)
def hair_back_part(spec, H):
    """cabelo comprido/tranças atrás do corpo; âncora no centro da cabeça (escala SS). None se não houver."""
    s = dict(spec)
    hair, hcol = s.get("hair", "short"), s.get("hair_col", (40, 26, 18))
    if hair not in ("long", "braids"):
        return None
    Hs = H * SS
    r = HEAD_R * Hs * s.get("head", 1.0)
    lw = max(3, int(Hs * 0.014))
    W = int(r * 3.0)
    img = Image.new("RGBA", (W, int(r * 4.4)), (0, 0, 0, 0))
    cx, cy = W / 2, r * 1.3
    if hair == "braids":
        d = ImageDraw.Draw(img)
        for k in range(-5, 6):
            x = cx + k * r * 0.2
            d.line((x, cy - r * 0.8, x + k * r * 0.04, cy + r * 1.95), fill=hcol, width=int(r * 0.17))
            d.line((x, cy - r * 0.8, x + k * r * 0.04, cy + r * 1.95), fill=C._darker(hcol, 0.6), width=max(1, lw // 2))
    else:
        C.hair_back(img, cx, cy, r, lw, hair, hcol)
    return img, cx, cy


@lru_cache(maxsize=None)
def torso_part(spec, H):
    """tronco (camisa/uniforme) do ombro ao quadril; âncora no quadril (centro). Escala SS."""
    s = dict(spec)
    Hs = H * SS
    lw = max(3, int(Hs * 0.014))
    W, Ht = int(Hs * 0.5), int(Hs * 0.5)
    img = Image.new("RGBA", (W, Ht), (0, 0, 0, 0))
    hx, hy = W / 2, Ht * 0.8                     # quadril dentro do sprite
    sh = hy - (SHOULDER_Y - HIP_Y) * Hs
    tcol, bcol = s.get("top_col", (240, 240, 236)), s.get("bottom_col", (50, 70, 120))
    # calça (parte de cima, junto ao quadril)
    pants = [(hx - Hs * 0.13, hy - Hs * 0.05), (hx + Hs * 0.13, hy - Hs * 0.05), (hx + Hs * 0.125, hy + Hs * 0.06), (hx - Hs * 0.125, hy + Hs * 0.06)]
    C._poly(img, pants, bcol, C._darker(bcol), lw)
    pts = [(hx - Hs * 0.085, sh), (hx + Hs * 0.085, sh), (hx + Hs * 0.14, hy - Hs * 0.025), (hx - Hs * 0.14, hy - Hs * 0.025)]
    C._poly(img, pts, tcol, C._darker(tcol, 0.8), lw)
    d = ImageDraw.Draw(img)
    if s.get("uniform"):     # uniforme escolar: gola e brasão
        d.polygon([(hx - Hs * 0.045, sh), (hx, sh + Hs * 0.05), (hx + Hs * 0.045, sh)], fill=s.get("collar", (40, 80, 160)), outline=LINE)
        d.rounded_rectangle((hx + Hs * 0.03, sh + Hs * 0.07, hx + Hs * 0.075, sh + Hs * 0.115), int(Hs * 0.008),
                            fill=s.get("emblem", (40, 80, 160)), outline=LINE, width=max(1, lw // 3))
        d.line((pts[3][0] + Hs * 0.005, hy - Hs * 0.07, pts[2][0] - Hs * 0.005, hy - Hs * 0.07), fill=s.get("collar", (40, 80, 160)), width=max(2, lw))
    if s.get("hoodie"):
        d.line((hx, sh + Hs * 0.02, hx, hy - Hs * 0.04), fill=C._darker(tcol, 0.6), width=max(1, lw // 2))
        d.rounded_rectangle((hx - Hs * 0.07, hy - Hs * 0.12, hx + Hs * 0.07, hy - Hs * 0.05), int(Hs * 0.01), outline=C._darker(tcol, 0.6), width=max(1, lw // 2))
    return img, hx, hy


@lru_cache(maxsize=None)
def phone_part(H, lit=True):
    Hs = H * SS
    w, h = int(Hs * 0.07), int(Hs * 0.13)
    img = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 4, 4 + w, 4 + h), int(w * 0.18), fill=(24, 24, 28), outline=LINE, width=max(2, int(Hs * 0.006)))
    if lit:
        d.rounded_rectangle((4 + w * 0.12, 4 + h * 0.08, 4 + w * 0.88, 4 + h * 0.9), int(w * 0.1), fill=(150, 200, 255))
        d.ellipse((4 + w * 0.42, 4 + h * 0.3, 4 + w * 0.58, 4 + h * 0.4), fill=(230, 40, 40))
    return img


@lru_cache(maxsize=None)
def key_part(H):
    """argola com chave de cadeado (latão)"""
    Hs = H * SS
    w = int(Hs * 0.12)
    img = Image.new("RGBA", (w, int(w * 1.5)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(2, int(Hs * 0.005))
    r = w * 0.2
    d.ellipse((w * 0.2, w * 0.05, w * 0.2 + r * 2, w * 0.05 + r * 2), outline=(170, 170, 176), width=lw * 2)
    gold, dk = (226, 180, 70), (120, 86, 24)
    cx, cy = w * 0.2 + r * 1.6, w * 0.05 + r * 1.9
    d.ellipse((cx - w * 0.13, cy - w * 0.02, cx + w * 0.13, cy + w * 0.24), fill=gold, outline=dk, width=lw)
    d.rectangle((cx - w * 0.035, cy + w * 0.22, cx + w * 0.035, cy + w * 0.95), fill=gold, outline=dk, width=lw)
    d.rectangle((cx + w * 0.03, cy + w * 0.7, cx + w * 0.13, cy + w * 0.78), fill=gold, outline=dk, width=lw)
    d.rectangle((cx + w * 0.03, cy + w * 0.84, cx + w * 0.11, cy + w * 0.92), fill=gold, outline=dk, width=lw)
    d.ellipse((cx - w * 0.04, cy + w * 0.05, cx + w * 0.04, cy + w * 0.13), fill=dk)
    return img


# ------------------------------------------------------------------ desenho de um personagem num quadro
def draw_actor(spec, H, pose, mood="calm", eyes="open", look=0.0, mouth_open=False, prop=None, flip=False):
    """retorna (img RGBA em escala 1, ax, ay) com âncora nos pés."""
    s = dict(spec)
    Hs = H * SS
    W = int(Hs * 1.3)
    Hc = int(Hs * 1.25)
    img = Image.new("RGBA", (W, Hc), (0, 0, 0, 0))
    fx, fy = W / 2, Hs * 1.15                      # pés
    lw = max(3, int(Hs * 0.014))
    d = ImageDraw.Draw(img)
    # sombra
    d.ellipse((fx - Hs * 0.2, fy - Hs * 0.02, fx + Hs * 0.2, fy + Hs * 0.025), fill=(0, 0, 0, 110))
    hip = (fx, fy - HIP_Y * Hs)
    lean = math.radians(pose["lean"])
    # pernas
    shoe = s.get("shoe", (40, 34, 30))
    for side, key in ((-1, "ll"), (1, "rl")):
        a1, a2 = pose[key]
        kx, ky = _seg(hip[0] + side * Hs * 0.05, hip[1], a1, THIGH * Hs)
        ax_, ay_ = _seg(kx, ky, a1 + a2, SHIN * Hs)
        d.line((hip[0] + side * Hs * 0.05, hip[1], kx, ky), fill=LINE, width=lw)
        d.line((kx, ky, ax_, ay_), fill=LINE, width=lw)
        d.ellipse((kx - lw / 2, ky - lw / 2, kx + lw / 2, ky + lw / 2), fill=LINE)
        so = Hs * 0.018 * (1 if side > 0 else -1)
        d.ellipse((ax_ - Hs * 0.045 + so, ay_ - Hs * 0.022, ax_ + Hs * 0.045 + so, ay_ + Hs * 0.016), fill=shoe, outline=LINE, width=max(1, lw // 2))
    # posição da cabeça (necessária para o cabelo de trás)
    sh_len0 = (HEAD_CY - HIP_Y - HEAD_R * 0.95) * Hs
    neck0 = (hip[0] + math.sin(lean) * sh_len0, hip[1] - math.cos(lean) * sh_len0)
    tilt0 = pose["tilt"] + pose["lean"]
    hc0 = (neck0[0] + math.sin(math.radians(tilt0)) * HEAD_R * Hs * 0.95, neck0[1] - math.cos(math.radians(tilt0)) * HEAD_R * Hs * 0.95)
    hb = hair_back_part(spec, H)
    if hb:
        hb_img, hbx, hby = hb
        hbr = hb_img.rotate(-tilt0 * 0.5, center=(hbx, hby), resample=Image.BICUBIC)
        img.alpha_composite(hbr, (int(hc0[0] - hbx), int(hc0[1] - hby)))
    # tronco (gira em torno do quadril)
    t_img, thx, thy = torso_part(spec, H)
    rot = t_img.rotate(-pose["lean"], center=(thx, thy), resample=Image.BICUBIC, expand=False)
    img.alpha_composite(rot, (int(hip[0] - thx), int(hip[1] - thy)))
    # ombros e pescoço acompanham a inclinação
    sh_len = (SHOULDER_Y - HIP_Y) * Hs
    shc = (hip[0] + math.sin(lean) * sh_len, hip[1] - math.cos(lean) * sh_len)
    neck = (hip[0] + math.sin(lean) * (HEAD_CY - HIP_Y - HEAD_R * 0.95) * Hs, hip[1] - math.cos(lean) * (HEAD_CY - HIP_Y - HEAD_R * 0.95) * Hs)
    d = ImageDraw.Draw(img)
    skin = s.get("skin", (238, 200, 160))
    hands = {}
    for side, key in ((-1, "la"), (1, "ra")):
        a1, a2 = pose[key]
        sx = shc[0] + side * Hs * 0.075 * math.cos(lean)
        sy = shc[1] + side * Hs * 0.075 * math.sin(lean) + Hs * 0.02
        ex, ey = _seg(sx, sy, a1 + pose["lean"], UPPER_ARM * Hs)
        hx, hy = _seg(ex, ey, a1 + a2 + pose["lean"], FORE_ARM * Hs)
        d.line((sx, sy, ex, ey), fill=LINE, width=lw)
        d.line((ex, ey, hx, hy), fill=LINE, width=lw)
        d.ellipse((ex - lw / 2, ey - lw / 2, ex + lw / 2, ey + lw / 2), fill=LINE)
        hands[key] = (hx, hy, a1 + a2 + pose["lean"])
    # cabeça
    h_img, hcx, hcy = head_part(spec, H, mood, eyes, round(look * 4) / 4, mouth_open)
    tilt = pose["tilt"] + pose["lean"]
    hr = h_img.rotate(-tilt, center=(hcx, hcy), resample=Image.BICUBIC)
    hc = (neck[0] + math.sin(math.radians(tilt)) * HEAD_R * Hs * 0.95, neck[1] - math.cos(math.radians(tilt)) * HEAD_R * Hs * 0.95)
    img.alpha_composite(hr, (int(hc[0] - hcx), int(hc[1] - hcy)))
    # mãos por cima (e objeto na mão)
    d = ImageDraw.Draw(img)
    for key, (hx, hy, ang) in hands.items():
        if prop == "bat" and key == "ra":
            a = math.radians(ang)
            ex_, ey_ = hx - math.sin(a) * Hs * 0.36, hy - math.cos(a) * Hs * 0.36
            d.line((hx + math.sin(a) * Hs * 0.04, hy + math.cos(a) * Hs * 0.04, ex_, ey_), fill=LINE, width=int(lw * 4.2))
            d.line((hx + math.sin(a) * Hs * 0.04, hy + math.cos(a) * Hs * 0.04, ex_, ey_), fill=(196, 150, 96), width=int(lw * 2.4))
            d.ellipse((ex_ - lw * 2.2, ey_ - lw * 2.2, ex_ + lw * 2.2, ey_ + lw * 2.2), fill=(196, 150, 96), outline=LINE, width=max(1, lw // 2))
        if prop == "key" and key == "ra":
            kk = key_part(H)        # argola centrada na mão; a chave pende para baixo
            img.alpha_composite(kk, (int(hx - kk.width * 0.4), int(hy - kk.width * 0.25)))
        if prop == "phone" and key == "ra":
            ph = phone_part(H, True).rotate(180 - ang, expand=True, resample=Image.BICUBIC)
            img.alpha_composite(ph, (int(hx - ph.width / 2), int(hy - ph.height / 2)))
        d.ellipse((hx - lw * 1.7, hy - lw * 1.7, hx + lw * 1.7, hy + lw * 1.7), fill=skin, outline=LINE, width=max(1, lw // 2))
    out = img.reduce(SS)
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    return out, out.width / 2, fy / SS


# ------------------------------------------------------------------ sombra "Charlie"
@lru_cache(maxsize=None)
def charlie_part(H, grin=True):
    Hs = H * SS
    W, Hc = int(Hs * 0.8), int(Hs * 1.1)
    img = Image.new("RGBA", (W, Hc), (0, 0, 0, 0))
    cx = W / 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    r = Hs * 0.12
    hy = Hs * 0.16
    ld.ellipse((cx - r, hy - r * 1.15, cx + r, hy + r * 1.15), fill=(8, 6, 10, 245))
    ld.polygon([(cx - r * 0.9, hy + r * 0.8), (cx + r * 0.9, hy + r * 0.8), (cx + r * 2.4, Hc), (cx - r * 2.4, Hc)], fill=(6, 5, 8, 235))
    for sg in (-1, 1):   # braços longos e finos
        ld.line((cx + sg * r * 0.9, hy + r * 1.3, cx + sg * r * 2.6, hy + r * 5.5), fill=(6, 5, 8, 235), width=int(r * 0.22))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r * 0.08)))
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    for sg in (-1, 1):
        gd.ellipse((cx + sg * r * 0.42 - r * 0.32, hy - r * 0.45, cx + sg * r * 0.42 + r * 0.32, hy + r * 0.15), fill=(255, 250, 235, 210))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(r * 0.22)))
    d = ImageDraw.Draw(img)
    for sg in (-1, 1):
        d.ellipse((cx + sg * r * 0.42 - r * 0.13, hy - r * 0.3, cx + sg * r * 0.42 + r * 0.13, hy - r * 0.02), fill=(255, 255, 248))
    if grin:
        mw, my = r * 0.62, hy + r * 0.38
        d.chord((cx - mw, my - r * 0.28, cx + mw, my + r * 0.42), 0, 180, fill=(30, 6, 8))
        for i in range(10):
            tx = cx - mw * 0.9 + i * (mw * 1.8 / 9)
            d.polygon([(tx - r * 0.07, my + r * 0.06), (tx + r * 0.07, my + r * 0.06), (tx, my + r * 0.26)], fill=(244, 240, 226))
    out = img.reduce(SS)
    return out, out.width / 2, out.height
