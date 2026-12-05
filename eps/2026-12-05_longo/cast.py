# -*- coding: utf-8 -*-
"""Elenco do ep. 5 — O Outro: Léo (16 anos), O Outro (igual a ele, de moletom cinza), a mãe e a Dona Lurdes (702)."""
from chars import P

# Léo: uniforme da escola (camiseta branca com gola e brasão azuis)
LEO = P(skin=(242, 210, 182), hair="short", hair_col=(30, 22, 18), top_col=(236, 236, 232), bottom_col=(46, 54, 78),
        shoe=(236, 236, 240), uniform=True, collar=(40, 80, 160), emblem=(40, 80, 160), mochila=(40, 44, 60))
# O Outro: o mesmo rosto e o mesmo cabelo, mas com o SEU moletom cinza
OUTRO = P(skin=(242, 210, 182), hair="short", hair_col=(30, 22, 18), top_col=(150, 152, 158), bottom_col=(46, 54, 78),
          shoe=(236, 236, 240), hoodie=True)
# Mãe: cabelo comprido castanho, blusa vinho
MAE = P(skin=(238, 202, 172), hair="long", hair_col=(64, 40, 28), top_col=(150, 44, 62), bottom_col=(60, 52, 70),
        shoe=(70, 50, 44), earrings=True)
# Dona Lurdes, a vizinha do 702: senhora de coque grisalho e óculos
LURDES = P(skin=(222, 192, 164), hair="bun", hair_col=(206, 206, 210), top_col=(150, 120, 170), bottom_col=(90, 76, 100),
           shoe=(60, 50, 50), glasses=True)
# O homem do 702 (o "filho" da Dona Lurdes): moço jovem, roupa antiga — não envelheceu nada em trinta anos
HOMEM = P(skin=(234, 204, 176), hair="short", hair_col=(70, 48, 30), top_col=(150, 120, 90), bottom_col=(70, 70, 80),
          shoe=(50, 40, 36))
