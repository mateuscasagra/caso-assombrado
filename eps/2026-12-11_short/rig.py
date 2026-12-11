# -*- coding: utf-8 -*-
"""Rig de animação dos bonecos palito (estilo do canal): partes cacheadas (cabeça, tronco) + membros desenhados
por quadro a partir de ângulos -> braços, pernas, tronco e cabeça se movem de forma contínua.

Ângulos em graus: 0 = apontando para BAIXO; positivo = gira para a DIREITA da tela.
Unidades: tudo proporcional a H (altura do personagem).
"""
import math
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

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
    "shh":        dict(lean=0, tilt=2, la=(-12, -6), ra=(150, 118), ll=(-6, 0), rl=(6, 0)),
    "estende":    dict(lean=3, tilt=5, la=(-12, -6), ra=(62, 22), ll=(-6, 0), rl=(6, 0)),
    "segura_c":   dict(lean=0, tilt=2, la=(-12, -6), ra=(30, 40), ll=(-6, 0), rl=(6, 0)),
    "toca":       dict(lean=14, tilt=10, la=(-12, -6), ra=(72, 6), ll=(-6, 0), rl=(8, 0)),
    "hands_face": dict(lean=-3, tilt=-3, la=(-120, -96), ra=(120, 96), ll=(-7, 0), rl=(7, 0)),
    "cobre_boca": dict(lean=-3, tilt=-4, la=(-40, 95), ra=(165, 115), ll=(-12, 0), rl=(12, 0)),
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
    "cabeca_baixa": dict(lean=4, tilt=14, la=(-8, -4), ra=(8, 4), ll=(-6, 0), rl=(6, 0)),
    "pinta":      dict(lean=-2, tilt=-4, la=(-80, -20), ra=(12, 6), ll=(-6, 0), rl=(6, 0)),
    "inclina":    dict(lean=6, tilt=8, la=(-40, 95), ra=(40, -95), ll=(-12, 0), rl=(12, 0)),
    "digita":     dict(lean=6, tilt=4, la=(-30, 80), ra=(30, -80), ll=(-12, 0), rl=(12, 0)),
    "senta_frente": dict(lean=0, tilt=4, la=(-40, 95), ra=(60, -100), ll=(-58, 58), rl=(58, -58)),
    "senta_conta":  dict(lean=2, tilt=-4, la=(-40, 95), ra=(110, -40), ll=(-58, 58), rl=(58, -58)),
    "chuta":      dict(lean=-6, tilt=-4, la=(-60, 30), ra=(60, -30), ll=(-6, 0), rl=(60, 30)),
    "fala_espelho": dict(lean=4, tilt=6, la=(-14, -8), ra=(14, 8), ll=(-6, 0), rl=(6, 0)),
    "mira_alto":  dict(lean=-4, tilt=-8, la=(-30, 40), ra=(150, 20), ll=(-8, 0), rl=(8, 0)),
    "empurra":    dict(lean=10, tilt=6, la=(-30, 40), ra=(80, 10), ll=(-14, 6), rl=(14, -4)),
    "agacha":     dict(lean=8, tilt=8, la=(-40, 95), ra=(120, 50), ll=(-95, 150), rl=(95, -150)),
    "agacha_fone": dict(lean=8, tilt=10, la=(-40, 95), ra=(120, 50), ll=(-95, 150), rl=(95, -150)),
    "abraca_joelhos": dict(lean=0, tilt=14, la=(-30, 100), ra=(30, -100), ll=(-95, 150), rl=(95, -150)),
    "senta_chao": dict(lean=0, tilt=4, la=(-40, 95), ra=(40, -95), ll=(-100, 130), rl=(100, -130)),
    "chora":      dict(lean=4, tilt=16, la=(-110, -100), ra=(110, 100), ll=(-6, 0), rl=(6, 0)),
    "encosta":    dict(lean=-5, tilt=6, la=(-14, -8), ra=(40, 115), ll=(8, 0), rl=(-12, 0)),
    "pilota":     dict(lean=0, tilt=4, la=(-48, 8), ra=(48, -8), ll=(-30, 34), rl=(30, -34)),
    "pilota_cel": dict(lean=0, tilt=8, la=(-48, 8), ra=(40, 115), ll=(-30, 34), rl=(30, -34)),
    "pedal":      dict(lean=-2, tilt=2, la=(-48, 8), ra=(48, -8), ll=(-30, 34), rl=(10, 60)),
    "senta_boca": dict(lean=-6, tilt=-4, la=(-40, 95), ra=(160, 140), ll=(-12, 0), rl=(12, 0)),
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


_BBOX = {}


def _gira_cola(dst, part, cx, cy, ang, px, py):
    """= dst.alpha_composite(part.rotate(ang, center=(cx, cy), BICUBIC), (int(px - cx), int(py - cy))), mas girando
    só o recorte onde há desenho (as partes têm muita margem vazia; girar a imagem inteira era ~35% do quadro)."""
    k = id(part)
    if k not in _BBOX:
        _BBOX[k] = (part, part.getchannel("A").getbbox())    # guarda a parte junto para o id não ser reaproveitado
    bb = _BBOX[k][1]
    if bb is None:
        return
    x0, y0, x1, y1 = bb
    rr = max(math.hypot(x - cx, y - cy) for x in (x0, x1) for y in (y0, y1))
    m = int(math.ceil(2 * rr * math.sin(math.radians(abs(ang)) / 2))) + 4     # quanto o desenho pode andar girando
    ox, oy = max(0, x0 - m), max(0, y0 - m)
    box = (ox, oy, min(part.width, x1 + m), min(part.height, y1 + m))
    rot = part.crop(box).rotate(ang, center=(cx - ox, cy - oy), resample=Image.BILINEAR)    # bilinear: a peça está em 2x e
    # ainda vai ser reduzida pela metade, então não dá diferença visível do bicúbico e custa menos da metade
    dst.alpha_composite(rot, (int(px - cx) + ox, int(py - cy) + oy))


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
    elif m == "laugh":                            # gargalhada: olhos fechados + sorrisão aberto (dentes dentro da boca)
        C.face(img, cx, fcy, fr, lw, "happy", "closed", look)
    else:
        C.face(img, cx, fcy, fr, lw, m, eyes, look)
    if s.get("olheiras"):                         # olheiras fundas (cansaço/aflição)
        d = ImageDraw.Draw(img)
        for sg in (-1, 1):
            ex = cx + sg * fr * 0.37
            d.arc((ex - fr * 0.27, fcy + fr * 0.02, ex + fr * 0.27, fcy + fr * 0.36), 20, 160, fill=(120, 80, 96), width=max(2, lw))
    if s.get("barba"):                            # barba por fazer: pontinhos escuros no queixo e no maxilar
        import random
        rnd = random.Random(7)
        pt = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dp = ImageDraw.Draw(pt)
        cor = s["barba"] + (120,)
        for _ in range(int(170 * (r / 60) ** 0.5)):
            a = rnd.uniform(0.12, 0.88) * math.pi
            rr = rnd.uniform(0.55, 0.95) * fr
            x, y = cx + math.cos(a) * rr, fcy + fr * 0.12 + math.sin(a) * rr * 0.95
            if fcy + fr * 0.2 < y and not (abs(x - cx) < fr * 0.3 and fcy + fr * 0.36 < y < fcy + fr * 0.62):
                e = max(1.0, fr * 0.018)
                dp.ellipse((x - e, y - e, x + e, y + e), fill=cor)
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).ellipse((cx - r + lw, cy - r + lw, cx + r - lw, cy + r - lw), fill=255)
        pt.putalpha(ImageChops.multiply(pt.getchannel("A"), m))
        img.alpha_composite(pt)
    if s.get("capim"):                            # capim/talo de mato no canto da boca (o caipira)
        d = ImageDraw.Draw(img)
        bx_, by_ = cx + fr * 0.28, fcy + fr * 0.55
        tx_, ty_ = cx + fr * 1.05, fcy + fr * 0.2
        d.line((bx_, by_, tx_, ty_), fill=LINE, width=max(3, int(lw * 1.5)))
        d.line((bx_, by_, tx_, ty_), fill=(200, 184, 96), width=max(2, int(lw * 0.8)))
        for k in range(3):
            u = 0.55 + k * 0.15
            px_, py_ = bx_ + (tx_ - bx_) * u, by_ + (ty_ - by_) * u
            d.line((px_, py_, px_ + fr * 0.12, py_ - fr * 0.14), fill=(176, 160, 80), width=max(2, int(lw * 0.7)))
    if s.get("algodao"):                          # algodão no nariz (a Loira)
        d = ImageDraw.Draw(img)
        for sg in (-1, 1):
            nx_, ny_ = cx + sg * fr * 0.09, fcy + fr * 0.3
            d.ellipse((nx_ - fr * 0.08, ny_ - fr * 0.05, nx_ + fr * 0.08, ny_ + fr * 0.09), fill=(250, 250, 246), outline=(180, 180, 176), width=max(1, lw // 2))
    if s.get("bigode"):                           # bigode grosso (o avô)
        d = ImageDraw.Draw(img)
        my_ = fcy + fr * 0.47
        for sg in (-1, 1):
            d.chord((cx - fr * 0.02 + min(0, sg) * fr * 0.42, my_ - fr * 0.17, cx + fr * 0.02 + max(0, sg) * fr * 0.42, my_ + fr * 0.15),
                    180, 360, fill=s["bigode"], outline=LINE, width=max(1, lw // 2))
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
    if s.get("manchas"):                          # manchas na pele (o motorista): borrões escuros esverdeados, sem cobrir os olhos
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        for dx, dy, rr in ((-0.62, 0.28, 0.16), (0.55, -0.52, 0.13), (0.7, 0.42, 0.1), (-0.3, -0.62, 0.09), (0.12, 0.78, 0.12), (-0.78, -0.15, 0.08)):
            dl.ellipse((cx + fr * (dx - rr), fcy + fr * (dy - rr * 0.8), cx + fr * (dx + rr), fcy + fr * (dy + rr * 0.8)), fill=s["manchas"] + (110,))
        lay = lay.filter(ImageFilter.GaussianBlur(max(1, fr * 0.03)))
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).ellipse((cx - r + lw, cy - r + lw, cx + r - lw, cy + r - lw), fill=255)
        lay.putalpha(ImageChops.multiply(lay.getchannel("A"), m))
        img.alpha_composite(lay)
    if s.get("hat"):
        C.hat(img, cx, cy, r, lw, s["hat"])
    return img, cx, cy


@lru_cache(maxsize=None)
def head_back_part(spec, H):
    """cabeça vista DE COSTAS: nuca, orelhas e cabelo cobrindo a parte de cima (sem rosto)"""
    s = dict(spec)
    Hs = H * SS
    r = HEAD_R * Hs * s.get("head", 1.0)
    W = int(r * 4.2)
    img = Image.new("RGBA", (W, int(r * 4.6)), (0, 0, 0, 0))
    cx, cy = W / 2, r * 2.0
    lw = max(3, int(Hs * 0.014))
    skin = s.get("skin", (238, 200, 160))
    hcol = s.get("hair_col", (40, 26, 18))
    d = ImageDraw.Draw(img)
    for sg in (-1, 1):                                              # orelhas
        d.ellipse((cx + sg * r * 0.98 - r * 0.14, cy - r * 0.12, cx + sg * r * 0.98 + r * 0.14, cy + r * 0.26), fill=skin, outline=LINE, width=lw)
    C.head(img, cx, cy, r, lw, skin)
    m = Image.new("L", img.size, 0)                                 # cabelo cobre a cabeça até a nuca
    md = ImageDraw.Draw(m)
    md.chord((cx - r * 1.02, cy - r * 1.06, cx + r * 1.02, cy + r * 0.75), 180, 360, fill=255)
    md.ellipse((cx - r * 1.0, cy - r * 0.95, cx + r * 1.0, cy + r * 0.5), fill=255)          # nuca aparece embaixo
    md.rectangle((cx - r * 1.0, cy - r * 0.15, cx - r * 0.72, cy + r * 0.35), fill=255)      # costeletas
    md.rectangle((cx + r * 0.72, cy - r * 0.15, cx + r * 1.0, cy + r * 0.35), fill=255)
    cab = Image.new("L", img.size, 0)
    ImageDraw.Draw(cab).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    m = ImageChops.multiply(m, cab)
    C._shade(img, m, hcol, C._darker(hcol, 0.7))
    if s.get("hair") == "messy":                                    # tufos espetados para fora
        for k in range(11):
            a = math.pi * (1.05 + 0.9 * k / 10)
            x, y = cx + math.cos(a) * r * 0.98, cy + math.sin(a) * r * 0.98
            tx, ty = cx + math.cos(a + 0.12) * r * 1.22, cy + math.sin(a + 0.12) * r * 1.22
            d.polygon([(x - r * 0.12, y), (tx, ty), (x + r * 0.12, y + r * 0.04)], fill=hcol, outline=LINE)
    ImageDraw.Draw(img).ellipse((cx - r, cy - r, cx + r, cy + r), outline=LINE, width=lw)
    if s.get("hat") == "moto":                                      # capacete de moto visto de trás
        d = ImageDraw.Draw(img)
        d.ellipse((cx - r * 1.24, cy - r * 1.36, cx + r * 1.24, cy + r * 1.1), fill=(200, 28, 38), outline=LINE, width=lw)
        d.chord((cx - r * 1.05, cy - r * 1.25, cx + r * 0.6, cy + r * 0.2), 200, 260, fill=(236, 80, 80))
        d.arc((cx - r * 1.08, cy - r * 1.22, cx + r * 1.08, cy + r * 0.9), 205, 335, fill=(250, 250, 250), width=max(3, lw))
        d.line((cx - r * 0.9, cy + r * 0.75, cx + r * 0.9, cy + r * 0.75), fill=(30, 30, 34), width=max(3, lw))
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
    if s.get("mochila"):     # alças da mochila nos ombros
        mc = s["mochila"]
        for sg in (-1, 1):
            d.polygon([(hx + sg * Hs * 0.06, sh), (hx + sg * Hs * 0.085, sh), (hx + sg * Hs * 0.115, hy - Hs * 0.09),
                       (hx + sg * Hs * 0.088, hy - Hs * 0.09)], fill=mc, outline=LINE)
    if s.get("terno"):       # terno: camisa branca em V, gravata e lapelas
        d.polygon([(hx - Hs * 0.05, sh), (hx, sh + Hs * 0.13), (hx + Hs * 0.05, sh)], fill=(244, 244, 240), outline=LINE)
        d.polygon([(hx - Hs * 0.012, sh + Hs * 0.012), (hx + Hs * 0.012, sh + Hs * 0.012), (hx + Hs * 0.018, sh + Hs * 0.1),
                   (hx, sh + Hs * 0.125), (hx - Hs * 0.018, sh + Hs * 0.1)], fill=s["terno"], outline=LINE)
        for sg in (-1, 1):
            d.line((hx + sg * Hs * 0.05, sh, hx + sg * Hs * 0.02, sh + Hs * 0.15), fill=C._darker(tcol, 0.55), width=max(2, lw // 2))
        d.ellipse((hx - lw * 0.6, hy - Hs * 0.085, hx + lw * 0.6, hy - Hs * 0.085 + lw * 1.2), fill=(20, 20, 24))
    if s.get("estampa"):     # camiseta de banda: estampa no peito
        e = s["estampa"]                                   # palheta de guitarra com um raio
        d.polygon([(hx - Hs * 0.05, sh + Hs * 0.04), (hx + Hs * 0.05, sh + Hs * 0.04), (hx + Hs * 0.035, sh + Hs * 0.1),
                   (hx, sh + Hs * 0.14), (hx - Hs * 0.035, sh + Hs * 0.1)], fill=e, outline=LINE)
        d.line((hx + Hs * 0.012, sh + Hs * 0.05, hx - Hs * 0.012, sh + Hs * 0.088, hx + Hs * 0.012, sh + Hs * 0.088,
                hx - Hs * 0.01, sh + Hs * 0.125), fill=(250, 214, 60), width=max(2, lw // 2))
    if s.get("macacao"):     # macacão de trabalho: zíper no meio, bolso e crachá
        d.line((hx, sh + Hs * 0.01, hx, hy - Hs * 0.03), fill=C._darker(tcol, 0.55), width=max(2, lw // 2))
        d.rectangle((hx - Hs * 0.08, sh + Hs * 0.05, hx - Hs * 0.03, sh + Hs * 0.09), outline=C._darker(tcol, 0.6), width=max(1, lw // 2))
        d.rectangle((hx + Hs * 0.03, sh + Hs * 0.05, hx + Hs * 0.075, sh + Hs * 0.08), fill=(236, 236, 230), outline=LINE, width=max(1, lw // 3))
        d.line((pts[3][0] + Hs * 0.005, hy - Hs * 0.06, pts[2][0] - Hs * 0.005, hy - Hs * 0.06), fill=C._darker(tcol, 0.6), width=max(2, lw))
    if s.get("colete"):      # colete balístico (PM): por cima da farda, meio torto, com a faixa e o brasão
        cc = s["colete"]
        tort = Hs * 0.012
        d.polygon([(hx - Hs * 0.075, sh + Hs * 0.012 + tort), (hx + Hs * 0.075, sh + Hs * 0.012 - tort), (hx + Hs * 0.125, hy - Hs * 0.04),
                   (hx - Hs * 0.125, hy - Hs * 0.04 + tort)], fill=cc, outline=LINE)
        d.line((hx - Hs * 0.11, hy - Hs * 0.1, hx + Hs * 0.11, hy - Hs * 0.105), fill=(220, 220, 210), width=max(2, lw))
        d.rounded_rectangle((hx + Hs * 0.025, sh + Hs * 0.05, hx + Hs * 0.07, sh + Hs * 0.09), int(Hs * 0.006), fill=(200, 160, 50), outline=LINE)
    if s.get("scrub"):       # pijama cirúrgico: decote em V e bolso
        d.polygon([(hx - Hs * 0.04, sh), (hx, sh + Hs * 0.06), (hx + Hs * 0.04, sh)], fill=C._darker(tcol, 0.75), outline=LINE)
        d.rectangle((hx - Hs * 0.08, sh + Hs * 0.08, hx - Hs * 0.035, sh + Hs * 0.12), outline=C._darker(tcol, 0.6), width=max(1, lw // 2))
        d.line((hx - Hs * 0.07, sh + Hs * 0.08, hx - Hs * 0.07, sh + Hs * 0.06), fill=(40, 60, 160), width=max(2, lw // 2))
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


@lru_cache(maxsize=None)
def thermos_part(H):
    """garrafa térmica de café (inox com tampa vermelha)"""
    Hs = H * SS
    w, h = int(Hs * 0.065), int(Hs * 0.2)
    lw = max(2, int(Hs * 0.006))
    img = Image.new("RGBA", (w + 2 * lw + 4, h + 2 * lw + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    o = lw + 2
    d.rounded_rectangle((o, o + h * 0.16, o + w, o + h), int(w * 0.22), fill=(178, 184, 192), outline=LINE, width=lw)
    d.rectangle((o + w * 0.62, o + h * 0.22, o + w * 0.78, o + h * 0.95), fill=(222, 228, 234))      # brilho do inox
    d.rounded_rectangle((o + w * 0.08, o, o + w * 0.92, o + h * 0.2), int(w * 0.15), fill=(196, 40, 36), outline=LINE, width=lw)
    return img


@lru_cache(maxsize=None)
def lanterna_part(H):
    """lanterna preta com a ponta acesa (horizontal, ponta para a direita; o rig gira com o antebraço)"""
    Hs = H * SS
    w, h = int(Hs * 0.16), int(Hs * 0.045)
    lw = max(2, int(Hs * 0.005))
    pad = int(Hs * 0.04)
    img = Image.new("RGBA", (w * 2 + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = w + pad, h / 2 + pad          # a mão fica no centro do sprite; a lanterna sai para a direita
    d.rounded_rectangle((cx - w * 0.25, cy - h / 2, cx + w * 0.75, cy + h / 2), int(h * 0.3), fill=(30, 30, 34), outline=LINE, width=lw)
    d.polygon([(cx + w * 0.7, cy - h * 0.55), (cx + w, cy - h * 0.8), (cx + w, cy + h * 0.8), (cx + w * 0.7, cy + h * 0.55)], fill=(40, 40, 44), outline=LINE)
    d.ellipse((cx + w * 0.93, cy - h * 0.72, cx + w * 1.07, cy + h * 0.72), fill=(255, 246, 200))
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((cx + w * 0.85, cy - h * 1.3, cx + w * 1.25, cy + h * 1.3), fill=(255, 240, 180, 160))
    img = Image.alpha_composite(gl.filter(ImageFilter.GaussianBlur(h * 0.5)), img)
    return img


@lru_cache(maxsize=None)
def radio_part(H):
    """rádio comunicador (walkie-talkie) preto com antena"""
    Hs = H * SS
    w, h = int(Hs * 0.055), int(Hs * 0.11)
    lw = max(2, int(Hs * 0.005))
    ant = int(Hs * 0.06)
    img = Image.new("RGBA", (w + 2 * lw + 4, h + ant + 2 * lw + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    o = lw + 2
    d.line((o + w * 0.3, o + ant, o + w * 0.3, o), fill=LINE, width=lw * 2)
    d.rounded_rectangle((o, o + ant, o + w, o + ant + h), int(w * 0.18), fill=(34, 36, 40), outline=LINE, width=lw)
    d.rectangle((o + w * 0.18, o + ant + h * 0.12, o + w * 0.82, o + ant + h * 0.38), fill=(120, 170, 120))   # visor
    for k in range(3):                                                                              # grade do alto-falante
        yy = o + ant + h * (0.52 + k * 0.12)
        d.line((o + w * 0.2, yy, o + w * 0.8, yy), fill=(70, 72, 78), width=lw)
    return img


# ------------------------------------------------------------------ desenho de um personagem num quadro
def draw_actor(spec, H, pose, mood="calm", eyes="open", look=0.0, mouth_open=False, prop=None, flip=False, back=False):
    """retorna (img RGBA em escala 1, ax, ay) com âncora nos pés. back=True: visto de costas (sem rosto nem detalhes da frente)."""
    capuz = back and dict(spec).get("hoodie")
    mochila_costas = back and dict(spec).get("mochila")
    if back:
        spec = tuple((k, v) for k, v in spec if k not in ("uniform", "hoodie", "emblem", "collar", "earrings", "glasses", "mochila"))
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
    hb = None if back else hair_back_part(spec, H)
    if hb:
        hb_img, hbx, hby = hb
        _gira_cola(img, hb_img, hbx, hby, -tilt0 * 0.5, hc0[0], hc0[1])
    # tronco (gira em torno do quadril)
    t_img, thx, thy = torso_part(spec, H)
    _gira_cola(img, t_img, thx, thy, -pose["lean"], hip[0], hip[1])
    if back:                                      # de costas: cabelo comprido cai POR CIMA das costas
        hb2 = hair_back_part(spec, H)
        if hb2:
            hb_img, hbx, hby = hb2
            _gira_cola(img, hb_img, hbx, hby, -tilt0 * 0.5, hc0[0], hc0[1])
    # ombros e pescoço acompanham a inclinação
    sh_len = (SHOULDER_Y - HIP_Y) * Hs
    if s.get("camisola"):                         # camisola longa até os tornozelos (por cima das pernas, por baixo dos braços); 'flores' = estampa
        gc = s["camisola"]
        top_y = hip[1] - math.cos(lean) * sh_len + Hs * 0.01
        bot_y = fy - Hs * 0.06
        gx = hip[0] + math.sin(lean) * sh_len
        pts = [(gx - Hs * 0.085, top_y), (gx + Hs * 0.085, top_y), (hip[0] + Hs * 0.2, bot_y - Hs * 0.03), (hip[0] + Hs * 0.13, bot_y + Hs * 0.012),
               (hip[0] + Hs * 0.04, bot_y - Hs * 0.01), (hip[0] - Hs * 0.05, bot_y + Hs * 0.014), (hip[0] - Hs * 0.13, bot_y - Hs * 0.006),
               (hip[0] - Hs * 0.2, bot_y - Hs * 0.03)]
        C._poly(img, pts, gc, C._darker(gc, 0.72), lw)
        dg = ImageDraw.Draw(img)
        for kx in (-0.1, -0.03, 0.05, 0.12):
            dg.line((hip[0] + kx * Hs * 0.5, hip[1] + Hs * 0.05, hip[0] + kx * Hs * 1.1, bot_y - Hs * 0.01), fill=C._darker(gc, 0.6), width=max(1, lw // 2))
        dg.arc((gx - Hs * 0.05, top_y - Hs * 0.02, gx + Hs * 0.05, top_y + Hs * 0.05), 20, 160, fill=C._darker(gc, 0.55), width=max(1, lw // 2))
        if s.get("flores"):                       # florzinhas espalhadas (camisola de flor), só dentro do vestido
            fm = Image.new("L", img.size, 0)
            ImageDraw.Draw(fm).polygon(pts, fill=255)
            fl = Image.new("RGBA", img.size, (0, 0, 0, 0))
            fd = ImageDraw.Draw(fl)
            xs_, ys_ = [p_[0] for p_ in pts], [p_[1] for p_ in pts]
            k_ = 0
            for yy_ in range(int(min(ys_)) + int(Hs * 0.03), int(max(ys_)), max(6, int(Hs * 0.055))):
                for xx_ in range(int(min(xs_)) + (int(Hs * 0.03) if k_ % 2 else 0), int(max(xs_)), max(6, int(Hs * 0.07))):
                    rr_ = Hs * 0.012
                    for a_ in range(5):
                        ax_ = xx_ + math.cos(a_ * 1.2566) * rr_ * 1.1
                        ay_ = yy_ + math.sin(a_ * 1.2566) * rr_ * 1.1
                        fd.ellipse((ax_ - rr_, ay_ - rr_, ax_ + rr_, ay_ + rr_), fill=s["flores"] + (235,))
                    fd.ellipse((xx_ - rr_ * 0.6, yy_ - rr_ * 0.6, xx_ + rr_ * 0.6, yy_ + rr_ * 0.6), fill=(250, 220, 110, 255))
                k_ += 1
            fl.putalpha(ImageChops.multiply(fl.getchannel("A"), fm))
            img.alpha_composite(fl)
            dg.line(pts + [pts[0]], fill=LINE, width=lw)
        if s.get("queimada"):                     # bainha queimada: franja escura e esfarrapada embaixo
            for k_ in range(14):
                bx_ = hip[0] - Hs * 0.19 + k_ * Hs * 0.028
                dg.polygon([(bx_, bot_y - Hs * 0.045), (bx_ + Hs * 0.028, bot_y - Hs * 0.045), (bx_ + Hs * 0.014, bot_y + Hs * (0.004 + 0.012 * (k_ % 3)))], fill=(34, 26, 22))
    if capuz:
        tcol = s.get("top_col", (150, 152, 158))
        sx_, sy_ = hip[0] + math.sin(lean) * sh_len, hip[1] - math.cos(lean) * sh_len
        cap = [(sx_ - Hs * 0.1, sy_ - Hs * 0.01), (sx_ + Hs * 0.1, sy_ - Hs * 0.01), (sx_ + Hs * 0.075, sy_ + Hs * 0.1),
               (sx_, sy_ + Hs * 0.13), (sx_ - Hs * 0.075, sy_ + Hs * 0.1)]
        C._poly(img, cap, C._darker(tcol, 0.92), C._darker(tcol, 0.7), lw)
        ImageDraw.Draw(img).arc((sx_ - Hs * 0.06, sy_ - Hs * 0.03, sx_ + Hs * 0.06, sy_ + Hs * 0.08), 20, 160,
                                fill=C._darker(tcol, 0.55), width=max(1, lw // 2))
    if mochila_costas:                            # de costas: a mochila inteira nas costas (de frente só aparecem as alças)
        mc = mochila_costas
        sx_, sy_ = hip[0] + math.sin(lean) * sh_len, hip[1] - math.cos(lean) * sh_len
        bx_, by_ = (sx_ + hip[0]) / 2, (sy_ + hip[1]) / 2 - Hs * 0.01
        mo = Image.new("RGBA", img.size, (0, 0, 0, 0))
        md = ImageDraw.Draw(mo)
        md.rounded_rectangle((bx_ - Hs * 0.1, sy_ + Hs * 0.005, bx_ + Hs * 0.1, hip[1] - Hs * 0.035), int(Hs * 0.035),
                             fill=mc, outline=LINE, width=lw)
        md.rounded_rectangle((bx_ - Hs * 0.065, by_ + Hs * 0.02, bx_ + Hs * 0.065, hip[1] - Hs * 0.06), int(Hs * 0.02),
                             fill=C._darker(mc, 0.8), outline=LINE, width=max(1, lw // 2))
        md.line((bx_ - Hs * 0.05, by_ + Hs * 0.045, bx_ + Hs * 0.05, by_ + Hs * 0.045), fill=(200, 200, 206), width=max(2, lw // 2))
        img.alpha_composite(mo.rotate(-pose["lean"], center=hip, resample=Image.BILINEAR))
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
        escondido = back and abs(a2) > 45                # de costas com o antebraço dobrado pra frente: não aparece
        d.line((sx, sy, ex, ey), fill=LINE, width=lw)
        if escondido:
            d.ellipse((ex - lw * 0.9, ey - lw * 0.9, ex + lw * 0.9, ey + lw * 0.9), fill=LINE)
            continue
        d.line((ex, ey, hx, hy), fill=LINE, width=lw)
        d.ellipse((ex - lw / 2, ey - lw / 2, ex + lw / 2, ey + lw / 2), fill=LINE)
        hands[key] = (hx, hy, a1 + a2 + pose["lean"])
    # cabeça
    h_img, hcx, hcy = head_back_part(spec, H) if back else head_part(spec, H, mood, eyes, round(look * 4) / 4, mouth_open)
    tilt = pose["tilt"] + pose["lean"]
    hc = (neck[0] + math.sin(math.radians(tilt)) * HEAD_R * Hs * 0.95, neck[1] - math.cos(math.radians(tilt)) * HEAD_R * Hs * 0.95)
    _gira_cola(img, h_img, hcx, hcy, -tilt, hc[0], hc[1])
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
        if prop == "thermos" and key == "ra":       # garrafa térmica: a mão segura pelo meio, fica em pé
            tt = thermos_part(H)
            img.alpha_composite(tt, (int(hx - tt.width / 2), int(hy - tt.height * 0.55)))
        if prop == "rodo" and key == "ra":          # cabo do rodo/esfregão: a mão segura o cabo, a ponta vai até o chão
            topo = (hx - Hs * 0.03, hy - Hs * 0.22)
            base = (hx + Hs * 0.16, fy - Hs * 0.03)
            d.line((*topo, *base), fill=LINE, width=int(lw * 2.6))
            d.line((*topo, *base), fill=(150, 116, 80), width=int(lw * 1.4))
            for k in range(9):                                    # tiras do esfregão no chão
                ang_ = math.radians(-70 + k * 17)
                d.line((base[0], base[1], base[0] + math.sin(ang_) * Hs * 0.07, base[1] + abs(math.cos(ang_)) * Hs * 0.03 + Hs * 0.01),
                       fill=(176, 172, 160), width=int(lw * 1.2))
        if prop == "caneca" and key == "ra":        # caneca esmaltada de café (branca, borda azul), fumaçinha
            cw_, ch_ = Hs * 0.07, Hs * 0.075
            d.rounded_rectangle((hx - cw_ / 2, hy - ch_ * 0.75, hx + cw_ / 2, hy + ch_ * 0.25), int(Hs * 0.01), fill=(236, 236, 230), outline=LINE, width=max(2, lw // 2))
            d.rectangle((hx - cw_ / 2, hy - ch_ * 0.75, hx + cw_ / 2, hy - ch_ * 0.65), fill=(60, 90, 160))
            d.arc((hx + cw_ * 0.3, hy - ch_ * 0.55, hx + cw_ * 0.95, hy + ch_ * 0.05), 270, 90, fill=LINE, width=max(3, lw))
        if prop == "espingarda" and key == "ra":    # espingarda: coronha na mão, cano comprido pra frente e pra cima
            a = math.radians(ang)
            dx_, dy_ = math.cos(math.radians(-35)), math.sin(math.radians(-35))
            cx_, cy_ = hx - dx_ * Hs * 0.12, hy - dy_ * Hs * 0.12
            ex_, ey_ = hx + dx_ * Hs * 0.42, hy + dy_ * Hs * 0.42
            d.line((cx_, cy_, ex_, ey_), fill=LINE, width=int(lw * 3.4))
            d.line((cx_, cy_, ex_, ey_), fill=(60, 60, 66), width=int(lw * 1.6))
            d.line((cx_, cy_, hx + dx_ * Hs * 0.08, hy + dy_ * Hs * 0.08), fill=LINE, width=int(lw * 5.2))
            d.line((cx_, cy_, hx + dx_ * Hs * 0.08, hy + dy_ * Hs * 0.08), fill=(120, 76, 44), width=int(lw * 3.4))
        if prop == "lanterna" and key == "ra":      # lanterna acesa apontando pra frente
            ll = lanterna_part(H).rotate(-ang + 90, expand=True, resample=Image.BICUBIC)
            img.alpha_composite(ll, (int(hx - ll.width / 2), int(hy - ll.height / 2)))
        if prop == "radio" and key == "ra":         # rádio comunicador com antena
            rr = radio_part(H)
            img.alpha_composite(rr, (int(hx - rr.width / 2), int(hy - rr.height * 0.6)))
        if prop == "vela" and key == "ra":          # vela branca num pires; a chama é desenhada no render (pode apagar)
            vw_, vh_ = Hs * 0.022, Hs * 0.09
            d.ellipse((hx - Hs * 0.045, hy - Hs * 0.012, hx + Hs * 0.045, hy + Hs * 0.014), fill=(200, 200, 196), outline=LINE, width=max(2, lw // 2))
            d.rounded_rectangle((hx - vw_, hy - vh_, hx + vw_, hy), int(vw_ * 0.3), fill=(246, 242, 228), outline=LINE, width=max(2, lw // 2))
            d.line((hx, hy - vh_, hx, hy - vh_ - Hs * 0.012), fill=LINE, width=max(2, lw // 2))
        if prop == "manivela" and key == "ra":      # lanterninha de manivela amarela (a manivela gira no render via 'gira')
            lw2 = max(2, lw // 2)
            d.rounded_rectangle((hx - Hs * 0.05, hy - Hs * 0.03, hx + Hs * 0.05, hy + Hs * 0.03), int(Hs * 0.012), fill=(236, 186, 40), outline=LINE, width=lw2)
            d.ellipse((hx + Hs * 0.04, hy - Hs * 0.036, hx + Hs * 0.075, hy + Hs * 0.036), fill=(210, 210, 214), outline=LINE, width=lw2)
            d.ellipse((hx + Hs * 0.052, hy - Hs * 0.024, hx + Hs * 0.068, hy + Hs * 0.024), fill=(255, 246, 200))
            d.line((hx - Hs * 0.03, hy - Hs * 0.03, hx - Hs * 0.05, hy - Hs * 0.06), fill=LINE, width=lw)
            d.ellipse((hx - Hs * 0.06, hy - Hs * 0.07, hx - Hs * 0.04, hy - Hs * 0.05), fill=(200, 40, 40), outline=LINE, width=lw2)
        if prop == "fone" and key == "ra":          # fone do telefone bege na orelha (com o fio enrolado descendo)
            fa = math.radians(ang)
            d.rounded_rectangle((hx - Hs * 0.022, hy - Hs * 0.07, hx + Hs * 0.022, hy + Hs * 0.03), int(Hs * 0.012), fill=(222, 206, 170), outline=LINE, width=max(2, lw // 2))
            for k_ in range(6):
                d.arc((hx - Hs * 0.012 + k_ * Hs * 0.004, hy + Hs * 0.03 + k_ * Hs * 0.02, hx + Hs * 0.012 + k_ * Hs * 0.004, hy + Hs * 0.05 + k_ * Hs * 0.02),
                      0, 360, fill=(190, 176, 140), width=max(2, lw // 2))
        if prop == "bala" and key == "ra":          # bala de hortelã (papel listrado verde e branco, torcido nas pontas)
            bw_ = Hs * 0.022
            d.polygon([(hx - bw_ * 2.2, hy - bw_ * 0.9), (hx - bw_ * 1.2, hy), (hx - bw_ * 2.2, hy + bw_ * 0.9)], fill=(236, 246, 236), outline=LINE)
            d.polygon([(hx + bw_ * 2.2, hy - bw_ * 0.9), (hx + bw_ * 1.2, hy), (hx + bw_ * 2.2, hy + bw_ * 0.9)], fill=(236, 246, 236), outline=LINE)
            d.ellipse((hx - bw_ * 1.3, hy - bw_, hx + bw_ * 1.3, hy + bw_), fill=(240, 250, 240), outline=LINE, width=max(2, lw // 2))
            for k_ in (-0.6, 0, 0.6):
                d.line((hx + k_ * bw_ - bw_ * 0.3, hy - bw_ * 0.8, hx + k_ * bw_ + bw_ * 0.3, hy + bw_ * 0.8), fill=(60, 170, 90), width=max(2, lw // 2))
            hy -= Hs * 0.01
        if prop == "bilhete" and key == "ra":       # folha de bloquinho dentro do saquinho plástico de prova
            bw_, bh_ = Hs * 0.07, Hs * 0.09
            d.rectangle((hx - bw_ / 2, hy - bh_, hx + bw_ / 2, hy), fill=(250, 246, 220), outline=LINE, width=max(2, lw // 2))
            for k_ in range(5):
                d.line((hx - bw_ * 0.38, hy - bh_ * 0.82 + k_ * bh_ * 0.15, hx + bw_ * (0.3 - (k_ % 2) * 0.15), hy - bh_ * 0.82 + k_ * bh_ * 0.15),
                       fill=(60, 70, 120), width=max(1, lw // 3))
            d.rectangle((hx - bw_ * 0.62, hy - bh_ * 1.12, hx + bw_ * 0.62, hy + Hs * 0.01), outline=(200, 220, 236), width=max(2, lw // 2))
        if prop == "dedo" and key == "ra":          # dedo indicador esticado pra cima, na frente dos lábios (shhh)
            hy += Hs * 0.03
            d.ellipse((hx - lw * 2.4, hy - Hs * 0.01, hx + lw * 2.4, hy + Hs * 0.03), fill=skin, outline=LINE, width=max(2, lw // 2))
            d.rounded_rectangle((hx - lw * 1.3, hy - Hs * 0.075, hx + lw * 1.3, hy + Hs * 0.01), int(lw * 1.2), fill=skin, outline=LINE, width=max(2, lw // 2))
        if prop == "cabresto" and key == "ra":      # cabresto de couro: orelha de nós na mão, tiras pendendo, fivela, argola
            cc = (118, 78, 46)
            d.ellipse((hx - Hs * 0.02, hy - Hs * 0.012, hx + Hs * 0.02, hy + Hs * 0.03), fill=skin, outline=LINE, width=max(2, lw // 2))
            for dx_, ln_ in ((-0.028, 0.15), (0.0, 0.2), (0.03, 0.12)):
                d.line((hx + dx_ * Hs, hy, hx + dx_ * Hs * 1.4, hy + ln_ * Hs), fill=LINE, width=int(lw * 2.4))
                d.line((hx + dx_ * Hs, hy, hx + dx_ * Hs * 1.4, hy + ln_ * Hs), fill=cc, width=int(lw * 1.3))
            ax_, ay_ = hx + 0.0 * Hs * 1.4, hy + 0.2 * Hs
            d.ellipse((ax_ - Hs * 0.026, ay_ - Hs * 0.01, ax_ + Hs * 0.026, ay_ + Hs * 0.04), outline=(176, 176, 182), width=max(2, lw))
            d.rectangle((hx - Hs * 0.016, hy + Hs * 0.07, hx + Hs * 0.012, hy + Hs * 0.09), outline=(190, 190, 196), width=max(2, lw // 2))
            d.polygon([(hx - Hs * 0.06, hy + Hs * 0.02), (hx - Hs * 0.04, hy + Hs * 0.1), (hx - Hs * 0.056, hy + Hs * 0.11), (hx - Hs * 0.074, hy + Hs * 0.03)], fill=(70, 60, 54), outline=LINE)   # nó chamuscado
        if prop == "mao_boca" and key == "ra":     # mão aberta tapando a boca (palma grande + dedos)
            for k_ in range(4):
                fx_ = hx - lw * 3.2 + k_ * lw * 2.1
                d.rounded_rectangle((fx_ - lw * 0.9, hy - lw * 5.2, fx_ + lw * 0.9, hy), int(lw * 0.9), fill=skin, outline=LINE, width=max(1, lw // 2))
            d.ellipse((hx - lw * 4.2, hy - lw * 3.4, hx + lw * 4.2, hy + lw * 3.4), fill=skin, outline=LINE, width=max(1, lw // 2))
            continue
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
