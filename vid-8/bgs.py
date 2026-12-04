# -*- coding: utf-8 -*-
"""Cenários do piloto "A Loira do Banheiro" (com o Seu Tião na lareira), desenhados 100% em código, em PÉ.
Mundo da câmera: 1296x2304 (a tela final é 1080x1920). Saída: bg/*.png
Base (Canvas, _quadro, _planta) copiada do ep. 6.

Uso: python bgs.py [nome ...]   (gera todos, ou só os nomes dados, e uma folha de conferência _bgs.jpg)
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
os.makedirs(OUT, exist_ok=True)
FONTS = os.path.join(HERE, "..", "brand", "fonts")
WINF = "C:/Windows/Fonts/"
W, H = 1296, 2304
LINE = (16, 12, 12)
MADEIRA, MADEIRA_ESC = (132, 92, 60), (96, 64, 42)

# ------------------------------------------------------------------ pontos usados pelo render (ep8.py)
# cozinha de roça do Seu Tião (o apresentador), à noite: fogão a lenha/lareira de pedra à direita
LA_PISO = 1560                          # base da parede
LA_BOCA = (690, 1170, 1150, 1560)       # boca da lareira (onde fica o fogo): x0, y0, x1, y1
LA_FOGO = (920, 1530)                   # base do fogo (centro)
LA_BANCO = (380, 1760)                  # banquinho: centro x, assento y (o Seu Tião senta aqui)
LA_PORTA = (60, 820, 300, 1560)         # porta escura no fundo à esquerda (onde a Loira aparece no fim)
# pátio da escola, de tarde
PA_GROUND = 1900
PA_PORTA_BAN = (760, 1180, 980, 1640)  # porta do banheiro feminino
# banheiro da escola
BA_ESPELHO = (90, 560, 760, 1020)       # espelho grande em cima das pias
BA_LUZ = (300, 150, 900, 190)           # lâmpada fluorescente
BA_CABINE = (840, 640, 1240, 1740)      # porta da última cabine (fechada; é a que ela chuta)
BA_VASO = (470, 1960)                   # vaso da cabine aberta (close da descarga)
BA_GROUND = 1950


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{name}.ttf"), int(size))


def snoise(w, h, cell, seed):
    rng = np.random.default_rng(seed)
    gw, gh = w // cell + 3, h // cell + 3
    a = (rng.random((gh, gw)) * 255).astype(np.uint8)
    im = Image.fromarray(a).resize((gw * cell, gh * cell), Image.BICUBIC).crop((cell, cell, cell + w, cell + h))
    return np.asarray(im, np.float32) / 255


def dark(c, k):
    return tuple(int(v * k) for v in c)


class Canvas:
    def __init__(self, stops):
        """stops: [(y, cor)] gradiente vertical"""
        ys = np.arange(H, dtype=np.float32)
        self.a = np.zeros((H, W, 3), np.float32)
        for ch in range(3):
            col = np.interp(ys, [s[0] for s in stops], [s[1][ch] for s in stops])
            self.a[:, :, ch] = col[:, None]

    def layer(self):
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def over(self, lay, blur=0):
        if blur:
            lay = lay.filter(ImageFilter.GaussianBlur(blur))
        l = np.asarray(lay, np.float32)
        al = l[..., 3:4] / 255
        self.a = self.a * (1 - al) + l[..., :3] * al

    def draw(self, fn, blur=0):
        lay = self.layer()
        fn(ImageDraw.Draw(lay))
        self.over(lay, blur)

    def glow(self, cx, cy, rx, color, k, ry=None):
        ry = ry or rx
        x0, x1 = max(0, int(cx - rx * 3)), min(W, int(cx + rx * 3))
        y0, y1 = max(0, int(cy - ry * 3)), min(H, int(cy + ry * 3))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        self.a[y0:y1, x0:x1] += g[..., None] * np.array(color, np.float32) * k

    def tint(self, mul, add=(0, 0, 0)):
        self.a = self.a * np.array(mul, np.float32) + np.array(add, np.float32)

    def grain(self, amt, seed):
        self.a += np.random.default_rng(seed).normal(0, amt, (H, W, 1)).astype(np.float32)

    def vignette(self, k=0.55):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
        self.a *= (1 - k * np.clip(d, 0, 1) ** 2)[..., None]

    def save(self, name):
        Image.fromarray(np.clip(self.a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
        print("ok", name)


def _quadro(d, box, fundo, moldura=(70, 50, 36), conteudo=None):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=moldura + (255,), outline=LINE, width=5)
    d.rectangle((x0 + 12, y0 + 12, x1 - 12, y1 - 12), fill=fundo + (255,))
    if conteudo:
        conteudo(d, x0 + 12, y0 + 12, x1 - 12, y1 - 12)


def _planta(d, cx, base, alt, vaso=(176, 96, 64)):
    """vaso com folhas grandes"""
    for k in range(9):
        ang = math.radians(-150 + k * 15)
        L = alt * (0.75 + 0.25 * ((k * 37) % 5) / 4)
        tx, ty = cx + math.cos(ang) * L * 0.7, base - alt * 0.25 + math.sin(ang) * L
        mx, my = (cx + tx) / 2, (base - alt * 0.25 + ty) / 2
        w = alt * 0.09
        d.polygon([(cx, base - alt * 0.22), (mx - w, my), (tx, ty), (mx + w, my)], fill=(58 + k * 4, 118 + k * 3, 62, 255), outline=(30, 60, 34, 255))
    d.polygon([(cx - alt * 0.2, base - alt * 0.28), (cx + alt * 0.2, base - alt * 0.28), (cx + alt * 0.15, base), (cx - alt * 0.15, base)],
              fill=vaso + (255,), outline=LINE)
    d.rectangle((cx - alt * 0.22, base - alt * 0.31, cx + alt * 0.22, base - alt * 0.26), fill=tuple(int(v * 0.8) for v in vaso) + (255,), outline=LINE)



def _pedras(d, box, seed, base=(120, 110, 100)):
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    y = y0
    while y < y1:
        h = rng.integers(60, 100)
        x = x0 - rng.integers(0, 60)
        while x < x1:
            w = rng.integers(90, 170)
            c = tuple(int(v * rng.uniform(0.8, 1.15)) for v in base)
            d.rounded_rectangle((x + 4, y + 4, min(x + w, x1) - 4, min(y + h, y1) - 4), 18, fill=c + (255,), outline=LINE, width=4)
            x += w
        y += h


def lareira():
    """a cozinha de roça do Seu Tião: parede de taipa, lareira/fogão a lenha de pedra, panela, réstia de alho,
    prateleira com potes, lamparina, rádio, lenha empilhada, tapete de retalho, porta escura no fundo"""
    c = Canvas([(0, (70, 50, 38)), (LA_PISO, (96, 70, 52))])

    def parede(d):
        d.rectangle((0, 0, W, LA_PISO), fill=(150, 112, 80, 255))                       # taipa
        rng = np.random.default_rng(2)
        for _ in range(90):                                                            # rachaduras/textura do barro
            x, y = rng.integers(0, W), rng.integers(220, LA_PISO)
            d.line((x, y, x + rng.integers(-40, 40), y + rng.integers(10, 60)), fill=(126, 92, 64, 255), width=3)
        for x in range(-30, W, 170):                                                   # caibros e telha vã
            d.rectangle((x, 0, x + 46, 200), fill=(76, 52, 34, 255), outline=LINE, width=4)
        d.rectangle((0, 190, W, 236), fill=(90, 62, 40, 255), outline=LINE, width=5)
        d.rectangle((0, LA_PISO, W, H), fill=(112, 80, 56, 255))                          # chão de terra batida
        for k in range(1, 8):
            d.line((0, LA_PISO + k * k * 14, W, LA_PISO + k * k * 14), fill=(98, 70, 48, 255), width=2)
        # porta do fundo (escura, entreaberta)
        x0, y0, x1, y1 = LA_PORTA
        d.rectangle((x0 - 20, y0 - 20, x1 + 20, y1), fill=(84, 58, 38, 255), outline=LINE, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(10, 8, 10, 255))
        d.polygon([(x0, y0), (x0 + 70, y0 + 30), (x0 + 70, y1 - 10), (x0, y1)], fill=(96, 68, 44, 255), outline=LINE)
        # prateleira com potes, réstia de alho, lamparina e rádio
        d.rectangle((330, 640, 660, 664), fill=(96, 66, 42, 255), outline=LINE, width=4)
        for k, (cor, hh) in enumerate((((176, 96, 60), 90), ((90, 120, 150), 70), ((200, 190, 160), 110), ((120, 80, 50), 80))):
            x = 350 + k * 78
            d.rounded_rectangle((x, 640 - hh, x + 60, 640), 12, fill=cor + (255,), outline=LINE, width=4)
        d.line((560, 260, 560, 520), fill=(150, 120, 70, 255), width=5)                  # réstia de alho
        for k in range(7):
            y = 300 + k * 34
            d.ellipse((540 + (k % 2) * 14, y, 584 + (k % 2) * 14, y + 40), fill=(236, 226, 206, 255), outline=LINE, width=3)
        d.rounded_rectangle((400, 820, 600, 960), 18, fill=(130, 84, 56, 255), outline=LINE, width=5)   # rádio de válvula
        d.ellipse((420, 845, 500, 925), fill=(80, 60, 44, 255), outline=LINE, width=4)
        for k in range(4):
            d.line((520, 850 + k * 22, 584, 850 + k * 22), fill=(220, 200, 150, 255), width=4)
        d.rectangle((380, 960, 620, 980), fill=(96, 66, 42, 255), outline=LINE, width=4)
        # LAREIRA / fogão a lenha de pedra
        _pedras(d, (560, 900, 1296, LA_PISO), 4)
        x0, y0, x1, y1 = LA_BOCA
        d.rounded_rectangle((x0 - 30, y0 - 40, x1 + 30, y1), 40, fill=(60, 50, 44, 255), outline=LINE, width=8)
        d.rectangle((x0, y0, x1, y1), fill=(20, 12, 10, 255))
        d.chord((x0, y0 - 60, x1, y0 + 80), 180, 360, fill=(20, 12, 10, 255))
        d.rectangle((520, 880, 1296, 930), fill=(110, 80, 54, 255), outline=LINE, width=6)   # tampo / chapa
        d.rectangle((560, 846, 1296, 884), fill=(52, 48, 46, 255), outline=LINE, width=5)
        d.ellipse((760, 760, 960, 860), fill=(40, 36, 34, 255), outline=LINE, width=6)      # panela de ferro
        d.rectangle((770, 790, 950, 850), fill=(40, 36, 34, 255))
        d.line((750, 800, 720, 790), fill=LINE, width=8)
        d.line((970, 800, 1000, 790), fill=LINE, width=8)
        d.polygon([(1040, 846), (1080, 760), (1180, 760), (1220, 846)], fill=(196, 196, 200, 255), outline=LINE)  # chaleira
        d.line((1220, 800, 1270, 760), fill=LINE, width=10)
        # lenha empilhada no canto
        for k in range(9):
            cx_, cy_ = 1200 + (k % 2) * 80, LA_PISO + 60 - (k // 2) * 66
            d.ellipse((cx_ - 46, cy_ - 34, cx_ + 46, cy_ + 34), fill=(130, 90, 56, 255), outline=LINE, width=4)
            d.ellipse((cx_ - 22, cy_ - 16, cx_ + 22, cy_ + 16), fill=(170, 130, 84, 255))
        # tapete de retalho
        for k in range(8):
            d.ellipse((140 + k * 22, 1900 + k * 13, 900 - k * 22, 2120 - k * 13), fill=[(160, 60, 60), (60, 110, 150), (200, 170, 70), (90, 140, 80)][k % 4] + (255,),
                      outline=(40, 30, 26, 255) if k == 0 else None, width=5)
        # banquinho
        bx, sy = LA_BANCO
        d.rectangle((bx - 130, sy, bx + 130, sy + 34), fill=(130, 90, 58, 255), outline=LINE, width=6)
        for dx in (-110, 90):
            d.rectangle((bx + dx, sy + 34, bx + dx + 22, sy + 160), fill=(110, 76, 48, 255), outline=LINE, width=4)
    c.draw(parede)
    c.tint((0.5, 0.42, 0.42))                                    # escuro: a luz vem do fogo (desenhado no render)
    c.glow(LA_FOGO[0], LA_FOGO[1] - 120, 520, (255, 140, 60), 0.32)
    c.glow(LA_FOGO[0], LA_FOGO[1] - 120, 1100, (255, 110, 50), 0.12)
    c.grain(5, 21)
    c.vignette(0.55)
    c.save("lareira")


def patio():
    """pátio de escola pública, de tarde: muro com barrado azul, janelas basculantes, placa BANHEIRO FEMININO,
    bebedouro, banco de cimento, árvore, mural"""
    c = Canvas([(0, (250, 200, 150)), (700, (240, 180, 140)), (1100, (220, 170, 130))])

    def f(d):
        d.ellipse((900, 160, 1140, 400), fill=(255, 230, 170, 255))
        d.rectangle((0, 700, W, PA_GROUND - 300), fill=(238, 222, 170, 255), outline=LINE, width=6)       # prédio
        d.rectangle((0, 1380, W, PA_GROUND - 300), fill=(70, 110, 170, 255))                               # barrado azul
        d.line((0, 1380, W, 1380), fill=LINE, width=5)
        d.rectangle((0, 660, W, 720), fill=(170, 80, 60, 255), outline=LINE, width=6)                      # beiral
        for x in (60, 380):                                                                               # janelas basculantes
            d.rectangle((x, 820, x + 260, 1120), fill=(120, 150, 170, 255), outline=LINE, width=6)
            for k in range(1, 4):
                d.line((x, 820 + k * 75, x + 260, 820 + k * 75), fill=LINE, width=4)
            d.line((x + 130, 820, x + 130, 1120), fill=LINE, width=4)
        x0, y0, x1, y1 = PA_PORTA_BAN                                                                     # porta do banheiro
        d.rectangle((x0 - 20, y0 - 20, x1 + 20, y1), fill=(200, 190, 170, 255), outline=LINE, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(110, 150, 120, 255), outline=LINE, width=6)
        d.ellipse((x0 + 20, y0 + 240, x0 + 46, y0 + 266), fill=(220, 200, 90, 255), outline=LINE, width=3)
        d.rounded_rectangle((x0 - 30, y0 - 150, x1 + 30, y0 - 50), 14, fill=(240, 240, 236, 255), outline=LINE, width=5)
        d.text(((x0 + x1) / 2, y0 - 100), "BANHEIRO FEMININO", font=font("Black", 30), fill=(40, 40, 60, 255), anchor="mm")
        d.rectangle((1060, 1260, 1160, 1500), fill=(200, 200, 206, 255), outline=LINE, width=5)               # bebedouro
        d.rectangle((1050, 1240, 1170, 1270), fill=(170, 170, 176, 255), outline=LINE, width=4)
        d.rectangle((100, 1320, 600, 1380), fill=(230, 220, 200, 255), outline=LINE, width=5)               # mural
        for k, cor in enumerate(((220, 80, 80), (80, 160, 220), (240, 200, 60), (120, 190, 110))):
            d.rectangle((120 + k * 120, 1200, 210 + k * 120, 1300), fill=cor + (255,), outline=LINE, width=3)
        d.rectangle((0, PA_GROUND - 300, W, H), fill=(184, 176, 166, 255))                                 # chão de cimento
        for k in range(1, 10):
            d.line((0, PA_GROUND - 300 + k * k * 9, W, PA_GROUND - 300 + k * k * 9), fill=(164, 156, 148, 255), width=3)
        d.rectangle((60, 1720, 520, 1780), fill=(170, 166, 160, 255), outline=LINE, width=5)                # banco de cimento
        for x in (90, 450):
            d.rectangle((x, 1780, x + 40, 1860), fill=(150, 146, 140, 255), outline=LINE, width=4)
    c.draw(f)
    c.draw(lambda d: _arvore(d, 1300, 1600, 560, cor=(60, 110, 60)))
    c.glow(1020, 280, 260, (255, 200, 140), 0.4)
    c.tint((1.0, 0.94, 0.88))
    c.grain(5, 23)
    c.vignette(0.4)
    c.save("patio")


def _azulejos(d, box, cor, cor2, t=64):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=cor + (255,))
    for x in range(x0, x1, t):
        d.line((x, y0, x, y1), fill=cor2 + (255,), width=3)
    for y in range(y0, y1, t):
        d.line((x0, y, x1, y), fill=cor2 + (255,), width=3)


def banheiro():
    """banheiro feminino da escola: azulejo branco com faixa verde, espelho grande sobre as pias, lâmpada
    fluorescente, cabines com portas de fórmica; chão xadrez"""
    c = Canvas([(0, (200, 210, 200)), (H, (150, 160, 150))])

    def f(d):
        _azulejos(d, (0, 0, W, BA_GROUND - 250), (214, 220, 212), (176, 186, 176))
        d.rectangle((0, 1180, W, 1230), fill=(70, 130, 110, 255))                                     # faixa verde
        x0, y0, x1, y1 = BA_LUZ                                                                        # luminária
        d.rectangle((x0 - 20, y0 - 30, x1 + 20, y0), fill=(190, 190, 186, 255), outline=LINE, width=4)
        d.rounded_rectangle((x0, y0, x1, y1), 18, fill=(250, 255, 250, 255), outline=LINE, width=4)
        # espelho (o reflexo é desenhado no render)
        x0, y0, x1, y1 = BA_ESPELHO
        d.rectangle((x0 - 18, y0 - 18, x1 + 18, y1 + 18), fill=(150, 150, 150, 255), outline=LINE, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(150, 170, 172, 255))
        # pias
        for px in (160, 480):
            d.rounded_rectangle((px, 1090, px + 230, 1170), 24, fill=(236, 236, 232, 255), outline=LINE, width=5)
            d.rectangle((px + 100, 1050, px + 130, 1095), fill=(170, 170, 176, 255), outline=LINE, width=3)
            d.rectangle((px + 40, 1170, px + 190, 1340), fill=(214, 214, 210, 255), outline=LINE, width=4)
        # cabines (divisórias e portas de fórmica bege)
        x0, y0, x1, y1 = BA_CABINE
        d.rectangle((x0 - 40, y0 - 30, W, y1 + 20), fill=(180, 170, 150, 255), outline=LINE, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(200, 188, 160, 255), outline=LINE, width=6)
        d.rectangle((x1 - 90, (y0 + y1) / 2 - 14, x1 - 40, (y0 + y1) / 2 + 14), fill=(150, 150, 156, 255), outline=LINE, width=3)
        d.rectangle((x0 + 30, y0 + 60, x1 - 30, y0 + 64), fill=(170, 160, 136, 255))
        d.text(((x0 + x1) / 2, y0 + 300), "  ", font=font("Bold", 30), fill=(0, 0, 0, 255))
        d.rectangle((0, BA_GROUND - 250, W, H), fill=(60, 60, 64, 255))                                # chão xadrez
        for i, y in enumerate(range(BA_GROUND - 250, H, 90)):
            for j, x in enumerate(range(0, W, 90)):
                if (i + j) % 2 == 0:
                    d.rectangle((x, y, x + 90, y + 90), fill=(210, 210, 206, 255))
        d.rectangle((0, BA_GROUND - 270, W, BA_GROUND - 250), fill=(70, 130, 110, 255))                  # rodapé
        d.ellipse((620, 1900, 760, 1940), fill=(170, 190, 200, 200))                                    # poça d'água
    c.draw(f)
    c.glow(600, 200, 520, (220, 255, 230), 0.25)
    c.tint((0.86, 0.94, 0.9))
    c.grain(6, 25)
    c.vignette(0.55)
    c.save("banheiro")


def cabine():
    """close dentro da cabine aberta: vaso sanitário com a válvula de descarga na parede"""
    c = Canvas([(0, (190, 200, 190)), (H, (140, 150, 140))])

    def f(d):
        _azulejos(d, (0, 0, W, 1700), (214, 220, 212), (176, 186, 176), 96)
        d.rectangle((0, 1250, W, 1310), fill=(70, 130, 110, 255))
        d.rectangle((0, 1700, W, H), fill=(60, 60, 64, 255))
        for i, y in enumerate(range(1700, H, 120)):
            for j, x in enumerate(range(0, W, 120)):
                if (i + j) % 2 == 0:
                    d.rectangle((x, y, x + 120, y + 120), fill=(210, 210, 206, 255))
        d.rectangle((0, 0, 70, H), fill=(180, 170, 150, 255), outline=LINE, width=6)                     # divisórias
        d.rectangle((W - 70, 0, W, H), fill=(180, 170, 150, 255), outline=LINE, width=6)
        # válvula de descarga (botão redondo cromado na parede) e cano
        d.rectangle((640, 700, 680, 1300), fill=(170, 170, 176, 255), outline=LINE, width=4)
        d.ellipse((560, 760, 760, 960), fill=(196, 196, 204, 255), outline=LINE, width=8)
        d.ellipse((610, 810, 710, 910), fill=(220, 220, 226, 255), outline=LINE, width=6)
        # vaso
        cx, cy = BA_VASO
        d.rounded_rectangle((cx + 60, 1300, cx + 360, 1420), 20, fill=(240, 240, 236, 255), outline=LINE, width=6)  # base de trás
        d.polygon([(cx + 80, 1600), (cx + 340, 1600), (cx + 300, 1960), (cx + 120, 1960)], fill=(236, 236, 232, 255), outline=LINE)
        d.ellipse((cx - 40, 1380, cx + 460, 1640), fill=(246, 246, 242, 255), outline=LINE, width=8)   # assento
        d.ellipse((cx + 20, 1420, cx + 400, 1600), fill=(120, 160, 170, 255), outline=LINE, width=6)    # água (o redemoinho é no render)
        d.rectangle((40, 900, 200, 1060), fill=(236, 236, 232, 255), outline=LINE, width=5)              # porta-papel
        d.ellipse((70, 950, 170, 1050), fill=(250, 250, 250, 255), outline=LINE, width=4)
    c.draw(f)
    c.glow(640, 300, 600, (220, 255, 230), 0.2)
    c.tint((0.82, 0.9, 0.86))
    c.grain(6, 27)
    c.vignette(0.55)
    c.save("cabine")


def _arvore(d, cx, base, alt, cor=(18, 30, 30)):
    d.rectangle((cx - alt * 0.04, base - alt * 0.45, cx + alt * 0.04, base), fill=(90, 64, 44, 255), outline=LINE, width=4)
    for k, (dx, dy, r) in enumerate(((0, -0.7, 0.3), (-0.2, -0.55, 0.22), (0.2, -0.55, 0.22), (0, -0.92, 0.2))):
        d.ellipse((cx + dx * alt - r * alt, base + dy * alt - r * alt, cx + dx * alt + r * alt, base + dy * alt + r * alt),
                  fill=tuple(v + k * 6 for v in cor) + (255,), outline=LINE, width=4)


def folha_conferencia():
    nomes = [n for n in ("lareira", "patio", "banheiro", "cabine") if os.path.exists(os.path.join(OUT, n + ".png"))]
    sheet = Image.new("RGB", (432 * len(nomes), 768), (0, 0, 0))
    for k, n in enumerate(nomes):
        sheet.paste(Image.open(os.path.join(OUT, n + ".png")).convert("RGB").resize((432, 768)), (432 * k, 0))
    sheet.save(os.path.join(HERE, "build", "_bgs.jpg"), quality=85)


if __name__ == "__main__":
    import sys
    so = sys.argv[1:]
    for fn in (lareira, patio, banheiro, cabine):
        if not so or fn.__name__ in so:
            fn()
    folha_conferencia()
