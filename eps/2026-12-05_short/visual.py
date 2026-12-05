# -*- coding: utf-8 -*-
"""IMAGEM do episódio (agente animador). Short "Seu motorista chegou" (2026-12-05), formato vertical.

VISUAL = {cena: dict(bg=..., cam25=[(deixa, cx, cy, zoom, avanço), ...], foco=..., actors=[...], fx=..., tensao=...)}
  bg        carro (interior visto do banco de trás), banco (banco de trás visto da frente, porta da direita), calcada (a festa)
  cam25     câmera em px do plano dos bonecos (1296x2304); zoom 1 = plano inteiro; avanço = dolly (paralaxe)
  actors    bonecos (cast.py), camadas (layer=...) e desenhos (desenho=...) do plano; d25 = profundidade
  INSERTOS  planos fechados (celular, retrovisor, pino da trava, a calçada vista de fora, celular no banco) são desenhos
            opacos "d_ins_*" que cobrem o plano inteiro (d25 0.5, deixas de/some); a câmera corta pro centro do plano
            (648, 1152) com zoom ~1.07 enquanto o inserto está no ar. O motor 2.5D só aceita um cenário por cena.
TITULO: não há cartão de título neste episódio (o gancho abre direto), o campo existe só por compatibilidade.
LUZ_BG: luz nos bonecos por cenário.
Desenhos (todos animados no próprio quadro, nada novo surge por cima na hora):
  faixas      faixas de luz de poste nos vidros (velocidade por deixas; para de vez na cena 4, a calçada aparece no vidro)
  retro       retrovisor com o rosto do motorista (olhos fixos, noblink), boca que fala, terço balançando
  celular     celular na mão da Larissa (primeira pessoa): notificação, mapa, ligação, corrida cancelada
  janela      o vidro da porta: rua passando -> para -> a festa nítida (fora25) com o Seu Valdir a meio metro
  ator_fade   um boneco que aparece com fade (o Valdir no vidro)
  d_ins_*     insertos opacos (ver acima)
"""
import math
import os
import re

from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO...)
from motor import _fx, _fy, cola_ator, font, BG, WW, WH

import numpy as np
from PIL import ImageChops

import cenas as C
from cast import LARISSA, MOTORISTA, VALDIR, FESTA1, FESTA2

TITULO = dict(linhas=("", "SEU MOTORISTA CHEGOU", ""), fundo="calcada25_fundo")

LUZ_BG = dict(carro=((0.80, 0.92, 0.95), (0.50, 0.66, 0.70), 1, (70, 230, 210)),
              banco=((0.92, 0.9, 0.98), (0.56, 0.66, 0.72), 1, (255, 160, 80)),
              calcada=((0.92, 0.86, 1.0), (0.72, 0.68, 0.86), 1, (255, 100, 210)))

PELE_L = (204, 156, 120)
LARANJA_APP = (250, 110, 30, 255)


def _off(c, dt):
    """soma dt s a uma deixa (número | 'w:palavra[+-s]' | 'end[-s]' | 'pause[+-s]')"""
    if isinstance(c, (int, float)):
        return c + dt
    m = re.match(r"^(.*?)([+\-][\d.]+)?$", c)
    return f"{m.group(1)}{float(m.group(2) or 0) + dt:+.2f}"


def SEQ(*segs):
    """câmera em planos: cada plano = (deixa do fim, câmera no começo, câmera no fim); o corte é seco (0,01 s)"""
    ks, ini = [], 0
    for fim, A, B in segs:
        ks += [(ini, *A), (fim, *B)]
        ini = _off(fim, 0.01)
    return ks
_img = {}


def _L(nome, modo="RGBA"):
    k = (nome, modo)
    if k not in _img:
        _img[k] = Image.open(os.path.join(BG, nome + ".png")).convert(modo)
    return _img[k]


def _mask(poly, box):
    x0, y0, x1, y1 = box
    m = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in poly], fill=255)
    return m


def _bbox(poly, pad=0):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return (max(0, int(min(xs)) - pad), max(0, int(min(ys)) - pad), min(WW, int(max(xs)) + pad), min(WH, int(max(ys)) + pad))


def _interp(sh, ks, t):
    """[(deixa, valor)] linear"""
    pts = [(cue(sh, c), v) for c, v in ks]
    if t <= pts[0][0]:
        return pts[0][1]
    for (ta, va), (tb, vb) in zip(pts, pts[1:]):
        if t <= tb:
            return va + (vb - va) * (t - ta) / max(tb - ta, 1e-6)
    return pts[-1][1]


def _fase(sh, ks, t):
    """integra a velocidade (deixas) até t: o quanto as faixas já andaram"""
    ph, n = 0.0, int(t * 30) + 1
    for i in range(n):
        ph += _interp(sh, ks, min(i / 30, t)) / 30
    return ph


def _tela_ligada(im, ox, oy, raio, cor, k):
    """brilho suave da tela (luz azulada no que está em volta)"""
    return im


# ================================================================== faixas de luz de poste nos vidros
def _faixas_poly(w, sh, a, t, poly, cor, ph, alpha, esp=210):
    bx = _bbox(poly, 4)
    bw, bh = bx[2] - bx[0], bx[3] - bx[1]
    if bw < 4 or bh < 4:
        return
    lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ps = ph * a.get("px", 520)
    for k in range(-1, int(bw / esp) + 3):
        x = (k * esp + ps) % (bw + esp) - esp / 2
        larg = 30 + 40 * ((k * 7) % 3)
        for j, (kk, aa) in enumerate(((1.0, 40), (0.55, 70), (0.22, 120))):
            d.polygon([(x - larg * kk, -10), (x + larg * kk, -10), (x + larg * kk - 60, bh + 10), (x - larg * kk - 60, bh + 10)],
                      fill=cor + (min(255, int(aa * alpha)),))
    lay = lay.filter(ImageFilter.GaussianBlur(7))
    m = _mask(poly, bx)
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), m))
    w.alpha_composite(lay, bx[:2])


def _lampadas(w, sh, a, t, poly, vp, ph, alpha):
    """pelo para-brisa: postes vêm do ponto de fuga e crescem (o carro anda)"""
    bx = _bbox(poly, 2)
    lay = Image.new("RGBA", (bx[2] - bx[0], bx[3] - bx[1]), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for lado in (-1, 1):
        for k in range(7):
            u = (ph * 0.22 + k / 7) % 1.0
            r = 3 + 36 * u ** 2
            x = vp[0] + lado * (40 + 520 * u ** 1.5) - bx[0]
            y = vp[1] - 30 + 230 * u ** 2 - bx[1]
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 190, 90, int(150 * alpha * min(1, u * 5) * (1 - 0.5 * u))))
    lay = lay.filter(ImageFilter.GaussianBlur(5))
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), _mask(poly, bx)))
    w.alpha_composite(lay, bx[:2])


def d_faixas(w, sh, a, t):
    ph = _fase(sh, a.get("vel", [(0, 1.0)]), t)
    cor = a.get("cor", (255, 160, 70))
    if a.get("cor2") and t >= cue(sh, a["cor2"][0]):
        cor = a["cor2"][1]
    al = _interp(sh, a["alfa"], t) if a.get("alfa") else 1.0
    for poly in a["polys"]:
        _faixas_poly(w, sh, a, t, poly, cor, ph, al)
    if a.get("para_brisa"):
        _lampadas(w, sh, a, t, C.CA_VIDRO, (700, 640), ph, al)


# ================================================================== retrovisor com o motorista
def _rosto_retro(wp, hp, t, boca=0.0, S=3):
    """o retrovisor (wp x hp px): vidro escuro azul-esverdeado, o rosto do motorista aceso de baixo pelo painel (boné, olhos
    fixos, olheiras, manchas); boca=0..1 abre a boca (só a boca mexe, o resto do rosto parado)"""
    W_, H_ = wp * S, hp * S
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(H_ * 0.2)
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), r, fill=(24, 24, 28, 255))
    d.rounded_rectangle((int(H_ * 0.04), int(H_ * 0.05), W_ - int(H_ * 0.04), H_ - int(H_ * 0.05)), int(r * 0.8), fill=(8, 22, 26, 255))
    gl = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    g = ImageDraw.Draw(gl)
    cx = W_ * 0.5
    fw, fh = W_ * 0.30, H_ * 1.5
    fcy = H_ * 0.55
    # pescoço/colarinho da jaqueta
    g.polygon([(cx - fw * 0.55, H_), (cx - fw * 0.35, H_ * 0.92), (cx + fw * 0.35, H_ * 0.92), (cx + fw * 0.55, H_)], fill=(30, 32, 38, 255))
    # rosto cinza-esverdeado
    g.ellipse((cx - fw, fcy - fh * 0.5, cx + fw, fcy + fh * 0.5), fill=(150, 164, 140, 255))
    # manchas
    for dx, dy, rr in ((-0.55, 0.0, 0.2), (0.5, 0.12, 0.17), (0.1, 0.25, 0.12), (-0.25, 0.32, 0.1)):
        g.ellipse((cx + fw * dx - fw * rr, fcy + fh * dy * 0.4 - fw * rr * 0.8, cx + fw * dx + fw * rr, fcy + fh * dy * 0.4 + fw * rr * 0.8),
                  fill=(86, 106, 82, 120))
    ey = H_ * 0.52
    ex = fw * 0.5
    # olheiras fundas
    for sg in (-1, 1):
        g.ellipse((cx + sg * ex - fw * 0.34, ey - fw * 0.12, cx + sg * ex + fw * 0.34, ey + fw * 0.36), fill=(78, 74, 92, 190))
    # nariz (sombra)
    g.polygon([(cx - fw * 0.07, ey), (cx + fw * 0.07, ey), (cx + fw * 0.17, ey + fw * 0.5), (cx - fw * 0.17, ey + fw * 0.5)], fill=(108, 122, 102, 150))
    # olhos: esclera, íris, pupila, brilho (fixos, sem piscar)
    for sg in (-1, 1):
        x0 = cx + sg * ex
        g.ellipse((x0 - fw * 0.26, ey - fw * 0.11, x0 + fw * 0.26, ey + fw * 0.15), fill=(232, 232, 218, 255), outline=(20, 20, 24, 255), width=max(1, S))
        g.ellipse((x0 - fw * 0.11, ey - fw * 0.10, x0 + fw * 0.11, ey + fw * 0.14), fill=(60, 42, 30, 255))
        g.ellipse((x0 - fw * 0.055, ey - fw * 0.05, x0 + fw * 0.055, ey + fw * 0.07), fill=(4, 4, 6, 255))
        g.ellipse((x0 - fw * 0.07, ey - fw * 0.075, x0 - fw * 0.02, ey - fw * 0.03), fill=(255, 255, 255, 230))
        g.line((x0 - fw * 0.3, ey - fw * 0.22 - sg * fw * 0.02, x0 + fw * 0.3, ey - fw * 0.2 + sg * fw * 0.04), fill=(24, 22, 20, 255), width=max(2, int(fw * 0.07)))
    # boca (só ela mexe): linha fina e, se fala, abre um pouco
    my = H_ * 0.93
    ab = fw * 0.16 * boca
    g.rounded_rectangle((cx - fw * 0.34, my - ab, cx + fw * 0.34, my + max(fw * 0.03, ab)), int(fw * 0.04), fill=(26, 12, 12, 255) if boca > 0.05 else (96, 70, 70, 255))
    # boné: copa e aba com sombra por cima dos olhos
    g.rectangle((0, 0, W_, int(H_ * 0.26)), fill=(24, 24, 30, 255))
    g.polygon([(cx - fw * 1.15, H_ * 0.26), (cx + fw * 1.15, H_ * 0.26), (cx + fw * 0.8, H_ * 0.37), (cx - fw * 0.8, H_ * 0.37)], fill=(16, 16, 20, 255))
    sombra = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rectangle((0, int(H_ * 0.36), W_, int(H_ * 0.47)), fill=(0, 0, 0, 120))
    gl.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(H_ * 0.03)))
    # luz de baixo (painel verde-azulado) e escuridão em cima
    arr = np.asarray(gl, np.float32).copy()
    v = np.linspace(0.45, 1.0, H_, dtype=np.float32)[:, None, None]
    arr[..., :3] *= v * np.array([0.78, 1.05, 1.0], np.float32)
    gl = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    mk = Image.new("L", (W_, H_), 0)
    ImageDraw.Draw(mk).rounded_rectangle((int(H_ * 0.04), int(H_ * 0.05), W_ - int(H_ * 0.04), H_ - int(H_ * 0.05)), int(r * 0.8), fill=255)
    gl.putalpha(ImageChops.multiply(gl.getchannel("A"), mk))
    im.alpha_composite(gl)
    # reflexo diagonal no vidro
    rf = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    ImageDraw.Draw(rf).polygon([(W_ * 0.1, 0), (W_ * 0.22, 0), (W_ * 0.12, H_), (0, H_)], fill=(200, 255, 255, 26))
    rf.putalpha(ImageChops.multiply(rf.getchannel("A"), mk))
    im.alpha_composite(rf)
    return im.resize((wp, hp), Image.LANCZOS)


def _terco(w, x, y, comp, ang, esc=1.0):
    """terço (contas pretas, cruz prateada) pendurado em (x, y), balançando"""
    d = ImageDraw.Draw(w)
    n = 14
    pts = []
    for k in range(n):
        u = k / (n - 1)
        a_ = math.radians(ang) * (0.4 + 0.6 * u)
        pts.append((x + math.sin(a_) * comp * u + 5 * esc * math.sin(u * 3) , y + math.cos(a_) * comp * u))
    d.line(pts, fill=(60, 50, 40, 255), width=max(1, int(2 * esc)))
    for k, (px, py) in enumerate(pts[:-1]):
        r = (5 if k % 5 else 7) * esc
        d.ellipse((px - r, py - r, px + r, py + r), fill=(30, 18, 16, 255) if k % 5 else (150, 30, 40, 255), outline=(10, 8, 8, 255))
        d.ellipse((px - r * 0.5, py - r * 0.6, px - r * 0.1, py - r * 0.2), fill=(255, 255, 255, 120))
    px, py = pts[-1]
    d.rectangle((px - 3 * esc, py, px + 3 * esc, py + 26 * esc), fill=(190, 190, 200, 255))
    d.rectangle((px - 10 * esc, py + 7 * esc, px + 10 * esc, py + 12 * esc), fill=(190, 190, 200, 255))


def _boca(sh, a, t):
    k = 0.0
    for c0, c1 in a.get("fala", []):
        t0, t1 = cue(sh, c0), cue(sh, c1)
        if t0 <= t < t1:
            k = 0.5 + 0.5 * abs(math.sin((t - t0) * 11))
    return k


def d_retro(w, sh, a, t):
    x0, y0, x1, y1 = a.get("caixa", C.CA_RETRO)
    wp, hp = x1 - x0, y1 - y0
    d = ImageDraw.Draw(w)
    hx, hy = C.CA_HASTE if "caixa" not in a else ((x0 + x1) / 2, y0 - 30)
    d.rectangle((hx - 7, hy - 40, hx + 7, y0 + 6), fill=(18, 18, 22, 255))                    # haste presa no teto
    w.alpha_composite(_rosto_retro(wp, hp, t, _boca(sh, a, t)), (int(x0), int(y0)))
    # terço pendurado na haste, balançando com o carro
    ang = a.get("terco_ang", 9) * math.sin(t * 2.3) + 3 * math.sin(t * 5.1)
    if a.get("batida"):
        for c in a["batida"]:
            tb = cue(sh, c)
            if t >= tb:
                ang += 14 * math.exp(-(t - tb) * 4) * math.sin((t - tb) * 22)
    _terco(w, hx + a.get("terco_dx", 40), y1 - 4, a.get("terco_comp", 130), ang, a.get("terco_esc", 1.0))


# ================================================================== celular na mão (primeira pessoa)
def _tela_img(tipo, t, wp=520, hp=1040):
    im = Image.new("RGBA", (wp, hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = wp / 2
    if tipo in ("notif", "cancelada"):
        for y in range(hp):                                                    # papel de parede roxo escuro
            u = y / hp
            d.line((0, y, wp, y), fill=(int(40 + 40 * u), int(18 + 10 * u), int(70 - 20 * u), 255))
        d.ellipse((-100, hp * 0.6, wp * 0.8, hp * 1.1), fill=(120, 30, 110, 90))
        d.text((cx, 120), "sábado, 5 de dezembro", font=font("SemiBold", 24), fill=(235, 225, 240, 255), anchor="mm")
        d.text((cx, 215), "03:17", font=font("Black", 110), fill=(255, 255, 255, 255), anchor="mm")
        slide = 1.0 if tipo == "cancelada" else ease((t - 0.15) / 0.3)
        y0 = 300 - (1 - slide) * 200
        d.rounded_rectangle((26, y0, wp - 26, y0 + 190), 30, fill=(246, 244, 248, 235), outline=(255, 255, 255, 255), width=2)
        d.rounded_rectangle((46, y0 + 20, 100, y0 + 74), 14, fill=LARANJA_APP)
        d.text((73, y0 + 47), "LJ", font=font("Black", 24), fill=(255, 255, 255, 255), anchor="mm")
        d.text((116, y0 + 36), "LEVA JÁ", font=font("Bold", 22), fill=(90, 90, 98, 255), anchor="lm")
        d.text((wp - 46, y0 + 36), "agora", font=font("Regular", 20), fill=(120, 120, 128, 255), anchor="rm")
        if tipo == "notif":
            d.text((46, y0 + 108), "Seu motorista chegou", font=font("ExtraBold", 33), fill=(20, 20, 26, 255), anchor="lm")
            d.text((46, y0 + 154), "Mobi branco · Seu Valdir", font=font("SemiBold", 25), fill=(70, 70, 78, 255), anchor="lm")
        else:
            d.text((46, y0 + 108), "Corrida cancelada", font=font("ExtraBold", 33), fill=(160, 20, 20, 255), anchor="lm")
            d.text((46, y0 + 154), "O motorista cancelou a sua corrida.", font=font("SemiBold", 23), fill=(70, 70, 78, 255), anchor="lm")
        d.rounded_rectangle((cx - 90, hp - 24, cx + 90, hp - 16), 4, fill=(255, 255, 255, 200))
    elif tipo == "mapa":
        d.rectangle((0, 0, wp, hp), fill=(232, 228, 214, 255))
        rng = np.random.default_rng(5)
        d.polygon([(0, 0), (wp, 0), (wp, 250), (160, 300)], fill=(182, 214, 170, 255))
        for k in range(9):
            d.line((0, 120 + k * 110, wp, 70 + k * 110), fill=(255, 255, 255, 255), width=22)
            d.line((40 + k * 70, 0, 10 + k * 80, hp), fill=(255, 255, 255, 255), width=17)
        d.line([(60, 620), (220, 520), (330, 380), (400, 300)], fill=(40, 120, 240, 255), width=14, joint="curve")
        # alfinete "Festa" e o ícone do Mobi branco parado nele
        d.polygon([(400, 330), (366, 270), (434, 270)], fill=(214, 30, 150, 255))
        d.ellipse((366, 214, 434, 282), fill=(214, 30, 150, 255), outline=(255, 255, 255, 255), width=5)
        d.ellipse((388, 236, 412, 260), fill=(255, 255, 255, 255))
        d.rounded_rectangle((300, 160, 500, 204), 22, fill=(255, 255, 255, 255), outline=(214, 30, 150, 255), width=3)
        d.text((400, 182), "Festa", font=font("ExtraBold", 26), fill=(214, 30, 150, 255), anchor="mm")
        d.rounded_rectangle((250, 330, 350, 392), 24, fill=(250, 250, 252, 255), outline=(60, 60, 70, 255), width=4)
        d.polygon([(268, 330), (284, 302), (330, 302), (342, 330)], fill=(250, 250, 252, 255), outline=(60, 60, 70, 255))
        d.ellipse((266, 380, 296, 410), fill=(30, 30, 36, 255))
        d.ellipse((312, 380, 342, 410), fill=(30, 30, 36, 255))
        d.rounded_rectangle((250, 410, 350, 446), 12, fill=(255, 255, 255, 255))
        d.text((300, 428), "parado", font=font("SemiBold", 20), fill=(40, 150, 70, 255), anchor="mm")
        # cartão do motorista (Seu Valdir) embaixo
        d.rounded_rectangle((20, 640, wp - 20, hp - 30), 34, fill=(255, 255, 255, 255), outline=(220, 218, 212, 255), width=3)
        px, py = 110, 790
        d.ellipse((px - 66, py - 66, px + 66, py + 66), fill=(206, 160, 124, 255), outline=(30, 30, 34, 255), width=4)       # rosto
        d.pieslice((px - 66, py - 70, px + 66, py + 6), 180, 360, fill=(204, 204, 208, 255))                                   # cabelo grisalho
        d.ellipse((px - 30, py - 22, px - 16, py - 8), fill=(20, 20, 24, 255))
        d.ellipse((px + 16, py - 22, px + 30, py - 8), fill=(20, 20, 24, 255))
        d.polygon([(px - 34, py + 12), (px, py + 4), (px + 34, py + 12), (px + 26, py + 24), (px, py + 18), (px - 26, py + 24)], fill=(222, 222, 228, 255))  # bigode
        d.arc((px - 30, py + 4, px + 30, py + 46), 20, 160, fill=(120, 50, 40, 255), width=5)                                  # sorriso
        d.text((210, 760), "Seu Valdir  4,9", font=font("ExtraBold", 38), fill=(30, 30, 34, 255), anchor="lm")
        d.text((210, 812), "Mobi branco", font=font("SemiBold", 30), fill=(90, 90, 98, 255), anchor="lm")
        d.rounded_rectangle((210, 840, 400, 890), 8, fill=(250, 250, 250, 255), outline=(30, 30, 80, 255), width=4)
        d.rectangle((210, 840, 400, 856), fill=(30, 60, 160, 255))
        d.text((305, 874), "RTX 4C81", font=font("Black", 28), fill=(20, 20, 26, 255), anchor="mm")
        d.text((cx, 960), "Chegou no ponto de embarque", font=font("SemiBold", 25), fill=(40, 150, 70, 255), anchor="mm")
    elif tipo == "liga":
        for y in range(hp):
            u = y / hp
            d.line((0, y, wp, y), fill=(int(20 + 10 * u), int(40 + 20 * u), int(48 + 20 * u), 255))
        d.ellipse((cx - 110, 150, cx + 110, 370), fill=(206, 160, 124, 255), outline=(240, 240, 240, 255), width=5)
        d.pieslice((cx - 110, 150, cx + 110, 330), 180, 360, fill=(204, 204, 208, 255))
        d.text((cx, 480), "Seu Valdir", font=font("ExtraBold", 54), fill=(255, 255, 255, 255), anchor="mm")
        d.text((cx, 545), "LEVA JÁ  •  chamada", font=font("SemiBold", 26), fill=(190, 200, 205, 255), anchor="mm")
        for k, (x_, c_) in enumerate(((cx - 110, (220, 40, 50)), (cx + 110, (40, 190, 90)))):
            pulso = 1 + 0.08 * math.sin(t * 9) if k else 1
            r_ = 56 * pulso
            d.ellipse((x_ - r_, 820 - r_, x_ + r_, 820 + r_), fill=c_ + (255,))
        d.rounded_rectangle((cx - 30, 800, cx + 30, 840), 10, fill=(255, 255, 255, 255))
    return im





def _celular_png(tipo, t, esc, ang=0.0, glow=True):
    """celular com moldura, tela e brilho; devolve RGBA"""
    tela = _tela_img(tipo, t)
    wp, hp = tela.size
    body = Image.new("RGBA", (wp + 40, hp + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    if glow:
        gl = Image.new("RGBA", body.size, (0, 0, 0, 0))
        ImageDraw.Draw(gl).rounded_rectangle((-20, -20, wp + 60, hp + 60), 90, fill=(150, 190, 255, 60))
        body.alpha_composite(gl.filter(ImageFilter.GaussianBlur(30)))
    d.rounded_rectangle((4, 4, wp + 36, hp + 36), 62, fill=(12, 12, 16, 255), outline=(90, 90, 100, 255), width=5)
    m = Image.new("L", tela.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, wp - 1, hp - 1), 46, fill=255)
    body.paste(tela, (20, 20), ImageChops.multiply(tela.getchannel("A"), m))
    d.ellipse((cx_ := wp / 2 + 20 - 10, 30, cx_ + 20, 50), fill=(6, 6, 8, 255))
    gl2 = Image.new("RGBA", body.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl2).polygon([(40, 30), (190, 30), (60, hp), (20, hp)], fill=(255, 255, 255, 18))
    body.alpha_composite(gl2)
    if abs(esc - 1) > 0.01:
        body = body.resize((int(body.width * esc), int(body.height * esc)), Image.LANCZOS)
    return body.rotate(ang, expand=True, resample=Image.BICUBIC) if ang else body


def _mao(w, pcx, pcy, pw, ph, ang, pele=PELE_L, braco=True, ponta=None):
    """a mão da Larissa segurando o celular (primeira pessoa): polegar na esquerda, dedos na direita, pulso com a pulseirinha neon"""
    d = ImageDraw.Draw(w)
    L = (60, 36, 28, 255)
    a_ = math.radians(ang)
    ux, uy = math.cos(a_), -math.sin(a_)       # eixo x do celular
    vx, vy = math.sin(a_), math.cos(a_)        # eixo y (pra baixo)

    def P(x, y):
        return (pcx + ux * x + vx * y, pcy + uy * x + vy * y)
    sk = pele + (255,)
    if braco:                                   # antebraço vindo de baixo
        pts = [P(-pw * 0.18, ph * 0.38), P(pw * 0.42, ph * 0.38), P(pw * 0.62, ph * 1.4), P(-pw * 0.05, ph * 1.4)]
        d.polygon(pts, fill=sk, outline=L)
        for q in (0.62, 0.7):                    # pulseirinha de festa neon (rosa e amarela)
            p1, p2 = P(-pw * 0.15 + (q - 0.62) * 80, ph * (0.56 + (q - 0.62) * 0.5)), P(pw * 0.46 + (q - 0.62) * 80, ph * (0.56 + (q - 0.62) * 0.5))
            d.line((*p1, *p2), fill=(255, 60, 190, 255) if q < 0.65 else (240, 255, 70, 255), width=int(pw * 0.07))
    d.polygon([P(-pw * 0.3, ph * 0.28), P(-pw * 0.02, ph * 0.20), P(pw * 0.46, ph * 0.25), P(pw * 0.5, ph * 0.46), P(-pw * 0.12, ph * 0.46)], fill=sk, outline=L)
    # polegar (esquerda, na tela) e quatro dedos na borda direita
    d.ellipse((*P(-pw * 0.12, ph * 0.26 - pw * 0.075), *P(pw * 0.08, ph * 0.26 + pw * 0.075)), fill=sk, outline=L) if False else None
    th = [P(-pw * 0.52, ph * 0.18), P(-pw * 0.42, ph * 0.14), P(-pw * 0.14, ph * 0.30), P(-pw * 0.20, ph * 0.40), P(-pw * 0.46, ph * 0.26)]
    d.polygon(th, fill=sk, outline=L)
    for k in range(4):
        y0 = ph * (0.04 + k * 0.045)
        d.polygon([P(pw * 0.5, ph * (0.1 + k * 0.05)), P(pw * 0.5 + 6, ph * (0.1 + k * 0.05)), P(pw * 0.5 + 16, ph * (0.1 + k * 0.05) + 30), P(pw * 0.5, ph * (0.14 + k * 0.05) + 14)],
                  fill=sk, outline=L) if False else None
    for k in range(4):
        yk = ph * (0.12 + k * 0.045)
        d.line((*P(pw * 0.43, yk), *P(pw * 0.58, yk + 4)), fill=sk, width=int(ph * 0.036))
        d.line((*P(pw * 0.43, yk - ph * 0.016), *P(pw * 0.58, yk + 4 - ph * 0.016)), fill=L, width=2)


def d_celular(w, sh, a, t):
    tela = a["telas"][0][1]
    for c, tp in a["telas"]:
        if t >= cue(sh, c):
            tela = tp
    esc = a.get("esc", 1.0)
    ang = a.get("ang", -5.0)
    x, y = a["pos"]
    tre = 0.0
    for c in a.get("vibra", []):                    # vibração seca do celular
        tv = cue(sh, c)
        if tv <= t < tv + 0.35:
            tre = math.sin((t - tv) * 90) * 6 * (1 - (t - tv) / 0.35)
    tm = t - (cue(sh, a["telas"][0][0]) if tela == a["telas"][0][1] else 0)
    ph = _celular_png(tela, t, esc, ang)
    pw, phh = 520 * esc, 1040 * esc
    cx, cy = x + tre, y + math.sin(t * 1.6) * 3
    if a.get("mao", True):
        layer = Image.new("RGBA", w.size, (0, 0, 0, 0))
        _mao(layer, cx, cy, pw, phh, ang)
        w.alpha_composite(layer)
    w.alpha_composite(ph, (int(cx - ph.width / 2), int(cy - ph.height / 2)))
    if a.get("mao", True):                                    # dedos por cima da tela (borda) e polegar
        layer = Image.new("RGBA", w.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(layer)
        a_ = math.radians(ang)
        ux, uy, vx, vy = math.cos(a_), -math.sin(a_), math.sin(a_), math.cos(a_)

        def P(px, py):
            return (cx + ux * px + vx * py, cy + uy * px + vy * py)
        for k in range(4):
            yk = phh * (-0.12 + k * 0.06)
            p1, p2 = P(pw * 0.5 + 8, yk), P(pw * 0.5 - pw * 0.05, yk + 6)
            dd.line((*p1, *p2), fill=PELE_L + (255,), width=int(phh * 0.042))
            rr = phh * 0.021
            dd.ellipse((p1[0] - rr, p1[1] - rr, p1[0] + rr, p1[1] + rr), fill=PELE_L + (255,))
            dd.ellipse((p2[0] - rr, p2[1] - rr, p2[0] + rr, p2[1] + rr), fill=PELE_L + (255,), outline=(60, 36, 28, 255))
            dd.line((*P(pw * 0.5 - pw * 0.04, yk - phh * 0.02), *P(pw * 0.5 - pw * 0.04, yk + phh * 0.02 + 6)), fill=(60, 36, 28, 255), width=3)
        dd.ellipse((*P(-pw * 0.55, phh * 0.28), *P(-pw * 0.42, phh * 0.40)), fill=PELE_L + (255,), outline=(60, 36, 28, 255))
        w.alpha_composite(layer)


# ================================================================== o vidro da porta: rua passando -> a festa nítida
def _festa_vidro():
    if "festa_vidro" not in _img:
        # a calçada da festa (da própria cena calcada), recortada pra janela alta e estreita
        bg_ = _L("calcada25_fundo", "RGB")
        x0, y0, x1, y1 = C.BA_JANELA[0][0], 300, 1296, 1060
        ww_, hh_ = x1 - x0, y1 - y0
        cw, ch = 440, int(440 * hh_ / ww_)
        crop = bg_.crop((330, 640, 330 + cw, 640 + ch)).resize((ww_, hh_), Image.LANCZOS)
        mobi = _L("mobi")
        mw = 250
        mb = mobi.resize((mw, int(mw * mobi.height / mobi.width)), Image.LANCZOS)
        crop = crop.convert("RGBA")
        crop.alpha_composite(mb, (-40, hh_ - mb.height - 30))
        _img["festa_vidro"] = crop
    return _img["festa_vidro"]


def d_janela(w, sh, a, t):
    poly = C.BA_JANELA
    bx = _bbox(poly, 0)
    bw, bh = bx[2] - bx[0], bx[3] - bx[1]
    m = _mask(poly, bx)
    ph = _fase(sh, a.get("vel", [(0, 1.0)]), t)
    base = Image.new("RGBA", (bw, bh), (14, 12, 22, 255))
    bd = ImageDraw.Draw(base)
    for y in range(bh):
        u = y / bh
        bd.line((0, y, bw, y), fill=(int(26 + 46 * u), int(18 + 26 * u), int(34 + 18 * u), 255))
    # luzes da rua e prédios desfocados atrás das faixas
    rng = np.random.default_rng(4)
    for k in range(8):
        x = (k * 63 + ph * 140) % (bw + 60) - 30
        y = 120 + (k * 97) % 560
        c = ((255, 190, 100), (140, 190, 255), (255, 120, 90))[k % 3]
        bd.ellipse((x - 9, y - 9, x + 9, y + 9), fill=c + (150,))
    base = base.filter(ImageFilter.GaussianBlur(6))
    k_f = _interp(sh, a["festa"], t) if a.get("festa") else 0.0
    if k_f > 0.01:
        fv = _festa_vidro()
        base.alpha_composite(_alpha(fv, ease(k_f)))
    lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    if k_f < 0.99:
        tmp = Image.new("RGBA", w.size, (0, 0, 0, 0))
        al = _interp(sh, a["alfa"], t) if a.get("alfa") else 1.0
        _faixas_poly(tmp, sh, dict(px=420), t, poly, (255, 160, 70), ph, al * (1 - ease(k_f)), esp=180)
        lay = tmp.crop(bx)
    base.alpha_composite(lay)
    base.putalpha(m)
    w.alpha_composite(base, bx[:2])


def _alpha(im, k):
    if k >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0.0, min(1.0, k)))))
    return im


def d_ator_fade(w, sh, a, t):
    k = ease((t - cue(sh, a["de"])) / a.get("dur", 1.0)) if a.get("de") is not None else 1.0
    if k <= 0:
        return
    tmp = Image.new("RGBA", w.size, (0, 0, 0, 0))
    cola_ator(tmp, sh, a["ator"], 71, t)
    w.alpha_composite(_alpha(tmp, k))


# ================================================================== insertos (planos fechados): opacos, cobrem o plano inteiro
def _fundo_ins(nome, escuro=0.0):
    k = ("ins", nome, escuro)
    if k not in _img:
        im = Image.open(os.path.join(BG, nome + ".png")).convert("RGB").resize((WW, WH), Image.LANCZOS)
        if escuro:
            im = Image.fromarray((np.asarray(im, np.float32) * (1 - escuro)).astype(np.uint8))
        _img[k] = im.convert("RGBA")
    return _img[k]


def _quando(sh, a, t):
    return (a.get("de") is None or t >= cue(sh, a["de"])) and (a.get("some") is None or t < cue(sh, a["some"]))


def d_ins_retro(w, sh, a, t):
    """close no retrovisor: a rua desfocada atrás, o espelho grande com o rosto, o terço balançando, a boca só quando fala"""
    w.alpha_composite(_fundo_ins("ins_retro"))
    t0 = cue(sh, a.get("de", 0.0))
    zoom = 1 + 0.04 * min(1.0, (t - t0) / 3.0)
    cx0, cy0, ww_, hh_ = 648, 1010, 1160, 350
    caixa = (int(cx0 - ww_ * zoom / 2), int(cy0 - hh_ * zoom / 2), int(cx0 + ww_ * zoom / 2), int(cy0 + hh_ * zoom / 2))
    w2 = ImageDraw.Draw(w)
    w2.rectangle((caixa[0] + ww_ * zoom * 0.5 - 14, 0, caixa[0] + ww_ * zoom * 0.5 + 14, caixa[1] + 6), fill=(14, 14, 18, 255))
    mir = _rosto_retro(caixa[2] - caixa[0], caixa[3] - caixa[1], t, _boca(sh, a, t))
    sh_ = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh_).rounded_rectangle((caixa[0] + 12, caixa[1] + 22, caixa[2] + 12, caixa[3] + 24), 60, fill=(0, 0, 0, 140))
    w.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(14)))
    w.alpha_composite(mir, caixa[:2])
    ang = 8 * math.sin(t * 2.3) + 3 * math.sin(t * 5.1)
    for c in a.get("batida", []):
        tb = cue(sh, c)
        if t >= tb:
            ang += 14 * math.exp(-(t - tb) * 4) * math.sin((t - tb) * 22)
    _terco(w, caixa[2] - 170, caixa[3] - 10, 330, ang, 2.2)


def d_ins_celular(w, sh, a, t):
    """close no celular (mapa do app): fundo do banco, mão e o celular grande"""
    w.alpha_composite(_fundo_ins(a.get("fundo", "ins_banco"), 0.1))
    d_celular(w, sh, dict(telas=a["telas"], pos=(648, 1010), esc=1.55, ang=-3.0, vibra=[]), t)


def d_ins_travas(w, sh, a, t):
    """close nos pinos das travas das quatro portas descendo juntos (três pequenos lá no fundo, um grande)"""
    w.alpha_composite(_fundo_ins("ins_travas"))
    t0 = cue(sh, a["de"])
    k = ease((t - t0 - 0.35) / 0.12)
    d = ImageDraw.Draw(w)
    cx, cy = 648, 1425
    # pino grande (porta de trás da direita): sobe do furo e DESCE
    topo = cy - 150 + 150 * k
    d.rounded_rectangle((cx - 34, topo, cx + 34, cy + 14), 16, fill=(196, 38, 38, 255), outline=(18, 10, 10, 255), width=5)
    d.rounded_rectangle((cx - 24, topo + 8, cx - 10, max(cy, topo + 16)), 6, fill=(255, 130, 120, 160))
    d.ellipse((cx - 60, cy - 24, cx + 60, cy + 40), outline=(8, 8, 10, 255), width=6) if k < 0.01 else None
    # os outros três (portas da frente e esquerda), menores e mais ao fundo, descem juntos
    for (px, py, esc) in ((220, 1120, 0.5), (1050, 1080, 0.5), (200, 1620, 0.7)):
        tp = py - 100 * esc + 100 * esc * k
        d.rounded_rectangle((px - 22 * esc, tp, px + 22 * esc, max(py + 8 * esc, tp + 2)), 10 * esc, fill=(196, 38, 38, 255), outline=(18, 10, 10, 255), width=3)
    if t >= t0 + 0.35:
        tt = t - t0 - 0.35
        for j, (dx, dy) in enumerate(((-170, -560), (190, -300))):
            if tt >= j * 0.22:
                s = 1 + 0.25 * math.exp(-(tt - j * 0.22) * 9)
                tx = Image.new("RGBA", (460, 160), (0, 0, 0, 0))
                ImageDraw.Draw(tx).text((230, 80), "CLAC", font=font("Black", 110), fill=(255, 214, 60, 255), anchor="mm", stroke_width=8, stroke_fill=(30, 14, 4, 255))
                tx = tx.resize((int(460 * s), int(160 * s)), Image.LANCZOS).rotate(-6 + 12 * j, expand=True, resample=Image.BICUBIC)
                w.alpha_composite(tx, (int(648 + dx - tx.width / 2), int(1100 + dy * 0.2 - tx.height / 2)))


def d_ins_fora(w, sh, a, t):
    """a calçada vista de fora: o carro preto parado no meio-fio (vidro escuro), o Seu Valdir de frente que olha direto pro vidro
    e o olhar atravessa; ele baixa o celular, balança a cabeça e vai pro Mobi branco"""
    t0 = cue(sh, a["de"])
    w.alpha_composite(_L("calcada25_fundo").crop((120, 0, 120 + WW, WH)))
    # poça rosa, carro preto à esquerda, em primeiro plano (grande), vidro escuro; o Mobi branco com pisca-alerta lá no fundo à direita
    mobi = _L("mobi")
    mw = 520
    mb = mobi.resize((mw, int(mw * mobi.height / mobi.width)), Image.LANCZOS)
    w.alpha_composite(mb, (770, 1560 - 40))
    if int(t * 2.4) % 2 == 0:
        for (px, py) in ((775 + 14, 1700 - 70), (770 + mw - 26, 1690 - 60)):
            lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse((px - 20, py - 20, px + 20, py + 20), fill=(255, 150, 20, 255))
            w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(7)))
    car = _L("carro_preto")
    cw = 1100
    cb = car.resize((cw, int(cw * car.height / car.width)), Image.LANCZOS)
    w.alpha_composite(cb, (-300, 1470))
    # a batida na janela: marca de mão fantasma que acende a cada TUM
    for c in a.get("tuns", []):
        tb = cue(sh, c)
        if tb <= t < tb + 0.35:
            k = 1 - (t - tb) / 0.35
            lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse((240, 1600, 380, 1740), outline=(220, 230, 255, int(120 * k)), width=6)
            w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
    # gente da festa na calçada, de costas
    for ator in a.get("atores", []):
        cola_ator(w, sh, ator, 80, t)


def d_ins_celular_banco(w, sh, a, t):
    """o celular da Larissa no banco acende sozinho: corrida cancelada"""
    w.alpha_composite(_fundo_ins("ins_banco", 0.25))
    t0 = cue(sh, a["de"])
    k = ease((t - t0) / 0.2)
    # a luz da tela sobre o couro
    gl = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((50, 600, 1250, 1900), fill=(150, 190, 255, int(70 * k)))
    w.alpha_composite(gl.filter(ImageFilter.GaussianBlur(120)))
    ph = _celular_png("cancelada", t - t0, 1.2, 14, glow=k > 0.1)
    w.alpha_composite(_alpha(ph, k), (int(640 - ph.width / 2), int(1230 - ph.height / 2)))


# ================================================================== a festa vista de longe: o Mobi vai embora e as lanternas somem
def d_saida(w, sh, a, t):
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    u = ease((t - t0) / (t1 - t0))
    mobi = _L("mobi")
    mw = 560 * (1 - 0.35 * u)
    mb = mobi.resize((int(mw), int(mw * mobi.height / mobi.width)), Image.LANCZOS)
    x = C.CL_MOBI[0] + 700 * u * u * 1.4
    y = C.CL_MOBI[3] - mb.height + 4 - 60 * u
    if x < WW + 40:
        w.alpha_composite(_alpha(mb, 1 - 0.7 * u), (int(x), int(y)))
        if int(t * 2.4) % 2 == 0:
            for (px, py) in ((x + 14, y + mb.height * 0.45), (x + mb.width - 24, y + mb.height * 0.45)):
                lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
                ImageDraw.Draw(lay).ellipse((px - 14, py - 14, px + 14, py + 14), fill=(255, 150, 20, 255))
                w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
    # no meio-fio, onde estava o carro preto: duas lanternas vermelhas sumindo, sem carro
    v = ease((t - t0 + 0.4) / (t1 - t0 + 1.0))
    esp = 230 * (1 - 0.8 * v)
    cx = 360 - 120 * v
    cy = 1800 - 90 * v
    r = 24 * (1 - 0.7 * v)
    al = 1 - ease((v - 0.55) / 0.45)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for sg in (-1, 1):
        ld.ellipse((cx + sg * esp / 2 - r, cy - r, cx + sg * esp / 2 + r, cy + r), fill=(255, 40, 30, int(255 * al)))
        ld.ellipse((cx + sg * esp / 2 - r * 0.5, cy + r * 2.4, cx + sg * esp / 2 + r * 0.5, cy + r * 6), fill=(255, 40, 30, int(70 * al)))   # reflexo na poça
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))
    w.alpha_composite(lay)


def d_relogio(w, sh, a, t):
    """"03:17" pequeno no canto por 1 s (some em fade)"""
    k = 1 - ease((t - 0.9) / 0.4)
    if k <= 0:
        return
    im = Image.new("RGBA", (260, 90), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((130, 45), "03:17", font=font("Black", 62), fill=(240, 240, 240, 255), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 255))
    w.alpha_composite(_alpha(im, k), (a["pos"][0], a["pos"][1]))


def d_coracao_cam(w, sh, a, t):
    return


def d_luz_painel(w, sh, a, t):
    """a luz verde-azulada do painel respirando no rosto/costas do motorista (luz de baixo)"""
    lay = Image.new("RGBA", (500, 400), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((50, 100, 450, 360), fill=(60, 230, 210, int(40 + 14 * math.sin(t * 1.7))))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(50)), (int(a["pos"][0] - 250), int(a["pos"][1] - 200)))


def d_volante(w, sh, a, t):
    """o volante visto de trás do banco: aro de cima e as duas mãos paradas nele (10h e 2h), antebraços da jaqueta"""
    cx, cy, r = C.CA_VOLANTE
    d = ImageDraw.Draw(w)
    d.arc((cx - r, cy - r * 0.78, cx + r, cy + r * 0.78), 188, 352, fill=(14, 14, 16, 255), width=34)
    d.arc((cx - r + 8, cy - r * 0.78 + 8, cx + r - 8, cy + r * 0.78 - 8), 200, 300, fill=(70, 70, 78, 255), width=5)
    jaq, pele = (34, 36, 42, 255), (150, 160, 138, 255)
    for sg in (-1, 1):
        hx, hy = cx + sg * r * 0.8, cy - r * 0.35
        d.line((cx + sg * 105, cy + 110, hx, hy + 20), fill=jaq, width=60, joint="curve")
        d.ellipse((hx - 30, hy - 26, hx + 30, hy + 34), fill=(24, 24, 28, 255), outline=(8, 8, 8, 255), width=3)       # luva preta de couro
        d.arc((hx - 34, hy - 30, hx + 34, hy + 38), 180, 360, fill=(70, 70, 78, 255), width=4)


DESENHOS.update(faixas=d_faixas, retro=d_retro, celular=d_celular, janela=d_janela, ator_fade=d_ator_fade,
                ins_retro=d_ins_retro, ins_celular=d_ins_celular, ins_travas=d_ins_travas, ins_fora=d_ins_fora,
                ins_celular_banco=d_ins_celular_banco, saida=d_saida, relogio=d_relogio, volante=d_volante, luz_painel=d_luz_painel)


# ================================================================== posições e elenco
CHAO_B = C.BA_ASSENTO


def LARISSA_SENTADA(x, h=980, **kw):
    """a Larissa sentada no banco de trás (de frente pra câmera): quadril no assento, pernas escondidas pelo banco"""
    base = dict(spec=LARISSA, x=_fx(x), y=_fy(CHAO_B + 0.255 * h), h=h, keys=[(0, "sit")], mood="scared", look=0.0, corte_y=CHAO_B + 10, vivo=True)
    base.update(kw)
    return base


def MOTORISTA_(keys=None, **kw):
    mx, my, mh = C.CA_MOT
    base = dict(spec=MOTORISTA, x=_fx(mx), y=_fy(my), h=mh, keys=keys or [(0, "stand")], costas=True, noblink=True, mood="calm", look=0.0)
    base.update(kw)
    return base


JAN = dict(desenho="janela", d25=1.3)
FESTA_VALDIR = lambda de: dict(desenho="ator_fade", d25=1.3, de=de, dur=1.2,
                               ator=dict(spec=VALDIR, x=_fx(1150), y=_fy(985), h=560, keys=[(0, "fone")], prop="phone", look=-0.6,
                                         mood="calm", vivo=True))
CARRO_BANCOS = dict(layer="carro25_bancos")
INS_A, INS_B = (648, 1152, 1.07, 0.0), (648, 1152, 1.12, 0.0)
FAIXAS = dict(desenho="faixas", d25=1.55, polys=[C.CA_LAT_E, C.CA_LAT_D], para_brisa=True)

VISUAL = {
    # 0 — GANCHO: o banco de trás visto por cima do ombro da Larissa. O celular na mão dela com a notificação; o motorista de corpo
    # inteiro (sentado, de costas) na frente; o rosto dele só no retrovisor, os olhos fixos nela. Faixas de poste passam pelas janelas.
    0: dict(bg="carro", tensao=0.35, foco=0.0,
            cam25=SEQ(("end", (700, 1160, 1.0, 0.0), (700, 1140, 1.05, 0.0))),
            actors=[dict(FAIXAS, vel=[(0, 1.0)]),
                    dict(desenho="retro", d25=1.55, terco_ang=9),
                    MOTORISTA_(),
                    dict(desenho="volante", d25=1.0),
                    CARRO_BANCOS,
                    ACT(LARISSA, _fx(170), _fy(2520), 1100, [(0, "stand")], costas=True, vivo=True, d25=0.5),
                    dict(desenho="celular", d25=0.5, pos=(780, 1700), esc=0.98, ang=-4.0, telas=[(0, "notif")], vibra=[0.0, "w:chegou"]),
                    dict(desenho="relogio", d25=0.45, pos=(200, 90))]),
    # 1 — o mapa do app (Mobi branco parado no alfinete Festa); o interior preto com o terço (a luz de um poste varre); o retrovisor
    1: dict(bg="carro", tensao=0.45, foco=0.0,
            cam25=SEQ(("w:Esse-0.05", INS_A, INS_B),
                      ("w:motorista-0.05", (700, 1180, 1.0, 0.0), (700, 1100, 1.12, 0.08)),
                      ("end", INS_A, INS_B)),
            actors=[dict(FAIXAS, vel=[(0, 1.0)], alfa=[(0, 1.0), ("w:preto-0.2", 1.0), ("w:preto+0.2", 2.6), ("w:preto+1.0", 1.0)]),
                    dict(desenho="retro", d25=1.55, terco_ang=12, batida=["w:preto+0.1"], terco_esc=1.4, terco_comp=200),
                    MOTORISTA_(),
                    dict(desenho="volante", d25=1.0),
                    CARRO_BANCOS,
                    dict(desenho="ins_celular", d25=0.5, de=0.0, some="w:Esse-0.05", telas=[(0, "mapa")]),
                    dict(desenho="ins_retro", d25=0.5, de="w:motorista-0.05")]),
    # 2 — a Larissa, no banco, tenta a porta: pinos das travas descendo (inserto), o retrovisor falando "Larissa", o rosto dela
    2: dict(bg="banco", tensao=0.6, foco=0.0,
            cam25=SEQ(("w:carro+0.09", (700, 1250, 1.0, 0.0), (800, 1230, 1.1, 0.04)),
                      ("w:cinto-0.06", INS_A, INS_B),
                      ("w:Larissa-0.12", (760, 1230, 1.12, 0.04), (800, 1200, 1.2, 0.06)),
                      ("w:não-0.1", INS_A, INS_B),
                      ("end", (800, 1130, 1.9, 0.05), (800, 1100, 2.15, 0.1))),
            actors=[dict(desenho="janela", d25=1.3, vel=[(0, 1.0)]),
                    LARISSA_SENTADA(800, keys=[(0, "sit"), ("w:carro", "reach"), ("w:Larissa", "sit")], h=1000, look=0.5),
                    dict(desenho="ins_travas", d25=0.5, de="w:carro+0.1", some="w:cinto-0.05"),
                    dict(desenho="ins_retro", d25=0.5, de="w:Larissa-0.1", some="w:não-0.1", fala=[("w:Larissa", "w:Larissa+0.55")])]),
    # 3 — a ligação: ela encolhida no canto do banco; a janelinha (pip) mostra o Seu Valdir na porta da festa
    3: dict(bg="banco", tensao=0.55, foco=0.0,
            cam25=SEQ(("end", (470, 1230, 1.2, 0.0), (450, 1210, 1.4, 0.08))),
            pip=dict(bg="calcada_pip", t0="w:Moça-0.1", t1="end", crop=(700, 1400, 900), rotulo="Seu Valdir", x=0.74, y=0.2,
                     actors=[dict(desenho="pisca", carro=True),
                             dict(spec=VALDIR, x=_fx(760), y=_fy(1800), h=640, keys=[(0, "fone"), ("w:vendo-0.2", "shrug")],
                                  prop="phone", prop_until="w:vendo", talk_voice="V", mood="calm", vivo=True)]),
            actors=[dict(desenho="janela", d25=1.3, vel=[(0, 1.0)]),
                    LARISSA_SENTADA(300, keys=[(0, "sit"), ("w:toca-0.1", "encolhe_cel")], h=1000, prop="phone", look=0.0, talk_voice="N",
                                    prop_from="w:toca-0.1")]),
    # 4 — "Eu olho pela janela.": por cima do ombro dela, as faixas de luz que já estão no vidro ficam lentas, param e somem;
    # atrás do vidro molhado aparece a fachada da festa e o Seu Valdir a meio metro; o dolly vai pra janela
    4: dict(bg="banco", tensao=0.8, foco=0.0,
            cam25=SEQ(("pause", (560, 1250, 1.0, 0.0), (760, 1100, 1.25, 0.1)), ("end", (760, 1100, 1.25, 0.1), (1100, 760, 1.9, 0.26))),
            actors=[dict(desenho="janela", d25=1.3, vel=[(0, 1.0), ("w:janela", 1.0), ("pause+0.9", 0.0)],
                         festa=[("pause+0.4", 0.0), ("pause+1.8", 1.0)], alfa=[(0, 1.0), ("pause+0.9", 0.6)]),
                    FESTA_VALDIR("pause+1.3"),
                    ACT(LARISSA, _fx(330), _fy(2400), 1250, [(0, "stand")], costas=True, vivo=True, d25=0.62)]),
    # 5 — ela bate no vidro; contraplano de fora: ele olha direto pro vidro e não vê; o celular acende no banco (corrida cancelada)
    5: dict(bg="banco", tensao=0.9, foco=0.0, fx=dict(shake=("w:bato", "w:Grito+0.6")),
            cam25=SEQ(("w:Ele-0.05", (900, 1200, 1.25, 0.05), (1000, 1180, 1.45, 0.05)),
                      ("w:vê+0.35", INS_A, INS_B), ("end", INS_A, INS_B)),
            actors=[dict(desenho="janela", d25=1.3, vel=[(0, 0.0)], festa=[(0, 1.0)]),
                    FESTA_VALDIR(0.0),
                    LARISSA_SENTADA(860, keys=[(0, "bate_vidro")], h=1000, look=0.8, mood="scared", talk_voice="N"),
                    dict(desenho="ins_fora", d25=0.5, de="w:Ele-0.05", some="w:vê+0.35",
                         tuns=["w:Ele+0.3", "w:Ele+0.9", "w:Ele+1.5", "w:Ele+2.1"],
                         atores=[ACT(FESTA1, _fx(430), _fy(1560), 330, [(0, "stand")], costas=True, vivo=True),
                                 dict(spec=VALDIR, x=_fx(930), y=_fy(2020), h=1010,
                                      keys=[(0, "fone"), ("w:vê-0.2", "stand"), ("w:vê+0.1", "shrug")],
                                      prop="phone", prop_until="w:vê-0.2", look=-0.8, mood="calm", vivo=True)]),
                    dict(desenho="ins_celular_banco", d25=0.5, de="w:vê+0.35"),
                    dict(desenho="onomat", d25=0.45, txt="TUM TUM", pos=(1230, 900), cues=["w:bato+0.1", "w:vidro+0.1", "w:Grito+0.3"], dur=0.5)]),
    # 6 — o motorista vira o tronco por cima do encosto e mostra o rosto inteiro, de frente, na luz do painel; liga o carro
    6: dict(bg="carro", tensao=1.0, foco=0.0,
            cam25=SEQ(("w:vai+0.5", (700, 1000, 1.25, 0.0), (480, 880, 1.8, 0.12)),
                      ("end", (700, 1190, 1.0, 0.0), (700, 1150, 1.08, 0.1))),
            actors=[dict(FAIXAS, vel=[(0, 0.0), ("w:vai+0.5", 0.0), ("w:vai+0.51", 1.6)], cor2=("w:vai+0.5", (255, 40, 30)),
                         alfa=[(0, 0.0), ("w:vai+0.5", 0.0), ("w:vai+0.51", 1.0)]),
                    MOTORISTA_(keys=[(0, "stand")], costas_ate="w:Agora", noblink=True, mood="grin", look=0.0, talk_voice="M"),
                    dict(desenho="volante", d25=1.0, de="w:vai+0.5"),
                    CARRO_BANCOS,
                    ACT(LARISSA, _fx(260), _fy(2500), 900, [(0, "stand")], costas=True, vivo=True, d25=0.55, escuro=0.2)]),
    # 7 — FINAL: a calçada da festa; o Mobi vai embora e, no meio-fio, só a poça rosa e duas lanternas vermelhas sumindo
    7: dict(bg="calcada", tensao=0.5, foco=0.0,
            cta_short="w:placa", cta_txt=("VOCÊ CONFERE", "A PLACA?"), cta_y=880,
            cam25=SEQ(("end", (700, 1180, 1.0, 0.0), (660, 1120, 1.12, 0.14))),
            actors=[dict(desenho="saida", d25=1.0, de="w:Você", ate="w:Assombrado"),
                    ACT(FESTA1, _fx(900), _fy(1500), 250, [(0, "stand")], costas=True, vivo=True, d25=1.6),
                    ACT(FESTA2, _fx(960), _fy(1500), 240, [(0, "stand")], costas=True, vivo=True, d25=1.6)]),
}


def d_pisca(w, sh, a, t):
    """o Mobi branco com o pisca-alerta (laranja, tic-tac) na janelinha da ligação"""
    mb = _L("mobi").resize((900, 420), Image.LANCZOS)
    w.alpha_composite(mb, (380, 1460))
    if int(t * 2.4) % 2 == 0:
        for px, py in ((406, 1692), (1160, 1696)):
            lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse((px - 20, py - 20, px + 20, py + 20), fill=(255, 150, 30, 255))
            w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)))
            w.alpha_composite(lay)


def d_onomat(w, sh, a, t):
    """onomatopeia que pula na tela (TUM TUM)"""
    for c in a["cues"]:
        tb = cue(sh, c)
        if tb <= t < tb + a.get("dur", 0.5):
            u = (t - tb) / a.get("dur", 0.5)
            s = 1 + 0.35 * math.exp(-u * 8)
            im = Image.new("RGBA", (520, 170), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((260, 85), a["txt"], font=font("Black", 100), fill=(255, 214, 60, 255), anchor="mm", stroke_width=8, stroke_fill=(30, 14, 4, 255))
            im = im.resize((int(520 * s), int(170 * s)), Image.LANCZOS)
            w.alpha_composite(_alpha(im, 1 - ease((u - 0.6) / 0.4)), (int(a["pos"][0] - im.width / 2), int(a["pos"][1] - im.height / 2)))


DESENHOS.update(pisca=d_pisca, onomat=d_onomat)
