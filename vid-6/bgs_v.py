# -*- coding: utf-8 -*-
"""Cenários VERTICAIS (9:16) do ep. 6 para os Shorts, desenhados do zero para a tela em pé.
Mundo da câmera: 1296x2304 (a tela final é 1080x1920). Saída: bg_v/*.png

Cada cenário tem um MAPA (MAPAS[nome]) que leva as posições do vídeo longo (mundo 2304x1296) para este mundo,
para os atores do roteiro caírem no lugar certo dos móveis daqui:  x' = xv + (x - xh) * k,  y' = yv + (y - yh) * sy,
altura' = altura * s.

Uso: python bgs_v.py [nome ...]
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import bgs
from bgs import LINE, MADEIRA, MADEIRA_ESC, Canvas, _cadeira_escritorio, _guitarra, _planta, _quadro, dark, font, snoise

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg_v")
os.makedirs(OUT, exist_ok=True)
W, H = 1296, 2304
bgs.W, bgs.H, bgs.OUT = W, H, OUT          # a Canvas do bgs passa a desenhar em pé, salvando em bg_v/

# mapa do vídeo longo -> vertical, por cenário: (xh, xv, k, yh, yv, sy, s)
MAPAS = {
    "sala_vig":      (1130, 648, 0.55, 1040, 1560, 1.0, 1.0),
    "sala_modelo":   (1130, 648, 0.55, 1040, 1560, 1.0, 1.0),
    "sv_frente":     (1150, 648, 0.55, 1010, 1500, 1.0, 1.0),
    "quarto_rachel": (1150, 648, 0.56, 0, 600, 1.0, 0.85),
    "pinturas":      (1152, 648, 0.604, 330, 710, 1.386, 1.0),
    "loja":          (1000, 648, 0.55, 1180, 1700, 1.0, 1.0),
    "escritorio":    (1150, 648, 0.55, 990, 1500, 1.0, 1.0),
    "vestiario":     (1705, 1000, 0.55, 1210, 1700, 1.0, 0.95),
}

# ------------------------------------------------------------------ constantes com os MESMOS nomes do bgs.py (o render usa estas)
SV_PISO = 1425
SV_MESA = (208, 1088, 1290, 1350, 1388)
MON_L = (90, 600, 670, 950)            # câmera do quarto (580x350, mesma proporção do quarto)
MON_R = (726, 690, 1196, 950)          # terminal
BOTOES = (990, 1226, 1140, 1316)
BOT_VERM = (1028, 1262)
BOT_VERDE = (1102, 1262)
CAM_TETO = (1150, 170)
SV_SEAT = (648, 1560)
SV_GROUND = 1760
QR_PISO = 1070
QR_SOFA = (687, 1101, 1020, 1160, 1240)
QR_CAVALETE = (637, 1500)
QR_PORTA = (520, 750, 648, 1070)
QR_QUADROS = ((815, 1075), (975, 1075), (815, 1182), (975, 1182))
QR_MINI = 0.85
LJ_GROUND = 1700
LJ_BALCAO = (439, 1011, 1350, 1390)
ES_SEAT = (648, 1500)
ES_MESA = 1410
VE_GROUND = 1700
VE_ARMARIO = (880, 790, 1120, 1570)
SVF_SEAT = (648, 1500)
CAM_TETO2 = (190, 210)
PINT_BOX = [(90, 360, 618, 1060), (678, 360, 1206, 1060), (90, 1150, 618, 1850), (678, 1150, 1206, 1850)]
PALAVRAS, PAL_POS, PAL_COR = bgs.PALAVRAS, [(0.5, 0.66), (0.5, 0.3), (0.55, 0.28), (0.5, 0.2)], bgs.PAL_COR
TAM_V = {"POR FAVOR": 66, "AJUDA": 92, "EU": 120, "THOMAS": 80}
TERM_FONTE = 17


# ================================================================== SALA DE VIGILÂNCIA (em pé)
def _sala_vig(ligada, nome):
    c = Canvas([(0, (46, 52, 60)), (SV_PISO, (36, 40, 48)), (SV_PISO + 1, (40, 40, 44)), (H, (24, 24, 28))])
    c.a *= (0.9 + 0.2 * snoise(W, H, 50, 161))[..., None]

    def parede(d):
        for y in range(120, SV_PISO, 130):
            off = 0 if (y // 130) % 2 else 110
            d.line((0, y, W, y), fill=(40, 46, 54, 255), width=3)
            for x in range(-off, W, 220):
                d.line((x, y, x, y + 130), fill=(40, 46, 54, 255), width=3)
        d.rectangle((0, SV_PISO - 26, W, SV_PISO), fill=(30, 32, 36, 255))
        for k in range(-8, 9):
            d.line((W / 2 + k * 90, SV_PISO, W / 2 + k * 200, H), fill=(34, 34, 38, 255), width=3)
        for y in (1500, 1620, 1800, 2050):
            d.line((0, y, W, y), fill=(34, 34, 38, 255), width=3)
        d.rectangle((0, 64, W, 84), fill=(58, 62, 70, 255), outline=LINE, width=3)
        d.rectangle((300, 0, 330, 64), fill=(58, 62, 70, 255), outline=LINE, width=3)
        d.rectangle((260, 110, 900, 136), fill=(230, 240, 250, 255), outline=LINE, width=4)         # luminária
        d.rectangle((90, 230, 290, 300), fill=(56, 60, 66, 255), outline=LINE, width=4)            # ventilação
        for k in range(5):
            d.line((100, 240 + k * 12, 280, 240 + k * 12), fill=(30, 32, 36, 255), width=4)
        # aviso grande: NADA ENTRA. NADA SAI.
        d.rectangle((420, 230, 860, 520), fill=(236, 232, 214, 255), outline=LINE, width=6)
        d.rectangle((420, 230, 860, 300), fill=(220, 180, 30, 255), outline=LINE, width=6)
        d.text((640, 266), "ATENÇÃO", font=font("Black", 44), fill=LINE + (255,), anchor="mm")
        d.text((640, 370), "NADA ENTRA.", font=font("ExtraBold", 54), fill=(30, 30, 34, 255), anchor="mm")
        d.text((640, 450), "NADA SAI.", font=font("ExtraBold", 54), fill=(180, 30, 30, 255), anchor="mm")
        # câmera no canto do teto
        cx, cy = CAM_TETO
        d.rectangle((cx + 60, cy - 70, cx + 146, cy - 40), fill=(220, 222, 226, 255), outline=LINE, width=4)
        d.line((cx + 70, cy - 55, cx + 10, cy - 20), fill=(200, 202, 206, 255), width=16)
        d.rounded_rectangle((cx - 90, cy - 40, cx + 30, cy + 20), 20, fill=(226, 228, 232, 255), outline=LINE, width=5)
        d.ellipse((cx - 74, cy - 10, cx - 34, cy + 30), fill=(20, 22, 28, 255), outline=LINE, width=4)
        d.ellipse((cx - 64, cy, cx - 50, cy + 14), fill=(70, 90, 140, 255))
        d.ellipse((cx + 4, cy - 24, cx + 18, cy - 10), fill=(80, 20, 20, 255))
        # extintor na parede da esquerda
        d.rounded_rectangle((40, 1180, 80, 1300), 14, fill=(200, 36, 32, 255), outline=LINE, width=4)
        d.rectangle((48, 1160, 72, 1182), fill=(40, 40, 44, 255))
        d.rectangle((28, 1080, 94, 1140), fill=(200, 36, 32, 255), outline=LINE, width=3)
        # bebedouro no chão, à direita
        d.rectangle((1130, 1430, 1270, 1800), fill=(212, 216, 220, 255), outline=LINE, width=6)
        d.rectangle((1150, 1500, 1250, 1560), fill=(60, 64, 70, 255), outline=LINE, width=4)
        d.rectangle((1180, 1520, 1194, 1550), fill=(70, 150, 230, 255))
        d.rectangle((1208, 1520, 1222, 1550), fill=(220, 60, 50, 255))
        d.rounded_rectangle((1140, 1250, 1260, 1430), 40, fill=(130, 190, 230, 200), outline=LINE, width=5)
        d.rectangle((1180, 1230, 1220, 1254), fill=(60, 110, 190, 255), outline=LINE, width=3)
        d.polygon([(60, 1880), (150, 1880), (140, 2010), (70, 2010)], fill=(50, 54, 60, 255), outline=LINE)   # lixeira
    c.draw(parede)
    c.glow(580, 130, 360, (150, 170, 190), 0.3, ry=110)
    mx0, mx1, top, frente, borda = SV_MESA

    def mesa(d):
        for (x0, y0, x1, y1) in (MON_L, MON_R):
            d.rectangle((x0 - 22, y0 - 22, x1 + 22, y1 + 30), fill=(22, 22, 26, 255), outline=LINE, width=7)
            d.rectangle((x0, y0, x1, y1), fill=(8, 9, 11, 255))
            cxm = (x0 + x1) / 2
            d.rectangle((cxm - 20, y1 + 30, cxm + 20, top + 10), fill=(30, 30, 34, 255), outline=LINE, width=4)
            d.polygon([(cxm - 100, top + 22), (cxm + 100, top + 22), (cxm + 82, top + 2), (cxm - 82, top + 2)], fill=(34, 34, 40, 255), outline=LINE)
            d.ellipse((x1 + 2, y1 + 8, x1 + 12, y1 + 18), fill=(40, 200, 90, 255) if ligada else (60, 60, 60, 255))
            if not ligada:
                d.polygon([(x0 + 30, y0 + 20), (x0 + 110, y0 + 20), (x0 + 40, y1 - 30), (x0 + 10, y1 - 30)], fill=(30, 34, 42, 255))
        d.polygon([(mx0 + 30, top), (mx1 - 30, top), (mx1, frente), (mx0, frente)], fill=(150, 152, 156, 255), outline=LINE, width=6)
        d.rectangle((mx0, frente, mx1, borda), fill=(110, 112, 118, 255), outline=LINE, width=6)
        for xx in (mx0 + 24, mx1 - 64):
            d.rectangle((xx, borda, xx + 40, SV_GROUND - 30), fill=(80, 82, 88, 255), outline=LINE, width=5)
        d.rectangle((mx0 + 24, borda, mx0 + 240, 1640), fill=(96, 98, 104, 255), outline=LINE, width=5)       # gaveteiro
        for k in range(3):
            d.rectangle((mx0 + 40, borda + 20 + k * 80, mx0 + 224, borda + 86 + k * 80), outline=LINE, width=4)
            d.rectangle((mx0 + 112, borda + 46 + k * 80, mx0 + 152, borda + 56 + k * 80), fill=(190, 190, 196, 255))
        d.polygon([(760, top + 12), (960, top + 12), (968, top + 42), (752, top + 42)], fill=(36, 36, 40, 255), outline=LINE)   # teclado
        for k in range(3):
            d.line((766, top + 20 + k * 8, 954, top + 20 + k * 8), fill=(70, 70, 76, 255), width=3)
        bx0, by0, bx1, by1 = BOTOES
        d.polygon([(bx0 + 12, by0), (bx1 - 12, by0), (bx1, by1), (bx0, by1)], fill=(150, 156, 164, 255), outline=LINE, width=5)
        d.rectangle((bx0, by1, bx1, by1 + 24), fill=(110, 116, 124, 255), outline=LINE, width=5)
        for (cx, cy), cor in ((BOT_VERM, (210, 30, 30)), (BOT_VERDE, (30, 170, 70))):
            d.ellipse((cx - 30, cy - 18, cx + 30, cy + 22), fill=dark(cor, 0.55) + (255,), outline=LINE, width=4)
            d.ellipse((cx - 24, cy - 24, cx + 24, cy + 12), fill=cor + (255,), outline=LINE, width=4)
            d.ellipse((cx - 14, cy - 18, cx - 2, cy - 10), fill=(255, 255, 255, 140))
    c.draw(mesa)
    if ligada:
        for (x0, y0, x1, y1) in (MON_L, MON_R):
            c.glow((x0 + x1) / 2, (y0 + y1) / 2, 300, (70, 90, 110), 0.22, ry=220)
        c.glow(648, 1290, 420, (60, 80, 100), 0.18, ry=120)
    c.draw(lambda d: _cadeira_escritorio(d, SV_SEAT[0], SV_SEAT[1]))
    c.grain(5, 117)
    c.vignette(0.45)
    c.save(nome)


def sala_vig():
    _sala_vig(True, "sala_vig")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _cadeira_escritorio(ImageDraw.Draw(lay), SV_SEAT[0], SV_SEAT[1], so_encosto=True)
    lay.save(os.path.join(OUT, "sv_encosto.png"))


def sala_modelo():
    _sala_vig(False, "sala_modelo")


# ================================================================== CONTRAPLANO (Thomas de frente)
def sv_frente():
    c = Canvas([(0, (40, 46, 54)), (1500, (32, 36, 44)), (1501, (34, 34, 38)), (H, (20, 20, 24))])
    c.a *= (0.9 + 0.2 * snoise(W, H, 50, 181))[..., None]

    def corpo(d):
        for y in range(120, 1500, 130):
            off = 0 if (y // 130) % 2 else 110
            d.line((0, y, W, y), fill=(34, 40, 48, 255), width=3)
            for x in range(-off, W, 220):
                d.line((x, y, x, y + 130), fill=(34, 40, 48, 255), width=3)
        d.rectangle((0, 64, W, 84), fill=(52, 56, 64, 255), outline=LINE, width=3)
        d.rectangle((900, 640, 1180, 1500), fill=(64, 70, 80, 255), outline=LINE, width=8)            # porta do WC
        d.rectangle((1120, 1020, 1150, 1060), fill=(170, 176, 184, 255), outline=LINE, width=3)
        d.rectangle((950, 590, 1130, 626), fill=(40, 40, 46, 255), outline=LINE, width=3)
        d.text((1040, 608), "WC", font=font("Bold", 26), fill=(220, 220, 226, 255), anchor="mm")
        cx, cy = CAM_TETO2
        d.rectangle((cx - 140, cy - 70, cx - 60, cy - 40), fill=(220, 222, 226, 255), outline=LINE, width=4)
        d.line((cx - 70, cy - 55, cx - 10, cy - 20), fill=(200, 202, 206, 255), width=16)
        d.rounded_rectangle((cx - 30, cy - 40, cx + 90, cy + 20), 20, fill=(226, 228, 232, 255), outline=LINE, width=5)
        d.ellipse((cx + 34, cy - 10, cx + 74, cy + 30), fill=(20, 22, 28, 255), outline=LINE, width=4)
        d.ellipse((cx - 18, cy - 24, cx - 4, cy - 10), fill=(80, 20, 20, 255))
        d.rectangle((150, 520, 450, 740), fill=(150, 120, 80, 255), outline=LINE, width=6)               # quadro de avisos
        for (x_, y_, cor) in ((180, 550, (250, 250, 236)), (300, 560, (250, 230, 120)), (190, 640, (236, 240, 250))):
            d.rectangle((x_, y_, x_ + 100, y_ + 70), fill=cor + (255,), outline=LINE, width=2)
        d.rectangle((420, 110, 1000, 136), fill=(230, 240, 250, 255), outline=LINE, width=4)
        d.rounded_rectangle((SVF_SEAT[0] - 150, SVF_SEAT[1] - 420, SVF_SEAT[0] + 150, SVF_SEAT[1] - 30), 40,
                            fill=(30, 30, 36, 255), outline=LINE, width=6)
    c.draw(corpo)
    c.glow(648, 1100, 420, (70, 100, 140), 0.25, ry=420)
    c.grain(5, 183)
    c.vignette(0.45)
    c.save("sv_frente")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(H - 1525):                                                                              # tampo da mesa (escurece pra perto)
        v = int(96 - 50 * k / (H - 1525))
        d.line((0, 1525 + k, W, 1525 + k), fill=(v, v + 2, v + 8, 255))
    d.rectangle((0, 1525, W, 1547), fill=(130, 132, 138, 255), outline=LINE, width=4)
    d.line((210, 1662, 250, 1760, 330, 1830), fill=(16, 16, 18, 255), width=9, joint="curve")              # cabos
    d.line((1086, 1662, 1046, 1760, 966, 1830), fill=(16, 16, 18, 255), width=9, joint="curve")
    d.rounded_rectangle((300, 1800, 996, 1900), 20, fill=(40, 42, 48, 255), outline=LINE, width=5)          # calha dos cabos
    for (x0, x1) in ((-140, 420), (876, 1436)):
        d.rounded_rectangle((x0, 1150, x1, 1600), 30, fill=(26, 26, 30, 255), outline=LINE, width=8)
        d.rounded_rectangle((x0 + 90, 1240, x1 - 90, 1520), 26, fill=(32, 32, 38, 255), outline=(16, 16, 18, 255), width=4)
        for k in range(6):
            d.line((x0 + 140, 1280 + k * 34, x1 - 140, 1280 + k * 34), fill=(18, 18, 22, 255), width=8)
        cxm = (x0 + x1) / 2
        d.rectangle((cxm - 40, 1600, cxm + 40, 1650), fill=(30, 30, 34, 255), outline=LINE, width=4)
    lay.save(os.path.join(OUT, "svf_frente.png"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((SVF_SEAT[0] - 260, SVF_SEAT[1] - 560, SVF_SEAT[0] + 260, SVF_SEAT[1] + 40), fill=(120, 170, 230, 44))
    lay.filter(ImageFilter.GaussianBlur(70)).save(os.path.join(OUT, "svf_luz.png"))


# ================================================================== QUARTO DA RACHEL (em pé, visto do alto)
def quarto_rachel():
    c = Canvas([(0, (120, 108, 96)), (QR_PISO, (104, 94, 84)), (QR_PISO + 1, (128, 108, 88)), (H, (98, 82, 66))])
    bx0, bx1, top = 150, 1146, 300

    def corpo(d):
        d.polygon([(0, 0), (bx0, top), (bx0, QR_PISO), (0, 1500)], fill=(108, 98, 88, 255))
        d.polygon([(W, 0), (bx1, top), (bx1, QR_PISO), (W, 1500)], fill=(100, 90, 82, 255))
        d.polygon([(0, 0), (W, 0), (bx1, top), (bx0, top)], fill=(150, 142, 132, 255))
        d.polygon([(0, 1500), (bx0, QR_PISO), (bx1, QR_PISO), (W, 1500), (W, H), (0, H)], fill=(132, 110, 86, 255))
        for k in range(-10, 11):
            d.line((W / 2 + k * 60, QR_PISO, W / 2 + k * 150, H), fill=(112, 92, 72, 255), width=3)
        for x in range(bx0, bx1, 50):
            d.line((x, top, x, QR_PISO), fill=(112, 102, 92, 255), width=9)
        d.line((bx0, QR_PISO, bx1, QR_PISO), fill=(70, 60, 52, 255), width=10)
        x0, y0, x1, y1 = QR_PORTA
        d.rectangle((x0 - 12, y0 - 12, x1 + 12, y1), fill=(220, 214, 200, 255), outline=LINE, width=5)
        d.rectangle((x0, y0, x1, y1), fill=(176, 170, 160, 255), outline=LINE, width=5)
        d.rectangle((x1 - 30, (y0 + y1) / 2, x1 - 12, (y0 + y1) / 2 + 24), fill=(80, 80, 86, 255), outline=LINE, width=2)
        d.rectangle((250, 970, 480, QR_PISO + 10), fill=MADEIRA + (255,), outline=LINE, width=5)            # rack e TV
        d.rectangle((270, 800, 460, 960), fill=(14, 16, 20, 255), outline=LINE, width=8)
        d.rectangle((345, 960, 385, 972), fill=(30, 30, 34, 255))
        _quadro(d, (220, 400, 420, 560), (110, 150, 120), moldura=(150, 120, 80),
                conteudo=lambda d_, a_, b_, c_, e_: d_.ellipse((a_ + 40, b_ + 30, c_ - 40, e_ - 20), fill=(230, 200, 120, 255)))
        _quadro(d, (720, 380, 960, 560), (90, 120, 170), moldura=(150, 120, 80),
                conteudo=lambda d_, a_, b_, c_, e_: d_.polygon([(a_, e_), ((a_ + c_) / 2, b_ + 30), (c_, e_)], fill=(70, 110, 80, 255)))
        _quadro(d, (760, 640, 920, 760), (190, 120, 110), moldura=(150, 120, 80))
        _quadro(d, (470, 470, 620, 600), (200, 190, 150), moldura=(150, 120, 80))
        d.polygon([(1196, 400), (1270, 330), (1270, 1400), (1196, 1300)], fill=(36, 32, 30, 255), outline=LINE)   # banheiro
        sx0, sx1, st, ss, sb = QR_SOFA
        d.rounded_rectangle((sx0, st, sx1, ss + 10), 26, fill=(120, 60, 56, 255), outline=LINE, width=6)
        for k in range(2):
            xx = sx0 + 24 + k * (sx1 - sx0 - 48) / 2
            d.rounded_rectangle((xx, st + 18, xx + (sx1 - sx0 - 48) / 2 - 8, ss - 10), 16, fill=(138, 72, 66, 255), outline=(90, 44, 40, 255), width=4)
        d.rounded_rectangle((sx0 - 16, ss - 20, sx1 + 16, sb), 20, fill=(130, 66, 60, 255), outline=LINE, width=6)
        for xx in (sx0 - 24, sx1 + 24):
            d.rounded_rectangle((xx - 30, st + 40, xx + 30, sb), 20, fill=(112, 56, 52, 255), outline=LINE, width=6)
        d.rounded_rectangle((sx0 + 30, ss - 54, sx0 + 140, ss + 8), 20, fill=(220, 200, 150, 255), outline=LINE, width=4)
        d.line((1158, 1240, 1158, 940), fill=(50, 46, 44, 255), width=10)                                       # abajur
        d.polygon([(1100, 940), (1216, 940), (1192, 850), (1124, 850)], fill=(240, 222, 170, 255), outline=LINE)
        d.ellipse((1120, 1230, 1196, 1258), fill=(50, 46, 44, 255))
        d.polygon([(30, 1240), (380, 1230), (420, 1650), (10, 1680)], fill=(80, 66, 54, 255), outline=LINE)     # cama
        d.polygon([(44, 1250), (366, 1242), (402, 1630), (24, 1656)], fill=(196, 206, 220, 255), outline=LINE)
        d.polygon([(64, 1262), (340, 1254), (348, 1340), (58, 1352)], fill=(240, 240, 236, 255), outline=LINE)
        d.polygon([(40, 1420), (376, 1410), (402, 1630), (24, 1656)], fill=(110, 140, 180, 255), outline=LINE)
        for k in range(1, 5):
            d.line((40 + k * 3, 1420 + k * 46, 376 + k * 5, 1410 + k * 42), fill=(90, 118, 156, 255), width=4)
        d.rounded_rectangle((463, 1120, 570, 1320), 22, fill=(70, 96, 110, 255), outline=LINE, width=5)       # poltrona
        d.rounded_rectangle((475, 1080, 558, 1160), 18, fill=(80, 108, 124, 255), outline=LINE, width=5)
        d.ellipse((860, 1240, 960, 1300), fill=MADEIRA + (255,), outline=LINE, width=5)                        # mesinha
        d.rectangle((902, 1300, 918, 1370), fill=MADEIRA_ESC + (255,))
        d.rounded_rectangle((884, 1220, 908, 1252), 6, fill=(250, 250, 246, 255), outline=LINE, width=3)
        d.polygon([(945, 1560), (1225, 1545), (1250, 1680), (930, 1695)], fill=MADEIRA + (255,), outline=LINE)  # mesa da frente
        d.rectangle((950, 1695, 966, 1820), fill=MADEIRA_ESC + (255,))
        d.rectangle((1220, 1680, 1236, 1800), fill=MADEIRA_ESC + (255,))
        d.ellipse((1010, 1580, 1080, 1616), fill=(250, 250, 246, 255), outline=LINE, width=3)
        for cx_, cy_ in ((880, 1500), (1240, 1480)):
            d.rectangle((cx_ - 46, cy_ - 130, cx_ + 46, cy_ - 104), fill=MADEIRA + (255,), outline=LINE, width=4)
            d.polygon([(cx_ - 54, cy_ - 40), (cx_ + 54, cy_ - 40), (cx_ + 62, cy_), (cx_ - 62, cy_)], fill=MADEIRA + (255,), outline=LINE)
            for sg in (-1, 1):
                d.line((cx_ + sg * 48, cy_ - 120, cx_ + sg * 48, cy_ - 40), fill=LINE, width=8)
                d.line((cx_ + sg * 54, cy_, cx_ + sg * 56, cy_ + 100), fill=MADEIRA_ESC + (255,), width=12)
        for k in range(4):                                                                                    # telas em branco
            d.polygon([(1110 - k * 14, 1300 + k * 6), (1180 - k * 14, 1294 + k * 6), (1186 - k * 14, 1480 + k * 6), (1116 - k * 14, 1486 + k * 6)],
                      fill=(236, 232, 222, 255), outline=LINE)
        d.ellipse((441, 1360, 844, 1640), fill=(150, 120, 90, 255), outline=(110, 86, 64, 255), width=8)       # tapete
        d.ellipse((500, 1400, 785, 1600), outline=(170, 140, 104, 255), width=6)
        d.rectangle((720, 1390, 820, 1408), fill=MADEIRA + (255,), outline=LINE, width=3)                     # mesinha de tintas
        d.line((728, 1408, 728, 1500), fill=MADEIRA_ESC + (255,), width=8)
        d.line((812, 1408, 812, 1500), fill=MADEIRA_ESC + (255,), width=8)
        for k, cor in enumerate(((210, 60, 50), (60, 120, 200), (240, 200, 60))):
            d.rectangle((728 + k * 28, 1362, 750 + k * 28, 1390), fill=cor + (255,), outline=LINE, width=2)
        # parte da frente do piso: chinelos, cesto, livros
        d.ellipse((120, 1900, 200, 1940), fill=(200, 80, 90, 255), outline=LINE, width=3)
        d.ellipse((210, 1910, 290, 1950), fill=(200, 80, 90, 255), outline=LINE, width=3)
        d.polygon([(980, 1900), (1140, 1900), (1120, 2060), (1000, 2060)], fill=(170, 140, 90, 255), outline=LINE)
        for k in range(3):
            d.rectangle((520 + k * 10, 2000 - k * 34, 720 - k * 10, 2032 - k * 34), fill=[(60, 90, 140), (150, 60, 50), (70, 120, 80)][k] + (255,), outline=LINE, width=3)
    c.draw(corpo)
    c.glow(648, 320, 520, (255, 230, 180), 0.32, ry=320)
    c.glow(1158, 900, 180, (255, 220, 150), 0.35)
    c.grain(4, 123)
    c.vignette(0.4)
    c.save("quarto_rachel")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = QR_CAVALETE
    s = 0.85
    d.line((cx - 120 * s, cy, cx - 30 * s, cy - 420 * s), fill=MADEIRA_ESC + (255,), width=14)
    d.line((cx + 120 * s, cy, cx + 30 * s, cy - 420 * s), fill=MADEIRA_ESC + (255,), width=14)
    d.line((cx, cy + 20, cx, cy - 300 * s), fill=MADEIRA_ESC + (255,), width=12)
    d.rectangle((cx - 150 * s, cy - 400 * s, cx + 150 * s, cy - 160 * s), fill=(150, 126, 96, 255), outline=LINE, width=6)
    d.rectangle((cx - 130 * s, cy - 380 * s, cx + 130 * s, cy - 180 * s), fill=(214, 200, 176, 255), outline=(120, 100, 76, 255), width=7)
    d.line((cx - 130 * s, cy - 280 * s, cx + 130 * s, cy - 280 * s), fill=(120, 100, 76, 255), width=7)
    d.line((cx, cy - 380 * s, cx, cy - 180 * s), fill=(120, 100, 76, 255), width=7)
    d.rectangle((cx - 170 * s, cy - 165 * s, cx + 170 * s, cy - 145 * s), fill=MADEIRA + (255,), outline=LINE, width=4)
    lay.save(os.path.join(OUT, "qr_cavalete.png"))


# ================================================================== LOJA (em pé)
def loja():
    c = Canvas([(0, (64, 34, 30)), (LJ_GROUND - 160, (56, 30, 28)), (LJ_GROUND - 159, (70, 50, 38)), (H, (50, 36, 28))])

    def corpo(d):
        for x in range(0, W, 46):
            d.line((x, 120, x, LJ_GROUND - 160), fill=(54, 28, 24, 255), width=4)
        for k in range(-8, 9):
            d.line((W / 2 + k * 90, LJ_GROUND - 160, W / 2 + k * 200, H), fill=(58, 40, 30, 255), width=3)
        d.rectangle((0, 0, W, 120), fill=(24, 20, 20, 255))
        d.line((648, 120, 648, 820), fill=LINE, width=5)                                                      # luminária
        d.polygon([(568, 900), (728, 900), (688, 820), (608, 820)], fill=(40, 70, 60, 255), outline=LINE)
        d.rectangle((150, 170, 1146, 270), fill=(20, 18, 18, 255), outline=(200, 160, 70, 255), width=5)
        d.text((648, 220), "SOM DO CENTRO", font=font("ExtraBold", 60), fill=(230, 190, 90, 255), anchor="mm")
        d.polygon([(80, 300), (1216, 300), (1196, 400), (100, 400)], fill=(210, 30, 36, 255), outline=LINE)
        d.text((648, 350), "LIQUIDAÇÃO · ÚLTIMOS DIAS", font=font("Black", 52), fill=(255, 220, 40, 255), anchor="mm")
        cores = [(200, 60, 40), (30, 30, 34), (220, 180, 90), (60, 110, 180), (230, 230, 220), (150, 40, 80), (200, 120, 50), (80, 160, 120)]
        for k in range(5):
            _guitarra(d, 400 + k * 150, 700, 0.95, cores[k], 0)
        for k in range(5):
            _guitarra(d, 400 + k * 150, 1080, 0.95, cores[(k + 5) % 8], 0)
        d.rectangle((20, 480, 300, LJ_GROUND - 160), fill=(16, 20, 32, 255), outline=LINE, width=10)         # porta de aço
        d.rectangle((20, 480, 300, 900), fill=(110, 112, 120, 255), outline=LINE, width=6)
        for y in range(490, 900, 18):
            d.line((26, y, 294, y), fill=(84, 86, 94, 255), width=4)
        d.rectangle((200, 1150, 216, 1500), fill=(40, 40, 46, 255))
        d.ellipse((188, 1120, 228, 1160), fill=(255, 220, 150, 255))
        d.text((160, 940), "FECHADO", font=font("Black", 42), fill=(220, 40, 40, 255), anchor="mm")
        for (x0, w_, h_) in ((1070, 200, 260),):                                                              # amplificador
            d.rectangle((x0, LJ_GROUND - h_, x0 + w_, LJ_GROUND), fill=(30, 28, 28, 255), outline=LINE, width=6)
            d.rectangle((x0 + 16, LJ_GROUND - h_ + 50, x0 + w_ - 16, LJ_GROUND - 16), fill=(56, 50, 46, 255))
            for yy in range(LJ_GROUND - h_ + 60, LJ_GROUND - 20, 14):
                d.line((x0 + 20, yy, x0 + w_ - 20, yy), fill=(40, 36, 34, 255), width=3)
            d.rectangle((x0 + 10, LJ_GROUND - h_ + 10, x0 + w_ - 10, LJ_GROUND - h_ + 40), fill=(210, 190, 120, 255))
        d.rectangle((1080, 1260, 1260, 1430), fill=(30, 28, 28, 255), outline=LINE, width=6)                 # amplificador pequeno em cima
        d.rectangle((1094, 1300, 1246, 1416), fill=(56, 50, 46, 255))
        # bateria na frente (no chão, à direita do balcão) e caixa de discos
        d.ellipse((60, 1880, 320, 1990), fill=(200, 200, 206, 255), outline=LINE, width=5)
        d.rectangle((60, 1935, 320, 2100), fill=(180, 40, 40, 255), outline=LINE, width=5)
        d.ellipse((60, 2050, 320, 2150), fill=(160, 34, 34, 255), outline=LINE, width=5)
        d.line((360, 1800, 360, 2120), fill=(180, 180, 186, 255), width=8)
        d.ellipse((290, 1780, 440, 1820), fill=(230, 200, 90, 255), outline=LINE, width=4)
        d.rectangle((900, 1960, 1220, 2140), fill=(150, 104, 70, 255), outline=LINE, width=6)
        for k in range(7):
            d.rectangle((920 + k * 42, 1900 - (k % 3) * 10, 952 + k * 42, 1962), fill=[(30, 30, 30), (200, 60, 50), (240, 220, 200)][k % 3] + (255,), outline=LINE, width=2)
        d.text((1060, 2050), "VINIL", font=font("Black", 44), fill=(250, 230, 200, 255), anchor="mm")
    c.draw(corpo)
    c.glow(648, 960, 460, (255, 210, 140), 0.38, ry=420)
    c.glow(208, 1140, 110, (255, 220, 150), 0.4)
    c.grain(5, 129)
    c.vignette(0.5)
    c.save("loja")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, x1, top, frente = LJ_BALCAO
    d.polygon([(x0 - 120, top), (x1 + 100, top), (x1 + 120, frente), (x0 - 140, frente)], fill=(170, 200, 210, 255), outline=LINE)
    d.rectangle((x0 - 140, frente, x1 + 120, LJ_GROUND + 30), fill=(92, 58, 38, 255), outline=LINE, width=6)
    for k in range(3):
        xx = x0 - 110 + k * (x1 - x0 + 200) / 3
        d.rectangle((xx + 10, frente + 30, xx + (x1 - x0 + 200) / 3 - 10, LJ_GROUND), outline=(70, 44, 28, 255), width=5)
    d.rectangle((x0 - 90, frente + 60, x0 + 110, frente + 150), fill=(250, 246, 230, 255), outline=LINE, width=3)
    d.text((x0 + 10, frente + 105), "-50%", font=font("Black", 56), fill=(210, 30, 36, 255), anchor="mm")
    d.rectangle((880, top - 130, 1060, top + 4), fill=(50, 52, 58, 255), outline=LINE, width=5)               # caixa registradora
    d.polygon([(900, top - 130), (1040, top - 130), (1020, top - 200), (920, top - 200)], fill=(70, 72, 80, 255), outline=LINE)
    d.rectangle((940, top - 186, 1000, top - 150), fill=(110, 200, 140, 255))
    for k in range(9):
        d.rectangle((900 + (k % 3) * 44, top - 112 + (k // 3) * 32, 930 + (k % 3) * 44, top - 90 + (k // 3) * 32), fill=(200, 200, 206, 255))
    d.ellipse((330, top - 30, 430, top + 10), fill=(230, 220, 200, 255), outline=LINE, width=3)
    for k, cor in enumerate(((220, 50, 40), (250, 200, 40), (60, 120, 200))):
        d.polygon([(350 + k * 26, top - 34), (370 + k * 26, top - 34), (360 + k * 26, top - 14)], fill=cor + (255,))
    lay.save(os.path.join(OUT, "lj_balcao.png"))


# ================================================================== ESCRITÓRIO (em pé)
def escritorio():
    c = Canvas([(0, (196, 204, 212)), (1460, (180, 188, 196)), (1461, (150, 150, 156)), (H, (120, 120, 128))])

    def corpo(d):
        d.rectangle((60, 160, 1236, 1360), fill=(150, 186, 220, 255), outline=(60, 64, 72, 255), width=14)
        for k, (x0, w_, h_) in enumerate(((80, 150, 620), (240, 120, 860), (370, 190, 560), (570, 130, 940), (710, 200, 700),
                                          (920, 150, 820), (1080, 140, 600))):
            d.rectangle((x0, 1360 - h_, x0 + w_, 1360), fill=(110 + k % 3 * 12, 130 + k % 2 * 10, 160, 255), outline=(80, 96, 120, 255), width=3)
            for yy in range(1360 - h_ + 30, 1340, 46):
                for xx in range(x0 + 18, x0 + w_ - 20, 34):
                    d.rectangle((xx, yy, xx + 16, yy + 22), fill=(176, 200, 226, 255))
        for x in range(60, 1236, 392):
            d.line((x, 160, x, 1360), fill=(60, 64, 72, 255), width=12)
        d.line((60, 760, 1236, 760), fill=(60, 64, 72, 255), width=8)
        for k in range(4):
            d.polygon([(200 + k * 330, 160), (270 + k * 330, 160), (130 + k * 330, 1360), (60 + k * 330, 1360)], fill=(255, 255, 255, 40))
        d.rectangle((60, 880, 1236, 940), fill=(236, 240, 244, 150))
        d.text((648, 910), "ATLAS · SELEÇÃO", font=font("Black", 44), fill=(90, 96, 110, 255), anchor="mm")
        d.rectangle((0, 1360, W, 1460), fill=(214, 214, 218, 255))
        for x in range(0, W, 140):
            d.line((x, 1460, x - 80, H), fill=(136, 136, 142, 255), width=3)
        d.line((0, 1700, W, 1700), fill=(136, 136, 142, 255), width=3)
        d.rectangle((1090, 1360, 1260, 1680), fill=(212, 216, 220, 255), outline=LINE, width=5)               # bebedouro
        d.rounded_rectangle((1110, 1200, 1240, 1370), 40, fill=(130, 190, 230, 210), outline=LINE, width=5)
        d.rounded_rectangle((ES_SEAT[0] - 130, ES_SEAT[1] - 330, ES_SEAT[0] + 130, ES_SEAT[1] - 40), 30, fill=(40, 40, 46, 255), outline=LINE, width=6)
        d.rectangle((100, 60, 1196, 110), fill=(176, 180, 188, 255))                                           # luminárias
    c.draw(corpo)
    c.draw(lambda d: _planta(d, 170, 1900, 460))
    c.glow(648, 700, 600, (255, 255, 255), 0.12, ry=600)
    c.grain(3, 141)
    c.vignette(0.35)
    c.save("escritorio")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(250, ES_MESA - 40), (1046, ES_MESA - 40), (1080, ES_MESA + 10), (216, ES_MESA + 10)], fill=(236, 236, 240, 255), outline=LINE)
    d.rectangle((216, ES_MESA + 10, 1080, ES_MESA + 44), fill=(200, 200, 206, 255), outline=LINE, width=5)
    for xx in (250, 1010):
        d.rectangle((xx, ES_MESA + 44, xx + 40, 1980), fill=(120, 120, 128, 255), outline=LINE, width=4)
    for k in range(9):
        d.polygon([(800 + k, ES_MESA - 50 - k * 9), (1000 + k, ES_MESA - 54 - k * 9), (1010 + k, ES_MESA - 30 - k * 9), (790 + k, ES_MESA - 26 - k * 9)],
                  fill=(250, 250, 246, 255), outline=(150, 150, 150, 255))
    d.polygon([(420, ES_MESA - 34), (620, ES_MESA - 38), (630, ES_MESA - 6), (410, ES_MESA - 2)], fill=(250, 250, 246, 255), outline=LINE)
    d.line((650, ES_MESA - 40, 720, ES_MESA - 20), fill=(30, 60, 160, 255), width=6)
    lay.save(os.path.join(OUT, "es_mesa.png"))


# ================================================================== VESTIÁRIO (em pé)
def vestiario():
    c = Canvas([(0, (70, 80, 82)), (1570, (60, 68, 70)), (1571, (60, 62, 66)), (H, (40, 42, 46))])
    c.a *= (0.92 + 0.16 * snoise(W, H, 60, 171))[..., None]
    a0, ay0, a1, ay1 = VE_ARMARIO

    def corpo(d):
        for y in range(1570, H, 60):
            d.line((0, y, W, y), fill=(50, 52, 56, 255), width=3)
        for x in range(0, W, 90):
            d.line((x, 1570, x - 40, H), fill=(50, 52, 56, 255), width=3)
        for x in range(0, W, 70):
            d.line((x, 1130, x, 1570), fill=(78, 90, 92, 255), width=3)
        for y in range(1130, 1570, 70):
            d.line((0, y, W, y), fill=(78, 90, 92, 255), width=3)
        for k in range(4):
            x0 = 160 + k * 240
            x1 = x0 + 240
            if x0 == a0:
                d.rectangle((x0, ay0, x1, ay1), fill=(30, 32, 34, 255), outline=LINE, width=6)
                d.rectangle((x0 + 14, ay0 + 220, x1 - 14, ay0 + 234), fill=(130, 140, 140, 255))
                d.line(((x0 + x1) / 2, ay0 + 30, (x0 + x1) / 2, ay0 + 80), fill=(180, 180, 186, 255), width=6)
                d.polygon([((x0 + x1) / 2 - 80, ay0 + 80), ((x0 + x1) / 2 + 80, ay0 + 80), ((x0 + x1) / 2 + 70, ay0 + 210), ((x0 + x1) / 2 - 70, ay0 + 210)],
                          fill=(92, 104, 120, 255), outline=LINE)
                d.polygon([(x1, ay0), (x1 + 110, ay0 + 30), (x1 + 110, ay1 - 20), (x1, ay1)], fill=(120, 136, 134, 255), outline=LINE)
            else:
                d.rectangle((x0, ay0, x1, ay1), fill=(120, 136, 134, 255), outline=LINE, width=6)
                for j in range(4):
                    d.line((x0 + 60, ay0 + 40 + j * 16, x1 - 60, ay0 + 40 + j * 16), fill=(70, 82, 80, 255), width=6)
                d.rectangle((x1 - 50, ay0 + 340, x1 - 30, ay0 + 420), fill=(70, 74, 78, 255), outline=LINE, width=3)
            d.rectangle((x0 + 70, ay0 + 120, x1 - 70, ay0 + 170), fill=(236, 236, 230, 255), outline=LINE, width=3)
            d.text(((x0 + x1) / 2, ay0 + 145), f"{k + 4:02d}", font=font("Bold", 30), fill=(200, 30, 30, 255) if x0 == a0 else LINE + (255,), anchor="mm")
        d.rectangle((300, 1530, 1000, 1570), fill=MADEIRA + (255,), outline=LINE, width=5)                         # banco
        for xx in (340, 940):
            d.rectangle((xx, 1570, xx + 26, 1670), fill=(90, 94, 100, 255), outline=LINE, width=3)
        d.rectangle((160, 300, 560, 660), fill=(236, 232, 214, 255), outline=LINE, width=6)                         # aviso grande
        d.rectangle((160, 300, 560, 370), fill=(200, 40, 36, 255))
        d.text((360, 335), "AVISO", font=font("Black", 44), fill=(255, 255, 255, 255), anchor="mm")
        for k, ln in enumerate(("NENHUM OBJETO", "PESSOAL", "NA SALA")):
            d.text((360, 430 + k * 70), ln, font=font("ExtraBold", 40), fill=(30, 30, 34, 255), anchor="mm")
        d.rectangle((760, 330, 1160, 660), fill=(160, 190, 196, 255), outline=LINE, width=8)                        # espelho
        d.line((800, 380, 880, 330), fill=(220, 240, 240, 255), width=10)
        d.rectangle((250, 100, 1050, 126), fill=(230, 240, 236, 255), outline=LINE, width=4)
    c.draw(corpo)
    c.glow(648, 140, 520, (200, 220, 210), 0.28, ry=240)
    c.grain(4, 173)
    c.vignette(0.45)
    c.save("vestiario")


# ================================================================== AS PINTURAS (em pé: 2x2, quadros retrato)
def pinturas():
    c = Canvas([(0, (110, 54, 50)), (1100, (120, 60, 56)), (1101, (130, 66, 60)), (H, (96, 48, 44))])

    def sofa(d):
        for k in range(2):
            d.rounded_rectangle((40 + k * 620, 200, 640 + k * 620, 1110), 50, fill=(138, 72, 66, 255), outline=(90, 44, 40, 255), width=8)
        d.rounded_rectangle((0, 1090, W, H + 40), 40, fill=(130, 66, 60, 255), outline=LINE, width=8)
    c.draw(sofa)
    c.glow(648, 900, 700, (255, 230, 180), 0.12, ry=900)
    c.grain(3, 193)
    img = Image.fromarray(np.clip(c.a, 0, 255).astype(np.uint8)).convert("RGBA")
    orig = bgs._palavra_ondulada
    bgs.PINT_BOX, bgs.PAL_POS = PINT_BOX, PAL_POS
    bgs._palavra_ondulada = lambda im, box, texto, pos, cor, alpha, tam=118: orig(im, box, texto, pos, cor, alpha, TAM_V[texto])
    try:
        for i in range(4):
            bgs._pintura(img, i)
        img.convert("RGB").save(os.path.join(OUT, "pinturas.png"))
        for i in range(4):
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            orig(lay, PINT_BOX[i], PALAVRAS[i], PAL_POS[i], (255, 255, 240), 255, TAM_V[PALAVRAS[i]])
            g = np.asarray(lay.filter(ImageFilter.GaussianBlur(12)), np.float32).copy()
            g[..., :3] = np.array((255, 60, 40) if i == 3 else (255, 220, 120), np.float32)
            g[..., 3] = np.clip(g[..., 3] * 2.2, 0, 255)
            out = Image.fromarray(g.astype(np.uint8), "RGBA")
            out.alpha_composite(lay)
            out.save(os.path.join(OUT, f"pal_{i}.png"))
    finally:
        bgs._palavra_ondulada = orig
    print("ok pinturas (vertical)")


def folha():
    nomes = ["sala_vig", "sala_modelo", "sv_frente", "quarto_rachel", "pinturas", "loja", "escritorio", "vestiario"]
    camadas = {"sala_vig": ["sv_encosto"], "sv_frente": ["svf_luz", "svf_frente"], "quarto_rachel": ["qr_cavalete"],
               "loja": ["lj_balcao"], "escritorio": ["es_mesa"]}
    sheet = Image.new("RGB", (324 * 8, 576), (0, 0, 0))
    for k, n in enumerate(nomes):
        im = Image.open(os.path.join(OUT, n + ".png")).convert("RGBA")
        for lay in camadas.get(n, []):
            im.alpha_composite(Image.open(os.path.join(OUT, lay + ".png")).convert("RGBA"))
        sheet.paste(im.convert("RGB").resize((324, 576)), (324 * k, 0))
    sheet.save(os.path.join(HERE, "_bgs_v.jpg"), quality=85)


if __name__ == "__main__":
    import sys
    so = sys.argv[1:]
    for fn in (sala_vig, sala_modelo, sv_frente, quarto_rachel, loja, escritorio, vestiario, pinturas):
        if not so or fn.__name__ in so:
            fn()
    folha()
