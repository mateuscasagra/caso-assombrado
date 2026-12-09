# -*- coding: utf-8 -*-
"""Cenários do longo "Trinta e oito entraram no simulacro", desenhados 100% em código e em CAMADAS para o motor 2.5D
(nada de Figma ou imagem de IA). Plano dos bonecos 2304x1296; fundo 2688 de largura.
  patio / patio_sol  pátio da escola ao anoitecer (poste de sódio, luar, quadra escura ao fundo) e ao sol de fim de tarde
  portao             portão de ferro com o cadeado novo, portaria e alto-falante
  deposito           depósito de bolas (bolas em rede, colchonetes, cones, porta de ferro com visor)
  corredor           corredor da diretoria (mural de turmas, portas das salas, tubos de luz)
  diretoria          sala da diretoria (janela para o pátio, mesa com microfone, bandeira)
Camadas do plano dos bonecos (cantina, mesa) entram no visual.py como dict(layer=..., d25=...).
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar, rachaduras, poca,
                       sombra, vinheta)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
RAIZ = next(p for p in (HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE)))
            if os.path.exists(os.path.join(p, "brand", "fonts", "Poppins-Bold.ttf")) and os.path.exists(os.path.join(p, "automacao", "canal.py")))
FONTS = os.path.join(RAIZ, "brand", "fonts")
os.makedirs(OUT, exist_ok=True)
CURTO = config_ep.FORMATO == "short"
WW, H = (1296, 2304) if CURTO else (2304, 1296)     # plano dos bonecos
W = 1536 if CURTO else 2688                          # fundo mais largo (a câmera anda)
LINE = (22, 16, 14)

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




def txt(t, xy, s, f, cor=(240, 240, 240), anchor="mm", alpha=255):
    """texto no cenário (placas, cartazes) com a fonte Poppins"""
    linhas(t, lambda d: d.text(xy, s, font=f, fill=tuple(cor) + (alpha,), anchor=anchor))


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


def _copa(t, cx, cy, r, cor, seed, n=16, borda=None):
    """copa redonda de árvore feita de nuvens de folhas (cada uma com tom próprio); borda = luz do luar nas folhas de cima"""
    rng = np.random.default_rng(seed)
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d_ = r * math.sqrt(rng.uniform(0.05, 1.0))
        rr = r * rng.uniform(0.32, 0.55)
        x, y = cx + math.cos(a) * d_, cy + math.sin(a) * d_ * 0.8
        f = rng.uniform(0.82, 1.18)
        c = tuple(int(min(255, v * f)) for v in cor)
        pintar(t, E((x - rr, y - rr * 0.85, x + rr, y + rr * 0.85)), c, ao=0.0, contorno=0, var=0.1, grad=(1.1, 0.8))
    if borda:
        for k in range(n // 2):
            a = rng.uniform(-math.pi * 0.95, -math.pi * 0.05)
            x, y = cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * 0.7
            rr = r * 0.12
            pintar(t, E((x - rr, y - rr * 0.5, x + rr, y + rr * 0.5)), tuple(int(c*0.7) for c in borda), ao=0.0, contorno=0, var=0.2, grad=(1, 0.8))


# ================================================================== PÁTIO DA ESCOLA (noite azul com poste de sódio / sol de fim de tarde)
PISO = 700                       # base das paredes (onde começa o pátio)
CH_Y = 1210                      # pés de quem está bem perto da câmera
VP = (1344, 520)                 # ponto de fuga do piso
CHAO_PATIO = ((0, 1.7), (PISO, 1.7), (CH_Y, 1.0), (1296, 0.92))
POSTE = (2250, 1020)             # pé do poste de sódio (sprite)
ALTO_FALANTE = (640, 300)        # alto-falante da diretoria na fachada
PORTA_CORREDOR = (250, 520, 350, 700)   # porta da fachada que leva ao corredor da diretoria
QUADRA_X = 1380                  # a quadra coberta começa aqui


def prof(y, chao):
    """profundidade (d25) do chão na linha y, segundo o perfil 'chao' do cenário"""
    ys, ds = zip(*chao)
    return float(np.interp(y, ys, ds))


def altura(y, h0=640, y0=CH_Y, vpy=VP[1]):
    """altura de um adolescente com os pés na linha y (perspectiva do pátio)"""
    return h0 * (y - vpy) / (y0 - vpy)


def patio(modo="noite"):
    noite = modo == "noite"
    t = Tela(W, H, (30, 34, 50))
    # ---- céu
    if noite:                                                   # entardecer das 17:40: horizonte laranja, céu azul-escuro em cima, lua pálida, poucas estrelas
        pintar(t, R((0, 0, W, PISO)), (20, 30, 88), cor2=(238, 140, 98), grad=(1, 1), ao=0, contorno=0, var=0.05)
        luz(t, 420, 600, 1100, (255, 150, 80), 0.55, ry=210)
        luz(t, 2000, 620, 900, (255, 120, 90), 0.4, ry=170)
        luz(t, 1500, 120, 700, (60, 80, 170), 0.25, ry=260)
        rng = np.random.default_rng(5)
        linhas(t, lambda d: [d.ellipse((x, y, x + r, y + r), fill=(255, 255, 255, int(rng.integers(70, 190))))
                             for x, y, r in zip(rng.uniform(0, W, 22), rng.uniform(0, 170, 22), rng.uniform(1.5, 3.0, 22))])
        for (cx_, cy_, rx_, ry_, c_) in ((600, 250, 420, 20, (255, 170, 130)), (1700, 330, 520, 22, (255, 150, 120)), (2300, 210, 380, 16, (255, 190, 140))):
            luz(t, cx_, cy_, rx_, c_, 0.3, ry=ry_)                  # faixas de nuvem tingidas pelo sol que se pôs
        pintar(t, E((1560, 70, 1648, 158)), (250, 244, 222), ao=0.05, contorno=0, var=0.06)
        luz(t, 1604, 114, 120, (190, 200, 255), 0.5)
        luz(t, 1604, 114, 330, (110, 130, 230), 0.22)
    else:
        # pôr do sol (o sol está baixo, atrás da câmera, de frente para a fila): céu rosa-lilás em cima, laranja e ouro no horizonte
        pintar(t, R((0, 0, W, PISO)), (176, 104, 150), cor2=(255, 178, 96), grad=(1, 1), ao=0, contorno=0, var=0.05)
        luz(t, 1344, 560, 1500, (255, 160, 80), 0.55, ry=220)
        luz(t, 400, 120, 900, (220, 120, 170), 0.3, ry=200)
        luz(t, 2300, 100, 800, (240, 140, 120), 0.3, ry=180)
        for (cx_, cy_, rx_, ry_, c_) in ((500, 150, 460, 22, (255, 214, 170)), (1500, 250, 560, 24, (255, 200, 150)), (2350, 130, 420, 18, (255, 226, 180)),
                                         (1000, 60, 380, 14, (255, 190, 200))):
            luz(t, cx_, cy_, rx_, c_, 0.45, ry=ry_)                   # nuvens douradas e rosadas
    for k, (cx, cy, rx, ry) in enumerate(((700, 230, 380, 22), (1500, 300, 520, 26), (2200, 190, 360, 20), (300, 380, 300, 18))):
        luz(t, cx, cy, rx, (150, 110, 150) if noite else (255, 200, 150), 0.22 if noite else 0.3, ry=ry)
    # ---- árvores em camadas atrás do muro: longe (clara e azulada), meio (luar nas bordas), eucaliptos altos
    cors = (((60, 62, 112), 650, 250, 38), ((34, 40, 84), 665, 290, 28)) if noite else (((150, 134, 120), 650, 250, 38), ((92, 100, 72), 665, 290, 28))
    for k, (cor, base, alt, dente) in enumerate(cors):
        pintar(t, P(_silhueta(0, W, base, alt, 10 + k, dente)), cor, ao=0.0, contorno=0, var=0.1, grad=(1.15, 0.8))
        neblina(t, base - 90, base + 10, cor=(120, 110, 170) if noite else (255, 210, 160), k=0.3, seed=30 + k)
    for k, (x, hh) in enumerate(((1170, 560), (1980, 600), (2560, 540), (1560, 500))):
        pintar(t, P([(x - 9, 640), (x - 5, 640 - hh), (x + 5, 640 - hh), (x + 9, 640)]), (38, 34, 46) if noite else (80, 64, 50), ao=0.0, contorno=0, var=0.08)
        for j in range(5):
            _copa(t, x + (j % 2 - 0.5) * 70, 640 - hh + j * 55, 78, (26, 40, 66) if noite else (104, 120, 70), 50 + k * 7 + j, n=7,
                  borda=(110, 130, 190) if noite else (255, 220, 140))
    # ---- prédio da escola (esquerda): reboco sujo, calha, janelas gradeadas, porta com SAÍDA, cantina com toldo
    cor_p = (166, 156, 118) if noite else (226, 190, 128)
    pintar(t, R((0, 232, 1180, PISO)), cor_p, cor2=tuple(int(c * 0.78) for c in cor_p), tex="reboco", seed=2, escala=1.4, grad=(1.0, 0.86), ao=0.0, contorno=0, var=0.15, gasto=0.5)
    pintar(t, R((0, 612, 1180, PISO)), (88, 80, 70) if noite else (130, 104, 80), tex="reboco", seed=3, ao=0.0, contorno=0, var=0.14, gasto=0.5)
    pintar(t, R((0, 196, 1190, 240)), (116, 70, 58), tex="reboco", seed=4, ao=0.2, contorno=3, var=0.12)
    linhas(t, lambda d: [d.line((0, 242, 1190, 242), fill=(40, 30, 28, 200), width=5), d.line((0, 478, 1180, 478), fill=(70, 62, 50, 160), width=4)])
    for k in range(7):                                                           # janelas do 2º andar
        x0 = 60 + k * 160
        if 560 < x0 < 700:
            continue
        pintar(t, R((x0 - 8, 296, x0 + 118, 404)), (222, 216, 200), ao=0.2, contorno=3, var=0.08)
        acesa = k == 4
        if noite:
            pintar(t, R((x0, 304, x0 + 110, 396)), (255, 214, 130) if acesa else (30, 44, 80), cor2=(255, 238, 180) if acesa else (70, 80, 120), ao=0.0, contorno=2, var=0.05)
        else:                                                                    # vidro refletindo o sol baixo
            pintar(t, R((x0, 304, x0 + 110, 396)), (255, 196, 120), cor2=(150, 96, 110), ao=0.0, contorno=2, var=0.08)
        linhas(t, lambda d, x0=x0: [d.line((x0 + 55, 304, x0 + 55, 396), fill=(226, 220, 204, 255), width=5), d.line((x0, 350, x0 + 110, 350), fill=(226, 220, 204, 255), width=5)]
               + [d.line((x0 + q, 304, x0 + q, 396), fill=(30, 28, 30, 255), width=3) for q in range(14, 110, 24)])
        if acesa and noite:
            luz(t, x0 + 55, 350, 120, (255, 200, 110), 0.5)
    for x0 in (470, 1010):                                                       # janelas do térreo
        pintar(t, R((x0 - 6, 524, x0 + 164, 606)), (214, 208, 192), ao=0.2, contorno=3)
        pintar(t, R((x0, 530, x0 + 158, 600)), (26, 38, 70), cor2=(60, 70, 108), ao=0.0, contorno=2)
        linhas(t, lambda d, x0=x0: [d.line((x0 + q, 530, x0 + q, 600), fill=(24, 22, 26, 255), width=3) for q in range(20, 158, 28)])
    px0, py0, px1, _ = PORTA_CORREDOR                                            # porta de ferro verde + SAÍDA
    pintar(t, R((px0 - 14, py0 - 14, px1 + 160, PISO)), (80, 76, 70), ao=0.2, contorno=3)
    pintar(t, R((px0, py0, px1 + 146, PISO)), (46, 92, 70), cor2=(32, 66, 52), tex="metal", seed=6, ao=0.3, contorno=3, var=0.14, gasto=0.4)
    pintar(t, R((px0 + 66, py0, px0 + 70, PISO)), (20, 30, 24), ao=0.0, contorno=0)
    pintar(t, R((px0 + 60, py0 - 52, px0 + 156, py0 - 20), 4), (24, 200, 110), ao=0.0, contorno=2)
    txt(t, (px0 + 108, py0 - 36), "SAÍDA", font("Black", 22), (10, 40, 20))
    luz(t, px0 + 108, py0 - 36, 70, (40, 255, 140), 0.7)
    luz(t, px0 + 108, py0 + 80, 220, (40, 255, 140), 0.22, ry=160)
    # cantina: vão aberto com balcão de azulejo, toldo listrado, placa e cartaz da merenda
    cx0, cx1 = 720, 1130
    pintar(t, R((cx0 - 16, 470, cx1 + 16, PISO)), (96, 84, 70), ao=0.2, contorno=3)
    pintar(t, R((cx0, 486, cx1, PISO)), (60, 44, 34), cor2=(112, 82, 52), ao=0.0, contorno=2, var=0.12)
    luz(t, 930, 590, 220, (255, 196, 110), 0.55, ry=90)
    for k in range(6):                                                           # prateleiras com pacotes
        pintar(t, R((cx0 + 14, 500 + k * 0, cx0 + 14, 500)), (0, 0, 0), ao=0, contorno=0)
    pintar(t, R((cx0 + 18, 560, cx1 - 18, 568)), (130, 96, 60), ao=0.1, contorno=2)
    for k in range(9):
        pintar(t, R((cx0 + 30 + k * 42, 530, cx0 + 60 + k * 42, 560)), [(220, 70, 60), (240, 190, 60), (70, 140, 210), (80, 180, 110)][k % 4], ao=0.1, contorno=2, var=0.2)
    pintar(t, R((cx0 - 10, 636, cx1 + 10, PISO)), (214, 214, 206), tex="reboco", seed=7, ao=0.25, contorno=3, var=0.1, gasto=0.3)
    linhas(t, lambda d: [d.line((x, 640, x, PISO), fill=(150, 150, 146, 200), width=2) for x in range(cx0, cx1, 36)])
    pintar(t, R((cx0 - 16, 626, cx1 + 16, 640), 3), (120, 120, 124), tex="metal", ao=0.1, contorno=2)
    for k in range(10):                                                          # toldo de listras
        x0 = cx0 - 24 + k * 44
        pintar(t, P([(x0, 450), (x0 + 44, 450), (x0 + 50, 500), (x0 - 6, 500)]), (196, 48, 52) if k % 2 == 0 else (236, 230, 216), tex="tecido", seed=8 + k, ao=0.1, contorno=2, var=0.14)
    pintar(t, R((cx0 + 90, 396, cx1 - 90, 440), 6), (46, 40, 36), ao=0.2, contorno=3)
    txt(t, ((cx0 + cx1) / 2, 418), "CANTINA", font("Black", 34), (255, 220, 110))
    pintar(t, R((cx1 - 120, 520, cx1 - 30, 620), 3), (246, 240, 220), tex="papel", seed=9, ao=0.1, contorno=2)
    txt(t, (cx1 - 75, 542), "MERENDA", font("Bold", 14), (180, 40, 40))
    for k in range(4):
        txt(t, (cx1 - 100, 566 + k * 15), "- - - - - -", font("Bold", 10), (80, 80, 90))
    # alto-falante de corneta na fachada, preso por um suporte (o do ALTO-FALANTE da diretoria)
    ax, ay = ALTO_FALANTE
    pintar(t, R((ax - 70, ay - 6, ax - 20, ay + 6)), (70, 70, 74), tex="metal", ao=0.1, contorno=2)
    pintar(t, P([(ax - 24, ay - 14), (ax + 46, ay - 56), (ax + 46, ay + 56), (ax - 24, ay + 14)]), (150, 152, 158), cor2=(90, 92, 98), tex="metal", seed=11, ao=0.2, contorno=3)
    pintar(t, E((ax + 34, ay - 62, ax + 60, ay + 62)), (28, 28, 32), cor2=(60, 60, 66), ao=0.1, contorno=3)
    linhas(t, lambda d: [d.arc((ax + 38, ay - 40 + q * 3, ax + 56, ay + 40 - q * 3), 270, 90, fill=(120, 124, 132, 200), width=2) for q in range(0, 6)])
    linhas(t, lambda d: d.line((ax - 70, ay, ax - 90, ay + 160, ax - 120, ay + 300), fill=(20, 20, 22, 255), width=3))
    # ---- muro entre o prédio e a quadra
    pintar(t, R((1180, 560, QUADRA_X + 40, PISO)), (176, 166, 150) if noite else (226, 196, 150), cor2=(120, 112, 100), tex="reboco", seed=12, grad=(1.0, 0.85), ao=0.2, contorno=3, var=0.16, gasto=0.6)
    pintar(t, R((1170, 548, QUADRA_X + 50, 566)), (200, 196, 186), ao=0.2, contorno=3)
    linhas(t, lambda d: [d.line((1190 + q * 12, 548, 1200 + q * 12, 530), fill=(40, 40, 44, 255), width=3) for q in range(0, 20)])  # pontas de ferro
    # o portão da escola no muro: fechado com cadeado (noite) ou aberto com a corrente no chão (fim de tarde)
    gx0, gy0, gx1 = 1200, 500, 1396
    pintar(t, R((gx0 - 14, gy0 - 14, gx1 + 14, PISO)), (190, 184, 170), tex="reboco", seed=16, ao=0.3, contorno=3, var=0.1)
    if noite:
        pintar(t, R((gx0, gy0, gx1, PISO)), (14, 18, 34), cor2=(30, 34, 58), ao=0.0, contorno=0)
        for xb in range(gx0 + 8, gx1, 14):
            pintar(t, R((xb - 2, gy0, xb + 2, PISO)), (34, 36, 42), ao=0.0, contorno=1)
        pintar(t, R((gx0, 590, gx1, 600)), (40, 42, 50), ao=0.1, contorno=2)
        pintar(t, R((gx0 + 80, 600, gx0 + 112, 636), 4), (236, 196, 90), tex="metal", ao=0.1, contorno=2)
    else:
        pintar(t, R((gx0, gy0, gx1, PISO)), (120, 150, 190), cor2=(250, 190, 130), ao=0.0, contorno=0)
        pintar(t, R((gx0, 640, gx1, PISO)), (96, 94, 100), tex="reboco", seed=17, ao=0.0, contorno=0)
        for xb in range(gx0 - 4, gx0 + 40, 12):
            pintar(t, R((xb, gy0, xb + 4, PISO)), (34, 36, 42), ao=0.0, contorno=1)
        for xb in range(gx1 - 40, gx1 + 4, 12):
            pintar(t, R((xb, gy0, xb + 4, PISO)), (34, 36, 42), ao=0.0, contorno=1)
        # a corrente solta no chão (elos) e o cadeado dourado aberto ao lado
        for q in range(9):
            lx_, ly_ = 1236 + q * 17, 716 + 7 * math.sin(q * 1.4)
            linhas(t, lambda d, lx_=lx_, ly_=ly_, q=q: d.ellipse((lx_ - 13, ly_ - 7, lx_ + 13, ly_ + 7), outline=(120, 122, 132, 255) if q % 2 else (88, 90, 100, 255), width=4))
        pintar(t, R((1390, 712, 1426, 744), 6), (236, 196, 90), cor2=(170, 120, 40), tex="metal", seed=18, ao=0.2, contorno=3)
        linhas(t, lambda d: d.arc((1394, 690, 1418, 724), 200, 340, fill=(200, 204, 214, 255), width=5))
    # ---- quadra coberta: telhado de zinco com tesouras de ferro, colunas, fundo escuro, tabelas de basquete
    pintar(t, P([(QUADRA_X, 330), (QUADRA_X + 40, 200), (W, 150), (W, 330)]), (60, 70, 96) if noite else (176, 128, 104), cor2=(30, 34, 52), tex="metal", seed=13, grad=(1.0, 0.7), ao=0.0, contorno=3, var=0.14)
    linhas(t, lambda d: [d.line((x, 330, x + 90, 160 + (x * 0.002)), fill=(20, 22, 34, 200), width=3) for x in range(QUADRA_X, W, 90)]
           + [d.line((QUADRA_X, 330 - q * 30, W, 330 - q * 30), fill=(20, 22, 34, 110), width=2) for q in range(1, 5)])
    if noite:
        pintar(t, R((QUADRA_X, 330, W, PISO)), (14, 20, 40), cor2=(8, 10, 22), ao=0.0, contorno=0, var=0.2, tex="reboco", seed=14)
        luz(t, 2050, 520, 600, (50, 70, 130), 0.28, ry=160)
    else:                                                                        # fundo da quadra coberta lavado pelo sol baixo (parede de tijolo, nada de azul-marinho)
        pintar(t, R((QUADRA_X, 330, W, PISO)), (178, 112, 78), cor2=(112, 66, 52), ao=0.0, contorno=0, var=0.2, tex="reboco", seed=14)
        luz(t, 2050, 600, 800, (255, 180, 100), 0.45, ry=180)
        for xs in range(QUADRA_X + 120, W, 260):                                 # faixas de sol entrando entre as colunas
            luz(t, xs, 560, 90, (255, 214, 150), 0.35, ry=200)
    for x in (QUADRA_X + 20, 1850, 2330):
        pintar(t, R((x - 28, 330, x + 28, PISO)), (120, 118, 120) if noite else (190, 168, 140), cor2=(60, 58, 64), tex="reboco", seed=15 + x, lado=0.8, grad=(1.0, 0.8), ao=0.25, contorno=3, var=0.14, gasto=0.5)
    for x in (1720, 2480):                                                       # tabelas de basquete
        pintar(t, R((x - 60, 410, x + 60, 490), 4), (210, 214, 220), ao=0.2, contorno=3, var=0.08)
        pintar(t, R((x - 22, 452, x + 22, 484)), (210, 70, 50), ao=0.0, contorno=2)
        linhas(t, lambda d, x=x: d.arc((x - 30, 484, x + 30, 506), 0, 180, fill=(240, 120, 40, 255), width=4))
    # ---- chão: concreto do pátio com juntas em perspectiva, manchas, rachaduras, folhas, poças
    base = (126, 124, 132) if noite else (176, 150, 126)
    pintar(t, R((0, PISO, W, H)), base, cor2=tuple(int(c * 0.82) for c in base), tex="reboco", seed=20, escala=1.6, grad=(0.72, 1.06), ao=0.0, contorno=0, var=0.2, gasto=0.7)
    vx, vy = VP

    def juntas(d):
        for k in range(-40, 41):
            xe = vx + k * 170
            d.line((vx + (xe - vx) * (PISO - vy) / (H + 400 - vy), PISO, xe, H + 400), fill=(60, 58, 66, 150), width=3)
        y = PISO
        for q in range(16):
            y += 24 + q * q * 2.6
            if y > H:
                break
            d.line((0, y, W, y), fill=(60, 58, 66, 110), width=2)
    linhas(t, juntas)
    sc = (24, 24, 42) if noite else (110, 80, 60)
    for (cx, cy, rx, ry) in ((900, 1080, 160, 26), (1500, 1190, 220, 30), (400, 1000, 130, 20), (2100, 1230, 260, 34), (1200, 880, 120, 12)):
        luz(t, cx, cy, rx, sc, -0.35, ry=ry)                                    # manchas de sujeira
    rachaduras(t, (200, 800, 2400, 1280), n=16, seed=7, alpha=130)
    rng = np.random.default_rng(3)
    linhas(t, lambda d: [d.ellipse((x, y, x + r * 2.2, y + r), fill=(96 + int(rng.integers(0, 50)), 70, 40, 200)) for x, y, r in
                         zip(rng.uniform(0, W, 50), rng.uniform(PISO + 40, H, 50), rng.uniform(4, 9, 50))])           # folhas secas
    if noite:
        poca(t, (1620, 1100, 1900, 1150), (255, 170, 90), k=0.7, seed=1)
        poca(t, (560, 1130, 760, 1170), (160, 190, 255), k=0.6, seed=2)
        poca(t, (2100, 900, 2260, 930), (255, 170, 90), k=0.6, seed=3)
    # quadra: piso pintado com linhas brancas
    cq = (46, 104, 112) if noite else (110, 150, 120)
    pintar(t, P([(1340, PISO), (W, PISO), (W, 880), (1170, 880)]), cq, cor2=tuple(int(c * 0.7) for c in cq), tex="reboco", seed=21, grad=(0.8, 1.0), ao=0.15, contorno=2, var=0.16, gasto=0.5)
    linhas(t, lambda d: [d.polygon([(1352, 716), (2640, 716), (2688, 860), (1210, 860)], outline=(230, 230, 220, 190), width=4),
                         d.line((2010, 716, 1990, 860), fill=(230, 230, 220, 190), width=4), d.ellipse((1900, 742, 2100, 830), outline=(230, 230, 220, 190), width=4)])
    pintar(t, R((1170, 874, W, 910)), (150, 146, 140), tex="reboco", seed=22, ao=0.3, contorno=3, var=0.12, gasto=0.5)        # mureta da quadra
    pintar(t, R((1170, 866, W, 880)), (190, 186, 178), ao=0.2, contorno=3)
    # ---- luzes (várias cores) e grade de cor
    if noite:
        luz(t, 2050, 1060, 520, (255, 150, 64), 0.7, ry=130)                  # poça do poste de sódio
        luz(t, 1500, 1070, 1150, (255, 176, 100), 0.62, ry=170)                # o chão da fila, lavado de laranja (as sombras aparecem)
        luz(t, 800, 1090, 600, (255, 190, 120), 0.3, ry=110)
        luz(t, 2150, 560, 360, (255, 160, 80), 0.22, ry=300)
        luz(t, 1270, 790, 260, (190, 220, 255), 0.35, ry=60)                    # poste branco ao longe
        luz(t, 1500, 1010, 700, (90, 110, 190), 0.16, ry=200)                  # luar no chão
        luz(t, 860, 700, 260, (255, 190, 100), 0.35, ry=60)                    # luz da cantina no chão
        pintar(t, R((1262, 520, 1278, 560 + 130)), (30, 30, 36), ao=0.0, contorno=1)
        pintar(t, E((1250, 506, 1290, 530)), (230, 245, 255), ao=0.0, contorno=0)
        luz(t, 1270, 518, 70, (200, 225, 255), 0.7)
        escurecer(t, 0.9, (0.9, 0.94, 1.08))
        grade(t)
        bloom(t, 180, 34, 0.55)
    else:
        luz(t, 1344, 1000, 1400, (255, 190, 110), 0.18, ry=360)
        luz(t, 600, 480, 500, (255, 210, 150), 0.18, ry=200)
        escurecer(t, 1.0, (1.04, 0.98, 0.9))
        grade(t, sombra=(0.9, 0.88, 1.0), luzes=(1.1, 1.02, 0.88))
        bloom(t, 190, 36, 0.4)
    vinheta(t, 0.3)
    grao(t, 4, 142)
    nome = "patio_fundo" if noite else "patio_sol_fundo"
    t.salvar(os.path.join(OUT, nome + ".png"))
    print("ok", nome)


def poste_sodio():
    """poste de sódio do primeiro plano (sprite): coluna de ferro, braço curvo, luminária e halo laranja"""
    t = Tela(W, H, (0, 0, 0))
    px, py = POSTE
    top = 190
    m_pole = P([(px - 9, py), (px - 7, top + 30), (px + 7, top + 30), (px + 9, py)])
    m_base = R((px - 24, py - 60, px + 24, py))
    m_arm = P([(px - 6, top + 36), (px - 150, top + 6), (px - 160, top + 18), (px + 6, top + 56)])
    m_head = P([(px - 200, top + 6), (px - 120, top + 2), (px - 110, top + 24), (px - 210, top + 28)])
    for m in (m_pole, m_base, m_arm):
        pintar(t, m, (52, 56, 64), cor2=(26, 28, 34), tex="metal", seed=31, lado=0.8, ao=0.2, contorno=3, var=0.1)
    pintar(t, m_head, (66, 70, 76), tex="metal", seed=32, ao=0.2, contorno=3)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((px - 250, top + 6, px - 70, top + 60), fill=(255, 210, 130, 255))
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((px - 360, top - 80, px + 20, top + 150), fill=(255, 150, 60, 120))
    ImageDraw.Draw(gl).ellipse((px - 640, top - 220, px + 300, top + 300), fill=(255, 140, 50, 40))
    gl = gl.filter(ImageFilter.GaussianBlur(40))
    im = Image.fromarray(np.clip(t.a, 0, 255).astype(np.uint8)).convert("RGBA")
    m = Image.new("L", (W, H), 0)
    for mk in (m_pole, m_base, m_arm, m_head):
        m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(mk)))
    im.putalpha(m)
    out = Image.alpha_composite(Image.alpha_composite(gl, im), glow.filter(ImageFilter.GaussianBlur(6)))
    bb = out.getchannel("A").getbbox()
    out.crop(bb).save(os.path.join(OUT, "poste_sodio.png"))
    open(os.path.join(OUT, "poste_sodio.txt"), "w").write(f"{bb[0]} {bb[1]}")
    print("ok poste_sodio")


def patio_frente(modo="noite"):
    """primeiro plano desfocado do pátio: galhos escuros no canto de cima e moita no canto de baixo (luar nas bordas)"""
    t = Tela(W, H, (0, 0, 0))
    ms = []
    cor = (14, 22, 36) if modo == "noite" else (70, 70, 36)
    bor = (100, 124, 190) if modo == "noite" else (255, 214, 120)
    for k, (cx, cy, r) in enumerate(((60, 20, 260), (330, -40, 200), (2600, -30, 240), (2380, 10, 160))):
        _copa(t, cx, cy, r, cor, 70 + k, n=14, borda=bor)
        ms.append(E((cx - r * 1.1, cy - r * 1.0, cx + r * 1.1, cy + r * 0.95)))
    _sprite(t, ms, f"patio_frente{'' if modo == 'noite' else '_sol'}", blur=9)


# ================================================================== PORTÃO (cadeado novo, portaria, alto-falante)
PG_PISO = 960
CHAO_PORTAO = ((0, 1.7), (PG_PISO, 1.7), (CH_Y, 1.0), (1296, 0.92))
CADEADO = (1230, 800)
PORTAO_BOX = (700, 380, 1760, PG_PISO)
ALTO_FALANTE_P = (330, 250)


def portao():
    t = Tela(W, H, (20, 22, 34))
    x0, y0, x1, _ = PORTAO_BOX
    pintar(t, R((0, 0, W, 700)), (10, 16, 52), cor2=(96, 70, 112), grad=(1, 1), ao=0, contorno=0, var=0.05)
    luz(t, 1230, 640, 800, (220, 110, 90), 0.3, ry=120)
    pintar(t, E((2100, 90, 2180, 170)), (246, 240, 218), ao=0.05, contorno=0)
    luz(t, 2140, 130, 300, (120, 140, 240), 0.3)
    # a rua do outro lado: casas, árvores em camadas, asfalto e meio-fio
    for k, (cor, base, alt, dente) in enumerate((((58, 58, 104), 700, 240, 36), ((30, 36, 70), 760, 260, 28))):
        pintar(t, P(_silhueta(0, W, base, alt, 40 + k, dente)), cor, ao=0.0, contorno=0, var=0.1)
        neblina(t, base - 80, base + 10, cor=(120, 110, 170), k=0.3, seed=60 + k)
    for k, xc in enumerate((900, 1300, 1620)):                                   # casas em frente
        pintar(t, R((xc - 120, 560, xc + 120, 790)), (74 + 20 * k, 66, 84), tex="reboco", seed=90 + k, ao=0.2, contorno=3, var=0.16, gasto=0.5)
        pintar(t, P([(xc - 134, 560), (xc, 490), (xc + 134, 560)]), (70, 40, 44), tex="reboco", seed=95 + k, ao=0.2, contorno=3)
        pintar(t, R((xc - 70, 620, xc - 20, 680)), (255, 206, 120) if k != 1 else (120, 180, 255), ao=0.0, contorno=2)
        luz(t, xc - 45, 650, 90, (255, 200, 120) if k != 1 else (110, 170, 255), 0.4)
    pintar(t, R((0, 790, W, PG_PISO)), (50, 52, 64), cor2=(30, 32, 42), tex="reboco", seed=61, grad=(1.0, 0.9), ao=0.0, contorno=0, var=0.2, gasto=0.7)
    linhas(t, lambda d: [d.line((x, 880, x + 60, 880), fill=(220, 200, 120, 120), width=5) for x in range(0, W, 180)])
    pintar(t, R((0, 928, W, 960)), (150, 146, 140), tex="reboco", seed=62, ao=0.2, contorno=3, var=0.12, gasto=0.5)       # meio-fio
    # muros dos lados com pichação e trepadeira
    for (xa, xb, sd) in ((0, 600, 70), (1860, W, 71)):
        pintar(t, R((xa, 430, xb, PG_PISO)), (176, 168, 150), cor2=(112, 106, 96), tex="reboco", seed=sd, grad=(1.0, 0.82), ao=0.0, contorno=0, var=0.18, gasto=0.7)
        pintar(t, R((xa, 420, xb, 446)), (200, 196, 186), ao=0.2, contorno=3)
    txt(t, (2160, 700), "3º B", font("Black", 70), (70, 150, 210), alpha=170)
    linhas(t, lambda d: d.line((2030, 750, 2290, 742), fill=(70, 150, 210, 150), width=6))
    for k in range(14):
        _copa(t, 1900 + k * 60, 470 + (k % 3) * 30, 40, (30, 74, 50), 110 + k, n=4)
    # portaria à esquerda: telhado, janela escura, placa
    pintar(t, R((60, 330, 560, PG_PISO)), (150, 136, 104), cor2=(100, 92, 76), tex="reboco", seed=72, ao=0.2, contorno=3, var=0.16, gasto=0.6)
    pintar(t, R((40, 300, 580, 344)), (96, 56, 50), tex="reboco", seed=73, ao=0.25, contorno=3)
    pintar(t, R((110, 450, 420, 640), 4), (20, 26, 44), cor2=(52, 60, 90), ao=0.2, contorno=3)
    linhas(t, lambda d: [d.line((265, 450, 265, 640), fill=(190, 186, 170, 255), width=6), d.line((110, 545, 420, 545), fill=(190, 186, 170, 255), width=6)])
    pintar(t, R((140, 380, 390, 430), 4), (240, 236, 220), ao=0.1, contorno=2)
    txt(t, (265, 405), "PORTARIA", font("Black", 34), (40, 40, 60))
    pintar(t, R((450, 600, 540, PG_PISO)), (70, 60, 54), tex="madeira_v", seed=74, ao=0.3, contorno=3)
    # (a corneta do alto-falante é desenhada no visual.py, presa no pilar, para poder vibrar e soltar ondas)
    # pilares com luminárias e as folhas do portão
    for xp in (560, 1760):
        pintar(t, R((xp, 330, xp + 150, PG_PISO)), (186, 178, 160), cor2=(120, 112, 100), tex="reboco", seed=76 + xp, lado=0.5 if xp < 1000 else -0.5, ao=0.25, contorno=3, var=0.15, gasto=0.6)
        pintar(t, R((xp - 10, 316, xp + 160, 338)), (210, 204, 190), ao=0.2, contorno=3)
        pintar(t, E((xp + 55, 250, xp + 95, 316)), (255, 226, 150), ao=0.0, contorno=2)
        luz(t, xp + 75, 285, 110, (255, 200, 110), 0.7)
        luz(t, xp + 75, 700, 300, (255, 190, 100), 0.18, ry=360)
    pintar(t, R((572, 540, 698, 580), 4), (240, 236, 220), ao=0.1, contorno=2)                   # plaquinha "PORTARIA" no pilar (visível de perto)
    txt(t, (635, 560), "PORTARIA", font("Black", 19), (40, 40, 60))
    # correntes (atrás das barras) e o cadeado novo
    cx_, cy_ = CADEADO
    lk = lambda d: [d.ellipse((cx_ - 130 + q * 28, cy_ - 62 + (q % 2) * 5, cx_ - 106 + q * 28, cy_ - 46 + (q % 2) * 5), outline=(120, 124, 132, 255), width=5) for q in range(10)]
    linhas(t, lk)
    for k, xb in enumerate(range(x0 + 20, x1, 38)):                               # barras verticais de ferro
        pintar(t, R((xb - 6, 392, xb + 6, PG_PISO)), (38, 40, 46), cor2=(20, 22, 26), tex="metal", seed=77 + k, lado=0.8, ao=0.0, contorno=0, var=0.1)
        pintar(t, P([(xb - 8, 392), (xb, 372), (xb + 8, 392)]), (46, 48, 56), ao=0.0, contorno=2)
    for yr in (430, 720, 940):
        pintar(t, R((x0, yr - 10, x1, yr + 10)), (44, 46, 54), cor2=(24, 26, 30), tex="metal", seed=78, ao=0.15, contorno=3)
    pintar(t, R((x0 - 16, 380, x0, PG_PISO)), (70, 72, 80), tex="metal", ao=0.2, contorno=3)
    pintar(t, R((x1, 380, x1 + 16, PG_PISO)), (70, 72, 80), tex="metal", ao=0.2, contorno=3)
    pintar(t, R((cx_ - 138, cy_ - 80, cx_ - 108, cy_ - 34), 8), (40, 44, 52), ao=0.2, contorno=3)
    pintar(t, R((cx_ - 46, cy_ - 38, cx_ + 46, cy_ + 54), 14), (236, 196, 90), cor2=(170, 120, 40), tex="metal", seed=79, lado=-0.8, ao=0.2, contorno=4, var=0.05)   # cadeado dourado novo, reluzente
    linhas(t, lambda d: [d.arc((cx_ - 30, cy_ - 84, cx_ + 30, cy_ - 18), 180, 360, fill=(190, 194, 204, 255), width=12),
                         d.ellipse((cx_ - 6, cy_ + 8, cx_ + 6, cy_ + 24), fill=(30, 24, 14, 255)), d.line((cx_ - 34, cy_ - 28, cx_ - 10, cy_ - 30), fill=(255, 250, 220, 220), width=5)])
    luz(t, cx_ - 20, cy_ - 20, 60, (255, 240, 190), 0.55)
    luz(t, 1230, 780, 700, (255, 190, 110), 0.1, ry=240)
    # chão do pátio em frente ao portão
    pintar(t, R((0, PG_PISO, W, H)), (118, 116, 126), cor2=(78, 76, 90), tex="reboco", seed=80, escala=1.6, grad=(0.74, 1.0), ao=0.0, contorno=0, var=0.2, gasto=0.7)
    vx, vy = 1344, 600

    def juntas(d):
        for k in range(-30, 31):
            xe = vx + k * 190
            d.line((vx + (xe - vx) * (PG_PISO - vy) / (H + 300 - vy), PG_PISO, xe, H + 300), fill=(60, 58, 66, 150), width=3)
        y = PG_PISO
        for q in range(9):
            y += 30 + q * q * 3
            d.line((0, y, W, y), fill=(60, 58, 66, 110), width=2)
    linhas(t, juntas)
    rachaduras(t, (200, 980, 2400, 1280), n=12, seed=9, alpha=120)
    poca(t, (800, 1100, 1100, 1160), (255, 200, 120), k=0.6, seed=4)
    luz(t, 1230, 1100, 600, (255, 190, 110), 0.18, ry=140)
    luz(t, 640, 1020, 240, (255, 190, 110), 0.25, ry=70)
    luz(t, 1835, 1020, 240, (255, 190, 110), 0.25, ry=70)
    escurecer(t, 0.9, (0.9, 0.94, 1.08))
    grade(t)
    bloom(t, 180, 34, 0.55)
    vinheta(t, 0.3)
    grao(t, 4, 143)
    t.salvar(os.path.join(OUT, "portao_fundo.png"))
    print("ok portao_fundo")


# ================================================================== DEPÓSITO DE BOLAS (porta de ferro com visor)
DP_PISO = 960
CHAO_DEP = ((0, 1.5), (DP_PISO, 1.5), (1180, 1.0), (1296, 0.92))
DEP_PORTA = (1230, 330, 1680, DP_PISO)
DEP_VISOR = (1350, 440, 1560, 580)


def _bola(t, cx, cy, r, cor, seed, tipo=0):
    pintar(t, E((cx - r, cy - r, cx + r, cy + r)), cor, ao=0.35, contorno=3, var=0.1, seed=seed, grad=(1.2, 0.7))
    linhas(t, lambda d: [d.arc((cx - r * 0.7, cy - r, cx + r * 0.7, cy + r), 90, 270, fill=(20, 18, 18, 200), width=3),
                         d.arc((cx - r * 0.7, cy - r, cx + r * 0.7, cy + r), 270, 90, fill=(20, 18, 18, 200), width=3),
                         d.line((cx - r, cy, cx + r, cy), fill=(20, 18, 18, 200), width=3)] if tipo == 0 else
           [d.arc((cx - r * 1.4, cy - r, cx + r * 0.2, cy + r), 300, 60, fill=(250, 240, 230, 200), width=3)])


def deposito():
    t = Tela(W, H, (30, 34, 34))
    pintar(t, R((0, 0, W, DP_PISO)), (108, 128, 118), cor2=(86, 102, 96), tex="reboco", seed=100, escala=1.2, grad=(0.95, 0.9), ao=0.0, contorno=0, var=0.16, gasto=0.7)
    pintar(t, R((0, 620, W, DP_PISO)), (50, 78, 64), tex="reboco", seed=101, ao=0.0, contorno=0, var=0.16, gasto=0.7)         # barra de tinta a óleo
    linhas(t, lambda d: [d.line((0, 620, W, 620), fill=(20, 30, 24, 255), width=6)] + [d.line((x, 0, x, 620), fill=(70, 88, 80, 90), width=2) for x in range(0, W, 120)]
           + [d.line((0, y, W, y), fill=(70, 88, 80, 90), width=2) for y in range(60, 620, 60)])                              # juntas dos blocos
    pintar(t, R((0, 0, W, 90)), (60, 64, 62), tex="reboco", seed=102, ao=0.0, contorno=0, var=0.1, gasto=0.6)                  # laje escura
    pintar(t, R((1100, 70, 1170, 100)), (40, 40, 40), ao=0.2, contorno=2)                                                      # lâmpada apagada
    pintar(t, E((1115, 98, 1155, 130)), (120, 116, 100), ao=0.2, contorno=2)
    # prateleira de ferro à esquerda com bolas em rede
    for xp in (80, 1020):
        pintar(t, R((xp, 300, xp + 14, DP_PISO)), (56, 60, 66), tex="metal", ao=0.1, contorno=2)
    for yp in (420, 640, 860):
        pintar(t, R((80, yp, 1034, yp + 14)), (66, 70, 76), tex="metal", seed=103, ao=0.2, contorno=3)
    cores = [(220, 220, 214), (230, 120, 40), (60, 120, 200), (230, 200, 50), (200, 60, 60)]
    for r_, yp in enumerate((420, 640, 860)):
        for k in range(7 if r_ else 6):
            _bola(t, 140 + k * 128, yp - 52, 50, cores[(k + r_ * 2) % 5], 110 + k + r_ * 9, tipo=(k + r_) % 2)
        linhas(t, lambda d, yp=yp: [d.line((x, yp - 110, x + 100, yp - 8), fill=(220, 210, 160, 70), width=1) for x in range(100, 1000, 18)])     # a rede
    # colchonetes empilhados, cones, bambolês, cordas na parede
    for k, (cor, yy) in enumerate((((40, 80, 150), 830), ((190, 50, 50), 790), ((40, 80, 150), 750), ((220, 190, 60), 710))):
        pintar(t, R((1780, yy, 2160, yy + 42), 12), cor, tex="tecido", seed=120 + k, ao=0.3, contorno=3, var=0.15, gasto=0.3)
    for k in range(5):
        pintar(t, P([(2200 + k * 36, 960), (2230 + k * 36, 960), (2220 + k * 36, 850), (2210 + k * 36, 850)]), (240, 120, 30), ao=0.3, contorno=3)
    pintar(t, P([(2180, 960), (2380, 960), (2320, 900), (2240, 900)]), (240, 120, 30), ao=0.3, contorno=3, var=0.2)
    for k, cor in enumerate(((220, 60, 70), (60, 160, 220), (240, 200, 60))):
        linhas(t, lambda d, k=k, cor=cor: d.ellipse((1760 + k * 190, 160, 1910 + k * 190, 310), outline=cor + (255,), width=16))
    for k in range(3):
        linhas(t, lambda d, k=k: [d.line((1080 + k * 24, 140, 1086 + k * 24, 230, 1070 + k * 24, 330), fill=(210, 190, 120, 255), width=6)])
    pintar(t, R((100, 140, 520, 250), 6), (230, 226, 210), tex="papel", seed=130, ao=0.2, contorno=3)
    txt(t, (310, 180), "MATERIAL DE", font("Black", 34), (40, 60, 120))
    txt(t, (310, 222), "EDUCAÇÃO FÍSICA", font("Black", 34), (40, 60, 120))
    # porta de ferro azul-acinzentada com visor gradeado, tranca e fresta embaixo
    px0, py0, px1, py1 = DEP_PORTA
    pintar(t, R((px0 - 20, py0 - 20, px1 + 20, py1)), (140, 136, 126), tex="reboco", seed=131, ao=0.3, contorno=3, var=0.14)
    pintar(t, R((px0, py0, px1, py1 - 12)), (88, 100, 112), cor2=(60, 70, 84), tex="metal", seed=132, lado=-0.3, grad=(1.0, 0.85), ao=0.3, contorno=4, var=0.16, gasto=0.7)
    linhas(t, lambda d: [d.line((px0 + 225, py0, px0 + 225, py1 - 12), fill=(24, 28, 36, 255), width=5)] + [d.line((px0 + 14, y, px1 - 14, y), fill=(50, 58, 70, 160), width=3) for y in range(py0 + 40, py1 - 20, 80)])
    vx0, vy0, vx1, vy1 = DEP_VISOR
    pintar(t, R((vx0 - 10, vy0 - 10, vx1 + 10, vy1 + 10)), (50, 56, 66), ao=0.2, contorno=3)
    pintar(t, R((vx0, vy0, vx1, vy1)), (30, 48, 100), cor2=(110, 110, 150), ao=0.0, contorno=2)          # o pátio lá fora, visto pelo visor
    pintar(t, R((vx0, vy1 - 40, vx1, vy1)), (96, 94, 104), tex="reboco", ao=0.0, contorno=0)
    luz(t, vx0 + 150, vy1 - 30, 100, (255, 170, 90), 0.5)
    linhas(t, lambda d: [d.line((x, vy0, x, vy1), fill=(14, 16, 20, 255), width=5) for x in range(vx0 + 26, vx1, 34)])
    pintar(t, R((px0 + 330, 610, px0 + 400, 690), 6), (60, 66, 74), tex="metal", ao=0.3, contorno=3)             # trinco
    pintar(t, R((px0 + 346, 640, px0 + 384, 654)), (30, 30, 34), ao=0.0, contorno=2)
    pintar(t, R((px0 - 10, py1 - 14, px1 + 10, py1 + 2)), (230, 210, 170), ao=0.0, contorno=0)               # fresta de luz embaixo
    luz(t, (px0 + px1) / 2, py1 - 6, 240, (255, 190, 120), 0.5, ry=22)
    pintar(t, R((px0 - 30, py1 - 6, px1 + 30, py1 + 10)), (160, 156, 150), tex="reboco", ao=0.2, contorno=2)    # soleira
    # chão de concreto riscado + sujeira
    pintar(t, R((0, DP_PISO, W, H)), (96, 98, 96), cor2=(58, 60, 62), tex="reboco", seed=140, escala=1.5, grad=(0.76, 1.0), ao=0.0, contorno=0, var=0.2, gasto=0.8)
    vx, vy = 1344, 560
    linhas(t, lambda d: [d.line((vx + (xe - vx) * (DP_PISO - vy) / (H + 300 - vy), DP_PISO, xe, H + 300), fill=(40, 42, 44, 150), width=3) for xe in range(-1600, 4300, 260)]
           + [d.line((0, y, W, y), fill=(40, 42, 44, 110), width=2) for y in (1010, 1080, 1170)])
    rachaduras(t, (100, 1000, 2500, 1280), n=14, seed=12, alpha=130)
    luz(t, 1455, 1000, 300, (255, 190, 120), 0.2, ry=60)
    luz(t, 1344, 1160, 900, (14, 16, 18), -0.3, ry=240)
    escurecer(t, 0.62, (0.9, 1.0, 1.0))
    grade(t, sombra=(0.82, 0.96, 1.0), luzes=(1.08, 1.0, 0.9))
    bloom(t, 170, 30, 0.5)
    vinheta(t, 0.4)
    grao(t, 4, 144)
    t.salvar(os.path.join(OUT, "deposito_fundo.png"))
    print("ok deposito_fundo")


# ================================================================== CORREDOR DA DIRETORIA (elevação lateral)
CR_PISO = 880
CHAO_COR = ((0, 1.5), (CR_PISO, 1.5), (1150, 1.0), (1296, 0.92))
CR_PORTAS = {"Q": (20, 200, 250), "A": (300, 200, 480), "B": (1600, 200, 1780), "C": (1860, 200, 2040), "D": (2100, 200, 2290)}   # x0, topo, x1
CR_QUADROS = [(560 + k * 250, 330, 770 + k * 250, 500) for k in range(4)]                       # molduras do mural (a 4ª é a de 2011)
CR_TUBOS = [(200, 640), (900, 640), (1600, 640), (2300, 640)]


def corredor():
    t = Tela(W, H, (30, 30, 34))
    pintar(t, R((0, 0, W, CR_PISO)), (186, 190, 168), cor2=(150, 154, 134), tex="reboco", seed=150, escala=1.3, grad=(1.0, 0.9), ao=0.0, contorno=0, var=0.15, gasto=0.7)
    pintar(t, R((0, 600, W, CR_PISO)), (44, 84, 76), tex="reboco", seed=151, ao=0.0, contorno=0, var=0.16, gasto=0.8)          # barra de tinta verde
    linhas(t, lambda d: d.line((0, 600, W, 600), fill=(20, 40, 36, 255), width=7))
    pintar(t, R((0, 0, W, 120)), (96, 98, 94), tex="reboco", seed=152, ao=0.0, contorno=0, var=0.12, gasto=0.6)               # forro
    linhas(t, lambda d: [d.line((x, 0, x, 120), fill=(60, 60, 58, 150), width=2) for x in range(0, W, 110)])
    for k, (tx, ty) in enumerate(CR_TUBOS):                                                                                   # luminárias de tubo
        pintar(t, R((tx - 150, 112, tx + 150, 140), 6), (226, 232, 226), ao=0.2, contorno=3, var=0.05)
        luz(t, tx, 150, 300, (200, 230, 215), 0.5, ry=70)
    # portas: moldura de madeira, folha, janelinha, plaquinha, e a "DIRETORIA" maior
    for nome, (x0, top, x1) in CR_PORTAS.items():
        dir_ = nome == "D"
        pintar(t, R((x0 - 16, 270, x1 + 16, CR_PISO)), (84, 62, 44), tex="madeira_v", seed=160, ao=0.3, contorno=3)
        pintar(t, R((x0, 286, x1, CR_PISO)), (146, 104, 64) if not dir_ else (110, 70, 44), cor2=(100, 68, 42), tex="madeira_v", seed=161 + x0, lado=0.4, ao=0.3, contorno=3, var=0.16, gasto=0.5)
        if nome == "Q":                                                                       # porta da quadra: aberta pro escuro azul
            pintar(t, R((x0, 286, x1, CR_PISO)), (20, 30, 70), cor2=(70, 70, 110), ao=0.0, contorno=2)
            luz(t, (x0 + x1) / 2, 560, 130, (90, 120, 230), 0.4, ry=300)
            continue
        pintar(t, R((x0 + 40, 330, x1 - 40, 450)), (190, 200, 190), cor2=(60, 90, 110), ao=0.2, contorno=3)
        pintar(t, R((x0 + 24, 560, x1 - 24, 760), 4), (130, 90, 56), tex="madeira_v", seed=170 + x0, ao=0.3, contorno=2)
        pintar(t, E((x1 - 36, 590, x1 - 14, 612)), (200, 180, 90), ao=0.1, contorno=2)
        pintar(t, R((x0 + 40, 220, x1 - 40, 262), 4), (246, 242, 226) if not dir_ else (30, 34, 50), ao=0.1, contorno=2)
        txt(t, ((x0 + x1) / 2, 241), "DIRETORIA" if dir_ else {"A": "5º ANO A", "B": "5º ANO B", "C": "5º ANO C"}[nome], font("Black", 17 if dir_ else 22), (230, 190, 90) if dir_ else (40, 40, 60))
    # mural de turmas
    pintar(t, R((520, 290, 1560, 650), 4), (120, 86, 58), tex="madeira", seed=180, ao=0.3, contorno=3, var=0.1)            # painel de cortiça
    pintar(t, R((536, 304, 1544, 636)), (178, 132, 84), cor2=(150, 108, 66), tex="reboco", seed=181, ao=0.1, contorno=2, var=0.2, gasto=0.4)
    anos = (2008, 2009, 2010, 2011)
    for k, (fx0, fy0, fx1, fy1) in enumerate(CR_QUADROS):
        pintar(t, R((fx0 - 8, fy0 - 8, fx1 + 8, fy1 + 8)), (60, 42, 30), tex="madeira", seed=182 + k, ao=0.2, contorno=3)
        pintar(t, R((fx0, fy0, fx1, fy1)), (150, 170, 190), cor2=(100, 130, 90), ao=0.0, contorno=2, var=0.05)               # foto: céu e quadra
        pintar(t, R((fx0, fy1 - 46, fx1, fy1)), (56, 96, 104), ao=0.0, contorno=0)
        n = 38 if k == 3 else 37
        rng = np.random.default_rng(190 + k)
        pos = []
        for fila in range(3):
            q = 13 if fila < 2 else n - 26
            for j in range(q):
                pos.append((fx0 + 14 + (fx1 - fx0 - 28) * (j + 0.5 + 0.3 * (fila % 2)) / (q + 0.5), fy0 + 52 + fila * 38, fila))
        for (px_, py_, fl) in pos:
            pintar(t, R((px_ - 4, py_ + 8, px_ + 4, py_ + 30)), (236, 236, 232), ao=0.0, contorno=0)
            pintar(t, E((px_ - 5, py_ - 4, px_ + 5, py_ + 8)), (240, 206, 176) if rng.random() > 0.3 else (160, 110, 80), ao=0.0, contorno=0, var=0.0)
        pintar(t, R((fx0 - 8, fy1 + 12, fx1 + 8, fy1 + 82)), (200, 180, 120), cor2=(170, 148, 96), tex="metal", ao=0.2, contorno=2)       # plaquinha
        txt(t, ((fx0 + fx1) / 2, fy1 + 28), f"TURMA {anos[k]}", font("Black", 15), (40, 30, 20))
        if k == 3:                                                                           # 2011: um nome raspado a chave e "R. S."
            txt(t, ((fx0 + fx1) / 2, fy1 + 48), "38 ALUNOS · 37 NOMES", font("Bold", 10), (60, 44, 30))
            pintar(t, R((fx0 + 14, fy1 + 56, fx1 - 14, fy1 + 72)), (150, 130, 90), ao=0.0, contorno=0)
            linhas(t, lambda d, fx0=fx0, fy1=fy1: [d.line((fx0 + 18 + q * 6, fy1 + 58, fx0 + 40 + q * 6, fy1 + 70), fill=(60, 50, 34, 220), width=2) for q in range(0, 12)])
            txt(t, (fx1 - 36, fy1 + 64), "R. S.", font("Black", 13), (40, 30, 20))
        else:
            txt(t, ((fx0 + fx1) / 2, fy1 + 48), "37 ALUNOS · 37 NOMES", font("Bold", 10), (60, 44, 30))
        # o garoto do canto direito de 2011: mais claro, sorrindo
        if k == 3:
            gx, gy = fx1 - 20, fy0 + 52 + 38 * 2
            pintar(t, E((gx - 7, gy - 6, gx + 7, gy + 10)), (255, 220, 190), ao=0.0, contorno=0)
            linhas(t, lambda d, gx=gx, gy=gy: d.arc((gx - 4, gy, gx + 4, gy + 7), 20, 160, fill=(80, 30, 30, 255), width=2))
        linhas(t, lambda d, fx0=fx0, fy0=fy0, fx1=fx1, fy1=fy1: [d.polygon([(fx0 + 6, fy0 + 4), (fx0 + 70, fy0 + 4), (fx0 + 30, fy1 - 4), (fx0 + 6, fy1 - 4)], fill=(255, 255, 255, 28))])  # reflexo do vidro
    # cartazes, extintor, bebedouro, bancos
    pintar(t, R((2060, 700, 2100, 800), 6), (200, 40, 40), tex="metal", seed=200, ao=0.3, contorno=3)
    pintar(t, R((380, 700, 540, 870)), (200, 204, 210), tex="metal", seed=201, ao=0.3, contorno=3)       # bebedouro
    linhas(t, lambda d: d.rectangle((410, 730, 510, 760), fill=(120, 130, 150, 255)))
    for k, (x0, cor) in enumerate(((1600, (210, 90, 90)), (1700, (90, 150, 210)))):
        pintar(t, R((x0, 330, x0 + 80, 430)), cor, tex="papel", seed=210 + k, ao=0.1, contorno=2, var=0.2)
    pintar(t, R((1000, 760, 1500, 810), 6), (100, 70, 44), tex="madeira", seed=202, ao=0.3, contorno=3)  # banco comprido
    for xp in (1030, 1450):
        pintar(t, R((xp, 810, xp + 16, CR_PISO)), (50, 34, 24), ao=0.2, contorno=2)
    # piso de granilite em elevação (faixa), rodapé, reflexo das luzes
    pintar(t, R((0, CR_PISO, W, H)), (156, 148, 136), cor2=(96, 90, 84), tex="reboco", seed=210, escala=1.2, grad=(0.82, 1.0), ao=0.0, contorno=0, var=0.2, gasto=0.7)
    pintar(t, R((0, CR_PISO - 24, W, CR_PISO + 8)), (60, 50, 44), tex="madeira", seed=211, ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((x, CR_PISO, x - (x - 1344) * 0.7, H), fill=(80, 74, 70, 130), width=3) for x in range(-600, 3500, 180)]
           + [d.line((0, y, W, y), fill=(80, 74, 70, 110), width=2) for y in (950, 1030, 1130, 1260)])
    for (tx, ty) in CR_TUBOS:
        luz(t, tx, 1010, 340, (200, 230, 215), 0.3, ry=80)
    luz(t, 140, 1000, 220, (70, 100, 220), 0.3, ry=70)
    luz(t, 2195, 1000, 200, (255, 200, 120), 0.2, ry=70)
    rachaduras(t, (100, 900, 2500, 1280), n=8, seed=13, alpha=90)
    escurecer(t, 0.82, (0.92, 1.0, 1.0))
    grade(t, sombra=(0.82, 0.94, 1.1), luzes=(1.06, 1.02, 0.92))
    bloom(t, 175, 30, 0.5)
    vinheta(t, 0.35)
    grao(t, 4, 145)
    t.salvar(os.path.join(OUT, "corredor_fundo.png"))
    print("ok corredor_fundo")


# ================================================================== DIRETORIA (janela pro pátio, mesa, bandeira, relógio parado em 5:40)
DR_PISO = 880
CHAO_DIR = ((0, 1.5), (DR_PISO, 1.5), (1150, 1.0), (1296, 0.92))
DR_JANELA = (1240, 170, 1880, 860)       # janela de vidro até quase o chão: cabe um reflexo de corpo inteiro
DR_PORTA = (250, 260, 620, DR_PISO)
DR_MESA = (700, 1980, 1040, 1130)        # x0, x1, topo do tampo, base (da mesa grande em primeiro plano)


def diretoria():
    t = Tela(W, H, (26, 28, 34))
    pintar(t, R((0, 0, W, DR_PISO)), (150, 156, 140), cor2=(112, 118, 106), tex="papel_parede", seed=220, escala=1.1, grad=(1.0, 0.86), ao=0.0, contorno=0, var=0.14, gasto=0.6)
    pintar(t, R((0, 640, W, DR_PISO)), (96, 66, 46), tex="madeira_v", seed=221, grad=(1.0, 0.82), ao=0.0, contorno=0, var=0.14, gasto=0.4)
    linhas(t, lambda d: d.line((0, 640, W, 640), fill=(50, 32, 22, 255), width=8))
    pintar(t, R((0, 0, W, 60)), (70, 62, 58), tex="reboco", seed=222, ao=0.0, contorno=0, var=0.1)
    # porta da sala (fechada, a ser trancada), com maçaneta e chave
    px0, py0, px1, py1 = DR_PORTA
    pintar(t, R((px0 - 18, py0 - 18, px1 + 18, py1)), (70, 50, 38), tex="madeira_v", seed=223, ao=0.3, contorno=3)
    pintar(t, R((px0, py0, px1, py1 - 10)), (132, 90, 56), cor2=(96, 64, 40), tex="madeira_v", seed=224, lado=0.4, ao=0.3, contorno=4, var=0.16, gasto=0.5)
    pintar(t, R((px0 + 50, py0 + 60, px1 - 50, py0 + 300), 4), (110, 74, 46), tex="madeira_v", seed=225, ao=0.4, contorno=3)
    pintar(t, R((px0 + 50, py0 + 340, px1 - 50, py1 - 90), 4), (110, 74, 46), tex="madeira_v", seed=226, ao=0.4, contorno=3)
    pintar(t, E((px1 - 70, 560, px1 - 40, 590)), (214, 188, 100), tex="metal", ao=0.2, contorno=3)
    pintar(t, R((px0 - 10, py1 - 12, px1 + 10, py1 + 2)), (255, 214, 150), ao=0.0, contorno=0)             # vão embaixo da porta (luz de fora)
    luz(t, (px0 + px1) / 2, py1 - 6, 220, (255, 190, 120), 0.4, ry=18)
    # janela grande pro pátio: noite, poste laranja, árvores, quadra escura
    jx0, jy0, jx1, jy1 = DR_JANELA
    pintar(t, R((jx0 - 24, jy0 - 24, jx1 + 24, jy1 + 24)), (200, 194, 178), tex="madeira", seed=230, ao=0.3, contorno=3)
    pintar(t, R((jx0, jy0, jx1, jy1)), (10, 18, 60), cor2=(80, 66, 110), ao=0.0, contorno=0, var=0.05)
    pintar(t, E((1700, 250, 1750, 300)), (246, 240, 218), ao=0.05, contorno=0)
    luz(t, 1725, 275, 90, (190, 200, 255), 0.4)
    for k, (cor, base, alt, dente) in enumerate((((58, 58, 104), 560, 140, 34), ((26, 32, 64), 590, 130, 26))):
        pintar(t, P(_silhueta(jx0, jx1, base, alt, 240 + k, dente)), cor, ao=0.0, contorno=0, var=0.08)
    pintar(t, R((jx0, 560, jx1, jy1)), (90, 90, 120), cor2=(46, 46, 70), tex="reboco", seed=232, grad=(1.0, 0.8), ao=0.0, contorno=0, var=0.16)   # o pátio lá embaixo
    pintar(t, R((1560, 420, 1880, 520)), (20, 28, 54), ao=0.0, contorno=0)                                                                       # a quadra no escuro
    linhas(t, lambda d: [d.line((jx0 + 10, 560 + q * q * 7 + q * 18, jx1 - 10, 560 + q * q * 7 + q * 18), fill=(50, 52, 84, 150), width=3) for q in range(1, 9)]
           + [d.line((1560 + (xx - 1560) * 0.2, 566, xx, jy1), fill=(50, 52, 84, 120), width=3) for xx in range(1250, 1880, 90)])
    luz(t, 1500, 700, 360, (255, 170, 90), 0.28, ry=70)
    luz(t, 1700, 640, 300, (110, 130, 230), 0.2, ry=60)
    pintar(t, R((1306, 300, 1314, 580)), (30, 30, 36), ao=0.0, contorno=0)
    pintar(t, E((1290, 290, 1330, 312)), (255, 214, 140), ao=0.0, contorno=0)
    luz(t, 1310, 300, 120, (255, 160, 70), 0.7)
    luz(t, 1360, 700, 300, (255, 160, 70), 0.34, ry=60)
    for box in ((jx0 - 10, (jy0 + jy1) // 2 - 6, jx1 + 10, (jy0 + jy1) // 2 + 6), ((jx0 + jx1) // 2 - 6, jy0, (jx0 + jx1) // 2 + 6, jy1)):
        pintar(t, R(box), (200, 194, 178), ao=0.1, contorno=2)
    pintar(t, R((jx0 - 50, jy1 + 14, jx1 + 50, jy1 + 40), 4), (186, 180, 164), tex="madeira", seed=233, ao=0.2, contorno=3)
    for lado, xb in ((-1, jx0 - 30), (1, jx1 + 30)):                                                      # cortina vinho aberta
        pintar(t, P([(xb, jy0 - 50), (xb - lado * 110, jy0 - 50), (xb - lado * 80, jy1 + 160), (xb + lado * 10, jy1 + 150)]), (112, 36, 48), cor2=(70, 22, 30), tex="tecido", seed=234 + lado, ao=0.3, contorno=2, var=0.18)
    pintar(t, R((jx0 - 160, jy0 - 70, jx1 + 160, jy0 - 46), 6), (60, 44, 34), tex="madeira", ao=0.1, contorno=2)
    # relógio parado em 5:40, bandeira, quadro da diretora, arquivo de aço
    pintar(t, E((960, 130, 1100, 270)), (240, 238, 226), ao=0.3, contorno=5, var=0.06)
    linhas(t, lambda d: [d.line((1030, 200, 1030 - 24, 200 + 38), fill=(20, 20, 24, 255), width=7), d.line((1030, 200, 1030 + 12, 200 - 50), fill=(20, 20, 24, 255), width=5)]
           + [d.line((1030 + 56 * math.cos(a * math.pi / 6), 200 + 56 * math.sin(a * math.pi / 6), 1030 + 64 * math.cos(a * math.pi / 6), 200 + 64 * math.sin(a * math.pi / 6)), fill=(40, 40, 44, 255), width=3) for a in range(12)])
    pintar(t, R((894, 410, 904, DR_PISO - 30)), (150, 120, 70), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((780, 330, 1100, 520), 4), (30, 130, 70), tex="tecido", seed=240, ao=0.3, contorno=3, var=0.1)
    pintar(t, P([(940, 425), (1100 - 20, 425), (1100 - 20, 425), (940, 425)]), (0, 0, 0), ao=0, contorno=0)
    pintar(t, P([(940, 425), (1020, 365), (1100, 425), (1020, 485)]), (250, 214, 40), ao=0.2, contorno=3)
    pintar(t, E((985, 395, 1055, 455)), (30, 60, 150), ao=0.2, contorno=3)
    linhas(t, lambda d: d.arc((985, 410, 1055, 450), 200, 340, fill=(240, 240, 240, 255), width=4))
    pintar(t, R((2060, 340, 2200, 520), 4), (60, 40, 30), tex="madeira", seed=241, ao=0.3, contorno=3)       # retrato da diretora
    pintar(t, R((2072, 352, 2188, 508)), (176, 166, 140), ao=0.1, contorno=2)
    pintar(t, E((2108, 394, 2152, 442)), (226, 190, 160), ao=0.1, contorno=2)
    pintar(t, R((2090, 444, 2170, 508)), (60, 60, 90), ao=0.1, contorno=2)
    pintar(t, R((1960, 520, 2280, DR_PISO)), (96, 104, 112), cor2=(60, 66, 76), tex="metal", seed=242, lado=-0.4, ao=0.3, contorno=3, var=0.12, gasto=0.5)   # arquivo
    for k in range(4):
        yy = 540 + k * 80
        pintar(t, R((1976, yy, 2264, yy + 66), 4), (110, 118, 128), tex="metal", seed=243 + k, ao=0.3, contorno=3)
        pintar(t, R((2090, yy + 24, 2150, yy + 38), 4), (40, 40, 46), ao=0.1, contorno=2)
    # chão de taco escuro + tapete
    pintar(t, R((0, DR_PISO, W, H)), (96, 64, 44), cor2=(56, 36, 26), tex="madeira", seed=250, escala=1.3, grad=(0.74, 1.0), ao=0.0, contorno=0, var=0.16, gasto=0.4)
    pintar(t, R((0, DR_PISO - 22, W, DR_PISO + 8)), (54, 38, 28), tex="madeira", ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((x, DR_PISO, 1344 + (x - 1344) * 2.3, H), fill=(40, 26, 18, 140), width=3) for x in range(-800, 3600, 120)])
    pintar(t, P([(560, 1000), (1820, 1000), (2000, 1250), (400, 1250)]), (90, 40, 50), cor2=(60, 28, 36), tex="tapete", seed=251, escala=1.2, ao=0.25, contorno=2, var=0.2, gasto=0.4)
    # luz: lua azul pela janela, poste laranja, abajur verde da mesa, relógio de bateria piscando
    luz(t, 1550, 420, 520, (110, 130, 240), 0.3, ry=330)
    luz(t, 1550, 1000, 560, (100, 120, 220), 0.22, ry=120)
    luz(t, 1310, 300, 300, (255, 160, 70), 0.16, ry=200)
    luz(t, 800, 960, 300, (70, 220, 140), 0.14, ry=60)
    escurecer(t, 0.72, (0.88, 0.96, 1.1))
    grade(t, sombra=(0.8, 0.9, 1.16), luzes=(1.08, 1.0, 0.9))
    bloom(t, 175, 30, 0.5)
    vinheta(t, 0.4)
    grao(t, 4, 146)
    t.salvar(os.path.join(OUT, "diretoria_fundo.png"))
    print("ok diretoria_fundo")


# ================================================================== camadas do plano dos bonecos
def cantina_frente():
    """a quina da cantina (de onde Léo e Davi espiam): parede, cartaz da merenda e lixeira, em primeiro plano"""
    c = Camada()
    t = c.t
    m = c.m(mask_rect(WW, H, (0, 0, 560, H)))
    pintar(t, m, (176, 164, 124), cor2=(120, 108, 84), tex="reboco", seed=300, escala=1.4, lado=0.9, grad=(1.0, 0.82), ao=0.0, contorno=0, var=0.16, gasto=0.7)
    pintar(t, c.m(mask_rect(WW, H, (520, 0, 580, H))), (150, 140, 106), tex="reboco", seed=301, lado=0.9, ao=0.2, contorno=4, var=0.1)      # a quina
    pintar(t, c.m(mask_rect(WW, H, (0, 1180, 520, H))), (84, 78, 66), tex="reboco", seed=302, ao=0.0, contorno=0, var=0.14, gasto=0.7)
    pintar(t, c.m(mask_rect(WW, H, (80, 250, 400, 560), 4)), (246, 240, 220), cor2=(226, 218, 190), tex="papel", seed=303, ao=0.2, contorno=3, var=0.08)
    linhas(t, lambda d: [d.text((240, 300), "MERENDA DA SEMANA", font=font("Black", 28), fill=(190, 40, 40, 255), anchor="mm")]
           + [d.text((110, 355 + k * 38), s_, font=font("Bold", 22), fill=(60, 60, 80, 255), anchor="lm") for k, s_ in
              enumerate(("SEG: arroz e feijão", "TER: macarronada", "QUA: sopa de legumes", "QUI: frango com purê", "SEX: bolo e suco"))])
    for k in range(4):
        pintar(t, c.m(mask_rect(WW, H, (70 + k * 90, 236, 100 + k * 90, 254))), (230, 220, 150), ao=0.0, contorno=1)                       # fita
    pintar(t, c.m(mask_rect(WW, H, (164, 606, 436, 1190))), (70, 62, 54), tex="madeira_v", seed=306, ao=0.3, contorno=3)                 # batente da porta dos fundos
    pintar(t, c.m(mask_rect(WW, H, (180, 622, 420, 1190))), (56, 96, 84), cor2=(36, 66, 58), tex="madeira_v", seed=307, lado=0.4, ao=0.3, contorno=4, var=0.16, gasto=0.7)
    pintar(t, c.m(mask_rect(WW, H, (210, 660, 390, 860), 4)), (46, 82, 72), tex="madeira_v", seed=308, ao=0.4, contorno=3)
    pintar(t, c.m(mask_rect(WW, H, (210, 920, 390, 1150), 4)), (46, 82, 72), tex="madeira_v", seed=309, ao=0.4, contorno=3)
    pintar(t, c.m(mask_ellipse(WW, H, (384, 900, 410, 926))), (214, 188, 100), tex="metal", ao=0.2, contorno=3)
    lx = 470                                                                                      # lixeira de ferro com tampa, junto da quina
    pintar(t, c.m(mask_poly(WW, H, [(lx, 1000), (lx + 170, 1000), (lx + 156, 1210), (lx + 14, 1210)])), (60, 100, 70), cor2=(34, 64, 44), tex="metal", seed=304, lado=-0.6, ao=0.3, contorno=4, var=0.12, gasto=0.6)
    pintar(t, c.m(mask_rect(WW, H, (lx - 8, 984, lx + 178, 1012), 6)), (50, 84, 58), tex="metal", seed=305, ao=0.2, contorno=3)
    linhas(t, lambda d: [d.line((lx + 30 + q * 34, 1020, lx + 36 + q * 30, 1196), fill=(20, 40, 28, 150), width=3) for q in range(4)])
    luz(t, 540, 700, 260, (255, 150, 70), 0.25, ry=500)                                          # a luz laranja do poste raspando na quina
    luz(t, 140, 600, 300, (10, 12, 30), -0.35, ry=700)
    c.salvar("cantina_frente", lambda tt: (escurecer(tt, 0.9, (0.9, 0.94, 1.08)), grade(tt)))


def mesa_diretoria():
    """a mesa da diretora (atrás de quem está de pé): tampo, gavetas, abajur verde aceso, papéis, porta-lápis, telefone"""
    c = Camada()
    t = c.t
    x0, x1, top, base = 1180, 1960, 960, 1140
    sombra(t, c.m(mask_rect(WW, H, (x0, top, x1, base))), 14, 20, 24, 0.0)
    pintar(t, c.m(mask_rect(WW, H, (x0, top + 30, x1, base))), (96, 60, 40), cor2=(60, 38, 26), tex="madeira", seed=310, lado=0.4, ao=0.3, contorno=4, var=0.16, gasto=0.4)
    pintar(t, c.m(mask_poly(WW, H, [(x0 - 20, top + 30), (x1 + 20, top + 30), (x1, top), (x0, top)])), (130, 86, 56), tex="madeira", seed=311, grad=(1.2, 0.9), ao=0.2, contorno=3, var=0.12)
    for k in range(3):
        pintar(t, c.m(mask_rect(WW, H, (x1 - 300 + 0, top + 50 + k * 28, x1 - 20, top + 74 + k * 28), 3)), (84, 52, 34), tex="madeira", seed=312 + k, ao=0.3, contorno=2)
    pintar(t, c.m(mask_rect(WW, H, (x1 - 180, top + 58, x1 - 120, top + 66))), (210, 190, 90), ao=0.0, contorno=1)
    pintar(t, c.m(mask_poly(WW, H, [(1280, top - 4), (1330, top - 90), (1390, top - 150), (1460, top - 150), (1480, top - 130), (1410, top - 110)])), (24, 120, 70), cor2=(14, 70, 44), ao=0.3, contorno=3)  # abajur
    pintar(t, c.m(mask_poly(WW, H, [(1340, top - 4), (1420, top - 4), (1390, top - 20), (1370, top - 20)])), (40, 40, 44), ao=0.2, contorno=2)
    luz(t, 1430, top - 100, 120, (120, 255, 170), 0.7)
    for k, (px_, py_, a_) in enumerate(((1560, top - 6, 0), (1630, top - 4, 6), (1720, top - 6, -4))):
        pintar(t, c.m(mask_poly(WW, H, [(px_, py_), (px_ + 110, py_ - 10 + a_), (px_ + 126, py_ + 4), (px_ + 12, py_ + 14)])), (246, 244, 232), tex="papel", seed=320 + k, ao=0.1, contorno=2)
    pintar(t, c.m(mask_rect(WW, H, (1860, top - 60, 1910, top), 6)), (170, 60, 60), tex="metal", ao=0.2, contorno=3)
    linhas(t, lambda d: [d.line((1870 + q * 14, top - 60, 1874 + q * 14, top - 110), fill=(250, 210, 60, 255), width=4) for q in range(3)])
    c.salvar("mesa_diretoria", lambda tt: (escurecer(tt, 0.85, (0.92, 0.98, 1.08)), grade(tt)))


def mesa_porta():
    """mesa de madeira da sala (a que o Davi empurra contra a porta), desenhada no lugar final"""
    c = Camada()
    t = c.t
    x0, x1, top, base = 240, 800, 930, 1130
    pintar(t, c.m(mask_rect(WW, H, (x0 + 20, top + 30, x1 - 20, base))), (104, 66, 44), cor2=(64, 40, 28), tex="madeira", seed=330, lado=0.4, ao=0.3, contorno=4, var=0.16, gasto=0.4)
    pintar(t, c.m(mask_poly(WW, H, [(x0 - 10, top + 34), (x1 + 10, top + 34), (x1 - 30, top), (x0 + 30, top)])), (140, 96, 62), tex="madeira", seed=331, grad=(1.2, 0.9), ao=0.2, contorno=3, var=0.12)
    pintar(t, c.m(mask_rect(WW, H, (x0 + 40, top + 60, x0 + 250, top + 120), 3)), (84, 52, 34), tex="madeira", seed=332, ao=0.3, contorno=2)
    pintar(t, c.m(mask_rect(WW, H, (x0 + 120, top + 84, x0 + 170, top + 94))), (210, 190, 90), ao=0.0, contorno=1)
    for xp in (x0 + 30, x1 - 50):
        pintar(t, c.m(mask_rect(WW, H, (xp, base, xp + 24, base + 60))), (60, 40, 28), ao=0.2, contorno=2)
    c.salvar("mesa_porta", lambda tt: (escurecer(tt, 0.85, (0.92, 0.98, 1.08)), grade(tt)))


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do teto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
C25 = dict(
    patio=dict(fundo="patio_fundo", chao=CHAO_PATIO, sprites=(("poste_sodio", 1.08, 0), ("patio_frente", 0.6, 0)), desfoque=7),
    patio_sol=dict(fundo="patio_sol_fundo", chao=CHAO_PATIO, sprites=(("patio_frente_sol", 0.6, 0),), desfoque=7),
    portao=dict(fundo="portao_fundo", chao=CHAO_PORTAO, sprites=(("patio_frente", 0.6, 0),), desfoque=7),
    deposito=dict(fundo="deposito_fundo", chao=CHAO_DEP, sprites=(), desfoque=7),
    corredor=dict(fundo="corredor_fundo", chao=CHAO_COR, sprites=(), desfoque=7),
    diretoria=dict(fundo="diretoria_fundo", chao=CHAO_DIR, sprites=(), desfoque=7),
)
TODOS = dict(patio=lambda: patio("noite"), patio_sol=lambda: patio("sol"), poste_sodio=poste_sodio,
             patio_frente=lambda: (patio_frente("noite"), patio_frente("sol")), portao=portao, deposito=deposito, corredor=corredor,
             diretoria=diretoria, cantina_frente=cantina_frente, mesa_diretoria=mesa_diretoria, mesa_porta=mesa_porta)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()

CANTINA_PORTA = (180, 622, 420, 1190)       # porta dos fundos da cantina (na camada cantina_frente)
