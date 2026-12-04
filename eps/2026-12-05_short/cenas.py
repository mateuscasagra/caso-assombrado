# -*- coding: utf-8 -*-
"""Cenários do episódio "Trinta e oito entraram" (Parte 1), desenhados 100% em código e em CAMADAS para o motor 2.5D
(nada de Figma ou imagem de IA). Formato: Short (plano dos bonecos 1296x2304, fundo 1536 de largura, a câmera anda).

O pátio da escola estadual no fim da tarde, em dois estados:
  patio   fim de tarde (17:40): céu azul-arroxeado com o último laranja atrás das árvores, postes de sódio acesos, janelas acesas
  noite   o mesmo pátio com os postes apagados e bem mais escuro (a luz que "volta" é desenhada por cima no visual.py)
Camadas de cada um: fundo (céu, lua, árvores em 3 camadas, prédio, quadra, chão em perspectiva) + frente (grade e capim, desfocados).
O ramo que balança no alto é uma camada solta (patio_ramo) animada pelo visual.py.

Uso: python cenas.py [patio25 | noite25 | ramo]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar,
                       poca, rachaduras, sombra, vinheta)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
RAIZ = next(p for p in (HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE)))
            if os.path.exists(os.path.join(p, "brand", "fonts", "Poppins-Bold.ttf")) and os.path.exists(os.path.join(p, "automacao", "canal.py")))
FONTS = os.path.join(RAIZ, "brand", "fonts")
os.makedirs(OUT, exist_ok=True)
CURTO = config_ep.FORMATO == "short"
WW, H = 1296, 2304            # plano dos bonecos
W = 1536                      # fundo mais largo (a câmera anda)
LINE = (22, 16, 14)

# ------------------------------------------------------------------ pontos usados pelo visual.py
PA_VP = (700, 1010)                   # ponto de fuga do chão
PA_PISO = 1180                        # onde o prédio encosta no chão
PA_POSTES = ((330, 1305, 600), (1105, 1290, 610))     # poste: x, pé (y do chão), y da cabeça (lâmpada)
PA_LAMP = tuple((x + (1 if i == 0 else -1) * 152, topo - 18, pe) for i, (x, pe, topo) in enumerate(PA_POSTES))   # lâmpadas: x, y, pé
PA_PORTA = (420, 900, 600, 1180)      # porta do corredor (acesa por dentro)
PA_CHAO = 2010                        # pés de quem está na frente da fila
PA_MARTA = (610, 2090)                # onde a Marta estava (a prancheta cai aqui)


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


def _silhueta(x0, x1, base, alt, seed, dente=26):
    """recorte de copas de árvore entre x0 e x1, de 'base' pra cima (até alt px)"""
    rng = np.random.default_rng(seed)
    pts = [(x0, base)]
    x = x0
    while x < x1:
        y = base - alt * (0.55 + 0.45 * rng.random())
        pts += [(x, y), (min(x1, x + dente * 0.5), y - rng.uniform(4, 18))]
        x += dente * rng.uniform(0.7, 1.4)
    return pts + [(x1, base)]


def _rim(t, pts, cor, alpha=120, w=3):
    """luz da lua na borda de cima de uma silhueta"""
    linhas(t, lambda d: d.line([(x, y) for x, y in pts[1:-1]], fill=cor + (alpha,), width=w))


def copa(t, cx, cy, r, seed, cores, rim_cor, n=16):
    """copa de árvore grande: bolas de folhas em vários tons, a borda de cima/esquerda com o luar"""
    rng = np.random.default_rng(seed)
    ms = []
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d_ = r * math.sqrt(rng.random()) * 0.8
        x, y = cx + math.cos(a) * d_, cy + math.sin(a) * d_ * 0.7
        rr = r * rng.uniform(0.28, 0.5)
        m = E((x - rr, y - rr, x + rr, y + rr))
        pintar(t, m, cores[k % len(cores)], tex="reboco", seed=seed + k, grad=(1.18, 0.78), ao=0.25, contorno=0, var=0.2)
        ms.append((x, y, rr))
    linhas(t, lambda d: [d.arc((x - rr, y - rr, x + rr, y + rr), 200, 290, fill=rim_cor + (110,), width=4) for x, y, rr in ms])


def arbusto(t, cx, base, alt, seed, cores, flor=None, w=None):
    """arbusto de canteiro: bolas de folha em tons diferentes, com florzinhas"""
    rng = np.random.default_rng(seed)
    for k in range(9):
        x = cx + rng.uniform(-alt * 0.6, alt * 0.6)
        y = base - alt * rng.uniform(0.25, 0.8)
        rr = alt * rng.uniform(0.22, 0.38)
        pintar(t, E((x - rr, y - rr, x + rr, y + rr), w), cores[k % len(cores)], tex="reboco", seed=seed + k, grad=(1.2, 0.72), ao=0.3, contorno=2, var=0.25)
    if flor:
        for k in range(10):
            x = cx + rng.uniform(-alt * 0.6, alt * 0.6)
            y = base - alt * rng.uniform(0.25, 0.85)
            pintar(t, E((x - 7, y - 7, x + 7, y + 7), w), flor, ao=0.1, contorno=1, var=0.1)


def capim(t, x0, x1, base, alt, seed, cores, n=120, w=3, mask=None):
    """capim: fiapos curvos de vários tons e alturas (mask: também desenha os fiapos numa máscara, pro sprite de primeiro plano)"""
    rng = np.random.default_rng(seed)
    md = ImageDraw.Draw(mask) if mask is not None else None

    def des(d):
        for k in range(n):
            x = rng.uniform(x0, x1)
            h = alt * rng.uniform(0.35, 1.0)
            c = cores[int(rng.integers(len(cores)))]
            dx = rng.uniform(-alt * 0.25, alt * 0.25)
            pts = [(x, base), (x + dx * 0.4, base - h * 0.55), (x + dx, base - h)]
            ww = int(rng.integers(w, w + 3))
            d.line(pts, fill=c + (235,), width=ww, joint="curve")
            if md is not None:
                md.line(pts, fill=255, width=ww, joint="curve")
    linhas(t, des)


def poste(t, x, pe, topo, lado, lit, seed):
    """poste de pátio: tubo de metal enferrujado, braço curvo, luminária de sódio (acesa ou apagada) + cone de luz"""
    pintar(t, R((x - 28, pe - 70, x + 28, pe)), (126, 124, 124), tex="reboco", seed=seed, ao=0.3, contorno=3, var=0.12, gasto=0.5)
    pintar(t, R((x - 9, topo, x + 9, pe - 60)), (92, 96, 106), tex="metal", seed=seed + 1, lado=0.5, ao=0.2, contorno=3, gasto=0.6)
    bx = x + lado * 120
    pintar(t, P([(x - 8, topo + 6), (x + 8, topo + 6), (bx + 4, topo - 34), (bx - 4, topo - 46)]), (88, 92, 100), tex="metal", ao=0.1, contorno=2)
    cab = [(bx - 8, topo - 52), (bx + lado * 70, topo - 40), (bx + lado * 62, topo - 14), (bx - 8, topo - 22)]
    pintar(t, P(cab), (58, 60, 68), tex="metal", seed=seed + 2, ao=0.2, contorno=3)
    lx = bx + lado * 32
    if lit:
        pintar(t, E((lx - 36, topo - 28, lx + 36, topo - 8)), (255, 232, 176), ao=0.0, contorno=1)
        cone = [(lx - 28, topo - 14), (lx + 28, topo - 14), (lx + 260, pe + 40), (lx - 260, pe + 40)]
        linhas(t, lambda d: d.polygon(cone, fill=(255, 196, 110, 26)), blur=14)
        luz(t, lx, topo - 14, 90, (255, 190, 100), 0.55)
        luz(t, lx, topo + 60, 200, (255, 176, 90), 0.18, ry=300)
        luz(t, lx, pe + 70, 300, (255, 186, 100), 0.34, ry=110)
    else:
        pintar(t, E((lx - 36, topo - 28, lx + 36, topo - 8)), (96, 92, 84), ao=0.2, contorno=2)
    return lx


def janela(t, x0, y0, w_, h_, seed, acesa):
    """janela de escola: caixilho de alumínio, vidro basculante em fileiras, grade por fora; acesa tem luz quente e silhuetas"""
    pintar(t, R((x0 - 8, y0 - 8, x0 + w_ + 8, y0 + h_ + 8)), (176, 176, 170), tex="metal", seed=seed, ao=0.2, contorno=3, gasto=0.4)
    if acesa:
        pintar(t, R((x0, y0, x0 + w_, y0 + h_)), (255, 226, 150), cor2=(240, 170, 90), ao=0.1, contorno=0, var=0.18)
        sx = x0 + w_ * (0.3 + 0.4 * ((seed * 7) % 3) / 2)
        pintar(t, E((sx - 14, y0 + h_ * 0.38, sx + 14, y0 + h_ * 0.38 + 30)), (110, 78, 50), ao=0.1, contorno=0, var=0.1)
        pintar(t, R((sx - 22, y0 + h_ * 0.38 + 30, sx + 22, y0 + h_)), (96, 70, 52), ao=0.1, contorno=0, var=0.1)
    else:
        pintar(t, R((x0, y0, x0 + w_, y0 + h_)), (44, 64, 104), cor2=(24, 32, 66), ao=0.1, contorno=0, var=0.12)
        linhas(t, lambda d: d.polygon([(x0 + 8, y0 + 6), (x0 + 40, y0 + 6), (x0 + 12, y0 + h_ - 6), (x0 + 6, y0 + h_ - 6)], fill=(150, 180, 230, 70)))
    linhas(t, lambda d: [d.line((x0, y0 + k * h_ / 5, x0 + w_, y0 + k * h_ / 5), fill=(120, 120, 116, 255), width=3) for k in range(1, 5)]
           + [d.line((x0 + w_ / 2, y0, x0 + w_ / 2, y0 + h_), fill=(150, 150, 146, 255), width=5)]
           + [d.line((x0 + k * w_ / 5, y0, x0 + k * w_ / 5, y0 + h_), fill=(30, 40, 90, 255), width=3) for k in range(1, 5)])
    sombra(t, R((x0 - 8, y0 + h_ + 6, x0 + w_ + 8, y0 + h_ + 40)), 0, 4, 10, 0.3)


# ================================================================== O PÁTIO (fim de tarde / sem luz)
def patio25(noite=False):
    nome = "noite" if noite else "patio"
    lit = not noite
    t = Tela(W, H, (40, 44, 70))
    vx, vy = PA_VP
    hor = 880
    # --- céu: azul-arroxeado em cima, o último laranja atrás das árvores; nuvens rosadas, estrelas, lua com halo
    ceu_a, ceu_b = ((14, 20, 58), (128, 84, 112)) if noite else ((26, 36, 92), (238, 150, 108))
    pintar(t, R((0, 0, W, hor + 60)), ceu_a, cor2=ceu_b, grad=(1.0, 1.0), ao=0.0, contorno=0, var=0.05, tex="reboco", seed=1, escala=2.0)
    rng = np.random.default_rng(5)
    linhas(t, lambda d: [d.ellipse((x, y, x + r, y + r), fill=(255, 250, 235, int(a))) for x, y, r, a in
                         zip(rng.uniform(0, W, 90), rng.uniform(0, 520, 90), rng.uniform(2, 5, 90), rng.uniform(90 if noite else 40, 230 if noite else 120, 90))])
    nuv = (150, 130, 190) if noite else (255, 170, 150)

    def nuvens(d):
        for k in range(9):
            cx_, cy_ = rng.uniform(0, W), rng.uniform(260, 760)
            for j in range(6):
                d.ellipse((cx_ + j * 60 - 120, cy_ + rng.uniform(-14, 14) - 22, cx_ + j * 60 + 70, cy_ + 18), fill=nuv + (46 if not noite else 30,))
    linhas(t, nuvens, blur=14)
    mx, my = 1180, 250
    pintar(t, E((mx - 44, my - 44, mx + 44, my + 44)), (252, 244, 222), ao=0.0, contorno=0, var=0.06, cor2=(228, 222, 200))
    luz(t, mx, my, 150, (190, 200, 255), 0.7)
    luz(t, mx, my, 420, (120, 140, 230), 0.2)
    # --- árvores lá longe (3 camadas): clara e azulada, do meio com borda iluminada pela lua, e a de perto, escura
    cams = (((98, 86, 140), 880, 200, 44), ((52, 56, 100), 930, 250, 34), ((22, 30, 54), 990, 270, 24)) if not noite else \
        (((40, 40, 84), 880, 200, 44), ((26, 30, 66), 930, 250, 34), ((12, 16, 34), 990, 270, 24))
    for k, (cor, base, alt, dente) in enumerate(cams):
        pts = _silhueta(-60, W + 60, base, alt, 20 + k, dente)
        pintar(t, P(pts), cor, ao=0.0, contorno=0, var=0.1, tex="reboco", seed=30 + k)
        if k >= 1:
            _rim(t, pts, (170, 190, 255), 120 if k == 1 else 70)
        if k < 2:
            neblina(t, base - 80, base + 30, cor=(170, 150, 190) if not noite else (90, 100, 150), k=0.22, seed=40 + k)
    # eucaliptos altos nas bordas e a copa grande atrás da quadra
    for ex_, alt in ((70, 640), (1450, 560), (240, 430)):
        rng_ = np.random.default_rng(int(ex_))
        pts = [(ex_ - 11, 1000), (ex_ + 11, 1000), (ex_ + 6 + rng_.uniform(-8, 8), 1000 - alt * 0.5), (ex_ + 3 + rng_.uniform(-14, 14), 1000 - alt)]
        pintar(t, P(pts), (74, 70, 80) if not noite else (36, 36, 48), tex="madeira_v", seed=int(ex_), ao=0.1, contorno=2, var=0.15)
        for j in range(26):
            yy = 1000 - alt * (0.5 + 0.5 * (j / 25) ** 0.8)
            xx = ex_ + rng_.uniform(-46, 46) * (1.2 - j / 30)
            ww_, hh_ = rng_.uniform(22, 46), rng_.uniform(34, 70)
            c_ = ((34, 56, 66), (44, 70, 70), (26, 46, 58))[j % 3] if not noite else ((14, 24, 34), (18, 30, 38), (10, 18, 28))[j % 3]
            pintar(t, E((xx - ww_, yy - hh_, xx + ww_, yy + hh_)), c_, tex="reboco", seed=j + int(ex_), ao=0.1, contorno=0, var=0.25)
    copa(t, 1330, 700, 190, 60, ((28, 52, 62), (38, 66, 72), (22, 40, 52), (46, 78, 76)) if not noite else ((12, 24, 32), (16, 30, 38), (10, 18, 26)),
         (170, 200, 255), 22)
    # --- o prédio da escola: telhado, caixa d'água, parede creme suja, faixa azul embaixo, janelas, porta com a luz do corredor
    bx0, bx1 = -80, 1010
    pintar(t, E((780, 612, 900, 640)), (36, 96, 168), ao=0.0, contorno=1)
    pintar(t, R((780, 626, 900, 790), 4), (40, 104, 176), tex="metal", seed=3, lado=0.7, grad=(1.1, 0.8), ao=0.25, contorno=3, gasto=0.5, var=0.12)
    pintar(t, E((780, 614, 900, 642)), (60, 128, 196), ao=0.0, contorno=2)
    pintar(t, P([(bx0, 722), (bx1 + 40, 700), (bx1 + 40, 790), (bx0, 800)]), (156, 84, 58), cor2=(110, 58, 44), tex="madeira", seed=4, escala=0.7, grad=(1.1, 0.8),
           ao=0.2, contorno=3, var=0.22, gasto=0.5)
    linhas(t, lambda d: [d.line((bx0, 722 + k * 16, bx1 + 40, 700 + k * 15), fill=(84, 40, 30, 150), width=2) for k in range(1, 5)])
    pintar(t, R((bx0, 788, bx1 + 40, 808)), (200, 196, 186), tex="reboco", seed=5, ao=0.2, contorno=3, var=0.1)               # calha
    pintar(t, R((bx0, 806, bx1, PA_PISO)), (214, 196, 148) if not noite else (150, 140, 112), cor2=(184, 164, 118) if not noite else (106, 98, 82),
           tex="reboco", seed=6, grad=(1.0, 0.8), ao=0.0, contorno=0, var=0.16, gasto=0.7, lado=0.5)
    pintar(t, R((bx0, 1096, bx1, PA_PISO)), (36, 56, 124) if not noite else (24, 34, 74), cor2=(26, 42, 100), tex="reboco", seed=7, ao=0.0, contorno=0, var=0.14, gasto=0.6)
    linhas(t, lambda d: d.line((bx0, 1096, bx1, 1096), fill=(20, 28, 70, 255), width=4))
    rng2 = np.random.default_rng(9)
    for k in range(7):                                                                                                         # mofo/escorridos
        sx = rng2.uniform(0, bx1)
        sombra(t, R((sx, 806, sx + rng2.uniform(14, 30), rng2.uniform(900, 1060))), 0, 0, 10, 0.22)
    pa = PA_PORTA
    acesas = (True, False, True, True, False)
    for k, x0 in enumerate((30, 160, 290, 680, 810)):
        janela(t, x0, 860, 112, 124, 10 + k, acesas[k] if lit or k in (0, 3) else False)
    # mural pintado pelos alunos e faixa da feira de ciências
    pintar(t, R((24, 1012, 392, 1086)), (236, 226, 190), ao=0.2, contorno=2, var=0.1, gasto=0.4)
    for k, cor in enumerate(((220, 70, 60), (240, 190, 50), (60, 150, 90), (60, 120, 200), (170, 80, 170), (240, 130, 50))):
        pintar(t, E((40 + k * 58, 1022 + (k % 2) * 14, 92 + k * 58, 1074 + (k % 2) * 6)), cor, tex="reboco", seed=k, ao=0.2, contorno=2, var=0.2, gasto=0.3)
    pintar(t, P([(690, 1006), (990, 1000), (990, 1058), (690, 1064)]), (238, 236, 226), tex="tecido", seed=12, ao=0.2, contorno=2, var=0.12, gasto=0.3)
    linhas(t, lambda d: d.text((840, 1033), "FEIRA DE CIÊNCIAS", font=font("ExtraBold", 28), fill=(40, 70, 150, 255), anchor="mm"))
    # porta (acesa por dentro) com placa SAÍDA verde, degraus e rampa
    pintar(t, R((pa[0] - 16, pa[1] - 16, pa[2] + 16, pa[3])), (210, 206, 196), tex="reboco", seed=14, ao=0.2, contorno=3, var=0.1)
    pintar(t, R((pa[0], pa[1], pa[2], pa[3])), (255, 214, 140), cor2=(150, 100, 64), ao=0.1, contorno=2, var=0.16)
    pintar(t, R((pa[0] + 10, pa[1] + 150, pa[0] + 70, pa[3])), (108, 78, 58), tex="madeira_v", seed=15, ao=0.3, contorno=2)       # armário do corredor
    linhas(t, lambda d: [d.line((pa[0] + 90, pa[1] + 40, pa[0] + 90, pa[3]), fill=(110, 80, 60, 140), width=3),
                         d.line((pa[0], pa[3] - 12, pa[2], pa[3] - 12), fill=(90, 66, 50, 255), width=3)])
    pintar(t, R((pa[0] - 6, pa[1] - 62, pa[2] + 6, pa[1] - 20), 6), (24, 150, 86), cor2=(16, 110, 64), ao=0.2, contorno=3)
    linhas(t, lambda d: d.text(((pa[0] + pa[2]) / 2, pa[1] - 41), "SAÍDA", font=font("Black", 26), fill=(236, 255, 240, 255), anchor="mm"))
    pintar(t, P([(pa[0] - 40, pa[3]), (pa[2] + 40, pa[3]), (pa[2] + 70, pa[3] + 52), (pa[0] - 70, pa[3] + 52)]), (150, 146, 142), tex="reboco", seed=16,
           ao=0.2, contorno=3, var=0.15, gasto=0.4)
    pintar(t, R((40, 1118, 392, 1180)), (190, 40, 40), ao=0.2, contorno=2, var=0.1)                                              # hidrante pintado
    pintar(t, R((646, 1006, 676, 1056), 4), (206, 36, 36), tex="metal", ao=0.3, contorno=3)                                       # alarme de incêndio
    pintar(t, E((654, 1018, 668, 1032)), (240, 230, 224), ao=0.1, contorno=1)
    pintar(t, R((716, 1090, 746, 1180), 6), (176, 176, 182), tex="metal", ao=0.3, contorno=2, gasto=0.4)                          # bebedouro
    pintar(t, R((700, 1070, 762, 1100), 8), (190, 192, 198), tex="metal", ao=0.3, contorno=3)
    # --- quadra coberta ao fundo: cobertura em arco, alambrado, trave, luz de sódio lá dentro
    pintar(t, R((1010, 880, W + 40, 1096)), (252, 186, 110), cor2=(150, 84, 52), ao=0.0, contorno=0, var=0.2, tex="reboco", seed=17)
    pintar(t, P([(1010, 880), (1100, 818), (1250, 784), (1400, 800), (W + 40, 850), (W + 40, 884), (1400, 846), (1250, 832), (1100, 862), (1010, 904)]), (60, 64, 76),
           tex="metal", seed=18, ao=0.2, contorno=3, gasto=0.5)
    linhas(t, lambda d: [d.line((x, 1096, x + 6, 870 - 70 * math.sin((x - 1010) / 560 * math.pi)), fill=(70, 74, 86, 255), width=6) for x in range(1030, W + 40, 130)])
    pintar(t, R((1262, 1010, 1432, 1096), 4), (240, 238, 232), ao=0.1, contorno=0)                                                  # trave
    pintar(t, R((1274, 1022, 1420, 1096)), (60, 54, 56), cor2=(50, 40, 44), ao=0.0, contorno=0)
    linhas(t, lambda d: ([d.line((1274 + k * 18, 1022, 1274 + k * 18, 1096), fill=(210, 206, 200, 150), width=1) for k in range(9)]
                         + [d.line((1274, 1022 + k * 12, 1420, 1022 + k * 12), fill=(210, 206, 200, 150), width=1) for k in range(6)]))
    pintar(t, R((1130, 940, 1200, 990)), (244, 244, 240), ao=0.2, contorno=3)                                                       # tabela de basquete
    linhas(t, lambda d: d.ellipse((1148, 984, 1184, 996), outline=(240, 110, 40, 255), width=4))
    pintar(t, R((1010, 1096, W + 40, PA_PISO)), (50, 112, 94) if not noite else (30, 62, 56), tex="reboco", seed=19, ao=0.0, contorno=0, var=0.18, gasto=0.6)   # muro
    linhas(t, lambda d: [d.line((x, 1096 - 220, x + 220, 1096), fill=(40, 46, 52, 70), width=2) for x in range(1000, W + 220, 16)]
           + [d.line((x, 1096 - 220, x - 220, 1096), fill=(40, 46, 52, 70), width=2) for x in range(1000, W + 440, 16)]
           + [d.line((1010, 886, W + 40, 886), fill=(70, 74, 84, 255), width=6), d.line((1010, 1094, W + 40, 1094), fill=(70, 74, 84, 255), width=6)])
    linhas(t, lambda d: [d.line((x, 884, x, 1096), fill=(72, 76, 86, 255), width=8) for x in range(1020, W + 40, 150)])
    # --- árvore de calçada (ipê/oiti) na frente do prédio, à esquerda do poste, e o canteiro com arbustos e capim
    pintar(t, R((1248, 1040, 1274, 1200), 4), (70, 52, 42), tex="madeira_v", seed=21, ao=0.2, contorno=3)
    copa(t, 1262, 960, 110, 70, ((30, 70, 56), (40, 88, 62), (24, 54, 50), (60, 100, 66)) if not noite else ((12, 28, 26), (16, 36, 30), (10, 22, 22)), (200, 220, 255), 14)
    pintar(t, R((0, PA_PISO - 6, 1010, PA_PISO + 70)), (74, 54, 40), tex="reboco", seed=22, ao=0.0, contorno=0, var=0.2, gasto=0.6)
    for k, (cx_, al) in enumerate(((120, 120), (540, 100), (860, 130), (450, 70))):
        cor = ((32, 78, 52), (46, 104, 62), (24, 62, 50), (70, 118, 66)) if not noite else ((12, 30, 22), (16, 40, 26), (10, 24, 22), (22, 44, 28))
        arbusto(t, cx_, PA_PISO + 52, al, 80 + k, cor, flor=(214, 60, 70) if k in (0, 2) else None)
    capim(t, 0, 1010, PA_PISO + 68, 70, 90, ((48, 110, 60), (82, 130, 66), (36, 84, 56), (110, 140, 70)) if not noite else ((16, 42, 28), (24, 54, 32), (12, 32, 26)), 220)
    # meio-fio pintado de branco e azul, em pedaços
    pintar(t, R((0, PA_PISO + 66, 1010, PA_PISO + 88)), (206, 204, 196), tex="reboco", seed=23, ao=0.2, contorno=2, var=0.12, gasto=0.7)
    linhas(t, lambda d: [d.rectangle((x, PA_PISO + 67, x + 60, PA_PISO + 87), fill=(46, 74, 150, 200)) for x in range(10, 1010, 120)])
    # --- chão do pátio: cimento queimado em perspectiva, juntas, faixas e amarelinha pintadas, poças, folhas, rachaduras, manchas
    pintar(t, R((0, PA_PISO + 88, W, H)), (156, 152, 150) if not noite else (88, 90, 104), cor2=(106, 106, 118) if not noite else (52, 54, 72), tex="reboco", seed=24,
           escala=0.5, grad=(1.05, 0.9), ao=0.0, contorno=0, var=0.2, gasto=0.7)

    def juntas(d):
        for k in range(-14, 15):
            xe = vx + k * 250
            d.line((vx + (xe - vx) * (PA_PISO + 88 - vy) / (H + 120 - vy), PA_PISO + 88, xe, H + 120), fill=(76, 76, 84, 140), width=3)
        for y in (1230, 1290, 1360, 1450, 1580, 1760, 2020, 2300):
            d.line((0, y, W, y), fill=(76, 76, 84, 100), width=2)
    linhas(t, juntas)
    fy = lambda xl, y, y0=1900: (vx + (xl - vx) * (y - vy) / (y0 - vy), y)          # x de uma "faixa" medida em y0, projetado em y
    linhas(t, lambda d: [d.polygon([fy(-400, 1430) , fy(2200, 1430), fy(2200, 1446), fy(-400, 1446)], fill=(236, 200, 60, 200)),
                         d.polygon([fy(300, 1500), fy(330, 1500), fy(120, 2304), fy(60, 2304)], fill=(236, 236, 230, 120))])
    ys = (1930, 1850, 1780, 1720, 1668, 1623, 1585, 1552)
    cores_a = ((70, 140, 220), (240, 200, 50), (220, 70, 60), (70, 140, 220), (240, 200, 50), (220, 70, 60), (70, 140, 220))
    for k in range(7):
        ya, yb = ys[k], ys[k + 1]
        xa, xb = (1010, 1230)
        c = tuple(int(v) for v in cores_a[k])
        pintar(t, P([fy(xa, yb, 1930), fy(xb, yb, 1930), fy(xb, ya, 1930), fy(xa, ya, 1930)]), c, tex="reboco", seed=100 + k, ao=0.0, contorno=0, var=0.2, gasto=0.8)
        linhas(t, lambda d, k=k, ya=ya, yb=yb: (d.polygon([fy(1010, yb, 1930), fy(1230, yb, 1930), fy(1230, ya, 1930), fy(1010, ya, 1930)], outline=(240, 238, 230, 190), width=4),
                                                 d.text((fy(1120, (ya + yb) / 2, 1930)[0], (ya + yb) / 2), str(k + 1), font=font("Black", int(34 - k * 2.6)),
                                                        fill=(250, 248, 240, 150), anchor="mm")))
    for (cx_, cy_, rx, ry) in ((280, 1700, 110, 30), (860, 1560, 90, 26), (1160, 2150, 140, 34), (540, 2220, 160, 38)):
        sombra(t, E((cx_ - rx, cy_ - ry, cx_ + rx, cy_ + ry)), 0, 0, 22, 0.3)                                                      # manchas de óleo/sujeira
    rachaduras(t, (0, 1300, W, 2250), n=16, seed=3, alpha=130)
    rl = np.random.default_rng(11)
    cols_f = ((126, 86, 46), (160, 112, 52), (92, 70, 40), (176, 120, 40))
    linhas(t, lambda d: [d.ellipse((x, y, x + r, y + r * 0.5), fill=cols_f[k % 4] + (225,)) for k, (x, y, r) in enumerate(
        zip(rl.uniform(0, W, 170), rl.uniform(1250, 2280, 170), rl.uniform(7, 20, 170)))])
    poca(t, (160, 1380, 520, 1450), (255, 200, 130) if lit else (110, 130, 200), 0.5)
    poca(t, (930, 1350, 1250, 1410), (255, 200, 130) if lit else (110, 130, 200), 0.5)
    poca(t, (620, 2130, 1000, 2250), (180, 190, 240), 0.4)
    # bueiro, bebedouro de canto, bancos de concreto, lixeira
    pintar(t, R((1040, 1290, 1130, 1318)), (50, 50, 58), tex="metal", ao=0.2, contorno=3)
    linhas(t, lambda d: [d.line((1046 + k * 12, 1292, 1046 + k * 12, 1316), fill=(120, 120, 130, 255), width=3) for k in range(7)])
    pintar(t, P([(80, 1340), (330, 1340), (340, 1368), (70, 1368)]), (170, 164, 156), tex="reboco", seed=25, ao=0.2, contorno=3, var=0.15, gasto=0.6)      # banco
    pintar(t, R((90, 1368, 120, 1420)), (136, 132, 126), tex="reboco", ao=0.3, contorno=2)
    pintar(t, R((290, 1368, 320, 1420)), (136, 132, 126), tex="reboco", ao=0.3, contorno=2)
    pintar(t, R((90, 1290, 330, 1342), 6), (64, 120, 170), tex="tecido", seed=26, ao=0.3, contorno=3, var=0.2)                # mochila esquecida no banco
    pintar(t, R((780, 1236, 836, 1320), 8), (60, 64, 70), tex="metal", seed=27, ao=0.3, contorno=3, gasto=0.5)               # lixeira
    pintar(t, R((774, 1228, 842, 1244), 6), (90, 96, 104), tex="metal", ao=0.2, contorno=2)
    sombra(t, R((60, 1360, 360, 1420)), 8, 18, 14, 0.4)
    # --- postes de sódio (acesos no fim da tarde) e as outras luzes coloridas
    lamp = [poste(t, x, pe, topo, 1 if i == 0 else -1, lit, 200 + i * 5) for i, (x, pe, topo) in enumerate(PA_POSTES)]
    if lit:
        luz(t, 1200, 1000, 300, (255, 160, 80), 0.35, ry=150)                          # sódio da quadra
        for x0 in (30, 290, 680):
            luz(t, x0 + 56, 1000, 140, (255, 200, 120), 0.25, ry=60)
            luz(t, x0 + 56, 1240, 220, (255, 190, 110), 0.14, ry=70)
        luz(t, (pa[0] + pa[2]) / 2, 1240, 260, (255, 210, 140), 0.32, ry=100)         # luz do corredor escorrendo pela porta
        luz(t, 500, 1126, 220, (60, 255, 140), 0.16, ry=60)                            # verde do SAÍDA
        luz(t, 500, 870, 150, (40, 255, 120), 0.25)
    else:
        luz(t, 500, 870, 110, (40, 255, 120), 0.25)
        luz(t, (pa[0] + pa[2]) / 2, 1240, 180, (255, 210, 140), 0.12, ry=70)
    luz(t, 1180, 900, 500, (110, 140, 240), 0.18 if not noite else 0.3, ry=700)       # luar azul
    luz(t, 700, 1220, 800, (110, 130, 230), 0.12 if not noite else 0.22, ry=260)
    if not noite:
        luz(t, 520, 900, 900, (255, 140, 90), 0.3, ry=150)                             # o último laranja do dia
    neblina(t, 1150, 1330, cor=(110, 120, 170) if not noite else (60, 70, 120), k=0.18, seed=60)
    escurecer(t, 0.9 if not noite else 0.78, (0.94, 0.96, 1.08))
    grade(t)
    bloom(t, 205, 30, 0.42)
    vinheta(t, 0.3)
    grao(t, 4, 121)
    t.salvar(os.path.join(OUT, nome + "_fundo.png"))
    print("ok", nome + "_fundo")

    # --- primeiro plano (enquadramento natural): a grade azul do pátio à esquerda e o capim alto embaixo, escuros e desfocados
    t3 = Tela(W, H, (0, 0, 0))
    ms = []
    for k in range(7):
        x = -320 + k * 60
        ms.append(R((x, 560, x + 18, 2304), 6))
        pintar(t3, ms[-1], (40, 70, 130), tex="metal", seed=300 + k, lado=-0.6, ao=0.2, contorno=3, gasto=0.7, var=0.12)
    for y in (700, 1500):
        ms.append(R((-320, y, 110, y + 24), 6))
        pintar(t3, ms[-1], (36, 62, 120), tex="metal", seed=320, ao=0.2, contorno=3, gasto=0.7)
    ms.append(R((-30, 640, 6, 2304), 6))
    pintar(t3, ms[-1], (44, 76, 136), tex="metal", seed=330, lado=-0.6, ao=0.2, contorno=3, gasto=0.8)
    mc = Image.new("L", (W, H), 0)
    capim(t3, 60, 1500, 2310, 330, 310, ((22, 50, 36), (30, 66, 40), (14, 34, 28), (46, 78, 46)), 260, 5, mask=mc)
    capim(t3, 1100, 1560, 2310, 560, 311, ((20, 46, 34), (28, 60, 38), (14, 32, 26)), 90, 6, mask=mc)
    ms.append(mc)
    escurecer(t3, 0.5 if not noite else 0.36, (0.86, 0.92, 1.12))
    luz(t3, 20, 1000, 120, (255, 180, 110), 0.1, ry=600)
    grade(t3)
    _sprite(t3, ms, nome + "_frente", blur=9)


# ================================================================== o ramo que balança no alto (animado pelo visual.py)
def ramo():
    """galho carregado de folhas pendurado no canto de cima, à direita, escuro, com o luar na borda (camada solta, desfocada)"""
    t = Tela(W, H, (0, 0, 0))
    rng = np.random.default_rng(7)
    ms = []
    gal = P([(1296, 0), (1296, 56), (1040, 120), (860, 190), (850, 170), (1040, 90), (1296, -20)])
    ms.append(gal)
    pintar(t, gal, (30, 26, 30), tex="madeira", seed=1, ao=0.2, contorno=2)
    for k in range(34):
        x = rng.uniform(850, 1200)
        y = 110 + (1200 - x) * 0.2 + rng.uniform(-20, 20)
        L = rng.uniform(80, 150)
        a = rng.uniform(-0.5, 0.5)
        tx, ty = x + math.sin(a) * L, y + math.cos(a) * L
        nx, ny = math.cos(a) * 16, -math.sin(a) * 16
        m = P([(x, y), ((x + tx) / 2 + nx, (y + ty) / 2 + ny), (tx, ty), ((x + tx) / 2 - nx, (y + ty) / 2 - ny)])
        ms.append(m)
        pintar(t, m, (24 + k % 4 * 6, 50 + k % 5 * 6, 40), tex="reboco", seed=k, ao=0.2, contorno=2, var=0.2)
    escurecer(t, 0.55, (0.86, 0.92, 1.1))
    luz(t, 1000, 150, 200, (150, 170, 255), 0.12)
    grade(t)
    _sprite(t, ms, "patio_ramo", blur=4)


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do teto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
_CHAO = ((0, 1.8), (1180, 1.8), (2010, 1.0), (2304, 0.9))
C25 = dict(patio=dict(fundo="patio_fundo", chao=_CHAO, sprites=(("patio_frente", 0.62, 0),), desfoque=8),
           noite=dict(fundo="noite_fundo", chao=_CHAO, sprites=(("noite_frente", 0.62, 0),), desfoque=8))
TODOS = dict(patio25=lambda: patio25(False), noite25=lambda: patio25(True), ramo=ramo)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
