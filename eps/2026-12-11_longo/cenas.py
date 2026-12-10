# -*- coding: utf-8 -*-
"""Cenários do longo "O Assobiador", desenhados 100% em código (nada de Figma ou imagem de IA), no formato do config_ep.py.
Longo: plano dos bonecos 2304x1296, fundo de 2688 de largura (a câmera anda). Acabamento da regra 46: textura e variação de cor em
tudo, várias luzes (abajur quente, luar azul, poste laranja), grade de cor, bloom, natureza em camadas com luar e neblina.

Cenários (fundos em bg/, planos de 2688x1296; o motor lê C25 no fim do arquivo):
  quarto25   quarto da Duda (beliche, abajur, relógio digital, janela de lona, porta pro corredor)
  pais25     quarto dos pais (cama de casal, mesinha com chaveiro, relógio de parede, janela de lona, guarda-roupa)
  sala25     a sala (porta da frente, telefone, janela da frente com lona, sofá vermelho, mesinha de centro) à noite
Painéis (2304x1296, entram numa cena como "inserto" por cima do cenário): sala_manha, rua_dia, rua_tarde, jan_sala, jan_cozinha,
  jan_banheiro, cozinha_rel
Camadas do plano dos bonecos (PNG 2304x1296 que ficam na frente dos atores): quarto_cama_frente, pais_cobertor, sala_sofa_frente,
  rua_carro_frente, e as folhas de primeiro plano *_frente.
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config_ep
from materiais import (Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar,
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
    """camada solta (transparente, recortada) + a posição do recorte; não usada nos cenários deste episódio, fica de referência"""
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


class Camada:
    """objeto do plano dos bonecos (2304x1296): pinta numa Tela e guarda a máscara -> PNG do tamanho do plano (fica na frente dos atores)"""
    def __init__(self):
        self.t = Tela(WW, H, (0, 0, 0))
        self.uni = Image.new("L", (WW, H), 0)

    def m(self, mask):
        self.uni.paste(255, (0, 0), mask)
        return mask

    def salvar(self, nome, fim=None, blur=0):
        if fim:
            fim(self.t)
        im = Image.fromarray(np.clip(self.t.a, 0, 255).astype(np.uint8)).convert("RGBA")
        im.putalpha(self.uni)
        if blur:
            im = im.convert("RGBa").filter(ImageFilter.GaussianBlur(blur)).convert("RGBA")
        im.save(os.path.join(OUT, nome + ".png"))
        print("ok", nome)


def finaliza(t, nome, esc=0.86, cor=(0.92, 0.94, 1.06), bl=(190, 34, 0.6), vig=0.3, gr=4, seed=0, painel=False):
    escurecer(t, esc, cor)
    grade(t)
    bloom(t, *bl)
    vinheta(t, vig)
    grao(t, gr, seed)
    if painel:                                   # painel do plano dos bonecos: recorta 0..2304
        t.a = t.a[:, :WW]
    t.salvar(os.path.join(OUT, nome + ".png"))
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


# ------------------------------------------------------------------ peças comuns
def parede(t, box, cor, cor2, tex="papel_parede", seed=1, escala=1.0, var=0.12, gasto=0.28):
    pintar(t, R(box), cor, cor2=cor2, tex=tex, seed=seed, escala=escala, grad=(0.92, 1.0), ao=0.0, contorno=0, var=var, gasto=gasto)


def piso_madeira(t, piso, cor, seed=4, vp=(1344, 440), claro=1.05):
    pintar(t, R((0, piso, W, H)), cor, tex="madeira", seed=seed, escala=1.3, grad=(0.66, claro), ao=0.0, contorno=0, var=0.16, gasto=0.3)
    vx, vy = vp

    def tacos(d):
        for k in range(-34, 35):
            xe = vx + k * 90
            d.line((xe, piso, vx + (xe - vx) * (H + 200 - vy) / (piso - vy), H + 200), fill=(70, 46, 30, 130), width=3)
        for f in (0.06, 0.15, 0.28, 0.46, 0.7):
            y = piso + (H - piso) * f
            d.line((0, y, W, y), fill=(70, 46, 30, 80), width=2)
    linhas(t, tacos)
    pintar(t, R((0, piso - 20, W, piso + 8)), (206, 198, 184), tex="madeira", seed=seed + 1, ao=0.1, contorno=2, var=0.08)   # rodapé


def sanca(t, h=60, cor=(70, 66, 64)):
    pintar(t, R((0, 0, W, h)), cor, tex="reboco", seed=3, ao=0.0, contorno=0, var=0.1)
    linhas(t, lambda d: d.line((0, h, W, h), fill=(34, 30, 28, 255), width=6))


def abajur(t, cx, base, alt=230, seed=0, cor=(250, 214, 150), forte=0.6):
    pintar(t, R((cx - 36, base - 26, cx + 36, base), 10), (116, 84, 58), tex="madeira", seed=seed, ao=0.2, contorno=2)
    pintar(t, R((cx - 6, base - alt * 0.62, cx + 6, base - 24)), (150, 128, 96), tex="metal", ao=0.1, contorno=1)
    pintar(t, P([(cx - 58, base - alt), (cx + 58, base - alt), (cx + 86, base - alt * 0.58), (cx - 86, base - alt * 0.58)]), cor,
           cor2=(255, 238, 190), tex="tecido", seed=seed + 1, grad=(1.0, 1.05), ao=0.12, contorno=2, var=0.08)
    luz(t, cx, base - alt * 0.78, 190, (255, 200, 120), forte, ry=210)
    luz(t, cx, base - alt * 0.78, 520, (255, 170, 90), forte * 0.32, ry=380)


def quadro_foto(t, box, seed=0, moldura=(110, 80, 52), cor=(170, 196, 214), cor2=(120, 150, 110)):
    x0, y0, x1, y1 = box
    sombra(t, R(box), 8, 10, 10, 0.35)
    pintar(t, R(box), moldura, tex="madeira", seed=seed, ao=0.3, contorno=3)
    ib = (x0 + (x1 - x0) * 0.1, y0 + (y1 - y0) * 0.1, x1 - (x1 - x0) * 0.1, y1 - (y1 - y0) * 0.1)
    pintar(t, R(ib), cor, cor2=cor2, ao=0.2, contorno=2)
    cx, base = (x0 + x1) / 2, ib[3] - 6
    hh = (ib[3] - ib[1])
    for dx, cc, cab in ((-0.16, (238, 202, 172), (64, 40, 28)), (0.16, (176, 124, 90), (30, 22, 18))):
        pintar(t, E((cx + dx * (x1 - x0) - hh * 0.09, base - hh * 0.42, cx + dx * (x1 - x0) + hh * 0.09, base - hh * 0.2)), cc, ao=0.1, contorno=1)
        pintar(t, R((cx + dx * (x1 - x0) - hh * 0.13, base - hh * 0.2, cx + dx * (x1 - x0) + hh * 0.13, base), 4), cab if dx < 0 else (120, 130, 150), ao=0.1, contorno=1)


def trava(t, cx, cy, aberto=False, esc=1.0):
    """trava de metal da lona (placa + gancho) com o cadeadinho de diário (latão); aberto: pendurado solto no gancho"""
    s = esc
    pintar(t, R((cx - 54 * s, cy - 18 * s, cx + 54 * s, cy + 18 * s), 6), (140, 142, 148), tex="metal", ao=0.25, contorno=2)
    pintar(t, E((cx - 8 * s, cy + 14 * s, cx + 8 * s, cy + 30 * s)), (120, 122, 128), tex="metal", ao=0.1, contorno=2)   # gancho
    if not aberto:
        pintar(t, R((cx - 22 * s, cy + 26 * s, cx + 22 * s, cy + 70 * s), 6), (206, 164, 70), cor2=(150, 112, 44), tex="metal", ao=0.3, contorno=2)
        linhas(t, lambda d: d.arc((cx - 15 * s, cy + 6 * s, cx + 15 * s, cy + 44 * s), 180, 360, fill=(190, 192, 198, 255), width=int(7 * s)))
        pintar(t, E((cx - 4 * s, cy + 40 * s, cx + 4 * s, cy + 52 * s)), (40, 30, 20), ao=0, contorno=0)


def lona_estatica(t, box, seed=0, brilho=0.0, cadeado=True):
    """persiana de lona grossa cinza-esverdeada: rolo em cima, pregas, ilhoses, barra embaixo, trava e cadeadinho"""
    x0, y0, x1, y1 = box
    sombra(t, R(box), 10, 12, 14, 0.4)
    pintar(t, R((x0, y0, x1, y1)), (104, 120, 100), cor2=(82, 98, 82), tex="tecido", seed=seed, escala=1.4, grad=(1.08, 0.88), ao=0.3, contorno=3,
           var=0.18, gasto=0.4)
    rng = np.random.default_rng(seed)

    def pregas(d):
        for xx in range(int(x0 + 30), int(x1 - 10), 56):
            dx = rng.uniform(-6, 6)
            d.line((xx, y0 + 28, xx + dx, y1 - 22), fill=(52, 64, 52, 80), width=6)
            d.line((xx + 7, y0 + 28, xx + dx + 7, y1 - 22), fill=(150, 168, 140, 50), width=3)
        for xx in range(int(x0 + 40), int(x1 - 20), 160):
            d.ellipse((xx - 5, y0 + 40, xx + 5, y0 + 50), fill=(30, 30, 30, 255), outline=(150, 150, 150, 255))
    linhas(t, pregas)
    pintar(t, R((x0 - 12, y0 - 34, x1 + 12, y0 + 22), 18), (86, 98, 84), tex="tecido", seed=seed + 2, grad=(1.1, 0.8), ao=0.35, contorno=3)     # rolo
    pintar(t, R((x0, y1 - 26, x1, y1), 4), (66, 76, 64), tex="tecido", seed=seed + 3, ao=0.3, contorno=2)                                          # barra
    if brilho:
        luz(t, (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * 0.6, (255, 170, 80), brilho, ry=(y1 - y0) * 0.7)
    if cadeado:
        trava(t, (x0 + x1) / 2, y1 - 10, False, 0.9)
    linhas(t, lambda d: d.line((x1 + 18, y0 - 10, x1 + 18, y1 - 160), fill=(200, 196, 180, 255), width=4))                                          # cordão
    pintar(t, E((x1 + 8, y1 - 166, x1 + 28, y1 - 140)), (200, 196, 180), ao=0.1, contorno=1)


def moldura_janela(t, box, cor=(226, 220, 206), esp=18):
    x0, y0, x1, y1 = box
    for b in ((x0 - esp, y0 - esp, x1 + esp, y0 + 4), (x0 - esp, y1 - 4, x1 + esp, y1 + esp), (x0 - esp, y0 - esp, x0 + 4, y1 + esp), (x1 - 4, y0 - esp, x1 + esp, y1 + esp)):
        pintar(t, R(b), cor, tex="madeira", seed=int(b[0] + b[1]) % 90, ao=0.15, contorno=2, var=0.08)
    pintar(t, R((x0 - esp - 22, y1 + esp - 6, x1 + esp + 22, y1 + esp + 20), 4), (200, 192, 176), tex="madeira", ao=0.15, contorno=2)           # peitoril


def vista(t, box, modo="noite", seed=0, poste=None):
    """o que se vê pela janela: noite (céu, lua, três camadas de árvores com neblina, casa do vizinho, poste laranja) ou manhã dourada"""
    x0, y0, x1, y1 = box
    h = y1 - y0
    if modo == "noite":
        pintar(t, R(box), (12, 18, 50), cor2=(78, 70, 118), ao=0.0, contorno=0, var=0.05)
        rng = np.random.default_rng(seed)
        for _ in range(40):
            sx, sy = rng.uniform(x0 + 6, x1 - 6), rng.uniform(y0 + 6, y0 + h * 0.5)
            pintar(t, E((sx, sy, sx + 3, sy + 3)), (230, 230, 255), ao=0, contorno=0, var=0)
        mx, my = x0 + (x1 - x0) * 0.22, y0 + h * 0.2
        pintar(t, E((mx - 28, my - 28, mx + 28, my + 28)), (246, 240, 214), ao=0.05, contorno=0, var=0.05)
        luz(t, mx, my, 120, (190, 200, 255), 0.4)
        bases = (y0 + h * 0.62, y0 + h * 0.7, y0 + h * 0.8)
        cores = ((70, 62, 104), (44, 42, 76), (22, 24, 40))
        for k in range(3):
            pintar(t, P(_silhueta(x0, x1, bases[k], h * (0.2 + 0.05 * k), seed + k, 28 - k * 4)), cores[k], ao=0.0, contorno=0, var=0.06)
            if k == 0:                                                       # casa do vizinho, janela acesa
                hx = x0 + (x1 - x0) * 0.62
                pintar(t, R((hx, bases[0] - 70, hx + 110, bases[0] + 4)), (72, 62, 78), tex="reboco", ao=0.1, contorno=1, var=0.1)
                pintar(t, P([(hx - 8, bases[0] - 70), (hx + 55, bases[0] - 110), (hx + 118, bases[0] - 70)]), (60, 40, 50), ao=0.1, contorno=1)
                pintar(t, R((hx + 22, bases[0] - 52, hx + 52, bases[0] - 26)), (255, 206, 120), ao=0, contorno=0)
                luz(t, hx + 37, bases[0] - 39, 40, (255, 190, 100), 0.4)
            if k < 2:
                neblina(t, bases[k] - 50, bases[k] + 40, cor=(140, 126, 176), k=0.2, seed=seed + 30 + k)
        pintar(t, R((x0, bases[2] - 6, x1, y1)), (20, 22, 36), cor2=(34, 34, 50), ao=0.0, contorno=0, var=0.06)                     # rua
        pintar(t, R((x0, bases[2] - 6, x1, bases[2] + 14)), (50, 52, 70), ao=0.0, contorno=0, var=0.08)                            # muro baixo
        if poste:
            px, py = poste
            pintar(t, R((px - 5, py, px + 5, y1)), (30, 30, 36), ao=0.1, contorno=1)
            pintar(t, R((px - 40, py - 6, px + 8, py + 6), 3), (36, 36, 42), ao=0.1, contorno=1)
            pintar(t, E((px - 46, py - 2, px - 20, py + 14)), (255, 224, 160), ao=0, contorno=0)
            luz(t, px - 33, py + 10, 90, (255, 180, 80), 0.7)
            luz(t, px - 33, py + 40, 300, (255, 170, 70), 0.34, ry=260)
            luz(t, px - 33, y1 - 40, 260, (255, 170, 70), 0.3, ry=60)
    else:                                                                    # manhã dourada
        pintar(t, R(box), (120, 168, 214), cor2=(250, 204, 150), ao=0.0, contorno=0, var=0.05)
        sx, sy = x0 + (x1 - x0) * 0.72, y0 + h * 0.62
        pintar(t, E((sx - 34, sy - 34, sx + 34, sy + 34)), (255, 246, 214), ao=0, contorno=0, var=0)
        luz(t, sx, sy, 220, (255, 220, 150), 0.7, ry=200)
        bases = (y0 + h * 0.62, y0 + h * 0.72, y0 + h * 0.84)
        cores = ((126, 140, 130), (80, 112, 78), (40, 70, 46))
        for k in range(3):
            pintar(t, P(_silhueta(x0, x1, bases[k], h * (0.2 + 0.06 * k), seed + k, 30 - k * 4)), cores[k], ao=0.0, contorno=0, var=0.1)
            if k < 2:
                neblina(t, bases[k] - 40, bases[k] + 50, cor=(255, 228, 190), k=0.28, seed=seed + 30 + k)
        pintar(t, R((x0, bases[2] - 4, x1, y1)), (110, 96, 70), cor2=(150, 126, 84), tex="reboco", ao=0.0, contorno=0, var=0.1)    # rua de terra
        pintar(t, R((x0, bases[2] - 4, x1, bases[2] + 12)), (170, 150, 120), ao=0.0, contorno=0, var=0.08)


def chaveiro(t, cx, cy, s=1.0, faltando=True, aberto=False, seed=0):
    """chaveiro de argola grossa com um molho de chaves; faltando: um vão no meio, onde estava a chavinha de latão"""
    r = 46 * s
    linhas(t, lambda d: d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(176, 178, 186, 255), width=int(9 * s)))
    linhas(t, lambda d: d.ellipse((cx - r + 6 * s, cy - r + 6 * s, cx + r - 6 * s, cy + r - 6 * s), outline=(220, 222, 230, 200), width=int(2 * s)))
    if aberto:
        linhas(t, lambda d: d.line((cx + r - 4 * s, cy - 6 * s, cx + r + 22 * s, cy - 24 * s), fill=(176, 178, 186, 255), width=int(8 * s)))
    cores = ((170, 172, 180), (200, 170, 90), (150, 154, 162), (170, 172, 180), (190, 190, 198), (140, 144, 152))
    angs = (-66, -46, -26, 26, 46, 66) if faltando else (-60, -35, -10, 12, 35, 60, 85)
    for k, ang in enumerate(angs):
        a = math.radians(90 + ang)
        bx, by = cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.9
        L = (90 + (k % 3) * 14) * s
        ex, ey = bx + math.cos(a) * L, by + math.sin(a) * L
        nx, ny = -math.sin(a), math.cos(a)
        corpo = [(bx - nx * 9 * s, by - ny * 9 * s), (bx + nx * 9 * s, by + ny * 9 * s), (ex + nx * 11 * s, ey + ny * 11 * s), (ex - nx * 11 * s, ey - ny * 11 * s)]
        pintar(t, P(corpo), cores[k % 6], tex="metal", seed=seed + k, grad=(1.1, 0.8), ao=0.2, contorno=2)
        pintar(t, E((ex - 14 * s, ey - 14 * s, ex + 14 * s, ey + 14 * s)), cores[k % 6], tex="metal", seed=seed + k, ao=0.2, contorno=2)
        pintar(t, E((ex - 5 * s, ey - 5 * s, ex + 5 * s, ey + 5 * s)), (30, 24, 20), ao=0, contorno=0)
        for q in range(3):
            pintar(t, R((bx + math.cos(a) * L * (0.5 + q * 0.14) - 5 * s, by + math.sin(a) * L * (0.5 + q * 0.14) - 3 * s,
                         bx + math.cos(a) * L * (0.5 + q * 0.14) + 9 * s, by + math.sin(a) * L * (0.5 + q * 0.14) + 3 * s)), (110, 112, 120), ao=0, contorno=0)


def extrair(fundo, mask, nome):
    """camada do plano dos bonecos tirada do próprio cenário (pixels idênticos): fica na frente dos atores (cobre pernas, cobertor...)"""
    im = Image.open(os.path.join(OUT, fundo + ".png")).convert("RGBA").crop((0, 0, WW, H))
    im.putalpha(mask.crop((0, 0, WW, H)))
    im.save(os.path.join(OUT, nome + ".png"))
    print("ok", nome)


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


# ================================================================== QUARTO DA DUDA (beliche, abajur, relógio digital, janela de lona)
Q_PISO = 880
Q_COLCHAO = 800            # topo do colchão da cama de baixo (quem senta tem o quadril aqui)
Q_CAMA = (150, 990)        # x0, x1 da cama de baixo
Q_JANELA = (1580, 215, 1960, 740)      # a lona
Q_PORTA = (2090, 230, 2300, 880)
Q_RELOGIO = (1100, 744, 1182, 782)     # o visor do relógio digital
Q_ABAJUR = (1236, 790)


def quarto25():
    t = Tela(W, H, (40, 36, 40))
    parede(t, (0, 0, W, Q_PISO), (112, 138, 148), (88, 110, 126), seed=11, escala=1.1)
    pintar(t, R((0, 640, W, Q_PISO)), (96, 76, 112), cor2=(78, 62, 96), tex="reboco", seed=12, grad=(1.0, 0.86), ao=0.0, contorno=0, var=0.12, gasto=0.3)   # faixa roxa
    linhas(t, lambda d: d.line((0, 640, W, 640), fill=(210, 200, 214, 200), width=8))
    sanca(t, 56, (74, 70, 78))
    piso_madeira(t, Q_PISO, (128, 96, 74), seed=14, vp=(1344, 420))
    # tapete redondo azul-petróleo e roupas jogadas no chão
    pintar(t, E((1010, 1040, 1960, 1270)), (56, 108, 120), cor2=(36, 76, 92), tex="tapete", seed=15, escala=0.9, ao=0.3, contorno=2, var=0.2, gasto=0.3)
    pintar(t, E((1180, 1080, 1790, 1220)), (200, 170, 120), cor2=(170, 140, 100), tex="tapete", seed=16, ao=0.0, contorno=0, var=0.15)
    pintar(t, P([(1420, 1090), (1520, 1070), (1590, 1110), (1560, 1150), (1450, 1160)]), (140, 70, 80), tex="tecido", seed=17, ao=0.3, contorno=2, var=0.2)   # moletom
    pintar(t, E((1620, 1150, 1700, 1190)), (230, 230, 236), ao=0.2, contorno=2)                                                                              # tênis
    pintar(t, E((1590, 1175, 1660, 1210)), (230, 230, 236), ao=0.2, contorno=2)
    # papéis de parede: cartazes de giz de cera, estrelinhas que brilham no escuro
    for (bx, by, c1) in ((1090, 220, (240, 220, 120)), (1280, 250, (230, 150, 150)), (1330, 380, (150, 200, 230))):
        pintar(t, P([(bx, by), (bx + 150, by + 4), (bx + 146, by + 160), (bx - 4, by + 154)]), (236, 232, 214), cor2=(214, 208, 190), tex="papel", seed=bx, ao=0.15, contorno=2)
        pintar(t, E((bx + 40, by + 30, bx + 110, by + 100)), c1, ao=0.1, contorno=2, var=0.2)
        linhas(t, lambda d, bx=bx, by=by: [d.line((bx + 20, by + 130, bx + 70, by + 112, bx + 126, by + 134), fill=(70, 120, 70, 255), width=5)])
    rng = np.random.default_rng(21)
    for k in range(22):
        sx, sy = rng.uniform(1020, 1500), rng.uniform(90, 200)
        pintar(t, P([(sx, sy - 12), (sx + 4, sy - 4), (sx + 12, sy - 3), (sx + 6, sy + 3), (sx + 8, sy + 12), (sx, sy + 6), (sx - 8, sy + 12), (sx - 6, sy + 3), (sx - 12, sy - 3), (sx - 4, sy - 4)]),
               (190, 230, 150), ao=0, contorno=0, var=0.1)
        luz(t, sx, sy, 22, (170, 255, 150), 0.3)
    # janela: o basculante com a lua e as árvores, a lona fechada com cadeadinho, cortina fina com o azul do luar
    jx0, jy0, jx1, jy1 = Q_JANELA
    pintar(t, R((jx0 - 22, 100, jx1 + 22, jy1 + 24)), (226, 220, 206), tex="madeira", seed=22, ao=0.2, contorno=3, var=0.08)
    vista(t, (jx0, 124, jx1, 206), "noite", seed=23)
    lona_estatica(t, (jx0, jy0, jx1, jy1), seed=24, brilho=0.0)
    pintar(t, R((jx0 - 40, jy1 + 18, jx1 + 40, jy1 + 44), 4), (200, 192, 176), tex="madeira", ao=0.15, contorno=2)
    for lado in (-1, 1):
        xb = jx0 - 30 if lado < 0 else jx1 + 30
        pintar(t, P([(xb, 70), (xb + lado * 120, 70), (xb + lado * 90, jy1 + 160), (xb - lado * 10, jy1 + 170)]), (150, 170, 214), cor2=(100, 120, 170),
               tex="tecido", seed=25 + lado, ao=0.25, contorno=2, var=0.16, lado=0.3 * lado)
    pintar(t, R((jx0 - 190, 52, jx1 + 190, 76), 6), (80, 62, 48), tex="madeira", ao=0.1, contorno=2)
    luz(t, (jx0 + jx1) / 2, 170, 260, (150, 170, 255), 0.34, ry=140)
    luz(t, (jx0 + jx1) / 2, 560, 380, (130, 150, 235), 0.18, ry=420)
    # porta do quarto (fechada), com cabide e mochila
    px0, py0, px1, py1 = Q_PORTA
    pintar(t, R((px0 - 22, py0 - 22, px1 + 22, py1)), (226, 220, 206), tex="madeira_v", seed=26, ao=0.25, contorno=3, var=0.08)
    pintar(t, R((px0, py0, px1, py1)), (150, 112, 82), cor2=(120, 88, 62), tex="madeira_v", seed=27, grad=(1.08, 0.86), ao=0.3, contorno=3, gasto=0.3)
    for yy in (py0 + 70, py0 + 330):
        pintar(t, R((px0 + 26, yy, px1 - 26, yy + 200), 6), (136, 100, 72), tex="madeira_v", seed=28, grad=(0.9, 1.0), ao=0.5, contorno=2)
    pintar(t, E((px0 + 24, py0 + 340, px0 + 50, py0 + 366)), (210, 180, 90), tex="metal", ao=0.2, contorno=2)
    pintar(t, R((px1 - 130, py0 + 130, px1 - 40, py0 + 250), 14), (210, 90, 90), tex="tecido", seed=29, ao=0.35, contorno=2, var=0.2)           # mochila no gancho
    pintar(t, R((px1 - 118, py0 + 190, px1 - 52, py0 + 240), 8), (170, 60, 64), tex="tecido", seed=30, ao=0.3, contorno=2)
    # beliche: postes, cama de cima com grade, cama de baixo com escada
    bx0, bx1 = Q_CAMA
    sombra(t, R((bx0 - 30, 110, bx1 + 30, 1010)), 20, 10, 30, 0.35)
    for xp in (120, 960):
        pintar(t, R((xp, 100, xp + 34, 1012)), (150, 108, 70), tex="madeira_v", seed=31, grad=(1.1, 0.84), ao=0.3, contorno=3, var=0.1, gasto=0.3)
    pintar(t, R((140, 336, 976, 366)), (140, 100, 66), tex="madeira", seed=32, ao=0.3, contorno=3, var=0.1)                                          # estrado de cima
    pintar(t, R((150, 262, 960, 336), 22), (216, 132, 168), cor2=(188, 108, 150), tex="tecido", seed=33, ao=0.3, contorno=3, var=0.14)             # colchão de cima
    pintar(t, R((170, 244, 330, 300), 24), (240, 230, 236), tex="tecido", seed=34, ao=0.3, contorno=2)                                                # travesseiro de cima
    for xx in range(170, 960, 74):
        pintar(t, R((xx, 160, xx + 12, 262)), (150, 108, 70), tex="madeira_v", seed=35, ao=0.3, contorno=2)
    pintar(t, R((140, 150, 976, 176), 6), (150, 108, 70), tex="madeira", seed=36, ao=0.3, contorno=3)
    # cama de baixo: colchão e lençol de estrelas (a frente fica numa camada que cobre as pernas de quem senta)
    sombra(t, R((bx0, Q_COLCHAO, bx1, 1010)), 10, 12, 18, 0.4)
    pintar(t, R((bx0 + 6, Q_COLCHAO - 22, bx1 - 6, Q_COLCHAO + 70), 20), (86, 112, 178), cor2=(66, 90, 150), tex="tecido", seed=37, ao=0.3, contorno=3, var=0.14)
    for k, (cx_, cy_) in enumerate(((260, 840), (420, 860), (590, 836), (760, 862), (900, 840), (330, 900), (690, 905))):
        pintar(t, P([(cx_, cy_ - 16), (cx_ + 5, cy_ - 5), (cx_ + 16, cy_ - 4), (cx_ + 7, cy_ + 4), (cx_ + 10, cy_ + 16), (cx_, cy_ + 8), (cx_ - 10, cy_ + 16), (cx_ - 7, cy_ + 4), (cx_ - 16, cy_ - 4), (cx_ - 5, cy_ - 5)]),
               (240, 220, 120), ao=0, contorno=0, var=0.1)
    pintar(t, R((bx0 + 20, 752, bx0 + 190, Q_COLCHAO + 6), 24), (244, 236, 240), tex="tecido", seed=38, ao=0.3, contorno=3)                             # travesseiro da Nola
    pintar(t, R((bx0, 868, bx1, 1010)), (150, 108, 70), tex="madeira", seed=39, ao=0.3, contorno=3, var=0.1, gasto=0.3)                                 # lateral da cama
    pintar(t, R((bx0 + 20, 884, bx1 - 20, 996)), (138, 98, 62), tex="madeira", seed=40, grad=(0.9, 1.0), ao=0.5, contorno=2)
    for yy in range(430, 1000, 90):
        pintar(t, R((1000, yy, 1052, yy + 14)), (140, 100, 66), tex="madeira", seed=41, ao=0.2, contorno=2)                                           # degraus da escada
    for xp in (1000, 1038):
        pintar(t, R((xp, 380, xp + 14, 1000)), (140, 100, 66), tex="madeira_v", seed=42, ao=0.2, contorno=2)
    # criado-mudo, relógio digital, abajur aceso, copo d'água
    nx0, nx1 = 1060, 1300
    sombra(t, R((nx0, 790, nx1, 1010)), 12, 10, 16, 0.4)
    pintar(t, R((nx0, 790, nx1, 1010)), (140, 96, 66), tex="madeira", seed=43, ao=0.3, contorno=3, var=0.12, gasto=0.3)
    pintar(t, R((nx0 + 16, 810, nx1 - 16, 900), 6), (126, 86, 58), tex="madeira", seed=44, grad=(0.92, 1.0), ao=0.5, contorno=2)
    pintar(t, R((nx0 + 16, 916, nx1 - 16, 996), 6), (126, 86, 58), tex="madeira", seed=45, grad=(0.92, 1.0), ao=0.5, contorno=2)
    pintar(t, E((nx0 + 100, 848, nx0 + 124, 872)), (210, 180, 90), tex="metal", ao=0.2, contorno=2)
    pintar(t, E((nx0 + 100, 950, nx0 + 124, 974)), (210, 180, 90), tex="metal", ao=0.2, contorno=2)
    pintar(t, R((nx0 + 30, 748, nx0 + 130, 790), 8), (36, 36, 42), tex="metal", ao=0.3, contorno=2)
    pintar(t, R((Q_RELOGIO[0], Q_RELOGIO[1], Q_RELOGIO[2], Q_RELOGIO[3])), (16, 8, 8), ao=0.1, contorno=1)
    pintar(t, R((nx0 + 150, 760, nx0 + 176, 790), 6), (190, 220, 235), ao=0.2, contorno=2, var=0.05)                                               # copo
    abajur(t, Q_ABAJUR[0], Q_ABAJUR[1] - 4, alt=250, seed=46)
    luz(t, 1120, 764, 150, (255, 40, 30), 0.5, ry=90)                                                                                               # brilho do relógio
    # pufe roxo e brinquedos
    pintar(t, R((1720, 930, 1900, 1060), 60), (110, 70, 140), cor2=(80, 50, 110), tex="tecido", seed=47, ao=0.4, contorno=3, var=0.16)
    pintar(t, R((1600, 1020, 1660, 1072), 12), (240, 190, 70), tex="madeira", seed=48, ao=0.3, contorno=2)
    pintar(t, E((2000, 1060, 2080, 1140)), (210, 150, 90), tex="tecido", seed=49, ao=0.3, contorno=2, var=0.2)                                     # ursinho
    pintar(t, E((2018, 1030, 2062, 1076)), (210, 150, 90), tex="tecido", seed=50, ao=0.3, contorno=2, var=0.2)
    # luzes: abajur laranja, luar azul pela cortina/basculante, grade de cor da noite
    luz(t, 640, 560, 520, (255, 180, 110), 0.1, ry=420)
    finaliza(t, "quarto25_fundo", esc=0.82, cor=(0.9, 0.93, 1.08), seed=151)

    # primeiro plano (enquadramento natural): encosto de uma cadeira à direita e um ursinho de pelúcia à esquerda, desfocados
    c = Camada()
    pintar(c.t, R((-120, 1040, 190, H + 140), 60, WW), (92, 60, 76), tex="tecido", seed=61, lado=0.4, ao=0.35, contorno=3, var=0.16)
    c.m(R((-120, 1040, 190, H + 140), 60, WW))
    c.salvar("quarto25_frente", lambda tt: (escurecer(tt, 0.5, (0.86, 0.9, 1.1)), grade(tt)), blur=7)
    extrair("quarto25_fundo", R((bx0 + 6, Q_COLCHAO - 14, bx1 - 6, 1010), 8), "quarto_cama_frente")


# ================================================================== QUARTO DOS PAIS (cama de casal, mesinha com chaveiro, janela de lona, guarda-roupa)
PA_PISO = 860
PA_JANELA = (400, 220, 800, 700)            # a lona (janela do quarto dos pais)
PA_CAMA = (1040, 1880)                      # x0, x1 da cama de casal (vista do pé da cama)
PA_TRAVESS = ((1180, 1400), (1520, 1760))   # travesseiros da mãe e do pai
PA_MESA = (860, 1010)                       # mesinha de cabeceira do pai (com o chaveiro)
PA_CHAVEIRO = (936, 690)
PA_RELOGIO = (1460, 330, 74)                # relógio de parede (cx, cy, raio)
PA_ABAJUR = (1964, 704)
PA_ARMARIO = (2060, 200, 2560, 880)         # guarda-roupa (portas fechadas)
PA_PORTA = (50, 230, 300, 860)              # porta do quarto, aberta pro corredor escuro


def pais25():
    t = Tela(W, H, (36, 32, 36))
    parede(t, (0, 0, W, PA_PISO), (146, 138, 120), (116, 112, 100), seed=61, escala=1.0)
    pintar(t, R((0, 620, W, PA_PISO)), (100, 86, 76), cor2=(80, 68, 60), tex="madeira_v", seed=62, grad=(1.0, 0.84), ao=0.0, contorno=0, var=0.12, gasto=0.3)
    linhas(t, lambda d: d.line((0, 620, W, 620), fill=(52, 38, 30, 255), width=8))
    sanca(t, 56, (80, 76, 72))
    piso_madeira(t, PA_PISO, (116, 84, 60), seed=64, vp=(1344, 420))
    pintar(t, P([(780, 1020), (1980, 1020), (2160, 1250), (620, 1250)]), (96, 52, 60), cor2=(70, 38, 46), tex="tapete", seed=65, escala=0.9, ao=0.25, contorno=2, var=0.2, gasto=0.3)
    # porta aberta pro corredor escuro (um vulto de luz fraca lá no fundo: o abajur da mesinha do corredor)
    px0, py0, px1, py1 = PA_PORTA
    pintar(t, R((px0 - 22, py0 - 22, px1 + 22, py1)), (220, 214, 200), tex="madeira_v", seed=66, ao=0.25, contorno=3, var=0.08)
    pintar(t, R((px0, py0, px1, py1)), (18, 20, 30), cor2=(10, 10, 18), ao=0, contorno=0, var=0.05)
    pintar(t, R((px0 + 40, 560, px0 + 170, 860)), (34, 30, 38), ao=0.1, contorno=2, var=0.1)
    pintar(t, P([(px0 + 70, 520), (px0 + 140, 520), (px0 + 156, 580), (px0 + 54, 580)]), (230, 190, 130), ao=0.1, contorno=1)
    luz(t, px0 + 105, 545, 70, (255, 180, 100), 0.35)
    pintar(t, P([(px1, py0), (px1 + 120, py0 + 30), (px1 + 120, py1 + 20), (px1, py1)]), (150, 118, 90), tex="madeira_v", seed=67, lado=0.5, ao=0.4, contorno=3)    # folha da porta, aberta
    # janela com cortina e lona: a luz do poste atravessa
    jx0, jy0, jx1, jy1 = PA_JANELA
    pintar(t, R((jx0 - 24, jy0 - 70, jx1 + 24, jy1 + 22)), (214, 208, 194), tex="madeira", seed=68, ao=0.2, contorno=3, var=0.08)
    vista(t, (jx0, jy0 - 52, jx1, jy0 + 16), "noite", seed=69, poste=(jx1 - 60, jy0 - 40))
    lona_estatica(t, (jx0, jy0, jx1, jy1), seed=70, brilho=0.0, cadeado=True)
    for lado in (-1, 1):
        xb = jx0 - 36 if lado < 0 else jx1 + 36
        pintar(t, P([(xb, 100), (xb + lado * 150, 100), (xb + lado * 110, jy1 + 150), (xb - lado * 8, jy1 + 170)]), (186, 150, 130), cor2=(140, 108, 96),
               tex="tecido", seed=71 + lado, ao=0.3, contorno=2, var=0.18, lado=0.3 * lado)
    pintar(t, R((jx0 - 200, 82, jx1 + 200, 106), 6), (70, 52, 40), tex="madeira", ao=0.1, contorno=2)
    luz(t, (jx0 + jx1) / 2, 380, 300, (255, 170, 80), 0.12, ry=360)
    # cama de casal vista do pé: cabeceira alta de madeira, colcha, dois travesseiros, mesinhas
    cx0, cx1 = PA_CAMA
    sombra(t, R((cx0 - 30, 420, cx1 + 30, 1010)), 20, 12, 30, 0.4)
    pintar(t, R((cx0 + 10, 430, cx1 - 10, 724), 12), (104, 70, 48), cor2=(84, 56, 40), tex="madeira", seed=74, grad=(1.08, 0.84), ao=0.35, contorno=3, var=0.12, gasto=0.3)
    for k in range(4):
        pintar(t, R((cx0 + 50 + k * 205, 480, cx0 + 215 + k * 205, 690), 8), (90, 60, 42), tex="madeira", seed=75 + k, grad=(0.9, 1.0), ao=0.5, contorno=2)
    pintar(t, P([(cx0 + 16, 724), (cx1 - 16, 724), (cx1 + 10, 900), (cx0 - 10, 900)]), (160, 126, 140), cor2=(130, 98, 116), tex="tecido", seed=79, ao=0.3, contorno=3, var=0.14)   # colcha (topo)
    pintar(t, R((cx0 - 10, 900, cx1 + 10, 1010)), (150, 114, 130), cor2=(112, 80, 98), tex="tecido", seed=80, ao=0.4, contorno=3, var=0.14)                                   # colcha pendurada
    for (a, b) in PA_TRAVESS:
        pintar(t, R((a, 690, b, 770), 26), (236, 230, 226), tex="tecido", seed=int(a), ao=0.3, contorno=3)
    # os montes de cobertor por cima dos dois (a camada "pais_cobertor" sai daqui)
    for (a, b) in PA_TRAVESS:
        pintar(t, P([(a - 30, 868), (a + 20, 800), (b - 20, 794), (b + 40, 868), (b + 60, 940), (a - 50, 940)]), (118, 92, 130), cor2=(92, 68, 104), tex="tecido", seed=int(b), grad=(1.1, 0.85), ao=0.35, contorno=3, var=0.2)
    sombra(t, R((PA_MESA[0], 700, PA_MESA[1], 1010)), 12, 10, 16, 0.4)
    pintar(t, R((PA_MESA[0], 700, PA_MESA[1], 1010)), (130, 90, 62), tex="madeira", seed=84, ao=0.3, contorno=3, var=0.12, gasto=0.3)
    pintar(t, R((PA_MESA[0] + 14, 730, PA_MESA[1] - 14, 850), 6), (112, 78, 54), tex="madeira", seed=85, grad=(0.92, 1.0), ao=0.5, contorno=2)
    pintar(t, E((PA_MESA[0] + 62, 780, PA_MESA[0] + 86, 804)), (206, 176, 90), tex="metal", ao=0.2, contorno=2)
    chaveiro(t, PA_CHAVEIRO[0], PA_CHAVEIRO[1] - 28, 0.55, faltando=True, seed=3)
    sombra(t, R((1880, 720, 2060, 1010)), 12, 10, 16, 0.4)
    pintar(t, R((1880, 720, 2040, 1010)), (130, 90, 62), tex="madeira", seed=86, ao=0.3, contorno=3, var=0.12, gasto=0.3)
    pintar(t, R((1894, 750, 2026, 870), 6), (112, 78, 54), tex="madeira", seed=87, grad=(0.92, 1.0), ao=0.5, contorno=2)
    abajur(t, PA_ABAJUR[0] - 20, PA_ABAJUR[1] + 12, alt=210, seed=88, cor=(214, 190, 160), forte=0.0)       # apagado (a luz entra por overlay quando acende)
    # relógio de parede (os ponteiros são overlay)
    rx, ry, rr = PA_RELOGIO
    sombra(t, E((rx - rr, ry - rr, rx + rr, ry + rr)), 6, 8, 8, 0.4)
    pintar(t, E((rx - rr - 10, ry - rr - 10, rx + rr + 10, ry + rr + 10)), (90, 62, 44), tex="madeira", seed=89, ao=0.3, contorno=3)
    pintar(t, E((rx - rr, ry - rr, rx + rr, ry + rr)), (236, 230, 214), ao=0.2, contorno=2, var=0.05)
    linhas(t, lambda d: [d.line((rx + math.sin(math.radians(k * 30)) * rr * 0.82, ry - math.cos(math.radians(k * 30)) * rr * 0.82,
                                rx + math.sin(math.radians(k * 30)) * rr * 0.94, ry - math.cos(math.radians(k * 30)) * rr * 0.94), fill=(40, 30, 26, 255), width=4) for k in range(12)])
    # quadros e crucifixo? só fotos da família e um espelho
    quadro_foto(t, (1160, 160, 1360, 320), seed=90)
    quadro_foto(t, (1560, 150, 1740, 300), seed=91, moldura=(70, 56, 44))
    # guarda-roupa de portas fechadas, puxadores de metal
    ax0, ay0, ax1, ay1 = PA_ARMARIO
    sombra(t, R((ax0, ay0, ax1, ay1)), 14, 10, 20, 0.4)
    pintar(t, R((ax0, ay0, ax1, ay1)), (112, 78, 54), cor2=(90, 62, 44), tex="madeira_v", seed=92, grad=(1.08, 0.84), ao=0.35, contorno=3, var=0.12, gasto=0.3)
    for k in range(2):
        xa = ax0 + 24 + k * 238
        pintar(t, R((xa, ay0 + 30, xa + 214, ay1 - 30), 6), (102, 70, 48), tex="madeira_v", seed=93 + k, grad=(1.0, 0.9), ao=0.5, contorno=2)
    for xx in (ax0 + 224, ax0 + 262):
        pintar(t, R((xx, 520, xx + 10, 640)), (206, 176, 90), tex="metal", ao=0.2, contorno=2)
    # poste lá fora ilumina a lona e a cortina; luar; grade de cor
    luz(t, 1390, 520, 560, (255, 170, 90), 0.08, ry=420)
    luz(t, (jx0 + jx1) / 2, 560, 300, (130, 150, 235), 0.1, ry=300)
    finaliza(t, "pais25_fundo", esc=0.62, cor=(0.88, 0.92, 1.1), seed=152)
    # primeiro plano: a quina da porta e um abajur apagado, desfocados
    c = Camada()
    pintar(c.t, R((-60, 120, 70, H + 40), 0, WW), (70, 56, 44), tex="madeira_v", seed=95, lado=-0.4, ao=0.35, contorno=3, var=0.14)
    c.m(R((-60, 120, 70, H + 40), 0, WW))
    pintar(c.t, R((2230, 960, 2500, H + 140), 60, WW), (66, 48, 58), tex="tecido", seed=96, lado=0.4, ao=0.35, contorno=3, var=0.16)
    c.m(R((2230, 960, 2500, H + 140), 60, WW))
    c.salvar("pais25_frente", lambda tt: (escurecer(tt, 0.4, (0.86, 0.9, 1.1)), grade(tt)), blur=7)
    # cobertor por cima dos dois dorminhocos (pixels do próprio cenário)
    m = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m)
    for (a, b) in PA_TRAVESS:
        md.polygon([(a - 30, 868), (a + 20, 800), (b - 20, 794), (b + 40, 868), (b + 60, 940), (a - 50, 940)], fill=255)
    md.rectangle((PA_CAMA[0] - 10, 900, PA_CAMA[1] + 10, 1010), fill=255)
    extrair("pais25_fundo", m, "pais_cobertor")


# ================================================================== SALA (porta da frente, telefone, janela da frente com lona, sofá vermelho)
SA_PISO = 880
SA_CORREDOR = (60, 200, 300, 880)
SA_PORTA = (400, 200, 660, 880)
SA_MESA_TEL = (700, 860)               # mesinha do telefone (x0, x1)
SA_JANELA = (960, 160, 1400, 780)      # vidro da janela da frente (a lona cobre isto)
SA_SOFA = (1480, 2290, 540, 800, 1010)  # x0, x1, topo do encosto, assento (quadril de quem senta), base
SA_MESINHA = (1010, 1350, 1052)        # centro: x0, x1, tampo
SA_CHAO = 1150                         # pés de quem está na sala


def _sala_base(modo):
    manha = modo == "manha"
    t = Tela(W, H, (40, 36, 40))
    parede(t, (0, 0, W, SA_PISO), (170, 160, 134) if not manha else (206, 190, 150), (136, 128, 108) if not manha else (176, 160, 124), seed=101, escala=1.2)
    pintar(t, R((0, 640, W, SA_PISO)), (104, 74, 52), tex="madeira_v", seed=102, grad=(1.0, 0.82), ao=0.0, contorno=0, var=0.14, gasto=0.28)
    linhas(t, lambda d: [d.line((0, 640, W, 640), fill=(58, 38, 26, 255), width=8), d.line((0, 60, W, 60), fill=(40, 36, 34, 255), width=6)])
    sanca(t, 60, (84, 78, 72))
    piso_madeira(t, SA_PISO, (130, 90, 60), seed=104, vp=(1344, 430))
    pintar(t, P([(860, 1000), (2000, 1000), (2260, 1260), (640, 1260)]), (70, 90, 110), cor2=(52, 68, 88), tex="tapete", seed=105, escala=0.9, ao=0.25, contorno=2, var=0.2, gasto=0.3)
    pintar(t, P([(1000, 1030), (1900, 1030), (2100, 1230), (800, 1230)]), (138, 102, 80), cor2=(110, 78, 60), tex="tapete", seed=106, escala=0.8, ao=0.0, contorno=0, var=0.14)
    # abertura escura do corredor (de onde vêm os pais), com a luz fraca do abajur do fundo
    cx0, cy0, cx1, cy1 = SA_CORREDOR
    pintar(t, R((cx0 - 22, cy0 - 22, cx1 + 22, cy1)), (214, 208, 194), tex="madeira_v", seed=107, ao=0.25, contorno=3, var=0.08)
    pintar(t, R((cx0, cy0, cx1, cy1)), (24, 26, 38), cor2=(14, 14, 22), ao=0, contorno=0, var=0.05)
    pintar(t, R((cx0 + 30, 640, cx0 + 150, cy1)), (40, 34, 40), ao=0.1, contorno=2, var=0.1)
    pintar(t, P([(cx0 + 56, 590), (cx0 + 124, 590), (cx0 + 140, 640), (cx0 + 40, 640)]), (232, 192, 134), ao=0.1, contorno=1)
    luz(t, cx0 + 90, 612, 80, (255, 180, 100), 0.4)
    quadro_foto(t, (cx0 + 150, 320, cx0 + 220, 400), seed=108)
    # porta da frente: madeira escura, olho mágico, corrente, e a luz do poste entrando pela fresta embaixo
    px0, py0, px1, py1 = SA_PORTA
    pintar(t, R((px0 - 24, py0 - 24, px1 + 24, py1)), (214, 208, 194), tex="madeira_v", seed=109, ao=0.25, contorno=3, var=0.08)
    pintar(t, R((px0, py0, px1, py1)), (84, 54, 38), cor2=(62, 40, 28), tex="madeira_v", seed=110, grad=(1.08, 0.84), ao=0.3, contorno=3, var=0.14, gasto=0.35)
    for yy in (py0 + 50, py0 + 360):
        pintar(t, R((px0 + 26, yy, px1 - 26, yy + 270), 6), (72, 46, 32), tex="madeira_v", seed=111, grad=(0.9, 1.0), ao=0.5, contorno=2)
    pintar(t, E((px1 - 60, 540, px1 - 38, 562)), (200, 170, 90), tex="metal", ao=0.2, contorno=2)
    pintar(t, E((px0 + 126, 330, px0 + 140, 344)), (200, 200, 210), tex="metal", ao=0.1, contorno=1)
    pintar(t, R((px1 - 74, 470, px1 - 22, 480)), (180, 180, 190), tex="metal", ao=0.1, contorno=1)
    pintar(t, R((px0 + 4, py1 - 8, px1 - 4, py1 + 2)), (255, 200, 120), ao=0, contorno=0, var=0)           # fresta de luz do poste
    luz(t, (px0 + px1) / 2, py1 + 6, 150, (255, 170, 80), 0.35, ry=30)
    # mesinha com o telefone fixo e o abajur aceso
    mx0, mx1 = SA_MESA_TEL
    sombra(t, R((mx0, 700, mx1, 880)), 12, 10, 16, 0.4)
    pintar(t, R((mx0, 700, mx1, 880)), (116, 80, 56), tex="madeira", seed=112, ao=0.3, contorno=3, var=0.12, gasto=0.3)
    pintar(t, R((mx0 + 12, 722, mx1 - 12, 800), 6), (100, 68, 48), tex="madeira", seed=113, grad=(0.92, 1.0), ao=0.5, contorno=2)
    pintar(t, R((mx0 + 16, 666, mx0 + 112, 700), 10), (236, 224, 196), tex="metal", ao=0.3, contorno=2, var=0.06)                               # base do telefone
    pintar(t, R((mx0 + 26, 650, mx0 + 102, 668), 8), (216, 204, 176), ao=0.3, contorno=2)
    for q in range(3):
        for r_ in range(3):
            pintar(t, E((mx0 + 36 + q * 18, 676 + r_ * 8, mx0 + 46 + q * 18, 684 + r_ * 8)), (60, 54, 48), ao=0, contorno=0, var=0)
    abajur(t, mx1 - 36, 700, alt=190, seed=114, forte=0.5)
    # janela da frente: o vidro com a rua lá fora (poste laranja, neblina, árvores, lua), moldura, peitoril, cortina curta
    jx0, jy0, jx1, jy1 = SA_JANELA
    pintar(t, R((jx0 - 30, jy0 - 30, jx1 + 30, jy1 + 30)), (226, 220, 206), tex="madeira", seed=115, ao=0.2, contorno=3, var=0.08)
    vista(t, (jx0, jy0, jx1, jy1), "manha" if manha else "noite", seed=116, poste=(jx1 - 36, jy0 + 130))
    for box in (((jx0 + jx1) / 2 - 7, jy0, (jx0 + jx1) / 2 + 7, jy1), (jx0, (jy0 + jy1) / 2 - 5, jx1, (jy0 + jy1) / 2 + 5)):
        pintar(t, R(box), (226, 220, 206), ao=0.1, contorno=2, var=0.08)
    pintar(t, R((jx0 - 60, jy1 + 22, jx1 + 60, jy1 + 48), 4), (200, 192, 176), tex="madeira", seed=117, ao=0.15, contorno=2)
    pintar(t, R((jx0 - 160, jy0 - 70, jx1 + 160, jy0 - 46), 6), (60, 44, 34), tex="madeira", ao=0.1, contorno=2)
    for lado in (-1, 1):
        xb = jx0 - 40 if lado < 0 else jx1 + 40
        pintar(t, P([(xb, jy0 - 60), (xb + lado * 160, jy0 - 60), (xb + lado * 110, jy1 + 130), (xb - lado * 10, jy1 + 150)]), (170, 140, 110), cor2=(130, 100, 80),
               tex="tecido", seed=118 + lado, ao=0.3, contorno=2, var=0.18, lado=0.3 * lado)
    if manha:                                                                         # lona recolhida: só o rolo no alto e o cordão
        pintar(t, R((jx0 - 12, jy0 - 24, jx1 + 12, jy0 + 30), 18), (86, 98, 84), tex="tecido", seed=119, grad=(1.1, 0.8), ao=0.35, contorno=3)
        linhas(t, lambda d: d.line((jx1 + 18, jy0 + 20, jx1 + 18, jy1 - 120), fill=(200, 196, 180, 255), width=4))
        pintar(t, E((jx1 + 8, jy1 - 126, jx1 + 28, jy1 - 100)), (200, 196, 180), ao=0.1, contorno=1)
    # estante com porta-retratos e livros, quadro da família na parede
    quadro_foto(t, (1620, 140, 1900, 330), seed=120)
    pintar(t, R((1480, 440, 2250, 462)), (110, 76, 52), tex="madeira", seed=121, ao=0.3, contorno=3)
    for k, cor in enumerate(((180, 60, 60), (60, 100, 160), (210, 170, 60), (90, 140, 90), (160, 90, 140), (200, 120, 70), (70, 80, 120))):
        pintar(t, R((1500 + k * 34, 440 - 60 - (k % 3) * 10, 1530 + k * 34, 440)), cor, tex="papel", seed=122 + k, ao=0.3, contorno=2, var=0.14)
    quadro_foto(t, (1830, 360, 1920, 440), seed=123)
    quadro_foto(t, (1950, 370, 2030, 440), seed=124, moldura=(70, 56, 44))
    pintar(t, E((2100, 392, 2150, 440)), (206, 120, 90), tex="reboco", seed=125, ao=0.3, contorno=2, var=0.2)                                   # vasinho
    # sofá vermelho grande
    sx0, sx1, stop, sas, sbase = SA_SOFA
    sombra(t, R((sx0, stop, sx1, sbase)), 14, 14, 24, 0.45)
    pintar(t, R((sx0 + 70, stop, sx1 - 70, sas + 60), 34), (176, 36, 42), cor2=(130, 26, 34), tex="tecido", seed=126, ao=0.3, contorno=3, var=0.14)                  # encosto
    lc = (sx1 - sx0 - 280) / 3
    for k in range(3):
        cxa = sx0 + 140 + k * lc
        pintar(t, R((cxa + 8, stop + 40, cxa + lc - 8, sas + 20), 26), (190, 44, 50), cor2=(142, 30, 38), tex="tecido", seed=127 + k, ao=0.35, contorno=2, var=0.12)
        pintar(t, R((cxa + 4, sas, cxa + lc - 4, 940), 22), (184, 40, 46), cor2=(136, 28, 36), tex="tecido", seed=130 + k, ao=0.38, contorno=3, var=0.12)       # assento
    pintar(t, R((sx0 + 70, 940, sx1 - 70, sbase - 30), 10), (150, 28, 34), cor2=(112, 22, 28), tex="tecido", seed=134, ao=0.4, contorno=3)                            # base
    for xa in (sx0, sx1 - 110):
        pintar(t, R((xa, sas - 80, xa + 110, sbase - 16), 36), (160, 30, 38), cor2=(116, 22, 30), tex="tecido", seed=135, lado=0.4, ao=0.4, contorno=3, var=0.12)    # braços
    for xp in (sx0 + 36, sx1 - 70):
        pintar(t, R((xp, sbase - 22, xp + 26, sbase + 6)), (50, 34, 24), ao=0.2, contorno=2)
    pintar(t, P([(sx0 + 150, stop + 80), (sx0 + 300, stop + 70), (sx0 + 330, sas + 14), (sx0 + 130, sas + 20)]), (214, 168, 70), cor2=(172, 126, 50), tex="tecido", seed=136,
           ao=0.3, contorno=2, var=0.18)                                                                                                           # manta mostarda no encosto
    pintar(t, R((sx1 - 330, sas - 120, sx1 - 220, sas + 10), 26), (40, 74, 120), tex="tecido", seed=137, ao=0.35, contorno=2, var=0.14)                              # almofada
    planta(t, 2500, SA_PISO + 30, 460, vaso=(150, 90, 60), seed=138)
    # mesinha de centro de madeira com tampo de vidro; o chaveiro entra por overlay na cena final
    m0, m1, mt = SA_MESINHA
    sombra(t, R((m0, mt, m1, 1150)), 10, 14, 16, 0.4)
    pintar(t, R((m0, mt, m1, mt + 26), 6), (120, 84, 58), tex="madeira", seed=139, ao=0.3, contorno=3, var=0.12)
    for xp in (m0 + 14, m1 - 40):
        pintar(t, R((xp, mt + 26, xp + 26, 1150)), (100, 68, 48), tex="madeira_v", seed=140, ao=0.3, contorno=2)
    pintar(t, R((m0 + 10, mt - 8, m1 - 10, mt)), (190, 210, 220), ao=0, contorno=0, var=0.04)
    pintar(t, R((m0 + 40, mt - 22, m0 + 104, mt - 6), 4), (210, 190, 140), tex="papel", seed=141, ao=0.2, contorno=2)                              # revista
    # luzes
    if manha:
        luz(t, (jx0 + jx1) / 2, 520, 620, (255, 214, 150), 0.38, ry=520)
        luz(t, (jx0 + jx1) / 2, 1040, 520, (255, 220, 160), 0.3, ry=170)
    else:
        luz(t, (jx0 + jx1) / 2, 600, 360, (255, 170, 90), 0.1, ry=420)
        luz(t, 1500, 700, 520, (255, 170, 100), 0.08, ry=420)
        luz(t, cx0 + 120, 760, 260, (255, 190, 120), 0.18, ry=300)
        luz(t, 1180, 1100, 420, (255, 180, 110), 0.1, ry=110)
    return t


def sala25():
    t = _sala_base("noite")
    finaliza(t, "sala25_fundo", esc=0.6, cor=(0.88, 0.92, 1.1), seed=153)
    sx0, sx1, stop, sas, sbase = SA_SOFA
    extrair("sala25_fundo", R((sx0 + 100, sas + 6, sx1 - 110, sbase + 6)), "sala_sofa_frente")
    # primeiro plano: folhas de uma planta à esquerda e o encosto de uma poltrona à direita, desfocados
    c = Camada()
    ms = []
    for k in range(9):
        ang = -math.pi / 2 + (k - 4) * 0.3
        L = 640 * (0.6 + 0.4 * (k % 3) / 2)
        bx, by = -40, H + 60
        tx, ty = bx + math.cos(ang) * L * 0.5, by + math.sin(ang) * L
        nx, ny = -math.sin(ang) * 40, math.cos(ang) * 40
        m = P([(bx, by), ((bx + tx) / 2 + nx, (by + ty) / 2 + ny), (tx, ty), ((bx + tx) / 2 - nx, (by + ty) / 2 - ny)], WW)
        pintar(c.t, m, (40 + k * 4, 96 + k * 4, 60), ao=0.25, contorno=2, var=0.2)
        c.m(m)
    pol = R((2180, 920, 2420, H + 120), 70, WW)
    pintar(c.t, pol, (92, 40, 44), cor2=(60, 26, 30), tex="tecido", seed=91, lado=-0.4, ao=0.35, contorno=3, var=0.16)
    c.m(pol)
    c.salvar("sala25_frente", lambda tt: (escurecer(tt, 0.5, (0.86, 0.9, 1.1)), grade(tt)), blur=7)


def sala_manha():
    """a sala de manhã (painel 2304x1296): o sol dourado na janela da frente, a lona recolhida"""
    t = _sala_base("manha")
    finaliza(t, "sala_manha", esc=0.9, cor=(1.0, 0.98, 0.96), bl=(200, 34, 0.5), vig=0.25, seed=154, painel=True)


# ================================================================== INSERTOS: janelas com lona, relógio da cozinha
def _insert_janela(nome, tipo):
    """a janela da casa (sala, cozinha ou banheiro) em plano fechado: lona grossa, trava e cadeadinho do tamanho de um diário"""
    t = Tela(W, H, (40, 36, 40))
    if tipo == "sala":
        parede(t, (0, 0, W, 1100), (170, 160, 134), (130, 122, 104), seed=201, escala=1.5)
        pintar(t, R((0, 1000, W, H)), (130, 90, 60), tex="madeira", seed=202, grad=(0.8, 0.95), ao=0, contorno=0, var=0.16)
    elif tipo == "cozinha":
        pintar(t, R((0, 0, W, H)), (214, 212, 196), cor2=(190, 192, 176), tex="reboco", seed=203, ao=0, contorno=0, var=0.1)
        linhas(t, lambda d: [d.line((x, 0, x, H), fill=(170, 172, 158, 200), width=3) for x in range(0, W, 90)] + [d.line((0, y, W, y), fill=(170, 172, 158, 200), width=3) for y in range(0, H, 90)])
    else:
        pintar(t, R((0, 0, W, H)), (150, 196, 210), cor2=(120, 168, 186), tex="reboco", seed=204, ao=0, contorno=0, var=0.1)
        linhas(t, lambda d: [d.line((x, 0, x, H), fill=(110, 150, 164, 200), width=3) for x in range(0, W, 80)] + [d.line((0, y, W, y), fill=(110, 150, 164, 200), width=3) for y in range(0, H, 80)])
    box = {"sala": (860, 150, 1440, 860), "cozinha": (640, 240, 1580, 720), "banheiro": (1020, 150, 1320, 500)}[tipo]
    moldura_janela(t, box, esp=24)
    lona_estatica(t, box, seed=205 + len(tipo), brilho=0.0)
    luz(t, 1150, 500, 520, (255, 170, 80), 0.12 if tipo == "sala" else 0.06, ry=520)
    if tipo == "sala":                                       # abajur ao lado e o cantinho do sofá
        abajur(t, 520, 880, alt=240, seed=206, forte=0.5)
        pintar(t, R((380, 880, 660, 1010), 6), (110, 76, 54), tex="madeira", seed=207, ao=0.3, contorno=3)
    elif tipo == "cozinha":
        pintar(t, R((1700, 420, 2100, 830)), (240, 240, 232), tex="metal", seed=208, ao=0.3, contorno=3, var=0.06)                        # geladeira
        pintar(t, R((2080, 480, 2100, 660)), (150, 152, 158), tex="metal", ao=0.1, contorno=2)
        pintar(t, R((0, 820, W, H)), (160, 150, 132), tex="madeira", seed=209, ao=0.3, contorno=3)                                        # bancada
        pintar(t, R((1200, 800, 1480, 860), 14), (190, 194, 202), tex="metal", seed=210, ao=0.3, contorno=3)                                 # pia
        pintar(t, R((1330, 740, 1344, 806)), (170, 174, 184), tex="metal", ao=0.1, contorno=2)                                              # torneira
        pintar(t, R((1290, 732, 1344, 746), 6), (170, 174, 184), tex="metal", ao=0.1, contorno=2)
        pintar(t, R((260, 700, 460, 820), 12), (170, 174, 184), tex="metal", seed=210, ao=0.3, contorno=3)                                   # panela
        pintar(t, R((240, 680, 480, 706), 8), (140, 144, 154), tex="metal", ao=0.3, contorno=2)
        for k in range(4):                                                                                                                   # utensílios pendurados
            pintar(t, R((1640 + k * 50, 300, 1650 + k * 50, 420 + (k % 2) * 40)), (150, 154, 162), tex="metal", ao=0.1, contorno=2)
        luz(t, 1150, 60, 320, (255, 214, 160), 0.3, ry=240)
    else:
        pintar(t, R((1500, 760, 1900, 1296)), (236, 236, 240), tex="metal", seed=211, ao=0.3, contorno=3, var=0.05)                         # pia
        pintar(t, R((1560, 700, 1840, 770), 30), (230, 230, 236), tex="metal", ao=0.25, contorno=3)
        pintar(t, R((1690, 620, 1710, 700)), (190, 194, 202), tex="metal", ao=0.1, contorno=2)
        pintar(t, R((1560, 300, 1840, 580), 14), (190, 214, 226), tex="metal", ao=0.3, contorno=3, var=0.08)                                # espelho
        pintar(t, R((140, 700, 760, 1296), 40), (232, 232, 238), tex="metal", seed=212, ao=0.3, contorno=3, var=0.05)                       # banheira
        pintar(t, R((190, 740, 710, 1000), 30), (200, 214, 226), tex="metal", ao=0.3, contorno=2)
        linhas(t, lambda d: d.line((300, 150, 300, 640), fill=(210, 210, 220, 255), width=10))                                                # cano do chuveiro
    finaliza(t, nome, esc=0.78, cor=(0.88, 0.92, 1.1), seed=155, painel=True)


def jan_sala():
    _insert_janela("jan_sala", "sala")
    c = Camada()                                              # encosto do sofá vermelho em primeiro plano, desfocado
    sf = P([(-200, 1300), (-120, 1000), (320, 920), (560, 1010), (640, 1300)], WW)
    pintar(c.t, sf, (176, 36, 42), cor2=(110, 22, 28), tex="tecido", seed=230, lado=0.4, ao=0.35, contorno=3, var=0.16)
    c.m(sf)
    sf2 = P([(1700, 1300), (1760, 1100), (2200, 1040), (2400, 1300)], WW)
    pintar(c.t, sf2, (160, 30, 38), cor2=(100, 20, 26), tex="tecido", seed=231, lado=-0.4, ao=0.35, contorno=3, var=0.16)
    c.m(sf2)
    c.salvar("jan_sofa_frente", lambda tt: (escurecer(tt, 0.6, (0.9, 0.92, 1.1)), grade(tt)), blur=9)


def pais_full():
    """o quarto dos pais como painel (2304x1296) pra entrar de inserto em outra cena"""
    Image.open(os.path.join(OUT, "pais25_fundo.png")).convert("RGB").crop((0, 0, WW, H)).save(os.path.join(OUT, "pais_full.png"))
    print("ok pais_full")


def jan_cozinha():
    _insert_janela("jan_cozinha", "cozinha")


def jan_banheiro():
    _insert_janela("jan_banheiro", "banheiro")


def cozinha_rel():
    """a parede da cozinha com o relógio redondo (os ponteiros são overlay: 4:12 e depois 5:30) e a lâmpada pendurada"""
    t = Tela(W, H, (40, 36, 40))
    pintar(t, R((0, 0, W, 900)), (206, 208, 190), cor2=(180, 184, 168), tex="reboco", seed=221, ao=0, contorno=0, var=0.1, gasto=0.3)
    linhas(t, lambda d: [d.line((x, 0, x, 900), fill=(160, 164, 150, 190), width=3) for x in range(0, W, 90)] + [d.line((0, y, W, y), fill=(160, 164, 150, 190), width=3) for y in range(0, 900, 90)])
    pintar(t, R((0, 900, W, H)), (150, 128, 100), tex="madeira", seed=222, grad=(0.8, 1.0), ao=0, contorno=0, var=0.16)
    pintar(t, R((0, 840, W, 910)), (176, 150, 116), tex="madeira", seed=223, ao=0.2, contorno=3)
    rx, ry, rr = 1152, 440, 220
    sombra(t, E((rx - rr, ry - rr, rx + rr, ry + rr)), 10, 14, 12, 0.45)
    pintar(t, E((rx - rr - 20, ry - rr - 20, rx + rr + 20, ry + rr + 20)), (190, 60, 56), tex="metal", seed=224, ao=0.3, contorno=3, var=0.08)
    pintar(t, E((rx - rr, ry - rr, rx + rr, ry + rr)), (242, 238, 224), ao=0.25, contorno=2, var=0.05)
    linhas(t, lambda d: [d.line((rx + math.sin(math.radians(k * 6)) * rr * (0.82 if k % 5 == 0 else 0.9), ry - math.cos(math.radians(k * 6)) * rr * (0.82 if k % 5 == 0 else 0.9),
                                 rx + math.sin(math.radians(k * 6)) * rr * 0.95, ry - math.cos(math.radians(k * 6)) * rr * 0.95), fill=(40, 30, 28, 255), width=8 if k % 5 == 0 else 3) for k in range(60)])
    f = font("Bold", 60)
    linhas(t, lambda d: [d.text((rx + math.sin(math.radians(n * 30)) * rr * 0.68, ry - math.cos(math.radians(n * 30)) * rr * 0.68), str(n), font=f, fill=(40, 30, 28, 255), anchor="mm") for n in range(1, 13)])
    pintar(t, R((1760, 480, 2110, 840)), (240, 240, 232), tex="metal", seed=225, ao=0.3, contorno=3, var=0.06)                                    # geladeira
    pintar(t, R((2090, 540, 2110, 720)), (150, 152, 158), tex="metal", ao=0.1, contorno=2)
    pintar(t, R((260, 700, 520, 840)), (120, 124, 130), tex="metal", seed=226, ao=0.3, contorno=3)                                                  # fogão
    pintar(t, R((300, 640, 480, 704), 10), (170, 174, 184), tex="metal", seed=227, ao=0.3, contorno=3)
    pintar(t, R((1520, 790, 1640, 846), 8), (240, 240, 244), ao=0.3, contorno=2)                                                                     # xícara
    linhas(t, lambda d: d.line((1152, 0, 1152, 100), fill=(30, 28, 26, 255), width=4))
    pintar(t, E((1128, 100, 1176, 150)), (255, 244, 200), ao=0, contorno=1, var=0)
    luz(t, 1152, 125, 120, (255, 220, 150), 0.7)
    luz(t, 1152, 440, 620, (255, 214, 160), 0.18, ry=520)
    finaliza(t, "cozinha_rel", esc=0.8, cor=(0.92, 0.94, 1.04), seed=156, painel=True)


# ================================================================== A RUA (dia: mudança do Caíque; tarde: a nova família) e a rua de noite (cartão de título)
RUA_CASA = (120, 800)        # casa do Caíque (x0, x1)


def _casa(t, x0, x1, base, alt, parede_cor, telha_cor, seed, porta=True):
    sombra(t, R((x0, base - alt, x1, base)), 18, 8, 22, 0.35)
    pintar(t, R((x0, base - alt, x1, base)), parede_cor, tex="reboco", seed=seed, grad=(1.05, 0.88), ao=0.3, contorno=3, var=0.14, gasto=0.5)
    mid = (x0 + x1) / 2
    pintar(t, P([(x0 - 30, base - alt + 6), (mid, base - alt - alt * 0.5), (x1 + 30, base - alt + 6)]), telha_cor, tex="tapete", seed=seed + 1, escala=0.5, grad=(1.1, 0.8),
           ao=0.3, contorno=3, var=0.18, gasto=0.4)
    if porta:
        pintar(t, R((x0 + (x1 - x0) * 0.62, base - alt * 0.62, x0 + (x1 - x0) * 0.8, base)), (110, 80, 54), tex="madeira_v", seed=seed + 2, ao=0.3, contorno=3)
    pintar(t, R((x0 + (x1 - x0) * 0.12, base - alt * 0.68, x0 + (x1 - x0) * 0.42, base - alt * 0.34)), (70, 86, 110), cor2=(120, 150, 180), ao=0.3, contorno=3)
    pintar(t, R((x0 + (x1 - x0) * 0.12 - 8, base - alt * 0.34, x0 + (x1 - x0) * 0.42 + 8, base - alt * 0.31)), (226, 220, 206), ao=0.2, contorno=2)
    linhas(t, lambda d: [d.line((x0 + (x1 - x0) * (0.12 + 0.3 * k / 3), base - alt * 0.68, x0 + (x1 - x0) * (0.12 + 0.3 * k / 3), base - alt * 0.34), fill=(226, 220, 206, 255), width=4) for k in range(1, 3)])


def rua(modo="dia"):
    dia = modo == "dia"
    t = Tela(W, H, (60, 60, 60))
    if dia:
        pintar(t, R((0, 0, W, 700)), (120, 176, 226), cor2=(226, 230, 232), ao=0, contorno=0, var=0.04)
    else:
        pintar(t, R((0, 0, W, 700)), (86, 112, 176), cor2=(252, 178, 112), ao=0, contorno=0, var=0.05)
    sx, sy = (1900, 230) if dia else (2200, 430)
    pintar(t, E((sx - 44, sy - 44, sx + 44, sy + 44)), (255, 250, 226), ao=0, contorno=0, var=0)
    luz(t, sx, sy, 300, (255, 230, 170) if dia else (255, 190, 110), 0.55, ry=260)
    rng = np.random.default_rng(300)
    for k in range(7):                                                  # nuvens
        cx_, cy_ = rng.uniform(100, 2500), rng.uniform(90, 360)
        for q in range(5):
            pintar(t, E((cx_ + q * 60 - 90, cy_ - 30 - (q % 2) * 18, cx_ + q * 60 + 50, cy_ + 34)), (244, 246, 250) if dia else (255, 214, 176), ao=0, contorno=0, var=0.06)
    for k, (cor, base, alt) in enumerate((((130, 156, 150), 640, 120), ((88, 126, 98), 690, 110))):           # morros e mata ao fundo
        cc = cor if dia else (int(cor[0] * 0.95), int(cor[1] * 0.8), int(cor[2] * 0.78))
        pintar(t, P(_silhueta(0, W, base + 40, alt, 310 + k, 60 - k * 20)), cc, ao=0, contorno=0, var=0.08)
        neblina(t, base - 30, base + 60, cor=(255, 240, 220) if dia else (255, 200, 150), k=0.2, seed=320 + k)
    # casas: a do Caíque à esquerda, duas outras à direita; muros baixos, poste de concreto
    base = 790
    _casa(t, RUA_CASA[0], RUA_CASA[1], base, 300, (224, 196, 122) if dia else (214, 176, 110), (176, 92, 62), 330)
    _casa(t, 1120, 1640, base, 250, (150, 190, 210), (150, 80, 56), 340)
    _casa(t, 1860, 2480, base, 280, (222, 160, 168), (166, 88, 60), 350)
    pintar(t, R((RUA_CASA[0] - 60, base - 70, RUA_CASA[1] + 40, base)), (214, 208, 190), tex="reboco", seed=360, ao=0.3, contorno=3, var=0.12, gasto=0.5)          # muro
    pintar(t, R((600, base - 130, 720, base)), (86, 100, 110), tex="metal", seed=361, ao=0.3, contorno=3, var=0.1)                                                 # portão
    linhas(t, lambda d: [d.line((x, base - 130, x, base), fill=(40, 46, 52, 255), width=5) for x in range(610, 720, 18)])
    pintar(t, R((1040, 240, 1066, base + 30)), (170, 166, 156), tex="reboco", seed=362, ao=0.3, contorno=3)                                                         # poste
    linhas(t, lambda d: [d.line((1053, 270, 700, 330), fill=(30, 30, 34, 255), width=3), d.line((1053, 270, 1500, 320), fill=(30, 30, 34, 255), width=3),
                         d.line((1053, 290, 1300, 350), fill=(30, 30, 34, 255), width=3)])
    # mangueira à direita (copas em camadas)
    pintar(t, R((2360, 380, 2392, base + 20)), (74, 52, 40), tex="madeira_v", seed=363, ao=0.3, contorno=3)
    for q, (dx, dy, rr) in enumerate(((0, 0, 190), (-130, 60, 150), (120, 70, 160), (-40, -80, 130), (60, 140, 120))):
        pintar(t, E((2376 + dx - rr, 360 + dy - rr * 0.8, 2376 + dx + rr, 360 + dy + rr * 0.8)), (46 + q * 6, 110 + q * 6, 56), ao=0.2, contorno=2, var=0.22)
    # calçada, meio-fio, rua de terra com marcas de pneu e pedras
    pintar(t, R((0, base, W, base + 100)), (186, 180, 164), tex="reboco", seed=364, grad=(1.05, 0.9), ao=0, contorno=0, var=0.1, gasto=0.4)
    pintar(t, R((0, base + 100, W, base + 120)), (150, 146, 134), ao=0.1, contorno=2, var=0.08)
    pintar(t, R((0, base + 120, W, H)), (172, 136, 98) if dia else (150, 112, 84), cor2=(132, 100, 70), tex="reboco", seed=365, escala=1.4, grad=(1.05, 0.8), ao=0, contorno=0, var=0.16, gasto=0.3)
    linhas(t, lambda d: [d.line((0, 1010 + k * 8, W, 1030 + k * 24), fill=(104, 78, 54, 90), width=18) for k in range(2)])
    for k in range(40):
        px_, py_ = rng.uniform(0, W), rng.uniform(base + 140, H)
        pintar(t, E((px_, py_, px_ + rng.uniform(8, 22), py_ + rng.uniform(5, 12))), (120, 96, 72), ao=0.1, contorno=0, var=0.15)
    if dia:
        # o caminhão de mudança visto de trás, com o baú aberto (caixas, colchão, um sofá enrolado em plástico) e as portas escancaradas
        tx0, tx1, tb, tt = 760, 1230, 900, 250
        sombra(t, R((tx0, tt, tx1, tb)), 24, 10, 28, 0.45)
        pintar(t, R((tx0, tt, tx1, tb - 90), 10), (216, 214, 206), cor2=(190, 188, 180), tex="metal", seed=370, grad=(1.06, 0.88), ao=0.35, contorno=3, var=0.12, gasto=0.5)
        pintar(t, R((tx0 + 30, tt + 30, tx1 - 30, tb - 130)), (28, 24, 24), cor2=(52, 44, 40), ao=0.2, contorno=3, var=0.05)
        for k, (bx, by, bw, bh, cc) in enumerate(((60, 290, 120, 110, (170, 128, 84)), (190, 330, 110, 70, (150, 110, 70)), (310, 260, 100, 140, (190, 146, 96)),
                                                   (80, 180, 150, 90, (160, 120, 80)), (250, 190, 130, 80, (178, 136, 90)))):
            pintar(t, R((tx0 + bx, tt + by, tx0 + bx + bw, tt + by + bh)), cc, tex="papel", seed=380 + k, ao=0.35, contorno=2, var=0.14)
        pintar(t, R((tx0 + 40, tt + 50, tx0 + 190, tt + 180), 18), (180, 190, 200), tex="tecido", seed=390, ao=0.3, contorno=2, var=0.2)          # sofá embrulhado
        pintar(t, R((tx0, tb - 130, tx1, tb - 70)), (60, 60, 66), tex="metal", seed=391, ao=0.3, contorno=3)                                            # para-choque
        pintar(t, R((tx0 + 190, tb - 118, tx0 + 280, tb - 84)), (230, 230, 220), ao=0.2, contorno=2)                                                    # placa
        for q, ch in enumerate("PQR3A57"):
            linhas(t, lambda d, q=q, ch=ch: d.text((tx0 + 198 + q * 11.5, tb - 101), ch, font=font("Bold", 20), fill=(20, 20, 40, 255), anchor="lm"))
        for xw in (tx0 + 20, tx1 - 130):
            pintar(t, R((xw, tb - 90, xw + 110, tb + 8), 12), (26, 26, 30), tex="reboco", seed=392, ao=0.3, contorno=3, var=0.06)
        pintar(t, P([(tx0, tt), (tx0 - 120, tt + 26), (tx0 - 120, tb - 130), (tx0, tb - 130)]), (200, 198, 190), tex="metal", seed=393, lado=0.4, ao=0.4, contorno=3)    # portas abertas
        pintar(t, P([(tx1, tt), (tx1 + 120, tt + 26), (tx1 + 120, tb - 130), (tx1, tb - 130)]), (196, 194, 186), tex="metal", seed=394, lado=-0.4, ao=0.4, contorno=3)
        # o carro da família, visto de trás (Caíque olha pela janela de trás)
        cx0, cx1, cb = 1500, 1960, 1010
        sombra(t, R((cx0, 640, cx1, cb)), 20, 10, 24, 0.45)
        pintar(t, P([(cx0 + 20, 770), (cx0 + 60, 650), (cx1 - 60, 650), (cx1 - 20, 770), (cx1, 900), (cx0, 900)]), (92, 102, 120), cor2=(66, 74, 92), tex="metal", seed=395,
               grad=(1.1, 0.8), ao=0.35, contorno=3, var=0.1, gasto=0.4)
        pintar(t, P([(cx0 + 66, 756), (cx0 + 98, 668), (cx1 - 98, 668), (cx1 - 66, 756)]), (24, 26, 34), cor2=(44, 48, 60), ao=0.2, contorno=3, var=0.05)       # janela de trás
        pintar(t, R((cx0 - 4, 880, cx1 + 4, cb - 24), 14), (70, 76, 90), tex="metal", seed=396, ao=0.35, contorno=3)                                          # para-choque
        pintar(t, R((cx0 + 170, 840, cx1 - 170, 886), 6), (230, 230, 220), ao=0.2, contorno=2)
        for q, ch in enumerate("OKT4B19"):
            linhas(t, lambda d, q=q, ch=ch: d.text((cx0 + 183 + q * 14.5, 864), ch, font=font("Bold", 24), fill=(20, 20, 40, 255), anchor="lm"))
        pintar(t, R((cx0 + 14, 780, cx0 + 74, 812), 6), (220, 40, 40), ao=0.2, contorno=2)
        pintar(t, R((cx1 - 74, 780, cx1 - 14, 812), 6), (220, 40, 40), ao=0.2, contorno=2)
        for xw in (cx0 + 30, cx1 - 100):
            pintar(t, R((xw, cb - 60, xw + 70, cb + 6), 10), (26, 26, 30), ao=0.3, contorno=3)
        luz(t, (cx0 + cx1) / 2, 720, 260, (255, 244, 220), 0.12, ry=120)
    else:
        # caixas de mudança na calçada da casa do Caíque e uma bicicleta encostada no muro
        for k, (bx, by, bw, bh, cc) in enumerate(((300, 900, 120, 90, (170, 128, 84)), (430, 930, 110, 70, (150, 110, 70)), (380, 840, 100, 70, (190, 146, 96)),
                                                   (110, 920, 130, 100, (160, 120, 80)))):
            sombra(t, R((bx, by, bx + bw, by + bh)), 10, 8, 10, 0.4)
            pintar(t, R((bx, by, bx + bw, by + bh)), cc, tex="papel", seed=400 + k, ao=0.35, contorno=2, var=0.14)
            linhas(t, lambda d, bx=bx, by=by, bw=bw: d.line((bx + bw / 2, by, bx + bw / 2, by + 26), fill=(120, 90, 56, 255), width=6))
    if dia:
        grade_ = dict(esc=0.98, cor=(1.0, 1.0, 1.0), seed=157)
    else:
        grade_ = dict(esc=0.94, cor=(1.04, 0.98, 0.9), seed=158)
    nome = "rua_dia" if dia else "rua_tarde"
    luz(t, 1300, 560, 900, (255, 230, 190) if dia else (255, 170, 90), 0.1, ry=500)
    finaliza(t, nome, bl=(200, 34, 0.4), vig=0.28, gr=3, painel=True, **grade_)
    if dia:
        # o carro, na frente do Caíque: pixels do próprio cenário, menos a janela de trás (aí vai só um vidro translúcido)
        m = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(m)
        md.polygon([(1520, 770), (1560, 650), (1900, 650), (1940, 770), (1960, 900), (1500, 900)], fill=255)
        md.rectangle((1496, 880, 1964, 1016), fill=255)
        md.polygon([(1566, 756), (1598, 668), (1862, 668), (1894, 756)], fill=0)
        md.rectangle((1500, 740, 1520, 790), fill=255)
        extrair("rua_dia", m, "rua_carro_frente")
        vid = Image.open(os.path.join(OUT, "rua_carro_frente.png"))
        g = Image.new("RGBA", vid.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        gd.polygon([(1566, 756), (1598, 668), (1862, 668), (1894, 756)], fill=(150, 175, 205, 70))
        gd.polygon([(1640, 668), (1700, 668), (1650, 756), (1590, 756)], fill=(255, 255, 255, 55))
        gd.polygon([(1740, 668), (1770, 668), (1730, 756), (1700, 756)], fill=(255, 255, 255, 38))
        vid.alpha_composite(g)
        vid.save(os.path.join(OUT, "rua_carro_frente.png"))


def rua_dia():
    rua("dia")


def rua_tarde():
    rua("tarde")


def titulo_fundo():
    """fundo do cartão de título: a rua à noite, poste laranja, lua, neblina, uma casa com a persiana de lona"""
    t = Tela(W, H, (20, 20, 30))
    vista(t, (0, 0, W, H), "noite", seed=500, poste=(1700, 420))
    _casa(t, 200, 900, 1040, 420, (110, 100, 118), (74, 52, 56), 510, porta=False)
    lona_estatica(t, (330, 760, 560, 960), seed=511)
    luz(t, 1660, 460, 520, (255, 170, 80), 0.3, ry=420)
    finaliza(t, "titulo_fundo", esc=1.5, cor=(0.88, 0.92, 1.1), vig=0.4, seed=159)



# ================================================================== O ARMÁRIO VISTO PELO VÃO DA PORTA (cena 6): guarda-roupa de quarto aberto, roupas, caixa de sapato
def vao_armario():
    """painel 2304x1296: o quarto dos pais no escuro e, no meio, o guarda-roupa aberto (cabides, roupas, prateleira, caixas) com uma luz fraca vinda do abajur"""
    t = Tela(W, H, (24, 20, 24))
    parede(t, (0, 0, W, 1040), (96, 88, 82), (70, 66, 64), seed=301, escala=1.0)
    piso_madeira(t, 1040, (92, 66, 48), seed=302, vp=(1344, 520), claro=0.9)
    sanca(t, 56, (60, 56, 54))
    ax0, ay0, ax1, ay1 = 980, 110, 2100, 1090
    sombra(t, R((ax0, ay0, ax1, ay1)), 18, 12, 26, 0.5)
    pintar(t, R((ax0, ay0, ax1, ay1)), (112, 78, 54), cor2=(84, 58, 42), tex="madeira_v", seed=303, grad=(1.05, 0.8), ao=0.4, contorno=3, var=0.12, gasto=0.3)
    ix0, iy0, ix1, iy1 = ax0 + 60, ay0 + 60, ax1 - 60, ay1 - 40
    pintar(t, R((ix0, iy0, ix1, iy1)), (36, 26, 24), cor2=(20, 14, 14), tex="madeira_v", seed=304, ao=0.5, contorno=3, var=0.08)           # interior
    pintar(t, R((ix0, iy0 + 120, ix1, iy0 + 134)), (150, 154, 160), tex="metal", ao=0.2, contorno=2)                                  # barra dos cabides
    pintar(t, R((ix0 + 30, iy0 + 20, ix1 - 30, iy0 + 100), 6), (170, 160, 150), tex="tecido", seed=305, ao=0.4, contorno=2, var=0.2)   # lençóis dobrados
    pintar(t, R((ix0, iy0 + 110, ix1, iy0 + 120)), (90, 62, 44), tex="madeira", seed=306, ao=0.2, contorno=2)                          # prateleira
    cores = [(70, 84, 120), (122, 70, 74), (86, 108, 86), (140, 122, 92), (64, 62, 86), (150, 100, 120), (90, 96, 104)]
    for k in range(13):
        cx = ix0 + 50 + k * 72
        cor = cores[k % 7]
        linhas(t, lambda d, cx=cx: d.line((cx, iy0 + 120, cx, iy0 + 150), fill=(170, 172, 178, 255), width=4))
        larg = 30 + (k * 7) % 14
        comp = 330 + (k * 37) % 120
        pintar(t, P([(cx - 7, iy0 + 150), (cx + 7, iy0 + 150), (cx + larg, iy0 + 196), (cx + larg + 12, iy0 + 150 + comp), (cx - larg - 12, iy0 + 150 + comp), (cx - larg, iy0 + 196)]), cor, tex="tecido", seed=310 + k,
               grad=(1.0, 0.7), ao=0.4, contorno=2, var=0.22)
    pintar(t, R((ix0, iy1 - 140, ix1, iy1)), (44, 32, 28), tex="madeira", seed=330, ao=0.3, contorno=2)                                # fundo do armário
    pintar(t, R((ix0 + 70, iy1 - 120, ix0 + 330, iy1 - 10)), (228, 222, 206), tex="papel", seed=331, ao=0.3, contorno=3, var=0.1)     # caixa de sapato
    pintar(t, R((ix0 + 62, iy1 - 138, ix0 + 340, iy1 - 108)), (196, 56, 56), tex="papel", seed=332, ao=0.3, contorno=3, var=0.1)
    pintar(t, R((ix0 + 400, iy1 - 90, ix0 + 560, iy1 - 10)), (176, 148, 112), tex="papel", seed=333, ao=0.3, contorno=3, var=0.1)    # outra caixa
    for xx in (ax0 - 20, ax1 - 40):                                                                                                    # as duas folhas da porta, abertas
        lado = -1 if xx < 1500 else 1
        bx = ax0 if lado < 0 else ax1
        pintar(t, P([(bx, ay0), (bx + lado * 150, ay0 + 40), (bx + lado * 150, ay1 - 30), (bx, ay1)]), (104, 72, 50), tex="madeira_v", seed=340 + lado, lado=lado * 0.3, ao=0.4, contorno=3)
    luz(t, 1500, 640, 520, (255, 190, 120), 0.34, ry=520)                                                                              # abajur do quarto, quente
    luz(t, 1500, 700, 220, (255, 210, 150), 0.18, ry=260)
    luz(t, 300, 300, 500, (110, 130, 215), 0.1, ry=420)                                                                                  # luar frio vindo da esquerda
    finaliza(t, "vao_armario", esc=0.62, cor=(0.9, 0.92, 1.08), vig=0.45, seed=160, painel=True)


def vao_frente():
    """a folha da porta entreaberta (borda de madeira escura com um filete de luz) e a escuridão dos lados: tudo em primeiro plano, por cima dos atores"""
    im = Image.new("RGBA", (WW, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gx = np.linspace(0, 1, WW, dtype=np.float32)
    al = np.clip((0.55 - gx) / 0.55, 0, 1) ** 1.2 * 235                                   # lado esquerdo no escuro
    al2 = np.clip((gx - 0.86) / 0.14, 0, 1) * 235                                         # lado direito no escuro
    A_ = np.tile(np.maximum(al, al2)[None, :], (H, 1)).astype(np.uint8)
    base = Image.fromarray(np.dstack([np.full((H, WW), 6, np.uint8), np.full((H, WW), 5, np.uint8), np.full((H, WW), 8, np.uint8), A_]), "RGBA")
    im.alpha_composite(base)
    d.polygon([(690, 0), (770, 0), (790, H), (700, H)], fill=(40, 28, 22, 255))               # a quina da porta
    d.polygon([(770, 0), (782, 0), (800, H), (790, H)], fill=(190, 140, 90, 200))             # o filete de luz na quina
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    im.save(os.path.join(OUT, "vao_frente.png"))
    print("ok vao_frente")

# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade); sprites: (nome, d, desfoque). Chão plano (d = 1): quem está na sala não "escorrega"
# em relação ao cenário quando a câmera anda; a paralaxe vem das camadas de primeiro plano (d < 1) e dos planos dos bonecos (d25).
_PLANO = ((0, 1.0), (H, 1.0))
C25 = dict(quarto=dict(fundo="quarto25_fundo", chao=_PLANO, sprites=(), desfoque=7),
           pais=dict(fundo="pais25_fundo", chao=_PLANO, sprites=(), desfoque=7),
           sala=dict(fundo="sala25_fundo", chao=_PLANO, sprites=(), desfoque=7))
TODOS = dict(vao_armario=vao_armario, vao_frente=vao_frente, quarto25=quarto25, pais25=pais25, sala25=sala25, sala_manha=sala_manha, jan_sala=jan_sala, jan_cozinha=jan_cozinha,
             jan_banheiro=jan_banheiro, pais_full=pais_full, cozinha_rel=cozinha_rel, rua_dia=rua_dia, rua_tarde=rua_tarde, titulo_fundo=titulo_fundo)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
