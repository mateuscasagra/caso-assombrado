# -*- coding: utf-8 -*-
"""Cenários do episódio, desenhados 100% em código e em CAMADAS para o motor 2.5D (nada de Figma ou imagem de IA).
O formato vem do config_ep.py:
  Short: plano dos bonecos 1296x2304 (fundo 1536 de largura, a câmera anda)
  longo: plano dos bonecos 2304x1296 (fundo 2688 de largura)
Acabamento da regra 46: textura e variação de cor em tudo, várias luzes coloridas, grade de cor, bloom, natureza em camadas com luar.

Cada cenário sai em pedaços com profundidade própria, descritos em C25 (no fim deste arquivo):
  fundo: paredes + chão; "chao" diz a profundidade de cada altura do fundo (1 = plano dos bonecos, maior = mais longe)
  sprites: (nome, d, desfoque) peças soltas na frente ou atrás (d < 1 = primeiro plano, passa rápido quando a câmera anda)
  camadas do plano dos bonecos (mesa, cadeira...): PNG do tamanho do plano, entram em visual.py como dict(layer=..., d25=...)

EXEMPLO do modelo (troque pelo cenário do episódio):
  Short: corredor25 (corredor do apartamento, vão aceso da cozinha) e cozinha25 (mãe e o Outro à mesa)
  longo: sala16 (sala ao entardecer: janela com lua e árvores em camadas, porta da frente, vão aceso da cozinha)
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
WW, H = (1296, 2304) if CURTO else (2304, 1296)     # plano dos bonecos
W = 1536 if CURTO else 2688                          # fundo mais largo (a câmera anda)
LINE = (22, 16, 14)

# ------------------------------------------------------------------ pontos usados pelo visual.py (exemplo do Short)
CO_VP = (720, 1080)                 # corredor: ponto de fuga
CO_FIM = (520, 760, 920, 1400)      # parede do fundo do corredor
CO_VAO = (600, 880, 840, 1400)      # vão aceso da cozinha (lá no fundo)
CO_CHAO = 2080                      # pés de quem está no corredor (perto da câmera)
CZ_PISO = 1450                      # cozinha: rodapé da parede do fundo
CZ_MESA = (110, 1190, 1540, 1640, 1850)   # mesa: x0, x1, fundo do tampo, frente do tampo, barra da toalha
CZ_MAE = (520, 1665)                # assento da mãe (de frente, atrás da mesa)
CZ_OUTRO = (880, 2010)              # assento do Outro (de costas, na frente da mesa)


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


def quadro(t, pts, moldura=(120, 86, 52), conteudo="foto", seed=0):
    """quadro na parede (pts = 4 cantos, já em perspectiva)"""
    sombra(t, P(pts), 8, 10, 10, 0.35)
    pintar(t, P(pts), moldura, tex="madeira", seed=seed, ao=0.3, contorno=3)
    cx = sum(p[0] for p in pts) / 4
    cy = sum(p[1] for p in pts) / 4
    ib = [(cx + (x - cx) * 0.8, cy + (y - cy) * 0.8) for x, y in pts]
    if conteudo == "foto":                      # foto de família: mãe e filho
        pintar(t, P(ib), (170, 196, 214), cor2=(120, 150, 110), ao=0.2, contorno=2)
        xs = [p[0] for p in ib]
        ys = [p[1] for p in ib]
        w_, h_ = max(xs) - min(xs), max(ys) - min(ys)
        for dx, cor, cab, rr in ((-0.18, (238, 202, 172), (64, 40, 28), 0.075), (0.18, (242, 210, 182), (30, 22, 18), 0.065)):
            hx, base = cx + dx * w_, cy + h_ * 0.3
            r_ = h_ * rr
            pintar(t, R((hx - r_ * 1.3, base - r_ * 2.0, hx + r_ * 1.3, base), 6), (150, 44, 62) if dx < 0 else (236, 236, 232), ao=0.2, contorno=2)
            pintar(t, E((hx - r_, base - r_ * 4.0, hx + r_, base - r_ * 2.0)), cor, ao=0.15, contorno=2)
            pintar(t, E((hx - r_ * 1.05, base - r_ * 4.15, hx + r_ * 1.05, base - r_ * 3.2)), cab, ao=0.1, contorno=0)
    else:                                       # paisagem
        pintar(t, P(ib), (120, 170, 210), cor2=(220, 190, 120), ao=0.2, contorno=2)
        xs = [p[0] for p in ib]
        ys = [p[1] for p in ib]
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


# ================================================================== CORREDOR DO APARTAMENTO (de dia, voltando da escola)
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
    t = Tela(W, H, (60, 50, 44))
    # teto
    pintar(t, P([(-400, -600), (W + 400, -600), (ex1, ey0), (ex0, ey0)]), (176, 166, 150), cor2=(150, 138, 122), tex="reboco", seed=1,
           ao=0.0, contorno=0, var=0.05)
    pintar(t, E((vx - 110, 330, vx + 110, 396)), (236, 230, 214), ao=0.2, contorno=2, var=0.05)      # plafon (apagado, é de dia)
    # paredes laterais (reboco pintado, mais escuras longe da cozinha)
    pintar(t, P([(-400, -600), (ex0, ey0), (ex0, ey1), (-400, 2760)]), (168, 146, 120), cor2=(140, 118, 96), tex="reboco", seed=2,
           ao=0.0, contorno=0, var=0.08, gasto=0.12, lado=0.8)
    pintar(t, P([(W + 400, -600), (ex1, ey0), (ex1, ey1), (W + 400, 2760)]), (150, 128, 104), cor2=(124, 104, 84), tex="reboco", seed=3,
           ao=0.0, contorno=0, var=0.08, gasto=0.12, lado=-0.8)
    linhas(t, lambda d: [d.line(((-400, -600), (ex0, ey0)), fill=(90, 76, 64, 200), width=4), d.line(((W + 400, -600), (ex1, ey0)), fill=(90, 76, 64, 200), width=4),
                         d.line(((ex0, ey0), (ex0, ey1)), fill=(90, 76, 64, 160), width=3), d.line(((ex1, ey0), (ex1, ey1)), fill=(90, 76, 64, 160), width=3)])
    # parede do fundo + vão da cozinha (aceso, quente)
    pintar(t, R((ex0, ey0, ex1, ey1)), (190, 168, 140), tex="reboco", seed=4, ao=0.2, contorno=2, var=0.12)
    kx0, ky0, kx1, ky1 = CO_VAO
    pintar(t, R((kx0 - 16, ky0 - 16, kx1 + 16, ky1)), (120, 86, 56), tex="madeira", seed=5, ao=0.2, contorno=3)     # batente
    pintar(t, R((kx0, ky0, kx1, ky1)), (255, 238, 196), cor2=(250, 214, 160), tex="reboco", seed=6, ao=0.1, contorno=2, var=0.08)
    pintar(t, R((kx0, 1300, kx1, ky1)), (226, 206, 172), cor2=(214, 190, 150), ao=0.0, contorno=0)                 # piso da cozinha
    linhas(t, lambda d: [d.line((kx0, y, kx1, y), fill=(190, 168, 130, 180), width=2) for y in (1330, 1365)])
    pintar(t, R((kx0, 960, kx0 + 120, 1060)), (214, 170, 110), tex="madeira_v", seed=7, ao=0.3, contorno=2)        # armário lá dentro
    pintar(t, R((kx0, 1130, kx0 + 150, 1300)), (204, 162, 104), tex="madeira_v", seed=8, ao=0.3, contorno=2)
    pintar(t, R((kx0, 1118, kx0 + 160, 1134)), (110, 110, 116), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((kx1 - 120, 940, kx1, 1300), 10), (246, 246, 244), tex="metal", lado=-0.5, ao=0.25, contorno=2)    # geladeira lá dentro
    linhas(t, lambda d: d.line((kx1 - 116, 1050, kx1, 1050), fill=(60, 56, 54, 220), width=3))
    for x, y, cor in ((kx1 - 90, 980, (220, 60, 60)), (kx1 - 50, 1100, (60, 140, 220))):
        pintar(t, E((x, y, x + 18, y + 18)), cor, ao=0.1, contorno=1)
    pintar(t, P([(kx0 + 10, 880), (kx0 + 50, 880), (kx0 + 80, 930), (kx0 - 20, 930)]), (90, 140, 110), ao=0.2, contorno=2)   # luminária
    # chão de taco (linhas fugindo pro fundo) + passadeira azul + rodapé
    pintar(t, P([(ex0, ey1), (ex1, ey1), (W + 400, 2760), (-400, 2760)]), (150, 104, 70), tex="madeira", seed=9, escala=1.4,
           grad=(0.75, 1.05), ao=0.0, contorno=0, var=0.18, gasto=0.3)

    def tacos(d):
        for k in range(-9, 10):
            xe = vx + k * 44
            d.line((xe, ey1, vx + (xe - vx) * (H + 400 - vy) / (ey1 - vy), H + 400), fill=(104, 70, 46, 160), width=3)
        for f in (0.08, 0.2, 0.36, 0.56, 0.8):
            y = ey1 + (H - ey1) * f
            d.line((0, y, W, y), fill=(104, 70, 46, 90), width=2)
    linhas(t, tacos)
    a0, a1 = 640, 800                                                 # passadeira
    yb = 1480
    fx = lambda xe, y: vx + (xe - vx) * (y - vy) / (ey1 - vy)
    pas = [(fx(a0, yb), yb), (fx(a1, yb), yb), (fx(a1, H + 300), H + 300), (fx(a0, H + 300), H + 300)]
    pintar(t, P(pas), (44, 70, 120), cor2=(36, 56, 100), tex="tapete", seed=10, escala=0.8, ao=0.25, contorno=2, var=0.2, gasto=0.2)
    for lado, x_a, x_b in ((-1, -400, ex0), (1, ex1, W + 400)):        # rodapé
        pintar(t, P(_wq(lado, x_a, x_b, 0.0, 0.035)), (236, 228, 214), ao=0.1, contorno=2, var=0.1)
    # parede da direita: quadros, gancheira com o casaco azul, planta perto do fundo
    quadro(t, _wq(1, 1010, 1150, 0.5, 0.74), conteudo="foto", seed=11)
    quadro(t, _wq(1, 1210, 1400, 0.5, 0.75), moldura=(60, 54, 50), conteudo="paisagem", seed=12)
    pintar(t, P(_wq(1, 960, 1000, 0.43, 0.46)), (120, 86, 56), tex="madeira", ao=0.2, contorno=2)
    pintar(t, P([_wp(1, 968, 0.44), _wp(1, 1000, 0.44), (1012, _wp(1, 1000, 0.2)[1]), (958, _wp(1, 968, 0.18)[1])]), (40, 76, 130),
           tex="tecido", seed=13, ao=0.3, contorno=3, var=0.2)
    planta(t, 975, _wp(1, 975, 0.0)[1] + 6, 230, seed=14)
    # parede da esquerda: interruptor, aparador com abajur e porta-retrato
    pintar(t, P(_wq(-1, 372, 386, 0.45, 0.5)), (236, 232, 222), ao=0.1, contorno=2)
    ax0, ax1 = 400, 492
    top_l, top_r = _wp(-1, ax0, 0.34), _wp(-1, ax1, 0.34)
    tampo = [top_l, top_r, (top_r[0] + 40, top_r[1] + 26), (top_l[0] + 52, top_l[1] + 40)]
    frente = [tampo[3], tampo[2], (tampo[2][0], tampo[2][1] + 80), (tampo[3][0], tampo[3][1] + 92)]
    pintar(t, P(frente), (110, 74, 46), tex="madeira", seed=15, ao=0.3, contorno=3)
    pintar(t, P(tampo), (150, 104, 66), tex="madeira", seed=16, ao=0.2, contorno=3)
    for xp in (frente[3][0] + 6, frente[2][0] - 10):
        yb_ = frente[3][1] if xp < 470 else frente[2][1]
        pintar(t, R((xp - 5, yb_, xp + 5, yb_ + 120)), (90, 60, 40), tex="madeira", ao=0.2, contorno=2)
    lx, ly = (tampo[0][0] + tampo[2][0]) / 2 - 6, (tampo[0][1] + tampo[2][1]) / 2
    pintar(t, R((lx - 4, ly - 70, lx + 4, ly)), (160, 140, 110), tex="metal", ao=0.1, contorno=1)
    pintar(t, P([(lx - 22, ly - 110), (lx + 22, ly - 110), (lx + 36, ly - 66), (lx - 36, ly - 66)]), (250, 232, 190), ao=0.15, contorno=2)
    pintar(t, R((lx + 26, ly - 40, lx + 52, ly - 4)), (60, 50, 44), ao=0.2, contorno=2)
    # luz: o vão da cozinha joga luz quente no corredor; abajur; luz fria do dia vindo de trás (porta da frente aberta)
    luz(t, (kx0 + kx1) / 2, 1150, 260, (255, 200, 120), 0.55, ry=360)
    luz(t, (kx0 + kx1) / 2, 1560, 300, (255, 190, 110), 0.4, ry=150)
    luz(t, lx, ly - 90, 90, (255, 210, 140), 0.6)
    luz(t, 200, 2200, 700, (110, 140, 210), 0.22, ry=500)
    luz(t, 1400, 400, 500, (90, 110, 170), 0.12)
    sombra(t, P([(ex0 - 100, H), (ex1 + 100, H), (ex1, ey1), (ex0, ey1)]), 0, 0, 120, 0.15)
    grade(t)
    bloom(t, 190, 34, 0.6)
    grao(t, 4, 121)
    t.salvar(os.path.join(OUT, "corredor25_fundo.png"))
    print("ok corredor25_fundo")

    # porta da frente (parede da esquerda, perto da câmera): camada própria
    t2 = Tela(W, H, (0, 0, 0))
    batente = _wq(-1, 50, 350, 0.0, 0.81)
    porta = _wq(-1, 70, 330, 0.0, 0.78)
    pintar(t2, P(batente), (226, 218, 204), ao=0.2, contorno=3, var=0.1)
    pintar(t2, P(porta), (104, 64, 40), cor2=(84, 50, 32), tex="madeira_v", seed=20, ao=0.3, contorno=4, var=0.15, gasto=0.3)
    for f0, f1 in ((0.1, 0.36), (0.44, 0.72)):
        pintar(t2, P(_wq(-1, 110, 300, f0, f1)), (96, 58, 36), tex="madeira_v", seed=21 + int(f0 * 10), ao=0.4, contorno=2)
    mx, my = _wp(-1, 300, 0.4)
    pintar(t2, E((mx - 14, my - 14, mx + 14, my + 14)), (220, 180, 70), tex="metal", ao=0.1, contorno=2)
    ox_, oy_ = _wp(-1, 200, 0.62)
    pintar(t2, E((ox_ - 7, oy_ - 7, ox_ + 7, oy_ + 7)), (30, 26, 24), ao=0.0, contorno=1)                    # olho mágico
    luz(t2, 200, 1700, 400, (110, 140, 210), 0.2, ry=700)
    grade(t2)
    grao(t2, 4, 122)
    _sprite(t2, [P(batente)], "corredor25_porta")

    # cabideiro de pé no primeiro plano (direita): casaco, guarda-chuva, sacola — desfocado
    t3 = Tela(W, H, (0, 0, 0))
    cx_ = 1380
    ms = [R((cx_ - 14, 420, cx_ + 14, 2240), 6), E((cx_ - 130, 2200, cx_ + 130, 2280)), R((cx_ - 70, 410, cx_ + 70, 440), 8)]
    pintar(t3, ms[0], (70, 52, 40), tex="madeira_v", seed=30, lado=-0.5, ao=0.2, contorno=3)
    pintar(t3, ms[1], (60, 44, 34), tex="madeira", ao=0.3, contorno=3)
    pintar(t3, ms[2], (80, 60, 46), tex="madeira", ao=0.2, contorno=2)
    casaco = P([(cx_ - 20, 470), (cx_ + 30, 470), (cx_ + 150, 760), (cx_ + 170, 1290), (cx_ - 60, 1290), (cx_ - 80, 760)])
    pintar(t3, casaco, (70, 84, 62), cor2=(50, 60, 44), tex="tecido", seed=31, ao=0.35, contorno=3, var=0.2)
    bolsa = P([(cx_ - 40, 520), (cx_ - 10, 520), (cx_ - 170, 1080), (cx_ - 230, 1080)])
    pintar(t3, bolsa, (150, 60, 50), tex="tecido", seed=32, ao=0.3, contorno=2)
    sac = R((cx_ - 300, 1060, cx_ - 90, 1330), 18)
    pintar(t3, sac, (180, 70, 60), cor2=(140, 50, 44), tex="tecido", seed=33, ao=0.35, contorno=3, var=0.2)
    guarda = P([(cx_ + 60, 1500), (cx_ + 120, 1500), (cx_ + 100, 2230), (cx_ + 80, 2230)])
    pintar(t3, guarda, (30, 34, 50), tex="tecido", ao=0.3, contorno=2)
    escurecer(t3, 0.62, (0.86, 0.9, 1.08))
    luz(t3, cx_ - 120, 900, 160, (255, 180, 110), 0.18, ry=500)
    grade(t3)
    _sprite(t3, ms + [casaco, bolsa, sac, guarda], "corredor25_frente", blur=8)


# ================================================================== COZINHA vista da porta (você espiando do corredor)
def _cadeira(c_t, c_m, cx, assento, esc=1.0, encosto=True, seed=0, w=None):
    """cadeira de madeira da casa (todas iguais): encosto com 2 travessas, assento, 4 pernas"""
    s = esc
    mad, mad_esc = (150, 100, 62), (110, 70, 42)
    ms = []
    if encosto:
        for dx in (-140, 140):
            ms.append(R((cx + dx * s - 14 * s, assento - 380 * s, cx + dx * s + 14 * s, assento), 6, w))
            pintar(c_t, c_m(ms[-1]), mad_esc, tex="madeira_v", seed=seed + int(dx), lado=-0.4, ao=0.2, contorno=3)
        for k, y in enumerate((assento - 360 * s, assento - 250 * s)):
            ms.append(R((cx - 150 * s, y, cx + 150 * s, y + 40 * s), 8, w))
            pintar(c_t, c_m(ms[-1]), mad, tex="madeira", seed=seed + 5 + k, ao=0.25, contorno=3)
    ms.append(P([(cx - 165 * s, assento), (cx + 165 * s, assento), (cx + 175 * s, assento + 34 * s), (cx - 175 * s, assento + 34 * s)], w))
    pintar(c_t, c_m(ms[-1]), mad, tex="madeira", seed=seed + 9, grad=(1.15, 0.85), ao=0.2, contorno=3)
    for dx in (-150, 150):
        ms.append(R((cx + dx * s - 12 * s, assento + 34 * s, cx + dx * s + 12 * s, assento + 300 * s), 4, w))
        pintar(c_t, c_m(ms[-1]), mad_esc, tex="madeira_v", seed=seed + 12, ao=0.2, contorno=3)
    return ms


def cozinha25():
    piso = CZ_PISO
    t = Tela(W, H, (60, 50, 44))
    # parede do fundo: reboco em cima, azulejo embaixo
    pintar(t, R((0, 0, W, piso)), (232, 220, 186), tex="reboco", seed=1, grad=(0.95, 0.86), ao=0.0, contorno=0, var=0.14)
    pintar(t, R((0, 640, W, piso)), (236, 236, 228), grad=(1.0, 0.9), ao=0.0, contorno=0, var=0.08)
    linhas(t, lambda d: [d.line((x, 640, x, piso), fill=(184, 184, 176, 200), width=2) for x in range(0, W, 72)]
           + [d.line((0, y, W, y), fill=(184, 184, 176, 200), width=2) for y in range(640, piso, 72)]
           + [d.rectangle((x + 6, 640 + 150, x + 66, 640 + 210), fill=(120, 170, 200, 110)) for x in range(0, W, 432)])
    # piso cerâmico em perspectiva
    pintar(t, R((0, piso, W, H)), (190, 176, 152), tex="reboco", seed=6, escala=0.4, grad=(0.85, 1.05), ao=0.0, contorno=0, var=0.15, gasto=0.2)
    linhas(t, lambda d: [d.line((x, piso, x + (x - 700) * 1.1, H), fill=(146, 134, 114, 170), width=3) for x in range(-500, W + 500, 140)]
           + [d.line((0, y, W, y), fill=(146, 134, 114, 150), width=3) for y in (piso + 90, piso + 220, piso + 400, piso + 640)])
    pintar(t, R((0, piso - 12, W, piso + 8)), (214, 206, 190), ao=0.1, contorno=2)                                    # rodapé
    # janela (à esquerda, em cima da pia): céu de fim de tarde, prédio vizinho, cortininha amarela, vasinho
    jx0, jy0, jx1, jy1 = 170, 330, 490, 760
    pintar(t, R((jx0, jy0, jx1, jy1)), (150, 190, 226), cor2=(236, 206, 170), ao=0.0, contorno=0, var=0.06)
    pintar(t, R((jx0 + 30, jy0 + 170, jx0 + 160, jy1)), (150, 150, 168), cor2=(120, 120, 140), tex="reboco", ao=0.1, contorno=2)
    linhas(t, lambda d: [d.rectangle((jx0 + 50 + (k % 3) * 36, jy0 + 200 + (k // 3) * 60, jx0 + 72 + (k % 3) * 36, jy0 + 230 + (k // 3) * 60),
                                     fill=(250, 226, 150, 200)) for k in range(9)])
    for box in ((jx0 - 14, jy0 - 14, jx1 + 14, jy0 + 6), (jx0 - 14, jy1 - 6, jx1 + 14, jy1 + 14), ((jx0 + jx1) / 2 - 8, jy0, (jx0 + jx1) / 2 + 8, jy1)):
        pintar(t, R(box), (240, 236, 226), ao=0.1, contorno=2)
    for lado in (-1, 1):
        xb = jx0 - 30 if lado < 0 else jx1 + 30
        pintar(t, P([(xb, jy0 - 30), (xb - lado * 110, jy0 - 30), (xb - lado * 60, jy0 + 300), (xb, jy0 + 330)]), (236, 196, 90),
               tex="tecido", seed=3 + lado, ao=0.25, contorno=2, var=0.15)
    pintar(t, R((jx0 - 50, jy0 - 50, jx1 + 50, jy0 - 24), 6), (150, 110, 70), tex="madeira", ao=0.1, contorno=2)
    planta(t, 400, jy1 - 4, 120, vaso=(200, 120, 70), seed=6)
    # armários de cima
    for k in range(3):
        ax0 = 560 + k * 230
        sombra(t, R((ax0, 220, ax0 + 220, 560)), 8, 10, 12, 0.35)
        pintar(t, R((ax0, 220, ax0 + 220, 560)), (196, 144, 92), tex="madeira_v", seed=k, grad=(1.05, 0.85), ao=0.3, contorno=3, var=0.12)
        pintar(t, R((ax0 + 16, 238, ax0 + 204, 542), 6), (184, 132, 84), tex="madeira_v", seed=k + 9, ao=0.35, contorno=2)
        pintar(t, R((ax0 + 180 if k % 2 else ax0 + 30, 470, ax0 + 192 if k % 2 else ax0 + 42, 520)), (190, 190, 196), tex="metal", ao=0.1, contorno=2)
    # bancada: tampo, gavetas, pia com torneira, escorredor com pratos, fogão com panela, pote de café
    pintar(t, R((120, 1000, 1060, 1034)), (84, 84, 92), tex="metal", ao=0.1, contorno=3)
    pintar(t, R((130, 1034, 1050, piso)), (196, 146, 96), tex="madeira_v", seed=11, grad=(1.0, 0.8), ao=0.3, contorno=3, var=0.12)
    for k in range(4):
        pintar(t, R((150 + k * 225, 1056, 355 + k * 225, piso - 30), 6), (186, 136, 88), tex="madeira_v", seed=12 + k, ao=0.35, contorno=2)
        pintar(t, R((235 + k * 225, 1080, 275 + k * 225, 1092), 4), (190, 190, 196), tex="metal", ao=0.1, contorno=1)
    pintar(t, R((210, 990, 470, 1008), 8), (170, 176, 184), tex="metal", ao=0.3, contorno=2)
    linhas(t, lambda d: [d.line((340, 992, 340, 900), fill=(196, 200, 208, 255), width=12), d.line((340, 902, 400, 902), fill=(196, 200, 208, 255), width=12)])
    pintar(t, R((500, 930, 640, 1000), 6), (190, 196, 204), tex="metal", ao=0.2, contorno=2)
    for k in range(4):
        pintar(t, E((512 + k * 28, 880, 566 + k * 28, 990)), (236, 236, 240), ao=0.25, contorno=2)
    pintar(t, R((680, 880, 960, 1000)), (236, 236, 232), tex="metal", ao=0.2, contorno=3)                               # fogão
    for k in range(3):
        pintar(t, E((700 + k * 88, 886, 770 + k * 88, 912)), (40, 40, 44), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((730, 790, 870, 884), 10), (180, 64, 50), tex="metal", ao=0.3, contorno=3, gasto=0.3)                    # panela
    pintar(t, R((712, 782, 888, 798), 6), (150, 50, 40), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((980, 900, 1040, 1000), 8), (90, 60, 40), tex="metal", ao=0.3, contorno=2)                               # pote de café
    pintar(t, R((976, 890, 1044, 906), 4), (60, 40, 30), ao=0.1, contorno=2)
    # geladeira com ímãs e desenho de criança (direita)
    gx0, gy0, gx1 = 1080, 470, 1390
    sombra(t, R((gx0, gy0, gx1, piso)), 14, 10, 18, 0.45)
    pintar(t, R((gx0, gy0, gx1, piso), 24), (236, 236, 234), tex="metal", grad=(1.05, 0.85), lado=-0.6, ao=0.3, contorno=3, var=0.06)
    linhas(t, lambda d: d.line((gx0 + 4, gy0 + 300, gx1 - 4, gy0 + 300), fill=LINE + (255,), width=4))
    pintar(t, R((gx0 + 24, gy0 + 80, gx0 + 38, gy0 + 240), 6), (180, 180, 186), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((gx0 + 110, gy0 + 380, gx0 + 260, gy0 + 520)), (250, 250, 246), tex="papel", ao=0.1, contorno=2)
    linhas(t, lambda d: [d.ellipse((gx0 + 140, gy0 + 400, gx0 + 184, gy0 + 444), outline=(240, 180, 40, 255), width=4),
                         d.line((gx0 + 128, gy0 + 500, gx0 + 240, gy0 + 500), fill=(60, 160, 60, 255), width=5),
                         d.line((gx0 + 220, gy0 + 430, gx0 + 220, gy0 + 498), fill=(160, 90, 40, 255), width=5)])
    for x, y, cor in ((gx0 + 250, gy0 + 120, (220, 60, 60)), (gx0 + 90, gy0 + 100, (60, 140, 220)), (gx0 + 270, gy0 + 420, (250, 200, 40))):
        pintar(t, E((x, y, x + 32, y + 32)), cor, ao=0.2, contorno=2)
    # relógio e calendário
    pintar(t, E((1180, 210, 1300, 330)), (240, 236, 226), ao=0.25, contorno=3)
    linhas(t, lambda d: [d.line((1240, 270, 1240, 230), fill=LINE + (255,), width=5), d.line((1240, 270, 1270, 280), fill=LINE + (255,), width=5)])
    pintar(t, R((1420, 330, 1520, 460)), (246, 244, 236), tex="papel", ao=0.2, contorno=2)
    pintar(t, R((1420, 330, 1520, 370)), (200, 50, 50), ao=0.1, contorno=2)
    # luminária pendurada em cima da mesa
    lx = 640
    linhas(t, lambda d: d.line((lx, 0, lx, 640), fill=(40, 36, 34, 255), width=5))
    pintar(t, P([(lx - 30, 640), (lx + 30, 640), (lx + 110, 730), (lx - 110, 730)]), (80, 140, 120), tex="metal", ao=0.2, contorno=3)
    pintar(t, E((lx - 40, 716, lx + 40, 748)), (255, 240, 200), ao=0.0, contorno=1)
    # luzes: pendente quente em cima da mesa, luz fria do dia pela janela, reflexo verde da luminária
    luz(t, lx, 760, 260, (255, 200, 120), 0.5, ry=200)
    luz(t, lx, 1400, 520, (255, 190, 110), 0.28, ry=340)
    luz(t, (jx0 + jx1) / 2, 560, 300, (150, 190, 255), 0.3, ry=420)
    luz(t, 200, 1700, 420, (120, 160, 230), 0.15, ry=500)
    luz(t, lx, 680, 120, (90, 200, 150), 0.15)
    grade(t)
    bloom(t, 196, 30, 0.55)
    grao(t, 4, 131)
    t.salvar(os.path.join(OUT, "cozinha25_fundo.png"))
    print("ok cozinha25_fundo")

    # primeiro plano: o batente da porta e as paredes escuras do corredor (você espiando)
    t2 = Tela(W, H, (0, 0, 0))
    ms = [R((0, 0, 140, H)), R((1236, 0, W, H)), R((0, 0, W, 90))]
    pintar(t2, ms[0], (64, 54, 48), cor2=(44, 38, 34), tex="reboco", seed=40, ao=0.0, contorno=0, var=0.15)
    pintar(t2, ms[1], (60, 50, 44), cor2=(40, 34, 30), tex="reboco", seed=41, ao=0.0, contorno=0, var=0.15)
    pintar(t2, ms[2], (54, 46, 40), tex="reboco", seed=42, ao=0.0, contorno=0)
    bat = [R((110, 60, 160, H)), R((1216, 60, 1266, H)), R((110, 60, 1266, 110))]
    for k, m in enumerate(bat):
        pintar(t2, m, (120, 84, 54), tex="madeira_v" if k < 2 else "madeira", seed=43 + k, lado=0.6 if k == 0 else -0.6, ao=0.25, contorno=3)
    quadro(t2, [(1300, 700), (1480, 700), (1480, 920), (1300, 920)], moldura=(70, 60, 54), conteudo="paisagem", seed=44)
    ms.append(R((1300, 700, 1480, 920)))
    luz(t2, 160, 1300, 60, (255, 190, 110), 0.3, ry=900)
    luz(t2, 1216, 1300, 60, (255, 190, 110), 0.3, ry=900)
    grade(t2)
    grao(t2, 4, 132)
    _sprite(t2, ms + bat, "cozinha25_frente", blur=6)

    # plano dos bonecos: cadeira da mãe (atrás dela)
    c = Camada()
    _cadeira(c.t, c.m, CZ_MAE[0], CZ_MAE[1], 0.85, seed=50, w=WW)
    c.salvar("cz25_cadeira_mae", lambda tt: (luz(tt, CZ_MAE[0], 1400, 300, (255, 190, 110), 0.15), grade(tt)))
    # a mesa (na frente da mãe): toalha xadrez vermelha, xícaras, prato de biscoitos, garrafa térmica
    c = Camada()
    mx0, mx1, top, frente, barra = CZ_MESA
    tampo = [(mx0 + 60, top), (mx1 - 60, top), (mx1, frente), (mx0, frente)]
    pintar(c.t, c.m(P(tampo, WW)), (206, 56, 50), tex="tecido", seed=60, grad=(0.9, 1.08), ao=0.15, contorno=3, var=0.12)
    pintar(c.t, c.m(R((mx0, frente, mx1, barra), 0, WW)), (196, 50, 46), cor2=(160, 38, 36), tex="tecido", seed=61, ao=0.25, contorno=3, var=0.12)

    def xadrez(d):
        for k in range(1, 16):
            xa = mx0 + 60 + (mx1 - mx0 - 120) * k / 16
            xb = mx0 + (mx1 - mx0) * k / 16
            d.line((xa, top, xb, frente), fill=(250, 236, 230, 150), width=7)
            d.line((xb, frente, xb, barra), fill=(250, 236, 230, 150), width=10)
        for f in (0.33, 0.66):
            y = top + (frente - top) * f
            d.line((mx0 + 60 * (1 - f), y, mx1 - 60 * (1 - f), y), fill=(250, 236, 230, 150), width=6)
        for y in range(frente + 50, barra, 60):
            d.line((mx0, y, mx1, y), fill=(250, 236, 230, 140), width=10)
    linhas(c.t, xadrez)
    linhas(c.t, lambda d: [d.polygon([(x, barra), (x + 30, barra), (x + 15, barra + 26)], fill=(176, 40, 38, 255)) for x in range(mx0, mx1, 30)])
    c.m(P([(x, barra) for x in range(mx0, mx1, 30)] + [(mx1, barra), (mx1, barra + 26), (mx0, barra + 26)], WW))
    for xp in (mx0 + 40, mx1 - 40):
        pintar(c.t, c.m(R((xp - 16, barra, xp + 16, 2160), 4, WW)), (110, 70, 42), tex="madeira_v", seed=62, ao=0.2, contorno=3)
    for x, y in ((CZ_MAE[0] + 150, top + 40), (CZ_OUTRO[0] - 160, top + 56)):
        pintar(c.t, c.m(R((x - 28, y - 50, x + 28, y), 8, WW)), (240, 240, 236), ao=0.25, contorno=3)
        pintar(c.t, c.m(E((x - 40, y - 8, x + 40, y + 12), WW)), (226, 226, 222), ao=0.2, contorno=2)
        linhas(c.t, lambda d, x=x, y=y: d.arc((x + 18, y - 42, x + 46, y - 14), 270, 90, fill=LINE + (255,), width=5))
    px_ = (CZ_MAE[0] + CZ_OUTRO[0]) / 2 + 20
    pintar(c.t, c.m(E((px_ - 110, top + 50, px_ + 110, top + 96), WW)), (244, 244, 240), ao=0.2, contorno=3)
    for k in range(5):
        pintar(c.t, c.m(E((px_ - 80 + k * 30, top + 46 - (k % 2) * 8, px_ - 30 + k * 30, top + 76 - (k % 2) * 8), WW)), (210, 160, 90),
               tex="papel", seed=70 + k, ao=0.25, contorno=2)
    pintar(c.t, c.m(R((mx0 + 150, top - 150, mx0 + 230, top + 30), 14, WW)), (60, 110, 160), tex="metal", lado=-0.5, ao=0.3, contorno=3)   # térmica
    pintar(c.t, c.m(R((mx0 + 160, top - 180, mx0 + 220, top - 150), 8, WW)), (40, 40, 44), ao=0.2, contorno=2)
    c.salvar("cz25_mesa", lambda tt: (luz(tt, 640, 1500, 420, (255, 190, 110), 0.2, ry=140), grade(tt)))
    # cadeira do Outro (na frente dele): encosto por cima das costas, pernas e assento
    c = Camada()
    _cadeira(c.t, c.m, CZ_OUTRO[0], CZ_OUTRO[1], 1.12, seed=80, w=WW)
    c.salvar("cz25_cadeira", lambda tt: (escurecer(tt, 0.92), grade(tt)))


# ================================================================== SALA AO ENTARDECER (exemplo do LONGO, 16:9)
SA_PISO = 900                          # rodapé da parede do fundo
SA_PORTA = (200, 300, 500, 900)        # porta da frente (aberta: lá fora, o fim de tarde)
SA_JANELA = (740, 200, 1180, 640)      # janela: céu de fim de tarde, lua nascendo, árvores em camadas
SA_TV = (1250, 470, 1480, 640)         # TV desligada no rack
SA_VAO = (1580, 280, 1860, 900)        # vão aceso da cozinha
SA_SOFA = (1960, 2540, 590, 720, 930)  # x0, x1, topo do encosto, assento, base
SA_CHAO = 1210                         # pés de quem está na sala (perto da câmera, plano dos bonecos)
SA_VP = (1344, 430)                    # ponto de fuga do piso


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


def sala16():
    piso = SA_PISO
    t = Tela(W, H, (40, 36, 40))
    # parede: papel de parede velho, lambri de madeira embaixo, sanca escura no teto
    pintar(t, R((0, 0, W, piso)), (122, 130, 112), cor2=(90, 96, 86), tex="papel_parede", seed=1, escala=1.2, grad=(0.9, 1.0),
           ao=0.0, contorno=0, var=0.12, gasto=0.25)
    pintar(t, R((0, 660, W, piso)), (104, 72, 50), tex="madeira_v", seed=2, grad=(1.0, 0.82), ao=0.0, contorno=0, var=0.14, gasto=0.25)
    pintar(t, R((0, 0, W, 64)), (66, 62, 60), tex="reboco", seed=3, ao=0.0, contorno=0, var=0.1)
    linhas(t, lambda d: [d.line((0, 660, W, 660), fill=(58, 38, 26, 255), width=8), d.line((0, 64, W, 64), fill=(40, 36, 34, 255), width=6)])
    # piso de taco em perspectiva + rodapé + tapete
    pintar(t, R((0, piso, W, H)), (126, 86, 56), tex="madeira", seed=4, escala=1.3, grad=(0.68, 1.05), ao=0.0, contorno=0, var=0.16, gasto=0.3)
    vx, vy = SA_VP

    def tacos(d):
        for k in range(-30, 31):
            xe = vx + k * 90
            d.line((xe, piso, vx + (xe - vx) * (H + 200 - vy) / (piso - vy), H + 200), fill=(92, 60, 38, 150), width=3)
        for f in (0.06, 0.15, 0.28, 0.46, 0.7):
            y = piso + (H - piso) * f
            d.line((0, y, W, y), fill=(92, 60, 38, 90), width=2)
    linhas(t, tacos)
    pintar(t, R((0, piso - 18, W, piso + 6)), (70, 48, 34), tex="madeira", seed=5, ao=0.1, contorno=2)
    tap = [(880, 960), (1960, 960), (2160, 1200), (700, 1200)]
    pintar(t, P(tap), (120, 40, 44), cor2=(90, 30, 36), tex="tapete", seed=6, escala=0.9, ao=0.25, contorno=2, var=0.2, gasto=0.3)
    # porta da frente aberta: lá fora a rua no fim de tarde
    px0, py0, px1, _ = SA_PORTA
    pintar(t, R((px0 - 22, py0 - 22, px1 + 22, piso)), (88, 60, 40), tex="madeira_v", seed=7, ao=0.25, contorno=3)
    pintar(t, R((px0, py0, px1, piso)), (52, 60, 110), cor2=(150, 110, 120), ao=0.0, contorno=0, var=0.06)
    pintar(t, P(_silhueta(px0, px1, 760, 150, 8, 22)), (34, 36, 66), ao=0.0, contorno=0, var=0.08)
    pintar(t, R((px0, 760, px1, piso)), (70, 70, 84), tex="reboco", seed=9, ao=0.1, contorno=0, var=0.1)       # calçada
    pintar(t, R((px0 + 200, 620, px0 + 212, 770)), (40, 40, 46), ao=0.0, contorno=1)                         # poste lá longe
    pintar(t, E((px0 + 190, 606, px0 + 222, 628)), (255, 230, 170), ao=0.0, contorno=1)
    pintar(t, P([(px0, py0), (px0 - 120, py0 - 40), (px0 - 120, piso + 50), (px0, piso)]), (96, 62, 40), cor2=(72, 46, 30),
           tex="madeira_v", seed=10, lado=0.6, ao=0.3, contorno=3, gasto=0.3)                                      # folha da porta
    # aparador com abajur aceso (luz laranja fraca)
    pintar(t, R((560, 700, 690, 720)), (110, 74, 48), tex="madeira", seed=11, ao=0.2, contorno=3)
    pintar(t, R((572, 720, 678, 900)), (92, 60, 40), tex="madeira_v", seed=12, ao=0.3, contorno=3)
    pintar(t, R((620, 620, 630, 700)), (170, 150, 110), tex="metal", ao=0.1, contorno=1)
    pintar(t, P([(592, 560), (658, 560), (676, 626), (574, 626)]), (240, 200, 140), ao=0.15, contorno=2)
    # janela: céu de fim de tarde, lua nascendo, três camadas de árvores com neblina, a casa do vizinho com a luz acesa
    jx0, jy0, jx1, jy1 = SA_JANELA
    pintar(t, R((jx0, jy0, jx1, jy1)), (30, 38, 84), cor2=(222, 126, 96), ao=0.0, contorno=0, var=0.04)
    pintar(t, E((1040, 262, 1096, 318)), (250, 240, 214), ao=0.05, contorno=0)
    luz(t, 1068, 290, 110, (220, 220, 255), 0.35)
    for k, (cor, base, alt, dente) in enumerate((((86, 70, 112), 560, 130, 40), ((54, 48, 84), 600, 120, 30), ((26, 26, 44), jy1, 150, 22))):
        pintar(t, P(_silhueta(jx0, jx1, base, alt, 20 + k, dente)), cor, ao=0.0, contorno=0, var=0.06)
        if k == 0:
            pintar(t, R((900, 520, 1000, 590)), (70, 58, 74), tex="reboco", ao=0.1, contorno=1)                # casa do vizinho
            pintar(t, R((930, 540, 960, 566)), (255, 206, 120), ao=0.0, contorno=0)
        if k < 2:
            neblina(t, base - 60, base + 30, cor=(150, 130, 170), k=0.18, seed=30 + k)
    pintar(t, R((jx0, 600, jx1, jy1)), (22, 22, 38), ao=0.0, contorno=0, var=0.06)                                # chão lá fora
    for box in ((jx0 - 16, jy0 - 16, jx1 + 16, jy0 + 4), (jx0 - 16, jy1 - 4, jx1 + 16, jy1 + 20),
                ((jx0 + jx1) / 2 - 9, jy0, (jx0 + jx1) / 2 + 9, jy1), (jx0, (jy0 + jy1) / 2 - 7, jx1, (jy0 + jy1) / 2 + 7)):
        pintar(t, R(box), (226, 220, 206), ao=0.1, contorno=2, var=0.08)
    pintar(t, R((jx0 - 40, jy1 + 12, jx1 + 40, jy1 + 36), 4), (200, 192, 176), ao=0.15, contorno=2)                 # peitoril
    for lado in (-1, 1):                                                                                           # cortina vinho
        xb = jx0 - 30 if lado < 0 else jx1 + 30
        pintar(t, P([(xb, jy0 - 40), (xb - lado * 150, jy0 - 40), (xb - lado * 110, jy1 + 120), (xb + lado * 10, jy1 + 150)]),
               (120, 34, 44), cor2=(80, 22, 30), tex="tecido", seed=40 + lado, ao=0.3, contorno=2, var=0.18)
    pintar(t, R((jx0 - 200, jy0 - 56, jx1 + 200, jy0 - 34), 6), (60, 44, 34), tex="madeira", ao=0.1, contorno=2)
    # rack com a TV desligada (reflexo da janela) e o LED vermelho
    pintar(t, R((1220, 700, 1510, 900)), (82, 56, 40), tex="madeira", seed=50, ao=0.3, contorno=3, var=0.12)
    for k in range(2):
        pintar(t, R((1236 + k * 140, 730, 1356 + k * 140, 880), 4), (70, 46, 32), tex="madeira", seed=51 + k, ao=0.35, contorno=2)
    tx0, ty0, tx1, ty1 = SA_TV
    pintar(t, R(((tx0 + tx1) / 2 - 30, ty1, (tx0 + tx1) / 2 + 30, 700)), (30, 30, 34), ao=0.1, contorno=2)
    pintar(t, R((tx0, ty0, tx1, ty1), 6), (20, 22, 28), cor2=(30, 34, 44), ao=0.1, contorno=3)
    linhas(t, lambda d: d.polygon([(tx0 + 30, ty0 + 10), (tx0 + 80, ty0 + 10), (tx0 + 20, ty1 - 10), (tx0 + 8, ty1 - 10)], fill=(90, 100, 140, 70)))
    pintar(t, E((tx1 - 22, ty1 + 34, tx1 - 12, ty1 + 44)), (255, 40, 30), ao=0.0, contorno=0)
    # o vão aceso da cozinha: azulejo, armário, geladeira, a luz quente do pendente
    kx0, ky0, kx1, ky1 = SA_VAO
    pintar(t, R((kx0 - 22, ky0 - 22, kx1 + 22, ky1)), (100, 70, 46), tex="madeira_v", seed=60, ao=0.25, contorno=3)
    pintar(t, R((kx0, ky0, kx1, ky1)), (255, 236, 196), cor2=(246, 208, 150), tex="reboco", seed=61, ao=0.1, contorno=2, var=0.08)
    pintar(t, R((kx0, 560, kx1, 800)), (240, 238, 226), ao=0.0, contorno=0, var=0.06)
    linhas(t, lambda d: [d.line((x, 560, x, 800), fill=(200, 196, 182, 180), width=2) for x in range(kx0, kx1, 40)]
           + [d.line((kx0, y, kx1, y), fill=(200, 196, 182, 180), width=2) for y in range(560, 800, 40)])
    pintar(t, R((kx0, 800, kx1, ky1)), (226, 206, 172), cor2=(206, 182, 146), ao=0.0, contorno=0)
    pintar(t, R((kx0, 640, kx0 + 120, 800)), (206, 160, 100), tex="madeira_v", seed=62, ao=0.3, contorno=2)
    pintar(t, R((kx0, 630, kx0 + 130, 644)), (110, 110, 116), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((kx1 - 100, 470, kx1, 820), 10), (246, 246, 244), tex="metal", lado=-0.5, ao=0.25, contorno=2)
    for x, y, cor in ((kx1 - 70, 520, (220, 60, 60)), (kx1 - 40, 600, (60, 140, 220))):
        pintar(t, E((x, y, x + 16, y + 16)), cor, ao=0.1, contorno=1)
    mx = (kx0 + kx1) / 2
    linhas(t, lambda d: d.line((mx, ky0, mx, 420), fill=(40, 36, 34, 255), width=4))
    pintar(t, P([(mx - 24, 420), (mx + 24, 420), (mx + 70, 470), (mx - 70, 470)]), (80, 140, 120), tex="metal", ao=0.2, contorno=2)
    # sofá azul com manta mostarda, quadro da família na parede
    sx0, sx1, stop, sas, sbase = SA_SOFA
    quadro(t, [(2110, 300), (2390, 300), (2390, 510), (2110, 510)], conteudo="foto", seed=70)
    sombra(t, R((sx0, stop, sx1, sbase)), 10, 12, 18, 0.4)
    pintar(t, R((sx0 + 40, stop, sx1 - 40, sas + 20), 30), (64, 84, 120), cor2=(48, 64, 96), tex="tecido", seed=71, ao=0.3, contorno=3, var=0.14)
    lc = (sx1 - sx0 - 140) / 3
    for k in range(3):
        cx0 = sx0 + 70 + k * lc
        pintar(t, R((cx0 + 6, stop + 24, cx0 + lc - 6, sas + 10), 22), (72, 94, 132), tex="tecido", seed=72 + k, ao=0.35, contorno=2, var=0.12)
    pintar(t, R((sx0 + 30, sas, sx1 - 30, sbase - 50), 18), (60, 80, 116), tex="tecido", seed=75, ao=0.3, contorno=3)
    for xa in (sx0, sx1 - 90):
        pintar(t, R((xa, sas - 70, xa + 90, sbase - 40), 26), (56, 74, 108), tex="tecido", seed=76, lado=0.4, ao=0.3, contorno=3)
    pintar(t, P([(sx0 + 300, stop + 10), (sx0 + 420, stop + 10), (sx0 + 460, sbase - 50), (sx0 + 260, sbase - 30)]), (206, 160, 60),
           tex="tecido", seed=77, ao=0.3, contorno=2, var=0.18)
    for xp in (sx0 + 60, sx1 - 70):
        pintar(t, R((xp, sbase - 50, xp + 18, sbase)), (50, 34, 24), ao=0.2, contorno=2)
    planta(t, 2620, piso + 20, 420, vaso=(150, 90, 60), seed=80)
    # luzes: cozinha quente, fim de tarde azul pela janela e pela porta, abajur laranja, LED vermelho da TV
    luz(t, mx, 600, 320, (255, 196, 120), 0.55, ry=430)
    luz(t, mx, 1010, 420, (255, 180, 110), 0.38, ry=130)
    luz(t, (jx0 + jx1) / 2, 420, 340, (140, 150, 255), 0.3, ry=380)
    luz(t, (jx0 + jx1) / 2, 1060, 380, (120, 130, 230), 0.22, ry=110)
    luz(t, (px0 + px1) / 2, 640, 260, (110, 130, 220), 0.3, ry=420)
    luz(t, 625, 600, 150, (255, 170, 90), 0.45)
    luz(t, tx1 - 17, ty1 + 39, 16, (255, 40, 30), 0.35)
    escurecer(t, 0.86, (0.92, 0.94, 1.06))
    grade(t)
    bloom(t, 190, 34, 0.6)
    vinheta(t, 0.3)
    grao(t, 4, 141)
    t.salvar(os.path.join(OUT, "sala16_fundo.png"))
    print("ok sala16_fundo")

    # primeiro plano (enquadramento natural): folhas de uma planta à esquerda e o encosto de uma poltrona à direita, desfocados
    t3 = Tela(W, H, (0, 0, 0))
    ms = planta(t3, -40, H + 80, 760, vaso=(120, 70, 50), seed=90)
    pol = R((2330, 820, W + 120, H + 120), 70)
    pintar(t3, pol, (92, 40, 44), cor2=(60, 26, 30), tex="tecido", seed=91, lado=-0.4, ao=0.35, contorno=3, var=0.16)
    ms.append(pol)
    escurecer(t3, 0.55, (0.86, 0.9, 1.1))
    luz(t3, 2500, 900, 200, (255, 180, 110), 0.15, ry=200)
    grade(t3)
    _sprite(t3, ms, "sala16_frente", blur=8)


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do teto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
if CURTO:
    C25 = dict(corredor=dict(fundo="corredor25_fundo",
                             chao=((0, 1.15), (760, 1.8), (1400, 1.8), (2080, 1.0), (2304, 0.9)),
                             sprites=(("corredor25_porta", 1.05, 2), ("corredor25_frente", 0.62, 0)),
                             desfoque=8),
               cozinha=dict(fundo="cozinha25_fundo",
                            chao=((0, 1.7), (1450, 1.7), (1840, 1.12), (2304, 0.92)),
                            sprites=(("cozinha25_frente", 0.72, 0),),
                            desfoque=7))
    TODOS = dict(corredor25=corredor25, cozinha25=cozinha25)
else:
    C25 = dict(sala=dict(fundo="sala16_fundo",
                         chao=((0, 1.6), (SA_PISO, 1.6), (SA_CHAO, 1.0), (1296, 0.92)),
                         sprites=(("sala16_frente", 0.6, 0),),
                         desfoque=7))
    TODOS = dict(sala16=sala16)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
