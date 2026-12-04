# -*- coding: utf-8 -*-
"""Caso Assombrado — Ep. 4: "E se você fosse VIGIA NOTURNO?" (história original). Vídeo LONGO, horizontal 1920x1080, 30 fps.
Episódio completo (~7 min). Animação em código (rig.py), cenários em código (bgs.py), roteiro em roteiro_vigia.md.

Voz: a narração do dono vem do Colab (Chatterbox). Descompacte o .zip em voz/ (ex.: voz/piloto_vigia_animado/...).
Sem esses arquivos, usa edge-tts só para conferir quadros e tempos (avisa no --plan).
As falas dos SHOTS usam o texto do roteiro .md com as marcas (/ e **ênfase**): ele é quebrado igual ao Colab.

Uso: python ep4.py [--plan | --frames | --shot N]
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
from cast import FAXINEIRO, GERSON, MAE, RAFA

bgs.preparar()          # posições das regras, carros etc. (sem regravar os PNGs)
from rig import POSES, draw_actor, lerp_pose

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "testes_voz", "colab"))
from roteiro_de_md import PRE_ENFASE, RESPIRO, pedacos  # noqa: E402  (mesma quebra de falas do Colab)

BUILD = os.path.join(HERE, "build")
BG = os.path.join(HERE, "bg")
VOZ = os.path.join(HERE, "voz")
FONTS = os.path.join(HERE, "..", "brand", "fonts")
WINF = "C:/Windows/Fonts/"
OUT = os.path.join(HERE, "caso_assombrado_vigia_noturno.mp4")
os.makedirs(BUILD, exist_ok=True)

OW, OH, FPS = 1920, 1080, 30
SHORT = int(os.environ.get("EP4_SHORT", "0") or 0)   # 1..6 = renderiza o short N em vertical
VERT = SHORT > 0
if VERT:
    OW, OH = 1080, 1920
    OUT = os.path.join(HERE, "shorts", f"vigia_short_{SHORT}.mp4")
    os.makedirs(os.path.join(HERE, "shorts"), exist_ok=True)
WW, WH = 2304, 1296
SR = 48000
LEAD, TAIL, GAPSEG = 0.06, 0.25, 0.08
USAR_COLAB = False                          # voz do Chatterbox reprovada pelo dono (29/11/2026): vozes edge-tts do canal
VOZ_NIVEL = "piloto_vigia_animado"          # pasta da voz do Colab (só se USAR_COLAB)
# narradora = Francisca tensa (a do Ep. 3), um pouco mais calma; Gérson = Antonio grave
VOICES = {"N": ("pt-BR-FranciscaNeural", "+2%", "+2Hz"), "G": ("pt-BR-AntonioNeural", "-6%", "-12Hz"),
          "X": ("pt-BR-AntonioNeural", "-6%", "-12Hz"), "M": ("pt-BR-FranciscaNeural", "+6%", "-10Hz"),
          "F": ("pt-BR-AntonioNeural", "-18%", "-26Hz"),    # faxineiro: bem lento e grave (+ voz velha na mixagem)
          "MF": ("pt-BR-FranciscaNeural", "+16%", "+10Hz")}  # a "mãe" feliz demais
ENFASE = (-10, -6)          # palavra de impacto (**negrito**): 10 pontos mais lenta e 6 Hz mais grave
ENFASE_LEVE = (-4, -2)      # negrito no meio da frase
ENFASE_FRASE = (-6, -4)     # frase inteira que termina na palavra de impacto (sem pausa no meio: "Começa hoje.")
YELLOW, WHITE, RED = (255, 204, 32), (255, 255, 255), (235, 40, 40)
HANDLE = "@CasoAssombrados"
CAP_Y, CAP_SIZE, CAP_MAXW = 958, 62, 1500
if VERT:
    CAP_Y, CAP_SIZE, CAP_MAXW = 1480, 70, 980
LOWPRIO = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{name}.ttf"), int(size))


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ACT(spec, x, y, h, keys, **kw):
    return dict(spec=spec, x=x, y=y, h=h, keys=keys, **kw)


G_FACH = bgs.FACADE_GROUND / WH
G_GUAR = bgs.GUARITA_GROUND / WH


def sit_y(h):
    """pés de quem está sentado na cadeira da guarita (quadril no assento)"""
    return (bgs.SEAT[1] + 0.255 * h) / WH


SEAT_BOX = (bgs.SEAT[0] - 140, bgs.SEAT[1] - 20, bgs.SEAT[0] + 140, bgs.SEAT[1] + 30)
RX, RY = bgs.SEAT[0] / WW, sit_y(600)


G_CORR = bgs.CORR_GROUND / WH
G_ENT = bgs.ENT_OUT_GROUND / WH
G_COZ = bgs.COZ_GROUND / WH
REGRA = [(0.47, 0.34), (0.47, 0.47), (0.47, 0.575), (0.47, 0.68), (0.44, 0.805)]   # centro de cada regra na folha
MON7 = (0.401, 0.272)                     # monitor 7 (estacionamento) na parede da guarita
RADIO_C = (bgs.RADIO[0] / WW, bgs.RADIO[1] / WH)
G_PRACA = bgs.PRACA_GROUND / WH
G_CASA = bgs.CASA_GROUND / WH
G_CF = bgs.CF_GROUND / WH


def SENTADO(**kw):
    """Rafa sentado na cadeira da guarita (de costas pros monitores)"""
    base = dict(spec=RAFA, x=RX, y=RY, h=600, keys=[(0, "sit")], look=0.0, mood="worried")
    base.update(kw)
    return base


def GERSON_EM_PE(x=0.62, **kw):
    base = dict(spec=GERSON, x=x, y=G_GUAR, h=640, keys=[(0, "stand")], look=-0.5, mood="calm")
    base.update(kw)
    return base


# ------------------------------------------------------------------ roteiro completo (roteiro_vigia.md)
# texto das falas = roteiro .md (com / e **): / vira respiro; **ênfase** só quebra a frase onde o roteiro já tem pausa escrita
SHOTS = [
    # ================= GANCHO: a folha de regras no escuro, só a lanterna
    dict(bg="folha", segs=[("N", "Ninguém aqui sabe o seu nome. / Se alguém te chamar pelo nome... **não responde**.")],
         cam=(2.0, 2.25, (0.42, 0.33), (0.42, 0.34)), punch=["w:responde"], tensao=0.55,
         beam=[(0.0, 0.33, 0.30, 330), ("w:chamar", 0.42, 0.33, 330), ("w:responde", 0.36, 0.38, 300)],
         sfx=["hit@w:responde"]),
    dict(bg="folha", segs=[("N", "Essa é a regra número um. / E você vai quebrar **outra**.")],
         cam=(1.05, 1.18, (0.5, 0.5), (0.5, 0.53)), punch=["w:outra"], fx=dict(shake=("w:outra", "end")), red_flash="w:outra",
         beam=[(0.0, 0.36, 0.33, 300), ("w:quebrar", 0.44, 0.62, 320), ("w:outra", 0.4, 0.82, 360)], tensao=0.7,
         sfx=["boom@w:outra", "sting@w:outra"]),
    dict(title=True, dur=2.3, sfx=["boom"], tensao=0.6),

    # ================= CAPÍTULO UM — A VAGA
    dict(bg="fachada", chapter=("CAPÍTULO UM", "A VAGA"),
         segs=[("N", "Você tem dezenove anos, tá há quatro meses sem emprego, e acha uma vaga num grupo do bairro. "
                     "Vigia noturno. Mil e novecentos por mês. Sem experiência. Começa **hoje**.")],
         cam=(1.25, 1.32, (0.42, 0.6), (0.45, 0.6)), punch=["w:hoje"], tensao=0.25,
         phone=dict(t0="w:vaga-0.2", lines=[("VIGIA NOTURNO", "w:Vigia"), ("R$ 1.900 / mês", "w:Mil"),
                                           ("Sem experiência", "w:experiência"), ("COMEÇA HOJE", "w:hoje")]),
         actors=[ACT(RAFA, 0.3, G_FACH, 560, [(0, "phone")], prop="phone", walk=(0.0, 1.6, 0.12, 0.3), look=0.2, mood="worried",
                     mood2=("w:hoje", "smirk"))],
         sfx=["crickets", "plim@w:vaga-0.2", "hit@w:hoje"]),
    dict(bg="fachada", segs=[("N", "O lugar é o Shopping Vale do Sol, na saída da cidade. Metade das lojas fechou faz tempo. A outra metade fecha às dez.")],
         cam=(1.75, 1.05, (0.5, 0.25), (0.5, 0.5)), tensao=0.3,
         actors=[ACT(RAFA, 0.36, G_FACH, 560, [(0, "stand")], look=0.3, mood="calm", walk=("w:Metade", "end-0.6", -0.12, 0.36))],
         sfx=["crickets", "hum"]),
    dict(bg="guarita", segs=[("N", "Quem te recebe é o seu Gérson, o vigia da manhã. Uns sessenta anos, uniforme passado, garrafa de café na mão. "
                                   "Ele não pergunta o seu nome. Te chama só de **novata**.")],
         cam=(1.12, 1.3, (0.45, 0.6), (0.5, 0.58)), punch=["w:novata"], monitors=True, tensao=0.3,
         actors=[ACT(GERSON, 0.62, G_GUAR, 640, [(0, "key")], prop="thermos", look=-0.6, mood="calm", walk=(0.0, "w:Gérson", 0.85, 0.62)),
                 ACT(RAFA, 0.2, G_GUAR, 600, [(0, "stand")], look=0.6, mood="worried")],
         tags=[("SEU GÉRSON", 0, "w:Gérson"), ("VOCÊ", 1, 0.4)],
         sfx=["steps@0.0~w:Gérson"]),
    dict(bg="guarita", segs=[("G", "Novata, o serviço é fácil. Fica na guarita, olha as câmeras, e faz a ronda de hora em hora.")],
         cam=(1.45, 1.55, (0.52, 0.55), (0.5, 0.55)), monitors=True, tensao=0.3,
         actors=[ACT(GERSON, 0.62, G_GUAR, 640, [(0, "key"), ("w:câmeras-0.2", "point_l"), ("w:ronda", "key")], prop="thermos",
                     look=-0.6, mood="calm", talk_voice="G"),
                 ACT(RAFA, 0.2, G_GUAR, 600, [(0, "stand")], look=0.6, mood="worried")]),
    dict(bg="folha", segs=[("N", "Ele te entrega um molho de chaves... e uma folha plastificada, presa na mesa com fita crepe.")],
         cam=(1.9, 1.2, (0.16, 0.7), (0.47, 0.5)), tensao=0.35,
         sfx=["jingle@0.15", "creak@w:fita"]),
    dict(bg="guarita", segs=[("G", "Lê. / E **obedece**. / Não precisa entender.")],
         cam=(1.95, 2.15, (0.62, 0.57), (0.62, 0.56)), punch=["w:obedece"], monitors=True, tensao=0.5,
         actors=[ACT(GERSON, 0.62, G_GUAR, 640, [(0, "point_l"), ("w:obedece-0.15", "rule")], look=-0.3, mood="determined", talk_voice="G")],
         sfx=["hit@w:obedece"]),
    dict(bg="guarita", segs=[("N", "Às dez em ponto, ele vai embora. A porta de vidro tranca. E fica só você... e dezesseis monitores. / Só quatro funcionam.")],
         cam=(1.05, 1.38, (0.5, 0.52), (0.38, 0.52)), clock_card="w:dez", clock_text="22:00", monitors=True, cushion=True, tensao=0.45,
         actors=[ACT(GERSON, 0.62, G_GUAR, 640, [(0, "stand")], prop="thermos", look=0.5, mood="calm", walk=("w:embora-0.4", "w:tranca", 0.62, 1.25)),
                 SENTADO(mood="worried", mood2=("w:quatro", "scared"))],
         sfx=["steps@w:embora-0.4~w:tranca", "lock@w:tranca"]),

    # ================= CAPÍTULO DOIS — AS REGRAS (cada regra bate e ganha marca-texto)
    dict(bg="folha", chapter=("CAPÍTULO DOIS", "AS REGRAS"),
         segs=[("N", "Regra um. Ninguém aqui sabe o seu nome. Se alguém te chamar pelo nome, **não responde**.")],
         cam=(1.9, 2.0, REGRA[0], REGRA[0]), marca=(0, "w:Ninguém"), punch=["w:responde"], tensao=0.45, sfx=["hit@w:responde"]),
    dict(bg="folha", segs=[("N", "Regra dois. Às três da manhã, **não olha** pro estacionamento. Nem pela janela. Nem pela câmera.")],
         cam=(1.9, 2.0, REGRA[1], REGRA[1]), marca=(1, "w:três"), punch=["w:olha"], tensao=0.5, sfx=["hit@w:olha"]),
    dict(bg="folha", segs=[("N", "Regra três. Às duas e quarenta, a escada rolante liga sozinha. **Deixa** ela ligada.")],
         cam=(1.9, 2.0, REGRA[2], REGRA[2]), marca=(2, "w:duas"), punch=["w:Deixa"], tensao=0.5),
    dict(bg="folha", segs=[("N", "Regra quatro. Se o manequim da loja cento e doze estiver **de costas**, não entra na loja.")],
         cam=(1.9, 2.0, REGRA[3], REGRA[3]), marca=(3, "w:manequim"), punch=["w:costas"], tensao=0.55),
    dict(bg="folha", segs=[("N", "E a regra cinco, escrita à mão, de caneta azul. / Ninguém entra antes das seis. / Nem se disser que **sou eu**.")],
         cam=(1.7, 2.1, REGRA[4], REGRA[4]), marca=(4, "w:Ninguém", 2), punch=["w:eu"], tensao=0.65, sfx=["sting@w:eu"]),
    dict(bg="guarita", segs=[("N", "Você ri. Tira uma foto da folha pra mandar pros amigos. E começa a primeira ronda.")],
         cam=(1.3, 1.35, (0.4, 0.58), (0.42, 0.58)), monitors=True, flash="w:foto+0.2", tensao=0.3,
         actors=[ACT(RAFA, 0.4, G_GUAR, 600, [(0, "laugh"), ("w:foto-0.3", "phone_up"), ("w:começa", "stand")], prop="phone",
                     prop_until="w:começa", mood="smirk", look=0.0, walk=("w:começa+0.2", "end", 0.4, 1.2))],
         sfx=["click@w:foto+0.2"]),

    # ================= CAPÍTULO TRÊS — A PRIMEIRA NOITE
    dict(bg="corredor", chapter=("CAPÍTULO TRÊS", "A PRIMEIRA NOITE"), clock_card=0.15, clock_text="00:00", dark=0.15,
         segs=[("N", "À meia-noite, o shopping é só barulho de ar-condicionado e luz de emergência.")],
         cam=(1.15, 1.2, (0.35, 0.55), (0.42, 0.55)), manequim=[(0, "frente")], tensao=0.35,
         actors=[ACT(RAFA, 0.1, G_CORR, 560, [(0, "point_r")], prop="lanterna", walk=(0.3, "end", -0.1, 0.45), look=0.6, mood="worried")],
         sfx=["hum", "steps@0.3~end"]),

    # ---- a praça de alimentação: o faxineiro
    dict(bg="praca", clock_card=0.15, clock_text="00:30", clock_x=0.2,
         segs=[("N", "Meia-noite e meia, na praça de alimentação, você ouve um barulho de água. / Tem um homem passando pano no chão. / No escuro.")],
         cam=(1.15, 1.35, (0.4, 0.55), (0.47, 0.55)), tensao=0.6,
         beam=[(0.0, 0.18, 0.62, 330), ("w:água", 0.3, 0.7, 330), ("w:homem", 0.47, 0.58, 360)],
         actors=[ACT(FAXINEIRO, 0.46, G_PRACA, 720, [(0, "stand")], prop="rodo", jiggle=True, mood="worried", look=0.0)],
         sfx=["gotas"]),
    dict(bg="praca", segs=[("N", "Uniforme velho, desbotado. Ele não levanta a cabeça.")],
         cam=(1.5, 1.85, (0.42, 0.56), (0.46, 0.53)), tensao=0.7,
         beam=[(0.0, 0.46, 0.56, 380), ("end", 0.46, 0.5, 360)],
         actors=[ACT(FAXINEIRO, 0.46, G_PRACA, 720, [(0, "stand")], prop="rodo", jiggle=True, mood="worried", look=0.0),
                 ACT(RAFA, 0.16, G_PRACA, 580, [(0, "point_r")], prop="lanterna", look=0.6, mood="worried")],
         sfx=["gotas"]),
    dict(bg="praca", segs=[("F", "Você é a novata.")], hold=0.7,
         cam=(2.3, 2.5, (0.46, 0.43), (0.46, 0.42)), tensao=0.85, music_off=True,
         beam=[(0.0, 0.46, 0.45, 420)],
         actors=[ACT(FAXINEIRO, 0.46, G_PRACA, 720, [(0, "stand")], prop="rodo", mood="worried", look=0.0, talk_voice="F")],
         sfx=["gotas", "sting@w:novata"]),
    dict(bg="praca", segs=[("N", "Você pergunta o nome dele. / Ele só aponta pro crachá. / Tá **apagado**.")],
         cam=(1.6, 3.0, (0.36, 0.55), (0.47, 0.59)), tensao=0.8, punch=["w:apagado"],
         beam=[(0.0, 0.4, 0.55, 380), ("w:crachá", 0.47, 0.59, 300)],
         actors=[ACT(FAXINEIRO, 0.46, G_PRACA, 720, [(0, "stand"), ("w:aponta-0.2", "cross")], prop="rodo", prop_until="w:aponta-0.2",
                     mood="worried", look=0.0),
                 ACT(RAFA, 0.2, G_PRACA, 580, [(0, "point_r")], prop="lanterna", look=0.6, mood="worried", mood2=("w:apagado", "scared"))],
         sfx=["hit@w:apagado"]),
    dict(bg="praca", segs=[("F", "A outra também riu da folha. / Ela **olhou**.")], hold=0.5,
         cam=(2.2, 2.6, (0.46, 0.43), (0.46, 0.42)), tensao=0.95, red_pulse=True, punch=["w:olhou"],
         beam=[(0.0, 0.46, 0.45, 420)],
         actors=[ACT(FAXINEIRO, 0.46, G_PRACA, 720, [(0, "stand")], mood="worried", look=0.0, talk_voice="F")],
         sfx=["sting@w:olhou", "heartbeat"]),
    dict(bg="praca", music_off=True,
         segs=[("N", "Você pergunta quem é a outra. Mas quando você aponta a lanterna... / ele não tá mais lá. / Só o balde. / "
                     "E pegadas molhadas... indo pro estacionamento.")],
         cam=(1.3, 1.25, (0.38, 0.56), (0.62, 0.6)), tensao=0.95,
         beam=[(0.0, 0.25, 0.6, 330), ("w:aponta", 0.46, 0.56, 380), ("w:balde", 0.54, 0.8, 300), ("w:pegadas", 0.62, 0.86, 340),
               ("end", 0.95, 0.84, 340)],
         trilha=("w:pegadas", [(0.47 + k * 0.045, 0.895 - k * 0.004) for k in range(13)]),
         actors=[ACT(FAXINEIRO, 0.46, G_PRACA, 720, [(0, "stand")], mood="worried", look=-0.5, some="w:aponta+0.35"),
                 ACT(RAFA, 0.2, G_PRACA, 580, [(0, "point_r")], prop="lanterna", look=0.6, mood="scared", mood2=("w:mais", "terrified"))],
         sfx=["hit@w:mais", "gotas@w:balde~end", "heartbeat@w:pegadas"]),
    dict(bg="corredor", clock_card="w:uma", clock_text="01:00", dark=0.15,
         segs=[("N", "À uma, na ronda do segundo andar, você passa na frente da loja cento e doze. O manequim da vitrine tá de frente. / Normal.")],
         cam=(1.25, 1.45, (0.45, 0.55), (0.66, 0.5)), manequim=[(0, "frente")], tensao=0.4,
         actors=[ACT(RAFA, 0.3, G_CORR, 560, [(0, "point_r")], prop="lanterna", walk=(0.2, "w:loja", 0.15, 0.48), look=0.7,
                     mood="worried", mood2=("w:Normal", "calm"))],
         sfx=["steps@0.2~w:loja"]),
    dict(bg="corredor", clock_card="w:uma", clock_text="01:50", dark=0.2,
         segs=[("N", "À uma e cinquenta, você passa de novo. / Ele tá **de costas**.")],
         cam=(1.3, 2.1, (0.55, 0.55), (0.69, 0.5)), manequim=[(0, "costas")], punch=["w:costas"], tensao=0.8,
         fx=dict(shake=("w:costas", "w:costas+0.5")),
         actors=[ACT(RAFA, 0.48, G_CORR, 560, [(0, "point_r"), ("w:costas-0.2", "flinch")], prop="lanterna", look=0.8, mood="worried",
                     mood2=("w:costas", "terrified"))],
         sfx=["heartbeat@w:passa", "sting@w:costas", "creak@w:costas-0.4"]),
    dict(bg="corredor", dark=0.2, segs=[("N", "Você não entra. Só aperta o passo.")],
         cam=(1.4, 1.6, (0.55, 0.55), (0.7, 0.52)), manequim=[(0, "costas"), ("end-0.5", "frente")], tensao=0.75,
         actors=[ACT(RAFA, 0.48, G_CORR, 560, [(0, "run")], prop="lanterna", walk=(0.3, "end-0.6", 0.48, -0.2), look=-0.6, mood="terrified")],
         sfx=["steps@0.3~end-0.6", "hit@end-0.5"]),
    dict(bg="escada", clock_card="w:duas", clock_text="02:40", dark=0.1,
         segs=[("N", "Às duas e quarenta, lá embaixo, a escada rolante liga sozinha.")],
         cam=(1.0, 1.15, (0.5, 0.55), (0.45, 0.6)), escada=dict(on="w:liga"), tensao=0.6,
         sfx=["escada@w:liga"]),
    dict(bg="escada", cctv=dict(cam="CAM 06", relogio=2 * 3600 + 40 * 60 + 8, ganho=1.7),
         segs=[("N", "Você olha pela câmera. / Não tem ninguém. / Mas o barulho é de **passos**. Subindo. Degrau por degrau.")],
         cam=(1.35, 1.6, (0.42, 0.6), (0.52, 0.45)), escada=dict(on=-20.0, passos="w:barulho", cada=0.7), tensao=0.85,
         sfx=["escada", "passos@w:barulho", "heartbeat@w:barulho"]),
    dict(bg="guarita", segs=[("N", "Você deixa ela ligada.")], dark=0.15, hold=0.8,
         cam=(1.3, 1.45, (0.4, 0.55), (0.36, 0.55)), monitors=True, cushion=True, tensao=0.6,
         actors=[SENTADO(mood="scared", look=0.4)], sfx=["passos@0.0~end"]),
    dict(bg="guarita", clock_card="w:Duas", clock_text="02:59", dark=0.2, cortina="w:cortina-0.2",
         segs=[("N", "Duas e cinquenta e nove. Você vira a cadeira de costas pros monitores, fecha a cortina da guarita... e olha pro chão.")],
         cam=(1.05, 1.5, (0.5, 0.52), (0.36, 0.52)), monitors=True, cushion=True, tensao=0.7,
         actors=[SENTADO(mood="scared", look=0.6, mood2=("w:chão", "terrified"))], sfx=["tick", "creak@w:cortina"]),
    dict(bg="guarita", clock_card=0.0, clock_text="03:00", dark=0.25, cortina="fechada", music_off=True,
         segs=[("N", "Três em ponto. Lá fora, alguém buzina. / Três vezes. / Longas.")],
         cam=(1.55, 1.85, (0.36, 0.5), (0.35, 0.5)), monitors=True, cushion=True, tensao=0.9,
         fx=dict(shake=("w:buzina", "w:buzina+1.0")),
         actors=[SENTADO(mood="terrified", look=0.0, eyes_at="w:buzina")],
         sfx=["horn@w:buzina", "horn@w:vezes+0.2", "horn@w:Longas+0.3"]),
    dict(bg="guarita", dark=0.25, cortina="fechada", music_off=True,
         segs=[("PAUSE", 1.0), ("N", "Você **não olha**.")], hold=0.8,
         cam=(2.1, 2.3, (0.35, 0.48), (0.35, 0.47)), cushion=True, tensao=0.9, punch=["w:olha"],
         actors=[SENTADO(mood="terrified", look=0.0, eyes_at=0.0)], sfx=["heartbeat"]),
    dict(bg="guarita", clock_card="w:seis", clock_text="06:00", luz="manha", monitors=True,
         segs=[("N", "Às seis, o seu Gérson chega. Olha bem pra sua cara.")],
         cam=(1.15, 1.35, (0.45, 0.55), (0.5, 0.55)), tensao=0.35,
         actors=[GERSON_EM_PE(0.62, prop="thermos", walk=(0.0, "w:chega+0.3", 1.2, 0.62), mood="determined"),
                 ACT(RAFA, 0.32, G_GUAR, 600, [(0, "stand")], look=0.6, mood="sad")],
         sfx=["steps@0.0~w:chega+0.3"]),
    dict(bg="guarita", luz="manha", segs=[("G", "Olhou?")], hold=0.7,
         cam=(2.0, 2.1, (0.62, 0.57), (0.62, 0.56)), tensao=0.55,
         actors=[GERSON_EM_PE(0.62, prop="thermos", mood="determined", talk_voice="G", look=-0.4)]),
    dict(bg="guarita", luz="manha", segs=[("N", "Você diz que não. / E pergunta do faxineiro da praça de alimentação.")],
         cam=(1.3, 1.4, (0.47, 0.55), (0.5, 0.55)), tensao=0.45, monitors=True,
         actors=[GERSON_EM_PE(0.62, prop="thermos", mood="calm", mood2=("w:faxineiro", "worried")),
                 ACT(RAFA, 0.32, G_GUAR, 600, [(0, "stand"), ("w:pergunta", "shrug")], look=0.6, mood="sad", talk_voice="N")]),
    dict(bg="guarita", luz="manha", music_off=True,
         segs=[("G", "Faxineiro?"), ("PAUSE", 1.1), ("G", "Não tem faxineiro de noite, novata. / Não tem faz **onze anos**.")],
         cam=(2.0, 2.2, (0.62, 0.57), (0.62, 0.56)), tensao=0.9, punch=["w:anos"], hold=0.6,
         actors=[GERSON_EM_PE(0.62, mood="worried", mood2=("w:tem", "determined"), talk_voice="G", look=-0.4, noblink=True)],
         sfx=["sting@w:anos"]),
    dict(bg="guarita", luz="manha", segs=[("N", "Depois disso, ele não fala mais nada.")],
         cam=(1.3, 1.45, (0.5, 0.55), (0.55, 0.55)), tensao=0.6, monitors=True,
         actors=[GERSON_EM_PE(0.62, keys=[(0, "cross")], mood="worried", look=0.8),
                 ACT(RAFA, 0.32, G_GUAR, 600, [(0, "stand")], look=0.6, mood="scared")]),

    # ================= CAPÍTULO QUATRO — O NOME
    dict(bg="guarita", chapter=("CAPÍTULO QUATRO", "O NOME"), clock_card="w:Uma", clock_text="01:30", dark=0.2, radio=True, monitors=True,
         segs=[("N", "Segunda noite. Uma e meia da manhã. O rádio da guarita chia... e sai a voz do seu Gérson.")],
         cam=(1.1, 1.4, (0.45, 0.55), (0.52, 0.55)), cushion=True, tensao=0.55,
         actors=[SENTADO(mood="worried", look=0.6, mood2=("w:Gérson", "scared"))],
         sfx=["static@w:chia~w:chia+0.9"]),
    dict(bg="guarita", dark=0.25, radio=True,
         segs=[("X", "Rafa? / Rafa, cê tá aí? Esqueci a chave. Abre o portão dos fundos pra mim.")],
         cam=(2.4, 3.0, RADIO_C, RADIO_C), tensao=0.75,
         sfx=["static@0.0~0.4", "static@end-0.5~end"]),
    dict(bg="guarita", dark=0.25, segs=[("N", "Rafa. / O **seu** nome.")],
         cam=(2.0, 2.3, (0.35, 0.47), (0.35, 0.47)), cushion=True, tensao=0.8, punch=["w:seu"],
         actors=[SENTADO(mood="terrified", look=0.3)], sfx=["sting@w:seu"]),
    dict(bg="guarita", dark=0.2, radio=True, monitors=True, segs=[("N", "Você pega o rádio. O dedo já tá no botão.")],
         cam=(1.5, 1.6, (0.4, 0.52), (0.38, 0.52)), cushion=True, tensao=0.7,
         actors=[SENTADO(keys=[(0, "sit"), ("w:pega", "phone_up")], prop="radio", prop_from="w:pega", mood="scared", look=0.3)]),
    dict(bg="guarita", dark=0.2, monitors=True,
         segs=[("N", "E aí você lembra. O seu Gérson nunca perguntou o seu nome. Ele **não sabe** o seu nome. Ele só te chama de novata.")],
         cam=(1.6, 2.0, (0.36, 0.5), (0.35, 0.48)), cushion=True, tensao=0.75,
         slam=[("NOVATA", "w:novata", YELLOW)],
         actors=[SENTADO(keys=[(0, "phone_up")], prop="radio", mood="scared", mood2=("w:novata", "terrified"), look=0.2)],
         sfx=["hit@w:novata"]),
    dict(bg="guarita", dark=0.25, segs=[("PAUSE", 1.0), ("N", "Você solta o botão.")],
         cam=(1.9, 2.0, (0.36, 0.48), (0.36, 0.48)), cushion=True, tensao=0.8, music_off=True,
         actors=[SENTADO(keys=[(0, "phone_up"), ("w:solta", "sit")], prop="radio", prop_until="w:solta+0.25", mood="terrified", look=0.3)],
         sfx=["click@w:solta"]),
    dict(bg="guarita", dark=0.3, radio=True, music_off=True, segs=[("X", "Rafa?")], hold=1.4,
         cam=(2.6, 2.8, RADIO_C, RADIO_C), tensao=0.9, sfx=["static@0.0~0.3"]),
    dict(bg="guarita", dark=0.3, radio=True, music_off=True,
         segs=[("N", "Silêncio. / E depois, bem baixinho, pelo rádio... uma risada."), ("PAUSE", 0.3), ("X", "Rá... rá... rá..."),
               ("PAUSE", 0.4), ("N", "Que **não é** do seu Gérson.")],
         cam=(2.2, 2.9, RADIO_C, RADIO_C), tensao=1.0, red_pulse=True, sfx=["sting@w:Que"]),

    # ================= CAPÍTULO CINCO — A REGRA QUEBRADA
    dict(bg="guarita", chapter=("CAPÍTULO CINCO", "A REGRA QUEBRADA"), clock_card="w:Duas", clock_text="02:58", dark=0.25, cortina="fechada",
         segs=[("N", "Terceira noite. Duas e cinquenta e oito. Cadeira virada, cortina fechada, olho no chão.")],
         cam=(1.1, 1.35, (0.45, 0.52), (0.37, 0.52)), monitors=True, cushion=True, tensao=0.6,
         actors=[SENTADO(mood="scared", look=0.0)], sfx=["tick"]),
    dict(bg="guarita", dark=0.25, cortina="fechada", monitors=True,
         segs=[("N", "Aí o seu celular vibra. / Mensagem da sua mãe.")],
         cam=(1.3, 1.35, (0.45, 0.52), (0.47, 0.52)), cushion=True, tensao=0.55,
         chat=dict(t0="w:vibra", titulo="Mãe", msgs=[("tô no estacionamento, trouxe tua janta. vem buscar, tá frio", "w:Mensagem")], x=0.74),
         actors=[SENTADO(keys=[(0, "sit"), ("w:vibra", "phone")], prop="phone", prop_from="w:vibra", mood="worried", look=0.4)],
         sfx=["vibe@w:vibra"]),
    dict(bg="guarita", dark=0.25, cortina="fechada", monitors=True,
         segs=[("N", "Você esqueceu a marmita em casa. Ela sabe disso.")],
         cam=(1.3, 1.35, (0.47, 0.52), (0.47, 0.52)), cushion=True, tensao=0.5,
         chat=dict(t0=-1.0, titulo="Mãe", msgs=[("tô no estacionamento, trouxe tua janta. vem buscar, tá frio", -1.0)], x=0.74),
         actors=[SENTADO(keys=[(0, "phone")], prop="phone", mood="calm", look=0.4)]),
    dict(bg="guarita", clock_card="w:Três", clock_text="03:00", dark=0.25, cortina="fechada", monitors=True,
         segs=[("N", "Três da manhã. / Outra mensagem.")],
         cam=(1.3, 1.4, (0.47, 0.52), (0.47, 0.52)), cushion=True, tensao=0.7,
         chat=dict(t0=-1.0, titulo="Mãe", msgs=[("tô no estacionamento, trouxe tua janta. vem buscar, tá frio", -1.0),
                                               ("tô vendo a luz da guarita. olha pra cá", "w:Outra")], x=0.74),
         actors=[SENTADO(keys=[(0, "phone")], prop="phone", mood="worried", look=0.4)], sfx=["vibe@w:Outra"]),
    dict(bg="guarita", dark=0.25, cortina="fechada", monitors=True,
         segs=[("N", "É só uma olhada. Só pra ver se o carro dela tá lá.")],
         cam=(1.7, 2.0, (0.36, 0.48), (0.35, 0.47)), cushion=True, tensao=0.8,
         actors=[SENTADO(keys=[(0, "phone")], prop="phone", mood="worried", look=-0.8)], sfx=["heartbeat"]),
    dict(bg="guarita", dark=0.2, cortina="fechada", monitors=True, music_off=True,
         segs=[("N", "Você vira pro monitor sete.")],
         cam=(1.4, 4.2, (0.42, 0.3), MON7), tensao=0.9, sfx=["creak@0.0"]),
    dict(bg="cam7", cctv=dict(cam="CAM 07", relogio=3 * 3600 + 2), music_off=True,
         segs=[("PAUSE", 0.7), ("N", "O estacionamento tá **cheio**.")],
         cam=(1.25, 1.4, (0.5, 0.55), (0.5, 0.58)), tensao=0.9, farois=dict(), sfx=["sting@w:cheio", "boom@w:cheio"]),
    dict(bg="cam7", cctv=dict(cam="CAM 07", relogio=3 * 3600 + 5), segs=[("N", "Às três da manhã. / De um shopping fechado.")],
         cam=(1.4, 1.5, (0.5, 0.58), (0.5, 0.6)), tensao=0.85, farois=dict()),
    dict(bg="cam7", cctv=dict(cam="CAM 07", relogio=3 * 3600 + 9),
         segs=[("N", "Todos os carros com o farol apagado. E em cada um... alguém sentado no banco do motorista. / Parado. / Todos **virados pra câmera**.")],
         cam=(1.5, 2.4, (0.5, 0.6), (0.42, 0.66)), tensao=0.95, farois=dict(olhos="w:virados"), punch=["w:câmera"],
         sfx=["heartbeat@w:cada", "sting@w:virados"]),
    dict(bg="cam7", cctv=dict(cam="CAM 07", relogio=3 * 3600 + 17), segs=[("N", "O carro da sua mãe não tá lá.")],
         cam=(1.7, 1.8, (0.5, 0.62), (0.5, 0.62)), tensao=0.9, farois=dict(olhos=0.0)),
    dict(bg="cam7", cctv=dict(cam="CAM 07", relogio=3 * 3600 + 21),
         segs=[("N", "Aí, um por um, os faróis começam a acender. Fileira por fileira. / Vindo na direção do shopping.")],
         cam=(1.2, 1.5, (0.5, 0.55), (0.5, 0.64)), tensao=1.0, farois=dict(olhos=0.0, t0="w:acender", cada=0.17),
         fx=dict(shake=("w:Vindo", "end")), sfx=["hit@w:acender", "heartbeat@w:Fileira"]),
    dict(bg="cam7", cctv=dict(cam="CAM 07", relogio=3 * 3600 + 28), segs=[("N", "E o monitor sete fica preto.")], hold=1.0,
         cam=(1.5, 1.55, (0.5, 0.64), (0.5, 0.64)), tensao=1.0, farois=dict(olhos=0.0, t0=-10.0), preto="w:preto",
         sfx=["boom@w:preto"]),
    dict(bg="guarita", dark=0.3, cortina="fechada",
         segs=[("N", "O celular vibra mais uma vez. Do número da sua mãe.")],
         cam=(1.5, 1.6, (0.45, 0.5), (0.47, 0.5)), cushion=True, tensao=0.9,
         chat=dict(t0="w:vibra", titulo="Mãe", ultima_vermelha=True,
                   msgs=[("tô vendo a luz da guarita. olha pra cá", "w:vibra"), ("agora a gente te viu", "w:mãe")], x=0.74),
         actors=[SENTADO(keys=[(0, "phone")], prop="phone", mood="terrified", look=0.4)], sfx=["vibe@w:vibra", "sting@w:mãe"]),

    # ================= CAPÍTULO SEIS — ANTES DAS SEIS
    dict(bg="guarita", chapter=("CAPÍTULO SEIS", "ANTES DAS SEIS"), dark=0.3, cortina="fechada",
         segs=[("N", "Você não faz mais ronda. Fica na guarita, de costas pra tudo, contando os minutos.")],
         cam=(1.2, 1.45, (0.4, 0.52), (0.36, 0.5)), cushion=True, tensao=0.7,
         actors=[SENTADO(keys=[(0, "hug")], mood="terrified", look=0.0)], sfx=["tick"]),
    dict(bg="guarita", clock_card="w:Cinco", clock_text="05:52", dark=0.3, cortina="fechada",
         segs=[("N", "Cinco e cinquenta e dois. / Batidas na porta de vidro.")],
         cam=(1.4, 1.6, (0.36, 0.5), (0.35, 0.48)), cushion=True, tensao=0.85, fx=dict(shake=("w:Batidas", "w:Batidas+0.6")),
         actors=[SENTADO(keys=[(0, "hug"), ("w:Batidas", "flinch")], mood="terrified", look=0.5)], sfx=["vidro@w:Batidas"]),
    dict(bg="entrada", cctv=dict(cam="CAM 12", relogio=5 * 3600 + 52 * 60 + 4), vidro=True,
         segs=[("N", "Pela câmera da entrada, você vê: é o seu Gérson. Uniforme passado. Garrafa de café na mão.")],
         cam=(1.0, 1.25, (0.5, 0.5), (0.5, 0.48)), tensao=0.8,
         actors=[ACT(GERSON, 0.4, G_ENT, 560, [(0, "stand")], prop="thermos", look=0.0, mood="smirk", noblink=True)],
         sfx=["vidro@0.0~w:vê"]),
    dict(bg="entrada", cctv=dict(cam="CAM 12", relogio=5 * 3600 + 52 * 60 + 11), vidro=True,
         segs=[("X", "Novata! Abre aí, cheguei mais cedo. Tá frio aqui fora.")],
         cam=(1.3, 1.6, (0.5, 0.45), (0.5, 0.42)), tensao=0.9,
         actors=[ACT(GERSON, 0.4, G_ENT, 560, [(0, "reach")], prop="thermos", look=0.0, mood="smirk", noblink=True, jiggle=True, talk_voice="X")],
         pops=[("TOC", "w:Abre", 0.5, 0.45), ("TOC", "w:cedo", 0.36, 0.5), ("TOC", "w:frio", 0.52, 0.55)],
         sfx=["vidro@w:Abre~end"]),
    dict(bg="guarita", dark=0.3, cortina="fechada", segs=[("N", "Novata. / Do jeito **certo**. / Ele aprendeu.")],
         cam=(2.0, 2.3, (0.35, 0.47), (0.35, 0.46)), cushion=True, tensao=0.9, punch=["w:certo"],
         actors=[SENTADO(mood="terrified", look=0.3)], sfx=["sting@w:aprendeu"]),
    dict(bg="folha", segs=[("N", "Mas são cinco e cinquenta e dois. Regra cinco. Ninguém entra antes das seis. Nem se disser que sou eu.")],
         cam=(1.8, 2.05, REGRA[4], REGRA[4]), marca=(4, "w:Ninguém", 2), tensao=0.75, dark=0.1),
    dict(bg="guarita", dark=0.3, cortina="fechada", segs=[("N", "Você não abre.")], hold=0.8,
         cam=(1.8, 1.9, (0.35, 0.48), (0.35, 0.48)), cushion=True, tensao=0.85,
         actors=[SENTADO(keys=[(0, "hands_face")], mood="terrified", look=0.0)], sfx=["vidro@0.0~end"]),
    dict(bg="entrada", cctv=dict(cam="CAM 12", relogio=5 * 3600 + 52 * 60 + 30, acelera=55.0), vidro=True,
         segs=[("N", "Ele continua batendo. E sorrindo. Sem piscar. / Por **oito minutos**.")],
         cam=(1.6, 2.2, (0.5, 0.42), (0.5, 0.4)), tensao=1.0, red_pulse=True,
         actors=[ACT(GERSON, 0.4, G_ENT, 560, [(0, "reach")], prop="thermos", look=0.0, mood="smirk", noblink=True, jiggle=True)],
         pops=[("TOC", 0.3, 0.57, 0.45), ("TOC", "w:sorrindo", 0.43, 0.5), ("TOC", "w:piscar", 0.6, 0.42), ("TOC", "w:oito", 0.45, 0.55)],
         sfx=["vidro@0.0~end", "heartbeat"]),
    dict(bg="entrada", cctv=dict(cam="CAM 12", relogio=6 * 3600), vidro=True, music_off=True,
         segs=[("N", "Seis em ponto, ele para. Vira as costas... e vai embora andando. / Pro estacionamento.")],
         cam=(1.4, 1.2, (0.5, 0.42), (0.5, 0.48)), tensao=0.9,
         actors=[ACT(GERSON, 0.4, G_ENT, 560, [(0, "reach"), ("w:para", "stand")], prop="thermos", look=0.0, mood="smirk", noblink=True,
                     walk=("w:embora", "end-0.3", 0.4, 1.05))],
         sfx=["vidro@0.0~w:para"]),
    dict(bg="fachada", luz="madrugada", clock_card="w:Seis", clock_text="06:01",
         segs=[("N", "Seis e um, um carro estaciona na porta. O seu Gérson desce, bocejando.")],
         cam=(1.15, 1.25, (0.45, 0.6), (0.48, 0.6)), tensao=0.4,
         actors=[ACT(GERSON, 0.45, G_FACH, 600, [(0, "stand")], prop="thermos", look=0.4, mood="calm", walk=("w:desce", "end-0.2", 0.15, 0.45),
                     eyes_at="w:bocejando")],
         sfx=["steps@w:desce~end-0.2"]),
    dict(bg="guarita", luz="manha", monitors=True, segs=[("G", "Bom dia, novata. / Que cara é essa?")],
         cam=(1.3, 1.4, (0.47, 0.55), (0.5, 0.55)), tensao=0.35,
         actors=[GERSON_EM_PE(0.62, prop="thermos", mood="calm", talk_voice="G"),
                 ACT(RAFA, 0.32, G_GUAR, 600, [(0, "hug")], look=0.6, mood="terrified")]),
    dict(bg="guarita", luz="manha", monitors=True, segs=[("N", "Ele te olha nos olhos... e pergunta.")],
         cam=(1.5, 1.9, (0.5, 0.56), (0.6, 0.56)), tensao=0.6,
         actors=[GERSON_EM_PE(0.62, keys=[(0, "cross")], mood="determined", look=-0.5, noblink=True),
                 ACT(RAFA, 0.32, G_GUAR, 600, [(0, "hug")], look=0.6, mood="scared")]),
    dict(bg="guarita", luz="manha", music_off=True, segs=[("G", "Você olhou?")], hold=0.9,
         cam=(2.1, 2.2, (0.62, 0.57), (0.62, 0.56)), tensao=0.85,
         actors=[GERSON_EM_PE(0.62, keys=[(0, "cross")], mood="determined", talk_voice="G", look=-0.4, noblink=True)]),
    dict(bg="guarita", luz="manha", segs=[("N", "Você lembra do monitor sete. Dos faróis. Da mensagem. / E mente.")],
         cam=(2.0, 2.4, (0.32, 0.55), (0.32, 0.55)), tensao=0.85, red_pulse=True, punch=["w:mente"],
         actors=[ACT(RAFA, 0.32, G_GUAR, 600, [(0, "hug")], look=0.0, mood="scared", mood2=("w:mente", "worried"))],
         sfx=["heartbeat", "hit@w:mente"]),
    dict(bg="guarita", luz="manha",
         segs=[("N", "Você diz que não."), ("PAUSE", 1.0), ("G", "Então vai pra casa, novata. / Descansa.")],
         cam=(1.4, 1.6, (0.47, 0.56), (0.55, 0.56)), tensao=0.7, monitors=True,
         actors=[GERSON_EM_PE(0.62, keys=[(0, "cross")], mood="determined", look=-0.5, noblink=True, talk_voice="G"),
                 ACT(RAFA, 0.32, G_GUAR, 600, [(0, "stand")], look=0.6, mood="worried")]),
    dict(bg="fachada", luz="madrugada", segs=[("N", "Ele fica parado na porta. Olhando você ir embora.")],
         cam=(1.15, 1.35, (0.45, 0.6), (0.48, 0.58)), tensao=0.75,
         actors=[ACT(GERSON, 0.57, G_FACH, 600, [(0, "stand")], prop="thermos", look=-0.6, mood="determined", noblink=True),
                 ACT(RAFA, 0.42, G_FACH, 560, [(0, "stand")], look=-0.6, mood="worried", walk=(0.3, "end", 0.42, -0.15))],
         sfx=["steps@0.3~end"]),

    # ================= CAPÍTULO SETE — EM CASA
    dict(bg="porta_casa", chapter=("CAPÍTULO SETE", "EM CASA"), porta=0.5,
         segs=[("N", "Você chega em casa às sete.")], hold=0.8,
         cam=(1.15, 1.25, (0.42, 0.56), (0.45, 0.56)), tensao=0.45,
         actors=[ACT(RAFA, 0.343, G_CASA, 600, [(0, "stand")], look=0.4, mood="worried", walk=(0.7, "end-0.3", 0.343, 0.56), de=0.55)],
         sfx=["creak@0.5", "steps@0.7~end-0.3"]),
    dict(bg="cozinha", segs=[("N", "Você dá bom dia pra sua mãe.")],
         cam=(1.15, 1.3, (0.32, 0.58), (0.3, 0.58)), tensao=0.45,
         actors=[ACT(MAE, 0.4, G_COZ, 620, [(0, "stand")], look=-0.3, mood="calm"),
                 ACT(RAFA, 0.14, G_COZ, 600, [(0, "wave")], wave=True, look=0.6, mood="calm")],
         tags=[("MÃE", 0, "w:mãe")]),
    dict(bg="cozinha", segs=[("MF", "Bom dia, filha.")], hold=0.6,
         cam=(1.4, 1.55, (0.33, 0.57), (0.35, 0.57)), tensao=0.55,
         actors=[ACT(MAE, 0.4, G_COZ, 620, [(0, "stand")], look=-0.6, mood="happy", talk_voice="MF", noblink=True),
                 ACT(RAFA, 0.14, G_COZ, 600, [(0, "stand")], look=0.6, mood="calm")]),
    dict(bg="cozinha", segs=[("N", "Ela tá sorrindo. / E não pisca. / Nem uma vez.")], hold=0.6,
         cam=(1.9, 2.6, (0.4, 0.6), (0.4, 0.6)), tensao=0.85, punch=["w:vez"],
         actors=[ACT(MAE, 0.4, G_COZ, 620, [(0, "stand")], look=-0.6, mood="happy", noblink=True)],
         sfx=["heartbeat", "sting@w:vez"]),
    dict(bg="porta_casa", porta="fechada", segs=[("N", "Aí... três batidas na porta da frente.")],
         cam=(1.3, 1.5, (0.4, 0.56), (0.36, 0.55)), tensao=0.8,
         pops=[("TOC", "w:batidas", 0.3, 0.45), ("TOC", "w:batidas+0.28", 0.38, 0.52), ("TOC", "w:batidas+0.56", 0.32, 0.6)],
         actors=[ACT(RAFA, 0.6, G_CASA, 600, [(0, "stand"), ("w:batidas", "flinch")], look=-0.7, mood="scared")],
         sfx=["knock3@w:batidas"]),
    dict(bg="porta_casa", porta="w:abre+0.1", segs=[("N", "Você abre. / É o **faxineiro**.")],
         cam=(1.35, 1.6, (0.45, 0.56), (0.4, 0.55)), tensao=0.9, punch=["w:faxineiro"],
         actors=[ACT(FAXINEIRO, 0.343, G_CASA - 0.015, 760, [(0, "stand")], mood="worried", look=0.4, de="w:abre+0.1"),
                 ACT(RAFA, 0.6, G_CASA, 600, [(0, "stand"), ("w:abre", "reach"), ("w:faxineiro", "flinch")], look=-0.7, mood="scared",
                     mood2=("w:faxineiro", "terrified"))],
         sfx=["creak@w:abre", "sting@w:faxineiro"]),
    dict(bg="porta_casa", segs=[("F", "A gente precisa conversar.")], hold=0.5,
         cam=(1.9, 2.1, (0.36, 0.45), (0.345, 0.44)), tensao=0.85,
         actors=[ACT(FAXINEIRO, 0.343, G_CASA - 0.015, 760, [(0, "stand")], mood="worried", look=0.4, talk_voice="F")]),
    dict(bg="porta_casa", music_off=True, segs=[("F", "Eu sei que você **olhou**.")], hold=0.9,
         cam=(2.4, 2.6, (0.345, 0.43), (0.345, 0.42)), tensao=0.95, punch=["w:olhou"],
         actors=[ACT(FAXINEIRO, 0.343, G_CASA - 0.015, 760, [(0, "stand")], mood="worried", look=0.4, talk_voice="F")],
         sfx=["sting@w:olhou"]),
    # ---- o plano muda: câmera atrás do faxineiro (de costas), Rafa na porta, a mãe lá no fundo do corredor
    dict(bg="casa_fora", segs=[("N", "Você não contou isso pra ninguém.")],
         cam=(1.0, 1.08, (0.48, 0.52), (0.48, 0.52)), tensao=0.85,
         actors=[ACT(MAE, 1265 / WW, 900 / WH, 300, [(0, "stand")], look=-0.4, mood="grin", noblink=True, escuro=0.35),
                 ACT(RAFA, 1050 / WW, G_CF, 640, [(0, "hands_face")], look=0.0, mood="terrified"),
                 ACT(FAXINEIRO, 560 / WW, 1900 / WH, 1500, [(0, "stand")], costas=True)]),
    dict(bg="casa_fora", segs=[("F", "Quem olha não volta sozinha pra casa. / Alguma coisa **veio junto**.")],
         cam=(1.08, 1.2, (0.48, 0.52), (0.47, 0.52)), tensao=0.95,
         actors=[ACT(MAE, 1265 / WW, 900 / WH, 300, [(0, "stand")], look=-0.4, mood="grin", noblink=True, escuro=0.35),
                 ACT(RAFA, 1050 / WW, G_CF, 640, [(0, "hands_face")], look=0.0, mood="terrified"),
                 ACT(FAXINEIRO, 560 / WW, 1900 / WH, 1500, [(0, "stand"), ("w:Alguma", "point_r")], costas=True)],
         sfx=["heartbeat"]),
    dict(bg="casa_fora", music_off=True, segs=[("F", "Não deixa ela te chamar pelo nome.")], hold=0.6,
         cam=(1.2, 1.45, (0.47, 0.52), (0.47, 0.5)), tensao=1.0,
         actors=[ACT(MAE, 1265 / WW, 900 / WH, 300, [(0, "stand")], look=-0.4, mood="grin", noblink=True, escuro=0.35),
                 ACT(RAFA, 1050 / WW, G_CF, 640, [(0, "hands_face")], look=0.0, mood="terrified"),
                 ACT(FAXINEIRO, 560 / WW, 1900 / WH, 1500, [(0, "stand")], costas=True)]),
    dict(bg="casa_fora", music_off=True,
         segs=[("N", "Atrás de você, no fundo do corredor... a sua mãe tá parada. / Sorrindo. / Sem piscar.")],
         cam=(1.45, 3.2, (0.47, 0.5), (1265 / WW, 0.6)), tensao=1.0,
         actors=[ACT(MAE, 1265 / WW, 900 / WH, 300, [(0, "stand")], look=-0.4, mood="grin", noblink=True, escuro=0.35),
                 ACT(RAFA, 1050 / WW, G_CF, 640, [(0, "hands_face")], look=0.0, mood="terrified"),
                 ACT(FAXINEIRO, 560 / WW, 1900 / WH, 1500, [(0, "stand")], costas=True)],
         sfx=["heartbeat", "sting@w:Sorrindo"]),
    dict(bg="casa_fora", music_off=True, segs=[("M", "Rafa?")], hold=1.4,
         cam=(3.4, 3.7, (1265 / WW, 0.6), (1265 / WW, 0.6)), tensao=1.0, red_pulse=True,
         actors=[ACT(MAE, 1265 / WW, 900 / WH, 300, [(0, "stand")], look=-0.4, mood="grin", noblink=True, escuro=0.25, talk_voice="M")],
         sfx=["boom@end-0.9"]),

    # ================= CTA
    dict(bg="fachada", luz="madrugada", cta=True, pergunta="VOCÊ RESPONDERIA?", end_fade=True,
         segs=[("N", "E você? Responde... ou deixa ele entrar? / Comenta aqui... e segue o Caso Assombrado pra ver a parte dois.")],
         cam=(1.0, 1.0, (0.5, 0.5), (0.5, 0.5)), tensao=0.4,
         actors=[ACT(RAFA, 0.36, G_FACH, 560, [(0, "wave")], wave=True, look=0.0, mood="calm"),
                 ACT(GERSON, 0.6, G_FACH, 600, [(0, "wave")], wave=True, prop="thermos", look=0.0, mood="smirk")]),
]

# ------------------------------------------------------------------ SHORTS (vertical): pedaços do episódio
SHORTS = {1: list(range(0, 23)),           # até o faxineiro sumir (só ficam as pegadas molhadas)
          2: list(range(23, 52)),          # até "O estacionamento tá CHEIO."
          3: list(range(52, 87))}          # até o final
# chamada final de cada parte: puxa o gancho da próxima + "pra assistir completo, é só ir no canal"
GANCHO = {1: "E essa foi só a primeira noite. / Na próxima... alguém vai chamar o seu nome. / Pra assistir completo, é só ir no canal.",
          2: "Todos os carros com o farol apagado. / E em cada um... alguém olhando pra você. / Pra assistir completo, é só ir no canal."}
VCX = {34: 0.37, 36: 0.6, 68: 0.6, 69: 0.6, 72: 0.6, 75: 0.38, 76: 0.4, 79: 0.36}                    # cenas a dois que não cabem no vertical: foca em quem importa
if VERT:
    _ultimo = max(SHORTS)
    _base = SHOTS
    SHOTS = [dict({k: v for k, v in _base[i].items() if k != "chapter"}, **({"vcx": VCX[i]} if i in VCX else {}))
             for i in SHORTS[SHORT]]
    if SHORT != _ultimo:                      # a chamada usa a primeira cena da PRÓXIMA parte, como prévia
        prox = _base[37] if SHORT == 1 else _base[53]     # 1: a guarita com o rádio · 2: o estacionamento cheio
        fim = {k: v for k, v in prox.items() if k not in ("chapter", "segs", "sfx", "clock_card", "punch", "red_flash",
                                                            "slam", "hold", "music_off", "pops", "tags", "tag")}
        fim.update(segs=[("N", GANCHO[SHORT])], fim_short="w:assistir", end_fade=True, hold=1.2, tensao=0.7)
        fim["actors"] = [{k: v for k, v in a_.items() if k not in ("talk_voice", "mood2", "de", "some", "walk", "keys")}
                         | {"keys": [(0, a_["keys"][0][1])]} for a_ in fim.get("actors", [])]
        SHOTS.append(fim)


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


def tts(vk, text, enf=False):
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
    cxk = OW * (0.5 if VERT else sh.get("clock_x", 0.5))
    cyk = 420 if VERT else 300
    paste_center(fr, _cache["clockbox"], cxk, cyk, k, 0.9 + 0.1 * k)
    paste_center(fr, text_img(txt, font("Bold", 150), (255, 50, 40), shadow=False, glow=(255, 30, 20)), cxk, cyk + 10, k * flick, 0.9 + 0.1 * k)


def slam(fr, sh, t):
    y = 460 if VERT else 260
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
    if VERT:
        paste_center(fr, phone_img(on, hot), OW * 0.5, OH * 0.3 + (1 - k) * 120, k, 0.74 * pop)
    else:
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
    mood = a.get("mood", "calm")
    if a.get("mood2") and t >= cue(sh, a["mood2"][0]):
        mood = a["mood2"][1]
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
    img, ax, ay = draw_actor(a["spec"], h, pose, mood, eyes, a.get("look", 0.0) * (-1 if flip else 1), mouth, prop, flip,
                             back=a.get("costas", False))
    if a.get("drained"):
        img = drain(img)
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
            linhas, cur = [], ""
            for p in m.split():
                if d.textlength((cur + " " + p).strip(), font=f) > 290:
                    linhas.append(cur); cur = p
                else:
                    cur = (cur + " " + p).strip()
            linhas.append(cur)
            hh = 22 + 38 * len(linhas)
            d.rounded_rectangle((54, y, 54 + 340, y + hh), 22, fill=(255, 255, 255, 255))
            for j, ln in enumerate(linhas):
                d.text((74, y + 12 + 38 * j), ln, font=f, fill=RED if i == quente else (30, 30, 34))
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
            base = {"N": WHITE, "X": (255, 150, 150), "F": (206, 220, 196)}.get(group[0][3], (190, 225, 255))
            dd.text((x, pad // 2), p, font=f, fill=YELLOW if i == k else base, stroke_width=2, stroke_fill=(20, 16, 14))
            x += widths[i] + sp
        _cache[key] = im
    return _cache[key]


def title_frame(t, dur):
    if "title_bg" not in _cache:
        im = bg_img("fachada").convert("RGB").resize((OW, OH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(12))
        _cache["title_bg"] = Image.fromarray((np.asarray(im, np.float32) * 0.32).astype(np.uint8)).convert("RGBA")
    fr = _cache["title_bg"].copy()
    k = ease(t / 0.3) * (1 - ease((t - dur + 0.3) / 0.3))
    # facho de lanterna varrendo atrás do título
    bx = OW * (0.15 + 0.7 * ((t / dur) % 1.0))
    paste_center(fr, glow_sprite(360, (255, 236, 190)), bx, OH * 0.5, 0.22 * k, 1.0)
    box = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    dy = (OH - 1080) / 2 if VERT else 0
    bx0, by0, bx1, by1 = (60, 300 + dy, OW - 60, 700 + dy) if VERT else (330, 300, OW - 330, 700)
    gold = (214, 170, 80)
    bd.rectangle((bx0, by0, bx1, by1), outline=gold + (230,), width=4)
    bd.rectangle((bx0 + 14, by0 + 14, bx1 - 14, by1 - 14), outline=gold + (120,), width=2)
    for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        bd.polygon([(cx_, cy_ - 14), (cx_ + 14, cy_), (cx_, cy_ + 14), (cx_ - 14, cy_)], fill=gold + (255,))
    box.putalpha(box.getchannel("A").point(lambda v: int(v * k)))
    fr.alpha_composite(box)
    s = 1.0 + 0.08 * (1 - ease(t / 0.4))
    paste_center(fr, text_img("E SE VOCÊ FOSSE", font("ExtraBold", 64), (240, 214, 150), glow=(255, 180, 60)), OW / 2, 400 + dy, k, s)
    paste_center(fr, text_img("VIGIA NOTURNO", font("Black", 112 if VERT else 150), (255, 60, 40), glow=(255, 40, 20)), OW / 2, 530 + dy, k, s)
    paste_center(fr, text_img("AS REGRAS DO SHOPPING VALE DO SOL", font("Bold", 38), (230, 220, 200)), OW / 2, 780 + dy, k * 0.9)
    fr.alpha_composite(vignette())
    return fr


# ------------------------------------------------------------------ modo SHORTS (vertical)
def _ator_x(sh, a, t):
    """x do ator no tempo t (anda junto se tiver 'walk'); None se ainda não entrou ou já saiu"""
    if a.get("de") is not None and t < cue(sh, a["de"]):
        return None
    if a.get("some") is not None and t >= cue(sh, a["some"]):
        return None
    if a.get("walk"):
        t0, t1, x0, x1 = a["walk"]
        t0, t1 = cue(sh, t0), cue(sh, t1)
        u = 0.0 if t < t0 else 1.0 if t >= t1 else (t - t0) / max(t1 - t0, 1e-3)
        return x0 + (x1 - x0) * u
    return a.get("x")


def _alvo(sh, cx, z, t):
    """para onde a câmera vertical olha no tempo t"""
    if sh.get("vcx") is not None:
        return sh["vcx"]
    if sh.get("beam"):
        return _path_at(sh, sh["beam"], t)[0]
    if z >= 1.8:                                     # close-up: a câmera original já está no rosto
        return cx
    atores = [(a, _ator_x(sh, a, t)) for a in sh.get("actors", []) if "x" in a]
    atores = [(a, x) for a, x in atores if x is not None and -0.05 < x < 1.05]
    if not atores:
        return cx
    xs = [x for _, x in atores]
    largura = (WH / z) * OW / OH / WW                # largura visível no vertical (fração do mundo)
    if max(xs) - min(xs) < largura * 0.7:            # cabem todos: centro entre eles
        return (max(xs) + min(xs)) / 2
    voz = next((w[3] for w in sh["words"] if w[0] - 0.1 <= t < w[1] + 0.25), None)
    fala = [x for a, x in atores if voz and a.get("talk_voice") == voz]
    if fala:                                         # não cabem: foca em quem está falando
        return fala[0]
    return min(xs, key=lambda x: abs(x - cx))        # senão, quem a câmera do vídeo longo está mostrando


def _vcx(sh, cx, z, t=0.0):
    """centro horizontal no vertical, suavizado (média do alvo em volta de t) pra câmera andar macio"""
    amostras = [_alvo(sh, cx, z, min(max(t + d, 0.0), sh["dur"])) for d in (-0.45, -0.3, -0.15, 0.0, 0.15, 0.3, 0.45)]
    return sum(amostras) / len(amostras)


def faixa_short(fr):
    """faixa no topo: PARTE N + a pergunta do episódio"""
    if "faixa" not in _cache:
        im = Image.new("RGBA", (OW, 300), (0, 0, 0, 0))
        a = (np.clip(1 - np.linspace(0, 1, 300) / 1.0, 0, 1) ** 1.4 * 200).astype(np.uint8)
        im.putalpha(Image.fromarray(np.repeat(a[:, None], OW, 1)))
        d = ImageDraw.Draw(im)
        final = SHORT == max(SHORTS)
        txt = f"PARTE {SHORT} — FINAL" if final else f"PARTE {SHORT} DE {max(SHORTS)}"
        f = font("Black", 40)
        w = d.textlength(txt, font=f)
        d.rounded_rectangle((OW / 2 - w / 2 - 30, 52, OW / 2 + w / 2 + 30, 116), 30, fill=(220, 30, 38), outline=WHITE, width=4)
        d.text((OW / 2, 85), txt, font=f, fill=WHITE, anchor="mm")
        d.text((OW / 2, 168), "E SE VOCÊ FOSSE VIGIA NOTURNO?", font=font("ExtraBold", 46), fill=(255, 226, 120), anchor="mm",
               stroke_width=3, stroke_fill=(20, 14, 12))
        _cache["faixa"] = im
    fr.alpha_composite(_cache["faixa"])


def fim_card(fr, sh, t):
    """cartão final: chama pro vídeo completo no canal (entra na deixa 'fim_short')"""
    k = ease((t - cue(sh, sh["fim_short"])) / 0.4)
    if k <= 0:
        return
    ov = Image.new("RGBA", (OW, OH), (0, 0, 0, int(150 * k)))
    fr.alpha_composite(ov)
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
    tags = []
    camada = Image.new("RGBA", world.size, (0, 0, 0, 0)) if sh.get("vidro") else world
    for i, a in enumerate(sh.get("actors", [])):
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
    if sh.get("cushion"):     # assento da cadeira por cima do quadril -> parece sentado
        world.alpha_composite(bg_img(sh["bg"], sh.get("dark", 0.0)).crop(SEAT_BOX), SEAT_BOX[:2])
    if sh.get("vidro"):
        vidro_por_cima(world)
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
    if VERT:                                    # vertical: um pouco mais aberto e centrado nos personagens
        z = max(1.0, z * 0.9)
        cx = _vcx(sh, cx, z, t)
    vw, vh = WW / z, WH / z
    if VERT:
        vw = vh * OW / OH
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
    if VERT and sh["i"] == 0:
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
    src = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("ep4.py", "rig.py", "chars.py", "cast.py"))
    src = src.split("# === ÁUDIO ===")[0]
    bgsig = str(os.path.getmtime(os.path.join(BG, sh.get("bg", "fachada") + ".png")))
    return hashlib.md5((repr(clean) + repr(sh.get("words")) + src + bgsig + f"{OW}x{OH}").encode()).hexdigest()[:8]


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
            put(narr, mimic(data) if vk == "X" else tense_voice(data) if vk == "N" else voz_velha(data) if vk == "F" else data,
                sh["start"] + off, 1.0)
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
