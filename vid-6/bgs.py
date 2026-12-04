# -*- coding: utf-8 -*-
"""Cenários do ep. 6 (O Monitor), desenhados 100% em código, em 16:9.
Mundo da câmera: 2304x1296 (a tela final é 1920x1080). Saída: bg/*.png
Base (Canvas, _quadro, _planta) copiada do ep. 5.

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
W, H = 2304, 1296
LINE = (16, 12, 12)
MADEIRA, MADEIRA_ESC = (132, 92, 60), (96, 64, 42)

# ------------------------------------------------------------------ pontos usados pelo render (ep6.py)
# sala de vigilância (de frente pros monitores; o Thomas senta DE COSTAS pra câmera)
SV_PISO = 905                          # onde a parede encontra o chão
SV_MESA = (330, 1930, 770, 830, 868)   # mesa: x0, x1, fundo do tampo, frente do tampo, borda de baixo
MON_L = (540, 290, 1080, 620)          # tela do monitor da esquerda (a câmera do quarto)
MON_R = (1180, 290, 1720, 620)         # tela do monitor da direita (terminal)
BOTOES = (1770, 700, 1920, 790)        # caixa de metal com os dois botões
BOT_VERM = (1808, 735)                 # centro do botão vermelho
BOT_VERDE = (1882, 735)                # centro do botão verde
CAM_TETO = (2150, 150)                 # câmera no canto do teto (o LED vermelho fica aqui)
SV_SEAT = (1130, 1040)                 # assento da cadeira (quadril de quem senta)
SV_GROUND = 1240
# quarto da Rachel visto pela câmera (alto, no canto)
QR_PISO = 470                          # base da parede do fundo
QR_SOFA = (1220, 1960, 420, 560, 640)  # sofá: x0, x1, topo do encosto, assento, base
QR_CAVALETE = (1130, 900)              # pés do cavalete (centro)
QR_PORTA = (960, 150, 1110, 470)       # porta do quarto (parede do fundo)
# loja de instrumentos
LJ_GROUND = 1180
LJ_BALCAO = (620, 1660, 830, 870)      # balcão: x0, x1, tampo, frente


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


def _cadeira_escritorio(d, cx, seat, k=1.0, so_encosto=False):
    """cadeira giratória preta vista de trás: encosto, assento, coluna e rodinhas"""
    if not so_encosto:
        d.rectangle((cx - 12 * k, seat + 30 * k, cx + 12 * k, seat + 140 * k), fill=(50, 50, 56, 255), outline=LINE, width=4)
        for dx in (-120, -40, 40, 120):
            d.line((cx, seat + 140 * k, cx + dx * k, seat + 180 * k), fill=(50, 50, 56, 255), width=int(14 * k))
            d.ellipse((cx + dx * k - 16 * k, seat + 172 * k, cx + dx * k + 16 * k, seat + 204 * k), fill=(20, 20, 24, 255))
        d.rounded_rectangle((cx - 150 * k, seat - 10 * k, cx + 150 * k, seat + 34 * k), int(18 * k), fill=(36, 36, 42, 255), outline=LINE, width=6)
    d.rounded_rectangle((cx - 128 * k, seat - 190 * k, cx + 128 * k, seat + 10 * k), int(34 * k), fill=(30, 30, 36, 255), outline=LINE, width=6)
    d.rounded_rectangle((cx - 100 * k, seat - 165 * k, cx + 100 * k, seat - 20 * k), int(26 * k), outline=(52, 52, 60, 255), width=5)


# ================================================================== SALA DE VIGILÂNCIA
def _sala_vig(ligada, nome):
    c = Canvas([(0, (46, 52, 60)), (SV_PISO, (36, 40, 48)), (SV_PISO + 1, (40, 40, 44)), (H, (24, 24, 28))])
    c.a *= (0.9 + 0.2 * snoise(W, H, 50, 61))[..., None]                         # concreto pintado, manchado

    def parede(d):
        for y in range(120, SV_PISO, 130):                                       # blocos de concreto
            off = 0 if (y // 130) % 2 else 110
            d.line((0, y, W, y), fill=(40, 46, 54, 255), width=3)
            for x in range(-off, W, 220):
                d.line((x, y, x, y + 130), fill=(40, 46, 54, 255), width=3)
        d.rectangle((0, SV_PISO - 26, W, SV_PISO), fill=(30, 32, 36, 255))      # rodapé
        for k in range(-14, 15):                                                 # piso vinílico
            d.line((W / 2 + k * 120, SV_PISO, W / 2 + k * 260, H), fill=(34, 34, 38, 255), width=3)
        for y in (960, 1040, 1150, 1280):
            d.line((0, y, W, y), fill=(34, 34, 38, 255), width=3)
        d.rectangle((0, 64, W, 84), fill=(58, 62, 70, 255), outline=LINE, width=3)   # eletrocalha no alto
        d.rectangle((1260, 0, 1290, 64), fill=(58, 62, 70, 255), outline=LINE, width=3)
        # porta do vestiário (esquerda) com visor e placa
        d.rectangle((40, 200, 300, SV_PISO), fill=(70, 76, 86, 255), outline=LINE, width=8)
        d.rectangle((110, 290, 230, 400), fill=(20, 24, 30, 255), outline=LINE, width=6)
        d.line((110, 345, 230, 345), fill=(40, 44, 50, 255), width=3)
        d.rectangle((250, 560, 280, 600), fill=(170, 176, 184, 255), outline=LINE, width=3)
        d.rectangle((70, 150, 270, 190), fill=(20, 120, 70, 255), outline=LINE, width=3)
        d.text((170, 170), "VESTIÁRIO", font=font("Bold", 24), fill=(220, 250, 230, 255), anchor="mm")
        # extintor
        d.rounded_rectangle((322, 700, 362, 820), 14, fill=(200, 36, 32, 255), outline=LINE, width=4)
        d.rectangle((330, 680, 354, 702), fill=(40, 40, 44, 255))
        d.line((354, 690, 380, 720), fill=LINE, width=5)
        d.rectangle((310, 600, 376, 660), fill=(200, 36, 32, 255), outline=LINE, width=3)
        # grade de ventilação
        d.rectangle((1360, 120, 1560, 200), fill=(56, 60, 66, 255), outline=LINE, width=4)
        for k in range(7):
            d.line((1372, 132 + k * 10, 1548, 132 + k * 10), fill=(30, 32, 36, 255), width=4)
        # aviso na parede: NADA ENTRA. NADA SAI.
        d.rectangle((1960, 250, 2240, 470), fill=(236, 232, 214, 255), outline=LINE, width=5)
        d.rectangle((1960, 250, 2240, 300), fill=(220, 180, 30, 255), outline=LINE, width=5)
        d.text((2100, 276), "ATENÇÃO", font=font("Black", 32), fill=LINE + (255,), anchor="mm")
        d.text((2100, 350), "NADA ENTRA.", font=font("ExtraBold", 36), fill=(30, 30, 34, 255), anchor="mm")
        d.text((2100, 410), "NADA SAI.", font=font("ExtraBold", 36), fill=(180, 30, 30, 255), anchor="mm")
        # bebedouro de galão
        d.rectangle((2010, 700, 2150, 1080), fill=(212, 216, 220, 255), outline=LINE, width=6)
        d.rectangle((2030, 780, 2130, 840), fill=(60, 64, 70, 255), outline=LINE, width=4)
        d.rectangle((2060, 800, 2074, 830), fill=(70, 150, 230, 255))
        d.rectangle((2088, 800, 2102, 830), fill=(220, 60, 50, 255))
        d.rounded_rectangle((2020, 520, 2140, 700), 40, fill=(130, 190, 230, 200), outline=LINE, width=5)
        d.rectangle((2060, 500, 2100, 524), fill=(60, 110, 190, 255), outline=LINE, width=3)
        d.line((2040, 580, 2120, 580), fill=(170, 220, 250, 255), width=4)
        for k in range(4):                                                         # copinhos
            d.polygon([(2160 + k * 4, 700 - k * 26), (2196 + k * 4, 700 - k * 26), (2190 + k * 4, 676 - k * 26), (2166 + k * 4, 676 - k * 26)],
                      fill=(240, 240, 236, 255), outline=LINE)
        d.rectangle((2150, 700, 2210, 712), fill=(90, 94, 100, 255))
        # lixeira
        d.polygon([(1960, 1010), (2040, 1010), (2030, 1130), (1970, 1130)], fill=(50, 54, 60, 255), outline=LINE)
        # câmera no canto do teto (dome, braço preso na parede)
        cx, cy = CAM_TETO
        d.rectangle((cx + 60, cy - 70, cx + 140, cy - 40), fill=(220, 222, 226, 255), outline=LINE, width=4)
        d.line((cx + 70, cy - 55, cx + 10, cy - 20), fill=(200, 202, 206, 255), width=16)
        d.rounded_rectangle((cx - 90, cy - 40, cx + 30, cy + 20), 20, fill=(226, 228, 232, 255), outline=LINE, width=5)
        d.ellipse((cx - 74, cy - 10, cx - 34, cy + 30), fill=(20, 22, 28, 255), outline=LINE, width=4)
        d.ellipse((cx - 64, cy, cx - 50, cy + 14), fill=(70, 90, 140, 255))
        d.ellipse((cx + 4, cy - 24, cx + 18, cy - 10), fill=(80, 20, 20, 255))  # LED (aceso no render)
        # luminária fluorescente
        d.rectangle((760, 96, 1500, 124), fill=(230, 240, 250, 255), outline=LINE, width=4)
    c.draw(parede)
    c.glow(1130, 120, 520, (150, 170, 190), 0.3, ry=110)
    c.glow(2100, 350, 200, (60, 60, 40), 0.15)
    mx0, mx1, top, frente, borda = SV_MESA

    def mesa(d):
        # monitores (moldura, base) e o que está nas telas
        for (x0, y0, x1, y1) in (MON_L, MON_R):
            d.rectangle((x0 - 26, y0 - 26, x1 + 26, y1 + 34), fill=(22, 22, 26, 255), outline=LINE, width=7)
            d.rectangle((x0, y0, x1, y1), fill=(8, 9, 11, 255))
            cxm = (x0 + x1) / 2
            d.rectangle((cxm - 22, y1 + 34, cxm + 22, top + 10), fill=(30, 30, 34, 255), outline=LINE, width=4)
            d.polygon([(cxm - 110, top + 22), (cxm + 110, top + 22), (cxm + 90, top + 2), (cxm - 90, top + 2)], fill=(34, 34, 40, 255), outline=LINE)
            d.ellipse((x1 + 4, y1 + 10, x1 + 14, y1 + 20), fill=(40, 200, 90, 255) if ligada else (60, 60, 60, 255))
            if not ligada:                                                       # reflexo na tela desligada
                d.polygon([(x0 + 30, y0 + 20), (x0 + 120, y0 + 20), (x0 + 40, y1 - 30), (x0 + 10, y1 - 30)], fill=(30, 34, 42, 255))
        # cabos descendo pra trás da mesa
        d.line((MON_L[2] + 10, MON_L[3] + 40, 1140, top + 6), fill=(18, 18, 20, 255), width=6)
        d.polygon([(mx0 + 40, top), (mx1 - 40, top), (mx1, frente), (mx0, frente)], fill=(150, 152, 156, 255), outline=LINE, width=6)  # tampo cinza
        d.rectangle((mx0, frente, mx1, borda), fill=(110, 112, 118, 255), outline=LINE, width=6)
        for xx in (mx0 + 30, mx1 - 70):
            d.rectangle((xx, borda, xx + 40, SV_GROUND - 30), fill=(80, 82, 88, 255), outline=LINE, width=5)
        d.rectangle((mx0 + 30, borda, mx0 + 330, 1110), fill=(96, 98, 104, 255), outline=LINE, width=5)   # gaveteiro
        for k in range(3):
            d.rectangle((mx0 + 50, borda + 20 + k * 80, mx0 + 310, borda + 86 + k * 80), outline=LINE, width=4)
            d.rectangle((mx0 + 160, borda + 46 + k * 80, mx0 + 200, borda + 56 + k * 80), fill=(190, 190, 196, 255))
        # teclado e mouse (no monitor da direita)
        d.polygon([(1270, top + 14), (1640, top + 14), (1652, top + 46), (1258, top + 46)], fill=(36, 36, 40, 255), outline=LINE)
        for k in range(3):
            d.line((1280, top + 22 + k * 8, 1630, top + 22 + k * 8), fill=(70, 70, 76, 255), width=3)
        d.ellipse((1680, top + 16, 1720, top + 48), fill=(36, 36, 40, 255), outline=LINE, width=3)
        # caixa de metal aparafusada na mesa com os dois botões
        bx0, by0, bx1, by1 = BOTOES
        d.polygon([(bx0 + 12, by0), (bx1 - 12, by0), (bx1, by1), (bx0, by1)], fill=(150, 156, 164, 255), outline=LINE, width=5)
        d.rectangle((bx0, by1, bx1, by1 + 26), fill=(110, 116, 124, 255), outline=LINE, width=5)
        for (px, py) in ((bx0 + 10, by1 + 8), (bx1 - 22, by1 + 8)):
            d.ellipse((px, py, px + 12, py + 12), fill=(200, 204, 210, 255), outline=LINE, width=2)
        for (cx, cy), cor in ((BOT_VERM, (210, 30, 30)), (BOT_VERDE, (30, 170, 70))):
            d.ellipse((cx - 30, cy - 18, cx + 30, cy + 22), fill=dark(cor, 0.55) + (255,), outline=LINE, width=4)
            d.ellipse((cx - 24, cy - 24, cx + 24, cy + 12), fill=cor + (255,), outline=LINE, width=4)
            d.ellipse((cx - 14, cy - 18, cx - 2, cy - 10), fill=(255, 255, 255, 140))
    c.draw(mesa)
    if ligada:
        for (x0, y0, x1, y1) in (MON_L, MON_R):
            c.glow((x0 + x1) / 2, (y0 + y1) / 2, 360, (70, 90, 110), 0.22, ry=260)
        c.glow(1130, 760, 520, (60, 80, 100), 0.18, ry=140)                      # luz das telas no tampo
    c.draw(lambda d: _cadeira_escritorio(d, SV_SEAT[0], SV_SEAT[1]))              # cadeira (o assento fica atrás de quem senta)
    c.grain(5, 17)
    c.vignette(0.5)
    c.save(nome)


def sala_vig():
    _sala_vig(True, "sala_vig")
    # encosto da cadeira por cima de quem está sentado de costas
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _cadeira_escritorio(ImageDraw.Draw(lay), SV_SEAT[0], SV_SEAT[1], so_encosto=True)
    lay.save(os.path.join(OUT, "sv_encosto.png"))
    print("ok camada sv_encosto")


def sala_modelo():
    _sala_vig(False, "sala_modelo")


# ================================================================== QUARTO DA RACHEL (visto pela câmera, do alto)
def quarto_rachel():
    c = Canvas([(0, (120, 108, 96)), (QR_PISO, (104, 94, 84)), (QR_PISO + 1, (128, 108, 88)), (H, (98, 82, 66))])
    bx0, bx1 = 260, 2044

    def corpo(d):
        d.polygon([(0, 0), (bx0, 50), (bx0, QR_PISO), (0, 820)], fill=(108, 98, 88, 255))         # parede esquerda
        d.polygon([(W, 0), (bx1, 50), (bx1, QR_PISO), (W, 820)], fill=(100, 90, 82, 255))         # parede direita
        d.rectangle((bx0, 0, bx1, 50), fill=(150, 142, 132, 255))                                  # teto
        d.polygon([(0, 820), (bx0, QR_PISO), (bx1, QR_PISO), (W, 820), (W, H), (0, H)], fill=(132, 110, 86, 255))   # piso de madeira
        for k in range(-16, 17):
            d.line((W / 2 + k * 110, QR_PISO, W / 2 + k * 200, H), fill=(112, 92, 72, 255), width=3)
        for x in range(bx0, bx1, 60):                                                               # papel de parede listrado
            d.line((x, 50, x, QR_PISO), fill=(112, 102, 92, 255), width=10)
        d.line((bx0, QR_PISO, bx1, QR_PISO), fill=(70, 60, 52, 255), width=10)                     # rodapé
        # porta do quarto (parede do fundo)
        x0, y0, x1, y1 = QR_PORTA
        d.rectangle((x0 - 12, y0 - 12, x1 + 12, y1), fill=(220, 214, 200, 255), outline=LINE, width=5)
        d.rectangle((x0, y0, x1, y1), fill=(176, 170, 160, 255), outline=LINE, width=5)
        d.rectangle((x1 - 34, (y0 + y1) / 2, x1 - 14, (y0 + y1) / 2 + 26), fill=(80, 80, 86, 255), outline=LINE, width=2)
        # TV no rack
        d.rectangle((530, 380, 830, QR_PISO + 10), fill=MADEIRA + (255,), outline=LINE, width=5)
        d.line((680, 380, 680, QR_PISO + 10), fill=LINE, width=3)
        d.rectangle((560, 210, 800, 370), fill=(14, 16, 20, 255), outline=LINE, width=8)
        d.rectangle((660, 370, 700, 384), fill=(30, 30, 34, 255))
        # quadros pendurados (pinturas antigas dela)
        _quadro(d, (300, 150, 470, 290), (110, 150, 120), moldura=(150, 120, 80),
                conteudo=lambda d_, a_, b_, c_, e_: d_.ellipse((a_ + 40, b_ + 30, c_ - 40, e_ - 20), fill=(230, 200, 120, 255)))
        _quadro(d, (1300, 140, 1520, 300), (90, 120, 170), moldura=(150, 120, 80),
                conteudo=lambda d_, a_, b_, c_, e_: d_.polygon([(a_, e_), ((a_ + c_) / 2, b_ + 30), (c_, e_)], fill=(70, 110, 80, 255)))
        _quadro(d, (1640, 170, 1800, 290), (190, 120, 110), moldura=(150, 120, 80))
        # abertura do banheiro na parede da direita (a câmera não vê lá dentro)
        d.polygon([(2120, 110), (2250, 60), (2250, 900), (2120, 760)], fill=(36, 32, 30, 255), outline=LINE)
        # sofá comprido no fundo
        sx0, sx1, st, ss, sb = QR_SOFA
        d.rounded_rectangle((sx0, st, sx1, ss + 10), 30, fill=(120, 60, 56, 255), outline=LINE, width=6)
        for k in range(3):
            xx = sx0 + 30 + k * (sx1 - sx0 - 60) / 3
            d.rounded_rectangle((xx, st + 20, xx + (sx1 - sx0 - 60) / 3 - 10, ss - 10), 18, fill=(138, 72, 66, 255), outline=(90, 44, 40, 255), width=4)
        d.rounded_rectangle((sx0 - 20, ss - 20, sx1 + 20, sb), 22, fill=(130, 66, 60, 255), outline=LINE, width=6)
        for sg, xx in ((-1, sx0 - 30), (1, sx1 + 30)):
            d.rounded_rectangle((xx - 40, st + 50, xx + 40, sb), 24, fill=(112, 56, 52, 255), outline=LINE, width=6)
        d.rounded_rectangle((sx0 + 40, ss - 60, sx0 + 170, ss + 10), 24, fill=(220, 200, 150, 255), outline=LINE, width=4)   # almofada
        # abajur de pé ao lado do sofá
        d.line((2060, 600, 2060, 300), fill=(50, 46, 44, 255), width=10)
        d.polygon([(2000, 300), (2120, 300), (2095, 210), (2025, 210)], fill=(240, 222, 170, 255), outline=LINE)
        d.ellipse((2020, 590, 2100, 620), fill=(50, 46, 44, 255))
        # cama no canto da frente, à esquerda (vista de cima, em perspectiva)
        d.polygon([(60, 640), (620, 620), (700, 1010), (20, 1060)], fill=(80, 66, 54, 255), outline=LINE)
        d.polygon([(76, 650), (606, 632), (676, 990), (36, 1036)], fill=(196, 206, 220, 255), outline=LINE)
        d.polygon([(110, 660), (560, 646), (572, 730), (100, 748)], fill=(240, 240, 236, 255), outline=LINE)                  # travesseiro
        d.polygon([(70, 800), (640, 780), (676, 990), (36, 1036)], fill=(110, 140, 180, 255), outline=LINE)                   # coberta
        for k in range(1, 5):
            d.line((70 + k * 5, 800 + k * 48, 640 + k * 7, 780 + k * 42), fill=(90, 118, 156, 255), width=4)
        # poltrona e mesinha perto da TV
        d.rounded_rectangle((820, 560, 1000, 720), 26, fill=(70, 96, 110, 255), outline=LINE, width=5)
        d.rounded_rectangle((840, 520, 980, 600), 20, fill=(80, 108, 124, 255), outline=LINE, width=5)
        d.ellipse((1460, 640, 1620, 700), fill=MADEIRA + (255,), outline=LINE, width=5)                                       # mesinha do sofá
        d.rectangle((1530, 700, 1550, 770), fill=MADEIRA_ESC + (255,))
        d.rounded_rectangle((1500, 618, 1530, 652), 6, fill=(250, 250, 246, 255), outline=LINE, width=3)                     # copo
        # mesa e duas cadeiras na frente, à direita
        d.polygon([(1700, 960), (2140, 940), (2180, 1060), (1680, 1080)], fill=MADEIRA + (255,), outline=LINE)
        d.rectangle((1700, 1080, 1720, 1200), fill=MADEIRA_ESC + (255,))
        d.rectangle((2150, 1060, 2170, 1180), fill=MADEIRA_ESC + (255,))
        d.ellipse((1800, 970, 1880, 1010), fill=(250, 250, 246, 255), outline=LINE, width=3)
        for cx_, cy_ in ((1640, 900), (2220, 880)):
            d.rectangle((cx_ - 60, cy_ - 140, cx_ + 60, cy_ - 110), fill=MADEIRA + (255,), outline=LINE, width=4)
            d.polygon([(cx_ - 70, cy_ - 40), (cx_ + 70, cy_ - 40), (cx_ + 80, cy_), (cx_ - 80, cy_)], fill=MADEIRA + (255,), outline=LINE)
            for sg in (-1, 1):
                d.line((cx_ + sg * 62, cy_ - 130, cx_ + sg * 62, cy_ - 40), fill=LINE, width=8)
                d.line((cx_ + sg * 70, cy_, cx_ + sg * 72, cy_ + 110), fill=MADEIRA_ESC + (255,), width=12)
        # pilha de telas em branco encostadas na parede da direita
        for k in range(4):
            d.polygon([(1990 - k * 18, 700 + k * 6), (2110 - k * 18, 690 + k * 6), (2120 - k * 18, 880 + k * 6), (2000 - k * 18, 890 + k * 6)],
                      fill=(236, 232, 222, 255), outline=LINE)
        # tapete redondo no meio (espaço vazio)
        d.ellipse((780, 760, 1500, 1040), fill=(150, 120, 90, 255), outline=(110, 86, 64, 255), width=8)
        d.ellipse((880, 800, 1400, 1000), outline=(170, 140, 104, 255), width=6)
        # mesinha de pintura com potes e pincéis
        d.rectangle((1290, 820, 1430, 840), fill=MADEIRA + (255,), outline=LINE, width=3)
        d.line((1300, 840, 1300, 940), fill=MADEIRA_ESC + (255,), width=8)
        d.line((1420, 840, 1420, 940), fill=MADEIRA_ESC + (255,), width=8)
        for k, cor in enumerate(((210, 60, 50), (60, 120, 200), (240, 200, 60), (70, 160, 90))):
            d.rectangle((1300 + k * 32, 790, 1324 + k * 32, 820), fill=cor + (255,), outline=LINE, width=2)
        d.line((1410, 818, 1440, 770), fill=(150, 110, 70, 255), width=5)
    c.draw(corpo)
    c.glow(1150, 60, 700, (255, 230, 180), 0.32, ry=260)                         # luz do teto
    c.glow(2060, 260, 220, (255, 220, 150), 0.35)                                # abajur
    c.grain(4, 23)
    c.vignette(0.45)
    c.save("quarto_rachel")
    # cavalete de costas (a tela virada pro outro lado) — camada por cima da Rachel
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = QR_CAVALETE
    d.line((cx - 120, cy, cx - 30, cy - 420), fill=MADEIRA_ESC + (255,), width=16)
    d.line((cx + 120, cy, cx + 30, cy - 420), fill=MADEIRA_ESC + (255,), width=16)
    d.line((cx, cy + 20, cx, cy - 300), fill=MADEIRA_ESC + (255,), width=14)
    d.rectangle((cx - 150, cy - 400, cx + 150, cy - 160), fill=(150, 126, 96, 255), outline=LINE, width=6)   # costas da tela (madeira e lona)
    d.rectangle((cx - 130, cy - 380, cx + 130, cy - 180), fill=(214, 200, 176, 255), outline=(120, 100, 76, 255), width=8)
    d.line((cx - 130, cy - 280, cx + 130, cy - 280), fill=(120, 100, 76, 255), width=8)
    d.line((cx, cy - 380, cx, cy - 180), fill=(120, 100, 76, 255), width=8)
    d.rectangle((cx - 170, cy - 165, cx + 170, cy - 145), fill=MADEIRA + (255,), outline=LINE, width=4)
    lay.save(os.path.join(OUT, "qr_cavalete.png"))
    print("ok camada qr_cavalete")


# ================================================================== LOJA DE INSTRUMENTOS (à noite, fechando)
def _guitarra(d, cx, cy, s, cor, ang=0.0):
    """violão/guitarra pendurado na parede (corpo de dois círculos, braço e cabeça)"""
    import math as _m
    ca, sa = _m.cos(ang), _m.sin(ang)
    P = lambda x, y: (cx + x * ca - y * sa, cy + x * sa + y * ca)
    for (ox, oy, r) in ((0, 70, 62), (0, 0, 48)):
        x, y = P(ox * s, oy * s)
        d.ellipse((x - r * s, y - r * s, x + r * s, y + r * s), fill=cor + (255,), outline=LINE, width=max(3, int(5 * s)))
    x, y = P(0, 60 * s)
    d.ellipse((x - 20 * s, y - 20 * s, x + 20 * s, y + 20 * s), fill=(30, 24, 20, 255))
    d.line((*P(0, -30 * s), *P(0, -170 * s)), fill=(70, 46, 30, 255), width=max(4, int(16 * s)))
    d.line((*P(0, -30 * s), *P(0, -170 * s)), fill=LINE, width=max(1, int(3 * s)))
    d.polygon([P(-14 * s, -170 * s), P(14 * s, -170 * s), P(18 * s, -215 * s), P(-18 * s, -215 * s)], fill=(40, 30, 24, 255), outline=LINE)
    d.line((*P(0, 112 * s), *P(0, 20 * s)), fill=(230, 220, 200, 255), width=max(1, int(3 * s)))


def loja():
    c = Canvas([(0, (64, 34, 30)), (LJ_GROUND - 120, (56, 30, 28)), (LJ_GROUND - 119, (70, 50, 38)), (H, (50, 36, 28))])

    def corpo(d):
        for x in range(0, W, 46):                                               # parede de ripas de madeira escura
            d.line((x, 120, x, LJ_GROUND - 120), fill=(54, 28, 24, 255), width=4)
        for k in range(-12, 13):                                                 # piso de madeira
            d.line((W / 2 + k * 120, LJ_GROUND - 120, W / 2 + k * 240, H), fill=(58, 40, 30, 255), width=3)
        d.rectangle((0, 0, W, 120), fill=(24, 20, 20, 255))                     # teto
        # luminária pendente sobre o balcão
        d.line((1140, 120, 1140, 520), fill=LINE, width=5)
        d.polygon([(1060, 600), (1220, 600), (1180, 520), (1100, 520)], fill=(40, 70, 60, 255), outline=LINE)
        # placa da loja e faixa de liquidação
        d.rectangle((700, 150, 1600, 240), fill=(20, 18, 18, 255), outline=(200, 160, 70, 255), width=5)
        d.text((1150, 196), "SOM DO CENTRO · INSTRUMENTOS", font=font("ExtraBold", 44), fill=(230, 190, 90, 255), anchor="mm")
        d.polygon([(560, 270), (1740, 270), (1720, 350), (580, 350)], fill=(210, 30, 36, 255), outline=LINE)
        d.text((1150, 310), "LIQUIDAÇÃO TOTAL · ÚLTIMOS DIAS", font=font("Black", 46), fill=(255, 220, 40, 255), anchor="mm")
        # guitarras penduradas (duas fileiras)
        cores = [(200, 60, 40), (30, 30, 34), (220, 180, 90), (60, 110, 180), (230, 230, 220), (150, 40, 80), (200, 120, 50), (80, 160, 120)]
        for k in range(8):
            _guitarra(d, 650 + k * 140, 610, 1.0, cores[k], 0)
        for k in range(6):
            _guitarra(d, 1800 + (k % 3) * 150, 560 + (k // 3) * 360, 0.85, cores[(k + 3) % 8], 0)
        # vitrine/porta de aço meio baixada na esquerda (rua à noite lá fora)
        d.rectangle((40, 260, 470, LJ_GROUND - 120), fill=(16, 20, 32, 255), outline=LINE, width=10)
        d.rectangle((40, 260, 470, 620), fill=(110, 112, 120, 255), outline=LINE, width=6)
        for y in range(270, 620, 18):
            d.line((46, y, 464, y), fill=(84, 86, 94, 255), width=4)
        d.rectangle((300, 820, 316, 1060), fill=(40, 40, 46, 255))               # poste lá fora
        d.ellipse((290, 790, 330, 830), fill=(255, 220, 150, 255))
        d.text((255, 640), "FECHADO", font=font("Black", 40), fill=(220, 40, 40, 255), anchor="mm")
        # amplificadores no chão à direita
        for k, (x0, w_, h_) in enumerate(((1760, 200, 230), (1980, 230, 300))):
            d.rectangle((x0, LJ_GROUND - h_, x0 + w_, LJ_GROUND), fill=(30, 28, 28, 255), outline=LINE, width=6)
            d.rectangle((x0 + 16, LJ_GROUND - h_ + 50, x0 + w_ - 16, LJ_GROUND - 16), fill=(56, 50, 46, 255))
            for yy in range(LJ_GROUND - h_ + 60, LJ_GROUND - 20, 14):
                d.line((x0 + 20, yy, x0 + w_ - 20, yy), fill=(40, 36, 34, 255), width=3)
            d.rectangle((x0 + 10, LJ_GROUND - h_ + 10, x0 + w_ - 10, LJ_GROUND - h_ + 40), fill=(210, 190, 120, 255))
        # teclado no suporte à esquerda do balcão
        d.line((480, LJ_GROUND, 560, 930), fill=(40, 40, 44, 255), width=12)
        d.line((640, LJ_GROUND, 560, 930), fill=(40, 40, 44, 255), width=12)
        d.rectangle((420, 890, 700, 940), fill=(30, 30, 34, 255), outline=LINE, width=5)
        for k in range(14):
            d.rectangle((432 + k * 19, 900, 446 + k * 19, 932), fill=(246, 246, 240, 255))
    c.draw(corpo)
    c.glow(1140, 640, 620, (255, 210, 140), 0.38, ry=380)
    c.glow(310, 810, 120, (255, 220, 150), 0.4)
    c.glow(1150, 310, 500, (120, 20, 20), 0.15, ry=90)
    c.grain(5, 29)
    c.vignette(0.55)
    c.save("loja")
    # balcão (camada por cima de quem está atrás dele): tampo de vidro, caixa registradora, palhetas
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, x1, top, frente = LJ_BALCAO
    d.polygon([(x0 + 30, top), (x1 - 30, top), (x1, frente), (x0, frente)], fill=(170, 200, 210, 255), outline=LINE)
    d.rectangle((x0, frente, x1, LJ_GROUND + 10), fill=(92, 58, 38, 255), outline=LINE, width=6)
    for k in range(4):
        xx = x0 + 30 + k * (x1 - x0 - 60) / 4
        d.rectangle((xx + 10, frente + 30, xx + (x1 - x0 - 60) / 4 - 10, LJ_GROUND - 30), outline=(70, 44, 28, 255), width=5)
    d.rectangle((x0 + 60, frente + 50, x0 + 250, frente + 130), fill=(250, 246, 230, 255), outline=LINE, width=3)     # cartaz no balcão
    d.text((x0 + 155, frente + 90), "-50%", font=font("Black", 50), fill=(210, 30, 36, 255), anchor="mm")
    d.rectangle((1380, top - 120, 1560, top + 4), fill=(50, 52, 58, 255), outline=LINE, width=5)                      # caixa registradora
    d.polygon([(1400, top - 120), (1540, top - 120), (1520, top - 190), (1420, top - 190)], fill=(70, 72, 80, 255), outline=LINE)
    d.rectangle((1440, top - 176, 1500, top - 140), fill=(110, 200, 140, 255))
    for k in range(9):
        d.rectangle((1400 + (k % 3) * 44, top - 104 + (k // 3) * 30, 1430 + (k % 3) * 44, top - 82 + (k // 3) * 30), fill=(200, 200, 206, 255))
    d.ellipse((760, top - 30, 860, top + 10), fill=(230, 220, 200, 255), outline=LINE, width=3)                       # pote de palhetas
    for k, cor in enumerate(((220, 50, 40), (250, 200, 40), (60, 120, 200))):
        d.polygon([(780 + k * 26, top - 34), (800 + k * 26, top - 34), (790 + k * 26, top - 14)], fill=cor + (255,))
    lay.save(os.path.join(OUT, "lj_balcao.png"))
    print("ok camada lj_balcao")


# ================================================================== ESCRITÓRIO DO PRÉDIO ESPELHADO (triagem)
ES_SEAT = (1150, 990)                  # assento de quem preenche os formulários (de frente, atrás da mesa)
ES_MESA = 900                          # tampo da mesa


def escritorio():
    c = Canvas([(0, (196, 204, 212)), (960, (180, 188, 196)), (961, (150, 150, 156)), (H, (120, 120, 128))])

    def corpo(d):
        # janelão de vidro espelhado com a cidade lá fora
        d.rectangle((120, 90, 2184, 860), fill=(150, 186, 220, 255), outline=(60, 64, 72, 255), width=14)
        for k, (x0, w_, h_) in enumerate(((150, 160, 420), (330, 120, 560), (470, 200, 360), (690, 140, 610), (850, 230, 450),
                                          (1100, 150, 520), (1270, 190, 380), (1480, 120, 640), (1620, 220, 470), (1860, 160, 560),
                                          (2040, 140, 400))):
            d.rectangle((x0, 860 - h_, x0 + w_, 860), fill=(110 + k % 3 * 12, 130 + k % 2 * 10, 160, 255), outline=(80, 96, 120, 255), width=3)
            for yy in range(860 - h_ + 30, 840, 46):
                for xx in range(x0 + 18, x0 + w_ - 20, 34):
                    d.rectangle((xx, yy, xx + 16, yy + 22), fill=(176, 200, 226, 255))
        for x in range(120, 2184, 344):
            d.line((x, 90, x, 860), fill=(60, 64, 72, 255), width=12)
        d.line((120, 470, 2184, 470), fill=(60, 64, 72, 255), width=8)
        for k in range(6):                                                        # reflexo do vidro
            d.polygon([(300 + k * 340, 90), (380 + k * 340, 90), (220 + k * 340, 860), (140 + k * 340, 860)], fill=(255, 255, 255, 40))
        d.rectangle((0, 860, W, 960), fill=(214, 214, 218, 255))                 # parapeito
        for x in range(0, W, 160):
            d.line((x, 960, x - 80, H), fill=(136, 136, 142, 255), width=3)       # piso de porcelanato
        d.line((0, 1100, W, 1100), fill=(136, 136, 142, 255), width=3)
        # logo da empresa e planta
        d.rectangle((120, 600, 2184, 660), fill=(236, 240, 244, 150))                    # adesivo jateado no vidro
        d.text((1152, 630), "ATLAS  ·  SELEÇÃO DE PESSOAL", font=font("Black", 38), fill=(90, 96, 110, 255), anchor="mm")
        # pilha de pastas e bebedouro
        d.rectangle((1900, 760, 2100, 1060), fill=(212, 216, 220, 255), outline=LINE, width=5)
        d.rounded_rectangle((1930, 600, 2070, 770), 40, fill=(130, 190, 230, 210), outline=LINE, width=5)
        # cadeira de quem preenche (de frente, atrás da mesa: só o encosto aparece)
        d.rounded_rectangle((ES_SEAT[0] - 130, ES_SEAT[1] - 330, ES_SEAT[0] + 130, ES_SEAT[1] - 40), 30, fill=(40, 40, 46, 255), outline=LINE, width=6)
    c.draw(corpo)
    c.draw(lambda d: _planta(d, 420, 1180, 420))
    c.glow(1150, 400, 900, (255, 255, 255), 0.12, ry=400)
    c.grain(3, 41)
    c.vignette(0.4)
    c.save("escritorio")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))                             # mesa com a pilha de formulários
    d = ImageDraw.Draw(lay)
    d.polygon([(620, ES_MESA - 40), (1680, ES_MESA - 40), (1720, ES_MESA + 10), (580, ES_MESA + 10)], fill=(236, 236, 240, 255), outline=LINE)
    d.rectangle((580, ES_MESA + 10, 1720, ES_MESA + 44), fill=(200, 200, 206, 255), outline=LINE, width=5)
    for xx in (620, 1640):
        d.rectangle((xx, ES_MESA + 44, xx + 40, H), fill=(120, 120, 128, 255), outline=LINE, width=4)
    for k in range(9):                                                            # pilha de formulários
        d.polygon([(1300 + k, ES_MESA - 50 - k * 9), (1520 + k, ES_MESA - 54 - k * 9), (1530 + k, ES_MESA - 30 - k * 9), (1290 + k, ES_MESA - 26 - k * 9)],
                  fill=(250, 250, 246, 255), outline=(150, 150, 150, 255))
    d.polygon([(900, ES_MESA - 34), (1120, ES_MESA - 38), (1130, ES_MESA - 6), (890, ES_MESA - 2)], fill=(250, 250, 246, 255), outline=LINE)
    for k in range(3):
        d.line((910, ES_MESA - 28 + k * 8, 1110, ES_MESA - 32 + k * 8), fill=(150, 150, 160, 255), width=2)
    d.line((1150, ES_MESA - 40, 1220, ES_MESA - 20), fill=(30, 60, 160, 255), width=6)                       # caneta
    lay.save(os.path.join(OUT, "es_mesa.png"))
    print("ok camada es_mesa")


# ================================================================== VESTIÁRIO
VE_GROUND = 1210
VE_ARMARIO = (1580, 300, 1800, 1080)   # o armário do Thomas (aberto)


def vestiario():
    c = Canvas([(0, (70, 80, 82)), (1080, (60, 68, 70)), (1081, (60, 62, 66)), (H, (40, 42, 46))])
    c.a *= (0.92 + 0.16 * snoise(W, H, 60, 71))[..., None]

    def corpo(d):
        for y in range(1080, H, 60):                                             # piso de cerâmica
            d.line((0, y, W, y), fill=(50, 52, 56, 255), width=3)
        for x in range(0, W, 90):
            d.line((x, 1080, x - 40, H), fill=(50, 52, 56, 255), width=3)
        for x in range(0, W, 70):                                                # azulejo até meia parede
            d.line((x, 640, x, 1080), fill=(78, 90, 92, 255), width=3)
        for y in range(640, 1080, 70):
            d.line((0, y, W, y), fill=(78, 90, 92, 255), width=3)
        # fileira de armários de aço
        for k in range(8):
            x0 = 260 + k * 220
            x1 = x0 + 220
            if (x0, 300, x1, 1080) == VE_ARMARIO:
                d.rectangle((x0, 300, x1, 1080), fill=(30, 32, 34, 255), outline=LINE, width=6)                 # aberto: fundo escuro
                d.rectangle((x0 + 14, 520, x1 - 14, 534), fill=(130, 140, 140, 255))                             # prateleira
                d.line(((x0 + x1) / 2, 330, (x0 + x1) / 2, 380), fill=(180, 180, 186, 255), width=6)            # cabide
                d.polygon([((x0 + x1) / 2 - 80, 380), ((x0 + x1) / 2 + 80, 380), ((x0 + x1) / 2 + 70, 510), ((x0 + x1) / 2 - 70, 510)],
                          fill=(92, 104, 120, 255), outline=LINE)                                                  # macacão pendurado
                d.polygon([(x1, 300), (x1 + 120, 330), (x1 + 120, 1060), (x1, 1080)], fill=(120, 136, 134, 255), outline=LINE)  # porta aberta
                continue
            d.rectangle((x0, 300, x1, 1080), fill=(120, 136, 134, 255), outline=LINE, width=6)
            for j in range(4):
                d.line((x0 + 60, 340 + j * 16, x1 - 60, 340 + j * 16), fill=(70, 82, 80, 255), width=6)            # ventilação
            d.rectangle((x1 - 50, 640, x1 - 30, 720), fill=(70, 74, 78, 255), outline=LINE, width=3)
            d.rectangle((x0 + 70, 420, x1 - 70, 470), fill=(236, 236, 230, 255), outline=LINE, width=3)
            d.text(((x0 + x1) / 2, 445), f"{k + 1:02d}", font=font("Bold", 30), fill=LINE + (255,), anchor="mm")
        # banco no meio
        d.rectangle((500, 1040, 1300, 1080), fill=MADEIRA + (255,), outline=LINE, width=5)
        for xx in (540, 1240):
            d.rectangle((xx, 1080, xx + 26, 1180), fill=(90, 94, 100, 255), outline=LINE, width=3)
        # aviso
        d.rectangle((60, 380, 230, 640), fill=(236, 232, 214, 255), outline=LINE, width=5)
        d.rectangle((60, 380, 230, 430), fill=(200, 40, 36, 255))
        d.text((145, 405), "AVISO", font=font("Black", 28), fill=(255, 255, 255, 255), anchor="mm")
        for k, ln in enumerate(("NENHUM", "OBJETO", "PESSOAL", "NA SALA")):
            d.text((145, 470 + k * 42), ln, font=font("ExtraBold", 26), fill=(30, 30, 34, 255), anchor="mm")
        # luminária
        d.rectangle((700, 100, 1600, 126), fill=(230, 240, 236, 255), outline=LINE, width=4)
        # porta da sala de vigilância (direita)
        d.rectangle((2000, 260, 2260, 1080), fill=(70, 76, 86, 255), outline=LINE, width=8)
        d.rectangle((2060, 330, 2200, 430), fill=(20, 24, 30, 255), outline=LINE, width=6)
        d.rectangle((2020, 620, 2050, 660), fill=(170, 176, 184, 255), outline=LINE, width=3)
        d.rectangle((2020, 200, 2240, 244), fill=(40, 40, 46, 255), outline=LINE, width=3)
        d.text((2130, 222), "SALA 1", font=font("Bold", 26), fill=(220, 220, 226, 255), anchor="mm")
    c.draw(corpo)
    c.glow(1150, 140, 700, (200, 220, 210), 0.28, ry=200)
    c.grain(4, 73)
    c.vignette(0.5)
    c.save("vestiario")


# ================================================================== CONTRAPLANO: o Thomas de frente, visto de trás dos monitores
SVF_SEAT = (1150, 1010)
CAM_TETO2 = (330, 150)                 # a câmera do teto, vista deste lado


def sv_frente():
    c = Canvas([(0, (40, 46, 54)), (900, (32, 36, 44)), (901, (34, 34, 38)), (H, (20, 20, 24))])
    c.a *= (0.9 + 0.2 * snoise(W, H, 50, 81))[..., None]

    def corpo(d):
        for y in range(120, 900, 130):
            off = 0 if (y // 130) % 2 else 110
            d.line((0, y, W, y), fill=(34, 40, 48, 255), width=3)
            for x in range(-off, W, 220):
                d.line((x, y, x, y + 130), fill=(34, 40, 48, 255), width=3)
        d.rectangle((0, 64, W, 84), fill=(52, 56, 64, 255), outline=LINE, width=3)
        # porta do banheiro à direita
        d.rectangle((1760, 250, 2010, 900), fill=(64, 70, 80, 255), outline=LINE, width=8)
        d.rectangle((1950, 560, 1980, 600), fill=(170, 176, 184, 255), outline=LINE, width=3)
        d.rectangle((1800, 200, 1970, 236), fill=(40, 40, 46, 255), outline=LINE, width=3)
        d.text((1885, 218), "WC", font=font("Bold", 26), fill=(220, 220, 226, 255), anchor="mm")
        # câmera do teto no canto esquerdo, apontada pra ele
        cx, cy = CAM_TETO2
        d.rectangle((cx - 140, cy - 70, cx - 60, cy - 40), fill=(220, 222, 226, 255), outline=LINE, width=4)
        d.line((cx - 70, cy - 55, cx - 10, cy - 20), fill=(200, 202, 206, 255), width=16)
        d.rounded_rectangle((cx - 30, cy - 40, cx + 90, cy + 20), 20, fill=(226, 228, 232, 255), outline=LINE, width=5)
        d.ellipse((cx + 34, cy - 10, cx + 74, cy + 30), fill=(20, 22, 28, 255), outline=LINE, width=4)
        d.ellipse((cx - 18, cy - 24, cx - 4, cy - 10), fill=(80, 20, 20, 255))
        # quadro de avisos e luminária
        d.rectangle((640, 260, 940, 480), fill=(150, 120, 80, 255), outline=LINE, width=6)
        for k, (x_, y_, cor) in enumerate(((670, 290, (250, 250, 236)), (790, 300, (250, 230, 120)), (680, 380, (236, 240, 250)))):
            d.rectangle((x_, y_, x_ + 100, y_ + 70), fill=cor + (255,), outline=LINE, width=2)
        d.rectangle((800, 96, 1500, 124), fill=(230, 240, 250, 255), outline=LINE, width=4)
        # encosto alto da cadeira atrás dele
        d.rounded_rectangle((SVF_SEAT[0] - 150, SVF_SEAT[1] - 420, SVF_SEAT[0] + 150, SVF_SEAT[1] - 30), 40, fill=(30, 30, 36, 255), outline=LINE, width=6)
    c.draw(corpo)
    c.glow(1150, 600, 520, (70, 100, 140), 0.25, ry=420)                      # luz azulada das telas na parede
    c.grain(5, 83)
    c.vignette(0.5)
    c.save("sv_frente")
    # primeiro plano: tampo da mesa e as costas dos dois monitores
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((0, 1110, W, H), fill=(120, 122, 128, 255), outline=LINE, width=6)
    d.rectangle((0, 1110, W, 1130), fill=(150, 152, 156, 255))
    for (x0, x1) in ((60, 960), (1340, 2240)):
        d.rounded_rectangle((x0, 620, x1, 1080), 30, fill=(26, 26, 30, 255), outline=LINE, width=8)
        d.rounded_rectangle((x0 + 120, 720, x1 - 120, 1000), 26, fill=(32, 32, 38, 255), outline=(16, 16, 18, 255), width=4)
        for k in range(6):
            d.line((x0 + 200, 760 + k * 34, x1 - 200, 760 + k * 34), fill=(18, 18, 22, 255), width=8)
        cxm = (x0 + x1) / 2
        d.rectangle((cxm - 40, 1080, cxm + 40, 1120), fill=(30, 30, 34, 255), outline=LINE, width=4)
        d.line((cxm + 60, 1000, cxm + 160, 1110), fill=(14, 14, 16, 255), width=8)
    lay.save(os.path.join(OUT, "svf_frente.png"))
    # luz das telas no rosto e no peito do Thomas (camada clara, transparente)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((SVF_SEAT[0] - 260, SVF_SEAT[1] - 560, SVF_SEAT[0] + 260, SVF_SEAT[1] + 40), fill=(120, 170, 230, 44))
    lay.filter(ImageFilter.GaussianBlur(70)).save(os.path.join(OUT, "svf_luz.png"))
    print("ok camadas svf_frente / svf_luz")


# ================================================================== AS PINTURAS (close do sofá, visto pela câmera)
PINT_BOX = [(250, 80, 1080, 580), (1224, 80, 2054, 580), (250, 650, 1080, 1150), (1224, 650, 2054, 1150)]
PALAVRAS = ["POR FAVOR", "AJUDA", "EU", "THOMAS"]
PAL_POS = [(0.5, 0.62), (0.42, 0.34), (0.56, 0.3), (0.5, 0.2)]         # onde a palavra se esconde (fração da pintura)
PAL_COR = [(240, 220, 120), (200, 230, 255), (255, 200, 150), (255, 150, 140)]


def _linhas_vento(d, box, seed, cores):
    """as linhas de cor no ar, como folhas levadas pelo vento"""
    x0, y0, x1, y1 = box
    rng = np.random.default_rng(seed)
    for _ in range(26):
        cx, cy = rng.uniform(x0 + 30, x1 - 30), rng.uniform(y0 + 30, y1 - 60)
        L, ang, amp = rng.uniform(60, 160), rng.uniform(-0.5, 0.5), rng.uniform(8, 22)
        cor = cores[int(rng.integers(len(cores)))]
        pts = [(cx + t * L * math.cos(ang), cy + t * L * math.sin(ang) + math.sin(t * 6) * amp) for t in np.linspace(0, 1, 14)]
        d.line(pts, fill=cor + (200,), width=int(rng.uniform(4, 8)), joint="curve")


def _palavra_ondulada(img, box, texto, pos, cor, alpha, tam=118):
    """a palavra escondida: letras tortas, seguindo uma onda, como se fossem mais linhas de cor"""
    x0, y0, x1, y1 = box
    f = font("Black", tam)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    tmp = ImageDraw.Draw(lay)
    larg = sum(tmp.textlength(ch, font=f) for ch in texto) + 10 * len(texto)
    x = x0 + (x1 - x0) * pos[0] - larg / 2
    yb = y0 + (y1 - y0) * pos[1]
    for k, ch in enumerate(texto):
        w_ = tmp.textlength(ch, font=f)
        if ch != " ":
            g = Image.new("RGBA", (tam * 2, tam * 2), (0, 0, 0, 0))
            ImageDraw.Draw(g).text((tam, tam), ch, font=f, fill=cor + (alpha,), anchor="mm", stroke_width=0)
            g = g.rotate(math.sin(k * 1.7) * 14, resample=Image.BICUBIC)
            lay.alpha_composite(g, (int(x + w_ / 2 - tam), int(yb + math.sin(k * 0.9) * 22 - tam)))
        x += w_ + 10
    img.alpha_composite(lay)


def _pintura(img, i):
    box = PINT_BOX[i]
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rectangle((x0 - 26, y0 - 26, x1 + 26, y1 + 26), fill=(170, 130, 70, 255), outline=LINE, width=8)       # moldura
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    w_, h_ = x1 - x0, y1 - y0
    if i == 0:      # floresta verde
        for k in range(h_):
            ld.line((x0, y0 + k, x1, y0 + k), fill=(int(150 - k * 0.12), int(200 - k * 0.15), int(140 - k * 0.1), 255))
        for k in range(9):
            tx = x0 + 40 + k * (w_ - 80) / 8
            ld.rectangle((tx - 14, y0 + h_ * 0.35, tx + 14, y1), fill=(70, 50, 40, 255))
            ld.ellipse((tx - 90, y0 + h_ * 0.05 + (k % 3) * 30, tx + 90, y0 + h_ * 0.5 + (k % 3) * 30), fill=(40 + k * 6, 110 + (k % 4) * 14, 60, 255))
        for k in range(4):
            ld.polygon([(x0 + 200 + k * 160, y0), (x0 + 260 + k * 160, y0), (x0 + 180 + k * 160, y1), (x0 + 100 + k * 160, y1)], fill=(255, 250, 200, 40))
        cores = [(250, 230, 120), (180, 240, 150), (255, 180, 120)]
    elif i == 1:    # poço de pedra antigo
        for k in range(h_):
            ld.line((x0, y0 + k, x1, y0 + k), fill=(int(180 - k * 0.1), int(170 - k * 0.05), int(200 - k * 0.18), 255))
        ld.rectangle((x0, y0 + h_ * 0.7, x1, y1), fill=(110, 140, 80, 255))
        cx, base = (x0 + x1) / 2, y0 + h_ * 0.85
        ld.rectangle((cx - 160, base - 130, cx + 160, base), fill=(140, 136, 130, 255), outline=LINE, width=5)
        for r in range(3):
            for k in range(5):
                ld.rectangle((cx - 160 + k * 64 + (r % 2) * 30, base - 130 + r * 44, cx - 100 + k * 64 + (r % 2) * 30, base - 90 + r * 44), outline=(100, 96, 92, 255), width=3)
        for sg in (-1, 1):
            ld.rectangle((cx + sg * 140 - 12, base - 330, cx + sg * 140 + 12, base - 130), fill=(90, 66, 44, 255))
        ld.polygon([(cx - 200, base - 320), (cx + 200, base - 320), (cx, base - 420)], fill=(120, 70, 50, 255), outline=LINE)
        ld.line((cx, base - 320, cx, base - 180), fill=(60, 50, 40, 255), width=4)
        ld.rectangle((cx - 22, base - 200, cx + 22, base - 160), fill=(100, 80, 60, 255), outline=LINE, width=3)
        cores = [(200, 230, 255), (240, 210, 250), (180, 220, 200)]
    elif i == 2:    # casa sozinha numa ilha
        for k in range(h_):
            ld.line((x0, y0 + k, x1, y0 + k), fill=(int(40 + k * 0.1), int(50 + k * 0.12), int(100 + k * 0.08), 255))
        ld.ellipse((x1 - 190, y0 + 40, x1 - 100, y0 + 130), fill=(250, 240, 200, 255))
        ld.rectangle((x0, y0 + h_ * 0.6, x1, y1), fill=(40, 70, 120, 255))
        for k in range(8):
            yy = y0 + h_ * 0.65 + k * 22
            ld.line((x0 + 30 + (k % 2) * 60, yy, x1 - 60, yy), fill=(70, 110, 160, 255), width=3)
        cx = (x0 + x1) / 2
        ld.ellipse((cx - 220, y0 + h_ * 0.55, cx + 220, y0 + h_ * 0.72), fill=(120, 110, 70, 255))
        ld.rectangle((cx - 80, y0 + h_ * 0.42, cx + 80, y0 + h_ * 0.6), fill=(220, 210, 190, 255), outline=LINE, width=4)
        ld.polygon([(cx - 110, y0 + h_ * 0.42), (cx + 110, y0 + h_ * 0.42), (cx, y0 + h_ * 0.3)], fill=(150, 60, 50, 255), outline=LINE)
        ld.rectangle((cx - 20, y0 + h_ * 0.47, cx + 20, y0 + h_ * 0.53), fill=(255, 220, 120, 255))
        cores = [(255, 200, 150), (250, 240, 200), (200, 220, 255)]
    else:           # cinema antiquado
        for k in range(h_):
            ld.line((x0, y0 + k, x1, y0 + k), fill=(int(70 - k * 0.05), int(40 - k * 0.03), int(60 - k * 0.04), 255))
        cx = (x0 + x1) / 2
        ld.rectangle((cx - 300, y0 + 150, cx + 300, y1), fill=(150, 50, 50, 255), outline=LINE, width=5)
        ld.rectangle((cx - 340, y0 + 110, cx + 340, y0 + 200), fill=(230, 200, 100, 255), outline=LINE, width=5)
        for k in range(16):
            ld.ellipse((cx - 330 + k * 44, y0 + 98, cx - 318 + k * 44, y0 + 110), fill=(255, 240, 180, 255))
        ld.text((cx, y0 + 155), "CINE", font=font("Black", 60), fill=(150, 40, 40, 255), anchor="mm")
        ld.rectangle((cx - 90, y0 + 280, cx + 90, y1), fill=(30, 20, 20, 255))
        for sg in (-1, 1):
            ld.rectangle((cx + sg * 200 - 60, y0 + 260, cx + sg * 200 + 60, y0 + 420), fill=(240, 220, 160, 255), outline=LINE, width=4)
        cores = [(255, 150, 140), (255, 220, 120), (240, 180, 220)]
    _linhas_vento(ld, box, 90 + i, cores)
    lay = lay.crop(box).filter(ImageFilter.GaussianBlur(1.2))
    img.alpha_composite(lay, box[:2])
    _palavra_ondulada(img, box, PALAVRAS[i], PAL_POS[i], PAL_COR[i], 70)        # escondida: fácil de não ver


def pinturas():
    c = Canvas([(0, (110, 54, 50)), (620, (120, 60, 56)), (621, (130, 66, 60)), (H, (96, 48, 44))])

    def sofa(d):
        for k in range(3):
            d.rounded_rectangle((60 + k * 730, 20, 760 + k * 730, 620), 50, fill=(138, 72, 66, 255), outline=(90, 44, 40, 255), width=8)
        d.rounded_rectangle((0, 600, W, H + 40), 40, fill=(130, 66, 60, 255), outline=LINE, width=8)
    c.draw(sofa)
    c.glow(1150, 300, 900, (255, 230, 180), 0.12, ry=500)
    c.grain(3, 93)
    img = Image.fromarray(np.clip(c.a, 0, 255).astype(np.uint8)).convert("RGBA")
    for i in range(4):
        _pintura(img, i)
    img.convert("RGB").save(os.path.join(OUT, "pinturas.png"))
    print("ok pinturas")
    for i in range(4):                                                          # cada palavra bem visível (para revelar)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _palavra_ondulada(lay, PINT_BOX[i], PALAVRAS[i], PAL_POS[i], (255, 255, 240), 255)
        glow = lay.filter(ImageFilter.GaussianBlur(14))
        g = np.asarray(glow, np.float32).copy()
        g[..., :3] = np.array((255, 60, 40) if i == 3 else (255, 220, 120), np.float32)
        g[..., 3] = np.clip(g[..., 3] * 2.2, 0, 255)
        out = Image.fromarray(g.astype(np.uint8), "RGBA")
        out.alpha_composite(lay)
        out.save(os.path.join(OUT, f"pal_{i}.png"))
    print("ok palavras")


def folha_conferencia():
    nomes = [n for n in ("sala_vig", "sala_modelo", "quarto_rachel", "loja", "escritorio", "vestiario", "sv_frente", "pinturas") if os.path.exists(os.path.join(OUT, n + ".png"))]
    sheet = Image.new("RGB", (1152 * 2, 648 * ((len(nomes) + 1) // 2)), (0, 0, 0))
    for k, n in enumerate(nomes):
        im = Image.open(os.path.join(OUT, n + ".png")).convert("RGBA")
        for lay in {"sala_vig": ["sv_encosto"], "quarto_rachel": ["qr_cavalete"], "loja": ["lj_balcao"], "escritorio": ["es_mesa"], "sv_frente": ["svf_luz", "svf_frente"]}.get(n, []):
            im.alpha_composite(Image.open(os.path.join(OUT, lay + ".png")).convert("RGBA"))
        sheet.paste(im.convert("RGB").resize((1152, 648)), (1152 * (k % 2), 648 * (k // 2)))
    sheet.save(os.path.join(HERE, "_bgs.jpg"), quality=85)


if __name__ == "__main__":
    import sys
    so = sys.argv[1:]
    for fn in (sala_vig, sala_modelo, quarto_rachel, loja, escritorio, vestiario, sv_frente, pinturas):
        if not so or fn.__name__ in so:
            fn()
    folha_conferencia()
