# -*- coding: utf-8 -*-
"""Cenários do ep. 5 (O Outro), com base copiada do ep. 4, desenhados 100% em código, em 16:9.
Mundo da câmera: 2304x1296 (a tela final é 1920x1080). Saída: bg/*.png

Uso: python bgs.py   (gera todos e uma folha de conferência _bgs.jpg)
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

# ------------------------------------------------------------------ pontos usados pelo render (ep4.py)
# folha de regras (cena "folha", vista de cima)
PAPER = (612, 150, 1692, 1150)
RULE_LINES = []                       # (x, y) do começo de cada regra na folha; preenchido em folha()
# fachada
SIGN = (560, 250, 1744, 360)          # letreiro
ENTRANCE = (1000, 470, 1304, 790)     # portas de vidro
FACADE_GROUND = 1130                  # chão (pés) na frente do shopping
# guarita
MON_GRID = (250, 120, 1330, 740)      # parede de monitores 4x4
MON_ON = [0, 5, 6, 11]                # monitores que funcionam (0..15): 1 corredor, 6 escada, 7 estacionamento, 12 entrada
DESK_TOP = 850                        # borda da frente da mesa
SEAT = (760, 1000)                    # assento da cadeira (centro x, altura do quadril)
GUARITA_GROUND = 1210
GLASS = (1580, 140, 2200, 1000)       # vidro da guarita para o corredor do shopping
RADIO = (1345, DESK_TOP - 105)        # visor do rádio em cima da mesa
# corredor do 2º andar
CORR_GROUND = 1150
VITRINE = (1250, 330, 1950, 1060)     # vidro da loja 112
MANEQUIM = (1600, 1040, 520)          # pés (x, y) e altura do manequim
# escada rolante (diagonal: de baixo à esquerda para cima à direita)
ESC_BOT = (420, 1180)
ESC_TOP = (1780, 300)
ESC_W = 230
# câmera 7: estacionamento cheio (carros de frente para a câmera)
CARS = []                             # (cx, base_y, escala, fileira) — preenchido em cam7()
# entrada (de dentro do shopping, olhando para as portas de vidro)
ENT_DOOR = (720, 250, 1584, 1110)
ENT_OUT_GROUND = 1080                 # pés de quem está do lado de fora
# cozinha
COZ_GROUND = 1180
# praça de alimentação (madrugada)
PRACA_GROUND = 1150
BALDE = (1240, 1150)                  # balde do faxineiro (base)
# porta de casa (de dentro): porta da frente aberta à esquerda, cozinha ao fundo à direita
CASA_GROUND = 1190
CASA_DOOR = (520, 250, 1060, 1170)    # vão da porta da frente
CASA_COZ = (1640, 330, 2040, 1120)    # vão da cozinha (onde a mãe fica, no escuro)
# casa vista de fora (câmera atrás do faxineiro): porta aberta no meio, corredor lá dentro, cozinha no fundo
CF_DOOR = (930, 300, 1420, 1150)      # vão da porta da frente
CF_GROUND = 1150                      # pés de quem está na porta
CF_FUNDO = (1170, 470, 1360, 900)     # vão da cozinha no fim do corredor, à direita (onde a mãe fica)
# segunda folha
RULE_LINES2 = []


# ---- ep. 5: apartamento do Léo
CC_GROUND = 1180                      # corredor de casa: pés de quem está no corredor
CC_PORTA = (150, 170, 640, 1180)      # porta da frente (parede da esquerda)
CC_COZ = (1240, 360, 1640, 1010)      # vão da cozinha lá no fundo (aceso)
CP_GROUND = 1240                      # cozinha vista da porta: pés de quem está na cozinha
CP_MAE = (1000, 960)                  # assento da mãe (de frente, atrás da mesa)
CP_CADEIRA = (1640, 1015)             # cadeira vazia com o moletom cinza
CP_SOMBRA = (1760, 560)               # onde a sombra do Outro aparece na parede (ele está fora de vista, à direita)
CP_VAO = (330, 60, 1960, 1296)        # vão da porta (o resto é a parede escura do corredor)
CP_MESA = (640, 1720, 850, 905, 1110)   # mesa: x0, x1, fundo do tampo, frente do tampo, barra da toalha
CP_OUTRO = (1500, 1150)                 # assento da cadeira do Outro (de costas pra câmera, na frente da mesa)
ES_SEAT = (1100, 1040)                  # escada de incêndio: degrau onde o Léo senta
QL_SEAT = (640, 880)                    # quarto do Léo: colchão (onde ele senta)
PR_GROUND = 1180                        # corredor do prédio (vista de lado)
PR_PORTAS = {701: (180, 330, 500, 1180), 702: (880, 330, 1200, 1180), 703: (1640, 330, 1960, 1180)}
C7_VAO = (760, 170, 1500, 1180)         # porta do 702 entreaberta (vista de perto)
C7_GROUND = 1180
C7_HOMEM = (1300, 860)                  # poltrona lá no fundo (assento)
S7_HOMEM = (1150, 980)                  # sala do 702: assento da poltrona (perto)
CR_DOOR = (880, 230, 1420, 1150)        # cozinha vista de dentro: porta pro corredor
CR_GROUND = 1150
CR_MESA = 1010                          # topo da mesa em primeiro plano



def mon_rect(i):
    x0, y0, x1, y1 = MON_GRID
    cw, ch = (x1 - x0) / 4, (y1 - y0) / 4
    c, r = i % 4, i // 4
    return (x0 + c * cw + 10, y0 + r * ch + 10, x0 + (c + 1) * cw - 10, y0 + (r + 1) * ch - 10)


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


# ================================================================== FOLHA (close da mesa, vista de cima)
def folha():
    c = Canvas([(0, (46, 38, 34)), (H, (30, 24, 22))])
    # mesa de fórmica marrom com veios
    veio = snoise(W, H, 60, 3) * 0.6 + snoise(W, H, 14, 4) * 0.4
    c.a *= (0.85 + 0.3 * veio)[..., None]
    x0, y0, x1, y1 = PAPER

    def fita(d, cx, cy, ang):
        w, h = 170, 52
        pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        a = math.radians(ang)
        d.polygon([(cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a)) for px, py in pts],
                  fill=(226, 206, 150, 190))

    # sombra da folha
    c.draw(lambda d: d.rectangle((x0 + 18, y0 + 26, x1 + 18, y1 + 26), fill=(0, 0, 0, 150)), blur=18)
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    d.rectangle((x0, y0, x1, y1), fill=(236, 232, 220, 255))
    # plástico: brilho diagonal
    gl = c.layer()
    ImageDraw.Draw(gl).polygon([(x0 + 120, y0), (x0 + 360, y0), (x0 + 60, y1), (x0 - 180, y1)], fill=(255, 255, 255, 40))
    lay.alpha_composite(gl.filter(ImageFilter.GaussianBlur(30)).crop((0, 0, W, H)))
    d = ImageDraw.Draw(lay)
    d.rectangle((x0, y0, x1, y1), outline=(200, 196, 186, 255), width=6)
    # texto datilografado
    tf = ImageFont.truetype(WINF + "courbd.ttf", 46)
    big = ImageFont.truetype(WINF + "courbd.ttf", 54)
    hand = ImageFont.truetype(WINF + "segoepr.ttf", 50)
    ink = (34, 30, 30, 255)
    d.text(((x0 + x1) / 2, y0 + 80), "SHOPPING VALE DO SOL", font=big, fill=ink, anchor="mm")
    d.text(((x0 + x1) / 2, y0 + 140), "REGRAS DO TURNO DA NOITE", font=tf, fill=ink, anchor="mm")
    d.line((x0 + 90, y0 + 185, x1 - 90, y0 + 185), fill=ink, width=4)
    regras = [
        ["1. Ninguém aqui sabe o seu nome.", "   Se te chamarem pelo nome,", "   NÃO RESPONDA."],
        ["2. Às 3h, NÃO OLHE para o", "   estacionamento. Nem pela câmera."],
        ["3. Às 2h40 a escada rolante liga", "   sozinha. DEIXE LIGADA."],
        ["4. Manequim da loja 112 de costas?", "   NÃO ENTRE NA LOJA."],
    ]
    y = y0 + 235
    RULE_LINES.clear()
    for linhas in regras:
        RULE_LINES.append((x0 + 80, y))
        for ln in linhas:
            d.text((x0 + 80, y), ln, font=tf, fill=ink)
            y += 56
        y += 26
    # regra 5 escrita à mão, de caneta azul
    RULE_LINES.append((x0 + 80, y + 10))
    blue = (30, 60, 170, 255)
    d.text((x0 + 80, y + 10), "5. Ninguém entra antes das 6.", font=hand, fill=blue)
    d.text((x0 + 110, y + 80), "Nem se disser que sou eu.", font=hand, fill=blue)
    d.line((x0 + 120, y + 150, x0 + 760, y + 146), fill=blue, width=4)
    c.over(lay)
    # fitas crepe nos cantos
    c.draw(lambda d: [fita(d, x0 + 10, y0 + 10, -32), fita(d, x1 - 10, y0 + 10, 30), fita(d, x0 + 10, y1 - 10, 28), fita(d, x1 - 10, y1 - 10, -30)])
    # mancha de café e o molho de chaves ao lado
    c.draw(lambda d: d.ellipse((1840, 880, 2100, 1120), outline=(70, 46, 30, 150), width=14), blur=3)

    def chaves(d):
        d.ellipse((260, 820, 400, 960), outline=(170, 170, 178, 255), width=12)
        for k, (dx, dy, ang) in enumerate(((60, 120, 20), (-10, 140, -8), (100, 90, 50))):
            cx, cy = 330 + dx * 0.4, 900 + dy * 0.6
            a = math.radians(ang)
            ex, ey = cx + math.sin(a) * 190, cy + math.cos(a) * 190
            d.line((cx, cy, ex, ey), fill=(206, 170, 80, 255), width=26)
            d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(206, 170, 80, 255), outline=LINE, width=4)
    c.draw(chaves)
    c.grain(5, 11)
    c.vignette(0.65)
    c.save("folha")


# ================================================================== FACHADA (shopping à noite + estacionamento)
def fachada():
    c = Canvas([(0, (6, 8, 20)), (600, (22, 26, 48)), (780, (30, 30, 44)), (H, (14, 14, 18))])
    rng = np.random.default_rng(5)
    c.draw(lambda d: [d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(200, 210, 255, int(a))) for x, y, a in
                      zip(rng.uniform(0, W, 120), rng.uniform(0, 420, 120), rng.uniform(60, 200, 120))])
    c.glow(1960, 120, 50, (180, 190, 230), 0.9)
    c.draw(lambda d: d.ellipse((1935, 95, 1985, 145), fill=(226, 230, 240, 255)))
    # árvores escuras nas laterais
    def arvores(d):
        for x, r in ((80, 230), (260, 180), (2120, 240), (2280, 190)):
            d.ellipse((x - r, 560 - r * 1.2, x + r, 760), fill=(8, 12, 14, 255))
            d.rectangle((x - 18, 700, x + 18, 800), fill=(10, 10, 12, 255))
    c.draw(arvores)
    # prédio do shopping
    bx0, by0, bx1, by1 = 300, 380, 2004, 800

    def predio(d):
        d.rectangle((bx0, by0, bx1, by1), fill=(52, 52, 62, 255), outline=LINE, width=8)
        d.rectangle((bx0 - 20, by0 - 26, bx1 + 20, by0 + 18), fill=(66, 66, 78, 255), outline=LINE, width=8)   # marquise
        for k in range(1, 4):
            d.line((bx0, by0 + k * 100, bx1, by0 + k * 100), fill=(44, 44, 52, 255), width=4)
        # vitrines: metade com porta de enrolar fechada
        for i, x in enumerate(range(bx0 + 40, bx1 - 300, 230)):
            if ENTRANCE[0] - 200 < x < ENTRANCE[2]:
                continue
            d.rectangle((x, 520, x + 190, 790), fill=(20, 22, 28, 255), outline=LINE, width=6)
            if i % 2 == 0:
                for yy in range(528, 790, 18):
                    d.line((x + 6, yy, x + 184, yy), fill=(84, 86, 96, 255), width=6)
        # portas de vidro da entrada
        ex0, ey0, ex1, ey1 = ENTRANCE
        d.rectangle((ex0, ey0, ex1, ey1), fill=(60, 78, 92, 255), outline=LINE, width=8)
        d.line(((ex0 + ex1) / 2, ey0, (ex0 + ex1) / 2, ey1), fill=LINE, width=8)
        d.text(((ex0 + ex1) / 2, ey0 - 30), "ENTRADA", font=font("Bold", 34), fill=(150, 160, 170, 255), anchor="mm")
    c.draw(predio)
    # luz fria vazando pela porta de vidro
    c.glow((ENTRANCE[0] + ENTRANCE[2]) / 2, 640, 130, (120, 170, 200), 0.55, ry=170)
    # letreiro: algumas letras apagadas
    sx0, sy0, sx1, sy1 = SIGN
    txt = "SHOPPING VALE DO SOL"
    apagadas = {6, 13, 18}                 # I de SHOPPING, O de DO... letra queimada
    f = font("Black", 92)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = tmp.textlength(txt, font=f)
    x = (sx0 + sx1) / 2 - tw / 2
    acesas = c.layer()
    da = ImageDraw.Draw(acesas)
    lay = c.layer()
    dl = ImageDraw.Draw(lay)
    dl.rectangle((sx0 - 30, sy0 - 20, sx1 + 30, sy1 + 30), fill=(24, 22, 26, 255), outline=LINE, width=8)
    for i, ch in enumerate(txt):
        if ch != " ":
            if i in apagadas:
                dl.text((x, sy0), ch, font=f, fill=(70, 62, 48, 255))
            else:
                dl.text((x, sy0), ch, font=f, fill=(255, 214, 110, 255))
                da.text((x, sy0), ch, font=f, fill=(255, 180, 60, 255))
        x += tmp.textlength(ch, font=f)
    c.over(lay)
    c.over(acesas, blur=22)
    c.over(acesas, blur=8)
    # estacionamento: faixas em perspectiva, postes (um aceso), carros parados
    def chao(d):
        d.rectangle((0, 800, W, H), fill=(28, 28, 34, 255))
        for k in range(-9, 10):
            xt = W / 2 + k * 210
            xb = W / 2 + k * 420
            d.line((xt, 880, xb, H), fill=(170, 170, 160, 120), width=8)
        d.line((0, 880, W, 880), fill=(170, 170, 160, 120), width=8)
        d.rectangle((0, 800, W, 830), fill=(60, 60, 66, 255))          # calçada
    c.draw(chao)
    asf = snoise(W, H, 6, 21)
    c.a[800:] *= (0.9 + 0.2 * asf[800:])[..., None]

    def poste(d, x, top):
        d.rectangle((x - 10, top, x + 10, 1180), fill=(26, 26, 30, 255), outline=LINE, width=4)
        d.line((x, top, x + 110, top - 20), fill=(26, 26, 30, 255), width=14)
        d.rectangle((x + 80, top - 34, x + 160, top - 8), fill=(40, 40, 44, 255), outline=LINE, width=4)
    c.draw(lambda d: [poste(d, 360, 560), poste(d, 1880, 560)])
    c.glow(1990, 560, 60, (255, 210, 140), 1.1)
    c.draw(lambda d: d.polygon([(1950, 560), (2030, 560), (2300, 1240), (1680, 1240)], fill=(255, 200, 120, 34)), blur=20)

    def carro(d, x, y, s, cor):
        d.rounded_rectangle((x, y - 120 * s, x + 380 * s, y), int(40 * s), fill=cor, outline=LINE, width=6)
        d.rounded_rectangle((x + 70 * s, y - 200 * s, x + 290 * s, y - 110 * s), int(40 * s), fill=dark(cor, 0.8), outline=LINE, width=6)
        d.rectangle((x + 95 * s, y - 185 * s, x + 270 * s, y - 120 * s), fill=(18, 22, 30, 255))
        for wx in (x + 80 * s, x + 300 * s):
            d.ellipse((wx - 42 * s, y - 42 * s, wx + 42 * s, y + 42 * s), fill=(14, 14, 16, 255), outline=LINE, width=5)
    c.draw(lambda d: [carro(d, 90, 1010, 1.0, (60, 30, 30, 255)), carro(d, 1580, 990, 0.95, (34, 46, 60, 255))])
    c.grain(5, 7)
    c.vignette(0.5)
    c.save("fachada")


# ================================================================== GUARITA (sala do vigia)
def mon_view(i, w, h):
    """o que cada câmera mostra (cinza-esverdeado de câmera de segurança)"""
    im = Image.new("RGB", (int(w), int(h)), (34, 40, 36))
    d = ImageDraw.Draw(im)
    g = lambda k: (int(60 * k), int(74 * k), int(64 * k))
    if i == 0:      # CAM 01 corredor
        d.polygon([(0, h), (w * 0.4, h * 0.45), (w * 0.6, h * 0.45), (w, h)], fill=g(1.2))
        for k in range(4):
            xx = w * (0.08 + k * 0.08)
            d.rectangle((xx, h * (0.3 + k * 0.03), xx + w * 0.06, h * (0.75 - k * 0.05)), fill=g(0.7))
    elif i == 5:    # CAM 06 escada rolante
        d.polygon([(w * 0.2, h), (w * 0.55, h * 0.2), (w * 0.75, h * 0.2), (w * 0.45, h)], fill=g(1.3))
        for k in range(8):
            yy = h * (0.25 + k * 0.1)
            d.line((w * (0.52 - k * 0.04), yy, w * (0.72 - k * 0.04), yy), fill=g(0.8), width=2)
    elif i == 6:    # CAM 07 estacionamento (vazio)
        d.rectangle((0, h * 0.45, w, h), fill=g(1.0))
        for k in range(-3, 4):
            d.line((w / 2 + k * w * 0.1, h * 0.45, w / 2 + k * w * 0.3, h), fill=g(1.6), width=2)
        d.rectangle((w * 0.8, h * 0.15, w * 0.83, h * 0.6), fill=g(0.6))
    elif i == 11:   # CAM 12 entrada
        d.rectangle((w * 0.3, h * 0.2, w * 0.7, h * 0.9), fill=g(1.4))
        d.line((w / 2, h * 0.2, w / 2, h * 0.9), fill=g(0.6), width=3)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    f = ImageFont.truetype(WINF + "consola.ttf", 14)
    ImageDraw.Draw(im).text((6, 4), f"CAM {i + 1:02d}", font=f, fill=(190, 220, 190))
    return im


def guarita():
    c = Canvas([(0, (30, 34, 44)), (DESK_TOP, (24, 28, 36)), (DESK_TOP + 1, (22, 20, 24)), (H, (14, 13, 15))])
    c.a *= (0.9 + 0.2 * snoise(W, H, 40, 31))[..., None]
    # luminária fluorescente no teto
    c.draw(lambda d: d.rectangle((560, 30, 1120, 54), fill=(230, 240, 250, 255), outline=LINE, width=4))
    c.glow(840, 60, 420, (120, 140, 160), 0.35, ry=120)
    # parede de monitores
    gx0, gy0, gx1, gy1 = MON_GRID
    c.draw(lambda d: d.rectangle((gx0 - 24, gy0 - 24, gx1 + 24, gy1 + 24), fill=(18, 18, 22, 255), outline=LINE, width=8))
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    for i in range(16):
        x0, y0, x1, y1 = mon_rect(i)
        d.rectangle((x0, y0, x1, y1), fill=(10, 10, 12, 255), outline=(50, 50, 56, 255), width=6)
        if i in MON_ON:
            lay.paste(mon_view(i, x1 - x0 - 16, y1 - y0 - 16), (int(x0 + 8), int(y0 + 8)))
        else:
            d.rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), fill=(14, 16, 18, 255))
            d.line((x0 + 20, y0 + 20, x0 + 60, y0 + 14), fill=(40, 44, 50, 255), width=3)     # reflexo
    c.over(lay)
    for i in MON_ON:
        x0, y0, x1, y1 = mon_rect(i)
        c.glow((x0 + x1) / 2, (y0 + y1) / 2, 150, (90, 120, 100), 0.18)
    # vidro da guarita para o corredor escuro do shopping
    vx0, vy0, vx1, vy1 = GLASS

    def corredor(d):
        d.rectangle((vx0, vy0, vx1, vy1), fill=(10, 12, 16, 255))
        cx = (vx0 + vx1) / 2
        d.polygon([(vx0, vy1), (cx - 60, 560), (cx + 60, 560), (vx1, vy1)], fill=(20, 22, 26, 255))
        for k in range(3):
            xx = vx0 + 30 + k * 60
            d.rectangle((xx, 360 + k * 40, xx + 40, 820 - k * 60), fill=(16, 18, 22, 255), outline=(26, 28, 32, 255), width=3)
        d.rectangle((cx + 120, 300, cx + 250, 350), fill=(20, 160, 80, 255))                        # placa SAÍDA
        d.text((cx + 185, 325), "SAÍDA", font=font("Bold", 30), fill=(220, 255, 230, 255), anchor="mm")
    c.draw(corredor)
    c.glow((vx0 + vx1) / 2 + 185, 325, 70, (30, 200, 90), 0.6)
    c.draw(lambda d: [d.line((vx0 + 80 + k * 140, vy0 + 20, vx0 + 10 + k * 140, vy0 + 220), fill=(255, 255, 255, 26), width=24)
                      for k in range(4)], blur=6)
    c.draw(lambda d: d.rectangle((vx0, vy0, vx1, vy1), outline=(70, 72, 80, 255), width=14))
    c.draw(lambda d: d.line(((vx0 + vx1) / 2, vy0, (vx0 + vx1) / 2, vy1), fill=(70, 72, 80, 255), width=10))
    # mesa com rádio, garrafa e a folha plastificada
    def mesa(d):
        d.polygon([(150, DESK_TOP - 60), (1500, DESK_TOP - 60), (1540, DESK_TOP), (110, DESK_TOP)], fill=(92, 70, 52, 255), outline=LINE, width=6)
        d.rectangle((110, DESK_TOP, 1540, DESK_TOP + 40), fill=(66, 50, 38, 255), outline=LINE, width=6)
        d.rectangle((150, DESK_TOP + 40, 190, 1180), fill=(50, 38, 30, 255), outline=LINE, width=5)
        d.rectangle((1460, DESK_TOP + 40, 1500, 1180), fill=(50, 38, 30, 255), outline=LINE, width=5)
        d.polygon([(980, DESK_TOP - 52), (1220, DESK_TOP - 52), (1236, DESK_TOP - 8), (968, DESK_TOP - 8)], fill=(236, 232, 220, 255), outline=(180, 176, 166, 255))
        for k in range(4):
            d.line((990, DESK_TOP - 42 + k * 9, 1180, DESK_TOP - 42 + k * 9), fill=(120, 116, 110, 255), width=2)
        d.rectangle((960, DESK_TOP - 56, 1000, DESK_TOP - 44), fill=(226, 206, 150, 220))
        d.rectangle((1200, DESK_TOP - 56, 1240, DESK_TOP - 44), fill=(226, 206, 150, 220))
        d.rectangle((420, DESK_TOP - 50, 720, DESK_TOP - 18), fill=(30, 30, 34, 255), outline=LINE, width=4)      # teclado
        d.rounded_rectangle((1320, DESK_TOP - 130, 1370, DESK_TOP - 30), 10, fill=(34, 36, 40, 255), outline=LINE, width=4)  # rádio
        d.line((1335, DESK_TOP - 130, 1335, DESK_TOP - 190), fill=LINE, width=6)
        d.rectangle((1328, DESK_TOP - 118, 1362, DESK_TOP - 92), fill=(120, 170, 120, 255))
        d.rounded_rectangle((1400, DESK_TOP - 160, 1450, DESK_TOP - 30), 12, fill=(178, 184, 192, 255), outline=LINE, width=4)  # garrafa
        d.rounded_rectangle((1404, DESK_TOP - 178, 1446, DESK_TOP - 150), 8, fill=(196, 40, 36, 255), outline=LINE, width=4)
    c.draw(mesa)
    # cadeira de escritório (o assento fica atrás de quem senta)
    sx, sy = SEAT

    def cadeira(d):
        d.rounded_rectangle((sx - 120, sy - 330, sx + 120, sy - 60), 30, fill=(30, 30, 36, 255), outline=LINE, width=6)
        d.rounded_rectangle((sx - 140, sy - 20, sx + 140, sy + 30), 18, fill=(36, 36, 42, 255), outline=LINE, width=6)
        d.rectangle((sx - 12, sy + 30, sx + 12, sy + 140), fill=(50, 50, 56, 255), outline=LINE, width=4)
        for dx in (-110, 0, 110):
            d.line((sx, sy + 140, sx + dx, sy + 180), fill=(50, 50, 56, 255), width=14)
            d.ellipse((sx + dx - 16, sy + 172, sx + dx + 16, sy + 204), fill=(20, 20, 24, 255))
    c.draw(cadeira)
    c.glow(840, 420, 700, (40, 60, 50), 0.12, ry=400)
    c.grain(5, 13)
    c.vignette(0.5)
    c.save("guarita")


# ================================================================== FOLHA 2 (regras pra fora do shopping)
def folha2():
    c = Canvas([(0, (40, 34, 30)), (H, (24, 20, 18))])
    c.a *= (0.85 + 0.3 * (snoise(W, H, 60, 5) * 0.6 + snoise(W, H, 14, 6) * 0.4))[..., None]
    x0, y0, x1, y1 = PAPER
    c.draw(lambda d: d.rectangle((x0 + 18, y0 + 26, x1 + 18, y1 + 26), fill=(0, 0, 0, 150)), blur=18)
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    d.rectangle((x0, y0, x1, y1), fill=(232, 228, 214, 255), outline=(200, 196, 186, 255), width=6)
    tf = ImageFont.truetype(WINF + "courbd.ttf", 46)
    big = ImageFont.truetype(WINF + "courbd.ttf", 54)
    ink = (34, 30, 30, 255)
    d.text(((x0 + x1) / 2, y0 + 80), "SHOPPING VALE DO SOL", font=big, fill=ink, anchor="mm")
    d.text(((x0 + x1) / 2, y0 + 140), "REGRAS PARA FORA DO SHOPPING", font=tf, fill=(170, 30, 30, 255), anchor="mm")
    d.line((x0 + 90, y0 + 185, x1 - 90, y0 + 185), fill=ink, width=4)
    RULE_LINES2.clear()
    y = y0 + 250
    RULE_LINES2.append((x0 + 80, y))
    for ln in ["1. Se alguém te chamar pelo nome,", "   NÃO RESPONDA.", "   Nem se for alguém da sua casa."]:
        d.text((x0 + 80, y), ln, font=tf, fill=ink)
        y += 58
    y += 40
    for k in range(4):                       # o resto da folha: borrado, ilegível
        RULE_LINES2.append((x0 + 80, y))
        for j in range(2):
            d.rectangle((x0 + 80, y + 12, x0 + 80 + (820 if j == 0 else 560) - k * 40, y + 34), fill=(60, 56, 54, 150))
            y += 58
        y += 24
    c.over(lay)
    c.draw(lambda d: d.rectangle((x0 + 60, y0 + 470, x1 - 60, y1 - 60), fill=(90, 70, 50, 70)), blur=40)   # mancha
    c.grain(5, 12)
    c.vignette(0.65)
    c.save("folha2")


# ================================================================== CORREDOR (2º andar, luz de emergência, loja 112)
def corredor():
    c = Canvas([(0, (16, 18, 24)), (700, (22, 24, 30)), (CORR_GROUND - 60, (26, 28, 34)), (H, (12, 12, 15))])
    # parede do fundo com lojas fechadas (portas de enrolar)
    def lojas(d):
        for x in range(-40, 1200, 330):
            d.rectangle((x, 330, x + 290, 1060), fill=(30, 32, 38, 255), outline=LINE, width=8)
            for yy in range(345, 1060, 22):
                d.line((x + 8, yy, x + 282, yy), fill=(46, 48, 56, 255), width=8)
            d.rectangle((x, 270, x + 290, 330), fill=(22, 22, 26, 255), outline=LINE, width=6)
        d.rectangle((-10, 250, W + 10, 270), fill=(40, 40, 46, 255))
    c.draw(lojas)
    # loja 112: vitrine de vidro com spot de luz fraco
    vx0, vy0, vx1, vy1 = VITRINE

    def vitrine(d):
        d.rectangle((vx0 - 30, vy0 - 80, vx1 + 30, vy1 + 20), fill=(26, 26, 30, 255), outline=LINE, width=8)
        d.rectangle((vx0, vy0, vx1, vy1), fill=(36, 40, 50, 255))
        d.rectangle((vx0, vy1 - 50, vx1, vy1), fill=(50, 46, 44, 255))                     # base da vitrine
        d.text(((vx0 + vx1) / 2, vy0 - 40), "LOJA 112", font=font("Bold", 46), fill=(120, 116, 110, 255), anchor="mm")
    c.draw(vitrine)
    c.glow(MANEQUIM[0], vy0 + 120, 260, (150, 150, 170), 0.32, ry=420)
    c.draw(lambda d: [d.line((vx0 + 60 + k * 170, vy0 + 10, vx0 + k * 170, vy1 - 60), fill=(255, 255, 255, 22), width=30) for k in range(4)], blur=8)
    # placa de saída verde e luz de emergência
    c.draw(lambda d: (d.rectangle((2020, 160, 2200, 230), fill=(20, 150, 70, 255)),
                      d.text((2110, 195), "SAÍDA", font=font("Bold", 38), fill=(220, 255, 230, 255), anchor="mm")))
    c.glow(2110, 195, 120, (30, 200, 90), 0.5)
    c.draw(lambda d: d.rectangle((560, 120, 700, 150), fill=(255, 220, 160, 255)))
    c.glow(630, 140, 200, (200, 120, 60), 0.35)
    # piso brilhante com reflexos
    def piso(d):
        d.rectangle((0, CORR_GROUND - 60, W, H), fill=(34, 34, 40, 255))
        for k in range(-12, 13):
            d.line((W / 2 + k * 160, CORR_GROUND - 60, W / 2 + k * 420, H), fill=(26, 26, 30, 255), width=4)
        d.rectangle((0, CORR_GROUND - 70, W, CORR_GROUND - 56), fill=(50, 50, 58, 255))
    c.draw(piso)
    c.glow(MANEQUIM[0], CORR_GROUND + 40, 300, (90, 90, 110), 0.18, ry=50)
    c.glow(2110, CORR_GROUND + 40, 160, (20, 120, 60), 0.2, ry=40)
    # guarda-corpo de vidro na frente (mezanino)
    c.draw(lambda d: (d.rectangle((0, CORR_GROUND + 60, W, CORR_GROUND + 72), fill=(120, 124, 130, 200)),
                      [d.line((x, CORR_GROUND + 72, x, H), fill=(90, 94, 100, 160), width=8) for x in range(80, W, 420)]))
    c.grain(5, 17)
    c.vignette(0.6)
    c.save("corredor")


# ================================================================== ESCADA ROLANTE
def escada():
    c = Canvas([(0, (14, 16, 22)), (H, (20, 20, 26))])
    c.a *= (0.9 + 0.2 * snoise(W, H, 50, 41))[..., None]
    (bx, by), (tx, ty) = ESC_BOT, ESC_TOP
    nx, ny = -(ty - by), (tx - bx)
    ln = math.hypot(nx, ny)
    ox, oy = nx / ln * ESC_W / 2, ny / ln * ESC_W / 2

    def corpo(d):
        # piso de baixo e mezanino de cima
        d.rectangle((0, by + 40, W, H), fill=(26, 26, 32, 255))
        d.rectangle((tx - 200, 0, W, ty + 50), fill=(24, 24, 30, 255))
        d.rectangle((tx - 200, ty + 30, W, ty + 60), fill=(60, 62, 70, 255))
        # lateral da escada (lado de baixo)
        d.polygon([(bx - ox - 60, by - oy + 120), (tx - ox, ty - oy + 120), (tx - ox, ty - oy), (bx - ox - 60, by - oy)],
                  fill=(44, 46, 54, 255), outline=LINE)
        # leito dos degraus
        d.polygon([(bx - ox, by - oy), (tx - ox, ty - oy), (tx + ox, ty + oy), (bx + ox, by + oy)], fill=(58, 58, 64, 255), outline=LINE)
        # corrimãos de borracha preta
        for s in (-1, 1):
            d.line((bx + s * ox * 1.15, by + s * oy * 1.15 - 60, tx + s * ox * 1.15, ty + s * oy * 1.15 - 60), fill=(14, 14, 16, 255), width=26)
        d.text((bx - 140, by + 110), "PISO TÉRREO", font=font("Bold", 40), fill=(90, 92, 100, 255))
        d.text((tx + 20, ty - 90), "2º PISO", font=font("Bold", 40), fill=(90, 92, 100, 255))
    c.draw(corpo)
    c.glow(tx, ty - 40, 260, (60, 70, 90), 0.3)
    c.glow(bx, by + 60, 300, (40, 50, 60), 0.25)
    c.grain(5, 19)
    c.vignette(0.55)
    c.save("escada")


def esc_point(u, side=0.0):
    """ponto da escada rolante: u=0 embaixo, 1 em cima; side de -1 a 1 na largura"""
    (bx, by), (tx, ty) = ESC_BOT, ESC_TOP
    nx, ny = -(ty - by), (tx - bx)
    ln = math.hypot(nx, ny)
    return bx + (tx - bx) * u + nx / ln * ESC_W / 2 * side, by + (ty - by) * u + ny / ln * ESC_W / 2 * side


# ================================================================== CÂMERA 7: estacionamento cheio às 3h
def cam7():
    c = Canvas([(0, (10, 12, 16)), (260, (20, 22, 26)), (H, (34, 34, 38))])
    def chao(d):
        d.rectangle((0, 260, W, H), fill=(34, 34, 38, 255))
        for k in range(-10, 11):
            d.line((W / 2 + k * 120, 260, W / 2 + k * 380, H), fill=(120, 120, 116, 90), width=6)
        for yy in (420, 640, 930):
            d.line((0, yy, W, yy), fill=(120, 120, 116, 90), width=6)
    c.draw(chao)
    c.glow(300, 150, 120, (200, 170, 110), 0.5)
    c.draw(lambda d: (d.rectangle((292, 150, 308, 900), fill=(20, 20, 24, 255)), d.rectangle((260, 140, 360, 160), fill=(36, 36, 40, 255))))
    CARS.clear()
    rows = [(400, 0.42, 9), (620, 0.62, 7), (910, 0.92, 5)]      # (base_y, escala, quantos) — do fundo para a frente
    for r, (base, s, n) in enumerate(rows):
        span = W * (0.55 + 0.4 * r / 2)
        for k in range(n):
            cx = W / 2 - span / 2 + span * (k + 0.5) / n
            CARS.append((cx, base, s, r))
    cores = [(70, 30, 30), (40, 50, 64), (80, 80, 84), (30, 30, 34), (90, 80, 60), (50, 60, 50)]

    def carros(d):
        for i, (cx, base, s, r) in enumerate(CARS):
            w, h = 300 * s, 180 * s
            cor = cores[i % len(cores)] + (255,)
            d.rounded_rectangle((cx - w / 2, base - h * 0.55, cx + w / 2, base), int(40 * s), fill=cor, outline=LINE, width=max(2, int(6 * s)))
            d.polygon([(cx - w * 0.36, base - h * 0.55), (cx + w * 0.36, base - h * 0.55), (cx + w * 0.28, base - h), (cx - w * 0.28, base - h)],
                      fill=dark(cor[:3], 0.8) + (255,), outline=LINE)
            d.polygon([(cx - w * 0.3, base - h * 0.58), (cx + w * 0.3, base - h * 0.58), (cx + w * 0.23, base - h * 0.93), (cx - w * 0.23, base - h * 0.93)],
                      fill=(16, 18, 22, 255))                                                     # para-brisa
            hx = cx - w * 0.12                                                                  # cabeça do motorista
            d.ellipse((hx - w * 0.08, base - h * 0.92, hx + w * 0.08, base - h * 0.66), fill=(4, 4, 6, 255))
            d.rectangle((hx - w * 0.12, base - h * 0.7, hx + w * 0.12, base - h * 0.58), fill=(4, 4, 6, 255))
            for sx in (-1, 1):                                                                   # faróis apagados
                d.ellipse((cx + sx * w * 0.36 - w * 0.07, base - h * 0.42, cx + sx * w * 0.36 + w * 0.07, base - h * 0.26), fill=(70, 70, 64, 255), outline=LINE)
            d.rectangle((cx - w * 0.2, base - h * 0.2, cx + w * 0.2, base - h * 0.08), fill=(20, 20, 22, 255))
    c.draw(carros)
    c.grain(6, 23)
    c.vignette(0.45)
    c.save("cam7")


def headlights(i):
    """posição (x, y, raio) dos dois faróis do carro i"""
    cx, base, s, r = CARS[i]
    w, h = 300 * s, 180 * s
    return [(cx + sx * w * 0.36, base - h * 0.34, w * 0.08) for sx in (-1, 1)]


# ================================================================== ENTRADA (porta de vidro, de dentro)
def entrada():
    c = Canvas([(0, (18, 18, 24)), (H, (14, 14, 18))])
    x0, y0, x1, y1 = ENT_DOOR

    def lado_de_fora(d):
        d.rectangle((x0, y0, x1, y1), fill=(30, 40, 66, 255))
        d.rectangle((x0, ENT_OUT_GROUND - 140, x1, y1), fill=(40, 42, 50, 255))                  # estacionamento lá fora
        for k in range(-4, 5):
            d.line(((x0 + x1) / 2 + k * 140, ENT_OUT_GROUND - 140, (x0 + x1) / 2 + k * 260, y1), fill=(90, 92, 96, 120), width=5)
    c.draw(lado_de_fora)
    c.glow((x0 + x1) / 2, y0 + 120, 500, (70, 90, 140), 0.35, ry=200)                                 # céu começando a clarear
    c.glow(x1 - 120, ENT_OUT_GROUND - 260, 70, (255, 200, 130), 0.8)                                  # poste lá fora

    def porta(d):
        d.rectangle((0, 0, x0, H), fill=(26, 26, 32, 255))
        d.rectangle((x1, 0, W, H), fill=(26, 26, 32, 255))
        d.rectangle((0, 0, W, y0), fill=(22, 22, 28, 255))
        d.rectangle((x0, y0, x1, y1), outline=(70, 72, 80, 255), width=22)
        d.line(((x0 + x1) / 2, y0, (x0 + x1) / 2, y1), fill=(70, 72, 80, 255), width=18)
        for xx in ((x0 + x1) / 2 - 60, (x0 + x1) / 2 + 40):
            d.rounded_rectangle((xx, y0 + 380, xx + 20, y0 + 560), 8, fill=(170, 172, 180, 255))       # puxadores
        d.rectangle((0, y1, W, H), fill=(36, 36, 42, 255))                                              # piso de dentro
        for k in range(0, W, 160):
            d.line((k, y1, k - 200, H), fill=(28, 28, 34, 255), width=4)
        d.text(((x0 + x1) / 2, y0 - 60), "ENTRADA PRINCIPAL", font=font("Bold", 40), fill=(110, 112, 120, 255), anchor="mm")
        d.ellipse((140, 820, 380, 1120), fill=(18, 40, 26, 255))                                          # planta
        d.rectangle((200, 1050, 320, 1180), fill=(70, 50, 40, 255), outline=LINE, width=5)
    c.draw(porta)
    c.grain(5, 29)
    c.vignette(0.5)
    c.save("entrada")


# ================================================================== COZINHA (casa, de manhã)
def cozinha():
    c = Canvas([(0, (168, 150, 128)), (COZ_GROUND - 80, (150, 132, 112)), (COZ_GROUND - 79, (120, 100, 84)), (H, (96, 80, 66))])

    def moveis(d):
        d.rectangle((1360, 160, 1760, 560), fill=(190, 220, 240, 255), outline=LINE, width=10)          # janela
        d.line((1560, 160, 1560, 560), fill=LINE, width=10)
        d.line((1360, 360, 1760, 360), fill=LINE, width=10)
        d.rectangle((150, 160, 1250, 440), fill=(206, 196, 176, 255), outline=LINE, width=8)              # armários de cima
        for x in range(150, 1250, 275):
            d.rectangle((x + 10, 170, x + 280, 430), outline=dark((206, 196, 176), 0.75), width=5)
            d.ellipse((x + 250, 290, x + 264, 304), fill=(120, 110, 96, 255))
        d.rectangle((150, 700, 1700, 1060), fill=(196, 186, 166, 255), outline=LINE, width=8)              # balcão
        d.rectangle((130, 660, 1720, 710), fill=(110, 104, 98, 255), outline=LINE, width=6)
        d.rectangle((700, 560, 1020, 662), fill=(60, 60, 64, 255), outline=LINE, width=6)                  # fogão
        d.rounded_rectangle((760, 520, 900, 570), 14, fill=(40, 40, 44, 255), outline=LINE, width=5)       # panela
        d.line((900, 540, 980, 530), fill=LINE, width=10)
        d.rectangle((1820, 380, 2160, 1060), fill=(226, 226, 222, 255), outline=LINE, width=8)             # geladeira
        d.line((1820, 620, 2160, 620), fill=LINE, width=6)
        d.rectangle((2120, 450, 2134, 560), fill=(150, 150, 150, 255))
        d.rectangle((0, 0, 120, COZ_GROUND), fill=(140, 120, 100, 255), outline=LINE, width=8)            # batente da porta
    c.draw(moveis)
    c.glow(1560, 360, 380, (255, 240, 210), 0.35, ry=280)
    c.draw(lambda d: d.polygon([(1360, 560), (1760, 560), (1960, 1296), (1160, 1296)], fill=(255, 240, 200, 40)), blur=30)
    c.draw(lambda d: [d.ellipse((800 + k * 25, 470 - k * 60, 850 + k * 25, 520 - k * 60), fill=(255, 255, 255, 40)) for k in range(4)], blur=10)
    c.grain(4, 31)
    c.vignette(0.45)
    c.save("cozinha")


# ================================================================== PRAÇA DE ALIMENTAÇÃO (madrugada, piso molhado)
def praca():
    c = Canvas([(0, (12, 13, 18)), (600, (18, 19, 24)), (PRACA_GROUND - 80, (22, 22, 28)), (H, (10, 10, 13))])

    def quiosques(d):
        nomes = ("PASTEL", "AÇAÍ", "BURGER", "YAKISOBA", "SUCOS")
        for k, x in enumerate(range(60, W, 450)):
            d.rectangle((x, 300, x + 400, 900), fill=(28, 28, 34, 255), outline=LINE, width=8)
            for yy in range(400, 900, 20):
                d.line((x + 8, yy, x + 392, yy), fill=(40, 40, 48, 255), width=8)
            d.rectangle((x, 300, x + 400, 390), fill=(36, 34, 40, 255), outline=LINE, width=6)
            d.text((x + 200, 345), nomes[k % len(nomes)], font=font("Black", 44), fill=(80, 74, 70, 255), anchor="mm")
    c.draw(quiosques)

    def piso(d):
        d.rectangle((0, PRACA_GROUND - 80, W, H), fill=(30, 30, 36, 255))
        for k in range(-14, 15):
            d.line((W / 2 + k * 150, PRACA_GROUND - 80, W / 2 + k * 380, H), fill=(24, 24, 30, 255), width=4)
        for yy in (PRACA_GROUND - 20, PRACA_GROUND + 60):
            d.line((0, yy, W, yy), fill=(24, 24, 30, 255), width=4)
    c.draw(piso)
    c.draw(lambda d: d.ellipse((560, PRACA_GROUND - 60, 1560, PRACA_GROUND + 120), fill=(70, 80, 100, 70)), blur=24)   # poça

    def mesas(d):
        for x, y, s in ((200, 1060, 1.0), (1780, 1040, 1.0), (2150, 1100, 1.1)):
            d.ellipse((x - 150 * s, y - 230 * s, x + 150 * s, y - 190 * s), fill=(60, 56, 52, 255), outline=LINE, width=6)
            d.rectangle((x - 10, y - 200 * s, x + 10, y), fill=(40, 40, 44, 255))
            for sx in (-1, 1):                                    # cadeiras de cabeça pra baixo em cima da mesa
                cx = x + sx * 70 * s
                d.rectangle((cx - 50 * s, y - 330 * s, cx + 50 * s, y - 240 * s), fill=(80, 40, 36, 255), outline=LINE, width=5)
                d.line((cx - 40 * s, y - 330 * s, cx - 40 * s, y - 420 * s), fill=LINE, width=8)
                d.line((cx + 40 * s, y - 330 * s, cx + 40 * s, y - 420 * s), fill=LINE, width=8)
    c.draw(mesas)

    def placa_molhado(d):
        x, y = 1600, PRACA_GROUND
        d.polygon([(x - 70, y), (x - 20, y - 220), (x + 20, y - 220), (x + 70, y)], fill=(236, 196, 30, 255), outline=LINE)
        d.text((x, y - 140), "PISO", font=font("Black", 26), fill=LINE, anchor="mm")
        d.text((x, y - 105), "MOLHADO", font=font("Black", 15), fill=LINE, anchor="mm")
        bx, by = BALDE                                             # balde de limpeza
        d.polygon([(bx - 70, by - 130), (bx + 70, by - 130), (bx + 55, by), (bx - 55, by)], fill=(40, 70, 140, 255), outline=LINE)
        d.ellipse((bx - 72, by - 146, bx + 72, by - 116), fill=(30, 46, 80, 255), outline=LINE, width=4)
        d.arc((bx - 60, by - 200, bx + 60, by - 90), 200, 340, fill=(170, 170, 176, 255), width=6)
    c.draw(placa_molhado)
    c.glow(1150, 120, 160, (220, 140, 70), 0.3)                    # única luz de emergência acesa
    c.draw(lambda d: d.rectangle((1080, 100, 1220, 130), fill=(255, 220, 160, 255)))
    c.glow(1100, PRACA_GROUND + 30, 420, (60, 70, 90), 0.14, ry=60)
    c.grain(6, 37)
    c.vignette(0.65)
    c.save("praca")


# ================================================================== PORTA DE CASA (de dentro, de manhã)
def porta_casa():
    c = Canvas([(0, (120, 106, 92)), (CASA_GROUND - 70, (104, 92, 80)), (CASA_GROUND - 69, (84, 66, 52)), (H, (60, 48, 38))])
    x0, y0, x1, y1 = CASA_DOOR

    def lado_de_fora(d):
        d.rectangle((x0, y0, x1, y1), fill=(214, 226, 236, 255))                     # manhã clara lá fora
        d.rectangle((x0, y1 - 260, x1, y1), fill=(150, 150, 150, 255))                # calçada
        d.rectangle((x0, y0 + 200, x0 + 260, y1 - 260), fill=(186, 170, 150, 255))   # casa do vizinho
        d.polygon([(x0, y0 + 200), (x0 + 130, y0 + 90), (x0 + 260, y0 + 200)], fill=(150, 80, 70, 255))
    c.draw(lado_de_fora)
    c.glow((x0 + x1) / 2, (y0 + y1) / 2, 420, (255, 245, 220), 0.25, ry=500)
    cx0, cy0, cx1, cy1 = CASA_COZ

    def casa(d):
        d.rectangle((x0 - 30, y0 - 30, x1 + 30, y1), outline=(70, 52, 40, 255), width=30)                   # batente
        d.polygon([(x0 - 15, y0), (x0 - 260, y0 - 60), (x0 - 260, y1 + 50), (x0 - 15, y1)], fill=(110, 70, 46, 255), outline=LINE)  # folha aberta
        d.ellipse((x0 - 230, (y0 + y1) / 2, x0 - 200, (y0 + y1) / 2 + 30), fill=(200, 180, 90, 255))
        d.rectangle((cx0, cy0, cx1, cy1), fill=(36, 30, 26, 255), outline=(70, 52, 40, 255), width=24)        # vão da cozinha, escuro
        d.rectangle((cx0 + 24, cy0 + 300, cx1 - 24, cy0 + 340), fill=(54, 46, 40, 255))                      # balcão lá dentro
        d.rectangle((1220, 520, 1460, 700), fill=(150, 140, 120, 255), outline=LINE, width=8)                 # quadro na parede
        d.ellipse((1290, 560, 1390, 660), fill=(110, 130, 110, 255))
        d.rectangle((1200, 900, 1480, 940), fill=(90, 62, 44, 255), outline=LINE, width=6)                    # aparador com chaves
        d.rectangle((1220, 940, 1240, CASA_GROUND - 60), fill=(70, 48, 34, 255))
        d.rectangle((1440, 940, 1460, CASA_GROUND - 60), fill=(70, 48, 34, 255))
        d.rectangle((0, CASA_GROUND - 70, W, H), fill=(84, 66, 52, 255))
        for k in range(0, W, 180):
            d.line((k, CASA_GROUND - 70, k - 120, H), fill=(70, 54, 42, 255), width=5)
        d.polygon([(x0, CASA_GROUND - 70), (x1, CASA_GROUND - 70), (x1 + 200, H), (x0 - 200, H)], fill=(200, 190, 170, 50))   # luz da porta no chão
    c.draw(casa)
    c.a[cy0 + 24:cy1, cx0 + 24:cx1 - 24] *= 0.75
    c.grain(4, 41)
    c.vignette(0.5)
    c.save("porta_casa")


# ================================================================== CASA VISTA DE FORA (manhã)
def casa_fora():
    c = Canvas([(0, (176, 200, 220)), (240, (210, 220, 228)), (241, (226, 206, 156)), (CF_GROUND, (214, 192, 140)),
                (CF_GROUND + 1, (150, 146, 140)), (H, (120, 118, 114))])
    x0, y0, x1, y1 = CF_DOOR
    fx0, fy0, fx1, fy1 = CF_FUNDO

    def fachada(d):
        d.rectangle((0, 200, W, 250), fill=(150, 80, 66, 255), outline=LINE, width=6)                 # beiral do telhado
        for wx in (240, 1760):                                                                        # janelas com cortina
            d.rectangle((wx, 380, wx + 360, 780), fill=(70, 82, 96, 255), outline=LINE, width=10)
            d.rectangle((wx + 10, 390, wx + 120, 770), fill=(196, 170, 130, 255))
            d.rectangle((wx + 240, 390, wx + 350, 770), fill=(196, 170, 130, 255))
            d.rectangle((wx - 20, 780, wx + 380, 810), fill=(200, 190, 170, 255), outline=LINE, width=5)
        # corredor lá dentro (perspectiva até a cozinha)
        d.rectangle((x0, y0, x1, y1), fill=(92, 76, 62, 255))
        d.polygon([(x0, y1), (fx0, fy1), (fx1, fy1), (x1, y1)], fill=(84, 64, 50, 255))                # chão do corredor
        d.polygon([(x0, y0), (fx0, fy0), (fx0, fy1), (x0, y1)], fill=(110, 94, 78, 255))               # parede esquerda
        d.polygon([(x1, y0), (fx1, fy0), (fx1, fy1), (x1, y1)], fill=(100, 84, 70, 255))               # parede direita
        d.polygon([(x0, y0), (x1, y0), (fx1, fy0), (fx0, fy0)], fill=(124, 110, 96, 255))              # teto
        d.rectangle((fx0, fy0, fx1, fy1), fill=(40, 32, 28, 255), outline=(70, 52, 40, 255), width=8)  # vão escuro da cozinha
        for k in range(1, 5):
            u = k / 5
            d.line((x0 + (fx0 - x0) * u, y1 + (fy1 - y1) * u, x1 + (fx1 - x1) * u, y1 + (fy1 - y1) * u), fill=(70, 52, 40, 255), width=3)
        # batente e porta aberta para dentro
        d.rectangle((x0 - 34, y0 - 34, x1 + 34, y1), outline=(236, 230, 218, 255), width=34)
        d.polygon([(x1 - 4, y0 + 6), (x1 - 120, y0 + 60), (x1 - 120, y1 - 30), (x1 - 4, y1)], fill=(110, 70, 46, 255), outline=LINE)
        d.rectangle((x0 - 120, y1, x1 + 120, y1 + 40), fill=(170, 160, 150, 255), outline=LINE, width=5)  # degrau
        d.text(((x0 + x1) / 2, y0 - 80), "0", font=font("Black", 60), fill=(60, 50, 40, 255), anchor="mm")
        d.rectangle((1520, 860, 1600, 1150), fill=(110, 70, 50, 255), outline=LINE, width=5)          # vaso de planta
        d.ellipse((1460, 700, 1660, 900), fill=(60, 110, 60, 255), outline=LINE, width=5)
    c.draw(fachada)
    c.a[y0:y1, x0:x1] *= 0.85
    c.glow((fx0 + fx1) / 2, (fy0 + fy1) / 2, 120, (120, 90, 60), 0.25)
    c.glow(W / 2, 0, 900, (255, 246, 220), 0.2, ry=300)
    c.grain(4, 43)
    c.vignette(0.45)
    c.save("casa_fora")


# ================================================================== CORREDOR DE CASA (ep. 5)
MADEIRA, MADEIRA_ESC = (132, 92, 60), (96, 64, 42)


def _quadro(d, box, fundo, moldura=(70, 50, 36), conteudo=None):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=moldura + (255,), outline=LINE, width=5)
    d.rectangle((x0 + 12, y0 + 12, x1 - 12, y1 - 12), fill=fundo + (255,))
    if conteudo:
        conteudo(d, x0 + 12, y0 + 12, x1 - 12, y1 - 12)


def _foto_familia(d, x0, y0, x1, y1):
    """foto da mãe com o filho (dois bonequinhos sorrindo)"""
    d.rectangle((x0, y0 + (y1 - y0) * 0.62, x1, y1), fill=(120, 170, 110, 255))
    for k, (cx, cor, pele, cab) in enumerate((((x0 * 0.62 + x1 * 0.38), (150, 44, 62), (238, 202, 172), (64, 40, 28)),
                                              ((x0 * 0.3 + x1 * 0.7), (236, 236, 232), (242, 210, 182), (30, 22, 18)))):
        r = (x1 - x0) * (0.13 if k == 0 else 0.11)
        cy = y0 + (y1 - y0) * (0.36 if k == 0 else 0.44)
        d.rectangle((cx - r * 0.9, cy + r, cx + r * 0.9, y1), fill=cor + (255,), outline=LINE)
        if k == 0:
            d.ellipse((cx - r * 1.15, cy - r * 1.1, cx + r * 1.15, cy + r * 1.6), fill=cab + (255,))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=pele + (255,), outline=LINE, width=2)
        if k == 1:
            d.chord((cx - r, cy - r * 1.05, cx + r, cy + r * 0.2), 180, 360, fill=cab + (255,))
        d.arc((cx - r * 0.45, cy - r * 0.1, cx + r * 0.45, cy + r * 0.5), 20, 160, fill=LINE, width=2)


def _planta(d, cx, base, alt, vaso=(176, 96, 64)):
    """vaso com folhas grandes"""
    import math as _m
    for k in range(9):
        ang = _m.radians(-150 + k * 15)
        L = alt * (0.75 + 0.25 * ((k * 37) % 5) / 4)
        tx, ty = cx + _m.cos(ang) * L * 0.7, base - alt * 0.25 + _m.sin(ang) * L
        mx, my = (cx + tx) / 2, (base - alt * 0.25 + ty) / 2
        w = alt * 0.09
        d.polygon([(cx, base - alt * 0.22), (mx - w, my), (tx, ty), (mx + w, my)], fill=(58 + k * 4, 118 + k * 3, 62, 255), outline=(30, 60, 34, 255))
    d.polygon([(cx - alt * 0.2, base - alt * 0.28), (cx + alt * 0.2, base - alt * 0.28), (cx + alt * 0.15, base), (cx - alt * 0.15, base)],
              fill=vaso + (255,), outline=LINE)
    d.rectangle((cx - alt * 0.22, base - alt * 0.31, cx + alt * 0.22, base - alt * 0.26), fill=tuple(int(v * 0.8) for v in vaso) + (255,), outline=LINE)


def corredor_casa():
    c = Canvas([(0, (150, 132, 112)), (CC_GROUND - 90, (132, 116, 98)), (CC_GROUND - 89, (98, 72, 52)), (H, (70, 52, 38))])
    x0, y0, x1, y1 = CC_COZ

    def corpo(d):
        d.polygon([(0, 0), (x0, y0), (x0, y1), (0, H)], fill=(176, 150, 120, 255))          # parede esquerda (bege)
        d.polygon([(W, 0), (x1, y0), (x1, y1), (W, H)], fill=(160, 136, 110, 255))          # parede direita
        d.polygon([(0, 0), (W, 0), (x1, y0), (x0, y0)], fill=(196, 184, 166, 255))          # teto
        d.polygon([(0, H), (W, H), (x1, y1), (x0, y1)], fill=(120, 84, 56, 255))            # chão de taco
        for k in range(-10, 11):
            d.line(((x0 + x1) / 2 + k * 22, y1, W / 2 + k * 220, H), fill=(98, 68, 46, 255), width=4)
        for yy in (1040, 1090, 1150, 1220):                                                   # juntas do taco
            fx = (yy - y1) / (H - y1)
            d.line((x0 - fx * x0, yy, x1 + fx * (W - x1), yy), fill=(104, 72, 48, 255), width=3)
        # rodapé
        d.line((0, H - 30, x0, y1 - 6), fill=(236, 226, 210, 255), width=16)
        d.line((W, H - 30, x1, y1 - 6), fill=(236, 226, 210, 255), width=16)
        # vão da cozinha lá no fundo (aceso), com um pedaço da cozinha
        d.rectangle((x0, y0, x1, y1), fill=(240, 222, 176, 255), outline=(70, 52, 40, 255), width=14)
        d.rectangle((x0 + 14, y0 + 60, x0 + 170, y0 + 200), fill=(168, 120, 80, 255), outline=LINE, width=4)      # armário
        d.rectangle((x1 - 150, y0 + 80, x1 - 14, y1 - 14), fill=(222, 226, 230, 255), outline=LINE, width=4)    # geladeira
        d.line((x1 - 140, y0 + 300, x1 - 24, y0 + 300), fill=LINE, width=4)
        d.rectangle((x0 + 14, y0 + 330, x1 - 150, y0 + 380), fill=(150, 120, 90, 255))                          # balcão
        d.rectangle((x0 + 14, y0 + 380, x1 - 150, y1 - 14), fill=(196, 164, 120, 255))
        for xx in range(x0 + 60, x1 - 160, 90):
            d.line((xx, y0 + 390, xx, y1 - 24), fill=(150, 120, 90, 255), width=3)
        # porta da frente com olho mágico e maçaneta
        px0, py0, px1, py1 = CC_PORTA
        d.polygon([(px0 - 20, py0 - 30), (px1 + 18, py0 + 70), (px1 + 18, py1 - 30), (px0 - 20, py1 + 10)], fill=(236, 226, 210, 255))
        d.polygon([(px0, py0), (px1, py0 + 90), (px1, py1 - 40), (px0, py1)], fill=(108, 70, 46, 255), outline=LINE)
        for (a0, a1) in ((0.12, 0.45), (0.55, 0.9)):                                          # almofadas da porta
            d.polygon([(px0 + 60, py0 + (py1 - py0) * a0), (px1 - 60, py0 + 90 + (py1 - py0 - 130) * a0 + 10),
                       (px1 - 60, py0 + 90 + (py1 - py0 - 130) * a1), (px0 + 60, py0 + (py1 - py0) * a1)], outline=(80, 50, 32, 255), width=5)
        d.ellipse((px1 - 70, (py0 + py1) / 2, px1 - 40, (py0 + py1) / 2 + 30), fill=(210, 186, 90, 255), outline=LINE)
        d.ellipse((px0 + (px1 - px0) * 0.5 - 9, py0 + 250, px0 + (px1 - px0) * 0.5 + 9, py0 + 268), fill=(40, 40, 40, 255))
        d.rectangle((px1 + 50, 640, px1 + 86, 690), fill=(240, 236, 228, 255), outline=LINE, width=3)                # interruptor
        # tapete de entrada e capacho
        d.polygon([(330, 1200), (760, 1230), (700, 1296), (180, 1296)], fill=(150, 60, 50, 255))
        # aparador com abajur, chaves e porta-retrato
        d.rectangle((760, 880, 1090, 905), fill=MADEIRA + (255,), outline=LINE, width=4)
        d.rectangle((780, 905, 1070, 1000), fill=MADEIRA_ESC + (255,), outline=LINE, width=4)
        d.line((925, 905, 925, 1000), fill=LINE, width=3)
        for xx in (880, 970):
            d.ellipse((xx - 8, 945, xx + 8, 961), fill=(210, 186, 90, 255))
        d.rectangle((790, 1000, 806, 1075), fill=MADEIRA_ESC + (255,))
        d.rectangle((1044, 1000, 1060, 1060), fill=MADEIRA_ESC + (255,))
        d.rectangle((815, 820, 830, 880), fill=(60, 56, 52, 255))                                                    # abajur
        d.polygon([(770, 820), (875, 820), (850, 740), (795, 740)], fill=(240, 222, 170, 255), outline=LINE)
        d.ellipse((900, 864, 980, 884), fill=(200, 196, 190, 255), outline=LINE, width=3)                            # pote das chaves
        d.line((930, 872, 950, 858), fill=(220, 190, 90, 255), width=5)
        _quadro(d, (1000, 790, 1070, 880), (236, 230, 220), conteudo=_foto_familia)
        # quadros na parede da direita: foto de família grande e paisagem
        _quadro(d, (1740, 360, 1960, 560), (236, 230, 220), conteudo=_foto_familia)
        _quadro(d, (2010, 420, 2230, 620), (150, 196, 226), moldura=(196, 170, 120),
                conteudo=lambda d_, a_, b_, c_, e_: (d_.polygon([(a_, e_), ((a_ + c_) / 2, b_ + 50), (c_, e_)], fill=(90, 130, 90, 255)),
                                                     d_.ellipse((c_ - 60, b_ + 20, c_ - 20, b_ + 60), fill=(250, 220, 120, 255))))
        # cabideiro com casaco
        d.rectangle((1760, 640, 1980, 656), fill=MADEIRA + (255,), outline=LINE, width=3)
        for xx in (1800, 1870, 1940):
            d.line((xx, 656, xx, 676), fill=LINE, width=6)
        d.polygon([(1830, 668), (1910, 668), (1930, 860), (1810, 860)], fill=(70, 96, 130, 255), outline=LINE)
        d.ellipse((1060, 200, 1240, 250), fill=(250, 240, 210, 255), outline=(200, 190, 170, 255))                   # plafon
    c.draw(corpo)
    c.draw(lambda d: _planta(d, 1700, 1080, 330))                                             # planta grande perto da cozinha
    c.glow((x0 + x1) / 2, (y0 + y1) / 2, 360, (255, 220, 160), 0.4, ry=420)
    c.glow(822, 790, 160, (255, 226, 160), 0.35)                                               # luz do abajur
    c.glow(1150, 225, 260, (255, 240, 210), 0.25, ry=120)
    c.draw(lambda d: d.polygon([(x0, y1), (x1, y1), (x1 + 260, H), (x0 - 260, H)], fill=(255, 220, 160, 40)), blur=30)
    c.draw(lambda d: d.polygon([(1180, 1040), (1500, 1040), (1640, 1296), (1000, 1296)], fill=(70, 96, 120, 255), outline=(40, 56, 72, 255)))  # passadeira
    c.grain(4, 51)
    c.vignette(0.5)
    c.save("corredor_casa")


# ================================================================== COZINHA VISTA DA PORTA (ep. 5)
def _cadeira(d, cx, seat, k, so_frente=False, so_fundo=False):
    """cadeira de madeira (mesmo modelo para todos): encosto com travessa, assento e pernas. k = escala."""
    pw = 22 * k
    if not so_frente:
        d.rectangle((cx - 118 * k, seat - 210 * k, cx + 118 * k, seat - 178 * k), fill=MADEIRA + (255,), outline=LINE, width=5)
        d.rectangle((cx - 110 * k, seat - 120 * k, cx + 110 * k, seat - 100 * k), fill=MADEIRA_ESC + (255,), outline=LINE, width=4)
        for sg in (-1, 1):
            d.rectangle((cx + sg * 112 * k - pw / 2, seat - 215 * k, cx + sg * 112 * k + pw / 2, seat), fill=MADEIRA + (255,), outline=LINE, width=4)
    if so_fundo:
        return
    d.rectangle((cx - 132 * k, seat - 4 * k, cx + 132 * k, seat + 26 * k), fill=MADEIRA + (255,), outline=LINE, width=5)     # assento
    for sg in (-1, 1):
        d.rectangle((cx + sg * 115 * k - pw / 2, seat + 26 * k, cx + sg * 115 * k + pw / 2, seat + 200 * k), fill=MADEIRA_ESC + (255,), outline=LINE, width=4)
    d.line((cx - 115 * k, seat + 130 * k, cx + 115 * k, seat + 130 * k), fill=LINE, width=int(8 * k))


def cozinha_porta():
    import math as _m
    c = Canvas([(0, (226, 214, 190)), (800, (214, 200, 176)), (801, (176, 160, 140)), (H, (150, 134, 116))])
    vx0, vy0, vx1, vy1 = CP_VAO

    def cozinha(d):
        for x in range(0, W, 64):                                    # azulejo
            d.line((x, 380, x, 600), fill=(206, 198, 180, 255), width=3)
        for y in range(380, 600, 55):
            d.line((0, y, W, y), fill=(206, 198, 180, 255), width=3)
        for y in range(820, H, 70):                                  # piso
            d.line((0, y, W, y), fill=(160, 144, 126, 255), width=3)
        for k in range(-12, 13):
            d.line((W / 2 + k * 90, 800, W / 2 + k * 190, H), fill=(160, 144, 126, 255), width=3)
        # armários de cima
        for (a_, b_) in ((360, 560), (920, 1500)):
            d.rectangle((a_, 110, b_, 370), fill=(168, 120, 80, 255), outline=LINE, width=7)
            n = max(1, round((b_ - a_) / 200))
            for i in range(n):
                xx = a_ + (b_ - a_) * i / n
                d.rectangle((xx + 10, 122, xx + (b_ - a_) / n - 10, 358), outline=(130, 92, 60, 255), width=5)
                d.rectangle((xx + (b_ - a_) / n - 34, 320, xx + (b_ - a_) / n - 24, 350), fill=(220, 210, 190, 255))
        # janela com cortininha e vasinho no parapeito
        d.rectangle((600, 150, 880, 470), fill=(176, 214, 236, 255), outline=LINE, width=10)
        d.line((740, 150, 740, 470), fill=LINE, width=8)
        d.polygon([(600, 150), (680, 150), (640, 300), (600, 330)], fill=(236, 200, 120, 255), outline=LINE)
        d.polygon([(880, 150), (800, 150), (840, 300), (880, 330)], fill=(236, 200, 120, 255), outline=LINE)
        d.rectangle((590, 470, 890, 488), fill=(236, 230, 220, 255), outline=LINE, width=4)
        # balcão de baixo com portas
        d.rectangle((360, 612, 1500, 800), fill=(150, 104, 70, 255), outline=LINE, width=6)
        for i in range(6):
            xx = 360 + 190 * i
            d.rectangle((xx + 10, 625, xx + 180, 790), outline=(116, 80, 52, 255), width=5)
            d.rectangle((xx + 85, 640, xx + 105, 650), fill=(220, 210, 190, 255))
        d.rectangle((340, 588, 1520, 614), fill=(96, 92, 92, 255), outline=LINE, width=5)          # tampo de granito
        # pia, torneira e escorredor
        d.rectangle((610, 592, 870, 606), fill=(190, 196, 202, 255), outline=LINE, width=3)
        d.arc((690, 500, 790, 600), 180, 360, fill=(170, 176, 184, 255), width=12)
        d.line((790, 550, 790, 594), fill=(170, 176, 184, 255), width=12)
        d.rectangle((380, 540, 510, 590), outline=(170, 176, 184, 255), width=5)                # escorredor (longe da mãe)
        for k in range(5):
            d.ellipse((390 + k * 22, 490, 420 + k * 22, 588), fill=(240, 240, 236, 255), outline=LINE, width=3)
        # fogão com panela e chaleira, pano de prato
        d.rectangle((1100, 588, 1340, 800), fill=(226, 228, 230, 255), outline=LINE, width=6)
        d.rectangle((1100, 570, 1340, 592), fill=(60, 60, 64, 255), outline=LINE, width=4)
        d.rectangle((1130, 640, 1310, 760), fill=(60, 60, 64, 255), outline=LINE, width=5)
        d.line((1130, 625, 1310, 625), fill=LINE, width=8)
        d.polygon([(1180, 625), (1230, 625), (1222, 700), (1188, 700)], fill=(206, 76, 66, 255), outline=LINE)
        d.rectangle((1140, 500, 1220, 570), fill=(70, 72, 80, 255), outline=LINE, width=4)        # panela
        d.line((1220, 515, 1270, 505), fill=LINE, width=8)
        d.ellipse((1250, 510, 1320, 572), fill=(200, 60, 50, 255), outline=LINE, width=4)        # chaleira
        d.line((1300, 530, 1335, 505), fill=LINE, width=6)
        # cafeteira e fruteira no balcão
        d.rectangle((1400, 490, 1470, 588), fill=(40, 40, 44, 255), outline=LINE, width=4)
        d.rectangle((1410, 540, 1460, 580), fill=(110, 70, 40, 255))
        d.chord((1460 - 520, 540, 1460 - 380, 600), 0, 180, fill=(196, 180, 150, 255), outline=LINE, width=4)   # fruteira
        for k, cor in enumerate(((230, 60, 50), (250, 200, 50), (240, 140, 40), (120, 180, 60))):
            d.ellipse((952 + k * 28, 544 - (k % 2) * 14, 990 + k * 28, 582 - (k % 2) * 14), fill=cor + (255,), outline=LINE, width=2)
        # geladeira com ímãs e desenho de criança
        d.rounded_rectangle((1540, 160, 1820, 800), 26, fill=(232, 236, 238, 255), outline=LINE, width=7)
        d.line((1546, 380, 1814, 380), fill=LINE, width=6)
        for yy in ((250, 340), (440, 600)):
            d.rectangle((1560, yy[0], 1574, yy[1]), fill=(170, 176, 184, 255), outline=LINE, width=2)
        d.rectangle((1640, 430, 1760, 560), fill=(250, 250, 246, 255), outline=LINE, width=3)
        d.ellipse((1665, 455, 1705, 495), outline=(60, 120, 220, 255), width=4)
        d.line((1685, 495, 1685, 540), fill=(60, 120, 220, 255), width=4)
        d.ellipse((1715, 470, 1745, 500), fill=(250, 200, 40, 255))
        for (mx, my, cor) in ((1650, 230, (230, 60, 50)), (1730, 270, (60, 160, 90)), (1690, 620, (250, 200, 40))):
            d.ellipse((mx - 14, my - 14, mx + 14, my + 14), fill=cor + (255,), outline=LINE, width=2)
        # relógio e calendário
        d.ellipse((1845, 240, 1945, 340), fill=(250, 248, 240, 255), outline=LINE, width=7)
        d.line((1895, 290, 1895, 255), fill=LINE, width=5)
        d.line((1895, 290, 1920, 300), fill=LINE, width=5)
        d.rectangle((1850, 420, 1940, 540), fill=(250, 250, 246, 255), outline=LINE, width=3)
        d.rectangle((1850, 420, 1940, 450), fill=(206, 60, 52, 255))
        for i in range(12):
            d.rectangle((1858 + (i % 4) * 20, 462 + (i // 4) * 24, 1870 + (i % 4) * 20, 474 + (i // 4) * 24), fill=(150, 150, 150, 255))
        # luminária pendente sobre a mesa
        d.line((1180, vy0, 1180, 290), fill=LINE, width=5)
        d.polygon([(1110, 360), (1250, 360), (1215, 290), (1145, 290)], fill=(60, 90, 80, 255), outline=LINE)
        d.ellipse((1160, 350, 1200, 372), fill=(255, 246, 210, 255))
        # cadeira da mãe (atrás da mesa: só o encosto aparece)
        _cadeira(d, CP_MAE[0], CP_MAE[1], 600 / 720)
    c.draw(cozinha)
    c.draw(lambda d: _planta(d, 740, 470, 120, vaso=(220, 120, 80)))
    c.glow(1180, 420, 520, (255, 236, 190), 0.3, ry=360)
    c.glow(740, 300, 200, (230, 245, 255), 0.2)

    def moldura(d):
        d.rectangle((0, 0, vx0, H), fill=(44, 36, 32, 255))
        d.rectangle((vx1, 0, W, H), fill=(44, 36, 32, 255))
        d.rectangle((0, 0, W, vy0), fill=(36, 30, 28, 255))
        d.rectangle((vx0, vy0, vx1, H), outline=(86, 62, 46, 255), width=26)
        _quadro(d, (90, 380, 250, 560), (120, 110, 100), moldura=(60, 46, 36))        # quadro no corredor escuro
    c.draw(moldura)
    c.grain(4, 53)
    c.vignette(0.45)
    c.save("cozinha_porta")

    # camada da MESA (por cima da mãe): tampo, toalha xadrez caindo na frente, louça e café
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    mx0, mx1, top, frente, barra = CP_MESA
    for sg, xx in ((-1, mx0 + 50), (1, mx1 - 50)):
        d.rectangle((xx - 18, barra, xx + 18, CP_GROUND), fill=MADEIRA_ESC + (255,), outline=LINE, width=4)
    d.polygon([(mx0 + 40, top), (mx1 - 40, top), (mx1, frente), (mx0, frente)], fill=(206, 60, 52, 255), outline=LINE)
    for i in range(0, 25):                                                   # xadrez no tampo
        xa = mx0 + 40 + (mx1 - mx0 - 80) * i / 24
        xb = mx0 + (mx1 - mx0) * i / 24
        d.line((xa, top, xb, frente), fill=(236, 230, 222, 255), width=5)
    d.line((mx0 + 20, (top + frente) / 2, mx1 - 20, (top + frente) / 2), fill=(236, 230, 222, 255), width=6)
    d.rectangle((mx0, frente, mx1, barra), fill=(196, 54, 48, 255), outline=LINE, width=5)
    for i in range(0, 21):
        xx = mx0 + (mx1 - mx0) * i / 20
        d.line((xx, frente, xx, barra), fill=(236, 230, 222, 255), width=7)
    for yy in range(frente + 40, barra, 50):
        d.line((mx0, yy, mx1, yy), fill=(236, 230, 222, 255), width=7)
    for k in range(0, int((mx1 - mx0) / 40) + 1):                           # barrado em zigue-zague
        xx = mx0 + k * 40
        d.polygon([(xx, barra), (xx + 40, barra), (xx + 20, barra + 22)], fill=(196, 54, 48, 255), outline=LINE)
    # louça: xícara da mãe, prato com pão, bule de café, xícara do Outro
    def xicara(x, y):
        d.rounded_rectangle((x - 26, y - 44, x + 26, y), 8, fill=(250, 250, 246, 255), outline=LINE, width=4)
        d.arc((x + 14, y - 38, x + 44, y - 12), 270, 90, fill=LINE, width=5)
        d.ellipse((x - 22, y - 50, x + 22, y - 38), fill=(110, 70, 40, 255), outline=LINE, width=2)
    xicara(CP_MAE[0] + 120, top + 30)
    xicara(CP_OUTRO[0] - 150, top + 38)
    d.ellipse((1170, top + 4, 1330, top + 44), fill=(250, 250, 246, 255), outline=LINE, width=4)
    for k in range(3):
        d.ellipse((1196 + k * 36, top - 8, 1246 + k * 36, top + 28), fill=(214, 160, 80, 255), outline=LINE, width=3)
    d.polygon([(1380, top + 30), (1460, top + 30), (1450, top - 70), (1390, top - 70)], fill=(200, 200, 206, 255), outline=LINE)
    d.line((1460, top - 50, 1492, top - 10), fill=LINE, width=7)
    d.polygon([(1385, top - 70), (1455, top - 70), (1420, top - 96)], fill=(60, 60, 64, 255), outline=LINE)
    lay.save(os.path.join(OUT, "cp_mesa.png"))

    # camada da CADEIRA DO OUTRO (por cima dele): encosto + assento + pernas, o mesmo modelo da cadeira da mãe
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _cadeira(ImageDraw.Draw(lay), CP_OUTRO[0], CP_OUTRO[1], 1.0)
    d = ImageDraw.Draw(lay)
    d.rectangle((vx1 - 13, 0, W, H), fill=(44, 36, 32, 255))                 # batente da direita
    lay.save(os.path.join(OUT, "cp_cadeira.png"))
    print("ok camadas da cozinha")



# ================================================================== CAP. 2 — ESCADA DE INCÊNDIO
def escada_incendio():
    c = Canvas([(0, (150, 158, 152)), (H, (110, 116, 112))])
    sx, sy = ES_SEAT

    def corpo(d):
        d.rectangle((0, 1120, W, H), fill=(96, 100, 98, 255))                                  # piso do patamar
        for x in range(0, W, 160):
            d.line((x, 1120, x - 60, H), fill=(84, 88, 86, 255), width=3)
        for k in range(9):                                                                     # lance subindo pro 8º
            x0 = 1300 + k * 110
            y0 = 1040 - k * 78
            d.rectangle((x0, y0, W, y0 + 78), fill=(128, 132, 128, 255), outline=(70, 74, 72, 255), width=4)
            d.rectangle((x0, y0, W, y0 + 12), fill=(232, 196, 40, 255))                       # faixa amarela
        d.rectangle((300, sy, 1300, sy + 80), fill=(128, 132, 128, 255), outline=(70, 74, 72, 255), width=4)   # degrau de baixo
        d.rectangle((300, sy, 1300, sy + 12), fill=(232, 196, 40, 255))
        d.line((1300, 1040, 2304, 340), fill=(60, 64, 66, 255), width=14)                     # corrimão
        for k in range(10):
            x = 1340 + k * 100
            d.line((x, 1000 - k * 70, x, 1000 - k * 70 - 220), fill=(60, 64, 66, 255), width=8)
        d.line((1340, 780, 2304, 104), fill=(60, 64, 66, 255), width=10)
        d.rectangle((80, 240, 520, 1120), fill=(150, 60, 50, 255), outline=LINE, width=8)       # porta corta-fogo
        d.rectangle((110, 600, 210, 640), fill=(190, 190, 196, 255), outline=LINE, width=3)
        d.rectangle((180, 120, 420, 200), fill=(30, 150, 70, 255), outline=LINE, width=5)       # placa SAÍDA
        d.text((205, 128), "SAÍDA", font=font("Black", 54), fill=(240, 255, 240, 255))
        d.text((650, 280), "7", font=font("Black", 300), fill=(232, 196, 40, 255))   # andar pintado
        d.text((640, 600), "ANDAR", font=font("Black", 64), fill=(232, 196, 40, 255))
        d.rounded_rectangle((1080, 520, 1140, 660), 20, fill=(200, 40, 36, 255), outline=LINE, width=4)   # extintor
        d.rectangle((1094, 500, 1126, 524), fill=(40, 40, 40, 255))
        d.rectangle((1060, 440, 1160, 470), fill=(206, 206, 206, 255), outline=LINE, width=3)
        d.rectangle((700, 60, 1300, 90), fill=(236, 246, 250, 255), outline=LINE, width=4)      # lâmpada fluorescente
    c.draw(corpo)
    c.glow(1000, 80, 700, (220, 240, 255), 0.35, ry=260)
    c.glow(300, 160, 200, (80, 255, 140), 0.25)
    c.grain(5, 61)
    c.vignette(0.55)
    c.save("escada_incendio")


# ================================================================== CAP. 3 — QUARTO DO LÉO
def _quarto(arrumado):
    c = Canvas([(0, (120, 146, 182)), (860, (110, 134, 170)), (861, (150, 110, 76)), (H, (120, 86, 58))])
    qx, qy = QL_SEAT

    def corpo(d):
        for y in range(900, H, 60):
            d.line((0, y, W, y), fill=(132, 96, 64, 255), width=3)
        d.rectangle((0, 840, W, 862), fill=(236, 230, 220, 255))                              # rodapé
        d.rectangle((1640, 160, 2040, 600), fill=(190, 220, 245, 255), outline=LINE, width=10)   # janela
        d.line((1840, 160, 1840, 600), fill=LINE, width=8)
        d.polygon([(1600, 130), (1700, 130), (1660, 640), (1600, 660)], fill=(70, 90, 150, 255), outline=LINE)
        d.polygon([(2080, 130), (1980, 130), (2020, 640), (2080, 660)], fill=(70, 90, 150, 255), outline=LINE)
        d.line((1580, 130, 2100, 130), fill=LINE, width=8)
        # pôsteres e prateleira com troféu
        d.rectangle((240, 200, 520, 560), fill=(30, 30, 40, 255), outline=LINE, width=6)
        d.polygon([(300, 480), (380, 260), (460, 480)], fill=(240, 80, 60, 255))
        d.text((292, 500), "ROCK", font=font("Black", 40), fill=(250, 250, 250, 255))
        ang = 0 if arrumado else 6
        p2 = Image.new("RGBA", (300, 380), (0, 0, 0, 0))
        dp = ImageDraw.Draw(p2)
        dp.rectangle((0, 0, 299, 379), fill=(250, 200, 60, 255), outline=LINE, width=6)
        dp.ellipse((70, 70, 230, 230), fill=(40, 120, 200, 255), outline=LINE, width=5)
        dp.text((40, 280), "GAME", font=font("Black", 60), fill=(30, 30, 40, 255))
        return p2.rotate(ang, expand=True, resample=Image.BICUBIC)
    poster = [None]

    def corpo2(d):
        poster[0] = corpo(d)
    c.draw(corpo2)
    lay_p = c.layer()
    lay_p.alpha_composite(poster[0], (640, 180))
    c.over(lay_p)

    def moveis(d):
        d.rectangle((1100, 300, 1500, 330), fill=MADEIRA + (255,), outline=LINE, width=4)       # prateleira
        d.polygon([(1180, 300), (1220, 230), (1260, 300)], fill=(230, 190, 60, 255), outline=LINE)
        for k, cor in enumerate(((200, 60, 50), (60, 120, 200), (60, 160, 90), (220, 180, 60))):
            d.rectangle((1300 + k * 40, 210 + (k % 2) * 20, 1334 + k * 40, 300), fill=cor + (255,), outline=LINE, width=3)
        # escrivaninha com luminária e caderno
        d.rectangle((1250, 740, 1800, 770), fill=MADEIRA + (255,), outline=LINE, width=5)
        d.rectangle((1270, 770, 1300, 1000), fill=MADEIRA_ESC + (255,), outline=LINE, width=3)
        d.rectangle((1750, 770, 1780, 1000), fill=MADEIRA_ESC + (255,), outline=LINE, width=3)
        d.rectangle((1560, 770, 1760, 900), fill=MADEIRA_ESC + (255,), outline=LINE, width=4)
        d.line((1380, 740, 1420, 600), fill=LINE, width=8)
        d.line((1420, 600, 1500, 630), fill=LINE, width=8)
        d.polygon([(1480, 610), (1560, 630), (1530, 680), (1470, 660)], fill=(60, 140, 220, 255), outline=LINE)
        d.polygon([(1580, 700), (1720, 700), (1740, 740), (1560, 740)], fill=(60, 60, 64, 255), outline=LINE)   # notebook
        d.rectangle((1590, 610, 1710, 700), fill=(40, 44, 52, 255), outline=LINE, width=4)
        # cama com cabeceira, travesseiro (o colchão fica na altura do assento)
        d.rectangle((140, 600, 200, 1100), fill=MADEIRA_ESC + (255,), outline=LINE, width=5)
        d.rectangle((140, 600, 1060, 640), fill=MADEIRA + (255,), outline=LINE, width=5)
        d.rectangle((200, qy - 10, 1060, qy + 60), fill=(240, 240, 236, 255), outline=LINE, width=5)
        d.rectangle((200, qy + 60, 1060, 1100), fill=MADEIRA + (255,), outline=LINE, width=5)
        d.rounded_rectangle((230, 780, 470, 880), 30, fill=(250, 250, 250, 255), outline=LINE, width=4)
        if arrumado:
            d.rectangle((480, qy - 20, 1060, qy + 70), fill=(70, 110, 170, 255), outline=LINE, width=4)
            d.line((480, qy + 10, 1060, qy + 10), fill=(240, 240, 236, 255), width=8)
        else:                                                                                     # bagunça no chão
            d.polygon([(1100, 1180), (1260, 1150), (1300, 1220), (1120, 1240)], fill=(200, 60, 60, 255), outline=LINE)
            d.polygon([(1900, 1200), (2060, 1180), (2080, 1240), (1920, 1250)], fill=(60, 60, 64, 255), outline=LINE)
            d.rectangle((1420, 1150, 1540, 1180), fill=(230, 190, 60, 255), outline=LINE, width=3)
            d.rectangle((1430, 1120, 1530, 1150), fill=(60, 120, 200, 255), outline=LINE, width=3)
            d.ellipse((1980, 1100, 2060, 1150), fill=(240, 240, 240, 255), outline=LINE, width=3)
        _planta(d, 2160, 1100, 280)
    c.draw(moveis)
    c.glow(1840, 380, 420, (255, 250, 230), 0.3 if arrumado else 0.18)
    c.glow(1520, 660, 160, (255, 236, 180), 0.25)
    c.grain(4, 71 if arrumado else 72)
    c.vignette(0.45)
    c.save("quarto_arrumado" if arrumado else "quarto_leo")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))                     # coberta por cima das pernas do Léo (doente)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((420, qy - 40, 1080, qy + 80), 30, fill=(70, 110, 170, 255), outline=LINE, width=5)
    d.line((440, qy - 10, 1060, qy - 10), fill=(240, 240, 236, 255), width=8)
    d.rectangle((200, qy + 60, 1060, 1100), fill=MADEIRA + (255,), outline=LINE, width=5)
    lay.save(os.path.join(OUT, "ql_coberta.png"))


def quarto_leo():
    _quarto(False)
    _quarto(True)


# ================================================================== CAP. 4/5 — CORREDOR DO PRÉDIO (vista de lado)
def _porta_predio(d, box, num, cor=(110, 74, 50)):
    x0, y0, x1, y1 = box
    d.rectangle((x0 - 26, y0 - 26, x1 + 26, y1), fill=(230, 222, 206, 255), outline=LINE, width=5)
    d.rectangle(box, fill=cor + (255,), outline=LINE, width=6)
    for k in range(2):
        d.rectangle((x0 + 40, y0 + 50 + k * 410, x1 - 40, y0 + 380 + k * 410), outline=tuple(int(v * 0.78) for v in cor) + (255,), width=6)
    d.ellipse((x1 - 70, (y0 + y1) / 2, x1 - 40, (y0 + y1) / 2 + 30), fill=(210, 186, 90, 255), outline=LINE)
    d.rectangle(((x0 + x1) / 2 - 60, y0 - 100, (x0 + x1) / 2 + 60, y0 - 46), fill=(200, 176, 90, 255), outline=LINE, width=3)
    d.text(((x0 + x1) / 2 - 46, y0 - 100), str(num), font=font("Black", 48), fill=(40, 30, 20, 255))
    d.polygon([(x0 + 10, y1 - 4), (x1 - 10, y1 - 4), (x1 + 20, y1 + 40), (x0 - 20, y1 + 40)], fill=(130, 70, 50, 255))   # capacho


def corredor_predio():
    c = Canvas([(0, (196, 186, 164)), (PR_GROUND - 120, (180, 170, 150)), (PR_GROUND - 119, (150, 140, 124)), (H, (120, 112, 100))])

    def corpo(d):
        d.rectangle((0, PR_GROUND - 120, W, PR_GROUND), fill=(140, 120, 96, 255))              # barrado de madeira
        d.line((0, PR_GROUND - 120, W, PR_GROUND - 120), fill=LINE, width=4)
        d.rectangle((0, PR_GROUND, W, H), fill=(170, 160, 146, 255))                           # piso de granilite
        for x in range(0, W, 140):
            d.line((x, PR_GROUND, x - 80, H), fill=(150, 140, 128, 255), width=3)
        d.line((0, PR_GROUND + 60, W, PR_GROUND + 60), fill=(150, 140, 128, 255), width=3)
        for n, box in PR_PORTAS.items():
            _porta_predio(d, box, n)
        d.rounded_rectangle((1380, 700, 1440, 850), 22, fill=(200, 40, 36, 255), outline=LINE, width=4)   # extintor
        d.rectangle((1394, 680, 1426, 704), fill=(40, 40, 40, 255))
        d.rectangle((1340, 880, 1480, 920), fill=(250, 250, 250, 255), outline=LINE, width=3)
        d.text((1352, 882), "INCÊNDIO", font=font("Black", 26), fill=(200, 40, 36, 255))
        for x in (560, 1290, 2040):                                                            # arandelas
            d.polygon([(x - 50, 220), (x + 50, 220), (x + 30, 290), (x - 30, 290)], fill=(250, 236, 200, 255), outline=LINE)
        _quadro(d, (620, 420, 820, 600), (150, 196, 226), moldura=(196, 170, 120))
    c.draw(corpo)
    c.draw(lambda d: _planta(d, 2180, PR_GROUND + 20, 300))
    for x in (560, 1290, 2040):
        c.glow(x, 300, 320, (255, 236, 190), 0.3, ry=360)
    c.grain(4, 81)
    c.vignette(0.45)
    c.save("corredor_predio")


# ================================================================== CAP. 4 — PORTA DO 702 ENTREABERTA (de perto)
def corredor_702():
    c = Canvas([(0, (196, 186, 164)), (C7_GROUND, (180, 170, 150)), (C7_GROUND + 1, (160, 150, 136)), (H, (130, 122, 110))])
    vx0, vy0, vx1, vy1 = C7_VAO
    hx, hy = C7_HOMEM

    def corpo(d):
        d.rectangle((0, C7_GROUND - 130, vx0, C7_GROUND), fill=(140, 120, 96, 255))
        d.rectangle((vx1, C7_GROUND - 130, W, C7_GROUND), fill=(140, 120, 96, 255))
        # dentro do 702: sala escura, papel de parede antigo, TV ligada
        d.rectangle((vx0, vy0, vx1, vy1), fill=(52, 44, 40, 255))
        for x in range(vx0, vx1, 46):
            d.line((x, vy0, x, 840), fill=(60, 50, 46, 255), width=10)
        d.rectangle((vx0, 840, vx1, vy1), fill=(44, 36, 32, 255))
        d.rectangle((900, 640, 1060, 760), fill=(20, 24, 30, 255), outline=LINE, width=6)      # TV de tubo
        d.rectangle((914, 654, 1046, 746), fill=(150, 200, 255, 255))
        d.rectangle((890, 760, 1070, 840), fill=(70, 50, 36, 255), outline=LINE, width=4)
        _quadro(d, (1120, 420, 1220, 540), (90, 80, 70), moldura=(80, 60, 40))
        _quadro(d, (1260, 400, 1380, 520), (90, 80, 70), moldura=(80, 60, 40))
        # batente e porta aberta pra dentro (lado direito)
        d.polygon([(vx1, vy0), (vx1 - 230, vy0 + 70), (vx1 - 230, vy1 - 50), (vx1, vy1)], fill=(110, 74, 50, 255), outline=LINE)
        d.rectangle((vx0 - 40, vy0 - 40, vx0, vy1), fill=(230, 222, 206, 255), outline=LINE, width=5)
        d.rectangle((vx1, vy0 - 40, vx1 + 40, vy1), fill=(230, 222, 206, 255), outline=LINE, width=5)
        d.rectangle((vx0 - 40, vy0 - 40, vx1 + 40, vy0), fill=(230, 222, 206, 255), outline=LINE, width=5)
        d.rectangle(((vx0 + vx1) / 2 - 60, vy0 - 130, (vx0 + vx1) / 2 + 60, vy0 - 70), fill=(200, 176, 90, 255), outline=LINE, width=3)
        d.text(((vx0 + vx1) / 2 - 46, vy0 - 130), "702", font=font("Black", 50), fill=(40, 30, 20, 255))
        d.rectangle((0, C7_GROUND, W, H), fill=(170, 160, 146, 255))
    c.draw(corpo)
    c.glow(980, 700, 300, (140, 190, 255), 0.35)
    c.glow(300, 200, 400, (255, 236, 190), 0.25)
    c.glow(2000, 200, 400, (255, 236, 190), 0.25)
    c.grain(5, 91)
    c.vignette(0.5)
    c.save("corredor_702")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))                      # encosto da poltrona (por cima do homem)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((hx - 120, hy - 150, hx + 120, hy + 100), 40, fill=(110, 60, 50, 255), outline=LINE, width=5)
    d.rounded_rectangle((hx - 150, hy - 60, hx - 100, hy + 100), 20, fill=(96, 52, 44, 255), outline=LINE, width=4)
    d.rounded_rectangle((hx + 100, hy - 60, hx + 150, hy + 100), 20, fill=(96, 52, 44, 255), outline=LINE, width=4)
    lay.save(os.path.join(OUT, "c7_poltrona.png"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))                      # corrente da porta (por cima da Dona Lurdes)
    d = ImageDraw.Draw(lay)
    for k in range(14):
        x = vx0 + 20 + k * 38
        y = 860 + 60 * ((k / 13) - 0.5) ** 2 * 4
        d.ellipse((x - 18, y - 9, x + 18, y + 9), outline=(200, 200, 206, 255), width=6)
    d.rectangle((vx0 - 30, 845, vx0 + 10, 875), fill=(170, 170, 176, 255), outline=LINE, width=3)
    lay.save(os.path.join(OUT, "c7_corrente.png"))


# ================================================================== CAP. 4 — SALA DO 702 (de perto, o homem na poltrona)
def sala_702():
    c = Canvas([(0, (70, 58, 52)), (860, (60, 50, 44)), (861, (52, 42, 36)), (H, (40, 32, 28))])
    hx, hy = S7_HOMEM

    def corpo(d):
        for x in range(0, W, 70):
            d.line((x, 0, x, 860), fill=(80, 66, 58, 255), width=14)
            for y in range(40, 860, 120):
                d.ellipse((x + 22, y, x + 48, y + 26), outline=(92, 76, 66, 255), width=3)
        d.rectangle((0, 860, W, 890), fill=(90, 70, 56, 255))
        d.rectangle((200, 520, 640, 860), fill=(70, 50, 36, 255), outline=LINE, width=5)        # rack
        d.rectangle((240, 260, 600, 520), fill=(20, 24, 30, 255), outline=LINE, width=8)       # TV de tubo
        d.rectangle((268, 288, 572, 492), fill=(150, 200, 255, 255))
        for y in range(292, 492, 8):
            d.line((268, y, 572, y), fill=(130, 180, 240, 255), width=2)
        _quadro(d, (1500, 260, 1700, 450), (120, 110, 90), moldura=(90, 66, 44), conteudo=_foto_familia)   # foto antiga
        _quadro(d, (1780, 300, 1940, 460), (120, 110, 90), moldura=(90, 66, 44))
        d.ellipse((1860, 560, 1940, 640), fill=(240, 236, 220, 255), outline=LINE, width=5)     # relógio parado
        d.line((1900, 600, 1900, 570), fill=LINE, width=4)
        d.line((1900, 600, 1925, 605), fill=LINE, width=4)
        d.rectangle((1600, 700, 1760, 860), fill=(80, 58, 40, 255), outline=LINE, width=4)     # abajur na mesinha
        d.line((1680, 700, 1680, 580), fill=LINE, width=6)
        d.polygon([(1620, 580), (1740, 580), (1710, 500), (1650, 500)], fill=(200, 170, 110, 255), outline=LINE)
    c.draw(corpo)
    c.glow(420, 390, 520, (140, 190, 255), 0.45)
    c.glow(1680, 560, 220, (255, 210, 150), 0.25)
    c.grain(6, 93)
    c.vignette(0.6)
    c.save("sala_702")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))                      # poltrona grande por cima do homem (encosto)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((hx - 230, hy - 300, hx + 230, hy + 180), 70, fill=(110, 60, 50, 255), outline=LINE, width=7)
    for k in range(4):
        d.line((hx - 180 + k * 120, hy - 260, hx - 180 + k * 120, hy + 140), fill=(96, 52, 44, 255), width=6)
    d.rounded_rectangle((hx - 290, hy - 120, hx - 200, hy + 200), 30, fill=(96, 52, 44, 255), outline=LINE, width=6)
    d.rounded_rectangle((hx + 200, hy - 120, hx + 290, hy + 200), 30, fill=(96, 52, 44, 255), outline=LINE, width=6)
    d.rectangle((hx - 260, hy + 200, hx - 230, hy + 300), fill=LINE)
    d.rectangle((hx + 230, hy + 200, hx + 260, hy + 300), fill=LINE)
    lay.save(os.path.join(OUT, "s7_poltrona.png"))


# ================================================================== CAP. 3/5 — COZINHA VISTA DE DENTRO (porta pro corredor ao fundo)
def cozinha_reversa():
    c = Canvas([(0, (226, 214, 190)), (H, (200, 188, 166))])
    dx0, dy0, dx1, dy1 = CR_DOOR

    def corpo(d):
        for x in range(0, W, 64):
            d.line((x, 0, x, CR_GROUND), fill=(212, 202, 182, 255), width=3)
        for y in range(0, CR_GROUND, 64):
            d.line((0, y, W, y), fill=(212, 202, 182, 255), width=3)
        d.rectangle((0, CR_GROUND, W, H), fill=(176, 160, 140, 255))
        # o corredor escuro do outro lado da porta, com a porta da frente lá no fim
        d.rectangle((dx0, dy0, dx1, dy1), fill=(70, 58, 48, 255))
        d.polygon([(dx0, dy1), (dx1, dy1), (dx1 - 120, dy1 - 160), (dx0 + 120, dy1 - 160)], fill=(84, 62, 44, 255))
        d.rectangle((dx0 + 170, dy0 + 160, dx1 - 170, dy1 - 160), fill=(96, 64, 44, 255), outline=LINE, width=4)
        d.rectangle((dx0, dy0, dx1, dy1), outline=(86, 62, 46, 255), width=24)
        # prateleira de temperos, quadro e relógio
        d.rectangle((240, 420, 700, 444), fill=MADEIRA + (255,), outline=LINE, width=4)
        for k, cor in enumerate(((200, 60, 50), (230, 180, 60), (90, 140, 70), (150, 90, 50), (220, 220, 210))):
            d.rounded_rectangle((270 + k * 84, 340, 320 + k * 84, 420), 8, fill=cor + (255,), outline=LINE, width=3)
        _quadro(d, (300, 560, 600, 800), (236, 230, 220), conteudo=_foto_familia)
        d.ellipse((1620, 300, 1740, 420), fill=(250, 248, 240, 255), outline=LINE, width=7)
        d.line((1680, 360, 1680, 320), fill=LINE, width=5)
        d.line((1680, 360, 1710, 372), fill=LINE, width=5)
        d.rectangle((1600, 560, 2100, CR_GROUND), fill=(232, 236, 238, 255), outline=LINE, width=7)   # lateral da geladeira
        d.line((1606, 740, 2094, 740), fill=LINE, width=5)
        d.line((1180 - 20, 0, 1180 - 20, 110), fill=LINE, width=5)                                     # luminária
        d.polygon([(1080, 180), (1240, 180), (1200, 110), (1120, 110)], fill=(60, 90, 80, 255), outline=LINE)
    c.draw(corpo)
    c.draw(lambda d: _planta(d, 2200, CR_GROUND + 30, 260))
    c.glow(1160, 300, 700, (255, 236, 190), 0.28, ry=420)
    c.grain(4, 95)
    c.vignette(0.45)
    c.save("cozinha_reversa")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))                      # mesa em primeiro plano, mesma toalha xadrez
    d = ImageDraw.Draw(lay)
    d.polygon([(300, CR_MESA), (2004, CR_MESA), (2204, H), (100, H)], fill=(206, 60, 52, 255), outline=LINE)
    for i in range(0, 31):
        xa = 300 + 1704 * i / 30
        xb = 100 + 2104 * i / 30
        d.line((xa, CR_MESA, xb, H), fill=(236, 230, 222, 255), width=6)
    for yy in (CR_MESA + 60, CR_MESA + 140, CR_MESA + 230):
        f = (yy - CR_MESA) / (H - CR_MESA)
        d.line((300 - 200 * f, yy, 2004 + 200 * f, yy), fill=(236, 230, 222, 255), width=7)
    for px in (760, 1560):                                               # dois pratos
        d.ellipse((px - 170, CR_MESA + 70, px + 170, CR_MESA + 170), fill=(250, 250, 246, 255), outline=LINE, width=5)
        d.ellipse((px - 100, CR_MESA + 96, px + 100, CR_MESA + 146), fill=(210, 150, 70, 255))
    lay.save(os.path.join(OUT, "cr_mesa.png"))
    print("ok camadas novas")



def folha_conferencia():
    nomes = ("folha", "fachada", "guarita", "praca", "corredor", "escada", "cam7", "entrada", "porta_casa")
    ims = [Image.open(os.path.join(OUT, n + ".png")).resize((768, 432)) for n in nomes]
    sheet = Image.new("RGB", (768 * 3, 432 * 3), (0, 0, 0))
    for k, im in enumerate(ims):
        sheet.paste(im, (768 * (k % 3), 432 * (k // 3)))
    sheet.save(os.path.join(HERE, "_bgs.jpg"), quality=85)


def preparar():
    """preenche as listas de posições (RULE_LINES, CARS...) sem salvar PNG; o ep4.py chama isto"""
    import contextlib
    import io
    global OUT
    salvo = Canvas.save
    Canvas.save = lambda self, name: None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            folha(); folha2(); cam7()
    finally:
        Canvas.save = salvo


if __name__ == "__main__":
    import sys
    so = sys.argv[1:]
    for fn in (folha, fachada, guarita, folha2, corredor, escada, cam7, entrada, cozinha, praca, porta_casa, casa_fora,
               corredor_casa, cozinha_porta, escada_incendio, quarto_leo, corredor_predio, corredor_702, sala_702,
               cozinha_reversa):
        if not so or fn.__name__ in so:
            fn()
    folha_conferencia()
