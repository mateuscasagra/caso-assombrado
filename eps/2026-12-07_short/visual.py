# -*- coding: utf-8 -*-
"""IMAGEM do Short "As pegadas do meu irmão" (lenda do Curupira, 1ª pessoa, Dani 16 anos).

VISUAL = {cena: dict(...)}   (cena = a mesma chave de falas.FALAS)
  bg="mata_tarde"              cenário 2.5D (uma chave de cenas.C25)
  cam25=[(deixa, cx, cy, zoom, avanço), ...]   câmera em px do plano dos bonecos; deixa = 0 | "w:palavra" | "end-0.5"
  foco=0..1 ou [(deixa, v)]    0 tudo nítido, 1 fundo desfocado (foco no boneco)
  actors=[...]                 bonecos (spec=<cast>, x, y (pés), h, keys, look, mood, costas, mov, passos, d25 ...) e desenhos (dict(desenho=...))
  tensao=0..1, fx=dict(shake=(deixa, deixa)), red_flash, flash, cta_short/cta_txt/cta_y
Perspectiva do chão (cenas.py): quem pisa na linha y tem escala esc(y) = (y-1100)/980 e profundidade d25 = prof(y) = 980/(y-1100).
Alturas na linha 2080: Dani 1000, Curupira 860 (menor que a Dani, maior que o Caio), Caio 640.
Desenhos novos (registrados em DESENHOS): curupira, lembranca, anoitece, vagalumes, passaros, vultos, pes_dani.
"""
import math

import numpy as np

from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO...)
from motor import _fx, _fy, _cam25_at
from PIL import ImageChops

import cenas as C
from cast import CAIO, DANI, VOVO
from cenas import esc, prof, trilha_x
from rig import POSES, draw_actor

TITULO = dict(linhas=("E SE OS PASSOS DELE...", "CURUPIRA", "...APONTAREM PRA VOCÊ?"), fundo="mata_tarde_fundo")   # não usado: este Short não tem cartão de título

LUZ_BG = dict(mata_tarde=((1.08, 0.98, 0.86), (0.70, 0.66, 0.74), 1, (255, 176, 96)),
              mata_lemb=((1.08, 0.98, 0.86), (0.70, 0.66, 0.74), 1, (255, 176, 96)),
              acude=((1.1, 0.98, 0.86), (0.72, 0.66, 0.76), -1, (255, 176, 96)),
              mata_noite=((0.74, 0.86, 1.14), (0.46, 0.56, 0.8), -1, (150, 190, 255)),
              clareira=((0.82, 0.92, 1.16), (0.52, 0.62, 0.84), -1, (170, 205, 255)),
              clareira_p=((0.82, 0.92, 1.16), (0.52, 0.62, 0.84), -1, (170, 205, 255)))

# rosto de pavor olhando o chão: olhos ARREGALADOS (sem pálpebra caída) com a pupila embaixo. Só vale pra mood scared/terrified + olhar baixo
import chars as _CH
_face_orig = _CH.face


def _face_pavor(img, cx, cy, r, lw, mood="calm", eyes="open", look=0.0):
    if eyes == "baixo" and mood in ("scared", "terrified"):
        _face_orig(img, cx, cy, r, lw, mood, "open", look)
        d = ImageDraw.Draw(img)
        ex, ey, er = r * 0.37, -r * 0.02, r * 0.25
        erx, ery = er * 1.08, er * 1.22
        for sgn in (-1, 1):
            x0 = cx + sgn * ex
            d.ellipse((x0 - erx + lw, cy + ey - ery + lw, x0 + erx - lw, cy + ey + ery - lw), fill=_CH.WHITE)
            pr = er * 0.4
            px, py = x0 + er * 0.1 * look, cy + ey + ery * 0.52
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=_CH.LINE)
            d.ellipse((px - pr * 0.5, py - pr * 0.7, px - pr * 0.05, py - pr * 0.2), fill=_CH.WHITE)
        return
    return _face_orig(img, cx, cy, r, lw, mood, eyes, look)


_CH.face = _face_pavor

# poses novas (registradas no rig sem mexer nele)
POSES["agacha_toca"] = dict(lean=7, tilt=-4, la=(-20, 10), ra=(38, 6), ll=(-70, 110), rl=(70, -110))
POSES["balanca_a"] = dict(lean=0, tilt=4, la=(-30, 40), ra=(30, -40), ll=(-40, 36), rl=(30, -10))
POSES["balanca_b"] = dict(lean=0, tilt=4, la=(-30, 40), ra=(30, -40), ll=(-26, 6), rl=(46, -38))
POSES["estende"] = dict(lean=2, tilt=4, la=(-12, -6), ra=(100, 6), ll=(-6, 0), rl=(6, 0))


def _ang_ik(sx, sy, tx, ty, l1, l2, lado):
    """ombro (sx, sy) -> mão (tx, ty) com dois segmentos; devolve o cotovelo (lado: -1 cotovelo pra esquerda, 1 pra direita)"""
    dx, dy = tx - sx, ty - sy
    dist = max(1e-6, math.hypot(dx, dy))
    dist = min(dist, (l1 + l2) * 0.999)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    hh = math.sqrt(max(0.0, l1 * l1 - a * a))
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    mx, my = sx + ux * a, sy + uy * a
    ex1, ey1 = mx - uy * hh, my + ux * hh
    ex2, ey2 = mx + uy * hh, my - ux * hh
    c1, c2 = (ex1, ey1), (ex2, ey2)
    return c1 if (c1[0] - mx) * lado >= (c2[0] - mx) * lado else c2


def _vis(sh, a, t):
    """visibilidade 0..1 do Curupira: lista [(deixa, valor)] com interpolação suave (começa invisível na penumbra)"""
    ks = [(cue(sh, c), v) for c, v in a.get("vis", [(0, 1.0)])]
    if t <= ks[0][0]:
        return ks[0][1]
    for (ta, va), (tb, vb) in zip(ks, ks[1:]):
        if t <= tb:
            return va + (vb - va) * ease((t - ta) / max(tb - ta, 1e-6))
    return ks[-1][1]


# ================================================================== O CURUPIRA (desenho próprio: os pés ficam virados pra trás)
PELE = (178, 120, 74)
PELE_ESC = (122, 78, 48)
CONT = (24, 14, 12)


def _curupira_img(h, t, grin, olhar, mao, chama, busto, seed=1):
    """o Curupira de corpo inteiro (ou só o busto): baixo e forte, pele bronzeada com manchas de terra, cabelo vermelho vivo como brasa,
    orelhas pontudas, olhos amarelos, só um cinto de folhas. Os DOIS PÉS ficam virados pra trás (calcanhar na frente, dedos pra trás).
    Coordenadas em unidades de h (x pra direita, y pra cima a partir dos pés); devolve (imagem RGBA, âncora x, âncora y dos pés)."""
    SS = 2 if h <= 1000 else 1
    Hs = h * SS
    x0u, x1u = (-0.62, 0.62) if not busto else (-0.5, 0.5)
    y0u, y1u = (-0.06, 1.12) if not busto else (0.12, 1.12)
    Wp, Hp = int((x1u - x0u) * Hs), int((y1u - y0u) * Hs)
    img = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(3, int(Hs * 0.011))
    rng = np.random.default_rng(seed)

    def p(xu, yu):
        return ((xu - x0u) * Hs, (y1u - yu) * Hs)

    def gro(x, y, r, cor, alpha=255):
        d.ellipse((x - r, y - r, x + r, y + r), fill=cor + (alpha,))

    def membro(a, b, w, cor=PELE, cont=CONT):
        (ax, ay), (bx, by) = p(*a), p(*b)
        wd = w * Hs
        d.line((ax, ay, bx, by), fill=cont + (255,), width=int(wd + lw * 2))
        gro(ax, ay, wd / 2 + lw, cont)
        gro(bx, by, wd / 2 + lw, cont)
        d.line((ax, ay, bx, by), fill=cor + (255,), width=int(wd))
        gro(ax, ay, wd / 2, cor)
        gro(bx, by, wd / 2, cor)

    resp = 1 + 0.012 * math.sin(t * 2.2)
    # brilho quente do cabelo no ar em volta (a cabeleira é brasa)
    gl = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    cx_, cy_ = p(0, 0.76)
    gd.ellipse((cx_ - 0.4 * Hs, cy_ - 0.34 * Hs, cx_ + 0.4 * Hs, cy_ + 0.46 * Hs), fill=(255, 90, 20, 70))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(Hs * 0.07)))
    d = ImageDraw.Draw(img)
    # cabelo comprido (atrás da cabeça e dos ombros, até a cintura): mechas de fogo ondulando
    for i in range(22):
        u = i / 21
        bx = -0.17 + 0.34 * u
        L = 0.46 + 0.22 * math.sin(i * 1.9) * 0.5 + 0.06 * math.sin(t * 3 + i)
        L *= (1.0 if 0.12 < u < 0.88 else 0.8)
        pts_l, pts_r = [], []
        for k in range(9):
            v = k / 8
            sw = 0.018 * math.sin(t * 2.6 + i * 0.9 + v * 5) * v + 0.02 * math.sin(i * 2.3) * v
            xx = bx * (1 + 0.55 * v) + sw
            yy = 0.86 - L * v - 0.05 * (1 - abs(u - 0.5) * 2)
            wd = 0.024 * (1 - v * 0.8)
            pts_l.append(p(xx - wd, yy))
            pts_r.append(p(xx + wd, yy))
        cor = (int(255 - 25 * (i % 3)), int(40 + 45 * math.sin(i) ** 2 + 20 * (i % 2)), int(10 + 15 * (i % 4)))
        d.polygon(pts_l + pts_r[::-1], fill=cor + (255,), outline=(120, 20, 8, 255))
    # pernas com os pés VIRADOS PRA TRÁS: dois pés lado a lado, paralelos, no chão; o calcanhar redondo fica na frente (embaixo)
    # e os cinco dedos apontam pra trás (pra cima no quadro), saindo logo atrás da canela
    for sg in (-1, 1):
        ax_ = 0.105 * sg
        fcx = ax_ + 0.04 * sg                                           # o pé sai um pouco pra fora da canela (paralelo, sem V)
        sh_ = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))                 # sombra de contato no chão
        hx0, hy0 = p(fcx, 0.0)
        ImageDraw.Draw(sh_).ellipse((hx0 - 0.095 * Hs, hy0 - 0.018 * Hs, hx0 + 0.095 * Hs, hy0 + 0.03 * Hs), fill=(0, 0, 0, 130))
        img.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(Hs * 0.01)))
        d = ImageDraw.Draw(img)
        x0_, y0_ = p(fcx - 0.072, 0.108)
        x1_, y1_ = p(fcx + 0.072, 0.0)
        d.ellipse((x0_, y0_, x1_, y1_), fill=PELE_ESC + (255,), outline=CONT + (255,), width=lw * 2)      # o pé (visto de trás pra frente)
        for j in range(5):                                              # os cinco dedos no alto do pé: ele aponta pra trás
            tx_ = fcx + (j - 2) * 0.03
            ty_ = 0.1 + 0.012 * (2 - abs(j - 2)) * 0.5 - 0.004 * abs(j - 2)
            r_ = 0.0185 * Hs if j == (0 if sg > 0 else 4) else 0.0155 * Hs
            gro(*p(tx_, ty_), r_ + lw, CONT)
            gro(*p(tx_, ty_), r_, PELE)
        # calcanhar redondo na frente, embaixo (mais claro): é a parte que aparece pra quem olha
        hxh, hyh = p(fcx, 0.03)
        d.ellipse((hxh - 0.052 * Hs, hyh - 0.034 * Hs, hxh + 0.052 * Hs, hyh + 0.03 * Hs), fill=PELE + (255,), outline=CONT + (255,), width=lw)
        d.arc((hxh - 0.032 * Hs, hyh - 0.02 * Hs, hxh + 0.032 * Hs, hyh + 0.016 * Hs), 20, 160, fill=PELE_ESC + (255,), width=lw)
    for sg in (-1, 1):
        membro((0.075 * sg, 0.33), (0.09 * sg, 0.18), 0.082)
        membro((0.09 * sg, 0.18), (0.105 * sg, 0.06), 0.056)
        gro(*p(0.09 * sg, 0.18), 0.033 * Hs, PELE_ESC)                  # joelho
    # tronco largo e forte (respirando)
    sy0 = 0.66 * resp
    tr = [p(-0.205, sy0), p(0.205, sy0), p(0.16, 0.5), p(0.145, 0.34), p(-0.145, 0.34), p(-0.16, 0.5)]
    d.polygon(tr, fill=PELE + (255,), outline=CONT + (255,))
    d.line(tr + [tr[0]], fill=CONT + (255,), width=lw * 2, joint="curve")
    sd = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
    sdd = ImageDraw.Draw(sd)
    sdd.polygon([p(0.0, sy0 - 0.02), p(0.205, sy0), p(0.16, 0.5), p(0.145, 0.34), p(0.0, 0.34)], fill=(70, 36, 20, 80))     # lado de sombra
    for _ in range(26):                                                 # manchas de terra e musgo na pele
        x, y = rng.uniform(-0.15, 0.15), rng.uniform(0.36, 0.64)
        r = rng.uniform(0.008, 0.026) * Hs
        px_, py_ = p(x, y)
        cor = (70, 96, 50, 120) if rng.random() < 0.3 else (96, 60, 36, 130)
        sdd.ellipse((px_ - r, py_ - r * 0.7, px_ + r, py_ + r * 0.7), fill=cor)
    img.alpha_composite(sd)
    d = ImageDraw.Draw(img)
    for sg in (-1, 1):                                                  # peitoral
        px_, py_ = p(0.07 * sg, 0.56)
        d.arc((px_ - 0.06 * Hs, py_ - 0.05 * Hs, px_ + 0.06 * Hs, py_ + 0.05 * Hs), 20, 160, fill=PELE_ESC + (255,), width=lw)
    # cinto e saia de folhas
    for k in range(9):
        a_ = -0.15 + k * 0.0375
        fx_, fy_ = p(a_, 0.355)
        d.polygon([(fx_ - 0.026 * Hs, fy_), (fx_ + 0.026 * Hs, fy_), (fx_ + 0.014 * Hs, fy_ + 0.13 * Hs + 0.02 * Hs * math.sin(k * 2.1)), (fx_ - 0.014 * Hs, fy_ + 0.12 * Hs)],
                  fill=(int(46 + 14 * (k % 3)), int(96 + 18 * (k % 2)), 44, 255), outline=(14, 36, 16, 255))
        d.line((fx_, fy_, fx_, fy_ + 0.1 * Hs), fill=(24, 60, 26, 255), width=max(1, lw // 2))
    bx0, by0 = p(-0.15, 0.385)
    bx1, by1 = p(0.15, 0.335)
    d.rounded_rectangle((bx0, by0, bx1, by1), int(lw * 1.6), fill=(88, 112, 46, 255), outline=CONT + (255,), width=lw)
    # braços: um com a mão em 'mao' (IK), o outro pendente ou chamando
    ombro = {-1: (-0.2, 0.62 * resp), 1: (0.2, 0.62 * resp)}
    L1, L2 = 0.165, 0.16
    for sg in (-1, 1):
        sxu, syu = ombro[sg]
        alvo, usar = None, False
        if mao and mao.get("lado") == sg:
            alvo = mao["alvo"]
            usar = True
        elif chama and chama.get("lado") == sg:
            alvo = chama["alvo"]
            usar = True
        if not usar:
            alvo = (sxu + 0.07 * sg, syu - 0.3 + 0.01 * math.sin(t * 2 + sg))
        ex, ey = _ang_ik(sxu, syu, alvo[0], alvo[1], L1, L2, sg)
        membro((sxu, syu), (ex, ey), 0.07)
        membro((ex, ey), alvo, 0.062)                                   # antebraço: liga o cotovelo à mão (a mão nunca fica solta)
        gro(*p(sxu, syu), 0.04 * Hs, PELE)
        # mão grande
        hx, hy = p(*alvo)
        if mao and mao.get("lado") == sg:
            d.ellipse((hx - 0.058 * Hs, hy - 0.026 * Hs, hx + 0.058 * Hs, hy + 0.026 * Hs), fill=PELE + (255,), outline=CONT + (255,), width=lw)
            for j in range(5):                                          # dedos caindo sobre o cabelo do menino
                fx_ = hx + (j - 2) * 0.022 * Hs
                d.line((fx_, hy + 0.01 * Hs, fx_ + (j - 2) * 0.004 * Hs, hy + 0.05 * Hs), fill=CONT + (255,), width=int(0.02 * Hs + lw * 2))
                d.line((fx_, hy + 0.01 * Hs, fx_ + (j - 2) * 0.004 * Hs, hy + 0.05 * Hs), fill=PELE + (255,), width=int(0.02 * Hs))
        elif chama and chama.get("lado") == sg:
            gro(hx, hy, 0.036 * Hs, CONT)
            gro(hx, hy, 0.032 * Hs, PELE)
            ph = chama["fase"]                                          # dedo indicador dobrando duas vezes
            ang = math.radians(-60 + 80 * (0.5 - 0.5 * math.cos(ph)))
            fx0, fy0 = hx, hy - 0.03 * Hs
            f1 = (fx0 + math.sin(ang) * 0.06 * Hs * sg * -1, fy0 - math.cos(ang) * 0.06 * Hs)
            f2 = (f1[0] + math.sin(ang * 2.1) * 0.05 * Hs * sg * -1, f1[1] - math.cos(ang * 2.1) * 0.05 * Hs)
            for col, wdt in ((CONT, 0.026 * Hs + lw * 2), (PELE, 0.026 * Hs)):
                d.line((fx0, fy0, f1[0], f1[1], f2[0], f2[1]), fill=col + (255,), width=int(wdt), joint="curve")
            for q in range(3):
                d.line((hx - 0.02 * Hs + q * 0.02 * Hs, hy - 0.02 * Hs, hx - 0.02 * Hs + q * 0.02 * Hs, hy + 0.04 * Hs), fill=PELE + (255,), width=int(0.022 * Hs))
        else:
            gro(hx, hy, 0.04 * Hs, CONT)
            gro(hx, hy, 0.036 * Hs, PELE)
    # pescoço, orelhas pontudas, cabeça
    membro((0, 0.64), (0, 0.72), 0.1)
    hcx, hcy = p(0, 0.805)
    rx, ry = 0.15 * Hs, 0.165 * Hs
    for sg in (-1, 1):
        d.polygon([(hcx + sg * rx * 0.85, hcy - ry * 0.05), (hcx + sg * (rx + 0.085 * Hs), hcy - ry * 0.62), (hcx + sg * rx * 0.9, hcy - ry * 0.42)],
                  fill=PELE + (255,), outline=CONT + (255,))
        d.line((hcx + sg * rx * 0.85, hcy - ry * 0.05, hcx + sg * (rx + 0.085 * Hs), hcy - ry * 0.62, hcx + sg * rx * 0.9, hcy - ry * 0.42, hcx + sg * rx * 0.85, hcy - ry * 0.05),
               fill=CONT + (255,), width=lw * 2, joint="curve")
    d.ellipse((hcx - rx, hcy - ry, hcx + rx, hcy + ry), fill=PELE + (255,), outline=CONT + (255,), width=lw * 2)
    sd = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
    sdd = ImageDraw.Draw(sd)
    sdd.pieslice((hcx - rx, hcy - ry, hcx + rx, hcy + ry), -90, 90, fill=(70, 36, 20, 70))
    for _ in range(9):
        x, y = hcx + rng.uniform(-0.85, 0.85) * rx, hcy + rng.uniform(-0.4, 0.9) * ry
        r = rng.uniform(0.006, 0.016) * Hs
        sdd.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=(96, 60, 36, 120))
    img.alpha_composite(sd)
    d = ImageDraw.Draw(img)
    # franja de fogo na testa
    for i in range(9):
        u = (i - 4) / 4
        bx_, by_ = hcx + u * rx * 0.95, hcy - ry * (0.75 - 0.12 * abs(u))
        tp = (bx_ + u * rx * 0.25 + 0.012 * Hs * math.sin(t * 3 + i), by_ - ry * (0.7 + 0.2 * math.cos(u * 1.3)) - 0.012 * Hs * math.sin(t * 4 + i))
        d.polygon([(bx_ - rx * 0.14, by_ + ry * 0.08), (bx_ + rx * 0.14, by_ + ry * 0.08), tp], fill=(255, int(70 + 70 * (i % 2)), 16, 255), outline=(120, 20, 8, 255))
    # olhos amarelos (brilham), sobrancelhas grossas e bravas, nariz, boca
    for sg in (-1, 1):
        ex, ey = hcx + sg * rx * 0.43, hcy - ry * 0.12
        gl = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse((ex - rx * 0.4, ey - rx * 0.3, ex + rx * 0.4, ey + rx * 0.3), fill=(255, 220, 40, 120))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(rx * 0.12)))
        d = ImageDraw.Draw(img)
        d.ellipse((ex - rx * 0.26, ey - rx * 0.17, ex + rx * 0.26, ey + rx * 0.17), fill=(255, 226, 56, 255), outline=CONT + (255,), width=lw)
        px_ = ex + olhar * rx * 0.1
        d.ellipse((px_ - rx * 0.05, ey - rx * 0.15, px_ + rx * 0.05, ey + rx * 0.15), fill=(20, 8, 4, 255))
        d.polygon([(ex - sg * rx * 0.34, ey - ry * 0.22 - ry * 0.12 * 0), (ex + sg * rx * 0.3, ey - ry * 0.3 + ry * 0.12), (ex + sg * rx * 0.3, ey - ry * 0.16 + ry * 0.12),
                   (ex - sg * rx * 0.34, ey - ry * 0.28 + ry * 0.12)], fill=(60, 18, 8, 255))
    d.polygon([(hcx, hcy - ry * 0.02), (hcx - rx * 0.1, hcy + ry * 0.2), (hcx + rx * 0.1, hcy + ry * 0.2)], fill=PELE_ESC + (255,), outline=CONT + (255,))
    mw, my = rx * 0.55, hcy + ry * 0.5
    if grin:                                                              # sorriso de orelha a orelha, dentes só dentro da boca
        mouth = Image.new("L", (Wp, Hp), 0)
        md = ImageDraw.Draw(mouth)
        pts_top = [(hcx + mw * u, my - ry * 0.06 * (1 - u * u) + ry * 0.05 * u * u * 0) for u in np.linspace(-1, 1, 15)]
        pts_bot = [(hcx + mw * u, my + ry * 0.26 * (1 - u * u)) for u in np.linspace(1, -1, 15)]
        md.polygon(pts_top + pts_bot, fill=255)
        mimg = Image.new("RGBA", (Wp, Hp), (50, 8, 10, 255))
        dd = ImageDraw.Draw(mimg)
        for k in range(10):
            x = hcx - mw + (k + 0.5) * mw * 2 / 10
            dd.rounded_rectangle((x - mw * 0.085, my - ry * 0.08, x + mw * 0.085, my + ry * 0.09), 3, fill=(246, 240, 224, 255), outline=(120, 100, 90, 255))
            dd.rounded_rectangle((x - mw * 0.085, my + ry * 0.12, x + mw * 0.085, my + ry * 0.26), 3, fill=(240, 232, 216, 255), outline=(120, 100, 90, 255))
        dd.ellipse((hcx - mw * 0.5, my + ry * 0.14, hcx + mw * 0.5, my + ry * 0.4), fill=(176, 50, 60, 255))
        img.paste(mimg, (0, 0), mouth)
        d = ImageDraw.Draw(img)
        d.line(pts_top + pts_bot[::-1][:1] + pts_bot + [pts_top[0]], fill=CONT + (255,), width=lw)
    else:
        d.arc((hcx - mw, my - ry * 0.2, hcx + mw, my + ry * 0.2), 20, 160, fill=CONT + (255,), width=lw * 2)
    # sombra no chão
    out = img
    # luz de lua fria por cima
    arr = np.asarray(out, np.float32)
    v = np.linspace(1.08, 0.82, Hp, dtype=np.float32)[:, None, None]
    arr[..., :3] = np.clip(arr[..., :3] * v * np.array([0.9, 0.96, 1.12], np.float32), 0, 255)
    out = Image.fromarray(arr.astype(np.uint8), "RGBA")
    if SS != 1:
        out = out.resize((Wp // SS, Hp // SS), Image.LANCZOS)
    return out, -x0u * h, y1u * h


def d_curupira(w, sh, a, t):
    """o Curupira: x, y = pés no plano; h = altura; vis = [(deixa, 0..1)] (some na penumbra até a revelação);
    mao = dict(lado=-1|1, alvo=(x, y) no plano) -> mão pousada ali (na cabeça do Caio); chama = dict(lado, alvo (rel.)) chamando com o dedo;
    busto=True: só a parte de cima (close)"""
    k = _vis(sh, a, t)
    if k <= 0.01:
        return
    h = a["h"]
    x, y = a["x"], a["y"]
    mao = None
    if a.get("mao"):
        m = a["mao"]
        mao = dict(lado=m["lado"], alvo=((m["alvo"][0] - x) / h, (y - m["alvo"][1]) / h))
    chama = None
    if a.get("chama"):
        c = a["chama"]
        t0, t1 = cue(sh, c["de"]), cue(sh, c["ate"])
        fase = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
        subir = ease((t - t0) / 0.5)
        chama = dict(lado=c["lado"], alvo=(c["alvo"][0], c["alvo"][1] * subir + 0.45 * (1 - subir)), fase=fase * 4 * math.pi + math.pi / 2 if t >= t0 else 0.0)
    grin = a.get("grin", True)
    if a.get("grin_de") is not None and t < cue(sh, a["grin_de"]):
        grin = False
    img, ax, ay = _curupira_img(int(h), round(t, 2), grin, a.get("olhar", 0.0), mao, chama, a.get("busto", False))
    if k < 0.999:                                    # na penumbra: some devagar (pelo alfa) e escurece
        arr = np.asarray(img, np.float32).copy()
        arr[..., :3] *= 0.25 + 0.75 * k
        arr[..., 3] *= k ** 1.6
        img = Image.fromarray(arr.astype(np.uint8), "RGBA")
    # sombra de contato + as pegadas dele no chão: calcanhar pra frente, dedos pra trás
    if not a.get("busto"):
        if k > 0.4:                                   # as pegadas dele na terra, sob os pés: calcanhar pra frente, dedos pra trás (pra cima)
            dd = ImageDraw.Draw(w)
            for k_, (sg, dy_) in enumerate(((-1, 0.24), (1, 0.42), (-1, 0.6))):      # a trilha dele chegando: dedos pra trás (pra cima), bem à frente dos pés
                C._pegada(dd, x + sg * 0.105 * h, y + dy_ * h, 0.2 * h, -1, (22, 26, 36), (150, 178, 214), fy=0.62, esq=sg < 0)
        sd = Image.new("RGBA", (int(h * 1.2), int(h * 0.3)), (0, 0, 0, 0))
        dd = ImageDraw.Draw(sd)
        dd.ellipse((h * 0.2, h * 0.1, h * 1.0, h * 0.2), fill=(0, 0, 0, int(110 * k)))
        sd = sd.filter(ImageFilter.GaussianBlur(h * 0.02))
        w.alpha_composite(sd, (int(x - h * 0.6), int(y - h * 0.15)))
    w.alpha_composite(img, (int(x - ax), int(y - ay)))


DESENHOS["curupira"] = d_curupira


# ================================================================== LEMBRANÇA DA VOVÓ (flash quente e granulado, cena 2)
def _varanda_base():
    key = "varanda_base"
    if key in motor_cache:
        return motor_cache[key]
    t = C.Tela(WW, WH, (60, 40, 30))
    rng = np.random.default_rng(12)
    # parede de tábuas, janela com luz acesa, plantas penduradas, piso de tábuas
    C.pintar(t, C.R((0, 0, WW, 1650), w=WW), (150, 112, 70), cor2=(116, 80, 48), tex="madeira_v", seed=301, escala=1.8, ao=0, contorno=0, var=0.18, gasto=0.4)
    for x in range(0, WW, 120):
        C.linhas(t, lambda d, x=x: d.line((x, 0, x, 1650), fill=(60, 38, 22, 200), width=4))
    C.pintar(t, C.R((760, 520, 1180, 1060), w=WW), (244, 214, 140), cor2=(214, 160, 90), ao=0.3, contorno=4, var=0.1, tex="reboco")
    C.linhas(t, lambda d: [d.line((970, 520, 970, 1060), fill=(90, 58, 34, 255), width=14), d.line((760, 790, 1180, 790), fill=(90, 58, 34, 255), width=14),
                           d.rectangle((748, 508, 1192, 1072), outline=(100, 66, 38, 255), width=18)])
    C.luz(t, 970, 790, 360, (255, 200, 110), 0.5, ry=420)
    for cx_ in (200, 420):                                               # vasos pendurados
        C.linhas(t, lambda d, cx_=cx_: [d.line((cx_, 0, cx_, 420), fill=(60, 44, 30, 255), width=5), d.polygon([(cx_ - 60, 420), (cx_ + 60, 420), (cx_ + 40, 520), (cx_ - 40, 520)], fill=(150, 80, 52, 255))])
        lay = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
        C._samambaia(ImageDraw.Draw(lay), cx_, 440, 260, (60, 110, 50), rng, folhas=9)
        C._comp(t, lay)
    C.pintar(t, C.R((0, 1650, WW, WH), w=WW), (124, 84, 50), cor2=(84, 54, 32), tex="madeira", seed=302, escala=1.6, ao=0, contorno=0, var=0.2, gasto=0.45, grad=(1.1, 0.7))
    for y in (1720, 1830, 1990, 2200):
        C.linhas(t, lambda d, y=y: d.line((0, y, WW, y), fill=(50, 32, 20, 180), width=4))
    # cadeira de madeira atrás da vovó
    C.pintar(t, C.R((350, 1000, 400, 1760), w=WW), (96, 62, 36), tex="madeira_v", seed=303, ao=0.3, contorno=3)
    C.pintar(t, C.R((896, 1000, 946, 1760), w=WW), (96, 62, 36), tex="madeira_v", seed=304, ao=0.3, contorno=3)
    for y in (1040, 1160, 1280):
        C.pintar(t, C.R((350, y, 946, y + 60), w=WW), (112, 74, 44), tex="madeira", seed=305 + y, ao=0.3, contorno=3)
    C.luz(t, 648, 1400, 700, (255, 190, 110), 0.25, ry=900)
    C.grade(t, sombra=(1.0, 0.85, 0.7), luzes=(1.12, 0.98, 0.8))
    C.bloom(t, 190, 30, 0.5)
    C.vinheta(t, 0.7)
    im = t.rgba()
    motor_cache[key] = im
    return im


def _varanda_frente():
    key = "varanda_frente"
    if key in motor_cache:
        return motor_cache[key]
    t = C.Tela(WW, WH, (0, 0, 0))
    ms = []
    # mesinha de madeira na frente (esconde as pernas) com tigela de laranjas e cascas
    m = C.R((250, 1740, 1050, 2060), 18, WW)
    C.sombra(t, m, 0, 30, 24, 0.5)
    C.pintar(t, m, (130, 88, 52), cor2=(94, 62, 36), tex="madeira", seed=310, ao=0.4, contorno=4, var=0.2, gasto=0.4)
    ms.append(m)
    m2 = C.R((230, 1700, 1070, 1760), 14, WW)
    C.pintar(t, m2, (160, 112, 68), tex="madeira", seed=311, ao=0.3, contorno=4)
    ms.append(m2)
    for k in range(5):
        cx_, cy_ = 560 + (k % 3) * 54 + (k // 3) * 24, 1690 - (k // 3) * 34
        mo = C.E((cx_ - 34, cy_ - 34, cx_ + 34, cy_ + 34), WW)
        C.pintar(t, mo, (240, 150, 40), cor2=(208, 100, 24), ao=0.4, contorno=3, var=0.1, tex="papel")
        ms.append(mo)
    bw = C.P([(500, 1700), (760, 1700), (730, 1760), (530, 1760)], WW)
    C.pintar(t, bw, (176, 120, 70), tex="madeira", seed=312, ao=0.3, contorno=3)
    ms.append(bw)
    mm = Image.new("L", (WW, WH), 0)
    for q in ms:
        mm = Image.fromarray(np.maximum(np.asarray(mm), np.asarray(q)))
    C.escurecer(t, 0.9, (1.05, 0.92, 0.78))
    im = t.rgba()
    im.putalpha(mm)
    motor_cache[key] = im
    return im


def _grao_tile(i):
    key = ("grao", i)
    if key not in motor_cache:
        rng = np.random.default_rng(900 + i)
        n = rng.normal(0, 1, (WH // 2, WW // 2)).astype(np.float32)
        a = np.zeros((WH // 2, WW // 2, 4), np.uint8)
        a[..., :3] = np.where(n[..., None] > 0, 255, 0)
        a[..., 3] = np.clip(np.abs(n) * 22, 0, 60).astype(np.uint8)
        motor_cache[key] = Image.fromarray(a, "RGBA").resize((WW, WH), Image.NEAREST)
    return motor_cache[key]


motor_cache = {}


def d_lembranca(w, sh, a, t):
    """flash de lembrança: a varanda do sítio quente e granulada; a vovó de cabelo branco, xale, descascando laranja, dedo levantado pra câmera"""
    base = _varanda_base()
    w.alpha_composite(base)
    t0 = cue(sh, a.get("de", 0.0))
    ts = t - t0
    # a vovó (do rig) sentada atrás da mesinha: mexe a cabeça e o dedo quando fala
    fala = any(wd[3] == "V" and wd[0] <= t < wd[1] for wd in sh["words"])
    dedo = 14 * math.sin(ts * 9) if fala else 4 * math.sin(ts * 3)
    sway = 1.6 * math.sin(ts * 1.7)
    desc = 8 * math.sin(ts * 2.6)                                                       # a mão esquerda gira a laranja (descascando)
    pose = dict(POSES["stand"])
    pose["lean"] = sway
    pose["la"] = (-40 + desc * 0.3, 100 + desc)
    pose["ra"] = (60, 120 + dedo * 0.4)                                                 # antebraço subindo: o dedo aponta pra câmera
    pose["tilt"] = 3 + 3 * math.sin(ts * 2.4)
    Hv = 1000
    img, ax, ay = draw_actor(VOVO, Hv, pose, "determined", "closed" if (ts % 3.3) < 0.12 else "open", 0.0, bool(fala and int(t * 10) % 2 == 0), None, False)
    ox, oy = int(648 - ax), int(1860 - ay)
    w.alpha_composite(img, (ox, oy))

    def mao(key, side):                                                                 # posição da mão no plano (mesma conta do rig)
        lean = math.radians(pose["lean"])
        hipx, hipy = 648, 1860 - 0.255 * Hv
        shl = (0.6 - 0.255) * Hv
        scx, scy = hipx + math.sin(lean) * shl, hipy - math.cos(lean) * shl
        sx_, sy_ = scx + side * Hv * 0.075 * math.cos(lean), scy + side * Hv * 0.075 * math.sin(lean) + Hv * 0.02
        a1, a2 = pose[key]
        ex, ey = sx_ + math.sin(math.radians(a1 + pose["lean"])) * 0.145 * Hv, sy_ + math.cos(math.radians(a1 + pose["lean"])) * 0.145 * Hv
        return ex + math.sin(math.radians(a1 + a2 + pose["lean"])) * 0.135 * Hv, ey + math.cos(math.radians(a1 + a2 + pose["lean"])) * 0.135 * Hv
    dd = ImageDraw.Draw(w)
    lx, ly = mao("la", -1)                                                              # laranja presa na mão esquerda, com a casca em espiral pendurada
    for k in range(3):
        dd.arc((lx - 30 - k * 4, ly - 6 + k * 22, lx + 30 + k * 4, ly + 40 + k * 22), 10, 170, fill=(236, 150, 36, 255), width=7)
    dd.ellipse((lx - 40, ly - 52, lx + 40, ly + 28), fill=(214, 96, 22, 255), outline=(60, 30, 14, 255), width=4)
    dd.ellipse((lx - 28, ly - 42, lx + 24, ly + 6), fill=(244, 156, 40, 255))
    dd.ellipse((lx - 4, ly - 56, lx + 8, ly - 46), fill=(70, 110, 40, 255))
    rx_, ry_ = mao("ra", 1)                                                             # dedo indicador levantado, balançando
    ang = math.radians(dedo * 0.8)
    f1 = (rx_ + math.sin(ang) * 52, ry_ - math.cos(ang) * 52)
    dd.line((rx_, ry_, *f1), fill=(24, 18, 16, 255), width=18)
    dd.line((rx_, ry_, *f1), fill=(212, 168, 138, 255), width=11)
    w.alpha_composite(_varanda_frente())
    # sépia, vinheta pesada e grão que muda a cada quadro
    w.alpha_composite(Image.new("RGBA", w.size, (120, 70, 20, 46)))
    w.alpha_composite(_grao_tile(int(t * 14) % 4))
    k = ease(ts / 0.1)
    if k < 1:                                                                       # entra num lampejo branco curto
        w.alpha_composite(Image.new("RGBA", w.size, (255, 244, 220, int(255 * (1 - k)))))


DESENHOS["lembranca"] = d_lembranca


def d_anoitece(w, sh, a, t):
    """a luz do próprio cenário passa de laranja a azul-escuro em ~1 s (véu azul que cresce por cima do plano)"""
    t0 = cue(sh, a["de"])
    k = ease((t - t0) / a.get("dur", 1.0))
    if k <= 0:
        return
    w.alpha_composite(Image.new("RGBA", w.size, (22, 36, 108, int(150 * k))))
    w.alpha_composite(Image.new("RGBA", w.size, (6, 8, 30, int(70 * k))))


DESENHOS["anoitece"] = d_anoitece


# ================================================================== vaga-lumes, pássaros, vultos (animam o que já está na mata)
def _brilho_sprite():
    if "brilho" not in motor_cache:
        g = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        dd = ImageDraw.Draw(g)
        for r, al in ((46, 40), (32, 80), (20, 140), (9, 255)):
            dd.ellipse((48 - r, 48 - r, 48 + r, 48 + r), fill=(210, 255, 130, al))
        motor_cache["brilho"] = g.filter(ImageFilter.GaussianBlur(3))
    return motor_cache["brilho"]


def d_vagalumes(w, sh, a, t):
    g = _brilho_sprite()
    x0, y0, x1, y1 = a.get("area", (80, 1150, 1216, 2000))
    for i in range(a.get("n", 16)):
        r = np.random.default_rng(500 + i)
        px = x0 + (x1 - x0) * r.random() + 40 * math.sin(t * 0.6 + i * 1.7) + 18 * math.sin(t * 1.3 + i)
        py = y0 + (y1 - y0) * r.random() + 30 * math.sin(t * 0.5 + i * 2.3)
        br = 0.5 + 0.5 * math.sin(t * (1.1 + 0.15 * (i % 5)) + i * 2.1)
        if br < 0.15:
            continue
        s = (0.35 + 0.5 * r.random()) * (0.6 + 0.6 * br)
        im = g.resize((int(96 * s), int(96 * s)), Image.BILINEAR)
        if br < 1:
            im = _alpha_k(im, br)
        w.alpha_composite(im, (int(px - im.width / 2), int(py - im.height / 2)))


def _alpha_k(im, k):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return im


DESENHOS["vagalumes"] = d_vagalumes


def d_passaros(w, sh, a, t):
    """bando de pássaros escuros levantando voo de uma árvore (a partir de 'de')"""
    t0 = cue(sh, a["de"])
    if t < t0:
        return
    ts = t - t0
    x0, y0 = a.get("de_onde", (300, 1100))
    d = ImageDraw.Draw(w)
    for i in range(a.get("n", 9)):
        r = np.random.default_rng(700 + i)
        vx, vy = r.uniform(-120, 260), -r.uniform(260, 520)
        px = x0 + vx * ts + 30 * math.sin(ts * 3 + i)
        py = y0 + vy * ts + 160 * ts * ts * 0.4
        s = r.uniform(30, 60) * (0.7 + 0.5 * min(ts, 1))
        flap = math.sin(ts * 16 + i * 1.3)
        cor = (10, 12, 24, 255)
        d.polygon([(px, py), (px - s, py - s * 0.35 * (0.4 + flap)), (px - s * 0.5, py + s * 0.05)], fill=cor)
        d.polygon([(px, py), (px + s, py - s * 0.35 * (0.4 - flap)), (px + s * 0.5, py + s * 0.05)], fill=cor)
        d.ellipse((px - s * 0.12, py - s * 0.08, px + s * 0.12, py + s * 0.12), fill=cor)


DESENHOS["passaros"] = d_passaros


def d_vultos(w, sh, a, t):
    """arbustos da mata que balançam (um a cada "Dani!") e o vulto baixo de criança que cruza entre os troncos, sempre longe demais.
    eventos = [(deixa, x, y_linha, dir)]"""
    d = ImageDraw.Draw(w)
    for j, (cd, bx, by, dr) in enumerate(a["eventos"]):
        t0 = cue(sh, cd)
        ts = t - t0
        e = esc(by)
        bal = 0.0 if ts < 0 or ts > 1.2 else math.exp(-ts * 2.5) * math.sin(ts * 22)
        r = np.random.default_rng(600 + j)
        for q in range(14):                                                  # moita escura de folhas
            ox, oy = r.uniform(-1, 1) * 120 * e, -abs(r.uniform(0, 1)) * 110 * e
            rr = r.uniform(34, 62) * e
            sw = bal * 22 * e * (1 + oy / (-110 * e + 1e-6) * 0.0 + (-oy) / (110 * e))
            c = (int(18 + 16 * r.random()), int(34 + 28 * r.random()), int(30 + 14 * r.random()), 255)
            d.ellipse((bx + ox + sw - rr, by + oy - rr * 0.8, bx + ox + sw + rr, by + oy + rr * 0.8), fill=c)
        if 0 <= ts <= 1.1:                                                   # o vulto de criança sai da moita e cruza
            u = ts / 1.1
            vx = bx + dr * (60 + 460 * u) * e * 1.4
            hh = 300 * e
            cor = (6, 8, 16, 235)
            d.ellipse((vx - hh * 0.09, by - hh * 0.98, vx + hh * 0.09, by - hh * 0.80), fill=cor)
            d.polygon([(vx - hh * 0.07, by - hh * 0.8), (vx + hh * 0.07, by - hh * 0.8), (vx + hh * 0.09, by - hh * 0.38), (vx - hh * 0.09, by - hh * 0.38)], fill=cor)
            ph = math.sin(ts * 14)
            d.line((vx - hh * 0.03, by - hh * 0.38, vx - hh * 0.03 + ph * hh * 0.07, by), fill=cor, width=max(3, int(hh * 0.05)))
            d.line((vx + hh * 0.03, by - hh * 0.38, vx + hh * 0.03 - ph * hh * 0.07, by), fill=cor, width=max(3, int(hh * 0.05)))


DESENHOS["vultos"] = d_vultos


# ================================================================== close dos pés da Dani (cena 5): os tênis viradas pro lado do Curupira, a trilha atrás virada pra fora
def d_pes_dani(w, sh, a, t):
    """close dos pés (visto de cima, câmera na frente dela): os tênis com a ponta virada pra cima (pro lado do Curupira) e o calcanhar pra baixo
    (pra saída); a trilha de pegadas dela, no chão do cenário, fica com os dedos pra BAIXO (viradas pra fora)"""
    x0, y0 = a["x"], a["y"]
    if a.get("de") is not None and t < cue(sh, a["de"]):
        return
    resp = math.sin(t * 5) * 1.5
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    perfil = [(0.0, 0.0), (0.05, 0.3), (0.2, 0.38), (0.4, 0.34), (0.6, 0.42), (0.8, 0.46), (0.93, 0.36), (1.0, 0.0)]       # u: 0 calcanhar .. 1 ponta; meia-largura
    for sg in (-1, 1):
        cx = x0 + sg * 92 + (4 * sg)
        cy = y0 + resp * sg
        L = 250
        ang = math.radians(8 * sg)

        def pt(u, v):
            x, y = v * 120, -(u - 0.5) * L                         # ponta pra cima
            return (cx + x * math.cos(ang) - y * math.sin(ang) * -1 * 0 + y * math.sin(ang) * -1, cy + y * math.cos(ang) + x * math.sin(ang) * 0)
        outline = [pt(u, -v) for u, v in perfil] + [pt(u, v) for u, v in perfil][::-1]
        sombra = Image.new("RGBA", w.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).polygon([(x + 10, y + 14) for x, y in outline], fill=(0, 0, 0, 140))
        lay.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(9)))
        # perna: sai do calcanhar pra baixo (vem em direção à câmera), meia branca e pele
        hx, hy = pt(0.02, 0)
        d.rectangle((hx - 36, hy, hx + 36, hy + 420), fill=(24, 14, 12, 255))
        d.rectangle((hx - 30, hy, hx + 30, hy + 420), fill=(168, 118, 86, 255))
        d.rectangle((hx - 32, hy + 6, hx + 32, hy + 110), fill=(240, 240, 234, 255))
        d.line((hx - 32, hy + 110, hx + 32, hy + 110), fill=(150, 150, 146, 255), width=3)
        d.polygon([(x + 5, y + 5) for x, y in outline], fill=(20, 12, 10, 255))
        d.polygon(outline, fill=(236, 236, 230, 255))                                         # sola branca aparecendo na borda
        inner = [pt(u, -v * 0.93) for u, v in perfil] + [pt(u, v * 0.93) for u, v in perfil][::-1]
        d.polygon(inner, fill=(178, 158, 126, 255), outline=(24, 14, 12, 255))
        d.polygon([pt(0.72, -0.34), pt(0.84, -0.4), pt(0.95, -0.2), pt(0.97, 0.0), pt(0.95, 0.2), pt(0.84, 0.4), pt(0.72, 0.34)], fill=(242, 242, 236, 255), outline=(24, 14, 12, 255))   # biqueira
        d.polygon([pt(0.18, -0.3), pt(0.32, -0.28), pt(0.32, 0.28), pt(0.18, 0.3)], fill=(150, 132, 104, 255), outline=(24, 14, 12, 255))      # boca do tênis
        for q in range(4):                                                                       # cadarço
            ya = 0.36 + q * 0.085
            d.line((*pt(ya, -0.24), *pt(ya + 0.045, 0.24)), fill=(240, 240, 232, 255), width=7)
            d.line((*pt(ya + 0.045, -0.24), *pt(ya, 0.24)), fill=(240, 240, 232, 255), width=7)
        rr = np.random.default_rng(int(cx))
        for _ in range(26):                                                                      # barro nos tênis
            u, v = rr.uniform(0.02, 0.95), rr.uniform(-0.38, 0.38)
            qx, qy = pt(u, v)
            r = rr.uniform(4, 11)
            d.ellipse((qx - r, qy - r * 0.7, qx + r, qy + r * 0.7), fill=(88, 60, 40, 235))
    w.alpha_composite(lay)


DESENHOS["pes_dani"] = d_pes_dani


# ================================================================== helpers de posição (perspectiva do chão)
def DANI_(y, x, keys, **kw):
    """a Dani na linha y: altura e profundidade vêm da perspectiva"""
    base = dict(spec=DANI, x=_fx(x), y=_fy(y), h=1000 * esc(y), keys=keys, vivo=True, d25=round(prof(y), 3))
    base.update(kw)
    return base


def CAIO_(y, x, keys, **kw):
    base = dict(spec=CAIO, x=_fx(x), y=_fy(y), h=640 * esc(y), keys=keys, vivo=True, d25=round(prof(y), 3))
    base.update(kw)
    return base


def CURU(y, x, **kw):
    base = dict(desenho="curupira", x=x, y=y, h=900 * esc(y), d25=round(prof(y), 3))
    base.update(kw)
    return base


def TREME(y, x, h, dur, amp=3.0):
    """caminho de tremor (a Dani tremendo): pequenos deslocamentos a cada ~0.07 s"""
    rng = np.random.default_rng(5)
    out = []
    for i in range(int(dur / 0.07)):
        out.append((i * 0.07, _fx(x) + rng.uniform(-amp, amp) / WW * 1.0, _fy(y) + rng.uniform(-amp, amp) / WH, h))
    return [(c, px, py, hh) for c, px, py, hh in out]


# ------------------------------------------------------------------ as cenas
Y0 = 1790                                   # linha do Caio (e do tronco) na clareira
CAIO_H = 640 * esc(Y0)
BALANCA = [(0, "balanca_a")] + [(round(0.7 * k, 2), "balanca_b" if k % 2 else "balanca_a") for k in range(1, 15)]
Y_CUR = 1730
CAIO_X = 500
CUR_X = 770
HAND_ALVO = (CAIO_X, Y0 - CAIO_H * 1.02 + 6)         # o topo da cabeça do Caio

VISUAL = {
    # 0 — gancho: a pegada grande na lama (dedos virados pra câmera), a trilha indo pra mata; a Dani agachada toca a lama ao lado de uma
    0: dict(bg="mata_lemb", tensao=0.35,
            cam25=[(0, 850, 1500, 1.6, 0.0), ("end", 800, 1300, 1.0, 0.08)], foco=0.0,
            actors=[DANI_(1620, 720, [(0, "agacha_toca")], costas=True, mood="worried", lift=-0.185 * 1000 * esc(1620))]),
    # 1 — a beira do açude no fim da tarde; ela levanta e corre pela trilha (câmera acompanha de costas); o barbante vermelho na entrada da mata
    1: dict(bg="acude", tensao=0.4,
            cam25=[(0, 700, 1720, 1.0, 0.0), ("w:Eu", 720, 1700, 1.05, 0.03), ("end", 900, 1560, 1.18, 0.12)], foco=0.2,
            actors=[DANI_(2040, 470, [(0, "stand")], some="w:Eu", mood="worried", look=0.6, olhar="baixo", olhar_ate="w:Eu-0.4"),
                    DANI_(2040, 470, [(0, "run")], de="w:Eu", costas=True, passos=("w:Eu", "end"),
                          mov=[("w:Eu", _fx(470), _fy(2040), 1000 * esc(2040)), ("w:trilha", _fx(850), _fy(1900), 1000 * esc(1900)), ("end", _fx(1130), _fy(1790), 1000 * esc(1790))])]),
    # 2 — a lembrança da vovó (flash quente), de volta pra mata o céu passa de laranja pra azul-escuro
    2: dict(bg="mata_lemb", tensao=0.55,
            cam25=[(0, 648, 1330, 1.06, 0.0), ("end", 648, 1260, 1.14, 0.06)], foco=0.1,
            actors=[DANI_(1900, 640, [(0, "stand")], costas=True, passos=("w:segui", "end"),
                          mov=[(0, _fx(640), _fy(1900), 1000 * esc(1900)), ("w:segui", _fx(640), _fy(1900), 1000 * esc(1900)), ("end", _fx(700), _fy(1800), 1000 * esc(1800))]),
                    dict(desenho="lembranca", de="w:Pegada-0.15", some="w:Eu-0.05", d25=1.0),
                    dict(desenho="anoitece", de="w:Eu", dur=1.1, d25=1.0)]),
    # 3 — a voz muda de lugar: a câmera gira em volta dela, moitas balançam, vultos de criança, o assobio levanta os pássaros
    3: dict(bg="mata_noite", tensao=0.75,
            cam25=[(0, 640, 1640, 1.1, 0.0), ("w:Dani", 860, 1640, 1.18, 0.03), ("w:Aqui", 600, 1640, 1.2, 0.04), ("w:esquerda", 470, 1630, 1.22, 0.06),
                   ("w:Depois", 640, 1640, 1.24, 0.07), ("w:direita", 920, 1620, 1.25, 0.08),
                   ("w:trás", 720, 1650, 1.3, 0.1), ("end", 660, 1660, 1.38, 0.14)], foco=[(0, 0.4), ("end", 0.8)],
            actors=[dict(desenho="passaros", de="w:Da", de_onde=(260, 1150), n=9, d25=2.6),
                    # um vulto por chamado, alternando os lados: direita, esquerda (perto do centro), esquerda, direita, atrás (centro, ao fundo)
                    dict(desenho="vultos", d25=1.8,
                         eventos=[("w:Dani", 1130, 1560, -1), ("w:Aqui", 520, 1530, -1), ("w:esquerda", 330, 1610, 1), ("w:direita", 1180, 1590, -1), ("w:trás", 760, 1440, 1)]),
                    dict(desenho="vagalumes", n=18, d25=1.2),
                    DANI_(1900, 700, [(0, "stand")], mood="scared", looks=[(0, 0.4), ("w:Dani", 0.9), ("w:Aqui", -0.6), ("w:esquerda", -1.0), ("w:Depois-0.0", 0.3), ("w:direita", 1.0),
                                                                          ("w:trás", -0.2)],
                            moods=[("w:trás", "terrified")])]),
    # 4 — a clareira: o Caio no tronco, sorrindo; o Curupira emerge da penumbra atrás dele com a mão na cabeça do menino
    4: dict(bg="clareira", tensao=0.85, flash="w:alguém",
            cam25=[(0, 520, 1470, 1.9, 0.0), ("w:E", 530, 1480, 1.8, 0.02), ("w:alguém", 600, 1600, 1.35, 0.08), ("end", 620, 1620, 1.2, 0.1)], foco=[(0, 0.2), ("w:alguém", 0.0)],
            actors=[CURU(Y_CUR, CUR_X, vis=[(0, 0.0), ("w:pé", 0.0), ("w:alguém", 1.0)], mao=dict(lado=-1, alvo=HAND_ALVO)),
                    dict(layer="cl25_tronco", d25=round(prof(Y0), 3)),
                    CAIO_(Y0, CAIO_X, BALANCA, mood="grin", noblink=True, look=0.0),
                    dict(desenho="vagalumes", n=14, d25=1.3),
                    DANI_(2150, 230, [(0, "stand")], costas=True)]),
    # 5 — ele me olhou: close no Curupira chamando com o dedo; corte pra Dani recuando; close dos pés; a câmera sobe até o rosto dela
    5: dict(bg="clareira_p", tensao=0.9,
            cam25=[(0, 648, 1190, 1.0, 0.0), ("w:perto+0.05", 648, 1210, 1.12, 0.05),
                   ("w:perto+0.1", 600, 1560, 1.35, 0.0), (5.75, 596, 1560, 1.5, 0.02),
                   (6.05, 590, 1900, 2.2, 0.0), (7.3, 590, 1880, 2.15, 0.0),
                   ("end", 596, 1250, 1.8, 0.05)],
            foco=[(0, 1.0), ("w:perto+0.05", 1.0), ("w:perto+0.1", 0.0), (7.3, 0.0), ("end", 0.3)],
            actors=[dict(desenho="curupira", x=648, y=2560, h=1800, busto=True, d25=1.0, olhar=0.0, some="w:perto+0.1",
                         chama=dict(lado=1, alvo=(0.21, 0.62), de="w:E", ate="w:mais"), grin_de="w:Sorriu"),
                    dict(desenho="vagalumes", n=12, d25=1.3),
                    # a Dani recua um passo, olha o chão de olhos arregalados (as pegadas dela, viradas, vêm até os pés) e depois olha pra câmera
                    DANI_(1790, 590, [(0, "stand")], de="w:perto+0.1", mood="scared", moods=[(7.3, "terrified")], olhar="baixo", olhar_ate=7.3, noblink=True, look=0.0,
                          mov=[("w:perto+0.1", _fx(590), _fy(1760), 1000 * esc(1760)), (5.9, _fx(590), _fy(1790), 1000 * esc(1790))])]),
    # 6 — chamada final: o Caio de mãos dadas com o Curupira, os dois olhando pra Dani, que estende a mão sem saber pra onde ir
    6: dict(bg="clareira_p", tensao=0.85, cta_short="w:você", cta_txt=("VOCÊ", "SEGUE?"), cta_y=300,
            cam25=[(0, 640, 1180, 1.0, 0.0), ("end", 650, 1210, 1.08, 0.06)], foco=0.0,
            actors=[CURU(1760, 1010, mao=dict(lado=-1, alvo=(983, 1760 - 640 * esc(1760) * 0.38 - 4)), olhar=-0.8, vis=[(0, 1.0)]),
                    CAIO_(1760, 800, [(0, "hold_hand")], mood="grin", noblink=True, look=-0.8),
                    dict(desenho="vagalumes", n=12, d25=1.3),
                    DANI_(2150, 280, [(0, "estende")], costas=True, vivo=False,
                          mov=TREME(2150, 280, 1000 * esc(2150), 8.4, 2.5))]),
}
