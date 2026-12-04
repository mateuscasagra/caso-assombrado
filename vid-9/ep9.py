# -*- coding: utf-8 -*-
"""Caso Assombrado — "A Noite do Apagão" (história autoral, vídeo longo 16:9). Roteiro em roteiro_apagao.md.
Short VERTICAL 1080x1920, 30 fps, feito do zero. Animação em código (rig.py), cenários em código (bgs.py, mundo 1296x2304).
Voz: ElevenLabs (vozes brasileiras, modelo eleven_v4), com o tempo de cada palavra vindo da própria API (with-timestamps).
A chave fica em ../testes_voz/elevenlabs/.chave_elevenlabs(.txt) e nunca é impressa.

Uso: python ep7.py [--plan | --frames | --shot N]
"""
import asyncio
import base64
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import bgs
import bgs as B
from cast import EU, GABRIEL, GERSON

from rig import POSES, draw_actor, lerp_pose

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "testes_voz", "colab"))
from roteiro_de_md import PRE_ENFASE, RESPIRO, pedacos  # noqa: E402

BUILD = os.path.join(HERE, "build")
BG = os.path.join(HERE, "bg")
VOZ = os.path.join(HERE, "voz")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
WINF = "C:/Windows/Fonts/"
PILOTO = False
OUT = os.path.join(HERE, "caso_assombrado_noite_do_apagao" + ("_PILOTO" if PILOTO else "") + ".mp4")
os.makedirs(BUILD, exist_ok=True)

OW, OH, FPS = 1920, 1080, 30
WW, WH = 2304, 1296
SR = 48000
LEAD, TAIL, GAPSEG = 0.06, 0.25, 0.08
USAR_COLAB = False
VOZ_NIVEL = ""
USAR_EL = True
EL_MODELO = "eleven_v4"
# N = narração (Thomas, 3 anos depois), T = Thomas falando na cena, S = senhor Salomão
EL_VOZES = {"N": ("liAlPCvGDJ0qsfPupueo", dict(stability=0.5, similarity_boost=0.8, style=0.3)),     # Paulo Becker (narrador)
            "G": ("X3j2R63Qu4Gdv6dsU2hB", dict(stability=0.4, similarity_boost=0.8, style=0.5)),     # Moutella = Seu Gerson
            "M": ("fs3nd19KF2GO2hLTzkBm", dict(stability=0.4, similarity_boost=0.8, style=0.45)),    # Lucinda = a mãe (Márcia)
            "V": ("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.35, similarity_boost=0.8, style=0.5)),    # Weverton = você (17 anos)
            "S": ("xHUwLsLfyqiYOIVTzLRW", dict(stability=0.5, similarity_boost=0.8, style=0.3)),     # Marcos = professor Gabriel
            "R": ("MuKUXM4fZKfBOoaVaYap", dict(stability=0.4, similarity_boost=0.8, style=0.4)),     # Thiago = soldado Ribeiro
            "A": ("TOXnXBKJSHqTwwqoWW0D", dict(stability=0.6, similarity_boost=0.8, style=0.2)),     # Christine = atendente da PM
            "J": ("l5wTjEH1vxiX3OmxRV3i", dict(stability=0.7, similarity_boost=0.8, style=0.2)),     # Tatiana = jornal
            "X": ("h96v1HCJtcisNNeagp0R", dict(stability=0.3, similarity_boost=0.8, style=0.6))}     # Will (suspense) = a cantiga
# reserva edge-tts (só se faltar a chave do ElevenLabs)
VOICES = {"N": ("pt-BR-AntonioNeural", "+0%", "-6Hz"), "G": ("pt-BR-AntonioNeural", "-6%", "-14Hz"), "M": ("pt-BR-FranciscaNeural", "+0%", "+0Hz")}
ENFASE = (-10, -6)
ENFASE_LEVE = (-4, -2)
ENFASE_FRASE = (-6, -4)
YELLOW, WHITE, RED = (255, 204, 32), (255, 255, 255), (235, 40, 40)
HANDLE = "@CasoAssombrados"
CAP_Y, CAP_SIZE, CAP_MAXW = 958, 62, 1500
LOWPRIO = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{name}.ttf"), int(size))


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)

def ACT(spec, x, y, h, keys, **kw):
    return dict(spec=spec, x=x, y=y, h=h, keys=keys, **kw)


# ------------------------------------------------------------------ posições (frações do mundo 2304x1296)
VOZDIR = BUILD
LINE = (16, 12, 12, 255)


def _fx(px):
    return px / WW


def _fy(py):
    return py / WH


def _alpha(im, k):
    if k >= 0.999:
        return im
    a = im.getchannel("A").point(lambda v: int(v * max(0.0, min(1.0, k))))
    im = im.copy()
    im.putalpha(a)
    return im


def _ang_ventilador(sh, a, t):
    """ângulo da hélice: gira a 'w' rad/s e, depois da deixa 'para', perde força até parar"""
    w0 = a.get("w", 13.0)
    if a.get("parado"):
        return 0.7
    if a.get("para") is None:
        return w0 * t
    tc = cue(sh, a["para"])
    if t < tc:
        return w0 * t
    k = 0.9
    return w0 * tc + w0 * (1 - math.exp(-k * (t - tc))) / k


# ------------------------------------------------------------------ EFEITOS (desenhados no mundo, na ordem da lista de atores)
def d_ventilador(w, sh, a, t):
    """ventilador de coluna velho: grade, 3 pás girando (com borrão de velocidade), poeira saindo; perde força na deixa 'para'"""
    fx, fy, fr = B.QU_FAN
    ang = _ang_ventilador(sh, a, t)
    vel = a.get("w", 13.0)
    if a.get("para") is not None and t >= cue(sh, a["para"]):
        vel *= math.exp(-0.9 * (t - cue(sh, a["para"])))
    if a.get("parado"):
        vel = 0
    lay = Image.new("RGBA", (fr * 2 + 40, fr * 2 + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = fr + 20
    d.ellipse((c - fr, c - fr, c + fr, c + fr), fill=(60, 60, 64, 60))
    borr = min(1.0, vel / 10.0)
    passos = 1 + int(borr * 4)
    for j in range(passos):                                   # borrão: várias cópias da pá, mais fracas
        aj = ang - j * 0.12
        al = int(255 * (1 - borr * 0.75) / (1 + j * 0.6))
        for k in range(3):
            a0 = aj + k * 2 * math.pi / 3
            pts = [(c + math.cos(a0 + s_) * fr * r_, c + math.sin(a0 + s_) * fr * r_)
                   for s_, r_ in ((-0.12, 0.2), (-0.38, 0.75), (-0.2, 0.92), (0.22, 0.9), (0.3, 0.6), (0.1, 0.2))]
            d.polygon(pts, fill=(196, 206, 214, al), outline=(16, 12, 12, al))
    d.ellipse((c - 26, c - 26, c + 26, c + 26), fill=(150, 150, 150, 255), outline=LINE, width=4)
    for k in range(14):                                       # grade
        a0 = k * math.pi / 7
        d.line((c, c, c + math.cos(a0) * fr, c + math.sin(a0) * fr), fill=(90, 90, 92, 200), width=3)
    for rr in (fr * 0.45, fr * 0.75, fr):
        d.ellipse((c - rr, c - rr, c + rr, c + rr), outline=(90, 90, 92, 230), width=4)
    d.ellipse((c - fr, c - fr, c + fr, c + fr), outline=LINE, width=6)
    wob = math.sin(ang * 3) * 2.5 * borr                      # balançando (velho e torto)
    w.alpha_composite(lay, (int(fx - c + wob), int(fy - c)))
    if vel > 1:                                               # poeira voando
        dd = ImageDraw.Draw(w)
        for k in range(16):
            u = ((t * 0.7 + k * 0.137) % 1)
            x = fx - 40 - u * 520
            y = fy - 80 + ((k * 53) % 160) + math.sin(t * 2 + k) * 20
            dd.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(230, 220, 200, int(120 * (1 - u))))


def d_luminaria(w, sh, a, t):
    """o cone de luz amarela da luminária em cima da mesa (some no apagão)"""
    if a.get("apaga") is not None and t >= cue(sh, a["apaga"]):
        return
    lx, ly = B.QU_LUMI
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon([(lx + 20, ly + 50), (lx - 260, B.QU_MESA[2] + 10), (lx + 520, B.QU_MESA[2] + 10)], fill=(255, 226, 150, 60))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(18)))
    gs = glow_sprite(260, (255, 220, 150))
    w.alpha_composite(_alpha(gs, 0.5), (int(lx - gs.width / 2 + 40), int(ly + 40 - gs.height / 2)))


def d_celular_mesa(w, sh, a, t):
    """o celular DEITADO na mesa (o mesmo celular da mão): 'vibra'/'ate' (tremendo, tela vermelha acesa),
    'pega' (some da mesa: tá na mão), 'devolve' (volta pro mesmo lugar), 'virado' (de tela pra baixo)"""
    if a.get("pega") is not None and t >= cue(sh, a["pega"]) and (a.get("devolve") is None or t < cue(sh, a["devolve"])):
        return
    cx, cy = B.QU_CEL
    t0 = cue(sh, a["vibra"]) if a.get("vibra") is not None else 1e9
    vib = t >= t0 and (a.get("ate") is None or t < cue(sh, a["ate"])) and (a.get("pega") is None or t < cue(sh, a["pega"]))
    dx = int(math.sin(t * 90) * 5) if vib else 0
    corpo = [(cx - 52 + dx, cy - 22), (cx + 50 + dx, cy - 24), (cx + 58 + dx, cy + 10), (cx - 58 + dx, cy + 12)]
    d = ImageDraw.Draw(w)
    d.polygon([(x + 6, y + 6) for x, y in corpo], fill=(0, 0, 0, 90))
    d.polygon(corpo, fill=(24, 24, 28, 255), outline=LINE)
    virado = a.get("virado") and (a.get("devolve") is None or t >= cue(sh, a["devolve"]))
    if virado:                                                   # de costas: tampa e a câmera
        d.polygon([(cx - 44 + dx, cy - 18), (cx + 42 + dx, cy - 20), (cx + 48 + dx, cy + 6), (cx - 48 + dx, cy + 8)], fill=(60, 64, 74, 255))
        d.ellipse((cx - 36 + dx, cy - 16, cx - 22 + dx, cy - 6), fill=(20, 20, 24, 255))
        d.ellipse((cx - 20 + dx, cy - 16, cx - 6 + dx, cy - 6), fill=(20, 20, 24, 255))
        return
    tela = [(cx - 46 + dx, cy - 18), (cx + 44 + dx, cy - 20), (cx + 50 + dx, cy + 6), (cx - 50 + dx, cy + 8)]
    d.polygon(tela, fill=(250, 70, 60, 255) if vib else (16, 18, 26, 255))
    if vib:
        gs = glow_sprite(150, (255, 80, 60))
        w.alpha_composite(_alpha(gs, 0.55), (int(cx - gs.width / 2), int(cy - 30 - gs.height / 2)))


def d_escuro(w, sh, a, t):
    """o apagão: a partir da deixa, tudo escurece (pisca antes). 'buracos' = [(x, y, raio, alpha_min)] onde sobra luz
    (o luar da janela, a tela do celular no rosto); 'celular' = (x, y) acende uma luz azulada fria no rosto"""
    t0 = cue(sh, a.get("de", 0.0))
    if t < t0:
        return
    u = t - t0
    al = a.get("forca", 222)
    if u < 0.25:
        al = al if int(u * 30) % 2 == 0 else 60
    buracos = list(a.get("buracos", [(375, 480, 420, 120)]))
    if a.get("celular"):
        px, py = a["celular"]
        buracos.append((px, py, a.get("raio", 300), 30))
    key = ("escuro_grid",)
    if key not in _cache:
        _cache[key] = np.mgrid[0:WH // 4, 0:WW // 4].astype(np.float32) * 4
    yy, xx = _cache[key]
    m = np.full(yy.shape, float(al), np.float32)
    for bx, by, r, amin in buracos:
        dd = np.sqrt((xx - bx) ** 2 + (yy - by) ** 2) / r
        m = np.minimum(m, amin + (al - amin) * np.clip(dd, 0, 1) ** 1.6)
    mask = Image.fromarray(m.astype(np.uint8)).resize((WW, WH), Image.BILINEAR)
    ov = Image.new("RGBA", (WW, WH), (4, 6, 14, 0))
    ov.putalpha(mask)
    w.alpha_composite(ov)
    if a.get("celular"):
        px, py = a["celular"]
        gs = glow_sprite(int(a.get("raio", 300) * 0.6), (120, 170, 255))
        w.alpha_composite(_alpha(gs, 0.35), (int(px - gs.width / 2), int(py - gs.height / 2)))


def d_poeira(w, sh, a, t):
    """partículas de poeira flutuando num facho de luz"""
    x0, y0, x1, y1 = a["box"]
    dd = ImageDraw.Draw(w)
    for k in range(40):
        x = x0 + ((k * 97 + t * 14 * (1 + k % 3)) % (x1 - x0))
        y = y0 + ((k * 53 + t * 9 * (1 + k % 2)) % (y1 - y0))
        dd.ellipse((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=(240, 230, 210, 110))


def d_casaco_gente(w, sh, a, t):
    """o sobretudo com chapéu 'vira gente' por um instante: um rosto pálido embaixo da aba, olhando pra você"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if not (t0 <= t < t1):
        return
    k = min(1, (t - t0) / 0.15) * min(1, (t1 - t) / 0.2)
    cx, cy = B.CO_CASACO
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - 48, cy - 12, cx + 48, cy + 104), fill=(150, 144, 136, 255))
    for dx in (-20, 20):
        d.ellipse((cx + dx - 11, cy + 26, cx + dx + 11, cy + 44), fill=(10, 8, 8, 255))
    d.line((cx - 14, cy + 76, cx + 14, cy + 76), fill=(30, 24, 22, 255), width=4)
    w.alpha_composite(_alpha(lay.filter(ImageFilter.GaussianBlur(2.5)), 0.82 * k))


def d_espelho_flash(w, sh, a, t):
    """o flash da lanterna do celular batendo de volta no espelho"""
    t0 = cue(sh, a["de"])
    if not (t0 <= t < t0 + 0.6):
        return
    k = 1 - (t - t0) / 0.6
    x0, y0, x1, y1 = B.CO_ESPELHO
    gs = glow_sprite(260, (255, 255, 255))
    w.alpha_composite(_alpha(gs, k), (int((x0 + x1) / 2 - gs.width / 2), int((y0 + y1) / 2 - gs.height / 2)))


DESENHOS = dict(ventilador=d_ventilador, luminaria=d_luminaria, celular_mesa=d_celular_mesa, escuro=d_escuro,
                poeira=d_poeira, casaco_gente=d_casaco_gente, espelho_flash=d_espelho_flash)


def _quebra(txt, f, larg):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    out, cur = [], ""
    for p in txt.split(" "):
        tt = (cur + " " + p).strip()
        if d.textlength(tt, font=f) > larg and cur:
            out.append(cur)
            cur = p
        else:
            cur = tt
    if cur:
        out.append(cur)
    return out


def alerta_img(mostra, status=None):
    """a tela do celular com o ALERTA EXTREMO da Defesa Civil, como a notificação de emergência de verdade:
    ícone, título centralizado, o texto inteiro em parágrafo e o botão OK. mostra=False: só a tela (sem serviço)"""
    key = ("alerta2", mostra, status)
    if key not in _cache:
        w, h = 600, 1040
        im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
        sd = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sd).rounded_rectangle((36, 40, w + 36, h + 40), 74, fill=(0, 0, 0, 190))
        im.alpha_composite(sd.filter(ImageFilter.GaussianBlur(16)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((20, 20, w + 20, h + 20), 74, fill=(14, 14, 18, 255), outline=(60, 60, 66, 255), width=6)
        tw, th = w - 40, h - 60
        tg = np.linspace(0, 1, th, dtype=np.float32)[:, None]
        base = np.zeros((th, tw, 4), np.float32)
        base[..., 0] = 12 + 18 * tg
        base[..., 1] = 14 + 22 * tg
        base[..., 2] = 28 + 40 * tg
        base[..., 3] = 255
        fundo = Image.fromarray(base.astype(np.uint8), "RGBA")
        m = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, tw, th), 54, fill=255)
        im.paste(fundo, (40, 50), m)
        d = ImageDraw.Draw(im)
        d.text((86, 76), "23:52", font=font("Bold", 30), fill=(232, 232, 238))
        d.text((w - 26, 78), status or "4G   34%", font=font("SemiBold", 26), fill=(255, 120, 110) if status else (232, 232, 238), anchor="ra")
        d.ellipse((w / 2 + 6, 64, w / 2 + 34, 92), fill=(6, 6, 8))
        cx = (w + 40) / 2
        if mostra:
            bx0, by0, bx1, by1 = 70, 210, w - 10, 900
            d.rounded_rectangle((bx0, by0, bx1, by1), 40, fill=(250, 248, 246, 255))
            d.polygon([(cx, 248), (cx - 48, 332), (cx + 48, 332)], fill=(214, 34, 40))
            d.text((cx, 308), "!", font=font("Black", 50), fill=WHITE, anchor="mm")
            d.text((cx, 382), "Alerta extremo", font=font("Black", 50), fill=(200, 26, 34), anchor="mm")
            d.text((cx, 430), "Defesa Civil  •  agora", font=font("SemiBold", 26), fill=(120, 120, 128), anchor="mm")
            d.line((bx0 + 40, 464, bx1 - 40, 464), fill=(226, 224, 220), width=3)
            f = font("SemiBold", 33)
            txt = "Um paciente em surto fugiu do CAPS. Ele é extremamente perigoso. Tranquem as portas. Não saiam."
            y = 492
            for ln in _quebra(txt, f, bx1 - bx0 - 90):
                d.text((cx, y), ln, font=f, fill=(34, 34, 40), anchor="ma")
                y += 46
            d.text((cx, y + 14), "SE PROTEJAM.", font=font("Black", 40), fill=(200, 26, 34), anchor="ma")
            d.line((bx0, by1 - 100, bx1, by1 - 100), fill=(226, 224, 220), width=3)
            d.text((cx, by1 - 50), "OK", font=font("Bold", 36), fill=(40, 90, 200), anchor="mm")
        elif status:
            d.text((cx, h / 2 - 40), "Sem serviço", font=font("Black", 64), fill=(255, 90, 80), anchor="mm")
            d.text((cx, h / 2 + 40), "34% de bateria", font=font("SemiBold", 36), fill=(200, 200, 210), anchor="mm")
        _cache[key] = im
    return _cache[key]


def alerta_card(fr, sh, t):
    cfg = sh["alerta"]
    t0 = cue(sh, cfg.get("t0", 0.0))
    if t < t0:
        return
    k = ease((t - t0) / 0.3)
    im = alerta_img(bool(cfg.get("linhas")), cfg.get("status"))
    sx = OW * cfg.get("x", 0.5)
    tre = math.sin(t * 80) * 6 if cfg.get("vibra") and t < cue(sh, cfg["vibra"]) else 0
    paste_center(fr, im, sx + tre, OH * 0.5 + (1 - k) * 200, k, 1.02)


# ------------------------------------------------------------------ sons novos (sintetizados)
def _norm(x):
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)


def s_alerta(dur=3.2):
    """tom de alerta de emergência do celular: dois tons ásperos alternando, bem alto e comprido"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    alt = (np.floor(t * 2.6) % 2).astype(np.float32)
    f = 853 * (1 - alt) + 960 * alt
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.6 + np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * 0.2
    env = np.minimum(t / 0.02, 1) * np.minimum((dur - t) / 0.1, 1)
    return _norm(lp(x * env, 0.5))


def s_ventilador(dur):
    """motor do ventilador velho (zumbido grave) + o rangido a cada volta (nhéc)"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    mot = (np.sin(2 * np.pi * 100 * t) * 0.3 + np.sin(2 * np.pi * 200 * t) * 0.12) * (0.8 + 0.2 * np.sin(2 * np.pi * 2.1 * t))
    out = mot * 0.35
    s = 0.2
    while s < dur - 0.3:
        c = s_creak()
        c = c[: int(0.28 * SR)]
        i = int(s * SR)
        e = min(n, i + len(c))
        out[i:e] += c[: e - i] * 0.8
        s += 0.95
    return _norm(out)


def s_queda():
    """a energia caindo: estalo + o zumbido descendo até sumir"""
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    f = 120 * np.exp(-t * 1.6) + 20
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.4)
    x[: int(0.03 * SR)] += noise(int(0.03 * SR), 3) * 1.5
    return _norm(x)


# ------------------------------------------------------------------ roteiro do PILOTO (roteiro_apagao.md, v4)
SEAT_Y = _fy(B.QU_SEAT[1] + 0.255 * 700)
FAN = dict(desenho="ventilador")
LUMI = dict(desenho="poeira", box=(700, 500, 1200, 820))
MESA = dict(layer="qu_mesa")
MESA_E = dict(layer="qu_mesa_escuro")
CEL = dict(desenho="celular_mesa")
FAN_C = (_fx(B.QU_FAN[0]), _fy(B.QU_FAN[1] + 60))
MESA_C = (_fx(B.QU_CEL[0] - 120), _fy(B.QU_CEL[1] - 60))
ALERTA = [("ALERTA EXTREMO", 0.0), ("Defesa Civil", 0.0), ("Um paciente em surto", "w:paciente"), ("fugiu do CAPS.", "w:CAPS"),
          ("EXTREMAMENTE", "w:extremamente"), ("PERIGOSO.", "w:perigoso"), ("Tranquem as portas.", "w:Tranquem"),
          ("Não saiam.", "w:saiam"), ("SE PROTEJAM.", "w:protejam")]


def EU_(keys, **kw):
    a = dict(spec=EU, x=_fx(B.QU_SEAT[0]), y=SEAT_Y, h=700, keys=keys, look=0.0, mood="worried")
    a.update(kw)
    return a


SHOTS = [
    # 0 — estudando pra prova
    dict(bg="quarto", tensao=0.2,
         segs=[("N", "Você tá estudando pra prova de amanhã. / E tá nervoso, / porque o conteúdo é difícil")],
         cam=(1.1, 1.3, (0.5, 0.52), (0.5, 0.55)),
         actors=[LUMI, FAN, EU_([(0, "write")], jiggle=True, look=-0.1, olhar="baixo"), MESA, CEL],
         sfx=["ventilador@0"]),
    # 1 — o professor Gabriel (flash na sala de aula)
    dict(bg="sala_aula", tensao=0.3, flash=0.0, tags=[("PROF. GABRIEL", 0, "w:Gabriel")], punch=["w:reprova"],
         segs=[("N", "e o professor Gabriel se orgulha de ser o professor que mais reprova alunos naquele colégio.")],
         cam=(1.1, 1.22, (0.55, 0.5), (0.6, 0.52)),
         actors=[ACT(GABRIEL, 0.86, _fy(1080), 720, [(0, "cross"), ("w:reprova", "rule")], look=-0.3, mood="smirk")],
         sfx=["whoosh@0", "hit@w:reprova"]),
    # 2 — o ventilador velho e empoeirado
    dict(bg="quarto", tensao=0.25,
         segs=[("N", "No quarto, / só o barulho do ventilador velho e empoeirado, / rangendo a cada volta.")],
         cam=(2.6, 2.3, FAN_C, (FAN_C[0] - 0.02, FAN_C[1])),
         actors=[LUMI, FAN, EU_([(0, "write")], jiggle=True, olhar="baixo", look=-0.1), MESA, CEL],
         sfx=["ventilador@0"]),
    # 3 — perto da meia-noite, calor
    dict(bg="quarto", tensao=0.3, clock_card=0.2, clock_text="23:51", clock_x=0.78,
         segs=[("N", "Já é tarde, / perto da meia-noite, / mas a noite tá abafada. / A camiseta gruda nas costas.")],
         cam=(1.6, 1.75, (0.5, 0.45), (0.5, 0.47)),
         actors=[LUMI, FAN, EU_([(0, "write"), ("w:abafada", "chin")], mood="worried", look=-0.1, olhar="baixo", olhar_ate="w:abafada"), MESA, CEL],
         sfx=["ventilador@0"]),
    # 4 — o enunciado... e o celular vibrando
    dict(bg="quarto", tensao=0.4,
         segs=[("N", "Você tá lendo o enunciado de uma questão do seu resumo / quando o celular começa a vibrar.")],
         cam=(1.5, 1.6, (0.5, 0.5), (0.5, 0.5)),
         cams=[("w:celular-0.1", (3.0, MESA_C))],
         actors=[LUMI, FAN, EU_([(0, "write")], look=-0.1, olhar="baixo", olhar_ate="w:vibrar"), MESA, dict(CEL, vibra="w:vibrar")],
         sfx=["ventilador@0", "vibe@w:vibrar"]),
    # 5 — um toque que você nunca tinha ouvido
    dict(bg="quarto", tensao=0.55,
         segs=[("N", "Não é o toque de mensagem. / Você conhece o toque de mensagem. / Esse é outro. / Comprido. / Alto. / Um som que você nunca tinha escutado.")],
         cam=(1.5, 1.8, (0.55, 0.5), (0.55, 0.47)), punch=["w:Alto"],
         actors=[LUMI, FAN, EU_([(0, "chin"), ("w:outro", "phone")], mood="scared", look=0.4, prop="phone", prop_from="w:outro"),
                 MESA, dict(CEL, vibra=0.0, pega="w:outro")],
         sfx=["ventilador@0", "alerta@0.05"]),
    # 6 — a tela: ALERTA EXTREMO
    dict(bg="quarto", tensao=0.7, dark=0.55,
         segs=[("N", "Você liga a tela."), ("PAUSE", 0.3),
               ("N", "Alerta extremo. Defesa Civil. / Um paciente em surto fugiu do CAPS. / Ele é extremamente perigoso. / Tranquem as portas. / Não saiam. / Se protejam.")],
         cam=(1.6, 1.7, (0.55, 0.45), (0.55, 0.45)),
         alerta=dict(t0="w:tela", linhas=ALERTA),
         actors=[FAN, EU_([(0, "phone")], mood="scared", look=0.0, prop="phone"), MESA],
         sfx=["ventilador@0", "alerta@w:tela", "boom@w:protejam"]),
    # 7 — você ignora e volta pro resumo
    dict(bg="quarto", tensao=0.35,
         segs=[("N", "Você lê... / e vira o celular pra baixo. / Prova amanhã. / Você volta pro enunciado.")],
         cam=(1.5, 1.45, (0.5, 0.5), (0.5, 0.52)),
         actors=[LUMI, FAN, EU_([(0, "phone"), ("w:baixo", "write")], mood="smirk", prop="phone", prop_until="w:baixo", olhar="baixo", olhar_ate=0.01),
                 MESA, dict(CEL, pega=0.0, devolve="w:baixo", virado=True)],
         sfx=["ventilador@0"]),
    # 8 — o apagão: a luz some e o ventilador perde força até parar
    dict(bg="quarto", tensao=0.8, music_off=True,
         segs=[("N", "Até que..."), ("PAUSE", 0.7), ("N", "Todas as luzes se apagam."), ("PAUSE", 0.4),
               ("N", "O ventilador vai perdendo força, / range uma última vez... / e para.")],
         cam=(1.35, 1.9, (0.52, 0.5), FAN_C),
         actors=[LUMI, dict(FAN, para="w:apagam"), EU_([(0, "write"), ("w:apagam", "flinch"), ("w:para", "phone")], mood="scared", olhar="baixo", olhar_ate="w:apagam",
                     prop="phone", prop_from="w:para"),
                 MESA, dict(CEL, virado=True, pega="w:para"), dict(desenho="escuro", de="w:apagam", forca=210, buracos=[(375, 480, 420, 110), (1840, 470, 330, 120)])],
         sfx=["ventilador@0~w:apagam", "queda@w:apagam", "creak@w:última"]),
    # 9 — sem serviço
    dict(bg="quarto_escuro", tensao=0.85, music_off=True, dark=0.5,
         segs=[("N", "No canto da tela: / sem serviço.")], hold=0.4,
         cam=(1.6, 1.7, (0.55, 0.45), (0.55, 0.45)),
         alerta=dict(t0=0.0, linhas=(), status="Sem serviço  ▯ 34%"),
         actors=[dict(FAN, parado=True), EU_([(0, "phone")], mood="scared", prop="phone"), MESA_E],
         sfx=["sting@w:serviço"]),
    # 10 — o silêncio e o coração
    dict(bg="quarto_escuro", tensao=0.9, music_off=True,
         segs=[("N", "Sem o ventilador, o silêncio é tão grande / que você escuta o próprio coração batendo no ouvido.")],
         cam=(2.1, 2.4, (0.5, 0.42), (0.5, 0.44)),
         actors=[dict(FAN, parado=True), EU_([(0, "phone")], mood="terrified", prop="phone"), MESA_E,
                 dict(desenho="escuro", de=0.0, celular=(B.QU_SEAT[0] + 30, 470), raio=340)],
         sfx=["heartbeat@0"]),
    # 11 — você vai pro corredor (sem cena antes mostrando o canto). A lanterna SÓ no chão, um pouco à frente. No canto do fim do corredor, contra o luar da janela, vai aparecendo
    #      a silhueta de uma pessoa alta e parada. Você se assusta, JOGA a luz nela... e a luz mostra: é só o cabide.
    #      (o cabide nunca é iluminado antes do susto — o público descobre junto com você)
    dict(bg="corredor", tensao=0.95, dark=0.1, music_off=True,
         segs=[("N", "Você vai pro corredor com a lanterna ligada, / procurar as velas na cozinha."), ("PAUSE", 0.7),
               ("N", "E então... / você vê um homem alto e forte / te encarando no canto do corredor."), ("PAUSE", 0.6),
               ("N", "Com a mão tremendo, / você joga a luz na direção dele..."), ("PAUSE", 0.8),
               ("N", "Ah. / É só o cabide. / O sobretudo da sua mãe, / com o chapéu dela por cima."), ("PAUSE", 0.3),
               ("N", "Você solta o ar que nem sabia que tava prendendo.")], hold=0.6,
         cam=(1.1, 1.55, (0.5, 0.5), (0.55, 0.52)),
         cams=[("w:Ah", (2.3, (_fx(B.CO_CABIDE[0]), 0.5)))],
         amb=dict(mask="corredor_luar", amin=70, de=0.3, fade=3.5),
         beam=[(0, 0.42, 0.74, 200), ("w:velas", 0.44, 0.725, 200), ("w:homem", 0.44, 0.725, 200), ("w:homem+0.15", 0.42, 0.76, 210),
               ("w:joga", 0.43, 0.75, 210), ("w:dele", _fx(B.CO_CABIDE[0]), _fy(B.CO_CABIDE[1] - 250), 270),
               ("w:Ah", _fx(B.CO_CABIDE[0]), _fy(B.CO_CABIDE[1] - 250), 270), ("w:Ah+0.02", _fx(B.CO_CABIDE[0]), _fy(B.CO_CABIDE[1] - 220), 560)],
         punch=["w:homem"],
         actors=[ACT(EU, 0.3, 1.32, 1250, [(0, "phone"), ("w:homem", "flinch"), ("w:joga", "phone")], costas=True, mood="scared")],
         sfx=["creak@w:velas", "sting@w:homem", "heartbeat@w:encarando~w:Ah", "whoosh@w:joga"]),
]






# ================================================================== EPISÓDIO COMPLETO: do capítulo 1 (a vela) ao fechamento
from cast import MAE, RIBEIRO, RIBEIRO_FARDA, RIBEIRO_QUEPE, VIZ1, VIZ2, VIZ3  # noqa: E402


def d_vela_mesa(w, sh, a, t):
    """a vela em pé num pires em cima da mesinha (a chama vem do 'breu')"""
    x, y = a.get("pos", B.SA_VELA)
    d = ImageDraw.Draw(w)
    d.ellipse((x - 50, y - 10, x + 50, y + 12), fill=(200, 200, 196), outline=LINE, width=3)
    d.rounded_rectangle((x - 14, y - 92, x + 14, y), 5, fill=(246, 242, 228), outline=LINE, width=3)
    d.line((x, y - 92, x, y - 104), fill=LINE, width=3)
    if a.get("cera"):
        d.line((x - 10, y - 88, x - 12, y - 60), fill=(250, 246, 230), width=6)
    if a.get("acesa", True) and (a.get("apaga") is None or t < cue(sh, a["apaga"])):
        _chama(w, x, y - 100, t, 1.0, 5)


def d_porta_fresta(w, sh, a, t):
    """a porta do banheiro 'encostada' (vista do corredor): uma fresta preta na lateral que abre quando ele empurra"""
    x0, y0, x1, y1 = B.PB_PORTA
    k0 = a.get("ini", 0.06)
    k = k0
    if a.get("abre") is not None and t >= cue(sh, a["abre"]):
        k = k0 + ease((t - cue(sh, a["abre"])) / 1.6) * a.get("ate", 0.22)
    gx = x1 - (x1 - x0) * k
    d = ImageDraw.Draw(w)
    d.polygon([(gx, y0), (x1, y0), (x1, y1 + 8), (gx, y1 + 8)], fill=(3, 3, 6))
    d.line((gx, y0, gx, y1), fill=(120, 116, 108), width=5)


def d_bala_caixao(w, sh, a, t):
    if t < cue(sh, a["de"]):
        return
    cx0, cx1, ctop, _ = B.CP_CAIXAO
    x, y = (cx0 + cx1) / 2 - 30, ctop - 30
    d = ImageDraw.Draw(w)
    d.polygon([(x - 34, y - 10), (x - 18, y), (x - 34, y + 10)], fill=(236, 246, 236), outline=LINE)
    d.polygon([(x + 34, y - 10), (x + 18, y), (x + 34, y + 10)], fill=(236, 246, 236), outline=LINE)
    d.ellipse((x - 20, y - 12, x + 20, y + 12), fill=(240, 250, 240), outline=LINE, width=2)
    for k in (-8, 0, 8):
        d.line((x + k - 4, y - 10, x + k + 4, y + 10), fill=(60, 170, 90), width=3)


DESENHOS.update(vela_mesa=d_vela_mesa, porta_fresta=d_porta_fresta, bala_caixao=d_bala_caixao)


def xicaras_card(fr, sh, t):
    """memória: as duas xícaras servidas em cima da mesa da casa do Seu Gerson"""
    t0 = cue(sh, sh["xicaras"])
    if t < t0:
        return
    if "xic9" not in _cache:
        im = Image.new("RGBA", (760, 460), (0, 0, 0, 0))
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((20, 20, 740, 440), fill=(40, 30, 24, 230))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(30)))
        d = ImageDraw.Draw(im)
        d.polygon([(90, 330), (670, 330), (720, 400), (40, 400)], fill=(120, 80, 50), outline=LINE)
        for cx in (270, 490):
            d.ellipse((cx - 110, 300, cx + 110, 350), fill=(236, 236, 230), outline=LINE, width=4)
            d.rounded_rectangle((cx - 70, 200, cx + 70, 320), 22, fill=(246, 246, 240), outline=LINE, width=5)
            d.ellipse((cx - 70, 186, cx + 70, 220), fill=(90, 54, 30), outline=LINE, width=4)
            d.arc((cx + 50, 220, cx + 110, 290), 270, 90, fill=LINE, width=8)
            for k in range(3):
                d.line((cx - 30 + k * 30, 170, cx - 40 + k * 30, 120, cx - 25 + k * 30, 80), fill=(230, 230, 230, 120), width=5)
        _cache["xic9"] = im
    k = ease((t - t0) / 0.3)
    paste_center(fr, _cache["xic9"], OW * 0.73, OH * 0.4, k, 0.85 + 0.1 * k)


def tint_card(fr, sh, t):
    fr.alpha_composite(Image.new("RGBA", (OW, OH), sh["tint"]))




# ------------------------------------------------------------------ atalhos
GH, EH, MH = 720, 700, 720
SA_Y = _fy(1140)                         # pé de quem está em pé na sala (na frente dos móveis)
GER_SOFA = dict(x=_fx(1150), y=_fy(840 + 0.255 * GH))
MESINHA_E = dict(layer="sa_mesinha_escura")
MESINHA_D = dict(layer="sa_mesinha_dia")
GRADE = dict(layer="po_grade")
BALCAO = dict(layer="cz_balcao")
VELA_MESA = dict(desenho="vela_mesa")
LUZ_MESA = dict(pos=(B.SA_VELA[0], B.SA_VELA[1] - 100), r=620, amin=40, brilho=0.4, sem_chama=True)
CORR_JAN = (1280, 530, 170, 90)          # buraco do luar na janela do fim do corredor


def VM(i, de=None, ate=None, r=470, dx=0.225, dy=0.683, **kw):
    """luz da vela na mão do ator i (pose 'phone' + prop 'vela')"""
    return dict(ator=i, dx=dx, dy=dy, r=r, de=de, ate=ate, **kw)


def CEL_LUZ(i, dx=0.05, dy=0.62, r=260, **kw):
    """o brilho frio da tela do celular no rosto/peito"""
    return dict(ator=i, dx=dx, dy=dy, r=r, amin=70, cor=(140, 180, 255), chama=False, brilho=0.25, **kw)


def BREU(luzes, forca=215, **kw):
    return dict(desenho="breu", luzes=luzes, forca=forca, **kw)


def GER(x, y, keys, **kw):
    kw.setdefault("mood", "calm")
    return ACT(GERSON, x, y, kw.pop("h", GH), keys, **kw)


def EUA(x, y, keys, **kw):
    kw.setdefault("mood", "worried")
    return ACT(EU, x, y, kw.pop("h", EH), keys, **kw)


# as fotos que chegam pelo 'compartilhamento por proximidade'
FOTOS = dict(
    costas=dict(bg="porta_banheiro", crop=(1050, 640, 980), flash=2.6, actors=[
        ACT(EU, 0.38, 1.06, 900, [(0, "reach")], costas=True, mood="scared"),
        dict(desenho="porta_fresta", ini=0.14),
        BREU([dict(ator=0, dx=0.12, dy=0.6, r=560, amin=20, sem_chama=True, brilho=0.5)], forca=215)]),
    porta=dict(bg="porta_banheiro", crop=(1160, 680, 760), flash=3.4, actors=[]),
    cima=dict(bg="sala_escura", crop=(1730, 760, 760), de_cima=True, flash=2.2, actors=[
        dict(desenho="telefone", fora=(0, 99)),
        EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], prop="fone", lift=-0.19 * EH, mood="terrified"),
        BREU([CEL_LUZ(1, dy=0.45, r=420)], forca=200)]),
)


SHOTS_RESTO = [
    # ---------- CAPÍTULO 1 (continuação): a cozinha, a gaveta, a vela
    dict(bg="cozinha_escura", tensao=0.6,
         segs=[("N", "Na cozinha, / você abre a gaveta das coisas de emergência."), ("PAUSE", 0.3),
               ("N", "Pilha, / durex, / o terço da sua vó... / e a vela.")],
         cam=(1.25, 1.9, (0.55, 0.55), (0.52, 0.66)),
         actors=[BALCAO, dict(desenho="gaveta", abre="w:abre", pega="end-0.2"),
                 EUA(0.68, 0.93, [(0, "phone"), ("w:abre", "reach")], h=780, flip=True, prop="phone", look=-0.4),
                 BREU([dict(pos=(1150, 900), r=420, amin=50, chama=False, cor=(200, 220, 255), brilho=0.2)], forca=210)],
         sfx=["creak@w:abre", "jingle@w:durex"]),
    dict(bg="cozinha_escura", tensao=0.7,
         segs=[("N", "O primeiro fósforo não acende."), ("PAUSE", 0.4), ("N", "O segundo quebra."), ("PAUSE", 0.4),
               ("N", "O terceiro..."), ("PAUSE", 1.0)],
         cam=(3.0, 3.1, (_fx(1180), _fy(690)), (_fx(1190), _fy(690))),
         actors=[BALCAO, dict(desenho="fosforo", pos=(1040, 770), riscos=[("w:fósforo", "falha"), ("w:segundo+0.1", "quebra"), ("w:terceiro+0.5", "acende")],
                              vela="end-0.5"),
                 BREU([dict(pos=(1180, 700), r=520, amin=80, chama=False, cor=(200, 220, 255), brilho=0.1)], forca=205)],
         sfx=["fosforo@w:fósforo", "fosforo@w:segundo+0.1", "quebra@w:segundo+0.3", "fosforo@w:terceiro+0.5", "acende@w:terceiro+0.65"]),
    dict(bg="cozinha_escura", tensao=0.4,
         segs=[("N", "A chama sobe, / e a cozinha fica laranja.")],
         cam=(1.4, 1.25, (0.56, 0.5), (0.55, 0.5)),
         actors=[BALCAO, dict(desenho="gaveta", abre=-1, pega=0),
                 EUA(0.62, 0.93, [(0, "phone")], h=780, prop="vela", mood="calm", look=-0.2),
                 BREU([VM(2, r=820, amin=20, brilho=0.5)], forca=200)]),
    dict(bg="cozinha_escura", tensao=0.85, music_off=True,
         segs=[("N", "E bem nessa hora, / lá fora..."), ("PAUSE", 0.6), ("N", "alguém começa a bater palma no seu portão.")],
         cam=(1.5, 1.9, (0.6, 0.5), (0.62, 0.45)), punch=["w:palma"],
         pops=[("PLAC!", "w:palma", 0.78, 0.3), ("PLAC!", "w:palma+0.8", 0.82, 0.24)],
         actors=[BALCAO, EUA(0.62, 0.93, [(0, "phone"), ("w:palma", "flinch"), ("w:palma+0.5", "phone")], h=780, prop="vela",
                             mood="scared", looks=[("w:palma", 0.8)]),
                 BREU([VM(1, r=820, amin=20, brilho=0.5)], forca=200)],
         sfx=["palmas@w:bater"]),
    # ---------- CAPÍTULO 2: "É O GERSON"
    dict(bg="sala_escura", tensao=0.75, chapter=("CAPÍTULO DOIS", "É O GERSON"), clock_card=0.6, clock_text="00:05", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("PAUSE", 3.0)], nocap=True,
         cam=(1.3, 1.45, (0.45, 0.52), (0.4, 0.52)),
         pops=[("PLAC!", 0.35, 0.3, 0.34), ("PLAC!", 1.15, 0.34, 0.3), ("PLAC!", 1.95, 0.29, 0.38)],
         actors=[EUA(0.75, SA_Y, [(0, "phone")], walk=(0.0, 3.0, 0.75, 0.52), prop="vela", mood="scared"),
                 BREU([VM(0)], forca=215, buracos=[(295, 465, 260, 150)])],
         sfx=["palmas@0.35"]),
    dict(bg="sala_escura", tensao=0.7,
         segs=[("N", "Você vai até a porta com a vela na mão."), ("PAUSE", 0.2), ("N", "A mão já tá na chave... / pronta pra girar...")],
         cam=(1.5, 2.3, (0.42, 0.52), (_fx(880), _fy(700))),
         actors=[EUA(0.52, SA_Y, [(0, "phone")], walk=(0.0, "w:chave", 0.52, 0.43), prop="vela", flip=True, mood="worried"),
                 BREU([VM(0, dx=-0.225)], forca=215, buracos=[(295, 465, 260, 150)])]),
    dict(bg="sala_escura", tensao=0.8,
         segs=[("N", "E você lembra do alerta."), ("PAUSE", 0.3), ("N", "Não saiam. / Se protejam."), ("PAUSE", 0.4),
               ("N", "Você dá dois passos pra trás.")],
         cam=(1.6, 1.6, (0.42, 0.52), (0.45, 0.52)),
         alerta=dict(t0="w:alerta", linhas=ALERTA, x=0.22),
         actors=[EUA(0.43, SA_Y, [(0, "phone"), ("w:dois", "flinch")], walk=("w:dois", "w:trás+0.3", 0.43, 0.5), prop="vela", flip=True,
                     mood="scared"),
                 BREU([VM(0, dx=-0.225)], forca=215, buracos=[(295, 465, 260, 150)])],
         sfx=["sting@w:protejam"]),
    dict(bg="sala_escura", tensao=0.85, music_off=True,
         segs=[("V", "Quem é?"), ("PAUSE", 0.7), ("G", "É o Gerson!"), ("PAUSE", 0.2), ("G", "Tá sem luz aí também, criatura?")],
         cam=(1.7, 1.8, (0.45, 0.52), (0.46, 0.52)),
         actors=[EUA(0.5, SA_Y, [(0, "phone")], prop="vela", flip=True, mood="scared", talk_voice="V", mood2=("w:Gerson+0.3", "worried")),
                 BREU([VM(0, dx=-0.225)], forca=215, buracos=[(295, 465, 260, 150)])],
         sfx=["manivela@w:Gerson-0.2~w:Gerson+1.2"]),
    dict(bg="portao", tensao=0.4,
         segs=[("N", "O Seu Gerson."), ("PAUSE", 0.2), ("N", "O vizinho da frente."), ("PAUSE", 0.2),
               ("N", "Setenta e nove anos, / quarenta deles naquela casa de muro amarelo.")],
         cam=(1.15, 1.5, (0.52, 0.42), (0.55, 0.5)), tags=[("SEU GERSON", 0, "w:Gerson")],
         actors=[GER(0.56, _fy(B.PO_RUA), [(0, "phone")], h=560, prop="manivela", jiggle=True, mood="calm", look=0.2), GRADE,
                 BREU([dict(ator=0, dx=0.2, dy=0.6, r=260, amin=60, chama=False, cor=(255, 230, 160), brilho=0.3)], forca=120)]),
    dict(bg="portao", tensao=0.3,
         segs=[("N", "Viúvo, / cuida das orquídeas que eram da dona Lourdes / como se fossem gente."), ("PAUSE", 0.2),
               ("N", "Sempre com uma bala de hortelã no bolso da camisa / pra te dar.")],
         cam=(2.6, 2.7, (_fx(B.PO_CASA_G[0] - 270), _fy(470)), (_fx(B.PO_CASA_G[0] - 250), _fy(470))),
         cams=[("w:Sempre", (2.4, (0.56, 0.45)))],
         actors=[GER(0.56, _fy(B.PO_RUA), [(0, "phone")], h=560, prop="manivela", mood="happy", look=0.2), GRADE,
                 BREU([dict(ator=0, dx=0.2, dy=0.6, r=260, amin=60, chama=False, cor=(255, 230, 160), brilho=0.3)], forca=110)]),
    dict(bg="hospital", tensao=0.2, tint=(150, 110, 60, 70),
         segs=[("N", "E foi ele, / quando sua mãe ficou desempregada, / que levou o currículo dela no hospital / e esperou a tarde inteira na recepção.")],
         cam=(1.3, 1.45, (0.45, 0.55), (0.42, 0.56)),
         actors=[GER(0.3, _fy(1160), [(0, "stand"), ("w:currículo", "phone")], h=700, prop="bilhete", prop_from="w:currículo", mood="calm")]),
    dict(bg="portao", tensao=0.4,
         segs=[("N", "Você abre a porta. / Atravessa o quintal."), ("PAUSE", 0.2),
               ("N", "E lá tá ele, / do lado de fora do portão, / girando a lanterninha de manivela.")],
         cam=(1.1, 1.3, (0.4, 0.55), (0.5, 0.55)),
         pops=[("RRRRR", "w:girando+0.2", 0.6, 0.42)],
         actors=[GER(0.56, _fy(B.PO_RUA), [(0, "phone")], h=560, prop="manivela", jiggle=True, mood="calm", look=-0.3), GRADE,
                 EUA(0.05, _fy(1180), [(0, "phone")], walk=(0.2, "w:portão", 0.05, 0.4), prop="vela", mood="worried"),
                 BREU([dict(ator=0, dx=0.2, dy=0.6, r=260, amin=60, chama=False, cor=(255, 230, 160), brilho=0.3), VM(2, r=380)], forca=130)],
         sfx=["fecha@0.3", "manivela@w:girando"]),
    dict(bg="portao", tensao=0.45,
         segs=[("G", "Desculpa a hora, criatura."), ("PAUSE", 0.3), ("G", "É que lá em casa tá um breu..."), ("PAUSE", 0.3),
               ("G", "e na minha idade, / ficar sozinho no escuro com esse homem solto por aí..."), ("PAUSE", 0.5),
               ("G", "Posso ficar aqui com você até a luz voltar?")],
         cam=(2.3, 2.45, (0.56, 0.45), (0.56, 0.45)),
         actors=[GER(0.56, _fy(B.PO_RUA), [(0, "phone")], h=560, prop="manivela", mood="worried", talk_voice="G", look=-0.4), GRADE,
                 BREU([dict(ator=0, dx=0.2, dy=0.6, r=300, amin=60, chama=False, cor=(255, 230, 160), brilho=0.3)], forca=110)]),
    dict(bg="portao", tensao=0.65,
         segs=[("N", "Por um segundo, / um segundo só, / você pensa no alerta.")],
         cam=(2.2, 2.6, (0.4, 0.6), (0.4, 0.58)),
         actors=[EUA(0.4, _fy(1180), [(0, "phone")], prop="vela", mood="worried", look=0.7),
                 BREU([VM(0, r=420)], forca=130)],
         sfx=["heartbeat@0"]),
    dict(bg="portao", tensao=0.35,
         segs=[("N", "Aí ele sorri, / tira uma bala de hortelã do bolso / e estende pra você pela grade do portão."), ("PAUSE", 0.4),
               ("N", "Você abre o cadeado.")],
         cam=(1.6, 1.7, (0.48, 0.58), (0.49, 0.58)),
         actors=[GER(0.56, _fy(B.PO_RUA), [(0, "phone"), ("w:tira", "reach")], h=560, prop="manivela", mood="happy", look=-0.4,
                     moods=[("w:tira", "happy")]),
                 GRADE,
                 EUA(0.44, _fy(1180), [(0, "phone"), ("w:cadeado", "key")], prop="vela", mood="calm", look=0.6, jiggle=True),
                 BREU([dict(ator=0, dx=0.2, dy=0.6, r=300, amin=60, chama=False, cor=(255, 230, 160), brilho=0.3), VM(2, r=380)], forca=120)],
         sfx=["click@w:cadeado+0.4", "jingle@w:cadeado"]),
    # ---------- CAPÍTULO 3: O CAFÉ, A VELA E O APAGÃO DE 2001
    dict(bg="sala_escura", tensao=0.25, chapter=("CAPÍTULO TRÊS", "DUAS XÍCARAS DE CAFÉ"), clock_card=0.6, clock_text="00:15", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("N", "Vocês sentam na sala, / a vela em cima da mesinha de centro.")],
         cam=(1.3, 1.45, (0.5, 0.58), (0.5, 0.6)),
         actors=[ACT(GERSON, GER_SOFA["x"], GER_SOFA["y"], GH, [(0, "sit")], prop="manivela", mood="calm", look=-0.2), MESINHA_E, VELA_MESA,
                 EUA(0.36, _fy(1250), [(0, "senta_chao")], h=680, lift=-0.17 * 680, mood="calm", look=0.6),
                 BREU([LUZ_MESA], forca=210)]),
    dict(bg="sala_escura", tensao=0.15,
         segs=[("G", "Isso aqui não é nada, criatura."), ("PAUSE", 0.3), ("G", "Em dois mil e um teve apagão que durou dia."), ("PAUSE", 0.3),
               ("G", "A dona Lourdes fez arroz no fogareiro de álcool / e queimou a minha sobrancelha."), ("PAUSE", 0.2), ("G", "[laughs] Hahaha!")],
         cam=(2.0, 2.1, (0.5, 0.52), (0.5, 0.52)),
         actors=[ACT(GERSON, GER_SOFA["x"], GER_SOFA["y"], GH, [(0, "sit"), ("w:sobrancelha", "laugh")], prop="manivela", mood="talk",
                     talk_voice="G", moods=[("w:sobrancelha", "happy")]), MESINHA_E, VELA_MESA,
                 BREU([LUZ_MESA], forca=210)]),
    dict(bg="sala_escura", tensao=0.1,
         segs=[("N", "Ele ri, / e você ri junto, / pela primeira vez na noite.")],
         cam=(1.4, 1.5, (0.46, 0.6), (0.46, 0.6)),
         actors=[ACT(GERSON, GER_SOFA["x"], GER_SOFA["y"], GH, [(0, "laugh")], mood="happy"), MESINHA_E, VELA_MESA,
                 EUA(0.36, _fy(1250), [(0, "senta_chao"), ("w:junto", "laugh")], h=680, lift=-0.17 * 680, mood="calm", moods=[("w:junto", "happy")], look=0.6),
                 BREU([LUZ_MESA], forca=210)]),
    dict(bg="sala_escura", tensao=0.4,
         segs=[("N", "Mas, enquanto ele conta, / de vez em quando, / ele olha pela janela."), ("PAUSE", 0.2),
               ("N", "Pra casa dele, / do outro lado da rua."), ("PAUSE", 0.4), ("N", "Escura.")],
         cam=(1.9, 2.0, (0.5, 0.52), (0.5, 0.52)),
         cams=[("w:Pra", (3.0, (_fx(295), _fy(470))))],
         actors=[ACT(GERSON, GER_SOFA["x"], GER_SOFA["y"], GH, [(0, "sit")], prop="manivela", mood="talk", talk_voice="G",
                     looks=[("w:olha", -1.0)], moods=[("w:olha", "worried")]), MESINHA_E, VELA_MESA,
                 BREU([LUZ_MESA], forca=210, buracos=[(295, 465, 300, 0)])]),
    dict(bg="sala_escura", tensao=0.5,
         segs=[("G", "Eu deixei um café passado lá, em cima da mesa."), ("PAUSE", 0.3), ("G", "Até servi duas xícaras..."), ("PAUSE", 0.4),
               ("G", "esqueci de trazer."), ("PAUSE", 0.3), ("N", "E ri."), ("PAUSE", 0.3), ("N", "Mas o riso agora é mais curto.")],
         cam=(2.0, 2.2, (0.5, 0.52), (0.5, 0.5)), xicaras="w:xícaras",
         actors=[ACT(GERSON, GER_SOFA["x"], GER_SOFA["y"], GH, [(0, "sit"), ("w:ri", "laugh"), ("w:riso", "sit")], prop="manivela", mood="worried",
                     talk_voice="G", look=-0.6, moods=[("w:ri", "happy"), ("w:riso", "worried")]), MESINHA_E, VELA_MESA,
                 BREU([LUZ_MESA], forca=210)]),
    dict(bg="sala_escura", tensao=0.6,
         segs=[("N", "Antes de você perguntar qualquer coisa..."), ("PAUSE", 0.4), ("N", "o telefone fixo da sua vó toca.")],
         cam=(1.3, 1.3, (0.6, 0.58), (0.6, 0.58)), cams=[("w:telefone", (3.0, (_fx(B.SA_FONE[0]), _fy(B.SA_FONE[1] - 40))))],
         pops=[("TRRRIM!", "w:toca", 0.75, 0.52), ("TRRRIM!", "w:toca+1.6", 0.78, 0.5)],
         actors=[ACT(GERSON, GER_SOFA["x"], GER_SOFA["y"], GH, [(0, "sit")], prop="manivela", mood="scared", looks=[("w:toca", 1.0)]), MESINHA_E, VELA_MESA,
                 EUA(0.36, _fy(1250), [(0, "senta_chao")], h=680, lift=-0.17 * 680, mood="scared", look=0.9),
                 dict(desenho="telefone", toca=("w:toca", "end+5")),
                 BREU([LUZ_MESA], forca=210)],
         sfx=["trrim@w:toca"]),
    # ---------- CAPÍTULO 4: O TELEFONE DA VÓ
    dict(bg="sala_escura", tensao=0.45, chapter=("CAPÍTULO QUATRO", "O TELEFONE DA VÓ"), clock_card=0.6, clock_text="00:25", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("V", "Alô?"), ("PAUSE", 0.5), ("M", "Meu amor? / Graças a Deus."), ("PAUSE", 0.2), ("N", "É sua mãe.")],
         cam=(1.6, 1.7, (0.64, 0.56), (0.64, 0.56)),
         pip=dict(t0="w:Meu-0.3", bg="hospital", crop=(1580, 700, 1100), rotulo="MÃE • plantão",
                  actors=[ACT(MAE, 0.7, _fy(1150), 760, [(0, "phone_up")], prop="fone", talk_voice="M", mood="worried", look=-0.3)]),
         actors=[dict(desenho="telefone", fora=(0, "end+99")), MESINHA_E, VELA_MESA,
                 EUA(_fx(1640), SA_Y, [(0, "phone_up")], prop="fone", talk_voice="V", mood="worried", look=-0.3),
                 BREU([LUZ_MESA], forca=200)],
         sfx=["click@0.1"]),
    dict(bg="sala_escura", tensao=0.55,
         segs=[("M", "Ele foi visto no nosso bairro."), ("PAUSE", 0.3), ("M", "A polícia tá rodando tudo."), ("PAUSE", 0.3), ("M", "Tá trancado aí?"),
               ("PAUSE", 0.4), ("V", "Tá, mãe. / O Seu Gerson tá aqui comigo.")],
         cam=(1.7, 1.8, (0.64, 0.56), (0.65, 0.56)),
         pip=dict(t0=0, bg="hospital", crop=(1580, 700, 1100), rotulo="MÃE • plantão",
                  actors=[ACT(MAE, 0.7, _fy(1150), 760, [(0, "phone_up")], prop="fone", talk_voice="M", mood="worried", look=-0.3)]),
         actors=[dict(desenho="telefone", fora=(0, "end+99")), MESINHA_E, VELA_MESA,
                 EUA(_fx(1640), SA_Y, [(0, "phone_up")], prop="fone", talk_voice="V", mood="worried", look=-0.3),
                 BREU([LUZ_MESA], forca=200)]),
    dict(bg="sala_escura", tensao=0.55,
         segs=[("N", "Do outro lado, / um suspiro de alívio."), ("PAUSE", 0.2), ("M", "Ai, graças a Deus. / Fica com ele. / Ele é um anjo."),
               ("PAUSE", 0.4), ("M", "Meu amor, / a janela do meu quarto... / eu deixei aberta por causa do calor, / fecha pra..."), ("PAUSE", 0.3),
               ("N", "A ligação cai.")],
         cam=(1.7, 1.9, (0.65, 0.56), (0.66, 0.55)),
         pip=dict(t0=0, t1="w:cai", bg="hospital", crop=(1580, 700, 1100), rotulo="MÃE • plantão", chiado=[("w:aberta", "w:cai")],
                  actors=[ACT(MAE, 0.7, _fy(1150), 760, [(0, "phone_up")], prop="fone", talk_voice="M", mood="calm", look=-0.3,
                              moods=[("w:janela", "worried")])]),
         actors=[dict(desenho="telefone", fora=(0, "end+99")), MESINHA_E, VELA_MESA,
                 EUA(_fx(1640), SA_Y, [(0, "phone_up")], prop="fone", mood="calm", look=-0.3, moods=[("w:cai", "worried")]),
                 BREU([LUZ_MESA], forca=200)],
         sfx=["static@w:calor~w:cai", "bip@w:cai+0.2"]),
    dict(bg="sala_escura", tensao=0.45,
         segs=[("N", "O Seu Gerson já tá de pé, / girando a lanterna."), ("PAUSE", 0.2), ("G", "Deixa que eu fecho, criatura. / Você fica aí com a vela."),
               ("PAUSE", 0.3), ("N", "E ele vai pelo corredor.")],
         cam=(1.3, 1.3, (0.6, 0.56), (0.65, 0.56)),
         actors=[MESINHA_E, VELA_MESA,
                 GER(0.4, SA_Y, [(0, "phone")], prop="manivela", jiggle=True, talk_voice="G", mood="calm", walk=("w:vai", "end", 0.4, 1.1)),
                 EUA(_fx(1640), SA_Y, [(0, "stand")], mood="worried", look=-0.5),
                 BREU([LUZ_MESA, dict(ator=2, dx=0.2, dy=0.6, r=300, amin=60, chama=False, cor=(255, 230, 160), brilho=0.3)], forca=200)],
         sfx=["manivela@w:girando", "manivela@w:vai"]),
    # ---------- CAPÍTULO 5: DUAS XÍCARAS
    dict(bg="sala_escura", tensao=0.5, chapter=("CAPÍTULO CINCO", "A OUTRA XÍCARA"), clock_card=0.6, clock_text="00:30", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("N", "Você fica na sala, / olhando a chama da vela."), ("PAUSE", 0.3),
               ("N", "Escuta a lanterna dele indo pelo corredor... / e a janela do quarto da sua mãe fechando."), ("PAUSE", 0.4), ("N", "Clac.")],
         cam=(2.2, 2.4, (0.42, 0.66), (0.42, 0.68)),
         actors=[MESINHA_E, VELA_MESA, EUA(0.36, _fy(1250), [(0, "senta_chao")], h=680, lift=-0.17 * 680, mood="calm", look=0.7),
                 BREU([LUZ_MESA], forca=210)],
         sfx=["manivela@w:lanterna", "clac@w:Clac"]),
    dict(bg="sala_escura", tensao=0.7,
         segs=[("N", "E aí, / uma frase dele volta na sua cabeça."), ("PAUSE", 0.3), ("G", "Até servi duas xícaras."), ("PAUSE", 0.6),
               ("N", "Duas.")],
         cam=(2.6, 2.9, (0.38, 0.62), (0.38, 0.62)), punch=["w:Duas"], xicaras="w:servi",
         actors=[MESINHA_E, VELA_MESA, EUA(0.36, _fy(1250), [(0, "senta_chao")], h=680, lift=-0.17 * 680, mood="worried", look=0.4),
                 BREU([LUZ_MESA], forca=210)],
         sfx=["hit@w:Duas"]),
    dict(bg="sala_escura", tensao=0.85, music_off=True,
         segs=[("N", "O Seu Gerson mora sozinho / desde que a dona Lourdes se foi."), ("PAUSE", 0.6), ("N", "Pra quem era a outra xícara?")],
         cam=(2.6, 3.2, (0.38, 0.6), (0.38, 0.6)), red_flash="w:outra",
         actors=[MESINHA_E, VELA_MESA, EUA(0.36, _fy(1250), [(0, "senta_chao")], h=680, lift=-0.17 * 680, mood="scared", moods=[("w:outra", "terrified")]),
                 BREU([LUZ_MESA], forca=210)],
         sfx=["sting@w:outra", "heartbeat@w:outra"]),
    dict(bg="corredor", tensao=0.85, dark=0.1,
         segs=[("N", "Você se levanta, / pega a vela / e vai pelo corredor."), ("PAUSE", 0.3), ("V", "Seu Gerson?"), ("PAUSE", 0.4),
               ("V", "O senhor tava com alguém hoje?"), ("PAUSE", 1.0), ("N", "Nenhuma resposta.")],
         cam=(1.1, 1.3, (0.5, 0.5), (0.5, 0.52)),
         actors=[ACT(EU, 0.3, 1.32, 1250, [(0, "phone")], costas=True, mood="scared", prop="vela"),
                 BREU([dict(ator=0, dx=0.1, dy=0.55, r=620, amin=40, sem_chama=True, brilho=0.5)], forca=228, buracos=[CORR_JAN])],
         sfx=["creak@w:corredor"]),
    dict(bg="quarto_mae", tensao=0.75,
         segs=[("N", "Você chega na porta do quarto da sua mãe."), ("PAUSE", 0.3), ("N", "A janela tá fechada."), ("PAUSE", 0.2),
               ("N", "O trinco passado."), ("PAUSE", 0.2), ("N", "A cortina parada."), ("PAUSE", 0.4), ("N", "E o quarto, / vazio.")],
         cam=(1.15, 1.25, (0.5, 0.55), (0.5, 0.55)), cams=[("w:trinco", (3.2, (_fx(1760), _fy(480)))), ("w:quarto", (1.2, (0.5, 0.55)))],
         actors=[EUA(0.03, _fy(1190), [(0, "phone")], h=760, walk=(0.0, "w:mãe", 0.03, 0.2), prop="vela", mood="scared"),
                 BREU([VM(0, r=560), ], forca=215, buracos=[(1760, 465, 280, 110)])]),
    dict(bg="quarto_mae", tensao=0.85,
         segs=[("N", "O Seu Gerson não tá ali."), ("PAUSE", 0.3), ("V", "Seu Gerson?"), ("PAUSE", 0.5),
               ("N", "Ele não pode ter saído pela janela. / Ela tá trancada por dentro."), ("PAUSE", 0.2), ("N", "E pela sala ele não passou.")],
         cam=(1.8, 2.1, (0.24, 0.6), (0.24, 0.58)),
         actors=[EUA(0.2, _fy(1190), [(0, "phone")], h=760, prop="vela", mood="scared", talk_voice="V", look=0.6, moods=[("w:sala", "terrified")]),
                 BREU([VM(0, r=560)], forca=215, buracos=[(1760, 465, 280, 110)])]),
    dict(bg="porta_banheiro", tensao=0.9, music_off=True,
         segs=[("N", "O banheiro."), ("PAUSE", 0.3), ("N", "Só pode ser o banheiro."), ("PAUSE", 0.4), ("N", "A porta tá encostada."), ("PAUSE", 0.3),
               ("N", "Você empurra devagar...")],
         cam=(1.1, 1.35, (0.5, 0.5), (0.52, 0.5)),
         actors=[dict(desenho="porta_fresta", ini=0.05, abre="w:empurra", ate=0.08),
                 ACT(EU, 0.38, 1.06, 900, [(0, "phone"), ("w:empurra", "reach")], costas=True, mood="scared", prop="vela"),
                 BREU([dict(ator=1, dx=0.12, dy=0.6, r=560, amin=40, sem_chama=True, brilho=0.5)], forca=225)],
         sfx=["creak@w:devagar"]),
    dict(bg="porta_banheiro", tensao=0.95, music_off=True,
         segs=[("N", "e o celular vibra no seu bolso.")], hold=0.3,
         cam=(1.4, 1.5, (0.52, 0.5), (0.52, 0.5)), punch=["w:vibra"],
         actors=[dict(desenho="porta_fresta", ini=0.13),
                 ACT(EU, 0.38, 1.06, 900, [(0, "reach"), ("w:vibra", "flinch")], costas=True, mood="scared", prop="vela"),
                 BREU([dict(ator=1, dx=0.12, dy=0.6, r=560, amin=40, sem_chama=True, brilho=0.5)], forca=225)],
         sfx=["vibe@w:vibra", "sting@w:vibra"]),
    dict(bg="porta_banheiro", tensao=0.85,
         segs=[("N", "Você pega achando que o sinal voltou."), ("PAUSE", 0.3), ("N", "Não voltou."), ("PAUSE", 0.3), ("N", "Mas tem uma notificação.")],
         cam=(1.3, 1.35, (0.44, 0.5), (0.44, 0.5)),
         celular=dict(t0="w:notificação-0.2", telas=[(0, "notif")]),
         actors=[dict(desenho="porta_fresta", ini=0.13),
                 ACT(EU, 0.38, 1.06, 900, [(0, "phone_up")], costas=True, mood="scared", prop="vela"),
                 BREU([dict(ator=1, dx=0.12, dy=0.6, r=560, amin=40, sem_chama=True, brilho=0.5)], forca=225)],
         sfx=["plim@w:notificação"]),
    dict(bg="porta_banheiro", tensao=0.85,
         segs=[("N", "Não é mensagem."), ("PAUSE", 0.2), ("N", "É o compartilhamento por proximidade."), ("PAUSE", 0.2),
               ("N", "Aquele que só funciona quando o outro celular tá a poucos metros.")],
         cam=(1.35, 1.4, (0.44, 0.5), (0.44, 0.5)),
         celular=dict(t0=0, telas=[(0, "notif")]),
         actors=[dict(desenho="porta_fresta", ini=0.13),
                 ACT(EU, 0.38, 1.06, 900, [(0, "phone_up")], costas=True, mood="scared", prop="vela"),
                 BREU([dict(ator=1, dx=0.12, dy=0.6, r=560, amin=40, sem_chama=True, brilho=0.5)], forca=225)],
         punch=["w:metros"], sfx=["sting@w:metros"]),
    dict(bg="porta_banheiro", tensao=0.9, music_off=True,
         segs=[("N", "Celular do Gerson quer compartilhar uma foto."), ("PAUSE", 0.5), ("N", "Você abre."), ("PAUSE", 0.5),
               ("N", "É uma foto sua."), ("PAUSE", 0.3), ("N", "De costas."), ("PAUSE", 0.3), ("N", "Abrindo a porta do banheiro."), ("PAUSE", 0.9),
               ("N", "Agora.")], hold=0.5,
         cam=(1.35, 1.6, (0.44, 0.5), (0.5, 0.5)),
         celular=dict(t0=0, telas=[(0, "notif"), ("w:abre+0.3", "foto:costas")]),
         actors=[dict(desenho="porta_fresta", ini=0.13),
                 ACT(EU, 0.38, 1.06, 900, [(0, "phone_up")], costas=True, mood="scared", prop="vela"),
                 BREU([dict(ator=1, dx=0.12, dy=0.6, r=560, amin=40, sem_chama=True, brilho=0.5)], forca=225)],
         punch=["w:Agora"], red_flash="w:Agora", sfx=["sting@w:costas", "boom@w:Agora", "heartbeat@w:Agora"]),
    # ---------- CAPÍTULO 6: NÃO VIRA  (daqui pra frente: só tensão)
    dict(bg="banheiro_aberta", tensao=1.0, chapter=("CAPÍTULO SEIS", "NÃO VIRA"), clock_card=0.6, clock_text="00:34", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("PAUSE", 0.8), ("N", "Você não vira.")], hold=0.5,
         cam=(1.6, 2.2, (0.48, 0.48), (0.48, 0.45)),
         actors=[EUA(0.47, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified", noblink=True),
                 BREU([VM(0, r=560)], forca=200, buracos=[(1800, 265, 200, 120)])],
         sfx=["heartbeat@0"]),
    dict(bg="banheiro_aberta", tensao=1.0,
         segs=[("N", "Seu corpo inteiro sabe que tem alguém no corredor, / atrás de você."), ("PAUSE", 0.4),
               ("N", "E mesmo assim, / você não consegue virar.")],
         cam=(2.2, 2.6, (0.48, 0.45), (0.48, 0.42)),
         actors=[EUA(0.47, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified", noblink=True),
                 BREU([VM(0, r=560)], forca=200, buracos=[(1800, 265, 200, 120)])],
         sfx=["heartbeat@0", "creak@w:corredor+0.5"]),
    dict(bg="banheiro_aberta", tensao=1.0,
         segs=[("N", "A chama da vela treme."), ("PAUSE", 0.4), ("N", "Você percebe que é a sua mão.")],
         cam=(3.4, 3.6, (_fx(1100 + 0.225 * 760), _fy(1130 - 0.6 * 760)), (_fx(1100 + 0.225 * 760), _fy(1130 - 0.6 * 760))),
         actors=[EUA(0.47, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified", jiggle=True),
                 BREU([VM(0, r=560, chama_s=1.3)], forca=200)],
         sfx=["heartbeat@0"]),
    dict(bg="banheiro_aberta", tensao=1.0, bg_troca=[("w:fecha+0.3", "banheiro")],
         segs=[("N", "Um passo pra frente, / pra dentro do banheiro."), ("PAUSE", 0.2), ("N", "Você fecha a porta / e gira a chave."), ("PAUSE", 0.3),
               ("N", "Clec.")],
         cam=(1.6, 1.6, (0.48, 0.5), (0.48, 0.5)), cams=[("w:gira", (3.6, (_fx(B.BA_CHAVE[0] - 20), _fy(B.BA_CHAVE[1] - 30))))],
         pops=[("CLEC.", "w:Clec", _fx(1250), _fy(560))],
         actors=[dict(desenho="macaneta", chave="w:chave+0.1", de="w:fecha+0.3"),
                 EUA(0.47, _fy(1130), [(0, "phone"), ("w:fecha", "reach"), ("w:fecha+0.6", "phone")], h=760, prop="vela", mood="terrified",
                     walk=("w:passo", "w:banheiro", 0.47, 0.4)),
                 BREU([VM(1, r=560)], forca=200, buracos=[(1800, 265, 200, 120)])],
         sfx=["fecha@w:fecha+0.3", "lock@w:Clec"]),
    dict(bg="banheiro", tensao=1.0,
         segs=[("N", "Vinte e um por cento.")], hold=0.6,
         cam=(1.6, 1.7, (0.36, 0.45), (0.36, 0.45)), bateria=dict(t0="w:Vinte", pct=21, x=0.72),
         actors=[dict(desenho="macaneta", chave=-1), EUA(0.27, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified"),
                 BREU([VM(1, r=560)], forca=200, buracos=[(1800, 265, 200, 120)])]),
    dict(bg="banheiro", tensao=1.0,
         segs=[("N", "O banheiro tem uma janelinha basculante, / tão pequena que não passa nem a sua cabeça."), ("PAUSE", 0.5),
               ("N", "Não tem pra onde ir.")],
         cam=(3.0, 3.0, (_fx(1800), _fy(300)), (_fx(1800), _fy(300))), cams=[("w:Não", (1.8, (0.33, 0.45)))],
         actors=[dict(desenho="macaneta", chave=-1), EUA(0.27, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified"),
                 BREU([VM(1, r=560)], forca=200, buracos=[(1800, 265, 200, 120)])]),
    dict(bg="banheiro", tensao=1.0, music_off=True,
         segs=[("N", "Você assopra a vela."), ("PAUSE", 0.9), ("N", "O escuro cai de uma vez.")],
         cam=(2.2, 2.2, (0.3, 0.45), (0.3, 0.45)),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=90),
                 EUA(0.27, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified"),
                 BREU([VM(2, r=560, ate="w:vela+0.35"), CEL_LUZ(2, de="w:vela+0.6", r=200)], forca=232, buracos=[(1800, 265, 200, 120)])],
         sfx=["sopro@w:vela+0.1"]),
    dict(bg="banheiro", tensao=1.0, music_off=True,
         segs=[("N", "E do outro lado da porta, / bem perto, / colado na madeira..."), ("PAUSE", 0.5), ("N", "alguém começa a cantarolar.")],
         cam=(1.5, 1.8, (0.42, 0.6), (0.46, 0.7)),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=170, pes=("w:colado", "end+30")),
                 EUA(0.27, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified"),
                 BREU([CEL_LUZ(2, r=220)], forca=232, buracos=[(1800, 265, 200, 120), (1100, 1046, 300, 150)])]),
    dict(bg="banheiro", tensao=1.0, music_off=True,
         segs=[("X", "[whispers] Atirei o pau no gato, tô, tô..."), ("PAUSE", 0.6), ("N", "Baixinho."), ("PAUSE", 0.3), ("N", "Devagar."),
               ("PAUSE", 0.3), ("N", "Como quem canta pra criança dormir.")],
         cam=(1.7, 1.9, (0.44, 0.66), (0.46, 0.7)),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=170, pes=(0, "end+30")), dict(desenho="notas", de=0.1, ate="w:Baixinho"),
                 EUA(0.27, _fy(1130), [(0, "phone")], h=760, prop="vela", mood="terrified"),
                 BREU([CEL_LUZ(3, r=220)], forca=232, buracos=[(1800, 265, 200, 120), (1100, 1046, 300, 150)])]),
    dict(bg="banheiro", tensao=1.0,
         segs=[("N", "O celular vibra de novo na sua mão."), ("PAUSE", 0.3), ("N", "Celular do Gerson quer compartilhar uma foto."), ("PAUSE", 0.4),
               ("N", "A porta do banheiro."), ("PAUSE", 0.2), ("N", "Fechada."), ("PAUSE", 0.2), ("N", "Vista de fora."), ("PAUSE", 0.4),
               ("N", "E embaixo dela, / a fresta escura."), ("PAUSE", 0.5), ("N", "Você, do outro lado.")],
         cam=(2.0, 2.2, (0.3, 0.45), (0.3, 0.45)),
         celular=dict(t0="w:vibra", telas=[(0, "notif2"), ("w:porta-0.2", "foto:porta")]),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=170, pes=(0, "end+30")),
                 EUA(0.27, _fy(1130), [(0, "phone"), ("w:vibra", "flinch"), ("w:vibra+0.5", "phone_up")], h=760, prop="phone", mood="terrified"),
                 BREU([CEL_LUZ(2, r=260)], forca=232, buracos=[(1800, 265, 200, 120)])],
         punch=["w:outro"], sfx=["vibe@w:vibra", "sting@w:porta", "boom@w:outro"]),
    # ---------- CAPÍTULO 7: A MAÇANETA
    dict(bg="banheiro", tensao=1.0, music_off=True, chapter=("CAPÍTULO SETE", "A MAÇANETA"), clock_card=0.6, clock_text="00:40", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("PAUSE", 0.6), ("N", "A maçaneta começa a girar.")], hold=1.2,
         cam=(3.0, 3.2, (_fx(B.BA_MACANETA[0] - 40), _fy(B.BA_MACANETA[1] + 20)), (_fx(B.BA_MACANETA[0] - 40), _fy(B.BA_MACANETA[1] + 20))),
         actors=[dict(desenho="macaneta", chave=-1, giros=[("w:girar-0.3", "end")]),
                 BREU([], forca=225, buracos=[(1230, 680, 330, 90), (1800, 265, 200, 120)])],
         sfx=["macaneta@w:girar-0.3"]),
    dict(bg="banheiro", tensao=1.0, music_off=True,
         segs=[("N", "Devagar."), ("PAUSE", 0.4), ("N", "Até travar na chave."), ("PAUSE", 0.4), ("N", "Volta."), ("PAUSE", 0.6),
               ("N", "Gira de novo."), ("PAUSE", 0.5), ("N", "Trava.")], hold=0.4,
         cam=(3.0, 3.3, (_fx(B.BA_MACANETA[0] - 40), _fy(B.BA_MACANETA[1] + 20)), (_fx(B.BA_MACANETA[0] - 40), _fy(B.BA_MACANETA[1] + 20))),
         actors=[dict(desenho="macaneta", chave=-1, giros=[("w:Devagar", "w:Volta+0.4"), ("w:Gira", "w:Trava+0.5")]),
                 BREU([], forca=225, buracos=[(1230, 680, 330, 90), (1800, 265, 200, 120)])],
         sfx=["macaneta@w:Devagar", "macaneta@w:Gira"]),
    dict(bg="banheiro", tensao=1.0,
         segs=[("N", "Sem força."), ("PAUSE", 0.3), ("N", "Sem pressa."), ("PAUSE", 0.3), ("N", "Como quem tem a noite inteira."), ("PAUSE", 0.4),
               ("N", "Você escorrega até o chão / e abraça os joelhos.")],
         cam=(1.5, 1.8, (0.36, 0.5), (0.36, 0.58)),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=170, pes=(0, "end+30")),
                 EUA(0.27, _fy(1130), [(0, "phone_up"), ("w:escorrega", "abraca_joelhos")], h=760, prop="phone", prop_until="w:escorrega",
                     mood="terrified", levanta=("w:escorrega", -0.19 * 760)),
                 BREU([CEL_LUZ(2, r=280)], forca=228, buracos=[(1800, 265, 200, 120)])]),
    dict(bg="banheiro", tensao=1.0, music_off=True,
         segs=[("N", "A cantiga para."), ("PAUSE", 1.0), ("N", "Silêncio."), ("PAUSE", 0.8), ("N", "E então, / os passos."), ("PAUSE", 0.3),
               ("N", "Indo embora pelo corredor."), ("PAUSE", 0.3), ("N", "Pra sala.")],
         cam=(1.6, 1.6, (0.42, 0.7), (0.42, 0.7)),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=170, pes=(0, "w:passos")),
                 EUA(0.27, _fy(1130), [(0, "abraca_joelhos")], h=760, mood="terrified", lift=-0.19 * 760),
                 BREU([CEL_LUZ(2, r=240, dy=0.45)], forca=228, buracos=[(1800, 265, 200, 120), (1100, 1046, 300, 150)])],
         sfx=["steps@w:passos~w:sala+1.0"]),
    dict(bg="sala_escura", tensao=0.95, music_off=True,
         segs=[("N", "Lá longe, na sala, / o telefone da vó toca.")], hold=1.4,
         cam=(2.6, 2.9, (_fx(B.SA_FONE[0]), _fy(B.SA_FONE[1] - 80)), (_fx(B.SA_FONE[0]), _fy(B.SA_FONE[1] - 80))),
         pops=[("TRRRIM!", "w:toca", 0.8, 0.5)],
         actors=[dict(desenho="telefone", toca=("w:toca", "end+9")), BREU([], forca=210, buracos=[(B.SA_FONE[0], B.SA_FONE[1] - 60, 320, 110)])],
         sfx=["trrim@w:toca"]),
    dict(bg="sala_escura", tensao=1.0, music_off=True,
         segs=[("PAUSE", 1.0), ("N", "E alguém atende.")], hold=1.4,
         cam=(2.4, 2.4, (_fx(B.SA_FONE[0] + 60), _fy(B.SA_FONE[1] - 160)), (_fx(B.SA_FONE[0] + 60), _fy(B.SA_FONE[1] - 160))),
         actors=[dict(desenho="telefone", toca=(0, "w:atende"), sobe=("w:atende+0.2", "w:atende+1.6")),
                 BREU([], forca=210, buracos=[(B.SA_FONE[0], B.SA_FONE[1] - 60, 320, 110)])],
         sfx=["trrim@0~w:atende+0.1", "click@w:atende+0.3"]),
    dict(bg="sala_escura", tensao=1.0, music_off=True,
         segs=[("N", "Você não escuta o que ele diz."), ("PAUSE", 0.6), ("N", "Só escuta o fone sendo colocado de volta no gancho."), ("PAUSE", 0.3),
               ("N", "Bem devagar.")], hold=1.0,
         cam=(2.4, 2.6, (_fx(B.SA_FONE[0] + 60), _fy(B.SA_FONE[1] - 160)), (_fx(B.SA_FONE[0] + 40), _fy(B.SA_FONE[1] - 120))),
         actors=[dict(desenho="telefone", sobe=(0, 0.01), desce=("w:gancho", "w:devagar+1.2")),
                 BREU([], forca=210, buracos=[(B.SA_FONE[0], B.SA_FONE[1] - 60, 320, 110)])],
         sfx=["click@w:devagar+1.2"]),
    dict(bg="banheiro", tensao=1.0, music_off=True,
         segs=[("N", "Depois, nada."), ("PAUSE", 0.8), ("N", "Onze por cento.")], hold=0.6,
         cam=(1.8, 1.9, (0.33, 0.6), (0.33, 0.6)), bateria=dict(t0="w:Onze", pct=11, x=0.72),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=170),
                 EUA(0.27, _fy(1130), [(0, "abraca_joelhos")], h=760, mood="terrified", lift=-0.19 * 760),
                 BREU([CEL_LUZ(2, r=240, dy=0.45)], forca=228, buracos=[(1800, 265, 200, 120)])]),
    # ---------- CAPÍTULO 8: O TELEFONE
    dict(bg="banheiro", tensao=0.95, chapter=("CAPÍTULO OITO", "O TELEFONE"), clock_card=0.6, clock_text="01:10", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("N", "Você não sabe quanto tempo passa."), ("PAUSE", 0.3), ("N", "Mas o único telefone que funciona / tá na sala.")],
         cam=(1.6, 1.5, (0.33, 0.58), (0.33, 0.5)),
         actors=[dict(desenho="macaneta", chave=-1), dict(desenho="fresta", luz=170),
                 EUA(0.27, _fy(1130), [(0, "abraca_joelhos"), ("w:Mas", "phone_up")], h=760, mood="scared", lift=-0.19 * 760,
                     levanta=("w:Mas", 0.19 * 760), prop="phone", prop_from="w:Mas"),
                 BREU([CEL_LUZ(2, r=260)], forca=228, buracos=[(1800, 265, 200, 120)])]),
    dict(bg="banheiro", tensao=0.95, music_off=True,
         segs=[("N", "Você gira a chave do banheiro / um milímetro de cada vez."), ("PAUSE", 0.6), ("N", "Clec.")], hold=0.4,
         cam=(3.6, 3.6, (_fx(B.BA_CHAVE[0] - 20), _fy(B.BA_CHAVE[1] - 30)), (_fx(B.BA_CHAVE[0] - 20), _fy(B.BA_CHAVE[1] - 30))),
         pops=[("CLEC.", "w:Clec", _fx(1250), _fy(600))],
         actors=[dict(desenho="macaneta", chave=-1), BREU([], forca=215, buracos=[(1230, 690, 330, 80)])],
         sfx=["lock@w:Clec"]),
    dict(bg="corredor", tensao=1.0, dark=0.1, music_off=True,
         segs=[("N", "O corredor tá escuro."), ("PAUSE", 0.4), ("N", "O casaco no cabideiro..."), ("PAUSE", 0.6), ("N", "Você não olha.")],
         cam=(1.1, 1.25, (0.5, 0.5), (0.52, 0.5)),
         actors=[ACT(EU, 0.3, 1.32, 1250, [(0, "phone")], costas=True, mood="scared"),
                 BREU([dict(ator=0, dx=0.05, dy=0.55, r=300, amin=90, chama=False, cor=(140, 180, 255), brilho=0.15)], forca=232, buracos=[CORR_JAN])],
         sfx=["heartbeat@0"]),
    dict(bg="sala_escura", tensao=0.95, music_off=True,
         segs=[("N", "A sala."), ("PAUSE", 0.3), ("N", "O telefone bege, em cima do aparador."), ("PAUSE", 0.3), ("N", "Você tira do gancho."),
               ("PAUSE", 0.6), ("N", "Tem linha.")],
         cam=(1.6, 2.0, (0.68, 0.6), (0.72, 0.62)),
         actors=[dict(desenho="telefone", fora=("w:tira+0.2", "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha"), ("w:tira+0.2", "agacha_fone")], lift=-0.19 * EH, prop="phone", prop_until="w:tira+0.2",
                     mood="terrified", look=0.3),
                 dict(desenho="vulto_estante", de=0, forca=0.0),
                 BREU([CEL_LUZ(1, dy=0.45, r=300)], forca=218, buracos=[(B.SA_FONE[0], B.SA_FONE[1] - 60, 240, 120)])],
         sfx=["click@w:tira+0.2"]),
    dict(bg="sala_escura", tensao=1.0, music_off=True,
         segs=[("N", "Um..."), ("PAUSE", 0.9), ("N", "nove..."), ("PAUSE", 1.3), ("N", "zero.")], hold=1.2,
         cam=(4.0, 4.0, (_fx(B.SA_FONE[0]), _fy(B.SA_FONE[1] - 30)), (_fx(B.SA_FONE[0]), _fy(B.SA_FONE[1] - 30))),
         actors=[dict(desenho="telefone", fora=(0, "end+99"), disca=[("w:Um", 1), ("w:nove", 9), ("w:zero", 0)]),
                 BREU([], forca=200, buracos=[(B.SA_FONE[0], B.SA_FONE[1] - 40, 260, 70)])],
         sfx=["disco1@w:Um", "disco9@w:nove", "disco0@w:zero"]),
    dict(bg="sala_escura", tensao=0.95,
         segs=[("A", "Polícia Militar."), ("PAUSE", 0.4), ("N", "Você fala sussurrando."), ("PAUSE", 0.2), ("N", "O endereço."), ("PAUSE", 0.2),
               ("N", "O nome do Seu Gerson."), ("PAUSE", 0.3), ("V", "[whispers] Tem alguém dentro da minha casa."), ("PAUSE", 0.4),
               ("A", "Fica na linha. / A viatura tá a caminho.")],
         cam=(2.2, 2.3, (0.72, 0.56), (0.72, 0.56)),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", talk_voice="V", look=0.3),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=218)]),
    dict(bg="sala_escura", tensao=1.0, music_off=True,
         segs=[("N", "E o seu celular vibra no bolso."), ("PAUSE", 0.4), ("N", "Você não quer olhar."), ("PAUSE", 0.6), ("N", "Você olha.")],
         cam=(2.2, 2.5, (0.72, 0.56), (0.72, 0.56)), punch=["w:vibra"],
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", look=0.3),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=218)],
         sfx=["vibe@w:vibra"]),
    dict(bg="sala_escura", tensao=1.0, music_off=True,
         segs=[("N", "Celular do Gerson quer compartilhar uma foto."), ("PAUSE", 0.4), ("N", "É você."), ("PAUSE", 0.3), ("N", "Agora."), ("PAUSE", 0.3),
               ("N", "Agachado na sala, / com o telefone no ouvido."), ("PAUSE", 0.4), ("N", "Tirada de cima."), ("PAUSE", 0.7), ("N", "Do alto.")],
         cam=(1.8, 1.8, (0.6, 0.56), (0.6, 0.56)),
         celular=dict(t0=0, telas=[(0, "notif3"), ("w:você", "foto:cima")], x=0.3),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", look=-0.5),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=218)],
         punch=["w:alto"], sfx=["sting@w:cima", "boom@w:alto"]),
    dict(bg="sala_escura", tensao=1.0, music_off=True,
         segs=[("PAUSE", 0.6), ("N", "Do topo da estante.")], hold=2.0,
         cam=(1.8, 2.4, (0.72, 0.56), (_fx(2110), _fy(260))),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", look=-0.5),
                 dict(desenho="vulto_estante", de="w:topo", forca=0.9),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=200, buracos=[(2110, 180, 260, 150)])],
         sfx=["sting@w:topo", "heartbeat@w:estante"]),
    # ---------- CAPÍTULO 9: A SIRENE
    dict(bg="sala_escura", tensao=1.0, chapter=("CAPÍTULO NOVE", "A SIRENE"), clock_card=0.6, clock_text="01:17", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("N", "Você não se mexe."), ("PAUSE", 0.4), ("N", "E pela primeira vez, / você escuta, / bem atrás de você, / uma respiração que não é a sua.")],
         cam=(1.4, 1.55, (0.8, 0.42), (0.8, 0.42)),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", noblink=True, look=-0.3),
                 dict(desenho="vulto_estante", de=-5, forca=0.9),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=200, buracos=[(2110, 180, 260, 150)])],
         sfx=["respira@w:respiração", "heartbeat@0"]),
    dict(bg="sala_escura", tensao=1.0, music_off=True,
         segs=[("N", "Lenta."), ("PAUSE", 0.7), ("N", "Curta."), ("PAUSE", 0.7), ("N", "Perto.")], hold=0.8,
         cam=(2.6, 2.8, (_fx(1660), _fy(790)), (_fx(1660), _fy(790))),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", noblink=True, look=-0.3),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=210)],
         sfx=["respira@0"]),
    dict(bg="sala_escura", tensao=1.0,
         segs=[("N", "Lá longe, / uma sirene."), ("PAUSE", 0.6), ("N", "A respiração atrás de você para.")], hold=0.5,
         cam=(1.4, 1.5, (0.8, 0.42), (0.8, 0.42)),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", look=-0.3),
                 dict(desenho="vulto_estante", de=-5, forca=0.9),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=200, buracos=[(2110, 180, 260, 150)])],
         sfx=["respira@0~w:para", "sirene@w:sirene"]),
    dict(bg="sala_escura", tensao=1.0,
         segs=[("N", "A sirene fica mais alta."), ("PAUSE", 0.3), ("N", "A luz vermelha e azul invade a sala / pelas frestas da cortina.")],
         cam=(1.2, 1.3, (0.6, 0.5), (0.62, 0.5)),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", look=-0.3),
                 dict(desenho="vulto_estante", de=-5, forca=0.9, some="w:invade"),
                 BREU([CEL_LUZ(1, dy=0.45, r=320)], forca=200),
                 dict(desenho="viatura", de="w:luz", pontos=[(295, 465, 300), (900, 600, 260), (1300, 300, 300)], faixas=True)],
         sfx=["sirene@0"]),
    dict(bg="sala_escura", tensao=1.0,
         segs=[("N", "Um baque na cozinha."), ("PAUSE", 0.3), ("N", "A porta dos fundos batendo contra a parede."), ("PAUSE", 0.3),
               ("N", "Passos no quintal, / no mato, / no muro.")],
         cam=(2.4, 2.4, (_fx(2110), _fy(330)), (_fx(2110), _fy(330))), punch=["w:baque"],
         actors=[BREU([], forca=190),
                 dict(desenho="viatura", de=-5, pontos=[(1700, 400, 300), (2200, 300, 260)], faixas=True)],
         sfx=["sirene@0", "bate@w:baque", "mato@w:Passos"]),
    dict(bg="sala_escura", tensao=0.9,
         segs=[("N", "E silêncio."), ("PAUSE", 1.0), ("R", "Polícia!")], hold=0.6,
         cam=(1.6, 1.7, (_fx(750), _fy(620)), (_fx(750), _fy(620))),
         pops=[("TUM TUM TUM", "pause+0.2", _fx(750), _fy(420))],
         actors=[BREU([], forca=200), dict(desenho="viatura", de=-5, pontos=[(295, 465, 300), (750, 500, 300)])],
         fx=dict(shake=("pause+0.2", "pause+0.9")), sfx=["knock3@pause+0.2"]),
    dict(bg="sala_escura", tensao=0.7,
         segs=[("N", "É o soldado Ribeiro."), ("PAUSE", 0.2), ("N", "Novo, / cansado, / com o colete torto."), ("PAUSE", 0.3),
               ("N", "Ele te acha encolhido no chão da sala, / ainda segurando o telefone.")],
         cam=(1.2, 1.4, (0.5, 0.52), (0.6, 0.54)), tags=[("SD. RIBEIRO", 0, "w:Ribeiro")],
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 ACT(RIBEIRO, 0.33, SA_Y, 740, [(0, "phone")], prop="lanterna", walk=(0, "w:torto", 0.33, 0.55), mood="worried"),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="terrified", look=-0.6),
                 BREU([dict(ator=1, dx=0.4, dy=0.6, r=620, amin=40, chama=False, cor=(230, 240, 255), brilho=0.25)], forca=190),
                 dict(desenho="viatura", de=-5, pontos=[(295, 465, 300), (750, 500, 300)])],
         sfx=["fecha@0.1"]),
    dict(bg="sala_escura", tensao=0.6,
         segs=[("N", "Do outro lado da linha, / a atendente ainda tá falando."), ("PAUSE", 0.3), ("A", "Alô? / Você tá aí?")],
         cam=(2.4, 2.6, (0.72, 0.56), (0.72, 0.56)),
         actors=[dict(desenho="telefone", fora=(0, "end+99")),
                 EUA(_fx(1640), SA_Y, [(0, "agacha_fone")], lift=-0.19 * EH, prop="fone", mood="sad", look=-0.6),
                 BREU([dict(pos=(1300, 700), r=700, amin=40, chama=False, cor=(230, 240, 255), brilho=0.15)], forca=180),
                 dict(desenho="viatura", de=-5, pontos=[(1500, 500, 300)])]),
    # ---------- CAPÍTULO 10: O BILHETE
    dict(bg="portao", tensao=0.5, chapter=("CAPÍTULO DEZ", "O BILHETE"), clock_card=0.6, clock_text="02:00", clock_x=0.1, clock_y=262, clock_s=0.45,
         segs=[("N", "Os policiais revistam a sua casa inteira."), ("PAUSE", 0.4), ("N", "Ninguém.")],
         cam=(1.1, 1.2, (0.5, 0.5), (0.5, 0.52)),
         actors=[dict(desenho="carro_pm", pos=(1260, 870)), GRADE,
                 EUA(0.42, _fy(1180), [(0, "stand")], mood="sad"), dict(desenho="cobertor", ator=2),
                 dict(desenho="viatura", de=-5, pontos=[(1700, 700, 380), (600, 700, 300)])]),
    dict(bg="portao", tensao=0.5,
         segs=[("N", "Depois atravessam a rua / até a casa de muro amarelo.")],
         cam=(1.6, 1.7, (0.55, 0.45), (0.55, 0.42)),
         actors=[dict(desenho="carro_pm", pos=(1260, 870)),
                 ACT(RIBEIRO, 0.45, _fy(870), 420, [(0, "phone")], prop="lanterna", walk=(0.2, "end", 0.45, 0.52)),
                 ACT(VIZ1, 0.4, _fy(870), 420, [(0, "stand")], walk=(0.4, "end", 0.4, 0.47), escuro=0.3),
                 GRADE, dict(desenho="viatura", de=-5, pontos=[(1700, 700, 380)])]),
    dict(bg="portao", tensao=0.3,
         segs=[("N", "Você fica no portão, / enrolado num cobertor, / com a bala de hortelã do Seu Gerson ainda no bolso.")],
         cam=(2.1, 2.3, (0.43, 0.6), (0.43, 0.6)),
         actors=[dict(desenho="carro_pm", pos=(1260, 870)), GRADE,
                 EUA(0.42, _fy(1180), [(0, "stand"), ("w:bala", "phone")], mood="sad", prop="bala", prop_from="w:bala", look=0.2),
                 dict(desenho="cobertor", ator=2), dict(desenho="viatura", de=-5, pontos=[(1700, 700, 380)])]),
    dict(bg="portao", tensao=0.4,
         segs=[("N", "Quando o soldado Ribeiro volta, / ele tá com um papel dentro de um saquinho plástico."), ("PAUSE", 0.3),
               ("N", "A letra tremida do Seu Gerson."), ("PAUSE", 0.2), ("N", "Tava em cima da mesa, / do lado de duas xícaras de café.")],
         cam=(1.6, 1.8, (0.5, 0.56), (0.52, 0.56)),
         actors=[dict(desenho="carro_pm", pos=(1260, 870)),
                 ACT(RIBEIRO, 0.58, _fy(B.PO_RUA), 560, [(0, "phone")], prop="bilhete", mood="sad"), GRADE,
                 EUA(0.42, _fy(1180), [(0, "stand")], mood="sad", look=0.5), dict(desenho="cobertor", ator=3),
                 dict(desenho="viatura", de=-5, pontos=[(1700, 700, 380)])]),
    dict(bg="portao", tensao=0.5, dark=0.55, triste=True, nocap=False,
         segs=[("G", "Caso aconteça alguma coisa comigo:"), ("PAUSE", 0.3), ("G", "o louco que fugiu do CAPS é o meu filho."), ("PAUSE", 0.3),
               ("G", "Ele veio aqui em casa muito transtornado."), ("PAUSE", 0.3),
               ("G", "Eu servi um café pra tentar acalmar ele, / e quando voltei da cozinha, ele tinha sumido.")],
         cam=(1.2, 1.25, (0.5, 0.5), (0.5, 0.5)),
         bilhete=dict(t0=0, linhas=[("Caso aconteça alguma coisa comigo:", 0), ("o louco que fugiu do CAPS é o meu filho.", "w:louco"),
                                    ("Ele veio aqui em casa muito transtornado.", "w:veio"), ("Eu servi um café pra tentar acalmar ele,", "w:servi"),
                                    ("e quando voltei da cozinha, ele tinha sumido.", "w:quando")]),
         actors=[dict(desenho="carro_pm", pos=(1260, 870)), GRADE]),
    dict(bg="portao", tensao=0.5, dark=0.55, triste=True,
         segs=[("G", "Na hora, / lembrei da criança da Márcia, / que tá sozinha em casa."), ("PAUSE", 0.3), ("G", "Vou lá ficar com ela."), ("PAUSE", 0.5),
               ("G", "Se acontecer alguma coisa comigo,"), ("PAUSE", 0.4), ("G", "foi o meu filho.")], hold=0.8,
         cam=(1.25, 1.3, (0.5, 0.5), (0.5, 0.5)),
         bilhete=dict(t0=-1, linhas=[("Caso aconteça alguma coisa comigo:", -1), ("o louco que fugiu do CAPS é o meu filho.", -1),
                                     ("Ele veio aqui em casa muito transtornado.", -1), ("Eu servi um café pra tentar acalmar ele,", -1),
                                     ("e quando voltei da cozinha, ele tinha sumido.", -1), ("Na hora, lembrei da criança da Márcia,", "w:lembrei"),
                                     ("que tá sozinha em casa. Vou lá ficar com ela.", "w:Vou"), ("Se acontecer alguma coisa comigo,", "w:Se"),
                                     ("FOI O MEU FILHO.", "w:foi")]),
         actors=[dict(desenho="carro_pm", pos=(1260, 870)), GRADE]),
    dict(bg="portao", tensao=0.2, triste=True,
         segs=[("N", "Ele não foi até a sua casa com medo do escuro."), ("PAUSE", 0.8), ("N", "Ele foi te proteger.")], hold=1.0,
         cam=(2.4, 2.7, (0.42, 0.62), (0.42, 0.6)),
         actors=[dict(desenho="carro_pm", pos=(1260, 870)), GRADE,
                 EUA(0.42, _fy(1180), [(0, "phone")], mood="sad", prop="bala", look=0.0), dict(desenho="cobertor", ator=2),
                 dict(desenho="viatura", de=-5, pontos=[(1700, 700, 380)], forca=0.5)]),
    # ---------- CAPÍTULO 11: O NOTICIÁRIO (de manhã)
    dict(bg="sala_dia", tensao=0.2, triste=True, chapter=("CAPÍTULO ONZE", "O NOTICIÁRIO"),
         segs=[("J", "O aposentado Gerson Almeida, de setenta e nove anos, / foi encontrado sem vida na manhã de hoje, / num terreno baldio do bairro.")],
         cam=(3.2, 3.2, (_fx(2111), _fy(560)), (_fx(2111), _fy(560))), cams=[("w:terreno", (1.3, (0.56, 0.56)))],
         actors=[dict(desenho="tv", linhas=[(0, "IDOSO DE 79 ANOS É ENCONTRADO SEM VIDA")]),
                 ACT(MAE, _fx(1060), _fy(860 + 0.255 * MH), MH, [(0, "senta_frente")], mood="sad", look=1.0),
                 ACT(EU, _fx(1380), _fy(860 + 0.255 * EH), EH, [(0, "senta_frente")], mood="sad", look=1.0), MESINHA_D]),
    dict(bg="sala_dia", tensao=0.2, triste=True,
         segs=[("J", "O filho dele, / que fugiu do CAPS na noite de ontem, / segue desaparecido.")],
         cam=(1.4, 1.5, (0.62, 0.56), (0.62, 0.56)),
         actors=[dict(desenho="tv", linhas=[(0, "FILHO QUE FUGIU DO CAPS SEGUE DESAPARECIDO")]),
                 ACT(MAE, _fx(1060), _fy(860 + 0.255 * MH), MH, [(0, "senta_frente")], mood="sad", look=1.0),
                 ACT(EU, _fx(1380), _fy(860 + 0.255 * EH), EH, [(0, "senta_frente")], mood="sad", look=1.0), MESINHA_D]),
    dict(bg="sala_dia", tensao=0.3, triste=True,
         segs=[("N", "Sua mãe desliga a TV."), ("PAUSE", 0.6), ("N", "E fica um tempo olhando pro telefone bege.")], hold=1.0,
         cam=(1.5, 1.9, (0.6, 0.56), (_fx(1500), _fy(720))),
         actors=[dict(desenho="tv", linhas=[(0, "FILHO QUE FUGIU DO CAPS SEGUE DESAPARECIDO")], desliga="w:TV-0.2"),
                 dict(desenho="telefone"),
                 ACT(MAE, _fx(1060), _fy(860 + 0.255 * MH), MH, [(0, "senta_frente")], mood="sad", look=1.0, looks=[("w:olhando", 0.7)]),
                 ACT(EU, _fx(1380), _fy(860 + 0.255 * EH), EH, [(0, "senta_frente")], mood="sad", look=-0.3), MESINHA_D]),
    # ---------- CAPÍTULO 12: O VELÓRIO
    dict(bg="capela", tensao=0.1, triste=True, chapter=("CAPÍTULO DOZE", "O VELÓRIO"),
         segs=[("N", "No velório, / as orquídeas da dona Lourdes cercam o caixão."), ("PAUSE", 0.4),
               ("N", "Alguém colocou a lanterninha de manivela em cima dele.")],
         cam=(1.2, 1.3, (0.5, 0.55), (0.5, 0.55)), cams=[("w:Alguém", (3.2, (_fx((B.CP_CAIXAO[0] + B.CP_CAIXAO[1]) / 2 + 60), _fy(B.CP_CAIXAO[2] - 60))))],
         actors=[ACT(VIZ1, 0.8, _fy(1120), 700, [(0, "stand")], mood="sad"), ACT(VIZ3, 0.88, _fy(1130), 660, [(0, "stand")], mood="sad"),
                 ACT(VIZ2, 0.16, _fy(1130), 690, [(0, "stand")], mood="sad")]),
    dict(bg="capela", tensao=0.1, triste=True,
         segs=[("N", "Sua mãe segura a sua mão o tempo inteiro.")], hold=0.6,
         cam=(2.0, 2.1, (0.33, 0.6), (0.33, 0.6)),
         actors=[ACT(MAE, 0.28, _fy(1180), MH, [(0, "hold_hand")], mood="sad", look=0.4),
                 ACT(EU, 0.37, _fy(1190), EH, [(0, "hold_hand")], mood="sad", flip=True, look=-0.2),
                 ACT(VIZ2, 0.16, _fy(1130), 690, [(0, "stand")], mood="sad")]),
    dict(bg="capela", tensao=0.1, triste=True,
         segs=[("N", "O soldado Ribeiro aparece de farda, / tira o quepe / e fica lá no fundo.")],
         cam=(1.8, 1.9, (0.82, 0.55), (0.82, 0.55)),
         actors=[ACT(RIBEIRO_QUEPE, 0.86, _fy(1080), 640, [(0, "stand")], mood="sad", some="w:quepe"),
                 ACT(RIBEIRO_FARDA, 0.86, _fy(1080), 640, [(0, "stand"), ("w:quepe", "cabeca_baixa")], mood="sad", de="w:quepe"),
                 ACT(VIZ1, 0.72, _fy(1120), 700, [(0, "stand")], mood="sad")]),
    dict(bg="capela", tensao=0.1, triste=True,
         segs=[("N", "Até o professor Gabriel foi."), ("PAUSE", 0.3), ("N", "E antes de ir embora, / passou por você e disse baixinho:"), ("PAUSE", 0.3),
               ("S", "A sua prova pode esperar.")], hold=0.6,
         cam=(1.5, 1.7, (0.36, 0.58), (0.4, 0.58)), tags=[("PROF. GABRIEL", 2, "w:Gabriel")],
         actors=[ACT(MAE, 0.28, _fy(1180), MH, [(0, "hold_hand")], mood="sad", look=0.4),
                 ACT(EU, 0.37, _fy(1190), EH, [(0, "stand")], mood="sad", look=0.6),
                 ACT(GABRIEL, 0.62, _fy(1170), 730, [(0, "stand")], walk=("w:passou", "w:baixinho", 0.62, 0.48), mood="sad", talk_voice="S", look=-0.6)]),
    dict(bg="capela", tensao=0.1, triste=True,
         segs=[("N", "Você coloca a bala de hortelã do Seu Gerson / do lado da lanterna.")], hold=0.8,
         cam=(2.2, 2.4, (_fx(1160), _fy(720)), (_fx(1160), _fy(700))),
         actors=[dict(desenho="bala_caixao", de="w:lado"),
                 ACT(EU, _fx(1020), _fy(1180), EH, [(0, "reach")], mood="sad", prop="bala", prop_until="w:lado", look=0.4)]),
    dict(bg="capela", tensao=0.1, triste=True, end_fade=True,
         segs=[("N", "E pela primeira vez desde aquela noite, / você chora.")], hold=2.5,
         cam=(2.4, 1.15, (_fx(900), _fy(720)), (0.5, 0.55)),
         actors=[dict(desenho="bala_caixao", de=-1),
                 ACT(MAE, _fx(780), _fy(1180), MH, [(0, "hug")], mood="sad", look=0.5),
                 ACT(EU, _fx(940), _fy(1190), EH, [(0, "cabeca_baixa"), ("w:chora", "chora")], mood="sad", moods=[("w:chora", "sad")]),
                 dict(desenho="lagrimas", ator=2, de="w:chora"),
                 ACT(VIZ1, 0.8, _fy(1120), 700, [(0, "stand")], mood="sad"), ACT(VIZ3, 0.88, _fy(1130), 660, [(0, "stand")], mood="sad"),
                 ACT(VIZ2, 0.14, _fy(1130), 690, [(0, "stand")], mood="sad"),
                 ACT(RIBEIRO_FARDA, 0.7, _fy(1080), 600, [(0, "cabeca_baixa")], mood="sad")]),
    # ---------- FECHAMENTO
    dict(bg="portao", tensao=0.2, cta=True, pergunta="VOCÊ TERIA ABERTO?",
         segs=[("N", "Se o Seu Gerson também conquistou você, / deixa o seu like / e me conta aqui embaixo:"), ("PAUSE", 0.3),
               ("N", "você teria aberto o portão pra ele?")], hold=0.8,
         cam=(1.3, 1.35, (0.55, 0.36), (0.55, 0.36)),
         actors=[GER(0.56, _fy(B.PO_RUA), [(0, "phone"), ("w:like", "wave")], h=560, prop="manivela", mood="happy", look=-0.2), GRADE,
                 BREU([dict(ator=0, dx=0.2, dy=0.6, r=300, amin=60, chama=False, cor=(255, 230, 160), brilho=0.3)], forca=100)]),
    dict(bg="quarto_mae", tensao=0.6, end_fade=True,
         segs=[("N", "E hoje, / antes de dormir, / confere se a janela tá fechada.")], hold=1.8,
         cam=(1.2, 2.6, (0.5, 0.5), (_fx(1760), _fy(470))),
         actors=[BREU([], forca=200, buracos=[(1760, 465, 300, 90)])],
         sfx=["clac@end-1.4"]),
]

# título depois do "sem serviço" e capítulo 1 na cena do silêncio
SHOTS.insert(10, dict(title=True, dur=2.6, tensao=0.6))
SHOTS[11].update(chapter=("CAPÍTULO UM", "A VELA"), clock_card=0.4, clock_text="23:52", clock_x=0.1, clock_y=262, clock_s=0.45)
SHOTS += SHOTS_RESTO


# ------------------------------------------------------------------ narração (voz do Colab, ou edge-tts só para conferência)
_VOZIDX = None
USO = {"colab": 0, "edge": 0}


def _nk(t):
    return re.sub(r"\s+", " ", t).strip().lower()


def voz_index():
    global _VOZIDX
    if _VOZIDX is None:
        _VOZIDX = {}
        for root, _dirs, files in os.walk(VOZ):
            if "indice.json" in files and os.path.basename(root) == VOZ_NIVEL:
                for e in json.load(open(os.path.join(root, "indice.json"), encoding="utf-8")):
                    if "chave" in e:
                        _VOZIDX[(e["voz"], _nk(e["texto"]))] = os.path.join(root, "segs", f"cb_{e['chave']}")
    return _VOZIDX


async def _tts(text, voice, rate, pitch, mp3, js):
    import edge_tts
    com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append([ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]])
    json.dump(words, open(js, "w", encoding="utf-8"), ensure_ascii=False)


def _wav(path):
    with wave.open(path) as w:
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if sr != SR:
        data = np.interp(np.arange(int(len(data) * SR / sr)) * sr / SR, np.arange(len(data)), data).astype(np.float32)
    return data


def _soma(v, d, unid):
    n = int(re.sub(r"[^-\d]", "", v) or 0) + d
    return f"{n:+d}{unid}"


def _el_chave():
    pasta = os.path.join(HERE, "..", "testes_voz", "elevenlabs")
    for nome in (".chave_elevenlabs", ".chave_elevenlabs.txt"):
        p = os.path.join(pasta, nome)
        if os.path.exists(p):
            k = open(p, encoding="utf-8-sig").read().strip()
            if k:
                return k
    return os.environ.get("ELEVENLABS_API_KEY", "")


def _palavras_el(al):
    """palavras e tempos a partir do alinhamento por caractere do ElevenLabs (ignora marcações [entre colchetes])"""
    out, cur, ini, fim, tag = [], "", None, None, False
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch == "[":
            tag = True
        if tag:
            if ch == "]":
                tag = False
            continue
        if ch.isspace():
            if cur.strip(".,;:!?…\"“”()-"):
                out.append([ini, fim, cur.strip(".,;:!?…\"“”()")])
            cur, ini = "", None
            continue
        if ini is None:
            ini = s
        cur += ch
        fim = e
    if cur.strip(".,;:!?…\"“”()-"):
        out.append([ini, fim, cur.strip(".,;:!?…\"“”()")])
    return out


def tts_el(vk, text):
    import requests
    vid, ajustes = EL_VOZES[vk]
    key = hashlib.md5((vid + json.dumps(ajustes, sort_keys=True) + EL_MODELO + text).encode()).hexdigest()[:10]
    mp3, js, wav = (os.path.join(VOZDIR, f"el_{key}.{e}") for e in ("mp3", "json", "wav"))
    if not os.path.exists(wav):
        chave = _el_chave()
        if not chave:
            raise RuntimeError("sem chave do ElevenLabs")
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128"
        corpo = {"text": text, "model_id": EL_MODELO, "language_code": "pt", "voice_settings": ajustes}
        for k in range(3):
            r = requests.post(url, headers={"xi-api-key": chave, "Content-Type": "application/json"}, json=corpo, timeout=180)
            if r.ok:
                break
            if k == 2 or r.status_code in (400, 401, 402, 403, 422):
                raise RuntimeError(f"ElevenLabs {r.status_code}: {r.text[:200]}")
        d = r.json()
        open(mp3, "wb").write(base64.b64decode(d["audio_base64"]))
        al = d.get("alignment") or d.get("normalized_alignment") or {"characters": [], "character_start_times_seconds": [],
                                                                     "character_end_times_seconds": []}
        pal = [w for w in _palavras_el(al) if not re.fullmatch(r"(?i)(ha|he|hi|rs)+h?", w[2])]   # risada não vira legenda
        json.dump(pal, open(js, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", str(SR), "-ac", "1", wav], check=True)
    data = _wav(wav)
    env = np.abs(data) > 0.01
    if env.any():
        data = data[: min(len(data), np.nonzero(env)[0][-1] + int(0.08 * SR))]
    return data, json.load(open(js, encoding="utf-8"))


def tts(vk, text, enf=False):
    if USAR_EL and vk in EL_VOZES:
        USO["colab"] += 1
        return tts_el(vk, text)
    base = voz_index().get((vk, _nk(text))) if USAR_COLAB else None
    if base and os.path.exists(base + ".wav"):
        USO["colab"] += 1
        return _wav(base + ".wav"), json.load(open(base + ".json", encoding="utf-8"))
    USO["edge"] += 1
    voice, rate, pitch = VOICES[vk]
    if enf:
        dr, dp = {True: ENFASE, "frase": ENFASE_FRASE}.get(enf, ENFASE_LEVE)
        rate, pitch = _soma(rate, dr, "%"), _soma(pitch, dp, "Hz")
    key = hashlib.md5((voice + rate + pitch + text).encode()).hexdigest()[:10]
    mp3, js, wav = (os.path.join(VOZDIR, f"vo_{key}.{e}") for e in ("mp3", "json", "wav"))
    if not os.path.exists(wav):
        for k in range(4):
            try:
                asyncio.run(_tts(text, voice, rate, pitch, mp3, js)); break
            except Exception:
                if k == 3:
                    raise
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", str(SR), "-ac", "1", wav], check=True)
    data = _wav(wav)
    env = np.abs(data) > 0.01
    if env.any():
        data = data[: min(len(data), np.nonzero(env)[0][-1] + int(0.06 * SR))]
    return data, json.load(open(js, encoding="utf-8"))


def expand(seg):
    """quebra uma fala do roteiro (com / e **) nos mesmos pedaços e pausas do Colab"""
    if seg[0] == "PAUSE":
        return [(seg[0], seg[1], False)]
    out = []
    for t, enf, _tipo in pedacos(seg[1]):
        if t == "/":
            out.append(("PAUSE", RESPIRO, False))
            continue
        if enf is True and out and out[-1][0] != "PAUSE":
            out.append(("PAUSE", PRE_ENFASE, False))
        out.append((seg[0], t, enf))
    return out


def marcar_fim_de_frase(text, ws):
    """a edge-tts tira a pontuação das palavras; marca (w[4]=True) a palavra que fecha frase/vírgula no texto,
    para a legenda não juntar o fim de uma frase com o começo da próxima"""
    if not ws:
        return
    toks, j, resto, ult = text.split(), 0, "", ""
    for w in ws:
        nw = norm(w[2])
        while nw:
            if not resto:
                if j >= len(toks):
                    break
                ult = toks[j]
                resto = norm(ult)
                j += 1
            k = resto.find(nw)
            if k >= 0:
                resto = resto[k + len(nw):]
                break
            resto = ""
        if not resto and ult[-1:] in ".?!…:,;":
            w[4] = True
    ws[-1][4] = True


def plan():
    t = 0.0
    for i, sh in enumerate(SHOTS):
        sh["i"] = i
        sh["words"], sh["vo"], sh["pauses"] = [], [], []
        if not sh.get("title"):
            off = LEAD
            last_voice = False
            for seg in sh["segs"]:
                for vk, text, enf in expand(seg):
                    if vk == "PAUSE":
                        if last_voice:
                            off -= GAPSEG
                        sh["pauses"].append((off, off + text))
                        off += text
                        last_voice = False
                        continue
                    data, words = tts(vk, text, enf)
                    sh["vo"].append((off, vk, data))
                    ws = [[a + off, b + off, w, vk, False] for a, b, w in words]
                    marcar_fim_de_frase(text, ws)
                    sh["words"] += ws
                    off += len(data) / SR + GAPSEG
                    last_voice = True
            sh["dur"] = off - (GAPSEG if last_voice else 0) + TAIL + (0.9 if sh.get("end_fade") else 0) + sh.get("hold", 0.0)
        sh["nframes"] = int(round(sh["dur"] * FPS))
        sh["dur"] = sh["nframes"] / FPS
        sh["start"] = t
        t += sh["dur"]
    return t


def norm(w):
    return re.sub(r"[^\wÀ-ú]", "", w.lower())


def cue(sh, c):
    """tempo: número | 'end[-s]' | 'w:palavra[+/-s]' | 'pause[+/-s]'"""
    if isinstance(c, (int, float)):
        return float(c)
    m = re.match(r"^(end|pause|w:([^+\-]+))([+\-][\d.]+)?$", c)
    if not m:
        raise ValueError(c)
    off = float(m.group(3) or 0)
    if m.group(1) == "end":
        return sh["dur"] + off
    if m.group(1) == "pause":
        return sh["pauses"][0][0] + off
    target = norm(m.group(2))
    for w in sh["words"]:
        if norm(w[2]) == target:
            return w[0] + off
    raise ValueError(f"palavra '{target}' não encontrada na cena {sh['i']}")


# ------------------------------------------------------------------ utilidades de desenho
_cache = {}


def bg_img(name, dark=0.0):
    key = ("bg", name, dark)
    if key not in _cache:
        im = Image.open(os.path.join(BG, name + ".png")).convert("RGB")
        if im.size != (WW, WH):
            im = im.resize((WW, WH), Image.LANCZOS)
        if dark:
            im = Image.fromarray((np.asarray(im, np.float32) * (1 - dark)).astype(np.uint8))
        _cache[key] = im.convert("RGBA")
    return _cache[key]


def glow_sprite(r, color):
    key = ("glow", int(r), color)
    if key not in _cache:
        g = Image.new("RGBA", (int(r * 2), int(r * 2)), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((r * 0.35, r * 0.35, r * 1.65, r * 1.65), fill=color + (255,))
        _cache[key] = g.filter(ImageFilter.GaussianBlur(r * 0.3))
    return _cache[key]


def paste_center(base, im, cx, cy, alpha=1.0, scale=1.0, rot=0.0):
    if alpha <= 0.01:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def text_img(text, f, fill, shadow=True, stroke=0, glow=None):
    key = ("txt", text, f.path, f.size, fill, shadow, stroke, glow)
    if key not in _cache:
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        l, t, r, b = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
        pad = int(f.size * 0.6)
        im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
        if glow:
            gl = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(gl).text((pad - l, pad - t), text, font=f, fill=glow + (170,), stroke_width=stroke + int(f.size * 0.07), stroke_fill=glow + (170,))
            im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(f.size * 0.18)))
        if shadow:
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).text((pad - l + f.size * 0.04, pad - t + f.size * 0.07), text, font=f, fill=(0, 0, 0, 230),
                                    stroke_width=stroke + int(f.size * 0.05), stroke_fill=(0, 0, 0, 230))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(f.size * 0.07)))
        ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(10, 8, 8))
        _cache[key] = im
    return _cache[key]


def vignette():
    if "vig" not in _cache:
        yy, xx = np.mgrid[0:OH, 0:OW]
        d = np.sqrt(((xx - OW / 2) / (OW / 2)) ** 2 + ((yy - OH / 2) / (OH / 2)) ** 2) / math.sqrt(2)
        v = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
        v.putalpha(Image.fromarray((np.clip(d, 0, 1) ** 2.0 * 215).astype(np.uint8)))
        _cache["vig"] = v
    return _cache["vig"]



# ------------------------------------------------------------------ elementos animados do ep. 4
def clock_card(fr, sh, t):
    t0 = cue(sh, sh["clock_card"]) - 0.1
    if t < t0:
        return
    k = ease((t - t0) / 0.2)
    flick = 0.55 if (t - t0) < 0.5 and int((t - t0) * 20) % 3 == 0 else 1.0
    if "clockbox" not in _cache:
        b = Image.new("RGBA", (520, 250), (0, 0, 0, 0))
        ImageDraw.Draw(b).rounded_rectangle((10, 10, 510, 240), 40, fill=(14, 12, 14, 235), outline=(70, 66, 70, 255), width=6)
        _cache["clockbox"] = b
    base = sh.get("clock_text", "3:00")
    txt = base if int(t * 2) % 2 == 0 else base.replace(":", " ")
    cxk = OW * sh.get("clock_x", 0.5)
    cyk, sk = sh.get("clock_y", 300), sh.get("clock_s", 1.0)
    paste_center(fr, _cache["clockbox"], cxk, cyk, k, (0.9 + 0.1 * k) * sk)
    paste_center(fr, text_img(txt, font("Bold", 150), (255, 50, 40), shadow=False, glow=(255, 30, 20)), cxk, cyk + 10 * sk, k * flick, (0.9 + 0.1 * k) * sk)


def slam(fr, sh, t):
    y = 470
    for word, c, col in sh["slam"]:
        tc = cue(sh, c)
        if t >= tc:
            u = ease((t - tc) / 0.14)
            paste_center(fr, text_img(word, font("Black", 120), col, glow=(255, 20, 20) if col == RED else None), OW / 2, y, u, 1.5 - 0.5 * u)
        y += 165


def phone_img(lines_on, hot):
    """celular com a vaga no grupo do bairro; lines_on = quantas linhas já apareceram"""
    key = ("phone", lines_on, hot)
    if key not in _cache:
        w, h = 430, 760
        im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        sd = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sd).rounded_rectangle((26, 30, w + 26, h + 30), 60, fill=(0, 0, 0, 170))
        im.alpha_composite(sd.filter(ImageFilter.GaussianBlur(12)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((14, 14, w + 14, h + 14), 60, fill=(20, 20, 24, 255), outline=(10, 8, 8, 255), width=6)
        d.rounded_rectangle((34, 40, w - 6, h - 12), 40, fill=(236, 230, 220, 255))
        d.rounded_rectangle((34, 40, w - 6, 150), 40, fill=(18, 110, 90, 255))
        d.rectangle((34, 110, w - 6, 150), fill=(18, 110, 90, 255))
        d.text((70, 72), "Vagas do Bairro", font=font("Bold", 30), fill=WHITE)
        d.text((70, 110), "312 participantes", font=font("SemiBold", 20), fill=(200, 236, 226))
        if lines_on:
            d.rounded_rectangle((54, 190, w - 30, 210 + 76 * len(lines_on) + 20), 26, fill=(255, 255, 255, 255), outline=(200, 196, 190, 255), width=2)
            y = 210
            for i, ln in enumerate(lines_on):
                big = i == 0 or ln == hot
                col = RED if ln == hot else (30, 30, 34)
                d.text((80, y), ln, font=font("ExtraBold" if big else "SemiBold", 34 if big else 30), fill=col)
                y += 76
        _cache[key] = im
    return _cache[key]


def phone_card(fr, sh, t):
    cfg = sh["phone"]
    t0 = cue(sh, cfg["t0"])
    if t < t0:
        return
    k = ease((t - t0) / 0.3)
    on = tuple(txt for txt, c in cfg["lines"] if t >= cue(sh, c) - 0.05)
    hot = cfg["lines"][-1][0] if on and on[-1] == cfg["lines"][-1][0] else None
    pop = 1.0
    if hot:
        th = cue(sh, cfg["lines"][-1][1])
        pop = 1.0 + 0.06 * math.exp(-(t - th) * 8)
    paste_center(fr, phone_img(on, hot), OW * 0.73, OH * 0.47 + (1 - k) * 120, k, 0.92 * pop)


def _path_at(sh, path, t):
    pts = [(cue(sh, p[0]),) + tuple(p[1:]) for p in path]
    if t <= pts[0][0]:
        return pts[0][1:]
    for a, b in zip(pts, pts[1:]):
        if t < b[0]:
            u = ease((t - a[0]) / max(b[0] - a[0], 1e-3))
            return tuple(x + (y - x) * u for x, y in zip(a[1:], b[1:]))
    return pts[-1][1:]


def beam(fr, sh, t, x0, y0, sc):
    """lanterna: tudo escuro menos um círculo que passeia pela cena (caminho em frações do mundo)"""
    fx_, fy_, r = _path_at(sh, sh["beam"], t)
    r *= 1 + 0.02 * math.sin(t * 7)                      # mão tremendo
    cx, cy = (fx_ * WW - x0) * sc, (fy_ * WH - y0) * sc
    if "grid" not in _cache:
        _cache["grid"] = np.mgrid[0:OH, 0:OW].astype(np.float32)
    yy, xx = _cache["grid"]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    a = np.clip((d - 0.55) / 0.6, 0, 1) * 238
    amb = sh.get("amb")
    if amb:                       # penumbra (luar numa janela): o olho se acostuma e aquilo vai aparecendo aos poucos
        k = ease((t - cue(sh, amb.get("de", 0.0))) / amb.get("fade", 0.01))
        mk = ("amb", amb["mask"])          # máscara do cenário (bg/<nome>.png): 255 = vê no escuro, 0 = preto (silhueta)
        if mk not in _cache:
            _cache[mk] = Image.open(os.path.join(BG, amb["mask"] + ".png")).convert("L")
        vw, vh = OW / sc, OH / sc
        m = np.asarray(_cache[mk].resize((OW, OH), Image.BILINEAR, box=(x0, y0, x0 + vw, y0 + vh)), np.float32) / 255.0
        a = np.minimum(a, 238 - (238 - amb.get("amin", 80)) * m * k)
    a = a.astype(np.uint8)
    ov = Image.new("RGBA", (OW, OH), (2, 2, 6, 0))
    ov.putalpha(Image.fromarray(a))
    fr.alpha_composite(ov)


def monitors_overlay(world, sh, t):
    """câmeras de segurança vivas: linha de varredura, relógio e chiado"""
    d = ImageDraw.Draw(world)
    f = ImageFont.truetype(WINF + "consola.ttf", 13)
    base_s = sh.get("mon_clock", 22 * 3600 + 1 * 60) + t
    hh, mm, ss = int(base_s // 3600) % 24, int(base_s % 3600 // 60), int(base_s % 60)
    for i in B.MON_ON:
        x0, y0, x1, y1 = B.mon_rect(i)
        x0, y0, x1, y1 = x0 + 8, y0 + 8, x1 - 8, y1 - 8
        yy = y0 + ((t * 0.35 + i * 0.27) % 1.0) * (y1 - y0)
        d.rectangle((x0, yy, x1, yy + 4), fill=(180, 220, 190, 40))
        rng = np.random.default_rng(int(t * 15) + i)
        for _ in range(6):
            px, py = rng.uniform(x0, x1), rng.uniform(y0, y1)
            d.point((px, py), fill=(200, 230, 200, 120))
        d.text((x1 - 70, y1 - 18), f"{hh:02d}:{mm:02d}:{ss:02d}", font=f, fill=(200, 230, 200, 230))
        if int(t * 2 + i) % 2 == 0:
            d.ellipse((x1 - 16, y0 + 6, x1 - 8, y0 + 14), fill=(230, 40, 40, 230))      # REC


def chapter_img(num, title):
    key = ("chap", num, title)
    if key not in _cache:
        f1, f2 = font("Bold", 30), font("ExtraBold", 58)
        im = Image.new("RGBA", (980, 170), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.text((24, 22), num, font=f1, fill=(0, 0, 0, 220), stroke_width=4, stroke_fill=(0, 0, 0, 220))
        sd.text((24, 58), title, font=f2, fill=(0, 0, 0, 220), stroke_width=6, stroke_fill=(0, 0, 0, 220))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
        d = ImageDraw.Draw(im)
        d.text((20, 18), num, font=f1, fill=YELLOW)
        tw = d.textlength(num, font=f1)
        d.line((20 + tw + 14, 38, 20 + tw + 200, 38), fill=YELLOW + (200,), width=3)
        d.text((20, 54), title, font=f2, fill=WHITE)
        _cache[key] = im
    return _cache[key]


def drain(img):
    """personagem 'sem luz': quase sem cor e mais escuro (mantém transparência)"""
    a = np.asarray(img, np.float32)
    g = a[..., :3].mean(axis=2, keepdims=True)
    a[..., :3] = (a[..., :3] * 0.15 + g * 0.85) * 0.8 + np.array([4, 6, 10], np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ atores (rig) por quadro
def actor_frame(sh, a, t, seed):
    keys = [(cue(sh, k), p) for k, p in a["keys"]]
    pose = POSES[keys[0][1]]
    for (tk, pk), nxt in zip(keys, keys[1:] + [None]):
        if t >= tk:
            pose = POSES[pk]
            if nxt is not None:
                tn, pn = nxt
                if t >= tn - 0.22:
                    pose = lerp_pose(pose, POSES[pn], ease((t - (tn - 0.22)) / 0.22))
    pose = dict(pose)
    x, y, h = a["x"], a["y"], a["h"]
    br = math.sin(2 * math.pi * 0.5 * t + seed)
    pose["tilt"] += br * 1.5
    pose["la"] = (pose["la"][0] - br * 2, pose["la"][1])
    if not a.get("prop"):
        pose["ra"] = (pose["ra"][0] + br * 2, pose["ra"][1])
    dy = 0.0
    flip = a.get("flip", False)
    if a.get("walk"):
        t0, t1, x0, x1 = a["walk"]
        t0, t1 = cue(sh, t0), cue(sh, t1)
        if t < t0:
            x = x0
        elif t < t1:
            u = (t - t0) / (t1 - t0)
            x = x0 + (x1 - x0) * u
            ph = math.sin(2 * math.pi * 2.2 * t)
            pose["ll"] = (-22 * ph, 12 * max(0, ph))
            pose["rl"] = (22 * ph, 12 * max(0, -ph))
            pose["la"] = (18 * ph - 8, -10)
            dy = -abs(ph) * h * 0.015
        else:
            x = x1
        flip = x1 < x0
    dy -= a.get("lift", 0)
    if a.get("jiggle"):        # girando a chave no cadeado / digitando
        pose["ra"] = (pose["ra"][0], pose["ra"][1] + 10 * math.sin(t * 14))
    if a.get("pinta"):         # pincelando: o braço esquerdo vai e volta na tela
        vel = 9 if a["pinta"] == "rapido" else 4
        pose["la"] = (pose["la"][0] + 14 * math.sin(t * vel), pose["la"][1] + 16 * math.sin(t * vel * 1.3))
    if a.get("wave"):
        w = math.sin(2 * math.pi * 1.6 * t)
        pose["ra"] = (150 + 12 * w, 25 + 20 * w)
    if a.get("jump"):
        jt, jd = cue(sh, a["jump"][0]), a["jump"][1]
        if jt <= t < jt + 0.45:
            dy -= math.sin(math.pi * (t - jt) / 0.45) * h * jd
    for vk_, amp in a.get("bob", []):            # cabeça acompanha a fala (de quem fala ou de quem escuta)
        if any(w[3] == vk_ and w[0] - 0.05 <= t < w[1] + 0.05 for w in sh["words"]):
            pose["tilt"] += math.sin(t * 7.5 + seed) * amp
    if a.get("levanta"):
        tl, px = cue(sh, a["levanta"][0]), a["levanta"][1]
        dy -= ease((t - tl) / 0.7) * px
    mood = a.get("mood", "calm")
    if a.get("mood2") and t >= cue(sh, a["mood2"][0]):
        mood = a["mood2"][1]
    for tm, md in a.get("moods", []):
        if t >= cue(sh, tm):
            mood = md
    blink_every = 4.5 if a.get("eyes_slow") else 3.1
    eyes = "closed" if ((t + seed * 0.41) % blink_every) < 0.11 and not a.get("noblink") else ("baixo" if a.get("olhar") == "baixo" and (a.get("olhar_ate") is None or t < cue(sh, a["olhar_ate"])) else "open")
    if a.get("eyes_at") and t >= cue(sh, a["eyes_at"]):
        eyes = "closed"
    prop = a.get("prop")
    if prop and a.get("prop_from") and t < cue(sh, a["prop_from"]):
        prop = None
    if prop and a.get("prop_until") and t >= cue(sh, a["prop_until"]):
        prop = None
    mouth = False
    if a.get("talk_voice"):
        for w in sh["words"]:
            if w[3] == a["talk_voice"] and w[0] <= t < w[1]:
                mouth = int(t * 10) % 2 == 0
    costas = a.get("costas", False)
    if a.get("costas_ate") is not None:            # de costas até virar o rosto
        costas = t < cue(sh, a["costas_ate"])
    look = a.get("look", 0.0)
    for tl, lk in a.get("looks", []):
        if t >= cue(sh, tl):
            look = lk
    img, ax, ay = draw_actor(a["spec"], h, pose, mood, eyes, look * (-1 if flip else 1), mouth, prop, flip,
                             back=costas)
    if a.get("drained"):
        img = drain(img)
    if a.get("corte_y") is not None:              # some tudo abaixo do assento (pernas escondidas pela cadeira/corpo)
        top = y * WH + dy - ay
        cy_ = int(a["corte_y"] - top)
        if 0 < cy_ < img.height:
            img = img.copy()
            ImageDraw.Draw(img).rectangle((0, cy_, img.width, img.height), fill=(0, 0, 0, 0))
    return img, x * WW - ax, y * WH + dy - ay, (x * WW, y * WH - h * 1.05)




def cta_card(fr, t, pergunta="VOCÊ RESPONDERIA?"):
    k = ease((t - 0.5) / 0.35)
    key = ("cta", pergunta)
    card = _cache.get(key)
    if card is None:
        card = Image.new("RGBA", (980, 260), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((40, 20, 940, 140), 60, fill=(220, 30, 38, 255), outline=(255, 255, 255, 255), width=5)
        cd.text((490, 80), "SIGA " + HANDLE, font=font("ExtraBold", 44), fill=WHITE, anchor="mm")
        sub = text_img(pergunta, font("ExtraBold", 50), YELLOW)
        card.alpha_composite(sub, (int(490 - sub.width / 2), 145))
        _cache[key] = card
    paste_center(fr, card, OW / 2, 300, k, 0.85 + 0.15 * k)


# ------------------------------------------------------------------ efeitos de tensão do ep. 4
def manequim_img(estado):
    """manequim de vitrine (vestido vinho). 'frente': decote, botões e colar; 'costas': zíper, laço e etiqueta de preço"""
    key = ("manequim", estado)
    if key not in _cache:
        Hm = B.MANEQUIM[2]
        S = 2
        W_, H_ = int(Hm * 0.7 * S), int(Hm * 1.05 * S)
        im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, fy = W_ / 2, Hm * S
        u = Hm * S / 100
        lw = int(1.4 * u)
        pele, roupa, L = (226, 218, 206), (128, 26, 40), (16, 12, 12)
        d.ellipse((cx - 22 * u, fy - 2 * u, cx + 22 * u, fy + 3 * u), fill=(40, 40, 44), outline=L, width=lw)        # base
        d.line((cx, fy, cx, fy - 30 * u), fill=(150, 150, 156), width=int(2.2 * u))
        d.polygon([(cx - 13 * u, fy - 74 * u), (cx + 13 * u, fy - 74 * u), (cx + 21 * u, fy - 30 * u), (cx - 21 * u, fy - 30 * u)],
                  fill=roupa, outline=L)                                                                             # vestido
        for s in (-1, 1):                                                                                           # braços
            d.line((cx + s * 13 * u, fy - 72 * u, cx + s * 19 * u, fy - 52 * u), fill=pele, width=int(3.2 * u))
            d.line((cx + s * 19 * u, fy - 52 * u, cx + s * 17 * u, fy - 36 * u), fill=pele, width=int(3.0 * u))
        d.rectangle((cx - 3.5 * u, fy - 80 * u, cx + 3.5 * u, fy - 73 * u), fill=pele)                                  # pescoço
        d.ellipse((cx - 9 * u, fy - 97 * u, cx + 9 * u, fy - 78 * u), fill=pele, outline=L, width=lw)                   # cabeça lisa
        if estado == "frente":
            d.polygon([(cx - 7 * u, fy - 74 * u), (cx + 7 * u, fy - 74 * u), (cx, fy - 62 * u)], fill=pele, outline=L)  # decote
            for k in range(3):
                d.ellipse((cx - 1.3 * u, fy - (58 - k * 7) * u, cx + 1.3 * u, fy - (55.4 - k * 7) * u), fill=(230, 200, 120))
            d.arc((cx - 7 * u, fy - 78 * u, cx + 7 * u, fy - 66 * u), 20, 160, fill=(230, 200, 120), width=int(0.8 * u))
            d.line((cx + 1 * u, fy - 90 * u, cx + 2.2 * u, fy - 86 * u), fill=(196, 186, 174), width=int(0.8 * u))      # nariz
        else:
            d.line((cx, fy - 73 * u, cx, fy - 44 * u), fill=(70, 12, 22), width=int(1.0 * u))                            # zíper
            d.polygon([(cx, fy - 50 * u), (cx - 9 * u, fy - 55 * u), (cx - 9 * u, fy - 45 * u)], fill=(90, 14, 28), outline=L)
            d.polygon([(cx, fy - 50 * u), (cx + 9 * u, fy - 55 * u), (cx + 9 * u, fy - 45 * u)], fill=(90, 14, 28), outline=L)
            d.line((cx + 2 * u, fy - 77 * u, cx + 6 * u, fy - 70 * u), fill=(200, 200, 200), width=int(0.5 * u))
            d.rectangle((cx + 4 * u, fy - 70 * u, cx + 10 * u, fy - 66 * u), fill=(240, 236, 220), outline=L)        # etiqueta
        _cache[key] = im.resize((W_ // S, H_ // S), Image.LANCZOS)
    return _cache[key]


def manequim(world, sh, t):
    estado = "frente"
    for c, e in sh["manequim"]:
        if t >= cue(sh, c):
            estado = e
    im = manequim_img(estado)
    mx, my, _ = B.MANEQUIM
    world.alpha_composite(im, (int(mx - im.width / 2), int(my - im.height * (1 / 1.05))))


def escada_overlay(world, sh, t):
    """degraus andando (depois que a escada liga) e marcas de passos subindo sem ninguém"""
    cfg = sh["escada"]
    d = ImageDraw.Draw(world)
    t_on = cue(sh, cfg["on"]) if cfg.get("on") is not None else -99.0
    vel = 0.045
    ph = 0.0
    if t >= t_on:
        dt = t - t_on
        ph = vel * (dt - 0.6 * (1 - math.exp(-dt / 0.6)))          # arranque suave
    n = 30
    for k in range(n):
        u = (k / n + ph) % 1.0
        a, b = B.esc_point(u, -1), B.esc_point(u, 1)
        d.line((a, b), fill=(34, 34, 38, 255), width=7)
        a2, b2 = B.esc_point(u + 0.006, -1), B.esc_point(u + 0.006, 1)
        d.line((a2, b2), fill=(84, 84, 92, 255), width=3)
    if cfg.get("passos") is not None:
        p0 = cue(sh, cfg["passos"])
        for i in range(14):
            ti = p0 + i * cfg.get("cada", 0.75)
            if t < ti:
                break
            u = 0.06 + i * 0.065 + (t - ti) * vel
            if u > 0.98:
                continue
            side = -0.4 if i % 2 == 0 else 0.35
            x, y = B.esc_point(u, side)
            al = int(250 * max(0.0, 1 - (t - ti) / 5.0))
            if al > 0:
                d.ellipse((x - 46, y - 20, x + 46, y + 20), fill=(4, 4, 6, al))
                d.ellipse((x + 34, y - 34, x + 62, y - 8), fill=(4, 4, 6, al))


def cortina(world, sh, t):
    """cortina da guarita sobre o vidro: 'fechada' ou fecha a partir de um tempo"""
    c = sh["cortina"]
    k = 1.0 if c == "fechada" else ease((t - cue(sh, c)) / 0.9)
    if k <= 0:
        return
    x0, y0, x1, y1 = B.GLASS
    xe = x0 + (x1 - x0) * k
    d = ImageDraw.Draw(world)
    d.rectangle((x0 - 10, y0 - 20, xe + 10, y1 + 10), fill=(70, 32, 34, 255))
    for xx in np.arange(x0, xe, 46):
        d.line((xx, y0 - 20, xx, y1 + 10), fill=(46, 20, 22, 255), width=14)
        d.line((xx + 20, y0 - 20, xx + 20, y1 + 10), fill=(92, 44, 46, 255), width=6)
    d.rectangle((x0 - 30, y0 - 40, x1 + 30, y0 - 16), fill=(40, 40, 44, 255), outline=(10, 8, 8, 255), width=4)


def radio_overlay(world, sh, t):
    """visor do rádio aceso; pisca forte enquanto a voz (X) fala"""
    x, y = B.RADIO
    fala = any(w[3] == "X" and w[0] - 0.05 <= t < w[1] + 0.05 for w in sh["words"])
    k = 1.0 if fala and int(t * 14) % 3 else 0.45 + 0.1 * math.sin(t * 9)
    paste_center(world, glow_sprite(60, (120, 255, 140)), x, y, k)
    ImageDraw.Draw(world).rectangle((x - 17, y - 13, x + 17, y + 13), fill=(int(120 + 120 * k), 255, int(120 + 80 * k), 255))


def farois(world, sh, t):
    """câmera 7: faróis acendendo fileira por fileira (do fundo para a frente) e os olhos nos para-brisas"""
    cfg = sh["farois"]
    if cfg.get("olhos") is not None and t >= cue(sh, cfg["olhos"]):
        d = ImageDraw.Draw(world)
        k = ease((t - cue(sh, cfg["olhos"])) / 0.6)
        for cx, base, s, r in B.CARS:
            w, h = 300 * s, 180 * s
            hx, hy = cx - w * 0.12, base - h * 0.8
            for sx in (-1, 1):
                e = max(3.0, w * 0.022)
                d.ellipse((hx + sx * w * 0.03 - e, hy - e, hx + sx * w * 0.03 + e, hy + e), fill=(230, 236, 210, int(230 * k)))
    if cfg.get("t0") is None:
        return
    t0 = cue(sh, cfg["t0"])
    ordem = sorted(range(len(B.CARS)), key=lambda i: (B.CARS[i][3], B.CARS[i][0]))
    for n, i in enumerate(ordem):
        ti = t0 + n * cfg.get("cada", 0.16)
        if t < ti:
            continue
        k = ease((t - ti) / 0.15)
        for x, y, r in B.headlights(i):
            paste_center(world, glow_sprite(int(r * 5), (255, 244, 210)), x, y, 0.85 * k)
            ImageDraw.Draw(world).ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=(255, 252, 236, int(255 * k)))


def vidro_por_cima(world):
    """porta de vidro da entrada por cima de quem está do lado de fora (reflexo + caixilhos)"""
    x0, y0, x1, y1 = B.ENT_DOOR
    if "vidro" not in _cache:
        v = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
        dv = ImageDraw.Draw(v)
        dv.rectangle((x0, y0, x1, y1), fill=(120, 150, 200, 34))
        for k in range(5):
            dv.line((x0 + 120 + k * 190, y0 + 20, x0 + 20 + k * 190, y0 + 360), fill=(255, 255, 255, 30), width=34)
        dv.rectangle((x0, y0, x1, y1), outline=(70, 72, 80, 255), width=22)
        dv.line(((x0 + x1) / 2, y0, (x0 + x1) / 2, y1), fill=(70, 72, 80, 255), width=18)
        for xx in ((x0 + x1) / 2 - 60, (x0 + x1) / 2 + 40):
            dv.rounded_rectangle((xx, y0 + 380, xx + 20, y0 + 560), 8, fill=(170, 172, 180, 255))
        _cache["vidro"] = v
    world.alpha_composite(_cache["vidro"])


def regra_marcada(world, sh, t):
    """marca-texto amarelo passando por cima de uma regra da folha"""
    idx, c = sh["marca"][:2]
    linhas = sh["marca"][2] if len(sh["marca"]) > 2 else [3, 2, 2, 2, 2][idx]
    t0 = cue(sh, c)
    if t < t0:
        return
    k = ease((t - t0) / 0.6)
    pos = (B.RULE_LINES2 if sh["bg"] == "folha2" else B.RULE_LINES)[idx]
    x, y = pos
    ov = Image.new("RGBA", world.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for j in range(linhas):
        d.rectangle((x - 10, y + j * 56 + 2, x - 10 + 900 * k, y + j * 56 + 52), fill=(255, 226, 40, 95))
    world.alpha_composite(ov)


def cctv(fr, sh, t):
    """visão de câmera de segurança: verde-acinzentado, granulado, linhas, horário e REC"""
    cfg = sh["cctv"]
    a = np.asarray(fr.convert("RGB"), np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = (g * np.array([0.8, 0.98, 0.84], np.float32) + a * 0.12) * cfg.get("ganho", 1.4) + 6
    rng = np.random.default_rng(int(t * FPS) + sh["i"] * 1000)
    a += rng.normal(0, 9, (OH // 2, OW // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
    a[::3] *= 0.8
    fr = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(fr)
    f = ImageFont.truetype(WINF + "consolab.ttf", 40)
    s = cfg.get("relogio", 3 * 3600) + t * cfg.get("acelera", 1.0)
    d.text((60, 40), cfg.get("cam", "CAM 07"), font=f, fill=(220, 240, 220))
    d.text((OW - 330, 40), f"{int(s // 3600) % 24:02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d}", font=f, fill=(220, 240, 220))
    if int(t * 2) % 2 == 0:
        d.ellipse((60, 108, 88, 136), fill=(230, 40, 40))
        d.text((100, 100), "REC", font=f, fill=(230, 40, 40))
    return fr


def sem_sinal(fr, sh, t):
    tc = cue(sh, sh["preto"])
    if t < tc:
        return fr
    fr = Image.new("RGBA", (OW, OH), (4, 4, 6, 255))
    rng = np.random.default_rng(int(t * 30))
    if t - tc < 0.25:                                     # estouro de chuvisco no corte
        a = rng.integers(0, 255, (OH // 4, OW // 4), dtype=np.uint8)
        fr = Image.fromarray(a).resize((OW, OH)).convert("RGBA")
    d = ImageDraw.Draw(fr)
    d.text((OW / 2, OH / 2 - 60), "SEM SINAL", font=ImageFont.truetype(WINF + "consolab.ttf", 90), fill=(200, 200, 200), anchor="mm")
    d.text((60, 40), "CAM 07", font=ImageFont.truetype(WINF + "consolab.ttf", 40), fill=(160, 160, 160))
    return fr


def pops(fr, sh, t, x0, y0, sc):
    """onomatopeias batendo na tela (TOC, BIIII...) em posições do mundo"""
    for i, (txt, c, fx_, fy_) in enumerate(sh["pops"]):
        tk = cue(sh, c)
        if tk <= t < tk + 0.55:
            u = (t - tk) / 0.55
            im = text_img(txt, font("Black", 110), WHITE, glow=(140, 180, 255), stroke=3)
            paste_center(fr, im, (fx_ * WW - x0) * sc, (fy_ * WH - y0) * sc, 1 - ease((u - 0.6) / 0.4),
                         1.3 - 0.3 * ease(u / 0.3), (-10, 8, -4, 6)[i % 4])


def luz(fr, tipo):
    """'madrugada': azul frio do amanhecer; 'manha': sol morno entrando"""
    key = ("luz", tipo)
    if key not in _cache:
        yy = np.linspace(0, 1, OH, dtype=np.float32)[:, None, None]
        if tipo == "madrugada":
            top, bot, al = np.array([70, 100, 170], np.float32), np.array([200, 140, 110], np.float32), 70
        elif tipo == "noite":
            top, bot, al = np.array([20, 30, 70], np.float32), np.array([30, 30, 60], np.float32), 95
        else:
            top, bot, al = np.array([255, 226, 170], np.float32), np.array([255, 200, 150], np.float32), 38
        rgb = np.broadcast_to(top * (1 - yy) + bot * yy, (OH, OW, 3))
        a = np.full((OH, OW, 1), al, np.float32)
        _cache[key] = Image.fromarray(np.concatenate([rgb, a], axis=2).astype(np.uint8), "RGBA")
    fr.alpha_composite(_cache[key])


def porta_casa(world, sh, t):
    """porta da frente de casa fechada até o tempo de abrir ('fechada' = fechada a cena toda)"""
    p = sh["porta"]
    if p != "fechada" and t >= cue(sh, p):
        return
    x0, y0, x1, y1 = B.CASA_DOOR
    d = ImageDraw.Draw(world)
    d.polygon([(x0 - 15, y0 - 62), (x0 - 262, y0 - 62), (x0 - 262, y1 + 52), (x0 - 15, y1 + 2)], fill=(112, 98, 84, 255))
    d.rectangle((x0, y0, x1, y1), fill=(110, 70, 46, 255), outline=(16, 12, 12, 255), width=6)
    for k in range(2):
        d.rectangle((x0 + 60, y0 + 60 + k * 440, x1 - 60, y0 + 400 + k * 440), outline=(86, 54, 36, 255), width=8)
    d.ellipse((x1 - 90, (y0 + y1) / 2, x1 - 56, (y0 + y1) / 2 + 34), fill=(200, 180, 90, 255))


def trilha(world, sh, t):
    """pegadas molhadas aparecendo uma a uma (pontos em frações do mundo)"""
    c, pts = sh["trilha"]
    t0 = cue(sh, c)
    d = ImageDraw.Draw(world)
    for i, (fx_, fy_) in enumerate(pts):
        if t < t0 + i * 0.16:
            break
        x, y = fx_ * WW, fy_ * WH
        s = 1 if i % 2 else -1
        d.ellipse((x - 34, y - 13 + s * 10, x + 34, y + 13 + s * 10), fill=(70, 90, 120, 190))
        d.ellipse((x - 14, y - 7 + s * 10, x + 6, y + s * 10), fill=(150, 170, 200, 150))


def chat_img(titulo, msgs, quente):
    """celular com conversa: msgs = tupla de textos já chegados; quente = índice da mensagem em vermelho"""
    key = ("chat", titulo, msgs, quente)
    if key not in _cache:
        w, h = 430, 760
        im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        sd = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sd).rounded_rectangle((26, 30, w + 26, h + 30), 60, fill=(0, 0, 0, 170))
        im.alpha_composite(sd.filter(ImageFilter.GaussianBlur(12)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((14, 14, w + 14, h + 14), 60, fill=(20, 20, 24, 255), outline=(10, 8, 8, 255), width=6)
        d.rounded_rectangle((34, 40, w - 6, h - 12), 40, fill=(226, 220, 210, 255))
        d.rounded_rectangle((34, 40, w - 6, 150), 40, fill=(18, 110, 90, 255))
        d.rectangle((34, 110, w - 6, 150), fill=(18, 110, 90, 255))
        d.ellipse((60, 66, 120, 126), fill=(200, 210, 200, 255))
        d.text((136, 74), titulo, font=font("Bold", 32), fill=WHITE)
        d.text((136, 112), "online", font=font("SemiBold", 20), fill=(200, 236, 226))
        f = font("SemiBold", 27)
        y = 190
        for i, m in enumerate(msgs):
            if m == "[FOTO]":                          # foto recebida (miniatura)
                ft = foto_img().resize((340, 192), Image.LANCZOS)
                d.rounded_rectangle((50, y - 4, 50 + 348, y + 200), 18, fill=(255, 255, 255, 255))
                im.paste(ft, (54, y))
                y += 218
                continue
            enviada = m.startswith(">")
            m = m.lstrip(">")
            linhas, cur = [], ""
            for p in m.split():
                if d.textlength((cur + " " + p).strip(), font=f) > 290:
                    linhas.append(cur); cur = p
                else:
                    cur = (cur + " " + p).strip()
            linhas.append(cur)
            hh = 22 + 38 * len(linhas)
            bx = 70 if enviada else 54
            d.rounded_rectangle((bx, y, bx + 340, y + hh), 22, fill=(214, 248, 196, 255) if enviada else (255, 255, 255, 255))
            for j, ln in enumerate(linhas):
                d.text((bx + 20, y + 12 + 38 * j), ln, font=f, fill=RED if i == quente else (30, 30, 34))
            y += hh + 18
        _cache[key] = im
    return _cache[key]


def chat_card(fr, sh, t):
    cfg = sh["chat"]
    t0 = cue(sh, cfg["t0"])
    if t < t0:
        return
    k = ease((t - t0) / 0.3)
    on = tuple(m for m, c in cfg["msgs"] if t >= cue(sh, c))
    quente = len(on) - 1 if cfg.get("ultima_vermelha") and len(on) == len(cfg["msgs"]) else -1
    pop = 1.0
    if on:
        tl = max(cue(sh, c) for _, c in cfg["msgs"][:len(on)])
        pop = 1.0 + 0.05 * math.exp(-(t - tl) * 8)
    paste_center(fr, chat_img(cfg.get("titulo", "Mãe"), on, quente), OW * 0.73, OH * 0.33 + (1 - k) * 120, k, 0.78 * pop)


def sombra_outro(world, sh, t):
    """sombra de alguém sentado fora de vista (o Outro) na parede da cozinha; mexe a cabeça e o braço quando fala"""
    cfg = sh["sombra"]
    x, y = B.CP_SOMBRA
    fala = any(w[3] == "O" and w[0] - 0.05 <= t < w[1] + 0.05 for w in sh["words"])
    bob = math.sin(t * 9) * 7 if fala else math.sin(t * 1.3) * 3
    up = ease((t - cue(sh, cfg["levanta"])) / 0.8) if cfg.get("levanta") is not None else 0.0
    s = 1 + 0.45 * up
    sx, sy = x - 160 * up, y - 160 * up
    lay = Image.new("RGBA", world.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cor = (26, 18, 14, 125)
    d.ellipse((sx - 78 * s, sy - 92 * s + bob, sx + 78 * s, sy + 62 * s + bob), fill=cor)                       # cabeça com capuz
    d.polygon([(sx - 165 * s, sy + 330 * s), (sx - 95 * s, sy + 55 * s), (sx + 95 * s, sy + 55 * s), (sx + 165 * s, sy + 330 * s)], fill=cor)
    if fala and up < 0.1:                                                                                       # braço gesticulando
        a = math.sin(t * 5) * 0.5
        d.line((sx - 90, sy + 110, sx - 200 - 40 * a, sy + 40 + 60 * a), fill=cor, width=40)
    world.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))


def vulto(world, sh, t):
    """vulto escuro parado no vão iluminado da cozinha, no fim do corredor"""
    tc = cue(sh, sh["vulto"])
    if t < tc:
        return
    k = ease((t - tc) / 0.5)
    x0, y0, x1, y1 = B.CC_COZ
    cx = (x0 + x1) / 2 + 40
    lay = Image.new("RGBA", world.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cor = (14, 10, 10, int(235 * k))
    hy = y0 + 250                                                                                   # boneco palito, fino
    d.ellipse((cx - 46, hy - 46, cx + 46, hy + 46), fill=cor)                                       # cabeça
    d.polygon([(cx - 24, hy + 50), (cx + 24, hy + 50), (cx + 30, hy + 230), (cx - 30, hy + 230)], fill=cor)   # tronco (moletom)
    for sg in (-1, 1):
        d.line((cx + sg * 20, hy + 62, cx + sg * 44, hy + 150, cx + sg * 40, hy + 236), fill=cor, width=11, joint="curve")  # braços
        d.line((cx + sg * 12, hy + 228, cx + sg * 22, hy + 330, cx + sg * 26, y1 - 12), fill=cor, width=11, joint="curve")  # pernas
    world.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))



# ------------------------------------------------------------------ ep. 5: foto, boletim, gravação, geladeira, luz que apaga
FOTO = os.path.join(BG, "foto_cozinha.png")


def foto_cozinha():
    """a foto que a mãe manda: a mesa da cozinha, a mãe sorrindo e, do lado dela, VOCÊ (o Outro), de moletom, com o celular"""
    if os.path.exists(FOTO) and os.path.getmtime(FOTO) > os.path.getmtime(os.path.join(HERE, "cast.py")):
        return
    w = Image.open(os.path.join(BG, "cozinha_porta.png")).convert("RGBA")
    for spec, x, h, pose, mood, look, prop in ((MAE, 1000, 600, "sit", "happy", 0.0, None),
                                               (OUTRO, 1560, 600, "phone", "happy", 0.0, None)):
        p = dict(POSES[pose])
        im, ax, ay = draw_actor(spec, h, p, mood, "open", look, False, prop, False)
        w.alpha_composite(im, (int(x - ax), int(960 + 0.255 * h - ay)))
    w.alpha_composite(Image.open(os.path.join(BG, "cp_mesa.png")).convert("RGBA"))
    d = ImageDraw.Draw(w)                                 # a tela do celular dele, legível de perto: a SUA mensagem
    cx, cy = TELA_FOTO[0] * WW, TELA_FOTO[1] * WH
    d.rounded_rectangle((cx - 50, cy - 74, cx + 50, cy + 74), 12, fill=(20, 20, 24, 255), outline=(10, 8, 8, 255), width=4)
    d.rectangle((cx - 43, cy - 66, cx + 43, cy + 66), fill=(226, 220, 210, 255))
    d.rectangle((cx - 43, cy - 66, cx + 43, cy - 50), fill=(18, 110, 90, 255))
    d.rounded_rectangle((cx - 38, cy - 30, cx + 40, cy + 6), 6, fill=(214, 248, 196, 255))
    ft = font("Bold", 10)
    d.text((cx - 33, cy - 27), "mãe quem tá", font=ft, fill=(30, 30, 34))
    d.text((cx - 33, cy - 13), "aí com vc??", font=ft, fill=(30, 30, 34))
    w.convert("RGB").save(FOTO)


def foto_img():
    if "foto" not in _cache:
        _cache["foto"] = Image.open(FOTO).convert("RGB").crop((560, 300, 1900, 1056))
    return _cache["foto"]


def papel_card(fr, sh, t):
    """boletim/papel entrando na tela: titulo + linhas (nome, nota); 'destaque' = linha em verde"""
    cfg = sh["papel"]
    t0 = cue(sh, cfg["t0"])
    if t < t0:
        return
    key = ("papel", cfg["titulo"], tuple(cfg["linhas"]))
    if key not in _cache:
        im = Image.new("RGBA", (560, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle((20, 20, 540, 500), fill=(250, 248, 240, 255), outline=(60, 60, 60, 255), width=4)
        d.text((60, 50), cfg["titulo"], font=font("Black", 50), fill=(40, 60, 140))
        for i, (nome, nota) in enumerate(cfg["linhas"]):
            y = 150 + i * 80
            d.line((60, y + 60, 500, y + 60), fill=(200, 200, 200), width=2)
            d.text((60, y), nome, font=font("SemiBold", 36), fill=(40, 40, 44))
            d.text((400, y), nota, font=font("Black", 40), fill=(20, 150, 60) if i == cfg.get("destaque") else (40, 40, 44))
        _cache[key] = im
    k = ease((t - t0) / 0.35)
    paste_center(fr, _cache[key], OW * 0.5, OH * 0.25 + (1 - k) * 140, k, 0.7, -4)


def gravacao_card(fr, sh, t):
    """celular tocando a gravação da madrugada: hora + ondas que mexem quando a voz do Outro fala"""
    cfg = sh["gravacao"]
    t0 = cue(sh, cfg["t0"])
    if t < t0:
        return
    w, h = 430, 760
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, w + 14, h + 14), 60, fill=(20, 20, 24, 255), outline=(10, 8, 8, 255), width=6)
    d.rounded_rectangle((34, 40, w - 6, h - 12), 40, fill=(30, 30, 38, 255))
    d.text((80, 90), "Gravação", font=font("Bold", 36), fill=WHITE)
    d.text((80, 140), "cozinha  •  " + cfg["hora"], font=font("SemiBold", 26), fill=(200, 200, 210))
    d.ellipse((80, 200, 104, 224), fill=(230, 40, 40))
    fala = any(w_[3] in ("O", "Q") and w_[0] <= t < w_[1] for w_ in sh["words"])
    for i in range(26):
        amp = (0.25 + 0.75 * abs(math.sin(t * 13 + i * 1.7) * math.sin(t * 5 + i))) if fala else 0.06
        x = 70 + i * 12
        d.line((x, 420 - 160 * amp, x, 420 + 160 * amp), fill=(255, 120, 120), width=7)
    d.text((120, 640), cfg["hora"] + ":12", font=font("Black", 64), fill=WHITE)
    k = ease((t - t0) / 0.3)
    paste_center(fr, im, OW * cfg.get("x", 0.74), OH * 0.47 + (1 - k) * 120, k, 0.92)


def geladeira_aberta(world, sh, t):
    """porta da geladeira aberta e a luz dela no escuro"""
    x0, y0, x1, y1 = 1540, 160, 1820, 800
    lay = Image.new("RGBA", world.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(x0 - 30, y1 + 340), (x1 + 30, y1 + 340), (x1 + 140, H_W), (x0 - 140, H_W)], fill=(250, 250, 230, 70))
    world.alpha_composite(lay.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(world)
    d.rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), fill=(252, 252, 236, 255))
    for yy in range(y0 + 120, y1 - 40, 120):
        d.line((x0 + 20, yy, x1 - 20, yy), fill=(200, 210, 214, 255), width=6)
    for (a_, b_, c_) in ((x0 + 40, y0 + 70, (230, 60, 50)), (x0 + 140, y0 + 190, (250, 200, 50)), (x0 + 60, y0 + 310, (120, 180, 220))):
        d.rectangle((a_, b_, a_ + 70, b_ + 48), fill=c_ + (255,), outline=LINE_W, width=3)
    d.polygon([(x1, y0), (x1 + 150, y0 + 50), (x1 + 150, y1 - 30), (x1, y1)], fill=(200, 204, 206, 255), outline=LINE_W)
    world.alpha_composite(glow_sprite(420, (255, 255, 230)), (int((x0 + x1) / 2 - 420), int((y0 + y1) / 2 - 420)))


def vapor(world, sh, t):
    """a cadeira ainda quente: ar ondulando em cima do assento"""
    t0 = cue(sh, sh["vapor"])
    if t < t0:
        return
    k = ease((t - t0) / 0.6)
    cx, cy = B.CP_OUTRO
    lay = Image.new("RGBA", world.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for j in range(4):
        pts = [(cx - 90 + j * 60 + math.sin(t * 3 + yy * 0.03 + j) * 16, cy - 10 - yy) for yy in range(0, 260, 12)]
        d.line(pts, fill=(255, 210, 170, int(110 * k)), width=8, joint="curve")
    world.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4)))


def rec_celular(world, sh, t):
    """celular escondido atrás da cafeteira, gravando (bolinha vermelha piscando)"""
    cx, cy = COFRE[0] * WW, COFRE[1] * WH
    d = ImageDraw.Draw(world)
    d.rounded_rectangle((cx - 26, cy - 46, cx + 26, cy + 54), 8, fill=(24, 24, 28, 255), outline=LINE_W, width=3)
    d.rectangle((cx - 20, cy - 38, cx + 20, cy + 46), fill=(60, 64, 80, 255))
    d.ellipse((cx - 11, cy - 30, cx + 11, cy - 8), fill=(240, 40, 40, 255) if int(t * 2) % 2 == 0 else (120, 30, 30, 255))
    for i in range(5):                                                                         # ondinhas da gravação
        hh = 6 + 10 * abs(math.sin(t * 6 + i))
        d.line((cx - 14 + i * 7, cy + 18 - hh, cx - 14 + i * 7, cy + 18 + hh), fill=(255, 120, 120, 255), width=3)
    d.rectangle((1400, 490, 1470, 588), fill=(40, 40, 44, 255), outline=LINE_W, width=4)     # cafeteira por cima
    d.rectangle((1410, 540, 1460, 580), fill=(110, 70, 40, 255))


def janela_noite(world):
    d = ImageDraw.Draw(world)
    d.rectangle((610, 160, 870, 460), fill=(24, 34, 64, 255))
    d.line((740, 160, 740, 460), fill=LINE_W, width=8)
    for (sx, sy) in ((650, 200), (820, 260), (700, 380)):
        d.ellipse((sx - 3, sy - 3, sx + 3, sy + 3), fill=(230, 230, 200, 255))


def porta_aberta(world, sh, t):
    """porta do prédio aberta (luz de dentro) até o tempo de fechar"""
    num, tc = sh["porta_pr"]
    if t >= cue(sh, tc):
        return
    x0, y0, x1, y1 = B.PR_PORTAS[num]
    d = ImageDraw.Draw(world)
    d.rectangle((x0, y0, x1, y1), fill=(250, 220, 160, 255))
    d.polygon([(x0, y0), (x0 + 70, y0 + 30), (x0 + 70, y1 - 20), (x0, y1)], fill=(110, 74, 50, 255), outline=LINE_W)
    world.alpha_composite(glow_sprite(300, (255, 220, 150)), (int((x0 + x1) / 2 - 300), int(y1 - 300)))


def apaga(fr, sh, t):
    """a luz apaga: pisca e fica quase tudo preto"""
    ta = cue(sh, sh["apaga"])
    if t < ta:
        return
    u = t - ta
    al = 225 if u > 0.35 else (225 if int(u * 20) % 2 == 0 else 80)
    fr.alpha_composite(Image.new("RGBA", (OW, OH), (2, 2, 6, al)))


H_W = WH
LINE_W = (16, 12, 12, 255)


# ------------------------------------------------------------------ ep. 6: a câmera do quarto, o terminal, o anúncio
def cola_ator(camada, sh, a, i, t):
    """desenha um ator (ou uma camada fixa do cenário) no mundo; devolve a posição da cabeça (para etiquetas)"""
    if a.get("desenho"):                         # bicho/criatura desenhado direto no mundo (ep7)
        if (a.get("de") is None or t >= cue(sh, a["de"])) and (a.get("some") is None or t < cue(sh, a["some"])):
            DESENHOS[a["desenho"]](camada, sh, a, t)
        return None
    if a.get("layer"):
        if "layer_" + a["layer"] not in _cache:
            _cache["layer_" + a["layer"]] = Image.open(os.path.join(BG, a["layer"] + ".png")).convert("RGBA")
        camada.alpha_composite(_cache["layer_" + a["layer"]])
        return None
    im, x, y, head = actor_frame(sh, a, t, i * 3 + sh["i"])
    if a.get("some") is not None and t >= cue(sh, a["some"]):
        return head
    if a.get("de") is not None and t < cue(sh, a["de"]):
        return head
    if a.get("escuro"):
        arr = np.asarray(im, np.float32).copy()
        arr[..., :3] *= 1 - a["escuro"]
        im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    if a.get("deitada") is not None:             # deitada: gira o boneco e centraliza em (x, y)
        im = im.rotate(a["deitada"], expand=True, resample=Image.BICUBIC)
        x, y = a["x"] * WW - im.width / 2, a["y"] * WH - im.height / 2
    camada.alpha_composite(im, (int(x), int(y)))
    return head


def _relogio(s):
    return f"{int(s // 3600) % 24:02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d}"


def feed_world(sh, cfg, t):
    """o quarto da Rachel com os atores do momento (mundo inteiro, antes de virar imagem de câmera)"""
    w = bg_img(cfg.get("bg", "quarto_rachel")).copy()
    for i, a in enumerate(cfg.get("actors", [])):
        cola_ator(w, sh, a, i + 40, t)
    return w


def feed(world, sh, t):
    """monitor da esquerda: a câmera do quarto ao vivo, em cores (câmera de alta definição), com horário e REC"""
    cfg = sh["feed"]
    x0, y0, x1, y1 = B.MON_L
    fy0 = 700
    fh = int(WW * (y1 - y0) / (x1 - x0))
    im = feed_world(sh, cfg, t).crop((0, fy0, WW, fy0 + fh)).resize((x1 - x0, y1 - y0), Image.BILINEAR).convert("RGB")
    a = np.asarray(im, np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = (a * 0.75 + g * 0.25) * np.array([0.92, 0.98, 1.06], np.float32) * 1.05
    a[::3] *= 0.9
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(WINF + "consolab.ttf", 20)
    d.text((12, 8), cfg.get("cam", "CAM 01"), font=f, fill=(230, 240, 230))
    d.text((x1 - x0 - 112, 8), _relogio(cfg.get("relogio", 14 * 3600) + t), font=f, fill=(230, 240, 230))
    if int(t * 2) % 2 == 0:
        d.ellipse((14, 38, 28, 52), fill=(230, 40, 40))
    world.alpha_composite(im, (x0, y0))
    world.alpha_composite(glow_sprite(300, (120, 150, 190)), (int((x0 + x1) / 2 - 300), int((y0 + y1) / 2 - 300)))


def terminal(world, sh, t):
    """monitor da direita: terminal preto com letras brancas (o relatório de cada hora)"""
    x0, y0, x1, y1 = B.MON_R
    d = ImageDraw.Draw(world)
    f = ImageFont.truetype(WINF + "consola.ttf", B.TERM_FONTE)
    linhas = sh.get("terminal") or ["RELATÓRIO 13:00 - nada a relatar.", "RELATÓRIO 14:00 - ela dormiu no sofá.", "RELATÓRIO 15:00 -"]
    for k, ln in enumerate(linhas):
        d.text((x0 + 14, y0 + 16 + k * 24), "> " + ln, font=f, fill=(220, 226, 220))
    if int(t * 2.4) % 2 == 0:
        k = len(linhas) - 1
        cx_ = x0 + 18 + d.textlength("> " + linhas[-1] + " ", font=f)
        d.rectangle((cx_, y0 + 16 + k * 24, cx_ + 10, y0 + 34 + k * 24), fill=(220, 226, 220))


def led_camera(world, sh, t):
    """LED vermelho da câmera do teto piscando (você também está sendo observado); 'led_fixo' = aceso e forte"""
    fixo = sh.get("led_fixo") is not None and t >= cue(sh, sh["led_fixo"])
    if fixo or int(t * 1.6) % 2 == 0:
        if sh["bg"] == "sv_frente":
            cx, cy = B.CAM_TETO2[0] - 11 - 11, B.CAM_TETO2[1]
        else:
            cx, cy = B.CAM_TETO
        r = 90 if fixo else 36
        world.alpha_composite(glow_sprite(r, (255, 40, 30)), (int(cx + 11 - r), int(cy - 17 - r)))
        ImageDraw.Draw(world).ellipse((cx + 4, cy - 24, cx + 18, cy - 10), fill=(255, 60, 50, 255))


def luz_botao(world, sh, t):
    """o botão vermelho acende (pulsando) a partir do tempo dado"""
    t0 = cue(sh, sh["luz_botao"])
    if t < t0:
        return
    k = 0.55 + 0.45 * math.sin((t - t0) * 6)
    cx, cy = B.BOT_VERM
    world.alpha_composite(glow_sprite(90, (255, 40, 30)), (int(cx - 90), int(cy - 6 - 90)))
    if k > 0.5:
        ImageDraw.Draw(world).ellipse((cx - 22, cy - 22, cx + 22, cy + 10), fill=(255, 70, 60, int(200 * k)))


def camhd(fr, sh, t):
    """visão da câmera do quarto em tela cheia: cor um pouco lavada, granulado leve, linhas, horário e REC"""
    cfg = sh["camhd"]
    a = np.asarray(fr.convert("RGB"), np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = (a * 0.72 + g * 0.28) * np.array([0.93, 0.99, 1.07], np.float32) * 1.04
    rng = np.random.default_rng(int(t * FPS) + sh["i"] * 1000)
    a += rng.normal(0, 5, (OH // 2, OW // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
    a[::3] *= 0.9
    fr = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(fr)
    f = ImageFont.truetype(WINF + "consolab.ttf", 36)
    d.text((60, 330), cfg.get("cam", "CAM 01"), font=f, fill=(230, 240, 230))
    d.text((OW - 260, 330), _relogio(cfg.get("relogio", 14 * 3600) + t * cfg.get("acelera", 1.0)), font=f, fill=(230, 240, 230))
    if int(t * 2) % 2 == 0:
        d.ellipse((60, 398, 88, 426), fill=(230, 40, 40))
        d.text((100, 390), "REC", font=f, fill=(230, 40, 40))
    for (xa, ya, xb, yb) in ((40, 310, 40, 370), (40, 310, 100, 310), (OW - 40, 310, OW - 40, 370), (OW - 40, 310, OW - 100, 310),
                             (40, OH - 30, 40, OH - 90), (40, OH - 30, 100, OH - 30), (OW - 40, OH - 30, OW - 40, OH - 90),
                             (OW - 40, OH - 30, OW - 100, OH - 30)):
        d.line((xa, ya, xb, yb), fill=(230, 240, 230), width=4)
    return fr


def anuncio_img(linhas, quente):
    """celular com os classificados de emprego; o anúncio estranho no meio de anúncios comuns"""
    key = ("anuncio", tuple(linhas), quente)
    if key not in _cache:
        w, h = 430, 760
        im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        sd = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sd).rounded_rectangle((26, 30, w + 26, h + 30), 60, fill=(0, 0, 0, 170))
        im.alpha_composite(sd.filter(ImageFilter.GaussianBlur(12)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((14, 14, w + 14, h + 14), 60, fill=(20, 20, 24, 255), outline=(10, 8, 8, 255), width=6)
        d.rounded_rectangle((34, 40, w - 6, h - 12), 40, fill=(236, 236, 240, 255))
        d.rounded_rectangle((34, 40, w - 6, 140), 40, fill=(60, 70, 150, 255))
        d.rectangle((34, 100, w - 6, 140), fill=(60, 70, 150, 255))
        d.text((64, 66), "Empregos", font=font("Bold", 32), fill=WHITE)
        d.text((64, 106), "Classificados · Centro", font=font("SemiBold", 19), fill=(210, 216, 250))
        f, fp = font("SemiBold", 21), font("Bold", 22)
        y = 160
        for tit, sub in (("Atendente de padaria", "R$ 1.700 · VT + VR"), ("Motoboy — urgente", "R$ 2.100 · moto própria")):
            d.rounded_rectangle((52, y, w - 24, y + 82), 16, fill=(250, 250, 252, 255), outline=(210, 210, 220, 255), width=2)
            d.text((70, y + 12), tit, font=fp, fill=(60, 60, 70))
            d.text((70, y + 46), sub, font=f, fill=(120, 120, 130))
            y += 96
        hh = 60 + 46 * len(linhas)
        d.rounded_rectangle((52, y, w - 24, y + hh), 16, fill=(255, 255, 255, 255), outline=(30, 30, 40, 255), width=4)
        for i, ln in enumerate(linhas):
            if i == 0:
                d.text((70, y + 20), ln, font=font("Black", 28), fill=(20, 20, 26))
            elif "@" in ln:
                d.text((70, y + 24 + 46 * i), ln, font=font("Bold", 22), fill=RED if quente else (40, 90, 200))
            else:
                d.text((70, y + 24 + 46 * i), ln, font=font("SemiBold", 25), fill=(40, 40, 48))
        y += hh + 14
        d.rounded_rectangle((52, y, w - 24, y + 82), 16, fill=(250, 250, 252, 255), outline=(210, 210, 220, 255), width=2)
        d.text((70, y + 12), "Vendedor(a) de loja", font=fp, fill=(60, 60, 70))
        d.text((70, y + 46), "R$ 1.900 + comissão", font=f, fill=(120, 120, 130))
        _cache[key] = im
    return _cache[key]


def anuncio_card(fr, sh, t):
    cfg = sh["anuncio"]
    t0 = cue(sh, cfg["t0"])
    if t < t0:
        return
    quente = cfg.get("quente") is not None and t >= cue(sh, cfg["quente"])
    k = ease((t - t0) / 0.3)
    pop = 1.0
    if quente:
        pop = 1.0 + 0.05 * math.exp(-(t - cue(sh, cfg["quente"])) * 8)
    paste_center(fr, anuncio_img(cfg["linhas"], quente), OW * 0.73, OH * 0.33 + (1 - k) * 120, k, 0.78 * pop)


def luz_verde(world, sh, t):
    """o botão verde acende (pulsando) a partir do tempo dado"""
    t0 = cue(sh, sh["luz_verde"])
    if t < t0:
        return
    k = 0.55 + 0.45 * math.sin((t - t0) * 6)
    cx, cy = B.BOT_VERDE
    world.alpha_composite(glow_sprite(90, (40, 255, 90)), (int(cx - 90), int(cy - 6 - 90)))
    if k > 0.5:
        ImageDraw.Draw(world).ellipse((cx - 22, cy - 22, cx + 22, cy + 10), fill=(90, 255, 130, int(200 * k)))


def rotulos(fr, sh, t, x0, y0, sc):
    """etiquetas amarelas com linha apontando objetos do cenário: [(texto, (fx, fy), tempo)]"""
    for txt, (tx, ty), tc in sh["rotulos"]:
        t0 = cue(sh, tc)
        if t < t0:
            continue
        k = ease((t - t0) / 0.2)
        hx, hy = (tx * WW - x0) * sc, (ty * WH - y0) * sc
        ImageDraw.Draw(fr).line((hx, hy - 10, hx, hy - 80), fill=YELLOW + (int(255 * k),), width=4)
        paste_center(fr, text_img(txt, font("ExtraBold", 42), YELLOW), hx, hy - 115, k, 0.85 + 0.15 * k)


def porta_quarto(world, sh, t):
    """a porta do quarto aberta (vão escuro) entre dois tempos"""
    a, b = sh["porta_qr"]
    if not (cue(sh, a) <= t < (cue(sh, b) if b is not None else 1e9)):
        return
    x0, y0, x1, y1 = B.QR_PORTA
    d = ImageDraw.Draw(world)
    d.rectangle((x0, y0, x1, y1), fill=(14, 14, 18, 255))
    d.polygon([(x0, y0), (x0 - 60, y0 + 20), (x0 - 60, y1 + 10), (x0, y1)], fill=(176, 170, 160, 255), outline=LINE_W)


def _miniatura(i):
    key = ("mini", i)
    if key not in _cache:
        im = Image.open(os.path.join(BG, "pinturas.png")).convert("RGBA")
        x0, y0, x1, y1 = B.PINT_BOX[i]
        m = im.crop((x0 - 26, y0 - 26, x1 + 26, y1 + 26)).resize((96, 128), Image.LANCZOS)
        _cache[key] = m
    return _cache[key]


def quadros_sofa(world, sh, t):
    """os quatro quadros arrumados no sofá, virados pra câmera (2 no encosto, 2 no assento)"""
    t0 = cue(sh, sh["quadros_sofa"])
    for i, (cx, cy) in enumerate(((815, 1048), (975, 1048), (815, 1186), (975, 1186))):
        if t >= t0 + i * 0.35:
            m = _miniatura(i)
            world.alpha_composite(m, (int(cx - m.width / 2), int(cy - m.height / 2)))


def palavras(world, sh, t):
    """revela as palavras escondidas nas pinturas: 'letras' = todas meio visíveis; 'revela' = [(i, tempo)] uma a uma"""
    base = 0.0
    if sh.get("letras") is not None:
        base = 0.45 * ease((t - cue(sh, sh["letras"])) / 0.8)
    for i in range(4):
        a = base
        for j, c in sh.get("revela", []):
            if j == i and t >= cue(sh, c):
                a = max(a, ease((t - cue(sh, c)) / 0.25))
        if a > 0.01:
            key = ("pal", i)
            if key not in _cache:
                _cache[key] = Image.open(os.path.join(BG, f"pal_{i}.png")).convert("RGBA")
            im = _cache[key]
            if a < 0.99:
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
            world.alpha_composite(im)

# ------------------------------------------------------------------ legendas, título (16:9)
def caption_groups(words):
    """no 16:9: até 4 palavras / 26 letras por grupo"""
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= 4 or sum(len(c[2]) + 1 for c in cur) + len(w[2]) > 26 or w[0] - cur[-1][1] > 0.3
                    or (len(cur[-1]) > 4 and cur[-1][4]) or w[3] != cur[-1][3]):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def caption_img(group, k):
    key = ("cap", tuple(w[2] for w in group), k, group[0][3])
    if key not in _cache:
        f = font("Bold", CAP_SIZE)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        parts = [w[2] for w in group]
        if group[0][3] != "N":
            parts[0] = "“" + parts[0]
            parts[-1] = parts[-1] + "”"
        sp = d.textlength(" ", font=f)
        widths = [d.textlength(p, font=f) for p in parts]
        tw = sum(widths) + sp * (len(parts) - 1)
        pad = 46
        im = Image.new("RGBA", (int(tw + pad * 2), CAP_SIZE * 2 + pad), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        x = pad
        for i, p in enumerate(parts):
            ImageDraw.Draw(sh).text((x + 3, pad // 2 + 6), p, font=f, fill=(0, 0, 0, 240), stroke_width=6, stroke_fill=(0, 0, 0, 240))
            x += widths[i] + sp
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
        x = pad
        dd = ImageDraw.Draw(im)
        for i, p in enumerate(parts):
            base = {"N": WHITE, "O": (255, 150, 150), "Q": (255, 150, 150), "L": (206, 220, 196)}.get(group[0][3], (190, 225, 255))
            dd.text((x, pad // 2), p, font=f, fill=YELLOW if i == k else base, stroke_width=2, stroke_fill=(20, 16, 14))
            x += widths[i] + sp
        _cache[key] = im
    return _cache[key]


def title_frame(t, dur):
    if "title_bg" not in _cache:
        im = bg_img("sala_vig").convert("RGB").resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(12))
        _cache["title_bg"] = Image.fromarray((np.asarray(im, np.float32) * 0.32).astype(np.uint8)).convert("RGBA")
    fr = _cache["title_bg"].copy()
    k = ease(t / 0.3) * (1 - ease((t - dur + 0.3) / 0.3))
    # brilho frio de tela piscando atrás do título + o LED vermelho da câmera
    fl = 0.18 + 0.06 * math.sin(t * 23) * math.sin(t * 7)
    paste_center(fr, glow_sprite(520, (120, 160, 200)), OW * 0.5, OH * 0.5, fl * k, 1.0)
    if int(t * 2) % 2 == 0:
        paste_center(fr, glow_sprite(40, (255, 40, 30)), OW - 140, 110, 0.9 * k, 1.0)
    box = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bx0, by0, bx1, by1 = 70, 640, OW - 70, 1240
    gold = (214, 170, 80)
    bd.rectangle((bx0, by0, bx1, by1), outline=gold + (230,), width=4)
    bd.rectangle((bx0 + 14, by0 + 14, bx1 - 14, by1 - 14), outline=gold + (120,), width=2)
    for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        bd.polygon([(cx_, cy_ - 14), (cx_ + 14, cy_), (cx_, cy_ + 14), (cx_ - 14, cy_)], fill=gold + (255,))
    box.putalpha(box.getchannel("A").point(lambda v: int(v * k)))
    fr.alpha_composite(box)
    s = 1.0 + 0.08 * (1 - ease(t / 0.4))
    paste_center(fr, text_img("PAGO PRA VIGIAR...", font("ExtraBold", 58), (240, 214, 150), glow=(255, 180, 60)), OW / 2, 760, k, s)
    paste_center(fr, text_img("O MONITOR", font("Black", 150), (255, 60, 40), glow=(255, 40, 20)), OW / 2, 920, k, s)
    paste_center(fr, text_img("...UMA MULHER QUE", font("Bold", 46), (230, 220, 200)), OW / 2, 1090, k * 0.9)
    paste_center(fr, text_img("NUNCA SAI DO QUARTO", font("Bold", 46), (230, 220, 200)), OW / 2, 1160, k * 0.9)
    fr.alpha_composite(vignette())
    return fr


def faixa_short(fr):
    """(Short avulso: sem faixa de PARTE)"""
    return
    if "faixa" not in _cache:
        im = Image.new("RGBA", (OW, 300), (0, 0, 0, 0))
        a = (np.clip(1 - np.linspace(0, 1, 300), 0, 1) ** 1.4 * 200).astype(np.uint8)
        im.putalpha(Image.fromarray(np.repeat(a[:, None], OW, 1)))
        d = ImageDraw.Draw(im)
        txt = f"PARTE {SHORT} — FINAL" if SHORT == max(PARTES) else f"PARTE {SHORT} DE {max(PARTES)}"
        f = font("Black", 40)
        w = d.textlength(txt, font=f)
        d.rounded_rectangle((OW / 2 - w / 2 - 30, 52, OW / 2 + w / 2 + 30, 116), 30, fill=(220, 30, 38), outline=WHITE, width=4)
        d.text((OW / 2, 85), txt, font=f, fill=WHITE, anchor="mm")
        d.text((OW / 2, 168), "O MONITOR", font=font("Black", 56), fill=(255, 226, 120), anchor="mm", stroke_width=3, stroke_fill=(20, 14, 12))
        _cache["faixa"] = im
    fr.alpha_composite(_cache["faixa"])


def fim_card(fr, sh, t):
    """cartão final: chama pro vídeo completo no canal (entra na deixa 'fim_short')"""
    k = ease((t - cue(sh, sh["fim_short"])) / 0.4)
    if k <= 0:
        return
    fr.alpha_composite(Image.new("RGBA", (OW, OH), (0, 0, 0, int(150 * k))))
    pulse = 1.0 + 0.04 * math.sin(t * 6)
    paste_center(fr, text_img("ASSISTA O", font("Black", 96), WHITE), OW / 2, 560, k, 1.0)
    paste_center(fr, text_img("VÍDEO COMPLETO", font("Black", 104), (255, 60, 40), glow=(255, 30, 20)), OW / 2, 690, k, pulse)
    paste_center(fr, text_img("NO CANAL", font("Black", 96), WHITE), OW / 2, 820, k, 1.0)
    if "pilula" not in _cache:
        p = Image.new("RGBA", (760, 150), (0, 0, 0, 0))
        d = ImageDraw.Draw(p)
        d.rounded_rectangle((6, 6, 754, 144), 70, fill=(220, 30, 38), outline=WHITE, width=6)
        d.polygon([(70, 45), (70, 105), (120, 75)], fill=WHITE)
        d.text((430, 76), "@CasoAssombrados", font=font("Black", 54), fill=WHITE, anchor="mm")
        _cache["pilula"] = p
    paste_center(fr, _cache["pilula"], OW / 2, 1010, k, pulse)
    paste_center(fr, text_img("toque no nome do canal e assista", font("Bold", 40), (230, 220, 200)), OW / 2, 1140, k * 0.9)



# ================================================================== EPISÓDIO COMPLETO: efeitos novos (cap. 1 a 12)
from rig import HEAD_CY, HEAD_R, SHOULDER_Y, HIP_Y  # noqa: E402


def ator_pos(sh, a, t):
    """pés (x, y) no mundo e altura do ator 'a' no tempo t (segue o 'walk')"""
    x = a["x"]
    if a.get("walk"):
        t0, t1, x0, x1 = a["walk"]
        t0, t1 = cue(sh, t0), cue(sh, t1)
        x = x0 if t < t0 else (x1 if t >= t1 else x0 + (x1 - x0) * (t - t0) / (t1 - t0))
    dy = -a.get("lift", 0)
    if a.get("levanta"):
        dy -= ease((t - cue(sh, a["levanta"][0])) / 0.7) * a["levanta"][1]
    return x * WW, a["y"] * WH + dy, a["h"]


def _luz_xy(sh, L, t):
    if L.get("ator") is not None:
        a_ = sh["actors"][L["ator"]]
        fx, fy, h = ator_pos(sh, a_, t)
        vira = a_.get("flip", False)
        if a_.get("walk"):
            vira = a_["walk"][3] < a_["walk"][2]
        dx = abs(L.get("dx", 0)) * (-1 if vira else 1) if L.get("dx_auto", True) else L.get("dx", 0)
        return fx + dx * h, fy - L.get("dy", 0.5) * h
    if L.get("path"):
        return _path_at(sh, L["path"], t)[:2]
    return L["pos"]


def _ativa(sh, L, t):
    return (L.get("de") is None or t >= cue(sh, L["de"])) and (L.get("ate") is None or t < cue(sh, L["ate"]))


def _chama(w, x, y, t, s=1.0, seed=0):
    """chama de vela: gota amarela com miolo branco, tremendo"""
    fl = 1 + 0.12 * math.sin(t * 17 + seed) + 0.08 * math.sin(t * 29 + seed * 2)
    sw = math.sin(t * 5.3 + seed) * 3 * s
    hh, ww = 34 * s * fl, 11 * s
    lay = Image.new("RGBA", (int(80 * s) + 4, int(90 * s) + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, by = lay.width / 2, lay.height - 6 * s
    d.polygon([(cx - ww, by - hh * 0.3), (cx + sw, by - hh), (cx + ww, by - hh * 0.3), (cx + ww * 0.7, by), (cx - ww * 0.7, by)], fill=(255, 170, 40, 235))
    d.ellipse((cx - ww, by - hh * 0.55, cx + ww, by + 2), fill=(255, 150, 40, 235))
    d.polygon([(cx - ww * 0.5, by - hh * 0.25), (cx + sw * 0.6, by - hh * 0.7), (cx + ww * 0.5, by - hh * 0.25), (cx, by)], fill=(255, 246, 200, 255))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.8 * s)), (int(x - cx), int(y - by)))


def d_breu(w, sh, a, t):
    """escuridão da casa sem luz, com as luzes que andam junto (vela na mão, vela na mesa, celular):
    luzes=[dict(ator=i | pos=(x,y) | path=[...], dx, dy (fração da altura), r, amin, de, ate, cor, chama=True)]"""
    t0 = cue(sh, a.get("de", 0.0))
    if t < t0:
        return
    al = a.get("forca", 215) * min(1.0, (t - t0) / max(a.get("fade", 0.01), 0.01))
    key = ("escuro_grid",)
    if key not in _cache:
        _cache[key] = np.mgrid[0:WH // 4, 0:WW // 4].astype(np.float32) * 4
    yy, xx = _cache[key]
    m = np.full(yy.shape, float(al), np.float32)
    acesas = []
    for k, L in enumerate(a.get("luzes", [])):
        if not _ativa(sh, L, t):
            continue
        lx, ly = _luz_xy(sh, L, t)
        fl = 1 + (0.05 * math.sin(t * 13 + k) + 0.035 * math.sin(t * 7.3 + 2 * k) if L.get("chama", True) else 0)
        r = L.get("r", 380) * fl
        amin = L.get("amin", 30)
        dd = np.sqrt((xx - lx) ** 2 + (yy - ly) ** 2) / r
        m = np.minimum(m, amin + (al - amin) * np.clip(dd, 0, 1) ** 1.3)
        acesas.append((lx, ly, r, L, fl, k))
    for bx, by, r, amin in a.get("buracos", []):
        dd = np.sqrt((xx - bx) ** 2 + (yy - by) ** 2) / r
        m = np.minimum(m, amin + (al - amin) * np.clip(dd, 0, 1) ** 1.6)
    mask = Image.fromarray(m.astype(np.uint8)).resize((WW, WH), Image.BILINEAR)
    ov = Image.new("RGBA", (WW, WH), (4, 6, 14, 0))
    ov.putalpha(mask)
    w.alpha_composite(ov)
    for lx, ly, r, L, fl, k in acesas:
        cor = L.get("cor", (255, 170, 90))
        gs = glow_sprite(int(r * 0.55), cor)
        w.alpha_composite(_alpha(gs, L.get("brilho", 0.33) * fl), (int(lx - gs.width / 2), int(ly - gs.height / 2)))
        if L.get("chama", True) and not L.get("sem_chama"):
            _chama(w, lx, ly + L.get("chama_dy", 0), t, L.get("chama_s", 1.0), k)


def d_telefone(w, sh, a, t):
    """o telefone bege de disco da vó em cima da toalhinha: toca=(t0,t1) treme; fora=(t0,t1) o fone não está no gancho;
    sobe=(t0,t1)/desce=(t0,t1): uma mão preta (de cima, do escuro) tira e devolve o fone; disca=[(cue, dígito)]"""
    fx, fy = B.SA_FONE
    toca = a.get("toca")
    dx = 0
    if toca and cue(sh, toca[0]) <= t < cue(sh, toca[1]):
        u = (t - cue(sh, toca[0])) % 1.6
        if u < 0.9:
            dx = math.sin(t * 70) * 4
    d = ImageDraw.Draw(w)
    x = fx + dx
    d.polygon([(x - 92, fy + 6), (x + 92, fy + 6), (x + 70, fy - 62), (x - 70, fy - 62)], fill=(222, 206, 170), outline=LINE, width=4)
    d.polygon([(x - 70, fy - 62), (x + 70, fy - 62), (x + 52, fy - 80), (x - 52, fy - 80)], fill=(236, 222, 190), outline=LINE, width=3)
    # disco (gira quando disca)
    ang = 0.0
    for c, dig in a.get("disca", []):
        tc = cue(sh, c)
        n = 10 if dig == 0 else dig
        full = 0.35 + n * 0.06
        if tc <= t < tc + full + 0.1 * n:
            u = t - tc
            ang = (n * 0.45 + 0.6) * (ease(u / 0.35) if u < 0.35 else max(0.0, 1 - (u - 0.35) / (n * 0.1 + 0.25)))
    cxd, cyd, rd = x, fy - 30, 34
    d.ellipse((cxd - rd, cyd - rd * 0.62, cxd + rd, cyd + rd * 0.62), fill=(240, 232, 210), outline=LINE, width=3)
    for k in range(10):
        aa = -math.pi * 0.35 - k * 0.5 + ang
        hx_, hy_ = cxd + math.cos(aa) * rd * 0.72, cyd + math.sin(aa) * rd * 0.72 * 0.62
        d.ellipse((hx_ - 5, hy_ - 4, hx_ + 5, hy_ + 4), fill=(120, 110, 96), outline=LINE, width=1)
    d.ellipse((cxd - 10, cyd - 7, cxd + 10, cyd + 7), fill=(200, 60, 50), outline=LINE, width=2)
    # fone
    fora = a.get("fora")
    no_gancho = not (fora and cue(sh, fora[0]) <= t < cue(sh, fora[1]))
    hy_off, mao = 0.0, None
    if a.get("sobe"):
        s0, s1 = cue(sh, a["sobe"][0]), cue(sh, a["sobe"][1])
        if t >= s0:
            hy_off = ease((t - s0) / max(s1 - s0, 0.1)) * 520
            mao = True
        if a.get("desce"):
            d0, d1 = cue(sh, a["desce"][0]), cue(sh, a["desce"][1])
            if t >= d0:
                hy_off = 520 * (1 - ease((t - d0) / max(d1 - d0, 0.1)))
                mao = t < d1 + 0.6
    if no_gancho:
        hx, hyy = x, fy - 96 - hy_off
        d.rounded_rectangle((hx - 104, hyy - 16, hx + 104, hyy + 14), 14, fill=(222, 206, 170), outline=LINE, width=4)
        for sx in (-1, 1):
            d.ellipse((hx + sx * 96 - 26, hyy - 10, hx + sx * 96 + 26, hyy + 30), fill=(222, 206, 170), outline=LINE, width=4)
        if mao:                     # o braço que vem do escuro (palito: linha fina + mão)
            d.line((hx + 20, hyy - 6, hx + 260, hyy - 360), fill=(44, 44, 52, 255), width=17)
            d.line((hx + 20, hyy - 6, hx + 260, hyy - 360), fill=(8, 8, 10, 255), width=11)
            d.ellipse((hx - 6, hyy - 28, hx + 42, hyy + 16), fill=(44, 44, 52, 255))
            d.ellipse((hx - 2, hyy - 24, hx + 38, hyy + 12), fill=(10, 10, 12, 255))
    # fio enrolado
    pts = [(x + 92, fy - 10)] + [(x + 110 + k * 4 + 8 * math.sin(k * 1.6), fy - 20 - k * 6) for k in range(10)]
    d.line(pts, fill=(200, 186, 150), width=4)


def d_gaveta(w, sh, a, t):
    """a gaveta das coisas de emergência abrindo pra frente: pilhas, durex, o terço da vó, a vela, a caixa de fósforos"""
    t0 = cue(sh, a.get("abre", 0.0))
    k = ease((t - t0) / 0.6) if t >= t0 else 0.0
    gx0, gy0, gx1, gy1 = B.CZ_GAVETA
    o = 120 * k                                  # quanto saiu (pra baixo/frente na tela)
    d = ImageDraw.Draw(w)
    if k > 0.01:
        d.polygon([(gx0 + 6, gy0), (gx1 - 6, gy0), (gx1 + 30 * k, gy0 + o), (gx0 - 30 * k, gy0 + o)], fill=(70, 50, 34), outline=LINE)
        if k > 0.4:
            pega = a.get("pega")
            sem_vela = pega is not None and t >= cue(sh, pega)
            yb = gy0 + o * 0.55
            for j in range(2):                                                                   # pilhas
                d.rounded_rectangle((gx0 + 20 + j * 34, yb - 12, gx0 + 48 + j * 34, yb + 30), 5, fill=(40, 40, 44), outline=LINE, width=2)
                d.rectangle((gx0 + 20 + j * 34, yb - 12, gx0 + 48 + j * 34, yb - 2), fill=(220, 160, 40))
            d.ellipse((gx0 + 110, yb - 18, gx0 + 170, yb + 26), fill=(200, 196, 170), outline=LINE, width=3)       # durex
            d.ellipse((gx0 + 126, yb - 6, gx0 + 154, yb + 14), fill=(70, 50, 34))
            for j in range(16):                                                                  # terço
                aa = j / 16 * 2 * math.pi
                bx, by = gx0 + 220 + math.cos(aa) * 34, yb + 2 + math.sin(aa) * 18
                d.ellipse((bx - 5, by - 5, bx + 5, by + 5), fill=(120, 80, 140), outline=LINE, width=1)
            d.line((gx0 + 220, yb + 20, gx0 + 220, yb + 46), fill=(200, 180, 90), width=4)
            d.line((gx0 + 210, yb + 30, gx0 + 230, yb + 30), fill=(200, 180, 90), width=4)
            if not sem_vela:
                d.rounded_rectangle((gx1 - 110, yb - 20, gx1 - 20, yb - 4), 4, fill=(246, 242, 228), outline=LINE, width=2)   # a vela, deitada
                d.rounded_rectangle((gx1 - 110, yb + 8, gx1 - 50, yb + 34), 3, fill=(220, 60, 40), outline=LINE, width=2)     # fósforos
                d.rectangle((gx1 - 104, yb + 14, gx1 - 56, yb + 22), fill=(250, 210, 60))
    fy0 = gy0 + o
    d.rounded_rectangle((gx0 - 30 * k, fy0, gx1 + 30 * k, gy1 + o + 10 * k), 6, fill=(150, 130, 100), outline=LINE, width=3)
    cx = (gx0 + gx1) / 2
    d.rounded_rectangle((cx - 40, fy0 + 30, cx + 40, fy0 + 44), 6, fill=(170, 170, 176), outline=LINE, width=2)


def d_fosforo(w, sh, a, t):
    """close das mãos: a caixa de fósforos e o palito riscando: riscos=[(cue, 'falha'|'quebra'|'acende')]; a vela em pé do lado
    acende em 'vela' (cue)"""
    px, py = a["pos"]
    d = ImageDraw.Draw(w)
    # vela em pé num pires (do lado)
    vx, vy = px + 230, py
    d.ellipse((vx - 60, vy - 10, vx + 60, vy + 14), fill=(200, 200, 196), outline=LINE, width=3)
    d.rounded_rectangle((vx - 16, vy - 130, vx + 16, vy), 5, fill=(246, 242, 228), outline=LINE, width=3)
    d.line((vx, vy - 130, vx, vy - 146), fill=LINE, width=3)
    # caixa de fósforos (na mão esquerda) e a mão
    d.rounded_rectangle((px - 150, py - 40, px - 20, py + 30), 6, fill=(220, 60, 40), outline=LINE, width=4)
    d.rectangle((px - 140, py - 30, px - 30, py - 10), fill=(250, 210, 60))
    d.rectangle((px - 150, py + 18, px - 20, py + 30), fill=(90, 50, 40))                         # lixa
    d.ellipse((px - 200, py - 20, px - 130, py + 50), fill=(196, 140, 104), outline=LINE, width=4)
    estado, tr = None, -9
    for c, kind in a.get("riscos", []):
        tc = cue(sh, c)
        if t >= tc:
            estado, tr = kind, tc
    u = t - tr
    # o palito: risca da direita pra esquerda pela lixa e volta pra cima
    if estado is None:
        mx, my = px + 40, py - 30
    elif u < 0.22:
        mx, my = px - 10 - 120 * (u / 0.22), py + 22
    else:
        mx, my = px - 30 + 60 * ease((u - 0.22) / 0.3), py + 22 - 70 * ease((u - 0.22) / 0.3)
    quebrado = estado == "quebra" and u >= 0.2
    comp = 46 if quebrado else 110
    d.line((mx, my, mx + comp, my - 20), fill=(236, 210, 150), width=8)
    d.ellipse((mx + comp - 4, my - 20 - 14, mx + comp + 22, my - 20 + 10), fill=(250, 238, 206), outline=LINE, width=2)   # mão direita
    if not quebrado:
        d.ellipse((mx - 12, my - 10, mx + 10, my + 10), fill=(170, 40, 30), outline=LINE, width=2)                   # cabeça do palito
    if quebrado and u < 1.2:                                                                     # o pedaço caindo
        fx_, fy_ = mx - 40 - u * 60, my + 200 * u * u
        d.line((fx_, fy_, fx_ + 50, fy_ + 10), fill=(236, 210, 150), width=8)
        d.ellipse((fx_ - 10, fy_ - 10, fx_ + 10, fy_ + 10), fill=(170, 40, 30), outline=LINE, width=2)
    if estado in ("falha", "quebra", "acende") and u < 0.4:                                      # faíscas
        rng = np.random.default_rng(int(tr * 100))
        for _ in range(14):
            ang = rng.uniform(math.pi * 0.9, math.pi * 1.9)
            r_ = rng.uniform(10, 80) * (u / 0.4)
            sx_, sy_ = px - 80 + math.cos(ang) * r_, py + 20 + math.sin(ang) * r_
            d.ellipse((sx_ - 3, sy_ - 3, sx_ + 3, sy_ + 3), fill=(255, 220, 120, int(255 * (1 - u / 0.4))))
    if estado == "acende" and u >= 0.15:
        lit_vela = a.get("vela") is not None and t >= cue(sh, a["vela"])
        if not lit_vela or t < cue(sh, a["vela"]) + 0.8:
            _chama(w, mx - 4, my - 4, t, 1.2 * min(1.0, (u - 0.15) / 0.25 + 0.3), 3)
        gs = glow_sprite(220, (255, 170, 80))
        w.alpha_composite(_alpha(gs, 0.4), (int(mx - gs.width / 2), int(my - 40 - gs.height / 2)))
    if a.get("vela") is not None and t >= cue(sh, a["vela"]):
        _chama(w, vx, vy - 140, t, 1.3, 7)
        gs = glow_sprite(320, (255, 170, 80))
        w.alpha_composite(_alpha(gs, 0.45), (int(vx - gs.width / 2), int(vy - 170 - gs.height / 2)))


def d_macaneta(w, sh, a, t):
    """a maçaneta de alavanca da porta do banheiro, girando devagar: giros=[(t0, t1)] (desce, trava na chave, volta);
    chave: cue em que a chave aparece na fechadura (gira 90° em 0,4 s)"""
    px, py = B.BA_MACANETA
    ang = 0.0
    for g0, g1 in a.get("giros", []):
        g0, g1 = cue(sh, g0), cue(sh, g1)
        if g0 <= t < g1:
            u = (t - g0) / (g1 - g0)
            ang = 32 * (ease(u / 0.45) if u < 0.45 else (1.0 if u < 0.65 else 1 - ease((u - 0.65) / 0.35)))
            if 0.4 < u < 0.65:
                ang += math.sin(t * 60) * 1.5                                                    # travando
    lay = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = 130
    d.rounded_rectangle((c - 150 + 30, c - 12, c + 6, c + 12), 10, fill=(206, 206, 210), outline=LINE, width=4)
    d.ellipse((c - 22, c - 22, c + 22, c + 22), fill=(190, 190, 196), outline=LINE, width=4)
    lay = lay.rotate(ang, center=(c, c), resample=Image.BICUBIC)
    w.alpha_composite(lay, (int(px - c), int(py - c)))
    if a.get("chave") is not None and t >= cue(sh, a["chave"]):
        kx, ky = B.BA_CHAVE
        u = min(1.0, (t - cue(sh, a["chave"])) / 0.4)
        kl = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        kd = ImageDraw.Draw(kl)
        kd.rectangle((56, 60, 64, 96), fill=(180, 180, 186), outline=LINE, width=2)
        kd.ellipse((40, 86, 80, 116), fill=(196, 196, 200), outline=LINE, width=3)
        kl = kl.rotate(-90 * ease(u), center=(60, 60), resample=Image.BICUBIC)
        w.alpha_composite(kl, (int(kx - 60), int(ky - 60)))


def d_fresta(w, sh, a, t):
    """a fresta embaixo da porta do banheiro: um fio de luar do corredor; pes=(t0, t1): dois pés parados bloqueando a luz
    (saem andando pra esquerda no fim)"""
    x0, _, x1, y1 = B.BA_PORTA
    lay = Image.new("RGBA", (x1 - x0 + 80, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((40, 22, x1 - x0 + 40, 34), fill=(120, 140, 200, int(a.get("luz", 150))))
    if a.get("pes"):
        p0, p1 = cue(sh, a["pes"][0]), cue(sh, a["pes"][1])
        if p0 <= t < p1 + 1.2:
            sx = -ease((t - p1) / 1.2) * 300 if t >= p1 else 0
            for cxp in (150, 260):
                d.rectangle((40 + cxp + sx, 18, 40 + cxp + 80 + sx, 38), fill=(0, 0, 0, 255))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)), (x0 - 40, y1 - 30))


def d_notas(w, sh, a, t):
    """a cantiga: notinhas subindo bem fracas da porta"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if not (t0 <= t < t1 + 1.0):
        return
    fs = ImageFont.truetype(WINF + "seguisym.ttf", 54)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = B.BA_PORTA
    for k in range(6):
        u = ((t - t0) * 0.28 + k / 6) % 1
        if t > t1 and u > (t - t1):
            continue
        x = x0 + 60 + (k * 67) % (x1 - x0 - 100) + math.sin(t * 1.4 + k) * 30
        y = y1 - 40 - u * 520
        d.text((x, y), "♪" if k % 2 else "♫", font=fs, fill=(220, 220, 240, int(150 * math.sin(u * math.pi))))
    w.alpha_composite(lay)


def d_vulto_estante(w, sh, a, t):
    """alguém agachado em cima da estante (palito, quase invisível no escuro): cabeça, ombros, braços finos"""
    t0 = cue(sh, a.get("de", 0.0))
    if t < t0 or (a.get("some") is not None and t >= cue(sh, a["some"])):
        return
    k = min(1.0, (t - t0) / 1.5) * a.get("forca", 1.0)
    ex0, ex1, etop, _ = B.SA_ESTANTE
    cx, base = (ex0 + ex1) / 2 + 30, etop
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = (8, 8, 12, 255)
    d.ellipse((cx - 44, base - 210, cx + 44, base - 122), fill=col)                           # cabeça
    d.line((cx, base - 122, cx - 10, base - 40), fill=col, width=14)                          # tronco curvado
    d.line((cx - 6, base - 100, cx - 70, base - 60, cx - 90, base - 6), fill=col, width=11)    # braço
    d.line((cx + 2, base - 96, cx + 60, base - 50, cx + 70, base - 4), fill=col, width=11)
    d.line((cx - 10, base - 40, cx - 60, base - 70, cx - 50, base - 2), fill=col, width=11)  # perna dobrada
    d.line((cx - 10, base - 40, cx + 40, base - 60, cx + 30, base - 2), fill=col, width=11)
    w.alpha_composite(_alpha(lay, k))


def d_viatura(w, sh, a, t):
    """luz de viatura (vermelho/azul alternando) entrando pela janela/frestas e pintando as paredes"""
    t0 = cue(sh, a.get("de", 0.0))
    if t < t0:
        return
    k = min(1.0, (t - t0) / a.get("fade", 2.0)) * a.get("forca", 1.0)
    fase = int(t * 3.2) % 2
    cor = (255, 40, 40) if fase == 0 else (40, 90, 255)
    for (x, y, r) in a.get("pontos", []):
        gs = glow_sprite(r, cor)
        w.alpha_composite(_alpha(gs, 0.3 * k), (int(x - gs.width / 2), int(y - gs.height / 2)))
    if a.get("faixas"):
        lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        off = (t * 260) % 600
        for j in range(5):
            x = -300 + j * 600 + off
            d.polygon([(x, 80), (x + 60, 80), (x + 200, 1040), (x + 140, 1040)], fill=cor + (int(28 * k),))
        w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(18)))


def d_carro_pm(w, sh, a, t):
    """viatura parada na rua (atrás do portão), giroflex alternando"""
    x, y = a.get("pos", (1500, 860))
    w0 = w
    w = Image.new("RGBA", w0.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(w)
    d.polygon([(x - 300, y - 20), (x + 300, y - 20), (x + 300, y - 110), (x + 160, y - 120), (x + 90, y - 190), (x - 140, y - 190),
               (x - 220, y - 120), (x - 300, y - 110)], fill=(232, 232, 236), outline=LINE)
    d.rectangle((x - 300, y - 90, x + 300, y - 64), fill=(30, 50, 120))
    d.text((x, y - 77), "POLÍCIA", font=font("Black", 24), fill=WHITE, anchor="mm")
    d.polygon([(x - 120, y - 180), (x + 80, y - 180), (x + 140, y - 120), (x - 190, y - 120)], fill=(60, 70, 90), outline=LINE)
    for wx in (x - 200, x + 200):
        d.ellipse((wx - 50, y - 60, wx + 50, y + 40), fill=(20, 20, 24), outline=LINE, width=4)
        d.ellipse((wx - 22, y - 32, wx + 22, y + 12), fill=(150, 150, 156))
    fase = int(t * 3.2) % 2
    d.rectangle((x - 70, y - 210, x + 70, y - 190), fill=(40, 40, 44))
    d.rectangle((x - 66, y - 208, x - 4, y - 192), fill=(255, 50, 50) if fase == 0 else (90, 20, 20))
    d.rectangle((x + 4, y - 208, x + 66, y - 192), fill=(60, 110, 255) if fase == 1 else (20, 30, 80))
    px0, px1, ptop, pbase = B.PO_PORTAO
    m = Image.new("L", w.size, 0)
    ImageDraw.Draw(m).rectangle((px0, ptop, px1, pbase), fill=255)
    w.putalpha(Image.fromarray(np.minimum(np.asarray(w.getchannel("A")), np.asarray(m))))
    w0.alpha_composite(w)
    gs = glow_sprite(300, (255, 40, 40) if fase == 0 else (40, 90, 255))
    w0.alpha_composite(_alpha(gs, 0.45), (int(x - gs.width / 2), int(y - 200 - gs.height / 2)))


def d_cobertor(w, sh, a, t):
    """cobertor xadrez nos ombros do ator a['ator']"""
    fx, fy, h = ator_pos(sh, sh["actors"][a["ator"]], t)
    top = fy - h * (SHOULDER_Y + 0.03)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bot = fy - h * 0.3
    pts = [(fx - h * 0.09, top - h * 0.02), (fx + h * 0.09, top - h * 0.02), (fx + h * 0.19, top + h * 0.06), (fx + h * 0.21, bot),
           (fx + h * 0.05, bot + h * 0.04), (fx - h * 0.08, bot + h * 0.01), (fx - h * 0.21, bot + h * 0.03), (fx - h * 0.19, top + h * 0.06)]
    d.polygon(pts, fill=(120, 96, 80, 255), outline=LINE)
    for k in range(1, 5):
        yy = top + (bot - top) * k / 5
        d.line((fx - h * 0.18, yy, fx + h * 0.19, yy), fill=(170, 60, 50, 200), width=5)
    for k in (-1, 1):
        d.line((fx + k * h * 0.08, top, fx + k * h * 0.11, bot), fill=(170, 60, 50, 200), width=5)
    d.polygon([(fx - h * 0.09, top - h * 0.02), (fx + h * 0.02, top + h * 0.05), (fx + h * 0.0, bot + h * 0.02), (fx - h * 0.04, bot)],
              fill=(100, 80, 66, 255), outline=LINE)
    w.alpha_composite(lay)


def d_tv(w, sh, a, t):
    """o jornal da manhã na TV da estante: apresentadora + tarja 'PLANTÃO' com a manchete; desliga=cue (a tela apaga)"""
    x0, y0, x1, y1 = B.SA_TV
    if a.get("desliga") is not None and t >= cue(sh, a["desliga"]):
        u = (t - cue(sh, a["desliga"])) / 0.3
        if u < 1:
            d = ImageDraw.Draw(w)
            cy = (y0 + y1) / 2
            d.rectangle((x0 + (x1 - x0) * 0.5 * u, cy - 3, x1 - (x1 - x0) * 0.5 * u, cy + 3), fill=(240, 240, 255))
        return
    tw, th = x1 - x0, y1 - y0
    key = ("tv", tuple(txt for c, txt in a.get("linhas", []) if t >= cue(sh, c))[-1:])
    if key not in _cache:
        im = Image.new("RGBA", (tw, th), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for yy in range(th):
            d.line((0, yy, tw, yy), fill=(30 + yy // 6, 60 + yy // 5, 120 + yy // 4))
        d.ellipse((tw * 0.5 - 26, 20, tw * 0.5 + 26, 76), fill=(200, 150, 116), outline=LINE, width=2)     # apresentadora
        d.chord((tw * 0.5 - 34, 12, tw * 0.5 + 34, 70), 180, 360, fill=(60, 40, 30))
        d.polygon([(tw * 0.5 - 56, th), (tw * 0.5 - 40, 86), (tw * 0.5 + 40, 86), (tw * 0.5 + 56, th)], fill=(170, 30, 40), outline=LINE)
        d.rectangle((0, th - 52, tw, th), fill=(250, 250, 250))
        d.rectangle((0, th - 52, 70, th - 30), fill=(210, 20, 30))
        d.text((35, th - 41), "PLANTÃO", font=font("Black", 12), fill=WHITE, anchor="mm")
        txt = key[1][0] if key[1] else ""
        d.text((8, th - 24), txt, font=font("ExtraBold", 13), fill=(20, 20, 24))
        d.text((tw - 8, 8), "AO VIVO", font=font("Bold", 12), fill=(255, 80, 80), anchor="ra")
        _cache[key] = im
    w.alpha_composite(_cache[key], (x0, y0))
    gs = glow_sprite(300, (140, 170, 255))
    w.alpha_composite(_alpha(gs, 0.18), (int((x0 + x1) / 2 - gs.width / 2), int((y0 + y1) / 2 - gs.height / 2)))


def d_lagrimas(w, sh, a, t):
    """lágrimas escorrendo do rosto do ator a['ator'] a partir de 'de'"""
    t0 = cue(sh, a["de"])
    if t < t0:
        return
    fx, fy, h = ator_pos(sh, sh["actors"][a["ator"]], t)
    cy = fy - h * HEAD_CY + h * HEAD_R * 0.15
    d = ImageDraw.Draw(w)
    for sx in (-1, 1):
        for k in range(2):
            u = ((t - t0) * 0.5 + k * 0.5) % 1
            x = fx + sx * h * HEAD_R * 0.36
            y = cy + u * h * HEAD_R * 0.6
            d.ellipse((x - 5, y - 7, x + 5, y + 7), fill=(150, 200, 255, int(230 * (1 - u))))


DESENHOS.update(breu=d_breu, telefone=d_telefone, gaveta=d_gaveta, fosforo=d_fosforo, macaneta=d_macaneta, fresta=d_fresta,
                notas=d_notas, vulto_estante=d_vulto_estante, viatura=d_viatura, carro_pm=d_carro_pm, cobertor=d_cobertor,
                tv=d_tv, lagrimas=d_lagrimas)


# ------------------------------------------------------------------ cartões de tela (celular com foto, bateria, bilhete, ligação)
def _tela_celular(tipo, foto=None):
    key = ("cel9", tipo)
    if key in _cache:
        return _cache[key]
    w, h = 560, 1000
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sd = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sd).rounded_rectangle((36, 40, w + 36, h + 40), 70, fill=(0, 0, 0, 190))
    im.alpha_composite(sd.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, w + 20, h + 20), 70, fill=(14, 14, 18, 255), outline=(60, 60, 66, 255), width=6)
    d.rounded_rectangle((40, 50, w, h - 10), 50, fill=(16, 18, 30, 255))
    cx = (w + 40) / 2
    pct = {"notif": "21%", "notif2": "18%", "notif3": "9%"}.get(tipo.split(":")[0], "21%")
    d.text((86, 74), "00:3" + str(len(tipo) % 9), font=font("Bold", 28), fill=(232, 232, 238))
    d.text((w - 26, 76), "Sem serviço  " + pct, font=font("SemiBold", 24), fill=(255, 120, 110), anchor="ra")
    if tipo.startswith("notif"):
        bx0, by0, bx1, by1 = 60, 300, w - 20, 700
        d.rounded_rectangle((bx0, by0, bx1, by1), 36, fill=(246, 246, 248, 255))
        d.ellipse((cx - 44, by0 + 30, cx + 44, by0 + 118), fill=(40, 120, 230))
        for r_ in (14, 26, 38):
            d.arc((cx - r_, by0 + 74 - r_, cx + r_, by0 + 74 + r_), 200, 340, fill=WHITE, width=5)
        d.text((cx, by0 + 150), "Compartilhamento", font=font("Bold", 30), fill=(30, 30, 36), anchor="mm")
        d.text((cx, by0 + 186), "por proximidade", font=font("Bold", 30), fill=(30, 30, 36), anchor="mm")
        d.text((cx, by0 + 246), "Celular do Gerson", font=font("ExtraBold", 34), fill=(200, 30, 40), anchor="mm")
        d.text((cx, by0 + 288), "quer compartilhar uma foto", font=font("SemiBold", 27), fill=(60, 60, 70), anchor="mm")
        d.line((bx0, by1 - 70, bx1, by1 - 70), fill=(220, 220, 224), width=3)
        d.line((cx, by1 - 70, cx, by1), fill=(220, 220, 224), width=3)
        d.text(((bx0 + cx) / 2, by1 - 35), "Recusar", font=font("Bold", 30), fill=(120, 120, 130), anchor="mm")
        d.text(((cx + bx1) / 2, by1 - 35), "Aceitar", font=font("Bold", 30), fill=(40, 100, 220), anchor="mm")
    elif tipo.startswith("foto:"):
        d.text((cx, 140), "Foto de: Celular do Gerson", font=font("Bold", 26), fill=(230, 230, 236), anchor="mm")
        d.text((cx, 176), "agora", font=font("SemiBold", 22), fill=(160, 160, 170), anchor="mm")
        f = foto_img(tipo[5:]).resize((w - 60, int((w - 60) * 1.25)), Image.LANCZOS)
        im.alpha_composite(f, (int(cx - f.width / 2), 220))
    _cache[key] = im
    return im


def foto_img(nome):
    """as fotos que o 'celular do Gerson' manda: renderiza a cena por outro ângulo (retrato 4:5) e envelhece como foto de flash"""
    key = ("foto9", nome)
    if key in _cache:
        return _cache[key]
    cfg = FOTOS[nome]
    fsh = dict(i=90, dur=5.0, words=[], pauses=[], actors=cfg["actors"])
    world = bg_img(cfg["bg"], cfg.get("dark", 0.0)).copy()
    for i, a in enumerate(cfg["actors"]):
        cola_ator(world, fsh, a, i, 1.0)
    cx, cy, ww = cfg["crop"]
    hh = ww * 1.25
    im = world.crop((int(cx - ww / 2), int(cy - hh / 2), int(cx + ww / 2), int(cy + hh / 2))).convert("RGB")
    if cfg.get("de_cima"):                              # de cima pra baixo: perspectiva + a borda da estante na frente
        W_, H_ = im.size
        im = im.transform((W_, H_), Image.QUAD, (-W_ * 0.25, 0, -W_ * 0.02, H_, W_ * 1.02, H_, W_ * 1.25, 0), Image.BICUBIC)
        d = ImageDraw.Draw(im)
        d.polygon([(0, 0), (W_, 0), (W_, H_ * 0.08), (0, H_ * 0.14)], fill=(40, 26, 16))
        d.polygon([(0, H_ * 0.14), (W_, H_ * 0.08), (W_, H_ * 0.1), (0, H_ * 0.17)], fill=(70, 46, 30))
    a = np.asarray(im, np.float32)
    H_, W_ = a.shape[:2]
    yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32)
    dd = np.sqrt(((xx - W_ / 2) / (W_ / 2)) ** 2 + ((yy - H_ * 0.55) / (H_ / 2)) ** 2)
    flash = cfg.get("flash", 1.6) * np.clip(1 - dd * 0.75, 0.15, 1)[..., None]      # flash estourado no meio, escuro nas bordas
    a = a * flash + np.random.default_rng(3).normal(0, 7, a.shape)
    a = a * np.array([1.0, 0.96, 0.9])
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    _cache[key] = out
    return out


def celular_card(fr, sh, t):
    cfg = sh["celular"]
    t0 = cue(sh, cfg.get("t0", 0.0))
    if t < t0 or (cfg.get("ate") is not None and t >= cue(sh, cfg["ate"])):
        return
    tipo = cfg["telas"][0][1]
    tc = t0
    for c, tp in cfg["telas"]:
        if t >= cue(sh, c):
            tipo, tc = tp, cue(sh, c)
    k = ease((t - t0) / 0.3)
    tre = math.sin(t * 80) * 6 if (t - tc) < 0.5 and tipo.startswith("notif") else 0
    pop = 1.0 + 0.05 * math.exp(-(t - tc) * 8)
    paste_center(fr, _tela_celular(tipo), OW * cfg.get("x", 0.72) + tre, OH * 0.45 + (1 - k) * 160, k, cfg.get("escala", 0.8) * pop)


def bateria_card(fr, sh, t):
    cfg = sh["bateria"]
    t0 = cue(sh, cfg.get("t0", 0.0))
    if t < t0:
        return
    k = ease((t - t0) / 0.25)
    pct = cfg["pct"]
    key = ("bat9", pct)
    if key not in _cache:
        im = Image.new("RGBA", (560, 260), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((20, 40, 470, 220), 30, fill=(14, 14, 18, 230), outline=(230, 230, 236), width=10)
        d.rounded_rectangle((470, 100, 520, 160), 10, fill=(230, 230, 236))
        cor = (235, 40, 40) if pct <= 15 else (250, 200, 40)
        d.rounded_rectangle((40, 60, 40 + int(410 * pct / 100), 200), 18, fill=cor)
        im.alpha_composite(text_img(f"{pct}%", font("Black", 110), WHITE, stroke=4), (130, 60))
        _cache[key] = im
    blink = 0.45 if pct <= 15 and int(t * 3) % 2 else 1.0
    paste_center(fr, _cache[key], OW * cfg.get("x", 0.5), OH * 0.3, k * blink, (0.8 + 0.2 * k) * 0.72)


def bilhete_card(fr, sh, t):
    """a folha de bloquinho com a letra tremida do Seu Gerson; cada linha aparece na sua deixa"""
    cfg = sh["bilhete"]
    t0 = cue(sh, cfg.get("t0", 0.0))
    if t < t0:
        return
    on = [txt for txt, c in cfg["linhas"] if t >= cue(sh, c) - 0.05]
    key = ("bil9", len(on))
    if key not in _cache:
        w, h = 1300, 860
        im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        sd = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sd).rectangle((30, 34, w + 20, h + 24), fill=(0, 0, 0, 170))
        im.alpha_composite(sd.filter(ImageFilter.GaussianBlur(14)))
        d = ImageDraw.Draw(im)
        d.rectangle((14, 14, w + 14, h + 14), fill=(252, 248, 226), outline=(200, 190, 160), width=3)
        for yy in range(112, h, 70):
            d.line((24, yy + 14, w + 4, yy + 14), fill=(170, 200, 230), width=2)
        d.line((110, 14, 110, h + 14), fill=(236, 150, 150), width=3)
        for k in range(12):
            d.ellipse((40, 60 + k * 70, 62, 82 + k * 70), fill=(220, 214, 196))
        f = ImageFont.truetype(WINF + "Inkfree.ttf", 50)
        y = 60
        rng = np.random.default_rng(5)
        for i, ln in enumerate(on):
            x = 130
            for ch in ln:
                dy = rng.normal(0, 1.4)
                d.text((x, y + dy), ch, font=f, fill=(30, 40, 110) if "FOI O MEU FILHO" not in ln else (170, 20, 20))
                x += d.textlength(ch, font=f)
            y += 70
        sh_ = Image.new("RGBA", im.size, (0, 0, 0, 0))
        _cache[key] = im
    k = ease((t - t0) / 0.35)
    paste_center(fr, _cache[key], OW / 2, OH * 0.44 + (1 - k) * 120, k, 0.86, -1.5)


def pip_card(fr, sh, t):
    """janelinha da ligação: a mãe no posto de enfermagem, falando no telefone (canto superior direito)"""
    cfg = sh["pip"]
    t0 = cue(sh, cfg.get("t0", 0.0))
    t1 = cue(sh, cfg["t1"]) if cfg.get("t1") is not None else 1e9
    if t < t0 or t >= t1 + 0.3:
        return
    k = ease((t - t0) / 0.3) * (1 - ease((t - t1) / 0.3))
    sub = bg_img(cfg["bg"]).copy()
    for i, a in enumerate(cfg["actors"]):
        cola_ator(sub, sh, a, 60 + i, t)
    cx, cy, ww = cfg["crop"]
    hh = ww * 0.75
    im = sub.crop((int(cx - ww / 2), int(cy - hh / 2), int(cx + ww / 2), int(cy + hh / 2))).resize((640, 480), Image.BILINEAR)
    if cfg.get("chiado") and any(cue(sh, a_) <= t < cue(sh, b_) for a_, b_ in cfg["chiado"]):
        arr = np.asarray(im, np.float32)
        arr = arr * 0.6 + np.random.default_rng(int(t * 30)).normal(110, 60, arr.shape[:2] + (1,))
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    box = Image.new("RGBA", (664, 548), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle((0, 0, 663, 547), 26, fill=(14, 14, 18, 240), outline=(240, 240, 240), width=5)
    m = Image.new("L", (640, 480), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 639, 479), 18, fill=255)
    box.paste(im, (12, 12), m)
    bd.ellipse((24, 504, 44, 524), fill=(60, 220, 90))
    bd.text((56, 514), cfg.get("rotulo", "MÃE • plantão"), font=font("Bold", 28), fill=WHITE, anchor="lm")
    paste_center(fr, box, OW * cfg.get("x", 0.22), OH * cfg.get("y", 0.55), k, 0.82)


def extras_frame(fr, sh, t, x0, y0, sc):
    if sh.get("celular"):
        celular_card(fr, sh, t)
    if sh.get("bateria"):
        bateria_card(fr, sh, t)
    if sh.get("bilhete"):
        bilhete_card(fr, sh, t)
    if sh.get("pip"):
        pip_card(fr, sh, t)
    if sh.get("xicaras") is not None:
        xicaras_card(fr, sh, t)
    if sh.get("tint"):
        tint_card(fr, sh, t)


def bg_atual(sh, t):
    nome = sh["bg"]
    for c, nm in sh.get("bg_troca", []):
        if t >= cue(sh, c):
            nome = nm
    return nome


def title_frame(t, dur):
    """cartão de título do Ep. 9 (16:9): a sala no escuro desfocada, a chama de vela tremendo, moldura dourada"""
    if "title_bg9" not in _cache:
        im = bg_img("sala_escura").convert("RGB").resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(10))
        _cache["title_bg9"] = Image.fromarray((np.asarray(im, np.float32) * 0.5).astype(np.uint8)).convert("RGBA")
    fr = _cache["title_bg9"].copy()
    k = ease(t / 0.3) * (1 - ease((t - dur + 0.3) / 0.3))
    fl = 0.5 + 0.12 * math.sin(t * 17) + 0.08 * math.sin(t * 29)
    paste_center(fr, glow_sprite(420, (255, 160, 70)), OW * 0.5, OH * 0.78, fl * k, 1.0)
    box = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bx0, by0, bx1, by1 = 300, 280, OW - 300, 760
    gold = (214, 170, 80)
    bd.rectangle((bx0, by0, bx1, by1), outline=gold + (230,), width=4)
    bd.rectangle((bx0 + 14, by0 + 14, bx1 - 14, by1 - 14), outline=gold + (120,), width=2)
    for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        bd.polygon([(cx_, cy_ - 14), (cx_ + 14, cy_), (cx_, cy_ + 14), (cx_ - 14, cy_)], fill=gold + (255,))
    box.putalpha(box.getchannel("A").point(lambda v: int(v * k)))
    fr.alpha_composite(box)
    s = 1.0 + 0.08 * (1 - ease(t / 0.4))
    paste_center(fr, text_img("A NOITE DO", font("ExtraBold", 70), (240, 214, 150), glow=(255, 180, 60)), OW / 2, 400, k, s)
    paste_center(fr, text_img("APAGÃO", font("Black", 190), (255, 60, 40), glow=(255, 40, 20)), OW / 2, 540, k, s)
    paste_center(fr, text_img("uma história do Caso Assombrado", font("Bold", 40), (230, 220, 200)), OW / 2, 690, k * 0.9)
    _chama_fr = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    _chama(_chama_fr, 100, 160, t, 2.2, 1)
    paste_center(fr, _chama_fr, OW / 2, OH * 0.86, k, 1.0)
    fr.alpha_composite(vignette())
    return fr


# ------------------------------------------------------------------ quadro
def render_frame(sh, f, groups):
    t = f / FPS
    dur = sh["dur"]
    if sh.get("title"):
        fr = title_frame(t, dur)
        faixa_short(fr)
        return fr.convert("RGB")
    fx = sh.get("fx", {})
    world = bg_img(bg_atual(sh, t), sh.get("dark", 0.0)).copy()
    if sh.get("monitors"):
        monitors_overlay(world, sh, t)
    if sh.get("manequim"):
        manequim(world, sh, t)
    if sh.get("escada"):
        escada_overlay(world, sh, t)
    if sh.get("cortina"):
        cortina(world, sh, t)
    if sh.get("radio"):
        radio_overlay(world, sh, t)
    if sh.get("farois"):
        farois(world, sh, t)
    if sh.get("marca"):
        regra_marcada(world, sh, t)
    if sh.get("porta") is not None:
        porta_casa(world, sh, t)
    if sh.get("trilha"):
        trilha(world, sh, t)
    if sh.get("sombra") is not None:
        sombra_outro(world, sh, t)
    if sh.get("noite_janela"):
        janela_noite(world)
    if sh.get("geladeira"):
        geladeira_aberta(world, sh, t)
    if sh.get("rec"):
        rec_celular(world, sh, t)
    if sh.get("porta_pr"):
        porta_aberta(world, sh, t)
    if sh.get("vulto") is not None:
        vulto(world, sh, t)
    if sh.get("feed"):
        feed(world, sh, t)
    if sh.get("bg") == "sala_vig":
        terminal(world, sh, t)
    if sh.get("bg") in ("sala_vig", "sala_modelo", "sv_frente"):
        led_camera(world, sh, t)
    if sh.get("luz_botao"):
        luz_botao(world, sh, t)
    if sh.get("luz_verde"):
        luz_verde(world, sh, t)
    if sh.get("porta_qr"):
        porta_quarto(world, sh, t)
    if sh.get("quadros_sofa") is not None:
        quadros_sofa(world, sh, t)
    if sh.get("bg") == "pinturas":
        palavras(world, sh, t)
    tags = []
    camada = Image.new("RGBA", world.size, (0, 0, 0, 0)) if sh.get("vidro") else world
    for i, a in enumerate(sh.get("actors", [])):
        head = cola_ator(camada, sh, a, i, t)
        if head is not None:
            tags.append(head)
    if camada is not world:                     # do lado de fora: só aparece dentro do vidro da porta
        x0_, y0_, x1_, y1_ = B.ENT_DOOR
        mask = Image.new("L", world.size, 0)
        ImageDraw.Draw(mask).rectangle((x0_ + 11, y0_ + 11, x1_ - 11, y1_ - 11), fill=255)
        camada.putalpha(Image.fromarray(np.minimum(np.asarray(camada.getchannel("A")), np.asarray(mask))))
        world.alpha_composite(camada)
    if sh.get("vapor"):
        vapor(world, sh, t)
    if sh.get("cushion"):     # assento da cadeira por cima do quadril -> parece sentado
        world.alpha_composite(bg_img(sh["bg"], sh.get("dark", 0.0)).crop(SEAT_BOX), SEAT_BOX[:2])
    if sh.get("vidro"):
        vidro_por_cima(world)
    if sh.get("frente"):                       # encosto da cadeira / batente por cima dos atores
        if "frente_" + sh["bg"] not in _cache:
            _cache["frente_" + sh["bg"]] = Image.open(os.path.join(BG, sh["bg"] + "_frente.png")).convert("RGBA")
        world.alpha_composite(_cache["frente_" + sh["bg"]])
    z0, z1, (cx0, cy0), (cx1, cy1) = sh["cam"]
    u = ease(min(1, t / max(dur * 0.85, 0.1)))
    z = z0 + (z1 - z0) * u
    for p in sh.get("punch", []):
        tp = cue(sh, p)
        if t >= tp:
            z *= 1 + 0.07 * math.exp(-(t - tp) * 7) + 0.025 * (1 - math.exp(-(t - tp) * 7))
    cx, cy = cx0 + (cx1 - cx0) * u, cy0 + (cy1 - cy0) * u
    for tc_, (zc_, (ccx_, ccy_)) in sh.get("cams", []):     # cortes secos de câmera dentro da cena
        tcc = cue(sh, tc_)
        if t >= tcc:
            z, cx, cy = zc_ * (1 + 0.03 * (t - tcc)), ccx_, ccy_
            for p in sh.get("punch", []):
                tp = cue(sh, p)
                if t >= tp:
                    z *= 1 + 0.07 * math.exp(-(t - tp) * 7) + 0.025 * (1 - math.exp(-(t - tp) * 7))
    jx = math.sin(t * 0.9) * 6 + math.sin(t * 1.7) * 3
    jy = math.sin(t * 1.1) * 5
    if "shake" in fx:
        s0, s1 = cue(sh, fx["shake"][0]), cue(sh, fx["shake"][1])
        if s0 <= t <= s1:
            k = 1 - (t - s0) / max(s1 - s0, 0.1) * 0.6
            jx += (math.sin(t * 61) * 16 + math.sin(t * 37) * 9) * k
            jy += math.sin(t * 53) * 13 * k
    vw, vh = WW / z, WH / z
    x0 = min(max(cx * WW - vw / 2 + jx, 0), WW - vw)
    y0 = min(max(cy * WH - vh / 2 + jy, 0), WH - vh)
    fr = world.resize((OW, OH), Image.BILINEAR, box=(x0, y0, x0 + vw, y0 + vh))
    sc = OW / vw
    if sh.get("beam"):
        beam(fr, sh, t, x0, y0, sc)
    if sh.get("luz"):
        luz(fr, sh["luz"])
    if sh.get("cctv"):
        fr = cctv(fr, sh, t)
    if sh.get("camhd"):
        fr = camhd(fr, sh, t)
    if sh.get("preto"):
        fr = sem_sinal(fr, sh, t)
    fr.alpha_composite(vignette())
    if sh.get("apaga"):
        apaga(fr, sh, t)
    if sh.get("red_flash"):
        tr = cue(sh, sh["red_flash"])
        if t >= tr:
            fr.alpha_composite(Image.new("RGBA", (OW, OH), (170, 0, 0, int(110 * math.exp(-(t - tr) * 3)))))
    if sh.get("red_pulse"):
        fr.alpha_composite(Image.new("RGBA", (OW, OH), (120, 0, 0, int(30 + 25 * math.sin(t * 5)))))
    if sh.get("flash"):
        tf = cue(sh, sh["flash"])
        if tf <= t < tf + 0.3:
            fr.alpha_composite(Image.new("RGBA", (OW, OH), (255, 255, 255, int(230 * (1 - (t - tf) / 0.3)))))
    if sh.get("pops"):
        pops(fr, sh, t, x0, y0, sc)
    extras_frame(fr, sh, t, x0, y0, sc)
    if sh.get("phone"):
        phone_card(fr, sh, t)
    if sh.get("alerta"):
        alerta_card(fr, sh, t)
    if sh.get("chat"):
        chat_card(fr, sh, t)
    if sh.get("anuncio"):
        anuncio_card(fr, sh, t)
    if sh.get("rotulos"):
        rotulos(fr, sh, t, x0, y0, sc)
    if sh.get("papel"):
        papel_card(fr, sh, t)
    if sh.get("gravacao"):
        gravacao_card(fr, sh, t)
    if sh.get("tag"):
        txt, (tx, ty), tc = sh["tag"]
        t0 = cue(sh, tc)
        if t >= t0:
            k = ease((t - t0) / 0.2) * (1 - ease((t - t0 - 1.8) / 0.3))
            hx, hy = (tx * WW - x0) * sc, (ty * WH - y0) * sc
            d = ImageDraw.Draw(fr)
            if k > 0.05:
                d.line((hx, hy - 20, hx, hy - 110), fill=YELLOW + (int(255 * k),), width=4)
            paste_center(fr, text_img(txt, font("ExtraBold", 46), YELLOW), hx, hy - 150, k, 0.85 + 0.15 * k)
    for name, idx, t0 in sh.get("tags", []):
        t0 = cue(sh, t0)
        if t >= t0 and idx < len(tags):
            k = ease((t - t0) / 0.2)
            hx, hy = (tags[idx][0] - x0) * sc, (tags[idx][1] - y0) * sc
            paste_center(fr, text_img(name, font("ExtraBold", 40), YELLOW), hx, max(40, hy - 10), k, 0.8 + 0.2 * k)
    if sh.get("clock_card"):
        clock_card(fr, sh, t)
    if sh.get("slam"):
        slam(fr, sh, t)
    if sh.get("chapter"):
        k = ease((t - 0.1) / 0.3) * (1 - ease((t - 2.4) / 0.35))
        if k > 0:
            im = chapter_img(*sh["chapter"])
            paste_center(fr, im, 50 + im.width / 2, 130, k)
    if sh.get("cta"):
        cta_card(fr, t, sh.get("pergunta", "VOCÊ RESPONDERIA?"))
    if sh.get("cta_chupa") is not None:
        cta_chupa(fr, sh, t)
    faixa_short(fr)
    if sh.get("fim_short"):
        fim_card(fr, sh, t)
    wm = text_img(HANDLE, font("SemiBold", 26), WHITE)
    paste_center(fr, wm, OW - wm.width / 2 - 24, OH - 34, 0.55)
    if not sh.get("nocap"):
        for gi, grp in enumerate(groups):
            g_end = groups[gi + 1][0][0] if gi + 1 < len(groups) else grp[-1][1] + 0.5
            if grp[0][0] - 0.05 <= t < g_end:
                ks = [j for j, w in enumerate(grp) if w[0] - 0.05 <= t]
                im = caption_img(grp, ks[-1] if ks else 0)
                pop = 1.0 + 0.1 * (1 - ease((t - grp[0][0]) / 0.1))
                s_ = pop * min(1.0, CAP_MAXW / im.width)
                if sh.get("bg") in ("folha", "folha2"):     # legenda em cima de texto: faixa escura atrás
                    bw, bh = im.width * s_ - 40, CAP_SIZE * 1.55
                    ov = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
                    ImageDraw.Draw(ov).rounded_rectangle((OW / 2 - bw / 2, CAP_Y - bh / 2, OW / 2 + bw / 2, CAP_Y + bh / 2), 26, fill=(8, 6, 6, 185))
                    fr.alpha_composite(ov)
                paste_center(fr, im, OW / 2, CAP_Y, 1.0, s_)
                break
    if sh.get("end_fade"):
        k = ease((t - (dur - 0.8)) / 0.6)
        if k > 0:
            fr.alpha_composite(Image.new("RGBA", (OW, OH), (0, 0, 0, int(255 * k))))
    if t < 0.06 and sh["i"] > 0:
        fr.alpha_composite(Image.new("RGBA", (OW, OH), (255, 255, 255, 60)))
    return fr.convert("RGB")


# ------------------------------------------------------------------ render
def shot_key(sh):
    clean = {k: v for k, v in sh.items() if k not in ("vo", "words", "start", "i", "pauses")}
    src = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("ep9.py", "rig.py", "chars.py", "cast.py", "bgs.py"))
    src = src.split("# === ÁUDIO ===")[0]
    usados = {sh.get("bg", "sala_vig")} | {n for _, n in sh.get("bg_troca", [])} | {a["layer"] for a in sh.get("actors", []) if a.get("layer")}
    if sh.get("pip"):
        usados.add(sh["pip"]["bg"])
    if sh.get("amb"):
        usados.add(sh["amb"]["mask"])
    for _, tp in (sh.get("celular") or {}).get("telas", []):
        if tp.startswith("foto:"):
            usados |= {FOTOS[tp[5:]]["bg"]} | {a["layer"] for a in FOTOS[tp[5:]]["actors"] if a.get("layer")}
    bgsig = "".join(str(os.path.getmtime(os.path.join(BG, n + ".png"))) for n in sorted(usados) if os.path.exists(os.path.join(BG, n + ".png")))
    return hashlib.md5((repr(clean) + repr(sh.get("words")) + src + bgsig).encode()).hexdigest()[:8]


def render_shot(args):
    sh, path = args
    if os.path.exists(path):
        return path
    groups = caption_groups(sh["words"])
    tmp = path[:-4] + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-threads", "2", tmp],
                         stdin=subprocess.PIPE, creationflags=LOWPRIO)
    for f in range(sh["nframes"]):
        p.stdin.write(render_frame(sh, f, groups).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg falhou")
    os.replace(tmp, path)
    return path


# === ÁUDIO ===
def lp(x, a):
    k = max(1, int(1 / max(a, 1e-4)))
    c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
    idx = np.arange(len(x))
    lo = np.clip(idx - k, 0, len(x))
    return ((c[idx + 1] - c[lo]) / np.maximum(idx + 1 - lo, 1)).astype(np.float32)


def env_ad(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1) * np.exp(-np.maximum(t - a, 0) / d)


def noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def s_whoosh(seed=0):
    n = int(0.5 * SR)
    x = noise(n, seed)
    x = lp(x, 0.2) - lp(x, 0.01)
    return x * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 / (np.abs(x).max() + 1e-9)


def s_boom():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    return np.tanh(np.sin(2 * np.pi * np.cumsum(30 + 50 * np.exp(-t * 6)) / SR) * np.exp(-t * 2.2) * 1.8).astype(np.float32)


def s_hit():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(70 + 90 * np.exp(-t * 18)) / SR) * np.exp(-t * 7)
    return np.tanh((body + noise(n, 3) * np.exp(-t * 40) * 0.4) * 1.5).astype(np.float32)


def s_sting():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    x = sum(np.sign(np.sin(2 * np.pi * f * t)) * 0.2 for f in (466.2, 493.9, 523.3, 987.8)).astype(np.float32)
    return lp(x, 0.25) * env_ad(n, 0.01, 0.6)


def s_creak():
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    f = 160 + 50 * np.sin(2 * np.pi * 2 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sin(2 * np.pi * 31 * t))
    return (lp(x.astype(np.float32), 0.3) * env_ad(n, 0.05, 0.45)).astype(np.float32)


def s_heartbeat(dur):
    n = int(max(dur, 0.1) * SR)
    out = np.zeros(n, np.float32)
    beat = (np.sin(2 * np.pi * 52 * np.arange(int(0.18 * SR)) / SR) * env_ad(int(0.18 * SR), 0.005, 0.05)).astype(np.float32)
    for s in np.arange(0, dur, 0.7):
        for off, g in ((0, 1.0), (0.2, 0.7)):
            i = int((s + off) * SR)
            e = min(n, i + len(beat))
            if e > i:
                out[i:e] += beat[: e - i] * g
    return np.tanh(out * 2.5)


def s_wind(dur):
    n = int(dur * SR)
    x = lp(noise(n, 11), 0.004) * 10
    return x * np.minimum(1, np.arange(n) / SR / 0.8) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.25 * np.arange(n) / SR))


def s_crickets(dur, seed=5):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(seed)
    pl = int(0.018 * SR)
    pt = np.arange(pl) / SR
    for f0 in (4300, 4950):
        pulse = (np.sin(2 * np.pi * f0 * pt) * np.sin(np.pi * pt / pt[-1]) ** 2).astype(np.float32)
        s = rng.random() * 0.5
        while s < dur:
            for j in range(3):
                i = int((s + j * 0.03) * SR)
                e = min(n, i + pl)
                if e > i:
                    out[i:e] += pulse[: e - i] * (0.7 if f0 > 4500 else 1.0)
            s += 0.55 + rng.random() * 0.35
    return out


def s_click():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    x = noise(n, 8) * np.exp(-t * 300) * 0.8
    x += np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 45) * 0.5 + np.sin(2 * np.pi * 3900 * t) * np.exp(-t * 60) * 0.3
    i = int(0.06 * SR)
    x[i:] += (noise(n - i, 9) * np.exp(-t[: n - i] * 400) * 0.6)
    return x.astype(np.float32)


def s_jingle():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(12)
    for s in (0.0, 0.12, 0.2, 0.33, 0.45, 0.6):
        i = int(s * SR)
        tt = t[: n - i]
        for f in rng.uniform(3000, 7500, 4):
            out[i:] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(20, 40)) * 0.18).astype(np.float32)
    return out


def s_steps(dur=1.8):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    sl = int(0.12 * SR)
    st = np.arange(sl) / SR
    step = (lp(noise(sl, 4), 0.02) * 8 * np.exp(-st * 35) + np.sin(2 * np.pi * 85 * st) * np.exp(-st * 30) * 0.6).astype(np.float32)
    for s in np.arange(0, dur - 0.1, 0.42):
        i = int(s * SR)
        out[i:i + sl] += step[: n - i]
    return out


def s_tick(dur):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    tl = int(0.03 * SR)
    tt = np.arange(tl) / SR
    tk = (np.sin(2 * np.pi * 3200 * tt) * np.exp(-tt * 200)).astype(np.float32)
    for k, s in enumerate(np.arange(0.2, dur, 1.0)):
        i = int(s * SR)
        e = min(n, i + tl)
        out[i:e] += tk[: e - i] * (1.0 if k % 2 == 0 else 0.7)
    return out


# melodia do assobiador: "da da dada da dum" (alegre, em ré maior)
MELODY = [(1174.7, 0.24), (1174.7, 0.24), (987.8, 0.13), (1174.7, 0.15), (1318.5, 0.3), (880.0, 0.55), (None, 0.4)]


def s_whistle(reps=2, seed=1):
    seq = MELODY * reps
    tot = sum(d for _, d in seq)
    n = int(tot * SR)
    freq = np.zeros(n, np.float32)
    amp = np.zeros(n, np.float32)
    i = 0
    lastf = 1174.7
    for f, d in seq:
        m = int(d * SR)
        e = min(n, i + m)
        freq[i:e] = f or lastf
        if f:
            k = np.arange(e - i) / SR
            amp[i:e] = np.minimum(k / 0.025, 1) * np.minimum(np.maximum(d - 0.03 - k, 0) / 0.04, 1)
            lastf = f
        i = e
    freq = lp(freq, 1 / (0.018 * SR))                      # portamento
    t = np.arange(n) / SR
    vib = 1 + 0.010 * np.sin(2 * np.pi * 5.6 * t) * np.clip(amp, 0, 1)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    x = np.sin(ph) + 0.06 * np.sin(2 * ph)
    br = noise(n, seed)
    br = (lp(br, 0.5) - lp(br, 0.08)) * 0.18
    x = (x + br) * lp(amp, 1 / (0.004 * SR))
    out = x.copy()                                          # eco de rua (3 reflexões)
    for dl, g in ((0.043, 0.35), (0.091, 0.22), (0.157, 0.14)):
        k = int(dl * SR)
        out[k:] += x[:-k] * g
    out = np.nan_to_num(out)
    return (out / (np.abs(out).max() + 1e-9)).astype(np.float32)


def whistle_dist(prof, reps=2):
    """prof: lista de (u, ganho, brilho) ao longo do assobio -> aproxima/afasta"""
    x = s_whistle(reps)
    n = len(x)
    u = np.linspace(0, 1, n)
    g = np.interp(u, [p[0] for p in prof], [p[1] for p in prof])
    b = np.interp(u, [p[0] for p in prof], [p[2] for p in prof])
    dull = lp(x, 1 / 14)
    return np.nan_to_num((x * b + dull * (1 - b)) * g).astype(np.float32)


def s_chime():
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for k, f in enumerate((1568, 2093, 2637, 3136)):
        i = int(k * 0.06 * SR)
        tt = t[: n - i]
        out[i:] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5) * 0.25).astype(np.float32)
    return out


def s_beeps(dur):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    bl = int(0.09 * SR)
    b = (np.sin(2 * np.pi * 980 * np.arange(bl) / SR) * np.minimum(1, (bl - np.arange(bl)) / 200)).astype(np.float32)
    for s in np.arange(0.1, dur, 0.36):
        i = int(s * SR)
        e = min(n, i + bl)
        out[i:e] += b[: e - i]
    return out


def s_vent(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = lp(noise(n, 31), 0.03) - lp(noise(n, 31), 0.003)
    return (x * 6 * np.clip(np.sin(2 * np.pi * 0.4 * t), 0, 1) ** 2).astype(np.float32)


def s_knock():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    x = lp(noise(n, 41), 0.05) * 6 * np.exp(-t * 60) + np.sin(2 * np.pi * np.cumsum(140 - 40 * t) / SR) * np.exp(-t * 22)
    return np.tanh(x * 1.6).astype(np.float32)


def s_knock3():
    n = int(1.1 * SR)
    out = np.zeros(n, np.float32)
    k = s_knock()
    for s in (0.0, 0.28, 0.56):
        i = int(s * SR)
        out[i:i + len(k)] += k[: n - i]
    return out


def s_knocks(dur):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    k = s_knock()
    rng = np.random.default_rng(9)
    s = 0.0
    while s < dur - 0.3:
        i = int(s * SR)
        e = min(n, i + len(k))
        out[i:e] += k[: e - i] * rng.uniform(0.5, 1.1)
        s += rng.uniform(0.09, 0.22)
    return np.tanh(out).astype(np.float32)


def s_taps(dur):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    tl = int(0.05 * SR)
    tt = np.arange(tl) / SR
    tp = (np.sin(2 * np.pi * 2300 * tt) * np.exp(-tt * 120) + noise(tl, 2) * np.exp(-tt * 300) * 0.4).astype(np.float32)
    for s in np.arange(0.0, dur - 0.6, 1.3):
        for j in range(3):
            i = int((s + j * 0.22) * SR)
            e = min(n, i + tl)
            out[i:e] += tp[: e - i]
    return out


def s_rattle():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    x = (lp(noise(n, 51), 0.2) - lp(noise(n, 51), 0.02)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * t))) * np.minimum(1, (0.6 - t) / 0.1)
    i = int(0.5 * SR)
    x[i:] += noise(n - i, 52) * np.exp(-np.arange(n - i) / SR * 80) * 1.2
    return (x * 2).astype(np.float32)


def _formant(x, formants, floor=0.03):
    """filtro de formantes via FFT (envelope estático de vogal)"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = np.full_like(f, floor)
    for F, B, A in formants:
        H += A / (1 + ((f - F) / B) ** 2)
    return np.fft.irfft(X * H, len(x)).astype(np.float32)


def s_scream(seed=61, f_peak=880, dur=1.6):
    rng = np.random.default_rng(seed)
    pre = int(0.28 * SR)                                    # puxada de ar antes do grito
    inh = noise(pre, seed + 1)
    inh = _formant(inh, [(1200, 500, 1.0), (2600, 700, 0.5)]) * np.sin(np.linspace(0, np.pi, pre)) ** 2 * 0.25
    n = int(dur * SR)
    t = np.arange(n) / SR
    contour = np.interp(t, [0, 0.12, 0.5, dur - 0.35, dur], [f_peak * 0.55, f_peak, f_peak * 1.04, f_peak * 0.94, f_peak * 0.62])
    jitter = lp(rng.standard_normal(n).astype(np.float32), 1 / (0.03 * SR)) * 40
    vib = 1 + 0.025 * np.sin(2 * np.pi * (6.5 + np.sin(t * 2)) * t)
    f0 = contour * vib * (1 + jitter * 0.01)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    src = np.zeros(n, np.float32)
    for k in range(1, 11):                                  # voz "apertada": muitos harmônicos
        src += (np.sin(ph * k + rng.random() * 6) / k ** 0.7).astype(np.float32)
    src += 0.35 * np.sin(ph * 0.5) * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t))      # sub-harmônico = aspereza
    rough = 1 + 0.35 * lp(rng.standard_normal(n).astype(np.float32), 1 / (0.012 * SR)) * 6
    src = src * rough + noise(n, seed + 2) * 0.5             # ar/rouquidão
    voc = _formant(src, [(1050, 150, 1.0), (1700, 190, 0.75), (3300, 280, 0.4), (4400, 380, 0.22)])
    env = np.minimum(t / 0.05, 1) * np.minimum(np.maximum(dur - t, 0) / 0.4, 1) * (0.85 + 0.15 * np.minimum(t / 0.5, 1))
    voc = np.tanh(voc / (np.abs(voc).max() + 1e-9) * 2.2 * env)
    out = np.concatenate([inh, voc.astype(np.float32)])
    wet = out.copy()                                        # reverb de sala
    for dl, g in ((0.031, 0.32), (0.047, 0.25), (0.073, 0.18), (0.11, 0.12), (0.17, 0.07)):
        k = int(dl * SR)
        wet[k:] += out[:-k] * g
    return np.nan_to_num(wet / (np.abs(wet).max() + 1e-9)).astype(np.float32)


def s_hum(dur=3.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((60, 0.5), (120, 0.35), (180, 0.2), (240, 0.1)))
    return (x * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t)) * np.minimum(t / 0.8, 1) * np.minimum((dur - t) / 0.3, 1)).astype(np.float32)


def s_birds(dur):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(71)
    s = 0.3
    while s < dur - 0.3:
        cl = int(rng.uniform(0.06, 0.14) * SR)
        ct = np.arange(cl) / SR
        f = rng.uniform(3000, 4800) + rng.uniform(-1500, 1500) * ct / ct[-1]
        ch = (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * ct / ct[-1]) ** 2).astype(np.float32)
        i = int(s * SR)
        e = min(n, i + cl)
        out[i:e] += ch[: e - i] * 0.6
        s += rng.uniform(0.12, 0.7)
    return out


def mimic(data):
    """voz 'papagaio': igual à da mãe, mas tremida e duplicada"""
    t = np.arange(len(data)) / SR
    x = data * (0.55 + 0.45 * np.sin(2 * np.pi * 31 * t))
    k = int(0.019 * SR)
    x[k:] += data[:-k] * 0.5
    return (x / (np.abs(x).max() + 1e-9) * np.abs(data).max()).astype(np.float32)


def _pad_voice(f, t, seed):
    """corda sintética: 3 dentes-de-serra levemente desafinados, filtrados"""
    x = np.zeros_like(t, dtype=np.float32)
    for k, det in enumerate((-0.004, 0.0, 0.005)):
        ph = (f * (1 + det) * t + 0.13 * k + seed * 0.37) % 1.0
        x += (2 * ph - 1).astype(np.float32)
    return lp(lp(x, 1 / 10), 1 / 10)


def music(total):
    """trilha tensa e baixa: cordas em lá menor (Am-F-Dm-E), nota aguda sustentada, piano esparso, grave leve"""
    n = int(total * SR) + SR
    t = np.arange(n) / SR
    m = np.zeros(n, np.float32)
    chords = [(110.0, 130.8, 164.8), (87.3, 130.8, 174.6), (73.4, 146.8, 174.6), (82.4, 123.5, 207.7)]
    seg = 4.0
    for ci, start in enumerate(np.arange(0, total + seg, seg)):
        a, b = int(start * SR), min(n, int((start + seg + 1.0) * SR))
        if a >= n:
            break
        tt = t[a:b]
        lt = tt - start
        env = np.minimum(lt / 1.2, 1) * np.minimum(np.maximum(seg + 1.0 - lt, 0) / 1.0, 1)
        for j, f in enumerate(chords[ci % 4]):
            for octv in (1, 2):
                m[a:b] += _pad_voice(f * octv, tt, ci * 3 + j) * env.astype(np.float32) * (0.16 if octv == 1 else 0.07)
    # nota aguda tensa (mi) com vibrato lento e respiração
    hi = np.sin(2 * np.pi * 659.3 * t + 0.8 * np.sin(2 * np.pi * 4.8 * t) * 0.02 * 659.3 / 4.8) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    m += (hi * 0.045).astype(np.float32)
    # piano esparso (notas da escala menor, graves)
    rng = np.random.default_rng(23)
    notes = [220.0, 246.9, 261.6, 329.6, 349.2, 196.0, 164.8]
    pl = int(2.5 * SR)
    pt_ = np.arange(pl) / SR
    s_ = 1.5
    while s_ < total - 2:
        f = notes[rng.integers(len(notes))]
        tone = sum(np.sin(2 * np.pi * f * k * pt_) * (0.6 / k ** 1.4) * np.exp(-pt_ * (1.8 + k * 0.9)) for k in range(1, 6))
        tone *= np.minimum(pt_ / 0.004, 1)
        i = int(s_ * SR)
        m[i:i + pl] += tone[: n - i].astype(np.float32) * 0.22
        s_ += rng.uniform(1.8, 3.6)
    # grave suave (audível em celular: 110 Hz, não 46)
    m += (np.sin(2 * np.pi * 55 * t) * 0.08 + np.sin(2 * np.pi * 110 * t) * 0.05 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t))).astype(np.float32)
    fade = np.minimum(t / 2.0, 1) * np.minimum(np.maximum(total - t, 0) / 2.0, 1)
    return np.nan_to_num(m * fade).astype(np.float32)


def tense_voice(data):
    """narradora mais contida: tira brilho e põe um eco curto de cômodo"""
    dark = lp(data, 1 / 3)
    x = data * 0.55 + dark * 0.45
    out = x.copy()
    for dl, g in ((0.019, 0.14), (0.033, 0.1), (0.051, 0.07), (0.083, 0.04)):
        k = int(dl * SR)
        out[k:] += x[:-k] * g
    return (out / (np.abs(out).max() + 1e-9) * np.abs(data).max()).astype(np.float32)


def envelope(x, attack=0.03, release=0.35):
    a = np.abs(x).astype(np.float64)

    def mavg(v, sec):
        k = max(1, int(sec * SR))
        c = np.concatenate([[0.0], np.cumsum(v)])
        idx = np.arange(len(v))
        lo, hi = np.clip(idx - k // 2, 0, len(v)), np.clip(idx + k // 2, 0, len(v))
        return (c[hi] - c[lo]) / np.maximum(hi - lo, 1)
    fast = mavg(a, attack)
    return np.maximum(fast, mavg(fast, release))



# ------------------------------------------------------------------ sons novos do ep. 4
def s_plim():
    """notificação de celular (duas notas)"""
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for st, f in ((0.0, 1318.5), (0.11, 1975.5)):
        i = int(st * SR)
        tt = t[: n - i]
        out[i:] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9) * 0.5).astype(np.float32)
    return out


def s_lock():
    """trava da porta de vidro: estalo metálico + baque"""
    x = s_click()
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * np.cumsum(120 - 60 * t) / SR) * np.exp(-t * 18) * 0.8
    out = np.zeros(n, np.float32)
    out[: len(x)] += x
    out += thump.astype(np.float32)
    return np.tanh(out * 1.3).astype(np.float32)


def s_ac(dur):
    """ar-condicionado central: chiado grave e constante"""
    n = int(dur * SR)
    x = lp(noise(n, 77), 0.02) * 9
    x = x - lp(x, 0.002)
    return (x * np.minimum(1, np.arange(n) / SR / 0.5)).astype(np.float32)


def s_static(dur):
    """chiado de rádio comunicador"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(n, 88) - lp(noise(n, 88), 0.05)
    return (x * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 7 * t))) * np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.1)).astype(np.float32)


def s_horn():
    """buzina de carro longa, vinda de fora (abafada pelo vidro)"""
    n = int(1.3 * SR)
    t = np.arange(n) / SR
    x = sum(np.sign(np.sin(2 * np.pi * f * t)) * g for f, g in ((415, 0.5), (523, 0.45)))
    x = lp(lp(x.astype(np.float32), 0.25), 0.25)
    x *= np.minimum(t / 0.03, 1) * np.minimum(np.maximum(1.2 - t, 0) / 0.08, 1)
    out = x.copy()
    for dl, g in ((0.09, 0.35), (0.21, 0.2), (0.37, 0.1)):
        k = int(dl * SR)
        out[k:] += x[:-k] * g
    return (out / (np.abs(out).max() + 1e-9)).astype(np.float32)


def s_vibe():
    """celular vibrando na mesa (zumbido, sem chiado)"""
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    on = ((t % 0.42) < 0.26).astype(np.float32)
    x = (np.sign(np.sin(2 * np.pi * 172 * t)) * 0.5 + np.sin(2 * np.pi * 344 * t) * 0.3) * on
    return lp(x.astype(np.float32), 0.3) * np.minimum(1, (1.2 - t) / 0.05)


def s_escada(dur):
    """escada rolante ligando: motor grave subindo + estalo das placas"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    rampa = np.minimum(t / 1.2, 1)
    x = (np.sin(2 * np.pi * np.cumsum(55 + 45 * rampa) / SR) * 0.6 + np.sin(2 * np.pi * np.cumsum(110 + 90 * rampa) / SR) * 0.25) * rampa
    cl = int(0.04 * SR)
    ct = np.arange(cl) / SR
    clack = (np.sin(2 * np.pi * 900 * ct) * np.exp(-ct * 90)).astype(np.float32)
    for s in np.arange(1.0, dur, 0.55):
        i = int(s * SR)
        e = min(n, i + cl)
        x[i:e] += clack[: e - i] * 0.35
    return x.astype(np.float32)


def s_vidro():
    """batida em porta de vidro: estalo agudo + baque"""
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 1350 * t) * np.exp(-t * 60) * 0.5 + np.sin(2 * np.pi * 2900 * t) * np.exp(-t * 90) * 0.25
         + np.sin(2 * np.pi * np.cumsum(180 - 80 * t) / SR) * np.exp(-t * 30) * 0.7)
    return np.tanh(x * 1.4).astype(np.float32)


def s_batidas_vidro(dur, cada=0.9):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    b = s_vidro()
    for s in np.arange(0.0, dur - 0.2, cada):
        for j, g in ((0, 1.0), (0.18, 0.8), (0.36, 0.9)):
            i = int((s + j) * SR)
            e = min(n, i + len(b))
            if e > i:
                out[i:e] += b[: e - i] * g
        cada = max(0.55, cada * 0.97)
    return out


def s_passo_pesado():
    """passo pesado em degrau de metal"""
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(95 - 30 * t) / SR) * np.exp(-t * 16) + np.sin(2 * np.pi * 620 * t) * np.exp(-t * 25) * 0.3
    return np.tanh(x * 1.5).astype(np.float32)


def s_passos_subindo(dur, cada=0.75):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    p = s_passo_pesado()
    for k, s in enumerate(np.arange(0.0, dur - 0.3, cada)):
        i = int(s * SR)
        e = min(n, i + len(p))
        out[i:e] += p[: e - i] * (0.7 + 0.03 * k)
    return out


def s_gotas(dur):
    """gotas pingando no piso molhado (tonal, sem chiado)"""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(51)
    gl = int(0.12 * SR)
    gt = np.arange(gl) / SR
    s = 0.2
    while s < dur - 0.2:
        f = rng.uniform(1300, 2400)
        g = (np.sin(2 * np.pi * np.cumsum(f + 900 * np.exp(-gt * 40)) / SR) * np.exp(-gt * 38)).astype(np.float32)
        i = int(s * SR)
        e = min(n, i + gl)
        out[i:e] += g[: e - i] * rng.uniform(0.5, 1.0)
        s += rng.uniform(0.4, 1.1)
    return out


def voz_velha(data):
    """faxineiro: voz abafada, levemente trêmula, com eco de corredor"""
    x = data * 0.5 + lp(data, 1 / 4) * 0.5
    t = np.arange(len(x)) / SR
    x = x * (0.88 + 0.12 * np.sin(2 * np.pi * 5.5 * t))
    out = x.copy()
    for dl, g in ((0.045, 0.22), (0.09, 0.14), (0.16, 0.08)):
        k = int(dl * SR)
        out[k:] += x[:-k] * g
    return (out / (np.abs(out).max() + 1e-9) * np.abs(data).max()).astype(np.float32)


def music_suspense(total, tens):
    """trilha de suspense original (sem ruído): grave contínuo, pulso lento tipo coração, cordas tremulando
    em segunda menor e um agudo dissonante — tudo cresce com a tensão da cena (tens: 0..1 por amostra, a 16 kHz)"""
    SRm = 16000
    n = len(tens)
    t = np.arange(n, dtype=np.float32) / SRm

    def saw(f, seed):
        ph = (f * t + seed * 0.37) % 1.0
        return (2 * ph - 1).astype(np.float32)

    def suave(x, k):
        c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
        i = np.arange(len(x))
        lo = np.clip(i - k, 0, len(x))
        return ((c[i + 1] - c[lo]) / np.maximum(i + 1 - lo, 1)).astype(np.float32)
    m = np.zeros(n, np.float32)
    drone = sum(suave(suave(saw(f, k) + saw(f * 1.003, k + 5), 14), 14) * g for k, (f, g) in enumerate(((73.42, 0.5), (110.0, 0.3), (146.83, 0.2))))
    m += drone * (0.75 + 0.25 * np.sin(2 * np.pi * 0.035 * t)) * (0.55 + 0.45 * tens)
    pl = int(0.4 * SRm)
    pt = np.arange(pl, dtype=np.float32) / SRm
    p = ((np.sin(2 * np.pi * 55 * pt) + 0.7 * np.sin(2 * np.pi * 110 * pt)) * np.exp(-pt * 10)).astype(np.float32)
    pulso = np.zeros(n, np.float32)
    for s in np.arange(0.6, total, 1.2):
        for off, g in ((0.0, 1.0), (0.24, 0.6)):
            i = int((s + off) * SRm)
            e = min(n, i + pl)
            if e > i:
                pulso[i:e] += p[: e - i] * g
    m += pulso * 0.55 * tens ** 1.3
    trem = 0.55 + 0.45 * np.sin(2 * np.pi * 6.5 * t)
    cordas = (suave(saw(220.0, 7), 6) + suave(saw(233.08, 8), 6)) * trem
    m += cordas * 0.22 * tens ** 1.6
    agudo = (np.sin(2 * np.pi * 1174.7 * t) + np.sin(2 * np.pi * 1244.5 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t))
    m += agudo.astype(np.float32) * 0.035 * tens ** 2.2
    rng = np.random.default_rng(31)                       # piano grave esparso (ré menor)
    notas = [146.83, 174.61, 220.0, 116.54, 130.81, 110.0]
    pl2 = int(3.0 * SRm)
    pt2 = np.arange(pl2, dtype=np.float32) / SRm
    s_ = 2.0
    while s_ < total - 3:
        f = notas[rng.integers(len(notas))]
        tom = sum(np.sin(2 * np.pi * f * k * pt2) * (0.6 / k ** 1.4) * np.exp(-pt2 * (1.4 + k * 0.8)) for k in range(1, 5))
        i = int(s_ * SRm)
        m[i:i + pl2] += tom[: n - i].astype(np.float32) * 0.2
        s_ += rng.uniform(3.0, 6.0)
    fade = np.minimum(t / 2.0, 1) * np.minimum(np.maximum(total - t, 0) / 2.5, 1)
    m = np.nan_to_num(m * fade)
    return np.interp(np.arange(int(n * SR / SRm)) / SR, t, m).astype(np.float32)




# ================================================================== sons novos do episódio completo (sintetizados)
def _env(n, a=0.005, r=0.08):
    t = np.arange(n) / SR
    return (np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / max(r, 1e-4))).astype(np.float32)


def _bp(x, lo, hi):
    """passa-faixa simples (dois passa-baixas)"""
    a_hi = math.exp(-2 * math.pi * hi / SR)
    a_lo = math.exp(-2 * math.pi * lo / SR)
    return (lp(x, a_hi) - lp(x, a_lo)).astype(np.float32)


def s_palmas(dur=2.4):
    """palmas secas no portão (uma a cada 0,8 s)"""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    s = 0.0
    k = 0
    while s < dur - 0.1:
        m = int(0.09 * SR)
        c = _bp(noise(m, 40 + k), 700, 2600) * _env(m, 0.001, 0.018)
        i = int(s * SR)
        e = min(n, i + m)
        out[i:e] += c[: e - i]
        s += 0.8
        k += 1
    return _norm(out)


def s_trrim(dur=4.0):
    """campainha de telefone antigo: trrrrim (sino batendo a 20 Hz) a cada 1,6 s"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    on = ((t % 1.6) < 0.9).astype(np.float32)
    bat = (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 20 * t))).astype(np.float32)
    tom = np.sin(2 * np.pi * 1050 * t) + 0.6 * np.sin(2 * np.pi * 1310 * t) + 0.3 * np.sin(2 * np.pi * 2480 * t)
    return _norm(lp(tom * bat * on, 0.3))


def s_manivela(dur=1.6):
    """lanterninha de manivela: catraca rápida + o dínamo zumbindo (rrrrrr)"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for s in np.arange(0.0, dur - 0.02, 1 / 22):
        m = int(0.012 * SR)
        i = int(s * SR)
        e = min(n, i + m)
        out[i:e] += (_bp(noise(m, int(s * 997)), 1500, 5000) * _env(m, 0.0005, 0.004))[: e - i]
    din = np.sin(2 * np.pi * (180 + 40 * np.sin(2 * np.pi * 1.3 * t)) * t) * 0.25
    env = np.minimum(t / 0.1, 1) * np.minimum((dur - t) / 0.2, 1)
    return _norm((out + din) * env)


def s_clac():
    """o trinco da janela fechando: clac"""
    m = int(0.25 * SR)
    x = _bp(noise(m, 7), 400, 3000) * _env(m, 0.001, 0.02)
    j = int(0.06 * SR)
    x[j:] += (_bp(noise(m - j, 8), 200, 1600) * _env(m - j, 0.001, 0.04)) * 0.8
    return _norm(x)


def s_fosforo(dur=0.5):
    """palito riscando a lixa"""
    n = int(min(dur, 0.5) * SR)
    t = np.arange(n) / SR
    return _norm(_bp(noise(n, 9), 1800, 7000) * (np.minimum(t / 0.01, 1) * np.exp(-t / 0.12)).astype(np.float32))


def s_acende(dur=0.9):
    """fogo pegando: fffff"""
    n = int(min(dur, 0.9) * SR)
    t = np.arange(n) / SR
    return _norm(_bp(noise(n, 10), 200, 1800) * (np.minimum(t / 0.05, 1) * np.exp(-t / 0.35)).astype(np.float32))


def s_quebra():
    m = int(0.12 * SR)
    return _norm(_bp(noise(m, 11), 1200, 6000) * _env(m, 0.0005, 0.01))


def s_sopro(dur=0.6):
    d = min(dur, 0.6)
    n = int(d * SR)
    t = np.arange(n) / SR
    return _norm(_bp(noise(n, 12), 300, 2500) * (np.sin(np.pi * t / d) ** 1.5).astype(np.float32))


def s_macaneta(dur=1.4):
    """maçaneta girando devagar e travando na chave (rangido metálico + tec-tec)"""
    d = min(dur, 1.6)
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 900 + 300 * np.sin(2 * np.pi * 0.7 * t)
    x = (np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.3 + 0.7 * (noise(n, 13) > 0.6)) * 0.3).astype(np.float32)
    for s in (d * 0.45, d * 0.52, d * 0.58):
        m = int(0.03 * SR)
        i = int(s * SR)
        e = min(n, i + m)
        x[i:e] += (_bp(noise(m, int(s * 100)), 800, 4000) * _env(m, 0.0005, 0.006))[: e - i]
    return _norm(x * np.minimum(t / 0.05, 1) * np.minimum((d - t) / 0.1, 1))


def s_respira(dur=6.0):
    """respiração lenta e curta de outra pessoa, bem perto"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = (t % 2.4) / 2.4
    env = np.where(u < 0.35, np.sin(np.pi * u / 0.35), np.where(u < 0.75, 0.7 * np.sin(np.pi * np.clip((u - 0.35) / 0.4, 0, 1)), 0.0)) ** 2
    return _norm(_bp(noise(n, 14), 250, 2200) * env.astype(np.float32))


def s_sirene(dur=8.0):
    """sirene de viatura chegando de longe (cresce)"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 750 + 350 * np.sin(2 * np.pi * 0.5 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.4 + np.sin(ph) * 0.6
    vol = 0.15 + 0.85 * np.clip(t / dur, 0, 1) ** 1.5
    return _norm(lp(x.astype(np.float32), 0.6) * vol * np.minimum((dur - t) / 0.3, 1))


def s_disco(dur=3.0):
    """telefone de disco: tec-tec-tec voltando (1, 9, 0)"""
    n = int(max(dur, 3.2) * SR)
    out = np.zeros(n, np.float32)
    s = 0.0
    for dig in (1, 9, 10):
        s += 0.35
        for j in range(dig):
            m = int(0.01 * SR)
            i = int((s + j * 0.1) * SR)
            if i + m < n:
                out[i:i + m] += _bp(noise(m, j + dig), 1500, 5000) * _env(m, 0.0005, 0.004)
        s += dig * 0.1 + 0.25
    return _norm(out)


def s_digito(n):
    """um giro do disco voltando: n tec-tecs a 10 por segundo"""
    out = np.zeros(int((0.35 + n * 0.1 + 0.2) * SR), np.float32)
    for j in range(n):
        m = int(0.01 * SR)
        i = int((0.3 + j * 0.1) * SR)
        out[i:i + m] += _bp(noise(m, j + n), 1500, 5000) * _env(m, 0.0005, 0.004)
    return _norm(out)


def s_bip(dur=1.2):
    """a ligação caindo: tu-tu-tu"""
    n = int(min(dur, 1.6) * SR)
    t = np.arange(n) / SR
    return _norm((np.sin(2 * np.pi * 425 * t) * ((t % 0.4) < 0.22)).astype(np.float32))


def s_mato(dur=2.0):
    """passos correndo no mato, indo embora"""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    for k, s in enumerate(np.arange(0.0, dur - 0.1, 0.24)):
        m = int(0.14 * SR)
        i = int(s * SR)
        e = min(n, i + m)
        out[i:e] += (_bp(noise(m, 60 + k), 300, 3000) * _env(m, 0.004, 0.05) * (1 - s / dur * 0.6))[: e - i]
    return _norm(out)


def s_porta_bate():
    """a porta dos fundos batendo contra a parede"""
    m = int(0.6 * SR)
    t = np.arange(m) / SR
    return _norm((np.sin(2 * np.pi * 80 * t) * np.exp(-t * 9) + _bp(noise(m, 15), 100, 1200) * np.exp(-t * 20)).astype(np.float32))


def s_porta_fecha():
    m = int(0.5 * SR)
    t = np.arange(m) / SR
    return _norm((np.sin(2 * np.pi * 110 * t) * np.exp(-t * 14) + _bp(noise(m, 16), 200, 1600) * np.exp(-t * 30) * 0.7).astype(np.float32))


SFX9 = dict(palmas=s_palmas, trrim=s_trrim, manivela=s_manivela, clac=lambda d: s_clac(), fosforo=s_fosforo,
            acende=s_acende, quebra=lambda d: s_quebra(), sopro=s_sopro, macaneta=s_macaneta, respira=s_respira, sirene=s_sirene,
            disco=s_disco, disco1=lambda d: s_digito(1), disco9=lambda d: s_digito(9), disco0=lambda d: s_digito(10), bip=s_bip, mato=s_mato, bate=lambda d: s_porta_bate(), fecha=lambda d: s_porta_fecha())
GAIN9 = dict(disco1=0.45, disco9=0.45, disco0=0.45, palmas=0.55, trrim=0.32, manivela=0.3, clac=0.5, fosforo=0.35, acende=0.3, quebra=0.4, sopro=0.35, macaneta=0.4,
             respira=0.5, sirene=0.3, disco=0.45, bip=0.2, mato=0.35, bate=0.55, fecha=0.5)


def music_triste(total):
    """trilha triste do final (velório): piano lento em lá menor (Am-F-C-G) + cordas suaves, sem ruído (16 kHz)"""
    SRm = 16000
    n = int(total * SRm) + SRm
    t = np.arange(n, dtype=np.float32) / SRm
    m = np.zeros(n, np.float32)
    acordes = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (130.81, 164.81, 196.0), (196.0, 246.94, 293.66)]
    pl = int(3.2 * SRm)
    pt = np.arange(pl, dtype=np.float32) / SRm
    s = 0.0
    k = 0
    while s < total:
        ac = acordes[k % 4]
        for j, f in enumerate(ac):
            i = int((s + j * 0.45) * SRm)
            e = min(n, i + pl)
            if e > i:
                nota = (np.sin(2 * np.pi * f * pt) + 0.3 * np.sin(2 * np.pi * 2 * f * pt)) * np.exp(-pt * 1.1)
                m[i:e] += nota[: e - i].astype(np.float32) * 0.5
        i0, e0 = int(s * SRm), min(n, int((s + 3.6) * SRm))
        tt = t[i0:e0] - s
        m[i0:e0] += (sum(np.sin(2 * np.pi * f / 2 * tt) for f in ac) * 0.12 * np.sin(np.pi * np.clip(tt / 3.6, 0, 1))).astype(np.float32)
        s += 3.6
        k += 1
    return m


GAIN = dict(alerta=0.5, queda=0.45, ventilador=0.14, latidos=0.5, chiado=0.4, choro=0.36, rosnado=0.55, arranhao=0.5, whoosh=0.26, boom=0.38, hit=0.3, sting=0.16, creak=0.3, heartbeat=0.32, crickets=0.05, click=0.5, jingle=0.4,
            steps=0.35, tick=0.25, cut=0.12, knock3=0.6, knocks=0.55, taps=0.45, scream=0.32, hum=0.16, plim=0.32, lock=0.55,
            static=0.12, horn=0.5, vibe=0.5, escada=0.3, vidro=0.55, passos=0.5, gotas=0.3)


def build_audio(total):
    n = int(total * SR) + SR
    narr = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)
    mgain = np.ones(n, np.float32)

    def put(arr, sig, t, g):
        i = int(t * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        e = min(len(arr), i + len(sig))
        if e > i:
            arr[i:e] += sig[: e - i] * g

    def at(sh, a):
        return sh["start"] + (float(a) if re.fullmatch(r"[\d.]+", a) else cue(sh, a))
    for sh in SHOTS:
        for off, vk, data in sh["vo"]:
            put(narr, data if USAR_EL else (tense_voice(data) if vk == "N" else data), sh["start"] + off, 1.0)
        if sh.get("music_off"):
            a, b = int(sh["start"] * SR), int((sh["start"] + sh["dur"]) * SR)
            mgain[a:b] = 0.0
        for s in sh.get("sfx", []):
            name, _, spec = s.partition("@")
            st, _, en = spec.partition("~")
            t0 = at(sh, st) if st else sh["start"]
            t_end = at(sh, en) if en else None
            rest = sh["start"] + sh["dur"] - t0
            gen = SFX9[name](max(0.3, (t_end - t0) if t_end else rest)) if name in SFX9 else {"whoosh": lambda: s_whoosh(sh["i"] % 4), "boom": s_boom, "hit": s_hit, "sting": s_sting, "creak": s_creak,
                   "heartbeat": lambda: s_heartbeat(rest), "wind": lambda: s_wind(sh["dur"]),
                   "crickets": lambda: s_crickets(sh["dur"], sh["i"]), "click": s_click, "jingle": s_jingle,
                   "steps": lambda: s_steps(max(0.5, (t_end - t0) if t_end else 1.8)),
                   "tick": lambda: s_tick(sh["dur"]), "knock3": s_knock3, "knocks": lambda: s_knocks(rest), "taps": lambda: s_taps(rest),
                   "scream": s_scream, "alerta": s_alerta, "queda": s_queda, "ventilador": lambda: s_ventilador(max(1.0, (t_end - t0) if t_end else rest)),
                   "latidos": lambda: s_latidos(max(0.5, (t_end - t0) if t_end else rest), sh["i"]),
                   "chiado": lambda: s_chiado(max(0.6, (t_end - t0) if t_end else 1.6)),
                   "choro": lambda: s_choro(max(0.8, (t_end - t0) if t_end else min(rest, 3.5))),
                   "rosnado": lambda: s_rosnado(max(0.8, (t_end - t0) if t_end else min(rest + 0.5, 3.0))),
                   "arranhao": lambda: s_arranhao(max(0.6, (t_end - t0) if t_end else rest), sh["i"]), "hum": lambda: s_hum(max(1.0, rest)), "plim": s_plim, "lock": s_lock,
                   "static": lambda: s_static(max(0.3, (t_end - t0) if t_end else 0.8)), "horn": s_horn, "vibe": s_vibe,
                   "escada": lambda: s_escada(max(1.0, rest)), "vidro": lambda: s_batidas_vidro(max(0.5, (t_end - t0) if t_end else rest)),
                   "passos": lambda: s_passos_subindo(max(0.5, (t_end - t0) if t_end else rest)),
                   "gotas": lambda: s_gotas(max(0.5, (t_end - t0) if t_end else rest))}[name]()
            if t_end is not None:
                m = max(1, int((t_end - t0) * SR))
                gen = gen[:m].copy()
                fl = min(len(gen), int(0.04 * SR))
                gen[-fl:] *= np.linspace(1, 0, fl)
            put(fx, gen, t0 - (0.25 if name == "whoosh" else 0.0) + (0.05 if sh.get("title") else 0.0), GAIN9.get(name) or GAIN[name])
        if sh["i"] > 0:
            put(fx, s_whoosh(sh["i"] + 1), sh["start"] - 0.18, GAIN["cut"])
        if sh.get("chapter"):
            put(fx, s_boom(), sh["start"], 0.2)
    fx = np.nan_to_num(fx)
    env = envelope(narr)
    talk = np.clip(env / (env.max() * 0.08 + 1e-9), 0, 1)
    fx *= (1 - talk * (1 - 10 ** (-14 / 20))).astype(np.float32)
    win = SR // 10
    k = len(narr) // win
    rms_n = np.sqrt(np.mean(narr[: k * win].reshape(k, win) ** 2, axis=1))
    speech = np.median(rms_n[rms_n > rms_n.max() * 0.1])
    cap = speech * 10 ** (-6.5 / 20)                          # teto rígido: efeitos 6,5 dB abaixo da fala
    rms_f = np.sqrt(np.mean(fx[: k * win].reshape(k, win) ** 2, axis=1)) + 1e-9
    g = np.minimum(1.0, cap / rms_f)
    g = np.minimum.reduce([g, np.roll(g, 1), np.roll(g, -1), np.roll(g, 2), np.roll(g, -2)])
    gs = np.repeat(g, win)
    gs = np.concatenate([gs, np.full(len(fx) - len(gs), gs[-1])])
    fx *= envelope(gs.astype(np.float32), 0.05, 0.05).astype(np.float32)
    # tensão de cada cena (0..1) -> intensidade da trilha de suspense
    SRm = 16000
    tens = np.zeros(int(total * SRm) + SRm, np.float32)
    for sh in SHOTS:
        a, b = int(sh["start"] * SRm), int((sh["start"] + sh["dur"]) * SRm)
        tens[a:b] = sh.get("tensao", 0.3)
    k_ = int(1.5 * SRm)                                        # transição suave entre cenas
    c_ = np.concatenate([[0.0], np.cumsum(tens, dtype=np.float64)])
    i_ = np.arange(len(tens))
    tens = ((c_[np.minimum(i_ + k_, len(tens))] - c_[np.maximum(i_ - k_, 0)]) / (np.minimum(i_ + k_, len(tens)) - np.maximum(i_ - k_, 0))).astype(np.float32)
    mus = music_suspense(total, tens)[:n]
    mus = np.pad(mus, (0, max(0, n - len(mus))))
    rm = np.sqrt(np.mean(mus[: int(total * SR)] ** 2)) + 1e-9
    mus *= speech * 10 ** (-12 / 20) / rm                   # trilha de suspense presente: 12 dB abaixo da fala...
    mus *= (1 - talk * (1 - 10 ** (-6 / 20))).astype(np.float32)   # ...e ~18 dB abaixo enquanto alguém fala
    mus *= envelope(mgain, 0.15, 0.15).astype(np.float32)
    tri = np.zeros(n, np.float32)
    for sh in SHOTS:
        if sh.get("triste"):
            tri[int(sh["start"] * SR): int((sh["start"] + sh["dur"]) * SR)] = 1.0
    if tri.any():
        tri = envelope(tri, 1.5, 1.5).astype(np.float32)
        mt = music_triste(total)
        mt = np.interp(np.arange(n) / SR, np.arange(len(mt)) / 16000, mt).astype(np.float32)
        mt *= speech * 10 ** (-13 / 20) / (np.sqrt(np.mean(mt ** 2)) + 1e-9)
        mt *= (1 - talk * (1 - 10 ** (-6 / 20))).astype(np.float32)
        mus = mus * (1 - tri) + mt * tri
    assert not np.isnan(narr).any() and not np.isnan(fx).any() and not np.isnan(mus).any()
    for name, arr in (("narr", narr), ("sfx", fx), ("music", mus)):
        a = np.clip(arr[: int(total * SR)], -1, 1)
        with wave.open(os.path.join(BUILD, name + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((a * 32767).astype(np.int16).tobytes())
    rf = np.sqrt(np.mean(fx[: k * win].reshape(-1, win) ** 2, axis=1))
    print(f"   efeito mais alto {20*np.log10((rf.max()+1e-9)/speech):+.1f} dB vs fala média")


def main():
    total = plan()
    print(f"A Noite do Apagão — duração: {total:.1f}s ({len(SHOTS)} cenas)")
    if USAR_COLAB and USO["edge"]:
        print(f"ATENÇÃO: {USO['edge']} trechos com edge-tts (conferência). Voz do Colab: {USO['colab']} trechos "
              f"(procurando em voz/{VOZ_NIVEL}/).")
    for sh in SHOTS:
        txt = " / ".join(str(sg[1]) for sg in sh.get("segs", [])) or "[TÍTULO]"
        print(f"  {sh['i']:2d} {sh['start']:6.1f}s +{sh['dur']:4.1f}s  {txt[:75]}")
    if "--plan" in sys.argv:
        return
    if "--frames" in sys.argv or "--shot" in sys.argv:
        os.makedirs(os.path.join(BUILD, "frames"), exist_ok=True)
        only = int(sys.argv[sys.argv.index("--shot") + 1]) if "--shot" in sys.argv else None
        for sh in SHOTS:
            if only is not None and sh["i"] != only:
                continue
            g = caption_groups(sh["words"])
            fracs = (0.15, 0.5, 0.85) if only is not None else (0.3, 0.8)
            for fr_ in fracs:
                render_frame(sh, min(sh["nframes"] - 1, int(sh["nframes"] * fr_)), g).save(
                    os.path.join(BUILD, "frames", f"s{sh['i']:02d}_{int(fr_*100)}.jpg"), quality=85)
        print("quadros em build/frames")
        return
    rascunho = USAR_COLAB and USO["edge"]
    if rascunho and "--rascunho" not in sys.argv:
        sys.exit("Falta a voz do Colab para o render final (use --rascunho para renderizar com a voz de conferência).")
    jobs = [(sh, os.path.join(BUILD, f"shot_{sh['i']:02d}_{shot_key(sh)}.mp4")) for sh in SHOTS]
    todo = sorted([j for j in jobs if not os.path.exists(j[1])], key=lambda j: -j[0]["dur"])
    print(f"renderizando {len(todo)} cenas ({len(jobs) - len(todo)} em cache)...", flush=True)
    with ProcessPoolExecutor(3) as ex:
        for k, _ in enumerate(ex.map(render_shot, todo), 1):
            print(f"  cena {k}/{len(todo)} ok", flush=True)
    open(os.path.join(BUILD, "parts.txt"), "w").write("".join(f"file '{os.path.basename(p)}'\n" for _, p in jobs))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "parts.txt", "-c", "copy", "video.mp4"], cwd=BUILD, check=True)
    print("áudio...", flush=True)
    build_audio(total)
    out = OUT if not rascunho else OUT.replace(".mp4", "_RASCUNHO.mp4")
    tmp = out[:-4] + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "video.mp4", "-i", "narr.wav", "-i", "music.wav", "-i", "sfx.wav",
                    "-filter_complex", "[2:a]volume=1.0[m];[1:a][m][3:a]amix=inputs=3:duration=first:normalize=0,"
                    "aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
                    "-movflags", "+faststart", tmp], cwd=BUILD, check=True, creationflags=LOWPRIO)
    os.replace(tmp, out)
    print("pronto:", out)



# ------------------------------------------------------------------ ritmo do Short curto: tira o silêncio do fim e acelera a voz (sem mudar o tom)
VEL_VOZ = 1.04
_tts_base = tts


def tts(vk, text, enf=False):
    data, words = _tts_base(vk, text, enf)
    if vk == "C":                                    # o neto: sobe o tom ~3 semitons (voz de criança), mesma duração
        k = 1.19
        key_ = hashlib.md5(data.tobytes() + b"crianca").hexdigest()[:12]
        cp = os.path.join(BUILD, f"cr_{key_}.npy")
        if not os.path.exists(cp):
            src_, dst_ = os.path.join(BUILD, f"_cr_in_{key_}.raw"), os.path.join(BUILD, f"_cr_out_{key_}.raw")
            data.astype(np.float32).tofile(src_)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", src_, "-filter:a",
                            f"asetrate={int(SR * k)},aresample={SR},atempo={1 / k:.4f}", "-f", "f32le", "-ar", str(SR), "-ac", "1", dst_], check=True)
            np.save(cp, np.fromfile(dst_, np.float32))
            os.remove(src_); os.remove(dst_)
        data = np.load(cp)
    env = np.convolve(np.abs(data), np.ones(480) / 480, "same") > 0.01
    if env.any():
        data = data[: min(len(data), np.nonzero(env)[0][-1] + int(0.08 * SR))]
    if abs(VEL_VOZ - 1) < 1e-3:
        return data, words
    key = hashlib.md5(data.tobytes() + str(VEL_VOZ).encode()).hexdigest()[:12]
    st = os.path.join(BUILD, f"st_{key}.npy")
    if not os.path.exists(st):
        src_ = os.path.join(BUILD, f"_st_in_{key}.raw")
        dst_ = os.path.join(BUILD, f"_st_out_{key}.raw")
        data.astype(np.float32).tofile(src_)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", src_,
                        "-filter:a", f"atempo={VEL_VOZ}", "-f", "f32le", "-ar", str(SR), "-ac", "1", dst_], check=True)
        np.save(st, np.fromfile(dst_, np.float32))
        os.remove(src_); os.remove(dst_)
    data = np.load(st)
    words = [[a / VEL_VOZ, b / VEL_VOZ, w] + list(rest) for a, b, w, *rest in words]
    return data, words

if __name__ == "__main__":
    main()
