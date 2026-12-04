# -*- coding: utf-8 -*-
"""Caso Assombrado — Ep. 2: "CHARLIE CHARLIE" (2015). Short vertical 1080x1920 30fps, animação em código.

Animação real: personagens com esqueleto (rig.py) — braços/pernas/cabeça interpolados entre poses chave, caminhada,
fala (boca), piscar, respiração; objetos animados (lápis girando, mãos, papel, celular gravando, feed viral,
bilhete digitado, TV com plantão, giz desenhando na lousa, tela de cinema); luzes piscando e a sombra do Charlie.
Tudo sincronizado com palavras da narração ("w:girou").

Uso: python ep2.py [--plan | --frames | --shot N]
"""
import asyncio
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

from cast import BIA, DAVI, JULIA, LUCAS
from rig import POSES, charlie_part, draw_actor, lerp_pose

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
BG = os.path.join(HERE, "bg")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
WINF = "C:/Windows/Fonts/"
OUT = os.path.join(HERE, "caso_assombrado_charlie_charlie.mp4")
os.makedirs(BUILD, exist_ok=True)

OW, OH, FPS = 1080, 1920, 30
WW, WH = 1296, 2304
SR = 48000
LEAD, TAIL, GAPSEG = 0.08, 0.2, 0.15
VOICES = {"N": ("pt-BR-AntonioNeural", "+4%", "-4Hz"), "J": ("pt-BR-ThalitaMultilingualNeural", "-6%", "-2Hz")}
YELLOW, WHITE = (255, 204, 32), (255, 255, 255)
HANDLE = "@CasoAssombrados"
CAP_Y = 1450
LOWPRIO = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{name}.ttf"), int(size))


def hand_font(size, bold=False):
    return ImageFont.truetype(WINF + ("segoeprb.ttf" if bold else "segoepr.ttf"), int(size))


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ personagens nas cenas
def ACT(spec, x, y, h, keys, **kw):
    """keys: [(tempo, "pose")]; tempo pode ser número ou "w:palavra[+/-s]" / "end-0.5" """
    return dict(spec=spec, x=x, y=y, h=h, keys=keys, **kw)


GROUND = 0.79
def GANG(pose_l="phone", pose_b="stand", pose_d="stand", pose_j="cross", **kw):
    base = [dict(spec=LUCAS, x=0.17, y=GROUND, h=600, keys=[(0, pose_l)], prop="phone", look=0.6),
            dict(spec=BIA, x=0.38, y=GROUND - 0.035, h=560, keys=[(0, pose_b)], look=0.3),
            dict(spec=DAVI, x=0.62, y=GROUND - 0.035, h=580, keys=[(0, pose_d)], look=-0.3),
            dict(spec=JULIA, x=0.84, y=GROUND, h=610, keys=[(0, pose_j)], look=-0.6, mood="smirk")]
    for a, k in zip(base, "lbdj"):
        a.update(kw.get(k, {}))
    return base


# ------------------------------------------------------------------ roteiro
SHOTS = [
    # ---- gancho
    dict(bg="fachada", segs=[("N", "Maio de dois mil e quinze.")], cam=(1.0, 1.12, (0.5, 0.4), (0.5, 0.36)),
         card=("MAIO DE 2015", "ESCOLAS DO BRASIL"), fx=dict(window_flicker=1), sfx=["wind"]),
    dict(bg="sala", segs=[("N", "Em escolas do Brasil inteiro, alunos repetiam a mesma pergunta, baixinho:")],
         cam=(1.05, 1.18, (0.5, 0.6), (0.5, 0.62)), dark=0.5, desk=True,
         actors=GANG(pose_l="phone", pose_b="reach", pose_d="reach", pose_j="stand", j=dict(mood="worried")), fx=dict(phone_glow=(0.24, 0.6))),
    dict(bg="mesa", segs=[("J", "Charlie, Charlie... você está aí?")], cam=(1.25, 1.35, (0.5, 0.5), (0.5, 0.5)), top=dict(spin=[]),
         dark=0.35, sfx=["whisper_pad"]),
    dict(bg="mesa", segs=[("N", "E o lápis... se mexeu.")], cam=(1.5, 1.9, (0.5, 0.5), (0.5, 0.5)), dark=0.35,
         top=dict(spin=[("w:mexeu-0.3", "w:mexeu+0.9", 0, 32)]), sfx=["creak@w:mexeu-0.3", "sting@w:mexeu"]),
    dict(title=True, dur=2.4, sfx=["boom"]),
    # ---- capítulo 1
    dict(bg="quarto", chapter=("CAPÍTULO UM", "O DESAFIO"),
         segs=[("N", "Tudo começou com um vídeo na internet. Em poucos dias, a hashtag tinha milhões de visualizações.")],
         cam=(1.0, 1.06, (0.5, 0.5), (0.5, 0.5)), viral=True, sfx=["pings"]),
    dict(bg="lousa", segs=[("N", "As regras eram simples: numa folha, você desenha uma cruz, e escreve sim e não nos cantos.")],
         cam=(1.0, 1.04, (0.5, 0.48), (0.5, 0.48)), chalk="rules1", sfx=["chalk@w:desenha", "chalk@w:escreve"]),
    dict(bg="lousa", segs=[("N", "Coloca um lápis em cima do outro, formando um xis, e chama o Charlie. Se o lápis de cima girar, é porque ele respondeu.")],
         cam=(1.04, 1.08, (0.5, 0.48), (0.5, 0.48)), chalk="rules2", sfx=["chalk@w:Coloca", "chalk@w:girar"]),
    # ---- capítulo 2
    dict(bg="sala", chapter=("CAPÍTULO DOIS", "O INTERVALO"),
         segs=[("N", "Imagina a cena, que se repetiu em centenas de escolas. Hora do intervalo.")],
         cam=(1.0, 1.1, (0.5, 0.55), (0.5, 0.6)), desk=True, sfx=["bell"],
         actors=[ACT(LUCAS, 0.17, GROUND, 600, [(0, "stand"), ("w:intervalo", "wave")], walk=(0.0, 2.2, -0.25, 0.17), look=0.5),
                 ACT(BIA, 0.38, GROUND - 0.035, 560, [(0, "stand")], walk=(0.4, 2.6, -0.3, 0.38), look=0.3),
                 ACT(DAVI, 0.62, GROUND - 0.035, 580, [(0, "stand")], walk=(0.2, 2.4, 1.3, 0.62), look=-0.3),
                 ACT(JULIA, 0.84, GROUND, 610, [(0, "stand"), ("w:intervalo", "cross")], walk=(0.6, 2.8, 1.35, 0.84), look=-0.5, mood="calm")]),
    dict(bg="sala", segs=[("N", "Lucas filmava com o celular. Bia escreveu o sim e o não. Davi montou os lápis.")],
         cam=(1.15, 1.15, (0.3, 0.6), (0.62, 0.6)), desk=True, nametags=["Lucas", "Bia", "Davi"],
         actors=[ACT(LUCAS, 0.17, GROUND, 600, [(0, "stand"), ("w:filmava", "phone_up")], prop="phone", look=0.6, talk=[("w:Lucas", "w:celular+0.3")]),
                 ACT(BIA, 0.38, GROUND - 0.035, 560, [(0, "stand"), ("w:escreveu", "write"), ("w:Davi", "stand")], look=0.6),
                 ACT(DAVI, 0.62, GROUND - 0.035, 580, [(0, "stand"), ("w:montou", "reach"), ("end-0.2", "stand")], look=-0.6),
                 ACT(JULIA, 0.84, GROUND, 610, [(0, "cross")], look=-0.6, mood="smirk")], paper_on_desk=True),
    dict(bg="sala", segs=[("N", "E Júlia, que não acreditava em nada disso, fez a pergunta.")],
         cam=(1.5, 1.7, (0.78, 0.5), (0.8, 0.48)), desk=True, nametags=["Júlia"],
         actors=GANG(pose_l="phone_up", pose_b="stand", pose_d="stand", pose_j="cross",
                     j=dict(keys=[(0, "cross"), ("w:pergunta", "chin")], mood="smirk")), paper_on_desk=True),
    dict(bg="mesa", segs=[("J", "Charlie, Charlie... você está aí?")], cam=(1.2, 1.3, (0.5, 0.5), (0.5, 0.5)), top=dict(spin=[]),
         pov=True, dark=0.15, sfx=["whisper_pad"]),
    dict(bg="mesa", segs=[("N", "Silêncio. E então, devagar, o lápis girou... até o sim.")], cam=(1.35, 1.6, (0.5, 0.5), (0.5, 0.5)),
         top=dict(spin=[("w:girou-0.2", "w:sim", 0, 42)]), pov=True, dark=0.15, sfx=["creak@w:girou-0.2", "sting@w:sim"]),
    dict(bg="sala", segs=[("N", "Bia gritou. Davi pulou pra trás.")], cam=(1.2, 1.3, (0.5, 0.58), (0.5, 0.58)), desk=True, paper_on_desk=True,
         fx=dict(shake=("w:gritou", "w:gritou+0.8")),
         actors=[ACT(LUCAS, 0.17, GROUND, 600, [(0, "phone_up"), ("w:pulou", "flinch")], prop="phone", look=0.6, mood="scared"),
                 ACT(BIA, 0.38, GROUND - 0.035, 560, [(0, "stand"), ("w:gritou", "hands_face")], mood="terrified", mood_at="w:gritou", look=0.4),
                 ACT(DAVI, 0.62, GROUND - 0.035, 580, [(0, "stand"), ("w:pulou", "hands_up")], mood="scared", mood_at="w:pulou",
                     jump=("w:pulou", 0.12), look=-0.4),
                 ACT(JULIA, 0.84, GROUND, 610, [(0, "chin")], look=-0.6, mood="smirk")], sfx=["gasp@w:gritou", "chair@w:pulou"]),
    dict(bg="sala", segs=[("N", "Júlia riu, e perguntou de novo:"), ("J", "Charlie... você está nesta sala?")],
         cam=(1.4, 1.55, (0.72, 0.52), (0.74, 0.5)), desk=True, paper_on_desk=True,
         actors=GANG(pose_l="phone_up", pose_b="hands_face", pose_d="flinch", pose_j="laugh",
                     b=dict(mood="terrified"), d=dict(mood="scared"),
                     j=dict(keys=[(0, "laugh"), ("w:perguntou", "stand")], mood="laugh", mood2=("w:perguntou", "smirk"), talk_voice="J"))),
    dict(bg="mesa", segs=[("N", "Sim.")], cam=(1.6, 1.75, (0.5, 0.5), (0.5, 0.5)), top=dict(spin=[(0.0, 0.5, 42, 400)]), dark=0.2,
         sfx=["creak@0.0", "sting@0.3"]),
    dict(bg="sala", segs=[("N", "E as luzes da sala... piscaram.")], cam=(1.1, 1.2, (0.5, 0.56), (0.5, 0.56)), desk=True, paper_on_desk=True,
         fx=dict(blackout=("w:piscaram-0.3", "end"), shake=("w:piscaram", "end")), charlie=("w:piscaram", "end"),
         actors=GANG(pose_l="flinch", pose_b="hands_face", pose_d="hands_up", pose_j="flinch",
                     l=dict(mood="terrified"), b=dict(mood="terrified"), d=dict(mood="terrified"), j=dict(mood="terrified")),
         sfx=["buzz@w:luzes", "boom@w:piscaram", "sting@w:piscaram"]),
    # ---- capítulo 3
    dict(bg="corredor", chapter=("CAPÍTULO TRÊS", "O PÂNICO"),
         segs=[("N", "Histórias assim se espalharam pelo país. Escolas mandaram bilhete pros pais, proibindo a brincadeira.")],
         cam=(1.0, 1.08, (0.5, 0.5), (0.5, 0.5)), bilhete=True, sfx=["whoosh"]),
    dict(bg="salatv", segs=[("N", "Começaram a aparecer relatos na TV: alunos chorando, passando mal, desmaiando no meio da aula.")],
         cam=(1.15, 1.35, (0.53, 0.26), (0.53, 0.25)), tv=True, sfx=["news"]),
    dict(bg="fachada", segs=[("N", "E o Charlie ganhou uma origem: o espírito de um menino mexicano... ou um demônio.")],
         cam=(1.1, 1.3, (0.5, 0.55), (0.5, 0.52)), dark=0.25, charlie_show=dict(x=0.5, y=0.82, h=1100, t0="w:demônio-0.4"),
         sfx=["sting@w:demônio"]),
    # ---- capítulo 4
    dict(bg="lousa", chapter=("CAPÍTULO QUATRO", "A VERDADE"),
         segs=[("N", "Só que, no México, ninguém nunca tinha ouvido falar de demônio nenhum chamado Charlie.")],
         cam=(1.0, 1.05, (0.5, 0.48), (0.5, 0.48)), chalk="truth", sfx=["chalk@0.3", "chalk@w:ninguém"]),
    dict(bg="lousa", segs=[("N", "A explicação é física: um lápis equilibrado em cima do outro fica tão instável, que a respiração, um vento, ou a mesa tremendo, já fazem ele girar.")],
         cam=(1.0, 1.06, (0.5, 0.48), (0.5, 0.48)), chalk="physics", sfx=["chalk@0.2"]),
    dict(bg="sala", segs=[("N", "E o resto, o medo de todo mundo completava.")], cam=(1.1, 1.15, (0.5, 0.58), (0.5, 0.58)), desk=True,
         paper_on_desk=True, actors=GANG(pose_l="shrug", pose_b="stand", pose_d="chin", pose_j="cross",
                                         l=dict(mood="worried"), b=dict(mood="worried"), d=dict(mood="calm"), j=dict(mood="smirk"))),
    dict(bg="sala", segs=[("N", "Física... ou alguém respondeu mesmo?")], cam=(1.3, 1.6, (0.5, 0.62), (0.5, 0.64)), desk=True, dark=0.55,
         paper_on_desk=True, solo_pencil=True, charlie_eyes=True, sfx=["heartbeat"]),
    dict(bg="sala", segs=[("N", "Você já brincou de Charlie Charlie? Conta nos comentários... e segue o Caso Assombrado.")],
         cam=(1.1, 1.1, (0.5, 0.58), (0.5, 0.58)), desk=True, paper_on_desk=True, cta=True,
         actors=GANG(pose_l="wave", pose_b="point_r", pose_d="wave", pose_j="point_l",
                     l=dict(mood="calm", wave=True), b=dict(mood="talk"), d=dict(mood="calm", wave=True), j=dict(mood="smirk"))),
]


# ------------------------------------------------------------------ narração (várias vozes)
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


def tts(vk, text):
    voice, rate, pitch = VOICES[vk]
    key = hashlib.md5((voice + rate + pitch + text).encode()).hexdigest()[:10]
    mp3, js, wav = (os.path.join(BUILD, f"vo_{key}.{e}") for e in ("mp3", "json", "wav"))
    if not os.path.exists(wav):
        for k in range(4):
            try:
                asyncio.run(_tts(text, voice, rate, pitch, mp3, js)); break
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
        sh["words"], sh["vo"] = [], []
        if not sh.get("title"):
            off = LEAD
            for vk, text in sh["segs"]:
                data, words = tts(vk, text)
                sh["vo"].append((off, vk, data))
                sh["words"] += [[a + off, b + off, w, vk] for a, b, w in words]
                off += len(data) / SR + GAPSEG
            sh["dur"] = off - GAPSEG + TAIL
        sh["nframes"] = int(round(sh["dur"] * FPS))
        sh["dur"] = sh["nframes"] / FPS
        sh["start"] = t
        t += sh["dur"]
    return t


def norm(w):
    return re.sub(r"[^\wÀ-ú]", "", w.lower())


def cue(sh, c):
    """resolve tempo: número | 'end' | 'end-0.5' | 'w:palavra+0.2'"""
    if isinstance(c, (int, float)):
        return float(c)
    m = re.match(r"^(end|w:([^+\-]+))([+\-][\d.]+)?$", c)
    if not m:
        raise ValueError(c)
    off = float(m.group(3) or 0)
    if m.group(1) == "end":
        return sh["dur"] + off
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
        s = max(WW / im.width, WH / im.height)
        im = im.resize((int(im.width * s + 0.5), int(im.height * s + 0.5)), Image.LANCZOS)
        x, y = (im.width - WW) // 2, (im.height - WH) // 2
        im = im.crop((x, y, x + WW, y + WH))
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
        v.putalpha(Image.fromarray((np.clip(d, 0, 1) ** 2.2 * 200).astype(np.uint8)))
        _cache["vig"] = v
    return _cache["vig"]


# ------------------------------------------------------------------ objetos
def pencil_img(L, color=(250, 196, 30)):
    key = ("pencil", int(L), color)
    if key not in _cache:
        S = 2
        w, h = int(L * S), int(L * 0.075 * S)
        im = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        o = 4
        tip = w * 0.12
        d.polygon([(o, o + h / 2), (o + tip, o), (o + tip, o + h)], fill=(232, 196, 150))
        d.polygon([(o, o + h / 2), (o + tip * 0.35, o + h * 0.33), (o + tip * 0.35, o + h * 0.67)], fill=(50, 50, 54))
        d.rectangle((o + tip, o, o + w * 0.86, o + h), fill=color)
        d.rectangle((o + tip, o + h * 0.38, o + w * 0.86, o + h * 0.62), fill=tuple(min(255, int(c * 1.12)) for c in color))
        d.rectangle((o + w * 0.86, o, o + w * 0.92, o + h), fill=(190, 190, 196))
        d.rounded_rectangle((o + w * 0.92, o, o + w, o + h), int(h * 0.25), fill=(240, 120, 140))
        d.line((o, o + h / 2, o + tip, o), fill=(30, 22, 18), width=3)
        d.line((o, o + h / 2, o + tip, o + h), fill=(30, 22, 18), width=3)
        d.rectangle((o + tip, o, o + w, o + h), outline=(30, 22, 18), width=3)
        _cache[key] = im.reduce(S)
    return _cache[key]


def paper_img(w, h, words=True):
    key = ("paper", int(w), int(h), words)
    if key not in _cache:
        im = Image.new("RGBA", (int(w), int(h)), (248, 246, 238, 255))
        d = ImageDraw.Draw(im)
        for y in range(40, int(h), 46):
            d.line((0, y, w, y), fill=(170, 200, 230, 255), width=2)
        d.line((w * 0.1, 0, w * 0.1, h), fill=(230, 140, 140, 255), width=2)
        d.line((w / 2, h * 0.08, w / 2, h * 0.92), fill=(40, 40, 46), width=6)
        d.line((w * 0.08, h / 2, w * 0.92, h / 2), fill=(40, 40, 46), width=6)
        if words:
            f = hand_font(w * 0.13, True)
            for (tx, ty, s_) in ((0.27, 0.25, "SIM"), (0.73, 0.25, "NÃO"), (0.27, 0.75, "NÃO"), (0.73, 0.75, "SIM")):
                d.text((w * tx, h * ty), s_, font=f, fill=(40, 40, 50), anchor="mm")
        sh = Image.new("RGBA", (int(w) + 60, int(h) + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((30, 36, 30 + w, 36 + h), fill=(0, 0, 0, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(12))
        sh.alpha_composite(im, (30, 30))
        _cache[key] = sh
    return _cache[key]


def draw_topdown(world, sh, t):
    """carteira vista de cima: papel + 2 lápis em X; lápis de cima gira conforme sh['top']['spin']"""
    cx, cy = WW / 2, WH / 2
    paste_center(world, paper_img(820, 1060, True), cx, cy, 1.0, 1.0, 3)
    L = 760
    base = pencil_img(L, (250, 196, 30))
    paste_center(world, base, cx, cy + 6, 1.0, 1.0, 0)
    ang = 90.0
    for t0, t1, a0, a1 in sh["top"]["spin"]:
        t0, t1 = cue(sh, t0), cue(sh, t1)
        if t >= t0:
            u = ease((t - t0) / max(t1 - t0, 0.05))
            ang = 90.0 + (a0 + (a1 - a0) * u)
    if not sh["top"]["spin"] or t < cue(sh, sh["top"]["spin"][0][0]):
        ang += math.sin(t * 7) * 0.6        # tremidinha
    top = pencil_img(L, (240, 170, 40))
    shadow = Image.new("RGBA", top.size, (0, 0, 0, 0))
    shadow.putalpha(top.getchannel("A").point(lambda v: v // 2))
    paste_center(world, shadow.filter(ImageFilter.GaussianBlur(6)), cx + 14, cy + 20, 1.0, 1.0, ang)
    paste_center(world, top, cx, cy, 1.0, 1.0, ang)


def draw_desk(world, x, ytop, w, paper=False):
    d = ImageDraw.Draw(world)
    h = w * 0.07
    d.polygon([(x - w / 2, ytop), (x + w / 2, ytop), (x + w / 2 + w * 0.04, ytop + h), (x - w / 2 - w * 0.04, ytop + h)],
              fill=(196, 160, 112), outline=(30, 22, 18))
    d.rectangle((x - w / 2 - w * 0.04, ytop + h, x + w / 2 + w * 0.04, ytop + h * 1.6), fill=(150, 116, 76), outline=(30, 22, 18))
    for lx in (x - w * 0.46, x + w * 0.46):
        d.rectangle((lx - 8, ytop + h * 1.6, lx + 8, ytop + h * 1.6 + w * 0.36), fill=(40, 70, 140), outline=(20, 30, 60))
    d.line((x - w * 0.46, ytop + h * 1.6 + w * 0.3, x + w * 0.46, ytop + h * 1.6 + w * 0.3), fill=(40, 70, 140), width=12)
    if paper:
        d.polygon([(x - w * 0.16, ytop + h * 0.15), (x + w * 0.18, ytop + h * 0.1), (x + w * 0.2, ytop + h * 0.85), (x - w * 0.18, ytop + h * 0.9)],
                  fill=(246, 244, 236))
        d.line((x - w * 0.02, ytop + h * 0.12, x + w * 0.0, ytop + h * 0.88), fill=(40, 40, 46), width=3)
        d.line((x - w * 0.15, ytop + h * 0.5, x + w * 0.18, ytop + h * 0.47), fill=(40, 40, 46), width=3)
        d.line((x - w * 0.1, ytop + h * 0.55, x + w * 0.12, ytop + h * 0.4), fill=(250, 196, 30), width=7)
        d.line((x - w * 0.04, ytop + h * 0.2, x + w * 0.05, ytop + h * 0.8), fill=(240, 170, 40), width=7)


# ------------------------------------------------------------------ atores (rig) por quadro
def actor_frame(sh, a, t, seed):
    keys = [(cue(sh, k), p) for k, p in a["keys"]]
    pose = POSES[keys[0][1]] if isinstance(keys[0][1], str) else keys[0][1]
    for (tk, pk), nxt in zip(keys, keys[1:] + [None]):
        if t >= tk:
            pose = POSES[pk] if isinstance(pk, str) else pk
            if nxt is not None:
                tn, pn = nxt
                if t >= tn - 0.3:
                    u = ease((t - (tn - 0.3)) / 0.3)
                    pose = lerp_pose(pose, POSES[pn] if isinstance(pn, str) else pn, u)
    pose = dict(pose)
    x, y, h = a["x"], a["y"], a["h"]
    # respiração / micro movimento
    br = math.sin(2 * math.pi * 0.45 * t + seed)
    pose["tilt"] += br * 1.5
    pose["la"] = (pose["la"][0] - br * 2, pose["la"][1])
    pose["ra"] = (pose["ra"][0] + br * 2, pose["ra"][1])
    dy = 0.0
    walking = False
    if a.get("walk"):
        t0, t1, x0, x1 = a["walk"]
        if t < t1:
            u = min(max((t - t0) / (t1 - t0), 0), 1)
            x = x0 + (x1 - x0) * ease(u)
            if t0 <= t:
                walking = True
                ph = math.sin(2 * math.pi * 1.8 * t)
                pose["ll"] = (-22 * ph, 12 * max(0, ph))
                pose["rl"] = (22 * ph, 12 * max(0, -ph))
                pose["la"] = (18 * ph - 8, -10)
                pose["ra"] = (-18 * ph + 8, 10)
                dy = -abs(ph) * h * 0.015
            elif t < t0:
                x = x0
    if a.get("wave"):
        w = math.sin(2 * math.pi * 1.6 * t)
        pose["ra"] = (150 + 12 * w, 25 + 20 * w)
    if a.get("jump"):
        jt, jd = cue(sh, a["jump"][0]), a["jump"][1]
        if jt <= t < jt + 0.5:
            dy -= math.sin(math.pi * (t - jt) / 0.5) * h * jd
            x -= 0.03 * ease((t - jt) / 0.3)
        elif t >= jt + 0.5:
            x -= 0.03
    mood = a.get("mood", "calm")
    if a.get("mood_at") and t < cue(sh, a["mood_at"]):
        mood = "calm"
    if a.get("mood2") and t >= cue(sh, a["mood2"][0]):
        mood = a["mood2"][1]
    eyes = "closed" if ((t + seed * 0.41) % 3.3) < 0.11 else "open"
    mouth = False
    for t0, t1 in a.get("talk", []):
        if cue(sh, t0) <= t < cue(sh, t1):
            mouth = int(t * 9 + seed) % 2 == 0
    if a.get("talk_voice"):
        for w in sh["words"]:
            if w[3] == a["talk_voice"] and w[0] <= t < w[1]:
                mouth = int(t * 10) % 2 == 0
    if walking and mood == "smirk":
        mood = "calm"
    img, ax, ay = draw_actor(a["spec"], h, pose, mood, eyes, a.get("look", 0.0), mouth, a.get("prop"))
    return img, x * WW - ax, y * WH + dy - ay, (x * WW, y * WH - h * 1.05)


# ------------------------------------------------------------------ cenas especiais (desenho em tela)
def caption_groups(words):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= 4 or sum(len(c[2]) + 1 for c in cur) + len(w[2]) > 24 or w[0] - cur[-1][1] > 0.3
                    or cur[-1][2][-1:] in ".?!:," or w[3] != cur[-1][3]):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def caption_img(group, k):
    key = ("cap", tuple(w[2] for w in group), k, group[0][3])
    if key not in _cache:
        f = font("Bold", 64)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        parts = [w[2] for w in group]
        if group[0][3] == "J":
            parts[0] = "“" + parts[0]
            parts[-1] = parts[-1] + "”"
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
        base = (190, 225, 255) if group[0][3] == "J" else WHITE
        for i, p in enumerate(parts):
            dd.text((x, pad // 2), p, font=f, fill=YELLOW if i == k else base, stroke_width=2, stroke_fill=(20, 16, 14))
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
        im = bg_img("sala").convert("RGB").resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(14))
        _cache["title_bg"] = Image.fromarray((np.asarray(im, np.float32) * 0.3).astype(np.uint8)).convert("RGBA")
    fr = _cache["title_bg"].copy()
    k = ease(t / 0.45) * (1 - ease((t - dur + 0.4) / 0.4))
    # lápis em X girando devagar atrás do título
    p = pencil_img(560, (250, 196, 30))
    paste_center(fr, p, OW / 2, 1300, 0.8 * k, 1.0, 0)
    paste_center(fr, pencil_img(560, (240, 170, 40)), OW / 2, 1300, 0.8 * k, 1.0, 90 - t * 25)
    box = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bx0, by0, bx1, by1 = 110, 680, OW - 110, 1110
    gold = (214, 170, 80)
    bd.rectangle((bx0, by0, bx1, by1), outline=gold + (230,), width=4)
    bd.rectangle((bx0 + 14, by0 + 14, bx1 - 14, by1 - 14), outline=gold + (120,), width=2)
    for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        bd.polygon([(cx_, cy_ - 14), (cx_ + 14, cy_), (cx_, cy_ + 14), (cx_ - 14, cy_)], fill=gold + (255,))
    box.putalpha(box.getchannel("A").point(lambda v: int(v * k)))
    fr.alpha_composite(box)
    s = 1.0 + 0.06 * (1 - ease(t / 0.6))
    paste_center(fr, text_img("CHARLIE", font("ExtraBold", 120), (240, 214, 150), glow=(255, 180, 60)), OW / 2, 820, k, s)
    paste_center(fr, text_img("CHARLIE", font("Black", 150), (255, 60, 40), glow=(255, 40, 20)), OW / 2, 975, k, s)
    paste_center(fr, text_img("O DESAFIO QUE ASSUSTOU O BRASIL", font("Bold", 34), (230, 220, 200)), OW / 2, 1185, k * 0.9)
    fr.alpha_composite(vignette())
    return fr


def _ring_avatar(spec, r, seen=False):
    """avatar redondo com anel degradê (story) usando a cabeça do personagem"""
    key = ("avatar", spec, int(r), seen)
    if key not in _cache:
        from rig import head_part
        S = 2
        R = int(r * S)
        im = Image.new("RGBA", (R * 2 + 8, R * 2 + 8), (0, 0, 0, 0))
        c = R + 4
        if seen:
            ring = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(ring).ellipse((c - R, c - R, c + R, c + R), fill=(120, 120, 130, 255))
        else:
            g = np.zeros((im.size[1], im.size[0], 4), np.uint8)
            yy, xx = np.mgrid[0:im.size[1], 0:im.size[0]]
            u = np.clip((xx + (im.size[1] - yy)) / (im.size[0] + im.size[1]), 0, 1)
            cols = np.array([(254, 218, 117), (250, 126, 30), (214, 41, 118), (150, 47, 191), (79, 91, 213)], np.float32)
            idx = u * (len(cols) - 1)
            lo = np.floor(idx).astype(int).clip(0, len(cols) - 2)
            f = (idx - lo)[..., None]
            g[..., :3] = (cols[lo] * (1 - f) + cols[lo + 1] * f).astype(np.uint8)
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).ellipse((c - R, c - R, c + R, c + R), fill=255)
            g[..., 3] = np.asarray(m)
            ring = Image.fromarray(g, "RGBA")
        im.alpha_composite(ring)
        ImageDraw.Draw(im).ellipse((c - R * 0.9, c - R * 0.9, c + R * 0.9, c + R * 0.9), fill=(18, 18, 24, 255))
        ImageDraw.Draw(im).ellipse((c - R * 0.82, c - R * 0.82, c + R * 0.82, c + R * 0.82), fill=(60, 70, 90, 255))
        Hh = int(R * 0.82 / 0.2 / 2 * 1.25)
        h_img, hcx, hcy = head_part(spec, Hh, "calm", "open", 0.0, False)
        h_img = h_img.reduce(2)
        tmp = Image.new("RGBA", im.size, (0, 0, 0, 0))
        tmp.alpha_composite(h_img, (int(c - hcx / 2), int(c - hcy / 2 + R * 0.12)))
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).ellipse((c - R * 0.82, c - R * 0.82, c + R * 0.82, c + R * 0.82), fill=255)
        tmp.putalpha(Image.fromarray(np.minimum(np.asarray(tmp.getchannel("A")), np.asarray(mask))))
        im.alpha_composite(tmp)
        _cache[key] = im.reduce(S)
    return _cache[key]


def _heart(d, x, y, s, fill):
    d.ellipse((x - s, y - s * 0.6, x, y + s * 0.3), fill=fill)
    d.ellipse((x, y - s * 0.6, x + s, y + s * 0.3), fill=fill)
    d.polygon([(x - s * 0.95, y), (x + s * 0.95, y), (x, y + s * 1.05)], fill=fill)


def _post_image(w, t):
    """imagem do post: papel com lápis em X tremendo"""
    im = Image.new("RGBA", (w, w), (60, 46, 34, 255))
    paste_center(im, paper_img(int(w * 0.8), int(w * 0.8), True), w / 2, w / 2, 1.0, 1.0, 4)
    paste_center(im, pencil_img(int(w * 0.75), (250, 196, 30)), w / 2, w / 2, 1.0, 1.0, 0)
    paste_center(im, pencil_img(int(w * 0.75), (240, 170, 40)), w / 2, w / 2, 1.0, 1.0, 90 + math.sin(t * 2) * 6)
    return im


def _story_img(w, h, tl):
    """story aberto: Davi jogando Charlie Charlie (lápis gira pro SIM, ele grita)"""
    key = ("story_bg", w, h)
    if key not in _cache:
        b = bg_img("sala", 0.45).convert("RGB")
        b = b.crop((int(WW * 0.1), int(WH * 0.25), int(WW * 0.9), int(WH * 0.25 + WW * 0.8 * h / w))).resize((w, h), Image.LANCZOS)
        _cache[key] = b.convert("RGBA")
    im = _cache[key].copy()
    t_spin, t_scream = 1.3, 2.0
    pose = POSES["stand"] if tl < t_scream else POSES["hands_face"]
    if t_scream - 0.25 <= tl < t_scream:
        pose = lerp_pose(POSES["stand"], POSES["hands_face"], ease((tl - t_scream + 0.25) / 0.25))
    mood = "worried" if tl < t_spin + 0.3 else ("scared" if tl < t_scream else "terrified")
    eyes = "closed" if (tl % 2.7) < 0.1 else "open"
    act, ax, ay = draw_actor(DAVI, int(h * 0.98), pose, mood, eyes, 0.0, tl < 1.0 and int(tl * 9) % 2 == 0)
    shake = (math.sin(tl * 60) * 8) if tl >= t_scream else 0
    im.alpha_composite(act, (int(w / 2 - ax + shake), int(h * 1.12 - ay)))
    paste_center(im, paper_img(int(w * 0.62), int(w * 0.5), True), w / 2, h * 0.84, 1.0, 1.0, -3)
    paste_center(im, pencil_img(int(w * 0.5), (250, 196, 30)), w / 2, h * 0.84, 1.0, 1.0, 0)
    spin = 0.0 if tl < t_spin else 42 * ease((tl - t_spin) / 0.6)
    paste_center(im, pencil_img(int(w * 0.5), (240, 170, 40)), w / 2, h * 0.84, 1.0, 1.0, 90 + spin)
    d = ImageDraw.Draw(im)
    for k in range(3):
        x0 = 14 + k * (w - 28) / 3
        x1 = x0 + (w - 28) / 3 - 6
        d.rounded_rectangle((x0, 14, x1, 20), 3, fill=(255, 255, 255, 90))
        fill = 1.0 if k == 0 else (min(1, tl / 5.0) if k == 1 else 0)
        if fill > 0:
            d.rounded_rectangle((x0, 14, x0 + (x1 - x0) * fill, 20), 3, fill=(255, 255, 255, 255))
    im.alpha_composite(_ring_avatar(DAVI, 26, True), (14, 32))
    d.text((80, 58), "davi.oficial", font=font("Bold", 24), fill=WHITE, anchor="lm")
    d.text((240, 58), "2 h", font=font("SemiBold", 22), fill=(220, 220, 220), anchor="lm")
    if tl > 0.3:
        st = text_img("CHARLIE CHARLIE??", font("Black", 46), YELLOW)
        paste_center(im, st, w / 2, h * 0.2, min(1, (tl - 0.3) / 0.2), 1.0, 5)
    views = int(min(1, tl / 5.0) * 12_400_000)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, h - 80, w - 90, h - 26), 27, outline=(255, 255, 255, 200), width=2)
    d.text((34, h - 53), "Enviar mensagem", font=font("SemiBold", 22), fill=(240, 240, 240), anchor="lm")
    _heart(d, w - 52, h - 58, 18, (255, 255, 255))
    d.text((w / 2, h - 108), f"{views:,} visualizações".replace(",", "."), font=font("Bold", 24), fill=WHITE, anchor="mm")
    return im


def viral_overlay(fr, sh, t):
    """celular com rede social (estilo Instagram, sem a marca): feed com stories; a mão toca um story que abre
    em tela cheia mostrando o Davi jogando Charlie Charlie"""
    pw, ph = 580, 1090
    px, py = OW / 2 - pw / 2, 250 + math.sin(t * 1.3) * 5
    t_tap = cue(sh, "w:internet") + 0.25
    t_open = t_tap + 0.3
    lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((px - 16, py - 16, px + pw + 16, py + ph + 16), 78, fill=(12, 12, 16, 255), outline=(80, 80, 92), width=4)
    sx0, sy0, sw, shh = int(px + 10), int(py + 34), int(pw - 20), int(ph - 68)
    scr = Image.new("RGBA", (sw, shh), (10, 10, 14, 255))
    sd = ImageDraw.Draw(scr)
    scroll = min(t, t_tap) * 26
    sd.text((24, 44), "Para você", font=font("ExtraBold", 36), fill=WHITE, anchor="lm")
    _heart(sd, sw - 110, 40, 14, (255, 255, 255))
    sd.rounded_rectangle((sw - 64, 26, sw - 28, 58), 10, outline=WHITE, width=3)
    users = [("Seu story", JULIA, True), ("davi.oficial", DAVI, False), ("bia.s", BIA, False), ("lucas.m", LUCAS, False), ("julia", JULIA, False)]
    for i, (name, spec, seen) in enumerate(users):
        cx = 66 + i * 120
        av = _ring_avatar(spec, 50, seen)
        scr.alpha_composite(av, (int(cx - av.width / 2), int(150 - av.height / 2)))
        sd.text((cx, 222), name, font=font("SemiBold", 19), fill=(230, 230, 236), anchor="mm")
    y = 262 - scroll
    for pi, (user, spec, likes) in enumerate([("lucas.m", LUCAS, "12.384"), ("bia.s", BIA, "8.912")]):
        av = _ring_avatar(spec, 22, True)
        scr.alpha_composite(av, (16, int(y + 8)))
        sd.text((72, y + 32), user, font=font("Bold", 24), fill=WHITE, anchor="lm")
        sd.text((sw - 30, y + 32), "...", font=font("Bold", 26), fill=WHITE, anchor="rm")
        img = _post_image(sw, t + pi)
        scr.alpha_composite(img, (0, int(y + 64)))
        iy = y + 64 + sw + 34
        _heart(sd, 34, iy - 4, 16, (237, 73, 86) if pi == 0 else (255, 255, 255))
        sd.ellipse((70, iy - 18, 104, iy + 14), outline=WHITE, width=3)
        sd.polygon([(124, iy - 16), (156, iy - 2), (128, iy + 2)], outline=WHITE)
        sd.text((18, iy + 38), f"Curtido por {likes} pessoas", font=font("Bold", 22), fill=WHITE, anchor="lm")
        sd.text((18, iy + 72), "#CharlieCharlieChallenge kkkk MEDO", font=font("SemiBold", 22), fill=(220, 220, 228), anchor="lm")
        y = iy + 120
    if t >= t_tap:
        u = ease((t - t_tap) / 0.35)
        st = _story_img(sw, shh, max(0.0, t - t_open))
        if u < 1:
            cx0, cy0 = 66 + 120, 150
            w_ = int(100 + (sw - 100) * u)
            h_ = int(100 + (shh - 100) * u)
            st = st.resize((w_, h_), Image.BILINEAR)
            m = Image.new("L", st.size, 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, w_ - 1, h_ - 1), int(50 * (1 - u)), fill=255)
            st.putalpha(m)
            x = int(cx0 + (sw / 2 - cx0) * u - w_ / 2)
            yy = int(cy0 + (shh / 2 - cy0) * u - h_ / 2)
            scr.alpha_composite(st, (max(0, min(sw - w_, x)), max(0, min(shh - h_, yy))))
        else:
            scr.alpha_composite(st, (0, 0))
    m = Image.new("L", scr.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, sw - 1, shh - 1), 60, fill=255)
    scr.putalpha(m)
    lay.alpha_composite(scr, (sx0, sy0))
    ImageDraw.Draw(lay).rounded_rectangle((OW / 2 - 70, py + 4, OW / 2 + 70, py + 30), 13, fill=(0, 0, 0, 255))
    fr.alpha_composite(lay)


def pov_overlay(fr, t):
    d = ImageDraw.Draw(fr)
    if int(t * 2) % 2 == 0:
        d.ellipse((80, 230, 116, 266), fill=(235, 30, 30))
    d.text((132, 248), "REC", font=font("Bold", 38), fill=WHITE, anchor="lm")
    d.text((OW - 90, 248), f"00:{int(12 + t):02d}", font=font("SemiBold", 34), fill=WHITE, anchor="rm")
    for (x, y, sx, sy) in ((60, 200, 1, 1), (OW - 60, 200, -1, 1), (60, 1600, 1, -1), (OW - 60, 1600, -1, -1)):
        d.line((x, y, x + sx * 90, y), fill=WHITE, width=5)
        d.line((x, y, x, y + sy * 90), fill=WHITE, width=5)


def bilhete_overlay(fr, sh, t):
    u = ease(t / 0.6)
    w, h = 820, 1000
    key = "bilhete_paper"
    if key not in _cache:
        im = Image.new("RGBA", (w, h), (250, 248, 236, 255))
        d = ImageDraw.Draw(im)
        for y in range(150, h, 62):
            d.line((40, y, w - 40, y), fill=(170, 200, 230), width=2)
        _cache[key] = im
    im = _cache[key].copy()
    d = ImageDraw.Draw(im)
    lines = ["Senhores pais,", "", "Informamos que está", "PROIBIDA, dentro da escola,", "a brincadeira conhecida", "como \"Charlie Charlie\".", "", "A Direção"]
    full = "\n".join(lines)
    n = int(len(full) * min(1, max(0, (t - 0.6) / (sh["dur"] * 0.7))))
    shown = full[:n].split("\n")
    f = hand_font(52)
    for i, line in enumerate(shown):
        bold = "PROIBIDA" in line
        d.text((70, 95 + i * 62), line, font=hand_font(42, bold), fill=(30, 50, 140) if not bold else (190, 30, 30))
    sh_ = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh_).rectangle((40, 50, 40 + w, 50 + h), fill=(0, 0, 0, 140))
    sh_ = sh_.filter(ImageFilter.GaussianBlur(16))
    sh_.alpha_composite(im, (40, 40))
    paste_center(fr, sh_, OW / 2, 760 + (1 - u) * 1200, 1.0, 1.0, -3 + 3 * (1 - u))


def tv_overlay(world, sh, t):
    x0, y0, x1, y1 = 352, 384, 1036, 735     # tela da TV no cenário (coordenadas do mundo)
    w, h = x1 - x0, y1 - y0
    scr = bg_img("fachada").convert("RGB").resize((w, int(w * WH / WW)), Image.BILINEAR)
    scr = scr.crop((0, int(scr.height * 0.25), w, int(scr.height * 0.25) + h)).convert("RGBA")
    d = ImageDraw.Draw(scr)
    d.rectangle((0, 0, 190, 54), fill=(210, 20, 30))
    d.text((95, 27), "PLANTÃO", font=font("Black", 32), fill=WHITE, anchor="mm")
    if int(t * 2) % 2 == 0:
        d.ellipse((w - 120, 16, w - 98, 38), fill=(235, 30, 30))
    d.text((w - 90, 27), "AO VIVO", font=font("Bold", 22), fill=WHITE, anchor="lm")
    d.rectangle((0, h - 110, w, h - 40), fill=(250, 250, 250))
    d.rectangle((0, h - 110, 16, h - 40), fill=(210, 20, 30))
    d.text((30, h - 75), "ALUNOS PASSAM MAL APÓS 'BRINCADEIRA'", font=font("ExtraBold", 30), fill=(20, 20, 26), anchor="lm")
    d.rectangle((0, h - 40, w, h), fill=(20, 40, 110))
    tick = "ESCOLAS PROÍBEM \"CHARLIE CHARLIE\" • PAIS PREOCUPADOS • ESPECIALISTAS EXPLICAM • "
    off = int(t * 120) % int(d.textlength(tick, font=font("Bold", 22)))
    d.text((10 - off, h - 20), tick * 3, font=font("Bold", 22), fill=WHITE, anchor="lm")
    world.alpha_composite(scr, (x0, y0))
    paste_center(world, glow_sprite(520, (120, 160, 255)), (x0 + x1) / 2, (y0 + y1) / 2 + 200, 0.25 + 0.05 * math.sin(t * 9))


def cinema_overlay(world, sh, t):
    x0, y0, x1, y1 = 118, 276, 1176, 870
    w, h = x1 - x0, y1 - y0
    scr = Image.new("RGBA", (w, h), (12, 10, 12, 255))
    d = ImageDraw.Draw(scr)
    tA = cue(sh, "w:Forca-0.2")
    tC = cue(sh, "w:Charlie-0.3")
    if t >= tA:
        k = ease((t - tA) / 0.5)
        f = font("Black", 150)
        d.text((w / 2, h * 0.42), "A FORCA", font=f, fill=(int(220 * k), int(200 * k), int(180 * k)), anchor="mm")
        d.text((w / 2, h * 0.62), "2015", font=font("Bold", 50), fill=(int(160 * k),) * 3, anchor="mm")
    if t >= tC:
        k = ease((t - tC) / 0.4)
        d.rectangle((0, h * 0.74, w, h * 0.94), fill=(int(170 * k), 10, 16))
        d.text((w / 2, h * 0.84), "VILÃO: CHARLIE", font=font("Black", 70), fill=(255, 255, 255), anchor="mm")
    flick = 0.85 + 0.15 * math.sin(t * 40)
    scr.putalpha(int(255 * flick))
    world.alpha_composite(scr, (x0, y0))


def chalk_layer(kind, sh, t):
    """desenhos de giz na lousa, aparecendo aos poucos (coordenadas da tela)"""
    lay = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    C = (240, 240, 232, 235)
    fch = hand_font(72, True)

    def prog(t0, dur):
        return min(1, max(0, (t - t0) / dur))

    def line_p(x0, y0, x1, y1, p, w=8):
        if p > 0:
            d.line((x0, y0, x0 + (x1 - x0) * p, y0 + (y1 - y0) * p), fill=C, width=w)

    def text_p(x, y, s, p, f=fch, col=C):
        n = int(len(s) * p)
        if n:
            d.text((x, y), s[:n], font=f, fill=col, anchor="mm")
    if kind in ("rules1", "rules2"):
        t1 = cue(sh, "w:desenha-0.2") if kind == "rules1" else -10
        p = prog(t1, 0.8)
        # folha
        line_p(240, 520, 840, 520, p); line_p(840, 520, 840, 1260, p); line_p(840, 1260, 240, 1260, p); line_p(240, 1260, 240, 520, p)
        tc = cue(sh, "w:cruz-0.1") if kind == "rules1" else -10
        line_p(540, 560, 540, 1220, prog(tc, 0.5)); line_p(280, 890, 800, 890, prog(tc + 0.3, 0.5))
        ts = cue(sh, "w:sim-0.1") if kind == "rules1" else -10
        for i, (x, y, s) in enumerate(((390, 700, "SIM"), (690, 700, "NÃO"), (390, 1080, "NÃO"), (690, 1080, "SIM"))):
            text_p(x, y, s, prog(ts + i * 0.25, 0.3))
        if kind == "rules1":
            text_p(540, 380, "REGRAS", prog(0.1, 0.5), hand_font(90, True), (255, 230, 120, 240))
    if kind == "rules2":
        tl = cue(sh, "w:lápis")
        ang = 0.0
        tg = cue(sh, "w:girar-0.1")
        if t >= tg:
            ang = 35 * ease((t - tg) / 0.8)
        p1 = prog(tl, 0.5)
        line_p(330, 890, 750, 890, p1, 18)
        p2 = prog(tl + 0.6, 0.5)
        a = math.radians(90 - ang)
        cx, cy, L = 540, 890, 220
        if p2 > 0:
            d.line((cx - math.cos(a) * L * p2, cy - math.sin(a) * L * p2, cx + math.cos(a) * L * p2, cy + math.sin(a) * L * p2), fill=(255, 220, 120, 240), width=18)
        tch = cue(sh, "w:Charlie")
        text_p(540, 1330, "\"Charlie, Charlie?\"", prog(tch, 0.6), hand_font(64, True))
        if t >= tg:
            d.arc((cx - 300, cy - 300, cx + 300, cy + 300), 200, 200 + 70 * ease((t - tg) / 0.8), fill=(255, 220, 120, 240), width=8)
            text_p(540, 400, "GIROU = RESPOSTA", prog(tg + 0.5, 0.6), hand_font(72, True), (255, 220, 120, 240))
    if kind == "truth":
        text_p(540, 700, "DEMÔNIO", prog(0.2, 0.6), hand_font(110, True))
        text_p(540, 850, "MEXICANO?", prog(0.6, 0.6), hand_font(110, True))
        tn = cue(sh, "w:ninguém")
        p = prog(tn, 0.35)
        if p > 0:
            d.line((220, 600, 220 + 640 * p, 600 + 360 * p), fill=(255, 80, 70, 240), width=22)
        p = prog(tn + 0.35, 0.35)
        if p > 0:
            d.line((860, 600, 860 - 640 * p, 600 + 360 * p), fill=(255, 80, 70, 240), width=22)
        text_p(540, 1150, "nunca existiu", prog(tn + 0.9, 0.8), hand_font(80, True), (255, 230, 120, 240))
    if kind == "physics":
        text_p(540, 380, "FÍSICA", prog(0.1, 0.5), hand_font(100, True), (255, 230, 120, 240))
        line_p(300, 900, 780, 900, prog(0.4, 0.5), 18)
        wob = 0.0
        tr = cue(sh, "w:respiração")
        if t >= tr:
            wob = math.sin((t - tr) * 3.2) * 18 * min(1, (t - tr) / 1.0)
        a = math.radians(90 + wob)
        cx, cy, L = 540, 880, 230
        p2 = prog(0.9, 0.5)
        if p2 > 0:
            d.line((cx - math.cos(a) * L * p2, cy - math.sin(a) * L * p2, cx + math.cos(a) * L * p2, cy + math.sin(a) * L * p2), fill=(255, 220, 120, 240), width=18)
        d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=C) if p2 > 0 else None
        ti = cue(sh, "w:instável")
        text_p(540, 1180, "instável!", prog(ti, 0.5), hand_font(80, True))
        for i, (word, label, yy) in enumerate((("respiração", "sopro", 560), ("vento", "vento", 700), ("tremendo", "mesa tremendo", 1320))):
            tw = cue(sh, "w:" + word)
            if t >= tw:
                p = prog(tw, 0.5)
                for k in range(3):
                    xs = 120 + ((t - tw) * 260 + k * 90) % 300
                    yk = yy + k * 30
                    d.line([(xs + j * 12, yk + math.sin((xs + j * 12) / 22) * 10) for j in range(8)], fill=C, width=5)
                text_p(800 if i < 2 else 540, yy + 40 if i < 2 else yy + 90, label, p, hand_font(56, True))
    # textura de giz (falhas)
    a = np.asarray(lay.getchannel("A"), np.float32)
    if "chalknoise" not in _cache:
        _cache["chalknoise"] = (np.random.default_rng(3).random((OH, OW)) > 0.18).astype(np.float32)
    lay.putalpha(Image.fromarray((a * _cache["chalknoise"]).astype(np.uint8)))
    return lay


# ------------------------------------------------------------------ quadro
def render_frame(sh, f, groups):
    t = f / FPS
    dur = sh["dur"]
    if sh.get("title"):
        return title_frame(t, dur).convert("RGB")
    fx = sh.get("fx", {})
    world = bg_img(sh["bg"], sh.get("dark", 0.0)).copy()
    if sh.get("top"):
        draw_topdown(world, sh, t)
    if sh.get("tv"):
        tv_overlay(world, sh, t)
    if sh.get("cinema"):
        cinema_overlay(world, sh, t)
    if fx.get("window_flicker") and int(t * 7) % 5 != 0:
        paste_center(world, glow_sprite(160, (200, 230, 255)), 0.535 * WW, 0.35 * WH, 0.35)
    # sombra do Charlie atrás dos personagens (só no escuro)
    blackout = False
    if "blackout" in fx:
        b0, b1 = cue(sh, fx["blackout"][0]), cue(sh, fx["blackout"][1])
        if b0 <= t <= b1:
            ph = (t - b0)
            blackout = (int(ph * 12) % 3 != 0) if ph < 1.0 else (int(ph * 5) % 4 != 1)
    if sh.get("charlie") and blackout:
        c0 = cue(sh, sh["charlie"][0])
        if t >= c0:
            im, ax, ay = charlie_part(1150)
            world.alpha_composite(im, (int(0.5 * WW - ax), int(0.82 * WH - ay)))
    if sh.get("charlie_show"):
        cs = sh["charlie_show"]
        c0 = cue(sh, cs["t0"])
        if t >= c0:
            k = ease((t - c0) / 0.8)
            im, ax, ay = charlie_part(cs["h"])
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
            world.alpha_composite(im, (int(cs["x"] * WW - ax), int(cs["y"] * WH - ay)))
    tags = []
    actors = sh.get("actors", [])
    for i, a in enumerate(actors):
        im, x, y, head = actor_frame(sh, a, t, i * 3 + sh["i"])
        world.alpha_composite(im, (int(x), int(y)))
        tags.append(head)
    if sh.get("desk"):
        draw_desk(world, WW * 0.5, WH * 0.665, 520, sh.get("paper_on_desk"))
        if sh.get("solo_pencil"):
            d = ImageDraw.Draw(world)
            a = math.radians(t * 40)
            cx, cy = WW * 0.5, WH * 0.665 + 18
            d.line((cx - math.cos(a) * 90, cy - math.sin(a) * 18, cx + math.cos(a) * 90, cy + math.sin(a) * 18), fill=(240, 170, 40), width=9)
        if sh.get("charlie_eyes"):
            for sg in (-1, 1):
                paste_center(world, glow_sprite(60, (255, 245, 220)), WW * 0.5 + sg * 34, WH * 0.36, 0.6 + 0.3 * math.sin(t * 3))
    if fx.get("phone_glow"):
        gx, gy = fx["phone_glow"]
        paste_center(world, glow_sprite(420, (150, 200, 255)), gx * WW, gy * WH, 0.45)
    # câmera
    z0, z1, (cx0, cy0), (cx1, cy1) = sh["cam"]
    u = ease(t / dur)
    z = z0 + (z1 - z0) * u
    cx, cy = cx0 + (cx1 - cx0) * u, cy0 + (cy1 - cy0) * u
    jx = math.sin(t * 0.9) * 6 + math.sin(t * 1.7) * 3          # câmera "na mão" sutil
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
    if blackout:
        fr.alpha_composite(Image.new("RGBA", (OW, OH), (0, 0, 0, 175)))
    if sh.get("chalk"):
        fr.alpha_composite(chalk_layer(sh["chalk"], sh, t))
    if sh.get("viral"):
        fr.alpha_composite(Image.new("RGBA", (OW, OH), (0, 0, 0, 110)))
        viral_overlay(fr, sh, t)
    if sh.get("bilhete"):
        bilhete_overlay(fr, sh, t)
    fr.alpha_composite(vignette())
    if sh.get("pov"):
        pov_overlay(fr, t)
    # nomes
    for name, a, head in zip(sh.get("nametags", []), [a for a in actors if a["spec"] in (LUCAS, BIA, DAVI, JULIA)], tags):
        pass
    for name in sh.get("nametags", []):
        spec = {"lucas": LUCAS, "bia": BIA, "davi": DAVI, "júlia": JULIA}[name.lower()]
        idx = next((i for i, a in enumerate(actors) if a["spec"] == spec), None)
        if idx is None:
            continue
        try:
            ts_ = cue(sh, "w:" + name)
        except ValueError:
            continue
        if t >= ts_:
            k = ease((t - ts_) / 0.25)
            hx, hy = (tags[idx][0] - x0) * sc, (tags[idx][1] - y0) * sc
            paste_center(fr, text_img(name.upper(), font("ExtraBold", 44), YELLOW), hx, hy - 20, k, 0.8 + 0.2 * k)
    if sh.get("card"):
        k = ease((t - 0.2) / 0.4) * (1 - ease((t - dur + 0.3) / 0.3))
        paste_center(fr, text_img(sh["card"][0], font("ExtraBold", 80), YELLOW, glow=(255, 150, 20)), OW / 2, 560, k, 0.9 + 0.1 * k)
        paste_center(fr, text_img(sh["card"][1], font("Bold", 40), WHITE), OW / 2, 650, k)
    if sh.get("cta"):
        k = ease((t - 0.6) / 0.4)
        card = Image.new("RGBA", (980, 260), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((40, 20, 940, 140), 60, fill=(220, 30, 38, 255), outline=(255, 255, 255, 255), width=5)
        cd.text((490, 80), "SIGA " + HANDLE, font=font("ExtraBold", 44), fill=WHITE, anchor="mm")
        sub = text_img("E CONTA SUA HISTÓRIA", font("ExtraBold", 46), YELLOW)
        card.alpha_composite(sub, (int(490 - sub.width / 2), 150))
        paste_center(fr, card, OW / 2, 520, k, 0.85 + 0.15 * k)
    if sh.get("chapter"):
        k = ease((t - 0.15) / 0.35) * (1 - ease((t - 3.4) / 0.4))
        if k > 0:
            im = chapter_img(*sh["chapter"])
            paste_center(fr, im, 60 + im.width / 2, 250, k)
    wm = text_img(HANDLE, font("SemiBold", 26), WHITE)
    paste_center(fr, wm, OW - wm.width / 2 - 20, 150, 0.55)
    for gi, grp in enumerate(groups):
        g_end = groups[gi + 1][0][0] if gi + 1 < len(groups) else grp[-1][1] + 0.6
        if grp[0][0] - 0.05 <= t < g_end:
            ks = [j for j, w in enumerate(grp) if w[0] - 0.05 <= t]
            im = caption_img(grp, ks[-1] if ks else 0)
            pop = 1.0 + 0.08 * (1 - ease((t - grp[0][0]) / 0.12))
            paste_center(fr, im, OW / 2, CAP_Y, 1.0, pop * min(1.0, 1010 / im.width))
            break
    return fr.convert("RGB")


# ------------------------------------------------------------------ render
def shot_key(sh):
    clean = {k: v for k, v in sh.items() if k not in ("vo", "words", "start", "i")}
    src = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("ep2.py", "rig.py", "chars.py", "cast.py"))
    src = src.split("# === ÁUDIO ===")[0]
    return hashlib.md5((repr(clean) + src).encode()).hexdigest()[:8]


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
    n = int(0.6 * SR)
    x = noise(n, seed)
    x = lp(x, 0.2) - lp(x, 0.01)
    return x * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 / (np.abs(x).max() + 1e-9)


def s_boom():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    return np.tanh(np.sin(2 * np.pi * np.cumsum(30 + 50 * np.exp(-t * 6)) / SR) * np.exp(-t * 2.2) * 1.8).astype(np.float32)


def s_sting():
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    x = sum(np.sign(np.sin(2 * np.pi * f * t)) * 0.2 for f in (466.2, 493.9, 523.3, 987.8)).astype(np.float32)
    return lp(x, 0.25) * env_ad(n, 0.01, 0.5)


def s_creak():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 3 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sin(2 * np.pi * 37 * t))
    return (lp(x.astype(np.float32), 0.3) * env_ad(n, 0.05, 0.4)).astype(np.float32)


def s_heartbeat(dur):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    beat = (np.sin(2 * np.pi * 52 * np.arange(int(0.18 * SR)) / SR) * env_ad(int(0.18 * SR), 0.005, 0.05)).astype(np.float32)
    for s in np.arange(0, dur, 0.85):
        for off, g in ((0, 1.0), (0.22, 0.7)):
            i = int((s + off) * SR)
            e = min(n, i + len(beat))
            out[i:e] += beat[: e - i] * g
    return np.tanh(out * 2.5)


def s_bell():
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * 1050 * t)) * (np.sin(2 * np.pi * 22 * t) > 0) * 0.3
    return (lp(x.astype(np.float32), 0.4) * np.minimum(1, (2.6 - t) / 0.3)).astype(np.float32)


def s_chalk(seed=4):
    n = int(0.7 * SR)
    x = noise(n, seed)
    x = x - lp(x, 0.08)
    am = (np.sin(2 * np.pi * 9 * np.arange(n) / SR) > -0.2).astype(np.float32)
    return x * am * env_ad(n, 0.02, 0.4) * 0.5


def s_pings(dur):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    ping = (np.sin(2 * np.pi * 1320 * np.arange(int(0.25 * SR)) / SR) * env_ad(int(0.25 * SR), 0.003, 0.06)).astype(np.float32)
    for tt in (0.6, 1.6, 2.7, 3.8, 4.9):
        i = int(tt * SR)
        if i < n:
            out[i:i + len(ping)] += ping[: n - i]
    return out


def s_tap():
    n = int(0.12 * SR)
    return (np.sin(2 * np.pi * 2200 * np.arange(n) / SR) * env_ad(n, 0.001, 0.02)).astype(np.float32)


def s_gasp(seed=7):
    n = int(0.6 * SR)
    x = noise(n, seed)
    x = lp(x, 0.3) - lp(x, 0.03)
    return x * env_ad(n, 0.08, 0.2) * 1.5


def s_chair():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * np.cumsum(260 - 120 * t) / SR)) * env_ad(n, 0.01, 0.2)
    return lp(x.astype(np.float32), 0.35)


def s_buzz(dur=2.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sign(np.sin(2 * np.pi * 120 * t)) * 0.4 + noise(n, 2) * 0.2 * (np.random.default_rng(5).random(n) > 0.995))
    return lp(x.astype(np.float32), 0.5) * 0.6


def s_wind(dur):
    n = int(dur * SR)
    return lp(noise(n, 11), 0.004) * 10 * np.minimum(1, np.arange(n) / SR / 1.0)


def s_news():
    n = int(1.8 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for k, f in enumerate((880, 1174.7, 1568)):
        seg = (t >= k * 0.18) & (t < k * 0.18 + 0.5)
        x += (np.sin(2 * np.pi * f * t) * seg * np.exp(-(t - k * 0.18) * 4)).astype(np.float32) * 0.4
    return x


def s_whisper_pad(dur):
    n = int(dur * SR)
    x = noise(n, 21)
    return (lp(x, 0.2) - lp(x, 0.05)) * 0.35 * np.sin(np.pi * np.arange(n) / n)


def music(total):
    n = int(total * SR) + SR
    t = np.arange(n) / SR
    m = np.zeros(n, np.float32)
    for f, g, lf in ((49, 0.33, 0.05), (73.4, 0.2, 0.07), (98, 0.14, 0.03), (116.5, 0.1, 0.09), (155.6, 0.05, 0.11)):
        m += (np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * 0.2 * t) * 0.5) * g * (0.6 + 0.4 * np.sin(2 * np.pi * lf * t))).astype(np.float32)
    # caixinha de música desafinada (tema do Charlie)
    notes = [659.3, 622.3, 587.3, 523.3, 587.3, 493.9]
    box_n = int(0.6 * SR)
    bt = np.arange(box_n) / SR
    for k, s in enumerate(np.arange(1.0, total, 0.75)):
        f = notes[k % len(notes)] * (1 + 0.006 * math.sin(k))
        tone = (np.sin(2 * np.pi * f * bt) + 0.3 * np.sin(2 * np.pi * f * 2.01 * bt)) * np.exp(-bt * 5)
        i = int(s * SR)
        e = min(n, i + box_n)
        m[i:e] += tone[: e - i].astype(np.float32) * 0.07
    fade = np.minimum(t / 2, 1) * np.minimum(np.maximum(total - t, 0) / 2.5, 1)
    return (m * fade * 0.35).astype(np.float32)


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


GAIN = dict(whoosh=0.28, boom=0.38, sting=0.16, creak=0.35, heartbeat=0.3, bell=0.18, chalk=0.3, pings=0.25, gasp=0.3,
            chair=0.25, tap=0.3, buzz=0.22, wind=0.2, news=0.25, whisper_pad=0.25, chapter=0.22)


def build_audio(total):
    n = int(total * SR) + SR
    narr = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)

    def put(arr, sig, t, g):
        i = int(t * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        e = min(len(arr), i + len(sig))
        if e > i:
            arr[i:e] += sig[: e - i] * g
    for sh in SHOTS:
        for off, vk, data in sh["vo"]:
            put(narr, data, sh["start"] + off, 1.0)
        for s in sh.get("sfx", []):
            name, _, at = s.partition("@")
            t0 = sh["start"] + ((float(at) if re.fullmatch(r"[\d.]+", at) else cue(sh, at)) if at else 0.0)
            sig = {"whoosh": lambda: s_whoosh(sh["i"] % 4), "boom": s_boom, "sting": s_sting, "creak": s_creak,
                   "heartbeat": lambda: s_heartbeat(sh["dur"]), "bell": s_bell, "chalk": lambda: s_chalk(int(t0 * 10)),
                   "pings": lambda: s_pings(sh["dur"]), "gasp": s_gasp, "chair": s_chair, "buzz": lambda: s_buzz(2.0),
                   "wind": lambda: s_wind(sh["dur"]), "news": s_news, "tap": s_tap, "whisper_pad": lambda: s_whisper_pad(sh["dur"])}[name]()
            put(fx, sig, t0 - (0.25 if name == "whoosh" else 0.0) + (0.1 if sh.get("title") else 0.0), GAIN[name])
        if sh.get("chapter"):
            put(fx, s_whoosh(sh["i"] + 1), sh["start"] - 0.2, GAIN["chapter"])
    fx = np.nan_to_num(fx)
    env = envelope(narr)
    talk = np.clip(env / (env.max() * 0.08 + 1e-9), 0, 1)
    fx *= (1 - talk * (1 - 10 ** (-14 / 20))).astype(np.float32)
    win = SR // 10
    k = len(narr) // win
    rms_n = np.sqrt(np.mean(narr[: k * win].reshape(k, win) ** 2, axis=1))
    speech = np.median(rms_n[rms_n > rms_n.max() * 0.1])
    cap = speech * 10 ** (-6 / 20)
    rms_f = np.sqrt(np.mean(fx[: k * win].reshape(k, win) ** 2, axis=1)) + 1e-9
    g = np.minimum(1.0, cap / rms_f)
    g = np.minimum.reduce([g, np.roll(g, 1), np.roll(g, -1), np.roll(g, 2), np.roll(g, -2)])
    gs = np.repeat(g, win)
    gs = np.concatenate([gs, np.full(len(fx) - len(gs), gs[-1])])
    fx *= envelope(gs.astype(np.float32), 0.05, 0.05).astype(np.float32)
    mus = music(total)[:n]
    mus = np.pad(mus, (0, max(0, n - len(mus))))
    mus *= (1 - talk * (1 - 10 ** (-8 / 20))).astype(np.float32)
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
    print(f"duração: {total:.1f}s ({len(SHOTS)} cenas)")
    for sh in SHOTS:
        txt = " / ".join(t for _, t in sh.get("segs", [])) or "[TÍTULO]"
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
            fracs = (0.15, 0.5, 0.85) if only is not None else (0.6,)
            for fr_ in fracs:
                render_frame(sh, min(sh["nframes"] - 1, int(sh["nframes"] * fr_)), g).save(
                    os.path.join(BUILD, "frames", f"s{sh['i']:02d}_{int(fr_*100)}.jpg"), quality=85)
        print("quadros em build/frames")
        return
    jobs = [(sh, os.path.join(BUILD, f"shot_{sh['i']:02d}_{shot_key(sh)}.mp4")) for sh in SHOTS]
    todo = [j for j in jobs if not os.path.exists(j[1])]
    print(f"renderizando {len(todo)} cenas ({len(jobs) - len(todo)} em cache)...", flush=True)
    with ProcessPoolExecutor(4) as ex:
        for k, _ in enumerate(ex.map(render_shot, todo), 1):
            print(f"  cena {k}/{len(todo)} ok", flush=True)
    open(os.path.join(BUILD, "parts.txt"), "w").write("".join(f"file '{os.path.basename(p)}'\n" for _, p in jobs))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "parts.txt", "-c", "copy", "video.mp4"], cwd=BUILD, check=True)
    print("áudio...", flush=True)
    build_audio(total)
    tmp = OUT[:-4] + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "video.mp4", "-i", "narr.wav", "-i", "music.wav", "-i", "sfx.wav",
                    "-filter_complex", "[2:a]volume=0.8[m];[1:a][m][3:a]amix=inputs=3:duration=first:normalize=0,"
                    "aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
                    "-movflags", "+faststart", tmp], cwd=BUILD, check=True, creationflags=LOWPRIO)
    os.replace(tmp, OUT)
    print("pronto:", OUT)


if __name__ == "__main__":
    main()
