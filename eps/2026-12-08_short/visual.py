# -*- coding: utf-8 -*-
"""IMAGEM do Short "O rapaz da festa junina" (Boto): festa junina de Alter do Chão -> margem do Tapajós -> quarto às 3h.

Cenas (a mesma chave de falas.FALAS): 0 gancho (rapaz de branco, mão estendida) · 1 a festa e os seis vestidos · 2 a tia Rosa ·
3 o convite · 4 a dança na beira do rio · 5 o chapéu (revelação do Boto, só aqui) · 6 o quarto e a batida na porta.
Campos: bg, cam25=[(deixa, cx, cy, zoom, avanço)], foco, actors, fx, tensao, cta_short... (ver o cabeçalho do modelo).
Desenhos novos (d_<nome>) estão registrados em DESENHOS no fim da seção de desenhos.
"""
import math

import numpy as np

from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO...)
from motor import _fx, _fy

import cenas as C
from cast import MARINA, MARINA_CASA, MOCA1, MOCA2, MOCA3, RAPAZ, ROSA

TITULO = dict(linhas=("", "", ""), fundo="festa25_fundo")          # sem cartão de título (o perigo entra em 2 s)

LUZ_BG = dict(festa=((1.06, 0.98, 0.9), (0.7, 0.68, 0.8), -1, (255, 150, 80)),
              rio=((0.86, 0.94, 1.12), (0.62, 0.68, 0.9), 1, (170, 195, 255)),
              quarto=((1.0, 0.94, 0.88), (0.66, 0.66, 0.8), 1, (255, 170, 100)))

PELE = (236, 224, 226)
ROSA_BOTO = (236, 150, 172)
RLINE = (22, 16, 14, 255)


def _ss(w_, h_, f=2):
    return Image.new("RGBA", (int(w_ * f), int(h_ * f)), (0, 0, 0, 0))


def _grad(img, mask, c1, c2, seed=0, mancha=0.0):
    """pinta 'mask' (L) com gradiente vertical c1 -> c2 e manchas de tom"""
    bb = mask.getbbox()
    if not bb:
        return
    x0, y0, x1, y1 = bb
    h, w = y1 - y0, x1 - x0
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    col = np.array(c1, np.float32) * (1 - v) + np.array(c2, np.float32) * v
    col = np.broadcast_to(col, (h, w, 3)).copy()
    if mancha:
        rng = np.random.default_rng(seed)
        n = rng.random((h // 24 + 3, w // 24 + 3)).astype(np.float32)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
        col = col * (1 + mancha * (n[..., None] - 0.5) * 1.4)
    a = np.concatenate([np.clip(col, 0, 255), np.asarray(mask.crop(bb), np.float32)[..., None]], axis=2).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a, "RGBA"), (x0, y0))


def _m_ell(size, box):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=255)
    return m


def _m_poly(size, pts):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def _chapeu_img(r, sombra=True):
    """chapéu branco de aba larga visto de lado/cima (para voar e pingar); r = raio da copa"""
    f = 2
    W_, H_ = int(r * 4.2 * f), int(r * 2.8 * f)
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = W_ / 2, H_ * 0.58
    lw = max(3, int(r * 0.07 * f))
    d.ellipse((cx - r * 1.95 * f, cy - r * 0.5 * f, cx + r * 1.95 * f, cy + r * 0.5 * f), fill=(236, 234, 226, 255), outline=RLINE, width=lw)
    d.chord((cx - r * 1.95 * f, cy - r * 0.5 * f, cx + r * 1.95 * f, cy + r * 0.5 * f), 15, 165, fill=(206, 204, 196, 255))
    d.chord((cx - r * 1.0 * f, cy - r * 1.35 * f, cx + r * 1.0 * f, cy + r * 0.15 * f), 180, 360, fill=(248, 246, 240, 255), outline=RLINE, width=lw)
    d.rectangle((cx - r * 0.99 * f, cy - r * 0.42 * f, cx + r * 0.99 * f, cy - r * 0.18 * f), fill=(60, 60, 72, 255), outline=RLINE, width=max(2, lw // 2))
    d.ellipse((cx - r * 0.5 * f, cy - r * 1.25 * f, cx + r * 0.2 * f, cy - r * 0.85 * f), fill=(255, 255, 252, 255))
    return im.resize((W_ // f, H_ // f), Image.LANCZOS)


# ------------------------------------------------------------------ a cabeça do Boto (de perfil, virada pra esquerda)
def boto_cabeca_perfil(S, morph=1.0, boca=0.0, seed=1):
    """cabeça do Boto de perfil (olhando pra esquerda), S = largura em px. morph 0..1: o focinho cresce. boca 0..1: abre gritando"""
    f = 2
    Wc = int(S * f)
    im = Image.new("RGBA", (Wc, Wc), (0, 0, 0, 0))
    u = Wc / 800.0
    sz = im.size
    P_ = lambda pts: [(x * u, y * u) for x, y in pts]
    L = int(7 * u)
    bico = 300 * morph            # quanto o focinho avança pra esquerda
    tipx = 330 - bico
    # pescoço + colarinho do terno branco
    pesc = _m_poly(sz, P_([(380, 560), (640, 520), (680, 800), (330, 800)]))
    _grad(im, pesc, (214, 140, 160), (176, 112, 132), seed)
    ImageDraw.Draw(im).line(P_([(380, 560), (330, 800)]), fill=RLINE, width=L)
    gola = _m_poly(sz, P_([(300, 700), (470, 640), (700, 690), (720, 800), (260, 800)]))
    _grad(im, gola, (250, 250, 246), (206, 206, 202), seed)
    ImageDraw.Draw(im).polygon(P_([(300, 700), (470, 640), (700, 690), (720, 800), (260, 800)]), outline=RLINE, width=L)
    # crânio/melão
    cr = _m_ell(sz, (240 * u, 90 * u, 700 * u, 590 * u))
    # focinho (bico) + queixo
    bic = _m_poly(sz, P_([(330, 330), (tipx + 40, 420 - 10 * morph), (tipx - 4, 458), (tipx + 20, 492), (tipx + 70, 510 + 36 * boca), (360, 590 + 26 * boca), (420, 580)]))
    mel = _m_ell(sz, ((250 - 40 * morph) * u, 150 * u, 520 * u, 470 * u))
    m = Image.fromarray(np.maximum(np.maximum(np.asarray(cr), np.asarray(bic)), np.asarray(mel)))
    _grad(im, m, (238, 176, 192), (190, 138, 156), seed, 0.08)
    d = ImageDraw.Draw(im)
    # manchas rosa-cinza (pele mosqueada)
    rng = np.random.default_rng(seed)
    mk = Image.new("RGBA", sz, (0, 0, 0, 0))
    md = ImageDraw.Draw(mk)
    for _ in range(26):
        x, y, r_ = rng.uniform(260, 680), rng.uniform(120, 560), rng.uniform(10, 34)
        md.ellipse(((x - r_) * u, (y - r_ * 0.7) * u, (x + r_) * u, (y + r_ * 0.7) * u), fill=(150, 104, 134, 46))
    mk.putalpha(Image.fromarray(np.minimum(np.asarray(mk.getchannel("A")), np.asarray(m))))
    im.alpha_composite(mk.filter(ImageFilter.GaussianBlur(11 * u)))
    # barriga clara embaixo do queixo
    bar = _m_poly(sz, P_([(tipx + 60, 520), (360, 604), (470, 590), (520, 540), (360, 520)]))
    _grad(im, Image.fromarray(np.minimum(np.asarray(bar), np.asarray(m))), (250, 226, 232), (236, 196, 208), seed)
    # contorno
    d.line(P_([(250 - 40 * morph, 330), (262 - 40 * morph, 230), (300 - 40 * morph, 160), (340, 130)]), fill=RLINE, width=L, joint="curve")
    d.line(P_([(340, 130), (340, 130), (470, 92), (600, 120), (690, 220), (700, 340), (680, 470), (640, 540)]), fill=RLINE, width=L, joint="curve")
    d.line(P_([(330, 330), (tipx + 40, 420 - 10 * morph), (tipx - 4, 458), (tipx + 20, 492), (tipx + 70, 510 + 36 * boca), (360, 590 + 26 * boca), (420, 580)]), fill=RLINE, width=L, joint="curve")
    # cabelo preto molhado ainda no alto da nuca (restos do disfarce)
    cab = _m_poly(sz, P_([(520, 100), (640, 130), (698, 230), (702, 360), (640, 330), (590, 250), (520, 190)]))
    cab = Image.fromarray(np.minimum(np.asarray(cab), np.asarray(cr)))
    _grad(im, cab, (36, 34, 46), (14, 12, 20), seed)
    d.line(P_([(540, 150), (600, 200), (640, 290)]), fill=(90, 90, 110, 160), width=int(4 * u))
    # respiradouro no alto
    d.ellipse((400 * u, 92 * u, 456 * u, 112 * u), fill=(30, 10, 16, 255), outline=RLINE, width=int(4 * u))
    # boca: linha, dentes pequenos, língua quando grita
    my0 = 480 + 30 * boca
    d.line(P_([(tipx + 10, 478), (tipx + 90, my0 - 10), (230, my0 + 4), (320, my0 - 6)]), fill=(60, 20, 30, 255), width=int(6 * u), joint="curve")
    if boca > 0.05:
        bo = _m_poly(sz, P_([(tipx + 20, 482), (tipx + 90, 488), (260, 500), (330, 520 + 40 * boca), (tipx + 70, 520 + 40 * boca)]))
        _grad(im, bo, (80, 14, 28), (120, 30, 48), seed)
    for k in range(9):
        x = tipx + 20 + k * (300 - tipx) / 9 * 0.9
        yy = 482 + (my0 - 482) * (k / 9) * 0.3
        d.polygon(P_([(x - 5, yy), (x + 5, yy), (x, yy + 14 + 8 * boca)]), fill=(250, 244, 226, 255), outline=RLINE)
        d.polygon(P_([(x - 7, my0 + 6), (x + 7, my0 + 6), (x + 1, my0 - 14 - 6 * boca)]), fill=(250, 244, 226, 255), outline=RLINE) if boca > 0.3 else None
    # olho pequeno e escuro de bicho, com pálpebra e brilho
    ex, ey = 318 + 40 * (1 - morph), 330
    d.ellipse((ex * u - 26 * u, ey * u - 20 * u, ex * u + 26 * u, ey * u + 20 * u), fill=(10, 8, 12, 255), outline=RLINE, width=int(4 * u))
    d.ellipse((ex * u - 12 * u, ey * u - 12 * u, ex * u - 2 * u, ey * u - 4 * u), fill=(255, 255, 255, 235))
    d.arc((ex * u - 34 * u, ey * u - 40 * u, ex * u + 34 * u, ey * u + 6 * u), 200, 340, fill=RLINE, width=int(6 * u))
    # brilho de pele molhada
    br = Image.new("RGBA", sz, (0, 0, 0, 0))
    ImageDraw.Draw(br).ellipse((380 * u, 140 * u, 560 * u, 230 * u), fill=(255, 255, 255, 80))
    br.putalpha(Image.fromarray(np.minimum(np.asarray(br.getchannel("A")), np.asarray(m))))
    im.alpha_composite(br.filter(ImageFilter.GaussianBlur(10 * u)))
    return im.resize((int(S), int(S)), Image.LANCZOS)


def boto_cabeca_frente(S, bow=0.0, hole=0.0, t=0.0, olho=1.0):
    """cabeça de frente, pele muito pálida, cabelo preto molhado, olhos pequenos escuros (sem branco). bow 0..1: a cabeça abaixa
    e aparece o topo, com o buraco (hole 0..1 = abertura). Retorna RGBA S x S."""
    f = 2
    Wc = int(S * f)
    im = Image.new("RGBA", (Wc, Wc), (0, 0, 0, 0))
    u = Wc / 800.0
    sz = im.size
    d = ImageDraw.Draw(im)
    L = int(7 * u)
    # pescoço e colarinho
    pesc = _m_poly(sz, [(x * u, y * u) for x, y in [(330, 600), (470, 600), (500, 800), (300, 800)]])
    _grad(im, pesc, (224, 208, 212), (190, 176, 182))
    gola = [(x * u, y * u) for x, y in [(250, 790), (330, 690), (400, 740), (470, 690), (550, 790)]]
    d.polygon(gola, fill=(250, 250, 246, 255), outline=RLINE)
    # crânio: com o 'bow' o alto da cabeça cresce (vemos o topo) e o rosto encolhe pra baixo
    top = 60 + 30 * bow
    face_h = 560 - 200 * bow
    cabeca = _m_ell(sz, (150 * u, top * u, 650 * u, (top + 30 + face_h + 170 * bow) * u))
    _grad(im, cabeca, (246, 234, 236), (214, 196, 202), 3, 0.08)
    d.ellipse((150 * u, top * u, 650 * u, (top + 30 + face_h + 170 * bow) * u), outline=RLINE, width=L)
    # cabelo: franja lisa pra trás, molhada, e (com bow) o topo bem à vista
    cab_h = 200 + 260 * bow
    cab = Image.fromarray(np.minimum(np.asarray(_m_ell(sz, (140 * u, (top - 6) * u, 660 * u, (top + cab_h * 1.1) * u))), np.asarray(cabeca)))
    cab2 = Image.fromarray(np.minimum(np.asarray(cab), np.asarray(_m_poly(sz, [(100 * u, 0), (700 * u, 0), (700 * u, (top + cab_h) * u), (100 * u, (top + cab_h) * u)]))))
    _grad(im, cab2, (46, 44, 58), (14, 12, 20), 4, 0.1)
    for k in range(-9, 10):                                                      # fios molhados
        d.line((400 * u + k * 22 * u, (top + 10) * u, 400 * u + k * 30 * u, (top + cab_h * (0.8 - abs(k) * 0.02)) * u), fill=(110, 112, 140, 140), width=int(3 * u))
    # rosto (desce com o bow): olhos pequenos, escuros e brilhantes; sobrancelhas rentes; boca fina
    fy = (top + cab_h * 0.78) + 40 * (1 - bow) if bow < 0.01 else (top + cab_h * 0.95) + 20
    esc = 1 - 0.55 * bow                                     # o rosto fica achatado (visto de cima)
    for sg in (-1, 1):
        ex = 400 + sg * 105
        ey = fy + 100 * esc
        d.ellipse(((ex - 24) * u, (ey - 20 * esc) * u, (ex + 24) * u, (ey + 20 * esc) * u), fill=(8, 6, 10, 255), outline=RLINE, width=int(4 * u))
        d.ellipse(((ex - 12) * u, (ey - 12 * esc) * u, (ex - 3) * u, (ey - 4 * esc) * u), fill=(255, 255, 255, 230))
        d.line(((ex - 50) * u, (ey - 44 * esc) * u, (ex + 40) * u, (ey - 52 * esc) * u), fill=(30, 26, 34, 255), width=int(8 * u))
    d.line((400 * u, (fy + 120 * esc) * u, 392 * u, (fy + 180 * esc) * u), fill=(170, 150, 156, 255), width=int(5 * u))
    d.arc(((330) * u, (fy + 200 * esc) * u, 470 * u, (fy + 236 * esc) * u), 10, 170, fill=(110, 70, 84, 255), width=int(6 * u))
    # o buraco no alto da cabeça (aparece quando abaixa)
    if bow > 0.35:
        k = min(1.0, (bow - 0.35) / 0.4)
        hx, hy = 400, top + 110 + 60 * bow
        rx = (34 + 40 * hole) * k
        ry = (14 + 22 * hole) * k
        d.ellipse(((hx - rx - 18) * u, (hy - ry - 10) * u, (hx + rx + 18) * u, (hy + ry + 14) * u), fill=(238, 160, 178, 255), outline=RLINE, width=int(5 * u))
        d.ellipse(((hx - rx) * u, (hy - ry) * u, (hx + rx) * u, (hy + ry) * u), fill=(26, 8, 14, 255), outline=(120, 60, 76, 255), width=int(4 * u))
        d.ellipse(((hx - rx * 0.5) * u, (hy - ry * 0.3) * u, (hx + rx * 0.2) * u, (hy + ry * 0.3) * u), fill=(80, 30, 44, 255))
    return im.resize((int(S), int(S)), Image.LANCZOS)


# ------------------------------------------------------------------ desenhos animados (d_<nome>(w, sh, a, t)) — w = camada RGBA do plano
def _d_blur(w, lay, xy, r):
    w.alpha_composite(lay.convert('RGBa').filter(ImageFilter.GaussianBlur(r)).convert('RGBA') if r else lay, xy)


def d_fogueira(w, sh, a, t):
    """chama da fogueira da festa (a lenha e as pedras já estão no cenário): línguas de fogo tremendo, faíscas subindo"""
    fx, fy = C.FOGO
    f = 2
    Wl, Hl = 520, 560
    lay = Image.new("RGBA", (Wl * f, Hl * f), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bx, by = Wl / 2 * f, (Hl - 60) * f
    for k, (cor, esc) in enumerate((((255, 90, 20, 235), 1.0), ((255, 160, 40, 240), 0.78), ((255, 226, 130, 250), 0.5), ((255, 250, 220, 255), 0.26))):
        for j in range(5):
            ph = t * (7 + j * 1.3) + j * 1.9 + k
            hh = (250 + 70 * math.sin(ph) + 40 * math.sin(ph * 2.3)) * esc * (1 - abs(j - 2) * 0.17)
            xo = (j - 2) * 46 * esc + math.sin(ph * 0.8) * 14
            ww = 58 * esc * (1 - abs(j - 2) * 0.1)
            sw = math.sin(ph * 1.3) * 22 * esc
            d.polygon([((bx + (xo - ww) * 1) , by), ((bx + xo - ww * 0.7) , by - hh * 0.45), ((bx + xo + sw), by - hh), ((bx + xo + ww * 0.7), by - hh * 0.45), ((bx + xo + ww), by)]
                      if False else [(bx + (xo - ww) * f, by), (bx + (xo - ww * 0.7) * f, by - hh * 0.45 * f), (bx + (xo + sw) * f, by - hh * f),
                                     (bx + (xo + ww * 0.7) * f, by - hh * 0.45 * f), (bx + (xo + ww) * f, by)], fill=cor)
    lay = lay.resize((Wl, Hl), Image.LANCZOS)
    glow = Image.new("RGBA", (Wl, Hl), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((60, 140, 460, 520), fill=(255, 140, 40, 90))
    w.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)), (int(fx - Wl / 2), int(fy + 40 - (Hl - 60))))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)), (int(fx - Wl / 2), int(fy + 40 - (Hl - 60))))
    rng = np.random.default_rng(5)
    dd = ImageDraw.Draw(w)
    for k in range(16):                                    # faíscas
        ph = (t * 0.55 + rng.random()) % 1.0
        x = fx + rng.uniform(-70, 70) + math.sin(t * 3 + k) * 26 * ph
        y = fy - 20 - ph * (280 + rng.uniform(0, 160))
        r_ = 3.5 * (1 - ph) + 1
        dd.ellipse((x - r_, y - r_, x + r_, y + r_), fill=(255, 200 - int(100 * ph), 80, int(255 * (1 - ph))))


def d_lampadas(w, sh, a, t):
    """as lâmpadas do varal piscam de leve (halo quente)"""
    for k, (x, y) in enumerate(C.FE_LAMPS):
        v = 0.75 + 0.18 * math.sin(t * 5 + k * 2.1) + 0.07 * math.sin(t * 13 + k)
        g = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((90, 90, 170, 170), fill=(255, 214, 130, int(150 * v)))
        w.alpha_composite(g.filter(ImageFilter.GaussianBlur(30)), (int(x - 130), int(y - 130)))


def _casal(d, x, y, h, c1, c2, ph, giro=1.0):
    """um casal dançando de silhueta (cabeças, vestido rodando, braços dados)"""
    s = h / 100.0
    bal = math.sin(ph) * 5 * s
    pele = (150, 100, 78, 255)
    esc = (26, 20, 28, 255)
    for dx, cor, vest in ((-16, c1, True), (16, c2, False)):
        px = x + dx * s + bal * (1 if dx < 0 else -1) * 0.6
        # pernas
        d.line((px - 5 * s, y - 38 * s, px - 7 * s, y), fill=esc, width=int(5 * s))
        d.line((px + 5 * s, y - 38 * s, px + 7 * s, y), fill=esc, width=int(5 * s))
        # corpo
        if vest:
            sw = 30 + 10 * math.sin(ph * 2)
            d.polygon([(px - 9 * s, y - 80 * s), (px + 9 * s, y - 80 * s), (px + sw * 0.5 * s, y - 24 * s), (px - sw * 0.5 * s, y - 24 * s)], fill=cor + (255,))
        else:
            d.polygon([(px - 11 * s, y - 80 * s), (px + 11 * s, y - 80 * s), (px + 9 * s, y - 36 * s), (px - 9 * s, y - 36 * s)], fill=cor + (255,))
        d.ellipse((px - 8 * s, y - 100 * s, px + 8 * s, y - 82 * s), fill=pele if dx < 0 else (190, 140, 110, 255))
        d.pieslice((px - 9 * s, y - 103 * s, px + 9 * s, y - 85 * s), 180, 360, fill=esc)
    d.line((x - 8 * s + bal, y - 70 * s, x + 8 * s - bal, y - 70 * s), fill=pele, width=int(4 * s))
    d.line((x - 22 * s, y - 72 * s, x - 30 * s, y - 92 * s), fill=pele, width=int(4 * s))


def d_casais(w, sh, a, t):
    """casais dançando no fundo, de silhueta, desfocados (pista da festa). a['casais'] = [(x, y, h, cor1, cor2, fase)]"""
    x0 = min(c[0] for c in a["casais"]) - 160
    x1 = max(c[0] for c in a["casais"]) + 160
    y0 = min(c[1] - c[2] * 1.2 for c in a["casais"])
    y1 = max(c[1] for c in a["casais"]) + 40
    lay = Image.new("RGBA", (int(x1 - x0), int(y1 - y0)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for (x, y, h, c1, c2, fase) in sorted(a["casais"], key=lambda c: c[1]):
        _casal(d, x - x0, y - y0, h, c1, c2, t * 2.6 + fase)
    arr = np.asarray(lay, np.float32)
    arr[..., :3] *= np.array(a.get("tom", (0.55, 0.5, 0.6)), np.float32)
    lay = Image.fromarray(arr.astype(np.uint8), "RGBA")
    _d_blur(w, lay, (int(x0), int(y0)), a.get("blur", 3))


def d_mao(w, sh, a, t):
    """a mão pálida dele estendida pra câmera (primeiro plano): punho do terno branco, palma, dedos, gota pingando.
    a: x, y (pulso), esc, de, gota (True)"""
    k = ease((t - cue(sh, a["de"])) / 0.5) if a.get("de") is not None else 1.0
    if k <= 0:
        return
    f = 2
    s = a.get("esc", 1.0) * f
    Wl, Hl = int(520 * s), int(760 * s)
    lay = Image.new("RGBA", (Wl, Hl), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bal = math.sin(t * 1.6) * 6
    cx = 260 * s + bal * s
    L = int(6 * s)
    # manga do terno (cai de cima, vindo do lado)
    d.polygon([(cx - 130 * s, 760 * s), (cx + 130 * s, 760 * s), (cx + 118 * s, 470 * s), (cx - 118 * s, 470 * s)], fill=(244, 244, 240, 255), outline=RLINE)
    d.line((cx - 130 * s, 610 * s, cx - 118 * s, 470 * s), fill=(200, 200, 196, 255), width=L)
    d.rectangle((cx - 124 * s, 470 * s, cx + 124 * s, 500 * s), fill=(232, 232, 226, 255), outline=RLINE, width=L)
    pele = (232, 220, 224, 255)
    # palma + dedos abertos, levemente curvos
    palma = [(cx - 100 * s, 470 * s), (cx + 100 * s, 470 * s), (cx + 112 * s, 330 * s), (cx - 112 * s, 330 * s)]
    d.polygon(palma, fill=pele, outline=RLINE)
    for k_, (dx, comp, ang) in enumerate(((-88, 190, -10), (-30, 230, -3), (30, 235, 3), (86, 195, 10))):
        ex = cx + (dx + ang * 3) * s + math.sin(t * 2 + k_) * 3 * s
        ey = (330 - comp) * s
        d.line((cx + dx * s, 340 * s, ex, ey), fill=RLINE, width=int(46 * s), joint="curve")
        d.line((cx + dx * s, 340 * s, ex, ey), fill=pele, width=int(38 * s), joint="curve")
        d.ellipse((ex - 19 * s, ey - 19 * s, ex + 19 * s, ey + 19 * s), fill=pele, outline=RLINE, width=int(3 * s))
        d.ellipse((ex - 7 * s, ey - 11 * s, ex + 7 * s, ey - 2 * s), fill=(250, 244, 244, 255))
    d.line((cx - 104 * s, 420 * s, cx - 170 * s, 340 * s), fill=RLINE, width=int(48 * s))                 # polegar
    d.line((cx - 104 * s, 420 * s, cx - 170 * s, 340 * s), fill=pele, width=int(40 * s))
    # linhas da palma, veias azuladas (pele de quem está dentro d'água)
    d.arc((cx - 80 * s, 360 * s, cx + 40 * s, 450 * s), 190, 330, fill=(190, 170, 180, 255), width=int(4 * s))
    d.arc((cx - 30 * s, 380 * s, cx + 80 * s, 460 * s), 200, 320, fill=(176, 170, 196, 255), width=int(4 * s))
    lay = lay.resize((int(Wl / f), int(Hl / f)), Image.LANCZOS)
    arr = np.asarray(lay, np.float32).copy()
    arr[..., 3] *= k
    lay = Image.fromarray(arr.astype(np.uint8), "RGBA")
    if a.get("gota", True):                                       # gota que escorre do dedo médio e cai
        fase = (t * 0.9) % 1.0
        gx = int(cx / f + 30 * a.get("esc", 1.0) + bal * 0.3)
        gy0 = int((330 - 235) * s / f)
        dd = ImageDraw.Draw(lay)
        gy = gy0 + 40 * a.get("esc", 1.0) + fase ** 2 * 280 * a.get("esc", 1.0)
        r_ = 11 * a.get("esc", 1.0) * (0.6 + 0.4 * (1 - fase))
        dd.ellipse((gx - r_, gy - r_ * 1.3, gx + r_, gy + r_), fill=(170, 214, 240, int(235 * (1 - fase * 0.4))), outline=(80, 120, 160, 255))
        dd.ellipse((gx - r_ * 0.6, gy - r_ * 0.8, gx - r_ * 0.1, gy - r_ * 0.2), fill=(255, 255, 255, 220))
    w.alpha_composite(lay, (int(a["x"] - lay.width / 2), int(a["y"] - lay.height)))


def d_chapeu_voa(w, sh, a, t):
    """o chapéu branco arrancado da cabeça: voa em arco, girando, da cabeça dele pra mão da Marina (a['de'] -> a['ate'])"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if t < t0:
        return
    u = min(1.0, (t - t0) / (t1 - t0))
    ux = ease(u)
    x = a["p0"][0] + (a["p1"][0] - a["p0"][0]) * ux
    y = a["p0"][1] + (a["p1"][1] - a["p0"][1]) * ux - math.sin(math.pi * u) * a.get("arco", 180)
    im = _chapeu_img(a.get("r", 70)).rotate(-40 + 220 * u * (1 - 0.0) if u < 1 else 0, expand=True, resample=Image.BICUBIC)
    if u >= 1:
        return                                                           # depois disso, o chapéu está na mão dela (prop do ator)
    w.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))
    for k in range(5):                                                   # gotas voando do chapéu
        dd = ImageDraw.Draw(w)
        gx, gy = x - (k + 1) * 14 * (a["p1"][0] - a["p0"][0]) / max(1, abs(a["p1"][0] - a["p0"][0])), y + k * 9 + 10
        dd.ellipse((gx - 4, gy - 5, gx + 4, gy + 4), fill=(170, 214, 240, int(220 - k * 40)))


def d_rapaz_cabeca(w, sh, a, t):
    """a cabeça dele sem o chapéu (cena 5): de frente (olhos pretos), abaixa mostrando o buraco que respira, depois o perfil do Boto.
    a: x, y (centro), S (tamanho). deixas: bow0/bow1 (abaixa), perfil (vira o Boto), grito"""
    S = a["S"]
    bow = ease((t - cue(sh, a["bow0"])) / max(0.2, cue(sh, a["bow1"]) - cue(sh, a["bow0"]))) if a.get("bow0") is not None else 0.0
    if a.get("sobe") is not None and t >= cue(sh, a["sobe"]):
        bow = 1 - ease((t - cue(sh, a["sobe"])) / 0.35)
    resp = 0.5 + 0.5 * math.sin(t * 3.2)
    hole = resp
    if a.get("perfil") is not None and t >= cue(sh, a["perfil"]):
        tp = t - cue(sh, a["perfil"])
        morph = min(1.0, 0.2 + tp / 0.5)
        boca = ease((tp - 0.45) / 0.25) * (0.6 + 0.4 * abs(math.sin(tp * 18)))
        qm, qb = round(morph * 12) / 12, round(boca * 10) / 10
        im = boto_cabeca_perfil(S, qm, qb)
        im = im.rotate(math.sin(tp * 30) * 2, resample=Image.BICUBIC)
    else:
        qb, qh = round(bow * 20) / 20, round(hole * 8) / 8
        im = boto_cabeca_frente(S, qb, qh, t)
        im = im.rotate(math.sin(t * 2.1) * 1.2, resample=Image.BICUBIC)
    w.alpha_composite(im, (int(a["x"] - S / 2), int(a["y"] - S / 2)))
    if a.get("bruma", True) and bow > 0.6 and not (a.get("perfil") is not None and t >= cue(sh, a["perfil"])):
        sopro = (t * 0.8) % 1.0                       # nuvem de ar úmido saindo do buraco a cada respirada
        hx, hy = a["x"], a["y"] - S * 0.5 + S * (0.03 + 0.05 * bow + 0.15)
        for k in range(6):
            ph = (sopro + k * 0.16) % 1.0
            r_ = S * (0.04 + 0.1 * ph)
            g = Image.new("RGBA", (int(r_ * 4), int(r_ * 4)), (0, 0, 0, 0))
            ImageDraw.Draw(g).ellipse((r_, r_, r_ * 3, r_ * 3), fill=(230, 240, 255, int(120 * (1 - ph) * resp + 40 * (1 - ph))))
            w.alpha_composite(g.filter(ImageFilter.GaussianBlur(r_ * 0.5)), (int(hx + math.sin(ph * 6 + k) * S * 0.04 - r_ * 2), int(hy - ph * S * 0.35 - r_ * 2)))
        dd = ImageDraw.Draw(w)
        rng = np.random.default_rng(3)
        for k in range(7):                                                   # gotas
            ph = (t * 1.3 + rng.random()) % 1.0
            gx, gy = hx + rng.uniform(-S * 0.1, S * 0.1), hy - ph * S * 0.3 + ph * ph * S * 0.4
            dd.ellipse((gx - 4, gy - 5, gx + 4, gy + 4), fill=(190, 225, 245, int(230 * (1 - ph))))


def d_boto_corpo(w, sh, a, t):
    """o Boto de corpo inteiro (terno branco rasgado, pele rosa mosqueada, focinho, olho pequeno): foge correndo pro rio e mergulha.
    a: t0 (começa a correr), x0,y0,h0 (partida), x1,y1,h1 (beira da água), tpulo (pula), mergulho (x,y). Some ao mergulhar."""
    t0, t1 = cue(sh, a["t0"]), cue(sh, a["tpulo"])
    if t < t0:
        return
    u = min(1.0, (t - t0) / (t1 - t0))
    ux = ease(u) * 0.3 + u * 0.7
    x = a["x0"] + (a["x1"] - a["x0"]) * ux
    y = a["y0"] + (a["y1"] - a["y0"]) * ux
    h = a["h0"] + (a["h1"] - a["h0"]) * ux
    tj = cue(sh, a["tpulo"])
    mx, my = a["mergulho"]
    pulo = 0.0
    if t >= tj:
        v = min(1.0, (t - tj) / a.get("dur_pulo", 0.4))
        x = x + (mx - x) * ease(v)
        y = y + (my - y) * ease(v)
        pulo = math.sin(math.pi * v) * h * 0.6
        h = h * (1 - 0.2 * v)
        if v >= 1.0:
            return
    f = 2
    Wl, Hl = int(h * 1.3 * f), int(h * 1.25 * f)
    lay = Image.new("RGBA", (Wl, Hl), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    Hs = h * f
    fx, fy = Wl / 2, Hs * 1.12
    ph = math.sin(t * 15)
    L = max(3, int(Hs * 0.014))
    branco, rosa, rosa2 = (246, 246, 242, 255), (232, 150, 172, 255), (200, 120, 146, 255)
    d.ellipse((fx - Hs * 0.2, fy - Hs * 0.02, fx + Hs * 0.2, fy + Hs * 0.025), fill=(0, 0, 0, 100))
    hip = (fx, fy - Hs * 0.3 - pulo * f * 0.0)
    sh_ = (fx - Hs * 0.06, fy - Hs * 0.6)                                   # corre inclinado pra frente (pra esquerda da tela, de costas pro rio? vai pro fundo)
    for sg in (-1, 1):                                                       # pernas (calça branca rasgada, pé de nadadeira)
        a1 = sg * 30 * ph
        kx, ky = hip[0] + math.sin(math.radians(a1)) * Hs * 0.15, hip[1] + math.cos(math.radians(a1)) * Hs * 0.15
        ax, ay = kx + math.sin(math.radians(a1 - 40 * max(0, sg * ph))) * Hs * 0.15, ky + math.cos(math.radians(a1 - 40 * max(0, sg * ph))) * Hs * 0.14
        d.line((hip[0] + sg * Hs * 0.04, hip[1], kx, ky), fill=RLINE, width=int(L * 1.6))
        d.line((hip[0] + sg * Hs * 0.04, hip[1], kx, ky), fill=branco, width=L)
        d.line((kx, ky, ax, ay), fill=RLINE, width=int(L * 1.6))
        d.line((kx, ky, ax, ay), fill=rosa2, width=L)
        d.polygon([(ax - Hs * 0.04, ay), (ax + Hs * 0.07, ay + Hs * 0.005), (ax + Hs * 0.1, ay + Hs * 0.03), (ax - Hs * 0.03, ay + Hs * 0.03)], fill=rosa, outline=RLINE)
    torso = [(sh_[0] - Hs * 0.1, sh_[1]), (sh_[0] + Hs * 0.1, sh_[1]), (hip[0] + Hs * 0.13, hip[1]), (hip[0] - Hs * 0.13, hip[1])]
    d.polygon(torso, fill=branco, outline=RLINE)
    d.polygon([(sh_[0] - Hs * 0.03, sh_[1] + Hs * 0.04), (sh_[0] + Hs * 0.07, sh_[1] + Hs * 0.04), (hip[0] + Hs * 0.1, hip[1] - Hs * 0.03), (hip[0] - Hs * 0.02, hip[1] - Hs * 0.06)], fill=rosa)   # terno rasgado: barriga rosa
    d.line((sh_[0] - Hs * 0.02, sh_[1] + Hs * 0.04, hip[0] + Hs * 0.04, hip[1] - Hs * 0.05), fill=RLINE, width=L)
    for sg in (-1, 1):                                                       # braços (pele rosa, mão de barbatana)
        a1 = -sg * 28 * ph - 10
        ex, ey = sh_[0] + sg * Hs * 0.1 + math.sin(math.radians(a1)) * Hs * 0.14, sh_[1] + Hs * 0.02 + math.cos(math.radians(a1)) * Hs * 0.14
        hx, hy = ex + math.sin(math.radians(a1 + 40)) * Hs * 0.13, ey + math.cos(math.radians(a1 + 40)) * Hs * 0.13
        d.line((sh_[0] + sg * Hs * 0.09, sh_[1] + Hs * 0.02, ex, ey), fill=RLINE, width=int(L * 1.6))
        d.line((sh_[0] + sg * Hs * 0.09, sh_[1] + Hs * 0.02, ex, ey), fill=(244, 244, 240, 255), width=L)
        d.line((ex, ey, hx, hy), fill=RLINE, width=int(L * 1.6))
        d.line((ex, ey, hx, hy), fill=rosa, width=L)
        d.ellipse((hx - L * 1.8, hy - L * 1.8, hx + L * 1.8, hy + L * 1.8), fill=rosa, outline=RLINE, width=max(2, L // 2))
    cab = boto_cabeca_perfil(Hs * 0.5, 1.0, 0.4)
    lay.alpha_composite(cab, (int(sh_[0] - Hs * 0.3), int(sh_[1] - Hs * 0.44)))
    lay = lay.resize((Wl // f, Hl // f), Image.LANCZOS)
    if a.get("flip"):
        lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
    w.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height * (1.12 / 1.25) - pulo)))


def d_nadadeira(w, sh, a, t):
    """depois do mergulho: a água se abre (anéis), uma nadadeira rosa sobe, corta a água e some. a: x, y, de"""
    t0 = cue(sh, a["de"])
    if t < t0:
        return
    k = t - t0
    f = 2
    lay = Image.new("RGBA", (900 * f, 500 * f), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = 450 * f, 300 * f
    for j in range(4):                                                       # anéis na água
        kk = k - j * 0.18
        if kk <= 0:
            continue
        r_ = 40 + 230 * kk
        al = int(200 * max(0, 1 - kk / 1.3))
        d.ellipse((cx - r_ * f, cy - r_ * 0.28 * f, cx + r_ * f, cy + r_ * 0.28 * f), outline=(190, 215, 255, al), width=4 * f)
    if k < 0.3:                                                              # respingo do mergulho
        for q in range(14):
            ang = q / 14 * math.pi
            hh = (1 - k / 0.3) * (100 + (q % 3) * 40)
            d.line((cx + math.cos(ang) * 40 * f * (1 + k * 3), cy, cx + math.cos(ang) * 60 * f * (1 + k * 3), cy - math.sin(ang) * hh * f), fill=(230, 240, 255, 230), width=5 * f)
    if 0.15 < k:                                                             # nadadeira dorsal
        v = ease((k - 0.15) / 0.3) * (1 - ease((k - 0.9) / 0.4))
        x_ = cx + (k - 0.15) * 120 * f
        hh = 130 * v * f
        d.polygon([(x_ - 46 * f, cy), (x_ - 8 * f, cy - hh), (x_ + 4 * f, cy - hh * 0.9), (x_ + 40 * f, cy)], fill=(232, 150, 172, 255), outline=RLINE)
        d.line((x_ - 8 * f, cy - hh, x_ + 40 * f, cy), fill=(250, 190, 206, 255), width=3 * f)
        d.ellipse((x_ - 60 * f, cy - 6 * f, x_ + 54 * f, cy + 10 * f), fill=(200, 225, 255, int(150 * v)))
    lay = lay.resize((900, 500), Image.LANCZOS)
    w.alpha_composite(lay, (int(a["x"] - 450), int(a["y"] - 300)))


def d_sapato_boia(w, sh, a, t):
    """um sapato de menina boiando na água escura, balançando, com anéis na água"""
    x, y = C.RI_BOIA
    bal = math.sin(t * 1.8) * 4
    d = ImageDraw.Draw(w)
    for j in range(2):
        r_ = 40 + ((t * 30 + j * 30) % 60)
        d.ellipse((x - r_, y + 14 - r_ * 0.2, x + r_, y + 14 + r_ * 0.2), outline=(180, 205, 245, int(130 * (1 - (r_ - 40) / 60))), width=2)
    lay = Image.new("RGBA", (160, 100), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.polygon([(20, 40), (100, 30), (130, 52), (110, 74), (24, 76)], fill=(230, 80, 112, 255), outline=RLINE)
    ld.polygon([(20, 40), (46, 32), (50, 70), (24, 76)], fill=(176, 50, 80, 255))
    ld.arc((50, 30, 108, 60), 200, 340, fill=(255, 190, 210, 255), width=3)
    ld.ellipse((60, 36, 90, 46), fill=(255, 230, 240, 200))
    lay = lay.rotate(12 + math.sin(t * 1.3) * 7, resample=Image.BICUBIC)
    lay = lay.resize((100, 62), Image.LANCZOS)
    arr = np.asarray(lay, np.float32).copy()
    arr[..., :3] *= 0.62
    lay = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    w.alpha_composite(lay, (int(x - 50), int(y - 36 + bal)))


def d_agua(w, sh, a, t):
    """o luar na água tremendo (riscos claros que andam) — por cima do rio do cenário"""
    lx, ly = C.RI_LUA
    d = ImageDraw.Draw(w)
    rng = np.random.default_rng(8)
    for k in range(44):
        yy = 1280 + k * 11 + (t * 14 + k * 7) % 11
        kf = (yy - 1250) / 510
        wd = 20 + kf * 140
        xo = lx + math.sin(t * 1.6 + k * 1.7) * (16 + 30 * kf) + rng.uniform(-30, 30) * kf
        al = int(rng.uniform(60, 130) * (0.6 + 0.4 * math.sin(t * 3 + k)) * (1 - kf * 0.4))
        d.line((xo - wd, yy, xo + wd, yy), fill=(210, 224, 255, max(0, al)), width=int(2 + kf * 3))


def d_pegadas_umidas(w, sh, a, t):
    """a areia fica escura e molhada em volta dos pés dele (o chão mole), crescendo. a: x, y, de"""
    k = ease((t - cue(sh, a["de"])) / 1.8)
    if k <= 0:
        return
    lay = Image.new("RGBA", (700, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r_ = 80 + 220 * k
    d.ellipse((350 - r_, 130 - r_ * 0.28, 350 + r_, 130 + r_ * 0.28), fill=(24, 30, 52, int(190 * k)))
    d.ellipse((350 - r_ * 0.7, 130 - r_ * 0.18, 350 + r_ * 0.7, 130 + r_ * 0.18), fill=(110, 140, 200, int(60 * k)))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)), (int(a["x"] - 350), int(a["y"] - 130)))


def d_porta(w, sh, a, t):
    """a porta do quarto: treme a cada batida (a['batidas'] = deixas) e a luz azul da fresta por baixo; depois a água entra"""
    if "layer_qu25_porta" not in _cache_p:
        _cache_p["layer_qu25_porta"] = Image.open(os.path.join(BG, "qu25_porta.png")).convert("RGBA")
    dx = dy = 0.0
    for tb in a.get("batidas", []):
        k = t - cue(sh, tb)
        if 0 <= k < 0.45:
            dx += math.sin(k * 70) * 16 * (1 - k / 0.45) ** 1.5
            dy += math.sin(k * 53) * 4 * (1 - k / 0.45)
    # a folha treme (com a base presa: desloca a camada toda um pouco)
    w.alpha_composite(_cache_p["layer_qu25_porta"], (int(dx), int(dy)))
    px0, py0, px1, py1 = C.QU_PORTA
    d = ImageDraw.Draw(w)
    d.rectangle((px0 + 4, py1 - 18, px1 - 4, py1 - 8), fill=(120, 150, 230, 210))     # a fresta: luar de fora
    if a.get("sombra") is not None:                                                       # sombra de aba larga e de dois pés na fresta
        k = ease((t - cue(sh, a["sombra"])) / 0.5)
        if k > 0:
            xs = (px0 + px1) / 2 + math.sin(t * 0.7) * 10
            d.rectangle((xs - 70, py1 - 18, xs - 28, py1 - 8), fill=(10, 8, 16, int(235 * k)))
            d.rectangle((xs + 20, py1 - 18, xs + 62, py1 - 8), fill=(10, 8, 16, int(235 * k)))
    if a.get("agua") is not None:                                                         # fio de água entrando e se espalhando pelo chão
        k = ease((t - cue(sh, a["agua"])) / 3.0)
        if k > 0:
            lay = Image.new("RGBA", (700, 160), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            rx = 40 + 300 * k
            ld.ellipse((350 - rx, 80 - 20 - 36 * k, 350 + rx * 0.9, 80 + 24 + 36 * k), fill=(30, 40, 78, int(200 * k)))
            ld.ellipse((350 - rx * 0.7, 80 - 10 - 20 * k, 350 + rx * 0.5, 80 + 6 + 20 * k), fill=(120, 150, 220, int(110 * k)))
            w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)), (int((px0 + px1) / 2 - 350), int(py1 - 2 - 80)))


_cache_p = {}


def d_gotas(w, sh, a, t):
    """gotas pingando do chapéu molhado e anéis na poça. a: x, y (de onde cai), chao (y do chão)"""
    d = ImageDraw.Draw(w)
    for k in range(2):
        ph = ((t * 1.1) + k * 0.5) % 1.0
        y = a["y"] + (a["chao"] - a["y"]) * ph ** 2
        if ph < 0.98:
            d.ellipse((a["x"] - 6, y - 8, a["x"] + 6, y + 6), fill=(170, 214, 240, 235), outline=(80, 120, 160, 255))
        else:
            pass
        r_ = 10 + ph * 60
        d.ellipse((a["x"] - r_, a["chao"] - r_ * 0.22, a["x"] + r_, a["chao"] + r_ * 0.22), outline=(190, 215, 255, int(170 * (1 - ph))), width=2)


DESENHOS.update(fogueira=d_fogueira, lampadas=d_lampadas, casais=d_casais, mao=d_mao, chapeu_voa=d_chapeu_voa, rapaz_cabeca=d_rapaz_cabeca,
                boto_corpo=d_boto_corpo, nadadeira=d_nadadeira, sapato_boia=d_sapato_boia, agua=d_agua, pegadas_umidas=d_pegadas_umidas,
                porta=d_porta, gotas=d_gotas)


# ================================================================== VISUAL (Short vertical)
RAPAZ_SEM = tuple((k, v) for k, v in RAPAZ if k != "hat")
FE_Y = _fy(C.FE_CHAO)
RI_Y = _fy(C.RI_CHAO)
RAP_H, MAR_H, ROS_H = 880, 830, 760
CHAO_FE = ((0, 2.4), (1330, 2.4), (1500, 1.9), (2150, 1.0), (2304, 0.9))


def prof(Y, chao=CHAO_FE):
    """profundidade (d25) do chão na altura Y do cenário (pra pôr gente longe no lugar certo)"""
    ys, ds = zip(*chao)
    return float(np.interp(Y, ys, ds))


def GENTE(spec, x, y, h, keys, **kw):
    """ator na posição (x px, pés y px) do plano"""
    base = dict(spec=spec, x=_fx(x), y=_fy(y), h=h, keys=keys, vivo=True)
    base.update(kw)
    return base


def danca(ts, a, b, passo=0.5):
    """poses alternando no tempo (balanço da dança)"""
    return [(round(k * passo, 2), a if k % 2 == 0 else b) for k in range(int(ts / passo) + 1)]


def balanca(x, y, h, dur, amp=22, passo=1.0, dx_alt=0):
    """caminho que balança de um lado pro outro (par dançando): [(t, x, y, h)]"""
    return [(round(k * passo, 2), _fx(x + amp * (1 if k % 2 == 0 else -1) + dx_alt), _fy(y - (6 if k % 2 else 0)), h) for k in range(int(dur / passo) + 2)]


BARRACA = dict(layer="fe25_barraca")
FOGO_A = dict(desenho="fogueira", d25=prof(1760))
LAMP_A = dict(desenho="lampadas", d25=2.4)


def CASAIS(**kw):
    """casais dançando em silhueta (dois planos); kw = de/some (aparecem e somem por cortes)"""
    return [
            dict(desenho="casais", **kw, d25=prof(1700), blur=3, tom=(0.5, 0.46, 0.56),
                 casais=[(520, 1700, 300, (236, 190, 52), (70, 60, 120), 0.0), (730, 1710, 320, (60, 130, 190), (120, 60, 50), 1.3),
                         (300, 1690, 290, (70, 150, 90), (60, 70, 110), 2.1)]),
            dict(desenho="casais", **kw, d25=prof(1960), blur=5, tom=(0.62, 0.56, 0.62),
                 casais=[(120, 1960, 520, (170, 90, 200), (50, 50, 90), 0.4), (1180, 1950, 500, (236, 130, 60), (60, 90, 70), 1.7)])]


def PISTA(extra=()):
    """pista da festa ao fundo: casais dançando em silhueta + fogueira + lâmpadas piscando"""
    return [LAMP_A, FOGO_A] + CASAIS() + list(extra)


def RAP_(x, keys, **kw):
    return GENTE(RAPAZ, x, 2150, RAP_H, keys, **kw)



VISUAL = {
    # 0 — GANCHO: o rapaz de branco, de corpo inteiro, mão estendida pra câmera, casais desfocados atrás; a câmera chega devagar
    0: dict(bg="festa", tensao=0.4, foco=[(0, 0.6), ("end", 0.25)],
            cam25=[(0, 660, 1500, 1.15, 0.0), ("end", 650, 1450, 1.3, 0.1)],
            actors=PISTA() + [BARRACA,
                              RAP_(660, [(0, "estende")], mood="smirk", look=0.3, noblink=True),
                              dict(desenho="mao", x=1080, y=2420, esc=0.8, d25=0.74, de=0.2)]),
    # 1 — a festa: Marina encostada na barraca; ele roda uma menina, depois outra; seis vestidos na cerca; um casal some no escuro; ele volta só
    1: dict(bg="festa", tensao=0.5, foco=[(0, 0.4), (1.7, 0.0), (3.4, 0.3)],
            cam25=[(0, 700, 1500, 1.1, 0.0), (1.7, 740, 1500, 1.18, 0.04), (1.71, 1586, 1999, 1.5, 0.0), (3.4, 1586, 1999, 1.7, 0.08),
                   (3.41, 820, 1500, 1.2, 0.0), (5.1, 900, 1500, 1.3, 0.1), (5.11, 760, 1500, 1.15, 0.0), ("end", 760, 1480, 1.3, 0.12)],
            actors=[LAMP_A, FOGO_A] + CASAIS(some=1.7) + CASAIS(de=3.4) + [BARRACA,
                              GENTE(MARINA, 560, 2150, MAR_H, [(0, "encosta")], mood="worried", look=0.6),
                              GENTE(RAPAZ, 900, 1950, 520, danca(3.3, "dan_r", "dan_l"), mood="smirk", some=1.7, mov=balanca(900, 1950, 520, 3.4), d25=prof(1950)),
                              GENTE(MOCA1, 1240, 1950, 480, danca(3.3, "dan_l", "dan_r"), mood="happy", some=1.7, mov=balanca(1240, 1950, 480, 3.4), d25=prof(1950)),
                              # 3.5–5.1: ele leva uma menina de olhar vidrado rumo à escuridão da margem (de costas, indo pro fundo)
                              GENTE(RAPAZ, 800, 1950, 520, [(0, "stand")], costas=True, de=3.45, some=5.1, passos=(3.5, 5.1), d25=prof(1800),
                                    mov=[(3.5, _fx(800), _fy(1950), 520), (5.1, _fx(1330), _fy(1600), 250)]),
                              GENTE(MOCA2, 960, 1950, 480, [(0, "stand")], costas=True, de=3.45, some=5.1, passos=(3.5, 5.1), d25=prof(1800),
                                    mov=[(3.5, _fx(960), _fy(1950), 480), (5.1, _fx(1450), _fy(1600), 230)]),
                              # 5.1–: ele volta sozinho, sem pressa, ajeitando a aba
                              GENTE(RAPAZ, 1000, 1900, 640, [(0, "stand"), (5.6, "aba")], de=5.1, passos=(5.1, 5.7), mood="smirk",
                                    mov=[(5.1, _fx(1250), _fy(1680), 360), (5.7, _fx(900), _fy(2000), 700)], d25=prof(1850))]),
    # 2 — a tia: segura o braço da Marina, só olha o chapéu, sussurra, e treme
    2: dict(bg="festa", tensao=0.6, foco=[(0, 0.5), (2.5, 0.3), (4.5, 1.0), (6.0, 1.0), (9.0, 0.8)],
            cam25=[(0, 650, 1480, 1.25, 0.0), (2.4, 680, 1480, 1.35, 0.06), (2.5, 900, 1480, 1.15, 0.0), (4.4, 860, 1480, 1.3, 0.05),
                   (4.5, 800, 1560, 2.6, 0.0), (5.0, 800, 1560, 2.9, 0.04), (5.05, 1401, 1626, 2.4, 0.0), (6.0, 1401, 1626, 2.6, 0.05),
                   (6.05, 800, 1560, 2.3, 0.0), (8.8, 800, 1560, 2.6, 0.06), (8.85, 650, 1780, 1.9, 0.0), ("end", 650, 1780, 2.1, 0.06)],
            actors=PISTA() + [BARRACA,
                              GENTE(RAPAZ, 1150, 1800, 420, [(0, "stand")], costas=True, costas_ate=4.3, mood="smirk", d25=prof(1800),
                                    mov=balanca(1150, 1800, 420, 10.5, amp=10, passo=1.4)),
                              GENTE(MOCA1, 1330, 1800, 400, danca(10, "dan_l", "dan_r"), mood="happy", d25=prof(1800)),
                              GENTE(MARINA, 500, 2150, MAR_H, [(0, "recua")], mood="scared", look=0.8, noblink=True),
                              GENTE(ROSA, 800, 2150, ROS_H, [(0, "puxa_tia")], mood="scared", look=0.9, noblink=True, talk_voice="T", some=8.85),
                              GENTE(ROSA, 800, 2150, ROS_H, [(0, "puxa_tia")], mood="scared", look=0.9, noblink=True, pinta="rapido", de=8.85)]),
    # 3 — o convite: ele atravessa a pista até parar na frente dela; "Dança comigo, Marina"; a mão; o nome; ela aceita
    3: dict(bg="festa", tensao=0.7, foco=[(0, 0.2), (1.7, 0.9), (4.0, 0.9), (5.55, 0.2)],
            cam25=[(0, 650, 1400, 1.05, 0.0), (1.6, 650, 1400, 1.15, 0.1), (1.7, 650, 1455, 2.2, 0.0), (3.3, 650, 1455, 2.5, 0.06),
                   (3.31, 800, 1900, 1.3, 0.0), (3.95, 800, 1850, 1.45, 0.06), (3.96, 640, 1494, 2.3, 0.0), (5.5, 640, 1494, 2.6, 0.05),
                   (5.51, 650, 1400, 1.0, 0.0), ("end", 650, 1380, 1.12, 0.1)],
            actors=PISTA() + [BARRACA,
                              GENTE(MOCA3, 1300, 2000, 600, danca(7, "dan_l", "dan_r"), mood="happy", some=3.3, d25=prof(2000)),
                              GENTE(MOCA2, 60, 2000, 600, danca(7, "dan_r", "dan_l"), mood="happy", some=3.3, d25=prof(2000)),
                              # ele vem andando do fundo até a frente (a pista abre)
                              GENTE(RAPAZ, 640, 1800, 600, [(0, "stand"), (1.5, "estende")], mood="smirk", talk_voice="R", some=4.0, passos=(0.1, 1.4),
                                    mov=[(0, _fx(660), _fy(1750), 480), (1.4, _fx(640), _fy(2150), RAP_H)]),
                              dict(desenho="mao", x=880, y=2400, esc=1.2, d25=0.7, de=3.3, some=3.95),
                              # 4.0–5.5: Marina de frente, assustada, olhos nele
                              GENTE(MARINA, 640, 2150, MAR_H, [(0, "stand")], mood="scared", look=0.0, noblink=True, de=4.0, some=5.5),
                              # 5.5–fim: ela aceita a mão; a tia, ao fundo, segurada por duas moças que riem
                              GENTE(ROSA, 650, 1880, 520, [(0, "hands_up")], mood="terrified", de=5.5, noblink=True, d25=prof(1880)),
                              GENTE(MOCA1, 480, 1880, 480, [(0, "puxa_tia")], mood="happy", de=5.5, d25=prof(1880)),
                              GENTE(MOCA2, 820, 1880, 480, [(0, "puxa_tia")], mood="happy", de=5.5, flip=True, d25=prof(1880)),
                              GENTE(MARINA, 430, 2150, MAR_H, [(0, "dan_r")], mood="scared", look=0.8, de=5.5, noblink=True),
                              GENTE(RAPAZ, 870, 2150, RAP_H, [(0, "dan_l")], mood="smirk", de=5.5)]),
    # 4 — o rio: dançam na beira, o chão fica mole, "Sete. Você é a sétima.", os seis pares de sapatos, o sapato boiando
    4: dict(bg="rio", tensao=0.7, foco=[(0, 0.5), (2.4, 0.3), (6.4, 1.0), (9.7, 0.0), (14.7, 0.0)],
            cam25=[(0, 760, 1450, 1.05, 0.0), (2.3, 800, 1450, 1.15, 0.08), (2.31, 800, 2000, 1.7, 0.0), (6.3, 800, 2000, 1.9, 0.08),
                   (6.31, 1010, 1455, 2.3, 0.0), (8.6, 1010, 1455, 2.5, 0.04), (9.7, 1010, 1455, 3.4, 0.1), (9.71, 760, 1750, 1.5, 0.0),
                   (10.8, 780, 1760, 1.55, 0.04), (10.81, 788, 1823, 3.2, 0.0), (11.65, 788, 1823, 3.4, 0.04), (11.66, 764, 2186, 1.8, 0.0),
                   (13.2, 324, 2186, 2.4, 0.0), (14.7, 1290, 2186, 2.4, 0.04), (14.71, 70, 2037, 2.4, 0.0), ("end", 70, 2037, 2.7, 0.06)],
            fx=dict(shake=(10.82, 11.5)),
            actors=[dict(desenho="agua", d25=2.25), dict(desenho="sapato_boia", d25=2.17),
                    dict(desenho="pegadas_umidas", x=1030, y=2140, de=2.4, d25=1.0),
                    GENTE(MARINA, 560, 2150, MAR_H, [(0, "dan_r"), (10.3, "recua")], mood="worried", look=0.9, noblink=True,
                          moods=[(6.9, "scared")], mov=balanca(560, 2150, MAR_H, 9.8, 22) + [(10.4, _fx(540), _fy(2150), MAR_H), (16.1, _fx(520), _fy(2150), MAR_H)]),
                    RAP_(1030, [(0, "dan_l")], mood="smirk", talk_voice="R",
                         mov=balanca(1030, 2150, RAP_H, 9.8, 22) + [(10.4, _fx(1010), _fy(2150), RAP_H), (16.1, _fx(1010), _fy(2150), RAP_H)])]),
    # 5 — o chapéu: ela puxa; ele fica de frente, olhos pretos; abaixa e mostra o buraco que respira; vira o Boto, foge e mergulha
    5: dict(bg="rio", tensao=1.0, foco=[(0, 0.4), (1.3, 1.0), (7.5, 0.2)],
            cam25=[(0, 760, 1450, 1.1, 0.0), (1.25, 780, 1450, 1.2, 0.06), (1.26, 640, 1340, 1.6, 0.0), (3.0, 640, 1380, 1.7, 0.04), (4.2, 640, 1330, 1.9, 0.06),
                   (6.4, 640, 1310, 2.1, 0.08), (6.5, 640, 1330, 1.7, 0.0), (7.4, 640, 1330, 1.8, 0.04), (7.5, 700, 1300, 1.0, 0.0), ("end", 700, 1300, 1.08, 0.06)],
            fx=dict(shake=(6.5, 7.3)), flash=6.5,
            actors=[dict(desenho="agua", d25=2.25),
                    # 0–1.3: ela arranca o chapéu dele; ele voa pra mão dela
                    GENTE(MARINA, 560, 2150, MAR_H, [(0, "dan_r"), (0.15, "alcanca")], mood="determined", some=1.3, look=0.9, prop="chapeu", prop_from=1.2),
                    GENTE(RAPAZ, 960, 2150, RAP_H, [(0, "dan_l")], mood="smirk", some=0.55),
                    GENTE(RAPAZ_SEM, 960, 2150, RAP_H, [(0, "dan_l")], mood="calm", de=0.55, some=1.3),
                    dict(desenho="chapeu_voa", de=0.55, ate=1.25, p0=(960, 1385), p1=(789, 1510), arco=190, r=84, d25=1.0),
                    # 1.3–7.5: a cabeça dele, de perto: olhos pretos, abaixa, o buraco respira, vira o Boto e grita
                    dict(desenho="rapaz_cabeca", x=640, y=1330, S=880, de=1.3, some=7.5, bow0=3.0, bow1=4.2, perfil=6.5, d25=1.0),
                    # 7.5–: o Boto de corpo inteiro foge pro rio, pula e mergulha; sobe a nadadeira
                    GENTE(MARINA_CASA, 560, 2150, MAR_H, [(0, "recua")], mood="terrified", look=0.8, de=7.5, noblink=True, prop="chapeu"),
                    dict(desenho="boto_corpo", t0=7.55, tpulo=8.55, x0=960, y0=2150, h0=880, x1=760, y1=1770, h1=520, mergulho=(700, 1590), dur_pulo=0.4,
                         d25=1.0, de=7.5),
                    dict(desenho="nadadeira", x=700, y=1600, de=8.95, d25=1.0)]),
    # 6 — o quarto, 3h da manhã: a rede, o chapéu pingando, três batidas molhadas, a tia pede silêncio; pergunta final
    6: dict(bg="quarto", tensao=0.9, cta_short="w:devolvo", cta_txt=("DEVOLVE", "O CHAPÉU?"), cta_y=200,
            foco=[(0, 0.6), (2.0, 0.2), (3.5, 0.2), (7.4, 0.5), (9.5, 0.3)],
            cam25=[(0, 520, 1480, 1.3, 0.0), (2.0, 520, 1450, 1.5, 0.08), (2.01, 171, 384, 1.6, 0.0), (3.4, 171, 384, 1.9, 0.06),
                   (3.41, 1303, 1900, 1.5, 0.0), (5.2, 1303, 1950, 1.7, 0.06), (5.21, 1200, 1500, 1.3, 0.0), (7.3, 1200, 1560, 1.4, 0.05),
                   (7.31, 560, 1450, 1.15, 0.0), (9.4, 600, 1450, 1.25, 0.05), (9.41, 648, 1152, 1.0, 0.0), ("end", 650, 1180, 1.1, 0.1)],
            fx=dict(shake=("w:Três", "w:molhadas")),
            actors=[dict(layer="qu25_rede_t"),
                    dict(desenho="porta", d25=1.5, batidas=["w:Três+0.1", "w:batidas+0.15", "w:molhadas-0.45"], sombra=3.9, agua=4.4),
                    dict(desenho="gotas", d25=1.0, x=520, y=1740, chao=2040),
                    GENTE(MARINA_CASA, C.QU_REDE[0], C.QU_REDE[1] + 0.255 * 830, 830, [(0, "sit")], mood="scared", look=0.0, noblink=True, prop="chapeu",
                          corte_y=1830, some=3.4),
                    GENTE(MARINA_CASA, C.QU_REDE[0], C.QU_REDE[1] + 0.255 * 830, 830, [(0, "sit")], mood="scared", look=0.0, noblink=True, prop="chapeu",
                          corte_y=1830, de=7.3, moods=[(8.2, "terrified")], looks=[(7.3, 0.0), (10.0, 0.9)]),
                    dict(layer="qu25_rede_f"),
                    GENTE(ROSA, 760, 2120, ROS_H, [(0, "stand"), (7.2, "shh")], mood="scared", look=0.9, noblink=True, de=7.2)]),
}
