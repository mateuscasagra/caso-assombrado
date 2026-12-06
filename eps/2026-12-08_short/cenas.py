# -*- coding: utf-8 -*-
"""Cenários do Short "O rapaz da festa junina" (Boto), desenhados 100% em código e em CAMADAS para o motor 2.5D.
Short: plano dos bonecos 1296x2304 (fundo 1536 de largura, a câmera anda).
  festa25  praça de Alter do Chão à noite: fogueira, bandeirinhas, barraca de canjica, cerca com os seis vestidos
  rio25    beira do rio Tapajós sob a lua: vitórias-régias, mata em camadas, areia com os seis pares de sapatos
  quarto25 quarto de casa de madeira, 3h da manhã: rede, relógio na parede, porta com fresta
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, poca, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar,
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


# ------------------------------------------------------------------ pontos usados pelo visual.py
FOGO = (330, 1760)                  # festa: centro da fogueira (a chama é animada no visual.py)
FE_CHAO = 2150                      # festa: pés de quem está perto da câmera
FE_BARRACA = (30, 440)              # festa: x da barraca de canjica (camada do plano dos bonecos)
FE_CERCA = (900, 1500, 1500, 1790)  # festa: cerca com os seis vestidos
FE_LAMPS = [(120, 980), (420, 930), (760, 960), (1080, 940), (1400, 990)]   # lâmpadas do varal (piscam no visual.py)
RI_CHAO = 2150                      # rio: pés de quem está na margem
RI_SAPATOS = (330, 1130, 1880)      # rio: x0, x1, y da fileira dos seis pares de sapatos
RI_BOIA = (380, 1560)               # rio: onde o sapato boia
RI_MERGULHO = (700, 1560)           # rio: onde ele mergulha
RI_LUA = (1080, 400)
QU_PORTA = (920, 760, 1250, 1830)   # quarto: porta (x0, y0, x1, y1)
QU_CHAO = 2120
QU_REDE = (480, 1740)               # quarto: assento (de quem está na rede)
QU_RELOGIO = (330, 640)


def _silhueta(x0, x1, base, alt, seed, dente=26):
    rng = np.random.default_rng(seed)
    pts = [(x0, base)]
    x = x0
    while x < x1:
        y = base - alt * (0.55 + 0.45 * rng.random())
        pts += [(x, y), (min(x1, x + dente * 0.5), y - rng.uniform(4, 18))]
        x += dente * rng.uniform(0.7, 1.4)
    return pts + [(x1, base)]


def _ceu(t, y0, y1, cima, baixo, estrelas=0, seed=0, x1=None):
    """céu em gradiente (cima -> baixo) com estrelas"""
    x1 = x1 or t.W
    v = np.linspace(0, 1, y1 - y0, dtype=np.float32)[:, None, None] ** 0.8
    t.a[y0:y1, :x1] = np.array(cima, np.float32) * (1 - v) + np.array(baixo, np.float32) * v
    rng = np.random.default_rng(seed)
    for _ in range(estrelas):
        x, y = int(rng.uniform(0, x1 - 4)), int(rng.uniform(y0, y1 * 0.7))
        r = rng.choice([1, 1, 2])
        t.a[y:y + r, x:x + r] += rng.uniform(80, 200)


def _copa(cx, base, alt, larg, seed, w=None, n=34):
    """máscara de uma copa de árvore (vários círculos) com tronco"""
    rng = np.random.default_rng(seed)
    m = Image.new("L", (w or W, H), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(cx - larg * 0.05, base), (cx + larg * 0.05, base), (cx + larg * 0.025, base - alt * 0.6), (cx - larg * 0.025, base - alt * 0.6)], fill=255)
    for _ in range(n):
        ang = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0, 1) ** 0.6
        x = cx + math.cos(ang) * larg * 0.45 * rr
        y = base - alt * 0.68 + math.sin(ang) * alt * 0.3 * rr
        r = rng.uniform(0.12, 0.26) * larg
        d.ellipse((x - r, y - r * 0.85, x + r, y + r * 0.85), fill=255)
    return m


def _palmeira(cx, base, alt, seed, w=None):
    rng = np.random.default_rng(seed)
    m = Image.new("L", (w or W, H), 0)
    d = ImageDraw.Draw(m)
    tx = cx + rng.uniform(-40, 40)
    d.line([(cx, base), (cx + (tx - cx) * 0.5, base - alt * 0.5), (tx, base - alt)], fill=255, width=int(alt * 0.035), joint="curve")
    for k in range(9):
        ang = math.radians(-170 + k * 20 + rng.uniform(-6, 6))
        L = alt * rng.uniform(0.28, 0.4)
        ex, ey = tx + math.cos(ang) * L, base - alt + math.sin(ang) * L * 0.6 + L * 0.35
        mx, my = tx + math.cos(ang) * L * 0.55, base - alt + math.sin(ang) * L * 0.75 - L * 0.1
        d.line([(tx, base - alt), (mx, my), (ex, ey)], fill=255, width=int(alt * 0.03), joint="curve")
        d.polygon([(mx, my - 6), (ex, ey), (mx, my + 14)], fill=255)
    return m


def _borda_luz(t, mask, cor, k=0.5, dx=-5, dy=5):
    """luz de contorno (luar/fogueira) na borda de uma forma: a borda do lado da luz clareia"""
    from PIL import ImageChops
    desl = Image.new("L", mask.size, 0)
    desl.paste(mask, (dx, dy))
    rim = np.asarray(ImageChops.subtract(mask, desl).filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255
    t.a += rim * np.array(cor, np.float32) * k


def _capim(t, x0, x1, base, alt, cor, seed, k=1.0):
    """tufos de capim alto (lâminas curvas) em faixa de x0 a x1 — retorna máscara"""
    rng = np.random.default_rng(seed)
    m = Image.new("L", (t.W, t.H), 0)
    d = ImageDraw.Draw(m)
    for _ in range(int((x1 - x0) / 7 * k)):
        x = rng.uniform(x0, x1)
        a = alt * rng.uniform(0.35, 1.0)
        cur = rng.uniform(-0.35, 0.35) * a
        d.polygon([(x - 5, base), (x + 5, base), (x + cur + 1, base - a)], fill=255)
    return m


# ================================================================== FESTA JUNINA: praça de Alter do Chão, à noite
def festa25():
    t = Tela(W, H, (10, 12, 26))
    hz = 1300
    _ceu(t, 0, hz + 40, (6, 8, 22), (58, 40, 70), estrelas=170, seed=1)
    luz(t, 330, 1300, 520, (255, 120, 50), 0.38, ry=300)                        # brilho da fogueira no céu baixo
    luz(t, 1200, 380, 260, (150, 160, 230), 0.16)                               # lua atrás das nuvens
    for k, (x, y, w_) in enumerate(((1000, 330, 520), (300, 520, 400), (1300, 640, 460))):   # nuvens
        luz(t, x, y, w_, (60, 56, 90), 0.2, ry=60)
    # mata ao fundo em 3 camadas: mais clara e azulada longe, escura perto; neblina entre elas
    for k, (cor, base, alt, dente) in enumerate((((54, 54, 96), 1300, 200, 46), ((34, 36, 70), 1330, 230, 36), ((16, 20, 40), 1370, 260, 28))):
        m = P(_silhueta(0, W, base, alt, 10 + k, dente))
        pintar(t, m, cor, ao=0.0, contorno=0, var=0.1, grad=(1.1, 0.8))
        _borda_luz(t, m, (110, 120, 190), 0.25 - k * 0.06, -3, 4)
        neblina(t, base - 120, base + 20, cor=(110, 100, 140), k=0.22, seed=20 + k)
    for k, (cx, alt, seed) in enumerate(((140, 560, 3), (1100, 620, 4), (1450, 500, 5), (700, 440, 6))):          # palmeiras e mangueiras
        m = _palmeira(cx, 1400, alt, seed) if k % 2 == 0 else _copa(cx, 1420, alt, 360, seed)
        pintar(t, m, (14, 20, 30), ao=0.0, contorno=0, var=0.12)
        _borda_luz(t, m, (255, 150, 90), 0.4, 5, 3)
    # chão de terra batida: manchas, pegadas, luz da fogueira e das lâmpadas
    pintar(t, R((0, hz + 60, W, H)), (92, 64, 46), cor2=(64, 44, 34), tex="reboco", seed=30, escala=1.5, grad=(0.8, 1.0), ao=0.0, contorno=0,
           var=0.22, gasto=0.2)
    rng = np.random.default_rng(31)
    linhas(t, lambda d: [d.ellipse((x, y, x + rng.uniform(30, 120), y + rng.uniform(6, 22)), fill=(60, 40, 30, 90)) for x, y in
                         zip(rng.uniform(0, W, 90), rng.uniform(hz + 80, H, 90))])
    luz(t, FOGO[0], FOGO[1] + 40, 600, (255, 130, 50), 0.62, ry=230)
    luz(t, FOGO[0], FOGO[1] - 80, 240, (255, 190, 100), 0.5, ry=300)
    # fogueira: toras cruzadas, pedras em volta, brasas (a chama é animada no visual.py)
    fx, fy = FOGO
    for k in range(10):
        a = k / 10 * 2 * math.pi
        m = E((fx + math.cos(a) * 150 - 30, fy + 60 + math.sin(a) * 40 - 20, fx + math.cos(a) * 150 + 30, fy + 60 + math.sin(a) * 40 + 20))
        pintar(t, m, (96, 92, 98), tex="reboco", seed=40 + k, ao=0.3, contorno=2, var=0.2)
    for k, ang in enumerate((-25, 20, -60, 62)):
        a = math.radians(ang)
        dx, dy = math.cos(a) * 120, math.sin(a) * 26
        m = P([(fx - dx, fy + 40 - dy - 18), (fx + dx, fy + 40 + dy - 18), (fx + dx, fy + 40 + dy + 18), (fx - dx, fy + 40 - dy + 18)])
        pintar(t, m, (70, 44, 30), tex="madeira", seed=50 + k, ao=0.4, contorno=2, var=0.2)
    luz(t, fx, fy + 30, 120, (255, 90, 20), 0.9, ry=40)
    # varal de lâmpadas e de bandeirinhas ao fundo (cada lâmpada tem halo; as da frente estão no sprite)
    pts = [(-20, 840), (W / 2, 1010), (W + 20, 860)]
    linhas(t, lambda d: d.line([(x, y) for x, y in zip(np.linspace(0, W, 40), [840 + 170 * math.sin(math.pi * u) ** 1.2 * 0.9 for u in np.linspace(0, 1, 40)])], fill=(14, 12, 14, 255), width=4))
    for x, y in FE_LAMPS:
        luz(t, x, y, 110, (255, 214, 130), 0.55)
        pintar(t, E((x - 12, y - 14, x + 12, y + 14)), (255, 236, 176), ao=0.0, contorno=1)
    # barraca vizinha ao fundo (outra barraca, de pipoca) com luz amarela
    pintar(t, R((1040, 1420, 1330, 1640)), (108, 70, 48), tex="madeira", seed=60, ao=0.3, contorno=3, var=0.2)
    pintar(t, P([(1020, 1420), (1350, 1420), (1320, 1360), (1050, 1360)]), (200, 60, 54), tex="tecido", seed=61, ao=0.3, contorno=3, var=0.2)
    pintar(t, R((1070, 1460, 1300, 1560)), (255, 214, 130), ao=0.2, contorno=2, var=0.1)
    luz(t, 1185, 1520, 200, (255, 190, 100), 0.4, ry=120)
    # cerca de arame com os seis vestidos pendurados, sem dono
    cx0, cy0, cx1, cy1 = FE_CERCA
    for xp in range(cx0, cx1 + 1, 120):
        pintar(t, R((xp - 9, cy0 + 40, xp + 9, cy1)), (84, 60, 42), tex="madeira_v", seed=70 + xp // 120, ao=0.3, contorno=2, var=0.2)
    linhas(t, lambda d: [d.line((cx0, y, cx1, y + 8), fill=(60, 60, 66, 255), width=3) for y in (cy0 + 70, cy0 + 150, cy0 + 230)])
    cores = ((230, 70, 110), (240, 190, 50), (70, 150, 220), (90, 190, 110), (236, 120, 50), (160, 90, 200))
    for k, cor in enumerate(cores):
        x = cx0 + 60 + k * 94
        y = cy0 + 70
        ms = [P([(x - 24, y + 4), (x + 24, y + 4), (x + 18, y + 60), (x + 56, y + 190), (x - 56, y + 190), (x - 18, y + 60)])]
        pintar(t, ms[0], cor, tex="tecido", seed=80 + k, ao=0.35, contorno=3, var=0.2, grad=(1.05, 0.8))
        linhas(t, lambda d, x=x, y=y: [d.line((x - 22, y + 6, x, y - 22), fill=(40, 30, 28, 255), width=3), d.line((x + 22, y + 6, x, y - 22), fill=(40, 30, 28, 255), width=3)])
        linhas(t, lambda d, x=x, y=y, cor=cor: [d.line((x - 40 + j * 20, y + 80, x - 44 + j * 20, y + 186), fill=tuple(int(c * 0.7) for c in cor) + (140,), width=4) for j in range(5)])
    luz(t, (cx0 + cx1) / 2, cy0 + 120, 330, (255, 160, 90), 0.2, ry=130)
    # lua com halo (atrás da nuvem) e grade de cor
    luz(t, 1200, 380, 90, (230, 230, 255), 0.25)
    neblina(t, 1560, 1760, cor=(120, 90, 90), k=0.18, seed=90)
    escurecer(t, 0.95, (0.96, 0.97, 1.06))
    grade(t, k=0.9)
    bloom(t, 175, 36, 0.55)
    vinheta(t, 0.2)
    grao(t, 4, 151)
    t.salvar(os.path.join(OUT, "festa25_fundo.png"))
    print("ok festa25_fundo")

    # primeiro plano: bandeirinhas coloridas cruzando o alto + folhagem escura nos cantos, desfocadas
    t3 = Tela(W, H, (0, 0, 0))
    ms = []
    cores = [(230, 60, 70), (250, 200, 50), (70, 150, 230), (90, 200, 120), (240, 130, 50), (170, 90, 210)]
    for fio, (y0, y1, caida) in enumerate(((260, 380, 130), (520, 470, 120))):
        xs = np.linspace(-30, W + 30, 60)
        ys = [y0 + (y1 - y0) * u + caida * math.sin(math.pi * u) for u in np.linspace(0, 1, 60)]
        linhas(t3, lambda d: d.line(list(zip(xs, ys)), fill=(20, 16, 16, 255), width=5))
        for k in range(1, 59):
            x, y = xs[k], ys[k]
            tri = P([(x - 34, y), (x + 34, y + 4), (x + 1, y + 100 + (k % 3) * 8)])
            pintar(t3, tri, cores[(k + fio * 2) % 6], tex="papel", seed=100 + k, ao=0.35, contorno=2, var=0.18, grad=(1.05, 0.8))
            ms.append(tri)
    for x0, x1, k in ((-40, 300, 1.0), (1240, 1580, 1.0)):
        m = _capim(t3, x0, x1, H + 30, 520, (10, 14, 18), int(x0) + 300, k)
        pintar(t3, m, (12, 18, 20), ao=0.0, contorno=0, var=0.1)
        ms.append(m)
    luz(t3, 760, 400, 700, (255, 170, 100), 0.1, ry=200)
    escurecer(t3, 0.9, (0.95, 0.96, 1.06))
    grade(t3)
    _sprite(t3, ms, "festa25_frente", blur=6)

    # plano dos bonecos: a barraca de canjica (encosto da Marina), tábua do balcão, panelas, lampião
    c = Camada()
    bx0, bx1 = FE_BARRACA
    topo, base = 1180, FE_CHAO + 10
    for xp in (bx0 + 10, bx1 - 10):
        pintar(c.t, c.m(R((xp - 14, topo, xp + 14, base), 4, WW)), (96, 66, 44), tex="madeira_v", seed=110 + xp, ao=0.3, contorno=3, var=0.2)
    pintar(c.t, c.m(P([(bx0 - 50, topo + 10), (bx1 + 50, topo + 10), (bx1 + 20, topo - 130), (bx0 - 20, topo - 130)], WW)), (212, 176, 100),
           cor2=(150, 112, 62), tex="madeira", seed=111, ao=0.3, contorno=3, var=0.2)
    for k in range(14):
        xx = bx0 - 40 + k * 36
        linhas(c.t, lambda d, xx=xx: d.line((xx, topo - 124, xx + 10, topo + 14), fill=(120, 86, 46, 150), width=4))
    pintar(c.t, c.m(R((bx0 - 20, topo + 20, bx1 + 20, topo + 190), 4, WW)), (240, 232, 196), cor2=(214, 200, 150), tex="papel", seed=112, ao=0.2, contorno=3)
    linhas(c.t, lambda d: d.text(((bx0 + bx1) / 2, topo + 105), "CANJICA", font=font("Black", 78), fill=(176, 40, 44, 255), anchor="mm"))
    pintar(c.t, c.m(R((bx0 - 20, 1900, bx1 + 20, 1960), 6, WW)), (124, 84, 52), tex="madeira", seed=113, ao=0.25, contorno=3, var=0.15)    # balcão
    pintar(c.t, c.m(R((bx0, 1960, bx1, base), 4, WW)), (98, 66, 44), tex="madeira_v", seed=114, ao=0.3, contorno=3, var=0.18)
    for k, xx in enumerate((bx0 + 100, bx0 + 270)):                                         # panelas de canjica fumegando
        pintar(c.t, c.m(R((xx - 82, 1790, xx + 82, 1900), 14, WW)), (206, 206, 214), tex="metal", seed=115 + k, lado=-0.5, ao=0.3, contorno=3)
        pintar(c.t, c.m(E((xx - 78, 1776, xx + 78, 1812), WW)), (250, 240, 200), ao=0.2, contorno=2, var=0.1)
        pintar(c.t, c.m(R((xx - 100, 1800, xx - 82, 1824), 6, WW)), (60, 60, 66), ao=0.1, contorno=2)
    pintar(c.t, c.m(R((bx0 + 330, 1850, bx1 - 10, 1900), 6, WW)), (176, 60, 54), ao=0.3, contorno=2, var=0.2)             # bandeja de pé de moleque
    pintar(c.t, c.m(P([(bx0 + 60, topo - 30), (bx0 + 120, topo - 30), (bx0 + 135, topo + 25), (bx0 + 45, topo + 25)], WW)), (255, 236, 180), ao=0.1, contorno=2)
    c.salvar("fe25_barraca", lambda tt: (luz(tt, bx0 + 90, topo + 10, 220, (255, 200, 120), 0.5, ry=220), luz(tt, bx1, 1700, 500, (255, 130, 60), 0.18, ry=300), grade(tt)))


# ================================================================== RIO TAPAJÓS sob a lua (beira do barranco)
def rio25():
    t = Tela(W, H, (8, 12, 26))
    hz = 1180
    _ceu(t, 0, hz + 30, (5, 8, 24), (44, 58, 106), estrelas=230, seed=2)
    lx, ly = RI_LUA
    luz(t, lx, ly, 420, (150, 170, 255), 0.22)
    luz(t, lx, ly, 150, (200, 215, 255), 0.4)
    for x, y, w_ in ((760, 300, 420), (1300, 520, 360), (260, 460, 380)):
        luz(t, x, y, w_, (40, 50, 96), 0.28, ry=50)
    pintar(t, E((lx - 56, ly - 56, lx + 56, ly + 56)), (246, 244, 232), ao=0.0, contorno=0, var=0.06)
    pintar(t, E((lx - 28, ly - 20, lx - 6, ly + 2)), (214, 214, 206), ao=0.0, contorno=0, var=0.0)
    # margem distante em 3 camadas (azulada longe) + neblina sobre o rio
    for k, (cor, base, alt, dente) in enumerate((((62, 74, 122), 1190, 150, 40), ((40, 52, 92), 1215, 170, 32), ((22, 32, 56), 1240, 200, 26))):
        m = P(_silhueta(0, W, base, alt, 30 + k, dente))
        pintar(t, m, cor, ao=0.0, contorno=0, var=0.1)
        _borda_luz(t, m, (150, 170, 240), 0.3 - k * 0.07, -3, 4)
        neblina(t, base - 90, base + 20, cor=(120, 130, 180), k=0.28, seed=40 + k)
    # a festa lá longe: luzes quentes entre as árvores, na esquerda
    for x, y in ((80, 1160), (120, 1150), (175, 1165), (230, 1155), (150, 1140)):
        luz(t, x, y, 34, (255, 200, 120), 0.7)
    luz(t, 150, 1150, 240, (255, 150, 70), 0.3, ry=110)
    # água: gradiente, coluna de luar, ondas, vitórias-régias
    wy0, wy1 = 1245, 1760
    pintar(t, R((0, wy0, W, wy1)), (20, 32, 62), cor2=(10, 18, 36), tex="reboco", seed=50, escala=0.6, grad=(1.2, 0.8), ao=0.0, contorno=0, var=0.16)
    rng = np.random.default_rng(51)
    yy = wy0 + 10
    while yy < wy1:                                                     # coluna de luar: riscos horizontais
        k = (yy - wy0) / (wy1 - wy0)
        wd = 40 + k * 150 + rng.uniform(-20, 30)
        a = int(170 * (1 - k * 0.5) * rng.uniform(0.4, 1))
        linhas(t, lambda d, yy=yy, wd=wd, a=a: d.line((lx - wd + rng.uniform(-30, 30), yy, lx + wd + rng.uniform(-30, 30), yy), fill=(200, 215, 255, a), width=int(3 + k * 5)))
        yy += 5 + k * 12
    linhas(t, lambda d: [d.arc((x, y, x + w_, y + w_ * 0.12), 190, 350, fill=(120, 150, 210, 70), width=2) for x, y, w_ in
                         zip(rng.uniform(0, W, 70), rng.uniform(wy0 + 20, wy1, 70), rng.uniform(60, 260, 70))])
    luz(t, lx, wy0 + 120, 130, (190, 205, 255), 0.35, ry=60)
    for k, (cx_, cy_, rx) in enumerate(((220, 1420, 96), (360, 1540, 128), (120, 1620, 150), (520, 1480, 70), (1210, 1560, 110), (1330, 1440, 80), (940, 1330, 56), (500, 1650, 110))):
        ry = rx * 0.34
        m = E((cx_ - rx, cy_ - ry, cx_ + rx, cy_ + ry))
        pintar(t, m, (30, 78, 52), cor2=(18, 52, 40), tex="tecido", seed=60 + k, ao=0.3, contorno=2, var=0.2)
        linhas(t, lambda d, cx_=cx_, cy_=cy_, rx=rx, ry=ry: [d.line((cx_, cy_, cx_ + math.cos(a) * rx * 0.95, cy_ + math.sin(a) * ry * 0.95), fill=(14, 40, 30, 150), width=2) for a in np.linspace(0, 2 * math.pi, 14)])
        _borda_luz(t, m, (150, 190, 220), 0.3, -2, 3)
        if k in (0, 4, 6):                                               # flor rosa de vitória-régia
            pintar(t, E((cx_ - 26, cy_ - 30, cx_ + 26, cy_ - 2)), (236, 150, 190), ao=0.3, contorno=2, var=0.1)
            pintar(t, E((cx_ - 12, cy_ - 38, cx_ + 12, cy_ - 8)), (250, 214, 226), ao=0.2, contorno=1, var=0.05)
    # barranco: o barro da margem, raízes, e a areia onde estão eles
    bar = [(0, 1740), (260, 1716), (620, 1740), (980, 1722), (1280, 1744), (W, 1730), (W, H), (0, H)]
    pintar(t, P(bar), (96, 78, 66), cor2=(62, 46, 40), tex="reboco", seed=70, escala=1.4, grad=(1.0, 0.7), ao=0.0, contorno=0, var=0.2, gasto=0.2)
    sand = [(0, 1830), (420, 1800), (900, 1815), (W, 1796), (W, H), (0, H)]
    pintar(t, P(sand), (126, 114, 108), cor2=(86, 74, 74), tex="reboco", seed=71, escala=1.2, grad=(1.05, 0.72), ao=0.0, contorno=0, var=0.18, gasto=0.15)
    linhas(t, lambda d: [d.line((0, y + 8 * math.sin(i)), fill=(70, 60, 60, 90), width=2) if False else None for i, y in enumerate((1900, 2000))])
    linhas(t, lambda d: [d.arc((x, y, x + w_, y + 26), 0, 180, fill=(70, 60, 62, 100), width=3) for x, y, w_ in
                         zip(rng.uniform(0, W, 60), rng.uniform(1850, H, 60), rng.uniform(90, 300, 60))])           # marcas de vento na areia
    poca_ = (330, 2010, 1130, 2170)
    luz(t, 700, 2060, 520, (150, 170, 230), 0.12, ry=160)
    luz(t, lx, 1860, 300, (190, 205, 255), 0.18, ry=100)
    # os seis pares de sapatos de menina, em fila, molhados
    sx0, sx1, sy = RI_SAPATOS
    cores = ((220, 80, 110), (240, 200, 70), (70, 150, 220), (100, 190, 120), (236, 130, 60), (170, 100, 200))
    for k, cor in enumerate(cores):
        x = sx0 + k * (sx1 - sx0) / 5
        for j, dx in enumerate((-22, 22)):
            m = P([(x + dx - 24, sy - 8), (x + dx + 20, sy - 14), (x + dx + 30, sy + 8), (x + dx + 10, sy + 20), (x + dx - 26, sy + 18)])
            pintar(t, m, cor, tex="tecido", seed=130 + k * 2 + j, ao=0.35, contorno=2, var=0.15, grad=(1.1, 0.7))
            _borda_luz(t, m, (190, 210, 255), 0.5, -2, 2)
        luz(t, x, sy + 22, 44, (170, 190, 240), 0.25, ry=10)
        linhas(t, lambda d, x=x: d.ellipse((x - 54, sy + 14, x + 54, sy + 34), outline=(180, 200, 240, 80), width=2))   # reflexo molhado
    # árvore grande da margem à direita (copa, raízes) e capim alto
    for k, (cx_, base, alt, larg, seed) in enumerate(((1300, 1760, 900, 520, 8), (60, 1780, 760, 420, 9))):
        m = _copa(cx_, base, alt, larg, seed, n=46)
        pintar(t, m, (10, 14, 22), ao=0.0, contorno=0, var=0.12)
        _borda_luz(t, m, (130, 160, 230), 0.5, -6, 5)
    m = _capim(t, 0, W, 1800, 150, (18, 36, 28), 140, 1.2)
    pintar(t, m, (22, 38, 30), ao=0.0, contorno=0, var=0.2)
    _borda_luz(t, m, (130, 170, 200), 0.35, -2, 2)
    neblina(t, 1700, 1840, cor=(100, 120, 170), k=0.22, seed=95)
    escurecer(t, 0.97, (0.9, 0.97, 1.12))
    grade(t, k=0.9)
    bloom(t, 175, 36, 0.55)
    vinheta(t, 0.2)
    grao(t, 4, 152)
    t.salvar(os.path.join(OUT, "rio25_fundo.png"))
    print("ok rio25_fundo")

    # primeiro plano: capim alto e uma folha grande, escuros e desfocados
    t3 = Tela(W, H, (0, 0, 0))
    ms = []
    for x0, x1, k in ((-40, 340, 1), (1180, 1580, 1.2)):
        m = _capim(t3, x0, x1, H + 30, 760, (10, 24, 20), int(x0) + 200, k)
        pintar(t3, m, (12, 26, 22), ao=0.0, contorno=0, var=0.2)
        _borda_luz(t3, m, (120, 160, 200), 0.35, -3, 3)
        ms.append(m)
    folha = P([(1536, 120), (1180, 260), (980, 520), (1160, 380), (1536, 300)])
    pintar(t3, folha, (14, 34, 24), ao=0.0, contorno=0, var=0.2)
    ms.append(folha)
    escurecer(t3, 0.9, (0.9, 0.97, 1.1))
    _sprite(t3, ms, "rio25_frente", blur=7)


# ================================================================== QUARTO de casa de madeira, 3h da manhã
def quarto25():
    pz = 1700                                         # rodapé da parede do fundo
    t = Tela(W, H, (20, 18, 24))
    pintar(t, R((0, 0, W, pz)), (118, 84, 58), cor2=(78, 56, 42), tex="madeira_v", seed=1, escala=1.2, grad=(0.85, 0.8), ao=0.0, contorno=0, var=0.2, gasto=0.3)
    linhas(t, lambda d: [d.line((x, 0, x, pz), fill=(40, 28, 22, 190), width=3) for x in range(0, W, 118)])       # frestas entre as tábuas
    pintar(t, R((0, 0, W, 70)), (60, 44, 34), tex="madeira", seed=2, ao=0.2, contorno=0, var=0.1)
    pintar(t, R((0, pz - 28, W, pz + 10)), (70, 48, 34), tex="madeira", seed=3, ao=0.1, contorno=2)
    # piso de tábuas (perspectiva simples)
    pintar(t, R((0, pz + 10, W, H)), (112, 78, 52), cor2=(66, 46, 34), tex="madeira", seed=4, escala=1.3, grad=(0.75, 0.95), ao=0.0, contorno=0, var=0.2, gasto=0.35)
    vx = 780
    linhas(t, lambda d: [d.line((vx + k * 40, pz + 10, vx + k * 190, H), fill=(52, 36, 26, 200), width=3) for k in range(-12, 13)])
    # janela fechada de veneziana, com o luar entrando em frestas
    jx0, jy0, jx1, jy1 = 560, 520, 800, 900
    pintar(t, R((jx0 - 20, jy0 - 20, jx1 + 20, jy1 + 20)), (86, 62, 44), tex="madeira", seed=5, ao=0.3, contorno=3)
    pintar(t, R((jx0, jy0, jx1, jy1)), (30, 40, 80), cor2=(60, 80, 140), ao=0.0, contorno=2, var=0.05)
    linhas(t, lambda d: [d.polygon([(jx0 - 4, y), (jx1 + 4, y), (jx1 + 4, y + 26), (jx0 - 4, y + 22)], fill=(100, 74, 52, 255), outline=(30, 20, 16, 255)) for y in range(jy0 + 6, jy1, 42)])
    for k in range(9):                                                 # luar nas frestas, riscando a parede e o piso
        y = jy0 + 28 + k * 42
        luz(t, 680, y + 14, 150, (130, 160, 255), 0.14, ry=6)
    luz(t, 690, 1250, 280, (110, 140, 240), 0.2, ry=380)
    # relógio de parede às 3:00, santinho e prateleira com vela apagada
    rx, ry_ = QU_RELOGIO
    pintar(t, E((rx - 96, ry_ - 96, rx + 96, ry_ + 96)), (76, 52, 36), tex="madeira", seed=6, ao=0.3, contorno=3)
    pintar(t, E((rx - 80, ry_ - 80, rx + 80, ry_ + 80)), (238, 228, 200), ao=0.25, contorno=2, var=0.08)
    def relogio(d):
        for k in range(12):
            a = math.radians(k * 30 - 90)
            d.line((rx + math.cos(a) * 62, ry_ + math.sin(a) * 62, rx + math.cos(a) * 74, ry_ + math.sin(a) * 74), fill=(40, 30, 26, 255), width=5)
        d.line((rx, ry_, rx, ry_ - 60), fill=(30, 24, 22, 255), width=6)        # minutos em 12
        d.line((rx, ry_, rx + 44, ry_), fill=(30, 24, 22, 255), width=9)        # hora em 3
        d.ellipse((rx - 7, ry_ - 7, rx + 7, ry_ + 7), fill=(30, 24, 22, 255))
    linhas(t, relogio)
    pintar(t, R((1000, 560, 1260, 590)), (80, 56, 40), tex="madeira", seed=7, ao=0.3, contorno=3)
    pintar(t, R((1030, 470, 1090, 560), 6), (230, 224, 206), ao=0.2, contorno=2)
    pintar(t, R((1100, 440, 1200, 560), 4), (150, 36, 36), cor2=(104, 30, 30), tex="papel", seed=8, ao=0.3, contorno=3)
    pintar(t, E((1130, 460, 1170, 500)), (230, 200, 90), ao=0.1, contorno=1)
    # porta (vão escuro atrás da folha, que é outra camada) e a fresta de baixo com luar
    px0, py0, px1, py1 = QU_PORTA
    pintar(t, R((px0 - 26, py0 - 26, px1 + 26, py1 + 4)), (70, 50, 36), tex="madeira", seed=9, ao=0.3, contorno=3)
    pintar(t, R((px0, py0, px1, py1)), (14, 18, 36), cor2=(40, 56, 100), ao=0.0, contorno=0, var=0.05)
    luz(t, (px0 + px1) / 2, py1 + 20, 260, (110, 140, 240), 0.35, ry=60)
    # lamparina no banquinho (luz laranja fraca) e a poça do chão
    pintar(t, R((1090, 1560, 1250, 1700), 6), (96, 66, 44), tex="madeira", seed=10, ao=0.3, contorno=3)
    pintar(t, R((1150, 1490, 1190, 1560), 8), (190, 200, 210), ao=0.2, contorno=2, var=0.05)
    luz(t, 1170, 1470, 240, (255, 170, 80), 0.5, ry=260)
    luz(t, 1170, 1740, 360, (255, 150, 70), 0.25, ry=90)
    poca(t, (360, 1990, 640, 2090), (150, 170, 230), 0.6, seed=11)
    sombra(t, R((0, 0, W, 200)), 0, 0, 90, 0.35)
    escurecer(t, 0.85, (0.93, 0.96, 1.08))
    grade(t, k=0.9)
    bloom(t, 175, 34, 0.5)
    vinheta(t, 0.3)
    grao(t, 4, 153)
    t.salvar(os.path.join(OUT, "quarto25_fundo.png"))
    print("ok quarto25_fundo")

    # primeiro plano: a trave do telhado com um pano pendurado, desfocados
    t3 = Tela(W, H, (0, 0, 0))
    ms = [R((-20, -20, W + 20, 110)), P([(1280, 100), (1560, 100), (1560, 700), (1420, 600), (1300, 420)])]
    pintar(t3, ms[0], (46, 32, 24), tex="madeira", seed=20, ao=0.3, contorno=0, var=0.15)
    pintar(t3, ms[1], (80, 44, 50), tex="tecido", seed=21, ao=0.3, contorno=0, var=0.2)
    escurecer(t3, 0.8, (0.9, 0.95, 1.1))
    _sprite(t3, ms, "quarto25_frente", blur=7)

    # plano dos bonecos: a porta (folha, treme nas batidas) e a rede (fundo e frente)
    c = Camada()
    pintar(c.t, c.m(R((px0 + 4, py0 + 4, px1 - 4, py1 - 18), 0, WW)), (112, 70, 46), cor2=(76, 46, 32), tex="madeira_v", seed=30, ao=0.3, contorno=4, var=0.2, gasto=0.4)
    for f0, f1 in ((0.05, 0.45), (0.52, 0.95)):
        yy0, yy1 = py0 + (py1 - py0) * f0, py0 + (py1 - py0) * f1
        pintar(c.t, c.m(R((px0 + 34, yy0, px1 - 34, yy1), 0, WW)), (100, 62, 40), tex="madeira_v", seed=31, ao=0.4, contorno=2)
    pintar(c.t, c.m(E((px0 + 36, 1300, px0 + 76, 1340), WW)), (210, 176, 90), tex="metal", ao=0.1, contorno=2)       # maçaneta
    pintar(c.t, c.m(R((px0 + 10, 1160, px0 + 26, 1230), 4, WW)), (40, 34, 30), ao=0.2, contorno=2)                   # trinco
    c.salvar("qu25_porta", lambda tt: (luz(tt, 1100, 1300, 400, (255, 170, 90), 0.1, ry=500), grade(tt)))
    def arco(x0, x1, y_ext, y_fundo, n=24):
        """curva de rede (catenária): de (x0, y_ext) a (x1, y_ext), afundando até y_fundo no meio"""
        return [(x0 + (x1 - x0) * u, y_ext + (y_fundo - y_ext) * (1 - (2 * u - 1) ** 2)) for u in np.linspace(0, 1, n)]
    c = Camada()                                                    # a rede por trás dela: cordas e o fundo do pano
    topo = arco(60, 900, 1200, 1560)
    base = arco(60, 900, 1250, 1930)
    linhas(c.t, lambda d: [d.line((40, 1190, 70, 1215), fill=(236, 226, 196, 255), width=4)] +
           [d.line((40 + k * 3, 1190 + k * 6, 100 + k * 25, 1240 + k * 6), fill=(236, 226, 196, 255), width=3) for k in range(6)] +
           [d.line((920, 1200, 880 - k * 25, 1240 + k * 6), fill=(236, 226, 196, 255), width=3) for k in range(6)])
    pintar(c.t, c.m(P(topo + base[::-1], WW)), (176, 70, 62), cor2=(122, 46, 50), tex="tecido", seed=40, ao=0.35, contorno=3, var=0.22, grad=(1.1, 0.7))
    linhas(c.t, lambda d: [d.line([(x, y + k * 26) for x, y in topo], fill=(236, 200, 150, 90), width=5) for k in range(1, 12)])
    pintar(c.t, c.m(R((10, 1140, 60, 1230), 8, WW)), (110, 80, 52), tex="madeira", ao=0.3, contorno=3)
    pintar(c.t, c.m(R((880, 1150, 930, 1240), 8, WW)), (110, 80, 52), tex="madeira", ao=0.3, contorno=3)
    c.salvar("qu25_rede_t", lambda tt: (luz(tt, 480, 1500, 400, (255, 170, 90), 0.1, ry=300), grade(tt)))
    c = Camada()                                                    # a frente do pano da rede, por cima das pernas dela
    fr_top = arco(130, 830, 1700, 1730)
    fr_bot = arco(110, 850, 1760, 1990)
    pintar(c.t, c.m(P(fr_top + fr_bot[::-1], WW)), (206, 90, 78), cor2=(140, 52, 54), tex="tecido", seed=41, ao=0.35, contorno=3, var=0.22, grad=(1.1, 0.7))
    linhas(c.t, lambda d: [d.line([(x, y + k * 22) for x, y in fr_top], fill=(250, 214, 180, 100), width=5) for k in range(1, 8)])
    linhas(c.t, lambda d: [d.line((x, y, x - 2, y + 44), fill=(236, 220, 190, 255), width=3) for x, y in fr_bot[::2]])      # franjas
    c.salvar("qu25_rede_f", lambda tt: (luz(tt, 480, 1700, 400, (255, 170, 90), 0.1, ry=200), grade(tt)))


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
C25 = dict(festa=dict(fundo="festa25_fundo",
                      chao=((0, 2.4), (1330, 2.4), (1500, 1.9), (2150, 1.0), (2304, 0.9)),
                      sprites=(("festa25_frente", 0.86, 0),),
                      desfoque=8),
           rio=dict(fundo="rio25_fundo",
                    chao=((0, 2.6), (1240, 2.6), (1760, 1.9), (1830, 1.5), (2150, 1.0), (2304, 0.9)),
                    sprites=(("rio25_frente", 0.86, 0),),
                    desfoque=8),
           quarto=dict(fundo="quarto25_fundo",
                       chao=((0, 1.5), (1700, 1.5), (2120, 1.0), (2304, 0.92)),
                       sprites=(("quarto25_frente", 0.86, 0),),
                       desfoque=7))
TODOS = dict(festa25=festa25, rio25=rio25, quarto25=quarto25)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
