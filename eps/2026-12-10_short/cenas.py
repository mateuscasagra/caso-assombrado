# -*- coding: utf-8 -*-
"""Cenários do Short "O galo da vizinha" (3h10 da manhã, casa de interior), desenhados 100% em código e em CAMADAS para o motor 2.5D
(nada de Figma ou imagem de IA). Plano dos bonecos 1296x2304 (Short), fundo 1536 de largura, a câmera anda.
Acabamento da regra 46: textura e variação de cor em tudo, várias luzes coloridas (luar azul, vermelho do rádio, vela), grade de cor,
bloom, natureza em camadas com luar (lua, nuvens, serra, mata, mangueira, capim, névoa, vagalumes).

Cenários (cada um sai em pedaços com profundidade própria, descritos em C25 no fim do arquivo):
  quintal25  o quintal visto da janela do quarto: lua cheia, muro de tijolo (onde o galo canta), galinheiro, capim, mangueira;
             na frente (d<1) o caixilho com cortina e vidro, e o rádio-relógio no peitoril
  quarto25   o quarto da vó: duas camas de solteiro com mosquiteiro, criado-mudo com o rádio-relógio, janela com o quintal, santo
  corredor25 o corredor escuro da casa até a cozinha azulada de luar (a porta dos fundos fica no fim)
  fresta25_fundo / pe_cama25: camadas de plano inteiro usadas em cortes secos (o quintal visto pela fresta; o pé de galo no lençol)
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
    
# ------------------------------------------------------------------ pontos usados pelo visual.py
# quintal (visto da janela)
QU_LUA = (860, 1150, 165)            # cx, cy, raio da lua cheia
QU_MURO = 1590                        # topo do muro (onde o galo pisa)
QU_GALO = (870, QU_MURO)             # pés do galo
QU_VULTO = (470, 1505)               # pés da velha no capim (de costas)
# quarto
QT_CHAO = 1500                        # rodapé da parede do fundo
QT_JAN = (540, 520, 870, 1200)       # janela (caixilho por fora)
QT_VIDRO = (566, 546, 844, 1176)     # vidro (onde a sombra aparece)
QT_RADIO = (710, 1206)               # centro do mostrador do rádio-relógio
QT_VENT = (648, 250)                 # ventilador de teto
QT_CAMA_V = 1392                      # topo do colchão da cama da vó (esquerda)
QT_CAMA_D = 1392                      # topo do colchão da cama da Duda (direita)
# corredor
CO_VP = (720, 1080)
CO_FIM = (520, 760, 920, 1400)
CO_VAO = (600, 880, 840, 1400)
CO_CHAO = 2080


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



# ================================================================== utilidades de natureza
def lamina(d, x, y, alt, rng, cor, larg=3, curva=0.35):
    """uma lâmina de capim: três pontos curvando pro lado"""
    dx = rng.uniform(-1, 1) * alt * curva
    d.line((x, y, x + dx * 0.4, y - alt * 0.55, x + dx, y - alt), fill=cor, width=larg, joint="curve")


def capim_faixa(t, y0, y1, n, seed, alt=(30, 90), cores=None, x0=0, x1=None, larg=(2, 4)):
    """capim em tufos entre y0 e y1 (os pés ficam em y entre y0 e y1; lâminas de variados tons)"""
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


def copa(t, cx, cy, rx, ry, seed, n=34, base=(14, 34, 30), luar=(70, 112, 110), masks=None, lua_lado=1):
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
            x, y = rng.uniform(0, t.W), rng.uniform(0, y1) ** 1.0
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
    pintar(t, R((x0, y0, x1, y1)), (150, 140, 128), tex="reboco", seed=seed, ao=0.0, contorno=0, var=0.1)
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
            pintar(t, R((bx0, y, bx1, y + alt - 5), 3), c, tex="reboco", seed=seed + n, escala=0.3, ao=0.35, contorno=0, var=0.18,
                   grad=(1.12, 0.86))
            n += 1


# ================================================================== QUINTAL (visto da janela, luar)
def quintal25():
    lx, ly, lr = QU_LUA
    t = Tela(W, H, (10, 14, 30))
    # céu: azul-noite no alto, mais claro e arroxeado perto do horizonte e da lua
    pintar(t, R((0, 0, W, 1520)), (8, 12, 38), cor2=(66, 84, 142), grad=(1.0, 1.0), ao=0.0, contorno=0, var=0.06)
    estrelas(t, 1100, 260, 5)
    luz(t, lx, ly, 640, (120, 150, 230), 0.34, ry=700)
    luz(t, lx, ly, 260, (190, 210, 255), 0.4)
    # nuvens finas iluminadas pela lua
    def nuvens(d):
        rng = np.random.default_rng(8)
        for k in range(15):
            cx, cy = rng.uniform(-100, W + 100), rng.uniform(300, 1250)
            rx, ry = rng.uniform(160, 380), rng.uniform(16, 44)
            prox = max(0.0, 1 - math.hypot(cx - lx, (cy - ly) * 0.6) / 700)
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(int(70 + 120 * prox), int(86 + 120 * prox), int(140 + 100 * prox), int(110 + 60 * prox)))
    linhas(t, nuvens, blur=26)
    # lua cheia com crateras
    pintar(t, E((lx - lr, ly - lr, lx + lr, ly + lr)), (240, 240, 224), cor2=(206, 212, 214), tex="reboco", seed=3, escala=0.5, ao=0.1,
           contorno=0, var=0.08, grad=(1.04, 0.92))
    linhas(t, lambda d: [d.ellipse((lx + dx - r, ly + dy - r, lx + dx + r, ly + dy + r), fill=(150, 160, 176, 70))
                         for dx, dy, r in ((-60, -40, 34), (50, 30, 44), (-10, 80, 26), (70, -70, 22), (-80, 50, 20))], blur=6)
    # serra e mata distante (silhuetas em duas camadas, névoa entre elas)
    def serra(base, amp, cor, seed, fase):
        rng = np.random.default_rng(seed)
        pts = [(-20, 1560)]
        for x in range(-20, W + 40, 24):
            pts.append((x, base - amp * (0.5 + 0.5 * math.sin(x / 210 + fase)) - amp * 0.4 * math.sin(x / 71 + fase * 2) - rng.uniform(0, 6)))
        pts.append((W + 40, 1560))
        pintar(t, P(pts), cor, cor2=(cor[0] // 2 + 8, cor[1] // 2 + 10, cor[2] // 2 + 14), tex="reboco", seed=seed, ao=0.0, contorno=0, var=0.1)
    serra(1340, 110, (36, 52, 88), 1, 0.6)
    neblina(t, 1300, 1440, cor=(110, 128, 176), k=0.32, seed=4)
    serra(1420, 80, (22, 36, 56), 2, 2.1)
    # mata de bananeiras/eucaliptos na linha do horizonte (tufos escuros)
    copa(t, 220, 1400, 380, 90, 7, n=70, base=(12, 28, 28), luar=(60, 96, 100))
    copa(t, 1180, 1420, 460, 80, 9, n=80, base=(12, 28, 28), luar=(60, 96, 100))
    neblina(t, 1420, 1540, cor=(96, 118, 150), k=0.3, seed=6)
    # quintal de trás: capim alto com o galinheiro e a cerca
    pintar(t, R((0, 1470, W, 1620)), (22, 40, 40), cor2=(12, 24, 26), tex="reboco", seed=11, escala=0.5, ao=0.0, contorno=0, var=0.2, grad=(1.1, 0.8))
    luz(t, lx - 100, 1530, 520, (90, 130, 190), 0.16, ry=60)
    gx0, gy0, gx1, gy1 = 150, 1330, 430, 1530
    pintar(t, R((gx0, gy0 + 40, gx1, gy1)), (70, 52, 40), tex="madeira", seed=12, ao=0.35, contorno=3, var=0.18, gasto=0.4)
    for xx in range(gx0 + 20, gx1, 40):
        linhas(t, lambda d, xx=xx: d.line((xx, gy0 + 44, xx, gy1), fill=(30, 22, 18, 200), width=2))
    pintar(t, P([(gx0 - 26, gy0 + 50), ((gx0 + gx1) / 2, gy0 - 40), (gx1 + 26, gy0 + 50)]), (96, 104, 114), tex="metal", seed=13, ao=0.3,
           contorno=3, var=0.12, gasto=0.3)
    pintar(t, R((gx0 + 90, gy0 + 120, gx0 + 200, gy1 - 6)), (14, 12, 12), ao=0.1, contorno=2)                     # porta escura do galinheiro
    linhas(t, lambda d: [d.line((gx1 - 90 + k * 22, gy0 + 90, gx1 - 90 + k * 22, gy1 - 30), fill=(150, 160, 170, 140), width=1) for k in range(4)]
           + [d.line((gx1 - 90, gy0 + 90 + k * 28, gx1 - 22, gy0 + 90 + k * 28), fill=(150, 160, 170, 140), width=1) for k in range(5)])
    for x in range(560, W, 150):                                                                                # cerca de arame ao fundo
        pintar(t, R((x - 5, 1450, x + 5, 1560)), (60, 46, 36), tex="madeira_v", seed=x, ao=0.2, contorno=2)
    linhas(t, lambda d: [d.line((560, 1470 + k * 26, W, 1470 + k * 26), fill=(120, 130, 140, 110), width=1) for k in range(4)])
    luz(t, (gx0 + gx1) / 2, 1250, 200, (140, 170, 255), 0.1)
    # muro de tijolo do vizinho (o galo canta aqui em cima)
    mu = QU_MURO
    tijolos(t, 0, mu + 24, W, 1830, 21, cor=(118, 62, 50), alt=36, comp=92)
    pintar(t, R((-20, mu, W + 20, mu + 30), 6), (150, 152, 160), cor2=(108, 112, 124), tex="reboco", seed=22, ao=0.35, contorno=3, var=0.12, gasto=0.35)
    sombra(t, R((-20, mu, W + 20, mu + 30)), 0, 14, 10, 0.5)
    luz(t, lx, mu + 14, 440, (170, 196, 255), 0.42, ry=60)                                                      # luar na tampa do muro
    luz(t, lx, mu + 120, 520, (150, 180, 255), 0.18, ry=130)
    rachaduras(t, (60, mu + 60, W - 60, 1800), n=9, seed=23, cor=(40, 30, 28), alpha=120)
    for (mx0, my0, mw, mh, s_) in ((60, 1740, 260, 80, 34), (1000, 1760, 300, 70, 35)):                           # limo escuro na base
        pintar(t, E((mx0, my0, mx0 + mw, my0 + mh)), (40, 70, 52), tex="tecido", seed=s_, ao=0.0, contorno=0, var=0.3)
    # chão do quintal da frente: grama, terra batida, capim, objetos
    pintar(t, R((0, 1830, W, H)), (26, 46, 40), cor2=(10, 22, 20), tex="reboco", seed=41, escala=0.7, ao=0.0, contorno=0, var=0.25, grad=(1.1, 0.7))
    pintar(t, P([(380, 1830), (760, 1830), (900, H), (160, H)]), (84, 66, 52), cor2=(46, 38, 34), tex="reboco", seed=42, escala=0.6, ao=0.0,
           contorno=0, var=0.2, gasto=0.3, grad=(1.1, 0.8))
    sombra(t, R((0, mu + 30, W, mu + 60)), 0, 40, 30, 0.5)
    luz(t, lx - 160, 1960, 420, (120, 150, 220), 0.16, ry=160)
    pintar(t, E((120, 2040, 250, 2090)), (20, 30, 30), ao=0.0, contorno=0)                                      # sombra do balde
    pintar(t, P([(140, 1920), (230, 1920), (240, 2060), (130, 2060)]), (118, 126, 134), tex="metal", seed=43, ao=0.35, contorno=3, gasto=0.4)
    pintar(t, E((136, 1906, 234, 1934)), (40, 48, 56), ao=0.2, contorno=2)                                       # balde de zinco
    neblina(t, 1700, 1880, cor=(96, 120, 160), k=0.4, seed=44)
    neblina(t, 1900, 2150, cor=(80, 100, 140), k=0.22, seed=45)
    capim_faixa(t, 1860, 2300, 1500, 46, alt=(40, 110))
    vagalumes(t, (180, 1650, 1300, 2050), 14, 47)
    grade(t, k=0.9)
    bloom(t, 175, 36, 0.5)
    vinheta(t, 0.3)
    grao(t, 4, 48)
    t.salvar(os.path.join(OUT, "quintal25_fundo.png"))
    print("ok quintal25_fundo")

    # mangueira à esquerda e bananeiras à direita (camada de natureza mais perto que o muro): sprite
    t2 = Tela(W, H, (0, 0, 0))
    ms = []
    tr = R((60, 760, 150, 2040), 14)
    pintar(t2, tr, (46, 34, 28), tex="madeira_v", seed=51, lado=-0.3, ao=0.3, contorno=3, var=0.2)
    ms.append(tr)
    for (x0_, y0_, x1_, y1_) in ((100, 1000, 330, 880), (90, 1100, -80, 960)):                      # galhos grossos
        g = P([(x0_, y0_), (x1_, y1_), (x1_, y1_ + 38), (x0_, y0_ + 56)])
        pintar(t2, g, (44, 32, 26), tex="madeira_v", seed=52, ao=0.3, contorno=3)
        ms.append(g)
    ms += copa(t2, 110, 700, 330, 330, 53, n=46, base=(14, 40, 34), luar=(76, 124, 118))
    ms += copa(t2, 340, 960, 200, 150, 54, n=16, base=(14, 40, 34), luar=(76, 124, 118))
    for k, (bx, by, alt_) in enumerate(((1260, 2040, 560), (1390, 2060, 440))):                          # bananeiras
        tronco = P([(bx - 22, by), (bx + 22, by), (bx + 16, by - alt_), (bx - 16, by - alt_)])
        pintar(t2, tronco, (56, 78, 52), tex="tecido", seed=55 + k, lado=0.4, ao=0.3, contorno=3, var=0.2)
        ms.append(tronco)
        for j in range(7):
            ang = math.radians(-160 + j * 22 + (k * 9))
            L = alt_ * 0.55
            ex, ey = bx + math.cos(ang) * L, by - alt_ + math.sin(ang) * L * 0.55 + L * 0.28 * abs(math.cos(ang))
            mx_, my_ = (bx + ex) / 2, by - alt_ + math.sin(ang) * L * 0.5 - 40
            f = P([(bx, by - alt_), (mx_ - 10, my_ - 24), (ex, ey), (mx_ + 12, my_ + 26)])
            pintar(t2, f, (40 + 8 * j % 30, 92 + 6 * j, 66), cor2=(24, 60, 44), tex="tecido", seed=57 + j, ao=0.25, contorno=2, var=0.2,
                   lado=0.5)
            ms.append(f)
    luz(t2, lx - 300, 760, 300, (150, 190, 255), 0.18, ry=360)
    escurecer(t2, 0.7, (0.86, 0.94, 1.08))
    grade(t2)
    _sprite(t2, ms, "quintal25_arvores", blur=4)

    # capim da frente do quintal de trás (esconde os pés da velha): sprite
    t3 = Tela(W, H, (0, 0, 0))
    rng = np.random.default_rng(61)
    mk = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mk)
    cores = [(20, 40, 36), (30, 58, 48), (46, 82, 70), (84, 118, 112)]
    pesos = np.array([3, 3, 2, 1.0])
    pesos /= pesos.sum()
    lams = []
    for _ in range(1300):
        x = rng.uniform(0, W)
        y = rng.uniform(1500, 1590)
        a = rng.uniform(34, 100) * (0.7 + 0.6 * (y - 1500) / 90)
        c = cores[int(rng.choice(4, p=pesos))]
        dx = rng.uniform(-1, 1) * a * 0.35
        w_ = int(rng.integers(3, 6))
        pts = [(x, y), (x + dx * 0.4, y - a * 0.55), (x + dx, y - a)]
        dm.line(pts, fill=255, width=w_, joint="curve")
        lams.append((pts, c, w_))
    linhas(t3, lambda d: [d.line(p_, fill=c_ + (255,), width=w2, joint="curve") for p_, c_, w2 in lams])
    escurecer(t3, 0.86, (0.9, 0.96, 1.08))
    luz(t3, lx, 1480, 360, (120, 160, 210), 0.1, ry=50)
    _sprite(t3, [mk], "quintal25_capim", blur=0)

    # primeiro plano: o caixilho da janela com cortina de renda, vidro com reflexo e o rádio-relógio no peitoril (d < 1)
    t4 = Tela(W, H, (0, 0, 0))
    ms = []
    fx0, fx1 = 260, 1180                                        # abertura do vidro (na camada d<1): só uma fatia do caixilho aparece
    for box in ((fx0 - 150, 0, fx0, H), (fx1, 0, fx1 + 150, H), (fx0 - 150, 0, fx1 + 150, 690)):
        m = R(box)
        pintar(t4, m, (206, 200, 186), cor2=(170, 164, 152), tex="madeira", seed=71, ao=0.3, contorno=4, var=0.12, gasto=0.4)
        ms.append(m)
    m = R((fx0 - 150, 1882, fx1 + 150, H))                                                                  # peitoril
    pintar(t4, m, (190, 182, 166), cor2=(120, 112, 100), tex="madeira", seed=72, ao=0.3, contorno=4, var=0.14, gasto=0.4, grad=(1.1, 0.8))
    ms.append(m)
    ms.append(R((fx0 - 14, 690, fx0 + 14, 1882)))
    pintar(t4, ms[-1], (214, 208, 194), tex="madeira_v", seed=73, ao=0.2, contorno=3)                      # batente interno
    ms.append(R((fx1 - 14, 690, fx1 + 14, 1882)))
    pintar(t4, ms[-1], (214, 208, 194), tex="madeira_v", seed=74, ao=0.2, contorno=3)
    ms.append(R((fx0 - 14, 676, fx1 + 14, 706)))
    pintar(t4, ms[-1], (214, 208, 194), tex="madeira", seed=75, ao=0.2, contorno=3)
    for lado, x0_, x1_ in ((-1, fx0 - 10, fx0 + 150), (1, fx1 - 150, fx1 + 10)):                              # cortina de renda (translúcida)
        pts = [(x0_, 706), (x1_, 706), (x1_ - lado * 50, 1300), (x1_ - lado * 30, 1882), (x0_, 1882)]
        pintar(t4, P(pts), (226, 224, 232), cor2=(190, 192, 210), tex="tecido", seed=76 + lado, ao=0.15, contorno=0, var=0.1)
        for k in range(1, 5):
            xk = x0_ + (x1_ - x0_) * k / 5
            linhas(t4, lambda d, xk=xk, lado=lado: d.line((xk, 720, xk - lado * 20, 1870), fill=(140, 144, 170, 120), width=3))
        cm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cm).polygon(pts, fill=125)
        ms.append(cm)
    # rádio-relógio no peitoril (canto de baixo): corpo + mostrador vermelho 3:10 (a hora é parte do cenário nesta cena)
    rx0, ry0, rx1, ry1 = 340, 1744, 640, 1882
    ms.append(R((rx0, ry0, rx1, ry1), 14))
    pintar(t4, ms[-1], (46, 40, 38), cor2=(24, 20, 20), tex="metal", seed=77, ao=0.3, contorno=4, var=0.1)
    ms.append(R((rx0 + 26, ry0 + 22, rx1 - 26, ry0 + 100), 6))
    pintar(t4, ms[-1], (22, 4, 4), ao=0.1, contorno=3)
    linhas(t4, lambda d: [d.text(((rx0 + rx1) / 2, ry0 + 62), "3:10", font=font("Bold", 64), fill=(255, 62, 46, 255), anchor="mm"),
                          d.ellipse((rx0 + 36, ry0 + 112, rx0 + 48, ry0 + 124), fill=(255, 60, 40, 255)),
                          d.text((rx1 - 40, ry0 + 118), "AM", font=font("Bold", 22), fill=(210, 60, 50, 255), anchor="mm")])
    luz(t4, (rx0 + rx1) / 2, ry0 + 60, 150, (255, 50, 40), 0.55, ry=70)
    luz(t4, (rx0 + rx1) / 2, ry0 - 40, 260, (255, 60, 50), 0.12, ry=120)
    escurecer(t4, 0.6, (0.86, 0.92, 1.1))
    luz(t4, 720, 1100, 700, (130, 160, 240), 0.08, ry=900)
    # vidro: reflexo diagonal fraquinho e marcas de dedo/poeira (alpha baixo)
    vid = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(vid)
    dv.polygon([(fx0 + 200, 706), (fx0 + 420, 706), (fx0 + 60, 1500), (fx0 + 0, 1380)], fill=22)
    linhas(t4, lambda d: d.polygon([(fx0 + 200, 706), (fx0 + 420, 706), (fx0 + 60, 1500), (fx0 + 0, 1380)], fill=(190, 210, 255, 255)))
    ms.append(vid)
    grao(t4, 3, 78)
    _sprite(t4, ms, "quintal25_janela", blur=3)


# ================================================================== QUARTO DA VÓ (3h10, só o luar e o rádio-relógio)
def _cama(c, x0, x1, topo, cabeceira, seed, manta_cor, lado_pe):
    """cama de solteira vista de lado: devolve nada; pinta 'tras' (c[0]) e 'manta' (c[1]) (Camadas do plano dos bonecos).
    cabeceira = -1 (esquerda) ou 1 (direita); lado_pe = o outro lado (pés)"""
    tras, frente = c
    pe = x1 if cabeceira < 0 else x0
    cab_x = x0 if cabeceira < 0 else x1
    # sombra no chão
    tras.m(E((x0 - 20, 1520, x1 + 30, 1590), WW))
    pintar(tras.t, E((x0 - 20, 1528, x1 + 30, 1588), WW), (10, 8, 14), ao=0.0, contorno=0)
    for lx_ in (x0 + 14, x1 - 44):                                                                          # pernas
        m = tras.m(R((lx_, 1500, lx_ + 30, 1580), 4, WW))
        pintar(tras.t, m, (80, 56, 40), tex="madeira_v", seed=seed + 1, ao=0.3, contorno=3)
    m = tras.m(R((x0, 1450, x1, 1512), 6, WW))                                                              # lateral do estrado
    pintar(tras.t, m, (104, 72, 50), cor2=(70, 48, 36), tex="madeira", seed=seed + 2, ao=0.35, contorno=3, var=0.14, gasto=0.3)
    m = tras.m(R((x0 + 8, topo, x1 - 8, 1462), 14, WW))                                                     # colchão
    pintar(tras.t, m, (226, 222, 208), cor2=(190, 186, 176), tex="tecido", seed=seed + 3, ao=0.35, contorno=3, var=0.1)
    hx0, hx1 = (cab_x, cab_x + 62) if cabeceira < 0 else (cab_x - 62, cab_x)                                 # cabeceira de madeira com entalhe
    m = tras.m(R((hx0, 1130, hx1, 1560), 18, WW))
    pintar(tras.t, m, (96, 64, 44), cor2=(64, 42, 32), tex="madeira_v", seed=seed + 4, ao=0.4, contorno=4, var=0.16, gasto=0.4)
    m = tras.m(E((hx0 - 14, 1096, hx1 + 14, 1170), WW))
    pintar(tras.t, m, (110, 74, 50), tex="madeira", seed=seed + 5, ao=0.3, contorno=3)
    pl = (cab_x + 70, cab_x + 250) if cabeceira < 0 else (cab_x - 250, cab_x - 70)                           # travesseiro
    m = tras.m(R((pl[0], topo - 90, pl[1], topo + 10), 40, WW))
    pintar(tras.t, m, (238, 236, 228), cor2=(204, 202, 198), tex="tecido", seed=seed + 6, ao=0.4, contorno=3, var=0.08, lado=0.3)
    # frente: pé da cama + colcha de retalhos com a borda caída e o relevo dos pés
    fx0, fx1 = (pe - 62, pe) if cabeceira < 0 else (pe, pe + 62)
    m = frente.m(R((fx0, 1300, fx1, 1560), 14, WW))
    pintar(frente.t, m, (96, 64, 44), cor2=(64, 42, 32), tex="madeira_v", seed=seed + 7, ao=0.4, contorno=4, var=0.16, gasto=0.4)
    a, b = (pl[0] + 20, pe - 20) if cabeceira < 0 else (pe + 20, pl[1] - 20)
    xs = np.linspace(a, b, 14)
    topo_y = [topo - 22 + 8 * math.sin(i * 1.1) - (26 if (cabeceira < 0 and i > 10) or (cabeceira > 0 and i < 3) else 0) for i, _ in enumerate(xs)]
    pts = [(x, y) for x, y in zip(xs, topo_y)] + [(b, 1496), (a, 1496)]
    base = frente.m(P(pts, WW))
    pintar(frente.t, base, manta_cor, tex="tecido", seed=seed + 8, ao=0.35, contorno=3, var=0.22, gasto=0.2, grad=(1.15, 0.78))
    bx = [x for x in np.linspace(a, b, 8)]
    sq = []
    for i in range(len(bx) - 1):
        for j in range(3):
            cor = [(184, 130, 60), (70, 110, 120), (200, 190, 150), (140, 60, 70)][(i + j) % 4]
            yy = topo + 8 + j * 34
            q = P([(bx[i] + 3, yy), (bx[i + 1] - 3, yy), (bx[i + 1] - 3, yy + 30), (bx[i] + 3, yy + 30)], WW)
            sq.append((q, cor, i * 3 + j))
    for q, cor, k in sq:                                                                                      # retalhos só dentro da colcha
        q2 = Image.fromarray(np.minimum(np.asarray(q), np.asarray(base)))
        pintar(frente.t, q2, cor, tex="tecido", seed=seed + 20 + k, ao=0.2, contorno=0, var=0.2)
    dobra = frente.m(R((a, topo - 24, b, topo - 4), 6, WW))                                                   # barra do lençol virada
    pintar(frente.t, Image.fromarray(np.minimum(np.asarray(dobra), np.asarray(base))), (232, 228, 214), tex="tecido", seed=seed + 9, ao=0.3,
           contorno=2, var=0.08)


def quarto25():
    t = Tela(W, H, (40, 44, 70))
    jx0, jy0, jx1, jy1 = QT_JAN
    vx0, vy0, vx1, vy1 = QT_VIDRO
    # parede: papel de parede listrado, lambri mais escuro embaixo
    pintar(t, R((0, 0, W, QT_CHAO)), (104, 112, 146), cor2=(76, 84, 118), tex="papel_parede", seed=1, ao=0.0, contorno=0, var=0.08, grad=(1.05, 0.9))
    pintar(t, R((0, 1180, W, QT_CHAO)), (62, 68, 100), cor2=(48, 52, 80), tex="madeira_v", seed=2, ao=0.0, contorno=0, var=0.1, grad=(1.0, 0.85))
    pintar(t, R((0, 1170, W, 1192)), (190, 186, 178), cor2=(150, 146, 144), tex="madeira", seed=3, ao=0.2, contorno=2)
    pintar(t, R((0, QT_CHAO - 14, W, QT_CHAO + 14)), (200, 196, 188), tex="madeira", seed=4, ao=0.2, contorno=2)
    # o quintal dentro do vidro (outra tela, colada só no vidro)
    ty = Tela(W, H, (10, 14, 34))
    pintar(ty, R((vx0, vy0, vx1, vy1)), (8, 12, 40), cor2=(78, 98, 156), grad=(1, 1), ao=0, contorno=0, var=0.05)
    estrelas_ = np.random.default_rng(3)
    luz(ty, 690, 790, 220, (150, 180, 250), 0.45)
    pintar(ty, E((690 - 56, 790 - 56, 690 + 56, 790 + 56)), (240, 240, 226), cor2=(210, 214, 214), tex="reboco", ao=0.05, contorno=0, var=0.08)
    pintar(ty, P([(vx0, 1000), (640, 930), (760, 990), (vx1, 940), (vx1, 1100), (vx0, 1100)]), (24, 38, 66), ao=0, contorno=0, var=0.08)
    copa(ty, 620, 1010, 200, 50, 5, n=40, base=(12, 28, 28), luar=(60, 96, 100))
    copa(ty, 790, 1000, 120, 50, 6, n=26, base=(12, 28, 28), luar=(60, 96, 100))
    tijolos(ty, vx0, 1056, vx1, vy1, 7, cor=(110, 60, 50), alt=26, comp=70)
    pintar(ty, R((vx0 - 4, 1040, vx1 + 4, 1062), 4), (150, 152, 160), cor2=(108, 112, 124), tex="reboco", ao=0.3, contorno=2)
    luz(ty, 690, 1050, 200, (170, 196, 255), 0.3, ry=30)
    neblina(ty, 1090, 1170, cor=(110, 130, 170), k=0.3, seed=9)
    gm = np.asarray(R((vx0, vy0, vx1, vy1)), np.float32)[..., None] / 255
    t.a = t.a * (1 - gm) + ty.a * gm
    # criado-mudo + rádio-relógio
    sombra(t, R((600, 1250, 840, 1508)), 14, 8, 16, 0.5)
    pintar(t, R((590, 1262, 830, 1500), 6), (100, 70, 48), cor2=(66, 44, 34), tex="madeira", seed=11, lado=-0.3, ao=0.35, contorno=3, var=0.14, gasto=0.4)
    pintar(t, R((576, 1236, 844, 1268), 6), (130, 92, 62), tex="madeira", seed=12, ao=0.25, contorno=3, gasto=0.3)
    pintar(t, R((612, 1296, 808, 1380), 6), (86, 58, 40), tex="madeira", seed=13, ao=0.4, contorno=3)
    pintar(t, E((700, 1330, 720, 1350)), (190, 160, 90), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((612, 1396, 808, 1486), 6), (86, 58, 40), tex="madeira", seed=14, ao=0.4, contorno=3)
    pintar(t, R((640, 1170, 780, 1238), 10), (44, 40, 40), cor2=(26, 22, 22), tex="metal", seed=15, ao=0.3, contorno=3)
    pintar(t, R((664, 1178, 756, 1218), 4), (30, 4, 4), ao=0.1, contorno=2)
    linhas(t, lambda d: [d.line((772, 1170, 800, 1120), fill=(120, 120, 126, 255), width=3), d.ellipse((762, 1226, 770, 1234), fill=(255, 70, 50, 255))])
    # copo d'água, terço
    pintar(t, P([(600, 1236), (630, 1236), (626, 1190), (604, 1190)]), (180, 210, 230), ao=0.2, contorno=2, var=0.05)
    # santo na parede (quadro com moldura entalhada, auréola dourada, terço)
    quadro_x = (230, 560, 410, 800)
    pintar(t, R(quadro_x, 8), (96, 64, 44), tex="madeira", seed=16, ao=0.3, contorno=3)
    pintar(t, R((quadro_x[0] + 14, quadro_x[1] + 14, quadro_x[2] - 14, quadro_x[3] - 14)), (196, 180, 140), cor2=(150, 136, 110), ao=0.2, contorno=2)
    sx = (quadro_x[0] + quadro_x[2]) / 2
    pintar(t, P([(sx - 36, 760), (sx + 36, 760), (sx + 28, 650), (sx - 28, 650)]), (60, 84, 150), tex="tecido", seed=17, ao=0.3, contorno=2)
    pintar(t, E((sx - 20, 596, sx + 20, 640)), (226, 190, 160), ao=0.2, contorno=2)
    linhas(t, lambda d: [d.ellipse((sx - 38, 578, sx + 38, 652), outline=(236, 196, 80, 255), width=5)])
    linhas(t, lambda d: [d.line((sx - 3, 800, sx - 3, 830), fill=(70, 50, 36, 255), width=3)]
           + [d.ellipse((sx - 8 + (k % 2) * 4, 830 + k * 14, sx + 2 + (k % 2) * 4, 840 + k * 14), fill=(120, 40, 40, 255)) for k in range(5)])
    pintar(t, R((sx - 70, 842, sx + 70, 858), 4), (110, 76, 52), tex="madeira", ao=0.2, contorno=2)                  # prateleirinha com a vela
    pintar(t, R((sx + 30, 800, sx + 44, 842)), (236, 232, 214), ao=0.1, contorno=2)
    luz(t, sx + 37, 794, 40, (255, 150, 70), 0.55)
    # chapéu de palha da vó pendurado + calendário
    linhas(t, lambda d: d.line((1130, 700, 1130, 724), fill=(60, 44, 34, 255), width=4))
    pintar(t, E((1060, 724, 1200, 770)), (206, 176, 112), tex="tecido", seed=18, escala=0.6, ao=0.3, contorno=3, var=0.2)
    pintar(t, E((1090, 704, 1170, 748)), (196, 164, 100), tex="tecido", seed=19, escala=0.6, ao=0.3, contorno=3, var=0.2)
    pintar(t, R((1100, 726, 1160, 736)), (150, 50, 50), ao=0.1, contorno=1)
    quadro(t, [(960, 470), (1060, 470), (1060, 620), (960, 620)], moldura=(80, 56, 40), conteudo="paisagem", seed=20)
    # piso de tábua, tapete trançado, luar da janela no chão
    pintar(t, R((0, QT_CHAO + 14, W, H)), (118, 82, 58), cor2=(54, 36, 30), tex="madeira", seed=21, escala=1.3, grad=(1.0, 0.75), ao=0.0, contorno=0,
           var=0.2, gasto=0.4)
    linhas(t, lambda d: [d.line((x, QT_CHAO + 14, 648 + (x - 648) * 3.2, H), fill=(54, 34, 26, 150), width=3) for x in range(-700, W + 700, 130)]
           + [d.line((0, y, W, y), fill=(54, 34, 26, 60), width=2) for y in (1560, 1660, 1790, 1960, 2160)])
    pintar(t, P([(380, 1800), (920, 1800), (1100, 2090), (210, 2090)]), (130, 76, 64), cor2=(86, 46, 50), tex="tapete", seed=22, escala=0.8, ao=0.2,
           contorno=3, var=0.25, gasto=0.3)
    linhas(t, lambda d: [d.polygon([(400 - k * 10, 1820 + k * 20), (900 + k * 10, 1820 + k * 20), (1070 + k * 12, 2070 - k * 14), (240 - k * 12, 2070 - k * 14)],
                                   outline=(210, 190, 150, 150), width=3) for k in (0, 1)])
    luzp = Image.new("L", (W, H), 0)
    ImageDraw.Draw(luzp).polygon([(566, QT_CHAO + 14), (844, QT_CHAO + 14), (520, 2150), (60, 2150)], fill=60)
    ImageDraw.Draw(luzp).line((705, QT_CHAO + 14, 290, 2150), fill=0, width=24)
    luzp = luzp.filter(ImageFilter.GaussianBlur(14))
    lp = np.asarray(luzp, np.float32)[..., None] / 255
    t.a = t.a + lp * np.array((150, 180, 255), np.float32) * 0.55
    # chinelos ao lado da cama da vó
    for xx in (330, 380):
        pintar(t, E((xx, 1960, xx + 40, 1996)), (200, 70, 60), tex="tecido", ao=0.3, contorno=2)
    # luzes: luar na parede (azul), vermelho do rádio, vela do santo, bloom
    luz(t, 705, 860, 500, (140, 170, 250), 0.38, ry=620)
    luz(t, 705, 1210, 200, (255, 50, 40), 0.3, ry=120)
    luz(t, 705, 1480, 360, (255, 50, 40), 0.1, ry=60)
    luz(t, 340, 800, 200, (255, 140, 70), 0.14)
    escurecer(t, 0.9, (0.9, 0.95, 1.08))
    grade(t, k=0.9)
    bloom(t, 170, 30, 0.5)
    vinheta(t, 0.35)
    grao(t, 4, 24)
    t.salvar(os.path.join(OUT, "quarto25_fundo.png"))
    print("ok quarto25_fundo")

    # camas (camadas do plano dos bonecos): a da vó à esquerda, a da Duda à direita
    cv = (Camada(), Camada())
    _cama(cv, 20, 590, QT_CAMA_V, -1, 100, (150, 66, 74), 1)
    for nome, c in zip(("qt_cama_v_tras", "qt_cama_v_manta"), cv):
        c.salvar(nome, lambda tt: (escurecer(tt, 0.82, (0.88, 0.94, 1.1)), luz(tt, 400, 1350, 360, (140, 170, 250), 0.14, ry=140), grade(tt)))
    cd = (Camada(), Camada())
    _cama(cd, 880, 1290, QT_CAMA_D, 1, 200, (70, 100, 130), -1)
    for nome, c in zip(("qt_cama_d_tras", "qt_cama_d_manta"), cd):
        c.salvar(nome, lambda tt: (escurecer(tt, 0.82, (0.88, 0.94, 1.1)), luz(tt, 960, 1350, 360, (140, 170, 250), 0.14, ry=140), grade(tt)))

    # janela por cima da sombra: caixilho, divisória, cortina de voile (translúcida) e reflexo do vidro (d = 1.3)
    t2 = Tela(W, H, (0, 0, 0))
    ms = []
    for box in ((jx0, jy0, jx1, vy0), (jx0, vy1, jx1, jy1), (jx0, jy0, vx0, jy1), (vx1, jy0, jx1, jy1), (790, vy0, 806, vy1)):
        m = R(box)
        pintar(t2, m, (206, 200, 188), cor2=(160, 154, 146), tex="madeira", seed=31, ao=0.3, contorno=3, var=0.12, gasto=0.4)
        ms.append(m)
    m = R((jx0 - 24, jy1, jx1 + 24, jy1 + 30), 4)
    pintar(t2, m, (196, 188, 172), tex="madeira", seed=32, ao=0.3, contorno=3)
    ms.append(m)
    vo = Image.new("L", (W, H), 0)
    dvo = ImageDraw.Draw(vo)
    for pts in ([(vx0 - 6, vy0 - 6), (vx0 + 80, vy0 - 6), (vx0 + 40, vy1), (vx0 - 6, vy1)], [(vx1 + 6, vy0 - 6), (vx1 - 80, vy0 - 6), (vx1 - 40, vy1), (vx1 + 6, vy1)]):
        dvo.polygon(pts, fill=150)
    ms.append(vo)
    pintar(t2, P([(vx0 - 6, vy0 - 6), (vx0 + 80, vy0 - 6), (vx0 + 40, vy1), (vx0 - 6, vy1)]), (226, 228, 240), tex="tecido", seed=33, ao=0, contorno=0, var=0.1)
    pintar(t2, P([(vx1 + 6, vy0 - 6), (vx1 - 80, vy0 - 6), (vx1 - 40, vy1), (vx1 + 6, vy1)]), (226, 228, 240), tex="tecido", seed=34, ao=0, contorno=0, var=0.1)
    pintar(t2, R((jx0 - 30, jy0 - 36, jx1 + 30, jy0 - 14), 5), (80, 56, 40), tex="madeira", ao=0.2, contorno=2)       # varão
    ms.append(R((jx0 - 30, jy0 - 36, jx1 + 30, jy0 - 14), 5))
    gl = Image.new("L", (W, H), 0)
    ImageDraw.Draw(gl).polygon([(vx0 + 70, vy0), (vx0 + 150, vy0), (vx0 + 20, vy1), (vx0, vy1 - 80)], fill=26)
    linhas(t2, lambda d: d.polygon([(vx0 + 70, vy0), (vx0 + 150, vy0), (vx0 + 20, vy1), (vx0, vy1 - 80)], fill=(200, 220, 255, 255)))
    ms.append(gl)
    escurecer(t2, 0.82, (0.88, 0.94, 1.1))
    luz(t2, 705, 700, 300, (140, 170, 250), 0.1)
    grao(t2, 3, 35)
    _sprite(t2, ms, "quarto25_janela", blur=0)

    # mosquiteiros (translúcidos) por cima das camas (d = 1.15)
    t3 = Tela(W, H, (232, 238, 255))
    mk = Image.new("L", (W, H), 0)
    dk = ImageDraw.Draw(mk)
    dobras = []
    for cx_, x0_, x1_ in ((305, -10, 625), (1085, 850, 1300)):
        dk.polygon([(cx_ - 20, 400), (cx_ + 20, 400), (x1_, 1556), (x0_, 1556)], fill=34)
        for k in range(1, 11):
            xe = x0_ + (x1_ - x0_) * k / 11
            dobras.append(((cx_ + (xe - cx_) * 0.06, 410), (xe, 1552)))
        dk.ellipse((cx_ - 22, 380, cx_ + 22, 420), fill=210)
        dk.line((cx_, 0, cx_, 390), fill=200, width=4)
        dk.line((x0_, 1556, x1_, 1556), fill=120, width=6)
    for a_, b_ in dobras:
        dk.line((*a_, *b_), fill=38, width=3)
    linhas(t3, lambda d: [d.line((*a_, *b_), fill=(250, 252, 255, 255), width=4) for a_, b_ in dobras])
    escurecer(t3, 0.8, (0.88, 0.94, 1.1))
    _sprite(t3, [mk], "quarto25_mosq", blur=0)


# ================================================================== CORREDOR ESCURO ATÉ A COZINHA (luar azul no fim)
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
    kx0, ky0, kx1, ky1 = CO_VAO
    t = Tela(W, H, (40, 36, 40))
    pintar(t, P([(-400, -600), (W + 400, -600), (ex1, ey0), (ex0, ey0)]), (110, 104, 108), cor2=(86, 80, 86), tex="reboco", seed=1, ao=0.0, contorno=0, var=0.06)
    pintar(t, P([(-400, -600), (ex0, ey0), (ex0, ey1), (-400, 2760)]), (116, 100, 104), cor2=(84, 72, 82), tex="papel_parede", seed=2, ao=0.0,
           contorno=0, var=0.08, gasto=0.25, lado=0.8)
    pintar(t, P([(W + 400, -600), (ex1, ey0), (ex1, ey1), (W + 400, 2760)]), (102, 90, 98), cor2=(74, 66, 78), tex="papel_parede", seed=3, ao=0.0,
           contorno=0, var=0.08, gasto=0.25, lado=-0.8)
    linhas(t, lambda d: [d.line(((-400, -600), (ex0, ey0)), fill=(40, 34, 40, 200), width=4), d.line(((W + 400, -600), (ex1, ey0)), fill=(40, 34, 40, 200), width=4)])
    pintar(t, R((ex0, ey0, ex1, ey1)), (100, 96, 112), tex="reboco", seed=4, ao=0.2, contorno=2, var=0.12)
    # a cozinha lá no fundo, só de luar: janela com cortina, fogão com a panela, azulejo e a porta dos fundos com a fresta de luz
    pintar(t, R((kx0 - 14, ky0 - 14, kx1 + 14, ky1)), (70, 50, 40), tex="madeira", seed=5, ao=0.2, contorno=3)
    pintar(t, R((kx0, ky0, kx1, ky1)), (76, 94, 138), cor2=(56, 72, 112), tex="reboco", seed=6, ao=0.1, contorno=2, var=0.1)
    pintar(t, R((kx0, 1010, kx1, 1220)), (140, 156, 190), cor2=(100, 116, 156), ao=0.0, contorno=0, var=0.08)
    linhas(t, lambda d: [d.line((x, 1010, x, 1220), fill=(80, 96, 130, 180), width=1) for x in range(kx0, kx1, 24)]
           + [d.line((kx0, y, kx1, y), fill=(80, 96, 130, 180), width=1) for y in range(1010, 1220, 24)])
    pintar(t, R((kx0, 1220, kx1, ky1)), (110, 124, 160), cor2=(84, 94, 130), tex="reboco", seed=7, ao=0.0, contorno=0)
    pintar(t, R((kx0 + 22, 930, kx0 + 100, 1070)), (180, 206, 246), cor2=(110, 140, 210), ao=0.0, contorno=2)                  # janelinha com luar
    pintar(t, P([(kx0 + 16, 924), (kx0 + 44, 924), (kx0 + 38, 1090), (kx0 + 12, 1090)]), (200, 196, 150), tex="tecido", seed=8, ao=0.2, contorno=2)  # cortina
    pintar(t, R((kx0 + 128, 1130, kx0 + 220, 1300), 4), (84, 86, 96), tex="metal", seed=9, ao=0.3, contorno=2)                  # fogão
    pintar(t, R((kx0 + 140, 1090, kx0 + 200, 1130), 4), (70, 70, 78), tex="metal", seed=10, ao=0.3, contorno=2)                  # panela
    pintar(t, R((kx0 + 130, 1124, kx0 + 210, 1134)), (50, 50, 56), ao=0.1, contorno=1)
    pintar(t, R((kx0 + 96, 960, kx0 + 126, 1300), 3), (86, 58, 44), tex="madeira_v", seed=11, ao=0.3, contorno=2)               # porta dos fundos
    linhas(t, lambda d: d.line((kx0 + 111, 960, kx0 + 111, 1300), fill=(190, 214, 255, 255), width=2))                          # a fresta
    luz(t, kx0 + 111, 1130, 14, (180, 210, 255), 0.8, ry=160)
    pintar(t, R((kx0, 1300, kx1, ky1)), (118, 136, 176), cor2=(86, 100, 140), tex="tapete", seed=12, escala=0.5, ao=0.0, contorno=0)  # piso de ladrilho
    # piso de taco, passadeira, rodapé
    pintar(t, P([(ex0, ey1), (ex1, ey1), (W + 400, 2760), (-400, 2760)]), (112, 78, 56), tex="madeira", seed=13, escala=1.4, grad=(0.75, 1.05), ao=0.0,
           contorno=0, var=0.18, gasto=0.3)
    def tacos(d):
        for k in range(-9, 10):
            xe = vx + k * 44
            d.line((xe, ey1, vx + (xe - vx) * (H + 400 - vy) / (ey1 - vy), H + 400), fill=(60, 40, 30, 160), width=3)
        for f in (0.08, 0.2, 0.36, 0.56, 0.8):
            y = ey1 + (H - ey1) * f
            d.line((0, y, W, y), fill=(60, 40, 30, 90), width=2)
    linhas(t, tacos)
    fx = lambda xe, y: vx + (xe - vx) * (y - vy) / (ey1 - vy)
    pas = [(fx(640, 1480), 1480), (fx(800, 1480), 1480), (fx(800, H + 300), H + 300), (fx(640, H + 300), H + 300)]
    pintar(t, P(pas), (110, 52, 56), cor2=(80, 40, 46), tex="tapete", seed=14, escala=0.8, ao=0.25, contorno=2, var=0.2, gasto=0.2)
    for lado, x_a, x_b in ((-1, -400, ex0), (1, ex1, W + 400)):
        pintar(t, P(_wq(lado, x_a, x_b, 0.0, 0.035)), (170, 164, 156), ao=0.1, contorno=2, var=0.1)
    # parede direita: quadro de santo, quadro de família, porta do quarto fechada, planta
    quadro(t, _wq(1, 1010, 1150, 0.5, 0.74), conteudo="foto", seed=15)
    pintar(t, P(_wq(1, 1220, 1420, 0.0, 0.8)), (84, 58, 44), tex="madeira_v", seed=16, ao=0.3, contorno=4, var=0.15)
    planta(t, 975, _wp(1, 975, 0.0)[1] + 6, 230, seed=17)
    # parede esquerda: aparador com abajur apagado e porta-retrato, rodapé, interruptor
    ax0, ax1 = 400, 492
    top_l, top_r = _wp(-1, ax0, 0.34), _wp(-1, ax1, 0.34)
    tampo = [top_l, top_r, (top_r[0] + 40, top_r[1] + 26), (top_l[0] + 52, top_l[1] + 40)]
    frente = [tampo[3], tampo[2], (tampo[2][0], tampo[2][1] + 80), (tampo[3][0], tampo[3][1] + 92)]
    pintar(t, P(frente), (84, 56, 40), tex="madeira", seed=18, ao=0.3, contorno=3)
    pintar(t, P(tampo), (118, 82, 56), tex="madeira", seed=19, ao=0.2, contorno=3)
    for xp in (frente[3][0] + 6, frente[2][0] - 10):
        yb_ = frente[3][1] if xp < 470 else frente[2][1]
        pintar(t, R((xp - 5, yb_, xp + 5, yb_ + 120)), (70, 46, 34), tex="madeira", ao=0.2, contorno=2)
    lx, ly = (tampo[0][0] + tampo[2][0]) / 2 - 6, (tampo[0][1] + tampo[2][1]) / 2
    pintar(t, R((lx - 4, ly - 70, lx + 4, ly)), (120, 108, 90), tex="metal", ao=0.1, contorno=1)
    pintar(t, P([(lx - 22, ly - 110), (lx + 22, ly - 110), (lx + 36, ly - 66), (lx - 36, ly - 66)]), (170, 160, 140), ao=0.15, contorno=2)      # apagado
    pintar(t, R((lx + 26, ly - 40, lx + 52, ly - 4)), (50, 44, 44), ao=0.2, contorno=2)
    pintar(t, R((lx + 30, ly - 36, lx + 48, ly - 8)), (150, 170, 190), ao=0.0, contorno=0)
    # luzes: o luar azul vindo da cozinha (muito), o piso azulado, o vermelho fraco do rádio do quarto (porta no fundo), grade
    luz(t, (kx0 + kx1) / 2, 1150, 280, (110, 150, 240), 0.55, ry=380)
    luz(t, (kx0 + kx1) / 2, 1560, 320, (100, 140, 235), 0.4, ry=160)
    luz(t, 200, 2100, 600, (255, 60, 50), 0.05, ry=400)
    luz(t, 1400, 400, 500, (80, 100, 170), 0.1)
    escurecer(t, 0.62, (0.82, 0.92, 1.15))
    neblina(t, 1500, 1800, cor=(70, 86, 130), k=0.12, seed=20)
    grade(t)
    bloom(t, 150, 34, 0.7)
    vinheta(t, 0.4)
    grao(t, 4, 21)
    t.salvar(os.path.join(OUT, "corredor25_fundo.png"))
    print("ok corredor25_fundo")

    # cabideiro de primeiro plano (casaco, guarda-chuva) no canto direito, escuro e desfocado; camada do plano dos bonecos (sai no corte da fresta)
    c = Camada()
    cx_ = 1180
    tr = c.m(R((cx_ - 12, 520, cx_ + 12, 2240), 6, WW))
    pintar(c.t, tr, (60, 44, 36), tex="madeira_v", seed=30, lado=-0.5, ao=0.2, contorno=3)
    pintar(c.t, c.m(E((cx_ - 120, 2200, cx_ + 120, 2280), WW)), (50, 38, 30), tex="madeira", ao=0.3, contorno=3)
    pintar(c.t, c.m(P([(cx_ - 20, 570), (cx_ + 26, 570), (cx_ + 120, 800), (cx_ + 136, 1290), (cx_ - 50, 1290), (cx_ - 70, 800)], WW)), (62, 72, 56),
           cor2=(44, 52, 40), tex="tecido", seed=31, ao=0.35, contorno=3, var=0.2)
    pintar(c.t, c.m(P([(cx_ + 50, 1500), (cx_ + 100, 1500), (cx_ + 84, 2230), (cx_ + 66, 2230)], WW)), (28, 30, 44), tex="tecido", ao=0.3, contorno=2)
    pintar(c.t, c.m(R((cx_ - 250, 1060, cx_ - 70, 1310), 18, WW)), (150, 62, 52), cor2=(110, 44, 40), tex="tecido", seed=32, ao=0.35, contorno=3, var=0.2)
    c.salvar("corredor25_cabideiro", lambda tt: (escurecer(tt, 0.5, (0.84, 0.92, 1.12)), grade(tt)))


# ================================================================== camadas de plano inteiro (cortes secos de câmera)
def fresta25():
    """o quintal visto pela fresta da porta dos fundos: madeira escura em volta, uma abertura vertical (lente) com o quintal azul-luar,
    capim, névoa e o galinheiro ao longe. A velha de costas é desenhada por cima (visual.py), por trás da moldura de madeira."""
    t = Tela(WW, H, (8, 8, 14))
    # o que se vê pela abertura (quintal): céu, lua atrás, mata, muro baixo, capim e névoa
    pintar(t, R((0, 0, WW, 1500), 0, WW), (10, 16, 46), cor2=(84, 104, 168), grad=(1, 1), ao=0, contorno=0, var=0.05)
    luz(t, 760, 700, 420, (130, 160, 240), 0.5, ry=520)
    pintar(t, E((690, 620, 830, 760), WW), (238, 238, 224), cor2=(206, 210, 212), tex="reboco", ao=0.05, contorno=0, var=0.08)
    estrelas(t, 600, 60, 3)
    copa(t, 300, 1180, 420, 160, 4, n=60, base=(12, 28, 28), luar=(60, 96, 100))
    copa(t, 1000, 1200, 420, 150, 5, n=60, base=(12, 28, 28), luar=(60, 96, 100))
    pintar(t, R((0, 1280, WW, H), 0, WW), (24, 44, 42), cor2=(8, 18, 18), tex="reboco", seed=6, escala=0.6, ao=0, contorno=0, var=0.25, grad=(1.1, 0.7))
    pintar(t, R((120, 1090, 380, 1330), 0, WW), (66, 50, 40), tex="madeira", seed=7, ao=0.3, contorno=3, gasto=0.4)                    # galinheiro
    pintar(t, P([(96, 1110), (250, 1020), (404, 1110)], WW), (86, 92, 102), tex="metal", seed=8, ao=0.3, contorno=3)
    neblina(t, 1180, 1420, cor=(100, 124, 170), k=0.5, seed=9)
    capim_faixa(t, 1500, 2200, 1700, 10, alt=(60, 160), x1=WW)
    neblina(t, 1700, 2000, cor=(90, 112, 160), k=0.5, seed=11)
    grade(t)
    bloom(t, 170, 30, 0.5)
    vinheta(t, 0.35)
    grao(t, 4, 12)
    t.salvar(os.path.join(OUT, "fresta25_fundo.png"))
    # a moldura de madeira da porta com a fresta (lente): PNG com buraco transparente na abertura; a velha entra por baixo dela
    mold = Tela(WW, H, (0, 0, 0))
    mk = Image.new("L", (WW, H), 255)
    ImageDraw.Draw(mk).polygon(_lente(648, 150, 1930, 300), fill=0)
    mk = mk.filter(ImageFilter.GaussianBlur(3))
    pintar(mold, R((0, 0, WW, H), 0, WW), (46, 30, 24), cor2=(24, 16, 14), tex="madeira_v", seed=13, escala=1.2, ao=0.0, contorno=0, var=0.25,
           gasto=0.5, grad=(1.1, 0.7))
    linhas(mold, lambda d: [d.line((x, 0, x + 6, H), fill=(14, 8, 8, 200), width=4) for x in range(70, WW, 190)])
    im = Image.fromarray(np.clip(mold.a, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(mk)
    im.save(os.path.join(OUT, "fresta25_moldura.png"))
    # capim e névoa por cima dos pés da velha (a névoa fecha embaixo)
    fr = Tela(WW, H, (84, 106, 150))
    mk = Image.new("L", (WW, H), 0)
    dm = ImageDraw.Draw(mk)
    rng = np.random.default_rng(15)
    cores = [(20, 40, 36), (30, 58, 48), (46, 82, 70), (84, 118, 112)]
    lams = []
    for _ in range(1300):
        x, y = rng.uniform(0, WW), rng.uniform(1780, 2300)
        al = rng.uniform(70, 200)
        c = cores[int(rng.integers(0, 4))]
        dx = rng.uniform(-1, 1) * al * 0.3
        pts = [(x, y), (x + dx * 0.4, y - al * 0.55), (x + dx, y - al)]
        w_ = int(rng.integers(4, 8))
        dm.line(pts, fill=255, width=w_, joint="curve")
        lams.append((pts, c, w_))
    linhas(fr, lambda d: [d.line(p_, fill=c_ + (255,), width=w2, joint="curve") for p_, c_, w2 in lams])
    ramp = (np.clip((np.arange(H) - 1640) / 260, 0, 1) * 0.93)[:, None] * np.ones((1, WW))
    al = np.maximum(np.asarray(mk, np.float32) / 255, ramp)
    im = Image.fromarray(np.clip(fr.a, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    im.save(os.path.join(OUT, "fresta25_frente.png"))
    print("ok fresta25_fundo / fresta25_moldura / fresta25_frente")


def _lente(cx, y0, y1, larg):
    """abertura vertical em forma de lente (fina em cima e embaixo, larga no meio), meia-largura 'larg'"""
    pts = []
    n = 24
    for i in range(n + 1):
        u = i / n
        y = y0 + (y1 - y0) * u
        pts.append((cx - larg * math.sin(math.pi * u) ** 0.55, y))
    for i in range(n, -1, -1):
        u = i / n
        y = y0 + (y1 - y0) * u
        pts.append((cx + larg * math.sin(math.pi * u) ** 0.55, y))
    return pts


def pe_cama25():
    """o último segundo da cena 4: a cama da vó vista de perto, o lençol e, saindo de baixo dele, o pé de galo (o pé é desenhado em visual.py)"""
    t = Tela(WW, H, (30, 30, 50))
    pintar(t, R((0, 0, WW, 1500), 0, WW), (90, 98, 130), cor2=(64, 72, 106), tex="papel_parede", seed=1, ao=0, contorno=0, var=0.08, grad=(1.05, 0.85))
    pintar(t, R((0, 1500, WW, H), 0, WW), (112, 78, 56), cor2=(48, 32, 28), tex="madeira", seed=2, escala=1.3, ao=0, contorno=0, var=0.2, grad=(1.0, 0.7))
    # cama de perto: pé da cama (madeira), colchão, lençol branco com a barra caída, pregas
    sombra(t, R((100, 1180, 1200, 1500), 0, WW), 0, 30, 40, 0.6)
    pintar(t, R((60, 900, 170, 1760), 20, WW), (96, 64, 44), cor2=(60, 40, 32), tex="madeira_v", seed=3, ao=0.4, contorno=4, var=0.16, gasto=0.4)
    pintar(t, P([(170, 1180), (1296, 1100), (1296, 1700), (170, 1700)], WW), (226, 222, 210), cor2=(168, 166, 170), tex="tecido", seed=4, ao=0.3, contorno=3, var=0.12)
    pintar(t, P([(170, 1260), (1296, 1180), (1296, 1290), (170, 1380)], WW), (236, 232, 220), tex="tecido", seed=5, ao=0.3, contorno=2, var=0.1)
    linhas(t, lambda d: [d.line((170 + k * 120, 1380 + k * 4, 250 + k * 150, 1700), fill=(140, 140, 156, 120), width=5) for k in range(8)])
    luz(t, 700, 1000, 520, (140, 170, 250), 0.3, ry=400)
    luz(t, 640, 1550, 400, (255, 50, 40), 0.06, ry=100)
    escurecer(t, 0.82, (0.88, 0.94, 1.1))
    grade(t)
    bloom(t, 170, 30, 0.4)
    vinheta(t, 0.45)
    grao(t, 4, 6)
    t.salvar(os.path.join(OUT, "pe_cama25_fundo.png"))
    print("ok pe_cama25_fundo")


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do teto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
C25 = dict(
    quintal=dict(fundo="quintal25_fundo",
                 chao=((0, 3.0), (1300, 2.6), (1480, 1.9), (1580, 1.35), (1830, 1.3), (2304, 1.0)),
                 sprites=(("quintal25_arvores", 1.55, 3), ("quintal25_capim", 1.9, 0), ("quintal25_janela", 0.7, 0)),
                 desfoque=8),
    quarto=dict(fundo="quarto25_fundo",
                chao=((0, 1.3), (1500, 1.3), (1900, 1.1), (2304, 0.95)),
                sprites=(("quarto25_janela", 1.3, 0), ("quarto25_mosq", 1.15, 0)),
                desfoque=7),
    corredor=dict(fundo="corredor25_fundo",
                  chao=((0, 1.15), (760, 1.8), (1400, 1.8), (2080, 1.0), (2304, 0.9)),
                  sprites=(),
                  desfoque=8),
    quarto_vazio=dict(fundo="quarto25_fundo",
                      chao=((0, 1.3), (1500, 1.3), (1900, 1.1), (2304, 0.95)),
                      sprites=(("quarto25_janela", 1.3, 5),),
                      desfoque=7),
)
TODOS = dict(quintal25=quintal25, quarto25=quarto25, corredor25=corredor25, fresta25=fresta25, pe_cama25=pe_cama25)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
