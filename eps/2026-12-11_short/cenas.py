# -*- coding: utf-8 -*-
"""Cenários do Short "Mula sem Cabeça", desenhados 100% em código e em CAMADAS para o motor 2.5D (nada de Figma ou imagem de IA).
Short: plano dos bonecos 1296x2304, fundo 1536 de largura. Acabamento da regra 46: textura e variação de cor em tudo, várias luzes
(luar azul, fogo laranja, abajur), grade de cor, bloom, natureza em camadas com luar.

Cenários (C25 no fim do arquivo):
  pasto     o pasto do sítio visto da janela do quarto da Bia (gancho)      quarto / quarto_q   quarto da Bia (noite / flashback aceso)
  corredor  corredor com janela, aparador e a porta da frente                corredor_q          o mesmo, com a janela estourada
  porta_f   a porta da frente, plano baixo, com a fechadura                  pais                quarto dos pais (duas camas de solteiro)
  varanda   varanda, mesa, terreiro e varal visto de fora                    cozinha             cozinha à noite, janelão, porta dos fundos, mesa
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar,
                       sombra, vinheta, _ruido)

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
# quarto da Bia
QU_PISO, QU_CHAO = 1480, 1960
QU_PORTA = (70, 700, 380, 1480)              # porta (esquerda)
QU_JANELA = (470, 640, 830, 1120)            # janela (centro)
# corredor (perspectiva)
CO_VP = (720, 1080)
CO_FIM = (520, 760, 920, 1400)
CO_PORTA = (580, 800, 860, 1400)             # porta da frente no fim do corredor
CO_CHAO = 2080
CO_JAN = (200, 430)                          # janela da parede da esquerda: x0, x1 na tela
# porta (plano baixo)
PF_PORTA = (260, 300, 1040, 1760)
PF_FECH = (900, 1180)                        # buraco da fechadura
PF_PISO = 1760
# quarto dos pais
PA_PISO, PA_CHAO = 1520, 2010
PA_CAMA_P = (180, 600)                       # cama do pai (x0, x1) no pé
PA_CAMA_M = (690, 1110)                      # cama da mãe
# varanda
VA_PISO = 1480
VA_CHAO = 2030
VA_MESA = (330, 930)                         # mesa da varanda (x0, x1)
VA_VARAL = (60, 1240, 1190)                  # postes x0, x1 e y da linha
# cozinha
CZ_PISO, CZ_CHAO = 1500, 1980
CZ_JAN = (600, 730, 980, 1300)               # janelão: x0, y0, x1, sill
CZ_PORTA = (1010, 740, 1290, 1500)           # porta dos fundos
CZ_MESA = (190, 760, 1560, 1790, 1990)       # x0, x1, fundo do tampo, frente do tampo, pé das pernas
CZ_LAMP = (470, 930)                         # pendente (x, y da cúpula)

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

# ================================================================== NATUREZA À NOITE (usada no pasto e nas janelas)
def _m_el(t, box):
    return mask_ellipse(t.W, t.H, box)


def _rim(t, mask, cor, dx=-10, dy=12, k=0.8, blur=2):
    """luz da lua batendo na borda de cima/direita de uma massa (copa, morro)"""
    off = Image.new("L", mask.size, 0)
    off.paste(mask, (dx, dy))
    r = ImageChops.subtract(mask, off).filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(r, np.float32)[..., None] / 255 * k
    t.a = t.a * (1 - a) + np.array(cor, np.float32) * a


def copa(t, cx, cy, rx, ry, cor, seed, n=16, rim=(72, 104, 128), cor2=None):
    """copa de árvore: nuvem de bolas de folhas, variação de tom, borda iluminada pela lua"""
    rng = np.random.default_rng(seed)
    uni = Image.new("L", (t.W, t.H), 0)
    blobs = []
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d = math.sqrt(rng.random())
        bx, by = cx + math.cos(a) * rx * d * 0.75, cy + math.sin(a) * ry * d * 0.7
        br = rng.uniform(0.28, 0.5) * min(rx, ry) * 1.35
        blobs.append((bx, by, br))
    for bx, by, br in blobs:
        m = _m_el(t, (bx - br, by - br * 0.85, bx + br, by + br * 0.85))
        uni.paste(255, (0, 0), m)
        c = tuple(int(v * rng.uniform(0.8, 1.25)) for v in cor)
        pintar(t, m, c, cor2=cor2, ao=0.0, contorno=0, var=0.25, grad=(1.1, 0.8), seed=int(rng.integers(0, 999)))
    _rim(t, uni, rim, k=0.7)
    return uni


def silhueta_copas(t, x0, x1, base, alt, seed, cor, rim=None, dente=40):
    rng = np.random.default_rng(seed)
    pts = [(x0, base + 400)]
    x = x0
    while x < x1:
        y = base - alt * (0.4 + 0.6 * rng.random())
        pts += [(x, y + 10), (x + dente * 0.3, y - rng.uniform(6, 22)), (x + dente * 0.6, y)]
        x += dente * rng.uniform(0.7, 1.4)
    pts += [(x1, base + 400)]
    m = mask_poly(t.W, t.H, pts)
    pintar(t, m, cor, ao=0.0, contorno=0, var=0.1, grad=(1.08, 0.86), seed=seed)
    if rim:
        _rim(t, m, rim, dx=-6, dy=7, k=0.55)
    return m


def capim(t, x0, x1, y0, y1, seed, cores, dens=1.0, alt=(30, 90), rim=(110, 150, 160)):
    """capim em tufos: muitas folhas finas, duas ou três tonalidades, ponta clareada pela lua. Devolve a máscara das folhas"""
    rng = np.random.default_rng(seed)
    n = int((x1 - x0) * (y1 - y0) / 700 * dens)
    lay = Image.new("RGBA", (t.W, t.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        h = rng.uniform(*alt) * (0.55 + 0.7 * (y - y0) / max(1, y1 - y0))
        c = cores[int(rng.integers(0, len(cores)))]
        c = tuple(int(v * rng.uniform(0.75, 1.2)) for v in c)
        lean = rng.uniform(-0.35, 0.35) * h
        wb = h * 0.07
        d.polygon([(x - wb, y), (x + wb, y), (x + lean, y - h)], fill=c + (255,))
        if rim and rng.random() < 0.35:
            d.line((x + lean * 0.55, y - h * 0.55, x + lean, y - h), fill=rim + (190,), width=2)
    a = np.asarray(lay, np.float32)
    al = a[..., 3:4] / 255
    t.a = t.a * (1 - al) + a[..., :3] * al
    return lay.getchannel("A")


def cerca_arame(t, x_a, x_b, y_a, y_b, n_post, alt_a, alt_b, cor_post=(52, 40, 34), seed=0):
    """cerca de arame farpado: mourões de madeira e três fios com leve barriga"""
    xs = np.linspace(x_a, x_b, n_post)
    ys = np.linspace(y_a, y_b, n_post)
    al = np.linspace(alt_a, alt_b, n_post)

    def fios(d):
        for i in range(n_post - 1):
            for f in (0.35, 0.62, 0.88):
                p0 = (xs[i], ys[i] - al[i] * f)
                p1 = (xs[i + 1], ys[i + 1] - al[i + 1] * f)
                mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + (p1[0] - p0[0]) * 0.025)
                d.line([p0, mid, p1], fill=(150, 160, 170, 210), width=2)
                if f == 0.62:
                    for k in range(1, 5):
                        px_ = p0[0] + (p1[0] - p0[0]) * k / 5
                        py_ = p0[1] + (p1[1] - p0[1]) * k / 5 + (p1[0] - p0[0]) * 0.02
                        d.line((px_ - 3, py_ - 3, px_ + 3, py_ + 3), fill=(190, 196, 206, 230), width=2)
    for i in range(n_post):
        w_ = max(6, al[i] * 0.07)
        m = mask_rect(t.W, t.H, (xs[i] - w_, ys[i] - al[i], xs[i] + w_, ys[i]), 2)
        pintar(t, m, cor_post, tex="madeira_v", seed=seed + i, lado=-0.6, ao=0.1, contorno=2, var=0.2)
    linhas(t, fios)


def cena_noite(w, h, seed=1, hor=0.46, escala=1.0, lua=(0.74, 0.17), cerca=True, mato=True):
    """paisagem noturna de sítio: céu estrelado com lua e halo, morros e árvores em 3 camadas (a mais longe, mais clara e azulada),
    pasto com capim, cerca de arame, neblina baixa. Devolve uma Tela w x h."""
    t = Tela(w, h, (6, 10, 30))
    hy = int(h * hor)
    yy = np.linspace(0, 1, hy, dtype=np.float32)[:, None, None]
    top, bot = np.array([5, 8, 28], np.float32), np.array([58, 82, 134], np.float32)
    t.a[:hy] = top * (1 - yy ** 1.5) + bot * yy ** 1.5
    rng = np.random.default_rng(seed)
    for _ in range(int(160 * w * hy / (1536 * 1060))):
        x, y = rng.uniform(0, w - 3), rng.uniform(0, hy * 0.8)
        b = rng.uniform(120, 255)
        r = int(rng.choice([1, 1, 2]))
        t.a[int(y):int(y) + r, int(x):int(x) + r] = np.array([b, b, min(255, b + 20)], np.float32)
    mx, my = lua[0] * w, lua[1] * h
    mr = 0.048 * w * escala
    luz(t, mx, my, mr * 4.2, (150, 170, 230), 0.5)
    luz(t, mx, my, mr * 1.8, (230, 236, 255), 0.55)
    pintar(t, _m_el(t, (mx - mr, my - mr, mx + mr, my + mr)), (246, 244, 226), cor2=(226, 226, 214), ao=0.0, contorno=0, var=0.05, grad=(1.0, 0.95))
    linhas(t, lambda d: [d.ellipse((mx + dx * mr, my + dy_ * mr, mx + dx * mr + 0.28 * mr, my + dy_ * mr + 0.22 * mr), fill=(208, 208, 194, 150))
                         for dx, dy_ in ((0.15, -0.4), (-0.45, 0.35), (0.3, 0.3), (-0.5, -0.2))])
    for k in range(3):                                                        # nuvens finas iluminadas pela lua
        neblina(t, hy * (0.25 + 0.17 * k), hy * (0.34 + 0.17 * k), cor=(96, 112, 164), k=0.18, seed=seed + 5 + k)
    A = escala
    pintar(t, mask_poly(w, h, [(0, hy + 30)] + [(x, hy - 60 * A - 40 * A * math.sin(x / (w * 0.17) + seed)) for x in range(0, w + 40, 40)] + [(w, hy + 30)]),
           (44, 62, 108), cor2=(36, 52, 94), ao=0.0, contorno=0, var=0.05, grad=(1.1, 0.9))
    silhueta_copas(t, 0, w, hy + 10, 130 * A, seed + 1, (40, 58, 102), rim=(88, 112, 160), dente=int(34 * A))
    neblina(t, hy - 70 * A, hy + 20 * A, cor=(110, 130, 180), k=0.35, seed=seed + 2)
    silhueta_copas(t, 0, w, hy + 40, 170 * A, seed + 3, (24, 38, 70), rim=(70, 96, 140), dente=int(44 * A))
    if mato:                                                                   # árvore grande de copa (esq.), eucalipto (dir.), arbustos
        bx = 0.17 * w
        tr = mask_poly(w, h, [(bx - 30 * A, hy + 150 * A), (bx - 12 * A, hy - 120 * A), (bx + 12 * A, hy - 120 * A), (bx + 34 * A, hy + 150 * A)])
        pintar(t, tr, (30, 24, 28), tex="madeira_v", seed=seed + 7, lado=-0.7, ao=0.1, contorno=2, var=0.2)
        copa(t, bx, hy - 200 * A, 190 * A, 150 * A, (18, 34, 40), seed + 8, n=22, cor2=(12, 24, 30))
        ex = 0.86 * w
        et = mask_poly(w, h, [(ex - 11 * A, hy + 140 * A), (ex - 6 * A, hy - 380 * A), (ex + 6 * A, hy - 380 * A), (ex + 13 * A, hy + 140 * A)])
        pintar(t, et, (70, 74, 84), tex="madeira_v", seed=seed + 9, lado=-0.8, ao=0.1, contorno=1, var=0.25)
        for k in range(7):
            copa(t, ex + (k % 3 - 1) * 26 * A, hy - 440 * A + k * 34 * A, 52 * A, 36 * A, (30, 52, 54), seed + 20 + k, n=6, rim=(96, 132, 140))
        for k, (ax, ar) in enumerate(((0.45, 70), (0.62, 54), (0.3, 46), (0.98, 66))):
            copa(t, ax * w, hy + 110 * A, ar * A * 1.5, ar * A, (16, 30, 32), seed + 30 + k, n=8)
    yy2 = np.linspace(0, 1, h - hy, dtype=np.float32)[:, None, None]
    gc0, gc1 = np.array([26, 52, 58], np.float32), np.array([10, 26, 26], np.float32)
    t.a[hy:] = gc0 * (1 - yy2) + gc1 * yy2
    pintar(t, mask_rect(w, h, (0, hy, w, h)), (24, 48, 50), cor2=(8, 22, 22), tex="reboco", seed=seed + 40, escala=0.5, ao=0.0, contorno=0, var=0.3, grad=(1.0, 0.85))
    neblina(t, hy - 10, hy + 90 * A, cor=(100, 124, 170), k=0.4, seed=seed + 41)
    luz(t, w * 0.55, hy + (h - hy) * 0.28, w * 0.3, (60, 96, 120), 0.35, ry=(h - hy) * 0.08)
    luz(t, w * 0.22, hy + (h - hy) * 0.6, w * 0.25, (50, 84, 108), 0.28, ry=(h - hy) * 0.07)
    if mato:
        capim(t, 0, w, hy + 20, h * 0.78, seed + 50, [(30, 70, 62), (24, 58, 54), (44, 88, 70), (18, 44, 44)], dens=0.8, alt=(18 * A, 60 * A))
    if cerca:
        cerca_arame(t, -40, w + 40, hy + (h - hy) * 0.16, hy + (h - hy) * 0.3, 9, 62 * A, 120 * A, seed=seed + 60)
    if mato:
        capim(t, 0, w, h * 0.8, h * 0.98, seed + 70, [(18, 42, 40), (12, 32, 32), (28, 60, 52)], dens=0.7, alt=(40 * A, 120 * A))
    grade(t, sombra=(0.82, 0.92, 1.2), luzes=(1.04, 1.0, 0.94))
    return t


def janela_vao(t, box, cena, calor=0.0):
    """cola uma paisagem noturna (cena_noite) dentro do vão (x0, y0, x1, y1) de uma parede"""
    x0, y0, x1, y1 = box
    t.a[y0:y1, x0:x1] = cena.a[:y1 - y0, :x1 - x0] if cena.a.shape[0] >= y1 - y0 else cena.a


def pasto():
    """o pasto do sítio, visto da janela do quarto da Bia (a moldura da janela é um sprite na frente)"""
    t = cena_noite(W, H, seed=3, hor=0.47, lua=(0.76, 0.2))
    luz(t, 560, 1745, 250, (120, 150, 200), 0.25, ry=30)
    bloom(t, 190, 30, 0.5)
    grao(t, 4, 301)
    t.salvar(os.path.join(OUT, "pasto_fundo.png"))
    print("ok pasto_fundo")

    # moldura da janela do quarto (primeiro plano): parede, madeira, peitoril, cortinas puxadas, reflexo leve no vidro
    t2 = Tela(W, H, (0, 0, 0))
    bx0, by0, bx1, by1 = 120, 150, 1416, 2040
    cx_m = (bx0 + bx1) // 2
    paredes = [R((0, 0, W, by0)), R((0, by1, W, H)), R((0, 0, bx0, H)), R((bx1, 0, W, H))]
    for k, m in enumerate(paredes):
        pintar(t2, m, (66, 46, 40) if k != 1 else (46, 32, 30), cor2=(48, 34, 30), tex="reboco" if k != 1 else "madeira", seed=70 + k, ao=0.0, contorno=0, var=0.15)
    fr = [R((bx0 - 26, by0 - 26, bx1 + 26, by0 + 14)), R((bx0 - 26, by0 - 26, bx0 + 14, by1 + 26)), R((bx1 - 14, by0 - 26, bx1 + 26, by1 + 26)),
          R((cx_m - 9, by0, cx_m + 9, by1)), R((bx0, 1020 - 9, bx1, 1020 + 9)), R((bx0 - 50, by1 - 10, bx1 + 50, by1 + 70), 6)]
    for k, m in enumerate(fr):
        pintar(t2, m, (176, 168, 150), tex="madeira", seed=74 + k, lado=-0.4, ao=0.25, contorno=3, var=0.12, gasto=0.3)
    cort = []
    for lado in (-1, 1):                                                     # cortinas puxadas pros cantos
        xb = bx0 + 14 if lado < 0 else bx1 - 14
        cm = P([(xb, by0 - 30), (xb + lado * 250, by0 - 30), (xb + lado * 190, 1500), (xb + lado * 120, 2000), (xb, 2000)])
        pintar(t2, cm, (96, 70, 112), cor2=(60, 42, 78), tex="tecido", seed=80 + lado, ao=0.3, contorno=2, var=0.2)
        cort.append(cm)
    linhas(t2, lambda d: [d.line((bx0 + 14 + k * 30, by0, bx0 + 14 + k * 24, 2000), fill=(40, 28, 52, 120), width=3) for k in range(1, 7)]
           + [d.line((bx1 - 14 - k * 30, by0, bx1 - 14 - k * 24, 2000), fill=(40, 28, 52, 120), width=3) for k in range(1, 7)])
    luz(t2, 700, 700, 600, (120, 150, 220), 0.1, ry=900)
    escurecer(t2, 0.85, (0.86, 0.92, 1.1))
    grade(t2)
    grao(t2, 4, 302)
    solido = paredes + fr + cort
    sol = Image.new("L", (W, H), 0)
    for m in solido:
        sol.paste(255, (0, 0), m)
    yy, xx = np.mgrid[0:H, 0:W]
    refl = np.zeros((H, W), np.float32)
    dd = (xx - bx0) + (yy - by0) * 0.45
    refl[(np.abs(dd - 420) < 40) | (np.abs(dd - 560) < 14)] = 24
    al = np.maximum(np.asarray(sol, np.float32), refl * (np.asarray(sol) == 0))
    im = Image.fromarray(np.clip(t2.a, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(Image.fromarray(al.astype(np.uint8)))
    bb = im.getchannel("A").getbbox()
    im.crop(bb).save(os.path.join(OUT, "pasto_janela.png"))
    open(os.path.join(OUT, "pasto_janela.txt"), "w").write(f"{bb[0]} {bb[1]}")
    print("ok pasto_janela")

    # capim alto do primeiro plano (plano dos bonecos), animado no visual.py (d_capim)
    c = Camada()
    mk = capim(c.t, 0, WW, 2060, 2300, 90, [(14, 34, 32), (10, 26, 26), (24, 52, 46), (18, 42, 38)], dens=2.4, alt=(110, 260), rim=(96, 140, 150))
    c.uni.paste(255, (0, 0), mk)
    c.salvar("pasto_capim")

TODOS = dict(pasto=pasto)
if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
