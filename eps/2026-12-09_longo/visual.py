# -*- coding: utf-8 -*-
"""IMAGEM do longo "Trinta e oito entraram no simulacro" (agente animador).

VISUAL = {cena: dict(bg=..., cam25=[(deixa, cx, cy, zoom, avanço), ...], foco=..., actors=[...], fx=..., tensao=...)}
  (cena = a mesma chave de falas.FALAS). Plano dos bonecos 2304x1296 (px); câmera em px desse plano.
Desenhos próprios (registrados em DESENHOS), todos desenhados no plano dos bonecos:
  elenco    vários personagens de uma vez (cache de quadros, sombra projetada no chão, balões de "PRESENTE!")
  hud       textos fixos na tela (rótulo do simulacro, contador "8 / 37", número da chamada) que acompanham a câmera
  cartao    cartões fixos na tela (diário, celulares parados em 17:40, papel de chamada)
  obj       camada PNG (mesa) que anda no plano
  lanterna  escuridão com luz de lanterna/celular (o resto do cenário no escuro)
  pisca     apagão e piscadas das luzes (camada preta)
  porta     porta que abre de verdade (folha girando) com o que há do outro lado
  dano      porta rachando e dedos passando pelo vão
  fresta    o pátio visto pelo visor do depósito e os pés sob a porta
  reflexo   o reflexo da janela da diretoria (Léo e o Extra)
  poeira    cópias virando poeira de luz
  sombras   sombras na parede do depósito (a da falsa Marta cai pra cima de Léo)
  prancheta a prancheta caída no chão, com o diário e a linha vermelha
LUZ_BG: luz da cena nos bonecos, por cenário: (cor em cima, cor embaixo, lado iluminado -1/+1, cor do contorno de luz).
"""
import math
import os

import numpy as np

import motor
from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, text_img, font, ...)
from motor import _fx, _fy

import cast as K
import cenas as C
import inserts

TITULO = dict(linhas=("TRINTA E OITO SAÍRAM DO SIMULACRO...", "O EXTRA", "...E A CHAMADA TEM TRINTA E SETE NOMES"), fundo="patio_fundo")

LUZ_BG = dict(patio=((0.92, 0.93, 1.1), (0.7, 0.72, 0.9), 1, (255, 170, 90)),
              patio_sol=((1.1, 1.0, 0.86), (0.9, 0.84, 0.74), 1, (255, 224, 150)),
              portao=((0.95, 0.94, 1.08), (0.72, 0.72, 0.9), 1, (255, 190, 110)),
              deposito=((0.9, 0.95, 1.0), (0.6, 0.66, 0.74), 1, (255, 200, 130)),
              corredor=((0.96, 1.0, 1.0), (0.72, 0.78, 0.84), 1, (200, 230, 215)),
              diretoria=((0.86, 0.92, 1.08), (0.6, 0.64, 0.8), 1, (120, 220, 160)))

# ---------------------------------------------------------------- poses novas
POSES["cab_lado"] = dict(lean=0, tilt=20, la=(-12, -6), ra=(12, 6), ll=(-6, 0), rl=(6, 0))
POSES["cab_lado2"] = dict(lean=0, tilt=-20, la=(-12, -6), ra=(12, 6), ll=(-6, 0), rl=(6, 0))
POSES["parado"] = dict(lean=0, tilt=0, la=(-8, -3), ra=(8, 3), ll=(-5, 0), rl=(5, 0))
POSES["agacha_boca"] = dict(lean=8, tilt=8, la=(-40, 95), ra=(165, 115), ll=(-95, 150), rl=(95, -150))
POSES["mic_costas"] = dict(lean=0, tilt=0, la=(-12, -6), ra=(100, 40), ll=(-6, 0), rl=(6, 0))
POSES["mic_frente"] = dict(lean=0, tilt=2, la=(-12, -6), ra=(80, 60), ll=(-6, 0), rl=(6, 0))         # microfone na mão, ao lado da boca (nunca na frente do rosto)
POSES["bate_porta"] = dict(lean=6, tilt=4, la=(-130, -30), ra=(130, 30), ll=(-8, 0), rl=(8, 0))
POSES["agacha_dedo"] = dict(lean=8, tilt=8, la=(-165, -115), ra=(100, -20), ll=(-95, 150), rl=(95, -150))
POSES["agacha_lanterna"] = dict(lean=8, tilt=8, la=(-165, -115), ra=(40, 120), ll=(-95, 150), rl=(95, -150))   # dedo na boca, lanterna apontada pro chão
POSES["empurra_mesa"] = dict(lean=14, tilt=6, la=(26, 14), ra=(36, 14), ll=(-16, 8), rl=(16, -6))
POSES["tapa_dois"] = dict(lean=8, tilt=6, la=(-140, -90), ra=(140, 90), ll=(-8, 0), rl=(8, 0))

OW_, OH_ = motor.OW, motor.OH
prof = C.prof


# ---------------------------------------------------------------- utilidades de tela
def _tela_para_plano(sh, t, d, X, Y):
    """ponto da tela (X, Y) -> ponto do plano dos bonecos na camada de profundidade d, e a escala daquela camada"""
    cfg = motor.C25[sh["bg"]]
    fundo = motor._c25_fundo(sh["bg"], 0)
    cam = motor._prende25(cfg, motor._cam25_at(sh, t), fundo.width)
    s, ax, ay = motor._map25(cam, d)
    return (X - OW_ / 2) / s + ax, (Y - OH_ / 2) / s + ay, s


def _cola_tela(w, sh, t, im, X, Y, d=0.55, k=1.0, esc=1.0):
    """cola uma imagem (em pixels de tela) no ponto (X, Y) da tela, pela camada w"""
    if k <= 0.01:
        return
    px, py, s = _tela_para_plano(sh, t, d, X, Y)
    f = esc / s
    im2 = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))), Image.BILINEAR)
    if k < 0.99:
        al = im2.getchannel("A").point(lambda v: int(v * k))
        im2.putalpha(al)
    w.alpha_composite(im2, (int(px - im2.width / 2), int(py - im2.height / 2)))


def _fade(sh, t, t0, t1, fi=0.25, fo=0.25):
    a, b = cue(sh, t0), cue(sh, t1)
    return ease((t - a) / fi) * (1 - ease((t - (b - fo)) / fo)) if a <= t <= b else 0.0


# ---------------------------------------------------------------- hud: textos fixos na tela
def d_hud(w, sh, a, t):
    """a["itens"] = [(t0, t1, texto, (X, Y), tamanho, cor)]  (X, Y em px da tela 1920x1080)"""
    for t0, t1, txt, (X, Y), tam, cor in a["itens"]:
        k = _fade(sh, t, t0, t1, 0.2, 0.25)
        if k > 0:
            im = text_img(txt, font("Black", tam), cor, glow=a.get("glow"))
            _cola_tela(w, sh, t, im, X, Y, a.get("d25", 0.55), k)


DESENHOS["hud"] = d_hud


# ---------------------------------------------------------------- elenco: vários personagens num desenho só
_cache_el = {}


def _q(v, n=3):
    return int(round(v / n)) * n


def _pose_em(m, sh, t):
    ks = [(cue(sh, k), p) for k, p in m["keys"]]
    pose = POSES[ks[0][1]]
    for (tk, pk), nxt in zip(ks, ks[1:] + [None]):
        if t >= tk:
            pose = POSES[pk]
            if nxt is not None and t >= nxt[0] - 0.22:
                pose = lerp_pose(pose, POSES[nxt[1]], ease((t - (nxt[0] - 0.22)) / 0.22))
    return dict(pose)


def _quant(p):
    return dict(lean=_q(p["lean"], 2), tilt=_q(p["tilt"], 2), la=(_q(p["la"][0]), _q(p["la"][1])), ra=(_q(p["ra"][0]), _q(p["ra"][1])),
                ll=(_q(p["ll"][0]), _q(p["ll"][1])), rl=(_q(p["rl"][0]), _q(p["rl"][1])))


def _silhueta(im, var=1.0):
    """vulto de corpo inteiro (não é preto chapado): azul-noite com degradê, sombreado leve do desenho e contorno de luar (rim light) forte
    do lado da lua e em cima; só os olhos secos (brancos) acesos"""
    arr = np.asarray(im, np.float32).copy()
    a = arr[..., 3]
    h_, w_ = a.shape
    ys = np.nonzero(a.max(axis=1) > 20)[0]
    y0, y1 = (ys[0], ys[-1]) if len(ys) else (0, 1)
    cab = np.zeros(a.shape, bool)
    cab[y0:y0 + int((y1 - y0) * 0.27)] = True
    olhos = cab & (arr[..., :3].min(axis=2) > 222) & (a > 200)
    lum = arr[..., :3].mean(axis=2) / 255.0
    v = np.clip((np.arange(h_, dtype=np.float32) - y0) / max(1, (y1 - y0)), 0, 1)[:, None]
    topo = np.array((46, 60, 104), np.float32)
    base = np.array((18, 22, 46), np.float32)
    col = topo[None, None, :] * (1 - v[..., None]) + base[None, None, :] * v[..., None]
    col = col * (0.62 + 0.55 * lum[..., None]) * var
    out = np.zeros_like(arr)
    out[..., :3] = col
    out[..., 3] = a
    amin = np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.MinFilter(7)), np.float32)
    borda = np.clip(a - amin, 0, 255) / 255.0
    dir_ = np.clip(a - np.roll(a, -7, axis=1), 0, 255) / 255.0          # borda do lado da lua (direita)
    topo_ = np.clip(a - np.roll(a, 7, axis=0), 0, 255) / 255.0          # borda de cima
    rim = np.clip(borda * 0.45 + dir_ * 1.0 + topo_ * 0.8, 0, 1)
    for c, vv in enumerate((120, 165, 255)):
        out[..., c] = out[..., c] * (1 - rim * 0.85) + vv * rim * 0.85
    for c, vv in enumerate((222, 236, 255)):
        out[..., c] = np.where(olhos, vv, out[..., c])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def _luar_costas(im, forca=1.0):
    """personagem de costas: o cabelo escuro ganha um brilho azul de luar em cima e uma borda de luz; o corpo também (sem preto chapado)"""
    arr = np.asarray(im, np.float32).copy()
    a = arr[..., 3]
    h_, w_ = a.shape
    ys = np.nonzero(a.max(axis=1) > 20)[0]
    if not len(ys):
        return im
    y0, y1 = ys[0], ys[-1]
    v = np.clip((np.arange(h_, dtype=np.float32) - y0) / max(1, (y1 - y0)), 0, 1)[:, None]
    lum = arr[..., :3].mean(axis=2)
    escuro = np.clip((110 - lum) / 110, 0, 1)
    lift = (np.array((34, 46, 84), np.float32)[None, None, :] * (1.0 - v[..., None] * 0.6)) * escuro[..., None] * forca
    arr[..., :3] += lift
    dir_ = np.clip(a - np.roll(a, -8, axis=1), 0, 255) / 255.0
    topo_ = np.clip(a - np.roll(a, 8, axis=0), 0, 255) / 255.0
    rim = np.clip(dir_ + topo_ * 0.9, 0, 1)[..., None] * 0.8 * forca
    arr[..., :3] = arr[..., :3] * (1 - rim) + np.array((130, 175, 255), np.float32) * rim
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _etiqueta(txt, tam):
    key = ("etq", txt, tam)
    if key not in _cache_el:
        f = font("Black", tam)
        tw = int(ImageDraw.Draw(Image.new("RGBA", (4, 4))).textlength(txt, font=f))
        wd, ht = tw + 26, int(tam * 1.45)
        im = Image.new("RGBA", (wd + 8, ht + 30), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((4, 4, wd + 2, ht + 2), 12, fill=(255, 204, 32, 255), outline=(20, 16, 16, 255), width=4)
        d.polygon([(wd * 0.5 - 14, ht), (wd * 0.5 + 14, ht), (wd * 0.5, ht + 24)], fill=(255, 204, 32, 255), outline=(20, 16, 16, 255))
        d.line((wd * 0.5 - 11, ht + 1, wd * 0.5 + 11, ht + 1), fill=(255, 204, 32, 255), width=5)
        d.text(((wd + 8) / 2, ht / 2 + 4), txt, font=f, fill=(20, 16, 16), anchor="mm")
        _cache_el[key] = im
    return _cache_el[key]


def _sprite_el(spec, h, pose, mood, eyes, look, prop, flip, costas, escuro, lz):
    key = (spec, h, tuple(sorted((k, v) for k, v in pose.items())), mood, eyes, look, prop, flip, costas, escuro, lz)
    if key not in _cache_el:
        im, ax, ay = draw_actor(spec, h, pose, mood, eyes, look, False, prop, flip, back=costas)
        if lz:
            im = motor.luz_ator(im, *lz)
        if costas:
            im = _luar_costas(im, costas if isinstance(costas, float) else 1.0)
        if escuro and escuro >= 0.9:
            im = _silhueta(im, 0.78 + 0.5 * ((sum(map(ord, str(spec))) % 97) / 97.0))
        elif escuro:
            arr = np.asarray(im, np.float32).copy()
            arr[..., :3] *= 1 - escuro
            im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        bb = im.getchannel("A").getbbox()
        _cache_el[key] = (im, ax, ay, bb)
    return _cache_el[key]


def _sombra_el(key_im, im, ax, ay, h, sx, sy, alfa, dil=0):
    """sombra projetada no chão: a silhueta do boneco achatada (sy) e inclinada (sx) a partir dos pés (ax, ay).
    dil > 0 engrossa a silhueta (pernas de palito viram pernas de sombra, a sombra fica COLADA nos pés e legível)"""
    key = ("sombra", id(im), round(sx, 2), round(sy, 2), alfa, dil)
    if key not in _cache_el:
        padx = int(abs(sx) * h * 1.05) + 12
        ext = int(max(0.0, sy) * h) + 14
        cw, ch = im.width + 2 * padx, im.height + ext
        fy = ay - h * 0.0
        al = im.getchannel("A").point(lambda v: 255 if v > 120 else 0)
        ImageDraw.Draw(al).rectangle((0, int(ay) - 4, im.width, im.height), fill=0)      # só o que está acima dos pés (sem a mancha dos pés)
        if dil:
            k_ = int(dil) | 1
            al = al.filter(ImageFilter.MaxFilter(k_))
            ImageDraw.Draw(al).rectangle((0, int(ay) - 2, im.width, im.height), fill=0)
            ImageDraw.Draw(al).ellipse((ax - k_ * 1.6, ay - k_ * 1.8, ax + k_ * 1.6, ay - 1), fill=255)   # os pés: a sombra nasce deles
        # só o boneco acima dos pés (sem a mancha de sombra do próprio sprite)
        sy_ = sy if abs(sy) > 0.02 else 0.02
        coef = (1, -sx / sy_, -padx + (sx / sy_) * fy, 0, -1 / sy_, fy + fy / sy_)
        out = al.transform((cw, ch), Image.AFFINE, coef, Image.BILINEAR)
        out = out.filter(ImageFilter.GaussianBlur(2.2))
        shadow = Image.new("RGBA", (cw, ch), (4, 6, 16, 0))
        shadow.putalpha(out.point(lambda v: int(v * alfa)))
        _cache_el[key] = (shadow, padx)
    return _cache_el[key]


def _balao(txt, tam):
    key = ("balao", txt, tam)
    if key not in _cache_el:
        f = font("Black", tam)
        tw = int(ImageDraw.Draw(Image.new("RGBA", (4, 4))).textlength(txt, font=f))
        wd, ht = tw + 30, int(tam * 1.5)
        im = Image.new("RGBA", (wd + 8, ht + 26), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((4, 4, wd + 2, ht + 2), 16, fill=(255, 255, 255, 250), outline=(20, 16, 16, 255), width=4)
        d.polygon([(wd * 0.35, ht), (wd * 0.5, ht), (wd * 0.3, ht + 22)], fill=(255, 255, 255, 250), outline=(20, 16, 16, 255))
        d.line((wd * 0.35 + 3, ht + 1, wd * 0.5 - 2, ht + 1), fill=(255, 255, 255, 255), width=5)
        d.text(((wd + 8) / 2, ht / 2 + 4), txt, font=f, fill=(20, 16, 16), anchor="mm")
        _cache_el[key] = im
    return _cache_el[key]


def d_elenco(w, sh, a, t):
    """a["membros"] = lista de dict(spec, x, y (pés, px), h (ou esc*altura do pátio), keys=[(deixa, pose)], mood/moods, noblink, look/looks,
    sombra=(sx, sy), costas, prop, prop_from/prop_until, de/some, escuro, anda=[(deixa, x, y)], frente, talk (voz), eyes_at, balao=[(deixa, txt)],
    inclina, bob, spec_de=[(deixa, spec)] (troca o desenho, ex.: número apagando)). a["sombra_alfa"], a["luz"]."""
    lz = a.get("luz", LUZ_BG.get(sh["bg"]))
    ks_, ka_ = (1.0, 1.0), None                                  # sombra_t = [(deixa, fator do comprimento, alfa)]: sombras longas/escuras em momentos certos
    for tst, kk, aa in a.get("sombra_t", []):
        if t >= cue(sh, tst):
            ks_, ka_ = kk, aa
    itens = []
    for i, m in enumerate(a["membros"]):
        if m.get("de") is not None and t < cue(sh, m["de"]):
            continue
        if m.get("some") is not None and t >= cue(sh, m["some"]):
            continue
        x, y = m["x"], m["y"]
        moving = False
        flip = m.get("flip", False)
        if m.get("anda"):
            pts = [(cue(sh, c), px, py) for c, px, py in m["anda"]]
            xx, yy = motor._path_at(sh, m["anda"], t)
            x, y = xx, yy
            x2, y2 = motor._path_at(sh, m["anda"], t + 0.12)
            moving = abs(x2 - x) + abs(y2 - y) > 0.05
            if moving and not m.get("frente"):
                flip = x2 < x
        h = int(round(m["h"] if m.get("h") else C.altura(y, **a.get("alt", {})) * m.get("esc", 1.0), -1 if m.get("h") else 0))
        pose = _pose_em(m, sh, t)
        seed = i * 3 + 1.7
        br = math.sin(2 * math.pi * 0.5 * t + seed)
        pose["tilt"] += br * 1.2
        if m.get("inclina"):
            pose["tilt"] += m["inclina"]
        dy = 0.0
        if moving:
            ph = round(math.sin(2 * math.pi * 2.0 * t) * 3) / 3
            pose["ll"] = (-22 * ph, 12 * max(0, ph))
            pose["rl"] = (22 * ph, 12 * max(0, -ph))
            if not m.get("prop") and not m.get("rigido"):
                pose["la"] = (18 * ph - 8, -10)
                pose["ra"] = (-18 * ph + 8, 10)
            dy = -abs(ph) * h * 0.014
        elif m.get("vivo", True) and not m.get("quieto"):
            sw = round(math.sin(2 * math.pi * 0.21 * t + seed * 1.7) * 2) / 2
            pose["lean"] += sw * 1.2
            pose["tilt"] += sw * -0.6
        if m.get("baixa"):                                 # agachado de verdade: o corpo desce (fração da altura) em vez de ficar sentado no ar
            bk = [(cue(sh, c), v) for c, v in m["baixa"]]
            dy += float(np.interp(t, [b_[0] for b_ in bk], [b_[1] for b_ in bk])) * h
        pose = _quant(pose)
        mood = m.get("mood", "calm")
        for tm, md in m.get("moods", []):
            if t >= cue(sh, tm):
                mood = md
        eyes = "open"
        sem_piscar = m.get("noblink") or (m.get("noblink_de") is not None and t >= cue(sh, m["noblink_de"]))
        if not sem_piscar and ((t + seed * 0.41) % 3.1) < 0.11:
            eyes = "closed"
        if m.get("eyes_at") is not None and t >= cue(sh, m["eyes_at"]):
            eyes = "closed"
        look = m.get("look", 0.0)
        for tl, lk in m.get("looks", []):
            if t >= cue(sh, tl):
                look = lk
        prop = m.get("prop")
        if prop and m.get("prop_from") is not None and t < cue(sh, m["prop_from"]):
            prop = None
        if prop and m.get("prop_until") is not None and t >= cue(sh, m["prop_until"]):
            prop = None
        spec = m["spec"]
        for tsp, sp in m.get("spec_de", []):
            if t >= cue(sh, tsp):
                spec = sp
        costas = m.get("costas", False)
        if m.get("costas_ate") is not None:
            costas = t < cue(sh, m["costas_ate"])
        if m.get("costas_int"):
            costas = any(cue(sh, c0) <= t < cue(sh, c1) for c0, c1 in m["costas_int"])
        if costas and m.get("luar"):
            costas = float(m["luar"])
        talk = False
        if m.get("talk"):
            talk = any(wd[3] == m["talk"] and wd[0] <= t < wd[1] for wd in sh["words"]) and int(t * 10) % 2 == 0
        if talk:
            mood = m.get("mood_fala", "talk") if (mood in ("calm", "talk") or m.get("talk_forca")) else mood
        im, ax, ay, bb = _sprite_el(spec, h, pose, mood, eyes, round(look * 4) / 4 * (-1 if flip else 1), prop, flip, costas, m.get("escuro", 0), lz if not m.get("sem_luz") else None)
        itens.append((y + dy * 0, i, m, im, ax, ay, x, y + dy, h, flip, bb, ay))
    itens.sort(key=lambda it: it[0])
    # sombras primeiro (todas no chão, por baixo dos corpos)
    for (_, i, m, im, ax, ay, x, y, h, flip, bb, fy) in itens:
        sv = m.get("sombra", a.get("sombra"))
        if sv and m.get("sombra_de") is not None and t < cue(sh, m["sombra_de"]):
            sv = None
        if sv and bb:
            if sv[0] == "vp":                                # sombra em perspectiva: k < 0 cai pra trás (rumo ao ponto de fuga), k > 0 cai pra frente (rumo à câmera)
                kk_ = sv[1]
                vx_, vy_ = a.get("vp", (1152, 520))
                sy = kk_
                sx = abs(kk_) * ((vx_ - x) if kk_ < 0 else (x - vx_)) / max(80.0, y - vy_)
            else:
                sx, sy = sv
            sx, sy = sx * ks_[0], sy * ks_[1]
            sdw, padx = _sombra_el(None, im, ax, ay, h, sx, sy, ka_ if ka_ is not None else m.get("sombra_alfa", a.get("sombra_alfa", 0.5)),
                                   int(h * a["sombra_dil"]) if a.get("sombra_dil") else 0)
            w.alpha_composite(sdw, (int(x - ax - padx), int(y - ay)))
    for (_, i, m, im, ax, ay, x, y, h, flip, bb, fy) in itens:
        if m.get("alfa"):                                  # alfa = [(deixa, valor)]: o vulto fica mais nítido aos poucos
            pts_ = [(cue(sh, c), v) for c, v in m["alfa"]]
            av = float(np.interp(t, [p_[0] for p_ in pts_], [p_[1] for p_ in pts_]))
            if av < 0.99:
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v, av=av: int(v * av)))
        w.alpha_composite(im, (int(x - ax), int(y - ay)))
        for tg0, tg1, txt_ in m.get("tag", []):
            if cue(sh, tg0) <= t < cue(sh, tg1):
                et = _etiqueta(txt_, max(28, int(h * 0.1)))
                w.alpha_composite(et, (int(x - et.width / 2), int(y - h * 1.2 - et.height + 4 * math.sin(t * 4))))
        for tb, txt in m.get("balao", []):
            tb = cue(sh, tb)
            if tb <= t < tb + 1.0:
                u = (t - tb) / 1.0
                k = ease(u / 0.12) * (1 - ease((u - 0.75) / 0.25))
                tam = max(22, int(h * 0.085))
                b = _balao(txt, tam)
                sc = 0.6 + 0.4 * ease(u / 0.15)
                b2 = b.resize((int(b.width * sc), int(b.height * sc)), Image.BILINEAR)
                if k < 0.99:
                    b2.putalpha(b2.getchannel("A").point(lambda v: int(v * k)))
                w.alpha_composite(b2, (int(x - b2.width * 0.3), int(y - h * 1.1 - b2.height)))


DESENHOS["elenco"] = d_elenco


# ---------------------------------------------------------------- cartões fixos na tela (insertos)
def _papel(tam, linhas, titulo=None, cor_tit=(40, 60, 140), destaque=None, vermelho=None, fonte=34):
    """folha de caderno de chamada: título, linhas de texto; 'destaque' = índice sublinhado; 'vermelho' = índice escrito em vermelho"""
    wd, ht = tam
    im = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sh_ = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    ImageDraw.Draw(sh_).rectangle((16, 22, wd - 6, ht - 4), fill=(0, 0, 0, 150))
    im.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(8)))
    d.rectangle((10, 10, wd - 14, ht - 14), fill=(246, 242, 228, 255), outline=(40, 36, 34, 255), width=4)
    for yy in range(70, ht - 30, 46):
        d.line((24, yy + 38, wd - 28, yy + 38), fill=(170, 190, 220, 255), width=2)
    d.line((70, 12, 70, ht - 16), fill=(220, 120, 120, 255), width=2)
    y = 34
    if titulo:
        d.text((90, y), titulo, font=font_("Black", int(fonte * 0.95)), fill=cor_tit + (255,))
        y += 56
    for k, ln in enumerate(linhas):
        cor = (200, 30, 36) if k == vermelho else (30, 30, 46)
        d.text((90, y + k * 46), ln, font=font_("SemiBold" if k != destaque else "ExtraBold", fonte), fill=cor + (255,))
        if k == destaque:
            tw = d.textlength(ln, font=font_("ExtraBold", fonte))
            d.line((90, y + k * 46 + fonte + 4, 90 + tw, y + k * 46 + fonte + 4), fill=(200, 30, 36, 255), width=4)
    return im


def font_(nome, tam):
    return font(nome, tam)


def _cel(wd, ht, hora="17:40", sub="SEM SINAL"):
    im = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, wd - 1, ht - 1), 30, fill=(18, 18, 22, 255), outline=(90, 90, 100, 255), width=5)
    d.rounded_rectangle((14, 20, wd - 15, ht - 20), 18, fill=(24, 40, 70, 255))
    glow = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((wd * 0.1, ht * 0.15, wd * 0.9, ht * 0.55), fill=(90, 140, 255, 90))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26)))
    d = ImageDraw.Draw(im)
    d.text((wd / 2, ht * 0.3), hora, font=font("Black", int(wd * 0.27)), fill=(240, 246, 255, 255), anchor="mm")
    d.text((wd / 2, ht * 0.46), sub, font=font("Bold", int(wd * 0.085)), fill=(160, 176, 210, 255), anchor="mm")
    d.rounded_rectangle((wd * 0.38, 28, wd * 0.62, 40), 6, fill=(8, 8, 10, 255))
    return im


def _img_cartao(tipo):
    if tipo == "diario":
        return _papel((700, 400), ["35. Rafaela", "36. Tiago", "37. Yasmin"], "2º B · CHAMADA", destaque=2)
    if tipo == "diario_vermelho":
        return _papel((700, 450), ["36. Tiago", "37. Yasmin", "38."], "2º B · CHAMADA", vermelho=2)
    if tipo == "diario_preto":
        return _papel((760, 450), ["37. Yasmin", "38. Rafael Sampaio"], "2º B · CHAMADA", destaque=1)
    if tipo == "celulares":
        im = Image.new("RGBA", (1100, 520), (0, 0, 0, 0))
        for k, (dx, dy, r) in enumerate(((0, 40, -6), (360, 0, 3), (720, 50, 7))):
            c = _cel(300, 470).rotate(r, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(c, (dx, dy))
        return im
    if tipo == "chamada":
        return _papel((820, 520), ["Turma 2011 · aluno 21:", "R. S.", "Assinatura da diretora:", "Rafael Sampaio"], "CHAMADA DA DIRETORIA", destaque=3, fonte=36)
    if tipo in ("foto2011", "foto2011b"):
        return _foto2011(tipo.endswith("b"))
    if tipo == "placa":
        return _placa()
    if tipo in inserts.TIPOS:
        return inserts.gerar(tipo)
    raise ValueError(tipo)


def _foto2011(anel):
    """moldura de madeira com a foto da turma de 2011: 38 alunos em três fileiras na quadra; o garoto do canto direito sorri"""
    wd, ht = 1180, 760
    im = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, wd - 1, ht - 1), fill=(74, 50, 34, 255), outline=(20, 12, 8, 255), width=6)
    d.rectangle((26, 26, wd - 27, ht - 27), fill=(34, 24, 16, 255))
    ph = Image.new("RGBA", (wd - 100, ht - 150), (0, 0, 0, 255))
    pw, pht = ph.size
    arr = np.zeros((pht, pw, 3), np.float32)
    gy_ = np.linspace(0, 1, pht)[:, None]
    arr[:] = (np.array([130, 170, 210]) * (1 - gy_[..., None]) + np.array([120, 150, 110]) * gy_[..., None])
    ph = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    pd = ImageDraw.Draw(ph)
    pd.rectangle((0, int(pht * 0.55), pw, pht), fill=(52, 100, 108, 255))
    pd.polygon([(0, int(pht * 0.55)), (pw, int(pht * 0.55)), (pw, int(pht * 0.42)), (0, int(pht * 0.42))], fill=(180, 176, 168, 255))
    rng = np.random.default_rng(11)
    cont = 0
    garoto = None
    for fila, q in enumerate((13, 13, 12)):
        yb = pht * (0.62 + fila * 0.12)
        for j in range(q):
            xx = pw * 0.07 + (pw * 0.86) * (j + 0.5 + 0.35 * (fila % 2)) / (q + 0.4)
            hr = 20 + fila * 3
            pele = [(240, 206, 176), (200, 150, 110), (150, 106, 78), (236, 196, 160)][int(rng.integers(0, 4))]
            cab = [(30, 22, 18), (70, 48, 30), (190, 150, 80), (16, 12, 12)][int(rng.integers(0, 4))]
            pd.rounded_rectangle((xx - hr * 0.9, yb, xx + hr * 0.9, yb + hr * 2.6), 6, fill=(238, 238, 232, 255), outline=(30, 30, 40, 255), width=2)
            pd.rectangle((xx - hr * 0.9, yb + hr * 1.8, xx + hr * 0.9, yb + hr * 2.6), fill=(30, 40, 90, 255))
            pd.ellipse((xx - hr, yb - hr * 1.7, xx + hr, yb + hr * 0.1), fill=pele + (255,), outline=(30, 22, 18, 255), width=2)
            pd.pieslice((xx - hr, yb - hr * 1.8, xx + hr, yb + hr * 0.1), 180, 360, fill=cab + (255,))
            cont += 1
            if fila == 2 and j == q - 1:
                garoto = (xx, yb, hr)
    xx, yb, hr = garoto
    pd.ellipse((xx - hr, yb - hr * 1.7, xx + hr, yb + hr * 0.1), fill=(246, 214, 184, 255), outline=(30, 22, 18, 255), width=3)
    pd.pieslice((xx - hr, yb - hr * 1.8, xx + hr, yb + hr * 0.1), 180, 360, fill=(30, 22, 18, 255))
    pd.arc((xx - hr * 0.5, yb - hr * 0.9, xx + hr * 0.5, yb - hr * 0.1), 15, 165, fill=(120, 40, 40, 255), width=3)
    for dx in (-0.4, 0.4):
        pd.ellipse((xx + dx * hr - 3, yb - hr * 1.15 - 3, xx + dx * hr + 3, yb - hr * 1.15 + 3), fill=(20, 16, 16, 255))
    if anel:
        pd.ellipse((xx - hr * 1.9, yb - hr * 2.9, xx + hr * 1.9, yb + hr * 1.1), outline=(255, 204, 32, 255), width=5)
    im.alpha_composite(ph, (50, 50))
    d.rectangle((50, ht - 90, wd - 51, ht - 40), fill=(206, 184, 126, 255), outline=(60, 44, 20, 255), width=3)
    d.text((wd / 2, ht - 65), "TURMA DE 2011 · 38 ALUNOS NA FOTO · 37 NOMES NA LEGENDA", font=font("Bold", 26), fill=(50, 34, 16, 255), anchor="mm")
    return im


def _placa():
    wd, ht = 900, 420
    im = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, wd - 1, ht - 1), 18, fill=(196, 170, 106, 255), outline=(50, 36, 16, 255), width=6)
    d.rounded_rectangle((20, 20, wd - 21, ht - 21), 12, outline=(120, 96, 50, 255), width=3)
    d.text((wd / 2, 70), "TURMA DE 2011", font=font("Black", 50), fill=(60, 44, 18, 255), anchor="mm")
    nomes = ["... Pereira Lima", "... Santos Oliveira", "..."]
    for k, n in enumerate(nomes):
        d.text((70, 150 + k * 46), n, font=font("SemiBold", 30), fill=(70, 54, 26, 255))
    d.rectangle((60, 296, wd - 60, 340), fill=(170, 144, 86, 255))
    for q in range(0, 36):                                        # raspado a chave
        d.line((70 + q * 22, 298, 96 + q * 22, 338), fill=(96, 74, 36, 255), width=3)
        d.line((92 + q * 22, 298, 72 + q * 22, 338), fill=(214, 192, 130, 255), width=2)
    d.text((wd - 90, 318), "R. S.", font=font("Black", 40), fill=(60, 44, 18, 255), anchor="rm")
    d.text((wd / 2, 378), "SIMULACRO · 17:40", font=font("Bold", 28), fill=(120, 40, 36, 255), anchor="mm")
    return im


_cache_cart = {}


def d_cartao(w, sh, a, t):
    """a["itens"] = [(t0, t1, tipo, (X, Y), escala[, opts])]  tipos: diario, ..., celulares, chamada, e os planos de detalhe de inserts.py.
    opts: fade (s, entrada/saída; 0.08 = corte seco), tremer (px), pop (entra com um pulo)"""
    for it in a["itens"]:
        t0, t1, tipo, (X, Y), esc = it[:5]
        op = it[5] if len(it) > 5 else {}
        fd = op.get("fade", 0.3)
        k = _fade(sh, t, t0, t1, fd, fd)
        if k > 0:
            if tipo not in _cache_cart:
                _cache_cart[tipo] = _img_cartao(tipo)
            im = _cache_cart[tipo]
            u = ease((t - cue(sh, t0)) / max(0.08, fd + 0.05))
            if op.get("zoom"):                                   # zoom lento: (escala_inicial, escala_final) e (X, Y) finais opcionais
                z0, z1 = op["zoom"]
                uu = min(1.0, max(0.0, (t - cue(sh, t0)) / max(0.1, cue(sh, t1) - cue(sh, t0))))
                esc = z0 + (z1 - z0) * uu
                if op.get("xy1"):
                    X = X + (op["xy1"][0] - X) * uu
                    Y = Y + (op["xy1"][1] - Y) * uu
            rot = (1 - u) * -3
            im2 = im.rotate(rot, expand=True, resample=Image.BICUBIC) if abs(rot) > 0.2 else im
            tr = op.get("tremer", 0)
            dx = math.sin(t * 47) * tr if tr else 0
            dy = math.sin(t * 61 + 1) * tr * 0.7 if tr else 0
            _cola_tela(w, sh, t, im2, X + dx, Y + dy + (1 - u) * 60 * (0 if fd < 0.15 else 1), a.get("d25", 0.5), k, esc * (0.94 + 0.06 * u))


DESENHOS["cartao"] = d_cartao


# ---------------------------------------------------------------- apagões e piscadas (camada preta sobre a cena)
def _hash(v):
    return (math.sin(v * 12.9898) * 43758.5453) % 1.0


def d_pisca(w, sh, a, t):
    """a["niveis"] = [(deixa, alpha)] (degraus); a["pisca"] = [(t0, t1, alpha_max)] piscadas rápidas aleatórias; a["cor"] = cor da camada"""
    al = 0.0
    for tc, v in a.get("niveis", []):
        if t >= cue(sh, tc):
            al = v
    for t0, t1, mx in a.get("pisca", []):
        if cue(sh, t0) <= t < cue(sh, t1):
            al = mx if _hash(int(t * 14) + 3.1) > 0.45 else 0.0
    if al > 0.01:
        cor = a.get("cor", (4, 6, 16))
        w.alpha_composite(Image.new("RGBA", w.size, cor + (int(255 * al),)))


DESENHOS["pisca"] = d_pisca


def _treme(sh, t, bats, amp=9.0, dur=0.55):
    """deslocamento (px) de uma batida na porta: oscilação amortecida a cada deixa em bats"""
    v = 0.0
    for tb in bats:
        u = t - cue(sh, tb)
        if 0 <= u < dur:
            v += amp * math.exp(-u * 7.5) * math.cos(u * 58)
    return v


def d_obj(w, sh, a, t):
    """camada PNG (bg/<png>.png, do tamanho do plano) deslocada: a["path"] = [(deixa, dx, dy)]; a["bats"] = deixas em que ela treme"""
    key = ("obj", a["png"])
    if key not in _cache_el:
        _cache_el[key] = Image.open(os.path.join(motor.BG, a["png"] + ".png")).convert("RGBA")
    dx, dy = motor._path_at(sh, a["path"], t)
    dx += _treme(sh, t, a.get("bats", []), a.get("amp", 4.0))
    w.alpha_composite(_cache_el[key], (int(dx), int(dy)))


DESENHOS["obj"] = d_obj


def d_prancheta(w, sh, a, t):
    """a prancheta caída no chão (de cima, achatada): x, y, escala"""
    x, y, e = a["x"], a["y"], a.get("e", 1.0)
    im = Image.new("RGBA", (200, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(10, 100), (30, 20), (190, 10), (180, 104)], fill=(150, 104, 62, 255), outline=(20, 14, 12, 255))
    d.polygon([(26, 90), (40, 28), (176, 20), (168, 94)], fill=(248, 246, 236, 255))
    for k in range(5):
        d.line((50 + k * 2, 36 + k * 11, 160 - k * 3, 30 + k * 11), fill=(90, 100, 140, 255), width=2)
    if a.get("vermelha") is not None and t >= cue(sh, a["vermelha"]):
        d.line((52, 92, 120, 88), fill=(210, 30, 36, 255), width=4)
    w.alpha_composite(im.resize((int(200 * e), int(120 * e)), Image.LANCZOS), (int(x - 100 * e), int(y - 60 * e)))


DESENHOS["prancheta"] = d_prancheta


# ================================================================== cenas do pátio
SOMBRA_N = (-0.75, 0.12)          # sombra normal: cai pra longe do poste
SOMBRA_X = (0.85, 0.12)            # a sombra do Extra: cai pra perto do poste
AM, AL = (-1,), (1,)
NA = 12                          # alunos na fila da frente (mais uma fileira atrás)
X_ALUNO = lambda i: 540 + i * 90
Y_ALUNO = lambda i: 1062 - i * 3
PX = dict(marta=400, davi=1650, leo=1740, extra=1975)
YD, YL, YE = 1022, 1020, 1016
D_PAT = prof(1020, C.CHAO_PATIO)


def alunos(keys=None, fundo=True, **kw):
    """os 14 alunos da fila (x 620..1660); keys[i] = lista de (deixa, pose); kw vale pra todos"""
    out = []
    for i, sp in enumerate(K.ALUNOS[:NA]):
        m = dict(spec=sp, x=X_ALUNO(i), y=Y_ALUNO(i), keys=(keys or {}).get(i, [(0, "stand")]), sombra=SOMBRA_N, quieto=False)
        m.update({k: (v[i] if isinstance(v, list) else v.get(i, []) if isinstance(v, dict) else v) for k, v in kw.items() if k != "looks_f"})
        out.append(m)
    if fundo:                                           # segunda fileira, atrás e mais escura (a turma é grande)
        for i, sp in enumerate(K.ALUNOS[::-1][:NA - 1]):
            out.append(dict(spec=sp, x=X_ALUNO(i) + 46, y=Y_ALUNO(i) - 46, keys=[(0, "stand")], sombra=SOMBRA_N, escuro=0.16,
                            looks=kw.get("looks_f", []), quieto=False))
    return out


def extra(**kw):
    m = dict(spec=K.EXTRA, x=PX["extra"], y=YE, keys=[(0, "cab_lado")], mood="grin", noblink=True, sombra=SOMBRA_X, quieto=True, look=0.0)
    m.update(kw)
    return m


def leo(**kw):
    m = dict(spec=K.LEO, x=PX["leo"], y=YL, keys=[(0, "stand")], mood="worried", sombra=SOMBRA_N)
    m.update(kw)
    return m


def davi(**kw):
    m = dict(spec=K.DAVI, x=PX["davi"], y=YD, keys=[(0, "stand")], mood="worried", sombra=SOMBRA_N)
    m.update(kw)
    return m


def marta(**kw):
    m = dict(spec=K.MARTA, x=PX["marta"], y=1075, keys=[(0, "stand")], esc=1.12, prop="prancheta", sombra=SOMBRA_N)
    m.update(kw)
    return m


def elenco(membros, d25=None, **kw):
    kw.setdefault("alt", dict(h0=500))
    kw.setdefault("sombra_alfa", 0.4)
    return dict(desenho="elenco", membros=membros, d25=d25 or D_PAT, **kw)


def hud(itens, **kw):
    return dict(desenho="hud", itens=itens, d25=0.55, **kw)


def cartao(itens):
    return dict(desenho="cartao", itens=itens, d25=0.5)


AMARELO = (255, 204, 32)
BRANCO = (250, 250, 250)

VISUAL = {
    # 0 — gancho: a fila de frente, Marta de costas à esquerda, o Extra no fim da fila (sombra pro lado errado)
    0: dict(bg="patio", tensao=0.4, foco=0.0, cam25=[(0, 1150, 700, 1.2, 0.0), (3.0, 1330, 740, 1.5, 0.06), ("end", 1500, 700, 1.9, 0.1)],
            actors=[elenco([marta(costas=True)] + alunos() + [davi(), leo(tag=[(1.3, 3.4, "LÉO · 21")]), extra()],
                           sombra_t=[(3.0, (1.3, 2.2), 0.8)]),
                    hud([(0.4, 1.7, "SIMULACRO · 17:40", (960, 120), 34, AMARELO)]),
                    dict(desenho="tinta", niveis=[(0, 0.4), (7.0, 0.4)], d25=3.0)]),
    # 1 — a chamada
    1: dict(bg="patio", tensao=0.5, foco=0.0,
            cam25=[(0, 1150, 700, 1.2, 0.0), (1.8, 1000, 800, 1.7, 0.1), (5.2, 1400, 800, 1.7, 0.1), (5.9, 1600, 820, 2.3, 0.1),
                   (7.9, 1250, 700, 1.2, 0.0), (10.1, 1880, 800, 1.8, 0.1), (12.7, 2040, 780, 2.6, 0.12), (13.9, 1950, 790, 2.0, 0.1),
                   (16.1, 1760, 780, 2.2, 0.08), (19.8, 1790, 790, 2.4, 0.08), (20.2, 1720, 800, 2.5, 0.1), (23.2, 1700, 800, 2.4, 0.08),
                   (23.9, 1890, 880, 2.8, 0.08), (29.6, 1890, 880, 2.9, 0.1), (29.9, 1720, 820, 2.5, 0.08), (33.0, 1730, 810, 2.4, 0.08),
                   (33.6, 2030, 790, 3.4, 0.1), (34.3, 2030, 790, 3.5, 0.1), (34.5, 1700, 800, 1.0, 0.0), (35.6, 1700, 805, 1.02, 0.0), (35.7, 2000, 980, 1.7, 0.06), (38.8, 2010, 990, 1.8, 0.06), (38.9, 1800, 860, 1.3, 0.04), (40.9, 1820, 870, 1.36, 0.04)],
            actors=[elenco([marta(anda=[(0, 460, 1075), (12.0, 460, 1075), (14.0, 2140, 1085), (21.0, 2140, 1085), (23.2, 1330, 1084)], keys=[(0, "stand")]), ] +
                           alunos(keys={2: [(0, "stand"), (2.1, "rule"), (3.0, "stand"), (8.0, "rule"), (10.0, "stand")],
                                        7: [(0, "stand"), (3.2, "rule"), (4.1, "stand"), (8.0, "rule"), (10.0, "stand")],
                                        4: [(0, "stand"), (4.3, "rule"), (5.2, "stand"), (8.0, "rule"), (10.0, "stand")],
                                        11: [(0, "stand"), (5.9, "rule"), (7.0, "stand"), (8.0, "rule"), (10.0, "stand")]},
                                  balao={2: [(2.1, "PRESENTE!")], 7: [(3.2, "PRESENTE!")], 4: [(4.3, "PRESENTE!")], 11: [(5.9, "PRESENTE!")]},
                                  looks=[[(10.1, 1.0)]] * NA, looks_f=[(10.1, 1.0)]) +
                           [davi(keys=[(0, "stand"), (20.6, "cobre_boca"), (23.2, "stand")], looks=[(10.1, 1.0), (20.6, 1.0)]),
                            leo(looks=[(10.1, 1.0)], moods=[(17.8, "worried")], talk="N", tag=[(16.3, 19.8, "LÉO · 21")]),
                            extra(sombra=None)],
                           sombra_t=[(33.0, (1.5, 2.4), 0.85)], sombra_alfa=0.65),
                    dict(desenho="sombra_chao", d25=D_PAT, alt=dict(h0=500), itens=[
                        dict(spec=K.EXTRA, pose="cab_lado", x=PX["extra"], y=YE, sx=1.1, sy=0.3, alfa=0.7, some=34.4),
                        dict(faixa=(1985, 1034, 2285, 1042, 90, 34), alfa=0.9, de=34.4, cresce=(34.4, 36.4))]),
                    dict(desenho="tinta", niveis=[(0, 0.4), (40.9, 0.4)], d25=3.0),
                    hud([(1.2, 2.6, "37 / 37", (310, 150), 40, AMARELO)]),
                    cartao([(5.6, 7.9, "diario", (960, 520), 0.9), ("w:cai-0.1", "w:longe+0.9", "sombra_poste", (960, 440), 1.4)])]),
    # 2 — a luz apaga
    2: dict(bg="patio", tensao=0.8, foco=0.0, fx=dict(shake=("w:postes", "w:acendem")),
            cam25=[(0, 1800, 880, 1.45, 0.04), (3.6, 1830, 870, 1.55, 0.05), (3.8, 1900, 800, 2.5, 0.1), (7.6, 1910, 800, 2.6, 0.1), (10.6, 1860, 780, 2.6, 0.1), (11.2, 1885, 760, 3.2, 0.1),
                   (12.5, 1250, 700, 1.2, 0.0), (15.0, 1925, 1000, 2.0, 0.1), (21.8, 1500, 760, 1.3, 0.05), (24.3, 1900, 780, 2.3, 0.08),
                   (30.4, 1860, 880, 3.2, 0.1), (33.0, 1830, 900, 3.5, 0.1)],
            actors=[elenco([marta(x=1885, y=1050, keys=[(0, "stand"), (0.8, "agacha")], moods=[(0, "worried"), (11.3, "scared")],
                                  prop=None, some=14.5, noblink=False, esc=1.0, anda=[(0, 1885, 1050), (1.0, 1885, 1050)], look=0.6, baixa=[(0, 0.0), (0.8, 0.0), (1.4, 0.2)]),
                            ] + alunos() + [
                               davi(anda=[(0, 1650, YD), (28.0, 1650, YD), (29.8, 1390, YD)]), leo(spec_de=[(34.2, K.LEO_A[0]), (34.5, K.LEO_A[1]), (34.8, K.LEO_A[2]), (35.2, K.LEO_SEM)], looks=[(24.5, 1.0)], tag=[(0.6, 2.8, "LÉO · 21")]),
                               extra(anda=[(0, 2040, YE), (13.9, 2040, YE), (14.2, 1910, YE + 6)], keys=[(0, "stand"), (3.8, "cab_lado"), (14.2, "cab_lado2")],
                                     look=-0.5, talk="E", talk_forca=True, mood="grin", noblink=True, mood_fala="talk",
                                     moods=[(0, "grin"), (6.4, "grin")]),
                           ], sombra_t=[(0, (1.3, 2.0), 0.7)]),
                    dict(desenho="tinta", niveis=[(0, 0.4), (12.4, 0.4), (13.4, 0.0)], d25=3.0),
                    dict(desenho="prancheta", x=1925, y=1088, e=1.3, de=14.9, vermelha=19.4, d25=D_PAT),
                    cartao([(19.0, 22.0, "diario_vermelho", (960, 540), 0.95)]),
                    hud([(23.0, 26.2, "NA FILA: 39  ·  NA LISTA: 37", (960, 130), 54, (255, 70, 60))]),
                    dict(desenho="pisca", pisca=[(12.6, 13.6, 0.6)], niveis=[(13.6, 0.93), (14.9, 0.0), (15.0, 0.0)], d25=0.7)]),
}

VERMELHO = (255, 70, 60)
LEO_S = K.LEO_SEM
ALT_PORTAO = dict(h0=520, vpy=600)
ALT_DEP = dict(h0=620, vpy=560)
ALT_COR = dict(h0=520, y0=1010, vpy=300)
ALT_DIR = dict(h0=700, vpy=560)
SPEC_YASMIN = K.ALUNOS[NA - 1]


def tira(sh_keys, t0, t1, a, b, passo=0.35):
    """alterna duas poses entre t0 e t1 (ex.: bater na grade): lista de keys"""
    ks, t, k = [], t0, 0
    while t < t1:
        ks.append((t, a if k % 2 == 0 else b))
        t += passo
        k += 1
    return sh_keys + ks + [(t1, b)]


def zumbi(spec, x, y, **kw):
    m = dict(spec=spec, x=x, y=y, keys=[(0, "parado")], sombra=SOMBRA_X, noblink=True, rigido=True, quieto=True, mood="calm")
    m.update(kw)
    return m


# ---------------------------------------------------------------- 3 — o portão trancado
_gate_x = [780 + i * 100 for i in range(9)]
_gate_mem = []
for _k, _x in enumerate(_gate_x):
    _y = 1088 - (_k % 2) * 16
    _sp = K.ALUNOS[(_k * 2 + 1) % (NA - 1)]
    # no fim eles VOLTAM UM POR UM (escalonados), andando em fila, em silêncio, para fora do portão (para a esquerda)
    _gate_mem.append(dict(spec=_sp, x=_x, y=_y, keys=[(0, "run"), (1.5, "hands_up"), (16.7, "hands_face"), (21.0, "flinch"), (24.8, "parado"), (31.8, "parado")],
                          mood="worried", sombra=(-0.7, 0.1), some=46.4,
                          anda=[(0, _x - 60, 1270), (1.5, _x, _y), (32.3 + _k * 0.9, _x, _y), (38.0 + _k * 0.9, -380, _y)],
                          rigido=True, quieto=True, noblink_de=17.1, looks=[(17.1, 0.0), (21.3, 0.6)]))
for _k in range(10):                                  # a segunda fileira: mais gente ("todo mundo corre")
    _x = 700 + _k * 95
    _y = 1052 - (_k % 3) * 10
    _sp = K.ALUNOS[(_k * 3 + 2) % (NA - 1)]
    _gate_mem.append(dict(spec=_sp, x=_x, y=_y, keys=[(0, "run"), (1.7, "hands_up"), (16.7, "hands_face"), (21.0, "flinch"), (24.8, "parado"), (31.8, "parado")],
                          mood="worried", sombra=(-0.7, 0.1), some=46.4, escuro=0.1,
                          anda=[(0, _x - 90, 1250), (1.7, _x, _y), (33.0 + _k * 0.9, _x, _y), (38.5 + _k * 0.9, -380, _y)],
                          rigido=True, quieto=True, noblink_de=17.2, looks=[(17.1, 0.0), (21.3, 0.6)]))
VISUAL[3] = dict(
    bg="portao", bg_troca=[(46.4, "patio")], tensao=0.6, foco=0.0, fx=dict(shake=("w:sirene", "w:estala")),
    cam25=[(0, 1230, 800, 1.15, 0.0), (2.2, 1230, 800, 1.45, 0.08), (3.0, 1230, 790, 1.9, 0.1), (6.0, 1230, 800, 1.6, 0.06), (6.4, 700, 640, 1.8, 0.06),
           (8.6, 700, 640, 1.8, 0.06), (8.9, 1230, 820, 1.2, 0.0), (13.1, 1330, 880, 1.6, 0.08), (16.4, 1330, 880, 1.7, 0.08),
           (16.7, 930, 640, 1.9, 0.05), (21.1, 950, 650, 2.2, 0.1), (21.2, 1230, 800, 1.25, 0.04), (24.6, 1260, 810, 1.38, 0.04), (24.7, 950, 650, 2.3, 0.1),
           (28.3, 970, 660, 2.6, 0.1), (28.4, 1150, 760, 1.7, 0.06), (30.1, 1180, 770, 1.8, 0.06),
           (30.3, 1230, 850, 1.2, 0.0), (34.2, 1300, 880, 1.45, 0.05), (34.3, 760, 900, 1.6, 0.05), (38.3, 700, 900, 1.7, 0.04), (38.6, 1190, 860, 2.0, 0.06), (42.1, 1190, 860, 2.0, 0.06),
           (42.4, 1190, 770, 3.5, 0.1), (46.3, 1190, 770, 3.5, 0.1), (46.5, 900, 900, 1.5, 0.06), (50.0, 760, 920, 1.9, 0.08)],
    actors=[elenco(_gate_mem + [
        zumbi(SPEC_YASMIN, 1170, 1096, keys=[(0, "run"), (1.5, "hands_up"), (16.7, "hands_face"), (21.0, "flinch"), (24.8, "parado"), (45.0, "parado")], noblink=False, noblink_de=17.1, rigido=True,
              anda=[(0, 1110, 1270), (1.5, 1170, 1096), (45.4, 1170, 1096)], frente=True, sombra=(-0.7, 0.1), mood="worried", some=46.4),
        dict(spec=LEO_S, x=1260, y=1104, keys=[(0, "run"), (1.5, "hands_up"), (16.7, "hands_face"), (21.0, "flinch"), (24.8, "parado"), (37.8, "reach"), (42.0, "parado")], mood="terrified", sombra=(-0.7, 0.1),
             anda=[(0, 1200, 1270), (1.5, 1260, 1104), (45.4, 1260, 1104)], talk="N", some=46.4),
        dict(spec=K.DAVI, x=1450, y=1100, keys=tira([(0, "run"), (1.5, "hands_up")], 13.3, 16.2, "bate_porta", "hands_up") + [(16.7, "hands_face"), (21.0, "flinch"), (24.8, "parado")], mood="terrified", sombra=(-0.7, 0.1),
             anda=[(0, 1400, 1270), (1.5, 1450, 1100), (45.6, 1450, 1100)], some=46.4),
    ], d25=prof(1090, C.CHAO_PORTAO), alt=ALT_PORTAO),
        dict(desenho="corneta", fx=714, fy=520, ativo=[("w:sirene", "w:estala+1.5"), ("w:Como", "w:Eu+1.2")], d25=1.0, esc=0.5, some=46.4),
        dict(desenho="camada", png="cantina_frente", de=46.4, d25=0.85),
        elenco([dict(spec=LEO_S, x=1000, y=1198, keys=[(0, "run")], mood="terrified", esc=1.18, de=46.4, flip=True, sombra=SOMBRA_N,
                     anda=[(46.4, 1010, 1198), (48.3, 605, 1198)], talk="N"),
                dict(spec=K.DAVI, x=1100, y=1202, keys=[(0, "run")], mood="terrified", esc=1.18, de=46.4, flip=True, sombra=SOMBRA_N,
                     anda=[(46.4, 1130, 1202), (48.2, 705, 1202)])], d25=0.95),
        cartao([(3.0, 6.0, "cadeado", (960, 520), 0.95, dict(fade=0.1)), (9.0, 13.2, "celulares", (960, 500), 0.95),
                (13.3, 16.3, "maos_grade", (960, 520), 0.95, dict(fade=0.1, tremer=7)), (38.6, 42.1, "mao_braco", (960, 520), 0.95, dict(fade=0.1)),
                ("w:olhos-0.2", 45.5, "olhos_secos", (960, 440), 1.4, dict(fade=0.1))])])

# ---------------------------------------------------------------- 4 — atrás da cantina, a chamada
_fx4 = lambda i: 900 + i * 112
_fy4 = lambda i: 1012 - i * 2
_f4 = []
for _i, _sp in enumerate(K.ALUNOS[:NA]):
    _f4.append(dict(spec=_sp, x=_fx4(_i), y=_fy4(_i), keys=[(0, "stand")], sombra=SOMBRA_N, mood="calm", looks=[(0, -0.2)]))
_f4[0]["balao"] = [(1.9, "PRESENTE!")]
_f4[1]["balao"] = [(16.5, "PRESENTE!")]
_f4[0]["keys"] = [(0, "stand"), (1.9, "rule"), (2.9, "stand")]
_f4[1]["keys"] = [(0, "stand"), (16.5, "rule"), (17.5, "stand")]
# as silhuetas: uma atrás de cada aluno, de corpo inteiro, cabeça inclinada, presentes desde o 1º quadro; ficam mais nítidas a cada nome
_sil4 = []
for _i, _sp in enumerate(K.ALUNOS[::-1][:NA]):
    _nit = {0: [(0, 0.36), (9.6, 0.36), (10.4, 1.0)], 1: [(0, 0.36), (18.0, 0.36), (18.9, 1.0)]}.get(_i, [(0, 0.36), (22.6 + _i * 0.3, 0.36), (24.2 + _i * 0.3, 1.0)])
    _sil4.append(dict(spec=_sp, x=_fx4(_i) + 56, y=_fy4(_i) - 40, esc=1.6, anda=[(0, _fx4(_i) + 120, _fy4(_i) - 230), (22.8 + _i * 0.15, _fx4(_i) + 120, _fy4(_i) - 230), (27.4 + _i * 0.15, _fx4(_i) + 56, _fy4(_i) - 40), (80, _fx4(_i) + 56, _fy4(_i) - 40)], keys=[(0, "cab_lado"), (23.0 + _i * 0.35, "cab_lado2"), (25.0 + _i * 0.35, "cab_lado")] if _i > 1 else [(0, "cab_lado")],
                      escuro=0.95, noblink=True, rigido=True, quieto=True, mood="calm", sombra=(0.7, 0.1), alfa=_nit,
                      balao=[(10.0, "PRESENTE!")] if _i == 0 else [(18.6, "PRESENTE!")] if _i == 1 else []))
VISUAL[4] = dict(
    bg="patio", tensao=0.7, foco=0.0,
    cam25=[(0, 1000, 800, 1.2, 0.0), (0.9, 940, 850, 2.2, 0.1), (4.5, 940, 850, 2.4, 0.1), (4.7, 960, 760, 2.0, 0.08), (8.6, 960, 760, 2.1, 0.08),
           (8.9, 1500, 800, 1.45, 0.05), (14.4, 1500, 800, 1.4, 0.05), (14.8, 1020, 850, 2.2, 0.1), (19.5, 1020, 780, 2.0, 0.08),
           (19.8, 800, 930, 2.5, 0.08), (23.0, 760, 920, 2.6, 0.1), (23.3, 1450, 780, 1.3, 0.05), (27.0, 1520, 780, 1.4, 0.06),
           (27.3, 1200, 800, 1.9, 0.08), (30.4, 1600, 800, 1.9, 0.08), (30.7, 800, 930, 2.1, 0.08), (34.4, 820, 930, 2.3, 0.08), (34.6, 740, 840, 3.0, 0.1),
           (37.3, 740, 840, 3.1, 0.1), (37.7, 730, 800, 2.7, 0.1), (41.5, 735, 800, 2.7, 0.08), (41.8, 430, 880, 1.8, 0.06), (46.0, 420, 900, 1.9, 0.08),
           (46.3, 760, 880, 1.6, 0.06), (49.2, 760, 900, 1.7, 0.06), (53.9, 770, 900, 1.8, 0.06)],
    bg_troca=[],
    actors=[elenco(_f4 + _sil4, d25=prof(1000, C.CHAO_PATIO), sombra_t=[(23.0, (1.0, 1.6), 0.7)]),
            dict(layer="cantina_frente", d25=0.85),
            elenco([dict(spec=LEO_S, x=715, y=1206, keys=[(0, "stand"), (37.4, "rule"), (39.4, "point_r"), (40.2, "rule"), (41.4, "stand")], mood="worried", moods=[(35.5, "scared")], look=1.0, esc=1.18, inclina=6, sombra=SOMBRA_N, talk="N"),
                    dict(spec=K.DAVI, x=595, y=1200, keys=[(0, "stand")], mood="worried", moods=[(35.5, "scared")], look=1.0, esc=1.18, inclina=4, sombra=SOMBRA_N)],
                   d25=0.95),
            dict(desenho="porta", box=C.CANTINA_PORTA, t0=44.6, dur=1.6, fundo="cantina_frente", interior="escuro", bisagra="e", amax=72, d25=0.83, cresce=0.1),
            # Marta agachada na porta da cantina, dedo na boca, lanterna apontada PRO CHÃO (nunca no rosto de ninguém); ela fica longe do Léo
            elenco([dict(spec=K.MARTA_SOLTA, x=300, y=1196, keys=[(0, "agacha_lanterna")], mood="worried", esc=1.2, de=45.6, noblink=False, prop="lanterna",
                         anda=[(45.6, 300, 1196), (48.2, 400, 1200)], baixa=[(0, 0.3)], sombra=SOMBRA_N, look=0.6)], d25=0.8),
            dict(desenho="cone", path=[(46.2, 405, 1060), (48.2, 505, 1064), (60, 505, 1064)], ang=78, comp=320, abre=22, k=0.9, cor=(255, 240, 190), tremor=0.5, de=46.2, d25=0.8, halo=60),
            dict(desenho="cartao", itens=[("w:Elas", "w:inclinada+0.9", "sil_fila", (960, 500), 1.25, dict(fade=0.1)), ("w:dedo-0.3", "end", "marta_dedo", (960, 500), 1.35, dict(fade=0.1))], d25=0.79, d_fixo=True),   # na frente das camadas de primeiro plano
            hud([(1.0, 14.9, "1 / 37", (960, 120), 40, AMARELO), (15.0, 24.0, "2 / 37", (960, 120), 40, AMARELO),
                 (24.0, 27.0, "5 / 37", (960, 120), 40, AMARELO), (27.0, 33.2, "7 / 37", (960, 120), 40, AMARELO), (33.3, "end", "8 / 37", (960, 120), 40, AMARELO)])])


# ---------------------------------------------------------------- 5 — depósito de bolas, a regra
_DEP_D = 1.02
# 73 s no depósito: plano novo a cada 2 a 5 s, alternando o depósito inteiro, a porta com o cabo de vassoura (tremendo nas batidas),
# a fresta de luz embaixo da porta e os rostos; insertos do visor, das mãos e dos pés
_cam5 = [(0, 1344, 700, 1.1, 0.0), (2.6, 1344, 700, 1.15, 0.03), (2.9, 1480, 830, 2.3, 0.08), (5.5, 1480, 830, 2.3, 0.05), (5.8, 1590, 440, 2.8, 0.1), (9.9, 1590, 440, 2.8, 0.05),
         (10.2, 930, 880, 2.6, 0.1), (14.2, 960, 880, 2.7, 0.08), (14.5, 1344, 760, 1.25, 0.04), (18.0, 1300, 760, 1.3, 0.04), (18.3, 1000, 880, 2.4, 0.1), (21.4, 1020, 880, 2.5, 0.08),
         (21.6, 1500, 760, 1.8, 0.06), (25.2, 1480, 770, 1.9, 0.05), (25.3, 1150, 880, 2.2, 0.08), (29.1, 1170, 880, 2.3, 0.06),
         (29.2, 1480, 900, 2.0, 0.06), (31.1, 1480, 900, 2.1, 0.05), (31.2, 1480, 820, 1.6, 0.05), (36.6, 1470, 820, 1.7, 0.05),
         (36.8, 1310, 880, 2.9, 0.1), (42.7, 1310, 880, 3.1, 0.1), (42.8, 1200, 890, 2.5, 0.1), (45.0, 1200, 890, 2.5, 0.08),
         (48.2, 1100, 880, 3.0, 0.1), (51.2, 1100, 880, 3.1, 0.1), (51.3, 1450, 640, 2.4, 0.08), (52.3, 1450, 640, 2.5, 0.08), (52.4, 1590, 440, 3.0, 0.1),
         (57.2, 1590, 440, 3.2, 0.1), (57.3, 1300, 720, 1.2, 0.03), (60.7, 1300, 720, 1.25, 0.03), (60.8, 1480, 800, 1.7, 0.06), (63.4, 1480, 800, 1.8, 0.06),
         (63.5, 1590, 1000, 3.3, 0.1), (70.4, 1590, 1000, 3.3, 0.05), (70.5, 1250, 880, 2.0, 0.06), (73.0, 1200, 880, 2.2, 0.1)]
VISUAL[5] = dict(
    bg="deposito", tensao=0.8, foco=0.0, fx=dict(shake=("w:Outra", "w:forte")), cam25=_cam5,
    actors=[dict(desenho="fresta", d25=1.45, passam=[(-30, 6.6, 20), (70, 7.6, 17), (150, 9.4, 24), (20, 23.0, 21), (120, 26.0, 19), (180, 40.0, 22), (-10, 44.0, 18)],
                 davi=(52.6, 56.0), pes=[("w:Uma", 1), ("w:Duas", 2), ("w:Duas+1.6", 4), ("w:Cinco", 5)]),
            dict(desenho="cabo", topo=(1595, 664), pe=(1420, 1012), poe=(2.9, 3.9),
                 tremer=[(31.9, 32.7, 3), (34.8, 36.9, 4), (60.9, 61.7, 4), (62.4, 63.3, 8), (63.5, 70.4, 2.5)], d25=1.45),
            elenco([dict(spec=K.MARTA_SOLTA, x=900, y=1200, keys=[(0, "agacha")], mood="terrified", prop="lanterna", talk="L", sombra=None,
                         look=0.5, esc=1.1),
                    dict(spec=LEO_S, x=1110, y=1204, keys=[(0, "agacha"), (45.2, "point_r")], mood="worried", moods=[(34.5, "terrified")], look=-0.3, talk="N", sombra=None),
                    dict(spec=K.DAVI, x=1310, y=1200, keys=[(0, "agacha"), (45.0, "cobre_boca")], mood="worried", moods=[(30.0, "terrified"), (41.8, "terrified")], look=-0.3,
                         prop="mao_boca", prop_from=45.0, sombra=None)],
                   d25=_DEP_D, alt=ALT_DEP),
            dict(desenho="lanterna", base=0.8, d25=0.7, brilho=0.2,
                 fontes=[dict(x=1010, y=920, r=560, ry=420, k=1.0, cor=(255, 232, 176), tremor=0.35), dict(x=1455, y=510, r=150, ry=110, k=0.8, cor=(150, 170, 255), d=1.45),
                         dict(x=1455, y=1005, r=260, ry=70, k=0.7, cor=(255, 190, 120), d=1.45)]),
            cartao([(5.8, 9.9, "visor_sil", (960, 520), 0.9, dict(fade=0.12)), (45.0, 48.1, "maos_boca1", (960, 520), 0.92, dict(fade=0.1)),
                    (52.4, 57.2, "visor_davi", (960, 520), 0.92, dict(fade=0.1)),
                    ("w:Uma", "w:Duas", "pes1", (960, 520), 0.92, dict(fade=0.08)), ("w:Duas", "w:Cinco", "pes2", (960, 520), 0.92, dict(fade=0.08, tremer=3)),
                    ("w:Cinco", "end", "pes5", (960, 520), 0.92, dict(fade=0.08, tremer=3))])])

# ---------------------------------------------------------------- 6 — a falsa Marta
# Davi (com o celular) à esquerda, Léo no meio, a falsa Marta à direita, perto da porta. Luz do celular vindo da esquerda: a sombra de quem está
# no escuro cai para a direita (longe do celular); a da falsa Marta cai para a ESQUERDA, em cima do Léo e do Davi.
_cam6 = [(0, 1250, 800, 1.2, 0.0), (3.0, 1250, 800, 1.3, 0.04), (3.3, 1450, 880, 1.5, 0.08), (5.0, 1440, 880, 1.55, 0.06), (5.3, 1100, 800, 2.5, 0.1), (8.5, 1160, 800, 2.5, 0.1),
         (8.8, 1250, 850, 1.4, 0.05), (9.4, 1250, 850, 1.4, 0.05), (9.7, 1400, 850, 1.6, 0.1), (13.1, 1420, 850, 1.7, 0.08),
         (13.4, 1300, 980, 1.25, 0.04), (17.9, 1330, 980, 1.3, 0.04), (18.0, 1880, 780, 3.0, 0.1), (20.9, 1880, 780, 3.2, 0.08),
         (21.0, 1500, 860, 1.5, 0.06), (23.0, 1520, 860, 1.55, 0.06), (23.1, 1880, 790, 3.5, 0.1), (26.0, 1880, 790, 3.7, 0.08),
         (26.1, 1540, 870, 1.5, 0.06), (28.2, 1560, 870, 1.55, 0.05), (28.3, 1880, 790, 3.8, 0.1), (29.9, 1880, 790, 3.9, 0.06),
         (30.0, 1300, 900, 1.9, 0.1), (31.2, 1300, 900, 2.0, 0.06), (31.3, 1000, 850, 2.6, 0.1), (33.8, 1000, 850, 2.8, 0.1),
         (34.0, 1000, 850, 2.6, 0.06), (36.8, 1000, 850, 2.6, 0.05), (37.0, 1330, 870, 1.7, 0.08), (40.0, 1350, 850, 1.55, 0.06), (43.2, 1500, 780, 1.45, 0.08)]
VISUAL[6] = dict(
    bg="deposito", tensao=0.95, foco=0.0, fx=dict(shake=("w:Chuto", "w:Abro")), cam25=_cam6,
    actors=[dict(desenho="cabo", topo=(1595, 664), pe=(1420, 1012), cai="w:vassoura", d25=1.45),
            dict(desenho="porta", box=C.DEP_PORTA, t0="w:porta", dur=0.5, fundo="deposito_fundo", interior=("patio_fundo", (1480, 300, 1980, 1000)), bisagra="d", amax=80, d25=1.45),
            elenco([dict(spec=K.DAVI, x=860, y=1090, keys=[(0, "stand"), (5.1, "point_r"), (33.8, "tapa_dois"), (36.8, "run")], prop="phone", prop_from=5.1, prop_until=36.8, mood="worried",
                         moods=[(30.0, "terrified")], look=0.6, sombra=None, talk="D", anda=[(0, 860, 1090), (36.7, 860, 1090), (38.6, 1330, 1100), (41.4, 1330, 1100), (43.0, 1475, 985)], some=43.0),
                    dict(spec=LEO_S, x=1230, y=1096, keys=[(0, "stand"), (33.6, "tapa_dois"), (36.2, "stand"), (37.0, "run"), (37.5, "chuta"), (38.6, "stand"), (39.9, "run")], mood="worried",
                         moods=[(18.1, "scared")], look=0.8, sombra=None, talk="N",
                         anda=[(0, 1230, 1096), (33.3, 1230, 1096), (34.1, 940, 1098), (36.6, 940, 1098), (37.5, 1290, 1102), (41.2, 1290, 1102), (43.0, 1455, 985)], some=43.0),
                    dict(spec=K.MARTA_SOLTA, x=1880, y=1086, keys=[(0, "stand"), (1.5, "point_r"), (3.9, "stand")], noblink=True, mood="calm", moods=[(22.3, "grin")], esc=1.1,
                         talk="F", talk_forca=True, sombra=None, look=-0.4,
                         anda=[(0, 1880, 1196), (36.5, 1880, 1196), (38.6, 1890, 1190), (41.5, 1850, 1190), (43.2, 1880, 1100)], rigido=True)],
                   d25=_DEP_D, alt=ALT_DEP, sombra_alfa=0.9, sombra_t=[(13.3, (1.0, 1.0), 1.0)]),
            dict(desenho="lanterna", base=0.8, d25=0.7, brilho=0.34,
                 fontes=[dict(x=1320, y=800, r=620, ry=430, k=1.0, cor=(226, 240, 255), de=5.1, tremor=0.12), dict(x=1340, y=1130, r=1100, ry=150, k=1.0, cor=(226, 240, 255), de=9.5, some=36.7), dict(x=1455, y=510, r=150, ry=110, k=0.8, cor=(150, 170, 255), d=1.45),
                         dict(x=1830, y=800, r=300, ry=360, k=0.8, cor=(236, 244, 255), de=9.1), dict(x=1000, y=900, r=300, ry=300, k=0.25, cor=(120, 130, 170))],
                 niveis=[(40.3, 0.15)]),
            dict(desenho="cone", x=1010, y=745, ang_t=[(5.1, -40), (6.8, -60), (8.6, -35), (9.6, 4), (30, 4)], comp=640, abre=19, k=0.62, cor=(236, 244, 255), tremor=0.3, de=5.1, some=36.7, d25=_DEP_D, halo=70),
            dict(desenho="sombra_chao", d25=_DEP_D, alt=ALT_DEP, itens=[
                dict(spec=K.DAVI, pose="point_r", x=860, y=1040, h=520, inclina=0.55, alfa=0.8, de=11.9, some=36.7, cresce=(11.9, 13.0)),
                dict(spec=LEO_S, pose="stand", x=1230, y=1040, h=520, inclina=0.55, alfa=0.8, de=11.9, some=36.7, cresce=(11.9, 13.0)),
                dict(spec=K.MARTA_SOLTA, pose="stand", x=1820, y=1040, h=930, inclina=-1.8, alfa=0.9, de=11.9, some=36.7, cresce=(12.6, 15.4))]),
            cartao([(34.0, 36.8, "maos_boca", (960, 520), 0.95, dict(fade=0.1))])])


# ---------------------------------------------------------------- 7 — a quadra e o corredor (turma de 2011)
# corrida pela quadra: Léo e Davi passam, colados na parede, no meio de vultos escuros que giram a cabeça em cascata
_V7 = 154.0                                  # px/s da corrida
_cop7 = []
for _k in range(11):
    _x = 760 + _k * 135
    _y = (905, 985, 1050, 940)[_k % 4]
    _tk = 0.3 + (2260 - (_x + 160)) / _V7
    _cop7.append(zumbi(K.ALUNOS[(_k * 3 + 2) % NA], _x, _y, keys=[(0, "stand"), (_tk, "cab_lado"), (_tk + 1.1, "cab_lado2")], escuro=0.95, looks=[(_tk, -1.0), (_tk + 1.1, -0.6)],
                       sombra=(0.7, 0.1), alfa=[(0, 1.0)]))
_D7 = prof(980, C.CHAO_PATIO)
VISUAL[7] = dict(
    bg="patio", bg_troca=[(11.2, "corredor")], tensao=0.9, foco=0.0, flash=11.2,
    cam25=[(0, 1500, 800, 1.3, 0.05), (4.0, 1380, 800, 1.3, 0.05), (4.3, 1250, 800, 2.1, 0.08), (7.1, 1150, 800, 2.2, 0.08), (7.4, 1000, 800, 1.35, 0.05), (10.6, 950, 800, 1.3, 0.05),
           (10.9, 700, 780, 1.25, 0.0), (11.4, 540, 780, 1.25, 0.0), (14.0, 900, 740, 1.3, 0.06),
           (17.3, 800, 640, 1.5, 0.08), (20.2, 1400, 540, 1.7, 0.1), (21.6, 1400, 560, 1.6, 0.1), (33.6, 1250, 700, 1.3, 0.05), (36.0, 1150, 800, 1.25, 0.04),
           (41.4, 1200, 800, 1.3, 0.04), (41.5, 1520, 760, 2.2, 0.06), (43.5, 1520, 760, 2.3, 0.06), (43.6, 1540, 740, 2.6, 0.1), (47.2, 1540, 740, 2.75, 0.1)],
    actors=[elenco(_cop7 + [dict(spec=LEO_S, x=2260, y=1085, keys=[(0, "run")], mood="terrified", sombra=SOMBRA_N, anda=[(0.0, 2000, 1085), (10.8, 640, 1085)], talk="N"),
                            dict(spec=K.DAVI, x=2350, y=940, keys=[(0, "run")], mood="terrified", sombra=SOMBRA_N, anda=[(0.0, 2100, 1090), (10.8, 750, 1090)])],
                   d25=_D7, some=11.2, sombra_t=[(0, (1.0, 1.4), 0.7)]),
            hud([(9.3, 10.2, "13", (960, 120), 90, VERMELHO), (10.2, 11.2, "14", (960, 120), 90, VERMELHO)], some=11.2),
            dict(desenho="lanterna", base=0.5, d25=0.7, de=11.2, brilho=0.25, cor=(4, 8, 14),
                 fontes=[dict(x=900, y=640, r=1200, ry=700, k=0.6, cor=(200, 230, 215), de=11.2, some=17.2),
                         dict(x=640, y=430, r=250, ry=210, k=1.0, cor=(240, 248, 255),
                              path=[(17.2, 665, 430), (18.0, 665, 430), (18.5, 915, 430), (19.0, 915, 430), (19.4, 1165, 430), (19.7, 1165, 430), (20.2, 1415, 430), ("end", 1415, 430)], de=17.2),
                         dict(x=1000, y=900, r=700, ry=500, k=0.5, cor=(200, 230, 215), de=17.2)]),
            # no corredor eles andam devagar ao longo do mural, o Davi passando a luz do celular foto por foto (2008, 2009, 2010, 2011)
            elenco([dict(spec=LEO_S, x=150, y=1010, keys=[(0, "run"), (13.8, "stand")], mood="terrified", sombra=(-0.6, 0.1), anda=[(11.2, 150, 1010), (13.8, 600, 1010), (16.8, 600, 1010), (21.2, 1250, 1010), (50, 1250, 1010)], de=11.2,
                         talk="N", looks=[(14.5, 0.6)]),
                    dict(spec=K.DAVI, x=100, y=1016, keys=[(0, "run"), (13.8, "stand"), (15.0, "phone_up")], mood="terrified", sombra=(-0.6, 0.1), prop="phone", prop_from=15.0,
                         anda=[(11.2, 70, 1016), (13.8, 760, 1016), (16.8, 760, 1016), (21.2, 1420, 1016), (50, 1420, 1016)], de=11.2, looks=[(14.5, 0.3)], frente=True)],
                   d25=prof(1010, C.CHAO_COR), alt=ALT_COR, de=11.2),
            cartao([(21.9, 30.4, "foto2011", (1480, 330), 0.5, dict(fade=0.1)), (30.4, 33.7, "foto2011b", (1480, 330), 0.5, dict(fade=0.08)),
                    (29.0, 35.8, "garoto_2011", (1530, 640), 0.68, dict(fade=0.1)), (36.0, "end", "placa", (1450, 260), 0.58, dict(fade=0.1))])])

# ---------------------------------------------------------------- 8 — o corredor, as portas
def _sai_porta(spec, porta, t0, t1, dx=0, esc=1.0, lado=1):
    """alguém que sai de dentro da sala pela porta que acabou de abrir (camada da parede, na escala da porta): parado no escuro do vão
    (escurecido, já com a porta toda aberta), dá um passo para fora, para a luz do corredor, e vira para eles; some no corte (t1), quando o
    plano aberto o mostra já no corredor, na frente da mesma porta"""
    x0, _, x1 = C.CR_PORTAS[porta]
    cx = x0 + (x1 - x0) * (0.66 if lado > 0 else 0.34)
    xs = x1 + 60 + dx if lado > 0 else x0 - 60 - dx
    base = dict(spec=spec, y=880, h=int(440 * esc), keys=[(0, "parado")], mood="grin" if spec is K.MARTA_SOLTA else "calm", noblink=True, rigido=True,
                quieto=True, sombra=None, frente=True)
    dentro = dict(base, x=cx, escuro=0.78, de=t0, some=_mais(t0, 0.6))
    fora = dict(base, x=cx, escuro=0.3, de=_mais(t0, 0.6), some=t1, anda=[(_mais(t0, 0.6), cx, 880), (_mais(t0, 1.6), xs, 884)])
    return [dentro, fora]


def _mais(c, s):
    """deixa + s segundos (aceita número ou 'w:palavra[+x]')"""
    if isinstance(c, (int, float)):
        return c + s
    if "+" in c:
        base, off = c.split("+")
        return f"{base}+{float(off) + s:.2f}"
    return f"{c}+{s:.2f}"


# corrida em dois trechos (câmera acompanhando, o fundo passa), depois plano aberto: a falsa Marta e as cópias saem das portas ATRÁS deles
_P = C.CR_PORTAS
_cx = lambda x: x + 200
_run1 = [(0.3, 700), (4.4, 1550)]
VISUAL[8] = dict(
    bg="corredor", tensao=0.95, foco=0.0, flash="w:estoura",
    cam25=[(0, 620, 800, 1.5, 0.05), (3.4, 1150, 800, 1.5, 0.05), (3.8, 1250, 600, 1.25, 0.04), (5.85, 1250, 560, 1.2, 0.04), (5.9, 900, 800, 2.2, 0.06), (9.3, 1650, 800, 2.2, 0.06),
           (9.34, 1260, 780, 1.15, 0.0), (12.7, 1260, 780, 1.15, 0.0),
           (12.8, 1000, 760, 1.25, 0.03), (14.4, 900, 760, 1.3, 0.03), (14.5, 470, 660, 1.9, 0.06), (17.4, 500, 670, 2.0, 0.06), (17.5, 1560, 680, 1.6, 0.05), (18.95, 1580, 680, 1.65, 0.04), (19.0, 1392, 720, 1.3, 0.03), (20.96, 1392, 720, 1.33, 0.03),
           (21.0, 1500, 800, 1.3, 0.04), (26.8, 1560, 800, 1.35, 0.06)],
    actors=[dict(desenho="pisca", niveis=[("w:estoura", 0.55)], pisca=[("w:estoura", "w:estoura+0.5", 0.85)], d25=0.7),
            dict(desenho="faisca", t0="w:estoura", fx=1250, fy=255, df=1.5, d25=1.0, tubo=True),
            # as portas abrem sozinhas, uma por uma, ATRÁS deles (A na deixa "abrir", B em "Dezessete", C em "Dezoito"), e de cada uma sai alguém:
            # a figura nasce no escuro do vão (camada da parede, escala da porta), dá um passo pra fora pelo lado da maçaneta e vira para o corredor
            dict(desenho="porta", interior="sala", box=(_P["A"][0], 286, _P["A"][2], 880), t0="w:abrir", dur=0.6, fundo="corredor_fundo", bisagra="e", amax=70, d25=1.5),
            dict(desenho="porta", interior="sala", box=(_P["B"][0], 286, _P["B"][2], 880), t0="w:Dezessete", dur=0.6, fundo="corredor_fundo", bisagra="e", amax=70, d25=1.5),
            dict(desenho="porta", interior="sala", box=(_P["C"][0], 286, _P["C"][2], 880), t0="w:Dezoito", dur=0.6, fundo="corredor_fundo", bisagra="d", amax=70, d25=1.5),
            elenco(_sai_porta(K.ALUNOS[0], "A", "w:abrir+0.7", 21.0) + _sai_porta(K.MARTA_SOLTA, "B", "w:Dezessete+0.7", 21.0, esc=1.1, dx=-40)
                   + _sai_porta(K.ALUNOS[3], "C", "w:Dezoito+0.7", 21.0, lado=-1), d25=1.5, alt=dict(h0=430, y0=880, vpy=300)),
            elenco([dict(spec=LEO_S, x=400, y=1010, keys=[(0, "run"), (17.6, "stand"), (19.5, "flinch"), (20.5, "stand")], mood="terrified", sombra=(-0.6, 0.1), talk="N",
                         anda=[(0.3, 400, 1010), (5.2, 1300, 1010), (5.85, 1340, 1010), (5.9, 700, 1010), (9.3, 1450, 1010), (9.34, 900, 1010), (13.6, 1450, 1010), (17.5, 2235, 1010), (50, 2235, 1010)],
                         looks=[(17.6, -1.0)]),
                    dict(spec=K.DAVI, x=300, y=1022, keys=[(0, "run"), (17.6, "stand"), (19.0, "bate_porta"), (20.4, "hands_up")], mood="terrified", sombra=(-0.6, 0.1),
                         anda=[(0.3, 160, 1022), (5.2, 1060, 1022), (5.85, 1100, 1022), (5.9, 460, 1022), (9.3, 1210, 1022), (9.34, 660, 1022), (13.6, 1210, 1022), (17.5, 2125, 1022), (50, 2125, 1022)],
                         looks=[(20.4, -1.0)]),
                    # depois do corte (20 s) os que saíram das salas já estão no corredor, na frente da porta de onde saíram, vindo atrás deles
                    zumbi(K.ALUNOS[0], 520, 930, de=21.0, escuro=0.3, keys=[(0, "cab_lado")], sombra=(0.5, 0.1), anda=[(21.0, 520, 930), (26.8, 1000, 1030)]),
                    zumbi(K.MARTA_SOLTA, 1700, 930, de=21.0, mood="grin", esc=1.1, escuro=0.15, keys=[(0, "parado")], sombra=(0.5, 0.1), anda=[(21.0, 1700, 930), (26.8, 1760, 1030)]),
                    zumbi(K.ALUNOS[3], 1800, 920, de=21.0, escuro=0.3, keys=[(0, "cab_lado")], sombra=(0.5, 0.1), anda=[(21.0, 1800, 920), (26.8, 1880, 990)])],
                   d25=prof(1010, C.CHAO_COR), alt=ALT_COR),
            hud([(3.1, 6.2, "15", (960, 120), 90, VERMELHO), (6.2, 17.7, "16", (960, 120), 90, VERMELHO), (17.8, 19.0, "17", (960, 120), 90, VERMELHO),
                 (19.1, 25.0, "18", (960, 120), 90, VERMELHO)])])

# ---------------------------------------------------------------- 9 — a diretoria e o microfone
# A turma bate na PORTA (à esquerda): a folha treme/racha a cada batida, luz e pés sob a porta, dedos no vão. A janela (à direita) só mostra
# poucos vultos azulados ao longe, no pátio. Léo de frente (3/4, olhando a porta) até virar para a janela (41 s); aí vira de costas e o reflexo
# mostra o rosto dele e o Extra de corpo inteiro, grin, colado atrás.
_JX0, _JY0, _JX1, _JY1 = C.DR_JANELA
_dissolve = [(80.2 + 0.3 * k) for k in range(6)]
_fora = []
_pos_fora = [(1390, 780), (1500, 745), (1620, 790), (1730, 750), (1800, 800), (1450, 700)]
for _k, (_x, _y) in enumerate(_pos_fora):
    _fora.append(dict(spec=K.ALUNOS[(_k * 2) % NA], x=_x, y=_y, h=int(105 + (_y - 640) * 1.1), keys=[(0, "cab_lado" if _k % 2 else "parado")], escuro=0.9, noblink=True, quieto=True,
                      sombra=None, rigido=True, mood="calm", alfa=[(_dissolve[_k], 0.9), (_dissolve[_k] + 0.6, 0.0)], some=_dissolve[_k] + 0.62))
_BAT9 = [5.8, 7.3, 9.3, 11.0, 13.3, 14.2, 17.2, 21.3, 26.6, 31.0, 36.6, 43.0, 48.6, 54.0, 59.4, 62.4, 64.2]
_LX9 = 1430                        # Léo (x dos pés)
_EDGE9 = 811                       # borda direita da mesa empurrada (no lugar final)
VISUAL[9] = dict(
    bg="diretoria", tensao=0.9, foco=0.0, flash=80.1, fx=dict(shake=("w:batem", "w:rachando")),
    cam25=[(0, 1100, 820, 1.2, 0.0), (0.95, 1060, 820, 1.25, 0.03), (1.0, 704, 820, 1.5, 0.04), (3.2, 720, 830, 1.55, 0.04), (3.3, 1000, 880, 1.6, 0.08), (5.4, 920, 880, 1.6, 0.05), (5.7, 640, 760, 1.5, 0.08), (6.8, 650, 770, 1.55, 0.04),
           (6.9, 760, 880, 1.6, 0.05), (9.8, 780, 880, 1.7, 0.05), (10.0, 1440, 830, 1.8, 0.08), (10.9, 1440, 830, 1.85, 0.05), (11.0, 900, 840, 1.4, 0.05), (12.3, 900, 840, 1.45, 0.04),
           (12.4, 1450, 740, 2.1, 0.08), (14.8, 1460, 740, 2.3, 0.06), (19.0, 1460, 760, 2.3, 0.06), (19.4, 1450, 880, 1.6, 0.06),
           (23.5, 1450, 760, 2.2, 0.08), (25.3, 1450, 770, 2.3, 0.06), (25.4, 1450, 880, 1.6, 0.05), (28.1, 1450, 880, 1.6, 0.05),
           (33.0, 640, 770, 1.5, 0.08), (35.2, 650, 780, 1.55, 0.04), (35.4, 1450, 730, 2.1, 0.08), (38.4, 1455, 740, 2.2, 0.06),
           (38.6, 1150, 860, 1.3, 0.05), (40.8, 1250, 850, 1.35, 0.05), (41.0, 1580, 560, 1.45, 0.08), (46.0, 1585, 565, 1.5, 0.06),
           (46.5, 1700, 430, 3.0, 0.08), (49.5, 1700, 440, 3.2, 0.06), (49.7, 1730, 420, 3.6, 0.08), (52.2, 1730, 430, 3.7, 0.06),
           (52.4, 1450, 800, 1.9, 0.08), (54.0, 1450, 790, 2.0, 0.06), (54.2, 1590, 560, 1.45, 0.08), (59.0, 1590, 560, 1.5, 0.05),
           (59.2, 1660, 420, 2.9, 0.08), (62.5, 1660, 430, 3.0, 0.06), (62.9, 700, 860, 1.5, 0.05), (70.4, 760, 860, 1.7, 0.08),
           (70.7, 1600, 560, 1.45, 0.06), (77.8, 1600, 560, 1.5, 0.06), (78.1, 1590, 540, 2.0, 0.1), (79.7, 1590, 520, 2.0, 0.05), (83.2, 1600, 470, 1.55, 0.08)],
    actors=[dict(layer="mesa_diretoria", d25=1.2),
            dict(desenho="obj", png="mesa_porta", path=[(0, 250, 0), (3.2, 250, 0), (5.1, 0, 0), (80, 0, 0)], bats=_BAT9, amp=5.0, d25=1.12),
            dict(desenho="dano", box=C.DR_PORTA, cracks=(5.6, 12.5), maos=(6.0, 62.4), pes=(5.6, 66.0), n=4, bat=_BAT9, d25=1.5),
            elenco(_fora, d25=1.5, alt=dict(h0=100, y0=600, vpy=100)),
            dict(desenho="halo", x=1560, y=790, r=300, cor=(255, 214, 150), niveis=[(78.1, 0.55), (83.0, 0.7)], d25=1.5),
            elenco([dict(spec=K.EXTRA_LIMPO, x=1560, y=800, h=200, keys=[(0, "parado")], mood="happy", noblink=False, quieto=False, sombra=None, de=78.1, alfa=[(78.1, 0.0), (78.7, 1.0)], look=0.0)], d25=1.5),
            dict(desenho="reflexo", caixa=C.DR_JANELA, niveis=[(0, 0.0), (41.0, 0.86), (65.4, 0.86), (74.0, 0.6), (80.1, 0.34)], extra=(41.0, 81.4, 78.1), olhos_fechados=52.8, mic=10.4,
                 cx=_LX9 + 210 - 1240 - 20, ex_dx=150, ex_k=0.92, h=520, d25=1.5),
            elenco([dict(spec=K.DAVI, x=1340, y=1175, keys=[(0, "stand"), (1.0, "key"), (2.3, "stand"), (3.3, "empurra_mesa"), (5.1, "stand"), (9.2, "flinch"), (10.0, "stand"), (21.2, "flinch"), (22.0, "stand"),
                                                              (36.5, "flinch"), (37.4, "stand"), (62.3, "flinch"), (63.2, "stand")],
                         mood="terrified", prop="key", prop_from=1.0, prop_until=2.3,
                         anda=[(0.0, 1050, 1200), (0.9, 470, 1176), (2.3, 470, 1176), (3.1, _EDGE9 + 250 + 135, 1176), (3.3, _EDGE9 + 250 + 135, 1176), (5.1, _EDGE9 + 135, 1176), (80, _EDGE9 + 135, 1176)],
                         rigido=True, sombra=None, look=0.5, moods=[(5.4, "terrified")]),
                    dict(spec=LEO_S, x=_LX9, y=1200, keys=[(0, "stand"), (10.0, "reach"), (11.8, "mic_frente"), (41.0, "mic_costas"), (81.4, "stand")], mood="worried", moods=[(14.5, "scared"), (59.0, "determined")],
                         look=-0.9, looks=[(41.0, 0.0), (81.4, 0.3)], costas_int=[(41.0, 81.4)], luar=1.5, prop="microfone", prop_from=10.5, sombra=None, h=720, quieto=False, talk="N"),
                    # o Extra já está na sala desde o 1º quadro, de pé no canto ao lado da janela, meio na sombra (não é vulto chapado: rosto e o 21
                    # vermelho dá pra ver); enquanto o Léo lê o papel, ele anda devagar até ficar colado nas costas dele
                    dict(spec=K.EXTRA, x=1990, y=1000, keys=[(0, "parado")], mood="grin", noblink=True, escuro=0.5, some=41.0, sombra=None, quieto=True, esc=1.12,
                         anda=[(0, 1990, 1000), (33.0, 1990, 1000), (37.8, 2180, 1170), (40.8, _LX9 + 110, 1216)], frente=True),
                    dict(spec=K.EXTRA, x=_LX9 + 110, y=1216, keys=[(0, "cab_lado")], costas=True, luar=1.5, de=41.0, some=81.4, h=790, sombra=None, quieto=True)],
                   d25=1.01, alt=ALT_DIR),
            cartao([(1.0, 2.0, "tranca1", (960, 520), 1.0, dict(fade=0.08)), (2.0, 3.2, "tranca2", (960, 520), 1.0, dict(fade=0.05, tremer=3)), (6.9, 8.5, "porta1", (960, 520), 1.0, dict(fade=0.08, tremer=5)), (8.5, 10.2, "porta2", (960, 520), 1.0, dict(fade=0.08, tremer=6)),
                    (11.0, 12.3, "porta3", (960, 520), 1.0, dict(fade=0.08, tremer=8)), (14.9, 19.1, "mic_botao", (960, 520), 1.0, dict(fade=0.1, zoom=(0.95, 1.08))),
                    (19.3, 23.5, "papel1", (960, 520), 1.0, dict(fade=0.1, zoom=(0.92, 1.04))),
                    (25.4, 28.1, "papel1", (1290, 610), 1.55, dict(fade=0.08, zoom=(1.5, 1.7), xy1=(1330, 620))),
                    (28.2, 33.0, "papel2", (960, 520), 1.0, dict(fade=0.08, zoom=(1.0, 1.2), xy1=(900, 430)))]),
            dict(desenho="pisca", niveis=[(0, 0.12), (80.1, 0.0)], pisca=[(43.9, 44.2, 0.55)], d25=0.7),
            dict(desenho="flash", picos=[(80.1, 1.1, 1.0), (80.9, 0.7, 0.35)], cor=(255, 246, 214), centro=(1700, 480), raio=1100, d25=1.0)])


# ---------------------------------------------------------------- 10 — o pátio ao sol, a sombra
# O sol de fim de tarde está baixo, ATRÁS DA CÂMERA, batendo de frente na fila (rostos dourados, céu rosa e laranja).
# Toda sombra nasce dos pés e cai PRA TRÁS (para o fundo do pátio, rumo ao ponto de fuga); a do Léo nasce dos pés dele
# e cai PRA FRENTE, contra o sol, em direção à câmera. Sombras engrossadas (sombra_dil) para ficarem coladas aos pés e legíveis.
SOMBRA_S = (-0.95, -0.42)       # pra trás: o sol está atrás da câmera, um pouco à direita -> sombras para o fundo e para a esquerda
SOMBRA_L = (0.95, 0.58)         # a do Léo: o contrário exato, pra frente (para a câmera) e para a direita
_f10 = []
for _i, _sp in enumerate(K.ALUNOS[:NA]):
    _esf = _i in (1, 5, 8)
    _f10.append(dict(spec=_sp, x=230 + _i * 88, y=1004 - _i * 2, keys=[(0, "stand")] + ([(3.5 + _i * 0.3, "hands_face"), (6.2 + _i * 0.3, "stand")] if _esf else [(0, "stand")]),
                     mood="worried", sombra=SOMBRA_S, looks=[(0, 0.0), (5.0, 0.4)]))
for _i, _sp in enumerate(K.ALUNOS[::-1][:NA - 1]):
    _f10.append(dict(spec=_sp, x=274 + _i * 88, y=872 - _i * 2, keys=[(0, "stand")], mood="worried", sombra=SOMBRA_S, escuro=0.08))
for _m in _f10:                                      # no fim a turma é dispensada e sai pela esquerda (o cartão final fica sem rosto embaixo)
    _i = _f10.index(_m)
    _m["anda"] = [(0, _m["x"], _m["y"]), (57.4 + 0.11 * (_i % 12), _m["x"], _m["y"]), (62.2 + 0.08 * (_i % 12), -260, _m["y"] + 6)]
    _m["rigido"] = False
VISUAL[10] = dict(
    bg="patio_sol", tensao=0.55, foco=0.0, cta_short="w:Comenta", cta_txt=("QUAL O", "NÚMERO?"), cta_y=230, cta_x=0.3,
    cam25=[(0, 1100, 760, 1.2, 0.0), (3.5, 1200, 760, 1.3, 0.04), (8.5, 1250, 700, 1.3, 0.04), (8.9, 1404, 580, 2.0, 0.08), (12.5, 1404, 580, 2.1, 0.06), (12.8, 1330, 880, 1.8, 0.08),
           (14.3, 1330, 880, 1.8, 0.08), (14.5, 1330, 860, 2.3, 0.1), (16.3, 1330, 860, 2.3, 0.08), (16.8, 1480, 880, 1.9, 0.08), (25.6, 1520, 880, 1.9, 0.06),
           (26.0, 1650, 860, 2.0, 0.08), (28.9, 1670, 860, 2.0, 0.06),
           # o sol de frente: plano aberto, rostos dourados, sombras longas para o fundo
           (29.1, 1150, 840, 1.2, 0.04), (32.8, 1200, 850, 1.25, 0.04),
           # "eu olho pro chão": a câmera desce para os pés
           (33.0, 1420, 960, 1.5, 0.05), (34.6, 1460, 960, 1.55, 0.03),
           # a sombra do Davi (pra trás)
           (34.7, 1530, 972, 2.0, 0.05), (37.3, 1520, 972, 2.05, 0.03),
           # a da Marta
           (37.4, 1280, 972, 2.0, 0.05), (39.6, 1270, 972, 2.05, 0.03),
           # a dos 37 alunos: travelling baixo pela fila
           (39.7, 460, 915, 1.7, 0.04), (43.0, 980, 915, 1.7, 0.04),
           # A MINHA CAI PRA FRENTE: os pés do Léo e a sombra vindo para a câmera
           (43.1, 1560, 890, 1.6, 0.04), (45.2, 1590, 900, 1.66, 0.03),
           (45.4, 1770, 860, 3.3, 0.1), (47.2, 1770, 860, 3.3, 0.08), (47.5, 1580, 880, 1.8, 0.06), (48.5, 1360, 840, 2.4, 0.08), (51.0, 1330, 800, 2.6, 0.08),
           (53.9, 1780, 770, 3.2, 0.1), (57.4, 1780, 770, 3.2, 0.08), (57.7, 1400, 980, 1.6, 0.06), (62.7, 1410, 980, 1.6, 0.06), (63.0, 1230, 590, 1.5, 0.05), (70.4, 1240, 590, 1.52, 0.05)],
    actors=[dict(desenho="tinta", niveis=[(0, 0.18), (70.4, 0.18)], d25=3.0),
            elenco(_f10 + [
        dict(spec=K.MARTA, x=1330, y=1078, keys=[(0, "stand")], mood="worried", moods=[(14.0, "worried"), (49.6, "scared")], prop="prancheta", esc=1.1, talk="L", sombra=SOMBRA_S,
             look=0.5, looks=[(49.6, 0.9)]),
        dict(spec=K.DAVI, x=1560, y=1030, keys=[(0, "stand"), (25.3, "laugh"), (28.0, "stand"), (47.2, "stand")], mood="worried", moods=[(25.3, "happy"), (28.2, "worried"), (46.5, "scared")],
             sombra=SOMBRA_S, anda=[(0, 1560, 1040), (47.4, 1560, 1040), (48.4, 1490, 1044)], look=0.4, flip=False),
        dict(spec=LEO_S, x=1770, y=1050, keys=[(0, "stand"), (27.5, "laugh"), (29.8, "stand")], mood="calm", moods=[(27.5, "happy"), (30.0, "worried"), (43.2, "scared"), (54.4, "terrified")],
             sombra=SOMBRA_L, sombra_alfa=0.92, talk="N", look=-0.4)], d25=prof(1020, C.CHAO_PATIO), alt=dict(h0=500), sombra_alfa=0.8, sombra_dil=0.05,
        anda=None, sombra_t=[(0, (1.0, 1.0), 0.72), (29.0, (1.0, 1.0), 0.8), (33.0, (1.0, 1.0), 0.88)]),
            dict(desenho="halo", x=1720, y=1240, r=260, cor=(255, 120, 60), niveis=[(43.0, 0.0), (43.3, 0.35), (45.3, 0.35), (45.5, 0.0)], d25=prof(1020, C.CHAO_PATIO)),
            cartao([(17.1, 25.6, "diario_preto", (560, 430), 0.8)])])


# ================================================================== desenhos de cena (lanterna, porta, dano, reflexo, poeira, cabo, fresta)
# ---------------------------------------------------------------- troca de cenário no meio da cena (bg_troca no 2.5D)
_frame25_orig = motor.frame25


def _bg_em(sh, t):
    nome = sh["bg"]
    for c, nm in sh.get("bg_troca", []):
        if t >= cue(sh, c):
            nome = nm
    return nome


def _frame25_troca(sh, t):
    nome = _bg_em(sh, t)
    return _frame25_orig(sh if nome == sh["bg"] else dict(sh, bg=nome), t)


motor.frame25 = _frame25_troca
_tela_para_plano_orig = _tela_para_plano


def _tela_para_plano(sh, t, d, X, Y):  # noqa: F811
    return _tela_para_plano_orig(sh if _bg_em(sh, t) == sh["bg"] else dict(sh, bg=_bg_em(sh, t)), t, d, X, Y)


# ---------------------------------------------------------------- lanterna / escuridão
def _ancora(sh, t, X, Y, d, dd=1.0):
    """ponto (X, Y) na profundidade d -> o ponto da camada de profundidade dd que cai no mesmo lugar da tela"""
    cfg = motor.C25[_bg_em(sh, t)]
    fundo = motor._c25_fundo(_bg_em(sh, t), 0)
    cam = motor._prende25(cfg, motor._cam25_at(sh, t), fundo.width)
    s_d, ax_d, ay_d = motor._map25(cam, d)
    s_1, ax_1, ay_1 = motor._map25(cam, dd)
    sx_, sy_ = (X - ax_d) * s_d, (Y - ay_d) * s_d
    return sx_ / s_1 + ax_1, sy_ / s_1 + ay_1


_grade_l = {}


def _malha(esc=6):
    if esc not in _grade_l:
        gx, gy = np.meshgrid(np.arange(0, motor.WW, esc, dtype=np.float32), np.arange(0, motor.WH, esc, dtype=np.float32))
        _grade_l[esc] = (gx, gy)
    return _grade_l[esc]


def d_lanterna(w, sh, a, t):
    """escuridão (base 0..1) com poças de luz: a["fontes"] = [dict(x, y, r, cor, k, path=[(deixa, x, y)], ry, de, some, tremor)]; a["niveis"] = degraus da base"""
    base = a.get("base", 0.6)
    for tc, v in a.get("niveis", []):
        if t >= cue(sh, tc):
            base = v
    esc = 6
    gx, gy = _malha(esc)
    L = np.zeros_like(gx)
    quente = np.zeros(gx.shape + (3,), np.float32)
    for f in a["fontes"]:
        if f.get("de") is not None and t < cue(sh, f["de"]):
            continue
        if f.get("some") is not None and t >= cue(sh, f["some"]):
            continue
        x, y = (f["x"], f["y"])
        if f.get("path"):
            x, y = motor._path_at(sh, f["path"], t)
        if f.get("d"):                                   # fonte presa a algo da parede (profundidade d): acompanha a paralaxe da câmera
            x, y = _ancora(sh, t, x, y, f["d"])
        k = f.get("k", 1.0) * (1 + f.get("tremor", 0.0) * math.sin(t * 23) * 0.5 + 0.05 * math.sin(t * 7.1))
        r = f["r"]
        g = np.exp(-(((gx - x) / r) ** 2 + ((gy - y) / f.get("ry", r)) ** 2)) * k
        L = np.maximum(L, g)
        quente += g[..., None] * np.array(f.get("cor", (255, 226, 160)), np.float32)
    alfa_d = np.clip(base * (1 - np.clip(L, 0, 1)), 0, 1)
    pw, ph = w.size
    if base > 0.01:
        d_img = Image.fromarray((alfa_d * 255).astype(np.uint8), "L").resize((pw, ph), Image.BILINEAR)
        dark = Image.new("RGBA", (pw, ph), tuple(a.get("cor", (4, 6, 14))) + (0,))
        dark.putalpha(d_img)
        w.alpha_composite(dark)
    lw = np.clip(L, 0, 1) * a.get("brilho", 0.22)
    if lw.max() > 0.01:
        col = np.clip(quente / np.maximum(L[..., None], 1e-3), 0, 255)
        arr = np.concatenate([col, (lw * 255)[..., None]], axis=-1).astype(np.uint8)
        w.alpha_composite(Image.fromarray(arr, "RGBA").resize((pw, ph), Image.BILINEAR))


DESENHOS["lanterna"] = d_lanterna


# ---------------------------------------------------------------- porta que abre de verdade
def _crop_bg(nome, box):
    key = ("cropbg", nome, tuple(box))
    if key not in _cache_el:
        _cache_el[key] = Image.open(os.path.join(motor.BG, nome + ".png")).convert("RGBA").crop(tuple(int(v) for v in box))
    return _cache_el[key]


def d_porta(w, sh, a, t):
    """a: box=(x0,y0,x1,y1) da folha no cenário, t0 (deixa), dur, bisagra "e"/"d", fundo (bg de onde sai a textura da folha),
    interior: "escuro" ou (bg, caixa) = o que se vê do outro lado; amax = ângulo final (graus)."""
    t0 = cue(sh, a["t0"])
    if t < t0:
        return
    x0, y0, x1, y1 = a["box"]
    u = ease((t - t0) / a.get("dur", 0.9))
    th = math.radians(a.get("amax", 78) * u)
    wd, hh = x1 - x0, y1 - y0
    inter = a.get("interior", "escuro")
    if inter == "escuro":
        arr = np.zeros((hh, wd, 4), np.uint8)
        gy_ = np.linspace(0, 1, hh)[:, None]
        arr[..., 0] = (10 + 14 * gy_).astype(np.uint8)
        arr[..., 1] = (12 + 14 * gy_).astype(np.uint8)
        arr[..., 2] = (24 + 22 * gy_).astype(np.uint8)
        arr[..., 3] = 255
        vao = Image.fromarray(arr, "RGBA")
        luzj = Image.new("RGBA", (wd, hh), (0, 0, 0, 0))
        ImageDraw.Draw(luzj).rectangle((wd * 0.55, hh * 0.18, wd * 0.9, hh * 0.5), fill=(60, 80, 140, 90))
        vao.alpha_composite(luzj.filter(ImageFilter.GaussianBlur(16)))
    elif inter == "sala":                               # sala de aula no escuro: janelas ao fundo com luar frio, carteiras em silhueta
        key_ = ("sala_vao", wd, hh)
        if key_ not in _cache_el:
            arr = np.zeros((hh, wd, 4), np.uint8)
            gy_ = np.linspace(0, 1, hh)[:, None]
            arr[..., 0] = (16 + 10 * gy_).astype(np.uint8)
            arr[..., 1] = (22 + 14 * gy_).astype(np.uint8)
            arr[..., 2] = (44 + 26 * gy_).astype(np.uint8)
            arr[..., 3] = 255
            vao = Image.fromarray(arr, "RGBA")
            lz = Image.new("RGBA", (wd, hh), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lz)
            dl.rectangle((wd * 0.12, hh * 0.16, wd * 0.88, hh * 0.46), fill=(120, 160, 230, 200))         # janela da sala, luar
            dl.rectangle((wd * 0.05, hh * 0.62, wd * 0.95, hh * 1.0), fill=(70, 96, 150, 110))            # luar no chão
            vao.alpha_composite(lz.filter(ImageFilter.GaussianBlur(10)))
            dv = ImageDraw.Draw(vao)
            dv.line((wd * 0.5, hh * 0.16, wd * 0.5, hh * 0.46), fill=(20, 26, 44, 255), width=4)
            dv.line((wd * 0.12, hh * 0.31, wd * 0.88, hh * 0.31), fill=(20, 26, 44, 255), width=4)
            for k in range(3):                                                                           # carteiras
                yy = hh * (0.66 + k * 0.1)
                dv.rectangle((wd * 0.08, yy, wd * 0.92, yy + hh * 0.025), fill=(14, 16, 26, 255))
                dv.line((wd * 0.15, yy, wd * 0.15, yy + hh * 0.07), fill=(14, 16, 26, 255), width=3)
                dv.line((wd * 0.85, yy, wd * 0.85, yy + hh * 0.07), fill=(14, 16, 26, 255), width=3)
            _cache_el[key_] = vao
        vao = _cache_el[key_]
    else:
        vao = _crop_bg(inter[0], inter[1]).resize((wd, hh), Image.LANCZOS)
    w.alpha_composite(vao, (x0, y0))
    wl = max(10, int(wd * math.cos(th)))
    f = 1 + a.get("cresce", 0.12) * math.sin(th)
    tex = _crop_bg(a.get("fundo", "deposito_fundo"), a["box"]).resize((wl, hh), Image.BILINEAR)
    esq = a.get("bisagra", "e") == "e"
    hx = x0 if esq else x1
    fxx = x0 + wl if esq else x1 - wl
    ext = (f - 1) * hh * 0.5
    pts = [(hx, y0), (fxx, y0 - ext), (fxx, y1 + ext * 0.3), (hx, y1)]
    leaf = Image.new("RGBA", (wd + 80, hh + 160), (0, 0, 0, 0))
    ox, oy = x0 - 40, y0 - 80
    lx = (x0 if esq else x1 - wl) - ox
    leaf.alpha_composite(tex.convert("RGBA"), (lx, 80))
    mk = Image.new("L", leaf.size, 0)
    ImageDraw.Draw(mk).polygon([(px - ox, py - oy) for px, py in pts], fill=255)
    leaf.putalpha(Image.fromarray(np.minimum(np.asarray(leaf.getchannel("A")), np.asarray(mk))))
    sd = leaf.getchannel("A").filter(ImageFilter.GaussianBlur(10))
    sombra = Image.new("RGBA", leaf.size, (0, 0, 0, 0))
    sombra.putalpha(sd.point(lambda v: int(v * 0.5 * u)))
    w.alpha_composite(sombra, (ox + (14 if esq else -14), oy))
    w.alpha_composite(leaf, (ox, oy))
    ImageDraw.Draw(w).line([pts[1], pts[2]], fill=(20, 14, 12, 255), width=4)


DESENHOS["porta"] = d_porta


# ---------------------------------------------------------------- porta rachando e dedos no vão
def d_dano(w, sh, a, t):
    """a: box da porta; cracks=(t0, t1) rachaduras crescendo; maos=(t0, t1) dedos arranhando pelo vão de baixo; bat=[deixas]: a folha inteira
    TREME (oscila e volta) e solta poeira/lascas a cada batida; pes=(t0, t1): luz do corredor sob a porta com os pés da turma"""
    x0, y0, x1, y1 = a["box"]
    sacode = _treme(sh, t, a.get("bat", []), a.get("amp", 11.0))
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0)) if abs(sacode) > 0.4 else w
    if lay is not w:                                              # a folha desloca: vão escuro de um lado e a textura da porta deslocada
        ImageDraw.Draw(w).rectangle((x0, y0, x1, y1), fill=(8, 8, 14, 235))
        tex = _crop_bg(a.get("fundo", "diretoria_fundo"), a["box"])
        lay.alpha_composite(tex, (x0, y0))
    d = ImageDraw.Draw(lay)
    c0, c1 = (cue(sh, v) for v in a["cracks"])
    p = min(1.0, max(0.0, (t - c0) / (c1 - c0)))
    rng = np.random.default_rng(a.get("seed", 4))
    for k in range(9):
        sx = x0 + 30 + rng.random() * (x1 - x0 - 60)
        sy = y0 + 60 + rng.random() * (y1 - y0 - 200)
        pts = [(sx, sy)]
        for j in range(7):
            sx += rng.uniform(-26, 26)
            sy += rng.uniform(10, 46)
            pts.append((sx, sy))
        n = int(len(pts) * min(1.0, p * 1.4 - k * 0.07 + 0.02))
        if n >= 2:
            d.line(pts[:n], fill=(22, 12, 8, 255), width=4, joint="curve")
            d.line([(px + 2, py) for px, py in pts[:n]], fill=(220, 170, 110, 150), width=1)
    pe0, pe1 = (cue(sh, v) for v in a.get("pes", (1e9, 1e9)))
    if pe0 <= t <= pe1:                                           # frestas de luz sob a porta e vultos de pés indo e vindo
        d.rectangle((x0 + 6, y1 - 9, x1 - 6, y1), fill=(150, 175, 190, 235))
        for k in range(5):
            fx = x0 + 40 + ((k * 71 + math.sin(t * 1.3 + k) * 30) % (x1 - x0 - 90))
            d.ellipse((fx - 20, y1 - 11, fx + 20, y1 + 1), fill=(12, 10, 18, 245))
    for tb in a.get("bat", []):                                   # poeira e lascas a cada batida
        u = t - cue(sh, tb)
        if 0 <= u < 0.6:
            rr = np.random.default_rng(int(cue(sh, tb) * 10))
            for j in range(14):
                px_ = x0 + rr.uniform(0.15, 0.85) * (x1 - x0)
                py_ = y0 + rr.uniform(0.25, 0.75) * (y1 - y0) - u * 40
                r_ = (5 + rr.random() * 10) * (1 + u * 2)
                d.ellipse((px_ - r_, py_ - r_, px_ + r_, py_ + r_), fill=(196, 176, 150, int(150 * (1 - u / 0.6))))
    m0, m1 = (cue(sh, v) for v in a["maos"])
    if m0 <= t <= m1:
        for k in range(a.get("n", 4)):
            fx = x0 + 40 + k * ((x1 - x0 - 80) / max(1, a.get("n", 4) - 1))
            vai = 0.5 + 0.5 * math.sin(t * 9 + k * 1.7)
            alt = 24 + 26 * vai
            for j in range(4):
                xx = fx + (j - 1.5) * 9
                d.rounded_rectangle((xx - 4, y1 - alt - (j % 2) * 5, xx + 4, y1 - 2), 4, fill=(120, 96, 80, 255), outline=(14, 10, 8, 255), width=2)
            d.ellipse((fx - 22, y1 - 12, fx + 22, y1 + 4), fill=(110, 88, 74, 255), outline=(14, 10, 8, 255), width=2)
    if lay is not w:
        w.alpha_composite(lay, (int(sacode), 0))


DESENHOS["dano"] = d_dano


# ---------------------------------------------------------------- reflexo na janela da diretoria (escala real: Léo e o Extra de corpo inteiro no vidro)
def _fantasma(im, k=0.42):
    """azulado e levemente lavado, como um reflexo em vidro escuro"""
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] = arr[..., :3] * (1 - k) * 1.12 + np.array((120, 165, 255), np.float32) * k
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def d_reflexo(w, sh, a, t):
    """a: caixa (janela), niveis = [(deixa, alpha)], extra=(de, some, feliz_a), olhos_fechados (deixa), mic (deixa), cx (x do Léo no vidro), h (altura do Léo)"""
    x0, y0, x1, y1 = a["caixa"]
    al = 0.0
    for tc, v in a["niveis"]:
        if t >= cue(sh, tc):
            al = v
    if al <= 0.01:
        return
    lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    cx = a.get("cx", 330)
    hh = a.get("h", 440)
    base_y = lay.height - 26
    ed, es, fe = a["extra"]
    ex_al = 1.0
    if cue(sh, ed) <= t < cue(sh, es):
        u = t - cue(sh, ed)
        mood = "happy" if t >= cue(sh, fe) else "grin"
        im, ax, ay = draw_actor(K.EXTRA, int(hh * a.get("ex_k", 0.9)), POSES["stand"], mood, "open", 0.0, False, None, False)
        im = _fantasma(im, 0.3)
        if ex_al < 0.99:
            im.putalpha(im.getchannel("A").point(lambda v: int(v * ex_al)))
        lay.alpha_composite(im, (int(cx + a.get("ex_dx", -78) - ax), int(base_y - ay - 8)))
    olhos = "closed" if t >= cue(sh, a["olhos_fechados"]) else "open"
    prop = "microfone" if t >= cue(sh, a["mic"]) else None
    pose = POSES["mic_frente"] if prop else POSES["stand"]
    mouth = bool(prop) and any(wd[3] == "T" and wd[0] <= t < wd[1] for wd in sh["words"]) and int(t * 10) % 2 == 0
    im, ax, ay = draw_actor(K.LEO_SEM, hh, pose, "terrified" if not prop else "determined", olhos, 0.0, mouth, prop, False)
    lay.alpha_composite(_fantasma(im, 0.3), (int(cx + 20 - ax), int(base_y - ay)))
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    sheen = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sheen).polygon([(0, 0), (lay.width * 0.28, 0), (lay.width * 0.06, lay.height), (0, lay.height)], fill=(200, 220, 255, 26))
    lay.alpha_composite(sheen)
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
    w.alpha_composite(lay, (x0, y0))


DESENHOS["reflexo"] = d_reflexo


# ---------------------------------------------------------------- poeira de luz (cópias se desfazendo)
def d_poeira(w, sh, a, t):  # noqa: F811
    """a["pontos"] = [(x, y, deixa)]; cada um solta partículas de luz que sobem e somem em ~1,6 s"""
    d = ImageDraw.Draw(w)
    esc = a.get("esc", 1.0)
    for k, (x, y, tc) in enumerate(a["pontos"]):
        u = (t - cue(sh, tc)) / 1.6
        if not 0 <= u <= 1:
            continue
        rng = np.random.default_rng(k + 7)
        for j in range(26):
            px = x + rng.uniform(-30, 30) * esc + math.sin(t * 3 + j) * 6 * esc
            py = y - rng.uniform(0, 140) * esc * u - rng.uniform(0, 30) * esc
            r = (2 + rng.random() * 3.5) * esc * (1 - u * 0.5)
            al = int(255 * (1 - u) ** 1.2)
            d.ellipse((px - r * 2.2, py - r * 2.2, px + r * 2.2, py + r * 2.2), fill=(255, 214, 140, al // 6))
            d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 246, 214, al))


DESENHOS["poeira"] = d_poeira


# ---------------------------------------------------------------- cabo de vassoura travando a porta do depósito
def d_cabo(w, sh, a, t):
    """a: topo (preso no trinco), pe (no chão), tremer=[(t0, t1, amp)], cai=deixa (o cabo cai no chão)"""
    (tx, ty), (bx, by) = a["topo"], a["pe"]
    jx = 0.0
    for t0, t1, amp in a.get("tremer", []):
        if cue(sh, t0) <= t < cue(sh, t1):
            jx = math.sin(t * 52) * amp
    d = ImageDraw.Draw(w)
    if a.get("poe") is not None:                                   # o cabo é encaixado: deitado no chão até p0, depois sobe e trava no trinco
        p0_, p1_ = (cue(sh, v) for v in a["poe"])
        u_ = ease((t - p0_) / max(0.1, p1_ - p0_))
        tx, ty = (bx + 170) + (tx - (bx + 170)) * u_, (by + 6) + (ty - (by + 6)) * u_
    if a.get("cai") is not None and t >= cue(sh, a["cai"]):
        u = ease((t - cue(sh, a["cai"])) / 0.35)
        tx2, ty2 = bx + 150, by + 8
        tx, ty = tx + (tx2 - tx) * u, ty + (ty2 - ty) * u
        by = by + 6 * u
        jx = 0
    p0, p1 = (tx + jx, ty), (bx, by)
    d.line([p0, p1], fill=(18, 12, 10, 255), width=18)
    d.line([p0, p1], fill=(176, 132, 84, 255), width=11)
    d.line([(p0[0] - 3, p0[1]), (p1[0] - 3, p1[1])], fill=(222, 184, 130, 255), width=3)
    d.polygon([(bx - 34, by + 4), (bx + 34, by + 4), (bx + 24, by - 40), (bx - 24, by - 40)], fill=(150, 110, 50, 255), outline=(18, 12, 10, 255))
    for q in range(-3, 4):
        d.line((bx + q * 9, by + 2, bx + q * 6, by - 36), fill=(96, 70, 30, 255), width=2)


DESENHOS["cabo"] = d_cabo


# ---------------------------------------------------------------- o pátio visto pelo visor do depósito e os pés debaixo da porta
def d_fresta(w, sh, a, t):  # noqa: F811
    """visor: silhuetas passando (a["passam"]) e o Davi cópia (a["davi"]=(deixa_entra, deixa_chega)); a["pes"] = [(deixa, n)] pés sob a porta"""
    vx0, vy0, vx1, vy1 = C.DEP_VISOR
    lay = _crop_bg("deposito_fundo", C.DEP_VISOR).copy()
    wv, hv = lay.size
    figs = []
    for k, (x0_, tc, vel) in enumerate(a.get("passam", [])):
        if t >= cue(sh, tc):
            x = (x0_ + vel * (t - cue(sh, tc))) % (wv + 120) - 60
            figs.append((x, 0.78 - (k % 2) * 0.06, K.ALUNOS[(k * 3) % len(K.ALUNOS)], k))
    for x, esc, sp, k in sorted(figs, key=lambda f: f[1]):
        im, ax, ay = draw_actor(sp, int(110 * esc / 0.78), POSES["cab_lado"], "calm", "open", 0.0, False, None, False)
        arr = np.asarray(im, np.float32).copy()
        arr[..., :3] *= 0.38
        im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        lay.alpha_composite(im, (int(x - ax), int(hv - 30 - ay + (1 - esc) * 40)))
    if a.get("davi"):
        te, tg = (cue(sh, v) for v in a["davi"])
        if t >= te:
            u = ease((t - te) / max(0.1, tg - te))
            x = -40 + (wv * 0.5 + 40) * u
            im, ax, ay = draw_actor(K.DAVI, 150, POSES["stand" if u < 1 else "parado"], "grin", "open", 0.0, False, None, False)
            arr = np.asarray(im, np.float32).copy()
            arr[..., :3] *= 0.55
            im = Image.fromarray(arr.astype(np.uint8), "RGBA")
            lay.alpha_composite(im, (int(x - ax), int(hv - 26 - ay)))
    d = ImageDraw.Draw(lay)
    for xx in range(26, wv, 34):
        d.line((xx, 0, xx, hv), fill=(14, 16, 20, 255), width=5)
    w.alpha_composite(lay, (vx0, vy0))
    px0, py0, px1, py1 = C.DEP_PORTA
    n = 0
    for tc, nn in a.get("pes", []):
        if t >= cue(sh, tc):
            n = nn
    dd = ImageDraw.Draw(w)
    for k in range(n):
        xx = px0 + 30 + k * ((px1 - px0 - 60) / max(1, max(5, n) - 1))
        dd.rounded_rectangle((xx - 18, py1 - 15, xx + 18, py1 + 1), 4, fill=(16, 12, 20, 255))


DESENHOS["fresta"] = d_fresta


# ---------------------------------------------------------------- alto-falante de corneta (preso no pilar do portão), com ondas sonoras
def d_corneta(w, sh, a, t):
    """a: fx, fy = ponto do pilar (no fundo, px do cenário); df = profundidade do fundo (1.7); ativo=[(t0, t1)]; esc"""
    px, py = _ancora(sh, t, a["fx"], a["fy"], a.get("df", 1.7), 1.0)
    E = a.get("esc", 1.0) * a.get("df", 1.7)
    on = 0.0
    for t0, t1 in a.get("ativo", []):
        if cue(sh, t0) <= t < cue(sh, t1):
            on = 1.0
    vib = math.sin(t * 58) * 2.2 * E * on
    big = Image.new("RGBA", (int(520 * E), int(380 * E)), (0, 0, 0, 0))
    k = 2
    sup = Image.new("RGBA", (big.width * k, big.height * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(sup)
    ox, oy = 40 * E, big.height / 2
    P_ = lambda x, y: ((ox + x * E) * k, (oy + y * E) * k)
    d.rectangle([P_(-26, -56), P_(10, 56)], fill=(74, 72, 70, 255), outline=LINE_ + (255,), width=4 * k)           # chapa presa no pilar
    for yy in (-40, 40):
        d.ellipse([P_(-16, yy - 5), P_(-6, yy + 5)], fill=(170, 160, 140, 255))
    d.line([P_(8, 0), P_(60, 0)], fill=(40, 40, 44, 255), width=int(18 * E * k))                                  # braço de ferro
    d.polygon([P_(58 + vib / E, -16), P_(230 + vib / E, -78), P_(230 + vib / E, 78), P_(58 + vib / E, 16)], fill=(150, 154, 162, 255))
    for q in range(5):                                                                                          # bandas de metal
        x0 = 70 + q * 34
        hh = 17 + (x0 - 58) * 0.355
        d.polygon([P_(x0 + vib / E, -hh), P_(x0 + 16 + vib / E, -hh - 5.5), P_(x0 + 16 + vib / E, hh + 5.5), P_(x0 + vib / E, hh)],
                  fill=(206, 210, 218, 255) if q % 2 == 0 else (110, 114, 124, 255))
    d.line([P_(58 + vib / E, -16), P_(230 + vib / E, -78), P_(230 + vib / E, 78), P_(58 + vib / E, 16), P_(58 + vib / E, -16)], fill=LINE_ + (255,), width=5 * k, joint="curve")
    d.ellipse([P_(204 + vib / E, -82), P_(262 + vib / E, 82)], fill=(30, 30, 34, 255), outline=(200, 204, 212, 255), width=7 * k)    # a boca da corneta
    d.ellipse([P_(220 + vib / E, -58), P_(252 + vib / E, 58)], fill=(12, 12, 16, 255), outline=(70, 72, 80, 255), width=3 * k)
    d.arc([P_(206 + vib / E, -76), P_(256 + vib / E, 76)], 250, 300, fill=(255, 255, 255, 220), width=4 * k)
    im = sup.resize(big.size, Image.LANCZOS)
    w.alpha_composite(im, (int(px - ox), int(py - oy)))
    if on:
        mx, my = px + (240 * E) + vib, py
        for q in range(4):                                                                                      # ondas saindo da boca
            u = ((t * 1.6 + q * 0.25) % 1.0)
            r = (40 + u * 320) * E
            al = int(210 * (1 - u) ** 1.3)
            lay = Image.new("RGBA", (int(r * 2 + 20), int(r * 2 + 20)), (0, 0, 0, 0))
            ImageDraw.Draw(lay).arc((10, 10, r * 2 + 10, r * 2 + 10), -48, 48, fill=(255, 246, 210, al), width=max(3, int(7 * E)))
            w.alpha_composite(lay, (int(mx - r - 10), int(my - r - 10)))
        g = glow_sprite(int(150 * E), (255, 230, 170))
        w.alpha_composite(g, (int(mx - g.width / 2 + 30 * E), int(my - g.height / 2)))


LINE_ = (22, 16, 14)
DESENHOS["corneta"] = d_corneta


# ---------------------------------------------------------------- feixe de luz (lanterna/celular): cone aditivo com poeira
def d_cone(w, sh, a, t):
    """a: origem (x, y) ou path=[(deixa, x, y)] no plano; ang (graus, 0 = pra direita, 90 = pra baixo), comp, abre (graus), cor, k"""
    ox, oy = (a.get("x", 0), a.get("y", 0))
    if a.get("path"):
        ox, oy = motor._path_at(sh, a["path"], t)
    ang = a.get("ang", 0)
    if a.get("ang_t"):
        ang = motor._path_at(sh, [(c, v, 0) for c, v in a["ang_t"]], t)[0]
    comp, abre = a.get("comp", 700), math.radians(a.get("abre", 24))
    tr = a.get("tremor", 0.0)
    ang += math.sin(t * 17) * tr * 2
    r0 = math.radians(ang)
    pad = 120
    pts = [(ox, oy), (ox + math.cos(r0 - abre) * comp, oy + math.sin(r0 - abre) * comp), (ox + math.cos(r0 + abre) * comp, oy + math.sin(r0 + abre) * comp)]
    x0, y0 = min(p_[0] for p_ in pts) - pad, min(p_[1] for p_ in pts) - pad
    x1, y1 = max(p_[0] for p_ in pts) + pad, max(p_[1] for p_ in pts) + pad
    wd, ht = int(x1 - x0), int(y1 - y0)
    sc = 0.5
    m = Image.new("L", (max(2, int(wd * sc)), max(2, int(ht * sc))), 0)
    ImageDraw.Draw(m).polygon([((px - x0) * sc, (py - y0) * sc) for px, py in pts], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(14 * sc * 1.2))
    # o brilho cai ao longo do feixe: gradiente radial a partir da origem
    gy_, gx_ = np.mgrid[0:m.height, 0:m.width].astype(np.float32)
    dist = np.hypot(gx_ / sc + x0 - ox, gy_ / sc + y0 - oy) / comp
    fall = np.clip(1 - dist, 0, 1) ** 0.8
    al = np.asarray(m, np.float32) / 255.0 * fall * a.get("k", 0.55) * (1 + 0.06 * math.sin(t * 9))
    cor = np.array(a.get("cor", (255, 244, 204)), np.uint8)
    arr = np.zeros(al.shape + (4,), np.uint8)
    arr[..., :3] = cor
    arr[..., 3] = (np.clip(al, 0, 1) * 255).astype(np.uint8)
    lay = Image.fromarray(arr, "RGBA").resize((wd, ht), Image.BILINEAR)
    w.alpha_composite(lay, (int(x0), int(y0)))
    g = glow_sprite(int(a.get("halo", 90)), a.get("cor", (255, 244, 204)))
    w.alpha_composite(g, (int(ox - g.width / 2), int(oy - g.height / 2)))


DESENHOS["cone"] = d_cone


# ---------------------------------------------------------------- lâmpada estourando: faíscas, cacos e clarão
def d_faisca(w, sh, a, t):
    """a: fx, fy (ponto no fundo, profundidade df), t0 (deixa)"""
    t0 = cue(sh, a["t0"])
    u = t - t0
    px, py = _ancora(sh, t, a["fx"], a["fy"], a.get("df", 1.7), 1.0)
    E = a.get("df", 1.7)
    if a.get("tubo"):                                           # a luminária de tubo: acesa e tremendo antes do estouro, apagada e quebrada depois
        dd_ = ImageDraw.Draw(w)
        ww, hh = 170 * E, 24 * E
        dd_.rounded_rectangle((px - ww / 2, py - hh / 2, px + ww / 2, py + hh / 2), int(8 * E), fill=(150, 154, 150, 255), outline=LINE_ + (255,), width=3)
        if u < 0:
            fl = 0.6 + 0.4 * (1 if (int(t * 18) % 3) else 0) if u > -1.4 else 1.0
            dd_.rounded_rectangle((px - ww / 2 + 10, py - hh / 2 + 6, px + ww / 2 - 10, py + hh / 2 - 6), int(6 * E), fill=(235, 250, 240, int(255 * fl)))
            g_ = glow_sprite(int(260 * E / 1.5), (210, 240, 225))
            gg_ = g_.copy()
            gg_.putalpha(g_.getchannel("A").point(lambda v, fl=fl: int(v * 0.6 * fl)))
            w.alpha_composite(gg_, (int(px - g_.width / 2), int(py - g_.height / 2 + 30 * E)))
        else:
            dd_.rounded_rectangle((px - ww / 2 + 10, py - hh / 2 + 6, px + ww / 2 - 10, py + hh / 2 - 6), int(6 * E), fill=(36, 40, 40, 255))
            dd_.line((px - 30 * E, py + hh / 2, px - 44 * E, py + hh / 2 + 34 * E), fill=(60, 64, 64, 255), width=3)        # fios pendurados
            dd_.line((px + 40 * E, py + hh / 2, px + 52 * E, py + hh / 2 + 26 * E), fill=(60, 64, 64, 255), width=3)
    if not 0 <= u <= 1.6:
        return
    rng = np.random.default_rng(11)
    d = ImageDraw.Draw(w)
    if u < 0.22:
        g = glow_sprite(int(380 * (0.5 + u * 3)), (255, 255, 240))
        w.alpha_composite(g, (int(px - g.width / 2), int(py - g.height / 2)))
    for j in range(80):
        ang = rng.uniform(0, math.tau)
        v = rng.uniform(200, 800) * E
        life = rng.uniform(0.5, 1.5)
        if u > life:
            continue
        x = px + math.cos(ang) * v * u
        y = py + math.sin(ang) * v * u + 520 * E * u * u
        x2 = px + math.cos(ang) * v * (u - 0.03)
        y2 = py + math.sin(ang) * v * (u - 0.03) + 520 * E * (u - 0.03) ** 2
        al = int(255 * (1 - u / life))
        if j % 3 == 0:                                                      # caco de vidro do tubo
            d.polygon([(x, y), (x + 9 * E, y + 3 * E), (x + 3 * E, y + 10 * E)], fill=(226, 240, 236, al))
        else:
            d.line((x2, y2, x, y), fill=(255, 220, 120, al), width=max(3, int(5.5 * E)))
            d.ellipse((x - 4 * E, y - 4 * E, x + 4 * E, y + 4 * E), fill=(255, 250, 220, al))


DESENHOS["faisca"] = d_faisca


# ---------------------------------------------------------------- clarão / bloom (luzes voltando)
def d_flash(w, sh, a, t):
    """a["picos"] = [(deixa, duração, intensidade 0..1)]; a["centro"] = (x, y) do plano onde o bloom nasce; cor"""
    k = 0.0
    for tc, dur, it in a["picos"]:
        u = (t - cue(sh, tc)) / dur
        if 0 <= u <= 1:
            k = max(k, it * (1 - u) ** 1.6 * min(1.0, u * 14 + 0.2))
    if k < 0.01:
        return
    cor = a.get("cor", (255, 246, 214))
    w.alpha_composite(Image.new("RGBA", w.size, cor + (int(255 * 0.55 * k),)))
    cx, cy = a.get("centro", (w.width / 2, w.height / 2))
    g = glow_sprite(int(a.get("raio", 900)), cor)
    gg = g.copy()
    gg.putalpha(g.getchannel("A").point(lambda v: int(v * min(1.0, k * 1.3))))
    w.alpha_composite(gg, (int(cx - g.width / 2), int(cy - g.height / 2)))


DESENHOS["flash"] = d_flash


# ---------------------------------------------------------------- camada PNG do plano com entrada/saída (cantina, mesa...)
def d_camada(w, sh, a, t):
    key = ("camada", a["png"])
    if key not in _cache_el:
        _cache_el[key] = Image.open(os.path.join(motor.BG, a["png"] + ".png")).convert("RGBA")
    w.alpha_composite(_cache_el[key])


DESENHOS["camada"] = d_camada


# ---------------------------------------------------------------- sombras projetadas na parede (silhueta escura inclinada)
def d_sombra_parede(w, sh, a, t):
    """a["itens"] = [dict(spec, pose, x (pés, px da camada), y (base), h, inclina (fração da altura que o topo desloca; + = direita), alfa, de, some)]"""
    for it in a["itens"]:
        if it.get("de") is not None and t < cue(sh, it["de"]):
            continue
        if it.get("some") is not None and t >= cue(sh, it["some"]):
            continue
        key = ("swall", it["spec"], it["h"], it["pose"])
        if key not in _cache_el:
            im, ax, ay = draw_actor(it["spec"], it["h"], POSES[it["pose"]], "calm", "open", 0.0, False, it.get("prop"), False)
            al = im.getchannel("A").point(lambda v: 255 if v > 120 else 0)
            ImageDraw.Draw(al).rectangle((0, int(ay) - 2, im.width, im.height), fill=0)
            _cache_el[key] = (al, ax, ay)
        al, ax, ay = _cache_el[key]
        inc = it["inclina"]
        coef = (1, inc, -inc * ay, 0, 1, 0)                         # topo (y menor) desloca em x
        out = al.transform(al.size, Image.AFFINE, (1, -inc, inc * ay, 0, 1, 0), Image.BILINEAR).filter(ImageFilter.GaussianBlur(it.get("borrao", 5)))
        lay = Image.new("RGBA", al.size, (2, 4, 10, 0))
        lay.putalpha(out.point(lambda v: int(v * it.get("alfa", 0.8))))
        bx, by = it["x"], it["y"]
        if it.get("plano"):                                         # x, y dados no plano dos bonecos (d=1): converte pra camada deste desenho
            bx, by = _ancora(sh, t, it["x"], it["y"], 1.0, a.get("d25", 1.0))
        w.alpha_composite(lay, (int(bx - ax), int(by - ay)))


DESENHOS["sombra_parede"] = d_sombra_parede


# ---------------------------------------------------------------- luz de fim de tarde (tinta laranja por cima da cena, some quando os postes apagam)
def d_tinta(w, sh, a, t):
    """a["niveis"] = [(deixa, alpha)] interpolados; tinta laranja do fim de tarde (forte no alto, leve embaixo); camada ENORME (d25 alto) para cobrir
    a tela inteira em qualquer zoom; some quando os postes apagam"""
    pts = [(cue(sh, c), v) for c, v in a["niveis"]]
    al = float(np.interp(t, [p_[0] for p_ in pts], [p_[1] for p_ in pts]))
    if al < 0.01:
        return
    key = ("tinta", w.size, a.get("cor", (255, 140, 60)))
    if key not in _cache_el:
        g = np.linspace(1.0, 0.45, w.size[1], dtype=np.float32)[:, None]
        arr = np.zeros((w.size[1], w.size[0], 4), np.uint8)
        arr[..., :3] = np.array(a.get("cor", (255, 140, 60)), np.uint8)
        arr[..., 3] = (np.repeat(g, w.size[0], axis=1) * 255).astype(np.uint8)
        _cache_el[key] = Image.fromarray(arr, "RGBA")
    lay = _cache_el[key].copy()
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
    w.alpha_composite(lay)


DESENHOS["tinta"] = d_tinta


# ---------------------------------------------------------------- sombras longas no chão, por cima da escuridão (a pista central da cena 6 e da 1)
def d_sombra_chao(w, sh, a, t):
    """a["piso"] = (x, y, rx, ry, cor, alfa, de): poça de luz no chão pra sombra aparecer; a["itens"] = [dict(spec, pose, x, y (pés), esc, sx, sy, alfa,
    de, some, cresce=(t0, t1), alt)]: a silhueta do boneco deitada no chão e esticada; cresce faz a sombra crescer de 0 até sx"""
    pz = a.get("piso")
    if pz and t >= cue(sh, pz[6]):
        x, y, rx, ry, cor, al, _ = pz
        gs = Image.new("RGBA", (int(rx * 2), int(ry * 2)), cor + (0,))
        gy, gx = np.mgrid[0:int(ry * 2), 0:int(rx * 2)].astype(np.float32)
        r = np.sqrt(((gx - rx) / rx) ** 2 + ((gy - ry) / ry) ** 2)
        gs.putalpha(Image.fromarray((np.clip(1 - r, 0, 1) ** 1.2 * 255 * al).astype(np.uint8)))
        w.alpha_composite(gs, (int(x - rx), int(y - ry)))
    for it in a["itens"]:
        if it.get("de") is not None and t < cue(sh, it["de"]):
            continue
        if it.get("some") is not None and t >= cue(sh, it["some"]):
            continue
        if it.get("faixa"):                                          # sombra estilizada: faixa afilada com a cabeça no fim (x0, y0) -> (x1, y1), larguras w0 -> w1
            x0_, y0_, x1_, y1_, w0_, w1_ = it["faixa"]
            u_ = 1.0
            if it.get("cresce"):
                c0, c1 = (cue(sh, v) for v in it["cresce"])
                u_ = round(min(1.0, max(0.0, (t - c0) / (c1 - c0))) * 12) / 12
            if u_ <= 0:
                continue
            xe, ye = x0_ + (x1_ - x0_) * u_, y0_ + (y1_ - y0_) * u_
            pad = 80
            bx0, by0 = int(min(x0_, xe)) - pad, int(min(y0_, ye)) - pad
            lay = Image.new("L", (int(abs(xe - x0_)) + 2 * pad, int(abs(ye - y0_)) + 2 * pad), 0)
            dd = ImageDraw.Draw(lay)
            ln = math.hypot(xe - x0_, ye - y0_) or 1
            nx, ny = -(ye - y0_) / ln, (xe - x0_) / ln
            P = lambda x, y: (x - bx0, y - by0)
            dd.polygon([P(x0_ + nx * w0_ / 2, y0_ + ny * w0_ / 2), P(xe + nx * w1_ / 2, ye + ny * w1_ / 2), P(xe - nx * w1_ / 2, ye - ny * w1_ / 2), P(x0_ - nx * w0_ / 2, y0_ - ny * w0_ / 2)], fill=255)
            dd.ellipse((P(xe, ye)[0] - w1_ * 1.1, P(xe, ye)[1] - w1_ * 0.7, P(xe, ye)[0] + w1_ * 1.1, P(xe, ye)[1] + w1_ * 0.7), fill=255)
            m_ = lay.filter(ImageFilter.GaussianBlur(it.get("borrao", 5)))
            sl = Image.new("RGBA", lay.size, (3, 5, 12, 0))
            sl.putalpha(m_.point(lambda v: int(v * it.get("alfa", 0.9))))
            w.alpha_composite(sl, (bx0, by0))
            continue
        h = int(round(it["h"] if it.get("h") else C.altura(it["y"], **a.get("alt", {})) * it.get("esc", 1.0), 0))
        key = ("sc", it["spec"], h, it.get("pose", "stand"))
        if key not in _cache_el:
            _cache_el[key] = draw_actor(it["spec"], h, POSES[it.get("pose", "stand")], "calm", "open", 0.0, False, None, False)
        im, ax, ay = _cache_el[key]
        if it.get("inclina") is not None:                          # sombra NA PAREDE: a silhueta em pé, inclinada (topo deslocado), crescendo da base
            inc = it["inclina"]
            if it.get("cresce"):
                c0, c1 = (cue(sh, v) for v in it["cresce"])
                inc = inc * round(min(1.0, max(0.0, (t - c0) / (c1 - c0))) * 12) / 12
            k2 = ("sw", id(im), round(inc, 2), it.get("alfa", 0.9), it.get("borrao", 4))
            if k2 not in _cache_el:
                pad = int(abs(inc) * ay) + 24
                al = im.getchannel("A").point(lambda v: 255 if v > 120 else 0)
                ImageDraw.Draw(al).rectangle((0, int(ay) - 2, im.width, im.height), fill=0)
                big = Image.new("L", (im.width + 2 * pad, im.height), 0)
                big.paste(al, (pad, 0))
                # entrada (x_in) = x_out + inc * (y_out - ay): o topo (y menor) vai para x_out = x_in + inc*(ay - y)  -> + = direita
                out = big.transform(big.size, Image.AFFINE, (1, inc, -inc * ay, 0, 1, 0), Image.BILINEAR).filter(ImageFilter.GaussianBlur(it.get("borrao", 4)))
                lay = Image.new("RGBA", big.size, (3, 5, 12, 0))
                lay.putalpha(out.point(lambda v: int(v * it.get("alfa", 0.9))))
                _cache_el[k2] = (lay, pad)
            lay, pad = _cache_el[k2]
            w.alpha_composite(lay, (int(it["x"] - ax - pad), int(it["y"] - ay)))
            continue
        sx = it["sx"]
        if it.get("cresce"):
            c0, c1 = (cue(sh, v) for v in it["cresce"])
            sx = sx * round(min(1.0, max(0.0, (t - c0) / (c1 - c0))) * 12) / 12
        if abs(sx) < 0.05:
            continue
        sd, padx = _sombra_el(None, im, ax, ay, h, round(sx, 2), it["sy"], it.get("alfa", 0.9))
        w.alpha_composite(sd, (int(it["x"] - ax - padx), int(it["y"] - ay)))


DESENHOS["sombra_chao"] = d_sombra_chao


# ---------------------------------------------------------------- halo de luz suave (poça de luz no pátio, luz que volta)
def d_halo(w, sh, a, t):
    """a: x, y, r, cor, niveis=[(deixa, alpha)]"""
    al = 0.0
    for tc, v in a["niveis"]:
        if t >= cue(sh, tc):
            al = v
    if al <= 0.01:
        return
    g = glow_sprite(int(a["r"]), a.get("cor", (255, 220, 160)))
    gg = g.copy()
    gg.putalpha(g.getchannel("A").point(lambda v: int(v * al)))
    w.alpha_composite(gg, (int(a["x"] - g.width / 2), int(a["y"] - g.height / 2)))


DESENHOS["halo"] = d_halo


# ---------------------------------------------------------------- acabamento do VISUAL: câmera dentro do plano e camadas de tela por último
def _normaliza():
    for k, sh in VISUAL.items():
        sh["cam25"] = [(c, min(max(cx, WW_ / (2 * z) + 26), WW_ - WW_ / (2 * z) - 26), min(max(cy, WH_ / (2 * z) + 20), WH_ - WH_ / (2 * z) - 20), z, p)
                       for (c, cx, cy, z, p) in sh["cam25"]]
        ac = sh["actors"]
        topo = ("pisca", "lanterna", "hud", "cartao")
        base = [a for a in ac if a.get("desenho") not in topo]
        for rank in topo:
            for a in ac:
                if a.get("desenho") == rank:
                    if not a.get("d_fixo"):
                        a["d25"] = 1.0
                    base.append(a)
        sh["actors"] = base


WW_, WH_ = motor.WW, motor.WH
_normaliza()
