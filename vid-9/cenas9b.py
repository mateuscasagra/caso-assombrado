# -*- coding: utf-8 -*-
"""Cenários do resto de "A Noite do Apagão" (com acabamento de materiais.py, como o cenas9.py).
Gera em bg/: sala_escura, sala_dia (+ camadas sa_mesinha_*), cozinha_escura (+ cz_balcao), portao (+ po_grade),
quarto_mae, banheiro, banheiro_aberta, porta_banheiro, capela, hospital.
Uso: python cenas9b.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import bgs as B
from materiais import Tela, escurecer, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, pintar, sombra, vinheta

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


class Camada:
    """objetos que ficam POR CIMA dos atores (mesinha, balcão, grade): pinta numa Tela e guarda a máscara"""
    def __init__(self):
        self.t = Tela(W, H, (0, 0, 0))
        self.uni = Image.new("L", (W, H), 0)

    def m(self, mask):
        self.uni.paste(255, (0, 0), mask)
        return mask

    def salvar(self, nome, noite=None):
        if noite is not None:
            noite(self.t)
        im = Image.fromarray(np.clip(self.t.a, 0, 255).astype(np.uint8)).convert("RGBA")
        im.putalpha(self.uni)
        im.save(os.path.join(OUT, nome + ".png"))
        print("ok", nome)


# ------------------------------------------------------------------ peças reaproveitadas
def quadro(t, box, moldura=(120, 86, 52), conteudo="foto", seed=0):
    x0, y0, x1, y1 = box
    sombra(t, R(box), 8, 10, 10, 0.35)
    pintar(t, R(box), moldura, tex="madeira", seed=seed, ao=0.3, contorno=3)
    b = 14
    ib = (x0 + b, y0 + b, x1 - b, y1 - b)
    if conteudo == "foto":                     # foto de família: céu, morro e duas cabecinhas
        pintar(t, R(ib), (170, 196, 214), cor2=(120, 150, 110), ao=0.2, contorno=2)
        cx = (ib[0] + ib[2]) / 2
        for dx, cor in ((-0.18, (196, 140, 104)), (0.16, (226, 190, 160))):
            hx = cx + dx * (ib[2] - ib[0])
            r_ = (ib[3] - ib[1]) * 0.13
            pintar(t, E((hx - r_, ib[3] - r_ * 4.2, hx + r_, ib[3] - r_ * 2.2)), cor, ao=0.2, contorno=2)
            pintar(t, R((hx - r_ * 1.3, ib[3] - r_ * 2.1, hx + r_ * 1.3, ib[3]), 6), (90, 110, 160) if dx < 0 else (190, 70, 80), ao=0.2, contorno=2)
    elif conteudo == "vo":                     # retrato antigo da vó (sépia)
        pintar(t, R(ib), (190, 160, 120), cor2=(150, 120, 84), tex="papel", ao=0.3, contorno=2)
        cx, cy = (ib[0] + ib[2]) / 2, (ib[1] + ib[3]) / 2
        r_ = (ib[2] - ib[0]) * 0.2
        pintar(t, E((cx - r_, cy - r_ * 1.6, cx + r_, cy + r_ * 0.4)), (150, 116, 84), ao=0.2, contorno=2)
        pintar(t, E((cx - r_ * 1.2, cy - r_ * 2.0, cx + r_ * 1.2, cy - r_ * 0.9)), (230, 226, 216), ao=0.2, contorno=2)   # cabelo branco
        pintar(t, R((cx - r_ * 1.6, cy + r_ * 0.4, cx + r_ * 1.6, ib[3]), 10), (90, 70, 60), ao=0.2, contorno=2)
    else:                                      # paisagem
        pintar(t, R(ib), (120, 170, 210), cor2=(220, 190, 120), ao=0.2, contorno=2)
        pintar(t, P([(ib[0], ib[3]), ((ib[0] + ib[2]) / 2, ib[1] + (ib[3] - ib[1]) * 0.45), (ib[2], ib[3])]), (70, 120, 80), ao=0.2, contorno=2)


def planta(t, cx, base, alt, vaso=(176, 96, 64), seed=0):
    rng = np.random.default_rng(seed)
    vw = alt * 0.32
    sombra(t, R((cx - vw, base - alt * 0.34, cx + vw, base)), 8, 6, 10, 0.4)
    for k in range(9):                                         # folhas
        ang = -math.pi / 2 + (k - 4) * 0.33 + rng.uniform(-0.1, 0.1)
        L = alt * (0.6 + 0.4 * rng.random())
        bx, by = cx, base - alt * 0.32
        tx, ty = bx + math.cos(ang) * L, by + math.sin(ang) * L
        nx, ny = -math.sin(ang) * alt * 0.07, math.cos(ang) * alt * 0.07
        pintar(t, P([(bx, by), ((bx + tx) / 2 + nx, (by + ty) / 2 + ny), (tx, ty), ((bx + tx) / 2 - nx, (by + ty) / 2 - ny)]),
               (60 + k * 6, 130 + k * 5, 70), ao=0.25, contorno=2)
    pintar(t, P([(cx - vw, base - alt * 0.34), (cx + vw, base - alt * 0.34), (cx + vw * 0.75, base), (cx - vw * 0.75, base)]), vaso,
           tex="reboco", seed=seed, ao=0.3, contorno=3)


def livros(t, x0, x1, base, seed=0, alt=(90, 140)):
    rng = np.random.default_rng(seed)
    x = x0
    cores = ((170, 60, 56), (60, 96, 150), (214, 176, 70), (70, 130, 90), (140, 90, 150), (226, 222, 206), (60, 60, 64))
    while x < x1 - 20:
        w_ = int(rng.integers(22, 40))
        h_ = int(rng.integers(*alt))
        cor = cores[int(rng.integers(0, len(cores)))]
        pintar(t, R((x, base - h_, min(x1, x + w_), base)), cor, tex="papel", seed=int(x), lado=-0.6, ao=0.3, contorno=2)
        linhas(t, lambda d, x=x, w_=w_, h_=h_: d.line((x + 4, base - h_ + 16, min(x1, x + w_) - 4, base - h_ + 16), fill=(250, 240, 210, 170), width=3))
        x += w_ + 2


def piso_taco(t, y0, seed=5, cor=(150, 104, 70)):
    pintar(t, R((0, y0, W, H)), cor, tex="madeira", seed=seed, escala=1.6, grad=(0.85, 1.05), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.line((x, y0, x + (x - W / 2) * 0.55, H), fill=(110, 74, 48, 150), width=3) for x in range(-300, W + 300, 110)]
           + [d.line((0, y, W, y), fill=(110, 74, 48, 100), width=2) for y in (y0 + 70, y0 + 160)])


def noite(t, k=0.3, cor=(0.75, 0.85, 1.2)):
    escurecer(t, k, cor)


# ================================================================== SALA
def _sala(dia):
    t = Tela(W, H, (60, 50, 40))
    piso = B.SA_PISO
    pintar(t, R((0, 0, W, 54)), (220, 214, 202), tex="reboco", ao=0.0, contorno=0)                     # teto
    pintar(t, R((0, 48, W, 70)), (200, 194, 182), ao=0.0, contorno=2)                                    # sanca
    pintar(t, R((0, 70, W, piso)), (206, 186, 150), tex="papel_parede", seed=21, escala=1.2, grad=(0.98, 0.84), contorno=0, ao=0.0)
    pintar(t, R((0, piso - 36, W, piso)), (230, 224, 210), tex="madeira", grad=(1.05, 0.85), ao=0.2, contorno=2)   # rodapé
    piso_taco(t, piso)
    # tapete embaixo da mesinha
    pintar(t, P([(880, 1060), (1600, 1060), (1760, 1270), (720, 1270)]), (150, 70, 60), tex="tapete", seed=8, grad=(0.9, 1.05), ao=0.2, contorno=2)
    linhas(t, lambda d: [d.line((880 + k * 8, 1062 + k * 16, 1600 - k * 8 + 160 * k / 13, 1062 + k * 16), fill=(220, 180, 120, 60), width=3) for k in (2, 11)])
    # --- JANELA: lá fora a rua e, do outro lado, a casa de muro amarelo do Seu Gerson
    x0, y0, x1, y1 = B.SA_JANELA
    if dia:
        pintar(t, R((x0, y0, x1, y1)), (150, 196, 236), cor2=(210, 226, 236), ao=0.0, contorno=0)
    else:
        pintar(t, R((x0, y0, x1, y1)), (14, 20, 44), cor2=(30, 36, 70), ao=0.0, contorno=0)
        linhas(t, lambda d: [d.ellipse((x, y, x + 3, y + 3), fill=(230, 230, 255, 190)) for x, y in ((140, 260), (210, 300), (420, 270), (470, 330), (300, 250))])
    casa = (128, 210, 180) if dia else (40, 40, 52)
    pintar(t, P([(x0 + 40, y0 + 190), (x0 + 210, y0 + 110), (x1 - 30, y0 + 190)]), (170, 80, 60) if dia else (50, 30, 30), tex="reboco", ao=0.2, contorno=2)  # telhado
    pintar(t, R((x0 + 60, y0 + 190, x1 - 50, y0 + 330)), (236, 226, 206) if dia else (60, 58, 62), tex="reboco", ao=0.2, contorno=2)                     # casa
    for jx in (x0 + 100, x0 + 270):
        pintar(t, R((jx, y0 + 220, jx + 70, y0 + 290)), (30, 34, 44) if not dia else (90, 120, 150), ao=0.2, contorno=2)                 # janelas escuras
    pintar(t, R((x0, y0 + 310, x1, y0 + 400)), (232, 196, 70) if dia else (96, 86, 44), tex="reboco", seed=4, ao=0.2, contorno=2)      # MURO AMARELO
    pintar(t, R((x0 + 170, y0 + 320, x0 + 260, y0 + 400)), (60, 60, 64), tex="metal", ao=0.2, contorno=2)                              # portão dele
    pintar(t, R((x0, y0 + 400, x1, y1)), (80, 80, 86) if dia else (24, 24, 30), tex="reboco", seed=9, ao=0.0, contorno=0)              # rua
    linhas(t, lambda d: [d.line((x0, y0 + 430, x1, y0 + 430), fill=(220, 220, 200, 120), width=4)])
    pintar(t, R((x1 - 70, y0 + 60, x1 - 60, y0 + 400)), (70, 70, 74), tex="metal", ao=0.0, contorno=2)                                 # poste apagado
    pintar(t, R((x1 - 110, y0 + 52, x1 - 56, y0 + 66)), (70, 70, 74), ao=0.0, contorno=2)
    # batente, cruz da janela, grade
    pintar(t, R((x0 - 18, y0 - 18, x1 + 18, y0)), (236, 232, 222), tex="madeira", ao=0.1, contorno=2)
    pintar(t, R((x0 - 18, y1, x1 + 18, y1 + 22)), (236, 232, 222), tex="madeira", ao=0.1, contorno=2)
    pintar(t, R(((x0 + x1) / 2 - 7, y0, (x0 + x1) / 2 + 7, y1)), (236, 232, 222), ao=0.0, contorno=2)
    linhas(t, lambda d: [d.line((x, y0, x, y1), fill=(40, 40, 44, 255), width=5) for x in range(x0 + 34, x1, 52)])                  # grade
    for cx0, cx1 in ((x0 - 70, x0 + 60), (x1 - 60, x1 + 70)):                                                                          # cortinas
        pintar(t, R((cx0, y0 - 40, cx1, y1 + 150)), (214, 196, 160), tex="tecido", seed=cx0, grad=(1.05, 0.85), ao=0.25, contorno=2)
        linhas(t, lambda d, cx0=cx0, cx1=cx1: [d.line((x, y0 - 36, x + 6, y1 + 146), fill=(150, 130, 96, 120), width=5) for x in range(cx0 + 16, cx1 - 8, 24)], blur=2)
    pintar(t, R((x0 - 90, y0 - 56, x1 + 90, y0 - 40)), (90, 76, 60), tex="metal", ao=0.0, contorno=2)
    planta(t, (x0 + x1) / 2, piso + 10, 230, seed=3)
    # --- PORTA DA FRENTE (por dentro): batente, 4 almofadas, maçaneta, chave na fechadura, olho mágico
    px0, py0, px1, py1 = B.SA_PORTA
    pintar(t, R((px0 - 26, py0 - 26, px1 + 26, py1)), (236, 230, 218), tex="madeira_v", ao=0.2, contorno=3)
    sombra(t, R((px0, py0, px1, py1)), 0, 0, 14, 0.4)
    pintar(t, R((px0, py0, px1, py1)), (130, 86, 52), tex="madeira_v", seed=31, grad=(1.05, 0.82), ao=0.25, contorno=3)
    for (ax0, ay0, ax1, ay1) in ((px0 + 34, py0 + 40, px1 - 34, py0 + 330), (px0 + 34, py0 + 390, px1 - 34, py1 - 50)):
        pintar(t, R((ax0, ay0, ax1, ay1)), (116, 76, 46), tex="madeira_v", seed=ax0 + ay0, grad=(0.95, 1.05), ao=0.4, contorno=3)
    kx, ky = B.SA_CHAVE
    pintar(t, R((kx - 22, ky - 90, kx + 16, ky + 40), 8), (200, 170, 90), tex="metal", ao=0.2, contorno=2)                             # espelho da fechadura
    pintar(t, E((kx - 30, ky - 70, kx + 20, ky - 40)), (214, 184, 100), tex="metal", ao=0.2, contorno=2)                               # maçaneta
    pintar(t, R((kx - 6, ky - 6, kx + 4, ky + 30)), (180, 180, 186), tex="metal", ao=0.1, contorno=2)                                 # a chave
    pintar(t, E((kx - 16, ky + 24, kx + 14, ky + 50)), (190, 190, 196), tex="metal", ao=0.2, contorno=2)
    pintar(t, E(((px0 + px1) / 2 - 9, py0 + 350, (px0 + px1) / 2 + 9, py0 + 368)), (60, 60, 66), tex="metal", ao=0.2, contorno=2)    # olho mágico
    pintar(t, R((px1 + 50, 560, px1 + 92, 620), 6), (240, 236, 226), ao=0.2, contorno=2)                                                # interruptor
    # --- SOFÁ (encosto contra a parede), almofadas, manta; quadros em cima
    sx0, sx1, stop, sseat, sbase = B.SA_SOFA
    quadro(t, (sx0 + 90, 300, sx0 + 290, 470), conteudo="foto", seed=1)
    quadro(t, (sx0 + 330, 260, sx0 + 560, 470), conteudo="paisagem", seed=2)
    sombra(t, R((sx0, stop, sx1, sbase)), 16, 14, 20, 0.45)
    pintar(t, R((sx0 + 40, stop, sx1 - 40, sseat + 20), 40), (150, 72, 60), tex="tecido", seed=41, grad=(1.1, 0.85), ao=0.35, contorno=3)
    for k in range(2):                                                                                                               # almofadas do encosto
        ax0 = sx0 + 70 + k * (sx1 - sx0 - 140) / 2
        pintar(t, R((ax0 + 6, stop + 26, ax0 + (sx1 - sx0 - 140) / 2 - 6, sseat), 30), (164, 82, 70), tex="tecido", seed=42 + k, grad=(1.1, 0.85), ao=0.4, contorno=3)
    pintar(t, R((sx0 + 60, sseat - 10, sx1 - 60, sseat + 70), 24), (170, 86, 72), tex="tecido", seed=45, grad=(1.1, 0.8), ao=0.3, contorno=3)  # assento
    pintar(t, R((sx0 + 60, sseat + 60, sx1 - 60, sbase), 12), (120, 56, 46), tex="tecido", seed=46, grad=(1.0, 0.75), ao=0.3, contorno=3)
    for ax0 in (sx0, sx1 - 90):                                                                                                       # braços
        pintar(t, R((ax0, stop + 110, ax0 + 90, sbase), 34), (140, 66, 54), tex="tecido", seed=ax0, grad=(1.1, 0.8), ao=0.35, contorno=3)
    pintar(t, R((sx1 - 330, stop + 60, sx1 - 200, stop + 180), 26), (230, 190, 90), tex="tecido", seed=47, ao=0.3, contorno=3)        # almofada amarela
    pintar(t, P([(sx0 + 60, sseat - 20), (sx0 + 230, sseat - 24), (sx0 + 250, sseat + 120), (sx0 + 200, sbase - 10), (sx0 + 70, sbase - 6)]),
           (90, 120, 150), tex="tecido", seed=48, grad=(1.05, 0.8), ao=0.3, contorno=3)                                          # manta dobrada no braço
    linhas(t, lambda d: [d.line((sx0 + 80 + k * 40, sseat - 14, sx0 + 90 + k * 34, sbase - 12), fill=(60, 90, 120, 150), width=4) for k in range(4)])
    for x in (sx0 + 30, sx1 - 50):
        pintar(t, R((x, sbase, x + 20, sbase + 30)), (60, 40, 30), ao=0.0, contorno=2)                                                # pés
    # --- APARADOR com a toalhinha de crochê (o telefone bege é desenhado no render), foto da vó e crucifixo em cima
    ax0, ax1, atop = B.SA_APARADOR
    quadro(t, (ax0 + 90, 470, ax0 + 230, 650), moldura=(150, 120, 70), conteudo="vo", seed=5)
    pintar(t, R((ax0 + 270, 520, ax0 + 284, 610)), (120, 84, 50), tex="madeira", ao=0.1, contorno=2)                                   # crucifixo
    pintar(t, R((ax0 + 248, 545, ax0 + 306, 559)), (120, 84, 50), tex="madeira", ao=0.1, contorno=2)
    sombra(t, R((ax0, atop, ax1, piso)), 12, 10, 14, 0.45)
    pintar(t, P([(ax0 + 20, atop - 26), (ax1 - 20, atop - 26), (ax1, atop), (ax0, atop)]), (160, 112, 70), tex="madeira", seed=60, ao=0.15, contorno=3)
    pintar(t, R((ax0, atop, ax1, atop + 30)), (130, 88, 54), tex="madeira", seed=61, ao=0.1, contorno=3)
    pintar(t, R((ax0 + 14, atop + 30, ax1 - 14, atop + 150)), (140, 96, 60), tex="madeira_v", seed=62, grad=(1.0, 0.8), ao=0.3, contorno=3)
    for k in range(2):
        gx0 = ax0 + 30 + k * (ax1 - ax0 - 60) / 2
        pintar(t, R((gx0 + 6, atop + 46, gx0 + (ax1 - ax0 - 60) / 2 - 6, atop + 134), 6), (150, 104, 64), tex="madeira", seed=63 + k, ao=0.35, contorno=3)
        pintar(t, E((gx0 + (ax1 - ax0 - 60) / 4 - 10, atop + 82, gx0 + (ax1 - ax0 - 60) / 4 + 10, atop + 98)), (210, 180, 90), tex="metal", ao=0.1, contorno=2)
    for x in (ax0 + 24, ax1 - 40):
        pintar(t, R((x, atop + 150, x + 16, piso)), (110, 74, 46), tex="madeira_v", ao=0.1, contorno=2)
    fx, fy = B.SA_FONE
    pintar(t, P([(fx - 120, fy - 14), (fx + 120, fy - 14), (fx + 140, fy + 12), (fx - 140, fy + 12)]), (244, 240, 232), tex="tecido", seed=64, ao=0.1, contorno=2)
    linhas(t, lambda d: [d.ellipse((fx + k * 24 - 10, fy - 6, fx + k * 24 + 10, fy + 8), outline=(200, 196, 186, 200), width=2) for k in range(-5, 6)]
           + [d.line((fx - 130 + j * 16, fy + 12, fx - 124 + j * 16, fy + 26), fill=(240, 236, 228, 255), width=3) for j in range(17)])  # renda
    # --- ESTANTE ALTA (o topo fica no escuro), com a TV, livros, porta-retrato, enfeites
    ex0, ex1, etop, ebase = B.SA_ESTANTE
    sombra(t, R((ex0, etop, ex1, ebase)), 14, 12, 18, 0.45)
    pintar(t, R((ex0, etop, ex1, ebase)), (112, 74, 46), tex="madeira_v", seed=70, grad=(1.0, 0.8), ao=0.3, contorno=3)
    pintar(t, R((ex0 + 22, etop + 22, ex1 - 22, ebase - 170)), (70, 46, 30), tex="madeira_v", seed=71, grad=(0.9, 0.7), ao=0.5, contorno=2)
    for y in (etop + 190, etop + 420, ebase - 170):
        pintar(t, R((ex0 + 10, y - 14, ex1 - 10, y + 8)), (134, 92, 58), tex="madeira", seed=y, ao=0.1, contorno=2)
    livros(t, ex0 + 30, ex1 - 120, etop + 176, seed=7)
    pintar(t, R((ex1 - 110, etop + 90, ex1 - 40, etop + 176)), (200, 190, 170), tex="papel", ao=0.3, contorno=2)                      # porta-retrato
    tx0, ty0, tx1, ty1 = B.SA_TV
    pintar(t, R((tx0 - 14, ty0 - 14, tx1 + 14, ty1 + 14), 10), (30, 30, 34), tex="metal", ao=0.3, contorno=3)                         # TV
    pintar(t, R((tx0, ty0, tx1, ty1)), (20, 24, 30), cor2=(36, 40, 50), ao=0.2, contorno=2)
    linhas(t, lambda d: d.line((tx0 + 20, ty0 + 20, tx0 + 90, ty0 + 50), fill=(120, 130, 150, 90), width=8))
    pintar(t, R(((tx0 + tx1) / 2 - 40, ty1 + 14, (tx0 + tx1) / 2 + 40, ty1 + 34)), (30, 30, 34), tex="metal", ao=0.2, contorno=2)
    livros(t, ex0 + 30, ex0 + 200, ebase - 184, seed=9, alt=(70, 110))
    pintar(t, E((ex1 - 160, ebase - 260, ex1 - 60, ebase - 184)), (60, 110, 150), tex="metal", ao=0.3, contorno=2)                     # vaso de enfeite
    for k in range(2):
        gx0 = ex0 + 24 + k * (ex1 - ex0 - 48) / 2
        pintar(t, R((gx0 + 6, ebase - 150, gx0 + (ex1 - ex0 - 48) / 2 - 6, ebase - 20), 6), (126, 84, 52), tex="madeira_v", seed=72 + k, ao=0.35, contorno=3)
    pintar(t, R((ex0 + 40, etop - 60, ex0 + 170, etop)), (190, 170, 130), tex="papel", seed=73, ao=0.3, contorno=2)                     # caixa em cima da estante
    # luz e acabamento
    jx, jy = (x0 + x1) / 2, (y0 + y1) / 2
    if dia:
        escurecer(t, 0.98)
        luz(t, jx, jy, 420, (255, 236, 190), 0.25, ry=380)
        luz(t, jx + 500, piso + 140, 560, (255, 226, 170), 0.16, ry=120)                                       # sol no chão
    else:
        noite(t, 0.24)
        luz(t, jx, jy, 260, (40, 60, 120), 0.45, ry=300)                                                       # luar na janela
        luz(t, jx + 360, piso + 120, 420, (30, 44, 90), 0.35, ry=90)
    grao(t, 4, 81 if dia else 82)
    vinheta(t, 0.35 if dia else 0.45)
    nome = "sala_dia" if dia else "sala_escura"
    t.salvar(os.path.join(OUT, nome + ".png"))
    print("ok", nome)
    # camada: a mesinha de centro na frente do sofá (por cima de quem senta)
    c = Camada()
    mx0, mx1, mtop, mbase = B.SA_MESINHA
    tampo = [(mx0 + 40, mtop - 34), (mx1 - 40, mtop - 34), (mx1, mtop + 16), (mx0, mtop + 16)]
    pintar(c.t, c.m(P(tampo)), (150, 100, 62), tex="madeira", seed=90, escala=1.3, grad=(0.92, 1.08), ao=0.15, contorno=3)
    pintar(c.t, c.m(R((mx0, mtop + 16, mx1, mtop + 42))), (120, 80, 50), tex="madeira", seed=91, ao=0.1, contorno=3)
    for x in (mx0 + 20, mx1 - 46):
        pintar(c.t, c.m(R((x, mtop + 42, x + 26, mbase))), (100, 66, 40), tex="madeira_v", ao=0.1, contorno=2)
    pintar(c.t, c.m(R((mx0 + 30, mbase - 50, mx1 - 30, mbase - 34))), (110, 72, 44), tex="madeira", ao=0.1, contorno=2)          # prateleira de baixo
    pintar(c.t, c.m(R((mx0 + 60, mbase - 90, mx0 + 200, mbase - 50))), (200, 180, 120), tex="papel", ao=0.2, contorno=2)        # revistas
    pintar(c.t, c.m(P([(mx0 + 220, mtop - 26), (mx0 + 300, mtop - 28), (mx0 + 306, mtop - 4), (mx0 + 214, mtop - 2)])), (90, 90, 96), ao=0.2, contorno=2)  # controle
    c.salvar("sa_mesinha_dia" if dia else "sa_mesinha_escura", None if dia else (lambda tt: noite(tt, 0.24)))


def sala():
    _sala(False)
    _sala(True)


# ================================================================== COZINHA (à noite, geladeira desligada)
def cozinha():
    t = Tela(W, H, (40, 40, 40))
    piso = B.CZ_PISO
    pintar(t, R((0, 0, W, 60)), (220, 216, 206), tex="reboco", ao=0.0, contorno=0)
    pintar(t, R((0, 60, W, piso)), (226, 214, 176), tex="reboco", seed=2, grad=(1.0, 0.86), ao=0.0, contorno=0)
    pintar(t, R((0, 560, W, piso)), (236, 236, 228), grad=(1.0, 0.9), ao=0.0, contorno=0)                                    # azulejo
    linhas(t, lambda d: [d.line((x, 560, x, piso), fill=(180, 180, 172, 200), width=2) for x in range(0, W, 64)]
           + [d.line((0, y, W, y), fill=(180, 180, 172, 200), width=2) for y in range(560, piso, 64)]
           + [d.rectangle((x + 4, 564 + 128, x + 60, 564 + 188), fill=(120, 170, 200, 120)) for x in range(0, W, 384)])     # faixa decorada
    pintar(t, R((0, piso, W, H)), (180, 170, 150), tex="reboco", seed=6, escala=0.4, grad=(0.85, 1.05), ao=0.0, contorno=0)  # piso cerâmico
    linhas(t, lambda d: [d.line((x, piso, x + (x - W / 2) * 0.6, H), fill=(140, 130, 112, 160), width=3) for x in range(-400, W + 400, 160)]
           + [d.line((0, y, W, y), fill=(140, 130, 112, 140), width=3) for y in (piso + 80, piso + 190)])
    # armários de cima
    for k in range(4):
        ax0 = 240 + k * 300
        sombra(t, R((ax0, 150, ax0 + 290, 430)), 8, 10, 12, 0.35)
        pintar(t, R((ax0, 150, ax0 + 290, 430)), (220, 200, 160), tex="madeira_v", seed=k, grad=(1.05, 0.85), ao=0.3, contorno=3)
        pintar(t, R((ax0 + 20, 170, ax0 + 270, 410), 6), (210, 190, 150), tex="madeira_v", seed=k + 9, ao=0.35, contorno=2)
        pintar(t, R((ax0 + 240, 360, ax0 + 254, 400)), (180, 180, 186), tex="metal", ao=0.1, contorno=2)
    # bancada do fundo: pia, torneira, escorredor com louça, fogão com panela
    pintar(t, R((200, 700, 1520, 730)), (90, 90, 96), tex="metal", ao=0.1, contorno=3)                                       # tampo de granito
    pintar(t, R((210, 730, 1510, piso)), (214, 196, 160), tex="madeira_v", seed=11, grad=(1.0, 0.8), ao=0.3, contorno=3)
    for k in range(4):
        pintar(t, R((230 + k * 320, 750, 530 + k * 320, piso - 20), 6), (204, 184, 148), tex="madeira_v", seed=12 + k, ao=0.35, contorno=2)
    pintar(t, R((420, 690, 720, 712), 8), (170, 176, 184), tex="metal", ao=0.3, contorno=2)                                  # cuba
    linhas(t, lambda d: [d.line((570, 690, 570, 610), fill=(190, 196, 204, 255), width=12), d.line((570, 612, 630, 612), fill=(190, 196, 204, 255), width=12)])
    pintar(t, R((760, 630, 960, 700), 6), (190, 196, 204), tex="metal", ao=0.2, contorno=2)                                  # escorredor
    for k in range(4):
        pintar(t, E((780 + k * 40, 580, 840 + k * 40, 690)), (236, 236, 240), ao=0.25, contorno=2)                         # pratos
    pintar(t, R((1100, 600, 1500, 700)), (230, 230, 226), tex="metal", ao=0.2, contorno=3)                                   # fogão
    for k in range(4):
        pintar(t, E((1130 + k * 92, 610, 1200 + k * 92, 640)), (40, 40, 44), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((1180, 520, 1320, 610), 10), (170, 60, 50), tex="metal", ao=0.3, contorno=3)                                  # panela
    pintar(t, R((1160, 512, 1340, 528), 6), (150, 50, 40), tex="metal", ao=0.1, contorno=2)
    # janela com cortininha e vasinho
    pintar(t, R((1600, 220, 1880, 520)), (14, 20, 44), cor2=(30, 36, 70), ao=0.0, contorno=0)
    pintar(t, R((1590, 210, 1890, 230)), (236, 232, 222), ao=0.1, contorno=2)
    pintar(t, R((1590, 520, 1890, 540)), (236, 232, 222), ao=0.1, contorno=2)
    pintar(t, R((1733, 220, 1747, 520)), (236, 232, 222), ao=0.0, contorno=2)
    pintar(t, R((1590, 210, 1890, 300)), (230, 120, 110), tex="tecido", seed=5, ao=0.2, contorno=2)                         # bandô
    planta(t, 1680, 520, 110, vaso=(200, 120, 70), seed=6)
    # relógio de parede e calendário
    pintar(t, E((1500, 90, 1600, 190)), (240, 236, 226), ao=0.25, contorno=3)
    linhas(t, lambda d: [d.line((1550, 140, 1550, 106), fill=LINE + (255,), width=5), d.line((1550, 140, 1576, 148), fill=LINE + (255,), width=5)])
    pintar(t, R((1940, 120, 2040, 250)), (246, 244, 236), tex="papel", ao=0.2, contorno=2)
    pintar(t, R((1940, 120, 2040, 160)), (200, 50, 50), ao=0.1, contorno=2)
    # geladeira (com ímãs e desenho de criança), à direita
    gx0, gy0, gx1 = 1960, 280, 2260
    sombra(t, R((gx0, gy0, gx1, piso)), 14, 10, 18, 0.45)
    pintar(t, R((gx0, gy0, gx1, piso), 24), (232, 232, 230), tex="metal", grad=(1.05, 0.85), lado=-0.6, ao=0.3, contorno=3)
    linhas(t, lambda d: d.line((gx0 + 4, gy0 + 250, gx1 - 4, gy0 + 250), fill=LINE + (255,), width=4))
    pintar(t, R((gx1 - 44, gy0 + 60, gx1 - 30, gy0 + 200), 6), (180, 180, 186), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((gx0 + 60, gy0 + 300, gx0 + 190, gy0 + 420)), (250, 250, 246), tex="papel", ao=0.1, contorno=2)
    linhas(t, lambda d: [d.ellipse((gx0 + 90, gy0 + 320, gx0 + 130, gy0 + 360), outline=(240, 180, 40, 255), width=4),
                         d.line((gx0 + 80, gy0 + 400, gx0 + 170, gy0 + 400), fill=(60, 160, 60, 255), width=5),
                         d.line((gx0 + 150, gy0 + 340, gx0 + 150, gy0 + 398), fill=(160, 90, 40, 255), width=5)])
    for x, y, cor in ((gx0 + 220, gy0 + 120, (220, 60, 60)), (gx0 + 70, gy0 + 90, (60, 140, 220)), (gx0 + 230, gy0 + 330, (250, 200, 40))):
        pintar(t, E((x, y, x + 30, y + 30)), cor, ao=0.2, contorno=2)
    luz(t, 1740, 380, 180, (40, 60, 120), 0.4)
    noite(t, 0.24)
    luz(t, 1740, 380, 200, (40, 60, 120), 0.35, ry=200)
    grao(t, 4, 91)
    vinheta(t, 0.45)
    t.salvar(os.path.join(OUT, "cozinha_escura.png"))
    print("ok cozinha_escura")
    # camada: o balcão na frente, com a gaveta das coisas de emergência
    c = Camada()
    bx0, bx1, btop, bbase = B.CZ_BALCAO
    tampo = [(bx0 + 50, btop - 40), (bx1 - 50, btop - 40), (bx1, btop + 20), (bx0, btop + 20)]
    pintar(c.t, c.m(P(tampo)), (96, 96, 100), tex="metal", seed=3, grad=(0.95, 1.1), ao=0.15, contorno=3)
    pintar(c.t, c.m(R((bx0, btop + 20, bx1, btop + 50))), (80, 80, 86), tex="metal", ao=0.1, contorno=3)
    pintar(c.t, c.m(R((bx0 + 20, btop + 50, bx1 - 20, bbase))), (196, 176, 138), tex="madeira_v", seed=21, grad=(1.0, 0.75), ao=0.3, contorno=3)
    gx0, gy0, gx1, gy1 = B.CZ_GAVETA
    for k, (a0, a1) in enumerate(((bx0 + 50, gx0 - 30), (gx0, gx1), (gx1 + 30, bx1 - 50))):
        pintar(c.t, c.m(R((a0, gy0, a1, gy1), 6)), (210, 190, 150), tex="madeira", seed=30 + k, ao=0.35, contorno=3)
        pintar(c.t, c.m(R(((a0 + a1) / 2 - 40, gy0 + 30, (a0 + a1) / 2 + 40, gy0 + 44), 6)), (190, 190, 196), tex="metal", ao=0.1, contorno=2)
        pintar(c.t, c.m(R((a0, gy1 + 24, a1, bbase - 30), 6)), (204, 184, 146), tex="madeira_v", seed=40 + k, ao=0.35, contorno=3)
    # fruteira em cima do balcão
    pintar(c.t, c.m(E((bx1 - 360, btop - 70, bx1 - 160, btop - 10))), (200, 160, 90), tex="tecido", seed=2, ao=0.3, contorno=3)
    for k, cor in enumerate(((230, 200, 50), (220, 70, 50), (240, 150, 40))):
        pintar(c.t, c.m(E((bx1 - 340 + k * 50, btop - 110, bx1 - 280 + k * 50, btop - 54))), cor, ao=0.3, contorno=2)
    c.salvar("cz_balcao", lambda tt: noite(tt, 0.24))


# ================================================================== PORTÃO (o quintal por dentro, à noite)
def portao():
    t = Tela(W, H, (20, 24, 40))
    px0, px1, ptop, pbase = B.PO_PORTAO
    pintar(t, R((0, 0, W, 520)), (16, 22, 50), cor2=(40, 46, 84), ao=0.0, contorno=0)                                         # céu
    linhas(t, lambda d: [d.ellipse((x, y, x + 3, y + 3), fill=(230, 230, 255, 200)) for x, y in
                         ((100, 60), (380, 120), (620, 40), (900, 90), (1500, 70), (1700, 140), (2000, 50), (2200, 110))])
    pintar(t, E((1880, 70, 1990, 180)), (240, 236, 210), ao=0.0, contorno=0)                                                    # lua
    luz(t, 1935, 125, 120, (120, 130, 170), 0.5)
    # casas do outro lado da rua (a do meio é a do Seu Gerson: muro amarelo, orquídeas penduradas)
    gx, gy = B.PO_CASA_G
    for (hx0, hx1, ht, cor) in ((-40, 560, 260, (150, 150, 160)), (1820, 2360, 230, (170, 140, 130))):
        pintar(t, P([(hx0, ht + 90), ((hx0 + hx1) / 2, ht - 20), (hx1, ht + 90)]), (90, 50, 40), tex="reboco", ao=0.2, contorno=2)
        pintar(t, R((hx0 + 20, ht + 90, hx1 - 20, 640)), cor, tex="reboco", seed=hx0 + 100, ao=0.2, contorno=2)
        for jx in range(hx0 + 80, hx1 - 100, 180):
            pintar(t, R((jx, ht + 150, jx + 90, ht + 250)), (26, 30, 40), ao=0.2, contorno=2)
    pintar(t, P([(gx - 420, 260), (gx, 120), (gx + 420, 260)]), (140, 70, 50), tex="reboco", seed=1, ao=0.2, contorno=3)       # telhado do Gerson
    pintar(t, R((gx - 380, 260, gx + 380, 560)), (226, 216, 196), tex="reboco", seed=2, ao=0.2, contorno=3)
    for jx in (gx - 300, gx + 150):
        pintar(t, R((jx, 310, jx + 150, 450)), (30, 34, 46), ao=0.2, contorno=3)                                                # janelas escuras
        linhas(t, lambda d, jx=jx: [d.line((jx + 75, 310, jx + 75, 450), fill=(60, 60, 70, 255), width=5)])
    pintar(t, R((gx - 70, 330, gx + 70, 560)), (110, 70, 44), tex="madeira_v", ao=0.3, contorno=3)                              # porta dele
    pintar(t, R((-20, 520, W + 20, 700)), (238, 196, 60), tex="reboco", seed=3, grad=(1.0, 0.85), ao=0.1, contorno=3)          # MURO AMARELO
    pintar(t, R((gx - 120, 500, gx + 120, 700)), (70, 70, 76), tex="metal", ao=0.2, contorno=3)                                 # portão dele
    linhas(t, lambda d: [d.line((x, 504, x, 696), fill=(40, 40, 44, 255), width=5) for x in range(gx - 100, gx + 120, 30)])
    for ox in (gx - 300, gx + 220):                                                                                              # orquídeas no muro
        pintar(t, R((ox, 470, ox + 60, 520)), (150, 100, 60), tex="madeira", ao=0.2, contorno=2)
        for k in range(5):
            pintar(t, E((ox - 10 + k * 18, 440 - (k % 2) * 18, ox + 18 + k * 18, 468 - (k % 2) * 18)), (200, 120, 200), ao=0.2, contorno=2)
    pintar(t, R((1640, 160, 1660, 700)), (80, 80, 86), tex="metal", ao=0.0, contorno=2)                                         # poste apagado
    pintar(t, P([(1650, 160), (1760, 150), (1760, 170), (1650, 176)]), (80, 80, 86), ao=0.0, contorno=2)
    linhas(t, lambda d: [d.line((0, 230 + k * 14, W, 250 + k * 14), fill=(20, 20, 24, 220), width=3) for k in range(3)])         # fios
    pintar(t, R((-20, 700, W + 20, 860)), (60, 60, 66), tex="reboco", seed=4, escala=0.4, ao=0.0, contorno=0)                   # rua
    linhas(t, lambda d: [d.line((x, 780, x + 120, 780), fill=(220, 220, 200, 200), width=6) for x in range(0, W, 260)])
    pintar(t, R((-20, 860, W + 20, 960)), (150, 146, 140), tex="reboco", seed=5, escala=0.3, ao=0.0, contorno=2)                # calçada
    # o SEU muro e o portão (por dentro)
    pintar(t, R((-20, 540, px0, pbase)), (200, 196, 186), tex="reboco", seed=6, grad=(1.0, 0.85), ao=0.2, contorno=3)
    pintar(t, R((px1, 540, W + 20, pbase)), (200, 196, 186), tex="reboco", seed=7, grad=(1.0, 0.85), ao=0.2, contorno=3)
    pintar(t, R((-20, 520, px0, 546)), (170, 166, 158), ao=0.1, contorno=2)
    pintar(t, R((px1, 520, W + 20, 546)), (170, 166, 158), ao=0.1, contorno=2)
    for x in (px0 - 40, px1):
        pintar(t, R((x, ptop - 30, x + 40, pbase)), (186, 180, 170), tex="reboco", seed=x, ao=0.3, contorno=3)                  # pilares
    # quintal (lajota), vasos, a porta da casa à esquerda
    pintar(t, R((-20, pbase, W + 20, H)), (150, 120, 100), tex="reboco", seed=8, escala=0.4, grad=(0.85, 1.05), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.line((x, pbase, x + (x - W / 2) * 0.7, H), fill=(110, 86, 70, 160), width=3) for x in range(-600, W + 600, 150)]
           + [d.line((0, y, W, y), fill=(110, 86, 70, 140), width=3) for y in (pbase + 90, pbase + 210)])
    pintar(t, R((-40, 200, 210, H)), (190, 186, 176), tex="reboco", seed=9, ao=0.3, contorno=3)                                # parede da casa (esq.)
    pintar(t, R((40, 560, 200, 1150)), (130, 86, 52), tex="madeira_v", ao=0.3, contorno=3)                                    # porta da casa
    planta(t, 2000, pbase + 40, 260, seed=11)
    planta(t, 380, pbase + 30, 200, vaso=(150, 80, 60), seed=12)
    noite(t, 0.34, (0.7, 0.85, 1.25))
    luz(t, 1935, 125, 140, (90, 100, 140), 0.4)
    luz(t, 1200, 1150, 900, (30, 40, 80), 0.25, ry=200)
    grao(t, 4, 101)
    vinheta(t, 0.4)
    t.salvar(os.path.join(OUT, "portao.png"))
    print("ok portao")
    # camada: a grade do portão (por cima de quem está do lado de fora) com o cadeado
    c = Camada()
    pintar(c.t, c.m(R((px0, ptop, px1, ptop + 24))), (60, 62, 68), tex="metal", ao=0.1, contorno=3)
    pintar(c.t, c.m(R((px0, pbase - 30, px1, pbase))), (60, 62, 68), tex="metal", ao=0.1, contorno=3)
    pintar(c.t, c.m(R((px0, 700, px1, 720))), (60, 62, 68), tex="metal", ao=0.1, contorno=3)
    pintar(c.t, c.m(R(((px0 + px1) / 2 - 8, ptop, (px0 + px1) / 2 + 8, pbase))), (56, 58, 64), tex="metal", ao=0.1, contorno=3)
    for x in range(px0 + 30, px1 - 10, 46):
        pintar(c.t, c.m(R((x - 6, ptop + 10, x + 6, pbase - 10))), (64, 66, 72), tex="metal", lado=-0.5, ao=0.1, contorno=2)
        pintar(c.t, c.m(P([(x - 10, ptop + 12), (x, ptop - 26), (x + 10, ptop + 12)])), (64, 66, 72), ao=0.1, contorno=2)       # lanças
    kx, ky = B.PO_CADEADO
    pintar(c.t, c.m(R((kx - 60, ky - 14, kx + 60, ky + 14))), (90, 92, 98), tex="metal", ao=0.1, contorno=2)                    # trinco
    c.salvar("po_grade", lambda tt: noite(tt, 0.4, (0.7, 0.85, 1.25)))


# ================================================================== QUARTO DA MÃE (escuro)
def quarto_mae():
    t = Tela(W, H, (40, 40, 50))
    piso = B.QM_PISO
    pintar(t, R((0, 0, W, 56)), (220, 214, 204), tex="reboco", ao=0.0, contorno=0)
    pintar(t, R((0, 56, W, piso)), (214, 176, 170), tex="reboco", seed=4, grad=(0.98, 0.84), ao=0.0, contorno=0)
    pintar(t, R((0, piso - 34, W, piso)), (236, 230, 218), tex="madeira", ao=0.2, contorno=2)
    piso_taco(t, piso, seed=7)
    # guarda-roupa à esquerda
    sombra(t, R((120, 180, 620, piso)), 14, 10, 18, 0.45)
    pintar(t, R((120, 180, 620, piso)), (170, 130, 90), tex="madeira_v", seed=1, grad=(1.05, 0.8), ao=0.3, contorno=3)
    for k in range(3):
        pintar(t, R((140 + k * 160, 200, 290 + k * 160, piso - 140), 6), (180, 140, 98), tex="madeira_v", seed=2 + k, ao=0.35, contorno=2)
        pintar(t, R((270 + k * 160, 560, 280 + k * 160, 640)), (200, 190, 160), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((140, piso - 120, 600, piso - 20), 6), (160, 120, 84), tex="madeira", seed=6, ao=0.35, contorno=2)
    # o uniforme branco dela pendurado no puxador
    pintar(t, P([(520, 420), (600, 420), (630, 820), (490, 820)]), (236, 240, 244), tex="tecido", seed=7, ao=0.3, contorno=2)
    linhas(t, lambda d: [d.line((560, 380, 560, 420), fill=(60, 60, 66, 255), width=4), d.arc((540, 360, 580, 400), 180, 360, fill=(60, 60, 66, 255), width=4)])
    # cama de casal com cabeceira, colcha, travesseiros; crucifixo e quadro em cima
    pintar(t, R((1030, 400, 1044, 500)), (120, 84, 50), tex="madeira", ao=0.1, contorno=2)
    pintar(t, R((1004, 424, 1070, 438)), (120, 84, 50), tex="madeira", ao=0.1, contorno=2)
    sombra(t, R((760, 560, 1320, 980)), 16, 12, 18, 0.45)
    pintar(t, R((760, 520, 1320, 760), 30), (110, 70, 44), tex="madeira_v", seed=10, grad=(1.05, 0.8), ao=0.3, contorno=3)       # cabeceira
    pintar(t, R((740, 740, 1340, 900), 16), (240, 236, 226), tex="tecido", seed=11, ao=0.25, contorno=3)
    pintar(t, P([(720, 800), (1360, 800), (1400, 1000), (680, 1000)]), (120, 70, 110), tex="tecido", seed=12, grad=(1.1, 0.85), ao=0.3, contorno=3)  # colcha
    linhas(t, lambda d: [d.line((700 + k * 60, 820, 690 + k * 64, 996), fill=(90, 50, 84, 140), width=4) for k in range(12)])
    for x0 in (800, 1070):
        pintar(t, R((x0, 690, x0 + 230, 790), 34), (246, 244, 238), tex="tecido", seed=x0, ao=0.35, contorno=3)
    # criado-mudo com abajur e porta-retrato
    pintar(t, R((1380, 790, 1520, piso)), (150, 104, 66), tex="madeira", seed=13, ao=0.3, contorno=3)
    pintar(t, R((1400, 680, 1440, 790)), (200, 190, 170), tex="metal", ao=0.2, contorno=2)
    pintar(t, P([(1380, 620), (1460, 620), (1490, 690), (1350, 690)]), (230, 210, 170), tex="tecido", ao=0.2, contorno=2)
    pintar(t, R((1460, 720, 1510, 790)), (200, 190, 170), tex="papel", ao=0.3, contorno=2)
    # JANELA FECHADA com o trinco passado, cortina parada
    x0, y0, x1, y1 = B.QM_JANELA
    pintar(t, R((x0, y0, x1, y1)), (18, 24, 50), cor2=(34, 40, 76), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.ellipse((x, y, x + 3, y + 3), fill=(230, 230, 255, 190)) for x, y in ((1600, 260), (1700, 320), (1850, 280), (1900, 400))])
    pintar(t, R((x0 - 18, y0 - 18, x1 + 18, y0)), (236, 232, 222), tex="madeira", ao=0.1, contorno=2)
    pintar(t, R((x0 - 18, y1, x1 + 18, y1 + 22)), (236, 232, 222), tex="madeira", ao=0.1, contorno=2)
    pintar(t, R(((x0 + x1) / 2 - 8, y0, (x0 + x1) / 2 + 8, y1)), (236, 232, 222), ao=0.0, contorno=2)
    pintar(t, R((x0, (y0 + y1) / 2 - 6, x1, (y0 + y1) / 2 + 6)), (236, 232, 222), ao=0.0, contorno=2)
    pintar(t, R(((x0 + x1) / 2 - 40, (y0 + y1) / 2 + 20, (x0 + x1) / 2 + 40, (y0 + y1) / 2 + 40), 4), (200, 170, 80), tex="metal", ao=0.1, contorno=2)  # trinco
    for cx0, cx1 in ((x0 - 120, x0 + 40), (x1 - 40, x1 + 120)):
        pintar(t, R((cx0, y0 - 40, cx1, y1 + 200)), (226, 216, 236), tex="tecido", seed=cx0, grad=(1.05, 0.85), ao=0.25, contorno=2)
        linhas(t, lambda d, cx0=cx0, cx1=cx1: [d.line((x, y0 - 36, x + 6, y1 + 196), fill=(170, 160, 190, 120), width=5) for x in range(cx0 + 16, cx1 - 8, 26)], blur=2)
    pintar(t, R((x0 - 140, y0 - 56, x1 + 140, y0 - 40)), (90, 76, 60), tex="metal", ao=0.0, contorno=2)
    pintar(t, E((1720, 1080, 2140, 1260)), (190, 150, 170), tex="tapete", seed=3, ao=0.2, contorno=2)
    noite(t, 0.22)
    luz(t, (x0 + x1) / 2, (y0 + y1) / 2, 260, (40, 60, 120), 0.45, ry=300)
    luz(t, (x0 + x1) / 2 - 200, piso + 120, 380, (30, 44, 90), 0.3, ry=80)
    grao(t, 4, 111)
    vinheta(t, 0.45)
    t.salvar(os.path.join(OUT, "quarto_mae.png"))
    print("ok quarto_mae")


# ================================================================== BANHEIRO (por dentro, olhando pra porta)
def _banheiro(aberta):
    t = Tela(W, H, (40, 40, 44))
    piso = B.BA_PISO
    pintar(t, R((0, 0, W, 50)), (220, 220, 214), tex="reboco", ao=0.0, contorno=0)
    pintar(t, R((0, 50, W, piso)), (206, 222, 222), grad=(1.0, 0.9), ao=0.0, contorno=0)                                      # azulejo
    linhas(t, lambda d: [d.line((x, 50, x, piso), fill=(160, 180, 180, 220), width=2) for x in range(0, W, 70)]
           + [d.line((0, y, W, y), fill=(160, 180, 180, 220), width=2) for y in range(50, piso, 70)])
    pintar(t, R((0, 470, W, 500)), (60, 110, 130), ao=0.0, contorno=2)                                                         # faixa
    pintar(t, R((0, piso, W, H)), (130, 140, 146), tex="reboco", seed=4, escala=0.3, grad=(0.85, 1.05), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.line((x, piso, x + (x - W / 2) * 0.6, H), fill=(100, 110, 116, 200), width=3) for x in range(-400, W + 400, 120)]
           + [d.line((0, y, W, y), fill=(100, 110, 116, 180), width=3) for y in (piso + 70, piso + 170)])
    # pia com espelho à esquerda
    pintar(t, R((220, 200, 620, 560), 16), (150, 170, 190), cor2=(90, 110, 130), tex="metal", ao=0.3, contorno=4)              # espelho
    linhas(t, lambda d: d.line((260, 240, 360, 300), fill=(220, 236, 250, 120), width=10))
    pintar(t, R((200, 640, 640, 700), 12), (240, 240, 236), ao=0.3, contorno=3)                                                # pia
    pintar(t, R((380, 700, 460, piso - 10)), (236, 236, 232), ao=0.3, contorno=3)                                              # coluna
    linhas(t, lambda d: [d.line((420, 640, 420, 590), fill=(190, 196, 204, 255), width=12), d.line((420, 592, 470, 592), fill=(190, 196, 204, 255), width=10)])
    pintar(t, R((520, 600, 560, 640), 6), (60, 160, 120), ao=0.2, contorno=2)                                                  # sabonete
    # toalha pendurada
    pintar(t, R((660, 300, 840, 320)), (190, 190, 196), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((680, 316, 820, 640)), (240, 160, 70), tex="tecido", seed=5, grad=(1.05, 0.85), ao=0.3, contorno=2)
    # vaso sanitário e box à direita, basculante lá no alto
    pintar(t, R((1500, 760, 1660, 940), 20), (240, 240, 236), ao=0.3, contorno=3)
    pintar(t, E((1460, 880, 1700, 980)), (236, 236, 232), ao=0.3, contorno=3)
    pintar(t, R((1530, 960, 1640, piso)), (232, 232, 228), ao=0.3, contorno=3)
    pintar(t, R((1760, 120, 2280, 140)), (180, 180, 186), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((1780, 140, 2260, piso - 20)), (170, 200, 220), tex="tecido", seed=6, grad=(1.05, 0.8), ao=0.3, contorno=2)   # cortina do box
    linhas(t, lambda d: [d.line((x, 144, x + 4, piso - 24), fill=(120, 150, 170, 160), width=5) for x in range(1800, 2260, 34)])
    bx0, by0, bx1, by1 = B.BA_BASCULANTE
    pintar(t, R((bx0 - 12, by0 - 12, bx1 + 12, by1 + 12)), (220, 220, 214), ao=0.2, contorno=3)
    pintar(t, R((bx0, by0, bx1, by1)), (40, 50, 80), cor2=(60, 70, 100), ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((bx0, y, bx1, y), fill=(200, 200, 200, 255), width=5) for y in range(by0 + 30, by1, 32)])
    # A PORTA (de frente), batente, maçaneta, chave na fechadura, a fresta embaixo
    x0, y0, x1, y1 = B.BA_PORTA
    pintar(t, R((x0 - 30, y0 - 30, x1 + 30, piso)), (236, 232, 222), tex="madeira_v", ao=0.2, contorno=3)
    if aberta:                                    # aberta: o corredor PRETO lá fora, a folha aberta pra dentro (à esquerda)
        pintar(t, R((x0, y0, x1, piso)), (8, 8, 12), cor2=(16, 16, 22), ao=0.0, contorno=2)
        luz(t, (x0 + x1) / 2, (y0 + y1) / 2 + 100, 160, (30, 40, 70), 0.3, ry=300)
        folha = [(x0, y0), (x0 - 240, y0 - 60), (x0 - 240, piso + 50), (x0, piso)]
        sombra(t, P(folha), 10, 10, 14, 0.4)
        pintar(t, P(folha), (230, 226, 216), tex="madeira_v", seed=8, grad=(1.05, 0.85), lado=-0.6, ao=0.3, contorno=3)
    else:
        sombra(t, R((x0, y0, x1, y1)), 0, 0, 12, 0.35)
        pintar(t, R((x0, y0, x1, y1)), (232, 228, 218), tex="madeira_v", seed=8, grad=(1.05, 0.86), ao=0.25, contorno=3)
        for (ax0, ay0, ax1, ay1) in ((x0 + 40, y0 + 40, x1 - 40, y0 + 330), (x0 + 40, y0 + 390, x1 - 40, y1 - 50)):
            pintar(t, R((ax0, ay0, ax1, ay1)), (222, 218, 206), tex="madeira_v", seed=ax0 + ay0, ao=0.4, contorno=2)
        pintar(t, R((x0, y1, x1, piso)), (6, 6, 10), ao=0.0, contorno=0)                                                    # a fresta escura
        kx, ky = B.BA_CHAVE
        pintar(t, R((kx - 20, ky - 92, kx + 18, ky + 36), 8), (196, 196, 200), tex="metal", ao=0.2, contorno=2)              # espelho da fechadura
        pintar(t, E((kx - 8, ky - 6, kx + 8, ky + 10)), (30, 30, 34), ao=0.0, contorno=0)                                     # buraco (a chave é animada)
    noite(t, 0.22, (0.8, 0.9, 1.15))
    luz(t, (bx0 + bx1) / 2, (by0 + by1) / 2, 160, (40, 56, 110), 0.5, ry=90)
    grao(t, 4, 121)
    vinheta(t, 0.5)
    nome = "banheiro_aberta" if aberta else "banheiro"
    t.salvar(os.path.join(OUT, nome + ".png"))
    print("ok", nome)


def banheiro():
    _banheiro(False)
    _banheiro(True)


# ================================================================== PORTA DO BANHEIRO (vista do corredor, escuro)
def porta_banheiro():
    t = Tela(W, H, (30, 30, 34))
    piso = B.PB_PISO
    pintar(t, R((0, 0, W, 50)), (214, 210, 200), tex="reboco", ao=0.0, contorno=0)
    pintar(t, R((0, 50, W, piso)), (176, 150, 120), tex="papel_parede", seed=2, grad=(1.0, 0.86), ao=0.0, contorno=0)
    pintar(t, R((0, 760, W, piso)), (140, 100, 66), tex="madeira_v", seed=7, grad=(1.0, 0.8), ao=0.0, contorno=2)              # lambri
    pintar(t, R((0, piso, W, H)), (128, 90, 62), tex="madeira", seed=4, escala=1.6, grad=(0.6, 1.05), ao=0.0, contorno=2)
    linhas(t, lambda d: [d.line((x, piso, x + (x - W / 2) * 0.6, H), fill=(96, 66, 44, 160), width=3) for x in range(-400, W + 400, 140)])
    pintar(t, P([(760, H), (900, piso + 4), (1420, piso + 4), (1560, H)]), (130, 50, 50), tex="tapete", seed=5, ao=0.15, contorno=2)   # passadeira
    quadro(t, (360, 300, 620, 520), conteudo="paisagem", seed=3)
    quadro(t, (1700, 320, 1900, 540), conteudo="foto", seed=4)
    x0, y0, x1, y1 = B.PB_PORTA
    pintar(t, R((x0 - 30, y0 - 30, x1 + 30, piso)), (236, 232, 222), tex="madeira_v", ao=0.2, contorno=3)
    sombra(t, R((x0, y0, x1, y1)), 0, 0, 12, 0.35)
    pintar(t, R((x0, y0, x1, y1)), (232, 228, 218), tex="madeira_v", seed=8, grad=(1.05, 0.86), ao=0.25, contorno=3)
    for (ax0, ay0, ax1, ay1) in ((x0 + 40, y0 + 40, x1 - 40, y0 + 330), (x0 + 40, y0 + 390, x1 - 40, y1 - 50)):
        pintar(t, R((ax0, ay0, ax1, ay1)), (222, 218, 206), tex="madeira_v", seed=ax0 + ay0, ao=0.4, contorno=2)
    pintar(t, R((x0, y1, x1, piso)), (4, 4, 8), ao=0.0, contorno=0)                                                          # fresta embaixo
    pintar(t, E((x0 + 30, 640, x0 + 70, 680)), (200, 190, 160), tex="metal", ao=0.2, contorno=2)                              # maçaneta (lado de fora)
    noite(t, 0.2, (0.8, 0.9, 1.15))
    grao(t, 4, 131)
    vinheta(t, 0.55)
    t.salvar(os.path.join(OUT, "porta_banheiro.png"))
    print("ok porta_banheiro")


# ================================================================== CAPELA (velório, de dia)
def capela():
    t = Tela(W, H, (200, 196, 186))
    piso = B.CP_PISO
    pintar(t, R((0, 0, W, 80)), (150, 110, 70), tex="madeira", seed=1, ao=0.0, contorno=2)                                   # forro de madeira
    pintar(t, R((0, 80, W, piso)), (236, 232, 222), tex="reboco", seed=2, grad=(1.0, 0.88), ao=0.0, contorno=0)
    pintar(t, R((0, piso - 40, W, piso)), (170, 150, 120), tex="madeira", ao=0.2, contorno=2)
    pintar(t, R((0, piso, W, H)), (190, 180, 166), tex="reboco", seed=3, escala=0.4, grad=(0.9, 1.05), ao=0.0, contorno=0)  # piso
    linhas(t, lambda d: [d.line((x, piso, x + (x - W / 2) * 0.6, H), fill=(160, 150, 136, 160), width=3) for x in range(-400, W + 400, 160)])
    # janelões com luz do dia
    for jx in (180, 1880):
        pintar(t, R((jx, 180, jx + 240, 620), 120), (200, 226, 246), cor2=(236, 240, 236), ao=0.1, contorno=3)
        linhas(t, lambda d, jx=jx: [d.line((jx + 120, 190, jx + 120, 620), fill=(150, 140, 120, 255), width=8),
                                     d.line((jx, 400, jx + 240, 400), fill=(150, 140, 120, 255), width=8)])
        luz(t, jx + 120, 400, 260, (255, 240, 200), 0.3)
    # crucifixo grande no fundo
    pintar(t, R((1145, 150, 1175, 520)), (130, 90, 56), tex="madeira", ao=0.2, contorno=3)
    pintar(t, R((1060, 230, 1260, 260)), (130, 90, 56), tex="madeira", ao=0.2, contorno=3)
    # castiçais altos com velas acesas, dos dois lados
    cx0, cx1, ctop, cbase = B.CP_CAIXAO
    for x in (cx0 - 150, cx1 + 130):
        pintar(t, R((x, 560, x + 20, piso)), (200, 170, 90), tex="metal", ao=0.2, contorno=2)
        pintar(t, E((x - 40, piso - 20, x + 60, piso + 10)), (200, 170, 90), tex="metal", ao=0.2, contorno=2)
        pintar(t, R((x - 4, 470, x + 24, 560)), (246, 240, 226), ao=0.2, contorno=2)
        pintar(t, E((x, 436, x + 20, 472)), (255, 200, 80), ao=0.0, contorno=0)
        luz(t, x + 10, 450, 60, (255, 200, 120), 0.6)
    # coroas de flores com faixa
    for x, txt in ((520, "SAUDADES"), (1680, "DA FAMÍLIA")):
        pintar(t, E((x - 150, 500, x + 150, 800)), (70, 130, 70), tex="tecido", seed=x, ao=0.3, contorno=3)
        pintar(t, E((x - 90, 560, x + 90, 740)), (236, 232, 222), tex="reboco", ao=0.2, contorno=2)
        for k in range(14):
            a = k / 14 * 2 * math.pi
            fx_, fy_ = x + math.cos(a) * 120, 650 + math.sin(a) * 120
            pintar(t, E((fx_ - 22, fy_ - 22, fx_ + 22, fy_ + 22)), ((240, 240, 240), (230, 200, 60), (200, 80, 120))[k % 3], ao=0.2, contorno=2)
        pintar(t, P([(x - 40, 760), (x + 40, 760), (x + 60, 980), (x - 60, 980)]), (120, 50, 120), tex="tecido", ao=0.2, contorno=2)
        linhas(t, lambda d, x=x, txt=txt: d.text((x, 870), txt, font=font("Bold", 22), fill=(240, 230, 180, 255), anchor="mm"))
        pintar(t, R((x - 10, 800, x + 10, piso)), (90, 70, 50), ao=0.1, contorno=2)
    # cavaletes e caixão, cercado pelas orquídeas da dona Lourdes, a lanterninha de manivela em cima
    sombra(t, R((cx0, ctop, cx1, cbase)), 12, 14, 16, 0.45)
    pintar(t, P([(cx0 - 20, ctop + 30), (cx1 + 20, ctop + 30), (cx1 + 70, piso + 6), (cx0 - 70, piso + 6)]), (236, 232, 224), tex="tecido", seed=9, grad=(1.05, 0.85), ao=0.25, contorno=3)  # eça com pano até o chão
    linhas(t, lambda d: [d.line((cx0 - 10 + k * 60, ctop + 34, cx0 - 60 + k * 68, piso), fill=(196, 190, 180, 170), width=4) for k in range(13)])
    corpo = [(cx0, ctop + 10), (cx1, ctop + 10), (cx1 - 30, cbase), (cx0 + 30, cbase)]
    pintar(t, P(corpo), (120, 76, 44), tex="madeira", seed=5, grad=(1.05, 0.8), ao=0.3, contorno=3)
    tampa = [(cx0 + 30, ctop - 50), (cx1 - 80, ctop - 50), (cx1 - 20, ctop - 20), (cx1, ctop + 10), (cx0, ctop + 10), (cx0 + 10, ctop - 26)]
    pintar(t, P(tampa), (150, 100, 60), tex="madeira", seed=4, grad=(1.1, 0.9), ao=0.2, contorno=3)
    pintar(t, P([(cx0 + 120, ctop - 40), (cx1 - 160, ctop - 40), (cx1 - 140, ctop - 18), (cx0 + 100, ctop - 18)]), (170, 120, 76), tex="madeira", ao=0.2, contorno=2)
    for x in (cx0 + 70, (cx0 + cx1) / 2 - 20, cx1 - 120):
        pintar(t, R((x, ctop + 40, x + 50, ctop + 64), 6), (210, 180, 90), tex="metal", ao=0.1, contorno=2)                   # alças
    for k, x in enumerate(list(range(cx0 - 330, cx0 - 40, 100)) + list(range(cx1 + 60, cx1 + 360, 100))):                    # orquídeas
        pintar(t, P([(x, piso - 90), (x + 70, piso - 90), (x + 60, piso), (x + 10, piso)]), (230, 226, 216), tex="reboco", seed=k, ao=0.3, contorno=2)
        linhas(t, lambda d, x=x: d.line((x + 35, piso - 90, x + 30 + (k % 2) * 20, piso - 260), fill=(60, 110, 60, 255), width=5))
        for j in range(4):
            fx_, fy_ = x + 30 + (k % 2) * 20 + (j % 2) * 26 - 10, piso - 250 + j * 30
            cor = ((200, 110, 200), (240, 240, 246), (230, 140, 210))[(k + j) % 3]
            pintar(t, E((fx_ - 22, fy_ - 16, fx_ + 22, fy_ + 16)), cor, ao=0.2, contorno=2)
            pintar(t, E((fx_ - 6, fy_ - 4, fx_ + 6, fy_ + 6)), (240, 220, 80), ao=0.0, contorno=0)
    lx, ly = (cx0 + cx1) / 2 + 60, ctop - 46                                                                                  # lanterna de manivela
    pintar(t, R((lx - 60, ly - 46, lx + 50, ly), 12), (230, 180, 40), tex="metal", ao=0.2, contorno=3)
    pintar(t, E((lx + 30, ly - 54, lx + 70, ly + 6)), (200, 200, 204), tex="metal", ao=0.2, contorno=3)
    linhas(t, lambda d: [d.line((lx - 40, ly - 46, lx - 60, ly - 76), fill=(60, 60, 64, 255), width=7), d.ellipse((lx - 70, ly - 86, lx - 50, ly - 66), fill=(200, 40, 40, 255))])
    escurecer(t, 0.95)
    luz(t, 1150, 700, 700, (255, 240, 210), 0.12, ry=400)
    grao(t, 3, 141)
    vinheta(t, 0.35)
    t.salvar(os.path.join(OUT, "capela.png"))
    print("ok capela")


# ================================================================== HOSPITAL (de onde a mãe liga, no plantão)
def hospital():
    t = Tela(W, H, (200, 220, 210))
    piso = 1050
    pintar(t, R((0, 0, W, 60)), (236, 240, 236), tex="reboco", ao=0.0, contorno=0)
    for x in range(200, W, 600):
        pintar(t, R((x, 12, x + 320, 46), 6), (250, 252, 250), ao=0.1, contorno=2)                                          # fluorescente
        luz(t, x + 160, 60, 300, (230, 250, 240), 0.2, ry=120)
    pintar(t, R((0, 60, W, piso)), (196, 222, 206), tex="reboco", seed=3, grad=(1.0, 0.88), ao=0.0, contorno=0)
    pintar(t, R((0, 620, W, piso)), (160, 196, 178), tex="reboco", seed=4, ao=0.0, contorno=2)
    pintar(t, R((0, 600, W, 624), 8), (220, 226, 230), tex="metal", ao=0.1, contorno=2)                                     # corrimão
    pintar(t, R((0, piso, W, H)), (200, 204, 200), tex="reboco", seed=5, escala=0.4, grad=(0.9, 1.05), ao=0.0, contorno=0)
    # balcão do posto de enfermagem com o telefone, placa
    pintar(t, R((900, 640, 1900, piso)), (236, 236, 232), tex="metal", grad=(1.05, 0.88), ao=0.3, contorno=3)
    pintar(t, R((880, 620, 1920, 650)), (120, 150, 170), tex="metal", ao=0.1, contorno=3)
    pintar(t, R((1100, 180, 1700, 290), 10), (40, 110, 140), ao=0.2, contorno=3)
    linhas(t, lambda d: d.text((1400, 235), "POSTO DE ENFERMAGEM", font=font("Bold", 40), fill=(255, 255, 255, 255), anchor="mm"))
    pintar(t, R((1620, 560, 1760, 620), 10), (236, 230, 210), ao=0.2, contorno=2)                                           # telefone do posto
    pintar(t, R((300, 300, 620, piso), 6), (210, 220, 226), tex="metal", ao=0.3, contorno=3)                                 # porta
    linhas(t, lambda d: d.text((460, 260), "UTI", font=font("Black", 50), fill=(200, 40, 40, 255), anchor="mm"))
    grao(t, 3, 151)
    vinheta(t, 0.3)
    t.salvar(os.path.join(OUT, "hospital.png"))
    print("ok hospital")


TODOS = (sala, cozinha, portao, quarto_mae, banheiro, porta_banheiro, capela, hospital)

if __name__ == "__main__":
    so = sys.argv[1:]
    for fn in TODOS:
        if not so or fn.__name__ in so:
            fn()
    nomes = ["sala_escura", "sala_dia", "cozinha_escura", "portao", "quarto_mae", "banheiro", "banheiro_aberta", "porta_banheiro", "capela", "hospital"]
    sheet = Image.new("RGB", (960 * 2, 540 * 5))
    for k, n in enumerate(nomes):
        p = os.path.join(OUT, n + ".png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGBA")
        for lay in {"sala_escura": ["sa_mesinha_escura"], "sala_dia": ["sa_mesinha_dia"], "cozinha_escura": ["cz_balcao"], "portao": ["po_grade"]}.get(n, []):
            im.alpha_composite(Image.open(os.path.join(OUT, lay + ".png")).convert("RGBA"))
        sheet.paste(im.convert("RGB").resize((960, 540)), (960 * (k % 2), 540 * (k // 2)))
    sheet.save(os.path.join(HERE, "build", "_bgs9b.jpg"), quality=86)
