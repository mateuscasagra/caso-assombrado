# -*- coding: utf-8 -*-
"""IMAGEM do longo "O galo cantou depois das 3" (formato 16:9, plano dos bonecos 2304x1296).

VISUAL = {cena: dict(bg=..., cam25=[...], foco=..., actors=[...], tensao=..., fx=..., cta_short=...)}   (cena = a mesma chave de falas.FALAS)
  bg="quarto"|"corredor"|"cozinha"|"forro"|"porta"|"quintal"|"quintal_manha"   cenário 2.5D (chave de cenas.C25)
  cam25=[(deixa, cx, cy, zoom, avanço), ...]   câmera em px do plano dos bonecos (zoom 1 = plano inteiro); corte seco = dois keyframes a 0,01 s
  foco=0..1                    0 tudo nítido, 1 fundo desfocado
  actors=[...]                 bonecos e desenhos (do fundo pra frente dentro do mesmo d25). "Cortes de lugar" dentro de uma cena: desenho
                               cover25 (um cenário inteiro por cima, com de/some) seguido dos bonecos daquele lugar (também com de/some)
  tensao=0..1                  intensidade da trilha de suspense
TITULO: o longo não tem cartão de título. LUZ_BG: luz da cena nos bonecos, por cenário.
Desenhos próprios (registrados em DESENHOS): png, cover25, galo25, velha25, zefa_jan25, sombra_jan25, relogio25 (digital), relogio_par25 (de parede),
vent25, porta25 (folha de porta que abre/treme/bate), tramela25, mao25 (flash da mão da vó), celular25, poeira25, telhas25, gota25, fresta16 (o quintal
pela fresta, com a dona Zefa), mao_fresta25, coisa25 (a "vó" do quintal de corpo inteiro), fio25, iris25 (buraco da fechadura), retrato25,
retrato_close25, maos25, lencol25, terco25, trinca25, fade25, nevoa25, chave25, pes_sombra25, vaso_jan25, tela_cel25.
Conferência: python ep.py --frames e olhar build/frames/."""
from motor import *  # noqa: F401,F403
from motor import _cache, _fx, _fy

import math
import os

import numpy as np

import rig

import cenas as C
from cast import DUDA, MAE, VO, ZEFA

TITULO = dict(linhas=("O GALO CANTOU", "DEPOIS DAS 3", "E ALGUÉM RESPONDEU"), fundo="quarto16_fundo")

LUZ_BG = dict(quarto=((0.96, 1.0, 1.12), (0.6, 0.66, 0.9), 1, (150, 185, 255)),
              forro=((0.96, 1.0, 1.12), (0.6, 0.66, 0.9), 1, (150, 185, 255)),
              corredor=((0.9, 0.96, 1.12), (0.58, 0.64, 0.88), -1, (120, 165, 255)),
              cozinha=((0.92, 0.98, 1.12), (0.6, 0.68, 0.92), 1, (150, 190, 255)),
              porta=((0.9, 0.96, 1.12), (0.58, 0.64, 0.88), 1, (120, 165, 255)),
              quintal=((0.94, 1.0, 1.12), (0.62, 0.7, 0.92), 1, (160, 190, 255)),
              quintal_manha=((1.0, 0.98, 0.96), (0.78, 0.8, 0.86), -1, (230, 220, 210)))

# poses novas
rig.POSES["dorme"] = dict(lean=-9, tilt=17, la=(-10, -4), ra=(10, 4), ll=(-6, 0), rl=(6, 0))
rig.POSES["dorme2"] = dict(lean=-5, tilt=6, la=(-10, -4), ra=(10, 4), ll=(-6, 0), rl=(6, 0))
rig.POSES["segura_rede"] = dict(lean=2, tilt=-2, la=(-125, -20), ra=(125, 20), ll=(-12, 0), rl=(12, 0))
rig.POSES["sacode"] = dict(lean=14, tilt=8, la=(-10, 60), ra=(60, 30), ll=(-6, 0), rl=(10, 0))
rig.POSES["sacode2"] = dict(lean=22, tilt=12, la=(-10, 70), ra=(70, 40), ll=(-6, 0), rl=(10, 0))
rig.POSES["sussurra_cel"] = dict(lean=0, tilt=4, la=(-165, -115), ra=(40, 115), ll=(-6, 0), rl=(6, 0))
rig.POSES["puxa_cama"] = dict(lean=-8, tilt=-4, la=(-20, 40), ra=(70, 20), ll=(-8, 0), rl=(10, 0))
rig.POSES["sonambula"] = dict(lean=0, tilt=0, la=(-8, -2), ra=(8, 2), ll=(-6, 0), rl=(6, 0))
rig.POSES["pega_chao"] = dict(lean=14, tilt=8, la=(-30, 40), ra=(30, 50), ll=(-6, 0), rl=(6, 0))
rig.POSES["segura_mao_l"] = dict(lean=0, tilt=4, la=(-52, 8), ra=(12, 6), ll=(-6, 0), rl=(6, 0))
rig.POSES["segura_mao_r"] = dict(lean=0, tilt=4, la=(-12, -6), ra=(52, -8), ll=(-6, 0), rl=(6, 0))
rig.POSES["pernas_cruz"] = dict(lean=0, tilt=3, la=(-40, 95), ra=(40, -95), ll=(-12, 0), rl=(12, 0))

LINEC = (22, 16, 14, 255)
BG = C.OUT


def _interp(sh, keys, t, default=0.0):
    """keyframes [(deixa, valor)] -> valor suavizado no tempo t"""
    if not keys:
        return default
    ks = [(cue(sh, c), v) for c, v in keys]
    if t <= ks[0][0]:
        return ks[0][1]
    for (ta, va), (tb, vb) in zip(ks, ks[1:]):
        if t <= tb:
            return va + (vb - va) * ease((t - ta) / max(tb - ta, 1e-6))
    return ks[-1][1]


def _path(sh, keys, t):
    """caminho [(deixa, x, y, h)] -> (x, y, h)"""
    ks = [(cue(sh, k[0]),) + tuple(k[1:]) for k in keys]
    if t <= ks[0][0]:
        return ks[0][1:]
    for ka, kb in zip(ks, ks[1:]):
        if t <= kb[0]:
            u = ease((t - ka[0]) / max(kb[0] - ka[0], 1e-6))
            return tuple(va + (vb - va) * u for va, vb in zip(ka[1:], kb[1:]))
    return ks[-1][1:]


def _img(nome):
    key = ("png_v", nome)
    if key not in _cache:
        im = Image.open(os.path.join(BG, nome + ".png")).convert("RGBA")
        txt = os.path.join(BG, nome + ".txt")
        off = tuple(map(int, open(txt).read().split())) if os.path.exists(txt) else (0, 0)
        _cache[key] = (im, off)
    return _cache[key]


def _tom(im, r, g, b):
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] *= np.array((r, g, b), np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _talk(sh, voz, t):
    return any(wd[3] == voz and wd[0] <= t < wd[1] for wd in sh["words"])


class Vozes(str):
    """talk_voice com mais de uma voz (a boca da vó mexe com a voz dela e com a voz do quintal)"""
    def __new__(cls, *vs):
        o = str.__new__(cls, "".join(vs))
        o.vs = set(vs)
        return o

    def __eq__(self, o):
        return o in self.vs

    def __hash__(self):
        return hash(str(self))


# ================================================================== desenhos de cenário
def d_png(w, sh, a, t):
    """camada de cenário (PNG), com respiração (resp) e deslocamento animado em x (dx=[(deixa, px)])"""
    im, (ox, oy) = _img(a["nome"])
    dy = a.get("resp", 0) * math.sin(2 * math.pi * 0.27 * t + a.get("fase", 0))
    dx = _interp(sh, a["dx"], t) if a.get("dx") else 0.0
    if abs(dy) < 0.3 and not ox and not oy and not dx:
        w.alpha_composite(im)
        return
    w.alpha_composite(im, (int(ox + dx), int(oy + dy)))


def d_cover25(w, sh, a, t):
    """corte de lugar: um cenário inteiro (PNG do fundo) cobre o plano; 'ox' escolhe a fatia; 'pan' = deslizar devagar"""
    im, _ = _img(a["nome"])
    ox = a.get("ox", 0)
    if a.get("pan"):
        ox += a["pan"] * (t - cue(sh, a.get("de", 0)))
    ox = int(min(max(ox, 0), im.width - WW))
    w.alpha_composite(im.crop((ox, 0, ox + WW, im.height)))
    for lay in a.get("camadas", []):                         # PNGs em cima (moldura da janela, folha da porta, etc.)
        sp, (sx, sy) = _img(lay)
        w.alpha_composite(sp, (sx - ox, sy))


def d_fade25(w, sh, a, t):
    """preto: 'de' escurece (fade para preto) ou 'sai' clareia"""
    k = 1.0
    if a.get("fade_in") is not None:
        k = 1 - ease((t - cue(sh, a["fade_in"][0])) / a["fade_in"][1])
    if a.get("fade_out") is not None:
        k = ease((t - cue(sh, a["fade_out"][0])) / a["fade_out"][1])
    if k > 0.01:
        w.alpha_composite(Image.new("RGBA", w.size, (0, 0, 0, int(255 * k))))


def d_nevoa25(w, sh, a, t):
    """névoa baixa passando devagar"""
    mist = Image.new("RGBA", w.size, (0, 0, 0, 0))
    dm = ImageDraw.Draw(mist)
    y0 = a.get("y", 1000)
    cor = a.get("cor", (120, 142, 196))
    for i in range(7):
        x = (i * 420 + t * 12 * (1 + i % 2)) % 2900 - 300
        dm.ellipse((x - 330, y0 + (i % 3) * 70, x + 330, y0 + 70 + (i % 3) * 70), fill=cor + (a.get("alfa", 44),))
    w.alpha_composite(mist.filter(ImageFilter.GaussianBlur(42)))


# ------------------------------------------------------------------ relógios
def d_relogio25(w, sh, a, t):
    """rádio-relógio digital (números vermelhos). horas=[(deixa, "3:10"), ...]: o número pula e dá um clarão na troca"""
    cx, cy = a.get("pos", C.QT_RADIO)
    txt, flash = "", 0.0
    for c, tx in a["horas"]:
        if t >= cue(sh, c):
            txt = tx
            flash = math.exp(-(t - cue(sh, c)) * 3.0) if c != 0 else 0.0
    sz = a.get("tam", 50)
    lay = Image.new("RGBA", (int(sz * 5), int(sz * 2.2)), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((lay.width / 2, lay.height / 2), txt, font=font("Bold", sz), fill=(255, 66, 50, 255), anchor="mm")
    gl = lay.filter(ImageFilter.GaussianBlur(sz * 0.18))
    ox, oy = int(cx - lay.width / 2), int(cy - lay.height / 2)
    w.alpha_composite(gl, (ox, oy))
    if flash > 0.02:
        w.alpha_composite(Image.eval(gl, lambda v: int(v * min(1.0, flash * 1.4))), (ox, oy - 4))
    w.alpha_composite(lay, (ox, oy))


def d_relogio_par25(w, sh, a, t):
    """relógio de parede: ponteiros (hora e minuto) em 'horas=[(deixa, "3:22")]'; o minuto dá um pulinho na troca"""
    cx, cy, r = a["pos"]
    h, m, tj = 3, 0, -9
    for c, tx in a["horas"]:
        if t >= cue(sh, c):
            h, m = map(int, tx.split(":"))
            tj = t - cue(sh, c)
    lay = Image.new("RGBA", (int(r * 2.4), int(r * 2.4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c0 = r * 1.2
    ma = math.radians(m * 6 + (3 * math.sin(tj * 40) * math.exp(-tj * 5) if 0 <= tj < 1 else 0))
    ha = math.radians((h % 12) * 30 + m * 0.5)
    d.line((c0, c0, c0 + math.sin(ha) * r * 0.5, c0 - math.cos(ha) * r * 0.5), fill=(30, 22, 20, 255), width=max(3, int(r * 0.08)))
    d.line((c0, c0, c0 + math.sin(ma) * r * 0.78, c0 - math.cos(ma) * r * 0.78), fill=(30, 22, 20, 255), width=max(2, int(r * 0.05)))
    d.ellipse((c0 - 5, c0 - 5, c0 + 5, c0 + 5), fill=(30, 22, 20, 255))
    w.alpha_composite(_tom(lay, 0.8, 0.88, 1.0), (int(cx - c0), int(cy - c0)))


# ------------------------------------------------------------------ ventilador de teto
def d_vent25(w, sh, a, t):
    cx, cy = a.get("pos", C.QT_VENT)
    t0 = cue(sh, a["gira"]) if a.get("gira") is not None else None
    t1 = cue(sh, a["para"]) if a.get("para") is not None else 1e9
    w0 = a.get("w", 9.0)
    if t0 is None and a.get("rodando"):
        t0 = -5.0
    ang = 0.35
    if t0 is not None:
        n = int(max(0, min(t, t1 + 3) - t0) * 30) + 1
        ts = np.linspace(t0, min(t, t1 + 3), n)
        om = w0 * np.clip((ts - t0) / 1.6, 0, 1) ** 2 * (1 - np.clip((ts - t1) / 2.4, 0, 1) ** 0.7)
        ang += float(np.sum(om) * (ts[1] - ts[0])) if n > 1 else 0.0
        if t > t1 + 3:
            ang = ang
    elif a.get("balanca") is not None:
        k = max(0.0, 1 - (t - cue(sh, a["balanca"])) / 5) if t >= cue(sh, a["balanca"]) else 0.0
        ang += 0.12 * math.sin(t * 3.1) * k
    lay = Image.new("RGBA", (900, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = (450, 60)
    d.line((c[0], 0, c[0], 40), fill=(60, 56, 56, 255), width=8)
    d.polygon([(c[0] - 26, 40), (c[0] + 26, 40), (c[0] + 36, 66), (c[0] - 36, 66)], fill=(70, 62, 60, 255), outline=LINEC)
    bl = sorted(range(4), key=lambda i: math.sin(ang + i * math.pi / 2))
    for i in bl:
        a0 = ang + i * math.pi / 2
        ex, ey = c[0] + math.cos(a0) * 360, c[1] + 10 + math.sin(a0) * 46
        mx, my = c[0] + math.cos(a0) * 150, c[1] + 10 + math.sin(a0) * 20
        nx, ny = -math.sin(a0) * 0.15, math.cos(a0) * 28
        d.polygon([(c[0], c[1] + 8), (mx + nx * 30, my + 14), (ex, ey + 8), (ex, ey - 6), (mx - nx * 30, my - 14)], fill=(122, 86, 60, 255), outline=LINEC)
    d.ellipse((c[0] - 30, c[1] - 6, c[0] + 30, c[1] + 40), fill=(84, 72, 68, 255), outline=LINEC, width=3)
    d.ellipse((c[0] - 18, c[1] + 22, c[0] + 18, c[1] + 54), fill=(196, 188, 160, 255), outline=LINEC, width=3)
    w.alpha_composite(_tom(lay, 0.7, 0.76, 0.95), (cx - 450, cy - 60))


# ------------------------------------------------------------------ portas e tramelas
def d_porta25(w, sh, a, t):
    """folha de porta (PNG com .txt) que gira na dobradiça: abre=[(deixa, 0..1)], treme=[(t0, t1)], bate=[deixas] (pancadas de dentro),
    macaneta=[deixas] (a maçaneta gira)"""
    im, (ox, oy) = _img(a["nome"])
    v = float(np.clip(_interp(sh, a["abre"], t), 0, 1)) if a.get("abre") else 0.0
    jit = 0.0
    for t0, t1 in a.get("treme", []):
        t0, t1 = cue(sh, t0), cue(sh, t1)
        if t0 <= t <= t1:
            jit += math.sin(t * 70) * 5 * (1 - 0.5 * (t - t0) / max(t1 - t0, 0.1))
    for kc in a.get("bate", []):
        dt = t - cue(sh, kc)
        if 0 <= dt < 0.3:
            jit += math.sin(dt * 80) * 7 * (1 - dt / 0.3)
    f = max(0.05, math.cos(v * math.radians(82)))
    nw = max(6, int(im.width * f))
    res = im.resize((nw, im.height), Image.BILINEAR)
    if v > 0:
        res = _tom(res, 1 - 0.35 * v, 1 - 0.35 * v, 1 - 0.3 * v)
    x = ox if a.get("dobradica", "e") == "e" else ox + im.width - nw
    w.alpha_composite(res, (int(x + jit), oy))
    for kc in a.get("macaneta", []):                         # a maçaneta gira (alavanca de latão desce e sobe)
        dt = t - cue(sh, kc)
        if 0 <= dt < 0.9 and v < 0.3:
            hx, hy = a["manc"]
            ang = math.radians(32 * math.sin(math.pi * min(1, dt / 0.9)))
            ImageDraw.Draw(w).line((hx, hy, hx - math.cos(ang) * 40, hy + math.sin(ang) * 40), fill=(220, 190, 100, 255), width=7)


def d_tramela25(w, sh, a, t):
    """tramela de ferro: barra que desliza num suporte. desl=[(deixa, 0 trancada .. 1 aberta)], treme=[(t0,t1)], sobe=[(deixa, px)] (a barra sobe um dedo)"""
    x, y, ln = a["pos"][0], a["pos"][1], a.get("len", 120)
    v = float(np.clip(_interp(sh, a["desl"], t), 0, 1)) if a.get("desl") else 0.0
    dy = _interp(sh, a["sobe"], t) if a.get("sobe") else 0.0
    jit = 0.0
    for t0, t1 in a.get("treme", []):
        if cue(sh, t0) <= t <= cue(sh, t1):
            jit = math.sin(t * 60) * 3
    cai = 0.0
    if a.get("cai") is not None and t >= cue(sh, a["cai"]):
        u = t - cue(sh, a["cai"])
        cai = 400 * u * u
    if cai > 1400:
        return
    th = a.get("esp", 16)
    x0 = x - v * ln * 0.8
    y0 = y - dy + jit + cai
    d = ImageDraw.Draw(w)
    d.rounded_rectangle((x0 - 2, y0 - th / 2 - 2, x0 + ln + 2, y0 + th / 2 + 2), 4, fill=(16, 12, 12, 255))
    d.rounded_rectangle((x0, y0 - th / 2, x0 + ln, y0 + th / 2), 4, fill=(70, 70, 78, 255))
    d.line((x0 + 4, y0 - th / 2 + 3, x0 + ln - 4, y0 - th / 2 + 3), fill=(150, 150, 162, 255), width=2)
    d.ellipse((x0 - 8, y0 - th * 0.7, x0 + 16, y0 + th * 0.7), fill=(60, 60, 68, 255), outline=LINEC)      # o puxador


def d_chave25(w, sh, a, t):
    """chave de latão na fechadura: entra (de) e gira (gira=[(deixa)]) devagar"""
    x, y = a["pos"]
    u = ease((t - cue(sh, a["de"])) / 0.5)
    ang = 0.0
    if a.get("gira") is not None and t >= cue(sh, a["gira"]):
        ang = ease((t - cue(sh, a["gira"])) / 0.5) * math.radians(90)
    lay = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    s = a.get("esc", 1.0)
    L = 60 * s
    d.line((100, 100, 100 + L, 100), fill=LINEC, width=int(11 * s))
    d.line((100, 100, 100 + L, 100), fill=(214, 180, 90, 255), width=int(7 * s))
    d.ellipse((100 - 26 * s, 100 - 26 * s, 100 + 26 * s, 100 + 26 * s), fill=(214, 180, 90, 255), outline=LINEC, width=3)
    d.ellipse((100 - 12 * s, 100 - 12 * s, 100 + 12 * s, 100 + 12 * s), fill=(20, 14, 10, 255))
    lay = lay.rotate(-math.degrees(ang), resample=Image.BILINEAR, center=(100, 100))
    w.alpha_composite(lay, (int(x - 100 - (1 - u) * 60), int(y - 100)))


def d_pes_sombra25(w, sh, a, t):
    """duas sombras de pés sob a porta (a luz azul do luar passando)"""
    x, y = a["pos"]
    d = ImageDraw.Draw(w)
    for dx in (-70, 70):
        d.ellipse((x + dx - 38, y - 14, x + dx + 38, y + 14), fill=(6, 8, 16, 230))
    sw = math.sin(t * 5) * 2
    d.rectangle((x - 150, y - 4, x + 150, y + 4), fill=(0, 0, 0, 0))


def d_vaso_jan25(w, sh, a, t):
    """a silhueta do vaso de barro se mexendo atrás do vidro fosco da bandeira"""
    cx, cy = a["pos"]
    k = _interp(sh, a["mexe"], t)
    d = ImageDraw.Draw(w)
    ang = math.sin(t * 9) * 0.1 * min(1, k * 3) * (1 if k < 0.99 else 0)
    ox = math.sin(t * 9) * 12 * (1 if 0.02 < k < 0.99 else 0)
    d.polygon([(cx - 34 + ox, cy - 36), (cx + 34 + ox, cy - 36), (cx + 24 + ox, cy + 34), (cx - 24 + ox, cy + 34)], fill=(24, 34, 66, 255))
    d.ellipse((cx - 38 + ox, cy - 46, cx + 38 + ox, cy - 26), fill=(24, 34, 66, 255))


# ------------------------------------------------------------------ objetos soltos
def d_lencol25(w, sh, a, t):
    """lençol branco puxado, caído da beirada da cama até quase o chão"""
    x0, x1, y0 = a["x0"], a["x1"], a["y0"]
    d = ImageDraw.Draw(w)
    pts = [(x0, y0)]
    for i in range(1, 9):
        xx = x0 + (x1 - x0) * i / 8
        pts.append((xx, y0 + 150 + 40 * math.sin(i * 1.7)))
    pts += [(x1, y0)]
    d.polygon(pts, fill=(222, 220, 214, 255), outline=LINEC)
    for i in range(1, 8):
        xx = x0 + (x1 - x0) * i / 8
        d.line((xx, y0 + 4, xx + 6, y0 + 130 + 30 * math.sin(i * 1.7)), fill=(150, 150, 166, 160), width=3)
    sh_ = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh_).ellipse((x0, y0 + 180, x1 + 40, y0 + 230), fill=(0, 0, 0, 90))
    w.alpha_composite(_tom(sh_.filter(ImageFilter.GaussianBlur(10)), 1, 1, 1))


def d_terco25(w, sh, a, t):
    """terço jogado (na cama ou no chão): contas vermelhas em curva e crucifixo dourado"""
    x, y = a["pos"]
    if a.get("dx"):
        x += _interp(sh, a["dx"], t)
    d = ImageDraw.Draw(w)
    n = 18
    for k in range(n):
        u = k / (n - 1)
        bx = x - 60 + u * 120 + 8 * math.sin(u * 9)
        by = y + 24 * math.sin(u * math.pi) + 6 * math.sin(u * 14)
        d.ellipse((bx - 5, by - 5, bx + 5, by + 5), fill=(130, 40, 44, 255), outline=LINEC)
    cx, cy = x + 60, y + 24
    d.line((cx, cy - 14, cx, cy + 24), fill=(214, 180, 90, 255), width=5)
    d.line((cx - 11, cy, cx + 11, cy), fill=(214, 180, 90, 255), width=5)


def d_retrato25(w, sh, a, t):
    """porta-retrato do aparador: em pé; cai e quebra no chão (cai=deixa); depois fica no chão com o vidro estilhaçado"""
    x, y = a["pos"]                                       # x, base sobre o aparador
    chao = a.get("chao", 1075)
    tc = cue(sh, a["cai"]) if a.get("cai") is not None else None
    if tc is None or t < tc:
        yy, ang, quebrado = y, 0, False
    else:
        u = t - tc
        yy = min(chao, y + 700 * u * u)
        ang = min(1.0, u * 2.2) * 80
        quebrado = yy >= chao
        if quebrado:
            ang = 80
    lay = Image.new("RGBA", (200, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(40, 200), (160, 200), (148, 24), (52, 24)], fill=(96, 64, 44, 255), outline=LINEC)
    d.rectangle((62, 44, 138, 176), fill=(206, 190, 160, 255), outline=LINEC)
    for dx, cc in ((-22, (230, 230, 234)), (22, (50, 34, 28))):
        d.ellipse((100 + dx - 14, 104, 100 + dx + 14, 136), fill=(222, 190, 160, 255))
        d.ellipse((100 + dx - 17, 92, 100 + dx + 17, 114), fill=cc + (255,))
        d.rectangle((100 + dx - 20, 138, 100 + dx + 20, 176), fill=(176, 160, 190, 255) if dx < 0 else (150, 170, 190, 255))
    if quebrado:
        for p in ((62, 44, 138, 176), (138, 44, 62, 176), (100, 44, 90, 176), (62, 110, 138, 96), (80, 60, 120, 150)):
            d.line(p, fill=(255, 255, 255, 230), width=2)
    lay = lay.rotate(ang, resample=Image.BILINEAR, center=(100, 200))
    s = a.get("esc", 1.0)
    if s != 1.0:
        lay = lay.resize((int(200 * s), int(220 * s)), Image.LANCZOS)
    w.alpha_composite(_tom(lay, 0.85, 0.9, 1.05), (int(x - 100 * s), int(yy - 200 * s)))
    if quebrado:
        d2 = ImageDraw.Draw(w)
        for dx, dy in ((-70, 6), (60, 4), (-30, 12), (90, 10)):
            d2.polygon([(x + dx, yy + dy), (x + dx + 10, yy + dy - 5), (x + dx + 16, yy + dy + 4)], fill=(220, 230, 245, 200))


def d_trinca25(w, sh, a, t):
    """o vidro da janela do quarto trinca (cresce em estrela a partir de um ponto)"""
    vx0, vy0, vx1, vy1 = C.QT_VIDRO
    u = ease((t - cue(sh, a["de"])) / 0.5)
    cx, cy = a.get("pos", ((vx0 + vx1) // 2 + 60, (vy0 + vy1) // 2))
    d = ImageDraw.Draw(w)
    rng = np.random.default_rng(4)
    for k in range(9):
        ang = k * 0.7 + rng.uniform(-0.2, 0.2)
        L = (140 + rng.uniform(0, 200)) * u
        pts = [(cx, cy)]
        x, y = cx, cy
        for j in range(4):
            x += math.cos(ang + rng.uniform(-0.3, 0.3)) * L / 4
            y += math.sin(ang + rng.uniform(-0.3, 0.3)) * L / 4
            pts.append((x, y))
        pts = [(min(max(px, vx0), vx1), min(max(py, vy0), vy1)) for px, py in pts]
        d.line(pts, fill=(235, 242, 255, 230), width=2)


def d_terco_chao(w, sh, a, t):
    d_terco25(w, sh, a, t)


# ------------------------------------------------------------------ o galo (perfil olhando pra esquerda; de frente quando "olha")
def d_galo25(w, sh, a, t):
    S = 2
    h = a["h"]
    u = h / 100.0
    cw, ch = int(80 * u), int(125 * u)
    ox, oy = 40 * u, 112 * u
    lay = Image.new("RGBA", (cw * S, ch * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    LW = max(2, int(0.9 * u * S))

    def p(x, y):
        return ((ox + x * u) * S, (oy + y * u) * S)

    def poly(pts, fill, out=True):
        d.polygon([p(*q) for q in pts], fill=fill, outline=LINEC if out else None, width=LW)
    k = 0.0
    for t0, t1 in a.get("canta", []):
        t0, t1 = cue(sh, t0), cue(sh, t1)
        if t0 <= t <= t1:
            k = max(k, math.sin(math.pi * (t - t0) / (t1 - t0)) ** 0.5)
    olha = a.get("olha") is not None and t >= cue(sh, a["olha"])
    breath = math.sin(t * 2.2) * 0.35
    for lx in (-5, 6):
        d.line((*p(lx, -32), *p(lx, -2)), fill=(214, 168, 50, 255), width=int(2.4 * u * S))
        d.line((*p(lx, -32), *p(lx, -2)), fill=LINEC, width=max(1, LW // 2))
        for dx in (-9, -4, 3):
            d.line((*p(lx, -1), *p(lx + dx, 1.5)), fill=(214, 168, 50, 255), width=int(1.6 * u * S))
    sw = math.sin(t * 1.3) * 1.2
    for i, (cor_, ex_, ey_) in enumerate((((26, 84, 70), 46 + sw, -96), ((130, 44, 26), 41, -90), ((20, 62, 62), 50 + sw, -84), ((26, 84, 70), 36, -98))):
        pts = []
        for s_ in np.linspace(0, 1, 12):
            bx = 22 + (ex_ - 22) * s_ + 8 * math.sin(math.pi * s_) * (1 if i % 2 else 0.6)
            by = -56 + (ey_ + 56) * s_
            pts.append(p(bx, by))
        d.line(pts, fill=LINEC, width=int(5.6 * u * S), joint="curve")
        d.line(pts, fill=cor_ + (255,), width=int(4.2 * u * S), joint="curve")
    pf = 1 + 0.07 * k
    poly([(-23 * pf, -54), (-15, -68 + breath), (6, -68 + breath), (23, -62), (27, -48), (15, -33), (-6, -29), (-21, -38 + 0)], (176, 54, 30))
    poly([(-20, -42), (-6, -31), (14, -34), (22, -46), (4, -40)], (120, 34, 24), out=False)
    poly([(-8, -62), (10, -62), (18, -50), (8, -40), (-8, -46)], (130, 40, 24))
    for j in range(4):
        d.line((*p(-4 + j * 5, -58), *p(-2 + j * 5, -44)), fill=(80, 22, 16, 220), width=max(1, LW // 2))
    hy = -88 - 6 * k
    hx = -20 - 3 * k
    poly([(-23, -54), (-26, -72), (hx - 2, hy + 4), (hx + 8, hy + 4), (-8, -62)], (214, 132, 40))
    for j in range(5):
        d.line((*p(-22 + j * 3, -58 - j * 3), *p(-27 + j * 3, -52 - j * 3)), fill=(150, 80, 20, 255), width=max(1, LW // 2))
    if not olha:
        d.ellipse((*p(hx - 7.5, hy - 7.5), *p(hx + 7.5, hy + 7.5)), fill=(196, 84, 40, 255), outline=LINEC, width=LW)
        for cx_, cy_, r_ in ((0, -8.5, 3.6), (4, -8.8, 3.4), (-3.6, -8, 3.2)):
            d.ellipse((*p(hx + cx_ - r_, hy + cy_ - r_), *p(hx + cx_ + r_, hy + cy_ + r_)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
        op = 6.5 * k
        poly([(hx - 6, hy - 3.2), (hx - 18, hy - 1.5 - op * 0.2), (hx - 6, hy + 0.6)], (236, 190, 50))
        poly([(hx - 6, hy + 0.9), (hx - 16, hy + 1.8 + op), (hx - 6, hy + 3.6)], (226, 176, 44))
        d.ellipse((*p(hx - 9, hy + 3.5), *p(hx - 4.8, hy + 9.5 + 1.5 * k)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
        d.ellipse((*p(hx - 4.5, hy - 4.6), *p(hx - 0.2, hy - 0.4)), fill=(250, 240, 200, 255), outline=LINEC, width=max(1, LW // 2))
        d.ellipse((*p(hx - 3.6, hy - 3.6), *p(hx - 1.4, hy - 1.4)), fill=(20, 10, 10, 255))
        if k > 0.15:
            for i in range(3):
                r_ = (8 + i * 6 + 4 * k) * u * S
                cx0, cy0 = p(hx - 17, hy + 1)
                d.arc((cx0 - r_, cy0 - r_, cx0 + r_, cy0 + r_), 150, 210, fill=(255, 245, 210, int(180 * k / (1 + i * 0.5))), width=max(2, int(0.8 * u * S)))
    else:
        d.ellipse((*p(hx - 8.5 - 2, hy - 8.5), *p(hx + 8.5 - 2, hy + 8.5)), fill=(196, 84, 40, 255), outline=LINEC, width=LW)
        for cx_ in (-6, -2, 2):
            d.ellipse((*p(hx - 2 + cx_ - 3.2, hy - 12), *p(hx - 2 + cx_ + 3.2, hy - 6)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
        for sx_ in (-4.2, 4.2):
            ex_ = hx - 2 + sx_
            d.ellipse((*p(ex_ - 2.6, hy - 4.2), *p(ex_ + 2.6, hy + 0.8)), fill=(250, 240, 200, 255), outline=LINEC, width=max(1, LW // 2))
            d.ellipse((*p(ex_ - 1.2, hy - 3), *p(ex_ + 1.2, hy - 0.4)), fill=(20, 10, 10, 255))
        poly([(hx - 4.4, hy + 1.8), (hx + 0.4, hy + 1.8), (hx - 2, hy + 7.5 + 3 * k)], (236, 190, 50))
        for sx_ in (-5.6, 1.6):
            d.ellipse((*p(hx - 2 + sx_ - 1.8, hy + 5.6), *p(hx - 2 + sx_ + 1.8, hy + 11.5)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
    im = lay.resize((cw, ch), Image.LANCZOS)
    esc = a.get("escuro", 0.78)
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] *= np.array((esc * 0.92, esc * 0.98, esc * 1.12), np.float32)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    if a.get("sil"):                                   # silhueta escura (sombra do galo passando na parede)
        arr = np.asarray(im, np.float32).copy()
        arr[..., :3] *= 0.05
        arr[..., 3] *= a["sil"]
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    if a.get("flip"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    x, y = a["x"], a["y"]
    if a.get("mov"):
        x, y, _ = _path(sh, a["mov"], t)
    w.alpha_composite(im, (int(x - 40 * u), int(y - 112 * u)))


# ------------------------------------------------------------------ a velha de camisola, de costas
def d_velha25(w, sh, a, t):
    S = 2
    x, y, h = a["x"], a["y"], a["h"]
    if a.get("mov"):
        x, y, h = _path(sh, a["mov"], t)
    u = h / 100.0
    cw, ch = int(60 * u), int(122 * u)
    ox, oy = 30 * u, 114 * u
    lay = Image.new("RGBA", (cw * S, ch * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    LW = max(2, int(0.8 * u * S))
    v = float(np.clip(_interp(sh, a.get("virar", []), t, 0.0), 0, 1))
    baixa = a.get("baixa", 2.5) * (1 - 0.6 * v)
    sway = math.sin(t * 0.9) * 0.5

    def p(px, py):
        return ((ox + (px + sway * (-py) / 100.0) * u) * S, (oy + py * u) * S)

    def poly(pts, fill, out=True):
        d.polygon([p(*q) for q in pts], fill=fill, outline=LINEC if out else None, width=LW)
    gown = a.get("camisola", (178, 168, 196))
    poly([(-11, -78), (11, -78), (14, -60), (22, -3), (-22, -3), (-14, -60)], gown)
    poly([(2, -78), (11, -78), (14, -60), (22, -3), (7, -3)], tuple(min(255, int(c * 1.14)) for c in gown), out=False)
    for xx in (-14, -7, 0, 8, 15):
        d.line((*p(xx * 0.6, -62), *p(xx * 1.3, -6)), fill=(110, 100, 130, 160), width=max(1, LW // 2))
    for fx, fy in ((-8, -40), (6, -30), (-3, -20), (10, -52), (-12, -14), (2, -48)):               # flores da camisola
        d.ellipse((*p(fx - 1.6, fy - 1.6), *p(fx + 1.6, fy + 1.6)), fill=(226, 150, 170, 230))
    skin = (198, 166, 144, 255)
    for sg in (-1, 1):
        d.line((*p(sg * 11, -76), *p(sg * 16, -52), *p(sg * 14.5, -30)), fill=LINEC, width=int(3.0 * u * S), joint="curve")
        d.line((*p(sg * 11, -76), *p(sg * 16, -52), *p(sg * 14.5, -30)), fill=skin, width=int(1.9 * u * S), joint="curve")
        d.ellipse((*p(sg * 14.5 - 2, -32), *p(sg * 14.5 + 2, -28)), fill=skin, outline=LINEC, width=max(1, LW // 2))
    d.rectangle((*p(-3, -82), *p(3, -77)), fill=skin)
    hc = (0.0 - 1.2 * v, -89 + baixa)
    d.ellipse((*p(hc[0] - 9.4, hc[1] - 9.8), *p(hc[0] + 9.4, hc[1] + 9.8)), fill=skin, outline=LINEC, width=LW)
    cab = (216, 218, 228, 255)
    hx0 = hc[0] - 5.6 * v
    d.ellipse((*p(hx0 - 9.8, hc[1] - 10.4), *p(hx0 + 9.8, hc[1] + 9.2)), fill=cab, outline=LINEC, width=LW)
    d.ellipse((*p(hx0 - 4.8 - 2 * v, hc[1] - 16), *p(hx0 + 4.8 - 2 * v, hc[1] - 7.4)), fill=cab, outline=LINEC, width=LW)
    for j in range(4):
        d.arc((*p(hx0 - 8 + j * 2, hc[1] - 9), *p(hx0 + 8 - j * 1, hc[1] + 8)), 200, 330, fill=(150, 152, 168, 200), width=max(1, LW // 2))
    im = lay.resize((cw, ch), Image.LANCZOS)
    tom = a.get("tom", 0.7)
    im = _tom(im, tom * 0.9, tom * 0.97, tom * 1.12)
    if a.get("fade_pe", True):                         # o capim e a névoa baixa escondem os pés
        arr = np.asarray(im, np.float32).copy()
        yy = np.arange(im.height, dtype=np.float32)[:, None]
        k = np.clip(1 - (yy - (oy - 0.14 * h)) / (0.16 * h), 0, 1)
        arr[..., 3] *= k
        im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    w.alpha_composite(im, (int(x - ox), int(y - oy)))


def d_zefa_jan25(w, sh, a, t):
    """a silhueta da dona Zefa (bobes, lamparina na mão) na janela acesa da casa dela. pos = centro do vão; k = escala"""
    cx, cy = a["pos"]
    k = a.get("k", 1.0)
    L = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    cor = (30, 14, 8, 255)
    hy = cy + 12 * k
    d.polygon([(cx - 36 * k, cy + 90 * k), (cx - 30 * k, cy + 30 * k), (cx + 30 * k, cy + 30 * k), (cx + 36 * k, cy + 90 * k)], fill=cor)
    d.ellipse((cx - 20 * k, hy - 22 * k, cx + 20 * k, hy + 26 * k), fill=cor)
    for i in range(7):                                                      # bobes
        ang = math.radians(-160 + i * 50)
        bx, by = cx + math.cos(ang) * 22 * k, hy - 4 * k + math.sin(ang) * 22 * k
        d.ellipse((bx - 7 * k, by - 5 * k, bx + 7 * k, by + 5 * k), fill=(60, 40, 36, 255))
    lx, ly = cx + 44 * k + math.sin(t * 1.3) * 2 * k, cy + 62 * k              # lamparina na mão
    d.line((cx + 28 * k, cy + 44 * k, lx, ly), fill=cor, width=max(2, int(8 * k)))
    d.rectangle((lx - 7 * k, ly - 4 * k, lx + 7 * k, ly + 14 * k), fill=(255, 200, 110, 255))
    w.alpha_composite(L.filter(ImageFilter.GaussianBlur(0.6)))
    g = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((lx - 30 * k, ly - 30 * k, lx + 30 * k, ly + 40 * k), fill=(255, 180, 90, 90))
    w.alpha_composite(g.filter(ImageFilter.GaussianBlur(14 * k)))


# ------------------------------------------------------------------ a sombra no vidro da janela do quarto
def d_sombra_jan25(w, sh, a, t):
    """sombra de gente colada do lado de fora do vidro. alt=[(deixa, y da cabeça)], inc = inclinação da cabeça (escuta), fala = cabeça mexe junto
    com a voz 'fala', bate=[deixas] (pancada no vidro), rosto = deixa em que o rosto aparece"""
    vx0, vy0, vx1, vy1 = C.QT_VIDRO
    cx = a.get("cx", (vx0 + vx1) // 2)
    hy = _interp(sh, a["alt"], t)
    jit = 0.0
    for kc in a.get("bate", []):
        dt = t - cue(sh, kc)
        if 0 <= dt < 0.22:
            jit += math.sin(dt * 90) * 5 * (1 - dt / 0.22)
    if a.get("fala") and _talk(sh, a["fala"], t):
        hy += math.sin(t * 22) * 3
    inc = a.get("inc", 0.0) * (_interp(sh, a["inc_k"], t) if a.get("inc_k") else 1.0)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cor = (6, 8, 18, 240)
    x0 = cx + jit
    r = a.get("r", 46)
    d.ellipse((x0 - r + inc * 20, hy - r, x0 + r + inc * 20, hy + r), fill=cor)
    d.polygon([(x0 - r * 0.45, hy + r * 0.8), (x0 + r * 0.45, hy + r * 0.8), (x0 + r * 2.4, hy + r * 2.4), (x0 + r * 3.0, hy + 900), (x0 - r * 3.0, hy + 900), (x0 - r * 2.4, hy + r * 2.4)], fill=cor)
    for sg in (-1, 1):
        d.line((x0 + sg * r * 2.0, hy + r * 2.4, x0 + sg * r * 2.5, hy + r * 5.2), fill=cor, width=int(r * 0.55))
    lay = lay.filter(ImageFilter.GaussianBlur(2.2))
    if a.get("rosto") is not None and t >= cue(sh, a["rosto"]):
        hi, hcx, hcy = rig.head_part(VO, 90, "grin", "open", 0.0, _talk(sh, "Q", t))
        k = ease((t - cue(sh, a["rosto"])) / 0.5)
        hi = _tom(hi, 0.78, 0.88, 1.0)
        al = hi.getchannel("A").point(lambda v: int(v * 0.96 * k))
        hi.putalpha(al)
        lay.alpha_composite(hi, (int(x0 - hcx), int(hy - hcy)))
    m = Image.new("L", w.size, 0)
    ImageDraw.Draw(m).rectangle((vx0, vy0, vx1, vy1), fill=255)
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
    w.alpha_composite(lay)
    for kc in a.get("bate", []):
        dt = t - cue(sh, kc)
        if 0 <= dt < 0.18:
            fl = Image.new("RGBA", w.size, (0, 0, 0, 0))
            ImageDraw.Draw(fl).ellipse((cx + 60, hy + 60, cx + 100, hy + 100), fill=(210, 225, 255, int(220 * (1 - dt / 0.18))))
            w.alpha_composite(fl.filter(ImageFilter.GaussianBlur(6)))


# ------------------------------------------------------------------ flash: a mão da vó com o dedo levantado (a regra do galo), sem cenário
def d_mao25(w, sh, a, t):
    ww, hh = w.size
    bgk = ("mao_bg",)
    if bgk not in _cache:
        yy = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
        xx = np.linspace(-1, 1, ww, dtype=np.float32)[None, :, None]
        base = (1 - yy) * np.array((92, 66, 52), np.float32) + yy * np.array((36, 24, 22), np.float32)
        n = base * (1 - 0.35 * xx ** 2) + np.random.default_rng(4).normal(0, 3, (hh, ww, 1))
        _cache[bgk] = Image.fromarray(np.clip(n, 0, 255).astype(np.uint8)).convert("RGBA")
    w.alpha_composite(_cache[bgk])
    lay = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    skin, pele_esc = (224, 192, 164, 255), (176, 140, 118, 255)
    cx, by = 1152, 1020
    d.polygon([(cx - 150, hh), (cx + 150, hh), (cx + 105, by + 120), (cx - 105, by + 120)], fill=skin, outline=LINEC)
    d.polygon([(cx - 175, hh), (cx + 175, hh), (cx + 150, 1190), (cx - 150, 1190)], fill=(236, 208, 218, 255), outline=LINEC)
    d.rounded_rectangle((cx - 140, by - 160, cx + 140, by + 130), 70, fill=skin, outline=LINEC, width=6)
    for fx in (-90, -36, 36):
        d.rounded_rectangle((cx + fx - 30, by - 230, cx + fx + 30, by - 70), 30, fill=skin, outline=LINEC, width=5)
    d.rounded_rectangle((cx - 190, by - 100, cx - 110, by - 10), 36, fill=skin, outline=LINEC, width=5)
    for k in range(5):
        d.arc((cx - 100 + k * 42, by - 130, cx - 58 + k * 42, by - 90), 190, 350, fill=pele_esc, width=3)
    dedo = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dedo)
    dd.rounded_rectangle((cx + 84 - 32, 250, cx + 84 + 32, by - 90), 32, fill=skin, outline=LINEC, width=6)
    for yk in (420, 490, 620):
        dd.line((cx + 58, yk, cx + 110, yk), fill=pele_esc, width=3)
    dd.rounded_rectangle((cx + 84 - 22, 256, cx + 84 + 22, 326), 22, fill=(240, 214, 200, 255), outline=LINEC, width=3)
    ang = math.sin((t - cue(sh, a["de"])) * 9) * 7
    dedo = dedo.rotate(ang, center=(cx + 84, by - 90), resample=Image.BILINEAR)
    lay.alpha_composite(dedo)
    w.alpha_composite(lay)
    vg = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    ImageDraw.Draw(vg).rectangle((0, 0, ww, hh), outline=(0, 0, 0, 255), width=160)
    w.alpha_composite(vg.filter(ImageFilter.GaussianBlur(80)))


# ------------------------------------------------------------------ celular (close): a ligação pra mãe
def d_celular25(w, sh, a, t):
    ww, hh = w.size
    k = ("cel_bg",)
    if k not in _cache:
        yy = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
        xx = np.linspace(-1, 1, ww, dtype=np.float32)[None, :, None]
        base = (1 - yy) * np.array((40, 44, 70), np.float32) + yy * np.array((22, 20, 32), np.float32)
        n = base * (1 - 0.45 * xx ** 2) + np.random.default_rng(5).normal(0, 3, (hh, ww, 1))
        _cache[k] = Image.fromarray(np.clip(n, 0, 255).astype(np.uint8)).convert("RGBA")
    w.alpha_composite(_cache[k])
    S = 1
    pw, ph = 440, 860
    ph_im = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph_im)
    d.rounded_rectangle((40, 40, pw + 40, ph + 40), 64, fill=(14, 14, 18, 255), outline=(60, 60, 70, 255), width=6)
    d.rounded_rectangle((62, 70, pw + 18, ph + 10), 48, fill=(16, 22, 34, 255))
    atendeu = a.get("atendeu") is not None and t >= cue(sh, a["atendeu"])
    seg = int(t - cue(sh, a["atendeu"])) if atendeu else 0
    # foto da mãe num círculo, nome, estado da chamada
    face, hcx, hcy = rig.head_part(MAE, 115, "calm", "open", 0.0, atendeu and _talk(sh, "M", t))
    circ = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
    cd = ImageDraw.Draw(circ)
    cd.ellipse((0, 0, 260, 260), fill=(70, 96, 120, 255))
    circ.alpha_composite(face, (130 - int(hcx), 130 - int(hcy) + 20))
    mk = Image.new("L", (260, 260), 0)
    ImageDraw.Draw(mk).ellipse((0, 0, 260, 260), fill=255)
    circ.putalpha(Image.fromarray(np.minimum(np.asarray(circ.getchannel("A")), np.asarray(mk))))
    ph_im.alpha_composite(circ, (pw // 2 + 40 - 130, 190))
    d.text((pw // 2 + 40, 520), "Mãe", font=font("Bold", 62), fill=(240, 240, 244, 255), anchor="mm")
    if atendeu:
        d.text((pw // 2 + 40, 600), f"00:{seg % 60:02d}", font=font("Medium" if False else "SemiBold", 44), fill=(120, 230, 150, 255), anchor="mm")
    else:
        pts = "." * (1 + int(t * 2) % 3)
        d.text((pw // 2 + 40, 600), "Chamando" + pts, font=font("SemiBold", 40), fill=(180, 190, 210, 255), anchor="mm")
    d.ellipse((pw // 2 + 40 - 52, 700, pw // 2 + 40 + 52, 804), fill=(220, 50, 50, 255))
    d.line((pw // 2 + 40 - 20, 744, pw // 2 + 40 + 20, 760), fill=(255, 255, 255, 255), width=7)
    d.rectangle((84, 100, 112, 118), fill=(200, 210, 230, 255))                                     # barrinha de sinal piscando
    if int(t * 2) % 2 == 0:
        d.rectangle((120, 90, 140, 118), fill=(200, 210, 230, 255))
    ph_im = ph_im.rotate(-5, resample=Image.BICUBIC, expand=True)
    glow = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((1152 - 240, 650 - 470, 1152 + 240, 650 + 470), 70, fill=(120, 170, 255, 70))
    w.alpha_composite(glow.filter(ImageFilter.GaussianBlur(50)))
    w.alpha_composite(ph_im, (1152 - ph_im.width // 2, 650 - ph_im.height // 2))
    if a.get("onda") is not None:                                                                  # ondas do alto-falante quando a voz sai
        t0, t1 = cue(sh, a["onda"][0]), cue(sh, a["onda"][1])
        if t0 <= t <= t1:
            for i in range(4):
                r = 120 + ((t * 120 + i * 60) % 240)
                al = int(200 * (1 - (r - 120) / 240))
                ImageDraw.Draw(w).arc((1152 + 40 - r, 330 - r, 1152 + 40 + r, 330 + r), 200, 340, fill=(255, 245, 210, al), width=6)
    vg = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    ImageDraw.Draw(vg).rectangle((0, 0, ww, hh), outline=(0, 0, 0, 255), width=150)
    w.alpha_composite(vg.filter(ImageFilter.GaussianBlur(80)))


def d_tela_cel25(w, sh, a, t):
    """o celular largado na cama, de tela acesa (pequeno)"""
    x, y = a["pos"]
    d = ImageDraw.Draw(w)
    d.rounded_rectangle((x - 40, y - 20, x + 40, y + 20), 6, fill=(20, 20, 26, 255), outline=LINEC)
    d.rounded_rectangle((x - 34, y - 15, x + 34, y + 15), 4, fill=(120, 180, 140, 255))
    g = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((x - 90, y - 50, x + 90, y + 50), fill=(130, 220, 170, 60))
    w.alpha_composite(g.filter(ImageFilter.GaussianBlur(16)))


# ------------------------------------------------------------------ poeira caindo, luz do luar nas telhas, gota
def d_poeira25(w, sh, a, t):
    x0, x1, y0, y1 = a["box"]
    t0 = cue(sh, a.get("de", 0))
    if t < t0:
        return
    rng = np.random.default_rng(a.get("seed", 3))
    n = a.get("n", 60)
    k = ease((t - t0) / 0.8)
    d = ImageDraw.Draw(w)
    for i in range(n):
        x = rng.uniform(x0, x1)
        v = rng.uniform(40, 110)
        ph = rng.uniform(0, 10)
        y = y0 + ((t * v + ph * 100) % (y1 - y0))
        r = rng.uniform(1.4, 3.4)
        al = int(a.get("alfa", 190) * k * (0.5 + 0.5 * math.sin(t * 2 + i)))
        d.ellipse((x + math.sin(t + i) * 6 - r, y - r, x + math.sin(t + i) * 6 + r, y + r), fill=(226, 224, 214, max(20, al)))
        if i % 5 == 0:
            d.line((x, y - 14, x, y), fill=(226, 224, 214, int(al * 0.5)), width=2)


def d_telhas25(w, sh, a, t):
    """o forro visto de baixo: o 'peso' que anda por cima (sombra que sobe no forro e luz de luar passando pelas frestas)"""
    x, y, _ = _path(sh, a["peso"], t)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((x - 260, y - 90, x + 260, y + 90), fill=(0, 0, 0, 120))
    d.ellipse((x - 140, y - 50, x + 140, y + 50), fill=(0, 0, 0, 120))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(40)))
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, dx in enumerate((-300, -120, 90, 280)):                                   # frestas de luar que passam por cima de cada passo
        v = max(0.0, 1 - abs(((t * 2.2 + i * 0.7) % 3.0) - 1.5) / 1.5)
        xx = x + dx + math.sin(t * 6 + i) * 4
        d.rectangle((xx - 3, y - 160, xx + 3, y + 160), fill=(170, 200, 255, int(150 * v)))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4)))
    if a.get("estala") is not None:
        for kc in a["estala"]:
            dt = t - cue(sh, kc)
            if 0 <= dt < 0.15:
                fl = Image.new("RGBA", w.size, (0, 0, 0, 0))
                ImageDraw.Draw(fl).ellipse((x - 40, y - 20, x + 40, y + 20), fill=(220, 235, 255, int(200 * (1 - dt / 0.15))))
                w.alpha_composite(fl.filter(ImageFilter.GaussianBlur(10)))


def d_gota25(w, sh, a, t):
    """uma gota escura e brilhante cai do batente até a maçaneta (pos = x; y0 -> y1)"""
    t0 = cue(sh, a["de"])
    x = a["x"]
    if t < t0:
        return
    u = t - t0
    y = a["y0"] + (a["y1"] - a["y0"]) * min(1.0, (u / 1.1) ** 2)
    d = ImageDraw.Draw(w)
    if u < 1.1:
        d.ellipse((x - 5, y - 8, x + 5, y + 8), fill=(30, 12, 14, 240))
        d.ellipse((x - 2, y - 5, x, y - 2), fill=(200, 200, 210, 220))
    else:
        r = 5 + min(14, (u - 1.1) * 30)
        d.ellipse((x - r, a["y1"] - 3, x + r, a["y1"] + 3), fill=(30, 12, 14, int(220 * max(0, 1 - (u - 1.1) / 1.5))))
    d.line((x, a["y0"] - 20, x, min(y, a["y0"] + 12)), fill=(30, 12, 14, 200), width=3)


# ------------------------------------------------------------------ o buraco da fechadura (anel preto em volta de um círculo)
def d_iris25(w, sh, a, t):
    cx, cy = a.get("pos", (1152, 648))
    r = a.get("r", 440) + math.sin(t * 1.7) * 6
    m = Image.new("L", w.size, 255)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r * 0.92, cx + r, cy + r * 0.92), fill=0)
    m = m.filter(ImageFilter.GaussianBlur(10))
    blk = Image.new("RGBA", w.size, (0, 0, 0, 255))
    blk.putalpha(m)
    w.alpha_composite(blk)
    rim = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse((cx - r - 6, cy - r * 0.92 - 6, cx + r + 6, cy + r * 0.92 + 6), outline=(120, 96, 60, 150), width=5)
    w.alpha_composite(rim.filter(ImageFilter.GaussianBlur(2)))


# ------------------------------------------------------------------ a fresta da porta de fundo: o quintal, a velha de costas, a dona Zefa
def _zefa_cabeca(t, sh, a, H, mouth):
    hi, hcx, hcy = rig.head_part(ZEFA, H, "scared", "open", 0.0, mouth)
    r = 0.4 * H                                                        # raio da cabeça em px (escala SS)
    lay = Image.new("RGBA", hi.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(9):                                                 # bobes de plástico em volta do cabelo
        ang = math.radians(-175 + i * 21)
        bx, by = hcx + math.cos(ang) * r * 1.02, hcy + math.sin(ang) * r * 0.98 - r * 0.1
        d.rounded_rectangle((bx - r * 0.13, by - r * 0.09, bx + r * 0.13, by + r * 0.09), int(r * 0.06), fill=(226, 130, 150, 255) if i % 2 else (130, 170, 226, 255), outline=LINEC, width=3)
    hi.alpha_composite(lay)
    return _tom(hi, 0.86, 0.94, 1.05), hcx, hcy


def d_fresta16(w, sh, a, t):
    cx = WW // 2
    fundo, _ = _img("fresta16_fundo")
    w.alpha_composite(fundo)
    mist = Image.new("RGBA", w.size, (0, 0, 0, 0))
    dm = ImageDraw.Draw(mist)
    for i in range(5):
        x = (i * 520 + t * 14 * (1 + i % 2)) % 2900 - 300
        dm.ellipse((x - 300, 900 + i * 50, x + 300, 980 + i * 50), fill=(120, 142, 196, 54))
    w.alpha_composite(mist.filter(ImageFilter.GaussianBlur(40)))
    # o galo no muro, olhando pra casa (aparece pelo vão)
    d_galo25(w, sh, dict(x=cx + 150, y=712, h=180, olha=None, escuro=0.7, canta=a.get("canta", [])), t)
    # a velha de costas (some quando a dona Zefa entra no quadro)
    if a.get("velha", True):
        d_velha25(w, sh, dict(x=cx - 20, y=1215, h=960, tom=0.82, virar=a.get("virar", []), baixa=0, camisola=(190, 180, 206), fade_pe=False), t)
    # dona Zefa: rosto grudado na fresta (entra, fala, cai), depois recua de costas pela névoa
    if a.get("rosto") is not None and t >= cue(sh, a["rosto"]):
        u = ease((t - cue(sh, a["rosto"])) / 0.25)
        cai = ease((t - cue(sh, a["cai"])) / 0.9) if a.get("cai") is not None else 0.0
        if cai < 1.0:
            mouth = _talk(sh, "Q", t) and int(t * 10) % 2 == 0
            face, hcx, hcy = _zefa_cabeca(t, sh, a, 560, mouth)
            sc = (0.6 + 0.4 * u) * (1 - 0.2 * cai)
            face = face.resize((int(face.width * sc), int(face.height * sc)), Image.LANCZOS)
            fx = cx + math.sin(t * 3) * 2 + (math.sin(t * 40) * 6 if (a.get("treme") and 0 < cai < 0.5) else 0)
            fy = 640 + 1300 * cai ** 1.5
            w.alpha_composite(face, (int(fx - hcx * sc), int(fy - hcy * sc)))
            pesc = Image.new("RGBA", w.size, (0, 0, 0, 0))
            ImageDraw.Draw(pesc).rounded_rectangle((fx - 190, fy + 330 * sc, fx + 190, 1400), 60, fill=(70, 100, 160, 255))
            w.alpha_composite(_tom(pesc, 0.7, 0.8, 1.0))
    if a.get("recua") is not None and t >= cue(sh, a["recua"]):
        u = (t - cue(sh, a["recua"])) / 3.0
        hz = 560 - 330 * min(1, u)
        im, ax_, ay_ = rig.draw_actor(ZEFA, int(hz), dict(rig.POSES["stand"]), "scared", "open", 0.0, False, None, False, back=False)
        im = _tom(im, 0.8, 0.88, 1.0)
        al = im.getchannel("A").point(lambda v: int(v * max(0, 1 - max(0, u - 0.6) / 0.4)))
        im.putalpha(al)
        w.alpha_composite(im, (int(cx + 40 - ax_ + 220 * min(1, u) * 0.3), int(1180 - 200 * min(1, u) - ay_)))
    frente, _ = _img("fresta16_frente")
    w.alpha_composite(frente)
    mold, _ = _img("fresta16_moldura")
    w.alpha_composite(mold)
    lat = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(lat).rectangle((0, 0, w.size[0], w.size[1]), outline=(0, 0, 0, 255), width=70)
    w.alpha_composite(lat.filter(ImageFilter.GaussianBlur(55)))


def d_mao_fresta25(w, sh, a, t):
    """a mão fria da dona Zefa passando pela fresta da porta de fundo (cozinha): o braço sai da fresta, apalpa a madeira até a tramela, puxa,
    agarra o pulso. pos = a fresta (x, y); trilha = [(deixa, x, y)] por onde a mão vai; fresta=[(deixa, largura)] largura do vão de luz"""
    fx, fy = a["pos"]
    lg = _interp(sh, a["fresta"], t) if a.get("fresta") else 6
    d = ImageDraw.Draw(w)
    d.polygon([(fx - lg / 2, 230), (fx + lg / 2, 230), (fx + lg / 2 + 4, 880), (fx - lg / 2 - 4, 880)], fill=(196, 218, 255, 255))
    g = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).polygon([(fx - lg, 230), (fx + lg, 230), (fx + lg * 2, 880), (fx - lg * 2, 880)], fill=(150, 190, 255, 90))
    w.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
    if a.get("mao") is None or t < cue(sh, a["mao"]) or (a.get("mao_ate") is not None and t >= cue(sh, a["mao_ate"])):
        return
    u = ease((t - cue(sh, a["mao"])) / 0.8)
    hx, hy = _path(sh, a["trilha"], t)[:2]
    ox, oy = fx, fy
    ex, ey = ox + (hx - ox) * (0.25 + 0.75 * u), oy + (hy - oy) * (0.25 + 0.75 * u)
    skin = (204, 198, 208, 255)
    d.line((ox, oy, ex, ey), fill=LINEC, width=50)
    d.line((ox, oy, ex, ey), fill=(60, 66, 104, 255), width=40)                                   # manga da camisola de fora
    ang = math.atan2(ey - oy, ex - ox)
    abre = 0.5 + 0.5 * math.sin(t * 5)
    ap = a.get("apalpa") is not None and cue(sh, a["apalpa"][0]) <= t <= cue(sh, a["apalpa"][1])
    d.ellipse((ex - 34, ey - 30, ex + 34, ey + 30), fill=skin, outline=LINEC, width=4)
    for i in range(5):                                                                            # dedos abertos
        fa = ang + math.radians(-55 + i * 27 + (12 * abre if ap else 0))
        x2, y2 = ex + math.cos(fa) * 82, ey + math.sin(fa) * 82
        d.line((ex, ey, x2, y2), fill=LINEC, width=23)
        d.line((ex, ey, x2, y2), fill=skin, width=16)


# ------------------------------------------------------------------ a "vó" do quintal, de corpo inteiro (só no final)
def d_coisa25(w, sh, a, t):
    """a coisa do quintal: a MESMA camisola de flor, coque, sorriso aberto demais, olhos fixos que refletem, pernas finas de penas ruivas e pés de
    galo com esporão. x,y = pés; h = altura; dir = pra que lado ela olha/anda; passo=[(deixa, dx)] andar; estende=deixa; inclina=[(deixa, 0..1)]
    (curva o corpo pra frente); boca=[(deixa, 0..1)] boca aberta"""
    x, y, h = a["x"], a["y"], a["h"]
    dx = _interp(sh, a["passo"], t) if a.get("passo") else 0.0
    if a.get("mov"):
        x, y, h = _path(sh, a["mov"], t)
        dx = 0
    inc = _interp(sh, a["inclina"], t) if a.get("inclina") else 0.0
    est = a.get("estende") is not None and t >= cue(sh, a["estende"])
    pose = dict(rig.POSES["stand"])
    pose["lean"] = 16 * inc
    pose["tilt"] = 5 * inc
    sgn = a.get("dir", 1)
    if est:
        u = ease((t - cue(sh, a["estende"])) / 0.7)
        pose["ra" if sgn > 0 else "la"] = (95 * sgn * u + (12 * sgn) * (1 - u), 8)
    boca = _interp(sh, a["boca"], t) if a.get("boca") else 0.0
    falando = _talk(sh, "Q", t) and int(t * 10) % 2 == 0
    im, ax, ay = rig.draw_actor(VO, h, pose, "grin", "open", 0.0, bool(boca > 0.5 or falando), None, False)
    fw = h / 100.0
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # pernas: pernas finas de penas ruivas até o pé de galo, por cima das pernas do boneco
    fy = ay
    hipy = fy - 0.255 * h
    for sg in (-1, 1):
        px = ax + sg * 0.05 * h
        top = fy - 0.36 * h
        d.polygon([(px - 0.03 * h, top), (px + 0.03 * h, top), (px + 0.022 * h, fy - 0.035 * h), (px - 0.022 * h, fy - 0.035 * h)], fill=(150, 66, 34, 255), outline=LINEC)
        for j in range(7):                                                                    # penas ruivas em camadas
            yy = top + j * (fy - 0.035 * h - top) / 7
            d.polygon([(px - 0.036 * h, yy), (px - 0.016 * h, yy + 0.05 * h), (px + 0.0, yy + 0.02 * h)], fill=(176, 80, 36, 255), outline=LINEC)
            d.polygon([(px + 0.036 * h, yy), (px + 0.016 * h, yy + 0.05 * h), (px + 0.0, yy + 0.02 * h)], fill=(124, 50, 28, 255), outline=LINEC)
        pf = (px, fy - 0.035 * h)                                                              # pé de galo: três dedos pra frente, esporão atrás
        for ddx in (-0.07, 0.0, 0.07):
            d.line((pf[0], pf[1], pf[0] + ddx * h * 1.1, fy + 0.006 * h), fill=LINEC, width=int(0.026 * h))
            d.line((pf[0], pf[1], pf[0] + ddx * h * 1.1, fy + 0.006 * h), fill=(214, 168, 60, 255), width=int(0.016 * h))
            d.polygon([(pf[0] + ddx * h * 1.1 - 0.008 * h, fy), (pf[0] + ddx * h * 1.1 + 0.008 * h, fy), (pf[0] + ddx * h * 1.2, fy + 0.02 * h)], fill=(40, 30, 24, 255))
        d.line((pf[0] + sg * 0.01 * h, pf[1] - 0.02 * h, pf[0] + sg * 0.04 * h, pf[1] - 0.07 * h), fill=(220, 214, 196, 255), width=int(0.014 * h))   # esporão
    im.alpha_composite(lay)
    # olhos que refletem como os de galinha à luz: brilho amarelo-esverdeado nos dois olhos
    hcx, hcy = ax + math.sin(math.radians(pose["lean"])) * 0.55 * h, ay - 0.79 * h * (1 - 0.06 * inc)
    for sx in (-0.09, 0.09):
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((hcx + sx * h - 0.035 * h, hcy - 0.03 * h, hcx + sx * h + 0.035 * h, hcy + 0.03 * h), fill=(230, 255, 140, 150))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(0.012 * h)))
    im = _tom(im, 0.9, 0.96, 1.08)
    w.alpha_composite(im, (int(x + dx - ax), int(y - ay)))


def d_fio25(w, sh, a, t):
    """fio de luz saindo da garganta da vó e entrando na coisa (de 'de' a 'ate'): de (x0,y0) a (x1,y1)"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if not (t0 <= t <= t1 + 1.0):
        return
    u = ease((t - t0) / (t1 - t0 + 1e-6))
    x0, y0 = a["p0"]
    x1, y1 = a["p1"]
    k = 1.0 if t <= t1 else max(0, 1 - (t - t1))
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    n = 30
    pts = []
    for i in range(int(n * u) + 1):
        s = i / n
        pts.append((x0 + (x1 - x0) * s, y0 + (y1 - y0) * s + math.sin(s * 8 - t * 9) * 12 * math.sin(math.pi * s)))
    if len(pts) > 1:
        d.line(pts, fill=(255, 244, 190, int(255 * k)), width=8)
        for p in pts[::3]:
            d.ellipse((p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7), fill=(255, 250, 220, int(220 * k)))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(7)))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))


# ------------------------------------------------------------------ closes: o retrato quebrado, as mãos
def d_retrato_close25(w, sh, a, t):
    """close do porta-retrato quebrado: a moça de olhar duro, de trança (tia Eulália) ao lado da vó mais nova; o vidro trincado"""
    ww, hh = w.size
    k = ("ret_bg",)
    if k not in _cache:
        yy = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
        xx = np.linspace(-1, 1, ww, dtype=np.float32)[None, :, None]
        base = (1 - yy) * np.array((70, 56, 60), np.float32) + yy * np.array((30, 24, 30), np.float32)
        n = base * (1 - 0.4 * xx ** 2) + np.random.default_rng(6).normal(0, 3, (hh, ww, 1))
        _cache[k] = Image.fromarray(np.clip(n, 0, 255).astype(np.uint8)).convert("RGBA")
    w.alpha_composite(_cache[k])
    d = ImageDraw.Draw(w)
    x0, y0, x1, y1 = 760, 170, 1544, 1010
    d.rounded_rectangle((x0 - 30, y0 - 30, x1 + 30, y1 + 30), 18, fill=(96, 64, 44, 255), outline=LINEC, width=6)
    d.rectangle((x0, y0, x1, y1), fill=(206, 190, 160, 255), outline=LINEC, width=4)
    for i in range(0, 780, 4):
        d.line((x0, y0 + i, x1, y0 + i), fill=(196, 180, 150, 90), width=1)
    for cx_, cab, trança, pele, blusa in ((1000, (222, 222, 228), False, (224, 192, 164), (190, 170, 196)), (1310, (40, 28, 22), True, (214, 180, 150), (120, 140, 170))):
        d.polygon([(cx_ - 150, y1), (cx_ - 110, y0 + 540), (cx_ + 110, y0 + 540), (cx_ + 150, y1)], fill=blusa + (255,), outline=LINEC)
        d.ellipse((cx_ - 100, y0 + 250, cx_ + 100, y0 + 520), fill=pele + (255,), outline=LINEC, width=5)
        d.pieslice((cx_ - 106, y0 + 236, cx_ + 106, y0 + 480), 180, 360, fill=cab + (255,), outline=LINEC, width=5)
        if trança:
            d.line((cx_ + 78, y0 + 380, cx_ + 96, y0 + 600, cx_ + 84, y0 + 740), fill=cab + (255,), width=40, joint="curve")
            d.line((cx_ - 40, y0 + 396, cx_ - 14, y0 + 386), fill=LINEC, width=8)                      # sobrancelhas duras
            d.line((cx_ + 14, y0 + 386, cx_ + 40, y0 + 396), fill=LINEC, width=8)
            d.line((cx_ - 28, y0 + 480, cx_ + 28, y0 + 480), fill=LINEC, width=6)                     # boca séria
        else:
            d.ellipse((cx_ - 40, y0 + 190, cx_ + 40, y0 + 270), fill=cab + (255,), outline=LINEC, width=4)     # coque
            d.arc((cx_ - 30, y0 + 450, cx_ + 30, y0 + 490), 20, 160, fill=LINEC, width=6)
        for sg in (-1, 1):
            d.ellipse((cx_ + sg * 40 - 8, y0 + 410, cx_ + sg * 40 + 8, y0 + 426), fill=LINEC)
    for p in ((x0 + 40, y0 + 20, x1 - 220, y1 - 30), (x1 - 80, y0 + 10, x0 + 380, y1 - 10), (x0 + 400, y0 + 200, x1 - 40, y0 + 330), (x0 + 500, y0, x0 + 620, y1)):
        d.line(p, fill=(255, 255, 255, 235), width=3)
    lat = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    ImageDraw.Draw(lat).rectangle((0, 0, ww, hh), outline=(0, 0, 0, 255), width=120)
    w.alpha_composite(lat.filter(ImageFilter.GaussianBlur(70)))


def d_maos25(w, sh, a, t):
    """close das mãos: a mão enrugada da vó (com o terço enrolado) por cima da mão da Duda; a vó aperta (nós brancos) ou solta (a mão abre e o terço cai)"""
    ww, hh = w.size
    k = ("maos_bg",)
    if k not in _cache:
        yy = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
        xx = np.linspace(-1, 1, ww, dtype=np.float32)[None, :, None]
        base = (1 - yy) * np.array((70, 58, 64), np.float32) + yy * np.array((28, 22, 28), np.float32)
        n = base * (1 - 0.4 * xx ** 2) + np.random.default_rng(7).normal(0, 3, (hh, ww, 1))
        _cache[k] = Image.fromarray(np.clip(n, 0, 255).astype(np.uint8)).convert("RGBA")
    w.alpha_composite(_cache[k])
    ts = cue(sh, a["solta"]) if a.get("solta") is not None else 1e9
    ab = ease((t - ts) / 0.8)
    d = ImageDraw.Draw(w)
    sk_d, sk_v, esc = (186, 136, 102, 255), (224, 192, 164, 255), (176, 140, 118, 255)
    d.polygon([(1180, hh), (1500, hh), (1440, 820), (1240, 780)], fill=sk_d, outline=LINEC)                # braço da Duda (vindo da direita-baixo)
    d.rounded_rectangle((1000, 560, 1360, 840), 90, fill=sk_d, outline=LINEC, width=6)
    for i in range(4):
        d.rounded_rectangle((820 + i * 4, 580 + i * 62, 1100, 628 + i * 62), 24, fill=sk_d, outline=LINEC, width=4)
    dx = 70 * ab
    d.polygon([(560 - dx, hh), (1000 - dx, hh), (940 - dx, 800), (640 - dx, 720)], fill=(236, 208, 218, 255), outline=LINEC)   # manga da camisola
    d.rounded_rectangle((640 - dx, 470, 1130 - dx * 0.4 + dx, 800), 110, fill=sk_v, outline=LINEC, width=6)
    for i in range(4):
        d.rounded_rectangle((860 - dx * 1.5, 470 + i * 70 - 40, 1230 - dx * 0.2, 470 + i * 70 + 20), 30, fill=sk_v, outline=LINEC, width=4)
        for j in range(3):
            d.arc((960 + j * 70 - dx, 470 + i * 70 - 30, 1010 + j * 70 - dx, 470 + i * 70 + 10), 190, 350, fill=esc, width=3)
    if ab < 0.5:
        for i in range(10):                                                                     # nós dos dedos brancos de tanto apertar
            d.ellipse((1020 + i * 22, 480 + (i % 4) * 66, 1040 + i * 22, 500 + (i % 4) * 66), fill=(240, 232, 222, int(255 * (1 - ab * 2))))
    # terço enrolado nos dedos; solto, cai
    cai = max(0.0, t - ts) if t >= ts else 0.0
    for j in range(16):
        u = j / 15
        bx = 1030 + math.sin(u * 5) * 110 - 40 * ab
        by = 620 + u * 420 + 520 * cai * cai * (0.4 + u)
        d.ellipse((bx - 11, by - 11, bx + 11, by + 11), fill=(130, 40, 44, 255), outline=LINEC, width=2)
    cx_, cy_ = 1030, 1060 + 520 * cai * cai * 1.4
    d.line((cx_, cy_ - 30, cx_, cy_ + 50), fill=(214, 180, 90, 255), width=9)
    d.line((cx_ - 22, cy_ + 2, cx_ + 22, cy_ + 2), fill=(214, 180, 90, 255), width=9)
    lat = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    ImageDraw.Draw(lat).rectangle((0, 0, ww, hh), outline=(0, 0, 0, 255), width=130)
    w.alpha_composite(lat.filter(ImageFilter.GaussianBlur(70)))


DESENHOS.update(png=d_png, cover25=d_cover25, fade25=d_fade25, nevoa25=d_nevoa25, relogio25=d_relogio25, relogio_par25=d_relogio_par25, vent25=d_vent25,
                porta25=d_porta25, tramela25=d_tramela25, chave25=d_chave25, pes_sombra25=d_pes_sombra25, vaso_jan25=d_vaso_jan25, lencol25=d_lencol25,
                terco25=d_terco25, retrato25=d_retrato25, trinca25=d_trinca25, galo25=d_galo25, velha25=d_velha25, zefa_jan25=d_zefa_jan25,
                sombra_jan25=d_sombra_jan25, mao25=d_mao25, celular25=d_celular25, tela_cel25=d_tela_cel25, poeira25=d_poeira25, telhas25=d_telhas25,
                gota25=d_gota25, iris25=d_iris25, fresta16=d_fresta16, mao_fresta25=d_mao_fresta25, coisa25=d_coisa25, fio25=d_fio25,
                retrato_close25=d_retrato_close25, maos25=d_maos25)


# ================================================================== cenas
JK = 0.502                                           # escala do quintal dentro do vidro da janela do quarto
QX0, QY0 = C.QU_CROP[0], C.QU_CROP[1]
VX0, VY0 = C.QT_VIDRO[0], C.QT_VIDRO[1]


def JAN(x, y):
    """ponto do quintal (coordenadas do cenário quintal16) -> ponto dentro do vidro da janela do quarto"""
    return VX0 + (x - QX0) * JK, VY0 + (y - QY0) * JK


GALO_Q = C.QU_GALO                                   # (1560, 640): pés do galo no muro
VELHA_Q = C.QU_VELHA                                 # (1300, 985): pés da velha no capim
ZEFA_JAN = (1880, 415)                               # centro da janela acesa da casa da dona Zefa
QY = C.QT_CHAO                                       # chão do quarto (pés)
CY = C.CO_CHAO                                       # chão do corredor (pés)
KY = 1020                                            # chão da cozinha (pés, perto da porta de fundo)
HD, HV = 640, 540                                    # alturas da Duda e da vó em pé no quarto


def GALO_J(**kw):
    gx, gy = JAN(*GALO_Q)
    base = dict(desenho="galo25", x=gx, y=gy, h=95, d25=1.3)
    base.update(kw)
    return base


def VELHA_J(mov=None, **kw):
    """a velha no capim, vista pelo vidro. mov em coordenadas do quintal [(deixa, x, y, h)]"""
    x, y = JAN(*VELHA_Q)
    base = dict(desenho="velha25", x=x, y=y, h=400 * JK, tom=0.62, baixa=3.0, d25=1.3)
    if mov:
        base["mov"] = [(c, *JAN(mx, my), mh * JK) for c, mx, my, mh in mov]
    base.update(kw)
    return base


def ZEFA_J():
    zx, zy = JAN(*ZEFA_JAN)
    return dict(desenho="zefa_jan25", pos=(zx, zy - 20), k=0.5, d25=1.3)


def SOMBRA(**kw):
    base = dict(desenho="sombra_jan25", d25=1.3, r=52)
    base.update(kw)
    return base


def RELOGIO_Q(horas):
    return dict(desenho="relogio25", horas=horas, d25=1.3)


def CAMA_VO(pose, fechado, dx=0.0, mov=None, d25=1.25, **kw):
    """a cama da vó (fundo + a vó com a cabeça no travesseiro). A manta vai à parte (MANTA_VO) pra cobrir o corpo."""
    base = dict(spec=VO, x=_fx(520 + (dx if not isinstance(dx, list) else 0)), y=_fy(C.QT_CAMA_V[2] + 280), h=500, keys=[(0, pose)], corte_y=C.QT_CAMA_V[2] + 108, mood="calm", d25=d25)
    if fechado:
        base["eyes_at"] = 0.001
    if mov:
        base["mov"] = mov
    base.update(kw)
    return [dict(desenho="png", nome="qt_cama_v_tras", d25=d25, dx=[(0, dx)] if not isinstance(dx, list) else dx), base]


def MANTA_VO(dx=0.0, d25=1.25):
    return dict(desenho="png", nome="qt_cama_v_manta", resp=3, d25=d25, dx=[(0, dx)] if not isinstance(dx, list) else dx)


def CAMA_V_VAZIA(dx=330.0, d25=1.25):
    return [dict(desenho="png", nome="qt_cama_v_tras", d25=d25, dx=[(0, dx)]), dict(desenho="png", nome="qt_cama_v_manta", d25=d25, dx=[(0, dx)])]


def CAMA_DUDA(pose="sit", keys=None, **kw):
    """a cama da Duda (direita): fundo da cama -> Duda sentada (pernas escondidas pela manta) -> manta"""
    base = dict(spec=DUDA, x=_fx(1940), y=_fy(C.QT_CAMA_D[2] + 8 + 0.255 * 560), h=560, keys=keys or [(0, pose)], corte_y=C.QT_CAMA_D[2] + 10, mood="scared",
                look=-0.8, d25=1.25, vivo=True)
    base.update(kw)
    return [dict(desenho="png", nome="qt_cama_d_tras", d25=1.25), base, dict(desenho="png", nome="qt_cama_d_manta", resp=2, d25=1.25)]


def CAMA_D_VAZIA():
    return [dict(desenho="png", nome="qt_cama_d_tras", d25=1.25), dict(desenho="png", nome="qt_cama_d_manta", d25=1.25)]


def PORTA_Q(abre, **kw):
    """a folha da porta do quarto (no quarto, à esquerda)"""
    return dict(desenho="porta25", nome="qt_porta_folha", abre=abre, d25=1.3, **kw)


def TERCO_NA_CAMA(dx=0):
    return dict(desenho="terco25", pos=(470 + dx, 796), d25=1.25)


def COVER(nome, de=None, some=None, **kw):
    d = dict(desenho="cover25", nome=nome, d25=1.0)
    if de is not None:
        d["de"] = de
    if some is not None:
        d["some"] = some
    d.update(kw)
    return d


def _ds(d, de, some):
    if de is not None:
        d["de"] = de
    if some is not None:
        d["some"] = some
    return d


def CORR(de=None, some=None, q_abre=((0, 0),), f_abre=((0, 0),), horas=(("0", "3:22"),), retrato_cai=None, tram_desl=((0, 0),), tram_cai=None, d25=1.0, cover=True):
    """o corredor como lugar (corte): fundo, folhas das portas, relógio de parede, retrato no aparador, tramela da porta da frente"""
    out = []
    if cover:
        out.append(_ds(dict(desenho="cover25", nome="corredor16_fundo", d25=d25), de, some))
    out.append(_ds(dict(desenho="porta25", nome="co_porta_f_folha", abre=list(f_abre), d25=d25), de, some))
    out.append(_ds(dict(desenho="porta25", nome="co_porta_q_folha", abre=list(q_abre), d25=d25), de, some))
    out.append(_ds(dict(desenho="relogio_par25", pos=C.CO_RELOGIO, horas=[(0 if h == "0" else h, tx) for h, tx in horas], d25=d25), de, some))
    out.append(_ds(dict(desenho="retrato25", pos=(1800, 690), esc=0.8, cai=retrato_cai, chao=1050, d25=d25), de, some))
    tr = dict(desenho="tramela25", pos=(255, 609), len=150, desl=list(tram_desl), d25=d25)
    if tram_cai is not None:
        tr["cai"] = tram_cai
    out.append(_ds(tr, de, some))
    return out


def DUDA_(x, y, h, keys, **kw):
    base = dict(spec=DUDA, x=_fx(x), y=_fy(y), h=h, keys=keys, mood="scared", vivo=True)
    base.update(kw)
    return base


def VO_(x, y, h, keys, **kw):
    base = dict(spec=VO, x=_fx(x), y=_fy(y), h=h, keys=keys, mood="calm", vivo=True)
    base.update(kw)
    return base


def _de(d, de=None, some=None):
    if de is not None:
        d["de"] = de
    if some is not None:
        d["some"] = some
    return d


def QUARTO_COVER(de, some, dx=330.0):
    """o quarto como lugar (corte): fundo, moldura da janela, cama da vó no meio; devolve (parte de trás, parte da frente)"""
    tras = [_ds(COVER("quarto16_fundo", camadas=["quarto16_janela"]), de, some),
            _ds(dict(desenho="png", nome="qt_cama_d_tras", d25=1.0), de, some),
            _ds(dict(desenho="png", nome="qt_cama_d_manta", d25=1.0), de, some),
            _ds(dict(desenho="png", nome="qt_cama_v_tras", d25=1.0, dx=[(0, dx)]), de, some)]
    frente = [_ds(dict(desenho="png", nome="qt_cama_v_manta", d25=1.0, dx=[(0, dx)]), de, some)]
    return tras, frente


VISUAL = {}

# ---------------------------------------------------------------- 0 — gancho: o galo canta, a velha no capim, Duda de olhos arregalados, a vó dorme de boca fechada
VISUAL[0] = dict(
    bg="quarto", tensao=0.4, foco=0.2,
    cam25=[(0, 1340, 435, 2.3, 0.0), (4.2, 1340, 435, 2.45, 0.0), (6.8, 1250, 690, 1.05, 0.0), (8.8, 1250, 700, 1.05, 0.0), (10.6, 700, 760, 1.6, 0.0),
           (12.6, 600, 745, 2.6, 0.0), (13.9, 545, 735, 3.5, 0.0), ("end", 545, 735, 3.5, 0.0)],
    actors=[GALO_J(canta=[(0.1, 1.5)]), VELHA_J(), dict(desenho="vent25", d25=1.3), RELOGIO_Q([(0, "3:10")])]
           + CAMA_VO("dorme", True) + [MANTA_VO(), TERCO_NA_CAMA()]
           + CAMA_DUDA("segura_rede", keys=[(0, "segura_rede")], look=-0.7, mood="scared") + [PORTA_Q([(0, 0)])])

# ---------------------------------------------------------------- 1 — a regra, o galo da dona Zefa, o vulto anda até a janela, "Duda, vem abrir a porta pra vó"
EXT = lambda de, some: [COVER("quintal16_fundo", de, some, camadas=["quintal16_janela"])]
VISUAL[1] = dict(
    bg="quarto", tensao=0.5, foco=0.2,
    cam25=[(0, 1250, 720, 1.0, 0.0), (7.0, 1250, 720, 1.08, 0.0), (8.2, 1250, 720, 1.08, 0.0), (8.3, 1152, 648, 1.0, 0.0), (10.1, 1152, 648, 1.0, 0.0), (10.2, 1250, 720, 1.1, 0.0), (13.8, 1100, 740, 1.3, 0.0), (14.6, 1340, 440, 2.3, 0.0), (24.0, 1340, 440, 2.5, 0.0),
           (24.4, 1380, 660, 1.25, 0.0), (33.0, 1380, 640, 1.25, 0.0), (36.0, 1570, 470, 1.6, 0.0), (38.8, 1580, 470, 1.65, 0.0), (39.4, 1400, 660, 1.5, 0.0),
           (44.4, 1250, 780, 1.25, 0.0), (44.6, 1340, 450, 2.3, 0.0), (49.6, 1340, 440, 2.3, 0.0), (51.6, 1700, 720, 1.3, 0.0), ("end", 1700, 720, 1.3, 0.0)],
    actors=([GALO_J(canta=[(40.4, 42.4)], olha=None), VELHA_J(virar=[(19.0, 0.0), (23.5, 0.9)], mov=[(0, *C.QU_VELHA, 400), (24.0, *C.QU_VELHA, 400)]),
             dict(desenho="vent25", gira=46.5, w=6.0, d25=1.3), RELOGIO_Q([(0, "3:10")]),
             SOMBRA(de=44.8, alt=[(44.8, 760), (46.2, 560), (48.4, 400), (50.0, 360)], inc=0.0)]
            + CAMA_VO("dorme", True) + [MANTA_VO(), TERCO_NA_CAMA()]
            + CAMA_DUDA("segura_rede", keys=[(0, "segura_rede"), (50.2, "cobre_boca")], look=-0.8, looks=[(11.5, -1.0), (14.3, -0.5), (44.6, -0.5)],
                        mood="scared", moods=[(44.6, "terrified")])
            + [PORTA_Q([(0, 0)]),
               dict(desenho="mao25", de=8.3, some=10.0, d25=0.6)]
            + EXT(24.4, 44.5)
            + [dict(desenho="galo25", x=GALO_Q[0], y=GALO_Q[1], h=190, canta=[(40.4, 42.4)], olha=39.9, escuro=0.82, d25=1.0, de=24.4, some=44.5),
               dict(desenho="velha25", x=VELHA_Q[0], y=VELHA_Q[1], h=400, tom=0.66, baixa=3.0, d25=1.0, de=24.4, some=44.5, fade_pe=True,
                    mov=[(24.4, *VELHA_Q, 400), (42.9, *VELHA_Q, 400), (46.0, 1250, 1230, 680)]),
               dict(desenho="zefa_jan25", pos=(ZEFA_JAN[0], ZEFA_JAN[1] - 20), k=1.0, d25=1.0, de=24.4, some=44.5),
               dict(desenho="nevoa25", y=920, d25=1.0, de=24.4, some=44.5)]))

# ---------------------------------------------------------------- 2 — o telefone: ela repete tudo o que Duda diz
_balanca_vo = [(0.3 + 0.55 * i, "dorme" if i % 2 == 0 else "dorme2") for i in range(10)]
_sacode = [(0.3 + 0.55 * i, "sacode" if i % 2 == 0 else "sacode2") for i in range(10)]
VISUAL[2] = dict(
    bg="quarto", tensao=0.7, foco=0.25,
    cam25=[(0, 800, 770, 1.5, 0.0), (6.0, 820, 770, 1.55, 0.0), (7.0, 1000, 760, 1.4, 0.0), (12.7, 1000, 740, 1.5, 0.0), (12.8, 1152, 648, 1.0, 0.0), (18.9, 1152, 648, 1.0, 0.0),
           (19.0, 1260, 620, 1.35, 0.0), (24.5, 1260, 620, 1.35, 0.0), (24.6, 1152, 648, 1.0, 0.0), (27.9, 1152, 648, 1.0, 0.0), (28.0, 1150, 660, 1.9, 0.0),
           (30.4, 1180, 650, 2.3, 0.0), (30.7, 1340, 440, 2.0, 0.0), (34.0, 1340, 440, 2.0, 0.0), (34.2, 1250, 740, 1.2, 0.0), (37.5, 1250, 740, 1.2, 0.0),
           (37.6, 1152, 648, 1.0, 0.0), (47.4, 1152, 648, 1.0, 0.0), (47.5, 1250, 740, 1.2, 0.0), (48.4, 1000, 780, 1.5, 0.0), ("end", 1050, 760, 1.35, 0.0)],
        actors=([GALO_J(canta=[(30.8, 33.2)]),
             dict(desenho="vent25", rodando=True, para=53.3, w=8.0, d25=1.3), RELOGIO_Q([(0, "3:10"), (30.6, "3:14")]),
             SOMBRA(alt=[(0, 330)], inc=0.9, inc_k=[(0, 0), (19.4, 1)], fala="D")]
            + CAMA_VO("dorme", True, keys=_balanca_vo[:10] + [(6.0, "dorme")]) + [MANTA_VO(), TERCO_NA_CAMA()]
            + CAMA_D_VAZIA() + [PORTA_Q([(0, 0)])]
            + [dict(spec=DUDA, x=_fx(1090), y=_fy(QY), h=HD, keys=_sacode[:10] + [(6.0, "reach")], flip=True, mood="scared", d25=1.0, some=7.0),
               dict(spec=DUDA, x=_fx(1090), y=_fy(QY), h=HD, keys=[(7.0, "stand"), (7.4, "phone"), (19.0, "sussurra_cel"), (28.0, "phone"), (30.6, "stand"),
                                                                     (47.6, "flinch")],
                    prop="phone", prop_until=48.3, mood="scared", moods=[(30.6, "terrified")], looks=[(7.0, 0.3), (19.0, 0.8), (30.6, 0.8)], vivo=True, d25=1.0,
                    de=7.0),
               dict(desenho="tela_cel25", pos=(880, 790), de=48.6, d25=1.0),
               dict(desenho="celular25", atendeu=13.0, de=12.8, some=19.0, d25=0.6),
               dict(desenho="celular25", atendeu=13.0, de=24.6, some=28.0, d25=0.6),
               dict(desenho="celular25", atendeu=13.0, onda=(37.9, 41.5), de=37.6, some=47.5, d25=0.6)]))
VISUAL[2]["fx"] = dict(shake=(47.7, 48.3))

# ---------------------------------------------------------------- 3 — o telhado: o peso anda por cima, a cama vai pro meio, a maçaneta gira
_pull = [(20.3, 0), (24.7, 330)]
VISUAL[3] = dict(
    bg="quarto", tensao=0.8, foco=0.25,
    cam25=[(0, 1200, 760, 1.25, 0.0), (7.0, 1200, 740, 1.35, 0.0), (8.5, 1150, 650, 1.0, 0.0), (17.4, 1150, 650, 1.0, 0.0), (17.6, 1100, 760, 1.2, 0.0),
           (20.0, 900, 780, 1.3, 0.0), (25.0, 900, 780, 1.3, 0.0), (25.6, 1152, 648, 1.0, 0.0), (28.2, 1152, 648, 1.0, 0.0), (28.4, 300, 560, 1.7, 0.0),
           (35.6, 220, 560, 1.9, 0.0), (36.4, 300, 620, 1.7, 0.0), (41.0, 330, 630, 1.6, 0.0), (42.0, 900, 720, 1.15, 0.0), ("end", 900, 720, 1.15, 0.0)],
    actors=([GALO_J(canta=[(18.2, 20.2)]), dict(desenho="vent25", balanca=7.4, d25=1.3),
             RELOGIO_Q([(0, "3:14"), (18.0, "3:18")]),
             SOMBRA(alt=[(0, 330)], inc=0.9, fala="Q", d25=1.3, some=7.4)]
            + CAMA_VO("dorme", True, dx=_pull, mov=[(20.3, 520 / 2304, _fy(C.QT_CAMA_V[2] + 335), 500), (24.7, 850 / 2304, _fy(C.QT_CAMA_V[2] + 335), 500)])
            + [MANTA_VO(dx=_pull), dict(desenho="terco25", pos=(470, 796), d25=1.25, dx=_pull)]
            + CAMA_D_VAZIA()
            + [PORTA_Q([(0, 0), (35.0, 0), (36.8, 0.35)], macaneta=[31.9], manc=(293, 555)),
               dict(desenho="gota25", x=293, y0=178, y1=548, de=29.4, d25=1.3),
               dict(desenho="poeira25", box=(380, 760, 0, 900), de=25.2, n=70, seed=5, d25=1.0),
               dict(desenho="poeira25", box=(430, 640, 560, 800), de=16.9, n=26, seed=9, alfa=230, d25=1.0),
               dict(spec=DUDA, x=_fx(1150), y=_fy(QY), h=HD, keys=[(0, "hands_face"), (17.2, "flinch"), (19.0, "puxa_cama"), (25.4, "flinch")], mood="scared",
                    moods=[(8.0, "terrified")], looks=[(0, 0.2), (8.4, -0.4), (25.4, -0.9)], flip=False, vivo=True, d25=1.0, some=17.2),
               dict(spec=DUDA, x=_fx(1560), y=_fy(QY), h=HD, keys=[(17.2, "flinch"), (19.0, "puxa_cama"), (25.4, "flinch")], flip=True, mood="terrified",
                    looks=[(17.2, -0.8)], passos=(17.5, 24.7), vivo=True, d25=1.0, de=17.2,
                    mov=[(17.2, _fx(1560), _fy(QY), HD), (19.4, _fx(1100), _fy(QY), HD), (20.3, _fx(1100), _fy(QY), HD), (24.7, _fx(1430), _fy(QY), HD)]),
               COVER("forro16_fundo", 8.5, 17.4), dict(desenho="telhas25", peso=[(8.5, 1950, 600, 0), (15.0, 760, 620, 0), (17.4, 520, 600, 0)], estala=[11, 13, 15],
                                                      de=8.5, some=17.4, d25=1.0),
               dict(desenho="poeira25", box=(0, 2304, 0, 1296), de=9.0, some=17.4, n=140, seed=2, d25=1.0),
               COVER("forro16_fundo", 25.6, 28.4), dict(desenho="telhas25", peso=[(25.6, 1300, 600, 0), (27.7, 330, 610, 0), (28.4, 330, 610, 0)], de=25.6, some=28.4,
                                                       d25=1.0),
               dict(desenho="poeira25", box=(0, 800, 0, 1296), de=26.0, some=28.4, n=80, seed=7, d25=1.0)]))

# ---------------------------------------------------------------- 4 — a chave: corre pelo corredor, o vaso, a tramela
_chg = dict(d25=1.35)
VISUAL[4] = dict(
    bg="corredor", tensao=0.8, foco=0.25, fx=dict(shake=(28.3, 30.2)),
    cam25=[(0, 1250, 740, 1.05, 0.0), (4.0, 800, 740, 1.1, 0.0), (6.0, 700, 740, 1.1, 0.0), (15.8, 650, 740, 1.1, 0.0), (16.2, 1152, 648, 1.0, 0.0),
           (31.0, 1152, 648, 1.0, 0.0), (31.4, 700, 740, 1.1, 0.0), (36.0, 700, 740, 1.15, 0.0), (38.0, 900, 740, 1.1, 0.0), ("end", 1100, 740, 1.05, 0.0)],
    actors=([dict(desenho="porta25", nome="co_porta_f_folha", abre=[(0, 0)], d25=1.35),
             dict(desenho="tramela25", pos=(255, 609), len=150, desl=[(0, 1), (23.6, 1), (25.8, 0)], d25=1.35),
             dict(desenho="relogio_par25", pos=C.CO_RELOGIO, horas=[(0, "3:22")], d25=1.35),
             dict(desenho="retrato25", pos=(1800, 690), esc=0.8, d25=1.35),
             dict(desenho="porta25", nome="co_porta_q_folha", abre=[(0, 0.35)], d25=1.35),
             DUDA_(1370, CY, 640, [(0.3, "run"), (4.0, "flinch"), (5.0, "stand")], walk=(0.3, 4.4, _fx(1370), _fx(560)), mood="scared", moods=[(5.4, "terrified")],
                   some=16.0),
             COVER("porta16_fundo", 16.2, 31.4),
             dict(desenho="vaso_jan25", pos=(1152, 186), mexe=[(16.2, 0), (17.0, 0.5), (19.0, 1.0)], de=16.2, some=31.4, d25=1.0),
             dict(desenho="pes_sombra25", pos=(1140, 1004), de=16.2, some=31.4, d25=1.0),
             dict(desenho="chave25", pos=(1311, 918), de=21.0, gira=22.4, esc=1.1, d25=1.0, some=31.4),
             dict(desenho="tramela25", pos=(1250, 800), len=170, esp=20, desl=[(0, 1), (23.6, 1), (25.8, 0)], de=16.2, some=31.4, d25=1.0),
             DUDA_(1090, 1190, 700, [(16.2, "stand"), (23.4, "reach"), (26.8, "stand")], costas=True, de=16.2, some=31.4),
             DUDA_(560, CY, 640, [(31.4, "stand"), (36.0, "flinch")], de=31.4, mood="terrified", looks=[(31.4, 0.2), (32.6, 0.9)])]))

# ---------------------------------------------------------------- 5 — a fresta: a "vó" de costas, o rosto da dona Zefa, a mão, a mordida
_cz = [dict(desenho="relogio_par25", pos=(C.CZ_RELOGIO[0] + 160, C.CZ_RELOGIO[1], C.CZ_RELOGIO[2]), horas=[(0, "3:22"), (51.8, "3:26")], d25=1.35)]
_pexp = _de(dict(desenho="fresta16", virar=[(11.0, 0.0), (13.0, 0.35)], rosto=15.4, d25=1.0), 6.6, 36.0)
VISUAL[5] = dict(
    bg="cozinha", tensao=0.9, foco=0.25,
    cam25=[(0, 700, 720, 1.2, 0.0), (5.4, 1250, 700, 1.5, 0.0), (6.4, 1450, 700, 1.9, 0.0), (6.5, 1152, 648, 1.0, 0.0), (35.8, 1152, 648, 1.05, 0.0),
           (36.0, 1350, 700, 1.4, 0.0), (45.0, 1500, 700, 1.7, 0.0), (53.0, 1500, 700, 1.8, 0.0), (60.0, 1520, 720, 2.1, 0.0), (66.5, 1560, 730, 2.3, 0.0),
           (67.9, 1152, 648, 1.0, 0.0), (68.0, 1152, 648, 1.0, 0.0), (73.0, 1152, 648, 1.05, 0.0), (73.2, 1400, 720, 1.5, 0.0), ("end", 1400, 720, 1.4, 0.0)],
    actors=(_cz + [
        dict(desenho="tramela25", pos=(1648, 560), len=150, esp=14, desl=[(0, 0), (48.1, 0), (49.4, 1), (72.5, 1), (73.6, 0)], treme=[(49.9, 51.8)], d25=1.35),
        dict(desenho="mao_fresta25", pos=(1642, 600), fresta=[(0, 6), (49.9, 6), (51.6, 70), (72.0, 70)], mao=40.6, mao_ate=68.2, apalpa=(44.4, 47.2),
             trilha=[(40.6, 1660, 720), (44.4, 1700, 640), (47.0, 1705, 575), (48.2, 1695, 570), (50.0, 1690, 620), (60.0, 1675, 690), (60.6, 1655, 690),
                     (67.0, 1655, 690)], d25=1.35),
        DUDA_(300, KY, 600, [(0.3, "stand")], passos=(0.3, 5.8), mood="scared",
              mov=[(0.3, _fx(300), _fy(KY), 600), (5.8, _fx(1450), _fy(KY), 600)], some=6.6),
        _pexp,
        DUDA_(1450, KY, 600, [(36.0, "flinch"), (40.0, "stand"), (53.6, "empurra"), (61.0, "empurra"), (66.8, "reach")], mood="terrified", de=36.0, some=68.0,
              looks=[(36.0, 0.9)]),
        _de(dict(desenho="fresta16", rosto=68.0, cai=68.3, recua=70.3, treme=True, d25=1.0), 68.0, 73.2),
        DUDA_(1450, KY, 600, [(73.2, "reach_up"), (75.0, "stand")], mood="scared", de=73.2, looks=[(73.2, 0.8)])]))

# ---------------------------------------------------------------- 6 — a vó que levantou: de olhos abertos, arrasta a neta, a voz da porta fala pela boca dela
_vo_vozes = Vozes("V", "Q")
VISUAL[6] = dict(
    bg="quarto", tensao=0.95, foco=0.3,
    cam25=[(0, 500, 760, 1.3, 0.0), (1.4, 480, 760, 1.35, 0.0), (5.0, 900, 760, 1.2, 0.0), (9.0, 1250, 760, 1.3, 0.0), (17.0, 1330, 520, 1.7, 0.0),
           (21.0, 1330, 760, 1.6, 0.0), (27.0, 1200, 760, 1.3, 0.0), (31.5, 600, 780, 1.4, 0.0), (33.6, 400, 780, 1.5, 0.0), (34.0, 1152, 648, 1.0, 0.0),
           (36.0, 1250, 700, 1.3, 0.0), (47.0, 1400, 700, 1.4, 0.0), (49.2, 1400, 700, 1.4, 0.0), (49.3, 1152, 648, 1.0, 0.0), (49.5, 1500, 720, 1.5, 0.0),
           (53.0, 1560, 720, 1.7, 0.0), (55.0, 1530, 700, 2.3, 0.0), (63.0, 1530, 700, 2.4, 0.0), (66.8, 1500, 720, 1.7, 0.0), ("end", 1450, 720, 1.5, 0.0)],
    actors=([GALO_J(canta=[]), dict(desenho="vent25", d25=1.3), RELOGIO_Q([(0, "3:29")]),
             SOMBRA(alt=[(0, 400)], r=62)]
            + CAMA_V_VAZIA(330.0) + CAMA_D_VAZIA()
            + [dict(desenho="lencol25", x0=1010, x1=1330, y0=820, d25=1.0), dict(desenho="terco25", pos=(820, 1110), d25=1.0),
               PORTA_Q([(0, 0.9)]),
               DUDA_(120, QY, HD, [(0.1, "run"), (1.3, "hands_face")], walk=(0.1, 1.4, _fx(140), _fx(470)), mood="terrified", noblink=True, some=34.0,
                     looks=[(0, 0.5), (3.0, 0.9)]),
               VO_(1340, QY, HV, [(0, "sonambula"), (27.8, "sonambula")], costas=True, costas_ate=27.5, noblink=True, walk=(27.8, 31.9, _fx(1340), _fx(260)),
                   mood="calm", some=33.4, talk_voice="V"),
               COVER("corredor16_fundo", 34.0, 49.3)]
            + CORR(34.0, 49.3, q_abre=[(0, 0.95)], horas=(("0", "3:29"),), retrato_cai=46.8, tram_desl=[(0, 0)], cover=False)
            + [VO_(1340, CY, HV, [(34.2, "sonambula")], walk=(34.2, 48.5, _fx(1340), _fx(2080)), mood="calm", noblink=True, de=34.0, some=49.3, d25=1.0,
                   passos=None),
               DUDA_(1110, CY, 680, [(34.2, "reach"), (43.0, "flinch"), (44.5, "flinch"), (46.6, "hands_up")], walk=(34.2, 48.5, _fx(1110), _fx(1850)),
                     mood="terrified", de=34.0, some=49.3, noblink=True)]
            + [COVER("cozinha16_fundo", 49.3, None), dict(desenho="relogio_par25", pos=(C.CZ_RELOGIO[0] + 160, C.CZ_RELOGIO[1], C.CZ_RELOGIO[2]),
                                                        horas=[(0, "3:29")], d25=1.0, de=49.3),
               dict(desenho="tramela25", pos=(1648, 560), len=150, esp=14, desl=[(0, 0)], sobe=[(50.5, 0), (52.0, 14)], de=49.3, d25=1.0),
               dict(desenho="mao_fresta25", pos=(1642, 600), fresta=[(0, 6)], d25=1.0, de=49.3),
               VO_(1520, KY, HV, [(49.3, "reach_up"), (54.6, "stand")], costas=True, costas_ate=54.6, noblink=True, mood="calm",
                   moods=[(55.6, "grin")], looks=[(54.7, -0.9)], talk_voice=_vo_vozes, de=49.3),
               DUDA_(1360, KY, 600, [(49.3, "reach_up"), (67.4, "flinch")], mood="terrified", noblink=True, de=49.3,
                     mov=[(49.3, _fx(1360), _fy(KY), 600), (67.4, _fx(1360), _fy(KY), 600), (69.6, _fx(1200), _fy(KY), 600)], passos=(67.4, 69.6), looks=[(54.7, 0.9)])]))

# ---------------------------------------------------------------- 7 — a porta trancada: a vó presa, a fechadura, a vó de verdade
_qc, _qf = QUARTO_COVER(8.0, 12.7)
_qc2, _qf2 = QUARTO_COVER(30.5, 45.9)
_qc3, _qf3 = QUARTO_COVER(56.0, None)
_bate = [17.3, 18.2, 19.0, 19.7, 20.3, 20.8, 21.2, 21.6, 22.0, 22.4, 23.2, 24.0, 24.8, 25.4, 26.0, 26.5, 27.0, 27.5, 28.0]
VISUAL[7] = dict(
    bg="corredor", tensao=0.9, foco=0.25,
    cam25=[(0, 1250, 700, 1.3, 0.05), (6.0, 1350, 700, 1.5, 0.05), (7.9, 1350, 700, 1.5, 0.05), (8.0, 1152, 648, 1.0, 0.0), (12.6, 1152, 648, 1.0, 0.0),
           (12.7, 1330, 700, 1.4, 0.0), (22.5, 1250, 700, 1.4, 0.0), (28.4, 1250, 700, 1.35, 0.0), (30.4, 1330, 800, 1.7, 0.0), (30.5, 1152, 690, 1.3, 0.0),
           (45.8, 1152, 690, 1.3, 0.0), (45.9, 1300, 700, 1.4, 0.0), (55.8, 1280, 700, 1.7, 0.0), (55.9, 1152, 648, 1.0, 0.0), ("end", 1000, 780, 1.45, 0.0)],
    fx=dict(shake=(17.2, 28.3)),
    actors=([dict(desenho="porta25", nome="co_porta_f_folha", abre=[(0, 0)], d25=1.35),
             dict(desenho="tramela25", pos=(255, 609), len=150, desl=[(0, 0)], d25=1.35),
             dict(desenho="relogio_par25", pos=C.CO_RELOGIO, horas=[(0, "3:31")], d25=1.35),
             dict(desenho="retrato25", pos=(1800, 690), esc=0.8, cai=-100.0, chao=1050, d25=1.35, some=0.01),
             dict(desenho="porta25", nome="co_porta_q_folha", abre=[(0, 0.95), (5.5, 0.95), (6.3, 0.0), (46.9, 0.0), (47.8, 0.95)], bate=_bate, d25=1.35),
             dict(desenho="chave25", pos=(1467, 625), de=7.3, gira=7.4, esc=0.7, d25=1.35, some=46.9),
             dict(desenho="tramela25", pos=(2580, 527), len=36, esp=8, treme=[(24.0, 29.5)], d25=1.35),
             VO_(1330, CY, HV, [(0, "empurra")], mov=[(3.0, _fx(1330), _fy(CY), HV), (5.4, _fx(1390), _fy(950), 380)], mood="grin", noblink=True, some=5.5),
             DUDA_(1190, CY, 680, [(2.8, "empurra"), (5.0, "stand"), (6.3, "chave_alta"), (15.4, "stand")], mood="terrified", some=12.7,
                   prop="key", prop_from=6.4, prop_until=7.4),
             DUDA_(1339, CY, 680, [(12.7, "stand"), (13.2, "chave_alta")], mood="terrified", de=12.7, some=28.5, prop="key", prop_from=14.0, prop_until=15.4,
                   mov=[(12.7, _fx(1339), _fy(CY), 680), (15.6, _fx(1339), _fy(CY), 680), (16.8, _fx(1170), _fy(CY), 680)], looks=[(12.7, 0.9)], costas=True),
             DUDA_(1340, CY, 680, [(28.5, "agacha")], mood="terrified", de=28.5, some=30.4, looks=[(28.5, 0.9)]),
             DUDA_(1180, CY, 680, [(45.9, "stand"), (50.0, "hug"), (51.0, "tapa_boca_outro")], mood="terrified", de=45.9, some=55.9, looks=[(45.9, 0.9)]),
             VO_(1420, CY, HV, [(45.9, "stand"), (50.0, "hug"), (51.0, "stand")], mood="sad", de=45.9, some=55.9, talk_voice="C", looks=[(45.9, -0.8)],
                 mov=[(46.9, _fx(1470), _fy(CY), HV), (49.0, _fx(1280), _fy(CY), HV)])]
            + _qc + _qf + [VO_(1000, 808 + 0.255 * HV, HV, [(8.0, "sit"), (11.2, "stand")], mood="grin", noblink=True, looks=[(8.0, -0.9)], de=8.0, some=12.7,
                         mov=[(8.0, _fx(1000), _fy(808 + 0.255 * HV), HV), (11.2, _fx(1000), _fy(808 + 0.255 * HV), HV), (12.1, _fx(1000), _fy(QY), HV)])]
            + [dict(desenho="porta25", nome="qt_porta_folha", abre=[(0, 0)], d25=1.0, de=8.0, some=12.7)]
            + _qc2 + _qf2 + [VO_(1130, QY, HV, [(30.5, "chora"), (43.2, "cabeca_baixa")], mood="sad", de=30.5, some=45.9, noblink=False)]
            + [dict(desenho="iris25", d25=0.8, r=470, de=30.5, some=45.9)]
            + _qc3 + [VO_(930, 1190, HV, [(56.0, "stand")], mood="scared", de=56.0), DUDA_(1090, 1230, 600, [(56.0, "point_l"), (58.5, "stand")], mood="terrified", de=56.0)]
            + _qf3))

# ---------------------------------------------------------------- 8 — a voz da Duda: o retrato, a contagem, "Vó! Me ajuda!"
VISUAL[8] = dict(
    bg="quarto", tensao=0.9, foco=0.3, fx=dict(shake=(59.2, 61.6)),
    cam25=[(0, 1000, 790, 1.35, 0.0), (4.4, 1000, 790, 1.5, 0.0), (4.5, 1152, 648, 1.0, 0.0), (8.8, 1152, 648, 1.0, 0.0), (9.0, 1000, 780, 1.35, 0.0), (12.1, 1000, 780, 1.35, 0.0), (12.2, 1152, 648, 1.0, 0.0), (17.5, 1152, 648, 1.0, 0.0), (17.7, 1000, 780, 1.35, 0.0), (28.4, 1000, 780, 1.35, 0.0), (28.8, 1340, 440, 2.3, 0.0),
           (33.0, 1340, 440, 2.4, 0.0), (33.4, 1000, 780, 1.35, 0.0), (46.2, 1000, 780, 1.35, 0.0), (46.3, 1320, 745, 3.2, 0.0), (47.9, 1320, 745, 3.2, 0.0),
           (48.0, 1152, 648, 1.0, 0.0), (51.1, 1152, 648, 1.0, 0.0), (51.2, 1152, 648, 1.0, 0.0), (52.5, 1152, 648, 1.0, 0.0), (52.6, 230, 760, 2.2, 0.0),
           (54.6, 230, 760, 2.2, 0.0), (54.8, 1000, 780, 1.35, 0.0), (58.6, 1000, 780, 1.4, 0.0), (58.8, 1340, 440, 2.2, 0.0), (61.9, 1340, 440, 2.2, 0.0),
           (62.0, 1000, 780, 1.4, 0.0), ("end", 1000, 780, 1.6, 0.0)],
    actors=([GALO_J(canta=[(59.0, 61.6)], olha=29.0, h=95), dict(desenho="vent25", d25=1.3),
             RELOGIO_Q([(0, "3:31"), (30.4, "3:32"), (47.5, "3:33"), (59.0, "3:34")]),
             PORTA_Q([(0, 0)]),
             dict(desenho="galo25", x=1900, y=640, h=330, sil=0.85, flip=True, escuro=0.05, d25=1.3, de=51.2, some=52.6,
                  mov=[(51.2, 2000, 640, 330), (52.6, 300, 640, 330)])]
            + CAMA_VO("stand", False, dx=330.0, keys=[(0, "stand")], some=0.001)[:1]
            + [dict(desenho="pes_sombra25", pos=(190, 897), de=52.6, some=54.8, d25=1.3)]
            + [VO_(900, 1190, 540, [(0, "segura_mao_r"), (8.6, "pega_chao"), (9.8, "phone_up"), (28.6, "pega_chao"), (30.2, "segura_mao_r"), (37.6, "nega_a"),
                                    (38.2, "nega_b"), (38.8, "nega_a"), (39.4, "nega_b"), (40.0, "segura_mao_r"), (57.6, "segura_mao_r")],
                   mood="sad", talk_voice="V", prop="terco", prop_until=8.6, noblink=False, eyes_at=57.8, d25=1.0, some=9.6),
               VO_(900, 1190, 540, [(9.6, "phone_up"), (28.6, "pega_chao"), (30.2, "segura_mao_r"), (37.6, "nega_a"), (38.2, "nega_b"), (38.8, "nega_a"),
                                    (39.4, "nega_b"), (40.0, "segura_mao_r"), (57.6, "segura_mao_r")],
                   mood="sad", talk_voice="V", prop="retrato", prop_until=29.5, eyes_at=57.8, d25=1.0, de=9.6),
               DUDA_(1060, 1225, 600, [(0, "cabeca_baixa"), (4.0, "segura_mao_l"), (17.0, "cabeca_baixa"), (30.2, "segura_mao_l"), (42.5, "cobre_boca"),
                                      (62.0, "cobre_boca")], mood="sad", moods=[(67.0, "terrified")], looks=[(0, -0.6), (33.0, -1.0), (42.0, 0.0)], d25=1.0)]
            + [dict(desenho="maos25", de=4.5, some=8.9, d25=0.6), dict(desenho="retrato_close25", de=12.2, some=17.6, d25=0.6),
               dict(desenho="maos25", de=49.0, some=51.2, d25=0.6)]
            + [dict(desenho="png", nome="qt_cama_v_tras", d25=0.97, dx=[(0, 330.0)]), dict(desenho="png", nome="qt_cama_v_manta", d25=0.97, dx=[(0, 330.0)])]
            + CAMA_D_VAZIA()))
# (a cama da Duda vazia fica atrás; a cama da vó, no meio do quarto, fica na frente das duas agachadas)
VISUAL[8]["actors"] = [a for a in VISUAL[8]["actors"] if not (a.get("nome") == "qt_cama_v_tras" and a.get("d25") == 1.25)]

# ---------------------------------------------------------------- 9 — "Já vou, minha filha": a porta abre, a coisa leva a voz da vó; amanhecer
_c1 = [(32.9, 235, 960, 560), (54.5, 262, 985, 575), (62.0, 330, 1100, 620), (69.0, 400, 1170, 640), (101.0, 400, 1170, 640)]
VISUAL[9] = dict(
    bg="quarto", tensao=1.0, foco=0.25,
    cam25=[(0, 1000, 780, 1.4, 0.0), (7.2, 1000, 780, 1.45, 0.0), (7.3, 1152, 648, 1.0, 0.0), (9.5, 1152, 648, 1.0, 0.0), (9.6, 800, 780, 1.3, 0.0),
           (16.8, 600, 780, 1.3, 0.0), (17.0, 1340, 440, 2.0, 0.0), (19.4, 1340, 440, 2.0, 0.0), (19.6, 1152, 650, 1.0, 0.0), (29.0, 1152, 650, 1.0, 0.0),
           (33.0, 900, 700, 1.3, 0.0), (49.5, 800, 720, 1.5, 0.0), (51.0, 340, 940, 2.8, 0.0), (55.0, 340, 940, 2.8, 0.0), (57.0, 700, 760, 1.5, 0.0),
           (68.5, 700, 760, 1.5, 0.0), (70.0, 600, 720, 2.5, 0.0), (80.0, 600, 720, 2.5, 0.0), (81.0, 700, 740, 1.9, 0.0), (84.3, 700, 740, 1.9, 0.0),
           (84.6, 1250, 770, 1.15, 0.0), ("end", 1450, 800, 1.4, 0.0)],
    fx=dict(shake=(17.3, 18.2)),
    actors=([GALO_J(canta=[], olha=None), dict(desenho="vent25", d25=1.3), RELOGIO_Q([(0, "3:34"), (19.0, "3:35")]),
             dict(desenho="trinca25", de=17.4, d25=1.3), PORTA_Q([(0, 0), (10.4, 0), (11.6, 0.95)])]
            + [dict(desenho="maos25", solta=7.7, de=7.3, some=9.5, d25=0.6)]
            + [VO_(900, 1190, 540, [(0, "segura_mao_r"), (7.4, "segura_mao_r")], mood="sad", noblink=False, d25=1.0, some=10.6),
               DUDA_(1060, 1225, 600, [(0, "segura_mao_l"), (10.0, "reach_up")], mood="terrified", d25=1.0, some=10.6)]
            + [VO_(900, 1190, 540, [(10.6, "stand")], mood="sad", talk_voice="C", de=10.6, some=19.6, d25=1.0, noblink=True,
                   mov=[(10.6, _fx(900), _fy(1190), 540), (11.6, _fx(780), _fy(1130), 540), (15.4, _fx(480), _fy(QY), 540)], passos=(11.6, 15.4)),
               DUDA_(1060, 1225, 600, [(10.6, "reach_up"), (14.0, "reach_up")], mood="terrified", de=10.6, some=19.6, d25=1.0, flip=False,
                     mov=[(10.6, _fx(1060), _fy(1225), 600), (11.8, _fx(900), _fy(1180), 600), (15.5, _fx(640), _fy(QY), 600)], passos=(11.8, 15.5))]
            + [dict(desenho="png", nome="qt_cama_v_tras", d25=0.97, dx=[(0, 330.0)], some=19.6), dict(desenho="png", nome="qt_cama_v_manta", d25=0.97, dx=[(0, 330.0)], some=19.6)]
            + CAMA_D_VAZIA()
            # o corredor: vazio, a coisa já está lá atrás da porta; a tramela cai, a porta abre
            + [dict(desenho="coisa25", x=235, y=960, h=560, mov=_c1, dir=1, estende=57.3, boca=[(0, 0)], inclina=[(66.0, 0.0), (69.7, 1.0), (79.8, 1.0), (82.0, 0.3)],
                    d25=1.0, de=19.6, some=84.4)]
            + [COVER("corredor16_fundo", 19.6, 84.4)]
            + CORR(19.6, 84.4, q_abre=[(0, 0.95)], f_abre=[(0, 0), (24.2, 0), (28.2, 1.0)], horas=(("0", "3:35"),), tram_desl=[(0, 0)], tram_cai=22.4, cover=False)
            + [dict(desenho="coisa25", x=235, y=960, h=560, mov=_c1, dir=1, estende=57.3, boca=[(0, 0)], inclina=[(66.0, 0.0), (69.7, 1.0), (79.8, 1.0), (82.0, 0.3)],
                    d25=1.0, de=28.3, some=84.4)]
            + [dict(desenho="porta25", nome="co_porta_f_folha", abre=[(0, 0), (24.2, 0), (28.2, 1.0)], d25=1.0, de=19.6, some=84.4)]
            + [VO_(1370, 960, 400, [(28.4, "stand")], costas=True, mood="sad", de=28.4, some=84.4, d25=1.0, noblink=True,
                   mov=[(28.4, _fx(1370), _fy(960), 400), (30.6, _fx(1250), _fy(CY), 540), (58.9, _fx(1250), _fy(CY), 540), (63.8, _fx(700), _fy(CY), 540),
                        (84.0, _fx(700), _fy(CY), 540)], costas_ate=59.1, passos=(58.9, 63.8), looks=[(59.2, -1.0)], talk_voice=None),
               DUDA_(1400, 960, 470, [(28.9, "stand"), (63.8, "reach"), (66.0, "flinch"), (74.0, "flinch")], costas=True, mood="terrified", de=28.9, some=84.4, d25=1.0,
                     costas_ate=63.5, mov=[(28.9, _fx(1400), _fy(960), 470), (31.0, _fx(1500), _fy(CY), 700), (63.8, _fx(1500), _fy(CY), 700),
                                           (65.4, _fx(1000), _fy(CY), 700), (84.0, _fx(1000), _fy(CY), 700)], passos=(63.8, 65.4), noblink=True,
                     looks=[(63.8, -0.8)])]
            + [dict(desenho="fio25", p0=(700, 778), p1=(600, 770), de=75.8, ate=79.4, d25=1.0)]
            + [COVER("quintal_manha16_fundo", 84.4, None)]
            + [dict(desenho="galo25", x=1000, y=GALO_Q[1], h=190, canta=[(98.4, 100.6)], olha=None, escuro=1.0, d25=1.0, de=84.4),
               dict(desenho="nevoa25", y=1000, cor=(196, 192, 188), alfa=50, d25=1.0, de=84.4),
               VO_(1400, 1040 + 0.255 * 540, 540, [(84.4, "sit")], mood="calm", noblink=True, talk_voice="N", looks=[(84.4, 0.0)], de=84.4, d25=1.0, drained=True),
               DUDA_(1590, 1040 + 0.255 * 600, 600, [(84.4, "sit")], mood="sad", looks=[(84.4, -0.8)], de=84.4, d25=1.0),
               dict(desenho="fade25", fade_out=("end-0.9", 0.8), d25=0.5)]))

# ---------------------------------------------------------------- 10 — chamada: o quintal ao amanhecer, Duda e a vó de costas olhando o muro; cartão no terço esquerdo
VISUAL[10] = dict(
    bg="quintal_manha", tensao=0.6, foco=0.55, cta_short="w:conseguiria", cta_txt=("VOCÊ FICARIA", "CALADO?"), cta_y=250, cta_x=0.3,
    cam25=[(0, 1100, 700, 1.0, 0.0), ("end", 1200, 720, 1.1, 0.05)],
    actors=[dict(desenho="galo25", x=1000, y=GALO_Q[1], h=190, escuro=1.0, d25=2.1, canta=[(8.0, 10.0)]),
            VO_(1420, 1040 + 0.255 * 540, 540, [(0, "sit")], costas=True, mood="calm", d25=1.0),
            DUDA_(1600, 1040 + 0.255 * 600, 600, [(0, "sit")], costas=True, mood="sad", d25=1.0),
            dict(desenho="fade25", fade_in=(0, 0.6), d25=0.5)])

# poses usadas acima
rig.POSES["chave_alta"] = dict(lean=0, tilt=5, la=(-12, -6), ra=(100, 60), ll=(-6, 0), rl=(6, 0))
rig.POSES["tapa_boca_outro"] = dict(lean=3, tilt=4, la=(-12, -6), ra=(100, 30), ll=(-6, 0), rl=(6, 0))
rig.POSES["nega_a"] = dict(lean=0, tilt=9, la=(-12, -6), ra=(52, -8), ll=(-6, 0), rl=(6, 0))
rig.POSES["nega_b"] = dict(lean=0, tilt=-9, la=(-12, -6), ra=(52, -8), ll=(-6, 0), rl=(6, 0))
