# -*- coding: utf-8 -*-
"""Cenários do Short "O Pedido das 3 da Manhã" (VERTICAL, mundo 1296x2304), com o acabamento da regra 46 do guia:
variação de cor em toda superfície, sujeira/desgaste, várias luzes coloridas, grade de cor, bloom, neblina, camadas de profundidade.
Gera em bg/: calcada, rua_noite, terreno, retrovisor.  Uso: python cenas10.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar, poca,
                       rachaduras, sombra, vinheta)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
os.makedirs(OUT, exist_ok=True)
W, H = 1296, 2304
LINE = (22, 16, 14)

# pontos usados pelo ep10.py
CA_MOTO = (720, 2010)        # calçada: pé das rodas da moto (de lado, parada junto do meio-fio)
CA_POSTE = (870, 330)        # poste entre a padaria e a farmácia (braço pra esquerda)
CA_CRUZ = (1150, 560)        # cruz verde da farmácia (acesa)
RUA_VP = (648, 980)          # ponto de fuga da rua
RUA_POSTE = (250, 760)       # lâmpada do poste da rua (pisca no render)
TE_VP = (648, 1240)          # onde a rua de terra some no mato
TE_LUA = (1010, 360)
RET_C = (620, 900)           # centro do espelho do retrovisor
RET_R = (440, 340)           # raios do espelho (x, y)


def font(n, s):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{n}.ttf"), int(s))


def R(box, raio=0):
    return mask_rect(W, H, box, raio)


def P(pts):
    return mask_poly(W, H, pts)


def E(box):
    return mask_ellipse(W, H, box)


def ceu(t, y1, seed=1, cor=((8, 12, 32), (34, 42, 78))):
    pintar(t, R((0, 0, W, y1)), cor[0], cor2=cor[1], ao=0.0, contorno=0, var=0.08)
    rng = np.random.default_rng(seed)
    pts = [(int(rng.integers(0, W)), int(rng.integers(0, y1 - 40)), int(rng.integers(80, 230))) for _ in range(60)]
    linhas(t, lambda d: [d.ellipse((x, y, x + 3, y + 3), fill=(230, 230, 255, a)) for x, y, a in pts])


# ================================================================== CALÇADA: ele esperando o pedido, encostado na moto parada junto do meio-fio
def calcada():
    _calcada(com_poste=True, saida="calcada")


def _calcada(com_poste=True, saida="calcada", acabamento=True):
    t = Tela(W, H, (30, 28, 30))
    ceu(t, 300, seed=3)
    pintar(t, R((0, 120, W, 1360)), (150, 128, 108), tex="reboco", seed=2, grad=(0.95, 0.85), ao=0.0, contorno=3, var=0.22, gasto=0.5)
    pintar(t, R((0, 100, W, 140)), (120, 106, 92), tex="reboco", seed=3, ao=0.1, contorno=3)
    for k, (x0, cor) in enumerate(((80, (40, 46, 62)), (470, (255, 196, 120)), (860, (40, 46, 62)))):
        pintar(t, R((x0, 230, x0 + 300, 520)), (90, 80, 70), tex="madeira", seed=k, ao=0.3, contorno=3)
        pintar(t, R((x0 + 18, 248, x0 + 282, 502)), cor, cor2=tuple(int(c * 0.7) for c in cor), ao=0.2, contorno=2, var=0.1)
        linhas(t, lambda d, x0=x0: [d.line((x0 + 150, 248, x0 + 150, 502), fill=(60, 50, 44, 255), width=8),
                                    d.line((x0 + 18, 375, x0 + 282, 375), fill=(60, 50, 44, 255), width=8)])
    luz(t, 620, 370, 220, (255, 180, 100), 0.35, ry=200)
    pintar(t, R((1000, 560, 1180, 660), 8), (200, 200, 196), tex="metal", ao=0.3, contorno=3, var=0.2, gasto=0.6)
    linhas(t, lambda d: [d.line((1090, 660, 1100, 760, 1060, 1360), fill=(60, 60, 60, 200), width=4)])
    pintar(t, R((60, 620, 820, 760), 10), (180, 60, 40), tex="metal", seed=5, ao=0.3, contorno=3, var=0.2, gasto=0.5)
    linhas(t, lambda d: d.text((440, 692), "PADARIA SÃO JORGE", font=font("Black", 58), fill=(250, 226, 170, 235), anchor="mm"))
    pintar(t, P([(0, 780), (900, 780), (930, 850), (0, 850)]), (70, 66, 62), tex="metal", ao=0.2, contorno=3, gasto=0.4)
    pintar(t, R((60, 860, 840, 1360)), (150, 152, 158), tex="metal", seed=6, ao=0.25, contorno=3, var=0.18, gasto=0.7)
    linhas(t, lambda d: [d.line((60, y, 840, y), fill=(100, 100, 106, 230), width=3) for y in range(880, 1360, 22)])
    linhas(t, lambda d: [d.text((150, 980), "ZÉ", font=font("Black", 140), fill=(40, 40, 160, 170)),
                         d.text((470, 1120), "N1K", font=font("Black", 110), fill=(200, 40, 140, 160)),
                         d.text((640, 920), "VR", font=font("Black", 90), fill=(30, 30, 30, 180))], blur=1)
    for k, (x0, y0, cor, txt) in enumerate(((120, 1150, (240, 220, 80), "ALUGA-SE"), (560, 960, (240, 240, 236), "SHOW\nSÁBADO"))):
        pintar(t, R((x0, y0, x0 + 230, y0 + 160)), cor, tex="papel", seed=40 + k, ao=0.15, contorno=2, var=0.2, gasto=0.4)
        linhas(t, lambda d, x0=x0, y0=y0, txt=txt: d.multiline_text((x0 + 115, y0 + 80), txt, font=font("Black", 38), fill=(30, 30, 30, 230), anchor="mm", align="center"))
    pintar(t, R((900, 860, 1296, 1360)), (40, 50, 56), cor2=(20, 26, 30), tex="metal", ao=0.2, contorno=3, var=0.1)
    cx, cy = CA_CRUZ
    for bx in ((cx - 40, cy - 110, cx + 40, cy + 110), (cx - 110, cy - 40, cx + 110, cy + 40)):
        pintar(t, R(bx, 10), (60, 255, 120), ao=0.0, contorno=2, var=0.05)
    luz(t, cx, cy, 260, (40, 255, 120), 0.55)
    luz(t, cx - 80, 1150, 420, (30, 180, 90), 0.25, ry=260)
    pintar(t, P([(0, 1360), (W, 1360), (W, 1730), (0, 1730)]), (128, 116, 104), tex="tapete", seed=7, escala=1.4, ao=0.0, contorno=0, var=0.25, gasto=0.5)
    linhas(t, lambda d: [d.line((x, 1360, x - 40, 1730), fill=(80, 72, 64, 160), width=3) for x in range(0, W + 80, 90)]
           + [d.line((0, y, W, y), fill=(80, 72, 64, 140), width=3) for y in (1450, 1560, 1660)])
    rachaduras(t, (100, 1380, 1200, 1700), n=9, seed=4)
    for k, x in enumerate((300, 380)):
        pintar(t, E((x - 70, 1560 - k * 40, x + 70, 1720)), (24, 24, 28), tex="tecido", seed=50 + k, ao=0.4, contorno=3, var=0.25)
        linhas(t, lambda d, x=x, k=k: d.arc((x - 50, 1590 - k * 40, x + 40, 1660 - k * 40), 200, 300, fill=(120, 120, 140, 160), width=4))
    px, py = CA_POSTE
    if com_poste:
        _poste_calcada(t)
    if W > 1296:                                  # mundo alargado (2.5D): mais uma loja à direita, pra câmera poder andar
        pintar(t, R((1330, 560, 1640, 680), 8), (236, 196, 60), cor2=(200, 150, 40), tex="metal", seed=61, ao=0.25, contorno=3, var=0.15, gasto=0.4)
        linhas(t, lambda d: d.text((1485, 620), "CHAVEIRO 24H", font=font("Black", 40), fill=(40, 30, 20, 240), anchor="mm"))
        luz(t, 1485, 640, 200, (255, 200, 90), 0.35, ry=120)
        pintar(t, R((1350, 230, 1620, 500)), (90, 80, 70), tex="madeira", seed=62, ao=0.3, contorno=3)
        pintar(t, R((1368, 248, 1602, 482)), (40, 46, 62), cor2=(26, 30, 40), ao=0.2, contorno=2, var=0.1)
        pintar(t, R((1330, 760, 1640, 1360)), (120, 124, 130), tex="metal", seed=63, ao=0.25, contorno=3, var=0.2, gasto=0.8)
        linhas(t, lambda d: [d.line((1330, y, 1640, y), fill=(84, 84, 90, 230), width=3) for y in range(780, 1360, 22)]
               + [d.text((1380, 1000), "AK", font=font("Black", 120), fill=(30, 120, 60, 150))], blur=0)
        pintar(t, R((1300, 120, 1316, 1360)), (70, 64, 60), tex="metal", ao=0.2, contorno=2, gasto=0.6)      # cano descendo
    pintar(t, R((0, 1730, W, 1780)), (170, 166, 150), tex="reboco", seed=8, ao=0.1, contorno=3, var=0.25, gasto=0.6)
    linhas(t, lambda d: [d.rectangle((x, 1734, x + 60, 1776), fill=(220, 190, 60, 130)) for x in range(0, W, 120)])
    pintar(t, R((0, 1780, W, H)), (44, 44, 50), tex="reboco", seed=9, escala=0.35, grad=(0.8, 1.05), ao=0.0, contorno=0, var=0.2, gasto=0.4)
    pintar(t, R((980, 1784, 1180, 1830)), (30, 30, 32), tex="metal", ao=0.3, contorno=3)
    linhas(t, lambda d: [d.line((x, 1788, x, 1826), fill=(70, 70, 74, 255), width=6) for x in range(995, 1180, 22)])
    poca(t, (360, 2060, 860, 2200), (255, 170, 80), k=0.7, seed=1)
    poca(t, (860, 1900, 1260, 2000), (60, 230, 120), k=0.6, seed=2)
    luz(t, px - 235, py + 40, 420, (255, 160, 70), 0.3, ry=900)
    luz(t, px - 300, 1550, 520, (255, 150, 60), 0.35, ry=200)
    grade(t)
    bloom(t, 175, 30, 0.7)
    neblina(t, 1650, 2050, (60, 66, 80), 0.18, seed=5)
    grao(t, 5, 301)
    if acabamento:
        vinheta(t, 0.45)
    t.salvar(os.path.join(OUT, saida + ".png"))
    print("ok", saida)


def _poste_calcada(t):
    px, py = CA_POSTE
    pintar(t, R((px - 22, py, px + 22, 1700)), (96, 96, 100), tex="metal", lado=-0.6, ao=0.1, contorno=3, gasto=0.5)
    pintar(t, P([(px, py), (px - 230, py - 50), (px - 230, py - 26), (px, py + 22)]), (96, 96, 100), ao=0.1, contorno=3)
    pintar(t, E((px - 300, py - 50, px - 170, py - 10)), (255, 210, 140), ao=0.0, contorno=2, var=0.05)
    return [R((px - 22, py, px + 22, 1700)), P([(px, py), (px - 230, py - 50), (px - 230, py - 26), (px, py + 22)]),
            E((px - 300, py - 50, px - 170, py - 10))]


# ------------------------------------------------------------------ CALÇADA EM CAMADAS (2.5D): a câmera anda e cada camada anda no seu ritmo
CA25_EXTRA = 360        # o fundo é mais largo à direita (mundo 1296 + 360) pra câmera ter onde andar
CA25_FRENTE = (1150, 0.6)   # placa de rua bem perto da câmera: x no mundo e profundidade (1 = o motoboy)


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
    return im


def calcada25():
    """fundo (fachadas + calçada + rua, sem o poste e sem vinheta), o poste do meio-fio e a placa de rua da frente"""
    global W
    W0 = W
    W = W0 + CA25_EXTRA
    try:
        _calcada(com_poste=False, saida="calcada25_fundo", acabamento=False)
        t = Tela(W, H, (0, 0, 0))                       # poste do meio-fio (camada própria, entre a fachada e a moto)
        masks = _poste_calcada(t)
        grade(t)
        _sprite(t, masks, "calcada25_poste")
        # placa de rua bem perto da câmera (passa na frente durante o movimento): cano grosso, placa redonda "proibido estacionar"
        t = Tela(W, H, (0, 0, 0))
        fx = CA25_FRENTE[0]
        cano = R((fx - 34, 380, fx + 34, H))
        pintar(t, cano, (120, 126, 132), tex="metal", lado=-0.7, ao=0.15, contorno=4, gasto=0.6, var=0.2)
        placa = E((fx - 150, 120, fx + 150, 420))
        pintar(t, placa, (210, 40, 40), ao=0.15, contorno=4, var=0.15, gasto=0.4)
        miolo = E((fx - 118, 152, fx + 118, 388))
        pintar(t, miolo, (40, 80, 170), ao=0.1, contorno=0, var=0.12)
        linhas(t, lambda d: d.line((fx - 84, 186, fx + 84, 354), fill=(210, 40, 40, 255), width=34))
        adesivo = R((fx - 30, 1180, fx + 30, 1320))
        pintar(t, adesivo, (236, 236, 226), tex="papel", seed=70, ao=0.1, contorno=2, gasto=0.5)
        linhas(t, lambda d: d.multiline_text((fx, 1250), "FRETE" + chr(10) + "9999", font=font("Black", 18), fill=(30, 30, 30, 230), anchor="mm", align="center"))
        luz(t, fx + 60, 900, 120, (255, 170, 90), 0.25, ry=600)   # o lado do cano virado pro poste pega a luz laranja
        escurecer(t, 0.55, (0.85, 0.9, 1.08))
        grade(t)
        _sprite(t, [cano, placa, adesivo], "calcada25_frente", blur=9)
    finally:
        W = W0


# ================================================================== RUA DA CIDADE DE MADRUGADA (vazia, comércio fechado) — a faixa anda no render
def rua_noite():
    t = Tela(W, H, (20, 20, 28))
    vx, vy = RUA_VP
    ceu(t, vy + 40)
    linhas(t, lambda d: [d.line((0, 300 + k * 26, W, 340 + k * 30), fill=(14, 14, 18, 230), width=4) for k in range(3)])
    for lado in (-1, 1):
        sx = lambda x: x if lado < 0 else W - x
        nx, fx = 0, vx - 150
        nt, nb, ft, fb = 160, 1880, vy - 240, vy

        def pt(u, v):
            x = nx + (fx - nx) * u
            top = nt + (ft - nt) * u
            bot = nb + (fb - nb) * u
            return (sx(x), top + (bot - top) * v)
        cores = ((126, 112, 100), (96, 116, 124), (140, 104, 86), (110, 110, 120))
        cortes = (0.0, 0.3, 0.55, 0.75, 1.0)
        for k in range(4):
            u0, u1 = cortes[k], cortes[k + 1]
            pintar(t, P([pt(u0, 0), pt(u1, 0), pt(u1, 1), pt(u0, 1)]), cores[k], tex="reboco", seed=k + (7 if lado > 0 else 0),
                   grad=(1.0, 0.85), ao=0.2, contorno=3, var=0.22, gasto=0.5)
            a0, a1 = u0 + (u1 - u0) * 0.12, u1 - (u1 - u0) * 0.12
            pintar(t, P([pt(a0, 0.58), pt(a1, 0.58), pt(a1, 1), pt(a0, 1)]), (150, 150, 156), tex="metal", seed=k, ao=0.2, contorno=2, gasto=0.6)
            linhas(t, lambda d, a0=a0, a1=a1: [d.line((*pt(a0, 0.58 + 0.42 * j / 12), *pt(a1, 0.58 + 0.42 * j / 12)), fill=(96, 96, 102, 220), width=3)
                                               for j in range(1, 12)])
            for jv in (0.14, 0.34):
                acesa = (k + (1 if lado > 0 else 0) + int(jv * 10)) % 4 == 0
                pintar(t, P([pt(a0, jv), pt(a1, jv), pt(a1, jv + 0.13), pt(a0, jv + 0.13)]), (255, 190, 110) if acesa else (26, 32, 46),
                       ao=0.2, contorno=2, var=0.1)
            pintar(t, P([pt(u0, 0.5), pt(u1, 0.5), pt(u1, 0.54), pt(u0, 0.54)]), (70, 60, 56), ao=0.1, contorno=2, gasto=0.5)
        pintar(t, P([(sx(0), nb), (sx(fx), fb), (sx(fx + 70), fb), (sx(300), H), (sx(0), H)]), (110, 106, 100), tex="tapete",
               seed=4 + lado, escala=0.8, ao=0.0, contorno=2, var=0.22, gasto=0.4)
    linhas(t, lambda d: [d.text((80, 1000), "VENDE-SE", font=font("Black", 46), fill=(200, 40, 40, 210)),
                         d.text((1030, 1000), "XIS", font=font("Black", 60), fill=(240, 200, 60, 210))])
    pintar(t, P([(300, H), (vx - 78, vy), (vx + 78, vy), (W - 300, H)]), (48, 48, 56), tex="reboco", seed=3, escala=0.4, grad=(0.7, 1.05),
           ao=0.0, contorno=0, var=0.2, gasto=0.4)
    poca(t, (420, 1700, 760, 1790), (255, 170, 90), k=0.6)
    poca(t, (700, 2050, 1100, 2180), (255, 170, 90), k=0.5, seed=2)
    px, py = RUA_POSTE
    pintar(t, R((px - 12, py, px + 12, 1960)), (80, 80, 86), tex="metal", lado=-0.6, ao=0.1, contorno=2)
    pintar(t, P([(px, py), (px + 170, py - 30), (px + 170, py - 10), (px, py + 16)]), (80, 80, 86), ao=0.1, contorno=2)
    pintar(t, E((px + 120, py - 26, px + 220, py + 4)), (230, 220, 180), ao=0.1, contorno=2)
    pintar(t, R((1060, 1700, 1130, 2000), 10), (40, 80, 50), tex="metal", ao=0.3, contorno=3, gasto=0.6)
    escurecer(t, 0.5, (0.85, 0.9, 1.1))
    luz(t, px + 170, py + 40, 320, (255, 170, 90), 0.25, ry=700)
    grade(t)
    bloom(t, 150, 26, 0.6)
    grao(t, 4, 201)
    vinheta(t, 0.5)
    t.salvar(os.path.join(OUT, "rua_noite.png"))
    print("ok rua_noite")


# ================================================================== FIM DA RUA DE TERRA: terreno baldio sob a lua, árvores em camadas
def _capim(t, x, base, alt, seed, cor, n=9, abre=35, larg=7, luar=None):
    rng = np.random.default_rng(abs(int(seed)) + 1)
    folhas = []
    for _ in range(n):
        a = math.radians(-90 + rng.uniform(-abre, abre))
        L = alt * rng.uniform(0.55, 1.0)
        folhas.append(((x, base), (x + math.cos(a) * L, base + math.sin(a) * L)))
    linhas(t, lambda d: [d.polygon([(x0 - larg, y0), (x1, y1), (x0 + larg, y0)], fill=cor + (255,)) for (x0, y0), (x1, y1) in folhas])
    if luar:
        linhas(t, lambda d: [d.line(((x0 + x1) / 2 + 2, (y0 + y1) / 2, x1, y1), fill=luar + (150,), width=2) for (x0, y0), (x1, y1) in folhas])


def _copa(t, cx, cy, rx, ry, seed, cor, luar, n=16):
    """copa de árvore em blocos de folhas; a borda virada pra lua (em cima à direita) clara e azulada"""
    rng = np.random.default_rng(abs(int(seed)) + 1)
    blocos = []
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.2, 0.85)
        bx, by = cx + math.cos(a) * rx * rr, cy + math.sin(a) * ry * rr
        br = rng.uniform(0.3, 0.5) * min(rx, ry)
        blocos.append((bx, by, br))
    for bx, by, br in sorted(blocos, key=lambda b: b[1]):
        pintar(t, E((bx - br, by - br * 0.85, bx + br, by + br * 0.85)), cor, tex="tecido", seed=int(bx), ao=0.35, contorno=0, var=0.25)
        linhas(t, lambda d, bx=bx, by=by, br=br: d.arc((bx - br, by - br * 0.85, bx + br, by + br * 0.85), 250, 345, fill=luar + (170,), width=5), blur=1.5)


def terreno():
    t = Tela(W, H, (12, 14, 22))
    vx, vy = TE_VP
    ceu(t, 1250, seed=7, cor=((6, 10, 28), (40, 52, 86)))
    lx, ly = TE_LUA
    luz(t, lx, ly, 260, (120, 140, 190), 0.6)
    pintar(t, E((lx - 70, ly - 70, lx + 70, ly + 70)), (236, 236, 220), ao=0.0, contorno=0, var=0.06)
    linhas(t, lambda d: [d.ellipse((lx - 30, ly - 20, lx - 6, ly + 4), fill=(200, 200, 186, 200)), d.ellipse((lx + 14, ly + 10, lx + 34, ly + 30), fill=(206, 206, 190, 200))])
    for k in range(3):
        linhas(t, lambda d, k=k: d.ellipse((200 + k * 360, 520 + k * 60, 700 + k * 360, 580 + k * 60), fill=(90, 100, 140, 70)), blur=12)
    # 1) silhueta das árvores lá no fundo (mais clara e azulada pela neblina)
    xs = np.linspace(-50, W + 50, 40)
    rng = np.random.default_rng(3)
    topo = [1080 - abs(math.sin(x * 0.011)) * 90 - rng.uniform(0, 70) for x in xs]
    pintar(t, P([(xs[0], 1300)] + list(zip(xs, topo)) + [(xs[-1], 1300)]), (46, 58, 84), ao=0.0, contorno=0, var=0.12)
    neblina(t, 1150, 1320, (70, 84, 116), 0.5, seed=2)
    # 2) árvores do meio: mangueira grande à esquerda, eucaliptos à direita, a árvore seca no meio
    pintar(t, P([(200, 1340), (230, 960), (270, 960), (300, 1340)]), (40, 30, 26), tex="madeira_v", ao=0.2, contorno=0, var=0.2)
    _copa(t, 240, 860, 340, 230, 11, (26, 44, 32), (110, 140, 170), n=22)
    for k, (x, top) in enumerate(((930, 640), (1040, 560), (1160, 700))):
        pintar(t, P([(x - 12, 1330), (x - 6, top), (x + 6, top), (x + 12, 1330)]), (150, 150, 140), tex="madeira_v", seed=k, ao=0.2, contorno=0, var=0.3)
        linhas(t, lambda d, x=x, top=top: d.line((x + 5, top, x + 10, 1330), fill=(200, 210, 230, 140), width=3))
        _copa(t, x, top + 40, 90, 120, 20 + k, (30, 48, 38), (120, 150, 180), n=8)
    linhas(t, lambda d: [d.line((700, 1330, 720, 900), fill=(26, 22, 20, 255), width=20), d.line((715, 1000, 820, 900), fill=(26, 22, 20, 255), width=9),
                         d.line((712, 1080, 620, 980), fill=(26, 22, 20, 255), width=9), d.line((800, 915, 850, 890), fill=(26, 22, 20, 255), width=6)])
    neblina(t, 1220, 1420, (80, 92, 124), 0.38, seed=6)
    # 3) chão: rua de terra com sulcos, pedras e uma poça com a lua; a placa "R. SETE" caída
    pintar(t, P([(-300, H), (vx - 120, vy + 60), (vx + 120, vy + 60), (W + 300, H)]), (92, 80, 66), tex="reboco", seed=5, escala=0.35,
           grad=(0.55, 1.0), ao=0.0, contorno=0, var=0.3, gasto=0.5)
    linhas(t, lambda d: [d.line((vx - 50 + k * 26, vy + 80, vx - 420 + k * 170, H), fill=(70, 54, 40, 150), width=8) for k in range(6)])
    rng = np.random.default_rng(9)
    pedras = [(rng.uniform(300, 1000), rng.uniform(1500, 2250), rng.uniform(8, 22)) for _ in range(40)]
    linhas(t, lambda d: [d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(84, 76, 68, 200)) for x, y, r in pedras])
    poca(t, (520, 1720, 820, 1800), (150, 170, 210), k=0.7, seed=3)
    linhas(t, lambda d: d.ellipse((650, 1745, 690, 1770), fill=(230, 230, 220, 200)))
    pintar(t, P([(160, 1610), (172, 1460), (182, 1460), (178, 1612)]), (90, 90, 96), tex="metal", ao=0.1, contorno=2, gasto=0.7)
    pintar(t, P([(110, 1430), (300, 1490), (290, 1540), (100, 1480)]), (40, 90, 140), tex="metal", ao=0.2, contorno=3, gasto=0.7, var=0.25)
    linhas(t, lambda d: d.text((200, 1488), "R. SETE", font=font("Black", 30), fill=(230, 230, 220, 220), anchor="mm"))
    # 4) vegetação em vários tons: capim alto seco, capim verde, arbustos; a borda pegando o luar
    for k in range(70):
        u = k / 70
        for lado in (-1, 1):
            x = vx + lado * (150 + u * 900) + rng.uniform(-40, 40)
            base = vy + 80 + u * (H - vy - 80)
            tipo = k % 3
            cor = ((70, 74, 52), (34, 52, 36), (52, 66, 44))[tipo]
            _capim(t, x, base, 150 + u * 520, k * 3 + lado + 10, cor, n=10 if tipo else 7, abre=30, larg=6 + int(u * 6),
                   luar=(130, 150, 180) if k % 2 else None)
    for x, y, r in ((80, 1480, 120), (1220, 1520, 150), (1100, 1380, 90)):
        _copa(t, x, y, r * 1.3, r, int(x), (22, 34, 26), (90, 120, 150), n=9)
    # 5) primeiro plano: capim bem escuro nas bordas de baixo
    for k in range(16):
        for xb in (k * 30 - 40, W - k * 30 + 40):
            _capim(t, xb, H + 20, 380 + (k * 47) % 200, k + 500 + abs(xb), (10, 14, 12), n=6, abre=25, larg=10)
    luz(t, 700, 1650, 520, (60, 80, 130), 0.25, ry=260)
    grade(t, sombra=(0.78, 0.88, 1.22), luzes=(1.0, 1.0, 1.05))
    bloom(t, 150, 30, 0.6)
    grao(t, 5, 211)
    vinheta(t, 0.5)
    t.salvar(os.path.join(OUT, "terreno.png"))
    print("ok terreno")


# ================================================================== O RETROVISOR (do ponto de vista dele): espelho NÍTIDO, o resto desfocado
def retrovisor():
    t = Tela(W, H, (8, 10, 16))
    base = Image.open(os.path.join(OUT, "terreno.png")).convert("RGB").resize((W, H))
    base = base.filter(ImageFilter.GaussianBlur(22))
    t.a = np.asarray(base, np.float32) * 0.55
    rng = np.random.default_rng(4)
    for _ in range(12):
        x, y, r = rng.uniform(0, W), rng.uniform(200, 1400), rng.uniform(20, 60)
        luz(t, x, y, r, (120, 140, 190), 0.25)
    cx, cy = RET_C
    rx, ry = RET_R
    lay = Tela(W, H, (0, 0, 0))
    msk = Image.new("L", (W, H), 0)
    for pts, cor in (([(-60, 2000), (W + 60, 1860), (W + 60, 1960), (-60, 2110)], (40, 40, 44)),
                     ([(cx + 230, cy + ry - 40), (cx + 280, cy + ry - 50), (cx + 470, 1930), (cx + 410, 1945)], (52, 52, 56))):
        pintar(lay, P(pts), cor, tex="metal", ao=0.2, contorno=3, var=0.15)
        ImageDraw.Draw(msk).polygon(pts, fill=255)
    pintar(lay, R((830, 1880, 1200, 2040), 50), (26, 26, 28), tex="tecido", ao=0.3, contorno=3, var=0.15)
    ImageDraw.Draw(msk).rounded_rectangle((830, 1880, 1200, 2040), 50, fill=255)
    pintar(lay, E((200, 1990, 560, 2240)), (30, 30, 34), tex="metal", ao=0.3, contorno=3)
    pintar(lay, E((260, 2030, 500, 2200)), (20, 60, 40), cor2=(10, 30, 20), ao=0.2, contorno=2)
    luz(lay, 380, 2110, 100, (40, 200, 120), 0.6)
    ImageDraw.Draw(msk).ellipse((200, 1990, 560, 2240), fill=255)
    la = Image.fromarray(np.clip(lay.a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
    mm = np.asarray(msk.filter(ImageFilter.GaussianBlur(4)), np.float32)[..., None] / 255
    t.a = t.a * (1 - mm) + np.asarray(la, np.float32) * mm
    pintar(t, E((cx - rx - 34, cy - ry - 34, cx + rx + 34, cy + ry + 34)), (60, 60, 66), tex="metal", ao=0.3, contorno=4, var=0.1)
    linhas(t, lambda d: d.arc((cx - rx - 30, cy - ry - 30, cx + rx + 30, cy + ry + 30), 200, 300, fill=(200, 204, 214, 200), width=8))
    ter = Image.open(os.path.join(OUT, "terreno.png")).convert("RGB")
    ter = ter.transpose(Image.FLIP_LEFT_RIGHT).crop((140, 700, 1156, 1960)).resize((2 * rx + 40, int((2 * rx + 40) * 1260 / 1016)))
    vid = Image.new("RGB", (W, H), (0, 0, 0))
    vid.paste(ter, (cx - rx - 20, cy - ry - 120))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    mm = np.asarray(m, np.float32)[..., None] / 255
    t.a = t.a * (1 - mm) + np.asarray(vid, np.float32) * 1.05 * mm
    linhas(t, lambda d: [d.arc((cx - rx + 40, cy - ry + 30, cx + rx - 40, cy + ry - 30), 200, 245, fill=(210, 220, 250, 70), width=14)])
    grade(t, sombra=(0.8, 0.9, 1.2), luzes=(1.0, 1.0, 1.05))
    grao(t, 5, 221)
    vinheta(t, 0.55)
    t.salvar(os.path.join(OUT, "retrovisor.png"))
    print("ok retrovisor")


TODOS = (calcada, rua_noite, terreno, retrovisor, calcada25)

if __name__ == "__main__":
    so = sys.argv[1:]
    for fn in TODOS:
        if not so or fn.__name__ in so:
            fn()
    sheet = Image.new("RGB", (432 * 4, 768))
    for k, n in enumerate(("calcada", "rua_noite", "terreno", "retrovisor")):
        p = os.path.join(OUT, n + ".png")
        if os.path.exists(p):
            sheet.paste(Image.open(p).convert("RGB").resize((432, 768)), (432 * k, 0))
    sheet.save(os.path.join(HERE, "build", "_bgs10.jpg"), quality=88)
