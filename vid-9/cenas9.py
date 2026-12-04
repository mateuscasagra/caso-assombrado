# -*- coding: utf-8 -*-
"""Cenários de "A Noite do Apagão" — versão com acabamento (materiais.py): textura, luz e sombra.
Gera em bg/: quarto, quarto_escuro, qu_mesa, qu_mesa_escuro, corredor.  Uso: python cenas9.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import bgs as B
from materiais import (Tela, escurecer, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, pintar, sombra,
                       vinheta)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
W, H = 2304, 1296
LINE = (22, 16, 14)


def font(n, s):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{n}.ttf"), int(s))


def R(box, raio=0):
    return mask_rect(W, H, box, raio)


def P(pts):
    return mask_poly(W, H, pts)


def E(box):
    return mask_ellipse(W, H, box)


# ================================================================== QUARTO
def _quarto(lampada):
    t = Tela(W, H, (40, 44, 56))
    piso = B.QU_PISO
    # teto + sanca
    pintar(t, R((0, 0, W, 70)), (214, 210, 200), tex="reboco", grad=(0.9, 1.0), ao=0.1, contorno=0)
    pintar(t, R((0, 62, W, 84)), (196, 190, 180), grad=(1.0, 0.8), ao=0.0, contorno=2)
    # parede azul desbotada
    pintar(t, R((0, 84, W, piso)), (120, 140, 162), tex="reboco", seed=3, grad=(0.95, 0.82), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.ellipse((x, y, x + r, y + r * 0.6), fill=(90, 100, 110, 30)) for x, y, r in
                         ((1680, 700, 140), (300, 820, 90), (2050, 300, 120))], blur=20)                  # manchas de umidade
    # rodapé
    pintar(t, R((0, piso - 34, W, piso)), (226, 220, 208), tex="madeira", grad=(1.05, 0.85), ao=0.2, contorno=2)
    # piso de taco
    pintar(t, R((0, piso, W, H)), (150, 104, 70), tex="madeira", seed=5, escala=1.6, grad=(0.85, 1.05), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.line((x, piso, x + (x - W / 2) * 0.55, H), fill=(110, 74, 48, 160), width=3) for x in range(-300, W + 300, 110)]
           + [d.line((0, y, W, y), fill=(110, 74, 48, 110), width=2) for y in (1090, 1190)])
    # tapete redondo
    pintar(t, E((900, 1060, 1700, 1290)), (130, 60, 64), tex="tapete", seed=7, grad=(1.0, 0.85), ao=0.25, contorno=2)
    # janela: céu, prédios, luar, cortina
    pintar(t, R((190, 250, 560, 700)), (20, 30, 62), cor2=(46, 52, 92), grad=(1, 1), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.ellipse((x, y, x + 3, y + 3), fill=(230, 230, 255, 200)) for x, y in ((230, 280), (300, 320), (420, 290), (500, 350), (260, 380))])
    for bx, bw, bh in ((200, 120, 230), (330, 100, 300), (440, 120, 200)):                          # prédios
        pintar(t, R((bx, 700 - bh, bx + bw, 700)), (24, 26, 40), grad=(1.1, 0.9), ao=0.0, contorno=0)
        if lampada:
            linhas(t, lambda d, bx=bx, bw=bw, bh=bh: [d.rectangle((bx + 14 + (k % 3) * 34, 700 - bh + 20 + (k // 3) * 46, bx + 34 + (k % 3) * 34, 700 - bh + 44 + (k // 3) * 46),
                                                                fill=(255, 214, 140, 230)) for k in range(12) if (k * 7 + bx) % 5 < 2])
    pintar(t, R((172, 234, 578, 252)), (150, 140, 126), tex="madeira", ao=0.1, contorno=2)
    pintar(t, R((172, 698, 578, 722)), (170, 160, 146), tex="madeira", ao=0.1, contorno=2)
    for x in (360,):
        pintar(t, R((x, 250, x + 14, 700)), (150, 140, 126), ao=0.0, contorno=2)
    pintar(t, R((190, 470, 560, 482)), (150, 140, 126), ao=0.0, contorno=2)
    for x0, x1 in ((110, 250), (500, 640)):                                                            # cortinas com dobras
        pintar(t, R((x0, 210, x1, 790)), (196, 170, 110), tex="tecido", seed=x0, grad=(1.05, 0.85), ao=0.25, contorno=2)
        linhas(t, lambda d, x0=x0, x1=x1: [d.line((x, 214, x + 6, 786), fill=(120, 100, 60, 120), width=5) for x in range(x0 + 20, x1 - 10, 28)], blur=2)
    pintar(t, R((90, 196, 660, 214)), (80, 70, 60), tex="metal", ao=0.0, contorno=2)
    luz(t, 375, 470, 220, (60, 80, 140), 0.35)                                                          # luar entrando
    # cama de solteiro (cabeceira, colchão, cobertor xadrez, travesseiro)
    pintar(t, R((96, 640, 150, 1012)), (120, 82, 52), tex="madeira_v", ao=0.2, contorno=3)
    pintar(t, R((140, 780, 660, 1004)), (60, 80, 130), tex="tecido", seed=11, grad=(1.1, 0.8), ao=0.3, contorno=3)
    linhas(t, lambda d: [d.line((x, 782, x, 1002), fill=(40, 56, 100, 150), width=6) for x in range(170, 660, 60)]
           + [d.line((142, y, 658, y), fill=(40, 56, 100, 150), width=6) for y in range(800, 1004, 60)])
    pintar(t, R((150, 730, 330, 800), 30), (236, 236, 240), tex="tecido", seed=12, grad=(1.05, 0.85), ao=0.35, contorno=3)
    # mochila
    sombra(t, R((560, 900, 700, 1040), 30), 12, 10, 14, 0.4)
    pintar(t, R((560, 900, 700, 1040), 30), (196, 56, 48), tex="tecido", seed=13, grad=(1.1, 0.8), ao=0.35, contorno=3)
    pintar(t, R((588, 960, 672, 1016), 12), (160, 40, 36), tex="tecido", ao=0.3, contorno=2)
    # pôster de banda
    sombra(t, R((900, 160, 1240, 460)), 10, 12, 12, 0.35)
    pintar(t, R((900, 160, 1240, 460)), (30, 30, 42), cor2=(50, 30, 60), tex="papel", ao=0.2, contorno=3)
    pintar(t, E((990, 200, 1150, 360)), (210, 46, 46), cor2=(150, 20, 30), ao=0.3, contorno=2)
    linhas(t, lambda d: [d.text((1070, 412), "ROCK 2026", font=font("Black", 40), fill=(240, 236, 226, 255), anchor="mm"),
                         d.line((930, 380, 1210, 380), fill=(240, 200, 60, 255), width=4)])
    # prateleira com livros, troféu e plantinha
    sombra(t, R((1330, 296, 1660, 322)), 8, 14, 10, 0.4)
    pintar(t, R((1330, 296, 1660, 322)), (130, 92, 60), tex="madeira", ao=0.2, contorno=3)
    for k, cor in enumerate(((180, 60, 60), (60, 100, 160), (220, 180, 70), (70, 140, 90), (150, 90, 160), (230, 226, 210))):
        hh = 120 + (k * 37) % 50
        pintar(t, R((1346 + k * 40, 296 - hh, 1382 + k * 40, 296)), cor, tex="papel", seed=20 + k, lado=-0.6, ao=0.3, contorno=2)
        linhas(t, lambda d, k=k, hh=hh: [d.line((1350 + k * 40, 296 - hh + 20, 1378 + k * 40, 296 - hh + 20), fill=(250, 240, 210, 200), width=3)])
    pintar(t, R((1600, 220, 1640, 296)), (210, 170, 60), tex="metal", ao=0.2, contorno=2)                # troféu
    pintar(t, E((1588, 190, 1652, 240)), (230, 190, 70), tex="metal", ao=0.2, contorno=2)
    # mural de cortiça com fotos e post-its
    sombra(t, R((1330, 380, 1660, 640)), 8, 12, 12, 0.35)
    pintar(t, R((1330, 380, 1660, 640)), (190, 140, 90), tex="reboco", seed=31, escala=0.2, ao=0.3, contorno=3)
    for x, y, cor, ang in ((1350, 400, (250, 230, 90), -6), (1470, 420, (240, 240, 236), 4), (1560, 410, (130, 210, 240), -3),
                           (1380, 520, (240, 140, 170), 5), (1500, 530, (240, 240, 236), -4)):
        pintar(t, R((x, y, x + 90, y + 80)), cor, tex="papel", ao=0.15, contorno=2)
    # relógio de parede
    sombra(t, E((1720, 200, 1860, 340)), 6, 8, 8, 0.35)
    pintar(t, E((1720, 200, 1860, 340)), (240, 236, 226), grad=(1.05, 0.9), ao=0.25, contorno=4)
    linhas(t, lambda d: [d.line((1790, 270, 1790, 222), fill=LINE + (255,), width=6), d.line((1790, 270, 1828, 262), fill=LINE + (255,), width=6)])
    # tomada e fio da luminária
    pintar(t, R((1640, 840, 1680, 900), 6), (236, 232, 222), ao=0.2, contorno=2)
    linhas(t, lambda d: d.line((1660, 880, 1620, 990, 1560, 1000), fill=(30, 30, 34, 255), width=6))
    # cadeira (encosto atrás do personagem)
    sx = B.QU_SEAT[0]
    pintar(t, R((sx - 160, 500, sx + 160, 820), 34), (44, 44, 52), tex="tecido", seed=40, grad=(1.15, 0.8), lado=-0.5, ao=0.35, contorno=3)
    # ventilador: base e haste (a hélice gira no render)
    fx, fy, fr = B.QU_FAN
    pintar(t, R((fx - 14, fy + 40, fx + 14, piso + 40)), (200, 200, 196), tex="metal", lado=-0.8, ao=0.2, contorno=3)
    sombra(t, E((fx - 130, piso + 20, fx + 130, piso + 64)), 0, 10, 14, 0.5)
    pintar(t, E((fx - 130, piso + 14, fx + 130, piso + 64)), (190, 190, 186), tex="metal", ao=0.3, contorno=3)
    pintar(t, E((fx - 56, fy - 46, fx + 56, fy + 66)), (176, 176, 172), tex="metal", lado=-0.8, ao=0.3, contorno=3)
    # luminária de teto pendente (cúpula de pano), lâmpada fraca
    lx = 720
    linhas(t, lambda d: d.line((lx, 70, lx, 150), fill=(40, 40, 40, 255), width=5))
    pintar(t, P([(lx - 60, 150), (lx + 60, 150), (lx + 120, 240), (lx - 120, 240)]), (226, 214, 186), tex="tecido", grad=(1.0, 0.8), ao=0.2, contorno=3)
    if lampada:
        luz(t, lx, 250, 520, (255, 210, 140), 0.16, ry=420)                                            # luz fraca do teto
        luz(t, lx, 236, 90, (255, 230, 170), 0.6, ry=30)
        escurecer(t, 0.72)                                                                              # o quarto é escuro; só a luminária da mesa ilumina forte
        luz(t, B.QU_LUMI[0] + 120, B.QU_MESA[2] - 20, 520, (255, 196, 120), 0.28, ry=320)               # a luminária da mesa clareando a parede
    else:
        escurecer(t, 0.32, (0.8, 0.9, 1.2))
        luz(t, 375, 520, 360, (40, 60, 120), 0.5)
        luz(t, fx, fy, 260, (30, 40, 80), 0.25)
    grao(t, 4, 41 if lampada else 42)
    vinheta(t, 0.45)
    t.salvar(os.path.join(OUT, ("quarto" if lampada else "quarto_escuro") + ".png"))
    print("ok", "quarto" if lampada else "quarto_escuro")


def _mesa(lampada):
    """a escrivaninha de frente (camada por cima do personagem): tampo em perspectiva e, na FRENTE dele, o resumo
    (onde ele está olhando). Celular e lata de energético DEITADOS. O celular de verdade é desenhado no render
    (d_celular_mesa), pra poder sair da mesa e voltar."""
    t = Tela(W, H, (0, 0, 0))
    uni = Image.new("L", (W, H), 0)

    def add(m):
        uni.paste(255, (0, 0), m)
        return m
    x0, x1, top, base = B.QU_MESA
    tampo = [(x0 + 70, top - 60), (x1 - 70, top - 60), (x1, top + 20), (x0, top + 20)]
    pintar(t, add(P(tampo)), (186, 138, 92), tex="madeira", seed=50, escala=1.3, grad=(0.92, 1.08), ao=0.15, contorno=3)
    pintar(t, add(R((x0, top + 20, x1, top + 46))), (150, 106, 66), tex="madeira", seed=51, grad=(1.0, 0.8), ao=0.1, contorno=3)
    pintar(t, add(R((x0 + 18, top + 46, x1 - 18, base))), (160, 114, 72), tex="madeira_v", seed=52, grad=(1.0, 0.72), ao=0.3, contorno=3)
    for k in range(3):
        y = top + 74 + k * 62
        pintar(t, add(R((x1 - 280, y, x1 - 40, y + 52), 4)), (174, 126, 80), tex="madeira", seed=53 + k, grad=(1.05, 0.85), ao=0.3, contorno=3)
        pintar(t, add(R((x1 - 180, y + 20, x1 - 140, y + 32), 4)), (200, 190, 160), tex="metal", ao=0.1, contorno=2)
    # livros empilhados no fundo, à esquerda
    for k, cor in enumerate(((60, 100, 160), (200, 70, 60), (230, 200, 90))):
        yb = top - 50 - k * 34
        pintar(t, add(R((x0 + 90 + k * 6, yb - 32, x0 + 300 - k * 10, yb))), cor, tex="papel", seed=60 + k, lado=-0.4, ao=0.3, contorno=2)
        linhas(t, lambda d, k=k, yb=yb: d.line((x0 + 96 + k * 6, yb - 6, x0 + 294 - k * 10, yb - 6), fill=(250, 246, 236, 230), width=4))
    # caderno aberto na esquerda, de lado
    cx_ = 860
    pag = [(cx_ - 150, top - 30), (cx_, top - 34), (cx_ + 4, top + 10), (cx_ - 168, top + 14)]
    pag2 = [(cx_, top - 34), (cx_ + 120, top - 30), (cx_ + 136, top + 12), (cx_ + 4, top + 10)]
    for pp in (pag, pag2):
        pintar(t, add(P(pp)), (246, 244, 236), tex="papel", ao=0.12, contorno=2)
    linhas(t, lambda d: [d.line((cx_ - 150 + j * 2, top - 22 + j * 10, cx_ + 126 - j * 2, top - 22 + j * 10), fill=(140, 170, 220, 160), width=2) for j in range(3)])
    # O RESUMO, BEM NA FRENTE DELE (no centro da mesa): duas folhas, um pouco tortas, com marca-texto e letra à mão
    rx, ry = B.QU_RESUMO
    f0 = [(rx - 150, top - 58), (rx + 140, top - 52), (rx + 160, top + 8), (rx - 160, top + 2)]
    f1 = [(rx - 140, top - 50), (rx + 130, top - 56), (rx + 152, top + 6), (rx - 162, top + 12)]
    pintar(t, add(P(f0)), (236, 234, 226), tex="papel", ao=0.1, contorno=2)
    pintar(t, add(P(f1)), (252, 250, 244), tex="papel", ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((rx - 120, top - 42, rx + 10, top - 44), fill=(250, 220, 40, 200), width=9),
                         d.line((rx - 130, top - 18, rx + 70, top - 21), fill=(250, 130, 180, 180), width=8)]
           + [d.line((rx - 128 + (j % 2) * 10, top - 32 + j * 7, rx + 120 - (j * 23) % 80, top - 33 + j * 7), fill=(40, 50, 110, 200), width=2) for j in range(7)])
    # lápis e marca-texto deitados do lado do resumo
    pintar(t, add(P([(rx + 170, top - 26), (rx + 290, top - 36), (rx + 294, top - 28), (rx + 174, top - 18)])), (240, 200, 50), ao=0.1, contorno=2)
    pintar(t, add(P([(rx + 176, top), (rx + 280, top - 6), (rx + 284, top + 8), (rx + 180, top + 14)])), (250, 220, 40), cor2=(230, 190, 20), ao=0.1, contorno=2)
    # calculadora atrás, à direita do resumo
    pintar(t, add(P([(1320, top - 54), (1404, top - 56), (1412, top - 18), (1316, top - 16)])), (50, 54, 60), ao=0.2, contorno=2)
    linhas(t, lambda d: [d.rectangle((1330 + (k % 4) * 18, top - 46 + (k // 4) * 9, 1342 + (k % 4) * 18, top - 41 + (k // 4) * 9), fill=(180, 186, 196, 255)) for k in range(12)])
    # lata de energético DEITADA (cilindro de lado), na frente à direita
    lx_, ly_ = 1560, top - 6
    pintar(t, add(R((lx_ - 70, ly_ - 22, lx_ + 30, ly_ + 18), 6)), (40, 160, 90), cor2=(20, 100, 60), tex="metal", ao=0.2, contorno=3)
    pintar(t, add(E((lx_ + 20, ly_ - 22, lx_ + 44, ly_ + 18))), (190, 196, 200), tex="metal", ao=0.2, contorno=2)
    linhas(t, lambda d: [d.line((lx_ - 64, ly_ - 12, lx_ + 22, ly_ - 12), fill=(220, 255, 230, 150), width=5)])
    # caneca de canetas no canto do fundo
    pintar(t, add(R((x1 - 120, top - 150, x1 - 44, top - 40), 12)), (230, 230, 226), tex="papel", lado=-1, ao=0.25, contorno=3)
    for k, cor in enumerate(((40, 80, 200), (200, 40, 40), (30, 30, 30), (40, 160, 70))):
        linhas(t, lambda d, k=k, cor=cor: d.line((x1 - 104 + k * 16, top - 150, x1 - 114 + k * 18, top - 220), fill=cor + (255,), width=9))
        ImageDraw.Draw(uni).line((x1 - 104 + k * 16, top - 150, x1 - 114 + k * 18, top - 220), fill=255, width=9)
    # luminária articulada (cabeça virada pro resumo, no centro)
    lx, ly = B.QU_LUMI
    pintar(t, add(E((lx - 80, top - 66, lx + 80, top - 34))), (50, 54, 62), tex="metal", ao=0.2, contorno=3)
    linhas(t, lambda d: [d.line((lx, top - 50, lx + 70, ly + 120), fill=(40, 44, 52, 255), width=14),
                         d.line((lx + 70, ly + 120, lx + 120, ly + 10), fill=(40, 44, 52, 255), width=14),
                         d.ellipse((lx + 58, ly + 108, lx + 82, ly + 132), fill=(140, 140, 150, 255))])
    uni.paste(255, (0, 0), P([(lx - 4, top - 50), (lx + 8, top - 50), (lx + 78, ly + 120), (lx + 128, ly + 10), (lx + 112, ly + 14), (lx + 62, ly + 120)]))
    cabeca = [(lx + 70, ly - 40), (lx + 190, ly + 4), (lx + 170, ly + 70), (lx + 50, ly + 26)]
    pintar(t, add(P(cabeca)), (40, 100, 170), cor2=(20, 60, 120), tex="metal", ao=0.25, contorno=3)
    if lampada:
        luz(t, rx, top - 24, 300, (255, 214, 150), 0.45, ry=100)                 # a poça de luz quente em cima do resumo
        luz(t, lx + 150, ly + 60, 60, (255, 240, 200), 0.9, ry=40)
    else:
        escurecer(t, 0.34, (0.8, 0.9, 1.2))
    arr = np.clip(t.a, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr).convert("RGBA")
    im.putalpha(uni)
    im.save(os.path.join(OUT, "qu_mesa.png" if lampada else "qu_mesa_escuro.png"))
    print("ok", "qu_mesa" if lampada else "qu_mesa_escuro")


def cabideiro_pecas():
    """o cabideiro de pé NO CANTO (casaco, mangas, cachecol, chapéu): (nome, 'P'|'E', pontos/caixa, cor, textura).
    Sem ganchos aparecendo: no escuro, só a silhueta de uma pessoa de chapéu."""
    cx, base = B.CO_CABIDE
    s = 0.5
    top = base - 820 * s
    p = [("haste", "P", [(cx - 5, top + 20), (cx + 5, top + 20), (cx + 5, base), (cx - 5, base)], (90, 62, 40), None),
         ("pe", "E", (cx - 40, base - 9, cx + 40, base + 7), (70, 50, 34), None),
         ("casaco", "P", [(cx - 22, top + 120 * s), (cx + 22, top + 120 * s), (cx + 74, top + 150 * s), (cx + 96, top + 200 * s),
                          (cx + 92, top + 330 * s), (cx + 84, top + 760 * s), (cx - 84, top + 760 * s), (cx - 92, top + 330 * s),
                          (cx - 96, top + 200 * s), (cx - 74, top + 150 * s)], (66, 58, 56), "tecido")]
    for sx in (-1, 1):
        p.append(("manga", "P", [(cx + sx * 84, top + 170 * s), (cx + sx * 104, top + 210 * s), (cx + sx * 104, top + 560 * s),
                                 (cx + sx * 80, top + 560 * s), (cx + sx * 76, top + 220 * s)], (58, 50, 48), "tecido"))
    p += [("vinco", "P", [(cx - 6, top + 150 * s), (cx + 8, top + 150 * s), (cx + 2, top + 640 * s), (cx - 4, top + 640 * s)], (46, 40, 38), None),
          ("cachecol", "P", [(cx + 20, top + 140 * s), (cx + 40, top + 140 * s), (cx + 50, top + 470 * s), (cx + 30, top + 470 * s)], (120, 40, 40), None),
          ("gola", "E", (cx - 34, top + 92 * s, cx + 34, top + 150 * s), (120, 40, 40), None),
          ("chapeu", "E", (cx - 36, top - 4 * s, cx + 36, top + 118 * s), (58, 50, 48), "tecido"),
          ("aba", "E", (cx - 58, top + 96 * s, cx + 58, top + 128 * s), (52, 44, 42), None)]
    return p


def luar_mascara(pecas):
    """bg/corredor_luar.png: onde o luar deixa ver no escuro (vidro da janela + faixa no chão), com o cabideiro
    RECORTADO em preto — sem lanterna, ele é só uma silhueta de gente contra a janela."""
    jx0, jy0, jx1, jy1 = B.CO_JANELA
    cx, base = B.CO_CABIDE
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((cx - 250, base + 10, cx + 190, base + 110), fill=90)
    m = m.filter(ImageFilter.GaussianBlur(30))
    d = ImageDraw.Draw(m)
    d.rectangle((jx0, jy0, jx1, jy1), fill=255)
    d.line(((jx0 + jx1) / 2, jy0, (jx0 + jx1) / 2, jy1), fill=60, width=6)
    d.line((jx0, (jy0 + jy1) / 2, jx1, (jy0 + jy1) / 2), fill=60, width=6)
    m = m.filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(m)
    for nome, forma, pts, _c, _t in pecas:
        if nome == "pe":
            continue
        (d.polygon if forma == "P" else d.ellipse)(pts, fill=0)
    m.filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(OUT, "corredor_luar.png"))


# ================================================================== CORREDOR
def corredor():
    """corredor COMPRIDO em perspectiva (ponto de fuga no centro): paredes com papel de parede e lambri, portas dos dois
    lados, quadros, passadeira, e lá NO FIM, na parede do fundo, o cabideiro de pé com o sobretudo comprido, o chapéu
    e o cachecol da mãe — de longe, no escuro, a silhueta de uma pessoa alta parada."""
    t = Tela(W, H, (40, 36, 34))
    fx0, fy0, fx1, fy1 = B.CO_FIM
    vx, vy = (fx0 + fx1) / 2, (fy0 + fy1) / 2

    def em(px, py, u):
        """ponto da borda (px, py) da tela 'andando' até a parede do fundo: u=0 perto, u=1 no fundo"""
        tx = fx0 + (px / W) * (fx1 - fx0)
        ty = fy0 + (py / H) * (fy1 - fy0)
        return (px + (tx - px) * u, py + (ty - py) * u)
    # teto, chão, paredes laterais e parede do fundo
    pintar(t, P([(0, 0), (W, 0), (fx1, fy0), (fx0, fy0)]), (206, 200, 186), tex="reboco", grad=(1.0, 0.7), ao=0.0, contorno=2)
    pintar(t, P([(0, H), (fx0, fy1), (fx1, fy1), (W, H)]), (128, 90, 62), tex="madeira", seed=4, escala=1.6, grad=(0.6, 1.05), ao=0.0, contorno=2)
    linhas(t, lambda d: [d.line((x, H, fx0 + (x / W) * (fx1 - fx0), fy1), fill=(96, 66, 44, 160), width=3) for x in range(-600, W + 600, 140)])
    for lado in ("esq", "dir"):
        pts = [(0, 0), (fx0, fy0), (fx0, fy1), (0, H)] if lado == "esq" else [(W, 0), (fx1, fy0), (fx1, fy1), (W, H)]
        pintar(t, P(pts), (176, 150, 120), tex="papel_parede", seed=2 if lado == "esq" else 3, grad=(1.0, 0.86),
               lado=0.9 if lado == "esq" else -0.9, ao=0.0, contorno=2)
        # lambri: faixa de baixo de cada parede, também em perspectiva
        xn = 0 if lado == "esq" else W
        xf = fx0 if lado == "esq" else fx1
        y_n, y_f = 760, fy0 + (760 / H) * (fy1 - fy0)
        pintar(t, P([(xn, y_n), (xf, y_f), (xf, fy1), (xn, H)]), (140, 100, 66), tex="madeira_v", seed=7, grad=(1.0, 0.8), ao=0.0, contorno=2)
        linhas(t, lambda d, xn=xn, xf=xf, y_n=y_n, y_f=y_f: [d.line((xn + (xf - xn) * u, y_n + (y_f - y_n) * u, xn + (xf - xn) * u, H + (fy1 - H) * u),
                                                                    fill=(100, 70, 46, 170), width=max(1, int(4 * (1 - u)))) for u in np.linspace(0.02, 0.98, 24) ** 0.8])
    pintar(t, R((fx0, fy0, fx1, fy1)), (164, 140, 112), tex="papel_parede", seed=5, grad=(1.0, 0.85), ao=0.0, contorno=2)
    pintar(t, R((fx0, fy0 + (760 / H) * (fy1 - fy0), fx1, fy1)), (132, 94, 62), tex="madeira_v", ao=0.0, contorno=2)
    # portas nas paredes laterais (trapézios)
    for lado, u0, u1 in (("esq", 0.12, 0.42), ("dir", 0.22, 0.5), ("esq", 0.6, 0.75)):
        if lado == "esq":
            a, b = em(0, 230, u0), em(0, 230, u1)
            c, dd_ = em(0, H - 120, u1), em(0, H - 120, u0)
        else:
            a, b = em(W, 230, u0), em(W, 230, u1)
            c, dd_ = em(W, H - 120, u1), em(W, H - 120, u0)
        pintar(t, P([a, b, c, dd_]), (150, 112, 78), tex="madeira_v", seed=int(u0 * 100), grad=(1.05, 0.75), ao=0.3, contorno=3)
        kx = a[0] + (b[0] - a[0]) * 0.82
        ky = a[1] + (dd_[1] - a[1]) * 0.55
        r_ = 16 * (1 - u0)
        pintar(t, E((kx - r_, ky - r_, kx + r_, ky + r_)), (210, 180, 90), tex="metal", ao=0.2, contorno=2)
    # quadros nas paredes
    for lado, u0, u1, cor in (("dir", 0.58, 0.72, (70, 110, 150)), ("esq", 0.46, 0.56, (180, 80, 60))):
        xx = 0 if lado == "esq" else W
        a, b = em(xx, 300, u0), em(xx, 300, u1)
        c, dd_ = em(xx, 560, u1), em(xx, 560, u0)
        pintar(t, P([a, b, c, dd_]), (120, 90, 60), tex="madeira", ao=0.3, contorno=2)
        pintar(t, P([(a[0] + (b[0] - a[0]) * 0.15, a[1] + 14), (b[0] - (b[0] - a[0]) * 0.15, b[1] + 10),
                     (c[0] - (c[0] - dd_[0]) * 0.15, c[1] - 10), (dd_[0] + (c[0] - dd_[0]) * 0.15, dd_[1] - 14)]), cor, ao=0.2, contorno=2)
    # passadeira estampada no chão, afinando até o fundo
    pintar(t, P([(760, H), (vx - 120, fy1 + 4), (vx + 120, fy1 + 4), (1544, H)]), (130, 50, 50), tex="tapete", seed=5, grad=(0.5, 1.05), ao=0.15, contorno=2)
    # plafon apagado
    pintar(t, E((vx - 150, 90, vx + 150, 150)), (230, 230, 226), ao=0.2, contorno=2)
    # NO FIM DO CORREDOR: quadro à esquerda na parede do fundo; à direita a JANELA com luar e, NO CANTO, o cabideiro
    # com o sobretudo, o chapéu e o cachecol. Contra o vidro claro, no escuro, ele vira a silhueta de uma pessoa parada.
    qx = 1000
    pintar(t, R((qx - 90, fy0 + 60, qx + 90, fy0 + 160)), (150, 110, 60), tex="madeira", ao=0.3, contorno=2)
    pintar(t, R((qx - 78, fy0 + 72, qx + 78, fy0 + 148)), (120, 150, 180), cor2=(200, 180, 150), ao=0.2, contorno=1)
    jx0, jy0, jx1, jy1 = B.CO_JANELA
    pintar(t, R((jx0 - 12, jy0 - 12, jx1 + 12, jy1 + 16)), (150, 140, 128), tex="madeira", ao=0.3, contorno=2)      # batente
    pintar(t, R((jx0, jy0, jx1, jy1)), (70, 92, 130), cor2=(120, 140, 175), ao=0.1, contorno=2)                   # vidro (noite)
    linhas(t, lambda d: [d.line(((jx0 + jx1) / 2, jy0, (jx0 + jx1) / 2, jy1), fill=(40, 34, 30, 255), width=6),
                         d.line((jx0, (jy0 + jy1) / 2, jx1, (jy0 + jy1) / 2), fill=(40, 34, 30, 255), width=6)])
    cx, base = B.CO_CABIDE
    # luar entrando pela janela (antes do cabideiro, para ele ficar escuro na frente): halo no vidro e faixa fria no chão
    luz(t, (jx0 + jx1) / 2, (jy0 + jy1) / 2, (jx1 - jx0) * 0.6, (60, 80, 120), 0.7, ry=(jy1 - jy0) * 0.7)
    luz(t, cx - 30, base + 60, 240, (40, 54, 84), 0.5, ry=50)
    pecas = cabideiro_pecas()
    for _nome, forma, pts, cor, tex in pecas:
        pintar(t, P(pts) if forma == "P" else E(pts), cor, tex=tex, seed=9, grad=(1.1, 0.7) if _nome == "casaco" else (1.1, 0.82),
               ao=0.0 if _nome in ("haste", "vinco") else 0.3, contorno=0 if _nome == "vinco" else 2)
    luar_mascara(pecas)
    escurecer(t, 0.86)
    luz(t, vx, fy0 + 120, 300, (20, 26, 40), 0.25)
    grao(t, 4, 43)
    vinheta(t, 0.4)
    t.salvar(os.path.join(OUT, "corredor.png"))
    print("ok corredor")


def quarto():
    _quarto(True)
    _mesa(True)


def quarto_escuro():
    _quarto(False)
    _mesa(False)


if __name__ == "__main__":
    so = sys.argv[1:]
    for fn in (quarto, quarto_escuro, corredor):
        if not so or fn.__name__ in so:
            fn()
    nomes = ["quarto", "quarto_escuro", "corredor"]
    sheet = Image.new("RGB", (960, 540 * 3))
    for k, n in enumerate(nomes):
        im = Image.open(os.path.join(OUT, n + ".png")).convert("RGBA")
        if n.startswith("quarto"):
            im.alpha_composite(Image.open(os.path.join(OUT, "qu_mesa.png" if n == "quarto" else "qu_mesa_escuro.png")).convert("RGBA"))
        sheet.paste(im.convert("RGB").resize((960, 540)), (0, 540 * k))
    sheet.save(os.path.join(HERE, "build", "_bgs9.jpg"), quality=88)
