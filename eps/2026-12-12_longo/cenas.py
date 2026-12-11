# -*- coding: utf-8 -*-
"""Cenários do longo "O galo cantou depois das 3" (sítio, 3h10 da manhã), desenhados 100% em código e em CAMADAS para o motor 2.5D
(nada de Figma ou imagem de IA). Formato longo: plano dos bonecos 2304x1296, fundo 2688 de largura (a câmera anda).
Acabamento da regra 46: textura e variação de cor em tudo, várias luzes coloridas (luar azul, lamparina laranja, vermelho do rádio-relógio),
grade de cor, bloom, natureza em camadas com luar (lua, nuvens, serra, mata, mamoeiro, capim, névoa, vagalumes).

Cenários (cada um sai em pedaços com profundidade própria, descritos em C25 no fim do arquivo):
  quintal16        o quintal de noite, com a lua, a casa da dona Zefa (janela acesa), o muro onde o galo canta, o galinheiro e o capim
                   (+ moldura da janela do quarto na frente); quintal_manha16 = o mesmo quintal ao amanhecer cinza, com um banco
  quarto16         o quarto da vó: duas camas de solteiro, janela com o quintal dentro do vidro, criado-mudo com rádio-relógio, santo,
                   porta pro corredor, ventilador de teto
  forro16          o forro de madeira do quarto visto de baixo (a cena do telhado)
  corredor16       o corredor visto de lado: porta da frente (esquerda), aparador, porta do quarto e a entrada da cozinha (direita)
  cozinha16        a cozinha de luar: fogão, geladeira com ímãs, janela com cortina, relógio de parede e a porta de fundo com a fresta
  porta16          a porta da frente de perto (tramela, fechadura, vidro fosco da bandeira, luar por baixo)
  fresta16         o quintal visto pela fresta da porta de fundo (a moldura de madeira é um PNG à parte)
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar, poca,
                       rachaduras, sombra, vinheta)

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

# ------------------------------------------------------------------ pontos usados pelo visual.py
# quintal (coordenadas do fundo quintal16 = coordenadas do plano)
QU_LUA = (1250, 280, 115)            # cx, cy, raio da lua
QU_MURO = 640                        # topo do muro (onde o galo pisa)
QU_MURO_BASE = 900                   # pé do muro
QU_GALO = (1560, QU_MURO)            # pés do galo no muro
QU_VELHA = (1300, 985)               # pés da velha no capim (de costas), altura ~400
QU_GALINHEIRO = (940, 1160)          # x0, x1 do galinheiro
QU_JAN_ZEFA = (1830, 330, 1930, 500)  # janela acesa da casa da dona Zefa
QU_CROP = (900, 150, 1960, 1150)     # pedaço do quintal que aparece no vidro da janela do quarto
# quarto
QT_PISO = 900                        # rodapé da parede do fundo
QT_JAN = (1040, 150, 1640, 720)      # janela (caixilho por fora)
QT_VIDRO = (1074, 184, 1606, 686)    # vidro (o quintal aparece aqui)
QT_RADIO = (1320, 745)               # centro do mostrador do rádio-relógio
QT_VENT = (1340, 70)                 # ventilador de teto (centro do cubo)
QT_CAMA_V = (380, 1000, 800)         # cama da vó: x0, x1, topo do colchão
QT_CAMA_D = (1700, 2290, 800)        # cama da Duda
QT_PORTA = (40, 340, 200, 900)       # porta do quarto: x0, x1, topo, pé (vão)
QT_CHAO = 1170                       # pés de quem está em pé no quarto (perto da câmera)
# corredor (visto de lado)
CO_PISO = 900
CO_CHAO = 1170
CO_PF = (70, 400, 190, 900)          # porta da frente (folha)
CO_PQ = (1220, 1520, 200, 900)       # porta do quarto (folha; dobradiça à esquerda)
CO_APARADOR = (1640, 1960, 690)        # x0, x1, tampo
CO_RELOGIO = (1060, 380, 70)         # centro x, y, raio do relógio de parede
CO_COZ = (2120, 2688)                # entrada da cozinha (arco azul)
# cozinha
CZ_PISO = 900
CZ_PORTA = (1440, 1800, 190, 900)    # porta de fundo
CZ_RELOGIO = (1170, 330, 72)
CZ_TRAMELA = (1660, 560)
# porta da frente de perto
PF_PORTA = (780, 1500, 60, 1000)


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


def salva_fundo(t, nome):
    t.salvar(os.path.join(OUT, nome + ".png"))
    print("ok", nome)


def quadro(t, pts, moldura=(120, 86, 52), conteudo="foto", seed=0):
    """quadro na parede (pts = 4 cantos)"""
    sombra(t, P(pts), 8, 10, 10, 0.35)
    pintar(t, P(pts), moldura, tex="madeira", seed=seed, ao=0.3, contorno=3)
    cx = sum(p[0] for p in pts) / 4
    cy = sum(p[1] for p in pts) / 4
    ib = [(cx + (x - cx) * 0.8, cy + (y - cy) * 0.8) for x, y in pts]
    xs = [p[0] for p in ib]
    ys = [p[1] for p in ib]
    w_, h_ = max(xs) - min(xs), max(ys) - min(ys)
    if conteudo == "foto":                      # foto de família: duas moças de blusa clara, uma mais velha
        pintar(t, P(ib), (190, 176, 150), cor2=(140, 128, 108), ao=0.2, contorno=2)
        for dx, cor, cab, rr, blusa in ((-0.2, (222, 192, 164), (226, 226, 230), 0.075, (196, 168, 190)),
                                        (0.2, (214, 180, 150), (60, 40, 30), 0.065, (150, 170, 190))):
            hx, base = cx + dx * w_, cy + h_ * 0.3
            r_ = h_ * rr
            pintar(t, R((hx - r_ * 1.3, base - r_ * 2.0, hx + r_ * 1.3, base), 6), blusa, ao=0.2, contorno=2)
            pintar(t, E((hx - r_, base - r_ * 4.0, hx + r_, base - r_ * 2.0)), cor, ao=0.15, contorno=2)
            pintar(t, E((hx - r_ * 1.05, base - r_ * 4.15, hx + r_ * 1.05, base - r_ * 3.2)), cab, ao=0.1, contorno=0)
    elif conteudo == "santo":
        pintar(t, P(ib), (196, 180, 140), cor2=(150, 136, 110), ao=0.2, contorno=2)
        sx = cx
        pintar(t, P([(sx - w_ * 0.2, cy + h_ * 0.42), (sx + w_ * 0.2, cy + h_ * 0.42), (sx + w_ * 0.14, cy - h_ * 0.1), (sx - w_ * 0.14, cy - h_ * 0.1)]),
               (60, 84, 150), tex="tecido", seed=seed + 1, ao=0.3, contorno=2)
        pintar(t, E((sx - w_ * 0.1, cy - h_ * 0.34, sx + w_ * 0.1, cy - h_ * 0.08)), (226, 190, 160), ao=0.2, contorno=2)
        linhas(t, lambda d: d.ellipse((sx - w_ * 0.19, cy - h_ * 0.4, sx + w_ * 0.19, cy - h_ * 0.02), outline=(236, 196, 80, 255), width=5))
    else:                                       # paisagem
        pintar(t, P(ib), (120, 170, 210), cor2=(220, 190, 120), ao=0.2, contorno=2)
        pintar(t, P([(min(xs), max(ys)), ((min(xs) + max(xs)) / 2, min(ys) + (max(ys) - min(ys)) * 0.4), (max(xs), max(ys))]),
               (70, 120, 80), ao=0.2, contorno=2)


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


# ================================================================== utilidades de natureza
def lamina(d, x, y, alt, rng, cor, larg=3, curva=0.35):
    dx = rng.uniform(-1, 1) * alt * curva
    d.line((x, y, x + dx * 0.4, y - alt * 0.55, x + dx, y - alt), fill=cor, width=larg, joint="curve")


def capim_faixa(t, y0, y1, n, seed, alt=(30, 90), cores=None, x0=0, x1=None, larg=(2, 4)):
    """capim em tufos entre y0 e y1 (lâminas de variados tons)"""
    rng = np.random.default_rng(seed)
    x1 = x1 or t.W
    cores = cores or [(18, 38, 34, 255), (26, 52, 44, 255), (36, 70, 58, 255), (60, 98, 86, 255), (92, 124, 118, 255)]
    pesos = np.array([4, 4, 3, 2, 1.0])
    pesos = pesos[:len(cores)] / pesos[:len(cores)].sum()

    def des(d):
        for _ in range(n):
            x = rng.uniform(x0, x1)
            y = rng.uniform(y0, y1)
            c = cores[int(rng.choice(len(cores), p=pesos))]
            k = (y - y0) / max(1, y1 - y0)
            lamina(d, x, y, rng.uniform(*alt) * (0.6 + 0.6 * k), rng, c, int(rng.integers(larg[0], larg[1] + 1)))
    linhas(t, des)


def copa(t, cx, cy, rx, ry, seed, n=34, base=(14, 34, 30), luar=(70, 112, 110), lua_lado=1):
    """copa de árvore: muitos tufos de folhas sobrepostos, escuros embaixo e com luar do lado da lua"""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0.0, 1.0))
        x = cx + math.cos(a) * rx * r * 0.85
        y = cy + math.sin(a) * ry * r * 0.85
        s = rng.uniform(0.10, 0.2) if rx > 300 and ry < 120 else rng.uniform(0.22, 0.42)
        box = (x - rx * s, y - ry * s * 0.8, x + rx * s, y + ry * s * 0.8)
        m = E(box, t.W)
        ton = 0.6 + 0.8 * (1 - (y - (cy - ry)) / (2 * ry)) * 0.5 + 0.25 * lua_lado * (x - cx) / rx * 0.5
        cor = tuple(int(np.clip(base[i] * (0.8 + ton * 0.6) + luar[i] * max(0, ton - 0.7) * 0.9, 0, 255)) for i in range(3))
        pintar(t, m, cor, tex="tecido", seed=seed + k, escala=0.8, ao=0.25, contorno=2, var=0.2, grad=(1.2, 0.7))
        out.append(m)
    return out


def estrelas(t, y1, n, seed):
    rng = np.random.default_rng(seed)

    def des(d):
        for _ in range(n):
            x, y = rng.uniform(0, t.W), rng.uniform(0, y1)
            b = int(rng.uniform(120, 255) * (1 - 0.45 * y / y1))
            r = rng.choice([1, 1, 1.5, 2])
            d.ellipse((x - r, y - r, x + r, y + r), fill=(b, b, min(255, b + 20), 255))
    linhas(t, des)


def vagalumes(t, box, n, seed):
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for _ in range(n):
        luz(t, rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(6, 12), (200, 255, 130), rng.uniform(0.5, 0.9))


def tijolos(t, x0, y0, x1, y1, seed, cor=(124, 66, 52), alt=34, comp=84):
    """parede de tijolo aparente: argamassa clara, fiadas alternadas, cada tijolo com seu tom"""
    pintar(t, R((x0, y0, x1, y1), 0, t.W), (150, 140, 128), tex="reboco", seed=seed, ao=0.0, contorno=0, var=0.1)
    rng = np.random.default_rng(seed)
    n = 0
    for j, y in enumerate(range(y0 + 3, y1 - alt + 4, alt)):
        off = (comp // 2) if j % 2 else 0
        for x in range(x0 - off, x1, comp):
            bx0, bx1 = max(x0, x + 3), min(x1, x + comp - 3)
            if bx1 - bx0 < 10:
                continue
            k = rng.uniform(0.82, 1.18)
            c = tuple(int(np.clip(v * k * (1 + rng.uniform(-0.05, 0.05)), 0, 255)) for v in cor)
            pintar(t, R((bx0, y, bx1, y + alt - 5), 3, t.W), c, tex="reboco", seed=seed + n, escala=0.3, ao=0.35, contorno=0, var=0.18,
                   grad=(1.12, 0.86))
            n += 1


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


# ================================================================== QUINTAL (noite com lua cheia / amanhecer cinza)
def _casa_zefa(t, manha):
    """a casa da dona Zefa atrás do muro: parede de reboco manchado, telhado de telha colonial, janela acesa, porta, calha"""
    x0 = 1700
    luar = (150, 176, 240)
    pintar(t, R((x0, 250, W, QU_MURO + 40)), (118, 122, 140) if not manha else (150, 148, 150), cor2=(86, 90, 112) if not manha else (118, 116, 118),
           tex="reboco", seed=201, escala=1.4, ao=0.0, contorno=0, var=0.16, gasto=0.5, grad=(1.1, 0.8))
    rachaduras(t, (x0 + 40, 300, W - 40, 600), n=8, seed=202, cor=(50, 46, 52), alpha=110)
    # telhado: faixa inclinada de telha colonial com as fileiras
    pintar(t, P([(x0 - 70, 300), (W + 10, 150), (W + 10, 262), (x0 - 70, 318)]), (126, 62, 46), cor2=(76, 36, 32), tex="reboco", seed=203, escala=0.4,
           ao=0.3, contorno=3, var=0.22, grad=(1.1, 0.75))
    linhas(t, lambda d: [d.line((x0 - 70, 300 + j * 8, W, 150 + j * 17), fill=(52, 24, 22, 130), width=2) for j in range(0, 7)])
    pintar(t, P([(x0 - 80, 316), (W + 10, 262), (W + 10, 284), (x0 - 80, 340)]), (70, 46, 38), tex="madeira", seed=204, ao=0.3, contorno=2)   # beiral
    luz(t, 2000, 200, 600, luar, 0.16, ry=140)
    # janela acesa (a lamparina da dona Zefa) e uma janela escura
    jx0, jy0, jx1, jy1 = QU_JAN_ZEFA
    pintar(t, R((jx0 - 14, jy0 - 14, jx1 + 14, jy1 + 14)), (212, 206, 190), tex="madeira", seed=205, ao=0.3, contorno=3, var=0.1)
    if manha:
        pintar(t, R((jx0, jy0, jx1, jy1)), (86, 96, 116), cor2=(54, 62, 84), ao=0.1, contorno=2, var=0.08)
    else:
        pintar(t, R((jx0, jy0, jx1, jy1)), (255, 206, 120), cor2=(236, 140, 64), ao=0.0, contorno=2, var=0.1)
    pintar(t, R(((jx0 + jx1) // 2 - 4, jy0, (jx0 + jx1) // 2 + 4, jy1)), (212, 206, 190), ao=0.1, contorno=2)
    pintar(t, R((jx0 - 24, jy1 + 14, jx1 + 24, jy1 + 30), 4), (196, 190, 176), ao=0.2, contorno=2)
    for xx in (jx0, jx1 - 28):                                                                                    # cortina de chita
        pintar(t, R((xx, jy0, xx + 28, jy1)), (190, 120, 110), tex="tecido", seed=206, ao=0.1, contorno=0, var=0.2)
    if not manha:
        luz(t, (jx0 + jx1) / 2, (jy0 + jy1) / 2, 130, (255, 170, 80), 0.75, ry=180)
        luz(t, (jx0 + jx1) / 2, QU_MURO - 10, 300, (255, 160, 70), 0.22, ry=70)
    wx0 = 2260
    pintar(t, R((wx0 - 14, jy0 - 14, wx0 + 114, jy1 + 14)), (212, 206, 190), tex="madeira", seed=207, ao=0.3, contorno=3, var=0.1)
    pintar(t, R((wx0, jy0, wx0 + 100, jy1)), (24, 30, 50), cor2=(40, 50, 78), ao=0.1, contorno=2)
    pintar(t, R((2440, 360, 2540, QU_MURO + 30)), (92, 62, 46), tex="madeira_v", seed=208, ao=0.3, contorno=3, var=0.16, gasto=0.4)   # porta
    pintar(t, P([(2600, 300), (2640, 300), (2640, 120), (2600, 120)]), (96, 90, 98), tex="reboco", seed=209, ao=0.3, contorno=3)     # chaminé


def quintal16(manha=False):
    lx, ly, lr = QU_LUA
    nome = "quintal_manha16" if manha else "quintal16"
    t = Tela(W, H, (10, 14, 30))
    topo, base_ = ((8, 12, 38), (66, 84, 142)) if not manha else ((112, 118, 134), (212, 196, 186))
    pintar(t, R((0, 0, W, 760)), topo, cor2=base_, grad=(1.0, 1.0), ao=0.0, contorno=0, var=0.06)
    if not manha:
        estrelas(t, 520, 300, 5)
        luz(t, lx, ly, 700, (120, 150, 230), 0.34, ry=640)
        luz(t, lx, ly, 280, (190, 210, 255), 0.42)
    else:
        luz(t, 520, 640, 900, (255, 214, 176), 0.3, ry=240)

    def nuvens(d):
        rng = np.random.default_rng(8)
        for k in range(16):
            cx, cy = rng.uniform(-100, W + 100), rng.uniform(80, 560)
            rx, ry = rng.uniform(160, 420), rng.uniform(16, 46)
            if manha:
                d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(150, 150, 160, 120))
            else:
                prox = max(0.0, 1 - math.hypot(cx - lx, (cy - ly) * 0.6) / 800)
                d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(int(70 + 120 * prox), int(86 + 120 * prox), int(140 + 100 * prox), int(110 + 60 * prox)))
    linhas(t, nuvens, blur=26)
    if not manha:                                                      # lua cheia com crateras
        pintar(t, E((lx - lr, ly - lr, lx + lr, ly + lr)), (240, 240, 224), cor2=(206, 212, 214), tex="reboco", seed=3, escala=0.5, ao=0.1,
               contorno=0, var=0.08, grad=(1.04, 0.92))
        linhas(t, lambda d: [d.ellipse((lx + dx - r, ly + dy - r, lx + dx + r, ly + dy + r), fill=(150, 160, 176, 70))
                             for dx, dy, r in ((-42, -28, 24), (34, 22, 30), (-6, 56, 18), (48, -48, 15), (-56, 34, 14))], blur=5)

    def serra(base, amp, cor, seed, fase):
        rng = np.random.default_rng(seed)
        pts = [(-20, 700)]
        for x in range(-20, W + 40, 24):
            pts.append((x, base - amp * (0.5 + 0.5 * math.sin(x / 260 + fase)) - amp * 0.4 * math.sin(x / 83 + fase * 2) - rng.uniform(0, 6)))
        pts.append((W + 40, 700))
        pintar(t, P(pts), cor, cor2=(cor[0] // 2 + 8, cor[1] // 2 + 10, cor[2] // 2 + 14), tex="reboco", seed=seed, ao=0.0, contorno=0, var=0.1)
    c1, c2 = ((36, 52, 88), (22, 36, 56)) if not manha else ((120, 126, 138), (84, 96, 100))
    serra(520, 90, c1, 1, 0.6)
    neblina(t, 470, 600, cor=(110, 128, 176) if not manha else (200, 196, 196), k=0.32, seed=4)
    serra(590, 70, c2, 2, 2.1)
    for k_, (xa, xb, bs, al, dn) in enumerate(((0, 1300, 640, 120, 34), (0, 1300, 650, 80, 22), (2000, W, 640, 100, 30))):      # mata do horizonte
        cor_m = (14, 30, 32) if not manha else (58, 74, 64)
        pintar(t, P(_silhueta(xa, xb, bs, al, 70 + k_, dn)), cor_m, cor2=(8, 20, 22) if not manha else (44, 58, 50), tex="tecido", seed=71 + k_,
               ao=0.0, contorno=0, var=0.18)
    neblina(t, 560, 680, cor=(96, 118, 150) if not manha else (196, 192, 190), k=0.3, seed=6)
    _casa_zefa(t, manha)
    # muro de tijolo (o galo canta aqui em cima)
    mu = QU_MURO
    tijolos(t, 0, mu + 24, W, QU_MURO_BASE + 30, 21, cor=(118, 62, 50) if not manha else (126, 80, 66), alt=40, comp=96)
    pintar(t, R((-20, mu, W + 20, mu + 34), 6), (150, 152, 160), cor2=(108, 112, 124), tex="reboco", seed=22, ao=0.35, contorno=3, var=0.12, gasto=0.35)
    sombra(t, R((-20, mu, W + 20, mu + 34)), 0, 14, 10, 0.5)
    if not manha:
        luz(t, lx + 60, mu + 14, 560, (170, 196, 255), 0.42, ry=60)
        luz(t, lx + 60, mu + 150, 640, (150, 180, 255), 0.18, ry=150)
    rachaduras(t, (60, mu + 60, W - 60, QU_MURO_BASE), n=12, seed=23, cor=(40, 30, 28), alpha=120)
    for (mx0, my0, mw, mh, s_) in ((60, 820, 300, 84, 34), (1500, 840, 340, 74, 35), (2200, 826, 260, 80, 36)):          # limo escuro na base
        pintar(t, E((mx0, my0, mx0 + mw, my0 + mh)), (40, 70, 52), tex="tecido", seed=s_, ao=0.0, contorno=0, var=0.3)
    # chão do quintal: grama, terra batida, capim, objetos
    gb = ((26, 46, 40), (10, 22, 20)) if not manha else ((70, 84, 66), (40, 52, 44))
    pintar(t, R((0, QU_MURO_BASE + 20, W, H)), gb[0], cor2=gb[1], tex="reboco", seed=41, escala=0.7, ao=0.0, contorno=0, var=0.25, grad=(1.1, 0.7))
    pintar(t, P([(900, QU_MURO_BASE + 20), (1500, QU_MURO_BASE + 20), (1900, H), (400, H)]), (84, 66, 52) if not manha else (108, 90, 72),
           cor2=(46, 38, 34) if not manha else (70, 58, 48), tex="reboco", seed=42, escala=0.6, ao=0.0,
           contorno=0, var=0.2, gasto=0.3, grad=(1.1, 0.8))
    sombra(t, R((0, mu + 34, W, mu + 70)), 0, 40, 30, 0.5)
    if not manha:
        luz(t, lx - 160, 1050, 700, (120, 150, 220), 0.16, ry=200)
        luz(t, 1880, 960, 220, (255, 160, 70), 0.16, ry=60)                                                        # lamparina da Zefa no capim
    # galinheiro de madeira com telhado de zinco e tela
    gx0, gx1 = QU_GALINHEIRO
    gy1 = 962
    gy0 = gy1 - 210
    pintar(t, E((gx0 - 10, gy1 - 14, gx1 + 40, gy1 + 24)), (12, 18, 20), ao=0.0, contorno=0)
    pintar(t, R((gx0, gy0 + 40, gx1, gy1)), (74, 56, 44), tex="madeira", seed=12, ao=0.35, contorno=3, var=0.18, gasto=0.4)
    for xx in range(gx0 + 22, gx1, 36):
        linhas(t, lambda d, xx=xx: d.line((xx, gy0 + 44, xx, gy1), fill=(30, 22, 18, 200), width=2))
    pintar(t, P([(gx0 - 26, gy0 + 50), ((gx0 + gx1) / 2, gy0 - 36), (gx1 + 26, gy0 + 50)]), (96, 104, 114), tex="metal", seed=13, ao=0.3,
           contorno=3, var=0.12, gasto=0.3)
    pintar(t, R((gx0 + 30, gy0 + 100, gx0 + 110, gy1 - 4)), (12, 10, 10), ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((gx1 - 90 + k * 20, gy0 + 90, gx1 - 90 + k * 20, gy1 - 30), fill=(150, 160, 170, 140), width=1) for k in range(5)]
           + [d.line((gx1 - 90, gy0 + 90 + k * 26, gx1 - 10, gy0 + 90 + k * 26), fill=(150, 160, 170, 140), width=1) for k in range(5)])
    if not manha:
        luz(t, (gx0 + gx1) / 2, gy0 + 20, 220, (140, 170, 255), 0.12)
    # balde de zinco e bacia
    pintar(t, E((520, 1130, 650, 1176)), (14, 22, 22), ao=0.0, contorno=0)
    pintar(t, P([(540, 1020), (630, 1020), (640, 1150), (530, 1150)]), (118, 126, 134), tex="metal", seed=43, ao=0.35, contorno=3, gasto=0.4)
    pintar(t, E((536, 1006, 634, 1036)), (40, 48, 56), ao=0.2, contorno=2)
    neblina(t, 880, 1010, cor=(96, 120, 160) if not manha else (200, 196, 192), k=0.4, seed=44)
    neblina(t, 1060, 1260, cor=(80, 100, 140) if not manha else (186, 184, 180), k=0.22, seed=45)
    capim_faixa(t, 960, 1290, 1500, 46, alt=(40, 120),
                cores=None if not manha else [(40, 60, 48, 255), (58, 80, 60, 255), (84, 106, 80, 255), (120, 138, 108, 255), (150, 160, 130, 255)])
    if not manha:
        vagalumes(t, (200, 880, 1500, 1200), 16, 47)
    if manha:                                                         # banco de madeira onde elas sentam (assento 1040)
        bx0, bx1, sy = 1180, 1740, 1040
        pintar(t, E((bx0 - 20, 1160, bx1 + 30, 1210)), (30, 38, 32), ao=0.0, contorno=0)
        for lx_ in (bx0 + 24, bx1 - 56):
            pintar(t, R((lx_, sy, lx_ + 32, 1190), 4), (96, 70, 48), tex="madeira_v", seed=61, ao=0.3, contorno=3, gasto=0.3)
        pintar(t, R((bx0, sy - 6, bx1, sy + 36), 6), (130, 96, 64), cor2=(98, 70, 48), tex="madeira", seed=62, ao=0.3, contorno=3, var=0.16, gasto=0.4)
        pintar(t, R((bx0 + 14, sy - 130, bx1 - 14, sy - 100), 6), (118, 86, 58), tex="madeira", seed=63, ao=0.3, contorno=3, gasto=0.4)
        for xx in (bx0 + 70, bx1 - 70):
            pintar(t, R((xx, sy - 100, xx + 18, sy - 6)), (96, 70, 48), tex="madeira_v", seed=64, ao=0.2, contorno=2)
    grade(t, k=0.9 if not manha else 0.5)
    bloom(t, 175, 36, 0.5)
    vinheta(t, 0.3)
    grao(t, 4, 48)
    salva_fundo(t, nome + "_fundo")
    if manha:
        return

    # mamoeiro e bananeiras (camada de natureza mais perto que o muro): sprite
    t2 = Tela(W, H, (0, 0, 0))
    ms = []
    for k, (bx, by, alt_) in enumerate(((420, 1100, 620), (610, 1120, 480), (150, 1140, 520))):
        tronco = P([(bx - 16, by), (bx + 16, by), (bx + 11, by - alt_), (bx - 11, by - alt_)])
        pintar(t2, tronco, (86, 94, 76) if k != 1 else (56, 78, 52), tex="tecido", seed=55 + k, lado=0.4, ao=0.3, contorno=3, var=0.2)
        ms.append(tronco)
        for j in range(9 if k != 1 else 7):                                           # folhas largas (mamão: palmadas; banana: compridas)
            ang = math.radians(-170 + j * (340 / 8 if k != 1 else 26))
            L = alt_ * (0.36 if k != 1 else 0.55)
            ex, ey = bx + math.cos(ang) * L, by - alt_ + math.sin(ang) * L * 0.55 + L * 0.28 * abs(math.cos(ang))
            mx_, my_ = (bx + ex) / 2, by - alt_ + math.sin(ang) * L * 0.5 - 40
            f = P([(bx, by - alt_), (mx_ - 12, my_ - 24), (ex, ey), (mx_ + 12, my_ + 26)])
            pintar(t2, f, (40 + 8 * j % 30, 92 + 6 * j, 66), cor2=(24, 60, 44), tex="tecido", seed=57 + j + k, ao=0.25, contorno=2, var=0.2, lado=0.5)
            ms.append(f)
    luz(t2, lx - 300, 500, 300, (150, 190, 255), 0.18, ry=360)
    escurecer(t2, 0.7, (0.86, 0.94, 1.08))
    grade(t2)
    _sprite(t2, ms, "quintal16_arvores", blur=3)

    # capim alto na frente (primeiro plano, desfocado)
    t3 = Tela(W, H, (0, 0, 0))
    rng = np.random.default_rng(61)
    mk = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mk)
    cores = [(20, 40, 36), (30, 58, 48), (46, 82, 70), (84, 118, 112)]
    pesos = np.array([3, 3, 2, 1.0])
    pesos /= pesos.sum()
    lams = []
    for _ in range(1100):
        x = rng.uniform(0, W)
        y = rng.uniform(1230, 1300)
        a = rng.uniform(70, 190) * (0.7 + 0.6 * (y - 1230) / 70)
        c = cores[int(rng.choice(4, p=pesos))]
        dx = rng.uniform(-1, 1) * a * 0.3
        w_ = int(rng.integers(4, 8))
        pts = [(x, y), (x + dx * 0.4, y - a * 0.55), (x + dx, y - a)]
        dm.line(pts, fill=255, width=w_, joint="curve")
        lams.append((pts, c, w_))
    linhas(t3, lambda d: [d.line(p_, fill=c_ + (255,), width=w2, joint="curve") for p_, c_, w2 in lams])
    escurecer(t3, 0.8, (0.9, 0.96, 1.08))
    _sprite(t3, [mk], "quintal16_capim", blur=0)

    # moldura da janela do quarto (para os planos "de fora": caixilho, cortina de renda nas laterais, peitoril)
    t4 = Tela(W, H, (0, 0, 0))
    ms = []
    fx0, fx1 = 330, 2000
    for box in ((0, 0, fx0, H), (fx1, 0, W, H), (0, 0, W, 90), (0, 1210, W, H)):
        m = R(box)
        pintar(t4, m, (206, 200, 186), cor2=(170, 164, 152), tex="madeira", seed=71, ao=0.3, contorno=4, var=0.12, gasto=0.4)
        ms.append(m)
    for lado, x0_, x1_ in ((-1, fx0 - 10, fx0 + 240), (1, fx1 - 240, fx1 + 10)):
        pts = [(x0_, 90), (x1_, 90), (x1_ - lado * 70, 700), (x1_ - lado * 40, 1210), (x0_, 1210)]
        pintar(t4, P(pts), (226, 224, 232), cor2=(190, 192, 210), tex="tecido", seed=76 + lado, ao=0.15, contorno=0, var=0.1)
        cm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cm).polygon(pts, fill=125)
        ms.append(cm)
    escurecer(t4, 0.62, (0.86, 0.92, 1.1))
    grao(t4, 3, 78)
    _sprite(t4, ms, "quintal16_janela", blur=2)


# ================================================================== QUARTO DA VÓ (3h10, só o luar e o rádio-relógio)
def _cama(c, x0, x1, topo, cabeceira, seed, manta_cor):
    """cama de solteiro de lado. c = (tras, frente) (Camadas do plano). cabeceira = -1 (esquerda) ou 1 (direita)."""
    tras, frente = c
    pe = x1 if cabeceira < 0 else x0
    cab_x = x0 if cabeceira < 0 else x1
    fl = topo + 200                                                           # chão sob a cama
    tras.m(E((x0 - 20, fl - 30, x1 + 30, fl + 30), WW))
    pintar(tras.t, E((x0 - 20, fl - 28, x1 + 30, fl + 28), WW), (10, 8, 14), ao=0.0, contorno=0)
    for lx_ in (x0 + 14, x1 - 44):                                           # pernas
        m = tras.m(R((lx_, topo + 120, lx_ + 30, fl), 4, WW))
        pintar(tras.t, m, (80, 56, 40), tex="madeira_v", seed=seed + 1, ao=0.3, contorno=3)
    m = tras.m(R((x0, topo + 60, x1, topo + 128), 6, WW))                    # estrado
    pintar(tras.t, m, (104, 72, 50), cor2=(70, 48, 36), tex="madeira", seed=seed + 2, ao=0.35, contorno=3, var=0.14, gasto=0.3)
    m = tras.m(R((x0 + 8, topo, x1 - 8, topo + 70), 14, WW))                 # colchão
    pintar(tras.t, m, (226, 222, 208), cor2=(190, 186, 176), tex="tecido", seed=seed + 3, ao=0.35, contorno=3, var=0.1)
    hx0, hx1 = (cab_x, cab_x + 62) if cabeceira < 0 else (cab_x - 62, cab_x)  # cabeceira de madeira com entalhe
    m = tras.m(R((hx0, topo - 250, hx1, fl), 18, WW))
    pintar(tras.t, m, (96, 64, 44), cor2=(64, 42, 32), tex="madeira_v", seed=seed + 4, ao=0.4, contorno=4, var=0.16, gasto=0.4)
    m = tras.m(E((hx0 - 14, topo - 290, hx1 + 14, topo - 220), WW))
    pintar(tras.t, m, (110, 74, 50), tex="madeira", seed=seed + 5, ao=0.3, contorno=3)
    pl = (cab_x + 70, cab_x + 250) if cabeceira < 0 else (cab_x - 250, cab_x - 70)   # travesseiro
    m = tras.m(R((pl[0], topo - 88, pl[1], topo + 8), 40, WW))
    pintar(tras.t, m, (238, 236, 228), cor2=(204, 202, 198), tex="tecido", seed=seed + 6, ao=0.4, contorno=3, var=0.08, lado=0.3)
    fx0, fx1 = (pe - 56, pe) if cabeceira < 0 else (pe, pe + 56)             # pé da cama + colcha com a barra caída
    m = frente.m(R((fx0, topo - 90, fx1, fl), 14, WW))
    pintar(frente.t, m, (96, 64, 44), cor2=(64, 42, 32), tex="madeira_v", seed=seed + 7, ao=0.4, contorno=4, var=0.16, gasto=0.4)
    a, b = (pl[0] + 20, pe - 20) if cabeceira < 0 else (pe + 20, pl[1] - 20)
    xs = np.linspace(a, b, 14)
    topo_y = [topo - 22 + 8 * math.sin(i * 1.1) for i, _ in enumerate(xs)]
    pts = [(x, y) for x, y in zip(xs, topo_y)] + [(b, topo + 100), (a, topo + 100)]
    base = frente.m(P(pts, WW))
    pintar(frente.t, base, manta_cor, tex="tecido", seed=seed + 8, ao=0.35, contorno=3, var=0.22, gasto=0.2, grad=(1.15, 0.78))
    bx = [x for x in np.linspace(a, b, 8)]
    for i in range(len(bx) - 1):
        for j in range(3):
            cor = [(184, 130, 60), (70, 110, 120), (200, 190, 150), (140, 60, 70)][(i + j) % 4]
            yy = topo + 6 + j * 30
            q = P([(bx[i] + 3, yy), (bx[i + 1] - 3, yy), (bx[i + 1] - 3, yy + 26), (bx[i] + 3, yy + 26)], WW)
            q2 = Image.fromarray(np.minimum(np.asarray(q), np.asarray(base)))
            pintar(frente.t, q2, cor, tex="tecido", seed=seed + 20 + i * 3 + j, ao=0.2, contorno=0, var=0.2)
    dobra = frente.m(R((a, topo - 24, b, topo - 4), 6, WW))                  # barra do lençol virada
    pintar(frente.t, Image.fromarray(np.minimum(np.asarray(dobra), np.asarray(base))), (232, 228, 214), tex="tecido", seed=seed + 9, ao=0.3,
           contorno=2, var=0.08)


def quarto16():
    t = Tela(W, H, (40, 44, 70))
    jx0, jy0, jx1, jy1 = QT_JAN
    vx0, vy0, vx1, vy1 = QT_VIDRO
    piso = QT_PISO
    pintar(t, R((0, 0, W, piso)), (104, 112, 146), cor2=(76, 84, 118), tex="papel_parede", seed=1, escala=1.2, ao=0.0, contorno=0, var=0.1,
           gasto=0.3, grad=(1.05, 0.9))
    pintar(t, R((0, 650, W, piso)), (62, 68, 100), cor2=(48, 52, 80), tex="madeira_v", seed=2, ao=0.0, contorno=0, var=0.1, grad=(1.0, 0.85))
    pintar(t, R((0, 640, W, 664)), (190, 186, 178), cor2=(150, 146, 144), tex="madeira", seed=3, ao=0.2, contorno=2)
    pintar(t, R((0, piso - 22, W, piso + 12)), (200, 196, 188), tex="madeira", seed=4, ao=0.2, contorno=2)
    pintar(t, R((0, 0, W, 40)), (150, 130, 110), cor2=(110, 94, 80), tex="madeira", seed=5, ao=0.0, contorno=0, var=0.14)   # forro no alto
    for x in range(0, W, 74):
        linhas(t, lambda d, x=x: d.line((x, 0, x, 40), fill=(60, 44, 34, 200), width=2))
    # o quintal dentro do vidro: recorte do quintal16 reduzido
    q = Image.open(os.path.join(OUT, "quintal16_fundo.png")).convert("RGB").crop(QU_CROP).resize((vx1 - vx0, vy1 - vy0), Image.LANCZOS)
    t.a[vy0:vy1, vx0:vx1] = np.asarray(q, np.float32) * np.array((0.86, 0.94, 1.08), np.float32)
    # criado-mudo + rádio-relógio
    cx0, cx1 = 1190, 1440
    sombra(t, R((cx0 - 10, 790, cx1 + 10, 1000)), 14, 8, 16, 0.5)
    pintar(t, R((cx0, 800, cx1, 988), 6), (100, 70, 48), cor2=(66, 44, 34), tex="madeira", seed=11, lado=-0.3, ao=0.35, contorno=3, var=0.14, gasto=0.4)
    pintar(t, R((cx0 - 14, 782, cx1 + 14, 812), 6), (130, 92, 62), tex="madeira", seed=12, ao=0.25, contorno=3, gasto=0.3)
    pintar(t, R((cx0 + 18, 830, cx1 - 18, 900), 6), (86, 58, 40), tex="madeira", seed=13, ao=0.4, contorno=3)
    pintar(t, E((cx0 + 115, 858, cx0 + 135, 874)), (190, 160, 90), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((cx0 + 18, 916, cx1 - 18, 976), 6), (86, 58, 40), tex="madeira", seed=14, ao=0.4, contorno=3)
    rx0, rx1 = 1240, 1400
    pintar(t, R((rx0, 706, rx1, 782), 10), (44, 40, 40), cor2=(26, 22, 22), tex="metal", seed=15, ao=0.3, contorno=3)
    pintar(t, R((rx0 + 16, 716, rx1 - 16, 758), 4), (30, 4, 4), ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((rx1 - 16, 706, rx1 + 16, 650), fill=(120, 120, 126, 255), width=3), d.ellipse((rx0 + 12, 766, rx0 + 20, 774), fill=(255, 70, 50, 255))])
    pintar(t, P([(cx0 + 4, 782), (cx0 + 36, 782), (cx0 + 32, 736), (cx0 + 8, 736)]), (180, 210, 230), ao=0.2, contorno=2, var=0.05)     # copo d'água
    linhas(t, lambda d: d.line((cx0 + 8, 752, cx0 + 32, 752), fill=(220, 236, 250, 200), width=2))
    # santo na parede da cama da vó (moldura entalhada, vela na prateleira)
    quadro(t, [(560, 250), (730, 250), (730, 500), (560, 500)], moldura=(96, 64, 44), conteudo="santo", seed=16)
    pintar(t, R((540, 516, 750, 534), 4), (110, 76, 52), tex="madeira", ao=0.2, contorno=2)
    pintar(t, R((640, 470, 654, 514)), (236, 232, 214), ao=0.1, contorno=2)
    luz(t, 647, 466, 46, (255, 150, 70), 0.55)
    linhas(t, lambda d: d.line((645, 534, 645, 570), fill=(70, 50, 36, 255), width=3))
    # chapéu de palha da vó, calendário, quadro de paisagem
    linhas(t, lambda d: d.line((900, 220, 900, 250), fill=(60, 44, 34, 255), width=4))
    pintar(t, E((830, 250, 970, 296)), (206, 176, 112), tex="tecido", seed=18, escala=0.6, ao=0.3, contorno=3, var=0.2)
    pintar(t, E((860, 228, 940, 274)), (196, 164, 100), tex="tecido", seed=19, escala=0.6, ao=0.3, contorno=3, var=0.2)
    pintar(t, R((870, 252, 930, 262)), (150, 50, 50), ao=0.1, contorno=1)
    quadro(t, [(1790, 250), (1960, 250), (1960, 440), (1790, 440)], moldura=(80, 56, 40), conteudo="foto", seed=20)
    pintar(t, R((2060, 300, 2140, 420), 3), (226, 220, 200), tex="papel", ao=0.3, contorno=2)                                  # calendário
    pintar(t, R((2060, 300, 2140, 336), 3), (150, 50, 50), ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((2068, 350 + k * 14, 2132, 350 + k * 14), fill=(110, 100, 90, 255), width=1) for k in range(5)])
    # a porta do quarto: vão escuro (o corredor), batente e dobradiças; a folha é uma camada à parte
    p0, p1, p2, p3 = QT_PORTA
    pintar(t, R((p0 - 24, p2 - 24, p1 + 24, p3)), (200, 192, 178), tex="madeira", seed=21, ao=0.3, contorno=3, var=0.12, gasto=0.3)
    pintar(t, R((p0, p2, p1, p3)), (8, 10, 20), cor2=(16, 20, 38), ao=0.0, contorno=0)
    luz(t, (p0 + p1) / 2, p3 - 40, 160, (70, 100, 190), 0.14, ry=40)
    # piso de tábua corrida, tapete trançado, luar da janela no chão
    pintar(t, R((0, piso + 12, W, H)), (118, 82, 58), cor2=(54, 36, 30), tex="madeira", seed=22, escala=1.3, grad=(1.0, 0.72), ao=0.0, contorno=0,
           var=0.2, gasto=0.4)
    linhas(t, lambda d: [d.line((x, piso + 12, 1344 + (x - 1344) * 3.0, H), fill=(54, 34, 26, 150), width=3) for x in range(-1400, W + 1400, 140)]
           + [d.line((0, y, W, y), fill=(54, 34, 26, 60), width=2) for y in (960, 1030, 1110, 1200)])
    pintar(t, P([(760, 1040), (1560, 1040), (1700, 1250), (640, 1250)]), (130, 76, 64), cor2=(86, 46, 50), tex="tapete", seed=23, escala=0.8, ao=0.2,
           contorno=3, var=0.25, gasto=0.3)
    linhas(t, lambda d: [d.polygon([(780 - k * 8, 1056 + k * 16), (1540 + k * 8, 1056 + k * 16), (1670 + k * 10, 1236 - k * 12), (670 - k * 10, 1236 - k * 12)],
                                   outline=(210, 190, 150, 150), width=3) for k in (0, 1)])
    luzp = Image.new("L", (W, H), 0)
    ImageDraw.Draw(luzp).polygon([(vx0, piso + 12), (vx1, piso + 12), (1300, 1290), (560, 1290)], fill=62)
    ImageDraw.Draw(luzp).line((1340, piso + 12, 930, 1290), fill=0, width=22)
    lp = np.asarray(luzp.filter(ImageFilter.GaussianBlur(14)), np.float32)[..., None] / 255
    t.a = t.a + lp * np.array((150, 180, 255), np.float32) * 0.55
    for xx in (1030, 1086):                                                                       # chinelos
        pintar(t, E((xx, 1060, xx + 50, 1092)), (200, 70, 60), tex="tecido", ao=0.3, contorno=2)
    # luzes: luar, vermelho do rádio, vela do santo, bloom
    luz(t, 1340, 430, 640, (140, 170, 250), 0.38, ry=520)
    luz(t, 1320, 745, 240, (255, 50, 40), 0.3, ry=120)
    luz(t, 1320, 960, 420, (255, 50, 40), 0.09, ry=70)
    luz(t, 647, 470, 280, (255, 140, 70), 0.13)
    escurecer(t, 0.9, (0.9, 0.95, 1.08))
    grade(t, k=0.9)
    bloom(t, 170, 30, 0.5)
    vinheta(t, 0.35)
    grao(t, 4, 24)
    salva_fundo(t, "quarto16_fundo")

    # camas (camadas do plano dos bonecos): a da vó à esquerda, a da Duda à direita
    def fim(x):
        return lambda tt: (escurecer(tt, 0.82, (0.88, 0.94, 1.1)), luz(tt, x, 850, 400, (140, 170, 250), 0.14, ry=160), grade(tt))
    cv = (Camada(), Camada())
    _cama(cv, QT_CAMA_V[0], QT_CAMA_V[1], QT_CAMA_V[2], -1, 100, (150, 66, 74))
    for nome, c in zip(("qt_cama_v_tras", "qt_cama_v_manta"), cv):
        c.salvar(nome, fim(700))
    cd = (Camada(), Camada())
    _cama(cd, QT_CAMA_D[0], QT_CAMA_D[1], QT_CAMA_D[2], 1, 200, (70, 100, 130))
    for nome, c in zip(("qt_cama_d_tras", "qt_cama_d_manta"), cd):
        c.salvar(nome, fim(2000))

    # janela por cima do quintal: caixilho, divisória, cortina de voile (translúcida) e reflexo do vidro (d = 1.3)
    t2 = Tela(W, H, (0, 0, 0))
    ms = []
    for box in ((jx0, jy0, jx1, vy0), (jx0, vy1, jx1, jy1), (jx0, jy0, vx0, jy1), (vx1, jy0, jx1, jy1), ((vx0 + vx1) // 2 - 8, vy0, (vx0 + vx1) // 2 + 8, vy1)):
        m = R(box)
        pintar(t2, m, (206, 200, 188), cor2=(160, 154, 146), tex="madeira", seed=31, ao=0.3, contorno=3, var=0.12, gasto=0.4)
        ms.append(m)
    m = R((jx0 - 24, jy1, jx1 + 24, jy1 + 30), 4)
    pintar(t2, m, (196, 188, 172), tex="madeira", seed=32, ao=0.3, contorno=3)
    ms.append(m)
    vo = Image.new("L", (W, H), 0)
    dvo = ImageDraw.Draw(vo)
    for pts in ([(vx0 - 6, vy0 - 6), (vx0 + 90, vy0 - 6), (vx0 + 44, vy1), (vx0 - 6, vy1)], [(vx1 + 6, vy0 - 6), (vx1 - 90, vy0 - 6), (vx1 - 44, vy1), (vx1 + 6, vy1)]):
        dvo.polygon(pts, fill=150)
        pintar(t2, P(pts), (226, 228, 240), tex="tecido", seed=33 + pts[0][0], ao=0, contorno=0, var=0.1)
    ms.append(vo)
    pintar(t2, R((jx0 - 34, jy0 - 40, jx1 + 34, jy0 - 16), 5), (80, 56, 40), tex="madeira", ao=0.2, contorno=2)       # varão
    ms.append(R((jx0 - 34, jy0 - 40, jx1 + 34, jy0 - 16), 5))
    gl = Image.new("L", (W, H), 0)
    ImageDraw.Draw(gl).polygon([(vx0 + 80, vy0), (vx0 + 170, vy0), (vx0 + 30, vy1), (vx0, vy1 - 90)], fill=26)
    linhas(t2, lambda d: d.polygon([(vx0 + 80, vy0), (vx0 + 170, vy0), (vx0 + 30, vy1), (vx0, vy1 - 90)], fill=(200, 220, 255, 255)))
    ms.append(gl)
    escurecer(t2, 0.82, (0.88, 0.94, 1.1))
    luz(t2, 1340, 430, 300, (140, 170, 250), 0.1)
    grao(t2, 3, 35)
    _sprite(t2, ms, "quarto16_janela", blur=0)

    # mosquiteiro (translúcido) da cama da Duda
    t3 = Tela(W, H, (232, 238, 255))
    mk = Image.new("L", (W, H), 0)
    dk = ImageDraw.Draw(mk)
    dobras = []
    cx_, x0_, x1_ = 1995, 1690, 2300
    dk.polygon([(cx_ - 20, 120), (cx_ + 20, 120), (x1_, 1010), (x0_, 1010)], fill=34)
    for k in range(1, 12):
        xe = x0_ + (x1_ - x0_) * k / 12
        dobras.append(((cx_ + (xe - cx_) * 0.06, 130), (xe, 1006)))
    dk.ellipse((cx_ - 24, 100, cx_ + 24, 142), fill=210)
    dk.line((cx_, 0, cx_, 110), fill=200, width=4)
    dk.line((x0_, 1010, x1_, 1010), fill=120, width=6)
    for a_, b_ in dobras:
        dk.line((*a_, *b_), fill=38, width=3)
    linhas(t3, lambda d: [d.line((*a_, *b_), fill=(250, 252, 255, 255), width=4) for a_, b_ in dobras])
    escurecer(t3, 0.8, (0.88, 0.94, 1.1))
    _sprite(t3, [mk], "quarto16_mosq", blur=0)

    # a folha da porta do quarto (camada à parte: abre, fecha, treme)
    t4 = Tela(W, H, (0, 0, 0))
    lf = R((p0, p2, p1, p3))
    pintar(t4, lf, (110, 76, 52), cor2=(78, 52, 38), tex="madeira_v", seed=24, lado=0.4, ao=0.35, contorno=4, var=0.16, gasto=0.4)
    for (a0, b0, a1, b1) in ((p0 + 34, p2 + 40, p1 - 34, p2 + 270), (p0 + 34, p2 + 310, p1 - 34, p3 - 60)):
        pintar(t4, R((a0, b0, a1, b1), 4), (96, 64, 44), cor2=(70, 46, 34), tex="madeira_v", seed=25, ao=0.5, contorno=3)
    pintar(t4, E((p1 - 52, 540, p1 - 22, 570)), (196, 168, 90), tex="metal", ao=0.2, contorno=2)                            # maçaneta
    pintar(t4, R((p1 - 40, 524, p1 - 34, 586)), (170, 146, 80), ao=0.1, contorno=1)
    escurecer(t4, 0.85, (0.9, 0.95, 1.1))
    _sprite(t4, [lf], "qt_porta_folha", blur=0)


# ================================================================== FORRO DE MADEIRA VISTO DE BAIXO (a cena do telhado)
def forro16():
    t = Tela(W, H, (40, 30, 26))
    vx, vy = 1344, 520
    pintar(t, R((0, 0, W, H)), (112, 84, 62), cor2=(60, 44, 36), tex="madeira", seed=1, escala=1.4, ao=0.0, contorno=0, var=0.22, gasto=0.5, grad=(1.1, 0.7))

    def tabuas(d):
        for k in range(-30, 31):
            xe = vx + k * 120
            d.line((vx + (xe - vx) * 0.05, vy, xe + (xe - vx) * 2.2, H + 400), fill=(30, 20, 16, 220), width=4)
        for k in range(1, 7):
            y = vy + (H - vy) * (k / 7) ** 1.6
            d.line((0, y, W, y), fill=(30, 20, 16, 160), width=3)
    linhas(t, tabuas)
    for yb in (330, 760):                                                      # vigas escuras
        pintar(t, R((0, yb, W, yb + 60)), (70, 48, 34), tex="madeira", seed=yb, ao=0.4, contorno=3, var=0.18, gasto=0.5)
    # frestas de luar entre as telhas (manchas claras azuladas no forro) e manchas de umidade
    rng = np.random.default_rng(5)
    for k in range(14):
        x, y = rng.uniform(100, W - 100), rng.uniform(60, H - 60)
        luz(t, x, y, rng.uniform(10, 18), (150, 180, 255), rng.uniform(0.5, 0.9), ry=rng.uniform(40, 90))
    for k in range(5):
        pintar(t, E((rng.uniform(100, W - 300), rng.uniform(60, H - 200), 0, 0)[:2] + (0, 0)) if False else E((300 + k * 450, 200 + (k % 2) * 380, 500 + k * 450, 330 + (k % 2) * 380)),
               (70, 56, 46), tex="reboco", seed=k, ao=0.0, contorno=0, var=0.3)
    # o soquete do ventilador, apagado
    pintar(t, E((1290, 560, 1400, 610)), (80, 70, 66), tex="metal", ao=0.3, contorno=3)
    pintar(t, E((1310, 590, 1380, 640)), (196, 188, 160), ao=0.3, contorno=3)
    luz(t, 1344, 700, 700, (150, 180, 255), 0.12, ry=400)
    escurecer(t, 0.72, (0.86, 0.92, 1.1))
    grade(t)
    bloom(t, 170, 30, 0.5)
    vinheta(t, 0.45)
    grao(t, 4, 6)
    salva_fundo(t, "forro16_fundo")


# ================================================================== CORREDOR (visto de lado): porta da frente à esquerda, cozinha à direita
def _relogio_parede(t, cx, cy, r, seed):
    """caixa do relógio de parede de madeira com o mostrador e os números (os ponteiros são desenhados no visual.py)"""
    pintar(t, E((cx - r - 16, cy - r - 16, cx + r + 16, cy + r + 16)), (84, 56, 40), tex="madeira", seed=seed, ao=0.3, contorno=3, var=0.14, gasto=0.3)
    pintar(t, E((cx - r, cy - r, cx + r, cy + r)), (226, 220, 200), cor2=(190, 184, 166), ao=0.3, contorno=3, var=0.08)

    def marc(d):
        for k in range(12):
            a = k * math.pi / 6
            d.line((cx + math.sin(a) * r * 0.82, cy - math.cos(a) * r * 0.82, cx + math.sin(a) * r * 0.94, cy - math.cos(a) * r * 0.94),
                   fill=(40, 30, 26, 255), width=4 if k % 3 == 0 else 2)
    linhas(t, marc)


def corredor16():
    t = Tela(W, H, (40, 36, 40))
    piso = CO_PISO
    pintar(t, R((0, 0, W, piso)), (118, 114, 100), cor2=(84, 80, 72), tex="papel_parede", seed=1, escala=1.3, ao=0.0, contorno=0, var=0.1, gasto=0.4,
           grad=(1.05, 0.9))
    pintar(t, R((0, 640, W, piso)), (76, 60, 52), cor2=(58, 46, 42), tex="madeira_v", seed=2, ao=0.0, contorno=0, var=0.12, grad=(1.0, 0.85), gasto=0.3)
    pintar(t, R((0, 630, W, 656)), (176, 170, 160), tex="madeira", seed=3, ao=0.2, contorno=2)
    pintar(t, R((0, piso - 24, W, piso + 12)), (190, 184, 172), tex="madeira", seed=4, ao=0.2, contorno=2)
    pintar(t, R((0, 0, W, 44)), (130, 126, 120), tex="reboco", seed=5, ao=0.0, contorno=0, var=0.1)
    # piso: tábua corrida, passadeira vermelha gasta
    pintar(t, R((0, piso + 12, W, H)), (112, 78, 56), cor2=(48, 32, 28), tex="madeira", seed=6, escala=1.4, grad=(1.0, 0.7), ao=0.0, contorno=0, var=0.2,
           gasto=0.4)
    linhas(t, lambda d: [d.line((0, y, W, y), fill=(50, 34, 28, 100), width=2) for y in (950, 1010, 1090, 1190)]
           + [d.line((x, piso + 12, x + (x - 1344) * 0.4, H), fill=(50, 34, 28, 70), width=2) for x in range(0, W, 220)])
    pintar(t, P([(420, 1010), (2080, 1010), (2150, 1130), (330, 1130)]), (120, 50, 54), cor2=(84, 38, 44), tex="tapete", seed=7, escala=0.8, ao=0.25,
           contorno=2, var=0.2, gasto=0.4)
    linhas(t, lambda d: d.polygon([(440, 1022), (2060, 1022), (2118, 1118), (372, 1118)], outline=(210, 190, 150, 130), width=3))
    # porta da frente: batente, vão com a varanda lá fora (luz azul do luar), bandeira de vidro fosco
    f0, f1, f2, f3 = CO_PF
    pintar(t, R((f0 - 26, f2 - 130, f1 + 26, f3)), (200, 192, 178), tex="madeira", seed=8, ao=0.3, contorno=3, var=0.12, gasto=0.4)
    pintar(t, R((f0, f2, f1, f3)), (30, 46, 92), cor2=(74, 102, 170), ao=0.0, contorno=0, var=0.06)                       # lá fora: varanda
    pintar(t, R((f0, 820, f1, f3)), (60, 70, 90), tex="reboco", seed=9, ao=0.1, contorno=0, var=0.12)
    pintar(t, P([(f0, 840), (f1, 840), (f1, 880), (f0, 880)]), (84, 92, 110), ao=0.1, contorno=2)
    pintar(t, R((f0 + 220, 330, f0 + 250, 840)), (150, 150, 160), tex="madeira_v", seed=10, ao=0.3, contorno=3)             # pilar da varanda
    luz(t, f0 + 160, 420, 220, (150, 180, 255), 0.5, ry=300)
    pintar(t, R((f0 + 10, 100, f1 - 10, f2 - 20)), (210, 224, 240), cor2=(150, 176, 220), tex="reboco", seed=11, ao=0.2, contorno=3, var=0.14)  # bandeira
    luz(t, (f0 + f1) / 2, 140, 220, (150, 180, 255), 0.4, ry=70)
    # aparador com abajur apagado
    ax0, ax1, atop = CO_APARADOR
    sombra(t, R((ax0, atop, ax1, piso)), 10, 8, 14, 0.5)
    pintar(t, R((ax0 - 14, atop - 22, ax1 + 14, atop + 8), 4), (126, 90, 62), tex="madeira", seed=12, ao=0.2, contorno=3)
    pintar(t, R((ax0 + 6, atop + 8, ax1 - 6, atop + 120), 4), (92, 62, 44), tex="madeira", seed=13, ao=0.35, contorno=3)
    for k in range(2):
        pintar(t, R((ax0 + 22 + k * 160, atop + 24, ax0 + 150 + k * 160, atop + 104), 4), (80, 54, 38), tex="madeira", seed=14 + k, ao=0.45, contorno=2)
    for xp in (ax0 + 8, ax1 - 30):
        pintar(t, R((xp, atop + 120, xp + 22, piso)), (76, 50, 36), tex="madeira_v", seed=16, ao=0.2, contorno=2)
    lx = ax0 + 70
    pintar(t, R((lx - 5, atop - 120, lx + 5, atop - 22)), (120, 108, 90), tex="metal", ao=0.1, contorno=1)
    pintar(t, P([(lx - 38, atop - 190), (lx + 38, atop - 190), (lx + 58, atop - 120), (lx - 58, atop - 120)]), (176, 166, 144), ao=0.15, contorno=2)   # apagado
    pintar(t, R((ax0 + 220, atop - 40, ax0 + 270, atop - 22)), (150, 120, 70), tex="madeira", ao=0.2, contorno=2)                                      # caixinha
    # relógio de parede
    rcx, rcy, rr = CO_RELOGIO
    _relogio_parede(t, rcx, rcy, rr, 17)
    # porta do quarto: batente e vão escuro (a folha é camada à parte)
    q0, q1, q2, q3 = CO_PQ
    pintar(t, R((q0 - 26, q2 - 26, q1 + 26, q3)), (200, 192, 178), tex="madeira", seed=18, ao=0.3, contorno=3, var=0.12, gasto=0.4)
    pintar(t, R((q0, q2, q1, q3)), (8, 10, 20), cor2=(18, 24, 44), ao=0.0, contorno=0)
    luz(t, (q0 + q1) / 2, q3 - 30, 160, (70, 100, 190), 0.16, ry=50)
    # quadros e planta
    quadro(t, [(560, 300), (720, 300), (720, 480), (560, 480)], conteudo="foto", seed=19)
    quadro(t, [(780, 260), (880, 260), (880, 400), (780, 400)], moldura=(70, 50, 40), conteudo="paisagem", seed=20)
    planta(t, 1020 + 640, piso + 26, 330, seed=21) if False else planta(t, 520, piso + 26, 330, seed=21)
    # entrada da cozinha à direita: arco com a cozinha azulada de luar lá dentro
    k0, k1 = CO_COZ
    pintar(t, R((k0 - 28, 120, k1 + 40, piso)), (200, 192, 178), tex="madeira", seed=22, ao=0.3, contorno=3, var=0.12, gasto=0.4)
    pintar(t, R((k0, 150, k1 + 40, piso)), (84, 104, 150), cor2=(60, 76, 118), tex="reboco", seed=23, ao=0.1, contorno=2, var=0.1)
    pintar(t, R((k0, 560, k1 + 40, piso)), (110, 126, 164), cor2=(80, 94, 130), tex="reboco", seed=24, ao=0.0, contorno=0)   # azulejo
    linhas(t, lambda d: [d.line((x, 560, x, piso), fill=(70, 84, 120, 160), width=1) for x in range(k0, k1 + 40, 30)]
           + [d.line((k0, y, k1 + 40, y), fill=(70, 84, 120, 160), width=1) for y in range(560, piso, 30)])
    pintar(t, R((k0 + 120, 640, k0 + 290, piso - 6), 4), (74, 78, 92), tex="metal", seed=25, ao=0.3, contorno=2)       # fogão ao longe
    pintar(t, R((k0 + 440, 330, k0 + 530, 730)), (84, 56, 42), tex="madeira_v", seed=26, ao=0.3, contorno=3)             # a porta de fundo, lá longe
    pintar(t, R((k0 + 480, 520, k0 + 500, 534)), (30, 30, 36), ao=0.1, contorno=1)                                        # tramela lá longe (o visual a sacode)
    linhas(t, lambda d: d.line((k0 + 485, 340, k0 + 485, 720), fill=(190, 214, 255, 255), width=2))
    luz(t, (k0 + k1) / 2, 520, 360, (110, 150, 240), 0.5, ry=420)
    luz(t, (k0 + k1) / 2, 1020, 460, (100, 140, 235), 0.34, ry=120)
    # luzes: luar azul da porta da frente, da cozinha; vermelho fraco do rádio do quarto; grade, bloom
    luz(t, 230, 1000, 400, (110, 150, 235), 0.34, ry=100)
    luz(t, 1360, 500, 700, (90, 110, 190), 0.10, ry=420)
    luz(t, 1370, 980, 360, (255, 60, 50), 0.05, ry=60)
    escurecer(t, 0.7, (0.84, 0.92, 1.14))
    neblina(t, 960, 1100, cor=(70, 86, 130), k=0.1, seed=30)
    grade(t)
    bloom(t, 150, 34, 0.7)
    vinheta(t, 0.4)
    grao(t, 4, 21)
    salva_fundo(t, "corredor16_fundo")

    # folha da porta da frente (fechada, com tramela no desenho) e folha da porta do quarto
    for nome, (a0, a1, a2, a3), seed, cor in (("co_porta_f_folha", CO_PF, 30, (108, 74, 50)), ("co_porta_q_folha", CO_PQ, 34, (110, 76, 52))):
        t4 = Tela(W, H, (0, 0, 0))
        lf = R((a0, a2, a1, a3))
        pintar(t4, lf, cor, cor2=(76, 52, 38), tex="madeira_v", seed=seed, lado=0.4, ao=0.35, contorno=4, var=0.16, gasto=0.45)
        for (x0_, y0_, x1_, y1_) in ((a0 + 34, a2 + 36, a1 - 34, a2 + 270), (a0 + 34, a2 + 310, a1 - 34, a3 - 50)):
            pintar(t4, R((x0_, y0_, x1_, y1_), 4), (96, 64, 44), cor2=(70, 46, 34), tex="madeira_v", seed=seed + 1, ao=0.5, contorno=3)
        if nome == "co_porta_f_folha":                                                                    # fechadura com espelho de latão
            pintar(t4, R((a1 - 100, 700, a1 - 52, 780), 6), (176, 150, 80), tex="metal", ao=0.2, contorno=2)
            pintar(t4, E((a1 - 84, 722, a1 - 68, 738)), (14, 10, 10), ao=0.0, contorno=0)
            pintar(t4, R((a1 - 98, 600, a1 - 66, 618), 4), (60, 60, 66), tex="metal", ao=0.2, contorno=2)       # suporte da tramela
        else:
            pintar(t4, E((a1 - 62, 540, a1 - 32, 570)), (196, 168, 90), tex="metal", ao=0.2, contorno=2)       # maçaneta
            pintar(t4, R((a1 - 50, 524, a1 - 44, 586)), (170, 146, 80), ao=0.1, contorno=1)
            pintar(t4, R((a1 - 56, 600, a1 - 36, 650), 5), (176, 150, 80), tex="metal", ao=0.2, contorno=2)     # fechadura
            pintar(t4, E((a1 - 50, 618, a1 - 42, 628)), (14, 10, 10), ao=0.0, contorno=0)
        escurecer(t4, 0.78, (0.88, 0.94, 1.12))
        _sprite(t4, [lf], nome, blur=0)


# ================================================================== COZINHA (luar azul, porta de fundo com fresta)
def cozinha16():
    t = Tela(W, H, (40, 44, 70))
    piso = CZ_PISO
    pintar(t, R((0, 0, W, piso)), (96, 110, 150), cor2=(72, 84, 122), tex="reboco", seed=1, escala=1.3, ao=0.0, contorno=0, var=0.12, gasto=0.5, grad=(1.05, 0.9))
    pintar(t, R((0, 540, W, piso)), (128, 142, 178), cor2=(96, 108, 146), ao=0.0, contorno=0, var=0.1)                                     # azulejo branco-azulado
    linhas(t, lambda d: [d.line((x, 540, x, piso), fill=(80, 92, 128, 170), width=1) for x in range(0, W, 36)]
           + [d.line((0, y, W, y), fill=(80, 92, 128, 170), width=1) for y in range(540, piso, 36)])
    pintar(t, R((0, 530, W, 548)), (168, 164, 154), tex="madeira", seed=2, ao=0.2, contorno=2)
    pintar(t, R((0, piso - 22, W, piso + 10)), (176, 172, 164), tex="madeira", seed=3, ao=0.2, contorno=2)
    pintar(t, R((0, piso + 10, W, H)), (112, 124, 160), cor2=(52, 58, 88), tex="tapete", seed=4, escala=1.5, ao=0.0, contorno=0, var=0.16, gasto=0.4, grad=(1.0, 0.72))
    # geladeira com ímãs e bilhetes
    sombra(t, R((110, 220, 370, piso)), 14, 6, 16, 0.5)
    pintar(t, R((110, 220, 370, piso), 14), (214, 216, 220), cor2=(160, 164, 176), tex="metal", seed=5, lado=-0.5, ao=0.3, contorno=3, var=0.08, gasto=0.4)
    linhas(t, lambda d: d.line((110, 520, 370, 520), fill=(60, 64, 76, 255), width=4))
    pintar(t, R((330, 290, 346, 460), 6), (120, 124, 134), tex="metal", ao=0.2, contorno=2)
    pintar(t, R((330, 560, 346, 700), 6), (120, 124, 134), tex="metal", ao=0.2, contorno=2)
    for (x, y, c) in ((150, 300, (220, 60, 60)), (200, 340, (230, 190, 60)), (260, 290, (60, 140, 220)), (170, 420, (80, 170, 100)), (280, 400, (230, 120, 60))):
        pintar(t, E((x, y, x + 26, y + 26)), c, ao=0.2, contorno=2)
    pintar(t, R((180, 330, 240, 390)), (236, 232, 210), tex="papel", ao=0.2, contorno=1)
    pintar(t, R((230, 420, 300, 480)), (240, 236, 214), tex="papel", ao=0.2, contorno=1)
    # armário suspenso e fogão com a panela de alumínio
    pintar(t, R((470, 180, 820, 420), 6), (130, 90, 62), cor2=(92, 62, 46), tex="madeira", seed=6, ao=0.35, contorno=3, var=0.14, gasto=0.4)
    linhas(t, lambda d: d.line((645, 180, 645, 420), fill=(40, 28, 22, 255), width=4))
    for xx in (620, 670):
        pintar(t, E((xx, 380, xx + 14, 394)), (190, 160, 90), ao=0.1, contorno=1)
    sombra(t, R((470, 650, 820, piso)), 10, 8, 14, 0.45)
    pintar(t, R((470, 650, 820, piso - 4), 6), (210, 212, 216), cor2=(150, 152, 164), tex="metal", seed=7, ao=0.3, contorno=3, var=0.08, gasto=0.3)
    pintar(t, R((480, 720, 810, 880), 6), (60, 62, 72), ao=0.3, contorno=3)
    pintar(t, R((470, 636, 820, 656), 4), (80, 82, 92), tex="metal", ao=0.3, contorno=2)
    for xx in (520, 600, 690, 770):
        pintar(t, E((xx - 18, 628, xx + 18, 640)), (30, 30, 34), ao=0.1, contorno=1)
    pintar(t, R((590, 560, 710, 632), 8), (176, 180, 188), cor2=(120, 124, 136), tex="metal", seed=8, ao=0.3, contorno=3)             # panela
    pintar(t, R((580, 552, 720, 568), 6), (190, 194, 200), tex="metal", ao=0.2, contorno=2)
    pintar(t, R((712, 584, 760, 596), 4), (60, 50, 44), ao=0.1, contorno=2)
    # janela com cortina de renda e luar
    wx0, wy0, wx1, wy1 = 900, 230, 1200, 600
    pintar(t, R((wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18)), (206, 200, 186), tex="madeira", seed=9, ao=0.3, contorno=3, var=0.12, gasto=0.4)
    pintar(t, R((wx0, wy0, wx1, wy1)), (14, 22, 60), cor2=(84, 104, 168), ao=0.0, contorno=0, var=0.05)
    pintar(t, E((1040, 300, 1100, 360)), (240, 240, 226), ao=0.05, contorno=0)
    luz(t, 1070, 330, 100, (150, 180, 255), 0.5)
    pintar(t, P(_silhueta(wx0, wx1, wy1, 120, 91, 24)), (14, 26, 34), ao=0.0, contorno=0)
    pintar(t, R(((wx0 + wx1) // 2 - 6, wy0, (wx0 + wx1) // 2 + 6, wy1)), (206, 200, 186), ao=0.1, contorno=2)
    for xx, w_ in ((wx0 - 8, 90), (wx1 - 82, 90)):
        pintar(t, P([(xx, wy0 - 10), (xx + w_, wy0 - 10), (xx + w_ - 20, wy1 + 20), (xx, wy1 + 20)]), (226, 226, 236), cor2=(186, 190, 210), tex="tecido", seed=92 + xx, ao=0.1,
               contorno=0, var=0.1)
    pintar(t, R((wx0 - 40, wy1 + 18, wx1 + 40, wy1 + 40), 4), (196, 188, 172), ao=0.15, contorno=2)
    # relógio de parede (os ponteiros são do visual.py)
    _relogio_parede(t, CZ_RELOGIO[0] + 160, CZ_RELOGIO[1], CZ_RELOGIO[2], 12)
    # porta de fundo: batente, folha de madeira com o buraco da tramela e a FRESTA de luar (faixa estreita aberta)
    p0, p1, p2, p3 = CZ_PORTA
    pintar(t, R((p0 - 26, p2 - 26, p1 + 26, p3)), (200, 192, 178), tex="madeira", seed=10, ao=0.3, contorno=3, var=0.12, gasto=0.4)
    pintar(t, R((p0, p2, p1, p3)), (96, 66, 46), cor2=(64, 44, 34), tex="madeira_v", seed=11, lado=0.4, ao=0.35, contorno=3, var=0.16, gasto=0.5)
    for (x0_, y0_, x1_, y1_) in ((p0 + 30, p2 + 34, p1 - 30, p2 + 250), (p0 + 30, p2 + 290, p1 - 30, p3 - 40)):
        pintar(t, R((x0_, y0_, x1_, y1_), 4), (84, 56, 40), cor2=(60, 42, 32), tex="madeira_v", seed=12, ao=0.5, contorno=3)
    fx = (p0 + p1) // 2 + 22
    linhas(t, lambda d: d.polygon([(fx - 3, p2 + 20), (fx + 3, p2 + 20), (fx + 5, p3 - 30), (fx - 5, p3 - 30)], fill=(196, 218, 255, 255)))     # a fresta
    luz(t, fx, 560, 22, (150, 190, 255), 0.7, ry=360)
    luz(t, fx + 30, p3 + 30, 140, (130, 170, 255), 0.3, ry=40)
    pintar(t, R((CZ_TRAMELA[0] - 30, CZ_TRAMELA[1] - 14, CZ_TRAMELA[0] + 22, CZ_TRAMELA[1] + 14), 3), (50, 50, 56), tex="metal", ao=0.2, contorno=2)    # guia da tramela
    pintar(t, R((p1 + 20, 700, p1 + 36, 740)), (60, 60, 66), ao=0.1, contorno=1)
    # mesa com toalha de plástico, cadeira e fruteira na ponta direita
    sombra(t, R((1960, 700, 2500, 1010)), 10, 8, 18, 0.45)
    pintar(t, P([(1930, 700), (2560, 700), (2600, 760), (1890, 760)]), (200, 200, 216), cor2=(170, 172, 196), tex="tecido", seed=13, ao=0.2, contorno=3)
    pintar(t, R((1900, 760, 2590, 900)), (186, 90, 90), cor2=(130, 56, 66), tex="tecido", seed=14, ao=0.3, contorno=3, var=0.2)
    linhas(t, lambda d: [d.line((x, 760, x + 4, 900), fill=(236, 220, 210, 150), width=3) for x in range(1900, 2590, 46)])
    for xx in (1950, 2540):
        pintar(t, R((xx, 900, xx + 26, 1030)), (96, 66, 46), tex="madeira_v", seed=15, ao=0.3, contorno=2)
    pintar(t, E((2160, 650, 2360, 706)), (190, 150, 90), tex="tecido", ao=0.3, contorno=2)
    for k, c in enumerate(((220, 90, 60), (230, 190, 60), (110, 170, 80))):
        pintar(t, E((2190 + k * 46, 624, 2236 + k * 46, 668)), c, ao=0.3, contorno=2)
    # luzes
    luz(t, 1050, 400, 480, (120, 160, 245), 0.5, ry=420)
    luz(t, 1000, 1040, 620, (110, 150, 240), 0.3, ry=140)
    luz(t, fx, 600, 160, (140, 180, 255), 0.22, ry=420)
    luz(t, 640, 520, 300, (255, 160, 90), 0.05)
    escurecer(t, 0.78, (0.86, 0.93, 1.12))
    grade(t, k=0.9)
    bloom(t, 165, 30, 0.6)
    vinheta(t, 0.35)
    grao(t, 4, 31)
    salva_fundo(t, "cozinha16_fundo")


# ================================================================== PORTA DA FRENTE DE PERTO (tramela, fechadura, bandeira, luar por baixo)
def porta16():
    t = Tela(W, H, (30, 30, 44))
    pintar(t, R((0, 0, W, 1000)), (96, 96, 98), cor2=(64, 62, 70), tex="papel_parede", seed=1, escala=1.4, ao=0.0, contorno=0, var=0.1, gasto=0.4)
    pintar(t, R((0, 0, W, 44)), (130, 126, 120), tex="reboco", seed=2, ao=0.0, contorno=0)
    x0, x1, y0, y1 = PF_PORTA
    pintar(t, R((x0 - 44, y0 - 44, x1 + 44, y1)), (204, 196, 180), tex="madeira", seed=3, ao=0.3, contorno=4, var=0.12, gasto=0.4)
    pintar(t, R((x0 - 10, 70, x1 + 10, 250)), (188, 206, 232), cor2=(110, 140, 200), tex="reboco", seed=4, ao=0.3, contorno=3, var=0.14)    # bandeira (vidro fosco)
    pintar(t, E((1090, 150, 1190, 222)), (24, 34, 66), ao=0.0, contorno=0, var=0.0)                       # silhueta do vaso lá fora (a luz vem de trás)
    pintar(t, R((1114, 118, 1166, 160), 6), (24, 34, 66), ao=0.0, contorno=0)
    linhas(t, lambda d: [d.line((x, 70, x, 250), fill=(90, 110, 150, 170), width=2) for x in range(x0 + 40, x1, 60)])
    pintar(t, R((x0, 270, x1, y1), 4), (108, 74, 50), cor2=(70, 48, 36), tex="madeira_v", seed=5, lado=0.4, ao=0.35, contorno=4, var=0.18, gasto=0.5)
    for (a, b, c, d_) in ((x0 + 60, 320, x1 - 60, 560), (x0 + 60, 620, x1 - 60, 940)):
        pintar(t, R((a, b, c, d_), 6), (92, 62, 44), cor2=(64, 44, 34), tex="madeira_v", seed=6, ao=0.5, contorno=3)
    pintar(t, R((1240, 770, 1330, 830), 6), (60, 60, 66), tex="metal", seed=7, ao=0.3, contorno=3)                  # suporte da tramela (o ferro é do visual.py)
    pintar(t, R((1262, 860, 1360, 980), 8), (176, 150, 80), cor2=(130, 108, 56), tex="metal", seed=8, ao=0.3, contorno=3)  # espelho de latão
    pintar(t, E((1298, 900, 1326, 936)), (10, 8, 8), ao=0.0, contorno=0)
    pintar(t, R((1304, 912, 1320, 940)), (10, 8, 8), ao=0.0, contorno=0)
    # chão de tábua com a luz azul do luar vazando por baixo da porta
    pintar(t, R((0, 1000, W, H)), (96, 66, 48), cor2=(36, 26, 24), tex="madeira", seed=9, escala=1.5, ao=0.0, contorno=0, var=0.2, gasto=0.4, grad=(1.0, 0.7))
    linhas(t, lambda d: [d.line((x, 1000, 1344 + (x - 1344) * 2.2, H), fill=(40, 26, 22, 170), width=3) for x in range(-800, W + 800, 160)])
    linhas(t, lambda d: d.line((x0, 1002, x1, 1002), fill=(150, 190, 255, 255), width=6))
    luz(t, (x0 + x1) / 2, 1010, 420, (120, 160, 255), 0.7, ry=36)
    luz(t, (x0 + x1) / 2, 1090, 520, (110, 150, 250), 0.3, ry=120)
    luz(t, (x0 + x1) / 2, 150, 400, (140, 170, 255), 0.4, ry=120)
    escurecer(t, 0.72, (0.86, 0.92, 1.14))
    grade(t)
    bloom(t, 160, 30, 0.6)
    vinheta(t, 0.45)
    grao(t, 4, 41)
    salva_fundo(t, "porta16_fundo")


# ================================================================== O QUINTAL VISTO PELA FRESTA DA PORTA DE FUNDO
def _lente(cx, y0, y1, larg):
    """abertura vertical em forma de lente (fina em cima e embaixo, larga no meio), meia-largura 'larg'"""
    pts = []
    n = 24
    for i in range(n + 1):
        u = i / n
        pts.append((cx - larg * math.sin(math.pi * u) ** 0.55, y0 + (y1 - y0) * u))
    for i in range(n, -1, -1):
        u = i / n
        pts.append((cx + larg * math.sin(math.pi * u) ** 0.55, y0 + (y1 - y0) * u))
    return pts


def fresta16():
    cx = WW // 2
    t = Tela(WW, H, (8, 8, 14))
    pintar(t, R((0, 0, WW, 760), 0, WW), (10, 16, 46), cor2=(84, 104, 168), grad=(1, 1), ao=0, contorno=0, var=0.05)
    luz(t, cx + 60, 330, 360, (130, 160, 240), 0.5, ry=420)
    pintar(t, E((cx + 20, 250, cx + 140, 370), WW), (238, 238, 224), cor2=(206, 210, 212), tex="reboco", ao=0.05, contorno=0, var=0.08)
    estrelas(t, 300, 60, 3)
    pintar(t, P(_silhueta(0, WW, 760, 200, 4, 40), WW), (14, 30, 32), tex="tecido", seed=4, ao=0.0, contorno=0, var=0.2)
    tijolos(Tt := t, 0, 700, WW, 960, 7, cor=(110, 60, 50), alt=44, comp=104)
    pintar(t, R((0, 684, WW, 716), 4, WW), (150, 152, 160), cor2=(108, 112, 124), tex="reboco", ao=0.3, contorno=2)
    luz(t, cx + 80, 700, 420, (170, 196, 255), 0.4, ry=50)
    pintar(t, R((0, 960, WW, H), 0, WW), (24, 44, 42), cor2=(8, 18, 18), tex="reboco", seed=6, escala=0.6, ao=0, contorno=0, var=0.25, grad=(1.1, 0.7))
    neblina(t, 900, 1100, cor=(100, 124, 170), k=0.5, seed=9)
    capim_faixa(t, 1000, 1290, 1400, 10, alt=(60, 160), x1=WW)
    neblina(t, 1100, 1290, cor=(90, 112, 160), k=0.5, seed=11)
    grade(t)
    bloom(t, 170, 30, 0.5)
    vinheta(t, 0.35)
    grao(t, 4, 12)
    t.salvar(os.path.join(OUT, "fresta16_fundo.png"))
    # moldura de madeira da porta com a abertura (lente); a velha entra por baixo dela
    mold = Tela(WW, H, (0, 0, 0))
    mk = Image.new("L", (WW, H), 255)
    ImageDraw.Draw(mk).polygon(_lente(cx, 40, 1256, 190), fill=0)
    mk = mk.filter(ImageFilter.GaussianBlur(3))
    pintar(mold, R((0, 0, WW, H), 0, WW), (46, 30, 24), cor2=(24, 16, 14), tex="madeira_v", seed=13, escala=1.2, ao=0.0, contorno=0, var=0.25,
           gasto=0.5, grad=(1.1, 0.7))
    linhas(mold, lambda d: [d.line((x, 0, x + 6, H), fill=(14, 8, 8, 200), width=4) for x in range(70, WW, 190)])
    im = Image.fromarray(np.clip(mold.a, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(mk)
    im.save(os.path.join(OUT, "fresta16_moldura.png"))
    # capim e névoa por cima dos pés da velha
    fr = Tela(WW, H, (84, 106, 150))
    mk = Image.new("L", (WW, H), 0)
    dm = ImageDraw.Draw(mk)
    rng = np.random.default_rng(15)
    cores = [(20, 40, 36), (30, 58, 48), (46, 82, 70), (84, 118, 112)]
    lams = []
    for _ in range(1500):
        x, y = rng.uniform(cx - 330, cx + 330), rng.uniform(1100, 1290)
        al = rng.uniform(70, 200)
        c = cores[int(rng.integers(0, 4))]
        dx = rng.uniform(-1, 1) * al * 0.3
        pts = [(x, y), (x + dx * 0.4, y - al * 0.55), (x + dx, y - al)]
        w_ = int(rng.integers(4, 8))
        dm.line(pts, fill=255, width=w_, joint="curve")
        lams.append((pts, c, w_))
    linhas(fr, lambda d: [d.line(p_, fill=c_ + (255,), width=w2, joint="curve") for p_, c_, w2 in lams])
    ramp = (np.clip((np.arange(H) - 1060) / 190, 0, 1) * 0.93)[:, None] * np.ones((1, WW))
    al = np.maximum(np.asarray(mk, np.float32) / 255, ramp)
    im = Image.fromarray(np.clip(fr.a, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    im.save(os.path.join(OUT, "fresta16_frente.png"))
    print("ok fresta16")


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do teto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
_CH_CASA = ((0, 1.35), (QT_PISO, 1.35), (1170, 1.04), (1296, 0.95))
C25 = dict(
    quintal=dict(fundo="quintal16_fundo", chao=((0, 2.6), (880, 1.8), (1130, 1.2), (1296, 1.0)),
                 sprites=(("quintal16_arvores", 1.55, 3), ("quintal16_capim", 0.8, 6)), desfoque=8),
    quintal_manha=dict(fundo="quintal_manha16_fundo", chao=((0, 2.6), (880, 1.8), (1130, 1.2), (1296, 1.0)),
                       sprites=(("quintal16_capim", 0.8, 6),), desfoque=8),
    quarto=dict(fundo="quarto16_fundo", chao=_CH_CASA, sprites=(("quarto16_janela", 1.3, 0), ("quarto16_mosq", 1.15, 0)), desfoque=7),
    forro=dict(fundo="forro16_fundo", chao=((0, 1.3), (1296, 1.3)), sprites=(), desfoque=6),
    corredor=dict(fundo="corredor16_fundo", chao=_CH_CASA, sprites=(), desfoque=7),
    cozinha=dict(fundo="cozinha16_fundo", chao=_CH_CASA, sprites=(), desfoque=7),
    porta=dict(fundo="porta16_fundo", chao=((0, 1.35), (1000, 1.35), (1190, 1.04), (1296, 0.95)), sprites=(), desfoque=7),
)
TODOS = dict(quintal16=quintal16, quarto16=quarto16, forro16=forro16, corredor16=corredor16, cozinha16=cozinha16, porta16=porta16, fresta16=fresta16)


def _tudo():
    quintal16()
    quintal16(True)
    for n in ("quarto16", "forro16", "corredor16", "cozinha16", "porta16", "fresta16"):
        TODOS[n]()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        _tudo()
    else:
        for n in sys.argv[1:]:
            if n == "quintal_manha16":
                quintal16(True)
            else:
                TODOS[n]()
