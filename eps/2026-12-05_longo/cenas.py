# -*- coding: utf-8 -*-
"""Cenários do episódio "Chupa-Cabra no sítio do meu avô" (longo 16:9), desenhados 100% em código e em CAMADAS para o motor 2.5D
(nada de Figma ou imagem de IA). Plano dos bonecos 2304x1296; fundo com 2688 de largura (a câmera anda).

Cenários (cada um com a chave em C25, no fim do arquivo):
  quarto        quarto dos fundos da casa do sítio (noite): janela de madeira com luar, cama de ferro, lamparina
  terreiro_dia  terreiro de manhã nublada: casa caiada, galinheiro, mangueira, canavial, morro azulado
  terreiro_noite  o mesmo terreiro à noite, com luar entre nuvens (banheirinho de madeira ao longe)
  curral_noite / curral_dia   curral de tábua velha com cocho, mourão e telhado
  parede_janela  a janela do quarto vista de fora (riscos na madeira) e o chão de terra embaixo dela
  sala_noite / sala_manha   sala do sítio (porta da frente, santo, relógio, rádio, corredor dos quartos)
  cozinha       cozinha com fogão a lenha, chaminé de tijolo, filtro de barro, porta do terreiro
  quarto_vo     quarto do Vô (guarda-roupa de madeira escura)
  apto          quarto de apartamento do Caio adulto (luz da cidade pela persiana)
  alojamento    alojamento de madeira da fazenda (só aparece na janelinha da ligação)
Acabamento (regra 46): textura e variação de cor em tudo, várias luzes coloridas, grade de cor, bloom, natureza em camadas com luar.
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar,
                       rachaduras, sombra, vinheta)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
os.makedirs(OUT, exist_ok=True)
CURTO = config_ep.FORMATO == "short"
WW, H = (1296, 2304) if CURTO else (2304, 1296)     # plano dos bonecos
W = 1536 if CURTO else 2688                          # fundo mais largo (a câmera anda)
LINE = (22, 16, 14)
CHAO = 1210                                          # pés de quem está em primeiro plano

# ------------------------------------------------------------------ pontos usados pelo visual.py
QU_JAN = (640, 250, 1040, 700)         # quarto: janela (vidro)
QU_CAMA = (1130, 760, 2060, 1010)      # quarto: cama (x0, topo do colchão, x1, base)
TE_CASA = (150, 430, 1150, 780)        # terreiro: casa (x0, topo da parede, x1, base)
TE_COZ = (820, 560, 960, 780)          # terreiro: porta da cozinha
TE_BANH = (1960, 600, 2060, 780)       # terreiro à noite: banheirinho de madeira lá longe
TE_CANA = (1640, 560, 2688, 1190)      # canavial (caixa)
CU_COCHO = (700, 930, 1500, 1090)      # curral: cocho (frente)
CU_TELHADO = (1000, 270, 2300, 520)    # curral: beira do telhado
PJ_JAN = (900, 250, 1500, 760)         # parede de fora: janela do quarto
SL_PORTA = (170, 260, 470, 900)        # sala: porta da frente
SL_COR = (1900, 280, 2200, 900)        # sala: boca do corredor dos quartos
SL_RELOGIO = (1100, 300, 1240, 560)    # sala: relógio de parede
SL_SOFA = (780, 1760)                  # sala: x0, x1 das costas do sofá
CZ_FOGAO = (900, 470, 1560, 900)       # cozinha: fogão a lenha e chaminé (caixa)
CZ_BOCA = (1060, 700, 1260, 860)       # cozinha: boca do fogão
CZ_PORTA = (250, 280, 560, 900)        # cozinha: porta do terreiro
QV_ARMARIO = (1500, 330, 2100, 900)    # quarto do Vô: guarda-roupa
AP_ARMARIO = (1700, 250, 2300, 960)    # apartamento: guarda-roupa
AP_CAMA = (700, 800, 1650, 1000)       # apartamento: cama


def R(box, raio=0, w=None):
    return mask_rect(w or W, H, box, raio)


def P(pts, w=None):
    return mask_poly(w or W, H, pts)


def E(box, w=None):
    return mask_ellipse(w or W, H, box)


def _sprite(t, masks, nome, blur=0):
    """salva o que foi pintado na Tela 't' dentro das máscaras como PNG transparente (recortado) + a posição do recorte"""
    m = Image.new("L", masks[0].size, 0)
    for mk in masks:
        m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(mk)))
    im = Image.fromarray(np.clip(t.a, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(m)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    bb = im.getchannel("A").getbbox()
    im.crop(bb).save(os.path.join(OUT, nome + ".png"))
    with open(os.path.join(OUT, nome + ".txt"), "w") as f:
        f.write(f"{bb[0]} {bb[1]}")
    print("ok", nome)


class Camada:
    """objeto do plano dos bonecos (mundo 2304x1296): pinta numa Tela e guarda a máscara -> PNG do tamanho do mundo"""
    def __init__(self):
        self.t = Tela(WW, H, (0, 0, 0))
        self.uni = Image.new("L", (WW, H), 0)

    def m(self, mask):
        self.uni.paste(255, (0, 0), mask)
        return mask

    def salvar(self, nome, fim=None):
        if fim:
            fim(self.t)
        im = Image.fromarray(np.clip(self.t.a, 0, 255).astype(np.uint8)).convert("RGBA")
        im.putalpha(self.uni)
        im.save(os.path.join(OUT, nome + ".png"))
        print("ok", nome)


def fim(t, nome, esc=0.86, cor=(0.92, 0.94, 1.06), bl=(190, 34, 0.6), vig=0.3, gr=4, seed=0, g=None):
    escurecer(t, esc, cor)
    grade(t, **(g or {}))
    if bl:
        bloom(t, *bl)
    if vig:
        vinheta(t, vig)
    grao(t, gr, 100 + seed)
    t.salvar(os.path.join(OUT, nome + ".png"))
    print("ok", nome)


# ------------------------------------------------------------------ peças de natureza (camadas com luar)
def _blob(w, h, cx, cy, rx, ry, seed, n=26, esp=0.55):
    """máscara de copa de árvore: vários círculos amontoados"""
    rng = np.random.default_rng(seed)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.0, 1.0) ** 0.6
        x, y = cx + math.cos(a) * rx * r * 0.75, cy + math.sin(a) * ry * r * 0.7
        rr = rng.uniform(0.28, 0.5) * min(rx, ry) * (1 - 0.3 * r) + 10
        d.ellipse((x - rr, y - rr * 0.85, x + rr, y + rr * 0.85), fill=255)
    return m.filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 110 else 0)


def rim(t, mask, cor, k=0.5, dx=-8, dy=-8, larg=3):
    """luz de borda (luar) do lado de cima/esquerda de uma forma"""
    sh = ImageChops.offset(mask, -dx, -dy)
    borda = ImageChops.subtract(mask, sh).filter(ImageFilter.GaussianBlur(larg))
    b = np.asarray(borda, np.float32)[..., None] / 255
    bb = borda.getbbox()
    if not bb:
        return
    t.a += b * np.array(cor, np.float32) * k


def copa(t, cx, cy, rx, ry, cor, cor2, seed, luar=(190, 210, 255), k=0.5, tronco=None, w=None):
    """árvore grande de copa: tronco + copa texturizada, mancha de luar na borda"""
    w = w or W
    ms = []
    if tronco:
        x0, base = tronco
        tw = rx * 0.07
        mt = P([(x0 - tw, base), (x0 - tw * 0.6, cy), (x0 + tw * 0.6, cy), (x0 + tw, base)], w)
        pintar(t, mt, (52, 40, 40), tex="madeira_v", seed=seed, ao=0.3, contorno=0, var=0.15)
        ms.append(mt)
    mk = _blob(w, H, cx, cy, rx, ry, seed)
    pintar(t, mk, cor, cor2=cor2, tex="reboco", seed=seed + 3, escala=0.5, grad=(1.15, 0.7), ao=0.0, contorno=0, var=0.3)
    if luar:
        rim(t, mk, luar, k, -14, -16, 7)
    ms.append(mk)
    return ms


def morro(t, base, alt, cor, cor2, seed, x0=0, x1=None, onda=1.0, w=None, clip=None):
    """silhueta de morro/serra (soma de senos), pintada com textura"""
    x1 = x1 or W
    rng = np.random.default_rng(seed)
    f = [(rng.uniform(0.0007, 0.004), rng.uniform(0, 6.28), rng.uniform(0.3, 1)) for _ in range(5)]
    pts = [(x0, base + 400)]
    for x in range(int(x0), int(x1) + 20, 20):
        y = base - alt * (0.55 + 0.45 * sum(a * math.sin(x * fr + ph) for fr, ph, a in f) / sum(a for _, _, a in f)) * onda
        pts.append((x, y))
    pts.append((x1, base + 400))
    m = P(pts, w)
    if clip is not None:
        m = ImageChops.multiply(m, clip)
    pintar(t, m, cor, cor2=cor2, tex="reboco", seed=seed, escala=2, grad=(1.1, 0.85), ao=0.0, contorno=0, var=0.1)
    return m


def capim(t, x0, x1, base, alt, cor, seed, dens=0.5, esp=3, vento=0.0, luar=None):
    """capim alto: lâminas curvas (tons variados). luar: cor da ponta iluminada"""
    rng = np.random.default_rng(seed)
    n = int((x1 - x0) * dens)

    def des(d):
        for _ in range(n):
            x = rng.uniform(x0, x1)
            hh = alt * rng.uniform(0.35, 1.0)
            tom = rng.uniform(0.6, 1.25)
            c = tuple(int(min(255, v * tom)) for v in cor) + (255,)
            lean = rng.uniform(-0.35, 0.35) * hh + vento * hh
            b = base + rng.uniform(-8, 12)
            d.line((x, b, x + lean * 0.4, b - hh * 0.6, x + lean, b - hh), fill=c, width=int(esp * rng.uniform(0.7, 1.5)), joint="curve")
            if luar and rng.random() < 0.35:
                d.line((x + lean * 0.8, b - hh * 0.85, x + lean, b - hh), fill=luar + (230,), width=2)
    linhas(t, des)


def lua(t, cx, cy, r, halo=(190, 210, 255), k=0.55):
    luz(t, cx, cy, r * 6, halo, k * 0.45, ry=r * 5)
    luz(t, cx, cy, r * 2.4, halo, k * 0.6)
    pintar(t, E((cx - r, cy - r, cx + r, cy + r)), (246, 244, 226), cor2=(220, 224, 214), ao=0.0, contorno=0, var=0.08)
    m = E((cx - r * 0.5, cy - r * 0.45, cx - r * 0.12, cy - r * 0.1))
    pintar(t, m, (216, 216, 200), ao=0.0, contorno=0, var=0.05)


def estrelas(t, y0, y1, n=120, seed=1, k=0.6):
    rng = np.random.default_rng(seed)

    def des(d):
        for _ in range(n):
            x, y = rng.uniform(0, W), rng.uniform(y0, y1)
            a = int(rng.uniform(80, 230) * k)
            r = rng.choice([1, 1, 1, 2])
            d.ellipse((x - r, y - r, x + r, y + r), fill=(235, 235, 255, a))
    linhas(t, des)


def ceu_noite(t, y1, nuvens=True, seed=2, lua_pos=(2150, 170)):
    """céu gradiente (índigo -> azul-petróleo no horizonte), estrelas, lua com halo e nuvens que passam na frente"""
    pintar(t, R((0, 0, W, y1)), (14, 18, 52), cor2=(66, 92, 132), tex=None, grad=(1.0, 1.0), ao=0.0, contorno=0, var=0.05)
    estrelas(t, 0, y1 * 0.7, 150, seed)
    lua(t, lua_pos[0], lua_pos[1], 48)
    if nuvens:
        rng = np.random.default_rng(seed + 5)
        for k in range(7):
            cx, cy = rng.uniform(0, W), rng.uniform(60, y1 * 0.8)
            m = Image.new("L", (W, H), 0)
            d = ImageDraw.Draw(m)
            for _ in range(14):
                x, y = cx + rng.normal(0, 150), cy + rng.normal(0, 18)
                d.ellipse((x - rng.uniform(60, 150), y - rng.uniform(10, 26), x + rng.uniform(60, 150), y + rng.uniform(10, 26)), fill=255)
            m = m.filter(ImageFilter.GaussianBlur(14))
            pintar(t, m.point(lambda v: 255 if v > 100 else 0), (38, 50, 86), cor2=(70, 86, 124), ao=0.0, contorno=0, var=0.1, grad=(1.2, 0.9))


def ceu_dia(t, y1, seed=3):
    """manhã nublada: céu cinza-azulado, nuvens grandes em camadas, um clarão pálido no horizonte"""
    pintar(t, R((0, 0, W, y1)), (118, 130, 150), cor2=(204, 200, 190), grad=(1.0, 1.0), ao=0.0, contorno=0, var=0.05)
    rng = np.random.default_rng(seed)
    for k in range(10):
        cx, cy = rng.uniform(0, W), rng.uniform(30, y1 * 0.9)
        m = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(m)
        for _ in range(16):
            x, y = cx + rng.normal(0, 200), cy + rng.normal(0, 24)
            d.ellipse((x - rng.uniform(90, 220), y - rng.uniform(14, 34), x + rng.uniform(90, 220), y + rng.uniform(14, 34)), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(18))
        pintar(t, m.point(lambda v: 255 if v > 90 else 0), (132, 140, 156), cor2=(190, 190, 192), ao=0.0, contorno=0, var=0.14, grad=(1.1, 0.85))
    luz(t, W * 0.55, y1 - 20, 800, (255, 236, 200), 0.22, ry=160)


# ------------------------------------------------------------------ objetos
def telhado(t, x0, x1, ytop, ybase, cor, seed, fim_esq=0, fim_dir=0, telhas=True, quebrada=False):
    """telhado de telha colonial (trapézio) com fileiras de telhas, desgaste e beiral com sombra"""
    pts = [(x0 + fim_esq, ytop), (x1 - fim_dir, ytop), (x1, ybase), (x0, ybase)]
    m = P(pts)
    sombra(t, m, 0, 16, 14, 0.4)
    pintar(t, m, cor, cor2=tuple(int(v * 0.72) for v in cor), tex="reboco", seed=seed, escala=0.5, grad=(1.1, 0.8), ao=0.2, contorno=3, var=0.28, gasto=0.4)
    if telhas:
        def des(d):
            for k in range(1, 9):
                y = ytop + (ybase - ytop) * k / 9
                d.line((x0 + fim_esq * (1 - k / 9), y, x1 - fim_dir * (1 - k / 9), y), fill=(40, 20, 18, 120), width=3)
            for xx in range(int(x0), int(x1), 34):
                d.line((xx + fim_esq * 0.5, ytop, xx, ybase), fill=(40, 20, 18, 70), width=2)
        linhas(t, des)
    if quebrada:
        rng = np.random.default_rng(seed)
        for _ in range(3):
            bx, by = rng.uniform(x0 + 100, x1 - 100), rng.uniform(ytop + 20, ybase - 30)
            pintar(t, P([(bx, by), (bx + 46, by + 6), (bx + 30, by + 34), (bx - 8, by + 26)]), (14, 10, 12), ao=0.0, contorno=0, var=0.0)
    return m


def parede_caiada(t, box, seed, cor=(212, 204, 182), suja=0.45):
    """parede de pau a pique caiada e descascando: reboco com manchas, tijolo/barro aparecendo, rachaduras"""
    m = R(box)
    pintar(t, m, cor, cor2=tuple(int(v * 0.78) for v in cor), tex="reboco", seed=seed, escala=1.4, grad=(1.05, 0.82), ao=0.2, contorno=3, var=0.2, gasto=suja)
    x0, y0, x1, y1 = box
    rng = np.random.default_rng(seed)
    for _ in range(9):
        bx, by = rng.uniform(x0 + 30, x1 - 80), rng.uniform(y0 + 40, y1 - 80)
        pol = [(bx + rng.uniform(-40, 40), by + rng.uniform(-30, 30)) for _ in range(6)]
        pol.sort(key=lambda p: math.atan2(p[1] - by, p[0] - bx))
        pintar(t, P(pol), (150, 104, 82), cor2=(120, 80, 62), tex="reboco", seed=seed + 7, ao=0.25, contorno=0, var=0.2)
    rachaduras(t, box, 8, seed)
    # barra de terra (umidade) embaixo
    pintar(t, R((x0, y1 - 70, x1, y1)), (112, 92, 78), cor2=(86, 70, 60), tex="reboco", seed=seed + 2, ao=0.0, contorno=0, var=0.18, gasto=0.4)
    return m


def tabuas(t, box, cor, seed, cor2=None, dir_v=True, sep=(34, 22, 18), gasto=0.35, lado=0.0):
    """parede/cerca de tábuas velhas: cada tábua com tom próprio, frestas escuras, pregos"""
    x0, y0, x1, y1 = box
    rng = np.random.default_rng(seed)
    n = max(1, int((x1 - x0) / 46)) if dir_v else max(1, int((y1 - y0) / 46))
    for k in range(n):
        if dir_v:
            xa, xb = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            bx = (xa + 1, y0, xb - 1, y1 - rng.uniform(0, 16))
        else:
            ya, yb = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
            bx = (x0, ya + 1, x1 - rng.uniform(0, 16), yb - 1)
        tom = rng.uniform(0.78, 1.18)
        c = tuple(min(255, int(v * tom)) for v in cor)
        pintar(t, R(bx), c, cor2=cor2, tex="madeira_v" if dir_v else "madeira", seed=seed + k, grad=(1.05, 0.85), ao=0.2, contorno=2, var=0.18, gasto=gasto, lado=lado)
        for yy in ((bx[1] + 20, bx[3] - 20) if dir_v else ()):
            linhas(t, lambda d, xx=(bx[0] + bx[2]) / 2, yy=yy: d.ellipse((xx - 3, yy - 3, xx + 3, yy + 3), fill=(30, 26, 26, 200)))


def lamparina(t, x, y, k=1.0, cor=(255, 170, 80)):
    """lamparina de querosene (vidro, chama) + luz laranja"""
    pintar(t, R((x - 22, y - 20, x + 22, y), 6), (150, 130, 80), tex="metal", ao=0.2, contorno=2)
    pintar(t, E((x - 30, y - 90, x + 30, y - 18)), (236, 224, 190), cor2=(200, 180, 140), ao=0.1, contorno=2, var=0.05)
    pintar(t, P([(x, y - 80), (x + 10, y - 50), (x, y - 34), (x - 10, y - 50)]), (255, 214, 120), ao=0.0, contorno=0, var=0.0)
    luz(t, x, y - 60, 380 * k, cor, 0.55, ry=300 * k)
    luz(t, x, y - 60, 90 * k, (255, 220, 150), 0.6)


# ================================================================== QUARTO DOS FUNDOS (noite)
def quarto():
    piso = 900
    t = Tela(W, H, (30, 30, 40))
    # parede de reboco azul-esverdeado desbotado, barra escura embaixo, forro de madeira no alto
    pintar(t, R((0, 0, W, piso)), (122, 150, 150), cor2=(92, 116, 120), tex="reboco", seed=1, escala=1.5, grad=(1.0, 0.85), ao=0.0, contorno=0, var=0.16, gasto=0.5)
    pintar(t, R((0, 700, W, piso)), (96, 120, 116), tex="reboco", seed=4, grad=(1.0, 0.8), ao=0.0, contorno=0, var=0.14, gasto=0.5)
    rachaduras(t, (0, 100, W, 700), 14, 5)
    pintar(t, R((0, 0, W, 60)), (86, 62, 46), tex="madeira", seed=3, ao=0.0, contorno=0, var=0.12)
    linhas(t, lambda d: d.line((0, 700, W, 700), fill=(60, 80, 78, 255), width=6))
    # piso de tábua larga em perspectiva
    pintar(t, R((0, piso, W, H)), (112, 76, 52), tex="madeira", seed=6, escala=1.3, grad=(0.6, 1.05), ao=0.0, contorno=0, var=0.2, gasto=0.4)
    vx, vy = 1344, 380

    def tacos(d):
        for k in range(-30, 31):
            xe = vx + k * 130
            d.line((xe, piso, vx + (xe - vx) * (H + 200 - vy) / (piso - vy), H + 200), fill=(60, 38, 26, 150), width=3)
        for f in (0.08, 0.2, 0.38, 0.62):
            d.line((0, piso + (H - piso) * f, W, piso + (H - piso) * f), fill=(60, 38, 26, 80), width=2)
    linhas(t, tacos)
    pintar(t, R((0, piso - 16, W, piso + 6)), (60, 42, 34), tex="madeira", seed=7, ao=0.1, contorno=2)
    # janela de madeira (4 vidraças), por dentro: moldura grossa, peitoril
    jx0, jy0, jx1, jy1 = QU_JAN
    pintar(t, R((jx0 - 34, jy0 - 34, jx1 + 34, jy1 + 30)), (110, 80, 54), tex="madeira", seed=8, ao=0.35, contorno=3, var=0.2, gasto=0.4)
    # a noite lá fora, em camadas: céu, morro azulado, mata, terreiro
    pintar(t, R((jx0, jy0, jx1, jy1)), (18, 26, 66), cor2=(70, 100, 140), ao=0.0, contorno=0, var=0.04)
    lua(t, 930, 340, 34, k=0.7)
    for k, (cor, cor2, base, alt) in enumerate((((44, 62, 104), (60, 80, 120), 560, 150), ((26, 38, 70), (36, 50, 86), 620, 130))):
        morro(t, base, alt, cor, cor2, 40 + k, jx0, jx1, 1.0, clip=R((jx0, jy0, jx1, jy1)))
    mk = _blob(W, H, 820, 620, 150, 120, 11)
    pintar(t, ImageChops.multiply(mk, R((jx0, jy0, jx1, jy1))), (12, 18, 34), cor2=(22, 32, 54), ao=0.0, contorno=0, var=0.1)
    pintar(t, R((jx0, 640, jx1, jy1)), (16, 22, 34), cor2=(30, 40, 52), ao=0.0, contorno=0, var=0.06)
    neblina(t, 600, 700, (110, 130, 170), 0.3, 12)
    # divisórias da janela e peitoril
    for box in ((jx0 - 20, jy0 - 20, jx1 + 20, jy0 + 6), (jx0 - 20, jy1 - 6, jx1 + 20, jy1 + 22), ((jx0 + jx1) / 2 - 10, jy0, (jx0 + jx1) / 2 + 10, jy1),
                (jx0, (jy0 + jy1) / 2 - 8, jx1, (jy0 + jy1) / 2 + 8)):
        pintar(t, R(box), (126, 92, 62), tex="madeira", seed=9, ao=0.3, contorno=2, var=0.15, gasto=0.3)
    pintar(t, R((jx0 - 60, jy1 + 20, jx1 + 60, jy1 + 50), 4), (118, 86, 58), tex="madeira", seed=10, ao=0.3, contorno=3)
    # cortina de chita desbotada de cada lado
    for lado in (-1, 1):
        xb = jx0 - 40 if lado < 0 else jx1 + 40
        pintar(t, P([(xb, jy0 - 50), (xb - lado * 150, jy0 - 50), (xb - lado * 100, jy1 + 60), (xb + lado * 6, jy1 + 40)]), (176, 100, 88), cor2=(130, 70, 66),
               tex="tecido", seed=12 + lado, ao=0.3, contorno=2, var=0.25)
    pintar(t, R((jx0 - 200, jy0 - 70, jx1 + 200, jy0 - 50), 6), (66, 46, 34), tex="madeira", ao=0.1, contorno=2)
    # cômoda com a lamparina (esquerda) e o oratório pequeno na parede
    pintar(t, R((250, 640, 560, 900)), (96, 64, 44), tex="madeira", seed=14, grad=(1.05, 0.8), ao=0.35, contorno=3, var=0.18, gasto=0.4)
    for k in range(3):
        pintar(t, R((266, 660 + k * 78, 544, 722 + k * 78), 3), (110, 76, 52), tex="madeira", seed=15 + k, ao=0.4, contorno=2, var=0.14)
        pintar(t, E((396, 686 + k * 78, 414, 700 + k * 78)), (186, 160, 100), ao=0.1, contorno=1)
    pintar(t, R((236, 628, 574, 646), 3), (126, 92, 62), tex="madeira", seed=19, ao=0.2, contorno=2)
    pintar(t, R((330, 590, 476, 630)), (196, 180, 150), tex="tecido", seed=20, ao=0.2, contorno=2)       # paninho de crochê
    lamparina(t, 400, 590)
    quadro_santo(t, (1180, 300, 1270, 440))
    # porta do quarto (fechada, de madeira) na parede esquerda
    pintar(t, R((1440, 260, 1700, 900)), (92, 62, 42), tex="madeira_v", seed=21, grad=(1.0, 0.8), ao=0.3, contorno=3, var=0.2, gasto=0.4)
    pintar(t, R((1480, 320, 1660, 560)), (100, 70, 48), tex="madeira_v", seed=22, ao=0.35, contorno=2, var=0.12)
    pintar(t, R((1480, 600, 1660, 860)), (100, 70, 48), tex="madeira_v", seed=23, ao=0.35, contorno=2, var=0.12)
    pintar(t, E((1470, 590, 1490, 610)), (190, 170, 110), ao=0.1, contorno=1)
    # luzes: luar azul pela janela, laranja da lamparina, azul-esverdeado do forro
    luz(t, 840, 500, 360, (120, 150, 255), 0.4, ry=420)
    luz(t, 900, 1070, 560, (110, 140, 240), 0.32, ry=150)
    luz(t, 400, 600, 520, (255, 170, 90), 0.38, ry=380)
    luz(t, 400, 900, 360, (255, 160, 80), 0.22, ry=90)
    fim(t, "quarto_fundo", 0.82, (0.9, 0.95, 1.08), (190, 34, 0.55), 0.38, 4, 1)
    # primeiro plano: pé da cama (ferro) e folhas da cortina desfocados
    t3 = Tela(W, H, (0, 0, 0))
    ms = []
    for x0 in (-20, 2520):
        m = R((x0, 760, x0 + 190, H + 40), 20)
        pintar(t3, m, (40, 30, 30), tex="madeira_v", seed=30, ao=0.3, contorno=3)
        ms.append(m)
    escurecer(t3, 0.5, (0.8, 0.88, 1.1))
    _sprite(t3, ms, "quarto_frente", blur=9)


def quadro_santo(t, box):
    """nicho/oratório com a imagem de um santo e uma vela"""
    x0, y0, x1, y1 = box
    pintar(t, R(box, 4), (82, 56, 38), tex="madeira", seed=60, ao=0.35, contorno=3, var=0.15)
    pintar(t, R((x0 + 10, y0 + 10, x1 - 10, y1 - 10), 3), (46, 60, 96), cor2=(24, 30, 58), ao=0.3, contorno=2, var=0.08)
    cx = (x0 + x1) / 2
    pintar(t, E((cx - 14, y0 + 26, cx + 14, y0 + 58)), (226, 190, 150), ao=0.1, contorno=2)
    pintar(t, P([(cx - 24, y0 + 62), (cx + 24, y0 + 62), (cx + 34, y1 - 14), (cx - 34, y1 - 14)]), (150, 60, 60), cor2=(90, 36, 40), tex="tecido", seed=61, ao=0.2, contorno=2)
    pintar(t, E((cx - 22, y0 + 18, cx + 22, y0 + 34)), (230, 200, 90), ao=0.0, contorno=0)
    pintar(t, R((cx - 8, y1 + 4, cx + 8, y1 + 40)), (240, 232, 210), ao=0.1, contorno=2)
    luz(t, cx, y1 + 4, 60, (255, 200, 120), 0.6)


# ================================================================== TERREIRO (dia nublado / noite de luar)
def terreiro(noite):
    nome = "terreiro_noite" if noite else "terreiro_dia"
    hor = 640                                         # horizonte do chão
    t = Tela(W, H, (30, 30, 40))
    if noite:
        ceu_noite(t, hor + 40, True, 2)
        cs = ((30, 44, 84), (46, 62, 104)), ((22, 32, 64), (34, 46, 80)), ((14, 20, 42), (24, 32, 56))
    else:
        ceu_dia(t, hor + 40, 3)
        cs = ((120, 140, 170), (150, 166, 188)), ((88, 108, 132), (110, 128, 148)), ((62, 82, 84), (80, 100, 96))
    # morros azulados em 3 camadas (mais longe = mais claro e azulado) e mata de eucalipto
    morro(t, 520, 230, cs[0][0], cs[0][1], 1, onda=1.0)
    morro(t, 580, 170, cs[1][0], cs[1][1], 2, onda=1.2)
    for k in range(60):
        x = (k * 47 + 20) % W
        mk = _blob(W, H, x, 600, 60, 70, 100 + k, n=8)
        pintar(t, mk, cs[2][0], cor2=cs[2][1], ao=0.0, contorno=0, var=0.2)
        if noite:
            rim(t, mk, (150, 180, 240), 0.25, -8, -8, 4)
    neblina(t, 560, 680, (170, 190, 220) if noite else (214, 214, 214), 0.35 if noite else 0.45, 31)
    # chão: terra batida (tom de barro) com capim ralo, manchas e poças, em perspectiva
    cor_t = ((92, 80, 84), (40, 40, 56)) if noite else ((166, 126, 92), (118, 86, 62))
    pintar(t, R((0, hor, W, H)), cor_t[0], cor2=cor_t[1], tex="reboco", seed=7, escala=2, grad=(1.1, 0.7), ao=0.0, contorno=0, var=0.3, gasto=0.5)
    rng = np.random.default_rng(5)
    for _ in range(26):
        x, y = rng.uniform(0, W), rng.uniform(hor + 60, H)
        rx = rng.uniform(80, 260) * (0.4 + (y - hor) / (H - hor))
        pintar(t, E((x - rx, y - rx * 0.12, x + rx, y + rx * 0.12)), tuple(int(v * rng.uniform(0.75, 1.15)) for v in cor_t[0]), ao=0.0, contorno=0, var=0.2)
    capim(t, 0, W, hor + 40, 40, (70, 96, 66) if not noite else (28, 44, 56), 5, 0.6, 2, luar=(160, 190, 230) if noite else None)
    # a casa: parede caiada, telhado de telha, janelas, porta da cozinha, varanda
    cx0, cy0, cx1, cy1 = TE_CASA
    pc = (224, 214, 188) if not noite else (150, 156, 190)
    sombra(t, R((cx0, cy1 - 10, cx1 + 80, cy1 + 40)), 30, 6, 20, 0.5)
    parede_caiada(t, TE_CASA, 3, pc, 0.5)
    telhado(t, cx0 - 40, cx1 + 40, cy0 - 130, cy0 + 20, (176, 82, 56) if not noite else (110, 62, 66), 9, 140, 140)
    pintar(t, R((cx0 - 40, cy0 + 14, cx1 + 40, cy0 + 34)), (96, 70, 52), tex="madeira", seed=10, ao=0.2, contorno=2)
    zx0, zy0, zx1, zy1 = TE_COZ
    pintar(t, R((zx0 - 14, zy0 - 14, zx1 + 14, zy1)), (84, 60, 42), tex="madeira_v", seed=11, ao=0.3, contorno=3)
    pintar(t, R((zx0, zy0, zx1, zy1)), (70, 50, 34) if not noite else (24, 22, 28), tex="madeira_v", seed=12, ao=0.3, contorno=2, var=0.2)
    if noite:
        luz(t, (zx0 + zx1) / 2, zy1 - 40, 200, (255, 190, 110), 0.18, ry=300)
    for jx in (320, 540, 1010):
        pintar(t, R((jx - 14, 520 - 14, jx + 134, 700 + 14)), (86, 62, 44), tex="madeira", seed=jx, ao=0.3, contorno=3)
        pintar(t, R((jx, 520, jx + 120, 700)), (60, 70, 96) if noite else (110, 120, 124), cor2=(30, 36, 60) if noite else (70, 80, 84), ao=0.2, contorno=2, var=0.06)
        pintar(t, R((jx + 56, 520, jx + 64, 700)), (86, 62, 44), ao=0.1, contorno=1)
    pintar(t, R((cx0, cy1, cx1, cy1 + 26)), (150, 140, 128), tex="reboco", seed=13, ao=0.2, contorno=2, var=0.2)      # soleira de cimento
    # galinheiro de tela e arame, com poleiro
    gx0, gy0, gx1, gy1 = 1250, 600, 1570, 800
    telhado(t, gx0 - 20, gx1 + 20, gy0 - 60, gy0 + 10, (150, 70, 50) if not noite else (90, 54, 58), 15, 40, 40, False)
    for xx in (gx0, (gx0 + gx1) // 2, gx1):
        pintar(t, R((xx - 6, gy0, xx + 6, gy1)), (86, 64, 48), tex="madeira_v", seed=xx, ao=0.2, contorno=2)
    linhas(t, lambda d: [d.line((gx0, y, gx1, y + 10), fill=(150, 150, 150, 150 if not noite else 90), width=2) for y in range(gy0, gy1, 20)]
           + [d.line((x, gy0, x + 6, gy1), fill=(150, 150, 150, 150 if not noite else 90), width=2) for x in range(gx0, gx1, 20)])
    # cerca de arame farpado e estacas ao longo do canavial; banheirinho de madeira (à noite aparece, de dia fica pequeno ao longe)
    for xx in range(1590, W, 110):
        pintar(t, R((xx, 760, xx + 14, 940)), (74, 56, 42), tex="madeira_v", seed=xx, ao=0.2, contorno=2, var=0.2)
    linhas(t, lambda d: [d.line((1590, y, W, y + 6), fill=(150, 150, 154, 200), width=2) for y in (800, 850, 900)])
    bx0, by0, bx1, by1 = TE_BANH
    tabuas(t, (bx0, by0, bx1, by1), (110, 84, 60) if not noite else (70, 70, 96), 25)
    pintar(t, P([(bx0 - 14, by0), (bx1 + 14, by0), (bx1 + 4, by0 - 36), (bx0 - 4, by0 - 36)]), (96, 80, 70), tex="madeira", seed=26, ao=0.2, contorno=2)
    pintar(t, R((bx0 + 30, by0 + 40, bx1 - 30, by1)), (30, 22, 20), tex="madeira_v", seed=27, ao=0.3, contorno=2)
    # curral ao longe (à direita, antes do canavial): cerca de tábua + telhado
    kx0, kx1 = 2080, 2560
    tabuas(t, (kx0, 690, kx1, 790), (120, 92, 66) if not noite else (76, 76, 100), 40, dir_v=True)
    telhado(t, kx0 + 40, kx1 - 40, 600, 690, (120, 66, 52) if not noite else (72, 52, 62), 41, 30, 30, True, True)
    # sombras de contato e luzes (manhã fria e pálida / noite: luar azul + janelas laranja)
    if noite:
        luz(t, 2150, 400, 900, (130, 160, 255), 0.22, ry=700)
        luz(t, 700, 760, 600, (120, 140, 230), 0.2, ry=260)
        luz(t, 1500, 1010, 900, (110, 140, 230), 0.22, ry=160)
        luz(t, (zx0 + zx1) / 2, zy1, 140, (255, 180, 90), 0.4, ry=120)
    else:
        luz(t, 700, 1000, 900, (255, 236, 210), 0.16, ry=200)
    neblina(t, 760, 840, (160, 180, 210) if noite else (220, 216, 208), 0.3 if noite else 0.35, 33)
    fim(t, nome, 0.9 if noite else 0.98, (0.9, 0.95, 1.1) if noite else (0.97, 0.98, 1.02), (190, 34, 0.5), 0.32, 4, 2 + noite)

    # canavial: moitas altas na linha da cerca (camada própria, ondula no motor) e primeiro plano desfocado
    cana_pintar(nome.replace("terreiro", "cana"), noite)
    t3 = Tela(W, H, (0, 0, 0))
    ms = []
    capim(t3, -40, W + 40, H + 30, 330, (20, 36, 28) if noite else (60, 86, 50), 71, 0.55, 8, luar=(150, 180, 230) if noite else (200, 210, 160))
    m = Image.fromarray((np.asarray(Image.fromarray((t3.a.sum(axis=2) > 5).astype(np.uint8) * 255))).astype(np.uint8))
    escurecer(t3, 0.8 if noite else 0.9, (0.9, 0.95, 1.05))
    _sprite(t3, [m], nome + "_frente", blur=7)


def cana_pintar(nome, noite):
    """camada do canavial (plano dos bonecos): colmos altos com folhas longas; faixa x 1500..2300, base y ~1190"""
    c = Camada()
    t = c.t
    rng = np.random.default_rng(8)
    tons = ((52, 100, 56), (70, 120, 60), (92, 130, 64), (40, 80, 50)) if not noite else ((24, 50, 56), (30, 64, 62), (36, 58, 80), (20, 40, 50))
    luar = (170, 200, 250) if noite else (210, 220, 150)

    def des(d):
        for k in range(520):
            x = rng.uniform(1560, 2304)
            base = rng.uniform(1120, 1200)
            alt = rng.uniform(380, 640) * (0.85 + 0.3 * (x - 1560) / 744)
            cor = tons[int(rng.integers(0, len(tons)))]
            tom = rng.uniform(0.75, 1.2)
            col = tuple(int(min(255, v * tom)) for v in cor) + (255,)
            lean = rng.uniform(-0.1, 0.1) * alt
            d.line((x, base, x + lean * 0.5, base - alt * 0.6, x + lean, base - alt), fill=col, width=int(rng.uniform(5, 9)))
            for j in range(4):                       # folhas longas arqueadas
                yb = base - alt * rng.uniform(0.45, 0.98)
                sg = rng.choice([-1, 1])
                L = rng.uniform(110, 210)
                d.line((x + lean * 0.7, yb, x + lean * 0.7 + sg * L * 0.6, yb - L * 0.35, x + lean * 0.7 + sg * L, yb + L * 0.1), fill=col, width=4)
                if rng.random() < 0.3:
                    d.line((x + lean * 0.7 + sg * L * 0.4, yb - L * 0.22, x + lean * 0.7 + sg * L, yb + L * 0.1), fill=luar + (200,), width=2)
    linhas(t, des)
    m = Image.fromarray((np.asarray(t.a.sum(axis=2) > 5)).astype(np.uint8) * 255)
    c.uni.paste(255, (0, 0), m)
    escurecer(t, 0.9 if noite else 1.0, (0.9, 0.95, 1.08) if noite else (1, 1, 1))
    grade(t)
    c.salvar(nome)


# ================================================================== CURRAL (close)
def curral(noite):
    nome = "curral_noite" if noite else "curral_dia"
    piso = 880
    t = Tela(W, H, (30, 30, 40))
    if noite:
        ceu_noite(t, 600, True, 4, (2100, 150))
    else:
        ceu_dia(t, 600, 5)
    morro(t, 560, 160, (30, 44, 84) if noite else (130, 148, 170), (46, 62, 104) if noite else (160, 172, 190), 6)
    for k in range(34):
        mk = _blob(W, H, (k * 83 + 10) % W, 590, 70, 80, 200 + k, n=8)
        pintar(t, mk, (18, 26, 50) if noite else (70, 90, 84), cor2=(26, 34, 62) if noite else (90, 108, 100), ao=0.0, contorno=0, var=0.2)
        if noite:
            rim(t, mk, (150, 180, 240), 0.25, -8, -8, 4)
    # chão de terra com esterco/feno
    pintar(t, R((0, piso - 30, W, H)), (96, 82, 86) if noite else (150, 110, 80), cor2=(40, 38, 56) if noite else (104, 76, 56), tex="reboco", seed=8, escala=2, grad=(1.05, 0.65), ao=0.0, contorno=0, var=0.32, gasto=0.5)
    rng = np.random.default_rng(3)

    def feno(d):
        for _ in range(520):
            x, y = rng.uniform(0, W), rng.uniform(piso, H)
            L = rng.uniform(16, 44)
            a = rng.uniform(-0.7, 0.7)
            c = (200, 170, 90, 200) if not noite else (120, 110, 90, 200)
            d.line((x, y, x + math.cos(a) * L, y + math.sin(a) * L * 0.3), fill=c, width=2)
    linhas(t, feno)
    # parede de tábuas ao fundo (galpão aberto), vigas, telhado de telha quebrada em cima
    tabuas(t, (0, 520, W, piso), (118, 90, 66) if not noite else (64, 66, 92), 50, cor2=None, dir_v=True)
    pintar(t, R((0, 500, W, 540)), (70, 52, 40), tex="madeira", seed=51, ao=0.3, contorno=3, var=0.2)
    for xx in range(0, W, 520):
        pintar(t, R((xx, 500, xx + 40, piso + 20)), (70, 52, 40), tex="madeira_v", seed=xx, ao=0.3, contorno=3, var=0.2)
    x0, y0, x1, y1 = CU_TELHADO
    telhado(t, 0, W, 210, 505, (150, 72, 52) if not noite else (90, 56, 66), 52, 80, 80, True, True)
    pintar(t, R((0, 500, W, 524)), (60, 44, 34), tex="madeira", seed=53, ao=0.2, contorno=2)
    # mourão com corda onde os cachorros ficam amarrados, bebedouro de pneu, cerca de tábua em primeiro plano ao fundo
    pintar(t, R((1900, 640, 1960, piso + 60)), (84, 62, 46), tex="madeira_v", seed=54, ao=0.3, contorno=3, var=0.2)
    pintar(t, R((1880, 640, 1980, 666), 8), (96, 72, 54), tex="madeira", seed=55, ao=0.3, contorno=2)
    # manchas de luz
    if noite:
        luz(t, 2100, 300, 900, (130, 160, 255), 0.18, ry=500)
        luz(t, 1300, 560, 700, (140, 170, 255), 0.18, ry=200)
        luz(t, 1000, 1040, 700, (110, 140, 230), 0.16, ry=150)
    else:
        luz(t, 1000, 1000, 900, (255, 236, 210), 0.14, ry=200)
    neblina(t, 900, 1000, (150, 170, 210) if noite else (216, 212, 204), 0.3, 35)
    fim(t, nome, 0.84 if noite else 0.98, (0.9, 0.95, 1.1) if noite else (0.97, 0.98, 1.02), (190, 34, 0.5), 0.34, 4, 5 + noite)
    if noite:
        # camada do cocho e do mourão em primeiro plano (plano dos bonecos): atrás dele os dois se escondem
        c = Camada()
        x0, y0, x1, y1 = CU_COCHO
        m = c.m(R((x0, y0, x1, y1), 18, WW))
        sombra(c.t, m, 20, 26, 20, 0.5)
        pintar(c.t, m, (94, 68, 48), cor2=(60, 44, 36), tex="madeira", seed=60, grad=(1.1, 0.7), ao=0.4, contorno=3, var=0.22, gasto=0.5)
        for xx in range(x0 + 40, x1, 120):
            linhas(c.t, lambda d, xx=xx: d.line((xx, y0 + 10, xx, y1 - 10), fill=(36, 26, 22, 200), width=3))
        m2 = c.m(R((x0 + 30, y0 - 34, x1 - 30, y0 + 20), 14, WW))
        pintar(c.t, m2, (28, 24, 22), cor2=(60, 54, 40), tex="madeira", seed=61, ao=0.4, contorno=3)      # a água/ração escura do cocho
        luz(c.t, (x0 + x1) / 2, y0 - 20, 400, (120, 150, 240), 0.2, ry=60)
        for xa in (x0 + 40, x1 - 80):
            m3 = c.m(R((xa, y1, xa + 40, y1 + 130), 0, WW))
            pintar(c.t, m3, (60, 44, 34), tex="madeira_v", seed=62, ao=0.3, contorno=2)
        c.salvar("curral_cocho", lambda tt: (escurecer(tt, 0.7, (0.88, 0.94, 1.1)), grade(tt)))
    t3 = Tela(W, H, (0, 0, 0))
    capim(t3, -40, W + 40, H + 30, 250, (20, 34, 28) if noite else (60, 86, 50), 72, 0.45, 8, luar=(150, 180, 230) if noite else (200, 210, 160))
    m = Image.fromarray((t3.a.sum(axis=2) > 5).astype(np.uint8) * 255)
    escurecer(t3, 0.8 if noite else 0.9, (0.9, 0.95, 1.05))
    _sprite(t3, [m], nome + "_frente", blur=8)


# ================================================================== A JANELA POR FORA (riscos na madeira) + chão embaixo
def parede_janela():
    piso = 940
    t = Tela(W, H, (30, 30, 40))
    parede_caiada(t, (0, 0, W, piso), 70, (214, 204, 180), 0.6)
    jx0, jy0, jx1, jy1 = PJ_JAN
    pintar(t, R((jx0 - 40, jy0 - 40, jx1 + 40, jy1 + 40)), (92, 70, 50), tex="madeira", seed=71, ao=0.4, contorno=3, var=0.2, gasto=0.5)
    pintar(t, R((jx0, jy0, jx1, jy1)), (60, 70, 76), cor2=(26, 32, 40), ao=0.3, contorno=3, var=0.05)
    # folhas de madeira da janela (abertas pra dentro); aqui o vidro embaçado + a moldura com os três riscos (desenhados no motor/visual)
    pintar(t, R(((jx0 + jx1) / 2 - 14, jy0, (jx0 + jx1) / 2 + 14, jy1)), (96, 74, 52), tex="madeira_v", seed=72, ao=0.3, contorno=2, var=0.15)
    pintar(t, R((jx0 - 70, jy1 + 40, jx1 + 70, jy1 + 72), 4), (156, 148, 136), tex="reboco", seed=73, ao=0.3, contorno=3, var=0.15)
    # chão de terra com capim e a calçada de cimento
    pintar(t, R((0, piso, W, H)), (150, 112, 84), cor2=(100, 76, 58), tex="reboco", seed=74, escala=2, grad=(1.05, 0.7), ao=0.0, contorno=0, var=0.3, gasto=0.5)
    pintar(t, R((0, piso, W, piso + 90)), (160, 152, 140), cor2=(120, 112, 104), tex="reboco", seed=75, ao=0.0, contorno=2, var=0.2, gasto=0.5)
    capim(t, 0, W, piso + 100, 50, (80, 104, 64), 76, 0.5, 3)
    luz(t, 1100, 600, 900, (255, 236, 210), 0.14, ry=500)
    luz(t, 1100, 1100, 800, (255, 230, 200), 0.1, ry=200)
    fim(t, "parede_janela", 0.98, (0.97, 0.98, 1.02), (200, 30, 0.4), 0.32, 4, 7)


