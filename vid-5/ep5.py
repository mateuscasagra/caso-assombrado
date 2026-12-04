# -*- coding: utf-8 -*-
"""Caso Assombrado — Ep. 5: "O Outro" — E se você chegasse em casa mais cedo e ouvisse a SUA voz conversando com a sua mãe?
Vídeo LONGO horizontal 1920x1080, 30 fps. Animação em código (rig.py), cenários em código (bgs.py), roteiro em roteiro_o_outro.md.
Voz: ElevenLabs (vozes brasileiras, modelo eleven_v4), com o tempo de cada palavra vindo da própria API (with-timestamps).
A chave fica em ../testes_voz/elevenlabs/.chave_elevenlabs(.txt) e nunca é impressa.

Uso: python ep5.py [--plan | --frames | --shot N]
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
from cast import HOMEM, LEO, LURDES, MAE, OUTRO

from rig import POSES, draw_actor, lerp_pose

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "testes_voz", "colab"))
from roteiro_de_md import PRE_ENFASE, RESPIRO, pedacos  # noqa: E402

BUILD = os.path.join(HERE, "build")
BG = os.path.join(HERE, "bg")
VOZ = os.path.join(HERE, "voz")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
WINF = "C:/Windows/Fonts/"
OUT = os.path.join(HERE, "caso_assombrado_o_outro.mp4")
os.makedirs(BUILD, exist_ok=True)

OW, OH, FPS = 1920, 1080, 30
WW, WH = 2304, 1296
SR = 48000
LEAD, TAIL, GAPSEG = 0.06, 0.25, 0.08
USAR_COLAB = False
VOZ_NIVEL = ""
USAR_EL = True                               # vozes do ElevenLabs (escolhidas pelo dono em 01/12/2026)
EL_MODELO = "eleven_v4"
# código: (voice_id, ajustes). O Outro usa a MESMA voz do Léo, só que estável e calma (dá medo justamente por isso).
EL_VOZES = {"N": ("liAlPCvGDJ0qsfPupueo", dict(stability=0.45, similarity_boost=0.8, style=0.35)),   # Paulo Becker
            "M": ("qiPEUVsraZ9jPQZFYhfc", dict(stability=0.4, similarity_boost=0.8, style=0.4)),     # Angel
            "V": ("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.3, similarity_boost=0.8, style=0.55)),    # Weverton (Léo)
            "O": ("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Weverton (O Outro)
            "L": ("fs3nd19KF2GO2hLTzkBm", dict(stability=0.5, similarity_boost=0.8, style=0.3)),     # Lucinda
            "Q": ("qiPEUVsraZ9jPQZFYhfc", dict(stability=0.9, similarity_boost=0.9, style=0.0))}     # o Outro imitando a mãe
# reserva edge-tts (só se faltar a chave do ElevenLabs)
VOICES = {"N": ("pt-BR-AntonioNeural", "+0%", "-6Hz"), "M": ("pt-BR-FranciscaNeural", "+4%", "-4Hz"),
          "V": ("pt-BR-AntonioNeural", "+8%", "+20Hz"), "O": ("pt-BR-AntonioNeural", "+0%", "+20Hz"),
          "L": ("pt-BR-FranciscaNeural", "-8%", "-14Hz")}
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


G_CC = bgs.CC_GROUND / WH                    # corredor de casa
G_CP = bgs.CP_GROUND / WH                    # cozinha vista da porta
MAE_X = bgs.CP_MAE[0] / WW
MAE_Y = (bgs.CP_MAE[1] + 0.255 * 600) / WH   # pés da mãe sentada (quadril no assento), h=600
OUTRO_X = bgs.CP_OUTRO[0] / WW
OUTRO_Y = (bgs.CP_OUTRO[1] + 0.255 * 720) / WH
COSTAS_C = (OUTRO_X, (bgs.CP_OUTRO[1] - 200) / WH)   # costas do Outro (moletom)


G_PR = bgs.PR_GROUND / WH
G_CR = bgs.CR_GROUND / WH
G_C7 = bgs.C7_GROUND / WH
ES_Y = (bgs.ES_SEAT[1] + 0.255 * 600) / WH          # Léo sentado no degrau, h=600
QL_Y = (bgs.QL_SEAT[1] + 0.255 * 600) / WH          # Léo sentado na cama, h=600
CR_Y = (1080 + 0.255 * 640) / WH                    # Léo sentado atrás da mesa (cozinha vista de dentro), h=640
C7_Y = (bgs.C7_HOMEM[1] + 0.255 * 330) / WH         # homem do 702 lá no fundo, h=330
S7_Y = (bgs.S7_HOMEM[1] + 0.255 * 700) / WH         # homem do 702 de perto, h=700
COFRE = (1495 / WW, 530 / WH)                       # celular escondido atrás da cafeteira
TELA_FOTO = (1694 / WW, 756 / WH)                   # celular na mão do Outro, na foto (fora do rosto)


def LEO_COSTAS(**kw):
    """o Léo (uniforme branco) sentado de costas, na cadeira do Outro"""
    base = dict(spec=LEO, x=OUTRO_X, y=OUTRO_Y, h=720, keys=[(0, "sit")], costas=True, corte_y=bgs.CP_OUTRO[1] + 12,
                bob=[("V", 4.0)])
    base.update(kw)
    return base


def MAE_SENTADA(**kw):
    """mãe de frente, sentada atrás da mesa, olhando pro Outro; boca mexe quando ela fala"""
    base = dict(spec=MAE, x=MAE_X, y=MAE_Y, h=600, keys=[(0, "sit")], look=0.7, mood="happy", talk_voice="M",
                bob=[("O", 2.0), ("M", 3.5)])
    base.update(kw)
    return base


def OUTRO_SENTADO(**kw):
    """o Outro: igual ao Léo, de moletom cinza, sentado DE COSTAS pra câmera; a cabeça mexe quando ele fala"""
    base = dict(spec=OUTRO, x=OUTRO_X, y=OUTRO_Y, h=720, keys=[(0, "sit")], costas=True, corte_y=bgs.CP_OUTRO[1] + 12,
                bob=[("O", 4.0)])
    base.update(kw)
    return base


def COZINHA(mae=None, outro=None):
    """ordem de profundidade: mãe -> mesa -> Outro -> cadeira do Outro"""
    return [mae or MAE_SENTADA(), dict(layer="cp_mesa"), outro or OUTRO_SENTADO(), dict(layer="cp_cadeira")]


# ------------------------------------------------------------------ roteiro completo (roteiro_vigia.md)
# texto das falas = roteiro .md (com / e **): / vira respiro; **ênfase** só quebra a frase onde o roteiro já tem pausa escrita
SHOTS = [
    # ================= GANCHO
    dict(bg="corredor_casa", segs=[("N", "Você chega em casa duas horas mais cedo. / A professora faltou.")],
         cam=(1.1, 1.2, (0.38, 0.55), (0.4, 0.55)), tensao=0.3,
         actors=[ACT(LEO, 0.2, G_CC, 620, [(0, "stand")], look=0.6, mood="calm")],
         sfx=["click@0.1", "creak@0.25"]),
    dict(bg="corredor_casa", segs=[("N", "Você abre a porta devagar, pra fazer surpresa... / e da cozinha vem uma risada."),
                                   ("PAUSE", 0.2), ("M", "[laughs] Hahaha!"), ("O", "[laughs] Hahaha!")],
         cam=(1.2, 1.55, (0.42, 0.55), (0.58, 0.48)), tensao=0.5,
         actors=[ACT(LEO, 0.2, G_CC, 620, [(0, "stand")], look=0.8, mood="smirk", walk=(0.2, "w:surpresa", 0.2, 0.42),
                     mood2=("w:risada", "worried"))],
         sfx=["steps@0.2~w:surpresa"]),
    dict(bg="corredor_casa", segs=[("N", "A risada da sua mãe. / E a **sua**.")], hold=0.6,
         cam=(2.0, 2.3, (0.42, 0.52), (0.42, 0.51)), tensao=0.75, punch=["w:sua"], red_flash="w:sua", music_off=True,
         actors=[ACT(LEO, 0.42, G_CC, 620, [(0, "stand")], look=0.8, mood="terrified")],
         sfx=["sting@w:sua", "boom@w:sua"]),
    dict(title=True, dur=2.3, sfx=["boom"], tensao=0.6),

    # ================= CAPÍTULO UM — A COZINHA
    dict(bg="corredor_casa", chapter=("CAPÍTULO UM", "A COZINHA"), segs=[("N", "Você fica parado no corredor, de mochila nas costas.")],
         cam=(1.25, 1.35, (0.48, 0.55), (0.5, 0.55)), tensao=0.5, vulto=None,
         actors=[ACT(LEO, 0.42, G_CC, 620, [(0, "stand")], look=0.9, mood="worried")]),
    dict(bg="cozinha_porta",
         segs=[("N", "Lá dentro, alguém conta pra sua mãe como foi o seu dia. / A prova de matemática. / A briga do Caio com a namorada.")],
         cam=(1.05, 1.15, (0.5, 0.5), (0.53, 0.52)), tensao=0.5, actors=COZINHA()),
    dict(bg="cozinha_porta",
         segs=[("N", "É a sua voz. / O seu jeito de falar. / Até o “tipo assim” que você fala toda hora.")],
         cam=(1.3, 1.6, (0.55, 0.52), (0.63, 0.56)), tensao=0.6, actors=COZINHA()),
    dict(bg="cozinha_porta",
         segs=[("O", "E, mãe... / lembra do vaso da vó que quebrou quando eu tinha sete anos? / Fui eu. / Eu escondi os cacos atrás da geladeira.")],
         cam=(1.25, 1.35, (0.55, 0.53), (0.57, 0.54)), tensao=0.6,
         actors=COZINHA(mae=MAE_SENTADA(moods=[("w:Fui", "worried"), ("w:geladeira+0.3", "happy")]))),
    dict(bg="corredor_casa", segs=[("N", "Você nunca contou isso pra ninguém. / **Ninguém**.")], hold=0.4,
         cam=(2.0, 2.2, (0.42, 0.52), (0.42, 0.51)), tensao=0.75, punch=["w:Ninguém"],
         actors=[ACT(LEO, 0.42, G_CC, 620, [(0, "stand")], look=0.9, mood="terrified")],
         sfx=["heartbeat"]),
    dict(bg="cozinha_porta",
         segs=[("M", "Ai, filho... / eu sempre soube."), ("PAUSE", 0.3), ("M", "[laughs] Hahaha!"),
               ("N", "Ela ri. / Ela ri de um jeito que você não vê faz tempo.")],
         cam=(1.3, 1.45, (0.46, 0.5), (0.47, 0.49)), tensao=0.55,
         actors=COZINHA(mae=MAE_SENTADA(keys=[(0, "sit"), ("w:soube+0.3", "laugh"), ("w:Ela", "sit")],
                                        moods=[("w:soube+0.3", "laugh"), ("w:Ela+1.2", "happy")]))),
    dict(bg="cozinha_porta",
         segs=[("N", "Você se inclina um pouco. / Quem tá sentado de costas pra você usa um moletom cinza. / O **seu** moletom.")],
         cam=(1.15, 2.1, (0.55, 0.52), COSTAS_C), tensao=0.7, punch=["w:seu"],
         actors=COZINHA(), sfx=["sting@w:seu"]),
    dict(bg="corredor_casa", music_off=True, segs=[("N", "O chão range debaixo do seu pé."), ("PAUSE", 1.0), ("N", "A conversa para.")],
         cam=(1.6, 1.8, (0.42, 0.55), (0.42, 0.54)), tensao=0.85,
         actors=[ACT(LEO, 0.42, G_CC, 620, [(0, "stand"), ("w:range", "flinch")], look=0.9, mood="terrified")],
         sfx=["creak@w:range"]),
    dict(bg="cozinha_porta", music_off=True,
         segs=[("O", "Mãe... / acho que eu deixei a porta aberta.")], hold=1.1,
         cam=(1.35, 1.55, (0.6, 0.52), (0.64, 0.5)), tensao=0.95,
         actors=COZINHA(mae=MAE_SENTADA(moods=[("w:porta", "worried")], look=0.7),
                        outro=OUTRO_SENTADO(keys=[(0, "sit"), ("end-0.7", "stand")], levanta=("end-0.9", 170))),
         sfx=["creak@end-0.9"]),
    dict(bg="corredor_casa", segs=[("N", "A cadeira arrasta. / Passos vindo pro corredor. / E você corre.")],
         cam=(1.15, 1.25, (0.45, 0.52), (0.4, 0.52)), tensao=1.0, vulto="w:Passos",
         actors=[ACT(LEO, 0.42, G_CC, 620, [(0, "flinch"), ("w:corre-0.2", "run")], look=-0.8, mood="terrified",
                     walk=("w:corre", "end", 0.42, -0.2))],
         sfx=["creak@w:arrasta", "steps@w:Passos~w:corre", "steps@w:corre~end", "hit@w:corre"]),

    # ================= CAPÍTULO DOIS — A FOTO
    dict(bg="escada_incendio", chapter=("CAPÍTULO DOIS", "A FOTO"), tensao=0.6,
         segs=[("N", "Você para na escada de incêndio, sem ar, e manda mensagem.")], hold=0.8,
         cam=(1.2, 1.3, (0.36, 0.6), (0.34, 0.62)),
         actors=[ACT(LEO, 600 / WW, ES_Y, 600, [(0, "phone")], prop="phone", look=0.4, mood="terrified")],
         chat=dict(t0="w:manda", titulo="Mãe", msgs=[(">mãe quem tá aí com vc??", "w:mensagem")]),
         sfx=["heartbeat", "plim@w:mensagem"]),
    dict(bg="escada_incendio", tensao=0.65, segs=[("N", "Ela responde com uma foto.")], hold=2.4,
         cam=(1.3, 1.35, (0.34, 0.62), (0.33, 0.62)),
         actors=[ACT(LEO, 600 / WW, ES_Y, 600, [(0, "phone")], prop="phone", look=0.4, mood="worried")],
         chat=dict(t0=0, titulo="Mãe", msgs=[(">mãe quem tá aí com vc??", 0), ("[FOTO]", "w:foto"),
                                             ("vc ué kkkk para de mexer no celular na mesa", "end-2.2")]),
         sfx=["plim@w:foto", "plim@end-2.2"]),
    dict(bg="foto_cozinha", tensao=0.75, punch=["w:sua"],
         segs=[("N", "Na foto, o Outro tá segurando um celular. / E na tela dele, dá pra ler. / É a **sua** mensagem.")],
         cam=(1.15, 3.6, (0.52, 0.5), TELA_FOTO), sfx=["sting@w:sua"]),
    dict(bg="foto_cozinha", tensao=0.8, punch=["w:seu"],
         segs=[("N", "Ele tá lendo a sua conversa. / Do **seu** celular.")],
         cam=(2.2, 2.6, (1560 / WW, 0.48), (1560 / WW, 0.47))),
    dict(bg="escada_incendio", tensao=0.9, music_off=True, red_flash="w:mão", hold=0.6,
         segs=[("N", "E o seu celular... / tá aqui. / Na sua mão.")],
         cam=(1.9, 2.2, (0.27, 0.62), (0.27, 0.63)),
         actors=[ACT(LEO, 600 / WW, ES_Y, 600, [(0, "phone")], prop="phone", look=0.0, mood="terrified")],
         sfx=["sting@w:mão", "boom@w:mão"]),

    # ================= CAPÍTULO TRÊS — OS DIAS
    dict(bg="corredor_casa", chapter=("CAPÍTULO TRÊS", "OS DIAS"), tensao=0.35,
         segs=[("N", "Você só volta pra casa no horário de sempre. / A cozinha tá vazia. / A sua mãe te abraça.")],
         cam=(1.1, 1.25, (0.38, 0.55), (0.36, 0.55)),
         actors=[ACT(LEO, 0.22, G_CC, 620, [(0, "stand"), ("w:abraça", "hug")], look=0.6, mood="worried"),
                 ACT(MAE, 0.6, G_CC, 640, [(0, "stand"), ("w:abraça", "hug")], look=-0.6, mood="happy",
                     walk=("w:vazia", "w:abraça", 0.6, 0.34))],
         sfx=["click@0.1", "steps@w:vazia~w:abraça"]),
    dict(bg="corredor_casa", tensao=0.45,
         segs=[("M", "Chegou mais cedo hoje, né? / Que conversa boa que a gente teve, filho.")],
         cam=(1.35, 1.45, (0.3, 0.52), (0.31, 0.52)),
         actors=[ACT(LEO, 0.22, G_CC, 620, [(0, "stand")], look=0.6, mood="worried", mood2=("w:conversa", "terrified")),
                 ACT(MAE, 0.34, G_CC, 640, [(0, "stand")], look=-0.6, mood="happy", talk_voice="M")]),
    dict(bg="corredor_casa", tensao=0.5, segs=[("N", "Você não responde. / Não sabe o que responder.")],
         cam=(2.0, 2.15, (0.22, 0.5), (0.22, 0.5)),
         actors=[ACT(LEO, 0.22, G_CC, 620, [(0, "stand")], look=0.6, mood="worried"),
                 ACT(MAE, 0.34, G_CC, 640, [(0, "stand")], look=-0.6, mood="happy")]),
    dict(bg="quarto_leo", tensao=0.45,
         segs=[("N", "E aí começa. / Ele aparece nos pedaços da sua vida em que você não tá.")],
         cam=(1.1, 1.25, (0.42, 0.52), (0.36, 0.55)),
         actors=[ACT(LEO, 700 / WW, QL_Y, 600, [(0, "sit")], look=0.3, mood="sad"), dict(layer="ql_coberta")]),
    dict(bg="quarto_leo", tensao=0.5,
         segs=[("N", "Você falta na escola com febre... / e o Caio manda mensagem: “você tava muito engraçado hoje no ônibus”.")],
         hold=1.0, cam=(1.3, 1.35, (0.36, 0.56), (0.35, 0.56)),
         actors=[ACT(LEO, 700 / WW, QL_Y, 600, [(0, "phone")], prop="phone", look=0.3, mood="sad",
                     mood2=("w:engraçado", "terrified")), dict(layer="ql_coberta")],
         chat=dict(t0="w:Caio", titulo="Caio", msgs=[("você tava muito engraçado hoje no ônibus kkkkk", "w:mensagem")]),
         sfx=["plim@w:mensagem"]),
    dict(bg="quarto_arrumado", luz="manha", tensao=0.45,
         segs=[("N", "O seu quarto amanhece arrumado. / A sua nota de matemática sobe.")], hold=0.8,
         cam=(1.15, 1.2, (0.42, 0.55), (0.4, 0.55)),
         actors=[ACT(LEO, 0.3, 1180 / WH, 620, [(0, "stand"), ("w:arrumado", "shrug")], look=0.5, mood="worried")],
         papel=dict(t0="w:nota", titulo="BOLETIM", linhas=[("Português", "7,0"), ("Matemática", "9,5"), ("História", "8,0")],
                    destaque=1), sfx=["whoosh@w:nota"]),
    dict(bg="quarto_arrumado", luz="manha", tensao=0.55,
         segs=[("N", "Tem mensagem enviada pra sua mãe que você nunca escreveu. / “Te amo, mãe. Obrigado por tudo.”")], hold=0.8,
         cam=(1.3, 1.4, (0.36, 0.55), (0.34, 0.55)),
         actors=[ACT(LEO, 0.3, 1180 / WH, 620, [(0, "phone")], prop="phone", look=0.4, mood="worried",
                     mood2=("w:Te", "terrified"))],
         chat=dict(t0="w:mensagem", titulo="Mãe", msgs=[(">Te amo, mãe. Obrigado por tudo.", "w:Te"),
                                                       ("também te amo, filho!!", "end-0.6")])),
    dict(bg="cozinha_porta", tensao=0.4, segs=[("M", "Você tá tão diferente, filho. / No bom sentido.")],
         cam=(1.3, 1.4, (0.5, 0.52), (0.5, 0.52)), actors=COZINHA(outro=LEO_COSTAS())),
    dict(bg="cozinha_porta", tensao=0.5,
         segs=[("N", "Você tenta contar. / Senta na frente dela e fala tudo. / A voz, a cozinha, a foto.")],
         cam=(1.1, 1.25, (0.52, 0.52), (0.55, 0.53)),
         actors=COZINHA(mae=MAE_SENTADA(mood="calm"), outro=LEO_COSTAS(bob=[("N", 3.0)]))),
    dict(bg="cozinha_reversa", tensao=0.55, segs=[("V", "Mãe, tem alguém se passando por mim.")], hold=0.4,
         cam=(1.45, 1.55, (0.5, 0.5), (0.5, 0.5)),
         actors=[ACT(LEO, 1150 / WW, CR_Y, 640, [(0, "sit")], look=0.0, mood="worried", talk_voice="V"),
                 dict(layer="cr_mesa")]),
    dict(bg="cozinha_porta", tensao=0.6, segs=[("N", "Ela sorri. / Um sorriso cansado, de quem já sabia.")],
         cam=(1.7, 1.85, (0.44, 0.48), (0.44, 0.48)),
         actors=COZINHA(mae=MAE_SENTADA(mood="calm", eyes_slow=True), outro=LEO_COSTAS())),
    dict(bg="cozinha_porta", tensao=0.6,
         segs=[("M", "Você me avisou que ia falar isso, filho. / Ontem, aqui na cozinha. / Disse que andava tendo uns pesadelos... / e que eu não precisava me preocupar.")],
         cam=(1.6, 1.75, (0.46, 0.49), (0.45, 0.49)),
         actors=COZINHA(mae=MAE_SENTADA(mood="calm"), outro=LEO_COSTAS())),
    dict(bg="cozinha_reversa", tensao=0.8, punch=["w:antes"], red_flash="w:antes",
         segs=[("N", "Ele chegou **antes** de você. / Até no seu pedido de ajuda.")],
         cam=(1.9, 2.1, (0.5, 0.47), (0.5, 0.46)),
         actors=[ACT(LEO, 1150 / WW, CR_Y, 640, [(0, "sit")], look=0.0, mood="terrified"), dict(layer="cr_mesa")],
         sfx=["sting@w:antes"]),
    dict(bg="corredor_casa", dark=0.55, luz="noite", tensao=0.7,
         segs=[("N", "Naquela noite, você acorda às três da manhã com um barulho na cozinha. / Vai até lá descalço.")],
         cam=(1.15, 1.4, (0.36, 0.55), (0.46, 0.55)),
         actors=[ACT(LEO, 0.16, G_CC, 620, [(0, "stand")], look=0.8, mood="worried", walk=("w:Vai", "end", 0.16, 0.36))],
         sfx=["hit@w:barulho", "steps@w:Vai~end"]),
    dict(bg="cozinha_porta", dark=0.62, geladeira=True, noite_janela=True, tensao=0.85, vapor="w:quente",
         segs=[("N", "A cozinha tá vazia. / A geladeira, aberta. / A cadeira, ainda **quente**.")], hold=0.6,
         cam=(1.05, 2.0, (0.55, 0.5), COSTAS_C), punch=["w:quente"],
         actors=[dict(layer="cp_mesa"), dict(layer="cp_cadeira")], sfx=["hum", "sting@w:quente"]),
    dict(bg="cozinha_porta", rec=True, tensao=0.55,
         segs=[("N", "No dia seguinte, você deixa o celular gravando na cozinha, escondido atrás do pote de café.")],
         cam=(1.6, 2.6, (0.55, 0.47), COFRE)),
    dict(bg="quarto_arrumado", luz="manha", tensao=0.7,
         segs=[("N", "De manhã, você escuta. / Três e dez da madrugada. / A sua mãe tá dormindo. / E alguém tá na cozinha, **treinando**.")],
         cam=(1.3, 1.4, (0.36, 0.55), (0.34, 0.55)), punch=["w:treinando"],
         actors=[ACT(LEO, 0.3, 1180 / WH, 620, [(0, "phone")], prop="phone", look=0.4, mood="worried",
                     mood2=("w:treinando", "terrified"))],
         gravacao=dict(t0="w:escuta", hora="03:10")),
    dict(bg="cozinha_porta", dark=0.62, geladeira=True, noite_janela=True, tensao=0.85, red_pulse=True,
         segs=[("O", "Oi, mãe. / Oi, **mãe**. / Oi, mãe...")], hold=0.5,
         cam=(1.35, 1.6, (0.66, 0.5), (0.7, 0.48)),
         actors=[ACT(OUTRO, 1680 / WW, 900 / WH, 560, [(0, "stand")], costas=True, bob=[("O", 4.0)]), dict(layer="cp_mesa")],
         gravacao=dict(t0=0, hora="03:10", x=0.2)),
    dict(bg="cozinha_porta", dark=0.62, geladeira=True, noite_janela=True, tensao=0.85,
         segs=[("N", "Do mesmo jeito. Mil vezes. / Até ficar perfeito."), ("N", "E aí ele treina a voz dela também.")],
         cam=(1.6, 2.0, (0.7, 0.48), (0.72, 0.45)),
         actors=[ACT(OUTRO, 1680 / WW, 900 / WH, 560, [(0, "stand")], costas=True), dict(layer="cp_mesa")]),
    dict(bg="cozinha_porta", dark=0.62, geladeira=True, noite_janela=True, tensao=1.0, red_pulse=True, music_off=True,
         segs=[("Q", "Ai, filho... / eu sempre soube.")], hold=1.0,
         cam=(2.0, 2.5, (0.72, 0.45), (0.73, 0.43)),
         actors=[ACT(OUTRO, 1680 / WW, 900 / WH, 560, [(0, "stand")], costas=True, bob=[("Q", 4.0)]), dict(layer="cp_mesa")],
         gravacao=dict(t0=0, hora="03:10", x=0.2), sfx=["sting@end-0.8"]),

    # ================= CAPÍTULO QUATRO — A VIZINHA
    dict(bg="corredor_predio", chapter=("CAPÍTULO QUATRO", "A VIZINHA"), tensao=0.4,
         segs=[("N", "A Dona Lurdes, do 702, mora no prédio faz quarenta anos. / Ela te para no corredor.")],
         cam=(1.1, 1.3, (0.6, 0.55), (0.52, 0.55)),
         actors=[ACT(LURDES, 0.45, G_PR, 560, [(0, "stand")], look=0.6, mood="calm"),
                 ACT(LEO, 0.8, G_PR, 620, [(0, "stand"), ("w:para", "stand")], look=-0.6, mood="calm",
                     walk=(0.3, "w:para", 0.84, 0.6), mood2=("w:para", "worried"))],
         sfx=["steps@0.3~w:para"]),
    dict(bg="corredor_702", tensao=0.55, segs=[("L", "Ele já tá aprendendo você, né, menino?")], hold=0.5,
         cam=(1.4, 1.5, (0.43, 0.48), (0.43, 0.47)),
         actors=[ACT(HOMEM, bgs.C7_HOMEM[0] / WW, C7_Y, 330, [(0, "sit")], costas=True, escuro=0.35),
                 dict(layer="c7_poltrona"),
                 ACT(LURDES, 960 / WW, G_C7, 600, [(0, "stand")], look=0.0, mood="calm", talk_voice="L", eyes_slow=True),
                 dict(layer="c7_corrente")]),
    dict(bg="corredor_predio", tensao=0.55, segs=[("N", "Você não falou nada. / Ela sabe mesmo assim.")],
         cam=(2.0, 2.1, (0.6, 0.5), (0.6, 0.5)),
         actors=[ACT(LURDES, 0.45, G_PR, 560, [(0, "stand")], look=0.6, mood="calm"),
                 ACT(LEO, 0.6, G_PR, 620, [(0, "stand")], look=-0.6, mood="worried")]),
    dict(bg="corredor_702", tensao=0.6,
         segs=[("L", "Ele só aparece onde você não tá. / No pedaço da vida que você deixa vazio.")],
         cam=(1.5, 1.6, (0.43, 0.47), (0.43, 0.46)),
         actors=[ACT(HOMEM, bgs.C7_HOMEM[0] / WW, C7_Y, 330, [(0, "sit")], costas=True, escuro=0.35),
                 dict(layer="c7_poltrona"),
                 ACT(LURDES, 960 / WW, G_C7, 600, [(0, "stand")], look=0.0, mood="calm", talk_voice="L", eyes_slow=True),
                 dict(layer="c7_corrente")]),
    dict(bg="corredor_702", tensao=0.65,
         segs=[("L", "Ele aprende a voz. / Depois o lugar na mesa. / Depois o jeito de ser amado.")],
         cam=(1.6, 1.85, (0.42, 0.46), (0.42, 0.44)),
         actors=[ACT(HOMEM, bgs.C7_HOMEM[0] / WW, C7_Y, 330, [(0, "sit")], costas=True, escuro=0.35),
                 dict(layer="c7_poltrona"),
                 ACT(LURDES, 960 / WW, G_C7, 600, [(0, "stand")], look=0.0, mood="calm", talk_voice="L", eyes_slow=True),
                 dict(layer="c7_corrente")]),
    dict(bg="corredor_702", tensao=0.8, punch=["w:melhor"],
         segs=[("L", "E um dia ele fica **melhor** que você. / Aí a casa escolhe.")], hold=0.4,
         cam=(2.1, 2.3, (0.42, 0.42), (0.42, 0.41)),
         actors=[ACT(LURDES, 960 / WW, G_C7, 600, [(0, "stand")], look=0.0, mood="calm", talk_voice="L", noblink=True),
                 dict(layer="c7_corrente")], sfx=["sting@w:melhor"]),
    dict(bg="corredor_702", tensao=0.7,
         segs=[("N", "Atrás dela, no fundo do apartamento, tem um homem sentado de costas, vendo TV.")],
         cam=(1.4, 2.6, (0.43, 0.47), (bgs.C7_HOMEM[0] / WW, 0.6)),
         actors=[ACT(HOMEM, bgs.C7_HOMEM[0] / WW, C7_Y, 330, [(0, "sit")], costas=True, escuro=0.25),
                 dict(layer="c7_poltrona"),
                 ACT(LURDES, 960 / WW, G_C7, 600, [(0, "stand")], look=0.0, mood="calm", eyes_slow=True),
                 dict(layer="c7_corrente")], sfx=["static@0~end"]),
    dict(bg="corredor_702", tensao=0.7, segs=[("L", "O meu filho também chegou cedo, um dia. / Faz trinta anos.")], hold=0.5,
         cam=(1.9, 2.0, (0.42, 0.43), (0.42, 0.43)),
         actors=[ACT(LURDES, 960 / WW, G_C7, 600, [(0, "stand")], look=0.0, mood="sad", talk_voice="L"),
                 dict(layer="c7_corrente")]),
    dict(bg="sala_702", tensao=0.95, red_flash="w:nada", punch=["w:nada"], music_off=True,
         segs=[("N", "O homem vira o rosto. / Ele não envelheceu **nada**.")], hold=0.8,
         cam=(1.3, 1.6, (0.5, 0.45), (0.5, 0.42)),
         actors=[ACT(HOMEM, bgs.S7_HOMEM[0] / WW, S7_Y, 700, [(0, "sit")], costas_ate="w:rosto", look=0.0, mood="calm",
                     noblink=True), dict(layer="s7_poltrona")],
         sfx=["sting@w:rosto", "boom@w:nada"]),
    dict(bg="corredor_predio", tensao=0.9, apaga="w:apaga", music_off=True,
         segs=[("N", "A Dona Lurdes fecha a porta. / E a luz do corredor apaga.")], hold=1.0,
         cam=(1.5, 1.6, (0.55, 0.52), (0.56, 0.52)),
         actors=[ACT(LEO, 0.6, G_PR, 620, [(0, "stand"), ("w:fecha", "flinch")], look=-0.6, mood="terrified")],
         sfx=["hit@w:fecha", "lock@w:fecha+0.3", "click@w:apaga"]),

    # ================= CAPÍTULO CINCO — O JANTAR
    dict(bg="corredor_casa", dark=0.3, chapter=("CAPÍTULO CINCO", "O JANTAR"), tensao=0.5,
         segs=[("N", "Uma semana depois, você chega na hora de sempre. / E ele não vai embora.")],
         cam=(1.1, 1.3, (0.36, 0.55), (0.42, 0.55)),
         actors=[ACT(LEO, 0.2, G_CC, 620, [(0, "stand")], look=0.8, mood="worried", walk=(0.4, "w:sempre+0.6", 0.2, 0.34))],
         sfx=["click@0.1", "steps@0.4~w:sempre+0.6"]),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.6,
         segs=[("N", "Ele tá sentado no seu lugar. / De moletom cinza. / Comendo a comida que você gosta.")],
         cam=(1.05, 1.3, (0.5, 0.5), (0.6, 0.55)), actors=COZINHA()),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.7,
         segs=[("N", "Ele te olha e fala, com a sua voz, bem calmo:")],
         cam=(1.4, 1.6, (0.62, 0.52), (0.64, 0.52)),
         actors=COZINHA(outro=OUTRO_SENTADO(keys=[(0, "sit")], bob=[("N", 1.5)]))),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.8, segs=[("O", "Mãe... / quem é esse?")], hold=0.5,
         cam=(1.5, 1.6, (0.55, 0.5), (0.55, 0.5)),
         actors=COZINHA(mae=MAE_SENTADA(moods=[("w:esse", "worried")], looks=[("w:esse", 0.0)]))),
    dict(bg="cozinha_reversa", tensao=0.85, segs=[("V", "Mãe, sou **eu**!")], punch=["w:eu"], hold=0.3,
         cam=(1.5, 1.6, (0.5, 0.45), (0.5, 0.44)),
         actors=[ACT(LEO, 0.5, G_CR, 700, [(0, "hands_up")], look=0.0, mood="terrified", talk_voice="V"), dict(layer="cr_mesa")]),
    dict(bg="cozinha_reversa", tensao=0.85, segs=[("N", "Mas sai igual. / A mesma voz. / Só que a sua treme.")],
         cam=(2.0, 2.2, (0.5, 0.4), (0.5, 0.39)),
         actors=[ACT(LEO, 0.5, G_CR, 700, [(0, "stand")], look=0.0, mood="terrified"), dict(layer="cr_mesa")]),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.8,
         segs=[("N", "A sua mãe olha pra um. / Olha pro outro. / E faz a pergunta que só o filho dela saberia.")],
         cam=(1.5, 1.7, (0.47, 0.5), (0.46, 0.49)),
         actors=COZINHA(mae=MAE_SENTADA(mood="worried", look=0.0, looks=[("w:outro", 0.7), ("w:pergunta", 0.0)]))),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.9, music_off=True,
         segs=[("M", "Qual era o nome do nosso primeiro cachorro?")], hold=1.4,
         cam=(1.9, 2.1, (0.44, 0.47), (0.44, 0.47)),
         actors=COZINHA(mae=MAE_SENTADA(mood="worried", look=0.0))),
    dict(bg="cozinha_reversa", tensao=0.9, punch=["w:lembra"], segs=[("N", "Você tinha três anos. / Você **não lembra**.")],
         cam=(2.1, 2.3, (0.5, 0.39), (0.5, 0.38)),
         actors=[ACT(LEO, 0.5, G_CR, 700, [(0, "stand")], look=0.0, mood="terrified"), dict(layer="cr_mesa")],
         sfx=["heartbeat"]),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.85,
         segs=[("O", "O Pipoca. / Ele dormia no meu pé. / E sumiu num dia de chuva.")],
         cam=(1.4, 1.6, (0.56, 0.52), (0.55, 0.51)),
         actors=COZINHA(mae=MAE_SENTADA(mood="worried", moods=[("w:dormia", "sad")]))),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.85,
         segs=[("N", "A sua mãe cobre a boca com a mão. / Os olhos dela enchem d'água.")],
         cam=(1.9, 2.1, (0.44, 0.47), (0.44, 0.47)),
         actors=COZINHA(mae=MAE_SENTADA(mood="sad", keys=[(0, "sit"), ("w:cobre", "cobre_boca")]))),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.9, segs=[("N", "Ela olha pra você. / E pergunta, com medo:")],
         cam=(1.7, 1.9, (0.45, 0.48), (0.44, 0.47)),
         actors=COZINHA(mae=MAE_SENTADA(mood="sad", look=0.7, looks=[("w:olha", 0.0)], moods=[("w:medo", "scared")]))),
    dict(bg="cozinha_porta", noite_janela=True, tensao=1.0, music_off=True, punch=["w:você"], red_flash="w:você",
         segs=[("M", "Quem é **você**?")], hold=1.6,
         cam=(2.2, 2.5, (0.44, 0.46), (0.44, 0.45)),
         actors=COZINHA(mae=MAE_SENTADA(mood="scared", look=0.0)), sfx=["sting@w:você", "boom@w:você"]),
    dict(bg="cozinha_porta", noite_janela=True, tensao=0.8, segs=[("N", "O Outro se levanta.")], hold=0.6,
         cam=(1.4, 1.6, (0.58, 0.52), (0.62, 0.48)),
         actors=COZINHA(mae=MAE_SENTADA(mood="scared", look=0.7),
                        outro=OUTRO_SENTADO(keys=[(0, "sit"), ("w:levanta", "stand")], levanta=("w:levanta-0.2", 170))),
         sfx=["creak@w:levanta"]),
    dict(bg="cozinha_reversa", tensao=0.85,
         segs=[("N", "Põe a mão no seu ombro, com carinho."), ("O", "Pode deixar, mãe. / Eu levo ele lá fora.")],
         cam=(1.3, 1.5, (0.58, 0.45), (0.56, 0.44)),
         actors=[ACT(LEO, 0.5, G_CR, 700, [(0, "stand")], look=0.6, mood="terrified"), dict(layer="cr_mesa"),
                 ACT(OUTRO, 0.86, 1.2, 980, [(0, "stand"), ("w:ombro-0.3", "reach")], costas=True, bob=[("O", 3.0)],
                     walk=(0.2, "w:ombro-0.3", 0.9, 0.64))],
         sfx=["steps@0.2~w:ombro-0.3"]),
    dict(bg="corredor_predio", porta_pr=(703, "w:fecha"), tensao=0.85,
         segs=[("N", "A porta fecha atrás de você."), ("M", "[laughs] Hahaha!"),
               ("N", "Do lado de dentro, a sua mãe ri. / E ele ri **junto**."), ("O", "[laughs] Hahaha!")],
         cam=(1.4, 1.55, (0.72, 0.52), (0.72, 0.52)),
         actors=[ACT(LEO, 0.66, G_PR, 620, [(0, "flinch"), ("w:fecha+0.4", "stand")], look=0.6, mood="terrified",
                     mood2=("w:junto", "sad"))],
         sfx=["hit@w:fecha", "lock@w:fecha+0.4"]),
    dict(bg="corredor_predio", tensao=0.9, apaga="w:apaga", music_off=True,
         segs=[("N", "E do lado de fora... / a luz do corredor apaga.")], hold=1.4,
         cam=(1.6, 1.9, (0.66, 0.5), (0.66, 0.48)),
         actors=[ACT(LEO, 0.66, G_PR, 620, [(0, "stand")], look=0.0, mood="sad")], sfx=["click@w:apaga"]),

    # ================= CTA
    dict(bg="corredor_casa", cta=True, pergunta="COMO VOCÊ PROVARIA QUE É VOCÊ?", end_fade=True, tensao=0.5,
         segs=[("N", "E você? / Como provaria que você é você? / Comenta aqui... e segue o Caso Assombrado pra ver a parte dois.")],
         cam=(1.0, 1.0, (0.5, 0.5), (0.5, 0.5)),
         actors=[ACT(LEO, 0.36, G_CC, 620, [(0, "stand")], look=0.0, mood="worried"),
                 ACT(OUTRO, 0.6, G_CC, 620, [(0, "stand")], look=0.0, mood="calm", noblink=True)]),
]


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
    mp3, js, wav = (os.path.join(BUILD, f"el_{key}.{e}") for e in ("mp3", "json", "wav"))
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
    mp3, js, wav = (os.path.join(BUILD, f"vo_{key}.{e}") for e in ("mp3", "json", "wav"))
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
    paste_center(fr, _cache["clockbox"], cxk, 300, k, 0.9 + 0.1 * k)
    paste_center(fr, text_img(txt, font("Bold", 150), (255, 50, 40), shadow=False, glow=(255, 30, 20)), cxk, 310, k * flick, 0.9 + 0.1 * k)


def slam(fr, sh, t):
    y = 260
    for word, c, col in sh["slam"]:
        tc = cue(sh, c)
        if t >= tc:
            u = ease((t - tc) / 0.14)
            paste_center(fr, text_img(word, font("Black", 140), col, glow=(255, 20, 20) if col == RED else None), OW / 2, y, u, 1.5 - 0.5 * u)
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
    a = (np.clip((d - 0.55) / 0.6, 0, 1) * 238).astype(np.uint8)
    ov = Image.new("RGBA", (OW, OH), (2, 2, 6, 0))
    ov.putalpha(Image.fromarray(a))
    fr.alpha_composite(ov)


def monitors_overlay(world, sh, t):
    """câmeras de segurança vivas: linha de varredura, relógio e chiado"""
    d = ImageDraw.Draw(world)
    f = ImageFont.truetype(WINF + "consola.ttf", 13)
    base_s = sh.get("mon_clock", 22 * 3600 + 1 * 60) + t
    hh, mm, ss = int(base_s // 3600) % 24, int(base_s % 3600 // 60), int(base_s % 60)
    for i in bgs.MON_ON:
        x0, y0, x1, y1 = bgs.mon_rect(i)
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
    eyes = "closed" if ((t + seed * 0.41) % blink_every) < 0.11 and not a.get("noblink") else "open"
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
        Hm = bgs.MANEQUIM[2]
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
    mx, my, _ = bgs.MANEQUIM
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
        a, b = bgs.esc_point(u, -1), bgs.esc_point(u, 1)
        d.line((a, b), fill=(34, 34, 38, 255), width=7)
        a2, b2 = bgs.esc_point(u + 0.006, -1), bgs.esc_point(u + 0.006, 1)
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
            x, y = bgs.esc_point(u, side)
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
    x0, y0, x1, y1 = bgs.GLASS
    xe = x0 + (x1 - x0) * k
    d = ImageDraw.Draw(world)
    d.rectangle((x0 - 10, y0 - 20, xe + 10, y1 + 10), fill=(70, 32, 34, 255))
    for xx in np.arange(x0, xe, 46):
        d.line((xx, y0 - 20, xx, y1 + 10), fill=(46, 20, 22, 255), width=14)
        d.line((xx + 20, y0 - 20, xx + 20, y1 + 10), fill=(92, 44, 46, 255), width=6)
    d.rectangle((x0 - 30, y0 - 40, x1 + 30, y0 - 16), fill=(40, 40, 44, 255), outline=(10, 8, 8, 255), width=4)


def radio_overlay(world, sh, t):
    """visor do rádio aceso; pisca forte enquanto a voz (X) fala"""
    x, y = bgs.RADIO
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
        for cx, base, s, r in bgs.CARS:
            w, h = 300 * s, 180 * s
            hx, hy = cx - w * 0.12, base - h * 0.8
            for sx in (-1, 1):
                e = max(3.0, w * 0.022)
                d.ellipse((hx + sx * w * 0.03 - e, hy - e, hx + sx * w * 0.03 + e, hy + e), fill=(230, 236, 210, int(230 * k)))
    if cfg.get("t0") is None:
        return
    t0 = cue(sh, cfg["t0"])
    ordem = sorted(range(len(bgs.CARS)), key=lambda i: (bgs.CARS[i][3], bgs.CARS[i][0]))
    for n, i in enumerate(ordem):
        ti = t0 + n * cfg.get("cada", 0.16)
        if t < ti:
            continue
        k = ease((t - ti) / 0.15)
        for x, y, r in bgs.headlights(i):
            paste_center(world, glow_sprite(int(r * 5), (255, 244, 210)), x, y, 0.85 * k)
            ImageDraw.Draw(world).ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=(255, 252, 236, int(255 * k)))


def vidro_por_cima(world):
    """porta de vidro da entrada por cima de quem está do lado de fora (reflexo + caixilhos)"""
    x0, y0, x1, y1 = bgs.ENT_DOOR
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
    pos = (bgs.RULE_LINES2 if sh["bg"] == "folha2" else bgs.RULE_LINES)[idx]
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
    x0, y0, x1, y1 = bgs.CASA_DOOR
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
    paste_center(fr, chat_img(cfg.get("titulo", "Mãe"), on, quente), OW * cfg.get("x", 0.74), OH * 0.47 + (1 - k) * 120, k, 0.92 * pop)


def sombra_outro(world, sh, t):
    """sombra de alguém sentado fora de vista (o Outro) na parede da cozinha; mexe a cabeça e o braço quando fala"""
    cfg = sh["sombra"]
    x, y = bgs.CP_SOMBRA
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
    x0, y0, x1, y1 = bgs.CC_COZ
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
    paste_center(fr, _cache[key], OW * cfg.get("x", 0.72), OH * 0.46 + (1 - k) * 140, k, 0.95, -4)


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
    cx, cy = bgs.CP_OUTRO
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
    x0, y0, x1, y1 = bgs.PR_PORTAS[num]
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

# ------------------------------------------------------------------ legendas, título (16:9)
def caption_groups(words):
    """no horizontal cabe mais: até 4 palavras / 26 letras por grupo"""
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
        im = bg_img("corredor_casa").convert("RGB").resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(12))
        _cache["title_bg"] = Image.fromarray((np.asarray(im, np.float32) * 0.32).astype(np.uint8)).convert("RGBA")
    fr = _cache["title_bg"].copy()
    k = ease(t / 0.3) * (1 - ease((t - dur + 0.3) / 0.3))
    # facho de lanterna varrendo atrás do título
    bx = OW * (0.15 + 0.7 * ((t / dur) % 1.0))
    paste_center(fr, glow_sprite(360, (255, 236, 190)), bx, OH * 0.5, 0.22 * k, 1.0)
    box = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bx0, by0, bx1, by1 = 330, 300, OW - 330, 700
    gold = (214, 170, 80)
    bd.rectangle((bx0, by0, bx1, by1), outline=gold + (230,), width=4)
    bd.rectangle((bx0 + 14, by0 + 14, bx1 - 14, by1 - 14), outline=gold + (120,), width=2)
    for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        bd.polygon([(cx_, cy_ - 14), (cx_ + 14, cy_), (cx_, cy_ + 14), (cx_ - 14, cy_)], fill=gold + (255,))
    box.putalpha(box.getchannel("A").point(lambda v: int(v * k)))
    fr.alpha_composite(box)
    s = 1.0 + 0.08 * (1 - ease(t / 0.4))
    paste_center(fr, text_img("E SE VOCÊ OUVISSE A SUA VOZ...", font("ExtraBold", 56), (240, 214, 150), glow=(255, 180, 60)), OW / 2, 400, k, s)
    paste_center(fr, text_img("O OUTRO", font("Black", 170), (255, 60, 40), glow=(255, 40, 20)), OW / 2, 540, k, s)
    paste_center(fr, text_img("...CONVERSANDO COM A SUA MÃE?", font("Bold", 38), (230, 220, 200)), OW / 2, 780, k * 0.9)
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
    tags = []
    camada = Image.new("RGBA", world.size, (0, 0, 0, 0)) if sh.get("vidro") else world
    for i, a in enumerate(sh.get("actors", [])):
        if a.get("layer"):                       # camada fixa do cenário entre os atores (mesa, cadeira)
            if "layer_" + a["layer"] not in _cache:
                _cache["layer_" + a["layer"]] = Image.open(os.path.join(BG, a["layer"] + ".png")).convert("RGBA")
            camada.alpha_composite(_cache["layer_" + a["layer"]])
            continue
        im, x, y, head = actor_frame(sh, a, t, i * 3 + sh["i"])
        tags.append(head)
        if a.get("some") is not None and t >= cue(sh, a["some"]):
            continue
        if a.get("de") is not None and t < cue(sh, a["de"]):
            continue
        if a.get("escuro"):
            arr = np.asarray(im, np.float32).copy()
            arr[..., :3] *= 1 - a["escuro"]
            im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        camada.alpha_composite(im, (int(x), int(y)))
    if camada is not world:                     # do lado de fora: só aparece dentro do vidro da porta
        x0_, y0_, x1_, y1_ = bgs.ENT_DOOR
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
    if sh.get("phone"):
        phone_card(fr, sh, t)
    if sh.get("chat"):
        chat_card(fr, sh, t)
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
    src = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("ep5.py", "rig.py", "chars.py", "cast.py"))
    src = src.split("# === ÁUDIO ===")[0]
    bgsig = str(os.path.getmtime(os.path.join(BG, sh.get("bg", "fachada") + ".png")))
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


GAIN = dict(whoosh=0.26, boom=0.38, hit=0.3, sting=0.16, creak=0.3, heartbeat=0.32, crickets=0.05, click=0.5, jingle=0.4,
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
            gen = {"whoosh": lambda: s_whoosh(sh["i"] % 4), "boom": s_boom, "hit": s_hit, "sting": s_sting, "creak": s_creak,
                   "heartbeat": lambda: s_heartbeat(rest), "wind": lambda: s_wind(sh["dur"]),
                   "crickets": lambda: s_crickets(sh["dur"], sh["i"]), "click": s_click, "jingle": s_jingle,
                   "steps": lambda: s_steps(max(0.5, (t_end - t0) if t_end else 1.8)),
                   "tick": lambda: s_tick(sh["dur"]), "knock3": s_knock3, "knocks": lambda: s_knocks(rest), "taps": lambda: s_taps(rest),
                   "scream": s_scream, "hum": lambda: s_hum(max(1.0, rest)), "plim": s_plim, "lock": s_lock,
                   "static": lambda: s_static(max(0.3, (t_end - t0) if t_end else 0.8)), "horn": s_horn, "vibe": s_vibe,
                   "escada": lambda: s_escada(max(1.0, rest)), "vidro": lambda: s_batidas_vidro(max(0.5, (t_end - t0) if t_end else rest)),
                   "passos": lambda: s_passos_subindo(max(0.5, (t_end - t0) if t_end else rest)),
                   "gotas": lambda: s_gotas(max(0.5, (t_end - t0) if t_end else rest))}[name]()
            if t_end is not None:
                m = max(1, int((t_end - t0) * SR))
                gen = gen[:m].copy()
                fl = min(len(gen), int(0.04 * SR))
                gen[-fl:] *= np.linspace(1, 0, fl)
            put(fx, gen, t0 - (0.25 if name == "whoosh" else 0.0) + (0.05 if sh.get("title") else 0.0), GAIN[name])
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
    assert not np.isnan(narr).any() and not np.isnan(fx).any() and not np.isnan(mus).any()
    for name, arr in (("narr", narr), ("sfx", fx), ("music", mus)):
        a = np.clip(arr[: int(total * SR)], -1, 1)
        with wave.open(os.path.join(BUILD, name + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((a * 32767).astype(np.int16).tobytes())
    rf = np.sqrt(np.mean(fx[: k * win].reshape(-1, win) ** 2, axis=1))
    print(f"   efeito mais alto {20*np.log10((rf.max()+1e-9)/speech):+.1f} dB vs fala média")


def main():
    foto_cozinha()
    total = plan()
    print(f"duração: {total:.1f}s ({len(SHOTS)} cenas)")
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
    todo = [j for j in jobs if not os.path.exists(j[1])]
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


if __name__ == "__main__":
    main()
