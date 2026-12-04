# -*- coding: utf-8 -*-
"""IMAGEM do episódio "Trinta e oito entraram", Short 1080x1920, cenário 2.5D do pátio da escola (cenas.py).

VISUAL = {cena: dict(bg=..., cam25=[...], foco=..., actors=[...], tensao=..., ...)}   (cena = a mesma chave de falas.FALAS)
  bg           "patio" (fim de tarde, postes acesos) | "noite" (postes apagados; a luz que volta é o desenho 'luzes')
  cam25        (deixa, cx, cy, zoom, avanço) em px do plano dos bonecos (1296x2304). Cortes secos = dois keyframes a 0,01 s
  foco         0 tudo nítido .. 1 fundo desfocado
Desenhos novos (registrados em DESENHOS): sombras (sombra comprida no chão, a do Extra cai pro lado contrário), luzes (poças dos
postes, ligam/desligam), apagao (o escuro por cima de tudo), balanca (o ramo que balança no alto), diario (cartão do diário de
classe / da prancheta no chão), prancheta (a prancheta caída), fila39 (a fila de 39 com etiquetas), balao (a fala do Extra),
banner (SEGUE O CASO ASSOMBRADO).
Posições do pátio: fila na frente (pés y=1960, h=440) com o Extra no fim, fila de trás (y=1780, h=380); Marta de costas à esquerda.
Confira com: python ep.py --frames (quadros em build/frames/)."""
import math

import numpy as np

from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO, POSES, font, text_img...)
from motor import _fx, _fy, _alpha

import cenas as C
from cast import (LEO, LEO_SEM21, EXTRA, MARTA, DAVI, YASMIN, T1, T2, T3, T4, T5)

TITULO = dict(linhas=("SIMULACRO · 17:40", "38 ENTRARAM", "37 RESPONDEM"), fundo="patio_fundo")

LUZ_BG = dict(patio=((1.0, 0.98, 1.1), (0.72, 0.75, 0.94), -1, (255, 190, 120)),
              noite=((0.82, 0.86, 1.04), (0.56, 0.6, 0.86), -1, (150, 180, 255)))

# a cabeça do Extra virando devagar (só a cabeça, o corpo não se mexe): passos pequenos de inclinação
for _i, _t in enumerate((-6, -13, -20, -27)):
    POSES[f"vira{_i + 1}"] = dict(lean=0, tilt=_t, la=(-8, -4), ra=(8, 4), ll=(-5, 0), rl=(5, 0))
POSES["agacha_perto"] = dict(lean=21, tilt=8, la=(-20, 40), ra=(70, 25), ll=(-6, 0), rl=(6, 0))      # Marta se inclina até o nível dele (de pé, pés no chão)


def _tt(sh, c):
    return cue(sh, c)


# =============================================================================================================== desenhos
_CACHE = {}


def d_sombras(w, sh, a, t):
    """sombra comprida no chão de cada pessoa (a luz do poste vem da esquerda); dir=-1 cai pro lado contrário (a do Extra)"""
    key = ("somb", repr(a["lista"]))
    if key not in _CACHE:
        lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for x, y, h, dr in a["lista"]:
            L = 0.95 * h
            d.polygon([(x - 0.1 * h, y - 0.006 * h), (x + 0.1 * h, y + 0.012 * h), (x + dr * L, y + 0.06 * h), (x + dr * L * 0.98, y - 0.03 * h)],
                      fill=(6, 8, 26, 118))
        _CACHE[key] = lay.filter(ImageFilter.GaussianBlur(6))
    w.alpha_composite(_CACHE[key])


def _luz_poste(i):
    key = ("luz", i)
    if key not in _CACHE:
        lx, ly, pe = C.PA_LAMP[i]
        x0, x1, y0, y1 = int(lx - 520), int(lx + 520), int(ly - 160), int(pe + 330)
        x0 = max(0, x0)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        al = (np.exp(-(((xx - lx) / 130) ** 2 + ((yy - ly) / 130) ** 2)) * 0.5
              + np.exp(-(((xx - lx) / 240) ** 2 + ((yy - (ly + 90)) / 340) ** 2)) * 0.15
              + np.exp(-(((xx - lx) / 340) ** 2 + ((yy - (pe + 70)) / 120) ** 2)) * 0.36)
        cone = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(cone).polygon([(lx - 28 - x0, ly - y0), (lx + 28 - x0, ly - y0), (lx + 270 - x0, pe + 40 - y0), (lx - 270 - x0, pe + 40 - y0)], fill=34)
        al = al + np.asarray(cone.filter(ImageFilter.GaussianBlur(16)), np.float32) / 255
        al = np.clip(al, 0, 0.85)
        arr = np.zeros(al.shape + (4,), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 255, 192, 104
        arr[..., 3] = (al * 255).astype(np.uint8)
        im = Image.fromarray(arr, "RGBA")
        ImageDraw.Draw(im).ellipse((lx - 38 - x0, ly - 12 - y0, lx + 38 - x0, ly + 10 - y0), fill=(255, 238, 190, 255))
        _CACHE[key] = (im, x0, y0)
    return _CACHE[key]


def d_luzes(w, sh, a, t):
    """as luzes dos postes por cima do pátio escuro: a["on"] = {poste: [(t0, t1), ...]} (os postes ligam e desligam; zumbido leve)"""
    for i, ivs in a["on"].items():
        k = 0.0
        for t0, t1 in ivs:
            if cue(sh, t0) <= t < cue(sh, t1):
                k = 1.0
        if k:
            k *= 0.93 + 0.07 * math.sin(t * 43 + i * 2) * (0.6 + 0.4 * math.sin(t * 7.3))
            im, x0, y0 = _luz_poste(i)
            w.alpha_composite(_alpha(im, k), (x0, y0))


def d_apagao(w, sh, a, t):
    """o escuro por cima de tudo: a["escuro"] = [(t0, t1, alfa), ...] (o luar azul ainda deixa ver os vultos)"""
    al = 0.0
    for t0, t1, v in a["escuro"]:
        if cue(sh, t0) <= t < cue(sh, t1):
            al = max(al, v)
    if al > 0:
        al *= 0.97 + 0.03 * math.sin(t * 31)
        w.alpha_composite(Image.new("RGBA", w.size, (3, 6, 22, int(al))))


def d_balanca(w, sh, a, t):
    """o ramo carregado de folhas no alto do quadro balançando (gira em torno de onde nasce no tronco, vento que varia)"""
    key = ("ramo",)
    if key not in _CACHE:
        im = Image.open(os.path.join(BG, "patio_ramo.png")).convert("RGBA")
        ox, oy = map(int, open(os.path.join(BG, "patio_ramo.txt")).read().split())
        pad = 140
        big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
        big.alpha_composite(im, (pad, pad))
        _CACHE[key] = (big, ox - pad, oy - pad)
    big, ox, oy = _CACHE[key]
    ang = 1.6 * math.sin(t * 0.95) + 0.9 * math.sin(t * 2.3 + 1.1) + 0.5 * math.sin(t * 5.1)
    ax, ay = 1250 - ox, 40 - oy
    rot = big.rotate(ang, center=(ax, ay), resample=Image.BILINEAR)
    X0, Y0 = max(0, ox), max(0, oy)
    w.alpha_composite(rot.crop((X0 - ox, Y0 - oy, min(big.width, w.width - ox), big.height)), (X0, Y0))


def _ink_check(d, x, y, s, cor, wd):
    d.line([(x - s * 0.5, y), (x - s * 0.1, y + s * 0.4), (x + s * 0.6, y - s * 0.5)], fill=cor, width=wd, joint="curve")


def _papel(modo):
    """o cartão do close: prancheta de madeira, folha do diário (linhas 33..38), tinta azul; no modo 'chao' está suja de terra"""
    key = ("papel", modo)
    if key in _CACHE:
        return _CACHE[key]
    Wc, Hc = 940, 1440
    rng = np.random.default_rng(3 if modo == "chamada" else 4)
    base = np.zeros((Hc, Wc, 3), np.float32) + np.array((150, 100, 58), np.float32)
    veio = np.sin(np.arange(Hc, dtype=np.float32)[:, None] / 6.0 + rng.random((Hc // 40 + 2, Wc // 200 + 2)).repeat(40, 0).repeat(200, 1)[:Hc, :Wc] * 4) * 0.5 + 0.5
    base *= (0.86 + 0.18 * veio)[..., None]
    if modo == "chao":
        base *= 0.78
        base += np.array((10, 14, 30), np.float32)
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    sh_ = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh_).rectangle((78, 150, 886, 1350), fill=(0, 0, 0, 150))
    im.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(14)), (10, 14))
    pap = np.zeros((1200, 808, 3), np.float32) + (np.array((246, 240, 216), np.float32) if modo == "chamada" else np.array((226, 218, 190), np.float32))
    mancha = np.asarray(Image.fromarray((rng.random((12, 8)) * 255).astype(np.uint8)).resize((808, 1200), Image.BICUBIC), np.float32) / 255
    pap *= (0.93 + 0.1 * mancha)[..., None]
    pap *= np.linspace(1.04, 0.9, 1200, dtype=np.float32)[:, None, None]
    papel = Image.fromarray(np.clip(pap, 0, 255).astype(np.uint8)).convert("RGBA")
    pd = ImageDraw.Draw(papel)
    azul, verm = (34, 48, 120, 255), (206, 28, 34, 255)
    pd.line((70, 0, 70, 1200), fill=(220, 90, 90, 190), width=3)                                   # margem vermelha
    pd.text((404, 62), "DIÁRIO DE CLASSE", font=font("Bold", 44), fill=(60, 60, 80, 255), anchor="mm")
    pd.text((404, 112), "8º ANO B · CHAMADA", font=font("SemiBold", 30), fill=(90, 90, 110, 255), anchor="mm")
    linhas_ = (("33", "Murilo"), ("34", "Vitor"), ("35", "Bruna"), ("36", "Rafael"), ("37", "Yasmin"), ("38", ""))
    for k, (n, nome) in enumerate(linhas_):
        y = 220 + k * 160
        pd.line((20, y + 70, 790, y + 70), fill=(150, 170, 210, 255), width=3)
        pd.text((120, y), n, font=font("Bold", 62), fill=azul, anchor="lm")
        if nome:
            pd.text((226, y + 4), nome, font=font("SemiBold", 66), fill=azul, anchor="lm")
            if n != "37":
                _ink_check(pd, 700, y, 46, azul, 7)
    im.alpha_composite(papel, (66, 140))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((300, 40, 640, 200), 22, fill=(168, 170, 178, 255), outline=(40, 40, 46, 255), width=5)                      # presilha
    d.rounded_rectangle((330, 20, 610, 110), 30, fill=(196, 198, 206, 255), outline=(40, 40, 46, 255), width=5)
    d.rectangle((20, 20, Wc - 20, Hc - 20), outline=(60, 40, 24, 255), width=8)
    if modo == "chao":                                                                                    # terra, folhas e pedrinhas na borda
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for _ in range(140):
            x, y, r = rng.uniform(0, Wc), rng.uniform(0, Hc), rng.uniform(4, 16)
            od.ellipse((x, y, x + r, y + r * 0.7), fill=(86, 70, 52, int(rng.uniform(80, 200))))
        od.polygon([(760, 1290), (900, 1210), (880, 1330)], fill=(150, 100, 40, 230))
        im.alpha_composite(ov.filter(ImageFilter.GaussianBlur(1.5)))
    _CACHE[key] = im
    return im


def d_diario(w, sh, a, t):
    """close do diário de classe: a["modo"] = 'chamada' (a 37 responde) ou 'chao' (a 38ª linha escrita em vermelho, sem nome).
    a["x0"], a["y0"] = canto da folha no plano; t_ok = quando a tinta nova aparece"""
    im = _papel(a["modo"]).copy()
    d = ImageDraw.Draw(im)
    azul, verm = (34, 48, 120, 255), (206, 28, 34, 255)
    t0 = cue(sh, a["t_ok"])
    u = (t - t0) / 0.5
    y37, y38 = 140 + 220 + 4 * 160, 140 + 220 + 5 * 160
    if a["modo"] == "chamada":
        if u > 0:
            _ink_check(d, 766, y37, 46, azul, 7)
        # a caneta vermelha vai cercando a linha da Yasmin enquanto a Marta chama
        k = ease((t - (t0 - 1.0)) / 0.9)
        if k > 0:
            d.arc((190, y37 - 56, 700, y37 + 62), 200, 200 + 330 * k, fill=verm, width=7)
    else:
        _ink_check(d, 766, y37, 46, azul, 7)
        if u > 0:
            k = ease(u)
            esc = 1.35 - 0.35 * k
            tx = text_img("38", font("Black", int(104 * esc)), (206, 28, 34), shadow=False)
            paste_center(im, tx, 190, y38 + 4, min(1.0, k * 1.5))
            d.line((260, y38 + 66, 260 + 440 * ease(u * 1.4), y38 + 70), fill=verm, width=8)                # risco no lugar do nome
            for j in range(4):
                xx = 300 + j * 96
                d.line((xx, y38 + 8, xx + 60 * ease(u * 1.6 - j * 0.2), y38 + 40), fill=verm, width=5)
    w.alpha_composite(im, (a["x0"], a["y0"]))


def d_prancheta(w, sh, a, t):
    """a prancheta caída no chão onde a Marta estava (pequena, vista de cima, com o diário aberto)"""
    key = ("pr",)
    if key not in _CACHE:
        S = 3
        im = Image.new("RGBA", (200 * S, 240 * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(30 * S, 30 * S), (170 * S, 22 * S), (182 * S, 218 * S), (18 * S, 226 * S)], fill=(0, 0, 0, 120))
        im = im.filter(ImageFilter.GaussianBlur(5 * S))
        d = ImageDraw.Draw(im)
        d.polygon([(22 * S, 18 * S), (170 * S, 10 * S), (178 * S, 210 * S), (14 * S, 218 * S)], fill=(150, 100, 58, 255), outline=(40, 26, 16, 255), width=2 * S)
        d.polygon([(34 * S, 42 * S), (160 * S, 36 * S), (166 * S, 198 * S), (28 * S, 204 * S)], fill=(244, 238, 214, 255))
        for k in range(6):
            y = 62 + k * 22
            d.line((42 * S, (y + 1) * S, (150 - (k % 3) * 14) * S, (y - 3) * S), fill=(40, 54, 130, 255), width=2 * S)
        d.line((42 * S, 192 * S, 150 * S, 188 * S), fill=(206, 28, 34, 255), width=4 * S)
        d.polygon([(70 * S, 6 * S), (122 * S, 4 * S), (122 * S, 30 * S), (70 * S, 32 * S)], fill=(176, 178, 186, 255), outline=(40, 40, 46, 255), width=2 * S)
        _CACHE[key] = im.resize((200, 240), Image.LANCZOS).rotate(-14, expand=True, resample=Image.BICUBIC)
    im = _CACHE[key]
    w.alpha_composite(im, (int(a["pos"][0] - im.width / 2), int(a["pos"][1] - im.height / 2)))


def _crianca(S, h, skin, hair_col, hair, tom, olhos="calm", boca="calm"):
    """um aluno de longe, em silhueta de luar (boneco palito simplificado), desenhado em escala S e reduzido"""
    Hs = h * S
    Wc, Hc = int(Hs * 0.7), int(Hs * 1.1)
    im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(3, int(Hs * 0.016))
    cx, fy = Wc / 2, Hs * 1.05
    r = Hs * 0.2
    hy = fy - Hs * 0.79
    L = (16, 12, 14, 255)
    for sx in (-1, 1):
        d.line((cx + sx * Hs * 0.04, fy - Hs * 0.25, cx + sx * Hs * 0.06, fy - Hs * 0.03), fill=L, width=lw)
        d.ellipse((cx + sx * Hs * 0.06 - Hs * 0.045, fy - Hs * 0.045, cx + sx * Hs * 0.06 + Hs * 0.05, fy), fill=(230, 230, 236, 255), outline=L, width=max(1, lw // 2))
    d.polygon([(cx - Hs * 0.135, fy - Hs * 0.3), (cx + Hs * 0.135, fy - Hs * 0.3), (cx + Hs * 0.13, fy - Hs * 0.2), (cx - Hs * 0.13, fy - Hs * 0.2)], fill=(30, 38, 90, 255), outline=L)
    d.polygon([(cx - Hs * 0.085, hy + r * 1.0), (cx + Hs * 0.085, hy + r * 1.0), (cx + Hs * 0.14, fy - Hs * 0.28), (cx - Hs * 0.14, fy - Hs * 0.28)], fill=(236, 236, 232, 255), outline=L)
    for sx in (-1, 1):
        d.line((cx + sx * Hs * 0.085, hy + r * 1.15, cx + sx * Hs * 0.14, fy - Hs * 0.3), fill=L, width=lw)
    d.ellipse((cx - r, hy - r, cx + r, hy + r), fill=skin, outline=L, width=lw)
    if hair == "pony":
        d.ellipse((cx + r * 0.7, hy - r * 0.8, cx + r * 1.5, hy + r * 0.4), fill=hair_col, outline=L)
    d.chord((cx - r * 1.04, hy - r * 1.1, cx + r * 1.04, hy + r * 0.1), 180, 360, fill=hair_col, outline=L, width=lw)
    if hair == "long":
        d.rectangle((cx - r * 1.05, hy - r * 0.4, cx - r * 0.8, hy + r * 1.2), fill=hair_col)
        d.rectangle((cx + r * 0.8, hy - r * 0.4, cx + r * 1.05, hy + r * 1.2), fill=hair_col)
    ex = r * 0.38
    if olhos == "grin":
        for sx in (-1, 1):
            d.ellipse((cx + sx * ex - r * 0.17, hy - r * 0.24, cx + sx * ex + r * 0.17, hy + r * 0.12), fill=(250, 250, 240, 255), outline=L, width=max(1, lw // 2))
            d.ellipse((cx + sx * ex - r * 0.06, hy - r * 0.14, cx + sx * ex + r * 0.06, hy + r * 0.0), fill=L)
        d.chord((cx - r * 0.7, hy + r * 0.05, cx + r * 0.7, hy + r * 0.8), 0, 180, fill=(40, 8, 12, 255), outline=L, width=max(1, lw // 2))
        for k in range(8):
            tx = cx - r * 0.6 + k * r * 0.17
            d.polygon([(tx, hy + r * 0.4), (tx + r * 0.1, hy + r * 0.4), (tx + r * 0.05, hy + r * 0.56)], fill=(246, 242, 228, 255))
    else:
        for sx in (-1, 1):
            if olhos == "medo":
                d.ellipse((cx + sx * ex - r * 0.2, hy - r * 0.26, cx + sx * ex + r * 0.2, hy + r * 0.14), fill=(250, 250, 244, 255), outline=L, width=max(1, lw // 2))
                d.ellipse((cx + sx * ex - r * 0.06, hy - r * 0.14, cx + sx * ex + r * 0.06, hy - r * 0.02), fill=L)
            else:
                d.ellipse((cx + sx * ex - r * 0.07, hy - r * 0.14, cx + sx * ex + r * 0.07, hy + r * 0.02), fill=L)
        if boca == "medo":
            d.ellipse((cx - r * 0.12, hy + r * 0.42, cx + r * 0.12, hy + r * 0.7), fill=(60, 14, 20, 255), outline=L, width=max(1, lw // 2))
        else:
            d.line((cx - r * 0.22, hy + r * 0.5, cx + r * 0.22, hy + r * 0.5), fill=L, width=max(2, lw // 2))
    # luar: tudo mais escuro e azulado, com uma borda de luz do lado esquerdo
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] *= np.array(tom, np.float32)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    return out.resize((int(Wc / S), int(Hc / S)), Image.LANCZOS), cx / S, fy / S


_PESSOAS = (((246, 214, 188), (92, 62, 36), "short"), ((212, 160, 122), (30, 22, 20), "long"), ((120, 82, 58), (18, 14, 12), "short"),
            ((236, 198, 164), (150, 96, 44), "pony"), ((166, 116, 84), (26, 20, 18), "short"), ((244, 208, 176), (70, 44, 34), "long"),
            ((104, 70, 50), (16, 12, 12), "pony"), ((226, 184, 148), (60, 40, 28), "short"))
# a fila de 39: 4 fileiras (de trás pra frente); números 1..38 e o Extra (etiqueta 21 também), ao lado do Léo (21)
_FILEIRAS = ((1330, 190, list(range(1, 10))), (1480, 205, list(range(10, 19))),
             (1630, 220, [19, 20, 21, "X", 22, 23, 24, 25, 26, 27]), (1780, 235, list(range(28, 39))))


def _fila_pos():
    out = []
    for fy, h, nums in _FILEIRAS:
        n = len(nums)
        esp = 1296 / n
        for k, num in enumerate(nums):
            out.append((num, 40 + esp * (k + 0.5) + ((fy // 10) % 2) * 6, fy, h))
    return out


def d_fila39(w, sh, a, t):
    """a turma inteira no escuro (38 + o Extra = 39) com etiqueta amarela numerada acima de cada cabeça; as duas '21' piscam"""
    key = ("fila",)
    if key not in _CACHE:
        lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
        S = 3
        for k, (num, x, fy, h) in enumerate(_fila_pos()):
            pele, cab, est = _PESSOAS[(k * 3) % len(_PESSOAS)]
            fund = (0.56, 0.62, 0.9)
            if num == "X":
                spr, ax, ay = _crianca(S, h, (232, 206, 188), (26, 20, 18), "short", fund, "grin")
            elif num == 21:
                spr, ax, ay = _crianca(S, h, (242, 208, 178), (34, 24, 18), "short", fund, "medo", "medo")
            else:
                spr, ax, ay = _crianca(S, h, pele, cab, est, fund)
            sw = Image.new("RGBA", w.size, (0, 0, 0, 0))
            ImageDraw.Draw(sw).ellipse((x - h * 0.22, fy - h * 0.03, x + h * 0.22, fy + h * 0.04), fill=(0, 0, 0, 130))
            lay.alpha_composite(sw.crop((int(x - h * 0.3), int(fy - h * 0.08), int(x + h * 0.3), int(fy + h * 0.1))), (int(x - h * 0.3), int(fy - h * 0.08)))
            lay.alpha_composite(spr, (int(x - ax), int(fy - ay)))
        luar = np.asarray(lay, np.float32)
        _CACHE[key] = lay
    w.alpha_composite(_CACHE[key])
    n_vis = int(max(0.0, t - a.get("t0", 0.3)) / 0.05)
    for k, (num, x, fy, h) in enumerate(_fila_pos()):
        if k >= n_vis:
            break
        txt = "21" if num == "X" else str(num)
        pisca = 1.0
        if txt == "21":
            pisca = 1.0 if int(t * 5 + (0.5 if num == "X" else 0.0)) % 2 == 0 else 0.25
        tg = text_img(txt, font("ExtraBold", 60 if txt == "21" else 44), YELLOW, stroke=3)
        tg = _alpha(tg, pisca * min(1.0, (t - a.get("t0", 0.3) - k * 0.05) / 0.12))
        ty = fy - h * 0.99 - 30
        w.alpha_composite(tg, (int(x - tg.width / 2), int(ty - tg.height / 2)))


def d_balao(w, sh, a, t):
    """balão de fala em vermelho (a fala do Extra com a voz da Marta): aparece na deixa 'de', cabeça do rabinho no ponto 'ponta'"""
    t0 = cue(sh, a["de"])
    k = ease((t - t0) / 0.18)
    if k <= 0:
        return
    texto = a["texto"]
    key = ("balao", texto)
    if key not in _CACHE:
        f = font("ExtraBold", 54)
        tx = text_img(texto, f, (255, 255, 255), shadow=False)
        bw, bh = tx.width + 40, tx.height + 20
        im = Image.new("RGBA", (bw + 40, bh + 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((20, 10, bw + 20, bh + 10), 50, fill=(184, 18, 28, 255), outline=(255, 235, 230, 255), width=7)
        d.polygon([(bw * 0.5, bh + 8), (bw * 0.5 + 60, bh + 8), (bw * 0.5 + 40, bh + 108)], fill=(184, 18, 28, 255), outline=(255, 235, 230, 255))
        d.line((bw * 0.5 + 8, bh + 4, bw * 0.5 + 52, bh + 4), fill=(184, 18, 28, 255), width=10)
        im.alpha_composite(tx, (20 + (bw - tx.width) // 2, 10 + (bh - tx.height) // 2))
        _CACHE[key] = im
    im = _CACHE[key]
    s = 0.85 + 0.15 * k
    im2 = im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
    px, py = a["ponta"]
    w.alpha_composite(_alpha(im2, k), (int(px - (im.width * 0.5 + 40 - 20) * s), int(py - im2.height + 6 * s)))


def d_banner(w, sh, a, t):
    """faixa vermelha 'SEGUE O CASO ASSOMBRADO' (chamada final), no alto do quadro, fora dos rostos"""
    t0 = cue(sh, a["de"])
    k = ease((t - t0) / 0.25)
    if k <= 0:
        return
    key = ("banner", a["texto"])
    if key not in _CACHE:
        tx = text_img(a["texto"], font("Black", 58), (255, 255, 255), shadow=False)
        im = Image.new("RGBA", (tx.width + 80, tx.height + 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 6, im.width - 6, im.height - 6), 36, fill=(210, 26, 34, 255), outline=(255, 255, 255, 255), width=6)
        im.alpha_composite(tx, (40, 20))
        _CACHE[key] = im
    im = _CACHE[key]
    pulse = 1.0 + 0.03 * math.sin(t * 6)
    s = (0.9 + 0.1 * k) * pulse
    im2 = im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
    w.alpha_composite(_alpha(im2, k), (int(a["pos"][0] - im2.width / 2), int(a["pos"][1] - im2.height / 2)))


DESENHOS.update(sombras=d_sombras, luzes=d_luzes, apagao=d_apagao, balanca=d_balanca, diario=d_diario, prancheta=d_prancheta,
                fila39=d_fila39, balao=d_balao, banner=d_banner)

# ================================================================================================================ elenco em cena
CO = _fy(0)


def KID(spec, x, y, h, keys=None, **kw):
    """aluno em pé na fila: pés em (x, y) no plano, altura h, parado mas vivo"""
    base = dict(spec=spec, x=_fx(x), y=_fy(y), h=h, keys=keys or [(0, "stand")], vivo=True, mood="calm")
    base.update(kw)
    return base


FY, FH, BY, BH = 1960, 440, 1780, 380
MARTA_X, MARTA_Y, MARTA_H = 130, 2110, 700
EXTRA_X = 1130


def MARTA_(**kw):
    """Marta de costas, à esquerda, com a prancheta na mão"""
    base = dict(spec=MARTA, x=_fx(MARTA_X), y=_fy(MARTA_Y), h=MARTA_H, keys=[(0, "hold_hand")], costas=True, prop="prancheta", vivo=True)
    base.update(kw)
    return base


def EXTRA_(x=EXTRA_X, y=FY, h=FH, **kw):
    """o Extra: corpo inteiro, igual aos outros, parado demais: sorriso aberto, sem piscar, cabeça levemente inclinada, sem respirar"""
    base = dict(spec=EXTRA, x=_fx(x), y=_fy(y), h=h, keys=[(0, "inclina_leve")], mood="grin", noblink=True, look=0.0)
    base.update(kw)
    return base


def SOMB(lista, extra=None):
    """sombras no chão: todos caem pra direita (poste à esquerda); o Extra cai pro lado contrário"""
    ls = [(x, y, h, 1) for x, y, h in lista]
    if extra:
        ls += [(x, y, h, -1) for x, y, h in extra]
    return dict(desenho="sombras", lista=ls)


def cortes(*itens):
    """cam25 com cortes secos: cada item = (t0, t1, (cx, cy, z, p) no começo, (cx, cy, z, p) no fim); t1 = 'end' no último"""
    ks = []
    for t0, t1, a, b in itens:
        ks.append((t0, *a))
        ks.append(("end" if t1 == "end" else round(t1 - 0.01, 2), *b))
    return ks


def cam_pos(cy_cabeca, z, alvo=700, p=0.0):
    """cy que põe a cabeça (y no plano) na altura 'alvo' da tela (Short 1080x1920)"""
    return cy_cabeca + (960 - alvo) / (0.8333 * z / (1 - p))


FILA_FRENTE_X = dict(davi=330, leo=530, yas=730, t3=930)
FILA_TRAS_X = (430, 630, 830, 1030)


def FILA(extra=True, marta=True, over=None):
    """a fila toda (cenas 0, 1 e 4): de trás pra frente. over = {nome: dict} muda um aluno"""
    over = over or {}

    def k(nome, spec, x, y, h, **kw):
        kw.update(over.get(nome, {}))
        return KID(spec, x, y, h, **kw)
    a = [k("t1", T1, FILA_TRAS_X[0], BY, BH, look=0.2), k("t2", T2, FILA_TRAS_X[1], BY, BH, look=-0.1),
         k("t4", T4, FILA_TRAS_X[2], BY, BH, look=0.1), k("t5", T5, FILA_TRAS_X[3], BY, BH, look=0.0),
         k("davi", DAVI, FILA_FRENTE_X["davi"], FY, FH, look=0.1), k("leo", LEO, FILA_FRENTE_X["leo"], FY, FH, look=0.0),
         k("yas", YASMIN, FILA_FRENTE_X["yas"], FY, FH, look=-0.1), k("t3", T3, FILA_FRENTE_X["t3"], FY, FH, look=0.1)]
    if extra:
        a.append(EXTRA_(**over.get("extra", {})))
    if marta:
        a.append(MARTA_(**over.get("marta", {})))
    return a


SOMB_KIDS = [(x, BY, BH) for x in FILA_TRAS_X] + [(x, FY, FH) for x in FILA_FRENTE_X.values()] + [(MARTA_X, MARTA_Y, MARTA_H)]
RAMO = dict(desenho="balanca", d25=0.7)
PRAN = (230, 2030)                      # onde a prancheta cai (aos pés de onde a Marta estava)
CY_LEO = 1790                           # câmera no peito do Léo / do Extra (close na camiseta, a 21 aparece)

# =============================================================================================================== as cenas
VISUAL = {}

# 0 — GANCHO: a fila de uniforme no pátio, a Marta de costas, o Extra no fim da fila (sombra pro lado contrário), já no 1º quadro
VISUAL[0] = dict(
    bg="patio", tensao=0.3, foco=[(0, 0.0), ("end", 0.3)],
    cam25=[(0, 648, 1152, 1.0, 0.0), ("w:chamada", 700, 1330, 1.15, 0.05), ("end", 960, 1440, 1.5, 0.12)],
    clock_card=0.3, clock_text="17:40", clock_x=0.2, clock_y=360, clock_s=0.45,
    actors=[SOMB([k for k in SOMB_KIDS], [(EXTRA_X, FY, FH)])] + FILA() + [RAMO])

# 1 — a chamada: cortes cada vez mais rápidos, close no diário, a Yasmin, todos viram pra ponta da fila
_vira = lambda t: dict(keys=[(0, "stand"), (t, "inclina_leve")], looks=[(t, 0.9)])
VISUAL[1] = dict(
    bg="patio", tensao=0.5, foco=[(0, 0.35), (7.6, 0.0), (11.7, 0.7)],
    cam25=cortes((0, 2.0, (400, 1380, 1.35, 0.0), (470, 1380, 1.5, 0.08)),
                 (2.0, 3.0, (930, cam_pos(1612, 1.9), 1.9, 0.0), (930, cam_pos(1612, 2.0), 2.0, 0.03)),
                 (3.0, 4.1, (400, cam_pos(1612, 1.9), 1.9, 0.0), (400, cam_pos(1612, 2.0), 2.0, 0.03)),
                 (4.1, 5.05, (630, cam_pos(1480, 1.9), 1.9, 0.0), (630, cam_pos(1480, 2.0), 2.0, 0.03)),
                 (5.05, 6.6, (640, 790, 1.7, 0.0), (640, 790, 1.8, 0.06)),
                 (6.6, 7.6, (730, cam_pos(1612, 1.9), 1.9, 0.0), (730, cam_pos(1612, 2.0), 2.0, 0.03)),
                 (7.6, 9.4, (648, 1250, 1.1, 0.0), (700, 1300, 1.2, 0.05)),
                 (9.4, 11.7, (700, 1300, 1.15, 0.03), (940, 1420, 1.4, 0.12)),
                 (11.7, "end", (1060, cam_pos(1612, 1.9), 1.9, 0.0), (1060, cam_pos(1612, 2.1), 2.1, 0.0))),
    pops=[("PRESENTE!", 2.0, 930 / 1296, 1300 / 2304), ("PRESENTE!", 3.0, 400 / 1296, 1300 / 2304),
          ("PRESENTE!", 4.1, 630 / 1296, 1170 / 2304), ("PRESENTE!", 6.85, 730 / 1296, 1300 / 2304)],
    actors=[SOMB(SOMB_KIDS, [(EXTRA_X, FY, FH)])] + FILA(over=dict(
        t3=dict(keys=[(0, "stand"), (1.85, "hands_up"), (3.0, "stand"), (10.8, "inclina_leve")], looks=[(10.8, 0.9)]),
        davi=dict(keys=[(0, "stand"), (2.85, "hands_up"), (4.1, "stand"), (9.9, "inclina_leve")], looks=[(9.9, 0.9)]),
        t2=dict(keys=[(0, "stand"), (3.95, "hands_up"), (5.1, "stand"), (9.7, "inclina_leve")], looks=[(9.7, 0.9)]),
        yas=dict(keys=[(0, "stand"), (6.5, "hands_up"), (8.3, "stand"), (10.6, "inclina_leve")], mood="happy", looks=[(10.6, 0.9)]),
        t1=_vira(9.8), leo=_vira(10.1), t4=_vira(10.3), t5=_vira(10.5),
        marta=dict(keys=[(0, "hold_hand"), (9.6, "stand")]))) + [
        dict(desenho="balanca", d25=0.7, some=5.05), dict(desenho="balanca", d25=0.7, de=6.6),
        dict(desenho="diario", modo="chamada", x0=180, y0=60, t_ok=6.4, de=5.05, some=6.6)])

# 2 — o número 21: por cima do ombro da Marta, o Extra de frente; Davi cochicha; a 21 do Léo e a 21 vermelha do Extra
HB = 820
VISUAL[2] = dict(
    bg="patio", tensao=0.6, red_flash="w:Vinte", foco=[(0, 0.5), (2.8, 0.9), (4.15, 0.5), (7.7, 0.9), (9.85, 1.0), (13.25, 0.5)],
    cam25=cortes((0, 2.8, (600, 1500, 1.5, 0.0), (640, 1536, 1.65, 0.05)),
                 (2.8, 4.15, (780, cam_pos(1418, 2.2), 2.2, 0.0), (780, cam_pos(1418, 2.3), 2.3, 0.0)),
                 (4.15, 7.7, (585, 1480, 1.45, 0.0), (585, 1536, 1.55, 0.04)),
                 (7.7, 9.85, (790, cam_pos(1412, 2.3), 2.3, 0.0), (790, cam_pos(1412, 2.45), 2.45, 0.0)),
                 (9.85, 11.25, (790, CY_LEO, 2.6, 0.0), (790, CY_LEO + 10, 2.7, 0.0)),
                 (11.25, 13.25, (790, CY_LEO, 2.6, 0.0), (790, CY_LEO + 10, 2.7, 0.0)),
                 (13.25, "end", (610, 1418, 1.3, 0.0), (610, 1430, 1.45, 0.08))),
    actors=[
        MARTA_(x=_fx(230), y=_fy(2290), h=900, bob=[("L", 3.0)], some=4.15),
        EXTRA_(780, 2050, 800, some=4.15),
        KID(DAVI, 380, 2060, HB, keys=[(0, "stand"), (5.9, "cobre_boca"), (7.8, "stand")], look=0.9, de=4.15, some=9.85,
            prop="mao_boca", prop_from=5.9, prop_until=7.8),
        KID(LEO, 790, 2060, HB, look=-0.8, de=4.15, some=7.7),
        KID(LEO, 790, 2060, HB, keys=[(0, "cabeca_baixa")], olhar="baixo", mood="worried", look=0.0, de=7.7, some=11.25),
        EXTRA_(790, 2060, HB, de=11.25),
        KID(LEO, 430, 2060, HB, mood="scared", look=0.6, de=13.25),
        RAMO])

# 3 — a voz da Marta: ela se abaixa na frente dele; ele vira a cabeça, abre a boca e responde com a voz dela
VISUAL[3] = dict(
    bg="patio", tensao=0.8, foco=[(0, 0.5), (3.5, 0.9), (7.4, 0.9), (10.35, 0.5)],
    cam25=cortes((0, 3.5, (640, 1418, 1.3, 0.0), (640, 1418, 1.4, 0.06)),
                 (3.5, 5.9, (860, cam_pos(1497, 2.2), 2.2, 0.0), (860, cam_pos(1497, 2.35), 2.35, 0.0)),
                 (5.9, 7.4, (860, cam_pos(1560, 3.0, 720), 3.0, 0.0), (860, cam_pos(1560, 3.2, 720), 3.2, 0.0)),
                 (7.4, 10.35, (560, cam_pos(1570, 2.2), 2.2, 0.0), (560, cam_pos(1570, 2.4), 2.4, 0.0)),
                 (10.35, "end", (700, 1380, 1.35, 0.0), (700, 1380, 1.5, 0.06))),
    actors=[
        KID(MARTA, 395, 2090, 700, keys=[(0, "stand"), (0.6, "agacha_perto")], look=0.9, noblink=True,
            moods=[(0, "calm"), (7.4, "terrified")]),
        EXTRA_(850, 2050, 700, keys=[(0, "stand"), (3.5, "stand"), (3.9, "vira1"), (4.4, "vira2"), (4.9, "vira3"), (5.4, "vira4")],
               looks=[(3.5, 0.0), (4.6, -1.0)], mood="calm", moods=[(0, "calm"), (5.9, "grin"), (10.3, "calm"), (11.7, "grin")], talk_voice="E"),
        dict(desenho="balao", de="w:Qual", texto="Qual é o seu nome?", ponta=(800, 1340)),
        RAMO])

# 4 — a luz apaga: os postes falham um por um, o escuro, a Marta some, só a prancheta, a 38ª linha em vermelho, 39 na fila
_on = {0: [(0, 0.38), (0.45, 0.55), (2.2, 2.26), (2.32, 2.4), (2.46, "end")], 1: [(0, 0.8), (0.88, 0.98), (2.26, 2.34), (2.42, "end")]}
VISUAL[4] = dict(
    bg="noite", tensao=1.0, red_flash="w:sussurra+0.1", punch=["w:Presente"],
    foco=[(0, 0.2), (0.9, 0.5), (4.2, 1.0), (5.9, 0.0), (8.6, 0.2), (10.75, 0.6), (13.9, 0.9)],
    cam25=cortes((0, 0.9, (640, 1250, 1.15, 0.0), (640, 1250, 1.2, 0.03)),
                 (0.9, 1.4, (700, 1640, 1.7, 0.0), (750, 1640, 1.75, 0.0)),
                 (1.4, 1.8, (830, cam_pos(1612, 1.9), 1.9, 0.0), (830, cam_pos(1612, 2.0), 2.0, 0.0)),
                 (1.8, 2.2, (PRAN[0] + 100, 1900, 1.8, 0.0), (PRAN[0] + 100, 1900, 1.9, 0.0)),
                 (2.2, 4.2, (640, 1300, 1.2, 0.02), (400, 1700, 1.6, 0.1)),
                 (4.2, 5.9, (PRAN[0], 1861, 2.6, 0.0), (PRAN[0], 1861, 2.8, 0.0)),
                 (5.9, 8.6, (640, 790, 1.7, 0.0), (640, 790, 1.85, 0.06)),
                 (8.6, 10.75, (500, 1300, 1.2, 0.0), (1000, 1350, 1.3, 0.05)),
                 (10.75, 13.9, (710, 1536, 1.5, 0.0), (710, 1536, 1.6, 0.0)),
                 (13.9, 14.9, (560, CY_LEO, 2.6, 0.0), (560, CY_LEO + 10, 2.7, 0.0)),
                 (14.9, 17.0, (710, cam_pos(1495, 1.9, 740), 1.9, 0.0), (700, cam_pos(1495, 2.0, 740), 2.0, 0.0)),
                 (17.0, "end", (760, cam_pos(1495, 2.3), 2.3, 0.0), (770, cam_pos(1495, 2.6), 2.6, 0.0))),
    pops=[("39", "w:nove", 1130 / 1296, 1380 / 2304)],
    actors=[
        dict(desenho="luzes", on=_on, d25=1.8),
        dict(desenho="sombras", lista=[(x, y, h, 1) for x, y, h in SOMB_KIDS] + [(EXTRA_X, FY, FH, -1)], some=10.75),
    ] + FILA(extra=False, over=dict(
        leo=dict(some=10.75),
        marta=dict(some=1.0),
        davi=dict(keys=[(0, "stand"), (1.0, "hands_face")], mood="scared"),
        t2=dict(keys=[(0, "stand"), (1.05, "hands_face")], mood="scared"),
        yas=dict(keys=[(0, "stand"), (1.2, "hug")], mood="scared"),
        t3=dict(keys=[(0, "stand"), (1.2, "hug")], mood="scared"),
        t4=dict(keys=[(0, "stand"), (1.1, "flinch")], mood="scared"),
        t1=dict(mood="worried"), t5=dict(mood="worried"))) + [
        EXTRA_(some=10.75),
        dict(desenho="prancheta", pos=PRAN, de=1.5),
        KID(LEO, 560, 2040, 640, keys=[(0, "stand")], moods=[(0, "worried"), (12.9, "scared"), (13.9, "terrified")], look=0.9, de=10.75, some=14.3),
        KID(LEO_SEM21, 560, 2040, 640, keys=[(0, "stand")], mood="terrified", look=0.9, de=14.3),
        EXTRA_(870, 2040, 640, de=10.75, keys=[(0, "inclina_leve")], mood="grin", look=-0.9,
               mov=[(10.75, _fx(870), _fy(2040), 640), (17.0, _fx(812), _fy(2040), 640)],
               moods=[(0, "grin"), (16.95, "calm"), (19.2, "grin")], talk_voice="X"),
        dict(desenho="apagao", escuro=[(0.55, 0.98, 100), (0.98, 2.2, 175)]),
        dict(desenho="balanca", d25=0.7, some=5.9), dict(desenho="balanca", d25=0.7, de=8.6),
        dict(desenho="diario", modo="chao", x0=180, y0=60, t_ok=6.3, de=5.9, some=8.6)])

# 5 — final e chamada: a fila no escuro, 39 etiquetas amarelas, duas "21" piscando (uma com o sorriso do Extra)
VISUAL[5] = dict(
    bg="noite", tensao=0.9, foco=0.0, cta_short="w:Quem", cta_txt=("QUEM É O", "EXTRA?"), cta_y=490,
    cam25=[(0, 648, 1150, 1.06, 0.0), ("end", 648, 1112, 1.12, 0.0)],
    actors=[dict(desenho="luzes", on={1: [(0, 3.0), (3.1, 3.2), (3.6, 4.2), (4.3, 4.35), (5.0, "end")]}, d25=1.8),
            dict(desenho="fila39", t0=0.3), dict(desenho="banner", de="w:Comenta", texto="SEGUE O CASO ASSOMBRADO", pos=(648, 448)),
            dict(desenho="apagao", escuro=[(0, "end", 70)]), RAMO])
