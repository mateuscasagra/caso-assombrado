# -*- coding: utf-8 -*-
"""Cenários de "A Noite do Apagão" (16:9), desenhados 100% em código, em PÉ.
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
W, H = 2304, 1296
LINE = (16, 12, 12)
MADEIRA, MADEIRA_ESC = (132, 92, 60), (96, 64, 42)

# ------------------------------------------------------------------ pontos usados pelo render (ep9.py) — mundo 16:9 (2304x1296)
# quarto do protagonista: a escrivaninha DE FRENTE pra câmera (ele senta atrás dela), ventilador de coluna à direita
QU_PISO = 1010
QU_MESA = (700, 1600, 820, 1060)       # escrivaninha: x0, x1, tampo, base (camada qu_mesa por cima dele)
QU_SEAT = (1150, 900)                  # quadril de quem senta atrás da mesa
QU_LUMI = (820, 560)                   # luminária (cabeça) em cima da mesa, à esquerda
QU_FAN = (1840, 470, 150)              # ventilador de coluna: centro da hélice x, y, raio
QU_CEL = (1460, 806)                   # celular DEITADO em cima da mesa (à direita do resumo)
QU_RESUMO = (1150, 800)                # o resumo BEM NA FRENTE do personagem (onde ele olha)
# sala de aula (flash do professor Gabriel)
AU_PISO = 1060
# corredor de casa, à noite
CO_PISO = 1060
CO_CASACO = (760, 520)                 # (antigo)
CO_FIM = (880, 330, 1424, 860)         # parede do fundo do corredor (em perspectiva)
CO_CABIDE = (1352, 876)                # pé do cabideiro, NO CANTO direito do fim do corredor (em frente à janela)
CO_JANELA = (1170, 420, 1390, 640)     # janela com luar na parede do fundo (atrás da silhueta)
CO_ESPELHO = (1240, 330, 1520, 760)    # espelho na parede
# sala (cenas9b.sala): janela | porta da frente | sofá + mesinha | aparador com o telefone bege | estante alta com a TV
SA_PISO = 1040
SA_JANELA = (90, 230, 500, 700)        # janela da sala: lá fora a rua e a casa de muro amarelo do Seu Gerson
SA_PORTA = (600, 290, 900, 1040)       # porta da frente (por dentro)
SA_CHAVE = (866, 706)                  # chave na fechadura
SA_SOFA = (960, 1500, 640, 820, 990)   # x0, x1, topo do encosto, assento, base
SA_MESINHA = (1040, 1420, 945, 1075)   # mesinha de centro (camada sa_mesinha por cima de quem senta): x0, x1, tampo, base
SA_VELA = (1232, 948)                  # pé da vela em cima da mesinha
SA_APARADOR = (1560, 1880, 800)        # aparador: x0, x1, tampo
SA_FONE = (1716, 790)                  # o telefone bege (base) em cima da toalhinha de crochê
SA_ESTANTE = (1930, 2290, 250, 1040)   # estante: x0, x1, topo, base
SA_TV = (1990, 470, 2232, 640)         # tela da TV na estante
# cozinha (cenas9b.cozinha): balcão na frente (camada cz_balcao) com a gaveta das coisas de emergência
CZ_PISO = 1000
CZ_BALCAO = (560, 1740, 790, 1110)     # x0, x1, tampo, base (camada por cima de quem está atrás)
CZ_GAVETA = (980, 860, 1320, 940)      # frente da gaveta (no balcão)
# portão (cenas9b.portao): quintal por dentro, muro, portão de grade (camada po_grade por cima de quem está lá fora)
PO_PISO = 1060                         # chão do quintal (quem está dentro)
PO_RUA = 965                           # pé de quem está do lado de fora do portão
PO_PORTAO = (880, 1520, 470, 975)      # x0, x1, topo, base do portão de grade
PO_CADEADO = (1200, 760)
PO_CASA_G = (1180, 300)                # a casa de muro amarelo do Seu Gerson, do outro lado da rua (centro)
# quarto da mãe (cenas9b.quarto_mae)
QM_PISO = 1050
QM_JANELA = (1560, 230, 1960, 700)
# banheiro por dentro (cenas9b.banheiro): a porta de frente
BA_PISO = 1050
BA_PORTA = (900, 250, 1300, 1046)
BA_MACANETA = (1250, 660)
BA_CHAVE = (1250, 716)
BA_BASCULANTE = (1700, 200, 1900, 330)
# porta do banheiro vista do corredor (cenas9b.porta_banheiro)
PB_PISO = 1060
PB_PORTA = (960, 250, 1360, 1050)
# capela (cenas9b.capela)
CP_PISO = 1060
CP_CAIXAO = (820, 1500, 800, 900)      # x0, x1, tampo, base do caixão (em cima dos cavaletes)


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




def _janela_noite(d, box, luz=(40, 52, 90)):
    x0, y0, x1, y1 = box
    d.rectangle((x0 - 18, y0 - 18, x1 + 18, y1 + 18), fill=(150, 140, 126, 255), outline=LINE, width=6)
    d.rectangle(box, fill=luz + (255,))
    d.line(((x0 + x1) / 2, y0, (x0 + x1) / 2, y1), fill=LINE, width=8)
    d.line((x0, (y0 + y1) / 2, x1, (y0 + y1) / 2), fill=LINE, width=8)


def quarto():
    """quarto de adolescente: parede azul desbotada, pôster, cama de solteiro, prateleira com livros, janela com cortina,
    mochila, varal de fotos; a escrivaninha fica DE FRENTE (camada qu_mesa por cima do personagem)"""
    c = Canvas([(0, (118, 136, 156)), (QU_PISO, (100, 116, 136))])

    def f(d):
        d.rectangle((0, QU_PISO, W, H), fill=(150, 112, 82, 255))                            # piso de taco
        for x in range(-200, W + 200, 120):
            d.line((x, QU_PISO, x + (x - W / 2) * 0.5, H), fill=(128, 94, 68, 255), width=4)
        d.rectangle((0, QU_PISO - 30, W, QU_PISO), fill=(220, 214, 204, 255), outline=LINE, width=4)   # rodapé
        _janela_noite(d, (190, 260, 560, 700))                                                # janela com cortina
        for k in range(6):
            d.rectangle((150 + k * 22, 220, 170 + k * 22, 760), fill=(196, 176, 120, 255))
            d.rectangle((520 + k * 22, 220, 540 + k * 22, 760), fill=(196, 176, 120, 255))
        d.rectangle((130, 200, 640, 224), fill=(90, 80, 70, 255), outline=LINE, width=4)
        d.rectangle((900, 160, 1240, 460), fill=(30, 30, 40, 255), outline=LINE, width=6)     # pôster de banda
        d.ellipse((1000, 220, 1140, 360), fill=(200, 40, 40, 255))
        d.text((1070, 410), "ROCK 2026", font=font("Black", 40), fill=(240, 240, 240, 255), anchor="mm")
        d.rectangle((1340, 300, 1640, 322), fill=(120, 86, 56, 255), outline=LINE, width=4)    # prateleira
        for k, cor in enumerate(((180, 60, 60), (60, 100, 160), (220, 180, 70), (70, 140, 90), (150, 90, 160), (230, 230, 220))):
            hh = 120 + (k * 37) % 50
            d.rectangle((1360 + k * 44, 300 - hh, 1398 + k * 44, 300), fill=cor + (255,), outline=LINE, width=3)
        d.line((300, 820, 640, 790), fill=(60, 50, 40, 255), width=3)                           # varal de fotos
        # cama de solteiro à esquerda, no fundo
        d.rectangle((120, 780, 640, 1000), fill=(70, 90, 140, 255), outline=LINE, width=6)
        d.rectangle((120, 740, 300, 800), fill=(230, 230, 236, 255), outline=LINE, width=5)
        d.rectangle((100, 660, 140, 1010), fill=(120, 86, 56, 255), outline=LINE, width=5)
        # mochila no chão
        d.rounded_rectangle((560, 900, 700, 1040), 30, fill=(200, 60, 50, 255), outline=LINE, width=5)
        d.rectangle((590, 960, 670, 1010), fill=(170, 46, 40, 255), outline=LINE, width=3)
        # cadeira (encosto aparecendo atrás do personagem)
        d.rounded_rectangle((QU_SEAT[0] - 150, 520, QU_SEAT[0] + 150, 820), 30, fill=(40, 40, 46, 255), outline=LINE, width=6)
        # ventilador de coluna (base e haste; hélice e grade são desenhadas no render, girando)
        fx, fy, fr = QU_FAN
        d.rectangle((fx - 14, fy + fr, fx + 14, QU_PISO + 30), fill=(200, 200, 196, 255), outline=LINE, width=4)
        d.ellipse((fx - 120, QU_PISO + 10, fx + 120, QU_PISO + 60), fill=(190, 190, 186, 255), outline=LINE, width=5)
        d.ellipse((fx - 50, fy - 40, fx + 50, fy + 60), fill=(176, 176, 172, 255), outline=LINE, width=5)   # motor
    c.draw(f)
    c.grain(5, 31)
    c.vignette(0.45)
    c.save("quarto")
    # escrivaninha de frente (por cima do personagem sentado atrás dela)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, x1, top, base = QU_MESA
    d.rectangle((x0, top, x1, top + 34), fill=(176, 130, 84, 255), outline=LINE, width=6)      # tampo
    d.rectangle((x0 + 20, top + 34, x1 - 20, base), fill=(150, 108, 68, 255), outline=LINE, width=6)
    for k in range(3):                                                                         # gavetas
        y = top + 70 + k * 60
        d.rectangle((x1 - 260, y, x1 - 40, y + 50), fill=(166, 120, 76, 255), outline=LINE, width=4)
        d.rectangle((x1 - 170, y + 20, x1 - 130, y + 30), fill=(60, 50, 40, 255))
    # coisas em cima da mesa: livros empilhados, caneca de canetas, resumo colorido
    for k, cor in enumerate(((60, 100, 160), (200, 70, 60), (230, 200, 90))):
        d.rectangle((x0 + 30, top - 40 - k * 36, x0 + 230 - k * 10, top - 4 - k * 36), fill=cor + (255,), outline=LINE, width=4)
    d.rounded_rectangle((x1 - 120, top - 120, x1 - 40, top), 14, fill=(240, 240, 236, 255), outline=LINE, width=4)
    for k in range(4):
        d.line((x1 - 100 + k * 16, top - 120, x1 - 110 + k * 18, top - 190), fill=[(40, 80, 200), (200, 40, 40), (30, 30, 30), (40, 160, 70)][k], width=8)
    rx, ry = QU_RESUMO
    d.polygon([(rx - 170, top + 2), (rx + 170, top + 2), (rx + 150, top - 40), (rx - 150, top - 40)], fill=(250, 248, 240, 255), outline=LINE)
    for k in range(4):
        d.line((rx - 130, top - 32 + k * 8, rx + 110 - k * 30, top - 32 + k * 8), fill=[(240, 210, 60), (90, 170, 240), (240, 120, 160), (120, 120, 120)][k], width=4)
    # luminária articulada
    lx, ly = QU_LUMI
    d.ellipse((lx - 70, top - 20, lx + 70, top + 6), fill=(50, 50, 56, 255), outline=LINE, width=4)
    d.line((lx, top - 10, lx + 60, ly + 120), fill=(50, 50, 56, 255), width=12)
    d.line((lx + 60, ly + 120, lx + 20, ly + 10), fill=(50, 50, 56, 255), width=12)
    d.polygon([(lx - 40, ly - 30), (lx + 70, ly + 10), (lx + 40, ly + 70), (lx - 70, ly + 30)], fill=(40, 100, 160, 255), outline=LINE)
    lay.save(os.path.join(OUT, "qu_mesa.png"))
    print("ok quarto + qu_mesa")


def sala_aula():
    """sala de aula: lousa verde com 'PROVA AMANHÃ', mesa do professor, carteiras, janelas, relógio"""
    c = Canvas([(0, (226, 214, 180)), (AU_PISO, (210, 196, 160))])

    def f(d):
        d.rectangle((0, AU_PISO, W, H), fill=(150, 140, 126, 255))
        d.rectangle((0, AU_PISO - 30, W, AU_PISO), fill=(110, 120, 100, 255))
        d.rectangle((440, 200, 1860, 760), fill=(110, 84, 54, 255), outline=LINE, width=8)       # moldura da lousa
        d.rectangle((470, 230, 1830, 730), fill=(36, 74, 56, 255))
        d.text((1150, 330), "PROVA AMANHÃ", font=font("Black", 110), fill=(236, 236, 226, 255), anchor="mm")
        d.text((1150, 470), "matéria: TUDO", font=font("Bold", 64), fill=(236, 236, 226, 255), anchor="mm")
        d.text((1150, 600), "reprovados no bimestre: 31", font=font("Bold", 54), fill=(240, 120, 120, 255), anchor="mm")
        d.rectangle((470, 730, 1830, 760), fill=(90, 70, 46, 255))
        d.ellipse((1980, 140, 2160, 320), fill=(250, 250, 244, 255), outline=LINE, width=8)       # relógio
        d.line((2070, 230, 2070, 170), fill=LINE, width=8)
        d.line((2070, 230, 2120, 250), fill=LINE, width=8)
        for x in (90, 2000):
            d.rectangle((x, 420, x + 220, 760), fill=(150, 190, 210, 255), outline=LINE, width=6)
            d.line((x + 110, 420, x + 110, 760), fill=LINE, width=5)
        d.rectangle((1300, 880, 1900, 940), fill=(150, 108, 68, 255), outline=LINE, width=6)      # mesa do professor
        d.rectangle((1330, 940, 1870, 1080), fill=(130, 92, 58, 255), outline=LINE, width=6)
        for k in range(5):                                                                     # pilha de provas
            d.rectangle((1360 + k * 4, 860 - k * 10, 1560 + k * 4, 880 - k * 10), fill=(250, 250, 246, 255), outline=LINE, width=2)
    c.draw(f)
    c.grain(5, 33)
    c.vignette(0.4)
    c.save("sala_aula")


def corredor():
    """corredor de casa: cabideiro com o casaco da mãe (parece gente no escuro), espelho, portas, quadros, tapete"""
    c = Canvas([(0, (150, 140, 120)), (CO_PISO, (130, 120, 104))])

    def f(d):
        d.rectangle((0, CO_PISO, W, H), fill=(120, 96, 76, 255))
        d.rectangle((0, CO_PISO - 26, W, CO_PISO), fill=(200, 190, 170, 255), outline=LINE, width=4)
        for x0 in (100, 1700):                                                                 # portas
            d.rectangle((x0, 300, x0 + 330, CO_PISO), fill=(170, 130, 90, 255), outline=LINE, width=7)
            d.rectangle((x0 + 30, 340, x0 + 300, 640), outline=(140, 104, 70, 255), width=6)
            d.rectangle((x0 + 30, 680, x0 + 300, CO_PISO - 40), outline=(140, 104, 70, 255), width=6)
            d.ellipse((x0 + 280, 660, x0 + 310, 690), fill=(200, 180, 90, 255), outline=LINE, width=3)
        cx, cy = CO_CASACO                                                                     # cabideiro de pé
        d.rectangle((cx - 12, cy - 60, cx + 12, CO_PISO), fill=(90, 64, 42, 255), outline=LINE, width=4)
        d.ellipse((cx - 90, CO_PISO - 20, cx + 90, CO_PISO + 16), fill=(80, 58, 38, 255))
        for dx in (-60, 60):
            d.line((cx, cy - 40, cx + dx, cy - 70), fill=(90, 64, 42, 255), width=10)
        d.polygon([(cx - 120, cy - 20), (cx + 120, cy - 20), (cx + 170, cy + 520), (cx - 170, cy + 520)], fill=(110, 76, 60, 255), outline=LINE)   # casaco
        d.polygon([(cx - 70, cy - 30), (cx + 70, cy - 30), (cx + 20, cy + 90), (cx - 20, cy + 90)], fill=(90, 60, 48, 255), outline=LINE)          # gola
        d.line((cx, cy + 90, cx, cy + 500), fill=(80, 54, 42, 255), width=5)
        d.ellipse((cx - 140, cy - 160, cx - 40, cy - 60), fill=(60, 60, 70, 255), outline=LINE, width=4)   # chapéu/bolsa pendurada
        x0, y0, x1, y1 = CO_ESPELHO                                                            # espelho
        d.rectangle((x0 - 22, y0 - 22, x1 + 22, y1 + 22), fill=(150, 120, 70, 255), outline=LINE, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(120, 136, 140, 255))
        d.line((x0 + 30, y0 + 40, x0 + 120, y0 + 130), fill=(190, 210, 214, 255), width=14)
        for qx, cor in ((560, (180, 80, 60)), (1000, (70, 110, 150))):                          # quadros
            d.rectangle((qx, 360, qx + 180, 560), fill=(120, 90, 60, 255), outline=LINE, width=5)
            d.rectangle((qx + 18, 378, qx + 162, 542), fill=cor + (255,))
        d.polygon([(500, CO_PISO + 60), (1800, CO_PISO + 60), (1900, H), (400, H)], fill=(140, 60, 56, 255))   # passadeira
        d.ellipse((1980, 560, 2100, 680), fill=(240, 236, 220, 255), outline=LINE, width=5)    # interruptor/relógio
    c.draw(f)
    c.grain(5, 35)
    c.vignette(0.5)
    c.save("corredor")


def folha_conferencia():
    nomes = [n for n in ("quarto", "sala_aula", "corredor") if os.path.exists(os.path.join(OUT, n + ".png"))]
    sheet = Image.new("RGB", (768, 432 * len(nomes)), (0, 0, 0))
    for k, n in enumerate(nomes):
        im = Image.open(os.path.join(OUT, n + ".png")).convert("RGBA")
        if n == "quarto":
            im.alpha_composite(Image.open(os.path.join(OUT, "qu_mesa.png")).convert("RGBA"))
        sheet.paste(im.convert("RGB").resize((768, 432)), (0, 432 * k))
    sheet.save(os.path.join(HERE, "build", "_bgs.jpg"), quality=85)


if __name__ == "__main__":
    import sys
    so = sys.argv[1:]
    for fn in (quarto, sala_aula, corredor):
        if not so or fn.__name__ in so:
            fn()
    folha_conferencia()
