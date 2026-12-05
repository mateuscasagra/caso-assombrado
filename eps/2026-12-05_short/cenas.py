# -*- coding: utf-8 -*-
"""Cenários do Short "Seu motorista chegou" (2026-12-05), desenhados 100% em código e em CAMADAS para o motor 2.5D
(nada de Figma ou imagem de IA). Formato: Short (plano dos bonecos 1296x2304, fundo 1536 de largura).
Acabamento da regra 46: textura e variação de cor em tudo, várias luzes coloridas (sódio laranja, painel verde-azulado,
neon rosa/roxo da festa, luar azul, LED vermelho), grade de cor, bloom, neblina, gotas no vidro, árvores em camadas com luar.

Cenários (C25 no fim do arquivo):
  carro   interior do carro preto visto do banco de trás: para-brisa molhado com a rua de noite, painel com a luz
          verde-azulada, relógio 03:17, retrovisor (o desenho do reflexo e do terço fica no visual.py), bancos da frente
          (camada carro25_bancos, do plano do motorista) e o cinto/coluna desfocados na frente.
  banco   o banco de trás visto da frente: vidro traseiro, a porta da direita em perspectiva com a JANELA vazada
          (sprite banco25_porta: o que se vê lá fora é desenhado no visual.py, por trás do vidro), maçaneta e pino da trava.
  calcada a porta da festa de noite: fachada com o portão aceso em rosa/roxo, varal de lâmpadas, gente na calçada, poste
          de sódio, árvores em camadas com a lua, rua molhada com poças, o lugar do carro preto no meio-fio.
Extras (PNG soltos, usados pelos desenhos do visual.py): fora25 (a festa vista pela janela), calcada_pip (para a janelinha
da ligação), carro_preto (o carro preto de lado, vidro escuro), ins_retro (fundo do close no retrovisor),
ins_travas (close no pino da trava), ins_banco (o banco onde o celular cai), mobi (o Mobi branco de lado).
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar,
                       poca, sombra, vinheta)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
RAIZ = next(p for p in (HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE)))
            if os.path.exists(os.path.join(p, "brand", "fonts", "Poppins-Bold.ttf")) and os.path.exists(os.path.join(p, "automacao", "canal.py")))
FONTS = os.path.join(RAIZ, "brand", "fonts")
os.makedirs(OUT, exist_ok=True)
CURTO = config_ep.FORMATO == "short"
if not CURTO:
    raise SystemExit("este episódio é um Short: os cenários são verticais (config_ep.FORMATO = 'short')")
WW, H = 1296, 2304          # plano dos bonecos
W = 1536                    # fundo mais largo (a câmera anda)
LINE = (22, 16, 14)

# ------------------------------------------------------------------ pontos usados pelo visual.py
# carro (do banco de trás)
CA_VIDRO = [(240, 360), (1160, 360), (1280, 930), (120, 930)]        # para-brisa
CA_LAT_E = [(-20, 300), (190, 345), (70, 950), (-20, 965)]           # vidro lateral da frente, esquerda
CA_LAT_D = [(1210, 345), (1560, 300), (1560, 965), (1330, 950)]      # vidro lateral da frente, direita
CA_RETRO = (548, 384, 852, 476)      # vidro do retrovisor (caixa)
CA_HASTE = (700, 360)                # onde o retrovisor prende no teto
CA_VOLANTE = (365, 1165, 205)        # centro e raio do volante (plano do motorista)
CA_MOT = (365, 1252, 480)            # motorista: x, pés (y), altura — só cabeça e ombros aparecem acima do banco
CA_BANCO_TOPO = 1105                 # topo do encosto do banco do motorista
CA_ENCOSTO = (170, 560)              # x do encosto do motorista
# banco de trás (visto da frente)
BA_JANELA = [(960, 400), (1296, 300), (1296, 1060), (960, 930)]     # janela da porta da direita (vazada no sprite)
BA_TRASEIRO = [(200, 330), (860, 330), (910, 740), (150, 740)]       # vidro traseiro
BA_MACANETA = (1215, 1215)           # maçaneta da porta
BA_PINO = (1150, 958)                # pino da trava, no peitoril
BA_ASSENTO = 1600                    # quadril de quem está sentado no banco de trás
# calçada da festa
CL_PORTAO = (380, 820, 820, 1380)    # portão aceso
CL_GUIA = 1660                       # meio-fio
CL_CARRO_PRETO = (40, 1450, 640, 1900)   # onde o carro preto fica parado (meio-fio, à esquerda)
CL_MOBI = (690, 1560, 1250, 1880)    # o Mobi branco (caixa, rodas no chão em y=1880)


def font(n, s):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{n}.ttf"), int(s))


def R(box, raio=0, w=None, h=None):
    return mask_rect(w or W, h or H, box, raio)


def P(pts, w=None, h=None):
    return mask_poly(w or W, h or H, pts)


def E(box, w=None, h=None):
    return mask_ellipse(w or W, h or H, box)


def _sprite(t, masks, nome, blur=0, alpha=None):
    """salva o que foi pintado na Tela 't' dentro das máscaras como PNG transparente (recortado) + a posição do recorte.
    alpha (array 0..1, opcional) multiplica a transparência (vidro com gotas)"""
    m = np.zeros((t.H, t.W), np.float32)
    for mk in masks:
        m = np.maximum(m, np.asarray(mk, np.float32))
    if alpha is not None:
        m = np.maximum(m, alpha * 255)
    im = Image.fromarray(np.clip(t.a, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(Image.fromarray(np.clip(m, 0, 255).astype(np.uint8)))
    if blur:
        im = im.convert("RGBa").filter(ImageFilter.GaussianBlur(blur)).convert("RGBA")
    bb = im.getchannel("A").getbbox()
    im.crop(bb).save(os.path.join(OUT, nome + ".png"))
    with open(os.path.join(OUT, nome + ".txt"), "w") as f:
        f.write(f"{bb[0]} {bb[1]}")
    print("ok", nome)


class Camada:
    """objeto do plano dos bonecos (1296x2304): pinta numa Tela e guarda a máscara -> PNG do tamanho do plano"""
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


def _compoe(t, outra, mask, blur=0):
    """cola a Tela 'outra' dentro da máscara (com desfoque opcional da 'outra')"""
    a = outra.a
    if blur:
        a = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), np.float32)
    m = (np.asarray(mask, np.float32) / 255)[..., None]
    t.a = t.a * (1 - m) + a * m


def _gotas(t, mask, n, seed, tam=(3, 11), forca=1.0):
    """gotas de chuva no vidro: miolo que refrata (um pouco mais claro embaixo), borda escura, brilhinho em cima"""
    rng = np.random.default_rng(seed)
    mm = np.asarray(mask) > 0
    ys, xs = np.nonzero(mm)
    if not len(xs):
        return
    idx = rng.integers(0, len(xs), n)

    def des(d):
        for i in idx:
            x, y = float(xs[i]), float(ys[i])
            r = rng.uniform(*tam)
            ry = r * rng.uniform(1.0, 1.35)
            d.ellipse((x - r, y - ry, x + r, y + ry), fill=(150, 160, 180, int(60 * forca)), outline=(10, 12, 18, int(120 * forca)))
            d.chord((x - r * 0.8, y - ry * 0.1, x + r * 0.8, y + ry * 0.85), 0, 180, fill=(230, 220, 210, int(70 * forca)))
            d.ellipse((x - r * 0.45, y - ry * 0.7, x - r * 0.05, y - ry * 0.3), fill=(255, 255, 255, int(150 * forca)))
            if rng.random() < 0.12:                                 # escorrido
                d.line((x, y + ry, x + rng.uniform(-4, 4), y + ry + rng.uniform(20, 70)), fill=(170, 180, 200, int(50 * forca)), width=max(2, int(r * 0.6)))
    lay = Image.new("RGBA", (t.W, t.H), (0, 0, 0, 0))
    des(ImageDraw.Draw(lay))
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(mask))))
    l = np.asarray(lay, np.float32)
    al = l[..., 3:4] / 255
    t.a = t.a * (1 - al) + l[..., :3] * al


def _rua_noite(w, h, vp, seed=0, rosa=False):
    """a rua de noite vista por um vidro (Tela w x h): céu com halo de sódio, prédios com janelas acesas, postes laranja
    em fila até o ponto de fuga, asfalto molhado com reflexos, lanternas vermelhas de um carro lá na frente, semáforo"""
    rng = np.random.default_rng(seed)
    t = Tela(w, h, (12, 12, 22))
    vx, vy = vp
    pintar(t, mask_rect(w, h, (0, 0, w, vy)), (10, 12, 28), cor2=(74, 48, 44), ao=0, contorno=0, var=0.08, seed=seed)
    # prédios
    x = -40
    while x < w:
        bw = rng.uniform(70, 170)
        bh = rng.uniform(80, 320) * (0.6 + 0.8 * abs(x + bw / 2 - vx) / w)
        cor = tuple(int(c) for c in rng.uniform(14, 30, 3))
        pintar(t, mask_rect(w, h, (x, vy - bh, x + bw, vy + 4)), cor, tex="reboco", seed=seed + int(x), ao=0.1, contorno=0, var=0.15)

        def jan(d, x=x, bw=bw, bh=bh):
            for jy in np.arange(vy - bh + 14, vy - 10, 26):
                for jx in np.arange(x + 10, x + bw - 14, 24):
                    if rng.random() < 0.3:
                        c = (255, 196, 110) if rng.random() < 0.7 else (150, 200, 255)
                        d.rectangle((jx, jy, jx + 10, jy + 12), fill=c + (int(rng.uniform(120, 230)),))
        linhas(t, jan)
        x += bw + rng.uniform(-10, 20)
    # asfalto molhado
    pintar(t, mask_poly(w, h, [(vx - 20, vy), (vx + 20, vy), (w + 600, h), (-600, h)]), (30, 30, 38), cor2=(50, 46, 52),
           tex="reboco", seed=seed + 5, escala=0.5, ao=0, contorno=0, var=0.2)
    pintar(t, mask_poly(w, h, [(-600, vy + 2), (vx - 20, vy), (-600, h)]), (34, 32, 36), cor2=(54, 50, 50), tex="reboco",
           seed=seed + 6, ao=0, contorno=0, var=0.2)
    pintar(t, mask_poly(w, h, [(w + 600, vy + 2), (vx + 20, vy), (w + 600, h)]), (34, 32, 36), cor2=(54, 50, 50), tex="reboco",
           seed=seed + 7, ao=0, contorno=0, var=0.2)
    linhas(t, lambda d: [d.line((vx + (k * 0.04) * (0) , vy + (h - vy) * f0, vx, vy + (h - vy) * (f0 + 0.04)), fill=(220, 200, 120, 170), width=int(2 + 10 * f0))
                         for k, f0 in enumerate((0.05, 0.14, 0.28, 0.5, 0.8))])
    # postes dos dois lados, cada vez menores até o ponto de fuga
    for lado in (-1, 1):
        for k in range(7):
            f = 0.12 + k ** 1.6 * 0.09
            px = vx + lado * (w * 0.75) / (1 + f * 3.2)
            base = vy + (h - vy) * 0.45 / (1 + f * 3.2)
            alt = 360 / (1 + f * 3.2)
            linhas(t, lambda d, px=px, base=base, alt=alt: [d.line((px, base, px, base - alt), fill=(16, 16, 20, 255), width=max(2, int(alt / 40))),
                                                          d.line((px, base - alt, px - lado * alt * 0.22, base - alt), fill=(16, 16, 20, 255), width=max(2, int(alt / 50)))])
            lx, ly = px - lado * alt * 0.22, base - alt
            luz(t, lx, ly, alt * 0.16, (255, 170, 70), 1.4)
            luz(t, lx, ly + alt * 0.4, alt * 0.5, (255, 150, 60), 0.25)
            luz(t, lx, vy + (h - vy) * 0.5 / (1 + f * 2), alt * 0.06, (255, 160, 70), 0.5, ry=alt * 0.7)   # reflexo no asfalto
    if rosa:
        luz(t, vx - w * 0.3, vy - 40, 160, (255, 80, 200), 0.4)
    # carro lá na frente: lanternas vermelhas + reflexo
    for dx in (-26, 26):
        luz(t, vx + dx, vy + 30, 10, (255, 40, 30), 1.6)
        luz(t, vx + dx, vy + 70, 6, (255, 40, 30), 0.5, ry=40)
    luz(t, vx + 120, vy - 60, 9, (255, 40, 40), 1.4)            # semáforo
    luz(t, vx + 120, vy - 60, 40, (255, 40, 40), 0.3)
    neblina(t, vy - 60, vy + 60, cor=(120, 90, 80), k=0.3, seed=seed + 9)
    return t


# ================================================================== INTERIOR DO CARRO PRETO, DO BANCO DE TRÁS
def carro25():
    t = Tela(W, H, (14, 14, 16))
    # lá fora pelo para-brisa e pelos vidros da frente (desfocado pela chuva)
    fora = _rua_noite(W, H, (700, 640), seed=3)
    mv = P(CA_VIDRO)
    _compoe(t, fora, mv, blur=4)
    for poly, s_ in ((CA_LAT_E, 4), (CA_LAT_D, 5)):
        lat = Tela(W, H, (20, 18, 24))
        pintar(lat, P(poly), (24, 22, 30), cor2=(60, 40, 34), ao=0, contorno=0, var=0.2, seed=s_)
        luz(lat, sum(p[0] for p in poly) / 4, 560, 150, (255, 150, 60), 0.5, ry=300)
        _compoe(t, lat, P(poly), blur=6)
    # o vidro: escurecido em cima (faixa fumê), reflexo do painel verde-azulado embaixo, gotas
    pintar(t, P([(240, 360), (1160, 360), (1172, 418), (228, 418)]), (20, 30, 40), ao=0, contorno=0, var=0.1)
    for poly, n in ((CA_VIDRO, 520), (CA_LAT_E, 120), (CA_LAT_D, 140)):
        _gotas(t, P(poly), n, seed=n)
    luz(t, 700, 900, 260, (60, 200, 180), 0.25, ry=60)
    # teto (forro de tecido escuro), luz de cortesia apagada, alças
    pintar(t, P([(-60, -10), (W + 60, -10), (W + 60, 300), (1160, 360), (240, 360), (-60, 300)]), (46, 44, 50), cor2=(30, 30, 34),
           tex="tecido", seed=11, ao=0, contorno=0, var=0.12, gasto=0.2)
    pintar(t, R((620, 150, 780, 230), 26), (60, 60, 66), tex="metal", ao=0.3, contorno=3)
    pintar(t, R((650, 168, 750, 212), 14), (120, 118, 110), ao=0.2, contorno=2)
    for x0 in (60, 1290):
        pintar(t, R((x0, 250, x0 + 170, 290), 18), (34, 34, 38), tex="metal", ao=0.2, contorno=3)
    # colunas A (grossas, escuras) e o friso de borracha
    for poly in ([(190, 345), (240, 360), (120, 930), (70, 950)], [(1160, 360), (1210, 345), (1330, 950), (1280, 930)]):
        pintar(t, P(poly), (36, 36, 40), cor2=(22, 22, 26), tex="tecido", seed=13, ao=0.2, contorno=3, var=0.12)
    linhas(t, lambda d: d.line(CA_VIDRO + [CA_VIDRO[0]], fill=(8, 8, 10, 255), width=8))
    # limpadores de para-brisa parados embaixo
    linhas(t, lambda d: [d.line((300, 915, 640, 880), fill=(10, 10, 12, 255), width=10), d.line((760, 915, 1110, 878), fill=(10, 10, 12, 255), width=10)])
    # painel: plástico preto com textura, curva por cima, saídas de ar, quadro de instrumentos e a central multimídia
    painel = [(-40, 935), (300, 905), (700, 895), (1100, 905), (W + 40, 935), (W + 40, 1300), (-40, 1300)]
    pintar(t, P(painel), (34, 34, 38), cor2=(18, 18, 22), tex="reboco", seed=21, escala=0.3, ao=0.2, contorno=3, var=0.12, gasto=0.15)
    linhas(t, lambda d: d.line((-40, 1010, W + 40, 1010), fill=(52, 52, 58, 200), width=3))
    pintar(t, P([(210, 960), (520, 960), (500, 1100), (230, 1100)]), (16, 16, 18), ao=0.3, contorno=3)          # quadro (atrás do volante)
    for gx in (300, 430):
        pintar(t, E((gx - 48, 990, gx + 48, 1086)), (8, 30, 34), ao=0.1, contorno=2)
        linhas(t, lambda d, gx=gx: [d.arc((gx - 40, 998, gx + 40, 1078), 140, 400, fill=(70, 230, 210, 230), width=4),
                                    d.line((gx, 1038, gx - 26, 1020), fill=(255, 90, 60, 255), width=4)])
    pintar(t, R((588, 1000, 812, 1124), 10), (10, 12, 14), ao=0.2, contorno=3)                                     # central
    pintar(t, R((598, 1010, 802, 1114), 6), (20, 70, 66), cor2=(10, 40, 46), ao=0.1, contorno=0, var=0.1)
    linhas(t, lambda d: [d.line((610, 1100, 680, 1050, 740, 1060, 790, 1020), fill=(90, 240, 200, 200), width=5),
                         d.text((700, 1036), "03:17", font=font("Bold", 30), fill=(170, 255, 236, 255), anchor="mm"),
                         d.ellipse((732, 1052, 746, 1066), fill=(255, 255, 255, 220))])
    for k in range(4):                                                                                             # saídas de ar
        x0 = 610 + k * 48
        pintar(t, R((x0, 1140, x0 + 40, 1186), 6), (14, 14, 16), ao=0.3, contorno=2)
        linhas(t, lambda d, x0=x0: [d.line((x0 + 4, y, x0 + 36, y), fill=(40, 40, 46, 255), width=3) for y in range(1148, 1186, 9)])
    pintar(t, P([(688, 1196), (712, 1196), (726, 1222), (674, 1222)]), (200, 30, 30), ao=0.1, contorno=2)          # pisca-alerta
    pintar(t, R((900, 1060, 1300, 1180), 18), (28, 28, 32), tex="reboco", seed=24, escala=0.3, ao=0.3, contorno=3)  # porta-luvas
    pintar(t, R((-40, 1300, W + 40, H)), (16, 16, 18), cor2=(8, 8, 10), tex="tecido", seed=25, ao=0, contorno=0, var=0.1)
    # luzes: painel verde-azulado, sódio laranja de fora, luar azul no teto, LED vermelho do pisca
    luz(t, 700, 1060, 220, (60, 220, 200), 0.45, ry=120)
    luz(t, 365, 1040, 200, (60, 220, 200), 0.3, ry=90)
    luz(t, 700, 520, 520, (255, 150, 70), 0.12, ry=240)
    luz(t, 80, 600, 260, (255, 150, 70), 0.25, ry=420)
    luz(t, 1400, 600, 260, (255, 150, 70), 0.2, ry=420)
    luz(t, 400, 200, 500, (90, 120, 200), 0.12, ry=200)
    luz(t, 700, 1209, 30, (255, 40, 30), 0.4)
    grade(t)
    bloom(t, 180, 28, 0.6)
    grao(t, 5, 301)
    t.salvar(os.path.join(OUT, "carro25_fundo.png"))
    print("ok carro25_fundo")

    # bancos da frente (plano do motorista): encosto do motorista, do passageiro, console com câmbio e garrafinha
    c = Camada()
    ex0, ex1 = CA_ENCOSTO
    for (x0, x1, topo, hx0, hx1, hy0, hy1, sd) in ((ex0, ex1, CA_BANCO_TOPO, 300, 430, 1008, 1100, 40), (840, 1230, 1115, 975, 1100, 985, 1110, 50)):
        for xr in (hx0 + 25, hx1 - 25):                                                                 # hastes do encosto de cabeça
            pintar(c.t, c.m(R((xr - 6, hy1 - 10, xr + 6, topo + 20), 3, WW)), (150, 150, 156), tex="metal", ao=0.1, contorno=2)
        pintar(c.t, c.m(R((hx0, hy0, hx1, hy1), 30, WW)), (34, 34, 38), cor2=(22, 22, 26), tex="tecido", seed=sd, lado=0.3, ao=0.35, contorno=3, var=0.14)
        enc = R((x0, topo, x1, H + 200), 90, WW)
        pintar(c.t, c.m(enc), (36, 36, 40), cor2=(16, 16, 18), tex="tecido", seed=sd + 1, lado=0.4, ao=0.4, contorno=4, var=0.16, gasto=0.2)
        pintar(c.t, c.m(R((x0 + 40, topo + 380, x1 - 40, topo + 820), 30, WW)), (28, 28, 32), tex="tecido", seed=sd + 2, ao=0.4, contorno=3)   # bolsão
        linhas(c.t, lambda d, x0=x0, x1=x1, topo=topo: [d.line((x0 + 60, topo + 60, x0 + 60, topo + 360), fill=(70, 70, 76, 180), width=3),
                                                       d.line((x1 - 60, topo + 60, x1 - 60, topo + 360), fill=(70, 70, 76, 180), width=3),
                                                       d.line((x0 + 50, topo + 400, x1 - 50, topo + 400), fill=(70, 70, 76, 140), width=2)])
        pintar(c.t, c.m(R((x0 + 70, topo + 360, x1 - 70, topo + 430), 10, WW)), (200, 196, 180), tex="papel", seed=sd + 3, ao=0.3, contorno=2)  # revista no bolsão
    pintar(c.t, c.m(P([(560, 1500), (840, 1500), (880, H), (520, H)], WW)), (24, 24, 28), cor2=(12, 12, 14), tex="tecido", seed=60, ao=0.3, contorno=3, var=0.12)
    pintar(c.t, c.m(R((660, 1380, 740, 1520), 20, WW)), (20, 20, 22), tex="tecido", seed=61, ao=0.3, contorno=3)          # coifa do câmbio
    pintar(c.t, c.m(E((664, 1330, 736, 1400), WW)), (50, 50, 56), tex="metal", ao=0.3, contorno=3)
    pintar(c.t, c.m(R((580, 1640, 820, 2000), 40, WW)), (34, 34, 38), tex="tecido", seed=62, ao=0.35, contorno=3)        # apoio de braço
    pintar(c.t, c.m(R((760, 1560, 806, 1700), 12, WW)), (150, 200, 230), cor2=(90, 140, 180), tex="metal", ao=0.2, contorno=2)   # garrafinha
    pintar(c.t, c.m(R((764, 1540, 802, 1566), 6, WW)), (30, 90, 170), ao=0.1, contorno=2)

    def fim(tt):
        luz(tt, 365, 1100, 260, (60, 220, 200), 0.18, ry=120)
        luz(tt, 1035, 1110, 240, (60, 220, 200), 0.14, ry=120)
        luz(tt, 120, 1500, 200, (255, 150, 70), 0.12, ry=500)
        luz(tt, 700, 1340, 60, (60, 220, 200), 0.25)
        grade(tt)
        grao(tt, 4, 302)
    c.salvar("carro25_bancos", fim)

    # primeiro plano (desfocado): a coluna e o cinto à esquerda, a beira do banco de trás embaixo
    t3 = Tela(W, H, (0, 0, 0))
    col = P([(-80, -20), (90, -20), (40, H + 20), (-80, H + 20)])
    pintar(t3, col, (26, 26, 30), cor2=(14, 14, 16), tex="tecido", seed=70, lado=0.6, ao=0.2, contorno=3, var=0.15)
    cinto = P([(60, -20), (110, -20), (230, H + 20), (170, H + 20)])
    pintar(t3, cinto, (60, 60, 66), tex="tecido", seed=71, ao=0.2, contorno=2, var=0.15)
    pintar(t3, R((110, 1480, 200, 1560), 10), (170, 170, 176), tex="metal", ao=0.2, contorno=2)
    luz(t3, 100, 900, 120, (255, 150, 70), 0.2, ry=500)
    grade(t3)
    _sprite(t3, [col, cinto, R((110, 1480, 200, 1560))], "carro25_frente", blur=10)

    # fundo do close no retrovisor: para-brisa molhado e a rua desfocada atrás do espelho (1080x1920)
    fz = _rua_noite(1080, 1920, (540, 1100), seed=8)
    a = np.asarray(Image.fromarray(np.clip(fz.a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(16)), np.float32)
    fz.a = a * 0.8
    _gotas(fz, Image.new("L", (1080, 1920), 255), 900, 81, tam=(5, 22), forca=1.2)
    pintar(fz, mask_rect(1080, 1920, (0, 0, 1080, 300)), (40, 38, 44), cor2=(26, 26, 30), tex="tecido", seed=82, ao=0, contorno=0, var=0.12)
    luz(fz, 540, 1700, 500, (60, 220, 200), 0.3, ry=260)
    grade(fz)
    grao(fz, 5, 83)
    fz.salvar(os.path.join(OUT, "ins_retro.png"))
    print("ok ins_retro")


# ================================================================== BANCO DE TRÁS VISTO DA FRENTE, COM A PORTA DA DIREITA
def banco25():
    t = Tela(W, H, (14, 14, 16))
    fora = _rua_noite(W, H, (530, 560), seed=12)
    _compoe(t, fora, P(BA_TRASEIRO), blur=6)
    _gotas(t, P(BA_TRASEIRO), 260, 41)
    pintar(t, P([(200, 330), (860, 330), (868, 380), (194, 380)]), (18, 26, 34), ao=0, contorno=0, var=0.1)
    # teto e colunas C
    pintar(t, P([(-60, -10), (W + 60, -10), (W + 60, 260), (960, 400), (860, 330), (200, 330), (-60, 280)]), (44, 42, 48), cor2=(30, 30, 34),
           tex="tecido", seed=12, ao=0, contorno=0, var=0.12, gasto=0.2)
    for poly in ([(-60, 280), (200, 330), (150, 740), (40, 820), (-60, 840)], [(860, 330), (960, 400), (960, 930), (910, 740)]):
        pintar(t, P(poly), (34, 34, 38), cor2=(22, 22, 26), tex="tecido", seed=13, ao=0.2, contorno=3, var=0.12)
    linhas(t, lambda d: d.line(BA_TRASEIRO + [BA_TRASEIRO[0]], fill=(8, 8, 10, 255), width=8))
    linhas(t, lambda d: [d.line((250, 420 + k * 40, 810, 420 + k * 40), fill=(150, 60, 40, 90), width=2) for k in range(8)])   # desembaçador
    # tampão traseiro com caixa de lenço e guarda-chuva
    pintar(t, P([(150, 740), (910, 740), (960, 820), (60, 820)]), (26, 26, 30), tex="tecido", seed=14, ao=0.2, contorno=3, var=0.12)
    pintar(t, R((620, 690, 780, 756), 8), (210, 200, 230), tex="papel", seed=15, ao=0.25, contorno=2)
    pintar(t, R((680, 676, 720, 700), 6), (250, 250, 250), ao=0.1, contorno=1)
    pintar(t, R((250, 720, 520, 748), 12), (30, 60, 110), tex="tecido", seed=16, ao=0.25, contorno=2)
    # encosto do banco de trás (couro sintético preto, gomos costurados) e encostos de cabeça
    for hx0, hx1 in ((110, 270), (420, 600), (740, 900)):
        pintar(t, R((hx0, 690, hx1, 830), 34), (36, 36, 40), cor2=(24, 24, 28), tex="tecido", seed=hx0, ao=0.35, contorno=3, var=0.14)
    pintar(t, R((30, 800, 990, 1580), 60), (38, 38, 42), cor2=(22, 22, 26), tex="tecido", seed=17, lado=0.3, ao=0.4, contorno=4, var=0.16, gasto=0.2)
    linhas(t, lambda d: [d.line((x, 840, x, 1540), fill=(60, 60, 66, 160), width=3) for x in (190, 350, 510, 670, 830)])
    linhas(t, lambda d: [d.line((60, y, 960, y), fill=(60, 60, 66, 120), width=2) for y in (1000, 1240)])
    pintar(t, P([(0, 1540), (1000, 1540), (1060, 1830), (-40, 1830)]), (42, 42, 46), cor2=(26, 26, 30), tex="tecido", seed=18, ao=0.35, contorno=4, var=0.16)
    pintar(t, R((-40, 1830, W + 40, H)), (14, 14, 16), cor2=(8, 8, 10), tex="tecido", seed=19, ao=0, contorno=0, var=0.1)    # assoalho
    linhas(t, lambda d: [d.line((640, 1560, 680, 1700), fill=(130, 130, 136, 200), width=6), d.line((260, 1560, 230, 1680), fill=(130, 130, 136, 200), width=6)])  # fivelas
    # luzes: sódio laranja pelas janelas, painel verde-azulado vindo da frente, luar azul no teto
    luz(t, 530, 560, 380, (255, 150, 60), 0.18, ry=260)
    luz(t, 980, 900, 260, (255, 150, 60), 0.25, ry=420)
    luz(t, 520, 1500, 600, (60, 220, 200), 0.18, ry=420)
    luz(t, 300, 150, 400, (90, 120, 210), 0.15)
    grade(t)
    bloom(t, 180, 28, 0.55)
    grao(t, 5, 311)
    t.salvar(os.path.join(OUT, "banco25_fundo.png"))
    print("ok banco25_fundo")

    # a porta da direita em perspectiva, com a janela VAZADA (por trás dela o visual.py desenha a rua) e gotas no vidro
    t2 = Tela(W, H, (0, 0, 0))
    jan = P(BA_JANELA)
    porta = P([(960, 360), (1296, 250), (W + 40, 200), (W + 40, H + 40), (960, 1760)])
    pintar(t2, porta, (32, 32, 36), cor2=(18, 18, 22), tex="reboco", seed=30, escala=0.3, lado=0.4, ao=0.3, contorno=3, var=0.15, gasto=0.2)
    pintar(t2, P([(960, 930), (1296, 1060), (W + 40, 1130), (W + 40, 1260), (1296, 1170), (960, 1010)]), (40, 40, 46),
           tex="reboco", seed=31, escala=0.3, ao=0.3, contorno=3, var=0.12)                                               # peitoril
    pintar(t2, P([(980, 1300), (W + 40, 1420), (W + 40, 1560), (980, 1400)]), (46, 46, 52), tex="tecido", seed=32, ao=0.35, contorno=3, var=0.14)  # apoio de braço
    pintar(t2, P([(1000, 1560), (W + 40, 1700), (W + 40, 2100), (1000, 1800)]), (26, 26, 30), tex="tecido", seed=33, ao=0.35, contorno=3)   # bolsão
    mx, my = BA_MACANETA
    pintar(t2, E((mx - 70, my - 40, mx + 70, my + 40)), (14, 14, 16), ao=0.4, contorno=3)                                    # concha
    pintar(t2, R((mx - 46, my - 14, mx + 46, my + 12), 10), (176, 176, 184), tex="metal", ao=0.2, contorno=3)                 # alavanca cromada
    px, py = BA_PINO
    pintar(t2, R((px - 12, py - 8, px + 12, py + 6), 5), (10, 10, 12), ao=0.1, contorno=2)                                    # furo do pino (o pino é animado)
    linhas(t2, lambda d: [d.ellipse((1060 + k * 22, 1880 + k * 5, 1076 + k * 22, 1896 + k * 5), fill=(60, 60, 66, 200)) for k in range(8)])  # alto-falante
    # coluna B e porta da frente (perto da câmera, à direita)
    pintar(t2, P([(1296, 250), (1380, 230), (1380, 1180), (1296, 1170)]), (30, 30, 34), tex="tecido", seed=34, ao=0.3, contorno=3)
    # vidro: tom fumê leve + gotas (transparência parcial) + friso
    vidro = Tela(W, H, (0, 0, 0))
    _gotas(vidro, jan, 260, 35, tam=(4, 14), forca=1.0)
    va = np.zeros((H, W), np.float32)
    jm = np.asarray(jan, np.float32) / 255
    g = vidro.a.mean(axis=2)
    va = np.clip(g / 140, 0, 0.75) * jm + 0.06 * jm
    t2.a = t2.a * (1 - jm[..., None]) + (vidro.a + np.array([10, 16, 24], np.float32)) * jm[..., None]
    linhas(t2, lambda d: d.line(BA_JANELA + [BA_JANELA[0]], fill=(8, 8, 10, 255), width=10))
    luz(t2, 1130, 1000, 200, (255, 150, 60), 0.2, ry=200)
    luz(t2, 1100, 1500, 300, (60, 220, 200), 0.12, ry=300)
    grade(t2)
    grao(t2, 4, 312)
    opaco = Image.fromarray(np.clip(np.asarray(porta, np.float32) - np.asarray(jan, np.float32), 0, 255).astype(np.uint8))
    moldura = Image.new("L", (W, H), 0)
    ImageDraw.Draw(moldura).line(BA_JANELA + [BA_JANELA[0]], fill=255, width=10)
    _sprite(t2, [opaco, moldura], "banco25_porta", alpha=va)

    # primeiro plano (desfocado): o alto dos bancos da frente nos cantos de baixo
    t3 = Tela(W, H, (0, 0, 0))
    ms = [R((-120, 1960, 420, H + 300), 150), R((920, 1990, 1460, H + 300), 150)]
    for k, m in enumerate(ms):
        pintar(t3, m, (30, 30, 34), cor2=(14, 14, 16), tex="tecido", seed=40 + k, lado=0.4, ao=0.35, contorno=3, var=0.15)
    luz(t3, 700, 2100, 400, (60, 220, 200), 0.15, ry=200)
    grade(t3)
    _sprite(t3, ms, "banco25_frente", blur=12)

    # close do pino da trava (1080x1920): peitoril de perto, o vidro com a rua passando, o furo do pino
    tz = Tela(1080, 1920, (14, 14, 16))
    fz = _rua_noite(1080, 1920, (500, 700), seed=21)
    _compoe(tz, fz, mask_rect(1080, 1920, (0, 0, 1080, 1050)), blur=14)
    _gotas(tz, mask_rect(1080, 1920, (0, 0, 1080, 1050)), 300, 22, tam=(8, 26))
    pintar(tz, mask_poly(1080, 1920, [(0, 1050), (1080, 1000), (1080, 1300), (0, 1380)]), (44, 44, 50), cor2=(30, 30, 34),
           tex="reboco", seed=23, escala=0.5, ao=0.3, contorno=4, var=0.15, gasto=0.2)
    pintar(tz, mask_rect(1080, 1920, (0, 1300, 1080, 1920)), (30, 30, 34), cor2=(16, 16, 18), tex="tecido", seed=24, ao=0.2, contorno=0, var=0.15)
    pintar(tz, mask_ellipse(1080, 1920, (440, 1130, 640, 1220)), (8, 8, 10), ao=0.2, contorno=3)
    linhas(tz, lambda d: d.line((0, 1050, 1080, 1000), fill=(8, 8, 10, 255), width=14))
    luz(tz, 540, 1100, 300, (255, 150, 60), 0.3, ry=200)
    luz(tz, 300, 1700, 400, (60, 220, 200), 0.18)
    grade(tz)
    grao(tz, 5, 25)
    tz.salvar(os.path.join(OUT, "ins_travas.png"))
    print("ok ins_travas")

    # o banco de perto (onde o celular cai): couro com costura, a fivela do cinto (1080x1920)
    tb = Tela(1080, 1920, (20, 20, 24))
    pintar(tb, mask_rect(1080, 1920, (-40, -40, 1120, 1960)), (40, 40, 44), cor2=(24, 24, 28), tex="tecido", seed=51, escala=2.0, ao=0, contorno=0, var=0.2, gasto=0.25)
    linhas(tb, lambda d: [d.line((x, -10, x + 80, 1930), fill=(70, 70, 76, 170), width=4) for x in (120, 940)]
           + [d.line((-10, y, 1090, y - 60), fill=(70, 70, 76, 120), width=3) for y in (520, 1500)])
    pintar(tb, mask_rect(1080, 1920, (820, 1560, 980, 1700), 20), (150, 150, 156), tex="metal", ao=0.2, contorno=3)
    pintar(tb, mask_poly(1080, 1920, [(860, 1700), (940, 1700), (980, 1960), (880, 1960)]), (54, 54, 60), tex="tecido", seed=52, ao=0.2, contorno=2)
    luz(tb, 300, 300, 500, (255, 150, 60), 0.12)
    luz(tb, 700, 1600, 500, (60, 220, 200), 0.12)
    grade(tb)
    grao(tb, 5, 53)
    tb.salvar(os.path.join(OUT, "ins_banco.png"))
    print("ok ins_banco")


# ================================================================== A PORTA DA FESTA (calçada de noite)
def _silhueta(x0, x1, base, alt, seed, dente=26):
    rng = np.random.default_rng(seed)
    pts = [(x0, base)]
    x = x0
    while x < x1:
        y = base - alt * (0.55 + 0.45 * rng.random())
        pts += [(x, y), (min(x1, x + dente * 0.5), y - rng.uniform(4, 18))]
        x += dente * rng.uniform(0.7, 1.4)
    return pts + [(x1, base)]


def _copa(t, cx, cy, r, cor, seed, borda=None, w=None, h=None):
    """copa de árvore em tufos, com a borda de cima iluminada pelo luar"""
    rng = np.random.default_rng(seed)
    ms = []
    for k in range(14):
        a = rng.uniform(0, 2 * math.pi)
        d_ = rng.uniform(0, r * 0.7)
        x, y, rr = cx + math.cos(a) * d_, cy + math.sin(a) * d_ * 0.7, r * rng.uniform(0.35, 0.55)
        m = E((x - rr, y - rr * 0.85, x + rr, y + rr * 0.85), w, h)
        pintar(t, m, tuple(int(c * rng.uniform(0.85, 1.15)) for c in cor), tex="tecido", seed=seed + k, ao=0.35, contorno=0, var=0.25)
        if borda:
            luz(t, x - rr * 0.3, y - rr * 0.6, rr * 0.4, borda, 0.25)
        ms.append(m)
    return ms


def calcada25():
    t = Tela(W, H, (14, 12, 24))
    # céu com a lua e halo, fios
    pintar(t, R((0, 0, W, 700)), (12, 14, 34), cor2=(46, 30, 60), ao=0, contorno=0, var=0.08)
    pintar(t, E((180, 90, 260, 170)), (246, 240, 220), ao=0.05, contorno=0, var=0.05)
    luz(t, 220, 130, 140, (170, 190, 255), 0.4)
    luz(t, 220, 130, 380, (90, 110, 200), 0.15)
    # árvores em camadas: fundo azulado claro, meio com a borda de luar
    pintar(t, P(_silhueta(-20, W + 20, 420, 160, 5, 36)), (40, 44, 76), ao=0, contorno=0, var=0.1)
    neblina(t, 330, 450, cor=(90, 90, 140), k=0.25, seed=6)
    pintar(t, P(_silhueta(-20, W + 20, 470, 120, 7, 28)), (22, 28, 46), ao=0, contorno=0, var=0.1)
    linhas(t, lambda d: [d.line((-10, 230 + k * 18, W + 10, 300 + k * 22), fill=(10, 10, 14, 220), width=3) for k in range(3)])
    # fachada: muro de reboco pintado (verde-água gasto), sobrado com janelas acesas rosa/roxo
    pintar(t, R((-20, 440, W + 20, 1390)), (70, 92, 96), cor2=(48, 60, 66), tex="reboco", seed=8, ao=0, contorno=0, var=0.18, gasto=0.4)
    pintar(t, R((-20, 420, W + 20, 460)), (90, 90, 96), tex="reboco", seed=9, ao=0.2, contorno=3)                            # beiral
    for k, (x0, cor) in enumerate(((120, (255, 90, 200)), (980, (170, 90, 255)), (1260, (255, 120, 210)))):
        pintar(t, R((x0, 520, x0 + 180, 720)), cor, cor2=tuple(int(c * 0.6) for c in cor), ao=0.1, contorno=3, var=0.2)
        pintar(t, R((x0 + 20, 540, x0 + 70, 700)), (40, 20, 50), ao=0.1, contorno=0)                                         # silhueta lá dentro
        pintar(t, E((x0 + 28, 520, x0 + 64, 556)), (40, 20, 50), ao=0.1, contorno=0)
        linhas(t, lambda d, x0=x0: [d.line((x0 + 90, 520, x0 + 90, 720), fill=(30, 30, 34, 255), width=6),
                                    d.line((x0 - 10, 724, x0 + 190, 724), fill=(200, 200, 200, 255), width=8)])
        luz(t, x0 + 90, 620, 150, cor, 0.35)
    # pichação e cartazes no muro
    linhas(t, lambda d: [d.text((90, 980), "ZN", font=font("Black", 120), fill=(60, 30, 80, 150)),
                         d.text((1000, 1010), "TAG", font=font("Black", 90), fill=(160, 60, 60, 120)),
                         d.rectangle((900, 840, 1040, 1020), fill=(230, 210, 120, 200)), d.rectangle((1050, 860, 1170, 1000), fill=(120, 200, 230, 180)),
                         d.text((970, 900), "BAILE", font=font("Black", 30), fill=(200, 40, 80, 230), anchor="mm"),
                         d.text((970, 950), "SÁB", font=font("Black", 30), fill=(40, 40, 60, 230), anchor="mm")])
    # o portão aceso: lá dentro rosa e roxo, gente dançando (silhuetas), feixes de luz
    px0, py0, px1, py1 = CL_PORTAO
    pintar(t, R((px0, py0, px1, py1)), (210, 60, 170), cor2=(110, 40, 160), ao=0.1, contorno=0, var=0.25)
    rng = np.random.default_rng(10)
    for k in range(9):
        x = px0 + 30 + k * 48 + rng.uniform(-10, 10)
        hh = rng.uniform(220, 300)
        pintar(t, E((x - 22, py1 - hh - 44, x + 22, py1 - hh)), (40, 12, 50), ao=0, contorno=0)
        pintar(t, P([(x - 26, py1 - hh), (x + 26, py1 - hh), (x + 34, py1), (x - 34, py1)]), (40, 12, 50), ao=0, contorno=0)
    linhas(t, lambda d: [d.polygon([(px0 + 200, py0), (px0 + 230, py0), (px0 + 60 + k * 120, py1), (px0 + k * 120, py1)], fill=(255, 200, 255, 50)) for k in range(4)], blur=6)
    for lado in (-1, 1):                                                                                                    # folhas do portão abertas
        xb = px0 if lado < 0 else px1
        pts = [(xb, py0), (xb + lado * 150, py0 + 30), (xb + lado * 150, py1 + 20), (xb, py1)]
        pintar(t, P(pts), (40, 44, 50), tex="metal", seed=11, ao=0.3, contorno=3)
        linhas(t, lambda d, xb=xb: [d.line((xb + lado * k * 25, py0 + k * 5, xb + lado * k * 25, py1 + k * 3), fill=(20, 20, 24, 255), width=5) for k in range(1, 6)])
    pintar(t, R((px0 - 30, py0 - 30, px1 + 30, py0)), (50, 50, 56), tex="metal", ao=0.2, contorno=3)
    # varal de lâmpadas coloridas em cima do portão
    for k in range(16):
        u = k / 15
        x = px0 - 120 + (px1 - px0 + 240) * u
        y = py0 - 90 + math.sin(u * math.pi) * 60
        cor = ((255, 210, 120), (255, 90, 200), (140, 120, 255), (120, 255, 200))[k % 4]
        pintar(t, E((x - 9, y - 9, x + 9, y + 11)), cor, ao=0, contorno=1)
        luz(t, x, y, 28, cor, 0.5)
    linhas(t, lambda d: d.line([(px0 - 120 + (px1 - px0 + 240) * k / 30, py0 - 98 + math.sin(k / 30 * math.pi) * 60) for k in range(31)], fill=(10, 10, 12, 255), width=3))
    # poste de sódio à direita
    pintar(t, R((1200, 300, 1226, 1660)), (40, 40, 46), tex="metal", ao=0.2, contorno=3)
    pintar(t, P([(1213, 300), (1213, 280), (1040, 290), (1040, 304)]), (40, 40, 46), tex="metal", ao=0.2, contorno=2)
    pintar(t, E((1010, 292, 1080, 320)), (255, 200, 120), ao=0, contorno=2)
    # calçada (placas de concreto + pedra portuguesa), meio-fio, rua molhada
    pintar(t, R((-20, 1380, W + 20, CL_GUIA)), (92, 88, 94), cor2=(70, 66, 74), tex="reboco", seed=12, escala=0.4, ao=0, contorno=0, var=0.2, gasto=0.3)
    linhas(t, lambda d: [d.line((x, 1380, x - 60, CL_GUIA), fill=(50, 48, 54, 200), width=3) for x in range(0, W + 100, 130)]
           + [d.line((0, y, W, y), fill=(50, 48, 54, 160), width=3) for y in (1470, 1560)])
    pintar(t, R((-20, CL_GUIA, W + 20, CL_GUIA + 46)), (130, 126, 128), tex="reboco", seed=13, ao=0.2, contorno=3, var=0.2, gasto=0.3)
    pintar(t, R((-20, CL_GUIA + 46, W + 20, H)), (30, 30, 38), cor2=(40, 38, 46), tex="reboco", seed=14, escala=0.5, ao=0, contorno=0, var=0.25, gasto=0.2)
    pintar(t, R((480, CL_GUIA + 48, 640, CL_GUIA + 90)), (14, 14, 16), ao=0.2, contorno=2)                                   # bueiro
    linhas(t, lambda d: [d.line((490 + k * 16, CL_GUIA + 52, 490 + k * 16, CL_GUIA + 86), fill=(60, 60, 66, 255), width=4) for k in range(10)])
    linhas(t, lambda d: [d.rectangle((x, 2160, x + 160, 2180), fill=(200, 190, 120, 150)) for x in range(-40, W, 320)])
    # reflexos na rua molhada: o rosa do portão, o laranja do poste
    luz(t, (px0 + px1) / 2, CL_GUIA + 220, 200, (255, 70, 200), 0.3, ry=260)
    luz(t, 1045, CL_GUIA + 300, 80, (255, 170, 70), 0.4, ry=320)
    poca(t, (60, CL_GUIA + 120, 640, CL_GUIA + 230), (255, 90, 200), k=0.75, seed=15)         # a poça onde o carro preto para
    poca(t, (900, CL_GUIA + 380, 1300, CL_GUIA + 460), (255, 170, 80), k=0.6, seed=16)
    # luzes da cena: rosa/roxo saindo do portão, sódio do poste, luar, janelas
    luz(t, (px0 + px1) / 2, 1250, 380, (255, 70, 200), 0.45, ry=300)
    luz(t, (px0 + px1) / 2, 1500, 500, (170, 70, 255), 0.25, ry=220)
    luz(t, 1045, 340, 60, (255, 200, 120), 1.0)
    luz(t, 1045, 1300, 300, (255, 160, 70), 0.3, ry=600)
    luz(t, 200, 200, 600, (90, 110, 200), 0.12)
    neblina(t, 1300, 1500, cor=(120, 70, 130), k=0.2, seed=17)
    grade(t)
    bloom(t, 175, 30, 0.6)
    grao(t, 5, 321)
    t.salvar(os.path.join(OUT, "calcada25_fundo.png"))
    print("ok calcada25_fundo")
    Image.open(os.path.join(OUT, "calcada25_fundo.png")).crop((0, 0, WW, H)).save(os.path.join(OUT, "calcada_pip.png"))
    print("ok calcada_pip")
    # a festa vista pela janela do carro (fora25): a mesma fachada, de perto
    Image.open(os.path.join(OUT, "calcada25_fundo.png")).crop((180, 700, 1180, 1900)).save(os.path.join(OUT, "fora25.png"))
    print("ok fora25")

    # primeiro plano (desfocado): árvore da calçada à esquerda (tronco + copa) e folhas no alto à direita
    t3 = Tela(W, H, (0, 0, 0))
    tronco = P([(-40, 300), (60, 300), (90, H + 20), (-60, H + 20)])
    pintar(t3, tronco, (40, 32, 30), cor2=(22, 18, 18), tex="madeira_v", seed=30, lado=0.6, ao=0.3, contorno=3, var=0.2)
    ms = [tronco] + _copa(t3, 60, 180, 300, (24, 44, 30), 31, borda=(120, 150, 230)) + _copa(t3, 1440, 60, 260, (22, 40, 30), 32, borda=(255, 120, 220))
    escurecer(t3, 0.8)
    grade(t3)
    _sprite(t3, ms, "calcada25_frente", blur=9)

    # o carro preto de lado (vidro escuro): pro contraplano de fora
    _carro_lado("carro_preto", (24, 24, 28), (8, 8, 12), True)
    # o Mobi branco de lado (o visual.py pisca o alerta e faz ele andar)
    _carro_lado("mobi", (226, 228, 232), (40, 50, 62), False)


def _carro_lado(nome, cor, vidro, sedan):
    """carro de lado (frente para a direita), 1200x560, com rodas, maçanetas, retrovisor, lanternas e reflexos"""
    w, h = 1200, 560
    t = Tela(w, h, (0, 0, 0))
    ms = []
    if sedan:
        corpo = [(20, 330), (60, 250), (300, 230), (420, 90), (820, 80), (980, 230), (1160, 260), (1185, 340), (1180, 440), (20, 440)]
        jan = [(440, 110), (800, 104), (930, 232), (330, 236)]
    else:                                                     # hatch alto e curto (tipo Mobi)
        corpo = [(40, 300), (50, 200), (120, 70), (640, 60), (800, 200), (1000, 240), (1060, 320), (1060, 440), (40, 440)]
        jan = [(140, 90), (620, 84), (760, 210), (90, 214)]
    mc = mask_poly(w, h, corpo)
    pintar(t, mc, cor, cor2=tuple(int(c * 0.7) for c in cor), tex="metal", seed=3, ao=0.3, contorno=4, var=0.08)
    ms.append(mc)
    pintar(t, mask_poly(w, h, jan), vidro, cor2=tuple(int(c * 0.6) for c in vidro), ao=0.1, contorno=3, var=0.1)
    xm = (jan[0][0] + jan[1][0]) / 2
    linhas(t, lambda d: [d.line((xm, jan[0][1], xm, jan[3][1] + 4), fill=(10, 10, 12, 255), width=14),
                         d.line((xm, 250, xm, 430), fill=(0, 0, 0, 120), width=3),
                         d.line((40, 330, w - 60, 330), fill=(255, 255, 255, 50), width=4)])
    for x in (xm - 130, xm + 170):
        pintar(t, mask_rect(w, h, (x - 34, 270, x + 34, 284), 6), (150, 150, 156) if not sedan else (60, 60, 66), tex="metal", ao=0.1, contorno=2)
    for cx_ in ((230, 950) if sedan else (220, 860)):
        m = mask_ellipse(w, h, (cx_ - 95, 360, cx_ + 95, 550))
        pintar(t, m, (16, 16, 18), tex="tecido", seed=5, ao=0.2, contorno=3)
        pintar(t, mask_ellipse(w, h, (cx_ - 52, 403, cx_ + 52, 507)), (120, 120, 128), tex="metal", ao=0.3, contorno=2)
        ms.append(m)
    xf = corpo[7][0] if sedan else corpo[6][0]
    pintar(t, mask_rect(w, h, (xf - 40, 300, xf + 4, 330), 6), (250, 240, 200), ao=0.1, contorno=2)    # farol
    pintar(t, mask_rect(w, h, (18, 290, 52, 330), 6), (200, 30, 30), ao=0.1, contorno=2)                # lanterna
    pintar(t, mask_rect(w, h, (xm + 330, 220, xm + 380, 250), 8), cor, tex="metal", ao=0.2, contorno=2)  # retrovisor
    if not sedan:
        luz(t, 640, 160, 300, (255, 255, 255), 0.05)
    grade(t)
    im = Image.fromarray(np.clip(t.a, 0, 255).astype(np.uint8)).convert("RGBA")
    al = np.zeros((h, w), np.uint8)
    for m in ms:
        al = np.maximum(al, np.asarray(m))
    im.putalpha(Image.fromarray(al))
    im.save(os.path.join(OUT, nome + ".png"))
    print("ok", nome)


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade) do alto ao pé da tela; sprites: (nome, d, desfoque com foco no boneco)
C25 = dict(carro=dict(fundo="carro25_fundo",
                      chao=((0, 1.4), (360, 1.6), (930, 1.6), (1300, 1.3), (2304, 1.1)),
                      sprites=(("carro25_frente", 0.62, 0),),
                      desfoque=7),
           banco=dict(fundo="banco25_fundo",
                      chao=((0, 1.3), (330, 1.45), (740, 1.45), (820, 1.3), (1540, 1.25), (1830, 1.1), (2304, 1.0)),
                      sprites=(("banco25_porta", 1.12, 0), ("banco25_frente", 0.66, 0)),
                      desfoque=7),
           calcada=dict(fundo="calcada25_fundo",
                        chao=((0, 2.4), (440, 2.0), (1380, 1.6), (CL_GUIA, 1.25), (1900, 1.0), (2304, 0.9)),
                        sprites=(("calcada25_frente", 0.64, 0),),
                        desfoque=8))
TODOS = dict(carro25=carro25, banco25=banco25, calcada25=calcada25)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
