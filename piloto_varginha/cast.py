# -*- coding: utf-8 -*-
"""Elenco do piloto (ET de Varginha, 1996)."""
from chars import P

SKIN_A, SKIN_B, SKIN_C, SKIN_D = (236, 198, 156), (214, 168, 124), (170, 118, 82), (246, 218, 184)

LILIANE = P(skin=SKIN_B, hair="long", hair_col=(36, 22, 16), top="tshirt", top_col=(240, 190, 40), stripe=(250, 250, 240),
            bottom="skirt", bottom_col=(58, 84, 140), earrings=True)
VALQUIRIA = P(skin=SKIN_B, hair="pony", hair_col=(40, 24, 16), top="tshirt", top_col=(230, 100, 150), bottom="jeans",
              bottom_col=(64, 92, 150), head=1.06)
KATIA = P(skin=SKIN_C, hair="curly", hair_col=(26, 16, 12), top="tshirt", top_col=(245, 245, 238), bottom="jeans",
          bottom_col=(48, 70, 120), earrings=True)
MAE = P(skin=SKIN_B, hair="bun", hair_col=(60, 44, 36), top="dress", top_col=(120, 70, 140), trim=(240, 236, 220))
SOLDADO = P(skin=SKIN_A, hair="short", top="uniform", top_col=(92, 104, 64), bottom="pants", bottom_col=(80, 92, 56),
            hat="helmet", shoe=(30, 26, 22), extra="rifle")
BOMBEIRO = P(skin=SKIN_C, hair="short", top="fire", top_col=(180, 150, 100), bottom="pants", bottom_col=(160, 132, 88),
             hat="fire", shoe=(30, 26, 22))
POLICIAL = P(skin=SKIN_A, hair="short", top="uniform", top_col=(150, 140, 110), bottom="pants", bottom_col=(60, 70, 96),
             hat="cap", shoe=(30, 26, 22))
MEDICO = P(skin=SKIN_D, hair="short", hair_col=(120, 110, 100), top="coat", top_col=(240, 240, 236), bottom="pants",
           bottom_col=(70, 70, 76), extra="clipboard")
OFICIAL = P(skin=SKIN_D, hair="short", top="uniform", top_col=(86, 98, 60), bottom="pants", bottom_col=(76, 88, 54),
            hat="quepe", shoe=(20, 20, 20))
