# -*- coding: utf-8 -*-
"""Elenco do episódio 2 — Charlie Charlie (2015): adolescentes de escola pública com uniforme."""
from chars import P

UNI = dict(uniform=True, top_col=(244, 244, 240), collar=(36, 84, 170), emblem=(36, 84, 170), bottom_col=(46, 62, 110))

LUCAS = P(skin=(176, 122, 84), hair="curly", hair_col=(24, 16, 12), shoe=(240, 240, 240), **UNI)
BIA = P(skin=(120, 78, 52), hair="braids", hair_col=(30, 18, 14), headband=(230, 70, 110), earrings=True, shoe=(230, 70, 110), **UNI)
DAVI = P(skin=(240, 210, 176), hair="short", hair_col=(120, 76, 40), glasses=True, shoe=(40, 40, 46), **UNI)
JULIA = P(skin=(226, 186, 148), hair="long", hair_col=(54, 34, 24), shoe=(30, 30, 34), **UNI)
