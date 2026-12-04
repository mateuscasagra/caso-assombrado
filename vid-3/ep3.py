# -*- coding: utf-8 -*-
"""Caso Assombrado — Ep. 3: "O ASSOBIADOR" (r/nosleep, u/Grand_Theft_Motto). PILOTO de ~40 s.
Short vertical 1080x1920 30fps, animação em código (rig.py), cenários em código (bgs.py), ritmo ACELERADO.

Uso: python ep3.py [--plan | --frames | --shot N]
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

import bgs
from cast import EU, H_MAE, H_PAI, HOLDEN, MAE, NOLA, PAI, VIZ1, VIZ2, VIZ3
from rig import POSES, draw_actor, lerp_pose

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
BG = os.path.join(HERE, "bg")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
WINF = "C:/Windows/Fonts/"
OUT = os.path.join(HERE, "caso_assombrado_o_assobiador.mp4")
os.makedirs(BUILD, exist_ok=True)

OW, OH, FPS = 1080, 1920, 30
WW, WH = 1296, 2304
SR = 48000
LEAD, TAIL, GAPSEG = 0.04, 0.1, 0.08          # ritmo acelerado
# narradora = a menina (1ª pessoa); pai = voz grave
VOICES = {"N": ("pt-BR-FranciscaNeural", "+8%", "+4Hz"), "P": ("pt-BR-AntonioNeural", "-4%", "-12Hz"),
          "H": ("pt-BR-AntonioNeural", "+10%", "+30Hz"), "M": ("pt-BR-FranciscaNeural", "+10%", "-10Hz"),
          "X": ("pt-BR-FranciscaNeural", "-4%", "-16Hz")}
YELLOW, WHITE, RED = (255, 204, 32), (255, 255, 255), (235, 40, 40)
HANDLE = "@CasoAssombrados"
CAP_Y = 1480
LOWPRIO = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{name}.ttf"), int(size))


def sym_font(size):
    return ImageFont.truetype(WINF + "seguisym.ttf", int(size))


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ACT(spec, x, y, h, keys, **kw):
    return dict(spec=spec, x=x, y=y, h=h, keys=keys, **kw)


GROUND = 0.772
SIT_Y = (bgs.SOFA_SEAT_Y + 0.255 * 700) / WH      # pés da mãe sentada (h=700)


def HUDDLE(**kw):
    """todos amontoados na sala durante as batidas; pais com tacos"""
    base = [dict(spec=EU, x=0.16, y=GROUND, h=600, keys=[(0, "hug")], look=0.4, mood="scared"),
            dict(spec=NOLA, x=0.29, y=GROUND + 0.01, h=470, keys=[(0, "hands_face")], look=0.4, mood="terrified"),
            dict(spec=HOLDEN, x=0.43, y=GROUND, h=590, keys=[(0, "flinch")], look=0.3, mood="terrified", drained=True),
            dict(spec=PAI, x=0.63, y=GROUND - 0.005, h=780, keys=[(0, "bat")], prop="bat", look=-0.5, mood="determined"),
            dict(spec=MAE, x=0.84, y=GROUND - 0.005, h=700, keys=[(0, "bat")], prop="bat", look=-0.5, mood="scared")]
    for a, k in zip(base, ("eu", "nola", "holden", "pai", "mae")):
        a.update(kw.get(k, {}))
    return base


def FAMILY(**kw):
    base = [dict(spec=EU, x=0.2, y=GROUND, h=600, keys=[(0, "stand")], look=0.5),
            dict(spec=NOLA, x=0.36, y=GROUND + 0.01, h=470, keys=[(0, "stand")], look=0.5),
            dict(spec=PAI, x=0.6, y=GROUND - 0.005, h=780, keys=[(0, "stand")], look=-0.3, mood="determined"),
            dict(spec=MAE, x=0.82, y=GROUND - 0.005, h=700, keys=[(0, "stand")], look=-0.4, mood="worried")]
    for a, k in zip(base, ("eu", "nola", "pai", "mae")):
        a.update(kw.get(k, {}))
    return base


# ------------------------------------------------------------------ roteiro (PILOTO: começo da história)
SHOTS = [
    dict(bg="rua", segs=[("N", "Toda noite, às três e três da manhã, alguma coisa passa assobiando pela minha rua.")],
         cam=(1.12, 1.32, (0.5, 0.43), (0.5, 0.42)), clock_card="w:três", punch=["w:assobiando"],
         notes=dict(t0="w:assobiando-0.2", path=[(0.4, 0.43, 0.35), (0.5, 0.45, 0.6), (0.66, 0.49, 0.9)], life=2.2, every=0.32, alpha=0.75),
         sfx=["wind", "crickets", "whistle_far@w:assobiando-0.3"]),
    dict(title=True, dur=1.9, sfx=["boom", "whistle_title@0.15"]),
    dict(bg="rua", segs=[("N", "O som começa fraco, lá perto da casa dos Carson... passa pela nossa casa... e some no beco sem saída.")],
         cam=(1.9, 1.0, (0.5, 0.43), (0.5, 0.5)), tag=("CASA DOS CARSON", (0.5, 0.405), "w:Carson-0.3"),
         notes=dict(t0=0.2, path=[(0.5, 0.425, 0.25), (0.53, 0.47, 0.6), (0.7, 0.58, 1.4), (1.05, 0.7, 2.4)], life=3.4, every=0.3, alpha=0.9),
         sfx=["crickets", "whistle_pass@0.1"]),
    dict(bg="sala", segs=[("N", "Lá em casa, só existe uma regra.")], cam=(1.2, 1.26, (0.5, 0.8), (0.5, 0.8)), dark=0.25,
         wallclock=True, tags=[("EU", 0, 0.05), ("NOLA", 1, 0.25), ("PAI", 2, 0.45), ("MÃE", 3, 0.65)], punch=["w:regra"],
         actors=FAMILY(pai=dict(keys=[(0, "stand"), ("w:regra-0.2", "rule")])), sfx=["tick"]),
    dict(bg="sala", segs=[("P", "Nunca. Tente. Olhar.")], cam=(1.75, 1.95, (0.6, 0.5), (0.6, 0.48)), dark=0.45, nocap=True,
         slam=[("NUNCA", "w:Nunca", WHITE), ("TENTE", "w:Tente", WHITE), ("OLHAR", "w:Olhar", RED)],
         fx=dict(shake=("w:Olhar", "end")), punch=["w:Nunca", "w:Tente", "w:Olhar"],
         actors=FAMILY(pai=dict(keys=[(0, "rule")], talk_voice="P", mood="determined", look=0.0)),
         sfx=["hit@w:Nunca", "hit@w:Tente", "boom@w:Olhar"]),
    dict(bg="janela", segs=[("N", "Toda janela tem uma persiana de lona grossa. E toda noite, meu pai tranca cada uma com cadeado.")],
         cam=(1.0, 1.75, (0.5, 0.5), (0.29, 0.8)), locks=dict(close=["w:tranca", "w:cadeado"]),
         sfx=["click@w:tranca+0.25", "click@w:cadeado+0.25"]),
    dict(bg="sala", segs=[("N", "E leva a chave pro quarto.")], cam=(1.2, 1.26, (0.48, 0.8), (0.44, 0.8)), dark=0.3, wallclock=True,
         actors=[ACT(EU, 0.2, GROUND, 600, [(0, "stand")], look=0.6, mood="worried"),
                 ACT(NOLA, 0.34, GROUND + 0.01, 470, [(0, "hold_hand")], look=0.6, mood="worried"),
                 ACT(PAI, 0.75, GROUND - 0.005, 780, [(0, "key")], prop="key", walk=(0.1, 1.5, 0.75, -0.2), look=-0.8, mood="calm")],
         sfx=["jingle@0.15", "steps@0.25"]),
    dict(bg="sala", segs=[("N", "Às vezes, eu espiava pela fresta da porta... e via minha mãe, sozinha no sofá vermelho. No escuro. Só ouvindo.")],
         cam=(1.2, 1.5, (0.5, 0.8), (0.5, 0.66)), dark=0.5, wallclock=True, crack=True,
         actors=[ACT(MAE, 0.5, SIT_Y, 700, [(0, "sit")], look=0.0, mood="worried", eyes_slow=True)], cushion=True,
         sfx=["creak@0.0", "tick", "heartbeat@w:escuro"]),
    dict(bg="janela", segs=[("N", "E a melodia... é sempre a mesma."), ("PAUSE", 3.0), ("N", "Alegre. Alegre demais.")],
         cam=(1.05, 1.35, (0.5, 0.5), (0.5, 0.47)), dark=0.15, shadow=True, punch=["w:demais"],
         notes=dict(t0="pause+0.05", path=[(0.08, 0.42, 0.9), (0.5, 0.4, 1.0), (0.95, 0.43, 0.9)], life=2.9, every=0.38, alpha=0.4),
         sfx=["whistle_near@pause", "sting@w:demais"]),
    # ---- capítulo 1: a sorte
    dict(bg="rua", chapter=("CAPÍTULO UM", "A SORTE"), segs=[("N", "Mas a nossa rua tem outra coisa estranha. Aqui, todo mundo tem sorte. Muita sorte.")],
         cam=(1.0, 1.22, (0.5, 0.45), (0.5, 0.43)), luck="w:todo", punch=["w:Muita"], sfx=["crickets", "chime@w:sorte", "chime@w:Muita"]),
    dict(bg="hospital", segs=[("N", "Minha irmã, a Nola, nasceu muito doente. Uma máquina respirava por ela.")],
         cam=(1.12, 1.4, (0.52, 0.54), (0.56, 0.52)), monitor=True, punch=["w:máquina"], sfx=["beeps", "vent"]),
    dict(bg="sala", segs=[("N", "A gente se mudou pra cá... e ela simplesmente melhorou. Nenhum médico soube explicar.")],
         cam=(1.2, 1.28, (0.5, 0.8), (0.5, 0.8)), dark=0.1, wallclock=True, sparkle=(0.36, 0.66, "w:melhorou"),
         actors=FAMILY(nola=dict(keys=[(0, "stand"), ("w:melhorou", "hands_up")], jump=("w:melhorou", 0.12), mood="talk"),
                       eu=dict(mood="calm"), pai=dict(mood="calm"), mae=dict(mood="calm")), sfx=["chime@w:melhorou"]),
    dict(bg="sala", segs=[("N", "No primeiro dia, o Comitê de Boas-Vindas trouxe uma torta... e uma pasta cheia de recortes de jornal.")],
         cam=(1.1, 1.16, (0.5, 0.8), (0.5, 0.8)), dark=0.15, wallclock=True, clippings=dict(t0="w:recortes-0.1"),
         actors=[ACT(VIZ1, 0.13, GROUND, 600, [(0, "stand"), ("w:torta", "reach")], look=0.6, mood="calm"),
                 ACT(VIZ2, 0.29, GROUND, 720, [(0, "stand"), ("w:pasta", "key")], look=0.6, mood="determined"),
                 ACT(VIZ3, 0.44, GROUND, 660, [(0, "stand")], look=0.6, mood="worried"),
                 ACT(PAI, 0.68, GROUND - 0.005, 780, [(0, "stand")], look=-0.6, mood="calm"),
                 ACT(MAE, 0.86, GROUND - 0.005, 700, [(0, "cross")], look=-0.6, mood="smirk")],
         tags=[("COMITÊ", 1, 0.25)], sfx=["knock3@0.0"]),
    dict(bg="sala", segs=[("N", "Quem procura o assobiador perde a sorte. Alguns morrem. Os outros... perdem a luz.")],
         cam=(1.3, 1.6, (0.5, 0.62), (0.5, 0.6)), dark=0.6, clippings=dict(t0=-3.0), punch=["w:morrem", "w:luz"],
         sfx=["heartbeat", "hit@w:morrem", "sting@w:luz"]),
    # ---- capítulo 2: a festa do pijama
    dict(bg="quarto", chapter=("CAPÍTULO DOIS", "A FESTA DO PIJAMA"),
         segs=[("N", "Anos depois, uma família nova se mudou pra frente de casa. E o filho deles, o Holden, veio dormir aqui.")],
         cam=(1.2, 1.26, (0.5, 0.8), (0.5, 0.8)), tv=True, tags=[("HOLDEN", 2, "w:Holden")],
         actors=[ACT(EU, 0.17, GROUND, 600, [(0, "stand")], look=0.6, mood="calm"),
                 ACT(NOLA, 0.32, GROUND + 0.01, 470, [(0, "stand")], look=0.6, mood="calm"),
                 ACT(HOLDEN, 0.64, GROUND, 590, [(0, "stand"), ("w:dormir", "wave")], walk=("w:Holden-0.7", "w:Holden+0.4", 1.25, 0.64),
                     look=-0.5, mood="smirk")],
         sfx=["steps@w:Holden-0.7"]),
    dict(bg="quarto", segs=[("H", "Vocês já tentaram olhar? Tá quase na hora."), ("N", "Eram quase três da manhã.")],
         cam=(1.45, 1.55, (0.52, 0.64), (0.56, 0.62)), tv=True, clock_card="w:três", clock_text="2:59",
         actors=[ACT(EU, 0.17, GROUND, 600, [(0, "stand")], look=0.6, mood="worried"),
                 ACT(NOLA, 0.32, GROUND + 0.01, 470, [(0, "stand")], look=0.6, mood="worried"),
                 ACT(HOLDEN, 0.64, GROUND, 590, [(0, "chin")], look=-0.5, mood="smirk", talk_voice="H")]),
    dict(bg="quarto", segs=[("H", "Seu pai não esconde a chave. Tava no chaveiro dele... e eu peguei.")],
         cam=(1.6, 1.85, (0.55, 0.62), (0.62, 0.6)), tv=True, punch=["w:peguei"],
         actors=[ACT(NOLA, 0.32, GROUND + 0.01, 470, [(0, "stand")], look=0.6, mood="scared"),
                 ACT(HOLDEN, 0.64, GROUND, 590, [(0, "stand"), ("w:peguei-0.25", "key")], prop="key", prop_from="w:peguei-0.25",
                     look=-0.5, mood="smirk", talk_voice="H")],
         sfx=["jingle@w:peguei"]),
    dict(bg="quarto", segs=[("N", "Eu corri pro quarto dos meus pais pra conferir. E lá dentro, eu ouvi o assobio. Alto. Eles ouviam aquilo todas as noites.")],
         cam=(1.0, 1.35, (0.5, 0.5), (0.5, 0.45)), dark=0.78, crack=True, punch=["w:Alto"],
         notes=dict(t0="w:assobio-0.2", path=[(-0.05, 0.3, 1.3), (0.5, 0.36, 1.7), (1.05, 0.3, 1.3)], life=2.6, every=0.25, alpha=0.85),
         sfx=["steps@0.0", "creak@0.5", "whistle_loop@w:assobio-0.3~end"]),
    dict(bg="sala", segs=[("N", "Quando eu voltei, o Holden tava destrancando a janela. E a Nola, do lado dele.")],
         cam=(1.3, 1.45, (0.6, 0.66), (0.62, 0.62)), dark=0.4,
         actors=[ACT(NOLA, 0.47, GROUND + 0.01, 470, [(0, "stand")], look=0.8, mood="worried"),
                 ACT(HOLDEN, 0.66, 0.697, 590, [(0, "reach_up")], prop="key", jiggle=True, look=0.6, mood="smirk")],
         sfx=["click@w:destrancando+0.3", "whistle_loop@0~end"]),
    dict(bg="sala", segs=[("N", "Eu nunca fui rápida. Mas naquela noite, eu abracei a Nola, virei ela de costas... e fechei os olhos.")],
         cam=(1.2, 1.45, (0.55, 0.8), (0.6, 0.72)), dark=0.45,
         actors=[ACT(EU, 0.12, GROUND, 600, [(0, "run"), ("w:abracei", "hug")], walk=(0.3, "w:abracei", 0.1, 0.41), look=0.8, mood="terrified",
                     eyes_at="w:fechei"),
                 ACT(NOLA, 0.47, GROUND + 0.01, 470, [(0, "stand")], look=-0.6, mood="scared"),
                 ACT(HOLDEN, 0.66, 0.697, 590, [(0, "reach_up")], prop="key", jiggle=True, look=0.6, mood="smirk")],
         sfx=["whistle_loop@0~end", "heartbeat@w:Mas"]),
    dict(bg="janela", segs=[("N", "A persiana subiu.")], cam=(1.0, 1.15, (0.5, 0.5), (0.5, 0.5)), dark=0.2, blind_up="w:subiu-0.25",
         fx=dict(shake=("w:subiu", "end")), sfx=["whistle_loop@0~end", "rattle@w:subiu-0.25", "boom@w:subiu+0.15"]),
    dict(bg="janela", segs=[("N", "E o assobio... parou.")], cam=(1.15, 1.1, (0.5, 0.5), (0.5, 0.5)), dark=0.82, blind_open=True,
         music_off=True, sfx=["whistle_loop@0~w:parou"]),
    dict(bg="janela", segs=[("N", "De olhos fechados, eu achei o vidro. Gelado. E do outro lado... alguma coisa zumbia.")],
         cam=(1.0, 1.25, (0.5, 0.52), (0.5, 0.5)), dark=0.6, blind_down=True, music_off=True, sfx=["hum@w:zumbia-0.5", "rattle@end-0.9"]),
    dict(bg="sala", segs=[("N", "Eu puxei a persiana e abri os olhos. O Holden virou pra mim... e gritou.")],
         cam=(1.5, 1.8, (0.75, 0.6), (0.78, 0.56)), dark=0.35, fx=dict(shake=("w:gritou", "end")), punch=["w:gritou"],
         actors=[ACT(HOLDEN, 0.8, GROUND, 590, [(0, "stand"), ("w:gritou", "hands_face")], look=-0.4, mood="terrified", drained=True)],
         sfx=["rattle@0.05", "scream@w:gritou"]),
    dict(bg="sala", segs=[("P", "O que aconteceu?!", "+12%", "-6Hz"), ("PAUSE", 0.35), ("N", "Ele olhou."), ("PAUSE", 0.9),
                          ("P", "Ah...", "-25%", "-14Hz"), ("PAUSE", 0.35), ("P", "É só o Holden...", "-16%", "-16Hz")],
         cam=(1.3, 1.45, (0.5, 0.62), (0.52, 0.6)), dark=0.25, wallclock=True,
         actors=[ACT(EU, 0.18, GROUND, 600, [(0, "hug")], look=0.6, mood="scared", talk_voice="N"),
                 ACT(NOLA, 0.3, GROUND + 0.01, 470, [(0, "hands_face")], look=0.6, mood="scared"),
                 ACT(PAI, 0.55, GROUND - 0.005, 780, [(0, "hands_up"), ("w:Ah-0.1", "stand")], look=-0.5, mood="terrified",
                     mood2=("w:Ah-0.1", "sad"), talk_voice="P"),
                 ACT(HOLDEN, 0.8, GROUND, 590, [(0, "hands_face")], look=-0.5, mood="terrified", drained=True)]),
    # ---- capítulo 3: a batida
    dict(bg="porta", chapter=("CAPÍTULO TRÊS", "A BATIDA"), segs=[("N", "Aí... alguém bateu na porta.")],
         cam=(1.1, 1.28, (0.5, 0.5), (0.5, 0.5)), dark=0.2, fx=dict(shake=("w:porta", "w:porta+0.8")),
         door=dict(knocks=["w:porta", "w:porta+0.28", "w:porta+0.56"], amp=14, word="TUM"), sfx=["knock3@w:porta"]),
    dict(bg="sala", segs=[("M", "Liga pra polícia!"), ("N", "A batida parou. E lá fora, uma voz igualzinha à da minha mãe respondeu:")],
         cam=(1.45, 1.6, (0.75, 0.62), (0.72, 0.6)), dark=0.35, actors=HUDDLE(mae=dict(talk_voice="M"))),
    dict(bg="porta", segs=[("PAUSE", 1.0), ("X", "Aqui é a polícia! Abram a porta!")], cam=(1.15, 1.5, (0.5, 0.52), (0.5, 0.55)),
         dark=0.35, red_pulse=True, music_off=True, feet=True,
         door=dict(knocks=[0.15, 0.4, 0.65], amp=4, word="toc"), sfx=["doortap@0.15", "doortap@0.4", "doortap@0.65", "heartbeat@pause+0.9"]),
    dict(bg="sala", segs=[("N", "Depois, as batidas vieram de todo lado. Portas, janelas, paredes. Como se a casa fosse um tambor.")],
         cam=(1.15, 1.3, (0.5, 0.8), (0.5, 0.76)), dark=0.4, wallclock=True, tums=dict(t0="w:batidas-0.2", n=40, every=0.16),
         fx=dict(shake=("w:batidas", "end")), actors=HUDDLE(eu=dict(mood="terrified"), pai=dict(mood="scared")), sfx=["knocks@w:batidas-0.2"]),
    dict(bg="sala", segs=[("H", "Para! Eu não vou contar pra ninguém!"), ("N", "Silêncio. E então... toc, toc, toc. Na janela em que ele olhou. A noite inteira.")],
         cam=(1.3, 1.45, (0.45, 0.66), (0.6, 0.6)), dark=0.45,
         actors=HUDDLE(holden=dict(keys=[(0, "hands_up"), ("w:Silêncio", "flinch")], talk_voice="H")), sfx=["taps@w:toc"]),
    # ---- capítulo 4: o preço
    dict(bg="rua", chapter=("CAPÍTULO QUATRO", "O PREÇO"),
         segs=[("N", "Quando o sol nasceu, acabou. Mas na quinta-feira, a família do Holden se mudou. Os três pálidos... sem nenhuma luz nos olhos.")],
         cam=(1.15, 1.28, (0.5, 0.8), (0.5, 0.8)), dawn=True,
         actors=[ACT(H_PAI, 0.33, 0.775, 700, [(0, "stand")], look=0.2, mood="sad", drained=True),
                 ACT(HOLDEN, 0.5, 0.785, 540, [(0, "stand")], look=0.0, mood="sad", drained=True),
                 ACT(H_MAE, 0.67, 0.775, 650, [(0, "stand")], look=-0.2, mood="sad", drained=True)],
         sfx=["birds"]),
    dict(bg="sala", segs=[("N", "A gente ainda mora aqui. Ainda ouve o assobio toda noite. E o meu pai esconde a chave muito, muito bem.")],
         cam=(1.2, 1.3, (0.5, 0.8), (0.55, 0.78)), dark=0.25, wallclock=True,
         actors=FAMILY(eu=dict(mood="calm"), nola=dict(keys=[(0, "hold_hand")], mood="calm"), mae=dict(mood="calm"),
                       pai=dict(keys=[(0, "stand"), ("w:esconde", "key"), ("w:bem", "stand")], prop="key", prop_from="w:esconde",
                                prop_until="w:bem", mood="smirk", look=0.6)),
         sfx=["tick", "whistle_far@w:assobio-0.3", "jingle@w:esconde"]),
    dict(bg="janela", segs=[("N", "Não que eu tenha procurado. Algumas coisas... você não precisa procurar.")],
         cam=(1.0, 1.3, (0.5, 0.5), (0.5, 0.45)), dark=0.25, punch=["w:procurar"],
         notes=dict(t0=0.3, path=[(0.05, 0.42, 0.8), (0.5, 0.4, 0.9), (0.95, 0.43, 0.8)], life=3.2, every=0.45, alpha=0.35),
         sfx=["whistle_far@0.2", "sting@w:procurar"]),
    dict(bg="sala", segs=[("N", "E você? Olharia? Comenta aqui... e segue o Caso Assombrado.")],
         cam=(1.2, 1.2, (0.5, 0.8), (0.5, 0.8)), dark=0.1, cta=True, wallclock=True,
         actors=FAMILY(eu=dict(keys=[(0, "wave")], wave=True, mood="calm"), nola=dict(keys=[(0, "wave")], wave=True, mood="talk"),
                       pai=dict(mood="calm"), mae=dict(mood="calm")), sfx=["whoosh@0.4"], end_fade=True),
]


# ------------------------------------------------------------------ narração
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


def tts(vk, text, rate=None, pitch=None):
    voice, r0, p0 = VOICES[vk]
    rate, pitch = rate or r0, pitch or p0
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
    # corta silêncio do fim (edge-tts deixa ~0.3-0.6 s)
    env = np.abs(data) > 0.01
    if env.any():
        data = data[: min(len(data), np.nonzero(env)[0][-1] + int(0.06 * SR))]
    return data, json.load(open(js, encoding="utf-8"))


def plan():
    t = 0.0
    for i, sh in enumerate(SHOTS):
        sh["i"] = i
        sh["words"], sh["vo"], sh["pauses"] = [], [], []
        if not sh.get("title"):
            off = LEAD
            for seg in sh["segs"]:
                vk, text = seg[0], seg[1]
                if vk == "PAUSE":
                    sh["pauses"].append((off, off + text))
                    off += text
                    continue
                data, words = tts(vk, text, *seg[2:])
                sh["vo"].append((off, vk, data))
                sh["words"] += [[a + off, b + off, w, vk] for a, b, w in words]
                off += len(data) / SR + GAPSEG
            sh["dur"] = off - GAPSEG + TAIL + (0.9 if sh.get("end_fade") else 0)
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


# ------------------------------------------------------------------ elementos animados
def note_img(k):
    key = ("note", k)
    if key not in _cache:
        _cache[key] = text_img("♪♫"[k % 2], sym_font(110), (220, 240, 255), shadow=False, glow=(140, 200, 255))
    return _cache[key]


def draw_notes(world, sh, t):
    """notas musicais brilhando que viajam pelo caminho do assobio (o assobiador nunca aparece)"""
    n = sh["notes"]
    t0 = cue(sh, n["t0"])
    if t < t0:
        return
    pts = n["path"]
    seg = len(pts) - 1
    k = 0
    while True:
        ts = t0 + k * n["every"]
        if ts > t:
            break
        u = (t - ts) / n["life"]
        if u < 1.0:
            p = u * seg
            j = min(int(p), seg - 1)
            f = p - j
            (xa, ya, sa), (xb, yb, sb) = pts[j], pts[j + 1]
            x, y, s = xa + (xb - xa) * f, ya + (yb - ya) * f, sa + (sb - sa) * f
            y += math.sin((t - ts) * 5 + k) * 0.006
            a = min(1, u / 0.15) * min(1, (1 - u) / 0.25) * n.get("alpha", 1.0)
            paste_center(world, note_img(k), x * WW + math.sin(k * 2.3) * 30 * s, y * WH, a, s * 0.9, math.sin(t * 3 + k) * 14)
        k += 1


def wallclock(world, t):
    cx, cy, r = bgs.CLOCK
    d = ImageDraw.Draw(world)
    for ang, ln, w in (((3 + 3 / 60) * 30, 0.5, 11), (3 * 6 + t * 0.1, 0.75, 7)):
        a = math.radians(ang)
        d.line((cx, cy, cx + math.sin(a) * r * ln, cy - math.cos(a) * r * ln), fill=(20, 16, 14), width=w)
    a = math.radians(int(t + 20) * 6)
    d.line((cx - math.sin(a) * r * 0.15, cy + math.cos(a) * r * 0.15, cx + math.sin(a) * r * 0.85, cy - math.cos(a) * r * 0.85), fill=(190, 30, 30), width=3)
    d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=(20, 16, 14))


def lock_img(open_k):
    """cadeado de latão; open_k=1 aberto (haste levantada), 0 fechado"""
    key = ("lock", round(open_k, 2))
    if key not in _cache:
        S = 2
        w, h = 130 * S, 210 * S
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        lift = open_k * 34 * S
        bx0, by0, bx1, by1 = 10 * S, 92 * S, w - 10 * S, h - 6 * S
        d.arc((26 * S, 22 * S - lift, w - 26 * S, 130 * S - lift), 180, 360, fill=(180, 180, 188), width=16 * S)
        d.line((26 * S + 8 * S, 76 * S - lift, 26 * S + 8 * S, 100 * S - lift * (0 if open_k > 0.5 else 1)), fill=(180, 180, 188), width=16 * S)
        d.line((w - 34 * S, 76 * S - lift, w - 34 * S, 100 * S), fill=(180, 180, 188), width=16 * S)
        d.rounded_rectangle((bx0, by0, bx1, by1), 18 * S, fill=(206, 160, 60), outline=(20, 14, 10), width=6 * S)
        d.rounded_rectangle((bx0 + 12 * S, by0 + 10 * S, bx0 + 34 * S, by1 - 12 * S), 8 * S, fill=(236, 200, 110))
        d.ellipse((w / 2 - 12 * S, by0 + 36 * S, w / 2 + 12 * S, by0 + 60 * S), fill=(30, 20, 12))
        d.polygon([(w / 2 - 6 * S, by0 + 54 * S), (w / 2 + 6 * S, by0 + 54 * S), (w / 2 + 3 * S, by0 + 86 * S), (w / 2 - 3 * S, by0 + 86 * S)], fill=(30, 20, 12))
        _cache[key] = im.reduce(S)
    return _cache[key]


def draw_locks(world, sh, t):
    closes = [cue(sh, c) for c in sh["locks"]["close"]]
    for (lx, ly), tc in zip(bgs.LOCKS, closes):
        tc += 0.25
        if t < tc - 0.35:
            k = 1.0
        elif t < tc:
            k = 1.0 - ease((t - (tc - 0.35)) / 0.35)
        else:
            k = 0.0
        bounce = math.exp(-(t - tc) * 12) * math.sin((t - tc) * 40) * 6 if t >= tc else 0
        paste_center(world, lock_img(k), lx, ly + bounce - 12, 1.0)
        if tc <= t < tc + 0.4:
            paste_center(world, glow_sprite(90, (255, 230, 160)), lx + 30, ly + 10, 1 - (t - tc) / 0.4)


def draw_shadow(world, sh, t):
    """sombra alta e magra passando ATRÁS da lona durante o assobio"""
    p0, p1 = sh["pauses"][0]
    if not (p0 <= t <= p1 + 0.3):
        return
    u = (t - p0) / (p1 - p0 + 0.3)
    x0, y0, x1, y1 = bgs.CANVAS
    cw, ch = x1 - x0, y1 - y0
    m = Image.new("L", (cw, ch), 0)
    d = ImageDraw.Draw(m)
    sx = -0.15 * cw + u * 1.3 * cw
    bob = math.sin(u * 22) * 10
    hr = 70
    d.ellipse((sx - hr, 150 + bob, sx + hr, 150 + hr * 2.3 + bob), fill=255)
    d.polygon([(sx - 60, 300 + bob), (sx + 60, 300 + bob), (sx + 95, ch), (sx - 95, ch)], fill=255)
    for sg in (-1, 1):
        d.line((sx + sg * 55, 330 + bob, sx + sg * 120, 900 + bob + sg * 30 * math.sin(u * 22)), fill=255, width=26)
    m = m.filter(ImageFilter.GaussianBlur(28))
    k = min(1, u / 0.12) * min(1, (1 - u) / 0.12) * 0.62
    reg = world.crop((x0, y0, x1, y1))
    a = np.asarray(reg, np.float32)
    mm = np.asarray(m, np.float32)[..., None] / 255 * k
    a[..., :3] *= (1 - mm)
    world.paste(Image.fromarray(a.astype(np.uint8), "RGBA"), (x0, y0))


def door_overlay(fr, t):
    """POV pela fresta da porta: a porta abre um pouquinho no começo"""
    k = ease(t / 0.9)
    w = int(OW * (0.12 + 0.38 * k))
    cx = OW * 0.52
    ov = Image.new("RGBA", (OW, OH), (0, 0, 0, 255))
    d = ImageDraw.Draw(ov)
    d.rectangle((cx - w / 2, 0, cx + w / 2, OH), fill=(0, 0, 0, 0))
    ov = ov.filter(ImageFilter.GaussianBlur(10))
    d = ImageDraw.Draw(ov)
    d.rectangle((cx + w / 2 - 6, 0, cx + w / 2 + 34, OH), fill=(40, 28, 20, 255))
    d.line((cx + w / 2 - 6, 0, cx + w / 2 - 6, OH), fill=(70, 50, 36, 255), width=4)
    d.rectangle((cx - w / 2 - 30, 0, cx - w / 2 + 4, OH), fill=(54, 38, 28, 255))
    fr.alpha_composite(ov)


def clock_card(fr, sh, t):
    t0 = cue(sh, sh["clock_card"]) - 0.1
    if t < t0:
        return
    k = ease((t - t0) / 0.2)
    flick = 0.55 if (t - t0) < 0.5 and int((t - t0) * 20) % 3 == 0 else 1.0
    key = "clockbox"
    if key not in _cache:
        b = Image.new("RGBA", (520, 250), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.rounded_rectangle((10, 10, 510, 240), 40, fill=(14, 12, 14, 235), outline=(70, 66, 70, 255), width=6)
        _cache[key] = b
    box = _cache[key]
    base = sh.get("clock_text", "3:03")
    txt = base if int(t * 2) % 2 == 0 else base.replace(":", " ")
    paste_center(fr, box, OW / 2, 470, k, 0.9 + 0.1 * k)
    paste_center(fr, text_img(txt, font("Bold", 150), (255, 50, 40), shadow=False, glow=(255, 30, 20)), OW / 2, 480, k * flick, 0.9 + 0.1 * k)


def slam(fr, sh, t):
    y = 360
    for word, c, col in sh["slam"]:
        tc = cue(sh, c)
        if t >= tc:
            u = ease((t - tc) / 0.14)
            s = 1.5 - 0.5 * u
            paste_center(fr, text_img(word, font("Black", 150), col, glow=(255, 20, 20) if col == RED else None), OW / 2, y, u, s)
        y += 175


def icon_img(kind, S=150):
    key = ("icon", kind, S)
    if key not in _cache:
        im = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c, r, L, lw = S, S * 0.8, (20, 14, 10), max(4, S // 18)
        if kind == "star":
            pts = [(c + math.sin(math.pi * k / 5) * (r if k % 2 == 0 else r * 0.45), c - math.cos(math.pi * k / 5) * (r if k % 2 == 0 else r * 0.45)) for k in range(10)]
            d.polygon(pts, fill=(255, 210, 60), outline=L, width=lw)
        elif kind == "clover":
            for a in range(4):
                x, y = c + math.cos(a * math.pi / 2) * r * 0.42, c + math.sin(a * math.pi / 2) * r * 0.42
                d.ellipse((x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42), fill=(70, 190, 90), outline=L, width=lw)
            d.line((c, c, c + r * 0.4, c + r * 1.1), fill=(40, 120, 50), width=lw * 2)
        elif kind == "coin":
            d.ellipse((c - r, c - r, c + r, c + r), fill=(240, 190, 50), outline=L, width=lw)
            d.ellipse((c - r * 0.75, c - r * 0.75, c + r * 0.75, c + r * 0.75), outline=(200, 140, 30), width=lw)
            d.text((c, c), "$", font=font("Black", r * 1.1), fill=(160, 100, 20), anchor="mm")
        elif kind == "heart":
            d.ellipse((c - r, c - r * 0.7, c, c + r * 0.3), fill=(235, 60, 80), outline=L, width=lw)
            d.ellipse((c, c - r * 0.7, c + r, c + r * 0.3), fill=(235, 60, 80), outline=L, width=lw)
            d.polygon([(c - r * 0.97, c - r * 0.05), (c + r * 0.97, c - r * 0.05), (c, c + r)], fill=(235, 60, 80))
            d.line((c - r * 0.97, c, c, c + r), fill=L, width=lw)
            d.line((c + r * 0.97, c, c, c + r), fill=L, width=lw)
        elif kind == "trophy":
            d.polygon([(c - r * 0.7, c - r * 0.8), (c + r * 0.7, c - r * 0.8), (c + r * 0.45, c + r * 0.1), (c - r * 0.45, c + r * 0.1)], fill=(250, 200, 60), outline=L, width=lw)
            d.rectangle((c - r * 0.12, c + r * 0.1, c + r * 0.12, c + r * 0.55), fill=(220, 170, 40), outline=L, width=lw)
            d.rectangle((c - r * 0.5, c + r * 0.55, c + r * 0.5, c + r * 0.8), fill=(150, 90, 40), outline=L, width=lw)
            for sg in (-1, 1):
                d.arc((c + sg * r * 0.55 - r * 0.35, c - r * 0.7, c + sg * r * 0.55 + r * 0.35, c - r * 0.1), 90 if sg > 0 else 270, 270 if sg > 0 else 90, fill=L, width=lw)
        elif kind == "flower":
            for a in range(6):
                x, y = c + math.cos(a * math.pi / 3) * r * 0.5, c + math.sin(a * math.pi / 3) * r * 0.5
                d.ellipse((x - r * 0.36, y - r * 0.36, x + r * 0.36, y + r * 0.36), fill=(250, 130, 180), outline=L, width=lw)
            d.ellipse((c - r * 0.3, c - r * 0.3, c + r * 0.3, c + r * 0.3), fill=(255, 210, 60), outline=L, width=lw)
        _cache[key] = im.reduce(2)
    return _cache[key]


LUCK = [("clover", 250, 520), ("coin", 820, 470), ("star", 540, 330), ("trophy", 210, 880), ("heart", 870, 860), ("flower", 540, 700)]


def luck_overlay(fr, sh, t):
    t0 = cue(sh, sh["luck"]) - 0.1
    for i, (kind, x, y) in enumerate(LUCK):
        ti = t0 + i * 0.2
        if t < ti:
            continue
        u = (t - ti) / 0.22
        s = 1.35 - 0.35 * ease(u) if u < 1 else 1.0
        paste_center(fr, glow_sprite(150, (255, 200, 90)), x, y, 0.35)
        paste_center(fr, icon_img(kind), x, y + math.sin(t * 3 + i) * 10, min(1, u * 2), s, math.sin(t * 2 + i) * 8)


def monitor(world, t):
    x0, y0, x1, y1 = bgs.MONITOR
    d = ImageDraw.Draw(world)

    def ecg(p):
        p %= 1.0
        if 0.40 <= p < 0.43:
            return -(p - 0.40) / 0.03
        if 0.43 <= p < 0.47:
            return -1 + (p - 0.43) / 0.04 * 1.5
        if 0.47 <= p < 0.5:
            return 0.5 - (p - 0.47) / 0.03 * 0.5
        if 0.62 <= p < 0.74:
            return -0.18 * math.sin((p - 0.62) / 0.12 * math.pi)
        return 0.0
    pts = []
    for px in range(x0 + 10, x1 - 10, 3):
        ph = (px - x0) / (x1 - x0) * 2.2 - t * 2.2
        pts.append((px, (y0 + y1) / 2 + 20 + ecg(ph) * (y1 - y0) * 0.33))
    d.line(pts, fill=(80, 255, 140), width=4)
    d.text((x1 - 16, y0 + 12), "♥ 168", font=font("Bold", 30), fill=(80, 255, 140), anchor="ra")
    d.text((x0 + 16, y0 + 12), "SpO₂ 81%", font=font("Bold", 24), fill=(120, 200, 255), anchor="la")
    paste_center(world, glow_sprite(200, (60, 220, 120)), (x0 + x1) / 2, (y0 + y1) / 2, 0.18)


def sparkle(world, sh, t):
    sx, sy, c0 = sh["sparkle"]
    t0 = cue(sh, c0)
    if t < t0:
        return
    rng = np.random.default_rng(3)
    for k in range(14):
        a, rr, ph = rng.random() * 6.28, 120 + rng.random() * 220, rng.random() * 6.28
        x, y = sx * WW + math.cos(a) * rr, sy * WH + math.sin(a) * rr * 0.9
        al = max(0, math.sin((t - t0) * 6 + ph)) * min(1, (t - t0) / 0.3)
        paste_center(world, icon_img("star", 50), x, y - (t - t0) * 40, al, 0.7 + 0.3 * al)


HEADLINES = ["MORADOR MORRE EM ACIDENTE BIZARRO", "FAMÍLIA PERDE TUDO EM INCÊNDIO", "CASAL DESAPARECE SEM DEIXAR RASTRO",
             "QUEDA MISTERIOSA DEIXA JOVEM EM COMA", "CARRO CAI DE PONTE: NINGUÉM EXPLICA", "HOMEM PERDE A FALA APÓS 'VER ALGO'"]
CLIP_POS = [(540, 470, -7), (570, 700, 6), (510, 930, -4), (580, 560, 11), (500, 820, -12), (560, 1050, 5)]


def clipping_img(i):
    key = ("clip", i)
    if key not in _cache:
        w, h = 680, 330
        im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((24, 28, 24 + w, 28 + h), fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(im)
        d.polygon([(20, 20), (20 + w, 24), (16 + w, 20 + h), (24, 16 + h)], fill=(232, 224, 200, 255))
        f = ImageFont.truetype(WINF + "georgiab.ttf", 40)
        words, lines, cur = HEADLINES[i].split(), [], ""
        for wd in words:
            if d.textlength(cur + " " + wd, font=f) > w - 70:
                lines.append(cur); cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        for k, ln in enumerate(lines[:2]):
            d.text((50, 46 + k * 50), ln, font=f, fill=(24, 20, 18))
        d.rectangle((50, 160, 230, 300), fill=(120, 116, 108))
        for k in range(6):
            d.line((250, 170 + k * 22, w - 20, 170 + k * 22), fill=(150, 144, 130), width=6)
        _cache[key] = im
    return _cache[key]


def clippings(fr, sh, t):
    t0 = cue(sh, sh["clippings"]["t0"])
    for i, (x, y, rot) in enumerate(CLIP_POS):
        ti = t0 + i * 0.32
        if t < ti:
            continue
        u = ease((t - ti) / 0.25)
        paste_center(fr, clipping_img(i), x + (1 - u) * (500 if i % 2 else -500), y, u, 1.25 - 0.25 * u, rot * u)


def tv_glow(world, t):
    x0, y0, x1, y1 = bgs.TV
    pal = [(90, 170, 255), (255, 140, 200), (120, 230, 160), (255, 220, 110)]
    col = pal[int(t * 1.3) % len(pal)]
    k = 0.75 + 0.25 * math.sin(t * 17) * math.sin(t * 5)
    c = tuple(int(v * k) for v in col)
    d = ImageDraw.Draw(world)
    d.rectangle((x0, y0, x1, y1), fill=c + (255,))
    d.ellipse((x0 + 120, y0 + 60, x0 + 230, y0 + 170), fill=tuple(min(255, v + 60) for v in c) + (255,))
    paste_center(world, glow_sprite(330, col), (x0 + x1) / 2, (y0 + y1) / 2, 0.32 * k)


def blind(world, sh, t):
    x0, y0, x1, y1 = bgs.CANVAS
    if sh.get("blind_open"):
        k = 1.0
    elif sh.get("blind_down"):      # persiana descendo devagar até fechar no fim da cena
        k = 1.0 - ease((t - 0.3) / max(sh["dur"] - 0.9, 0.5))
    else:
        tb = cue(sh, sh["blind_up"])
        if t < tb:
            return
        k = ease((t - tb) / 0.3)
    top = int(y1 - k * (y1 - y0 - 40))
    if top >= y1:
        return
    out = Image.new("RGBA", (x1 - x0, y1 - top), (5, 7, 16, 255))
    od = ImageDraw.Draw(out)
    for yy in range(0, out.height, 6):
        g = int(10 + 14 * (1 - abs(yy / max(out.height, 1) - 0.5) * 2))
        od.line((0, yy, out.width, yy), fill=(g // 2, g // 2 + 2, g + 6, 255), width=6)
    world.alpha_composite(out, (x0, top))
    ImageDraw.Draw(world).rounded_rectangle((x0 - 16, top - 50, x1 + 16, top), 22, fill=(110, 94, 70, 255), outline=(16, 12, 12, 255), width=6)


def hand(world, sh, t):
    u = ease(t / sh["dur"])
    tx, ty = 430 + u * 230, 1650 - u * 520
    d = ImageDraw.Draw(world)
    d.line((560, WH + 60, tx, ty), fill=(16, 12, 12), width=34)
    d.line((560, WH + 60, tx, ty), fill=(150, 100, 70), width=18)
    d.ellipse((tx - 46, ty - 46, tx + 46, ty + 46), fill=(150, 100, 70), outline=(16, 12, 12), width=7)
    for k in range(4):
        a = math.radians(-50 + k * 25)
        d.line((tx, ty, tx + math.sin(a) * 70, ty - math.cos(a) * 70), fill=(16, 12, 12), width=20)
        d.line((tx, ty, tx + math.sin(a) * 68, ty - math.cos(a) * 68), fill=(150, 100, 70), width=10)
    paste_center(world, glow_sprite(300, (110, 160, 255)), tx, ty - 60, 0.25 + 0.35 * u + 0.1 * math.sin(t * 9))


TUM_WORDS = ["TUM", "TUM", "BAM", "TUM", "TOC"]


def tums(fr, sh, t):
    cfg = sh["tums"]
    t0 = cue(sh, cfg["t0"])
    rng = np.random.default_rng(7)
    for k in range(cfg["n"]):
        x, y, rot = 120 + rng.random() * 840, 260 + rng.random() * 1050, rng.uniform(-25, 25)
        tk = t0 + k * cfg["every"]
        if tk <= t < tk + 0.45:
            u = (t - tk) / 0.45
            paste_center(fr, text_img(TUM_WORDS[k % 5], font("Black", 110), WHITE, glow=(255, 30, 20), stroke=3), x, y,
                         1 - ease((u - 0.6) / 0.4), 1.4 - 0.4 * ease(u / 0.3), rot)


def dawn_overlay():
    if "dawn" not in _cache:
        yy = np.linspace(0, 1, OH)[:, None]
        a = np.clip(1 - yy / 0.6, 0, 1) ** 1.3
        ov = np.zeros((OH, OW, 4), np.uint8)
        ov[..., 0], ov[..., 1], ov[..., 2] = 255, 150, 110
        ov[..., 3] = (a * 120 + 28).astype(np.uint8)
        _cache["dawn"] = Image.fromarray(ov, "RGBA")
    return _cache["dawn"]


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


def cta_card(fr, t):
    k = ease((t - 0.5) / 0.35)
    card = _cache.get("cta")
    if card is None:
        card = Image.new("RGBA", (980, 260), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((40, 20, 940, 140), 60, fill=(220, 30, 38, 255), outline=(255, 255, 255, 255), width=5)
        cd.text((490, 80), "SIGA " + HANDLE, font=font("ExtraBold", 44), fill=WHITE, anchor="mm")
        sub = text_img("VOCÊ OLHARIA?", font("ExtraBold", 50), YELLOW)
        card.alpha_composite(sub, (int(490 - sub.width / 2), 145))
        _cache["cta"] = card
    paste_center(fr, card, OW / 2, 520, k, 0.85 + 0.15 * k)


def front_door(world, sh, t):
    cfg = sh["door"]
    x0, y0, x1, y1 = bgs.DOOR
    dx = dy = 0.0
    for c in cfg["knocks"]:
        tk = cue(sh, c)
        if t >= tk:
            k = math.exp(-(t - tk) * 22)
            dx += math.sin((t - tk) * 95) * cfg["amp"] * k
            dy += math.sin((t - tk) * 70 + 1) * cfg["amp"] * 0.4 * k
    if "leaf" not in _cache:
        _cache["leaf"] = Image.open(os.path.join(BG, "porta_folha.png")).convert("RGBA")
    leaf = _cache["leaf"]
    dk = sh.get("dark", 0.0)
    if dk:
        key = ("leaf", dk)
        if key not in _cache:
            a = np.asarray(leaf, np.float32).copy()
            a[..., :3] *= (1 - dk)
            _cache[key] = Image.fromarray(a.astype(np.uint8), "RGBA")
        leaf = _cache[key]
    world.alpha_composite(leaf, (int(x0 + dx), int(y0 + dy)))
    if sh.get("feet"):                 # alguém parado do lado de fora: sombra dos pés na fresta de luz
        d = ImageDraw.Draw(world)
        sx = 640 + math.sin(t * 0.8) * 40
        for o in (-70, 50):
            d.ellipse((sx + o - 46, y1 - 3, sx + o + 46, y1 + 16), fill=(8, 8, 12, 255))
    for c in cfg["knocks"]:            # poeira caindo do batente nas batidas fortes
        tk = cue(sh, c)
        if cfg["amp"] > 8 and tk <= t < tk + 1.2:
            rng = np.random.default_rng(int(tk * 100))
            d = ImageDraw.Draw(world)
            for _ in range(10):
                px = x0 + rng.random() * (x1 - x0)
                py = y0 - 20 + (t - tk) * (300 + rng.random() * 400)
                d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(190, 180, 160, int(200 * (1 - (t - tk) / 1.2))))


def door_words(fr, sh, t, x0, y0, sc):
    cfg = sh["door"]
    dx0, dy0, dx1, dy1 = bgs.DOOR
    spots = [(0.78, 0.45), (0.3, 0.3), (0.62, 0.68)]
    for i, c in enumerate(cfg["knocks"]):
        tk = cue(sh, c)
        if tk <= t < tk + 0.5:
            u = (t - tk) / 0.5
            fx_, fy_ = spots[i % 3]
            wx, wy = dx0 + fx_ * (dx1 - dx0), dy0 + fy_ * (dy1 - dy0)
            big = cfg["amp"] > 8
            im = text_img(cfg["word"], font("Black", 130 if big else 80), WHITE, glow=(255, 30, 20) if big else (140, 180, 255), stroke=3)
            paste_center(fr, im, (wx - x0) * sc, (wy - y0) * sc, 1 - ease((u - 0.6) / 0.4), 1.35 - 0.35 * ease(u / 0.3), (-12, 9, -5)[i % 3])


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
    flip = False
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
    if a.get("jiggle"):        # girando a chave no cadeado
        pose["ra"] = (pose["ra"][0], pose["ra"][1] + 10 * math.sin(t * 14))
    if a.get("wave"):
        w = math.sin(2 * math.pi * 1.6 * t)
        pose["ra"] = (150 + 12 * w, 25 + 20 * w)
    if a.get("jump"):
        jt, jd = cue(sh, a["jump"][0]), a["jump"][1]
        if jt <= t < jt + 0.45:
            dy -= math.sin(math.pi * (t - jt) / 0.45) * h * jd
    mood = a.get("mood", "calm")
    if a.get("mood2") and t >= cue(sh, a["mood2"][0]):
        mood = a["mood2"][1]
    blink_every = 4.5 if a.get("eyes_slow") else 3.1
    eyes = "closed" if ((t + seed * 0.41) % blink_every) < 0.11 else "open"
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
    img, ax, ay = draw_actor(a["spec"], h, pose, mood, eyes, a.get("look", 0.0) * (-1 if flip else 1), mouth, prop, flip)
    if a.get("drained"):
        img = drain(img)
    return img, x * WW - ax, y * WH + dy - ay, (x * WW, y * WH - h * 1.05)


# ------------------------------------------------------------------ legendas, título
def caption_groups(words):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= 3 or sum(len(c[2]) + 1 for c in cur) + len(w[2]) > 20 or w[0] - cur[-1][1] > 0.3
                    or cur[-1][2][-1:] in ".?!:," or w[3] != cur[-1][3]):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def caption_img(group, k):
    key = ("cap", tuple(w[2] for w in group), k, group[0][3])
    if key not in _cache:
        f = font("Bold", 68)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        parts = [w[2] for w in group]
        if group[0][3] != "N":
            parts[0] = "“" + parts[0]
            parts[-1] = parts[-1] + "”"
        sp = d.textlength(" ", font=f)
        widths = [d.textlength(p, font=f) for p in parts]
        tw = sum(widths) + sp * (len(parts) - 1)
        pad = 50
        im = Image.new("RGBA", (int(tw + pad * 2), 68 * 2 + pad), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        x = pad
        for i, p in enumerate(parts):
            ImageDraw.Draw(sh).text((x + 3, pad // 2 + 6), p, font=f, fill=(0, 0, 0, 240), stroke_width=6, stroke_fill=(0, 0, 0, 240))
            x += widths[i] + sp
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
        x = pad
        dd = ImageDraw.Draw(im)
        for i, p in enumerate(parts):
            base = {"N": WHITE, "X": (255, 150, 150)}.get(group[0][3], (190, 225, 255))
            dd.text((x, pad // 2), p, font=f, fill=YELLOW if i == k else base, stroke_width=2, stroke_fill=(20, 16, 14))
            x += widths[i] + sp
        _cache[key] = im
    return _cache[key]


def title_frame(t, dur):
    if "title_bg" not in _cache:
        im = bg_img("rua").convert("RGB").resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(12))
        _cache["title_bg"] = Image.fromarray((np.asarray(im, np.float32) * 0.35).astype(np.uint8)).convert("RGBA")
    fr = _cache["title_bg"].copy()
    k = ease(t / 0.3) * (1 - ease((t - dur + 0.3) / 0.3))
    for j in range(7):          # notas girando ao redor do título
        a = t * 1.6 + j * (2 * math.pi / 7)
        paste_center(fr, note_img(j), OW / 2 + math.cos(a) * 420, 900 + math.sin(a) * 330, 0.55 * k, 0.8)
    box = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bx0, by0, bx1, by1 = 90, 700, OW - 90, 1100
    gold = (214, 170, 80)
    bd.rectangle((bx0, by0, bx1, by1), outline=gold + (230,), width=4)
    bd.rectangle((bx0 + 14, by0 + 14, bx1 - 14, by1 - 14), outline=gold + (120,), width=2)
    for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        bd.polygon([(cx_, cy_ - 14), (cx_ + 14, cy_), (cx_, cy_ + 14), (cx_ - 14, cy_)], fill=gold + (255,))
    box.putalpha(box.getchannel("A").point(lambda v: int(v * k)))
    fr.alpha_composite(box)
    s = 1.0 + 0.08 * (1 - ease(t / 0.4))
    paste_center(fr, text_img("O", font("ExtraBold", 90), (240, 214, 150), glow=(255, 180, 60)), OW / 2, 800, k, s)
    paste_center(fr, text_img("ASSOBIADOR", font("Black", 132), (255, 60, 40), glow=(255, 40, 20)), OW / 2, 935, k, s)
    paste_center(fr, text_img("TODA NOITE, ÀS 3:03", font("Bold", 40), (230, 220, 200)), OW / 2, 1185, k * 0.9)
    fr.alpha_composite(vignette())
    return fr


# ------------------------------------------------------------------ quadro
def render_frame(sh, f, groups):
    t = f / FPS
    dur = sh["dur"]
    if sh.get("title"):
        return title_frame(t, dur).convert("RGB")
    fx = sh.get("fx", {})
    world = bg_img(sh["bg"], sh.get("dark", 0.0)).copy()
    if sh.get("door"):
        front_door(world, sh, t)
    if sh.get("tv"):
        tv_glow(world, t)
    if sh.get("monitor"):
        monitor(world, t)
    if sh.get("blind_up") or sh.get("blind_open") or sh.get("blind_down"):
        blind(world, sh, t)
    if sh.get("hand"):
        hand(world, sh, t)
    if sh.get("sparkle"):
        sparkle(world, sh, t)
    if sh.get("wallclock"):
        wallclock(world, t)
    if sh.get("shadow"):
        draw_shadow(world, sh, t)
    if sh.get("locks"):
        draw_locks(world, sh, t)
    if sh.get("notes"):
        draw_notes(world, sh, t)
    tags = []
    for i, a in enumerate(sh.get("actors", [])):
        im, x, y, head = actor_frame(sh, a, t, i * 3 + sh["i"])
        world.alpha_composite(im, (int(x), int(y)))
        tags.append(head)
    if sh.get("cushion"):     # almofada do assento por cima do quadril -> parece sentada
        world.alpha_composite(bg_img(sh["bg"], sh.get("dark", 0.0)).crop((262, 1544, 1034, 1640)), (262, 1544))
    # câmera (mais rápida: ease mais agressivo + "punch" nas palavras-chave)
    z0, z1, (cx0, cy0), (cx1, cy1) = sh["cam"]
    u = ease(min(1, t / max(dur * 0.85, 0.1)))
    z = z0 + (z1 - z0) * u
    for p in sh.get("punch", []):
        tp = cue(sh, p)
        if t >= tp:
            z *= 1 + 0.07 * math.exp(-(t - tp) * 7) + 0.025 * (1 - math.exp(-(t - tp) * 7))
    cx, cy = cx0 + (cx1 - cx0) * u, cy0 + (cy1 - cy0) * u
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
    fr.alpha_composite(vignette())
    if sh.get("crack"):
        door_overlay(fr, t)
    if sh.get("dawn"):
        fr.alpha_composite(dawn_overlay())
    if sh.get("red_pulse"):
        fr.alpha_composite(Image.new("RGBA", (OW, OH), (150, 0, 0, int(45 + 40 * math.sin(t * 9)))))
    if sh.get("blind_up"):
        tb = cue(sh, sh["blind_up"]) + 0.3
        if tb <= t < tb + 0.25:
            fr.alpha_composite(Image.new("RGBA", (OW, OH), (255, 255, 255, int(230 * (1 - (t - tb) / 0.25)))))
    if sh.get("clippings"):
        clippings(fr, sh, t)
    if sh.get("luck"):
        luck_overlay(fr, sh, t)
    if sh.get("tums"):
        tums(fr, sh, t)
    if sh.get("door"):
        door_words(fr, sh, t, x0, y0, sc)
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
            paste_center(fr, text_img(name, font("ExtraBold", 42), YELLOW), hx, hy - 10, k, 0.8 + 0.2 * k)
    if sh.get("clock_card"):
        clock_card(fr, sh, t)
    if sh.get("slam"):
        slam(fr, sh, t)
    if sh.get("chapter"):
        k = ease((t - 0.1) / 0.3) * (1 - ease((t - 2.4) / 0.35))
        if k > 0:
            im = chapter_img(*sh["chapter"])
            paste_center(fr, im, 60 + im.width / 2, 250, k)
    if sh.get("cta"):
        cta_card(fr, t)
    wm = text_img(HANDLE, font("SemiBold", 26), WHITE)
    paste_center(fr, wm, OW - wm.width / 2 - 20, 150, 0.55)
    if not sh.get("nocap"):
        for gi, grp in enumerate(groups):
            g_end = groups[gi + 1][0][0] if gi + 1 < len(groups) else grp[-1][1] + 0.5
            if grp[0][0] - 0.05 <= t < g_end:
                ks = [j for j, w in enumerate(grp) if w[0] - 0.05 <= t]
                im = caption_img(grp, ks[-1] if ks else 0)
                pop = 1.0 + 0.1 * (1 - ease((t - grp[0][0]) / 0.1))
                paste_center(fr, im, OW / 2, CAP_Y, 1.0, pop * min(1.0, 1010 / im.width))
                break
    if sh.get("end_fade"):
        k = ease((t - (dur - 0.8)) / 0.6)
        if k > 0:
            fr.alpha_composite(Image.new("RGBA", (OW, OH), (0, 0, 0, int(255 * k))))
    # flash branco curto no começo de cada cena (corte "seco" e rápido)
    if t < 0.06 and sh["i"] > 0:
        fr.alpha_composite(Image.new("RGBA", (OW, OH), (255, 255, 255, 60)))
    return fr.convert("RGB")


# ------------------------------------------------------------------ render
def shot_key(sh):
    clean = {k: v for k, v in sh.items() if k not in ("vo", "words", "start", "i", "pauses")}
    src = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("ep3.py", "rig.py", "chars.py", "cast.py"))
    src = src.split("# === ÁUDIO ===")[0]
    bgsig = str(os.path.getmtime(os.path.join(BG, sh.get("bg", "rua") + ".png")))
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


GAIN = dict(whoosh=0.26, boom=0.38, hit=0.3, sting=0.16, creak=0.3, heartbeat=0.32, wind=0.16, crickets=0.06, click=0.5, jingle=0.4,
            steps=0.35, tick=0.25, whistle_far=0.22, whistle_pass=0.5, whistle_near=0.5, whistle_title=0.2, whistle_loop=0.4, cut=0.14,
            chime=0.3, doortap=0.6, beeps=0.14, vent=0.2, knock3=0.6, knocks=0.55, taps=0.45, rattle=0.35, scream=0.32, hum=0.4, birds=0.12)


def build_audio(total):
    n = int(total * SR) + SR
    narr = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)
    whist = np.zeros(n, np.float32)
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
            put(narr, mimic(data) if vk == "X" else tense_voice(data) if vk == "N" else data, sh["start"] + off, 1.0)
        if sh.get("music_off"):
            a, b = int(sh["start"] * SR), int((sh["start"] + sh["dur"]) * SR)
            mgain[a:b] = 0.0
        for s in sh.get("sfx", []):
            name, _, spec = s.partition("@")
            st, _, en = spec.partition("~")
            t0 = at(sh, st) if st else sh["start"]
            t_end = at(sh, en) if en else None
            rest = sh["start"] + sh["dur"] - t0
            gen = {"whoosh": lambda: s_whoosh(sh["i"] % 4), "boom": s_boom, "hit": s_hit, "sting": s_sting, "creak": s_creak,
                   "heartbeat": lambda: s_heartbeat(rest), "wind": lambda: s_wind(sh["dur"]),
                   "crickets": lambda: s_crickets(sh["dur"], sh["i"]), "click": s_click, "jingle": s_jingle, "steps": s_steps,
                   "tick": lambda: s_tick(sh["dur"]), "chime": s_chime, "beeps": lambda: s_beeps(sh["dur"]), "vent": lambda: s_vent(sh["dur"]),
                   "knock3": s_knock3, "doortap": lambda: s_knock() * 0.45, "knocks": lambda: s_knocks(rest), "taps": lambda: s_taps(rest), "rattle": s_rattle,
                   "scream": s_scream, "hum": lambda: s_hum(min(3.0, rest + 0.5)), "birds": lambda: s_birds(sh["dur"]),
                   "whistle_far": lambda: whistle_dist([(0, 0.0, 0.2), (0.25, 0.6, 0.3), (0.8, 0.7, 0.35), (1, 0.0, 0.3)], 1),
                   "whistle_title": lambda: whistle_dist([(0, 0.8, 0.6), (0.6, 0.8, 0.6), (1, 0.0, 0.4)], 1),
                   "whistle_pass": lambda: whistle_dist([(0, 0.05, 0.1), (0.35, 0.5, 0.5), (0.6, 1.0, 1.0), (0.85, 0.3, 0.4), (1, 0.0, 0.2)], 3),
                   "whistle_near": lambda: whistle_dist([(0, 0.2, 0.5), (0.3, 1.0, 0.9), (0.7, 1.0, 0.9), (1, 0.15, 0.4)], 2),
                   "whistle_loop": lambda: whistle_dist([(0, 0.9, 0.85), (1, 0.9, 0.85)], int(math.ceil(rest / 1.81)) + 1)}[name]()
            if t_end is not None:            # corta o som num ponto (ex.: "o assobio... parou")
                m = max(1, int((t_end - t0) * SR))
                gen = gen[:m].copy()
                fl = min(len(gen), int(0.04 * SR))
                gen[-fl:] *= np.linspace(1, 0, fl)
            dest = whist if name.startswith("whistle") else fx
            put(dest, gen, t0 - (0.25 if name == "whoosh" else 0.0) + (0.05 if sh.get("title") else 0.0), GAIN[name])
        if sh["i"] > 0:
            put(fx, s_whoosh(sh["i"] + 1), sh["start"] - 0.18, GAIN["cut"])
        if sh.get("chapter"):
            put(fx, s_boom(), sh["start"], 0.2)
    fx = np.nan_to_num(fx)
    env = envelope(narr)
    talk = np.clip(env / (env.max() * 0.08 + 1e-9), 0, 1)
    fx *= (1 - talk * (1 - 10 ** (-14 / 20))).astype(np.float32)
    whist *= (1 - talk * (1 - 10 ** (-10 / 20))).astype(np.float32)
    fx += whist
    win = SR // 10
    k = len(narr) // win
    rms_n = np.sqrt(np.mean(narr[: k * win].reshape(k, win) ** 2, axis=1))
    speech = np.median(rms_n[rms_n > rms_n.max() * 0.1])
    cap = speech * 10 ** (-6.5 / 20)
    rms_f = np.sqrt(np.mean(fx[: k * win].reshape(k, win) ** 2, axis=1)) + 1e-9
    g = np.minimum(1.0, cap / rms_f)
    g = np.minimum.reduce([g, np.roll(g, 1), np.roll(g, -1), np.roll(g, 2), np.roll(g, -2)])
    gs = np.repeat(g, win)
    gs = np.concatenate([gs, np.full(len(fx) - len(gs), gs[-1])])
    fx *= envelope(gs.astype(np.float32), 0.05, 0.05).astype(np.float32)
    mus = music(total)[:n]
    mus = np.pad(mus, (0, max(0, n - len(mus))))
    rm = np.sqrt(np.mean(mus[: int(total * SR)] ** 2)) + 1e-9
    mus *= speech * 10 ** (-14 / 20) / rm                     # trilha base 14 dB abaixo da fala...
    mus *= (1 - talk * (1 - 10 ** (-6 / 20))).astype(np.float32)   # ...e ~20 dB abaixo quando ela fala
    mus *= envelope(mgain, 0.15, 0.15).astype(np.float32)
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
    jobs = [(sh, os.path.join(BUILD, f"shot_{sh['i']:02d}_{shot_key(sh)}.mp4")) for sh in SHOTS]
    todo = [j for j in jobs if not os.path.exists(j[1])]
    print(f"renderizando {len(todo)} cenas ({len(jobs) - len(todo)} em cache)...", flush=True)
    with ProcessPoolExecutor(3) as ex:
        for k, _ in enumerate(ex.map(render_shot, todo), 1):
            print(f"  cena {k}/{len(todo)} ok", flush=True)
    open(os.path.join(BUILD, "parts.txt"), "w").write("".join(f"file '{os.path.basename(p)}'\n" for _, p in jobs))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "parts.txt", "-c", "copy", "video.mp4"], cwd=BUILD, check=True)
    print("áudio...", flush=True)
    build_audio(total)
    tmp = OUT[:-4] + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "video.mp4", "-i", "narr.wav", "-i", "music.wav", "-i", "sfx.wav",
                    "-filter_complex", "[2:a]volume=1.0[m];[1:a][m][3:a]amix=inputs=3:duration=first:normalize=0,"
                    "aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
                    "-movflags", "+faststart", tmp], cwd=BUILD, check=True, creationflags=LOWPRIO)
    os.replace(tmp, OUT)
    print("pronto:", OUT)


if __name__ == "__main__":
    main()
