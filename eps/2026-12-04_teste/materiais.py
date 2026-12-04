# -*- coding: utf-8 -*-
"""Materiais pros cenários (feedback de 01/12/2026: "os objetos são apenas uma cor, parece desenho mal feito").
Cada objeto é pintado com: cor base + textura (madeira, reboco, tecido, papel de parede, metal, papel) + gradiente de luz
(de cima pra baixo / do lado da luz) + sombra nas bordas (oclusão) + contorno fino. Sombras projetadas e poças de luz à parte.
Tudo trabalha numa Tela (array float HxWx3) e só dentro da caixa de cada forma (rápido)."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LINE = (22, 16, 14)


class Tela:
    def __init__(self, W, H, cor=(0, 0, 0)):
        self.W, self.H = W, H
        self.a = np.zeros((H, W, 3), np.float32) + np.array(cor, np.float32)

    def salvar(self, path):
        Image.fromarray(np.clip(self.a, 0, 255).astype(np.uint8)).save(path)

    def rgba(self):
        return Image.fromarray(np.clip(self.a, 0, 255).astype(np.uint8)).convert("RGBA")


# ------------------------------------------------------------------ ruídos/texturas (cacheados por tamanho)
@lru_cache(maxsize=64)
def _ruido(h, w, cel, seed):
    rng = np.random.default_rng(abs(int(seed)))
    gh, gw = h // cel + 3, w // cel + 3
    a = (rng.random((gh, gw)) * 255).astype(np.uint8)
    im = Image.fromarray(a).resize((gw * cel, gh * cel), Image.BICUBIC).crop((cel, cel, cel + w, cel + h))
    return np.asarray(im, np.float32) / 255


def textura(tipo, h, w, seed=0, escala=1.0):
    """devolve um campo multiplicador ~1.0 (h x w) com o desenho do material"""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if tipo in ("madeira", "madeira_v"):   # veio reto e comprido (ruído esticado no sentido da fibra) + fibras finas
        vert = tipo == "madeira_v"
        L, C = (w, h) if vert else (h, w)        # L = atravessando a fibra, C = ao longo
        cel = max(4, int(26 * escala))
        n = _ruido(L, max(8, C // 12), cel, seed)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((C, L), Image.BICUBIC), np.float32) / 255
        idx = np.arange(L, dtype=np.float32)[:, None]
        veio = np.sin(idx / (5.5 * escala) + n * 2.2) * 0.5 + 0.5
        fib = _ruido(L, max(8, C // 30), 2, seed + 1)
        fib = np.asarray(Image.fromarray((fib * 255).astype(np.uint8)).resize((C, L), Image.BILINEAR), np.float32) / 255
        out = 0.88 + 0.1 * veio ** 3 + 0.08 * (fib - 0.5)
        return out.T if vert else out
    if tipo == "reboco":               # parede pintada: manchas grandes + grão fino
        g = _ruido(h, w, int(120 * escala), seed)
        m = _ruido(h, w, int(30 * escala), seed + 2)
        f = _ruido(h, w, 3, seed + 3)
        return 0.9 + 0.1 * g + 0.05 * m + 0.05 * (f - 0.5)
    if tipo == "tecido":               # trama
        f = _ruido(h, w, 2, seed)
        trama = (np.sin(xx * 1.7) * np.sin(yy * 1.7)) * 0.5 + 0.5
        dobra = _ruido(h, w, int(60 * escala), seed + 4)
        return 0.88 + 0.06 * trama + 0.12 * dobra + 0.05 * (f - 0.5)
    if tipo == "papel_parede":         # listras + florzinha repetida
        listra = ((xx // (46 * escala)) % 2) * 0.05
        mot = ((np.sin(xx / (11 * escala)) * np.sin(yy / (11 * escala))) > 0.82) * 0.07
        g = _ruido(h, w, int(140 * escala), seed)
        return 0.9 + listra + mot + 0.08 * g
    if tipo == "metal":
        g = _ruido(h, w, int(8 * escala), seed)
        return 0.9 + 0.2 * (yy / max(1, h)) * -1 + 0.08 * g + 0.15
    if tipo == "papel":
        f = _ruido(h, w, 2, seed)
        return 0.97 + 0.04 * (f - 0.5)
    if tipo == "tapete":               # desenho geométrico
        lo = (((xx // (30 * escala)) + (yy // (30 * escala))) % 2) * 0.08
        f = _ruido(h, w, 2, seed)
        return 0.9 + lo + 0.08 * (f - 0.5)
    return np.ones((h, w), np.float32)


# ------------------------------------------------------------------ máscaras
def _mask(W, H, desenha):
    m = Image.new("L", (W, H), 0)
    desenha(ImageDraw.Draw(m))
    return m


def mask_poly(W, H, pts):
    return _mask(W, H, lambda d: d.polygon([(float(x), float(y)) for x, y in pts], fill=255))


def mask_rect(W, H, box, raio=0):
    if raio:
        return _mask(W, H, lambda d: d.rounded_rectangle(box, raio, fill=255))
    return _mask(W, H, lambda d: d.rectangle(box, fill=255))


def mask_ellipse(W, H, box):
    return _mask(W, H, lambda d: d.ellipse(box, fill=255))


# ------------------------------------------------------------------ pintura
def pintar(tela, mask, cor, tex=None, seed=0, escala=1.0, grad=(1.1, 0.82), lado=0.0, ao=0.45, contorno=3, cor2=None, var=0.14, gasto=0.0):
    """pinta 'cor' na área da máscara com textura, gradiente vertical (grad=(topo, base)), luz lateral (lado: -1 esquerda .. 1 direita
    clareia), oclusão nas bordas (ao) e contorno fino. cor2: cor da base (gradiente de cor)"""
    bb = mask.getbbox()
    if not bb:
        return
    x0, y0, x1, y1 = bb
    m = np.asarray(mask.crop(bb), np.float32) / 255
    h, w = m.shape
    base = np.array(cor, np.float32)
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    if cor2 is not None:
        col = base * (1 - v) + np.array(cor2, np.float32) * v
    else:
        col = np.broadcast_to(base, (h, w, 3)).copy()
    col = col * (grad[0] + (grad[1] - grad[0]) * v)
    if lado:
        u = np.linspace(-1, 1, w, dtype=np.float32)[None, :, None]
        col = col * (1 + 0.12 * lado * u)
    if tex:
        col = col * textura(tex, h, w, seed, escala)[..., None]
    if var:                                             # manchas de tom: luz/sombra irregular + leve variação de matiz (sem virar arco-íris)
        cel = max(10, int(min(h, w) * 0.4))
        lum = _ruido(h, w, cel, seed + 11)[..., None]
        lum2 = _ruido(h, w, max(5, cel // 5), seed + 12)[..., None]
        mat = np.stack([_ruido(h, w, cel, seed + 21 + c) for c in range(3)], axis=-1)
        col = col * (1 + var * (lum - 0.5) * 1.2 + var * 0.5 * (lum2 - 0.5) + var * 0.35 * (mat - 0.5))
    if gasto:                                           # desgaste: sujeira suave e escorridos finos (nada de manchas pretas)
        g = np.asarray(Image.fromarray((_ruido(h, w, max(12, int(min(h, w) * 0.25)), seed + 31) * 255).astype(np.uint8))
                       .filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
        esc = np.clip((g - 0.5) * 1.8, 0, 1) * 0.45
        xs = _ruido(1, w, max(3, w // 60), seed + 41)[0]
        escorrido = np.clip((xs - 0.78) * 5, 0, 1)[None, :] * np.linspace(0.2, 1, h, dtype=np.float32)[:, None] * 0.35
        col = col * (1 - gasto * np.maximum(esc, escorrido)[..., None])
    if ao:
        mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(3, min(h, w) * 0.06)))
        oc = np.asarray(mi, np.float32) / 255
        col = col * (1 - ao * (1 - oc)[..., None])
    reg = tela.a[y0:y1, x0:x1]
    tela.a[y0:y1, x0:x1] = reg * (1 - m[..., None]) + col * m[..., None]
    if contorno:
        ed = np.asarray(mask.crop(bb).filter(ImageFilter.FIND_EDGES), np.float32) / 255
        ed = np.asarray(Image.fromarray((ed * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(contorno if contorno % 2 else contorno + 1)), np.float32) / 255
        tela.a[y0:y1, x0:x1] = tela.a[y0:y1, x0:x1] * (1 - ed[..., None] * 0.85) + np.array(LINE, np.float32) * ed[..., None] * 0.85


def sombra(tela, mask, dx=14, dy=18, blur=18, k=0.45):
    """sombra projetada (escurece o que está embaixo, deslocada e borrada)"""
    sm = Image.new("L", mask.size, 0)
    sm.paste(mask, (dx, dy))
    sm = sm.filter(ImageFilter.GaussianBlur(blur))
    s = np.asarray(sm, np.float32) / 255
    tela.a *= (1 - k * s)[..., None]


def luz(tela, cx, cy, raio, cor, k=0.5, ry=None):
    """poça de luz aditiva (lâmpada, luminária, luar)"""
    ry = ry or raio
    H, W = tela.a.shape[:2]
    x0, x1 = max(0, int(cx - raio * 2.5)), min(W, int(cx + raio * 2.5))
    y0, y1 = max(0, int(cy - ry * 2.5)), min(H, int(cy + ry * 2.5))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    g = np.exp(-(((xx - cx) / raio) ** 2 + ((yy - cy) / ry) ** 2))
    tela.a[y0:y1, x0:x1] += g[..., None] * np.array(cor, np.float32) * k


def escurecer(tela, k, cor=(1, 1, 1)):
    tela.a *= np.array(cor, np.float32) * k


def vinheta(tela, k=0.5):
    H, W = tela.a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    tela.a *= (1 - k * np.clip(d, 0, 1) ** 2)[..., None]


def grao(tela, amt=4, seed=0):
    H, W = tela.a.shape[:2]
    tela.a += np.random.default_rng(seed).normal(0, amt, (H, W, 1)).astype(np.float32)


def linhas(tela, desenha, alpha=1.0, blur=0):
    """desenha detalhes com ImageDraw (riscos, textos, linhas) por cima, com alpha"""
    H, W = tela.a.shape[:2]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    desenha(ImageDraw.Draw(lay))
    if blur:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    l = np.asarray(lay, np.float32)
    al = l[..., 3:4] / 255 * alpha
    tela.a = tela.a * (1 - al) + l[..., :3] * al


# ------------------------------------------------------------------ acabamento (regra 46 do guia)
def grade(tela, sombra=(0.82, 0.9, 1.18), luzes=(1.08, 1.0, 0.9), k=1.0):
    """grade de cor: sombras puxadas pro azul, luzes pro quente"""
    a = tela.a
    lum = np.clip(a.mean(axis=2, keepdims=True) / 255, 0, 1)
    mul = np.array(sombra, np.float32) * (1 - lum) + np.array(luzes, np.float32) * lum
    tela.a = a * (1 + (mul - 1) * k)


def bloom(tela, limiar=170, raio=26, k=0.6):
    """brilho em volta do que é claro (lâmpadas, letreiros, lua)"""
    a = np.clip(tela.a, 0, 255)
    br = np.clip(a - limiar, 0, 255).astype(np.uint8)
    im = Image.fromarray(br).filter(ImageFilter.GaussianBlur(raio))
    tela.a = tela.a + np.asarray(im, np.float32) * k


def neblina(tela, y0, y1, cor=(70, 80, 110), k=0.35, seed=3):
    """faixa de neblina baixa, irregular"""
    H, W = tela.a.shape[:2]
    n = _ruido(H, W, 90, seed)
    yy = np.arange(H, dtype=np.float32)[:, None]
    banda = np.clip(1 - np.abs(yy - (y0 + y1) / 2) / ((y1 - y0) / 2), 0, 1) ** 1.5
    m = (banda * (0.5 + 0.8 * n) * k)[..., None]
    tela.a = tela.a * (1 - m) + np.array(cor, np.float32) * m


def rachaduras(tela, box, n=6, seed=0, cor=(20, 18, 16), alpha=150):
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box

    def des(d):
        for _ in range(n):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            pts = [(x, y)]
            for _ in range(int(rng.integers(3, 7))):
                x += rng.uniform(-40, 40)
                y += rng.uniform(-14, 30)
                pts.append((x, y))
            d.line(pts, fill=cor + (alpha,), width=2)
    linhas(tela, des)


def poca(tela, box, cor_reflexo, k=0.5, seed=0):
    """poça d'água no chão refletindo uma luz"""
    x0, y0, x1, y1 = box
    m = mask_ellipse(tela.W, tela.H, box)
    mm = np.asarray(m.filter(ImageFilter.GaussianBlur(4)), np.float32)[..., None] / 255
    reg = tela.a * 0.55 + np.array(cor_reflexo, np.float32) * 0.45
    tela.a = tela.a * (1 - mm * k) + reg * mm * k
    linhas(tela, lambda d: d.arc(box, 190, 330, fill=(220, 220, 230, 90), width=3))
