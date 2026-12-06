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
from motor import _fx, _fy, _path_at, luz_ator
import rig as _rig

POSES_ = _rig.POSES

import cenas as C
from cast import MARINA, MARINA_CASA, MOCA1, MOCA2, MOCA3, MOCO1, MOCO2, RAPAZ, ROSA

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


# ------------------------------------------------------------------ utilidades de desenho
def _cola(w, im, x, y):
    """alpha_composite que aceita posição negativa / fora da camada"""
    x, y = int(x), int(y)
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(im.width, w.width - x), min(im.height, w.height - y)
    if x1 <= x0 or y1 <= y0:
        return
    w.alpha_composite(im.crop((x0, y0, x1, y1)), (x + x0, y + y0))


def _kf(sh, kfs, t):
    """valor animado por quadros-chave [(deixa, valor)], suavizado entre eles"""
    pts = [(cue(sh, c), v) for c, v in kfs]
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t < t1:
            return v0 + (v1 - v0) * ease((t - t0) / max(1e-3, t1 - t0))
    return pts[-1][1]


def _chaikin(pts, n=2):
    for _ in range(n):
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        pts = out
    return pts


def _lerp(a, b, k):
    return a + (b - a) * k


def _lerpc(c1, c2, k):
    return tuple(int(_lerp(a, b, k)) for a, b in zip(c1, c2))


def _grosso(d, pts, wd, fill):
    d.line(pts, fill=fill, width=int(wd), joint="curve")
    r = wd / 2
    for (x, y) in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


# ------------------------------------------------------------------ a mão (ligada ao braço): sempre numa peça só, com contorno único
PELE_M = (236, 224, 226)
PELE_MA = (226, 176, 142)


def _mao_img(esc=1.0, pele=PELE_M, curl=0.0, partes=("palma", "dedos"), wig=0.0, braco=None, ss=2):
    """mão aberta com os dedos pra +x (direita); o punho fica na origem. braco: 'terno' (manga branca com punho) | 'pele' | None.
    Retorna (img, ox, oy) com a origem do punho em (ox, oy). Tudo desenhado em duas passadas (contorno e cor) para sair uma silhueta só."""
    s = esc * ss
    Wc, Hc = int(1500 * s), int(700 * s)
    ox, oy = int(900 * s), int(Hc / 2)
    ow = max(3.0, 7 * s)
    im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(x, y):
        return (ox + x * s, oy + y * s)

    dedos = []
    for k, (by, L, sp) in enumerate(((-62, 128, -6), (-21, 150, -2), (21, 142, 2), (60, 112, 7))):
        a1 = math.radians(sp + curl * 62 + wig * 8 * math.sin(k * 1.7 + 1))
        a2 = math.radians(sp + curl * 128 + wig * 10 * math.sin(k * 1.3))
        b = (165, by)
        p1 = (b[0] + math.cos(a1) * L * 0.55, b[1] + math.sin(a1) * L * 0.55)
        p2 = (p1[0] + math.cos(a2) * L * 0.5, p1[1] + math.sin(a2) * L * 0.5)
        dedos.append((b, p1, p2))
    ang_p = math.radians(-58 + curl * 52)
    pb = (28, -70)
    pp1 = (pb[0] + math.cos(ang_p) * 62, pb[1] + math.sin(ang_p) * 62)
    pp2 = (pp1[0] + math.cos(ang_p + math.radians(18 - curl * 30)) * 62, pp1[1] + math.sin(ang_p + math.radians(18 - curl * 30)) * 62)

    def formas(fill, ext):
        if braco == "terno":
            d.polygon([P(-60, -112 - ext * 0.1), P(-720, -250), P(-720, 250), P(-60, 112 + ext * 0.1)], fill=fill)
            d.rounded_rectangle((*P(-92 - ext * 0.5, -122 - ext * 0.5), *P(-8 + ext * 0.5, 122 + ext * 0.5)), int(14 * s), fill=fill)
        elif braco == "pele":
            d.polygon([P(-10, -50 - ext * 0.3), P(-720, -86), P(-720, 92), P(-10, 52 + ext * 0.3)], fill=fill)
        if "palma" in partes:
            d.rounded_rectangle((*P(-12 - ext * 0.4, -88 - ext * 0.4), *P(190 + ext * 0.4, 88 + ext * 0.4)), int(40 * s), fill=fill)
            _grosso(d, [P(*pb), P(*pp1), P(*pp2)], (46 + ext) * s, fill)
        if "dedos" in partes:
            for b, p1, p2 in dedos:
                _grosso(d, [P(*b), P(*p1), P(*p2)], (38 + ext) * s, fill)

    formas((22, 16, 14, 255), 2 * ow / s)
    if braco == "terno":      # o punho do terno: faixa mais escura
        pass
    formas(pele + (255,), 0)
    corp = _lerpc(pele, (170, 150, 170), 0.35)
    if braco == "terno":
        branco, sombra = (246, 246, 242, 255), (206, 206, 204, 255)
        d.polygon([P(-60, -112), P(-720, -250), P(-720, 250), P(-60, 112)], fill=branco)
        d.polygon([P(-60, 20), P(-720, 40), P(-720, 250), P(-60, 112)], fill=sombra)
        for k in range(5):                                                       # dobras da manga
            x0_ = -140 - k * 120
            d.line((*P(x0_, -100 - k * 14), *P(x0_ - 40, -10 + k * 8)), fill=(196, 196, 194, 255), width=int(5 * s))
        d.rounded_rectangle((*P(-92, -122), *P(-8, 122)), int(14 * s), fill=(236, 236, 230, 255), outline=(22, 16, 14, 255), width=int(ow))
        d.line((*P(-50, -122), *P(-50, 122)), fill=(190, 190, 186, 255), width=int(4 * s))
        d.line((*P(-60, -112), *P(-720, -250)), fill=(22, 16, 14, 255), width=int(ow))
        d.line((*P(-60, 112), *P(-720, 250)), fill=(22, 16, 14, 255), width=int(ow))
    if "palma" in partes:
        d.arc((*P(20, -40), *P(150, 62)), 190, 330, fill=corp + (255,), width=int(4 * s))     # linhas da palma
        d.arc((*P(40, -10), *P(170, 70)), 200, 320, fill=corp + (255,), width=int(4 * s))
        for vx, vy, vx2, vy2 in ((10, -60, 80, -40), (14, 50, 70, 30)):                     # veias azuladas de quem está na água
            d.line((*P(vx, vy), *P(vx2, vy2)), fill=(176, 172, 200, 255), width=int(4 * s))
    if "dedos" in partes:
        for b, p1, p2 in dedos:
            d.line((*P(*b), *P(*p1)), fill=_lerpc(pele, (255, 255, 255), 0.0) + (0,), width=1)
            nx, ny = p2
            d.ellipse((*P(nx - 13, ny - 9), *P(nx + 4, ny + 9)), fill=_lerpc(pele, (255, 240, 240), 0.55) + (255,))      # unha
            d.arc((*P(p1[0] - 17, p1[1] - 17), *P(p1[0] + 17, p1[1] + 17)), 250, 290, fill=corp + (255,), width=int(3 * s))   # nó do dedo
    # brilho de pele molhada
    br = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(br).ellipse((*P(30, -80), *P(150, -30)), fill=(255, 255, 255, 70))
    br.putalpha(Image.fromarray(np.minimum(np.asarray(br.getchannel("A")), np.asarray(im.getchannel("A")))))
    im.alpha_composite(br.filter(ImageFilter.GaussianBlur(6 * s)))
    bb = im.getbbox()
    out = im.resize((Wc // ss, Hc // ss), Image.LANCZOS)
    return out, ox / ss, oy / ss


def _flipx(t3):
    im, ox, oy = t3
    return im.transpose(Image.FLIP_LEFT_RIGHT), im.width - ox, oy


def _gira(t3, ang):
    im, ox, oy = t3
    return im.rotate(ang, center=(ox, oy), resample=Image.BICUBIC), ox, oy


def _gota(d, x, y, r, a=235):
    d.polygon([(x, y - r * 1.8), (x - r * 0.8, y - r * 0.2), (x + r * 0.8, y - r * 0.2)], fill=(170, 214, 240, a))
    d.ellipse((x - r, y - r, x + r, y + r), fill=(170, 214, 240, a), outline=(80, 120, 160, a))
    d.ellipse((x - r * 0.55, y - r * 0.6, x - r * 0.1, y - r * 0.1), fill=(255, 255, 255, min(255, a)))


# ------------------------------------------------------------------ geometria do rig (onde ficam ombro, cotovelo e mão na tela)
def rig_pts(x, y, h, pose, side=1):
    """posição (px do plano) do ombro, cotovelo e mão do braço 'side' (+1 direito da tela) de um boneco com pés em (x, y)"""
    import rig as R
    lean = math.radians(pose["lean"])
    hip = (x, y - R.HIP_Y * h)
    sh_len = (R.SHOULDER_Y - R.HIP_Y) * h
    shc = (hip[0] + math.sin(lean) * sh_len, hip[1] - math.cos(lean) * sh_len)
    a1, a2 = pose["ra"] if side > 0 else pose["la"]
    sx = shc[0] + side * h * 0.075 * math.cos(lean)
    sy = shc[1] + side * h * 0.075 * math.sin(lean) + h * 0.02
    ex, ey = R._seg(sx, sy, a1 + pose["lean"], R.UPPER_ARM * h)
    hx, hy = R._seg(ex, ey, a1 + a2 + pose["lean"], R.FORE_ARM * h)
    return (sx, sy), (ex, ey), (hx, hy)


# ------------------------------------------------------------------ a cabeça do rapaz que vira Boto (UM desenho só: círculo, boné de cabelo, olhos)
_BH = {}


def boto_head(S, m=0.0, boca=0.0, bow=0.0, hole=0.5, torso=True, seed=3):
    """cabeça do rapaz (mesmo desenho do rig: círculo claro com contorno grosso e boné de cabelo preto) que vira a do Boto.
    m 0..1: 0 = rapaz (olhos pequenos e escuros, pele pálida); a pele fica rosada e mosqueada, a cabeça gira pro perfil, o focinho cresce,
    o cabelo recua, aparecem os dentes. boca 0..1: abre gritando. bow 0..1: a cabeça abaixa e mostra o topo (o buraco). hole: abertura do buraco.
    S = lado da imagem (px). Centro da cabeça em (0.6 S, 0.4 S), raio 0.2 S. torso=False: sem pescoço nem terno."""
    key = (int(S), round(m * 24), round(boca * 10), round(bow * 20), round(hole * 8), torso)
    if key in _BH:
        return _BH[key]
    ss = 2
    N = int(S * ss)
    sz = (N, N)
    R = 0.2 * N
    cx, cy = 0.6 * N, 0.4 * N
    lw = max(3, int(R * 0.07))
    tau = min(1.0, max(0.0, (m - 0.18) / 0.5))                  # gira pro perfil
    sig = min(1.0, max(0.0, (m - 0.3) / 0.6))                  # o focinho cresce
    pk = min(1.0, m / 0.65)                                    # a pele fica rosa
    im = Image.new("RGBA", sz, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P_ = lambda pts: [(cx + x * R, cy + y * R) for x, y in pts]
    # --- pescoço, terno branco e gravata (o corpo continua de frente)
    if torso:
        pele_pesc = _lerpc((226, 212, 214), (214, 140, 162), pk)
        jx0, jx1 = cx - 1.55 * R, cx + 1.55 * R
        d.polygon([(jx0, N), (jx0 + 0.15 * R, cy + 1.3 * R), (cx - 0.5 * R, cy + 1.05 * R), (cx + 0.5 * R, cy + 1.05 * R), (jx1 - 0.15 * R, cy + 1.3 * R), (jx1, N)],
                  fill=(244, 244, 240, 255), outline=RLINE, width=lw)
        d.rectangle((cx - 0.3 * R, cy + 0.8 * R, cx + 0.3 * R, cy + 1.25 * R), fill=pele_pesc + (255,), outline=RLINE, width=lw)
        d.polygon([(cx - 0.34 * R, cy + 1.02 * R), (cx + 0.34 * R, cy + 1.02 * R), (cx, cy + 1.7 * R)], fill=pele_pesc + (255,))
        d.line((cx - 0.34 * R, cy + 1.02 * R, cx, cy + 1.7 * R), fill=RLINE, width=lw)
        d.line((cx + 0.34 * R, cy + 1.02 * R, cx, cy + 1.7 * R), fill=RLINE, width=lw)
        d.polygon([(cx - 0.34 * R, cy + 1.02 * R), (cx - 0.7 * R, cy + 1.2 * R), (cx - 0.1 * R, cy + 1.5 * R)], fill=(250, 250, 246, 255), outline=RLINE)
        d.polygon([(cx + 0.34 * R, cy + 1.02 * R), (cx + 0.7 * R, cy + 1.2 * R), (cx + 0.1 * R, cy + 1.5 * R)], fill=(250, 250, 246, 255), outline=RLINE)
        d.polygon([(cx - 0.07 * R, cy + 1.1 * R), (cx + 0.07 * R, cy + 1.1 * R), (cx + 0.1 * R, cy + 1.9 * R), (cx, cy + 2.05 * R), (cx - 0.1 * R, cy + 1.9 * R)], fill=(176, 186, 210, 255), outline=RLINE)
        d.line((cx - 1.0 * R, cy + 1.45 * R, cx - 1.05 * R, N), fill=(196, 196, 194, 255), width=int(lw * 0.8))
    # --- silhueta da cabeça (círculo + focinho), uma máscara só
    L = 0.7 + 1.35 * sig
    jaw = 0.3 * boca
    sn = [(-0.55, -0.06), (-L * 0.92, 0.12), (-L * 1.04, 0.22), (-(L + 0.14), 0.34), (-(L + 0.1), 0.47), (-L * 0.96, 0.56 + jaw),
          (-0.6, 0.78 + jaw * 1.2), (-0.1, 0.95), (0.25, 0.2)]
    sn = _chaikin([(x * R + cx, y * R + cy) for x, y in sn], 2)
    sx = 1 - 0.1 * tau
    cab = Image.new("L", sz, 0)
    ImageDraw.Draw(cab).ellipse((cx - R * sx, cy - R, cx + R * sx, cy + R), fill=255)
    snm = Image.new("L", sz, 0)
    ImageDraw.Draw(snm).polygon(sn, fill=255)
    mel = Image.new("L", sz, 0)
    ImageDraw.Draw(mel).ellipse((cx - (0.95 + 0.45 * sig) * R, cy - 0.85 * R, cx + 0.2 * R, cy + 0.35 * R), fill=255 if sig > 0.05 else 0)
    uni = Image.fromarray(np.maximum(np.maximum(np.asarray(cab), np.asarray(snm)), np.asarray(mel)))
    ring = uni.filter(ImageFilter.MaxFilter(2 * lw + 1))
    ring = Image.fromarray((np.asarray(ring, np.int16) - np.asarray(uni, np.int16)).clip(0, 255).astype(np.uint8))
    top1 = _lerpc((246, 234, 236), (242, 176, 194), pk)
    bot1 = _lerpc((214, 196, 202), (206, 130, 154), pk)
    _grad(im, uni, top1, bot1, seed, 0.015 + 0.07 * pk)
    # manchas rosa-cinza e claras (pele mosqueada), só dentro da cabeça
    if pk > 0.05:
        rng = np.random.default_rng(seed)
        mk = Image.new("RGBA", sz, (0, 0, 0, 0))
        md = ImageDraw.Draw(mk)
        for k in range(26):
            x, y, r_ = rng.uniform(-1.1, 0.9), rng.uniform(-0.9, 0.95), rng.uniform(0.08, 0.2)
            cor = (150, 100, 132, int(46 * pk)) if k % 3 else (255, 214, 224, int(60 * pk))
            md.ellipse((cx + (x - r_) * R, cy + (y - r_ * 0.7) * R, cx + (x + r_) * R, cy + (y + r_ * 0.7) * R), fill=cor)
        mk.putalpha(Image.fromarray(np.minimum(np.asarray(mk.getchannel("A")), np.asarray(uni))))
        im.alpha_composite(mk.filter(ImageFilter.GaussianBlur(R * 0.03)))
    # bochecha corada (do rapaz) some quando vira bicho
    if pk < 0.9:
        g = Image.new("RGBA", sz, (0, 0, 0, 0))
        for sg in (-1, 1):
            ImageDraw.Draw(g).ellipse((cx + (sg * 0.62 - 0.15) * R, cy + 0.23 * R, cx + (sg * 0.62 + 0.15) * R, cy + 0.37 * R), fill=(235, 120, 110, int(80 * (1 - pk))))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(R * 0.05)))
    # barriga clara debaixo do queixo
    if sig > 0.1:
        bar = Image.new("L", sz, 0)
        ImageDraw.Draw(bar).polygon(P_([(-(L * 0.95), 0.52 + jaw), (-0.6, 0.74 + jaw), (-0.1, 0.9), (0.1, 0.78), (-0.5, 0.6)]), fill=int(150 * sig))
        bar = Image.fromarray(np.minimum(np.asarray(bar), np.asarray(uni)))
        cl = Image.new("RGBA", sz, (255, 232, 238, 255))
        cl.putalpha(bar.filter(ImageFilter.GaussianBlur(R * 0.05)))
        im.alpha_composite(cl)
    im.paste(Image.new("RGBA", sz, RLINE), (0, 0), ring)
    d = ImageDraw.Draw(im)
    # --- rosto: deslocamento quando a cabeça abaixa; olhos migram pro lado quando vira
    fy = 0.2 * bow
    ey_sc = 1 - 0.25 * bow
    olho_perto = (_lerp(-0.37, -0.64 - 0.1 * sig, tau), -0.02 + fy)
    olho_longe = (_lerp(0.37, -0.1, tau), -0.02 + fy)
    for k_, (ex, ey) in enumerate((olho_longe, olho_perto)):
        al = 1.0 if k_ == 1 else max(0.0, 1 - tau * 1.25)
        if al <= 0.02:
            continue
        rx = R * (0.15 if k_ == 1 else 0.15 * (1 - 0.35 * tau))
        ry = rx * 0.82 * ey_sc
        ex_, ey_ = cx + ex * R, cy + ey * R
        lay = Image.new("RGBA", sz, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.ellipse((ex_ - rx, ey_ - ry, ex_ + rx, ey_ + ry), fill=(8, 6, 10, 255), outline=RLINE, width=max(2, lw // 2))
        ld.ellipse((ex_ - rx * 0.55, ey_ - ry * 0.7, ex_ - rx * 0.1, ey_ - ry * 0.15), fill=(255, 255, 255, 235))
        sob = 0.28 - 0.1 * pk                                                   # sobrancelha reta e baixa
        ld.line((ex_ - rx * 1.7, ey_ - ry * (1.5 + sob), ex_ + rx * 1.5, ey_ - ry * (1.9 + sob * 0.5)), fill=(30, 26, 34, 255), width=int(lw * (1.0 - 0.5 * pk)))
        if pk > 0.7:                                                            # pálpebra do bicho
            ld.arc((ex_ - rx * 1.5, ey_ - ry * 1.9, ex_ + rx * 1.5, ey_ + ry * 0.6), 200, 340, fill=RLINE, width=int(lw * 0.9))
        if al < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
        im.alpha_composite(lay)
    d = ImageDraw.Draw(im)
    # nariz do rapaz (some quando vira focinho)
    if sig < 0.5:
        d.line((cx - 0.02 * R * (1 + tau * 5), cy + (0.08 + fy) * R, cx - 0.06 * R * (1 + tau * 5), cy + (0.26 + fy) * R), fill=(170, 150, 156, int(255 * (1 - sig * 2))), width=max(2, lw // 2))
    # --- boca: linha fina; com o focinho, dentes pequenos; aberta, gritando
    s_ = min(1.0, tau + sig)
    mx0, my0 = _lerp(-0.2, -(L + 0.07), s_), _lerp(0.46 + fy, 0.46 + jaw * 0.0, s_)
    mx1, my1 = _lerp(0.2, -0.5, s_), _lerp(0.46 + fy, 0.6, s_)
    if boca > 0.05:
        wedge = P_([(mx0, my0 + 0.01), (_lerp(mx0, mx1, 0.5), my0 + 0.08), (mx1, my1), (mx1 + 0.06, 0.78 + jaw * 1.2), (-L * 0.9, 0.52 + jaw)])
        wm = Image.new("L", sz, 0)
        ImageDraw.Draw(wm).polygon(wedge, fill=255)
        wm = Image.fromarray(np.minimum(np.asarray(wm), np.asarray(uni)))
        _grad(im, wm, (90, 16, 32), (138, 38, 58), seed)
        d = ImageDraw.Draw(im)
        ln = [(_lerp(mx0, mx1, k), _lerp(my0, my1, k) + 0.1 * math.sin(math.pi * k) * 0.0) for k in np.linspace(0, 1, 12)]
        lw2 = [(x * R + cx, y * R + cy) for x, y in ln]
        d.line(lw2, fill=RLINE, width=lw, joint="curve")
    else:
        ln = [(_lerp(mx0, mx1, k), _lerp(my0, my1, k) - 0.012 * math.sin(math.pi * k)) for k in np.linspace(0, 1, 12)]
        d.line([(x * R + cx, y * R + cy) for x, y in ln], fill=(70, 24, 34, 255), width=lw, joint="curve")
    if sig > 0.25:                                                                # dentes pequenos e pontudos (em cima e, aberta, embaixo)
        nd = 9
        for k in range(nd):
            u = (k + 0.5) / nd
            x_, y_ = _lerp(mx0, mx1, u * 0.85), _lerp(my0, my1, u * 0.85)
            tl = 0.07 * min(1, (sig - 0.25) * 3)
            d.polygon(P_([(x_ - 0.03, y_), (x_ + 0.03, y_), (x_, y_ + tl + 0.04 * boca)]), fill=(252, 246, 228, 255), outline=RLINE)
            if boca > 0.3:
                yb = _lerp(my0, my1, u * 0.85) + 0.12 + 0.2 * boca * (1 - u * 0.4)
                d.polygon(P_([(x_ - 0.03, yb), (x_ + 0.03, yb), (x_ + 0.005, yb - tl - 0.03)]), fill=(252, 246, 228, 255), outline=RLINE)
        if boca > 0.3:
            tl_ = Image.new("L", sz, 0)
            ImageDraw.Draw(tl_).ellipse(P_([(_lerp(mx0, mx1, 0.4), my0 + 0.16 + 0.12 * boca)])[0] + P_([(_lerp(mx0, mx1, 0.85), my0 + 0.34 + 0.2 * boca)])[0], fill=255)
            tl_ = Image.fromarray(np.minimum(np.asarray(tl_), np.asarray(wm)))
            _grad(im, tl_, (236, 110, 128), (206, 80, 104), seed)
            d = ImageDraw.Draw(im)
    # --- boné de cabelo preto (o mesmo do rig); recua e some conforme vira bicho
    cap_k = max(0.0, 1 - max(0.0, (m - 0.28) / 0.5))
    if cap_k > 0.02:
        lay = Image.new("RGBA", sz, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.chord((cx - R * 1.0, cy - R * 1.03, cx + R * 1.0, cy - R * 0.27), 180, 360, fill=(26, 24, 34, 255), outline=RLINE, width=lw)
        for k in range(-5, 6):                                                    # fios molhados
            ld.line((cx + k * 0.16 * R, cy - R * 0.98, cx + k * 0.18 * R, cy - R * 0.68), fill=(98, 100, 126, 150), width=max(2, lw // 3))
        if cap_k < 0.99:                                                        # o cabelo escorrega pra nuca e some
            tmp = Image.new("RGBA", sz, (0, 0, 0, 0))
            tmp.alpha_composite(lay.rotate(-38 * (1 - cap_k), center=(cx, cy), resample=Image.BICUBIC), (int((1 - cap_k) * 0.45 * R), int((1 - cap_k) * 0.2 * R)))
            clip = cab.filter(ImageFilter.MinFilter(3))
            tmp.putalpha(Image.fromarray(np.minimum(np.asarray(tmp.getchannel("A")), np.asarray(clip))))
            lay = tmp
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * min(1.0, cap_k * 2.0))))
        im.alpha_composite(lay)
    # --- o buraco no alto da cabeça: a cabeça abaixa e o topo (coroa) aparece acima da testa, pele rosada, o buraco aberto no meio
    if bow > 0.03:
        k = min(1.0, bow * 2.2)
        hx, hy = cx - 0.02 * R, cy - R * (0.93 + 0.12 * bow)
        rc, rh = R * (0.5 + 0.2 * bow) * k, R * (0.1 + 0.2 * bow) * k
        d = ImageDraw.Draw(im)
        d.ellipse((hx - rc, hy - rh, hx + rc, hy + rh), fill=(238, 168, 188, 255), outline=RLINE, width=int(lw * 0.9))
        d.ellipse((hx - rc * 0.8, hy - rh * 0.78, hx + rc * 0.8, hy + rh * 0.78), fill=(226, 136, 160, 255))
        rx, ry = rc * 0.46, rh * (0.5 + 0.2 * hole)
        d.ellipse((hx - rx, hy - ry, hx + rx, hy + ry), fill=(30, 8, 16, 255), outline=(120, 50, 70, 255), width=max(2, lw // 2))
        d.ellipse((hx - rx * 0.6, hy - ry * 0.2, hx + rx * 0.2, hy + ry * 0.6), fill=(86, 28, 46, 255))
        d.arc((hx - rc * 0.9, hy - rh * 0.9, hx + rc * 0.9, hy + rh * 0.9), 200, 250, fill=(255, 230, 238, 255), width=max(2, lw // 3))
    # brilho de pele molhada
    br = Image.new("RGBA", sz, (0, 0, 0, 0))
    ImageDraw.Draw(br).ellipse((cx - 0.3 * R, cy - 0.85 * R, cx + 0.45 * R, cy - 0.45 * R), fill=(255, 255, 255, int(70 + 40 * pk)))
    br.putalpha(Image.fromarray(np.minimum(np.asarray(br.getchannel("A")), np.asarray(uni))))
    im.alpha_composite(br.filter(ImageFilter.GaussianBlur(R * 0.08)))
    out = im.resize((int(S), int(S)), Image.LANCZOS)
    if len(_BH) > 80:
        _BH.clear()
    _BH[key] = out
    return out


# ------------------------------------------------------------------ sapatos de menina (Maria-Janes molhadas)
_SAP = {}


def sapato_img(L, cor, ss=3):
    """sapato de menina de lado (bico pra direita): sola escura, salto baixo, empeine, tira com botão dourado, brilho de molhado. L = comprimento (px)"""
    key = (int(L), cor)
    if key in _SAP:
        return _SAP[key]
    k = L * ss / 300.0
    Wc, Hc = int(L * ss * 1.1), int(L * ss * 0.62)
    ox, oy = int(L * ss * 0.05), int(Hc * 0.95)
    sz = (Wc, Hc)
    P_ = lambda pts: [(ox + x * k, oy + y * k) for x, y in pts]
    lw = max(3, int(5 * k))
    up = _chaikin([(x, y) for x, y in [(6, -26), (2, -112), (28, -152), (96, -144), (150, -114), (214, -94), (276, -68), (300, -42), (296, -26)]], 2)
    sola = [(8, 0), (292, 0), (306, -14), (298, -30), (12, -30), (0, -14)]
    salto = [(2, -26), (70, -26), (66, 0), (4, 0)]
    m = Image.new("L", sz, 0)
    md = ImageDraw.Draw(m)
    for poly in (up, sola, salto):
        md.polygon(P_(poly), fill=255)
    ring = m.filter(ImageFilter.MaxFilter(2 * lw + 1))
    ring = Image.fromarray((np.asarray(ring, np.int16) - np.asarray(m, np.int16)).clip(0, 255).astype(np.uint8))
    im = Image.new("RGBA", sz, (0, 0, 0, 0))
    cor_s = _lerpc(cor, (14, 12, 22), 0.35)
    mu = Image.new("L", sz, 0)
    ImageDraw.Draw(mu).polygon(P_(up), fill=255)
    _grad(im, mu, _lerpc(cor, (255, 255, 255), 0.18), cor_s, 7, 0.1)
    ms = Image.new("L", sz, 0)
    msd = ImageDraw.Draw(ms)
    msd.polygon(P_(sola), fill=255)
    msd.polygon(P_(salto), fill=255)
    _grad(im, ms, (58, 46, 52), (24, 20, 26), 8)
    d = ImageDraw.Draw(im)
    d.polygon(P_([(12, -32), (292, -32), (296, -27), (10, -27)]), fill=(0, 0, 0, 90))
    d.ellipse((*P_([(8, -156)])[0], *P_([(100, -122)])[0]), fill=(28, 16, 24, 255))                     # abertura do tornozelo
    d.polygon(P_([(112, -124), (140, -116), (166, -34), (136, -30)]), fill=_lerpc(cor, (255, 255, 255), 0.1) + (255,))   # tira
    d.line(P_([(112, -124), (136, -30)]), fill=RLINE, width=max(2, lw // 2))
    d.line(P_([(140, -116), (166, -34)]), fill=RLINE, width=max(2, lw // 2))
    d.ellipse((*P_([(134, -108)])[0], *P_([(160, -82)])[0]), fill=(238, 196, 70, 255), outline=RLINE, width=max(2, lw // 2))
    d.ellipse((*P_([(210, -100)])[0], *P_([(278, -70)])[0]), fill=(255, 255, 255, 120))                  # brilho do bico
    d.arc((*P_([(30, -140)])[0], *P_([(120, -70)])[0]), 200, 260, fill=(255, 255, 255, 150), width=max(2, lw // 2))
    im.paste(Image.new("RGBA", sz, RLINE), (0, 0), ring)
    out = im.resize((Wc // ss, Hc // ss), Image.LANCZOS)
    _SAP[key] = (out, ox / ss, oy / ss)
    return _SAP[key]


CORES_SAP = ((226, 74, 112), (240, 202, 66), (66, 150, 224), (96, 190, 118), (240, 132, 56), (168, 98, 204))


def d_sapatos(w, sh, a, t):
    """os seis pares de sapatos de menina, molhados, em fila na areia (a['fila'] = [(x, y, L)]), cada par com sua poça que brilha e pinga"""
    for k, (x, y, L) in sorted(enumerate(a["fila"]), key=lambda e: e[1][1]):
        cor = CORES_SAP[k % 6]
        ph = t * 0.9 + k * 1.3
        pw = L * 1.5
        lay = Image.new("RGBA", (int(pw * 2.4), int(L * 0.8)), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        cxl, cyl = lay.width / 2, lay.height * 0.45
        ld.ellipse((cxl - pw, cyl - L * 0.2, cxl + pw, cyl + L * 0.2), fill=(14, 20, 40, 190))
        ld.ellipse((cxl - pw * 0.72, cyl - L * 0.12, cxl + pw * 0.7, cyl + L * 0.12), fill=(70, 96, 150, 90))
        for j in range(2):                                                               # anel que abre na poça (pingo caindo)
            u = (ph * 0.5 + j * 0.5) % 1.0
            ld.ellipse((cxl - pw * 0.8 * u, cyl - L * 0.12 * u, cxl + pw * 0.8 * u, cyl + L * 0.12 * u), outline=(190, 215, 255, int(150 * (1 - u))), width=2)
        _cola(w, lay.filter(ImageFilter.GaussianBlur(2)), x - cxl, y - cyl)
        for j, (dx, dy, rot) in enumerate(((-0.52, 0.0, 0), (0.46, L * 0.07, 0))):
            im, ox, oy = sapato_img(L, cor)
            _cola(w, im, x + dx * L - ox, y + dy - oy)
        # gota pingando do bico do sapato
        fase = (ph * 0.5) % 1.0
        gx, gy = x + 0.72 * L, y - L * 0.12 + fase ** 2 * L * 0.2
        d = ImageDraw.Draw(w)
        if fase < 0.85:
            r_ = max(2.0, L * 0.022)
            d.ellipse((gx - r_, gy - r_, gx + r_, gy + r_ * 1.3), fill=(170, 214, 240, 230))


def d_sapato_boia(w, sh, a, t):
    """um sapato de menina boiando na água escura (meio afundado, balançando), com anéis na água"""
    x, y = a.get("pos", (430, 1680))
    L = a.get("L", 120)
    bal = math.sin(t * 1.8) * 3
    d = ImageDraw.Draw(w)
    for j in range(3):
        u = ((t * 0.5 + j / 3) % 1.0)
        r_ = L * (0.5 + 1.1 * u)
        d.ellipse((x - r_, y + 10 - r_ * 0.16, x + r_, y + 10 + r_ * 0.16), outline=(190, 215, 255, int(150 * (1 - u))), width=2)
    im, ox, oy = sapato_img(L, CORES_SAP[0])
    lay = Image.new("RGBA", (int(L * 1.6), int(L * 1.2)), (0, 0, 0, 0))
    lay.alpha_composite(im, (int(L * 0.3), int(L * 0.3)))
    lay = lay.rotate(16 + math.sin(t * 1.3) * 6, center=(lay.width / 2, lay.height * 0.6), resample=Image.BICUBIC)
    arr = np.asarray(lay, np.float32).copy()
    arr[..., :3] *= 0.72
    lay = Image.fromarray(arr.astype(np.uint8), "RGBA")
    ImageDraw.Draw(lay).rectangle((0, int(lay.height * 0.72), lay.width, lay.height), fill=(0, 0, 0, 0))    # abaixo da linha d'água
    _cola(w, lay, x - lay.width / 2, y - lay.height * 0.7 + bal)
    d.ellipse((x - L * 0.5, y + 6 + bal * 0.5, x + L * 0.55, y + 18 + bal * 0.5), fill=(70, 100, 160, 90))


# ------------------------------------------------------------------ mãos (cenas 0, 3 e 4)
def d_braco_cam(w, sh, a, t):
    """cena 0: o braço do rapaz (ombro -> cotovelo -> mão do rig) e, saindo dele, a mão aberta e enorme pra câmera (perspectiva forçada):
    manga branca que engrossa até um punho de terno, mão pálida com dedos mexendo e gota pingando. a: mov (o mesmo do ator), pose"""
    x, y, h = _path_at(sh, a["mov"], t)
    x, y = x * WW, y * WH
    pose = dict(POSES_[a["pose"]])
    (sx, sy), (ex, ey), (hx, hy) = rig_pts(x, y, h, pose, 1)
    esc = a.get("esc", 1.15)
    wx, wy = hx + a.get("dx", 190), hy + a.get("dy", 330) + math.sin(t * 1.4) * 8
    pts = [(sx, sy), (ex, ey), (hx, hy), (wx - 40, wy - 120 * esc * 0.2), (wx, wy)]
    wd = [h * 0.045, h * 0.05, h * 0.06, h * 0.12, 112 * esc]
    lay = Image.new("RGBA", (w.width, w.height), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)

    def tira(fill, ext):
        for (p0, p1, w0, w1) in zip(pts, pts[1:], wd, wd[1:]):
            nx, ny = p1[0] - p0[0], p1[1] - p0[1]
            n = math.hypot(nx, ny) or 1
            nx, ny = -ny / n, nx / n
            d.polygon([(p0[0] + nx * (w0 / 2 + ext), p0[1] + ny * (w0 / 2 + ext)), (p1[0] + nx * (w1 / 2 + ext), p1[1] + ny * (w1 / 2 + ext)),
                       (p1[0] - nx * (w1 / 2 + ext), p1[1] - ny * (w1 / 2 + ext)), (p0[0] - nx * (w0 / 2 + ext), p0[1] - ny * (w0 / 2 + ext))], fill=fill)
        for p, wv in zip(pts, wd):
            r_ = wv / 2 + ext
            d.ellipse((p[0] - r_, p[1] - r_, p[0] + r_, p[1] + r_), fill=fill)
    tira((22, 16, 14, 255), 7)
    tira((246, 246, 242, 255), 0)
    d.line((ex, ey, hx, hy), fill=(200, 200, 196, 255), width=5)
    _cola(w, lay, 0, 0)
    curl = 0.12 + 0.1 * math.sin(t * 2.2) + a.get("curl", 0)
    mao = _gira(_mao_img(esc * 1.0, PELE_M, curl, wig=1.0, braco=None), 90 + math.sin(t * 1.1) * 4)
    im, ox, oy = mao
    # punho do terno na base da mão
    d2 = ImageDraw.Draw(w)
    _cola(w, im, wx - ox, wy - oy - 6 * esc)
    d2.rounded_rectangle((wx - 118 * esc, wy - 6, wx + 118 * esc, wy + 36 * esc), 12, fill=(236, 236, 230, 255), outline=RLINE, width=7)
    if a.get("gota", True):                                           # gota que escorre do dedo médio e cai
        fase = (t * 0.8) % 1.0
        gx, gy = wx + 40 * esc, wy + 60 * esc + fase ** 2 * 420 * esc
        _gota(d2, gx, gy, 12 * esc * (0.7 + 0.3 * (1 - fase)), int(235 * (1 - fase * 0.5)))


def d_mao_close(w, sh, a, t):
    """plano próprio da mão dele (cenas 3 e 4): braço de terno branco entrando pela direita, palma aberta, gota pingando.
    a: x, y (punho), esc, ang; 'aceita': (deixa em que a mão da Marina entra, deixa em que ele fecha os dedos);
    'aperta': deixa em que ele aperta mais forte (já segurando)."""
    x, y, esc = a["x"], a["y"], a.get("esc", 1.3)
    ang = a.get("ang", -6) + math.sin(t * 1.3) * 1.5
    acei = a.get("aceita")
    ja = False
    curl = 0.14 + 0.04 * math.sin(t * 2.1)
    marina = None
    if acei:
        t_in, t_fecha = cue(sh, acei[0]), cue(sh, acei[1])
        ja = t >= t_in
        k_in = ease((t - t_in) / 0.55)
        marina = (x - 250 * esc - (1 - k_in) * 520 * esc, y + 36 * esc + (1 - k_in) * 140 * esc)
        curl = 0.14 + 0.82 * ease((t - t_fecha) / 0.45)
    if a.get("segura"):                                              # já está segurando a mão dela
        marina = (x - 250 * esc, y + 36 * esc)
        curl = 0.8
        if a.get("aperta") is not None:
            curl = 0.8 + 0.2 * ease((t - cue(sh, a["aperta"])) / 0.4)
            marina = (marina[0] + math.sin(t * 38) * 3 * ease((t - cue(sh, a["aperta"])) / 0.2), marina[1])
    palma = _gira(_flipx(_mao_img(esc, PELE_M, curl, ("palma",), braco="terno")), -ang)
    dedos = _gira(_flipx(_mao_img(esc, PELE_M, curl, ("dedos",), wig=1.0 if curl < 0.4 else 0.0)), -ang)
    for im, ox, oy in (palma,):
        _cola(w, im, x - ox, y - oy)
    if marina:
        mm = _mao_img(esc * 0.95, PELE_MA, 0.18, ("palma", "dedos"), braco="pele")
        mm = _gira(mm, -8 * (1 - 0.0))
        _cola(w, mm[0], marina[0] - mm[1], marina[1] - mm[2])
    im, ox, oy = dedos
    _cola(w, im, x - ox, y - oy)
    if a.get("gota", True) and not marina:
        fase = (t * 0.8) % 1.0
        gx, gy = x - 330 * esc, y + 60 * esc + fase ** 2 * 360 * esc
        d = ImageDraw.Draw(w)
        _gota(d, gx, gy, 12 * esc * (0.7 + 0.3 * (1 - fase)), int(235 * (1 - fase * 0.5)))


def d_chapeu_voa(w, sh, a, t):
    """o chapéu branco arrancado da cabeça: voa em arco, girando, da cabeça dele pra mão da Marina (a['de'] -> a['ate']); pinga"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if t < t0:
        return
    u = min(1.0, (t - t0) / (t1 - t0))
    if u >= 1.0:
        return                                                           # depois disso, o chapéu está na mão dela (prop do ator)
    ux = ease(u)
    x = a["p0"][0] + (a["p1"][0] - a["p0"][0]) * ux
    y = a["p0"][1] + (a["p1"][1] - a["p0"][1]) * ux - math.sin(math.pi * u) * a.get("arco", 180)
    im = _chapeu_img(a.get("r", 128)).rotate(-40 + 200 * u, expand=True, resample=Image.BICUBIC)
    _cola(w, im, x - im.width / 2, y - im.height / 2)
    dd = ImageDraw.Draw(w)
    sg = 1 if a["p1"][0] > a["p0"][0] else -1
    for k in range(6):                                                   # gotas voando do chapéu
        gx, gy = x - sg * (k + 1) * 18, y + k * 10 + 12
        dd.ellipse((gx - 5, gy - 6, gx + 5, gy + 5), fill=(170, 214, 240, int(230 - k * 35)))


# ------------------------------------------------------------------ o rapaz (busto) e o Boto
def d_rapaz_busto(w, sh, a, t):
    """o rapaz de busto, sem chapéu (cena 5): olhos pequenos e escuros, abaixa a cabeça e mostra o buraco que respira, vira Boto em etapas.
    a: x, y (centro da cabeça), R (raio), m=[(deixa, 0..1)], boca=[...], bow=[...]. Mesma cabeça do rapaz, o tempo todo."""
    R = a["R"]
    S = R / 0.2
    m = _kf(sh, a["m"], t) if a.get("m") else 0.0
    boca = _kf(sh, a["boca"], t) if a.get("boca") else 0.0
    bow = _kf(sh, a["bow"], t) if a.get("bow") else 0.0
    resp = 0.5 + 0.5 * math.sin(t * 3.4)
    tr = 0.0 < m < 0.98
    jx = (math.sin(t * 47) * 0.02 * R + math.sin(t * 31) * 0.015 * R) * (1 if tr else 0) + (math.sin(t * 60) * 0.03 * R if boca > 0.3 else 0)
    jy = math.sin(t * 1.9) * 0.01 * R + (math.sin(t * 53) * 0.015 * R if tr else 0)
    im0 = boto_head(S, m, boca, bow, resp)
    ext = int(S * 0.7)                                                   # o paletó continua pra baixo (o busto não termina no ar)
    im = Image.new("RGBA", (im0.width, im0.height + ext), (0, 0, 0, 0))
    im.alpha_composite(im0)
    dj = ImageDraw.Draw(im)
    jx0_, jx1_ = 0.6 * S - 0.31 * S, 0.6 * S + 0.31 * S
    dj.rectangle((jx0_, im0.height - 6, jx1_, im0.height + ext), fill=(244, 244, 240, 255))
    lwj = max(3, int(R * 0.07))
    dj.line((jx0_, im0.height - 6, jx0_, im0.height + ext), fill=RLINE, width=lwj)
    dj.line((jx1_, im0.height - 6, jx1_, im0.height + ext), fill=RLINE, width=lwj)
    dj.line((0.6 * S, im0.height * 0.84, 0.6 * S, im0.height + ext), fill=(196, 196, 194, 255), width=max(2, lwj // 2))
    if a.get("luz", True):                                               # a mesma luz do rio que ilumina os bonecos (a cor da pele casa)
        lz = LUZ_BG.get("rio")
        if lz:
            im = luz_ator(im, *lz)
    cx, cy = a["x"] + jx, a["y"] + jy
    _cola(w, im, cx - 0.6 * S, cy - 0.4 * S)
    if bow > 0.35 and m < 0.55:                                          # o sopro úmido saindo do buraco
        hx, hy = cx - 0.02 * R, cy - R * (0.93 + 0.12 * bow)
        sopro = (t * 0.8) % 1.0
        for k in range(6):
            ph = (sopro + k * 0.16) % 1.0
            r_ = R * (0.1 + 0.28 * ph)
            g = Image.new("RGBA", (int(r_ * 4), int(r_ * 4)), (0, 0, 0, 0))
            ImageDraw.Draw(g).ellipse((r_, r_, r_ * 3, r_ * 3), fill=(230, 240, 255, int(130 * (1 - ph) * (0.4 + resp * 0.6))))
            _cola(w, g.filter(ImageFilter.GaussianBlur(r_ * 0.5)), hx + math.sin(ph * 6 + k) * R * 0.1 - r_ * 2, hy - ph * R * 1.0 - r_ * 2)
        dd = ImageDraw.Draw(w)
        rng = np.random.default_rng(3)
        for k in range(8):                                               # gotas
            ph = (t * 1.3 + rng.random()) % 1.0
            gx, gy = hx + rng.uniform(-R * 0.3, R * 0.3), hy - ph * R * 0.8 + ph * ph * R * 1.0
            dd.ellipse((gx - 5, gy - 6, gx + 5, gy + 5), fill=(190, 225, 245, int(230 * (1 - ph))))


_BOTO = {}


def boto_img(L, boca=0.0, arco=0.0, cauda=0.0, ss=2):
    """o Boto (golfinho-rosa do Amazonas) de corpo inteiro, de perfil, focinho pra DIREITA. L = comprimento (px). boca 0..1: abre; arco: dorso curvado (-1..1);
    cauda: ângulo da nadadeira caudal (graus). Pele rosa mosqueada (cinza-rosada no dorso, clara na barriga), melão alto, focinho longo com dentes e cerdas,
    olho pequeno, peitoral larga e arredondada, dorsal baixa, cauda em meia-lua. Devolve (img, (x do bico, y do eixo) na imagem)"""
    key = (int(L), round(boca * 10), round(arco * 10), round(cauda / 4))
    if key in _BOTO:
        return _BOTO[key]
    N = ss
    Wc, Hc = int(L * 1.5 * N), int(L * 0.95 * N)
    ox, oy = int(L * 0.2 * N), int(L * 0.5 * N)                  # origem: cauda (x=0) no eixo do corpo
    sz = (Wc, Hc)
    P = lambda x, y: (ox + x * L * N, oy + y * L * N)
    lw = max(3, int(L * 0.006 * N))
    # --- perfil do corpo: espessura (metade) ao longo de t (0 = pedúnculo da cauda, 1 = ponta do bico)
    tt = [0.0, 0.06, 0.16, 0.28, 0.40, 0.52, 0.62, 0.70, 0.76, 0.80, 0.84, 0.90, 0.96, 1.0]
    wt = [0.010, 0.020, 0.045, 0.074, 0.096, 0.105, 0.100, 0.092, 0.088, 0.060, 0.030, 0.024, 0.019, 0.011]
    wb = [0.010, 0.018, 0.040, 0.066, 0.086, 0.096, 0.090, 0.074, 0.060, 0.042, 0.024, 0.018, 0.014, 0.009]
    tg = np.linspace(0, 1, 90)
    top_w = np.interp(tg, tt, wt) * (1 + 0.1 * np.exp(-((tg - 0.745) / 0.05) ** 2))        # o melão (testa) abaulado
    bot_w = np.interp(tg, tt, wb)
    cy_ = -arco * 0.13 * np.sin(np.pi * np.clip(tg, 0, 1) * 0.95) + arco * 0.05 * (tg - 0.5)   # dorso arqueado
    abre = 0.07 * boca
    # com a boca aberta, a mandíbula cai: abaixo do eixo do focinho (t > 0.8) o contorno de baixo vira a linha da boca
    bot_y = cy_ + bot_w
    top_y = cy_ - top_w
    mask = Image.new("L", sz, 0)
    pts_top = [P(t, y) for t, y in zip(tg, top_y)]
    bot_line = bot_y.copy()
    if boca > 0.02:
        for i, t in enumerate(tg):
            if t > 0.80:
                bot_line[i] = cy_[i] + 0.004
    pts_bot = [P(t, y) for t, y in zip(tg[::-1], bot_line[::-1])]
    ImageDraw.Draw(mask).polygon(pts_top + pts_bot, fill=255)
    # nadadeira caudal (meia-lua) no pedúnculo
    ca = math.radians(cauda)
    cx0, cy0 = P(0.0, cy_[0])
    fl = [(0.0, 0.0), (-0.05, -0.02), (-0.105, -0.085), (-0.14, -0.07), (-0.095, -0.012), (-0.082, 0.0), (-0.095, 0.012), (-0.14, 0.07), (-0.105, 0.085), (-0.05, 0.02)]
    flp = []
    for fx_, fy_ in fl:
        rx_ = fx_ * math.cos(ca) - fy_ * math.sin(ca) * 0.6
        ry_ = fx_ * math.sin(ca) + fy_ * math.cos(ca)
        flp.append((cx0 + rx_ * L * N, cy0 + ry_ * L * N))
    fluke = Image.new("L", sz, 0)
    ImageDraw.Draw(fluke).polygon(_chaikin(flp, 2), fill=255)
    # nadadeira peitoral (larga, arredondada, pra trás e pra baixo) e dorsal (baixa)
    j = int(np.searchsorted(tg, 0.66))
    px0, py0 = P(0.66, bot_y[j] - 0.02)
    pec = [(0.0, -0.02), (-0.03, 0.03), (-0.075, 0.1), (-0.115, 0.16), (-0.085, 0.175), (-0.04, 0.14), (0.0, 0.07), (0.03, 0.0)]
    pec = _chaikin([(px0 + x * L * N, py0 + y * L * N) for x, y in pec], 2)
    pecm = Image.new("L", sz, 0)
    ImageDraw.Draw(pecm).polygon(pec, fill=255)
    j2 = int(np.searchsorted(tg, 0.44))
    dx0, dy0 = P(0.44, top_y[j2] + 0.012)
    dor = [(0.0, 0.0), (-0.01, -0.035), (-0.035, -0.07), (-0.062, -0.034), (-0.1, 0.0)]
    dor = _chaikin([(dx0 + x * L * N, dy0 + y * L * N) for x, y in dor], 2)
    dorm = Image.new("L", sz, 0)
    ImageDraw.Draw(dorm).polygon(dor, fill=255)
    # silhueta final + contorno
    uni = Image.fromarray(np.maximum.reduce([np.asarray(mask), np.asarray(fluke), np.asarray(pecm), np.asarray(dorm)]))
    ring = uni.filter(ImageFilter.MaxFilter(2 * lw + 1))
    ring = Image.fromarray((np.asarray(ring, np.int16) - np.asarray(uni, np.int16)).clip(0, 255).astype(np.uint8))
    im = Image.new("RGBA", sz, (0, 0, 0, 0))
    # mandíbula inferior (boca aberta): polígono girado em torno da articulação
    jaw_m = None
    if boca > 0.02:
        hx_, hy_ = P(0.80, cy_[int(np.searchsorted(tg, 0.80))] + 0.004)
        ang = math.radians(28 * boca)
        jaw = [(0.0, 0.0), (0.20, 0.0), (0.2, 0.012), (0.12, 0.034), (0.02, 0.05), (-0.03, 0.045)]
        jp = [(hx_ + (x * math.cos(ang) - y * math.sin(ang)) * L * N, hy_ + (x * math.sin(ang) + y * math.cos(ang)) * L * N) for x, y in jaw]
        jp = [(2 * hx_ - x, y) for x, y in jp]                                  # (sempre pra direita: refletido abaixo)
        jp = [(hx_ + (x * math.cos(ang) - y * math.sin(ang)) * L * N, hy_ + (x * math.sin(ang) + y * math.cos(ang)) * L * N) for x, y in jaw]
        jaw_m = Image.new("L", sz, 0)
        ImageDraw.Draw(jaw_m).polygon(_chaikin(jp, 1), fill=255)
        # a boca por dentro (cunha escura) entre o focinho de cima e a mandíbula
        wedge = [P(0.80, cy_[int(np.searchsorted(tg, 0.80))] + 0.004), (jp[1][0], jp[1][1]), P(1.0, cy_[-1] + 0.004)]
        wm = Image.new("L", sz, 0)
        ImageDraw.Draw(wm).polygon(wedge, fill=255)
        _grad(im, wm, (92, 18, 34), (140, 40, 62), 3)
        # (a mandíbula entra no contorno)
        uni = Image.fromarray(np.maximum(np.asarray(uni), np.asarray(jaw_m)))
        ring = uni.filter(ImageFilter.MaxFilter(2 * lw + 1))
        ring = Image.fromarray((np.asarray(ring, np.int16) - np.asarray(uni, np.int16)).clip(0, 255).astype(np.uint8))
        im.paste(Image.new("RGBA", sz, RLINE), (0, 0), ring)
    # cores: dorso cinza-rosado -> flanco rosa -> barriga clara; mosqueado
    _grad(im, uni, (214, 134, 158), (252, 204, 214), 5, 0.06)
    rng = np.random.default_rng(7)
    mk = Image.new("RGBA", sz, (0, 0, 0, 0))
    md = ImageDraw.Draw(mk)
    for k in range(70):
        t_ = rng.uniform(0.08, 0.92)
        yy = cy_[min(89, int(t_ * 89))] + rng.uniform(-0.8, 0.9) * (top_w[min(89, int(t_ * 89))] if rng.random() < 0.5 else bot_w[min(89, int(t_ * 89))])
        r_ = rng.uniform(0.006, 0.02)
        cor = (146, 96, 124, int(rng.uniform(40, 80))) if k % 3 else (255, 228, 234, int(rng.uniform(60, 110)))
        x_, y_ = P(t_, yy)
        md.ellipse((x_ - r_ * L * N * 1.3, y_ - r_ * L * N, x_ + r_ * L * N * 1.3, y_ + r_ * L * N), fill=cor)
    for k in range(7):                                                            # cicatrizes claras (riscos finos)
        t_ = rng.uniform(0.2, 0.7)
        x_, y_ = P(t_, cy_[min(89, int(t_ * 89))] - top_w[min(89, int(t_ * 89))] * rng.uniform(0.2, 0.7))
        md.line((x_, y_, x_ + 0.03 * L * N, y_ + 0.012 * L * N), fill=(255, 236, 240, 150), width=max(2, lw // 2))
    mk.putalpha(Image.fromarray(np.minimum(np.asarray(mk.getchannel("A")), np.asarray(uni))))
    im.alpha_composite(mk.filter(ImageFilter.GaussianBlur(L * 0.002 * N)))
    # dorso mais escuro (sombra no topo) e brilho de pele molhada em cima do lombo
    dk = Image.new("RGBA", sz, (0, 0, 0, 0))
    dd_ = ImageDraw.Draw(dk)
    dd_.polygon([P(t, y) for t, y in zip(tg, cy_ - top_w * 0.98)] + [P(t, y) for t, y in zip(tg[::-1], (cy_ - top_w * 0.35)[::-1])], fill=(126, 78, 110, 90))
    dk.putalpha(Image.fromarray(np.minimum(np.asarray(dk.getchannel("A")), np.asarray(uni))))
    im.alpha_composite(dk.filter(ImageFilter.GaussianBlur(L * 0.006 * N)))
    br = Image.new("RGBA", sz, (0, 0, 0, 0))
    bx0, by0 = P(0.28, cy_[25] - top_w[25] * 0.72)
    bx1, by1 = P(0.62, cy_[55] - top_w[55] * 0.4)
    ImageDraw.Draw(br).line((bx0, by0, bx1, by1), fill=(255, 245, 248, 130), width=int(L * 0.012 * N))
    br.putalpha(Image.fromarray(np.minimum(np.asarray(br.getchannel("A")), np.asarray(uni))))
    im.alpha_composite(br.filter(ImageFilter.GaussianBlur(L * 0.006 * N)))
    # a peitoral e a cauda um tom mais escuro (cinza-rosado)
    for mm in (pecm, fluke, dorm):
        o = Image.new("RGBA", sz, (176, 112, 140, 70))
        o.putalpha(Image.fromarray(np.minimum(np.asarray(mm), 70)))
        im.alpha_composite(o)
    im.paste(Image.new("RGBA", sz, RLINE), (0, 0), ring)
    d = ImageDraw.Draw(im)
    # linha da boca (fechada) ou borda da boca aberta, dentes e cerdas
    jx_ = int(np.searchsorted(tg, 0.80))
    mx0, my0 = P(0.775, cy_[int(np.searchsorted(tg, 0.775))] + 0.017)
    mx1, my1 = P(0.995, cy_[-1] + 0.004)
    if boca <= 0.02:
        d.line([(mx0, my0), (_lerp(mx0, mx1, 0.4), _lerp(my0, my1, 0.4) + 0.004 * L * N), (mx1, my1)], fill=RLINE, width=lw, joint="curve")
        for k in range(14):
            u = (k + 0.5) / 14
            x_, y_ = _lerp(mx0, mx1, u * 0.96), _lerp(my0, my1, u * 0.96) + 0.0035 * L * N
            d.polygon([(x_ - 0.0035 * L * N, y_), (x_ + 0.0035 * L * N, y_), (x_ + 0.0005 * L * N, y_ + 0.011 * L * N)], fill=(252, 246, 230, 255))
    else:
        for k in range(15):                                                          # dentes de cima (cônicos) e de baixo
            u = 0.04 + 0.92 * k / 14
            tx = 0.80 + 0.195 * u
            x_, y_ = P(tx, cy_[min(89, int(tx * 89))] + 0.004)
            d.polygon([(x_ - 0.0035 * L * N, y_), (x_ + 0.0035 * L * N, y_), (x_, y_ + 0.013 * L * N)], fill=(252, 246, 230, 255), outline=RLINE)
            ang2 = math.radians(28 * boca)
            hx2, hy2 = P(0.80, cy_[int(np.searchsorted(tg, 0.80))] + 0.004)
            lx = hx2 + (tx - 0.80) * L * N * math.cos(ang2)
            ly = hy2 + (tx - 0.80) * L * N * math.sin(ang2)
            d.polygon([(lx - 0.0032 * L * N, ly), (lx + 0.0032 * L * N, ly), (lx, ly - 0.012 * L * N)], fill=(252, 246, 230, 255), outline=RLINE)
        tx0, ty0 = P(0.84, cy_[int(np.searchsorted(tg, 0.84))] + 0.012)                  # língua
        d.ellipse((tx0, ty0, tx0 + 0.07 * L * N, ty0 + 0.016 * L * N), fill=(232, 110, 130, 255))
    for k in range(7):                                                                 # cerdas curtas no focinho (característica do boto)
        t_ = 0.90 + 0.012 * k
        x_, y_ = P(t_, cy_[min(89, int(t_ * 89))] - top_w[min(89, int(t_ * 89))])
        d.line((x_, y_, x_ + 0.002 * L * N, y_ - 0.008 * L * N), fill=(70, 40, 56, 255), width=max(2, lw // 2))
    # olho pequeno (acima do canto da boca) com brilho; sulco do melão
    ex_, ey_ = P(0.745, cy_[int(np.searchsorted(tg, 0.745))] - 0.008)
    er = 0.0095 * L * N
    d.ellipse((ex_ - er, ey_ - er, ex_ + er, ey_ + er), fill=(10, 6, 10, 255), outline=RLINE, width=max(2, lw // 2))
    d.ellipse((ex_ - er * 0.2, ey_ - er * 0.65, ex_ + er * 0.5, ey_ - er * 0.05), fill=(255, 255, 255, 235))
    d.arc((ex_ - er * 1.9, ey_ - er * 1.9, ex_ + er * 1.9, ey_ + er * 1.1), 190, 330, fill=(120, 70, 96, 255), width=max(2, lw // 2))
    sx0, sy0 = P(0.80, cy_[int(np.searchsorted(tg, 0.80))] - top_w[int(np.searchsorted(tg, 0.80))] * 0.9)
    d.arc((sx0 - 0.06 * L * N, sy0 - 0.02 * L * N, sx0 + 0.015 * L * N, sy0 + 0.05 * L * N), 270, 40, fill=(150, 90, 120, 255), width=max(2, lw // 2))
    out = im.resize((Wc // N, Hc // N), Image.LANCZOS)
    r = (out, ((ox + L * N) / N, oy / N))
    if len(_BOTO) > 40:
        _BOTO.clear()
    _BOTO[key] = r
    return r


def d_boto_pulo(w, sh, a, t):
    """o Boto de corpo inteiro salta da margem pro rio: sai do lugar onde ele estava (a['p0'] = centro do corpo), faz um arco no ar (a['apex'] px acima da corda),
    grita (boca aberta no alto) e mergulha de focinho em a['p1'] (a água engole o corpo: o resto some atrás da linha d'água). a: de, dive, p0, p1, apex, L, grito=(t0, t1)"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["dive"])
    if t < t0:
        return
    u = (t - t0) / (t1 - t0)
    if u > 1.55:
        return
    (x0, y0), (x1, y1) = a["p0"], a["p1"]
    L = a["L"]
    ap = a["apex"]
    if u <= 1.0:
        x = x0 + (x1 - x0) * u
        y = y0 + (y1 - y0) * u - ap * 4 * u * (1 - u)
        dx, dy = x1 - x0, (y1 - y0) - ap * 4 * (1 - 2 * u)
    else:                                                        # já debaixo d'água: segue a mesma direção, devagar
        dx, dy = (x1 - x0), (y1 - y0) + ap * 4
        k = u - 1.0
        x = x1 + dx * 0.5 * k
        y = y1 + (dy * 0.5 + 0.15 * L) * k
    ang = -math.degrees(math.atan2(dy, dx))
    g0, g1 = a.get("grito", (1e9, 1e9))
    g0, g1 = cue(sh, g0), cue(sh, g1)
    boca = ease((t - g0) / 0.12) * (1 - ease((t - g1) / 0.15)) if t >= g0 else 0.0
    arco = 0.9 * math.sin(math.pi * min(1.0, u)) - 0.15
    cauda = 18 * math.sin(t * 20) * (1 - min(1.0, u) * 0.5)
    im, (bx, by) = boto_img(L, boca, arco, cauda)
    pvx, pvy = bx - 0.5 * L, by                                   # o centro do corpo (eixo)
    D = int(max(im.width, im.height) * 1.7) // 2 * 2
    sq = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    sq.alpha_composite(im, (int(D / 2 - pvx), int(D / 2 - pvy)))
    sq = sq.rotate(ang, resample=Image.BICUBIC)
    tl = (int(x - D / 2), int(y - D / 2))
    if u > 0.7:                                                    # a água por cima: nada abaixo da superfície aparece
        cut = int(y1 - tl[1])
        if 0 <= cut < D:
            sq = sq.copy()
            ImageDraw.Draw(sq).rectangle((0, cut, D, D), fill=(0, 0, 0, 0))
        elif cut < 0:
            return
    if u < 0.12:                                                   # entra em cena num lampejo de água (o rapaz some no mesmo instante)
        al = u / 0.12
        sq.putalpha(sq.getchannel("A").point(lambda v: int(v * al)))
    _cola(w, sq, *tl)
    if u < 0.35:                                                   # respingo de saída: gotas da margem
        rng = np.random.default_rng(5)
        dd = ImageDraw.Draw(w)
        for q in range(16):
            vx, vy = rng.uniform(-170, 170), rng.uniform(60, 260)
            kk = u * (t1 - t0)
            gx, gy = x0 + vx * kk, y0 + 0.45 * L - (vy * kk - 520 * kk * kk)
            rr = rng.uniform(3, 7)
            dd.ellipse((gx - rr, gy - rr, gx + rr, gy + rr * 1.3), fill=(220, 236, 255, int(220 * (1 - u / 0.35))))


def d_nadadeira(w, sh, a, t):
    """o mergulho: respingo da água (coluna e gotas voando), anéis que abrem e a nadadeira rosa que sobe, corta a água e some. a: x, y (superfície), de"""
    t0 = cue(sh, a["de"])
    if t < t0:
        return
    k = t - t0
    f = 2
    Wl, Hl = 900, 560
    lay = Image.new("RGBA", (Wl * f, Hl * f), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = 450 * f, 380 * f
    for j in range(4):                                                       # anéis na água
        kk = k - j * 0.16
        if kk <= 0:
            continue
        r_ = 30 + 250 * kk
        al = int(210 * max(0, 1 - kk / 1.5))
        d.ellipse((cx - r_ * f, cy - r_ * 0.26 * f, cx + r_ * f, cy + r_ * 0.26 * f), outline=(200, 222, 255, al), width=4 * f)
    if k < 0.7:                                                              # coluna de água + gotas em arco
        kc = k / 0.7
        hh = (1 - (2 * kc - 1) ** 2) * 190 if kc < 1 else 0
        wd = 36 + 60 * kc
        d.polygon([(cx - wd * f, cy), (cx - wd * 0.4 * f, cy - hh * f), (cx - wd * 0.1 * f, cy - hh * 1.15 * f), (cx + wd * 0.2 * f, cy - hh * f), (cx + wd * f, cy)], fill=(214, 232, 255, int(220 * (1 - kc * 0.6))))
        rng = np.random.default_rng(11)
        for q in range(34):
            vx, vy = rng.uniform(-260, 260), rng.uniform(220, 520)
            px_ = cx + vx * k * f
            py_ = cy - (vy * k - 640 * k * k) * f
            r_ = rng.uniform(3, 8) * f
            if py_ < cy + 10 * f:
                d.ellipse((px_ - r_, py_ - r_, px_ + r_, py_ + r_ * 1.3), fill=(226, 238, 255, int(235 * (1 - kc * 0.7))))
    if k > 0.35:                                                             # a nadadeira dorsal rosa corta a água (e a espuma atrás)
        kk = k - 0.35
        v = ease(kk / 0.25) * (1 - ease((kk - 0.55) / 0.35))
        x_ = cx + kk * 170 * f
        hh = 215 * v * f
        d.polygon([(x_ - 54 * f, cy), (x_ - 12 * f, cy - hh), (x_ + 2 * f, cy - hh * 0.92), (x_ + 46 * f, cy)], fill=(236, 152, 176, 255), outline=RLINE, width=3 * f)
        d.line((x_ - 12 * f, cy - hh, x_ + 46 * f, cy), fill=(252, 196, 212, 255), width=4 * f)
        d.ellipse((x_ - 70 * f, cy - 8 * f, x_ + 62 * f, cy + 14 * f), fill=(214, 232, 255, int(170 * v)))
        for q in range(5):
            d.arc((x_ - (80 + q * 40) * f, cy - 10 * f, x_ - (20 + q * 40) * f, cy + 16 * f), 180, 360, fill=(220, 236, 255, int(150 * v * (1 - q / 5))), width=3 * f)
    lay = lay.resize((Wl, Hl), Image.LANCZOS)
    _cola(w, lay, a["x"] - 450, a["y"] - 380)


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




_cache_p = {}


def d_porta(w, sh, a, t):
    """a porta do quarto: treme a cada batida (a['batidas'] = deixas); a luz fria da rua entra pela fresta e desenha no chão a SOMBRA de quem está do outro lado
    (corpo e aba larga de chapéu); depois a água entra e se espalha"""
    if "layer_qu25_porta" not in _cache_p:
        _cache_p["layer_qu25_porta"] = Image.open(os.path.join(BG, "qu25_porta.png")).convert("RGBA")
    dx = dy = 0.0
    for tb in a.get("batidas", []):
        k = t - cue(sh, tb)
        if 0 <= k < 0.5:
            dx += math.sin(k * 75) * 18 * (1 - k / 0.5) ** 1.4
            dy += math.sin(k * 53) * 5 * (1 - k / 0.5)
    px0, py0, px1, py1 = C.QU_PORTA
    xs = (px0 + px1) / 2
    d = ImageDraw.Draw(w)
    d.rectangle((px0 + 4, py1 - 18, px1 - 4, py1 - 8), fill=(120, 150, 230, 210))     # a fresta: luar de fora
    if a.get("sombra") is not None:                                                       # luz fria no chão + sombra de corpo e aba larga
        k = ease((t - cue(sh, a["sombra"])) / 0.6)
        if k > 0:
            lay = Image.new("RGBA", (900, 520), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            cxl = 450
            ld.polygon([(cxl - 150, 6), (cxl + 150, 6), (cxl + 330, 500), (cxl - 330, 500)], fill=(110, 140, 220, int(120 * k)))     # cunha de luz no chão
            sw = math.sin(t * 0.9) * 6
            col = (8, 6, 14, int(240 * k))
            for sg in (-1, 1):                                                          # pernas: sombras curtas
                ld.polygon([(cxl + sg * 22 - 22, 6), (cxl + sg * 22 + 22, 6), (cxl + sg * 34 + sw + 26, 120), (cxl + sg * 34 + sw - 26, 120)], fill=col)
            ld.polygon([(cxl - 80 + sw, 112), (cxl + 80 + sw, 112), (cxl + 62 + sw, 210), (cxl - 62 + sw, 210)], fill=col)       # tronco
            ld.ellipse((cxl - 44 + sw, 200, cxl + 44 + sw, 262), fill=col)                                                       # cabeça
            ld.ellipse((cxl - 210 + sw, 228, cxl + 210 + sw, 276), fill=col)                                                     # aba larga bem aberta
            ld.chord((cxl - 74 + sw, 180, cxl + 74 + sw, 250), 180, 360, fill=col)                                               # copa
            w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2.5)), (int(xs - cxl), int(py1 - 8)))
    if a.get("agua") is not None:                                                         # fio de água entrando e se espalhando pelo chão
        k = ease((t - cue(sh, a["agua"])) / 3.0)
        if k > 0:
            lay = Image.new("RGBA", (700, 160), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            rx = 40 + 300 * k
            ld.ellipse((350 - rx, 80 - 20 - 36 * k, 350 + rx * 0.9, 80 + 24 + 36 * k), fill=(30, 40, 78, int(200 * k)))
            ld.ellipse((350 - rx * 0.7, 80 - 10 - 20 * k, 350 + rx * 0.5, 80 + 6 + 20 * k), fill=(120, 150, 220, int(110 * k)))
            w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)), (int(xs - 350), int(py1 - 2 - 80)))
    # a folha da porta por cima (treme), com a base presa
    _cola(w, _cache_p["layer_qu25_porta"], dx, dy)
    if a.get("sombra") is not None:
        dd = ImageDraw.Draw(w)
        k = ease((t - cue(sh, a["sombra"])) / 0.6)
        if k > 0:                                                                          # dois pés escuros na fresta
            dd.rectangle((xs - 70 + dx, py1 - 18, xs - 26 + dx, py1 - 8), fill=(8, 6, 14, int(240 * k)))
            dd.rectangle((xs + 22 + dx, py1 - 18, xs + 66 + dx, py1 - 8), fill=(8, 6, 14, int(240 * k)))


def d_gotas_mao(w, sh, a, t):
    """gotas escorrendo do chapéu na mão de alguém (posição calculada pelo rig). a: ator (x, y, h em px), pose, de/some"""
    (sx, sy), (ex, ey), (hx, hy) = rig_pts(a["x"], a["y"], a["h"], POSES_[a["pose"]], 1)
    d = ImageDraw.Draw(w)
    gx0, gy0 = hx + a.get("dx", 0.2 * a["h"] * 0.9), hy + a.get("dy", 0.06 * a["h"])
    for k in range(3):
        ph = ((t * 1.1) + k / 3) % 1.0
        gx = gx0 + (k - 1) * a["h"] * 0.09
        gy = gy0 + ph ** 2 * a["h"] * 0.35
        if ph < 0.97:
            _gota(d, gx, gy, 6, int(235 * (1 - ph * 0.3)))
    if a.get("chao"):
        ph = (t * 1.1) % 1.0
        r_ = 8 + ph * 60
        d.ellipse((gx0 - r_, a["chao"] - r_ * 0.2, gx0 + r_, a["chao"] + r_ * 0.2), outline=(190, 215, 255, int(170 * (1 - ph))), width=2)


DESENHOS.update(fogueira=d_fogueira, lampadas=d_lampadas, casais=d_casais, mao_close=d_mao_close, braco_cam=d_braco_cam, chapeu_voa=d_chapeu_voa,
                rapaz_busto=d_rapaz_busto, boto_corpo=d_boto_pulo, nadadeira=d_nadadeira, sapato_boia=d_sapato_boia, sapatos=d_sapatos,
                agua=d_agua, pegadas_umidas=d_pegadas_umidas, porta=d_porta, gotas=d_gotas, gotas_mao=d_gotas_mao)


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


# fila dos seis pares de sapatos na areia (atrás dos dois): x, y dos pés, comprimento (menor = mais longe)
FILA = [(250 + k * 170, 1840 - k * 6, 124 - k * 3) for k in range(6)]
BOIA = (470, 1705)

VISUAL = {
    # 0 — GANCHO: o rapaz de branco, de corpo inteiro, vem andando devagar com a mão aberta estendida pra câmera (braço ligado ao corpo)
    0: dict(bg="festa", tensao=0.4, foco=[(0, 0.6), ("end", 0.25)],
            cam25=[(0, 700, 1500, 1.08, 0.0), (2.6, 700, 1490, 1.18, 0.08), ("end", 700, 1470, 1.3, 0.12)],
            actors=PISTA() + [BARRACA,
                              # a quadrilha: dois casais de verdade dançando dos dois lados dele
                              GENTE(MOCO1, 230, 1930, 560, danca(6, "dan_r", "dan_l"), mood="happy", mov=balanca(230, 1930, 560, 6, 16), d25=prof(1930)),
                              GENTE(MOCA1, 440, 1930, 540, danca(6, "dan_l", "dan_r"), mood="happy", mov=balanca(440, 1930, 540, 6, 16), d25=prof(1930)),
                              GENTE(MOCO2, 1050, 1920, 540, danca(6, "dan_l", "dan_r", 0.6), mood="happy", mov=balanca(1050, 1920, 540, 6, 16, 1.2), d25=prof(1920)),
                              GENTE(MOCA3, 1250, 1920, 520, danca(6, "dan_r", "dan_l", 0.6), mood="happy", mov=balanca(1250, 1920, 520, 6, 16, 1.2), d25=prof(1920)),
                              GENTE(RAPAZ, 690, 2120, 820, [(0, "estende")], mood="smirk", look=0.3, noblink=True, passos=(0.0, "end"),
                                    mov=[(0, _fx(660), _fy(2110), 810), (1.3, _fx(690), _fy(2130), 835), (2.7, _fx(670), _fy(2150), 860), ("end", _fx(700), _fy(2170), 885)]),
                              dict(desenho="braco_cam", pose="estende", d25=1.0, esc=0.5, dx=40, dy=90,
                                   mov=[(0, _fx(660), _fy(2110), 810), (1.3, _fx(690), _fy(2130), 835), (2.7, _fx(670), _fy(2150), 860), ("end", _fx(700), _fy(2170), 885)])]),
    # 1 — a festa: Marina encostada na barraca; ele roda uma menina; os seis vestidos; um casal some no escuro; ele volta só, ajeitando a aba
    1: dict(bg="festa", tensao=0.5, foco=[(0, 0.4), (1.7, 0.0), (3.4, 0.3)],
            cam25=[(0, 700, 1500, 1.1, 0.0), (1.7, 740, 1500, 1.18, 0.04), (1.71, 700, 1750, 1.4, 0.0), (3.4, 700, 1750, 1.55, 0.06),
                   (3.41, 560, 1620, 1.6, 0.0), (5.05, 1020, 1620, 1.6, 0.0),
                   (5.06, 820, 1500, 1.2, 0.0), (5.9, 900, 1500, 1.3, 0.1), ("end", 780, 1480, 1.35, 0.12)],
            actors=[LAMP_A, FOGO_A] + CASAIS(some=1.7) + CASAIS(de=3.4) + [BARRACA,
                              GENTE(MARINA, 560, 2150, MAR_H, [(0, "encosta")], mood="worried", look=0.6, some=1.7),
                              GENTE(MARINA, 560, 2150, MAR_H, [(0, "encosta")], mood="worried", look=0.6, de=5.05),
                              GENTE(RAPAZ, 900, 1950, 520, danca(3.3, "dan_r", "dan_l"), mood="smirk", some=1.7, mov=balanca(900, 1950, 520, 3.4), d25=prof(1950)),
                              GENTE(MOCA1, 1240, 1950, 480, danca(3.3, "dan_l", "dan_r"), mood="happy", some=1.7, mov=balanca(1240, 1950, 480, 3.4), d25=prof(1950)),
                              # 3.4–5.05: um casal sai da luz da fogueira rumo à escuridão da margem (ela, de olhar vidrado, parada de tanto sono)
                              GENTE(RAPAZ, 600, 1960, 560, [(0, "hold_hand")], de=3.4, some=5.05, mood="smirk", look=0.5, noblink=True,
                                    walk=(3.45, 5.0, _fx(600), _fx(1180)), d25=prof(1960)),
                              GENTE(MOCA2, 480, 1960, 540, [(0, "stand")], de=3.4, some=5.05, mood="calm", look=1.0, noblink=True,
                                    walk=(3.45, 5.0, _fx(470), _fx(1060)), d25=prof(1960)),
                              # 5.05–: ele volta sozinho, sem pressa, ajeitando a aba
                              GENTE(RAPAZ, 1000, 1900, 640, [(0, "stand"), (5.6, "aba")], de=5.05, passos=(5.05, 5.7), mood="smirk",
                                    mov=[(5.05, _fx(1250), _fy(1680), 360), (5.7, _fx(900), _fy(2000), 700)], d25=prof(1850))]),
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
    # 3 — o convite: a pista abre, ele vem até a câmera; mão estendida (plano próprio, com braço e manga); "Marina"; ela, assustada; ela aceita a mão
    3: dict(bg="festa", tensao=0.7, foco=[(0, 0.2), (1.7, 0.9), (3.2, 0.9), (4.0, 0.9), (5.5, 0.9), (6.0, 0.2)],
            cam25=[(0, 680, 1520, 1.1, 0.0), (1.6, 680, 1520, 1.2, 0.08),
                   (1.7, 830, 1500, 2.0, 0.0), (3.15, 830, 1480, 2.25, 0.05),
                   (3.2, 560, 1500, 1.5, 0.0), (3.95, 560, 1500, 1.62, 0.05),
                   (4.0, 640, 1494, 2.3, 0.0), (5.45, 640, 1494, 2.6, 0.05),
                   (5.5, 560, 1500, 1.5, 0.0), (6.0, 560, 1500, 1.62, 0.04),
                   (6.01, 650, 1400, 1.0, 0.0), ("end", 650, 1380, 1.12, 0.1)],
            actors=PISTA() + [BARRACA,
                              # a multidão abre: quem dançava no meio vai pros lados, sem olhar
                              GENTE(MOCA3, 760, 1900, 480, danca(1.6, "dan_l", "dan_r"), mood="happy", some=3.2, d25=prof(1900), passos=(0.6, 1.6),
                                    mov=[(0.5, _fx(760), _fy(1900), 480), (1.5, _fx(980), _fy(1900), 480)]),
                              GENTE(MOCA2, 1060, 1900, 480, danca(1.6, "dan_r", "dan_l"), mood="happy", some=3.2, d25=prof(1900), passos=(0.6, 1.6),
                                    mov=[(0.5, _fx(1060), _fy(1900), 480), (1.5, _fx(1220), _fy(1900), 480)]),
                              GENTE(MOCA1, 200, 1900, 460, danca(7, "dan_l", "dan_r"), mood="happy", some=3.2, d25=prof(1900)),
                              # Marina de xadrez e chapéu de palha, de frente pra ele; ele vem do fundo e PARA NA FRENTE DELA, mão estendida até a dela
                              GENTE(MARINA, 540, 2150, MAR_H, [(0, "stand"), (1.2, "dan_r")], mood="worried", look=0.9, noblink=True, some=3.2, moods=[(1.3, "scared")]),
                              GENTE(RAPAZ, 780, 1800, 600, [(0, "stand"), (1.3, "estende")], mood="smirk", talk_voice="R", some=3.2, passos=(0.1, 1.4),
                                    mov=[(0, _fx(900), _fy(1750), 480), (1.4, _fx(800), _fy(2150), RAP_H)]),
                              # 3.2–3.95: plano próprio da mão (braço de terno, palma aberta, gota)
                              dict(desenho="mao_close", x=840, y=1500, esc=1.15, ang=-4, d25=1.0, de=3.2, some=3.95),
                              # 4.0–5.5: Marina de frente, assustada, olhos nele
                              GENTE(MARINA, 640, 2150, MAR_H, [(0, "stand")], mood="scared", look=0.0, noblink=True, de=4.0, some=5.5),
                              # 5.5–6.0: a mão dela entra na dele (ela aceita); ele fecha os dedos
                              dict(desenho="mao_close", x=840, y=1500, esc=1.15, ang=-4, d25=1.0, de=5.5, some=6.0, aceita=(5.5, 5.8), gota=False),
                              # 6.0–: os dois de mãos dadas na pista; a tia, ao fundo, segurada por duas moças que riem sem perceber
                              GENTE(ROSA, 650, 1830, 480, [(0, "hands_up")], mood="terrified", de=6.0, noblink=True, d25=prof(1880)),
                              GENTE(MOCA1, 500, 1830, 450, [(0, "puxa_tia")], mood="happy", de=6.0, d25=prof(1880)),
                              GENTE(MOCA2, 800, 1830, 450, [(0, "puxa_tia")], mood="happy", de=6.0, flip=True, d25=prof(1880)),
                              GENTE(MARINA, 370, 2150, MAR_H, [(0, "dan_r")], mood="scared", look=0.8, de=6.0, noblink=True),
                              GENTE(RAPAZ, 930, 2150, RAP_H, [(0, "dan_l")], mood="smirk", de=6.0)]),
    # 4 — o rio: dançam na beira, o chão fica mole, "Sete. Você é a sétima.", a mão que aperta, os seis pares de sapatos atrás dele, o sapato boiando
    4: dict(bg="rio", tensao=0.7, foco=[(0, 0.5), (2.4, 0.3), (6.4, 1.0), (8.6, 0.6), (9.7, 0.0), (13.3, 0.7), (16.1, 0.2)],
            cam25=[(0, 760, 1450, 1.05, 0.0), (2.3, 800, 1450, 1.15, 0.08),
                   (2.31, 800, 2000, 1.7, 0.0), (6.3, 800, 2000, 1.9, 0.08),
                   (6.31, 1010, 1455, 2.3, 0.0), (8.5, 1010, 1455, 2.5, 0.04),
                   (8.55, 800, 1640, 1.7, 0.0), (9.65, 800, 1640, 1.85, 0.04),
                   (9.7, 780, 1420, 1.15, 0.0), (11.55, 780, 1420, 1.25, 0.06),
                   (11.56, 700, 1620, 1.6, 0.0), (13.3, 840, 1620, 1.75, 0.06),
                   (13.31, 420, 1800, 2.0, 0.0), ("end", 1000, 1800, 2.0, 0.0)],
            fx=dict(shake=(10.82, 11.5)),
            actors=[dict(desenho="agua", d25=2.25), dict(desenho="sapato_boia", d25=1.3, pos=BOIA, L=110),
                    dict(desenho="sapatos", d25=1.3, fila=FILA),
                    dict(desenho="pegadas_umidas", x=1030, y=2140, de=2.4, d25=1.0),
                    GENTE(MARINA, 560, 2150, MAR_H, [(0, "dan_r"), (10.3, "recua")], mood="worried", look=0.9, noblink=True, some=13.3,
                          moods=[(6.9, "scared")], mov=balanca(560, 2150, MAR_H, 9.8, 22) + [(10.4, _fx(540), _fy(2150), MAR_H), (16.1, _fx(520), _fy(2150), MAR_H)]),
                    RAP_(1030, [(0, "dan_l")], mood="smirk", talk_voice="R", some=13.3,
                         mov=balanca(1030, 2150, RAP_H, 9.8, 22) + [(10.4, _fx(1010), _fy(2150), RAP_H), (16.1, _fx(1010), _fy(2150), RAP_H)]),
                    dict(desenho="mao_close", x=860, y=1790, esc=0.8, ang=-4, d25=1.0, de=8.55, some=9.7, segura=True, aperta="w:sétima+0.1", gota=False)]),
    # 5 — o chapéu: ela puxa e fica com ele na mão; ele a encara (olhos pretos); abaixa e mostra o buraco que respira; a mesma cabeça vira Boto
    #     em etapas; corpo inteiro, ele corre pro rio, grita, pula e mergulha; a água se abre e uma nadadeira rosa sobe e some
    5: dict(bg="rio", tensao=1.0, foco=[(0, 0.4), (1.3, 0.6), (4.2, 1.0), (7.6, 0.2)],
            cam25=[(0, 790, 1560, 1.7, 0.0), (1.4, 800, 1560, 1.78, 0.05),
                   (1.45, 800, 1560, 1.8, 0.0), (4.2, 820, 1530, 1.92, 0.05),
                   (4.25, 970, 1380, 2.2, 0.0), (6.45, 970, 1400, 2.4, 0.05),
                   (6.5, 960, 1410, 2.5, 0.0), (7.2, 930, 1420, 2.6, 0.05),
                   (7.25, 720, 1560, 1.05, 0.0), ("end", 740, 1540, 1.12, 0.06)],
            fx=dict(shake=(8.7, 9.1)),
            actors=[dict(desenho="agua", d25=2.25),
                    # 0–0.55: ela puxa a aba (mesmo plano, mesma câmera); 0.55: o chapéu voa pra mão dela (o busto dele fica sem chapéu, a mesma cabeça até a revelação)
                    GENTE(MARINA, 540, 2150, MAR_H, [(0, "dan_r"), (0.15, "alcanca"), (1.2, "mostra_chapeu")], mood="determined", look=0.9, prop="chapeu", prop_from=1.2,
                          moods=[(1.45, "scared"), (4.2, "terrified")], noblink=True),
                    GENTE(RAPAZ, 980, 2150, RAP_H, [(0, "dan_l")], mood="smirk", some=0.55),
                    dict(desenho="chapeu_voa", de=0.55, ate=1.25, p0=(980, 1390), p1=(760, 1500), arco=170, r=128, d25=1.0),
                    # 0.55–7.25: o busto dele: olhos pequenos e escuros, abaixa a cabeça (o buraco no ALTO da cabeça respira), vira Boto em etapas
                    dict(desenho="rapaz_busto", x=980, y=1455, R=170, de=0.55, some=7.25, d25=1.0,
                         bow=[(0, 0.0), (4.25, 0.0), (5.5, 1.0), (6.4, 1.0), (6.9, 0.0)],
                         boca=[(0, 0.0), (6.7, 0.0), (7.0, 0.9)],
                         m=[(0, 0.0), (6.3, 0.0), (6.7, 0.34), (7.0, 0.7), (7.22, 1.0)]),
                    dict(desenho="gotas_mao", x=540, y=2150, h=MAR_H, pose="mostra_chapeu", chao=2150, d25=1.0, de=1.45, dx=130, dy=90),
                    # 7.25–: o rapaz (de costas, mesmo terno) corre pra beira da água...
                    GENTE(RAPAZ_SEM, 980, 2150, RAP_H, [(0, "run")], costas=True, mood="calm", de=7.25, some=8.2, passos=(7.25, 8.2),
                          mov=[(7.25, _fx(980), _fy(2150), RAP_H), (8.2, _fx(1040), _fy(1900), 700)]),
                    # ... e salta: o Boto de corpo inteiro (rosa mosqueado, focinho longo, dentes) grita no alto do arco e mergulha de focinho; sobe a nadadeira
                    dict(desenho="boto_corpo", de=8.2, dive=8.72, p0=(1040, 1570), p1=(1215, 1700), apex=380, L=740, grito=(8.4, 8.62), d25=1.0),
                    dict(desenho="nadadeira", x=1215, y=1700, de=8.72, d25=1.0)]),
    # 6 — o quarto, 3h da manhã: a rede, o chapéu pingando, a tia pede silêncio, o fio d'água e a sombra de aba sob a porta, três batidas molhadas
    6: dict(bg="quarto", tensao=0.9, cta_short="w:devolvo", cta_txt=("DEVOLVE", "O CHAPÉU?"), cta_y=170,
            foco=[(0, 0.6), (2.0, 0.2), (3.5, 0.2), (7.4, 0.5), (9.5, 0.3)],
            cam25=[(0, 680, 1500, 1.1, 0.0), (2.0, 680, 1480, 1.25, 0.08), (2.01, 171, 384, 1.6, 0.0), (3.4, 171, 384, 1.9, 0.06),
                   (3.41, 1050, 1900, 1.0, 0.0), (5.2, 1050, 1960, 1.1, 0.05), (5.21, 1100, 1500, 1.5, 0.0), (7.3, 1100, 1560, 1.6, 0.05),
                   (7.31, 660, 1560, 1.3, 0.0), (8.2, 660, 1580, 1.4, 0.04), (8.25, 650, 1420, 1.25, 0.0), ("end", 650, 1430, 1.4, 0.0)],
            fx=dict(shake=("w:Três+0.3", "w:Três+0.9")),
            actors=[dict(layer="qu25_rede_t"),
                    dict(desenho="porta", d25=1.5, batidas=["w:Três+0.35", "w:Três+0.63", "w:Três+0.91"], sombra=3.9, agua=4.4),
                    GENTE(MARINA_CASA, C.QU_REDE[0], C.QU_REDE[1] + 0.255 * 830, 830, [(0, "sit")], mood="scared", look=0.0, noblink=True, prop="chapeu",
                          corte_y=1830, some=3.4),
                    GENTE(MARINA_CASA, C.QU_REDE[0], C.QU_REDE[1] + 0.255 * 830, 830, [(0, "sit")], mood="scared", look=0.0, noblink=True, prop="chapeu",
                          corte_y=1830, de=3.4, moods=[(8.2, "terrified")], looks=[(7.3, 0.0), (10.0, 0.9)]),
                    dict(layer="qu25_rede_f"),
                    dict(desenho="gotas", d25=1.0, x=700, y=1990, chao=2060),
                    GENTE(ROSA, 880, 2120, ROS_H, [(0, "shh")], mood="worried", look=0.9, noblink=True, prop="dedo")]),
}
