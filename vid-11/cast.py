# -*- coding: utf-8 -*-
"""Elenco de "O Pedido das 3 da Manhã"."""
from chars import P

# eu: motoboy de 20 e poucos anos, capacete VERMELHO (a pista que volta no fim), jaqueta escura, calça jeans
EU = P(skin=(176, 124, 92), hair="short", hair_col=(20, 16, 14), top_col=(40, 42, 50), bottom_col=(46, 58, 88),
       shoe=(26, 26, 28), hat="moto", mochila=(30, 30, 34))
# ele: o homem que estava no mato (aparece de corpo inteiro no retrovisor): pálido, cabelo sujo, barba, olheiras, camisa encardida
LOUCO = P(skin=(214, 200, 184), hair="messy", hair_col=(34, 30, 26), top_col=(176, 166, 140), bottom_col=(64, 58, 52),
          shoe=(30, 28, 26), barba=(50, 44, 38), olheiras=True)
