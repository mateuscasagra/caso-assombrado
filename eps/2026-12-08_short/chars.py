# -*- coding: utf-8 -*-
"""Personagens no estilo do canal (boneco palito: cabeça grande, contorno grosso, olhos expressivos).
Cada função devolve (sprite RGBA recortado, âncora_x, âncora_y) — âncora = ponto dos pés (ou base)."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

LINE = (24, 18, 16)
WHITE = (255, 255, 255)


def _layer(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def _blur_elipse(img, box, fill, r):
    """= img.alpha_composite(<elipse numa camada do tamanho de img>.filter(GaussianBlur(r))), mas desfocando só a
    região em volta da elipse (a margem cobre todo o alcance do desfoque, então o resultado é o mesmo)"""
    m = int(math.ceil(3.5 * r)) + 6
    x0, y0 = max(0, int(math.floor(min(box[0], box[2]))) - m), max(0, int(math.floor(min(box[1], box[3]))) - m)
    x1, y1 = min(img.width, int(math.ceil(max(box[0], box[2]))) + m), min(img.height, int(math.ceil(max(box[1], box[3]))) + m)
    if x1 <= x0 or y1 <= y0:
        return
    lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((box[0] - x0, box[1] - y0, box[2] - x0, box[3] - y0), fill=fill)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r)), (x0, y0))


def _glow(img, box, color, alpha, r):
    _blur_elipse(img, box, color + (alpha,), r)


def _shade(img, mask, top, bottom):
    bb = mask.getbbox()
    if not bb:
        return
    l, t, r, b = bb
    h = b - t
    g = np.zeros((img.size[1], img.size[0], 4), np.uint8)
    yy = np.clip((np.arange(img.size[1]) - t) / max(h, 1), 0, 1)[:, None]
    for i in range(3):
        g[..., i] = (top[i] + (bottom[i] - top[i]) * yy).astype(np.uint8)
    g[..., 3] = np.asarray(mask)
    img.alpha_composite(Image.fromarray(g, "RGBA"))


def _poly(img, pts, top, bottom, lw, outline=True):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    _shade(img, m, top, bottom)
    if outline:
        ImageDraw.Draw(img).polygon(pts, outline=LINE, width=lw)


def _darker(c, k=0.68):
    return tuple(int(v * k) for v in c)


# ------------------------------------------------------------------ rosto
def face(img, cx, cy, r, lw, mood="calm", eyes="open", look=0.0):
    d = ImageDraw.Draw(img)
    ex, ey, er = r * 0.37, -r * 0.02, r * 0.25
    big = mood in ("scared", "terrified")
    erx, ery = er * (1.08 if big else 1.0), er * (1.22 if big else 1.05)
    for sgn in (-1, 1):
        x0 = cx + sgn * ex
        if eyes == "closed":
            d.arc((x0 - erx, cy + ey - ery * 0.6, x0 + erx, cy + ey + ery * 0.6), 20, 160, fill=LINE, width=int(lw * 1.1))
        else:
            d.ellipse((x0 - erx, cy + ey - ery, x0 + erx, cy + ey + ery), fill=WHITE, outline=LINE, width=lw)
            pr = er * (0.38 if mood == "terrified" else 0.2 if mood == "grin" else 0.46)
            px, py = x0 + er * 0.42 * look, cy + ey + er * (0.5 if eyes == "baixo" else 0.05)
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=LINE)
            d.ellipse((px - pr * 0.55, py - pr * 0.65, px - pr * 0.05, py - pr * 0.15), fill=WHITE)
            if eyes == "baixo":                    # pálpebra baixa: olhando pra mesa
                d.chord((x0 - erx, cy + ey - ery, x0 + erx, cy + ey + ery), 180, 360, fill=(250, 250, 250), outline=LINE, width=lw)
                d.line((x0 - erx, cy + ey, x0 + erx, cy + ey), fill=LINE, width=int(lw * 1.6))
        # sobrancelhas
        by = cy + ey - ery * 1.45
        if mood in ("scared", "terrified", "worried", "sad"):
            # medo/preocupação: a ponta INTERNA (perto do nariz) fica mais alta
            inner, outer = (x0 - sgn * er * 0.95), (x0 + sgn * er * 0.95)
            a, b = (inner, by - er * 0.32), (outer, by + er * 0.22)
            d.line((*a, *b), fill=LINE, width=int(lw * 1.25))
        elif mood == "smirk":   # cético: uma sobrancelha levantada
            if sgn < 0:
                d.line((x0 - er * 0.95, by + er * 0.1, x0 + er * 0.95, by + er * 0.1), fill=LINE, width=int(lw * 1.25))
            else:
                d.arc((x0 - er * 0.95, by - er * 0.45, x0 + er * 0.95, by + er * 0.35), 200, 340, fill=LINE, width=int(lw * 1.25))
        elif mood == "grin":    # sorriso macabro: sobrancelhas retas e baixas, olhar parado
            d.line((x0 - er * 0.95, by + er * 0.3, x0 + er * 0.95, by + er * 0.3), fill=LINE, width=int(lw * 1.3))
        elif mood == "happy":   # feliz: sobrancelhas bem levantadas
            d.arc((x0 - er * 0.9, by - er * 0.55, x0 + er * 0.9, by + er * 0.25), 200, 340, fill=LINE, width=int(lw * 1.2))
        elif mood == "determined":
            # bravo/determinado: ponta interna mais baixa
            inner, outer = (x0 - sgn * er * 0.95), (x0 + sgn * er * 0.95)
            a, b = (inner, by + er * 0.25), (outer, by - er * 0.15)
            d.line((*a, *b), fill=LINE, width=int(lw * 1.4))
        else:
            d.arc((x0 - er * 0.9, by - er * 0.2, x0 + er * 0.9, by + er * 0.5), 200, 340, fill=LINE, width=int(lw * 1.2))
    # bochechas
    for sgn in (-1, 1):
        _glow(img, (cx + sgn * r * 0.62 - r * 0.15, cy + r * 0.3 - r * 0.07, cx + sgn * r * 0.62 + r * 0.15, cy + r * 0.3 + r * 0.07),
              (235, 120, 110), 80, r * 0.05)
    d = ImageDraw.Draw(img)
    my = cy + r * 0.45
    if mood == "calm":
        d.arc((cx - r * 0.2, my - r * 0.12, cx + r * 0.2, my + r * 0.14), 20, 160, fill=LINE, width=lw)
    elif mood == "talk":
        d.ellipse((cx - r * 0.12, my - r * 0.04, cx + r * 0.12, my + r * 0.16), fill=(90, 24, 30), outline=LINE, width=lw)
    elif mood in ("worried", "sad"):
        d.arc((cx - r * 0.18, my + r * 0.02, cx + r * 0.18, my + r * 0.24), 200, 340, fill=LINE, width=lw)
    elif mood == "determined":
        d.line((cx - r * 0.18, my + r * 0.06, cx + r * 0.18, my + r * 0.06), fill=LINE, width=lw)
    elif mood == "smirk":
        d.line((cx - r * 0.16, my + r * 0.08, cx + r * 0.06, my + r * 0.06), fill=LINE, width=lw)
        d.arc((cx - r * 0.02, my - r * 0.06, cx + r * 0.22, my + r * 0.1), 0, 110, fill=LINE, width=lw)
    elif mood == "scared":
        d.ellipse((cx - r * 0.17, my - r * 0.06, cx + r * 0.17, my + r * 0.28), fill=(78, 18, 26), outline=LINE, width=lw)
        d.chord((cx - r * 0.12, my + r * 0.1, cx + r * 0.12, my + r * 0.26), 0, 180, fill=(232, 96, 108))
    elif mood == "happy":       # sorrisão aberto
        box = (cx - r * 0.3, my - r * 0.14, cx + r * 0.3, my + r * 0.34)
        topo = (box[1] + box[3]) / 2                            # a boca é a metade de baixo da elipse
        boca = Image.new("L", img.size, 0)
        ImageDraw.Draw(boca).chord(box, 0, 180, fill=255)
        img.paste(Image.new("RGBA", img.size, (78, 18, 26, 255)), (0, 0), boca)
        miolo = Image.new("L", img.size, 0)                     # dentes de cima e língua SÓ dentro da boca
        md_ = ImageDraw.Draw(miolo)
        md_.rectangle((box[0], topo, box[2], topo + r * 0.07), fill=255)
        miolo = Image.fromarray(np.minimum(np.asarray(miolo), np.asarray(boca)))
        img.paste(Image.new("RGBA", img.size, (250, 250, 245, 255)), (0, 0), miolo)
        lingua = Image.new("L", img.size, 0)
        ImageDraw.Draw(lingua).ellipse((cx - r * 0.14, box[3] - r * 0.1, cx + r * 0.14, box[3] + r * 0.06), fill=255)
        lingua = Image.fromarray(np.minimum(np.asarray(lingua), np.asarray(boca)))
        img.paste(Image.new("RGBA", img.size, (232, 96, 108, 255)), (0, 0), lingua)
        d = ImageDraw.Draw(img)
        d.chord(box, 0, 180, outline=LINE, width=lw)
    elif mood == "grin":        # sorriso macabro: meia-lua larga de orelha a orelha, dentes de cima só dentro da boca
        box = (cx - r * 0.52, my - r * 0.3, cx + r * 0.52, my + r * 0.34)
        topo = (box[1] + box[3]) / 2
        boca = Image.new("L", img.size, 0)
        ImageDraw.Draw(boca).chord(box, 0, 180, fill=255)
        img.paste(Image.new("RGBA", img.size, (70, 14, 22, 255)), (0, 0), boca)
        dentes = Image.new("L", img.size, 0)
        dd = ImageDraw.Draw(dentes)
        dd.rectangle((box[0], topo, box[2], topo + r * 0.14), fill=255)
        dd.rectangle((box[0], box[3] - r * 0.09, box[2], box[3]), fill=255)
        dentes = Image.fromarray(np.minimum(np.asarray(dentes), np.asarray(boca)))
        img.paste(Image.new("RGBA", img.size, (248, 246, 232, 255)), (0, 0), dentes)
        d = ImageDraw.Draw(img)
        for k in range(1, 9):                                   # separação entre os dentes
            xx = box[0] + (box[2] - box[0]) * k / 9
            d.line((xx, topo, xx, topo + r * 0.14), fill=LINE, width=max(1, lw // 3))
        d.chord(box, 0, 180, outline=LINE, width=lw)
    elif mood == "terrified":
        d.rounded_rectangle((cx - r * 0.28, my - r * 0.08, cx + r * 0.28, my + r * 0.36), int(r * 0.14), fill=(70, 14, 22), outline=LINE, width=lw)
        d.rectangle((cx - r * 0.22, my - r * 0.04, cx + r * 0.22, my + r * 0.05), fill=(250, 250, 245))
        d.chord((cx - r * 0.18, my + r * 0.16, cx + r * 0.18, my + r * 0.34), 0, 180, fill=(232, 96, 108))
    if mood in ("scared", "terrified", "worried"):
        for sx, sy, s in [(cx + r * 0.84, cy - r * 0.5, 1.0), (cx - r * 0.9, cy - r * 0.25, 0.7)][: (2 if mood == "terrified" else 1)]:
            rr = r * 0.13 * s
            d.polygon([(sx, sy - rr * 2.3), (sx - rr, sy), (sx + rr, sy)], fill=(96, 186, 255))
            d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr * 1.1), fill=(96, 186, 255), outline=(40, 110, 190), width=max(1, lw // 3))
            d.ellipse((sx - rr * 0.45, sy - rr * 0.4, sx - rr * 0.05, sy + rr * 0.05), fill=(225, 245, 255))


def head(img, cx, cy, r, lw, skin):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    _shade(img, m, skin, _darker(skin, 0.86))
    ImageDraw.Draw(img).ellipse((cx - r, cy - r, cx + r, cy + r), outline=LINE, width=lw)


# ------------------------------------------------------------------ cabelos e chapéus
def hair_back(img, cx, cy, r, lw, style, col):
    d = ImageDraw.Draw(img)
    if style == "long":
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((cx - r * 1.12, cy - r * 1.1, cx + r * 1.12, cy + r * 2.1), int(r * 0.9), fill=255)
        _shade(img, m, col, _darker(col, 0.6))
        ImageDraw.Draw(img).rounded_rectangle((cx - r * 1.12, cy - r * 1.1, cx + r * 1.12, cy + r * 2.1), int(r * 0.9), outline=LINE, width=lw)
    elif style == "pony":
        d.ellipse((cx + r * 0.7, cy - r * 0.9, cx + r * 1.45, cy + r * 0.9), fill=col, outline=LINE, width=lw)
    elif style == "bun":
        d.ellipse((cx - r * 0.42, cy - r * 1.55, cx + r * 0.42, cy - r * 0.75), fill=col, outline=LINE, width=lw)
    elif style == "curly":
        for k in range(14):
            a = math.pi * (0.85 + 1.3 * k / 13)
            x, y = cx + math.cos(a) * r * 1.0, cy + math.sin(a) * r * 1.0 - r * 0.05
            d.ellipse((x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3), fill=col, outline=LINE, width=lw)


def hair_front(img, cx, cy, r, lw, style, col):
    d = ImageDraw.Draw(img)
    if style in ("long", "pony", "bun"):
        d.chord((cx - r * 1.02, cy - r * 1.06, cx + r * 1.02, cy - r * 0.02), 180, 360, fill=col, outline=LINE, width=lw)
        if style == "long":
            d.chord((cx - r * 1.02, cy - r * 1.06, cx + r * 0.2, cy + r * 0.2), 180, 270, fill=col)
    elif style == "curly":
        for k in range(9):
            x = cx - r * 0.85 + k * r * 0.21
            y = cy - r * 0.78 - math.sin(k / 8 * math.pi) * r * 0.2
            d.ellipse((x - r * 0.24, y - r * 0.24, x + r * 0.24, y + r * 0.24), fill=col, outline=LINE, width=max(1, lw // 2))
    elif style == "short":
        d.chord((cx - r * 1.0, cy - r * 1.04, cx + r * 1.0, cy - r * 0.25), 180, 360, fill=col, outline=LINE, width=lw)
    elif style == "messy":     # bagunçado: tufos espetados e mechas caindo na testa
        pts = []
        for k in range(15):
            a = math.pi * (1.0 + k / 14)
            rr = r * (1.08 + (0.22 if k % 2 else 0.0) + 0.06 * math.sin(k * 2.3))
            pts.append((cx + math.cos(a) * rr, cy - r * 0.18 + math.sin(a) * rr))
        pts += [(cx + r * 0.95, cy - r * 0.2), (cx + r * 0.55, cy - r * 0.5), (cx + r * 0.25, cy - r * 0.32), (cx - r * 0.05, cy - r * 0.55),
                (cx - r * 0.35, cy - r * 0.3), (cx - r * 0.7, cy - r * 0.48), (cx - r * 0.95, cy - r * 0.2)]
        d.polygon(pts, fill=col, outline=LINE)
        d.line(pts + [pts[0]], fill=LINE, width=lw)
        for x0_, x1_ in ((-0.3, -0.42), (0.12, 0.2)):          # mechas soltas na testa
            d.line((cx + r * x0_, cy - r * 0.45, cx + r * x1_, cy - r * 0.12), fill=col, width=int(lw * 1.6))
    elif style == "bald":
        pass


def hat(img, cx, cy, r, lw, kind):
    d = ImageDraw.Draw(img)
    if kind == "helmet":   # capacete militar
        d.chord((cx - r * 1.12, cy - r * 1.3, cx + r * 1.12, cy + r * 0.25), 180, 360, fill=(84, 96, 58), outline=LINE, width=lw)
        d.line((cx - r * 1.15, cy - r * 0.52, cx + r * 1.15, cy - r * 0.52), fill=LINE, width=lw)
        d.chord((cx - r * 0.9, cy - r * 1.2, cx + r * 0.4, cy - r * 0.2), 200, 290, fill=(110, 124, 76))
    elif kind == "fire":   # capacete de bombeiro
        d.chord((cx - r * 1.1, cy - r * 1.35, cx + r * 1.1, cy + r * 0.15), 180, 360, fill=(200, 34, 30), outline=LINE, width=lw)
        d.ellipse((cx - r * 1.4, cy - r * 0.68, cx + r * 1.4, cy - r * 0.38), fill=(170, 24, 22), outline=LINE, width=lw)
        d.rectangle((cx - r * 0.18, cy - r * 1.25, cx + r * 0.18, cy - r * 0.75), fill=(250, 210, 60), outline=LINE, width=max(1, lw // 2))
    elif kind == "palha":  # chapéu de palha de roça: aba larga e copa baixa
        d.ellipse((cx - r * 1.55, cy - r * 0.72, cx + r * 1.55, cy - r * 0.3), fill=(214, 182, 104), outline=LINE, width=lw)
        d.chord((cx - r * 0.95, cy - r * 1.3, cx + r * 0.95, cy - r * 0.22), 180, 360, fill=(226, 196, 120), outline=LINE, width=lw)
        d.rectangle((cx - r * 0.93, cy - r * 0.63, cx + r * 0.93, cy - r * 0.47), fill=(120, 60, 40), outline=LINE, width=max(1, lw // 2))
        for k in range(5):
            x_ = cx - r * 0.7 + k * r * 0.35
            d.line((x_, cy - r * 1.15, x_ + r * 0.1, cy - r * 0.67), fill=(190, 156, 86), width=max(1, lw // 2))
    elif kind == "cap":    # boné de polícia
        d.chord((cx - r * 0.98, cy - r * 1.25, cx + r * 0.98, cy - r * 0.15), 180, 360, fill=(56, 70, 100), outline=LINE, width=lw)
        d.rectangle((cx - r * 1.0, cy - r * 0.72, cx + r * 1.0, cy - r * 0.55), fill=(30, 30, 34), outline=LINE, width=max(1, lw // 2))
        d.chord((cx - r * 0.2, cy - r * 0.78, cx + r * 1.35, cy - r * 0.45), 0, 180, fill=(30, 30, 34), outline=LINE, width=max(1, lw // 2))
        d.ellipse((cx - r * 0.14, cy - r * 1.0, cx + r * 0.14, cy - r * 0.76), fill=(240, 200, 60))
    elif kind == "capuz_mascara":   # capuz branco justo em volta do rosto + máscara cobrindo nariz e boca
        lay = _layer(img.size)
        ld = ImageDraw.Draw(lay)
        ld.ellipse((cx - r * 1.2, cy - r * 1.22, cx + r * 1.2, cy + r * 1.18), fill=(232, 234, 238, 255), outline=LINE, width=lw)
        ld.ellipse((cx - r * 0.86, cy - r * 0.8, cx + r * 0.86, cy + r * 0.9), fill=(0, 0, 0, 0))
        img.alpha_composite(lay)
        d = ImageDraw.Draw(img)
        d.arc((cx - r * 0.86, cy - r * 0.8, cx + r * 0.86, cy + r * 0.9), 0, 360, fill=(170, 176, 186), width=max(2, lw // 2))
        d.chord((cx - r * 0.82, cy - r * 0.05, cx + r * 0.82, cy + r * 0.88), 0, 180, fill=(214, 218, 226), outline=LINE, width=max(2, lw // 2))
        d.rectangle((cx - r * 0.82, cy + r * 0.05, cx + r * 0.82, cy + r * 0.43), fill=(214, 218, 226))
        d.line((cx - r * 0.82, cy + r * 0.05, cx + r * 0.82, cy + r * 0.05), fill=LINE, width=max(2, lw // 2))
        for sg in (-1, 1):                                  # filtros da máscara
            d.ellipse((cx + sg * r * 0.42 - r * 0.17, cy + r * 0.3, cx + sg * r * 0.42 + r * 0.17, cy + r * 0.64), fill=(120, 126, 136), outline=LINE, width=max(1, lw // 2))
    elif kind == "moto":   # capacete de moto VERMELHO, aberto, com a viseira fumê levantada na testa
        lay = _layer(img.size)
        ld = ImageDraw.Draw(lay)
        ld.ellipse((cx - r * 1.24, cy - r * 1.36, cx + r * 1.24, cy + r * 1.1), fill=(210, 30, 40, 255), outline=LINE, width=lw)
        ld.chord((cx - r * 1.05, cy - r * 1.25, cx + r * 0.7, cy + r * 0.2), 200, 260, fill=(240, 80, 80, 255))         # brilho
        ld.ellipse((cx - r * 0.86, cy - r * 0.62, cx + r * 0.86, cy + r * 0.98), fill=(0, 0, 0, 0))                     # abertura do rosto
        img.alpha_composite(lay)
        d = ImageDraw.Draw(img)
        d.arc((cx - r * 0.86, cy - r * 0.62, cx + r * 0.86, cy + r * 0.98), 0, 360, fill=(40, 40, 44), width=max(3, lw))
        d.arc((cx - r * 1.08, cy - r * 1.22, cx + r * 1.08, cy + r * 0.9), 205, 335, fill=(250, 250, 250), width=max(3, lw))   # faixa branca
        d.chord((cx - r * 0.98, cy - r * 1.08, cx + r * 0.98, cy - r * 0.34), 180, 360, fill=(40, 44, 58), outline=LINE, width=max(1, lw // 2))
        d.line((cx - r * 0.8, cy - r * 0.86, cx - r * 0.2, cy - r * 0.98), fill=(120, 130, 160), width=max(2, lw // 2))
    elif kind == "branco":  # chapéu branco de aba larga (panamá): a aba cobre os olhos, com sombra por baixo
        lay = _layer(img.size)
        ld = ImageDraw.Draw(lay)
        ld.chord((cx - r * 1.0, cy - r * 1.55, cx + r * 1.0, cy - r * 0.25), 180, 360, fill=(246, 244, 238, 255), outline=LINE, width=lw)
        ld.chord((cx - r * 0.7, cy - r * 1.5, cx + r * 0.1, cy - r * 0.8), 190, 290, fill=(255, 255, 252, 255))
        ld.ellipse((cx - r * 1.72, cy - r * 0.66, cx + r * 1.72, cy + r * 0.12), fill=(238, 236, 228, 255), outline=LINE, width=lw)
        ld.chord((cx - r * 1.72, cy - r * 0.66, cx + r * 1.72, cy + r * 0.12), 20, 160, fill=(214, 212, 204, 255))
        ld.rectangle((cx - r * 0.99, cy - r * 0.62, cx + r * 0.99, cy - r * 0.42), fill=(60, 60, 70, 255), outline=LINE, width=max(1, lw // 2))
        sh = _layer(img.size)
        ImageDraw.Draw(sh).ellipse((cx - r * 1.02, cy - r * 0.3, cx + r * 1.02, cy + r * 0.4), fill=(10, 8, 14, 225))
        sh = sh.filter(ImageFilter.GaussianBlur(r * 0.07))
        mk = Image.new("L", img.size, 0)
        ImageDraw.Draw(mk).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        sh.putalpha(ImageChops.multiply(sh.getchannel("A"), mk))
        img.alpha_composite(sh)
        img.alpha_composite(lay)
    elif kind == "lenco":  # lenço de estampa amarrado na cabeça (tia Rosa)
        d.chord((cx - r * 1.06, cy - r * 1.18, cx + r * 1.06, cy + r * 0.1), 180, 360, fill=(176, 52, 62), outline=LINE, width=lw)
        for k in range(7):
            px_ = cx - r * 0.8 + k * r * 0.27
            d.ellipse((px_ - r * 0.05, cy - r * 0.62 - (k % 2) * r * 0.2, px_ + r * 0.05, cy - r * 0.52 - (k % 2) * r * 0.2), fill=(250, 226, 150))
        d.polygon([(cx + r * 0.9, cy - r * 0.35), (cx + r * 1.35, cy - r * 0.6), (cx + r * 1.2, cy - r * 0.1)], fill=(176, 52, 62), outline=LINE)
    elif kind == "quepe":  # quepe de oficial
        d.polygon([(cx - r * 1.05, cy - r * 0.62), (cx + r * 1.05, cy - r * 0.62), (cx + r * 1.25, cy - r * 1.15), (cx - r * 1.25, cy - r * 1.15)],
                  fill=(70, 84, 50), outline=LINE)
        d.rectangle((cx - r * 1.0, cy - r * 0.72, cx + r * 1.0, cy - r * 0.55), fill=(30, 30, 30), outline=LINE, width=max(1, lw // 2))
        d.chord((cx - r * 0.9, cy - r * 0.8, cx + r * 0.9, cy - r * 0.4), 0, 180, fill=(20, 20, 20))
        d.ellipse((cx - r * 0.16, cy - r * 1.0, cx + r * 0.16, cy - r * 0.74), fill=(240, 200, 60))


# ------------------------------------------------------------------ pessoa de corpo inteiro
def _arm(d, sx, sy, ex, ey, hx, hy, lw, skin):
    d.line((sx, sy, ex, ey), fill=LINE, width=lw)
    d.line((ex, ey, hx, hy), fill=LINE, width=lw)
    d.ellipse((hx - lw * 1.7, hy - lw * 1.7, hx + lw * 1.7, hy + lw * 1.7), fill=skin, outline=LINE, width=max(1, lw // 2))


@lru_cache(maxsize=None)
def person(spec, mood="calm", eyes="open", pose="down", legs="stand", look=0.0, H=900):
    """spec: tupla de pares (chave, valor) — use P(...) para criar"""
    s = dict(spec)
    skin = s.get("skin", (238, 200, 160))
    W, Hc = int(H * 1.0), int(H * 1.12)
    img = _layer((W, Hc))
    x, y = W / 2, H * 1.04
    lw = max(3, int(H * 0.014))
    r = H * 0.2 * s.get("head", 1.0)
    cx, cy = x, y - H + r * 1.05
    sh_y = cy + r * 0.92
    hip_y = y - H * 0.25
    hair, hcol = s.get("hair", "short"), s.get("hair_col", (40, 26, 18))
    top, tcol = s.get("top", "tshirt"), s.get("top_col", (200, 60, 50))
    bot, bcol = s.get("bottom", "jeans"), s.get("bottom_col", (60, 84, 130))
    d = ImageDraw.Draw(img)
    # sombra
    _glow(img, (x - H * 0.22, y - H * 0.025, x + H * 0.22, y + H * 0.03), (0, 0, 0), 170, H * 0.018)
    hair_back(img, cx, cy, r, lw, hair, hcol)
    d = ImageDraw.Draw(img)
    # pernas
    if legs == "stand":
        lpts = [(-0.05, -0.065), (0.05, 0.065)]
    elif legs == "walk1":
        lpts = [(-0.04, -0.13), (0.04, 0.09)]
    elif legs == "walk2":
        lpts = [(-0.04, -0.09), (0.04, 0.13)]
    else:   # run
        lpts = [(-0.05, -0.2), (0.05, 0.17)]
    dress = top == "dress"
    leg_top = y - H * (0.14 if dress else 0.24)
    for (hx_, fx_) in lpts:
        fy = y - H * 0.02 - (H * 0.03 if legs == "run" and fx_ > 0 else 0)
        d.line((x + hx_ * H, leg_top, x + fx_ * H, fy), fill=LINE, width=lw)
        d.ellipse((x + fx_ * H - H * 0.042 + (H * 0.015 if fx_ > 0 else -H * 0.015), fy - H * 0.022,
                   x + fx_ * H + H * 0.042 + (H * 0.015 if fx_ > 0 else -H * 0.015), fy + H * 0.016),
                  fill=s.get("shoe", (60, 40, 30)), outline=LINE, width=max(1, lw // 2))
    # parte de baixo
    if not dress:
        if bot == "skirt":
            _poly(img, [(x - H * 0.13, hip_y - H * 0.04), (x + H * 0.13, hip_y - H * 0.04), (x + H * 0.17, hip_y + H * 0.1), (x - H * 0.17, hip_y + H * 0.1)],
                  bcol, _darker(bcol), lw)
        else:
            ln = 0.06 if bot == "shorts" else 0.13
            pts = [(x - H * 0.135, hip_y - H * 0.05), (x + H * 0.135, hip_y - H * 0.05), (x + H * 0.13, hip_y + H * ln), (x - H * 0.13, hip_y + H * ln)]
            _poly(img, pts, bcol, _darker(bcol), lw)
            ImageDraw.Draw(img).line((x, hip_y, x, hip_y + H * ln), fill=LINE, width=max(1, lw // 2))
    # tronco
    if dress:
        pts = [(x - H * 0.08, sh_y), (x + H * 0.08, sh_y), (x + H * 0.19, y - H * 0.13), (x - H * 0.19, y - H * 0.13)]
    elif top == "coat":
        pts = [(x - H * 0.09, sh_y), (x + H * 0.09, sh_y), (x + H * 0.16, hip_y + H * 0.1), (x - H * 0.16, hip_y + H * 0.1)]
    else:
        pts = [(x - H * 0.085, sh_y), (x + H * 0.085, sh_y), (x + H * 0.14, hip_y - H * 0.03), (x - H * 0.14, hip_y - H * 0.03)]
    _poly(img, pts, tcol, _darker(tcol), lw)
    d = ImageDraw.Draw(img)
    if top == "uniform":
        d.line((x, sh_y + H * 0.01, x, pts[2][1] - H * 0.01), fill=_darker(tcol, 0.5), width=max(1, lw // 2))
        for k in range(3):
            by_ = sh_y + H * 0.05 + k * H * 0.07
            d.ellipse((x - lw * 0.7, by_ - lw * 0.7, x + lw * 0.7, by_ + lw * 0.7), fill=(220, 190, 70))
        d.rectangle((x - H * 0.14, hip_y - H * 0.06, x + H * 0.14, hip_y - H * 0.035), fill=(40, 34, 26))
        d.rectangle((x + H * 0.03, sh_y + H * 0.04, x + H * 0.08, sh_y + H * 0.08), fill=_darker(tcol, 0.8), outline=LINE, width=max(1, lw // 3))
    elif top == "coat":
        d.line((x, sh_y + H * 0.01, x, hip_y + H * 0.09), fill=(170, 170, 170), width=max(1, lw // 2))
        d.polygon([(x - H * 0.04, sh_y), (x, sh_y + H * 0.08), (x + H * 0.04, sh_y)], fill=(90, 140, 190), outline=LINE)
    elif top == "fire":
        for yy in (sh_y + H * 0.12, hip_y - H * 0.09):
            d.rectangle((pts[0][0] - H * 0.01, yy, pts[1][0] + H * 0.02, yy + H * 0.025), fill=(250, 220, 70))
    elif top == "apron":
        d.rounded_rectangle((x - H * 0.09, sh_y + H * 0.09, x + H * 0.09, hip_y - H * 0.03), int(H * 0.02), fill=(240, 236, 220), outline=LINE, width=max(1, lw // 2))
    elif top == "dress":
        d.line((pts[3][0] + H * 0.01, pts[3][1] - H * 0.02, pts[2][0] - H * 0.01, pts[2][1] - H * 0.02), fill=s.get("trim", (250, 210, 90)), width=max(2, lw))
    elif top == "tshirt" and s.get("stripe"):
        d.rectangle((pts[0][0] - H * 0.02, sh_y + H * 0.12, pts[1][0] + H * 0.02, sh_y + H * 0.15), fill=s["stripe"])
        ImageDraw.Draw(img).polygon(pts, outline=LINE, width=lw)
    d = ImageDraw.Draw(img)
    # braços
    sl, sr = (x - H * 0.08, sh_y + H * 0.03), (x + H * 0.08, sh_y + H * 0.03)
    if pose == "down":
        _arm(d, *sl, x - H * 0.14, sh_y + H * 0.14, x - H * 0.15, sh_y + H * 0.26, lw, skin)
        _arm(d, *sr, x + H * 0.14, sh_y + H * 0.14, x + H * 0.15, sh_y + H * 0.26, lw, skin)
    elif pose == "scared":
        _arm(d, *sl, x - H * 0.24, sh_y - H * 0.04, x - H * 0.2, sh_y - H * 0.17, lw, skin)
        _arm(d, *sr, x + H * 0.2, sh_y + H * 0.1, x + H * 0.28, sh_y + H * 0.02, lw, skin)
    elif pose == "hands_face":
        _arm(d, *sl, x - H * 0.2, sh_y + H * 0.06, x - H * 0.13, sh_y - H * 0.07, lw, skin)
        _arm(d, *sr, x + H * 0.2, sh_y + H * 0.06, x + H * 0.13, sh_y - H * 0.07, lw, skin)
    elif pose == "chest":
        _arm(d, *sl, x - H * 0.13, sh_y + H * 0.16, x - H * 0.02, sh_y + H * 0.11, lw, skin)
        _arm(d, *sr, x + H * 0.13, sh_y + H * 0.16, x + H * 0.02, sh_y + H * 0.11, lw, skin)
    elif pose == "point":
        _arm(d, *sl, x - H * 0.14, sh_y + H * 0.14, x - H * 0.15, sh_y + H * 0.26, lw, skin)
        _arm(d, *sr, x + H * 0.2, sh_y + H * 0.0, x + H * 0.36, sh_y - H * 0.05, lw, skin)
    elif pose == "cross":
        _arm(d, *sl, x - H * 0.13, sh_y + H * 0.14, x + H * 0.08, sh_y + H * 0.13, lw, skin)
        _arm(d, *sr, x + H * 0.13, sh_y + H * 0.14, x - H * 0.08, sh_y + H * 0.15, lw, skin)
    elif pose == "wave":
        _arm(d, *sl, x - H * 0.14, sh_y + H * 0.14, x - H * 0.15, sh_y + H * 0.26, lw, skin)
        _arm(d, *sr, x + H * 0.22, sh_y - H * 0.02, x + H * 0.26, sh_y - H * 0.18, lw, skin)
    elif pose == "run":
        _arm(d, *sl, x - H * 0.16, sh_y + H * 0.02, x - H * 0.24, sh_y - H * 0.08, lw, skin)
        _arm(d, *sr, x + H * 0.16, sh_y + H * 0.12, x + H * 0.26, sh_y + H * 0.08, lw, skin)
    elif pose == "hold":
        _arm(d, *sl, x - H * 0.06, sh_y + H * 0.15, x + H * 0.12, sh_y + H * 0.16, lw, skin)
        _arm(d, *sr, x + H * 0.16, sh_y + H * 0.12, x + H * 0.2, sh_y + H * 0.17, lw, skin)
    elif pose == "shrug":
        _arm(d, *sl, x - H * 0.17, sh_y + H * 0.1, x - H * 0.27, sh_y - H * 0.02, lw, skin)
        _arm(d, *sr, x + H * 0.17, sh_y + H * 0.1, x + H * 0.27, sh_y - H * 0.02, lw, skin)
    # acessórios na mão
    if s.get("extra") == "clipboard":
        d.rectangle((x + H * 0.12, sh_y + H * 0.1, x + H * 0.25, sh_y + H * 0.27), fill=(200, 160, 110), outline=LINE, width=max(1, lw // 2))
        d.rectangle((x + H * 0.14, sh_y + H * 0.13, x + H * 0.23, sh_y + H * 0.25), fill=(250, 250, 245))
    elif s.get("extra") == "rifle":
        d.line((x - H * 0.1, sh_y + H * 0.28, x + H * 0.25, sh_y - H * 0.02), fill=(40, 36, 30), width=int(lw * 2.2))
    # cabeça
    head(img, cx, cy, r, lw, skin)
    hair_front(img, cx, cy, r, lw, hair, hcol)
    face(img, cx, cy + (r * 0.06 if hair in ("long", "pony", "bun") else 0), r * (0.95 if hair in ("long", "pony", "bun") else 1.0),
         lw, mood, eyes, look)
    if s.get("earrings"):
        d = ImageDraw.Draw(img)
        for dx in (-1, 1):
            d.ellipse((cx + dx * r * 1.0 - r * 0.09, cy + r * 0.25, cx + dx * r * 1.0 + r * 0.09, cy + r * 0.43), outline=(240, 190, 60), width=lw)
    if s.get("hat"):
        hat(img, cx, cy, r, lw, s["hat"])
    bb = img.getbbox()
    return img.crop(bb), x - bb[0], y - bb[1]


def P(**kw):
    return tuple(sorted(kw.items()))


# ------------------------------------------------------------------ a criatura (ET de Varginha)
def _rot_ellipse(cx, cy, rx, ry, ang, n=40):
    c, si = math.cos(ang), math.sin(ang)
    return [(cx + rx * math.cos(t) * c - ry * math.sin(t) * si, cy + rx * math.cos(t) * si + ry * math.sin(t) * c)
            for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


@lru_cache(maxsize=None)
def creature(H=700, dark=False, mood="still", eyes="open"):
    """ET de Varginha: agachado, magro, pele marrom oleosa, cabeça grande em ovo invertido com três calombos
    estreitos no alto, olhos vermelhos enormes e puxados"""
    W, Hc = int(H * 1.2), int(H * 1.25)
    img = _layer((W, Hc))
    x, y = W / 2, H * 1.15
    lw = max(3, int(H * 0.014))
    skin_t, skin_b = ((44, 34, 30), (18, 14, 12)) if dark else ((120, 84, 54), (64, 42, 26))
    r = H * 0.27
    cx, cy = x, y - H + r * 1.6
    _glow(img, (x - H * 0.32, y - H * 0.035, x + H * 0.32, y + H * 0.035), (0, 0, 0), 190, H * 0.02)
    d = ImageDraw.Draw(img)
    # pernas finas dobradas (agachado)
    for sgn in (-1, 1):
        kx, ky = x + sgn * H * 0.17, y - H * 0.30
        d.line((x + sgn * H * 0.05, y - H * 0.16, kx, ky), fill=LINE, width=int(lw * 1.6))
        d.line((kx, ky, x + sgn * H * 0.13, y - H * 0.02), fill=LINE, width=int(lw * 1.6))
        d.line((x + sgn * H * 0.13, y - H * 0.02, x + sgn * H * 0.22, y - H * 0.005), fill=LINE, width=lw)
        d.line((kx, ky, kx, ky), fill=LINE, width=lw)
    # tronco magro
    body = [(x - H * 0.07, cy + r * 0.95), (x + H * 0.07, cy + r * 0.95), (x + H * 0.1, y - H * 0.14), (x - H * 0.1, y - H * 0.14)]
    _poly(img, body, skin_t, skin_b, lw)
    d = ImageDraw.Draw(img)
    # costelas
    if not dark:
        for k in range(3):
            yy = cy + r * 1.15 + k * H * 0.045
            d.arc((x - H * 0.06, yy - H * 0.02, x + H * 0.06, yy + H * 0.03), 200, 340, fill=_darker(skin_b, 0.7), width=max(1, lw // 2))
    # braços longos abraçando os joelhos, dedos compridos
    for sgn in (-1, 1):
        sx, sy = x + sgn * H * 0.07, cy + r * 1.05
        ex_, ey_ = x + sgn * H * 0.25, y - H * 0.22
        hx, hy = x + sgn * H * 0.14, y - H * 0.27
        d.line((sx, sy, ex_, ey_), fill=LINE, width=int(lw * 1.4))
        d.line((ex_, ey_, hx, hy), fill=LINE, width=int(lw * 1.4))
        for f in range(3):
            d.line((hx, hy, hx - sgn * H * 0.05, hy - H * 0.02 + f * H * 0.025), fill=LINE, width=max(2, lw // 2))
    # cabeça: ovo invertido
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    md.ellipse((cx - r * 1.08, cy - r * 1.0, cx + r * 1.08, cy + r * 0.55), fill=255)
    md.polygon([(cx - r * 0.98, cy - r * 0.05), (cx + r * 0.98, cy - r * 0.05), (cx + r * 0.32, cy + r * 0.98), (cx - r * 0.32, cy + r * 0.98)], fill=255)
    md.ellipse((cx - r * 0.36, cy + r * 0.7, cx + r * 0.36, cy + r * 1.05), fill=255)
    # três calombos estreitos no alto
    for dx, h_ in ((-0.5, 0.42), (0.0, 0.55), (0.5, 0.42)):
        md.ellipse((cx + dx * r - r * 0.2, cy - r * 0.9 - r * h_, cx + dx * r + r * 0.2, cy - r * 0.6), fill=255)
    _shade(img, m, skin_t, skin_b)
    edge = m.filter(ImageFilter.MaxFilter(2 * (lw // 2) + 1))
    outline = ImageChops.subtract(edge, m)
    ol = Image.new("RGBA", img.size, LINE + (255,))
    ol.putalpha(outline)
    img.alpha_composite(ol)
    d = ImageDraw.Draw(img)
    if not dark:   # brilho oleoso
        sh = _layer(img.size)
        sd = ImageDraw.Draw(sh)
        sd.ellipse((cx - r * 0.8, cy - r * 0.75, cx - r * 0.3, cy - r * 0.5), fill=(255, 236, 200, 130))
        sd.ellipse((cx + r * 0.4, cy - r * 0.7, cx + r * 0.65, cy - r * 0.55), fill=(255, 236, 200, 100))
        sd.ellipse((cx - r * 0.55, cy - r * 1.28, cx - r * 0.42, cy - r * 1.05), fill=(255, 236, 200, 110))
        sd.ellipse((cx - r * 0.06, cy - r * 1.42, cx + r * 0.06, cy - r * 1.2), fill=(255, 236, 200, 110))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(r * 0.04)))
    # olhos vermelhos enormes e puxados
    ex, ey, erx, ery = r * 0.45, cy + r * 0.12, r * 0.34, r * 0.2
    for sgn in (-1, 1):
        ox = cx + sgn * ex
        _glow(img, (ox - erx * 2.0, ey - ery * 3.0, ox + erx * 2.0, ey + ery * 3.0), (255, 25, 15), 190 if dark else 130, r * 0.2)
    d = ImageDraw.Draw(img)
    for sgn in (-1, 1):
        ox = cx + sgn * ex
        ang = -sgn * 0.42
        if eyes == "closed":
            d.line((ox - erx * 0.9, ey + sgn * erx * 0.35, ox + erx * 0.9, ey - sgn * erx * 0.35), fill=LINE, width=lw)
            continue
        d.polygon(_rot_ellipse(ox, ey, erx, ery, ang), fill=(200, 16, 14), outline=LINE)
        d.line(_rot_ellipse(ox, ey, erx, ery, ang) + [_rot_ellipse(ox, ey, erx, ery, ang)[0]], fill=LINE, width=lw)
        d.polygon(_rot_ellipse(ox - erx * 0.15, ey - ery * 0.1, erx * 0.55, ery * 0.5, ang), fill=(255, 80, 60))
        d.ellipse((ox - erx * 0.35, ey - ery * 0.55, ox - erx * 0.05, ey - ery * 0.05), fill=(255, 225, 215))
    if not dark:
        d.line((cx - r * 0.07, cy + r * 0.72, cx + r * 0.07, cy + r * 0.72), fill=LINE, width=lw)
        d.ellipse((cx - r * 0.12, cy + r * 0.45, cx - r * 0.06, cy + r * 0.5), fill=LINE)
        d.ellipse((cx + r * 0.06, cy + r * 0.45, cx + r * 0.12, cy + r * 0.5), fill=LINE)
    bb = img.getbbox()
    return img.crop(bb), x - bb[0], y - bb[1]
