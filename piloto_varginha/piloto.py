# -*- coding: utf-8 -*-
"""PILOTO — Caso Assombrado: "O ET de Varginha (1996)". Short vertical 1080x1920, 30 fps, animação 100% em código.

Estética do canal (inspirada no vídeo de referência): bonecos palito 2D sobre cenários escuros realistas (IA),
legenda palavra por palavra com destaque amarelo, cartela de título com moldura dourada, rótulo "CAPÍTULO" no
canto, cortes secos, zooms lentos, tremor e pulsação nos sustos, chuva/relâmpago, marca d'água do canal.

Uso:  python piloto.py            (gera tudo)
      python piloto.py --plan     (só narração + durações)
      python piloto.py --frames   (exporta 1 quadro por cena para conferir)
"""
import asyncio
import hashlib
import json
import math
import os
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from cast import BOMBEIRO, KATIA, LILIANE, MAE, MEDICO, OFICIAL, POLICIAL, SOLDADO, VALQUIRIA
from chars import creature, person

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
BG = os.path.join(HERE, "bg")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
OUT = os.path.join(HERE, "caso_assombrado_et_de_varginha.mp4")
os.makedirs(BUILD, exist_ok=True)

OW, OH, FPS = 1080, 1920, 30
WW, WH = 1296, 2304                 # tela de trabalho (20% maior: margem para zoom/pan)
VOICE, RATE, PITCH = "pt-BR-AntonioNeural", "+2%", "-4Hz"
LEAD, TAIL = 0.08, 0.17
YELLOW, WHITE = (255, 204, 32), (255, 255, 255)
HANDLE = "@CasoAssombrados"
SR = 48000
LOWPRIO = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
DY = -0.065                         # sobe atores/brilhos (fora da área de botões do Shorts)
CAP_Y = 1450


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{name}.ttf"), int(size))


# ------------------------------------------------------------------ roteiro (cenas)
def A(who, x, y, h, mood="calm", pose="down", anim="idle", look=0.0, **kw):
    return dict(who=who, x=x, y=y, h=h, mood=mood, pose=pose, anim=anim, look=look, **kw)


G = 0.83   # linha do chão (fração da altura)
GIRLS = lambda y=G, h=640, anim="idle", mood="calm", pose="down", dx=0.0, look=0.0, **kw: [
    A(LILIANE, 0.30 + dx, y, h, mood, pose, anim, look, name="LILIANE, 16", **kw),
    A(VALQUIRIA, 0.50 + dx, y + 0.005, h * 0.9, mood, pose, anim, look, name="VALQUÍRIA, 14", **kw),
    A(KATIA, 0.70 + dx, y, h * 1.04, mood, pose, anim, look, name="KÁTIA, 22", **kw)]
CREAT = lambda x=0.5, y=0.86, h=560, dark=False, anim="breathe", **kw: A("creature", x, y, h, anim=anim, dark=dark, **kw)

SHOTS = [
    # ---- gancho
    dict(bg="terreno", text="Três moças cortaram caminho por um terreno baldio...",
         cam=(1.0, 1.12, (0.5, 0.6), (0.55, 0.62)),
         actors=[dict(a, anim="walk", x0=a["x"] - 0.45, x1=a["x"] + 0.02) for a in GIRLS(h=520)]),
    dict(bg="muro", text="e encontraram uma coisa agachada no muro.", cam=(1.15, 1.4, (0.5, 0.7), (0.5, 0.74)),
         actors=[CREAT(dark=True)], fx=dict(red=(0.5, 0.66, 300), rain=1), sfx=["sting"]),
    dict(bg="muro", text="Uma coisa que, até hoje, o governo jura que nunca existiu.", cam=(1.6, 1.9, (0.5, 0.615), (0.5, 0.605)),
         actors=[CREAT(dark=True)], fx=dict(red=(0.5, 0.66, 260), rain=1, heartbeat=1)),
    dict(title=True, dur=2.3, sfx=["boom"]),
    # ---- capítulo 1
    dict(bg="terreno", chapter=("CAPÍTULO UM", "O ATALHO"), text="Varginha, Minas Gerais. Vinte de janeiro de mil novecentos e noventa e seis.",
         cam=(1.0, 1.15, (0.5, 0.45), (0.52, 0.5)), fx=dict(rain=0.5), card=("20 DE JANEIRO DE 1996", "VARGINHA · MINAS GERAIS"), sfx=["whoosh"]),
    dict(bg="terreno", text="Um sábado abafado, depois de uma noite de tempestade.", cam=(1.2, 1.05, (0.6, 0.4), (0.5, 0.5)),
         fx=dict(rain=1, lightning=[0.4, 2.3]), sfx=["thunder@0.4", "thunder@2.3"]),
    dict(bg="terreno", text="As irmãs Liliane e Valquíria, e a amiga Kátia, voltavam do trabalho a pé,",
         cam=(1.08, 1.15, (0.5, 0.62), (0.5, 0.62)), actors=GIRLS(mood="talk", anim="enter"), nametags=["Liliane", "Valquíria", "Kátia"]),
    dict(bg="terreno", text="e pegaram o atalho de sempre: um terreno baldio no bairro Jardim Andere.",
         cam=(1.1, 1.1, (0.35, 0.62), (0.65, 0.62)),
         actors=[dict(a, anim="walk", x0=a["x"] - 0.15, x1=a["x"] + 0.3) for a in GIRLS(h=600)]),
    dict(bg="terreno", text="No meio do mato, Kátia parou.", cam=(1.25, 1.55, (0.62, 0.55), (0.68, 0.5)),
         actors=GIRLS(mood="worried", look=0.8), sfx=["sting"]),
    dict(bg="muro", text="Junto ao muro, tinha alguém agachado. Pequeno. Imóvel.", cam=(1.05, 1.25, (0.5, 0.65), (0.5, 0.72)),
         actors=[CREAT(dark=True, h=430, y=0.87)], fx=dict(red=(0.5, 0.74, 200), rain=0.6)),
    # ---- capítulo 2
    dict(bg="muro", chapter=("CAPÍTULO DOIS", "OS OLHOS VERMELHOS"), text="Não era alguém. A pele era marrom, oleosa, brilhando.",
         cam=(1.25, 1.45, (0.5, 0.7), (0.5, 0.7)), actors=[CREAT(reveal=1.0)], fx=dict(red=(0.5, 0.66, 300), rain=0.6), sfx=["sting", "boom"]),
    dict(bg="muro", text="A cabeça, enorme, com três calombos.", cam=(1.9, 2.1, (0.5, 0.56), (0.5, 0.54)), actors=[CREAT()],
         fx=dict(red=(0.5, 0.66, 300))),
    dict(bg="muro", text="E os olhos... dois olhos vermelhos, enormes, olhando direto pra elas.",
         cam=(2.6, 3.1, (0.5, 0.607), (0.5, 0.607)), actors=[CREAT()], fx=dict(red=(0.5, 0.67, 260), heartbeat=1), sfx=["heartbeat"]),
    dict(bg="muro", text="A criatura não atacou. Parecia fraca. Assustada.", cam=(1.4, 1.5, (0.5, 0.7), (0.5, 0.7)),
         actors=[CREAT(anim="tremble", mood="scared")], fx=dict(red=(0.5, 0.66, 220), rain=0.5)),
    dict(bg="terreno", text="Mas as três não esperaram pra descobrir. Correram, sem olhar pra trás.",
         cam=(1.15, 1.15, (0.5, 0.62), (0.5, 0.62)), fx=dict(shake=1),
         actors=[dict(a, anim="run", mood="terrified", x0=a["x"] - 0.1, x1=a["x"] + 1.2, t0=0.9) for a in GIRLS(mood="terrified", pose="hands_face")],
         sfx=["whoosh@1.0"]),
    dict(bg="casa", text="Em casa, chegaram tão pálidas que a mãe achou que alguém tinha morrido.",
         cam=(1.05, 1.15, (0.5, 0.62), (0.5, 0.62)),
         actors=[A(LILIANE, 0.2, G, 600, "scared", "chest", "shake"), A(VALQUIRIA, 0.36, G, 540, "terrified", "hands_face", "shake"),
                 A(KATIA, 0.53, G, 620, "scared", "scared", "shake"), A(MAE, 0.8, G, 640, "worried", "chest", "idle", look=-0.8)]),
    dict(bg="casa", text="E Valquíria só conseguia repetir: Mãe... a gente viu o capeta.", cam=(1.9, 2.1, (0.4, 0.5), (0.4, 0.49)),
         actors=[A(VALQUIRIA, 0.4, G, 600, "terrified", "hands_face", "shake")], sfx=["sting"]),
    # ---- capítulo 3
    dict(bg="terreno", chapter=("CAPÍTULO TRÊS", "OS CAMINHÕES"),
         text="Só que elas não foram as únicas. No mesmo dia, moradores viram bombeiros capturando uma criatura parecida.",
         cam=(1.05, 1.2, (0.5, 0.6), (0.45, 0.62)),
         actors=[A(BOMBEIRO, 0.3, G, 640, "determined", "point", "idle", look=1), A(BOMBEIRO, 0.52, G + 0.01, 620, "worried", "hold", "idle", look=1),
                 CREAT(x=0.82, y=0.85, h=330, dark=True)], sfx=["whoosh"]),
    dict(bg="rua_caminhao", text="Caminhões do Exército cruzaram a cidade, com a carga escondida debaixo de uma lona.",
         cam=(1.0, 1.15, (0.5, 0.55), (0.5, 0.6)),
         actors=[A(SOLDADO, 0.22, 0.86, 660, "determined", "hold", "idle"), A(SOLDADO, 0.8, 0.86, 660, "determined", "hold", "idle")],
         sfx=["rumble"]),
    dict(bg="rua_caminhao", text="Dizem que uma segunda criatura foi capturada à noite, por policiais.", cam=(1.15, 1.3, (0.5, 0.62), (0.45, 0.64)),
         actors=[A(POLICIAL, 0.35, 0.86, 660, "scared", "scared", "shake", look=1), CREAT(x=0.72, y=0.87, h=380, dark=True)],
         fx=dict(red=(0.72, 0.8, 160))),
    dict(bg="hospital", text="E que um desses policiais, que tocou nela sem luvas, morreu semanas depois, de uma infecção que ninguém soube explicar.",
         cam=(1.05, 1.25, (0.5, 0.58), (0.5, 0.62)), actors=[A(MEDICO, 0.62, 0.86, 660, "sad", "shrug", "idle", look=-0.6)],
         fx=dict(flicker=1)),
    # ---- capítulo 4
    dict(bg="exercito", chapter=("CAPÍTULO QUATRO", "A VERSÃO OFICIAL"), text="O Exército abriu um inquérito. E a conclusão oficial foi...",
         cam=(1.05, 1.2, (0.5, 0.6), (0.5, 0.62)), actors=[A(OFICIAL, 0.5, 0.88, 700, "determined", "cross", "idle")], sfx=["whoosh"]),
    dict(bg="exercito", text="as moças tinham visto um morador da cidade, agachado e sujo de lama. Caso encerrado.",
         cam=(1.2, 1.3, (0.5, 0.62), (0.5, 0.62)), actors=[A(OFICIAL, 0.5, 0.88, 700, "talk", "cross", "idle")], stamp="ARQUIVADO"),
    dict(bg="terreno", text="Mas as três nunca mudaram a história. Trinta anos depois, continuam dizendo: aquilo não era humano.",
         cam=(1.05, 1.2, (0.5, 0.62), (0.5, 0.6)), actors=GIRLS(mood="determined", pose="cross")),
    dict(bg="praca", text="Hoje, Varginha tem até caixa d'água em forma de disco voador. A cidade abraçou o mistério.",
         cam=(1.0, 1.18, (0.5, 0.45), (0.5, 0.42)), sfx=["whoosh"]),
    dict(bg="muro", text="Mas a pergunta continua: o que estava agachado naquele muro?", cam=(1.3, 1.9, (0.5, 0.64), (0.5, 0.605)),
         actors=[CREAT(dark=True)], fx=dict(red=(0.5, 0.66, 280), rain=1, heartbeat=1), sfx=["heartbeat"]),
    dict(bg="praca", text="Comenta o que você acha... e segue o Caso Assombrado pra mais casos reais.",
         cam=(1.15, 1.15, (0.5, 0.62), (0.5, 0.62)),
         actors=[A(VALQUIRIA, 0.3, G, 560, "worried", "point", "idle", look=1), CREAT(x=0.72, y=0.85, h=420, anim="breathe")], cta=True),
]


# ------------------------------------------------------------------ narração
async def _tts(text, mp3, js):
    import edge_tts
    com = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append([ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]])
    json.dump(words, open(js, "w", encoding="utf-8"), ensure_ascii=False)


def tts(text):
    key = hashlib.md5((VOICE + RATE + PITCH + text).encode()).hexdigest()[:10]
    mp3, js, wav = (os.path.join(BUILD, f"vo_{key}.{e}") for e in ("mp3", "json", "wav"))
    if not os.path.exists(wav):
        for k in range(4):
            try:
                asyncio.run(_tts(text, mp3, js)); break
            except Exception:
                if k == 3:
                    raise
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", str(SR), "-ac", "1", wav], check=True)
    with wave.open(wav) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return data, json.load(open(js, encoding="utf-8"))


def plan():
    t = 0.0
    for i, sh in enumerate(SHOTS):
        sh["i"] = i
        if sh.get("title"):
            sh["vo"], sh["words"] = None, []
        else:
            vo, words = tts(sh["text"])
            sh["vo"], sh["words"] = vo, words
            sh["dur"] = LEAD + len(vo) / SR + TAIL
        sh["nframes"] = int(round(sh["dur"] * FPS))
        sh["dur"] = sh["nframes"] / FPS
        sh["start"] = t
        t += sh["dur"]
    return t


# ------------------------------------------------------------------ desenho por quadro
_cache = {}


def bg_img(name):
    if ("bg", name) not in _cache:
        im = Image.open(os.path.join(BG, name + ".png")).convert("RGB")
        s = max(WW / im.width, WH / im.height)
        im = im.resize((int(im.width * s + 0.5), int(im.height * s + 0.5)), Image.LANCZOS)
        x, y = (im.width - WW) // 2, (im.height - WH) // 2
        _cache[("bg", name)] = im.crop((x, y, x + WW, y + WH))
    return _cache[("bg", name)]


def sprite(a, mood, pose, legs, eyes, h, dark=False):
    key = ("spr", a["who"] if a["who"] == "creature" else id(a["who"]), mood, pose, legs, eyes, int(h), dark, a.get("look", 0))
    if key not in _cache:
        if a["who"] == "creature":
            im, ax, ay = creature(1300, dark=dark, mood=("scared" if mood == "scared" else "still"), eyes=eyes)
            base = 1300
        else:
            im, ax, ay = person(a["who"], mood, eyes, pose, legs, a.get("look", 0.0), 900)
            base = 900
        k = h / base
        _cache[key] = (im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS), ax * k, ay * k)
    return _cache[key]


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def actor_state(a, t, dur, seed):
    """devolve (x_px, y_px, sprite, alpha)"""
    x, y, h = a["x"], a["y"], a["h"]
    mood, pose, legs = a["mood"], a["pose"], "stand"
    anim = a["anim"]
    dx = dy = 0.0
    rng = np.random.default_rng(int(t * FPS) * 7 + seed)
    if anim == "walk":
        u = t / dur
        x = a["x0"] + (a["x1"] - a["x0"]) * u
        legs = "walk1" if int(t / 0.2) % 2 == 0 else "walk2"
        dy = -abs(math.sin(math.pi * t / 0.2)) * h * 0.015
    elif anim == "run":
        t0 = a.get("t0", 0.0)
        if t < t0:
            dx = (rng.random() - 0.5) * h * 0.012
        else:
            u = ease((t - t0) / max(dur - t0, 0.1)) ** 1.3
            x = a["x0"] + (a["x1"] - a["x0"]) * u
            legs = "walk1" if int(t / 0.12) % 2 == 0 else "walk2"
            pose = "run"
            dy = -abs(math.sin(math.pi * t / 0.12)) * h * 0.04
    elif anim == "enter":
        u = ease(t / 0.7)
        x = (a["x"] - 0.6) + 0.6 * u
        if u < 1:
            legs = "walk1" if int(t / 0.15) % 2 == 0 else "walk2"
    elif anim == "shake":
        dx = (rng.random() - 0.5) * h * 0.012
        dy = (rng.random() - 0.5) * h * 0.006
    elif anim == "tremble":
        dx = (rng.random() - 0.5) * h * 0.01
    # respiração
    if anim in ("idle", "breathe", "shake", "tremble", "enter"):
        dy += -abs(math.sin(2 * math.pi * 0.7 * t + seed)) * h * 0.006
    # piscar
    eyes = "closed" if ((t + seed * 0.37) % 3.1) < 0.11 else "open"
    if a["who"] == "creature":
        eyes = "closed" if ((t + 1.3) % 4.7) < 0.12 else "open"
    dark = a.get("dark", False)
    spr = sprite(a, mood, pose, legs, eyes, h, dark)
    y += DY
    out = [(x * WW + dx - spr[1], y * WH + dy - spr[2], spr[0], 1.0)]
    if a.get("reveal"):
        k = ease(t / a["reveal"])
        if k < 1:
            sd = sprite(a, mood, pose, legs, eyes, h, True)
            out = [(x * WW + dx - sd[1], y * WH + dy - sd[2], sd[0], 1.0), (out[0][0], out[0][1], out[0][2], k)]
    return out


def red_glow(size, r):
    key = ("red", r)
    if key not in _cache:
        g = Image.new("RGBA", (int(r * 2), int(r * 2)), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((r * 0.35, r * 0.35, r * 1.65, r * 1.65), fill=(255, 30, 20, 255))
        _cache[key] = g.filter(ImageFilter.GaussianBlur(r * 0.3))
    return _cache[key]


def vignette():
    if "vig" not in _cache:
        yy, xx = np.mgrid[0:OH, 0:OW]
        d = np.sqrt(((xx - OW / 2) / (OW / 2)) ** 2 + ((yy - OH / 2) / (OH / 2)) ** 2) / math.sqrt(2)
        a = (np.clip(d, 0, 1) ** 2.2 * 200).astype(np.uint8)
        v = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
        v.putalpha(Image.fromarray(a))
        _cache["vig"] = v
    return _cache["vig"]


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


def paste_center(base, im, cx, cy, alpha=1.0, scale=1.0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


# legendas: grupos de até 4 palavras, palavra falada em amarelo
CAP_F = None


def caption_groups(words):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= 4 or sum(len(c[2]) + 1 for c in cur) + len(w[2]) > 24 or w[0] - cur[-1][1] > 0.3 or cur[-1][2][-1:] in ".?!:,"):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def caption_img(group, k):
    key = ("cap", tuple(w[2] for w in group), k)
    if key not in _cache:
        f = font("Bold", 64)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        parts = [w[2] for w in group]
        sp = d.textlength(" ", font=f)
        widths = [d.textlength(p, font=f) for p in parts]
        tw = sum(widths) + sp * (len(parts) - 1)
        pad = 50
        im = Image.new("RGBA", (int(tw + pad * 2), 64 * 2 + pad), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        x = pad
        for i, p in enumerate(parts):
            ImageDraw.Draw(sh).text((x + 3, pad // 2 + 6), p, font=f, fill=(0, 0, 0, 240), stroke_width=6, stroke_fill=(0, 0, 0, 240))
            x += widths[i] + sp
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
        x = pad
        dd = ImageDraw.Draw(im)
        for i, p in enumerate(parts):
            dd.text((x, pad // 2), p, font=f, fill=YELLOW if i == k else WHITE, stroke_width=2, stroke_fill=(20, 16, 14))
            x += widths[i] + sp
        _cache[key] = im
    return _cache[key]


def chapter_img(num, title):
    key = ("chap", num, title)
    if key not in _cache:
        f1, f2 = font("Bold", 30), font("ExtraBold", 58)
        im = Image.new("RGBA", (900, 170), (0, 0, 0, 0))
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


def title_frame(t, dur):
    if "title_bg" not in _cache:
        im = bg_img("muro").resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(14))
        arr = (np.asarray(im, np.float32) * 0.35).astype(np.uint8)
        _cache["title_bg"] = Image.fromarray(arr).convert("RGBA")
    fr = _cache["title_bg"].copy()
    k = ease(t / 0.5) * (1 - ease((t - dur + 0.45) / 0.45))
    # olhos vermelhos lá embaixo
    for sgn in (-1, 1):
        g = red_glow(None, 70)
        paste_center(fr, g, OW / 2 + sgn * 46, OH * 0.8, 0.55 * k)
        ImageDraw.Draw(fr).ellipse((OW / 2 + sgn * 46 - 9, OH * 0.8 - 6, OW / 2 + sgn * 46 + 9, OH * 0.8 + 6), fill=(255, 120, 100, int(255 * k)))
    # moldura dourada
    box = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bx0, by0, bx1, by1 = 110, 700, OW - 110, 1130
    gold = (214, 170, 80)
    bd.rectangle((bx0, by0, bx1, by1), outline=gold + (230,), width=4)
    bd.rectangle((bx0 + 14, by0 + 14, bx1 - 14, by1 - 14), outline=gold + (120,), width=2)
    for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        bd.polygon([(cx_, cy_ - 14), (cx_ + 14, cy_), (cx_, cy_ + 14), (cx_ - 14, cy_)], fill=gold + (255,))
    if k < 1:
        box.putalpha(box.getchannel("A").point(lambda v: int(v * k)))
    fr.alpha_composite(box)
    s = 1.0 + 0.06 * (1 - ease(t / 0.6))
    paste_center(fr, text_img("O ET DE", font("ExtraBold", 92), (240, 214, 150), glow=(255, 180, 60)), OW / 2, 820, k, s)
    paste_center(fr, text_img("VARGINHA", font("Black", 150), (255, 70, 40), glow=(255, 40, 20)), OW / 2, 985, k, s)
    paste_center(fr, text_img("CASO REAL · 1996", font("Bold", 34), (230, 220, 200)), OW / 2, 1210, k * 0.9)
    return fr


def render_frame(sh, f, words_groups):
    t = f / FPS
    dur = sh["dur"]
    if sh.get("title"):
        fr = title_frame(t, dur)
        fr.alpha_composite(vignette())
        return fr.convert("RGB")
    fx = sh.get("fx", {})
    world = bg_img(sh["bg"]).copy().convert("RGBA")
    # brilho vermelho atrás da criatura
    if "red" in fx:
        rx, ry, rr = fx["red"]
        puls = 0.55 + 0.35 * math.sin(2 * math.pi * 1.1 * t)
        g = red_glow(None, rr)
        paste_center(world, g, rx * WW, (ry + DY) * WH, 0.55 * puls)
    for i, a in enumerate(sh.get("actors", [])):
        for x, y, im, al in actor_state(a, t, dur, i * 3 + sh["i"]):
            if al >= 1.0:
                world.alpha_composite(im, (int(x), int(y)))
            elif al > 0:
                tmp = im.copy()
                tmp.putalpha(tmp.getchannel("A").point(lambda v, al=al: int(v * al)))
                world.alpha_composite(tmp, (int(x), int(y)))
    # câmera
    z0, z1, (cx0, cy0), (cx1, cy1) = sh["cam"]
    u = ease(t / dur)
    z = z0 + (z1 - z0) * u
    cx, cy = cx0 + (cx1 - cx0) * u, cy0 + (cy1 - cy0) * u
    if fx.get("heartbeat"):
        ph = t % 0.85
        z *= 1 + 0.035 * (math.exp(-(ph / 0.05) ** 2) + 0.6 * math.exp(-((ph - 0.22) / 0.05) ** 2))
    jx = jy = 0.0
    if fx.get("shake"):
        jx, jy = math.sin(t * 37) * 9 + math.sin(t * 23) * 6, math.sin(t * 29) * 7
    vw, vh = WW / z, WH / z
    x0 = min(max(cx * WW - vw / 2 + jx, 0), WW - vw)
    y0 = min(max(cy * WH - vh / 2 + jy, 0), WH - vh)
    fr = world.resize((OW, OH), Image.BILINEAR, box=(x0, y0, x0 + vw, y0 + vh))
    sc = OW / vw

    def to_screen(wx, wy):
        return (wx - x0) * sc, (wy - y0) * sc
    # chuva
    if fx.get("rain"):
        lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        rng = np.random.default_rng(5)
        n = int(220 * fx["rain"])
        xs, ys, sp, ln = rng.random(n) * OW * 1.2, rng.random(n) * OH, 1600 + rng.random(n) * 900, 30 + rng.random(n) * 40
        for k in range(n):
            yy = (ys[k] + sp[k] * t) % (OH + 100) - 50
            xx = (xs[k] - 0.25 * yy) % OW
            ld.line((xx, yy, xx - ln[k] * 0.25, yy - ln[k]), fill=(200, 215, 230, 70), width=2)
        fr.alpha_composite(lay)
    # relâmpago
    for lt in fx.get("lightning", []):
        if 0 <= t - lt < 0.35:
            k = (1 - (t - lt) / 0.35) * (0.7 if int((t - lt) * 30) % 3 != 1 else 0.25)
            fr.alpha_composite(Image.new("RGBA", (OW, OH), (220, 230, 255, int(150 * k))))
    # luz piscando (hospital)
    if fx.get("flicker"):
        rng = np.random.default_rng(int(t * 12))
        if rng.random() < 0.22:
            fr.alpha_composite(Image.new("RGBA", (OW, OH), (0, 0, 0, int(80 + rng.random() * 100))))
    fr.alpha_composite(vignette())
    # nomes dos personagens (aparecem quando o nome é falado)
    if sh.get("nametags"):
        for name, a in zip(sh["nametags"], sh["actors"]):
            wi = next((j for j, w in enumerate(sh["words"]) if w[2].strip(",.").lower() == name.lower()), None)
            if wi is None:
                continue
            ts_ = LEAD + sh["words"][wi][0]
            if t < ts_:
                continue
            k = ease((t - ts_) / 0.25)
            ax_, ay_ = actor_state(a, t, dur, 0)[0][:2]
            hx, hy = to_screen(a["x"] * WW, (a["y"] + DY) * WH - a["h"] * 1.02)
            tag = text_img(a["name"], font("ExtraBold", 40), YELLOW)
            paste_center(fr, tag, hx, hy, k, 0.8 + 0.2 * k)
    # cartela de data/lugar
    if sh.get("card"):
        k = ease((t - 0.3) / 0.4) * (1 - ease((t - dur + 0.4) / 0.4))
        paste_center(fr, text_img(sh["card"][0], font("ExtraBold", 66), YELLOW, glow=(255, 150, 20)), OW / 2, 470, k, 0.9 + 0.1 * k)
        paste_center(fr, text_img(sh["card"][1], font("Bold", 38), WHITE), OW / 2, 555, k)
    # carimbo
    if sh.get("stamp"):
        wi = next((j for j, w in enumerate(sh["words"]) if w[2].lower().startswith("encerrado")), len(sh["words"]) - 1)
        ts_ = LEAD + sh["words"][wi - 1][0] if wi > 0 else dur - 1
        if t >= ts_:
            k = ease((t - ts_) / 0.18)
            st = stamp_img(sh["stamp"])
            paste_center(fr, st, OW / 2, 780, min(1, k * 1.5), 2.2 - 1.2 * k)
    # CTA
    if sh.get("cta"):
        k = ease((t - 0.6) / 0.4)
        paste_center(fr, cta_img(), OW / 2, 520, k, 0.85 + 0.15 * k)
    # rótulo de capítulo
    if sh.get("chapter"):
        k = ease((t - 0.15) / 0.35) * (1 - ease((t - 3.4) / 0.4))
        if k > 0:
            im = chapter_img(*sh["chapter"])
            paste_center(fr, im, 60 + im.width / 2, 250, k)
    # marca d'água
    wm = text_img(HANDLE, font("SemiBold", 26), (255, 255, 255))
    paste_center(fr, wm, OW - wm.width / 2 - 20, 150, 0.55)
    # legenda
    tt = t - LEAD
    for gi, grp in enumerate(words_groups):
        g_end = words_groups[gi + 1][0][0] if gi + 1 < len(words_groups) else grp[-1][1] + 0.6
        if grp[0][0] - 0.05 <= tt < g_end:
            k = max(j for j, w in enumerate(grp) if w[0] - 0.05 <= tt) if any(w[0] - 0.05 <= tt for w in grp) else 0
            im = caption_img(grp, k)
            pop = 1.0 + 0.08 * (1 - ease((tt - grp[0][0]) / 0.12))
            fit = min(1.0, 1010 / im.width)
            paste_center(fr, im, OW / 2, CAP_Y, 1.0, pop * fit)
            break
    return fr.convert("RGB")


def stamp_img(text):
    key = ("stamp", text)
    if key not in _cache:
        f = font("Black", 110)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        w, h = r - l + 90, b - t + 70
        im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((20, 20, 20 + w, 20 + h), 18, outline=(220, 30, 38, 255), width=12)
        dd.text((20 + w / 2, 20 + h / 2), text, font=f, fill=(220, 30, 38, 255), anchor="mm")
        # textura de carimbo gasto
        rng = np.random.default_rng(1)
        a = np.asarray(im.getchannel("A"), np.float32)
        a *= (rng.random(a.shape) > 0.12)
        im.putalpha(Image.fromarray(a.astype(np.uint8)))
        _cache[key] = im.rotate(-12, expand=True, resample=Image.BICUBIC)
    return _cache[key]


def cta_img():
    if "cta" not in _cache:
        f1, f2 = font("Black", 60), font("ExtraBold", 44)
        im = Image.new("RGBA", (980, 260), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((40, 20, 940, 140), 60, fill=(220, 30, 38, 255), outline=(255, 255, 255, 255), width=5)
        d.text((490, 80), "SIGA " + HANDLE, font=f2, fill=WHITE, anchor="mm")
        sh = text_img("E COMENTE O QUE ACHA", font("ExtraBold", 46), YELLOW)
        im.alpha_composite(sh, (int(490 - sh.width / 2), 150))
        _cache["cta"] = im
    return _cache["cta"]


# ------------------------------------------------------------------ render (um processo por cena)
def render_shot(args):
    sh, path = args
    if os.path.exists(path):
        return path
    groups = caption_groups(sh["words"]) if sh["words"] else []
    tmp = path[:-4] + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-threads", "2", tmp],
                         stdin=subprocess.PIPE, creationflags=LOWPRIO)
    for f in range(sh["nframes"]):
        p.stdin.write(render_frame(sh, f, groups).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg falhou em " + path)
    os.replace(tmp, path)
    return path


def shot_key(sh):
    clean = {k: v for k, v in sh.items() if k not in ("vo", "words", "start", "i")}
    return hashlib.md5((repr(clean) + open(__file__, encoding="utf-8").read() +
                        open(os.path.join(HERE, "chars.py"), encoding="utf-8").read()).encode()).hexdigest()[:8]


# ------------------------------------------------------------------ áudio: trilha + efeitos sintetizados
def lp(x, a):
    """passa-baixa 1 polo via filtro IIR vetorizado (scipy-free): usa lfilter caseiro por blocos"""
    y = np.empty_like(x)
    acc = 0.0
    # vetorização: aproximação por média móvel exponencial em blocos de 1 amostra é lenta; use cumsum (média móvel)
    k = max(1, int(1 / max(a, 1e-4)))
    c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
    idx = np.arange(len(x))
    lo = np.clip(idx - k, 0, len(x))
    y = ((c[idx + 1] - c[lo]) / np.maximum(idx + 1 - lo, 1)).astype(np.float32)
    return y


def env_ad(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1) * np.exp(-np.maximum(t - a, 0) / d)


def sfx_whoosh(seed=0):
    rng = np.random.default_rng(seed)
    n = int(0.6 * SR)
    x = rng.standard_normal(n).astype(np.float32)
    x = lp(x, 0.2) - lp(x, 0.01)
    t = np.linspace(0, 1, n)
    return (x * np.sin(np.pi * t) ** 2 / (np.abs(x).max() + 1e-9) * 0.8).astype(np.float32)


def sfx_boom():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    f = 30 + 50 * np.exp(-t * 6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    return np.tanh(x * 1.8).astype(np.float32) * 0.95


def sfx_sting():
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    x = sum(np.sign(np.sin(2 * np.pi * f * t)) * 0.2 for f in (466.2, 493.9, 523.3, 987.8))
    x = lp(x.astype(np.float32), 0.25)
    return (x * env_ad(n, 0.01, 0.5) * 0.7).astype(np.float32)


def sfx_heartbeat(dur=4.0):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    beat = np.sin(2 * np.pi * 52 * np.arange(int(0.18 * SR)) / SR) * env_ad(int(0.18 * SR), 0.005, 0.05)
    for s in np.arange(0, dur, 0.85):
        for off, g in ((0, 1.0), (0.22, 0.7)):
            i = int((s + off) * SR)
            e = min(n, i + len(beat))
            out[i:e] += beat[: e - i] * g
    return np.tanh(out * 2.5).astype(np.float32) * 0.9


def sfx_thunder(seed=1):
    rng = np.random.default_rng(seed)
    n = int(3.0 * SR)
    x = lp(rng.standard_normal(n).astype(np.float32), 0.02) * 6
    crack = rng.standard_normal(n).astype(np.float32) * env_ad(n, 0.002, 0.08) * 0.5
    return np.tanh((x * env_ad(n, 0.05, 0.9) + crack) * 1.5).astype(np.float32) * 0.8


def sfx_rumble(dur=6.0):
    rng = np.random.default_rng(3)
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = lp(rng.standard_normal(n).astype(np.float32), 0.01) * 8 + np.sin(2 * np.pi * 38 * t) * 0.3
    return (x * np.minimum(t / 1.0, 1) * np.minimum((dur - t) / 1.5, 1) * 0.5).astype(np.float32)


def rain_loop(n, seed=9):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n).astype(np.float32)
    return ((lp(x, 0.5) - lp(x, 0.05)) * 0.25).astype(np.float32)


def music(total):
    n = int(total * SR) + SR
    t = np.arange(n) / SR
    m = np.zeros(n, np.float32)
    for f, g, lf in ((55, 0.35, 0.05), (82.41, 0.22, 0.07), (110, 0.16, 0.03), (130.81, 0.1, 0.09), (164.8, 0.06, 0.11)):
        m += (np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * 0.2 * t) * 0.5) * g * (0.6 + 0.4 * np.sin(2 * np.pi * lf * t))).astype(np.float32)
    rng = np.random.default_rng(11)
    wind = lp(rng.standard_normal(n).astype(np.float32), 0.004) * 10
    m += wind * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t)).astype(np.float32) * 0.25
    # badaladas graves
    bell_n = int(5 * SR)
    bt = np.arange(bell_n) / SR
    bell = (np.sin(2 * np.pi * 73.4 * bt) + 0.4 * np.sin(2 * np.pi * 146.8 * bt + 0.3) + 0.2 * np.sin(2 * np.pi * 220.1 * bt)) * np.exp(-bt * 0.8)
    for s in np.arange(4, total, 9.5):
        i = int(s * SR)
        e = min(n, i + bell_n)
        m[i:e] += bell[: e - i].astype(np.float32) * 0.25
    fade = np.minimum(t / 2, 1) * np.minimum(np.maximum(total - t, 0) / 2.5, 1)
    return (m * fade * 0.35).astype(np.float32)


def build_audio(total):
    n = int(total * SR) + SR
    narr = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)

    def put(arr, sig, t, g=1.0):
        i = int(t * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        e = min(len(arr), i + len(sig))
        if e > i:
            arr[i:e] += sig[: e - i] * g
    wh = [sfx_whoosh(s) for s in range(4)]
    for sh in SHOTS:
        if sh["vo"] is not None:
            put(narr, sh["vo"], sh["start"] + LEAD)
        if sh.get("fx", {}).get("rain"):
            put(fx, rain_loop(int(sh["dur"] * SR)), sh["start"], 0.6 * sh["fx"]["rain"])
        for s in sh.get("sfx", []):
            name, _, at = s.partition("@")
            t0 = sh["start"] + (float(at) if at else 0.0)
            if name == "whoosh":
                put(fx, wh[sh["i"] % 4], t0 - 0.25, 0.7)
            elif name == "boom":
                put(fx, sfx_boom(), t0 + (0.1 if sh.get("title") else 0.0), 0.9)
            elif name == "sting":
                put(fx, sfx_sting(), t0, 0.45)
            elif name == "heartbeat":
                put(fx, sfx_heartbeat(sh["dur"]), t0, 0.8)
            elif name == "thunder":
                put(fx, sfx_thunder(int(t0 * 10)), t0, 0.9)
            elif name == "rumble":
                put(fx, sfx_rumble(sh["dur"]), t0, 0.8)
        if sh.get("stamp"):
            wi = next((j for j, w in enumerate(sh["words"]) if w[2].lower().startswith("encerrado")), len(sh["words"]) - 1)
            put(fx, sfx_boom(), sh["start"] + LEAD + sh["words"][wi - 1][0], 0.8)
        if sh.get("chapter"):
            put(fx, wh[(sh["i"] + 1) % 4], sh["start"] - 0.2, 0.6)
    fx = np.nan_to_num(fx)
    assert not np.isnan(narr).any()
    for name, arr, ch in (("narr", narr, 1), ("sfx", fx, 1), ("music", music(total), 1)):
        a = np.clip(np.nan_to_num(arr[: int(total * SR)]), -1, 1)
        with wave.open(os.path.join(BUILD, name + ".wav"), "wb") as w:
            w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((a * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ main
def main():
    total = plan()
    print(f"duração: {total:.1f}s ({len(SHOTS)} cenas)")
    for sh in SHOTS:
        print(f"  {sh['i']:2d} {sh['start']:6.1f}s +{sh['dur']:4.1f}s  {sh.get('text', '[TÍTULO]')[:70]}")
    if "--plan" in sys.argv:
        return
    if "--frames" in sys.argv:
        os.makedirs(os.path.join(BUILD, "frames"), exist_ok=True)
        for sh in SHOTS:
            g = caption_groups(sh["words"]) if sh["words"] else []
            render_frame(sh, int(sh["nframes"] * 0.6), g).save(os.path.join(BUILD, "frames", f"s{sh['i']:02d}.jpg"), quality=85)
        print("quadros em build/frames")
        return
    jobs = [(sh, os.path.join(BUILD, f"shot_{sh['i']:02d}_{shot_key(sh)}.mp4")) for sh in SHOTS]
    todo = [j for j in jobs if not os.path.exists(j[1])]
    print(f"renderizando {len(todo)} cenas ({len(jobs) - len(todo)} em cache)...", flush=True)
    with ProcessPoolExecutor(4) as ex:
        for k, p in enumerate(ex.map(render_shot, todo), 1):
            print(f"  cena {k}/{len(todo)} ok", flush=True)
    open(os.path.join(BUILD, "parts.txt"), "w").write("".join(f"file '{os.path.basename(p)}'\n" for _, p in jobs))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "parts.txt", "-c", "copy", "video.mp4"],
                   cwd=BUILD, check=True)
    print("áudio...", flush=True)
    build_audio(total)
    tmp = OUT[:-4] + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "video.mp4", "-i", "narr.wav", "-i", "music.wav", "-i", "sfx.wav",
                    "-filter_complex",
                    "[1:a]asplit=2[n][sc];[2:a]volume=0.9[m0];[m0][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=600[m];"
                    "[3:a]volume=0.8[f];[n][m][f]amix=inputs=3:duration=first:normalize=0,aformat=channel_layouts=stereo,"
                    "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
                    "-movflags", "+faststart", tmp], cwd=BUILD, check=True, creationflags=LOWPRIO)
    os.replace(tmp, OUT)
    print("pronto:", OUT)


if __name__ == "__main__":
    main()
