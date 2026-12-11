# -*- coding: utf-8 -*-
"""IMAGEM do Short "Mula sem Cabeça" (quem escreve: o agente animador).

VISUAL = {cena: dict(bg=..., cam25=[...], foco=..., actors=[...], fx=..., tensao=...)}   (cena = a mesma chave de falas.FALAS)
  bg="cozinha"                 cenário 2.5D (uma chave de cenas.C25)
  bgs=[(deixa, "pais"), ...]   (extensão deste episódio) troca o cenário DENTRO da cena, num corte seco, a partir da deixa; a câmera
                               muda no mesmo instante com dois keyframes do cam25 separados por 0,01 s (o corte de câmera)
  cam25=[(deixa, cx, cy, zoom, avanço), ...]   câmera em px do plano dos bonecos; deixa = 0 | "w:palavra" | "end-0.5"
  foco=0..1 ou [(deixa, v)]    0 tudo nítido, 1 fundo desfocado (foco no boneco)
  actors=[...]                 bonecos (dict(spec=<cast>, x=fração, y=fração (pés), h=px, keys=[(deixa, pose)], ...)), camadas
                               (dict(layer="<png>", d25=...)) e desenhos (dict(desenho="<nome>", d25=..., de=, some=, ...))
  tensao=0..1                  intensidade da trilha de suspense
  luz_ator=(cor cima, cor baixo, lado, cor do contorno)   luz da cena nos bonecos (aqui: o fogo da mula, laranja, vindo da direita)
DESENHOS novos deste episódio (todos em d_<nome>(w, sh, a, t), w = camada RGBA do plano dos bonecos):
  mula (a criatura de corpo inteiro: corpo, 4 patas com ferraduras, coto de fogo, cauda, brasas), capim (capim do primeiro plano,
  balança), cachorro, pai_dormindo, varal_fogo, vidro_cozinha + cortina_cozinha, abajur, estouro_janela, fechadura, chinelos,
  porta_tras, marcas_brasa, toalha_fogo, fumaca, toalha_levantada, calor (clarão do fogo por cima de tudo), ferradura, brasas_cortina.
"""
import math
import os

import numpy as np
from PIL import ImageChops

from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO...)
from motor import _alpha, _fx, _fy
import motor as _motor

import cenas as C
from cast import BIA, MAE, MAE_CINZA, PAI

# ------------------------------------------------------------------ extensão: cenário que muda dentro da cena (cortes de lugar)
_frame25_orig = _motor.frame25


def _frame25_bgs(sh, t):
    """frame25 com 'bgs': [(deixa, cenário), ...] (troca o cenário num corte seco; o 'bg' da cena vale até a primeira deixa)"""
    if sh.get("bgs"):
        nome = sh["bg"]
        for c, nm in sh["bgs"]:
            if t >= cue(sh, c):
                nome = nm
        if nome != sh["bg"]:
            sh = dict(sh, bg=nome)
    return _frame25_orig(sh, t)


_motor.frame25 = _frame25_bgs

TITULO = dict(linhas=("MEIA-NOITE DE QUINTA PRA SEXTA...", "A MULA", "...ENTROU NA MINHA CASA"), fundo="pasto_fundo")

# luz da cena nos bonecos: (cor em cima, cor embaixo, lado iluminado, contorno de luz). Noite: luar azul. Cenas de fogo usam luz_ator.
FRIO = ((0.82, 0.88, 1.06), (0.6, 0.64, 0.86), 1, (110, 150, 235))
LUZ_BG = dict(pasto=FRIO, quarto=((0.8, 0.86, 1.05), (0.56, 0.6, 0.84), -1, (110, 150, 235)),
              quarto_q=((1.08, 0.98, 0.9), (0.84, 0.76, 0.78), -1, (255, 210, 150)),
              corredor=((0.84, 0.9, 1.06), (0.58, 0.62, 0.86), -1, (120, 160, 240)), corredor_q=((0.96, 0.86, 0.84), (0.62, 0.58, 0.72), -1, (255, 150, 80)),
              porta_f=FRIO, pais=((0.82, 0.88, 1.06), (0.58, 0.62, 0.86), 1, (110, 150, 235)),
              varanda=((0.9, 0.9, 1.0), (0.66, 0.66, 0.84), 1, (255, 170, 100)), cozinha=((0.84, 0.9, 1.06), (0.6, 0.64, 0.88), -1, (110, 150, 235)))
# luz do fogo da mula (vinda da direita) para as cenas dentro da cozinha com o coto aceso
FOGO = ((1.22, 0.98, 0.78), (0.86, 0.62, 0.52), 1, (255, 150, 60))
# a mãe de pé no frio
FRIO_COZ = ((0.84, 0.9, 1.06), (0.6, 0.64, 0.88), -1, (110, 150, 235))

CHAO_Q, CHAO_CZ, CHAO_PA, CHAO_VA = 1960, 1980, 2010, 2030


def _glow(w, x, y, r, cor, k, esc_y=1.0):
    """clarão suave (fogo, luz) alpha-composto no plano; esc_y < 1 achata (luz no chão)"""
    r = max(20, int(round(r / 12.0)) * 12)
    g = glow_sprite(r, cor)
    if esc_y != 1.0:
        g = g.resize((g.width, max(2, int(g.height * esc_y))), Image.BILINEAR)
    w.alpha_composite(_alpha(g, min(1.0, max(0.0, k))), (int(x - g.width / 2), int(y - g.height / 2)))


def _lin(keys, t, sh, default=None):
    """valor interpolado linear entre keyframes (deixa, v, ...) — v número ou tupla; antes do 1º, o 1º; depois do último, o último"""
    if not keys:
        return default
    pts = [(cue(sh, k[0]),) + tuple(k[1:]) for k in keys]
    if t <= pts[0][0]:
        return pts[0][1:]
    for a, b in zip(pts, pts[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(b[0] - a[0], 1e-3)
            return tuple(x + (y - x) * u for x, y in zip(a[1:], b[1:]))
    return pts[-1][1:]


def _degrau(keys, t, sh, default=None):
    """valor do último keyframe (deixa, v) que já passou"""
    v = default
    for k in keys or []:
        if t >= cue(sh, k[0]):
            v = k[1]
    return v


def _rng(seed):
    return np.random.default_rng(int(seed) & 0xFFFFFFFF)


# ================================================================== A MULA SEM CABEÇA
COR_CORPO = (46, 30, 26)
COR_CORPO2 = (22, 14, 13)
FERRO = (92, 96, 108)


def _perna(d, ax, ay, a1, a2, L1, L2, w1, w2, cor, S, hind=False):
    """perna de duas partes: a1 = ângulo da parte de cima (graus, 0 = pra baixo, + = pra frente), a2 = dobra do joelho (recolhe pra trás).
    Devolve o ponto do casco (pé)."""
    r1 = math.radians(a1)
    kx, ky = ax + math.sin(r1) * L1, ay + math.cos(r1) * L1
    r2 = math.radians(a1 - a2) if not hind else math.radians(a1 + a2 * 0.55)
    fx, fy = kx + math.sin(r2) * L2, ky + math.cos(r2) * L2

    def seg(p0, p1, wa, wb):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        return [(p0[0] + nx * wa, p0[1] + ny * wa), (p1[0] + nx * wb, p1[1] + ny * wb), (p1[0] - nx * wb, p1[1] - ny * wb), (p0[0] - nx * wa, p0[1] - ny * wa)]
    d.polygon(seg((ax, ay), (kx, ky), w1, w2 * 1.05), fill=cor, outline=LINE)
    d.ellipse((kx - w2 * 1.15, ky - w2 * 1.15, kx + w2 * 1.15, ky + w2 * 1.15), fill=cor, outline=LINE)
    d.polygon(seg((kx, ky), (fx, fy), w2 * 1.05, w2 * 0.78), fill=cor, outline=LINE)
    # casco de ferro: trapézio com a ferradura clara embaixo
    r = math.radians(a1 - a2) if not hind else r2
    ux, uy = math.sin(r), math.cos(r)
    nx, ny = -uy, ux
    hw = w2 * 1.15
    p0 = (fx + nx * w2 * 0.8, fy + ny * w2 * 0.8)
    p1 = (fx - nx * w2 * 0.8, fy - ny * w2 * 0.8)
    p2 = (fx - nx * hw + ux * S * 0.075, fy - ny * hw + uy * S * 0.075)
    p3 = (fx + nx * hw + ux * S * 0.075, fy + ny * hw + uy * S * 0.075)
    d.polygon([p0, p1, p2, p3], fill=(44, 40, 44), outline=LINE)
    d.line([p3, p2], fill=FERRO, width=max(3, int(S * 0.016)))
    return (fx + ux * S * 0.075, fy + uy * S * 0.075)


def _chama(lay, cx, cy, S, k, tt, seed=0, larg=1.0, alto=1.0, vento=0.0):
    """fogo saindo de (cx, cy) pra cima: línguas em 4 camadas (vermelho, laranja, amarelo, núcleo quase branco); vento > 0 inclina pra trás"""
    r = _rng(seed + 5)
    n = 12
    d = ImageDraw.Draw(lay)
    cores = (((255, 60, 8, 150), 1.0), ((255, 118, 16, 190), 0.82), ((255, 190, 60, 220), 0.6), ((255, 240, 190, 215), 0.3))
    base = []
    for i in range(n):
        base.append((r.uniform(0, 6.28), r.uniform(0.55, 1.0), (i - (n - 1) / 2) * S * 0.03 * larg + r.uniform(-1, 1) * S * 0.015, r.uniform(0.07, 0.12)))
    for cor, esc in cores:
        for ph, hr, ox, wr in base:
            ox = ox * (0.35 + 0.65 * esc)
            hh = S * (0.3 + 0.55 * hr) * k * alto * (0.82 + 0.2 * math.sin(tt * 9 + ph)) * esc ** 0.9
            ww_ = S * wr * larg * esc ** 0.9
            lean = (math.sin(tt * 7 + ph) * 0.05 - vento) * S
            pts = []
            N = 9
            for j in range(N + 1):
                u = j / N
                hw = ww_ * (math.sin(math.pi * (0.06 + 0.94 * u) ** 0.8) * 0.95 + 0.05) * (0.5 + 0.5 * u ** 0.3)
                cxu = cx + ox + lean * u ** 1.6 + math.sin(tt * 8 + ph + u * 5) * S * 0.02 * u
                pts.append((cxu - hw, cy - hh * u))
            for j in range(N, -1, -1):
                u = j / N
                hw = ww_ * (math.sin(math.pi * (0.06 + 0.94 * u) ** 0.8) * 0.95 + 0.05) * (0.5 + 0.5 * u ** 0.3)
                cxu = cx + ox + lean * u ** 1.6 + math.sin(tt * 8 + ph + u * 5) * S * 0.02 * u
                pts.append((cxu + hw, cy - hh * u))
            d.polygon(pts, fill=cor)


def _mula_sprite(S, tt, modo, pesc, fogo, perto_vidro=False, ember=True):
    """a mula de lado, olhando pra direita, em escala S (altura da cernelha): devolve (imagem RGBA, x do centro do corpo, y dos cascos, ponto do coto, cascos)"""
    Wc, Hc = int(S * 2.9), int(S * 3.1)
    ox, oy = S * 1.2, S * 2.5                         # centro do corpo e linha dos cascos
    lay = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lw = max(2, int(S * 0.008))
    if modo == "galope":
        fase, amp, dob, bob, vento = tt * 2 * math.pi * 2.7, 46, 70, 0.05, 0.5
    elif modo == "anda":
        fase, amp, dob, bob, vento = tt * 2 * math.pi * 1.0, 18, 30, 0.012, 0.08
    else:
        fase, amp, dob, bob, vento = tt * 0.5, 1.5, 0, 0.004, 0.0
    by = -abs(math.sin(fase * (1.0 if modo == "galope" else 2.0))) * S * bob + math.sin(tt * 1.6) * S * 0.004
    L1, L2 = S * 0.33, S * 0.25
    pe = []

    def perna(ax, ay, off, hind, mais_escuro=1.0):
        if mais_escuro < 0.9:
            ax -= 0.07
        p = fase + off
        a1 = amp * math.sin(p)
        a2 = dob * max(0.0, math.cos(p))
        c = tuple(int(v * mais_escuro) for v in COR_CORPO)
        return _perna(d, ox + ax * S, oy + ay * S + by, a1, a2, L1, L2, S * 0.07, S * 0.036, c, S, hind=hind)
    pe.append(perna(0.30, -0.66, 3.14, False, 0.7))
    pe.append(perna(-0.34, -0.70, 0.0, True, 0.7))
    # cauda: crina longa, solta, balançando
    rt = _rng(3)
    for i in range(10):
        a0 = math.radians(165 + i * 3 + math.sin(tt * 4 + i) * (10 if modo == "galope" else 3))
        L = S * (0.6 + 0.2 * rt.random())
        px, py = ox - 0.46 * S, oy - 0.84 * S + by
        pts = [(px, py)]
        for u in (0.3, 0.6, 1.0):
            pts.append((px + math.cos(a0) * L * u + math.sin(tt * 6 + i + u * 3) * S * 0.04 * u, py + L * u * u * 0.55 - math.sin(a0) * L * u * 0.25))
        d.line(pts, fill=(14, 10, 10, 255), width=int(S * 0.034), joint="curve")
        d.line(pts, fill=(56, 42, 40, 255), width=int(S * 0.011), joint="curve")
    # corpo: união de elipses (barril, garupa, peito) com contorno e sombra na barriga
    cx0, cy0 = ox, oy - 0.80 * S + by
    mk = Image.new("L", lay.size, 0)
    md = ImageDraw.Draw(mk)
    md.ellipse((cx0 - 0.46 * S, cy0 - 0.17 * S, cx0 + 0.42 * S, cy0 + 0.18 * S), fill=255)
    md.ellipse((cx0 - 0.58 * S, cy0 - 0.24 * S, cx0 - 0.1 * S, cy0 + 0.2 * S), fill=255)
    md.ellipse((cx0 + 0.18 * S, cy0 - 0.22 * S, cx0 + 0.52 * S, cy0 + 0.22 * S), fill=255)
    md.polygon([(cx0 - 0.5 * S, cy0 - 0.2 * S), (cx0 - 0.05 * S, cy0 - 0.27 * S), (cx0 + 0.3 * S, cy0 - 0.25 * S), (cx0 + 0.3 * S, cy0 - 0.05 * S), (cx0 - 0.4 * S, cy0 - 0.05 * S)], fill=255)
    mk = mk.filter(ImageFilter.GaussianBlur(S * 0.018)).point(lambda v: 255 if v > 128 else int(v * 2))
    grad = np.zeros((Hc, Wc, 4), np.uint8)
    yy = np.clip((np.arange(Hc) - (cy0 - 0.25 * S)) / (0.5 * S), 0, 1)[:, None]
    for i in range(3):
        grad[..., i] = (COR_CORPO[i] * 1.15 * (1 - yy) + COR_CORPO2[i] * yy).astype(np.uint8)
    grad[..., 3] = np.asarray(mk)
    # pescoço (antes do contorno do corpo, pra emendar): coluna cônica do ombro até o coto
    th = math.radians(pesc)
    bx_, by_ = cx0 + 0.27 * S, cy0 - 0.1 * S
    Ln = 0.64 * S
    tx, ty = bx_ + math.cos(th) * Ln, by_ - math.sin(th) * Ln
    px_, py_ = math.sin(th), math.cos(th)                  # perpendicular (pro lado de baixo/frente do pescoço)
    wb_, wt_ = 0.19 * S, 0.115 * S
    quad = [(bx_ - px_ * wb_ * -1 - px_ * 0, by_ - py_ * wb_ * -1)]
    quad = [(bx_ - px_ * wb_, by_ - py_ * wb_), (tx - px_ * wt_, ty - py_ * wt_), (tx + px_ * wt_, ty + py_ * wt_), (bx_ + px_ * wb_, by_ + py_ * wb_)]
    nk = Image.new("L", lay.size, 0)
    ImageDraw.Draw(nk).polygon(quad, fill=255)
    ImageDraw.Draw(nk).ellipse((bx_ - wb_, by_ - wb_, bx_ + wb_, by_ + wb_), fill=255)
    nk = nk.filter(ImageFilter.GaussianBlur(S * 0.008))
    uni = ImageChops.lighter(mk, nk)
    ng = np.zeros((Hc, Wc, 4), np.uint8)
    yy2 = np.clip((np.arange(Hc) - (ty - 0.1 * S)) / (1.0 * S), 0, 1)[:, None]
    for i in range(3):
        ng[..., i] = (COR_CORPO[i] * 1.25 * (1 - yy2) + COR_CORPO2[i] * 1.2 * yy2).astype(np.uint8)
    ng[..., 3] = np.asarray(nk)
    lay.alpha_composite(Image.fromarray(grad, "RGBA"))
    lay.alpha_composite(Image.fromarray(ng, "RGBA"))
    # contorno da silhueta (corpo + pescoço) e brilho leve nos músculos
    edge = ImageChops.subtract(uni.filter(ImageFilter.MaxFilter(2 * lw + 1)), uni)
    ol = Image.new("RGBA", lay.size, tuple(LINE[:3]) + (255,))
    ol.putalpha(edge)
    lay.alpha_composite(ol)
    hl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.ellipse((cx0 - 0.5 * S, cy0 - 0.2 * S, cx0 - 0.16 * S, cy0 + 0.1 * S), fill=(130, 90, 70, 34))
    hd.ellipse((cx0 + 0.16 * S, cy0 - 0.18 * S, cx0 + 0.44 * S, cy0 + 0.08 * S), fill=(130, 90, 70, 30))
    hd.ellipse((cx0 - 0.3 * S, cy0 + 0.04 * S, cx0 + 0.3 * S, cy0 + 0.22 * S), fill=(0, 0, 0, 60))
    lay.alpha_composite(hl.filter(ImageFilter.GaussianBlur(S * 0.03)))
    d = ImageDraw.Draw(lay)
    # crina de pelos duros na nuca (o lado de trás/cima do pescoço)
    rm = _rng(8)
    for i in range(12):
        u = i / 11
        mx_ = bx_ + (tx - bx_) * u + px_ * (wb_ * (1 - u) + wt_ * u) * 0.95
        my_ = by_ + (ty - by_) * u + py_ * (wb_ * (1 - u) + wt_ * u) * 0.95
        ang = th + math.radians(80 + rm.uniform(-16, 16) + math.sin(tt * 5 + i) * 8) * -1 + math.radians(180)
        L = S * rm.uniform(0.05, 0.12)
        d.line((mx_, my_, mx_ - math.cos(th + math.radians(rm.uniform(55, 95))) * L, my_ + math.sin(th + math.radians(rm.uniform(55, 95))) * L * 0.0 - L * 0.7),
               fill=(14, 10, 10, 255), width=max(2, int(S * 0.014)))
    # pernas de perto (por cima do corpo)
    pe.append(perna(0.32, -0.64, 0.0, False, 1.0))
    pe.append(perna(-0.32, -0.68, 3.14, True, 1.0))
    if fogo > 0.02:
        fl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        _chama(fl, tx, ty, S, fogo, tt, seed=1, larg=1.1 if not perto_vidro else 2.2, vento=vento)
        fl = fl.filter(ImageFilter.GaussianBlur(max(1.0, S * 0.01)))
        # luz do fogo nas bordas de cima do corpo e do pescoço
        al = lay.getchannel("A")
        sob = Image.new("L", lay.size, 0)
        sob.paste(al, (0, int(S * 0.02)))
        rim = ImageChops.subtract(al, sob).filter(ImageFilter.GaussianBlur(max(1.0, S * 0.006)))
        yy_, xx_ = np.mgrid[0:Hc, 0:Wc].astype(np.float32)
        dist = np.sqrt((xx_ - tx) ** 2 + (yy_ - ty) ** 2) / (S * 1.9)
        k = np.clip(1.15 - dist, 0, 1) * fogo
        rm_ = (np.asarray(rim, np.float32) / 255 * k)[..., None]
        arr = np.asarray(lay, np.float32).copy()
        arr[..., :3] = arr[..., :3] * (1 - rm_ * 0.95) + np.array([255, 150, 70], np.float32) * rm_ * 0.95
        arr[..., :3] += (np.clip(1.0 - dist, 0, 1) ** 1.3 * 78 * fogo)[..., None] * np.array([1.0, 0.45, 0.1], np.float32) * (arr[..., 3:4] / 255)
        lay = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        lay.alpha_composite(fl)
    # o coto: boca da carne chamuscada, brilhando por dentro
    cut = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(cut)
    cd.ellipse((tx - wt_ * 1.2, ty - S * 0.036, tx + wt_ * 1.2, ty + S * 0.036), fill=(30, 12, 8, 255), outline=LINE)
    cd.ellipse((tx - wt_ * 0.95, ty - S * 0.026, tx + wt_ * 0.95, ty + S * 0.026), fill=(255, int(110 + 90 * fogo), 36, 255))
    cd.ellipse((tx - wt_ * 0.5, ty - S * 0.014, tx + wt_ * 0.5, ty + S * 0.014), fill=(255, 238, 190, 255))
    cut = cut.rotate(math.degrees(th) - 90, center=(tx, ty), resample=Image.BILINEAR)
    lay.alpha_composite(cut)
    if ember and fogo > 0.1:
        d = ImageDraw.Draw(lay)
        for i in range(24):
            u = (tt * 0.8 + i * 0.157) % 1.0
            px2 = tx + math.sin(i * 7.3 + tt * 2.3) * S * 0.3 * u - vento * S * u * 0.9
            py2 = ty - u * S * 1.25
            r = max(1.5, S * 0.011 * (1 - u))
            d.ellipse((px2 - r, py2 - r, px2 + r, py2 + r), fill=(255, 180 + int(60 * (1 - u)), 70, int(255 * (1 - u) * fogo)))
    return lay, ox, oy, (tx, ty), pe


def d_mula(w, sh, a, t):
    """a mula sem cabeça, de corpo inteiro. a: path=[(deixa, x, y, S, flip)] (x,y = cascos, S = altura da cernelha), modos=[(deixa, 'galope'|'anda'|'parada')],
    pesc=[(deixa, ângulo do pescoço)], fogo=[(deixa, 0..1)], clip=(x0,y0,x1,y1) (só aparece dentro dessa caixa: lá fora, atrás do vidro), luz=0..1"""
    px = _lin([k[:4] for k in a["path"]], t, sh)
    x, y, S = px
    flip = _degrau([(k[0], k[4]) for k in a["path"]], t, sh, False)
    modo = _degrau(a.get("modos", [(0, "parada")]), t, sh, "parada")
    pesc = _lin(a.get("pesc", [(0, 52)]), t, sh)[0]
    fogo = _lin(a.get("fogo", [(0, 1.0)]), t, sh)[0]
    fogo *= 0.92 + 0.08 * math.sin(t * 17) + 0.05 * math.sin(t * 29)
    lay, ox, oy, (tx, ty), pes = _mula_sprite(S, t, modo, pesc, fogo, a.get("vidro", False))
    s = lay.width
    if flip:
        lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
        tx = s - tx
        ox = s - ox
    px0, py0 = x - ox, y - oy
    luz_k = a.get("luz", 1.0) * fogo
    clip = a.get("clip")
    alvo = w if not clip else Image.new("RGBA", w.size, (0, 0, 0, 0))
    # luz do fogo no ambiente (clarão grande + poça no chão com a forma do corpo)
    if luz_k > 0.05:
        cxm = px0 + tx
        cym = py0 + ty
        _glow(alvo, cxm, cym, S * 1.7, (255, 120, 40), 0.30 * luz_k)
        _glow(alvo, cxm, cym, S * 0.7, (255, 170, 80), 0.42 * luz_k)
        _glow(alvo, x, y, S * 1.5, (255, 110, 30), 0.30 * luz_k, esc_y=0.22)
    alvo.alpha_composite(lay, (int(px0), int(py0)))
    # faíscas e poeira nos cascos no galope
    if modo == "galope":
        r = _rng(int(t * 30))
        dd = ImageDraw.Draw(alvo)
        for (hx, hy) in pes[2:]:
            hxx = (s - hx if flip else hx) + px0
            hyy = hy + py0
            if hyy > y - S * 0.12 and r.random() < 0.8:
                for _ in range(5):
                    a_ = r.uniform(-2.4, -0.5)
                    L = r.uniform(0.04, 0.16) * S
                    dd.line((hxx, hyy, hxx + math.cos(a_) * L * (-1 if not flip else 1), hyy + math.sin(a_) * L), fill=(255, int(180 + 60 * r.random()), 60, 255), width=max(2, int(S * 0.008)))
    if clip:
        m = Image.new("L", w.size, 0)
        ImageDraw.Draw(m).rectangle(clip, fill=255)
        alvo.putalpha(ImageChops.multiply(alvo.getchannel("A"), m))
        w.alpha_composite(alvo)


DESENHOS["mula"] = d_mula


def coto(x, y, S, pesc, flip=False):
    """onde fica o coto (a ponta do pescoço) da mula: mesmo cálculo do _mula_sprite"""
    th = math.radians(pesc)
    dx = 0.27 * S + 0.64 * S * math.cos(th)
    return (x - dx if flip else x + dx, y - 0.9 * S - 0.64 * S * math.sin(th))


def _estado_mula(sh, m, t):
    """posição do coto da mula descrita por m (o mesmo dict do d_mula) no tempo t, e a intensidade do fogo"""
    x, y, S = _lin([k[:4] for k in m["path"]], t, sh)
    flip = _degrau([(k[0], k[4]) for k in m["path"]], t, sh, False)
    pesc = _lin(m.get("pesc", [(0, 52)]), t, sh)[0]
    fogo = _lin(m.get("fogo", [(0, 1.0)]), t, sh)[0]
    return coto(x, y, S, pesc, flip), fogo, (x, y, S)


# ================================================================== capim, cachorro, pai
_CAP = {}


def d_capim(w, sh, a, t):
    """o capim do primeiro plano balançando (o capim do próprio cenário: base presa, pontas balançando mais)"""
    if "img" not in _CAP:
        im = Image.open(os.path.join(BG, "pasto_capim.png")).convert("RGBA")
        bb = im.getchannel("A").getbbox()
        _CAP["bb"] = bb
        _CAP["img"] = np.asarray(im.crop(bb))
    arr = _CAP["img"]
    h, wd = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:wd]
    alto = (1 - yy / h) ** 1.3
    dx = (np.sin(t * 1.5 + yy * 0.012 + xx * 0.004) * 9 + np.sin(t * 2.7 + xx * 0.01) * 4) * alto * a.get("amp", 1.0)
    sx = np.clip(np.round(xx - dx).astype(int), 0, wd - 1)
    out = Image.fromarray(arr[yy, sx], "RGBA")
    w.alpha_composite(out, (_CAP["bb"][0], _CAP["bb"][1]))


def d_cachorro(w, sh, a, t):
    """vira-lata caramelo encolhido, tremendo, rabo entre as pernas, olhos arregalados refletindo o fogo"""
    x, y, s = a["x"], a["y"], a.get("s", 1.0)
    tr = math.sin(t * 45) * 2.2 * s + math.sin(t * 31) * 1.2 * s
    lay = Image.new("RGBA", (int(420 * s), int(260 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = 210 * s + tr, 150 * s
    pel = (196, 134, 70)
    esc = (150, 96, 50)
    claro = (232, 190, 120)
    d.ellipse((cx - 100 * s, cy + 60 * s, cx + 100 * s, cy + 90 * s), fill=(0, 0, 0, 90))
    d.ellipse((cx - 98 * s, cy - 30 * s, cx + 80 * s, cy + 74 * s), fill=pel, outline=LINE, width=3)                     # corpo agachado
    d.ellipse((cx - 70 * s, cy - 18 * s, cx + 20 * s, cy + 30 * s), fill=(214, 156, 90))
    d.polygon([(cx - 96 * s, cy + 20 * s), (cx - 140 * s, cy + 56 * s), (cx - 110 * s, cy + 74 * s), (cx - 70 * s, cy + 50 * s)], fill=esc, outline=LINE)   # rabo entre as pernas
    d.ellipse((cx + 40 * s, cy + 30 * s, cx + 112 * s, cy + 76 * s), fill=claro, outline=LINE, width=3)                  # patas da frente
    d.line((cx + 76 * s, cy + 36 * s, cx + 76 * s, cy + 74 * s), fill=LINE, width=2)
    hx, hy = cx + 74 * s, cy - 6 * s                                                                                    # cabeça baixa
    d.ellipse((hx - 42 * s, hy - 40 * s, hx + 44 * s, hy + 38 * s), fill=pel, outline=LINE, width=3)
    d.ellipse((hx + 6 * s, hy + 2 * s, hx + 66 * s, hy + 40 * s), fill=claro, outline=LINE, width=3)                     # focinho
    d.ellipse((hx + 50 * s, hy + 6 * s, hx + 66 * s, hy + 20 * s), fill=(24, 18, 18))
    d.polygon([(hx - 36 * s, hy - 24 * s), (hx - 64 * s, hy + 10 * s), (hx - 40 * s, hy + 30 * s), (hx - 16 * s, hy - 4 * s)], fill=esc, outline=LINE)       # orelha caída
    for ex in (hx - 6 * s, hx + 26 * s):                                                                                # olhos arregalados
        d.ellipse((ex - 11 * s, hy - 20 * s, ex + 11 * s, hy + 4 * s), fill=(250, 246, 236), outline=LINE, width=2)
        d.ellipse((ex - 4 * s, hy - 14 * s, ex + 6 * s, hy - 2 * s), fill=(30, 20, 16))
        d.ellipse((ex - 1 * s, hy - 12 * s, ex + 3 * s, hy - 8 * s), fill=(255, 200, 120))
    lay = lay.filter(ImageFilter.GaussianBlur(0.6))
    w.alpha_composite(lay, (int(x - cx), int(y - cy - 74 * s)))
    _glow(w, x + 40, y - 40, 120, (255, 140, 50), a.get("luz", 0.0) * (0.6 + 0.4 * math.sin(t * 9)))


def d_pai_dormindo(w, sh, a, t):
    """o pai dormindo de boca aberta na cama da esquerda (o peito sobe e desce, a boca mexe)"""
    hx, hy = 390, 1240
    r = 52
    resp = math.sin(t * 1.9)
    lay = Image.new("RGBA", (460, 640), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ox, oy = 230 - hx, 60 - (hy - 90)
    # corpo sob o cobertor: ombros e tronco, pernas e pés fazem calombos
    cob = (74, 104, 134)
    mold = [(hx - 140, 1290), (hx - 120, 1330 - 6 * resp), (hx - 110, 1700), (hx + 110, 1700), (hx + 120, 1330 - 6 * resp), (hx + 140, 1290)]
    d.polygon([(x + ox, y + oy) for x, y in mold], fill=cob, outline=LINE)
    d.ellipse((hx - 128 + ox, 1286 + oy - 6 * resp, hx + 128 + ox, 1366 + oy - 6 * resp), fill=(84, 116, 148), outline=LINE, width=3)     # ombros
    d.ellipse((hx - 100 + ox, 1600 + oy, hx - 30 + ox, 1690 + oy), fill=(80, 110, 140), outline=LINE, width=3)                         # pés
    d.ellipse((hx + 30 + ox, 1604 + oy, hx + 100 + ox, 1694 + oy), fill=(80, 110, 140), outline=LINE, width=3)
    for k in range(6):                                                                                                  # dobras do cobertor
        d.arc((hx - 100 + ox + k * 30, 1380 + oy + k * 40, hx + 40 + ox + k * 30, 1440 + oy + k * 40), 190, 340, fill=(44, 66, 90, 255), width=3)
    # cabeça no travesseiro, boca aberta
    d.ellipse((hx - r + ox, hy - r + oy, hx + r + ox, hy + r + oy), fill=(214, 172, 138), outline=LINE, width=3)
    d.chord((hx - r * 1.04 + ox, hy - r * 1.06 + oy, hx + r * 1.04 + ox, hy + r * 0.1 + oy), 180, 360, fill=(110, 102, 98), outline=LINE, width=3)
    for sg in (-1, 1):
        d.arc((hx + sg * 20 - 12 + ox, hy - 6 + oy, hx + sg * 20 + 12 + ox, hy + 10 + oy), 20, 160, fill=LINE, width=3)
        d.line((hx + sg * 20 - 14 + ox, hy - 16 + oy, hx + sg * 20 + 12 + ox, hy - 20 + oy), fill=(80, 74, 70), width=4)
    ab = 8 + 4 * max(0, math.sin(t * 1.9 + 1.0))
    d.ellipse((hx - 14 + ox, hy + 20 + oy, hx + 14 + ox, hy + 20 + ab * 2 + oy), fill=(60, 18, 22), outline=LINE, width=2)
    d.line((hx - 16 + ox, hy + 34 + oy, hx + 16 + ox, hy + 34 + oy), fill=(150, 110, 100), width=1)
    d.arc((hx - 26 + ox, hy + 4 + oy, hx - 4 + ox, hy + 24 + oy), 20, 160, fill=(150, 112, 94), width=2)
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.5)), (int(hx - 230), int(hy - 150)))
    # luar azulado nas bordas de cima da cabeça
    _glow(w, hx, hy - 30, 90, (110, 150, 230), 0.12)


# ================================================================== o varal pegando fogo
def d_varal_fogo(w, sh, a, t):
    """fogo nas pontas das roupas do varal (só as pontas), que vai subindo um pouco; pedaços em brasa caem"""
    t0 = cue(sh, a.get("de", 0))
    if t < t0:
        return
    u = min(1.0, (t - t0) / a.get("cresce", 1.3))
    xa, xb, yl = C.VA_VARAL
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = _rng(11)
    for k, (cx_, larg, alt, cor, tipo) in enumerate(C.ROUPAS_VARAL):
        sag = 26 * (1 - ((cx_ - (xa + xb) / 2) / ((xb - xa) / 2)) ** 2)
        yb = yl - 4 + sag + alt
        gu = max(0.0, min(1.0, u * 1.3 - 0.15 * k))
        queima = alt * 0.16 * gu                           # só as pontas: no máximo ~16% do pano
        pts = [(cx_ - larg / 2, yb + 2), (cx_ + larg / 2, yb + 2)]
        n = 9
        topo = [(cx_ + larg / 2 - i * larg / n, yb - queima * (0.5 + 0.5 * math.sin(i * 2.1 + k) ** 2)) for i in range(n + 1)]
        d.polygon(pts + topo, fill=(26, 18, 16, 245))
        d.line(topo, fill=(255, 120, 30, int(255 * gu)), width=4)
        w.alpha_composite(lay)
        lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        if gu > 0.05:
            fl = Image.new("RGBA", (int(larg * 2.4), 520), (0, 0, 0, 0))
            for i in range(3):
                fxx = fl.width / 2 + (i - 1) * larg * 0.32
                _chama(fl, fxx, 470 - queima * 0.2, 230 * (0.8 + 0.2 * (i % 2)), gu, t + i * 0.37 + k, seed=k * 3 + i, larg=1.6, alto=0.9)
            fl = fl.filter(ImageFilter.GaussianBlur(1.5))
            w.alpha_composite(fl, (int(cx_ - fl.width / 2), int(yb - 470 + queima * 0.2 + 10)))
            _glow(w, cx_, yb - 60, 190, (255, 130, 40), 0.3 * gu)
    # pedaços em brasa caindo
    dd = ImageDraw.Draw(w)
    for i in range(14):
        tt = (t - t0 - 0.5 - i * 0.12)
        if tt < 0:
            continue
        cx_, larg, alt, _, _ = C.ROUPAS_VARAL[i % len(C.ROUPAS_VARAL)]
        px_ = cx_ + math.sin(i * 5.1) * larg * 0.4 + math.sin(tt * 3 + i) * 12
        py_ = yl + alt - 30 + tt * 230 + 120 * tt * tt * 0
        if py_ > 1990:
            continue
        al = int(255 * max(0, 1 - tt / 1.5))
        dd.polygon([(px_ - 8, py_), (px_ + 8, py_ - 3), (px_ + 6, py_ + 9), (px_ - 7, py_ + 8)], fill=(255, 150, 40, al))
        _glow(w, px_, py_, 36, (255, 140, 40), 0.35 * al / 255)


# ================================================================== janela da cozinha (vidro, caixilho, trincas, voile)
def _trincas(P0, u1, u2, seed=2):
    """segmentos das trincas a partir do ponto P0: u1 = linha única (0..1), u2 = teia (0..1)"""
    r = _rng(seed)
    x0, y0, x1, y1 = C.CZ_JAN
    seg = []
    ang0 = [-0.35, 0.5, 2.6, 3.7, 4.9, 5.7, 1.5, 4.3]
    for k, a0 in enumerate(ang0):
        n = 9
        L = r.uniform(190, 360)
        pts = [P0]
        a_ = a0
        for j in range(n):
            a_ += r.uniform(-0.28, 0.28)
            st = L / n
            pts.append((pts[-1][0] + math.cos(a_) * st, pts[-1][1] + math.sin(a_) * st))
        seg.append((k, pts))
    out = []
    for k, pts in seg:
        if k == 0:
            m = int(len(pts) * min(1.0, u1 * 1.6))
        else:
            m = int(len(pts) * max(0.0, min(1.0, (u2 - 0.08 * k) * 1.6)))
        if m >= 2:
            out.append(pts[:m])
    if u2 > 0.35:                                                       # anéis da teia
        for j, rad in enumerate((50, 95, 150)):
            if u2 > 0.35 + 0.18 * j:
                ring = [(P0[0] + math.cos(a_) * rad * r.uniform(0.9, 1.1), P0[1] + math.sin(a_) * rad * r.uniform(0.9, 1.1)) for a_ in np.linspace(-0.3, 5.9, 12)]
                out.append(ring)
    return out


def d_vidro_cozinha(w, sh, a, t):
    """o vidro do janelão: reflexo, caixilho de madeira, a mancha de fogo colada e as trincas (linha, depois teia; ou 'trinca=1' = já rachado)"""
    x0, y0, x1, y1 = C.CZ_JAN
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((x0, y0, x1, y1), fill=(150, 190, 230, 26))
    for off, wd, al in ((60, 22, 40), (120, 8, 34), (250, 30, 30)):
        d.polygon([(x0 + off, y0), (x0 + off + wd, y0), (x0 + off + wd - 130, y1), (x0 + off - 130, y1)], fill=(220, 236, 255, al))
    P0 = a["ponto"]
    fogo = _lin(a.get("fogo", [(0, 0.0)]), t, sh)[0] if a.get("fogo") else 0.0
    if fogo > 0.03:                                                   # o fogo achatado no vidro
        fl = Image.new("RGBA", w.size, (0, 0, 0, 0))
        _chama(fl, P0[0], P0[1] + 10, 150, fogo, t, seed=4, larg=2.4, alto=0.55)
        lay.alpha_composite(fl.filter(ImageFilter.GaussianBlur(3)))
        _glow(lay, P0[0], P0[1], 150, (255, 150, 60), 0.55 * fogo)
    if a.get("trinca"):
        u1, u2 = 1.0, 1.0
    else:
        u1 = (t - cue(sh, a["t1"])) / 0.9 if a.get("t1") is not None else 0.0
        u2 = (t - cue(sh, a["t2"])) / 1.4 if a.get("t2") is not None else 0.0
        u1, u2 = max(0.0, min(1.0, u1)), max(0.0, min(1.0, u2))
    lines = _trincas(P0, u1, u2)
    for pts in lines:
        d.line([(px + 2, py + 2) for px, py in pts], fill=(10, 10, 20, 170), width=5)
    for pts in lines:
        d.line(pts, fill=(244, 248, 255, 250), width=3)
    # caixilho (madeira branca): moldura interna e travessas
    for box in ((x0, y0, x1, y0 + 14), (x0, y1 - 14, x1, y1), (x0, y0, x0 + 14, y1), (x1 - 14, y0, x1, y1), ((x0 + x1) / 2 - 7, y0, (x0 + x1) / 2 + 7, y1), (x0, (y0 + y1) / 2 - 7, x1, (y0 + y1) / 2 + 7)):
        d.rectangle(box, fill=(222, 216, 202, 255), outline=(40, 32, 28, 255), width=2)
    w.alpha_composite(lay)


def d_cortina_cozinha(w, sh, a, t):
    """voile na frente do vidro (a mula, atrás, aparece vulto) e as cortinas laterais; o fogo do outro lado a esquenta e escurece"""
    x0, y0, x1, y1 = C.CZ_JAN
    k = _lin(a.get("calor", [(0, 0.0)]), t, sh)[0]
    P0 = a.get("ponto", ((x0 + x1) / 2, (y0 + y1) / 2))
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ond = math.sin(t * 1.3) * 3
    d.polygon([(x0 + 40, y0 - 10), (x1 - 40, y0 - 10), (x1 - 30 + ond, y1 + 10), (x0 + 30 + ond, y1 + 10)], fill=(236, 232, 224, 30))
    for i in range(7):
        xx = x0 + 70 + i * 36
        d.line((xx, y0, xx + ond, y1), fill=(255, 255, 255, 22), width=3)
    if k > 0.02:                                                      # o calor: escurece e acende de laranja em volta do coto
        d.polygon([(x0 + 40, y0 - 10), (x1 - 40, y0 - 10), (x1 - 30 + ond, y1 + 10), (x0 + 30 + ond, y1 + 10)], fill=(40, 16, 8, int(42 * k)))
    for lado in (-1, 1):                                              # abas laterais, presas nos cantos
        xb = x0 - 14 if lado < 0 else x1 + 14
        pts = [(xb, y0 - 30), (xb + lado * 110, y0 - 30), (xb + lado * 74 + math.sin(t * 1.1) * 3 * lado, y1 + 30), (xb - lado * 8, y1 + 30)]
        d.polygon(pts, fill=(214, 204, 176, 255), outline=(40, 32, 28, 255))
        for j in range(1, 5):
            d.line((xb + lado * j * 22, y0 - 20, xb + lado * (j * 15), y1 + 24), fill=(150, 140, 116, 200), width=3)
        if a.get("queimada"):
            d.polygon([(xb, y1 - 80), (xb + lado * 70, y1 - 60), (xb + lado * 66, y1 + 30), (xb - lado * 8, y1 + 30)], fill=(54, 38, 30, 170))
    d.rectangle((x0 - 150, y0 - 52, x1 + 150, y0 - 32), fill=(100, 72, 50, 255), outline=(30, 22, 18, 255), width=2)
    w.alpha_composite(lay)
    if k > 0.02:
        _glow(w, P0[0], P0[1], 260, (255, 120, 40), 0.42 * k * (0.85 + 0.15 * math.sin(t * 13)))
        _glow(w, P0[0], P0[1] + 120, 380, (255, 110, 30), 0.22 * k)


def d_brasas_cortina(w, sh, a, t):
    """brasas e fiapos de cortina queimada caindo, devagar, na frente da janela"""
    x0, y0, x1, y1 = C.CZ_JAN
    t0 = cue(sh, a.get("de", 0))
    if t < t0:
        return
    dd = ImageDraw.Draw(w)
    for i in range(26):
        ciclo = 2.6 + (i % 5) * 0.3
        u = ((t - t0) / ciclo + i * 0.137) % 1.0
        px_ = x0 + 30 + (i * 53) % (x1 - x0 - 60) + math.sin(t * 2 + i) * 14
        py_ = y0 + 10 + u * (y1 - y0 + 300)
        r = 3 + (i % 3)
        dd.ellipse((px_ - r, py_ - r, px_ + r, py_ + r), fill=(255, 150 + (i * 9) % 80, 50, int(255 * (1 - u))))
    _glow(w, (x0 + x1) / 2, y0 + 60, 200, (255, 120, 40), 0.18 * (0.8 + 0.2 * math.sin(t * 5)))


# ================================================================== corredor: abajur que cai, janela que estoura
def _aparador():
    tl, tr_ = C._wp(1, 1010, 0.34), C._wp(1, 1300, 0.34)
    cx = (tl[0] + tr_[0]) / 2 - 20
    cy = (tl[1] + tr_[1]) / 2 + 8
    return cx, cy


def d_abajur(w, sh, a, t):
    """abajur do aparador (apagado). Cai na deixa 'cai': gira, bate no chão e rola um pouco"""
    bx, by = _aparador()
    tc = cue(sh, a["cai"]) if a.get("cai") is not None else 1e9
    u = max(0.0, t - tc)
    chao = C._wp(1, 1030, 0.0)[1] + 26
    ang = 0.0
    px, py = bx, by
    if u > 0:
        q = min(1.0, u / 0.55)
        ang = -100 * q * q
        px = bx - 130 * q
        py = by + (chao - by) * q * q
        if u > 0.55:
            b = u - 0.55
            py = chao - abs(math.sin(b * 9)) * 26 * math.exp(-b * 4)
            px = bx - 130 - min(b, 0.5) * 60
            ang = -100 - min(b, 0.5) * 14
    lay = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = 150, 220
    d.ellipse((cx - 30, cy - 8, cx + 30, cy + 10), fill=(120, 96, 64, 255), outline=LINE, width=2)
    d.rectangle((cx - 5, cy - 90, cx + 5, cy), fill=(160, 140, 110, 255), outline=LINE, width=1)
    d.polygon([(cx - 26, cy - 150), (cx + 26, cy - 150), (cx + 44, cy - 84), (cx - 44, cy - 84)], fill=(232, 214, 172, 255), outline=LINE)
    for xx in (-14, 0, 14):
        d.line((cx + xx * 0.6, cy - 148, cx + xx * 1.4, cy - 86), fill=(190, 170, 130, 200), width=2)
    lay = lay.rotate(ang, center=(cx, cy), resample=Image.BILINEAR)
    esc = 1.0
    w.alpha_composite(lay, (int(px - cx), int(py - cy)))


def d_estouro_janela(w, sh, a, t):
    """a janela do corredor estoura: clarão, cacos de vidro voando pra dentro, brasas e luz quente que fica"""
    te = cue(sh, a["de"])
    u = t - te
    jx = (C.CO_JAN[0] + C.CO_JAN[1]) / 2
    jy = C._wp(-1, jx, 0.56)[1]
    if u < 0:
        return
    if u < 0.5:
        _glow(w, jx + 40, jy, 520, (255, 220, 160), 0.9 * (1 - u / 0.5) ** 1.5)
    r = _rng(21)
    dd = ImageDraw.Draw(w)
    for i in range(70):
        vx, vy = r.uniform(120, 760), r.uniform(-420, 120)
        rot = r.uniform(0, 6.28) + u * r.uniform(-9, 9)
        sz = r.uniform(7, 24)
        px_ = jx + 10 + vx * u
        py_ = jy + r.uniform(-150, 160) + vy * u + 700 * u * u
        al = int(255 * max(0.0, 1 - max(0.0, u - 1.1) / 0.9))
        if al <= 0 or py_ > 2250:
            continue
        pts = [(px_ + math.cos(rot + k * 2.1) * sz * (0.6 + 0.5 * ((k + i) % 2)), py_ + math.sin(rot + k * 2.1) * sz * 0.8) for k in range(3)]
        dd.polygon(pts, fill=(200, 226, 250, al), outline=(255, 255, 255, al))
    for i in range(40):
        vx, vy = r.uniform(60, 500), r.uniform(-300, 120)
        px_ = jx + vx * min(u, 1.6) * 0.8
        py_ = jy + r.uniform(-120, 140) + vy * min(u, 1.6) * 0.8 + 90 * u
        al = int(230 * max(0.0, 1 - u / 2.4))
        if al > 0:
            rr = r.uniform(2, 5)
            dd.ellipse((px_ - rr, py_ - rr, px_ + rr, py_ + rr), fill=(255, 160, 60, al))
    _glow(w, jx + 60, jy, 330, (255, 120, 40), 0.35 * (0.8 + 0.2 * math.sin(t * 12)))


# ================================================================== a porta da frente (plano baixo): o sopro pela fechadura
def d_fechadura(w, sh, a, t):
    """fresta laranja embaixo da porta o tempo todo; a partir de 'sopro', pulsos lentos de luz pelo buraco da fechadura (respiração do bicho)"""
    fx, fy = C.PF_FECH
    x0, y0, x1, y1 = C.PF_PORTA
    base = 0.45 + 0.1 * math.sin(t * 11) + 0.06 * math.sin(t * 23)
    ts = cue(sh, a["sopro"]) if a.get("sopro") is not None else 1e9
    k = 0.0
    if t > ts:
        ciclo = (t - ts) % 2.8
        k = (math.sin(min(ciclo / 1.5, 1.0) * math.pi) if ciclo < 1.5 else 0.0) ** 1.2
        k = max(k, 0.12)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((x0 + 4, y1 - 22, x1 - 4, y1 + 4), fill=(255, int(120 + 60 * base), 40, int(200 * base)))                 # fresta de baixo
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
    _glow(w, (x0 + x1) / 2, y1 + 40, 420, (255, 110, 30), 0.30 * base, esc_y=0.28)                                    # poça de luz no tapete
    if k > 0.01:
        _glow(w, fx, fy + 20, 120, (255, 170, 80), 0.85 * k)
        _glow(w, fx, fy + 20, 40, (255, 240, 200), 0.95 * k)
        _glow(w, fx - 40, fy + 380, 340, (255, 110, 30), 0.34 * k, esc_y=1.4)                                           # a luz espalhada na porta
        _glow(w, 700, 1960, 380, (255, 100, 30), 0.32 * k, esc_y=0.32)                                                 # mancha no tapete
        ray = Image.new("RGBA", w.size, (0, 0, 0, 0))
        rd = ImageDraw.Draw(ray)
        for dx in (-160, -60, 40, 140):
            rd.polygon([(fx - 3, fy + 22), (fx + 3, fy + 22), (fx + dx * 2.2 + 18, fy + 900), (fx + dx * 2.2 - 18, fy + 900)], fill=(255, 150, 60, int(55 * k)))
        w.alpha_composite(ray.filter(ImageFilter.GaussianBlur(10)))
        rr = _rng(int(t * 8))
        dd = ImageDraw.Draw(w)
        for i in range(8):
            u = (t * 0.6 + i * 0.125) % 1.0
            px_ = fx + math.sin(i * 3.1 + t) * 26 - u * 40
            py_ = fy + 20 + u * 220
            dd.ellipse((px_ - 3, py_ - 3, px_ + 3, py_ + 3), fill=(255, 170, 70, int(230 * (1 - u) * k)))


def d_chinelos(w, sh, a, t):
    """chinelos de dedo da mãe, embaixo da cama (n = 2 ou 1)"""
    x, y = a["x"], a["y"]
    n = a.get("n", 2)
    for i in range(n):
        cx = x + i * 78
        cy = y + i * 4
        lay = Image.new("RGBA", (130, 70), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.ellipse((12, 28, 118, 58), fill=(0, 0, 0, 90))
        d.polygon([(20, 40), (36, 14), (84, 12), (108, 28), (104, 44), (60, 48)], fill=(236, 120, 150, 255), outline=LINE)
        d.polygon([(26, 40), (38, 20), (80, 18), (96, 30), (94, 40), (58, 44)], fill=(250, 190, 205, 255))
        d.line((62, 18, 70, 34), fill=(60, 110, 190, 255), width=5)
        d.line((62, 18, 48, 34), fill=(60, 110, 190, 255), width=5)
        d.line((62, 18, 62, 12), fill=(60, 110, 190, 255), width=5)
        w.alpha_composite(lay.rotate(-8 + i * 12, resample=Image.BILINEAR), (int(cx - 65), int(cy - 40)))


DESENHOS.update(capim=d_capim, cachorro=d_cachorro, pai_dormindo=d_pai_dormindo, varal_fogo=d_varal_fogo, vidro_cozinha=d_vidro_cozinha,
                cortina_cozinha=d_cortina_cozinha, brasas_cortina=d_brasas_cortina, abajur=d_abajur, estouro_janela=d_estouro_janela,
                fechadura=d_fechadura, chinelos=d_chinelos)


_CAM = {}


def d_camada(w, sh, a, t):
    """uma camada PNG do cenário (mesa etc.) que respeita 'de'/'some' (a camada comum do motor ignora)"""
    n = a["layer"]
    if n not in _CAM:
        _CAM[n] = Image.open(os.path.join(BG, n + ".png")).convert("RGBA")
    w.alpha_composite(_CAM[n])


DESENHOS["camada"] = d_camada


# ================================================================== cozinha: porta dos fundos, marcas de brasa, toalha, fumaça, calor
def d_porta_tras(w, sh, a, t):
    """folha da porta dos fundos (abre pra dentro, sozinha) com luz laranja pela fresta; no chão, a luz e a sombra do bicho"""
    x0, y0, x1, y1 = C.CZ_PORTA
    ang = _lin(a.get("abre", [(0, 0.0)]), t, sh)[0]
    th = math.radians(ang)
    ease_ = ease(ang / 80.0)
    xf = x0 + (x1 - x0) * math.cos(th)
    ext = 70 * math.sin(th)
    ok = a.get("fogo_fora", 1.0)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    quad = [(x0, y0), (xf, y0 - ext * 0.9), (xf, y1 + ext * 0.5), (x0, y1)]
    d.polygon(quad, fill=(104, 68, 44, 255), outline=(20, 14, 12, 255))
    # tábuas e almofadas na folha (se encolhem junto)
    for i in range(1, 5):
        xx = x0 + (xf - x0) * i / 5
        d.line((xx, y0 - ext * 0.9 * i / 5, xx, y1 + ext * 0.5 * i / 5), fill=(70, 44, 28, 255), width=3)
    for (fa, fb) in ((0.08, 0.4), (0.5, 0.92)):
        ya0, ya1 = y0 + (y1 - y0) * fa, y0 + (y1 - y0) * fb
        d.polygon([(x0 + (xf - x0) * 0.14, ya0), (x0 + (xf - x0) * 0.86, ya0 - ext * 0.5), (x0 + (xf - x0) * 0.86, ya1 + ext * 0.3), (x0 + (xf - x0) * 0.14, ya1)], fill=(92, 58, 38, 255), outline=(50, 32, 22, 255))
    d.ellipse((xf - 30 * math.cos(th) - 12, (y0 + y1) / 2 - 12, xf - 30 * math.cos(th) + 12, (y0 + y1) / 2 + 12), fill=(210, 176, 80, 255), outline=LINE, width=2)
    lay = lay.filter(ImageFilter.GaussianBlur(0.6))
    w.alpha_composite(lay)
    # luz do fogo atrás da porta: fresta fina nas bordas e, se aberta, o vão aceso
    glow_k = ok * (0.8 + 0.12 * math.sin(t * 10) + 0.06 * math.sin(t * 23))
    fr = Image.new("RGBA", w.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(fr)
    fd.line((x1 - 3, y0 + 4, x1 - 3, y1), fill=(255, 150, 60, int(230 * glow_k)), width=5)
    fd.line((x0 + 6, y0 - 2, x1, y0 - 2), fill=(255, 150, 60, int(160 * glow_k)), width=4)
    fd.line((x0 + 4, y1 - 4, x1 - 4, y1 - 4), fill=(255, 150, 60, int(220 * glow_k)), width=6)
    w.alpha_composite(fr.filter(ImageFilter.GaussianBlur(3)))
    _glow(w, (x0 + x1) / 2, y1 - 20, 260, (255, 110, 30), 0.34 * glow_k * (0.5 + 0.5 * ease_), esc_y=0.5)
    if ang > 4:
        ab = ease_
        _glow(w, (x0 + x1) / 2 + 40, (y0 + y1) / 2, 330, (255, 120, 40), 0.35 * ab * glow_k)
        sh_ = Image.new("RGBA", w.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh_)
        sd.polygon([(x0 + 10, y1 + 4), (x1 - 10, y1 + 4), (x1 - 330, 1960), (x0 - 520, 1960)], fill=(255, 130, 50, int(72 * ab * glow_k)))       # luz no piso
        if a.get("sombra") is not None and cue(sh, a["sombra"][0]) <= t < cue(sh, a["sombra"][1]):
            sd.ellipse((x0 - 380, 1720, x1 - 40, 1930), fill=(6, 4, 8, int(120 * ab)))                                                            # sombra enorme da mula
            sd.polygon([(x1 - 120, 1690), (x1 - 60, 1700), (x0 - 90, 1860), (x0 - 150, 1800)], fill=(6, 4, 8, int(110 * ab)))
        w.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(12)))
        rr = _rng(5)
        dd = ImageDraw.Draw(w)
        for i in range(16):                                           # brasas voando pela fresta
            u = (t * 0.5 + i * 0.0625) % 1.0
            px_ = x0 + 30 + (i * 37) % (x1 - x0 - 40) - u * 90
            py_ = y1 - 40 - u * 520 * (0.4 + 0.6 * ((i * 7) % 5) / 5) + 80
            dd.ellipse((px_ - 3, py_ - 3, px_ + 3, py_ + 3), fill=(255, 170, 70, int(230 * (1 - u) * ab)))


def d_marcas_brasa(w, sh, a, t):
    """marcas de casco queimadas no piso: aparecem em brasa laranja viva quando o casco pisa e vão esfriando até virar carvão com fumaça.
    a['pts'] = [(deixa, x, y)] ; a['fixo']=True: todas já esfriadas (cenas seguintes)"""
    r = _rng(7)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    glow_list = []
    for i, (tc, x, y) in enumerate(a["pts"]):
        tt = 99.0 if a.get("fixo") else t - cue(sh, tc)
        if tt < 0:
            continue
        vivo = max(0.0, 1.0 - tt / 2.2)
        d.ellipse((x - 44, y - 11, x + 44, y + 11), fill=(24, 18, 16, 235))
        d.ellipse((x - 30, y - 7, x + 30, y + 7), fill=(10, 8, 8, 235))
        if vivo > 0.02 or True:
            kk = max(vivo, 0.10) * (0.85 + 0.15 * math.sin(t * 12 + i))
            d.ellipse((x - 36, y - 9, x + 36, y + 9), outline=(255, int(100 + 90 * vivo), 30, int(255 * kk)), width=4)
            d.ellipse((x - 22, y - 5, x + 22, y + 5), fill=(255, int(120 + 80 * vivo), 40, int(160 * kk)))
            glow_list.append((x, y, kk))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))
    for x, y, kk in glow_list:
        _glow(w, x, y, 80, (255, 120, 40), 0.5 * kk, esc_y=0.4)
    dd = ImageDraw.Draw(w)
    for i, (tc, x, y) in enumerate(a["pts"]):                          # fiozinho de fumaça de cada marca
        tt = 99.0 if a.get("fixo") else t - cue(sh, tc)
        if tt < 0 or (a.get("fixo") and i % 2):
            continue
        for j in range(5):
            u = ((t * 0.35 + j * 0.2 + i * 0.07) % 1.0)
            px_ = x + math.sin(u * 5 + i + j) * 16 + u * 14
            py_ = y - 8 - u * 150
            rr_ = 6 + u * 20
            al = int(60 * (1 - u) * (0.6 if a.get("fixo") else 1.0))
            dd.ellipse((px_ - rr_, py_ - rr_, px_ + rr_, py_ + rr_), fill=(150, 150, 156, al))


def d_fumaca(w, sh, a, t):
    """fumaça cinza subindo e abrindo em (x, y). a: de/some, k (intensidade), larg"""
    k = a.get("k", 1.0)
    x, y = a["x"], a["y"]
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for j in range(14):
        u = ((t * 0.28 + j / 14.0) % 1.0)
        px_ = x + math.sin(u * 6 + j * 1.7) * a.get("larg", 40) * u + (j % 3 - 1) * 12
        py_ = y - u * a.get("alt", 360)
        rr_ = 14 + u * 54
        d.ellipse((px_ - rr_, py_ - rr_, px_ + rr_, py_ + rr_), fill=(168, 170, 182, int(90 * (1 - u) * k)))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(7)))


def d_toalha_fogo(w, sh, a, t):
    """a borda da toalha pega fogo (perto da mula, à direita) e a linha de fogo corre pela barra em direção à Bia; depois do 'apaga', só brasa e fumaça.
    a: t0, t1 (começa/chega), apaga, ate (px final do fogo), x1/x0 = extremos da barra, y = altura da barra"""
    x0, x1, tf = C.CZ_MESA[0], C.CZ_MESA[1], C.CZ_MESA[3]
    hem = tf + 96
    t0 = cue(sh, a["t0"]) if a.get("t0") is not None else -1e9
    if t < t0:
        return
    t1 = cue(sh, a["t1"])
    ap = cue(sh, a["apaga"]) if a.get("apaga") is not None else 1e9
    xs, xe = a.get("de_x", x1 + 4), a.get("ate_x", 500)
    u = min(1.0, (t - t0) / max(t1 - t0, 0.1)) if not a.get("fixo") else 1.0
    xfront = xs + (xe - xs) * ease(u)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # barra e pano chamuscados (de xs até a frente do fogo)
    pts = [(xs, hem - 4)] + [(xs + (xfront - xs) * k / 12, hem - 4 - 20 * (0.5 + 0.5 * math.sin(k * 2.4))) for k in range(13)] + [(xfront, hem + 14), (xs, hem + 14)]
    d.polygon(pts, fill=(24, 16, 14, 245))
    d.line([(xs + (xfront - xs) * k / 12, hem - 24 * (0.5 + 0.5 * math.sin(k * 2.4))) for k in range(13)], fill=(255, 110, 30, 230 if t < ap else 120), width=4)
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.0)))
    if t < ap:
        fl = Image.new("RGBA", w.size, (0, 0, 0, 0))
        n = max(2, int(abs(xfront - xs) / 40))
        for i in range(n):
            xx = xs + (xfront - xs) * (i + 0.5) / n
            _chama(fl, xx, hem - 4, 150, 1.0 if i > n - 3 else 0.6, t + i * 0.3, seed=40 + i, larg=1.7, alto=0.55 if i < n - 2 else 0.8)
        w.alpha_composite(fl.filter(ImageFilter.GaussianBlur(2.0)))
        _glow(w, xfront, hem - 30, 240, (255, 120, 40), 0.4)
        _glow(w, (xs + xfront) / 2, hem + 40, 360, (255, 110, 30), 0.26, esc_y=0.4)
    else:                                                             # só brasa: pontinhos que pulsam e fumaça fina
        dd = ImageDraw.Draw(w)
        for i in range(9):
            xx = xs + (xfront - xs) * (i + 0.4) / 9
            kk = 0.4 + 0.6 * math.sin(t * 3 + i * 1.3) ** 2
            dd.ellipse((xx - 4, hem - 8, xx + 4, hem), fill=(255, 130, 40, int(220 * kk)))
        d_fumaca(w, sh, dict(x=(xs + xfront) / 2, y=hem - 10, alt=300, larg=80, k=0.9), t)


def d_toalha_levantada(w, sh, a, t):
    """a ponta da toalha (canto direito) erguida pela mão da mãe: se levanta na deixa 'de' e fica; mostra o escuro de baixo"""
    x0, x1, tf = C.CZ_MESA[0], C.CZ_MESA[1], C.CZ_MESA[3]
    hem = tf + 96
    t0 = cue(sh, a["de"])
    k = ease((t - t0) / 0.6)
    if k <= 0:
        return
    alt = 150 * k
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    xa, xb = x1 - 150, x1 + 6
    d.polygon([(xa, tf + 4), (xb, tf + 4), (xb, hem + 4), (xa, hem + 4)], fill=(8, 8, 12, 255))                 # o escuro de baixo (cobre a barra original)
    d.polygon([(xa, tf + 4), (xb, tf + 4), (xb + 40 * k, hem - alt), (xa + 20 * k, hem - alt * 0.7)], fill=(176, 56, 58, 255), outline=(30, 14, 14, 255))
    for j in range(1, 5):
        d.line((xa + (xb - xa) * j / 5, tf + 6, xa + (xb - xa) * j / 5 + 36 * k * j / 5, hem - alt * (0.7 + 0.3 * j / 5)), fill=(250, 232, 226, 120), width=6)
    w.alpha_composite(lay)


def d_ferradura(w, sh, a, t):
    """um casco de ferro solto (ferradura) cai e quica no chão: cai da barra da camisola da mãe"""
    t0 = cue(sh, a["de"])
    u = t - t0
    if u < 0:
        return
    x0, y0, yc = a["x"], a["y"], a["chao"]
    q = min(1.0, u / 0.42)
    y = y0 + (yc - y0) * q * q
    x = x0 - 40 * q
    if u > 0.42:
        b = u - 0.42
        y = yc - abs(math.sin(b * 11)) * 30 * math.exp(-b * 4.5)
        x = x0 - 40 - min(b, 0.6) * 34
    ang = (u * 540) if u < 0.42 else 540 * 0.42 + min(u - 0.42, 0.6) * 60
    lay = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.arc((24, 22, 96, 100), 140, 40 + 360, fill=(120, 124, 136, 255), width=14)
    d.arc((24, 22, 96, 100), 150, 30 + 360, fill=(180, 184, 196, 255), width=4)
    for k_ in range(6):
        ang2 = math.radians(200 + k_ * 28)
        d.ellipse((60 + math.cos(ang2) * 36 - 3, 61 + math.sin(ang2) * 38 - 3, 60 + math.cos(ang2) * 36 + 3, 61 + math.sin(ang2) * 38 + 3), fill=(20, 16, 18, 255))
    w.alpha_composite(lay.rotate(ang, resample=Image.BILINEAR), (int(x - 60), int(y - 60)))
    if u > 0.42 and u < 0.7:
        dd = ImageDraw.Draw(w)
        r = _rng(int(u * 50))
        for _ in range(7):
            a_ = r.uniform(-3.0, -0.2)
            dd.line((x, yc, x + math.cos(a_) * 26, yc + math.sin(a_) * 26), fill=(255, 200, 90, 255), width=2)


def d_calor(w, sh, a, t):
    """clarão laranja do fogo por cima de tudo (pulsando): fixo em (x, y) ou seguindo o coto de uma mula (a['mula']); k = [(deixa, v)]"""
    k = _lin(a.get("k", [(0, 1.0)]), t, sh)[0]
    if a.get("mula"):
        (x, y), fogo, _ = _estado_mula(sh, a["mula"], t)
        k *= fogo
    else:
        x, y = a["x"], a["y"]
    if k < 0.02:
        return
    fl = 0.8 + 0.12 * math.sin(t * 11) + 0.08 * math.sin(t * 19 + 1)
    r = a.get("r", 520)
    _glow(w, x, y, r, (255, 120, 40), a.get("a", 0.22) * k * fl)
    _glow(w, x, y, r * 0.45, (255, 170, 80), a.get("a", 0.22) * 0.9 * k * fl)


DESENHOS.update(porta_tras=d_porta_tras, marcas_brasa=d_marcas_brasa, fumaca=d_fumaca, toalha_fogo=d_toalha_fogo, toalha_levantada=d_toalha_levantada,
                ferradura=d_ferradura, calor=d_calor)


# ================================================================== o roteiro, cena a cena
PA_Y = CHAO_PA
JAN_BOX = (612, 732, 968, 1298)             # o vão do janelão da cozinha (a mula lá fora só aparece aí dentro)
PONTO_VIDRO = (918, 978)                    # onde o coto da mula encosta no vidro
FOGO_E = ((1.1, 1.0, 0.92), (0.8, 0.7, 0.72), -1, (255, 150, 60))      # fogo vindo da esquerda (janela)
CX_BIA_FIM = 380                            # onde a Bia se esconde embaixo da mesa


def BIA_(x, y, h, keys, **kw):
    base = dict(spec=BIA, x=_fx(x), y=_fy(y), h=h, keys=keys, vivo=True)
    base.update(kw)
    return base


def MAE_(spec, x, y, h, keys, **kw):
    base = dict(spec=spec, x=_fx(x), y=_fy(y), h=h, keys=keys, vivo=True, talk_voice="M")
    base.update(kw)
    return base


# --- a mula nas cenas (cada uma é um dict de desenho; o 'calor' segue o coto lendo o mesmo dict)
M0 = dict(desenho="mula", d25=1.4, path=[(0, 330, 1560, 250, False), (4.0, 640, 1670, 310, False), ("end", 900, 1810, 400, False)],
          modos=[(0, "galope")], pesc=[(0, 52)], fogo=[(0, 1.0)])
M2_LONGE = dict(desenho="mula", d25=1.3, path=[(0, 1250, 1820, 215, True), (2.6, -380, 1820, 215, True)], modos=[(0, "galope")], pesc=[(0, 52)], fogo=[(0, 0.9)], luz=0.8)
M2_PERTO = dict(desenho="mula", d25=1.0, path=[(4.7, -560, 2010, 400, False), (6.5, 1900, 2010, 400, False)], modos=[(0, "galope")], pesc=[(0, 50)], fogo=[(0, 1.0)],
                de=4.6, some=6.6)
M3 = dict(desenho="mula", d25=1.7, clip=JAN_BOX, path=[(0, 400, 1288, 235, False), ("w:parou", 740, 1288, 235, False)],
          modos=[(0, "galope"), ("w:galope", "anda"), ("w:parou", "parada")], pesc=[(0, 50), ("w:Ela", 50), ("w:encostou", 40)], fogo=[(0, 1.0)], luz=0.9)
M5 = dict(desenho="mula", d25=1.0, path=[(0, 1240, 1500, 300, True), (4.8, 1240, 1500, 300, True), (6.9, 980, 1900, 470, True), ("w:passava", 905, 1980, 500, True)],
          modos=[(0, "parada"), (4.7, "anda"), ("w:passava+0.8", "parada")], pesc=[(0, 52)], fogo=[(0, 1.0)])
M6 = dict(desenho="mula", d25=1.0, path=[(0, 905, 1980, 500, True)], modos=[(0, "parada")], pesc=[(0, 52), ("w:virou", 52), ("w:mim", -14)], fogo=[(0, 1.0)])
M7 = dict(desenho="mula", d25=1.0, path=[(0, 905, 1980, 500, True)], modos=[(0, "parada")], pesc=[(0, -14)], fogo=[(0, 1.0), (1.2, 1.0), (1.75, 0.0)], some="w:Viraram")


def _marcas(fixo=False):
    """marcas de casco queimadas no piso, do vão da porta até a mesa (passos da cena 5)"""
    pts = []
    for i, (tc, x, y) in enumerate((("w:Ela+0.3", 1225, 1530), ("w:Ela+0.9", 1180, 1620), ("w:Ela+1.4", 1120, 1720), ("w:Cada+0.2", 1060, 1800),
                                    ("w:casco+0.4", 1000, 1870), ("w:queimava+0.2", 960, 1920), ("w:piso+0.2", 930, 1955), ("w:passava", 905, 1985))):
        pts.append((tc, x - 130, y))
        pts.append((tc, x + 110, y - 6))
    if fixo:
        pts = [(0, x, y) for _, x, y in pts]
    return dict(desenho="marcas_brasa", d25=1.0, pts=pts, fixo=fixo)


def MESA_TRAS():
    return dict(layer="cz_mesa_tras", d25=1.0)


def MESA():
    return dict(layer="cz_mesa", d25=1.0)


def JANELA_COZ(**kw):
    """vidro do janelão e cortina (plano da parede, d25 = 1.7): sempre os dois, vidro por baixo e cortina por cima"""
    v = dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, trinca=1)
    c = dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, queimada=1, calor=[(0, 0.0)])
    v.update(kw.get("vidro", {}))
    c.update(kw.get("cortina", {}))
    return [v, c]


def PORTA(abre, **kw):
    return dict(desenho="porta_tras", d25=1.0, abre=abre, **kw)


VISUAL = {
    # 0 — GANCHO: o pasto visto da janela do quarto; a mula de corpo inteiro, já na cena, galopando em direção à casa (o capim e a moldura da janela na frente)
    0: dict(bg="pasto", tensao=0.8, foco=0,
            cam25=[(0, 560, 1400, 1.12, 0.0), ("end", 720, 1500, 1.3, 0.1)],
            actors=[M0, dict(desenho="capim", d25=0.9)]),
    # 1 — o quarto (flashback aceso, a mãe na porta, dedo erguido) -> a Bia na janela -> corre pelo corredor -> o quarto dos pais, cama vazia
    1: dict(bg="quarto_q", bgs=[(6.2, "quarto"), (7.3, "corredor"), (8.9, "pais")], tensao=0.55, foco=0,
            cam25=[(0, 520, 1440, 1.18, 0.0), (6.19, 540, 1430, 1.28, 0.06),
                   (6.2, 650, 1330, 1.35, 0.0), (7.28, 650, 1380, 1.55, 0.06),
                   (7.29, 700, 1560, 1.12, 0.0), (8.88, 720, 1380, 1.35, 0.1),
                   (8.89, 640, 1560, 1.05, 0.0), ("end", 700, 1600, 1.3, 0.08)],
            actors=[
                MAE_(MAE, 225, 1480, 640, [(0, "stand"), ("w:Aconteça-0.2", "rule"), (5.7, "stand")], some=6.2, mood="determined", look=0.3),
                BIA_(800, CHAO_Q, 700, [(0, "stand")], some=6.2, mood="worried", look=-0.8),
                BIA_(650, 1790, 720, [(0, "hands_up")], de=6.2, some=7.3, mood="terrified", look=0.5, noblink=True),
                dict(desenho="calor", d25=0.95, x=650, y=960, r=560, a=0.3, k=[(0, 0.0)], de=6.2, some=7.3),
                dict(desenho="calor", d25=0.95, x=600, y=1350, r=300, a=0.26, de=6.2, some=7.3),
                BIA_(560, 2070, 880, [(0, "run")], de=7.3, some=8.9, costas=True, mov=[(7.3, _fx(560), _fy(2070), 880), (8.85, _fx(740), _fy(1430), 400)],
                     passos=(7.3, 8.88)),
                dict(desenho="calor", d25=1.8, x=300, y=1000, r=340, a=0.3, de=7.3, some=8.9),
                dict(desenho="pai_dormindo", d25=1.0, de=8.9),
                dict(desenho="chinelos", d25=1.0, x=1010, y=1795, n=2, de=8.9),
                BIA_(640, PA_Y, 640, [(0, "stand")], de=8.9, walk=(8.9, 9.8, _fx(-80), _fx(640)), mood="worried", moods=[("w:vazia", "terrified")], look=0.85)]),
    # 2 — o quintal: o cachorro treme embaixo da mesa; a mula dá a volta na casa (longe, depois pertinho) e o varal pega fogo nas pontas
    2: dict(bg="varanda", tensao=0.8, foco=0, luz_ator=((0.95, 0.9, 0.95), (0.7, 0.66, 0.8), 1, (255, 160, 90)),
            cam25=[(0, 648, 1640, 1.05, 0.0), ("end", 690, 1650, 1.22, 0.08)],
            actors=[dict(desenho="cachorro", d25=1.45, x=600, y=1672, s=1.0, luz=0.35), dict(layer="va_mesa", d25=1.45),
                    dict(layer="va_varal", d25=1.15),
                    M2_LONGE,
                    dict(desenho="calor", d25=0.95, mula=M2_LONGE, r=700, a=0.2, k=[(0, 0.5)]),
                    dict(desenho="varal_fogo", d25=1.15, de="w:E", cresce=1.3),
                    M2_PERTO,
                    dict(desenho="calor", d25=0.9, mula=M2_PERTO, r=1000, a=0.34, k=[(4.6, 0.0), (5.2, 1.0), (6.6, 1.0)], de=4.6, some=6.7)]),
    # 3 — a cozinha: a Bia entra, a mula lá fora PARA no janelão (atrás do vidro e da cortina) e o fogo encosta no vidro, que trinca
    3: dict(bg="cozinha", tensao=0.9, foco=[(0, 0.0), (2.0, 0.25)], luz_ator=FOGO_E,
            cam25=[(0, 700, 1360, 1.1, 0.0), ("w:parou", 800, 1330, 1.25, 0.0), ("w:vidro", 840, 1330, 1.4, 0.0), ("end", 860, 1330, 1.55, 0.0)],
            fx=dict(shake=("w:trincar", "end")),
            actors=[M3,
                    dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, fogo=[(2.5, 0.0), (3.4, 1.0)], t1="w:começou", t2="w:trincar"),
                    dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, calor=[(2.3, 0.0), (3.8, 1.0)]),
                    dict(desenho="porta_tras", d25=1.7, abre=[(0, 0.0)], fogo_fora=0.0),
                    MESA_TRAS(), MESA(),
                    BIA_(-100, CHAO_CZ, 640, [(0, "stand"), ("w:encostou", "cobre_boca")], walk=(0.1, 1.5, _fx(-100), _fx(1090)), look=-0.8,
                         mood="worried", moods=[("w:encostou", "terrified")]),
                    dict(desenho="calor", d25=0.95, x=PONTO_VIDRO[0], y=PONTO_VIDRO[1], r=820, a=0.3, k=[(0, 0.2), (2.3, 0.4), (3.5, 1.0)])]),
    # 4 — corredor: ela corre, a janela estoura (o abajur cai), a mula respira pela fechadura da porta; no quarto dos pais, a mão no lençol frio e só um chinelo
    4: dict(bg="corredor", bgs=[(2.7, "corredor_q"), (3.7, "porta_f"), (9.2, "pais")], tensao=1.0, foco=0,
            cam25=[(0, 700, 1620, 1.15, 0.0), (2.69, 700, 1500, 1.35, 0.1),
                   (2.7, 640, 1500, 1.25, 0.0), (3.69, 700, 1400, 1.4, 0.06),
                   (3.7, 650, 1640, 1.3, 0.0), ("w:respirava", 700, 1480, 1.5, 0.04), (9.0, 880, 1230, 2.6, 0.08),
                   (9.19, 880, 1230, 2.6, 0.08),
                   (9.2, 600, 1600, 1.1, 0.0), (10.8, 760, 1640, 1.4, 0.05), (12.7, 900, 1760, 1.6, 0.05), ("w:chinelo+0.9", 1000, 1860, 2.2, 0.06),
                   ("w:sumido", 900, 1700, 1.8, 0.05), ("end", 880, 1660, 2.0, 0.1)],
            fx=dict(shake=(2.7, 3.4)), flash=2.7,
            actors=[
                dict(desenho="abajur", d25=1.8, cai=2.78, some=3.7),
                BIA_(600, 2090, 900, [(0, "run"), (2.62, "flinch")], some=3.7, costas=True, noblink=True,
                     mov=[(0, _fx(600), _fy(2090), 900), (2.6, _fx(700), _fy(1530), 470), (3.4, _fx(930), _fy(1580), 520)], passos=(0, 2.6)),
                dict(desenho="estouro_janela", d25=1.8, de=2.7, some=3.7),
                dict(desenho="fechadura", d25=1.6, sopro="w:respirava", de=3.7, some=9.2),
                dict(desenho="pai_dormindo", d25=1.0, de=9.2),
                dict(desenho="chinelos", d25=1.0, x=1010, y=1795, n=1, de=9.2),
                BIA_(780, PA_Y, 640, [(0, "stand"), (10.5, "stand"), (11.0, "toca")], de=9.2, walk=(9.2, 10.2, _fx(-80), _fx(780)), jiggle=True,
                     look=0.9, mood="worried", moods=[("w:frio", "terrified")])]),
    # 5 — a porta de trás abre sozinha; a Bia se esconde embaixo da mesa; a mula entra, cada casco queima o piso
    5: dict(bg="cozinha", tensao=1.0, foco=[(0, 0.0), (3.0, 0.35)], luz_ator=FOGO,
            cam25=[(0, 860, 1560, 1.2, 0.0), (2.4, 820, 1640, 1.25, 0.0), ("w:Ela", 760, 1680, 1.25, 0.0), ("w:queimava", 760, 1560, 1.1, 0.0), ("end", 760, 1400, 1.0, 0.0)],
            actors=[dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, trinca=1),
                    dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, queimada=1),
                    MESA_TRAS(),
                    BIA_(820, CHAO_CZ, 640, [(0, "stand"), ("w:escondi-0.2", "cobre_boca"), ("w:embaixo", "cobre_boca")], mood="worried", moods=[("w:escondi", "terrified")],
                         look=0.9, mov=[(0.2, _fx(820), _fy(CHAO_CZ), 640), ("w:Eu", _fx(820), _fy(CHAO_CZ), 640), ("w:embaixo+0.5", _fx(CX_BIA_FIM), _fy(CHAO_CZ), 380)]),
                    MESA(), _marcas(False),
                    M5,
                    dict(desenho="porta_tras", d25=1.0, abre=[(0, 0.0), (1.0, 0.0), (3.0, 76.0)], sombra=(2.2, 4.8)),
                    dict(desenho="calor", d25=0.95, mula=M5, r=900, a=0.32, k=[(0, 0.35), (2.5, 0.6), (3.5, 1.0)])]),
    # 6 — a mula parada ao lado da mesa; o coto desce pra toalha; a borda pega fogo e a linha corre até a Bia
    6: dict(bg="cozinha", tensao=1.0, foco=0.3, luz_ator=FOGO,
            cam25=[(0, 720, 1600, 1.1, 0.0), ("w:Pra", 700, 1640, 1.25, 0.03), ("end", 600, 1680, 1.5, 0.06)],
            actors=[dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, trinca=1),
                    dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, queimada=1),
                    dict(desenho="porta_tras", d25=1.7, abre=[(0, 76.0)], fogo_fora=0.0),
                    MESA_TRAS(),
                    BIA_(CX_BIA_FIM, CHAO_CZ, 380, [(0, "cobre_boca")], mood="terrified", look=0.9, noblink=True, vivo=False),
                    MESA(), _marcas(True),
                    dict(desenho="toalha_fogo", d25=1.0, t0=4.2, t1=6.25, de_x=560, ate_x=CX_BIA_FIM + 30),
                    M6,
                    dict(desenho="calor", d25=0.95, mula=M6, r=900, a=0.32)]),
    # 7 — o fogo apaga num sopro; os cascos viram pés descalços, cinza até o tornozelo; a câmera sobe até o rosto da mãe, com o cabresto na mão
    7: dict(bg="cozinha", tensao=0.9, foco=0.3, luz_ator=FRIO_COZ,
            cam25=[(0, 700, 1560, 1.6, 0.05), (2.6, 820, 1760, 2.0, 0.05), (3.3, 900, 1860, 2.9, 0.05), (5.0, 900, 1870, 3.0, 0.05),
                   (6.2, 900, 1820, 2.8, 0.05), ("w:Sujos", 900, 1700, 2.3, 0.05), ("end", 900, 1500, 1.9, 0.06)],
            actors=[dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, trinca=1),
                    dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, queimada=1),
                    dict(desenho="porta_tras", d25=1.7, abre=[(0, 76.0)], fogo_fora=0.0),
                    MESA_TRAS(),
                    BIA_(CX_BIA_FIM, CHAO_CZ, 380, [(0, "cobre_boca")], mood="terrified", look=0.9, noblink=True, vivo=False),
                    MESA(), _marcas(True),
                    dict(desenho="toalha_fogo", d25=1.0, t0=0, t1=0.1, de_x=560, ate_x=CX_BIA_FIM + 30, apaga=0, fixo=True),
                    M7,
                    dict(desenho="fumaca", d25=0.95, x=450, y=1585, alt=420, larg=70, k=0.9, de=1.5, some="w:Viraram"),
                    MAE_(MAE_CINZA, 905, CHAO_CZ, 700, [(0, "segura_c")], de="w:Viraram", prop="cabresto", mood="sad", look=-0.5, noblink=True, eyes_slow=True),
                    dict(desenho="fumaca", d25=0.95, x=905, y=1960, alt=520, larg=120, k=1.6, de=4.7, some=6.6),
                    dict(desenho="calor", d25=0.95, mula=M7, r=800, a=0.3)]),
    # 8 — a mãe, de corpo inteiro, cansada; ela se abaixa, ergue a ponta da toalha e estende a mão aberta; a Bia não pega
    8: dict(bg="cozinha", tensao=0.8, foco=0.3, luz_ator=FRIO_COZ,
            cam25=[(0, 780, 1560, 1.2, 0.0), (3.9, 700, 1620, 1.3, 0.03), ("end", 570, 1650, 1.5, 0.06)],
            actors=[dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, trinca=1),
                    dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, queimada=1),
                    dict(desenho="porta_tras", d25=1.7, abre=[(0, 76.0)], fogo_fora=0.0),
                    MESA_TRAS(),
                    BIA_(CX_BIA_FIM, CHAO_CZ, 380, [(0, "cobre_boca"), ("w:Bia", "hands_face")], mood="terrified", look=0.9, noblink=True, vivo=False),
                    MESA(), _marcas(True),
                    dict(desenho="toalha_fogo", d25=1.0, t0=0, t1=0.1, de_x=560, ate_x=CX_BIA_FIM + 30, apaga=0, fixo=True),
                    dict(desenho="toalha_levantada", d25=1.0, de="w:Só"),
                    MAE_(MAE_CINZA, 905, CHAO_CZ, 700, [(0, "segura_c")], some=3.95, prop="cabresto", mood="sad", look=-0.5, noblink=True, eyes_slow=True,
                         mov=[(0, _fx(905), _fy(CHAO_CZ), 700), (3.5, _fx(905), _fy(CHAO_CZ), 700), (3.94, _fx(830), _fy(CHAO_CZ), 640)]),
                    MAE_(MAE_CINZA, 830, CHAO_CZ, 640, [(0, "segura_c"), ("w:Bia", "estende")], de=3.95, corte_y=CHAO_CZ - 14, prop="cabresto", prop_until="w:Bia",
                         mood="sad", moods=[("w:Bia", "calm")], look=-0.6, noblink=True, eyes_slow=True,
                         mov=[(3.95, _fx(830), _fy(CHAO_CZ), 640), (4.9, _fx(775), _fy(CHAO_CZ), 540)]),
                    dict(desenho="fumaca", d25=0.95, x=450, y=1620, alt=260, larg=50, k=0.5)]),
    # 9 — o pai chama do corredor (não enxerga a cozinha); a mãe, de joelhos, responde com a voz doce, faz "shhh" com a mão queimada; um casco de ferro cai
    9: dict(bg="corredor", bgs=[(5.3, "cozinha")], tensao=0.7, foco=0, luz_ator=FRIO_COZ,
            cam25=[(0, 720, 1520, 1.4, 0.0), (5.28, 720, 1480, 1.75, 0.08),
                   (5.3, 640, 1640, 1.35, 0.0), ("w:Aqui", 650, 1640, 1.55, 0.05), ("end", 660, 1640, 1.8, 0.08)],
            actors=[BIA_(720, 1580, 500, [(0, "hands_face"), (1.8, "stand"), ("w:Cadê", "stand")], d25=1.45, spec=PAI, some=5.3, mood="sad", look=0.3, eyes_slow=True,
                         talk_voice="P"),
                    dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, trinca=1, de=5.3),
                    dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, queimada=1, de=5.3),
                    dict(desenho="porta_tras", d25=1.7, abre=[(0, 76.0)], fogo_fora=0.0, de=5.3),
                    dict(desenho="brasas_cortina", d25=1.6, de=5.3),
                    dict(desenho="camada", layer="cz_mesa_tras", d25=1.0, de=5.3),
                    BIA_(CX_BIA_FIM, CHAO_CZ, 380, [(0, "cobre_boca")], de=5.3, mood="terrified", look=0.9, noblink=True, vivo=False),
                    dict(desenho="camada", layer="cz_mesa", d25=1.0, de=5.3),
                    dict(desenho="marcas_brasa", d25=1.0, pts=_marcas(True)["pts"], fixo=True, de=5.3),
                    dict(desenho="toalha_fogo", d25=1.0, t0=0, t1=0.1, de_x=560, ate_x=CX_BIA_FIM + 30, apaga=0, fixo=True, de=5.3),
                    dict(desenho="toalha_levantada", d25=1.0, de=5.3),
                    MAE_(MAE_CINZA, 775, CHAO_CZ, 540, [(0, "stand"), (11.9, "shh")], de=5.3, corte_y=CHAO_CZ - 14, prop="dedo", prop_from=11.9, mood="calm", look=-0.9, noblink=True),
                    dict(desenho="ferradura", d25=1.0, de=12.4, x=730, y=1880, chao=1990)]),
    # 10 — chamada: a mãe e a Bia frente a frente embaixo da mesa, o fogo apagado, o luar azul entre elas
    10: dict(bg="cozinha", tensao=0.6, foco=0.2, luz_ator=FRIO_COZ, cta_short="w:você", cta_txt=("VOCÊ CONTARIA", "PRO PAI?"), cta_y=330,
             cam25=[(0, 440, 1700, 1.9, 0.0), ("end", 440, 1700, 2.2, 0.08)],
             actors=[dict(desenho="vidro_cozinha", d25=1.7, ponto=PONTO_VIDRO, trinca=1),
                     dict(desenho="cortina_cozinha", d25=1.7, ponto=PONTO_VIDRO, queimada=1),
                     MESA_TRAS(),
                     BIA_(CX_BIA_FIM - 40, CHAO_CZ, 360, [(0, "hands_face")], mood="terrified", look=0.9, noblink=True, vivo=False),
                     MAE_(MAE_CINZA, 530, CHAO_CZ, 360, [(0, "stand")], mood="calm", look=-0.9, noblink=True),
                     MESA(), _marcas(True),
                     dict(desenho="toalha_fogo", d25=1.0, t0=0, t1=0.1, de_x=560, ate_x=CX_BIA_FIM + 30, apaga=0, fixo=True),
                     dict(desenho="brasas_cortina", d25=1.6)]),
}
