# -*- coding: utf-8 -*-
"""Cenários do Short "Sua mãe subiu" (2026-12-06), desenhados 100% em código e em CAMADAS para o motor 2.5D
(nada de Figma ou imagem de IA). Formato vertical: plano dos bonecos 1296x2304, fundo 1536 de largura.
Acabamento da regra 46: textura e variação de cor em tudo, várias luzes coloridas (luar azul, LED vermelho, display verde,
frio da fresta, abajur quente), grade de cor, bloom, natureza em camadas com luar (a janela da cozinha).

Cenários (C25, no fim do arquivo):
  cozinha   a cozinha do apartamento à noite, de frente pra parede do interfone (cenas 0 a 3): micro-ondas (display animado no
            visual.py), janela com luar, geladeira, vão do corredor com a porta do quarto da mãe lá no fundo
  corredor  o corredor visto da cozinha (cenas 4 a 6): porta do quarto da mãe no fim, aparador com abajur e quadro de família
  Extras (PNG soltos usados pelo visual.py): portaria_pip (a portaria do prédio pra janelinha da ligação) e a camada portaria_balcao
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar,
                       sombra, vinheta)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
RAIZ = next(p for p in (HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE)))
            if os.path.exists(os.path.join(p, "brand", "fonts", "Poppins-Bold.ttf")) and os.path.exists(os.path.join(p, "automacao", "canal.py")))
FONTS = os.path.join(RAIZ, "brand", "fonts")
os.makedirs(OUT, exist_ok=True)
CURTO = config_ep.FORMATO == "short"
if not CURTO:
    raise SystemExit("este episódio é um Short (config_ep.FORMATO = 'short')")
WW, H = 1296, 2304                  # plano dos bonecos
W = 1536                            # fundo mais largura (a câmera anda)
LINE = (22, 16, 14)

# ------------------------------------------------------------------ pontos usados pelo visual.py
# cozinha
CZ_PISO = 1500                      # rodapé da parede do fundo
CZ_MICRO = (50, 760, 360, 930)      # micro-ondas na prateleira (a base do cenário; o display é animado no visual.py)
CZ_DISPLAY = (292, 790, 346, 828)   # display do micro (verde): "22:47"
CZ_JANELA = (420, 300, 690, 740)
CZ_INTER = (700, 1010, 820, 1240)   # base do interfone na parede
CZ_LED = (760, 1066)                # luzinha do interfone (vermelha -> verde)
CZ_FONE = (760, 1110)               # o gancho do fone (onde ele fica pendurado)
CZ_VAO = (900, 660, 1110, 1500)     # vão do corredor
CZ_PORTA = (975, 1060, 1035, 1400)  # porta do quarto da mãe, lá no fundo
CZ_CHAO = 2050                      # pés da Bia na cozinha
# corredor (visto da cozinha)
CO_VP = (720, 1080)
CO_FIM = (520, 760, 920, 1400)      # parede do fundo
CO_PORTA = (655, 900, 785, 1400)    # porta do quarto da mãe
CO_CHAO = 2080
# portaria (janelinha da ligação)
PO_CHAO = 1755                      # pés do Seu Edvaldo (a cintura fica na altura do balcão)


def font(n, s):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{n}.ttf"), int(s))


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
    """objeto do plano dos bonecos (mundo 1296x2304): pinta numa Tela e guarda a máscara -> PNG do tamanho do mundo"""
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


def _silhueta(x0, x1, base, alt, seed, dente=26):
    """recorte de copas de árvore entre x0 e x1, de 'base' pra cima (até alt px)"""
    rng = np.random.default_rng(seed)
    pts = [(x0, base)]
    x = x0
    while x < x1:
        y = base - alt * (0.55 + 0.45 * rng.random())
        pts += [(x, y), (min(x1, x + dente * 0.5), y - rng.uniform(4, 18))]
        x += dente * rng.uniform(0.7, 1.4)
    return pts + [(x1, base)]


def quadro(t, pts, moldura=(120, 86, 52), conteudo="foto", seed=0):
    """quadro na parede (pts = 4 cantos, já em perspectiva). 'foto': a mãe (camisola lilás) e a filha (moletom); 'paisagem'"""
    sombra(t, P(pts), 8, 10, 10, 0.35)
    pintar(t, P(pts), moldura, tex="madeira", seed=seed, ao=0.3, contorno=3)
    cx = sum(p[0] for p in pts) / 4
    cy = sum(p[1] for p in pts) / 4
    ib = [(cx + (x - cx) * 0.8, cy + (y - cy) * 0.8) for x, y in pts]
    xs = [p[0] for p in ib]
    ys = [p[1] for p in ib]
    w_, h_ = max(xs) - min(xs), max(ys) - min(ys)
    if conteudo == "foto":
        pintar(t, P(ib), (170, 196, 214), cor2=(120, 150, 110), ao=0.2, contorno=2)
        for dx, cor, cab, rr, rou in ((-0.18, (214, 170, 136), (54, 34, 26), 0.075, (150, 142, 172)),
                                      (0.18, (222, 180, 146), (40, 28, 24), 0.065, (196, 186, 214))):
            hx, base = cx + dx * w_, cy + h_ * 0.32
            r_ = h_ * rr
            pintar(t, R((hx - r_ * 1.3, base - r_ * 2.0, hx + r_ * 1.3, base + r_ * 2.0), 6), rou, ao=0.2, contorno=2)       # blusa / camisola
            pintar(t, E((hx - r_, base - r_ * 4.0, hx + r_, base - r_ * 2.0)), cor, ao=0.15, contorno=2)
            pintar(t, E((hx - r_ * 1.05, base - r_ * 4.15, hx + r_ * 1.05, base - r_ * 3.2)), cab, ao=0.1, contorno=0)
    else:
        pintar(t, P(ib), (120, 170, 210), cor2=(220, 190, 120), ao=0.2, contorno=2)
        pintar(t, P([(min(xs), max(ys)), ((min(xs) + max(xs)) / 2, min(ys) + h_ * 0.4), (max(xs), max(ys))]), (70, 120, 80), ao=0.2, contorno=2)


def planta(t, cx, base, alt, vaso=(176, 96, 64), seed=0, w=None):
    rng = np.random.default_rng(seed)
    vw = alt * 0.3
    masks = []
    for k in range(11):
        ang = -math.pi / 2 + (k - 5) * 0.27 + rng.uniform(-0.1, 0.1)
        L = alt * (0.6 + 0.45 * rng.random())
        bx, by = cx, base - alt * 0.32
        tx, ty = bx + math.cos(ang) * L, by + math.sin(ang) * L
        nx, ny = -math.sin(ang) * alt * 0.06, math.cos(ang) * alt * 0.06
        m = P([(bx, by), ((bx + tx) / 2 + nx, (by + ty) / 2 + ny), (tx, ty), ((bx + tx) / 2 - nx, (by + ty) / 2 - ny)], w)
        pintar(t, m, (56 + k * 6, 126 + k * 5, 66), ao=0.25, contorno=2, var=0.2)
        masks.append(m)
    m = P([(cx - vw, base - alt * 0.34), (cx + vw, base - alt * 0.34), (cx + vw * 0.75, base), (cx - vw * 0.75, base)], w)
    pintar(t, m, vaso, tex="reboco", seed=seed, ao=0.3, contorno=3, gasto=0.3)
    masks.append(m)
    return masks


# ================================================================== COZINHA À NOITE (de frente pra parede do interfone)
def cozinha25():
    piso = CZ_PISO
    t = Tela(W, H, (40, 36, 44))
    # parede: reboco bege-sujo em cima, azulejo branco-azulado embaixo (de 900 pra baixo)
    pintar(t, R((0, 0, W, piso)), (214, 204, 180), tex="reboco", seed=1, grad=(0.98, 0.84), ao=0.0, contorno=0, var=0.16, gasto=0.2)
    pintar(t, R((0, 900, W, piso)), (226, 232, 230), cor2=(206, 216, 218), grad=(1.0, 0.9), ao=0.0, contorno=0, var=0.1, gasto=0.15)
    linhas(t, lambda d: [d.line((x, 900, x, piso), fill=(168, 178, 178, 200), width=2) for x in range(0, W, 66)]
           + [d.line((0, y, W, y), fill=(168, 178, 178, 200), width=2) for y in range(900, piso, 66)]
           + [d.line((0, 900, W, 900), fill=(120, 120, 124, 255), width=5)])
    # piso de cerâmica em perspectiva
    pintar(t, R((0, piso, W, H)), (176, 164, 144), cor2=(150, 140, 126), tex="reboco", seed=6, escala=0.4, grad=(0.82, 1.0), ao=0.0, contorno=0,
           var=0.18, gasto=0.3)
    linhas(t, lambda d: [d.line((x, piso, x + (x - 700) * 1.1, H), fill=(120, 110, 96, 170), width=3) for x in range(-500, W + 500, 140)]
           + [d.line((0, y, W, y), fill=(120, 110, 96, 150), width=3) for y in (piso + 90, piso + 220, piso + 400, piso + 640, piso + 900)])
    pintar(t, R((0, piso - 12, W, piso + 8)), (200, 194, 180), ao=0.1, contorno=2)                                     # rodapé
    # ---- janela com luar: céu, lua, três camadas de árvores com neblina, prédio vizinho com uma janela acesa
    jx0, jy0, jx1, jy1 = CZ_JANELA
    pintar(t, R((jx0, jy0, jx1, jy1)), (20, 28, 66), cor2=(60, 70, 120), ao=0.0, contorno=0, var=0.04)
    pintar(t, E((jx0 + 150, jy0 + 40, jx0 + 214, jy0 + 104)), (250, 244, 224), ao=0.05, contorno=0)
    luz(t, jx0 + 182, jy0 + 72, 90, (200, 210, 255), 0.4)
    for k, (cor, base, alt, dente) in enumerate((((74, 68, 112), jy0 + 330, 110, 40), ((44, 42, 78), jy0 + 380, 120, 30), ((20, 22, 40), jy1, 160, 22))):
        pintar(t, P(_silhueta(jx0, jx1, base, alt, 20 + k, dente)), cor, ao=0.0, contorno=0, var=0.06)
        if k == 0:
            pintar(t, R((jx0 + 40, jy0 + 260, jx0 + 120, jy0 + 340)), (60, 54, 80), tex="reboco", ao=0.1, contorno=1)           # prédio vizinho
            pintar(t, R((jx0 + 64, jy0 + 282, jx0 + 90, jy0 + 304)), (255, 206, 120), ao=0.0, contorno=0)
        if k < 2:
            neblina(t, base - 50, base + 30, cor=(130, 120, 170), k=0.2, seed=30 + k)
    for box in ((jx0 - 14, jy0 - 14, jx1 + 14, jy0 + 8), (jx0 - 14, jy1 - 8, jx1 + 14, jy1 + 14), ((jx0 + jx1) / 2 - 8, jy0, (jx0 + jx1) / 2 + 8, jy1)):
        pintar(t, R(box), (226, 224, 214), ao=0.1, contorno=2)
    for lado in (-1, 1):
        xb = jx0 - 20 if lado < 0 else jx1 + 20
        pintar(t, P([(xb, jy0 - 24), (xb - lado * 90, jy0 - 24), (xb - lado * 54, jy0 + 300), (xb, jy0 + 330)]), (186, 150, 70),
               tex="tecido", seed=3 + lado, ao=0.25, contorno=2, var=0.15)                                                   # cortininha mostarda
    pintar(t, R((jx0 - 40, jy0 - 44, jx1 + 40, jy0 - 22), 6), (120, 88, 56), tex="madeira", ao=0.1, contorno=2)
    # ---- prateleira com o micro-ondas (display animado no visual.py) e potes
    mx0, my0, mx1, my1 = CZ_MICRO
    pintar(t, R((mx0 - 30, my1, mx1 + 40, my1 + 22), 4), (130, 96, 60), tex="madeira", seed=9, ao=0.3, contorno=3)
    for xp in (mx0 + 10, mx1 - 20):
        pintar(t, P([(xp, my1 + 22), (xp + 22, my1 + 22), (xp, my1 + 90)]), (110, 80, 50), tex="madeira", ao=0.2, contorno=2)
    sombra(t, R(CZ_MICRO, 10), 10, 12, 14, 0.4)
    pintar(t, R(CZ_MICRO, 12), (66, 68, 74), tex="metal", grad=(1.05, 0.85), lado=-0.5, ao=0.3, contorno=3, var=0.08)
    pintar(t, R((mx0 + 18, my0 + 22, mx0 + 214, my1 - 24), 8), (16, 18, 22), cor2=(30, 34, 44), ao=0.2, contorno=3)             # vidro escuro
    linhas(t, lambda d: d.polygon([(mx0 + 36, my0 + 30), (mx0 + 90, my0 + 30), (mx0 + 40, my1 - 32), (mx0 + 26, my1 - 32)], fill=(120, 130, 170, 60)))
    dx0, dy0, dx1, dy1 = CZ_DISPLAY
    pintar(t, R((dx0 - 8, dy0 - 8, dx1 + 8, dy1 + 8), 5), (10, 12, 12), ao=0.1, contorno=2)
    for k in range(4):                                                                                                 # botões do painel
        pintar(t, E((dx0 - 2 + (k % 2) * 30, dy1 + 26 + (k // 2) * 34, dx0 + 22 + (k % 2) * 30, dy1 + 50 + (k // 2) * 34)), (150, 152, 158), tex="metal", ao=0.2, contorno=2)
    pintar(t, R((mx0 + 218, my0 + 30, mx0 + 230, my1 - 30), 4), (150, 152, 158), tex="metal", ao=0.1, contorno=2)               # puxador
    pintar(t, R((mx0 + 60, my0 - 52, mx0 + 150, my0 - 4), 6), (186, 90, 60), tex="metal", ao=0.3, contorno=3, gasto=0.3)         # panela em cima
    pintar(t, R((mx0 + 40, my0 - 60, mx0 + 170, my0 - 46), 6), (150, 70, 46), tex="metal", ao=0.1, contorno=2)
    # ---- parede do meio: lista de recados do prédio, relógio parado
    pintar(t, R((540, 800, 640, 940)), (244, 240, 226), tex="papel", seed=4, ao=0.2, contorno=2)
    linhas(t, lambda d: [d.line((552, 826 + k * 22, 628 - (k % 3) * 18, 826 + k * 22), fill=(120, 120, 130, 255), width=3) for k in range(5)]
           + [d.line((552, 812, 600, 812), fill=(200, 50, 50, 255), width=5)])
    pintar(t, E((850, 360, 960, 470)), (232, 228, 214), ao=0.25, contorno=3)
    linhas(t, lambda d: [d.line((905, 415, 905, 378), fill=LINE + (255,), width=5), d.line((905, 415, 934, 424), fill=LINE + (255,), width=5)])
    # ---- bancada baixa à esquerda: tampo de granito, gabinete, pia com torneira, escorredor, fruteira, chaleira
    pintar(t, R((0, 1236, 650, 1262)), (78, 76, 86), cor2=(60, 58, 66), tex="reboco", seed=11, ao=0.1, contorno=3, var=0.2)
    pintar(t, R((0, 1262, 640, piso)), (150, 110, 74), tex="madeira_v", seed=12, grad=(1.0, 0.78), ao=0.3, contorno=3, var=0.14, gasto=0.25)
    for k in range(3):
        pintar(t, R((16 + k * 206, 1284, 200 + k * 206, piso - 26), 6), (140, 100, 66), tex="madeira_v", seed=13 + k, ao=0.4, contorno=2)
        pintar(t, R((92 + k * 206, 1304, 124 + k * 206, 1316), 4), (170, 172, 178), tex="metal", ao=0.1, contorno=1)
    pintar(t, R((70, 1226, 290, 1240), 8), (160, 166, 176), tex="metal", ao=0.3, contorno=2)                                      # cuba
    linhas(t, lambda d: [d.line((180, 1228, 180, 1130), fill=(190, 194, 202, 255), width=12), d.line((180, 1132, 232, 1132), fill=(190, 194, 202, 255), width=12)])
    pintar(t, R((330, 1160, 470, 1236), 6), (180, 186, 194), tex="metal", ao=0.2, contorno=2)                                     # escorredor de pratos
    for k in range(4):
        pintar(t, E((340 + k * 28, 1100, 392 + k * 28, 1232)), (232, 232, 236), ao=0.25, contorno=2)
    pintar(t, E((500, 1190, 600, 1240)), (170, 60, 56), tex="metal", ao=0.2, contorno=3)                                         # fruteira
    for x, y, cor in ((510, 1176, (220, 190, 60)), (545, 1170, (190, 70, 50)), (572, 1180, (120, 160, 60))):
        pintar(t, E((x, y, x + 34, y + 34)), cor, ao=0.3, contorno=2)
    # ---- o interfone: base branca com alto-falante, botão e luzinha; o gancho do fone vazio (o fone é desenhado no visual.py)
    ix0, iy0, ix1, iy1 = CZ_INTER
    sombra(t, R(CZ_INTER, 14), 8, 10, 10, 0.45)
    pintar(t, R(CZ_INTER, 16), (230, 228, 220), tex="reboco", seed=14, lado=-0.5, grad=(1.05, 0.88), ao=0.3, contorno=3, var=0.08, gasto=0.2)
    pintar(t, R((ix0 + 14, iy0 + 120, ix1 - 14, iy0 + 220), 8), (200, 198, 190), ao=0.3, contorno=2)                              # grade do alto-falante
    linhas(t, lambda d: [d.line((ix0 + 22, iy0 + 132 + k * 14, ix1 - 22, iy0 + 132 + k * 14), fill=(110, 108, 104, 255), width=3) for k in range(6)])
    pintar(t, R((ix0 + 30, iy0 + 20, ix1 - 30, iy0 + 110), 8), (186, 184, 176), ao=0.3, contorno=2)                                # berço do fone
    pintar(t, R((ix0 + 44, iy0 + 56, ix1 - 44, iy0 + 70), 5), (120, 118, 114), tex="metal", ao=0.2, contorno=2)                       # gancho do fone
    pintar(t, E((CZ_LED[0] - 11, CZ_LED[1] - 11, CZ_LED[0] + 11, CZ_LED[1] + 11)), (70, 20, 22), ao=0.1, contorno=2)               # luzinha apagada (acende no visual.py)
    pintar(t, E((ix0 + 46, iy1 - 42, ix0 + 74, iy1 - 14)), (214, 212, 204), ao=0.3, contorno=2)                                   # botão
    pintar(t, R((ix0 - 40, iy0 + 30, ix0 - 14, iy0 + 44), 4), (236, 232, 222), ao=0.1, contorno=2)                                # interruptor ao lado
    pintar(t, R((ix0 - 40, iy0 + 44, ix0 - 14, iy0 + 70), 4), (236, 232, 222), ao=0.1, contorno=2)
    # ---- geladeira com ímãs e um desenho de criança (direita)
    gx0, gy0, gx1 = 1160, 500, 1470
    sombra(t, R((gx0, gy0, gx1, piso)), 14, 10, 18, 0.5)
    pintar(t, R((gx0, gy0, gx1, piso), 24), (222, 226, 228), tex="metal", grad=(1.05, 0.82), lado=-0.6, ao=0.3, contorno=3, var=0.07, gasto=0.15)
    linhas(t, lambda d: d.line((gx0 + 4, gy0 + 300, gx1 - 4, gy0 + 300), fill=LINE + (255,), width=4))
    pintar(t, R((gx0 + 24, gy0 + 80, gx0 + 38, gy0 + 240), 6), (170, 172, 178), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((gx0 + 110, gy0 + 380, gx0 + 250, gy0 + 520)), (240, 238, 230), tex="papel", ao=0.1, contorno=2)
    linhas(t, lambda d: [d.ellipse((gx0 + 140, gy0 + 400, gx0 + 184, gy0 + 444), outline=(240, 180, 40, 255), width=4),
                         d.line((gx0 + 128, gy0 + 500, gx0 + 230, gy0 + 500), fill=(60, 160, 60, 255), width=5),
                         d.line((gx0 + 210, gy0 + 430, gx0 + 210, gy0 + 498), fill=(160, 90, 40, 255), width=5)])
    for x, y, cor in ((gx0 + 250, gy0 + 120, (220, 60, 60)), (gx0 + 90, gy0 + 100, (60, 140, 220)), (gx0 + 270, gy0 + 420, (250, 200, 40))):
        pintar(t, E((x, y, x + 32, y + 32)), cor, ao=0.2, contorno=2)
    pintar(t, R((gx0 + 190, gy0 - 70, gx0 + 290, gy0 - 4), 6), (176, 120, 70), tex="madeira", ao=0.3, contorno=3)               # caixa em cima
    # ---- o vão do corredor (escuro), com a porta do quarto da mãe lá no fundo
    vx0, vy0, vx1, vy1 = CZ_VAO
    fx0, fy0, fx1, fy1 = 950, 1035, 1060, 1400
    pintar(t, R((vx0 - 20, vy0 - 20, vx1 + 20, vy1)), (110, 78, 50), tex="madeira_v", seed=20, ao=0.3, contorno=3)               # batente
    pintar(t, R((vx0, vy0, vx1, vy1)), (18, 16, 24), ao=0.0, contorno=0)
    pintar(t, P([(vx0, vy0), (fx0, fy0), (fx0, fy1), (vx0, vy1)]), (70, 58, 72), cor2=(36, 30, 40), tex="reboco", seed=21, ao=0.0, contorno=0, var=0.1)
    pintar(t, P([(vx1, vy0), (fx1, fy0), (fx1, fy1), (vx1, vy1)]), (58, 48, 62), cor2=(30, 26, 36), tex="reboco", seed=22, ao=0.0, contorno=0, var=0.1)
    pintar(t, P([(vx0, vy0), (vx1, vy0), (fx1, fy0), (fx0, fy0)]), (46, 40, 50), ao=0.0, contorno=0)
    pintar(t, P([(vx0, vy1), (vx1, vy1), (fx1, fy1), (fx0, fy1)]), (60, 40, 30), cor2=(40, 28, 24), tex="madeira", seed=23, ao=0.0, contorno=0, var=0.12)
    pintar(t, R((fx0, fy0, fx1, fy1)), (62, 54, 70), tex="reboco", seed=24, ao=0.3, contorno=2, var=0.1)
    px0, py0, px1, py1 = CZ_PORTA
    pintar(t, R((px0 - 8, py0 - 8, px1 + 8, py1)), (96, 70, 50), tex="madeira_v", seed=25, ao=0.2, contorno=2)
    pintar(t, R((px0, py0, px1, py1)), (88, 58, 40), cor2=(60, 40, 30), tex="madeira_v", seed=26, ao=0.3, contorno=2, var=0.14)
    pintar(t, E((px1 - 12, 1250, px1 - 3, 1259)), (200, 170, 80), ao=0.1, contorno=1)
    pintar(t, R((px0, py1 - 3, px1, py1 + 3)), (10, 8, 10), ao=0.0, contorno=0)                                                  # vão embaixo da porta (a luz é do visual.py)
    # ---- luzes: luar azul pela janela e no piso, LED branco de baixo do armário, brilho do display (verde), frio do corredor
    escurecer(t, 0.5, (0.9, 0.94, 1.14))
    luz(t, (jx0 + jx1) / 2, 520, 330, (130, 150, 255), 0.5, ry=420)
    luz(t, 600, 1420, 360, (120, 140, 235), 0.4, ry=110)
    linhas(t, lambda d: d.polygon([(jx0 + 20, piso + 40), (jx1 - 30, piso + 40), (jx1 + 360, 1980), (jx0 + 140, 1980)], fill=(150, 170, 255, 46)), blur=16)   # luar no piso
    luz(t, 205, 790, 230, (255, 226, 170), 0.4, ry=120)
    luz(t, 205, 1100, 260, (255, 214, 150), 0.14, ry=260)
    luz(t, (dx0 + dx1) / 2, (dy0 + dy1) / 2, 60, (80, 255, 130), 0.22)
    luz(t, 1005, 1600, 190, (130, 150, 215), 0.18, ry=240)
    luz(t, 760, 1600, 450, (200, 190, 210), 0.07, ry=500)
    grade(t)
    bloom(t, 150, 34, 0.55)
    vinheta(t, 0.35)
    grao(t, 4, 131)
    t.salvar(os.path.join(OUT, "cozinha25_fundo.png"))
    print("ok cozinha25_fundo")

    # primeiro plano (enquadramento natural): pothos pendurado no canto de cima e o encosto de uma cadeira no canto de baixo, desfocados
    t2 = Tela(W, H, (0, 0, 0))
    ms = [R((60, 0, 72, 230), 4)]
    pintar(t2, ms[0], (90, 70, 50), ao=0.2, contorno=2)
    vaso = R((10, 220, 130, 330), 22)
    pintar(t2, vaso, (178, 112, 80), tex="reboco", seed=40, ao=0.3, contorno=3, gasto=0.3)
    ms.append(vaso)
    rng = np.random.default_rng(7)
    for k in range(16):
        bx = 70 + rng.uniform(-50, 50)
        by = 320
        ln = rng.uniform(120, 420)
        pts = [(bx, by), (bx + rng.uniform(-30, 30), by + ln * 0.5), (bx + rng.uniform(-60, 60), by + ln)]
        for j, (px_, py_) in enumerate(pts[1:]):
            lf = E((px_ - 26, py_ - 16, px_ + 26, py_ + 22))
            pintar(t2, lf, (50 + k * 3, 110 + (k * 7) % 40, 64), ao=0.25, contorno=2, var=0.2)
            ms.append(lf)
    cadeira = [R((1190, 1760, 1226, 2304), 10), R((1440, 1760, 1476, 2304), 10), R((1190, 1760, 1476, 1850), 16), R((1190, 1900, 1476, 1960), 12)]
    for k, m in enumerate(cadeira):
        pintar(t2, m, (96, 62, 40), tex="madeira_v" if k < 2 else "madeira", seed=41 + k, ao=0.3, contorno=3)
    ms += cadeira
    escurecer(t2, 0.5, (0.88, 0.92, 1.14))
    luz(t2, 200, 400, 200, (130, 150, 240), 0.14)
    grade(t2)
    _sprite(t2, ms, "cozinha25_frente", blur=8)


# ================================================================== CORREDOR À NOITE (visto da cozinha)
def _wp(lado, x, f):
    """ponto na parede lateral do corredor: lado -1 esquerda / 1 direita, x na tela, f = altura (0 chão .. 1 teto)"""
    vx, vy = CO_VP
    k = (vx - x) * 1.6 if lado < 0 else (x - vx) * 1.6
    chao, teto = vy + k, vy - k
    return (x, chao - f * (chao - teto))


def _wq(lado, x0, x1, f0, f1):
    return [_wp(lado, x0, f1), _wp(lado, x1, f1), _wp(lado, x1, f0), _wp(lado, x0, f0)]


def corredor25():
    vx, vy = CO_VP
    ex0, ey0, ex1, ey1 = CO_FIM
    t = Tela(W, H, (40, 34, 40))
    # teto e paredes (reboco lilás-acinzentado, escuro nas pontas)
    pintar(t, P([(-400, -600), (W + 400, -600), (ex1, ey0), (ex0, ey0)]), (170, 162, 160), cor2=(140, 134, 140), tex="reboco", seed=1,
           ao=0.0, contorno=0, var=0.06)
    pintar(t, E((vx - 110, 330, vx + 110, 396)), (220, 214, 200), ao=0.2, contorno=2, var=0.05)                      # plafon apagado
    pintar(t, P([(-400, -600), (ex0, ey0), (ex0, ey1), (-400, 2760)]), (166, 150, 152), cor2=(134, 120, 128), tex="reboco", seed=2,
           ao=0.0, contorno=0, var=0.1, gasto=0.18, lado=0.8)
    pintar(t, P([(W + 400, -600), (ex1, ey0), (ex1, ey1), (W + 400, 2760)]), (150, 136, 140), cor2=(120, 108, 118), tex="reboco", seed=3,
           ao=0.0, contorno=0, var=0.1, gasto=0.18, lado=-0.8)
    linhas(t, lambda d: [d.line(((-400, -600), (ex0, ey0)), fill=(80, 70, 76, 200), width=4), d.line(((W + 400, -600), (ex1, ey0)), fill=(80, 70, 76, 200), width=4),
                         d.line(((ex0, ey0), (ex0, ey1)), fill=(80, 70, 76, 160), width=3), d.line(((ex1, ey0), (ex1, ey1)), fill=(80, 70, 76, 160), width=3)])
    # parede do fundo + a porta do quarto da mãe (batente e vão escuro; a folha é desenhada no visual.py, porque abre)
    pintar(t, R((ex0, ey0, ex1, ey1)), (176, 160, 160), tex="reboco", seed=4, ao=0.2, contorno=2, var=0.12)
    kx0, ky0, kx1, ky1 = CO_PORTA
    pintar(t, R((kx0 - 18, ky0 - 18, kx1 + 18, ky1)), (214, 206, 196), tex="madeira_v", seed=5, ao=0.25, contorno=3, var=0.08)    # batente claro
    pintar(t, R((kx0, ky0, kx1, ky1)), (14, 14, 22), cor2=(22, 22, 34), ao=0.0, contorno=2)                                      # vão (quarto escuro)
    # chão de taco + passadeira bordô
    pintar(t, P([(ex0, ey1), (ex1, ey1), (W + 400, 2760), (-400, 2760)]), (140, 98, 68), tex="madeira", seed=9, escala=1.4,
           grad=(0.75, 1.05), ao=0.0, contorno=0, var=0.2, gasto=0.3)

    def tacos(d):
        for k in range(-9, 10):
            xe = vx + k * 44
            d.line((xe, ey1, vx + (xe - vx) * (H + 400 - vy) / (ey1 - vy), H + 400), fill=(96, 64, 44, 160), width=3)
        for f in (0.08, 0.2, 0.36, 0.56, 0.8):
            y = ey1 + (H - ey1) * f
            d.line((0, y, W, y), fill=(96, 64, 44, 90), width=2)
    linhas(t, tacos)
    a0, a1 = 640, 800
    yb = 1480
    fx = lambda xe, y: vx + (xe - vx) * (y - vy) / (ey1 - vy)
    pas = [(fx(a0, yb), yb), (fx(a1, yb), yb), (fx(a1, H + 300), H + 300), (fx(a0, H + 300), H + 300)]
    pintar(t, P(pas), (110, 40, 56), cor2=(86, 30, 46), tex="tapete", seed=10, escala=0.8, ao=0.25, contorno=2, var=0.22, gasto=0.25)
    for lado, x_a, x_b in ((-1, -400, ex0), (1, ex1, W + 400)):                                                                # rodapé
        pintar(t, P(_wq(lado, x_a, x_b, 0.0, 0.035)), (224, 216, 206), ao=0.1, contorno=2, var=0.1)
    # parede da direita: quadro da família (mãe de camisola lilás), paisagem, cabide com o casaco
    quadro(t, _wq(1, 1010, 1150, 0.5, 0.76), conteudo="foto", seed=11)
    quadro(t, _wq(1, 1210, 1400, 0.5, 0.75), moldura=(60, 54, 50), conteudo="paisagem", seed=12)
    pintar(t, P(_wq(1, 940, 990, 0.43, 0.46)), (120, 86, 56), tex="madeira", ao=0.2, contorno=2)
    pintar(t, P([_wp(1, 948, 0.44), _wp(1, 984, 0.44), (996, _wp(1, 984, 0.2)[1]), (940, _wp(1, 948, 0.18)[1])]), (150, 60, 66),
           tex="tecido", seed=13, ao=0.3, contorno=3, var=0.2)
    # parede da esquerda: interruptor, espelho oval e a porta do banheiro mais perto da cozinha
    pintar(t, P(_wq(-1, 372, 386, 0.45, 0.5)), (232, 226, 218), ao=0.1, contorno=2)
    ex_, ey_ = _wp(-1, 470, 0.62)
    pintar(t, E((ex_ - 46, ey_ - 80, ex_ + 46, ey_ + 80)), (140, 160, 180), cor2=(100, 120, 150), ao=0.2, contorno=3)
    pintar(t, E((ex_ - 58, ey_ - 92, ex_ + 58, ey_ + 92)), (120, 86, 56), tex="madeira", ao=0.1, contorno=3)
    pintar(t, E((ex_ - 46, ey_ - 80, ex_ + 46, ey_ + 80)), (120, 140, 168), cor2=(70, 90, 124), ao=0.25, contorno=2)
    # luzes: abajur quente do aparador (esquerda, perto), frio atrás da porta (fresta é do visual.py), quente da cozinha atrás da câmera
    escurecer(t, 0.42, (0.9, 0.92, 1.12))
    luz(t, 420, 1500, 300, (255, 190, 110), 0.5, ry=300)
    luz(t, 200, 2000, 560, (255, 180, 110), 0.2, ry=420)
    luz(t, 720, 1700, 220, (130, 150, 235), 0.1, ry=330)
    luz(t, 1200, 2200, 500, (255, 200, 150), 0.13, ry=380)
    luz(t, 1100, 700, 250, (120, 140, 230), 0.07)
    sombra(t, P([(ex0 - 100, H), (ex1 + 100, H), (ex1, ey1), (ex0, ey1)]), 0, 0, 120, 0.2)
    grade(t)
    bloom(t, 160, 34, 0.55)
    vinheta(t, 0.35)
    grao(t, 4, 121)
    t.salvar(os.path.join(OUT, "corredor25_fundo.png"))
    print("ok corredor25_fundo")

    # porta do banheiro (parede da esquerda, perto da câmera): camada própria
    t2 = Tela(W, H, (0, 0, 0))
    batente = _wq(-1, 50, 350, 0.0, 0.81)
    porta = _wq(-1, 70, 330, 0.0, 0.78)
    pintar(t2, P(batente), (214, 208, 198), ao=0.2, contorno=3, var=0.1)
    pintar(t2, P(porta), (206, 200, 188), cor2=(176, 170, 160), tex="madeira_v", seed=20, ao=0.3, contorno=4, var=0.15, gasto=0.3)
    for f0, f1 in ((0.1, 0.36), (0.44, 0.72)):
        pintar(t2, P(_wq(-1, 110, 300, f0, f1)), (196, 190, 178), tex="madeira_v", seed=21 + int(f0 * 10), ao=0.4, contorno=2)
    mx, my = _wp(-1, 300, 0.4)
    pintar(t2, E((mx - 14, my - 14, mx + 14, my + 14)), (200, 170, 80), tex="metal", ao=0.1, contorno=2)
    escurecer(t2, 0.42, (0.9, 0.92, 1.12))
    luz(t2, 200, 1700, 400, (255, 190, 120), 0.14, ry=700)
    grade(t2)
    grao(t2, 4, 122)
    _sprite(t2, [P(batente)], "corredor25_porta")

    # primeiro plano (esquerda): aparador com o abajur aceso e o porta-retrato (desfocado), mais a quina de uma planta
    t3 = Tela(W, H, (0, 0, 0))
    ax0, ax1, topo = 20, 360, 1630
    ms = []
    tampo = R((ax0 - 30, topo, ax1 + 30, topo + 50), 8)
    corpo = R((ax0, topo + 50, ax1, 2304), 6)
    sombra(t3, corpo, 18, 4, 24, 0.5)
    pintar(t3, corpo, (96, 62, 40), tex="madeira_v", seed=30, lado=-0.4, grad=(1.0, 0.7), ao=0.35, contorno=3, var=0.14, gasto=0.25)
    pintar(t3, tampo, (130, 88, 58), tex="madeira", seed=31, ao=0.25, contorno=3)
    for k in range(2):
        pintar(t3, R((ax0 + 30 + k * 160, topo + 90, ax0 + 170 + k * 160, topo + 420), 6), (86, 54, 34), tex="madeira_v", seed=32 + k, ao=0.4, contorno=2)
        pintar(t3, R((ax0 + 90 + k * 160, topo + 140, ax0 + 112 + k * 160, topo + 156), 4), (190, 160, 90), tex="metal", ao=0.1, contorno=1)
    ms += [tampo, corpo]
    lx = 170
    base_ = R((lx - 36, topo - 22, lx + 36, topo), 6)
    haste = R((lx - 6, topo - 220, lx + 6, topo - 20), 3)
    cupula = P([(lx - 70, topo - 330), (lx + 70, topo - 330), (lx + 120, topo - 190), (lx - 120, topo - 190)])
    pintar(t3, base_, (170, 140, 90), tex="metal", ao=0.2, contorno=2)
    pintar(t3, haste, (170, 140, 90), tex="metal", ao=0.1, contorno=2)
    pintar(t3, cupula, (252, 222, 168), cor2=(240, 190, 120), ao=0.1, contorno=2, var=0.05)
    ms += [base_, haste, cupula]
    luz(t3, lx, topo - 260, 150, (255, 200, 120), 0.7, ry=170)
    port = R((250, topo - 150, 330, topo - 14), 4)
    pintar(t3, port, (70, 50, 40), ao=0.3, contorno=2)
    pintar(t3, R((258, topo - 142, 322, topo - 22)), (196, 186, 214), cor2=(150, 142, 172), ao=0.2, contorno=1)
    ms.append(port)
    pl = planta(t3, 330, topo - 2, 260, vaso=(60, 66, 80), seed=33)
    ms += pl
    escurecer(t3, 0.62, (0.92, 0.94, 1.1))
    luz(t3, lx, topo - 260, 200, (255, 190, 110), 0.45, ry=220)
    grade(t3)
    _sprite(t3, ms, "corredor25_frente", blur=8)


# ================================================================== PORTARIA (janelinha da ligação do seu Edvaldo)
def portaria():
    t = Tela(WW, H, (40, 40, 40))
    top = 1420                                                                      # tampo do balcão

    def Rw(box, raio=0):
        return mask_rect(WW, H, box, raio)

    # parede da portaria (tinta creme-esverdeada, sujinha), rodapé escuro, luz fria de fluorescente + amarelada do abajur
    pintar(t, Rw((0, 0, WW, top + 40)), (196, 190, 150), cor2=(166, 158, 124), tex="reboco", seed=1, grad=(1.0, 0.86), ao=0.0, contorno=0, var=0.14, gasto=0.3)
    pintar(t, Rw((0, 1250, WW, top + 40)), (118, 128, 112), tex="reboco", seed=2, grad=(1.0, 0.85), ao=0.0, contorno=0, var=0.12, gasto=0.25)
    linhas(t, lambda d: d.line((0, 1250, WW, 1250), fill=(70, 78, 66, 255), width=6))
    # janela de vidro pra rua (escura, com poste lá fora)
    pintar(t, Rw((90, 960, 470, 1330)), (16, 20, 38), cor2=(34, 40, 66), ao=0.0, contorno=0)
    pintar(t, Rw((318, 1040, 328, 1190)), (30, 30, 36), ao=0.0, contorno=0)
    luz(t, 322, 1030, 70, (255, 214, 140), 0.5)
    for box in ((80, 950, 480, 970), (80, 1320, 480, 1340), (278, 960, 292, 1330)):
        pintar(t, Rw(box), (150, 150, 140), tex="metal", ao=0.1, contorno=2)
    # painel de chaves e quadro de avisos
    pintar(t, Rw((140, 760, 440, 900)), (110, 80, 52), tex="madeira", seed=3, ao=0.3, contorno=3)
    for k in range(8):
        pintar(t, E((160 + k * 34, 790 + (k % 2) * 36, 176 + k * 34, 806 + (k % 2) * 36)), (210, 180, 90), tex="metal", ao=0.1, contorno=1)
    pintar(t, Rw((540, 780, 660, 920)), (240, 236, 214), tex="papel", seed=4, ao=0.2, contorno=2)
    linhas(t, lambda d: [d.line((552, 806 + k * 20, 648 - (k % 3) * 16, 806 + k * 20), fill=(110, 110, 120, 255), width=3) for k in range(5)])
    # monitor com os 4 quadrinhos das câmeras (granulado verde-cinza), em cima de uma prateleira
    mx0, my0, mx1, my1 = 700, 980, 1140, 1260
    pintar(t, Rw((mx0 - 20, my1 + 30, mx1 + 20, my1 + 52), 4), (110, 80, 52), tex="madeira", seed=5, ao=0.3, contorno=3)
    pintar(t, Rw((mx0, my0, mx1, my1), 10), (26, 28, 32), ao=0.3, contorno=3)
    pintar(t, Rw((mx0 + 190, my1, mx0 + 250, my1 + 30)), (26, 28, 32), ao=0.2, contorno=2)
    rng = np.random.default_rng(5)
    for k in range(4):
        qx0 = mx0 + 14 + (k % 2) * 206
        qy0 = my0 + 14 + (k // 2) * 126
        pintar(t, Rw((qx0, qy0, qx0 + 200, qy0 + 120)), (70 + k * 6, 92 + k * 4, 84), cor2=(34, 46, 44), ao=0.2, contorno=1, var=0.2)
        # cenas das câmeras: hall, garagem, elevador, calçada
        linhas(t, lambda d, qx0=qx0, qy0=qy0, k=k: [d.rectangle((qx0 + 20 + k * 10, qy0 + 44, qx0 + 80 + k * 10, qy0 + 118), fill=(20, 28, 28, 200)),
                                                    d.line((qx0, qy0 + 96, qx0 + 200, qy0 + 96), fill=(120, 150, 140, 160), width=2),
                                                    d.ellipse((qx0 + 170, qy0 + 8, qx0 + 180, qy0 + 18), fill=(220, 50, 40, 255))])
    # luz do monitor e do abajur
    escurecer(t, 0.82, (0.96, 1.0, 1.02))
    luz(t, (mx0 + mx1) / 2, (my0 + my1) / 2, 260, (150, 220, 180), 0.22, ry=200)
    luz(t, 430, 1400, 380, (255, 214, 140), 0.3, ry=260)
    luz(t, 650, 700, 400, (230, 240, 255), 0.14, ry=300)
    grade(t, k=0.8)
    bloom(t, 170, 30, 0.45)
    vinheta(t, 0.3)
    grao(t, 5, 151)
    t.salvar(os.path.join(OUT, "portaria_pip.png"))
    print("ok portaria_pip")

    # balcão (na frente do seu Edvaldo, que aparece da cintura pra cima): tampo, frente de madeira, copo de café, caderno, rádio
    c = Camada()
    pintar(c.t, c.m(R((0, top + 14, WW, top + 70), 4, WW)), (150, 104, 66), tex="madeira", seed=20, grad=(1.1, 0.85), ao=0.2, contorno=3, var=0.12)
    pintar(c.t, c.m(R((0, top + 70, WW, H), 0, WW)), (96, 64, 42), tex="madeira_v", seed=21, grad=(1.0, 0.7), ao=0.0, contorno=3, var=0.16, gasto=0.3)
    for k in range(4):
        pintar(c.t, c.m(R((40 + k * 310, top + 120, 290 + k * 310, top + 520), 6, WW)), (86, 56, 36), tex="madeira_v", seed=22 + k, ao=0.45, contorno=2)
    rad = c.m(R((120, top - 150, 330, top + 16), 12, WW))
    pintar(c.t, rad, (60, 60, 66), tex="metal", ao=0.3, contorno=3)
    pintar(c.t, c.m(E((150, top - 130, 230, top - 50), WW)), (30, 30, 34), ao=0.2, contorno=2)
    pintar(c.t, c.m(R((250, top - 130, 310, top - 100), 4, WW)), (190, 180, 90), ao=0.2, contorno=1)
    linhas(c.t, lambda d: d.line((300, top - 150, 360, top - 330), fill=(180, 184, 190, 255), width=5))
    pintar(c.t, c.m(R((880, top - 12, 1090, top + 16), 4, WW)), (236, 232, 216), tex="papel", seed=23, ao=0.2, contorno=2)           # caderno de ocorrências
    pintar(c.t, c.m(R((940, top - 60, 1010, top + 4), 10, WW)), (246, 246, 242), tex="metal", ao=0.2, contorno=3)                      # copo de café
    pintar(c.t, c.m(E((944, top - 66, 1006, top - 50), WW)), (74, 44, 30), ao=0.1, contorno=1)
    linhas(c.t, lambda d: [d.arc((1000, top - 50, 1030, top - 14), 270, 90, fill=LINE + (255,), width=5)])
    c.salvar("portaria_balcao", lambda tt: (escurecer(tt, 0.82, (0.96, 1.0, 1.02)), luz(tt, 430, top, 380, (255, 214, 140), 0.18, ry=100), grade(tt, k=0.8)))


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do teto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
C25 = dict(cozinha=dict(fundo="cozinha25_fundo",
                        chao=((0, 1.7), (CZ_PISO, 1.7), (1830, 1.12), (CZ_CHAO, 1.0), (2304, 0.92)),
                        sprites=(("cozinha25_frente", 0.7, 0),),
                        desfoque=8),
           corredor=dict(fundo="corredor25_fundo",
                         chao=((0, 1.15), (760, 1.8), (1400, 1.8), (CO_CHAO, 1.0), (2304, 0.9)),
                         sprites=(("corredor25_porta", 1.05, 2), ("corredor25_frente", 0.62, 0)),
                         desfoque=8))
TODOS = dict(cozinha25=cozinha25, corredor25=corredor25, portaria=portaria)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
