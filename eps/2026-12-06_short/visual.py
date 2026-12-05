# -*- coding: utf-8 -*-
"""IMAGEM do episódio (agente animador). Short "O porteiro avisou: sua mãe subiu" (2026-12-06), formato vertical.

VISUAL = {cena: dict(bg=..., cam25=[(deixa, cx, cy, zoom, avanço), ...], foco=..., actors=[...], fx=..., tensao=...)}
  bg        cozinha (de frente pra parede do interfone; cenas 0 a 3) e corredor (visto da cozinha; cenas 4 a 6)
  cam25     câmera em px do plano dos bonecos (1296x2304); zoom 1 = plano inteiro; avanço = dolly (paralaxe). SEQ() faz cortes secos.
  actors    bonecos (cast.py), camadas (layer=...) e desenhos (desenho=...); d25 = profundidade (1.7 = a parede da cozinha, 1.8 = o fundo
            do corredor, 1.0 = o plano dos bonecos, 0.5 = inserto opaco que cobre o plano inteiro)
Desenhos (todos animados no próprio quadro, nada novo surge por cima na hora):
  micro        display verde do micro-ondas ("22:47", os dois pontos piscam)
  led          luzinha do interfone: vermelha piscando; fica verde fixa depois da deixa 'verde' (linha aberta)
  fone_pend    o fone branco do interfone pendurado no fio, balançando (amortecido + vibração)
  fresta       fresta de luz fria embaixo da porta do quarto da mãe, lá no fundo da cozinha (apaga e volta pelas deixas 'apaga')
  ins_zap      inserto opaco: close no WhatsApp (conversa "Mãe", áudio 0:09, o polegar aperta o play, ondas correndo)
  porta        a porta do quarto da mãe no corredor (parte "fundo" = o quarto aceso e a luz no chão; parte "folha" = a folha da porta),
               abre pelas deixas, sombra de dois pés na faixa de luz, a luz pulsa em cada pedaço da voz
  mae          a "mãe" (rig com camisola): só aparece a faixa de baixo (pés e barra da camisola) até a deixa; a revelação inteira
               (pele cinza-esverdeada, cabeça inclinada) vem no último segundo da cena 6
  zap_chao     o celular caído no chão com a tela acesa ("Mãe está digitando..." e o áudio novo 0:09 às 22:49)
TITULO: não há cartão de título neste episódio (o gancho abre direto no perigo); o campo existe só por compatibilidade.
LUZ_BG: luz da cena nos bonecos, por cenário.
"""
import math
import re

import numpy as np

from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO...)
from motor import _fx, _fy, font, WW, WH
from rig import POSES, draw_actor

import cenas as C
from cast import BIA, EDVALDO, MAE_GRIS

TITULO = dict(linhas=("", "SUA MÃE SUBIU", ""), fundo="cozinha25_fundo")

LUZ_BG = dict(cozinha=((0.96, 0.98, 1.08), (0.70, 0.72, 0.92), -1, (150, 170, 255)),
              corredor=((1.04, 0.98, 0.98), (0.72, 0.72, 0.92), -1, (255, 190, 120)))

PELE_B = (214, 170, 136)
COLD = (190, 212, 255)


def _off(c, dt):
    """soma dt s a uma deixa (número | 'w:palavra[+-s]' | 'end[-s]' | 'pause[+-s]')"""
    if isinstance(c, (int, float)):
        return c + dt
    m = re.match(r"^(.*?)([+\-][\d.]+)?$", c)
    return f"{m.group(1)}{float(m.group(2) or 0) + dt:+.2f}"


def SEQ(*segs):
    """câmera em planos: cada plano = (deixa do fim, câmera no começo, câmera no fim); o corte é seco (0,01 s)"""
    ks, ini = [], 0
    for fim, A, B in segs:
        ks += [(ini, *A), (fim, *B)]
        ini = _off(fim, 0.01)
    return ks


def _interp(sh, ks, t):
    """[(deixa, valor)] linear"""
    pts = [(cue(sh, c), v) for c, v in ks]
    if t <= pts[0][0]:
        return pts[0][1]
    for (ta, va), (tb, vb) in zip(pts, pts[1:]):
        if t <= tb:
            return va + (vb - va) * (t - ta) / max(tb - ta, 1e-6)
    return pts[-1][1]


def _glow(w, cx, cy, r, cor, alpha):
    """brilho suave (bolinha desfocada) colado em w"""
    m = int(r * 3)
    lay = Image.new("RGBA", (2 * m, 2 * m), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((m - r, m - r, m + r, m + r), fill=cor + (int(min(255, alpha)),))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r * 0.6)), (int(cx - m), int(cy - m)))


# ================================================================== micro-ondas, LED do interfone, fone pendurado, fresta
def d_micro(w, sh, a, t):
    """display verde do micro-ondas: '22:47' com os dois pontos piscando; o relógio anda de leve (brilho respira)"""
    x0, y0, x1, y1 = C.CZ_DISPLAY
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    br = 0.85 + 0.15 * math.sin(t * 2.1)
    _glow(w, cx, cy, 34, (60, 255, 120), 70 * br)
    txt = a.get("hora", "22:47")
    if int(t * 1.0) % 2 == 1:
        txt = txt.replace(":", " ")
    f = font("Bold", 34)
    lay = Image.new("RGBA", (x1 - x0 + 40, y1 - y0 + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((lay.width / 2, lay.height / 2), txt, font=f, fill=(120, 255, 160, int(255 * br)), anchor="mm")
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)), (x0 - 20, y0 - 20))
    d2 = ImageDraw.Draw(w)
    d2.text((cx, cy), txt, font=f, fill=(200, 255, 220, 255), anchor="mm")


def d_led(w, sh, a, t):
    """luzinha do interfone: vermelha piscando; verde fixa (linha aberta) depois da deixa 'verde'"""
    x, y = C.CZ_LED
    verde = a.get("verde") is not None and t >= cue(sh, a["verde"])
    if verde:
        k = 0.7 + 0.3 * ease((t - cue(sh, a["verde"])) / 0.15)
        cor, cs = (70, 255, 120), (170, 255, 190)
    else:
        k = 1.0 if (t % 0.9) < 0.55 else 0.12
        cor, cs = (255, 40, 40), (255, 150, 140)
    _glow(w, x, y, 44, cor, 150 * k)
    d = ImageDraw.Draw(w)
    d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=tuple(int(c * (0.35 + 0.65 * k)) for c in cor) + (255,), outline=(20, 16, 14, 255), width=2)
    d.ellipse((x - 4, y - 5, x + 1, y), fill=cs + (int(220 * k),))


def d_fone_pend(w, sh, a, t):
    """o fone branco do interfone pendurado no fio (preso embaixo da base), balançando: oscilação amortecida + vibração"""
    t0 = cue(sh, a["de"]) if a.get("de") is not None else 0.0
    dt = max(0.0, t - t0)
    th = a.get("amp", 24) * math.exp(-dt * 0.5) * math.sin(dt * 5.4) + a.get("idle", 3.0) * math.sin(t * 3.3) + 0.8 * math.sin(t * 17)
    ix0, iy0, ix1, iy1 = C.CZ_INTER
    ax, ay = (ix0 + ix1) / 2, iy1 - 8
    L = 120
    s, c = math.sin(math.radians(th)), math.cos(math.radians(th))
    tip = (ax + s * L, ay + c * L)
    lay = Image.new("RGBA", (520, 560), (0, 0, 0, 0))
    ox, oy = ax - 260, ay - 20
    d = ImageDraw.Draw(lay)
    # fio enrolado
    pts = []
    n = 46
    for k in range(n + 1):
        u = k / n
        px, py = ax + s * L * u, ay + c * L * u
        off = math.sin(u * 34) * 7 * (0.4 + u)
        pts.append((px + c * off - ox, py - s * off - oy))
    d.line(pts, fill=(24, 22, 24, 255), width=7, joint="curve")
    d.line(pts, fill=(70, 66, 70, 255), width=3, joint="curve")
    # fone
    ln = 230
    dx, dy = s, c
    cx0, cy0 = tip
    ex, ey = cx0 + dx * ln, cy0 + dy * ln
    nx, ny = -dy, dx
    corpo = [(cx0 + nx * 17, cy0 + ny * 17), (ex + nx * 17, ey + ny * 17), (ex - nx * 17, ey - ny * 17), (cx0 - nx * 17, cy0 - ny * 17)]
    d.line((cx0 - ox, cy0 - oy, ex - ox, ey - oy), fill=(24, 22, 24, 255), width=44)
    d.line((cx0 - ox, cy0 - oy, ex - ox, ey - oy), fill=(236, 234, 228, 255), width=36)
    d.line(((cx0 + nx * 9) - ox, (cy0 + ny * 9) - oy, (ex + nx * 9) - ox, (ey + ny * 9) - oy), fill=(250, 250, 248, 255), width=6)
    for bx, by in ((cx0 + dx * 14, cy0 + dy * 14), (ex - dx * 14, ey - dy * 14)):            # bojos do fone (ouvido e microfone)
        d.ellipse((bx - 30 - ox, by - 30 - oy, bx + 30 - ox, by + 30 - oy), fill=(226, 224, 218, 255), outline=(24, 22, 24, 255), width=4)
        for q in range(5):
            d.ellipse((bx - 14 + (q % 3) * 12 - ox - 2, by - 8 + (q // 3) * 14 - oy, bx - 8 + (q % 3) * 12 - ox, by - 2 + (q // 3) * 14 - oy), fill=(110, 108, 104, 255))
    w.alpha_composite(lay, (int(ox), int(oy)))


def d_fresta(w, sh, a, t):
    """fresta de luz fria embaixo da porta do quarto da mãe (lá no fundo da cozinha); apaga e volta nos intervalos de 'apaga'"""
    px0, py0, px1, py1 = C.CZ_PORTA
    k = 1.0
    for c0, c1 in a.get("apaga", []):
        t0, t1 = cue(sh, c0), cue(sh, c1)
        k = min(k, 1 - ease((t - t0) / 0.06) * (1 - ease((t - t1) / 0.06)))
    k *= 0.88 + 0.12 * math.sin(t * 9.0) * math.sin(t * 2.3)                      # lâmpada fria vibrando de leve
    if k < 0.02:
        return
    _glow(w, (px0 + px1) / 2, py1 + 14, 52, COLD, 130 * k)
    lay = Image.new("RGBA", (200, 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(100 - 36, 10), (100 + 36, 10), (100 + 70, 80), (100 - 70, 80)], fill=COLD + (int(70 * k),))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(7)), (int((px0 + px1) / 2 - 100), py1 + 2))
    d2 = ImageDraw.Draw(w)
    d2.rectangle((px0 + 2, py1 - 5, px1 - 2, py1 + 1), fill=(235, 244, 255, int(255 * k)))


DESENHOS.update(micro=d_micro, led=d_led, fone_pend=d_fone_pend, fresta=d_fresta)


# ================================================================== WhatsApp (inserto e celular no chão)
_CT = {}


def _coracao(d, cx, cy, r, cor):
    d.ellipse((cx - r, cy - r * 0.9, cx, cy + r * 0.1), fill=cor)
    d.ellipse((cx, cy - r * 0.9, cx + r, cy + r * 0.1), fill=cor)
    d.polygon([(cx - r * 0.97, cy - r * 0.18), (cx + r * 0.97, cy - r * 0.18), (cx, cy + r * 1.05)], fill=cor)


def _onda(rng_seed, n=34):
    rng = np.random.default_rng(rng_seed)
    return 0.25 + 0.75 * rng.random(n) ** 1.4


def _bolha_audio(d, y, dur, hora, prog, tocando, t, lado_novo=False, seed=3):
    """bolha de áudio recebido. prog 0..1 = quanto já tocou (barras claras); devolve a posição do botão play"""
    x0, x1 = 26, 580
    d.rounded_rectangle((x0, y, x1, y + 140), 26, fill=(31, 44, 51))
    px, py = x0 + 62, y + 66
    d.ellipse((px - 32, py - 32, px + 32, py + 32), fill=(48, 66, 74))
    if tocando:
        d.rectangle((px - 11, py - 14, px - 3, py + 14), fill=(214, 220, 224))
        d.rectangle((px + 3, py - 14, px + 11, py + 14), fill=(214, 220, 224))
    else:
        d.polygon([(px - 9, py - 16), (px - 9, py + 16), (px + 17, py)], fill=(214, 220, 224))
    barras = _onda(seed)
    bx0, bw = x0 + 120, 8
    for i, a in enumerate(barras):
        viva = 1.0 + (0.22 * math.sin(t * 9 + i * 0.9) if tocando and i / len(barras) < prog + 0.12 else 0.0)
        h = 56 * a * viva
        cor = (130, 214, 255) if (i / len(barras) <= prog) else (116, 132, 140)
        xx = bx0 + i * 12
        d.rounded_rectangle((xx, py - 6 - h / 2, xx + bw, py - 6 + h / 2), 3, fill=cor)
    kx = bx0 + prog * len(barras) * 12
    if prog > 0.001 or tocando:
        d.ellipse((kx - 8, py - 14, kx + 8, py + 2), fill=(130, 214, 255))
    seg = int(prog * 9)
    d.text((x0 + 120, y + 112), f"0:0{min(9, seg)}" if (tocando or prog > 0) else f"0:{dur}", font=font("Regular", 22), fill=(150, 166, 172), anchor="lm")
    if lado_novo:
        d.ellipse((x0 + 188, y + 104, x0 + 202, y + 118), fill=(60, 210, 120))
    d.text((x1 - 18, y + 116), hora, font=font("Regular", 20), fill=(150, 166, 172), anchor="rm")
    return px, py


def _tela_zap(t, cfg):
    """tela do WhatsApp 620x1260 (conversa com a Mãe). cfg: audios=[dict(hora, prog, tocando, k, novo)], digitando=bool.
    Devolve (imagem RGBA, posição do play do último áudio)"""
    W_, H_ = 620, 1260
    im = Image.new("RGBA", (W_, H_), (11, 20, 26, 255))
    d = ImageDraw.Draw(im)
    for yy in range(190, 1130, 70):                                         # padrão discreto do fundo da conversa
        for xx in range(20 + (yy // 70 % 2) * 35, W_, 70):
            d.ellipse((xx, yy, xx + 6, yy + 6), fill=(16, 28, 34))
    d.rectangle((0, 0, W_, 60), fill=(17, 27, 33))
    d.text((34, 32), "22:47" if not cfg.get("hora_status") else cfg["hora_status"], font=font("Bold", 26), fill=(236, 240, 242), anchor="lm")
    d.rounded_rectangle((540, 22, 580, 42), 4, outline=(236, 240, 242), width=2)
    d.rectangle((544, 26, 568, 38), fill=(236, 240, 242))
    d.rectangle((0, 60, W_, 190), fill=(31, 44, 52))
    d.line((36, 126, 62, 100), fill=(236, 240, 242), width=5)
    d.line((36, 126, 62, 152), fill=(236, 240, 242), width=5)
    d.ellipse((84, 86, 160, 162), fill=(170, 150, 206))
    d.ellipse((108, 100, 136, 128), fill=(238, 214, 190))
    d.pieslice((98, 124, 146, 190), 180, 360, fill=(120, 96, 150))
    d.text((180, 108), "Mãe", font=font("Bold", 36), fill=(240, 244, 246), anchor="lm")
    nw = d.textlength("Mãe", font=font("Bold", 36))
    _coracao(d, 180 + nw + 34, 108, 17, (176, 110, 236))
    sub = "digitando..." if cfg.get("digitando") else "online"
    d.text((180, 152), sub, font=font("Regular", 24), fill=(70, 210, 140) if cfg.get("digitando") else (140, 160, 160), anchor="lm")
    d.ellipse((560, 100, 570, 110), fill=(236, 240, 242))
    d.ellipse((560, 120, 570, 130), fill=(236, 240, 242))
    d.ellipse((560, 140, 570, 150), fill=(236, 240, 242))
    # mensagens (de baixo pra cima)
    y = 1100
    play = (80, 1000)
    aud = list(cfg.get("audios", []))
    itens = []
    if cfg.get("digitando"):
        itens.append(("pontos", 84))
    for a_ in reversed(aud):
        itens.append(("audio", 140, a_))
    itens += [("txt_out", 84, "Tá bom, mãe! Beijo.", "22:32"), ("txt_in", 84, "Saindo do trabalho agora, filha.", "22:31")]
    for it in itens:
        if it[0] == "audio" and it[2].get("k", 1.0) < 0.02:
            continue
        hh = it[1]
        y -= hh + 18
        if it[0] == "pontos":
            d.rounded_rectangle((26, y, 160, y + hh), 26, fill=(31, 44, 51))
            for q in range(3):
                dd = 6 + 2 * math.sin(t * 7 - q * 0.9)
                d.ellipse((60 + q * 30 - dd, y + hh / 2 - dd, 60 + q * 30 + dd, y + hh / 2 + dd), fill=(150, 166, 172))
        elif it[0] == "audio":
            a_ = it[2]
            k = a_.get("k", 1.0)
            lay = Image.new("RGBA", (W_, 160), (0, 0, 0, 0))
            px, py = _bolha_audio(ImageDraw.Draw(lay), 10, a_.get("dur", 9), a_["hora"], a_.get("prog", 0.0), a_.get("tocando", False), t,
                                  a_.get("novo", False), a_.get("seed", 3))
            if k < 1.0:
                lay = lay.resize((int(W_ * (0.6 + 0.4 * k)), int(160 * (0.6 + 0.4 * k))), Image.BILINEAR)
                lay.putalpha(lay.getchannel("A").point(lambda v, k=k: int(v * k)))
            im.alpha_composite(lay, (0, int(y - 10)))
            play = (px, y - 10 + py)
        else:
            tw = d.textlength(it[2], font=font("Regular", 26))
            if it[0] == "txt_out":
                d.rounded_rectangle((W_ - 26 - tw - 140, y, W_ - 26, y + hh), 24, fill=(5, 96, 75))
                d.text((W_ - 26 - tw - 140 + 22, y + 30), it[2], font=font("Regular", 26), fill=(236, 244, 240), anchor="lm")
                d.text((W_ - 44, y + hh - 18), it[3], font=font("Regular", 18), fill=(150, 210, 190), anchor="rm")
            else:
                d.rounded_rectangle((26, y, 26 + tw + 140, y + hh), 24, fill=(31, 44, 51))
                d.text((48, y + 30), it[2], font=font("Regular", 26), fill=(236, 240, 242), anchor="lm")
                d.text((26 + tw + 124, y + hh - 18), it[3], font=font("Regular", 18), fill=(150, 166, 172), anchor="rm")
    d.rounded_rectangle((26, 1160, 520, 1236), 38, fill=(32, 44, 51))
    d.text((70, 1198), "Mensagem", font=font("Regular", 26), fill=(130, 146, 152), anchor="lm")
    d.ellipse((540, 1160, 604, 1224), fill=(0, 168, 132))
    d.rounded_rectangle((562, 1176, 582, 1204), 9, fill=(236, 244, 240))
    return im, play


def _bokeh():
    """fundo desfocado do inserto: escuro e quente, com bolinhas de luz (a cozinha fora de foco)"""
    if "bokeh" not in _CT:
        im = Image.new("RGBA", (WW, WH), (14, 14, 24, 255))
        d = ImageDraw.Draw(im)
        rng = np.random.default_rng(4)
        for _ in range(26):
            x, y, r = rng.uniform(0, WW), rng.uniform(0, WH), rng.uniform(40, 140)
            cor = [(70, 90, 190), (255, 190, 110), (80, 200, 140), (180, 70, 70)][int(rng.integers(0, 4))]
            d.ellipse((x - r, y - r, x + r, y + r), fill=cor + (int(rng.uniform(18, 46)),))
        im = im.filter(ImageFilter.GaussianBlur(40))
        v = np.asarray(im, np.float32)
        yy, xx = np.mgrid[0:WH, 0:WW].astype(np.float32)
        dist = np.sqrt(((xx - WW / 2) / (WW / 2)) ** 2 + ((yy - WH / 2) / (WH / 2)) ** 2)
        v[..., :3] *= (1 - 0.5 * np.clip(dist - 0.3, 0, 1) ** 1.3)[..., None]
        _CT["bokeh"] = Image.fromarray(np.clip(v, 0, 255).astype(np.uint8))
    return _CT["bokeh"]


def _dedo(d, p0, p1, w_):
    for cor, lw in (((36, 24, 20, 255), w_ + 8), (PELE_B + (255,), w_)):
        d.line((*p0, *p1), fill=cor, width=lw)
        for p in (p0, p1):
            d.ellipse((p[0] - lw / 2, p[1] - lw / 2, p[0] + lw / 2, p[1] + lw / 2), fill=cor)


def d_ins_zap(w, sh, a, t):
    """close no celular da Bia (WhatsApp, conversa com a Mãe): o último áudio 0:09 às 22:46; o polegar aperta o play, as ondas correm"""
    w.alpha_composite(_bokeh().convert("RGBA"))
    t_tap = cue(sh, a["tap"])
    dur_play = a.get("dur_play", 6.0)
    tocando = t >= t_tap
    prog = max(0.0, min(1.0, (t - t_tap) / dur_play)) if tocando else 0.0
    cfg = dict(audios=[dict(hora="22:46", prog=prog, tocando=tocando and prog < 1.0, novo=not tocando, dur=9)])
    tela, play = _tela_zap(t, cfg)
    cx, cy = 648 + math.sin(t * 1.3) * 4, 1070 + math.sin(t * 0.9) * 5
    bx0, by0, bx1, by1 = cx - 340, cy - 660, cx + 340, cy + 660
    lay = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # a mão: palma embaixo, quatro dedos na lateral direita
    d.ellipse((bx0 - 30, by1 - 330, bx0 + 330, by1 + 190), fill=(36, 24, 20, 255))
    d.ellipse((bx0 - 22, by1 - 322, bx0 + 322, by1 + 182), fill=PELE_B + (255,))
    for k in range(4):
        _dedo(d, (bx1 - 10, by0 + 560 + k * 120), (bx1 + 64, by0 + 566 + k * 120), 62)
    # corpo do celular
    d.rounded_rectangle((bx0 - 6, by0 - 6, bx1 + 6, by1 + 6), 78, fill=(60, 60, 72, 255))
    d.rounded_rectangle((bx0, by0, bx1, by1), 72, fill=(10, 10, 14, 255))
    lay.alpha_composite(tela, (int(bx0 + 30), int(by0 + 30)))
    d.rounded_rectangle((bx0 + 280, by0 + 8, bx1 - 280, by0 + 22), 7, fill=(30, 30, 36, 255))
    # brilho da tela no ar em volta
    w.alpha_composite(lay)
    _glow(w, cx, cy, 380, (150, 190, 220), 26)
    # o polegar vem da esquerda embaixo e aperta o play
    pxs, pys = bx0 + 30 + play[0], by0 + 30 + play[1]
    u = ease((t - (t_tap - 0.9)) / 0.7) * (1 - ease((t - (t_tap + 0.35)) / 0.6))
    d = ImageDraw.Draw(w)
    if u > 0.01:
        ponta = (pxs + 24 - (1 - u) * 160, pys + 30 + (1 - u) * 300)
        base = (bx0 + 60, by1 + 120)
        _dedo(d, base, ponta, 76)
        if t_tap <= t < t_tap + 0.35:
            rr = 20 + (t - t_tap) * 220
            d.ellipse((pxs - rr, pys - rr, pxs + rr, pys + rr), outline=(220, 240, 255, int(220 * (1 - (t - t_tap) / 0.35))), width=5)


# ---- celular no chão (cena 6)
def d_zap_chao(w, sh, a, t):
    """celular caído no chão, tela acesa: 'Mãe está digitando...' e o áudio novo 0:09 às 22:49 (pop + clarão)"""
    t0 = cue(sh, a.get("de", 0.0))
    dt = t - t0
    if dt < 0:
        return
    t_novo = cue(sh, a["novo"])
    kn = ease((t - t_novo) / 0.18)
    cfg = dict(digitando=t < t_novo, hora_status="22:49" if t >= t_novo else "22:48",
               audios=[dict(hora="22:46", prog=1.0, tocando=False, seed=3), dict(hora="22:49", prog=0.0, k=kn, novo=True, seed=7)])
    tela, _ = _tela_zap(t, cfg)
    big = Image.new("RGBA", (680, 1320), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle((0, 0, 679, 1319), 78, fill=(60, 60, 72, 255))
    d.rounded_rectangle((6, 6, 673, 1313), 72, fill=(10, 10, 14, 255))
    big.alpha_composite(tela, (30, 30))
    sc = a.get("esc", 0.5)
    big = big.resize((int(680 * sc), int(1320 * sc)), Image.LANCZOS)
    ang = a.get("ang", -18.0)
    big = big.rotate(ang, expand=True, resample=Image.BICUBIC)
    big = big.resize((big.width, int(big.height * 0.62)), Image.BILINEAR)           # deitado no chão (de cima, em perspectiva)
    x, y = a["pos"]
    # queda: cai de cima, quica uma vez e assenta
    if dt < 0.28:
        yo = -1500 * (1 - ease(dt / 0.28)) ** 2
    elif dt < 0.5:
        yo = -42 * math.sin((dt - 0.28) / 0.22 * math.pi)
    else:
        yo = 0.0
    rot = 0
    if dt < 0.5:
        rot = 14 * math.sin(dt * 18) * (1 - dt / 0.5)
    pulso = 0.8 + 0.2 * math.sin(t * 3)
    if yo == 0.0:
        _glow(w, x, y, 240, (150, 190, 230), 70 * pulso)
        sombra = Image.new("RGBA", (big.width + 80, big.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sombra).ellipse((30, 30, big.width + 50, big.height + 40), fill=(0, 0, 0, 120))
        w.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(16)), (int(x - sombra.width / 2 + 16), int(y - sombra.height / 2 + 22)))
    if rot:
        big = big.rotate(rot, expand=True, resample=Image.BICUBIC)
    w.alpha_composite(big, (int(x - big.width / 2), int(y + yo - big.height / 2)))
    if t >= t_novo and t - t_novo < 0.5:                                           # clarão do áudio novo
        _glow(w, x, y, 420, (200, 225, 255), 190 * (1 - (t - t_novo) / 0.5))


DESENHOS.update(ins_zap=d_ins_zap, zap_chao=d_zap_chao)


# ================================================================== a porta do quarto da mãe (corredor) e a "mãe"
def d_porta(w, sh, a, t):
    """a porta no fundo do corredor. parte 'fundo': o quarto aceso (frio) visto pela abertura, a luz no chão, sombra de dois pés;
    parte 'folha': a folha da porta (gira pela dobradiça da esquerda, abre pra dentro). abre=[(deixa, 0..1)]; pulsos=[deixas]"""
    x0, y0, x1, y1 = C.CO_PORTA
    f = _interp(sh, a["abre"], t) if a.get("abre") else 0.0
    th = math.radians(min(88.0, f * 110.0))
    wl = (x1 - x0) * math.cos(th)
    xa = x0 + wl
    pulso = 0.0
    for c in a.get("pulsos", []):
        tp = cue(sh, c)
        if t >= tp:
            pulso = max(pulso, math.exp(-(t - tp) * 7.0))
    lum = min(1.25, (0.15 + 1.1 * f ** 0.8) * (0.93 + 0.07 * math.sin(t * 11) * math.sin(t * 2.7)) + 0.3 * pulso) if f > 0.01 else 0.0
    if a.get("parte") == "fundo":
        if f <= 0.01:
            return
        gap0 = x1 - xa
        lay = Image.new("RGBA", (420, 540), (0, 0, 0, 0))
        ox, oy = x0 - 140, y0 - 30
        d = ImageDraw.Draw(lay)
        # o quarto aceso: parede fria com degradê (mais claro embaixo), sombra junto da folha
        for yy in range(y0, y1):
            u = (yy - y0) / (y1 - y0)
            cor = tuple(int(c * (0.28 + 0.72 * u ** 1.3) * min(1.0, lum)) for c in COLD)
            d.line((xa - ox, yy - oy, x1 - ox, yy - oy), fill=cor + (255,))
        d.rectangle((xa - ox, y0 - oy, xa - ox + max(2, gap0 * 0.18), y1 - oy), fill=(16, 18, 28, 120))
        w.alpha_composite(lay, (ox, oy))
        # luz que vaza pro chão e pro ar (cone)
        gap = x1 - xa
        spill = Image.new("RGBA", (460, 320), (0, 0, 0, 0))
        sx0, sy0 = x0 - 170, y1 - 6
        ds = ImageDraw.Draw(spill)
        ds.polygon([(xa - sx0, 2), (x1 - sx0, 2), (x1 + 30 + 140 * f - sx0, 250), (xa - 36 - 70 * f - sx0, 250)], fill=COLD + (int(215 * min(1, lum)),))
        w.alpha_composite(spill.filter(ImageFilter.GaussianBlur(6)), (int(sx0), int(sy0)))
        _glow(w, (xa + x1) / 2, y1 - 20, 60 + 40 * f, COLD, 160 * min(1, lum))
        # sombra de duas pernas paradas (a luz vem de dentro do quarto): duas faixas escuras compridas saindo da fresta pro chão
        if a.get("pes") is not None:
            kp = ease((t - cue(sh, a["pes"])) / 0.5)
            if kp > 0.01:
                cxp = (xa + x1) / 2
                sl = Image.new("RGBA", (200, 260), (0, 0, 0, 0))
                ds = ImageDraw.Draw(sl)
                for sg in (-1, 1):
                    cx0 = 100 + sg * min(14, gap * 0.3)
                    ds.polygon([(cx0 - 6, 0), (cx0 + 6, 0), (cx0 + sg * 8 + 14, 230), (cx0 + sg * 8 - 14, 230)], fill=(6, 8, 14, int(215 * kp)))
                    ds.ellipse((cx0 - 11, 0, cx0 + 11, 22), fill=(6, 8, 14, int(235 * kp)))
                w.alpha_composite(sl.filter(ImageFilter.GaussianBlur(2.2)), (int(cxp - 100), int(y1 + 2)))
        return
    # folha
    ang = math.sin(th)
    fx = xa
    htop = y0 + 0.05 * (y1 - y0) * ang
    hbot = y1 - 0.006 * (y1 - y0) * ang
    leaf = [(x0, y0), (fx, htop), (fx, hbot), (x0, y1)]
    d = ImageDraw.Draw(w)
    d.polygon(leaf, fill=(78, 54, 40, 255), outline=(14, 10, 10, 255))
    if wl > 14:
        for (u0, u1) in ((0.1, 0.42), (0.52, 0.9)):                                  # almofadas da folha
            yy0, yy1 = y0 + (y1 - y0) * u0, y0 + (y1 - y0) * u1
            xi0, xi1 = x0 + wl * 0.14, x0 + wl * 0.86
            d.rectangle((xi0, yy0, xi1, yy1), fill=(92, 64, 46, 255), outline=(40, 28, 22, 255))
        d.ellipse((fx - 14, (y0 + y1) / 2 - 6, fx - 4, (y0 + y1) / 2 + 4), fill=(200, 170, 80, 255))
    if f > 0.02:                                                                    # luz de dentro batendo na quina da folha
        d.line((fx, htop + 2, fx, hbot - 2), fill=COLD + (int(255 * min(1, lum)),), width=3)
    else:
        d.rectangle((x0, y1 - 3, x1, y1), fill=(8, 6, 8, 255))


def d_mae(w, sh, a, t):
    """a 'mãe': o rig de camisola. vis = [(deixa, fração)] -> só aparece a faixa de baixo (pés + barra da camisola) até a revelação.
    mov = [(deixa, x, y, h)] (passos pra frente)"""
    if a.get("de") is not None and t < cue(sh, a["de"]):
        return
    pts = [(cue(sh, c), x, y, h) for c, x, y, h in a["mov"]] if a.get("mov") else [(0, a["x"], a["y"], a["h"])]
    if t <= pts[0][0]:
        x, y, h = pts[0][1:]
    elif t >= pts[-1][0]:
        x, y, h = pts[-1][1:]
    else:
        for p, q in zip(pts, pts[1:]):
            if p[0] <= t <= q[0]:
                u = ease((t - p[0]) / (q[0] - p[0]))
                x, y, h = (p[i] + (q[i] - p[i]) * u for i in (1, 2, 3))
                break
    vis = _interp(sh, a["vis"], t)
    k = ease((t - cue(sh, a["de"])) / 0.6) if a.get("de") is not None else 1.0
    pose = dict(POSES["inclinada"])
    pose["tilt"] += 2.0 * math.sin(t * 0.8)
    pose["lean"] += 0.8 * math.sin(t * 0.5)
    img, ax, ay = draw_actor(MAE_GRIS, int(round(h)), pose, mood="grin", eyes="open", look=0.0, mouth_open=False)
    arr = np.asarray(img, np.float32).copy()
    arr[..., :3] *= np.array(a.get("tom", (0.80, 0.90, 1.0)), np.float32)
    up = (ay - np.arange(arr.shape[0], dtype=np.float32))[:, None]
    m = np.clip((vis * h - up) / (0.1 * h + 1e-6), 0, 1)
    arr[..., 3] *= m * k
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    w.alpha_composite(out, (int(x - ax), int(y - ay)))


DESENHOS.update(porta=d_porta, mae=d_mae)


# ================================================================== elenco em cena
BIA_X, BIA_Y, BIA_H = 470, C.CZ_CHAO, 1000


def BIA_(keys, **kw):
    """a Bia na cozinha (pés perto da câmera), moletom e meia, viva (respira, balança)"""
    base = dict(spec=BIA, x=_fx(BIA_X), y=_fy(BIA_Y), h=BIA_H, keys=keys, vivo=True, mood="worried")
    base.update(kw)
    return base


def COZ(led_verde=None, apaga=None, fone=None, **kw):
    """os desenhos que ficam na parede da cozinha (profundidade 1.7): micro-ondas, LED do interfone, fresta, fone pendurado"""
    base = [dict(desenho="micro", d25=1.7),
            dict(desenho="led", d25=1.7, verde=led_verde),
            dict(desenho="fresta", d25=1.7, apaga=apaga or [])]
    if fone is not None:
        base.append(dict(desenho="fone_pend", d25=1.7, **fone))
    return base


INS_C = (648, 1152)
CAM0 = (648, 1170, 1.0, 0.0)

VISUAL = {
    # 0 — GANCHO: a cozinha à noite, de frente pra parede do interfone. A Bia de costas, de corpo inteiro, com o fone na orelha (preso na
    # mão), os ombros subindo e descendo; o micro-ondas marca 22:47 lá em cima; a luzinha vermelha do interfone piscando; ao fundo o vão
    # do corredor com a porta do quarto da mãe e a fresta de luz fria embaixo dela. A câmera chega devagar.
    0: dict(bg="cozinha", tensao=0.3, foco=[(0, 0.0), ("end", 0.3)],
            cam25=[(0, 660, 1190, 1.0, 0.0), ("end", 620, 1210, 1.22, 0.1)],
            actors=COZ() + [BIA_([(0, "fone_costas")], x=_fx(BIA_X), costas=True, prop="fone", look=0.0, bob=[("N", 1.0)])]),
    # 1 — porteiro no fone; ela baixa o fone (fica pendurado no fio, balançando); close no celular: o áudio da mãe 0:09 às 22:46, o polegar
    # aperta o play e as ondas correm; volta pro plano de costas: a fresta do quarto da mãe apaga e volta a acender uma vez
    1: dict(bg="cozinha", tensao=0.45, foco=0.0,
            cam25=SEQ(("w:Minha+0.1", (560, 1250, 1.35, 0.08), (520, 1250, 1.45, 0.1)),
                      ("w:ninguém+0.12", INS_C + (1.0, 0.0), INS_C + (1.03, 0.0)),
                      ("end", (700, 1230, 1.22, 0.06), (800, 1230, 1.55, 0.14))),
            actors=COZ(apaga=[("w:não", "w:abre+0.1")], fone=dict(de="w:Minha-0.3", amp=26, idle=2.5))
                   + [BIA_([(0, "fone_costas")], costas=True, prop="fone", some="w:Minha-0.3"),
                      BIA_([(0, "fone_costas")], costas=True, prop="phone", de="w:Minha-0.3"),
                      dict(desenho="ins_zap", d25=0.5, de="w:Minha+0.1", some="w:ninguém+0.12", tap="w:Filha-0.3", dur_play=6.4)]),
    # 2 — ligação pra portaria (janelinha com o seu Edvaldo atrás do balcão); a Bia de frente, celular na orelha, imóvel; o fone do
    # interfone pendurado balançando sozinho; no "desde as nove" ele olha pro monitor e franze a testa, ela olha o fone
    2: dict(bg="cozinha", tensao=0.55, foco=0.0,
            cam25=[(0, 600, 1240, 1.12, 0.0), ("w:interfone", 640, 1230, 1.28, 0.06), ("w:chamei", 690, 1190, 1.5, 0.1),
                   ("end", 700, 1180, 1.5, 0.12)],
            pip=dict(bg="portaria_pip", t0="w:Alô-0.3", t1="end", crop=(640, 1100, 1000), rotulo="Seu Edvaldo", x=0.27, y=0.17,
                     actors=[dict(spec=EDVALDO, x=_fx(620), y=_fy(C.PO_CHAO), h=1000, keys=[(0, "fone")], prop="phone", talk_voice="E",
                                  mood="calm", moods=[("w:fora-0.2", "worried")], looks=[(0, 0.0), ("w:desde-0.3", 0.9)], vivo=True),
                             dict(layer="portaria_balcao")]),
            actors=COZ(fone=dict(de=0.0, amp=18, idle=5.0))
                   + [BIA_([(0, "fone")], costas=False, prop="phone", look=0.0, looks=[("w:interfone", 0.9)], mood="worried",
                           moods=[("w:chamei", "scared")], talk_voice="B")]),
    # 3 — close no interfone (o fio balançando, a luzinha vermelha) e o dolly até o alto-falante: a luz vira VERDE (linha aberta);
    # corte pra Bia de frente, assustada, olhando de canto de olho pro corredor
    3: dict(bg="cozinha", tensao=0.7, foco=[(0, 0.0), ("w:onde-0.15", 0.0), ("end", 0.5)],
            cam25=SEQ(("w:onde-0.16", (760, 1170, 2.6, 0.0), (760, 1120, 3.3, 0.0)),
                      ("end", (560, 1250, 1.5, 0.04), (600, 1240, 1.7, 0.08))),
            actors=COZ(led_verde="w:falou+0.15", fone=dict(de=0.0, amp=10, idle=6.0))
                   + [BIA_([(0, "stand")], costas=False, mood="scared", look=0.9, de="w:onde-0.15", noblink=True)]),
    # 4 — o corredor visto da cozinha: a porta do quarto da mãe entreabre (faixa de luz fria corta o chão); no silêncio, a sombra de
    # dois pés parados na faixa. O aparador com o abajur e o quadro de família ficam desfocados no primeiro plano; a Bia pequena, congelada
    4: dict(bg="corredor", tensao=0.8, foco=0.0,
            cam25=[(0, 740, 1200, 1.0, 0.0), ("w:acesa", 780, 1140, 1.2, 0.04), ("end", 800, 1110, 1.35, 0.05)],
            actors=[dict(desenho="porta", parte="fundo", d25=1.8, abre=[(0.2, 0.0), (1.9, 0.38)], pes="pause"),
                    dict(desenho="porta", parte="folha", d25=1.8, abre=[(0.2, 0.0), (1.9, 0.38)]),
                    ACT(BIA, _fx(1010), _fy(2060), 640, [(0, "phone")], prop="phone", look=-0.9, mood="scared", vivo=True, noblink=True)]),
    # 5 — a porta abre devagar, rangendo; na faixa de luz só os pés e a barra da camisola (o resto fica no escuro); a luz pulsa em cada
    # pedaço da voz fatiada. A Bia enorme em primeiro plano, de costas, congelada. Nada de rosto nem de boca.
    5: dict(bg="corredor", tensao=0.9, foco=0.0, fx=dict(shake=("w:abre", "w:ninguém+0.7")),
            cam25=[(0, 720, 1250, 1.0, 0.0), ("end", 690, 1130, 1.4, 0.13)],
            actors=[dict(desenho="porta", parte="fundo", d25=1.8, abre=[(0, 0.38), (1.0, 0.38), (2.0, 0.62), (4.5, 0.74)],
                         pulsos=["w:Filha", "w:Não", "w:abre", "w:pra", "w:ninguém"]),
                    dict(desenho="mae", d25=1.8, x=738, y=C.CO_PORTA[3] + 6, h=470, de=0.9, vis=[(0, 0.2)],
                         mov=[(0, 738, C.CO_PORTA[3] + 6, 470), ("w:pra", 738, C.CO_PORTA[3] + 6, 470), ("w:ninguém+0.6", 736, C.CO_PORTA[3] + 46, 520)]),
                    dict(desenho="porta", parte="folha", d25=1.8, abre=[(0, 0.38), (1.0, 0.38), (2.0, 0.62), (4.5, 0.74)]),
                    ACT(BIA, _fx(1100), _fy(2290), 1500, [(0, "stand")], costas=True, vivo=True, look=0.0, mood="scared")]),
    # 6 — o celular cai no chão, tela acesa ("Mãe está digitando..."); só os pés e a barra da camisola da mãe, a poucos centímetros dele.
    # CHAMADA no meio. No último segundo, chega o áudio novo 0:09 (22:49): corte, a câmera sobe e a mãe inteira aparece (pele
    # cinza-esverdeada, olheiras, cabeça inclinada, olhando pra câmera)
    6: dict(bg="corredor", tensao=1.0, foco=0.0, cta_short="w:Se", cta_txt=("VOCÊ", "ATENDE?"), cta_y=150, cta_x=0.4,
            cam25=SEQ(("end-1.26", (680, 1700, 1.85, 0.0), (680, 1720, 2.0, 0.04)),
                      ("end", (648, 1152, 1.0, 0.0), (648, 1135, 1.05, 0.0))),
            actors=[dict(desenho="porta", parte="fundo", d25=1.8, abre=[(0, 0.8)]),
                    dict(desenho="porta", parte="folha", d25=1.8, abre=[(0, 0.8)]),
                    dict(desenho="mae", d25=1.0, x=672, y=1850, h=1100, de=0.0,
                         vis=[(0, 0.16), ("end-1.27", 0.16), ("end-1.25", 1.3)],
                         mov=[(0, 690, 1810, 1060), ("w:Segue", 672, 1850, 1100)]),
                    dict(desenho="zap_chao", d25=1.0, pos=(640, 2000), esc=0.3, ang=-16.0, de=0.0, novo="end-1.25")]),
}
