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
VA_VARAL = (40, 1260, 1470)                  # postes x0, x1 e y da linha
# cozinha
CZ_PISO, CZ_CHAO = 1500, 1980
CZ_JAN = (610, 730, 970, 1300)
CZ_PORTA = (1000, 740, 1290, 1500)
CZ_MESA = (190, 760, 1500, 1560, 1980)       # x0, x1, fundo do tampo, frente do tampo, pé das pernas
CZ_LAMP = (480, 1190)                         # pendente (x, y da cúpula)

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


# ================================================================== INTERIORES (quarto da Bia, corredor, porta, quarto dos pais)
def vao_noite(t, box, seed, esc=0.3, hor=0.58, lua=(0.7, 0.2)):
    """a paisagem noturna dentro de um vão de janela (x0, y0, x1, y1)"""
    x0, y0, x1, y1 = box
    c = cena_noite(x1 - x0, y1 - y0, seed=seed, hor=hor, escala=esc, lua=lua, cerca=True)
    t.a[y0:y1, x0:x1] = c.a


def janela_madeira(t, box, seed, cor=(220, 214, 200), cruz=True, sill=True):
    x0, y0, x1, y1 = box
    ps = [R((x0 - 18, y0 - 18, x1 + 18, y0 + 6)), R((x0 - 18, y0 - 18, x0 + 6, y1 + 18)), R((x1 - 6, y0 - 18, x1 + 18, y1 + 18)),
          R((x0 - 18, y1 - 6, x1 + 18, y1 + 18))]
    if cruz:
        ps += [R(((x0 + x1) / 2 - 6, y0, (x0 + x1) / 2 + 6, y1)), R((x0, (y0 + y1) / 2 - 6, x1, (y0 + y1) / 2 + 6))]
    for k, m in enumerate(ps):
        pintar(t, m, cor, tex="madeira", seed=seed + k, lado=-0.4, ao=0.2, contorno=2, var=0.1, gasto=0.3)
    if sill:
        pintar(t, R((x0 - 44, y1 + 12, x1 + 44, y1 + 40), 4), tuple(int(v * 0.92) for v in cor), tex="madeira", seed=seed + 9, ao=0.2, contorno=2)


def cortina_lat(t, box, cor, seed, larg=120, folga=40, alt_extra=140):
    x0, y0, x1, y1 = box
    for lado in (-1, 1):
        xb = x0 - folga if lado < 0 else x1 + folga
        pintar(t, P([(xb, y0 - 40), (xb + lado * larg * 1.1, y0 - 40), (xb + lado * larg * 0.9, y1 + alt_extra), (xb - lado * 6, y1 + alt_extra + 20)]),
               cor, cor2=tuple(int(v * 0.6) for v in cor), tex="tecido", seed=seed + lado, ao=0.3, contorno=2, var=0.18)
    pintar(t, R((x0 - folga - 40, y0 - 60, x1 + folga + 40, y0 - 40), 6), (70, 52, 40), tex="madeira", ao=0.1, contorno=2)


def piso_madeira(t, y0, vp, seed, cor=(126, 86, 56), tom=(0.68, 1.05)):
    pintar(t, R((0, y0, W, H)), cor, tex="madeira", seed=seed, escala=1.3, grad=tom, ao=0.0, contorno=0, var=0.18, gasto=0.3)
    vx, vy = vp

    def tacos(d):
        for k in range(-40, 41):
            xe = vx + k * 90
            d.line((xe, y0, vx + (xe - vx) * (H + 200 - vy) / (y0 - vy), H + 200), fill=(70, 46, 30, 150), width=3)
        for f in (0.05, 0.12, 0.22, 0.36, 0.55, 0.8):
            y = y0 + (H - y0) * f
            d.line((0, y, W, y), fill=(70, 46, 30, 90), width=2)
    linhas(t, tacos)


def quarto(aceso):
    piso = QU_PISO
    t = Tela(W, H, (40, 36, 40))
    pintar(t, R((0, 0, W, piso)), (160, 134, 168), cor2=(132, 108, 142), tex="papel_parede", seed=1, escala=1.1, grad=(0.95, 0.9), ao=0.0, contorno=0, var=0.1, gasto=0.2)
    linhas(t, lambda d: [d.line((x, 0, x, piso), fill=(190, 166, 196, 70), width=14) for x in range(40, W, 110)])
    pintar(t, R((0, 0, W, 300)), (104, 74, 52), tex="madeira", seed=2, grad=(0.8, 0.9), ao=0.0, contorno=0, var=0.15)               # forro de madeira
    linhas(t, lambda d: [d.line((0, y, W, y), fill=(60, 40, 28, 200), width=3) for y in (60, 130, 200, 270)] + [d.line((0, 300, W, 300), fill=(50, 34, 24, 255), width=8)])
    piso_madeira(t, piso, (W / 2, 800), 4)
    pintar(t, R((0, piso - 22, W, piso + 6)), (236, 228, 216), ao=0.1, contorno=2, var=0.06)
    # tapete redondo
    pintar(t, E((300, 1700, 1000, 1900)), (186, 110, 140), cor2=(140, 76, 110), tex="tapete", seed=6, ao=0.2, contorno=2, var=0.2, gasto=0.2)
    pintar(t, E((380, 1730, 920, 1860)), (214, 150, 170), tex="tapete", seed=7, ao=0.0, contorno=1, var=0.2)
    # porta (aberta pro corredor escuro) com a folha encostada na parede
    x0, y0, x1, y1 = QU_PORTA
    pintar(t, R((x0 - 26, y0 - 26, x1 + 26, y1)), (236, 230, 218), tex="madeira", seed=8, ao=0.25, contorno=3, var=0.08)
    pintar(t, R((x0, y0, x1, y1)), (10, 8, 14), cor2=(26, 20, 28), ao=0.0, contorno=0, var=0.0)
    pintar(t, P([(x0, y0), (x0 + 60, y0 + 20), (x0 + 60, y1 - 10), (x0, y1)]), (230, 222, 208), tex="madeira_v", seed=9, lado=0.5, ao=0.3, contorno=3, var=0.1)    # folha aberta
    pintar(t, R((x1 + 40, 1000, x1 + 62, 1060), 4), (246, 244, 238), ao=0.1, contorno=2)                                                        # interruptor
    # janela
    jx0, jy0, jx1, jy1 = QU_JANELA
    vao_noite(t, QU_JANELA, 11, esc=0.32)
    janela_madeira(t, QU_JANELA, 20)
    cortina_lat(t, QU_JANELA, (150, 96, 150), 30, larg=130, folga=40)
    # cômoda sob a janela, com espelhinho, livros, abajur e porta-retratos
    pintar(t, R((420, 1170, 890, 1190), 4), (132, 90, 60), tex="madeira", seed=40, ao=0.2, contorno=3)
    pintar(t, R((430, 1190, 880, piso)), (150, 104, 70), tex="madeira_v", seed=41, grad=(1.0, 0.8), ao=0.3, contorno=3, var=0.12)
    for k in range(3):
        pintar(t, R((450, 1210 + k * 90, 860, 1290 + k * 90), 5), (140, 96, 64), tex="madeira", seed=42 + k, ao=0.35, contorno=2)
        pintar(t, R((630, 1240 + k * 90, 680, 1252 + k * 90), 4), (200, 190, 120), tex="metal", ao=0.1, contorno=1)
    for k, (bxx, cor) in enumerate(((460, (180, 60, 60)), (486, (60, 110, 170)), (508, (230, 190, 70)))):
        pintar(t, R((bxx, 1090, bxx + 22, 1170)), cor, tex="papel", seed=50 + k, ao=0.3, contorno=2)
    pintar(t, R((780, 1060, 810, 1170), 3), (170, 150, 110), tex="metal", ao=0.1, contorno=1)
    pintar(t, P([(750, 1010), (840, 1010), (860, 1070), (730, 1070)]), (246, 220, 180), ao=0.15, contorno=2)
    quadro(t, [(560, 1086), (640, 1086), (640, 1166), (560, 1166)], moldura=(236, 226, 214), conteudo="foto", seed=60)
    # cama (à direita), com pelúcia
    pintar(t, R((1000, 820, 1060, piso + 40), 6), (120, 82, 54), tex="madeira_v", seed=70, lado=-0.5, ao=0.2, contorno=3)
    pintar(t, R((1000, 820, 1536, 900), 6), (130, 90, 60), tex="madeira", seed=71, ao=0.25, contorno=3)
    pintar(t, R((1000, 1120, 1536, 1190), 8), (214, 200, 220), tex="tecido", seed=72, ao=0.25, contorno=3)
    pintar(t, R((1000, 1190, 1536, 1420), 10), (96, 150, 190), cor2=(60, 104, 150), tex="tecido", seed=73, ao=0.3, contorno=3, var=0.2)
    linhas(t, lambda d: [d.line((1000 + k * 62, 1196, 1000 + k * 62, 1414), fill=(210, 230, 244, 110), width=5) for k in range(1, 9)]
           + [d.line((1004, 1196 + k * 56, 1532, 1196 + k * 56), fill=(210, 230, 244, 110), width=5) for k in range(1, 4)])
    pintar(t, E((1060, 1070, 1250, 1180)), (244, 240, 236), tex="tecido", seed=74, ao=0.3, contorno=3, var=0.08)
    pintar(t, R((1000, 1400, 1536, 1470), 4), (100, 70, 48), tex="madeira", seed=75, ao=0.3, contorno=3)
    ux, uy = 1290, 1110                                                    # urso de pelúcia
    pintar(t, E((ux - 50, uy - 30, ux + 50, uy + 80)), (186, 130, 86), tex="tecido", seed=76, ao=0.3, contorno=3, var=0.15)
    pintar(t, E((ux - 38, uy - 90, ux + 38, uy - 20)), (196, 140, 94), tex="tecido", seed=77, ao=0.3, contorno=3)
    for sx in (-30, 30):
        pintar(t, E((ux + sx - 14, uy - 100, ux + sx + 14, uy - 72)), (176, 120, 80), ao=0.2, contorno=2)
    # cartazes e pisca-pisca na parede
    quadro(t, [(1060, 520), (1190, 510), (1190, 720), (1060, 730)], moldura=(40, 36, 44), conteudo="paisagem", seed=80)
    quadro(t, [(1240, 560), (1340, 556), (1340, 700), (1240, 704)], moldura=(236, 226, 214), conteudo="foto", seed=81)
    pts = [(x, 380 + 60 * math.sin(x / 150)) for x in range(0, W + 1, 25)]
    linhas(t, lambda d: d.line(pts, fill=(40, 34, 30, 255), width=3))
    luzinhas = [(x, 380 + 60 * math.sin(x / 150) + 16) for x in range(30, W, 70)]
    for k, (x, y) in enumerate(luzinhas):
        cor = ((255, 214, 140), (255, 170, 190), (170, 210, 255))[k % 3]
        pintar(t, E((x - 7, y - 7, x + 7, y + 11)), cor, ao=0.0, contorno=1, var=0.0)
        if aceso:
            luz(t, x, y, 40, cor, 0.35)
        else:
            luz(t, x, y, 22, cor, 0.1)
    if aceso:                                                              # flashback: luz do teto acesa, tudo quente
        pintar(t, E((620, 296, 900, 360)), (250, 236, 200), ao=0.1, contorno=2)
        luz(t, 760, 330, 120, (255, 226, 160), 0.7)
        luz(t, 760, 900, 760, (255, 200, 130), 0.32, ry=900)
        luz(t, 300, 1000, 300, (255, 190, 120), 0.15, ry=500)       # luz do corredor? (não: só o quarto)
        grade(t, sombra=(0.94, 0.94, 1.04), luzes=(1.1, 1.02, 0.9), k=1.0)
        bloom(t, 200, 30, 0.5)
    else:                                                                  # noite: azul-escuro, luar pela janela, sem luz
        escurecer(t, 0.5, (0.78, 0.9, 1.3))
        sombra(t, R((0, 0, W, H)), 0, 0, 1, 0.0)
        luz(t, 650, 1760, 250, (110, 150, 230), 0.55, ry=120)            # mancha de luar no chão (embaixo da janela)
        luz(t, 650, 800, 260, (90, 124, 210), 0.22, ry=400)
        for k in range(3):
            pass
        grade(t, sombra=(0.8, 0.9, 1.25), luzes=(1.05, 1.0, 0.92))
        bloom(t, 150, 26, 0.35)
    vinheta(t, 0.25)
    grao(t, 4, 140 + aceso)
    t.salvar(os.path.join(OUT, "quarto_q_fundo.png" if aceso else "quarto_fundo.png"))
    print("ok quarto", aceso)


# ------------------------------------------------------------------ corredor (perspectiva)
def _wp(lado, x, f):
    """ponto na parede lateral do corredor: lado -1 esquerda / 1 direita, x na tela, f = altura (0 chão .. 1 teto)"""
    vx, vy = CO_VP
    k = (vx - x) * 1.6 if lado < 0 else (x - vx) * 1.6
    chao, teto = vy + k, vy - k
    return (x, chao - f * (chao - teto))


def _wq(lado, x0, x1, f0, f1):
    return [_wp(lado, x0, f1), _wp(lado, x1, f1), _wp(lado, x1, f0), _wp(lado, x0, f0)]


def corredor(quebrada):
    vx, vy = CO_VP
    ex0, ey0, ex1, ey1 = CO_FIM
    t = Tela(W, H, (40, 34, 34))
    pintar(t, P([(-400, -600), (W + 400, -600), (ex1, ey0), (ex0, ey0)]), (150, 142, 130), cor2=(120, 110, 100), tex="reboco", seed=1, ao=0.0, contorno=0, var=0.06)
    pintar(t, P([(-400, -600), (ex0, ey0), (ex0, ey1), (-400, 2760)]), (150, 126, 106), cor2=(116, 94, 78), tex="papel_parede", seed=2, ao=0.0, contorno=0, var=0.1, gasto=0.15, lado=0.8)
    pintar(t, P([(W + 400, -600), (ex1, ey0), (ex1, ey1), (W + 400, 2760)]), (140, 118, 98), cor2=(108, 88, 72), tex="papel_parede", seed=3, ao=0.0, contorno=0, var=0.1, gasto=0.15, lado=-0.8)
    linhas(t, lambda d: [d.line(((-400, -600), (ex0, ey0)), fill=(70, 56, 46, 200), width=4), d.line(((W + 400, -600), (ex1, ey0)), fill=(70, 56, 46, 200), width=4),
                         d.line(((ex0, ey0), (ex0, ey1)), fill=(70, 56, 46, 160), width=3), d.line(((ex1, ey0), (ex1, ey1)), fill=(70, 56, 46, 160), width=3)])
    pintar(t, R((ex0, ey0, ex1, ey1)), (150, 128, 108), tex="reboco", seed=4, ao=0.2, contorno=2, var=0.12)
    # porta da frente no fim do corredor
    px0, py0, px1, py1 = CO_PORTA
    pintar(t, R((px0 - 20, py0 - 20, px1 + 20, py1)), (210, 200, 184), tex="madeira", seed=5, ao=0.25, contorno=3, var=0.1)
    pintar(t, R((px0, py0, px1, py1)), (104, 64, 40), cor2=(80, 48, 30), tex="madeira_v", seed=6, lado=0.5, ao=0.3, contorno=3, var=0.15, gasto=0.3)
    for f0, f1 in ((py0 + 30, py0 + 250), (py0 + 290, py1 - 40)):
        pintar(t, R((px0 + 30, f0, px1 - 30, f1)), (92, 56, 36), tex="madeira_v", seed=int(f0), ao=0.45, contorno=2)
    pintar(t, R((px0 + 40, py0 + 40, px1 - 40, py0 + 120)), (30, 44, 80), cor2=(60, 86, 130), ao=0.1, contorno=2)         # vidro da bandeira com luar
    pintar(t, E((px1 - 70, py0 + 330, px1 - 44, py0 + 356)), (206, 170, 70), tex="metal", ao=0.1, contorno=2)           # maçaneta
    pintar(t, R((px1 - 60, py0 + 365, px1 - 54, py0 + 385), 2), (20, 16, 14), ao=0.0, contorno=0)                     # fechadura
    pintar(t, R((px0 + 30, py1 - 14, px1 - 30, py1 + 4)), (12, 10, 10), ao=0.0, contorno=0)                           # fresta de baixo
    # chão de taco + passadeira
    pintar(t, P([(ex0, ey1), (ex1, ey1), (W + 400, 2760), (-400, 2760)]), (130, 92, 62), tex="madeira", seed=9, escala=1.4, grad=(0.72, 1.05), ao=0.0, contorno=0, var=0.18, gasto=0.3)

    def tacos(d):
        for k in range(-9, 10):
            xe = vx + k * 44
            d.line((xe, ey1, vx + (xe - vx) * (H + 400 - vy) / (ey1 - vy), H + 400), fill=(80, 54, 36, 160), width=3)
        for f in (0.08, 0.2, 0.36, 0.56, 0.8):
            y = ey1 + (H - ey1) * f
            d.line((0, y, W, y), fill=(80, 54, 36, 90), width=2)
    linhas(t, tacos)
    a0, a1 = 640, 800
    fx = lambda xe, y: vx + (xe - vx) * (y - vy) / (ey1 - vy)
    yb = 1480
    pintar(t, P([(fx(a0, yb), yb), (fx(a1, yb), yb), (fx(a1, H + 300), H + 300), (fx(a0, H + 300), H + 300)]), (110, 46, 52), cor2=(84, 34, 42),
           tex="tapete", seed=10, escala=0.8, ao=0.25, contorno=2, var=0.2, gasto=0.2)
    for lado, x_a, x_b in ((-1, -400, ex0), (1, ex1, W + 400)):
        pintar(t, P(_wq(lado, x_a, x_b, 0.0, 0.035)), (226, 218, 204), ao=0.1, contorno=2, var=0.1)
    # parede esquerda: janela (inteira ou estourada)
    ja0, ja1 = CO_JAN
    jq = _wq(-1, ja0, ja1, 0.32, 0.8)
    pintar(t, P([(jq[0][0] - 14, jq[0][1] - 14), (jq[1][0] + 14, jq[1][1] - 10), (jq[2][0] + 14, jq[2][1] + 12), (jq[3][0] - 14, jq[3][1] + 12)]),
           (214, 206, 192), tex="madeira", seed=12, ao=0.25, contorno=3, var=0.1)
    xs = [p[0] for p in jq]
    ys = [p[1] for p in jq]
    # a paisagem do lado de fora cai dentro do vão (recortada por máscara)
    nt = cena_noite(int(max(xs) - min(xs)) + 20, int(max(ys) - min(ys)) + 20, seed=13, hor=0.55, escala=0.25, lua=(0.6, 0.2))
    tmp = Tela(W, H, (0, 0, 0))
    tmp.a[int(min(ys)):int(min(ys)) + nt.H, int(min(xs)):int(min(xs)) + nt.W] = nt.a
    mj = P(jq)
    mm = np.asarray(mj, np.float32)[..., None] / 255
    t.a = t.a * (1 - mm) + tmp.a * mm
    if quebrada:                                       # sem vidro: caixilho lascado, farpas, vento quente
        linhas(t, lambda d: [d.polygon([(jq[0][0] + 6 + k * 20, jq[0][1] + 8), (jq[0][0] + 16 + k * 20, jq[0][1] + 50 + 18 * (k % 3)), (jq[0][0] + 26 + k * 20, jq[0][1] + 8)],
                                       fill=(214, 206, 190, 255), outline=(40, 30, 24, 255)) for k in range(0, 6)]
               + [d.polygon([(jq[3][0] + 4 + k * 22, jq[3][1] - 4), (jq[3][0] + 12 + k * 22, jq[3][1] - 40 - 14 * (k % 2)), (jq[3][0] + 24 + k * 22, jq[3][1] - 4)],
                            fill=(222, 214, 200, 240), outline=(50, 40, 30, 255)) for k in range(0, 5)])
        luz(t, (ja0 + ja1) / 2, (min(ys) + max(ys)) / 2, 220, (255, 130, 50), 0.55, ry=360)
    else:
        sheen = [(jq[0][0] + 20, jq[0][1] + 10), (jq[0][0] + 60, jq[0][1] + 6), (jq[3][0] + 28, jq[3][1] - 12), (jq[3][0] - 4, jq[3][1] - 8)]
        linhas(t, lambda d: d.polygon(sheen, fill=(220, 230, 255, 36)))
        pintar(t, P(_wq(-1, ja0 + 8, ja0 + 14, 0.32, 0.8)), (216, 208, 194), ao=0.1, contorno=1)
    # cortina da janela (puxada) e tapete de entrada
    for xa, xb in ((ja0 - 36, ja0 + 4), (ja1 - 6, ja1 + 34)):
        pintar(t, P(_wq(-1, xa, xb, 0.18, 0.86)), (130, 84, 70), cor2=(100, 60, 50), tex="tecido", seed=int(xa), ao=0.3, contorno=2, var=0.2)
    # parede direita: quadros e aparador com abajur (o abajur é um desenho no visual: cai na cena 4)
    quadro(t, _wq(1, 960, 1090, 0.5, 0.78), conteudo="foto", seed=21)
    quadro(t, _wq(1, 1150, 1330, 0.48, 0.8), moldura=(60, 54, 50), conteudo="paisagem", seed=22)
    ax0, ax1 = 1010, 1300
    tl, tr_ = _wp(1, ax0, 0.34), _wp(1, ax1, 0.34)
    tampo = [tl, tr_, (tr_[0] - 34, tr_[1] + 30), (tl[0] - 30, tl[1] + 24)]
    frente = [tampo[3], tampo[2], (tampo[2][0], tampo[2][1] + 150), (tampo[3][0], tampo[3][1] + 160)]
    pintar(t, P(frente), (104, 70, 44), tex="madeira", seed=23, ao=0.3, contorno=3)
    pintar(t, P(tampo), (140, 96, 60), tex="madeira", seed=24, ao=0.2, contorno=3)
    for k in range(2):
        gx0 = frente[0][0] + (frente[1][0] - frente[0][0]) * (0.08 + 0.46 * k)
        gx1 = frente[0][0] + (frente[1][0] - frente[0][0]) * (0.46 + 0.46 * k)
        yt = frente[0][1] + 18
        pintar(t, R((gx0, yt, gx1, yt + 96), 4), (96, 62, 40), tex="madeira", seed=25 + k, ao=0.4, contorno=2)
        pintar(t, E(((gx0 + gx1) / 2 - 7, yt + 36, (gx0 + gx1) / 2 + 7, yt + 50)), (200, 180, 110), tex="metal", ao=0.1, contorno=1)
    for xp in (frente[0][0] + 8, frente[1][0] - 14):
        pintar(t, R((xp - 6, frente[0][1] + 150, xp + 6, frente[0][1] + 290)), (80, 54, 36), tex="madeira", ao=0.2, contorno=2)
    # porta-retrato na ponta do aparador
    pintar(t, P([(tl[0] + 130, tl[1] + 4), (tl[0] + 190, tl[1] - 66), (tl[0] + 212, tl[1] - 60), (tl[0] + 150, tl[1] + 8)]), (200, 170, 100), ao=0.2, contorno=2)
    # luzes: luar azul vindo da janela (esq.), bandeira da porta, escuro nos cantos
    luz(t, 380, 1560, 360, (100, 140, 230), 0.4, ry=260)
    luz(t, 720, 880, 120, (110, 150, 230), 0.4, ry=60)
    luz(t, 720, 1500, 260, (70, 100, 170), 0.2, ry=300)
    escurecer(t, 0.56, (0.8, 0.9, 1.25))
    luz(t, 380, 1100, 220, (110, 150, 240), 0.3, ry=420)
    grade(t, sombra=(0.8, 0.9, 1.25), luzes=(1.06, 1.0, 0.92))
    bloom(t, 150, 28, 0.4)
    vinheta(t, 0.3)
    grao(t, 4, 150 + quebrada)
    t.salvar(os.path.join(OUT, "corredor_q_fundo.png" if quebrada else "corredor_fundo.png"))
    print("ok corredor", quebrada)


def porta_f():
    """a porta da frente, plano baixo: madeira, fresta embaixo, tapete, fechadura (o sopro laranja é um desenho no visual.py)"""
    t = Tela(W, H, (30, 26, 28))
    pintar(t, R((0, 0, W, PF_PISO)), (138, 118, 100), cor2=(104, 86, 72), tex="papel_parede", seed=1, escala=1.2, ao=0.0, contorno=0, var=0.12, gasto=0.2)
    x0, y0, x1, y1 = PF_PORTA
    pintar(t, R((x0 - 44, y0 - 44, x1 + 44, y1 + 10)), (206, 198, 184), tex="madeira", seed=2, ao=0.3, contorno=3, var=0.1)
    pintar(t, R((x0, y0, x1, y1)), (104, 64, 40), cor2=(78, 46, 28), tex="madeira_v", seed=3, lado=0.4, ao=0.3, contorno=4, var=0.16, gasto=0.35)
    for (a, b, c, d_) in ((x0 + 60, y0 + 60, x1 - 60, y0 + 560), (x0 + 60, y0 + 640, x1 - 60, y1 - 90)):
        pintar(t, R((a, b, c, d_), 6), (90, 54, 34), tex="madeira_v", seed=int(b), ao=0.5, contorno=3, var=0.16)
        pintar(t, R((a + 40, b + 40, c - 40, d_ - 40), 4), (98, 60, 38), tex="madeira_v", seed=int(b) + 3, ao=0.3, contorno=2, var=0.12)
    fx, fy = PF_FECH
    pintar(t, R((fx - 56, fy - 120, fx + 56, fy + 80), 20), (196, 160, 70), tex="metal", seed=4, lado=-0.5, ao=0.3, contorno=3, var=0.1)             # espelho
    pintar(t, E((fx - 26, fy - 100, fx + 26, fy - 48)), (214, 178, 80), tex="metal", ao=0.2, contorno=3)                                           # maçaneta redonda
    pintar(t, R((fx - 10, fy + 10, fx + 10, fy + 40), 6), (8, 6, 6), ao=0.0, contorno=2)
    pintar(t, E((fx - 10, fy - 2, fx + 10, fy + 22)), (8, 6, 6), ao=0.0, contorno=2)
    for k in range(2):                                                                                                                              # dobradiças
        pintar(t, R((x0 - 4, y0 + 260 + k * 800, x0 + 36, y0 + 380 + k * 800), 4), (160, 140, 80), tex="metal", ao=0.2, contorno=2)
    pintar(t, R((x0, y1 - 22, x1, y1 + 8)), (6, 5, 5), ao=0.0, contorno=0)                                                                           # fresta de baixo
    # chão
    pintar(t, R((0, PF_PISO, W, H)), (126, 88, 58), tex="madeira", seed=5, escala=1.4, grad=(0.8, 0.9), ao=0.0, contorno=0, var=0.18, gasto=0.3)
    linhas(t, lambda d: [d.line((0, y, W, y), fill=(74, 50, 34, 120), width=3) for y in (PF_PISO + 70, PF_PISO + 170, PF_PISO + 320, PF_PISO + 520)]
           + [d.line((x, PF_PISO, x + (x - 768) * 0.6, H), fill=(74, 50, 34, 110), width=3) for x in range(-200, W + 200, 150)])
    pintar(t, R((0, PF_PISO - 30, W, PF_PISO + 8)), (226, 218, 204), ao=0.1, contorno=2)
    pintar(t, P([(x0 + 40, PF_PISO + 60), (x1 - 40, PF_PISO + 60), (x1 + 200, 2200), (x0 - 200, 2200)]), (116, 46, 52), cor2=(88, 36, 44), tex="tapete", seed=6, escala=0.9, ao=0.2, contorno=2, var=0.2, gasto=0.2)
    linhas(t, lambda d: [d.line((x0 + 40 + (x1 - x0 - 80) * k / 8 - (k - 4) * 12 * 0, PF_PISO + 60, x0 - 200 + (x1 - x0 + 400) * k / 8, 2200), fill=(180, 120, 90, 70), width=4) for k in range(1, 8)])
    # luar frio pela bandeira / de fora, escuro
    luz(t, 650, 700, 500, (90, 120, 200), 0.18, ry=900)
    escurecer(t, 0.55, (0.8, 0.9, 1.25))
    luz(t, 650, 2300, 600, (90, 120, 200), 0.18, ry=200)
    grade(t, sombra=(0.8, 0.9, 1.25), luzes=(1.06, 1.0, 0.92))
    vinheta(t, 0.35)
    grao(t, 4, 160)
    t.salvar(os.path.join(OUT, "porta_f_fundo.png"))
    print("ok porta_f")


# ------------------------------------------------------------------ quarto dos pais (duas camas de solteiro, vistas dos pés)
def _cama(t, x0, x1, seed, cor_manta, topo=1180, pe=1700, cabeceira=(110, 76, 50)):
    """cama de solteiro em perspectiva suave (cabeceira na parede, pé perto da câmera). x0, x1 = largura no pé"""
    cx = (x0 + x1) / 2
    nx0, nx1 = cx - (x1 - x0) * 0.4, cx + (x1 - x0) * 0.4          # a cabeceira é mais estreita (mais longe)
    pintar(t, R((nx0 - 16, topo - 330, nx1 + 16, topo + 40), 14), cabeceira, tex="madeira_v", seed=seed, lado=-0.4, ao=0.3, contorno=3, var=0.15)
    pintar(t, R((nx0 + 20, topo - 290, nx1 - 20, topo - 60), 10), tuple(int(v * 0.88) for v in cabeceira), tex="madeira_v", seed=seed + 1, ao=0.5, contorno=2)
    for xx in (nx0 - 6, x0 - 6):
        pass
    # pernas do pé da cama + sombra embaixo
    pintar(t, P([(x0 + 10, pe + 10), (x1 - 10, pe + 10), (x1 - 10, pe + 100), (x0 + 10, pe + 100)]), (8, 6, 8), ao=0.0, contorno=0)
    for xx in (x0 + 6, x1 - 34):
        pintar(t, R((xx, pe, xx + 28, pe + 110), 4), cabeceira, tex="madeira_v", seed=seed + 3, ao=0.2, contorno=2)
    # colchão visto de cima/frente: trapézio (lençol/manta) + lateral caindo
    manta = [(nx0, topo), (nx1, topo), (x1, pe), (x0, pe)]
    pintar(t, P(manta), cor_manta, cor2=tuple(int(v * 0.8) for v in cor_manta), tex="tecido", seed=seed + 4, grad=(1.05, 0.9), ao=0.25, contorno=3, var=0.18)
    lat = [(x0, pe), (x1, pe), (x1 - 4, pe + 70), (x0 + 4, pe + 70)]
    pintar(t, P(lat), tuple(int(v * 0.82) for v in cor_manta), tex="tecido", seed=seed + 5, ao=0.4, contorno=3, var=0.15)
    # travesseiro
    pintar(t, P([(nx0 + 24, topo + 6), (nx1 - 24, topo + 6), (nx1 - 8, topo + 110), (nx0 + 8, topo + 110)]), (240, 238, 232), tex="tecido", seed=seed + 6, grad=(1.05, 0.88), ao=0.35, contorno=3, var=0.08)
    return (nx0, nx1, topo, pe)


def pais():
    piso = PA_PISO
    t = Tela(W, H, (40, 34, 36))
    pintar(t, R((0, 0, W, piso)), (176, 160, 128), cor2=(146, 130, 102), tex="papel_parede", seed=1, escala=1.1, grad=(0.95, 0.88), ao=0.0, contorno=0, var=0.1, gasto=0.2)
    linhas(t, lambda d: [d.line((x, 0, x, piso), fill=(200, 184, 148, 70), width=10) for x in range(30, W, 90)])
    pintar(t, R((0, 0, W, 280)), (100, 72, 50), tex="madeira", seed=2, grad=(0.8, 0.9), ao=0.0, contorno=0, var=0.15)
    linhas(t, lambda d: [d.line((0, y, W, y), fill=(58, 40, 28, 200), width=3) for y in (60, 120, 180, 240)] + [d.line((0, 280, W, 280), fill=(48, 32, 22, 255), width=8)])
    piso_madeira(t, piso, (W / 2, 900), 4, cor=(118, 82, 54))
    pintar(t, R((0, piso - 22, W, piso + 6)), (226, 218, 204), ao=0.1, contorno=2, var=0.06)
    # tapete oval entre as camas
    pintar(t, E((260, 1800, 1100, 2060)), (96, 60, 64), cor2=(70, 42, 50), tex="tapete", seed=6, ao=0.2, contorno=2, var=0.2, gasto=0.25)
    # janela (fechada) com cortina, luar
    jb = (560, 560, 820, 1000)
    vao_noite(t, jb, 15, esc=0.25)
    janela_madeira(t, jb, 25, cor=(206, 198, 184))
    cortina_lat(t, jb, (176, 150, 100), 35, larg=100, folga=30, alt_extra=120)
    # guarda-roupa (esquerda) e crucifixo / quadro (direita)
    pintar(t, R((10, 640, 190, piso), 6), (112, 74, 48), tex="madeira_v", seed=40, grad=(1.0, 0.82), ao=0.3, contorno=3, var=0.12)
    pintar(t, R((30, 670, 98, piso - 40), 4), (100, 66, 42), tex="madeira_v", seed=41, ao=0.45, contorno=2)
    pintar(t, R((102, 670, 170, piso - 40), 4), (100, 66, 42), tex="madeira_v", seed=42, ao=0.45, contorno=2)
    for xx in (88, 112):
        pintar(t, R((xx, 1050, xx + 6, 1110), 2), (200, 180, 110), tex="metal", ao=0.1, contorno=1)
    pintar(t, R((1150, 760, 1167, 900)), (90, 60, 40), tex="madeira", ao=0.2, contorno=2)
    pintar(t, R((1120, 800, 1197, 816)), (90, 60, 40), tex="madeira", ao=0.2, contorno=2)
    quadro(t, [(1240, 760), (1360, 760), (1360, 940), (1240, 940)], moldura=(100, 70, 48), conteudo="foto", seed=50)
    # as duas camas e o criado-mudo entre elas (relógio de números vermelhos, copo d'água, abajur apagado)
    c1 = _cama(t, PA_CAMA_P[0], PA_CAMA_P[1], 60, (90, 120, 150))
    c2 = _cama(t, PA_CAMA_M[0], PA_CAMA_M[1], 70, (176, 90, 100))
    cm0, cm1 = 622, 668
    pintar(t, R((cm0 - 14, 1330, cm1 + 14, 1700), 4), (132, 90, 60), tex="madeira", seed=80, ao=0.3, contorno=3)
    pintar(t, R((cm0 - 14, 1330, cm1 + 14, 1350)), (150, 104, 70), tex="madeira", seed=81, ao=0.2, contorno=3)
    pintar(t, R((cm0 - 6, 1400, cm1 + 6, 1490), 3), (110, 74, 48), tex="madeira", seed=82, ao=0.4, contorno=2)
    pintar(t, R((cm0 - 8, 1286, cm0 + 22, 1330), 3), (30, 30, 34), ao=0.2, contorno=2)
    linhas(t, lambda d: d.text((cm0 - 6, 1290), "03:12", fill=(255, 40, 30, 255), font=font("Bold", 18)))
    luz(t, cm0 + 8, 1306, 40, (255, 50, 30), 0.35)
    pintar(t, R((cm1 - 20, 1296, cm1 + 4, 1330), 4), (180, 210, 230), ao=0.1, contorno=2)
    # luar da janela cai no chão e na cama do pai
    luz(t, 690, 1860, 280, (100, 140, 230), 0.5, ry=110)
    escurecer(t, 0.5, (0.78, 0.9, 1.3))
    luz(t, 690, 800, 280, (90, 124, 210), 0.3, ry=420)
    luz(t, cm0, 1300, 70, (255, 50, 30), 0.25)
    grade(t, sombra=(0.8, 0.9, 1.25), luzes=(1.05, 1.0, 0.92))
    bloom(t, 150, 26, 0.35)
    vinheta(t, 0.28)
    grao(t, 4, 170)
    t.salvar(os.path.join(OUT, "pais_fundo.png"))
    print("ok pais")


# ================================================================== VARANDA (vista de fora, com terreiro e varal)
def varanda():
    t = cena_noite(W, H, seed=5, hor=0.275, lua=(0.8, 0.1), cerca=False, mato=False, escala=1.0)
    top = 330
    # parede da casa (caiada, com manchas de umidade), pintada em azul pálido pelo luar
    pintar(t, R((0, 560, W, VA_PISO)), (196, 200, 214), cor2=(160, 164, 182), tex="reboco", seed=11, escala=1.3, grad=(1.0, 0.86), ao=0.0, contorno=0, var=0.16, gasto=0.4)
    pintar(t, R((0, VA_PISO - 120, W, VA_PISO)), (96, 110, 130), tex="reboco", seed=12, ao=0.0, contorno=0, var=0.2)                      # barra azul
    # telhado: beiral com telhas e caibros
    pintar(t, P([(0, 330), (W, 330), (W, 580), (0, 580)]), (150, 78, 56), cor2=(104, 52, 40), tex="reboco", seed=13, escala=0.5, ao=0.0, contorno=0, var=0.25, gasto=0.3)
    linhas(t, lambda d: [d.arc((x, 480 + 70 * j, x + 64, 560 + 70 * j - 40), 0, 180, fill=(70, 34, 26, 230), width=4) for j in range(0, 2) for x in range(-20, W, 64)]
           + [d.line((0, 330 + 8, W, 330 + 8), fill=(60, 30, 22, 255), width=8)])
    pintar(t, R((0, 560, W, 600)), (92, 62, 44), tex="madeira", seed=14, grad=(1.0, 0.7), ao=0.2, contorno=3)
    for x in range(40, W, 130):
        pintar(t, R((x, 580, x + 28, 640)), (84, 56, 40), tex="madeira_v", seed=x, ao=0.2, contorno=2)
    # porta da casa (fechada) e janela com veneziana
    pintar(t, R((150, 690, 410, VA_PISO)), (210, 206, 196), tex="madeira", seed=20, ao=0.2, contorno=3, var=0.1)
    pintar(t, R((170, 712, 390, VA_PISO)), (106, 72, 48), cor2=(84, 56, 38), tex="madeira_v", seed=21, lado=0.5, ao=0.3, contorno=3, var=0.15, gasto=0.3)
    pintar(t, R((196, 740, 364, 1060), 4), (96, 64, 42), tex="madeira_v", seed=22, ao=0.5, contorno=2)
    pintar(t, R((196, 1100, 364, 1440), 4), (96, 64, 42), tex="madeira_v", seed=23, ao=0.5, contorno=2)
    pintar(t, E((340, 1090, 362, 1112)), (200, 170, 80), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((1020, 760, 1340, 1180)), (210, 206, 196), tex="madeira", seed=24, ao=0.2, contorno=3, var=0.1)
    pintar(t, R((1040, 780, 1320, 1160)), (70, 100, 90), cor2=(54, 80, 72), tex="madeira_v", seed=25, ao=0.3, contorno=2, var=0.15)
    linhas(t, lambda d: [d.line((1040, y, 1320, y), fill=(30, 46, 42, 255), width=4) for y in range(800, 1160, 22)])
    # luminária de parede apagada e interruptor
    pintar(t, R((470, 840, 500, 900), 4), (180, 170, 150), ao=0.2, contorno=2)
    # piso da varanda (cimento queimado vermelho) e degrau
    pintar(t, R((0, VA_PISO, W, 1700)), (160, 70, 60), cor2=(112, 48, 44), tex="reboco", seed=30, escala=0.6, grad=(0.95, 0.8), ao=0.0, contorno=0, var=0.2, gasto=0.3)
    linhas(t, lambda d: [d.line((0, VA_PISO + 6, W, VA_PISO + 6), fill=(70, 30, 28, 220), width=6)] + [d.line((x, VA_PISO, x + (x - 768) * 0.3, 1700), fill=(90, 38, 34, 90), width=2) for x in range(0, W, 120)])
    pintar(t, R((0, 1700, W, 1760)), (150, 144, 140), tex="reboco", seed=31, ao=0.15, contorno=3, var=0.12, gasto=0.3)          # degrau de cimento
    pintar(t, R((0, 1760, W, 1790)), (90, 86, 84), ao=0.0, contorno=0)
    # colunas de madeira
    for cx_ in (60, 790, 1500):
        pintar(t, R((cx_ - 26, 600, cx_ + 26, 1720)), (112, 80, 54), tex="madeira_v", seed=int(cx_), lado=-0.5, ao=0.2, contorno=3, var=0.18, gasto=0.3)
    # terreiro de terra batida, com seixos e tufos
    pintar(t, R((0, 1790, W, H)), (92, 80, 76), cor2=(52, 46, 46), tex="reboco", seed=40, escala=0.5, grad=(1.0, 0.8), ao=0.0, contorno=0, var=0.3, gasto=0.3)
    rng = np.random.default_rng(9)
    linhas(t, lambda d: [d.ellipse((x, y, x + r_ * 2, y + r_), fill=(max(30, 110 - int(y / 30)), 100 - int(y / 40), 96 - int(y / 40), 220))
                         for x, y, r_ in [(rng.uniform(0, W), rng.uniform(1810, H), rng.uniform(4, 14)) for _ in range(260)]])
    capim(t, 0, W, 1800, 1900, 41, [(24, 50, 46), (30, 62, 54)], dens=0.35, alt=(14, 40))
    pintar(t, R((1180, 1900, 1290, 1990), 10), (80, 90, 100), tex="metal", seed=44, lado=-0.5, ao=0.3, contorno=3)                   # balde
    # prateleira de vasinhos junto da parede (direita)
    pintar(t, R((460, 1380, 1000, 1396), 4), (120, 86, 58), tex="madeira", seed=50, ao=0.2, contorno=2)
    for k, x in enumerate((520, 620, 730, 840, 930)):
        alt = 60 + 18 * (k % 3)
        planta(t, x, 1380, alt * 1.7, vaso=(176 - 20 * (k % 2), 100, 66), seed=60 + k)
    pintar(t, R((460, 1396, 480, 1480)), (100, 70, 48), tex="madeira_v", ao=0.2, contorno=2)
    pintar(t, R((980, 1396, 1000, 1480)), (100, 70, 48), tex="madeira_v", ao=0.2, contorno=2)
    # luar e grade
    luz(t, 700, 2000, 480, (100, 140, 220), 0.3, ry=160)
    luz(t, 1100, 1000, 500, (110, 140, 220), 0.12, ry=500)
    escurecer(t, 0.66, (0.84, 0.92, 1.18))
    grade(t, sombra=(0.82, 0.92, 1.2), luzes=(1.05, 1.0, 0.94))
    bloom(t, 170, 26, 0.4)
    vinheta(t, 0.28)
    grao(t, 4, 180)
    t.salvar(os.path.join(OUT, "varanda_fundo.png"))
    print("ok varanda")

    # mesa da varanda (plano dos bonecos): tampo grosso e pernas; o cachorro fica entre as pernas (desenho no visual)
    c = Camada()
    x0, x1 = VA_MESA
    topo, pe = 1380, 1690
    for xx in (x0 + 30, x1 - 62):
        c.m(R((xx, topo, xx + 32, pe), 4, WW))
        pintar(c.t, c.m(R((xx, topo, xx + 32, pe), 4, WW)), (116, 78, 50), tex="madeira_v", seed=int(xx), lado=-0.6, ao=0.2, contorno=3, var=0.2)
    pintar(c.t, c.m(R((x0 + 62, topo + 140, x1 - 62, topo + 160), 3, WW)), (104, 70, 46), tex="madeira", seed=7, ao=0.2, contorno=2)
    pintar(c.t, c.m(R((x0, topo - 36, x1, topo + 14), 6, WW)), (138, 98, 62), tex="madeira", seed=8, grad=(1.1, 0.8), ao=0.25, contorno=3, var=0.15, gasto=0.3)
    pintar(c.t, c.m(R((x0 - 8, topo + 8, x1 + 8, topo + 30), 4, WW)), (100, 68, 44), tex="madeira", seed=9, ao=0.3, contorno=3)
    pintar(c.t, c.m(R((x0 + 380, topo - 90, x0 + 450, topo - 36), 10, WW)), (200, 196, 184), tex="metal", ao=0.3, contorno=3)            # jarra
    pintar(c.t, c.m(E((x0 + 120, topo - 54, x0 + 250, topo - 34), WW)), (220, 216, 206), ao=0.3, contorno=3)                             # prato
    c.salvar("va_mesa", lambda tt: (escurecer(tt, 0.7, (0.86, 0.92, 1.15)), grade(tt)))

    # varal no terreiro: dois mourões em forquilha, linha, e as roupas (lençol, camisas, calça, toalha) presas com pregadores
    c = Camada()
    xa, xb, yl = VA_VARAL
    for xx in (xa, xb):
        pintar(c.t, c.m(R((xx - 14, yl - 40, xx + 14, 2000), 4, WW)), (84, 60, 44), tex="madeira_v", seed=int(xx), lado=-0.6, ao=0.2, contorno=3, var=0.22, gasto=0.3)
        pintar(c.t, c.m(P([(xx - 30, yl - 90), (xx - 14, yl - 40), (xx + 14, yl - 40), (xx + 30, yl - 90), (xx + 16, yl - 90), (xx, yl - 56), (xx - 16, yl - 90)], WW)), (92, 66, 48), tex="madeira", seed=int(xx) + 1, ao=0.2, contorno=2)
    linhas(c.t, lambda d: d.line([(xa, yl - 6), ((xa + xb) / 2, yl + 26), (xb, yl - 6)], fill=(200, 200, 204, 255), width=4))
    ROUPAS = ROUPAS_VARAL
    for k, (cx_, larg, alt, cor, tipo) in enumerate(ROUPAS):
        sag = 26 * (1 - ((cx_ - (xa + xb) / 2) / ((xb - xa) / 2)) ** 2)
        y0 = yl - 4 + sag
        if tipo == "calca":
            for dx in (-1, 1):
                m = c.m(P([(cx_ + dx * 2, y0), (cx_ + dx * larg * 0.5, y0), (cx_ + dx * larg * 0.46, y0 + alt), (cx_ + dx * 8, y0 + alt)], WW))
                pintar(c.t, m, cor, tex="tecido", seed=k, grad=(1.0, 0.8), ao=0.3, contorno=2, var=0.2)
        else:
            pts = [(cx_ - larg / 2, y0), (cx_ + larg / 2, y0), (cx_ + larg / 2 - 4, y0 + alt), (cx_ - larg / 2 + 4, y0 + alt)]
            pintar(c.t, c.m(P(pts, WW)), cor, tex="tecido", seed=k, grad=(1.05, 0.82), ao=0.3, contorno=2, var=0.14)
            if tipo == "camisa":
                pintar(c.t, c.m(P([(cx_ - larg / 2 - 26, y0 + 6), (cx_ - larg / 2, y0), (cx_ - larg / 2 + 4, y0 + alt * 0.4), (cx_ - larg / 2 - 20, y0 + alt * 0.42)], WW)), cor, tex="tecido", seed=k + 3, ao=0.3, contorno=2)
                pintar(c.t, c.m(P([(cx_ + larg / 2 + 26, y0 + 6), (cx_ + larg / 2, y0), (cx_ + larg / 2 - 4, y0 + alt * 0.4), (cx_ + larg / 2 + 20, y0 + alt * 0.42)], WW)), cor, tex="tecido", seed=k + 4, ao=0.3, contorno=2)
        for dx in (-larg * 0.3, larg * 0.3):
            pintar(c.t, c.m(R((cx_ + dx - 5, y0 - 16, cx_ + dx + 5, y0 + 12), 2, WW)), (210, 170, 80), ao=0.1, contorno=1)
    c.salvar("va_varal", lambda tt: (escurecer(tt, 0.8, (0.86, 0.92, 1.15)), grade(tt)))


ROUPAS_VARAL = [(135, 190, 300, (232, 232, 238), "lencol"), (282, 100, 200, (210, 120, 130), "camisa"), (1010, 190, 310, (236, 226, 190), "lencol"),
                (1182, 130, 290, (60, 90, 150), "calca")]


# ================================================================== COZINHA (noite)
def cozinha():
    piso = CZ_PISO
    t = Tela(W, H, (40, 34, 34))
    pintar(t, R((0, 0, W, piso)), (206, 196, 160), cor2=(176, 166, 134), tex="reboco", seed=1, grad=(0.95, 0.86), ao=0.0, contorno=0, var=0.16, gasto=0.3)
    # forro de madeira
    pintar(t, R((0, 0, W, 340)), (112, 80, 54), tex="madeira", seed=2, grad=(0.8, 0.92), ao=0.0, contorno=0, var=0.15)
    linhas(t, lambda d: [d.line((0, y, W, y), fill=(60, 40, 28, 200), width=3) for y in range(50, 340, 58)] + [d.line((0, 340, W, 340), fill=(50, 34, 24, 255), width=10)])
    pintar(t, R((0, 330, W, 372)), (96, 68, 46), tex="madeira", seed=3, ao=0.2, contorno=2)
    # azulejo atrás da bancada e da pia
    pintar(t, R((40, 1010, 620, piso)), (226, 230, 226), grad=(1.0, 0.9), ao=0.0, contorno=0, var=0.1)
    linhas(t, lambda d: [d.line((x, 1010, x, piso), fill=(160, 170, 170, 200), width=2) for x in range(40, 620, 58)]
           + [d.line((40, y, 620, y), fill=(160, 170, 170, 200), width=2) for y in range(1010, piso, 58)]
           + [d.rectangle((x + 8, y + 8, x + 50, y + 50), fill=(120, 160, 190, 70)) for x in range(98, 620, 232) for y in range(1068, piso - 40, 232)])
    # piso cerâmico (perspectiva)
    pintar(t, R((0, piso, W, H)), (172, 150, 124), tex="reboco", seed=6, escala=0.4, grad=(0.82, 1.05), ao=0.0, contorno=0, var=0.16, gasto=0.25)
    linhas(t, lambda d: [d.line((x, piso, x + (x - 760) * 1.2, H), fill=(120, 102, 84, 170), width=3) for x in range(-600, W + 600, 150)]
           + [d.line((0, y, W, y), fill=(120, 102, 84, 150), width=3) for y in (piso + 70, piso + 170, piso + 330, piso + 560, piso + 840)])
    pintar(t, R((0, piso - 22, W, piso + 6)), (226, 218, 202), ao=0.1, contorno=2)
    # armários de cima, sobre a bancada
    for k in range(2):
        ax0 = 60 + k * 190
        sombra(t, R((ax0, 620, ax0 + 180, 960)), 8, 10, 12, 0.35)
        pintar(t, R((ax0, 620, ax0 + 180, 960)), (170, 116, 70), tex="madeira_v", seed=10 + k, grad=(1.05, 0.85), ao=0.3, contorno=3, var=0.12)
        pintar(t, R((ax0 + 14, 634, ax0 + 166, 946), 6), (158, 106, 62), tex="madeira_v", seed=20 + k, ao=0.35, contorno=2)
        pintar(t, R((ax0 + (150 if k == 0 else 20), 760, ax0 + (160 if k == 0 else 30), 820)), (190, 190, 196), tex="metal", ao=0.1, contorno=2)
    # bancada com pia, fogão com panela e chaleira
    pintar(t, R((40, 1090, 410, 1118)), (86, 86, 94), tex="metal", ao=0.1, contorno=3)
    pintar(t, R((50, 1118, 400, piso)), (150, 104, 66), tex="madeira_v", seed=30, grad=(1.0, 0.8), ao=0.3, contorno=3, var=0.12)
    for k in range(3):
        pintar(t, R((66 + k * 112, 1140, 160 + k * 112, piso - 40), 6), (142, 98, 62), tex="madeira_v", seed=31 + k, ao=0.35, contorno=2)
        pintar(t, R((102 + k * 112, 1170, 124 + k * 112, 1182), 4), (190, 190, 196), tex="metal", ao=0.1, contorno=1)
    pintar(t, R((70, 1076, 230, 1094), 8), (176, 182, 190), tex="metal", ao=0.3, contorno=2)                         # cuba da pia
    linhas(t, lambda d: [d.line((150, 1080, 150, 990), fill=(190, 196, 204, 255), width=12), d.line((150, 992, 206, 992), fill=(190, 196, 204, 255), width=12)])
    pintar(t, R((250, 1000, 400, 1090)), (232, 232, 228), tex="metal", ao=0.2, contorno=3)                           # fogão
    for k in range(2):
        pintar(t, E((262 + k * 66, 1004, 316 + k * 66, 1022)), (36, 36, 40), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((270, 930, 350, 1002), 8), (150, 54, 44), tex="metal", ao=0.3, contorno=3, gasto=0.3)                 # panela
    pintar(t, R((260, 920, 360, 934), 5), (130, 46, 38), tex="metal", ao=0.1, contorno=2)
    # geladeira com ímãs e um desenho de criança
    gx0, gy0, gx1 = 430, 840, 600
    sombra(t, R((gx0, gy0, gx1, piso)), 14, 10, 18, 0.45)
    pintar(t, R((gx0, gy0, gx1, piso), 18), (226, 228, 228), tex="metal", grad=(1.05, 0.85), lado=-0.6, ao=0.3, contorno=3, var=0.06)
    linhas(t, lambda d: d.line((gx0 + 4, gy0 + 230, gx1 - 4, gy0 + 230), fill=LINE + (255,), width=4))
    pintar(t, R((gx0 + 14, gy0 + 60, gx0 + 24, gy0 + 180), 4), (170, 170, 176), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((gx0 + 50, gy0 + 300, gx0 + 140, gy0 + 390)), (250, 250, 246), tex="papel", ao=0.1, contorno=2)
    linhas(t, lambda d: [d.ellipse((gx0 + 70, gy0 + 316, gx0 + 100, gy0 + 346), outline=(240, 180, 40, 255), width=4), d.line((gx0 + 60, gy0 + 380, gx0 + 130, gy0 + 380), fill=(60, 160, 60, 255), width=4)])
    for x, y, cor in ((gx0 + 130, gy0 + 90, (220, 60, 60)), (gx0 + 50, gy0 + 120, (60, 140, 220)), (gx0 + 140, gy0 + 270, (250, 200, 40))):
        pintar(t, E((x, y, x + 22, y + 22)), cor, ao=0.2, contorno=2)
    # relógio de parede (meia-noite e pouco) e calendário
    pintar(t, E((650, 470, 760, 580)), (240, 236, 226), ao=0.25, contorno=3)
    linhas(t, lambda d: [d.line((705, 525, 705, 482), fill=LINE + (255,), width=5), d.line((705, 525, 718, 534), fill=LINE + (255,), width=4)]
           + [d.line((705 + 46 * math.sin(k * math.pi / 6), 525 - 46 * math.cos(k * math.pi / 6), 705 + 52 * math.sin(k * math.pi / 6), 525 - 52 * math.cos(k * math.pi / 6)), fill=LINE + (255,), width=3) for k in range(12)])
    pintar(t, R((470, 640, 560, 770)), (246, 244, 236), tex="papel", ao=0.2, contorno=2)
    pintar(t, R((470, 640, 560, 676)), (190, 50, 50), ao=0.1, contorno=2)
    # janelão baixo (o vidro e o caixilho são um desenho no visual; aqui, o vão, a moldura de parede e a paisagem lá fora)
    jx0, jy0, jx1, jy1 = CZ_JAN
    vao_noite(t, CZ_JAN, 21, esc=0.32, hor=0.6, lua=(0.72, 0.16))
    for box in ((jx0 - 24, jy0 - 24, jx1 + 24, jy0), (jx0 - 24, jy0, jx0, jy1 + 18), (jx1, jy0, jx1 + 24, jy1 + 18)):
        pintar(t, R(box), (226, 220, 206), tex="madeira", seed=int(box[0]), ao=0.2, contorno=2, var=0.08)
    pintar(t, R((jx0 - 56, jy1 + 18, jx1 + 56, jy1 + 52), 4), (206, 198, 182), tex="madeira", seed=77, ao=0.2, contorno=3)
    planta(t, jx0 + 40, jy1 + 18, 90, vaso=(190, 112, 72), seed=78)
    # porta dos fundos: moldura e o vão (a folha é um desenho que abre); lá fora o quintal sob a lua
    dx0, dy0, dx1, dy1 = CZ_PORTA
    pintar(t, R((dx0 - 26, dy0 - 26, dx1 + 26, dy1)), (214, 206, 190), tex="madeira", seed=80, ao=0.25, contorno=3, var=0.1)
    vao_noite(t, (dx0, dy0, dx1, dy1), 22, esc=0.3, hor=0.55, lua=(0.7, 0.14))
    # luminária pendente sobre a mesa: fio, cúpula de metal esmaltado verde, lâmpada
    lx, ly = CZ_LAMP
    linhas(t, lambda d: d.line((lx, 340, lx, ly - 90), fill=(36, 32, 30, 255), width=5))
    pintar(t, P([(lx - 34, ly - 100), (lx + 34, ly - 100), (lx + 120, ly), (lx - 120, ly)]), (64, 126, 100), tex="metal", seed=90, ao=0.25, contorno=3, var=0.1)
    pintar(t, E((lx - 120, ly - 12, lx + 120, ly + 14)), (40, 78, 64), ao=0.2, contorno=2)
    pintar(t, E((lx - 36, ly - 8, lx + 36, ly + 22)), (70, 70, 62), ao=0.0, contorno=1)                                 # lâmpada apagada
    # duas cadeiras atrás da mesa (só os encostos aparecem)
    for k, cx_ in enumerate((310, 620)):
        for dx in (-70, 70):
            pintar(t, R((cx_ + dx - 10, 1380, cx_ + dx + 10, 1560), 4), (116, 76, 46), tex="madeira_v", seed=100 + k, ao=0.2, contorno=2)
        for y in (1400, 1470):
            pintar(t, R((cx_ - 80, y, cx_ + 80, y + 26), 5), (136, 92, 58), tex="madeira", seed=104 + k, ao=0.2, contorno=2)
    # luar pela janela no chão e na parede; escuro nos cantos
    luz(t, 740, 1900, 360, (100, 140, 230), 0.5, ry=240)
    luz(t, 800, 1000, 280, (96, 130, 220), 0.25, ry=380)
    luz(t, 1140, 1500, 220, (90, 130, 200), 0.18, ry=380)         # luar pela porta dos fundos (fechada, fresta)
    escurecer(t, 0.5, (0.78, 0.9, 1.3))
    luz(t, 740, 1780, 300, (110, 150, 240), 0.22, ry=300)
    grade(t, sombra=(0.8, 0.9, 1.25), luzes=(1.05, 1.0, 0.92))
    bloom(t, 150, 26, 0.35)
    vinheta(t, 0.28)
    grao(t, 4, 190)
    t.salvar(os.path.join(OUT, "cozinha_fundo.png"))
    print("ok cozinha")

    # primeiro plano: o batente da porta do corredor (você espiando) à esquerda e a quina da parede à direita, escuros e desfocados
    t2 = Tela(W, H, (0, 0, 0))
    ms = [R((0, 0, 120, H)), R((1396, 0, W, H))]
    pintar(t2, ms[0], (56, 46, 42), cor2=(36, 30, 28), tex="reboco", seed=40, ao=0.0, contorno=0, var=0.15)
    pintar(t2, ms[1], (52, 44, 40), cor2=(34, 28, 26), tex="reboco", seed=41, ao=0.0, contorno=0, var=0.15)
    pintar(t2, R((100, 0, 140, H)), (100, 70, 46), tex="madeira_v", seed=43, lado=0.6, ao=0.25, contorno=3)
    ms.append(R((100, 0, 140, H)))
    escurecer(t2, 0.55, (0.86, 0.9, 1.1))
    grade(t2)
    _sprite(t2, ms, "cozinha_frente", blur=6)

    # a mesa (plano dos bonecos): parte de trás (sombra, pernas de trás, escuro de baixo) e a da frente (tampo, louça, toalha, pernas da frente)
    x0, x1, tb, tf, pe = CZ_MESA
    c = Camada()
    c.m(E((x0 - 40, pe - 30, x1 + 60, pe + 50), WW))
    pintar(c.t, c.uni, (8, 8, 12), ao=0.0, contorno=0, var=0.0)
    c.uni = Image.fromarray((np.asarray(c.uni, np.float32) * 0.6).astype(np.uint8))
    for xx in (x0 + 70, x1 - 100):
        pintar(c.t, c.m(R((xx, tf, xx + 22, pe - 30), 3, WW)), (82, 54, 34), tex="madeira_v", seed=int(xx), ao=0.3, contorno=2, var=0.15)
    c.salvar("cz_mesa_tras", lambda tt: (escurecer(tt, 0.62, (0.82, 0.9, 1.2)),))
    c = Camada()
    for xx in (x0 + 16, x1 - 48):                                            # pernas da frente
        pintar(c.t, c.m(R((xx, tf, xx + 32, pe), 4, WW)), (132, 90, 58), tex="madeira_v", seed=int(xx) + 1, lado=-0.6, ao=0.2, contorno=3, var=0.18)
    pintar(c.t, c.m(P([(x0 + 50, tb), (x1 - 50, tb), (x1, tf), (x0, tf)], WW)), (176, 60, 60), cor2=(150, 44, 48), tex="tecido", seed=110, grad=(0.95, 1.08), ao=0.15, contorno=3, var=0.12)
    hem = tf + 96
    flaps = [(x0 - 6, tf), (x1 + 6, tf), (x1 + 6, hem)] + [(x1 - 14 - k * 28, hem + (8 if k % 2 else 0)) for k in range(int((x1 - x0) / 28))] + [(x0 - 6, hem)]
    pintar(c.t, c.m(P(flaps, WW)), (186, 56, 58), cor2=(140, 40, 46), tex="tecido", seed=111, ao=0.3, contorno=3, var=0.12)

    def xadrez(d):
        for k in range(1, 12):
            xa = x0 + 50 + (x1 - x0 - 100) * k / 12
            xb = x0 + (x1 - x0) * k / 12
            d.line((xa, tb, xb, tf), fill=(250, 232, 226, 130), width=6)
            d.line((xb, tf, xb, hem), fill=(250, 232, 226, 130), width=8)
        for f in (0.5,):
            d.line((x0 + 50 * (1 - f), tb + (tf - tb) * f, x1 - 50 * (1 - f), tb + (tf - tb) * f), fill=(250, 232, 226, 130), width=5)
        for y in range(tf + 30, hem, 36):
            d.line((x0, y, x1, y), fill=(250, 232, 226, 120), width=8)
    linhas(c.t, xadrez)
    # louça na mesa: bule, duas xícaras, prato com pão, fruteira
    pintar(c.t, c.m(R((x0 + 420, tb - 90, x0 + 500, tb + 8), 14, WW)), (230, 226, 214), tex="metal", ao=0.3, contorno=3)                      # bule
    pintar(c.t, c.m(R((x0 + 400, tb - 66, x0 + 420, tb - 30), 4, WW)), (230, 226, 214), ao=0.2, contorno=2)
    pintar(c.t, c.m(R((x0 + 100, tb - 44, x0 + 150, tb + 6), 8, WW)), (240, 240, 236), ao=0.3, contorno=3)
    pintar(c.t, c.m(R((x0 + 170, tb - 44, x0 + 220, tb + 6), 8, WW)), (240, 240, 236), ao=0.3, contorno=3)
    pintar(c.t, c.m(E((x0 + 250, tb - 14, x0 + 380, tb + 22), WW)), (228, 224, 214), ao=0.3, contorno=3)
    for k in range(3):
        pintar(c.t, c.m(E((x0 + 276 + k * 30, tb - 34, x0 + 326 + k * 30, tb + 4), WW)), (210, 160, 96), tex="papel", seed=120 + k, ao=0.3, contorno=2)
    c.salvar("cz_mesa", lambda tt: (luz(tt, 470, 1600, 260, (110, 150, 240), 0.25, ry=90), escurecer(tt, 0.78, (0.84, 0.92, 1.15)), grade(tt)))


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do teto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
_INT = ((0, 1.7), (1480, 1.7), (1960, 1.0), (2304, 0.9))
if CURTO:
    C25 = dict(pasto=dict(fundo="pasto_fundo", chao=((0, 1.9), (1080, 1.9), (2304, 1.0)), sprites=(("pasto_janela", 0.62, 0),), desfoque=8),
               quarto=dict(fundo="quarto_fundo", chao=_INT, sprites=(), desfoque=7),
               quarto_q=dict(fundo="quarto_q_fundo", chao=_INT, sprites=(), desfoque=7),
               corredor=dict(fundo="corredor_fundo", chao=((0, 1.15), (760, 1.8), (1400, 1.8), (2080, 1.0), (2304, 0.9)), sprites=(), desfoque=8),
               corredor_q=dict(fundo="corredor_q_fundo", chao=((0, 1.15), (760, 1.8), (1400, 1.8), (2080, 1.0), (2304, 0.9)), sprites=(), desfoque=8),
               porta_f=dict(fundo="porta_f_fundo", chao=((0, 1.6), (1760, 1.6), (2000, 1.0), (2304, 0.9)), sprites=(), desfoque=7),
               pais=dict(fundo="pais_fundo", chao=((0, 1.7), (1520, 1.7), (2010, 1.0), (2304, 0.9)), sprites=(), desfoque=7),
               varanda=dict(fundo="varanda_fundo", chao=((0, 1.8), (1480, 1.8), (1790, 1.45), (2030, 1.05), (2304, 0.95)), sprites=(), desfoque=8),
               cozinha=dict(fundo="cozinha_fundo", chao=((0, 1.7), (1500, 1.7), (1980, 1.0), (2304, 0.9)), sprites=(("cozinha_frente", 0.72, 0),), desfoque=7))
else:
    C25 = {}
TODOS = dict(pasto=pasto, quarto_q=lambda: quarto(True), quarto=lambda: quarto(False), corredor=lambda: corredor(False), corredor_q=lambda: corredor(True),
             porta_f=porta_f, pais=pais, varanda=varanda, cozinha=cozinha)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
