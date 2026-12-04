# -*- coding: utf-8 -*-
"""Cenários do Short "O Chupa-Cabra" (1997, sítio do avô), desenhados 100% em código, em PÉ.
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

# ------------------------------------------------------------------ pontos usados pelo render (ep7.py)
# terreiro do sítio, à noite: casa de reboco à esquerda, galinheiro à direita, chão de terra na frente
TE_CHAO = 1560                          # onde a parede da casa encontra o chão (varanda)
TE_PORTA = (430, 1060, 640, 1560)       # porta da casa (aberta, luz amarela de dentro)
TE_GROUND = 1800                        # linha dos pés de quem está no terreiro (primeiro plano)
TE_GALINHA = (660, 1730)                # galinha caída no chão
# curral à noite (e de madrugada): telhado de telha no alto, esteios, cerca, feno, caixote, lampião
CU_CUMEEIRA = 330                       # topo do telhado (onde a coisa fica agachada)
CU_BICHO = (820, 560)                   # onde a coisa aparece no telhado
CU_LAMP = (760, 1190)                   # lampião pendurado no esteio
CU_CAIXOTE = (400, 1850)                # caixote: centro x, topo (o avô senta aqui)
CU_GROUND = 2120                        # chão do curral (pés)
CU_CABRA = (720, 2020)                  # cabra caída (de manhã)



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


def _ceu_noite(c, ate, seed=7):
    """estrelas + lua cheia com halo"""
    rng = np.random.default_rng(seed)

    def f(d):
        for _ in range(140):
            x, y = rng.integers(0, W), rng.integers(0, ate)
            r = rng.choice([1, 1, 2, 3])
            d.ellipse((x - r, y - r, x + r, y + r), fill=(220, 226, 255, int(rng.integers(90, 230))))
    c.draw(f)
    c.glow(1010, 330, 170, (120, 140, 200), 0.55)
    c.draw(lambda d: d.ellipse((930, 250, 1090, 410), fill=(232, 234, 214, 255)))
    c.draw(lambda d: [d.ellipse((960 + a, 290 + b, 960 + a + r, 290 + b + r), fill=(206, 208, 190, 255))
                      for a, b, r in ((20, 20, 34), (80, 60, 22), (40, 80, 18))])


def _morros(c, y, cor, seed):
    rng = np.random.default_rng(seed)
    xs = np.linspace(-50, W + 50, 9)
    ys = y + rng.normal(0, 40, len(xs))
    pts = [(float(x), float(yy)) for x, yy in zip(xs, ys)] + [(W + 50, H), (-50, H)]
    c.draw(lambda d: d.polygon(pts, fill=cor + (255,)))


def _arvore(d, cx, base, alt, cor=(18, 30, 30)):
    d.rectangle((cx - alt * 0.04, base - alt * 0.45, cx + alt * 0.04, base), fill=(30, 24, 22, 255))
    for k, (dx, dy, r) in enumerate(((0, -0.7, 0.3), (-0.2, -0.55, 0.22), (0.2, -0.55, 0.22), (0, -0.92, 0.2))):
        d.ellipse((cx + dx * alt - r * alt, base + dy * alt - r * alt, cx + dx * alt + r * alt, base + dy * alt + r * alt),
                  fill=tuple(v + k * 3 for v in cor) + (255,))


def _bananeira(d, cx, base, alt):
    d.rectangle((cx - 16, base - alt * 0.6, cx + 16, base), fill=(40, 52, 34, 255), outline=LINE, width=4)
    for k in range(6):
        ang = math.radians(-160 + k * 28)
        tx, ty = cx + math.cos(ang) * alt * 0.5, base - alt * 0.6 + math.sin(ang) * alt * 0.35
        d.polygon([(cx, base - alt * 0.6), (tx - 20, ty - 30), (tx + 20, ty + 30)], fill=(34, 60 + k * 4, 38, 255), outline=(16, 26, 18, 255))


def terreiro():
    c = Canvas([(0, (8, 12, 34)), (900, (22, 30, 62)), (1200, (30, 34, 56))])
    _ceu_noite(c, 900)
    _morros(c, 1010, (14, 20, 34), 3)
    c.draw(lambda d: [_arvore(d, x, 1180, a) for x, a in ((760, 380), (1180, 460), (930, 300))])

    def chao(d):
        d.rectangle((0, TE_CHAO - 20, W, H), fill=(58, 46, 40, 255))
        rng = np.random.default_rng(5)
        for _ in range(260):
            x, y = rng.integers(0, W), rng.integers(TE_CHAO, H)
            r = rng.integers(3, 10)
            d.ellipse((x - r, y - r * 0.5, x + r, y + r * 0.5), fill=(74, 62, 54, 255) if rng.random() < 0.5 else (44, 36, 32, 255))
        for k in range(12):                                     # tufos de mato
            x, y = rng.integers(0, W), rng.integers(TE_CHAO + 80, H)
            for j in range(5):
                d.line((x, y, x + (j - 2) * 9, y - 26 - j % 2 * 12), fill=(48, 70, 44, 255), width=4)
    c.draw(chao)

    def galinheiro(d):
        x0, y0, x1, y1 = 880, 1290, 1290, 1600
        d.rectangle((x0, y0, x1, y1), fill=(54, 40, 30, 255), outline=LINE, width=6)
        d.rectangle((x0 + 30, y0 + 60, x1 - 30, y1 - 20), fill=(20, 16, 14, 255))
        for x in range(x0 + 30, x1 - 20, 34):
            d.line((x, y0 + 60, x + 20, y1 - 20), fill=(110, 110, 104, 255), width=2)
            d.line((x + 20, y0 + 60, x, y1 - 20), fill=(110, 110, 104, 255), width=2)
        d.polygon([(x0 - 40, y0 + 10), (x1 + 40, y0 + 10), (x1 - 10, y0 - 90), (x0 + 10, y0 - 90)], fill=(110, 54, 38, 255), outline=LINE)
        for x in range(x0 - 20, x1 + 30, 40):
            d.line((x, y0 + 6, x + 22, y0 - 86), fill=(80, 38, 28, 255), width=3)
        d.rectangle((x0 + 150, y1 - 140, x0 + 250, y1 - 20), fill=(70, 52, 38, 255), outline=LINE, width=4)  # portinhola aberta
    c.draw(galinheiro)

    def cerca(d):
        for x in range(760, 900, 34):
            d.rectangle((x, 1420, x + 18, 1610), fill=(120, 104, 70, 255), outline=LINE, width=3)
        d.line((740, 1470, 900, 1470), fill=(100, 86, 58, 255), width=10)
        d.line((740, 1550, 900, 1550), fill=(100, 86, 58, 255), width=10)
    c.draw(cerca)

    def casa(d):
        d.polygon([(-40, 1000), (840, 1000), (700, 720), (-40, 720)], fill=(120, 58, 40, 255), outline=LINE)
        for k in range(14):                                     # fileiras de telha
            y = 730 + k * 20
            xr = 700 + (y - 720) / 280 * 140
            d.line((-40, y, xr, y), fill=(90, 42, 30, 255), width=4)
        for x in range(-20, 840, 46):
            d.arc((x, 990, x + 46, 1030), 0, 180, fill=(96, 44, 30, 255), width=8)
        d.rectangle((0, 1000, 800, TE_CHAO), fill=(176, 170, 156, 255), outline=LINE, width=6)
        d.rectangle((0, TE_CHAO - 90, 800, TE_CHAO), fill=(120, 96, 80, 255))     # barra de barro
        x0, y0, x1, y1 = TE_PORTA
        d.rectangle((x0, y0, x1, y1), fill=(255, 196, 110, 255), outline=LINE, width=6)
        d.polygon([(x1, y0), (x1 + 70, y0 + 30), (x1 + 70, y1 + 20), (x1, y1)], fill=(96, 64, 42, 255), outline=LINE)  # folha aberta
        d.rectangle((x0 + 40, y0 + 120, x0 + 120, y1), fill=(240, 170, 90, 255))   # luz do corredor
        d.rectangle((110, 1110, 330, 1330), fill=(255, 200, 120, 255), outline=LINE, width=8)
        d.line((220, 1110, 220, 1330), fill=LINE, width=6)
        d.line((110, 1220, 330, 1220), fill=LINE, width=6)
        d.rectangle((90, 1100, 120, 1340), fill=(70, 96, 70, 255), outline=LINE, width=4)
        d.rectangle((320, 1100, 350, 1340), fill=(70, 96, 70, 255), outline=LINE, width=4)
        d.rectangle((40, 1360, 400, 1380), fill=(96, 70, 50, 255))              # banco da varanda
        d.rectangle((60, 1380, 80, 1450), fill=(70, 50, 36, 255))
        d.rectangle((370, 1380, 390, 1450), fill=(70, 50, 36, 255))
        d.ellipse((690, 1450, 760, 1520), fill=(120, 110, 100, 255), outline=LINE, width=4)  # balde
        d.rectangle((700, 1300, 770, 1560), fill=(86, 66, 46, 255), outline=LINE, width=4)   # pilão de madeira
    c.draw(casa)
    c.glow(220, 1220, 180, (255, 170, 80), 0.5)
    c.glow(535, 1330, 200, (255, 170, 80), 0.45)
    c.glow(560, 1700, 260, (255, 150, 70), 0.18)
    c.draw(lambda d: _bananeira(d, 1180, 1700, 520))
    c.tint((0.62, 0.7, 0.95))
    c.grain(5, 11)
    c.vignette(0.5)
    c.save("terreiro")


def _curral(dia):
    if dia:
        c = Canvas([(0, (240, 170, 120)), (300, (220, 150, 120)), (1200, (150, 120, 110))])
    else:
        c = Canvas([(0, (8, 12, 34)), (300, (16, 22, 48)), (1200, (26, 24, 30))])
        _ceu_noite(c, 300, seed=9)

    def fundo(d):
        d.rectangle((0, 720, W, CU_GROUND - 260), fill=(40, 34, 30, 255))
        for x in range(0, W, 120):
            d.rectangle((x + 6, 1100, x + 110, CU_GROUND - 200), fill=(92, 70, 50, 255), outline=LINE, width=4)
        d.rectangle((0, 1250, W, 1290), fill=(110, 84, 58, 255), outline=LINE, width=4)
        d.rectangle((0, 1560, W, 1600), fill=(110, 84, 58, 255), outline=LINE, width=4)
    c.draw(fundo)

    def chao(d):
        d.rectangle((0, CU_GROUND - 210, W, H), fill=(92, 74, 50, 255))
        rng = np.random.default_rng(4)
        for _ in range(420):
            x, y = rng.integers(0, W), rng.integers(CU_GROUND - 200, H)
            a = rng.uniform(-0.6, 0.6)
            L = rng.integers(14, 40)
            d.line((x, y, x + L * math.cos(a), y + L * math.sin(a)), fill=(196, 166, 92, 255) if rng.random() < 0.6 else (150, 120, 70, 255), width=3)
    c.draw(chao)

    def coisas(d):
        for x0, y0 in ((830, 1720), (1040, 1720), (930, 1560)):
            d.rounded_rectangle((x0, y0, x0 + 230, y0 + 170), 18, fill=(206, 172, 90, 255), outline=LINE, width=5)
            for k in range(6):
                d.line((x0 + 20 + k * 36, y0 + 20, x0 + 30 + k * 36, y0 + 150), fill=(170, 136, 64, 255), width=3)
            d.line((x0, y0 + 60, x0 + 230, y0 + 60), fill=(120, 80, 40, 255), width=4)
            d.line((x0, y0 + 120, x0 + 230, y0 + 120), fill=(120, 80, 40, 255), width=4)
        d.polygon([(40, 1700), (330, 1700), (300, 1790), (70, 1790)], fill=(110, 82, 56, 255), outline=LINE)  # cocho
        d.rectangle((60, 1790, 90, 1880), fill=(80, 60, 40, 255))
        d.rectangle((280, 1790, 310, 1880), fill=(80, 60, 40, 255))
        cx, top = CU_CAIXOTE                                   # caixote de madeira
        d.rectangle((cx - 150, top, cx + 150, top + 230), fill=(150, 112, 70, 255), outline=LINE, width=6)
        for k in range(1, 4):
            d.line((cx - 150, top + k * 57, cx + 150, top + k * 57), fill=(110, 80, 50, 255), width=4)
        d.line((cx - 150, top, cx + 150, top + 230), fill=(120, 88, 56, 255), width=6)
    c.draw(coisas)

    def esteios(d):
        for x in (130, 700, 1210):
            d.rectangle((x - 30, 660, x + 30, CU_GROUND - 150), fill=(110, 80, 52, 255), outline=LINE, width=6)
            for k in range(5):
                d.line((x - 18 + k * 9, 700, x - 22 + k * 10, CU_GROUND - 170), fill=(90, 64, 42, 255), width=2)
        d.rectangle((0, 660, W, 720), fill=(96, 70, 46, 255), outline=LINE, width=6)                 # viga
        lx, ly = CU_LAMP                                                                          # lampião no prego
        d.line((lx, 720, lx, ly - 60), fill=(40, 34, 30, 255), width=4)
        d.rectangle((lx - 34, ly - 60, lx + 34, ly - 40), fill=(60, 56, 50, 255), outline=LINE, width=3)
        d.ellipse((lx - 40, ly - 50, lx + 40, ly + 50), fill=(255, 220, 140, 255) if not dia else (190, 170, 130, 255), outline=LINE, width=5)
        d.rectangle((lx - 44, ly + 40, lx + 44, ly + 64), fill=(60, 56, 50, 255), outline=LINE, width=3)
    c.draw(esteios)

    def telhado(d):
        d.polygon([(-40, 700), (W + 40, 700), (W + 40, CU_CUMEEIRA + 40), (-40, CU_CUMEEIRA + 40)], fill=(120, 56, 38, 255), outline=LINE)
        for y in range(CU_CUMEEIRA + 60, 700, 34):
            d.line((-40, y, W + 40, y), fill=(92, 40, 28, 255), width=5)
        for x in range(-30, W + 40, 52):
            for y in range(CU_CUMEEIRA + 60, 700, 68):
                d.arc((x + (y // 68) % 2 * 26, y, x + 52 + (y // 68) % 2 * 26, y + 34), 0, 180, fill=(140, 66, 44, 255), width=4)
        d.rectangle((-40, CU_CUMEEIRA, W + 40, CU_CUMEEIRA + 46), fill=(100, 46, 32, 255), outline=LINE, width=5)   # cumeeira
        for x in range(-30, W + 40, 60):
            d.chord((x, CU_CUMEEIRA - 14, x + 60, CU_CUMEEIRA + 30), 180, 360, fill=(130, 60, 40, 255), outline=LINE, width=3)
        d.rectangle((-40, 690, W + 40, 712), fill=(70, 34, 24, 255))
    c.draw(telhado)
    if dia:
        c.glow(650, 1200, 900, (255, 190, 140), 0.12)
        c.tint((1.0, 0.92, 0.88))
    else:
        c.glow(CU_LAMP[0], CU_LAMP[1], 420, (255, 170, 80), 0.42)
        c.glow(CU_LAMP[0], CU_LAMP[1], 120, (255, 200, 120), 0.5)
        c.tint((0.6, 0.66, 0.9))
    c.grain(5, 13)
    c.vignette(0.5)
    c.save("curral_dia" if dia else "curral")


def curral():
    _curral(False)


def curral_dia():
    _curral(True)



# ================================================================== SALA DA CASA DO SÍTIO (o esconderijo atrás do sofá)
SS_PORTA = (840, 760, 1140, 1500)       # porta da frente, na parede do fundo (por dentro)
SS_PISO = 1500
SS_SOFA = (120, 1180, 1560, 1700, 1980)  # sofá de frente: x0, x1, topo do encosto, assento, base


def sala_sitio():
    c = Canvas([(0, (60, 44, 34)), (1500, (84, 64, 48))])
    def parede(d):
        d.rectangle((0, 0, W, SS_PISO), fill=(196, 178, 146, 255))               # reboco caiado
        d.rectangle((0, SS_PISO - 140, W, SS_PISO), fill=(150, 110, 80, 255))    # barrado
        d.line((0, SS_PISO - 140, W, SS_PISO - 140), fill=LINE, width=5)
        for x in range(-40, W, 150):                                             # caibros do forro
            d.rectangle((x, 0, x + 40, 170), fill=(98, 70, 46, 255), outline=LINE, width=4)
        d.rectangle((0, 160, W, 200), fill=(110, 78, 50, 255), outline=LINE, width=5)
        # chão de cimento vermelho (vermelhão) com rejunte
        d.rectangle((0, SS_PISO, W, H), fill=(150, 56, 46, 255))
        for k in range(1, 9):
            y = SS_PISO + k * k * 11
            d.line((0, y, W, y), fill=(120, 44, 36, 255), width=3)
        # porta da frente (fechada, tábuas, tramela)
        x0, y0, x1, y1 = SS_PORTA
        d.rectangle((x0 - 26, y0 - 26, x1 + 26, y1), fill=(110, 80, 52, 255), outline=LINE, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(120, 86, 56, 255), outline=LINE, width=6)
        for x in range(x0 + 60, x1, 60):
            d.line((x, y0, x, y1), fill=(90, 62, 40, 255), width=5)
        for y in (y0 + 120, y1 - 140):
            d.rectangle((x0 + 10, y - 20, x1 - 10, y + 20), fill=(100, 70, 46, 255), outline=LINE, width=4)
        d.line((x0 + 20, y1 - 140, x1 - 20, y0 + 120), fill=(100, 70, 46, 255), width=26)
        d.rectangle((x0 - 40, y0 + 380, x1 + 40, y0 + 420), fill=(80, 56, 36, 255), outline=LINE, width=5)   # tranca de madeira
        d.ellipse((x0 + 20, y0 + 470, x0 + 50, y0 + 500), fill=(60, 56, 50, 255), outline=LINE, width=3)    # trinco
        # janela com tramela (fechada)
        d.rectangle((230, 720, 560, 1080), fill=(110, 80, 52, 255), outline=LINE, width=6)
        d.rectangle((250, 740, 390, 1060), fill=(130, 96, 62, 255), outline=LINE, width=4)
        d.rectangle((400, 740, 540, 1060), fill=(130, 96, 62, 255), outline=LINE, width=4)
        d.rectangle((210, 1080, 580, 1110), fill=(150, 130, 100, 255), outline=LINE, width=4)
        # quadro do santo, calendário, rádio na prateleira, relógio
        d.rectangle((640, 420, 800, 620), fill=(170, 130, 60, 255), outline=LINE, width=5)
        d.rectangle((656, 436, 784, 604), fill=(70, 50, 80, 255))
        d.ellipse((690, 450, 750, 510), fill=(240, 210, 120, 255))
        d.polygon([(720, 500), (680, 600), (760, 600)], fill=(150, 40, 40, 255))
        d.rectangle((300, 400, 470, 600), fill=(240, 236, 224, 255), outline=LINE, width=4)
        d.rectangle((300, 400, 470, 450), fill=(200, 40, 40, 255))
        for k in range(4):
            for j in range(5):
                d.rectangle((312 + j * 31, 466 + k * 31, 334 + j * 31, 486 + k * 31), outline=(140, 130, 120, 255), width=2)
        d.rectangle((1160, 560, 1296, 580), fill=(110, 78, 50, 255), outline=LINE, width=3)
        d.rounded_rectangle((1180, 470, 1290, 560), 12, fill=(150, 90, 60, 255), outline=LINE, width=4)
        d.ellipse((1196, 490, 1236, 530), fill=(60, 50, 40, 255))
        d.ellipse((60, 380, 200, 520), fill=(230, 220, 190, 255), outline=LINE, width=6)
        d.line((130, 450, 130, 400), fill=LINE, width=5)
        d.line((130, 450, 168, 462), fill=LINE, width=5)
        # mesinha com o filtro de barro e o lampião
        d.rectangle((40, 1240, 300, 1270), fill=(120, 84, 54, 255), outline=LINE, width=4)
        for x in (60, 270):
            d.rectangle((x, 1270, x + 20, SS_PISO + 10), fill=(100, 70, 46, 255))
        d.rounded_rectangle((90, 1060, 200, 1240), 30, fill=(186, 104, 66, 255), outline=LINE, width=5)
        d.ellipse((96, 1040, 194, 1090), fill=(196, 114, 74, 255), outline=LINE, width=4)
        d.rectangle((200, 1180, 222, 1196), fill=(170, 170, 170, 255))
        d.ellipse((220, 1140, 290, 1240), fill=(255, 220, 140, 255), outline=LINE, width=4)
    c.draw(parede)
    c.glow(255, 1190, 260, (255, 170, 80), 0.55)
    c.glow(990, 1500, 160, (255, 190, 110), 0.12, ry=40)                         # fresta de luz embaixo da porta
    c.tint((0.62, 0.62, 0.78))
    c.grain(5, 17)
    c.vignette(0.55)
    c.save("sala_sitio")
    # sofá de frente (camada por cima dos atores escondidos atrás dele)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, x1, top, seat, base = SS_SOFA
    d.rounded_rectangle((x0, top, x1, seat + 40), 60, fill=(120, 74, 52, 255), outline=LINE, width=8)            # encosto
    for k in range(3):
        cx = x0 + 60 + k * (x1 - x0 - 120) / 3
        d.rounded_rectangle((cx + 10, top + 40, cx + (x1 - x0 - 120) / 3 - 10, seat + 10), 40, fill=(134, 84, 60, 255), outline=LINE, width=5)
        for j in range(3):
            fx_ = cx + 60 + j * 90
            d.ellipse((fx_, top + 90 + j * 30, fx_ + 46, top + 136 + j * 30), fill=(170, 120, 70, 255))               # florzinhas do tecido
    d.rounded_rectangle((x0 - 40, top + 120, x0 + 90, base), 40, fill=(110, 66, 46, 255), outline=LINE, width=8)    # braços
    d.rounded_rectangle((x1 - 90, top + 120, x1 + 40, base), 40, fill=(110, 66, 46, 255), outline=LINE, width=8)
    d.rounded_rectangle((x0 + 60, seat, x1 - 60, base), 30, fill=(126, 78, 56, 255), outline=LINE, width=8)       # assento
    d.line((x0 + 60 + (x1 - x0 - 120) / 2, seat + 10, x0 + 60 + (x1 - x0 - 120) / 2, base - 10), fill=LINE, width=5)
    for x in (x0 + 20, x1 - 40):
        d.rectangle((x, base, x + 30, base + 50), fill=(70, 46, 30, 255))
    arr = np.asarray(lay, np.float32)
    arr[..., :3] *= np.array([0.62, 0.62, 0.78], np.float32)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "ss_sofa.png"))
    print("ok sala_sitio + ss_sofa")

def folha_conferencia():
    nomes = [n for n in ("terreiro", "curral", "curral_dia", "sala_sitio") if os.path.exists(os.path.join(OUT, n + ".png"))]
    sheet = Image.new("RGB", (432 * len(nomes), 768), (0, 0, 0))
    for k, n in enumerate(nomes):
        sheet.paste(Image.open(os.path.join(OUT, n + ".png")).convert("RGB").resize((432, 768)), (432 * k, 0))
    sheet.save(os.path.join(HERE, "build", "_bgs.jpg"), quality=85)


if __name__ == "__main__":
    import sys
    so = sys.argv[1:]
    for fn in (terreiro, curral, curral_dia, sala_sitio):
        if not so or fn.__name__ in so:
            fn()
    folha_conferencia()
