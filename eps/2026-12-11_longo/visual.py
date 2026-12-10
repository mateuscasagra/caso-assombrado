# -*- coding: utf-8 -*-
"""IMAGEM do longo "O Assobiador" (quem escreve: o agente animador).

VISUAL = {cena: dict(bg=..., cam25=[(deixa, cx, cy, zoom, avanço), ...], foco=..., actors=[...], tensao=..., fx=...)}
Cenários (cenas.py): quarto, pais, sala (planos de 2688x1296, chão plano). Insertos (painéis de 2304x1296 que cobrem o cenário por
um tempo, d_painel): jan_sala, jan_cozinha, jan_banheiro, cozinha_rel, sala_manha, rua_dia, rua_tarde. Cortes secos = dois
keyframes de câmera separados por 0,01 s. Objetos animados (desenhos): d_lona (persiana de lona com sombra e luz do poste), d_digital,
d_ponteiros, d_porta_q, d_porta_frente, d_nome_vidro, d_pasta, d_travesseiro, d_sangue, d_chaveiro_mesa, d_poeira2 ...
A COISA NUNCA É VISTA: só a sombra alta e fina na lona (já presente desde o primeiro quadro da cena em que age), a fresta sob a porta e o assobio.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from motor import *  # noqa: F401,F403  (ACT, cue, ease, DESENHOS, CURTO, font...)
from motor import _fx, _fy, ator_pos

import cenas as C
from cast import CAIQUE, DUDA, MAE, MAE_C, MAE_N, MAE_T, MENINA, NOLA, PAI, PAI_C, PAI_N
from materiais import Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, pintar, sombra, textura, vinheta

import os

BG_DIR = C.OUT
_cache2 = {}
FX = _fx
FY = _fy


def _png(nome, modo="RGBA"):
    k = (nome, modo)
    if k not in _cache2:
        _cache2[k] = Image.open(os.path.join(BG_DIR, nome + ".png")).convert(modo)
    return _cache2[k]


def _interp(sh, ks, t, suave=True):
    """valor no tempo t de [(deixa, v), ...]"""
    pts = [(cue(sh, c), v) for c, v in ks]
    if t <= pts[0][0]:
        return pts[0][1]
    for (ta, va), (tb, vb) in zip(pts, pts[1:]):
        if t <= tb:
            u = (t - ta) / max(tb - ta, 1e-6)
            return va + (vb - va) * (ease(u) if suave else u)
    return pts[-1][1]


# ------------------------------------------------------------------ inserto: painel que cobre o cenário
def d_painel(w, sh, a, t):
    im = _png(a["img"])
    w.alpha_composite(im)


# ------------------------------------------------------------------ a persiana de lona
def _pano(bw, bh, seed):
    k = ("pano", bw, bh, seed)
    if k not in _cache2:
        tl = Tela(bw, bh, (96, 112, 94))
        pintar(tl, mask_rect(bw, bh, (0, 0, bw, bh)), (108, 124, 102), cor2=(84, 100, 84), tex="tecido", seed=seed, escala=1.4, grad=(1.08, 0.9), ao=0.0,
               contorno=0, var=0.2, gasto=0.4)
        a_ = tl.a
        xs = np.arange(bw, dtype=np.float32)[None, :, None]
        a_ *= 1 + 0.08 * np.sin(xs / 9.0) + 0.05 * np.sin(xs / 3.1)                     # pregas verticais
        for xx in range(30, bw - 10, 56):
            a_[:, xx:xx + 5] *= 0.82
        _cache2[k] = a_
    return _cache2[k]


def _sombra_fina(bw, bh, xf, drop, esc=1.0, andar=0.0, vira=0.0):
    """a silhueta da coisa na lona: muito alta e fina (uns dois metros e meio), cabeça inclinada; drop 0..1 = abaixa a cabeça até a altura de uma criança"""
    s = bh / 560.0
    im = Image.new("L", (bw, bh), 0)
    d = ImageDraw.Draw(im)
    cx = xf * bw
    top = bh * 0.03 + (1 - esc) * bh * 0.3
    sw = math.sin(andar * 6.0) * 5 * s
    sh_y = top + 150 * s + drop * 70 * s                    # ombros (encurvam quando a cabeça desce)
    hx = cx + (14 + 50 * drop) * s
    hy = top + 40 * s + drop * (bh * 0.80)                  # cabeça (desce quando inclina)
    d.line((cx, sh_y, cx + 10 * s * drop, (sh_y + hy) / 2 + 10 * s, hx, hy + 18 * s), fill=255, width=int(16 * s))     # pescoço
    d.ellipse((hx - (21 + 14 * vira) * s, hy - 28 * s, hx + (21 + 14 * vira) * s, hy + 30 * s), fill=255)                                           # cabeça comprida
    d.polygon([(cx - 42 * s, sh_y + 6 * s), (cx + 42 * s, sh_y + 6 * s), (cx + 24 * s, sh_y + 190 * s), (cx - 24 * s, sh_y + 190 * s)], fill=255)   # tronco
    d.line((cx - 40 * s, sh_y + 8 * s, cx - 52 * s, sh_y + 130 * s + sw, cx - 44 * s, sh_y + 270 * s), fill=255, width=int(10 * s), joint="curve")    # braços longos
    d.line((cx + 40 * s, sh_y + 8 * s, cx + 54 * s, sh_y + 130 * s - sw, cx + 46 * s, sh_y + 270 * s), fill=255, width=int(10 * s), joint="curve")
    d.line((cx - 12 * s, sh_y + 180 * s, cx - 20 * s + sw, sh_y + 330 * s, cx - 14 * s, bh + 80), fill=255, width=int(15 * s))                      # pernas
    d.line((cx + 12 * s, sh_y + 180 * s, cx + 20 * s - sw, sh_y + 330 * s, cx + 14 * s, bh + 80), fill=255, width=int(15 * s))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(3 * s)), np.float32) / 255


def d_lona(w, sh, a, t):
    """persiana de lona de uma janela: luz do poste por trás (luz 0..1), sombra alta e fina presente (sombra = [(deixa, xf, drop, esc)]),
    nivel 0 = fechada .. 1 = recolhida (então o vidro fica embaçado, com o clarão laranja do poste), tremor = [(t0, t1, amp)], cad = cadeadinho"""
    x0, y0, x1, y1 = a["box"]
    bw, bh = x1 - x0, y1 - y0
    niv = _interp(sh, a.get("nivel", [(0, 0.0)]), t)
    lk = _interp(sh, a.get("luz", [(0, 0.7)]), t)
    dx = dy = 0.0
    for t0, t1, amp in a.get("tremor", []):
        if cue(sh, t0) <= t < cue(sh, t1):
            dx, dy = math.sin(t * 83) * amp, math.sin(t * 61) * amp * 0.6
    # vidro embaçado + clarão do poste (aparece quando a lona sobe)
    gl = min(1.0, niv * 1.6)
    if gl > 0.01:
        g = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        r2 = ((xx - bw * 0.78) / (bw * 0.9)) ** 2 + ((yy - bh * 0.35) / (bh * 0.9)) ** 2
        glow = np.exp(-r2 * 1.4)
        rgb = np.zeros((bh, bw, 4), np.uint8)
        rgb[..., 0] = 255
        rgb[..., 1] = (150 + 70 * glow).astype(np.uint8)
        rgb[..., 2] = (60 + 110 * glow).astype(np.uint8)
        rgb[..., 3] = np.clip((170 + 70 * glow) * gl * (0.92 + 0.08 * math.sin(t * 3)), 0, 245).astype(np.uint8)
        w.alpha_composite(Image.fromarray(rgb, "RGBA"), (x0, y0))
    ytop = y0 + 22 + 30 * niv
    ybot = y0 + bh * (1 - niv)
    if ybot > ytop + 2:
        pano = _pano(bw, bh, a.get("seed", 7))
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        g = np.exp(-(((xx - bw * 0.5) / (bw * 0.75)) ** 2 + ((yy - bh * 0.42) / (bh * 0.85)) ** 2))
        fl = 1 + 0.03 * math.sin(t * 2.3) + 0.02 * math.sin(t * 7.1)
        lum = (0.2 + 0.95 * lk * g * fl)[..., None]
        out = pano * lum * np.array([1.25, 1.0, 0.72], np.float32) + np.array([255, 150, 50], np.float32) * (lk * 0.3 * g * fl)[..., None]
        sk = a.get("sombra")
        if sk:
            xf = _interp(sh, [(k[0], k[1]) for k in sk], t)
            drop = _interp(sh, [(k[0], k[2]) for k in sk], t)
            esc = _interp(sh, [(k[0], k[3]) for k in sk], t)
            vira = _interp(sh, [(k[0], k[4] if len(k) > 4 else 0.0) for k in sk], t)
            m = _sombra_fina(bw, bh, xf, drop, esc, andar=t, vira=vira)
            out = out * (1 - 0.86 * m[..., None]) + np.array([20, 10, 6], np.float32) * (0.86 * m[..., None])
        out = np.clip(out, 0, 255).astype(np.uint8)
        vis = int(ybot - ytop)
        crop = out[bh - vis:bh]
        rgba = np.dstack([crop, np.full((vis, bw), 255, np.uint8)])
        w.alpha_composite(Image.fromarray(rgba, "RGBA"), (int(x0 + dx), int(ytop + dy)))
        d = ImageDraw.Draw(w)
        d.rectangle((x0 + dx, ybot - 24 + dy, x1 + dx, ybot + dy), fill=(58, 68, 56, 255), outline=(22, 16, 14, 255))
        # trava e cadeadinho (pendurado no gancho; solto e balançando depois de aberto)
        cxm = (x0 + x1) / 2 + dx
        cyb = ybot - 10 + dy
        d.rounded_rectangle((cxm - 50, cyb - 16, cxm + 50, cyb + 16), 6, fill=(140, 142, 148, 255), outline=(22, 16, 14, 255), width=2)
        d.ellipse((cxm - 8, cyb + 12, cxm + 8, cyb + 28), fill=(120, 122, 128, 255), outline=(22, 16, 14, 255))
        estado = "fechado"
        t_ab = None
        for c, e in a.get("cad", []):
            if t >= cue(sh, c):
                estado, t_ab = e, cue(sh, c)
        if estado == "fechado":
            d.rounded_rectangle((cxm - 21, cyb + 24, cxm + 21, cyb + 66), 6, fill=(206, 164, 70, 255), outline=(22, 16, 14, 255), width=2)
            d.arc((cxm - 14, cyb + 4, cxm + 14, cyb + 42), 180, 360, fill=(190, 192, 198, 255), width=7)
            d.ellipse((cxm - 4, cyb + 38, cxm + 4, cyb + 50), fill=(40, 30, 20, 255))
        else:
            u = t - t_ab
            ang = math.radians(26 * math.exp(-u * 0.45) * math.sin(u * 5.2))
            px_, py_ = cxm, cyb + 20                                          # o cadeado pende do gancho e balança
            bx_, by_ = px_ + math.sin(ang) * 40, py_ + math.cos(ang) * 40
            d.line((px_, py_, bx_, by_), fill=(190, 192, 198, 255), width=6)
            d.rounded_rectangle((bx_ - 21, by_ - 4, bx_ + 21, by_ + 38), 6, fill=(206, 164, 70, 255), outline=(22, 16, 14, 255), width=2)
            d.arc((bx_ + 8, by_ - 26, bx_ + 36, by_ + 6), 200, 20, fill=(190, 192, 198, 255), width=6)                   # haste aberta
    # rolo no alto e cordão
    d = ImageDraw.Draw(w)
    d.rounded_rectangle((x0 - 14 + dx, y0 - 34 + dy, x1 + 14 + dx, y0 + 22 + 30 * niv + dy), 18, fill=(88, 100, 86, 255), outline=(22, 16, 14, 255), width=3)
    d.line((x0 + 20 + dx, y0 - 14 + dy, x1 - 20 + dx, y0 - 14 + dy), fill=(120, 134, 112, 255), width=4)
    cord = a.get("cordao", True)
    if cord:
        cy_ = a.get("cord_y", y1 - 150) - niv * 380
        d.line((x1 + 18, y0 - 10, x1 + 18, max(y0, cy_)), fill=(200, 196, 180, 255), width=4)
        d.ellipse((x1 + 8, max(y0, cy_) - 4, x1 + 28, max(y0, cy_) + 22), fill=(200, 196, 180, 255), outline=(22, 16, 14, 255))
    lz = a.get("luz_chao")                                                              # o clarão do poste invadindo a sala
    if lz and niv > 0.02:
        lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.polygon([(x0 + 30, y1), (x1 - 30, y1), (x1 + 330, C.SA_PISO + 330), (x0 - 330, C.SA_PISO + 330)], fill=(255, 170, 80, int(70 * min(1, niv * 1.5))))
        w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(22)))


# ------------------------------------------------------------------ relógios
def d_digital(w, sh, a, t):
    x0, y0, x1, y1 = a["box"]
    txt = a["texto"][0][1]
    for c, s_ in a["texto"]:
        if t >= cue(sh, c):
            txt = s_
    if int(t) % 2 == 1:
        txt = txt.replace(":", " ")
    f = font("Bold", (y1 - y0) * 1.0)
    glow = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(((x0 + x1) / 2, (y0 + y1) / 2), txt, font=f, fill=(255, 40, 30, 255), anchor="mm")
    w.alpha_composite(glow.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(w).text(((x0 + x1) / 2, (y0 + y1) / 2), txt, font=f, fill=(255, 70, 56, 255), anchor="mm")


def d_ponteiros(w, sh, a, t):
    cx, cy, r = a["pos"]
    hh, mm = a["hora"][0][1]
    for c, v in a["hora"]:
        if t >= cue(sh, c):
            hh, mm = v
    mm_f = mm + (math.sin(t * 2) * 0.05 if a.get("treme") else 0)
    d = ImageDraw.Draw(w)
    ah = math.radians((hh % 12 + mm_f / 60) * 30)
    am = math.radians(mm_f * 6)
    d.line((cx, cy, cx + math.sin(ah) * r * 0.5, cy - math.cos(ah) * r * 0.5), fill=(30, 24, 22, 255), width=int(r * 0.07))
    d.line((cx, cy, cx + math.sin(am) * r * 0.78, cy - math.cos(am) * r * 0.78), fill=(30, 24, 22, 255), width=int(r * 0.045))
    d.ellipse((cx - r * 0.06, cy - r * 0.06, cx + r * 0.06, cy + r * 0.06), fill=(30, 24, 22, 255))


# ------------------------------------------------------------------ portas
def d_porta_q(w, sh, a, t):
    """porta do quarto da Duda abrindo (progresso 0..1) pro corredor escuro com os porta-retratos e o abajur da mesinha"""
    v = _interp(sh, a["abre"], t)
    if v < 0.01:
        return
    x0, y0, x1, y1 = C.Q_PORTA
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((x0, y0, x1, y1), fill=(10, 12, 20, 255))
    for k in range(10):                                                                 # parede do corredor: gradiente e papel de parede
        d.rectangle((x0, y0 + k * (y1 - y0) / 10, x1, y0 + (k + 1) * (y1 - y0) / 10), fill=(20 + k * 2, 24 + k * 2, 36 + k * 2, 255))
    d.rectangle((x0 + 40, 640, x1 - 30, 880), fill=(40, 34, 40, 255), outline=(16, 12, 12, 255), width=3)                 # mesinha
    d.polygon([(x0 + 80, 590), (x0 + 130, 590), (x0 + 142, 640), (x0 + 68, 640)], fill=(236, 196, 140, 255))            # abajur
    for fx_, fy_, fw, fh in ((x0 + 40, 340, 50, 64), (x0 + 110, 380, 44, 54), (x0 + 150, 330, 40, 52)):
        d.rectangle((fx_, fy_, fx_ + fw, fy_ + fh), fill=(90, 70, 52, 255), outline=(16, 12, 12, 255), width=3)
        d.rectangle((fx_ + 6, fy_ + 6, fx_ + fw - 6, fy_ + fh - 6), fill=(110, 120, 130, 255))
    gl = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((x0 + 20, 540, x0 + 190, 700), fill=(255, 180, 100, 120))
    lay.alpha_composite(gl.filter(ImageFilter.GaussianBlur(30)))
    m = Image.new("L", w.size, 0)
    ImageDraw.Draw(m).rectangle((x0, y0, x1, y1), fill=255)
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
    w.alpha_composite(lay)
    ang = v * math.radians(72)
    wid = (x1 - x0) * math.cos(ang)
    sq = 0.1 * math.sin(ang)
    d = ImageDraw.Draw(w)
    d.polygon([(x0, y0), (x0 + wid, y0 + (y1 - y0) * sq), (x0 + wid, y1 - (y1 - y0) * sq * 0.5), (x0, y1)], fill=(150, 112, 82, 255), outline=(22, 16, 14, 255))
    d.polygon([(x0 + 10, y0 + 40), (x0 + wid - 8, y0 + 40 + (y1 - y0) * sq), (x0 + wid - 8, y0 + 300), (x0 + 10, y0 + 300)], fill=(128, 94, 68, 255))


def d_porta_frente(w, sh, a, t):
    """porta da frente: treme com as batidas (tremor), luz do poste pela fresta e, nela, a sombra dos pés da coisa (pes = [(deixa, xf, forca)])"""
    x0, y0, x1, y1 = C.SA_PORTA
    dx = dy = 0.0
    for t0, t1, amp in a.get("tremor", []):
        if cue(sh, t0) <= t < cue(sh, t1):
            dx, dy = math.sin(t * 90) * amp, math.sin(t * 77) * amp * 0.4
    if dx or dy:
        bgim = _png("sala25_fundo", "RGBA")
        crop = bgim.crop((x0, y0, x1, y1))
        w.alpha_composite(crop, (int(x0 + dx), int(y0 + dy)))
    pes = a.get("pes")
    if pes:
        xf = _interp(sh, [(k[0], k[1]) for k in pes], t)
        fo = _interp(sh, [(k[0], k[2]) for k in pes], t)
        lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        yb = y1 - 2
        cx = x0 + 10 + xf * (x1 - x0 - 20)
        d.polygon([(x0 + 4, yb + 6), (x1 - 4, yb + 6), (x1 + 60, yb + 190), (x0 - 60, yb + 190)], fill=(255, 170, 80, int(60 * fo)))     # luz do poste no chão
        d.rectangle((cx - 40, yb - 8, cx - 26, yb + 8), fill=(10, 6, 4, int(255 * min(1, fo * 3))))                                           # dois pés finos
        d.rectangle((cx + 26, yb - 8, cx + 40, yb + 8), fill=(10, 6, 4, int(255 * min(1, fo * 3))))
        d.polygon([(cx - 40, yb + 6), (cx - 26, yb + 6), (cx - 20, yb + 190), (cx - 50, yb + 190)], fill=(12, 8, 6, int(130 * fo)))          # sombra longa projetada
        d.polygon([(cx + 26, yb + 6), (cx + 40, yb + 6), (cx + 50, yb + 190), (cx + 20, yb + 190)], fill=(12, 8, 6, int(130 * fo)))
        w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))


# ------------------------------------------------------------------ objetos presos aos atores
def _obj(chave, w, h, pinta):
    """sprite RGBA (w x h) pintado com os materiais: pinta(tela) devolve a máscara do objeto"""
    if chave not in _cache2:
        tl = Tela(w, h, (0, 0, 0))
        m = pinta(tl)
        im = Image.fromarray(np.clip(tl.a, 0, 255).astype(np.uint8)).convert("RGBA")
        im.putalpha(m)
        _cache2[chave] = im
    return _cache2[chave]


def _travesseiro_img(wp, hp):
    def pinta(tl):
        W_, H_ = tl.W, tl.H
        m = mask_rect(W_, H_, (8, 8, W_ - 8, H_ - 8), int(hp * 0.42))
        pintar(tl, m, (226, 216, 222), cor2=(176, 168, 190), tex="tecido", seed=5, escala=1.3, grad=(1.12, 0.8), ao=0.55, contorno=3, var=0.2, gasto=0.3)
        linhas(tl, lambda d: ([d.arc((8 + k * 8, 8 + k * 6, 60 + k * 30, 70 + k * 12), 180 + k * 15, 300, fill=(120, 108, 136, 120), width=2) for k in range(3)]
                              + [d.arc((W_ - 70 - k * 30, H_ - 80 + k * 6, W_ - 8 - k * 8, H_ - 8 - k * 6), 0, 120, fill=(120, 108, 136, 120), width=2) for k in range(3)]
                              + [d.line((W_ * 0.12, H_ * 0.5, W_ * 0.88, H_ * 0.5), fill=(150, 140, 164, 100), width=2),
                                 d.ellipse((W_ * 0.44, H_ * 0.3, W_ * 0.56, H_ * 0.42), outline=(184, 130, 150, 160), width=3)]))
        return m
    return _obj(("trav", wp, hp), wp, hp, pinta)


def d_travesseiro(w, sh, a, t):
    """travesseiro abraçado (tecido, dobras, costura): acompanha o peito do ator a['ator']; as mãozinhas dela seguram por cima"""
    fx, fy, h = ator_pos(sh, sh["actors"][a["ator"]], t)
    cx, cy = fx + a.get("dx", 0), fy - h * 0.46
    wp, hp = int(h * 0.44), int(h * 0.24)
    im = _travesseiro_img(wp, hp)
    w.alpha_composite(im, (int(cx - wp / 2), int(cy - hp * 0.5 + math.sin(t * 2.2) * 1.5)))
    d = ImageDraw.Draw(w)
    sk = a.get("pele", (196, 142, 106))
    for sg in (-1, 1):                                                                  # as duas mãos agarradas na borda de cima
        hx, hy = cx + sg * wp * 0.36, cy - hp * 0.42
        d.line((hx + sg * wp * 0.1, hy + hp * 0.55, hx, hy), fill=(22, 16, 14, 255), width=max(3, int(h * 0.014)))
        d.ellipse((hx - h * 0.026, hy - h * 0.026, hx + h * 0.026, hy + h * 0.026), fill=sk + (255,), outline=(22, 16, 14, 255), width=2)


def d_sangue(w, sh, a, t):
    """fio de sangue no queixo (lábio mordido) do ator a['ator']"""
    if a.get("de") is not None and t < cue(sh, a["de"]):
        return
    fx, fy, h = ator_pos(sh, sh["actors"][a["ator"]], t)
    cy = fy - h * 0.79
    r = h * 0.2
    d = ImageDraw.Draw(w)
    x = fx + r * 0.12
    d.line((x, cy + r * 0.52, x + r * 0.04, cy + r * 1.05), fill=(150, 10, 16, 255), width=max(3, int(r * 0.07)))
    d.ellipse((x - r * 0.04, cy + r * 0.44, x + r * 0.1, cy + r * 0.56), fill=(170, 12, 20, 255))


def d_chaveiro_mesa(w, sh, a, t):
    """o chaveiro do pai, aberto e esquecido na mesinha de centro, brilhando com a luz do poste"""
    x, y = a["pos"]
    d = ImageDraw.Draw(w)
    d.ellipse((x - 26, y - 22, x + 26, y + 10), outline=(190, 192, 200, 255), width=5)
    for k, ang in enumerate((-70, -40, -15, 25, 50, 75)):
        ra = math.radians(ang)
        ex, ey = x + math.sin(ra) * 62, y + 6 + math.cos(ra) * 14 + abs(math.sin(ra)) * 4
        d.line((x + math.sin(ra) * 24, y - 6, ex, ey), fill=(170, 172, 180, 255), width=7)
        d.ellipse((ex - 9, ey - 8, ex + 9, ey + 8), fill=(190, 150, 70, 255) if k == 1 else (170, 172, 180, 255), outline=(22, 16, 14, 255), width=2)
    gl = 0.5 + 0.5 * math.sin(t * 2.2)
    g = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((x - 60, y - 40, x + 60, y + 30), fill=(255, 190, 100, int(70 + 60 * gl)))
    w.alpha_composite(g.filter(ImageFilter.GaussianBlur(18)))


def d_ring(w, sh, a, t):
    """telefone da sala tocando: ondinhas e tremida do aparelho"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if not (t0 <= t < t1):
        return
    x, y = a["pos"]
    d = ImageDraw.Draw(w)
    for k in range(3):
        u = ((t - t0) * 2.4 + k / 3) % 1
        r = 30 + u * 60
        d.arc((x - r, y - r, x + r, y + r), 200, 340, fill=(255, 240, 200, int(220 * (1 - u))), width=4)
        d.arc((x - r, y - r, x + r, y + r), 20, 160, fill=(255, 240, 200, int(220 * (1 - u))), width=4)


def d_poeira2(w, sh, a, t):
    """poeira caindo do teto quando a casa treme"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if not (t0 <= t < t1 + 1.5):
        return
    rng = np.random.default_rng(5)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(110):
        x = rng.uniform(a["x"][0], a["x"][1])
        v = rng.uniform(60, 160)
        ph = rng.uniform(0, 5)
        y = 70 + ((t - t0) * v + ph * 80) % 900
        al = int(220 * (1 - min(1, max(0, t - t1) / 1.5)))
        d.ellipse((x, y, x + rng.uniform(6, 15), y + rng.uniform(6, 15)), fill=(226, 216, 200, al))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))


def d_dedo_boca(w, sh, a, t):
    """a mão do ator a['ator'] sai de baixo do cobertor e o indicador sobe até a boca (shh): sobe em 'sobe' s depois de 'de'; some em 'some'"""
    t0 = cue(sh, a["de"])
    t1 = cue(sh, a["some"]) if a.get("some") is not None else 1e9
    if not (t0 <= t < t1 + 0.4):
        return
    k = ease((t - t0) / a.get("sobe", 1.2))
    if t >= t1:
        k *= 1 - ease((t - t1) / 0.4)
    fx, fy, h = ator_pos(sh, sh["actors"][a["ator"]], t)
    r = h * 0.2
    cy = fy - h * 0.79
    mx, my = fx + r * 0.1, cy + r * 0.62                                 # a boca
    off = 1 - k
    bx, by = mx + r * 0.7 * off, my + r * 1.9 * off + math.sin(t * 2.3) * 1.2
    sk, ln = a.get("pele", (176, 124, 90)), (22, 16, 14)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lw = max(3, int(r * 0.035))
    # antebraço (manga do pijama) saindo de baixo do cobertor, na diagonal
    ax, ay = mx + r * 1.5, my + r * 3.1
    nx, ny = (ay - by), -(ax - bx)
    nn = math.hypot(nx, ny) or 1
    nx, ny = nx / nn * r * 0.2, ny / nn * r * 0.2
    d.polygon([(bx - nx, by + r * 0.6 - ny), (bx + nx, by + r * 0.6 + ny), (ax + nx * 1.3, ay + ny * 1.3), (ax - nx * 1.3, ay - ny * 1.3)], fill=(70, 66, 104, 255), outline=ln)
    # punho fechado + polegar + indicador esticado até a boca
    d.ellipse((bx - r * 0.3, by + r * 0.34, bx + r * 0.3, by + r * 0.9), fill=sk + (255,), outline=ln, width=lw)
    d.ellipse((bx + r * 0.16, by + r * 0.42, bx + r * 0.42, by + r * 0.64), fill=sk + (255,), outline=ln, width=lw)             # polegar
    for q in range(3):                                                                                                         # dedos dobrados
        d.line((bx - r * 0.24 + q * r * 0.12, by + r * 0.5, bx - r * 0.24 + q * r * 0.12, by + r * 0.64), fill=ln, width=max(2, lw - 1))
    d.rounded_rectangle((bx - r * 0.085, by - r * 0.3, bx + r * 0.085, by + r * 0.6), int(r * 0.085), fill=sk + (255,), outline=ln, width=lw)    # indicador
    d.line((bx - r * 0.07, by - r * 0.1, bx + r * 0.07, by - r * 0.1), fill=(120, 80, 56, 255), width=2)
    w.alpha_composite(lay)


# ------------------------------------------------------------------ o orvalho no vidro e as letras (CAÍQUE, DU, DUDA)
def _letras_mask(txt, tam, tilt, seed):
    k = ("letras", txt, tam, tilt, seed)
    if k not in _cache2:
        rng = np.random.default_rng(seed)
        f = font("SemiBold", tam)
        larg = int(tam * 0.85 * len(txt)) + 60
        im = Image.new("L", (larg, int(tam * 1.8)), 0)
        x = 30
        boxes = []
        for ch in txt:
            ci = Image.new("L", (int(tam * 1.3), int(tam * 1.8)), 0)
            ImageDraw.Draw(ci).text((int(tam * 0.65), int(tam * 0.9)), ch, font=f, fill=255, anchor="mm")
            ci = ci.rotate(rng.uniform(-tilt, tilt), resample=Image.BILINEAR, center=(ci.width // 2, ci.height // 2))
            adv = int(f.getlength(ch) + tam * 0.1)
            im.paste(ci, (x - int(tam * 0.65) + adv // 2, int(rng.uniform(-0.06, 0.06) * tam)), ci)
            boxes.append((x - 4, x + adv + 4))
            x += adv
        _cache2[k] = (im, boxes)
    return _cache2[k]


def d_nome_vidro(w, sh, a, t):
    """o vidro da janela da frente na manhã, embaçado de orvalho; letras feitas com o dedo POR FORA, formando-se sozinhas.
    letras=[dict(txt, t0, t1, cx, cy, tam)] (cada letra aparece da esquerda pra direita); limpa=(t0, t1): a manga apaga tudo;
    fog=[(deixa, 0..1)]; respira=(cx, cy): o bafo dela embaçando em volta"""
    x0, y0, x1, y1 = a["box"]
    bw, bh = x1 - x0, y1 - y0
    fog = _interp(sh, a.get("fog", [(0, 0.5)]), t)
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    ruido = textura("reboco", bh, bw, 5, 0.5)
    alfa = fog * (150 + 60 * (ruido - 0.9) * 4) * np.ones((bh, bw), np.float32)
    rng = np.random.default_rng(11)
    for _ in range(70):                                                         # gotas grandes de orvalho
        gx, gy, gr = rng.uniform(0, bw), rng.uniform(0, bh), rng.uniform(2, 6)
        alfa += fog * 70 * np.exp(-(((xx - gx) / gr) ** 2 + ((yy - gy) / (gr * 1.5)) ** 2))
    cl = a.get("limpa")
    if cl:                                                                      # manga: varre da esquerda pra direita e deixa o vidro limpo
        u = min(max((t - cue(sh, cl[0])) / (cue(sh, cl[1]) - cue(sh, cl[0])), 0), 1)
        sweep = -80 + u * (bw + 160)
        if u <= 0:
            f_ = 1.0
        elif u >= 1:
            f_ = 0.12 + 0.88 * ease((t - cue(sh, cl[1]) - 0.5) / 7.0)                  # o orvalho volta devagar
        else:
            f_ = np.clip((xx - sweep) / 60 + 0.1 * np.sin(yy / 40.0), 0, 1) * 0.88 + 0.12
        alfa = alfa * f_
    if a.get("respira") and t >= cue(sh, a.get("respira_de", 0)):
        rx, ry = a["respira"][0] - x0, a["respira"][1] - y0
        pul = 0.5 + 0.5 * math.sin(t * 2.4)
        alfa += 70 * pul * np.exp(-(((xx - rx) / 150) ** 2 + ((yy - ry) / 90) ** 2))
    marca = np.zeros((bh, bw), np.float32)
    gotas = np.zeros((bh, bw), np.float32)
    for e in a.get("letras", []):
        t0, t1 = cue(sh, e["t0"]), cue(sh, e["t1"])
        if t < t0:
            continue
        fim = cue(sh, e["some"]) if e.get("some") is not None else None
        if fim is not None and t >= fim + 0.8:
            continue
        fo = 1.0 if fim is None or t < fim else 1 - (t - fim) / 0.8
        mk, boxes = _letras_mask(e["txt"], e["tam"], e.get("tilt", 7), e.get("seed", 3))
        ox, oy = int(e["cx"] - x0 - mk.width / 2), int(e["cy"] - y0 - mk.height / 2)
        arr = np.asarray(mk, np.float32) / 255
        p = min(max((t - t0) / max(t1 - t0, 0.01), 0), 1)
        n = len(boxes)
        tl = e.get("t_letras")
        prog = np.zeros(arr.shape[1], np.float32)
        for i, (bx0, bx1) in enumerate(boxes):
            pi = min(max(p * n - i, 0), 1)
            prog[max(bx0, 0):min(bx1, arr.shape[1])] = pi
        gate = np.zeros_like(arr)
        for i, (bx0, bx1) in enumerate(boxes):
            if tl:
                pi = min(max((t - cue(sh, tl[i][0])) / (cue(sh, tl[i][1]) - cue(sh, tl[i][0])), 0), 1)
            else:
                pi = min(max(p * n - i, 0), 1)
            cut = int(arr.shape[0] * pi)
            gate[:cut, max(bx0, 0):min(bx1, arr.shape[1])] = 1                  # o traço desce de cima pra baixo, letra por letra
        arr = arr * gate * fo
        sx0, sy0 = max(ox, 0), max(oy, 0)
        sx1, sy1 = min(ox + arr.shape[1], bw), min(oy + arr.shape[0], bh)
        if sx1 > sx0 and sy1 > sy0:
            marca[sy0:sy1, sx0:sx1] = np.maximum(marca[sy0:sy1, sx0:sx1], arr[sy0 - oy:sy1 - oy, sx0 - ox:sx1 - ox])
            if p > 0.02:                                                        # escorridos finos embaixo das letras
                dr = np.random.default_rng(e.get("seed", 3) + 1)
                for i, (bx0, bx1) in enumerate(boxes):
                    gx = int((bx0 + bx1) / 2 + ox + dr.uniform(-8, 8))
                    if 0 <= gx < bw:
                        gy0 = int(oy + arr.shape[0] * 0.78)
                        ln = int(min(1, (t - t0) / 3.0 + 0.2) * dr.uniform(30, 120))
                        gotas[max(gy0, 0):min(gy0 + ln, bh), max(gx - 1, 0):min(gx + 2, bw)] = 1
    alfa = alfa * (1 - 0.92 * np.maximum(marca, gotas * 0.7))
    rgba = np.zeros((bh, bw, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = 214, 224, 232
    rgba[..., 3] = np.clip(alfa, 0, 235).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    rim = Image.fromarray((np.clip(np.asarray(Image.fromarray((marca * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)), np.float32)
                                   - marca * 255, 0, 255)).astype(np.uint8))
    sombra_ = Image.new("RGBA", (bw, bh), (40, 30, 20, 0))
    sombra_.putalpha(rim.point(lambda v: int(v * 0.5)))
    im.alpha_composite(sombra_)
    w.alpha_composite(im, (x0, y0))


# ------------------------------------------------------------------ a pasta do Comitê: recortes e a folha quadriculada
def _manuscrito(txt, tam, cor, fonte="SemiBold", incl=0.22):
    f = font(fonte, tam)
    im = Image.new("L", (int(f.getlength(txt)) + 60, int(tam * 1.6)), 0)
    ImageDraw.Draw(im).text((20, int(tam * 0.2)), txt, font=f, fill=255)
    im = im.transform(im.size, Image.AFFINE, (1, incl, -incl * im.height * 0.5, 0, 1, 0), Image.BILINEAR)
    return im, cor


def _cola_texto(base, xy, txt, tam, cor, k=1.0, fonte="SemiBold", rot=0.0, rev=1.0, brilho=False):
    """escreve um texto 'manuscrito' (inclinado) em base; rev = fração da largura já escrita (0..1, da esquerda pra direita); brilho = tinta fresca"""
    im, _ = _manuscrito(txt, tam, cor, fonte)
    if rev < 1.0:
        m_ = Image.new("L", im.size, 0)
        m_.paste(255, (0, 0, int(im.width * max(rev, 0.001)), im.height))
        im = Image.fromarray(np.minimum(np.asarray(im), np.asarray(m_)))
    if rot:
        im = im.rotate(rot, resample=Image.BILINEAR, expand=True)
    col = Image.new("RGBA", im.size, cor + (255,))
    col.putalpha(im.point(lambda v: int(v * k)))
    if brilho:                                                      # tinta molhada: halo azul e um fio de brilho
        halo = Image.new("RGBA", im.size, (60, 110, 255, 255))
        halo.putalpha(im.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.55 * k)))
        base.alpha_composite(halo, (int(xy[0]), int(xy[1])))
    base.alpha_composite(col, (int(xy[0]), int(xy[1])))
    if brilho:
        hl = Image.new("RGBA", im.size, (190, 215, 255, 255))
        hl.putalpha(im.point(lambda v: int(v * 0.5 * k)))
        base.alpha_composite(hl, (int(xy[0]) - 2, int(xy[1]) - 3))


def _mesa_pasta(w_, h_, folha):
    """a cama sob a luz do abajur com a pasta fina de papel pardo aberta (duas folhas, lombada, elástico); folha=True: sem os recortes"""
    k = ("mesa_pasta", w_, h_)
    if k in _cache2:
        return _cache2[k].copy()
    t = Tela(w_, h_, (50, 38, 62))
    pintar(t, mask_rect(w_, h_, (0, 0, w_, h_)), (92, 72, 118), cor2=(54, 40, 72), tex="tecido", seed=21, escala=1.6, grad=(1.1, 0.8), ao=0, contorno=0, var=0.2)       # colcha
    luz(t, 1850, 120, 900, (255, 190, 110), 0.28, ry=700)                                                                                                                # abajur
    sombra(t, mask_rect(w_, h_, (160, 90, 2150, 1210)), 18, 24, 26, 0.55)
    pintar(t, mask_rect(w_, h_, (170, 100, 1150, 1200), 10), (190, 154, 102), cor2=(160, 124, 80), tex="papel", seed=22, grad=(1.08, 0.86), ao=0.25, contorno=3, var=0.22, gasto=0.5)   # folha esquerda
    pintar(t, mask_rect(w_, h_, (1150, 100, 2140, 1200), 10), (196, 160, 108), cor2=(164, 128, 82), tex="papel", seed=23, grad=(1.1, 0.86), ao=0.25, contorno=3, var=0.22, gasto=0.5)  # folha direita
    def det(d):
        d.rectangle((1138, 100, 1162, 1200), fill=(120, 90, 56, 200))                                                  # lombada
        for q in range(5):                                                                                           # a borda das folhas, fina
            d.line((170 + q * 2, 104 + q, 170 + q * 2, 1196 - q), fill=(140, 106, 66, 190), width=2)
            d.line((2140 - q * 2, 104 + q, 2140 - q * 2, 1196 - q), fill=(140, 106, 66, 190), width=2)
        d.rectangle((1940, 100, 1990, 1200), fill=(52, 30, 30, 235))                                                  # elástico (faixa escura) preso à folha da direita
        d.ellipse((1928, 1170, 2002, 1240), fill=(52, 30, 30, 235))
        d.polygon([(1940, 1200), (1990, 1200), (2010, 1280), (1960, 1296)], fill=(52, 30, 30, 235))                   # a ponta solta do elástico, pendurada
        d.rectangle((1952, 100, 1957, 1200), fill=(96, 64, 60, 160))
    linhas(t, det)
    im = Image.fromarray(np.clip(t.a, 0, 255).astype(np.uint8)).convert("RGBA")
    _cache2[k] = im
    return im.copy()


def _recorte(h1, h2, foto, rot, u):
    rec = Image.new("RGBA", (820, 470), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rec)
    rd.rectangle((0, 0, 819, 469), fill=(222, 208, 170, 255), outline=(70, 56, 40, 255), width=3)         # jornal envelhecido
    for i in range(0, 820, 5):
        rd.line((i, 0, i, 469), fill=(206, 190, 150, 70))
    for yy in range(300, 460, 14):                                                                          # colunas de texto miúdo
        rd.line((30, yy, 400 + (yy * 7) % 300, yy), fill=(120, 110, 92, 160), width=3)
    ft = font("Black", 38)
    lns = _quebra(h1, ft, 760)
    for i, l_ in enumerate(lns):
        rd.text((30, 22 + i * 46), l_, font=ft, fill=(36, 30, 26, 255))
    fy = 22 + len(lns) * 46 + 8
    rd.rectangle((30, fy, 790, fy + 5), fill=(36, 30, 26, 255))
    rd.rectangle((30, fy + 22, 420, fy + 230), fill=(150, 146, 136, 255))                                   # foto granulada
    if foto == "carro":
        rd.rectangle((120, fy + 120, 330, fy + 190), fill=(66, 66, 70, 255)); rd.ellipse((140, fy + 170, 190, fy + 220), fill=(20, 20, 20, 255)); rd.ellipse((260, fy + 170, 310, fy + 220), fill=(20, 20, 20, 255)); rd.rectangle((340, fy + 50, 362, fy + 210), fill=(96, 96, 96, 255))
    elif foto == "casa":
        rd.polygon([(80, fy + 110), (230, fy + 40), (380, fy + 110)], fill=(74, 74, 74, 255)); rd.rectangle((100, fy + 110, 360, fy + 220), fill=(104, 104, 104, 255)); rd.polygon([(210, fy + 110), (260, fy + 10), (300, fy + 100)], fill=(224, 224, 224, 255))
    else:
        for q in range(5):
            cxp = 90 + q * 70
            rd.ellipse((cxp - 22, fy + 70, cxp + 22, fy + 114), fill=(206, 190, 170, 255), outline=(40, 30, 24, 255), width=2)
            rd.arc((cxp - 12, fy + 82, cxp + 12, fy + 106), 20, 160, fill=(40, 30, 24, 255), width=3)
            rd.rectangle((cxp - 24, fy + 118, cxp + 24, fy + 220), fill=(110 + q * 15, 110, 120, 255))
    fs = font("SemiBold", 26)
    for i, l_ in enumerate(_quebra(h2, fs, 330)):
        rd.text((440, fy + 26 + i * 34), l_, font=fs, fill=(46, 38, 32, 255))
    return rec


def d_pasta(w, sh, a, t):
    """a pasta do Comitê vista de cima, na cama, na luz do abajur. modo 'recortes': três recortes de jornal sobre a pasta aberta, cada um com data e nome em
    caneta azul. modo 'folha': folha de caderno envelhecida (colada na pasta), duas colunas, letra do pai; as linhas aparecem nas deixas
    (linhas=[(deixa, esq, dir)]); a última, com tinta_fresca, é escrita da esquerda pra direita, azul molhada."""
    modo = a["modo"]
    W_, H_ = w.size
    base = _mesa_pasta(W_, H_, modo == "folha")
    if modo == "recortes":
        recs = [
            (230, 190, -3.0, "CARRO BATE EM POSTE NA RUA DOS IPÊS", "Motorista foi levado ao hospital.", "Seu Anselmo, 2003", "carro", 47.9, 55.8),
            (1250, 170, 2.5, "INCÊNDIO DESTRÓI CASA NO FIM DA RUA", "Família perdeu tudo, mas ninguém se feriu.", "Rita, 1998", "casa", 49.8, 56.4),
            (700, 650, -1.5, "MORADORES SE REÚNEM EM FESTA DO BAIRRO", "Fotos: vizinhos sorrindo na praça.", "Zé do Posto, 2011", "gente", 51.8, 57.0),
        ]
        for (rx, ry, rot, h1, h2, nome, foto, tc, tn) in recs:
            u = ease((t - tc) / 0.35)
            if u <= 0:
                continue
            rec = _recorte(h1, h2, foto, rot, u).rotate(rot, resample=Image.BILINEAR, expand=True)
            sc = 0.8 + 0.2 * u
            rec = rec.resize((int(rec.width * sc), int(rec.height * sc)), Image.BILINEAR)
            rec.putalpha(rec.getchannel("A").point(lambda v: int(v * u)))
            sd = Image.new("RGBA", rec.size, (0, 0, 0, 0))
            sd.putalpha(rec.getchannel("A").point(lambda v: int(v * 0.45)))
            base.alpha_composite(sd.filter(ImageFilter.GaussianBlur(5)), (rx + 10, ry + 14))
            base.alpha_composite(rec, (rx, ry))
            if t > tn:
                _cola_texto(base, (rx + 60, ry + 395 * sc + 14), nome, 44, (28, 60, 200), k=1.0, rot=rot * 0.6, rev=min(1.0, (t - tn) / 1.1))
        w.alpha_composite(base)
        return
    # folha de caderno envelhecida
    kf = ("folha_env", W_, H_)
    if kf not in _cache2:
        tf = Tela(W_, H_, (0, 0, 0))
        px0, py0, px1, py1 = 330, 50, 1990, 1250
        pintar(tf, mask_rect(W_, H_, (px0, py0, px1, py1), 6), (226, 208, 160), cor2=(196, 172, 122), tex="papel", seed=24, grad=(1.08, 0.88), ao=0.35, contorno=3, var=0.3, gasto=0.7)
        def gr(d):
            for gx in range(px0, px1, 36):
                d.line((gx, py0, gx, py1), fill=(130, 150, 176, 70), width=1)
            for gy in range(py0, py1, 36):
                d.line((px0, gy, px1, gy), fill=(130, 150, 176, 70), width=1)
            d.line((px0 + 140, py0, px0 + 140, py1), fill=(190, 80, 80, 150), width=3)
            d.line((px0 + 140 + 6, py0, px0 + 140 + 6, py1), fill=(190, 80, 80, 80), width=1)
            d.line((px0, 640, px1, 650), fill=(120, 96, 60, 70), width=3)                       # dobra no meio
            d.line((1090, py0 + 130, 1090, py1 - 30), fill=(60, 60, 100, 220), width=3)
            d.line((px0 + 170, py0 + 130, px1 - 40, py0 + 130), fill=(60, 60, 100, 220), width=3)
            d.rectangle((px0 - 36, py0 + 40, px0 + 70, py0 + 86), fill=(206, 190, 140, 230), outline=(120, 100, 60, 160))      # fita
            d.rounded_rectangle((px1 - 120, py0 - 18, px1 - 90, py0 + 120), 10, outline=(150, 154, 160, 255), width=6)           # clipe
        linhas(tf, gr)
        sombra_ = Image.fromarray(np.clip(tf.a, 0, 255).astype(np.uint8)).convert("RGBA")
        ma = mask_rect(W_, H_, (px0, py0, px1, py1), 6)
        sombra_.putalpha(ma)
        _cache2[kf] = sombra_
    sh_ = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    ImageDraw.Draw(sh_).rectangle((344, 64, 2004, 1264), fill=(10, 6, 4, 150))
    base.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(14)))
    base.alpha_composite(_cache2[kf])
    px0, py0 = 330, 50
    mid = 1090
    pen = (28, 34, 80)
    _cola_texto(base, (px0 + 190, py0 + 44), "Quem olhou", 54, pen, fonte="Bold", k=ease((t - cue(sh, a.get("h1", 68.5))) / 0.6))
    _cola_texto(base, (mid + 40, py0 + 44), "O que a rua ganhou", 54, pen, fonte="Bold", k=ease((t - cue(sh, a.get("h2", 70.0))) / 0.6))
    n = len(a["linhas"])
    for i, (c, esq, dire) in enumerate(a["linhas"]):
        tc = cue(sh, c)
        if t < tc:
            continue
        fresca = i == n - 1 and a.get("tinta_fresca")
        y = py0 + 190 + i * 100
        cor = (24, 64, 235) if fresca else pen
        tam_ = 50
        while font("SemiBold", tam_).getlength(esq) > 520 and tam_ > 28:
            tam_ -= 2
        dur = 1.4 if fresca else 1.2
        _cola_texto(base, (px0 + 190, y + (50 - tam_) // 2), esq, tam_, cor, rev=min(1.0, (t - tc) / dur), brilho=fresca)
        if dire:
            _cola_texto(base, (mid + 40, y), dire, 46, cor, rev=min(1.0, max(0.0, (t - tc - 1.0) / 1.2)))
    w.alpha_composite(base)


def _quebra(txt, f, larg):
    out, cur = [], ""
    for p in txt.split():
        if f.getlength((cur + " " + p).strip()) > larg:
            out.append(cur)
            cur = p
        else:
            cur = (cur + " " + p).strip()
    return out + [cur]


DESENHOS["nome_vidro"] = d_nome_vidro
DESENHOS["pasta"] = d_pasta

for _n, _f in dict(painel=d_painel, lona=d_lona, digital=d_digital, ponteiros=d_ponteiros, porta_q=d_porta_q, porta_frente=d_porta_frente,
                   travesseiro=d_travesseiro, sangue=d_sangue, chaveiro_mesa=d_chaveiro_mesa, ring=d_ring, poeira2=d_poeira2, dedo_boca=d_dedo_boca).items():
    DESENHOS[_n] = _f


# ================================================================== elenco em cena, luzes, título
TITULO = dict(linhas=("TODA NOITE, ÀS 3:03, ALGO PASSA ASSOBIANDO", "O ASSOBIADOR", "NUNCA OLHE PARA FORA"), fundo="titulo_fundo")

LUZ_BG = dict(quarto=((1.02, 0.96, 0.9), (0.72, 0.74, 0.88), 1, (255, 196, 130)),
              pais=((0.8, 0.78, 0.86), (0.56, 0.56, 0.7), -1, (255, 170, 100)),
              sala=((0.96, 0.92, 0.9), (0.66, 0.68, 0.84), -1, (255, 170, 100)))

POSES["senta_chave"] = dict(lean=0, tilt=5, la=(-40, 95), ra=(70, 130), ll=(-12, 0), rl=(12, 0))
POSES["senta_abraco"] = dict(lean=4, tilt=6, la=(-70, -100), ra=(70, 100), ll=(-12, 0), rl=(12, 0))
POSES["tateia"] = dict(lean=3, tilt=4, la=(-12, -6), ra=(100, 40), ll=(-6, 0), rl=(6, 0))
POSES["pula_porta"] = dict(lean=2, tilt=2, la=(-12, -6), ra=(12, 6), ll=(-6, 0), rl=(6, 0))


def A(spec, x, feet, h, keys, **kw):
    """ator com os pés em (x, feet) em px do plano; vivo = respira, balança"""
    base = dict(spec=spec, x=FX(x), y=FY(feet), h=h, keys=keys, vivo=True)
    base.update(kw)
    return base


def cam(*ks):
    return [tuple(k) for k in ks]


def CUT(t, cx, cy, z, p=0.0, dt=0.01):
    """corte seco: segura a câmera até t e pula pro novo enquadramento"""
    return [(t - dt, None), (t, cx, cy, z, p)]


def corta(*planos):
    """planos = [(t_ini, t_fim, (cx0, cy0, z0, p0), (cx1, cy1, z1, p1)), ...] -> cam25 com cortes secos entre eles"""
    out = []
    for i, (t0, t1, a0, a1) in enumerate(planos):
        out.append((t0, *a0))
        out.append((t1 - 0.01 if i < len(planos) - 1 else t1, *a1))
    return out


QY = C.Q_COLCHAO + 10                  # quadril de quem senta na cama de baixo


def SENTA(h):
    return QY + 0.255 * h


VISUAL = {}

# ------------------------------------------------------------------ 0: gancho (14,6 s) — quarto da Duda, 2:51
NOLA_Q = lambda **kw: A(NOLA, 420, SENTA(470), 470, [(0, "sit")], look=0.5, mood="scared", **kw)
DUDA_Q = lambda **kw: A(DUDA, 610, SENTA(620), 620, [(0, "sit")], look=0.8, mood="scared", **kw)
CAI_Q = lambda **kw: A(CAIQUE, 800, SENTA(570), 570, [(0, "senta_chave")], look=0.5, mood="smirk", prop="key", **kw)
REL_Q = dict(desenho="digital", box=C.Q_RELOGIO, texto=[(0, "2:51")])

VISUAL[0] = dict(
    bg="quarto", tensao=0.4, foco=0,
    cam25=corta((0, 2.9, (1770, 470, 1.75, 0.0), (1775, 478, 1.95, 0.04)),
                (2.9, 5.2, (900, 650, 1.8, 0.0), (905, 640, 2.0, 0.04)),
                (5.2, 7.7, (690, 720, 1.5, 0.0), (650, 710, 1.7, 0.06)),
                (7.7, 10.1, (1140, 770, 2.3, 0.0), (1140, 765, 2.45, 0.04)),
                (10.1, 14.6, (700, 690, 1.15, 0.0), (680, 700, 1.45, 0.12))),
    actors=[dict(desenho="lona", box=C.Q_JANELA, seed=31, luz=[(0, 0.75), (3.4, 0.75), (5.0, 0.3)],
                 sombra=[(0, 0.1, 0.0, 1.0), (1.5, 0.45, 0.0, 1.0), (3.0, 0.9, 0.0, 1.0), (3.9, 1.5, 0.0, 1.0)], cad=[(0, "fechado")]),
            NOLA_Q(), DUDA_Q(), CAI_Q(), dict(layer="quarto_cama_frente"), REL_Q,
            dict(desenho="brilho", pos=(940, 590), r=120, cor=(255, 230, 170), k=0.8, pisca=[(1.0, 2.2), (3.0, 4.2), ("w:chave", "end")]),
            dict(layer="quarto25_frente", d25=0.62)])

# ------------------------------------------------------------------ 1: a chave (53 s) — o quarto, as janelas trancadas, Duda sai
REL1 = dict(desenho="digital", box=C.Q_RELOGIO, texto=[(0, "2:51"), ("w:regra", "2:55"), (47.4, "2:59")])
DUDA1 = A(DUDA, 610, SENTA(620), 620, [(0, "sit"), (47.8, "stand")], look=0.8, mood="worried", moods=[("w:regra", "scared")],
          mov=[(0, FX(610), FY(SENTA(620)), 620), (47.8, FX(610), FY(SENTA(620)), 620), (48.8, FX(790), FY(1075), 610), (51.6, FX(2150), FY(1086), 600)],
          passos=(48.7, 51.8))
VISUAL[1] = dict(
    bg="quarto", tensao=0.4, foco=0,
    cam25=corta((0, 4.2, (900, 620, 1.8, 0.0), (905, 615, 1.95, 0.03)),
                (4.2, 6.8, (680, 650, 1.2, 0.0), (700, 650, 1.3, 0.1)),
                (6.8, 8.4, (1152, 648, 1.05, 0.0), (1152, 640, 1.2, 0.1)),
                (8.4, 14.3, (905, 610, 1.9, 0.0), (905, 605, 2.05, 0.05)),
                (14.3, 18.2, (610, 600, 1.85, 0.0), (615, 600, 2.0, 0.04)),
                (18.2, 25.2, (610, 600, 2.0, 0.0), (612, 600, 2.15, 0.05)),
                (25.2, 28.2, (1770, 470, 1.3, 0.0), (1770, 480, 1.5, 0.06)),
                (28.2, 30.6, (1152, 648, 1.05, 0.0), (1152, 650, 1.16, 0.08)),
                (30.6, 31.95, (1770, 640, 1.8, 0.0), (1770, 690, 2.2, 0.06)),
                (31.95, 34.9, (1152, 648, 1.05, 0.0), (1152, 650, 1.12, 0.08)),
                (34.9, 38.2, (1770, 700, 2.4, 0.0), (1770, 725, 2.7, 0.04)),
                (38.2, 47.6, (500, 600, 1.9, 0.0), (505, 600, 2.1, 0.08)),
                (47.6, 49.5, (800, 760, 1.4, 0.0), (900, 800, 1.2, 0.0)),
                (49.5, 53.0, (1500, 700, 1.2, 0.0), (1900, 640, 1.35, 0.1))),
    actors=[A(NOLA, 420, SENTA(470), 470, [(0, "senta_abraco")], look=0.0, mood="scared", noblink=True),
            DUDA1,
            A(CAIQUE, 800, SENTA(570), 570, [(0, "senta_chave")], look=0.5, mood="smirk", prop="key", talk_voice="C"),
            dict(layer="quarto_cama_frente"), REL1,
            dict(desenho="travesseiro", ator=0, dx=0),
            dict(desenho="porta_q", abre=[(0, 0.0), (50.2, 0.0), (51.4, 1.0)]),
            dict(layer="quarto25_frente", d25=0.62),
            dict(desenho="painel", img="jan_sala", de=6.4, some="w:Seu"),
            dict(desenho="painel", img="jan_sofa_frente", de=6.4, some="w:Seu", d25=0.7),
            dict(desenho="painel", img="jan_cozinha", de=28.2, some=30.6),
            dict(desenho="painel", img="jan_banheiro", de=31.95, some=34.9)])

# ------------------------------------------------------------------ 2: dois minutos antes (70,7 s) — o quarto dos pais, 3:01
PY_P, PY_M = 1293, 1277
PAI_DORME = A(PAI, 1620, PY_P, 700, [(0, "stand")], eyes_at=0.01, mood="calm", some=46.7)
PAI_ACORDA = A(PAI, 1620, PY_P, 700, [(0, "stand"), ("w:dedo", "cobre_boca"), (54.7, "stand")], mood="calm", noblink=True, de=46.7,
               looks=[(0, 0.9), (55.3, 0.0), (56.8, -0.8)])
MAE_DORME = A(MAE, 1290, PY_M, 680, [(0, "stand")], costas=True)
DUDA_PORTA = A(DUDA, 190, 1250, 760, [(0, "stand")], costas=True, some=15.0)
DUDA_P = A(DUDA, 1075, 1085, 580, [(0, "stand")], looks=[(15.0, 0.2), (30.3, -0.9), (44.0, 0.9)], mood="worried", de=15.0,
           moods=[(19.5, "scared"), (46.8, "terrified")], noblink=False)
VISUAL[2] = dict(
    bg="pais", tensao=0.5, foco=0, fx=dict(shake=(41.5, 42.4)),
    cam25=corta((0, 7.8, (1250, 660, 1.0, 0.0), (1300, 660, 1.2, 0.05)),
                (7.8, 15.0, (936, 672, 2.2, 0.0), (936, 672, 2.5, 0.03)),
                (15.0, 19.6, (1075, 600, 2.0, 0.0), (1075, 600, 2.2, 0.05)),
                (19.6, 30.1, (1460, 335, 2.6, 0.0), (1460, 335, 3.0, 0.05)),
                (30.1, 40.4, (600, 470, 1.4, 0.0), (520, 470, 1.55, 0.06)),
                (40.4, 44.1, (1150, 660, 1.5, 0.0), (1150, 660, 1.65, 0.05)),
                (44.1, 50.0, (1590, 740, 2.0, 0.0), (1600, 745, 2.3, 0.06)),
                (50.0, 54.6, (1620, 785, 3.1, 0.0), (1620, 790, 3.4, 0.04)),
                (54.6, 58.9, (1600, 745, 2.3, 0.0), (1600, 745, 2.1, 0.06)),
                (58.9, 67.3, (1100, 660, 1.1, 0.0), (900, 660, 1.2, 0.06)),
                (67.3, 70.7, (260, 600, 1.5, 0.0), (240, 590, 1.9, 0.12))),
    actors=[dict(desenho="lona", box=C.PA_JANELA, seed=70,
                 luz=[(0, 0.35), (32.6, 0.35), (34.0, 0.95), (58.5, 0.95), (60.2, 0.3)],
                 sombra=[(0, 1.7, 0.0, 0.95), (32.5, 1.7, 0.0, 0.95), (36.5, 0.62, 0.0, 0.95), (40.6, 0.22, 0.0, 0.95), (59.0, 0.16, 0.0, 0.95), (60.8, -0.6, 0.0, 0.95)]),
            dict(desenho="ponteiros", pos=C.PA_RELOGIO[:2] + (C.PA_RELOGIO[2],), hora=[(0, (3, 1))]),
            MAE_DORME, PAI_DORME, PAI_ACORDA, DUDA_PORTA, DUDA_P,
            dict(layer="pais_cobertor"),
            dict(desenho="dedo_boca", ator=4, de=50.1, some="w:Depois", sobe=1.3),
            dict(desenho="brilho", pos=(155, 545), r=170, cor=(255, 180, 100), k=0.5, pisca=[("w:corredor", "end")]),
            dict(layer="pais25_frente", d25=0.62)])

# ================================================================== a sala (cenas 3 a 6 e 8)
JAN = C.SA_JANELA                       # a lona da janela da frente
SOFA_Y = 810                            # quadril de quem senta no sofá


def S_FEET(h):
    return SOFA_Y + 0.255 * h


def LONA(seed=7, **kw):
    return dict(desenho="lona", box=JAN, seed=seed, **kw)


# ------------------------------------------------------------------ 3: a persiana (84,6 s)
DUDA3A = A(DUDA, 180, 1150, 620, [(0, "run"), (5.0, "stand")], mood="scared", look=0.6, some=47.8,
           mov=[(0, FX(180), FY(1150), 620), (0.4, FX(180), FY(1150), 620), (5.0, FX(900), FY(1150), 620)], passos=(0.4, 5.0))
DUDA3B = A(DUDA, 900, 1150, 620, [(0, "stand"), (48.5, "hug"), (57.0, "stand"), (59.9, "reach_up"), (78.0, "stand")], mood="scared", de=47.8,
           walk=(47.8, 48.7, FX(900), FX(1235)), eyes_at=52.3, look=0.0)
CAI3 = A(CAIQUE, 1090, 1100, 570, [(0, "reach_up"), ("w:puxou", "stand")], mood="smirk", looks=[(0, -0.8), (80.2, 0.0)], prop="key", prop_until="w:puxou",
         some=80.2)
CAI3P = A(CAIQUE, 1090, 1100, 570, [(0, "stand")], mood="terrified", drained=True, noblink=True, de=80.2)
NOLA3 = A(NOLA, 1300, 1120, 470, [(0, "cross"), ("w:virei", "hug")], mood="scared", costas=True, costas_ate="w:virei", look=0.0)
LONA3 = LONA(7, luz=[(0, 0.55), (26.8, 0.55), (27.6, 0.95), (77.5, 0.95), (79.6, 0.2)],
             nivel=[(0, 0), (44.3, 0), (45.4, 0.07), (46.9, 0.1), (47.4, 0.2), (52.0, 0.3), (56.0, 0.55), (58.0, 0.9), (77.5, 0.9), (79.4, 0.0)],
             sombra=[(0, 0.64, 1.0, 1.0)], cad=[(0, "fechado"), (10.9, "aberto"), (77.5, "fechado")], luz_chao=True)
VISUAL[3] = dict(
    bg="sala", tensao=0.7, foco=0, fx=dict(shake=(45.0, 47.6)),
    cam25=corta((0, 1.2, (260, 700, 1.5, 0.0), (300, 700, 1.5, 0.05)),
                (1.2, 2.6, (560, 700, 1.3, 0.0), (700, 700, 1.3, 0.04)),
                (2.6, 4.2, (850, 700, 1.4, 0.0), (950, 700, 1.4, 0.06)),
                (4.2, 7.0, (1050, 700, 1.15, 0.0), (1100, 700, 1.2, 0.08)),
                (7.0, 10.0, (1090, 700, 1.7, 0.0), (1110, 700, 1.9, 0.05)),
                (10.0, 12.6, (1180, 780, 2.5, 0.0), (1185, 780, 2.7, 0.04)),
                (12.6, 18.0, (1300, 700, 2.0, 0.0), (1300, 700, 2.2, 0.05)),
                (18.0, 21.7, (1190, 790, 2.8, 0.0), (1190, 790, 3.0, 0.03)),
                (21.7, 26.8, (1180, 480, 1.15, 0.0), (1200, 500, 1.3, 0.06)),
                (26.8, 36.3, (1250, 500, 1.5, 0.0), (1300, 640, 1.8, 0.05)),
                (36.3, 40.0, (1300, 745, 2.1, 0.0), (1300, 745, 2.4, 0.06)),
                (40.0, 42.1, (1090, 700, 2.0, 0.0), (1090, 700, 2.2, 0.04)),
                (42.1, 47.9, (1180, 520, 1.3, 0.0), (1180, 540, 1.4, 0.1)),
                (47.9, 56.2, (1000, 700, 1.3, 0.0), (1260, 740, 1.9, 0.05)),
                (56.2, 59.9, (1180, 520, 1.2, 0.0), (1180, 500, 1.1, 0.08)),
                (59.9, 70.0, (1330, 720, 2.1, 0.0), (1335, 730, 2.3, 0.04)),
                (70.0, 75.2, (1235, 690, 2.4, 0.0), (1235, 690, 2.6, 0.04)),
                (75.2, 80.1, (1180, 520, 1.2, 0.0), (1180, 540, 1.3, 0.05)),
                (80.1, 84.6, (1090, 690, 2.3, 0.0), (1090, 690, 2.6, 0.06))),
    actors=[LONA3, NOLA3, CAI3, CAI3P, DUDA3A, DUDA3B,
            dict(layer="sala25_frente", d25=0.62)])
VISUAL[3]["fx"] = dict(shake=(80.2, 84.6))

# ------------------------------------------------------------------ 4: ele olhou (47,7 s)
LONA4 = LONA(7, luz=[(0, 0.3)], nivel=[(0, 0)], sombra=None, cad=[(0, "fechado")])
VISUAL[4] = dict(
    bg="sala", tensao=0.55, foco=0,
    cam25=corta((0, 3.6, (1130, 650, 2.0, 0.0), (1130, 655, 2.2, 0.05)),
                (3.6, 7.6, (1000, 650, 1.6, 0.0), (1130, 660, 1.9, 0.05)),
                (7.6, 11.1, (420, 700, 1.3, 0.0), (300, 700, 1.3, 0.04)),
                (11.1, 16.2, (450, 700, 1.3, 0.0), (560, 700, 1.3, 0.05)),
                (16.2, 18.0, (620, 565, 2.3, 0.0), (620, 565, 2.5, 0.04)),
                (18.0, 20.3, (900, 640, 2.2, 0.0), (900, 640, 2.4, 0.04)),
                (20.3, 22.4, (1130, 650, 2.2, 0.0), (1130, 650, 2.4, 0.04)),
                (22.4, 25.6, (620, 600, 1.8, 0.0), (620, 590, 2.0, 0.05)),
                (25.6, 29.4, (620, 565, 2.9, 0.0), (620, 565, 3.2, 0.04)),
                (29.4, 31.6, (620, 780, 2.1, 0.0), (620, 800, 2.0, 0.04)),
                (31.6, 34.2, (620, 570, 2.6, 0.0), (620, 575, 2.8, 0.04)),
                (34.2, 38.3, (630, 610, 3.6, 0.0), (630, 610, 3.9, 0.03)),
                (38.3, 39.9, (900, 640, 2.4, 0.0), (900, 640, 2.2, 0.04)),
                (39.9, 42.6, (620, 565, 2.6, 0.0), (620, 570, 2.9, 0.05)),
                (42.6, 44.0, (900, 650, 1.6, 0.0), (900, 650, 1.8, 0.04)),
                (44.0, 47.7, (900, 640, 2.4, 0.0), (900, 640, 2.8, 0.05))),
    actors=[LONA4,
            A(NOLA, 1290, 1120, 470, [(0, "cross")], mood="scared", look=-0.6),
            A(CAIQUE, 1130, 1110, 570, [(0, "stand")], mood="sad", drained=True, noblink=True, looks=[(0, -0.9)]),
            dict(desenho="sangue", ator=2),
            A(DUDA, 900, 1150, 620, [(0, "stand")], mood="worried", looks=[(0, -0.9), (18.0, -0.7)]),
            A(PAI, 620, 1160, 760, [(0, "bat")], mood="determined", looks=[(0, 0.8)], moods=[(29.1, "calm")], prop="bat", de=11.2,
              walk=(11.2, 14.2, FX(120), FX(620)), talk_voice="P"),
            A(MAE, 340, 1160, 700, [(0, "bat")], mood="scared", looks=[(0, 0.4), (36.0, 0.9)], prop="bat", de=11.6,
              walk=(11.6, 14.6, FX(110), FX(340))),
            dict(desenho="brilho", pos=(190, 420), r=200, cor=(255, 214, 150), k=0.45, de=8.4),
            dict(desenho="brilho", pos=(190, 640), r=220, cor=(255, 214, 150), k=0.5, de=9.5),
            dict(desenho="brilho", pos=(190, 820), r=240, cor=(255, 214, 150), k=0.55, de=10.4)])

# ------------------------------------------------------------------ 5: a voz (100,3 s)
DUDA5 = A(DUDA, 1720, S_FEET(620), 620, [(0, "sit"), ("w:Ela", "sit")], mood="scared", looks=[(0, -0.9), (66.8, 0.8)])
MAE5 = A(MAE, 1900, S_FEET(700), 700, [(0, "sit"), (35.5, "cobre_boca"), (41.5, "sit")], mood="scared", looks=[(0, -0.9)], talk_voice="M", bob=[("M", 2.0)])
NOLA5 = A(NOLA, 2060, S_FEET(470), 470, [(0, "sit")], mood="scared", looks=[(0, -0.95)], noblink=True)
PAI5 = A(PAI, 650, 1160, 760, [(0, "hug"), (46.0, "stand"), (50.8, "phone"), (60.0, "stand")], mood="determined", looks=[(0, 0.7), (50.8, -0.9)],
         walk=(46.0, 48.5, FX(650), FX(800)), prop="fone", prop_from="w:atendeu", prop_until=61.0, talk_voice="P", some=84.3)
PAI5B = A(PAI, 650, 1160, 760, [(0, "hug")], mood="determined", looks=[(0, 0.7)], de=84.3)
CAI5 = A(CAIQUE, 520, 1130, 560, [(0, "hug"), (46.2, "hands_up"), (84.2, "chora"), (85.6, "hug")], mood="terrified", drained=True, noblink=True,
         looks=[(0, -0.8)], talk_voice="C")
LONA5 = LONA(7, luz=[(0, 0.15), (94.5, 0.15), (95.6, 0.8)],
             nivel=[(0, 0)], cad=[(0, "fechado")],
             sombra=[(0, 1.02, 0.0, 1.0), (94.8, 1.02, 0.0, 1.0), (96.5, 0.62, 0.0, 1.0), (98.8, 0.62, 0.8, 1.0)],
             tremor=[(97.2, 97.4, 2.5), (98.0, 98.2, 2.5), (98.9, 99.1, 2.5)])
PORTA5 = dict(desenho="porta_frente", tremor=[(0.3, 2.3, 3.0), (10.0, 10.5, 1.8), (13.2, 13.6, 1.8), (16.0, 16.4, 2.0), (19.5, 19.9, 2.0), (72.8, 84.0, 3.5), (84.0, 84.3, 6.0)],
              pes=[(0, 0.5, 1.0), (24.0, 0.5, 1.0), (26.0, 0.58, 1.0), (50.8, 0.5, 1.0), (58.0, 0.42, 1.0), (72.0, 0.5, 1.0), (86.0, 0.5, 1.0)])
VISUAL[5] = dict(
    bg="sala", tensao=0.85, foco=0, fx=dict(shake=(72.8, 84.2)),
    cam25=corta((0, 2.3, (530, 540, 1.7, 0.0), (530, 540, 1.85, 0.05)),
                (2.3, 7.1, (1100, 700, 1.0, 0.0), (1250, 700, 1.1, 0.06)),
                (7.1, 10.6, (1900, 760, 1.4, 0.0), (1900, 740, 1.5, 0.06)),
                (10.6, 12.0, (1900, 650, 1.9, 0.0), (1900, 650, 2.0, 0.03)),
                (12.0, 14.1, (705, 700, 1.9, 0.0), (705, 700, 2.0, 0.03)),
                (14.1, 18.1, (650, 600, 2.0, 0.0), (650, 600, 2.15, 0.04)),
                (18.1, 22.2, (1900, 650, 1.9, 0.0), (1900, 650, 2.05, 0.04)),
                (22.2, 26.1, (530, 840, 1.6, 0.0), (530, 840, 1.75, 0.05)),
                (26.1, 29.7, (530, 880, 2.1, 0.0), (530, 880, 2.3, 0.04)),
                (29.7, 35.4, (1900, 650, 2.1, 0.0), (1900, 650, 2.25, 0.04)),
                (35.4, 42.5, (1900, 660, 2.3, 0.0), (1900, 660, 2.5, 0.04)),
                (42.5, 46.0, (770, 690, 2.2, 0.0), (770, 690, 2.4, 0.05)),
                (46.0, 50.8, (760, 700, 1.5, 0.0), (800, 700, 1.5, 0.05)),
                (50.8, 56.9, (800, 640, 2.0, 0.0), (800, 640, 2.2, 0.04)),
                (56.9, 58.3, (530, 880, 2.1, 0.0), (530, 880, 2.3, 0.04)),
                (58.3, 66.7, (780, 640, 1.8, 0.0), (800, 640, 1.9, 0.04)),
                (66.7, 72.7, (2000, 740, 2.0, 0.0), (2000, 740, 2.2, 0.05)),
                (72.7, 76.2, (530, 560, 1.5, 0.0), (530, 560, 1.65, 0.06)),
                (76.2, 77.9, (200, 560, 1.5, 0.0), (200, 560, 1.6, 0.04)),
                (77.9, 79.1, (1180, 500, 1.3, 0.0), (1180, 500, 1.35, 0.05)),
                (79.1, 82.0, (800, 330, 1.35, 0.0), (900, 330, 1.45, 0.05)),
                (82.0, 84.1, (1700, 260, 1.4, 0.0), (1600, 260, 1.5, 0.05)),
                (84.1, 91.5, (705, 700, 2.1, 0.0), (705, 700, 2.3, 0.06)),
                (91.5, 94.7, (1150, 700, 1.0, 0.0), (1150, 700, 1.05, 0.04)),
                (94.7, 100.3, (1180, 500, 1.25, 0.0), (1180, 520, 1.5, 0.08))),
    actors=[LONA5, PORTA5, dict(desenho="ring", pos=(764, 636), de="w:tocou", ate="w:atendeu"),
            dict(desenho="poeira2", x=(400, 2250), de="w:Tudo", ate="w:PAREM"),
            CAI5, PAI5, PAI5B, DUDA5, MAE5, NOLA5,
            dict(layer="sala_sofa_frente"),
            dict(desenho="lagrimas", ator=8, de="w:lágrima"),
            dict(layer="sala25_frente", d25=0.62)])

# ------------------------------------------------------------------ extras de 6, 7 e 8
def d_armario(w, sh, a, t):
    """guarda-roupa do quarto dos pais: portas abrindo (abre), roupas penduradas, a caixa de sapato e a pasta de papel pardo (pasta = [(de, ate)])"""
    v = _interp(sh, a["abre"], t)
    x0, y0, x1, y1 = C.PA_ARMARIO
    if v < 0.02:
        return
    d = ImageDraw.Draw(w)
    d.rectangle((x0, y0, x1, y1), fill=(22, 16, 14, 255), outline=(22, 16, 14, 255))
    for k in range(9):                                                   # roupas penduradas
        cx = x0 + 40 + k * 52
        cor = [(70, 80, 110), (110, 70, 70), (80, 100, 80), (120, 110, 90), (60, 60, 80)][k % 5]
        d.line((cx, y0 + 80, cx, y0 + 110), fill=(150, 150, 150, 255), width=3)
        d.polygon([(cx - 22, y0 + 110), (cx + 22, y0 + 110), (cx + 30, y0 + 420), (cx - 30, y0 + 420)], fill=cor + (255,), outline=(16, 12, 12, 255))
    d.line((x0 + 8, y0 + 80, x1 - 8, y0 + 80), fill=(170, 170, 176, 255), width=6)
    d.rectangle((x0, y0 + 520, x1, y1), fill=(40, 30, 26, 255))
    d.rectangle((x0 + 60, y1 - 120, x0 + 280, y1 - 20), fill=(236, 230, 214, 255), outline=(16, 12, 12, 255), width=3)             # caixa de sapato
    d.rectangle((x0 + 60, y1 - 138, x0 + 290, y1 - 112), fill=(200, 60, 60, 255), outline=(16, 12, 12, 255), width=3)
    for (p0, p1) in a.get("pasta", []):
        if cue(sh, p0) <= t < cue(sh, p1):
            d.polygon([(x0 + 300, y1 - 40), (x0 + 520, y1 - 40), (x0 + 520, y1 - 62), (x0 + 300, y1 - 62)], fill=(176, 142, 96, 255), outline=(40, 28, 20, 255))    # a pasta fina, deitada atrás da caixa
            d.rectangle((x0 + 300, y1 - 58, x0 + 520, y1 - 55), fill=(236, 232, 214, 255))
            d.rectangle((x0 + 450, y1 - 62, x0 + 464, y1 - 40), fill=(60, 36, 34, 255))                                          # elástico
    for lado in (-1, 1):                                                                                                    # portas abertas
        bx = x0 if lado < 0 else x1
        wd = 60 + 120 * v
        pts = [(bx, y0), (bx + lado * wd * 0.3, y0 + 30 * v), (bx + lado * wd * 0.3, y1 - 30 * v), (bx, y1)]
        d.polygon(pts, fill=(104, 72, 50, 255), outline=(22, 16, 14, 255))


def d_vao(w, sh, a, t):
    """a vista pelo vão da porta entreaberta: tudo preto, menos uma fresta vertical (slit = (x0, x1))"""
    x0, x1 = a["slit"]
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((0, 0, x0, w.size[1]), fill=(8, 6, 6, 250))
    d.rectangle((x1, 0, w.size[0], w.size[1]), fill=(8, 6, 6, 250))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))


def d_cacarola(w, sh, a, t):
    """caçarola (nos braços, na frente da barriga) e a pasta de papel pardo com elástico (presa debaixo do outro braço) do pai"""
    fx, fy, h = ator_pos(sh, sh["actors"][a["ator"]], t)
    d = ImageDraw.Draw(w)
    cx, cy = fx, fy - h * 0.43
    px0, py0 = fx + h * 0.09, fy - h * 0.60                                      # pasta: ombro->quadril, junto ao corpo, o braço por cima
    d.polygon([(px0, py0), (px0 + h * 0.15, py0 + h * 0.02), (px0 + h * 0.15, py0 + h * 0.33), (px0, py0 + h * 0.31)], fill=(178, 142, 96, 255), outline=(40, 28, 20, 255))
    d.polygon([(px0 + h * 0.012, py0 - h * 0.012), (px0 + h * 0.14, py0 + h * 0.008), (px0 + h * 0.14, py0 + h * 0.02), (px0 + h * 0.012, py0)], fill=(236, 232, 214, 255))
    d.line((px0 + h * 0.1, py0 + h * 0.01, px0 + h * 0.1, py0 + h * 0.32), fill=(70, 40, 36, 255), width=max(3, int(h * 0.012)))
    d.line((px0, py0 + h * 0.07, px0 + h * 0.15, py0 + h * 0.08), fill=(140, 108, 70, 255), width=2)
    d.line((fx + h * 0.06, fy - h * 0.53, px0 + h * 0.15, py0 + h * 0.2), fill=(22, 16, 14, 255), width=max(3, int(h * 0.014)))   # o antebraço por cima da pasta
    d.rounded_rectangle((cx - h * 0.13, cy - h * 0.05, cx + h * 0.13, cy + h * 0.09), int(h * 0.03), fill=(200, 202, 208, 255), outline=(22, 16, 14, 255), width=3)
    d.rounded_rectangle((cx - h * 0.12, cy - h * 0.09, cx + h * 0.12, cy - h * 0.04), int(h * 0.02), fill=(176, 178, 186, 255), outline=(22, 16, 14, 255), width=3)
    d.ellipse((cx - h * 0.02, cy - h * 0.12, cx + h * 0.02, cy - h * 0.08), fill=(60, 60, 66, 255))
    for sg in (-1, 1):
        d.rectangle((min(cx + sg * h * 0.13, cx + sg * h * 0.17), cy - h * 0.02, max(cx + sg * h * 0.13, cx + sg * h * 0.17), cy + h * 0.02), fill=(60, 60, 66, 255))


def d_pasta_colo(w, sh, a, t):
    """a pasta fina de papel pardo no colo de quem está sentado: fechada (com elástico) ou aberta (duas folhas finas em V, elástico pendurado); some em 'ate'"""
    if t >= cue(sh, a.get("ate", 9999)):
        return
    fx, fy, h = ator_pos(sh, sh["actors"][a["ator"]], t)
    hip = fy - 0.255 * h
    d = ImageDraw.Draw(w)
    ln, man, man2 = (40, 28, 20, 255), (182, 146, 98, 255), (160, 124, 82, 255)
    ab = cue(sh, a.get("abre", 9999)) <= t < cue(sh, a.get("fecha", 99999))
    x0, x1, yb = fx - h * 0.22, fx + h * 0.22, hip - h * 0.015
    if ab:
        d.polygon([(fx, yb), (x0, yb - h * 0.09), (x0 + h * 0.02, yb - h * 0.12), (fx, yb - h * 0.03)], fill=man2, outline=ln)       # folha esquerda, levantada
        d.polygon([(fx, yb), (x1, yb - h * 0.09), (x1 - h * 0.02, yb - h * 0.12), (fx, yb - h * 0.03)], fill=man, outline=ln)
        d.line((fx + h * 0.15, yb - h * 0.04, fx + h * 0.15, yb + h * 0.045), fill=(60, 36, 34, 255), width=max(3, int(h * 0.012)))   # elástico solto, pendurado
    else:
        d.polygon([(x0, yb), (x1, yb), (x1, yb - h * 0.028), (x0, yb - h * 0.028)], fill=man, outline=ln)
        d.rectangle((fx + h * 0.1, yb - h * 0.03, fx + h * 0.115, yb + h * 0.003), fill=(60, 36, 34, 255))


DESENHOS.update(armario=d_armario, vao=d_vao, cacarola=d_cacarola, pasta_colo=d_pasta_colo)


def MOVE(k, *pts):
    """alterna as chaves de pose a cada 0.35 s (esfregar o vidro, escrever...)"""
    return pts


def VAIVEM(t0, t1, a, b, passo=0.3):
    ks, t, i = [], t0, 0
    while t < t1:
        ks.append((round(t, 2), a if i % 2 == 0 else b))
        t += passo
        i += 1
    return ks


POSES["ajoelha"] = dict(lean=6, tilt=6, la=(-35, 80), ra=(35, 70), ll=(-95, 150), rl=(95, -150))
POSES["ajoelha_a"] = dict(lean=8, tilt=8, la=(-35, 80), ra=(45, 80), ll=(-95, 150), rl=(95, -150))
POSES["ajoelha_b"] = dict(lean=8, tilt=8, la=(-35, 80), ra=(60, 95), ll=(-95, 150), rl=(95, -150))
POSES["esfrega_a"] = dict(lean=3, tilt=2, la=(-12, -6), ra=(120, 10), ll=(-6, 0), rl=(6, 0))
POSES["esfrega_b"] = dict(lean=3, tilt=2, la=(-12, -6), ra=(150, 60), ll=(-6, 0), rl=(6, 0))

# ------------------------------------------------------------------ 6: o nome no vidro (153,8 s)
LONA6 = LONA(7, luz=[(0, 0.5), (30.0, 0.5), (32.8, 0.85), (66.0, 0.85), (67.6, 0.1)], cad=[(0, "fechado"), (74.0, "aberto")], cord_y=790,
             nivel=[(0, 0), (73.8, 0), (74.4, 0.5), (75.6, 1.0), (153.8, 1.0)],
             sombra=[(0, 0.7, 0.0, 1.0), (33.0, 0.7, 0.0, 1.0), (35.6, 0.78, 1.0, 1.0), (43.0, 0.78, 1.0, 1.0), (54.8, 0.78, 1.0, 1.0), (67.5, 0.78, 1.0, 1.0),
                     (69.5, 1.7, 0.4, 1.0)],
             tremor=[(0.3, 0.45, 2.2), (1.2, 1.35, 2.2), (2.1, 2.25, 2.2), (3.0, 3.15, 2.2), (54.9, 55.3, 8.0)])
SOFA6 = [A(MAE, 1890, S_FEET(700), 700, [(0, "sit")], mood="calm", eyes_at=0.05),
         A(DUDA, 1700, S_FEET(620), 620, [(0, "sit")], mood="worried", eyes_at=0.05, some=30.2),
         A(DUDA, 1700, S_FEET(620), 620, [(0, "sit")], mood="worried", noblink=True, looks=[(0, 0.9)], de=30.2, some=43.6),
         A(DUDA, 1700, S_FEET(620), 620, [(0, "sit")], mood="worried", looks=[(0, 0.5)], de=60.0, some=71.8),
         A(NOLA, 2040, S_FEET(470), 470, [(0, "sit")], mood="calm", eyes_at=0.05, some=24.5),
         A(PAI, 1800, 1135, 760, [(0, "senta_chao")], mood="calm", eyes_at=0.05, some=70.4),
         A(CAIQUE, 1620, 1130, 570, [(0, "senta_chao")], mood="sad", drained=True, eyes_at=0.05)]
NOLA6A = A(NOLA, 1990, 1140, 470, [(0, "stand")], mood="calm", noblink=True, looks=[(0, 0.5)], de=24.5, some=28.0)
NOLA6B = A(NOLA, 2050, 1130, 470, [(0, "reach_up")], mood="calm", noblink=True, costas=True, de=28.0, some=59.5,
           mov=[(28.0, FX(2050), FY(1130), 470), (36.0, FX(1330), FY(1130), 470), (47.2, FX(1330), FY(1130), 470), (48.6, FX(1450), FY(1130), 470)],
           passos=(28.0, 36.0))
NOLA6C = A(NOLA, 1450, 1130, 470, [(0, "stand")], mood="sad", noblink=False, de=59.5, moods=[(61.0, "sad")], looks=[(0, 0.0)])
DUDA6C = A(DUDA, 1700, 1150, 620, [(0, "run"), (45.4, "hug")], mood="terrified", noblink=True, de=43.6, some=60.0,
           mov=[(43.6, FX(1700), FY(968), 620), (43.9, FX(1700), FY(1140), 620), (45.4, FX(1380), FY(1140), 620), (47.2, FX(1380), FY(1140), 620), (48.6, FX(1500), FY(1140), 620)],
           passos=(43.9, 45.4), looks=[(0, -0.8)])
PAI6 = A(PAI, 1200, 1160, 760, [(0, "stand"), (73.6, "reach_up"), (75.6, "stand")], mood="calm", de=70.4, some=83.4, talk_voice="P", looks=[(0, -0.6)],
         mov=[(70.4, FX(1560), FY(1160), 760), (73.4, FX(1230), FY(1160), 760), (77.9, FX(1230), FY(1160), 760), (83.0, FX(180), FY(1160), 760)], passos=(70.9, 73.4))
VISUAL[6] = dict(
    bg="sala", tensao=0.8, foco=0, fx=dict(shake=(5.5, 9.0)),
    cam25=corta((0, 3.4, (1180, 480, 1.3, 0.0), (1180, 490, 1.4, 0.05)),
                (3.4, 5.5, (260, 700, 1.4, 0.0), (300, 700, 1.4, 0.04)),
                (5.5, 9.0, (700, 560, 1.1, 0.0), (800, 580, 1.2, 0.08)),
                (9.0, 12.9, (1700, 720, 1.15, 0.0), (1640, 720, 1.25, 0.06)),
                (12.9, 17.8, (1152, 648, 1.05, 0.0), (1152, 648, 1.12, 0.05)),
                (17.8, 24.4, (1950, 720, 1.8, 0.0), (1950, 720, 2.0, 0.05)),
                (24.4, 28.0, (1900, 720, 1.5, 0.0), (1850, 720, 1.6, 0.04)),
                (28.0, 30.9, (1700, 720, 1.2, 0.0), (1500, 720, 1.3, 0.06)),
                (30.9, 32.8, (1700, 690, 2.1, 0.0), (1700, 690, 2.3, 0.04)),
                (32.8, 37.3, (1200, 500, 1.25, 0.0), (1290, 700, 1.7, 0.06)),
                (37.3, 40.2, (1300, 720, 2.2, 0.0), (1310, 720, 2.35, 0.05)),
                (40.2, 43.5, (1400, 800, 3.0, 0.0), (1400, 800, 3.3, 0.04)),
                (43.5, 48.5, (1550, 760, 1.3, 0.0), (1420, 760, 1.4, 0.05)),
                (48.5, 54.4, (1400, 770, 2.3, 0.0), (1410, 770, 2.5, 0.03)),
                (54.4, 59.4, (1180, 500, 1.3, 0.0), (1180, 520, 1.45, 0.06)),
                (59.4, 64.8, (1450, 760, 2.1, 0.0), (1450, 760, 2.3, 0.04)),
                (64.8, 70.3, (1180, 500, 1.2, 0.0), (1180, 520, 1.25, 0.04)),
                (70.3, 71.8, (1450, 700, 1.3, 0.0), (1300, 700, 1.3, 0.05)),
                (71.8, 75.2, (350, 640, 1.5, 0.0), (330, 640, 1.65, 0.05)),
                (75.2, 77.8, (1190, 650, 1.6, 0.0), (1190, 650, 1.7, 0.04)),
                (77.8, 88.8, (900, 700, 1.2, 0.0), (300, 700, 1.3, 0.05)),
                (88.8, 92.0, (1152, 648, 1.0, 0.0), (1152, 648, 1.06, 0.05)),
                (92.0, 96.0, (1480, 700, 1.8, 0.0), (1480, 700, 1.95, 0.04)),
                (96.0, 99.0, (1450, 800, 2.6, 0.0), (1450, 800, 2.8, 0.04)),
                (99.0, 100.0, (1300, 650, 1.3, 0.0), (1300, 650, 1.35, 0.04)),
                (100.0, 103.6, (1480, 640, 2.4, 0.0), (1480, 640, 2.7, 0.05)),
                (103.6, 108.9, (1075, 640, 2.0, 0.0), (1075, 640, 2.2, 0.05)),
                (108.9, 113.0, (1000, 700, 1.25, 0.0), (1050, 700, 1.4, 0.06)),
                (113.0, 127.5, (1180, 620, 1.6, 0.0), (1180, 640, 1.75, 0.06)),
                (127.5, 133.0, (1050, 690, 1.7, 0.0), (1050, 690, 1.8, 0.04)),
                (133.0, 148.0, (1180, 680, 1.9, 0.0), (1180, 690, 2.1, 0.06)),
                (148.0, 153.8, (1100, 690, 2.3, 0.0), (1150, 690, 2.5, 0.05))),
    actors=[LONA6, *SOFA6, NOLA6A, NOLA6B, NOLA6C, DUDA6C, PAI6,
            dict(layer="sala_sofa_frente"),
            dict(desenho="poeira2", x=(500, 1700), de=5.6, ate=8.8),
            dict(desenho="lagrimas", ator=10, de="w:chorar"),
            # insertos: o relógio da cozinha, o quarto dos pais (Duda e Nola atrás da porta; o armário), a manhã na sala
            dict(desenho="painel", img="cozinha_rel", de=12.9, some=17.7),
            dict(desenho="ponteiros", pos=(1152, 440, 220), hora=[(0, (4, 12)), (16.4, (5, 30))], de=12.9, some=17.7),
            dict(desenho="painel", img="pais_full", de=71.8, some=75.2),
            A(DUDA, 420, 1150, 620, [(0, "stand")], mood="worried", looks=[(0, -1.0)], de=71.8, some=75.2),
            A(NOLA, 330, 1130, 470, [(0, "stand")], mood="sad", looks=[(0, -1.0)], de=71.8, some=75.2),
            dict(desenho="painel", img="vao_armario", de=88.8, some=103.6),
            A(PAI, 1480, 1150, 640, [(0, "ajoelha"), (96.1, "ajoelha_a"), *VAIVEM(96.2, 98.5, "ajoelha_b", "ajoelha_a", 0.35), (98.6, "ajoelha"), (100.1, "hands_face"), (102.0, "ajoelha")],
              mood="calm", moods=[(100.1, "worried"), (101.85, "happy")], prop="pasta_caneta", prop_from=93.5, prop_until=99.4, de=88.8, some=103.6, look=0.0),
            A(DUDA, 400, 1400, 900, [(0, "stand")], mood="worried", looks=[(0, 0.9)], de=88.8, some=103.6),
            dict(desenho="brilho", pos=(560, 690), r=190, cor=(255, 200, 140), k=0.35, de=88.8, ate=103.6),
            dict(desenho="painel", img="vao_frente", de=88.8, some=103.6),
            dict(desenho="painel", img="pais_full", de=103.6, some=108.9),
            A(DUDA, 1075, 1085, 580, [(0, "stand")], mood="worried", looks=[(0, 0.4)], de=103.6, some=108.9),
            dict(desenho="painel", img="sala_manha", de=108.9),
            A(DUDA, 300, 1170, 620, [(0, "stand"), (127.8, "esfrega_a"), *VAIVEM(127.9, 129.5, "esfrega_a", "esfrega_b"), (129.7, "stand")], costas=True, mood="worried",
              de=108.9, walk=(109.4, 113.0, FX(300), FX(830))),
            dict(desenho="nome_vidro", box=C.SA_JANELA, fog=[(108.9, 0.0), (115.0, 0.0), (117.0, 0.55), (153.8, 0.6)], respira=(1010, 700), respira_de="w:Inteiro",
                 letras=[dict(txt="CAÍQUE", t0=122.1, t1=124.4, cx=1180, cy=640, tam=70, seed=3, some=130.0),
                         dict(txt="DU", t0=125.4, t1=127.3, cx=1180, cy=730, tam=50, seed=5, some=130.0, t_letras=[(125.4, 126.3), (126.4, 127.3)]),
                         dict(txt="CAÍQUE", t0=133.3, t1=137.0, cx=1180, cy=640, tam=70, seed=3, some=143.9),
                         dict(txt="DU", t0=137.2, t1=139.4, cx=1180, cy=730, tam=50, seed=5, some=143.9, t_letras=[(137.2, 138.2), (138.3, 139.4)]),
                         dict(txt="DUDA", t0=143.9, t1=147.3, cx=1180, cy=690, tam=110, seed=9, tilt=9,
                              t_letras=[(143.9, 144.65), (144.7, 145.4), (145.4, 146.1), (146.2, 147.3)])],
                 limpa=(127.9, 129.4))])

# ------------------------------------------------------------------ 7: a pasta (151,7 s) — rua de dia (inserto), quarto dos pais à noite
PX = 2060                                  # onde Duda para na frente do guarda-roupa
DUDA7A = A(DUDA, 170, 1150, 620, [(0, "stand"), (27.0, "reach"), (30.9, "agacha"), (34.4, "stand")], costas=True, mood="worried", de=22.3, some=34.6,
           walk=(22.5, 26.8, FX(170), FX(PX)))
DUDA7B = A(DUDA, 1700, 1063, 620, [(0, "stand"), (35.8, "sit"), (116.5, "cobre_boca"), (119.0, "sit")], mood="worried", looks=[(0, 0.3), (35.8, 0.0)],
           moods=[(130.8, "sad")], de=34.6, some=141.6,
           mov=[(34.6, FX(PX), FY(1150), 620), (35.8, FX(1700), FY(1063), 620)], passos=(34.7, 35.7))
DUDA7C = A(DUDA, 1700, 1063, 620, [(0, "hug")], costas=True, mood="calm", de=141.6, mov=[(141.6, FX(1700), FY(1063), 620), (142.3, FX(1700), FY(1150), 620),
                                                                                      (144.4, FX(PX), FY(1150), 620)], passos=(142.4, 144.4))
MAE7 = A(MAE_T, 235, 1110, 680, [(0, "stand")], mood="calm", noblink=False, looks=[(0, 0.9), (128.0, 0.0)], de=120.6)
VISUAL[7] = dict(
    bg="pais", tensao=0.75, foco=0,
    cam25=corta((0, 4.4, (1000, 640, 1.1, 0.0), (1050, 640, 1.2, 0.04)),
                (4.4, 7.3, (990, 520, 1.5, 0.0), (1010, 540, 1.6, 0.04)),
                (7.3, 12.1, (520, 780, 1.7, 0.0), (560, 780, 1.8, 0.04)),
                (12.1, 19.1, (1730, 720, 2.2, 0.0), (1730, 715, 2.5, 0.04)),
                (19.1, 22.3, (1900, 640, 1.2, 0.0), (1850, 640, 1.2, 0.04)),
                (22.3, 27.0, (1100, 680, 1.1, 0.0), (1850, 700, 1.25, 0.04)),
                (27.0, 30.9, (2150, 600, 1.8, 0.0), (2150, 620, 2.0, 0.04)),
                (30.9, 34.9, (2190, 950, 2.4, 0.0), (2190, 950, 2.6, 0.03)),
                (34.9, 38.4, (1700, 720, 1.6, 0.0), (1700, 720, 1.7, 0.04)),
                (38.4, 45.8, (1700, 700, 1.9, 0.0), (1700, 700, 2.1, 0.05)),
                (45.8, 53.8, (1152, 648, 1.05, 0.0), (1152, 648, 1.12, 0.04)),
                (53.8, 55.4, (1700, 700, 1.9, 0.0), (1700, 700, 2.1, 0.04)),
                (55.4, 61.2, (1152, 648, 1.1, 0.0), (1152, 648, 1.2, 0.04)),
                (61.2, 64.2, (1700, 650, 2.1, 0.0), (1700, 650, 2.3, 0.04)),
                (64.2, 72.0, (1150, 648, 1.05, 0.0), (1150, 648, 1.12, 0.04)),
                (72.0, 77.0, (1150, 430, 1.5, 0.0), (1150, 440, 1.55, 0.04)),
                (77.0, 82.0, (1150, 490, 1.5, 0.0), (1150, 500, 1.55, 0.04)),
                (82.0, 87.2, (1150, 560, 1.5, 0.0), (1150, 570, 1.55, 0.04)),
                (87.2, 90.6, (1700, 650, 1.9, 0.0), (1700, 650, 2.1, 0.04)),
                (90.6, 96.5, (1150, 648, 1.1, 0.0), (1150, 648, 1.0, 0.04)),
                (96.5, 101.8, (1150, 610, 1.55, 0.0), (1150, 620, 1.6, 0.04)),
                (101.8, 105.2, (1700, 640, 2.0, 0.0), (1700, 640, 2.2, 0.04)),
                (105.2, 109.6, (1150, 610, 1.7, 0.0), (1150, 610, 1.75, 0.04)),
                (109.6, 113.0, (1150, 648, 1.05, 0.0), (1150, 648, 1.1, 0.04)),
                (113.0, 116.4, (1150, 700, 1.65, 0.0), (1150, 710, 1.7, 0.04)),
                (116.4, 120.5, (1700, 700, 2.0, 0.0), (1700, 700, 2.1, 0.04)),
                (120.5, 128.6, (1000, 660, 1.12, 0.0), (1000, 660, 1.18, 0.04)),
                (128.6, 130.8, (170, 620, 2.3, 0.0), (190, 620, 2.45, 0.03)),
                (130.8, 141.1, (1700, 650, 2.0, 0.0), (1700, 650, 2.3, 0.05)),
                (141.1, 142.5, (1700, 720, 1.6, 0.0), (1750, 720, 1.5, 0.03)),
                (142.5, 147.0, (1900, 700, 1.3, 0.0), (2150, 680, 1.5, 0.05)),
                (147.0, 151.7, (1150, 660, 1.0, 0.0), (1150, 660, 1.04, 0.04))),
    actors=[dict(desenho="lona", box=C.PA_JANELA, seed=70, luz=[(0, 0.3)], sombra=None),
            dict(desenho="brilho", pos=(1944, 600), r=300, cor=(255, 190, 110), k=0.8, de="w:abajur"),
            dict(desenho="armario", abre=[(0, 0.0), (26.8, 0.0), (27.6, 1.0)], pasta=[(28.0, 34.4), (144.5, 153.0)]),
            DUDA7A, DUDA7B, DUDA7C, MAE7,
            dict(desenho="pasta_colo", ator=4, de=35.0, abre=35.8, fecha=141.0, ate=142.2),
            # inserto: a rua de dia, a mudança, o carro
            dict(desenho="painel", img="rua_dia", some=19.1),
            A(PAI_C, 470, 1085, 560, [(0, "stand")], mood="sad", drained=True, noblink=True, looks=[(0, 0.5)], some=19.1),
            A(MAE_C, 650, 1085, 520, [(0, "stand")], mood="sad", drained=True, noblink=True, looks=[(0, 0.5)], some=19.1),
            A(CAIQUE, 1730, 902, 250, [(0, "stand")], costas=True, costas_ate="w:olhou", mood="calm", drained=True, noblink=True, corte_y=748, some=19.1),
            dict(desenho="painel", img="rua_carro_frente", some=19.1),
            dict(desenho="painel", img="rua_dia", de=999, some=1000),
            # os recortes e a folha de caderno (intercalados com a Duda lendo)
            *[dict(desenho="pasta", modo="recortes", de=d0, some=d1) for d0, d1 in ((45.8, 53.8), (55.4, 61.2))],
            *[dict(desenho="pasta", modo="folha", de=d0, some=d1, tinta_fresca=True, h1=68.5, h2=70.0,
                   linhas=[(72.3, "Seu Anselmo, 2003", "Dona Maddie curada"), (77.2, "Rita, 1998", "o concurso do rádio"),
                           (82.2, "Zé do Posto, 2011", "o poço do Toles deu água"), (96.8, "Casa do Anselmo, 11 de março", "a Nola respirou sozinha."),
                           (114.4, "Caíque", "")])
              for d0, d1 in ((64.2, 87.2), (90.6, 101.8), (105.2, 116.4))]])


# ------------------------------------------------------------------ 8: o que vem depois do último tom (73,5 s)
LONA8 = LONA(7, luz=[(0, 0.3), (38.5, 0.3), (39.6, 0.9)], cad=[(0, "fechado")],
             sombra=[(0, 1.6, 0.0, 1.0, 0.0), (39.8, 1.6, 0.0, 1.0, 0.0), (43.0, 1.0, 0.0, 1.0, 0.0), (50.0, 0.84, 0.0, 1.0, 0.0), (58.5, 0.55, 0.0, 1.0, 0.0),
                     (60.8, 0.2, 0.0, 1.0, 0.0), (62.0, 0.2, 0.0, 1.0, 0.0), (63.2, 0.2, 0.12, 1.0, 1.0), (73.5, 0.2, 0.12, 1.0, 1.0)])
POSES["sit_ouve"] = dict(lean=0, tilt=14, la=(-40, 95), ra=(40, -95), ll=(-12, 0), rl=(12, 0))
VISUAL[8] = dict(
    bg="sala", tensao=0.85, foco=0, cta_short="w:Você", cta_txt=("VOCÊ", "OLHARIA?"), cta_y=330, cta_x=0.3,
    cam25=corta((0, 7.7, (600, 700, 1.15, 0.0), (640, 700, 1.2, 0.04)),
                (7.7, 12.7, (1400, 720, 1.3, 0.0), (1100, 720, 1.4, 0.04)),
                (12.7, 16.6, (700, 820, 1.8, 0.0), (700, 820, 1.95, 0.04)),
                (16.6, 19.9, (1000, 780, 1.6, 0.0), (1000, 780, 1.8, 0.04)),
                (19.9, 23.2, (1760, 640, 1.5, 0.0), (1740, 640, 1.6, 0.04)),
                (23.2, 30.6, (1700, 700, 1.2, 0.0), (1500, 720, 1.3, 0.05)),
                (30.6, 33.0, (1000, 880, 1.5, 0.0), (900, 900, 1.6, 0.04)),
                (33.0, 39.3, (1000, 930, 1.8, 0.0), (1000, 950, 1.95, 0.04)),
                (39.3, 46.0, (1330, 520, 1.25, 0.0), (1350, 530, 1.3, 0.04)),
                (46.0, 52.0, (1500, 560, 1.6, 0.0), (1550, 580, 1.75, 0.05)),
                (52.0, 58.4, (1450, 540, 1.5, 0.0), (1420, 540, 1.6, 0.05)),
                (58.4, 66.5, (1200, 480, 1.25, 0.0), (1150, 500, 1.5, 0.06)),
                (66.5, 73.5, (1050, 780, 1.1, 0.0), (1050, 780, 1.12, 0.04))),
    actors=[LONA8,
            dict(desenho="chaveiro_mesa", pos=(1180, 1032)),
            A(NOLA, 840, 1150, 470, [(0, "stand")], eyes_at=0.05, deitada=90, mood="calm"),
            A(MAE, 1900, S_FEET(700), 700, [(0, "sit_ouve")], mood="scared", looks=[(0, -0.8)], noblink=True),
            A(DUDA, 1720, S_FEET(620), 620, [(0, "sit_ouve"), (45.0, "sit"), (66.4, "sit")], mood="worried", moods=[(39.5, "scared"), (46.0, "terrified"), (66.4, "scared")],
              looks=[(0, -0.8), (66.4, 0.0)], noblink=True),
            dict(layer="sala_sofa_frente"),
            dict(layer="sala25_frente", d25=0.62),
            # inserto: a rua à tarde, a nova família e o pai com a caçarola e a pasta
            dict(desenho="painel", img="rua_tarde", some=19.9),
            A(PAI_N, 300, 905, 400, [(0, "stand")], mood="calm", some=19.9),
            A(MAE_N, 450, 905, 380, [(0, "stand")], mood="calm", looks=[(0, 0.4)], some=19.9),
            A(MENINA, 860, 868, 235, [(0, "stand")], mood="worried", looks=[(0, 0.9)], noblink=True, some=19.9),
            A(PAI, 2050, 1020, 470, [(0, "hug"), (16.7, "hug")], mood="calm", looks=[(0, -0.6)], some=19.9, moods=[(16.7, "happy")],
              mov=[(0, FX(2050), FY(1020), 470), (7.8, FX(2050), FY(1020), 470), (16.2, FX(1000), FY(1000), 470)]),
            dict(desenho="cacarola", ator=11, some=19.9)])
